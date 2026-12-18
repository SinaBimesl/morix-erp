import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { login, apiLogin, submit } from './helpers';
const unique = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6);

test('inline reference creation and management preserve the customer form', async ({
  page,
  request,
}) => {
  const headers = await apiLogin(request);
  await login(page);
  await page
    .getByRole('navigation', { name: 'منوی اصلی' })
    .getByRole('link', { name: 'مشتریان', exact: true })
    .click();
  await page.getByRole('button', { name: 'ثبت مشتری', exact: true }).click();
  const original = page.getByRole('dialog', { name: 'ثبت مشتری', exact: true });
  const customer = 'درون فرم ' + unique();
  await original.getByRole('textbox', { name: 'نام مشتری', exact: true }).fill(customer);
  await original.getByRole('button', { name: 'افزودن راه‌های آشنایی', exact: true }).click();
  const inline = page.getByRole('dialog', { name: 'مدیریت راه‌های آشنایی', exact: true });
  const code = 'inline-' + unique();
  await inline.getByRole('textbox', { name: 'کد', exact: true }).fill(code);
  await inline.getByRole('textbox', { name: 'نام', exact: true }).fill('Inline channel');
  await inline.getByRole('textbox', { name: 'نام فارسی', exact: true }).fill('راه تازه');
  await inline.getByRole('button', { name: 'ثبت تغییرات', exact: true }).click();
  await expect(inline).not.toBeVisible();
  await expect(original.getByRole('textbox', { name: 'نام مشتری', exact: true })).toHaveValue(
    customer,
  );
  const channel = (
    await (await request.get('/api/v1/catalog/contact-channels', { headers })).json()
  ).find((r: { code: string }) => r.code === code);
  await expect(original.getByRole('combobox', { name: 'راه آشنایی', exact: true })).toHaveValue(
    channel.id,
  );
  await original.getByRole('button', { name: 'ثبت تغییرات', exact: true }).click();
  await expect(original).not.toBeVisible();
  const saved = (
    await (await request.get('/api/v1/customers', { headers, params: { q: customer } })).json()
  ).items[0];
  await page.locator('a[href="/modules/customers/' + saved.id + '"]').click();
  await page.getByRole('button', { name: 'غیرفعال‌سازی', exact: true }).click();
  await submit(page);
  expect(
    (await (await request.get('/api/v1/customers/' + saved.id, { headers })).json()).is_active,
  ).toBe(false);
});

test('multi-assignee task, staff names, notes, dashboard and terminal archive', async ({
  page,
  request,
}) => {
  const headers = await apiLogin(request);
  const key = unique();
  const staff = await (
    await request.post('/api/v1/users', {
      headers,
      data: {
        username: 'v11_' + key,
        password: 'V11-long-password-' + key,
        full_name: 'همکار وظایف ' + key,
        must_change_password: false,
      },
    })
  ).json();
  const me = await (await request.get('/api/v1/auth/me', { headers })).json();
  await login(page);
  await page
    .getByRole('navigation', { name: 'منوی اصلی' })
    .getByRole('link', { name: 'وظایف من', exact: true })
    .click();
  await page.getByRole('button', { name: 'ثبت وظیفه', exact: true }).click();
  const title = 'وظیفه آزمون ' + key;
  await page.getByRole('textbox', { name: 'عنوان', exact: true }).fill(title);
  await page.getByRole('listbox', { name: 'مسئولان', exact: true }).selectOption([staff.id, me.id]);
  await page.getByRole('combobox', { name: 'اولویت', exact: true }).selectOption('high');
  await page.getByRole('textbox', { name: 'مهلت انجام', exact: true }).fill('۱۴۰۵/۱۰/۰۱ ۱۴:۳۰');
  await submit(page);
  await expect(page.getByRole('row').filter({ hasText: title })).toContainText(staff.full_name);
  await page
    .getByRole('row')
    .filter({ hasText: title })
    .getByRole('link', { name: 'مشاهده', exact: true })
    .click();
  await page.getByRole('button', { name: 'یادداشت‌ها', exact: true }).click();
  await page
    .getByRole('textbox', { name: 'یادداشت', exact: true })
    .fill('یادداشت\u0647\u0654 کاربر');
  await submit(page);
  await expect(page.getByText('یادداشت\u0647\u0654 کاربر', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'ویرایش', exact: true }).click();
  await page.getByRole('combobox', { name: 'وضعیت', exact: true }).selectOption('completed');
  await submit(page);
  await page.getByRole('button', { name: 'بایگانی', exact: true }).click();
  await submit(page);
  await page
    .getByRole('navigation', { name: 'منوی اصلی' })
    .getByRole('link', { name: 'پیشخوان', exact: true })
    .click();
  await expect(page.getByRole('heading', { name: 'وظایف من', exact: true })).toBeVisible();
  await expect(page.getByRole('link', { name: title, exact: true })).toHaveCount(0);
});

test('production details, operational work, internal cost and attributed timeline', async ({
  page,
  request,
}) => {
  const headers = await apiLogin(request);
  const products = await (
    await request.get('/api/v1/catalog/product-categories', { headers })
  ).json();
  const product = products.find((r: { code: string }) => r.code === 'amplifier');
  const response = await request.post('/api/v1/production-orders', {
    headers,
    data: { product_id: product.id, quantity: 1 },
  });
  expect(response.status()).toBe(201);
  const order = await response.json();
  await login(page);
  await page
    .getByRole('navigation', { name: 'منوی اصلی' })
    .getByRole('link', { name: 'تولید', exact: true })
    .click();
  await page.locator('a[href="/modules/production/' + order.id + '"]').click();
  await page.getByRole('button', { name: 'یادداشت، مصرف مواد و نیروی کار', exact: true }).click();
  await page.getByRole('combobox', { name: 'نوع فعالیت', exact: true }).selectOption('note');
  await page.getByRole('textbox', { name: 'یادداشت', exact: true }).fill('ثبت جزئیات کار');
  await page.getByRole('textbox', { name: 'زمان انجام', exact: true }).fill('۱۴۰۵/۰۹/۲۷ ۱۰:۰۰');
  await submit(page);
  await expect(page.getByText('ثبت جزئیات کار', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'هزینه‌های داخلی', exact: true }).click();
  await page.getByRole('textbox', { name: 'شرح', exact: true }).fill('هزینه داخلی آزمون');
  await page.getByRole('textbox', { name: 'مبلغ', exact: true }).fill('۱۲٫۰۰۰۱');
  await page.getByRole('combobox', { name: 'واحد پول', exact: true }).selectOption('IRT');
  await submit(page);
  await expect(
    page.getByText('هزینه داخلی؛ مبلغ مشتری در اسناد مالی ثبت می‌شود.', { exact: true }),
  ).toBeVisible();
  await page.getByRole('button', { name: 'ویرایش', exact: true }).click();
  await page.getByRole('combobox', { name: 'وضعیت', exact: true }).selectOption('in_progress');
  await submit(page);
  await expect(page.locator('.workflow-timeline li')).toHaveCount(2);
});

test('RTL invoice template, keyboard reorder, saved appearance and A4 PDF preserve ledger', async ({
  page,
  request,
}) => {
  const headers = await apiLogin(request);
  const customer = await (
    await request.post('/api/v1/customers', {
      headers,
      data: { display_name: 'مشتری چاپ ' + unique() },
    })
  ).json();
  const invoice = await (
    await request.post('/api/v1/finance/records', {
      headers,
      data: {
        kind: 'invoice',
        customer_id: customer.id,
        description: 'فاکتور چاپ',
        currency: 'IRT',
        lines: [{ description: 'خدمات دقیق', amount: '100.0001' }],
      },
    })
  ).json();
  const path = '/api/v1/finance/records/' + invoice.id;
  await request.patch(path + '/status', { headers, data: { status: 'open' } });
  const before = await (await request.get(path, { headers })).json();
  await login(page);
  await page
    .getByRole('navigation', { name: 'منوی اصلی' })
    .getByRole('link', { name: 'اسناد مالی', exact: true })
    .click();
  await page.locator('a[href="/modules/finance/' + invoice.id + '"]').click();
  await page.getByRole('button', { name: 'طراحی و چاپ فاکتور', exact: true }).click();
  await page.getByLabel('عنوان جزء 1', { exact: true }).fill('فاکتور سفارشی');
  await page.getByRole('button', { name: 'پایین بردن جزء 1', exact: true }).click();
  await page.locator('.layout-blocks li').nth(1).dragTo(page.locator('.layout-blocks li').nth(0));
  await expect(page.getByLabel('عنوان جزء 1', { exact: true })).toHaveValue('فاکتور سفارشی');
  await page.getByLabel('نوع جزء جدید', { exact: true }).selectOption('custom_field');
  await page.getByRole('button', { name: 'افزودن جزء', exact: true }).click();
  await page.getByLabel('متن جزء 6', { exact: true }).fill('متن\u0647\u0654 کاربر');
  await page.getByLabel('نام قالب', { exact: true }).fill('قالب آزمون ' + unique());
  await page.getByRole('button', { name: 'ذخیره قالب جدید', exact: true }).click();
  await expect(page.getByRole('status')).toContainText('ذخیره شد.');
  await page.getByRole('button', { name: 'ذخیره ظاهر این فاکتور', exact: true }).click();
  await expect
    .poll(
      async () => (await (await request.get(path + '/presentation', { headers })).json())?.revision,
    )
    .toBe(1);
  await expect(page.locator('.invoice-a4').first()).toContainText('۱۰۰٫۰۰۰۱');
  expect(await (await request.get(path, { headers })).json()).toEqual(before);
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  const dimensions = await page
    .locator('.invoice-a4')
    .first()
    .evaluate((el) => ({
      width: getComputedStyle(el).width,
      direction: getComputedStyle(el).direction,
    }));
  expect(dimensions.direction).toBe('rtl');
  expect(parseFloat(dimensions.width)).toBeGreaterThan(790);
  let pdfSize = 0;
  await page.exposeFunction('captureInvoicePdf', async () => {
    const pdf = await page.pdf({
      path: '/tmp/morix-v11-invoice.pdf',
      format: 'A4',
      printBackground: true,
    });
    pdfSize = pdf.length;
  });
  await page.evaluate(() => {
    window.print = () =>
      (window as unknown as { captureInvoicePdf: () => void }).captureInvoicePdf();
  });
  await page.getByRole('button', { name: 'چاپ / ذخیره PDF', exact: true }).click();
  await expect.poll(() => pdfSize).toBeGreaterThan(1000);
  await expect(page.locator('.invoice-print-root')).toHaveCount(0);
  await page.setViewportSize({ width: 375, height: 812 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
});
