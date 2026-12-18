import { defineConfig } from '@playwright/test';
export default defineConfig({
  testDir: './tests/e2e',
  fullyParallel: false,
  workers: 1,
  timeout: 60_000,
  expect: { timeout: 10_000 },
  reporter: [['list'], ['html', { open: 'never', outputFolder: '/tmp/morix-playwright-report' }]],
  outputDir: '/tmp/morix-playwright-results',
  use: {
    baseURL: process.env.MORIX_WEB_URL || 'http://127.0.0.1:5173',
    locale: 'fa-IR',
    ignoreHTTPSErrors: process.env.MORIX_E2E_SELF_SIGNED === '1',
    timezoneId: 'Asia/Tehran',
    viewport: { width: 1440, height: 1000 },
    reducedMotion: 'reduce',
    screenshot: 'only-on-failure',
    trace: 'retain-on-failure',
    launchOptions: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE
      ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE }
      : {},
  },
  webServer: process.env.MORIX_WEB_URL
    ? undefined
    : [
        ...(process.env.MORIX_E2E_START_BACKEND === '1'
          ? [
              {
                command:
                  '.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log > /tmp/morix-e2e-backend.log 2>&1',
                cwd: '../backend',
                url: 'http://127.0.0.1:8000/health/db',
                reuseExistingServer: !process.env.CI,
              },
            ]
          : []),
        {
          command: 'npm run dev',
          url: 'http://127.0.0.1:5173',
          reuseExistingServer: !process.env.CI,
        },
      ],
});
