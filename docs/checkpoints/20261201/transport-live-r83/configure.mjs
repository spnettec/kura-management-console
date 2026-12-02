import assert from 'node:assert/strict';
import { readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { chromium, expect } from '../../../kura-management-console/frontend/react/node_modules/@playwright/test/index.mjs';

const root = resolve('.management-restart-20261201/transport-live-r83');
const site = 'https://localhost:19383';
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
  await page.locator('#login-user-input').fill(`r83${role}`);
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
  const panel=await login('admin');
  await elevate();
  const button=name=>panel.getByRole('button',{name,exact:true});
  const read=button('Read ports and original operation');
  const apply=button('Apply connection port');
  const result=panel.locator('#transportResult');
  const confirmation=panel.getByLabel('I checked the registered address and stopped the required services.');
  await read.click();
  await expect(result).toContainText('https://localhost:28344');
  if(process.argv[2]==='running'){
    await expect(apply).toBeDisabled();
    await expect(confirmation).toBeDisabled();
    await proof('browser-running.json',{readback:await result.innerText(),applyDisabled:true});
  }else{
    await panel.getByLabel('New connection port').fill('28345');
    await expect(apply).toBeDisabled();
    await confirmation.check();
    await apply.scrollIntoViewIfNeeded();
    await page.screenshot({path:root+'/evidence/port-confirm.png'});
    await apply.click();
    await expect(result).toContainText('Published',{timeout:25000});
    await expect(result).toContainText('https://localhost:28345');
    await expect(result).toContainText('https://localhost:28344');
    const text=await result.innerText();
    await page.screenshot({path:root+'/evidence/port-published.png'});
    await page.reload();
    await read.click();
    await expect(result).toHaveText(text);
    await expect(apply).toBeDisabled();
    await proof('browser.json',{readback:text});
  }
} finally {await browser.close();}
