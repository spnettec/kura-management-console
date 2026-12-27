import { expect, test, type Page } from "@playwright/test";

function gateway(index: number) {
  return {
    id: "device-" + index,
    name: "Gateway " + index,
    bindingGeneration: 1,
    online: true,
    enabled: true,
    kuraAvailable: false,
    capabilities: ["system.package.manage.v1"],
    lastSeen: new Date().toISOString(),
    uptimeSeconds: 65,
    health: {
      cpuBasisPoints: 0,
      memory: { totalBytes: 1073741824, availableBytes: 536870912 },
      jvm: { processes: 0, osThreads: 0, rssBytes: 0, hotspot: null },
    },
  };
}
async function open(page: Page, items: object[], role = "admin") {
  await page.addInitScript(() => {
    class Stream extends EventTarget {
      onopen?: () => void;
      constructor() {
        super();
        setTimeout(() => this.onopen?.(), 1);
        Object.defineProperty(window, "healthStream", {
          value: this,
          configurable: true,
        });
      }
      close() {}
    }
    Object.defineProperty(window, "EventSource", { value: Stream });
  });
  await page.route("**/api/v1/session", (r) =>
    r.fulfill({
      json: {
        id: "session",
        username: "test",
        tenantId: "test",
        role,
        csrf: "csrf",
      },
    }),
  );
  await page.route("**/api/v1/gateways?*", (r) => {
    const offset = Number(
      new URL(r.request().url()).searchParams.get("offset"),
    );
    return r.fulfill({ json: { items: items.slice(offset, offset + 100) } });
  });
  await page.goto("/gateways");
  await expect(page.locator(".gateway-link").first()).toBeVisible();
}
test("complete roster, independent Agent readings, missing samples and multilingual filters", async ({
  page,
}) => {
  const items: Array<object> = Array.from({ length: 100 }, (_, i) =>
    gateway(i),
  );
  items.push({
    ...gateway(100),
    health: { ...gateway(100).health, cpuBasisPoints: 8500 },
  });
  items.push({
    ...gateway(101),
    online: false,
    health: { ...gateway(101).health, cpuBasisPoints: 9999 },
  });
  items.push({ ...gateway(102), health: null });
  await open(page, items);
  await expect(page.locator(".fraction")).toHaveText(/102\s*\/\s*103/);
  await expect(page.locator(".metric-card.cpu strong")).toHaveText("0.8%");
  await expect(page.locator(".metric-card.heap strong")).toHaveText("—");
  await expect(page.locator("tbody tr")).toHaveCount(20);
  await expect(page.locator("tbody tr").first()).toContainText(
    "CPU 使用率偏高",
  );
  await page.locator("button.attention").click();
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await page.locator("button.off").click();
  await expect(page.locator("tbody tr")).toContainText("device-101");
  await expect(page.locator("tbody")).not.toContainText("99.9%");
  await page.locator("button.unknown").click();
  await expect(page.locator("tbody tr")).toContainText("device-102");
  await page.locator("button.all").click();
  await page
    .getByRole("textbox", { name: "搜索名称、网关 ID 或 IP" })
    .fill("device-99");
  await expect(page.locator("tbody tr")).toContainText("0.0%");
  await expect(page.locator("tbody tr")).toContainText("未发现 JVM");
  await page.locator("header select").selectOption("en-US");
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await expect(page.locator("tbody tr")).toContainText("No JVM detected");
  await page.setViewportSize({ width: 360, height: 760 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(360);
});
test("without admin authority there is no package manager even for a capable Agent", async ({
  page,
}) => {
  await open(page, [gateway(1)], "viewer");
  await page.getByRole("link", { name: "管理", exact: true }).click();
  await expect(page.getByRole("link", { name: "软件包管理" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "查询状态" })).toHaveCount(0);
});
test("JVM measurements refresh by event and an unreadable roster cannot keep showing green samples", async ({
  page,
}) => {
  const items: object[] = [gateway(1)];
  await open(page, items);
  const notify = () =>
    page.evaluate(() =>
      (
        window as unknown as { healthStream: EventTarget }
      ).healthStream.dispatchEvent(new Event("gateway")),
    );
  items[0] = {
    ...gateway(1),
    health: {
      ...gateway(1).health,
      jvm: {
        processes: 1,
        rssBytes: 150,
        osThreads: 9,
        hotspot: {
          observed: 1,
          heapUsedBytes: 9,
          heapCommittedBytes: 10,
          liveThreads: 6,
          gcCollections: 18,
        },
      },
    },
  };
  await notify();
  await expect(page.locator(".metric-card.heap strong")).toHaveText("90.0%");
  await expect(page.locator("tbody")).toContainText("JVM 堆使用率偏高");
  await page.route("**/api/v1/gateways?*", (r) =>
    r.fulfill({ status: 503, json: { error: { code: "UNAVAILABLE" } } }),
  );
  await notify();
  await expect(page.locator(".metric-card.heap strong")).toHaveText("—");
  await expect(page.getByRole("button", { name: "查询状态" })).toHaveCount(0);
  await page.getByRole("link", { name: "管理", exact: true }).click();
  await page.getByRole("link", { name: "软件包管理" }).click();
  await expect(
    page.getByRole("button", { name: "读取已装模块" }),
  ).toBeDisabled();
});
test("archive actions require the matching release signature and pass it with the original digest", async ({page}) => {
  const deb = { name: "test.deb", mimeType: "application/octet-stream", buffer: Buffer.from("!<arch>\n") };
  const sig = { name: "wrong.deb.sig", mimeType: "application/octet-stream", buffer: Buffer.alloc(71, 0xab) };
  const receipt = { filename: deb.name, artifactId: crypto.randomUUID(), sizeBytes: deb.buffer.length, sha256: "f".repeat(64) };
  let uploads = 0;
  const requests: Record<string, unknown>[] = [];
  await page.route("**/api/v1/gateways/device-1/packages/upload", (r) => {
    uploads++;
    expect(r.request().postDataBuffer()).toEqual(deb.buffer);
    return r.fulfill({ json: receipt });
  });
  await page.route("**/api/v1/gateways/device-1/tasks", (r) => {
    requests.push(r.request().postDataJSON().kuraPackageUpgrade);
    return r.fulfill({ json: { id: "task-" + requests.length } });
  });
  await page.route("**/api/v1/tasks/task-*", (r) => {
    const inventory = r.request().url().endsWith("task-1");
    return r.fulfill({ json: {
      id: inventory ? "task-1" : "task-2", gatewayId: "device-1", operation: 54, state: "SUCCEEDED",
      result: inventory ? { packages: [] } : {
        package: "kura-core", action: "install", version: "6.0.0-1", installed: true, sha256: receipt.sha256,
      },
    } });
  });
  await open(page, [{ ...gateway(1), capabilities: ["system.package.manage.v1", "system.package.upgrade.v1", "system.package.signed.v1"] }]);
  await page.getByRole("link", { name: "管理", exact: true }).click();
  await page.getByRole("link", { name: "软件包管理" }).click();
  const d = page.getByRole("region", { name: "软件包管理" });
  await d.getByRole("button", { name: "读取已装模块" }).click();
  await d.getByLabel("选择 deb 文件").setInputFiles(deb);
  const upload = d.getByRole("button", { name: "上传并核对" });
  await expect(upload).toBeDisabled();
  await d.getByLabel(/选择发行签名/).setInputFiles(sig);
  await upload.click();
  await expect(d).toContainText("同名并追加");
  expect(uploads).toBe(0);
  await d.getByLabel(/选择发行签名/).setInputFiles({ ...sig, name: "test.deb.sig" });
  await upload.click();
  await d.getByRole("checkbox").check();
  await d.locator(".package-review button").click();
  await expect.poll(() => requests.length).toBe(2);
  expect(requests[1]).toEqual({
    ...receipt, action: "install", packageName: "kura-core", expectedVersion: "", releaseSignature: "ab".repeat(71),
  });
  await expect(d).toContainText("已完成安装");
});

test("reconciling a refused release shows verification checks without mislabeling a center 403", async ({ page }) => {
  await open(page, [{ ...gateway(1), capabilities: ["system.package.manage.v1", "system.package.signed.v1"] }]);
  await page.evaluate(() => {
    sessionStorage.setItem(
      JSON.stringify(["yofc.package.v1", "test", "session", "device-1", 1]),
      JSON.stringify({ key: "attempt", name: "kura-core", action: "upgrade", digest: "a".repeat(64) }),
    );
  });
  await page.route("**/api/v1/gateways/device-1/task-intents/attempt", (route) =>
    route.fulfill({ json: { id: "original" } }),
  );
  await page.route("**/api/v1/tasks/original", (route) =>
    route.fulfill({ json: {
      id: "original", operation: 54, gatewayId: "device-1", state: "FAILED", error: "FORBIDDEN",
    } }),
  );
  await page.route("**/api/v1/gateways/device-1/tasks", (route) => {
    expect(route.request().postDataJSON().kuraPackageUpgrade.action).toBe("inventory");
    return route.fulfill({ status: 403, json: { error: { code: "FORBIDDEN" } } });
  });
  await page.getByRole("link", { name: "管理", exact: true }).click();
  await page.getByRole("link", { name: "软件包管理" }).click();
  const d = page.getByRole("region", { name: "软件包管理" });
  await d.getByRole("button", { name: "核对原任务" }).click();
  await expect(d).toContainText("网关拒绝了此软件包");
  await expect(d).toContainText("发行签名是否匹配");
  await expect(d).not.toContainText("当前账号没有此操作权限");
  await d.getByRole("button", { name: "读取已装模块" }).click();
  await expect(d).toContainText("当前账号没有此操作权限");
  await expect(d).not.toContainText("网关拒绝了此软件包");
});

test("the legacy catalog also distinguishes a rejected signed module from an account denial", async ({ page }) => {
  const deb = { name: "test.deb", mimeType: "application/octet-stream", buffer: Buffer.from("!<arch>\n") };
  await page.route("**/api/v1/gateways/device-1/packages/upload", (r) =>
    r.fulfill({ json: { filename: deb.name, artifactId: crypto.randomUUID(), sizeBytes: deb.buffer.length, sha256: "f".repeat(64) } }),
  );
  await page.route("**/api/v1/gateways/device-1/tasks", (r) => {
    expect(r.request().postDataJSON().kuraPackageUpgrade.releaseSignature).toBe("cd".repeat(71));
    return r.fulfill({ json: { id: "archive" } });
  });
  await page.route("**/api/v1/tasks/archive", (r) =>
    r.fulfill({ json: { id: "archive", gatewayId: "device-1", operation: 54, state: "FAILED", error: "FORBIDDEN" } }),
  );
  await open(page, [{ ...gateway(1), capabilities: ["kura.catalog.read.v1", "system.package.upgrade.v1", "system.package.signed.v1"] }]);
  await page.getByRole("link", { name: "管理", exact: true }).click();
  await page.getByRole("link", { name: "配置和目录" }).click();
  const panel = page.getByRole("region", { name: "网关目录与部署包" });
  await panel.getByRole("tab", { name: "系统包" }).click();
  await panel.getByLabel("上传 YOFC Kura .deb 软件包并安装升级").setInputFiles(deb);
  await panel.getByLabel(/选择发行签名/).setInputFiles({ ...deb, name: "test.deb.sig", buffer: Buffer.alloc(71, 0xcd) });
  await panel.getByRole("button", { name: "上传并升级 (.deb)" }).click();
  await expect(panel).toContainText("网关拒绝了此软件包");
  await expect(panel).toContainText("发行签名是否匹配");
});

test("module removal pins inventory, needs confirmation, and never repeats an uncertain write", async ({
  page,
}) => {
  const requests: Record<string, unknown>[] = [];
  await page.route("**/api/v1/gateways/device-1/tasks", (r) => {
    expect(r.request().headers()["x-csrf-token"]).toBe("csrf");
    requests.push(r.request().postDataJSON().kuraPackageUpgrade);
    return r.fulfill({ json: { id: "task-" + requests.length } });
  });
  await page.route("**/api/v1/tasks/task-*", (r) => {
    const first = r.request().url().endsWith("task-1");
    return r.fulfill({
      json: {
        id: first ? "task-1" : "task-2",
        gatewayId: "device-1",
        operation: 54,
        state: first ? "SUCCEEDED" : "UNKNOWN",
        result: first
          ? {
              packages: [
                { package: "kura-wires", version: "1.0", state: "installed" },
              ],
            }
          : null,
      },
    });
  });
  await open(page, [gateway(1)]);
  await page.getByRole("link", { name: "管理", exact: true }).click();
  await page.getByRole("link", { name: "软件包管理" }).click();
  const d = page.getByRole("region", { name: "软件包管理" });
  await d.getByRole("button", { name: "读取已装模块" }).click();
  await d.getByLabel("Kura 软件包").selectOption("kura-wires");
  await expect(d).toContainText("请先升级 Agent");
  await d.getByLabel("操作类型").selectOption("remove");
  const submit = d.locator(".package-review button");
  await expect(submit).toBeDisabled();
  await d.getByRole("checkbox").check();
  await submit.click();
  await expect(d).toContainText("切勿重发");
  await expect(submit).toBeDisabled();
  await expect(d).toContainText("task-2");
  await page.reload();
  await expect(d).toBeVisible();
  await expect(d).toContainText("切勿重发");
  await expect(d.getByRole("button", { name: "读取已装模块" })).toBeDisabled();
  await page.route("**/api/v1/gateways/device-1/task-intents/*", (r) =>
    r.fulfill({ json: { id: "task-2" } }),
  );
  await page.route("**/api/v1/tasks/task-2", (r) =>
    r.fulfill({
      json: {
        id: "task-2",
        operation: 54,
        gatewayId: "device-1",
        state: "SUCCEEDED",
        result: {
          action: "remove",
          package: "kura-wires",
          version: "1.0",
          removed: true,
        },
      },
    }),
  );
  await d.getByRole("button", { name: "核对原任务" }).click();
  await expect(d).toContainText("已完成卸载");
  await expect(d.getByRole("button", { name: "读取已装模块" })).toBeEnabled();
  expect(requests).toEqual([
    { action: "inventory", packageName: "", expectedVersion: "" },
    { action: "remove", packageName: "kura-wires", expectedVersion: "1.0" },
  ]);
});

test("a gateway opens as a page with one active tool, history and roster state", async ({
  page,
}) => {
  const items = Array.from({ length: 32 }, (_, i) => ({
    ...gateway(i),
    capabilities: [
      "network.inspect",
      "system.package.manage.v1",
      "kura.configuration.list",
      "kura.snapshot.write",
      "system.control.v1",
      "nm.remote.v1",
    ],
  }));
  const posts: string[] = [];
  page.on("request", (r) => {
    if (r.method() === "POST") posts.push(r.url());
  });
  await open(page, items);
  await page.locator(".fleet-search input").fill("device-");
  await page.locator(".filters .good").click();
  await page.locator(".fleet-search select").selectOption("name");
  await page.locator(".pagination button").last().click();
  const row = page
    .getByRole("row")
    .filter({ hasText: "device-9" })
    .locator(".gateway-link");
  await row.focus();
  await page.keyboard.press("Enter");
  const nav = page.locator(".gateway-nav");
  await expect(page).toHaveURL(/gateway=device-9&view=resources$/);
  await expect(
    page.getByRole("heading", { level: 1, name: "Gateway 9" }),
  ).toBeFocused();
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await expect(page.locator(".fleet")).toBeHidden();
  await expect(page.locator(".vitals")).toBeVisible();
  await expect(page.getByRole("button", { name: "读取网络状态" })).toHaveCount(
    0,
  );
  await nav.getByRole("link", { name: "配置和目录" }).click();
  await expect(page.locator(".vitals")).toBeHidden();
  await expect(
    page.getByRole("button", { name: "列出 Kura 配置" }),
  ).toBeVisible();
  await page.locator(".tool-nav").getByRole("link", { name: "快照" }).click();
  await expect(
    page.getByRole("button", { name: "读取快照列表" }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "列出 Kura 配置" }),
  ).toHaveCount(0);
  await nav.getByRole("link", { name: "网络和系统" }).click();
  await expect(
    page.getByRole("button", { name: "读取网络状态" }),
  ).toBeVisible();
  await page.goBack();
  await expect(page.locator('.tool-nav [aria-current="page"]')).toHaveText(
    "快照",
  );
  await page.goForward();
  await expect(
    page.getByRole("button", { name: "读取网络状态" }),
  ).toBeVisible();
  await nav.getByRole("link", { name: "软件包管理" }).click();
  await expect(
    page.getByRole("button", { name: "读取已装模块" }),
  ).toBeVisible();
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await page.getByRole("link", { name: "返回网关列表" }).click();
  await expect(page).toHaveURL(/\/gateways$/);
  await expect(row).toBeFocused();
  await expect(page.locator(".fleet-search input")).toHaveValue("device-");
  await expect(page.locator(".fleet-search select")).toHaveValue("name");
  await expect(page.locator(".filters .good")).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await expect(page.locator(".pagination button").last()).toBeDisabled();
  expect(posts).toEqual([]);
});

test("deep links are scoped to the roster, permissions and currently advertised capabilities", async ({
  page,
}) => {
  const item = {
    ...gateway(9),
    id: "one & two",
    capabilities: [
      "network.inspect",
      "system.package.manage.v1",
      "system.control.v1",
    ],
  };
  await open(page, [item], "viewer");
  await page.goto("/gateways?gateway=one+%26+two&view=packages");
  await expect(page.locator(".vitals")).toBeVisible();
  await expect(page.getByRole("link", { name: "软件包管理" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "读取已装模块" })).toHaveCount(
    0,
  );
  await page.goto("/gateways?gateway=one+%26+two&view=system");
  await expect(page.locator(".vitals")).toBeVisible();
  await expect(page.getByRole("link", { name: "身份与迁移" })).toHaveCount(0);
  await page.goto("/gateways?gateway=absent&view=transfer");
  await expect(page.getByText("网关不存在或当前账号无权访问")).toBeVisible();
  await page.getByRole("link", { name: "返回网关列表" }).click();
  await expect(page.locator(".gateway-link")).toBeVisible();
});

test("small screens, a language change and a reload keep the selected gateway section", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 760 });
  const item = {
    ...gateway(4),
    name: "Parallels · Ubuntu 26.04",
    capabilities: [
      "system.package.manage.v1",
      "network.inspect",
      "kura.configuration.list",
      "kura.snapshot.write",
    ],
  };
  await open(page, [item]);
  await page.getByRole("link", { name: "管理", exact: true }).click();
  const nav = page.locator(".gateway-nav");
  for (const link of await nav.getByRole("link").all()) {
    await link.click();
    await expect(link).toHaveAttribute("aria-current", "page");
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(360);
  }
  await nav.getByRole("link", { name: "配置和目录" }).click();
  await page.locator(".tool-nav").getByRole("link", { name: "快照" }).click();
  await page.locator("header select").selectOption("en-US");
  await page.reload();
  await expect(
    page.getByRole("button", { name: "Read snapshot list" }),
  ).toBeVisible();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(item.name);
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(360);
});

test("row has only Manage and Logs. Service lines do not depend on the Kura bridge or create a task", async ({
  page,
}) => {
  const reads: string[] = [];
  const tasks: string[] = [];
  page.on("request", (r) => {
    if (r.url().endsWith("/tasks") && r.method() === "POST")
      tasks.push(r.url());
  });
  await page.route("**/api/v1/gateways/device-4/logs", (r) =>
    r.fulfill({
      json: {
        items: [
          { at: new Date().toISOString(), kind: "online" },
          {
            at: new Date().toISOString(),
            kind: "task",
            operation: 1,
            state: "SUCCEEDED",
            id: "abcde123",
          },
        ],
      },
    }),
  );
  await page.route("**/api/v1/gateways/device-4/service-logs", (r) => {
    const { source } = r.request().postDataJSON();
    reads.push(source);
    if (source === "kura")
      return r.fulfill({
        status: 503,
        json: { error: { code: "LOG_UNAVAILABLE" } },
      });
    return r.fulfill({
      json: {
        lines:
          source === "application"
            ? [
                "error <script>window.injected=1</script>",
                "token=literal",
                "x".repeat(500),
              ]
            : ["Agent connected"],
        truncated: true,
        at: new Date().toISOString(),
      },
    });
  });
  await open(page, [gateway(4)]);
  const actions = page.locator("td.row-actions");
  await expect(actions.getByRole("link")).toHaveText(["管理", "日志"]);
  await expect(actions.getByRole("button")).toHaveCount(0);
  await actions.getByRole("link", { name: "日志" }).click();
  await expect(page).toHaveURL(/gateway=device-4&view=logs$/);
  await expect(page.locator(".activity-table")).toContainText("Agent 已连接");
  await expect(page.locator(".activity-table")).toContainText("Agent 状态");
  expect(reads).toEqual([]);
  await page.getByRole("link", { name: "网关服务日志" }).click();
  const tail = page.locator(".service-tail");
  await expect(tail).toContainText("token=literal");
  await expect(tail.locator("script")).toHaveCount(0);
  await page.setViewportSize({ width: 360, height: 780 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(360);
  await page
    .getByRole("searchbox", { name: "筛选已加载的日志" })
    .fill("literal");
  await expect(tail).toHaveText("token=literal");
  await page.getByRole("button", { name: "Agent 服务", exact: true }).click();
  await expect(tail).toHaveText("Agent connected");
  await page.getByRole("button", { name: "Kura 服务", exact: true }).click();
  await expect(page.locator(".gateway-logs [role=alert]")).toContainText(
    "暂时无法读取",
  );
  await expect(tail).toHaveCount(0);
  await page.getByRole("link", { name: "中心记录" }).click();
  await expect(page.locator(".activity-table")).toBeVisible();
  expect(reads).toEqual(["application", "agent", "kura"]);
  expect(tasks).toEqual([]);
});

test("viewer sees only center logs and offline Agent stops local reads", async ({
  page,
}) => {
  let requests = 0;
  await page.route("**/api/v1/gateways/device-2/logs", (r) =>
    r.fulfill({
      json: { items: [{ at: new Date().toISOString(), kind: "offline" }] },
    }),
  );
  await page.route("**/api/v1/gateways/device-2/service-logs", (r) => {
    requests++;
    return r.abort();
  });
  await open(page, [{ ...gateway(2), online: false }], "viewer");
  await page.getByRole("link", { name: "日志" }).click();
  await expect(page.locator(".activity-table")).toContainText("Agent 已断开");
  await expect(page.getByRole("link", { name: "网关服务日志" })).toHaveCount(0);
  await page.goto("/gateways?gateway=device-2&view=serviceLogs");
  await expect(page.locator(".vitals")).toBeVisible();
  await open(page, [{ ...gateway(2), online: false }]);
  await page.getByRole("link", { name: "日志" }).click();
  await page.getByRole("link", { name: "网关服务日志" }).click();
  await expect(page.locator(".gateway-logs")).toContainText("Agent 离线");
  expect(requests).toBe(0);
});

test("downward scrolling appends earlier center and service pages without jumping or double-fetching", async ({
  page,
}) => {
  const pages: string[] = [];
  const entries = Array.from({ length: 100 }, () => ({
    at: new Date().toISOString(),
    kind: "online",
  }));
  await page.route("**/api/v1/gateways/device-7/logs*", (r) => {
    const cursor = new URL(r.request().url()).searchParams.get("cursor");
    pages.push(cursor || "first");
    return r.fulfill({
      json: {
        items: cursor ? [{ ...entries[0], kind: "offline" }] : entries,
        nextCursor: cursor ? null : "earlier",
      },
    });
  });
  const reads: string[] = [];
  await page.route("**/api/v1/gateways/device-7/service-logs", async (r) => {
    const { cursor } = r.request().postDataJSON();
    reads.push(cursor || "first");
    const end = cursor === "L:1" ? 103 : cursor === "L:2" ? 3 : 203;
    const n = Math.min(end, 100);
    await r.fulfill({
      json: {
        lines: Array.from({ length: n }, (_, i) => "row-" + (end - n + i + 1)),
        truncated: false,
        at: new Date().toISOString(),
        nextCursor: end === 203 ? "L:1" : end === 103 ? "L:2" : null,
      },
    });
  });
  await open(page, [gateway(7)]);
  await page.getByRole("link", { name: "日志" }).click();
  const center = page.locator(".activity-history");
  await expect(center.locator("tbody tr")).toHaveCount(100);
  await center.evaluate((e) => {
    e.scrollTop = e.scrollHeight;
  });
  await expect(center.locator("tbody tr")).toHaveCount(101);
  expect(pages).toEqual(["first", "earlier"]);
  await page.getByRole("link", { name: "网关服务日志" }).click();
  const log = page.locator(".service-tail");
  await expect(log).toContainText("row-203");
  expect(await log.evaluate((e) => e.scrollTop)).toBe(0);
  expect(reads).toEqual(["first"]);
  const bottom = await log.evaluate((e) => {
    e.scrollTop = e.scrollHeight;
    return e.scrollTop;
  });
  await expect(page.locator(".log-status")).toContainText("200 行");
  expect(await log.evaluate((e) => e.scrollTop)).toBe(bottom);
  await page.getByRole("button", { name: "加载更多" }).click();
  await expect(page.locator(".history-footer")).toContainText(
    "已到最早可读记录",
  );
  expect((await log.innerText()).split("\n")).toEqual(
    Array.from({ length: 203 }, (_, i) => "row-" + (203 - i)),
  );
  expect(reads).toEqual(["first", "L:1", "L:2"]);
  await page.getByRole("button", { name: "刷新日志" }).click();
  await expect(page.locator(".log-status")).toContainText("100 行");
  expect(await log.evaluate((e) => e.scrollTop)).toBe(0);
  expect(reads).toEqual(["first", "L:1", "L:2", "first"]);
});
test("file rotation stops paging and preserves already read lines", async ({
  page,
}) => {
  await page.route("**/api/v1/gateways/device-3/logs", (r) =>
    r.fulfill({ json: { items: [] } }),
  );
  await page.route("**/api/v1/gateways/device-3/service-logs", (r) =>
    r.request().postDataJSON().cursor
      ? r.fulfill({
          status: 409,
          json: { error: { code: "LOG_CURSOR_EXPIRED" } },
        })
      : r.fulfill({
          json: {
            lines: ["crash trace"],
            at: new Date().toISOString(),
            nextCursor: "L:old",
            truncated: false,
          },
        }),
  );
  await open(page, [gateway(3)]);
  await page.getByRole("link", { name: "日志" }).click();
  await page.getByRole("link", { name: "网关服务日志" }).click();
  await page.getByRole("button", { name: "加载更多" }).click();
  await expect(page.locator(".gateway-logs [role=alert]")).toContainText(
    "请刷新日志",
  );
  await expect(page.locator(".service-tail")).toContainText("crash trace");
  await expect(page.getByRole("button", { name: "加载更多" })).toHaveCount(0);
});

test("Kura status distinguishes absent, ungranted, failed and older bridges", async ({ page }) => {
  const items = ["NOT_INSTALLED", "UNAUTHORIZED", "DISCONNECTED", "DISCONNECTED", undefined].map((bridgeStatus,i) => ({
    ...gateway(i), kuraAvailable: i === 3, health: { ...gateway(i).health, bridgeStatus },
  }));
  await open(page, items);
  for (const [i,label] of ["未安装","未授权","连接异常","已连接","未连接"].entries()) {
    await expect(page.locator("tbody tr").filter({ hasText: "device-" + i })).toContainText(label);
  }
  await page.locator("button.attention").click();
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await expect(page.locator("tbody tr")).toContainText("device-2");
});


test("current IP is independent of name, searchable and blank offline", async ({ page }) => {
  const items = [
    { ...gateway(1), ipAddress: "192.0.2.9", ipSource: "agent" },
    { ...gateway(2), ipAddress: "192.0.2.99", online: false },
    { ...gateway(3), ipAddress: "192.0.2.98", enabled: false },
    { ...gateway(4), ipAddress: "2001:db8::1", ipSource: "peer" },
    gateway(5),
  ];
  await open(page, items);
  const row = (i: number) => page.locator("tbody tr").filter({ hasText: "device-" + i });
  for (const i of [2, 3, 5]) await expect(row(i).locator(".gateway-ip")).toHaveText("---");
  await expect(row(4).locator(".gateway-ip")).toContainText("连接来源");
  const input = page.locator(".fleet-search input");
  await input.fill("192.0.2.9");
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await expect(row(1).locator(".gateway-ip")).toHaveText("192.0.2.9");
  await row(1).locator(".gateway-link").click();
  await expect(page.locator(".gateway-identity .gateway-ip")).toHaveText("192.0.2.9");
  await page.locator(".back-link").click();
  await input.fill("");
  await row(2).locator(".gateway-link").click();
  await expect(page.locator(".gateway-identity .gateway-ip")).toHaveText("---");
  await expect(page.locator(".gateway-page")).not.toContainText("192.0.2.99");
});

const signedGateway = {
  ...gateway(15),
  agentVersion: "0.1.0~r415.update1-1",
  agentUpdate: {
    availableVersion: "0.1.0~r415.update2-1", sha256: "a".repeat(64),
    state: "IDLE", reason: "AVAILABLE", canUpgrade: true,
  },
};

test("Agent upgrade pins the confirmed release and awaits both reconnection and receipt", async ({ page }) => {
  const items = [structuredClone(signedGateway)];
  let sent = 0;
  await page.route("**/api/v1/gateways/device-15/agent-upgrade", async (r) => {
    sent++;
    expect(r.request().method()).toBe("POST");
    expect(r.request().headers()["x-csrf-token"]).toBe("csrf");
    expect(r.request().postDataJSON()).toEqual({
      expectedVersion: signedGateway.agentVersion,
      targetVersion: signedGateway.agentUpdate.availableVersion,
      sha256: signedGateway.agentUpdate.sha256,
    });
    Object.assign(items[0].agentUpdate, {state: "RUNNING", canUpgrade: false, targetVersion: signedGateway.agentUpdate.availableVersion});
    items[0].online = false;
    await r.fulfill({json: {id:"one",state:"QUEUED"}});
  });
  await open(page, items);
  const label = page.locator(".fleet-table .agent-version");
  await expect(label).toContainText(signedGateway.agentVersion);
  await label.getByRole("button").click();
  await expect(page.getByRole("dialog")).toContainText(signedGateway.agentUpdate.availableVersion);
  await page.getByRole("button", {name: "确认升级"}).click();
  await expect(label).toContainText("等待重连");
  await expect(label.getByRole("button")).toHaveCount(0);
  items[0].online = true;
  items[0].agentVersion = signedGateway.agentUpdate.availableVersion;
  Object.assign(items[0].agentUpdate, {state:"SUCCEEDED",reason:"CURRENT"});
  await page.evaluate(() => (window as unknown as {healthStream:EventTarget}).healthStream.dispatchEvent(new Event("gateway")));
  await expect(label).toContainText("升级成功");
  await expect(label).toContainText(signedGateway.agentUpdate.availableVersion);
  expect(sent).toBe(1);
});

test("viewers see the full version but cannot initiate Agent upgrades", async ({page}) => {
  await open(page, [signedGateway], "viewer");
  await expect(page.locator(".agent-version")).toContainText(signedGateway.agentVersion);
  await expect(page.locator(".agent-version button")).toHaveCount(0);
  await page.locator(".gateway-link").click();
  await expect(page.locator(".gateway-heading .agent-version")).toContainText(signedGateway.agentUpdate.availableVersion);
  await expect(page.locator(".agent-version button")).toHaveCount(0);
});

test("per-gateway catalog shares the instance editor and checks task ownership before rendering", async ({page}) => {
  const tasks = new Map<string, object>();
  const posts: {gatewayId:string; body:any}[] = [];
  const gateways = [1,2].map(n => ({ ...gateway(n), kuraAvailable:true,
    capabilities:["kura.catalog.read.v1","kura.admin.write.v1","kura.configuration.list","kura.configuration.get","kura.configuration.update"] }));
  await page.route("**/api/v1/tasks/*", r => r.fulfill({json:tasks.get(r.request().url().split("/").pop()!)}));
  let running = true;
  await page.route("**/api/v1/gateways/*/tasks", async r => {
    const id = crypto.randomUUID(), body = r.request().postDataJSON(), gatewayId = r.request().url().split("/").at(-2)!;
    posts.push({gatewayId,body});
    const method = body.kuraCatalogRead?.method ?? body.kuraAdminAction?.method;
    let result:unknown;
    if (method === "kura.configuration.factoryPids") result = [
      {pid:"line.a",factoryPid:"lab.mqtt"},{pid:"line.b",factoryPid:"lab.opcua"}];
    else if (body.operation === "kura.configuration.get") result = {
      pid:body.kuraConfiguration.pid,locale:"zh",revision:"c".repeat(64),writable:true,updateEnabled:true,
      properties:[{id:"enabled",name:"自动启动",value:true,type:"BOOLEAN",redacted:false,present:true,editable:true},
        {id:"SslManagerService.target",type:"STRING",redacted:false,present:true,editable:false,
          value:"(kura.service.pid="+"org.eclipse.kura.ssl.".repeat(14)+"SslManagerService)"}]};
    else if (method === "kura.system.frameworkProperties") result = {deviceName:"Line A",modelName:"GW-200",javaVersion:"21"};
    else if (method === "kura.inventory.bundles") result = {bundles:[
      {id:1,name:"org.eclipse.osgi",version:"3.25.0",state:"ACTIVE",signed:true},
      {id:4,name:"lab.mqtt",version:"1.0",state:running?"ACTIVE":"RESOLVED",signed:false}]};
    else if (method === "kura.bundle.stop") {
      running=false;
      result={name:"lab.mqtt",version:"1.0",action:"STOPPED"};
    } else throw Error("unexpected task "+body.operation);
    tasks.set(id,{id,gatewayId:gatewayId==="device-2"?"device-1":gatewayId,state:"SUCCEEDED",
      operation:body.kuraConfiguration ? 11 : body.kuraAdminAction ? 53 : 49,result});
    await r.fulfill({status:202,json:{id}});
  });
  await open(page,gateways);
  const tab = (name:string) => page.getByRole("tab",{name,exact:true}).click();
  const button = (name:string|RegExp) => page.getByRole("button",{name,exact:true});
  const enter = async (n:number) => {
    await page.locator(".gateway-link").filter({hasText:"Gateway "+n}).click();
    await page.locator(".gateway-nav").getByText("配置和目录").click();
    await page.locator(".tool-nav").getByText("组件与工厂").click();
  };
  await enter(1);
  await button("查看组件实例").click();
  await page.locator('[data-service="line.a"]').click();
  await expect(button("修改 自动启动")).toBeVisible();
  await expect(button("读取配置详情")).toBeEnabled();
  const table = page.locator(".gw-service-browser .ant-table-content");
  expect(await table.evaluate(el => el.scrollWidth <= el.clientWidth + 1)).toBe(true);
  expect(await button("修改 自动启动").evaluate(el => el.clientWidth)).toBeGreaterThan(40);
  if (process.env.KURA_LAYOUT_EVIDENCE) await page.screenshot({path:process.env.KURA_LAYOUT_EVIDENCE+"/center-services.png",animations:"disabled"});
  await button("修改 自动启动").click();
  await page.getByRole("radio",{name:"否",exact:true}).check();
  await expect(button("确认并提交")).toBeDisabled();
  await page.getByRole("dialog").getByRole("button",{name:/取\s*消/}).click();
  await page.locator(".tool-nav").getByText("网关目录与部署包").click();
  await tab("运行模块");
  await page.getByRole("tabpanel").getByRole("button",{name:/刷\s*新/}).click();
  await expect(button(/^停\s*止$/)).toHaveCount(1);
  await button(/^停\s*止$/).click();
  await page.locator(".ant-popconfirm .ant-btn-primary").click();
  await expect(button(/^启\s*动$/)).toBeVisible();
  expect(posts.filter(p => p.body.kuraAdminAction).map(p => p.body.kuraAdminAction)).toEqual([
    {method:"kura.bundle.stop",target:"lab.mqtt",version:"1.0"}]);
  await tab("系统属性");
  await button("框架属性").click();
  await expect(page.locator(".gw-facts")).toContainText("GW-200");
  // Losing only the bridge must also close an in-progress editor even if the Agent remains online.
  await page.locator(".tool-nav").getByText("组件与工厂").click();
  await button("修改 自动启动").click();
  await expect(page.getByRole("dialog")).toBeVisible();
  const before = posts.length;
  gateways[0] = {...gateways[0], kuraAvailable:false};
  await page.evaluate(() => (window as unknown as {healthStream: EventTarget}).healthStream.dispatchEvent(new Event("gateway")));
  await expect(button("查看组件实例")).toBeDisabled();
  await expect(page.getByRole("dialog")).toHaveCount(0);
  expect(posts.length).toBe(before);
  await page.locator(".back-link").click();
  await enter(2);
  await expect(page.locator("[data-service]")).toHaveCount(0);
  await button("查看组件实例").click();
  await expect(page.locator(".ant-alert-error")).toBeVisible();
  await expect(page.locator("[data-service]")).toHaveCount(0);
  expect(posts.at(-1)?.gatewayId).toBe("device-2");
});

for (const role of ["admin","operator"]) test("service lifecycle uses the selected instance, role " + role, async ({page}) => {
  const tasks = new Map<string, object>();
  const admin = role === "admin";
  const writes:object[] = [];
  await page.route("**/api/v1/tasks/*",r => r.fulfill({json:tasks.get(r.request().url().split("/").pop()!)}));
  await page.route("**/api/v1/gateways/device-1/tasks",async r => {
    const id=crypto.randomUUID();
    const {kuraCatalogRead:read,kuraAdminAction:write}=r.request().postDataJSON();
    let result:unknown;
    if (read?.method==="kura.factory.list") result=["lab.mqtt","lab.opcua"];
    else if (read?.method==="kura.factory.definition") result={pid:read.target,locale:read.locale,
      properties:[{id:"topic",type:"STRING",value:"lab/devices",present:true,redacted:false}]};
    else if (read?.method==="kura.configuration.factoryPids") result=writes.length===1
      ? [...Array.from({length:1250},(_,i) => ({pid:"asset-"+i})),{pid:"line.a",factoryPid:"lab.mqtt"}] : [];
    else if (write) {
      writes.push(write);
      result=write.method==="kura.factory.create"?{created:true,pid:write.target,factoryPid:write.pid}:{deleted:true,pid:write.pid};
    } else throw Error("unexpected command");
    tasks.set(id,{id,gatewayId:"device-1",operation:write?53:49,state:"SUCCEEDED",result});
    await r.fulfill({status:202,json:{id}});
  });
  await open(page,[{...gateway(1),kuraAvailable:true,capabilities:["kura.catalog.read.v1","kura.admin.write.v1"]}],role);
  await page.locator(".gateway-link").click();
  await page.locator(".gateway-nav").getByText("配置和目录").click();
  await page.locator(".tool-nav").getByText("组件与工厂").click();
  const button=(name:string)=>page.getByRole("button",{name,exact:true});
  await button("工厂列表").click();
  await page.locator('[data-service="lab.mqtt"]').click();
  await button("读取工厂定义").click();
  await expect(page.locator(".gw-definition")).toContainText("lab/devices");
  if (!admin) {
    await expect(button("新建工厂实例")).toHaveCount(0);
    expect(writes).toEqual([]);
    return;
  }
  await button("生成 PID").click();
  await expect(page.getByLabel("新实例 PID")).toHaveValue(/^service-/);
  await page.getByLabel("新实例 PID").fill("line.a");
  await button("新建工厂实例").click();
  expect(writes).toEqual([]);
  await page.locator(".ant-popconfirm .ant-btn-primary").click();
  await expect(page.locator('[data-service="line.a"]')).toHaveAttribute("aria-pressed","true");
  await button("删除工厂实例").click();
  await page.locator(".ant-popconfirm .ant-btn-primary").click();
  await expect(page.locator(".gw-directory")).toContainText("没有匹配的记录");
  await expect(page.locator(".ant-alert-success")).toContainText("line.a");
  expect(writes).toEqual([{method:"kura.factory.create",pid:"lab.mqtt",target:"line.a",takeSnapshot:true},
    {method:"kura.factory.delete",pid:"line.a",takeSnapshot:true}]);
});

test("workspace uses revisioned center tasks only, locks unknown writes, and hides unauthorized controls", async ({ page }) => {
  const assets = {pid:"Asset-001", name:"Asset-001", factory:"sim", driver:"PLC", kind:"asset"};
  const driver = {pid:"PLC",name:"PLC",factory:"sim",driver:"",kind:"driver"};
  const tasks = new Map<string,object>();
  const edits:any[] = [];
  const local:string[]=[];
  page.on("request", r => {if (new URL(r.url()).pathname.startsWith("/services/")) local.push(r.url());});
  await page.route("**/api/v1/tasks/*", r=>r.fulfill({json:tasks.get(r.request().url().split("/").pop()!)}));
  await page.route("**/api/v1/gateways/device-1/tasks", async r=>{
    const body=r.request().postDataJSON(), id=crypto.randomUUID();
    const action=body.kuraCatalogRead ?? body.kuraAdminAction;
    const paging = {page:0,size:20,total:1};
    let result:unknown;
    switch (action.method) {
      case "kura.workspace.directory":
        result={...paging,drivers:1,assets:1000,items:[action.workspace.driver===undefined?driver:assets],counts:{PLC:1}};
        break;
      case "kura.workspace.detail":
        result={...paging,item:action.target==="PLC"?driver:assets,revision:action.target==="PLC"?undefined:"r1",
          fields:[{id:"location",name:"Location",type:"STRING",options:[],writable:true,value:"Line 1"}],channels:{}};
        break;
      case "kura.workspace.properties": edits.push(action);break;
      case "kura.workspace.topology":
        result={nodes:[{...assets,inputs:1,outputs:1,x:0,y:0}],edges:[],layoutDelta:true};break;
      default: throw Error(action.method);
    }
    tasks.set(id,{id,gatewayId:"device-1",state:body.kuraAdminAction?"UNKNOWN":"SUCCEEDED",
      error:body.kuraAdminAction?"OUTCOME_UNKNOWN":undefined,operation:body.kuraAdminAction?53:49,result});
    await r.fulfill({json:{id},status:202});
  });
  const gw = {...gateway(1),kuraAvailable:true,capabilities:["kura.workspace.v1","kura.admin.write.v1","kura.catalog.read.v1"]};
  await open(page,[gw]);
  await page.goto("/gateways?gateway=device-1&view=drivers");
  const editor=page.locator(".remote-workspace");
  await editor.locator('[data-item="PLC"]').click();
  const location=editor.locator('[aria-label="location"]');
  await expect(location).toBeDisabled();
  await editor.locator('[data-item="Asset-001"]').click();
  await editor.locator('[data-detail="Asset-001"] details > summary').first().click();
  await location.fill("Line 2");
  page.on("dialog", d=>d.accept());
  const save=editor.locator(".inspector button.primary");
  await save.click();
  await expect(editor).toContainText("保存结果未确认");
  await expect(save).toBeDisabled();
  expect(edits).toEqual([{method:"kura.workspace.properties",pid:"Asset-001",
    workspace:{revision:"r1",changes:{location:"Line 2"},moves:[],added:[],removed:[]}}]);
  await page.locator('.gateway-nav a[href*="view=wires"]').click();
  await expect(editor.locator("canvas").first()).toBeVisible();
  await expect(editor.locator(".title button.primary")).toBeDisabled();
  expect(local).toEqual([]);
  await open(page,[gw],"operator");
  await page.locator(".gateway-link").click();
  await expect(page.locator('.gateway-nav a[href*="view=wires"], .gateway-nav a[href*="view=drivers"]')).toHaveCount(0);
});

test("live workspace keeps samples and exports out of tasks and checks the point receipt", async ({page}) => {
  const asset = {pid:"rack",name:"rack",kind:"asset",driver:"plc",factory:"sim"};
  const driver = {pid:"plc",name:"plc",kind:"driver",driver:"",factory:"sim"};
  const fields = Object.entries({"+type":"READ_WRITE","+value.type":"INTEGER","+enabled":"true"})
    .map(([suffix,value])=>({id:"speed#"+suffix,type:"STRING",options:[],value,writable:true}));
  const paging = {page:0,size:20,total:1};
  const detail = {...paging,item:asset,fields:[],channels:{speed:fields},revision:"r1",pointWrite:true};
  const tasks = new Map<string,object>();
  const writes:object[] = [];
  const reads:string[] = [];
  let stale=true;
  await page.route("**/api/v1/tasks/*", r=>r.fulfill({json:tasks.get(r.request().url().split("/").pop()!)}));
  await page.route("**/api/v1/gateways/device-1/tasks", async r=>{
    const {kuraCatalogRead:read,kuraAdminAction:write}=r.request().postDataJSON();
    const id=crypto.randomUUID();
    let result;
    if(write) {
      writes.push(write);
      result={pid:"rack",results:[{name:"speed",status:"SUCCESS"}]};
    } else if(read.method==="kura.workspace.directory") {
      result={...paging,drivers:1,assets:1,items:[read.workspace.driver===undefined?driver:asset],counts:{plc:1}};
    } else {
      expect(read.method).toBe("kura.workspace.detail");
      result=read.target==="rack"?detail:{...detail,item:driver,channels:{},pointWrite:false};
    }
    tasks.set(id,{id,gatewayId:"device-1",state:"SUCCEEDED",operation:write?53:49,result});
    await r.fulfill({json:{id},status:202});
  });
  await page.route("**/api/v1/gateways/device-1/workspace/live", async r=>{
    const q=r.request().postDataJSON();
    expect(r.request().headers()["x-csrf-token"]).toBe("csrf");
    reads.push(q.kind);
    if(q.kind==="sample") {
      expect(q).toEqual({kind:"sample",pid:"rack",channels:["speed"]});
      return r.fulfill({json:{readings:[{name:"speed",value:123,unit:"rpm"}]}});
    }
    expect(q).toEqual({kind:"export",pid:"rack",page:0});
    await r.fulfill({json:{...detail,revision:stale?"r2":"r1"}});
  });
  await open(page,[{...gateway(1),kuraAvailable:true,capabilities:[
    "kura.workspace.v1","kura.admin.write.v1","kura.catalog.read.v1","kura.workspace.io.v1"]}]);
  await page.goto("/gateways?gateway=device-1&view=drivers");
  const editor=page.locator(".remote-workspace");
  await editor.locator('[data-item="plc"]').click();
  await editor.locator('[data-item="rack"]').click();
  const toggle=editor.locator(".inspector .subtitle button[aria-pressed]");
  const write=editor.locator(".instance-actions button");
  await toggle.click();
  await expect(editor.locator("[data-live-value=speed]")).toHaveText("123 rpm");
  await expect(write).toBeDisabled();
  await toggle.click();
  await editor.locator(".file-exchange > button").click();
  const download=editor.locator(".file-exchange form button[type=button]");
  await download.click();
  await expect(editor.locator(".file-exchange")).toContainText(/重新|变化|改变/);
  stale=false;
  const file=page.waitForEvent("download");
  await download.click();
  expect((await file).suggestedFilename()).toBe("rack-channels.csv");
  expect(reads).toEqual(["sample","export","export"]);
  await write.click();
  await editor.locator(".point-editor input[type=checkbox]").check();
  await editor.locator('[aria-label="speed"]').fill("456");
  await editor.locator(".change-foot button").click();
  expect(writes).toEqual([]);
  page.once("dialog",d=>d.accept());
  await editor.locator(".change-danger").click();
  await expect(editor.locator("[data-point-status=SUCCESS]")).toBeVisible();
  expect(writes).toEqual([{method:"kura.workspace.write",pid:"rack",workspace:{
    revision:"r1",driver:"plc",entries:[{channel:"speed",type:"INTEGER",value:"456"}],
    changes:{},moves:[],added:[],removed:[]}}]);
});

test("remote Web2 preview sends ordered chunks, cancellation issues no task and apply submits only the proof", async ({page})=>{
  const id="op-"+crypto.randomUUID(), fingerprint="a".repeat(64), token=crypto.randomUUID();
  const data=Buffer.alloc(384*1024+10, 65);
  const tasks=new Map<string,object>(), writes:object[]=[];
  let offset=0;
  await page.route("**/api/v1/tasks/*", r=>r.fulfill({json:tasks.get(r.request().url().split("/").pop()!)}));
  await page.route("**/api/v1/gateways/device-1/tasks", async r=>{
    const {kuraAdminAction:write,kuraCatalogRead:read}=r.request().postDataJSON();
    const task=crypto.randomUUID();
    if(write) writes.push(write);
    else expect(read.method).toBe("kura.workspace.directory");
    const result=write?{operationId:id,state:"CORE_COMMITTED"}:
      {page:0,size:20,total:0,drivers:0,assets:0,items:[],counts:{}};
    tasks.set(task,{id:task,gatewayId:"device-1",state:"SUCCEEDED",operation:write?53:49,result});
    await r.fulfill({json:{id:task},status:202});
  });
  await page.route("**/api/v1/gateways/device-1/workspace/live", async r=>{
    expect(r.request().headers()["x-csrf-token"]).toBe("csrf");
    const {kind,request:q}=r.request().postDataJSON();
    expect(kind).toBe("exchange");
    if(q.action==="begin"){
      expect(q.size).toBe(data.length);
      return r.fulfill({json:{token}});
    }
    expect(q.token).toBe(token);
    if(q.action==="append"){
      expect(q.offset).toBe(offset);
      const bytes=Buffer.from(q.data,"base64");
      expect(bytes.equals(data.subarray(offset,offset+384*1024))).toBeTruthy();
      offset+=bytes.length;
      return r.fulfill({json:{offset}});
    }
    expect(q).toMatchObject({action:"preview",scope:"device",format:"xml"});
    expect(offset).toBe(data.length);
    await r.fulfill({json:{operationId:id,fingerprint,latest:"12",creates:0,updates:1,deletes:0,
      excluded:[],unchanged:0,fields:1,changes:[{pid:"demo",keys:["desc"],action:"update",fields:1,removed:0}]}});
  });
  await open(page,[{...gateway(1),kuraAvailable:true,capabilities:[
    "kura.workspace.v1","kura.admin.write.v1","kura.catalog.read.v1","kura.workspace.io.v1","kura.workspace.exchange.v1"]}]);
  await page.goto("/gateways?gateway=device-1&view=drivers");
  await page.locator(".archive-actions button").nth(1).click();
  const dialog=page.locator("dialog[open]");
  await dialog.locator("input[name=archive]").setInputFiles({name:"batch.xml",mimeType:"application/xml",buffer:data});
  await dialog.locator("button.primary:visible").click();
  await expect(dialog.locator("[data-change]")).toContainText("demo");
  page.once("dialog",d=>d.dismiss());
  await dialog.locator("button.primary:visible").click();
  await expect(dialog.locator("[role=alert]")).toBeVisible();
  expect(writes).toHaveLength(0);
  await expect(dialog.locator("[data-receipt]")).toHaveCount(0);
  page.once("dialog",d=>d.accept());
  await dialog.locator("button.primary:visible").click();
  await expect(dialog.locator("[data-receipt=CORE_COMMITTED]")).toBeVisible();
  expect(writes).toEqual([{method:"kura.workspace.apply",pid:id,
    workspace:{revision:fingerprint,changes:{},moves:[],added:[],removed:[]}}]);
});
