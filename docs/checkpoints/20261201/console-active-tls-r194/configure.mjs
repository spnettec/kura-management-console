import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';

const [workspace, root] = process.argv.slice(2);
const e = join(root, 'evidence');
const p = join(root, 'private');
const { chromium, expect } = createRequire(join(workspace, 'kura-management-console/frontend/react/package.json'))('@playwright/test');
const origin = (await readFile(join(e, 'origin'), 'utf8')).trim();
const credentialPath = join(p, 'credential.json');
const credential = JSON.parse(await readFile(credentialPath, 'utf8'));
const adminPassword = (await readFile(join(p, 'admin-password'), 'utf8')).trim();
const dbPassword = (await readFile(join(p, 'pg.env'), 'utf8')).match(/^POSTGRES_PASSWORD=(.*)$/m)[1];
const admin = 'r194-installer-admin';
const bootstrap = join(e, 'bootstrap-public.pem');
const active = join(p, 'server.pem');
const sha = (bytes, encoding = 'hex') => createHash('sha256').update(bytes).digest(encoding);
function pin(cert) {
    const publicKey = execFileSync('openssl', ['x509', '-in', cert, '-pubkey', '-noout']);
    return sha(execFileSync('openssl', ['pkey', '-pubin', '-outform', 'DER'], { input: publicKey }), 'base64');
}
assert.equal(sha(execFileSync('openssl', ['x509', '-in', bootstrap, '-outform', 'DER'])),
    credential.certificateFingerprint);
const browser = await chromium.launch({
    executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    args: ['--ignore-certificate-errors-spki-list=' + [bootstrap, active].map(pin).join(',')]
});
const context = await browser.newContext({ locale: 'en-US', viewport: { width: 1440, height: 960 } });
const page = await context.newPage();
await page.addInitScript(() => localStorage.setItem('yofc.console.locale', 'en-US'));
const report = { installationId: credential.installationId, bootstrapFingerprint: credential.certificateFingerprint,
    dispatched: [] };
const button = (name) => page.getByRole('button', { name, exact: true });
const label = (name) => page.getByLabel(name, { exact: true });
page.on('request', (request) => {
    const path = new URL(request.url()).pathname;
    if (request.method() !== 'POST') return;
    if (path === '/api/setup/pair') report.dispatched.push({ kind: 'pair', installationId: request.postDataJSON().installationId });
    if (path === '/api/setup/operations') report.dispatched.push({ kind: 'operations', operationId: request.postDataJSON().operationId });
});

async function read(path) {
    return page.evaluate(async (url) => {
        const response = await fetch(url, { credentials: 'same-origin' });
        return { status: response.status, body: await response.json() };
    }, path);
}

try {
    await page.goto(origin + '/setup');
    const status = await read('/api/setup/status');
    assert.equal(status.body.installationId, credential.installationId);
    assert.equal(status.body.configured, false);
    assert.equal((await read('/health/ready')).status, 503);
    await label('Installation credential file (JSON)').setInputFiles(credentialPath);
    await page.getByRole('checkbox', {
        name: 'I checked the browser certificate fingerprint against the trusted installation credential.', exact: true
    }).check();
    await button('Unlock initial setup').click();
    for (const [name, value] of [
        ['Console HTTPS address', origin], ['Agent channel listen address', '0.0.0.0:18444'],
        ['Database host', 'yofc-r194-active-tls-pg'], ['Database port', '5432'],
        ['Database name', 'r194_console'], ['Database account', 'r194_console'],
        ['Database password', dbPassword], ['Organization identifier', 'r194-tenant'],
        ['Administrator account', admin], ['Administrator password (at least 12 bytes)', adminPassword]
    ]) await label(name).fill(value);
    const importMode = page.getByRole('radio', { name: 'Import existing server certificate and key', exact: true });
    await expect(importMode).toBeEnabled({ timeout: 14000 });
    await page.getByText('Import existing server certificate and key', { exact: true }).click();
    await label('Console server certificate file').setInputFiles(active);
    await label('Console server private key file').setInputFiles(join(p, 'server.key'));
    await label('Gateway public CA certificate file').setInputFiles(join(p, 'gateway-issuer.pem'));
    await button('Review this configuration and certificate fingerprints').click();
    await page.getByRole('checkbox', { name: /^I reviewed the console address, certificates and organization account/ }).check();
    const initialize = page.waitForResponse(response => new URL(response.url()).pathname === '/api/setup/operations'
        && response.request().method() === 'POST');
    await button('Initialize the management console').click();
    const response = await initialize;
    report.initializeHttp = response.status();
    assert.ok(response.ok());
    const originalId = report.dispatched.at(-1).operationId;
    await page.goto(origin + '/setup?operationId=' + originalId);
    await expect(page.getByRole('heading', { name: 'Sign in to your workspace', exact: true })).toBeVisible({ timeout: 26000 });
    await label('Username').fill(admin);
    await label('Password').fill(adminPassword);
    await button('Sign in').click();
    const original = page.getByText(/^The original initialization has a completion receipt\./);
    await expect(original).toBeVisible({ timeout: 22000 });
    assert.deepEqual(report.dispatched.map((row) => row.kind), ['pair', 'operations']);
    assert.equal(report.dispatched[0].installationId, credential.installationId);
    const id = report.dispatched[1].operationId;
    const receipt = await read('/api/v1/settings/initial-setup/' + id);
    assert.equal(receipt.status, 200);
    assert.equal(receipt.body.state, 'APPLIED');
    await page.reload();
    await expect(original).toBeVisible();
    assert.equal(report.dispatched.length, 2);
    assert.equal((await read('/health/ready')).status, 200);
    report.receipt = { operationId: id, state: 'APPLIED' };
    report.success = true;
    await page.screenshot({ path: join(e, 'r194-recovered-identity-applied.png'), animations: 'disabled' });
} catch (error) {
    report.success = false;
    report.error = String(error.stack ?? error).replaceAll(adminPassword, '<redacted>')
        .replaceAll(dbPassword, '<redacted>').replaceAll(credential.token, '<redacted>');
    process.exitCode = 1;
} finally {
    await browser.close();
    await writeFile(join(e, 'browser-recovered-setup.json'), JSON.stringify(report, null, 2) + '\n', { flag: 'wx' });
}
console.log(JSON.stringify(report));
