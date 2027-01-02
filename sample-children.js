// Three made-up sample children (Noah, Maya, Eli) with about 30 days of records each, and a way to look around as them.
// Nobody here is real. Phone numbers use 555-01xx, which is reserved for fiction.
//
// Your own child's records are never moved, changed or copied. While a sample child is open, the app is handed a
// separate store in place of localStorage, so nothing it reads or saves can reach the real records, or the other way
// round. That store lives only in this tab: closing the app ends it, and the app always opens on your own child.
// To remove the samples, delete this file and the line in index.html that loads it.
(function () {
  const OPEN = 'sample-open', SAVED = 'sample:', DAYS = 30, MIN = 6e4;
  const KIDS = [['noah', 'Noah', '5 months', 'Born early, reflux'], ['maya', 'Maya', '2½ years', 'Food allergies, few words'], ['eli', 'Eli', '6 years', 'Autism, asthma, two homes']];

  // ── Small helpers ─────────────────────────────
  const pad = n => String(n).padStart(2, '0');
  const ymd = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  const hm = d => pad(d.getHours()) + ':' + pad(d.getMinutes());
  const longDate = d => d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
  const clock = d => d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
  const monday = d => { const x = new Date(d.getFullYear(), d.getMonth(), d.getDate()); x.setDate(x.getDate() - (x.getDay() + 6) % 7); return x; };
  // "ago" days before today at a clock time. Negative is in the future.
  const at = (ago, time) => { const d = new Date(), [h, m] = time.split(':').map(Number); d.setDate(d.getDate() - ago); d.setHours(h, m, 0, 0); return d; };
  const jitter = (d, mins) => new Date(d.getTime() + mins * MIN);
  // The same numbers every time, so "Start over" gives the same records back.
  const random = seed => () => { seed = (seed * 1664525 + 1013904223) % 4294967296; return seed / 4294967296; };

  // Collects records in the exact shapes the app saves, dropping anything that hasn't happened yet.
  function book(seed) {
    const r = random(seed), now = Date.now(), used = new Set();
    const k = { meds: [], moods: [], memories: [], visits: [], growth: [], events: [], contacts: [], 'sick-days': [], 'sleep-log': [], 'potty-log': [], 'potty-tries': [], 'food-log': {}, 'day-log': [] };
    const id = d => { let n = d.getTime(); while (used.has(n)) n++; used.add(n); return n; };
    const past = d => d.getTime() <= now;
    return {
      k, r, wiggle: n => Math.round((r() * 2 - 1) * n), pick: list => list[Math.floor(r() * list.length)],
      med: (d, name, x = {}) => past(d) && k.meds.push({ date: ymd(d), time: hm(d), name, dose: x.dose || '', reason: x.reason || '', notes: x.notes || '', parent: x.parent || 'dad', ...(x.hrs ? { intervalHrs: x.hrs } : {}), id: id(d) }),
      mood: (d, emoji, note, parent = 'dad') => past(d) && k.moods.push({ emoji, note, date: longDate(d), time: clock(d), parent, id: id(d) }),
      memory: (d, text, age, parent = 'dad') => past(d) && k.memories.push({ text, date: longDate(d), age, photo: null, parent, id: id(d) }),
      visit: (ago, type, doctor, x = {}) => { const d = at(ago, '10:00'); k.visits.push({ date: ymd(d), type, doctor, vaccines: x.vaccines || '', notes: x.notes || '', followup: x.followup || '', parent: x.parent || 'dad', id: id(d) }); },
      grow: (ago, height, weight, note = '') => { const d = at(ago, '10:30'); k.growth.push({ date: ymd(d), height, weight, note, age_label: '', ageLabel: '', parent: 'dad', id: id(d) }); },
      event: (ago, title, time, location = '', notes = '') => { const d = at(ago, time); k.events.push({ id: id(d), title, date: ymd(d), time, end_time: '', location, notes }); },
      contact: (name, phone, notes) => k.contacts.push({ name, phone, notes, id: k.contacts.length + 1 }),
      // What Home and Talk save: fed, ate, diaper, asleep, awake, read, note.
      day: (d, kind, x = {}) => past(d) && k['day-log'].push({ id: id(d), at: d.toISOString(), kind, by: x.by || 'dad', ...(x.oz ? { oz: x.oz } : {}), ...(x.text ? { text: x.text } : {}) }),
      potty: (d, kind, parent = 'dad') => past(d) && k['potty-log'].push({ at: d.toISOString(), kind, parent }),
      tried: (d, parent = 'dad') => past(d) && k['potty-tries'].push({ at: d.toISOString(), parent }),
      food: (name, tried, ate, ago) => { k['food-log'][name.toLowerCase()] = { name, tried, ate, last: ymd(at(ago, '12:00')) }; },
      // night = the evening it started. Wake is dropped if it hasn't happened.
      sleep: (ago, bed, wake, steps) => {
        if (!past(bed)) return;
        k['sleep-log'].push({ night: ymd(at(ago, '12:00')), steps: Object.fromEntries(steps.map(s => [s, true])), bedtime: bed.toISOString(), wake: past(wake) ? wake.toISOString() : null });
      },
      sick: (start, end, entries) => k['sick-days'].push({
        id: id(start), start: start.toISOString(), end: end ? end.toISOString() : null,
        entries: entries.filter(([d]) => past(d)).map(([d, kind, value, x = {}]) => ({ at: d.toISOString(), parent: 'dad', kind, value, ...x }))
      }),
      // Sorts the way the app keeps each list and turns everything into saved text.
      done(extra) {
        const newest = l => l.sort((a, b) => b.id - a.id);
        ['meds', 'moods', 'memories', 'visits', 'growth', 'sick-days', 'day-log'].forEach(n => newest(k[n]));
        k['sick-days'].forEach(s => s.entries.sort((a, b) => a.at < b.at ? 1 : -1));
        ['potty-log', 'potty-tries'].forEach(n => k[n].sort((a, b) => a.at < b.at ? 1 : -1));
        k['sleep-log'].sort((a, b) => a.night < b.night ? -1 : 1);
        k.events.sort((a, b) => (a.date + a.time).localeCompare(b.date + b.time));
        const all = { ...k, ...extra }, out = {};
        for (const [n, v] of Object.entries(all)) out[n] = typeof v === 'string' ? v : JSON.stringify(v);
        return out;
      }
    };
  }
  // Settings every child's phone would have. The backup reminder is quiet because this data doesn't matter.
  const shared = () => ({
    'setup-done': '1', 'dad-name': 'Dad', 'coparent-label': 'Mom', currentParent: 'dad', 'ms-version': 'cdc-2022', 'bed-lamp-added': '1',
    'weekly-start': ymd(monday(at(28, '12:00'))), 'last-backup': new Date().toISOString(),
    'dad-checkins': [{ mood: 'ok', at: at(24, '21:00').toISOString() }, { mood: 'good', at: at(3, '21:00').toISOString() }]
  });
  const flu = () => { const d = new Date(), y = d.getMonth() >= 6 ? d.getFullYear() : d.getFullYear() - 1; return 'flu-' + y + '-' + pad((y + 1) % 100); };
  const answers = (yes, no, unsure, notes = {}) => Object.fromEntries([...yes.map(i => [i, 'yes']), ...no.map(i => [i, 'no']), ...unsure.map(i => [i, 'unsure'])]
    .map(([i, ans]) => [i, { done: ans === 'yes', ans, flag: !!notes[i], date: ans === 'yes' ? ymd(at(20, '12:00')) : '', note: notes[i] || '', updated_by: 'dad' }]));
  // Last school day, skipping weekends and the winter break.
  const schoolDay = (from = 1) => { for (let n = from; ; n++) { const d = at(n, '12:00'), w = d.getDay(), m = d.getMonth(), t = d.getDate(); if (w && w < 6 && !(m === 11 && t > 23) && !(m === 0 && t < 4)) return n; } };

  // ── Books, toys, play, meals, packing and Dad's page ─
  const thisWeek = () => ymd(monday(new Date())), weekAgo = n => { const d = monday(new Date()); d.setDate(d.getDate() - 7 * n); return ymd(d); };
  const todayIndex = () => (new Date().getDay() + 6) % 7, WEEK = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
  // "*" in front means the child loves it.
  const shelf = list => list.map((x, i) => { const [title, author] = x.replace(/^\*/, '').split('|'); return { id: 1000 + i, title, ...(author ? { author } : {}), added: ymd(at(28 - i * 3, '12:00')), loved: x[0] === '*' }; });
  const play = days => ({ week: thisWeek(), days: days.map(([title, how], i) => ({ day: WEEK[i], title, how, done: i < todayIndex() && i !== 2 })) });
  // Weekly ideas already done: [number in nudges.json, note], oldest first, ending last week. This week is left to tap.
  function weeks(b, list, age) {
    const done = {};
    list.forEach(([idx, title, note], i) => {
      const n = list.length - i, d = monday(new Date()); d.setDate(d.getDate() - 7 * n + 5); d.setHours(18, 0, 0, 0);
      b.k.memories.push({ text: 'This week: ' + title + ' · ' + note, date: longDate(d), age, photo: null, parent: 'dad', id: d.getTime() });
      done[weekAgo(n)] = { idx, note, parent: 'dad', at: d.toISOString(), mem: d.getTime(), extra: true };
    });
    return done;
  }
  const goal = (id, text, freq, ticks) => ({ id, text, freq, done: Object.fromEntries(ticks.map(n => [weekAgo(n), true])) });
  const notes = list => list.map(([ago, text]) => ({ id: at(ago, '22:00').getTime(), text, at: at(ago, '22:00').toISOString() }));
  const checkins = list => list.map(([ago, mood]) => ({ mood, at: at(ago, '21:00').toISOString() }));
  const habits = (last, now) => ({ [weekAgo(1)]: Object.fromEntries(last.map(k => [k, true])), [thisWeek()]: Object.fromEntries(now.map(k => [k, true])) });
  // Packing: "+" means packed.
  const packs = lists => lists.map(([kind, name, items], n) => ({ id: kind, kind, name, items: items.map((x, i) => ({ id: 'p' + n + '-' + i, text: x.replace(/^\+/, ''), done: x[0] === '+' })) }));
  // Meals. A day is [breakfast, lunch, dinner, snacks, food groups]; a meal is "name|how to serve it". Cooking is one line per dinner:
  // "minutes; ingredient, ingredient; step. step."
  const GROUP = { g: 'grain', v: 'vegetable', f: 'fruit', p: 'protein', d: 'dairy' };
  function meals(days, cook, groceries, prep, newFood, ate) {
    const slot = (x, yes) => { const [meal, plate] = x.split('|'); return { meal, plate: plate || '', ...(yes ? { ate: true } : {}) }; };
    const recipe = c => { const [min, ing, steps] = c.split('; '); return { minutes: +min, ingredients: ing.split(', '), steps: steps.split('. ').map(x => x.replace(/\.$/, '') + '.') }; };
    const plan = week => ({
      week, v: 2, prep: prep.map((text, i) => ({ text, done: week !== thisWeek() || i < 2 })), minutes: cook.map(c => parseInt(c)),
      days: days.map(([br, lu, di, sn, gr], i) => { const past = ate && (week !== thisWeek() || i < todayIndex());
        return { day: WEEK[i], breakfast: slot(br, past), lunch: slot(lu, past && i % 3 !== 1), dinner: { ...slot(di, past && i % 2 === 0), recipe: recipe(cook[i]) }, snacks: sn ? sn.split('|') : [], groups: [...(gr || '')].map(g => GROUP[g]) }; }),
      newFood, groceries: Object.entries(groceries).flatMap(([section, list]) => list.split(', ').map(x => ({ item: x.replace(/^\+/, ''), section, got: x[0] === '+' })))
    });
    const star = [1, 4].map(i => { const [meal, plate] = days[i][2].split('|'); return { meal, plate: plate || '', ate }; });
    return { 'meal-plan': plan(thisWeek()), 'meal-history': [{ ...plan(weekAgo(1)), newFood: null }], 'meal-keepers': star };
  }

  // ── Noah: 5 months, born 8 weeks early, reflux ─
  // The app has no place for feeds, naps or night wakings, so they are in the Journal, as a parent would have to do.
  // One day of feeds, naps and diapers that adds up to the same number of feeds and ounces as that day's note.
  function milkDay(b, n, feeds, oz, by) {
    for (let i = 0; i < feeds; i++) {
      const t = jitter(at(n, '02:10'), i * Math.round(1230 / (feeds - 1)) + (i % 3) * 4);
      b.day(t, 'fed', { oz: Math.floor(oz / feeds) + (i < oz % feeds ? 1 : 0), by });
      if (i % 4 !== 3) b.day(jitter(t, 25), 'diaper', { text: i % 4 === 1 ? 'dirty' : 'wet', by });
    }
    for (const [from, mins] of [['09:30', 40], ['12:45', 50], ['15:40', 35]]) { b.day(at(n, from), 'asleep', { by }); b.day(jitter(at(n, from), mins), 'awake', { by }); }
  }
  // Meals for a child who eats at the table.
  function tableDays(b, food, nap) {
    for (let n = 4; n >= 0; n--) {
      food.forEach(([time, text]) => b.day(jitter(at(n, time), n * 3), 'ate', { text }));
      if (nap) { b.day(at(n, '12:50'), 'asleep'); b.day(jitter(at(n, '12:50'), 75 + n * 5), 'awake'); }
    }
  }
  const todos = list => list.map((text, i) => ({ id: i + 1, text: text.replace(/^\+/, ''), done: text[0] === '+' ? ymd(new Date()) : '' }));
  function noah() {
    const b = book(11), steps = ['Bath', 'Pajamas', 'Last feed', 'Hold upright 20 minutes', 'Song', 'Lights out'];
    for (let n = DAYS; n >= 0; n--) {
      const who = n % 3 === 0 ? 'mom' : 'dad';
      if (n !== 17) b.med(jitter(at(n, '08:00'), b.wiggle(20)), 'Reflux medicine (prescription)', { dose: 'As on pharmacy label', reason: 'Reflux', hrs: 24, parent: who });
      if (n > 1) {
        const feeds = 7 + Math.floor(b.r() * 3), oz = feeds * 3 + Math.floor(b.r() * 5), up = 3 + Math.floor(b.r() * 2), spit = Math.floor(b.r() * 4);
        b.memory(at(n, '21:30'), `${feeds} feeds, about ${oz} oz. Spit up ${spit === 1 ? 'once' : spit + ' times'}. Woke ${up} times last night. Naps: ${b.pick(['3 short ones', '4, longest 50 minutes', '3, one in the carrier'])}.`, '', who);
        if (n <= 7) milkDay(b, n, feeds, oz, who);
      }
      const spitty = b.r() < 0.3;
      if (n > 1 && n % 2 === 0) b.mood(jitter(at(n, '17:30'), b.wiggle(60)), spitty ? '😢' : b.pick(['🙂', '😄', '😐']), spitty ? 'Cried lying flat after a feed. Settled when held upright' : b.pick(['Smiled at the ceiling fan', 'Calm after a walk', 'Fussy until held upright', 'Cooed back at me']), who);
      if (n > 0) b.sleep(n, jitter(at(n, '19:30'), b.wiggle(25)), jitter(at(n - 1, '06:00'), b.wiggle(20)), steps);
    }
    milkDay(b, 1, 8, 27, 'dad'); milkDay(b, 0, 8, 28, 'dad');
    // Yesterday, the sample day.
    b.memory(at(1, '02:10'), '2:10 AM feed, 3 oz.', '');
    b.memory(at(1, '06:00'), '6:00 AM feed, 4 oz. Spit up after.', '');
    b.memory(at(1, '10:10'), 'Nap at 9:30 AM, 40 minutes.', '');
    b.mood(at(1, '17:45'), '😢', 'Fussy, feels warm, took less milk');
    b.sick(at(1, '19:00'), null, [[at(1, '19:00'), 'temp', 100.6], [at(1, '19:02'), 'symptom', 'Fussy'], [at(1, '19:05'), 'symptom', 'Took less milk than usual']]);
    b.sick(at(21, '09:00'), at(19, '18:00'), [[at(21, '09:00'), 'symptom', 'Runny nose'], [at(21, '09:05'), 'temp', 99.3], [at(20, '20:00'), 'temp', 99.1]]);
    b.visit(29, 'well', 'Dr. Reyes, pediatrician', { vaccines: '4-month shots', notes: 'Growing steadily. Go by his adjusted age for milestones.', followup: 'Weight check in 4 weeks' });
    b.visit(12, 'other', 'Preemie follow-up clinic', { notes: 'Good head control for his adjusted age. Keep up tummy time.', followup: 'Back in 2 months' });
    b.visit(20, 'sick', 'Dr. Reyes, pediatrician', { notes: 'Stuffy nose. Saline and suction before feeds.' });
    b.grow(86, 21.5, 9.1, 'Pediatrician'); b.grow(57, 23, 11.2, 'Pediatrician'); b.grow(29, 24, 12.9, '4-month visit'); b.grow(3, 24.5, 14, 'Weight check');
    b.memory(at(25, '16:00'), 'Rolled from tummy to side for the first time.', '', 'mom');
    b.memory(at(8, '11:00'), 'Laughed out loud when the dog sneezed.', '');
    b.event(-4, 'Weight check', '09:30', 'Dr. Reyes'); b.event(-12, 'Lactation visit', '13:00'); b.event(-40, 'Preemie follow-up clinic', '10:00');
    b.contact('Dr. Reyes, pediatrician', '555-0101', 'After-hours nurse line, same number'); b.contact('Preemie follow-up clinic', '555-0102', ''); b.contact('Corner Pharmacy', '555-0103', 'Reflux prescription');
    const weekly = weeks(b, [[70, 'Tummy time together', 'Two minutes, then he was done.'], [71, 'Copy the sounds', 'He cooed back four times.'], [72, 'Mirror faces', 'Big smile at the baby in the mirror.'], [73, 'Just out of reach', 'Got the ring on the third try.']], '');
    b.k.memories.forEach(m => { m.age = '0y5m'; });
    b.day(at(0, '19:30'), 'asleep');
    return b.done({ ...shared(), 'weekly-done': weekly, todo: todos(['Order more formula', '+Wash the bottles']),
      'dad-books': shelf(['*Look, Look!|Peter Linenthal', 'Global Babies|The Global Fund for Children', '*Goodnight Moon|Margaret Wise Brown', 'Moo, Baa, La La La!|Sandra Boynton']),
      toys: shelf(['*Teething ring', 'Rattle or ring to hold', '*Baby-safe mirror', 'Floor mat for tummy time']),
      'play-interests': 'the ceiling fan, faces, singing',
      'play-plan': play([['Tummy time on your chest', 'Lie back and let him lift his head to see your face. Wait until well after a feed.'], ['Mirror faces', 'Hold him up to a mirror and make slow, silly faces.'], ['Carrier walk', 'Walk outside and name what you both see.'], ['Reach for the ring', 'Hold the ring over his chest while he lies on the floor and let him swipe at it.'], ['Song with hand moves', 'Same song, same moves, three times.'], ['Coo back and forth', 'Copy his sound, then wait for his turn.'], ['Black-and-white book', 'Hold him upright in your lap and turn the pages slowly.']]),
      'meal-prefs': { favorites: 'chili, sheet-pan chicken, tacos', likes: '', dislikes: '', allergies: '', notes: 'One hand free, 30 minutes or less', people: '2' },
      ...meals([['Oatmeal with berries', 'Turkey sandwich', 'Sheet-pan chicken and potatoes'], ['Yogurt and granola', 'Leftover chicken wrap', 'Black bean tacos'], ['Toast and eggs', 'Leftover taco bowl', 'Spaghetti with meat sauce'], ['Oatmeal with banana', 'Leftover spaghetti', 'Salmon, rice and green beans'], ['Yogurt and fruit', 'Tuna sandwich', 'Slow cooker chili'], ['Scrambled eggs', 'Leftover chili', 'Homemade pizza'], ['Pancakes', 'Leftover pizza', 'Roast chicken and carrots']],
        ['40; 4 chicken thighs, 1 lb small potatoes, 2 tbsp olive oil, salt and pepper; Heat the oven to 425°F. Toss everything on one pan. Roast until the chicken reaches 165°F.', '20; 2 cans black beans, 8 tortillas, 1 cup cheese, salsa; Warm the beans with a little salsa. Warm the tortillas. Fill and top with cheese.', '30; 1 lb ground beef, 1 jar tomato sauce, 12 oz spaghetti; Brown the beef. Add the sauce and simmer. Boil the spaghetti and mix.', '25; 2 salmon fillets, 1 cup rice, 1 bag green beans; Start the rice. Bake the salmon at 400°F until it flakes. Steam the beans.', '15; 1 lb ground beef, 2 cans beans, 1 can tomatoes, chili powder; Brown the beef. Put everything in the slow cooker. Cook on low for 6 hours.', '30; 1 ball pizza dough, 1 cup tomato sauce, 2 cups mozzarella; Heat the oven to 475°F. Roll out the dough and add the toppings. Bake until the crust is brown.', '75; 1 whole chicken, 1 lb carrots, 2 tbsp butter; Heat the oven to 425°F. Put the chicken on the carrots and rub with butter. Roast until the thickest part reaches 165°F.'],
        { Produce: '+Small potatoes, +Carrots, Green beans, Bananas, Berries', 'Meat and fish': '+Chicken thighs, +Ground beef, Salmon, Whole chicken', Dairy: '+Yogurt, Mozzarella, Butter', Pantry: 'Black beans, Spaghetti, Tomato sauce, Rice, Chili powder', Other: '+Formula, Bottle brush' },
        ['Cook a pot of rice', 'Brown the ground beef for two dinners', 'Wash and chop the carrots', 'Wash bottles and pump parts'], null, false),
      'pack-active': 'daily', 'pack-lists': packs([['daily', 'Daily bag', ['+Diapers and wipes', '+Diaper cream', '+Two changes of clothes', '+Burp cloths', 'Bottles and measured formula', 'Pacifier', 'Carrier', 'Plastic bag for wet clothes']], ['overnight', 'Overnight', ['Diapers for two days', 'Pajamas and sleep sack', 'Portable crib', 'Reflux medicine', 'Thermometer', 'Bottles and brush']], ['doctor', 'Doctor visit', ['+Insurance card', '+Your questions', 'Visit report (from Doctor)', 'List of his medicines', 'Spare outfit', 'Bottle for after shots']]]),
      'dad-checkins': checkins([[66, 'rough'], [45, 'shaky'], [24, 'ok'], [3, 'good']]), 'dad-moments-seen': ['did-1', 'run-4', 'mem-10', 'goal-1'],
      'dad-goals': [goal(1, 'Take the 2 AM feed 3 nights a week', 'week', [1, 2, 4]), goal(2, 'Ten-minute walk by myself, twice a week', 'week', [1, 3])],
      'dad-habits': habits(['play', 'bedtime', 'self'], ['play', 'self']),
      'dad-notes': notes([[18, 'Told my brother how tired I am. Felt better after.'], [5, 'He settles faster on my left shoulder.']]),
      'ms-data-all': { '4m': answers([0, 1, 2, 3, 4, 5, 6, 8, 9, 11], [10], [7, 12], { 10: 'Born 8 weeks early. Ask at the preemie clinic.' }) }, 'child-name': 'Noah', 'child-birth': '2026-07-28', 'child-pronoun': 'he', insurance: 'Made-up Health Plan, member 000-TEST-1', conditions: 'reflux, born 8 weeks early',
      'bed-steps': steps, 'visit-questions': 'Born 8 weeks early (due Sep 22). Which age do we use for milestones and for starting solids?\nIs the spit-up still normal?' });
  }

  // ── Maya: 2½, peanut and egg allergy, few words ─
  function maya() {
    const b = book(22), steps = ['Bath', 'Eczema cream', 'Pajamas', 'Brush teeth', 'Turn on lamp', 'Picture-card choice', 'Book', 'Lights out'];
    const why = ['Wanted the blue cup and could not say it', 'Leaving daycare', 'Socks felt wrong', 'Could not tell me what hurt', 'Wanted outside, it was raining', 'Brother of a friend took the bunny'];
    for (let n = DAYS; n >= 0; n--) {
      const who = n % 3 === 1 ? 'mom' : 'dad';
      if ([27, 22, 16, 11, 6].includes(n)) b.med(jitter(at(n, '18:30'), b.wiggle(25)), 'Zyrtec', { reason: n % 2 ? 'Itchy eczema' : 'Hives', parent: who });
      if (n > 1) {
        if (b.r() < 0.55) { const t = jitter(at(n, '15:45'), b.wiggle(90)); b.mood(t, '😠', `Meltdown, ${5 + Math.floor(b.r() * 14)} minutes. ${b.pick(why)}`, who); }
        else b.mood(jitter(at(n, '17:00'), b.wiggle(60)), b.pick(['😄', '🙂', '🙂', '😐']), b.pick(['Used the picture card for "more"', 'Played next to two kids at daycare', 'Good day, few words', '']), who);
        if (n <= 24) { // potty training began 24 days ago: about 1 try in 4 works.
          b.tried(at(n, '07:15'), who); if (n % 2) b.tried(at(n, '12:30'), who);
          if (b.r() < 0.75) b.potty(jitter(at(n, '09:30'), b.wiggle(60)), b.r() < 0.8 ? 'pee' : 'poop', who);
          for (let i = Math.floor(b.r() * 3); i >= 0; i--) b.potty(jitter(at(n, pad(11 + i * 3) + ':00'), b.wiggle(50)), 'accident', who);
        }
      }
      if (n > 0) b.sleep(n, jitter(at(n, '20:00'), b.wiggle(20)), jitter(at(n - 1, '06:30'), b.wiggle(20)), steps);
    }
    // Yesterday, the sample day. The 7:15 AM try that didn't work has no button, so it is in the Journal.
    b.memory(at(1, '07:15'), '7:15 AM potty try, no luck.', '');
    b.memory(at(1, '12:20'), 'Ate half her pasta at lunch. Would not touch the chicken.', '');
    b.mood(at(1, '15:40'), '😠', 'Meltdown, 12 minutes. Wanted the blue cup and could not say it');
    b.potty(at(1, '10:10'), 'pee'); b.potty(at(1, '14:15'), 'accident'); b.potty(at(1, '16:50'), 'accident');
    b.sick(at(1, '17:30'), null, [[at(1, '17:30'), 'symptom', 'Hives after a cookie at a party'], [at(1, '17:50'), 'dose', 'Zyrtec', { amount: '', intervalHrs: 24 }]]);
    b.visit(26, 'other', 'Dr. Okafor, allergist', { notes: 'Peanut and egg allergy. Epinephrine injector renewed, one at home and one at daycare.', followup: 'Skin test again in 6 months' });
    b.visit(18, 'other', 'Ms. Lin, speech therapist', { notes: 'About 20 words. Practise picture cards and offering two choices.', followup: 'Hearing test before the next session' });
    b.visit(4, 'other', 'Ms. Lin, speech therapist', { notes: 'Put two picture cards together once.', followup: 'Practise "help" and "all done"' });
    b.grow(190, 34.5, 25.5, '2-year visit'); b.grow(95, 35.2, 26.8, ''); b.grow(26, 36, 28, 'Allergist');
    b.memory(at(23, '19:00'), 'First pee in the potty. She clapped for herself.', '', 'mom');
    b.memory(at(13, '18:15'), 'New word: "bubble". That makes about 20.', '');
    b.memory(at(4, '11:30'), 'Put "more" and "milk" cards together.', '');
    b.event(-3, 'Speech therapy', '10:00', 'Ms. Lin'); b.event(-9, 'Hearing test', '14:30'); b.event(-10, 'Speech therapy', '10:00', 'Ms. Lin');
    b.event(-13, 'Daycare party, send safe cupcakes', '15:00', 'Daycare');
    b.contact('Dr. Okafor, allergist', '555-0111', 'Peanut and egg allergy. Has the action plan'); b.contact('Dr. Reyes, pediatrician', '555-0101', ''); b.contact('Little Oaks Daycare', '555-0112', 'Second injector is in the office'); b.contact('Ms. Lin, speech therapist', '555-0113', '');
    [['Pasta', 12, 11, 1], ['Bananas', 10, 9, 2], ['Yogurt', 11, 10, 1], ['Crackers', 6, 6, 3], ['Peas', 5, 1, 6], ['Chicken', 7, 0, 1], ['Beef', 4, 0, 9], ['Strawberries', 4, 3, 5], ['Rice', 5, 2, 4], ['Broccoli', 3, 0, 12]].forEach(f => b.food(...f));
    const ageMonths = d => { const y = d.getFullYear() - 2024, m = d.getMonth() - 5; const t = y * 12 + m; return Math.floor(t / 12) + 'y' + (t % 12 ? t % 12 + 'm' : ''); };
    b.k.memories.forEach(m => { m.age = ageMonths(new Date(m.date)); });
    const weekly = weeks(b, [[0, 'Two-word talk', 'She said "more" and pointed at the milk.'], [1, 'Big feelings', 'Sat on the floor with her until it passed.'], [2, 'Sock-ball toss', 'Six in a row. She clapped.'], [3, 'The same book again', 'Good Night, Gorilla, four nights straight.']], '2y6m');
    tableDays(b, [['07:30', 'oatmeal'], ['10:00', 'snack'], ['12:10', 'chicken and rice'], ['17:30', 'dinner']], true);
    b.day(at(0, '20:00'), 'asleep');
    return b.done({ ...shared(), 'weekly-done': weekly, todo: todos(['Refill safe snacks', 'Pack the picture cards']),
      'dad-books': shelf(['*Good Night, Gorilla|Peggy Rathmann', '*First 100 Words|Roger Priddy', 'The Very Hungry Caterpillar|Eric Carle', 'Where Is the Green Sheep?|Mem Fox', 'Llama Llama Red Pajama|Anna Dewdney', '*Dear Zoo|Rod Campbell']),
      toys: shelf(['*Picture cards', '*Stuffed bunny', 'Big snap-together blocks', 'Wooden puzzle with big pieces', '*Bubbles', 'Ball to kick']),
      'play-interests': 'bubbles, her stuffed bunny, water',
      'play-plan': play([['Bubbles and wait', 'Blow a few, then hold the wand closed until she looks, points or says "more".'], ['Bunny\'s bath', 'Wash the bunny with a cloth. Name each part: ears, nose, feet.'], ['Picture card hunt', 'Hide three cards around the room and say each word when she finds one.'], ['Pour and scoop', 'Cups and water in the sink. Stay within reach the whole time.'], ['Two choices dance', 'Hold up two song cards and let her point to the next one.'], ['Kick to the wall', 'Take turns. Say "ready, set" and wait for her to say or show "go".'], ['Block tower', 'Say "up" with each block and "down" when it falls.']]),
      ...meals([['Yogurt with banana slices|Plain yogurt, banana in small pieces', 'Pasta with peas|Her pasta, peas on the side', 'Spaghetti with hidden-veggie sauce|Short pieces, sauce in a small bowl', 'Crackers and soft cheese|Banana and yogurt', 'gvfd'],
        ['Oatmeal with strawberries|Strawberries cut small', 'Bean and cheese quesadilla|Cut into strips', 'Rice bowls with black beans|Rice first, beans next to it', 'Yogurt and crackers|Soft pear pieces and cheese', 'gfpd'],
        ['Toast and banana|Toast in strips', 'Leftover rice and beans|Warm, mashed a little', 'Bean tacos|Everything in piles so she can pick', 'Shredded cheese and crackers|Yogurt and berries', 'gvfpd'],
        ['Yogurt with oats|Stirred in', 'Tomato pasta|Short pasta, sauce on the side', 'Lentils and rice|One spoon of lentils next to the rice', 'Banana and milk|Peas and crackers', 'gvfpd'],
        ['Oatmeal with pear|Pear cooked soft', 'Cheese sandwich|Cut into small squares', 'Baked fish and potatoes|Flake it and check for bones', 'Yogurt and banana|Crackers and bean dip', 'gfpd'],
        ['Yogurt and cereal|Cereal on the side', 'Pasta with olive oil|Peas on the side', 'Homemade cheese pizza|Small squares, cooled', 'Strawberries cut small and yogurt|Crackers and cheese', 'gvfd'],
        ['Toast with soft cheese|Thin layer', 'Leftover pizza|Small squares', 'Vegetable and bean chili with rice|Rice first, chili beside it', 'Banana and crackers|Yogurt', 'gvfpd']],
        ['30; 12 oz dry spaghetti, 1 jar tomato sauce, 1 cup frozen mixed vegetables; Simmer the vegetables in the sauce until soft. Blend until smooth. Boil the spaghetti and serve the sauce on the side.', '25; 1 cup rice, 1 can black beans, 1 avocado; Cook the rice. Warm the beans. Serve in separate piles.', '20; 1 can pinto beans, 6 corn tortillas, 1 cup shredded cheese, 1 tomato; Warm and mash the beans. Warm the tortillas. Set everything out in bowls.', '35; 1 cup red lentils, 1 cup rice, 1 carrot; Cook the rice. Simmer the lentils and grated carrot for 20 minutes. Serve side by side.', '30; 3 white fish fillets, 1 lb potatoes, 2 tbsp olive oil; Roast the potatoes at 400°F for 15 minutes. Add the fish and bake until it flakes. Check for bones.', '30; 1 ball pizza dough, 1 cup tomato sauce, 2 cups mozzarella; Read the dough label for her allergies. Roll it out and add the toppings. Bake at 475°F until brown.', '40; 2 cans beans, 1 can tomatoes, 1 pepper, 1 cup rice; Cook the rice. Simmer the rest for 25 minutes until soft. Serve mild.'],
        { Produce: '+Bananas, +Strawberries, Pears, Potatoes, Carrots, Avocado', 'Meat and fish': 'White fish fillets', Dairy: '+Plain yogurt, +Cheddar, Mozzarella, Milk', Bakery: 'Corn tortillas, Bread (read the label)', Pantry: '+Dry spaghetti, Short pasta, Black beans, Red lentils, Rice, Oats, Crackers (read the label)', Frozen: 'Peas, Mixed vegetables' },
        ['Cook a double pot of rice', 'Blend the veggie sauce', 'Cut and freeze the bananas', 'Put safe snacks in the daycare bag'], { food: 'Lentils', day: 'Thu', meal: 'dinner', with: 'rice', how: 'One spoonful, soft and plain.' }, true),
      'pack-active': 'daily', 'pack-lists': packs([['daily', 'Daily bag', ['+Epinephrine injector', '+Allergy action plan', '+Safe snacks', '+Picture cards', 'Stuffed bunny', 'Underwear (4 or more)', 'Extra pants and socks', 'Travel potty seat', 'Wipes', 'Eczema cream']], ['overnight', 'Overnight', ['Epinephrine injector', 'Pajamas', 'Pull-ups for sleep', 'Eczema cream', 'Stuffed bunny', 'Lamp for bedtime', 'Bedtime book']], ['doctor', 'Doctor visit', ['+Insurance card', 'Visit report (from Doctor)', 'Photos of the hives', 'List of her words', 'Picture cards']], ['home', 'Party bag', ['Epinephrine injector', 'Her own safe cupcake', 'Allergy action plan', 'Change of clothes']]]),
      'dad-checkins': checkins([[66, 'ok'], [45, 'shaky'], [24, 'ok'], [3, 'good']]), 'dad-moments-seen': ['did-1', 'run-4', 'goal-1'],
      'dad-goals': [goal(1, 'Read to Maya 3 nights a week', 'week', [1, 2, 3]), goal(2, 'Phone away at dinner', 'week', [1, 4])],
      'dad-habits': habits(['play', 'read', 'bedtime', 'phone'], ['read', 'praise']),
      'dad-notes': notes([[16, 'I get loud when I can\'t tell what she wants. Try the cards first.'], [4, 'Two cards together today. I almost cried.']]),
      'child-name': 'Maya', 'child-birth': '2024-06-20', 'child-pronoun': 'she', insurance: 'Made-up Health Plan, member 000-TEST-2', conditions: 'eczema, speech delay',
      'bed-steps': steps, 'potty-stage': 'starting', 'potty-step': '3', 'potty-ready': { 0: false, 1: true, 2: true, 3: true, 4: true },
      vaccines: { hepa2: '2026-01-15', [flu()]: ymd(at(75, '12:00')) },
      'meal-prefs': { favorites: 'spaghetti, tacos, rice bowls', likes: 'pasta, bananas, yogurt', dislikes: 'chicken, beef, broccoli', allergies: 'peanut, egg', notes: '30-minute dinners', people: '3' },
      // Not yet: two words together, naming pictures, 50 words, two words with an action word, "I/me/we".
      'ms-data-all': { 2: answers([0, 1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 20, 21, 24, 25, 26, 27], [3, 16, 17, 18, 19], [14, 22, 23], { 16: 'About 20 words. Seeing a speech therapist.' }) },
      'visit-questions': 'Do the daycare staff know how to use the injector?\nIs 20 words at 2½ why she melts down so much?' });
  }

  // ── Eli: 6, autism, asthma, two homes ──────────
  function eli() {
    const b = book(33), steps = ['5-minute warning', 'Shower', 'Pajamas', 'Brush teeth', 'Turn on lamp', 'Same book', 'Weighted blanket', 'Lights out'];
    const home = d => d.getDay() >= 3 ? 'dad' : 'mom'; // Dad Wed to Sat, Mom Sun to Tue
    const fire = schoolDay();
    for (let n = DAYS; n >= 0; n--) {
      const who = home(at(n, '12:00'));
      if (n !== 13) b.med(jitter(at(n, '07:00'), b.wiggle(12)), 'Daily inhaler (controller)', { dose: 'As prescribed', reason: 'Asthma', hrs: 24, parent: who });
      if ([26, 20, 14, 9, 5].includes(n)) b.med(jitter(at(n, '16:00'), b.wiggle(50)), 'Albuterol rescue inhaler', { dose: 'As on his asthma plan', reason: b.pick(['Wheezing after running', 'Cough at night', 'Cold air']), hrs: 4, parent: who });
      if (n > 1 && n !== fire) {
        const hard = b.r() < 0.35;
        b.mood(jitter(at(n, '17:15'), b.wiggle(80)), hard ? b.pick(['😠', '😢']) : b.pick(['🙂', '🙂', '😄', '😐']), hard ? b.pick(['Plans changed at the last minute', 'Hand dryer in the restroom was too loud', 'Foods touched on the plate', 'Took 40 minutes to settle after the store']) : b.pick(['Headphones helped at the store', '5-minute warning worked', 'Talked about trains all through dinner', 'Lined up the whole train set']), who);
      }
      if (n > 0) b.sleep(n, jitter(at(n, '21:00'), b.wiggle(25)), jitter(at(n - 1, '06:30'), b.wiggle(15)), steps);
    }
    b.mood(at(fire, '10:20'), '😢', 'School called: fire drill meltdown. Calm after headphones and a quiet room', home(at(fire, '12:00')));
    b.med(at(1, '16:00'), 'Albuterol rescue inhaler', { dose: 'As on his asthma plan', reason: 'Wheezing after running', hrs: 4, parent: home(at(1, '12:00')) });
    b.mood(at(1, '17:30'), '🙂', 'Breathing easy again. 5-minute warning before packing his bag', home(at(1, '12:00')));
    b.potty(at(19, '02:30'), 'accident', home(at(19, '12:00'))); b.potty(at(7, '03:10'), 'accident', home(at(7, '12:00')));
    b.sick(at(15, '08:00'), at(13, '19:00'), [[at(15, '08:00'), 'symptom', 'Cough'], [at(15, '08:05'), 'temp', 100.1], [at(14, '20:00'), 'temp', 99.5], [at(14, '20:05'), 'symptom', 'Very tired']]);
    b.visit(24, 'other', 'Dr. Haddad, lung doctor', { notes: 'Keep the daily inhaler going. New written asthma plan, one copy for each home.', followup: 'Breathing test in 3 months', parent: 'mom' });
    b.visit(10, 'other', 'Ms. Brooks, occupational therapist', { notes: 'Headphones and a 5-minute warning are working. Try a picture schedule at both homes.', followup: 'Same picture schedule at both homes' });
    b.visit(88, 'well', 'Dr. Reyes, pediatrician', { notes: '6-year checkup. Amoxicillin gave him a rash: on his chart.' });
    b.grow(270, 44, 42.5, ''); b.grow(88, 45.5, 45, '6-year checkup'); b.grow(24, 46, 46, 'Lung doctor');
    b.memory(at(22, '18:30'), 'Tried a new pasta shape. It did not touch anything else.', ''); b.memory(at(11, '15:00'), 'Told me every stop on the blue line, in order.', '', 'mom'); b.memory(at(2, '19:00'), 'Handled a change of plans with the picture schedule.', '');
    // Handoffs: the app has no repeating events, so each one is typed in.
    for (let n = 0; n > -15; n--) { const w = at(n, '12:00').getDay(); if (w === 6) b.event(n, 'Handoff to Mom', '18:00', '', 'Pack both inhalers and the headphones'); if (w === 3) b.event(n, 'Handoff to Dad', '08:00', '', 'Check the inhaler log'); }
    b.event(-6, 'Occupational therapy', '15:30', 'Ms. Brooks'); b.event(-11, 'School meeting about fire drills', '09:00', 'School');
    b.contact('Dr. Haddad, lung doctor', '555-0121', 'Asthma plan. Amoxicillin gives him a rash'); b.contact('Dr. Reyes, pediatrician', '555-0101', ''); b.contact('Ms. Brooks, occupational therapist', '555-0122', ''); b.contact('School office', '555-0123', 'Keeps a spare rescue inhaler'); b.contact('Mom', '555-0124', 'Sunday to Tuesday');
    [['Plain pasta', 14, 14, 1], ['Waffles', 12, 12, 2], ['Apple slices', 9, 8, 3], ['Chicken nuggets', 11, 11, 1], ['White rice', 8, 7, 4], ['Cheddar crackers', 10, 10, 1], ['Vanilla yogurt', 9, 9, 2], ['Cucumber', 5, 4, 6], ['Soup', 2, 0, 16]].forEach(f => b.food(...f));
    const birth = new Date(2020, 9, 3), ageAt = d => { const t = (d.getFullYear() - 2020) * 12 + d.getMonth() - 9 - (d.getDate() < 3 ? 1 : 0); return Math.floor(t / 12) + 'y' + (t % 12 ? t % 12 + 'm' : ''); };
    b.k.memories.forEach(m => { m.age = ageAt(new Date(m.date)); });
    const weekly = weeks(b, [[51, 'Count to 10 and back', 'Used the train stops.'], [52, 'Tell me about your day', 'He told me about the fire drill.'], [57, 'Board game night', 'He lost once and stayed at the table.'], [58, 'Build something real', 'A wooden shed for his trains.']], '6y2m');
    tableDays(b, [['07:10', 'breakfast'], ['15:45', 'snack'], ['18:00', 'dinner']], false);
    b.day(at(1, '20:20'), 'read');
    b.day(at(0, '21:00'), 'asleep');
    return b.done({ ...shared(), 'weekly-done': weekly, todo: todos(['Sign the school form', 'Pack the swim bag']),
      'dad-books': shelf(['*Steam Train, Dream Train|Sherri Duskey Rinker', '*Locomotive|Brian Floca', 'A Friend for Henry|Jenn Bailey', 'The Color Monster|Anna Llenas', 'Frog and Toad Are Friends|Arnold Lobel', 'Freight Train|Donald Crews']),
      toys: shelf(['*Train set', '*Sand timer', 'Putty or a squeeze toy', '50-piece puzzle', 'Drawing kit', 'Card game for two']),
      'play-interests': 'trains, maps, lining things up',
      'play-plan': play([['New track layout', 'He draws the track on paper first, then you build it together.'], ['Map our street', 'Walk one block and draw every house in order.'], ['Quiet card game', 'Two rounds. Show the sand timer before you stop.'], ['Train stop math', 'Name the stops and count how many are left.'], ['Putty and a podcast', 'Ten minutes side by side, no questions.'], ['Slow bike ride', 'Helmet on, rescue inhaler in your bag. Stop if he coughs or wheezes.'], ['Plan the week', 'Put picture cards on the schedule for both homes.']]),
      ...meals([['Waffles|Nothing on top, fruit in its own bowl', 'Plain pasta and apple slices|Divided plate, apple cut thin', 'Chicken nuggets, rice and cucumber|Three sections, nothing touching', 'Cheddar crackers and milk|Apple slices cut thin and yogurt', 'gvfpd'],
        ['Vanilla yogurt and toast|Separate bowls', 'Cheese quesadilla|Plain, cut in four', 'Plain pasta with parmesan|Cheese in a side bowl', 'Waffle strips and milk|Crackers and cucumber', 'gvd'],
        ['Cereal with milk on the side|Dry cereal, milk in a cup', 'Nuggets and crackers|Divided box', 'Breakfast for dinner|Waffles, eggs and fruit in three spots', 'Yogurt and apple slices cut thin|Cheddar crackers', 'gfpd'],
        ['Waffles|Same as Monday', 'Plain pasta|In his thermos', 'Baked chicken and white rice|Chicken in strips, rice in its own bowl', 'Yogurt and crackers|Cucumber rounds', 'gvpd'],
        ['Toast and yogurt|Separate plates', 'Cheese and crackers|Divided box', 'Pizza night, plain cheese|Cooled, cut in squares', 'Apple slices cut thin and milk|Waffle strips', 'gfd'],
        ['Waffles and banana|Banana on its own plate', 'Chicken nuggets|Plain', 'Build-your-own pasta|He picks what goes in each bowl', 'Crackers and cheese|Yogurt', 'gfpd'],
        ['Cereal with milk on the side|Dry cereal, milk in a cup', 'Quesadilla and cucumber|Nothing touching', 'Roast chicken, potatoes and peas|Divided plate', 'Yogurt and banana|Cheddar crackers', 'gvfpd']],
        ['20; 1 bag chicken nuggets, 1 cup white rice, 1 cucumber; Start the rice. Bake the nuggets as the bag says. Slice the cucumber and serve in sections.', '15; 8 oz pasta, 1 tbsp butter, parmesan; Boil the pasta. Stir in the butter. Put the cheese in a side bowl.', '20; 4 frozen waffles, 3 eggs, 1 banana; Toast the waffles. Scramble the eggs. Serve in three spots.', '30; 2 chicken breasts, 1 cup white rice, 1 tbsp olive oil; Start the rice. Bake the chicken at 425°F until it reaches 165°F. Cut it into strips.', '25; 1 ball pizza dough, 1 cup tomato sauce, 2 cups mozzarella; Roll out the dough. Use a thin layer of sauce. Bake at 475°F until brown.', '20; 8 oz pasta, 1 cup peas, parmesan, butter; Boil the pasta. Warm the peas. Put each thing in its own bowl.', '75; 1 small chicken, 1 lb potatoes, 1 cup peas; Roast the chicken and potatoes at 425°F until the thickest part reaches 165°F. Warm the peas. Serve on a divided plate.'],
        { Produce: '+Apples, +Cucumber, Bananas, Potatoes', 'Meat and fish': 'Chicken breasts, Small whole chicken', Dairy: '+Vanilla yogurt, +Milk, Mozzarella, Parmesan, Eggs', Pantry: '+Plain pasta, White rice, Cheddar crackers, Cereal', Frozen: '+Chicken nuggets (same brand), +Waffles, Peas' },
        ['Cook the rice for two dinners', 'Cut the cucumber', 'Fill the divided snack boxes', 'Put the dinner pictures on the schedule'], { food: 'Peas', day: 'Sun', meal: 'dinner', with: 'potatoes', how: 'Three peas in their own section. No need to eat them.' }, true),
      'pack-active': 'overnight', 'pack-lists': packs([['overnight', 'Handoff bag', ['+Daily inhaler', '+Rescue inhaler and spacer', '+Headphones', 'Asthma plan copy', 'Picture schedule', 'Bedtime book', 'School folder', 'Two sets of clothes']], ['daily', 'School bag', ['+Lunch in the divided box', '+Water bottle', 'Headphones', 'Library book', 'Spare underwear']], ['doctor', 'Doctor visit', ['+Insurance card', 'Asthma plan', 'Both inhalers', 'Visit report (from Doctor)', 'Headphones and putty']], ['car', 'Car', ['Headphones', 'Sand timer', 'Crackers and water', 'Train book']]]),
      'dad-checkins': checkins([[66, 'shaky'], [45, 'ok'], [24, 'ok'], [3, 'good']]), 'dad-moments-seen': ['did-1', 'run-4', 'goal-1'],
      'dad-goals': [goal(1, 'Same picture schedule at both homes', 'week', [1, 2]), goal(2, 'One Saturday outing, just us two', 'week', [1, 3, 4])],
      'dad-habits': habits(['play', 'bedtime', 'calm', 'self'], ['calm', 'bedtime']),
      'dad-notes': notes([[21, 'The handoff went better when I texted the schedule the night before.'], [2, 'He handled a change of plans. I told him I was proud.']]),
      'child-name': 'Eli', 'child-birth': ymd(birth), 'child-pronoun': 'he', insurance: 'Made-up Health Plan, member 000-TEST-3', conditions: 'asthma, autism',
      'bed-steps': steps, 'potty-stage': 'day',
      vaccines: { hepa2: '2022-10-10', dtap5: '2025-10-06', ipv4: '2025-10-06', mmr2: '2025-10-06', var2: '2025-10-06', [flu()]: ymd(at(80, '12:00')) },
      'meal-prefs': { favorites: 'pasta, nuggets, breakfast for dinner', likes: 'plain pasta, waffles, chicken nuggets, apple slices', dislikes: 'soup, sauces, foods touching', allergies: 'amoxicillin', notes: 'Nothing touching on the plate', people: '2' },
      'ms-data-all': { 5: answers([2, 3, 4, 6, 7, 8, 9, 11, 12, 13, 14], [0, 5], [1, 10], { 5: 'Talks at length about trains. Back and forth is hard.' }) },
      'visit-questions': 'Is he using the rescue inhaler too often?\nCan both homes share one log?' });
  }
  const MAKE = { noah, maya, eli };

  // ── Keeping the samples apart ─────────────────
  // Taken before anything is swapped: the real stores.
  const realLocal = window.localStorage, realSession = window.sessionStorage;

  // Something that works like localStorage but keeps its records in a plain object.
  // save() runs after every change; if it fails (no room), the change is undone and the app shows its usual message.
  function makeStore(records, save) {
    const data = Object.assign(Object.create(null), records);
    const has = k => Object.prototype.hasOwnProperty.call(data, k);
    const change = (k, v) => {
      const had = has(k), old = data[k];
      if (v === undefined) delete data[k]; else data[k] = String(v);
      try { save(data); } catch (e) { if (had) data[k] = old; else delete data[k]; throw e; }
    };
    const api = {
      getItem: k => has(k) ? data[k] : null,
      setItem: (k, v) => change(k, v),
      removeItem: k => { if (has(k)) change(k); },
      clear: () => { Object.keys(data).forEach(k => delete data[k]); save(data); },
      key: i => Object.keys(data)[i] ?? null
    };
    return new Proxy(data, {
      get: (t, k) => k === 'length' ? Object.keys(data).length : Object.prototype.hasOwnProperty.call(api, k) ? api[k] : data[k],
      set: (t, k, v) => { change(k, v); return true; },
      deleteProperty: (t, k) => { api.removeItem(k); return true; }
    });
  }
  function startSample(id) {
    let records = null;
    try { records = JSON.parse(realSession.getItem(SAVED + id)); } catch (e) { /* start again */ }
    if (!records) {
      records = MAKE[id]();
      const look = realLocal.getItem('look'); // light or dark, as set on this phone
      if (look) records.look = look;
    }
    const local = makeStore(records, d => realSession.setItem(SAVED + id, JSON.stringify(d))), session = makeStore({}, () => {});
    Object.defineProperty(window, 'localStorage', { value: local, configurable: true });
    Object.defineProperty(window, 'sessionStorage', { value: session, configurable: true });
    return window.localStorage === local && window.sessionStorage === session;
  }
  function go(id) { // '' is your own child
    if (id) realSession.setItem(OPEN, id); else realSession.removeItem(OPEN);
    location.reload();
  }

  let active = realSession.getItem(OPEN) || '';
  if (!Object.prototype.hasOwnProperty.call(MAKE, active)) active = '';
  if (active) {
    let ok = false;
    try { ok = startSample(active); } catch (e) { console.warn('Sample child could not open', e); }
    if (!ok) { // never run the app half swapped: go back to the real child and start clean
      realSession.removeItem(OPEN);
      delete window.localStorage; delete window.sessionStorage;
      active = '';
    }
  }

  // ── What you see ──────────────────────────────
  const el = (tag, props, html) => { const x = Object.assign(document.createElement(tag), props); if (html) x.innerHTML = html; return x; };
  const ownName = () => realLocal.getItem('child-name') || '';
  const CSS = `
    #sample-bar { flex:none; display:flex; align-items:stretch; gap:6px; padding:calc(env(safe-area-inset-top) + 4px) 10px 4px; background:#1e3a8a; color:#fff; font:600 12px/1.2 var(--font); }
    #sample-bar > span { align-self:center; flex:none; }
    #sample-bar button { min-height:44px; min-width:44px; border:1.5px solid #93c5fd; border-radius:10px; background:transparent; color:#fff; font:700 14px/1.15 var(--font); cursor:pointer; flex:1 1 0; padding:2px 4px; }
    #sample-bar button[aria-pressed="true"] { background:#fff; color:#1e3a8a; }
    #sample-bar #sample-exit { flex:1.5 1 0; background:#facc15; border-color:#facc15; color:#1a1a1a; overflow-wrap:anywhere; }
    #sample-bar + .header { padding-top:8px; }
    .head-main { position:relative; }
    #kid-switch { position:absolute; inset:-5px -4px; min-height:44px; border:0; background:none; cursor:pointer; }
    #sub-line[hidden] ~ #kid-switch { display:none; }
    #sub-line .sub-link { position:relative; z-index:1; }
    #kid-menu .kid-line { display:block; width:100%; min-height:56px; margin-bottom:8px; padding:8px 14px; text-align:left; border:1.5px solid var(--border2); border-radius:12px; background:var(--bg3); color:var(--text); font:600 17px/1.25 var(--font); cursor:pointer; }
    #kid-menu .kid-line small { display:block; font-weight:400; font-size:14px; color:var(--text2); }
    #kid-menu .kid-note { font:400 14px/1.4 var(--font); color:var(--text2); margin:10px 0 8px; }
    [data-sample] #set-row-data, [data-sample] #set-body-data, [data-sample] #set-row-wipe, [data-sample] #set-body-wipe { display:none !important; }`;

  function showMenu() {
    document.getElementById('kid-menu')?.remove();
    const typed = ['journal-input', 'med-name', 'med-notes', 'visit-notes', 'chat-input', 'dad-note-input', 'weekly-note'].some(i => document.getElementById(i)?.value.trim());
    const wrap = el('div', { id: 'kid-menu', className: 'sheet-wrap' }, `<div class="sheet" role="dialog" aria-modal="true" aria-labelledby="kid-menu-title">
      <div class="sheet-head"><h2 class="sheet-title" id="kid-menu-title">Switch child</h2><button type="button" class="sheet-close" aria-label="Close">×</button></div>
      <div class="sheet-body">${typed ? '<p class="kid-note"><strong>Something you typed isn\'t saved yet.</strong> Save it before you switch.</p>' : ''}
        <button type="button" class="kid-line" data-kid="" aria-current="true"><span></span><small>Your child, open now</small></button>
        <p class="kid-note"><strong>Sample children.</strong> Made up, for looking around. They never mix with your child's records, and they start fresh when you close the app.</p>
        ${KIDS.map(([id, name, age, about]) => `<button type="button" class="kid-line" data-kid="${id}">${name}, ${age}<small>${about}</small></button>`).join('')}
      </div></div>`);
    wrap.querySelector('[data-kid=""] span').textContent = ownName() || 'Your child'; // typed by a parent, so never as HTML
    const close = () => { wrap.remove(); document.getElementById('kid-switch')?.focus(); };
    wrap.addEventListener('click', e => {
      const b = e.target.closest('button');
      if (e.target === wrap || (b && (b.className === 'sheet-close' || b.dataset.kid === ''))) return close();
      if (b && b.dataset.kid) go(b.dataset.kid);
    });
    wrap.addEventListener('keydown', e => { if (e.key === 'Escape') close(); });
    document.querySelector('.app').append(wrap);
    wrap.style.top = Math.round(document.querySelector('.header').getBoundingClientRect().bottom) + 'px';
    wrap.querySelector('.sheet-close').focus();
  }
  function build() {
    document.head.append(el('style', { textContent: CSS }));
    const app = document.querySelector('.app');
    if (!active) {
      const b = el('button', { type: 'button', id: 'kid-switch', onclick: showMenu });
      b.setAttribute('aria-label', 'Switch child');
      document.getElementById('sub-line').append(el('i', { className: 'ti ti-chevron-down', ariaHidden: 'true' }));
      document.querySelector('.head-main').append(b);
      document.getElementById('setup-skip-btn').before(el('button', { type: 'button', className: 'row', id: 'setup-sample-btn', onclick: () => go('noah') }, '<span class="row-a">Look around first<small>Try it with a sample child.</small></span>'));
      return;
    }
    document.documentElement.dataset.sample = active;
    const bar = el('div', { id: 'sample-bar' }, '<span>Sample,<br>not real</span>' + KIDS.map(([id, name]) => `<button type="button" data-kid="${id}" aria-pressed="${id === active}">${name}</button>`).join('') + '<button type="button" id="sample-exit" data-kid=""></button>');
    bar.setAttribute('role', 'group'); bar.setAttribute('aria-label', 'Sample children');
    bar.querySelector('#sample-exit').textContent = ownName() ? 'Back to ' + ownName() : 'Exit samples';
    bar.addEventListener('click', e => { const b = e.target.closest('button'); if (b && b.dataset.kid !== active) go(b.dataset.kid); });
    app.prepend(bar);
    // A sample's file must never be loaded over the real child, or the real child's into a sample. The buttons are hidden too.
    for (const f of ['downloadBackup', 'pickBackup', 'loadBackup', 'wipeEverything']) window[f] = () => {};
    // Anything shared from here says it isn't real.
    const handoff = window.buildHandoffText;
    window.buildHandoffText = (...a) => 'SAMPLE CHILD, NOT REAL\n' + handoff(...a);
    // Ask starts with one question already answered, from the app's own saved answers.
    const asked = { noah: 'How do I do tummy time?', maya: 'Any tips for potty training?', eli: 'What is specific praise?' }[active], saved = window.localAnswer && window.localAnswer(asked);
    if (saved) { window.addMsg(asked, 'user'); window.addMsg(saved, 'bot'); }
    window.dispatchEvent(new Event('resize'));
  }
  document.addEventListener('DOMContentLoaded', build);
})();
