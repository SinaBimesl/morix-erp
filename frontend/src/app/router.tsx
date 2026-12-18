import { lazy, Suspense } from 'react';
import { createRootRoute, createRoute, createRouter, Outlet } from '@tanstack/react-router';
import { useSession } from './session';
import { Shell } from './shell';
import { Loading } from '@/components/feedback';
import { Login, Account } from '@/features/auth';
import { TemplatesPage } from '@/features/invoice-builder';
import { moduleByKey } from '@/features/modules';
import { ResourcePage, ResourceDetail, Denied } from '@/features/workspace';
const Dashboard = lazy(() =>
  import('@/features/dashboard').then((m) => ({ default: m.Dashboard })),
);
const Conversion = lazy(() =>
  import('@/features/conversion').then((m) => ({ default: m.Conversion })),
);
function Root() {
  const { user, token } = useSession();
  if (!token) return <Login />;
  if (!user) return <Loading />;
  if (user.must_change_password) return <Account required />;
  return (
    <Suspense fallback={<Loading />}>
      <Outlet />
    </Suspense>
  );
}
const root = createRootRoute({
  component: Root,
  notFoundComponent: () => <Denied message="صفحه پیدا نشد." />,
  errorComponent: () => (
    <div className="state">
      <h1>نمایش این صفحه انجام نشد.</h1>
      <p>صفحه را دوباره بارگذاری کنید. اگر مشکل ادامه داشت با مدیر سامانه تماس بگیرید.</p>
      <button className="button button-outline" onClick={() => window.location.reload()}>
        بارگذاری دوباره
      </button>
    </div>
  ),
});
const shell = createRoute({ getParentRoute: () => root, id: 'app', component: Shell });
const dashboard = createRoute({ getParentRoute: () => shell, path: '/', component: Dashboard });
const list = createRoute({
  getParentRoute: () => shell,
  path: '/modules/$module',
  component: () => {
    const { module } = list.useParams();
    const m = moduleByKey(module);
    if (module === 'invoice-templates') return <TemplatesPage />;
    return m ? <ResourcePage key={module} module={m} /> : <Denied message="صفحه پیدا نشد." />;
  },
});
const detail = createRoute({
  getParentRoute: () => shell,
  path: '/modules/$module/$id',
  component: () => {
    const { module, id } = detail.useParams();
    const m = moduleByKey(module);
    return m ? (
      <ResourceDetail key={module + id} module={m} id={id} />
    ) : (
      <Denied message="صفحه پیدا نشد." />
    );
  },
});
const account = createRoute({
  getParentRoute: () => shell,
  path: '/account',
  component: () => <Account />,
});
const conversion = createRoute({
  getParentRoute: () => shell,
  path: '/conversion',
  component: Conversion,
});
export const router = createRouter({
  routeTree: root.addChildren([shell.addChildren([dashboard, list, detail, account, conversion])]),
  defaultPreload: 'intent',
});
declare module '@tanstack/react-router' {
  interface Register {
    router: typeof router;
  }
}
