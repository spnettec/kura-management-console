// R342: the real GWT console in English and Chinese on the firewall open-ports panel (read-back, failure, read-back after a failure).
import { createHash, X509Certificate } from 'node:crypto';
import { createServer } from 'node:net';
import { spawn, execFileSync } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
const run = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const { chromium } = createRequire(resolve(run, '../../kura-management-console/frontend/react/package.json'))('@playwright/test');
const guest = readFileSync(run + '/evidence/id', 'utf8').trim();
const tag = process.argv[2]; const mode = tag.replace(/-retry[0-9]+$/, ''); const action = mode.replace(/-zh$/, ''); const zh = action !== mode;
const site = 'https://127.0.0.1:18443';  // host relay (control/relay.py) -> guest 443
const evidence = run + '/evidence/';
const password = readFileSync(run + '/private/gwt-password', 'utf8').trim();
const report = { tag, zh, steps: [], texts: {} };
let browser, page;
const btn = name => page.getByText(name, { exact: true }).first();
const visible = async () => page.locator('a:visible, button:visible, [role=tab]:visible, [role=menuitem]:visible, label:visible, th:visible, td:visible, input:visible, select:visible, .x-form-display-field:visible, .x-form-item:visible')
  .evaluateAll(els => els.filter(e => e.offsetParent !== null).map(e => `${e.tagName.toLowerCase()}[${(e.id || '').slice(0, 24)}]|${(e.getAttribute('placeholder') || '').slice(0, 20)}|${(e.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 60)}|${e.value === undefined ? '' : String(e.value).slice(0, 40)}`));
const dump = async name => { const t = await visible(); report.texts[name] = t; await page.screenshot({ path: evidence + `gwt-${tag}-${name}.png` }); return t; };
try {
  browser = await chromium.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', args: ['--no-proxy-server', '--ignore-certificate-errors'] });
  page = await browser.newPage({ locale: zh ? 'zh-CN' : 'en-US', viewport: { width: 1520, height: 1020 } });
  page.setDefaultTimeout(20000);
  if (zh) await page.context().addCookies([{ name: 'GWT_LOCALE', value: 'zh_CN', url: site }]);
  await page.goto(site + '/admin/auth');
  await page.locator('#login-user').fill('admin'); await page.locator('#login-password').fill(password);
  await page.getByRole('button', { name: zh ? '登录' : 'Login', exact: true }).click();
  await page.getByText(zh ? '设置' : 'Settings', { exact: true }).first().waitFor({ timeout: 40000 });
  report.steps.push('logged in');
  if (action.endsWith('discover')) { await dump('console'); }
  await page.getByText(zh ? '防火墙' : 'Firewall', { exact: true }).first().click();
  await page.waitForTimeout(3500);
  await dump('firewall');
  const rows = async () => page.locator('td').evaluateAll(els => { const out = []; for (let i = 0; i < els.length; i += 7) out.push(els.slice(i, i + 7).map(e => (e.textContent || '').trim()).join(' ')); return out; });
  const messages = async () => page.locator('.help-block, .text-danger, .has-error, .alert, .x-window, .x-message-box, .gwt-Label, .x-form-error-msg, .x-info').evaluateAll(els => els.filter(e => e.offsetParent !== null).map(e => (e.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 160)).filter(Boolean));
  const create = async (port, proto, network, iface) => {
    await btn(zh ? '新建' : 'New').click(); await page.waitForTimeout(2000);
    await page.locator('#port:visible').fill(port); await page.locator('#protocol:visible').selectOption(proto);
    await page.locator('#permittedNw:visible').fill(network); await page.locator('#permittedI:visible').fill(iface);
    await btn(zh ? '提交' : 'Submit').click(); await page.waitForTimeout(2500);
    report.steps.push('submit ' + port + ': ' + JSON.stringify(await messages()));
    await page.screenshot({ path: evidence + `gwt-${tag}-after-submit.png` });
  };
  if (action.endsWith('create')) {
    await create(process.env.R342_PORT || '5353', process.env.R342_PROTO || 'udp', '192.0.2.0/24', 'y289lan4');
    await btn(zh ? '应用' : 'Apply').click(); await page.waitForTimeout(9000);
    report.steps.push('apply: ' + JSON.stringify(await messages())); report.rowsAfterCreate = await rows();
    await dump('after-apply');
  }
  if (action.endsWith('read')) { report.rowsRead = await rows(); await dump('read'); }
  if (action.endsWith('invalid')) {
    await create('99999', 'tcp', '192.0.2.0/24', 'y289lan4');
    report.rowsAfterInvalid = await rows(); await dump('after-invalid');
    const cancel = page.getByText(zh ? '取消' : 'Cancel', { exact: true }).first(); if (await cancel.isVisible().catch(() => false)) await cancel.click();
  }
  if (action.endsWith('newform')) {
    await page.getByText(zh ? '新建' : 'New', { exact: true }).first().click(); await page.waitForTimeout(2500); await dump('new-form');
  }
  if (action.endsWith('discover')) {
    // enumerate the tabs
    const tabs = page.locator('[role=tab]:visible'); const n = await tabs.count();
    for (let i = 0; i < n; i++) { await tabs.nth(i).click().catch(() => {}); await page.waitForTimeout(2000); await dump('tab-' + i); }
  }
} catch (e) { report.error = String(e && e.message || e).slice(0, 600); try { await page.screenshot({ path: evidence + `gwt-${tag}-error.png` }); } catch {} }
finally {
  writeFileSync(evidence + `gwt-${tag}.json`, JSON.stringify(report, null, 1));
  console.log(JSON.stringify({ tag, steps: report.steps, error: report.error, panels: Object.keys(report.texts) }));
  await browser?.close();
}
