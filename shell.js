// The five tabs: Home, Talk, Help, Play and More. They sit on top of the pages in index.html and use the same saved records.
// Loaded before the script in index.html, so everything here runs later, when the app calls it.
//
// What is saved here, all new. Nothing older is moved or rewritten:
//   day-log     newest first: { id, at, kind, by, oz?, text? }  kind: fed, ate, asleep, awake, diaper, note, read
//   todo        { id, text, done } where done is the day it was ticked, or ''
//   potty-tries { at, parent }              sat on the potty, nothing happened. Kept apart from potty-log on purpose.
//   potty-step  the last "How to start" step he opened, 1 to 5
//   own-play    { id, title, added }
//   play-ticks  { '2027-01-02': ['Peek-a-boo'] }, the last 30 days
//   ready       { cup:{ a:'later'|'yes', at } } answers to "Ready to try ...?"
// Potty stays in potty-log and bedtime in sleep-log, where the older pages already read them.
const MAIN_TABS = ['home', 'talk', 'help', 'play', 'books', 'toys', 'more', 'settings'];
const ICONS = {
  feed: 'M9 8h6l1 3v8a2 2 0 0 1-2 2h-4a2 2 0 0 1-2-2v-8zM10 8V6a2 2 0 0 1 4 0v2M8 14h4M8 17h4',
  diaper: 'M3 7h18v3a9 9 0 0 1-5.5 8h-7A9 9 0 0 1 3 10zM3 11c4 0 6 3 6 7M21 11c-4 0-6 3-6 7',
  sleep: 'M20 14A8.5 8.5 0 1 1 10 4a7 7 0 0 0 10 10',
  cry: 'M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0M7.5 10l2 1M16.5 10l-2 1M9 17c1-2.5 5-2.5 6 0M6.5 14v1.5',
  hot: 'M10 14V5a2 2 0 0 1 4 0v9a4 4 0 1 1-4 0M12 9v8M18 6h2M18 10h2',
  home: 'M4 11l8-7 8 7v9h-5v-6H9v6H4z',
  talk: 'M12 3a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3M6 11a6 6 0 0 0 12 0M12 17v4M9 21h6',
  help: 'M12 21a9 9 0 1 0-9-9c0 1.6.4 3 1 4.3L3 21l4.7-1A9 9 0 0 0 12 21M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .7-1 1.5M12 16.5v.01',
  play: 'M5 13h6v7H5zM13 13h6v7h-6zM9 5h6v7H9z',
  more: 'M4 7h16M4 12h16M4 17h16',
  bath: 'M3 12h18v2a6 6 0 0 1-6 6H9a6 6 0 0 1-6-6zM6 12V6a2.5 2.5 0 0 1 5 0',
  hurt: 'M4.5 13.5l9-9a4.2 4.2 0 0 1 6 6l-9 9a4.2 4.2 0 0 1-6-6M9 9l6 6M12 11v.01M12 13v.01',
  me: 'M12 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8M4 21c0-4 3.5-6.5 8-6.5s8 2.5 8 6.5',
  hit: 'M12 3l2 5 5-2-2 5 5 2-5 2 1 5-5-2-3 4-2-5-5 1 3-4-4-3 5-1-1-5 4 3z',
  heart: 'M12 20s-8-5-8-10.5A4.5 4.5 0 0 1 12 7a4.5 4.5 0 0 1 8 2.5C20 15 12 20 12 20',
  cloud: 'M7 18a4 4 0 0 1-.5-8 5.5 5.5 0 0 1 10.7-.5A4.3 4.3 0 0 1 17 18z',
  plate: 'M5 3v6a2 2 0 0 0 4 0V3M7 11v10M16 3c-2 2-2 6 0 9v9',
  potty: 'M6 4v8M5 12h14a7 7 0 0 1-5 6.5V21H9v-2.5A7 7 0 0 1 5 12',
  phone: 'M6 4h3l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v3a2 2 0 0 1-2 2A14 14 0 0 1 4 6a2 2 0 0 1 2-2',
  go: 'M9 5l7 7-7 7', back: 'M15 5l-7 7 7 7', tick: 'M5 12l5 5 9-10', send: 'M5 12h14M13 6l6 6-6 6',
  alert: 'M12 4L2.500 20.500h19zM12 10v5M12 17.800v.01', no: 'M6 6l12 12M18 6L6 18',
  camera: 'M4 8h4l2-2h4l2 2h4v11H4zM12 10a3.2 3.2 0 1 0 0 6.400 3.200 3.200 0 0 0 0-6.400'
};
const svg = (name, size = 24) => `<svg class="ico" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${ICONS[name]}"/></svg>`;
const srcLink = k => HELP_SRC[k] ? `<a class="src" href="${escHtml(HELP_SRC[k][1])}" target="_blank" rel="noopener">From ${escHtml(HELP_SRC[k][0].replace(/^(AAP|Canadian)/, 'the $1'))}</a>` : '';

// ── TIME IN WORDS ─────────────────────────────
function spanWords(ms) {
  const m = Math.max(0, Math.round(ms / 6e4));
  return m < 60 ? m + ' min' : m < 1440 ? Math.floor(m / 60) + ' hr' + (m % 60 ? ' ' + m % 60 + ' min' : '') : Math.floor(m / 1440) + (m < 2880 ? ' day' : ' days');
}
function agoWords(at, now = Date.now()) { const ms = now - new Date(at).getTime(); return ms < 12e4 ? 'just now' : spanWords(ms) + ' ago'; }

// ── THE DAY LOG ───────────────────────────────
const DAY_KINDS = { fed: 'Fed', ate: 'Ate', asleep: 'Fell asleep', awake: 'Woke up', diaper: 'Diaper', potty: 'Potty', try: 'Tried the potty', note: 'Note', read: 'Read together' };
const DAY_KEEP = 6000; // well over a year of a newborn's days
function getDayLog() { const l = getJSON('day-log', []); return Array.isArray(l) ? l.filter(e => e && DAY_KINDS[e.kind] && !isNaN(new Date(e.at))) : []; }
function setDayLog(l) { return setJSON('day-log', l.sort((a, b) => new Date(b.at) - new Date(a.at)).slice(0, DAY_KEEP)); }
const isNight = d => { const h = new Date(d).getHours(); return h >= 17 || h < 5; };
// Sleep also shows on the Bedtime page, which keeps one bedtime and one wake-up a night. Falling asleep in the evening or
// at night is the night's bedtime (the first one counts); waking ends it. Returns what that night held before, for Undo.
function mirrorSleep(kind, at) {
  const log = getSleepLog(), t = new Date(at);
  let key;
  if (kind === 'asleep') { if (!isNight(t)) return null; key = nightKey(t); }
  else {
    const open = [...log].reverse().find(x => x.bedtime && !x.wake && new Date(x.bedtime) <= t && t - new Date(x.bedtime) < 20 * 36e5);
    if (!open) return null;
    key = open.night;
  }
  let n = log.find(x => x.night === key);
  const before = n ? JSON.stringify(n) : '';
  if (!n) { n = { night: key, steps: {}, bedtime: null, wake: null }; log.push(n); log.sort((a, b) => a.night.localeCompare(b.night)); }
  if (kind === 'asleep') {
    const h = n.bedtime ? new Date(n.bedtime).getHours() : 12;
    if (h >= 5 && h < 17) n.bedtime = t.toISOString();
    n.wake = null; n.steps = { ...n.steps, 'Lights out': true };
  } else n.wake = t.toISOString();
  saveSleepLog(log);
  return { key, before };
}
function unmirrorSleep(was) {
  if (!was) return;
  const log = getSleepLog().filter(x => x.night !== was.key);
  if (was.before) log.push(JSON.parse(was.before));
  saveSleepLog(log.sort((a, b) => a.night.localeCompare(b.night)));
}
// Saves one or more things at once. Returns what to show and how to take it all back, or null if the phone is full.
function saveDay(list) {
  const undo = [], saved = [], now = Date.now();
  for (const [i, x] of list.entries()) {
    const at = new Date(Math.min(now, x.at || now)).toISOString();
    if (x.kind === 'potty' && x.text === 'tried') {
      if (!setJSON('potty-tries', [{ at, parent: currentParent }, ...getPottyTries()].slice(0, 2000))) break;
      undo.push(() => { const l = getPottyTries(), n = l.findIndex(t => t.at === at); if (n >= 0) { l.splice(n, 1); setJSON('potty-tries', l); } });
      saved.push({ id: 't' + at, at, kind: 'try' });
      continue;
    }
    if (x.kind === 'potty') {
      const e = { at, kind: x.text || 'pee', parent: currentParent }, log = getPottyLog();
      log.push(e); log.sort((a, b) => a.at < b.at ? 1 : -1);
      if (!setJSON('potty-log', log.slice(0, 2000))) break;
      undo.push(() => { const l = getPottyLog(), n = l.findIndex(p => p.at === e.at && p.kind === e.kind); if (n >= 0) { l.splice(n, 1); setJSON('potty-log', l); } });
      saved.push({ id: 'p' + at, at, kind: 'potty', text: e.kind });
      continue;
    }
    const log = getDayLog(); let id = now + i; while (log.some(e => e.id === id)) id++;
    const e = { id, at, kind: x.kind, by: currentParent, ...(x.oz ? { oz: x.oz } : {}), ...(x.text ? { text: String(x.text).slice(0, 300) } : {}) };
    if (!setDayLog([...log, e])) break;
    const was = x.kind === 'asleep' || x.kind === 'awake' ? mirrorSleep(x.kind, at) : null;
    undo.push(() => { setDayLog(getDayLog().filter(y => y.id !== id)); unmirrorSleep(was); });
    saved.push(e);
  }
  return saved.length ? { saved, undo: () => undo.reverse().forEach(f => f()) } : null;
}
function changeDay(id, patch) {
  const log = getDayLog(), e = log.find(x => x.id === id);
  if (!e) return;
  // A bedtime or wake-up on the Bedtime page that came from this entry moves with it.
  if (patch.at || patch.kind || patch.gone) {
    const s = getSleepLog(), n = s.find(x => x.bedtime === e.at || x.wake === e.at), to = patch.gone || (patch.kind && patch.kind !== e.kind) ? null : patch.at || e.at;
    if (n) { if (n.bedtime === e.at) { n.bedtime = to; if (!to) n.steps = { ...n.steps, 'Lights out': false }; } if (n.wake === e.at) n.wake = to; saveSleepLog(s); }
  }
  if (patch.gone) return setDayLog(log.filter(x => x !== e));
  const was = e.kind;
  Object.assign(e, patch);
  for (const k of ['oz', 'text']) if (!e[k]) delete e[k];
  setDayLog(log);
  if (patch.kind && patch.kind !== was && (e.kind === 'asleep' || e.kind === 'awake')) mirrorSleep(e.kind, e.at);
}
// Everything that happened, newest first, from the day log, the potty log and the Bedtime page.
function dayEvents() {
  const out = getDayLog(), near = (k, at) => out.some(e => e.kind === k && Math.abs(new Date(e.at) - new Date(at)) < 12e4);
  const add = [];
  getSleepLog().forEach(n => {
    if (n.bedtime && !near('asleep', n.bedtime)) add.push({ id: 's' + n.night, at: n.bedtime, kind: 'asleep', from: 'bedtime' });
    if (n.wake && !near('awake', n.wake)) add.push({ id: 'w' + n.night, at: n.wake, kind: 'awake', from: 'bedtime' });
  });
  getPottyLog().forEach((p, i) => add.push({ id: 'p' + i, at: p.at, kind: 'potty', text: p.kind, by: p.parent, from: 'potty' }));
  getPottyTries().forEach((t, i) => add.push({ id: 't' + i, at: t.at, kind: 'try', by: t.parent, from: 'potty' }));
  return [...out, ...add].filter(e => !isNaN(new Date(e.at))).sort((a, b) => new Date(b.at) - new Date(a.at));
}
function lastDay(list, ...kinds) { const now = Date.now() + 6e4; return list.find(e => kinds.includes(e.kind) && new Date(e.at) <= now) || null; }
function dayWords(e) { return e.kind === 'note' ? e.text || 'Note' : DAY_KINDS[e.kind] + (e.oz ? ', ' + e.oz + ' oz' : '') + (e.text ? ', ' + e.text : ''); }

// ── WHO HE IS ─────────────────────────────────
function ageMo() { return BIRTH ? Math.max(0, getAgeMonths()) : null; }
// Without a saved birthday, Help asks how old he is and remembers the answer until the app is closed.
let heardAge = null;
const helpMo = () => ageMo() ?? heardAge;
const isBaby = () => { const m = ageMo(); return m != null && m < 12; };
const isBig = () => { const m = ageMo(); return m != null && m >= 48; };
// What the third box on Home counts: 'diaper', 'potty' or ''. Settings can say; otherwise it goes by age and the Potty page.
function diaperMode() {
  const set = localStorage.getItem('diaper-track') || '', stage = getPottyStage(), mo = ageMo();
  if (set === 'off') return '';
  if (set) return set;
  if (stage === 'starting' || stage === 'day') return 'potty';
  if (stage === 'night') return '';
  if (mo != null && mo >= 48) return '';
  return pottyView() === 'training' && (mo == null || mo >= 18) ? 'potty' : 'diaper';
}
function helpFacts() {
  const now = Date.now(), ev = dayEvents(), ate = lastDay(ev, 'fed', 'ate'), ch = lastDay(ev, 'diaper'), sl = lastDay(ev, 'asleep', 'awake');
  const fresh = e => e && now - new Date(e.at) < 864e5;
  const dose = medTiming(allDoses(now), now - 864e5, now).map(t => `${escHtml(t.name)}: ${escHtml(formatTimingLine(t))}`).join(' ');
  return { mo: helpMo(), rough: ageMo() == null, ate: fresh(ate) ? agoWords(ate.at, now) : '', changed: fresh(ch) ? agoWords(ch.at, now) : '', awake: fresh(sl) && sl.kind === 'awake' ? spanWords(now - new Date(sl.at)) : '', meds: dose, in10: fmtTime(now + 6e5), potty: pottyView() };
}

// ── MOVING AROUND ─────────────────────────────
// The way back is the way he came: [{ tab, arg }], starting at one of the five tabs.
let trail = [{ tab: 'home', arg: '' }], guideId = '', areaName = '';
function noteTrail(tab, arg, isBack) {
  if (MAIN_TABS.includes(tab)) trail = [{ tab, arg: '' }];
  else if (isBack) { while (trail.length > 1 && trail[trail.length - 1].tab !== tab) trail.pop(); if (trail[trail.length - 1].tab !== tab) trail.push({ tab, arg }); }
  else {
    const top = trail[trail.length - 1];
    if (top.tab !== tab || top.arg !== arg) trail.push({ tab, arg });
    if (trail.length > 30) trail.splice(1, 1);
  }
}
function goBack() {
  if (trail.length < 2) return showTab('home');
  trail.pop();
  const to = trail[trail.length - 1];
  showTab(to.tab, { isBack: true, arg: to.arg });
}
const TAB_OF = { home: 'home', today: 'home', thisweek: 'home', talk: 'talk', help: 'help', guide: 'help', area: 'help', chat: 'help', play: 'play', books: 'play', toys: 'play', cover: 'play' };
// A page opened from Home keeps Home lit; the same page opened from More lights More.
function markTab(tab) {
  const on = (tab === 'cover' && coverNow && coverNow.kind === 'safe' ? TAB_OF[trail[0].tab] || 'more' : TAB_OF[tab]) || (MAIN_TABS.includes(tab) ? 'more' : TAB_OF[trail[0].tab] || 'more');
  document.querySelectorAll('#cmd-bar .tab-btn').forEach(b => { const is = b.dataset.tab === on; b.classList.toggle('on', is); if (is) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current'); });
}
function openGuide(id) { guideId = id; if (/^ps\d$/.test(id)) store('potty-step', id[2]); showTab('guide', { arg: id }); }
function openArea(name) { areaName = name; showTab('area', { arg: name }); }
// What a button in Help does. See the note above HELP_GUIDES.
function helpDo(what) {
  const [kind, x] = what.split(':');
  if (what === 'home') return showTab('home');
  if (what === 'back') return goBack();
  if (what === 'sos') return showTab('emergency');
  if (what === 'call') return callDoctor();
  if (kind === 'tab') return showTab(x);
  if (kind === 'sheet') return openSheet(x);
  if (kind === 'potty') { setPottyStage(x); return showTab('potty'); }
  if (kind === 'log') { showTab('home'); return quickSave(x === 'diaper' ? 'went' : x === 'asleep' || x === 'awake' ? 'rest' : 'food', x); }
  openGuide(what);
}
// ── HOW OLD IS HE? ────────────────────────────
// Advice for a toddler can be wrong for a newborn, so with no birthday saved Help asks first.
let afterAge = null;
function hearAge(text) { if (ageMo() == null) heardAge = saidAge(text) ?? heardAge; }
// What Help has for some words. With no age it looks at every age, only to know whether to ask.
function helpHits(mo, x) {
  const potty = diaperMode() === 'potty';
  return mo != null ? helpTopics(mo, x, potty) : HELP_ASK_AGE.flatMap(([, m]) => helpTopics(m, x, potty));
}
function askAge(then) { afterAge = then; showTab('help'); }
function answerAge(mo) { heardAge = mo; const go = afterAge; afterAge = null; if (go) go(); else renderHelp(); }
function askAgeHtml() {
  return `<h2 class="big-h">${say('How old is he?')}</h2><p class="quiet">The right help depends on age.</p>
    ${HELP_ASK_AGE.map(([t, mo]) => `<button type="button" class="soft-btn wide" onclick="answerAge(${mo})">${t}</button>`).join('')}
    <button type="button" class="link" onclick="openBirthday()">${say('Save his birthday so I stop asking')}</button>`;
}
function openBirthday() { showTab('settings'); if (document.getElementById('set-body-child').hidden) toggleSettingsRow('child'); document.getElementById('settings-birth-input').focus(); }
// The doctor saved in Contacts, if there is one with a number.
function doctorContact() { return contacts.find(c => c.phone && /\b(dr|doctor|pediatric\w*|paediatric\w*|clinic|physician)\b/i.test(c.name + ' ' + (c.notes || ''))) || null; }
function callDoctor() {
  const d = doctorContact(), tel = d && telFor(d.phone);
  if (tel) { location.href = 'tel:' + String(tel).replace(/^tel:/, ''); return; }
  openGuide('nodoc');
}
// Saved as a contact called Doctor, where every "Call the doctor" button finds it. Returns false if it isn't a number.
function saveDoctor(phone) {
  const tel = telFor(phone);
  if (tel.replace(/\D/g, '').length < 7) return false;
  const old = contacts.find(c => !c.phone && /\b(dr|doctor|pediatric\w*|paediatric\w*|clinic|physician)\b/i.test(c.name + ' ' + (c.notes || '')));
  contacts = old ? contacts.map(c => c === old ? { ...c, phone } : c) : [...contacts, { name: 'Doctor', phone, notes: '', id: Date.now() }];
  setJSON('contacts', contacts); renderContacts();
  return true;
}
function callNewDoctor() {
  const i = document.getElementById('doc-phone'), phone = i.value.trim().slice(0, 40);
  if (!saveDoctor(phone)) { document.getElementById('doc-err').textContent = 'Type the whole number.'; return i.focus(); }
  callDoctor();
}
// No number saved yet: one box, one button. Under 3 months with a fever, the AAP says to go to the emergency room.
function noDoctorHtml() {
  const mo = helpMo();
  return `<div class="guide-top"><h2>${say("What's the doctor's number?")}</h2><p>It may be on your hospital papers or insurance card. Many offices have a nurse who answers after hours.</p>
      <p>${mo == null || mo < 3 ? say("Can't reach them? Under 3 months, go to the emergency room for a fever of 100.4°F or higher.") : say('Go to the emergency room for a fever with a stiff neck, trouble breathing, extreme sleepiness, or a sudden purple rash.')}</p>${srcLink('er')}</div>
    <label class="form-label" for="doc-phone">Doctor's phone number</label><input class="form-input" id="doc-phone" type="tel" inputmode="tel" autocomplete="off" maxlength="40" placeholder="e.g. (555) 123-4567" onkeydown="if(event.key==='Enter')callNewDoctor()" />
    <p class="field-err" id="doc-err" role="alert"></p>
    <div class="guide-btns"><button type="button" class="dark-btn wide" onclick="callNewDoctor()">Call and save</button><a class="soft-btn wide" href="tel:911">Call 911</a></div>`;
}

// ── HOME ──────────────────────────────────────
let quick = null; // the last one-tap save: { tile, undo }
function quickSave(tile, kind, text) {
  const r = saveDay([{ kind, ...(text ? { text } : {}) }]);
  quick = r && { tile, undo: r.undo };
  renderHome();
}
function quickUndo() { if (quick) quick.undo(); quick = null; renderHome(); }
function homeBox(o) {
  const mine = quick && quick.tile === o.id;
  return `<div class="box ${o.cls || ''}"><button type="button" class="box-top" onclick="${o.open || "todayTab='log';showTab('today')"}"><span class="box-lbl">${o.label}</span><span class="box-big">${o.big}</span>${o.sub ? `<span class="box-sub">${o.sub}</span>` : ''}</button>
    ${o.pick && !mine ? `<div class="box-pick two-by-two">${o.pick.map(([t, k]) => `<button type="button" onclick="quickSave('went','potty','${k}')">${t}</button>`).join('')}</div>`
      : `<button type="button" class="box-btn" onclick="${mine ? 'quickUndo()' : o.tap}">${mine ? 'Saved. Undo' : o.btn}</button>`}</div>`;
}
const POTTY_PICK = [['Pee', 'pee'], ['Poop', 'poop'], ['Nothing yet', 'tried'], ['Accident', 'accident']];
function homeBoxes(ev, now) {
  const mode = diaperMode(), mo = ageMo(), ate = lastDay(ev, 'fed', 'ate'), sl = lastDay(ev, 'asleep', 'awake'), day = 864e5;
  const since = (e, tail) => !e ? 'Not yet' : now - new Date(e.at) < 12e4 ? 'Just now' : spanWords(now - new Date(e.at)) + tail;
  const dinner = nextDinner(), due = ate && mo != null && mo < 1 && localStorage.getItem('feed-hint') !== 'off' && now - new Date(ate.at) < day ? new Date(ate.at).getTime() + 3 * 36e5 : 0;
  const next = isBig() ? upcomingEvents(1).find(e => !e.time || new Date(e.date + 'T' + e.time) > now) : null;
  const foodSub = due ? (due > now ? 'Try a feed by ' + fmtTime(due) + '.' : 'Time to offer a feed.') : dinner && dinner.recipe != null ? dinner.text + '.' : '';
  let out = next ? `<div class="box feed"><button type="button" class="box-top" onclick="showTab('calendar')"><span class="box-lbl">Next up</span><span class="box-big">${escHtml(next.title)}${next.time ? ' at ' + fmtClock(next.time) : ''}</span><span class="box-sub">${next.date === ymd() ? 'Today' : 'Tomorrow'}${next.location ? ', ' + escHtml(next.location) : ''}</span></button></div>`
    : homeBox({ id: 'food', cls: 'feed', label: 'Last ate', big: since(ate, ' ago'), sub: foodSub, btn: say('He just ate'), tap: `quickSave('food','${mo != null && mo < 6 ? 'fed' : 'ate'}')` });
  // A nap or night nobody closed is not "asleep for 3 days".
  const live = sl && now - new Date(sl.at) < 20 * 36e5 ? sl : null, down = !!live && live.kind === 'asleep';
  const small = [homeBox({ id: 'rest', label: !live ? 'Sleep' : down ? 'Asleep' : 'Awake', big: !live ? 'Not saved' : since(live, ''), btn: down ? say('He woke up') : say("He's asleep"), tap: `quickSave('rest','${down ? 'awake' : 'asleep'}')` })];
  if (isBig()) {
    const read = ev.find(e => e.kind === 'read' && ymd(new Date(e.at)) === ymd());
    small.push(homeBox({ id: 'read', label: 'Reading', big: read ? 'Done' : '10 min', btn: 'We read', tap: `quickSave('read','read')`, open: "showTab('books')" }));
  } else if (mode) {
    const went = lastDay(ev, ...(mode === 'potty' ? ['potty', 'diaper'] : ['diaper']));
    small.push(homeBox(mode === 'potty' ? { id: 'went', label: 'Potty', big: since(went, ' ago'), sub: pottyDue(now) ? 'Want to try?' : '', pick: POTTY_PICK, open: "showTab('potty')" }
      : { id: 'went', label: 'Diaper', big: since(went, ' ago'), btn: say('Changed him'), tap: `quickSave('went','diaper')` }));
  }
  return out + `<div class="box-pair${small.length < 2 ? ' one' : ''}">${small.join('')}</div>` + (due ? srcLink('eat') : '');
}
// One line under the boxes: a question when he may be ready for something, or this week's idea.
function readyAsk() {
  const mo = ageMo(), said = getJSON('ready', {}), month = 30 * 864e5;
  if (mo == null) return null;
  const open = k => !said[k] || (said[k].a === 'later' && Date.now() - new Date(said[k].at) > month);
  if (mo >= 6 && mo < 12 && open('cup')) return { k: 'cup', text: 'Ready to try a cup?', yes: "openGuide('cup')" };
  if (mo >= 18 && mo < 48 && getPottyStage() === 'none' && !getPottyLog().length && open('potty')) return { k: 'potty', text: 'Ready for the potty?', yes: "showTab('potty')", label: 'Check' };
  return null;
}
function answerReady(k, a) { const s = getJSON('ready', {}); s[k] = { a, at: new Date().toISOString() }; setJSON('ready', s); }
function answerPronoun(p) { setChild('child-pronoun', p); location.reload(); } // every page words itself once, as it opens
function homeTip() {
  if (getChild('child-name') && !getChild('child-pronoun')) return `<div class="tip"><span>Say he, she or they for ${escHtml(getChild('child-name'))}?</span>${[['he', 'He'], ['she', 'She'], ['they', 'They']].map(([k, t]) => `<button type="button" class="chip-btn sel" onclick="answerPronoun('${k}')">${t}</button>`).join('')}</div>`;
  const r = readyAsk();
  if (r) return `<div class="tip"><span>${r.text}</span><button type="button" class="chip-btn" onclick="answerReady('${r.k}','later');renderHome()">Not yet</button><button type="button" class="chip-btn sel" onclick="answerReady('${r.k}','yes');${r.yes}">${r.label || 'Yes'}</button></div>`;
  const n = NUDGES[homeActionIndex()];
  if (!n) return '';
  const done = getWeeklyDone()[weekKey(new Date())];
  return `<div class="tip"><span>${done ? 'This week is done.' : 'Try this week: ' + escHtml(n.title.charAt(0).toLowerCase() + n.title.slice(1))}</span><button type="button" class="chip-btn sel" onclick="showTab('thisweek')">See it</button></div>`;
}
function homeRows() {
  const rows = [], now = Date.now(), sick = activeSickDay();
  const row = (a, b, go) => rows.push(`<button type="button" class="row" onclick="${go}"><span class="row-a">${a}</span><span class="row-b">${b}</span>${svg('go', 20)}</button>`);
  if (sick) { const t = sick.entries.find(e => e.kind === 'temp'); row('Sick day', t ? escHtml(t.value) + '°F at ' + whenLabel(new Date(t.at).getTime()) : 'Since ' + fmtDay(sick.start), "showTab('sick')"); }
  medTiming(allDoses(now), now - 864e5, now).forEach(t => {
    // A warning can't be cut to a few words, so it gets its own full line under the name.
    const over = /more than the label allows|Call Poison Control/.test(t.rest || t.text || '');
    row(escHtml(t.name), over ? `<strong class="red">${escHtml(formatTimingLine(t))}</strong>` : escHtml(t.big || t.lead || (t.state === 'passed' ? 'Last dose ' + doseWhen(allDoses(now).find(d => medKey(d.name) === medKey(t.name)) || { at: now }, now) : 'Check the label')), "showTab('meds')");
  });
  comingUpItems().filter(i => i.tab !== 'sick' && i.recipe == null && i.tab !== 'meals').slice(0, 2).forEach(i =>
    rows.push(`<button type="button" class="row" onclick="${i.moment ? `openMoment('${i.moment}')` : `showTab('${i.tab}')`}"><span class="row-a">${i.text}</span>${svg('go', 20)}</button>`));
  if (checkinDue()) row('How are you doing?', 'Check in', "dadSubTab='checkin';showTab('dad')");
  return rows.length ? `<div class="rows">${rows.join('')}</div>` : '';
}
function renderHome() {
  const el = document.getElementById('home-content');
  if (!el) return;
  const now = Date.now(), ev = dayEvents(), left = getTodos().filter(t => !t.done || t.done === ymd()).sort((a, b) => !!a.done - !!b.done).slice(0, 2);
  el.innerHTML = homeBoxes(ev, now) + homeTip() +
    `<div class="head-row"><h2>Left to do today</h2><button type="button" class="link" onclick="todayTab='todo';showTab('today')">${getTodos().length ? 'See all' : 'Add one'}</button></div>` +
    (left.length ? left.map(t => todoRow(t, 'renderHome')).join('') : '<p class="quiet">Nothing on your list.</p>') + homeRows() + backupReminderHtml();
}
let homeTimer = 0;
function startHomeClock() { clearInterval(homeTimer); homeTimer = setInterval(() => { if (document.hidden) return; if (activeTab === 'home') renderHome(); if (activeTab === 'talk' && talk.mode === 'idle' && document.activeElement?.id !== 'talk-input') renderTalk(); }, 3e4); }

// ── TO DO AND PAST DAYS ───────────────────────
function getTodos() { const l = getJSON('todo', []); return Array.isArray(l) ? l.filter(t => !t.done || t.done === ymd()) : []; }
function todoRow(t, redraw) {
  return `<button type="button" class="tick-row${t.done ? ' on' : ''}" aria-pressed="${!!t.done}" onclick="tickTodo('${t.id}');${redraw}()"><span class="sq-tick">${svg('tick', 18)}</span><span>${escHtml(t.text)}</span></button>`;
}
function tickTodo(id) { setJSON('todo', getJSON('todo', []).map(t => String(t.id) === id ? { ...t, done: t.done ? '' : ymd() } : t)); }
function addTodo() {
  const i = document.getElementById('todo-new'), v = i.value.trim().slice(0, 140);
  if (!v) return i.focus();
  // Things ticked off on an earlier day are cleared out here, and only here.
  setJSON('todo', [...getTodos(), { id: Date.now(), text: v, done: '' }]);
  renderToday(); document.getElementById('todo-new').focus();
}
function dropTodo(id) { removeWithUndo(() => getJSON('todo', []), id, l => { setJSON('todo', l); renderToday(); }, 'Removed.'); }
let todayTab = 'log', dayShow = 7, fixId = null;
function segHtml(list, on) { return `<div class="seg3" role="group">${list.map(([id, label, go]) => `<button type="button" aria-pressed="${id === on}" class="${id === on ? 'on' : ''}" onclick="${go}">${label}</button>`).join('')}</div>`; }
function renderToday() {
  const el = document.getElementById('today-content');
  if (!el) return;
  const seg = segHtml([['log', 'What happened', "todayTab='log';renderToday()"], ['todo', 'To do', "todayTab='todo';renderToday()"]], todayTab);
  if (todayTab === 'todo') {
    const list = getTodos();
    el.innerHTML = seg + (list.length ? list.map(t => `<div class="with-x">${todoRow(t, 'renderToday')}<button type="button" class="x-btn" aria-label="Remove ${escHtml(t.text)}" onclick="dropTodo(${Number(t.id)})">×</button></div>`).join('') : '<p class="quiet">Nothing on your list.</p>') +
      `<div class="add-row"><input class="form-input" id="todo-new" aria-label="Add something to do" maxlength="140" placeholder="Add something" onkeydown="if(event.key==='Enter')addTodo()" /><button type="button" class="dark-btn" onclick="addTodo()">Add</button></div>`;
    return;
  }
  const days = new Map();
  dayEvents().forEach(e => { const k = ymd(new Date(e.at)); if (!days.has(k)) days.set(k, []); days.get(k).push(e); });
  const keys = [...days.keys()].slice(0, dayShow), yest = ymd(new Date(Date.now() - 864e5));
  el.innerHTML = seg + (keys.length ? keys.map(k => `<h2 class="day-h">${k === ymd() ? 'Today' : k === yest ? 'Yesterday' : niceDate(k)}<small>${daySum(days.get(k))}</small></h2>` +
    days.get(k).map(e => e.from ? `<button type="button" class="row" onclick="showTab('${e.from}')">${entryHtml(e)}</button>` : `<button type="button" class="row" onclick="openFix(${Number(e.id)})">${entryHtml(e)}</button>`).join('')).join('')
    : `<p class="quiet">${say('Nothing saved yet. Tap a button on Home, or tell the app in Talk.')}</p>`) +
    (days.size > dayShow ? `<button type="button" class="link" onclick="dayShow+=14;renderToday()">Show earlier days</button>` : '');
}
function daySum(list) {
  const n = k => list.filter(e => k.includes(e.kind)).length, oz = list.reduce((s, e) => s + (e.oz || 0), 0), many = (c, w, ws) => c ? c + ' ' + (c === 1 ? w : ws || w + 's') : '';
  return [many(n(['fed', 'ate']), 'feed') + (oz ? ` (${oz} oz)` : ''), many(n(['asleep']), 'sleep'), many(n(['diaper']), 'diaper'), many(n(['potty']), 'potty', 'potty')].filter(Boolean).join(', ');
}
function entryHtml(e) { return `<span class="row-t">${fmtTime(e.at)}</span><span class="row-a">${escHtml(dayWords(e))}</span>`; }

// Fixing one entry: what it was, when, how much.
function openFix(id) { fixId = id; openSheet('fix'); }
function renderFix() {
  const e = getDayLog().find(x => x.id === fixId), body = document.getElementById('log-sheet-body');
  if (!e) return closeSheet();
  const kinds = [...(isBaby() || ageMo() == null ? ['fed'] : []), 'ate', 'diaper', 'asleep', 'awake', 'note'].filter((k, i, a) => a.indexOf(k) === i);
  if (!kinds.includes(e.kind)) kinds.unshift(e.kind);
  const d = new Date(e.at), pad = n => String(n).padStart(2, '0');
  body.innerHTML = `<div class="chips">${kinds.map(k => `<button type="button" class="chip-btn${k === e.kind ? ' on' : ''}" aria-pressed="${k === e.kind}" onclick="fixDay({kind:'${k}'${k === 'note' && !e.text ? `,text:'${DAY_KINDS[e.kind]}'` : ''}${k === 'fed' ? '' : ',oz:0'}})">${DAY_KINDS[k]}</button>`).join('')}</div>
    <div class="fix-when"><label class="form-label">Day<input class="form-input" type="date" id="fix-date" max="${ymd()}" value="${ymd(d)}" onchange="fixWhen()" /></label><label class="form-label">Time<input class="form-input" type="time" id="fix-time" value="${pad(d.getHours())}:${pad(d.getMinutes())}" onchange="fixWhen()" /></label></div>
    <p class="field-err" id="fix-err" role="alert"></p>
    ${e.kind === 'fed' ? `<div class="fix-oz"><button type="button" aria-label="Less" onclick="fixDay({oz:${Math.max(0, (e.oz || 0) - 0.5)}})">−</button><strong>${e.oz ? e.oz + ' oz' : 'Amount not set'}</strong><button type="button" aria-label="More" onclick="fixDay({oz:${(e.oz || 0) + 0.5}})">+</button></div>` : ''}
    <label class="form-label" for="fix-text">Note</label><input class="form-input" id="fix-text" maxlength="300" value="${escHtml(e.text || '')}" onchange="fixDay({text:this.value.trim()},true)" />
    <button type="button" class="dark-btn wide" onclick="closeSheet()">Done</button><button type="button" class="soft-btn wide" onclick="fixRemove()">Remove</button>`;
}
function fixDay(patch, quiet) { changeDay(fixId, patch); if (!quiet) renderFix(); redrawDay(); }
function fixWhen() {
  const at = new Date(document.getElementById('fix-date').value + 'T' + document.getElementById('fix-time').value), err = document.getElementById('fix-err');
  if (isNaN(at)) return;
  if (at > Date.now() + 6e4) { err.textContent = "That time hasn't happened yet."; return; }
  err.textContent = ''; changeDay(fixId, { at: at.toISOString() }); redrawDay();
}
function fixRemove() {
  const day = localStorage.getItem('day-log'), sleep = localStorage.getItem('sleep-log'), id = fixId;
  changeDay(id, { gone: true }); closeSheet();
  talk.got = talk.got.filter(x => x !== id); if (talk.mode === 'saved' && !talk.got.length) talk.mode = 'idle';
  redrawDay();
  showUndo('Removed.', () => { store('day-log', day); if (sleep != null) store('sleep-log', sleep); redrawDay(); });
}
function redrawDay() { if (activeTab === 'today') renderToday(); if (activeTab === 'talk') renderTalk(); if (activeTab === 'home') renderHome(); }

// ── UNDERSTANDING A SENTENCE ──────────────────
const SPOKEN = { a: 1, an: 1, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, fifteen: 15, twenty: 20, thirty: 30, forty: 40, half: 0.5 };
const SPOKEN_NUM = '(\\d+(?:\\.\\d+)?|' + Object.keys(SPOKEN).join('|') + ')';
const spokenNum = x => x in SPOKEN ? SPOKEN[x] : parseFloat(x);
// "20 minutes ago", "an hour ago", "at 2", "at 2:15 pm". No time means now. Never in the future.
function spokenWhen(x, now) {
  if (/half an hour ago/.test(x)) return now - 30 * 6e4;
  let a = x.match(new RegExp('\\b' + SPOKEN_NUM + ' and a half hours? ago')); if (a) return now - Math.round((spokenNum(a[1]) + 0.5) * 60) * 6e4;
  a = x.match(new RegExp('\\b' + SPOKEN_NUM + ' ?(min|minute|hour|hr)s? ago')); if (a) return now - Math.round(spokenNum(a[1]) * (a[2][0] === 'm' ? 1 : 60)) * 6e4;
  a = x.match(/\bat (\d{1,2})(?::?(\d{2}))? ?([ap])?\.?m?\b/); if (!a || +a[1] > 12 || +a[1] < 1 || +(a[2] || 0) > 59) return now;
  const h = +a[1] % 12, all = a[3] === 'p' ? [h + 12] : a[3] === 'a' ? [h] : [h, h + 12];
  return Math.max(...all.flatMap(hr => [0, 1].map(back => { const d = new Date(now); d.setDate(d.getDate() - back); d.setHours(hr, +(a[2] || 0), 0, 0); return d.getTime(); })).filter(t => t <= now));
}
// Words that turn a sentence around ("he ate nothing", "skipped his bottle", "6 hours since he ate") or say something is wrong.
// A line with any of these is never saved as a feed, a diaper or a sleep.
const UNSURE = /\b(has|had|have|did|does|is|was|were|wo|ca|could|would)nt\b|\bnothing\b(?! (happened|came))|\b(none|barely|hardly|without|since|before|until|supposed|time to|time for|about to|hungry|cannot|unable)\b|\bno\b(?! luck)|\b(skip|stopp|spit|spat|pump|vomit|chok|gagg|bleed|scream|slipp|tumbl)\w*|\bthr[eo]w\w* up\b|\bblood|\bfever|\brash\b|\bhurt|\bfell (off|out|down)|\b(rolled|slid) (off|out)/;
// One line can hold several things: "ate 3 oz at 2:15 and fell asleep at 2:30". Returns null if any part is unclear, so it is kept as a note.
// "milk" is true while he mostly drinks (under 6 months); "potty" is true once the potty is in use.
function understandDay(raw, now, milk, potty) {
  const text = String(raw).replace(/(wet|pee) and (a )?(dirty|poop?y?)|(dirty|poop?y?) and (a )?(wet|pee)/i, 'wet dirty');
  const parts = text.toLowerCase().replace(/[\u2018\u2019]/g, "'").split(/,| and then | then | and (?!a half\b)|\. /).map(x => x.trim()).filter(Boolean), out = [];
  for (const x of parts) {
    if (out.length && out[out.length - 1].text === 'tried' && /^(nothing( happened| came( out)?)?|no luck)$/.test(x)) continue;
    if (UNSURE.test(x) || (/\b(not|n't|never|no longer|won't|refus\w*|will|going to|gonna|needs?|wants?|should|if|hasn't|didn't|doesn't|isn't)\b|n't\b/.test(x))) return null;
    const at = spokenWhen(x, now), oz = x.match(new RegExp('\\b' + SPOKEN_NUM + ' ?(oz|ounces?)\\b')), wet = /\bwet|\bpee/.test(x), dirty = /dirty|\bpoo/.test(x), drank = /bottle|nursed|\bfed\b|feed|drank|breast|formula|milk/.test(x);
    if (/\b(ate|eaten|eat|eating|fed|feed|feeding|bottle|nursed|drank|lunch|dinner|breakfast|snack)\b/.test(x) || oz) {
      const meal = x.match(/\b(breakfast|lunch|dinner|snack)\b/), food = x.match(/\bate (?:some |his |her |their |a |an |all (?:of )?(?:his |her )?|most of (?:his |her )?)?(.+?)(?: (?:at \d|\d|an? |about |half|just|for (?:breakfast|lunch|dinner)).*)?$/);
      const what = milk || oz || drank ? (/nursed|breast/.test(x) ? 'nursed' : '') : food && !new RegExp('^(at|' + SPOKEN_NUM + ' ?(min|hour|hr)|already|again|now|just now|well|good|great)\\b').test(food[1]) ? food[1] : meal ? meal[1] : '';
      out.push({ kind: milk || oz || drank ? 'fed' : 'ate', at, ...(oz ? { oz: spokenNum(oz[1]) } : {}), ...(what ? { text: what } : {}) });
    } else if (/diaper|\bchanged\b|\bpoo|\bpeed?\b|potty|\bwet\b|accident/.test(x)) {
      const acc = /accident|wet (himself|herself|his|her)|\b(on|in|all over) (the |his |her |their |my |our )?(floor|carpet|rug|couch|sofa|bed|car|pants|clothes|underwear|pajamas|undies)\b/.test(x), on = potty && !/diaper|changed/.test(x);
      out.push(on ? { kind: 'potty', at, text: acc ? 'accident' : /\btried\b|no luck|nothing (happened|came)/.test(x) || (/\bsat\b/.test(x) && !dirty && !wet) ? 'tried' : dirty ? 'poop' : 'pee' } : { kind: 'diaper', at, ...(wet && dirty ? { text: 'wet and dirty' } : dirty ? { text: 'dirty' } : wet ? { text: 'wet' } : {}) });
    } else if (/\bawake\b|\bwoke\b|\bis up\b|\b(he|she|they)'(s|re) up\b|\bgot up\b/.test(x)) out.push({ kind: 'awake', at });
    else if (/\basleep\b|\bsleeping\b|\bnapping\b|went down|went to (sleep|bed)/.test(x)) out.push({ kind: 'asleep', at });
    else if (/^(we |i )?read\b/.test(x)) out.push({ kind: 'read', at });
    else return null;
  }
  // "Sat on the potty and pooped" is one success, not also a try.
  const went = out.some(e => e.kind === 'potty' && e.text !== 'tried');
  if (went) return out.filter(e => e.text !== 'tried');
  return out.length ? out : null;
}

// ── TALK ──────────────────────────────────────
// mode: idle, listen, saved or answer.
const talk = { mode: 'idle', got: [], undo: null, unsure: '', answer: '', draft: '', hint: '' };
function talkReset() { Object.assign(talk, { mode: 'idle', got: [], undo: null, unsure: '', answer: '', hint: '' }); }
function talkAnswer(title, body, src) { Object.assign(talk, { mode: 'answer', answer: `<h2 class="talk-h">${title}</h2>${body ? `<p>${body}</p>` : ''}${src ? srcLink(src) : ''}`, draft: '' }); }
// What a spoken or typed line does. Emergencies come first, always with the app's own emergency words and answers.
function hearLine(raw) {
  const text = String(raw || '').trim().slice(0, 500), x = text.toLowerCase().replace(/[\u2018\u2019]/g, "'");
  talkReset();
  if (!text) return renderTalk();
  const food = atAllergen(text), danger = emergencyKind(text) || (food && 'allergy') ||
    (/\b(shook|shaken|threw) (him|her|them|the baby)\b/.test(x) && 'urgent'); // a shaken baby needs a doctor now, whoever is asking
  if (danger) {
    Object.assign(talk, { mode: 'answer', draft: '', answer: `<div class="danger">${emergencyAnswer(danger, text, food)}</div><button type="button" class="link" onclick="hearCalm(talk.was)">This isn't an emergency</button>`, was: text });
    return renderTalk();
  }
  hearCalm(text);
}
function hearCalm(raw) {
  const text = String(raw || '').trim(), x = text.toLowerCase().replace(/[\u2018\u2019]/g, "'"), mo = (hearAge(text), helpMo()), baby = mo != null && mo < 12, name = CHILD_NAME.toLowerCase();
  talkReset(); talk.draft = '';
  const him = '(?:him|her|them|the baby|my (?:baby|son|daughter|kid|child)' + (name === 'your child' ? '' : '|' + name.replace(/[^\p{L}\p{N} ]/gu, '.')) + ')';
  if (new RegExp('\\b(?:kill|hurt|harm|hit|shake|shook)(?:ing)? ' + him + '\\b').test(x) && /\bi\b|i'm|i am|gonna|going to|want/.test(x)) return openGuide(baby ? 'talk' : 'talk2');
  if (/can'?t (take|do) (this|it)|losing it|i need a (break|minute)|(i'?m|i am) (so |really |very )?(exhausted|tired)|\bi'?m done\b/.test(x)) return openGuide(baby ? 'c4' : 'brk');
  if (/tylenol|motrin|advil|ibuprofen|acetaminophen|benadryl|zyrtec|medicine|\bdose/.test(x)) {
    talkAnswer('Medicine has its own page.', say('It keeps the dose and the time, and shows when the last one was. Nothing was saved here.'));
    talk.answer += `<button type="button" class="dark-btn wide" onclick="showTab('meds')">Open Medicine</button>`;
    return renderTalk();
  }
  const ask = /\?\s*$|^(when|how|what|did|is|are|should|can|could|why|has|does|do|will|where|who)\b/.test(x);
  if (ask) return answerDay(text, x);
  const got = understandDay(text, Date.now(), mo != null && mo < 6, diaperMode() === 'potty');
  if (got) return keepTalk(got);
  // "He won't sleep", "he's crying", "fever": something to help with, not something to write down.
  if (!/\b(smiled|laughed|said|first|stopped crying|calm)\b/.test(x)) {
    const hit = helpHits(mo, x).filter(([id]) => !/^(tab|sheet):|^(eat|safe|wake|cup|finger|sos|talk2?|c4|brk|fear)$/.test(id));
    if (hit.length && mo == null) return askAge(() => hearCalm(text));
    const fall = hit.find(([id]) => /^fellT?$/.test(id)); // "fell off the bed" is about the fall, not about bedtime
    if (fall) return openGuide(fall[0]);
    if (hit.length === 1) return openGuide(hit[0][0]);
    if (hit.length > 1 && hit.length < 6) { helpFind = text; return showTab('help'); }
  }
  keepTalk([{ kind: 'note', text }], text);
}
function keepTalk(list, unsure) {
  const r = saveDay(list);
  if (!r) return renderTalk();
  Object.assign(talk, { mode: 'saved', got: r.saved.map(e => e.id), undo: r.undo, unsure: unsure || '', items: r.saved });
  renderTalk();
}
// Questions about his own day come from the log. Everything else goes to Ask, which has saved answers and can use the AI.
function answerDay(text, x) {
  const ev = dayEvents(), now = Date.now(), today = ev.filter(e => ymd(new Date(e.at)) === ymd()), last = (...k) => lastDay(ev, ...k);
  const none = () => talkAnswer('Nothing saved yet.', 'Tell me when it happens and I will keep track.');
  const was = e => talkAnswer(fmtTime(e.at) + (ymd(new Date(e.at)) === ymd() ? '.' : ', ' + niceDate(ymd(new Date(e.at))) + '.'), 'That was ' + agoWords(e.at, now) + (e.oz ? ', ' + e.oz + ' oz' : '') + (e.text ? ', ' + escHtml(e.text) : '') + '.');
  const own = /\b(last|today|since|so far|how long|has (he|she)|have they|did (he|she|they)|when did|is (he|she) (asleep|awake|up)|how many|how much (has|did|have))\b/.test(x) && !/\b(should|normal|ok(ay)?|need|supposed)\b/.test(x);
  if (own) {
    const eat = /\b(eat|ate|eaten|fed|feed|feeds|oz|ounces?|bottles?|lunch|dinner|breakfast|snack)\b/.test(x), dia = /diaper|chang|poo|\bpee|potty/.test(x), slp = /sle|nap|awake|wake|woke|\bup\b/.test(x), count = /how (much|many|often)/.test(x);
    const kinds = eat ? ['fed', 'ate'] : dia ? ['diaper', 'potty'] : slp ? ['asleep', 'awake'] : null;
    if (kinds) {
      const e = last(...kinds);
      if (!e) none();
      else if (slp && !count) { const n = last('asleep', 'awake'); talkAnswer((n.kind === 'asleep' ? 'Asleep' : 'Awake') + ' since ' + fmtTime(n.at) + '.', 'That is ' + spanWords(now - new Date(n.at)) + '.'); }
      else if (count) {
        const list = today.filter(y => kinds.includes(y.kind) && y.kind !== 'awake'), oz = list.reduce((s, y) => s + (y.oz || 0), 0), word = eat ? 'feed' : dia ? (list.some(y => y.kind === 'potty') ? 'time' : 'diaper') : 'sleep';
        if (list.length) talkAnswer(`${oz ? oz + ' oz in ' : ''}${list.length} ${word}${list.length === 1 ? '' : 's'} today.`, 'Last one ' + agoWords(list[0].at, now) + '.');
        else talkAnswer('Nothing saved today.', 'The last one was ' + agoWords(e.at, now) + '.');
      } else was(e);
      return renderTalk();
    }
  }
  // A question the app has a checked page for goes to Help, which also offers to ask it as a question.
  const pages = helpHits(helpMo(), x);
  if (pages.length && helpMo() == null) return askAge(() => hearCalm(text));
  if (pages.length && pages.length < 6) { helpFind = text; return showTab('help'); }
  askFrom(text);
}
// Opens Ask with the question already sent.
function askFrom(text) { showTab('chat'); document.getElementById('chat-input').value = text; sendChat(); }
function talkHeadline(ev, now) {
  const day = 864e5, ate = lastDay(ev, 'fed', 'ate'), sl = lastDay(ev, 'asleep', 'awake'), name = escHtml(CHILD_NAME === 'your child' ? 'Your child' : CHILD_NAME), hl = t => `<mark>${t}</mark>`;
  const a = ate && now - new Date(ate.at) < day ? ate : null, s = sl && now - new Date(sl.at) < 20 * 36e5 ? sl : null;
  if (!a && !s) return say('What is he up to?');
  const rest = s && say(now - new Date(s.at) < 12e4 ? (s.kind === 'asleep' ? 'just fell asleep' : 'just woke up') : s.kind === 'asleep' ? 'has been asleep for' : 'has been awake for'), restT = s && now - new Date(s.at) >= 12e4 ? ' ' + hl(spanWords(now - new Date(s.at))) : '';
  const they = PRONOUN === 'they';
  return (a ? name + ' ate ' + hl(agoWords(a.at, now)) : name) + (s ? (a ? (they ? ' and they ' : ' and ') : ' ') + (they && a ? rest.replace(/^has/, 'have') : rest) + restT : '') + '.';
}
const TALK_IDEAS = () => { const b = isBaby(), sl = lastDay(dayEvents(), 'asleep', 'awake'), down = sl && sl.kind === 'asleep' && Date.now() - new Date(sl.at) < 20 * 36e5;
  return ['He just ate', down ? "He's awake" : "He's asleep", ...(diaperMode() === 'potty' ? ['He went potty'] : diaperMode() ? ['Changed his diaper'] : isBig() ? ['We read a book'] : []), b ? "He's crying" : isBig() ? "He's upset" : "He's melting down"].map(t => personal(t)); };
function renderTalk() {
  const el = document.getElementById('talk-content');
  if (!el) return;
  const ev = dayEvents(), now = Date.now(), typed = document.getElementById('talk-input');
  if (typed && talk.mode === 'idle' && typed.value) talk.draft = typed.value;
  const items = (talk.items || []).filter(e => talk.got.includes(e.id)).map(e => ({ ...e, ...(getDayLog().find(y => y.id === e.id) || {}) }));
  let top;
  if (talk.mode === 'listen') top = `<h2 class="talk-h">Listening</h2><p class="heard" id="heard" aria-live="polite">${escHtml(talk.draft) || 'Say what happened, in your own words.'}</p><button type="button" class="dark-btn wide" onclick="stopListening(true)">Done</button><button type="button" class="soft-btn wide" onclick="stopListening(false)">Cancel</button>`;
  else if (talk.mode === 'saved') top = `<h2 class="talk-h" role="status">${items.length > 1 ? 'Saved ' + items.length + ' things' : talk.unsure ? 'Saved as a note' : 'Saved'}</h2><div class="rows">${items.map(e => `<div class="row">${entryHtml(e)}${e.kind === 'potty' || e.kind === 'try' ? '' : `<button type="button" class="link" onclick="openFix(${Number(e.id)})">Fix</button>`}</div>`).join('')}</div>${talkMore(items)}
    <div class="two"><button type="button" class="soft-btn" onclick="talk.undo&&talk.undo();talkReset();renderTalk()">Undo</button><button type="button" class="dark-btn" onclick="talkReset();renderTalk()">Done</button></div>`;
  else if (talk.mode === 'answer') top = `<div class="answer" role="status">${talk.answer}</div><button type="button" class="soft-btn wide" onclick="talkReset();renderTalk()">Back to Talk</button>`;
  else {
    const recent = ev.filter(e => new Date(e.at) <= now + 6e4 && now - new Date(e.at) < 864e5).slice(0, 3);
    top = `<p class="talk-now">${talkHeadline(ev, now)}</p>
    <div class="talk-ask"><button type="button" class="mic" onclick="startListening('talk')" aria-label="Talk">${svg('talk', 34)}</button><p>${talk.hint || say('Tell me what happened, or ask about his day.')}</p></div>
    <div class="ask-row"><input class="form-input" id="talk-input" aria-label="Type what happened" maxlength="500" placeholder="${escHtml(personal('Or type it, like ate 20 minutes ago'))}" value="${escHtml(talk.draft)}" enterkeyhint="send" onkeydown="if(event.key==='Enter')hearLine(this.value)" /><button type="button" class="dark-btn sq-btn" aria-label="Send" onclick="hearLine(document.getElementById('talk-input').value)">${svg('send')}</button></div>
    <div class="chips">${TALK_IDEAS().map(t => `<button type="button" class="chip-btn" onclick="hearLine(this.textContent)">${escHtml(t)}</button>`).join('')}</div>
    ${recent.length ? `<div class="head-row"><h2>Just now</h2><button type="button" class="link" onclick="todayTab='log';showTab('today')">See all</button></div><div class="rows">${recent.map(e => `<div class="row">${entryHtml(e)}</div>`).join('')}</div>` : ''}`;
  }
  el.innerHTML = top;
}
// One optional follow-up: how much, or what was in the diaper.
function talkMore(items) {
  if (items.length !== 1) return '';
  const e = items[0], chip = (label, patch) => `<button type="button" class="chip-btn" onclick='talkAdd(${Number(e.id)},${JSON.stringify(patch)})'>${label}</button>`;
  const wrap = (q, c) => `<p class="quiet">${q}</p><div class="chips">${c.join('')}</div>`;
  if (talk.unsure) return wrap('Was it one of these?', [['fed', 'Fed'], ['ate', 'Ate'], ['asleep', 'Fell asleep'], ['diaper', 'Diaper']].filter(([k]) => k !== (isBaby() ? 'ate' : 'fed')).map(([k, l]) => chip(l, { kind: k, text: '' })));
  if (e.kind === 'fed' && !e.oz && !e.text) return wrap('How much? Skip it if you like.', [...[2, 3, 4, 5, 6].map(n => chip(n + ' oz', { oz: n })), chip('Nursed', { text: 'nursed' })]);
  if (e.kind === 'diaper' && !e.text) return wrap('What was in it? Skip it if you like.', [chip('Wet', { text: 'wet' }), chip('Dirty', { text: 'dirty' }), chip('Both', { text: 'wet and dirty' })]);
  return '';
}
function talkAdd(id, patch) { changeDay(id, patch); talkReset(); renderTalk(); }

// ── VOICE ─────────────────────────────────────
// Uses the phone's own speech service where the browser has one. Where it doesn't work (an iPhone app opened from the
// Home Screen often refuses), the typing box opens instead, and the keyboard's microphone does the same job.
let hearing = null, hearFor = 'talk';
function startListening(where) {
  hearFor = where;
  const Rec = window.SpeechRecognition || window.webkitSpeechRecognition;
  const iosApp = navigator.standalone === true;
  if (!Rec || iosApp) return noVoice();
  let rec;
  try { rec = new Rec(); rec.lang = navigator.language || 'en-US'; rec.interimResults = true; rec.continuous = false; }
  catch (e) { return noVoice(); }
  let words = '', ended = false;
  const finish = use => { if (ended) return; ended = true; hearing = null; try { rec.abort(); } catch (e) {} const w = words.trim(); if (!use) { if (where === 'talk') { talkReset(); talk.draft = ''; renderTalk(); } else renderHelp(); return; } if (!w) return noVoice("I didn't catch that."); if (where === 'talk') hearLine(w); else { helpFind = w; renderHelp(); } };
  rec.onresult = e => { words = [...e.results].map(r => r[0].transcript).join(' '); talk.draft = where === 'talk' ? words : ''; const h = document.getElementById(where === 'talk' ? 'heard' : 'help-find'); if (h) { if (where === 'talk') h.textContent = words; else h.value = words; } };
  rec.onerror = () => { if (!ended && !words.trim()) { ended = true; hearing = null; noVoice(); } };
  rec.onend = () => finish(true);
  hearing = { finish };
  try { rec.start(); } catch (e) { hearing = null; return noVoice(); }
  if (where === 'talk') { Object.assign(talk, { mode: 'listen', draft: '' }); renderTalk(); }
}
function stopListening(use) { if (hearing) hearing.finish(use); else { talkReset(); renderTalk(); } }
function noVoice(first) {
  const hint = (first ? first + ' ' : '') + 'Tap the microphone on your keyboard, then talk.';
  if (hearFor === 'talk') { talkReset(); talk.draft = ''; talk.hint = hint; renderTalk(); document.getElementById('talk-input')?.focus(); }
  else { renderHelp(); const n = document.getElementById('help-hint'); if (n) n.textContent = hint; document.getElementById('help-find')?.focus(); }
}

// ── HELP ──────────────────────────────────────
let helpFind = '';
function topicRow([id, label]) { return `<button type="button" class="row" onclick="helpDo('${id}')"><span class="row-a">${personal(label)}</span>${svg('go', 20)}</button>`; }
function renderHelp() {
  const el = document.getElementById('help-content');
  if (!el) return;
  hearAge(helpFind);
  if (helpMo() == null) { el.innerHTML = askAgeHtml() + `<button type="button" class="sos-row" onclick="showTab('emergency')">${svg('phone', 22)} Emergency</button>`; return; }
  el.innerHTML = `<h2 class="big-h">What do you need help with?</h2>
    <div class="ask-row"><input class="form-input" id="help-find" type="text" aria-label="What do you need help with?" maxlength="200" placeholder="Type anything, like rash" value="${escHtml(helpFind)}" enterkeyhint="search" autocomplete="off" oninput="helpFind=this.value;renderHelpList()" onkeydown="if(event.key==='Enter')this.blur()" /><button type="button" class="dark-btn sq-btn" aria-label="Say it" onclick="startListening('help')">${svg('talk')}</button></div>
    <p class="quiet" id="help-hint" role="status"></p><div id="help-list"></div>
    <button type="button" class="sos-row" onclick="showTab('emergency')">${svg('phone', 22)} Emergency</button>`;
  renderHelpList();
}
function renderHelpList() {
  const el = document.getElementById('help-list'), q = helpFind.trim(), mo = helpMo(), potty = diaperMode() === 'potty';
  if (!q) { el.innerHTML = `<div class="areas">${helpAreas(mo, potty).map(([label, icon, to]) => `<button type="button" onclick="${Array.isArray(to) ? `openArea('${label}')` : `openGuide('${to}')`}">${svg(icon, 30)}<span>${personal(label)}</span></button>`).join('')}</div>`; return; }
  const food = atAllergen(q), danger = emergencyKind(q) || (food && 'allergy'), hits = helpTopics(mo, q, potty);
  el.innerHTML = (danger ? `<div class="answer danger">${emergencyAnswer(danger, q, food)}</div>` : '') + (hits.length ? `<div class="rows">${hits.map(topicRow).join('')}</div>` : danger ? '' : '<p class="quiet">No short answer saved for that.</p>') +
    `<button type="button" class="soft-btn wide" onclick="askFrom(helpFind)">Ask it as a question</button>`;
}
function renderArea() {
  const a = helpAreas(helpMo(), diaperMode() === 'potty').find(x => x[0] === areaName), el = document.getElementById('area-content');
  if (!a || !Array.isArray(a[2])) { el.innerHTML = ''; return; }
  el.innerHTML = `<h2 class="big-h">${personal(a[0])}</h2><div class="rows">${a[2].map(topicRow).join('')}</div>`;
}
function renderGuide() {
  const el = document.getElementById('guide-content');
  if (guideId === 'nodoc') { el.innerHTML = noDoctorHtml(); return; }
  const c = helpFacts(), g = helpGuide(guideId, c);
  if (!g) { el.innerHTML = ''; return; }
  const btn = ([label, what], i) => {
    const cls = i === 0 && !g.even ? 'dark-btn wide' : 'soft-btn wide', text = personal(label), [kind, n] = what.split(':');
    return kind === 'tel' || kind === 'sms' ? `<a class="${cls}" href="${kind}:${n}">${text}</a>` : `<button type="button" class="${cls}" onclick="helpDo('${what}')">${text}</button>`;
  };
  el.innerHTML = `<div class="guide-top">${g.steps ? `<p class="steps">${g.steps}</p>` : ''}<h2>${personal(g.title)}</h2>${(g.list || []).length ? `<ul>${g.list.map(x => `<li>${personal(x)}</li>`).join('')}</ul>` : ''}${(g.tips || []).length ? `<dl>${g.tips.map(([a, b]) => `<dt>${personal(a)}</dt><dd>${personal(b)}</dd>`).join('')}</dl>` : ''}${(g.body || []).filter(Boolean).map(x => `<p>${personal(x)}</p>`).join('')}${[g.src, ...(g.also || [])].filter(Boolean).map(srcLink).join(' ')}</div><div class="guide-btns">${g.buttons.map(btn).join('')}</div>`;
}

// ── MORE ──────────────────────────────────────
let moreOpen = '';
function moreGroups() {
  const mo = ageMo() ?? 30;
  return [
    ['Every day', [['Past days', "todayTab='log';showTab('today')"], ['Calendar', "showTab('calendar')"], ['Packing', "showTab('packing')"], ['Bedtime steps', "showTab('bedtime')"], [mo < 6 ? 'Starting food' : 'Dinners, groceries and foods tried', "showTab('meals')"], ...(mo >= 18 ? [['Potty', "showTab('potty')"]] : [])]],
    ['Growing up', [['Milestones', "showTab('milestones')"], ['Memories', "showTab('journal')"], [say('His story so far'), "showTab('timeline')"], [say('His mood'), "showTab('mood')"]]],
    ['Health', [['Sick day log', "showTab('sick')"], ['Medicine', "showTab('meds')"], ['Doctor visits', "setDoctorSubTab('visits');showTab('doctor')"], ['Page for the doctor', "setDoctorSubTab('report');showTab('doctor')"], ['Shots', "showTab('vaccines')"], ['Growth', "showTab('growth')"]]],
    ['You and family', [['How you are doing', "dadSubTab='checkin';showTab('dad')"], ['Your goals and habits', "dadSubTab='habits';showTab('dad')"], ['Hand over', "openSheet('handoff')"], ['Contacts, allergies and insurance', "showTab('emergency')"]]]
  ];
}
function renderMore() {
  const el = document.getElementById('more-content');
  if (!el) return;
  el.innerHTML = moreGroups().map(([label, items]) => { const open = moreOpen === label;
    return `<div class="fold"><button type="button" class="fold-top" aria-expanded="${open}" onclick="moreOpen='${open ? '' : label}';renderMore()"><span><strong>${label}</strong>${open ? '' : `<small>${items.map(i => i[0]).join(', ')}</small>`}</span>${svg('go', 20)}</button>${open ? `<div class="rows">${items.map(([t, go]) => `<button type="button" class="row" onclick="${go}"><span class="row-a">${t}</span>${svg('go', 20)}</button>`).join('')}</div>` : ''}</div>`; }).join('') +
    `<div class="fold"><button type="button" class="fold-top" onclick="showTab('safe')"><span><strong>Is this safe?</strong><small>Recalls, car seats, sleep and toys</small></span>${svg('go', 20)}</button></div><button type="button" class="sos-row" onclick="showTab('emergency')">${svg('phone', 22)} Emergency</button>`;
}
function drawSegs() {
  const t = activeTab;
  document.querySelectorAll('.seg-slot').forEach(s => { s.innerHTML = s.dataset.seg === 'play'
    ? segHtml([['play', 'Play', "showTab('play')"], ['books', 'Books', "showTab('books')"], ['toys', 'Toys', "showTab('toys')"]], t)
    : segHtml([['more', 'Everything', "showTab('more')"], ['settings', 'Settings', "showTab('settings')"]], t); });
}

// ── PLAY ──────────────────────────────────────
let playAll = false;
function getOwnPlay() { const l = getJSON('own-play', []); return Array.isArray(l) ? l : []; }
function addOwnPlay() {
  const i = document.getElementById('own-play-new'), v = i.value.trim().slice(0, 140);
  if (!v) return i.focus();
  if (getOwnPlay().some(x => x.title.toLowerCase() === v.toLowerCase())) { document.getElementById('own-play-note').textContent = 'That one is already on the list.'; return; }
  setJSON('own-play', [...getOwnPlay(), { id: Date.now(), title: v, added: ymd() }]); renderPlayIdeas();
}
function dropOwnPlay(id) { removeWithUndo(getOwnPlay, id, l => { setJSON('own-play', l); renderPlayIdeas(); }, 'Removed.'); }
function tickPlay(title) {
  const t = getJSON('play-ticks', {}), k = ymd(), l = t[k] || [];
  t[k] = l.includes(title) ? l.filter(x => x !== title) : [...l, title];
  setJSON('play-ticks', Object.fromEntries(Object.entries(t).sort().slice(-30))); renderPlayIdeas();
}
function playNow(i) { playIdeaIdx = i; openSheet('play10'); }
function renderPlayIdeas() {
  const el = document.getElementById('play-ideas');
  if (!el) return;
  const pool = play10Pool(), start = Math.floor(Date.now() / 864e5) % Math.max(1, pool.length), order = [...pool.slice(start), ...pool.slice(0, start)], done = getJSON('play-ticks', {})[ymd()] || [], own = getOwnPlay();
  const tick = (title, js) => `<button type="button" class="sq-wrap" aria-pressed="${done.includes(title)}" aria-label="We did it: ${escHtml(title)}" onclick="${js}"><span class="sq-tick${done.includes(title) ? ' on' : ''}">${svg('tick', 18)}</span></button>`;
  el.innerHTML = `<h2 class="big-h">${say('Play for his age')}</h2>
    ${own.map((x, n) => `<div class="pick">${tick(x.title, `tickPlay(getOwnPlay()[${n}].title)`)}<span class="pick-main"><strong>${escHtml(x.title)}</strong><small>You added this</small></span><button type="button" class="x-btn" aria-label="Remove ${escHtml(x.title)}" onclick="dropOwnPlay(${Number(x.id)})">×</button></div>`).join('')}
    ${(playAll ? order : order.slice(0, 4)).map(i => `<div class="pick">${tick(NUDGES[i].title, `tickPlay(NUDGES[${i}].title)`)}<button type="button" class="pick-main" onclick="playNow(${i})"><strong>${escHtml(NUDGES[i].title)}</strong><small>${escHtml(shortNudgeDo(NUDGES[i]))}</small></button></div>`).join('')}
    ${order.length > 4 ? `<button type="button" class="link" onclick="playAll=!playAll;renderPlayIdeas()">${playAll ? 'Show fewer' : 'Show more ideas'}</button>` : ''}
    <button type="button" class="dark-btn wide" onclick="openSheet('play10')">Start 10 minutes</button>
    <div class="add-row"><input class="form-input" id="own-play-new" aria-label="Add your own idea" maxlength="140" placeholder="Add your own" onkeydown="if(event.key==='Enter')addOwnPlay()" /><button type="button" class="soft-btn" onclick="addOwnPlay()">Add</button></div><p class="quiet" id="own-play-note" role="status"></p>`;
}

// ── PICTURES OF BOOKS AND TOYS ────────────────
// A shelf item can hold a small picture in "pic". Reading the cover happens on the phone, with the same reader as medicine labels.
let coverNow = null; // { kind, pic, title, by, state }
async function shelfPicture(kind, id, input) {
  const file = input.files[0]; input.value = '';
  if (!file) return;
  try { const pic = await shrinkPhoto(file, 240); setShelf(kind, getShelf(kind).map(x => String(x.id) === id ? { ...x, pic } : x)); }
  catch (e) { showUndo("Couldn't read that picture. Try another one.", null); }
  renderShelf(kind);
}
async function startCover(kind, input) {
  const file = input.files[0]; input.value = '';
  if (!file) return;
  coverNow = { kind, pic: '', title: '', by: '', state: 'reading' };
  const mine = coverNow;
  showTab('cover');
  try { mine.pic = await shrinkPhoto(file, 240); } catch (e) { mine.state = 'bad'; if (coverNow === mine) renderCover(); return; }
  if (coverNow === mine) renderCover();
  try { Object.assign(mine, await readCover(file), { state: 'done' }); } catch (e) { mine.state = 'typed'; }
  if (coverNow === mine && activeTab === 'cover') renderCover();
}
async function readCover(file) {
  const reader = await loadLabelReader(), [plain] = await labelCanvases(file);
  await reader.setParameters({ tessedit_pageseg_mode: '11' }); // words scattered over a picture
  try {
    const { data } = await reader.recognize(plain, {}, { text: true, blocks: true });
    return coverWords((data.blocks || []).flatMap(b => b.paragraphs).flatMap(p => p.lines).map(l => ({ text: l.text, conf: l.confidence, h: l.bbox.y1 - l.bbox.y0, y: l.bbox.y0 })));
  } finally { await reader.setParameters({ tessedit_pageseg_mode: '3' }); }
}
// The biggest words are the name. The author is on a "by" line, or is a small line that looks like a person's name.
function coverWords(lines) {
  const fix = t => t.replace(/[^\p{L}\p{N}'’&!?,. -]/gu, ' ').replace(/\s+/g, ' ').trim(), cap = t => t === t.toUpperCase() ? t.toLowerCase().replace(/(^|[\s-])\p{L}/gu, m => m.toUpperCase()).replace(/ (And|The|Of|A|An|In|On|To|For|With|At)(?= )/g, m => m.toLowerCase()) : t;
  const good = lines.map(l => ({ ...l, text: fix(l.text || '') })).filter(l => l.conf >= 55 && (l.text.match(/\p{L}/gu) || []).length >= 2 && l.h > 0);
  if (!good.length) return { title: '', by: '' };
  const by = good.find(l => /\b(by)\s+\p{L}/iu.test(l.text)), rest = good.filter(l => l !== by), big = Math.max(0, ...rest.map(l => l.h));
  const name = rest.filter(l => l.h >= big * 0.6).sort((a, b) => a.y - b.y), small = rest.filter(l => !name.includes(l));
  const person = by ? by.text.replace(/^.*?\bby\s+/i, '') : (small.sort((a, b) => b.h - a.h).find(l => /^(\p{Lu}[\p{L}.'’-]*\s+){1,3}\p{Lu}[\p{L}.'’-]*$/u.test(l.text)) || { text: '' }).text;
  return { title: cap(name.map(l => l.text).join(' ')).slice(0, 140), by: cap(person).slice(0, 100) };
}
function renderCover() {
  const el = document.getElementById('cover-content'), c = coverNow;
  if (!c) { el.innerHTML = ''; return; }
  const book = c.kind === 'books', check = c.kind === 'safe', t = { reading: ['Reading it', 'This stays on your phone.'], done: c.title ? ['Is this right?', `Fix anything it read wrong, then ${check ? 'check' : 'add'} it.`] : ["I couldn't read it", 'Type the name and it will keep the picture.'], typed: ["I couldn't read it", 'Type the name and it will keep the picture.'], bad: ["That picture didn't open", 'Go back and try another one.'] }[c.state];
  el.innerHTML = `<h2 class="big-h">${t[0]}</h2><p class="quiet" role="status">${t[1]}</p>${c.pic ? `<img class="cover-pic" src="${photoSrc(c.pic)}" alt="Your picture" />` : ''}` + (c.state === 'done' || c.state === 'typed' ? `
    <label class="form-label" for="cover-title">Name</label><input class="form-input" id="cover-title" maxlength="${check ? 120 : 140}" value="${escHtml(c.title)}" />
    ${book ? `<label class="form-label" for="cover-by">Author</label><input class="form-input" id="cover-by" maxlength="100" value="${escHtml(c.by)}" />` : ''}
    <p class="field-err" id="cover-err" role="alert"></p><button type="button" class="dark-btn wide" onclick="saveCover()">${check ? 'Check for recalls' : book ? 'Yes, add it' : 'Add it and check for recalls'}</button>${book ? '' : '<p class="quiet">The picture stays on your phone. Only the name is sent to check.</p>'}` : '') + `<button type="button" class="soft-btn wide" onclick="const k=coverNow.kind;coverNow=null;showTab(k)">Cancel</button>`;
}
function saveCover() {
  const c = coverNow, title = document.getElementById('cover-title').value.trim(), by = document.getElementById('cover-by')?.value || '', err = document.getElementById('cover-err');
  if (!title) { err.textContent = 'Add the name.'; return; }
  if (c.kind === 'safe') { coverNow = null; trail.pop(); return checkRecall(title); }
  const had = shelfHas(c.kind, title);
  if (!had && !addToShelf(c.kind, title, by)) return;
  const k = title.slice(0, 140).toLowerCase();
  setShelf(c.kind, getShelf(c.kind).map(x => String(x.title).toLowerCase() === k ? { ...x, pic: c.pic } : x));
  const kind = c.kind; coverNow = null;
  // One picture does both jobs: the toy is on his list, and its name is looked up.
  if (kind === 'toys') { trail = [{ tab: 'toys', arg: '' }]; return checkRecall(title, had ? 'It was already on your toy list.' : 'Added to your toys.'); }
  showTab(kind);
  showUndo(had ? 'Picture added. It was already on your list.' : 'Added.', null);
}
if (typeof module !== 'undefined') module.exports = { understandDay, spokenWhen, coverWords, spanWords };
