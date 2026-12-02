import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash,randomBytes,X509Certificate} from 'node:crypto';
import {spawn} from 'node:child_process';
import {createServer} from 'node:net';
import {resolve,dirname} from 'node:path';
const s=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const {chromium,expect}=createRequire(resolve(s,'../../kura-management-console/frontend/react/package.json'))('@playwright/test');
const id=readFileSync(s+'/evidence/id','utf8').trim();
const gw='yofc-r158-gw', mode=process.argv[2];
assert.ok(['prepare','read-before','recover'].includes(mode));
const pin=file=>createHash('sha256').update(new X509Certificate(readFileSync(file)).publicKey.export({type:'spki',format:'der'})).digest('base64');
const children=new Set(),servers=[];
const bridge=async port=>{
    const server=createServer(socket=>{
        const child=spawn('docker',['exec','-i',id,'python3','-B','/srv/yofc-r158/relay.py',String(port)],{stdio:['pipe','pipe','ignore']});
        children.add(child);
        child.on('error',()=>socket.destroy());
        child.on('close',()=>{children.delete(child);socket.destroy()});
        child.stdin.on('error',()=>socket.destroy());
        socket.on('error',()=>child.kill()); socket.on('close',()=>child.kill());
        child.stdout.pipe(socket); socket.pipe(child.stdin);
    });
    servers.push(server);
    await new Promise((ok,fail)=>server.once('error',fail).listen(0,'127.0.0.1',ok));
    return 'https://127.0.0.1:'+server.address().port;
};
let browser;
try {
    const phase=mode==='recover'?'successor':'predecessor';
    const main=await bridge(443),recovery=await bridge(9443);
    const pem=s+'/evidence/'+phase+'-https.log';
    browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:[
        '--no-proxy-server','--host-resolver-rules=MAP yofc-main-cold-r158-20261203:9443 '+new URL(recovery).host,'--ignore-certificate-errors-spki-list='+[pin(pem),pin(s+'/evidence/recovery-public.pem')].join(',')]});
    const ctx=await browser.newContext({locale:'en-US',viewport:{width:1360,height:900}});
    const page=await ctx.newPage();
    await page.goto(main+'/admin/auth');
    await page.locator('#login-user').fill('admin');
    const saved=s+'/private/gwt-password';
    const password=mode!=='prepare'&&process.env.R158_ROTATED==='1'?readFileSync(saved,'utf8').trim():'admin';
    await page.locator('#login-password').fill(password);
    await page.getByRole('button',{name:'Login',exact:true}).click();
    const newPass=page.locator('#newPassword'), settings=page.getByText('Settings',{exact:true}).first();
    await Promise.race([newPass,settings].map(f=>f.waitFor({timeout:30000})));
    if(await newPass.isVisible()){
        assert.equal(mode,'prepare');
        const fresh='Gm8!'+randomBytes(24).toString('base64url');
        writeFileSync(saved,fresh+'\n',{mode:0o600,flag:'wx'});
        if(await page.locator('#oldPassword').isVisible()) await page.locator('#oldPassword').fill(password);
        await newPass.fill(fresh); await page.locator('#confirmNewPassword').fill(fresh);
        await page.locator('#passwordChangeModal').getByRole('button',{name:/^ok$/i}).click();
    }
    await settings.click();
    await page.getByText('Remote management',{exact:true}).first().click();
    const field=page.locator('input[name="requestId"]'),csr=page.getByLabel('Certificate signing request (CSR)',{exact:true});
    const list=page.getByLabel('Saved identity requests',{exact:true}).locator('option');
    if(mode==='prepare'){
        assert.ok(!(await list.allTextContents()).some(x=>x.includes(gw)));
        await page.getByLabel('Gateway identifier',{exact:true}).fill(gw);
        await page.getByRole('button',{name:'Generate key and CSR',exact:true}).click();
        await expect(csr).toHaveValue(/BEGIN CERTIFICATE REQUEST/);
        const request=await field.inputValue(); assert.match(request,/^[\da-f-]{36}$/);
        writeFileSync(s+'/evidence/request-id',request+'\n',{flag:'wx'});
        writeFileSync(s+'/evidence/gateway.csr',await csr.inputValue(),{flag:'wx'});
    }else{
        const request=readFileSync(s+'/evidence/request-id','utf8').trim();
        const option=list.filter({hasText:request.slice(0,8)});
        await expect(option).toHaveCount(1);
        const saved=page.getByLabel('Saved identity requests',{exact:true});
        if(await field.inputValue()!==request) await saved.selectOption({label:(await option.textContent()).trim()});
        await expect(saved.locator('option:checked')).toHaveText((await option.textContent()).trim());
        await expect(page.getByLabel('Gateway identifier',{exact:true})).toHaveValue(gw);
        await expect(csr).toHaveValue(readFileSync(s+'/evidence/gateway.csr','utf8'));
    }
    if(mode!=='read-before') await page.screenshot({path:s+'/evidence/'+phase+'-gwt.png',fullPage:true});
    const other=await browser.newContext({locale:'en-US'});const rp=await other.newPage();
    const resp=await rp.goto('https://yofc-main-cold-r158-20261203:9443/');assert.equal(resp.status(),200);
    const body=await rp.locator('body').innerText();assert.ok(body.trim().length>10);
    await rp.screenshot({path:s+'/evidence/'+phase+'-recovery.png',fullPage:true});
    console.log('phase='+phase+' original='+readFileSync(s+'/evidence/request-id','utf8').trim()+' recovery='+resp.status()+' title='+await rp.title());
}finally{
    if(browser)await browser.close();
    for(const server of servers)server.close();
    for(const child of children)child.kill();
}
