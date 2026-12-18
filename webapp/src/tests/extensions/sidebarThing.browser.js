import { test, expect } from "../fixtures/playwright.js";

/**
 * Executes browser interactions to validate the sidebar thing component UI state.
 *
 * @function
 * @param {Object} context - Playwright test context object.
 * @param {Object} context.page - Playwright Page object for DOM manipulation and evaluation.
 * @returns {Promise<void>}
 */

test.describe("SidebarThing", () => {
  test("test", async ({ page }) => {
    await page.getByRole("link", { name: "science Sidebar" }).click();
    await expect(page.locator("#sidebar-tab-content")).toMatchAriaSnapshot(
      `- paragraph: Hello Sidebar`,
    );
    await expect(page.locator("#sidebar-tab-content")).toMatchAriaSnapshot(
      `- paragraph: Hello Main`,
    );
  });
});
