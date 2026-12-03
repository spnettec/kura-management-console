import assert from 'node:assert/strict';
import {createHash,X509Certificate} from 'node:crypto';
import {createRequire} from 'node:module';
import {readFile,writeFile} from 'node:fs/promises';
import {join} from 'node:path';

const [workspace,root]=process.argv.slice(2);
const e=join(root,'evidence'), p=join(root,'private');
const read=async file=>(await readFile(file,'utf8')).trim();
const origin=await read(join(e,'origin'));
const before=JSON.parse(await read(join(e,'browser-prepare.json')));
const attempt=JSON.parse(await read(join(e,'browser-complete.json')));
const requested=attempt.actions.filter(action=>action.kind==='initialize');
assert.equal(requested.length,1);
const [initialization]=requested;
assert.equal(initialization.requestId,before.original.requestId);
assert.equal(initialization.privateKeySent,false);
const password=await read(join(p,'admin-password'));
const pem=new X509Certificate(await read(join(p,'server-leaf.pem')));
const pin=createHash('sha256').update(pem.publicKey.export({type:'spki',format:'der'})).digest('base64');
const {chromium,expect}=createRequire(join(workspace,'kura-management-console/frontend/react/package.json'))('@playwright/test');
const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    args:['--ignore-certificate-errors-spki-list='+pin]});
const context=await browser.newContext({locale:'en-US',viewport:{width:1440,height:1000}});
const page=await context.newPage();
await page.addInitScript(()=>localStorage.setItem('yofc.console.locale','en-US'));
const report={installationId:before.installationId,actions:[]};
page.on('request', req=>{
    if(['POST','PUT','DELETE','PATCH'].includes(req.method())) report.actions.push([req.method(),new URL(req.url()).pathname]);
});
async function api(path) {
    const result=await page.evaluate(async url=>{
        const r=await fetch(url,{credentials:'same-origin'});
        return {status:r.status,body:await r.json()};
    },path);
    assert.equal(result.status,200,path);
    assert.ok(!JSON.stringify(result.body).includes('PRIVATE KEY'),path);
    return result.body;
}
try {
    await page.goto(origin+'/setup?operationId='+initialization.id,{waitUntil:'domcontentloaded'});
    const configured=await api('/api/setup/status');
    assert.equal(configured.configured,true);
    assert.equal(configured.installationId,before.installationId);
    await page.getByLabel('Username',{exact:true}).fill('r193-installer-admin');
    await page.getByLabel('Password',{exact:true}).fill(password);
    const auth=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname==='/api/v1/auth/login');
    await page.getByRole('button',{name:'Sign in',exact:true}).click();
    assert.ok((await auth).ok());
    const session=await api('/api/v1/session');
    assert.equal(session.role,'admin');
    await expect(page.getByText(/^The original initialization has a completion receipt\./)).toBeVisible({timeout:30000});
    const original=await api('/api/v1/settings/initial-setup/'+initialization.id);
    assert.equal(original.state,'APPLIED');
    assert.equal(original.operationId,initialization.id);
    assert.equal(original.observedConfiguration,true);
    const csrPath='/api/v1/settings/server-csr/'+before.original.requestId;
    const csr=await api(csrPath);
    assert.equal(csr.state,'INSTALLED');
    assert.equal(csr.requestId,before.original.requestId);
    assert.equal(csr.installationOperationId,initialization.id);
    assert.equal(csr.certificateFingerprint,before.original.certificateFingerprint);
    assert.equal(csr.csrSha256,before.original.csrSha256);
    const imported=await api(csrPath+'/imports/'+before.original.importId);
    assert.equal(imported.importOperation.operationId,before.original.importId);
    assert.equal(imported.importOperation.state,'APPLIED');
    assert.equal((await api('/health/ready')).status,'ready');
    assert.deepEqual(report.actions,[['POST','/api/v1/auth/login']]);
    report.initialization={operationId:initialization.id,state:original.state,observedConfiguration:true};
    report.csr={requestId:csr.requestId,state:csr.state,installationOperationId:csr.installationOperationId,
        certificateFingerprint:csr.certificateFingerprint,importId:imported.importOperation.operationId,importState:imported.importOperation.state};
    await page.screenshot({path:join(e,'r193-original-csr-initialized.png'),animations:'disabled',mask:[page.locator('input[type=password]')]});
    report.pass=true;
}catch(error){
    report.pass=false;
    report.error=String(error.stack??error).replaceAll(password,'<redacted>');
    process.exitCode=1;
}finally{
    await browser.close();
    await writeFile(join(e,'browser-original-cold.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx',mode:0o600});
}
console.log(JSON.stringify(report));
