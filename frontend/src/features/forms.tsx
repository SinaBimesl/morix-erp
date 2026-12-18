import { useState, useRef, createContext, useContext } from 'react';
import {
  FormProvider,
  useForm,
  useFormContext,
  useFieldArray,
  type FieldValues,
} from 'react-hook-form';
import { useMutation } from '@tanstack/react-query';
import { Plus, Trash2 } from 'lucide-react';
import { execute, nonnull, schema, type Operation, type Row, type Schema } from '@/api/runtime';
import { ApiError } from '@/api/client';
import { label, valueLabel, dateInput } from '@/lib/i18n';
import { useSession, queryClient } from '@/app/session';
import { Button } from '@/components/ui/button';
import { Failure } from '@/components/feedback';
import { useReference, rowName, referenceModule } from './references';
import { validator } from './validation';
import type { Module } from './modules';
const RecordContext = createContext<Row>({});

function defaults(source: Schema, initial: Row = {}, patch = false): Row {
  const s = nonnull(source);
  return Object.fromEntries(
    Object.entries(s.properties ?? {}).flatMap(([k, source]) => {
      const p = nonnull(source);
      let value = initial[k];
      if (value !== undefined && value !== null && p.format === 'date-time')
        value = dateInput(String(value));
      if (value === undefined) {
        if (k === 'request_id') value = crypto.randomUUID();
        else if (p.const !== undefined) value = p.const;
        else if (!patch && p.default !== undefined) value = p.default;
        else if (p.type === 'array') value = [];
        else if (p.type === 'boolean' && !patch) value = false;
        else value = '';
      }
      if (value === null) value = '';
      return [[k, value]];
    }),
  );
}
function ArrayFields({
  path,
  source,
  current,
}: {
  path: string;
  source: Schema;
  current?: Module;
}) {
  const { control, register } = useFormContext();
  const { fields, append, remove } = useFieldArray({ control, name: path });
  const item = nonnull(source.items!);
  return (
    <fieldset className="array-field">
      <legend>{label(path.split('.').pop()!)}</legend>
      {fields.map((field, index) => (
        <div className="line-row" key={field.id}>
          <div className="form-grid">
            {item.type === 'object' ? (
              <Fields source={item} prefix={`${path}.${index}.`} current={current} />
            ) : (
              <input aria-label={`${label(path)} ${index + 1}`} {...register(`${path}.${index}`)} />
            )}
          </div>
          <Button
            type="button"
            variant="ghost"
            onClick={() => remove(index)}
            aria-label={`حذف ردیف ${index + 1}`}
          >
            <Trash2 size={18} />
          </Button>
        </div>
      ))}
      <Button
        type="button"
        variant="outline"
        disabled={fields.length >= (source.maxItems ?? 100)}
        onClick={() => append(defaults(item))}
      >
        <Plus size={18} />
        افزودن ردیف
      </Button>
    </fieldset>
  );
}
function Field({
  field,
  path,
  source,
  required,
  current,
}: {
  field: string;
  path: string;
  source: Schema;
  required: boolean;
  current?: Module;
}) {
  const { register, watch, setValue, getFieldState, formState } = useFormContext();
  const { user } = useSession();
  const ref = useReference(field, current);
  const record = useContext(RecordContext);
  const n = nonnull(source);
  const value = watch(path);
  const error = getFieldState(path, formState).error;
  const id = 'field-' + path;
  const isReference = !!referenceModule(field, current);
  const { can } = useSession();
  const scalar = n.type === 'array' ? nonnull(n.items!) : n;
  if (n.const !== undefined) return <input type="hidden" {...register(path)} value={n.const} />;
  if (field === 'request_id')
    return <p className="hint">شناسهٔ عملیات خودکار ساخته می‌شود و هنگام تلاش مجدد ثابت می‌ماند.</p>;
  if (field === 'is_superuser' && !user?.is_superuser) return null;
  if (n.type === 'array' && !isReference)
    return <ArrayFields path={path} source={n} current={current} />;
  const options = ref.data?.filter((r) => field !== 'parent_id' || r.id !== record.id);
  const itemType = watch('item_type_id') ?? record.item_type_id;
  const equipmentType = watch('equipment_type_id') ?? record.equipment_type_id;
  const available = options?.filter((r) =>
    field === 'service_ids' && itemType
      ? Array.isArray(r.item_type_ids) && r.item_type_ids.includes(itemType)
      : field === 'task_id' && equipmentType
        ? r.equipment_type_id === equipmentType
        : true,
  );
  const inputProps = {
    id,
    'aria-invalid': !!error,
    'aria-required': required,
    'aria-describedby': `${id}-help ${error ? id + '-error' : ''}`,
    ...register(path, {
      setValueAs:
        n.type === 'boolean'
          ? (value) => (value === 'true' ? true : value === 'false' ? false : value)
          : undefined,
    }),
  };
  return (
    <div className={n.type === 'array' ? 'field field-wide' : 'field'}>
      <label htmlFor={id}>
        {label(field)}
        {required && (
          <span className="required" aria-hidden="true">
            {' '}
            *
          </span>
        )}
      </label>
      {n.type === 'boolean' ? (
        <select
          {...inputProps}
          value={value === true ? 'true' : value === false ? 'false' : ''}
          onChange={(event) =>
            setValue(path, event.target.value === '' ? undefined : event.target.value === 'true', {
              shouldDirty: true,
            })
          }
        >
          {!required && <option value="">بدون تغییر</option>}
          <option value="true">بله</option>
          <option value="false">خیر</option>
        </select>
      ) : isReference ? (
        <select
          {...inputProps}
          multiple={n.type === 'array'}
          value={value ?? (n.type === 'array' ? [] : '')}
          onChange={(event) =>
            setValue(
              path,
              n.type === 'array'
                ? Array.from(event.target.selectedOptions).map((o) => o.value)
                : event.target.value,
              { shouldDirty: true },
            )
          }
        >
          {n.type !== 'array' && <option value="">انتخاب کنید</option>}
          {value && n.type !== 'array' && !options?.some((r) => (r.id ?? r.code) === value) && (
            <option value={value}>{value} (ارجاع قبلی)</option>
          )}
          {available?.map((row) => (
            <option
              key={String(row.id ?? row.code)}
              value={String(row.id ?? row.code)}
              disabled={
                row.is_active === false ||
                row.is_archived === true ||
                (field === 'permissions' && !can(String(row.code)))
              }
            >
              {rowName(row)}
              {row.is_active === false ? ' (غیرفعال)' : ''}
            </option>
          ))}
        </select>
      ) : scalar.enum ? (
        <select {...inputProps}>
          <option value="">انتخاب کنید</option>
          {scalar.enum.map((v) => (
            <option key={v} value={v}>
              {valueLabel(v)}
            </option>
          ))}
        </select>
      ) : [
          'description',
          'notes',
          'note',
          'reported_issue',
          'transition_note',
          'coverage',
          'summary',
          'decision_reason',
        ].includes(field) ? (
        <textarea {...inputProps} rows={3} />
      ) : (
        <input
          {...inputProps}
          type={field.includes('password') ? 'password' : n.format === 'email' ? 'email' : 'text'}
          autoComplete={
            field === 'current_password'
              ? 'current-password'
              : field.includes('password')
                ? 'new-password'
                : 'off'
          }
          inputMode={
            ['integer', 'number'].includes(n.type ?? '') ||
            ['amount', 'delta', 'quantity'].includes(field)
              ? 'decimal'
              : field === 'phone'
                ? 'tel'
                : undefined
          }
          dir={
            n.format === 'date-time' ||
            [
              'username',
              'email',
              'phone',
              'code',
              'amount',
              'quantity',
              'delta',
              'reference',
              'supplier_reference',
            ].includes(field)
              ? 'ltr'
              : undefined
          }
        />
      )}
      <div id={`${id}-help`} className="hint">
        {n.format === 'date-time' && 'تاریخ شمسی و ساعت تهران، نمونه ۱۴۰۵/۰۱/۰۱ ۱۴:۳۰'}
        {isReference && ref.isPending && ref.fetchStatus === 'fetching' && 'در حال دریافت فهرست…'}
        {isReference && ref.isError && 'فهرست دریافت نشد. فرم را ببندید و دوباره باز کنید.'}
        {isReference &&
          !ref.isEnabled &&
          'برای انتخاب این مورد به مجوز مشاهدهٔ اطلاعات مرجع نیاز دارید.'}
        {n.type === 'array' &&
          isReference &&
          'برای انتخاب چند مورد از Ctrl یا Command استفاده کنید.'}
      </div>
      {error && (
        <p id={`${id}-error`} className="field-error">
          {error.message}
        </p>
      )}
      {source.anyOf?.some((s) => s.type === 'null') && (
        <label className="clear-field">
          <input
            type="checkbox"
            aria-label={'پاک کردن ' + label(field)}
            checked={value === null}
            onChange={(e) => setValue(path, e.target.checked ? null : '', { shouldDirty: true })}
          />
          پاک کردن مقدار
        </label>
      )}
    </div>
  );
}
export function Fields({
  source,
  prefix = '',
  current,
  omit = [],
}: {
  source: Schema;
  prefix?: string;
  current?: Module;
  omit?: string[];
}) {
  const s = nonnull(source);
  return (
    <>
      {Object.entries(s.properties ?? {})
        .filter(([field]) => !omit.includes(field))
        .map(([field, p]) => (
          <Field
            key={field}
            field={field}
            path={prefix + field}
            source={p}
            required={s.required?.includes(field) ?? false}
            current={current}
          />
        ))}
    </>
  );
}
export function ActionForm({
  op,
  path = {},
  initial = {},
  current,
  record,
  onSuccess,
}: {
  op: Operation;
  path?: Record<string, string>;
  initial?: Row;
  current?: Module;
  record?: Row;
  onSuccess: () => void;
}) {
  const { can, refresh } = useSession();
  const variants = schema(op.body ?? {}).oneOf ?? schema(op.body ?? {}).anyOf;
  const [variant, setVariant] = useState(0);
  const source = variants
    ? schema(variants[variant])
    : schema(op.body ?? { type: 'object', properties: {} });
  return (
    <>
      {variants && (
        <div className="variant-select">
          <label htmlFor="record-kind">نوع سند جدید</label>
          <select
            id="record-kind"
            value={variant}
            onChange={(e) => setVariant(Number(e.target.value))}
          >
            {variants.map((v, i) => (
              <option value={i} key={i}>
                {nonnull(v).properties?.kind?.const === 'invoice' ? 'صورتحساب' : 'درآمد یا هزینه'}
              </option>
            ))}
          </select>
        </div>
      )}
      <RecordContext.Provider value={record ?? initial}>
        <FormVariant
          key={variant}
          {...{ op, path, initial, current, onSuccess, source, can, refresh }}
        />
      </RecordContext.Provider>
    </>
  );
}
function FormVariant({
  op,
  path,
  initial,
  current,
  onSuccess,
  source,
  can,
  refresh,
}: {
  op: Operation;
  path: Record<string, string>;
  initial: Row;
  current?: Module;
  onSuccess: () => void;
  source: Schema;
  can: (permission: string | null) => boolean;
  refresh: () => Promise<unknown>;
}) {
  const patch = op.method === 'patch';
  const { user } = useSession();
  const extra = op.parameters.filter((p) => (p.in === 'path' && !path[p.name]) || p.in === 'query');
  const combined: Schema = {
    type: 'object',
    properties: {
      ...source.properties,
      ...Object.fromEntries(extra.map((p) => [p.name, p.schema])),
    },
    required: [...(source.required ?? []), ...extra.filter((p) => p.required).map((p) => p.name)],
  };
  const form = useForm({ defaultValues: defaults(combined, initial, patch) });
  const lastAttempt = useRef<string | null>(null);
  const [checked, setChecked] = useState(false);
  const [checkError, setCheckError] = useState<unknown>();
  const mutation = useMutation({
    mutationFn: async (values: FieldValues) => {
      const pathParams = {
        ...path,
        ...Object.fromEntries(
          extra.filter((p) => p.in === 'path').map((p) => [p.name, String(values[p.name])]),
        ),
      };
      const query = Object.fromEntries(
        extra.filter((p) => p.in === 'query').map((p) => [p.name, values[p.name]]),
      );
      const body: Row | undefined = op.body
        ? Object.fromEntries(
            Object.keys(source.properties ?? {})
              .filter(
                (k) => !patch || form.getFieldState(k).isDirty || source.required?.includes(k),
              )
              .map((k) => [k, values[k]]),
          )
        : undefined;
      if (body && 'request_id' in body) {
        const fingerprint = JSON.stringify({ ...body, request_id: undefined });
        if (lastAttempt.current !== null && lastAttempt.current !== fingerprint) {
          body.request_id = crypto.randomUUID();
          form.setValue('request_id', body.request_id);
        }
        lastAttempt.current = fingerprint;
      }
      if (body && 'is_superuser' in body && !user?.is_superuser) delete body.is_superuser;
      if (patch && body && !Object.keys(body).length)
        throw new Error('ابتدا یک مقدار را تغییر دهید.');
      return execute(op, pathParams, body, query);
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries();
      await refresh();
      onSuccess();
    },
    onError: (error) => {
      if (
        error instanceof ApiError &&
        error.detail &&
        typeof error.detail === 'object' &&
        'detail' in error.detail &&
        Array.isArray(error.detail.detail)
      )
        for (const issue of error.detail.detail) {
          if (issue && typeof issue === 'object' && 'loc' in issue && Array.isArray(issue.loc)) {
            const field = issue.loc.slice(1).join('.');
            form.setError(field, { message: 'مقدار این فیلد با قواعد سرور سازگار نیست.' });
          }
        }
    },
  });
  const submit = form.handleSubmit((values) => {
    form.clearErrors();
    const active: Schema = patch
      ? {
          ...combined,
          required: combined.required,
          properties: Object.fromEntries(
            Object.entries(combined.properties ?? {}).map(([k, p]) => [k, p]),
          ),
        }
      : combined;
    const input = patch
      ? Object.fromEntries(
          Object.entries(values).filter(
            ([k]) =>
              form.getFieldState(k).isDirty ||
              combined.required?.includes(k) ||
              extra.some((p) => p.name === k),
          ),
        )
      : values;
    const parsed = validator(active).safeParse(input);
    if (!parsed.success) {
      for (const issue of parsed.error.issues)
        form.setError(issue.path.join('.'), { message: issue.message });
      return;
    }
    mutation.mutate(parsed.data as FieldValues);
  });
  return (
    <FormProvider {...form}>
      <form onSubmit={submit} noValidate className="action-form">
        {op.method === 'delete' && (
          <p>
            این مورد حذف می‌شود. در صورت استفاده در سوابق، سرور حذف را نمی‌پذیرد. غیرفعال کردن را
            بررسی کنید.
          </p>
        )}
        {current?.key === 'purchase-requests' && op.method === 'post' && (
          <p className="hint">در هر ردیف فقط مواد مصرفی یا محصول را انتخاب کنید.</p>
        )}
        <div className="form-grid">
          <Fields
            source={combined}
            current={current}
            omit={!user?.is_superuser ? ['is_superuser'] : []}
          />
        </div>
        {Object.keys(form.formState.errors).length > 0 && (
          <div className="error-box" role="alert">
            <div>
              فیلدهای مشخص شده را اصلاح کنید.
              <ul>
                {Object.entries(form.formState.errors).map(([k, error]) => (
                  <li key={k}>
                    <a href={`#field-${k}`}>
                      {label(k)} {typeof error?.message === 'string' ? error.message : ''}
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        )}
        {mutation.isError && (
          <>
            <Failure error={mutation.error} />
            {mutation.error instanceof ApiError && mutation.error.status === 409 && (
              <>
                <Button
                  type="button"
                  variant="outline"
                  onClick={async () => {
                    setCheckError(undefined);
                    try {
                      await queryClient.invalidateQueries(undefined, { throwOnError: true });
                      setChecked(true);
                    } catch (error) {
                      setCheckError(error);
                    }
                  }}
                >
                  بررسی آخرین وضعیت
                </Button>
                {checked && (
                  <p role="status" className="hint">
                    اطلاعات سرور تازه شد. ورودی فرم حفظ شده است.
                  </p>
                )}
                {checkError !== undefined && <Failure error={checkError} />}
              </>
            )}
            {mutation.error instanceof ApiError &&
              (mutation.error.status === 0 || mutation.error.status >= 500) &&
              !source.properties?.request_id && (
                <p className="context-note">
                  نتیجهٔ ثبت مشخص نیست. پیش از تلاش دوباره، وضعیت فعلی را در فهرست بررسی کنید.
                </p>
              )}
          </>
        )}
        <div className="form-footer">
          <Button type="submit" disabled={mutation.isPending || !can(op.permission)}>
            {mutation.isPending
              ? 'در حال ثبت…'
              : op.method === 'get'
                ? 'محاسبهٔ تبدیل'
                : 'ثبت تغییرات'}
          </Button>
        </div>
      </form>
    </FormProvider>
  );
}
