import assert from 'node:assert/strict';
import { readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { chromium, expect } from '../../../kura-management-console/frontend/react/node_modules/@playwright/test/index.mjs';

const root = resolve('.management-restart-20261201/legacy-resume-r78');
const site = 'https://localhost:19378';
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
  await page.locator('#login-user-input').fill(`r78${role}`);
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
  const button=name=>panel.getByRole('button',{name,exact:true});
  const apply=button('Finish original import');
  const result=panel.locator('#bundleResult');
  const expected=JSON.parse(await readFile(root+'/evidence/pending.json','utf8'));
  const fingerprint=(await readFile(root+'/evidence/fingerprint','utf8')).trim();
  await expect(apply).toBeDisabled();
  await button('Read original import record').click();
  await expect(result).toContainText(expected.operationId);
  await expect(result).toContainText('PENDING');
  await expect(result).toContainText(fingerprint);
  await expect(apply).toBeDisabled();
  await panel.getByLabel('I verified the original operation and registered fingerprint and stopped the agent.').check();
  await expect(apply).toBeEnabled();
  await apply.scrollIntoViewIfNeeded();
  await page.screenshot({path:root+'/evidence/original.png'});
  await apply.click();
  await expect(result).toContainText('COMPLETE');
  await expect(result).toContainText(expected.operationId);
  await expect(result).toContainText(fingerprint);
  await expect(apply).toBeDisabled();
  await page.screenshot({path:root+'/evidence/finished.png'});
  await page.reload();
  await button('Read original import record').click();
  await expect(result).toContainText('COMPLETE');
  await expect(apply).toBeDisabled();
  await button('Read installed certificate').click();
  await expect(panel.locator('#legacyCsrResult')).toContainText(fingerprint);
  await proof('browser.json',{operationId:expected.operationId,record:await result.innerText(),installed:await panel.locator('#legacyCsrResult').innerText()});
} finally {await browser.close();}
