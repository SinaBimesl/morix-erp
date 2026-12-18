import { useQuery } from '@tanstack/react-query';
import { execute, rows, total, operation, type Row } from '@/api/runtime';
import { moduleByKey, listOperation, referenceModules, type Module } from './modules';
import { useSession } from '@/app/session';
export const rowName = (row: Row) =>
  String(
    row.title_fa ||
      row.name_fa ||
      row.title ||
      row.display_name ||
      row.full_name ||
      row.name ||
      row.item_reference ||
      row.description ||
      row.code ||
      row.item_description ||
      row.id ||
      '—',
  );
export function referenceModule(field: string, current?: Module) {
  return moduleByKey(
    ['parent_id', '__linked'].includes(field) ? (current?.key ?? '') : referenceModules[field],
  );
}
export function useReference(field: string, current?: Module) {
  const m = referenceModule(field, current);
  const op =
    m?.key === 'users'
      ? operation('get', '/api/v1/users/directory')
      : m
        ? listOperation(m)
        : undefined;
  const { can } = useSession();
  return useQuery({
    queryKey: ['reference', m?.key],
    enabled: !!op && can(op.permission),
    queryFn: async ({ signal }) => {
      const result: Row[] = [];
      let offset = 0;
      for (;;) {
        const data = await execute(
          op!,
          {},
          undefined,
          { limit: 200, offset, include_inactive: true, include_archived: true },
          signal,
        );
        const batch = rows(data);
        result.push(...batch);
        offset += batch.length;
        if (Array.isArray(data) || offset >= total(data) || !batch.length) break;
      }
      return result;
    },
    staleTime: 60_000,
  });
}
export function ReferenceValue({
  field,
  value,
  current,
}: {
  field: string;
  value: unknown;
  current?: Module;
}) {
  const ref = useReference(field, current);
  const found = ref.data?.find((r) => (r.id ?? r.code) === value);
  if (found) return <>{rowName(found)}</>;
  if (referenceModule(field, current)?.key === 'users')
    return (
      <span className="muted">
        {ref.isFetching ? 'در حال دریافت نام…' : 'نام کاربر در دسترس نیست'}
      </span>
    );
  return <bdi className="identifier">{String(value)}</bdi>;
}
