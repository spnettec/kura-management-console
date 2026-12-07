// R391 observer (read-only): while the first gateway's GWT is forwarded on 127.0.0.1:18460, a second browser loads the
// same login page the way enroll-gwt.mjs does and records every request, console message and screenshots, so that a
// login form which does not appear can be read from the outside.
import {createHash, X509Certificate} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {join} from 'node:path';
const {chromium} = createRequire('/Users/heyoulin/iot-kura-develop/git/kura-management-console/frontend/react/package.json')('@playwright/test');
const out = process.argv[2], pem = process.argv[3];
const publicCert = new X509Certificate(await readFile(pem));
const pin = createHash('sha256').update(publicCert.publicKey.export({type:'spki', format:'der'})).digest('base64');
const origin = 'https://127.0.0.1:18460';
const t0 = Date.now(); const ms = () => ((Date.now() - t0) / 1000).toFixed(1) + 's';
const log = (...a) => console.log(ms(), ...a);
const browser = await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', args:['--ignore-certificate-errors-spki-list='+pin]});
const context = await browser.newContext({locale:'en-US', viewport:{width:1440,height:980}});
await context.route('**/*', route => { const u = new URL(route.request().url()); if (u.origin !== origin) log('ABORT cross-origin', u.href.slice(0, 120)); return u.origin === origin ? route.continue() : route.abort(); });
const page = await context.newPage();
page.on('request', r => log('request', r.method(), r.url().slice(0, 110)));
page.on('requestfinished', async r => log('finished', r.url().slice(0, 80), (await r.response()?.status) ?? '', Math.round((await r.sizes()).responseBodySize / 1024) + 'K'));
page.on('requestfailed', r => log('FAILED', r.url().slice(0, 110), r.failure()?.errorText));
page.on('response', r => { if (r.status() >= 400) log('status', r.status(), r.url().slice(0, 110)); });
page.on('console', m => log('console', m.type(), m.text().slice(0, 200)));
page.on('pageerror', e => log('pageerror', String(e).slice(0, 300)));
let resp; try { resp = await page.goto(origin + '/admin/auth', {waitUntil:'domcontentloaded', timeout: 170000}); log('goto', resp?.status()); } catch (e) { log('goto failed', String(e).slice(0, 200)); }
let visible = false;
for (const wait of [20000, 40000, 60000, 60000, 60000]) {
    await page.waitForTimeout(wait);
    visible = await page.locator('#login-user').isVisible().catch(() => false);
    await page.screenshot({path: join(out, 'probe-' + ms().replace('.', '_') + '.png'), fullPage: true});
    log('login-user visible:', visible, 'title:', await page.title().catch(() => '?'));
    if (visible) break;
}
log('html length', (await page.content()).length);
await browser.close();
