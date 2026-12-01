import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {execFileSync} from 'node:child_process';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve,join} from 'node:path';
import {X509Certificate,createHash} from 'node:crypto';
import {connect} from 'node:tls';
const base=resolve(process.argv[2]), e=join(base,'evidence'), p=join(base,'private/pki');
const origin='https://localhost:22571', user='r71-admin';
const {chromium,expect}=createRequire(resolve('kura-management-console/frontend/react/package.json'))('@playwright/test');
const oldCert=new X509Certificate(readFileSync(join(p,'server.pem')));
const fingerprint=cert=>cert.fingerprint256.replaceAll(':','').toLowerCase();
const files=path=>join(p,path);
const openssl=(...args)=>execFileSync('openssl',args,{cwd:p,stdio:['ignore','pipe','pipe']});
const ca=readFileSync(files('server-ca.pem'));
async function peer(port) {
 return new Promise((ok,fail)=>{
   const sock=connect({host:'127.0.0.1',port,servername:'localhost',ca,ALPNProtocols:port===22572?['h2']:['http/1.1']});
   sock.setTimeout(5000,()=>sock.destroy(new Error('TLS timeout')));
   sock.once('error',fail);
   sock.once('secureConnect',()=>{try{assert(sock.authorized);const fp=fingerprint(sock.getPeerX509Certificate());sock.destroy();ok(fp);}catch(err){sock.destroy();fail(err);}});
 });
}
const endpoints=()=>Promise.all([peer(22571),peer(22572)]);
const report={before:await endpoints(),writes:[]};
assert.deepEqual(report.before,[fingerprint(oldCert),fingerprint(oldCert)]);
const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
const context=await browser.newContext({ignoreHTTPSErrors:true,locale:'en-US',viewport:{width:1450,height:1050}});
const page=await context.newPage();
await page.addInitScript(()=>localStorage.setItem('yofc.console.locale','en-US'));
const stamp=()=>writeFileSync(join(e,'browser-progress.json'),JSON.stringify(report,null,2)+'\n');
page.on('request',req=>{
 const path=new URL(req.url()).pathname;
 if(path.startsWith('/api/v1/settings/')&&['POST','PUT'].includes(req.method())){
   report.writes.push({method:req.method(),path});stamp();
 }
});
const btn=name=>page.getByRole('button',{name,exact:true});
const get=async path=>{
 const resp=await page.request.get(origin+'/api/v1/settings/'+path);assert.equal(resp.status(),200);return resp.json();
};
try{
 await page.goto(origin+'/settings');await page.getByLabel('Username',{exact:true}).fill(user);
 await page.getByLabel('Password',{exact:true}).fill(readFileSync(join(base,'private/console/admin-password'),'utf8').trim());
 await btn('Sign in').click();
 const generate=btn('Generate server CSR');await expect(generate).toBeEnabled();
 const before=await get('tls-activation');report.generationBefore=before.generation;report.caBefore=before.caFingerprint;
 await generate.click();const download=page.waitForEvent('download');await btn('Download public CSR').click();
 const csr=await download;await csr.saveAs(files('renewal.csr'));
 report.csr=csr.suggestedFilename().match(/^console-([0-9a-f-]{36})\.csr$/)[1];stamp();
 openssl('req','-verify','-in','renewal.csr','-noout');
 openssl('x509','-req','-in','renewal.csr','-CA','server-ca.pem','-CAkey','server-ca.key','-CAcreateserial','-out','renewal.pem','-days','30','-extfile','server.ext','-sha256');
 openssl('verify','-verify_hostname','localhost','-CAfile','server-ca.pem','renewal.pem');
 const cert=new X509Certificate(readFileSync(files('renewal.pem')));
 report.newFingerprint=fingerprint(cert);assert.notEqual(report.newFingerprint,report.before[0]);
 await page.getByLabel('Upload signed server certificate',{exact:true}).setInputFiles(files('renewal.pem'));
 await expect(page.getByText('Signed certificate validated; ready to select',{exact:true})).toBeVisible();
 await page.getByRole('checkbox',{name:/I verified the new certificate fingerprint/}).check();
 await btn('Upload server certificate').click();
 const active=btn('Activate this certificate set');
 const confirm=page.getByRole('checkbox',{name:/I reviewed both fingerprints/});
 await expect(confirm).toBeEnabled();
 const staged=await get('tls-activation');assert.equal(staged.pendingTlsFingerprint,report.newFingerprint);
 assert.equal(staged.pendingCaFingerprint,null);
 assert.deepEqual(await endpoints(),report.before);report.stagedServesOld=true;stamp();
 await expect(active).toBeDisabled();
 await active.scrollIntoViewIfNeeded();await page.screenshot({path:join(e,'staged.png')});
 await confirm.check();await active.click();
 await expect.poll(endpoints,{timeout:25000}).toEqual([report.newFingerprint,report.newFingerprint]);
 report.after=await endpoints();
 await page.reload();await expect(btn('Read original activation')).toBeEnabled();
 await btn('Read original activation').click();
 await expect(page.getByText('The original activation has a recorded applied receipt.',{exact:true})).toBeVisible();
 const saved=await page.evaluate(u=>JSON.parse(localStorage.getItem('yofc.console.tls-activation.v1:'+u)),user);
 const op=await get('tls-activation/'+saved.operationId), status=await get('tls-activation');
 assert.equal(op.state,'APPLIED');assert.equal(op.observedActive,true);assert.equal(op.request.expectedGeneration,before.generation);
 assert.equal(status.caFingerprint,before.caFingerprint);assert.notEqual(status.generation,before.generation);assert.equal(status.activationRequired,false);
 assert.equal(report.writes.filter(x=>x.path==='/api/v1/settings/tls-activation').length,1);
 report.operation=op.operationId;report.state=op.state;report.generationAfter=status.generation;report.caAfter=status.caFingerprint;
 report.csrSha256=createHash('sha256').update(readFileSync(files('renewal.csr'))).digest('hex');
 await btn('Read original activation').scrollIntoViewIfNeeded();await page.screenshot({path:join(e,'applied.png')});
 stamp();writeFileSync(join(e,'verified.json'),JSON.stringify(report,null,2)+'\n');
}finally{await browser.close();}
