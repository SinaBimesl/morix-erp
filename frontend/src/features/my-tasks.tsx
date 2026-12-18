import { useQuery } from '@tanstack/react-query';
import { Link } from '@tanstack/react-router';
import { execute, operation, rows } from '@/api/runtime';
import { useSession } from '@/app/session';
import { Failure, Loading } from '@/components/feedback';
import { Value } from './value';

export function MyTasks() {
  const { can } = useSession();
  const query = useQuery({
    queryKey: ['dashboard-tasks'],
    enabled: can('tasks.read'),
    queryFn: ({ signal }) =>
      execute(operation('get', '/api/v1/tasks'), {}, undefined, { limit: 10 }, signal),
  });
  if (!can('tasks.read')) return null;
  return (
    <section className="surface detail-surface">
      <h2>وظایف من</h2>
      <p>
        <Link to="/modules/$module" params={{ module: 'tasks' }}>
          مشاهده و مدیریت وظایف
        </Link>
      </p>
      {query.isPending ? (
        <Loading />
      ) : query.isError ? (
        <Failure error={query.error} retry={() => void query.refetch()} />
      ) : rows(query.data).length ? (
        <ul className="task-list">
          {rows(query.data).map((row) => (
            <li key={String(row.id)}>
              <Link to="/modules/$module/$id" params={{ module: 'tasks', id: String(row.id) }}>
                {String(row.title)}
              </Link>
              <Value field="status" value={row.status} />{' '}
              <Value field="priority" value={row.priority} />
              <Value field="deadline" value={row.deadline} />
            </li>
          ))}
        </ul>
      ) : (
        <p className="muted">وظیفه‌ای ثبت نشده است.</p>
      )}
    </section>
  );
}
