import { defineConfig } from "@playwright/test";

const API_PORT = 8123;
const WEB_PORT = 3123;
const PASSWORD = "e2e-only-password";
process.env.E2E_PASSWORD = PASSWORD;

export default defineConfig({
  testDir: "e2e",
  workers: 1, // the tests share one database
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  use: {
    baseURL: `http://localhost:${WEB_PORT}`,
    viewport: { width: 1440, height: 1000 },
    trace: "retain-on-failure",
    launchOptions: { executablePath: process.env.CHROMIUM_PATH },
  },
  webServer: [
    {
      command: `uv run --project .. python e2e/server.py ${API_PORT}`,
      url: `http://localhost:${API_PORT}/readyz`,
      stderr: "ignore",
      env: { E2E_PASSWORD: PASSWORD },
    },
    {
      // The same server the Docker image runs. Needs `pnpm e2e:build` first.
      command: "cp -r .next/static .next/standalone/.next/ && node .next/standalone/server.js",
      url: `http://localhost:${WEB_PORT}`,
      env: {
        PORT: String(WEB_PORT),
        HOSTNAME: "localhost",
      },
    },
  ],
});
