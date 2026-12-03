import assert from 'node:assert/strict';
import { createHash, randomBytes, X509Certificate } from 'node:crypto';
import { createServer } from 'node:net';
import { spawn, execFileSync } from 'node:child_process';
import { readFileSync, writeFileSync, existsSync, appendFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const run=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const {chromium,expect}=createRequire(resolve(run,'../../kura-management-console/frontend/react/package.json'))('@playwright/test');
const guest=readFileSync(run+'/evidence/id','utf8').trim();
const pin=createHash('sha256').update(new X509Certificate(readFileSync(run+'/evidence/https.pem'))
  .publicKey.export({type:'spki',format:'der'})).digest('base64');
const tag=process.argv[2];
assert.match(tag,/^[a-z][a-z0-9-]{1,45}$/);
assert.equal(execFileSync('docker',['--context','orbstack','inspect','-f','{{.Id}} {{.State.Status}} {{index .Config.Labels \"org.yofc.kura.fixture\"}} {{json .Mounts}}',guest],{encoding:'utf8'}).trim(),guest+' running r208-abplc-factory []');
assert.equal(execFileSync('docker',['--context','orbstack','exec',guest,'stat','-c','%d:%i','/'],{encoding:'utf8'}).trim(),'1048610:12980865');
assert.ok(!existsSync(run+'/evidence/resume/browser-'+tag+'.json'));
writeFileSync(run+'/private/browser-'+tag+'.started',JSON.stringify({tag,guest,root:'1048610:12980865'})+'\n',{flag:'wx',mode:0o600});
const mode=tag.replace(/-retry[0-9]+$/, '');
const zh=mode.endsWith('-zh');
const children=new Set();
const relay=createServer(socket=>{
  const child=spawn('docker',['--context','orbstack','exec','-i',guest,'python3','-B','/srv/yofc-r208/relay.py','443'],
    {stdio:['pipe','pipe','ignore']});
  children.add(child);
  child.once('close',()=>{children.delete(child);socket.destroy();});
  child.once('error',()=>socket.destroy());
  child.stdin.on('error',()=>socket.destroy());
  socket.once('close',()=>child.kill()); socket.on('error',()=>child.kill());
  child.stdout.pipe(socket); socket.pipe(child.stdin);
});
const save=(name,value)=>writeFileSync(run+'/evidence/'+name+'.json',JSON.stringify(value,null,2)+'\n',{flag:'wx'});
let browser, page, report={mode,requests:[],actions:[]};
try{
  await new Promise((ok,fail)=>relay.once('error',fail).listen(0,'127.0.0.1',ok));
  const site='https://127.0.0.1:'+relay.address().port;
  browser=await chromium.launch({
    executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    args:['--no-proxy-server',`--ignore-certificate-errors-spki-list=${pin}`],
  });
  async function login(localized) {
  page=await browser.newPage({locale:localized?'zh-CN':'en-US',viewport:{width:1520,height:1020},acceptDownloads:true});
  page.setDefaultTimeout(18000);
  page.on('response', async response => {
    const request=response.request();
    if(request.method()!=='POST') return;
    const method=request.postData()?.split('|')[6];
    if(!method || !/^(getCloud|getConfiguration|getStack|getComponent|getDriver|getAsset|findDevice|read|write|update|delete|create|connect|disconnect)/i.test(method))return;
    const result=await response.text().catch(()=> '');
    report.requests.push({operationIds:request.postData()?.match(/op-[0-9a-f-]{36}/g)??[],route:new URL(response.url()).pathname.split('/').at(-1),method,status:response.status(),
      outcome:result.startsWith('//OK')?'OK':result.startsWith('//EX')?'EX':'other',
      conflict:result.includes('CONFIGURATION_CONFLICT'),
      unknown:result.includes('CONFIGURATION_OUTCOME_UNKNOWN')});
  });
  if(localized)await page.context().addCookies([{name:'GWT_LOCALE',value:'zh_CN',url:site}]);
  await page.goto(site+'/admin/auth');
  await page.locator('#login-user').fill('admin');
  const saved=run+'/private/gwt-password';
  await page.locator('#login-password').fill(existsSync(saved)?readFileSync(saved,'utf8').trim():'admin');
  await page.getByRole('button',{name:localized?'登录':'Login',exact:true}).click();
  const newPass=page.locator('#newPassword');
  const settings=page.getByText(localized?'设置':'Settings',{exact:true}).first();
  await Promise.race([newPass,settings].map(locator=>locator.waitFor({timeout:28000})));
  if(await newPass.isVisible()){
    assert.ok(!existsSync(saved));
    const fresh='R207!'+randomBytes(24).toString('base64url');
    writeFileSync(saved,fresh+'\n',{mode:0o600,flag:'wx'});
    if(await page.locator('#oldPassword').isVisible())await page.locator('#oldPassword').fill('admin');
    await newPass.fill(fresh);
    await page.locator('#confirmNewPassword').fill(fresh);
    await page.locator('#passwordChangeModal').getByRole('button',{name:/^ok$/i}).click();
  }
    return page;
  }
  await login(zh);
  const button=(word)=>page.locator('button:visible').filter({hasText:new RegExp('^\\s*'+word+'\\s*$')}).first();
  const locator=(name)=>page.getByText(name,{exact:true}).filter({visible:true}).first();

  const controls=async()=>await page.locator('a:visible,button:visible,label:visible,select:visible,input:visible,textarea:visible').evaluateAll(items=>
    items.map(e=>({tag:e.tagName,title:e.title,txt:e.tagName==='SELECT'?'':e.textContent.trim().slice(0,160),id:e.id,
      type:e.type,value:e.type==='password'?'<redacted>':e.value,disabled:e.disabled,for:e.htmlFor,
      options:e.tagName==='SELECT'?[...e.options].map(o=>[o.value,o.textContent.trim()]):undefined
    })).filter(item=>item.txt||item.id||item.title||item.options));
  const shot=(name)=>page.screenshot({path:run+'/evidence/resume/'+name+'.png',fullPage:true});
  const modal=()=>page.locator('.modal:visible').last();
  const trace=(action)=>{
    report.actions.push(action);
    appendFileSync(run+'/evidence/resume/browser-dispatch.jsonl',JSON.stringify({mode,action})+'\n');
  };
  const waitRpc=(method)=>page.waitForResponse(r=>r.request().method()==='POST'&&r.request().postData()?.includes('|'+method+'|'),{timeout:30000});
  const field=(label,kind='input[type=text]')=>page.locator('.form-group:visible').filter({has:page.locator('label').filter({hasText:new RegExp('^'+label+'$')})}).locator(kind).first();
  const pid=readFileSync(run+'/evidence/pid','utf8').trim();
  const driverName='R208 AB PLC';
  const assetName='R208 CIP Asset';
  const prop=(name,kind='input[type=text]')=>page.locator('.form-group:visible').filter({has:page.locator('label[title="'+name+'"]')}).locator(kind).first();
  const groups=()=>page.locator('.form-group:visible').evaluateAll(groups=>groups.map(g=>({labels:[...g.querySelectorAll('label')].map(l=>({text:l.textContent.trim(),title:l.title})),fields:[...g.querySelectorAll('input,textarea,select')].map(e=>({tag:e.tagName,type:e.type,value:e.type==='password'?'<redacted>':e.value,checked:e.checked}))})));
  async function apply(action){
    await expect(button('Apply')).toBeEnabled();
    await button('Apply').click();
    const pending=page.waitForResponse(r=>r.request().method()==='POST'&&['updateComponentConfiguration','updateComponentConfigurations','updateDriverOrAssetConfiguration'].some(method=>(r.request().postData()??'').includes('|'+method+'|')),{timeout:35000});
    pending.catch(()=>{});
    trace(action);
    await modal().locator('button:visible').filter({hasText:/^(Yes|OK|Apply|Confirm)$/i}).last().click();
    const response=await pending;assert.equal(response.status(),200);assert.ok((await response.text()).startsWith('//OK'));
    await expect(button('Apply')).toBeDisabled();
  }
  async function assets(){
    const pending=waitRpc('getDriverAndAssetInfo');pending.catch(()=>{});
    await page.locator('a:visible').filter({hasText:zh?/^\s*驱动和设备\s*$/:/^\s*Drivers and Assets\s*$/}).first().click();
    const result=await pending;assert.equal(result.status(),200);assert.ok((await result.text()).startsWith('//OK'));
  }
  const driver=()=>page.getByText(driverName,{exact:true}).filter({visible:true}).first();
  const asset=()=>page.getByText(new RegExp(assetName+'$')).filter({visible:true}).first();
  if(['hot-control','hot-successor'].includes(mode)){
    const phase=mode.substring(4);
    const reportFile=JSON.parse(readFileSync(run+'/evidence/resume/artifacts-'+phase+'.json','utf8'));
    const selected=reportFile.find(x=>x.file.endsWith('/yofc-iot-apps-abplc_0.0.1-SNAPSHOT.dp'));
    assert.equal(createHash('sha256').update(readFileSync(run+'/'+selected.file)).digest('hex'),selected.sha256);
    const listed=waitRpc('findDeviceDeploymentPackages');listed.catch(()=>{});
    await page.locator('a:visible').filter({hasText:/^\s*Packages\s*$/}).first().click();
    assert.ok((await (await listed).text()).startsWith('//OK'));
    const name=page.getByText('yofc-iot-apps-abplc',{exact:true}).first();
    const expectedBefore=phase==='control'?'0.0.1.202612031209':readFileSync(run+'/evidence/resume/control-active-version','utf8').trim();
    await expect(name).toBeVisible();
    await expect(page.getByText(expectedBefore,{exact:true})).toBeVisible();
    await button('Install/Upgrade').click();
    const form=page.locator('#uploadModal');await expect(form).toBeVisible();
    await form.locator('input[type=file]').setInputFiles(run+'/'+selected.file);
    const upload=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.endsWith('/file/deploy/upload'),{timeout:45000});upload.catch(()=>{});
    trace('formal-abplc-upgrade-'+selected.version);
    await form.locator('#btnSubmit1').click();
    const response=await upload;assert.equal(response.status(),200);report.uploadStatus=response.status();
    await expect(page.getByText(selected.version,{exact:true})).toBeVisible({timeout:45000});
    report.version=selected.version;report.verifiedFileSHA256=selected.sha256;
    writeFileSync(run+'/evidence/resume/'+phase+'-active-version',selected.version+'\n',{flag:'wx'});
    await shot(mode);
  }else if(['hot-read-control','hot-read-successor'].includes(mode)){
    await assets();
    await asset().click();
    const data=waitRpc('readAllChannels');data.catch(()=>{});
    await page.locator('a:visible').filter({hasText:/^\s*Data\s*$/}).first().click();
    const response=await data;
    report.readStatus=response.status();assert.equal(response.status(),200);
    if(mode==='hot-read-control'){
      await expect(modal()).toBeVisible();
      report.errorModal=(await modal().innerText()).trim();
      assert.ok(report.errorModal.length>0);
    }else{
      const row=n=>page.locator('tr:visible').filter({hasText:n}).first();
      for(const [name,value] of [['counter208','20821'],['ratio208','208.75'],['enabled208','true']]){
        await expect(row(name)).toContainText('Success');
        await expect(row(name).locator('input[type=text]')).toHaveValue(value);
      }
      await expect(row('original208')).toContainText('Success');
      await expect(row('original208')).toContainText('208000');
      await expect(row('missing208')).toContainText('Failure');
      await expect(row('missing208')).toContainText('Not available');
      await expect(modal()).toHaveCount(0);
      report.rows=await page.locator('tr:visible').evaluateAll(all=>all.map(row=>({text:row.textContent.trim(),values:Array.from(row.querySelectorAll('input[type=text]'),input=>input.value)})));
    }
    await shot(mode);
  }else throw new Error('unknown resume phase');
  report.pass=true;
} catch(error) {
  report.error=String(error.stack??error);
  if(page) await page.screenshot({path:run+'/evidence/resume/'+tag+'-attempt.png'}).catch(()=>{});
  process.exitCode=1;
} finally {
  if(browser)await browser.close();
  relay.close();
  for(const child of children)child.kill();
  const secretFile=run+'/private/gwt-password';
  if(report.error && existsSync(secretFile))report.error=report.error.replaceAll(readFileSync(secretFile,'utf8').trim(),'<redacted>');
  writeFileSync(run+'/evidence/resume/browser-'+tag+'.json',JSON.stringify(report,null,2)+'\n',{flag:'wx',mode:0o600});
}
