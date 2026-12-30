// pack.mjs : puts all recordings into one mp3 per language and person plus index.json. New ones come from tmp/out (made by make.py), all others are cut out of the files that are in the game.
//   node pack.mjs                                          result in tmp/pack, the game stays as it is
//   OUT=/tmp/vedra/game/assets/voice node pack.mjs         the same into the game
// Nothing is written as long as a recording is missing (--part: write anyway).
// timing.json (when is which word spoken) goes by the first byte of a recording. What is known about the old recordings is taken along to their new places; timing.py adds the new ones.
import fs from 'node:fs'; import path from 'node:path'; import { execFileSync } from 'node:child_process'; import { V, DIR, MEDALS, texts, build, inGame, tidy, hash } from './lines.mjs';
const OUT = process.env.OUT || V + '/tmp/pack', lines = inGame(build(await texts())), part = process.argv.includes('--part'), read = f => fs.readFileSync(f), json = f => fs.existsSync(f) ? JSON.parse(read(f)) : {};
const made = json(V + '/tmp/made.json'), same = (a, b) => JSON.stringify(a) === JSON.stringify(b); fs.mkdirSync(V + '/tmp/mp3', { recursive: true }); fs.mkdirSync(OUT, { recursive: true });
// .npy (32 bit float) to a small mp3, kept in tmp/mp3 until the recording changes. To listen to the new lines: open these
const sound = f => { const b = read(V + '/tmp/out/' + f); return b.subarray(10 + b.readUInt16LE(8)); }, seconds = f => sound(f).length / 4 / 24000;
function mp3(f) {
  const to = V + '/tmp/mp3/' + f.replace('.npy', '.mp3'); if (!fs.existsSync(to)) execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'f32le', '-ar', '24000', '-ac', '1', '-i', '-', '-c:a', 'libmp3lame', '-q:a', '5', '-id3v2_version', '0', '-map_metadata', '-1', '-fflags', '+bitexact', '-flags:a', '+bitexact', to], { input: sound(f) });
  return read(to);
}
// a label (ID3) in front of a file does not count
const skip = b => { let a = 0; while (b.toString('latin1', a, a + 3) === 'ID3') a += 10 + ((b[a + 6] & 127) << 21 | (b[a + 7] & 127) << 14 | (b[a + 8] & 127) << 7 | b[a + 9] & 127); return b.subarray(a); }, old = {};
const index = {}, files = {}, miss = [], pieces = [], clocks = json(DIR + 'timing.json'), times = {}; let total = 0, count = 0, fresh = 0;
for (const L of ['en', 'es']) for (const w of ['tomeu', 'pepa', 'bruno', 'keeper']) {
  const who = L + '_' + w, P = { i: {}, n: [], p: [] }, bytes = [], known = new Map(), race = {}; let at = 0;
  const put = (id, buf, sec) => { if (!known.has(id)) { known.set(id, [at, buf.length, Math.round(sec * 100) / 100]); bytes.push(buf); at += buf.length; count++; } return known.get(id); };
  const rec = (x, i) => {
    const m = made[`${who}_${x.key}~${i}`]; if (m && same(m.say, x.say[i])) { fresh++; return put(m.file, mp3(m.file), seconds(m.file)); }
    if (!x.have[i]) { miss.push(`${who}_${x.key}~${i}`); return null; }
    const [o, n, sec] = x.have[i]; old[who] ||= skip(read(DIR + who + '.mp3')); const r = put('at ' + o, old[who].subarray(o, o + n), sec), c = clocks[L]?.[w]?.[o]; if (c) ((times[L] ||= {})[w] ||= {})[r[0]] = c; return r;
  };
  for (const x of lines) if (x.L === L && x.w === w) {
    const isNew = x.say.map((s, i) => { const m = made[`${who}_${x.key}~${i}`]; return !!m && same(m.say, s); }), k = x.say.map((_, i) => rec(x, i)); if (k.includes(null)) continue;
    k.forEach((r, i) => pieces.push({ L, w, key: x.key, i, new: isNew[i], at: r, say: x.say[i] }));
    if (x.part) race[x.part] = k[0]; else if (/\{(dog|you)\}/.test(x.tpl)) P.n.push([tidy(x.tpl), ...k]); else P.i[hash(tidy(x.tpl))] = k[0];
  }
  if (Object.keys(race).length) {      // "Time: 47.3 s. Silver medal!" : number, decimal, then the rest by its own text
    const N = {}, D = {}; for (const k in race) if (k[0] === 'n') N[k.slice(1)] = race[k]; else if (k[0] === 'd') D[k.slice(1)] = race[k];
    P.p.push([{ en: '^Time: (\\d+)\\.(\\d) s\\. ', es: '^Tiempo: (\\d+)\\.(\\d) s\\. ' }[L], N, D]); MEDALS[L].forEach((s, i) => { if (race['m' + i]) P.i[hash(s)] = race['m' + i]; });
  }
  for (const k of ['n', 'p']) if (!P[k].length) delete P[k];
  (index[L] ||= {})[w] = P; files[who + '.mp3'] = Buffer.concat(bytes); total += at;
}
files['index.json'] = Buffer.from(JSON.stringify(index)); if (clocks.en) files['timing.json'] = Buffer.from(JSON.stringify(times)); total += files['index.json'].length + (files['timing.json'] || '').length;
console.log(count, 'recordings,', fresh, 'of them new,', (total / 1e6).toFixed(2), 'MB, missing', miss.length, miss.slice(0, 40).join(' '), miss.length > 40 ? '...' : ''); if (miss.length && !part) { console.log('nothing written: run make.py first'); process.exit(1); }
// in one step: first everything next to the old files, then all names at once
for (const f in files) fs.writeFileSync(path.join(OUT, '.new_' + f), files[f]); for (const f in files) fs.renameSync(path.join(OUT, '.new_' + f), path.join(OUT, f));
fs.writeFileSync(V + '/tmp/pieces.json', JSON.stringify({ OUT, pieces })); console.log('written to', OUT); if (fresh) console.log('now run timing.py: the new recordings have no times yet');
