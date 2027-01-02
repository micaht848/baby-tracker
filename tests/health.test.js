// Allergies, conditions, age-based advice. Run: node --test tests/health.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const between = (a, b) => { const i = html.indexOf(a), j = html.indexOf(b, i); assert.ok(i >= 0 && j > i, a); return html.slice(i, j); };
const foods = between('// "Peanuts, eggs and milk"', '// ── EMERGENCY');
const A = new Function('getAllergies', foods + 'return { allergyTerms, allergensIn, atAllergen };');
const H = list => A(() => list);

test('spreading hives, allergic reactions and wheezing show 911', () => {
  const kind = new Function(between('const EMERGENCY_WORDS', '// `food` is a listed') + 'return emergencyKind;')();
  for (const q of ['The hives are spreading and she is coughing', 'hives all over', 'She is coughing and has hives', 'I think he is having an allergic reaction',
    'He is wheezing', 'His throat feels tight', 'The inhaler is not helping', 'Hives on her face', 'vomiting and hives after lunch']) assert.strictEqual(kind(q), '911', q);
  for (const q of ['What are hives?', 'He has a cough', 'How do I clean his inhaler?', 'Is his shirt too tight?', 'How do I get him to try spreads?']) assert.strictEqual(kind(q), null, q);
});
test('allergies are read as separate words', () => {
  const t = x => H('').allergyTerms(x);
  assert.deepStrictEqual(t('Peanuts, eggs and milk'), ['peanuts', 'eggs', 'milk']);
  assert.deepStrictEqual(t('severe peanut allergy (EpiPen)'), ['peanut']);
  assert.deepStrictEqual(t('no eggs'), ['eggs']);
  for (const none of ['', 'none', 'No', 'N/A', 'no known allergies', 'None known', 'NKDA']) assert.deepStrictEqual(t(none), [], none);
});
test('foods that name a listed allergy are found, others are not', () => {
  const f = H('peanut, egg').allergensIn;
  for (const [x, hit] of [['Peanut noodles', ['peanut']], ['Chicken satay', ['peanut']], ['French toast', ['egg']], ['Veggie omelet and PB. peanut butter', ['peanut', 'egg']],
    ['Eggplant pasta', []], ['Rice bowls', []], ['', []]]) assert.deepStrictEqual(f(x), hit, x);
  assert.deepStrictEqual(H("cow's milk").allergensIn('Cheese quesadilla'), ["cow's milk"]);
  assert.deepStrictEqual(H('strawberries').allergensIn('Yogurt with strawberry'), ['strawberries']);
  assert.deepStrictEqual(H('tree nuts').allergensIn('Pesto pasta'), ['nuts']);
});
test('eating a listed allergy is caught, asking about it is not', () => {
  assert.strictEqual(H('peanut, egg').atAllergen('She ate a bite of peanut butter'), 'peanut');
  assert.strictEqual(H('peanut, egg').atAllergen('When can she try eggs?'), '');
  assert.strictEqual(H('').atAllergen('She ate peanuts'), '');
});
test('a listed allergy or condition shows before the dose', () => {
  const C = new Function('fmtTime', 'fmtDay', 'ymd', 'say', 'BIRTH', 'growthData', between('function medKey(', '// Offers names used before') + 'return medCautions;')(String, String, String, x => x, null, []);
  const titles = (name, allergies, conditions = '') => C(name, [], { months: 76, lb: 46, weightDays: 5, allergies, conditions }, Date.now()).map(c => c.title);
  assert.ok(titles('Amoxicillin', ['amoxicillin']).includes('Listed allergy'));
  assert.ok(titles('Augmentin', ['penicillin']).includes('Listed allergy'));
  assert.ok(titles('Advil', ['motrin']).includes('Listed allergy'));
  assert.ok(!titles('Tylenol', ['amoxicillin', 'egg']).includes('Listed allergy'));
  const ask = 'Ask his doctor before giving this';
  assert.ok(titles('Motrin', [], 'asthma, autism').includes(ask));
  assert.ok(titles('Benadryl', [], 'asthma').includes(ask));
  assert.ok(!titles('Tylenol', [], 'asthma, autism').includes(ask));
  assert.ok(!titles('Motrin', [], 'autism').includes(ask));
});
test('fever advice follows the AAP ages', () => {
  const W = new Function('say', 'medChild', between('function sickWarnings(', '\n}\n') + '\n}\nreturn sickWarnings;')(x => x, () => ({ months: NaN }));
  const s = (...hoursAgo) => ({ entries: hoursAgo.map(h => ({ kind: 'temp', value: 100.6, at: new Date(Date.now() - h * 36e5).toISOString() })) });
  const text = (m, ...h) => W(s(...h), m).join(' ');
  assert.match(text(2, 1), /under 3 months.*right away/);
  assert.match(text(5, 1), /3 to 6 months.*today/);
  assert.match(text(5, 1, 30), /3 to 6 months.*today/);
  assert.match(text(8, 1), /under 2\..*more than 24 hours/);
  assert.match(text(NaN, 1), /under 3 months old, call the doctor right away/);
  assert.match(text(8, 1, 30), /has had a fever for more than 24 hours/);
  assert.doesNotMatch(text(30, 1, 30), /fever for more|under 2/);
  assert.match(text(30, 1, 80), /more than 3 days/);
  assert.match(text(NaN, 1, 30), /If he is under 2/);
});
test('sleep hours follow his age', () => {
  const S = new Function('say', between('function sleepNeed(', '\n}\n') + '\n}\nreturn sleepNeed;')((a, ...v) => a.reduce((o, x, i) => o + x + (v[i] ?? ''), ''));
  for (const [m, h] of [[5, '12 to 16'], [30, '11 to 14'], [50, '10 to 13'], [76, '9 to 12']]) assert.ok(S(m).includes(h), m);
  assert.doesNotMatch(S(2), /\d+ to/); assert.doesNotMatch(S(76), /naps/);
});
