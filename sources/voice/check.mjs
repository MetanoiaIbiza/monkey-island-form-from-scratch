// check.mjs [game folder] : every line that a person can say, in both languages, with the dog's name "Happy" and with other names, is looked up exactly as the game does it.
// The last line has to say "without a recording: 0". It reads the program too and complains about places where somebody says a text that is not in the list below.
//   node check.mjs                                     the voice files in the game
//   VOICE=/tmp/vedra/voice/tmp/pack/ node check.mjs     the ones pack.mjs has just made
import fs from 'node:fs'; import path from 'node:path'; import { pathToFileURL } from 'node:url'; import { words } from '../../tools/words.mjs';
const GAME = path.resolve(process.argv.slice(2).find(a => !a.startsWith('-')) || process.env.GAME || '/tmp/vedra/game'), VOICE = (process.env.VOICE || GAME + '/assets/voice').replace(/\/*$/, '/');
const load = f => import(pathToFileURL(GAME + '/' + f)), { TXT } = await words(GAME), { lookup, behindLabel } = await load('voice.js');
const src = f => fs.existsSync(GAME + '/' + f) ? fs.readFileSync(GAME + '/' + f, 'utf8') : '', index = JSON.parse(fs.readFileSync(VOICE + 'index.json'));
const at = (L, p) => p.split('.').reduce((o, k) => o && o[k], TXT[L]), esc = s => String(s).replace(/[&<>"'`]/g, c => `&#${c.charCodeAt(0)};`);
const NAMES = [['Ferrer', 'Happy'], ['', ''], ['Ana', 'Bobby'], ['Zoë <3', 'Mr. O’Neil & "Co" (2)'], ['María José', 'happy'], ['$&', '\\1 {you}']];
const fill = (v, vars, [you, dog]) => v.replace(/\{(\w+)\}/g, (_, k) => vars && vars[k] != null ? vars[k] : k === 'you' ? esc(you || 'Ferrer') : k === 'dog' ? esc(dog || 'Happy') : '');

/* 1. what the program says, by person */
const main = src('main.js'), places = fs.existsSync(GAME + '/places') ? fs.readdirSync(GAME + '/places').filter(f => f.endsWith('.js')).map(f => 'places/' + f) : [], quests = [src('quests.js'), ...places.map(src)].join('\n'), moods = src('moods.js'), crossing = src('gfx/crossing.js'), say = { tomeu: new Set(), pepa: new Set(), bruno: new Set(), keeper: new Set() }, who = { Tomeu: 'tomeu', Pepa: 'pepa', Bruno: 'bruno' };
const keys = s => [...s.matchAll(/t\('((?:S|D|DQ|QS|T)\.\w+)'/g)].map(m => m[1]);
// the text between the brackets of a call, however deep it goes
const call = (s, i) => { let d = 0, j = i; for (; j < s.length; j++) { if (s[j] === '(') d++; else if (s[j] === ')' && !--d) break; } return s.slice(i + 1, j); };
for (const m of main.matchAll(/\bsay\((?='(Tomeu|Pepa|Bruno)')/g)) keys(call(main, m.index + 3)).forEach(k => say[who[m[1]]].add(k));
for (const m of main.matchAll(/\bsay\((?=KEEPER\(\))/g)) keys(call(main, m.index + 3)).forEach(k => say.keeper.add(k));
for (const m of main.matchAll(/VOICE\.speak\('(\w+)', t\('([\w.]+)'\)/g)) say[m[1]].add(m[2]);
for (const m of main.matchAll(/const L = \[([^;]+?)\], card/g)) [...m[1].matchAll(/'(S\.\w+)'/g)].forEach(k => say.keeper.add(k[1]));      // the Keeper's cards one after the other
for (const m of main.matchAll(/dialog\(t\('D\.(talk\w+|keeperAsks)'\)/g)) { const w = { talkTomeu: 'tomeu', talkPepa: 'pepa', talkBruno: 'bruno', keeperAsks: 'keeper' }[m[1]], c = call(main, m.index + 6), q = c.slice(c.lastIndexOf(']')); keys(q).forEach(k => say[w].add(k)); }
for (const k of ['Tomeu', 'Pepa', 'Bruno']) { if (at('en', 'D.' + k[0].toLowerCase() + 'Hi')) say[who[k]].add('D.' + k[0].toLowerCase() + 'Hi'); if (at('en', 'S.gala' + k)) say[who[k]].add('S.gala' + k); }
for (const w of ['clear', 'windy', 'mist', 'rain', 'storm', 'after', 'night']) for (const k in who) if (at('en', 'S.' + w + k)) say[who[k]].add('S.' + w + k);
for (const m of quests.matchAll(/ask\('\w+', ([^,]*'\w+'), '(Tomeu|Pepa|Bruno)'\)/g)) for (const k of m[1].matchAll(/'(\w+)'/g)) say[who[m[2]]].add(`DQ.${k[1]}R`);      // ask('wheel', turns ? 'tomeuWheelLate' : 'tomeuWheel', 'Tomeu') has two of them
for (const m of quests.matchAll(/say\('(Tomeu|Pepa|Bruno)', '((?:DQ|QS|S|D)\.\w+)'/g)) say[who[m[1]]].add(m[2]);
for (const m of crossing.matchAll(/\bline\(([^()]*)\)/g)) for (const q of m[1].matchAll(/'(\w+)'/g)) if (at('en', 'T.' + q[1])) say.tomeu.add('T.' + q[1]);      // his words on the way over; the other texts there are hints
const TRIP = 'go gust gust2 rocks hit hit2 dolphins half close'.split(' '); for (const k of TRIP) say.tomeu.add('T.' + k);      // Tomeu's words on the way over
const known = new Set(['QS.raceMedal', ...Object.values(say).flatMap(s => [...s])]); for (const k of ['D.p2rose', 'D.p2fish']) say.pepa.delete(k);      // two asides inside D.p2r, looked up together with it

/* 2. every text as it appears on the screen */
const NOTHING = { 'S.keeperHappy': 'told, not spoken' }, lines = []; let gone = 0;
for (const L of ['en', 'es']) for (const w in say) for (const k of [...say[w]].sort()) { if (typeof at(L, k) !== 'string') { gone++; console.log('NO TEXT', L, k); continue; } for (const n of NAMES) {
  if (k === 'QS.raceDone') {
    const md = TXT[L].QU.medals; for (let t = 150; t <= 750; t++) { const s = (t / 10).toFixed(1), m = [38, 48, 62].findIndex(x => t / 10 <= x), done = m2 => fill(at(L, k), { s, m: m2 }, n); lines.push([L, w, k + ' ' + s, n, m < 0 ? done(at(L, 'QS.raceFail')) : `${done(fill(at(L, 'QS.raceMedal'), { m: md[m] }, n))}<br><br>${fill(at(L, 'Q.race.end'), null, n)}`, 3]); }
  } else if (k === 'D.p2r') { for (const [r, f] of [['', ''], [at(L, 'D.p2rose'), ''], ['', at(L, 'D.p2fish')]]) lines.push([L, w, k + (r ? '+rose' : '') + (f ? '+fish' : ''), n, fill(at(L, k), { r, f }, n), 1]); }
  else lines.push([L, w, k, n, fill(at(L, k), null, n), 1]);
} }
const miss = new Map(), used = new Map(); let looked = 0, silent = 0;
for (const [L, w, k, n, txt, parts] of lines) {
  if (NOTHING[k] !== undefined) { silent++; continue; } looked++; const P = index[L][w], l = lookup(P, txt), id = `${L} ${w} ${k}`; if (!l || l.length !== parts || l.some(x => !(x[2] > 0))) { miss.set(id, `${n[1] || 'Happy'}: ${txt.slice(0, 90)}`); continue; }
  for (const x of l) { const u = `${L} ${w} ${x[0]}`; (used.get(u) || used.set(u, new Set()).get(u)).add(k); }
}
/* 3. one recording may only serve one text; every piece of a file is really there */
let bad = 0; for (const [u, s] of used) if (s.size > 1 && ![...s].every(k => k.startsWith('QS.race'))) { bad++; console.log('SAME RECORDING FOR', u, [...s].join(', ')); }
let size = fs.statSync(VOICE + 'index.json').size, un = 0, count = 0; for (const L of ['en', 'es']) for (const w in say) { const P = index[L][w], file = fs.readFileSync(`${VOICE}${L}_${w}.mp3`), b = new Uint8Array(behindLabel(file.buffer.slice(file.byteOffset, file.byteOffset + file.length))); size += file.length; const all = new Map([...Object.values(P.i), ...(P.n || []).flatMap(n => n.slice(1)), ...(P.p || []).flatMap(p => p.slice(1).flatMap(x => Object.values(x)))].map(r => [r[0], r])); let end = 0;
  for (const [o, n, d] of [...all.values()].sort((x, y) => x[0] - y[0])) { if (o !== end || o + n > b.length || b[o] !== 0xff || (b[o + 1] & 0xe0) !== 0xe0 || !(d > .15)) { bad++; console.log('BROKEN PIECE', L, w, o); } end = o + n; count++; if (!used.has(`${L} ${w} ${o}`)) { un++; if (process.argv.includes('--unused')) console.log('never used', L, w, o); } } if (end !== b.length) { bad++; console.log('LENGTH', L, w, end, b.length); } }
/* 4. places where somebody speaks that this list does not know */
let odd = 0; for (const [f, s] of [['main.js', main], ['quests.js or places/', quests], ['moods.js', moods], ['gfx/crossing.js', src('gfx/crossing.js')]]) for (const m of s.matchAll(/(?:host|G|VOICE|api)\.(?:say|speak)\(\s*'(\w+)'\s*,\s*([^)]{0,80})/g)) { const k = [...m[2].matchAll(/'((?:S|D|DQ|QS|T)\.\w+)'/g)].map(x => x[1]).filter(x => !known.has(x)); if (k.length) { odd++; console.log('NOT IN THE LIST', f, k.join(', ')); } }

console.log(Object.entries(say).map(([w, s]) => `${w} ${s.size}`).join(', '), 'texts;', looked, 'looked up with', NAMES.length, 'pairs of names in two languages,', silent, 'only told, not spoken;', count, 'recordings,', un, 'never used;', (size / 1e6).toFixed(2), 'MB');
{ let race = 0; for (const [k, v] of miss) if (!k.includes('raceDone') || race++ < 2) console.log('NO RECORDING', k, '|', v); if (race > 2) console.log('... and', race - 2, 'more times of the race'); } console.log('without a recording:', miss.size, bad ? 'PROBLEMS ' + bad : '', odd ? 'UNKNOWN ' + odd : '', gone ? 'NO TEXT ' + gone : ''); process.exit(miss.size || bad || odd || gone ? 1 : 0);
