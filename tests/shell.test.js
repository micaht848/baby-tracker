// What Talk understands, and that every Help topic opens a page with an official source. Run: node --test tests/shell.test.js
const { test } = require('node:test'), assert = require('node:assert'), path = require('node:path');
const fs = require('node:fs'), vm = require('node:vm'), root = path.join(__dirname, '..');
const load = (files, names) => { const c = { console, module: { exports: {} } }; vm.createContext(c); vm.runInContext(files.map(f => fs.readFileSync(path.join(root, f), 'utf8')).join('\n') + `\n;globalThis.out = { ${names.join(', ')} };`, c); return c.out; };
const { understandDay, spokenWhen, coverWords, spanWords, helpAreas, helpTopics, helpGuide, HELP_GUIDES, HELP_SRC } = load(['help.js', 'shell.js'], ['understandDay', 'spokenWhen', 'coverWords', 'spanWords', 'helpAreas', 'helpTopics', 'helpGuide', 'HELP_GUIDES', 'HELP_SRC']);
const now = new Date(2027, 0, 2, 15, 0).getTime(), plain = x => JSON.parse(JSON.stringify(x));
const kinds = (t, milk = true, potty = false) => { const r = understandDay(t, now, milk, potty); return r && plain(r).map(e => [e.kind, e.oz || 0, e.text || '', Math.round((now - e.at) / 6e4)]); };

test('one thing', () => {
  assert.deepStrictEqual(kinds('He just ate'), [['fed', 0, '', 0]]);
  assert.deepStrictEqual(kinds('ate 20 minutes ago'), [['fed', 0, '', 20]]);
  assert.deepStrictEqual(kinds('nursed half an hour ago'), [['fed', 0, 'nursed', 30]]);
  assert.deepStrictEqual(kinds("He's asleep"), [['asleep', 0, '', 0]]);
  assert.deepStrictEqual(kinds('he woke up at 2:15'), [['awake', 0, '', 45]]);
  assert.deepStrictEqual(kinds('changed his diaper'), [['diaper', 0, '', 0]]);
  assert.deepStrictEqual(kinds('wet and dirty diaper'), [['diaper', 0, 'wet and dirty', 0]]);
  assert.deepStrictEqual(kinds('ate pancakes at 8 am', false), [['ate', 0, 'pancakes', 420]]);
  assert.deepStrictEqual(kinds('he peed', false, true), [['potty', 0, 'pee', 0]]);
});
test('a potty try is never saved as a success', () => {
  for (const x of ['he tried the potty', 'sat on the potty', 'potty but no luck', 'he sat on the potty and nothing happened', 'tried the potty, no luck']) assert.deepStrictEqual(kinds(x, false, true), [['potty', 0, 'tried', 0]], x);
  assert.deepStrictEqual(kinds('sat on the potty and pooped', false, true), [['potty', 0, 'poop', 0]]);
});
test('several things in one line', () => {
  assert.deepStrictEqual(kinds('ate 3 oz at 2:15 and fell asleep at 2:30'), [['fed', 3, '', 45], ['asleep', 0, '', 30]]);
  assert.deepStrictEqual(kinds('woke up an hour ago, ate four ounces and had a dirty diaper'), [['awake', 0, '', 60], ['fed', 4, '', 0], ['diaper', 0, 'dirty', 0]]);
});
test('anything unclear is never turned into a record', () => {
  for (const t of ["he won't eat", "didn't sleep", 'he needs a diaper', 'going to feed him soon', 'ate and then something odd happened', 'hello', "isn't asleep yet", 'gave him 5 ml of tylenol']) assert.strictEqual(kinds(t), null, t);
});
test('a time is never in the future', () => {
  for (const t of ['at 4', 'at 11 pm', 'at 3:30', 'at 12']) assert.ok(spokenWhen(t, now) <= now, t);
});
test('time in words', () => assert.deepStrictEqual([0, 59, 60, 134, 1440, 4000].map(m => spanWords(m * 6e4)), ['0 min', '59 min', '1 hr', '2 hr 14 min', '1 day', '2 days']));
test('a book cover', () => {
  const line = (text, h, y, conf = 90) => ({ text, h, y, conf });
  assert.deepStrictEqual(plain(coverWords([line('THE RIVER', 60, 10), line('AND THE FOX', 58, 80), line('by Anna Bell', 20, 300)])), { title: 'The River and the Fox', by: 'Anna Bell' });
  assert.deepStrictEqual(plain(coverWords([line('zx', 60, 10, 20)])), { title: '', by: '' });
});
test('every Help topic opens a page, with its source, at every age', () => {
  const facts = mo => ({ mo, ate: '', changed: '', awake: '', meds: '', in10: '3:10 PM' }), plainPage = new Set(['ok', 'brk', 'talk2']);
  for (const mo of [0, 1, 2, 4, 7, 11, 14, 24, 40, 60, 80]) for (const potty of [false, true]) {
    const todo = [], seen = new Set();
    helpAreas(mo, potty).forEach(a => (Array.isArray(a[2]) ? a[2].map(t => t[0]) : [a[2]]).forEach(id => todo.push(id)));
    while (todo.length) {
      const id = String(todo.pop());
      if (seen.has(id) || /^(home|back|call|sos)$|:/.test(id)) continue;
      seen.add(id);
      const g = helpGuide(id, facts(mo));
      assert.ok(g && g.title, `${id} at ${mo} months`);
      for (const k of [g.src, ...(g.also || [])].filter(Boolean)) assert.match(HELP_SRC[k][1], /^https:\/\/([\w-]+\.)*(healthychildren\.org|cdc\.gov|fda\.gov|aap\.org|hrsa\.gov|poison\.org|988lifeline\.org|nih\.gov|redcross\.org|cpr\.heart\.org|mayoclinic\.org|cps\.ca|aafp\.org|poisonhelp\.hrsa\.gov)\//, id);
      (g.buttons || []).forEach(b => todo.push(b[1]));
    }
    assert.ok(seen.size > 10);
  }
});
test('Help never gives a medicine dose', () => {
  for (const g of Object.values(HELP_GUIDES)) { const x = typeof g === 'function' ? g({ mo: 5, in10: '' }) : g; assert.doesNotMatch(JSON.stringify([x.title, x.body, x.list]).replace('Honey can help a cough: 2 to 5 mL', ''), /\d+(\.\d+)? ?(ml|mg|teaspoons?)\b/i); }
});
test('a fever under 3 months always says to call now', () => {
  const ids = ['f1']; const text = [];
  for (let i = 0; i < ids.length && i < 20; i++) { const g = helpGuide(ids[i], { mo: 1, in10: '' }); if (!g) continue; text.push(JSON.stringify(g)); (g.buttons || []).forEach(b => { if (!ids.includes(b[1])) ids.push(b[1]); }); }
  assert.match(text.join(' '), /call .{0,40}now|right away|right now/i);
});
