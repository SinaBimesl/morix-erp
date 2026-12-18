import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { login } from './helpers';
import { modules } from '../../src/features/modules';
test('real login, RTL shell, module lists, accessibility and session cleanup', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto('/');
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await login(page);
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');
  await expect(page.locator('html')).toHaveAttribute('lang', 'fa');
  await expect(page.getByRole('heading', { name: 'کارهای در جریان' })).toBeVisible();
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.screenshot({ path: '/tmp/morix-frontend-dashboard.png', fullPage: true });
  for (const m of modules) {
    await page
      .getByRole('navigation', { name: 'منوی اصلی' })
      .getByRole('link', { name: m.title, exact: true })
      .click();
    await expect(page.getByRole('heading', { name: m.title, exact: true })).toBeVisible();
    await expect(page.getByText('در حال دریافت اطلاعات…', { exact: true })).toHaveCount(0);
    await expect(page.locator('main [role="alert"]')).toHaveCount(0);
  }
  await page.getByRole('button', { name: 'خروج از حساب', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'ورود به کارگاه' })).toBeVisible();
  expect(
    await page.evaluate(() => ({ local: { ...localStorage }, session: { ...sessionStorage } })),
  ).toEqual({ local: {}, session: {} });
  expect(errors).toEqual([]);
});
test('mobile RTL navigation and keyboard accessible login', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await login(page);
  await expect(page.getByRole('button', { name: 'باز کردن منو' })).toBeVisible();
  await page.getByRole('button', { name: 'باز کردن منو' }).click();
  await page.getByRole('dialog').getByRole('link', { name: 'مشتریان', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'مشتریان', exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.screenshot({ path: '/tmp/morix-frontend-mobile.png', fullPage: true });
});
