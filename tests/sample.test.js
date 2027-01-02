// The sample children must never touch the real child's records. Run: node --test tests/sample.test.js
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs'), path = require('node:path'), vm = require('node:vm');
const code = fs.readFileSync(path.join(__dirname, '..', 'sample-children.js'), 'utf8');
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');

function fakeStore(start, writes) {
  const d = { ...start };
  return { getItem: k => k in d ? d[k] : null, setItem: (k, v) => { writes.push(k); d[k] = String(v); }, removeItem: k => { writes.push(k); delete d[k]; }, clear: () => { writes.push('*'); } };
}
function open(kid) {
  const localWrites = [], local = fakeStore({ 'child-name': 'Real', meds: '[{"id":1,"name":"Real medicine"}]' }, localWrites);
  const session = fakeStore(kid ? { 'sample-open': kid } : {}, []);
  const w = { localStorage: local, sessionStorage: session, document: { addEventListener() {} }, location: {}, console };
  w.window = w;
  vm.runInNewContext(code, w);
  return { w, local, session, localWrites };
}

test('with no sample open, the app gets the real stores and nothing is written', () => {
  const { w, local, session, localWrites } = open('');
  assert.strictEqual(w.localStorage, local);
  assert.strictEqual(w.sessionStorage, session);
  assert.deepStrictEqual(localWrites, []);
});
test('an unknown sample name opens the real child', () => {
  const { w, local } = open('toString');
  assert.strictEqual(w.localStorage, local);
});
for (const kid of ['noah', 'maya', 'eli']) test(`${kid}: reads, saves and erases stay out of the real records`, () => {
  const { w, local, localWrites } = open(kid), s = w.localStorage;
  assert.notStrictEqual(s, local);
  assert.ok(!s.getItem('meds').includes('Real medicine'));
  s.setItem('meds', '[]'); s.setItem('child-name', 'X'); s.removeItem('moods');
  assert.strictEqual(s.getItem('moods'), null);
  assert.ok(Object.keys(s).includes('child-name'));
  assert.strictEqual(s.length, Object.keys(s).length);
  s.clear(); w.sessionStorage.clear();
  assert.strictEqual(s.length, 0);
  assert.deepStrictEqual(localWrites, []);
  assert.strictEqual(local.getItem('child-name'), 'Real');
});
test('sample medicine records hold no dose numbers', () => {
  for (const kid of ['noah', 'maya', 'eli']) {
    const s = open(kid).w.localStorage;
    const doses = [...JSON.parse(s.getItem('meds')).map(m => m.dose), ...JSON.parse(s.getItem('sick-days')).flatMap(d => d.entries).map(e => e.amount || '')];
    assert.ok(doses.length > 0 && doses.every(d => !/\d/.test(d)), kid);
  }
});
test('the sample file loads before the app first reads localStorage', () => {
  assert.ok(html.indexOf('src="./sample-children.js"') > 0 && html.indexOf('src="./sample-children.js"') < html.indexOf('localStorage'));
});
