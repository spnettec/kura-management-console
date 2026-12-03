import assert from 'node:assert/strict';
import {createHash,randomBytes,randomUUID,X509Certificate} from 'node:crypto';
import {readFileSync, writeFileSync, appendFileSync, existsSync} from 'node:fs';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';

const r=new URL('../',import.meta.url);
const {chromium,expect}=createRequire(new URL('../../../kura-management-console/frontend/react/package.json',import.meta.url))('@playwright/test');
const phase=process.argv[2];
const attempt=process.argv[3]||phase;
assert.match(attempt,/^[a-z][a-z0-9-]*$/);
const rootPath=(name)=>fileURLToPath(new URL(name,r));
const text=(name)=>readFileSync(rootPath(name),'utf8').trim();
const obj=(name)=>JSON.parse(text(name));
const put=(name,value)=>writeFileSync(rootPath(name),value+'\n',{mode:0o600,flag:'wx'});
const report={phase,choices:[],requests:[]};
const note=(event,fields)=>appendFileSync(rootPath('evidence/steps.jsonl'),
    JSON.stringify({phase,event,observedAt:new Date().toISOString(),...fields})+'\n');
const main='https://r192-gateway.test', cold='https://localhost:9443';
const pin=(name)=>createHash('sha256').update(new X509Certificate(text(name)).publicKey.export({type:'spki',format:'der'})).digest('base64');
const fields=['preparationId','verificationId','handoffId','publicationId','startOperationId'];
const idPattern=/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
const key='yofc.kura.gateway-key-generation.workflow.v1';
let password, backupPass, browser, page, recovery, context;
const btn=(where,name)=>where.getByRole('button',{name,exact:true});
const field=(where,name)=>where.getByLabel(name,{exact:true});
const click=(where,name)=>btn(where,name).click();
const h=(name)=>recovery.locator('#handoff-'+name);
const a=(name)=>recovery.locator('#archive-'+name);
const ids=body=>Object.fromEntries(fields.map(name=>[name,body[name]]));
const getWorkflow=()=>page.evaluate(key=>JSON.parse(localStorage.getItem(key)),key);
const track=(method,operation)=>{report.requests.push({method,operation});note(method,{operation});};
const pendingKeys=new Set();
let lastKeyChange=Date.now();
const keyRequest=req=>req.method()==='POST' && /gatewayKey|gatewayRecovery|xsrf/i.test(new URL(req.url()).pathname);
async function awaitQuiet(){
    await expect.poll(()=>pendingKeys.size===0 && Date.now()-lastKeyChange>500,{timeout:60000}).toBe(true);
}
async function logoutSafeShot(target,name){
    await target.screenshot({path:rootPath('evidence/'+name+'.png'),mask:[target.locator('input[type=password],#handoff-token')]});
}
async function openGwt(initial=false){
    await page.goto(main+'/admin/auth',{waitUntil:'domcontentloaded'});
    await page.locator('#login-user').fill('admin');
    await page.locator('#login-password').fill(initial?'admin':password);
    const login=page.waitForResponse(r=>new URL(r.url()).pathname.endsWith('/admin/login/password'));
    await click(page,'Login');
    assert.equal((await login).status(),200);
    if(initial){
        const secret=page.locator('input[autocomplete=new-password]:visible');
        await expect(secret).toHaveCount(2);
        await secret.nth(0).fill(password);
        await secret.nth(1).fill(password);
        const reply=page.waitForResponse(r=>new URL(r.url()).pathname.endsWith('/admin/login/session')&&r.request().method()==='POST');
        await page.locator('.modal:visible').filter({has:secret.first()}).getByRole('button',{name:/^(ok|apply|change password|save)$/i}).click();
        assert.equal((await reply).status(),200);
    }
    await page.getByText('Security',{exact:true}).first().click();
    const panel=page.getByRole('region',{name:'Master-key backup and recovery'});
    const access=btn(panel,'Read recovery access');
    if(!await access.isVisible()) await page.getByText('Master-key backup and recovery',{exact:true}).first().click();
    await expect(access).toBeEnabled();
    await click(panel,'Read recovery access');
    const title=panel.getByRole('heading',{name:'Prepare and authorize a key change',exact:true});
    await expect(title).toBeVisible();
    return title.locator('..');
}
async function prepare(section, name){
    await click(section,'Read current key fingerprints');
    await field(section,'Backup password').fill(backupPass);
    await field(section,'Confirm backup password').fill(backupPass);
    await expect(btn(section,'Prepare new key set')).toBeEnabled();
    await click(section,'Prepare new key set');
    const download=btn(section,'Download encrypted backup');
    await expect(download).toBeEnabled({timeout:40000});
    const pending=page.waitForEvent('download');
    await download.click();
    const archive='private/'+name+'.json';
    await (await pending).saveAs(rootPath(archive));
    assert.equal(obj(archive).format,'yofc-kura-gateway-key-generations-v1');
    await section.locator('input[type=file]').setInputFiles(rootPath(archive));
    await field(section,'Backup decryption password').fill(backupPass);
    await click(section,'Verify uploaded backup');
    await expect(btn(section,'Review publication readiness')).toBeEnabled({timeout:35000});
    const workflow=await getWorkflow();
    assert.equal(obj(archive).operationId,workflow.preparationId);
    return ids(workflow);
}
async function issue(section, expectGrant=true){
    await expect(btn(section,'Review publication readiness')).toBeEnabled();
    await click(section,'Review publication readiness');
    const button=btn(section,'Issue fixed handoff credential');
    await expect(button).toBeEnabled({timeout:30000});
    const planned=ids(await getWorkflow());
    for(const value of Object.values(planned))assert.match(value,idPattern);
    put('private/prepared-handoff-'+planned.handoffId+'.json',JSON.stringify(planned));
    await button.locator('xpath=ancestor::form').getByRole('checkbox').check();
    await awaitQuiet();
    const outcome=page.waitForResponse(response=>{
        const req=response.request();
        return req.method()==='POST' && req.postData()?.includes('|createHandoff|');
    },{timeout:90000});
    track('issue-handoff',planned.handoffId);
    await button.click();
    const response=await outcome;
    assert.equal(response.status(),200);
    assert.equal((await getWorkflow()).issuanceSent,true);
    const get=btn(section,'Read my original handoff credential');
    if(!expectGrant){
        const answer=await response.text();
        assert.ok(answer.startsWith('//OK')||answer.startsWith('//EX'));
        await expect(get).toBeDisabled();
        await expect(btn(section,'Query my original workflow')).toBeEnabled({timeout:35000});
        await expect(section.getByRole('status')).toContainText('The original step was not sent');
        await expect(btn(section,'Create a new request for the unsent step')).toBeEnabled();
        report.refused={ids:planned,observation:await section.getByRole('status').textContent()};
        return {ids:planned};
    }
    await expect(get).toBeEnabled({timeout:90000});
    await get.click();
    const bearer=field(section,'Handoff credential (hidden)');
    await expect(bearer).not.toHaveValue('');
    const token=await bearer.inputValue();
    assert.ok(token.split('.').includes(planned.handoffId));
    return {ids:planned,token};
}
function coldAction(command,perform){
    const pending=recovery.waitForResponse(res=>{
        const req=res.request();
        return new URL(res.url()).pathname==='/api/handoff'&&req.method()==='POST'&&req.postDataJSON()?.command===command;
    },{timeout:30000});
    return perform().then(()=>pending).then(async res=>({http:res.status(),body:await res.json()}));
}
async function queryGrant(entry){
    await recovery.goto(cold+'/handoff',{waitUntil:'domcontentloaded'});
    await recovery.locator('#language').selectOption('en');
    await h('token').fill(entry.token);
    const result=await coldAction('query',()=>h('query').click());
    assert.equal(result.http,200);
    assert.deepEqual(ids(result.body.handoff),entry.ids);
    await expect(h('id')).toHaveText(entry.ids.handoffId);
    assert.equal(result.body.publication.state,'NOT_RECORDED');
    assert.equal(result.body.start.state,'NOT_RECORDED');
    return result.body;
}
async function revoke(entry){
    const live=await queryGrant(entry);
    assert.equal(live.revocationAllowed,true);
    await h('revoke').click();
    await expect(h('confirm-id')).toHaveText(entry.ids.handoffId);
    track('revoke-original',entry.ids.handoffId);
    const result=await coldAction('revoke',()=>h('confirm-accept').click());
    assert.equal(result.http,200);
    assert.equal(result.body.retired,true);
    assert.equal(result.body.handoff.state,'GRANT_REVOKED');
    assert.equal(result.body.publication.state,'NOT_RECORDED');
    assert.equal(result.body.start.state,'NOT_RECORDED');
    await expect(h('publish')).toBeDisabled();
    report.choices.push({ids:entry.ids,retired:result.body.retired});
    note('revocation-confirmed',{operation:entry.ids.handoffId});
}
async function nextGrant(section){
    await click(section,'Query my original workflow');
    const replace=btn(section,'Prepare reissuance of revoked unused authorization');
    await expect(replace).toBeEnabled({timeout:90000});
    const previous=ids(await getWorkflow());
    await replace.click();
    await expect.poll(async ()=>(await getWorkflow())?.handoffId,{timeout:30000}).not.toBe(previous.handoffId);
    const updated=ids(await getWorkflow());
    assert.equal(updated.preparationId,previous.preparationId);
    assert.equal(updated.verificationId,previous.verificationId);
    for(const name of fields.slice(2))assert.notEqual(updated[name],previous[name]);
}

async function newSession(state){
    context=await browser.newContext({locale:'en-US',acceptDownloads:true,viewport:{width:1440,height:1140},storageState:state});
    page=await context.newPage();
    page.on('request',req=>{if(keyRequest(req)){pendingKeys.add(req);lastKeyChange=Date.now();}});
    for(const event of ['requestfinished','requestfailed']){
        page.on(event,req=>{if(pendingKeys.delete(req))lastKeyChange=Date.now();});
    }
    recovery=await context.newPage();
    page.setDefaultTimeout(30000);recovery.setDefaultTimeout(30000);
}

try {
    const first=['fill','rollover'].includes(phase) && !existsSync(rootPath('private/gwt-password'));
    password=first?'R192!'+randomBytes(18).toString('hex')+'A9':text('private/gwt-password');
    backupPass=first?randomBytes(26).toString('hex'):text('private/backup-passphrase');
    if(first){put('private/gwt-password',password);put('private/backup-passphrase',backupPass);}
    browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
        args:['--ignore-certificate-errors-spki-list='+pin('evidence/gwt-https.pem')+','+pin('evidence/recovery.pem'),
              '--proxy-server=http://127.0.0.1:'+text('private/proxy-port'),'--proxy-bypass-list=<-loopback>']});
    const state=phase==='readmit'?obj('private/full-gwt-storage.json'):
        phase==='fill-resume'?obj('private/latest-gwt-storage.json'):undefined;
    await newSession(state);
    if(phase==='rollover'){
        const initialSection=await openGwt(first);
        report.originalPreparation=await prepare(initialSection,'rollover-prepared');
        const prior=await issue(initialSection);
        put('private/first-grant.json',JSON.stringify(prior));
        await revoke(prior);
        const retained=await getWorkflow();
        assert.deepEqual(ids(retained),prior.ids);
        const simulatedClosed=Array.from({length:32},()=>({step:'revokedHandoff',
            ...Object.fromEntries(fields.map(name=>[name,randomUUID()]))}));
        await awaitQuiet();
        await context.close();
        await newSession({cookies:[],origins:[{origin:main,localStorage:[
            {name:key,value:JSON.stringify({...retained,closedAttempts:simulatedClosed})}
        ]}]});
        const section=await openGwt();
        await nextGrant(section);
        const replaced=await getWorkflow();
        assert.equal(replaced.closedAttempts.length,32);
        assert.deepEqual(replaced.closedAttempts.slice(0,-1),simulatedClosed.slice(1));
        assert.deepEqual(replaced.closedAttempts.at(-1),{step:'revokedHandoff',...prior.ids});
        report.browserHistory={seededLocalOnly:32,after:replaced.closedAttempts.length,
            oldGrant:prior.ids.handoffId,newGrant:replaced.handoffId};
        const following=await issue(section);
        assert.equal(following.ids.preparationId,prior.ids.preparationId);
        await revoke(following);
        assert.equal((await queryGrant(prior)).handoff.state,'GRANT_REVOKED');
        assert.equal((await queryGrant(following)).handoff.state,'GRANT_REVOKED');
        await logoutSafeShot(page,'gwt-rollover');
    }else if(['fill','fill-resume'].includes(phase)){
        const section=await openGwt(first);
        if(phase==='fill-resume'){
            const retained=obj('private/first-grant.json');
            const original=await queryGrant(retained);
            assert.equal(original.handoff.state,'GRANT_REVOKED');
            assert.equal(original.retired,true);
            report.choices.push({ids:retained.ids,retired:true});
            report.originalPreparation=ids(await getWorkflow());
            assert.equal(report.originalPreparation.handoffId,retained.ids.handoffId);
            await nextGrant(section);
        }else{
            report.originalPreparation=await prepare(section,'original-prepared');
        }
        for(let count=report.choices.length; count<32; count++){
            const entry=await issue(section);
            assert.equal(entry.ids.preparationId,report.originalPreparation.preparationId);
            if(count===0)put('private/first-grant.json',JSON.stringify(entry));
            put('private/grant-'+count+'.json',JSON.stringify(entry));
            const state=await context.storageState();
            writeFileSync(rootPath('private/latest-gwt-storage.json'),JSON.stringify({cookies:[],origins:state.origins})+'\n',{mode:0o600});
            await revoke(entry);
            await nextGrant(section);
        }
        const planned=ids(await getWorkflow());
        put('evidence/final-capacity-operation.json',JSON.stringify(planned,null,2));
        await issue(section,false);
        const state=await context.storageState();
        put('private/full-gwt-storage.json',JSON.stringify({cookies:[],origins:state.origins}));
        await logoutSafeShot(page,'capacity-refused');
    }else if(phase==='archive'){
        const firstGrant=obj('private/first-grant.json');
        const original=await queryGrant(firstGrant);
        assert.equal(original.handoff.state,'GRANT_REVOKED');
        await a('type-handoff').check();
        await a('reference').fill(firstGrant.ids.handoffId);
        const reviewed=await coldAction('archive-query',()=>a('read').click());
        assert.equal(reviewed.http,200);
        assert.equal(reviewed.body.operationId,firstGrant.ids.handoffId);
        await a('apply').click();
        await expect(a('confirm')).toBeVisible();
        const archived=await coldAction('archive-confirm',()=>a('confirm-accept').click());
        assert.equal(archived.http,200);
        assert.equal(archived.body.state,'ARCHIVE_RECORDED');
        assert.equal(archived.body.operationId,firstGrant.ids.handoffId);
        report.archive={operationId:archived.body.operationId,archiveId:archived.body.archiveId,state:archived.body.state};
        await logoutSafeShot(recovery,'handoff-archive');
    }else if(phase==='adopt-local'){
        const firstGrant=obj('private/first-grant.json');
        const retained=obj('evidence/browser-archive.json').archive;
        await openGwt();
        await awaitQuiet();
        const area=page.getByRole('region',{name:'Master-key backup and recovery'}).locator('.gateway-key-archive');
        const status=area.getByRole('status');
        await field(area,'Record type').selectOption('HANDOFF');
        await field(area,'Original operation ID').fill(firstGrant.ids.handoffId);
        await click(area,'Preview / query original archive');
        await expect(btn(area,'Archive selected record')).toBeEnabled({timeout:30000});
        await expect(area.getByText(new RegExp(retained.archiveId)).first()).toBeVisible();
        await click(area,'Archive selected record');
        const dialog=page.getByRole('dialog');
        await expect(dialog).toContainText(firstGrant.ids.handoffId);
        await awaitQuiet();
        const pending=page.waitForResponse(res=>res.request().method()==='POST' && res.request().postData()?.includes('|archiveRecord|'),{timeout:60000});
        track('adopt-confirmed-original-archive',firstGrant.ids.handoffId);
        await click(dialog,'Confirm archive');
        const result=await pending;
        report.transport={status:result.status(),outcome:(await result.text()).slice(0,4)};
        await expect(status).toHaveText(/^Archive proof is confirmed/,{timeout:30000});
        await expect(area.getByText(new RegExp(retained.archiveId)).first()).toBeVisible();
        report.archive=retained;
        await logoutSafeShot(page,'gwt-archive-original-proof');
    }else if(phase==='readmit'){
        const firstGrant=obj('private/first-grant.json');
        assert.equal(obj('evidence/browser-archive.json').archive.operationId,firstGrant.ids.handoffId);
        const section=await openGwt();
        const refused=obj('evidence/browser-fill.json').refused;
        const full=await getWorkflow();
        assert.deepEqual(ids(full),refused.ids);
        assert.equal(full.closedAttempts.length,32);
        await click(section,'Query my original workflow');
        const replace=btn(section,'Create a new request for the unsent step');
        await expect(replace).toBeEnabled({timeout:90000});
        await awaitQuiet();
        await replace.click();
        await expect.poll(async ()=>(await getWorkflow())?.handoffId,{timeout:90000}).not.toBe(full.handoffId);
        const replacement=await getWorkflow();
        assert.equal(replacement.closedAttempts.length,32);
        assert.equal(replacement.closedAttempts.at(-1).handoffId,full.handoffId);
        assert.deepEqual(replacement.closedAttempts.slice(0,-1),full.closedAttempts.slice(1));
        report.browserHistory={before:full.closedAttempts.length,after:replacement.closedAttempts.length,
            closure:full.handoffId,current:replacement.handoffId};
        const following=await issue(section);
        assert.equal(following.ids.preparationId,refused.ids.preparationId);
        assert.notEqual(following.ids.handoffId,firstGrant.ids.handoffId);
        await revoke(following);
        await logoutSafeShot(recovery,'new-credential-retired');
    }else if(phase==='cold-read'){
        const firstGrant=obj('private/first-grant.json');
        const archived=obj('evidence/browser-archive.json').archive;
        const original=await queryGrant(firstGrant);
        assert.equal(original.handoff.state,'GRANT_REVOKED');
        await a('type-handoff').check();
        await a('reference').fill(firstGrant.ids.handoffId);
        const result=await coldAction('archive-query',()=>a('read').click());
        assert.equal(result.http,200);
        assert.equal(result.body.state,'ARCHIVE_RECORDED');
        assert.equal(result.body.archiveId,archived.archiveId);
        assert.equal(result.body.operationId,firstGrant.ids.handoffId);
        report.archive={archiveId:result.body.archiveId,operationId:result.body.operationId,state:result.body.state};
        await logoutSafeShot(recovery,'post-restart-original-archive');
    }else{
        throw new Error('Unrecognized browser phase');
    }
    report.pass=true;
}catch(error){
    report.pass=false;
    report.failure=String(error).slice(0,1400);
    if(page)await logoutSafeShot(page,phase+'-attempt').catch(()=>{});
    process.exitCode=1;
}finally{
    if(browser)await browser.close();
    put('evidence/browser-'+attempt+'.json',JSON.stringify(report,null,2));
}
