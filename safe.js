// "Is this safe?": a recall check, and what to look for and skip in car seats, cribs and toys at his age.
// Loaded before shell.js; everything runs later, when the app calls it. Nothing here is saved on the phone.
//
// Rules for the words: a clean search is never called safe, nothing is ranked or called "best", and every line comes
// from the pages in SAFE_SRC (read January 2027). "he", "his" and {name} are swapped for the child's own.
const SAFE_AAP = 'https://www.healthychildren.org/English/';
const SAFE_SRC = {
  checkup: ['AAP: car seat checkup', SAFE_AAP + 'safety-prevention/on-the-go/Pages/Car-Safety-Seat-Checkup.aspx'],
  seats: ['AAP: car seats for families', SAFE_AAP + 'safety-prevention/on-the-go/Pages/Car-Safety-Seats-Information-for-Families.aspx'],
  nhtsa: ['NHTSA: car seats by age', 'https://www.nhtsa.gov/equipment/car-seats-and-booster-seats'],
  used: ['NHTSA: used car seat checklist', 'https://www.nhtsa.gov/car-seats-and-booster-seats/used-car-seat-safety-checklist'],
  sleep: ['AAP: safe sleep', SAFE_AAP + 'ages-stages/baby/sleep/Pages/a-parents-guide-to-safe-sleep.aspx'],
  room: ["AAP: make baby's room safe", SAFE_AAP + 'safety-prevention/at-home/Pages/Make-Babys-Room-Safe.aspx'],
  crib: ['AAP: choosing a crib', SAFE_AAP + 'ages-stages/prenatal/decisions-to-make/Pages/Choosing-a-Crib.aspx'],
  cribTips: ['CPSC: crib safety tips', 'https://www.cpsc.gov/safety-education/safety-guides/cribs/crib-safety-tips'],
  banned: ['CPSC: banned sleep products', 'https://www.cpsc.gov/Business--Manufacturing/Business-Education/Business-Guidance/Safe-Sleep-for-Babies-Act-Business-Guidance'],
  bunk: ['AAP: bunk beds', SAFE_AAP + 'healthy-living/sleep/Pages/Bunk-Beds-Safety-Information-for-Parents.aspx'],
  toys: ['AAP: how to buy safe toys', SAFE_AAP + 'safety-prevention/at-home/Pages/How-to-Buy-Safe-Toys.aspx'],
  toyPick: ['AAP: what to look for in a toy', SAFE_AAP + 'ages-stages/baby/Pages/What-to-Look-for-in-a-Toy.aspx'],
  choking: ['AAP: choking prevention', SAFE_AAP + 'health-issues/injuries-emergencies/Pages/Choking-Prevention.aspx'],
  beads: ['AAP: water beads', SAFE_AAP + 'safety-prevention/at-home/Pages/Water-Beads-Harmful.aspx'],
  magnets: ['AAP: magnets', SAFE_AAP + 'safety-prevention/at-home/Pages/Dangers-of-Magnetic-Toys-and-Fake-Piercings.aspx']
};
// { title, lead, look, skip, src }. The first three of each list show; the rest wait behind "Show all".
// With no birthday saved the age is unknown, and the app's usual guess of 2 years is used.
function safeGuide(kind, months) {
  const mo = months ?? 24;
  const fits = ['Fits his height and weight', 'Check the limits for that seat.'], whole = ['All its labels, parts and booklet', 'The labels give the model and the date it was made.'];
  const seatSkip = [['It was in a crash', 'After a small one, ask the maker.'], ["You don't know its history", ''], ['It expired', 'No date? Stop 6 years after it was made.'], ['It is cracked or missing parts', ''], ['It needs extra pads', 'Use only what came with it or the maker approves.']];
  const back = ['Rides in the back seat', 'Until he is 13.'], belt = ['The belt sits right', 'Low across his thighs, and across the middle of his chest, off his neck.'];
  const crib = [['A snug mattress', 'No more than two fingers fit at the side.'], ['Slats close together', 'No wider than a soda can, 2⅜ inches.'], ['Made after June 2011', 'Older cribs may not meet the safety rules.']];
  const danger = ['Button batteries and strong magnets', 'Very dangerous if he swallows one.'], beads = ['Water beads', 'Safest not to have them at home.'], balloons = ['Balloons', 'They can choke a child under 8.'], loud = ['Loud toys, and toys that shoot', ''];
  const tough = ['Strong plastic and tight seams', 'Thin plastic can break into sharp pieces.'], clean = ['“Nontoxic” on the label', ''];
  if (kind === 'seats') {
    const g = { title: 'Car seats', skipTitle: 'Skip it if', skip: seatSkip, src: ['checkup', 'seats', 'nhtsa', 'used'] };
    if (mo < 48) return { ...g, lead: 'No one seat is the safest. Pick one that fits him and your car, and use it every time.', look: [fits, ['Faces backward', mo < 24 ? 'Keep him this way as long as the seat allows.' : 'As long as the seat allows. Past its limit, he faces front in a harness.'], whole, back] };
    if (mo < 96) return { ...g, lead: 'A harness seat first, then a booster.', look: [['A harness while he still fits it', 'Check that seat’s height and weight limits.'], ['Then a booster', 'Always with a lap and shoulder belt.'], belt, back, whole] };
    return { ...g, lead: 'A booster until the seat belt fits him.', look: [['A booster until the belt fits', 'Most often at 4 feet 9 inches, between 8 and 12 years old.'], belt, back, ['His knees bend over the edge of the seat', 'He sits back without slouching the whole ride.'], whole] };
  }
  if (kind === 'sleep') {
    if (mo < 12) return { title: 'Cribs and sleep', look: [['Flat and firm', "The mattress doesn't dent under him."], crib[0], ['Just a fitted sheet', 'No blankets, pillows or toys.'], crib[1], crib[2]],
      skip: [['Crib bumpers', 'Padded ones are banned in the US.'], ['Sleepers that tilt', 'Banned if they tilt more than 10 degrees.'], ['Weighted blankets, sleepers and swaddles', ''], ['Loungers and nursing pillows for sleep', ''], ['Cribs with a side that drops', '']],
      note: ['Asleep in the car seat or swing?', 'Move him to a firm, flat bed, on his back, as soon as you can.'], src: ['sleep', 'room', 'crib', 'cribTips', 'banned'] };
    if (mo < 36) return { title: 'Cribs and sleep', look: [['The mattress at its lowest', 'Set it there before he can stand.'], ...crib],
      skip: [['A crib he has outgrown', 'Move him to a bed at 35 inches tall, or once he climbs out.'], ['Crib bumpers', 'Padded ones are banned in the US.'], ['Cribs with a side that drops', '']], src: ['room', 'crib', 'cribTips', 'banned'] };
    return { title: 'Beds and sleep', look: [['Bunk beds: a rail on the top bunk', 'The gap beside the rail is 3½ inches or less.'], ['Bunk beds: a snug top mattress', "It can't ride up over the edge."], ['Bunk beds: a ladder and a night-light', 'So he can see the way down.']],
      skip: [mo < 72 ? ['The top bunk', 'Not until he is 6.'] : ['The top bunk for anyone under 6', 'Like a younger brother or sister.'], ['A crib he has outgrown', 'Move him to a bed at 35 inches tall, or once he climbs out.']], src: ['bunk', 'crib'] };
  }
  if (mo < 36) return { title: 'Toys', swallow: true, look: [['Every part is bigger than his mouth', ''], ['The right age on the box', 'It’s about safety, not skill.'], tough, clean], skip: [danger, beads, balloons, ['Loose ribbons or tiny pellets inside', ''], loud], src: ['toys', 'toyPick', 'choking', 'beads', 'magnets'] };
  const plug = ['“UL Approved” if it plugs in', ''];
  return { title: 'Toys', swallow: true, look: [['The right age on the box', 'It’s about safety, not skill.'], tough, clean, plug],
    skip: [danger, loud, ...(mo < 96 ? [balloons] : []), ...(mo < 144 ? [['Chemistry sets and hobby kits', 'Not until he is 12.']] : []), beads, ['Small pieces near a younger child', 'They can choke a child under 3.']], src: ['toys', 'toyPick', 'choking', 'beads', 'magnets'] };
}

let safeKind = 'seats', safeAll = false;
function renderSafe() {
  const row = (k, t) => `<button type="button" class="row" onclick="showTab('safeguide',{arg:'${k}'})"><span class="row-a">${t}</span>${svg('go', 20)}</button>`, beds = safeGuide('sleep', ageMo()).title;
  document.getElementById('safe-content').innerHTML = `<div class="guide-top safe-ask"><h2>Has it been recalled?</h2>
      <label class="form-label" for="safe-name">Brand and name</label><input class="form-input" id="safe-name" maxlength="120" autocomplete="off" enterkeyhint="search" placeholder="Like Graco SnugRide" onkeydown="if(event.key==='Enter')askRecall()" />
      <p class="field-err" id="safe-err" role="alert"></p>
      <button type="button" class="dark-btn wide" onclick="askRecall()">Check</button>
      <label class="soft-btn wide file-btn safe-photo">${svg('camera')} Take a picture of the label<input type="file" accept="image/*" aria-label="Take a picture of the label" onchange="startCover('safe',this)" /></label></div>
    <div class="head-row"><h2>What to look for</h2></div><div class="rows">${row('seats', 'Car seats')}${row('sleep', beds)}${row('toys', 'Toys')}</div>`;
}
function askRecall() {
  const i = document.getElementById('safe-name');
  if (i.value.trim().length < 2) { document.getElementById('safe-err').textContent = 'Type the brand and name.'; return i.focus(); }
  checkRecall(i.value);
}
function renderSafeGuide() {
  const el = document.getElementById('safeguide-content'), g = safeGuide(safeKind, ageMo());
  const list = (items, mark) => `<ul class="safe-list">${(safeAll ? items : items.slice(0, 3)).map(([a, b]) => `<li>${svg(mark, 22)}<span><strong>${personal(a)}</strong>${b ? `<small>${personal(b)}</small>` : ''}</span></li>`).join('')}</ul>`;
  el.innerHTML = `<h2 class="big-h">${g.title}</h2>${g.lead ? `<p class="quiet">${personal(g.lead)}</p>` : ''}
    <div class="guide-top safe-box"><h3>Look for</h3>${list(g.look, 'tick')}</div><div class="guide-top safe-box plain"><h3>${g.skipTitle || 'Skip these'}</h3>${list(g.skip, 'no')}</div>
    ${!safeAll && (g.look.length > 3 || g.skip.length > 3) ? '<button type="button" class="soft-btn wide" onclick="safeAll=true;renderSafeGuide()">Show all</button>' : ''}
    ${g.note ? `<p class="safe-note"><strong>${personal(g.note[0])}</strong> ${personal(g.note[1])}</p>` : ''}
    ${g.swallow ? `<button type="button" class="sos-row" onclick="showTab('emergency')">${svg('phone', 22)} ${personal('He may have swallowed one')}</button>` : ''}
    <button type="button" class="dark-btn wide" onclick="showTab('safe')">Check for a recall</button>
    <details class="plan-week"><summary>Where this comes from</summary>${g.src.map(safeSrc).join('')}</details>`;
}
const safeSrc = k => `<a class="src" href="${SAFE_SRC[k][1]}" target="_blank" rel="noopener">${SAFE_SRC[k][0]}</a>`;

// ── THE RECALL CHECK ──────────────────────────
let recallNow = null; // { q, note, state:'asking'|'done'|'failed', matches, near, more, checked, open }
const RECALL_LISTS = [['products', 'Product recalls'], ['warnings', 'Product safety warnings'], ['seats', 'Car seat recalls']];
async function checkRecall(q, note = '') {
  const mine = recallNow = { q: String(q).trim().slice(0, 120), note, state: 'asking', open: 0 };
  showTab('recall');
  await askLists(mine);
}
async function askLists(mine) {
  mine.offline = !navigator.onLine;
  if (mine.offline) { mine.state = 'failed'; renderRecall(); return; }
  mine.state = 'asking'; renderRecall();
  const stop = new AbortController(), timer = setTimeout(() => stop.abort(), 15000);
  try {
    const r = await fetch('/api/recalls?q=' + encodeURIComponent(mine.q), { signal: stop.signal });
    if (!r.ok) throw new Error('status ' + r.status);
    const d = await r.json();
    if (!Array.isArray(d.matches) || !Array.isArray(d.near) || !d.checked) throw new Error('odd answer');
    Object.assign(mine, { matches: d.matches, near: d.near, more: Number(d.more) || 0, checked: d.checked, state: 'done' });
  } catch (e) { mine.state = 'failed'; mine.offline = e instanceof TypeError; }
  clearTimeout(timer);
  if (recallNow === mine && activeTab === 'recall') renderRecall();
}
// What to tell him. Nothing found only counts when all three lists answered.
function recallAnswer(r) {
  if (r.state !== 'done') return r.state;
  if (r.matches.length) return 'found';
  if (r.near.length) return 'near';
  return RECALL_LISTS.every(([k]) => r.checked[k] === true) ? 'none' : 'failed';
}
const recallUrl = u => /^https:\/\/([\w-]+\.)*(cpsc|nhtsa)\.gov\//.test(u) ? u : 'https://www.cpsc.gov/Recalls';
const recallDay = d => { const x = /^(\d{4})-(\d\d)-(\d\d)$/.exec(d); return x ? new Date(+x[1], x[2] - 1, +x[3]).toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' }) : ''; };
function recallBody(m) {
  const tel = String(m.phone || '').replace(/\D/g, '');
  return `<h3>If it's yours, do this first</h3><p>${escHtml(m.todo || 'Stop using it until you have read the notice.')}</p>
    ${tel.length >= 10 ? `<a class="soft-btn wide" href="tel:${tel}">${svg('phone', 22)} Call ${escHtml(m.phone)}</a>` : ''}
    <h3>Is it yours?</h3><p>Not every one may be recalled. Match your model number, and the date it was made, to the notice.</p>${m.which ? `<details class="recall-which"><summary>Which ones</summary><p>${escHtml(m.which)}</p></details>` : ''}
    <a class="dark-btn wide" href="${escHtml(recallUrl(m.url))}" target="_blank" rel="noopener">${recallUrl(m.url) === 'https://www.cpsc.gov/Recalls' ? 'Find it on the official list' : 'Open the official notice'}</a>`;
}
function renderRecall() {
  const el = document.getElementById('recall-content'), r = recallNow;
  if (!r) { el.innerHTML = ''; return; }
  const a = recallAnswer(r), q = `<p class="steps">${escHtml(r.q)}</p>`, note = r.note ? `<p class="recall-note" role="status">${svg('tick', 20)} ${escHtml(r.note)}</p>` : '';
  const again = `<button type="button" class="soft-btn wide" onclick="showTab('safe')">Check another</button>`, retry = '<button type="button" class="dark-btn wide" onclick="askLists(recallNow)">Try again</button>';
  const missed = a === 'found' || a === 'near' ? RECALL_LISTS.filter(([k]) => !r.checked[k]).map(([, t]) => t.toLowerCase()) : [];
  const late = missed.length ? `<p class="quiet">I couldn't check ${missed.join(' or ')}. There may be more.</p>` : '';
  const more = r.more ? `<p class="quiet">${r.more} more. Add the model name to narrow it down.</p>` : '';
  if (a === 'asking') el.innerHTML = `${note}<div class="guide-top" role="status">${q}<h2>Checking</h2><p>Looking through the official recall lists.</p></div>`;
  else if (a === 'found' && r.matches.length === 1) { const m = r.matches[0];
    el.innerHTML = `<div class="guide-top recall-red" role="alert">${q}<h2>${svg('alert', 30)} This may be recalled.</h2><p><strong>${escHtml(m.name)}</strong></p><p>${escHtml(m.why)}</p><p class="steps">${recallDay(m.date)}</p></div><div class="recall-body">${recallBody(m)}</div>${late}${note}${again}`; }
  else if (a === 'found' || a === 'near') { const l = a === 'found' ? r.matches : r.near, n = l.length + r.more;
    el.innerHTML = `<div class="guide-top${a === 'found' ? ' recall-red' : ''}" role="alert">${q}<h2>${svg('alert', 30)} ${a === 'found' ? 'This may be recalled.' : 'No exact match.'}</h2><p>${a === 'found' ? `${n} notices match that name. See if yours is one of them.` : 'These notices have part of that name. Yours could still be one of them.'}</p></div>
      ${l.map((m, i) => `<div class="fold"><button type="button" class="fold-top" aria-expanded="${r.open === i + 1}" onclick="recallNow.open=${r.open === i + 1 ? 0 : i + 1};renderRecall()"><span><strong>${escHtml(m.name)}</strong><small>${recallDay(m.date)}. <span class="two-lines">${escHtml(m.why)}</span></small></span>${svg('go', 20)}</button>${r.open === i + 1 ? `<div class="recall-body">${recallBody(m)}</div>` : ''}</div>`).join('')}${more}${late}${note}${again}`; }
  else if (a === 'none') el.innerHTML = `${note}<div class="guide-top" role="status">${q}<h2>No recall found.</h2><p>That doesn't mean it's safe. Some unsafe products never get on a list. Check the spelling too.</p></div>
      <div class="head-row"><h2>Checked just now</h2></div><div class="rows">${RECALL_LISTS.map(([, t]) => `<div class="row"><span class="row-a">${t}</span><span class="row-b">No match</span></div>`).join('')}</div>
      <button type="button" class="dark-btn wide" onclick="${r.note ? "showTab('safeguide',{arg:'toys'})" : "showTab('safe')"}">${r.note ? 'See what to look for' : 'Check another'}</button>`;
  else el.innerHTML = `${note}<div class="guide-top" role="alert">${q}<h2>${r.offline ? "I can't check offline." : "I couldn't check."}</h2><p>${r.offline ? 'The recall check needs the internet, so I don\'t know if this was recalled.' : 'A recall list didn\'t answer, so I don\'t know if this was recalled.'}</p></div>${retry}${again}
      <div class="head-row"><h2>Or look yourself</h2></div><a class="src" href="https://www.cpsc.gov/Recalls" target="_blank" rel="noopener">CPSC: toys, cribs and more</a><br><a class="src" href="https://www.nhtsa.gov/recalls" target="_blank" rel="noopener">NHTSA: car seats</a>`;
}
if (typeof module !== 'undefined') module.exports = { safeGuide, SAFE_SRC, recallAnswer, recallUrl };
