import { test, expect } from "../fixtures/playwright.js";

/**
 * Executes browser interactions to validate the Timelapse component UI state.
 *
 * @function
 * @param {Object} context - Playwright test context object.
 * @param {Object} context.page - Playwright Page object for DOM manipulation and evaluation.
 * @returns {Promise<void>}
 */

test.describe("Timelapse", () => {
  test("test", async ({ page }) => {
    await page.getByRole("link", { name: "timelapse Timelapse" }).click();
    await expect(page.locator("#timelapse-tab-content .uk-first-column").first())
      .toMatchAriaSnapshot(`
    - paragraph
    - text: Total Capture Duration
    - spinbutton
    - text: h
    - spinbutton
    - text: m
    - spinbutton
    - text: s more_vert Seconds Between Each Capture
    - spinbutton
    - button "▲"
    - button "▼"
    - text: more_vert
    - checkbox "Autofocus Before Each Capture"
    - text: Autofocus Before Each Capture more_vert Autofocus Range (steps)
    - spinbutton
    - button "▲"
    - button "▼"
    - text: more_vert
    - button "Capture Timelapse"
    `);
    await expect(page.locator("#timelapse-tab-content .view-component.uk-width-expand").first())
      .toMatchAriaSnapshot(`
      - img "Stream"
    `);
  });
});
