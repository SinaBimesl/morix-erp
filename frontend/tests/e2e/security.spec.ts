import { test, expect } from '@playwright/test';
import { apiLogin, login, submit } from './helpers';
const unique = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
test('editable custom role, staff provisioning, live revocation and session isolation', async ({
  page,
  request,
}) => {
  const headers = await apiLogin(request);
  const key = unique();
  await login(page);
  await page.getByRole('navigation').getByRole('link', { name: 'نقش‌ها', exact: true }).click();
  await page.getByRole('button', { name: 'ثبت نقش', exact: true }).click();
  await page.getByRole('textbox', { name: 'کد', exact: true }).fill('e2e-' + key);
  await page.locator('#field-name').fill('نقش آزمون ' + key);
  await page
    .getByRole('listbox', { name: 'مجوزها', exact: true })
    .selectOption(['customers.read', 'customers.manage']);
  await submit(page);
  const roles = await (await request.get('/api/v1/roles', { headers })).json();
  const role = roles.find((r: { code: string }) => r.code === 'e2e-' + key);
  expect(role).toBeTruthy();
  await page.getByRole('navigation').getByRole('link', { name: 'کاربران', exact: true }).click();
  await page.getByRole('button', { name: 'ثبت کاربر', exact: true }).click();
  const staff = { username: 'staff_' + key, password: 'E2e-test-password-' + key };
  await page.getByRole('textbox', { name: 'نام کاربری', exact: true }).fill(staff.username);
  await page
    .getByRole('textbox', { name: 'نام و نام خانوادگی', exact: true })
    .fill('کارمند آزمون ' + key);
  await page.locator('#field-password').fill(staff.password);
  await page
    .getByRole('combobox', { name: 'تغییر رمز در ورود بعدی', exact: true })
    .selectOption('false');
  await page.getByRole('listbox', { name: 'نقش‌ها', exact: true }).selectOption([role.id]);
  await submit(page);
  await page.getByRole('button', { name: 'خروج از حساب' }).click();
  await login(page, staff);
  await expect(
    page.getByRole('navigation').getByRole('link', { name: 'مشتریان', exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole('navigation').getByRole('link', { name: 'کاربران', exact: true }),
  ).toHaveCount(0);
  await page.getByRole('navigation').getByRole('link', { name: 'مشتریان', exact: true }).click();
  await expect(page.getByRole('button', { name: 'ثبت مشتری', exact: true })).toBeVisible();
  const revoke = await request.patch('/api/v1/roles/' + role.id, {
    headers,
    data: { permissions: [] },
  });
  expect(revoke.status()).toBe(200);
  await page.getByRole('button', { name: 'تازه کردن فهرست' }).click();
  await expect(page.getByText('مجوز مشاهدهٔ این بخش را ندارید.', { exact: true })).toBeVisible();
  await expect(
    page.getByRole('navigation').getByRole('link', { name: 'مشتریان', exact: true }),
  ).toHaveCount(0);
  await page.getByRole('button', { name: 'خروج از حساب' }).click();
  await login(page);
  await page.getByRole('navigation').getByRole('link', { name: 'مشتریان', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'مشتریان', exact: true })).toBeVisible();
});
test('required password change, revoked token and no credential persistence', async ({
  page,
  request,
}) => {
  const headers = await apiLogin(request);
  const key = unique();
  const staff = { username: 'pw_' + key, password: 'E2e-old-password-' + key };
  const response = await request.post('/api/v1/users', {
    headers,
    data: { ...staff, full_name: 'کاربر تغییر رمز', must_change_password: true },
  });
  expect(response.status()).toBe(201);
  await page.goto('/');
  await page.getByLabel('نام کاربری', { exact: true }).fill(staff.username);
  await page.getByLabel('رمز عبور', { exact: true }).fill(staff.password);
  await page.getByRole('button', { name: 'ورود به سامانه', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'رمز عبور خود را تغییر دهید' })).toBeVisible();
  await page.getByRole('textbox', { name: 'رمز عبور فعلی', exact: true }).fill(staff.password);
  await page
    .getByRole('textbox', { name: 'رمز عبور جدید', exact: true })
    .fill('E2e-new-password-' + key);
  await page.getByRole('button', { name: 'ثبت تغییرات' }).click();
  await expect(
    page.getByRole('heading', { name: 'سلام، کاربر تغییر رمز', exact: true }),
  ).toBeVisible();
  const user = await response.json();
  const reset = await request.post('/api/v1/users/' + user.id + '/reset-password', {
    headers,
    data: { new_password: 'E2e-admin-reset-' + key },
  });
  expect(reset.status()).toBe(204);
  await page.getByRole('link', { name: 'حساب کاربری من' }).click();
  await page
    .getByRole('textbox', { name: 'رمز عبور فعلی', exact: true })
    .fill('E2e-new-password-' + key);
  await page
    .getByRole('textbox', { name: 'رمز عبور جدید', exact: true })
    .fill('E2e-attempt-password-' + key);
  await page.getByRole('button', { name: 'ثبت تغییرات', exact: true }).first().click();
  await expect(page.getByRole('heading', { name: 'ورود به کارگاه' })).toBeVisible();
  expect(await page.evaluate(() => localStorage.length + sessionStorage.length)).toBe(0);
});

test('business text is escaped and keyboard dialog focus is restored', async ({ page }) => {
  await login(page);
  await page.getByRole('navigation').getByRole('link', { name: 'مشتریان', exact: true }).click();
  const trigger = page.getByRole('button', { name: 'ثبت مشتری', exact: true });
  await trigger.focus();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('dialog')).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(trigger).toBeFocused();
  await trigger.click();
  const text = '<img src=x onerror=alert(1)> ' + unique();
  await page.getByRole('textbox', { name: 'نام مشتری', exact: true }).fill(text);
  await submit(page);
  await expect(page.getByText(text, { exact: true })).toBeVisible();
  expect(await page.locator('main img').count()).toBe(0);
});

test('authorized managers cannot grant permissions they do not hold', async ({ page, request }) => {
  const headers = await apiLogin(request);
  const key = unique();
  const roleResponse = await request.post('/api/v1/roles', {
    headers,
    data: {
      code: 'limited-' + key,
      name: 'مدیر مجوز محدود',
      permissions: ['roles.read', 'roles.manage'],
    },
  });
  expect(roleResponse.status()).toBe(201);
  const role = await roleResponse.json();
  const staff = { username: 'manager_' + key, password: 'E2e-manager-password-' + key };
  const created = await request.post('/api/v1/users', {
    headers,
    data: { ...staff, full_name: 'مدیر محدود', role_ids: [role.id], must_change_password: false },
  });
  expect(created.status()).toBe(201);
  await login(page, staff);
  await page.getByRole('navigation').getByRole('link', { name: 'نقش‌ها', exact: true }).click();
  await page.getByRole('button', { name: 'ثبت نقش', exact: true }).click();
  await expect(
    page
      .getByRole('listbox', { name: 'مجوزها', exact: true })
      .locator('option[value="users.manage"]'),
  ).toBeDisabled();
  await expect(
    page
      .getByRole('listbox', { name: 'مجوزها', exact: true })
      .locator('option[value="roles.read"]'),
  ).toBeEnabled();
  const logged = await request.post('/api/v1/auth/login', { data: staff });
  const token = (await logged.json()).access_token;
  const rejected = await request.post('/api/v1/roles', {
    headers: { Authorization: 'Bearer ' + token },
    data: { code: 'escalated-' + key, name: 'نباید ایجاد شود', permissions: ['users.manage'] },
  });
  expect(rejected.status()).toBe(403);
});

test('write-only grants permit creation without exposing a protected list', async ({
  page,
  request,
}) => {
  const headers = await apiLogin(request);
  const key = unique();
  const role = await (
    await request.post('/api/v1/roles', {
      headers,
      data: { code: 'create-only-' + key, name: 'ثبت مشتری', permissions: ['customers.manage'] },
    })
  ).json();
  const staff = { username: 'intake_' + key, password: 'E2e-intake-password-' + key };
  expect(
    (
      await request.post('/api/v1/users', {
        headers,
        data: {
          ...staff,
          full_name: 'کاربر ثبت',
          role_ids: [role.id],
          must_change_password: false,
        },
      })
    ).status(),
  ).toBe(201);
  await login(page, staff);
  await page.getByRole('navigation').getByRole('link', { name: 'مشتریان', exact: true }).click();
  await expect(page.getByText('مجوز ثبت دارید.', { exact: false })).toBeVisible();
  await page.getByRole('button', { name: 'ثبت مشتری', exact: true }).click();
  const name = 'ثبت با مجوز مستقل ' + key;
  await page.getByRole('textbox', { name: 'نام مشتری', exact: true }).fill(name);
  await submit(page);
  await expect(page.locator('table')).toHaveCount(0);
  const data = await (
    await request.get('/api/v1/customers', { headers, params: { q: name } })
  ).json();
  expect(data.items.some((r: { display_name: string }) => r.display_name === name)).toBe(true);
});
