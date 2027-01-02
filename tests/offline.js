// The app without internet, new versions reaching the phone, and moving to the Home Screen. Uses the real server and made-up records.
// Run: node tests/offline.js   (needs Playwright with Chromium, and python3). SHOTS=folder also saves pictures.
const { chromium, devices } = require('playwright'), { spawn } = require('child_process'), fs = require('fs'), os = require('os'), path = require('path'), assert = require('assert'), net = require('net');
const APP = path.join(__dirname, '..'), SHOTS = process.env.SHOTS;
const copy = fs.mkdtempSync(path.join(os.tmpdir(), 'dad-')); // files change during the test, so it runs on a copy
fs.cpSync(APP, copy, { recursive: true, filter: f => !/\/\.git(\/|$)|assets\/ocr/.test(f) });
const at = f => path.join(copy, f), edit = (f, fn) => fs.writeFileSync(at(f), fn(fs.readFileSync(at(f), 'utf8')));
const free = () => new Promise(ok => { const s = net.createServer().listen(0, '127.0.0.1', () => { const { port } = s.address(); s.close(() => ok(port)); }); });
const RECORDS = { 'child-name': 'Sam', 'child-birth': '2024-06-15', 'child-pronoun': 'he', 'setup-done': '1', 'ai-share': 'yes', meds: JSON.stringify([{ id: 1, date: '2027-01-01', time: '08:00', name: 'Tylenol', dose: '5 mL', reason: '', notes: '', parent: 'dad' }]), 'day-log': JSON.stringify([1, 2, 3].map(i => ({ id: i, kind: 'diaper', at: Date.now() - i * 36e5 }))) };
(async () => {
  const port = await free(), url = `http://127.0.0.1:${port}/`; let server;
  const up = async () => { server = spawn('python3', [at('server/app_server.py'), '--port', port], { stdio: 'ignore' }); for (let i = 0; i < 50; i++) { try { if ((await fetch(url + 'api/health')).ok) return; } catch (e) {} await new Promise(r => setTimeout(r, 100)); } throw new Error('server did not start'); };
  const down = () => new Promise(ok => { server.once('exit', ok); server.kill(); });
  await up();
  const browser = await chromium.launch(), errors = [], step = t => console.log('ok  ' + t);
  const keys = page => page.evaluate(() => Object.fromEntries(Object.keys(localStorage).sort().map(k => [k, localStorage.getItem(k)])));
  const phone = async (records, standalone) => {
    const { defaultBrowserType, ...iphone } = devices['iPhone 13'], ctx = await browser.newContext(iphone);
    ctx.setDefaultTimeout(8000);
    if (standalone) await ctx.addInitScript(() => Object.defineProperty(navigator, 'standalone', { value: true }));
    const page = await ctx.newPage(); page.on('pageerror', e => errors.push(e.message));
    await page.goto(url);
    await page.evaluate(r => { for (const [k, v] of Object.entries(r)) localStorage.setItem(k, v); }, records);
    await page.waitForFunction(() => navigator.serviceWorker.controller);
    await page.goto(url); await page.waitForTimeout(600); // fonts are saved in the background
    return { ctx, page };
  };
  const shot = async (page, name) => { if (SHOTS) await page.screenshot({ path: path.join(SHOTS, name + '.png') }); };
  const text = (page, sel) => page.locator(sel).innerText();
  const isHome = page => page.evaluate(() => activeTab === 'home' && document.getElementById('child-setup').hidden);
  const fix = page => page.evaluate(() => window.FIX);
  const backToApp = page => page.evaluate(() => { document.dispatchEvent(new Event('visibilitychange')); });
  try {
    const { ctx, page } = await phone(RECORDS);
    // 1. The server is gone (iMac off): the app opens, logs, and keeps what was logged.
    await down(); await page.goto(url);
    assert(await isHome(page));
    await page.evaluate(() => quickSave('food', 'fed')); await page.goto(url);
    assert.strictEqual(await page.evaluate(() => getDayLog().length), 4);
    assert(await page.evaluate(async () => { await document.fonts.ready; return [...document.fonts].some(f => f.status === 'loaded' && /Atkinson/.test(f.family)); }), 'the font loads');
    assert(await page.evaluate(() => NUDGES.length > 20), 'the weekly ideas load');
    for (const t of ['help', 'meds', 'emergency', 'play', 'safe']) { await page.evaluate(x => showTab(x), t); assert((await text(page, '#' + t)).length > 40, t); }
    step('opens and logs with the server off');
    // 2. The AI and the recall check say they need the internet, with no signal and with a server that is off.
    for (const offline of [true, false]) {
      await ctx.setOffline(offline); await page.goto(url);
      await page.evaluate(() => checkRecall('graco')); await page.waitForFunction(() => recallNow.state !== 'asking');
      assert.match(await text(page, '#recall-content'), /can't check offline[\s\S]*needs the internet/); assert.doesNotMatch(await text(page, '#recall-content'), /No recall found/);
      assert.match(await page.evaluate(() => askClaude('x').catch(e => e.forParent)), offline ? /You're offline/ : /Couldn't reach the AI/);
    }
    await shot(page, 'recall-offline'); step('the AI and the recall check say they need the internet');
    // 3. A fix is published: the very next opening has it.
    await up(); edit('help.js', s => s + '\nwindow.FIX = 1;'); await page.goto(url);
    assert.strictEqual(await fix(page), 1); step('a fix arrives the next time the app opens');
    // 4. The app is already open on Home, untouched: it loads the fix by itself.
    edit('help.js', s => s.replace('FIX = 1', 'FIX = 2')); await page.waitForTimeout(5200); await backToApp(page);
    await page.waitForFunction(() => window.FIX === 2); step('coming back to an open app loads the fix');
    // 5. In the middle of something: nothing is lost, a bar offers it.
    await page.evaluate(() => showTab('talk')); await page.waitForTimeout(5200); edit('help.js', s => s.replace('FIX = 2', 'FIX = 3')); await backToApp(page);
    await page.locator('#new-note').waitFor(); assert.strictEqual(await fix(page), 2); await shot(page, 'update-bar');
    await page.locator('#new-note button').click(); await page.waitForFunction(() => window.FIX === 3); step('a page in use is not reloaded, a bar offers the update');
    // 6. Half an update, or a Wi-Fi sign-in page, never replaces the working copy.
    fs.renameSync(at('shell.js'), at('gone')); edit('help.js', s => s.replace('FIX = 3', 'FIX = 4')); await page.goto(url);
    assert(await isHome(page)); assert.strictEqual(await fix(page), 3); fs.renameSync(at('gone'), at('shell.js'));
    const good = fs.readFileSync(at('index.html'), 'utf8'); edit('index.html', () => '<html><title>Hotel Wi-Fi</title>'); await page.goto(url); assert(await isHome(page)); edit('index.html', () => good);
    await page.goto(url); assert.strictEqual(await fix(page), 4); step('a broken or wrong page never replaces the app');
    // 7. Going back to a version without these files must not leave phones stuck.
    const added = ['sw.js', 'keep.js', 'manifest.webmanifest']; for (const f of added) fs.renameSync(at(f), at(f + '.gone'));
    edit('index.html', s => s.replace(/.*keep\.js.*\n/, '').replace('<title>Dad Tracker</title>', '<title>Dad Tracker</title><script>window.OLDER = 1</script>'));
    await page.goto(url); assert.strictEqual(await page.evaluate(() => window.OLDER), 1);
    for (const f of added) fs.renameSync(at(f + '.gone'), at(f)); edit('index.html', () => good);
    await page.goto(url); assert.strictEqual(await page.evaluate(() => typeof renderHomeScreen), 'function'); errors.length = 0; step('going back to an older version still reaches phones');
    // 8. Moving: back up in Safari, load it in the empty Home Screen app, same records.
    await page.locator('#hs-card').scrollIntoViewIfNeeded(); await shot(page, 'home-card'); await page.locator('#hs-card .backup-go').click(); await shot(page, 'move-steps');
    const before = await keys(page), saving = page.waitForEvent('download'), file = at('dad-tracker-backup.json');
    await page.locator('#homescreen .dark-btn').first().click(); await (await saving).saveAs(file); assert.match(await text(page, '#homescreen-msg'), /Backup downloaded/);
    const app = await phone({}, true); await shot(app.page, 'first-open'); assert.match(await text(app.page, '#setup-home'), /Your records are still there/);
    await app.page.locator('#setup-restore-file').setInputFiles(file); const same = /Feeds, naps and diapers\s+4[\s\S]*Medicine doses\s+1/;
    assert(await app.page.locator('#setup-restore .save-btn').evaluate(b => { const r = b.getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; }), 'the next button is on the screen'); await shot(app.page, 'before-loading'); assert.match(await text(app.page, '#setup-restore'), same);
    await app.page.locator('#setup-restore .save-btn').click(); await app.page.locator('#homescreen .guide-top').waitFor(); await app.page.waitForTimeout(400);
    assert.match(await text(app.page, '#homescreen'), same); await shot(app.page, 'after-loading');
    assert.deepStrictEqual(await keys(app.page), before); step('records move to the Home Screen app exactly');
    // 9. The Home Screen app saves backups with the Share sheet, and a cancelled one is not counted.
    const share = how => app.page.evaluate(async h => { navigator.canShare = () => true; navigator.share = async d => { window.sent = d.files[0].name; if (h) throw new DOMException('x', h); }; localStorage.removeItem('last-backup'); showTab('homescreen'); downloadBackup(); await new Promise(r => setTimeout(r, 50)); return [localStorage.getItem('last-backup'), document.getElementById('homescreen-msg').textContent, window.sent]; }, how);
    let r = await share('AbortError'); assert.strictEqual(r[0], null); assert.match(r[1], /No backup was saved/); r = await share(''); assert(r[0]); assert.match(r[2], /\.json$/); step('a cancelled backup is not counted');
    // 10. The old copy in Safari warns from then on. A sample child never offers a move.
    await page.getByRole('button', { name: 'The numbers match' }).click(); assert.match(await text(page, '.keep-old'), /old copy/); await shot(page, 'old-copy');
    await page.evaluate(() => { localStorage.removeItem('moved-home'); sessionStorage.setItem('sample-open', 'maya'); }); await page.goto(url); await page.waitForTimeout(300); assert.strictEqual(await page.locator('#hs-card').count(), 0);
    await page.evaluate(() => showTab('homescreen')); assert.match(await text(page, '#homescreen'), /made-up child/); step('the old copy warns, a sample child offers nothing');
    const fresh = await phone({}); await fresh.page.locator('#setup-home summary').click(); await shot(fresh.page, 'setup-hint');
    assert.deepStrictEqual(errors, [], 'no errors on the page'); console.log('All good.');
  } catch (e) { console.error(e); process.exitCode = 1; } finally { await browser.close(); server.kill(); fs.rmSync(copy, { recursive: true, force: true }); }
})();
