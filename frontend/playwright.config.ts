import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  testMatch: "**/*.e2e.ts",
  timeout: 60000,
  workers: 1,
  use: {
    baseURL: process.env.NOVUS_E2E_URL || "http://localhost",
    trace: "retain-on-failure",
    ...devices["Desktop Chrome"],
    launchOptions: process.env.NOVUS_CHROME_PATH ? { executablePath: process.env.NOVUS_CHROME_PATH } : {},
  },
});
