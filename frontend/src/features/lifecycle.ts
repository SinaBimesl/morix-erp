import { nonnull, operation, type Operation, type Row } from '@/api/runtime';
import { apiPath, detailPath, type Module } from './modules';

// Only offer actions backed by an owning-context API. History is never deleted here.
export function removalAction(m: Module, row: Row): { title: string; op: Operation } | undefined {
  const path = detailPath(m);
  if (!path) return;
  const patch = operation('patch', path);
  const field =
    typeof row.is_active === 'boolean'
      ? 'is_active'
      : typeof row.is_archived === 'boolean'
        ? 'is_archived'
        : undefined;
  const endpoint = m.key === 'warranty-claims' ? operation('patch', path + '/archive') : patch;
  if (field && endpoint?.body && nonnull(endpoint.body).properties?.[field]) {
    if (m.key === 'warranty-claims' && !['approved', 'rejected'].includes(String(row.status)))
      return;
    const next = !row[field];
    return {
      title:
        field === 'is_active'
          ? next
            ? 'فعال‌سازی'
            : 'غیرفعال‌سازی'
          : next
            ? 'بایگانی'
            : 'بازگرداندن از بایگانی',
      op: {
        ...endpoint,
        body: {
          type: 'object',
          properties: { [field]: { type: 'boolean', const: next } },
          required: [field],
        },
      },
    };
  }
  if (m.key === 'purchase-requests' && !row.is_cancelled && !row.order_id) {
    const cancel = operation('post', apiPath(m) + '/{request_id}/cancel');
    if (cancel) return { title: 'لغو درخواست', op: cancel };
  }
  const statusOp = m.key === 'finance' ? operation('patch', path + '/status') : patch;
  const status = String(row.status);
  const terminal = [
    'completed',
    'cancelled',
    'received',
    'handed_over',
    'fulfilled',
    'void',
    'approved',
    'rejected',
  ];
  // Received is an open repair stage, but a terminal purchase stage.
  const closed = terminal.includes(status) && !(m.key === 'repairs' && status === 'received');
  if (closed || !statusOp?.body) return;
  const body = nonnull(statusOp.body);
  const values = nonnull(body.properties?.status ?? {}).enum ?? [];
  const target = m.key === 'finance' ? 'void' : 'cancelled';
  if (!values.includes(target)) return;
  if (target === 'void' && String(row.paid_amount) && Number(row.paid_amount) !== 0) return;
  const properties = Object.fromEntries(
    Object.entries(body.properties ?? {}).filter(
      ([k]) => k === 'status' || body.required?.includes(k),
    ),
  );
  properties.status = { ...nonnull(properties.status), const: target };
  return {
    title: target === 'void' ? 'ابطال سند' : 'لغو سفارش',
    op: { ...statusOp, body: { ...body, properties } },
  };
}
