import { useState } from 'react';
import { createPortal } from 'react-dom';
import { useMutation, useQuery } from '@tanstack/react-query';
import { execute, operation, rows, type Row } from '@/api/runtime';
import { queryClient, useSession } from '@/app/session';
import { Button } from '@/components/ui/button';
import { Dialog } from '@/components/ui/dialog';
import { Failure, Loading } from '@/components/feedback';
import { displayDate, money, persianDigits } from '@/lib/i18n';
import { Value } from './value';

type BlockKind = 'heading' | 'text' | 'custom_field' | 'divider' | 'customer' | 'lines' | 'totals';
export type Block = { id: string; kind: BlockKind; label: string; text: string };
type Template = {
  id: string;
  name: string;
  version: number;
  version_id: string;
  layout: Block[];
  is_archived: boolean;
};
type Presentation = { revision: number; layout: Block[]; template_version_id: string | null };
const kinds: Record<BlockKind, string> = {
  heading: 'عنوان',
  text: 'متن',
  custom_field: 'فیلد سفارشی',
  divider: 'جداکننده',
  customer: 'مشتری',
  lines: 'ردیف‌های مالی',
  totals: 'جمع و مانده',
};
const locked = (kind: BlockKind) => ['customer', 'lines', 'totals'].includes(kind);
export const defaultLayout = (): Block[] =>
  (['heading', 'customer', 'lines', 'totals', 'text'] as BlockKind[]).map((kind) => ({
    id: crypto.randomUUID(),
    kind,
    label: kind === 'heading' ? 'صورتحساب موریکس' : kinds[kind],
    text: '',
  }));
export function moveBlock(layout: Block[], from: number, to: number) {
  if (from < 0 || from >= layout.length || to < 0 || to >= layout.length) return layout;
  const next = [...layout];
  const [block] = next.splice(from, 1);
  next.splice(to, 0, block);
  return next;
}
function InvoicePreview({ layout, record }: { layout: Block[]; record?: Row }) {
  return (
    <article className="invoice-a4" dir="rtl" aria-label="پیش‌نمایش A4">
      {record && (
        <div className="invoice-reference">
          شناسه سند: <bdi>{String(record.id)}</bdi> · وضعیت:{' '}
          <Value field="status" value={record.status} />
          <br />
          {!!record.created_at && displayDate(String(record.created_at))}
        </div>
      )}
      {layout.map((block) => (
        <section key={block.id} className={'invoice-block invoice-' + block.kind}>
          {block.kind === 'divider' ? (
            <hr />
          ) : block.kind === 'heading' ? (
            <h1>{block.label}</h1>
          ) : block.kind === 'customer' ? (
            <>
              <h2>{block.label}</h2>
              {record ? (
                <Value field="customer_id" value={record.customer_id} />
              ) : (
                <p>اطلاعات مشتری از سند مالی</p>
              )}
            </>
          ) : block.kind === 'lines' ? (
            <>
              <h2>{block.label}</h2>
              <table>
                <thead>
                  <tr>
                    <th>ردیف</th>
                    <th>شرح</th>
                    <th>مبلغ</th>
                  </tr>
                </thead>
                <tbody>
                  {record ? (
                    ((record.lines as Row[]) ?? []).map((line, i) => (
                      <tr key={i}>
                        <td>{persianDigits(i + 1)}</td>
                        <td>{String(line.description)}</td>
                        <td>{money(String(line.amount), String(record.currency))}</td>
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td colSpan={3}>ردیف‌ها از سند مالی</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </>
          ) : block.kind === 'totals' ? (
            <>
              <h2>{block.label}</h2>
              {record ? (
                <dl>
                  <dt>جمع سند</dt>
                  <dd>{money(String(record.amount), String(record.currency))}</dd>
                  <dt>پرداخت شده</dt>
                  <dd>{money(String(record.paid_amount), String(record.currency))}</dd>
                  <dt>مانده</dt>
                  <dd>{money(String(record.balance), String(record.currency))}</dd>
                </dl>
              ) : (
                <p>مبلغ‌ها و ارز از سند مالی</p>
              )}
            </>
          ) : (
            <>
              {block.label && <h2>{block.label}</h2>}
              <p className="invoice-text">{block.text}</p>
            </>
          )}
        </section>
      ))}
    </article>
  );
}
export function InvoiceBuilder({ record }: { record: Row }) {
  const query = useQuery({
    queryKey: ['invoice-presentation', record.id],
    queryFn: () =>
      execute(operation('get', '/api/v1/finance/records/{record_id}/presentation'), {
        record_id: String(record.id),
      }),
  });
  if (query.isPending) return <Loading />;
  if (query.isError) return <Failure error={query.error} retry={() => void query.refetch()} />;
  const presentation = query.data as Presentation | null;
  return (
    <LayoutEditor
      key={presentation?.revision ?? 0}
      record={record}
      presentation={presentation ?? undefined}
    />
  );
}
function LayoutEditor({
  record,
  template,
  presentation,
  onSaved,
}: {
  record?: Row;
  template?: Template;
  presentation?: Presentation;
  onSaved?: () => void;
}) {
  const { can } = useSession();
  const [layout, setLayout] = useState<Block[]>(() =>
    structuredClone(presentation?.layout ?? template?.layout ?? defaultLayout()),
  );
  const [name, setName] = useState(template?.name ?? '');
  const [templateVersion, setTemplateVersion] = useState<string | null>(
    presentation?.template_version_id ?? template?.version_id ?? null,
  );
  const [announcement, setAnnouncement] = useState('');
  const [newKind, setNewKind] = useState<BlockKind>('text');
  const [printRoot] = useState(() => {
    const node = document.createElement('div');
    node.className = 'invoice-print-root';
    return node;
  });
  const [printing, setPrinting] = useState(false);
  const templates = useQuery({
    queryKey: ['invoice-templates'],
    enabled: can('documents.read'),
    queryFn: () => execute(operation('get', '/api/v1/invoice-templates')),
  });
  const save = useMutation({
    mutationFn: async (target: 'record' | 'template') => {
      if (target === 'record')
        return execute(
          operation('put', '/api/v1/finance/records/{record_id}/presentation'),
          { record_id: String(record!.id) },
          {
            expected_revision: presentation?.revision ?? 0,
            template_version_id: templateVersion,
            layout,
          },
        );
      if (template)
        return execute(
          operation('patch', '/api/v1/invoice-templates/{template_id}'),
          { template_id: template.id },
          { expected_version: template.version, name, layout, is_archived: template.is_archived },
        );
      return execute(operation('post', '/api/v1/invoice-templates'), {}, { name, layout });
    },
    onSuccess: async () => {
      setAnnouncement('ذخیره شد.');
      await queryClient.invalidateQueries();
      onSaved?.();
    },
  });
  function move(from: number, to: number) {
    setLayout((old) => moveBlock(old, from, to));
    setAnnouncement('ترتیب اجزا تغییر کرد.');
  }
  function update(index: number, changes: Partial<Block>) {
    setLayout((old) => old.map((b, i) => (i === index ? { ...b, ...changes } : b)));
  }
  async function print() {
    document.body.appendChild(printRoot);
    setPrinting(true);
    // React must commit the portal, and local Persian fonts must finish loading.
    await new Promise<void>((resolve) =>
      requestAnimationFrame(() => requestAnimationFrame(() => resolve())),
    );
    await document.fonts.ready;
    try {
      await window.print();
    } finally {
      setPrinting(false);
      printRoot.remove();
    }
  }
  const editable = record ? can('finance.manage') : can('documents.manage');
  return (
    <div className="invoice-builder">
      <div className="invoice-tools">
        <p className="context-note">
          مبلغ، مشتری، ارز و ردیف‌ها از سند مالی خوانده می‌شوند. تغییر قالب، سند و پرداخت‌ها را
          تغییر نمی‌دهد.
        </p>
        {record && can('documents.read') && (
          <label>
            قالب آماده
            <select
              aria-label="قالب آماده"
              defaultValue=""
              onChange={(e) => {
                const chosen = (templates.data as Template[] | undefined)?.find(
                  (t) => t.id === e.target.value,
                );
                if (chosen) {
                  setLayout(structuredClone(chosen.layout));
                  setTemplateVersion(chosen.version_id);
                }
              }}
            >
              <option value="">انتخاب قالب</option>
              {(templates.data as Template[] | undefined)?.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.name} · نسخه {persianDigits(t.version)}
                </option>
              ))}
            </select>
          </label>
        )}
        {templates.isError && (
          <Failure error={templates.error} retry={() => void templates.refetch()} />
        )}
        <p className="hint">اجزا را بکشید یا با دکمه‌های بالا و پایین جابه‌جا کنید.</p>
        <ol className="layout-blocks">
          {layout.map((block, index) => (
            <li
              key={block.id}
              draggable={editable}
              onDragStart={(event) => event.dataTransfer.setData('text/plain', String(index))}
              onDragOver={(event) => event.preventDefault()}
              onDrop={(event) => {
                event.preventDefault();
                if (editable) move(Number(event.dataTransfer.getData('text/plain')), index);
              }}
            >
              <strong>{kinds[block.kind]}</strong>
              <label>
                عنوان جزء
                <input
                  aria-label={'عنوان جزء ' + (index + 1)}
                  value={block.label}
                  maxLength={200}
                  disabled={!editable}
                  onChange={(e) => update(index, { label: e.target.value })}
                />
              </label>
              {['text', 'custom_field'].includes(block.kind) && (
                <label>
                  متن
                  <textarea
                    aria-label={'متن جزء ' + (index + 1)}
                    value={block.text}
                    maxLength={2000}
                    disabled={!editable}
                    onChange={(e) => update(index, { text: e.target.value })}
                  />
                </label>
              )}
              <div className="row-actions">
                <Button
                  type="button"
                  variant="outline"
                  disabled={!editable || index === 0}
                  onClick={() => move(index, index - 1)}
                  aria-label={'بالا بردن جزء ' + (index + 1)}
                >
                  بالا
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  disabled={!editable || index === layout.length - 1}
                  onClick={() => move(index, index + 1)}
                  aria-label={'پایین بردن جزء ' + (index + 1)}
                >
                  پایین
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  disabled={!editable || locked(block.kind)}
                  onClick={() => setLayout(layout.filter((_, i) => i !== index))}
                >
                  حذف جزء
                </Button>
              </div>
            </li>
          ))}
        </ol>
        {editable && (
          <div className="row-actions">
            <select
              aria-label="نوع جزء جدید"
              value={newKind}
              onChange={(e) => setNewKind(e.target.value as BlockKind)}
            >
              {(['heading', 'text', 'custom_field', 'divider'] as BlockKind[]).map((k) => (
                <option key={k} value={k}>
                  {kinds[k]}
                </option>
              ))}
            </select>
            <Button
              type="button"
              variant="outline"
              disabled={layout.length >= 50}
              onClick={() =>
                setLayout([
                  ...layout,
                  { id: crypto.randomUUID(), kind: newKind, label: kinds[newKind], text: '' },
                ])
              }
            >
              افزودن جزء
            </Button>
          </div>
        )}
        {(!record || can('documents.manage')) && (
          <label>
            نام قالب
            <input
              aria-label="نام قالب"
              value={name}
              onChange={(e) => setName(e.target.value)}
              maxLength={200}
            />
          </label>
        )}
        <div className="form-footer">
          {record && can('finance.manage') && (
            <Button disabled={save.isPending} onClick={() => save.mutate('record')}>
              ذخیره ظاهر این فاکتور
            </Button>
          )}
          {can('documents.manage') && (
            <Button
              disabled={!name.trim() || save.isPending}
              onClick={() => save.mutate('template')}
            >
              {template ? 'ذخیره نسخه جدید قالب' : 'ذخیره قالب جدید'}
            </Button>
          )}
          {record && (
            <Button variant="outline" onClick={() => void print()}>
              چاپ / ذخیره PDF
            </Button>
          )}
        </div>
        <p role="status" aria-live="polite">
          {announcement}
        </p>
        {save.isError && <Failure error={save.error} />}
      </div>
      <div
        className="invoice-preview-scroll"
        tabIndex={0}
        role="region"
        aria-label="پیش‌نمایش قابل پیمایش فاکتور"
      >
        <InvoicePreview {...{ layout, record }} />
      </div>
      {printing && createPortal(<InvoicePreview {...{ layout, record }} />, printRoot)}
    </div>
  );
}
export function TemplatesPage() {
  const { can } = useSession();
  const [selected, setSelected] = useState<Template | 'new' | null>(null);
  const [includeArchived, setIncludeArchived] = useState(false);
  const query = useQuery({
    queryKey: ['templates-management', includeArchived],
    enabled: can('documents.read'),
    queryFn: () =>
      execute(operation('get', '/api/v1/invoice-templates'), {}, undefined, {
        include_archived: includeArchived,
      }),
  });
  const archive = useMutation({
    mutationFn: (template: Template) =>
      execute(
        operation('patch', '/api/v1/invoice-templates/{template_id}'),
        { template_id: template.id },
        {
          expected_version: template.version,
          name: template.name,
          layout: template.layout,
          is_archived: !template.is_archived,
        },
      ),
    onSuccess: () => queryClient.invalidateQueries(),
  });
  return (
    <>
      <header className="page-heading">
        <h1>قالب‌های فاکتور</h1>
        {can('documents.manage') && <Button onClick={() => setSelected('new')}>قالب جدید</Button>}
      </header>
      {can('documents.read') ? (
        <section className="surface detail-surface">
          <label>
            <input
              type="checkbox"
              checked={includeArchived}
              onChange={(e) => setIncludeArchived(e.target.checked)}
            />{' '}
            نمایش بایگانی شده‌ها
          </label>
          {query.isPending ? (
            <Loading />
          ) : query.isError ? (
            <Failure error={query.error} retry={() => void query.refetch()} />
          ) : rows(query.data).length ? (
            <ul>
              {(query.data as Template[]).map((t) => (
                <li key={t.id} className="template-row">
                  <span>
                    {t.name} · نسخه {persianDigits(t.version)}
                    {t.is_archived ? ' · بایگانی شده' : ''}
                  </span>
                  <Button variant="outline" onClick={() => setSelected(t)}>
                    مشاهده و ویرایش
                  </Button>
                  {can('documents.manage') && (
                    <Button
                      variant="ghost"
                      disabled={archive.isPending}
                      onClick={() => archive.mutate(t)}
                    >
                      {t.is_archived ? 'بازگرداندن' : 'بایگانی'}
                    </Button>
                  )}
                </li>
              ))}
            </ul>
          ) : (
            <p>قالبی ثبت نشده است.</p>
          )}
        </section>
      ) : (
        <p>مشاهده قالب‌ها به مجوز جداگانه نیاز دارد.</p>
      )}
      {archive.isError && <Failure error={archive.error} />}
      <Dialog
        open={selected !== null}
        onOpenChange={(open) => {
          if (!open) setSelected(null);
        }}
        title="طراحی قالب فاکتور"
      >
        {selected && (
          <LayoutEditor
            template={selected === 'new' ? undefined : selected}
            onSaved={() => setSelected(null)}
          />
        )}
      </Dialog>
    </>
  );
}
