import type { Row } from '@/api/runtime';
import { label, valueLabel, exactNumber, displayDate } from '@/lib/i18n';
import { referenceModules, type Module } from './modules';
import { ReferenceValue, rowName } from './references';
export function Value({
  field,
  value,
  current,
}: {
  field: string;
  value: unknown;
  current?: Module;
}) {
  if (value === null || value === undefined || value === '')
    return <span className="muted">—</span>;
  if (typeof value === 'boolean')
    return (
      <span className={'badge ' + (value ? 'badge-success' : '')}>{value ? 'بله' : 'خیر'}</span>
    );
  if (referenceModules[field] || field === 'parent_id')
    return Array.isArray(value) ? (
      <>
        {value.map((v) => (
          <span className="badge" key={String(v)}>
            <ReferenceValue field={field} value={v} current={current} />
          </span>
        ))}
      </>
    ) : (
      <ReferenceValue field={field} value={value} current={current} />
    );
  if (
    typeof value === 'string' &&
    (/_at$/.test(field) || field === 'deadline' || ['valid_from', 'valid_until'].includes(field))
  ) {
    try {
      return <bdi>{displayDate(value)}</bdi>;
    } catch {
      return <bdi>{value}</bdi>;
    }
  }
  if (Array.isArray(value))
    return value.length ? (
      <div className="nested-values">
        {value.map((v, index) =>
          v && typeof v === 'object' ? (
            <div className="nested-card" key={String((v as Row).id ?? index)}>
              <Details data={v as Row} current={current} />
            </div>
          ) : (
            <span className="badge" key={String(v)}>
              {valueLabel(String(v))}
            </span>
          ),
        )}
      </div>
    ) : (
      <span className="muted">بدون مورد</span>
    );
  if (typeof value === 'object') return <Details data={value as Row} current={current} />;
  if (['status', 'kind', 'previous_status'].includes(field))
    return <span className={'badge status-' + value}>{valueLabel(String(value))}</span>;
  if (field === 'currency') return <bdi className="currency">{valueLabel(String(value))}</bdi>;
  if (
    typeof value === 'number' ||
    [
      'amount',
      'balance',
      'paid_amount',
      'delta',
      'balance_after',
      'source_amount',
      'converted_amount',
    ].includes(field)
  ) {
    try {
      return (
        <bdi dir="ltr" className="number">
          {exactNumber(String(value))}
        </bdi>
      );
    } catch {
      return <bdi>{String(value)}</bdi>;
    }
  }
  return (
    <span className={field === 'id' || field.endsWith('_id') ? 'identifier' : undefined}>
      <bdi>{valueLabel(String(value))}</bdi>
    </span>
  );
}
export function Details({ data, current }: { data: Row; current?: Module }) {
  return (
    <dl className="detail-grid">
      {Object.entries(data)
        .filter(([k]) => !['access_token', 'password', 'token_type', 'request_id'].includes(k))
        .map(([key, value]) => (
          <div
            key={key}
            className={
              Array.isArray(value) || (value && typeof value === 'object')
                ? 'detail-wide'
                : undefined
            }
          >
            <dt>{label(key)}</dt>
            <dd>
              <Value field={key} value={value} current={current} />
            </dd>
          </div>
        ))}
    </dl>
  );
}
export { rowName };
