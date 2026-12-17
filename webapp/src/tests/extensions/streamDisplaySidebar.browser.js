import { test, expect } from "../fixtures/playwright.js";

/**
 * Executes browser interactions to validate the sidebar stream display component UI state.
 *
 * @function
 * @param {Object} context - Playwright test context object.
 * @param {Object} context.page - Playwright Page object for DOM manipulation and evaluation.
 * @returns {Promise<void>}
 */

test.describe("StreamDisplaySidebar", () => {
  test("test", async ({ page }) => {
    await page.getByRole("link", { name: "science Stream Display With Sidebar" }).click();
    await expect(page.locator("#stream_display_with_sidebar-tab-content")).toMatchAriaSnapshot(`
    - paragraph: Stream display in main.
    `);
    await expect(page.locator("#stream_display_with_sidebar-tab-content")).toMatchAriaSnapshot(`
    - img "Stream"
    `);
  });
});
