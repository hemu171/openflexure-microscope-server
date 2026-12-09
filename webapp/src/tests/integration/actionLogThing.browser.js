import { test, expect } from "./fixtures.js";

/**
 * Executes browser interactions to validate the sidebar thing component UI state.
 *
 * @function
 * @param {Object} context - Playwright test context object.
 * @param {Object} context.page - Playwright Page object for DOM manipulation and evaluation.
 * @returns {Promise<void>}
 */

test.describe("ActionLogThing", () => {
  test("test", async ({ page }) => {
    await page.goto("http://localhost:5000/index.html#");
    await page.getByRole("link", { name: "science Action Log" }).click();
    await expect(page.locator("#action_log-tab-content")).toMatchAriaSnapshot(`
    - paragraph: Do some sort of action and see the log below
    - button "Test Action"
    `);
    await page.getByRole("button", { name: "Test Action" }).click();
    await expect(page.locator("#action_log-tab-content")).toMatchAriaSnapshot(`
    - paragraph: Do some sort of action and see the log below
    - button "Show full log"
    - text: The task completed successfully.
    - button "Test Action"
    `);
  });
});
