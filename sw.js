// Keeps a copy of Dad Tracker on the phone, so it opens without internet.
//
// Two rules keep an old copy from hiding a fix:
//   1. Opening the app asks the server first and compares every app file with the saved copy. There is no version number
//      to forget. The saved copy only opens when the server can't be reached, or is slower than WAIT.
//   2. The app's files are saved and swapped as one set, so an old page never runs with a new script.
// The list of files comes from index.html itself, so taking a file out of the app (or going back to an older version)
// can't leave phones stuck. Records are not here: they live in localStorage, which this file can't touch.
//
// Fonts, icons and the label reader (everything under assets/ except styles and scripts index.html loads) are saved once
// and not asked for again. To change one of those, give it a new name.
const WAIT = 2500, GIVE_UP = 30000, CHECK_GAP = 5000;
const META = 'dad-meta', SET = 'dad-set-', FILES = 'dad-files';
const HOME = new URL('./', self.location.href).href;
const EXTRAS = ['nudges.json', 'manifest.webmanifest', 'assets/icon-180.png'];

const meta = {
  async get(k) { const r = await (await caches.open(META)).match(HOME + k); return r ? r.text() : ''; },
  async put(k, v) { return (await caches.open(META)).put(HOME + k, new Response(v)); },
  async drop(k) { return (await caches.open(META)).delete(HOME + k); }
};
async function ask(url, stop) { return fetch(url, { cache: 'no-cache', credentials: 'same-origin', signal: stop.signal }); }
// A hotel sign-in page or an error page must never be saved as the app.
const isType = (r, t) => r.ok && !r.redirected && (r.headers.get('content-type') || '').includes(t);

// Everything the app needs right now, from the server, or an error if any of it is missing.
async function fromServer() {
  const stop = new AbortController(), timer = setTimeout(() => stop.abort(), GIVE_UP);
  try {
    const page = await ask(HOME, stop);
    if (!isType(page, 'text/html')) throw new Error('no page');
    const html = await page.clone().text();
    if (!html.includes('<title>Dad Tracker</title>')) throw new Error('not the app');
    const needed = [...new Set([...html.matchAll(/<(?:script|link)\b[^>]*?(?:src|href)="\.\/([^"]+\.(?:js|css))"/g)].map(m => m[1]))];
    const got = await Promise.all(needed.map(async f => {
      const r = await ask(HOME + f, stop);
      if (!isType(r, f.endsWith('.css') ? 'css' : 'javascript')) throw new Error('missing ' + f);
      return [HOME + f, r];
    }));
    const extra = await Promise.all(EXTRAS.map(async f => {
      const r = await ask(HOME + f, stop);
      if (r.status === 404) return null;
      if (!r.ok || r.redirected || isType(r, 'text/html')) throw new Error('missing ' + f);
      return [HOME + f, r];
    }));
    const all = [[HOME, page], ...got, ...extra.filter(Boolean)];
    // Read to the end, so a download that stops halfway counts as a failure.
    return new Map(await Promise.all(all.map(async ([u, r]) => [u, { type: r.headers.get('content-type') || '', body: await r.arrayBuffer() }])));
  } finally { clearTimeout(timer); }
}
function sameBytes(a, b) {
  if (a.byteLength !== b.byteLength) return false;
  const x = new Uint8Array(a), y = new Uint8Array(b);
  for (let i = 0; i < x.length; i++) if (x[i] !== y[i]) return false;
  return true;
}
async function sameSet(name, files) {
  if (!name || !await caches.has(name)) return false;
  const c = await caches.open(name);
  if ((await c.keys()).length !== files.size) return false;
  for (const [u, f] of files) { const r = await c.match(u); if (!r || !sameBytes(await r.arrayBuffer(), f.body)) return false; }
  return true;
}

// Asks the server for the app. True when a newer set is saved and waiting for the next time the app opens.
let checking = null, checkedAt = 0, lastAnswer = false;
function check() {
  return checking ||= (async () => {
    const files = await fromServer(), now = await meta.get('current'), next = await meta.get('next');
    if (await sameSet(now, files)) { if (next) { await meta.drop('next'); await caches.delete(next); } lastAnswer = false; }
    else if (await sameSet(next, files)) lastAnswer = true;
    else {
      const name = SET + Date.now() + '-' + Math.random().toString(36).slice(2, 7), c = await caches.open(name);
      try { for (const [u, f] of files) await c.put(u, new Response(f.body, { headers: { 'content-type': f.type } })); }
      catch (e) { await caches.delete(name); throw e; } // out of room: keep the set that works
      await meta.put('next', name);
      if (next) await caches.delete(next);
      lastAnswer = true;
    }
    checkedAt = Date.now();
    return lastAnswer;
  })().finally(() => { checking = null; });
}
// Moves to the waiting set. Only done as the app opens, so a page that is already open keeps its own files.
async function useNext() {
  const next = await meta.get('next'), now = await meta.get('current');
  if (!next || !await caches.has(next)) return now;
  await meta.put('current', next); await meta.drop('next');
  for (const k of await caches.keys()) if (k.startsWith(SET) && k !== next && k !== now) await caches.delete(k);
  return next;
}
const tell = async msg => { for (const c of await self.clients.matchAll({ type: 'window', includeUncontrolled: true })) c.postMessage(msg); };

// Fonts and icons, so text and buttons look right offline. Missing ones are tried again next time.
async function saveFonts() {
  const name = await meta.get('next') || await meta.get('current');
  if (!name) return;
  const set = await caches.open(name), keep = await caches.open(FILES);
  for (const q of await set.keys()) {
    if (!/\.css$/.test(q.url)) continue;
    const css = await (await set.match(q)).text();
    for (const [, u] of css.matchAll(/url\(["']?(\.[^"')]+\.woff2[^"')]*)/g)) {
      const url = new URL(u, q.url).href;
      if (!url.startsWith(HOME) || await keep.match(url)) continue;
      try { const r = await fetch(url); if (r.ok && !isType(r, 'text/html')) await keep.put(url, r); } catch (e) { return; }
    }
  }
}

async function openApp(event) {
  const now = await useNext();
  const saved = async name => { if (!name || !await caches.has(name)) return null; return (await caches.open(name)).match(HOME); };
  const asked = check();
  event.waitUntil(asked.then(saveFonts).catch(() => {}));
  const copy = await saved(now);
  if (!copy) { // nothing saved yet, or the phone cleared it
    try { await asked; return await saved(await useNext()) || await fetch(HOME); } catch (e) { return fetch(HOME); }
  }
  const quick = await Promise.race([asked.then(() => 'answered', () => 'failed'), new Promise(ok => setTimeout(ok, WAIT, 'slow'))]);
  if (quick === 'answered') return await saved(await useNext()) || copy;
  // Opened from the saved copy. If the server turns out to have a newer one, the page is told.
  if (quick === 'slow') event.waitUntil(asked.then(newer => newer && tell({ type: 'newer' }), () => {}));
  return copy;
}
async function appFile(req) {
  const url = new URL(req.url), now = await meta.get('current');
  if (now && await caches.has(now)) { const r = await (await caches.open(now)).match(url.origin + url.pathname); if (r) return r; }
  if (!url.href.startsWith(HOME + 'assets/')) return fetch(req);
  const keep = await caches.open(FILES), had = await keep.match(url.href);
  if (had) return had;
  const r = await fetch(req);
  if (r.ok && r.status === 200 && !isType(r, 'text/html')) { try { await keep.put(url.href, r.clone()); } catch (e) { /* out of room */ } }
  return r;
}

self.addEventListener('install', e => e.waitUntil((async () => { await check(); await self.skipWaiting(); })()));
self.addEventListener('activate', e => e.waitUntil((async () => { await useNext(); await self.clients.claim(); })()));
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== self.location.origin || !url.href.startsWith(HOME)) return;
  const rest = url.pathname.slice(new URL(HOME).pathname.length);
  if (rest.startsWith('api/') || rest === 'sw.js' || rest.startsWith('.netlify/')) return; // always live: the AI and the recall check
  if (e.request.mode === 'navigate') { if (rest === '' || rest === 'index.html') e.respondWith(openApp(e)); return; }
  e.respondWith(appFile(e.request));
});
self.addEventListener('message', e => {
  const type = e.data && e.data.type;
  if (type !== 'check') return;
  e.waitUntil((async () => {
    try {
      const newer = Date.now() - checkedAt < CHECK_GAP ? lastAnswer && !!await meta.get('next') : await check();
      if (newer && e.source) e.source.postMessage({ type: 'newer' });
      await saveFonts();
    } catch (err) { /* offline: the saved copy is fine */ }
  })());
});
