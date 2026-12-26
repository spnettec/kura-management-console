// SPDX-License-Identifier: EPL-2.0
// The browser cannot reach a live service. Exercise the production entry and
// optional adapters against deterministic REST contracts, including clock skew.
import assert from "node:assert/strict";
import { test, before, after } from "node:test";
import { chromium } from "@playwright/test";
import { build } from "vite";

const origin = "https://gateway.invalid";
const prefix = "/services/";
const net = "networkConfiguration/v1/transactions";
const firewall = "local/v1/firewall";
const configuration = { interface: "eth0", addresses: ["192.0.2.7/24"], dhcp4: false, mtu: 1500,
  nameservers: [], searchDomains: ["example.test"], routes: [{ to: "default", via: "192.0.2.1" }] };
const policy = { inputPolicy: "drop", forwardPolicy: "drop", outputPolicy: "accept", allowIcmp: true };
const candidate = { schemaVersion: 4, input: [], portForward: [], nat: [], ipv4: policy, ipv6: policy };
let browser;
const files = new Map();

before(async () => {
  const result = await build({ root: import.meta.dirname, base: "/console/", configFile: false,
    build: { write: false }, logLevel: "error" });
  for (const item of result.output) files.set("/console/" + item.fileName, item.code ?? item.source);
  browser = await chromium.launch({ channel: process.env.KURA_BROWSER_CHANNEL || undefined });
});
after(async () => browser?.close());

async function load(t, options = {}) {
  const gateway = options.origin ?? origin;
  const page = options.context ? await options.context.newPage() : await browser.newPage({ locale: "zh-CN", viewport: {width: 1440, height: 960} });
  const writes = [], errors = [];
  const features = options.features ?? ["network", "interfaces", "firewall"];
  const admin = options.admin !== false;
  const serverTime = Date.now() - 25 * 3600000;
  let transaction, operation;
  let token = options.signIn ? "" : "fixture-session";
  t.after(async () => { await page.close(); assert.deepEqual(errors, []); });
  page.setDefaultTimeout(4000);
  page.on("dialog", dialog => dialog.accept());
  page.on("pageerror", error => errors.push(error.message));
  page.on("console", line => {
    if (line.type() === "error" && !line.text().includes("Failed to load resource")) errors.push(line.text());
  });
  await page.route("**/*", async route => {
    const req = route.request(), url = new URL(req.url());
    const json = (data, status = 200) => route.fulfill({ status, json: data, headers: { Date: new Date(serverTime).toUTCString() } });
    if (url.origin !== gateway) { errors.push(url.origin); return route.abort(); }
    if (url.pathname === "/console/skin/theme.json") return json({});
    if (url.pathname.startsWith("/console/")) {
      const file = url.pathname === "/console/" ? "/console/index.html" : url.pathname;
      if (!files.has(file)) { errors.push(file); return route.abort(); }
      if (options.onChunk && /\/Extensions-[^/]+\.js$/.test(file)) await options.onChunk();
      const contentType = file.endsWith(".js") ? "text/javascript" : file.endsWith(".css") ? "text/css" : "text/html";
      return route.fulfill({ contentType, body: files.get(file) });
    }
    const path = url.pathname.slice(prefix.length);
    options.observe?.(path, req);
    if (options.policy && path === "session/v1/authenticationInfo") return route.fulfill(options.policy());
    if (path === "session/v1/xsrfToken") return token ? json({ xsrfToken: token }) : json({},401);
    if (options.signIn && path === "session/v1/authenticationInfo") return json(options.signIn);
    if (options.signIn && path.startsWith("session/v1/login/")) {
      writes.push({path, method:req.method(), body:req.postData()});
      token = "authenticated";
      return json({ passwordChangeNeeded:!!options.locked });
    }
    if (!url.pathname.startsWith(prefix) || !token || req.headers()["x-xsrf-token"] !== token)
      errors.push("Unprotected request " + url.pathname);
    if (options.signIn && path === "session/v1/changePassword") {
      writes.push({path, method:req.method()});
      token = "rotated";
      return route.fulfill({ status:204 });
    }
    if (options.signIn && path === "session/v1/logout") {
      writes.push({path, method:req.method()});
      token = "";
      return route.fulfill({ status:204 });
    }
    if (options.handle && await options.handle({route, req, url, path, json})) return;
    if (req.method() === "GET") {
      if (path === "session/v1/currentIdentity")
        return json({ name: "local", passwordChangeNeeded: false, permissions: admin ? ["kura.admin"] : ["network.status"] });
      if (path === "local/v1/features") return json({ features, web2: false });
      if (path === "networkStatus/v1/status") return json({ interfaces: [
        { id:"eth0",interfaceName:"eth0",state:"UP",mtu:1500,type:"ETHERNET" }
      ] });
      if (path === net + "/view") return json({ schemaVersion: 1, revision: 7, sourceDigest: "a".repeat(64),
        configurations: [{ config: configuration, writable: true }], transaction });
      if (path === net + "/tx") return json(transaction);
      if (path === firewall) return json({ revision:"9007199254740993", projectable:true, editId:"draft", candidate, transaction:operation });
    } else {
      const body = req.postDataJSON();
      writes.push({ path, body });
      if (path === net) {
        transaction = { id:"tx", state:"WAIT_CONFIRM", deadlineUnixMs:serverTime+90000 };
        if (options.lost) return route.abort();
        return json({ ...transaction, confirmationToken: "memory-only" }, 202);
      }
      if (path === net+"/tx/confirm" || path === net+"/tx/rollback") {
        transaction = { id:"tx", state:path.endsWith("confirm") ? "COMMITTED" : "ROLLED_BACK" };
        return json(transaction);
      }
      if (path === firewall+"/prepare") {
        operation = { id:"fw", requestId:body.requestId, state:"WAIT_CONFIRM", remainingSeconds:90, confirm:true, rollback:true };
        if (options.lost) return route.abort();
        return json(operation);
      }
      if (path === firewall+"/outcome") return json(operation);
      if (path === firewall+"/rollback") {
        operation = { ...operation, state:"ROLLED_BACK", remainingSeconds:0, confirm:false, rollback:false };
        return json(operation);
      }
    }
    errors.push(req.method()+" "+path);
    return route.abort();
  });
  await page.goto(gateway+"/console/#/"+(options.view ?? "network"));
  await page.locator(options.signIn ? ".signin" : "[data-nav="+(options.view ?? "network")+"]").waitFor();
  const button = name => page.getByRole("button", {name, exact:true});
  const fill = (name, value) => page.locator('[name="'+name+'"]').fill(value);
  return {page, writes, button, fill};
}

for (const op of ["confirm", "rollback"]) test("network "+op+" uses the gateway clock and the original candidate", async t => {
  const {page, button, writes, fill} = await load(t);
  await button("编辑").click();
  await fill("mtu","1400");
  await button("预检并临时应用").click();
  await button("核对事务").click();
  await button(op === "confirm" ? "确认保留" : "立即回退").click();
  await page.getByText(op === "confirm" ? "COMMITTED" : "ROLLED_BACK",{exact:true}).waitFor();
  assert.equal(writes.length,2);
  assert.equal(writes[0].path,net);
  assert.deepEqual(writes[0].body.change, { expectedRevision:7,sourceDigest:"a".repeat(64),confirmSeconds:90,
    config:{...configuration,mtu:1400} });
  assert.deepEqual(writes[1], {path:net+"/tx/"+op,body:{confirmationToken:"memory-only"}});
  const retained = await page.evaluate(() => JSON.stringify([localStorage,sessionStorage,location.href,document.body.innerText]));
  assert(!retained.includes("memory-only"));
});

test("lost prepare is never replayed or confirmed by a different view", async t => {
  const {page,button,writes,fill} = await load(t,{lost:true});
  await button("编辑").click();
  await fill("mtu","1400");
  await button("预检并临时应用").click();
  await page.locator('[role=alert]').first().waitFor();
  await page.reload();
  await page.getByText("WAIT_CONFIRM",{exact:true}).waitFor();
  assert.equal(await button("确认保留").count(),0);
  assert.equal(await button("编辑").count(),0);
  assert.equal(writes.length,1);
});

test("a lost firewall response is reconciled by request ID before rollback", async t => {
  const {page,button,writes,fill} = await load(t,{lost:true});
  await button("添加 入站端口").click();
  await fill("source","192.0.2.7/32");
  await fill("first","9443");
  await fill("last","9443");
  await button("预检并临时应用").click();
  await page.locator('[role=alert]').first().waitFor();
  await button("核对原请求").click();
  await button("立即回退").click();
  await page.getByText("ROLLED_BACK",{exact:true}).waitFor();
  const requestId = writes[0].body.requestId;
  assert.deepEqual(writes, [
    {path:firewall+"/prepare",body:{requestId,editId:"draft",operation:"append",section:"input",confirmSeconds:90,
      row:{family:"ipv4",protocol:"tcp",source:"192.0.2.7/32",first:9443,last:9443}}},
    {path:firewall+"/outcome",body:{requestId}},
    {path:firewall+"/rollback",body:{requestId,id:"fw"}}
  ]);
});

test("non-admin network status offers no write controls", async t => {
  const {page,button,writes} = await load(t,{admin:false});
  await page.getByText("UP",{exact:true}).waitFor();
  assert.equal(await button("编辑").count(),0);
  assert.equal(await button("修改策略").count(),0);
  assert.equal(await page.locator('a[href="/admin/auth"]').count(),0);
  assert.deepEqual(writes,[]);
});


test("a late page import never mounts or reads data in a replacement route", { timeout: 15000 }, async t => {
  const pause = Promise.withResolvers(), started = Promise.withResolvers();
  const {page,writes} = await load(t,{onChunk: () => { started.resolve(); return pause.promise; }});
  const requests = [];
  page.on("request", req => { if (req.url().includes("networkStatus/v1/")) requests.push(req.method()); });
  try {
    await started.promise;
    await page.locator("[data-nav=account]").click();
    await page.getByRole("heading",{name:"当前会话"}).waitFor();
  } finally { pause.resolve(); }
  await page.waitForLoadState("networkidle");
  assert.equal(await page.getByText("UP",{exact:true}).count(),0);
  assert.deepEqual(requests,[]);
  await page.locator("[data-nav=network]").click();
  await page.getByText("UP",{exact:true}).waitFor();
  assert.deepEqual(requests,["GET"]);
  assert.deepEqual(writes,[]);
});

const httpOrigin = "http://gateway.invalid:8181";
const httpPolicy = { passwordAuthenticationEnabled:true, certificateAuthenticationEnabled:true,
  certificateAuthenticationPorts:[8444] };
const allowedHttp = { status:200, json:httpPolicy, headers:{"X-Kura-HTTP-Session":"allowed"} };

for (const status of [404, 403, 200]) test("HTTP shell waits for explicit REST permission, status "+status, async t => {
  const calls = [];
  const {page,writes} = await load(t, {origin:httpOrigin, signIn:httpPolicy,
    policy:() => ({status, json:httpPolicy}), observe:path => calls.push(path)});
  await page.getByRole("heading",{name:"当前端口未开放登录"}).waitFor();
  assert.match(await page.getByRole("status").innerText(),/8181.*allowed\.ports/);
  assert.equal(await page.locator("form,input,.certificate-login,[data-nav]").count(),0);
  await page.getByRole("button",{name:"语言 / Language"}).click();
  await page.getByRole("heading",{name:"Sign-in is unavailable on this port"}).waitFor();
  assert.deepEqual(calls,["session/v1/authenticationInfo"]);
  assert.deepEqual(writes,[]);
});

test("HTTP password sign-in uses the current origin and keeps certificate links on TLS", async t => {
  const {page,writes,button,fill} = await load(t, {origin:httpOrigin, signIn:httpPolicy, policy:()=>allowedHttp});
  await page.getByText(/明文传输/).waitFor();
  assert.equal(await page.locator(".certificate-login a").getAttribute("href"),
    "https://gateway.invalid:8444/console/#/network");
  await fill("username","local");
  await fill("password","fixture");
  await button("登录").click();
  await page.getByText("UP",{exact:true}).waitFor();
  await button("退出").click();
  await page.locator("#login-user").waitFor();
  assert.deepEqual(writes.map(w => w.path),["session/v1/login/password","session/v1/logout"]);
});

test("HTTP permission withdrawn after form render prevents submitting credentials", async t => {
  let allowed = true;
  const {page,writes,button,fill} = await load(t, {origin:httpOrigin, signIn:httpPolicy,
    policy:()=>allowed ? allowedHttp : {status:404, json:{}}});
  await fill("username","local");
  await fill("password","fixture");
  allowed = false;
  await button("登录").click();
  await page.getByRole("heading",{name:"当前端口未开放登录"}).waitFor();
  assert.equal(await page.locator("input").count(),0);
  assert.deepEqual(writes,[]);
});

test("password rotation blocks deep links until the session and token are renewed", async t => {
  const {page,button,writes,fill} = await load(t, {locked:true, signIn:{
    passwordAuthenticationEnabled:true, certificateAuthenticationEnabled:true, certificateAuthenticationPorts:[4443]
  }});
  assert.equal(await page.locator(".certificate-login a").getAttribute("href"), "https://gateway.invalid:4443/console/#/network");
  await fill("username","local");
  await fill("password","fixture");
  await button("登录").click();
  await fill("current","fixture");
  assert.equal(await page.locator("[data-nav]").count(),0);
  await fill("password","replacement");
  await fill("confirm","other");
  await button("更改密码").click();
  await page.getByText("两次输入的新密码不一致。").waitFor();
  assert.equal(writes.length,1);
  await fill("confirm","replacement");
  await button("更改密码").click();
  await page.getByText("UP",{exact:true}).waitFor();
  await button("退出").click();
  await page.locator("#login-user").waitFor();
  assert.deepEqual(writes.map(w=>w.method+" "+w.path),[
    "POST session/v1/login/password","POST session/v1/changePassword","POST session/v1/logout"
  ]);
});

test("certificate-only login stays on the current secure port and submits no password", async t => {
  const {page,button,writes}=await load(t,{signIn:{
    passwordAuthenticationEnabled:false, certificateAuthenticationEnabled:true, certificateAuthenticationPorts:[443]
  }});
  await button("使用客户端证书登录").click();
  await page.getByText("UP",{exact:true}).waitFor();
  assert.equal(await page.locator("#login-password").count(),0);
  assert.deepEqual(writes,[{path:"session/v1/login/certificate",method:"POST",body:null}]);
});

const previewId = "op-067f0611-ad0b-4892-80d8-6c717c1ca0a5";
const reviewed = {
  operationId: previewId, fingerprint: "d".repeat(64), latest: "17", creates: 0, updates: 1, deletes: 0,
  fields: 1, unchanged: 0, excluded: [],
  changes: [{ pid:"A", fields:1, removed:0, keys:["station"], action:"update" }],
};

for (const gateway of [origin, httpOrigin]) test("services preview an automatic PID and localized factory on "+gateway, async t => {
  const reads = [], changes = [];
  const factory = "lab.logger";
  const { page, button, fill, writes } = await load(t, {
    view: "services", features: ["components", "configuration", "deployment"],
    origin: gateway, policy: () => allowedHttp,
    async handle({ req, path, url, json }) {
      const locale = url.searchParams.get("locale"), zh = locale === "zh";
      if (path === "local/v1/components/services") await json({ locale, items: [
        { pid: "clock", name: zh ? "时间服务" : "Clock", removable: false },
        { pid: "test.abc", name: "Log", factory, removable: true },
      ] });
      else if (path === "local/v1/configuration") {
        const pid = url.searchParams.get("pid");
        reads.push([pid, locale, url.searchParams.get("revision")]);
        await json({ pid, locale, revision:"a".repeat(64), writable:false, updateEnabled:false,
          fieldPage:0, fieldCount:1, fieldPageSize:128, properties:[
            {id:"host", name:zh ? "时钟主机" : "Time host", description:"help|TextArea", type:"STRING",
              value:"time.invalid", present:true, redacted:false, editable:false},
          ] });
      } else if (path === "local/v1/components/catalog") {
        assert.equal(url.searchParams.get("scope"), "services");
        await json({ factories:[{ factory, kind:"component" }], instances:{"test.abc":factory}, drivers:[],
          labels:{ [factory]:{name:"测试日志", description:"来自测试服务的说明"} } });
      } else if (path === "local/v1/components/change") {
        const body = req.postDataJSON();
        assert.equal(req.headers()["x-operation-id"],undefined);
        changes.push(body);
        await json({ ...reviewed, creates:1, updates:0, pid:body.pid,
          changes:[{ ...reviewed.changes[0], pid:body.pid, action:"create" }] });
      } else return false;
      return true;
    }
  });
  await page.locator('[data-service="clock"]').click();
  await page.getByText("时钟主机",{exact:true}).waitFor();
  assert.equal(await page.getByText(/TextArea/).count(), 0);
  assert.equal(await page.getByRole("combobox",{name:"配置 PID"}).count(), 0);
  assert.equal(await button("删除实例").count(), 0);
  assert.equal(await page.getByRole("link",{name:"安装部署包"}).getAttribute("href"), "#/deployment");
  const filter = page.locator(".service-list input");
  await filter.fill("ABC");
  assert.equal(await page.locator("[data-service]").count(), 1);
  assert.equal(await page.locator(".service-detail h2").textContent(), "时间服务");
  await filter.clear();
  await button("语言 / Language").click();
  await page.getByText("Time host",{exact:true}).waitFor();
  await page.getByRole("heading",{name:"Clock",exact:true}).waitFor();
  assert.deepEqual(reads.at(-1),["clock","en","a".repeat(64)]);
  await button("语言 / Language").click();
  await page.getByText("时钟主机",{exact:true}).waitFor();
  await button("新建组件").click();
  const select = page.locator('select[name="factory"]');
  await select.waitFor();
  assert.equal(await select.inputValue(),"");
  assert.ok(await button("预览变更").isDisabled());
  await select.selectOption({label:"测试日志"});
  await page.getByText("来自测试服务的说明").waitFor();
  await fill("name","线体 A");
  await fill("description","配置更改");
  await button("预览变更").click();
  await page.locator(".change-list").waitFor();
  assert.equal(changes.length,1);
  if (gateway === httpOrigin) assert.equal(await page.evaluate(() => typeof crypto.randomUUID), "undefined");
  assert.match(changes[0].pid,/^service-[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
  assert.deepEqual(changes[0],{action:"create",factory,pid:changes[0].pid,name:"线体 A",description:"配置更改"});
  assert.deepEqual(writes,[]);
});

test("a non-administrator never gets the service directory or a creation dialog", async t => {
  const {page, button} = await load(t,{ view:"network", admin:false, features:["network","components","configuration"] });
  assert.equal(await page.locator('[data-nav="services"]').count(),0);
  assert.equal(await button("新建组件").count(),0);
});

test("services expose the exact PID for scripts, including long names and automatic IDs", async t => {
  const fixed = "org.eclipse.kura.LineA-" + "Q".repeat(80);
  const generated = "service-33b9d8b2-97cc-47a6-8351-5052751fb368";
  const { page, button } = await load(t, { view:"services", features:["configuration","components"],
    async handle({path, url, json}) {
      const locale = url.searchParams.get("locale");
      if (path === "local/v1/components/services") await json({ locale, items: [
        {pid:fixed, name:"Line A", factory:"sample.logger", removable:true},
        {pid:generated, name:"Line B", factory:"sample.logger", removable:true},
      ] });
      else if (path === "local/v1/configuration") await json({pid:url.searchParams.get("pid"), locale,
        writable:false, updateEnabled:false, fieldPage:0, fieldCount:0, fieldPageSize:128, properties:[]});
      else return false;
      return true;
    }
  });
  await page.setViewportSize({width:390,height:844});
  await page.evaluate(() => Object.defineProperty(navigator, "clipboard", { configurable:true,
    value:{writeText:async text => { window.copiedValue = text; }} }));
  const item = page.locator(`[data-service="${fixed}"]`);
  await item.click();
  assert.equal(await item.locator("small").innerText(),fixed);
  assert.ok(await item.locator("small").evaluate(el => el.scrollWidth <= el.clientWidth));
  assert.ok(await page.locator(".service-items").evaluate(el => el.scrollWidth <= el.clientWidth));
  const identity = page.locator(".service-pid code");
  assert.equal(await identity.innerText(),fixed);
  assert.ok(await identity.evaluate(el => el.scrollWidth <= el.clientWidth && document.documentElement.scrollWidth <= window.innerWidth));
  await button("复制 PID").click();
  await page.getByText("已复制",{exact:true}).waitFor();
  assert.equal(await page.evaluate(() => window.copiedValue),fixed);
  await page.locator(`[data-service="${generated}"]`).click();
  assert.equal(await identity.innerText(),generated);
  assert.equal(await page.getByText("已复制",{exact:true}).count(),0);
  await button("语言 / Language").click();
  await button("Copy PID").click();
  await page.getByText("Copied",{exact:true}).waitFor();
  assert.equal(await page.evaluate(() => window.copiedValue),generated);
  await page.evaluate(() => { navigator.clipboard.writeText = async () => { throw Error("denied"); }; });
  await button("Copy PID").click();
  await page.getByText("Select the PID and copy it manually",{exact:true}).waitFor();
  assert.equal(await identity.innerText(),generated);
});

test("lost lifecycle submission is reconciled by the same ID, never re-created", async t => {
  const attempts = [];
  const {page,button,fill} = await load(t,{ view:"configuration", features:["configuration","components"],
    async handle({req,path,url,json,route}) {
      if (path === "configuration/v2/configurableComponents") await json({pids:["A"]});
      else if (path === "local/v1/components/catalog") await json({ factories:[{factory:"test.unit",kind:"component"}],
        instances:{}, drivers:[] });
      else if (path === "local/v1/components/change") {
        attempts.push({body:req.postDataJSON(),headers:req.headers()});
        if (req.headers()["x-preview"]) await route.abort();
        else await json({ ...reviewed, creates:1, updates:0, changes:[{...reviewed.changes[0],pid:"sensor",action:"create"}] });
      } else if (path === "local/v1/components/receipt" && url.searchParams.get("id") === previewId)
        await json({operationId:previewId,state:"CORE_COMMITTED"});
      else return false;
      return true;
    }});
  await button("实例管理").click();
  await fill("pid","sensor");
  await button("预览变更").click();
  await button("确认应用").click();
  await button("查询原操作").click();
  await page.locator('[data-receipt=CORE_COMMITTED]').waitFor();
  assert.equal(attempts.length,2);
  assert.deepEqual(attempts[0].body, {action:"create",factory:"test.unit",pid:"sensor"});
  assert.deepEqual(attempts[0].body,attempts[1].body);
  assert.equal(attempts[0].headers["x-operation-id"],undefined);
  assert.equal(attempts[1].headers["x-operation-id"],previewId);
  assert.equal(attempts[1].headers["x-preview"],reviewed.fingerprint);
  assert.equal(await button("确认应用").count(),0);
});

for (const reject of [true,false]) test("a revised file selection "+(reject ?
    "cannot submit the old preview after an error" : "is bound to the final submission"), async t => {
  const calls = [];
  const {page,button} = await load(t,{ view:"snapshots", features:["snapshots","components","exchange"],
    async handle({req,path,json}) {
      if (path === "configuration/v2/snapshots") await json({ids:[17]});
      else if (path === "local/v1/exchange/import") {
        const h=req.headers();
        calls.push([h["x-selection"],h["x-preview"],req.postDataBuffer()?.toString()]);
        if (h["x-preview"]) await json({operationId:previewId,state:"CORE_COMMITTED"});
        else if (h["x-selection"] && reject) await json({error:"CONFLICT"},409);
        else await json({...reviewed,pids:["A","B"], fingerprint:h["x-selection"] ? "e".repeat(64):reviewed.fingerprint});
      } else return false;
      return true;
    }});
  await button("导入快照文件").click();
  await page.locator('input[name="archive"]').setInputFiles({
    name:"archive.xml",mimeType:"application/xml",buffer:Buffer.from("<archive/>")});
  await button("预览导入").click();
  await page.getByRole("button",{name:/选择要导入的组件/}).click();
  await page.getByRole("checkbox",{name:"B"}).uncheck();
  await button("重新预览").click();
  if (reject) {
    await page.getByText(/配置已变化/).waitFor();
    assert(await button("确认应用").isDisabled());
    assert.equal(calls.length,2);
  } else {
    await page.getByRole("button",{name:/选择要导入的组件.*1 \/ 2/}).waitFor();
    await button("确认应用").click();
    await page.locator('[data-receipt=CORE_COMMITTED]').waitFor();
    assert.equal(await page.getByRole("button",{name:/选择要导入的组件/}).count(),0);
    assert.deepEqual(calls[2], ["10","e".repeat(64),"<archive/>"]);
  }
  assert.deepEqual(calls.slice(0,2),[[undefined,undefined,"<archive/>"],["10",undefined,"<archive/>"]]);
  assert(!(await page.evaluate(()=>JSON.stringify([localStorage,sessionStorage]))).includes("<archive/>"));
});

test("without administrator rights or exchange services the legacy importer is absent", async t => {
  for (const admin of [false,true]) {
    const {page,button}=await load(t,{admin,view:"snapshots",
      features:admin ? ["snapshots","components"] : ["snapshots","components","exchange"],
      async handle({path,json}) {
        if (path !== "configuration/v2/snapshots") return false;
        await json({ids:[17]});
        return true;
      }});
    await page.getByRole("heading",{name:"配置快照",exact:true}).first().waitFor();
    assert.equal(await button("导入快照文件").count(),0);
  }
});

test("an empty gateway can inspect the file, submit drivers and then review a fresh full plan", async t => {
  const calls = [];
  const {page,button} = await load(t,{ view:"snapshots", features:["snapshots","components","exchange"],
    async handle({req,path,url,json}) {
      if (path === "configuration/v2/snapshots") await json({ids:[17]});
      else if (path === "local/v1/exchange/import") {
        const h = req.headers(), selection=h["x-selection"], confirm=h["x-operation-id"];
        const inspect=url.searchParams.get("inspect");
        calls.push([inspect,selection,confirm,req.postDataBuffer()?.toString()]);
        if (inspect) await json({pids:["A","B"],drivers:["A"]});
        else if (confirm) await json({operationId:previewId,state:"CORE_COMMITTED"});
        else await json({...reviewed,pids:["A","B"],operationId:selection ? previewId : previewId.replace("-067","-167")});
      } else return false;
      return true;
    }});
  await button("导入快照文件").click();
  await page.locator('input[name="archive"]').setInputFiles({
    name:"archive.xml",mimeType:"application/xml",buffer:Buffer.from("<archive/>")});
  await button("选择部分组件").click();
  await page.getByRole("button",{name:/仅选驱动/}).click();
  await button("预览选中项").click();
  await page.getByRole("button",{name:/选择要导入的组件.*1 \/ 2/}).waitFor();
  await button("确认应用").click();
  await page.locator('[data-receipt=CORE_COMMITTED]').waitFor();
  assert.equal(await page.getByRole("button",{name:/选择要导入的组件/}).count(),0);
  await button("继续预览完整文件").click();
  await page.getByRole("button",{name:/选择要导入的组件.*2 \/ 2/}).waitFor();
  await button("返回修改").click();
  await button("取消").click();
  assert.deepEqual(calls,[
    ["true",undefined,undefined,"<archive/>"], [null,"10",undefined,"<archive/>"],
    [null,"10",previewId,"<archive/>"], [null,undefined,undefined,"<archive/>"],
  ]);
});

test("SSL changes preserve revision, use registered selectors and require an explicit review", async t => {
  const requests = [];
  const type = "org.eclipse.kura.ssl.SslManagerService";
  const store = "(kura.service.pid=SSLKeystore)";
  const values = { "KeystoreService.target":store, "TruststoreKeystoreService.target":"(kura.service.pid=changeme)",
    "ssl.default.protocol":"TLSv1.2", "ssl.default.cipherSuites":"", "ssl.hostname.verification":true,
    "ssl.revocation.check.enabled":false, "ssl.revocation.soft.fail":false, "ssl.revocation.mode":"PREFER_OCSP" };
  const order = [];
  const {page,button} = await load(t,{view:"ssl",features:["ssl","logs"],async handle({path,req,url,json}){
    if (path === "local/v1/ssl/catalog") await json({ defaults:values, choices:{ factories:[type],instances:["A"],
      stores:{ [store]:"SSLKeystore" }, protocols:["TLSv1.2","TLSv1.3"], ciphers:["TLS_13"],
      enabled:{"TLSv1.2":["TLS_12"],"TLSv1.3":["TLS_13"]} } });
    else if (path === "local/v1/ssl/configuration") await json({pid:"A",factory:type,revision:"base",values});
    else if (path === "local/v1/logs/position") {
      order.push("mark");
      await json({pid:"runtime",mode:"file",after:"boundary"});
    } else if (path === "local/v1/logs/lines") {
      order.push(url.searchParams.get("after"));
      await json({rows:[{id:"17",text:"after submit",stack:"",details:""}],before:"earlier",after:"next",catchingUp:false});
    } else if (path === "local/v1/ssl/change") {
      if (req.headers()["x-preview"]) order.push("apply");
      requests.push({body:req.postDataJSON(),headers:req.headers()});
      if (!req.headers()["x-preview"]) await json({...reviewed,pid:"A"});
      else await json({operationId:previewId,state:"CORE_COMMITTED"});
    } else return false;
    return true;
  }});
  await page.locator(".ssl-ciphers summary").click();
  await page.locator(".ssl-options input").check();
  assert.ok(await button("预览变更").isDisabled());
  await page.locator(".ssl-form select").nth(2).selectOption("TLSv1.3");
  await button("预览变更").click();
  await button("确认应用").waitFor();
  assert.equal(requests.length,1);
  await button("返回修改").click();
  await button("预览变更").click();
  assert.deepEqual(order,[]);
  await page.getByRole("checkbox",{name:"应用后跟随日志"}).check();
  await button("确认应用").click();
  await page.locator('[data-receipt=CORE_COMMITTED]').waitFor();
  await page.getByText("after submit").waitFor();
  assert.deepEqual(order.slice(0,3),["mark","apply","boundary"]);
  assert.equal(await button("加载更早记录").count(),0);
  assert.equal(await button("回到最新").count(),0);
  await button("关闭日志").click();
  assert.equal(await page.locator(".log-watch").count(),0);
  assert.equal(requests.length,3);
  assert.deepEqual(requests[1].body, {action:"update",pid:"A",factory:type,revision:"base",
    values:{...values,"ssl.default.protocol":"TLSv1.3","ssl.default.cipherSuites":"TLS_13"}});
  assert.deepEqual(requests[1].body,requests[2].body);
  assert.equal(requests[2].headers["x-operation-id"],previewId);
  assert.equal(requests[2].headers["x-preview"],reviewed.fingerprint);
});

test("a device reader browses older file pages but cannot see administrative tools", async t => {
  const cursors = [];
  const row = id => ({id,text:"entry "+id,priority:"",stack:"",details:""});
  const {page,button} = await load(t,{admin:false,view:"logs",features:["logs","ssl","scripts"],
    async handle({path,url,json}){
      if (path === "local/v1/logs/sources") await json({sources:[{pid:"file",fileBytes:125000}],eventCapacity:1000});
      else if (path === "local/v1/logs/lines") {
        const before = url.searchParams.get("before");
        cursors.push(before);
        if (!before) await json({rows:[row("3")],before:"previous",after:"latest"});
        else if (before === "previous") await json({rows:[row("2")],before:"rotated",after:"previous"});
        else await json({error:"LOG_CHANGED"},409);
      } else return false;
      return true;
    }});
  await button("暂停跟随").click();
  assert.equal(await page.locator("[data-nav=ssl], [data-nav=scripts]").count(),0);
  await button("加载更早记录").click();
  await page.getByText("entry 2").waitFor();
  await button("加载更早记录").click();
  await page.getByRole("alert").filter({hasText:"轮转"}).waitFor();
  assert.deepEqual(cursors,[null,"previous","rotated"]);
  assert.deepEqual(await page.locator(".log-row").allInnerTexts(),["entry 3","entry 2"]);
  await button("回到最新").click();
  await page.locator(".log-row").nth(1).waitFor({state:"detached"});
  await page.locator(".log-row").first().waitFor();
  assert.equal(await page.locator(".log-row").count(),1);
});

test("a validation reports an exact location, is invalidated on edit and never submits configuration", async t => {
  const calls = [];
  const {page,button,writes} = await load(t,{view:"scripts",features:["scripts"],async handle({req,path,url,json}){
    if (path === "local/v1/scripts/languages") await json({ languages:["js","javascript","groovy"], maxBytes:32 });
    else if (path === "local/v1/scripts/validate") {
      const language = url.searchParams.get("language");
      calls.push([language,req.postDataBuffer().toString(),req.headers()["content-type"]]);
      await json({language,status:"invalid",total:1,errors:[{line:2,column:2,severity:"error",message:"syntax"}]});
    } else return false;
    return true;
  }});
  const source = page.locator(".script-editor textarea");
  await source.fill("x=1\n )");
  await button("校验脚本").click();
  await button("第 2 行 · 第 2 列").click();
  assert.equal(await source.evaluate(el=>el.selectionStart),5);
  await source.fill("界".repeat(11));
  assert.ok(await button("校验脚本").isDisabled());
  assert.equal(await page.locator(".script-result").count(),0);
  assert.deepEqual(calls,[["js","x=1\n )","application/octet-stream"]]);
  assert.deepEqual(writes,[]);
});

test("validation on a read-only copy never enables a write or includes protected fields", async t => {
  const {page,button,writes} = await load(t,{view:"configuration",features:["configuration","scripts"],
    async handle({path,json}){
      if (path === "configuration/v2/configurableComponents") await json({pids:["A"]});
      else if (path === "local/v1/configuration") await json({pid:"A",locale:"zh",fieldPage:0,fieldCount:3,fieldPageSize:128,writable:false,updateEnabled:false,
        properties:[
          {id:"initCode",type:"STRING",value:"def x=1",description:"Init|Editor:$engine",redacted:false,present:true},
          {id:"engine",type:"STRING",value:"groovy",redacted:false,present:true},
          {id:"private",type:"PASSWORD",description:"Do not read|Editor:js",redacted:true,present:true,redaction:"SECRET"},
        ]});
      else if (path === "local/v1/scripts/languages") await json({languages:["js","groovy"],maxBytes:256});
      else return false;
      return true;
    }});
  const picker = page.getByRole("combobox",{name:"配置 PID"});
  await picker.click();
  await picker.fill("A");
  await page.getByRole("listbox").getByRole("option").first().click();
  await button("读取配置详情").click();
  await button("校验副本 · initCode").click();
  await page.getByText("Groovy",{exact:true}).first().waitFor();
  assert.equal(await page.locator(".script-editor textarea").inputValue(),"def x=1");
  assert.equal(await page.getByRole("button",{name:/校验副本/,includeHidden:true}).count(),1);
  await page.keyboard.press("Escape");
  assert.ok(await button("修改配置").isDisabled());
  assert.deepEqual(writes,[]);
});

test("component script editing and log capture do not bypass confirmation or retry a write", async t => {
  const actions = [];
  let saved;
  const {page,button} = await load(t,{view:"configuration",features:["configuration","scripts","logs"],
    async handle({path,req,json}) {
      if (path === "configuration/v2/configurableComponents") await json({pids:["Test"]});
      else if (path === "local/v1/configuration") await json({
        pid:"Test",locale:"zh",fieldPage:0,fieldCount:2,fieldPageSize:128,writable:true,updateEnabled:true,
        revision:(saved ? "b" : "a").repeat(64),properties:[
          {id:"script",type:"STRING",value:saved || "",editable:true,present:true,redacted:false},
          {id:"language",type:"STRING",value:"js",editable:false,present:true,redacted:false},
        ]});
      else if (path === "local/v1/scripts/languages") await json({languages:["js"],maxBytes:512});
      else if (path === "local/v1/scripts/validate") {
        actions.push("validate");
        await json({language:"js",status:"valid",errors:[],total:0});
      } else if (path === "local/v1/logs/position") {
        actions.push("mark");
        await json({error:"LOG_UNAVAILABLE"},503);
      } else if (path === "local/v1/configuration/update") {
        const body = req.postDataJSON();
        actions.push(body.properties);
        saved = body.properties.script;
        await json({pid:"Test",previousRevision:body.expectedRevision,submitted:true});
      } else return false;
      return true;
    }});
  const picker = page.getByRole("combobox",{name:"配置 PID"});
  await picker.click();
  await picker.fill("Test");
  await page.getByRole("listbox").getByRole("option").first().click();
  await button("读取配置详情").click();
  await button("修改配置").click();
  await page.getByRole("checkbox",{name:/script.*设置新值/}).check();
  await page.locator(".script-editor textarea").fill("const samples = 1000;");
  await button("校验脚本").click();
  await page.locator(".script-result.valid").waitFor();
  await page.getByRole("checkbox",{name:"应用后跟随日志"}).check();
  assert.deepEqual(actions,["validate"]);
  assert.equal(await button("确认并提交").isDisabled(),true);
  await page.getByRole("checkbox",{name:/我确认修改/}).check();
  await button("确认并提交").click();
  await page.getByText("配置已提交，新值已读回并核对。").first().waitFor();
  await page.getByText(/无法跟随日志/).waitFor();
  const background = await page.locator(".ant-alert-success").first().evaluate(el => getComputedStyle(el).backgroundColor);
  assert.notEqual(background,"rgb(255, 240, 237)");
  assert.deepEqual(actions,["validate","mark",{script:"const samples = 1000;"}]);
});

test("device memory, JVM heap and unset Wi-Fi limit remain distinct", async t => {
  let first=true;
  const {page,button}=await load(t, {view:"diagnostics",features:["diagnostics"],
    handle:async ({path,json})=>{
      if (path!=="local/v1/diagnostics/status") return false;
      await json({uptimeMs:3400,heapUsed:16*1048576,heapCommitted:634*1048576,interfaces:[],
        topChannel:first ? 2147483647 : 13,systemMemory:first ? {totalKiB:2689616,availableKiB:0}:null});
      first=false;
      return true;
    }});
  const exact=text=>page.getByText(text,{exact:true}).first();
  for (const value of ["3 s","2.57 GiB","0.0 MiB","634.0 MiB","未设置"]) await exact(value).waitFor();
  assert(!(await page.locator("main").innerText()).includes("2147483647"));
  await button("刷新").click();
  await exact("13").waitFor();
  assert.equal(await page.locator("dt").filter({hasText:"系统总内存"}).locator("+ dd").innerText(),"—");
  assert(await exact("634.0 MiB").isVisible());
});

test("device tools read immutable workload IDs, preserve ownership and block repeat clicks on a lost reply", async t => {
  const actions = [];
  const {page,button}=await load(t, {view:"diagnostics",features:["diagnostics"],
    handle:async ({path,req,route,json})=>{
      if (path==="local/v1/diagnostics/status") await json({uptimeMs:4000,interfaces:[]});
      else if (path==="local/v1/diagnostics/containers") await json({
        available:true,containers:[
          {containerId:"guard",containerName:"Kura",frameworkManaged:true,containerState:"ACTIVE"},
          {containerId:"moving",containerName:"moving",frameworkManaged:false,containerState:"STOPPING"},
          {containerId:"id-5",containerName:"sample",frameworkManaged:false,containerState:"ACTIVE"}
        ]
      });
      else if (path==="local/v1/diagnostics/workloads") { actions.push(req.postDataJSON());await route.abort(); }
      else return false;
      return true;
    }});
  await button("容器").click();
  const control=name=>page.locator("tbody tr").filter({hasText:name}).getByRole("button");
  await control("Kura").waitFor();
  assert(await control("Kura").isDisabled());
  assert(await control("moving").isDisabled());
  assert.equal(await control("sample").innerText(),"停止");
  await control("sample").click();
  await page.getByRole("alert").waitFor();
  assert(await control("sample").isDisabled());
  assert.deepEqual(actions,[{id:"id-5",name:"sample",action:"stop",state:"ACTIVE"}]);
});

test("a sensor operator can decline a reset and cannot reload fingerprints", async t=>{
  const {page,button,writes}=await load(t,{view:"protection",admin:false,features:["protection"],
    handle:async({path,json})=>{
      if(path!=="local/v1/protection/status")return false;
      await json({available:true,admin:false,sensors:[{name:"cabinet",tampered:true,properties:{}}]});
      return true;
    }});
  page.removeAllListeners("dialog");
  page.on("dialog",d=>d.dismiss());
  await button("复位篡改告警").click();
  assert.equal(await button("重载安全策略指纹").count(),0);
  assert.equal(await button("重载命令行指纹").count(),0);
  assert.deepEqual(writes,[]);
});

const csrStore="yofc.kura.remote-csr.reference.v1:"+origin+"/admin/denali/";
const contextId="00000000-0000-4000-8000-000000000001";
const firstId="00000000-0000-4000-8000-000000000002";
const sampleCsr={gatewayId:"unit-1",requestId:firstId,publicKeySha256:"a".repeat(64),
  csrPem:"-----BEGIN CERTIFICATE REQUEST-----\nVEVTVA==\n-----END CERTIFICATE REQUEST-----\n"};
function csrFixture(context) {
  const data={context:contextId,requests:[],renewals:[]};
  const attempts=[];
  const options={context,view:"remote",features:["remote"],handle:async({path,req,json,route})=>{
    if (path==="local/v1/remote/status") await json({installed:true,bridge:false});
    else if (path==="local/v1/remote/requests") await json(data);
    else if (path==="local/v1/remote/action") {
      const body=req.postDataJSON();
      attempts.push(body);
      data.requests.push({...sampleCsr,gatewayId:body.gateway,requestId:body.request});
      await route.abort();
    } else return false;
    return true;
  }};
  return {options,attempts,data};
}

test("only one tab may prepare a CSR, and a lost reply is reconciled after reload using the GWT reference",async t=>{
  const ctx=await browser.newContext({locale:"zh-CN"});
  const {options,attempts}=csrFixture(ctx);
  const a=await load(t,options), b=await load(t,options);
  const store=()=>a.page.evaluate(key=>localStorage.getItem(key),csrStore);
  for(const {fill} of [a,b])await fill("gateway","unit-1");
  await Promise.all([a,b].map(({page})=>page.locator('[name=gateway]').evaluate(el=>el.form.requestSubmit())));
  await a.page.getByText(/原申请编号/).waitFor();
  await b.page.getByText(/原申请编号/).waitFor();
  await a.page.waitForFunction(()=>document.querySelector('[name=gateway]').readOnly);
  assert.equal(attempts.length,1);
  const first=attempts[0];
  assert.equal(first.action,"prepare");
  assert.equal(first.context,contextId);
  assert.equal(await store(),["yofc-csr-reference-v1",contextId,first.request,"unit-1","UNKNOWN",""].join("\n"));
  for(const {button} of [a,b])assert(await button("生成 CSR").isDisabled());
  await a.page.reload();
  await a.page.getByText("已核对本机申请").waitFor();
  assert.equal(attempts.length,1);
  assert.equal(await store(),["yofc-csr-reference-v1",contextId,first.request,"unit-1","OBSERVED",""].join("\n"));
  assert(await a.button("生成 CSR").isDisabled());
  await a.button("开始新申请").click();
  await a.page.waitForFunction(()=>!document.querySelector('[name=gateway]')?.readOnly && document.querySelector('[name=gateway]'));
  assert.equal(await store(),null);
  assert.equal(attempts.length,1);
  await a.button("查看申请").waitFor();
  await b.page.close();await a.page.close();await ctx.close();
});

test("an original CSR cannot be dismissed on a different gateway, bad public data or a stale observation",async t=>{
  const {data,options,attempts}=csrFixture();
  const {page,button}=await load(t,options);
  const raw=["yofc-csr-reference-v1",contextId,firstId,"unit-1","OBSERVED",""].join("\n");
  await page.evaluate(([k,v])=>localStorage.setItem(k,v),[csrStore,raw]);
  for(const [context,row] of [[null,sampleCsr],[firstId,sampleCsr],[contextId,{...sampleCsr,gatewayId:"other"}],
    [contextId,{...sampleCsr,publicKeySha256:""}],[contextId,{...sampleCsr,csrPem:""}],[contextId,{...sampleCsr,stageState:"RECOVERY_REQUIRED"}]]){
    data.context=context;data.requests=[row];await page.reload();
    await page.getByText(/原申请编号/).waitFor();
    assert(await button("生成 CSR").isDisabled());
    assert.equal(await button("开始新申请").count(),0);
    assert.equal(await page.evaluate(k=>localStorage.getItem(k),csrStore),raw);
  }
  data.requests=[sampleCsr];await page.reload();
  await button("开始新申请").waitFor();
  data.context=firstId;
  await button("开始新申请").click();
  await page.getByRole("alert").filter({hasText:"未能核对原申请"}).waitFor();
  assert.equal(await page.evaluate(k=>localStorage.getItem(k),csrStore),raw);
  assert.equal(attempts.length,0);
});

test("a malformed CSR reference or missing Web Locks prevents dispatch without erasing local evidence",async t=>{
  const {options,attempts}=csrFixture();
  const {page,button}=await load(t,options);
  await page.evaluate(k=>localStorage.setItem(k,"malformed"),csrStore);
  await page.reload();
  await page.getByText(/无法安全读取/).waitFor();
  assert(await button("生成 CSR").isDisabled());
  assert.equal(await page.evaluate(k=>localStorage.getItem(k),csrStore),"malformed");
  await page.evaluate(k=>localStorage.removeItem(k),csrStore);
  await page.addInitScript(()=>Object.defineProperty(navigator,"locks",{value:undefined}));
  await page.reload();
  await page.getByText(/无法安全读取/).waitFor();
  assert(await button("生成 CSR").isDisabled());
  assert.equal(attempts.length,0);
});

test("earlier React references survive a failed storage write and migrate only after a matching read",async t=>{
  const {data,options,attempts}=csrFixture();
  const {page,button,fill}=await load(t,options);
  await page.evaluate(()=>Storage.prototype.setItem=()=>{throw new Error("storage unavailable")});
  await fill("gateway","unit-1");
  await button("生成 CSR").click();
  await page.getByRole("alert").filter({hasText:"无法保存"}).waitFor();
  assert.equal(attempts.length,0);
  const old="kura.local.remote.v1.local.csr";
  const value=JSON.stringify({context:contextId,request:firstId,gateway:"unit-1"});
  await page.reload();
  await page.evaluate(([k,v])=>localStorage.setItem(k,v),[old,value]);
  await page.reload();
  await page.getByText(/原申请编号/).waitFor();
  assert(await button("生成 CSR").isDisabled());
  assert.equal(await page.evaluate(k=>localStorage.getItem(k),old),value);
  data.requests=[sampleCsr];
  await button("刷新").click();
  await page.getByText("已核对本机申请").waitFor();
  assert.equal(await page.evaluate(k=>localStorage.getItem(k),old),null);
  assert.equal(await page.evaluate(k=>localStorage.getItem(k),csrStore),["yofc-csr-reference-v1",contextId,firstId,"unit-1","OBSERVED",""].join("\n"));
  assert.equal(attempts.length,0);
});

test("an offline bridge still supports public CSR recovery without changing enrollment on page load", async t=>{
  const row={requestId:"00000000-0000-4000-8000-000000000003",gatewayId:"test",publicKeySha256:"3".repeat(64),csrPem:"PUBLIC"};
  const {page,button,writes}=await load(t,{view:"remote",features:["remote"],
    handle:async({path,json,req})=>{
      if (req.method()!=="GET") return false;
      if(path==="local/v1/remote/status") await json({installed:true,bridge:false});
      else if(path==="local/v1/remote/requests") await json({context:null,requests:[row],renewals:[]});
      else return false;
      return true;
    }});
  await button("查看申请").click();
  await button("下载 CSR").waitFor();
  await button("关联本机旧申请").waitFor();
  assert.equal(await button("首次绑定").count(),0);
  assert.equal(await button("启用远程通道").count(),0);
  assert(!await page.locator("body").innerText().then(s=>s.includes("PRIVATE KEY")));
  assert.deepEqual(writes,[]);
});

test("the local bridge, center connection and permission to toggle the channel are independent", async t=>{
  let status={bound:true,enabled:true,canControl:false,connectionState:"DISCONNECTED",activeRequests:0,
    recoveryRequired:false,revision:"00000000-0000-4000-8000-000000000001"};
  const {page,button,writes}=await load(t,{view:"remote",features:["remote"],
    handle:async({path,json,req})=>{
      if(req.method()!=="GET") return false;
      if(path==="local/v1/remote/status") await json({installed:true,bridge:true,status,
        enrollment:{bound:true,canEnroll:false,recoveryRequired:false,legacyIdentity:true}});
      else if(path==="local/v1/remote/requests") await json({requests:[],renewals:[]});
      else return false;
      return true;
    }});
  const value=(key,label)=>page.locator('[data-link="'+key+'"]').getByText(label,{exact:true}).waitFor();
  await value("bridge","正常");
  await value("center","未连接");
  await value("control","只读");
  assert(await button("关闭远程通道").isDisabled());
  await page.getByText(/沿用原有身份/).waitFor();
  for (const [state,expected] of [["CONNECTING","连接中"],["CONNECTED","已连接"],["DISABLED","已关闭"],
      ["UNBOUND","未绑定"],["RECOVERY_REQUIRED","需要恢复"]]){
    status={...status,connectionState:state,canControl:true,enabled:state.startsWith("CONNECT"),
      bound:state!=="UNBOUND",recoveryRequired:state==="RECOVERY_REQUIRED"};
    await button("刷新").click();
    await value("center",expected);
    await value("bridge","正常");
  }
  assert(await button("启用远程通道").isDisabled());
  await page.setViewportSize({width:375,height:812});
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth),0);
  assert.deepEqual(writes,[]);
});

test("an incompatible marketplace descriptor or a changed URL never carries forward approval", async t=>{
  const calls=[];
  const {page,button,fill,writes}=await load(t,{view:"deployment",features:["deployment"],
    handle:async({path,req,json})=>{
      if(path==="deploy/v2")await json([]);
      else if (path==="deploy/v2/_packageDescriptor"){
        const nodeId=req.postDataJSON().url.split("=")[1];
        calls.push(nodeId);
        await json({nodeId,dpUrl:"https://packages.invalid/one.dp",isCompatible:nodeId==="4"});
      } else return false;
      return true;
    }});
  await page.locator(".package-source summary").click();
  const install=button("下载并安装");
  for(const source of ["http://packages.invalid/debug.dp","file:///tmp/local.dp","https://u:p@host.invalid/a.dp"]) {
    await fill("packageSource",source);
    assert(await install.isDisabled());
  }
  await button("Eclipse 市场").click();
  await fill("packageSource","https://marketplace.eclipse.org/node/3");
  await button("检查兼容性").click();
  await page.getByText(/版本不兼容/).waitFor();
  assert(await install.isDisabled());
  await fill("packageSource","4");
  await button("检查兼容性").click();
  await page.getByText("此版本兼容").waitFor();
  assert(await install.isEnabled());
  await fill("packageSource","5");
  assert(await install.isDisabled());
  assert.deepEqual(calls,["3","4"]);
  assert.deepEqual(writes,[]);
});

test("legacy adapters do not advertise absent Wi-Fi or lease operations", async t=>{
  const {page,button,writes}=await load(t,{features:["networkTools"],
    handle:async({path,json})=>{
      if(path==="local/v1/interfaces")await json(["radio"]);
      else if(path==="local/v1/interfaces/detail")await json({id:"radio",name:"wlan-test",mac:"00",type:"WIFI",state:"UP",
        administration:false,accessPoints:[],channels:[{frequency:2412,channel:1},{frequency:5180,channel:36}]});
      else return false;
      return true;
    }});
  await page.getByText("支持的信道和频率").click();
  await page.getByLabel("频段").selectOption("5");
  await page.getByText("5180").waitFor();
  assert.equal(await page.getByText("2412").count(),0);
  assert.equal(await button("请求续租").count(),0);
  assert.equal(await button("开始校验").count(),0);
  assert.deepEqual(writes,[]);
});

test("a changed network provider or changed configuration invalidates an edit", async t=>{
  const pid="org.eclipse.kura.net.admin.NetworkConfigurationService";
  const id="net.interface.wlan-test.config.ip4.address";
  let read=0;
  const {page,button,writes}=await load(t,{features:["networkManager"],
    handle:async({path,json})=>{
      if(!path.endsWith("/configurations/byPid"))return false;
      const value=++read===1?"192.0.2.7":"192.0.2.8";
      await json({configs:[{pid,definition:{ad:[{id,name:"Address",type:"STRING",cardinality:0}]},
        properties:{[id]:{type:"STRING",value}}}]});
      return true;
    }});
  await page.locator(".network-fields input").fill("192.0.2.9");
  await button("应用修改 · 1").click();
  await page.getByText(/网络配置或服务已变化/).waitFor();
  assert.equal(read,2);
  assert.deepEqual(writes,[]);
});

async function capture(page, name) {
  if (!process.env.KURA_LAYOUT_EVIDENCE) return;
  await page.evaluate(() => Promise.allSettled(document.getAnimations().filter(a=>a.effect?.getTiming().iterations===1).map(a=>a.finished)));
  await page.screenshot({
    path: process.env.KURA_LAYOUT_EVIDENCE + "/" + name + ".png", animations: "disabled",
  });
}

test("service choices stay below their labels and direct edit preserves the confirmation step", async t => {
  const { page, button } = await load(t, { view:"services", features:["components","configuration"],
    async handle({ path, json, url }) {
      if (path === "local/v1/components/services") await json({locale:"zh",items:[
        {pid:"mqtt.line-a",name:"MQTT 客户端连接",factory:"lab.mqtt",removable:true},
        {pid:"opc.line-b",name:"OPC UA 服务器",factory:"lab.opcua",removable:true},
      ]});
      else if (path === "local/v1/configuration") await json({
        pid:url.searchParams.get("pid"),locale:"zh",revision:"a".repeat(64),writable:true,updateEnabled:true,
        fieldPage:0,fieldCount:3,fieldPageSize:128,properties:[
          {id:"mode",name:"传输模式",type:"STRING",present:true,value:"A",redacted:false,editable:true,
            options:[{value:"A",label:"自动"},{value:"B",label:"按需发送"},{value:"C",label:"仅接收"}]},
          {id:"enabled",name:"自动连接",type:"BOOLEAN",present:true,value:true,redacted:false,editable:true},
          {id:"host",name:"服务器地址",type:"STRING",present:true,value:"broker.example.test",redacted:false,editable:true},
        ]});
      else if (path === "local/v1/components/catalog") await json({
        factories:["mqtt","opcua","log","time","tcp","archive","ext"].map(factory=>({factory,kind:"component"})),
        labels:{mqtt:{name:"MQTT 客户端连接"},opcua:{name:"OPC UA 服务器"},log:{name:"日志提供程序"},
          time:{name:"时间同步服务"},tcp:{name:"文本套接字客户端"},archive:{name:"归档"},ext:{name:"Ext".repeat(64)}},
        instances:{},drivers:[],
      });
      else return false;
      return true;
    },
  });
  await page.locator('[data-service="mqtt.line-a"]').click();
  await button("修改 传输模式").waitFor();
  const mode = page.getByRole("row").filter({hasText:"传输模式"});
  await mode.getByText("自动",{exact:true}).waitFor();
  assert.equal(await mode.locator(".configuration-value").innerText(),'"A"');
  await capture(page,"services");
  for (const width of [1366,768,390]) {
    await page.setViewportSize({width,height:844});
    await button("修改 传输模式").click();
    const dialog = page.getByRole("dialog");
    await dialog.getByRole("radio",{name:"按需发送"}).check();
    assert.ok(await button("确认并提交").isDisabled());
    assert.ok(await dialog.evaluate(el => {
      const label = el.querySelector(".gw-edit-field .ant-checkbox-wrapper");
      const list = el.querySelector(".field-choices");
      return label.getBoundingClientRect().bottom <= list.getBoundingClientRect().top &&
        el.scrollWidth <= el.clientWidth+1 && document.documentElement.scrollWidth <= innerWidth+1;
    }));
    await capture(page,"edit-"+width);
    await dialog.getByRole("button",{name:/取\s*消/}).click();
    await dialog.waitFor({state:"hidden"});
  }
  await button("新建组件").click();
  const picker = page.locator("select.factory-options");
  await picker.selectOption("mqtt");
  assert.ok(await picker.evaluate(el => el.size > 1 && el.closest("dialog").scrollWidth <= el.closest("dialog").clientWidth+1));
  assert.ok(await picker.evaluate(el => {
    const bounds = el.closest("dialog").getBoundingClientRect();
    const footer = el.closest("form").querySelector(".change-foot").getBoundingClientRect();
    return footer.bottom <= bounds.bottom && footer.top >= el.getBoundingClientRect().bottom;
  }));
  await capture(page,"factory-mobile");
});

test("OSGi event refresh retains filters and protects ambiguous and core targets", async t => {
  let reads=0;
  const { page, button } = await load(t, {view:"inventory",features:["events","inventory"],
    async handle({path,json,url}) {
      if (path === "inventory/v1/bundles") {
        reads++;
        const item = (id,name,state="ACTIVE") => ({id,name,state,version:"1.0.0",signed:true});
        await json({bundles:[item(1,"org.eclipse.osgi"),item(4,"sample.duplicate"),item(5,"sample.duplicate"),
          item(7,"sample.mqtt",reads===1?"RESOLVED":"ACTIVE")]});
      } else if (path === "local/v1/events") await json({generation:"abc",latest:2,gap:false,
        events:url.searchParams.has("after")?[{topic:"org/osgi/framework/BundleEvent/STARTED"}]:[]});
      else if (path === "inventory/v1/deploymentPackages") await json({deploymentPackages:[
        {name:"iot-services",version:"1.1",bundleInfos:[{name:"sample.mqtt",version:"1.0.0",state:"ACTIVE"}]},
      ]});
      else return false;
      return true;
    },
  });
  await button("启动").waitFor();
  assert.equal(await button("停止").count(),0);
  await page.locator(".gw-inventory input").fill("mqtt");
  await button("停止").waitFor({timeout:6000});
  assert.equal(await page.locator(".gw-inventory input").inputValue(),"mqtt");
  await button("部署包").click();
  await page.locator(".gw-inventory summary").click();
  await page.getByText(/sample.mqtt/).waitFor();
});

test("overview includes the network addresses reported by the gateway", async t => {
  const { page } = await load(t,{view:"home",features:["device","diagnostics"],
    async handle({path,json}) {
      if(path==="system/v1/properties/framework") await json({deviceName:"Test gateway",modelName:"Edge 1",
        platform:"aarch64",javaVmVersion:"21",osName:"Linux",kuraVersion:"6.0",osgiFirmwareName:"Equinox"});
      else if(path==="local/v1/diagnostics/status") await json({interfaces:[{name:"eth0",up:true,addresses:["192.0.2.5","2001:db8::5"]}]});
      else return false;
      return true;
    }});
  await page.getByText(/192.0.2.5.*2001:db8::5/).waitFor();
  await capture(page,"overview");
});

test("long PID choices expand in flow and only a list selection can reach the reader", async t => {
  const pids = Array.from({length:1250},(_,i)=>"com.example.sensors."+i);
  const reads = [];
  const { page, button } = await load(t,{view:"configuration",features:["configuration"],
    async handle({path,url,json}) {
      if (path==="configuration/v2/configurableComponents") await json({pids});
      else if(path==="local/v1/configuration") {
        const pid=url.searchParams.get("pid");
        reads.push(pid);
        await json({pid,locale:"zh",fieldPage:0,fieldCount:0,fieldPageSize:128,properties:[]});
      } else return false;
      return true;
    }});
  await page.setViewportSize({width:390,height:844});
  const combo = page.getByRole("combobox",{name:"配置 PID"});
  await combo.click();
  assert.equal(await page.getByRole("option").count(),40);
  await combo.fill("1249");
  assert.ok(await combo.evaluate(el=>{
    const container=el.closest(".component-picker");
    const bounds=container.querySelector("ul").getBoundingClientRect();
    return el.getBoundingClientRect().bottom <= bounds.top && bounds.bottom <= container.querySelector("button").getBoundingClientRect().top
      && document.documentElement.scrollWidth <= innerWidth+1;
  }));
  await combo.press("ArrowDown");
  await combo.press("Enter");
  await button("读取配置详情").click();
  await page.getByRole("table").first().waitFor();
  assert.deepEqual(reads,[pids[1249]]);
});

test("driver options remain in the field grid with long translated labels", async t => {
  const item = {pid:"lab.plc.1",name:"生产线模拟驱动",kind:"driver",factory:"lab.plc"};
  const {page} = await load(t,{view:"drivers",features:["wires"],
    async handle({path,json,url}) {
      if(path==="workspace/v1/directory") await json({items:url.searchParams.has("driver")?[]:[item],drivers:1,
        counts:{[item.pid]:0},assets:0,total:url.searchParams.has("driver")?0:1,page:0,size:30});
      else if(path==="workspace/v1/detail") await json({item,page:0,size:50,total:0,revision:"test",channels:{},fields:[
        {id:"enabled",type:"BOOLEAN",name:"启用采集",options:[],value:"true",writable:true},
        {id:"mode",type:"STRING",name:"采集方式",value:"A",options:["A","B","C","D"],
          optionLabels:{A:"定时采集",B:"按需读取",C:"监听变化",D:"按设备上报周期同步采集数据（保留源时间戳）"},writable:true},
        {id:"host",type:"STRING",name:"主机",options:[],value:"192.0.2.11",writable:true},
      ]});
      else return false;
      return true;
    }});
  await page.locator("[data-item]").first().click();
  await page.locator(".driver-choice summary").click();
  await page.getByRole("radio",{name:"按需读取"}).check();
  for(const width of [1440,1024,390]){
    await page.setViewportSize({width,height:900});
    assert.ok(await page.locator(".driver-choice").last().evaluate(el => {
      const label=el.querySelector("span"), choices=el.querySelector(".field-choices");
      return label.getBoundingClientRect().bottom<=choices.getBoundingClientRect().top &&
        el.scrollWidth <= el.clientWidth+1 && document.documentElement.scrollWidth<=innerWidth+1;
    }));
    if(width===1440) await capture(page,"drivers");
  }
});
