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
    ['How old is he?', 'How old is she?', 'How old are they?'],
    ['Is he sleeping safely?', 'Is she sleeping safely?', 'Are they sleeping safely?'],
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

// Doses: Meds and Sick day are read together.
const doseCode = between('function allDoses(', 'async function addMed') + between('function parseLocalDate', '\n}\n') + '\n}\n' + between('function ymd(', 'function getJSON');
const doses = (meds, sick, now, since = now) => new Function('meds', 'getSickDays', doseCode + '; return { allDoses, doseTiming };')(meds, () => sick);
const NOW = new Date(2027, 0, 5, 19, 0).getTime(), H = 3600e3;
const iso = h => new Date(NOW - h * H).toISOString();
const day = [{ start: iso(30), end: null, entries: [] }];
const sickDose = (value, h, intervalHrs) => ({ kind: 'dose', value, at: iso(h), intervalHrs });
const med = (name, h) => { const d = new Date(NOW - h * H); return { id: 1, name, date: `2027-01-0${d.getDate()}`, time: `${d.getHours()}:00`, dose: '5 ml' }; };
const timing = (meds, entries) => { const f = doses(meds, [{ ...day[0], entries }], NOW); return f.doseTiming(f.allDoses(NOW), NOW - 30 * H, NOW); };

test('a dose logged in Meds counts in Sick day', () => {
  assert.strictEqual(timing([], [sickDose('Tylenol', 5, 4)])[0].state, 'passed');
  const [t, ...rest] = timing([med('  tylenol ', 1)], [sickDose('Tylenol', 5, 4)]);
  assert.strictEqual(rest.length, 0);
  assert.strictEqual(t.state, 'wait');
  assert.match(t.text, /not before 10:00.PM\. Last dose 6:00.PM, based on the 4 hours you last set for it\./);
});

test('doubt never reads as clear to give', () => {
  const states = (...a) => timing(...a).map(t => t.state);
  // another name inside the hours set could be the same medicine
  assert.deepStrictEqual(states([med("Children's Tylenol", 1)], [sickDose('Tylenol', 5, 4)]), ['check', 'check']);
  assert.match(timing([med("Children's Tylenol", 1)], [sickDose('Tylenol', 3, 4)]).find(t => t.name === 'Tylenol').text, /count from that dose/);
  // outside the hours set it can't change the answer
  assert.ok(states([med('Vitamin D', 9)], [sickDose('Tylenol', 5, 4)]).includes('passed'));
  // no hours, no time, or a time that hasn't happened yet
  assert.deepStrictEqual(states([med('Motrin', 9)], []), ['check']);
  assert.deepStrictEqual(states([{ ...med('Tylenol', 1), time: '' }], [sickDose('Tylenol', 9, 4)]), ['check']);
  assert.deepStrictEqual(states([{ ...med('Tylenol', 1), date: '2027-01-06' }], [sickDose('Tylenol', 9, 4)]), ['check']);
  assert.deepStrictEqual(states([{ ...med('Tylenol', 1), date: 'x' }], [sickDose('Tylenol', 9, 4)]), ['check']);
});

test('doses from both places are listed newest first and nothing is rewritten', () => {
  const meds = [med('Motrin', 2)], sick = [{ ...day[0], entries: [sickDose('Tylenol', 1, 4), sickDose('Tylenol', 6, 4)] }], before = JSON.stringify([meds, sick]);
  assert.deepStrictEqual(doses(meds, sick).allDoses(NOW).map(d => d.name), ['Tylenol', 'Motrin', 'Tylenol']);
  assert.strictEqual(JSON.stringify([meds, sick]), before);
});

test('the app never says a dose is allowed', () => assert.doesNotMatch(html, /dose allowed/));

// The Meds form with a clock we control.
function medForm(start) {
  const f = {}, el = id => f[id] || (f[id] = { value: '', textContent: '' }), saved = [], clock = { t: start };
  class D extends Date { constructor(...a) { if (a.length) super(...a); else super(clock.t); } static now() { return clock.t; } }
  const code = between('let medTimeEdited', '// Coming back to an open page') + between('async function addMed', 'function deleteMed(') + doseCode;
  const api = new Function('document', 'Date', 'meds', 'getSickDays', 'setJSON', 'SUPABASE_URL', 'currentParent', 'alert', 'renderMeds',
    code.replace(/^function renderMeds\(\)[\s\S]*?^}\n/m, '') + ';return { openMeds, addMed, edit: () => { medTimeEdited = true; fillMedNow(); } };')(
    { getElementById: el }, D, saved, () => [], () => true, 'YOUR_SUPABASE_PROJECT_URL', 'dad', () => {}, () => {});
  return { ...api, el, saved, at: (h, m) => { clock.t = new Date(2027, 0, 5, h, m).getTime(); } };
}
test('a form left open saves the time of saving', async () => {
  const f = medForm(new Date(2027, 0, 5, 20, 5).getTime());
  f.openMeds(); f.el('med-name').value = 'Tylenol'; f.el('med-dose').value = '5 ml';
  f.at(22, 5); await f.addMed();
  assert.strictEqual(f.saved[0].time, '22:05');
});
test('a changed time is kept and shown, but not reused for the next dose', async () => {
  const f = medForm(new Date(2027, 0, 5, 22, 0).getTime());
  f.openMeds(); f.el('med-time').value = '21:00'; f.edit();
  assert.match(f.el('med-time-note').textContent, /time you set: 9:00/);
  f.at(23, 30); f.openMeds(); f.el('med-name').value = 'Motrin'; await f.addMed();
  assert.strictEqual(f.saved[0].time, '23:30');
  f.el('med-name').value = 'Motrin'; f.el('med-time').value = '21:00'; f.edit(); f.openMeds(); await f.addMed();
  assert.strictEqual(f.saved[0].time, '21:00');
});

test('only a chosen "Not yet" past the checklist age, or a flag, goes to the doctor list', () => {
  const f = age => new Function('getAgeMonths', between('function msAnswer', 'function msLeft') + 'return { msAnswer, msToDiscuss };')(() => age);
  const m = { range: [18, 24, 30] }, { msAnswer, msToDiscuss } = f(31);
  assert.deepStrictEqual([undefined, {}, { done: false, date: '2026-01-01' }, { done: true }, { done: false, ans: 'no' }, { done: true, ans: 'no' }].map(msAnswer), ['', '', '', 'yes', 'no', 'yes']);
  assert.deepStrictEqual([undefined, { done: false }, { ans: 'unsure' }, { done: true }, { ans: 'no' }, { flag: true }].map(d => msToDiscuss(m, d)), [false, false, false, false, true, true]);
  assert.strictEqual(f(20).msToDiscuss(m, { ans: 'no' }), false);
});

test('a bedtime or wake-up typed later lands on the right day', () => {
  const nightTime = new Function(between('function nightTime(', 'function setNightTime') + 'return nightTime;')();
  const at = (...a) => { const d = new Date(nightTime('2026-12-31', ...a)); return [d.getDate(), d.getHours(), d.getMinutes()]; };
  assert.deepStrictEqual(at('20:15', false), [31, 20, 15]);
  assert.deepStrictEqual(at('00:30', false), [1, 0, 30]);
  assert.deepStrictEqual(at('06:45', true), [1, 6, 45]);
  assert.strictEqual(nightTime('2026-12-31', '', true), null);
});

test('call buttons dial the number without its extension', () => {
  const telFor = new Function(between('function telFor(', 'function renderContacts') + 'return telFor;')();
  assert.strictEqual(telFor('+1 (555) 010-0100 ext. 12'), '+15550100100');
  assert.strictEqual(telFor('555-0100 x3'), '5550100');
  assert.strictEqual(telFor(''), '');
});

test('a time that another medicine may push later is never the headline', () => {
  const doubt = timing([med("Children's Tylenol", 1)], [sickDose('Tylenol', 2, 4)]).find(t => t.name === 'Tylenol');
  assert.strictEqual(doubt.big, '');
  assert.strictEqual(doubt.lead, 'Check both labels');
  assert.match(doubt.rest, /^Not before .*count from that dose/);
  assert.match(timing([], [sickDose('Tylenol', 2, 4)])[0].big, /^Not before/);
});

test('Lights out again keeps an evening bedtime but not a nap, and Undo restores what was there', () => {
  const again = (h, m, wakeH) => {
    const at = (hh, mm) => new Date(2026, 11, 30, hh, mm).toISOString();
    const n = { night: 'x', steps: { 'Lights out': true }, bedtime: at(h, m), wake: at(wakeH, 0) }, was = structuredClone(n), start = Date.now();
    const { lightsOut, undoLightsOut } = new Function('changeNight', 'nightKey', 'closeUndo', between('let lightsOutTap', '// The night he is still') + 'return { lightsOut, undoLightsOut };')((_, fn) => fn(n), () => 'x', () => {});
    lightsOut();
    assert.strictEqual(n.wake, null);
    const kept = n.bedtime === was.bedtime;
    if (!kept) assert.ok(new Date(n.bedtime) >= start);
    undoLightsOut('x');
    assert.deepStrictEqual(n, was);
    return kept;
  };
  assert.strictEqual(again(20, 0, 22), true);  // 8 PM, up 10 PM
  assert.strictEqual(again(0, 30, 2), true);   // after midnight
  assert.strictEqual(again(5, 45, 7), false);  // early-morning resettle
  assert.strictEqual(again(13, 0, 15), false); // nap
});

test('every sign the app lists under "Call 911" gets the call buttons in Ask', () => {
  const signs = new Function(between('const CALL_911_SIGNS', '\n];') + '\n]; return CALL_911_SIGNS;')();
  for (const s of signs) assert.strictEqual(emergencyKind(s), '911', s);
  const said = ['he has a purple rash that is spreading', 'no pee all day and sunken eyes', 'he is breathing fast and ribs pulling in', "she can't talk right", 'a red rash spread fast on his legs',
    'he hasn’t peed since this morning', 'crying with no tears', 'he is acting really strange', 'he seems confused and hot', 'his ribs are sucking in when he breathes', 'I think he is dehydrated', 'neck is stiff and he has a fever', 'purple spots on his legs and a fever'];
  for (const q of said) assert.strictEqual(emergencyKind(q), '911', q);
});

test('a double dose gets Poison Control', () => {
  for (const q of ['gave him two doses of motrin by accident', 'I accidentally gave her Tylenol twice', 'mom and I both gave him Tylenol by mistake', 'he got a second dose too soon', 'we double dosed him', 'i gave him tylenol twice', 'his mom already gave him tylenol and i gave him more', 'he had double the dose', 'gave him the wrong amount of medicine'])
    assert.strictEqual(emergencyKind(q), 'poison', q);
});

test('nearby everyday questions stay everyday', () => {
  const everyday = ['How do I treat a diaper rash?', 'He has a rash on his arm', 'When should he start to talk?', 'He is not talking much, is that normal?', 'He wants to talk in the car', 'How do I get him to pee in the potty?',
    'He peed twice today', 'How do we do two naps?', 'What helps when he has big tears at bedtime?', 'He had an accident at school', 'He had two accidents by mistake', 'How many doses of vaccine does he need?', 'He has a second dose of a vaccine due',
    'He runs fast, what sports fit?', 'How do I stay calm and breathe during a tantrum?', 'He is confused about sharing', 'Should I give him medicine twice a day?', 'I gave him his medicine twice a day like the doctor said', 'no pee accidents all day', 'his ribs show is he too thin', 'He is not potty trained and will not pee on the potty today'];
  const wrong = everyday.filter(q => emergencyKind(q));
  assert.deepStrictEqual(wrong, []);
});

test('the app is dark from 7 PM to 7 AM unless the phone is set', () => {
  const lookFor = new Function(between('function lookFor(', 'function applyLook') + 'return lookFor;')();
  assert.deepStrictEqual([6, 7, 18, 19].map(h => lookFor(null, h)), ['night', 'day', 'day', 'night']);
  assert.deepStrictEqual([lookFor('day', 23), lookFor('night', 12)], ['day', 'night']);
});

test('the clock tape shows now and the last dose, never a time for the next one', () => {
  const clockTape = new Function('document', 'fmtTime', between('function tapeWidth(', 'function updateTape') + 'return clockTape;')({ getElementById: () => ({ clientWidth: 390 }) }, () => 'NOW');
  const now = new Date(2026, 11, 30, 20, 5).getTime(), dose = now - 36e5;
  const svg = clockTape(now, 420, 15, 60, dose - 50 * 6e4, dose);
  assert.deepStrictEqual([...svg.matchAll(/<text[^>]*>([^<]*)</g)].map(m => m[1]), ['9', '10', '11', '12', '1', 'Dose', 'NOW']);
});

test('the tape never marks an older dose when the newest one is in doubt', () => {
  const tapeDose = new Function(between('function doseInFuture(', 'function updateTape') + 'return tapeDose;')();
  const now = Date.now(), old = { timed: true, at: now - 4 * 36e5, end: now - 4 * 36e5 };
  assert.strictEqual(tapeDose([old], now), old.at);
  assert.strictEqual(tapeDose([{ timed: false, at: now - 8 * 36e5, end: now }, old], now), 0);
  assert.strictEqual(tapeDose([{ timed: true, at: now + 2 * 36e5, end: now + 2 * 36e5 }, old], now), 0);
  assert.strictEqual(tapeDose([], now), 0);
});

require('./shell.test.js'); // the same run also checks Talk and Help
