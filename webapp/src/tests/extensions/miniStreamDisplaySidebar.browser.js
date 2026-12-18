import { test, expect } from "../fixtures/playwright.js";

/**
 * Executes browser interactions to validate the sidebar mini stream display component UI state.
 *
 * @function
 * @param {Object} context - Playwright test context object.
 * @param {Object} context.page - Playwright Page object for DOM manipulation and evaluation.
 * @returns {Promise<void>}
 */

test.describe("MiniStreamDisplaySidebar", () => {
  test("test", async ({ page }) => {
    await page.getByRole("link", { name: "science Mini Stream Display With Sidebar" }).click();
    await expect(page.locator("#mini_stream_display_with_sidebar-tab-content"))
      .toMatchAriaSnapshot(`
    - paragraph: Mini stream in sidebar.
    - img "Stream"
    `);
    await expect(page.locator("#mini_stream_display_with_sidebar-tab-content"))
      .toMatchAriaSnapshot(`
    - paragraph: Mini stream in main tab.
    - img "Stream"
    `);
  });
});
