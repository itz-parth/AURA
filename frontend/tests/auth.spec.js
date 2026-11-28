import { test, expect } from "@playwright/test";

test.describe("AURA frontend", () => {
  test("login page loads and shows sign-up link", async ({ page }) => {
    await page.goto("/login");
    await expect(page.locator("h2")).toContainText("tune in");
    await expect(page.locator('a[href="/signup"]')).toBeVisible();
  });

  test("signup page loads and shows login link", async ({ page }) => {
    await page.goto("/signup");
    await expect(page.locator("h2")).toContainText("Find your frequency");
    await expect(page.locator('a[href="/login"]')).toBeVisible();
  });
});
