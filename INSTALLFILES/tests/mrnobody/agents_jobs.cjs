/* Real Flask/SQLite UI: one selected Agent, immutable retries and no cross-Agent actions. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {spawn} = require('node:child_process');
const {chromium} = require('playwright');
(async () => {
    const command = process.env.MRN_AGENTS_JOBS_COMMAND ? JSON.parse(process.env.MRN_AGENTS_JOBS_COMMAND)
        : [process.env.MRN_TEST_PYTHON || 'python', 'tests/mrnobody/agents_jobs.py'];
    const server = spawn(command[0], [...command.slice(1), '--serve'], {stdio:['ignore','pipe','pipe']});
    let browser, diagnostics = '';
    server.stderr.on('data', data => {diagnostics = (diagnostics + data).slice(-4000);});
    try {
        const url = await new Promise((resolve, reject) => {
            const timer = setTimeout(() => reject(Error('Fixture timeout: ' + diagnostics)), 20000);
            let output = '';
            server.stdout.on('data', data => {output += data; const match = output.match(/AGENTS_JOBS_URL=(http:\/\/127\.0\.0\.1:\d+)/);
                if (match) {clearTimeout(timer); resolve(match[1]);}});
            server.on('exit', code => {clearTimeout(timer); reject(Error('Fixture exited '+code+': '+diagnostics));});
        });
        browser = await chromium.launch({headless:true, executablePath:process.env.MRN_CHROME_PATH});
        const page = await browser.newPage({viewport:{width:1440,height:1050}});
        await page.clock.install();
        const errors = [], writes = [], jobReads = [];
        page.on('pageerror', error => errors.push(String(error)));
        page.on('request', request => {
            if (request.method() !== 'GET') writes.push({url:request.url(), body:request.postDataJSON()});
            if (request.method() === 'GET' && request.url().includes('/admin/jobs')) jobReads.push(request.url());
        });
        await page.goto(url+'/#agents');
        await page.getByRole('button', {name:'View agent alpha', exact:true}).click();
        await page.waitForFunction(() => document.getElementById('jobAgentScope').textContent.includes('alpha'));
        assert.equal(await page.locator('.sidebar-nav a[href="/master/admin"]').count(), 0);
        assert.equal(await page.locator('#masterJobWorkspace').count(), 1);
        assert.equal(await page.locator('#jobAgent').isVisible(), false);
        assert.equal(writes.length, 0);
        await page.locator('#discoverySubnet').fill('10.0.0.0/28');
        await page.getByRole('button', {name:'Refresh agents',exact:true}).click();
        await page.waitForFunction(() => document.querySelector('#masterAgentDetail #masterJobWorkspace'));
        assert.equal(await page.locator('#discoverySubnet').inputValue(), '10.0.0.0/28');
        await page.locator('#jobStart').click();
        await page.waitForFunction(() => document.getElementById('jobList').textContent.includes('Fixed P11 beacons'));
        assert.equal(writes.at(-1).body.agent_id, 'alpha');
        await page.getByRole('button', {name:'View agent beta',exact:true}).click();
        await page.waitForFunction(() => document.getElementById('jobMessage').textContent.includes('Remote queue busy'));
        assert.equal(await page.locator('#jobStart').isDisabled(), true);
        assert.equal(await page.locator('#jobList article').count(), 0);
        await page.getByRole('button', {name:'View agent alpha',exact:true}).click();
        await page.getByRole('button', {name:'Stop this job',exact:true}).waitFor();
        page.once('dialog', dialog => dialog.accept());
        await page.getByRole('button', {name:'Stop this job',exact:true}).click();
        await page.waitForFunction(() => document.getElementById('jobList').textContent.includes('Status: stopped'));

        let release, signalHeld, held = false;
        const gate = new Promise(resolve => {release = resolve;});
        const started = new Promise(resolve => {signalHeld = resolve;});
        await page.route(requestUrl => requestUrl.pathname === '/api/master/admin/jobs' && requestUrl.searchParams.get('agent_id') === 'alpha', async route => {
            if (held) return route.continue();
            held = true;
            const response = await route.fetch();
            signalHeld(); await gate; await route.fulfill({response});
        });
        await page.locator('#jobRefresh').click(); await started;
        await page.getByRole('button', {name:'View agent beta',exact:true}).click();
        await page.waitForFunction(() => document.getElementById('jobAgentScope').textContent.includes('beta') && !document.getElementById('jobRefresh').disabled);
        const delayed = page.waitForResponse(response => response.url().includes('/admin/jobs?agent_id=alpha'));
        release(); await delayed;
        await page.evaluate(() => new Promise(requestAnimationFrame));
        assert.match(await page.locator('#jobAgentScope').textContent(), /beta/);
        assert.equal(await page.locator('#jobList article').count(), 0);
        await page.getByRole('button', {name:'View agent alpha',exact:true}).click();
        await page.waitForFunction(() => document.getElementById('jobAgentScope').textContent.includes('alpha') && !document.getElementById('jobRefresh').disabled);

        let lose = true, initialJob;
        await page.route('**/api/master/admin/phase-jobs', async route => {
            if (!lose) return route.continue();
            lose = false;
            const response = await route.fetch();
            assert.equal(response.status(), 200);
            initialJob = (await response.json()).job;
            return route.abort();
        });
        await page.locator('#discoverySubnet').fill('10.0.0.0/28');
        page.once('dialog', dialog => dialog.accept());
        await page.locator('#discoveryStart').click();
        await page.waitForFunction(() => document.getElementById('discoveryStart').textContent.includes('Retry') && !document.getElementById('discoveryStart').disabled);
        await page.reload();
        await page.waitForFunction(() => document.getElementById('discoveryStart').textContent.includes('Retry') && !document.getElementById('discoveryStart').disabled);
        assert.equal(await page.locator('#discoverySubnet').inputValue(), '10.0.0.0/28');
        await page.getByRole('button', {name:'View agent beta',exact:true}).click();
        await page.waitForFunction(() => document.getElementById('jobMessage').textContent.includes('Open that Agent to retry'));
        assert.equal(await page.locator('#discoveryStart').isDisabled(), true);
        assert.equal(await page.locator('#jobStart').isDisabled(), true);
        const before = writes.length;
        await page.locator('#discoveryStart').evaluate(button => button.click());
        assert.equal(writes.length, before);
        await page.getByRole('button', {name:'View agent alpha',exact:true}).click();
        await page.waitForFunction(() => !document.getElementById('discoveryStart').disabled);
        await page.locator('#discoveryStart').click();
        await page.waitForFunction(() => document.getElementById('discoveryStart').textContent === 'Start P01 Discovery job');
        const starts = writes.filter(item => item.url.endsWith('/phase-jobs'));
        assert.equal(starts.length, 2);
        assert.deepEqual(starts[0].body, starts[1].body);
        const history = await (await page.request.get(url+'/api/master/admin/jobs?agent_id=alpha')).json();
        assert.equal(history.jobs.length, 2);
        assert.equal(history.jobs[0].job_id, initialJob.job_id);
        for (const width of [1440,768,390]) {
            await page.setViewportSize({width,height:1050});
            assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth+1), false);
        }
        if (process.env.MRN_UI_ARTIFACTS) {
            fs.mkdirSync(process.env.MRN_UI_ARTIFACTS, {recursive:true});
            await page.screenshot({path:path.join(process.env.MRN_UI_ARTIFACTS,'agents-remote-jobs-390.png'),fullPage:true});
        }
        await page.getByRole('button', {name:'View agent offline',exact:true}).click();
        await page.waitForFunction(() => document.getElementById('jobAgentScope').textContent.includes('offline'));
        assert.equal(await page.locator('#jobStart').isDisabled(), true);
        await page.locator('[data-page="system"]').click();
        const readsBefore = jobReads.length;
        await page.clock.fastForward(10000);
        assert.equal(jobReads.length, readsBefore);
        await page.locator('[data-page="agents"]').click();
        await page.getByRole('button', {name:'Back to agents',exact:true}).click();
        assert.equal(await page.locator('#masterJobWorkspace').isVisible(), false);
        await page.goto(url+'/master/admin');
        await page.waitForURL(url+'/#agents'); // Existing Lab/administrator session returns to Agents.
        assert.deepEqual(errors, []);
        console.log('Agents job UI passed: integrated single workspace, Agent-scoped history, global queue, refresh preservation, immutable reload retry, cross-Agent blocking, offline gating, responsive layout and legacy login redirect.');
    } finally {
        if (browser) await browser.close();
        server.kill();
    }
})().catch(error => {console.error(error); process.exitCode = 1;});
