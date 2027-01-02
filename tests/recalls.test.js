// The recall check: matching a typed name, a list that does not answer, and the advice for each age. Run: node --test tests/recalls.test.js
const { test, before } = require('node:test'), assert = require('node:assert'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
let m; before(async () => { m = await import('../netlify/functions/recalls.mjs'); });
const ctx = { module: { exports: {} }, URL }; vm.createContext(ctx); vm.runInContext(fs.readFileSync(path.join(__dirname, '..', 'safe.js'), 'utf8'), ctx);
const { safeGuide, SAFE_SRC, recallAnswer, recallUrl } = ctx.module.exports;

const SEAT = { nhtsa_id: '26C003000', manufacturer: "Graco Children's Products, Inc.", subject: 'Child Seat May Detach from Base/FMVSS 213', report_received_date: '2026-04-03T00:00:00.000', consequence_summary: 'It may detach.', defect_summary: 'Certain SnugRide Turn & Slide seats.',
  corrective_action: 'Graco will replace the child seat, free of charge. Owners are advised to use the vehicle seat belt (without the base) until the replacement seat arrives. Owner notification letters were mailed May 22, 2026. Owners may contact Graco customer service at 1-800-345-4109.', recall_link: { url: 'https://www.nhtsa.gov/recalls?nhtsaId=26C003000' } };
const TOY = { RecallID: 1, Title: 'Magnetopia Recalls Magnetic Cubes', Description: 'Sets of 60.', RecallDate: '2026-11-05T00:00:00', URL: 'https://www.cpsc.gov/Recalls/2027/x', Products: [{ Name: 'Magnetopia Building Cubes and Blocks' }], Hazards: [{ Name: 'Magnets can come loose.' }], Remedies: [{ Name: 'Consumers should stop using the cubes immediately.' }], Manufacturers: [], Importers: [] };
const CSV = '\uFEFFProduct Safety Warning Number,Product Safety Warning Date,Product Safety Warning Title,Name of product,Description,Hazard Description,Consumer Action\n27-002,"October 1, 2026","Warns, again",Mbabyjon Crib Bumpers,"Says ""stop"", now",They can block breathing.,Stop using them immediately.\n';
let down = [];
global.fetch = async url => {
  const u = String(url), name = u.includes('saferproducts') ? 'products' : u.includes('.csv') ? 'warnings' : 'seats';
  if (down.includes(name)) return { ok: false, status: 503 };
  return { ok: true, json: async () => name === 'products' ? (/magnetopia/i.test(u) ? [TOY] : []) : [SEAT], text: async () => CSV };
};
const ask = async (q, headers = {}) => { const r = await m.default(new Request('https://app.example/api/recalls?q=' + encodeURIComponent(q), { headers })); return { status: r.status, ...(await r.json()) }; };

test('finds a product on each of the three lists', async () => {
  for (const [q, list] of [['Graco Snug Ride', 'seats'], ['magnetopia block', 'products'], ['MBABYJON bumper', 'warnings']]) { const r = await ask(q); assert.deepStrictEqual(r.matches.map(x => x.list), [list], q); }
});
test('what to do now comes first, in the words of the notice', async () => {
  const [x] = (await ask('graco snugride')).matches;
  assert.match(x.todo, /^Owners are advised to use the vehicle seat belt/); assert.doesNotMatch(x.todo, /letters|contact Graco/); assert.strictEqual(x.phone, '1-800-345-4109');
  assert.strictEqual(x.url, 'https://www.nhtsa.gov/recalls?nhtsaId=26C003000');
});
test('the brand alone with another model is shown as no exact match, other words alone are not', async () => {
  const r = await ask('Graco Wonderseat'); assert.strictEqual(r.matches.length, 0); assert.strictEqual(r.near.length, 1);
  assert.strictEqual((await ask('Zzyqx bumpers')).near.length, 0);
});
test('a list that is down is reported, and never becomes "No recall found"', async () => {
  for (const k of ['products', 'warnings', 'seats']) { down = [k]; const r = await ask('zzyqx rattle'); assert.strictEqual(r.checked[k], false); assert.strictEqual(recallAnswer({ ...r, state: 'done' }), 'failed', k); }
  down = []; assert.strictEqual(recallAnswer({ ...(await ask('zzyqx rattle')), state: 'done' }), 'none');
  assert.strictEqual(recallAnswer({ state: 'failed' }), 'failed');
});
test('empty names and other websites are refused', async () => { assert.strictEqual((await ask(' !! ')).status, 400); assert.strictEqual((await ask('graco', { 'sec-fetch-site': 'cross-site' })).status, 403); });
test('only official links are opened', () => { assert.strictEqual(recallUrl('https://evil.example/cpsc.gov/'), 'https://www.cpsc.gov/Recalls'); assert.strictEqual(recallUrl('javascript:alert(1)'), 'https://www.cpsc.gov/Recalls'); });
test('advice changes with age, and every page has an official source', () => {
  for (const kind of ['seats', 'sleep', 'toys']) for (const mo of [null, 0, 5, 11, 12, 30, 47, 48, 71, 72, 95, 96, 140, 200]) { const g = safeGuide(kind, mo); assert.ok(g.look.length >= 3 && g.skip.length >= 2, kind + mo); g.src.forEach(k => assert.match(SAFE_SRC[k][1], /^https:\/\/www\.(healthychildren\.org|nhtsa\.gov|cpsc\.gov)\//)); }
  const all = (k, mo) => JSON.stringify(safeGuide(k, mo));
  assert.match(all('seats', 5), /Faces backward/); assert.doesNotMatch(all('seats', 5), /booster/i);
  assert.match(all('seats', 75), /booster/); assert.doesNotMatch(all('seats', 75), /Faces backward/);
  assert.match(all('sleep', 60), /Not until he is 6/); assert.doesNotMatch(all('sleep', 75), /Crib bumpers/);
  assert.match(all('toys', 95), /Balloons/); assert.doesNotMatch(all('toys', 96), /Balloons/);
});
