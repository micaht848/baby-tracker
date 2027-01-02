// What the Help tab knows: the topics for each age, one short step at a time, and where each step comes from.
// Words are written with "he" and {name}; the app fits them to the child when it draws them (see personal()).
// Every health step is taken from the page named in its source. Change the words only after reading that page again.
const AAP_SITE = 'https://www.healthychildren.org/English/', AAP_SYMPTOM = AAP_SITE + 'tips-tools/symptom-checker/Pages/symptomviewer.aspx?symptom=';
const HELP_SRC = {
  eat: ['AAP: how often and how much', AAP_SITE + 'ages-stages/baby/feeding-nutrition/pages/How-Often-and-How-Much-Should-Your-Baby-Eat.aspx'],
  calm: ['AAP: calming a fussy baby', AAP_SITE + 'ages-stages/baby/crying-colic/Pages/Calming-A-Fussy-Baby.aspx'],
  cry3: ['AAP: crying, 3 months and older', AAP_SYMPTOM + 'Crying+Child+-+3+Months+and+Older'],
  newborn: ['AAP: newborn illness', AAP_SYMPTOM + 'Newborn+Illness+-+How+to+Recognize'],
  er: ['AAP: urgent care, ER or pediatrician', AAP_SITE + 'family-life/health-management/Pages/urgent-care-ER-or-pediatrician-a-parent-guide.aspx'],
  fever: ['AAP: fever, when to call', AAP_SITE + 'health-issues/conditions/fever/Pages/When-to-Call-the-Pediatrician.aspx'],
  feverS: ['AAP: fever', AAP_SYMPTOM + 'Fever'],
  sleep: ['AAP: safe sleep', AAP_SITE + 'ages-stages/baby/sleep/Pages/a-parents-guide-to-safe-sleep.aspx'],
  sepSleep: ['AAP: separation and sleep', AAP_SITE + 'healthy-living/sleep/Pages/separation-anxiety-and-sleeping.aspx'],
  habits: ['AAP: healthy sleep habits', AAP_SITE + 'healthy-living/sleep/Pages/healthy-sleep-habits-how-many-hours-does-your-child-need.aspx'],
  poop: ['AAP: bowel movements and urination', AAP_SITE + 'ages-stages/baby/Pages/babys-first-days-bowel-movements-and-urination.aspx'],
  tantrum: ['AAP: top tips for surviving tantrums', AAP_SITE + 'family-life/family-dynamics/communication-discipline/Pages/Temper-Tantrums.aspx'],
  spit: ['AAP: burping, hiccups and spit-up', AAP_SITE + 'ages-stages/baby/feeding-nutrition/Pages/baby-burping-hiccups-and-spit-up.aspx'],
  gas: ['AAP: gas relief', AAP_SITE + 'ages-stages/baby/diapers-clothing/Pages/Breaking-Up-Gas.aspx'],
  rash: ['AAP: diaper rash', AAP_SYMPTOM + 'Diaper+Rash'],
  constip: ['AAP: constipation', AAP_SITE + 'ages-stages/baby/diapers-clothing/Pages/Infant-Constipation.aspx'],
  cord: ['AAP: cord care', AAP_SITE + 'ages-stages/baby/bathing-skin-care/Pages/Umbilical-Cord-Care.aspx'],
  bath: ['AAP: bathing', AAP_SITE + 'ages-stages/baby/bathing-skin-care/Pages/Bathing-Your-Newborn.aspx'],
  yellow: ['AAP: jaundice', AAP_SITE + 'ages-stages/baby/Pages/jaundice.aspx'],
  cold: ['AAP: colds', AAP_SYMPTOM + 'Colds+%280-12+Months%29'],
  cough: ['AAP: coughs and colds', AAP_SITE + 'health-issues/conditions/chest-lungs/Pages/Coughs-and-Colds-Medicines-or-Home-Remedies.aspx'],
  vomit: ['AAP: vomiting, under 1 year', AAP_SYMPTOM + 'Vomiting+%280-12+Months%29'],
  vomit1: ['AAP: treating vomiting', AAP_SITE + 'health-issues/conditions/abdominal/Pages/treating-vomiting.aspx'],
  head: ['AAP: head injury', AAP_SYMPTOM + 'Head+Injury'],
  choke: ['Red Cross: infant choking', 'https://www.redcross.org/take-a-class/resources/learn-first-aid/infant-choking'],
  choke1: ['American Heart Association, 2025', 'https://cpr.heart.org/en/-/media/CPR-Files/Courses-and-Kits/CPR-First-Aid-Anywhere/KJ2004-2025-GL-Update-Family-_-Friends_260407_FINAL.pdf?sc_lang=en'],
  bumps: ['AAP: newborn rashes', AAP_SYMPTOM + 'Newborn+Rashes+and+Birthmarks'],
  rashT: ['AAP: rashes', AAP_SYMPTOM + 'Rash+or+Redness+-+Widespread'],
  teeth: ['AAP: teething', AAP_SYMPTOM + 'Teething'],
  ear: ['AAP: earache', AAP_SYMPTOM + 'Earache'],
  constipT: ['AAP: constipation', AAP_SYMPTOM + 'Constipation'],
  burn: ['AAP: first aid for burns', AAP_SITE + 'safety-prevention/all-around/Pages/First-Aid-For-Burns.aspx'],
  cut: ['AAP: cuts and scrapes', AAP_SITE + 'health-issues/injuries-emergencies/Pages/Treating-Cuts.aspx'],
  car: ['AAP: rear-facing car seats', AAP_SITE + 'safety-prevention/on-the-go/Pages/Rear-Facing-Car-Seats-for-Infants-Toddlers.aspx'],
  picky: ['AAP: picky eating', AAP_SITE + 'ages-stages/toddler/nutrition/Pages/Picky-Eaters.aspx'],
  hit: ['AAP: hitting and biting', AAP_SITE + 'ages-stages/toddler/Pages/Aggressive-Behavior.aspx'],
  acc: ['AAP: potty accidents', AAP_SITE + 'tips-tools/ask-the-pediatrician/Pages/Are-accidents-normal-or-the-sign-of-a-problem.aspx'],
  pready: ['AAP: the right age to potty train', AAP_SITE + 'ages-stages/toddler/toilet-training/Pages/the-right-age-to-toilet-train.aspx'],
  ptips: ['AAP: 12 potty training tips', AAP_SITE + 'ages-stages/toddler/toilet-training/Pages/Praise-and-Reward-Your-Childs-Success.aspx'],
  pagain: ['AAP: potty training regression', AAP_SITE + 'ages-stages/toddler/toilet-training/Pages/Regression.aspx'],
  pstages: ['AAP: stages of toilet training', AAP_SITE + 'ages-stages/toddler/toilet-training/Pages/Stages-of-Toilet-Training-Different-Skills-Different-Schedules.aspx'],
  pmayo: ['Mayo Clinic: potty training', 'https://www.mayoclinic.org/healthy-lifestyle/infant-and-toddler-health/in-depth/potty-training/art-20045230'],
  pcps: ['Canadian Paediatric Society: toilet learning', 'https://caringforkids.cps.ca/handouts/behavior-and-development/toilet_learning'],
  pafp: ['American Family Physician: toilet training', 'https://www.aafp.org/pubs/afp/issues/2019/1015/p468.html'],
  solids: ['AAP: baby foods', AAP_SYMPTOM + 'Solid+Foods+%28Baby+Foods%29'],
  cup: ['AAP: from bottle to cup', AAP_SITE + 'ages-stages/baby/feeding-nutrition/Pages/Discontinuing-the-Bottle.aspx'],
  sep: ['AAP: separation anxiety', AAP_SITE + 'ages-stages/toddler/Pages/Soothing-Your-Childs-Separation-Anxiety.aspx'],
  disc: ['AAP: discipline that works', AAP_SITE + 'family-life/family-dynamics/communication-discipline/Pages/Disciplining-Your-Child.aspx'],
  fear: ['AAP: fears', AAP_SITE + 'health-issues/conditions/emotional-problems/Pages/Understanding-Childhood-Fears-and-Anxieties.aspx'],
  dream: ['AAP: nightmares', AAP_SITE + 'ages-stages/preschool/Pages/Nightmares-and-Night-Terrors.aspx'],
  wetbed: ['AAP: bedwetting', AAP_SITE + 'ages-stages/toddler/toilet-training/Pages/Bedwetting.aspx'],
  tummy: ['AAP: belly pain', AAP_SITE + 'health-issues/conditions/abdominal/Pages/Abdominal-Pain-in-Children.aspx'],
  poison: ['Poison Control: first aid', 'https://www.poison.org/first-aid-for-poisonings'],
  mom: ['National Maternal Mental Health Hotline', 'https://mchb.hrsa.gov/national-maternal-mental-health-hotline'],
  l988: ['988 Lifeline', 'https://988lifeline.org/']
};

// ── AGES ──────────────────────────────────────
// Which set of help fits. "mo" is his age in months; with no birthday saved the app uses the toddler set.
function helpAge(mo) { return mo == null ? 'toddler' : mo < 6 ? 'newborn' : mo < 12 ? 'infant' : mo < 48 ? 'toddler' : 'big'; }

// The answers to "How old is he?", asked only when no birthday is saved. Each stands for its youngest age, so the advice
// is the more careful one: [words on the button, months].
const HELP_ASK_AGE = [['Under 3 months', 0], ['3 to 5 months', 3], ['6 to 11 months', 6], ['1 to 3 years', 12], ['4 or older', 48]];
// An age said out loud: "my 3 week old", "she's 10 months old", "a newborn". Months, or null.
function saidAge(text) {
  const x = String(text || '').toLowerCase(), words = { one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11 };
  if (/\bnew ?born\b/.test(x)) return 0;
  const a = x.match(/\b(\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten|eleven)[ -]?(day|week|wk|month|mo|year|yr)s?[ -]old\b/);
  if (!a) return null;
  const n = words[a[1]] || Number(a[1]), u = a[2][0];
  return u === 'd' ? Math.floor(n / 30.5) : u === 'w' ? Math.floor(n / 4.35) : u === 'm' ? n : n * 12;
}

// ── TOPICS ────────────────────────────────────
// Eight areas at each age: [name, picture, topics]. A topic is [guide, words on the button, what finds it when typed].
// A guide name on its own means the area opens that guide straight away.
const HURT_BABY = ['Hurt', 'hurt', [['fell', 'Fell or hit his head', /\bfell(?! a)|\bfall(?!s? a)|\bhead|dropped|bump|\b(rolled|slid|slipped|tumbled|came|went) (right )?(off|out of)\b(?! (the )?(to|asleep))|\b(slipped|tumbled)\b/], ['choke', 'Choking', /chok|gag/], ['cut', 'Cut or bleeding', /^(?!.*(diaper|poo|pee\b|stool|spit|vomit)).*(\bcut\b|bleed|blood|scrape)/], ['burn', 'Burned himself', /burn|scald/], ['toomuch', 'Swallowed something', /swallow|poison|pill|chemical|battery/], ['sos', "Can't breathe, blue or limp", /breath|blue|seiz|emergency|911|limp/]]];
const HURT_KID = ['Hurt', 'hurt', HURT_BABY[2].map(t => t[0] === 'fell' ? ['fellT', t[1], t[2]] : t[0] === 'choke' ? ['chokeT', t[1], t[2]] : t)];
// "He ate nothing", "he skipped his bottle", "hasn't eaten in 6 hours".
const NOT_EATING = /(won'?t|not|doesn'?t|didn'?t|hasn'?t|haven'?t|isn'?t|stopped|barely|hardly|never)( \w+)? (eat|ate|feed|fed|nurs|drink|drank|drunk|take|took)|\b(ate|drank|eaten) (almost |basically )?(nothing|none)|(skipp|spit|spat|push)\w*( out| away)? (his |her |their |a |the )?(bottle|feed|milk|meal)|refus|latch|not hungry|picky/;
const ME_BABY = ['Me', 'me', [['c4', 'I need a break', /break|tired|exhaust|can'?t (do|take)|angry|mad|shake/], ['talk', 'I feel really down', /sad|down|depress|alone|anxi|hopeless|hurt/], ['tab:play', 'What do I do with him?', /bored|play|what do i do|toy|book|tummy time/], ['sheet:handoff', 'My turn is over', /hand ?over|hand ?off|turn is over|mom|babysit/]]];
const ME_KID = ['Me', 'me', ME_BABY[2].map(t => t[0] === 'c4' ? ['brk', t[1], t[2]] : t[0] === 'talk' ? ['talk2', t[1], t[2]] : t)];
// Potty problems, in the order the Potty page shows them.
const POTTY_TROUBLE = [
  ['psit', "Won't sit", /(won'?t|not|refus\w*|hates?|doesn'?t).*(sit|potty|toilet)/],
  ['ppoop', "Won't poop there", /(won'?t|not|refus\w*|only|hold\w*).*(poop|poo)\b/],
  ['pagain', 'Accidents again', /accidents? again|regress|(was|used to be) (potty )?(trained|dry)|(started|having|more) .*accident/],
  ['pflush', 'Scared of the flush', /flush|(scared|afraid|fear).*(toilet|potty)/],
  ['pout', 'Going out', /(potty|toilet|pull.?up).*(trip|travel|drive|out\b)|(trip|travel|drive|out\b).*(potty|toilet)/],
  ['pcare', 'Daycare', /(daycare|sitter|preschool).*(potty|toilet)|(potty|toilet).*(daycare|sitter|preschool)/]
];
const HELP_AREAS = {
  newborn: [
    ['Crying', 'cry', 'c1'],
    ['Eating', 'feed', [['no', "Won't eat", NOT_EATING], ['eat', 'How much should he eat?', /how (much|often).*(eat|feed|milk|ounce)|enough|milk|bottle|formula|hungry/], ['spit', 'Spitting up', /spit|reflux/], ['burp', 'Burping', /burp/], ['hic', 'Hiccups', /hiccup/], ['gas', 'Gassy', /gas|fart|bloat|tummy|belly (ache|hurt)/]]],
    ['Sleep', 'sleep', [['s1', "Won't sleep", /(won'?t|not|can'?t) (go to )?(sleep|settle|nap)|settle|bedtime/], ['wake', 'Wakes up a lot', /wak(es|ing)|up all night/], ['safe', 'Is he sleeping safely?', /safe|crib|bassinet|swaddl|side|stomach|co-?sleep|our bed|blanket|sleep/]]],
    ['Diapers', 'diaper', [['poopc', 'Odd-looking poop', /green|color|colour|poo|stool|diarrhea|blood.*diaper|diaper.*blood/], ['nopoop', "Hasn't pooped", /constip|strain|grunt|(no|hasn'?t|not|can'?t|won'?t).*poop/], ['rash', 'Diaper rash', /rash|red (bottom|butt)|sore/], ['wet', 'Not many wet diapers', /(dry|few|no|not).*(wet|pee|diaper)|dehydrat|\bpee/]]],
    ['Sick', 'hot', [['f1', 'Feels hot', /fever|\bhot\b|temperature|\bsick\b/], ['stuffy', 'Stuffy nose', /stuff|snot|nose|congest|\bcold\b|sneez/], ['cough', 'Coughing', /cough/], ['vomit', 'Throwing up', /throw|vomit|threw|puk/], ['yellow', 'Yellow skin or eyes', /yellow|jaundice/]]],
    ['Skin and bath', 'bath', [['cord', 'Belly button', /cord|belly button|umbilic|navel/], ['bath', 'Giving a bath', /bath|wash|soap/], ['bumps', 'Rash on his face or body', /rash|acne|pimple|bumps|spots|blotch/], ['rash', 'Diaper rash', /^$/], ['yellow', 'Yellow skin or eyes', /^$/]]],
    HURT_BABY, ME_BABY
  ],
  infant: [
    ['Crying', 'cry', 'c1'],
    ['Eating', 'plate', [['eat', 'How much should he eat?', /how (much|often).*(eat|feed|milk)|meals?\b|milk|bottle|formula|hungry/], ['finger', 'Finger foods', /finger food|solid|choke on|grape|peanut/], ['no', "Won't eat", NOT_EATING], ['cup', 'Using a cup', /\bcup\b|sippy|bottle/]]],
    ['Sleep', 'sleep', [['s1', "Won't go to sleep", /(won'?t|not|can'?t) (go to )?(sleep|settle|nap)|bedtime|sleep/], ['wake', 'Wakes up at night', /wak(es|ing)|up all night/], ['safe', 'Is he sleeping safely?', /safe|crib|blanket|our bed|sleep/]]],
    ['Diapers', 'diaper', [['rash', 'Diaper rash', /rash|red (bottom|butt)|sore/], ['nopoop', "Hasn't pooped", /constip|strain|grunt|(no|hasn'?t|not|can'?t|won'?t).*poop/], ['poopc', 'Odd-looking poop', /green|color|colour|poo|stool|diarrhea|blood.*diaper|diaper.*blood/], ['wet', 'Not many wet diapers', /(dry|few|no|not).*(wet|pee|diaper)|dehydrat|\bpee/]]],
    ['Sick', 'hot', [['f1', 'Feels hot', /fever|\bhot\b|temperature|\bsick\b/], ['stuffy', 'Stuffy nose', /stuff|snot|nose|congest|\bcold\b|sneez/], ['cough', 'Coughing', /cough/], ['vomit', 'Throwing up', /throw|vomit|threw|puk|spit/], ['teethT', 'Teething', /teeth|tooth|\bgums?\b/], ['rashT', 'Rash', /rash|spots|itch|hives/], ['ear', 'Ear hurts', /\bears?\b/]]],
    ['Clingy', 'heart', 'sep'], HURT_BABY, ME_BABY
  ],
  toddler: [
    ['Meltdown', 'cry', 'm1'],
    ['Eating', 'plate', [['picky', "Won't eat", /\beat|picky|refus|vegetable|food/], ['tab:meals', "What's for dinner?", /dinner|hungry|\bmeal|lunch/]]],
    ['Sleep', 'sleep', [['bed', "Won't sleep", /sleep|bed|nap|wak/]]],
    ['Potty', 'potty', [...POTTY_TROUBLE, ['ptips', 'Potty tips and tricks', /(potty|toilet).*(tip|trick|train|start)|(tip|trick|train|start).*(potty|toilet)/], ['acc', 'Potty accidents', /accident|potty|toilet|pee|wet/], ['constipT', "Can't poop", /blood.*diaper|diaper.*blood|constip|strain|poop|stool/], ['rash', 'Diaper rash', /diaper|red (bottom|butt)/]]],
    ['Sick', 'hot', [['t1', 'Feels hot', /fever|\bhot\b|temperature|sick/], ['coughT', 'Cough or stuffy nose', /cough|stuff|nose|cold|snot/], ['vomitT', 'Throwing up', /throw|vomit|threw|puk/], ['rashT', 'Rash', /rash|spots|itch|hives/], ['ear', 'Ear hurts', /\bears?\b/], ['teethT', 'Teething', /teeth|tooth|gum/]]],
    ['Hits or bites', 'hit', 'hitting'], HURT_KID, ME_KID
  ],
  big: [
    ['Big feelings', 'cry', 'm1'],
    ['Listening', 'help', 'rules'],
    ['Eating', 'plate', [['picky', "Won't eat", /\beat|picky|refus|vegetable|food/], ['tab:meals', "What's for dinner?", /dinner|hungry|\bmeal|lunch/]]],
    ['Sleep', 'sleep', [['bed', "Won't go to bed", /sleep|\bbed\b|bedtime|wak/], ['dream', 'Bad dreams', /dream|nightmare|terror|monster/], ['wetbed', 'Wets the bed', /wet|pee|accident/]]],
    ['Worries', 'cloud', 'fear'],
    ['Sick', 'hot', [['t1', 'Feels hot', /fever|\bhot\b|temperature|sick/], ['coughT', 'Cough or stuffy nose', /cough|stuff|nose|\bcold\b|snot/], ['vomitT', 'Throwing up', /throw|vomit|threw|puk/], ['tummy', 'Belly hurts', /belly|tummy|stomach/], ['constipT', "Can't poop", /blood.*diaper|diaper.*blood|constip|poop|stool/], ['rashT', 'Rash', /rash|spots|itch|hives/], ['ear', 'Ear hurts', /\bears?\b/]]],
    HURT_KID, ME_KID
  ]
};
// Typing also finds these: what the one-guide areas cover, then the rest of the app.
const SLEEPY = ['sleepy', 'Very sleepy', /\b(very|too|so|really|extra|unusually|super) (sleepy|drowsy|weak|floppy)|letharg|drowsy|sleeping (more|a lot|too much)|(hard|won'?t) (to )?wake/];
const HELP_DIRECT = {
  newborn: [SLEEPY, ['c1', 'Crying', /cry|scream|fuss|colic/], ['teeth', 'Teething', /teeth|tooth|gums?\b/]],
  infant: [SLEEPY, ['c1', 'Crying', /cry|scream|fuss/], ['sep', 'Cries when I leave', /clingy|cling|leave|goodbye|daycare|stranger|separat/]],
  toddler: [SLEEPY, ['m1', 'Meltdown', /melt|tantrum|scream|cry|whin/], ['hitting', 'Hitting or biting', /hit|bit|kick|push/], ['sep', 'Cries when I leave', /clingy|cling|leave|goodbye|daycare|stranger|separat/]],
  big: [SLEEPY, ['m1', 'Big feelings', /melt|tantrum|scream|cry|whin|upset|\bmad\b|angry/], ['rules', "Won't listen", /listen|ignor|behav|time.?out|rules?\b|talks? back/], ['fear', 'Worries and fears', /scared|afraid|fear|worr|anxi|nervous|school/], ['hitting', 'Hitting or biting', /\bhit|\bbit|kick|push/]]
};
const HELP_ALSO = [['car', 'Buckling the car seat', /\bcar\b|car ?seat|buckl|strap|drive/, mo => mo != null && mo < 48], ['tab:meds', 'Medicine', /medicine|tylenol|motrin|advil|benadryl|zyrtec|\bdose/], ['tab:vaccines', 'Shots', /\bshots?\b|vaccin|immuni/], ['tab:milestones', 'Milestones', /milestone|normal for|supposed to|smil|walk|talk/], ['tab:growth', 'Growth', /weigh|growth|grow/], ['tab:packing', 'What to pack', /pack|diaper bag|going out|trip/], ['tab:emergency', 'Who to call', /\bcall\b|phone|doctor/]];
// The areas for a child this old. The cord is long gone after two months, so it drops off the list.
function helpAreas(mo, potty) {
  const list = HELP_AREAS[helpAge(mo)];
  return list.map(a => a[0] === 'Skin and bath' && mo >= 2 ? [a[0], a[1], a[2].filter(t => t[0] !== 'cord')]
    : a[0] === 'Potty' && !potty ? ['Diapers', 'diaper', [['rash', 'Diaper rash', /rash|diaper|red (bottom|butt)/], ['constipT', "Can't poop", /blood.*diaper|diaper.*blood|constip|strain|poop|stool/], ['tab:potty', 'Ready for the potty?', /potty|toilet|pee|wet|accident/]]] : a);
}
function helpTopics(mo, text, potty) {
  const q = String(text || '').toLowerCase().replace(/[\u2018\u2019]/g, "'").trim(), seen = new Set();
  if (!q) return [];
  return [...HELP_DIRECT[helpAge(mo)], ...helpAreas(mo, potty).flatMap(a => Array.isArray(a[2]) ? a[2] : []), ...HELP_ALSO.filter(a => !a[3] || a[3](mo))]
    .filter(([id, label, re]) => (re.test(q) || (q.length > 1 && label.toLowerCase().includes(q))) && !seen.has(id) && seen.add(id));
}

// ── GUIDES ────────────────────────────────────
// { title, body:[lines], src, steps:'Crying, step 1 of 5', buttons:[[words, what it does]] }. The first button is the main one.
// What a button does: a guide name, 'home', 'back', 'call' (the doctor), 'sos' (the emergency page), 'tel:911',
// 'tab:<page>', 'sheet:<sheet>', or 'log:<kind>' which saves it and goes Home.
// Names starting infant_, toddler_ or big_ replace the plain one at that age.
const G_OK_POTTY = ['OK', 'tab:potty'];
const G_OK = ['OK', 'home'], G_CALL = ['Call the doctor', 'call'], G_911 = ['Call 911', 'tel:911'], G_BREAK = ['I need a break', 'c4'], G_BRK = ['I need a break', 'brk'];
const STRUGGLE = ["He's struggling to breathe", 'sos'];
// "c" holds what the app knows right now: mo (months), ate, changed, awake, meds (timing in words).
const HELP_GUIDES = {
  c1: c => ({ steps: 'Crying, step 1 of 5', title: 'Try a feed first.', body: [[c.ate ? `{name} last ate ${c.ate}.` : '', c.mo < 1 ? 'Newborns usually eat every 2 to 3 hours.' : ''].filter(Boolean).join(' '), 'Hungry babies lick their lips, turn toward you, or put a hand to their mouth.'], src: 'eat', buttons: [['He ate. Save it', 'log:fed'], ['Still crying', 'c2'], G_BREAK] }),
  c2: c => ({ steps: 'Crying, step 2 of 5', title: 'Check the diaper.', body: [c.changed ? `Last changed ${c.changed}.` : 'Wet, dirty or too tight can all make him cry.'], src: 'calm', buttons: [['Changed. Save it', 'log:diaper'], ['Still crying', 'ctemp'], G_BREAK] }),
  ctemp: c => ({ steps: 'Crying, step 3 of 5', title: 'Check his temperature.', body: [c.mo < 3 ? 'Under 3 months, 100.4°F or higher needs a call to the doctor right away.' : c.mo < 6 ? 'From 3 to 6 months, 100.4°F or higher needs a call to the doctor within a day.' : '100.4°F or higher is a fever.'], src: 'calm', also: ['feverS'], buttons: [['100.4°F or higher', c.mo < 3 ? 'f2' : c.mo < 6 ? 'f5' : 'f1'], ['Lower. Still crying', 'c3'], G_BREAK], even: true }),
  c3: { steps: 'Crying, step 4 of 5', title: 'Hold {name} and walk.', body: ['Rock or sway slowly. Turn on a fan or other steady noise.', 'A pacifier can help too.'], src: 'calm', buttons: [["He's calm now", 'ok'], ['Still crying', 'c6'], G_BREAK] },
  c4: { title: 'Put {name} in the crib and walk away.', body: ['On his back, with nothing else in the crib. Leave the room for 10 to 15 minutes, even if he cries.', 'This is the safe thing to do when you are worn out. Never shake a baby.'], src: 'calm', buttons: [['Start 10 minutes', 'c5'], ['I want to talk to someone', 'talk']] },
  c5: c => ({ title: `Go sit down. Look in at ${c.in10}.`, body: ['Breathe. Drink some water. Call a friend.', 'If you are still upset then, look in without picking him up, and take longer.'], src: 'calm', buttons: [["I'm OK now", 'home'], ['I want to talk to someone', 'talk']] }),
  c6: { steps: 'Crying, step 5 of 5', title: 'Call the doctor.', body: ['You have tried the main things. There may be a medical reason for the crying, and doctors expect this call.'], src: 'calm', buttons: [G_CALL, ['Take a break first', 'c4']] },
  talk: { title: 'You can call or text right now.', body: ['National Maternal Mental Health Hotline: 1-833-852-6262. It is for new parents, free, day and night.', 'If you might hurt yourself or {name}, call or text 988, or call 911.'], src: 'mom', buttons: [['Call 1-833-852-6262', 'tel:18338526262'], ['Call 988', 'tel:988'], G_911] },
  talk2: { title: 'You can call or text 988.', body: ['Free, day and night, for anyone having a hard time. In danger, call 911.'], src: 'l988', buttons: [['Call 988', 'tel:988'], ['Text 988', 'sms:988'], G_911] },
  sleepy: c => c.mo < 3
    ? { title: 'Call the doctor now.', body: ['Sleeping more than normal can be a sign a young baby is sick. So can having to wake him for feeds, or feeds he cannot finish.', "If you can't wake him, or he is very weak, call 911."], src: 'newborn', buttons: [G_CALL, G_911] }
    : { title: 'Is he hard to wake?', body: ["If you can't wake him, call 911.", 'If he looks or acts very sick, call the doctor now.'], src: 'feverS', buttons: [G_911, G_CALL, ['He feels hot', c.mo < 12 ? 'f1' : 't1'], G_OK] },
  ok: { title: 'Nice work.', body: ['Nothing to fill in.'], buttons: [['Done', 'home']] },
  f1: c => c.mo < 3
    ? { title: "What's his temperature?", body: ['For a baby this young, use a rectal reading.'], src: 'fever', buttons: [['100.4°F or higher', 'f2'], ['Lower than 100.4°F', 'f3'], ["I don't have a thermometer", 'f4']], even: true }
    : { title: "What's his temperature?", body: ['A rectal reading is the most exact for a baby.'], src: 'feverS', buttons: [['100.4°F or higher', 'f5'], ['Lower than 100.4°F', 'f3'], ["I don't have a thermometer", 'f4']], even: true },
  f2: { title: 'Call the doctor now.', body: ['Under 3 months, 100.4°F or higher always needs a call right away. Call even if {name} seems fine.', "Don't give medicine first unless the doctor tells you to. If you can't wake him, or he struggles to breathe, call 911."], src: 'feverS', buttons: [G_CALL, G_911] },
  f3: c => ({ title: "That isn't a fever.", body: [...(c.mo < 3 ? ['Below 96.8°F, and still low after you warm him up? Call the doctor now.'] : []), 'Take it again if {name} still feels hot.', 'Call the doctor anyway if he is very sleepy, very fussy, or something feels wrong to you.'], src: 'fever', also: c.mo < 3 ? ['newborn'] : [], buttons: [G_OK, G_CALL] }),
  f4: { title: 'Call the doctor and say {name} feels hot.', body: ['At this age they will want to know now.'], src: 'fever', buttons: [G_CALL, ['Back to home', 'home']] },
  f5: { title: 'Call the doctor today.', body: ['From 3 to 6 months old, any fever needs a call within a day.', "Call now if it is over 104°F, nothing is wet in over 8 hours, he cries nonstop, or he looks very sick. If you can't wake him, or he struggles to breathe, call 911."], src: 'feverS', buttons: [G_CALL, G_911] },
  eat: c => ({ title: 'Feed {name} whenever he seems hungry.', body: c.mo < 1 ? ['That is about every 2 to 3 hours for now.', 'From a bottle, 1 to 2 ounces at first, and 3 to 4 ounces by one month old.'] : ['By one month old, most bottle-fed babies take 3 to 4 ounces about every 3 to 4 hours.', 'By 6 months it is about 6 to 8 ounces, 4 or 5 times a day.'], src: 'eat', buttons: [['He ate. Save it', 'log:fed'], ["He won't eat", 'no']] }),
  no: c => c.mo < 1 ? { title: 'Call the doctor if he keeps refusing.', body: ['In the first month, call now if you have to wake him for feeds, or he cannot finish them.', 'After the first 5 days, expect at least 5 or 6 wet diapers a day. Fewer needs a call too.'], src: 'newborn', also: ['eat'], buttons: [G_CALL, ['How much should he eat?', 'eat'], G_OK] }
    : { title: 'Wait a little, then try again.', body: ['If {name} keeps refusing feeds, or has fewer wet diapers than usual, call the doctor.', 'After the first 5 days, expect at least 5 or 6 wet diapers a day.'], src: 'eat', buttons: [G_OK, ['How much should he eat?', 'eat'], G_CALL] },
  s1: { title: 'Lay {name} down on his back.', body: ['In a crib that is firm and flat, with no blanket, pillow or toys.', "If you're about to fall asleep holding him, use the crib now. A couch or armchair is the riskiest place."], src: 'sleep', buttons: [["He's asleep. Save it", 'log:asleep'], ["He won't settle", 'c3']] },
  wake: c => c.mo < 3 ? { title: 'Waking up to eat is normal now.', body: ['Newborns usually eat every 2 to 3 hours, so expect to be up at night.'], src: 'eat', buttons: [G_OK, ["He won't go back to sleep", 's1']] }
    : { title: 'Offer a feed, then lay him back down.', body: ['Keep it dark and quiet. Put him on his back in his own crib.'], src: 'sleep', buttons: [G_OK, ["He won't go back to sleep", 's1']] },
  safe: { title: 'On his back, in his own bed.', body: ['The bed should be firm and flat, with no blankets, pillows or toys.', 'A couch or armchair is the riskiest place to fall asleep with him.'], src: 'sleep', buttons: [G_OK] },
  m1: { steps: 'Melting down, step 1 of 3', title: 'Keep {name} safe first.', body: ["Stop hitting, biting, or running into danger. Don't hit, and try not to yell."], src: 'tantrum', buttons: [['Next', 'm2'], G_BRK] },
  m2: { steps: 'Melting down, step 2 of 3', title: 'Say what he feels. Then wait.', body: ['"You\'re really mad. I\'m right here."'], src: 'tantrum', buttons: [['Next', 'm3'], G_BRK] },
  m3: { steps: 'Melting down, step 3 of 3', title: 'Calm now? Praise one thing.', body: ['Say what you liked. Use a calm warning if you need one.'], src: 'tantrum', buttons: [['Done', 'home']] },
  brk: { title: 'Make sure {name} is safe, then step away.', body: ['Take a few slow breaths, or ask someone to take over.'], src: 'tantrum', buttons: [["I'm OK now", 'home'], ['I want to talk to someone', 'talk2']] },
  t1: c => ({ title: 'Are any of these true?', list: ['Above 104°F.', c.mo != null && c.mo < 24 ? 'Fever for more than 24 hours.' : 'Fever for more than 3 days.', 'Very sleepy, very fussy, or getting worse.', 'Nothing wet in over 8 hours.'], src: 'fever', buttons: [['Yes', 't2'], ['No', 't3']], even: true }),
  t2: c => ({ title: 'Call the doctor now.', body: ['Tell them the last temperature and when he had medicine.' + (c.meds ? ' ' + c.meds : ''), "If you can't wake him, or he is struggling to breathe, call 911."], src: 'feverS', buttons: [G_CALL, G_911] }),
  t3: c => ({ title: 'Watch him, and check again later.', body: ['Keep him drinking. Under 102°F, he does not need fever medicine.', c.meds], src: 'feverS', buttons: [G_OK, ['See medicine', 'tab:meds'], ['Start a sick day log', 'tab:sick']] }),
  bed: { title: 'Brush, book, bed.', body: ['Same order, same time, every night.'], src: 'habits', buttons: [["He's asleep. Save it", 'log:asleep'], ['See his bedtime steps', 'tab:bedtime']] },
  toomuch: { title: 'Call Poison Control now.', body: ['1-800-222-1222. Free, day or night. Call even if {name} seems fine.', "Don't make him throw up. If it was a battery or a magnet, go to the emergency room right away. If he collapses, can't be woken, has a seizure or trouble breathing, call 911 first."], src: 'poison', buttons: [['Call Poison Control', 'tel:18002221222'], G_911] },
  bumps: { title: 'Most newborn rashes go away on their own.', body: ['Skip oils and ointments. They can make it worse.', 'Call the doctor now if you see tiny blisters or pimples with pus, or if he looks or acts sick in any way.'], src: 'bumps', buttons: [G_OK, G_CALL] },
  rashT: { title: 'Purple or blood-colored spots?', body: ['Those need the emergency room now. With a fever, call 911.', 'For any other rash all over, call the doctor within a day. Call now if he has a fever, large blisters, or takes a new medicine.'], src: 'rashT', buttons: [['Yes, purple spots', 'sos'], ['No', 'rashT2']], even: true },
  rashT2: { title: 'Does it itch?', body: ['Give him a 10-minute cool bath, no soap, and keep his nails short.', 'If it does not itch, it usually needs nothing. Most go away within 2 days.'], src: 'rashT', buttons: [G_OK, G_CALL] },
  ear: { title: 'Cold, wet washcloth on the ear.', body: ['Hold it there 20 minutes. Call the doctor within a day.', 'Call now for swelling behind the ear, a stiff neck, unsteady walking, or if he looks very sick.'], src: 'ear', buttons: [G_CALL, G_OK] },
  teeth: { title: 'Maybe not teething yet.', body: ['Teeth usually come in between 6 and 24 months. Babies chew their hands for other reasons, like being hungry.', 'Teething does not cause a fever. If he feels hot, check his temperature.'], src: 'teeth', buttons: [G_OK, ['He feels hot', 'f1']] },
  teethT: { title: 'Rub the sore gum with a clean finger.', body: ['Do it for 2 minutes. A teething ring chilled in the fridge helps too.', 'No numbing gels and no teething necklaces. Teething does not cause a fever.'], src: 'teeth', buttons: [G_OK, ['He feels hot', 't1']] },
  constipT: { title: 'More fruit, vegetables and water.', body: ['Pear or prune juice helps. Keep milk and cheese to 3 servings a day. If he uses the toilet, have him sit for 5 minutes after meals.', 'Call the doctor if he is bleeding, scared to go, or seems blocked up. Call now if his belly hurts for over an hour or he keeps throwing up.'], src: 'constipT', buttons: [G_OK, G_CALL] },
  burn: { title: 'Cool running water for 5 minutes.', body: ['No ice, butter or cream. Then cover it with a clean bandage that will not stick.', 'Get help right away if it is electrical, charred or numb, bigger than his hand, or on his face, hands, feet, genitals or a joint.'], src: 'burn', buttons: [G_CALL, G_911] },
  cut: { title: 'Press firmly for 5 to 10 minutes.', body: ["Use a clean cloth, and don't lift it to check. Then wash with soap and water.", "Won't stop, or bleeding hard? Call 911. Call the doctor if it is deep, gaping, longer than half an inch, or on his face."], src: 'cut', buttons: [['It stopped', 'home'], G_CALL, G_911] },
  car: { title: "Snug straps. You shouldn't be able to pinch any slack.", body: ['The chest clip goes level with his armpits. Keep the seat facing the back as long as he fits the limits on its label.', 'No puffy coat under the straps. Put a blanket over him after he is buckled.'], src: 'car', buttons: [G_OK] },
  spit: { title: 'Hold him upright for 10 to 15 minutes after a feed.', body: ['Spit-up is usually nothing to worry about. Burp him often, even if he seems fine.', 'Still put him down to sleep on his back, on a flat bed.'], src: 'spit', buttons: [G_OK, ['It looks like throwing up', 'vomit']] },
  burp: { title: 'Hold him upright on your shoulder and pat his back.', body: ['Burp him after every 2 to 3 ounces, or when he switches breasts.', "No burp after a few minutes? Keep feeding. That's fine."], src: 'spit', buttons: [G_OK] },
  hic: { title: 'Change how you hold him, or try a burp.', body: ['Wait for the hiccups to stop before you feed him again.', 'Still going after 5 to 10 minutes? A few minutes of feeding usually stops them.'], src: 'spit', buttons: [G_OK] },
  gas: { title: "Move his legs like he's riding a bike.", body: ['Lay him on his back and go gently.', 'Burp him during each feed, and after it. Ask the doctor before you give gas drops.'], src: 'gas', buttons: [G_OK, ['Still crying', 'c1']] },
  poopc: { title: 'Green poop is usually fine.', body: ['Call the doctor if you see a lot of blood, mucus or water in it.'], src: 'poop', buttons: [G_OK, G_CALL] },
  nopoop: { title: 'Straining and grunting are normal.', body: ['Call the doctor if his poop is hard or bloody, or he strains for over 10 minutes and nothing comes.', "In the first month, less than one poop a day can mean he isn't eating enough. Call about that too."], src: 'constip', buttons: [G_OK, G_CALL] },
  wet: { title: "Count today's wet diapers.", body: ['After the first 5 days, expect at least 5 or 6 a day.', 'Nothing wet in more than 8 hours? Call the doctor now.'], src: 'cold', buttons: [G_OK, G_CALL] },
  rash: { title: 'Rinse with warm water, then let it air dry.', body: ['Skip the wipes, change him often, and keep the diaper loose.', 'Call the doctor if you see blisters, pimples or open skin, or if he has a fever.'], src: 'rash', buttons: [G_OK, G_CALL] },
  stuffy: { title: 'Saline drops, then suction his nose.', body: ['Do it before a feed, no more than 4 times a day.', 'Under 6 months, call the doctor within a day about a cold. Call now if he breathes fast or eats less than half of normal.'], src: 'cold', buttons: [G_CALL, STRUGGLE, G_OK] },
  cough: { title: 'Call the doctor today.', body: ['Under 6 months, they want to know about a cold within a day.', 'No cough medicine and no honey at this age.'], src: 'cough', buttons: [G_CALL, STRUGGLE] },
  vomit: { title: 'Has he thrown up 2 or more times?', body: ['At this age, that needs a call right away.', 'A little milk coming back after a feed is spit-up. That is normal.'], src: 'vomit', buttons: [['Yes', 'doc'], ['No, just spit-up', 'spit']], even: true },
  doc: { title: 'Call the doctor now.', body: ["Tell them his age and what you're seeing.", "Don't give any medicine first unless they tell you to. If you can't wake him, call 911."], src: 'vomit', buttons: [G_CALL, G_911] },
  yellow: { title: 'Are any of these true?', list: ['The whites of his eyes, his belly, arms or legs look yellow.', "He's getting more yellow.", "He's hard to wake, or not eating well."], src: 'yellow', buttons: [['Yes', 'docy'], ['No', 'yellow2']], even: true },
  docy: { title: 'Call the doctor now.', body: ["Tell them his age and what you're seeing.", "If you can't wake him, call 911."], src: 'yellow', buttons: [G_CALL, G_911] },
  yellow2: { title: 'Check him again tomorrow.', body: ['Look in white light. It usually starts on his face.', 'Call if it spreads. It can be harder to see on darker skin, so call if you are not sure.'], src: 'yellow', buttons: [G_OK, G_CALL] },
  cord: { title: 'Keep it clean and dry.', body: ['Fold the diaper below it. It falls off by about 3 weeks, and a few drops of blood then is normal.', 'Call the doctor if it keeps bleeding, smells bad, leaks yellow, the skin is red, or it is still on after 3 weeks.'], src: 'cord', buttons: [G_OK, G_CALL] },
  bath: c => c.mo < 2 ? { title: 'Sponge baths only until the cord falls off.', body: ['After that, use about 2 inches of warm water. Test it on your inner wrist. Three baths a week is enough.', 'Keep a hand on him, and never leave him, even for a second.'], src: 'bath', buttons: [G_OK] }
    : { title: '2 inches of warm water, one hand on him.', body: ['Test the water on your inner wrist. Three baths a week is enough.', 'Never leave him, even for a second.'], src: 'bath', buttons: [G_OK] },
  fell: { title: 'Call the doctor, even if he seems fine.', body: ['Under age 1, any hit to the head needs a call.', "Call 911 for a seizure, if he was knocked out for over a minute, isn't moving his neck normally, or is hard to wake."], src: 'head', buttons: [G_CALL, G_911] },
  choke: { title: "Can't cough or cry? Call 911 now.", body: ['Lay him face down on your arm, head low. Give 5 firm blows between his shoulder blades.', 'Turn him over. Give 5 quick chest thrusts. Repeat until he coughs or cries. If he goes limp, start CPR.'], src: 'choke', buttons: [G_911, ["He's OK now", 'home']] },
  chokeT: { title: "Can't cough or talk? Call 911 now.", body: ['Give 5 firm blows between his shoulder blades, then 5 belly thrusts.', 'Repeat until it comes out. If he goes limp, start CPR.'], src: 'choke1', buttons: [G_911, ["He's OK now", 'home']] },
  fellT: { title: 'Are any of these true?', list: ['He threw up 2 or more times.', "He won't stop crying, or has a bad headache.", 'His neck hurts, or he seems dazed or slow to answer.'], src: 'head', buttons: [['Yes', 'er'], ['No', 'fellok'], ["He passed out or won't wake", 'sos']], even: true },
  er: { title: 'Go to the emergency room now.', body: ['Call 911 if he has a seizure, is hard to wake, walks unsteadily, or you think it is an emergency.'], src: 'head', buttons: [G_911, ['Back to home', 'home']] },
  fellok: { title: 'Watch him closely.', body: ['Call the doctor if the bump is bigger than 1 inch, he fell from high up, or he was knocked out at all.'], src: 'head', buttons: [G_OK, G_CALL] },
  coughT: { title: 'Honey can help a cough: 2 to 5 mL.', body: ['That is only for age 1 and up. Keep him drinking.', 'No cough or cold medicine under age 4.'], src: 'cough', buttons: [G_OK, STRUGGLE, G_CALL] },
  vomitT: { title: 'Small drinks. No solid food for now.', body: ['Ask the doctor which electrolyte drink to use.', "Call if he can't keep clear liquids down, or he is getting worse."], src: 'vomit1', buttons: [G_CALL, G_OK] },
  picky: { title: 'Keep offering it. No bribes.', body: ['He may need to taste a food 10 times or more before he likes it.', "Serve him what you're having, and skip the second dinner."], src: 'picky', buttons: [G_OK, ["What's for dinner?", 'tab:meals']] },
  acc: { title: 'Accidents are normal.', body: ['They should start to taper off about 6 months after training.', 'Call the doctor if he is 3 or older and they happen often, or are not going down.'], src: 'acc', buttons: [G_OK, ['Potty page', 'tab:potty'], G_CALL] },
  // Potty training. ps1 to ps5 are the steps; c.potty is 'before', 'training' or 'done'.
  ps1: { steps: 'How to start, step 1 of 5', title: 'Pick a calm week.', body: ['Wait if you are moving, a new baby is coming or just came, or someone is very sick.'], src: 'pready', buttons: [['Next', 'ps2']] },
  ps2: { steps: 'How to start, step 2 of 5', title: 'Set up a small potty.', body: ['Pick one where his feet reach the floor. Put it where he spends the most time.', 'Dress him in clothes that pull up and down easily.'], src: 'ptips', also: ['pmayo', 'pcps'], buttons: [['Next', 'ps3']] },
  ps3: { steps: 'How to start, step 3 of 5', title: 'Sit him down at easy times.', body: ['First thing in the morning, after naps, and about every 2 hours.', "Five minutes is plenty. If nothing happens, that's fine."], src: 'pmayo', buttons: [['Next', 'ps4'], ["He won't sit", 'psit']] },
  ps4: { steps: 'How to start, step 4 of 5', title: 'See a sign? Go right away.', body: ['Grunting, squatting or freezing can mean he needs to go.', 'Stop what he is doing and take him to the potty.'], src: 'ptips', also: ['pmayo'], buttons: [['Next', 'ps5']] },
  ps5: c => ({ steps: 'How to start, step 5 of 5', title: 'Say exactly what he did well.', body: ['"You felt it coming and went to the potty!" No prizes needed.', 'Accidents will happen. Stay calm, change him, and never punish.'], src: 'ptips', also: ['pmayo'], buttons: c.potty === 'before' ? [["We're starting", 'potty:starting'], ['Not yet', 'tab:potty']] : [['Done', 'tab:potty']] }),
  ptips: { title: 'Tips and tricks', tips: [
    ['Feet on the floor', 'Pick a small potty chair that fits him.'],
    ['Let him watch you', 'Then wash your hands together.'],
    ['Bring a book or toy', 'It makes sitting more fun.'],
    ['Easy clothes', 'Ones that pull up and down easily.'],
    ['Boys can sit to pee', 'Standing can come later.'],
    ['Girls wipe front to back', 'Everyone washes hands after.'],
    ['Say what went well', '"You stopped playing to go!" No prizes needed.'],
    ['Diaper or pull-up for sleep', 'Dry nights can come months or years later.'],
    ['Give it time', 'It often takes 3 to 6 months to be out of diapers.']
  ], src: 'ptips', also: ['pmayo', 'pcps', 'pstages'], buttons: [G_OK_POTTY] },
  pdoc: { title: 'Call the doctor if:', list: ["He's over 2½ and not interested.", "He's over 3 and not trained in the day.", 'He refuses to sit on the potty.', 'He holds in his poop.', 'He was trained, and is having accidents again.'], src: 'pmayo', also: ['pagain'], buttons: [G_CALL, ['Back to Potty', 'tab:potty']] },
  psit: c => ({ title: 'Stop for now. Try again later.', body: ["He may not be ready yet. Don't push or punish.", 'Try again in a few weeks or months. Tell his doctor if he keeps refusing.'], src: 'pmayo', buttons: [G_OK_POTTY, ...(c.potty === 'training' ? [['Take a break from training', 'potty:none']] : []), G_CALL] }),
  ppoop: { title: 'Let him poop in a diaper for now.', body: ['Holding it in can make him constipated, and then it hurts to go.', "Don't blame or push. Try the potty again in a few weeks.", "Call the doctor if he's holding it in."], src: 'pcps', also: ['pafp', 'pmayo'], buttons: [G_OK_POTTY, G_CALL] },
  pagain: c => ({ title: 'Call the doctor first.', body: ['An infection or constipation can cause new accidents.', 'Has something changed, like a new sitter, a new baby or a move? Talk with him about it, and stay calm.', 'If it lasts a month or more, a break may help.'], src: 'pagain', buttons: [G_CALL, G_OK_POTTY, ...(c.potty === 'training' ? [['Take a break from training', 'potty:none']] : [])] }),
  pflush: { title: 'Let him do the flushing.', body: ['It can help him feel in control.', "Don't flush while he's still sitting."], src: 'ptips', also: ['pmayo'], buttons: [G_OK_POTTY] },
  pout: { title: 'Use a pull-up for long trips.', body: ['Otherwise, keep diapers and pull-ups just for sleep.', 'Pack spare clothes too.'], src: 'pmayo', buttons: [G_OK_POTTY, ['Open his packing list', 'tab:packing']] },
  pcare: { title: 'Tell them your plan.', body: ['It works best when everyone does it the same way.', 'Send spare clothes.'], src: 'pcps', also: ['pmayo'], buttons: [G_OK_POTTY] },
  pdone: { title: 'Way to go, {name}!', body: ['Is he dry at night too?', "Nights often take months or years longer. That's normal."], src: 'pstages', even: true, buttons: [['Just in the day', 'potty:day'], ['Day and night', 'potty:night'], ['Still learning', 'potty:starting']] },
  hitting: { title: 'Step in and separate them.', body: ['Keep them apart until they calm down.', 'Then teach him what to do instead: use words, say no firmly, or walk away.'], src: 'hit', buttons: [G_OK, G_BRK] },
  // 6 to 11 months
  infant_c1: c => ({ steps: 'Crying, step 1 of 5', title: 'Hungry or tired? Start there.', body: [[c.ate ? `{name} last ate ${c.ate}.` : '', c.awake ? `He has been awake for ${c.awake}.` : ''].filter(Boolean).join(' '), 'If he is tired, let him sleep.'], src: 'cry3', buttons: [['He ate. Save it', 'log:ate'], ['Still crying', 'c2'], G_BREAK] }),
  infant_c3: { steps: 'Crying, step 4 of 5', title: 'Hold him, and look for what hurts.', body: ['Loosen tight clothes. Check his skin for red or swollen spots.', 'Rock him and talk in a calm voice.'], src: 'cry3', buttons: [["He's calm now", 'ok'], ['Still crying', 'c6'], G_BREAK] },
  infant_c6: { steps: 'Crying, step 5 of 5', title: 'Crying for over 2 hours? Call the doctor now.', body: ['Go to the emergency room if you cannot calm him at all, he cries when you touch or move him, he will not move an arm or leg, or his neck is stiff.'], src: 'cry3', buttons: [G_CALL, ['Take a break first', 'c4']] },
  infant_f1: { title: 'Are any of these true?', list: ['Above 104°F.', 'Fever for more than 24 hours.', 'Nothing wet in over 8 hours, nonstop crying, or he looks very sick.'], src: 'fever', buttons: [['Yes', 'f2'], ['No', 'f3']], even: true },
  infant_f2: { title: 'Call the doctor now.', body: ["Call 911 if you can't wake him, or he is struggling to breathe.", "Don't give medicine first unless the doctor tells you to."], src: 'feverS', buttons: [G_CALL, G_911] },
  infant_f3: c => ({ title: 'Watch him, and check again later.', body: ['Keep offering milk or formula. Under 102°F, he does not need fever medicine.', 'Call the doctor if it lasts more than 24 hours.' + (c.meds ? ' ' + c.meds : '')], src: 'fever', buttons: [G_OK, G_CALL] }),
  infant_eat: { title: 'Three meals, plus breast milk or formula.', body: ['New to solid food? Start small and build up. A small snack between meals is fine.', "No honey, and no cow's milk to drink, until he turns 1."], src: 'solids', buttons: [['He ate. Save it', 'log:ate'], ["He won't eat", 'no']] },
  infant_no: { title: 'Take it away. Try again in a few weeks.', body: ['If he gags, slow down and give smaller, softer bites.', 'Call the doctor if he refuses most solid food or is losing weight.'], src: 'solids', buttons: [G_OK, G_CALL] },
  finger: { title: 'Small, soft bites he can pick up.', body: ['No grapes, hot dogs, popcorn, candy, peanuts or raw carrots. They can block his throat.', 'Sit with him the whole time.'], src: 'solids', buttons: [G_OK, ["He's choking", 'choke']] },
  cup: { title: 'Offer a few sips at meals.', body: ['Babies can start a cup around 6 months.', 'Aim to be done with bottles between 12 and 18 months. Keep the bedtime one for last.'], src: 'cup', buttons: [G_OK] },
  infant_s1: { title: 'Brush, book, bed.', body: ['Same order, same time, every night.', 'Put him on his back in his own crib, with no blankets or pillows.'], src: 'habits', buttons: [["He's asleep. Save it", 'log:asleep'], ["He won't settle", 'wake']] },
  infant_wake: { title: "Go in and tell him you're here.", body: ['Waking up and crying for you is normal at this age.', 'He may need it a few times a night, for a while.'], src: 'sepSleep', buttons: [G_OK, G_BREAK] },
  infant_nopoop: { title: 'Is his poop hard, or is there blood?', body: ['If so, call the doctor. Call too if he strains for over 10 minutes and nothing comes.', 'Grunting and straining on their own are normal.'], src: 'constip', buttons: [G_OK, G_CALL] },
  infant_wet: { title: 'Nothing wet in over 8 hours? Call the doctor now.', body: ['Dark pee, a very dry mouth or no tears are signs, too.'], src: 'feverS', buttons: [G_CALL, G_OK] },
  infant_stuffy: { title: 'Saline drops, then suction his nose.', body: ['Do it before he eats, no more than 4 times a day.', 'Call the doctor now if he breathes fast, wheezes, or drinks less than half of normal.'], src: 'cold', buttons: [G_OK, STRUGGLE, G_CALL] },
  infant_cough: { title: 'No cough medicine, and no honey until he is 1.', body: ['Call the doctor now if he breathes fast or wheezes.'], src: 'cough', buttons: [G_OK, STRUGGLE, G_CALL] },
  infant_vomit: { title: 'No solid food. Smaller, slower feeds.', body: ['Call the doctor today, even if he seems OK.', 'Call now if nothing is wet in over 8 hours, or he has thrown up everything for 8 hours. Go to the emergency room for blood, green vomit, or if he is hard to wake.'], src: 'vomit', buttons: [G_CALL, G_911] },
  infant_teethT: { title: 'Rub the sore gum with a clean finger.', body: ['Do it for 2 minutes. A teething ring chilled in the fridge helps too.', 'No numbing gels and no teething necklaces. Teething does not cause a fever.'], src: 'teeth', buttons: [G_OK, ['He feels hot', 'f1']] },
  sep: { title: 'Say one quick goodbye.', body: ['Do it the same way each time. A long goodbye makes it harder.', 'Being clingy is normal. Come back when you said you would.'], src: 'sep', buttons: [G_OK] },
  // 4 and up
  big_m1: { steps: 'Big feelings, step 1 of 3', title: "It's OK to be mad. It's not OK to hit.", body: ['Say that first, in a calm voice.', 'If he is hurting someone or breaking things, step in.'], src: 'disc', buttons: [['Next', 'm2'], G_BRK] },
  big_m2: { steps: 'Big feelings, step 2 of 3', title: 'Let him finish talking.', body: ["Don't fix it yet. Just listen."], src: 'disc', buttons: [['Next', 'm3'], G_BRK] },
  big_m3: { steps: 'Big feelings, step 3 of 3', title: 'Now help him solve it.', body: ['Ask what he could do next time.'], src: 'disc', buttons: [['Done', 'home']] },
  rules: c => ({ title: 'Say the rule, and what happens next.', body: ['Keep it calm and short. Then follow through right away, every time. Never take away a meal.', `A time-out is about 1 minute for each year of age${c.mo >= 48 && !c.rough ? `, so ${Math.floor(c.mo / 12)} minutes` : ''}.`], src: 'disc', buttons: [G_OK, G_BRK] }),
  fear: { title: 'Ask about it, and take it seriously.', body: ["Don't tease him or push him to be brave. Scary shows can make it worse.", 'Talk to his doctor if worries keep getting in the way of his day.'], src: 'fear', buttons: [G_OK, G_CALL] },
  dream: { title: "Go to him and say you're there.", body: ['Let him tell you the dream. Remind him it is not real, and leave a light on.', "Screaming but not really awake? That's a night terror. Stay calm and keep him from getting hurt. He won't remember it."], src: 'dream', buttons: [G_OK] },
  wetbed: { title: 'No blame and no punishment.', body: ['About 15 in 100 five-year-olds wet the bed. Put a plastic cover under the sheet.', 'Call the doctor if he was dry for 6 months and it started again, or if it hurts to pee.'], src: 'wetbed', buttons: [G_OK, G_CALL] },
  tummy: { title: 'Most stomachaches go away on their own.', body: ['Call the doctor now if it lasts or gets worse over 3 to 5 hours, or if he has a fever or a very sore throat.'], src: 'tummy', buttons: [G_OK, G_CALL] },
  big_bed: { title: 'Brush, book, bed.', body: ['Same order, same time, every night.'], src: 'habits', buttons: [["He's asleep. Save it", 'log:asleep'], ['He had a bad dream', 'dream'], ['See his bedtime steps', 'tab:bedtime']] },
  big_coughT: { title: 'Honey can help a cough: 2 to 5 mL.', body: ['Keep him drinking.', 'Ask the doctor before any cough or cold medicine.'], src: 'cough', buttons: [G_OK, STRUGGLE, G_CALL] }
};
function helpGuide(id, c) {
  const g = HELP_GUIDES[helpAge(c.mo) + '_' + id] || HELP_GUIDES[id];
  return typeof g === 'function' ? g(c) : g;
}
if (typeof module !== 'undefined') module.exports = { HELP_ASK_AGE, saidAge, HELP_SRC, POTTY_TROUBLE, HELP_AREAS, HELP_DIRECT, HELP_ALSO, HELP_GUIDES, helpAge, helpAreas, helpTopics, helpGuide };
