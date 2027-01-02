// Looks a product up on three official US lists: CPSC recalls, CPSC product safety warnings (a separate list that the
// recall search leaves out) and NHTSA car seat recalls. Free, no key. Nothing is saved.
// GET /api/recalls?q=graco snugride
//   { matches, near, more, checked:{ products, warnings, seats } }
//   matches: every word he typed is in the notice. near: only some are, so he has to look.
//   checked: false means that list did not answer. The app must then never say "No recall found".

const CPSC = 'https://www.saferproducts.gov/RestWebServices/Recall?format=json&';
const WARNINGS = 'https://www.cpsc.gov/s3fs-public/recall-data/product_safety_warning_listing.csv';
const SEATS = 'https://data.transportation.gov/resource/6axg-epim.json?recall_type=Child%20Seat&$limit=5000';
const SHOW = 8;

// Words too common to find anything by. They still count once a notice is found by a better word.
const COMMON = new Set('a an and the for of with in on by to my from baby babies infant toddler child children kid kids toy toys car seat seats crib cribs bed beds set sets pack new inc llc co company product products model black white blue pink gray grey red green'.split(' '));
const stem = w => w.length > 3 ? w.replace(/(?<=[^s])s$/, '') : w;
export const wordsOf = t => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/['’]s\b|['’®™]/g, '').split(/[^a-z0-9]+/).filter(Boolean).map(stem);

// How many of the typed words a notice has. "snug ride" and "snugride" are the same.
export function hits(words, text) {
  const list = wordsOf(text), has = new Set(list);
  for (let i = 1; i < list.length; i++) has.add(list[i - 1] + list[i]);
  return words.filter((w, i) => has.has(w) || (i && has.has(words[i - 1] + w)) || (i + 1 < words.length && has.has(w + words[i + 1])));
}

export function readCsv(text) {
  const rows = [[]]; let cell = '', quoted = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) { if (c === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else quoted = false; } else cell += c; }
    else if (c === '"') quoted = true;
    else if (c === ',') { rows.at(-1).push(cell); cell = ''; }
    else if (c === '\n') { rows.at(-1).push(cell.replace(/\r$/, '')); cell = ''; rows.push([]); }
    else cell += c;
  }
  rows.at(-1).push(cell);
  const head = rows.shift().map(h => h.replace(/^\uFEFF/, '').trim());
  return rows.filter(r => r.length === head.length).map(r => Object.fromEntries(head.map((h, i) => [h, r[i]])));
}

const clean = t => String(t || '').replace(/<[^>]*>/g, ' ').replace(/https?:\S+(\s+lang="[^"]*">)?/g, ' ').replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/&(rsquo|#39|#8217);/g, "'").replace(/\s+/g, ' ').trim();
// Older car seat notices are all in capitals.
const calm = t => { t = clean(t); return t.length > 20 && t === t.toUpperCase() ? t.toLowerCase().replace(/(^|[.!?] )[a-z]/g, m => m.toUpperCase()) : t; };
const sentences = t => calm(t).split(/(?<=[a-z0-9)][.!?]) (?=[A-Z])/);
const cut = (t, n) => t.length <= n ? t : t.slice(0, n).replace(/\s+\S*$/, '') + '…';
const official = (u, host) => { try { const x = new URL(u); return x.protocol === 'https:' && (x.hostname === host || x.hostname.endsWith('.' + host)) ? x.href : ''; } catch { return ''; } };
const phoneIn = t => (/(?:1[-. ])?\(?\b[2-9]\d{2}\)?[-. ]\d{3}[-. ]\d{4}\b/.exec(clean(t)) || [''])[0];
// The notice's own words about what to do. What to do now comes first, and lines about letters in the mail are left out.
export function whatToDo(t) {
  const all = sentences(t).filter(s => s && !/letters?\b.*\b(mailed|sent|expected)|number for this recall|^owners may (also )?contact/i.test(s));
  const now = all.filter(s => /\b(until|stop using|do not use|not use|discontinue|immediately|advised|take .* away)\b/i.test(s));
  return cut([...now, ...all.filter(s => !now.includes(s))].slice(0, 3).join(' '), 420);
}
const day = t => { const d = new Date(t); return isNaN(d) ? '' : d.toISOString().slice(0, 10); };
const names = l => (Array.isArray(l) ? l : []).map(x => clean(x && x.Name)).filter(Boolean);

export const fromCpsc = r => ({
  list: 'products', id: 'c' + r.RecallID, name: cut(names(r.Products)[0] || clean(r.Title), 140), date: day(r.RecallDate), why: cut(sentences(names(r.Hazards)[0] || r.Title)[0], 260),
  todo: whatToDo(names(r.Remedies).join(' ')), phone: phoneIn(r.ConsumerContact), url: official(String(r.URL || '').replace(/^http:/, 'https:'), 'cpsc.gov'),
  which: cut(calm(r.Description), 600), text: [r.Title, r.Description, ...names(r.Products), ...(r.Products || []).map(p => p.Model), ...names(r.Manufacturers), ...names(r.Importers)].join(' ')
});
export const fromWarning = r => ({
  list: 'warnings', id: 'w' + r['Product Safety Warning Number'], name: cut(clean(r['Name of product'] || r['Product Safety Warning Title']), 140), date: day(r['Product Safety Warning Date']), why: cut(sentences(r['Hazard Description'])[0], 260),
  todo: whatToDo(r['Consumer Action']), phone: '', url: official(clean(r['Original Product Safety Warning Announcement']), 'cpsc.gov') || 'https://www.cpsc.gov/Recalls',
  which: cut(calm(r['Description']), 600), text: [r['Product Safety Warning Title'], r['Name of product'], r['Description'], r['Importers'], r['Manufacturers'], r['Distributors']].join(' ')
});
export const fromSeat = r => ({
  list: 'seats', id: 's' + r.nhtsa_id, name: cut(clean(r.manufacturer).replace(/,? (Inc|LLC|Co|Ltd|Corp)\b.*$/i, '') + ' car seat', 140), date: day(r.report_received_date), why: cut(calm(r.subject).replace(/\/FMVSS.*$/, '').replace(/[^.]$/, '$&.') + ' ' + calm(r.consequence_summary), 300).trim(),
  todo: whatToDo(r.corrective_action), phone: phoneIn(r.corrective_action), url: official((r.recall_link && r.recall_link.url) || '', 'nhtsa.gov') || 'https://www.nhtsa.gov/recalls',
  which: cut(calm(r.defect_summary), 600), text: [r.manufacturer, r.subject, r.defect_summary].join(' ')
});

export function sortOut(words, found) {
  const main = words.filter(w => !COMMON.has(w)), key = main.length ? main : words, seen = new Set(), scored = [];
  for (const f of found) {
    if (seen.has(f.id)) continue;
    seen.add(f.id);
    const got = hits(words, f.text).filter(w => key.includes(w)), n = got.length;
    // A notice with only some of the words has to have the first one, usually the brand. "Cups" alone would bring up hundreds.
    if (n && (n === key.length || got.includes(key[0]))) scored.push({ ...f, n, top: hits(words, f.name + ' ' + f.why).length });
  }
  scored.sort((a, b) => b.n - a.n || b.top - a.top || b.date.localeCompare(a.date));
  const out = ({ text, n, top, ...x }) => x, full = scored.filter(f => f.n === key.length), part = scored.filter(f => f.n < key.length);
  return { matches: full.slice(0, SHOW).map(out), near: full.length ? [] : part.slice(0, SHOW).map(out), more: Math.max(0, (full.length || part.length) - SHOW) };
}

async function load(url, as) {
  const r = await fetch(url, { signal: AbortSignal.timeout(8000), headers: { accept: as === 'json' ? 'application/json' : 'text/csv' } });
  if (!r.ok) throw new Error('status ' + r.status);
  return as === 'json' ? r.json() : r.text();
}
const needList = l => { if (!Array.isArray(l)) throw new Error('not a list'); return l; };

// At most 20 searches a minute from one internet address.
export const config = { path: '/api/recalls', rateLimit: { windowLimit: 20, windowSize: 60, aggregateBy: ['ip', 'domain'] } };

export default async (req) => {
  const reply = (status, body) => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
  if (req.method !== 'GET') return reply(405, { error: 'Method not allowed' });
  if (req.headers.get('sec-fetch-site') === 'cross-site') return reply(403, { error: 'Origin not allowed' });
  const raw = (new URL(req.url).searchParams.get('q') || '').slice(0, 120), words = [...new Set(wordsOf(raw))].filter(w => w.length > 1).slice(0, 8);
  if (!words.length) return reply(400, { error: 'Type a name' });
  const main = words.filter(w => !COMMON.has(w)), ask = (main.length ? main : words).slice(0, 4);
  const cpsc = ask.flatMap(w => ['RecallTitle', 'ProductName', 'RecallDescription'].map(f => load(`${CPSC}${f}=${encodeURIComponent(w)}`, 'json').then(needList)));
  const [products, warnings, seats] = await Promise.allSettled([
    Promise.all(cpsc).then(l => l.flat().map(fromCpsc)),
    load(WARNINGS, 'csv').then(t => { const l = readCsv(t); if (!l.length || !('Name of product' in l[0])) throw new Error('not the list'); return l.map(fromWarning); }),
    load(SEATS, 'json').then(l => { if (!needList(l).length) throw new Error('empty'); return l.map(fromSeat); })
  ]);
  const ok = p => p.status === 'fulfilled';
  return reply(200, { ...sortOut(words, [products, warnings, seats].flatMap(p => ok(p) ? p.value : [])), checked: { products: ok(products), warnings: ok(warnings), seats: ok(seats) } });
};
