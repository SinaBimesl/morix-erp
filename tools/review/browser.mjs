// Real Chromium acceptance against the persistent review API; no mocks or fixed passwords.
import { createRequire } from "node:module";
import {
  readFileSync,
  writeFileSync,
  chmodSync,
  unlinkSync,
  existsSync,
} from "node:fs";
import { resolve } from "node:path";
import assert from "node:assert/strict";

const root = resolve(import.meta.dirname, "../..");
const require = createRequire(resolve(root, "frontend/package.json"));
const { chromium, expect } = require("@playwright/test");
const AxeBuilder = require("@axe-core/playwright").default;
const state = resolve(root, ".env.review");
const accounts = JSON.parse(
  readFileSync(resolve(state, "accounts.json"), "utf8"),
);
const baseURL = "http://127.0.0.1:5173";
const browser = await chromium.launch({
  executablePath:
    process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE || "/usr/bin/chromium",
});
const result = {
  browser: browser.version(),
  roles: [],
  modules: [],
  rtl: false,
  mobile: false,
  hotReload: false,
};
const errors = [];
async function signIn(page, account) {
  await page.goto(baseURL);
  await page.getByLabel("نام کاربری", { exact: true }).fill(account.username);
  await page.getByLabel("رمز عبور", { exact: true }).fill(account.password);
  await page
    .getByRole("button", { name: "ورود به سامانه", exact: true })
    .click();
  await expect(page.getByRole("heading", { name: /سلام،/ })).toBeVisible();
}
try {
  for (const [role, account] of Object.entries(accounts)) {
    const context = await browser.newContext({
      baseURL,
      locale: "fa-IR",
      timezoneId: "Asia/Tehran",
      reducedMotion: "reduce",
      viewport: { width: 1440, height: 1000 },
    });
    const page = await context.newPage();
    page.on("pageerror", (error) => errors.push(error.message));
    page.on("response", (response) => {
      if (response.url().includes("/api/v1/") && response.status() >= 500)
        errors.push("API HTTP " + response.status());
    });
    await signIn(page, account);
    await expect(page.locator("html")).toHaveAttribute("lang", "fa");
    await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
    await page.evaluate(() => document.fonts.ready);
    assert.equal(
      await page.evaluate(() => getComputedStyle(document.body).direction),
      "rtl",
    );
    assert.equal((await context.request.get("/brand/font")).status(), 200);
    assert.equal((await context.request.get("/brand/logo.png")).status(), 200);
    const nav = page.getByRole("navigation", { name: "منوی اصلی" });
    if (role === "admin") {
      const links = await nav
        .locator('a[href^="/modules/"]')
        .evaluateAll((nodes) =>
          nodes.map((n) => ({
            href: n.getAttribute("href"),
            title: n.textContent.trim(),
          })),
        );
      assert.deepEqual(
        (await new AxeBuilder({ page }).analyze()).violations,
        [],
      );
      await page.screenshot({
        path: resolve(state, "desktop.png"),
        fullPage: true,
      });
      result.fonts = await page.evaluate(() =>
        [...document.fonts].map((font) => ({
          family: font.family,
          status: font.status,
        })),
      );
      for (const link of links) {
        await nav.locator(`a[href="${link.href}"]`).click();
        await expect(
          page.getByRole("heading", { name: link.title, exact: true }),
        ).toBeVisible();
        await expect(
          page.getByText("در حال دریافت اطلاعات…", { exact: true }),
        ).toHaveCount(0);
        await expect(page.locator('main [role="alert"]')).toHaveCount(0);
        result.modules.push(link.title);
      }
      result.rtl = true;
      // A real Vite HMR websocket plus served React Refresh runtime confirms development mode.
      const source = await (await context.request.get("/@vite/client")).text();
      const refresh = await (
        await context.request.get("/@react-refresh")
      ).text();
      assert.ok(source.includes("WebSocket"));
      assert.ok(
        refresh.includes("RefreshRuntime") ||
          refresh.includes("performReactRefresh"),
      );
      // A disposable, self-accepting module proves a real websocket update without changing UI code.
      const probeName = `review-hmr-probe-${process.pid}.ts`;
      const probePath = resolve(root, "frontend/src", probeName);
      assert.equal(existsSync(probePath), false);
      const probe = (version) => `export const version = '${version}';
window.__morixReviewHmr = version;
if (import.meta.hot) import.meta.hot.accept(next => { window.__morixReviewHmr = next.version; });`;
      try {
        writeFileSync(probePath, probe("before"), { mode: 0o600 });
        await page.evaluate((path) => import(path), "/src/" + probeName);
        await expect
          .poll(() => page.evaluate(() => window.__morixReviewHmr))
          .toBe("before");
        writeFileSync(probePath, probe("after"));
        await expect
          .poll(() => page.evaluate(() => window.__morixReviewHmr))
          .toBe("after");
        result.hotReload = true;
      } finally {
        unlinkSync(probePath);
      }
    } else {
      await expect(
        nav.getByRole("link", { name: "کاربران", exact: true }),
      ).toHaveCount(0);
      const finance = nav.getByRole("link", {
        name: "اسناد مالی",
        exact: true,
      });
      await expect(finance).toHaveCount(role === "accounting" ? 1 : 0);
      if (role === "technician") {
        await nav
          .getByRole("link", { name: "انبار مرکزی", exact: true })
          .click();
        await expect(
          page.getByRole("heading", { name: "انبار مرکزی", exact: true }),
        ).toBeVisible();
        await expect(
          page.getByRole("button", { name: "ثبت کالای انبار", exact: true }),
        ).toHaveCount(0);
      }
      if (role === "sales") {
        await nav.getByRole("link", { name: "مشتریان", exact: true }).click();
        await page
          .getByRole("button", { name: "ثبت مشتری", exact: true })
          .click();
        const name = "ثبت مرورگر مالک — نمایشی " + new Date().toISOString();
        await page
          .getByRole("textbox", { name: "نام مشتری", exact: true })
          .fill(name);
        const responsePromise = page.waitForResponse(
          (r) =>
            r.url().endsWith("/api/v1/customers") &&
            r.request().method() === "POST",
        );
        await page
          .getByRole("button", { name: "ثبت تغییرات", exact: true })
          .click();
        const response = await responsePromise;
        assert.equal(response.status(), 201);
        const customer = await response.json();
        result.browserCreatedCustomer = {
          id: customer.id,
          name: customer.display_name,
        };
        await expect(page.getByRole("dialog")).not.toBeVisible();
        await expect(page.getByText(name, { exact: true })).toBeVisible();
      }
    }
    await page
      .getByRole("button", { name: "خروج از حساب", exact: true })
      .click();
    await expect(
      page.getByRole("heading", { name: "ورود به کارگاه" }),
    ).toBeVisible();
    assert.deepEqual(
      await page.evaluate(() => ({
        local: { ...localStorage },
        session: { ...sessionStorage },
      })),
      { local: {}, session: {} },
    );
    result.roles.push(role);
    await context.close();
  }
  const context = await browser.newContext({
    baseURL,
    locale: "fa-IR",
    timezoneId: "Asia/Tehran",
    reducedMotion: "reduce",
    viewport: { width: 390, height: 844 },
  });
  const page = await context.newPage();
  await page.goto("/");
  await expect(page.getByLabel("نام کاربری", { exact: true })).toBeFocused();
  await page
    .getByLabel("نام کاربری", { exact: true })
    .fill(accounts.sales.username);
  await page.keyboard.press("Tab");
  await expect(page.getByLabel("رمز عبور", { exact: true })).toBeFocused();
  await page.keyboard.type(accounts.sales.password);
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: /سلام،/ })).toBeVisible();
  await page.getByRole("button", { name: "باز کردن منو" }).click();
  await page
    .getByRole("dialog")
    .getByRole("link", { name: "مشتریان", exact: true })
    .click();
  await expect(
    page.getByRole("heading", { name: "مشتریان", exact: true }),
  ).toBeVisible();
  assert.ok(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
  assert.deepEqual((await new AxeBuilder({ page }).analyze()).violations, []);
  await page.screenshot({ path: resolve(state, "mobile.png"), fullPage: true });
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "ورود به کارگاه" }),
  ).toBeVisible();
  result.mobile = true;
  result.memoryOnlySession = true;
  await context.close();
  assert.deepEqual(errors, []);
  result.consoleErrors = errors;
  const target = resolve(state, "browser-verification.json");
  writeFileSync(target, JSON.stringify(result, null, 2));
  chmodSync(target, 0o600);
  console.log(
    `Chromium passed: ${result.roles.length} roles, ${result.modules.length} module lists, UI write, RTL/font, mobile/keyboard, accessibility, live HMR update and session cleanup.`,
  );
} finally {
  await browser.close();
}
