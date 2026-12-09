import { defineConfig } from '@playwright/test';

import baseConfig from './playwright.config';

// Captures documentation screenshots into docs/screenshots using the same
// isolated, freshly seeded servers as the E2E suite.
export default defineConfig({
  ...baseConfig,
  testMatch: /screenshots\.capture\.ts/,
  reporter: 'list',
  use: { ...baseConfig.use, viewport: { width: 1360, height: 860 } },
  projects: undefined,
});
