import assert from 'node:assert/strict';
import {readFile, writeFile} from 'node:fs/promises';
import {chromium,expect} from '../../kura-management-console/frontend/react/node_modules/@playwright/test/index.mjs';

const dir='kura-management-console/packaging/cockpit';
const html=(await readFile(dir+'/index.html','utf8')).replace(/<script[^>]*><\/script>/g,'');
const js=await readFile(dir+'/agent-control.js','utf8');
const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
try {
  const page=await browser.newPage();
  await page.route('http://localhost:28282/',route=>route.fulfill({contentType:'text/html',body:html}));
  await page.goto('http://localhost:28282/');
  await page.addScriptTag({content:js});
  await page.evaluate(()=>{
    window.calls=[];
    window.value={initializationId:crypto.randomUUID(),state:'UNCONFIGURED',requestId:null,
      originalEndpoint:'https://gateway.test:18443',endpoint:'https://gateway.test:18443',allStopped:false};
    let busy=false;
    const ui=window.yofcAgentControl({getLanguage:()=> 'en',getBusy:()=>busy,action:async fn=>{
      busy=true;
      try {await fn();} catch (error) {window.failure=error.message;} finally {busy=false;ui.buttons();}
    },invoke:async (action,args)=>{
      window.calls.push([action,args]);
      if(action==='agent-transport-configure'){
        window.value={...window.value,state:'PENDING',requestId:args[3],endpoint:'https://gateway.test:19444'};
        throw new Error('test lost response');
      }
      if(action==='agent-transport-complete')window.value={...window.value,state:'CONFIGURED'};
      return {...window.value};
    }});
  });
  const byButton=name=>page.getByRole('button',{name,exact:true});
  const read=byButton('Read ports and original operation');
  const apply=byButton('Apply connection port');
  const finish=byButton('Finish original port configuration');
  const confirm=page.getByLabel('I checked the registered address and stopped the required services.');
  await read.click();
  await expect(apply).toBeDisabled();
  await page.evaluate(()=>{window.value.allStopped=true;});
  await read.click();
  await page.getByLabel('New connection port').fill('19444');
  await expect(apply).toBeDisabled();
  await confirm.check();
  await apply.click();
  await expect.poll(()=>page.evaluate(()=>window.failure)).toBe('test lost response');
  await read.click();
  await expect(page.locator('#transportResult')).toContainText('Pending');
  await expect(apply).toBeDisabled();
  await expect(finish).toBeDisabled();
  await confirm.check();
  await finish.click();
  await expect(page.locator('#transportResult')).toContainText('Published');
  await expect(page.locator('#transportResult')).toContainText('https://gateway.test:18443');
  await expect(page.locator('#transportResult')).toContainText('https://gateway.test:19444');
  const calls=(await page.evaluate(()=>window.calls)).filter(([name])=>name!=='agent-transport-inspect');
  assert.equal(calls.length,2);
  assert.equal(calls[0][1][3],calls[1][1][3]);
  assert.deepEqual(calls[0][1].slice(-2),['--port','19444']);
  await writeFile('.management-restart-20261201/transport-r82/evidence/browser.json',
         JSON.stringify({scenario:'browser with stubbed host controller',calls},null,2)+'\n');
} finally { await browser.close(); }
