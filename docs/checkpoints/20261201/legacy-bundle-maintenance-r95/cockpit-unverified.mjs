import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {chromium,expect} from '../../../../frontend/react/node_modules/@playwright/test/index.mjs';
const workspace=fileURLToPath(new URL('../../../../packaging/cockpit',import.meta.url));
const html=(await readFile(workspace+'/index.html','utf8')).replace(/<script\b[^>]*>[^]*?<\/script>/g,'');
const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
try {
  const page=await browser.newPage({locale:'en-US'});
  await page.route('**/*',route=>new URL(route.request().url()).hostname==='r95.invalid' &&
    new URL(route.request().url()).pathname==='/'?route.fulfill({contentType:'text/html',body:html}):route.abort());
  await page.goto('https://r95.invalid/');
  await page.addScriptTag({path:workspace+'/agent-control.js'});
  await page.evaluate(()=>{
    const bundle={gatewayId:'review-fixture',endpoint:'https://fixture.invalid',fingerprint:'1'.repeat(64),
                  caFingerprint:'2'.repeat(64)};
    window.review={review:{bundle,executions:null,remoteEnabled:null,transactionsSettled:false,canStop:false},active:null};
    window.yofcAgentControl({invoke:async()=>window.review,action:fn=>fn(),getLanguage:()=> 'en',getBusy:()=> false});
  });
  await page.locator('#bundleReview').click();
  await expect(page.locator('#bundleResult')).toContainText('Execution journal unverified');
  await expect(page.locator('#bundleResult')).toContainText('Remote channel unverified');
  await expect(page.locator('#bundleResult')).toContainText('The current state does not permit a stop');
  await expect(page.locator('#bundleStop')).toBeDisabled();
  await page.evaluate(()=>{
    const bundle=window.review.review.bundle;
    window.review={review:null,active:{state:'STOPPED',currentStopped:false,bundle,
                                      operationId:'dc117492-964c-4cb9-a0cd-6e5f45b3193c'}};
  });
  await page.locator('#bundleInspect').click();
  await expect(page.locator('#bundleResult')).toContainText('The current stopped state could not be verified');
  await expect(page.locator('#bundleImport')).toBeDisabled();
  await expect(page.locator('#bundleStart')).toBeDisabled();
  assert.equal(await page.locator('#bundleResult').getAttribute('role'),'status');
  console.log('Unverified database and remote decision are visible. Current stop drift keeps import and start disabled.');
} finally { await browser.close(); }
