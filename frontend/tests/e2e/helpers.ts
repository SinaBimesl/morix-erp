import { readFileSync } from 'node:fs';
import { expect, type Page, type APIRequestContext } from '@playwright/test';
export const credentials = () =>
  JSON.parse(
    readFileSync(
      process.env.MORIX_E2E_CREDENTIALS || '/tmp/morix-frontend-credentials.json',
      'utf8',
    ),
  ) as { username: string; password: string };
export async function login(page: Page, creds = credentials()) {
  await page.goto('/');
  await page.getByLabel('نام کاربری', { exact: true }).fill(creds.username);
  await page.getByLabel('رمز عبور', { exact: true }).fill(creds.password);
  await page.getByRole('button', { name: 'ورود به سامانه', exact: true }).click();
  await expect(page.getByRole('heading', { name: /سلام،/ })).toBeVisible();
}
export async function apiLogin(request: APIRequestContext) {
  const response = await request.post('/api/v1/auth/login', { data: credentials() });
  expect(response.status()).toBe(200);
  const data = await response.json();
  return { Authorization: 'Bearer ' + data.access_token };
}
export async function selectFirst(page: Page, label: string) {
  const select = page.getByRole('combobox', { name: label, exact: true });
  const options = select.locator('option:not([value=""]):not([disabled])');
  await expect(options.first()).toBeAttached();
  await select.selectOption((await options.first().getAttribute('value')) ?? '');
}
export async function submit(page: Page) {
  await page.getByRole('button', { name: 'ثبت تغییرات', exact: true }).click();
  await expect(page.getByRole('dialog')).not.toBeVisible();
}
