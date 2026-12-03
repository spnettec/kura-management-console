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
assert.equal(execFileSync('docker',['--context','orbstack','inspect','-f','{{.Id}} {{.State.Status}} {{index .Config.Labels \"org.yofc.kura.fixture\"}} {{json .Mounts}}',guest],{encoding:'utf8'}).trim(),guest+' running r209-abplc-retention []');
assert.equal(execFileSync('docker',['--context','orbstack','exec',guest,'stat','-c','%d:%i','/'],{encoding:'utf8'}).trim(),'1048610:12986741');
assert.ok(!existsSync(run+'/evidence/browser-'+tag+'.json'));
writeFileSync(run+'/private/browser-'+tag+'.started',JSON.stringify({tag,guest,root:'1048610:12986741'})+'\n',{flag:'wx',mode:0o600});
const mode=tag.replace(/-retry[0-9]+$/, '');
const zh=mode.endsWith('-zh');
const children=new Set();
const relay=createServer(socket=>{
  const child=spawn('docker',['--context','orbstack','exec','-i',guest,'python3','-B','/srv/yofc-r209/relay.py','443'],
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
    if(!method || !/^(getCloud|getConfiguration|getStack|getComponent|getDriver|getAsset|findDevice|read|write|update|delete|create|uninstall|connect|disconnect)/i.test(method))return;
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
  const shot=(name)=>page.screenshot({path:run+'/evidence/'+name+'.png',fullPage:true});
  const modal=()=>page.locator('.modal:visible').last();
  const trace=(action)=>{
    report.actions.push(action);
    appendFileSync(run+'/evidence/browser-dispatch.jsonl',JSON.stringify({mode,action})+'\n');
  };
  const waitRpc=(method)=>page.waitForResponse(r=>r.request().method()==='POST'&&r.request().postData()?.includes('|'+method+'|'),{timeout:30000});
  const field=(label,kind='input[type=text]')=>page.locator('.form-group:visible').filter({has:page.locator('label').filter({hasText:new RegExp('^'+label+'$')})}).locator(kind).first();
  const pid=readFileSync(run+'/evidence/pid','utf8').trim();
  const driverName='R209 AB PLC';
  const assetName='R209 CIP Asset';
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
  if(['upload-dp','read-dp','inspect-dp','reinstall-dp','upgrade-dp','uninstall-dp','absent-dp'].includes(mode)){
    const pending=waitRpc('findDeviceDeploymentPackages');pending.catch(()=>{});
    await page.locator('a:visible').filter({hasText:/^\s*Packages\s*$/}).first().click();
    const listed=await pending;assert.ok((await listed.text()).startsWith('//OK'));
    const name=page.getByText('yofc-iot-apps-abplc',{exact:true}).first();
    const pin=JSON.parse(readFileSync(run+'/evidence/dp-input.json','utf8'));
    if(['upload-dp','reinstall-dp'].includes(mode)){
      await expect(name).toHaveCount(0);
      const dp=run+'/artifacts/yofc-iot-apps-abplc_0.0.1-SNAPSHOT.dp';
      assert.equal(createHash('sha256').update(readFileSync(dp)).digest('hex'),pin.sha256);
      await button('Install/Upgrade').click();
      const form=page.locator('#uploadModal');await expect(form).toBeVisible();
      await form.locator('input[type=file]').setInputFiles(dp);
      const upload=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.endsWith('/file/deploy/upload'),{timeout:45000});upload.catch(()=>{});
      trace(mode+'-original-bytes');await form.locator('#btnSubmit1').click();
      const response=await upload;assert.equal(response.status(),200);report.uploadStatus=response.status();
      report.version=pin.version;report.sha256=pin.sha256;
    }
    if(mode==='uninstall-dp'){
      await expect(name).toBeVisible();
      await expect(page.getByText(pin.version,{exact:true})).toBeVisible();
      await name.click();await expect(button('Uninstall')).toBeEnabled();
      await button('Uninstall').click();
      const form=modal();await expect(form).toBeVisible();
      await expect(form).toContainText('yofc-iot-apps-abplc');
      const remove=waitRpc('uninstallDeploymentPackage');remove.catch(()=>{});
      trace('uninstall-original-abplc-dp');
      await form.locator('button:visible').filter({hasText:/^\s*(Yes|OK|Confirm|Uninstall)\s*$/i}).last().click();
      const response=await remove;
      assert.equal(response.status(),200);assert.ok((await response.text()).startsWith('//OK'));
      report.dispatchStatus=200;
    }
    if(['uninstall-dp','absent-dp'].includes(mode)){
      await expect(name).toHaveCount(0,{timeout:45000});
    }else{
      await expect(name).toBeVisible({timeout:45000});
      await expect(page.getByText(pin.version,{exact:true})).toBeVisible({timeout:45000});
    }
    await shot(mode);
  }else{
    await assets();
    if(mode==='create-driver'){
      await expect(driver()).toHaveCount(0);await button('New Driver').click();
      const form=page.locator('#newDriverModal');await expect(form).toBeVisible();
      report.driverFactories=await form.locator('#formDriverFactory option').evaluateAll(items=>items.map(e=>[e.value,e.textContent]));
      await form.locator('#formDriverFactory').selectOption('etherip.driver.ABPlcDriver');
      await form.locator('#formDriverName').fill(driverName);
      await form.locator('#formDriverDesc').fill('R209 actual CIP loopback peer');
      await form.locator('#formDriverPid').fill(pid);await form.locator('#formDriverPid').press('Tab');
      await expect(form.getByRole('button',{name:'Apply',exact:true})).toBeEnabled();
      trace('create-driver-'+pid);await form.getByRole('button',{name:'Apply',exact:true}).click();
      await expect(form).toBeHidden({timeout:35000});await expect(driver()).toBeVisible();
    }
    if(['create-driver','read-driver','configure-driver','single-driver','multi-driver'].includes(mode)){
      await driver().click();await expect(prop('hostIp')).toBeVisible();
      if(mode==='configure-driver'){
        await prop('hostIp').fill('127.0.0.1');await prop('hostIp').press('Tab');
        await prop('port').fill('44819');await prop('port').press('Tab');
        await apply('configure-original-driver');
      }
      if(['single-driver','multi-driver'].includes(mode)){
        const desired=mode==='single-driver';
        assert.equal(await prop('readSingle','input[type=radio][value=true]').isChecked(),!desired);
        await prop('readSingle','input[type=radio][value='+desired+']').check();
        await prop('writeSingle','input[type=radio][value='+desired+']').check();
        await apply('switch-original-driver-'+(desired?'single':'multi')+'-mode');
      }
      report.groups=await groups();await shot(mode);
    }else if(mode==='create-asset'){
      await driver().click();await expect(asset()).toHaveCount(0);await button('New Asset').click();
      const form=page.locator('#newAssetModal');await expect(form).toBeVisible();
      await form.locator('#formAssetName').fill(assetName);await form.locator('#formAssetDesc').fill('R209 independent CIP peer values');
      await form.locator('#formAssetPid').fill(pid+'-asset');await form.locator('#formAssetPid').press('Tab');
      await expect(form.locator('#formAssetDriverPid')).toHaveValue(driverName);
      trace('create-asset-'+pid+'-asset');await form.getByRole('button',{name:'Apply',exact:true}).click();
      await expect(form).toBeHidden({timeout:35000});await expect(asset()).toBeVisible();await asset().click();
      await expect(button('Upload Channels')).toBeVisible();await shot(mode);
    }else if(['channels','bad-channels','restore-channels'].includes(mode)){
      await asset().click();await expect(button('Upload Channels')).toBeVisible();
      await button('Upload Channels').click();const form=modal();
      await form.locator('input[type=file]').setInputFiles(run+'/control/'+(mode==='bad-channels'?'bad-channels.csv':'channels.csv'));
      await form.getByText('Replace current channels.',{exact:true}).click();
      const pending=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.endsWith('/file/asset'),{timeout:30000});pending.catch(()=>{});
      trace('upload-'+mode+'-original-asset');await form.locator('button:visible').filter({hasText:/^\s*Upload\s*$/i}).click();
      const response=await pending;assert.equal(response.status(),200);report.csvUpload=200;
      await expect(page.getByText('counter209',{exact:true}).first()).toBeVisible();
      await apply('save-'+mode+'-original-asset');
      const pendingDownload=page.waitForEvent('download');await button('Download Channels').click();
      await (await pendingDownload).saveAs(run+'/evidence/'+mode+'-exported.csv');await shot(mode);
    }else if(['baseline-read','reinstalled-read','cold-read'].includes(mode)){
      await asset().click();
      const data=waitRpc('readAllChannels');data.catch(()=>{});
      await page.locator('a:visible').filter({hasText:/^\s*Data\s*$/}).first().click();
      const response=await data;assert.equal(response.status(),200);
      const row=name=>page.locator('tr:visible').filter({hasText:name}).first();
      for(const [name,value] of [['counter209','20901'],['ratio209','209.25'],['enabled209','true']]){
        await expect(row(name)).toContainText('Success');
        await expect(row(name).locator('input[type=text]')).toHaveValue(value);
      }
      await expect(row('original209')).toContainText('209000');
      await expect(row('original209')).toContainText('Success');
      await expect(modal()).toHaveCount(0);
      report.rows=await page.locator('tr:visible').evaluateAll(all=>all.map(row=>({text:row.textContent.trim(),values:Array.from(row.querySelectorAll('input[type=text]'),el=>el.value)})));
      await shot(mode);
    }else if(['guard-driver-delete','delete-asset','delete-driver'].includes(mode)){
      const selected=mode==='delete-asset'?asset():driver();
      await expect(selected).toBeVisible();
      await selected.click();await expect(button('Delete')).toBeEnabled();
      await button('Delete').click();
      const form=modal();await expect(form).toBeVisible();
      report.confirmation=(await form.innerText()).trim();
      if(mode==='guard-driver-delete'){
        await expect(form).toContainText(/asset/i);
        await expect(form.getByRole('button',{name:/^Yes$/i})).toHaveCount(0);
        assert.ok(!report.requests.some(r=>r.method?.startsWith('delete')));
        await shot(mode);
      }else{
        await expect(form).toContainText(/delete/i);
        const deletion=waitRpc('deleteDriverOrAssetConfigurationRecorded');deletion.catch(()=>{});
        trace(mode+'-'+pid+(mode==='delete-asset'?'-asset':''));
        await form.locator('button:visible').filter({hasText:/^\s*(Yes|OK|Confirm|Delete)\s*$/i}).last().click();
        const response=await deletion;assert.equal(response.status(),200);assert.ok((await response.text()).startsWith('//OK'));
        await expect(selected).toHaveCount(0,{timeout:35000});
        await shot(mode);
      }
    }else if(mode==='deleted-cold'){
      await expect(asset()).toHaveCount(0);
      await expect(driver()).toHaveCount(0);
      await shot(mode);
    }else if(mode==='inspect'){
      report.controls=await controls();await shot(mode);
    }else throw new Error('unknown phase');
  }
  report.pass=true;
} catch(error) {
  report.error=String(error.stack??error);
  if(page) await page.screenshot({path:run+'/evidence/'+tag+'-attempt.png'}).catch(()=>{});
  process.exitCode=1;
} finally {
  if(browser)await browser.close();
  relay.close();
  for(const child of children)child.kill();
  const secretFile=run+'/private/gwt-password';
  if(report.error && existsSync(secretFile))report.error=report.error.replaceAll(readFileSync(secretFile,'utf8').trim(),'<redacted>');
  writeFileSync(run+'/evidence/browser-'+tag+'.json',JSON.stringify(report,null,2)+'\n',{flag:'wx',mode:0o600});
}
