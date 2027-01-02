// Books, toys, baby milestones and the sample children's plans. Run: node --test tests/picks.test.js
const { test } = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs'), path = require('node:path'), vm = require('node:vm');
const read = f => fs.readFileSync(path.join(__dirname, '..', f), 'utf8');
const html = read('index.html'), sample = read('sample-children.js');
const picks = vm.runInNewContext(read('picks.js') + '\n({ BOOK_PICKS, TOY_PICKS, SHELF_NEEDS })', {});

function records(kid) {
  const store = d => ({ getItem: k => k in d ? d[k] : null, setItem: (k, v) => { d[k] = String(v); }, removeItem: k => { delete d[k]; } });
  const w = { localStorage: store({}), sessionStorage: store({ 'sample-open': kid }), document: { addEventListener() {} }, location: {}, console };
  w.window = w;
  vm.runInNewContext(sample, w);
  return k => JSON.parse(w.localStorage.getItem(k));
}

test('every age has book and toy picks, and every toy says what to watch for', () => {
  for (const age of [0, 1, 2, 3, 4, 5]) {
    assert.ok(picks.BOOK_PICKS[age].length >= 5 && picks.TOY_PICKS[age].length >= 5, 'age ' + age);
    for (const list of [picks.BOOK_PICKS[age], picks.TOY_PICKS[age]]) assert.strictEqual(new Set(list.map(x => x[0])).size, list.length);
    for (const row of [...picks.BOOK_PICKS[age], ...picks.TOY_PICKS[age]]) assert.ok(row.length === 3 && row.every(Boolean), row[0]);
  }
  for (const n of picks.SHELF_NEEDS) assert.ok(n.books.length && n.toys.every(t => t[2]));
});
test('the CDC baby checklists have every question', () => {
  const counts = { '2m': 11, '4m': 13, '6m': 12, '9m': 13, '12m': 10, '15m': 13, '18m': 15 };
  for (const [band, n] of Object.entries(counts)) {
    const block = html.split(`  '${band}': [\n`)[1].split('\n  ],')[0];
    assert.strictEqual(block.split('\n').length, n, band);
  }
});
test("Maya's meals, groceries and packed food leave out peanut and egg", () => {
  const get = records('maya'), text = JSON.stringify([get('meal-plan'), get('meal-history'), get('meal-keepers')]);
  assert.doesNotMatch(text, /peanut|\beggs?\b|mayo|omelet|quiche|satay|pancake|waffle|french toast|nuggets/i);
});
test('Noah is on milk only: nothing in his plan is for him to eat', () => {
  const plan = records('noah')('meal-plan');
  assert.ok(plan.days.every(d => !d.snacks.length && ![d.breakfast, d.lunch, d.dinner].some(m => m.plate || m.ate)));
  assert.strictEqual(plan.newFood, null);
});
for (const kid of ['noah', 'maya', 'eli']) test(`${kid}: every page has something saved`, () => {
  const get = records(kid), nudges = JSON.parse(read('nudges.json')).nudges, weeks = Object.values(get('weekly-done'));
  for (const k of ['dad-books', 'toys', 'pack-lists', 'dad-goals', 'dad-notes', 'dad-checkins']) assert.ok(get(k).length, k);
  for (const k of ['play-plan', 'meal-plan']) assert.strictEqual(get(k).days.length, 7, k);
  const titles = get('memories').map(m => m.text);
  for (const w of weeks) assert.ok(titles.some(t => t.startsWith('This week: ' + nudges[w.idx].title)), nudges[w.idx].title);
  // Books on the sample shelves are real ones from the checked list.
  const known = new Set([...Object.values(picks.BOOK_PICKS).flat(), ...picks.SHELF_NEEDS.flatMap(n => n.books)].map(b => b[0] + '|' + b[1]));
  for (const b of get('dad-books')) assert.ok(known.has(b.title + '|' + b.author), b.title);
});
