import { test, expect } from "@playwright/test";

test.describe("Guided Tour", () => {
  test.beforeEach(async ({ page }) => {
    page.on("pageerror", (error) => {
      throw error;
    });

    // Prevent CalibrationWizard and auto-tour from opening mid-test
    await page.route("**/calibration_required", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: "false" }),
    );

    // Enforce Tour at start
    await page.route("**/system/tour_required", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: "true" }),
    );

    await page.goto("http://localhost:5000/index.html");
  });

  test("shows tour on page load and continues", async ({ page }) => {
    await expect(page.locator(".openflexure-tour")).toBeVisible();
    await page.getByRole("button", { name: "Close" }).click();
    await page.getByRole("button", { name: "Continue tour" }).click();
  });

  test("shows tour on page load and skips", async ({ page }) => {
    await expect(page.locator(".openflexure-tour")).toBeVisible();
    await page.getByRole("button", { name: "Close" }).click();
    await page.getByRole("button", { name: "Confirm Exit" }).click();
  });

  test("shows tour button in settings tab", async ({ page }) => {
    await page.getByRole("button", { name: "Close" }).click();
    await page.getByRole("button", { name: "Confirm Exit" }).click();
    await page.getByRole("link", { name: /Settings/ }).click();
    await expect(page.getByRole("button", { name: "Take A Tour" })).toBeVisible();
  });

  test("navigates across tabs and captures every step", async ({ page }, testInfo) => {
    const popover = page.locator(".openflexure-tour");
    const title = popover.locator(".driver-popover-title");
    const progress = popover.locator(".driver-popover-progress-text");
    const nextBtn = popover.locator(".driver-popover-next-btn");

    await expect(popover).toBeVisible();
    await expect(title).toHaveText("Welcome!");

    const visitedSteps = new Set();
    // Arbitrary number of max steps
    const maxSteps = 100;

    for (let i = 0; i < maxSteps; i++) {
      const currentTitle = ((await title.textContent()) ?? `step-${i + 1}`).trim();
      visitedSteps.add(currentTitle);

      const slug = currentTitle
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, "-")
        .replace(/(^-|-$)/g, "");
      const stepNum = String(i + 1).padStart(2, "0");

      const screenshot = await page.screenshot({
        path: testInfo.outputPath(`tour-${stepNum}-${slug}.png`),
        animations: "disabled",
      });

      await testInfo.attach(`Step ${stepNum}: ${currentTitle}`, {
        body: screenshot,
        contentType: "image/png",
      });

      if (currentTitle === "You're ready to go!") break;

      const currentProgress = await progress.textContent();
      await nextBtn.click();
      await expect(progress).not.toHaveText(currentProgress ?? "");
    }

    await expect(title).toHaveText("You're ready to go!");
    expect(visitedSteps.size).toBeGreaterThan(2);

    await nextBtn.click();
    await expect(popover).toBeHidden();
  });
});
