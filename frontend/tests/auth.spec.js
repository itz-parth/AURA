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

  test("login form exposes email, password, and submit controls", async ({
    page,
  }) => {
    await page.goto("/login");

    await expect(page.locator("#login-email")).toBeVisible();
    await expect(page.locator("#login-email")).toHaveAttribute("type", "email");
    await expect(page.locator("#login-password")).toHaveAttribute(
      "type",
      "password"
    );
    await expect(page.getByRole("button", { name: /enter aura/i })).toBeVisible();
  });

  test("signup form exposes username, email, password, and submit controls", async ({
    page,
  }) => {
    await page.goto("/signup");

    await expect(page.locator("#signup-username")).toBeVisible();
    await expect(page.locator("#signup-email")).toHaveAttribute(
      "type",
      "email"
    );
    await expect(page.locator("#signup-password")).toHaveAttribute(
      "type",
      "password"
    );
    await expect(
      page.getByRole("button", { name: /create account/i })
    ).toBeVisible();
  });

  test("password visibility toggle switches the input type", async ({
    page,
  }) => {
    await page.goto("/login");

    await page.getByRole("button", { name: "Show password" }).click();

    await expect(page.locator("#login-password")).toHaveAttribute(
      "type",
      "text"
    );
  });

  test("unauthenticated users are redirected from protected routes", async ({
    page,
  }) => {
    await page.goto("/nexus");

    await expect(page).toHaveURL(/\/login$/);
  });
});
