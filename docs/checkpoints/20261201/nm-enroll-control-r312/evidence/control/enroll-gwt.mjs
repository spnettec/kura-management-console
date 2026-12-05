import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {createHash, randomBytes, X509Certificate} from 'node:crypto';
import {readFile, writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {connect} from 'node:tls';
import {isIPv4} from 'node:net';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';

const {GWT_GATEWAY: gateway, GWT_WORK: work, GWT_ADDRESS: address, GWT_ENDPOINT: endpoint,
       E2E_ROOT: root, CONSOLE_REPO: repo, CHROME: executablePath} = process.env;
assert.match(gateway, /^yofc-gw-[1-4]$/);
assert.ok(isIPv4(address));
const {chromium, expect} = createRequire(join(repo, 'frontend/react/package.json'))('@playwright/test');
const publicCert = new X509Certificate(await readFile(join(work, 'gwt-https.pem')));
const pin = createHash('sha256').update(publicCert.publicKey.export({type:'spki', format:'der'})).digest('base64');
const scripts = fileURLToPath(new URL('./', import.meta.url));
const evidence = (name, value) => writeFile(join(work, name), value, {flag:'wx', mode:0o600});
let browser;
try {
    // GWT_CONNECT (host:port) is an optional SSH-forwarded path to the same installed Main; the peer certificate must still equal the in-guest certificate.
    const origin = process.env.GWT_CONNECT ? 'https://' + process.env.GWT_CONNECT : 'https://' + address;
    const target = new URL(origin);
    await new Promise((resolve, reject) => {
        const tls = connect({host:target.hostname, port:Number(target.port || 443), rejectUnauthorized:false}, () => {
            const matches = publicCert.raw.equals(tls.getPeerCertificate().raw);
            tls.destroy();
            if (matches) resolve();
            else reject(new Error('HTTPS peer differs from the installed Main'));
        });
        tls.setTimeout(10000, () => tls.destroy(new Error('GWT TLS connection timed out')));
        tls.once('error', reject);
    });
    browser = await chromium.launch({executablePath, args:['--ignore-certificate-errors-spki-list='+pin]});
    const context = await browser.newContext({locale:'en-US', viewport:{width:1440,height:980}});
    await context.route('**/*', route => new URL(route.request().url()).origin === origin
        ? route.continue() : route.abort());
    const page = await context.newPage();
    const button = name => page.getByRole('button', {name, exact:true});
    const label = name => page.getByLabel(name, {exact:true});
    const shot = name => page.screenshot({path:join(work, name+'.png'),fullPage:true});
    await page.goto(origin+'/admin/auth', {waitUntil:'domcontentloaded'});
    // The GWT application renders after the Main's HTTPS front is already answering; wait for the login form instead of a fixed sleep.
    await page.locator('#login-user').waitFor({state:'visible', timeout:180000});
    const password = process.env.GWT_ADMIN_PASSWORD_FILE
        ? (await readFile(process.env.GWT_ADMIN_PASSWORD_FILE,'utf8')).trimEnd() : 'admin';
    await page.locator('#login-user').fill('admin');
    await page.locator('#login-password').fill(password);
    await button('Login').click();
    const settings = page.getByText('Settings',{exact:true}).first();
    const newPassword = page.locator('#newPassword');
    await Promise.race([settings, newPassword].map(field => field.waitFor({state:'visible', timeout:180000}))).catch(async e=>{ await page.screenshot({path: process.env.GWT_WORK + '/login-failure.png', fullPage: true}); console.log('BODY', (await page.locator('body').innerText()).slice(0,1500)); throw e; });
    if (await newPassword.isVisible()) {
        const fresh = 'Gw9!' + randomBytes(24).toString('base64url');
        await evidence('gwt-admin-password',fresh+'\n');
        const old = page.locator('#oldPassword');
        if (await old.isVisible()) await old.fill(password);
        await newPassword.fill(fresh);
        await page.locator('#confirmNewPassword').fill(fresh);
        await page.locator('#passwordChangeModal').getByRole('button',{name:/^ok$/i}).click();
    }
    await settings.click();
    await page.getByText('Remote management',{exact:true}).first().click();
    const saved = label('Saved identity requests');
    await expect(button('Generate key and CSR')).toBeVisible();
    assert.ok(!(await saved.locator('option').allTextContents()).some(name => name.includes(gateway)));
    await label('Gateway identifier').fill(gateway);
    await button('Generate key and CSR').click();
    const csr = label('Certificate signing request (CSR)');
    await expect(csr).toHaveValue(/BEGIN CERTIFICATE REQUEST/, {timeout:20000});
    const requestField = page.locator('input[name="requestId"]');
    const request = await requestField.inputValue();
    assert.match(request, /^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$/);
    await evidence('request-id',request+'\n');
    const downloading = page.waitForEvent('download');
    await button('Download public CSR').click();
    await (await downloading).saveAs(join(work,'gateway.csr'));
    const normalizePem = text => text.replace(/\r\n/g, '\n').trim();
    assert.equal(normalizePem(await readFile(join(work,'gateway.csr'),'utf8')), normalizePem(await csr.inputValue()));
    await shot('gwt-csr');
    execFileSync('bash',[join(scripts,'sign-register.sh')],{stdio:'inherit'});
    const registration = JSON.parse(await readFile(join(work,'registration.json'),'utf8'));
    await expect(requestField).toHaveValue(request);
    await label('Management center HTTPS endpoint').fill(endpoint);
    for (const [name, file] of [
        ['Client certificate chain (PEM, leaf first)', join(work,'leaf.pem')],
        ['Client issuer CA certificates (PEM)', join(root,'pki/client-ca.pem')],
        ['Management center trusted CA certificates (PEM)', join(root,'pki/server-ca.pem')]]) {
        await label('Choose public PEM file for: '+name).setInputFiles(file);
        await expect(label(name)).toHaveValue(/BEGIN CERTIFICATE/);
    }
    await button('Validate and stage certificates').click();
    await expect(page.getByText(/^Certificates validated and staged/)).toBeVisible({timeout:22000});
    execFileSync('bash',[join(scripts,'read-staged.sh')],{stdio:'inherit'});
    await shot('gwt-staged');
    await button('Read agent status').click();
    await expect(page.getByText('Identity not configured; local agent running',{exact:true})).toBeVisible();
    await button('Read binding receipt').click();
    await expect(page.getByText(/^First identity acceptance is authorized/)).toBeVisible();
    await page.getByRole('checkbox',{name:/I confirm applying the selected staged identity/}).check();
    await expect(requestField).toHaveValue(request);
    await button('Apply first identity to agent').click();
    const accepted = page.getByText(/^Identity accepted locally/);
    await expect(accepted).toContainText(request,{timeout:26000});
    await expect(accepted).toContainText(registration.receipt.certificateSha256);
    await evidence('bind.txt',(await accepted.innerText())+'\n');
    execFileSync('python3',['-B',join(scripts,'enrollment_evidence.py'),'binding',work,gateway,
        join(root,'pki/client-ca.pem')],{stdio:'inherit'});
    await shot('gwt-bound');
    await button('Read agent status').click();
    await expect(page.getByText(/^Remote connection disabled; local agent running/)).toBeVisible();
    await page.getByRole('checkbox',{name:/I confirm changing the remote connection switch/}).check();
    await button('Enable remote connection').click();
    const connected = page.getByText(/^Connected to management center/);
    await expect(async () => {
        if (!(await connected.isVisible()) && await button('Read agent status').isEnabled()) {
            await button('Read agent status').click();
        }
        await expect(connected).toBeVisible({timeout:1500});
    }).toPass({timeout:30000});
    await shot('gwt-connected');
} finally {
    if (browser) await browser.close();
}
