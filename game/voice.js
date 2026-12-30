// Spoken lines. Every character has one file per language holding all sentences one after the other; an index knows where each
// begins and which text on the screen it belongs to. The sound that is playing moves the speaker's mouth. timing.json knows when which word is heard
// and what the lips do meanwhile (made by sources/voice/timing.py); without this file everything else works all the same.
const tidy = s => s.replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').replace(/\s+([,.!?…])/g, '$1').trim(), bare = s => tidy(s.replace(/\([^)]*\)/g, ''));
const hash = s => { let h = 0x811c9dc5; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; } return h.toString(16).padStart(8, '0'); };
// a text with typed names in it: everything around {you} and {dog} has to be the same, the names may be anything
const named = t => { const seen = {}; return new RegExp('^' + t.split(/\{(\w+)\}/).map((p, i) => i % 2 ? (seen[p] ? `\\k<${p}>` : (seen[p] = `(?<${p}>.+?)`)) : p.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('') + '$'); };
// the words of a text as they stand on the screen, dashes and quotation marks belong to their word. A line break parts two words, other tags do not
export const words = txt => txt.replace(/<br\s*\/?>/g, ' ').replace(/<[^>]+>/g, '').split(/\s+/).filter(Boolean);
/* index, for each language and character (a recording is [first byte, bytes, seconds]): i {hash of the text: recording}, n [text with names, recording for a dog called Happy, recording for every other dog],
   p [pattern, {what stands in its first bracket: recording}, {second bracket: recording}]: parts spoken in a row, then comes the rest of the text */
function find(P, txt) {
  for (const s of [tidy(txt), bare(txt)]) {
    const r = P.i[hash(s)]; if (r) return [r];
    for (const n of P.n || []) { const m = s.match(n.re ||= named(n[0])); if (m) return Object.assign([!n[2] || /^happy$/i.test(m.groups.dog || '') ? n[1] : n[2]], { names: m.groups }); }
    for (const p of P.p || []) { const m = s.match(p.re ||= new RegExp(p[0])); const rest = m && find(P, s.slice(m[0].length)); if (rest) return [...p.slice(1).map((part, i) => part[m[i + 1]]), ...rest].filter(Boolean); }
  }
  return null;
}
export const lookup = (P, txt) => P ? find(P, txt) || find(P, txt.split('<br><br>')[0]) : null;
// the index counts from the first sound on; a host may put a label (ID3) with its own data in front of a sound file
export function behindLabel(buf) { for (let v = new Uint8Array(buf, 0, Math.min(10, buf.byteLength)); v.length === 10 && v[0] === 73 && v[1] === 68 && v[2] === 51; v = new Uint8Array(buf, 0, Math.min(10, buf.byteLength))) buf = buf.slice(10 + ((v[6] & 127) << 21 | (v[7] & 127) << 14 | (v[8] & 127) << 7 | v[9] & 127)); return buf; }

const STEP = .04;      // seconds from one letter of the mouth to the next, as in timing.py
export function createVoices({ audio, lang, settings, base = 'assets/voice/' }) {
  let index = null, clocks = null, cur = null, wait = null, an = null, data = null, lvl = 0, wide = 0, tok = 0, ahead = 0; const packs = new Map(), failed = new Map();
  const get = f => fetch(base + f, { cache: 'no-cache' }).then(r => r.ok ? r.json() : null).catch(() => null), ready = Promise.all([get('index.json').then(j => { index = j; }), get('timing.json').then(j => { clocks = j; })]);
  const book = who => index && index[lang()] && index[lang()][who], entry = (who, txt) => { const l = lookup(book(who), txt); return l && l.length ? l : null; };
  // A sound file is as long as the index says. If not, the browser still holds the one of an older version, with other sentences at these places: then it is fetched anew
  const end = x => !x || typeof x !== 'object' ? 0 : typeof x[0] === 'number' ? x[0] + x[1] : Math.max(0, ...Object.values(x).map(end));
  const load = (k, size, cache) => fetch(base + k + '.mp3', { cache }).then(r => { if (!r.ok) throw new Error('voice ' + r.status); return r.arrayBuffer(); }).then(behindLabel).then(b => cache === 'reload' || Math.abs(b.byteLength - size) < 200 ? b : load(k, size, 'reload'));
  const pack = who => { const k = lang() + '_' + who; if (!packs.has(k)) packs.set(k, load(k, end(book(who)), 'default').catch(e => { packs.delete(k); failed.set(k, performance.now()); throw e; })); return packs.get(k); };
  // several recordings in a row become one sound
  function join(c, bufs) { if (bufs.length < 2) return bufs[0]; const out = c.createBuffer(1, bufs.reduce((n, b) => n + b.length, 0), bufs[0].sampleRate); let at = 0; for (const b of bufs) { out.copyToChannel(b.getChannelData(0), 0, at); at += b.length; } return out; }
  /* timing.json, for each language, person and first byte of a recording: w start of every word on the screen in hundredths of a second, m the mouth (one letter every 40 ms: . closed, m pressed, f teeth on the lip,
     a e i o u; capital letter = stressed), n which of the words are typed names. e: the recordings of the text, long: how long they are and how late they begin, as soon as that is known.
     Gives { words: start of every word in seconds, mouth: [[start, letters]] }, or null if the file is missing or older than the recordings */
  function clock(who, txt, e, long) {
    const T = clocks && clocks[lang()] && clocks[lang()][who], P = book(who); if (!T || !e) return null; const all = words(txt), out = [], mouth = []; let at = 0;
    for (let i = 0; i < e.length; i++) {
      const x = T[e[i][0]], [sec, late] = long ? long[i] : [e[i][2], 0]; if (!x || Math.abs(x.m.length * STEP - e[i][2]) > .1) return null; mouth.push([at + late, x.m]);
      x.w.forEach((w, j) => { let n = 1; for (const k in x.n) if (x.n[k].includes(j) && e.names && e.names[k]) n = words(e.names[k]).length || 1; while (n--) out.push(at + late + w / 100); }); at += sec;      // a name of two words takes two places
    }
    if (out.length < all.length && !find(P, txt) && out.length === words(txt.split('<br><br>')[0]).length) while (out.length < all.length) out.push(at);      // what comes after an empty line is not spoken
    return out.length === all.length ? { words: out, mouth } : null;
  }
  // Some browsers leave the silence in the sound that belongs to the mp3 format. Such a sound is too long, and everything in it is heard later: measured at the first word
  function late(b, sec, first) { if (b.duration - sec < .02) return 0; const d = b.getChannelData(0); let top = 0, i = 0; for (const v of d) if (Math.abs(v) > top) top = Math.abs(v); while (i < d.length && Math.abs(d[i]) < top * .03) i++; return Math.max(0, Math.min(.12, i / b.sampleRate - first)); }
  // seconds since the running recording began to be heard. The clock of the sound moves in jumps on some phones: in between the clock of the page goes on. If the sound itself comes to a halt for a moment, this time waits for it; it never runs back
  function heard() { const p = performance.now() / 1000, c = audio.ctx, d = c.currentTime - p; if (d > ahead || ahead - d > .1) ahead = d; return cur.at = Math.max(cur.at || 0, p + ahead - cur.t - (c.outputLatency || c.baseLatency || 0)); }
  function stop() { tok++; wait = null; if (cur) { try { cur.src.stop(); } catch (e) {} cur = null; } if (audio.duck) audio.duck(1); }
  return {
    ready, stop, has: (who, txt) => !!entry(who, txt), get who() { return cur ? cur.who : wait; },
    // loads the sentences of somebody who is near
    warm(who) { if (settings.voices !== false && settings.sound !== false && !packs.has(lang() + '_' + who) && performance.now() - (failed.get(lang() + '_' + who) ?? -1e5) > 1e4 && book(who)) pack(who).catch(() => {}); },
    // returns how long the sentence takes; the sound follows as soon as its file is there
    speak(who, txt, { cave = false } = {}) {
      if (cave && who === 'tomeu') this.warm('keeper');      // whoever goes ashore in the cave meets the Keeper next
      stop(); const e = settings.voices === false || settings.sound === false ? null : entry(who, txt), c = audio.ctx; if (!e || !c) return 0; const my = tok; wait = who;
      pack(who).then(b => Promise.all(e.map(([off, len]) => c.decodeAudioData(b.slice(off, off + len))))).then(bufs => { if (my !== tok) return; wait = null; const s = c.createBufferSource(), T = clocks && clocks[lang()] && clocks[lang()][who] || {}, long = bufs.map((b, i) => [b.duration, T[e[i][0]] ? late(b, e[i][2], T[e[i][0]].w[0] / 100) : 0]); s.buffer = join(c, bufs); if (!an) { an = c.createAnalyser(); an.fftSize = 1024; an.smoothingTimeConstant = .2; data = new Float32Array(1024); } s.connect(an); audio.voiceTo(an, cave, who); ahead = -1e9; cur = { src: s, who, t: c.currentTime, clock: clock(who, txt, e, long) }; audio.duck(.38); s.onended = () => { if (cur && cur.src === s) { cur = null; audio.duck(1); } }; s.start(); }).catch(() => { if (my === tok) wait = null; });
      return e.reduce((n, r) => n + r[2], 0);
    },
    // when every word of a text will be heard: seconds from the beginning, one number for each of words(txt). null if nobody speaks this text or nothing is known about it
    timing(who, txt) { const c = clock(who, txt, entry(who, txt)); return c && c.words; },
    // While somebody speaks, otherwise null: { t: seconds since it began to be heard, words: start of every word, shape: [letter of the mouth now, the next one, how far between them (0 to 1)],
    // mouth: the whole mouth, [start in seconds, letters] for every recording of the text }. words, shape and mouth are null if only the sound is there
    track(who) {
      if (!cur || cur.who !== who) return null; const t = heard(), C = cur.clock; if (!C) return { t, words: null, shape: null, mouth: null };
      let p = C.mouth[0]; for (const q of C.mouth) if (q[0] <= t) p = q; const k = Math.max(0, t - p[0]) / STEP, i = Math.floor(k); return { t, words: C.words, shape: [p[1][i] || '.', p[1][i + 1] || '.', k - i], mouth: C.mouth };
    },
    // how far the mouth stands open right now, and how wide. Closed as long as the sound is still on its way
    mouth(who) {
      if (!cur || cur.who !== who || !an) { lvl *= .7; return lvl > .02 || wait === who ? { open: lvl, wide } : null; } an.getFloatTimeDomainData(data); let e = 0, z = 0; for (let i = 0; i < data.length; i++) { e += data[i] * data[i]; if (i && (data[i] > 0) !== (data[i - 1] > 0)) z++; } const r = Math.sqrt(e / data.length), v = Math.min(1, Math.max(0, r - .012) * 6.6), zc = z / data.length; lvl += (v * (zc > .22 ? .35 : 1) - lvl) * .55; wide += (Math.min(1, zc * 5) - wide) * .3; return { open: lvl, wide };
    }
  };
}
