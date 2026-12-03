import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash, randomBytes, X509Certificate } from 'node:crypto';
import { readFileSync, writeFileSync, appendFileSync, existsSync } from 'node:fs';
import { createRequire } from 'node:module';

const [phase, attempt = phase] = process.argv.slice(2);
const root = new URL('../', import.meta.url);
const link = name => new URL(name, root);
const text = name => readFileSync(link(name), 'utf8').trim();
const data = name => JSON.parse(text(name));
const put = (name, value) => writeFileSync(link(name), JSON.stringify(value, null, 2) + '\n', {mode:0o600,flag:'wx'});
const {chromium,expect} = createRequire(new URL('../../../kura-management-console/frontend/react/package.json', import.meta.url))('@playwright/test');
const workflowKey = 'yofc.kura.gateway-key-generation.workflow.v1';
const origin = 'https://r198-gateway.test';
const pretty = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const passwordFile = 'private/gwt-password';
const passphraseFile = 'private/backup-passphrase';
if (phase === 'seed' && !existsSync(link(passwordFile))) {
    writeFileSync(link(passwordFile),'R198!'+randomBytes(18).toString('hex')+'A9\n',{mode:0o600,flag:'wx'});
    writeFileSync(link(passphraseFile),randomBytes(24).toString('hex')+'\n',{mode:0o600,flag:'wx'});
}
const password = text(passwordFile);
const backup = text(passphraseFile);
const pin = createHash('sha256').update(new X509Certificate(text('evidence/gwt-https.pem'))
    .publicKey.export({type:'spki',format:'der'})).digest('base64');
const browser = await chromium.launch({
    executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    args:['--ignore-certificate-errors-spki-list='+pin,'--proxy-server=http://127.0.0.1:'+text('private/proxy-port'),
        '--proxy-bypass-list=<-loopback>']
});
const button = (scope, name) => scope.getByRole('button',{name,exact:true});
const label = (scope, name) => scope.getByLabel(name,{exact:true});
const report = {phase, calls:[], prepared:[]};
let current;
const writes = ['prepareGeneration','verifyGenerationBackup','createHandoff','closeAdmission','archiveRecord'];
const known = [...writes,'getArchive','getGenerationOperation','listAdmissions','listArchives','getGenerationSource'];
const methods = req => req.method()==='POST'
    && /gatewayKey|gatewayRecovery|xsrf/i.test(new URL(req.url()).pathname);
const rpc = (page, name) => page.waitForResponse(entry => methods(entry.request())
    && entry.request().postData()?.includes('|'+name+'|'),{timeout:120000});
const match = (raw, choices) => choices.filter(tag=>raw.includes(tag));
const success = ['SUCCEEDED','ROOT_ORIGINAL'];
const closed = ['NOT_DISPATCHED','SERVER_NO_DISPATCH'];
const states = [...success,...closed,'NOT_ADMITTED','ROOT_ADMISSION_CLOSED','UNKNOWN'];
const waitQuiet = (pending,last) => expect.poll(()=>pending.size===0 && Date.now()-last.value>380,{timeout:60000}).toBe(true);
const canceled = () => text('evidence/cancellations.jsonl').split('\n').map(JSON.parse);
const rows = () => text('evidence/preparation-dispatches.tsv').split('\n').map(line=>line.split('\t'));
const redact = str => String(str).replaceAll(password,'<redacted>').replaceAll(backup,'<redacted>');

async function image(page, name) {
    await page.screenshot({path:link('evidence/'+name+'.png').pathname,
        mask:[page.locator('input[type=password]')],animations:'disabled'});
}

async function login(page, initial) {
    await page.locator('#login-user').fill('admin');
    await page.locator('#login-password').fill(initial?'admin':password);
    const response=page.waitForResponse(entry=>new URL(entry.url()).pathname.endsWith('/admin/login/password'));
    await button(page,'Login').click();
    assert.equal((await response).status(),200);
    if (initial) {
        const newPass=page.locator('input[autocomplete=new-password]:visible');
        await expect(newPass).toHaveCount(2);
        await newPass.nth(0).fill(password);
        await newPass.nth(1).fill(password);
        const confirm=page.waitForResponse(entry=>new URL(entry.url()).pathname.endsWith('/admin/login/session')
            && entry.request().method()==='POST');
        await page.locator('.modal:visible').filter({has:newPass.first()})
            .getByRole('button',{name:/^(ok|apply|change password|save)$/i}).click();
        assert.equal((await confirm).status(),200);
    }
}

async function open({initial=false, storage}={}) {
    const context=await browser.newContext({locale:'en-US',viewport:{width:1410,height:1070},acceptDownloads:true,
        storageState:storage?link(storage).pathname:undefined});
    const page=await context.newPage();
    page.setDefaultTimeout(75000);
    const pending=new Set();
    const last={value:Date.now()};
    page.on('request',request=>{
        if (!methods(request)) return;
        pending.add(request); last.value=Date.now();
        const method=known.find(name=>request.postData()?.includes('|'+name+'|'));
        if (method) report.calls.push(method);
    });
    for (const event of ['requestfinished','requestfailed']) page.on(event,request=>{
        if (pending.delete(request)) last.value=Date.now();
    });
    current={context,page,quiet:()=>waitQuiet(pending,last)};
    await page.goto(origin+(initial?'/admin/auth':'/admin/console'),{waitUntil:'domcontentloaded'});
    const security=page.getByText('Security',{exact:true}).first();
    await expect(security.or(page.locator('#login-user'))).toBeVisible();
    if (await page.locator('#login-user').isVisible()) await login(page,initial);
    await expect(security).toBeVisible();
    await security.click();
    const panel=page.getByRole('region',{name:'Master-key backup and recovery'});
    const access=button(panel,'Read recovery access');
    if (!(await access.isVisible())) await page.getByText('Master-key backup and recovery',{exact:true}).first().click();
    await expect(access).toBeEnabled();
    await access.click();
    const title=panel.getByRole('heading',{name:'Prepare and authorize a key change',exact:true});
    await expect(title).toBeVisible();
    Object.assign(current,{panel,session:title.locator('..'),archives:panel.locator('.gateway-key-archive')});
    return current;
}

async function prepare(index, expected) {
    const {page,session,quiet,context}=current;
    await button(session,'Read current key fingerprints').click();
    await label(session,'Backup password').fill(backup);
    await label(session,'Confirm backup password').fill(backup);
    const create=button(session,'Prepare new key set');
    await expect(create).toBeEnabled();
    await quiet();
    const incoming=rpc(page,'prepareGeneration');
    await create.click();
    const response=await incoming;
    const id=(await page.evaluate(key=>JSON.parse(localStorage.getItem(key)),workflowKey)).preparationId;
    assert.match(id,pretty);
    // Keep the exact browser UUID even if the response later cannot be classified.
    await context.storageState({path:link('private/attempt-'+index+'.json').pathname});
    if (index===65) await context.storageState({path:link('private/limit-state.json').pathname});
    const raw=await response.text();
    const observed=match(raw,states);
    appendFileSync(link('evidence/preparation-dispatches.tsv'),[index,id,response.status(),observed.join(',')].join('\t')+'\n');
    assert.equal(response.status(),200);
    assert.ok(response.request().postData().includes(id) && raw.includes(id));
    assert.deepEqual(observed,expected);
    if (expected===success) {
        const download=button(session,'Download encrypted backup');
        await expect(download).toBeEnabled();
        report.prepared.push(id);
        if ([1,64,66].includes(index)) {
            const output=page.waitForEvent('download');
            await download.click();
            await (await output).saveAs(link('private/preparation-'+index+'.json').pathname);
            const encrypted=data('private/preparation-'+index+'.json');
            assert.equal(encrypted.operationId,id);
            assert.equal(encrypted.format,'yofc-kura-gateway-key-generations-v1');
            report['encrypted'+index]=createHash('sha256').update(readFileSync(link('private/preparation-'+index+'.json'))).digest('hex');
            await context.storageState({path:link('private/state-'+index+'.json').pathname});
        }
    } else {
        report.limit = id;
        await expect(button(session,'Download encrypted backup')).toBeDisabled();
        await expect(button(session,'Query my original workflow')).toBeEnabled();
        await image(page,'generation-at-limit');
    }
    return id;
}

async function cancel(index,preparation) {
    await current.quiet();
    const id=text('evidence/id');
    const identity=text('evidence/scene.log').match(/^Root ([0-9]+:[0-9]+)$/m)?.[1];
    assert.match(id,/^[0-9a-f]{64}$/);
    assert.match(identity,/^[0-9]+:[0-9]+$/);
    const ownership=execFileSync('docker',['--context','orbstack','inspect','-f',
        '{{index .Config.Labels "org.yofc.kura.fixture"}} {{.HostConfig.NetworkMode}} {{json .Mounts}}',id],
        {encoding:'utf8'}).trim();
    assert.equal(ownership,'r198-generation-history none []');
    const argv=['--context','orbstack','exec','-i',id,'python3','-B','-c',text('control/cancel-original.py'),identity,preparation];
    let output;
    try {
        output=execFileSync('docker',argv,{encoding:'utf8',timeout:120000});
    } catch(error) {
        appendFileSync(link('evidence/cancellation-interrupted.jsonl'),String(error.stdout??''));
        throw new Error('Cancellation stopped after dispatch observation for original '+preparation);
    }
    const [initial, out]=output.trim().split('\n').map(JSON.parse);
    assert.equal(initial.request.preparationId,preparation);
    assert.equal(out.result.operationId,initial.request.operationId);
    assert.equal(out.result.state,'SUCCEEDED');
    appendFileSync(link('evidence/cancellations.jsonl'),JSON.stringify({index,...initial,...out})+'\n');
}

async function generationRead(id, {completed, record}={}) {
    const {page,session,quiet}=current;
    await quiet();
    const pending=rpc(page,'getGenerationOperation');
    await button(session,'Query my original workflow').click();
    const resolved=await pending;
    assert.equal(resolved.status(),200);
    const raw=await resolved.text();
    assert.ok(raw.includes(id));
    const tags=match(raw,states);
    if(completed) {
        assert.deepEqual(tags,success);
        await expect(button(session,'Download encrypted backup')).toBeEnabled();
    } else {
        assert.ok(tags.includes('UNKNOWN') || tags.includes('NOT_DISPATCHED') || tags.includes('ROOT_ADMISSION_CLOSED'));
        await expect(button(session,'Download encrypted backup')).toBeDisabled();
    }
    report[record??id]=tags;
}

async function selectArchive(id) {
    const {archives,page,quiet}=current;
    await expect(archives.getByRole('progressbar')).toBeHidden();
    await label(archives,'Record type').selectOption('GENERATION');
    await label(archives,'Original operation ID').fill(id);
    await quiet();
    const pending=rpc(page,'getArchive');
    await button(archives,'Preview / query original archive').click();
    assert.equal((await pending).status(),200);
    await expect(archives.getByRole('progressbar')).toBeHidden();
}

async function confirmArchive(id) {
    const {archives,page}=current;
    await selectArchive(id);
    await expect(archives.getByRole('status')).toHaveText(/^Confirmed history can be archived/);
    await button(archives,'Archive selected record').click();
    const dialog=page.getByRole('dialog');
    await expect(dialog).toContainText(id);
    const pending=rpc(page,'archiveRecord');
    await button(dialog,'Confirm archive').click();
    assert.equal((await pending).status(),200);
    await expect(archives.getByRole('status')).toHaveText(/^Archive proof is confirmed/);
    const proof=await archives.locator('div.gateway-key-archive-identities:visible').innerText();
    const archiveId=proof.split('Original archive ID:').at(-1).match(/[a-f0-9-]{36}/)?.[0];
    assert.match(archiveId,pretty);
    report.archive={id,archiveId};
    await image(page,'generation-signed-archive');
}

async function closeOriginal(id) {
    const {panel,page,quiet}=current;
    await quiet();
    const pending=rpc(page,'listAdmissions');
    await button(panel,'Check original reservations').click();
    assert.equal((await pending).status(),200);
    const selector=label(panel,'Original reservation');
    const choice=selector.locator('option').filter({hasText:id});
    await expect(choice).toHaveCount(1);
    await selector.selectOption({label:await choice.innerText()});
    const close=button(panel,'Confirm not admitted and close');
    await expect(close).toBeEnabled();
    await close.click();
    const dialog=page.getByRole('dialog');
    await expect(dialog).toContainText(id);
    const action=rpc(page,'closeAdmission');
    await button(dialog,'Confirm not admitted and close').click();
    assert.equal((await action).status(),200);
    await expect(panel.getByText(/^Confirmed not admitted\./)).toBeVisible();
    report.closedReservation=id;
    await image(page,'generation-original-reservation-closed');
}

try {
    const pristine='private/pristine-session.json';
    if (phase==='seed') {
        await open({initial:true});
        await current.context.storageState({path:link(pristine).pathname});
        await cancel(1,await prepare(1,success));
    } else if (phase==='fill') {
        const existing=rows();
        const completed=canceled();
        assert.deepEqual(existing.map(row=>row[1]),completed.map(entry=>entry.request.preparationId));
        for(let index=existing.length+1;index<=64;index++) {
            await open({storage:pristine});
            await cancel(index,await prepare(index,success));
            await current.context.close();
            current=undefined;
            if(index%8===0) console.log('prepared='+index);
        }
    } else if (phase==='limit') {
        assert.equal(rows().length,64);
        await open({storage:pristine});
        await prepare(65,['UNKNOWN']);
    } else if (phase==='close') {
        await open({storage:'private/limit-state.json'});
        const id=rows()[64][1];
        await closeOriginal(id);
        await generationRead(id,{record:'closedOriginalResult'});
        assert.deepEqual(report.closedOriginalResult,closed);
    } else if (phase==='archive') {
        await open({storage:pristine});
        await confirmArchive(rows()[0][1]);
    } else if (phase==='readmit') {
        assert.equal(rows().length,65);
        await open({storage:pristine});
        await cancel(66,await prepare(66,success));
    } else if (phase==='cold') {
        const observed=rows();
        const archived=data('evidence/browser-archive.json').archive;
        await open({storage:'private/state-1.json'});
        await generationRead(observed[0][1],{completed:true});
        await selectArchive(observed[0][1]);
        await expect(current.archives.getByRole('status')).toHaveText(/^Archive proof is confirmed/);
        await expect(current.archives.locator('div.gateway-key-archive-identities:visible')).toContainText(archived.archiveId);
        report.originalArchive=archived;
        await image(current.page,'archived-generation-cold');
        await current.context.close();
        await open({storage:'private/limit-state.json'});
        await generationRead(observed[64][1],{record:'closedOriginalResult'});
        assert.deepEqual(report.closedOriginalResult,closed);
        await current.context.close();
        await open({storage:'private/state-66.json'});
        await generationRead(observed[65][1],{completed:true});
        assert.ok(!report.calls.some(call=>writes.includes(call)));
    } else throw new Error('Unsupported phase');
    report.pass=true;
} catch(error) {
    report.pass=false;
    report.failure=redact(error.stack??error);
    if(current) await image(current.page,'failure-'+attempt).catch(()=>{});
    process.exitCode=1;
} finally {
    await browser.close();
    put('evidence/browser-'+attempt+'.json',report);
}
