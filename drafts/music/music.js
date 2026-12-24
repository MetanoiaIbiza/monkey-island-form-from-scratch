/* All sound is made here, in code: sea, wind, animals, footsteps, murmured voices and an original score
   (plucked guitar, cane flute, small drum, castanets), re-arranged for every place. */
const hz = m => 440 * Math.pow(2, (m - 69) / 12);
const N = { C: 0, 'C#': 1, D: 2, 'D#': 3, E: 4, F: 5, 'F#': 6, G: 7, 'G#': 8, A: 9, 'A#': 10, B: 11 };
const midi = s => { const m = /^([A-G]#?)(-?\d)$/.exec(s); return 12 * (+m[2] + 1) + N[m[1]]; };
// tunes: "note:length" in eighths, six to the bar; "-" is a rest
const parse = s => s.trim().split(/\s+/).map(x => { const [n, l] = x.split(':'); return [n === '-' ? null : midi(n), +l]; });
const TUNE = {
  A: parse('A4:2 B4:1 C5:2 B4:1  A4:3 E4:3  G4:2 A4:1 B4:2 G4:1  D5:4 -:2  C5:2 B4:1 A4:2 F4:1  A4:2 G4:1 F4:3  E4:2 F4:1 G#4:2 B4:1  E4:5 -:1'),
  B: parse('A4:1 D5:2 F5:2 E5:1  D5:2 C5:1 A4:3  B4:2 C5:1 D5:1 C5:1 B4:1  C5:2 E5:1 A4:3  F5:2 E5:1 D5:2 F5:1  E5:2 C5:1 A4:3  G#4:2 B4:1 D5:2 C5:1  A4:5 -:1'),
  // the way home: the same turns, in major, twice as calm
  H: parse('E5:3 C#5:3  B4:2 C#5:1 A4:3  F#4:2 A4:1 B4:2 C#5:1  B4:5 -:1  E5:3 F#5:3  E5:2 C#5:1 A4:3  B4:2 C#5:1 B4:2 G#4:1  A4:5 -:1')
};
const CH = { Am: [45, 52, 57, 60, 64], G: [43, 50, 55, 59, 62], F: [41, 48, 53, 57, 60], E: [40, 47, 52, 56, 59], Dm: [50, 57, 62, 65, 69], A: [45, 52, 57, 61, 64], D: [50, 57, 62, 66, 69], Esus: [40, 47, 52, 57, 59], Fm7: [42, 49, 54, 57, 61] };
const CHORDS = { A: ['Am', 'Am', 'G', 'G', 'F', 'F', 'E', 'E'], B: ['Dm', 'Am', 'E', 'Am', 'Dm', 'Am', 'E', 'Am'], H: ['A', 'A', 'Fm7', 'E', 'D', 'A', 'E', 'A'] };
// what plays where: section, instruments, how loud, how fast (seconds per eighth)
const SET = {
  title: { e: .3, list: [['A', 'g'], ['A', 'gf'], ['B', 'gfd'], ['A', 'gfd']] },
  beach: { e: .3, list: [['A', 'g'], ['A', 'gf'], ['B', 'g'], ['B', 'gf'], ['-', '']] },
  bar: { e: .23, list: [['A', 'gdc'], ['A', 'gfdc'], ['B', 'gfdc'], ['B', 'gdc'], ['A', 'gfdc'], ['-', 'dc']] },
  path: { e: .32, list: [['A', 'pf'], ['-', 'p'], ['B', 'pg'], ['-', 'p']] },
  tower: { e: .32, list: [['B', 'pfd'], ['-', 'pd'], ['A', 'pg'], ['-', 'p']] },
  quarry: { e: .34, list: [['B', 'g'], ['B', 'gf'], ['-', 'g'], ['A', 'g'], ['-', '']] },
  cave: { e: .5, list: [['A', 'pb'], ['-', 'p'], ['B', 'pb'], ['-', 'p']] },
  sea: { e: .27, list: [['B', 'gfd'], ['A', 'gfd']] },
  night: { e: .36, list: [['H', 'g'], ['H', 'gf']] }
};
const VOICE = { Tomeu: { f: 104, v: .9, r: .105, q: [1, 1] }, Pepa: { f: 205, v: .8, r: .088, q: [1.16, 1.1] }, Bruno: { f: 138, v: .8, r: .098, q: [1.05, 1.15] }, keeper: { f: 58, v: 1.25, r: .15, q: [.72, .8] } };
const VOW = [[730, 1090], [530, 1840], [390, 1990], [570, 840], [440, 1020]];

export function makeSound(vol) {   // vol() -> { mus, sfx }
  let ac = null, out, mus, sfx, amb, vox, rev, revIn, noise, pink, place = 'title', want = 'title', timer = 0, seed = 7;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, pl = new Map(), beds = {}; let bar = 0, sec = 0, next = 0, tuneAt = 0, tuneI = 0;
  const now = () => ac.currentTime;
  const gain = (v, to) => { const g = ac.createGain(); g.gain.value = v; if (to) g.connect(to); return g; };
  const filt = (type, f, q, to) => { const b = ac.createBiquadFilter(); b.type = type; b.frequency.value = f; b.Q.value = q; b.connect(to); return b; };
  const buf = (sec, fn, rate = 22050) => { const b = ac.createBuffer(1, Math.ceil(sec * rate), rate), d = b.getChannelData(0); fn(d, rate); return b; };
  const src = (b, to, at, rate = 1, loop = false) => { const s = ac.createBufferSource(); s.buffer = b; s.loop = loop; s.playbackRate.value = rate; s.connect(to); s.start(at); return s; };
  const env = (g, at, a, peak, d, hold = 0) => { g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(peak, at + a); if (hold) g.gain.setValueAtTime(peak, at + a + hold); g.gain.exponentialRampToValueAtTime(peak * .001 + 1e-5, at + a + hold + d); };
  const osc = (type, f, to, at, end) => { const o = ac.createOscillator(); o.type = type; o.frequency.value = f; o.connect(to); o.start(at); o.stop(end); return o; };

  /* ---- instruments ---- */
  function string(m) {   // plucked string (Karplus-Strong), one buffer per pitch
    if (!pl.has(m)) pl.set(m, buf(1.9, (d, r) => { const p = r / hz(m), n = Math.floor(p), fr = p - n; let s = 0; for (let i = 0; i < n; i++) { const w = rnd() * 2 - 1; s += (w - s) * .55; d[i] = s; } const damp = .9965 - Math.max(0, (m - 60)) * .00012; for (let i = n + 1; i < d.length; i++) { const a = d[i - n], b = d[i - n - 1]; d[i] = (a * (1 - fr) + b * fr) * .5 * damp + (d[i - n] * fr + d[i - n - 1] * (1 - fr)) * .5 * damp; } let pk = 0; for (const v of d) pk = Math.max(pk, Math.abs(v)); for (let i = 0; i < d.length; i++) d[i] = d[i] / pk * Math.min(1, (d.length - i) / 2500); }));
    return pl.get(m);
  }
  const pluck = (m, at, v, to = mus) => { const g = gain(v, to); src(string(m), g, at, 1 + (rnd() - .5) * .003); const s = gain(v * .22, revIn); src(string(m), s, at + .012); };
  function flute(m, at, len, v) {   // cane flute: soft reed tone, breath, a grace note, late vibrato
    const g = gain(0, mus), s = gain(.35, revIn), f = hz(m), end = at + len; g.connect(s); g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(v, at + .05); g.gain.setValueAtTime(v * .9, Math.max(at + .06, end - .09)); g.gain.linearRampToValueAtTime(0, end);
    const lp = filt('lowpass', f * 4.2, .5, g), o1 = osc('triangle', f, lp, at, end + .02), h = gain(.16, lp), o2 = osc('square', f, h, at, end + .02), vib = gain(0, null), lfo = osc('sine', 5.3, vib, at, end + .02); vib.gain.setValueAtTime(0, at); vib.gain.linearRampToValueAtTime(len > .5 ? f * .009 : 0, at + Math.min(len, .7)); vib.connect(o1.frequency); vib.connect(o2.frequency);
    if (len > .5) for (const o of [o1, o2]) { o.frequency.setValueAtTime(hz(m + 2), at); o.frequency.setValueAtTime(f, at + .055); }
    const bg = gain(v * .16, null), bp = filt('bandpass', f * 2, 3, bg); bg.connect(g); const n = src(noise, bp, at, 1, true); n.stop(end + .02);
  }
  const drum = (at, v) => { const g = gain(0, mus); env(g, at, .004, v, .28); const o = osc('sine', 118, g, at, at + .4); o.frequency.exponentialRampToValueAtTime(62, at + .16); const g2 = gain(0, mus); env(g2, at, .002, v * .35, .05); src(noise, filt('bandpass', 420, .8, g2), at).stop(at + .1); };
  const cast = (at, v) => { for (const [f, q] of [[2300, 14], [3400, 18]]) { const g = gain(0, mus); env(g, at, .001, v, .035); src(noise, filt('bandpass', f, q, g), at, 1 + rnd() * .1).stop(at + .06); } };
  const bell = (m, at, v) => { for (const [k, a, d] of [[1, 1, 3.2], [2.76, .32, 1.6], [5.4, .12, .7]]) { const g = gain(0, revIn); env(g, at, .008, v * a, d); osc('sine', hz(m) * k, g, at, at + d + .1); } };
  function pad(ch, at, len, v) { const lp = filt('lowpass', 420, .6, mus); for (const m of [ch[0], ch[1], ch[2]]) for (const de of [-.06, .06]) { const g = gain(0, lp); g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(v, at + len * .35); g.gain.linearRampToValueAtTime(0, at + len * 1.15); osc('sawtooth', hz(m + de), g, at, at + len * 1.2); } }

  /* ---- the band: one bar at a time ---- */
  function playBar(at) {
    if (bar === 0 && want !== place) { place = want; sec = 0; }
    const S = SET[place], e = S.e, [name, ins] = S.list[sec % S.list.length], ch = name === '-' ? CH[['Am', 'Am', 'F', 'E'][bar % 4]] : CH[CHORDS[name][bar]], bars = name === '-' ? 4 : 8;
    if (bar === 0) { tuneAt = at; tuneI = 0; }
    if (ins.includes('g')) { const pat = place === 'bar' ? [0, 2, 3, 1, 3, 4] : place === 'quarry' || place === 'night' ? [0, 2, 3, 4, 3, 2] : [0, 2, 3, 4, 3, 2]; pat.forEach((k, i) => { if (place === 'quarry' && i % 2 && bar % 2) return; const sw = (rnd() - .5) * .012; pluck(ch[k] + (place === 'quarry' && k > 2 ? 12 : 0), at + i * e + Math.max(0, sw), (i === 0 ? .34 : i === 3 ? .24 : .17) * (.92 + rnd() * .16)); }); if (place === 'bar') for (const k of [2, 3, 4]) pluck(ch[k], at + 3 * e + k * .008, .1); }
    if (ins.includes('p')) pad(ch, at, 6 * e, .02);
    if (ins.includes('d')) { drum(at, .42); drum(at + 3 * e, .24); if (place === 'bar' && bar % 2) drum(at + 5 * e, .2); }
    if (ins.includes('c')) { for (const i of bar % 4 === 3 ? [0, 1, 2, 3, 4, 5] : [0, 2, 3, 5]) cast(at + i * e, .22); if (bar % 4 === 3) for (let i = 0; i < 4; i++) cast(at + 5 * e + i * e / 4, .14); }
    // melody notes that begin inside this bar
    if (name !== '-' && (ins.includes('f') || ins.includes('b') || ins === 'g' && place === 'quarry')) { const T = TUNE[name], end = at + 6 * e - .001; while (tuneI < T.length && tuneAt < end) { const [m, l] = T[tuneI++]; if (m !== null) { if (ins.includes('f')) flute(m + (place === 'tower' ? 0 : 12) - (place === 'path' ? 0 : 0), tuneAt, l * e * .97, place === 'bar' ? .1 : .085); if (ins.includes('b')) bell(m + 12, tuneAt, .05); } tuneAt += l * e; } }
    if (++bar >= bars) { bar = 0; sec++; } return 6 * e;
  }
  function band() { if (!ac || ac.state !== 'running' || vol().mus <= 0) return; if (next < now()) next = now() + .12; while (next < now() + .7) next += playBar(next); }

  /* ---- background of each place ---- */
  const LEVEL = { title: { sea: .5, wind: .1 }, beach: { sea: .62, wind: .06, gull: 1 }, bar: { sea: .34, wind: .03, cic: .5 }, path: { sea: .2, wind: .2, cic: 1 }, tower: { sea: .3, wind: .4, cic: .45, gull: .6 }, quarry: { sea: .4, wind: .22, cic: .7, gull: .5 }, cave: { sea: .16, cave: 1 }, sea: { sea: .8, wind: .2, gull: .5 }, night: { sea: .36, wind: .05, cricket: 1 } };
  let lv = {}, gullAt = 4, dripAt = 1;
  function buildBeds() {
    const bed = (b, chain) => { const g = gain(0, amb); src(b, chain(g), now(), 1, true); return g; };
    beds.sea = bed(pink, g => { const l = gain(.75, g), lp = filt('lowpass', 620, .3, l), o = ac.createOscillator(), a = gain(.4, l.gain), a2 = gain(260, lp.frequency); o.frequency.value = .115; o.connect(a); o.connect(a2); o.start(); return lp; });
    beds.sea2 = bed(noise, g => { const l = gain(.05, g), hp = filt('highpass', 1500, .3, l), o = ac.createOscillator(), a = gain(.05, l.gain); o.frequency.value = .083; o.connect(a); o.start(); return hp; });
    beds.wind = bed(pink, g => { const bp = filt('bandpass', 480, 1.1, g), o = ac.createOscillator(), a = gain(190, bp.frequency); o.frequency.value = .061; o.connect(a); o.start(); return bp; });
    const cic = buf(1.8, (d, r) => { for (let i = 0; i < d.length; i++) { const x = i / r, p = (x * 12.222) % 1; d[i] = (Math.sin(x * 6.2832 * 4310) + .7 * Math.sin(x * 6.2832 * 5025)) * Math.pow(Math.max(0, Math.sin(p * Math.PI)), 3) * (.7 + .3 * (rnd() * 2 - 1)); } });
    beds.cic = bed(cic, g => { const l = gain(.028, g), o = ac.createOscillator(), a = gain(.018, l.gain); o.frequency.value = .13; o.connect(a); o.start(); return l; });
    const cri = buf(1.5, (d, r) => { for (let i = 0; i < d.length; i++) { const x = i / r, on = x % .75 < .33 ? 1 : 0; d[i] = Math.sin(x * 6.2832 * 3900) * Math.pow(Math.max(0, Math.sin(x * 6.2832 * 17)), 2) * on; } });
    beds.cricket = bed(cri, g => gain(.035, g)); beds.cave = bed(pink, g => filt('lowpass', 170, .8, g));
  }
  function levels() { const L = LEVEL[want] || LEVEL.beach, t = now(); lv = L; for (const k in beds) { const v = k === 'sea2' ? (L.sea || 0) : L[k] || 0; beds[k].gain.cancelScheduledValues(t); beds[k].gain.setTargetAtTime(v, t, .9); } }
  function life() {   // single sounds now and then
    if (!ac || ac.state !== 'running') return; const t = now(); if (lv.gull && t > gullAt) { gullAt = t + 6 + rnd() * 12; gull(.05 * lv.gull * (.5 + rnd() * .5)); } if (lv.cave && t > dripAt) { dripAt = t + .7 + rnd() * 2.8; drip(); }
  }
  function gull(v) { const n = 2 + Math.floor(rnd() * 3), p = ac.createStereoPanner ? ac.createStereoPanner() : null, to = p ? (p.pan.value = rnd() * 1.6 - .8, p.connect(amb), p) : amb; for (let i = 0; i < n; i++) { const at = now() + i * .34, g = gain(0, to), bp = filt('bandpass', 1500, 2, g); env(g, at, .04, v, .2, .06); const o = osc('sawtooth', 900, bp, at, at + .34); o.frequency.setValueAtTime(820, at); o.frequency.linearRampToValueAtTime(1280 + rnd() * 100, at + .08); o.frequency.exponentialRampToValueAtTime(720, at + .3); } }
  function drip() { const at = now(), g = gain(0, revIn), f = 900 + rnd() * 900; env(g, at, .002, .11, .09); const o = osc('sine', f, g, at, at + .15); o.frequency.exponentialRampToValueAtTime(f * 1.7, at + .06); }

  /* ---- single effects ---- */
  const hit = (at, f, q, v, d, type = 'bandpass', to = sfx, b = noise) => { const g = gain(0, to); env(g, at, .002, v, d); src(b, filt(type, f, q, g), at, .8 + rnd() * .4, true).stop(at + d + .1); };
  const tone = (at, type, f0, f1, v, d, to = sfx, a = .005) => { const g = gain(0, to); env(g, at, a, v, d); const o = osc(type, f0, g, at, at + d + a + .05); if (f1 !== f0) o.frequency.exponentialRampToValueAtTime(f1, at + d); return o; };
  const FX = {
    pick: t => { tone(t, 'triangle', 740, 740, .08, .07); }, goal: t => { bell(76, t, .1); bell(81, t + .13, .1); },
    item: t => { [64, 69, 73, 76].forEach((m, i) => pluck(m + 12, t + i * .065, .3, sfx)); },
    page: t => { for (let i = 0; i < 5; i++) hit(t + i * .045 + rnd() * .02, 2500 + rnd() * 2500, .8, .16, .06, 'highpass'); bell(83, t + .22, .06); },
    chain: t => { for (let i = 0; i < 7; i++) tone(t + i * .06 + rnd() * .03, 'square', 1500 + rnd() * 1700, 1400 + rnd() * 900, .035, .09); hit(t + .5, 240, 1, .5, .16); },
    door: t => { tone(t, 'sawtooth', 70, 118, .16, .5).frequency.linearRampToValueAtTime(96, t + .45); for (let i = 0; i < 9; i++) hit(t + .48 + i * .017, 900 + rnd() * 1600, 1.2, .5 - i * .04, .05); hit(t + .5, 130, .7, 1, .35, 'lowpass'); },
    stone: t => { hit(t, 210, .8, .7, .32, 'lowpass', sfx, pink); hit(t + .3, 150, 1, 1, .2, 'lowpass'); tone(t + .3, 'sine', 92, 58, .4, .28); }, stoneBad: t => { hit(t, 190, .8, 1, 1.1, 'lowpass', sfx, pink); tone(t, 'sine', 84, 40, .4, .9); },
    arch: t => { for (const [d, v] of [[0, .8], [.7, 1], [1.5, 1]]) hit(t + d, 160, .7, v, 1.8, 'lowpass', sfx, pink); [57, 61, 64, 69, 73, 76, 81].forEach((m, i) => bell(m, t + 1.4 + i * .22, .1)); },
    cast: t => { const g = gain(0, sfx); env(g, t, .05, .22, .22); const b = filt('bandpass', 700, 1.6, g); b.frequency.exponentialRampToValueAtTime(2600, t + .25); src(noise, b, t).stop(t + .4); }, plop: t => { const o = tone(t, 'sine', 260, 640, .35, .12); o.frequency.exponentialRampToValueAtTime(700, t + .1); hit(t, 1400, .7, .16, .2); },
    splash: t => { hit(t, 900, .5, .5, .5); hit(t + .05, 2600, .4, .22, .6, 'highpass'); }, reel: t => { for (let i = 0; i < 9; i++) hit(t + i * .034, 3100, 5, .5, .018); }, slip: t => { tone(t, 'triangle', 330, 190, .2, .25); },
    win: t => { [69, 73, 76, 81, 85].forEach((m, i) => pluck(m, t + i * .09, .42, sfx)); drum(t, .5); drum(t + .36, .5); }, whistle: t => { const g = gain(0, sfx); env(g, t, .03, .14, .12, .3); const o = osc('sine', 1300, g, t, t + .6); o.frequency.linearRampToValueAtTime(2100, t + .16); o.frequency.setValueAtTime(1500, t + .24); o.frequency.linearRampToValueAtTime(2300, t + .42); },
    oar: t => { hit(t, 520, .6, .22, .4); hit(t + .12, 1700, .5, .1, .35, 'highpass'); tone(t + .02, 'sawtooth', 210, 160, .018, .12); },
    bark: t => { for (const d of [0, .24]) { const at = t + d, g = gain(0, sfx); env(g, at, .012, .55, .13); const b1 = filt('bandpass', 620, 1.6, g), o = osc('sawtooth', 230, b1, at, at + .2); o.frequency.linearRampToValueAtTime(330, at + .035); o.frequency.exponentialRampToValueAtTime(130, at + .16); hit(at, 900, .8, .18, .08); } },
    goat: t => { const g = gain(0, sfx), am = gain(.6, g), l = osc('sine', 9.5, gain(.4, am.gain), t, t + .9); env(g, t, .05, .3, .35, .4); const a = filt('bandpass', 760, 3, am), b = filt('bandpass', 1650, 4, am), o = osc('sawtooth', 330, a, t, t + .9); o.connect(b); o.frequency.linearRampToValueAtTime(395, t + .12); o.frequency.linearRampToValueAtTime(300, t + .8); },
    keeper: t => { const g = gain(0, sfx); env(g, t, .3, .5, 1.2, .3); g.connect(gain(.5, revIn)); const lp = filt('lowpass', 260, 2, g), o = osc('sawtooth', 52, lp, t, t + 2); o.frequency.linearRampToValueAtTime(66, t + .7); o.frequency.linearRampToValueAtTime(41, t + 1.8); },
    brush: t => { for (let i = 0; i < 3; i++) hit(t + i * .1, 2100, .6, .1, .09); }, sign: t => { hit(t, 3600, 1.5, .05, .05); }
  };
  const STEP = { sand: [420, .7, .2, .09], rock: [1500, 1.4, .12, .035], wood: [240, 2.5, .5, .07], grass: [2400, .6, .07, .07], cave: [900, 1.8, .14, .05] };

  function start() {
    if (ac) { if (ac.state === 'suspended') ac.resume().catch(() => {}); return; }
    const C = window.AudioContext || window.webkitAudioContext; if (!C) return;
    try { ac = new C({ latencyHint: 'interactive' }); init(); } catch (e) { console.warn('no sound:', e); ac = null; }
  }
  function init() {
    const comp = ac.createDynamicsCompressor(); comp.threshold.value = -14; comp.ratio.value = 4; comp.attack.value = .004; comp.release.value = .2; comp.connect(ac.destination);
    out = gain(.9, comp); mus = gain(0, out); sfx = gain(0, out); amb = gain(0, out); vox = gain(1, sfx);
    noise = buf(2, d => { for (let i = 0; i < d.length; i++) d[i] = rnd() * 2 - 1; });
    pink = buf(5, d => { let a = 0, b = 0, c = 0; for (let i = 0; i < d.length; i++) { const w = rnd() * 2 - 1; a = .99765 * a + w * .099046; b = .963 * b + w * .2965164; c = .57 * c + w * 1.0526913; d[i] = (a + b + c + w * .1848) * .16; } const n = 2000; for (let i = 0; i < n; i++) { const k = i / n; d[i] = d[i] * k + d[d.length - n + i] * (1 - k); } });
    revIn = gain(1, null); rev = ac.createConvolver(); rev.normalize = false;
    // the echo must have the sample rate of the output, otherwise the browser refuses it; "a" keeps its colour the same at every rate
    const room = l => buf(l, (d, r) => { const a = 1 - Math.pow(.5, 22050 / r); let s = 0; for (let i = 0; i < d.length; i++) { const w = rnd() * 2 - 1; s += (w - s) * a; d[i] = s * Math.pow(1 - i / d.length, 3.2) * .085; } }, ac.sampleRate); const rooms = { small: room(1.2), big: room(2.6) }; rev.buffer = rooms.small; init.rooms = rooms; revIn.connect(rev); rev.connect(gain(.8, out));
    buildBeds(); api.volumes(); levels(); clearInterval(timer); timer = setInterval(() => { band(); life(); }, 150);
  }
  const api = {
    start, get ctx() { return ac; },
    volumes() { if (!ac) return; const v = vol(), t = now(); mus.gain.setTargetAtTime(v.mus * v.mus * 1.1, t, .08); sfx.gain.setTargetAtTime(v.sfx * v.sfx * 1.3, t, .08); amb.gain.setTargetAtTime(v.sfx * v.sfx * .55, t, .08); },
    place(k) { if (k === want) return; want = k; if (!ac) return; if (rev) rev.buffer = k === 'cave' ? init.rooms.big : init.rooms.small; if (k === 'cave' || k === 'night' || k === 'sea' || place === 'cave' || place === 'night' || place === 'sea' || place === 'title') { bar = 0; const t = now(); mus.gain.cancelScheduledValues(t); mus.gain.setTargetAtTime(0, t, .25); setTimeout(() => { if (ac) { next = 0; api.volumes(); } }, 900); } levels(); },
    play(k) { if (!ac || ac.state !== 'running' || vol().sfx <= 0 || !FX[k]) return; FX[k](now() + .005); },
    step(kind, run) { if (!ac || ac.state !== 'running') return; const [f, q, v, d] = STEP[kind] || STEP.sand, t = now(); hit(t, f * (.85 + rnd() * .3), q, v * (run ? 1.25 : .85), d); if (kind === 'wood') hit(t, 120, 1, .3, .06, 'lowpass'); },
    // murmured speech: one little vowel per syllable while the words appear
    voice(who, words) {
      if (!ac || ac.state !== 'running') return; const V = VOICE[who] || (who && /keeper|guardi/i.test(who) ? VOICE.keeper : null); if (!V) return; api.hush(); const g = gain(1, vox), t0 = now() + .03, n = Math.max(2, Math.min(46, Math.round(words * .062 / V.r) + 1)); api.v = g; if (V === VOICE.keeper) g.connect(gain(.4, revIn));
      for (let i = 0; i < n; i++) { if (i && rnd() < .13) continue; const at = t0 + i * V.r * (.92 + rnd() * .16), d = V.r * (.62 + rnd() * .3), [f1, f2] = VOW[Math.floor(rnd() * 5)], e = gain(0, g), f = V.f * (1 + (rnd() - .5) * .22 - i / n * .1 + (i === n - 1 ? -.1 : 0)); env(e, at, .012, .17 * V.v, d * .55, d * .45); const o = ac.createOscillator(); o.type = 'sawtooth'; o.frequency.setValueAtTime(f, at); o.frequency.linearRampToValueAtTime(f * (1 + (rnd() - .5) * .14), at + d); o.connect(filt('bandpass', f1 * V.q[0], 4, e)); const e2 = gain(.55, e); o.connect(filt('bandpass', f2 * V.q[1], 7, e2)); o.start(at); o.stop(at + d + .1); }
    },
    hush() { if (api.v && ac) { const g = api.v; api.v = null; g.gain.setTargetAtTime(0, now(), .02); setTimeout(() => g.disconnect(), 200); } },
    pause(on) { if (!ac) return; if (on) { if (ac.state === 'running') ac.suspend().catch(() => {}); } else ac.resume().catch(() => {}); },
    // for checks: render a stretch of a place, or one effect, without a sound card
    async render(kind, name, secs) { const Off = window.OfflineAudioContext, keep = [ac, next, bar, sec, place, want]; ac = new Off(1, secs * 44100, 44100); Object.defineProperty(ac, 'state', { value: 'running' }); pl.clear(); api.v = null; want = place = kind === 'place' ? name : 'beach'; init(); clearInterval(timer); bar = sec = 0; let t = .05; if (kind === 'place') { while (t < secs) t += playBar(t); if (lv.gull) gull(.05); } else { for (const k in beds) beds[k].disconnect(); if (kind === 'fx') FX[name](.05); else if (kind === 'voice') api.voice(name, 24); else if (kind === 'step') for (let i = 0; i < 6; i++) { const s = STEP[name]; hit(.05 + i * .35, s[0], s[1], s[2], s[3]); } } const b = await ac.startRendering(); pl.clear(); [ac, next, bar, sec, place, want] = keep; return b.getChannelData(0); }
  };
  return api;
}
