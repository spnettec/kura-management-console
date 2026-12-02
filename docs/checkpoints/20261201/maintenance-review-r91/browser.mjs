import assert from 'node:assert/strict';
import { readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { chromium, expect } from '../../../kura-management-console/frontend/react/node_modules/@playwright/test/index.mjs';

const root = resolve('.management-restart-20261201/maintenance-review-r91');
const evidence = process.argv[2] ? resolve(process.argv[2]) : root + '/evidence';
const site = 'https://localhost:19391/yofc-console-setup';
const password = async role => (await readFile(root + '/private/' + role + '-password', 'utf8')).trim();
const spki = (await readFile(root + '/evidence/cockpit-spki.txt', 'utf8')).trim();
assert.match(spki, /^[A-Za-z0-9+/]{43}=$/);
const browser = await chromium.launch({
  executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--ignore-certificate-errors-spki-list=' + spki],
});

async function login(role) {
  const context = await browser.newContext({locale:'en-US',viewport:{width:1420,height:1290}});
  const page = await context.newPage();
  page.setDefaultTimeout(15000);
  await page.goto(site,{waitUntil:'domcontentloaded'});
  await page.locator('#login-user-input').fill('r91' + role);
  await page.locator('#login-password-input').fill(await password(role));
  await page.locator('#login-button').click();
  await expect(page.getByText('YOFC Console Setup',{exact:true}).last()).toBeVisible({timeout:25000});
  const panel = page.frameLocator('iframe.container-frame[src*="yofc-console-setup"]');
  await expect(panel.locator('#agentRefresh')).toBeVisible({timeout:25000});
  if ((await panel.locator('#language').textContent()).trim() === 'English') {
    await panel.locator('#language').click();
  }
  return { context, page, panel };
}

try {
  const admin = await login('admin');
  const {page,panel} = admin;
  await page.getByRole('button',{name:'Limited access'}).click();
  const dialog = page.getByRole('dialog');
  await dialog.locator('#switch-to-admin-access-password').fill(await password('admin'));
  await dialog.getByRole('button',{name:'Authenticate',exact:true}).click();
  await expect(page.getByRole('button',{name:'Administrative access'})).toBeVisible();
  const review = panel.getByRole('button',{name:'Review local maintenance state'});
  await expect(review).toHaveAccessibleDescription('Read the current identity, execution journal and transaction records before stopping services.');
  await expect(panel.locator('#maintenanceActions #maintenanceHelp')).toContainText('Includes every natively installed center');
  await review.click();
  await expect(panel.locator('#maintenanceStatus[role=status]')).toHaveText('Local maintenance state has been read.');
  await expect(review).toBeFocused();
  const details = panel.locator('#maintenanceDetails');
  await expect(details).toContainText('Registered gateway · Unbound');
  await expect(details).toContainText('Remote channel decision · Disabled');
  await expect(details).toContainText('No executions');
  await expect(details).toContainText('Networking · No record');
  await expect(details).toContainText('System control · No record');
  const expected = JSON.parse(await readFile(evidence + '/before-review.json','utf8'));
  await expect(panel.locator('#agentIdentity')).toContainText(expected.initializationId);
  await expect(panel.locator('#agentServices')).toContainText('kura-management-agent-v2.service: active');
  await expect(panel.locator('#agentServices')).toContainText('kura.service: active');
  await panel.locator('#agentControl').evaluate(section => section.scrollIntoView({block:'start'}));
  await page.screenshot({path:evidence + '/maintenance-admin.png'});
  const adminProof = { status:await panel.locator('#maintenanceStatus').innerText(),
    details:await details.innerText(), services:await panel.locator('#agentServices').innerText() };
  await admin.context.close();

  const viewer = await login('viewer');
  await viewer.panel.getByRole('button',{name:'Review local maintenance state'}).click();
  await expect(viewer.panel.locator('#maintenanceStatus[role=status]')).toHaveText('Local maintenance state could not be verified.');
  await expect(viewer.panel.locator('#maintenanceDetails')).toBeHidden();
  await viewer.panel.locator('#agentControl').evaluate(section => section.scrollIntoView({block:'start'}));
  await viewer.page.screenshot({path:evidence + '/maintenance-viewer.png'});
  await viewer.context.close();
  await writeFile(evidence + '/browser.json',JSON.stringify({initializationId:expected.initializationId,
    admin:adminProof,viewer:{review:'unavailable',details:'hidden'},focusRetained:true},null,2) + '\n',{flag:'wx'});
} finally { await browser.close(); }
