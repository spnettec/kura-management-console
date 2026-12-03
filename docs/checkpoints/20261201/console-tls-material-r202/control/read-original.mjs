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
  const partial=JSON.parse(readFileSync(join(evidence,'browser-progress.json'),'utf8'));
  const saved=JSON.parse(readFileSync(join(pki,'activation-journal.json'),'utf8'));
  const leaf=new X509Certificate(readFileSync(join(pki,'renewal.pem')));
  const reopened=await session(leaf,saved);
  const op=await get(reopened,'tls-activation/'+saved.operationId);
  const status=await get(reopened,'tls-activation');
  assert.equal(op.state,'APPLIED');
  assert.equal(op.observedActive,true);
  assert.equal(status.generation,saved.operationId);
  assert.equal(status.blockingOperationId,null);
  assert.deepEqual(await endpoints(),partial.after);
  const originalButton=btn(reopened,'Read original activation');
  const beforeButton=await originalButton.evaluate(el=>({disabled:el.disabled,text:el.textContent}));
  report.beforeButton=beforeButton;
  await reopened.screenshot({path:join(evidence,'first-recovered-page.png')});
  await expect(originalButton).toBeEnabled({timeout:10000});
  await originalButton.click();
  await expect(reopened.getByText('The original activation has a recorded applied receipt.',{exact:true})).toBeVisible();
  const imported=partial.writes.find(row=>row.path.endsWith('/certificate'));
  const csr=await get(reopened,'server-csr/'+partial.csr);
  const upload=await get(reopened,'server-csr/'+partial.csr+'/imports/'+imported.operationId);
  assert.equal(upload.importOperation.state,'APPLIED');
  assert.deepEqual(report.writes,[]);
  Object.assign(partial,{operation:saved.operationId,state:op.state,importOperation:imported.operationId,
    originalCsrState:csr.state,generationAfter:status.generation,caAfter:status.caFingerprint,
    csrSha256:createHash('sha256').update(readFileSync(join(pki,'renewal.csr'))).digest('hex')});
  writeFileSync(join(evidence,'verified.json'),JSON.stringify(partial,null,2)+'\n',{flag:'wx'});
  Object.assign(report,{originalOperation:saved.operationId,state:op.state,observedActive:op.observedActive,writes:[]});
  await writeFileSync(join(evidence,'recovered-original.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
} finally {
  for (const browser of browsers) await browser.close();
}
