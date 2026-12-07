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
    await page.route("**/system/tour_required", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: "false" }),
    );

    await page.goto("/#/settings/display");
    await page.getByRole("button", { name: "Take A Tour" }).click();
  });

  test("navigates across lazy-loaded routes and captures every step", async ({
    page,
  }, testInfo) => {
    const popover = page.locator(".openflexure-tour");
    const title = popover.locator(".driver-popover-title");
    const progress = popover.locator(".driver-popover-progress-text");
    const nextBtn = popover.locator(".driver-popover-next-btn");

    await expect(popover).toBeVisible();
    await expect(title).toHaveText("Welcome!");

    const visitedHashes = new Set();
    const maxSteps = 40;

    for (let i = 0; i < maxSteps; i++) {
      visitedHashes.add(new URL(page.url()).hash);

      const currentTitle = ((await title.textContent()) ?? `step-${i + 1}`).trim();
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
    expect(visitedHashes.size).toBeGreaterThan(2);

    await nextBtn.click();
    await expect(popover).toBeHidden();
  });
});
