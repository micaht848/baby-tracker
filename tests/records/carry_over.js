// Opening the five-tab app must leave every older record exactly as it was, and the app from before it must still open them.
// Run: OLD=/path/to/a/checkout/of/the/older/version node tests/records/carry_over.js   (needs Playwright)
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), assert = require('assert');
const NEW = path.join(__dirname, '..', '..'), OLD = process.env.OLD;
let root = OLD;
const types = { '.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html', '.woff2': 'font/woff2' };
const server = http.createServer((q, r) => fs.readFile(path.join(root, q.url.split(/[?#]/)[0].replace(/\/$/, '/index.html')), (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': types[path.extname(q.url.split('?')[0]) || '.html'] || 'application/octet-stream', 'cache-control': 'no-store' }); r.end(d); })).listen(0);
(async () => {
  const url = `http://localhost:${server.address().port}/`, browser = await chromium.launch(), errors = [];
  for (const kid of ['noah', 'maya', 'eli']) {
    // A month of records made by the older app's sample child, then saved as a real child's in a fresh browser.
    root = OLD;
    const first = await browser.newContext(), sample = await first.newPage();
    await sample.goto(url); await sample.evaluate(k => sessionStorage.setItem('sample-open', k), kid); await sample.goto(url); await sample.waitForTimeout(300);
    const records = await sample.evaluate(() => Object.fromEntries(Object.keys(localStorage).map(k => [k, localStorage.getItem(k)])));
    await first.close();
    const ctx = await browser.newContext({ viewport: { width: 390, height: 800 } }), page = await ctx.newPage();
    page.setDefaultTimeout(8000);
    page.on('pageerror', e => errors.push(kid + ': ' + e.message));
    page.on('dialog', d => d.accept());
    const open = async () => { await page.goto(url); await page.waitForTimeout(300); };
    const all = () => page.evaluate(() => Object.fromEntries(Object.keys(localStorage).map(k => [k, localStorage.getItem(k)])));
    const visit = () => page.evaluate(async () => { for (const s of document.querySelectorAll('.section')) { showTab(s.id); await new Promise(r => setTimeout(r, 15)); } });
    await open();
    await page.evaluate(r => { localStorage.clear(); for (const [k, v] of Object.entries(r)) localStorage.setItem(k, v); }, { ...records, 'child-name': 'Carry' });
    await open(); await visit();
    const before = await all();
    assert.strictEqual(await page.evaluate(() => document.documentElement.dataset.sample), undefined, 'not inside a sample child');
    assert(Object.keys(before).length > 30, 'the older records are there');
    // 1. Open every page of the new app. Nothing older changes.
    root = NEW; await open();
    assert.strictEqual(await page.evaluate(() => typeof renderHome), 'function');
    await visit();
    const after = await all();
    for (const k of Object.keys(before)) assert.strictEqual(after[k], before[k], `${kid}: ${k} changed when the new app opened it`);
    assert.deepStrictEqual(Object.keys(after).filter(k => !(k in before)), [], 'nothing new is written by looking around');
    // 2. Use the new parts, then go back to the older app.
    await page.evaluate(() => { showTab('home'); quickSave('food', 'fed'); quickSave('rest', 'asleep'); quickSave('went', 'diaper'); quickSave('went', 'potty', 'tried'); hearCalm('ate 3 oz 20 minutes ago'); showTab('books'); document.getElementById('books-new').value = 'New Book'; addShelfForm('books'); setJSON('todo', [{ id: 1, text: 'x', done: '' }]); });
    const used = await all();
    for (const k of Object.keys(before)) if (!['sleep-log', 'dad-books'].includes(k)) assert.strictEqual(used[k], before[k], `${kid}: ${k} changed by using Home`);
    const nights = JSON.parse(before['sleep-log']).map(n => JSON.stringify(n)), last = JSON.parse(used['sleep-log']).map(n => JSON.stringify(n));
    assert(nights.slice(0, -1).every(n => last.includes(n)), 'older nights are untouched');
    root = OLD; await open();
    assert.strictEqual(await page.evaluate(() => typeof window.renderHome), 'undefined');
    await visit();
    const back = await all();
    for (const k of Object.keys(used)) assert.strictEqual(back[k], used[k], `${kid}: ${k} changed by going back`);
    assert(await page.evaluate(() => { showTab('books'); return document.getElementById('books').innerText.includes('New Book'); }), 'the older app shows a book added in the new one');
    assert.strictEqual(await page.evaluate(() => meds.length), JSON.parse(before.meds).length);
    // 3. Forward again, then erase: everything goes, including the new records.
    root = NEW; await open();
    assert.strictEqual(await page.evaluate(() => getDayLog().length), 4);
    // 4. A backup holds all of it, erasing clears all of it, and the backup puts it back.
    const held = await all(), saving = page.waitForEvent('download');
    await page.evaluate(() => downloadBackup());
    const file = fs.readFileSync(await (await saving).path(), 'utf8');
    await page.evaluate(() => { showTab('settings'); wipeEverything(); wipeEverything(); }); await page.waitForTimeout(500);
    const empty = await all();
    assert(!Object.keys(empty).some(k => ['meds', 'day-log', 'todo', 'child-name'].includes(k)), 'erased');
    await page.evaluate(t => { backupToLoad = readBackup(t); loadBackup(); }, file); await page.waitForTimeout(500);
    const restored = await all();
    for (const k of Object.keys(held)) assert.strictEqual(restored[k], held[k], `${kid}: ${k} came back from the backup`);
    console.log(kid, 'ok,', Object.keys(before).length, 'saved records the same');
    await ctx.close();
  }
  assert.deepStrictEqual(errors, []);
  await browser.close(); server.close();
})().catch(e => { console.error(e.message); process.exit(1); });
