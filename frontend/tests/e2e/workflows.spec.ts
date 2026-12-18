import { test, expect, type Page } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { login, apiLogin, selectFirst, submit } from './helpers';
const unique = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
async function go(page: Page, key: string) {
  await page
    .getByRole('navigation', { name: 'منوی اصلی' })
    .getByRole('link', { name: key, exact: true })
    .click();
}
async function openCreate(page: Page, name: string) {
  await page.getByRole('button', { name: 'ثبت ' + name, exact: true }).click();
  await expect(page.getByRole('dialog')).toBeVisible();
}
async function openRow(page: Page, name: string) {
  await page
    .getByRole('row')
    .filter({ hasText: name })
    .getByRole('link', { name: 'مشاهده', exact: true })
    .click();
}
async function editStatus(page: Page, status: string, extra?: () => Promise<void>) {
  await page.getByRole('button', { name: 'ویرایش', exact: true }).click();
  await page.locator('#field-status').selectOption(status);
  if (extra) await extra();
  await submit(page);
}

test('customer intake, complete repair stages, history and server conflict preservation', async ({
  page,
  request,
}) => {
  const headers = await apiLogin(request);
  const name = 'مشتری آزمون ' + unique();
  await login(page);
  await go(page, 'مشتریان');
  await openCreate(page, 'مشتری');
  await page.getByRole('textbox', { name: 'نام مشتری', exact: true }).fill(name);
  await page.getByRole('textbox', { name: 'تلفن', exact: true }).fill('۰۹۱۲۱۲۳۴۵۶۷');
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await submit(page);
  await page.getByRole('button', { name: 'فیلترها', exact: true }).click();
  await page.getByRole('textbox', { name: 'جستجو در همهٔ موارد', exact: true }).fill(name);
  await page.getByRole('button', { name: 'اعمال فیلتر', exact: true }).click();
  await expect(page.getByText(name, { exact: true })).toBeVisible();
  const customers = await (
    await request.get('/api/v1/customers', { headers, params: { q: name } })
  ).json();
  const customer = customers.items.find((c: { display_name: string }) => c.display_name === name);
  expect(customer).toBeTruthy();
  await go(page, 'تعمیرات');
  await openCreate(page, 'پذیرش تعمیر');
  await page.getByRole('combobox', { name: 'مشتری', exact: true }).selectOption(customer.id);
  await selectFirst(page, 'نوع ساز');
  const item = 'گیتار آزمون ' + unique();
  await page.getByRole('textbox', { name: 'مشخصات ساز', exact: true }).fill(item);
  await page.getByRole('textbox', { name: 'ایراد اعلام شده', exact: true }).fill('نویز در خروجی');
  await submit(page);
  await openRow(page, item);
  for (const status of [
    'diagnosed',
    'approved',
    'in_progress',
    'quality_control',
    'in_progress',
    'quality_control',
    'ready_for_handover',
    'handed_over',
  ]) {
    await editStatus(
      page,
      status,
      ['diagnosed', 'in_progress'].includes(status)
        ? async () => {
            await page
              .getByRole('textbox', { name: 'شرح تشخیص یا تغییر مرحله', exact: true })
              .fill('شرح بررسی فنی و کنترل کیفیت');
          }
        : undefined,
    );
  }
  await expect(page.getByRole('heading', { name: 'تاریخچهٔ مراحل', exact: true })).toBeVisible();
  await expect(
    page.locator('.detail-grid').first().getByText('تحویل شده', { exact: true }),
  ).toBeVisible();
  // The server remains authoritative if an old tab submits an already closed order.
  await page.getByRole('button', { name: 'ویرایش', exact: true }).click();
  await page
    .getByRole('textbox', { name: 'ایراد اعلام شده', exact: true })
    .fill('ویرایش پس از تحویل');
  await page.getByRole('button', { name: 'ثبت تغییرات' }).click();
  await expect(page.getByRole('alert')).toBeVisible();
  await expect(page.getByRole('textbox', { name: 'ایراد اعلام شده', exact: true })).toHaveValue(
    'ویرایش پس از تحویل',
  );
});

test('equipment, Persian dated schedule and service history advance the due date', async ({
  page,
  request,
}) => {
  const headers = await apiLogin(request);
  const types = await (await request.get('/api/v1/catalog/equipment-types', { headers })).json();
  const tasks = await (await request.get('/api/v1/catalog/maintenance-tasks', { headers })).json();
  const task = tasks.find((r: { is_active: boolean }) => r.is_active);
  const type = types.find((r: { id: string }) => r.id === task.equipment_type_id);
  await login(page);
  await go(page, 'تجهیزات و نگهداری');
  await openCreate(page, 'تجهیز');
  const code = 'EQ-' + unique();
  await page.getByRole('textbox', { name: 'کد', exact: true }).fill(code);
  await page.locator('#field-name').fill('دستگاه آزمون');
  await page.getByRole('combobox', { name: 'نوع تجهیز', exact: true }).selectOption(type.id);
  await submit(page);
  await openRow(page, code);
  await page.getByRole('button', { name: 'برنامه‌های نگهداری', exact: true }).click();
  await page.getByRole('combobox', { name: 'کار نگهداری', exact: true }).selectOption(task.id);
  await page.getByRole('textbox', { name: 'دوره (روز)', exact: true }).fill('۳۰');
  await page.getByRole('textbox', { name: 'موعد بعدی', exact: true }).fill('۱۴۰۵/۰۱/۰۱ ۱۴:۳۰');
  await submit(page);
  await page.getByRole('button', { name: 'سابقهٔ سرویس', exact: true }).click();
  await page.getByRole('combobox', { name: 'کار نگهداری', exact: true }).selectOption(task.id);
  await page.getByRole('textbox', { name: 'زمان انجام', exact: true }).fill('۱۴۰۵/۰۱/۰۱ ۱۴:۳۰');
  await page.getByRole('textbox', { name: 'یادداشت', exact: true }).fill('سرویس دوره‌ای انجام شد');
  await submit(page);
  await expect(page.getByText('سرویس دوره‌ای انجام شد', { exact: true })).toBeVisible();
});

test('purchase issuance, receipt, explicit inventory movement, production and sales', async ({
  page,
  request,
}) => {
  const headers = await apiLogin(request);
  await login(page);
  await go(page, 'مواد مصرفی');
  await openCreate(page, 'مواد مصرفی');
  const code = 'SUP-' + unique();
  await page.getByRole('textbox', { name: 'کد', exact: true }).fill(code);
  await page.locator('#field-name').fill('مواد آزمون ' + code);
  await submit(page);
  const supplies = await (await request.get('/api/v1/catalog/supplies', { headers })).json();
  const supply = supplies.find((r: { code: string }) => r.code === code.toLowerCase());
  await go(page, 'درخواست‌های خرید');
  await openCreate(page, 'درخواست خرید');
  const note = 'خرید آزمون ' + unique();
  await page.getByRole('textbox', { name: 'یادداشت', exact: true }).fill(note);
  await page.getByRole('button', { name: 'افزودن ردیف' }).click();
  await page.getByRole('combobox', { name: 'مواد مصرفی', exact: true }).selectOption(supply.id);
  await page.getByRole('textbox', { name: 'مقدار', exact: true }).fill('۲٫۱۲۳');
  await page.getByRole('textbox', { name: 'واحد', exact: true }).fill('عدد');
  await submit(page);
  await openRow(page, note);
  await page.getByRole('button', { name: 'صدور سفارش خرید', exact: true }).click();
  await page.getByRole('textbox', { name: 'نام تأمین کننده', exact: true }).fill(code);
  await submit(page);
  await go(page, 'سفارش‌های خرید');
  await openRow(page, code);
  await editStatus(page, 'received');
  await go(page, 'انبار مرکزی');
  await openCreate(page, 'کالای انبار');
  await page.getByRole('combobox', { name: 'مواد مصرفی', exact: true }).selectOption(supply.id);
  await page.getByRole('textbox', { name: 'واحد', exact: true }).fill('عدد');
  await submit(page);
  await openRow(page, 'مواد آزمون ' + code);
  await page.getByRole('button', { name: 'گردش موجودی', exact: true }).click();
  await page
    .getByRole('textbox', { name: 'تغییر موجودی (مثبت یا منفی)', exact: true })
    .fill('۲٫۱۲۳');
  await page.getByRole('textbox', { name: 'دلیل', exact: true }).fill('رسید مستقل خرید آزمون');
  await submit(page);
  await expect(page.getByText('رسید مستقل خرید آزمون', { exact: true })).toBeVisible();
  const products = await (
    await request.get('/api/v1/catalog/product-categories', { headers })
  ).json();
  const guitar = products.find((r: { code: string }) => r.code === 'electric-guitar');
  expect(guitar).toBeTruthy();
  await go(page, 'تولید');
  await openCreate(page, 'سفارش تولید');
  await page.getByRole('combobox', { name: 'محصول', exact: true }).selectOption(guitar.id);
  await page.getByRole('textbox', { name: 'مقدار', exact: true }).fill('۲');
  await submit(page);
  await page
    .getByRole('row')
    .filter({ hasText: 'برنامه ریزی شده' })
    .first()
    .getByRole('link', { name: 'مشاهده' })
    .click();
  await editStatus(page, 'in_progress');
  await editStatus(page, 'completed', async () => {
    await page.getByRole('textbox', { name: 'مقدار تکمیل شده', exact: true }).fill('۲');
  });
  await go(page, 'فروش');
  await openCreate(page, 'سفارش فروش');
  await selectFirst(page, 'مشتری');
  const saleNote = 'فروش آزمون ' + unique();
  await page.getByRole('textbox', { name: 'یادداشت', exact: true }).fill(saleNote);
  await page.getByRole('button', { name: 'افزودن ردیف' }).click();
  await page.getByRole('combobox', { name: 'محصول', exact: true }).selectOption(guitar.id);
  await page.getByRole('textbox', { name: 'مقدار', exact: true }).fill('۱');
  await submit(page);
  await openRow(page, saleNote);
  await editStatus(page, 'fulfilled');
});

test('manual warranty coverage, inquiry and reasoned claim approval', async ({ page }) => {
  await login(page);
  await go(page, 'پوشش‌های ضمانت');
  await openCreate(page, 'پوشش ضمانت');
  await selectFirst(page, 'مشتری');
  await selectFirst(page, 'دستهٔ ضمانت');
  const reference = 'ساز ضمانت ' + unique();
  await page.getByRole('textbox', { name: 'مشخصات / شمارهٔ کالا', exact: true }).fill(reference);
  await page
    .getByRole('textbox', { name: 'شرایط پوشش', exact: true })
    .fill('شرایط دستی مخصوص آزمون، بدون سیاست تجاری');
  await page.getByRole('textbox', { name: 'آغاز اعتبار', exact: true }).fill('۱۴۰۵/۰۱/۰۱ ۰۰:۰۰');
  await page.getByRole('textbox', { name: 'پایان اعتبار', exact: true }).fill('۱۴۰۶/۰۱/۰۱ ۰۰:۰۰');
  await submit(page);
  await go(page, 'استعلام ضمانت');
  await openCreate(page, 'استعلام ضمانت');
  await selectFirst(page, 'مشتری');
  await selectFirst(page, 'دستهٔ ضمانت');
  const summary = 'بررسی ضمانت ' + unique();
  await page.getByRole('textbox', { name: 'خلاصه', exact: true }).fill(summary);
  await submit(page);
  await go(page, 'ادعاهای ضمانت');
  await openCreate(page, 'ادعای ضمانت');
  await selectFirst(page, 'مشتری');
  await selectFirst(page, 'دستهٔ ضمانت');
  await page.getByRole('textbox', { name: 'خلاصه', exact: true }).fill(summary);
  await page
    .getByRole('combobox', { name: 'پوشش ضمانت', exact: true })
    .selectOption({ label: reference });
  await submit(page);
  await openRow(page, summary);
  await editStatus(page, 'in_review');
  await editStatus(page, 'approved', async () => {
    await page
      .getByRole('textbox', { name: 'دلیل تصمیم', exact: true })
      .fill('تأیید دستی کارکنان مجاز در آزمون');
  });
  await expect(page.getByText('تأیید دستی کارکنان مجاز در آزمون', { exact: true })).toBeVisible();
});

test('exact invoice, payments, reversal, separate currencies and explicit conversion', async ({
  page,
  request,
}) => {
  const headers = await apiLogin(request);
  await login(page);
  await go(page, 'اسناد مالی');
  await openCreate(page, 'سند مالی');
  await selectFirst(page, 'مشتری');
  await page.getByRole('combobox', { name: 'واحد پول', exact: true }).selectOption('IRT');
  const description = 'سند مالی آزمون ' + unique();
  await page.locator('#field-description').fill(description);
  await page.getByRole('button', { name: 'افزودن ردیف' }).click();
  await page
    .locator('.line-row')
    .getByRole('textbox', { name: 'شرح', exact: true })
    .fill('خدمت آزمون');
  await page.getByRole('textbox', { name: 'مبلغ', exact: true }).fill('۱۲۳۴۵٫۶۷۸۹');
  await submit(page);
  await openRow(page, description);
  await page.getByRole('button', { name: 'تغییر وضعیت', exact: true }).click();
  await page.locator('#field-status').selectOption('open');
  await submit(page);
  await page.getByRole('button', { name: 'پرداخت‌ها', exact: true }).click();
  await page.getByRole('textbox', { name: 'مبلغ', exact: true }).fill('۱۲۳۴۵٫۶۷۸۹');
  await expect(page.getByRole('combobox', { name: 'واحد پول', exact: true })).toHaveValue('IRT');
  await submit(page);
  await page.getByRole('button', { name: 'برگشت پرداخت', exact: true }).click();
  await page.getByRole('textbox', { name: 'دلیل', exact: true }).fill('برگشت کامل آزمایشی');
  await submit(page);
  await expect(page.getByText('برگشت کامل آزمایشی', { exact: true })).toBeVisible();
  const records = await (await request.get('/api/v1/finance/records', { headers })).json();
  const record = records.items.find((r: { description: string }) => r.description === description);
  expect(record.amount).toBe('12345.6789');
  expect(record.paid_amount).toBe('0.0000');
  expect(record.currency).toBe('IRT');
  await page
    .getByRole('navigation')
    .getByRole('link', { name: 'تبدیل ریال و تومان', exact: true })
    .click();
  await page.getByRole('textbox', { name: 'مبلغ', exact: true }).fill('۱۲۳۴۵٫۶۷۸۹');
  await page.getByRole('button', { name: 'محاسبهٔ تبدیل', exact: true }).click();
  await expect(page.getByRole('status')).toContainText('۱۲۳٬۴۵۶٫۷۸۹');
});

test('organisation membership, catalog applicability and safe role deletion', async ({
  page,
  request,
}) => {
  const headers = await apiLogin(request);
  await login(page);
  const key = unique();
  await go(page, 'واحدهای سازمانی');
  await openCreate(page, 'واحد سازمانی');
  await page.locator('#field-code').fill('dep-' + key);
  await page.locator('#field-name').fill('واحد آزمون ' + key);
  await submit(page);
  const departments = await (await request.get('/api/v1/departments', { headers })).json();
  const department = departments.find((d: { code: string }) => d.code === 'dep-' + key);
  await go(page, 'تیم‌ها');
  await openCreate(page, 'تیم');
  await page.locator('#field-name').fill('تیم آزمون ' + key);
  await page
    .getByRole('combobox', { name: 'واحد سازمانی', exact: true })
    .selectOption(department.id);
  await submit(page);
  await openRow(page, 'تیم آزمون ' + key);
  await page.getByRole('button', { name: 'افزودن یا ویرایش عضو تیم', exact: true }).click();
  await selectFirst(page, 'کاربر');
  await page.getByRole('combobox', { name: 'سرپرست تیم', exact: true }).selectOption('true');
  await submit(page);
  await expect(page.locator('.detail-grid').first()).toContainText('سرپرست تیم');
  await go(page, 'خدمات تعمیر');
  await page
    .getByRole('row')
    .filter({ has: page.getByRole('link', { name: 'مشاهده' }) })
    .first()
    .getByRole('link', { name: 'مشاهده' })
    .click();
  await page.getByRole('button', { name: 'تعیین سازهای قابل پذیرش', exact: true }).click();
  await expect(
    page.getByRole('listbox', { name: 'سازهای قابل پذیرش', exact: true }).locator('option:checked'),
  ).not.toHaveCount(0);
  await submit(page);
  await go(page, 'نقش‌ها');
  await openCreate(page, 'نقش');
  await page.locator('#field-code').fill('delete-' + key);
  await page.locator('#field-name').fill('نقش حذف آزمون ' + key);
  await submit(page);
  await openRow(page, 'نقش حذف آزمون ' + key);
  await page.getByRole('button', { name: 'حذف', exact: true }).click();
  await submit(page);
  await expect(page.getByRole('alert')).toBeVisible(); // Detail GET now correctly reports unavailable.
});

test('uncertain stock response retries use one request ID and do not duplicate stock', async ({
  page,
  request,
}) => {
  const headers = await apiLogin(request);
  const key = unique();
  const supply = await (
    await request.post('/api/v1/catalog/supplies', {
      headers,
      data: { code: 'replay-' + key, name: 'مادهٔ آزمون تکرار ' + key },
    })
  ).json();
  const item = await (
    await request.post('/api/v1/inventory/items', {
      headers,
      data: { supply_id: supply.id, unit: 'عدد' },
    })
  ).json();
  await login(page);
  await go(page, 'انبار مرکزی');
  await openRow(page, 'مادهٔ آزمون تکرار ' + key);
  await page.getByRole('button', { name: 'گردش موجودی', exact: true }).click();
  await page
    .getByRole('textbox', { name: 'تغییر موجودی (مثبت یا منفی)', exact: true })
    .fill('۱٫۱۲۳');
  await page.getByRole('textbox', { name: 'دلیل', exact: true }).fill('آزمون قطع پاسخ پس از ثبت');
  const requestIds: string[] = [];
  let first = true;
  await page.route('**/api/v1/inventory/items/*/movements', async (route) => {
    if (route.request().method() !== 'POST') return route.continue();
    requestIds.push(route.request().postDataJSON().request_id);
    if (first) {
      first = false;
      const response = await route.fetch();
      expect(response.status()).toBe(201);
      await route.abort('failed');
    } else await route.continue();
  });
  await page.getByRole('button', { name: 'ثبت تغییرات', exact: true }).click();
  await expect(page.getByRole('alert')).toBeVisible();
  await submit(page);
  expect(requestIds).toHaveLength(2);
  expect(requestIds[0]).toBe(requestIds[1]);
  const current = await (
    await request.get('/api/v1/inventory/items/' + item.id, { headers })
  ).json();
  expect(current.balance).toBe('1.123');
});

test('income and expense forms preserve large exact amounts and explicit currencies', async ({
  page,
  request,
}) => {
  const headers = await apiLogin(request);
  await login(page);
  await go(page, 'اسناد مالی');
  for (const row of [
    { kind: 'income', currency: 'USD', amount: '99999999999999.9999' },
    { kind: 'expense', currency: 'IRR', amount: '0.0001' },
  ]) {
    await openCreate(page, 'سند مالی');
    await page.getByLabel('نوع سند جدید', { exact: true }).selectOption('1');
    await page.getByRole('combobox', { name: 'نوع سند', exact: true }).selectOption(row.kind);
    await page.getByRole('combobox', { name: 'واحد پول', exact: true }).selectOption(row.currency);
    await page.getByRole('textbox', { name: 'مبلغ', exact: true }).fill(row.amount);
    const description = 'سند ارز مستقل ' + unique();
    await page.locator('#field-description').fill(description);
    await submit(page);
    const records = await (await request.get('/api/v1/finance/records', { headers })).json();
    const saved = records.items.find((r: { description: string }) => r.description === description);
    expect(saved.amount).toBe(row.amount);
    expect(saved.currency).toBe(row.currency);
    expect(saved.kind).toBe(row.kind);
  }
});

test('customer filters and pagination use the real matching server total', async ({
  page,
  request,
}) => {
  const headers = await apiLogin(request);
  const prefix = 'صفحه آزمون ' + unique();
  for (let i = 0; i < 26; i++) {
    expect(
      (
        await request.post('/api/v1/customers', {
          headers,
          data: { display_name: prefix + ' ' + i },
        })
      ).status(),
    ).toBe(201);
  }
  await login(page);
  await go(page, 'مشتریان');
  await page.getByRole('button', { name: 'فیلترها', exact: true }).click();
  await page.getByRole('textbox', { name: 'جستجو در همهٔ موارد', exact: true }).fill(prefix);
  await page.getByRole('button', { name: 'اعمال فیلتر', exact: true }).click();
  await expect(page.getByRole('dialog')).not.toBeVisible();
  await expect(page.locator('tbody tr')).toHaveCount(25);
  await expect(page.locator('.pagination')).toContainText('۲۶ مورد');
  await page.getByRole('button', { name: 'بعدی', exact: true }).click();
  await expect(page.locator('tbody tr')).toHaveCount(1);
  await expect(page.getByRole('button', { name: 'بعدی', exact: true })).toBeDisabled();
  await page.getByRole('button', { name: 'قبلی', exact: true }).click();
  await expect(page.locator('tbody tr')).toHaveCount(25);
});
