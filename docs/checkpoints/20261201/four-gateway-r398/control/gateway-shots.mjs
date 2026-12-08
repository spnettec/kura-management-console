// R398: what the management center shows for a release-installed gateway, in Chinese and in English (the panels it
// offers, read-only), after the API readings of center-tasks: login through the real form, open the gateway, screenshot.
import {createRequire} from 'node:module';
import {join} from 'node:path';
const {chromium} = createRequire('/Users/heyoulin/iot-kura-develop/git/kura-management-console/frontend/react/package.json')('@playwright/test');
const [origin, out, user, password, gateway] = process.argv.slice(2);
const browser = await chromium.launch({executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', args: ['--ignore-certificate-errors']});
const context = await browser.newContext({viewport: {width: 1400, height: 1100}});
const page = await context.newPage();
await page.goto(origin + '/', {waitUntil: 'domcontentloaded'});
await page.locator('input[type=password]').waitFor({state: 'visible', timeout: 30000});
await page.locator('input[type=password]').evaluate((pw, value) => { const form = pw.form || pw.closest('form') || document; const user = [...form.querySelectorAll('input')].find(i => i !== pw && ['text','email',''].includes(i.type)); user.value = ''; }, password);
const userField = page.locator('input:not([type=password]):not([type=hidden])').first(); await userField.fill(user); await page.locator('input[type=password]').fill(password);
await page.locator('button[type="submit"]').click();
await page.getByRole('button', {name: /查询状态|Status/}).first().waitFor({state: 'visible', timeout: 30000});
for (const [locale, label, status] of [['zh-CN', 'zh', '查询状态'], ['en-US', 'en', 'Status']]) {
  await page.keyboard.press('Escape'); await page.waitForTimeout(600);
  await page.locator('select').first().selectOption(locale); await page.waitForTimeout(600);
  await page.locator('button.gateway-link', {hasText: gateway}).click();          // the gateway's drawer with its panels
  await page.getByRole('button', {name: /gateway\.status|查询状态|Status/}).last().waitFor({state: 'visible', timeout: 20000}).catch(() => {});
  await page.waitForTimeout(8000);
  const sections = await page.locator('section[aria-label]').evaluateAll(nodes => nodes.map(n => n.getAttribute('aria-label')));
  console.log(locale, 'panels:', JSON.stringify(sections));
  await page.screenshot({path: join(out, `gateway-${label}.png`), fullPage: true});
}
await browser.close();
