import { expect, type Locator, type Page } from "@playwright/test";

const sections = {
  configuration: /^(配置和目录|Configuration & catalog)$/,
  network: /^(网络和系统|Network & system)$/,
  identity: /^(身份与迁移|Identity & transfer)$/,
};

export async function openGatewayTool(
  page: Page,
  link: Locator,
  view:
    | "configuration"
    | "snapshots"
    | "network"
    | "firewall"
    | "imported"
    | "nm"
    | "boot"
    | "handoff"
    | "system"
    | "certificate"
    | "transfer",
  available = true,
) {
  await link.click();
  const name = ["configuration", "snapshots"].includes(view)
    ? sections.configuration
    : ["certificate", "transfer"].includes(view)
      ? sections.identity
      : sections.network;
  const section = page.getByRole("link", { name });
  if (!available) {
    await expect(page.locator(".gateway-nav")).toBeVisible();
    if (await section.count()) await section.click();
    await expect(
      page.locator(`.gateway-page a[href$="view=${view}"]`),
    ).toHaveCount(0);
    return;
  }
  await section.click();
  if (new URL(page.url()).searchParams.get("view") !== view) {
    await page.locator(`.tool-nav a[href$="view=${view}"]`).click();
  }
  await expect(page).toHaveURL(new RegExp("view=" + view + "$"));
}

// Live task-history fixtures still need a real read receipt, independently
// of the dashboard. Opening either log view must never create a status task.
export async function authenticatedPost(
  page: Page,
  path: string,
  data: object,
) {
  // Reuse the browser's pinned TLS connection and authenticated origin.
  return page.evaluate(
    async ({ path, data }) => {
      const { csrf } = await (await fetch("/api/v1/session")).json();
      const result = await fetch(path, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf },
        body: JSON.stringify(data),
      });
      return result.status;
    },
    { path, data },
  );
}

export async function seedStatusReceipt(page: Page, gateway: string) {
  const status = await authenticatedPost(
    page,
    "/api/v1/gateways/" + encodeURIComponent(gateway) + "/tasks",
    { operation: "agent.status", idempotencyKey: crypto.randomUUID() },
  );
  expect(status).toBe(202);
}
