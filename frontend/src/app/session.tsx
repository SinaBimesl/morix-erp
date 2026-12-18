import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react';
import { QueryClient, useQuery } from '@tanstack/react-query';
import { client, onAuthFailure, setToken, ApiError } from '@/api/client';
import type { components } from '@/api/schema';
export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: (count, error) =>
        !(error instanceof ApiError) || ![401, 403, 404].includes(error.status) ? count < 1 : false,
      staleTime: 15_000,
      refetchOnWindowFocus: true,
    },
    mutations: { retry: false },
  },
});
type User = components['schemas']['MeRead'];
type Session = {
  user: User | null;
  notice: string | null;
  token: string | null;
  login: (username: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refresh: () => Promise<unknown>;
  can: (permission: string | null | undefined) => boolean;
};
const SessionContext = createContext<Session | null>(null);
export function SessionProvider({ children }: { children: ReactNode }) {
  const [notice, setNotice] = useState<string | null>(null);
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const clear = useCallback(() => {
    setToken(null);
    setAccessToken(null);
    void queryClient.cancelQueries();
    queryClient.clear();
  }, []);
  const profile = useQuery({
    queryKey: ['session'],
    queryFn: async ({ signal }) => (await client.GET('/api/v1/auth/me', { signal })).data!,
    enabled: !!accessToken,
    staleTime: 0,
    refetchInterval: 60_000,
    retry: false,
  });
  useEffect(() => {
    onAuthFailure((status) => {
      if (status === 401) clear();
      else void queryClient.invalidateQueries({ queryKey: ['session'] });
    });
    return () => onAuthFailure(() => {});
  }, [clear]);
  useEffect(() => {
    const onOffline = () => void queryClient.invalidateQueries({ queryKey: ['session'] });
    window.addEventListener('focus', onOffline);
    return () => window.removeEventListener('focus', onOffline);
  }, []);
  const login = async (username: string, password: string) => {
    const { data } = await client.POST('/api/v1/auth/login', { body: { username, password } });
    await queryClient.cancelQueries();
    queryClient.clear();
    setNotice(null);
    setToken(data!.access_token);
    queryClient.setQueryData(['session'], data!.user);
    setAccessToken(data!.access_token);
  };
  const logout = async () => {
    try {
      await client.POST('/api/v1/auth/logout');
    } catch (error) {
      if (!(error instanceof ApiError && error.status === 401))
        setNotice(
          'از حساب در این دستگاه خارج شدید. به دلیل خطای ارتباط، لغو نشست در سرور تأیید نشد.',
        );
    } finally {
      clear();
    }
  };
  const user = accessToken ? (profile.data ?? null) : null;
  return (
    <SessionContext.Provider
      value={{
        user,
        notice,
        token: accessToken,
        login,
        logout,
        refresh: profile.refetch,
        can: (permission) => !!user && (!permission || user.permissions.includes(permission)),
      }}
    >
      {children}
    </SessionContext.Provider>
  );
}
export function useSession() {
  const ctx = useContext(SessionContext);
  if (!ctx) throw new Error('Missing session provider');
  return ctx;
}
