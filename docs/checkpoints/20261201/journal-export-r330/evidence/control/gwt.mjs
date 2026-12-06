// GWT web console: log in, open Device > Logs, download the device logs (Kura_Logs.zip), save and inspect it.
import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import { chromium } from '../../../kura-management-console/frontend/react/node_modules/@playwright/test/index.mjs';
const base = new URL('..', import.meta.url).pathname;
const evidence = base + 'evidence';
const [site, phase] = [process.argv[2], process.argv[3] || 'discover'];
const password = (await readFile(base + 'private/fixture-password', 'utf8').catch(() => '')).trim() || 'admin';
const browser = await chromium.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', args: ['--ignore-certificate-errors'] });
const context = await browser.newContext({ locale: 'en-US', viewport: { width: 1440, height: 1000 }, acceptDownloads: true });
const page = await context.newPage();
page.setDefaultTimeout(30000);
const log = (...a) => console.log(...a);
try {
  await page.goto(site, { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(4000);
  if (phase === 'discover') {
    const inputs = await page.locator('input').evaluateAll(els => els.map(e => ({ id: e.id, type: e.type, name: e.name, cls: e.className.slice(0, 60) })));
    log(JSON.stringify({ url: page.url(), inputs }, null, 1));
    await page.screenshot({ path: evidence + '/gwt-discover.png' });
  }
  if (phase === 'login' || phase === 'download') {
    await page.locator('#login-user').fill('admin');
    await page.locator('#login-password').fill(password);
    await page.locator('#login-button').click();
    await page.waitForTimeout(5000);
    log('after login url', page.url());
    await page.screenshot({ path: evidence + '/gwt-after-login.png' });
    if (await page.locator('#newPassword').isVisible().catch(() => false)) {
      const fresh = 'FixtureA9!' + createHash('sha256').update(String(Date.now())).digest('base64url').slice(0, 20);
      if (await page.locator('#oldPassword').isEnabled().catch(() => false)) await page.locator('#oldPassword').fill(password);
      await page.locator('#newPassword').fill(fresh); await page.locator('#confirmNewPassword').fill(fresh);
      const btns = await page.locator('button').evaluateAll(els => els.map(e => ({ id: e.id, text: (e.textContent || '').trim(), visible: e.offsetParent !== null })));
      log('buttons', JSON.stringify(btns.filter(b => b.visible)));
      await page.screenshot({ path: evidence + '/gwt-change-password.png' });
      await writeFile(base + 'private/fixture-password', fresh + '\n');
      const submit = page.locator('button:visible', { hasText: /^OK$/ }).first();
      await submit.click().catch(e => log('submit click failed', e.message.slice(0, 80)));
      await page.waitForTimeout(6000);
      log('after change url', page.url());
      await page.screenshot({ path: evidence + '/gwt-after-change.png' });
    }
    const texts = await page.locator('a, button, [role=menuitem], [role=tab], .gwt-MenuItem, .nav-item, li').evaluateAll(els => els.map(e => (e.textContent || '').trim().slice(0, 30)).filter(t => t && t.length < 31));
    log('visible texts', JSON.stringify([...new Set(texts)].slice(0, 80)));
    const dump = async tag => { const t = await page.locator('a, button, [role=menuitem], [role=tab], .gwt-MenuItem, .nav-item, li, h1, h2, h3, label').evaluateAll(els => els.filter(e => e.offsetParent !== null).map(e => (e.textContent || '').trim().slice(0, 40)).filter(t => t && t.length < 41)); log(tag, JSON.stringify([...new Set(t)].slice(0, 90))); await page.screenshot({ path: evidence + '/gwt-' + tag + '.png' }); };
    await dump('console');
    await page.getByText('Device', { exact: true }).first().click(); await page.waitForTimeout(2500); await dump('device');
    const logs = page.getByText(/^Logs?$/).first();
    await page.getByText('System Logs', { exact: true }).first().click(); await page.waitForTimeout(4000); await dump('system-logs');
    if (phase === 'download') {
      const btns = await page.locator('button:visible, a:visible').evaluateAll(els => els.map(e => ({ tag: e.tagName, text: (e.textContent || '').trim().slice(0, 40), href: e.getAttribute('href') })));
      log('buttons', JSON.stringify(btns.filter(b => /download|save|export|zip|refresh|log/i.test(b.text))));
      const dl = page.locator('button:visible, a:visible', { hasText: /download/i }).first();
      const [download] = await Promise.all([page.waitForEvent('download', { timeout: 90000 }), dl.click()]);
      const name = download.suggestedFilename(); const path = evidence + '/' + name; await download.saveAs(path);
      const bytes = await readFile(path);
      log('DOWNLOAD', name, bytes.length, createHash('sha256').update(bytes).digest('hex'));
      await page.waitForTimeout(2000); await dump('after-download');
    }
  }
} finally { await browser.close(); }
