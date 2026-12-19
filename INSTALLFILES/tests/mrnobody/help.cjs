/* Real role-aware Flask pages, menu navigation, anchors and responsive layout. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {spawn} = require('node:child_process');
const {chromium} = require('playwright');

(async () => {
    const browser = await chromium.launch({headless:true, executablePath:process.env.MRN_CHROME_PATH});
    try {
        for (const role of ['master', 'agent', 'standalone']) {
            const command = process.env.MRN_HELP_COMMAND ? JSON.parse(process.env.MRN_HELP_COMMAND)
                : [process.env.MRN_TEST_PYTHON || 'python', 'tests/mrnobody/help.py'];
            const server = spawn(command[0], [...command.slice(1), '--serve', role], {stdio:['ignore','pipe','pipe']});
            let diagnostics = '';
            server.stderr.on('data', chunk => {diagnostics = (diagnostics + chunk).slice(-4000);});
            let page;
            try {
                const url = await new Promise((resolve, reject) => {
                    const timer = setTimeout(() => reject(Error('Help fixture timeout: ' + diagnostics)), 20000);
                    let output = '';
                    server.stdout.on('data', chunk => {
                        output += chunk;
                        const match = output.match(/HELP_TEST_URL=(http:\/\/127\.0\.0\.1:\d+)/);
                        if (match) {clearTimeout(timer); resolve(match[1]);}
                    });
                    server.on('exit', code => {clearTimeout(timer); reject(Error('Help fixture exited ' + code + ': ' + diagnostics));});
                });
                page = await browser.newPage();
                const errors = [], writes = [];
                page.on('pageerror', error => errors.push(String(error)));
                page.on('request', req => {if(req.method() !== 'GET') writes.push(req.url());});
                await page.goto(url);
                const help = page.getByRole('link', {name:'Help', exact:true});
                assert.equal(await help.count(), 1);
                await help.click();
                await page.waitForURL(url + '/help');
                assert.match(await page.locator('h1').textContent(), role === 'master' ? /MASTER/ : /Standalone/);
                assert.equal(await page.locator('html').getAttribute('lang'), 'en');
                assert.equal(await page.locator('script, form, button').count(), 0);
                for (const href of await page.locator('a[href^="#"]').evaluateAll(nodes => nodes.map(n => n.getAttribute('href')))) {
                    assert.equal(await page.locator(href).count(), 1, href);
                }
                for (const width of [1440, 768, 390]) {
                    await page.setViewportSize({width, height:1050});
                    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1), false,
                        role + ' help overflow at ' + width);
                    if (process.env.MRN_UI_ARTIFACTS && width !== 768) {
                        fs.mkdirSync(process.env.MRN_UI_ARTIFACTS, {recursive:true});
                        await page.screenshot({path:path.join(process.env.MRN_UI_ARTIFACTS, 'help-' + role + '-' + width + '.png'), fullPage:true});
                    }
                }
                await page.getByRole('link', {name:'Return to Dashboard', exact:true}).click();
                await page.waitForURL(url + '/');
                assert.deepEqual(writes, []);
                assert.deepEqual(errors, []);
            } finally {
                if (page) await page.close();
                server.kill();
            }
        }
    } finally {
        await browser.close();
    }
    console.log('Help UI passed: English Master/Slave/Standalone guides, one menu link, anchors, no writes and responsive layouts.');
})().catch(error => {console.error(error); process.exitCode = 1;});
