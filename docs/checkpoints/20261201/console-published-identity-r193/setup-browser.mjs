import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {createHash,X509Certificate} from 'node:crypto';
import {createRequire} from 'node:module';
import {readFile,writeFile} from 'node:fs/promises';
import {join} from 'node:path';

const [workspace,root,phase]=process.argv.slice(2);
assert.ok(['prepare','complete'].includes(phase));
const e=join(root,'evidence'), p=join(root,'private');
const read=async path=>(await readFile(path,'utf8')).trim();
const origin=await read(join(e,'origin'));
const bootstrap=await read(join(e,'bootstrap-public.pem'));
const credentialPath=join(p,'credential.json');
const credential=JSON.parse(await read(credentialPath));
const admin='r193-installer-admin';
const adminPassword=await read(join(p,'admin-password'));
const dbPassword=(await read(join(p,'pg.env'))).match(/^POSTGRES_PASSWORD=(.*)$/m)[1];
const signed=join(p,'server-leaf.pem');
const issuer=join(p,'issuer.pem');
const {chromium,expect}=createRequire(join(workspace,'kura-management-console/frontend/react/package.json'))('@playwright/test');
const sha=(v,enc='hex')=>createHash('sha256').update(v).digest(enc);
const pin=pem=>sha(new X509Certificate(pem).publicKey.export({type:'spki',format:'der'}),'base64');
const fingerprint=pem=>sha(new X509Certificate(pem).raw);
assert.equal(fingerprint(bootstrap),credential.certificateFingerprint);
const certs=[bootstrap];
if(phase==='complete') certs.push(await read(signed));
const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    args:['--ignore-certificate-errors-spki-list='+certs.map(pin).join(',')]});
const context=await browser.newContext({locale:'en-US',viewport:{width:1440,height:1000},acceptDownloads:true});
const page=await context.newPage();
await page.addInitScript(()=>localStorage.setItem('yofc.console.locale','en-US'));
const report={phase,installationId:credential.installationId,bootstrapFingerprint:credential.certificateFingerprint,actions:[]};
const button=name=>page.getByRole('button',{name,exact:true});
const label=name=>page.getByLabel(name,{exact:true});
page.on('request',request=>{
    const path=new URL(request.url()).pathname;
    const method=request.method();
    if(!['POST','PUT'].includes(method))return;
    const kind=path==='/api/setup/pair'?'pair':path==='/api/setup/server-csr'?'csr':
        path.endsWith('/certificate')&&path.startsWith('/api/setup/server-csr/')?'import':
        path==='/api/setup/operations'?'initialize':undefined;
    if(!kind)return;
    const payload=request.postDataJSON();
    const row={kind,id:payload.requestId??payload.operationId??payload.installationId};
    if(kind==='initialize') { row.requestId=payload.serverCsrId; row.privateKeySent=!!payload.serverKey; }
    report.actions.push(row);
});
const readApi=path=>page.evaluate(async url=>{
    const response=await fetch(url,{credentials:'same-origin'});
    return {status:response.status,body:await response.json()};
},path);
function response(method,path) {
    return page.waitForResponse(r=>r.request().method()===method && new URL(r.url()).pathname===path,{timeout:45000});
}
async function unlock() {
    await page.goto(origin+'/setup',{waitUntil:'domcontentloaded'});
    const status=await readApi('/api/setup/status');
    assert.equal(status.status,200);
    assert.equal(status.body.installationId,credential.installationId);
    assert.equal(status.body.configured,false);
    assert.equal((await readApi('/health/ready')).status,503);
    await label('Installation credential file (JSON)').setInputFiles(credentialPath);
    await page.getByRole('checkbox',{name:'I checked the browser certificate fingerprint against the trusted installation credential.',exact:true}).check();
    const pair=response('POST','/api/setup/pair');
    await button('Unlock initial setup').click();
    assert.ok((await pair).ok());
    await expect(label('Console HTTPS address')).toBeVisible();
    await label('Console HTTPS address').fill(origin);
}
async function screenshot(name) {
    await page.screenshot({path:join(e,name+'.png'),animations:'disabled',mask:[page.locator('input[type=password]')]});
}
try {
    await unlock();
    const api='/api/setup/server-csr';
    if(phase==='prepare') {
        const created=response('POST',api);
        await button('Generate server CSR').click();
        const replied=await created;
        assert.ok(replied.ok());
        const csr=await replied.json();
        assert.equal(csr.state,'READY');
        assert.equal(csr.origin,origin);
        const download=page.waitForEvent('download');
        await button('Download public CSR').click();
        const file=join(p,'original-server.csr');
        await (await download).saveAs(file);
        assert.equal(sha(await readFile(file)),csr.csrSha256);
        execFileSync('openssl',['req','-verify','-in',file,'-noout'],{stdio:['ignore','pipe','pipe']});
        execFileSync('openssl',['x509','-req','-in',file,'-CA',issuer,'-CAkey',join(p,'issuer.key'),
            '-set_serial','19301','-days','7','-sha256','-extfile',join(p,'server-extensions.cnf'),'-out',signed],
            {stdio:['ignore','pipe','pipe']});
        const imported=response('PUT',api+'/'+csr.requestId+'/certificate');
        await label('Upload signed server certificate').setInputFiles(signed);
        const importResponse=await imported;
        assert.ok(importResponse.ok());
        const result=await importResponse.json();
        assert.equal(result.state,'SIGNED');
        assert.equal(result.importOperation.state,'APPLIED');
        assert.equal(result.certificateFingerprint,fingerprint(await read(signed)));
        assert.deepEqual(report.actions.map(row=>row.kind),['pair','csr','import']);
        report.original={requestId:csr.requestId,csrSha256:csr.csrSha256,importId:result.importOperation.operationId,
            certificateFingerprint:result.certificateFingerprint};
        await expect(page.getByText('Signed certificate validated; ready to select',{exact:true})).toBeVisible();
        await screenshot('r193-signed-before-interruption');
    } else {
        const prior=JSON.parse(await read(join(e,'browser-prepare.json')));
        assert.equal(report.installationId,prior.installationId);
        assert.equal(report.bootstrapFingerprint,prior.bootstrapFingerprint);
        const found=await readApi(api);
        assert.equal(found.status,200);
        assert.equal(found.body.current.requestId,prior.original.requestId);
        assert.equal(found.body.current.state,'SIGNED');
        assert.equal(found.body.current.csrSha256,prior.original.csrSha256);
        assert.equal(found.body.current.certificateFingerprint,prior.original.certificateFingerprint);
        const receipt=await readApi(api+'/'+prior.original.requestId+'/imports/'+prior.original.importId);
        assert.equal(receipt.status,200);
        assert.equal(receipt.body.importOperation.operationId,prior.original.importId);
        assert.equal(receipt.body.importOperation.state,'APPLIED');
        await expect(page.getByText('Signed certificate validated; ready to select',{exact:true})).toBeVisible();
        await expect(page.getByText(prior.original.requestId,{exact:true})).toBeVisible();
        await screenshot('r193-recovered-original-csr');
        for(const [name,value] of [['Console HTTPS address',origin],['Agent channel listen address','0.0.0.0:18444'],
            ['Database host','yofc-r193-published-identity-pg'],['Database port','5432'],['Database name','r193_console'],
            ['Database account','r193_console'],['Database password',dbPassword],['Organization identifier','r193-tenant'],
            ['Administrator account',admin],['Administrator password (at least 12 bytes)',adminPassword]]) await label(name).fill(value);
        await label('Gateway public CA certificate file').setInputFiles(issuer);
        await button('Review this configuration and certificate fingerprints').click();
        await page.getByRole('checkbox',{name:/^I reviewed the console address, certificates and organization account/}).check();
        await button('Initialize the management console').click();
        await expect(page.getByRole('heading',{name:'Sign in to your workspace',exact:true})).toBeVisible({timeout:45000});
        await label('Username').fill(admin);
        await label('Password').fill(adminPassword);
        await button('Sign in').click();
        await expect(page.getByText(/^The original initialization has a completion receipt\./)).toBeVisible({timeout:45000});
        assert.deepEqual(report.actions.map(row=>row.kind),['pair','initialize']);
        const action=report.actions[1];
        assert.equal(action.requestId,prior.original.requestId);
        assert.equal(action.privateKeySent,false);
        const applied=await readApi('/api/v1/settings/initial-setup/'+action.id);
        assert.equal(applied.status,200);
        assert.equal(applied.body.state,'APPLIED');
        assert.equal((await readApi('/health/ready')).status,200);
        report.original=prior.original;
        report.installation={operationId:action.id,state:'APPLIED'};
        await screenshot('r193-original-csr-initialized');
    }
    report.pass=true;
} catch(error) {
    report.pass=false;
    report.error=String(error.stack??error).replaceAll(adminPassword,'<redacted>')
        .replaceAll(dbPassword,'<redacted>').replaceAll(credential.token,'<redacted>');
    process.exitCode=1;
} finally {
    await browser.close();
    await writeFile(join(e,'browser-'+phase+'.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx',mode:0o600});
}
console.log(JSON.stringify(report));
