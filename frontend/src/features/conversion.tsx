import { useState } from 'react';
import { FormProvider, useForm } from 'react-hook-form';
import { useMutation } from '@tanstack/react-query';
import { execute, operation, type Row, type Schema } from '@/api/runtime';
import { Fields } from './forms';
import { validator } from './validation';
import { Details } from './value';
import { useSession } from '@/app/session';
import { Denied } from './workspace';
import { Failure } from '@/components/feedback';
import { Button } from '@/components/ui/button';
export function Conversion() {
  const { can } = useSession();
  const [result, setResult] = useState<Row>();
  const op = operation('get', '/api/v1/finance/records/conversion');
  const source: Schema = {
    type: 'object',
    properties: Object.fromEntries(op.parameters.map((p) => [p.name, p.schema])),
    required: op.parameters.filter((p) => p.required).map((p) => p.name),
  };
  const form = useForm({
    defaultValues: { amount: '', source_currency: 'IRT', target_currency: 'IRR' },
  });
  const mutation = useMutation({
    mutationFn: (query: Row) => execute(op, {}, undefined, query),
    onSuccess: (data) => setResult(data as Row),
  });
  if (!can('finance.read')) return <Denied />;
  return (
    <>
      <header className="page-heading">
        <h1>تبدیل ریال و تومان</h1>
      </header>
      <p className="context-note">
        هر تومان برابر ۱۰ ریال است. دلار فقط به همان دلار تبدیل می‌شود. هیچ تبدیلی روی اسناد مالی
        انجام نمی‌شود.
      </p>
      <section className="surface detail-surface">
        <h2>محاسبهٔ صریح تبدیل</h2>
        <FormProvider {...form}>
          <form
            onSubmit={form.handleSubmit((values) => {
              const parsed = validator(source).safeParse(values);
              if (parsed.success) {
                setResult(undefined);
                mutation.mutate(parsed.data as Row);
              } else
                for (const issue of parsed.error.issues)
                  form.setError(issue.path.join('.') as 'amount', { message: issue.message });
            })}
          >
            <div className="form-grid">
              <Fields source={source} />
            </div>
            <Button disabled={mutation.isPending} type="submit">
              محاسبهٔ تبدیل
            </Button>
          </form>
        </FormProvider>
        {mutation.isError && <Failure error={mutation.error} />}
        {result && (
          <div role="status">
            <Details data={result} />
          </div>
        )}
      </section>
    </>
  );
}
