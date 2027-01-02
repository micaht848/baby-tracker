// Medicine label photos: what gets filled in and what stays blank. Run: node --test tests/label_photo.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const between = (a, b) => { const i = html.indexOf(a), j = html.indexOf(b, i); assert.ok(i >= 0 && j > i, a); return html.slice(i, j); };
const F = new Function(between('function medKey(', '// Time alone for today') + between('const DM =', '// What the label says for this child') +
  between('const DOSE_WORDS', '// Grey copies of the photo') + 'return { readMedLabel, mergeLabelReads, labelAmount, labelHours, medLabelFor };')();
const lines = (list, c = 95) => list.map(text => ({ text, words: text.split(' ').map(t => ({ t, c })) }));
const rx = (directions, name = 'AMOXICILLIN 400 MG/5 ML SUSP') => F.readMedLabel(lines(['SAMPLE PHARMACY 555-0100', 'Rx# 0000000', ...[].concat(directions), name, 'QTY: 100 ML REFILLS: 0']));
const dose = d => F.labelAmount(d).dose || '';

test('a clear prescription label is copied', () => {
  const r = rx(['GIVE 2.5 ML BY MOUTH EVERY 12', 'HOURS FOR 5 DAYS']);
  assert.deepStrictEqual([r.rx, r.name, r.strength, r.dose, r.hrs], [true, 'Amoxicillin', '400 mg per 5 mL', '2.5 mL', 12]);
  assert.strictEqual(r.directions, 'GIVE 2.5 ML BY MOUTH EVERY 12 HOURS FOR 5 DAYS');
});
test('amounts', () => {
  for (const [d, want] of [['GIVE 5 ML BY MOUTH', '5 mL'], ['GIVE 5ML (400 MG) BY MOUTH TWICE DAILY FOR 10 DAYS', '5 mL'], ['TAKE 1 TABLET DAILY', '1 tablet'], ['TAKE ONE-HALF TABLET', ''],
    ['INHALE 2 PUFFS EVERY 4 HOURS', '2 puffs'], ['TAKE ONE CAPSULE DAILY', '1 capsule'], ['GIVE 0.5 ML DAILY', '0.5 mL'], ['GIVE 1 TEASPOON DAILY', '']]) assert.strictEqual(dose(d), want, d);
});
test('a broken decimal, a range or two amounts never fill in a dose', () => {
  for (const d of ['GIVE 25 ML BY MOUTH', 'GIVE 75 ML', 'GIVE 2 5 ML', 'GIVE 2. 5 ML', 'GIVE 2 .5 ML', 'GIVE 2,5 ML', 'GIVE .5 ML', 'GIVE 05 ML', 'GIVE 5 TO 10 ML', 'GIVE 5-10 ML', 'TAKE 1 OR 2 TABLETS',
    'GIVE 5 ML ON DAY 1 THEN 2.5 ML DAILY', 'GIVE 5 MLL ON DAY 1 THEN 2.5 ML DAILY', 'GIVE 0 ML', 'GIVE SML', 'GIVE - ML', 'GIVE 100 MG/5 ML']) {
    assert.strictEqual(dose(d), '', d);
  }
});
test('hours only when the label says hours', () => {
  const h = d => F.labelHours(d).hrs;
  assert.deepStrictEqual(['EVERY 8 HOURS', 'EVERY 4-6 HOURS', 'EVERY 6 TO 8 HRS', 'TWICE DAILY', 'THREE TIMES A DAY', 'EVERY 2 HOURS', 'EVERY HOUR', 'EVERY 48 HOURS'].map(h), [8, 4, 6, null, null, null, null, null]);
});
test('words that read poorly are left out', () => {
  const l = lines(['RX 000', 'GIVE 5 ML BY MOUTH EVERY 6 HOURS', 'AMOXICILLIN 400 MG/5 ML']);
  l[1].words[1].c = 50; l[2].words[0].c = 50;
  const r = F.readMedLabel(l);
  assert.deepStrictEqual([r.dose, r.name, r.directions, r.unclear], ['', '', '', true]);
  assert.strictEqual(rx('GIVE 5 ML BY MOUTH EVERY HOURS').directions, '');
  assert.strictEqual(rx('GIVE 25 ML BY MOUTH').directions, '');
});
test('two reads that disagree leave a blank', () => {
  const a = rx('GIVE 5 ML EVERY 6 HOURS'), m = (x, y) => F.mergeLabelReads(x, y);
  assert.strictEqual(m(a, a).dose, '5 mL');
  const b = m(a, rx('GIVE 6 ML EVERY 8 HOURS', 'AMPICILLIN 400 MG/5 ML'));
  assert.deepStrictEqual([b.dose, b.hrs, b.name], ['', null, '']);
  assert.strictEqual(m(a, rx('GIVE 5 ML DAY 1 THEN 2.5 ML DAILY')).dose, '');
});
test('shop-bought medicine only gets a name, and mixed products keep their extra words', () => {
  const r = F.readMedLabel(lines(["Children's", 'TYLENOL', 'Acetaminophen Oral Suspension', '160 mg per 5 mL', 'Take 10 mL every 4 hours']));
  assert.deepStrictEqual([r.name, r.strength, r.dose, r.hrs], ["Children's Tylenol", '160 mg per 5 mL', '', null]);
  for (const more of ['COLD + FLU', 'EXTRA STRENGTH', 'PM', 'Chewables']) assert.strictEqual(F.medLabelFor(F.readMedLabel(lines(['TYLENOL', more, 'Acetaminophen'])).name), null, more);
  assert.strictEqual(F.readMedLabel(lines(['ACETAMINOPHEN 325 MG', 'DIPHENHYDRAMINE 25 MG'])).name, '');
  assert.deepStrictEqual([F.readMedLabel([]).name, F.readMedLabel(lines(['HAPPY BIRTHDAY'])).directions], ['', '']);
});
