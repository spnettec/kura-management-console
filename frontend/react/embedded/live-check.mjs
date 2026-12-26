// SPDX-License-Identifier: EPL-2.0
// Read-only production smoke check. No privileged maintenance or configuration writes.
import { chromium } from "@playwright/test";
import { parseArgs } from "node:util";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

const { values } = parseArgs({ options: {
  url: {type:"string"}, mode: {type:"string", default:"react"}, username: {type:"string"},
  "check-maintenance": {type:"boolean"}, "check-parity": {type:"boolean"},
  "expect-graph": {type:"string"}, "check-push": {type:"boolean"}, "check-migration": {type:"boolean"},
  "password-file": {type:"string"}, "spki-file": {type:"string"},
} });
const origin = new URL(values.url);
if (origin.protocol !== "https:" || origin.href !== origin.origin + "/" || !["dual","react"].includes(values.mode))
  throw Error("Supply --url https://gateway[:port] and optionally --mode react|dual");
if (Boolean(values.username) !== Boolean(values["password-file"]))
  throw Error("Supply both --username and --password-file to check an existing administrator session.");
const migration = values["check-migration"];
const maintenance = values["check-maintenance"];
const parity = values["check-parity"];
if (parity && !values.username) throw Error("--check-parity requires gateway credentials.");
if (maintenance && !values.username) throw Error("--check-maintenance requires gateway credentials.");
if (migration && !values.username) throw Error("--check-migration requires gateway credentials.");
const graph = values["expect-graph"];
if ((graph !== undefined && (!values.username || !/^\d{1,7}-\d{1,7}$/.test(graph))) || (values["check-push"] && !graph))
  throw Error("Use --expect-graph NODES-EDGES with credentials. --check-push also requires live wire traffic.");
const args = [];
if (values["spki-file"]) {
  // Only for a test appliance with a pre-verified SHA-256 SPKI. Never accept every certificate.
  const pin = readFileSync(values["spki-file"],"utf8").trim();
  if (!/^[A-Za-z0-9+/]{43}=$/.test(pin)) throw Error("Expected a single base64 SHA-256 SPKI");
  args.push("--ignore-certificate-errors-spki-list="+pin);
}
const browser = await chromium.launch({args,channel:process.env.KURA_BROWSER_CHANNEL || undefined});
let stage = "opening gateway";
const problems = [];
const status = new Map();
const report = { mode:values.mode, loginPage:false, authenticated:false };
try {
  const page = await browser.newPage({ locale:"zh-CN",serviceWorkers:"block" });
  page.setDefaultTimeout(15000);
  await page.route("**/*", async route => {
    const request = route.request();
    const url = new URL(request.url());
    if (url.origin !== origin.origin || url.pathname.startsWith("/admin/") || url.pathname.startsWith("/api/") ||
        (!["GET","HEAD"].includes(request.method()) &&
         !(request.method() === "POST" && ["/services/session/v1/login/password","/services/session/v1/logout"].includes(url.pathname)))) {
      problems.push("unexpected origin or operation");
      return route.abort();
    }
    await route.continue();
  });
  page.on("pageerror", () => problems.push("page error"));
  page.on("response", response => status.set(new URL(response.url()).pathname, response.status()));
  const nav = id => page.locator('[data-nav="'+id+'"]');
  const button = name => page.getByRole("button",{ name,exact:true });
  const ok = path => assert.equal(status.get("/services/"+path),200,path);
  const policy = page.waitForResponse(response => new URL(response.url()).pathname === "/services/session/v1/authenticationInfo");
  await Promise.all([policy, page.goto(origin.origin+"/console/")]);
  await page.locator("#login-user").waitFor();
  await page.locator("#login-password").waitFor();
  ok("session/v1/authenticationInfo");
  report.loginPage = true;
  if (values.username) {
    stage = "administrator login and capability check";
    await page.locator("#login-user").fill(values.username);
    await page.locator("#login-password").fill(readFileSync(values["password-file"],"utf8").replace(/\r?\n$/,""));
    const capabilities = page.waitForResponse(response =>
      new URL(response.url()).pathname === "/services/local/v1/features");
    await button("登录").click();
    const features = await (await capabilities).json();
    assert.equal(features.web2, values.mode === "dual", "unexpected Web2 availability");
    report.web2 = features.web2;
    await nav("configuration").waitFor();
    ok("session/v1/currentIdentity");
    ok("local/v1/features");
    assert.equal(await page.locator('a[href="/admin/auth"]').count(),Number(values.mode === "dual"));
    stage = "device information and single-gateway directory";
    await page.waitForFunction(()=>!!performance.getEntriesByType("resource").find(r=>r.name.endsWith("/system/v1/properties/framework")));
    ok("system/v1/properties/framework");
    assert(![...status.keys()].some(path => path.includes("configurableComponents") || path.endsWith("/local/v1/configuration")));
    report.pages = await page.locator("[data-nav]").evaluateAll(items=>items.map(item=>item.dataset.nav));
    await nav("configuration").click();
    await page.getByRole("combobox",{name:/配置 PID|Configuration PID/}).waitFor();
    stage = "deep link";
    await page.reload();
    await page.getByRole("combobox",{name:/配置 PID|Configuration PID/}).waitFor();
    // Exercise the same deployed dialogs as an operator, without selecting or
    // uploading files. The route guard still permits only login/logout POSTs.
    async function inspectDialog(name, selector) {
      await button(name).click();
      const dialog = page.getByRole("dialog", {name, exact:true});
      await dialog.locator(selector).waitFor();
      await dialog.getByRole("button", {name:"关闭", exact:true}).click();
      await dialog.waitFor({state:"hidden"});
    }
    if (migration) {
      stage = "component catalog and snapshot import controls";
      await button("操作回执").waitFor();
      await inspectDialog("实例管理",'select[name="factory"]');
      ok("local/v1/components/catalog");
      await nav("snapshots").click();
      await inspectDialog("导入快照文件",'input[name="archive"]');
      report.migration = ["catalog", "receipts", "snapshot-import"];
      if (report.pages.includes("services")) {
        stage = "service directory and new component";
        await nav("services").click();
        await page.locator(".service-list .gw-search small").waitFor();
        ok("local/v1/components/services");
        await inspectDialog("新建组件",'select[name="factory"]');
        report.migration.push("services");
      }
      if (report.pages.includes("drivers")) {
        stage = "driver and asset creation controls";
        await nav("drivers").click();
        await inspectDialog("新建驱动",'input[name="pid"]');
        await inspectDialog("新建资产",'select[name="driver"]');
        report.migration.push("drivers", "assets");
      }
    }
    if (maintenance) {
      stage = "SSL profiles";
      await nav("ssl").click();
      await page.locator(".ssl-list").waitFor();
      ok("local/v1/ssl/catalog");
      if (await page.locator(".ssl-list button").count()) {
        await page.locator(".ssl-form").waitFor();
        ok("local/v1/ssl/configuration");
      }
      stage = "device logs";
      await nav("logs").click();
      await page.locator(".log-panel").waitFor();
      ok("local/v1/logs/sources");
      if (await page.locator(".log-stream").count()) {
        await page.locator(".log-bar span").first().filter({hasText:/[0-9]/}).waitFor();
        ok("local/v1/logs/lines");
      }
      stage = "script engines";
      await nav("scripts").click();
      await page.waitForFunction(() => document.querySelector(".script-toolbar select")?.options.length > 0);
      ok("local/v1/scripts/languages");
      report.maintenance = ["ssl","logs","scripts"];
    }
    if (parity) {
      report.parity = [];
      const visit = async (name,path) => {
        stage = "local tool "+name;
        const response = page.waitForResponse(r=>new URL(r.url()).pathname==="/services/"+path);
        await nav(name).click();
        assert.equal((await response).status(),200,path);
        report.parity.push(name);
      };
      await visit("diagnostics","local/v1/diagnostics/status");
      await page.locator(".ops-metrics strong").first().waitFor();
      await page.locator('[data-tool="threads"]').click();
      await button("查看堆栈").first().click();
      await page.locator(".ops-inset pre").waitFor();
      ok("local/v1/diagnostics/threads");
      await button("关闭堆栈").click();
      report.parity.push("stack");
      await visit("events","local/v1/events");
      await button("暂停").click();
      await visit("protection","local/v1/protection/status");
      await button("重载安全策略指纹").waitFor();
      if (report.pages.includes("remote")) {
        await visit("remote","local/v1/remote/status");
        for (const link of ["bridge","center","control"]) await page.locator('[data-link="'+link+'"] strong').waitFor();
        await button("生成 CSR").waitFor();
        ok("local/v1/remote/requests");
      }
      stage = "keystore service definitions";
      await nav("certificates").click();
      await button("密钥库服务").click();
      await page.locator("[data-store]").first().waitFor();
      ok("local/v1/stores/catalog");
      report.parity.push("stores");
      if (report.pages.includes("drivers")) {
        stage = "driver descriptor index";
        await nav("drivers").click();
        await button("驱动发现").click();
        const dialog = page.locator("dialog[open]");
        await dialog.locator("select").first().waitFor();
        if (await dialog.locator("select option").count()) {
          await dialog.locator(".point-schema summary").first().waitFor();
          ok("local/v1/points/descriptor");
          report.parity.push("descriptor");
        }
        await dialog.getByRole("button", {name:"关闭",exact:true}).click();
      }
    }
    if (graph) {
      stage = "wire topology";
      const push = "/services/workspace/v1/activity";
      let streams = 0, resumed = false;
      page.on("response", response => {
        if (new URL(response.url()).pathname === push && response.status() === 200) {
          streams++;
          if (response.request().headers()["last-event-id"]) resumed = true;
        }
      });
      await nav("wires").click();
      await page.locator('[data-graph-ready="'+graph+'"]').waitFor();
      ok("workspace/v1/topology");
      report.graph = graph;
      if (migration) {
        stage = "wire node and snapshot controls";
        await inspectDialog("管理节点",'input[name="pid"]');
        await inspectDialog("Wires 快照",'input[name="archive"]');
        report.migration.push("nodes", "wires-snapshot");
      }
      if (values["check-push"]) {
        // A stream is renewed every 45 s. Check real visible lines, not just HTTP success.
        stage = "wire activity and renewal";
        const waitForFrame = previous => page.waitForFunction(previous => {
          const data = document.querySelector(".activity-layer")?.dataset;
          return data && Number(data.events) > previous.events && Number(data.frames) > previous.frames;
        }, previous, {timeout:15000});
        const counters = () => page.locator(".activity-layer").evaluate(({dataset:d}) => ({
          events:Number(d.events), frames:Number(d.frames), batches:Number(d.batches), dropped:Number(d.dropped)
        }));
        await waitForFrame({events:0,frames:0});
        await page.waitForResponse(r => new URL(r.url()).pathname === push && r.status() === 200 &&
          !!r.request().headers()["last-event-id"], { timeout:60000 });
        const atRenewal = await counters();
        await waitForFrame(atRenewal);
        report.push = { ...await counters(), streams, resumed };
        assert(streams >= 2 && resumed && report.push.batches > 1);
      }
    }
    stage = "logout";
    await button("退出").click();
    await page.locator("#login-user").waitFor();
    assert([200,204].includes(status.get("/services/session/v1/logout")));
    stage = "checking the signed-out session";
    await page.reload();
    await page.locator("#login-user").waitFor();
    assert.equal(await nav("configuration").count(),0);
    report.authenticated = true;
  }
  stage = "request isolation";
  assert.equal(problems.length,0);
  console.log(JSON.stringify(report));
} catch {
  // Do not emit Playwright call logs, form values, or response bodies.
  console.error("Gateway smoke check failed during "+stage);
  process.exitCode = 1;
} finally {
  await browser.close();
}
