// Keeping records safe: opening without internet (sw.js), picking up new versions, and moving to the Home Screen.
//
// On an iPhone, Safari can erase a website's records after 7 days of use without a visit to it. An app on the Home Screen
// has its own count, but also its own empty storage, so records have to be carried over with a backup.
//   https://webkit.org/blog/10218/full-third-party-cookie-blocking-and-more/   https://bugs.webkit.org/show_bug.cgi?id=181849
const onIphone = () => /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
const onHomeScreen = () => navigator.standalone === true || matchMedia('(display-mode: standalone)').matches;
// A made-up child is open: sample-children.js hands the page a stand-in for localStorage.
const lookingAround = () => !!(Object.getOwnPropertyDescriptor(window, 'localStorage') || {}).value;

// ── NEW VERSIONS ──────────────────────────────
// A page that is already open asks for a newer version when he comes back to it. It loads by itself only when nothing
// could be lost: he is on Home and hasn't touched anything. Otherwise a bar offers it.
let touched = false, newerWaiting = false;
function midTask() {
  const at = document.activeElement;
  return touched || activeTab !== 'home' || isSetupIncomplete() || !document.getElementById('log-sheet-wrap').hidden || (at && /INPUT|TEXTAREA|SELECT/.test(at.tagName));
}
function loadNewer() { location.reload(); }
function newerReady() {
  newerWaiting = true;
  if (!midTask()) return loadNewer();
  document.getElementById('new-note').hidden = false;
}
function askForNewer() { if (navigator.serviceWorker.controller) navigator.serviceWorker.controller.postMessage({ type: 'check' }); }
function startKeeping() {
  if (!('serviceWorker' in navigator) || !window.isSecureContext) return;
  for (const e of ['pointerdown', 'keydown']) addEventListener(e, () => { touched = true; }, { capture: true, passive: true });
  navigator.serviceWorker.addEventListener('message', e => { if (e.data && e.data.type === 'newer') newerReady(); });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) return;
    touched = false;
    if (newerWaiting) newerReady(); else askForNewer();
  });
  setInterval(() => { if (!document.hidden) askForNewer(); }, 30 * 60e3);
  addEventListener('load', () => navigator.serviceWorker.register('./sw.js', { updateViaCache: 'none' }).catch(() => {}));
}

// ── WHAT IS SAVED HERE ────────────────────────
// A short count, so he can see the same numbers before and after moving.
function recordCounts(read) {
  const list = k => { try { const v = JSON.parse(read(k) || '[]'); return Array.isArray(v) ? v.length : 0; } catch (e) { return 0; } };
  return [['Feeds, naps and diapers', 'day-log'], ['Medicine doses', 'meds'], ['Sick days', 'sick-days'], ['Doctor visits', 'visits'], ['Growth', 'growth'], ['Memories', 'memories'], ['Moods', 'moods'], ['Nights of sleep', 'sleep-log'], ['Calendar', 'events'], ['Contacts', 'contacts']]
    .map(([name, k]) => [name, list(k)]).filter(([, n]) => n);
}
const countRows = c => c.length ? `<div class="rows">${c.map(([t, n]) => `<div class="row"><span class="row-a">${t}</span><span class="row-b">${n}</span></div>`).join('')}</div>` : '<p class="quiet">No records yet.</p>';
const countsHere = () => recordCounts(k => localStorage.getItem(k));

// ── HOME SCREEN ───────────────────────────────
const ADD_STEPS = [
  'In Safari, tap <strong>Share</strong>, the square with an arrow. If you don\'t see it, tap <strong>•••</strong> first.',
  'Scroll down and tap <strong>Add to Home Screen</strong>. You may have to tap <strong>View More</strong> first.',
  'If you see <strong>Open as Web App</strong>, leave it on. Then tap <strong>Add</strong>.'
];
const stepList = l => `<ol class="keep-steps">${l.map(s => `<li>${s}</li>`).join('')}</ol>`;
// Shown on Home in iPhone Safari. Once he has moved, it warns that this copy is the old one.
function movedCard() {
  if (lookingAround() || onHomeScreen() || !localStorage.getItem('moved-home')) return '';
  return `<div class="keep-old" role="note"><strong>This is your old copy.</strong><span>Open Dad Tracker from your Home Screen. What you log here won't show up there, medicine doses too.</span><button type="button" class="chip-btn" onclick="localStorage.removeItem('moved-home');renderHome()">I still use this one</button></div>`;
}
function homeScreenCard() {
  if (lookingAround() || !onIphone() || onHomeScreen() || localStorage.getItem('moved-home') || activeSickDay() || !hasSavedRecords()) return '';
  if (Number(localStorage.getItem('hs-later') || 0) > Date.now()) return '';
  return `<div class="backup-bar" id="hs-card"><span>Safari can erase these records after 7 days without a visit.</span><span class="backup-bar-acts">
    <button type="button" class="backup-go" onclick="showTab('homescreen')">Keep them safe</button>
    <button type="button" class="backup-skip" onclick="store('hs-later',String(Date.now()+3*864e5));renderHome()">Not now</button></span></div>`;
}
function renderHomeScreen() {
  const el = document.getElementById('homescreen-content'), last = localStorage.getItem('last-backup'), here = countsHere();
  const loadBtn = '<label class="soft-btn wide" style="cursor:pointer">Load a backup<input type="file" accept="application/json,.json" style="display:none" onchange="pickBackup(this)" /></label><div id="homescreen-restore"></div>';
  const offline = '<div class="head-row"><h2>Without internet</h2></div><p class="quiet">The app still opens and saves. Only the AI and the recall check need the internet.</p>';
  if (lookingAround()) { el.innerHTML = '<div class="guide-top"><h2>This is a made-up child.</h2><p>Go back to your own child first, then open this page again.</p></div>'; return; }
  if (onHomeScreen()) {
    el.innerHTML = `<div class="guide-top"><h2>You're on the Home Screen app.</h2><p>Your records are kept here, apart from Safari.</p></div>
      <div class="head-row"><h2>Saved in this app</h2></div>${countRows(here)}
      <button type="button" class="dark-btn wide" onclick="downloadBackup()">Save a backup</button><p class="quiet" id="homescreen-msg" role="status"></p>
      <div class="head-row"><h2>Bring records from Safari</h2></div><p class="quiet">Open Dad Tracker in Safari and save a backup there. Then load that file here. It replaces everything in this app.</p>${loadBtn}${offline}`;
    return;
  }
  if (!onIphone()) {
    el.innerHTML = `<div class="guide-top"><h2>Put it on your Home Screen</h2><p>On an Android phone, open the Chrome menu and tap <strong>Add to Home screen</strong>. Your records stay where they are.</p><p>On an iPhone, open this page on the phone for the steps.</p></div>${offline}`;
    return;
  }
  if (!here.length && !hasSavedRecords()) {
    el.innerHTML = `<div class="guide-top"><h2>Put it on your Home Screen</h2><p>Safari can erase what you save after 7 days without a visit. The Home Screen app isn't part of that.</p>${stepList(ADD_STEPS)}<p>Then always open it from there.</p></div>${offline}`;
    return;
  }
  el.innerHTML = `<div class="guide-top"><h2>Move to your Home Screen</h2><p>The Home Screen app starts <strong>empty</strong>. Your records stay in Safari until you bring them over, so save a backup first.</p></div>
    <div class="head-row"><h2>1. Save a backup</h2></div>
    <button type="button" class="dark-btn wide" onclick="downloadBackup()">${last ? 'Save a new backup' : 'Save a backup'}</button>
    <p class="quiet" id="homescreen-msg" role="status">${last ? 'Last backup: ' + fmtDay(last) + '. Save a new one so nothing is missing.' : ''}</p>
    <p class="quiet">Then open the <strong>Files</strong> app and check you can see it, usually in Downloads. It starts with dad-tracker-backup.</p>
    <div class="head-row"><h2>2. Add the app</h2></div>${stepList(ADD_STEPS)}
    <div class="head-row"><h2>3. Load the backup there</h2></div>${stepList(['Open Dad Tracker from your Home Screen.', 'Tap <strong>Restore from a backup</strong> and choose the file.', 'Check that the numbers match these.'])}
    ${countRows(here)}
    <p class="quiet">Don't clear Safari until they match.</p>
    <button type="button" class="soft-btn wide" onclick="store('moved-home','1');showTab('home')">The numbers match. I've moved</button>${offline}`;
}
// The setup screen: on an iPhone, the best time to move is before anything is saved.
function setupHomeHint() {
  const el = document.getElementById('setup-home');
  if (!el) return;
  if (onHomeScreen() && onIphone()) el.innerHTML = `<div class="guide-top keep-hint"><p><strong>Used Dad Tracker in Safari before?</strong> Your records are still there, they just don't move by themselves. Save a backup in Safari, then tap <strong>Restore from a backup</strong>.</p><label class="soft-btn wide" for="setup-restore-file" style="cursor:pointer">Restore from a backup</label></div>`;
  else if (onIphone()) el.innerHTML = `<details class="guide-top keep-hint"><summary>On an iPhone, add this to your Home Screen first</summary><p>Safari can erase what you save after 7 days without a visit. The Home Screen app isn't part of that.</p>${stepList(ADD_STEPS)}<p>Then open it from there and set it up.</p></details>`;
  else el.innerHTML = '';
}
