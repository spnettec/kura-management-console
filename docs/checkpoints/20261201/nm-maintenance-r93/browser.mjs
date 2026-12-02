import assert from 'node:assert/strict';
import { readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { chromium, expect } from '../../../kura-management-console/frontend/react/node_modules/@playwright/test/index.mjs';

const base = resolve('.management-restart-20261201/nm-maintenance-r93');
const evidence = base + '/evidence';
const spki = (await readFile(evidence + '/cockpit-spki.txt','utf8')).trim();
const input = JSON.parse(await readFile(evidence + '/pending.json','utf8'));
const password = (await readFile(base + '/private/admin-password','utf8')).trim();
assert.match(spki,/^[A-Za-z0-9+/]{43}=$/);
const browser = await chromium.launch({
  executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--ignore-certificate-errors-spki-list=' + spki],
});

try {
  const context = await browser.newContext({locale:'en-US',viewport:{width:1440,height:1480}});
  const page = await context.newPage();
  page.setDefaultTimeout(15000);
  await page.goto('https://localhost:19393/yofc-console-setup',{waitUntil:'domcontentloaded'});
  await page.locator('#login-user-input').fill('r93admin');
  await page.locator('#login-password-input').fill(password);
  await page.locator('#login-button').click();
  await expect(page.getByText('YOFC Console Setup',{exact:true}).last()).toBeVisible({timeout:25000});
  await page.getByRole('button',{name:'Limited access'}).click();
  const dialog = page.getByRole('dialog');
  await dialog.locator('#switch-to-admin-access-password').fill(password);
  await dialog.getByRole('button',{name:'Authenticate',exact:true}).click();
  await expect(page.getByRole('button',{name:'Administrative access'})).toBeVisible();
  const panel = page.frameLocator('iframe.container-frame[src*="yofc-console-setup"]');
  await panel.locator('#maintenanceReview').click();
  await expect(panel.locator('#maintenanceStatus[role=status]')).toContainText('The current state does not allow a stop.');
  await expect(panel.locator('#maintenanceDetails')).toContainText('NetworkManager coordination · PENDING');
  await expect(panel.locator('#maintenanceDetails')).toContainText('NetworkManager handover and template · No record');
  await expect(panel.locator('#agentIdentity')).toContainText(input.review.initializationId);
  await expect(panel.locator('#agentServices')).toContainText('kura.service: active');
  await expect(panel.locator('#agentServices')).toContainText('kura-management-agent-v2.service: active');
  await expect(panel.locator('#gatewayStop')).toBeDisabled();
  await panel.locator('#agentControl').evaluate(section=>section.scrollIntoView({block:'start'}));
  await page.screenshot({path:evidence+'/gateway-network-pending.png'});
  await writeFile(evidence+'/browser.json',JSON.stringify({
    initializationId:input.review.initializationId,
    status:await panel.locator('#maintenanceStatus').innerText(),
    details:await panel.locator('#maintenanceDetails').innerText(),
    stopDisabled:true,
    services:await panel.locator('#agentServices').innerText(),
  },null,2)+'\n',{flag:'wx'});
} finally { await browser.close(); }
