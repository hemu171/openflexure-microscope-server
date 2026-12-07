import { test, expect } from "@playwright/test";

/**
 * Executes browser interactions to validate the Logging component UI state.
 *
 * @function
 * @param {Object} context - Playwright test context object.
 * @param {Object} context.page - Playwright Page object for DOM manipulation and evaluation.
 * @returns {Promise<void>}
 */

test.describe("Logging", () => {
  test.beforeEach(async ({ page }) => {
    page.on("pageerror", (error) => {
      throw error;
    });

    // Prevent CalibrationWizard and auto-tour from opening mid-test
    await page.route("**/calibration_required*", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: "false" }),
    );
    await page.route("**/system/tour_required*", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: "false" }),
    );

    await page.goto("http://localhost:5000/index.html");
    await page.getByRole("link", { name: /Logging/ }).click();
  });

  test("test", async ({ page }) => {
    await page.goto("http://localhost:5000/index.html");
    /** Navigate to the Logging tab */
    await page.getByRole("link", { name: /Logging/ }).click();

    /** Modify combobox state and validate ARIA snapshot for WARNING selection
     * https://playwright.dev/docs/aria-snapshots
     */

    await page.getByRole("combobox").selectOption("WARNING");
    await expect(page.getByRole("navigation")).toMatchAriaSnapshot(`
    - navigation:
      - combobox:
        - option "DEBUG"
        - option "INFO"
        - option "WARNING" [selected]
        - option "ERROR"
        - option "CRITICAL"
      - button "Refresh Logs"
      - link "Download Log File":
        - /url: http://localhost:5000/api/v3/logfile/
    `);

    /** Execute button interactions */
    await page.getByRole("button", { name: "Refresh Logs" }).click();
    await page.getByRole("link", { name: "Download Log File" }).click();

    /** Cycle and validate remaining combobox states */
    await page.getByRole("combobox").selectOption("DEBUG");
    await expect(page.getByRole("navigation")).toMatchAriaSnapshot(`
    - navigation:
      - combobox:
        - option "DEBUG" [selected]
        - option "INFO"
        - option "WARNING"
        - option "ERROR"
        - option "CRITICAL"
      - button "Refresh Logs"
      - link "Download Log File":
        - /url: http://localhost:5000/api/v3/logfile/
    `);

    await page.getByRole("combobox").selectOption("INFO");
    await expect(page.getByRole("navigation")).toMatchAriaSnapshot(`
    - navigation:
      - combobox:
        - option "DEBUG"
        - option "INFO" [selected]
        - option "WARNING"
        - option "ERROR"
        - option "CRITICAL"
      - button "Refresh Logs"
      - link "Download Log File":
        - /url: http://localhost:5000/api/v3/logfile/
    `);

    await page.getByRole("combobox").selectOption("WARNING");
    await expect(page.getByRole("navigation")).toMatchAriaSnapshot(`
    - navigation:
      - combobox:
        - option "DEBUG"
        - option "INFO"
        - option "WARNING" [selected]
        - option "ERROR"
        - option "CRITICAL"
      - button "Refresh Logs"
      - link "Download Log File":
        - /url: http://localhost:5000/api/v3/logfile/
    `);

    await page.getByRole("combobox").selectOption("ERROR");
    await expect(page.getByRole("navigation")).toMatchAriaSnapshot(`
    - navigation:
      - combobox:
        - option "DEBUG"
        - option "INFO"
        - option "WARNING"
        - option "ERROR" [selected]
        - option "CRITICAL"
      - button "Refresh Logs"
      - link "Download Log File":
        - /url: http://localhost:5000/api/v3/logfile/
    `);

    await page.getByRole("combobox").selectOption("CRITICAL");
    await expect(page.getByRole("navigation")).toMatchAriaSnapshot(`
    - navigation:
      - combobox:
        - option "DEBUG"
        - option "INFO"
        - option "WARNING"
        - option "ERROR"
        - option "CRITICAL" [selected]
      - button "Refresh Logs"
      - link "Download Log File":
        - /url: http://localhost:5000/api/v3/logfile/
    `);

    /** Re-evaluate state reset and DOM click events outside combobox */
    await page.getByRole("combobox").selectOption("WARNING");
    await page.locator("#logging-tab-content").click();
    await page.getByRole("button", { name: "Refresh Logs" }).click();
    await page.getByRole("link", { name: "Download Log File" }).click();

    /** Test external navigation state retention */
    await page.getByRole("link", { name: "visibility View" }).click();
    await page.getByRole("link", { name: "assignment_late Logging" }).click();
  });
});
