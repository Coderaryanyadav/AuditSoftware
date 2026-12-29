import { expect, test } from "@playwright/test";

const RBIA_ROUTES = [
  { path: "/generator", label: "RBIA Plan Generator" },
  { path: "/risk-assessment/universe", label: "Audit Universe" },
  { path: "/audit-plan", label: "Audit Plan" },
  { path: "/period-ledger", label: "12-Year Ledger" },
  { path: "/governance", label: "Board Report" },
];

test.describe("PRAMAAN RBIA Smoke Suite", () => {
  for (const route of RBIA_ROUTES) {
    test(`loads ${route.path} without server error`, async ({ page }) => {
      const response = await page.goto(route.path, { waitUntil: "domcontentloaded" });
      expect(response?.status()).toBeLessThan(500);
    });
  }
});
