import { test, expect } from "@playwright/test";

test.describe("PRAMAAN Core Route Smoke Tests", () => {
  test("login page renders passwordless OTP flow", async ({ page }) => {
    await page.goto("/login");
    await expect(page.locator("body")).toContainText(/PRAMAAN|Sign in|OTP/i);
  });

  test("key protected routes respond cleanly without 500s", async ({ page }) => {
    for (const route of ["/ai-assistant", "/intelligence", "/ingestion", "/governance", "/audits"]) {
      const resp = await page.goto(route);
      expect(resp?.status()).toBeLessThan(500);
    }
  });
});
