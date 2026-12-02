import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import { readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { promisify } from 'node:util';
import { chromium, expect } from '../../../kura-management-console/frontend/react/node_modules/@playwright/test/index.mjs';

const base = resolve('.management-restart-20261201/maintenance-stop-r92');
const evidence = base + '/evidence';
const site = 'https://localhost:19392/yofc-console-setup';
const take = stage => promisify(execFile)('/bin/bash',[base + '/control/snapshot.sh',stage]);
const password = async role => (await readFile(base + '/private/' + role + '-password','utf8')).trim();
const spki = (await readFile(evidence + '/cockpit-spki.txt','utf8')).trim();
assert.match(spki,/^[A-Za-z0-9+/]{43}=$/);
const browser = await chromium.launch({
  executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--ignore-certificate-errors-spki-list=' + spki],
});

async function login(role) {
  const context = await browser.newContext({locale:'en-US',viewport:{width:1440,height:1540}});
  const page = await context.newPage();
  page.setDefaultTimeout(15000);
  await page.goto(site,{waitUntil:'domcontentloaded'});
  await page.locator('#login-user-input').fill('r92' + role);
  await page.locator('#login-password-input').fill(await password(role));
  await page.locator('#login-button').click();
  await expect(page.getByText('YOFC Console Setup',{exact:true}).last()).toBeVisible({timeout:25000});
  const panel = page.frameLocator('iframe.container-frame[src*="yofc-console-setup"]');
  await expect(panel.locator('#agentRefresh')).toBeVisible({timeout:25000});
  if (role === 'admin') {
    await page.getByRole('button',{name:'Limited access'}).click();
    const dialog = page.getByRole('dialog');
    await dialog.locator('#switch-to-admin-access-password').fill(await password(role));
    await dialog.getByRole('button',{name:'Authenticate',exact:true}).click();
    await expect(page.getByRole('button',{name:'Administrative access'})).toBeVisible();
  }
  return {context,page,panel};
}

async function verifyUnknown() {
  const {context,page,panel} = await login('admin');
  const expected = JSON.parse(await readFile(evidence + '/unknown.json','utf8'));
  await panel.locator('#gatewayMaintenanceObserve').click();
  const status = panel.locator('#gatewayMaintenanceResult[role=status]');
  await expect(status).toHaveText('The outcome is unverified. Observe the original operation. · ' + expected.operationId);
  await expect(panel.locator('#agentServices')).toContainText('kura.service: inactive');
  await expect(panel.locator('#agentServices')).toContainText('kura-management-agent-v2.service: inactive');
  await expect(panel.locator('#gatewayMaintenanceActivate')).toBeDisabled();
  await expect(panel.locator('#agentGrant')).toBeDisabled();
  await panel.locator('#maintenanceReview').click();
  await expect(panel.locator('#maintenanceStatus')).toHaveText('Local maintenance state has been read.');
  await expect(panel.locator('#gatewayStop')).toBeDisabled();
  await panel.locator('#agentControl').evaluate(section=>section.scrollIntoView({block:'start'}));
  await page.screenshot({path:evidence+'/gateway-unknown.png'});
  await writeFile(evidence+'/browser-unknown.json',JSON.stringify({
    outcome:await status.innerText(), operationId:expected.operationId, services:await panel.locator('#agentServices').innerText(),
    serviceActivationDisabled:true, authorizationDisabled:true, newStopDisabled:true,
  },null,2)+'\n',{flag:'wx'});
  await context.close();
}

async function verifyComplete() {
  const viewer = await login('viewer');
  await viewer.panel.locator('#maintenanceReview').click();
  await expect(viewer.panel.locator('#maintenanceStatus')).toHaveText('Local maintenance state could not be verified.');
  await expect(viewer.panel.locator('#gatewayStop')).toBeDisabled();
  await viewer.context.close();
  const {context,page,panel} = await login('admin');
  const status = panel.locator('#gatewayMaintenanceResult[role=status]');
  const stop = panel.locator('#gatewayStop');
  const confirm = panel.getByRole('checkbox',{name:/I reviewed the status and agree/});
  await take('before');
  await expect(stop).toBeDisabled();
  await panel.locator('#maintenanceReview').click();
  await expect(panel.locator('#maintenanceStatus')).toHaveText('Local maintenance state has been read.');
  await expect(panel.locator('#maintenanceDetails')).toContainText('Remote channel decision · Disabled');
  await expect(panel.locator('#maintenanceDetails')).toContainText('No executions');
  await expect(stop).toBeEnabled();
  await stop.click();
  await expect(confirm).toBeFocused();
  await take('unchecked');
  await confirm.check();
  await stop.click();
  await expect(status).toContainText('Original stop receipt verified',{timeout:90000});
  const stopStatus = await status.innerText();
  const original = stopStatus.match(/[a-f0-9-]{36}$/)?.[0];
  assert.ok(original);
  await take('stopped');
  await panel.locator('#agentControl').evaluate(section=>section.scrollIntoView({block:'start'}));
  await page.screenshot({path:evidence+'/gateway-stopped.png'});
  await page.reload();
  await panel.locator('#gatewayMaintenanceObserve').click();
  await expect(status).toContainText(original);
  await expect(status).toContainText('Original stop receipt verified');
  await panel.locator('#agentApprove').check();
  await panel.locator('#agentGrant').click();
  await expect(panel.locator('#agentResult')).toContainText('The original grant is published',{timeout:30000});
  await expect(panel.locator('#agentServices')).toContainText('kura.service: inactive');
  await expect(panel.locator('#agentServices')).toContainText('kura-management-agent-v2.service: inactive');
  await take('granted');
  await panel.locator('#gatewayMaintenanceActivate').click();
  await expect(status).toHaveText('Original gateway services activated · ' + original,{timeout:90000});
  await expect(panel.locator('#agentServices')).toContainText('kura.service: active');
  await expect(panel.locator('#agentServices')).toContainText('kura-management-agent-v2.service: active');
  await take('activated');
  await panel.locator('#agentControl').evaluate(section=>section.scrollIntoView({block:'start'}));
  await page.screenshot({path:evidence+'/gateway-activated.png'});
  await writeFile(evidence+'/browser.json',JSON.stringify({operationId:original, stopped:stopStatus,
    activated:await status.innerText(), granted:await panel.locator('#agentIdentity').innerText(),
    services:await panel.locator('#agentServices').innerText(), ordinaryUser:'DENIED',
    uncheckedForm:'focused required confirmation'},null,2)+'\n',{flag:'wx'});
  await context.close();
}

try {
  if (process.argv[2] === 'unknown') await verifyUnknown();
  else await verifyComplete();
} finally {await browser.close();}
