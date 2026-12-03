import assert from 'node:assert/strict';
import { readFile, mkdir, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { chromium, expect } from '../../../kura-management-console/frontend/react/node_modules/@playwright/test/index.mjs';

const root=resolve('.management-restart-20261201/docker-stop-review-r204');
const e=root+'/evidence';
const privateDir=root+'/private';
const secret=(await readFile(privateDir+'/admin-password','utf8')).trim();
const spki=(await readFile(e+'/cockpit-spki.txt','utf8')).trim();
const host='https://localhost:19204/yofc-console-setup';
const id=/^[a-f0-9-]{36}$/;
const launch=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    args:['--ignore-certificate-errors-spki-list='+spki]});
const context=await launch.newContext({locale:'en-US',viewport:{width:1440,height:1450},acceptDownloads:true});
const page=await context.newPage();
page.setDefaultTimeout(20000);
const report={phase:process.argv[2]};
try {
    await page.goto(host,{waitUntil:'domcontentloaded'});
    await page.locator('#login-user-input').fill('r204admin');
    await page.locator('#login-password-input').fill(secret);
    await page.locator('#login-button').click();
    await expect(page.getByText('YOFC Console Setup',{exact:true}).last()).toBeVisible({timeout:35000});
    await page.getByRole('button',{name:'Limited access'}).click();
    const dialog=page.getByRole('dialog');
    await dialog.locator('#switch-to-admin-access-password').fill(secret);
    await dialog.getByRole('button',{name:'Authenticate',exact:true}).click();
    await expect(page.getByRole('button',{name:'Administrative access'})).toBeVisible();
    const f=page.frameLocator('iframe.container-frame[src*="yofc-console-setup"]');
    const field=name=>f.locator('#'+name);
    const click=async name=>{await expect(field(name)).toBeEnabled();await field(name).click();};
    const deploymentKey = 'yofc.console.docker-deployment.v1';
    const maintenanceKey = 'yofc.console.docker-maintenance.v1';
    const saved = key => field('mode').evaluate((_, key) => JSON.parse(localStorage.getItem(key) ?? 'null'), key);
    const steps = async (key, target, timeout = 90000) => {
        await expect.poll(async () => (await saved(key))?.step, {timeout}).toBe(target);
        const state = await saved(key);
        assert.match(state.operationId, id);
        return state;
    };
    const snap = tag => page.screenshot({path:e+'/'+tag+'.png'});
    await field('mode').selectOption('docker');
    await click('dockerRefresh');
    await expect(field('dockerImage').locator('option[value=r204-current-arm64]')).toHaveCount(1);
    if (report.phase === 'deploy') {
        for (const name of ['current']) {
            await field('dockerImage').selectOption('r204-'+name+'-arm64');
            await field('dockerArchive').setInputFiles(root+'/artifacts/'+name+'.tar.gz');
            await click('dockerUpload');
            const uploaded=await steps(deploymentKey,'UPLOADED');
            report[name+'ImportOperationId']=uploaded.operationId;
            await click('dockerImport');
            await steps(deploymentKey,'APPLIED');
            await expect(field('dockerImage').locator('option[value=r204-'+name+'-arm64]')).toContainText(/imported|present|loaded|available/i);
        }
        await field('dockerImage').selectOption('r204-current-arm64');
        await field('dockerName').fill('r204center');
        await field('dockerHttp').fill('19443');
        await field('dockerGrpc').fill('19444');
        await click('dockerDeploy');
        const deployed=await steps(deploymentKey,'APPLIED');
        report.deploymentId=deployed.operationId;
        await snap('older-deployed');
    } else if (report.phase === 'credential') {
        await expect(field('container').locator('option')).toHaveCount(1);
        await click('dockerStatus');
        await expect(field('service')).toContainText('Host HTTPS is ready.',{timeout:50000});
        await click('read');
        await expect(field('identity')).toHaveText(id,{timeout:40000});
        const download=page.waitForEvent('download',{timeout:30000});
        await click('download');
        await (await download).saveAs(privateDir+'/credential.json');
        report.installationId=(await field('identity').innerText()).trim();
        const credential=JSON.parse(await readFile(privateDir+'/credential.json','utf8'));
        assert.equal(credential.installationId,report.installationId);
        report.fingerprint=credential.certificateFingerprint;
        assert.match(report.fingerprint,/^[a-f0-9]{64}$/);
    } else if (report.phase === 'freeze') {
        await expect(field('container').locator('option')).toHaveCount(1);
        await click('dockerFreeze');
        const frozen=await steps(maintenanceKey,'FROZEN');
        report.maintenanceOperationId=frozen.operationId;
        report.deploymentId=frozen.deploymentId;
        await snap('original-frozen-before-stop-fault');
    } else if (['stop-timeout','reject-running-review','verify-stopped','resume-reviewed'].includes(report.phase)) {
        const original=JSON.parse(await readFile(e+'/ui-freeze.json','utf8'));
        await expect.poll(async()=>(await saved(maintenanceKey))?.operationId,{timeout:30000}).toBe(original.maintenanceOperationId);
        report.maintenanceOperationId=original.maintenanceOperationId;
        report.deploymentId=original.deploymentId;
        if (report.phase==='stop-timeout') {
            await steps(maintenanceKey,'FROZEN');
            await click('dockerStop');
            await expect.poll(async()=>{
                await click('dockerMaintenanceObserve');
                return await field('dockerMaintenanceResult').innerText();
            },{timeout:65000,intervals:[1000,1500]}).toContain('Maintenance outcome is unverified.');
        } else if (report.phase==='reject-running-review') {
            await click('dockerMaintenanceObserve');
            await expect(field('dockerMaintenanceObserve')).toBeEnabled();
            await expect(field('dockerMaintenanceResult')).toContainText('Maintenance outcome is unverified.');
            await expect(field('dockerVerifyStopped')).toBeEnabled();
            await click('dockerVerifyStopped');
            await expect(field('dockerMaintenanceObserve')).toBeEnabled();
            await expect(field('message')).not.toBeEmpty();
            report.rejectionMessage=await field('message').innerText();
        } else if (report.phase==='verify-stopped') {
            await click('dockerMaintenanceObserve');
            await expect(field('dockerMaintenanceObserve')).toBeEnabled();
            await expect(field('dockerMaintenanceResult')).toContainText('Maintenance outcome is unverified.');
            await expect(field('dockerVerifyStopped')).toBeEnabled();
            await field('dockerVerifyStopped').focus();
            await field('dockerVerifyStopped').press('Enter');
            await steps(maintenanceKey,'STOPPED');
            await expect(field('dockerMaintenanceObserve')).toBeEnabled();
            await expect(field('dockerResume')).toBeEnabled();
            await expect(field('dockerVerifyStopped')).toBeDisabled();
        } else {
            await steps(maintenanceKey,'STOPPED');
            await expect(field('dockerResume')).toBeEnabled();
            await click('dockerResume');
            await steps(maintenanceKey,'COMPLETE',100000);
            await expect(field('dockerMaintenanceObserve')).toBeEnabled();
        }
        await expect(field('dockerMaintenanceObserve')).toBeEnabled();
        if (report.phase==='stop-timeout' || report.phase==='reject-running-review') {
            for (const button of ['dockerFreeze','dockerStop','dockerResume','dockerUpgrade','dockerVerifyStarted']) {
                await expect(field(button)).toBeDisabled();
            }
        }
        const current=await saved(maintenanceKey);
        assert.equal(current.operationId,original.maintenanceOperationId);
        assert.equal(current.deploymentId,original.deploymentId);
        report.savedStep=current.step;
        report.readOnlyObservationEnabled=true;
        report.verifyStopDisabled=await field('dockerVerifyStopped').isDisabled();
        report.resumeDisabled=await field('dockerResume').isDisabled();
        await snap(report.phase);
    } else {
        throw new Error('unknown phase');
    }
    report.pass=true;
} catch (error) {
    report.pass=false;
    report.message=String(error).slice(0,1800);
    await page.screenshot({path:e+'/'+report.phase+'-attempt.png'}).catch(()=>{});
    process.exitCode=1;
} finally {
    await launch.close();
    await writeFile(e+'/ui-'+report.phase+'.json',JSON.stringify(report,null,2)+'\n',{flag:'wx'});
}
