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
const origin = 'https://r199-gateway.test';
const proxy = (await readFile(join(privateDir,'proxy-port'),'utf8')).trim();
const get = (name) => readFile(join(privateDir, name), 'utf8').then((value) => value.trim());
let password;
if (phase === 'seed') {
    password = 'R199!' + randomBytes(18).toString('hex') + 'A9';
    await writeFile(join(privateDir, 'gwt-password'), password + '\n', { mode: 0o600, flag: 'wx' });
    await writeFile(join(privateDir, 'backup-passphrase'), randomBytes(26).toString('hex') + '\n', { mode: 0o600, flag: 'wx' });
} else {
    password = await get('gwt-password');
}
const backupPass = await get('backup-passphrase');
const uuid = /[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}/;
const inputOptions = {locale:'en-US',viewport:{width:1440,height:1000},acceptDownloads:true,
    storageState:phase==='cold' ? join(privateDir,'probe-state.json') : undefined};
const browser = await chromium.launch({
    executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    args:['--ignore-certificate-errors-spki-list=' + fingerprint,
        '--proxy-server=http://127.0.0.1:' + proxy, '--proxy-bypass-list=<-loopback>']
});
const context = await browser.newContext(inputOptions);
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
const knownMethods=['createBackup','restoreBackup','getOperation','archiveRecord','getArchive','listArchives',
    'closeAdmission','prepareGeneration','getGenerationOperation','listAdmissions'];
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
    return request.method() === 'POST' && /\/gatewayKey(?:Handoff)?$/.test(new URL(request.url()).pathname)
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


const stateSort=['NOT_ADMITTED','ROOT_ADMISSION_CLOSED','ORIGINAL_ADMISSION_CLOSED','NOT_DISPATCHED','SERVER_NO_DISPATCH','UNKNOWN','SUCCEEDED'];
const closed=['NOT_ADMITTED','ROOT_ADMISSION_CLOSED','ORIGINAL_ADMISSION_CLOSED'];
const writes=['createBackup','restoreBackup','prepareGeneration','closeAdmission','archiveRecord'];
const observedWrites=()=>mutations.map(row=>row.method).filter(method=>writes.includes(method));
const responseTags=body=>stateSort.filter(name=>body.includes(name));

async function readOriginal(id){
    await waitForKeyReads();
    await panel.locator('input.form-control[aria-label="Original operation ID"]').fill(id);
    const [read] = await Promise.all([response('getOperation'),button(panel,'Query this original operation').click()]);
    const body=await read.text();
    assert.equal(read.status(),200);
    assert.ok(body.includes(id));
    assert.deepEqual(responseTags(body),['UNKNOWN']);
    report.readOriginal={id,state:'UNKNOWN'};
}

async function reservations(id){
    await waitForKeyReads();
    const [read]=await Promise.all([response('listAdmissions'),button(panel,'Check original reservations').click()]);
    assert.equal(read.status(),200);
    const body=await read.text();
    assert.ok(body.includes(id) && body.includes('UNKNOWN'));
    const control=button(panel,'Confirm not admitted and close');
    const selector=label(panel,'Original reservation');
    const option=selector.locator('option').filter({hasText:id});
    if(await option.count()===1) await selector.selectOption({label:await option.innerText()});
    await expect(control).toBeDisabled();
    report.closureAvailable=false;
}

async function generationPanel(){
    const access=button(panel,'Read recovery access');
    const heading=panel.getByRole('heading',{name:'Prepare and authorize a key change',exact:true});
    if(!await heading.isVisible()) await access.click();
    await expect(heading).toBeVisible();
    return heading.locator('..');
}

try {
    await open();
    if(phase==='seed'){
        await waitForKeyReads();
        await label(panel,'Backup password').and(page.locator('input.form-control[aria-label]')).fill(backupPass);
        await label(panel,'Confirm backup password').and(page.locator('input.form-control[aria-label]')).fill(backupPass);
        await expect(create).toBeEnabled();
        const [result]=await Promise.all([response('createBackup'),create.click()]);
        const id=await page.evaluate(()=>JSON.parse(localStorage.getItem('yofc.kura.gateway-key.intent.v1')).operationId);
        const raw=await result.text();
        report.original={id,http:result.status(),tags:responseTags(raw)};
        await writeFile(join(evidence,'limit-dispatch.json'),JSON.stringify(report.original,null,2)+'\n',{flag:'wx'});
        assert.match(id,uuid);
        assert.equal(result.status(),200);
        assert.ok(raw.includes(id));
        assert.deepEqual(report.original.tags,['UNKNOWN']);
        await expect(acknowledge).toBeDisabled();
        await expect(pending).toBeEnabled();
        await reservations(id);
        await screenshot('dual-capacity-original-unknown');
        assert.deepEqual(observedWrites(),['createBackup']);
    } else if(phase==='read-original'){
        const id=JSON.parse(await readFile(join(evidence,'limit-dispatch.json'),'utf8')).id;
        await readOriginal(id);
        await reservations(id);
        await screenshot('original-after-root-release');
        assert.deepEqual(observedWrites(),[]);
    } else if(phase==='probe'){
        const section=await generationPanel();
        await button(section,'Read current key fingerprints').click();
        await label(section,'Backup password').fill(backupPass);
        await label(section,'Confirm backup password').fill(backupPass);
        const prepare=button(section,'Prepare new key set');
        await expect(prepare).toBeEnabled();
        await waitForKeyReads();
        const [reply]=await Promise.all([response('prepareGeneration'),prepare.click()]);
        const workflow=await page.evaluate(()=>JSON.parse(localStorage.getItem('yofc.kura.gateway-key-generation.workflow.v1')));
        const id=workflow.preparationId;
        const body=await reply.text();
        report.probe={id,http:reply.status(),tags:responseTags(body)};
        await writeFile(join(evidence,'probe-dispatch.json'),JSON.stringify(report.probe,null,2)+'\n',{flag:'wx'});
        assert.match(id,uuid);
        assert.equal(reply.status(),200);
        assert.ok(body.includes(id));
        assert.deepEqual(report.probe.tags,closed);
        await expect(button(section,'Download encrypted backup')).toBeDisabled();
        await expect(button(section,'Query my original workflow')).toBeEnabled();
        await context.storageState({path:join(privateDir,'probe-state.json')});
        await screenshot('new-generation-closed-original');
        assert.deepEqual(observedWrites(),['prepareGeneration']);
    } else if(phase==='cold'){
        const old=JSON.parse(await readFile(join(evidence,'limit-dispatch.json'),'utf8')).id;
        const probe=JSON.parse(await readFile(join(evidence,'probe-dispatch.json'),'utf8')).id;
        await readOriginal(old);
        await reservations(old);
        const section=await generationPanel();
        await waitForKeyReads();
        const [read]=await Promise.all([response('getGenerationOperation'),button(section,'Query my original workflow').click()]);
        const body=await read.text();
        assert.equal(read.status(),200);
        assert.ok(body.includes(probe));
        assert.deepEqual(responseTags(body),closed);
        report.readProbe={id:probe,state:'NOT_ADMITTED'};
        assert.deepEqual(observedWrites(),[]);
        await screenshot('dual-capacity-cold-originals');
    } else throw new Error('Unsupported phase');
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
