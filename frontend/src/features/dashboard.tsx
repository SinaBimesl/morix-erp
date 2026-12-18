import { useQuery } from '@tanstack/react-query';
import { Link } from '@tanstack/react-router';
import { ArrowUpLeft, Wrench, Factory, ShoppingCart, Package, Plus, Clock3 } from 'lucide-react';
import { client } from '@/api/client';
import { useSession } from '@/app/session';
import { execute, operation, rows } from '@/api/runtime';
import { Button } from '@/components/ui/button';
import { Failure, Loading } from '@/components/feedback';
import { persianDigits, valueLabel, displayDate } from '@/lib/i18n';
import { MyTasks } from './my-tasks';
import { Value } from './value';
export function Dashboard() {
  const { user, can } = useSession();
  const workload = useQuery({
    queryKey: ['workload'],
    queryFn: async ({ signal }) => (await client.GET('/api/v1/reports/workload', { signal })).data!,
    enabled: can('reports.read'),
  });
  const recent = useQuery({
    queryKey: ['recent-repairs'],
    queryFn: ({ signal }) =>
      execute(
        operation('get', '/api/v1/repair-orders'),
        {},
        undefined,
        { limit: 5, offset: 0 },
        signal,
      ),
    enabled: can('repairs.read'),
  });
  const due = useQuery({
    queryKey: ['due-count'],
    queryFn: ({ signal }) =>
      execute(
        operation('get', '/api/v1/equipment/maintenance-due'),
        {},
        undefined,
        { limit: 5, offset: 0 },
        signal,
      ),
    enabled: can('maintenance.read'),
  });
  const summaries = [
    {
      key: 'repairs',
      title: 'تعمیرات',
      icon: Wrench,
      states: [
        'received',
        'diagnosed',
        'approved',
        'in_progress',
        'quality_control',
        'ready_for_handover',
      ],
    },
    { key: 'production', title: 'تولید', icon: Factory, states: ['planned', 'in_progress'] },
    { key: 'purchasing', title: 'سفارش‌های خرید', icon: ShoppingCart, states: ['ordered'] },
    { key: 'sales', title: 'فروش', icon: Package, states: ['open'] },
  ];
  return (
    <>
      <header className="page-heading">
        <div>
          <p className="eyebrow">نمای کلی کارگاه</p>
          <h1>سلام، {user?.full_name}</h1>
          <p className="muted">کارهای امروز را از اینجا دنبال کنید.</p>
        </div>
        <span className="today-date">
          {new Intl.DateTimeFormat('fa-IR-u-ca-persian', {
            dateStyle: 'full',
            timeZone: 'Asia/Tehran',
          }).format(new Date())}
        </span>
      </header>
      <MyTasks />
      <section className="quick-actions" aria-label="دسترسی سریع">
        {[
          { grant: 'repairs.read', key: 'repairs', title: 'پذیرش و پیگیری تعمیر', icon: Wrench },
          { grant: 'customers.read', key: 'customers', title: 'اطلاعات مشتریان', icon: Plus },
          {
            grant: 'maintenance.read',
            key: 'maintenance-due',
            title: 'کارهای نگهداری',
            icon: Clock3,
          },
        ]
          .filter((a) => can(a.grant))
          .map((a) => (
            <Link
              className="quick-action"
              key={a.key}
              to="/modules/$module"
              params={{ module: a.key }}
            >
              <a.icon size={22} />
              <span>{a.title}</span>
              <ArrowUpLeft size={17} />
            </Link>
          ))}
      </section>
      {can('reports.read') && (
        <>
          <div className="section-heading">
            <h2>کارهای در جریان</h2>
            <span className="muted">بر اساس آخرین وضعیت ثبت شده</span>
          </div>
          {workload.isPending ? (
            <Loading />
          ) : workload.isError ? (
            <Failure error={workload.error} retry={() => void workload.refetch()} />
          ) : (
            <div className="metrics">
              {summaries.map((s) => {
                const counts = workload.data![s.key as keyof typeof workload.data]!;
                return (
                  <article className="metric" key={s.key}>
                    <div className="metric-top">
                      <span>{s.title}</span>
                      <s.icon size={20} />
                    </div>
                    <strong>
                      {persianDigits(
                        s.states.reduce((sum, state) => sum + (counts[state] ?? 0), 0),
                      )}
                    </strong>
                    <p className="muted">مورد باز</p>
                    <div className="metric-breakdown">
                      {Object.entries(counts)
                        .filter(([, count]) => count > 0)
                        .map(([state, count]) => (
                          <span key={state}>
                            {valueLabel(state)} <bdi>{persianDigits(count)}</bdi>
                          </span>
                        ))}
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </>
      )}
      <div className="dashboard-grid">
        {can('repairs.read') && (
          <section className="surface">
            <div className="section-heading">
              <h2>آخرین پذیرش‌ها</h2>
              <Button asChild variant="ghost">
                <Link to="/modules/$module" params={{ module: 'repairs' }}>
                  همه تعمیرات <ArrowUpLeft size={16} />
                </Link>
              </Button>
            </div>
            {recent.isPending ? (
              <Loading />
            ) : recent.isError ? (
              <Failure error={recent.error} retry={() => void recent.refetch()} />
            ) : rows(recent.data).length ? (
              rows(recent.data).map((row) => (
                <Link
                  className="activity-row"
                  key={String(row.id)}
                  to="/modules/$module/$id"
                  params={{ module: 'repairs', id: String(row.id) }}
                >
                  <span className="activity-icon">
                    <Wrench size={19} />
                  </span>
                  <div>
                    <strong>{String(row.item_description)}</strong>
                    <small>{displayDate(String(row.created_at))}</small>
                  </div>
                  <Value field="status" value={row.status} />
                </Link>
              ))
            ) : (
              <p className="state">هنوز پذیرشی ثبت نشده است.</p>
            )}
          </section>
        )}
        {can('maintenance.read') && (
          <section className="surface">
            <div className="section-heading">
              <h2>موعدهای نگهداری</h2>
              <Button asChild variant="ghost">
                <Link to="/modules/$module" params={{ module: 'maintenance-due' }}>
                  مشاهده همه
                </Link>
              </Button>
            </div>
            {due.isPending ? (
              <Loading />
            ) : due.isError ? (
              <Failure error={due.error} retry={() => void due.refetch()} />
            ) : rows(due.data).length ? (
              rows(due.data).map((row, i) => (
                <div className="activity-row" key={String(row.id ?? i)}>
                  <Clock3 size={20} />
                  <div>
                    <Value field="equipment_id" value={row.equipment_id} />
                    <small>
                      <Value field="task_id" value={row.task_id} />
                    </small>
                  </div>
                  <Value field="next_due_at" value={row.next_due_at} />
                </div>
              ))
            ) : (
              <div className="state">
                <Clock3 size={28} />
                <p>کار نگهداری سررسید شده‌ای ندارید.</p>
              </div>
            )}
          </section>
        )}
      </div>
      {!can('reports.read') && !can('repairs.read') && !can('maintenance.read') && (
        <section className="surface state">
          <h2>به کارگاه موریکس خوش آمدید.</h2>
          <p>بخش‌های مجاز از منوی اصلی در دسترس هستند.</p>
        </section>
      )}
    </>
  );
}
