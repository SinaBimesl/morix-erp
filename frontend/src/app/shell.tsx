import { useState } from 'react';
import { Link, Outlet, useLocation } from '@tanstack/react-router';
import {
  LayoutDashboard,
  Menu,
  LogOut,
  UserRound,
  Wrench,
  Package,
  SlidersHorizontal,
  ShieldCheck,
  Wallet,
  ChevronLeft,
} from 'lucide-react';
import * as Dialog from '@radix-ui/react-dialog';
import { Button } from '@/components/ui/button';
import { useSession } from './session';
import { modules, canEnter } from '@/features/modules';
const icons: Record<string, typeof Wrench> = {
  'عملیات کارگاه': Wrench,
  'تأمین و تولید': Package,
  'ضمانت و مالی': Wallet,
  'اطلاعات پایه': SlidersHorizontal,
  مدیریت: ShieldCheck,
};
function Navigation({ close }: { close?: () => void }) {
  const { can } = useSession();
  const location = useLocation();
  return (
    <>
      <Link className="brand" to="/" onClick={close}>
        <img src="/brand/logo.png" alt="موریکس" width="178" height="75" />
        <span>مدیریت یکپارچهٔ کارگاه</span>
      </Link>
      <nav aria-label="منوی اصلی">
        <Link
          to="/"
          className={'nav-link ' + (location.pathname === '/' ? 'nav-active' : '')}
          onClick={close}
        >
          <LayoutDashboard size={20} />
          پیشخوان
        </Link>
        {Object.entries(
          modules.reduce<Record<string, typeof modules>>((groups, m) => {
            (groups[m.group] ??= []).push(m);
            return groups;
          }, {}),
        ).map(([group, items]) => {
          const allowed = items!.filter((m) => canEnter(m, can));
          const Icon = icons[group];
          return allowed.length ? (
            <div className="nav-group" key={group}>
              <p>
                <Icon size={15} />
                {group}
              </p>
              {allowed.map((m) => (
                <Link
                  className={
                    'nav-link ' +
                    (location.pathname.startsWith('/modules/' + m.key) ? 'nav-active' : '')
                  }
                  to="/modules/$module"
                  params={{ module: m.key }}
                  key={m.key}
                  onClick={close}
                >
                  {m.title}
                  <ChevronLeft size={15} />
                </Link>
              ))}
            </div>
          ) : null;
        })}
        {can('finance.read') && (
          <Link className="nav-link" to="/conversion" onClick={close}>
            تبدیل ریال و تومان
          </Link>
        )}
      </nav>
      <div className="sidebar-footer">
        <span className="online-dot" />
        فضای داخلی موریکس <bdi>V1</bdi>
      </div>
    </>
  );
}
export function Shell() {
  const { user, logout } = useSession();
  const [open, setOpen] = useState(false);
  return (
    <div className="app-shell">
      <a className="skip-link" href="#main">
        رفتن به محتوای اصلی
      </a>
      <aside className="sidebar">
        <Navigation />
      </aside>
      <div className="workspace">
        <header className="topbar">
          <div className="topbar-start">
            <Dialog.Root open={open} onOpenChange={setOpen}>
              <Dialog.Trigger asChild>
                <Button
                  className="mobile-menu"
                  variant="ghost"
                  size="icon"
                  aria-label="باز کردن منو"
                >
                  <Menu size={23} />
                </Button>
              </Dialog.Trigger>
              <Dialog.Portal>
                <Dialog.Overlay className="dialog-overlay" />
                <Dialog.Content className="mobile-sidebar" aria-describedby={undefined}>
                  <Dialog.Title className="sr-only">منوی کارگاه</Dialog.Title>
                  <Dialog.Close asChild>
                    <Button className="mobile-close" variant="outline">
                      بستن منو
                    </Button>
                  </Dialog.Close>
                  <Navigation close={() => setOpen(false)} />
                </Dialog.Content>
              </Dialog.Portal>
            </Dialog.Root>
            <span className="workspace-name">کارگاه موریکس</span>
            <span className="topbar-divider" />
            <span className="muted">مدیریت عملیات</span>
          </div>
          <div className="account-actions">
            <Link className="profile-link" to="/account" aria-label="حساب کاربری من">
              <span className="avatar">
                <UserRound size={19} />
              </span>
              <span>{user?.full_name}</span>
            </Link>
            <Button
              variant="ghost"
              size="icon"
              aria-label="خروج از حساب"
              onClick={() => void logout()}
            >
              <LogOut size={20} />
            </Button>
          </div>
        </header>
        <main id="main" tabIndex={-1} className="main-content">
          <Outlet />
        </main>
        <footer className="workspace-footer">
          موریکس · مدیریت کارگاه <span>نسخهٔ اول</span>
        </footer>
      </div>
    </div>
  );
}
