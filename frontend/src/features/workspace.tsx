import { useCallback, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from '@tanstack/react-router';
import { Plus, RefreshCw, Search, ArrowRight, SlidersHorizontal } from 'lucide-react';
import {
  execute,
  rows,
  total,
  operation,
  type Operation,
  type Row,
  type Schema,
  nonnull,
} from '@/api/runtime';
import { useSession, queryClient } from '@/app/session';
import { persianDigits } from '@/lib/i18n';
import { Button } from '@/components/ui/button';
import { Dialog } from '@/components/ui/dialog';
import { Failure, Loading } from '@/components/feedback';
import { DataTable } from '@/components/data-table';
import { ActionForm } from './forms';
import { Value, Details, rowName } from './value';
import {
  apiPath,
  detailOperation,
  detailPath,
  listOperation,
  pathValues,
  childOperations,
  actionTitle,
  type Module,
} from './modules';
import { FormProvider, useForm } from 'react-hook-form';
import { Fields } from './forms';
import Decimal from 'decimal.js';
import { money } from '@/lib/i18n';
import { InvoiceBuilder } from './invoice-builder';
import { removalAction } from './lifecycle';
import { validator } from './validation';

const emptyRows: Row[] = [];
export function ResourcePage({ module: m }: { module: Module }) {
  const { can } = useSession();
  const op = listOperation(m);
  const [offset, setOffset] = useState(0);
  const [limit, setLimit] = useState(25);
  const [filters, setFilters] = useState<Record<string, unknown>>({});
  const [search, setSearch] = useState('');
  const [create, setCreate] = useState(false);
  const [inspected, setInspected] = useState<Row | null>(null);
  const [filterOpen, setFilterOpen] = useState(false);
  const query = useQuery({
    queryKey: ['list', m.key, offset, limit, filters],
    queryFn: ({ signal }) => execute(op, {}, undefined, { ...filters, limit, offset }, signal),
    enabled: can(op.permission),
  });
  const createOp = operation('post', apiPath(m));
  const data = rows(query.data);
  const filtered = search
    ? data.filter((row) =>
        Object.values(row).some((value) =>
          String(value ?? '')
            .toLocaleLowerCase()
            .includes(search.toLocaleLowerCase()),
        ),
      )
    : data;
  const render = useCallback(
    (field: string, value: unknown) => <Value {...{ field, value, current: m }} />,
    [m],
  );
  const hasDetail = !!detailOperation(m);
  const actions = useCallback(
    (row: Row) =>
      m.key === 'maintenance-due' && row.equipment_id ? (
        <Button asChild variant="ghost">
          <Link
            to="/modules/$module/$id"
            params={{ module: 'equipment', id: String(row.equipment_id) }}
          >
            مشاهده تجهیز و ثبت سرویس
          </Link>
        </Button>
      ) : hasDetail ? (
        <Button variant="ghost" asChild>
          <Link to="/modules/$module/$id" params={{ module: m.key, id: String(row.id) }}>
            مشاهده
          </Link>
        </Button>
      ) : (
        <Button variant="ghost" onClick={() => setInspected(row)}>
          جزئیات
        </Button>
      ),
    [m.key, hasDetail],
  );
  const filtersSchema: Schema = {
    type: 'object',
    properties: Object.fromEntries(
      op.parameters
        .filter((p) => p.in === 'query' && !['limit', 'offset'].includes(p.name))
        .map((p) => [p.name, p.schema]),
    ),
  };
  if (!can(op.permission))
    return createOp && can(createOp.permission) ? (
      <>
        <header className="page-heading">
          <h1>{m.title}</h1>
          <Button onClick={() => setCreate(true)}>
            <Plus size={19} />
            ثبت {m.singular}
          </Button>
        </header>
        <p className="context-note">مجوز ثبت دارید. مشاهده فهرست به مجوز جداگانه نیاز دارد.</p>
        <Dialog open={create} onOpenChange={setCreate} title={'ثبت ' + m.singular}>
          <ActionForm op={createOp} current={m} onSuccess={() => setCreate(false)} />
        </Dialog>
      </>
    ) : (
      <Denied />
    );
  return (
    <>
      <header className="page-heading">
        <div>
          <p className="eyebrow">{m.group}</p>
          <h1>{m.title}</h1>
        </div>
        {createOp && can(createOp.permission) && (
          <Button onClick={() => setCreate(true)}>
            <Plus size={19} />
            ثبت {m.singular}
          </Button>
        )}
      </header>
      {m.hint && <p className="context-note">{m.hint}</p>}
      <section className="surface">
        <div className="toolbar">
          <div className="search-box">
            <Search size={19} aria-hidden="true" />
            <input
              aria-label="جستجو در این صفحه"
              placeholder="جستجو در این صفحه…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <div className="toolbar-actions">
            {Object.keys(filtersSchema.properties!).length > 0 && (
              <Button variant="outline" onClick={() => setFilterOpen(true)}>
                <SlidersHorizontal size={18} />
                فیلترها
                {Object.keys(filters).length
                  ? ` (${persianDigits(Object.keys(filters).length)})`
                  : ''}
              </Button>
            )}
            <Button
              variant="ghost"
              size="icon"
              aria-label="تازه کردن فهرست"
              disabled={query.isFetching}
              onClick={() => void query.refetch()}
            >
              <RefreshCw size={18} />
            </Button>
          </div>
        </div>
        {query.isPending ? (
          <Loading />
        ) : query.isError ? (
          <Failure error={query.error} retry={() => void query.refetch()} />
        ) : (
          <>
            <DataTable
              data={filtered}
              columns={m.columns}
              render={render}
              action={actions}
              caption={m.title}
            />
            <div className="pagination">
              <span>
                {persianDigits(total(query.data))} مورد{search ? ' · جستجو فقط در صفحه فعلی' : ''}
              </span>
              {!Array.isArray(query.data) && (
                <div className="pagination-controls">
                  <label htmlFor="page-size">ردیف در صفحه</label>
                  <select
                    aria-label="ردیف در صفحه"
                    id="page-size"
                    value={limit}
                    onChange={(e) => {
                      setLimit(Number(e.target.value));
                      setOffset(0);
                    }}
                  >
                    {[25, 50, 100].map((size) => (
                      <option key={size} value={size}>
                        {persianDigits(size)}
                      </option>
                    ))}
                  </select>
                  <Button
                    variant="outline"
                    disabled={!offset || query.isFetching}
                    onClick={() => setOffset(Math.max(0, offset - limit))}
                  >
                    قبلی
                  </Button>
                  <span>{persianDigits(Math.floor(offset / limit) + 1)}</span>
                  <Button
                    variant="outline"
                    disabled={offset + limit >= total(query.data) || query.isFetching}
                    onClick={() => setOffset(offset + limit)}
                  >
                    بعدی
                  </Button>
                </div>
              )}
            </div>
          </>
        )}
      </section>
      <Dialog
        open={!!inspected}
        onOpenChange={(open) => {
          if (!open) setInspected(null);
        }}
        title="جزئیات مورد"
      >
        {inspected && <Details data={inspected} current={m} />}
      </Dialog>
      {createOp && (
        <Dialog open={create} onOpenChange={setCreate} title={'ثبت ' + m.singular}>
          <ActionForm op={createOp} current={m} onSuccess={() => setCreate(false)} />
        </Dialog>
      )}
      <Dialog open={filterOpen} onOpenChange={setFilterOpen} title={'فیلتر ' + m.title}>
        <Filters
          source={filtersSchema}
          initial={filters}
          current={m}
          onApply={(values) => {
            setFilters(values);
            setOffset(0);
            setFilterOpen(false);
          }}
        />
      </Dialog>
    </>
  );
}
function Filters({
  source,
  initial,
  current,
  onApply,
}: {
  source: Schema;
  initial: Row;
  current: Module;
  onApply: (values: Row) => void;
}) {
  const form = useForm({ defaultValues: initial });
  return (
    <FormProvider {...form}>
      <form
        onSubmit={form.handleSubmit((values) => {
          const parsed = validator(source).safeParse(values);
          if (parsed.success) onApply(parsed.data as Row);
          else
            for (const error of parsed.error.issues)
              form.setError(error.path.join('.'), { message: error.message });
        })}
      >
        <div className="form-grid">
          <Fields source={source} current={current} />
        </div>
        <div className="form-footer">
          <Button type="submit">اعمال فیلتر</Button>
          <Button type="button" variant="outline" onClick={() => onApply({})}>
            پاک کردن فیلترها
          </Button>
        </div>
      </form>
    </FormProvider>
  );
}
export function ResourceDetail({ module: m, id }: { module: Module; id: string }) {
  const { can } = useSession();
  const op = detailOperation(m);
  const [invoiceOpen, setInvoiceOpen] = useState(false);
  const [active, setActive] = useState<{
    op: Operation;
    path: Record<string, string>;
    initial?: Row;
  } | null>(null);
  const query = useQuery({
    queryKey: ['detail', m.key, id],
    queryFn: ({ signal }) => execute(op!, pathValues(op!, id), undefined, undefined, signal),
    enabled: !!op && can(op.permission),
  });
  if (!op) return <Denied message="این نشانی در دسترس نیست." />;
  if (!can(op.permission)) return <Denied />;
  const data = query.data as Row | undefined;
  const child = childOperations(m);
  const removal = data ? removalAction(m, data) : undefined;
  const direct = [
    operation('patch', detailPath(m)!),
    operation('delete', detailPath(m)!),
    ...child.filter((o) => o.method !== 'get' && (o.path.match(/\{/g)?.length ?? 0) === 1),
    ...child.filter((o) => o.path.includes('/members/')),
  ].filter((o): o is Operation => !!o && !o.path.endsWith('/presentation') && can(o.permission));
  const related = child.filter(
    (o) =>
      !o.path.endsWith('/presentation') &&
      o.method === 'get' &&
      (o.path.match(/\{/g)?.length ?? 0) === 1,
  );
  return (
    <>
      <Button asChild variant="ghost">
        <Link to="/modules/$module" params={{ module: m.key }}>
          <ArrowRight size={18} />
          بازگشت به {m.title}
        </Link>
      </Button>
      <header className="page-heading">
        <div>
          <p className="eyebrow">{m.title}</p>
          <h1>{data && rowName(data) !== data.id ? rowName(data) : m.singular}</h1>
        </div>
        <Button variant="outline" onClick={() => void query.refetch()}>
          <RefreshCw size={17} />
          تازه کردن
        </Button>
      </header>
      {m.hint && <p className="context-note">{m.hint}</p>}
      {query.isPending ? (
        <Loading />
      ) : query.isError ? (
        <Failure error={query.error} retry={() => void query.refetch()} />
      ) : (
        data && (
          <>
            <div className="detail-actions">
              {m.key === 'finance' && data.kind === 'invoice' && (
                <Button onClick={() => setInvoiceOpen(true)}>طراحی و چاپ فاکتور</Button>
              )}
              {removal && can(removal.op.permission) && (
                <Button
                  variant="destructive"
                  onClick={() =>
                    setActive({ op: removal.op, path: pathValues(removal.op, id), initial: data })
                  }
                >
                  {removal.title}
                </Button>
              )}
              {direct.map((action) => (
                <Button
                  key={action.method + action.path}
                  variant={action.method === 'delete' ? 'destructive' : 'outline'}
                  onClick={() =>
                    setActive({ op: action, path: pathValues(action, id), initial: data })
                  }
                >
                  {action.path === op.path
                    ? action.method === 'delete'
                      ? 'حذف'
                      : 'ویرایش'
                    : actionTitle(action)}
                </Button>
              ))}
            </div>
            <section className="surface detail-surface">
              <h2>مشخصات</h2>
              <Details data={data} current={m} />
            </section>
            {related.map((relation) => (
              <Related
                key={relation.path}
                op={relation}
                id={id}
                current={m}
                operations={child}
                onAction={(action, path, initial) => setActive({ op: action, path, initial })}
              />
            ))}
          </>
        )
      )}
      <Dialog open={invoiceOpen} onOpenChange={setInvoiceOpen} title="طراحی و چاپ فاکتور">
        {data && invoiceOpen && <InvoiceBuilder record={data} />}
      </Dialog>
      <Dialog
        open={!!active}
        onOpenChange={(open) => {
          if (!open) setActive(null);
        }}
        title={
          active
            ? active.op.path === op.path
              ? (active.op.method === 'delete' ? 'حذف ' : 'ویرایش ') + m.singular
              : actionTitle(active.op)
            : ''
        }
      >
        {active && (
          <ActionForm
            op={withTransitions(active.op, m, data)}
            record={data}
            path={active.path}
            initial={
              active.op.method === 'patch' ? active.initial : initialForAction(active.op, data)
            }
            current={m}
            onSuccess={() => setActive(null)}
          />
        )}
      </Dialog>
    </>
  );
}
function initialForAction(op: Operation, row?: Row): Row {
  if (op.path.endsWith('/assignees') && row)
    return {
      assignee_ids: queryClient.getQueryData(['related', op.path, String(row.id), 0]) ?? [],
    };
  if (op.path.endsWith('/payments') && row) return { currency: row.currency };
  if (op.method === 'put' && row)
    return {
      ...row,
      role_ids: Array.isArray(row.roles) ? row.roles.map((r) => (r as Row).id) : [],
    };
  return {};
}
export function withTransitions(op: Operation, m: Module, data?: Row): Operation {
  if (!op.body || !data?.status) return op;
  const transitions: Record<string, Record<string, string[]>> = {
    tasks: {
      pending: ['in_progress', 'completed', 'cancelled'],
      in_progress: ['pending', 'completed', 'cancelled'],
      completed: [],
      cancelled: [],
    },
    repairs: {
      received: ['diagnosed', 'cancelled'],
      diagnosed: ['approved', 'cancelled'],
      approved: ['in_progress', 'cancelled'],
      in_progress: ['quality_control', 'cancelled'],
      quality_control: ['in_progress', 'ready_for_handover', 'cancelled'],
      ready_for_handover: ['handed_over', 'cancelled'],
      completed: [],
      handed_over: [],
      cancelled: [],
    },
    production: {
      planned: ['in_progress', 'cancelled'],
      in_progress: ['completed', 'cancelled'],
      completed: [],
      cancelled: [],
    },
    sales: { open: ['fulfilled', 'cancelled'], fulfilled: [], cancelled: [] },
    'purchase-orders': { ordered: ['received', 'cancelled'], received: [], cancelled: [] },
    'warranty-claims': {
      submitted: ['in_review'],
      in_review: ['approved', 'rejected'],
      approved: [],
      rejected: [],
    },
    finance: { draft: ['open', 'void'], open: ['void'], void: [] },
  };
  const allowed = transitions[m.key]?.[String(data.status)];
  const body = nonnull(op.body);
  if (!allowed || !body.properties?.status) return op;
  return {
    ...op,
    body: {
      ...body,
      properties: {
        ...body.properties,
        status: { ...nonnull(body.properties.status), enum: [String(data.status), ...allowed] },
      },
    },
  };
}
function Related({
  op,
  id,
  current,
  operations,
  onAction,
}: {
  op: Operation;
  id: string;
  current: Module;
  operations: Operation[];
  onAction: (op: Operation, path: Record<string, string>, initial?: Row) => void;
}) {
  const { can } = useSession();
  const [offset, setOffset] = useState(0);
  const query = useQuery({
    queryKey: ['related', op.path, id, offset],
    queryFn: ({ signal }) =>
      execute(op, pathValues(op, id), undefined, { limit: 25, offset }, signal),
    enabled: can(op.permission),
  });
  const data = query.data ? rows(query.data) : emptyRows;
  const scalarList = op.path.endsWith('/assignees');
  const costs = op.path.endsWith('/costs');
  const currencyTotals: Record<string, Decimal> = {};
  if (costs)
    for (const row of data)
      currencyTotals[String(row.currency)] = (
        currencyTotals[String(row.currency)] ?? new Decimal(0)
      ).plus(String(row.amount));
  const columns = op.path.endsWith('/worklog')
    ? [
        'kind',
        'note',
        'quantity',
        'unit',
        'stock_item_id',
        'staff_id',
        'actor_id',
        'performed_at',
        'recorded_at',
      ]
    : data.length
      ? Object.keys(data[0])
          .filter(
            (k) =>
              ![
                'id',
                'request_id',
                'equipment_id',
                'record_id',
                'item_id',
                'order_id',
                'details',
              ].includes(k),
          )
          .slice(0, 6)
      : [];
  const render = useCallback(
    (field: string, value: unknown) => <Value field={field} value={value} current={current} />,
    [current],
  );
  const nested = operations.filter((o) => o.method !== 'get' && o.path.startsWith(op.path + '/{'));
  const action = useCallback(
    (row: Row) => (
      <div className="row-actions">
        {nested
          .filter((o) => can(o.permission))
          .map((o) => (
            <Button
              key={o.path + o.method}
              variant="ghost"
              onClick={() => {
                const params = pathValues(o, id);
                const second = [...o.path.matchAll(/\{([^}]+)\}/g)][1]?.[1];
                if (second) params[second] = String(row.id ?? row.user_id);
                onAction(o, params, row);
              }}
            >
              {actionTitle(o)}
            </Button>
          ))}
      </div>
    ),
    [nested, can, id, onAction],
  );
  return (
    <section className="surface related-surface">
      <h2>{actionTitle(op)}</h2>
      {query.isPending ? (
        <Loading />
      ) : query.isError ? (
        <Failure error={query.error} retry={() => void query.refetch()} />
      ) : (
        <>
          {scalarList ? (
            <div className="row-actions">
              {(query.data as string[]).map((id) => (
                <span className="badge" key={id}>
                  <Value field="user_id" value={id} />
                </span>
              ))}
              {!data.length && <span>مسئولی تعیین نشده است.</span>}
            </div>
          ) : op.path.endsWith('/history') ? (
            <ol className="workflow-timeline">
              {data.map((event) => (
                <li key={String(event.id)}>
                  <Value field="status" value={event.status} />{' '}
                  <Value field="recorded_at" value={event.recorded_at} />
                  <Value field="actor_id" value={event.actor_id} />
                  <p>{String(event.note ?? '')}</p>
                  {event.completed_quantity !== undefined && (
                    <p>
                      مقدار تکمیل:{' '}
                      <Value field="completed_quantity" value={event.completed_quantity} />
                    </p>
                  )}
                </li>
              ))}
            </ol>
          ) : (
            <DataTable
              data={data}
              columns={columns}
              render={render}
              action={nested.length ? action : undefined}
              caption={actionTitle(op)}
            />
          )}
          {costs && (
            <div className="context-note">
              <p>هزینه داخلی؛ مبلغ مشتری در اسناد مالی ثبت می‌شود.</p>
              {Object.entries(currencyTotals).map(([currency, amount]) => (
                <p key={currency}>{money(amount.toFixed(), currency)}</p>
              ))}
            </div>
          )}
          {!Array.isArray(query.data) && (
            <div className="pagination">
              <span>{persianDigits(total(query.data))} مورد</span>
              <Button variant="outline" disabled={!offset} onClick={() => setOffset(offset - 25)}>
                قبلی
              </Button>
              <Button
                variant="outline"
                disabled={offset + 25 >= total(query.data)}
                onClick={() => setOffset(offset + 25)}
              >
                بعدی
              </Button>
            </div>
          )}
        </>
      )}
    </section>
  );
}
export function Denied({ message = 'مجوز مشاهده این بخش را ندارید.' }: { message?: string }) {
  return (
    <div className="state">
      <h1>{message}</h1>
      <p>برای بررسی دسترسی با مدیر سامانه تماس بگیرید.</p>
      <Button variant="outline" asChild>
        <Link to="/">بازگشت به پیشخوان</Link>
      </Button>
    </div>
  );
}
