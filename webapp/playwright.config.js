import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./src/tests/integration",
  testMatch: "**/*.browser.js",

  // Fail the build on CI if accidentally left test.only in the source code.
  forbidOnly: !!process.env.CI,

  // Retry flaky tests on CI.
  retries: process.env.CI ? 2 : 0,

  // Opt out of parallel tests on CI to avoid server overload/flakiness,
  // but keep them parallel locally for speed.
  workers: process.env.CI ? 1 : undefined,

  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],

  reporter: [
    ["html", { outputFolder: "playwright-report" }],
    ["junit", { outputFile: "webapp_integration_results.xml" }],
  ],
  use: {
    // Base URL for all tests, so we can use relative paths in `page.goto()`.
    baseURL: "http://localhost:5000",

    // Capture screenshots on test failure.
    // Options: 'off' | 'on' | 'only-on-failure'
    screenshot: "on",

    // Captures a full trace (DOM, network, logs) for debugging failures
    trace: "retain-on-failure",
  },
});
