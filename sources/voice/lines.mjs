// lines.mjs : what the people of the island say, and how. Reads the texts of the game and writes lines.json for make.py. "node lines.mjs list" also prints every line.
// One entry = one text on the screen: { L: language, w: person, key, tpl: text as it stands in story.js, quoted: only the quotations in it are spoken, say: [spoken forms], have: [recording in the game or null, for each form] }.
// A spoken form is a list of parts; a number between them is a pause in seconds. A text with the dog's name has two forms: one for a dog called Happy, one for every other name.
import fs from 'node:fs'; import { words } from '../../tools/words.mjs';
export const V = process.env.VOICE_DIR || '/tmp/vedra/voice', GAME = process.env.GAME || '/tmp/vedra/game', DIR = (process.env.VOICE_FILES || GAME + '/assets/voice').replace(/\/*$/, '/');
export const texts = async (game = GAME) => (await words(game)).TXT;
const at = (TXT, L, p) => p.split('.').reduce((o, k) => o && o[k], TXT[L]);
// these two have to be the same as in game/voice.js
export const tidy = s => s.replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').replace(/\s+([,.!?…])/g, '$1').trim();
export const hash = s => { let h = 0x811c9dc5; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; } return h.toString(16).padStart(8, '0'); };

const clean = s => s.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').replace(/ ([,.!?…:;])/g, '$1').trim();
// how a sentence is given to the voice: no quotation marks, "AND" / "Y" in capitals are ordinary words, a cut quotation ends with a full stop
const spoken = s => clean(s).replace(/[“”«»]/g, '').replace(/\bAND\b/g, 'and').replace(/ Y /g, ' y ').replace(/\?… /g, '? … ').replace(/,$/, '.').replace(/([^.!?…,])$/, '$1.');
// everything in quotation marks: only that is spoken when a text also tells what happens
const quotes = s => [...s.matchAll(/[“«]([^”»]+)[”»]/g)].map(m => m[1].trim());

// Who says which text. A new spoken text has to be added here; check.mjs finds the ones that were forgotten
export const WHO = {
  tomeu: 'S.tomeuBiscuit S.tomeuDrift S.galaTomeu S.rainTomeu S.stormTomeu S.mistTomeu S.nightTomeu S.caveTomeuLit S.caveTomeuDark S.depart S.enterCave D.tHi D.t1r D.t2r D.t3r D.t5r D.t4r D.tOarGiven D.tLampGiven D.tBoth T.go T.gust T.gust2 T.rocks T.hit T.hit2 T.dolphins T.half T.close DQ.tomeuCharmR DQ.tomeuCharmGiveR DQ.tomeuFireR DQ.tomeuRaceR DQ.tomeuHierbasR DQ.tomeuWheelR DQ.tomeuWheelLateR DQ.tomeuSlateR DQ.tomeuOrangesR DQ.tomeuOrangesMore DQ.tomeuOrangesEarly QS.raceFail',
  pepa: 'S.pepaMussel S.pepaBiscuit S.pepaDrift S.galaPepa S.rainPepa S.stormPepa S.nightPepa S.jarTake S.lampTake S.keyTakeEarly S.keyTake D.pHi D.p1r D.p2r D.p2have D.p3r D.p5r D.p5free D.p4r D.pRose D.pFish D.pBoth DQ.pepaHelpR DQ.pepaHerbsR DQ.pepaCowrieR DQ.pepaCowrieGiveR DQ.pepaSpringR DQ.pepaSpringSoonR DQ.pepaSpringGiveR DQ.pepaSpringDone',
  bruno: 'S.brunoShell S.brunoBiscuit S.brunoFish S.galaBruno S.rainBruno S.stormBruno S.mistBruno S.easelTake D.bHi D.b1r D.b2r D.b2have D.b3r D.b4r DQ.brunoPaintR DQ.brunoGiveR DQ.brunoFishR DQ.brunoFishDoneR DQ.brunoMosaicR DQ.brunoMosaicGiveR DQ.brunoMosaicAgain',
  keeper: 'S.keeperTalk S.keeperGlasses S.riddleQ S.riddleR1 S.riddleR2 S.riddleR3'
};
// texts with somebody else's words around the quotation: speak the quotation only
const QUOTED = new Set('S.depart S.enterCave S.keyTakeEarly S.keyTake S.easelTake S.keeperTalk S.keeperGlasses S.riddleQ S.riddleR1 S.riddleR2 S.riddleR3'.split(' '));
// pause between two quotations, .5 if nothing is said here
const PAUSE = { 'S.enterCave': .55, 'S.keeperTalk': .75, 'S.keeperGlasses': .75, 'S.riddleR2': .75 };

// the typed name of the player is never spoken: the sentence has to stand without it
const noYou = s => s.replace(/, \{you\}(?=[.!?,])/g, '').replace(/\{you\}, /g, '');
const DOG = { en: 'Your dog', es: 'Tu perro' };
function dogForms(s, L) {
  if (!s.includes('{dog}')) return [s];
  const other = s.replace(/, \{dog\}(?=[.!?,])/g, '').replace(/\{dog\}/g, (m, i) => /[.!?…]\s*$/.test(s.slice(0, i)) || !i ? DOG[L] : DOG[L].toLowerCase());
  return [s.replace(/\{dog\}/g, 'Happy'), other];
}

// the race: "Time: 47" + "point 3 seconds." + medal, three recordings in a row
const RACE = { from: 15, to: 75, n: { en: n => `Time: ${n},`, es: n => `Tiempo: ${n},` }, d: { en: d => `point ${d} seconds.`, es: d => `coma ${d} segundos.` }, m: { en: ['Gold medal!', 'Silver medal!', 'Bronze medal!'], es: ['¡Medalla de oro!', '¡Medalla de plata!', '¡Medalla de bronce!'] } };
export const MEDALS = { en: ['Gold medal!', 'Silver medal!', 'Bronze medal!'], es: ['¡Medalla de Oro!', '¡Medalla de Plata!', '¡Medalla de Bronce!'] };      // as they are written on the screen

export function build(TXT) {
  const out = [];
  for (const L of ['en', 'es']) for (const w in WHO) for (const key of WHO[w].split(' ')) {
    const tpl = at(TXT, L, key); if (typeof tpl !== 'string') { console.log('NO TEXT', L, key); continue; }
    if (key === 'D.p2r') {      // Pepa's order: nothing brought yet, rosemary there, fish there
      const r = at(TXT, L, 'D.p2rose'), f = at(TXT, L, 'D.p2fish'), say = x => clean(x).replace(/ \(([^)]+)\)/g, ', $1,').replace(/,,/g, ',');
      for (const [k, a, b] of [['', '', ''], ['+rose', r, ''], ['+fish', '', f]]) { const t = tpl.replace('{r}', a).replace('{f}', b); out.push({ L, w, key: key + k, tpl: t, say: [[spoken(say(t))]] }); }
      continue;
    }
    if (QUOTED.has(key)) { const q = quotes(tpl), p = []; q.forEach((x, i) => { if (i) p.push(PAUSE[key] || .5); p.push(spoken(noYou(x))); }); out.push({ L, w, key, tpl, quoted: true, say: [p] }); continue; }
    out.push({ L, w, key, tpl, say: dogForms(noYou(clean(tpl)), L).map(x => [spoken(x)]) });
  }
  for (const L of ['en', 'es']) {
    for (let n = RACE.from; n <= RACE.to; n++) out.push({ L, w: 'tomeu', key: 'race.n' + n, part: 'n' + n, say: [[RACE.n[L](n)]] });
    for (let d = 0; d < 10; d++) out.push({ L, w: 'tomeu', key: 'race.d' + d, part: 'd' + d, say: [[RACE.d[L](d)]] });
    RACE.m[L].forEach((x, i) => out.push({ L, w: 'tomeu', key: 'race.m' + i, part: 'm' + i, say: [[x]] }));
  }
  return out;
}

// Recordings that are in the game already can stay as long as the text on the screen is the same. have = [first byte, bytes, seconds] in <language>_<person>.mp3
export function inGame(lines, dir = DIR) {
  const index = fs.existsSync(dir + 'index.json') ? JSON.parse(fs.readFileSync(dir + 'index.json')) : {};
  for (const x of lines) {
    const P = (index[x.L] || {})[x.w] || {}, I = P.i || {}, race = (P.p || [])[0] || [];
    const find = i => {
      if (x.part) { const n = x.part.slice(1); return { n: (race[1] || {})[n], d: (race[2] || {})[n], m: I[hash(MEDALS[x.L][n] || '')] }[x.part[0]]; }
      if (!/\{(dog|you)\}/.test(x.tpl)) return I[hash(tidy(x.tpl))];
      const n = (P.n || []).find(n => n[0] === tidy(x.tpl)); return n && n[1 + i];
    };
    x.have = x.say.map((_, i) => find(i) || null);
  }
  return lines;
}

if ((process.argv[1] || '').endsWith('lines.mjs')) {
  const lines = inGame(build(await texts())); fs.writeFileSync(V + '/lines.json', JSON.stringify(lines, null, 1));
  const all = lines.flatMap(x => x.say.map((s, i) => [x, s, i])), todo = all.filter(([x, , i]) => !x.have[i]);
  console.log(lines.length, 'texts,', all.length, 'recordings,', todo.length, 'of them are not in the game yet' + (todo.length ? ': ' + todo.slice(0, 40).map(([x, , i]) => `${x.L}_${x.w}_${x.key}~${i}`).join(' ') + (todo.length > 40 ? ' ...' : '') : ''));
  if (process.argv[2] === 'list') for (const x of lines) if (!x.part) console.log(x.L, x.w, x.key, x.say.map(s => JSON.stringify(s.join(' | '))).join('  //  '));
}
