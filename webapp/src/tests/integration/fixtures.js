import { test as base, expect } from "@playwright/test";

export const test = base.extend({
  page: async ({ page }, use) => {
    page.on("pageerror", (error) => {
      throw error;
    });

    await page.route("**/calibration_required*", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: "false",
      }),
    );
    await page.route("**/system/tour_required*", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: "false",
      }),
    );

    await page.goto("http://localhost:5000/#/view");
    await expect(page.locator("#view-tab-content img[alt='Stream']")).toBeVisible();
    await use(page);
  },
});

export { expect };
