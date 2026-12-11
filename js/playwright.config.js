// End-to-end tests: the real Django app and JS bundle in a real browser.
// Run `npm run build:e2e` first; `npm run e2e` starts the server itself.
// Every test is recorded: `npm run e2e:report` opens the report with videos
// and step-by-step traces.
const { defineConfig, devices } = require('@playwright/test');

const BASE_URL = 'http://127.0.0.1:8765';

module.exports = defineConfig({
  testDir: './e2e',
  outputDir: './e2e-results/artifacts',
  // Some tests change the shared database (as an admin), so run one at a time.
  workers: 1,
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: [
    ['list'],
    ['html', { outputFolder: './e2e-results/report', open: 'never' }],
  ],
  use: {
    baseURL: BASE_URL,
    video: 'on',
    trace: 'on',
    screenshot: 'only-on-failure',
    // Slow enough to follow in the videos; E2E_SLOWMO=0 for speed.
    launchOptions: { slowMo: Number(process.env.E2E_SLOWMO ?? 250) },
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
  ],
  webServer: {
    command: '../bin/e2e-server.sh',
    url: `${BASE_URL}/api/spells.json`,
    reuseExistingServer: false,
    timeout: 60 * 1000,
    stdout: 'pipe',
  },
});
