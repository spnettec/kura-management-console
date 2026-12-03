import assert from 'node:assert/strict';
import { createHash, randomBytes, X509Certificate } from 'node:crypto';
import { createRequire } from 'node:module';
import { appendFile, readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';

const [phase, attempt = phase] = process.argv.slice(2);
const workspace = process.cwd();
const root = new URL('../',import.meta.url).pathname;
const evidence = join(root, 'evidence');
const privateDir = join(root, 'private');
const { chromium, expect } = createRequire(join(workspace, 'kura-management-console/frontend/react/package.json'))('@playwright/test');
const cert = new X509Certificate(await readFile(join(evidence, 'gwt-https.pem')));
const fingerprint = createHash('sha256').update(cert.publicKey.export({type:'spki', format:'der'})).digest('base64');
const origin = 'https://r195-gateway.test';
const proxy = (await readFile(join(privateDir,'proxy-port'),'utf8')).trim();
const statePath = join(privateDir, 'original-browser-state.json');
const rowsPath = join(evidence, 'dispatches.tsv');
const get = (name) => readFile(join(privateDir, name), 'utf8').then((value) => value.trim());
let password;
if (phase === 'seed') {
    password = 'R195!' + randomBytes(18).toString('hex') + 'A9';
    await writeFile(join(privateDir, 'gwt-password'), password + '\n', { mode: 0o600, flag: 'wx' });
    await writeFile(join(privateDir, 'backup-passphrase'), randomBytes(26).toString('hex') + '\n', { mode: 0o600, flag: 'wx' });
} else {
    password = await get('gwt-password');
}
const backupPass = await get('backup-passphrase');
const uuid = /[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}/;
const inputOptions = { locale:'en-US', viewport:{width:1440, height:1000}, acceptDownloads:true };
const empty = ['seed','limit-read','archive','readmit','cold'].includes(phase);
let storageState;
if (!empty) {
    try { storageState = JSON.parse(await readFile(statePath, 'utf8')); }
    catch (error) { if (error.code !== 'ENOENT') throw error; }
}
const browser = await chromium.launch({
    executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    args:['--ignore-certificate-errors-spki-list=' + fingerprint,
        '--proxy-server=http://127.0.0.1:' + proxy, '--proxy-bypass-list=<-loopback>']
});
const context = await browser.newContext(storageState ? {...inputOptions, storageState} : inputOptions);
const page = await context.newPage();
page.setDefaultTimeout(60000);
const panel = page.getByRole('region', {name:'Master-key backup and recovery'});
const archives = panel.locator('.gateway-key-archive');
const archiveStatus = archives.getByRole('status');
const button = (where, name) => where.getByRole('button', {name, exact:true});
const label = (where, name) => where.getByLabel(name, {exact:true});
const create = button(panel,'Create encrypted backup');
const acknowledge = button(panel,'Acknowledge this result and unlock a new operation');
const pending = button(panel,'Query the pending original operation');
const knownMethods = ['createBackup','restoreBackup','getOperation','archiveRecord','getArchive','listArchives','closeAdmission','prepareGeneration'];
const mutations = [];
const inFlight = new Set();
let lastChange = Date.now();
page.on('request', (request) => {
    if (request.method() === 'POST' && /gatewayKey|gatewayRecovery|xsrf/i.test(new URL(request.url()).pathname)) {
        inFlight.add(request);
        lastChange = Date.now();
    }
});
for (const event of ['requestfinished','requestfailed']) page.on(event, (request) => {
    if (inFlight.delete(request)) lastChange = Date.now();
});
async function waitForKeyReads() {
    await expect.poll(() => inFlight.size === 0 && Date.now() - lastChange > 400, {timeout:30000}).toBe(true);
}
const report = {phase, attempt, mutations};
page.on('request', (request) => {
    if (!rpc(request)) return;
    const fields = request.postData().split('|');
    const method = knownMethods.find((name) => fields.includes(name));
    if (method) mutations.push({method});
});
function rpc(request, method) {
    return request.method() === 'POST' && new URL(request.url()).pathname.endsWith('/gatewayKey')
        && (!method || request.postData()?.includes('|' + method + '|'));
}
function response(method) {
    return page.waitForResponse((result) => rpc(result.request(), method));
}
async function screenshot(name, where = page) {
    await where.screenshot({path:join(evidence, name + '.png'), mask:[page.locator('input[type=password]')]});
}
async function open() {
    await page.goto(origin + '/admin/auth', {waitUntil:'domcontentloaded'});
    await page.locator('#login-user').fill('admin');
    await page.locator('#login-password').fill(phase === 'seed' ? 'admin' : password);
    const login = page.waitForResponse((res) => new URL(res.url()).pathname.endsWith('/admin/login/password'));
    await button(page,'Login').click();
    assert.equal((await login).status(), 200);
    if (phase === 'seed') {
        const newPassword = page.locator('input[autocomplete=new-password]:visible');
        await expect(newPassword).toHaveCount(2);
        await newPassword.nth(0).fill(password);
        await newPassword.nth(1).fill(password);
        const changed = page.waitForResponse((res) => new URL(res.url()).pathname.endsWith('/admin/login/session')
            && res.request().method() === 'POST');
        await page.locator('.modal:visible').filter({has:newPassword.first()})
            .getByRole('button', {name:/^(ok|apply|change password|save)$/i}).click();
        assert.equal((await changed).status(), 200);
    }
    await page.getByText('Security', {exact:true}).first().click();
    if (!(await button(panel,'Read key status').isVisible())) {
        await page.getByText('Master-key backup and recovery', {exact:true}).first().click();
    }
    await expect(panel.getByText('The gateway key is available.', {exact:true})).toBeVisible();
    await expect(archives).toBeVisible();
    const key = await panel.getByText(/^Gateway key fingerprint \(SHA-256\):/).innerText();
    report.keyFingerprint = key.match(/[a-f0-9]{64}/)?.[0];
    assert.ok(report.keyFingerprint);
}

async function original(id) {
    await waitForKeyReads();
    await panel.locator('input.form-control[aria-label="Original operation ID"]').fill(id);
    const [read] = await Promise.all([response('getOperation'),button(panel,'Query this original operation').click()]);
    assert.equal(read.status(),200);
    const raw=await read.text();
    assert.ok(raw.includes(id));
    return ['NOT_DISPATCHED','SERVER_NO_DISPATCH','UNKNOWN','SUCCEEDED'].filter(tag=>raw.includes(tag));
}

async function submit(index, expected) {
    await waitForKeyReads();
    await label(panel,'Backup password').and(page.locator('input.form-control[aria-label]')).fill(backupPass);
    await label(panel,'Confirm backup password').and(page.locator('input.form-control[aria-label]')).fill(backupPass);
    await expect(create).toBeEnabled();
    const [received] = await Promise.all([response('createBackup'),create.click()]);
    const id=await page.evaluate(()=>JSON.parse(localStorage.getItem('yofc.kura.gateway-key.intent.v1')).operationId);
    const raw=await received.text();
    const tags=['NOT_DISPATCHED','SERVER_NO_DISPATCH','UNKNOWN','SUCCEEDED'].filter(tag=>raw.includes(tag));
    await appendFile(rowsPath,[index,id,received.status(),tags.join(',')].join('\t')+'\n');
    assert.match(id,/^[a-f0-9-]{36}$/);
    assert.equal(received.status(),200);
    assert.ok(raw.startsWith('//OK') && raw.includes(id));
    assert.deepEqual(tags,expected);
    await expect(button(panel,'Download encrypted backup').and(page.locator('button.btn-default'))).toBeDisabled();
    if(expected.includes('NOT_DISPATCHED')) {
        await expect(panel.getByText(/^The original step was not sent\./)).toBeVisible();
        await expect(acknowledge).toBeEnabled();
        await acknowledge.click();
    } else {
        await expect(panel.getByText(/^The outcome is unknown\./)).toBeVisible();
        await expect(acknowledge).toBeDisabled();
        await expect(pending).toBeEnabled();
    }
    return id;
}

const parseRows = async () => (await readFile(rowsPath, 'utf8')).trim().split('\n').map(line=>line.split('\t'));
const noDispatch=['NOT_DISPATCHED','SERVER_NO_DISPATCH'];
async function archiveSelection(id) {
    const progress=archives.getByRole('progressbar');
    await expect(progress).toBeHidden();
    await label(archives,'Record type').selectOption('NOT_DISPATCHED');
    await label(archives,'Original operation ID').fill(id);
    await waitForKeyReads();
    const [read]=await Promise.all([response('getArchive'),button(archives,'Preview / query original archive').click()]);
    assert.equal(read.status(),200);
    await expect(progress).toBeHidden();
}
function originals() {
    return {
        create:mutations.filter(row=>row.method==='createBackup').length,
        archive:mutations.filter(row=>row.method==='archiveRecord').length,
    };
}

try {
    await open();
    if (phase==='seed') {
        report.first=await submit(1,noDispatch);
        await context.storageState({path:statePath});
    } else if(phase==='fill') {
        const rows=await parseRows();
        assert.equal(rows.length,1);
        for(let index=2;index<=64;index++) {
            await submit(index,noDispatch);
            if(index%8===0) console.log('confirmed='+index);
        }
        report.blocked=await submit(65,['UNKNOWN']);
        report.blockedRead=await original(report.blocked);
        assert.deepEqual(report.blockedRead,['UNKNOWN']);
        await screenshot('limit-original-unknown');
        await context.storageState({path:statePath});
    } else if(phase==='limit-read') {
        const rows=await parseRows();
        assert.equal(rows.length,65);
        report.blocked=rows[64][1];
        report.blockedRead=await original(report.blocked);
        assert.deepEqual(report.blockedRead,['UNKNOWN']);
        assert.deepEqual(originals(),{create:0,archive:0});
        await screenshot('limit-original-read-only');
    } else if(phase==='archive') {
        const rows=await parseRows();
        assert.equal(rows.length,65);
        const first=rows[0][1];
        await archiveSelection(first);
        await expect(archiveStatus).toHaveText(/^The original local receipt confirms that this request was not dispatched/);
        await button(archives,'Archive selected record').click();
        const dialog=page.getByRole('dialog');
        await expect(dialog).toContainText(first);
        const [stored]=await Promise.all([response('archiveRecord'),button(dialog,'Confirm archive').click()]);
        assert.equal(stored.status(),200);
        await expect(archiveStatus).toHaveText(/^Archive proof is confirmed/);
        const proof=await archives.locator('div.gateway-key-archive-identities:visible').innerText();
        report.archiveId=proof.split('Original archive ID:').at(-1).match(uuid)[0];
        report.archivedOriginal=first;
        await screenshot('proof-after-archive');
        assert.deepEqual(originals(),{create:0,archive:1});
        await context.storageState({path:statePath});
    } else if(phase==='readmit') {
        const rows=await parseRows();
        assert.equal(rows.length,65);
        const title=panel.getByRole('heading',{name:'Prepare and authorize a key change',exact:true});
        if(!await title.isVisible()) await button(panel,'Read recovery access').click();
        await expect(title).toBeVisible();
        const generation=title.locator('..');
        await button(generation,'Read current key fingerprints').click();
        await label(generation,'Backup password').fill(backupPass);
        await label(generation,'Confirm backup password').fill(backupPass);
        const prepare=button(generation,'Prepare new key set');
        await expect(prepare).toBeEnabled();
        await waitForKeyReads();
        const [observed]=await Promise.all([
            page.waitForResponse(result=>result.request().method()==='POST'
                && result.request().postData()?.includes('|prepareGeneration|'),{timeout:30000}),
            prepare.click()
        ]);
        const workflow=await page.evaluate(()=>JSON.parse(localStorage.getItem('yofc.kura.gateway-key-generation.workflow.v1')));
        report.independent=workflow.preparationId;
        const raw=await observed.text();
        const tags=['NOT_DISPATCHED','SERVER_NO_DISPATCH','UNKNOWN','SUCCEEDED'].filter(tag=>raw.includes(tag));
        await appendFile(rowsPath,[66,report.independent,observed.status(),tags.join(',')].join('\t')+'\n');
        assert.equal(observed.status(),200);
        assert.match(report.independent,/^[a-f0-9-]{36}$/);
        assert.ok(raw.includes(report.independent));
        assert.deepEqual(tags,noDispatch);
        assert.ok(!rows.some(row=>row[1]===report.independent));
        await expect(generation.getByRole('status')).toContainText('The original step was not sent');
        await screenshot('independent-generation-receipt');
        assert.deepEqual(originals(),{create:0,archive:0});
    } else if(phase==='cold') {
        const rows=await parseRows();
        assert.equal(rows.length,66);
        const archive=JSON.parse(await readFile(join(evidence,'browser-archive.json'),'utf8'));
        await archiveSelection(rows[0][1]);
        await expect(archiveStatus).toHaveText(/^Archive proof is confirmed/);
        const proof=await archives.locator('div.gateway-key-archive-identities:visible').innerText();
        assert.ok(proof.includes(archive.archiveId));
        report.sameArchive=archive.archiveId;
        for(const index of [0,64]){
            const id=rows[index][1];
            report[id]=await original(id);
            assert.deepEqual(report[id],index===64?['UNKNOWN']:noDispatch);
        }
        await archiveSelection(rows[65][1]);
        await expect(archiveStatus).toHaveText(/^The original local receipt confirms that this request was not dispatched/);
        report[rows[65][1]]=['NOT_DISPATCHED','ARCHIVE_PREVIEW'];
        await archiveSelection(rows[0][1]);
        await expect(archiveStatus).toHaveText(/^Archive proof is confirmed/);
        assert.deepEqual(originals(),{create:0,archive:0});
        await screenshot('originals-cold-read');
    } else throw new Error('Unrecognized phase');
    report.pass=true;
} catch(error) {
    report.pass=false;
    report.failure=String(error.stack??error).replaceAll(password,'<redacted>').replaceAll(backupPass,'<redacted>');
    await screenshot('failure-'+attempt).catch(()=>{});
    process.exitCode=1;
} finally {
    await browser.close();
    await writeFile(join(evidence,'browser-'+attempt+'.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
}
