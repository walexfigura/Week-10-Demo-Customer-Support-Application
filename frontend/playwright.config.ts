import { defineConfig, devices } from '@playwright/test';

import { backendUrl, e2eEnvironment, frontendUrl } from './e2e/environment';

const { python, backendPort, frontendPort, databasePath, backendDir } = e2eEnvironment;

const backendEnv = {
  APP_ENV: 'test',
  BACKEND_HOST: '127.0.0.1',
  BACKEND_PORT: String(backendPort),
  DATABASE_PATH: databasePath,
  SESSION_SECRET: 'e2e-only-secret',
};

export default defineConfig({
  testDir: './e2e',
  testMatch: /.*\.spec\.ts/,
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: frontendUrl,
    timezoneId: 'UTC',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: [
    {
      // Recreate and seed the dedicated E2E database, then start the API.
      command: `"${python}" -m app.cli reset-db && "${python}" -m app.cli serve`,
      cwd: backendDir,
      env: backendEnv,
      url: `${backendUrl}/api/health`,
      reuseExistingServer: false,
      timeout: 60_000,
    },
    {
      command: 'npx vite',
      env: {
        FRONTEND_PORT: String(frontendPort),
        API_PROXY_TARGET: backendUrl,
        VITE_API_BASE_URL: '/api',
      },
      url: frontendUrl,
      reuseExistingServer: false,
      timeout: 60_000,
    },
  ],
});
