import { expect, test, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

async function fillLogin(page: Page, password: string) {
  await page.getByLabel("账号", { exact: true }).fill("admin");
  await page.getByLabel("密码", { exact: true }).fill(password);
}

for (const path of ["/login", "/setup"]) {
  test(path + " explains a missing session after login without blaming credentials", async ({ page }) => {
    const unauthorized = { status: 401, json: { error: { code: "UNAUTHENTICATED" } } };
    let attempts = 0;
    await page.route("**/api/setup/status", (route) =>
      route.fulfill({ json: { configured: true, maintenance: false, installationId: "test" } }),
    );
    await page.route("**/api/v1/session", (route) => route.fulfill(unauthorized));
    await page.route("**/api/v1/auth/login", (route) =>
      route.fulfill(++attempts === 1 ? unauthorized : { json: {} }),
    );

    await page.goto(path);
    await fillLogin(page, "test-only");
    const alert = page.getByRole("alert");
    const submit = page.getByRole("button", { name: /登\s*录/ });
    await expect(alert).toHaveCount(0);
    await submit.click();
    await expect(alert).toContainText("账号或密码错误");
    await submit.click();
    await expect(alert).toContainText("账号验证成功，但登录会话未生效");
    await page.getByRole("combobox", { name: "语言 / Language" }).selectOption("en-US");
    await expect(alert).toContainText("Allow cookies for this site");
    expect(attempts).toBe(2);
  });
}

test("HTTPS login, refresh and logout work alongside existing cookies", async ({ page, context, baseURL }) => {
  const dev = process.env.KURA_BROWSER_FIXTURE || resolve(import.meta.dirname, "../../../.phase1-dev");
  const { hostname, protocol } = new URL(baseURL!);
  expect(protocol).toBe("https:");
  // An older cookie and a more specific path can precede the session on HTTP/2.
  await context.addCookies([
    { name: "fixture_theme", value: "dark", domain: hostname, path: "/", secure: true },
    { name: "fixture_locale", value: "zh", domain: hostname, path: "/api", secure: true },
  ]);
  await page.goto("/login");
  await fillLogin(page, readFileSync(resolve(dev, "admin.password"), "utf8").trim());
  const dashboard = page.getByRole("heading", { name: "网关总览", exact: true });
  await page.getByRole("button", { name: /登\s*录/ }).click();
  await expect(dashboard).toBeVisible();
  await page.reload();
  await expect(dashboard).toBeVisible();
  await page.getByRole("button", { name: /退\s*出/ }).click();
  const login = page.getByLabel("账号", { exact: true });
  await expect(login).toBeVisible();
  await page.reload();
  await expect(login).toBeVisible();
});
