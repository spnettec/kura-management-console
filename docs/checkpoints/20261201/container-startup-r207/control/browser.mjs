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
assert.equal(execFileSync('docker',['--context','orbstack','inspect','-f','{{.Id}} {{.State.Status}} {{index .Config.Labels \"org.yofc.kura.fixture\"}} {{json .Mounts}}',guest],{encoding:'utf8'}).trim(),guest+' running r207-container-startup []');
assert.equal(execFileSync('docker',['--context','orbstack','exec',guest,'stat','-c','%d:%i','/'],{encoding:'utf8'}).trim(),'1048696:12970533');
assert.ok(!existsSync(run+'/evidence/browser-'+tag+'.json'));
writeFileSync(run+'/private/browser-'+tag+'.started',JSON.stringify({tag,guest,root:'1048696:12970533'})+'\n',{flag:'wx',mode:0o600});
const mode=tag.replace(/-retry[0-9]+$/, '');
const zh=mode.endsWith('-zh');
const children=new Set();
const relay=createServer(socket=>{
  const child=spawn('docker',['--context','orbstack','exec','-i',guest,'python3','-B','/srv/yofc-r207/relay.py','443'],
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
    if(!method || !/^(getCloud|getConfiguration|getStack|getComponent|update|delete|create|connect|disconnect)/i.test(method))return;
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
  const business=readFileSync(run+'/evidence/business-id','utf8').trim();
  const engine='org.eclipse.kura.container.orchestration.provider.ContainerOrchestrationService';
  async function service(query){
    const search=page.locator('#servicesSearchField');
    await expect(search).toBeVisible({timeout:35000});
    await search.fill(query);
    await search.press('End');
    const rows=page.locator('#servicesMenu a:visible').filter({hasText:query});
    await expect(rows).not.toHaveCount(0,{timeout:15000});
    return rows;
  }
  async function selectEngine(){
    const rows=await service('Container');
    report.engineRows=await rows.allTextContents();
    await rows.filter({hasText:/^\s*Container Orchestration Service\s*$/}).click();
    await expect(field('Container Engine Host URL')).toBeVisible();
  }
  async function apply(action){
    await expect(button('Apply')).toBeEnabled();
    await button('Apply').click();
    const pending=page.waitForResponse(r=>r.request().method()==='POST'&&['updateComponentConfiguration','updateComponentConfigurations'].some(method=>(r.request().postData()??'').includes('|'+method+'|')),{timeout:30000});
    pending.catch(()=>{});
    trace(action);
    await modal().locator('button:visible').filter({hasText:/^(Yes|OK|Apply|Confirm)$/i}).last().click();
    const response=await pending;
    assert.equal(response.status(),200);
    assert.ok((await response.text()).startsWith('//OK'));
    await expect(button('Apply')).toBeDisabled();
  }
  const prop=(name,kind='input[type=text]')=>page.locator('.form-group:visible').filter({has:page.locator('label[title="'+name+'"]')}).locator(kind).first();
  async function selectInstance(){
    const rows=await service('R207 Product Container');
    await rows.click();
    await expect(prop('container.image')).toBeVisible();
  }
  async function editProperty(name,value){
    await prop(name).fill(value);
    await prop(name).press('Tab');
  }
  if(['read-fixed','read-cold','read-disabled','read-reenabled'].includes(mode)){
    await selectInstance();
    report.enabled=await prop('container.enabled','input[type=radio][value=true]').isChecked();
    assert.equal(report.enabled,mode!=='read-disabled');
    assert.equal(await prop('container.image').inputValue(),'yofc-r207-workload');
    assert.equal(await prop('container.env').inputValue(),'R207_ID='+business+',R207_VALUE=20701');
    report.groups=await page.locator('.form-group:visible').evaluateAll(groups=>groups.map(g=>({labels:[...g.querySelectorAll('label')].map(l=>({text:l.textContent.trim(),title:l.title})),fields:[...g.querySelectorAll('input,textarea,select')].map(e=>({tag:e.tagName,type:e.type,value:e.type==='password'?'<redacted>':e.value,checked:e.checked}))})));
    await shot(mode);
  }else if(['disable-only','reenable-only'].includes(mode)){
    await selectInstance();
    const before=mode==='disable-only';
    assert.equal(await prop('container.enabled','input[type=radio][value=true]').isChecked(),before);
    await prop('container.enabled','input[type=radio][value='+(!before)+']').check();
    await apply(mode+'-original-native-container-'+pid);
    await shot(mode);
  }else if(mode==='enable-instance'){
    await selectInstance();
    await editProperty('container.image','yofc-r207-workload');
    await editProperty('container.image.tag','2');
    await editProperty('container.env','R207_ID='+business+',R207_VALUE=20701');
    await editProperty('container.volume','r207-business:/data');
    await editProperty('container.networkMode','host');
    await editProperty('container.ports.internal','');
    await editProperty('container.ports.external','');
    await editProperty('container.gpus','');
    await editProperty('container.memory','32m');
    await editProperty('container.cpus','0.25');
    await editProperty('container.image.download.retries','1');
    await prop('container.enabled','input[type=radio][value=true]').check();
    await apply('enable-original-native-container-'+pid);
    report.controls=await controls();
    await shot('baseline-enabled-ui');
  }else if(mode==='configure-engine'){
    await selectEngine();
    await field('Container Engine Host URL').fill('unix:///run/docker.sock');
    await field('Container Engine Host URL').press('Tab');
    await field('Enabled','input[type=radio][value=true]').check();
    await apply('enable-isolated-container-engine');
    report.controls=await controls();
    await shot('engine-configured');
  }else if(mode==='create-instance'){
    const search=page.locator('#servicesSearchField');
    await expect(search).toBeVisible();
    await search.fill('R207 Product Container');
    await search.press('End');
    await expect(page.locator('#servicesMenu a:visible')).toHaveCount(0);
    await page.locator('#servicesSearchButton').click();
    const form=page.locator('#newFactoryComponentModal');
    await expect(form).toBeVisible();
    const factory='org.eclipse.kura.container.provider.ContainerInstance';
    report.factories=await form.locator('#formFactory option').evaluateAll(o=>o.map(e=>[e.value,e.textContent]));
    await form.locator('#formFactory').selectOption(factory);
    await form.locator('#formName').fill('R207 Product Container');
    await form.locator('#formDesc').fill('R207 actual product startup without test consumer');
    await form.locator('#formPid').fill(pid);
    await form.locator('#formPid').press('Tab');
    const submit=form.locator('button:visible').last();
    await expect(submit).toBeEnabled();
    const response=waitRpc('createFactoryComponentRecorded');
    response.catch(()=>{});
    trace('create-native-container-'+pid);
    await submit.click();
    const reply=await response;
    assert.equal(reply.status(),200);
    assert.ok((await reply.text()).startsWith('//OK'));
    const visible=await service('R207 Product Container');
    await visible.first().click();
    await expect(field('Image name')).toBeVisible();
    report.controls=await controls();
    report.groups=await page.locator('.form-group:visible').evaluateAll(groups=>groups.map(g=>({labels:[...g.querySelectorAll('label')].map(l=>({text:l.textContent.trim(),title:l.title})),fields:[...g.querySelectorAll('input,textarea,select')].map(e=>({tag:e.tagName,type:e.type,value:e.type==='password'?'<redacted>':e.value,checked:e.checked}))})));
    await shot('instance-created');
  }else if(mode==='instance-fields'||mode==='instance-fields-exact'){
    const rows=await service('R207 Product Container');
    report.serviceRows=await rows.allTextContents();
    await rows.first().click();
    await page.waitForTimeout(900);
    report.controls=await controls();
    report.groups=await page.locator('.form-group:visible').evaluateAll(groups=>groups.map(g=>({labels:[...g.querySelectorAll('label')].map(l=>({text:l.textContent.trim(),title:l.title})),fields:[...g.querySelectorAll('input,textarea,select')].map(e=>({tag:e.tagName,type:e.type,value:e.type==='password'?'<redacted>':e.value,checked:e.checked}))})));
    await shot('instance-fields');
  }else if(mode==='inspect'){
    await service('Container');
    report.serviceRows=await page.locator('#servicesMenu a:visible').allTextContents();
    report.controls=await controls();
    await shot('inspect-services');
  }else if(mode==='inspect-engine'||mode==='inspect-engine-fixed'||mode==='engine-fields'){
    await selectEngine();
    report.controls=await controls();
    report.groups=await page.locator('.form-group:visible').evaluateAll(groups=>groups.map(g=>({labels:[...g.querySelectorAll('label')].map(l=>({text:l.textContent.trim(),title:l.title})),fields:[...g.querySelectorAll('input,textarea,select')].map(e=>({tag:e.tagName,type:e.type,value:e.type==='password'?'<redacted>':e.value,checked:e.checked,outer:e.type==='radio'?e.parentElement.outerHTML:undefined}))})));
    await shot(mode);
  }else{
    throw new Error('unknown phase');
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
