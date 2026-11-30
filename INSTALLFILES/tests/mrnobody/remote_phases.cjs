/* Real Master GUI/API/SQLite, with no Agent worker or target execution. */
const assert = require('node:assert/strict');
const {spawn} = require('node:child_process');
const {chromium} = require('playwright');
(async () => {
    const command = process.env.MRN_AGENTS_JOBS_COMMAND ? JSON.parse(process.env.MRN_AGENTS_JOBS_COMMAND)
        : [process.env.MRN_TEST_PYTHON || 'python', 'tests/mrnobody/agents_jobs.py'];
    const server = spawn(command[0], [...command.slice(1), '--serve'], {stdio:['ignore','pipe','pipe']});
    let browser, diagnostics = '';
    server.stderr.on('data', data => diagnostics = (diagnostics + data).slice(-4000));
    try {
        const url = await new Promise((resolve, reject) => {
            const timer = setTimeout(() => reject(Error('Fixture timeout: '+diagnostics)), 20000);
            let text = '';
            server.stdout.on('data', data => {text += data; const match = text.match(/AGENTS_JOBS_URL=(http:\/\/127\.0\.0\.1:\d+)/);
                if (match) {clearTimeout(timer); resolve(match[1]);}});
            server.on('exit', code => {clearTimeout(timer); reject(Error('Fixture exit '+code+': '+diagnostics));});
        });
        browser = await chromium.launch({headless:true, executablePath:process.env.MRN_CHROME_PATH});
        const page = await browser.newPage({viewport:{width:1440,height:1050}});
        const errors = [], starts = [];
        page.on('pageerror', error => errors.push(String(error)));
        page.on('dialog', dialog => dialog.accept());
        page.on('request', request => {
            if (request.url().endsWith('/phase-jobs') && request.method() === 'POST') starts.push(request.postDataJSON());
            assert.ok(!/\/api\/phase\/\d+\/run$/.test(request.url()), 'Remote form must never execute on Master');
        });
        await page.goto(url+'/#agents');
        await page.getByRole('button', {name:'View agent alpha',exact:true}).click();
        await page.locator('#remoteP02').waitFor({state:'visible'});
        await page.waitForFunction(() => !document.getElementById('remoteP02').disabled);
        await page.locator('#remoteP02').click();
        await page.locator('#remotePhaseScope').waitFor();
        assert.match(await page.locator('#remotePhaseScope').textContent(), /alpha/);
        assert.equal(await page.locator('#phasesLog').isVisible(), false);
        await page.locator('#phase-02-target').fill('192.168.50.10');
        await page.locator('#phase-02-port').fill('8080');
        await page.getByRole('button', {name:'RUN P02 ON SLAVE',exact:true}).click();
        await page.waitForFunction(() => sessionStorage.getItem('mrn-phase-pending-v1') === null);
        await page.locator('[data-page="agents"]').click();
        await page.locator('#jobRefresh').click();
        await page.waitForFunction(() => document.getElementById('jobList').textContent.includes('P02 Web Discovery'));
        assert.equal(starts[0].agent_id, 'alpha');
        assert.equal(starts[0].parameters.port, '8080'); // Same local form input; server normalizes it.
        await page.getByRole('button', {name:'Stop this job',exact:true}).click();
        await page.waitForFunction(() => document.getElementById('jobList').textContent.includes('Status: stopped'));
        await page.locator('#remoteP03').click();
        await page.locator('#phase-03-target').fill('192.168.50.11');
        const protocol = page.locator('#phase-03-protocol');
        if (await protocol.evaluate(el => el.tagName) === 'SELECT') {
            const values = await protocol.locator('option').evaluateAll(items => items.map(item => item.value));
            for (const value of ['ssh', 'rdp', 'winrm-http']) assert.ok(values.includes(value));
            await protocol.selectOption('winrm-http');
        } else await protocol.fill('winrm-http');
        await page.locator('#phase-03-port').fill('5985');
        await page.locator('#phase-03-username').fill('Administrator');
        await page.locator('#phase-03-password').fill('browser-runtime-only-secret');
        let lose = true;
        let lostResponse;
        const lost = new Promise(resolve => {lostResponse = resolve;});
        await page.route('**/api/master/admin/phase-jobs', async route => {
            if (!lose) return route.continue();
            lose = false;
            const response = await route.fetch();
            assert.equal(response.status(), 200);
            await route.abort();
            lostResponse();
        });
        await page.getByRole('button', {name:'RUN P03 ON SLAVE',exact:true}).click();
        await lost;
        await page.waitForFunction(() => !!sessionStorage.getItem('mrn-phase-pending-v1'));
        assert.ok(!(await page.evaluate(() => JSON.stringify({...sessionStorage, ...localStorage}))).includes('browser-runtime-only-secret'));
        await page.reload();
        await page.locator('[data-page="agents"]').click();
        await page.getByRole('button', {name:'View agent beta',exact:true}).click();
        await page.waitForFunction(() => document.getElementById('jobAgentScope').textContent.includes('beta'));
        assert.equal(await page.locator('#remoteP03').isDisabled(), true);
        await page.getByRole('button', {name:'View agent alpha',exact:true}).click();
        await page.waitForFunction(() => !document.getElementById('remoteP03').disabled);
        await page.locator('#remoteP03').click();
        assert.equal(await page.locator('#phase-03-target').inputValue(), '192.168.50.11');
        await page.locator('#phase-03-password').fill('browser-runtime-only-secret');
        await page.getByRole('button', {name:'RUN P03 ON SLAVE',exact:true}).click();
        await page.waitForFunction(() => sessionStorage.getItem('mrn-phase-pending-v1') === null);
        assert.equal(starts.length, 3);
        assert.equal(starts[1].request_key, starts[2].request_key);
        assert.equal(starts[2].parameters.protocol, 'winrm-http');
        assert.equal(starts[2].credentials.password, 'browser-runtime-only-secret');
        assert.equal(await page.locator('#phase-03-password').inputValue(), '');
        if (process.env.MRN_PHASE_EVIDENCE) {
            require('node:fs').mkdirSync(process.env.MRN_PHASE_EVIDENCE, {recursive:true});
            await page.screenshot({path:require('node:path').join(process.env.MRN_PHASE_EVIDENCE, 'remote-p03-desktop.png'), fullPage:true});
        }
        await page.setViewportSize({width:390,height:844});
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
        if (process.env.MRN_PHASE_EVIDENCE) await page.screenshot({path:require('node:path').join(process.env.MRN_PHASE_EVIDENCE, 'remote-p03-mobile.png'), fullPage:true});
        assert.deepEqual(errors, []);
        console.log('Remote P02/P03 GUI passed: same local form, selected Agent, API queue, Stop, all P03 protocol choices, reload-safe immutable retry, no credential storage, no execution on Master, mobile layout.');
    } finally {
        if (browser) await browser.close();
        server.kill();
    }
})().catch(error => {console.error(error); process.exitCode = 1;});
