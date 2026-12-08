// R398: the center's firewall panel for one gateway, read back in Chinese and in English, after the API-driven
// transactions of center-firewall.py. Login through the real form, pick the language, open the gateway, press the
// panel's read button, wait for the confirmed revision, screenshot the whole page.
import {createRequire} from 'node:module';
import {join} from 'node:path';
const {chromium} = createRequire('/Users/heyoulin/iot-kura-develop/git/kura-management-console/frontend/react/package.json')('@playwright/test');
const [origin, out, user, password, gateway] = process.argv.slice(2);
const browser = await chromium.launch({executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', args: ['--ignore-certificate-errors']});
const context = await browser.newContext({viewport: {width: 1400, height: 1100}});
const page = await context.newPage();
const shot = (name) => page.screenshot({path: join(out, name), fullPage: true});
await page.goto(origin + '/', {waitUntil: 'domcontentloaded'});
await page.locator('input[name="username"]').fill(user); await page.locator('input[name="password"]').fill(password);
await page.locator('button[type="submit"]').click();
await page.getByRole('button', {name: /查询状态|Status/}).first().waitFor({state: 'visible', timeout: 30000});
const buttons = {read: ['读取确认值与原任务（放弃未提交草稿）', 'Read confirmed values and original task (discard unsent draft)'], status: ['查询状态', 'Status']};
for (const [locale, label, names] of [['zh-CN', 'zh', buttons.read], ['en-US', 'en', buttons.read]]) {
  const select = page.locator('select').first(); await select.selectOption(locale); await page.waitForTimeout(600);
  const row = page.locator('tr', {hasText: gateway});
  await row.getByRole('button', {name: locale === 'zh-CN' ? '查询状态' : 'Status'}).click();
  const read = page.getByRole('button', {name: names[locale === 'zh-CN' ? 0 : 1]});
  await read.waitFor({state: 'visible', timeout: 20000}); await read.scrollIntoViewIfNeeded();
  await read.click();
  await page.waitForTimeout(6000);
  await read.scrollIntoViewIfNeeded();
  await shot(`firewall-${label}.png`);
  const section = page.getByRole('region', {name: locale === 'zh-CN' ? '防火墙事务' : 'Firewall transactions'});
  const text = (await section.innerText()).replace(/\s+/g, ' ').slice(0, 600);
  console.log(locale, 'panel text:', text);
}
await browser.close();
