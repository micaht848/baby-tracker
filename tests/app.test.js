// Tests for rules inside index.html. Run: node --test tests/app.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const between = (a, b) => { const i = html.indexOf(a), j = html.indexOf(b, i); assert.ok(i >= 0 && j > i, a); return html.slice(i, j); };

const emergencyKind = new Function(between('const EMERGENCY_WORDS', 'function emergencyAnswer') + 'return emergencyKind;')();
const SUGGESTED = new Function('const say = x => x;' + html.match(/const SUGGESTED = .*;/)[0] + 'return SUGGESTED;')();

test('questions that sound like an emergency are caught', () => {
  const cases = {
    'He is choking on food': '911',
    'He had a seizure at night': '911',
    'He hit his head playing and is vomiting': '911',
    "He won't wake up from his nap": '911',
    'He won’t wake up': '911', // the iPhone keyboard types curly apostrophes
    "he can't breathe": '911',
    'She is having trouble breathing': '911',
    'his lips are blue': '911',
    'his face is swelling after peanuts': '911',
    'HE STOPPED BREATHING': '911',
    'He swallowed a battery and is choking': '911',
    'fell down the stairs': '911',
    'He swallowed my medicine': 'poison',
    'He swallowed a button battery from a toy phone': 'poison',
    'he ate a laundry pod': 'poison',
    'He took my pills': 'poison',
    'I gave him too much Tylenol': 'poison',
    'he got into the bleach': 'poison',
    'he has a magnet in his nose': 'poison',
    'I want to kill myself': 'self',
  };
  for (const [q, kind] of Object.entries(cases)) assert.strictEqual(emergencyKind(q), kind, q);
});

test('everyday questions are not', () => {
  const everyday = [...SUGGESTED, 'He took his medicine, can he nap now?', 'Is it okay that he is eating berries?',
    'How do I get him to wake up earlier?', 'He is limping after soccer', 'How do I use soap in the bath?',
    'He hurt himself playing, will he remember?', 'What vitamins does he need?', 'Can he sleep without a night light?'];
  for (const q of everyday) assert.strictEqual(emergencyKind(q), null, q);
});

test('no birth date is written into the code', () => {
  assert.doesNotMatch(html, /BIRTH\s*=\s*new Date\(\d/);
  assert.doesNotMatch(html, /[Bb]orn (January|February|March|April|May|June|July|August|September|October|November|December) \d/);
});

const wording = (name, pronoun) => new Function('CHILD_NAME', 'PRONOUN', between('const SHE =', 'function say(') + 'return personal;')(name, pronoun);

test('wording follows the child', () => {
  const cases = [
    ["He's better", "She's better", "They're better"],
    ["Foods he's tried", "Foods she's tried", "Foods they've tried"],
    ['How much sleep does he need?', 'How much sleep does she need?', 'How much sleep do they need?'],
    ["He doesn't need every sign.", "She doesn't need every sign.", "They don't need every sign."],
    ['New food he hasn\'t tried', 'New food she hasn\'t tried', 'New food they haven\'t tried'],
    ["Track {name}'s mood", "Track Sam's mood", "Track Sam's mood"],
    ['so the win feels like his.', 'so the win feels like hers.', 'so the win feels like theirs.'],
    ['Takes clothes off by himself', 'Takes clothes off by herself', 'Takes clothes off by themselves'],
  ];
  for (const [he, she, they] of cases) {
    assert.strictEqual(wording('Sam', 'he')(he), he.replace('{name}', 'Sam'));
    assert.strictEqual(wording('Sam', 'she')(he), she);
    assert.strictEqual(wording('Sam', 'they')(he), they);
  }
});
