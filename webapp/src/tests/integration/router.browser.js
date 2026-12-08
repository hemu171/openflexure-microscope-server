import { test, expect } from "@playwright/test";

// Base URL on Playwright config sets `baseURL` to "http://localhost:5000"
test.describe("Application Router Navigation", () => {
  test("redirects root '/' to '#/view'", async ({ page }) => {
    await page.goto("/");
    await expect(page).toHaveURL(/#\/view$/);
  });

  test("navigates to all primary static routes", async ({ page }) => {
    const primaryRoutes = [
      "/view",
      "/control",
      "/slide-scan",
      "/gallery",
      "/logging",
      "/about",
      "/power",
    ];

    for (const route of primaryRoutes) {
      await page.goto(`/#${route}`);
      await expect(page).toHaveURL(new RegExp(`#${route}$`));
      // Verify the page didn't is not empty (empty pages can happen if Vue has an error in mounting)
      await expect(page.locator("body")).not.toBeEmpty();
    }
  });

  test("redirects '/settings' to '/settings/display' and loads all settings sub-routes", async ({
    page,
  }) => {
    // 1. Test default child redirect
    await page.goto("/#/settings");
    await expect(page).toHaveURL(/#\/settings\/display$/);

    // 2. Test all nested child routes
    const settingsChildren = ["display", "stage-control", "camera", "stage", "mapping"];

    for (const child of settingsChildren) {
      await page.goto(`/#/settings/${child}`);
      await expect(page).toHaveURL(new RegExp(`#/settings/${child}$`));
    }
  });

  test("matches single-segment dynamic ':serverTab' routes", async ({ page }) => {
    await page.goto("/#/custom-thing-tab");
    // Should stay on the dynamic route and NOT redirect to /view
    await expect(page).toHaveURL(/#\/custom-thing-tab$/);
  });

  test("redirects unknown multi-segment paths to '#/view'", async ({ page }) => {
    await page.goto("/#/unknown/nested/path");
    await expect(page).toHaveURL(/#\/view$/);
  });

  test("preserves route on page reload (Hash History check)", async ({ page }) => {
    await page.goto("/#/settings/camera");
    await expect(page).toHaveURL(/#\/settings\/camera$/);

    await page.reload();
    await expect(page).toHaveURL(/#\/settings\/camera$/);
  });
});
