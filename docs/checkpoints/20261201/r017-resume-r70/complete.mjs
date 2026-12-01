import assert from 'node:assert/strict';
import { readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { chromium, expect } from '../../../kura-management-console/frontend/react/node_modules/@playwright/test/index.mjs';

const root = resolve('.management-restart-20261201/r017-resume-r70');
const site = 'https://localhost:19370';
const consolePage = '/yofc-console-setup';
const proof = (name, value) => writeFile(`${root}/evidence/${name}`, JSON.stringify(value, null, 2) + '\n', {flag: 'wx'});
const password = async role => (await readFile(`${root}/private/${role}-password`, 'utf8')).trim();
const spki = (await readFile(`${root}/evidence/cockpit-spki.txt`, 'utf8')).trim();
assert.match(spki, /^[A-Za-z0-9+/]{43}=$/);

const browser = await chromium.launch({executablePath:"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",args: [`--ignore-certificate-errors-spki-list=${spki}`]});
const context = await browser.newContext({locale:'en-US', viewport:{width:1420,height:1100}});
const page = await context.newPage();
page.setDefaultTimeout(15000);
async function login(role) {
  await page.goto(site + consolePage, {waitUntil:'domcontentloaded'});
  await page.locator('#login-user-input').fill(`r70${role}`);
  await page.locator('#login-password-input').fill(await password(role));
  await page.locator('#login-button').click();
  await expect(page.getByText('YOFC Console Setup', {exact:true}).last()).toBeVisible({timeout:25000});
  const panel = page.frameLocator('iframe.container-frame[src*="yofc-console-setup"]');
  await expect(panel.locator('#agentRefresh')).toBeVisible({timeout:25000});
  return panel;
}

async function elevate() {
  await page.getByRole('button', {name:'Limited access'}).click();
  const dialog = page.getByRole('dialog');
  await dialog.locator('#switch-to-admin-access-password').fill(await password('admin'));
  await dialog.getByRole('button', {name:'Authenticate', exact:true}).click();
  await expect(page.getByRole('button', {name:'Administrative access'})).toBeVisible();
}


try {
  const panel = await login("admin");
  await elevate();
  const original = (await readFile(root + "/evidence/grant.id", "utf8")).trim();
  const initial = (await readFile(root + "/evidence/init.id", "utf8")).trim();
  const key = "yofc.kura.local-switch-grant.v1";
  await panel.locator("#agentRefresh").click();
  await expect(panel.locator("#agentResult")).toContainText("unsettled");
  await expect(panel.locator("#agentGrant")).toBeDisabled();
  await expect(panel.locator("#agentIdentity")).toContainText(original);
  assert.equal(await page.evaluate(k=>localStorage.getItem(k),key),null);
  await panel.locator("#agentObserve").click();
  await expect(panel.locator("#agentComplete")).toBeEnabled();
  const journal = () => page.evaluate(k=>JSON.parse(localStorage.getItem(k)),key);
  assert.deepEqual(await journal(),{schemaVersion:1,initializationId:initial,requestId:original,step:"OBSERVED"});
  await panel.locator("#agentComplete").scrollIntoViewIfNeeded();
  await page.screenshot({path:root + "/evidence/pending.png"});
  await panel.locator("#agentComplete").click();
  await expect(panel.locator("#agentResult")).toContainText("The original grant is published",{timeout:35000});
  assert.equal((await journal()).step,"APPLIED");
  await page.reload({waitUntil:"domcontentloaded"});
  if (await page.getByRole("button",{name:"Limited access"}).isVisible()) await elevate();
  await panel.locator("#agentRefresh").click();
  await expect(panel.locator("#agentResult")).toContainText("The original grant is published");
  await panel.locator("#agentObserve").click();
  await expect(panel.locator("#agentRefresh")).toBeEnabled();
  await expect(panel.locator("#agentComplete")).toBeDisabled();
  await expect(panel.locator("#agentGrant")).toBeDisabled();
  assert.deepEqual(await journal(),{schemaVersion:1,initializationId:initial,requestId:original,step:"APPLIED"});
  await panel.locator("#agentIdentity").scrollIntoViewIfNeeded();
  await page.screenshot({path:root + "/evidence/completed.png"});
  await proof("browser-result.json",await journal());
} finally { await browser.close(); }
