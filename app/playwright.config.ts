import { defineConfig, devices } from "@playwright/test";

const PHONE = { viewport: { width: 375, height: 667 }, hasTouch: true };

// Tests the finished build. Run `npm run build` first.
export default defineConfig({
  testDir: "e2e",
  fullyParallel: true,
  timeout: 15_000,
  forbidOnly: !!process.env.CI,
  use: { actionTimeout: 4_000, baseURL: "http://localhost:4173", timezoneId: "America/New_York" }, // not Singapore's
  webServer: {
    command: "npx vite preview --port 4173 --strictPort",
    url: "http://localhost:4173",
    reuseExistingServer: !process.env.CI,
  },
  projects: [
    { name: "Chrome", use: { ...devices["Desktop Chrome"], ...PHONE } },
    { name: "Safari", use: { ...devices["Desktop Safari"], ...PHONE } },
  ],
});
