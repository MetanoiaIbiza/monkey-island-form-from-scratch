// One spoken line: who says it, when every word of it is heard, and what the picture does meanwhile (cues.js).
// Camera (gfx/stage.js), faces and gestures (gfx/acting.js) and the words on the screen (talk.js) all follow this one clock: the sound that is playing.
import { CUES, AFTER } from './cues.js';

export const plain = s => s.replace(/<br\s*\/?>/g, ' ').replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();
const PAUSE = /[.!?…:]["”’»)]*$/, BREATH = /[,;–—]["”’»)]*$/;
// without a recording: how somebody would read it aloud, or in the time the recording takes when only its length is known
function pace(words, dur) {
  const w = []; let t = 0; for (const x of words) { w.push(t); t += .11 + x.length * .034 + (PAUSE.test(x) ? .34 : BREATH.test(x) ? .16 : 0); }
  const k = dur ? Math.max(.2, dur - .2) / t : .62; return { times: w.map(x => x * k), dur: dur || t * k };
}
// the word a cue waits for: the first word of the place in the text that is named in the language of the game
function wordAt(text, words, at, lang) { const s = at && at[lang === 'es' ? 1 : 0]; if (!s) return 0; const i = text.indexOf(s); if (i < 0) return -1; return Math.min(words.length - 1, text.slice(0, i).split(' ').length - 1); }
const KINDS = ['mood', 'act', 'face', 'look', 'shot', 'plate', 'item', 'give', 'take', 'dog', 'you'], LASTING = { shot: 1, plate: 1 };

/* host: voice (voice.js), lang(), now() in seconds, hush() = silence before the storyteller */
export function createBeats({ voice, lang, now, hush }) {
  let cur = null; const ears = new Map(), tell = (kind, cue, b) => { for (const f of ears.get(kind) || []) f(cue, b); };
  function script(key, text, words, times, dur) {
    const list = [], C = key && CUES[key]; if (!C) return list; if (C.mood) list.push({ kind: 'mood', name: C.mood, from: 0, to: dur });
    for (const c of C.cues || []) {
      const kind = KINDS.find(k => c[k] !== undefined), i = wordAt(text, words, c.at, lang()); if (!kind || i < 0) continue; const from = c.at ? times[i] : 0; let to = dur;
      if (LASTING[kind]) { const u = c.until ? wordAt(text, words, c.until, lang()) : -1; if (u > i) to = times[u]; else if (!c.until) { let e = i; while (e < words.length - 1 && !PAUSE.test(words[e])) e++; to = e < words.length - 1 ? times[e + 1] : dur; } }
      list.push({ ...c, kind, name: c[kind], i, from, to });
    }
    return list.sort((a, b) => a.from - b.from);
  }
  function stop() { const b = cur; if (!b) return; cur = null; for (const c of b.cues) if (c.on && !c.over) { c.over = true; if (LASTING[c.kind]) tell(c.kind + 'End', c, b); } tell('end', null, b); }
  return {
    on(kind, f) { ears.set(kind, [...(ears.get(kind) || []), f]); }, get cur() { return cur; }, stop, notes: key => CUES[key] || null, after: key => AFTER[key] || null,
    // somebody says txt (as it stands on the screen, with tags). key: where the text comes from ('D.t1r'), for the cues. mute: the storyteller, who has no voice
    start(who, txt, { key = null, mute = false, cave = false } = {}) {
      stop(); const text = plain(txt), words = text.split(' '), said = mute ? (hush(), 0) : voice.speak(who, txt, { cave }), known = said && voice.timing ? voice.timing(who, txt) : null, p = pace(words, said);
      let times = known && known.length === words.length ? known : p.times, dur = p.dur;
      // read without a voice an engraving would be gone before anybody has seen it: then the words take their time
      if (!said) { const k = Math.min(2.2, Math.max(1, ...script(key, text, words, times, dur).filter(c => c.kind === 'plate').map(c => 3.2 / Math.max(.5, c.to - c.from)))); times = times.map(x => x * k); dur *= k; }
      cur = { who, key, txt, text, words, times, dur, voiced: !!said, heard: false, t: 0, at: 0, still: 0, age: 0, born: now(), cues: [], done: false };
      cur.cues = script(key, text, words, times, cur.dur); tell('line', null, cur); return cur;
    },
    // once per picture. A recording that still has to be loaded is waited for, but not longer than a second and a half
    tick() {
      const b = cur; if (!b) return; const s = b.voiced && voice.track ? voice.track(b.who) : null, age = now() - b.born, step = Math.min(.1, age - b.age); b.age = age;
      // if the sound stands still for longer than that (a call, another app has the loudspeaker), the line goes on without it
      if (s) { b.still = s.t > b.at + .001 ? 0 : b.still + step; b.at = s.t; b.t = b.heard ? Math.max(b.t + (b.still > 1.5 ? step : 0), s.t) : s.t; b.heard = true; } else if (!b.voiced) b.t = age; else if (b.heard) b.t = b.dur; else b.t = Math.max(0, age - 1.5);
      for (const c of b.cues) { if (!c.on && c.from <= b.t) { c.on = true; tell(c.kind, c, b); if (cur !== b) return; } if (c.on && !c.over && LASTING[c.kind] && c.to <= b.t) { c.over = true; tell(c.kind + 'End', c, b); } }
      if (!b.done && b.t >= b.dur) { b.done = true; tell('done', null, b); }
    }
  };
}
