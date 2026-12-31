// node check_cues.mjs                     is the shot list (game/cues.js) in order? All names, all places in the texts of both languages, all lengths by the times of the recordings. No browser is needed
// node check_cues.mjs --show D.t2r        shows lines as a strip of time: what is heard, and what the picture does meanwhile (a pattern, for example  "^DQ")
// node check_cues.mjs --table             all views and engravings with the lines that use them and how long they stand (for SHOTS.md)
// The game folder is looked for in $GAME_DIR, otherwise two folders above this file
import fs from 'fs'; import path from 'path'; import { fileURLToPath, pathToFileURL } from 'url'; import { words } from '../../tools/words.mjs';
const HERE = path.dirname(fileURLToPath(import.meta.url)), GAME = process.env.GAME_DIR || path.resolve(HERE, '../../game'), load = f => import(pathToFileURL(path.join(GAME, f)));

/* ---------- what there is ---------- */
const GESTURES = 'greet point shrug think laugh offer take no'.split(' '), MOODS = 'calm warm merry grumpy sly sad proud worried awe stern'.split(' '), FACES = 'wink frown surprise eyeroll smirk squint'.split(' ');
const KINDS = {
  mood: MOODS, act: GESTURES, face: FACES, look: 'you dog rock away down sky item work'.split(' '),
  shot: 'rock rock_dusk tower towerdoor boat shed chest goat rosemary pot key lamp cats easel shell pool waterline kiln quarry murex thyme fennel sabina chamomile cowrie westcliffs nest beacon cove flag dog tail you both keeper_eye keeper_chart stones caveboat ruins mosaic waterwheel spring'.split(' '),
  plate: 'legend sardine papergoat ferrer_table ferrer_boat signalfires gullthief oldrace'.split(' '),
  item: 'ball bes biscuit charm chart cowrie driftwood feather firesteel fish herbs hierbas hook jug key lantern line mussel necklace oar oil orange oranges pigments pot rosemary shell spyglass tess treasure wood'.split(' '),
  dog: 'tilt sit sniff wag lookaway proud hide leave yawn bark sneeze'.split(' '), you: [...GESTURES, ...FACES, ...MOODS]
}; KINDS.give = KINDS.take = KINDS.item;
const LASTING = ['shot', 'plate'], OWN = ['dog', 'tail', 'you', 'both', 'keeper_eye'];      // views of the people themselves
// rules of the cutting room (seconds)
const MIN = 1.2, ROW = 1.4, HEAD = .7, TAIL = .65, WORDS = 8, GEST = 1.45, SHARE = .62;
// lines that may begin with a view, because the player has just asked about exactly that, and lines that may end with one, because it is the point of the joke
const OPENS = { 'D.t2r': 'what happened to the oar', 'D.p1r': 'that smells amazing', 'D.b1r': 'what are you painting', 'S.keeperGlasses': 'the glasses are on the nose of the player' };
const ENDS = { 'S.rainTomeu': 'the dog is meant', 'D.p2r': 'the lantern is the reward, and she winks when everything is said' };

/* ---------- texts, voices and times, as the game sees them ---------- */
const { TXT, CUES, AFTER } = await words(GAME), { createVoices, lookup } = await load('voice.js');
globalThis.fetch = async f => { const p = path.join(GAME, f), there = fs.existsSync(p); return { ok: there, json: async () => JSON.parse(fs.readFileSync(p, 'utf8')) }; };
let lang = 'en'; const V = createVoices({ audio: { ctx: null }, lang: () => lang, settings: {} }); await V.ready; const index = JSON.parse(fs.readFileSync(path.join(GAME, 'assets/voice/index.json')));
const icons = new Set(fs.readdirSync(path.join(GAME, 'assets')).map(f => (/^icon_(\w+)\.webp$/.exec(f) || [])[1]).filter(Boolean)), SHOTS = fs.existsSync(path.join(GAME, 'gfx/shots.js')) ? (await load('gfx/shots.js')).SHOTS : null;
const PLACES = path.join(GAME, 'places'), OWNSHOTS = new Set(!fs.existsSync(PLACES) ? [] : fs.readdirSync(PLACES).flatMap(f => [...fs.readFileSync(path.join(PLACES, f), 'utf8').matchAll(/\bSHOTS\.(\w+) = /g)].map(m => m[1])));      // views that a place adds when it is built, see places/spring.js
const at = (l, k) => k.split('.').reduce((o, x) => o && o[x], TXT[l]), plain = s => s.replace(/<br\s*\/?>/g, ' ').replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim(), PAUSE = /[.!?…:]["”’»)]*$/, BREATH = /[,;–—]["”’»)]*$/;
// a text as it stands on the screen. Pepa's wish has two places where she adds what she has already got
const VARIANTS = { 'D.p2r': [{ r: '', f: '' }, { r: 'D.p2rose', f: '' }, { r: '', f: 'D.p2fish' }] }, NAMES = { you: 'Ferrer', dog: 'Happy' };
const shown = (l, k, v = {}, names = NAMES) => at(l, k).replace(/\{(\w+)\}/g, (_, x) => v[x] !== undefined ? v[x] && at(l, v[x]) : names[x] !== undefined ? names[x] : '{' + x + '}');
// without a recording: how somebody would read it aloud, the same as in beat.js
function pace(words, dur) { const w = []; let t = 0; for (const x of words) { w.push(t); t += .11 + x.length * .034 + (PAUSE.test(x) ? .34 : BREATH.test(x) ? .16 : 0); } const k = dur ? Math.max(.2, dur - .2) / t : .62; return { times: w.map(x => x * k), dur: dur || t * k }; }
function timesOf(l, key, html) {
  lang = l; const words = plain(html).split(' '); let who = null, sec = 0; for (const w in index[l]) { const e = lookup(index[l][w], html); if (e && e.length) { who = w; sec = e.reduce((n, r) => n + r[2], 0); break; } }
  const known = who && V.timing(who, html), p = pace(words, sec), ok = known && known.length === words.length; return { who, words, times: ok ? known : p.times, dur: sec || p.dur, exact: !!ok };
}
const wordAt = (text, s) => text.slice(0, text.indexOf(s)).split(' ').length - 1;
// from when to when: exactly the rules of beat.js
function script(C, T, text, l) {
  const i18 = l === 'es' ? 1 : 0, list = C.mood ? [{ kind: 'mood', name: C.mood, from: 0, to: T.dur, i: 0 }] : [];
  for (const c of C.cues || []) {
    const kind = Object.keys(KINDS).find(k => c[k] !== undefined), i = c.at ? wordAt(text, c.at[i18]) : 0, from = c.at ? T.times[i] : 0; let to = T.dur;
    if (LASTING.includes(kind)) { const u = c.until ? wordAt(text, c.until[i18]) : -1; if (u > i) to = T.times[u]; else if (!c.until) { let e = i; while (e < T.words.length - 1 && !PAUSE.test(T.words[e])) e++; to = e < T.words.length - 1 ? T.times[e + 1] : T.dur; } }
    list.push({ kind, name: c[kind], from, to, i, c });
  }
  return list.sort((a, b) => a.from - b.from);
}

/* ---------- which lines have to be there ---------- */
const SPOKEN = k => ['en', 'es'].every(l => Object.values(index[l]).some(ix => { const e = lookup(ix, shown(l, k, (VARIANTS[k] || [{}])[0])); return e && e.length; }));
const flat = (o, p = '') => Object.entries(o).flatMap(([k, v]) => typeof v === 'string' ? [p + k] : v && typeof v === 'object' && !Array.isArray(v) ? flat(v, p + k + '.') : []), ALL = flat(TXT.en);
const ASKED = 'D.t1 D.t2 D.t3 D.t5 D.t4 D.p1 D.p2 D.p3 D.p5 D.p4 D.b1 D.b2 D.b3 D.b4 DQ.pepaHelp DQ.pepaHerbs DQ.pepaCowrie DQ.pepaCowrieGive DQ.brunoPaint DQ.brunoGive DQ.brunoFish DQ.brunoFishDone DQ.tomeuCharm DQ.tomeuCharmGive DQ.tomeuFire DQ.tomeuRace DQ.tomeuHierbas DQ.tomeuWheel DQ.tomeuWheelLate DQ.tomeuSlate DQ.tomeuOranges DQ.pepaSpring DQ.pepaSpringSoon DQ.pepaSpringGive DQ.brunoMosaic DQ.brunoMosaicGive'.split(' ');
const NEED = [...ALL.filter(k => /^(D|DQ)\./.test(k) && SPOKEN(k)), ...ALL.filter(k => /^S\.(\w*(Tomeu|Pepa|Bruno)|(tomeu|pepa|bruno|keeper|riddle)\w*)$/.test(k) && (SPOKEN(k) || /^S\.keeper|^S\.riddle/.test(k)))].filter(k => !/^S\.riddleA|^D\.(p2rose|p2fish)$/.test(k));

/* ---------- the check ---------- */
let bad = 0, lines = 0, cues = 0; const fail = (k, s) => { bad++; console.log('  FAIL', k.padEnd(22), s); }, notes = [], uses = {}, note = (k, s) => notes.push('  ' + k.padEnd(24) + s), arg = n => { const i = process.argv.indexOf(n); return i < 0 ? null : process.argv[i + 1] || '.'; }, show = arg('--show');
for (const k of NEED) if (!CUES[k]) fail(k, 'has no entry'); for (const k of ASKED) if (!CUES[k]) fail(k, 'the player says this and has no entry');
for (const [key, C] of [...Object.entries(CUES)]) {
  if (['en', 'es'].some(l => typeof at(l, key) !== 'string')) { fail(key, 'there is no such text'); continue; } lines++;
  for (const x in C) if (!['mood', 'cues'].includes(x)) fail(key, `what is "${x}"?`); if (C.mood && !MOODS.includes(C.mood)) fail(key, `no mood "${C.mood}"`); if (ASKED.includes(key) && (C.cues || []).length > 1) fail(key, 'one gesture is enough when the player asks'); let sound = true;
  for (const c of C.cues || []) {
    cues++; const kinds = Object.keys(c).filter(x => x !== 'at' && x !== 'until'), kind = kinds[0]; if (kinds.length !== 1 || !KINDS[kind]) { fail(key, 'one thing for every note: ' + JSON.stringify(c)); sound = false; continue; }
    if (!KINDS[kind].includes(c[kind])) fail(key, `${kind} "${c[kind]}" does not exist`); if (['item', 'give', 'take'].includes(kind) && !icons.has(c[kind])) fail(key, `there is no picture icon_${c[kind]}.webp`); if (kind === 'shot' && SHOTS && !SHOTS[c.shot] && !OWNSHOTS.has(c.shot)) fail(key, `gfx/shots.js has no view "${c.shot}"`); if (c.until && !LASTING.includes(kind)) fail(key, 'only views and engravings have an end');
    for (const x of ['at', 'until']) if (c[x]) { if (!Array.isArray(c[x]) || c[x].length !== 2) { fail(key, `${x} needs two places, English and Spanish`); sound = false; continue; } c[x].forEach((s, j) => { const l = j ? 'es' : 'en'; if (/[{}<>]/.test(s)) { fail(key, `${l} "${s}": no names and no tags`); sound = false; } for (const v of VARIANTS[key] || [{}]) { const t = plain(shown(l, key, v, {})), n = t.split(s).length - 1, i = t.indexOf(s); if (n !== 1) { fail(key, `${l} "${s}" is there ${n} times`); sound = false; } else if (i && !/[\s“‘«¿¡("]$/.test(t.slice(0, i))) { fail(key, `${l} "${s}" begins in the middle of a word`); sound = false; } } }); }
    if (sound && c.at && c.until) for (const l of ['en', 'es']) { const t = plain(shown(l, key, {}, {})), j = l === 'es' ? 1 : 0; if (wordAt(t, c.until[j]) <= wordAt(t, c.at[j])) fail(key, `${l}: ends before it begins (${c.until[j]})`); }
  }
  if (!sound) continue; const speaks = {};
  for (const l of ['en', 'es']) for (const v of VARIANTS[key] || [{}]) {
    const html = shown(l, key, v), text = plain(html), T = timesOf(l, key, html), S = script(C, T, text, l), id = `${key} ${l}${v.r ? ' (has rosemary)' : v.f ? ' (has fish)' : ''}`, views = S.filter(c => LASTING.includes(c.kind)); speaks[l] = T.who;
    if (T.who && !T.exact) note(id, 'the times are only guessed, timing.json does not know this recording');
    views.forEach((c, i) => {
      const len = c.to - c.from, next = views[i + 1]; if (!v.r && !v.f) ((uses[c.kind + ' ' + c.name] ||= {})[key] ||= { from: c.c.at || ['(beginning)', '(principio)'], until: c.c.until || ['(end of the sentence)', ''] })[l] = +len.toFixed(1);
      if (len < MIN - .005) fail(id, `${c.name} stands only ${len.toFixed(2)} s`); if (next && next.from < c.to - .02) fail(id, `${next.name} begins before ${c.name} ends`); if (next && len < ROW && next.to - next.from < ROW) fail(id, `${c.name} and ${next.name} are both very short`); if (next && next.from - c.to > .02 && next.from - c.to < .9) fail(id, `only ${(next.from - c.to).toFixed(2)} s of face between ${c.name} and ${next.name}`);
      if (T.who && c.from < HEAD - .005 && !OPENS[key]) fail(id, `${c.name} comes after ${c.from.toFixed(2)} s, the beginning belongs to the face`); if (T.who && T.dur - c.to < TAIL && !ENDS[key]) fail(id, `after ${c.name} only ${(T.dur - c.to).toFixed(2)} s are left, the end belongs to the face`);
    });
    if (T.who) { const n = T.words.length, away = views.filter(c => !OWN.includes(c.name)).reduce((x, c) => x + c.to - c.from, 0); if (views.length > Math.max(1, Math.round(n / WORDS))) fail(id, `${views.length} views for ${n} words`); if (away / T.dur > SHARE) fail(id, `the people are only seen for ${(100 - away / T.dur * 100).toFixed(0)} % of the line`); }
    // two gestures of one person need time; what happens behind a view is not seen
    for (const [who, test] of [['the speaker', c => ['act', 'give', 'take'].includes(c.kind)], ['the player', c => c.kind === 'you' && GESTURES.includes(c.name) || ['give', 'take'].includes(c.kind)]]) { const g = S.filter(test); g.forEach((c, i) => { if (g[i + 1] && g[i + 1].from - c.from < GEST) fail(id, `${who}: ${c.name} and ${g[i + 1].name} are only ${(g[i + 1].from - c.from).toFixed(2)} s apart`); }); }
    for (const c of S) if (['act', 'face', 'look'].includes(c.kind)) { const o = views.find(w => w.from <= c.from + .01 && w.to > c.from + (c.kind === 'act' ? 1.1 : .7) && !(c.kind === 'act' && w.name === 'both')); if (o && !['look', 'mood'].includes(c.kind)) note(id, `${c.kind} ${c.name} is hidden behind ${o.name}`); }
    if (show && new RegExp(show).test(key)) strip(id, T, S);
  }
}
for (const [key, C] of Object.entries(AFTER)) { if (!CUES[key]) fail(key, 'AFTER: no such line'); if (!KINDS.shot.includes(C.shot)) fail(key, `AFTER: no view "${C.shot}"`); if (!(C.seconds >= MIN && C.seconds <= 3)) fail(key, 'AFTER: between 1.2 and 3 seconds'); if (C.dog && !KINDS.dog.includes(C.dog)) fail(key, `AFTER: dog "${C.dog}"`); }

/* ---------- to look at ---------- */
function strip(id, T, S) {
  console.log(`\n${id}  ${T.who || 'told'}  ${T.dur.toFixed(1)} s`); const by = new Map(); for (const c of S) (by.get(c.i) || by.set(c.i, []).get(c.i)).push(c); let out = '', view = null;
  T.words.forEach((w, i) => { if (view && T.times[i] >= view.to - .01) { if (!(by.get(i) || []).some(c => LASTING.includes(c.kind))) out += `\n   ${T.times[i].toFixed(1).padStart(5)}  [face]`; view = null; } for (const c of by.get(i) || []) if (LASTING.includes(c.kind)) { view = c; out += `\n   ${c.from.toFixed(1).padStart(5)}  [${c.kind === 'plate' ? 'ENGRAVING ' : ''}${c.name.toUpperCase()} ${(c.to - c.from).toFixed(1)} s]`; } const o = (by.get(i) || []).filter(c => !LASTING.includes(c.kind)); if (o.length) out += ` <${o.map(c => c.kind + ' ' + c.name).join(', ')}>`; out += ' ' + w; }); console.log(out.replace(/^\n/, ''));
}
if (process.argv.includes('--table')) for (const k of [...KINDS.shot.map(x => 'shot ' + x), ...KINDS.plate.map(x => 'plate ' + x)]) console.log(`${k}: ${uses[k] ? Object.entries(uses[k]).map(([l, u]) => `${l} (${u.from[0]} … ${u.until[0]}: ${u.en} s, Spanish ${u.es} s)`).join('; ') : '-'}`);
if (process.argv.includes('--json')) console.log(JSON.stringify(uses)); if (process.argv.includes('--notes')) console.log([...new Set(notes)].join('\n'));
const unused = [...KINDS.shot.filter(x => !uses['shot ' + x] && !Object.values(AFTER).some(a => a.shot === x)), ...KINDS.plate.filter(x => !uses['plate ' + x])];
console.log(`${bad ? 'FAILED' : 'PASSED'} cues: ${lines} lines, ${cues} notes, ${Object.values(uses).reduce((n, u) => n + Object.keys(u).length, 0)} views and engravings, ${bad} faults, ${new Set(notes).size} remarks (--notes)${unused.length ? '; never seen: ' + unused.join(', ') : ''}`); process.exitCode = bad ? 1 : 0;
