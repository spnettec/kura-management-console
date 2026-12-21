// Run from the console repository with CONSOLE_REPO, E2E_ROOT and administrator credentials set.
const { createHash, X509Certificate } = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const { createRequire } = require('node:module');
const { chromium, expect } = createRequire(path.resolve(process.env.CONSOLE_REPO, 'frontend/react/package.json'))('@playwright/test');

async function capture() {
    const { E2E_ROOT, ADMIN_USER, ADMIN_PASSWORD } = process.env;
    const origin = process.env.CONSOLE_ORIGIN || 'https://localhost:18443';
    const cert = new X509Certificate(fs.readFileSync(path.join(E2E_ROOT, 'pki/server.pem')));
    const pin = createHash('sha256').update(cert.publicKey.export({ type: 'spki', format: 'der' })).digest('base64');
    const browser = await chromium.launch({
        channel: 'chrome',
        args: ['--ignore-certificate-errors-spki-list=' + pin],
    });
    try {
        const page = await browser.newPage({viewport: {width: 1440, height: 1200}, locale: 'zh-CN'});
        await page.goto(origin);
        const form = page.locator('form').filter({has: page.locator('input[type=password]')});
        await form.locator('input:not([type=password]):visible').first().fill(ADMIN_USER);
        await form.locator('input[type=password]').fill(ADMIN_PASSWORD);
        await form.locator('button[type=submit]').click();
        for (let n = 1; n <= 4; n++) {
            const row = page.getByRole('row').filter({hasText: 'yofc-gw-' + n});
            await expect(row).toContainText(/在线|online/i);
            await expect(row).toContainText(/已连接|connected/i);
        }
        const file = path.join(E2E_ROOT,'screenshots','four-gateways-verified.png');
        await page.screenshot({path: file, fullPage: true});
        console.log(file);
    } finally {
        await browser.close();
    }
}
capture().catch(error => { console.error(error.message); process.exitCode = 1; });
