import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { LockKeyhole, Eye, EyeOff } from 'lucide-react';
import { useSession } from '@/app/session';
import { Button } from '@/components/ui/button';
import { Failure } from '@/components/feedback';
import { ActionForm } from './forms';
import { operation } from '@/api/runtime';
import { Details } from './value';
export function Login() {
  const { login, notice } = useSession();
  const form = useForm<{ username: string; password: string }>();
  const [error, setError] = useState<unknown>();
  const [visible, setVisible] = useState(false);
  return (
    <main className="login-page" id="main">
      <section className="login-brand">
        <img src="/brand/logo.png" alt="موریکس" width="320" height="136" />
        <div>
          <p className="eyebrow">سامانهٔ مدیریت کارگاه</p>
          <h1>هر روز، هماهنگ‌تر.</h1>
          <p>تعمیرات، تولید و کارهای روزانهٔ کارگاه را از یک جا دنبال کنید.</p>
        </div>
        <p className="login-footer">موریکس · سامانهٔ داخلی کارکنان</p>
      </section>
      <section className="login-form-area">
        <form
          className="login-form"
          onSubmit={form.handleSubmit(async (values) => {
            setError(undefined);
            const parsed = z
              .object({ username: z.string().min(1), password: z.string().min(1) })
              .safeParse(values);
            if (!parsed.success) {
              form.setError('root', { message: 'نام کاربری و رمز عبور را وارد کنید.' });
              return;
            }
            try {
              await login(values.username, values.password);
            } catch (e) {
              setError(e);
            }
          })}
        >
          <div className="login-icon">
            <LockKeyhole size={24} />
          </div>
          <h2>ورود به کارگاه</h2>
          {notice && (
            <p role="status" className="context-note">
              {notice}
            </p>
          )}
          <p className="muted">با حساب کاربری سازمانی خود وارد شوید.</p>
          <div className="field">
            <label htmlFor="username">نام کاربری</label>
            <input
              id="username"
              autoComplete="username"
              dir="ltr"
              {...form.register('username', { required: true })}
              required
              autoFocus
            />
          </div>
          <div className="field">
            <label htmlFor="password">رمز عبور</label>
            <div className="password-input">
              <input
                id="password"
                autoComplete="current-password"
                type={visible ? 'text' : 'password'}
                dir="ltr"
                {...form.register('password', { required: true })}
                required
              />
              <Button
                type="button"
                variant="ghost"
                size="icon"
                aria-label={visible ? 'پنهان کردن رمز' : 'نمایش رمز'}
                onClick={() => setVisible(!visible)}
              >
                {visible ? <EyeOff size={19} /> : <Eye size={19} />}
              </Button>
            </div>
          </div>
          {form.formState.errors.root && (
            <p role="alert" className="field-error">
              {form.formState.errors.root.message}
            </p>
          )}
          {error !== undefined && <Failure error={error} />}
          <Button className="login-submit" disabled={form.formState.isSubmitting} type="submit">
            {form.formState.isSubmitting ? 'در حال ورود…' : 'ورود به سامانه'}
          </Button>
          <p className="hint">
            برای بازیابی دسترسی با مدیر سامانه تماس بگیرید. پس از بستن یا بارگذاری دوبارهٔ صفحه، ورود
            مجدد لازم است.
          </p>
        </form>
      </section>
    </main>
  );
}
export function Account({ required = false }: { required?: boolean }) {
  const { user, refresh, logout } = useSession();
  const [saved, setSaved] = useState(false);
  return (
    <div className={required ? 'restricted-account' : ''}>
      <header className="page-heading">
        <div>
          <p className="eyebrow">حساب کاربری</p>
          <h1>{required ? 'رمز عبور خود را تغییر دهید' : 'حساب من'}</h1>
        </div>
        {required && (
          <Button variant="outline" onClick={() => void logout()}>
            خروج
          </Button>
        )}
      </header>
      {required && (
        <p className="context-note">
          برای ادامهٔ کار، یک رمز عبور جدید با حداقل ۱۲ نویسه انتخاب کنید.
        </p>
      )}
      <section className="surface detail-surface">
        <h2>تغییر رمز عبور</h2>
        {saved && (
          <p role="status" className="success-message">
            رمز عبور تغییر کرد.
          </p>
        )}
        <ActionForm
          op={operation('post', '/api/v1/auth/change-password')}
          onSuccess={() => {
            setSaved(true);
            void refresh();
          }}
        />
      </section>
      {!required && user && (
        <>
          <section className="surface detail-surface">
            <h2>ویرایش مشخصات من</h2>
            <ActionForm
              op={operation('patch', '/api/v1/auth/me')}
              initial={user}
              onSuccess={() => void refresh()}
            />
          </section>
          <section className="surface detail-surface">
            <h2>دسترسی‌های جاری</h2>
            <Details data={{ roles: user.roles, permissions: user.permissions }} />
          </section>
        </>
      )}
    </div>
  );
}
