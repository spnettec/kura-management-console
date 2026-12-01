import assert from 'node:assert/strict';
import { readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { chromium, expect } from '../../../kura-management-console/frontend/react/node_modules/@playwright/test/index.mjs';

const root = resolve('.management-restart-20261201/legacy-csr-ui-r73');
const site = 'https://localhost:19373';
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
  await page.locator('#login-user-input').fill(`r73${role}`);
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
  const button=panel.getByRole("button",{name:"Download original public CSR",exact:true});
  const download=page.waitForEvent("download");
  await button.click();
  const file=await download;
  assert.equal(file.suggestedFilename(),"r73-history.csr");
  await file.saveAs(root+"/evidence/browser.csr");
  const original=await readFile(root+"/evidence/input.csr");
  assert.deepEqual(await readFile(root+"/evidence/browser.csr"),original);
  const digest=(await import("node:crypto")).createHash("sha256").update(original).digest("hex");
  await expect(panel.locator("#legacyCsrResult")).toContainText(digest);
  await button.scrollIntoViewIfNeeded();
  await page.screenshot({path:root+"/evidence/legacy-original.png"});
  await proof("download.json",{filename:file.suggestedFilename(),sha256:digest,bytes:original.length});
} finally { await browser.close(); }
