import createClient from 'openapi-fetch';
import type { paths } from './schema';
let token: string | null = null;
export const setToken = (value: string | null) => {
  token = value;
};
export const client = createClient<paths>({ baseUrl: '' });
export class ApiError extends Error {
  constructor(
    public status: number,
    public requestId: string | null,
    public detail: unknown,
  ) {
    super(
      status === 401
        ? 'نشست شما معتبر نیست. دوباره وارد شوید.'
        : status === 403
          ? 'مجوز انجام این کار را ندارید.'
          : status === 404
            ? 'این مورد در دسترس نیست.'
            : status === 409
              ? 'اطلاعات تغییر کرده یا این عملیات در وضعیت فعلی مجاز نیست. اطلاعات را تازه کنید.'
              : status === 422
                ? 'اطلاعات وارد شده معتبر نیست.'
                : status === 429
                  ? 'تعداد تلاش‌ها زیاد است. کمی بعد دوباره تلاش کنید.'
                  : status >= 500
                    ? 'سرویس موقتاً در دسترس نیست.'
                    : status === 0
                      ? 'ارتباط با سرور برقرار نشد. اتصال را بررسی کنید.'
                      : 'عملیات انجام نشد.',
    );
  }
}
export let authFailure: (status: number) => void = () => {};
export function onAuthFailure(handler: typeof authFailure) {
  authFailure = handler;
}
client.use({
  onRequest({ request }) {
    if (token) request.headers.set('Authorization', 'Bearer ' + token);
    request.headers.set('Accept', 'application/json');
    return request;
  },
  async onResponse({ request, response }) {
    if (!response.ok) {
      let detail: unknown;
      try {
        detail = await response.clone().json();
      } catch {
        detail = undefined;
      }
      if (
        (response.status === 401 || response.status === 403) &&
        request.headers.get('Authorization') === (token ? 'Bearer ' + token : null)
      )
        authFailure(response.status);
      throw new ApiError(response.status, response.headers.get('X-Request-ID'), detail);
    }
  },
  onError() {
    return new ApiError(0, null, undefined);
  },
});
