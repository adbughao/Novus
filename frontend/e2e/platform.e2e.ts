import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test("student can create an issue and save a proposal", async ({ page }) => {
  const unique = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
  await page.goto("/");
  await page.getByRole("button", { name: "account", exact: true }).click();
  await page.getByRole("button", { name: "Create an account" }).click();
  await page.getByLabel("Username").fill(`test-${unique}`);
  await page.getByLabel("Email").fill(`test-${unique}@example.com`);
  await page.getByLabel("Password").fill("NovusTestPassword123!");
  await page.getByRole("button", { name: "Create account", exact: true }).click();
  await expect(page.getByText(/Signed in as test-/)).toBeVisible();
  await page.getByRole("button", { name: "issues", exact: true }).click();
  await page.getByText("Submit an issue", { exact: true }).click();
  await page.getByLabel("Title", { exact: true }).fill(`Sensor connection fails ${unique}`);
  await page.getByLabel("Problem", { exact: true }).fill("A sensor loses its connection during testing.");
  await page.getByRole("button", { name: "Submit", exact: true }).click();
  const issue = page.locator("article").filter({ hasText: `Sensor connection fails ${unique}` });
  await expect(issue).toBeVisible();
  await issue.locator("..").getByRole("button", { name: "Generate proposal" }).click();
  await page.getByRole("button", { name: "Generate proposal" }).click();
  await page.getByRole("button", { name: "Save proposal" }).click();
  await expect(page.getByText("Saved to your account.")).toBeVisible();
});

test("home and issue views have no serious accessibility violations", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Home feed", exact: true })).toBeVisible();
  for (const view of ["home", "issues"]) {
    await page.getByRole("button", { name: view, exact: true }).click();
    const results = await new AxeBuilder({ page }).analyze();
    expect(results.violations.filter((v) => v.impact === "serious" || v.impact === "critical")).toEqual([]);
  }
});

test("discovery, light mode and mobile navigation work", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Light mode" }).click();
  await expect(page.locator("html")).toHaveClass(/light-theme/);
  await page.getByRole("button", { name: "discover", exact: true }).click();
  await expect(page.getByRole("button", { name: "Random problem & solutions" })).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole("button", { name: "More", exact: true }).click();
  await page.getByRole("button", { name: "papers", exact: true }).click();
  await expect(page.getByRole("heading", { name: "papers", exact: true }).first()).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy();
});
