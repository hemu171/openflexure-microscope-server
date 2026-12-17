import { test, expect } from "../fixtures/playwright.js";

/**
 * Executes browser interactions to validate the plain mini stream display component UI state.
 *
 * @function
 * @param {Object} context - Playwright test context object.
 * @param {Object} context.page - Playwright Page object for DOM manipulation and evaluation.
 * @returns {Promise<void>}
 */

test.describe("MiniStreamDisplayPlain", () => {
  test("test", async ({ page }) => {
    await page.getByRole("link", { name: "science Mini Stream Display Plain" }).click();
    await expect(page.locator("#mini_stream_display_plain-tab-content")).toMatchAriaSnapshot(`
    - img "Stream"
    `);
  });
});
