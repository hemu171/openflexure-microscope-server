import { test, expect } from "../fixtures/playwright.js";

/**
 * Executes browser interactions to validate the plain thing component UI state.
 *
 * @function
 * @param {Object} context - Playwright test context object.
 * @param {Object} context.page - Playwright Page object for DOM manipulation and evaluation.
 * @returns {Promise<void>}
 */

test.describe("PlainThing", () => {
  test("test", async ({ page }) => {
    await page.getByRole("link", { name: "science Plain" }).click();
    await expect(page.locator("#plain-tab-content")).toMatchAriaSnapshot(
      `- paragraph: Hello World`,
    );
  });
});
