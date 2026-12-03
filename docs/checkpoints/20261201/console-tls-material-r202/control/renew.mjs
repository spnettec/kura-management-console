import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {execFileSync} from 'node:child_process';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve,join} from 'node:path';
import {X509Certificate,createHash} from 'node:crypto';
import {connect} from 'node:tls';

const base=resolve(process.argv[2]);
const evidence=join(base,'evidence');
const pki=join(base,'private');
const origin=readFileSync(join(evidence,'origin'),'utf8').trim();
const httpsPort=Number(new URL(origin).port);
const grpcPort=Number(new URL(readFileSync(join(evidence,'grpc-origin'),'utf8').trim()).port);
const phase=process.argv[3] ?? 'activate';
assert(['activate','missing','mismatch','cold'].includes(phase));
const cold=phase==='cold';
const fixture=JSON.parse(readFileSync(join(evidence,'browser-recovered-setup.json'),'utf8'));
const setupWrites=fixture.dispatched.filter(entry=>entry.kind==='operations');
assert.equal(setupWrites.length,1);
assert.equal(fixture.initializeHttp,200);
const setupId=setupWrites[0].operationId;
const user='r202-installer-admin';
const {chromium,expect}=createRequire(resolve('kura-management-console/frontend/react/package.json'))('@playwright/test');
const oldLeaf=new X509Certificate(readFileSync(join(pki,'server.pem')));
const ca=readFileSync(join(pki,'gateway-issuer.pem'));
const fingerprint=cert=>cert.fingerprint256.replaceAll(':','').toLowerCase();
const openssl=(...args)=>execFileSync('openssl',args,{cwd:pki,stdio:['ignore','pipe','pipe']});
const activationPath='/api/v1/settings/tls-activation';
const journal='yofc.console.tls-activation.v1:'+user;
const report={writes:[]};
const stamp=()=>writeFileSync(join(evidence,phase==='activate'?'browser-progress.json':`browser-${phase}-progress.json`),JSON.stringify(report,null,2)+'\n');

const browsers=[];

async function peer(port) {
  return new Promise((ok,fail)=>{
    const socket=connect({host:'127.0.0.1',port,servername:'localhost',ca,ALPNProtocols:port===grpcPort?['h2']:['http/1.1']});
    socket.setTimeout(5000,()=>socket.destroy(new Error('TLS timeout')));
    socket.once('error',fail);
    socket.once('secureConnect',()=>{
      try {
        assert(socket.authorized);
        const leaf=fingerprint(socket.getPeerX509Certificate());
        if(port===grpcPort) assert.equal(socket.alpnProtocol,'h2');
        socket.destroy();
        ok(leaf);
      } catch (err) {
        socket.destroy();
        fail(err);
      }
    });
  });
}
const endpoints=()=>Promise.all([peer(httpsPort),peer(grpcPort)]);

async function session(leaf, operation) {
  const spki=createHash('sha256').update(leaf.publicKey.export({type:'spki',format:'der'})).digest('base64');
  const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    args:[`--ignore-certificate-errors-spki-list=${spki}`]});
  browsers.push(browser);
  const page=await browser.newPage({locale:'en-US',viewport:{width:1450,height:1050}});
  await page.addInitScript(({key,operation})=>{
    localStorage.setItem('yofc.console.locale','en-US');
    if(operation) localStorage.setItem(key,JSON.stringify(operation));
  },{key:journal,operation});
  page.on('request',req=>{
    const path=new URL(req.url()).pathname;
    if(path.startsWith('/api/v1/settings/')&&['POST','PUT'].includes(req.method())){
      const trace={method:req.method(),path,at:Date.now()};
      if(path===activationPath||path.endsWith('/certificate')) trace.operationId=req.postDataJSON().operationId;
      report.writes.push(trace);
      stamp();
    }
  });
  await page.goto(origin+'/settings',{waitUntil:'domcontentloaded'});
  await page.getByLabel('Username',{exact:true}).fill(user);
  await page.getByLabel('Password',{exact:true}).fill(readFileSync(join(base,'private/admin-password'),'utf8').trim());
  const login=page.waitForResponse(res=>new URL(res.url()).pathname==='/api/v1/auth/login'&&res.request().method()==='POST');
  await btn(page,'Sign in').click();
  assert.equal((await login).status(),200);
  return page;
}
const btn=(page,name)=>page.getByRole('button',{name,exact:true});
const get=async(page,path)=>{
  const observed=await page.evaluate(async path=>{
    const response=await fetch('/api/v1/settings/'+path);
    return {status:response.status,body:await response.json()};
  },path);
  assert.equal(observed.status,200);
  return observed.body;
};
try {
  if (phase==='missing' || phase==='mismatch') {
    const original=JSON.parse(readFileSync(join(evidence,'verified.json'),'utf8'));
    const saved=JSON.parse(readFileSync(join(pki,'activation-journal.json'),'utf8'));
    const leaf=new X509Certificate(readFileSync(join(pki,'renewal.pem')));
    const reopened=await session(leaf);
    const readOriginal=btn(reopened,'Read original activation');
    await expect(readOriginal).toBeEnabled({timeout:15000});
    await expect(reopened.getByText(/^The original outcome is unresolved\./)).toBeVisible();
    await expect(reopened.getByText(/^The current process is using the configuration selected/)).toBeVisible();
    await expect(btn(reopened,'Activate this certificate set')).toBeDisabled();
    await expect(btn(reopened,'Acknowledge and review the next set')).toHaveCount(0);
    const recovered=await reopened.evaluate(key=>JSON.parse(localStorage.getItem(key)),journal);
    assert.deepEqual(recovered,saved);
    await readOriginal.click();
    const op=await get(reopened,'tls-activation/'+original.operation);
    const status=await get(reopened,'tls-activation');
    const csr=await get(reopened,'server-csr/'+original.csr);
    const upload=await get(reopened,'server-csr/'+original.csr+'/imports/'+original.importOperation);
    const setup=await get(reopened,'initial-setup/'+setupId);
    const peers=await endpoints();
    assert.deepEqual(peers,original.after);
    assert.equal(status.healthy,true);
    assert.equal(status.generation,original.operation);
    assert.equal(status.blockingOperationId,original.operation);
    assert.equal(status.caFingerprint,original.caAfter);
    assert.equal(status.activationRequired,false);
    assert.equal(op.operationId,original.operation);
    assert.deepEqual(op.request,saved);
    assert.equal(op.state,'UNKNOWN');
    assert.equal(op.observedActive,true);
    assert.equal(csr.state,original.originalCsrState);
    assert.equal(upload.importOperation.state,'APPLIED');
    assert.equal(setup.state,'APPLIED');
    assert.deepEqual(report.writes,[]);
    Object.assign(report,{fault:phase,cleanBrowserStorage:true,originalOperation:op.operationId,state:op.state,
      observedActive:op.observedActive,activeGeneration:status.generation,blockingOperationId:status.blockingOperationId,
      caFingerprint:status.caFingerprint,healthy:status.healthy,activationDisabled:true,acknowledgmentAbsent:true,peers,
      originalCsr:original.csr,csrState:csr.state,uploadOperation:original.importOperation,uploadState:upload.importOperation.state,
      initialization:setupId,initializationState:setup.state});
    await readOriginal.scrollIntoViewIfNeeded();
    await reopened.screenshot({path:join(evidence,`browser-${phase}.png`)});
    writeFileSync(join(evidence,`browser-${phase}.json`),JSON.stringify(report,null,2)+'\n');
  } else if (cold) {
    const original=JSON.parse(readFileSync(join(evidence,'verified.json'),'utf8'));
    const saved=JSON.parse(readFileSync(join(pki,'activation-journal.json'),'utf8'));
    const leaf=new X509Certificate(readFileSync(join(pki,'renewal.pem')));
    report.after=await endpoints();
    assert.deepEqual(report.after,original.after);
    const reopened=await session(leaf,saved);
    await expect(btn(reopened,'Read original activation')).toBeEnabled();
    await btn(reopened,'Read original activation').click();
    await expect(reopened.getByText('The original activation has a recorded applied receipt.',{exact:true})).toBeVisible();
    const op=await get(reopened,'tls-activation/'+original.operation);
    const status=await get(reopened,'tls-activation');
    const csr=await get(reopened,'server-csr/'+original.csr);
    const uploaded=await get(reopened,'server-csr/'+original.csr+'/imports/'+original.importOperation);
    const setup=await get(reopened,'initial-setup/'+setupId);
    assert.equal(op.state,'APPLIED');
    assert.equal(op.observedActive,true);
    assert.equal(status.generation,original.operation);
    assert.equal(status.caFingerprint,original.caAfter);
    assert.equal(status.activationRequired,false);
    assert.equal(status.blockingOperationId,null);
    assert.equal(csr.state,original.originalCsrState);
    assert.equal(uploaded.importOperation.state,'APPLIED');
    assert.equal(setup.state,'APPLIED');
    assert.deepEqual(report.writes,[]);
    Object.assign(report,{operation:original.operation,state:op.state,observedActive:op.observedActive,
      originalCsr:original.csr,csrState:csr.state,uploadOperation:original.importOperation,uploadState:uploaded.importOperation.state,
      initialization:setupId,initializationState:setup.state,activeGeneration:status.generation,blockingOperationId:status.blockingOperationId,caFingerprint:status.caFingerprint});
    await btn(reopened,'Read original activation').scrollIntoViewIfNeeded();
    await reopened.screenshot({path:join(evidence,'cold-original-activation.png')});
    writeFileSync(join(evidence,'browser-cold.json'),JSON.stringify(report,null,2)+'\n');
  } else {
  report.before=await endpoints();
  assert.deepEqual(report.before,[fingerprint(oldLeaf),fingerprint(oldLeaf)]);

  const page=await session(oldLeaf);
  const setup=await get(page,'initial-setup/'+setupId);
  assert.equal(setup.state,'APPLIED');
  assert.equal(setup.observedConfiguration,true);
  report.initialization={operationId:setupId,state:setup.state,observedConfiguration:setup.observedConfiguration};
  stamp();
  const generate=btn(page,'Generate server CSR');
  await expect(generate).toBeEnabled();
  const before=await get(page,'tls-activation');
  report.generationBefore=before.generation;
  report.caBefore=before.caFingerprint;
  await generate.click();
  const download=page.waitForEvent('download');
  await btn(page,'Download public CSR').click();
  const csr=await download;
  await csr.saveAs(join(pki,'renewal.csr'));
  report.csr=csr.suggestedFilename().match(/^console-([0-9a-f-]{36})\.csr$/)[1];
  stamp();
  openssl('req','-verify','-in','renewal.csr','-noout');
  openssl('x509','-req','-in','renewal.csr','-CA','gateway-issuer.pem','-CAkey','gateway-issuer.key',
    '-CAserial','renewal.srl','-CAcreateserial','-out','renewal.pem','-days','30','-extfile','server.ext','-sha256');
  openssl('verify','-verify_hostname','localhost','-CAfile','gateway-issuer.pem','renewal.pem');
  const leaf=new X509Certificate(readFileSync(join(pki,'renewal.pem')));
  report.newFingerprint=fingerprint(leaf);
  assert.notEqual(report.newFingerprint,report.before[0]);
  await page.getByLabel('Upload signed server certificate',{exact:true}).setInputFiles(join(pki,'renewal.pem'));
  await expect(page.getByText('Signed certificate validated; ready to select',{exact:true})).toBeVisible();
  await page.getByRole('checkbox',{name:/I verified the new certificate fingerprint/}).check();
  await btn(page,'Upload server certificate').click();
  const active=btn(page,'Activate this certificate set');
  const confirm=page.getByRole('checkbox',{name:/I reviewed both fingerprints/});
  await expect(confirm).toBeEnabled();
  const staged=await get(page,'tls-activation');
  assert.equal(staged.pendingTlsFingerprint,report.newFingerprint);
  assert.equal(staged.pendingCaFingerprint,null);
  assert.deepEqual(await endpoints(),report.before);
  report.stagedServesOld=true;

  await expect(active).toBeDisabled();
  await active.scrollIntoViewIfNeeded();
  await page.screenshot({path:join(evidence,'staged.png')});
  await confirm.check();
  await active.click();
  await expect.poll(endpoints,{timeout:25000}).toEqual([report.newFingerprint,report.newFingerprint]);
  report.after=await endpoints();
  const saved=await page.evaluate(key=>JSON.parse(localStorage.getItem(key)),journal);
  const writes=report.writes.filter(row=>row.path===activationPath);
  assert.equal(writes.length,1);
  assert.equal(writes[0].operationId,saved.operationId);
  stamp();
  writeFileSync(join(pki,'activation-journal.json'),JSON.stringify(saved)+'\n',{flag:'wx',mode:0o600});
  const reopened=await session(leaf,saved);
  await expect(btn(reopened,'Read original activation')).toBeEnabled();
  await btn(reopened,'Read original activation').click();
  await expect(reopened.getByText('The original activation has a recorded applied receipt.',{exact:true})).toBeVisible();
  const op=await get(reopened,'tls-activation/'+saved.operationId);
  const status=await get(reopened,'tls-activation');
  assert.equal(op.state,'APPLIED');
  assert.equal(op.observedActive,true);
  assert.equal(op.request.expectedGeneration,before.generation);
  assert.equal(status.caFingerprint,before.caFingerprint);
  assert.equal(status.generation,op.operationId);
  assert.equal(status.activationRequired,false);
  report.operation=op.operationId;
  report.state=op.state;
  const imported=report.writes.find(row=>row.path.endsWith('/certificate'));
  assert.match(imported.operationId,/^[0-9a-f-]{36}$/);
  report.importOperation=imported.operationId;
  const csrReadback=await get(reopened,'server-csr/'+report.csr);
  const importReadback=await get(reopened,'server-csr/'+report.csr+'/imports/'+report.importOperation);
  assert.equal(importReadback.importOperation.state,'APPLIED');
  report.originalCsrState=csrReadback.state;
  report.generationAfter=status.generation;
  report.caAfter=status.caFingerprint;
  report.csrSha256=createHash('sha256').update(readFileSync(join(pki,'renewal.csr'))).digest('hex');
  await btn(reopened,'Read original activation').scrollIntoViewIfNeeded();
  await reopened.screenshot({path:join(evidence,'applied.png')});
  stamp();
  writeFileSync(join(evidence,'verified.json'),JSON.stringify(report,null,2)+'\n');
  }
} finally {
  for(const browser of browsers) await browser.close();
}
