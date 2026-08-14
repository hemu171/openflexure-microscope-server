import { test, expect } from "@playwright/test";

test("test", async ({ page }) => {
  await page.goto("http://localhost:5000/index.html");
  await page.getByRole("button", { name: "Close" }).click();
  await page.getByRole("button", { name: "OK" }).click();
  await page.getByRole("link", { name: "assignment_late Logging" }).click();
  await expect(page.locator("#logging-tab-content")).toMatchAriaSnapshot(`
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
    - paragraph:
      - text: No log entries found at the current filter level (
      - strong: WARNING
      - text: or higher).
    - paragraph: You can include lower levels using the dropdown in the top left.
    `);
  await page.getByRole("button", { name: "Refresh Logs" }).click();
  await page.getByRole("link", { name: "Download Log File" }).click();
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
  await page.getByRole("combobox").selectOption("WARNING");
  await page.locator("#logging-tab-content").click();
  await page.getByRole("button", { name: "Refresh Logs" }).click();
  await page.getByRole("link", { name: "Download Log File" }).click();
  await page.getByRole("link", { name: "visibility View" }).click();
  await page.getByRole("link", { name: "assignment_late Logging" }).click();
});
