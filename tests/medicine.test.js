// Medicine labels: doses, timing and warnings. Run: node --test tests/medicine.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const between = (a, b) => { const i = html.indexOf(a), j = html.indexOf(b, i); assert.ok(i >= 0 && j > i, a); return html.slice(i, j); };
const H = 36e5, NOW = new Date(2027, 0, 5, 19, 0).getTime();
const F = new Function('fmtTime', 'fmtDay', 'ymd', 'say', 'BIRTH', 'growthData', between('function medKey(', '// Offers names used before') +
  'return { medLabelFor, medIngredients, labelDose, labelTiming, medTiming, medCautions, MED_LABELS };')(
  t => new Date(t).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }).replace(/\s/g, ' '), t => 'day' + new Date(t).getDate(), d => d.toDateString(), x => x, null, []);
const kid = (months, lb, weightDays = 10) => ({ months, lb, weightDays });
const TWO = kid(30, 29);
const d = (name, h, extra = {}) => ({ name, at: NOW - h * H, end: NOW - h * H, timed: true, ...extra });
const t = (id, doses, child = TWO) => F.labelTiming(id, doses.sort((a, b) => b.end - a.end), child, NOW);

test('label charts match the printed rows, at every edge', () => {
  for (const id of ['acetaminophen', 'ibuprofen']) {
    for (const [lb, mo, ml] of [[24, 24, 5], [35.9, 47, 5], [36, 48, 7.5], [47.9, 71, 7.5], [48, 72, 10], [59, 107, 10], [60, 108, 12.5], [71, 131, 12.5], [72, 132, 15], [95.9, 143, 15]]) {
      assert.strictEqual(F.labelDose(id, kid(mo, lb)).ml, ml, `${id} ${lb} lb`);
      assert.strictEqual(F.labelDose(id, kid(mo)).ml, ml, `${id} ${mo} months`);
    }
    for (const c of [kid(23, 26), kid(30, 23.9), kid(23)]) { const r = F.labelDose(id, c); assert.ok(r.ask && !r.ml); }
    for (const c of [kid(144, 90), kid(130, 96)]) { const r = F.labelDose(id, c); assert.ok(r.check && !r.ml); }
  }
  assert.strictEqual(F.labelDose('cetirizine', kid(24)).ml, 2.5);
  assert.strictEqual(F.labelDose('cetirizine', kid(71, 50)).ml, 2.5);
  assert.strictEqual(F.labelDose('cetirizine', kid(72)).ml, 5);
  assert.ok(F.labelDose('cetirizine', kid(23)).ask);
  assert.ok(F.labelDose('diphenhydramine', kid(71, 50)).ask);
});
test('weight wins over age, a wrong or old weight never raises the dose', () => {
  assert.strictEqual(F.labelDose('ibuprofen', kid(30, 37)).ml, 7.5);
  assert.strictEqual(F.labelDose('ibuprofen', kid(50, 34)).ml, 5);
  assert.strictEqual(F.labelDose('ibuprofen', kid(30, 37, 200)).ml, 5);
  assert.strictEqual(F.labelDose('ibuprofen', kid(50, 34, 200)).ml, 5);
  for (const lb of [290, 64, 60]) assert.ok(!F.labelDose('ibuprofen', kid(30, lb)).ml, lb);
  assert.ok(!F.labelDose('ibuprofen', kid(50, 13)).ml); // kilograms typed as pounds
  assert.ok(!F.labelDose('ibuprofen', kid(NaN, 30)).ml);
});
test('only plain children\'s products get a label dose', () => {
  for (const [n, id] of [["Children's Tylenol", 'acetaminophen'], ['Children’s Tylenol', 'acetaminophen'], ['tylenol', 'acetaminophen'], ["Infants' Tylenol", 'acetaminophen'], ['Childrens Motrin', 'ibuprofen'], ["Children's Advil", 'ibuprofen'], ["Children's Zyrtec Allergy", 'cetirizine'], ['Benadryl', 'diphenhydramine']]) assert.strictEqual(F.medLabelFor(n), id, n);
  for (const n of ['Tylenol Cold', 'Tylenol PM', 'Tylenol Extra Strength', 'Zyrtec-D', 'Advil PM', "Infants' Motrin", "Infant's Advil", 'Infants ibuprofen drops', 'Amoxicillin', 'Junior Tylenol', '']) assert.strictEqual(F.medLabelFor(n), null, n);
  assert.deepStrictEqual(F.medIngredients('Tylenol Cold'), ['acetaminophen']);
});
test('next dose counts every name for the same medicine', () => {
  const r = t('acetaminophen', [d("Children's Tylenol", 5), d("Infants' Tylenol", 1)]);
  assert.strictEqual(r.big, 'Not before 10:00 PM'); assert.match(r.text, /same medicine \(acetaminophen\)/); assert.match(r.text, /2 logged in 24 hours\. The label's limit is 5/);
  assert.strictEqual(t('ibuprofen', [d('Advil', 5)]).big, 'Not before 8:00 PM');
  assert.strictEqual(t('ibuprofen', [d('Advil', 6)]).state, 'passed');
});
test('the 24-hour limit holds even when the hours have passed', () => {
  const five = [4.5, 9, 13, 17, 21].map(h => d('Tylenol', h));
  const r = t('acetaminophen', five); assert.strictEqual(r.state, 'wait'); assert.strictEqual(r.big, 'Not before 10:00 PM');
  assert.match(t('acetaminophen', [...five, d('Tylenol', 23)]).text, /Poison Control/);
});
test('a parent can lengthen the wait but not shorten it', () => {
  assert.strictEqual(t('ibuprofen', [d('Motrin', 5, { hrs: 4 })]).big, 'Not before 8:00 PM');
  assert.strictEqual(t('ibuprofen', [d('Motrin', 5, { hrs: 8 })]).big, 'Not before 10:00 PM');
});
test('doubt never gives a time as the headline', () => {
  for (const doses of [[d('Tylenol', 1, { timed: false })], [d('Tylenol', -2)], [d('Tylenol', 3), d('Fever syrup', 1)]]) { const r = t('acetaminophen', doses); assert.ok(!r.big, r.text); }
  assert.ok(t('acetaminophen', [d('Tylenol', 3), d('Amoxicillin', 1)]).big);
  assert.strictEqual(t('diphenhydramine', [d('Benadryl', 1)]).state, 'check');
  assert.strictEqual(t('acetaminophen', [d('Tylenol', 1)], kid(20, 25)).state, 'check');
});
test('one line per medicine, and unlisted ones keep the old rules', () => {
  const doses = [d("Infants' Tylenol", 1), d('Amoxicillin', 2, { hrs: 12 }), d("Children's Tylenol", 6), d('Motrin', 7)];
  const r = F.medTiming(doses, NOW - 30 * H, NOW, TWO);
  assert.deepStrictEqual(r.map(x => x.id || x.name), ['acetaminophen', 'Amoxicillin', 'ibuprofen']);
});
test('combination warnings', () => {
  const titles = (n, doses, c = TWO) => F.medCautions(n, doses, c, NOW).map(x => x.title);
  assert.deepStrictEqual(titles("Infants' Tylenol", [d("Children's Tylenol", 2)]), ['Same medicine as an earlier dose']);
  assert.deepStrictEqual(titles('Advil', [d('Motrin', 2)]), ['Same medicine as an earlier dose']);
  assert.deepStrictEqual(titles('Motrin', [d('Aleve', 2)]), ["Don't combine these"]);
  assert.deepStrictEqual(titles('Motrin', [d('Tylenol', 2)]), ['Using both fever medicines']);
  assert.deepStrictEqual(titles('Benadryl', [d('Zyrtec', 2)]), ['Two allergy medicines']);
  assert.deepStrictEqual(titles('Aspirin', []), ['Aspirin is not for children']);
  assert.deepStrictEqual(titles('Dimetapp cold', []), ['Not for his age']);
  assert.deepStrictEqual(titles('Motrin', [d('Aleve', 30)]), []);
  assert.deepStrictEqual(titles('Tylenol', [d('tylenol', 2)]), []);
});
test('nothing says a dose is allowed or safe, and every source is official', () => {
  const block = between('// ── MEDICINE LABELS', '// Offers names used before').replace(/^\s*\/\/.*$/gm, '');
  assert.doesNotMatch(block, /can give|ok to give|okay|\bsafe\b|dose allowed|you may/i);
  for (const m of Object.values(F.MED_LABELS)) for (const [, u] of m.src) assert.match(u, /^https:\/\/(dailymed\.nlm\.nih\.gov|www\.healthychildren\.org)\//);
});
