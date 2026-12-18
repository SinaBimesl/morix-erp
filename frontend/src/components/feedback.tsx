import { AlertCircle, LoaderCircle } from 'lucide-react';
import { ApiError } from '@/api/client';
import { Button } from './ui/button';
export function Loading() {
  return (
    <div className="state" role="status">
      <LoaderCircle className="spin" size={22} />
      در حال دریافت اطلاعات…
    </div>
  );
}
export function Failure({ error, retry }: { error: unknown; retry?: () => void }) {
  return (
    <div className="error-box" role="alert">
      <AlertCircle size={20} />
      <div>
        <p>{error instanceof Error ? error.message : 'دریافت اطلاعات انجام نشد.'}</p>
        {error instanceof ApiError && error.requestId && (
          <p className="muted">
            شناسهٔ پیگیری <bdi>{error.requestId}</bdi>
          </p>
        )}
        {error instanceof ApiError && error.status === 409 && (
          <p>ورودی شما حفظ شده است. پیش از تلاش دوباره وضعیت فعلی را بررسی کنید.</p>
        )}
        {retry && (
          <Button variant="outline" onClick={retry}>
            تلاش دوباره
          </Button>
        )}
      </div>
    </div>
  );
}
