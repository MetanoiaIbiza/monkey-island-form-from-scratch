// Spoken lines. Every character has one file per language holding all sentences one after the other; an index knows where each
// begins and which text on the screen it belongs to. The sound that is playing moves the speaker's mouth.
const tidy = s => s.replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').replace(/\s+([,.!?…])/g, '$1').trim(), bare = s => tidy(s.replace(/\([^)]*\)/g, ''));
const hash = s => { let h = 0x811c9dc5; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; } return h.toString(16).padStart(8, '0'); };
// a text with typed names in it: everything around {you} and {dog} has to be the same, the names may be anything
const named = t => { let dog = 0; return new RegExp('^' + t.split(/(\{\w+\})/).map((p, i) => i % 2 ? (p !== '{dog}' ? '.+?' : dog++ ? '\\1' : '(.+?)') : p.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('') + '$'); };
/* index, for each language and character (a recording is [first byte, bytes, seconds]): i {hash of the text: recording}, n [text with names, recording for a dog called Happy, recording for every other dog],
   p [pattern, {what stands in its first bracket: recording}, {second bracket: recording}]: parts spoken in a row, then comes the rest of the text */
function find(P, txt) {
  for (const s of [tidy(txt), bare(txt)]) {
    const r = P.i[hash(s)]; if (r) return [r];
    for (const n of P.n || []) { const m = s.match(n.re ||= named(n[0])); if (m) return [!n[2] || /^happy$/i.test(m[1] || '') ? n[1] : n[2]]; }
    for (const p of P.p || []) { const m = s.match(p.re ||= new RegExp(p[0])); const rest = m && find(P, s.slice(m[0].length)); if (rest) return [...p.slice(1).map((part, i) => part[m[i + 1]]), ...rest].filter(Boolean); }
  }
  return null;
}
export const lookup = (P, txt) => P ? find(P, txt) || find(P, txt.split('<br><br>')[0]) : null;
// the index counts from the first sound on; a host may put a label (ID3) with its own data in front of a sound file
export function behindLabel(buf) { for (let v = new Uint8Array(buf, 0, Math.min(10, buf.byteLength)); v.length === 10 && v[0] === 73 && v[1] === 68 && v[2] === 51; v = new Uint8Array(buf, 0, Math.min(10, buf.byteLength))) buf = buf.slice(10 + ((v[6] & 127) << 21 | (v[7] & 127) << 14 | (v[8] & 127) << 7 | v[9] & 127)); return buf; }

export function createVoices({ audio, lang, settings, base = 'assets/voice/' }) {
  let index = null, cur = null, wait = null, an = null, data = null, lvl = 0, wide = 0, tok = 0; const packs = new Map(), failed = new Map();
  const ready = fetch(base + 'index.json', { cache: 'no-cache' }).then(r => r.ok ? r.json() : null).then(j => { index = j; }).catch(() => {});
  const book = who => index && index[lang()] && index[lang()][who], entry = (who, txt) => { const l = lookup(book(who), txt); return l && l.length ? l : null; };
  // A sound file is as long as the index says. If not, the browser still holds the one of an older version, with other sentences at these places: then it is fetched anew
  const end = x => !x || typeof x !== 'object' ? 0 : typeof x[0] === 'number' ? x[0] + x[1] : Math.max(0, ...Object.values(x).map(end));
  const load = (k, size, cache) => fetch(base + k + '.mp3', { cache }).then(r => { if (!r.ok) throw new Error('voice ' + r.status); return r.arrayBuffer(); }).then(behindLabel).then(b => cache === 'reload' || Math.abs(b.byteLength - size) < 200 ? b : load(k, size, 'reload'));
  const pack = who => { const k = lang() + '_' + who; if (!packs.has(k)) packs.set(k, load(k, end(book(who)), 'default').catch(e => { packs.delete(k); failed.set(k, performance.now()); throw e; })); return packs.get(k); };
  // several recordings in a row become one sound
  function join(c, bufs) { if (bufs.length < 2) return bufs[0]; const out = c.createBuffer(1, bufs.reduce((n, b) => n + b.length, 0), bufs[0].sampleRate); let at = 0; for (const b of bufs) { out.copyToChannel(b.getChannelData(0), 0, at); at += b.length; } return out; }
  function stop() { tok++; wait = null; if (cur) { try { cur.src.stop(); } catch (e) {} cur = null; } if (audio.duck) audio.duck(1); }
  return {
    ready, stop, has: (who, txt) => !!entry(who, txt), get who() { return cur ? cur.who : wait; },
    // loads the sentences of somebody who is near
    warm(who) { if (settings.voices !== false && settings.sound !== false && !packs.has(lang() + '_' + who) && performance.now() - (failed.get(lang() + '_' + who) ?? -1e5) > 1e4 && book(who)) pack(who).catch(() => {}); },
    // returns how long the sentence takes; the sound follows as soon as its file is there
    speak(who, txt, { cave = false } = {}) {
      if (cave && who === 'tomeu') this.warm('keeper');      // whoever goes ashore in the cave meets the Keeper next
      stop(); const e = settings.voices === false || settings.sound === false ? null : entry(who, txt), c = audio.ctx; if (!e || !c) return 0; const my = tok; wait = who;
      pack(who).then(b => Promise.all(e.map(([off, len]) => c.decodeAudioData(b.slice(off, off + len))))).then(bufs => { if (my !== tok) return; wait = null; const s = c.createBufferSource(); s.buffer = join(c, bufs); if (!an) { an = c.createAnalyser(); an.fftSize = 1024; an.smoothingTimeConstant = .2; data = new Float32Array(1024); } s.connect(an); audio.voiceTo(an, cave, who); cur = { src: s, who, t: c.currentTime }; audio.duck(.38); s.onended = () => { if (cur && cur.src === s) { cur = null; audio.duck(1); } }; s.start(); }).catch(() => { if (my === tok) wait = null; });
      return e.reduce((n, r) => n + r[2], 0);
    },
    // how far the mouth stands open right now, and how wide. Closed as long as the sound is still on its way
    mouth(who) {
      if (!cur || cur.who !== who || !an) { lvl *= .7; return lvl > .02 || wait === who ? { open: lvl, wide } : null; } an.getFloatTimeDomainData(data); let e = 0, z = 0; for (let i = 0; i < data.length; i++) { e += data[i] * data[i]; if (i && (data[i] > 0) !== (data[i - 1] > 0)) z++; } const r = Math.sqrt(e / data.length), v = Math.min(1, Math.max(0, r - .012) * 6.6), zc = z / data.length; lvl += (v * (zc > .22 ? .35 : 1) - lvl) * .55; wide += (Math.min(1, zc * 5) - wide) * .3; return { open: lvl, wide };
    }
  };
}
