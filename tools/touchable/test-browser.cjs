// Real WebKit rendering and browser-delivered input. This is synthetic coverage,
// never physical owner acceptance. Install Playwright in build/touchable/browser.
const { webkit } = require('../../build/touchable/browser/node_modules/playwright');
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '../..');
const out = process.env.NUXEL_BROWSER_EVIDENCE_DIR || path.join(root, 'build/out/browser-tests');
fs.mkdirSync(out, { recursive: true });
const types = { '.js': 'application/javascript', '.css': 'text/css', '.html': 'text/html', '.json': 'application/json', '.png': 'image/png', '.svg': 'image/svg+xml' };
const server = http.createServer((req, res) => {
    let file = path.join(root, decodeURIComponent(new URL(req.url, 'http://localhost').pathname));
    if (!file.startsWith(root + '/')) { res.writeHead(403); return res.end(); }
    if (fs.existsSync(file) && fs.statSync(file).isDirectory()) file = path.join(file, 'index.html');
    fs.readFile(file, (error, data) => {
        if (error) { res.writeHead(404); return res.end(); }
        res.setHeader('Content-Type', types[path.extname(file)] || 'application/octet-stream');
        res.end(data);
    });
});
(async () => {
    await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
    // Playwright's Linux WebKit bundle ships its ABI-matched runtime in
    // minibrowser-wpe/sys/lib. The wrapper does not add that directory on every
    // distro, so pass only the bundle's own libraries rather than relying on
    // host-distribution ABI packages.
    const webkitRoot = path.dirname(webkit.executablePath());
    const bundleLibs = [
        path.join(webkitRoot, 'minibrowser-wpe', 'sys', 'lib'),
        path.join(webkitRoot, 'minibrowser-wpe', 'lib'),
    ];
    const launchEnv = { ...process.env };
    launchEnv.LD_LIBRARY_PATH = bundleLibs
        .concat(launchEnv.LD_LIBRARY_PATH ? [launchEnv.LD_LIBRARY_PATH] : [])
        .join(':');
    const browser = await webkit.launch({ env: launchEnv });
    const page = await browser.newPage({ viewport: { width: 360, height: 760 }, deviceScaleFactor: 2, hasTouch: true });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    try {
        // This test has no phone HTTP backend and no native host bridge. Use a
        // same-origin unavailable endpoint so the offline fallback is exercised
        // without WebKit turning cross-origin diagnostics into page errors.
        await page.addInitScript(() => { window.NUXEL_API_URL = location.origin + '/test-backend-unavailable'; });
        // Default Home launch mode is the ordinary unlocked launcher. ?boot=os
        // intentionally shows the fail-closed boot lock without a native host,
        // so it is not the right fixture for tap/launch coverage.
        await page.goto(`http://127.0.0.1:${server.address().port}/pwa/nuxel-home/index.html`);
        await page.waitForFunction(() => window.nuxel && window.launcher && document.body.classList.contains('ready'));
        await page.evaluate(() => {
            window.__launches = [];
            document.addEventListener('app:launch', e => window.__launches.push(e.detail.app.id));
        });
        const before = await page.screenshot();
        // Current default Home-page PWA tiles. Settings and Notes live in the
        // All Apps drawer/page 1 and are not visible on first paint.
        for (const id of ['org.nuxel.Calculator', 'org.nuxel.Calendar', 'org.nuxel.Clock', 'org.nuxel.Files', 'org.nuxel.Calculator']) {
            await page.locator(`#app-list .app-item[data-app-id="${id}"]`).tap();
            await page.waitForFunction(id => window.nuxel.appSession.state === 'ACTIVE' && window.nuxel.appSession.app.id === id, id);
            assert.equal(await page.locator('.pwa-frame:visible').count(), 1);
            assert.equal(await page.locator(`.pwa-frame[data-nuxel-app-id="${id}"]`).count(), 1);
            assert.equal(await page.locator('#app-grid').isVisible(), false);
            const rendered = await page.screenshot();
            assert(!before.equals(rendered), 'app changes rendered pixels');
            // Current apps are immersive: reveal the DOM navigation fallback,
            // then deliver a real WebKit tap to the Home control. PWNAGE-43000
            // intentionally removed the old second in-app app bar/close button.
            await page.evaluate(() => window.NuxelImmersive.revealNav());
            await page.waitForFunction(() => document.body.classList.contains('app-nav-revealed'));
            await page.locator('#nav-home').tap();
            await page.waitForFunction(() => window.nuxel.appSession.state === 'BACKGROUND');
            assert.equal(await page.locator('.pwa-frame:visible').count(), 0);
            assert.equal(await page.locator('#app-grid').isVisible(), true);
            // Retain the original cleanup assertion through the supported
            // long-Back/Recents force-close contract; Home alone backgrounds.
            await page.evaluate(() => window.nuxel.terminateForeground());
            await page.waitForFunction(() => window.nuxel.appSession.state === 'CLOSED');
            assert.equal(await page.locator('.pwa-frame').count(), 0);
            console.log('PASS WebKit tap / active app / visible Home / cleanup: ' + id);
        }
        assert.equal(await page.evaluate(() => window.__launches.length), 5);
        await page.locator('#app-list .app-item[data-app-id="org.nuxel.Calendar"]').focus();
        await page.keyboard.press('Enter');
        await page.waitForFunction(() => window.nuxel.appSession.state === 'ACTIVE' && window.nuxel.appSession.app.id === 'org.nuxel.Calendar');
        await page.screenshot({ path: path.join(out, 'calendar.png') });
        await page.evaluate(() => window.NuxelImmersive.revealNav());
        await page.waitForFunction(() => document.body.classList.contains('app-nav-revealed'));
        await page.locator('#nav-home').tap();
        await page.waitForFunction(() => window.nuxel.appSession.state === 'BACKGROUND');
        await page.screenshot({ path: path.join(out, 'home.png') });
        await page.evaluate(() => window.nuxel.terminateForeground());
        await page.waitForFunction(() => window.nuxel.appSession.state === 'CLOSED');
        assert.equal(await page.evaluate(() => window.__launches.length), 6);
        assert.deepEqual(errors, [], 'no uncaught JavaScript errors');
        console.log('PASS browser keyboard activation and no JS exceptions');
    } finally {
        fs.writeFileSync(path.join(out, 'errors.json'), JSON.stringify(errors, null, 2) + '\n');
        await browser.close(); server.close();
    }
})().catch(error => { console.error(error); server.close(); process.exitCode = 1; });
