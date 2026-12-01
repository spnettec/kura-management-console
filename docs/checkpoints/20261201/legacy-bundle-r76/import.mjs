import assert from 'node:assert/strict';
import { readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { chromium, expect } from '../../../kura-management-console/frontend/react/node_modules/@playwright/test/index.mjs';

const root = resolve('.management-restart-20261201/legacy-bundle-r76');
const site = 'https://localhost:19376';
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
  await page.locator('#login-user-input').fill(`r76${role}`);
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
  const panel = await login('admin');
  await elevate();
  const button = name => panel.getByRole('button',{name,exact:true});
  const apply = button('Import reviewed identity bundle');
  const fp = (await readFile(root+'/evidence/fingerprint','utf8')).trim();
  await expect(apply).toBeDisabled();
  await button('Review local identity bundle').click();
  await expect(panel.locator('#bundleResult')).toContainText(fp);
  await expect(panel.locator('#bundleResult')).toContainText('r76-history');
  await expect(panel.locator('#bundleResult')).toContainText('https://localhost:22675');
  await expect(apply).toBeDisabled();
  await panel.getByLabel('I verified the registered gateway, endpoint and certificate fingerprint and stopped the agent.').check();
  await expect(apply).toBeEnabled();
  await apply.scrollIntoViewIfNeeded();
  await page.screenshot({path:root+'/evidence/review.png'});
  await apply.click();
  await expect(panel.locator('#bundleResult')).toContainText('Installed certificate verified',{timeout:20000});
  await expect(panel.locator('#bundleResult')).toContainText(fp);
  await expect(apply).toBeDisabled();
  await page.screenshot({path:root+'/evidence/import.png'});
  await page.reload();
  const next=page.frameLocator('iframe.container-frame[src*="yofc-console-setup"]');
  await next.getByRole('button',{name:'Read installed certificate',exact:true}).click();
  await expect(next.locator('#legacyCsrResult')).toContainText(fp);
  await proof('browser.json',{gateway:'r76-history',fingerprint:fp,readback:await next.locator('#legacyCsrResult').innerText()});
} finally { await browser.close(); }
