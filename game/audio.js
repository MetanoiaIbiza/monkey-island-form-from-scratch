// Sound for Es Vedrà: CC0 field-recording ambience, CC0 UI effects (sfx-kit), weather made of noise (rain, thunder) and a generative
// nylon-guitar score synthesised in the browser (Karplus-Strong). Everything starts after the first tap, as phones require.

const SFX = {
  pickup: 'shimmer-short-soft', sparkle: 'shimmer-medium-sparkle', newq: 'sting-minimal-short', upd: 'writing-pen-tick', done: 'sting-warm-short',
  rank: 'sting-bright-short', confetti: 'celebration-confetti', coin: 'money-coin-stack', page: 'props-page-turn', fail: 'notification-failure-pluck',
  open: 'whoosh-fast-soft', ding: 'tone-ding-high', win: 'notification-success-flourish', pop: 'pop-small-in', bubble: 'pop-medium-bubble', paper: 'foley-paper-touch'
};
const AMB = ['waves', 'wind', 'birds', 'crickets'];

export const WATER = {};      // the sounds of a small water: setBrook(0..1), plop(volume, rate), gush('cough' or nothing). There as soon as createAudio has run
export function createAudio(opts = {}) {
  const base = opts.base || 'assets/audio/';
  const set = Object.assign({ sound: true, music: .55, sfx: .85, amb: .4 }, opts.settings || {});
  let ctx = null, master, musicBus, sfxBus, ambBus, reverb, voiceBus = null, voiceRv = null, duckK = 1, started = false, inCave = false;
  const buf = {}, ambG = {};
  const now = { cave: false, roof: 0, coast: 1, height: 0, inland: 0, rain: 0, wind: 0, storm: 0, night: 0 };      // where the player is and what the weather does
  const load = async name => { if (buf[name]) return buf[name]; const r = await fetch(base + name + '.mp3'); const a = await r.arrayBuffer(); buf[name] = await ctx.decodeAudioData(a); return buf[name]; };

  function makeImpulse(sec = 2.4, decay = 2.6) {
    const n = Math.floor(ctx.sampleRate * sec), b = ctx.createBuffer(2, n, ctx.sampleRate);
    for (let c = 0; c < 2; c++) { const d = b.getChannelData(c); for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / n, decay); }
    return b;
  }

  function unlock(wait = 0) {      // wait: seconds until the guitar may begin (the film before it ends with its own music)
    if (ctx) { if (ctx.state !== 'running' && !document.hidden) { const p = ctx.resume(); if (p && p.catch) p.catch(() => {}); } return; }      // also after a call or an alarm (Safari says 'interrupted')
    const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return;
    ctx = window.INTRO && window.INTRO.ctx || new AC();      // the film has perhaps opened the sound already
    if (ctx.state !== 'running') { const p = ctx.resume(); if (p && p.catch) p.catch(() => {}); }
    master = ctx.createGain(); master.gain.value = set.sound ? 1 : 0; master.connect(ctx.destination);
    const comp = ctx.createDynamicsCompressor(); comp.threshold.value = -14; comp.ratio.value = 3; comp.connect(master);
    musicBus = ctx.createGain(); musicBus.gain.value = 0; sfxBus = ctx.createGain(); sfxBus.gain.value = set.sfx; ambBus = ctx.createGain(); ambBus.gain.value = 0;
    reverb = ctx.createConvolver(); reverb.buffer = makeImpulse(); const rvG = ctx.createGain(); rvG.gain.value = .35; reverb.connect(rvG); rvG.connect(comp);
    musicBus.connect(comp); musicBus.connect(reverb); sfxBus.connect(comp); ambBus.connect(comp);
    voiceBus = ctx.createGain(); voiceBus.gain.value = 1.25; const pres = ctx.createBiquadFilter(); pres.type = 'peaking'; pres.frequency.value = 2900; pres.Q.value = .8; pres.gain.value = 2.5;
    voiceBus.connect(pres); pres.connect(comp); voiceRv = ctx.createGain(); voiceRv.gain.value = 0; voiceBus.connect(voiceRv); voiceRv.connect(reverb);
    started = true;
    Object.values(SFX).forEach(n => load('sfx_' + n).catch(() => {}));
    AMB.forEach(n => { ambG[n] = ctx.createGain(); ambG[n].gain.value = 0; ambG[n].connect(ambBus); load('amb_' + n).then(b => loopAmb(n, b)).catch(() => {}); });
    const calm = ctx.currentTime + Math.max(0, wait - .84); ambBus.gain.setValueAtTime(0, calm); ambBus.gain.linearRampToValueAtTime(set.amb, calm + 3);      // sea and wind of the game come when those of the film go
    music.start(typeof wait === 'number' ? wait : 0);
  }

  // seamless ambience: overlapping plays of the same 36 s clip with long crossfades
  function loopAmb(name, b) {
    const X = 4, D = b.duration; let next = ctx.currentTime + .1, first = true;
    const sched = () => {
      while (next < ctx.currentTime + 6) {
        const s = ctx.createBufferSource(); s.buffer = b; s.playbackRate.value = 1 + (Math.random() - .5) * .04;
        const g = ctx.createGain(); g.gain.setValueAtTime(first ? 1 : 0, next); if (!first) g.gain.linearRampToValueAtTime(1, next + X);
        const end = next + D - .2; g.gain.setValueAtTime(1, end - X); g.gain.linearRampToValueAtTime(0, end);
        s.connect(g); g.connect(ambG[name]); s.start(next, 0); s.stop(end + .05);
        next = end - X; first = false;
      }
    };
    sched(); setInterval(sched, 1500);
  }

  function play(name, vol = 1, rate = 1) {
    if (!ctx || !set.sound) return; const b = buf['sfx_' + SFX[name]]; if (!b) return;
    const s = ctx.createBufferSource(); s.buffer = b; s.playbackRate.value = rate; const g = ctx.createGain(); g.gain.value = vol; s.connect(g); g.connect(sfxBus); s.start();
  }

  // feet and fire are made of filtered noise, a little different every time
  let hiss = null, fireG = null;
  function noise() { if (hiss) return hiss; const n = ctx.sampleRate; hiss = ctx.createBuffer(1, n, n); const d = hiss.getChannelData(0); for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1; return hiss; }
  function puff(t, f, q, a, dec, vol, type = 'bandpass', f2 = 0) {
    const s = ctx.createBufferSource(), b = ctx.createBiquadFilter(), g = ctx.createGain(); s.buffer = noise(); s.loop = true; b.type = type; b.frequency.setValueAtTime(f, t); if (f2) b.frequency.exponentialRampToValueAtTime(f2, t + a + dec); b.Q.value = q;
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + a); g.gain.exponentialRampToValueAtTime(vol * .01, t + a + dec); s.connect(b); b.connect(g); g.connect(sfxBus); s.start(t, Math.random() * .7, a + dec + .05);
  }
  // jumping and climbing: cloth, hands, boots, water, straw
  function move(kind) {
    if (!ctx || !set.sound || ctx.state !== 'running') return; const t = ctx.currentTime, r = .9 + Math.random() * .2;
    if (kind === 'jump') { puff(t, 420 * r, .8, .05, .16, .10, 'bandpass', 1300); puff(t, 170, .8, .008, .09, .16, 'lowpass', 70); }
    else if (kind === 'grab') { puff(t, 1500 * r, 1.2, .004, .06, .12); puff(t + .03, 240 * r, .8, .006, .12, .22, 'lowpass', 90); }
    else if (kind === 'effort') { puff(t, 620 * r, .9, .12, .22, .07, 'bandpass', 1500); puff(t + .28, 260, .8, .01, .12, .16, 'lowpass', 90); }
    else if (kind === 'land') { puff(t, 210 * r, .8, .006, .14, .34, 'lowpass', 70); puff(t + .01, 1100 * r, .9, .008, .09, .06); }
    else if (kind === 'landHard') { puff(t, 150 * r, .8, .006, .28, .62, 'lowpass', 48); puff(t + .01, 900 * r, .8, .01, .2, .11); puff(t + .16, 700 * r, .8, .06, .2, .05, 'bandpass', 1500); }
    else if (kind === 'straw') { for (let i = 0; i < 6; i++) puff(t + i * .045, 3600 * (.8 + Math.random() * .5), .9, .01, .16, .09); puff(t, 190, .8, .01, .3, .34, 'lowpass', 60); }
    else if (kind === 'dive') { puff(t, 1500 * r, .5, .012, .7, .34, 'lowpass', 260); puff(t + .05, 3600, .6, .03, .5, .12, 'bandpass', 900); puff(t + .3, 700, 1.2, .1, .7, .10, 'lowpass', 240); }
    else if (kind === 'sneeze') { puff(t + .08, 1900 * r, .8, .06, .07, .035); puff(t + .32, 2300 * r, .8, .06, .07, .045); puff(t + .6, 3400 * r, .7, .006, .17, .24, 'bandpass', 900); puff(t + .6, 420 * r, .8, .006, .13, .20, 'lowpass', 120); for (let i = 0; i < 6; i++) puff(t + 1 + i * .092, 1500 * r, .9, .006, .05, .05 * (1 - i / 7)); }      // the dog: two breaths, the burst, and his ears
    else if (kind === 'swim') { puff(t, 900 * r, .8, .12, .3, .05, 'bandpass', 1700); }
  }
  function step(kind, vol = 1) {
    if (!ctx || !set.sound || ctx.state !== 'running') return; const t = ctx.currentTime, r = .88 + Math.random() * .24;
    if (kind === 'water') { puff(t, 2600 * r, .7, .012, .20, .15 * vol, 'lowpass', 520); puff(t + .05, 900 * r, 1.6, .03, .22, .09 * vol, 'bandpass', 1900); puff(t + .02, 5200, .8, .004, .09, .04 * vol, 'highpass'); }
    else if (kind === 'sand') { puff(t, 1150 * r, .9, .014, .085, .085 * vol); puff(t + .045, 2300 * r, 1.1, .01, .06, .045 * vol); }
    else if (kind === 'thud') { puff(t, 150 * r, .8, .012, .26, .60 * vol, 'lowpass', 52); puff(t + .02, 900 * r, .8, .01, .12, .05 * vol); }
    else if (kind === 'wood') { puff(t, 210 * r, 3.2, .003, .07, .34 * vol); puff(t, 1500, 1, .002, .025, .05 * vol); }
    else { puff(t, 520 * r, .9, .008, .07, .11 * vol); puff(t + .02, 3100 * r, .8, .006, .05, .030 * vol); }
  }
  // stone grinding on stone, with bits falling
  function rumble(sec = 3) {
    if (!ctx || !set.sound || ctx.state !== 'running') return; const t = ctx.currentTime; puff(t, 120, .7, .5, sec, .95, 'lowpass', 46); puff(t + .1, 460, .6, .4, sec * .8, .11, 'bandpass', 150);
    for (let i = 0; i < 10; i++) puff(t + .2 + Math.random() * sec * .75, 700 + Math.random() * 1100, 1.2, .004, .09, .05 + Math.random() * .09);
  }
  function setFire(k) {
    if (!ctx) return; if (!fireG) {
      if (k <= 0) return; const sr = ctx.sampleRate, n = sr * 5, b = ctx.createBuffer(1, n, sr), d = b.getChannelData(0); let br = 0; for (let i = 0; i < n; i++) { br = br * .985 + (Math.random() * 2 - 1) * .06; d[i] = br * .55; }
      for (let j = 0; j < 62; j++) { const at = Math.random() * (n - 3000) | 0, len = 60 + Math.random() * 520, a = .12 + Math.random() ** 3 * .75; for (let i = 0; i < len; i++) d[at + i] += (Math.random() * 2 - 1) * a * Math.pow(1 - i / len, 3); }
      for (let i = 0; i < 2000; i++) { const q = i / 2000; d[i] = d[i] * q + d[n - 2000 + i] * (1 - q); }
      const s = ctx.createBufferSource(); s.buffer = b; s.loop = true; s.loopEnd = 5 - 2000 / sr; fireG = ctx.createGain(); fireG.gain.value = 0; s.connect(fireG); fireG.connect(sfxBus); s.start();
    }
    fireG.gain.setTargetAtTime(k, ctx.currentTime, .25);
    // rain in the embers hisses
    if (k > .04 && now.rain > .12 && set.sound && ctx.state === 'running' && Math.random() < .2 + .5 * now.rain) puff(ctx.currentTime + Math.random() * .2, 3800 + Math.random() * 2600, .6, .03, .25 + Math.random() * .5, k * (.05 + .10 * now.rain), 'highpass', 2400);
  }

  // a small brook: a soft hiss and many bubbles, each one a short tone that rises. Five seconds in a loop, the bubbles left and right in different places
  let brookG = null;
  function setBrook(k) {
    if (!ctx) return; if (!brookG) {
      if (k <= 0) return; const sr = ctx.sampleRate, n = sr * 5, b = ctx.createBuffer(2, n, sr);
      for (let c = 0; c < 2; c++) {
        const d = b.getChannelData(c); let lo = 0, hi = 0, sw = 0; for (let i = 0; i < n + sr / 2; i++) { const w = Math.random() * 2 - 1; lo += (w - lo) * .22; hi += (lo - hi) * .06; if (i % 900 === 0) sw = .75 + .25 * Math.sin(i / sr * 7.54 + c) * Math.sin(i / sr * 2.513); const v = (lo - hi) * .075 * sw; if (i < n) d[i] = v; }
        for (let j = 0; j < 420; j++) { const at = Math.random() * n | 0, f = 340 + Math.random() ** 2.2 * 1900, a = (.02 + Math.random() ** 3 * .16) * Math.min(1, 700 / f + .25), len = sr * (.02 + 14 / f) | 0, up = .25 + Math.random() * .9; let ph = 0; for (let i = 0; i < len; i++) { const q = i / len; ph += f * (1 + up * q * q) * 6.2832 / sr; d[(at + i) % n] += Math.sin(ph) * a * Math.min(1, i / 40) * Math.exp(-q * 5); } }
        for (let i = 0; i < 2400; i++) { const q = i / 2400; d[i] = d[i] * q + d[n - 2400 + i] * (1 - q); }
      }
      const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(); s.buffer = b; s.loop = true; s.loopEnd = 5 - 2400 / sr; f.type = 'highshelf'; f.frequency.value = 3200; f.gain.value = -7; brookG = ctx.createGain(); brookG.gain.value = 0; s.connect(f); f.connect(brookG); brookG.connect(ambBus); s.start();
    }
    brookG.gain.setTargetAtTime(k * 1.5, ctx.currentTime, .3);
  }
  // one bubble: a drop, a frog that jumps in. rate: higher for small ones
  function bubble(t, f, dec, vol, up = 1.9) { const o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.setValueAtTime(f, t); o.frequency.exponentialRampToValueAtTime(f * up, t + dec); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + .006); g.gain.exponentialRampToValueAtTime(vol * .01, t + dec); o.connect(g); g.connect(sfxBus); o.start(t); o.stop(t + dec + .02); }
  function plop(vol = .5, rate = 1) { if (!ctx || !set.sound || ctx.state !== 'running' || vol <= .004) return; const t = ctx.currentTime, r = rate * (.88 + Math.random() * .24); puff(t, 1800 * r, .8, .004, .09, .16 * vol, 'lowpass', 500); bubble(t + .02, 420 * r, .12, .34 * vol); bubble(t + .09, 610 * r, .08, .13 * vol); }
  // the spring comes back: 'cough' is air in the pipe, without a name the first gush
  function gush(kind) {
    if (!ctx || !set.sound || ctx.state !== 'running') return; const t = ctx.currentTime;
    if (kind === 'cough') { for (let i = 0; i < 9; i++) bubble(t + .06 + i * .075 + Math.random() * .03, 95 + Math.random() * 90, .13, .26 * (1 - i / 12), 1.7); puff(t, 260, .9, .05, .7, .12, 'lowpass', 110); return; }
    puff(t, 900, .5, .05, 1.5, .34, 'lowpass', 2600); puff(t + .02, 170, .8, .02, .5, .42, 'lowpass', 70); puff(t + .25, 2600, .6, .2, 1.8, .10, 'bandpass', 1500); for (let i = 0; i < 26; i++) bubble(t + .1 + Math.random() * 1.7, 240 + Math.random() * 700, .07 + Math.random() * .08, .05 + Math.random() * .10);
  }

  Object.assign(WATER, { setBrook, plop, gush });

  /* ---------------- place and weather ---------------- */
  // rain: a steady hiss with single drops in it, the same four seconds in a loop, different left and right
  let rainG = null, rainF = null;
  function rainLoop() {
    const sr = ctx.sampleRate, n = sr * 4, b = ctx.createBuffer(2, n, sr);
    for (let c = 0; c < 2; c++) {
      const d = b.getChannelData(c); let lo = 0; for (let i = 0; i < n; i++) { const w = Math.random() * 2 - 1; lo += (w - lo) * .32; d[i] = (w - lo) * .10 + lo * .05; }
      for (let j = 0; j < 1100; j++) { const at = Math.random() * n | 0, f = (1400 + Math.random() ** 2 * 5200) * 6.2832 / sr, a = .03 + Math.random() ** 4 * .34, len = 90 + Math.random() * 340 | 0; for (let i = 0; i < len; i++) d[(at + i) % n] += Math.sin(i * f) * a * Math.exp(-i / len * 5); }
    }
    const s = ctx.createBufferSource(); s.buffer = b; s.loop = true; rainF = ctx.createBiquadFilter(); rainF.type = 'lowpass'; rainF.frequency.value = 9000; rainG = ctx.createGain(); rainG.gain.value = 0; s.connect(rainF); rainF.connect(rainG); rainG.connect(ambBus); s.start();
  }
  function mix() {
    if (!ctx) return; const w = now, out = w.cave ? 0 : 1, t = ctx.currentTime, quiet = (1 - w.rain * .92) * (1 - w.storm * .6);
    const want = { waves: w.cave ? .14 : .05 + .30 * w.coast + .22 * w.storm * w.coast, wind: out * (.08 + .5 * w.height + .55 * w.wind), birds: out * (.08 + .25 * w.inland * (1 - w.height * .6)) * quiet * (1 - w.night * .95) * (1 - w.wind * .4), crickets: out * (.05 + .3 * w.inland + .22 * w.night) * quiet };
    for (const n of AMB) if (ambG[n]) ambG[n].gain.setTargetAtTime(want[n], t, 1.2);
    if (w.rain > .02 && !rainG) rainLoop(); if (rainG) { rainG.gain.setTargetAtTime(w.rain * (w.cave ? .10 : .85 + .35 * w.storm), t, .9); rainF.frequency.setTargetAtTime(w.cave ? 500 : w.roof ? 2600 : 9000, t, .4); }      // under a roof it sounds duller
  }
  // { cave, roof, coast 0..1, height 0..1, inland 0..1 } and { rain, wind, storm, night 0..1 }
  function setPlace(p) { Object.assign(now, p); inCave = !!p.cave; mix(); }
  // lightning that is so many metres away: the thunder comes later, softer and longer the further it is
  function thunder(metres, power = 1) {
    if (!ctx || !set.sound || ctx.state !== 'running') return; const far = Math.min(1, metres / 2600), t = ctx.currentTime + metres / 343, v = power * (1 - far * .72) * (now.cave ? .35 : 1), end = 2.6 + far * 3.4;
    if (far < .5) { puff(t, 2600, .5, .004, .16, .5 * v * (1 - far * 2), 'highpass', 900); puff(t + .05, 900, .5, .01, .5, .5 * v * (1 - far), 'lowpass', 160); }
    puff(t, 150, .5, .05 + far * .4, end, 1.5 * v, 'lowpass', 42); for (let i = 0; i < 5; i++) puff(t + .2 + Math.random() * end * .7, 90 + Math.random() * 70, .7, .12, .5 + Math.random() * .7, .9 * v * (1 - i * .13), 'lowpass', 40);
  }

  /* ---------------- generative nylon guitar (Karplus-Strong) ---------------- */
  const music = (() => {
    const cache = {};
    const midiHz = m => 440 * Math.pow(2, (m - 69) / 12);
    function pluck(m) {
      if (cache[m]) return cache[m];
      const sr = ctx.sampleRate, f = midiHz(m), N = Math.round(sr / f), len = Math.floor(sr * (m < 52 ? 3.2 : 2.4));
      const b = ctx.createBuffer(1, len, sr), d = b.getChannelData(0), ring = new Float32Array(N);
      let lp = 0; for (let i = 0; i < N; i++) { lp = lp * .55 + (Math.random() * 2 - 1) * .45; ring[i] = lp; }
      const damp = m < 52 ? .9965 : .9945; let idx = 0, prev = 0;
      for (let i = 0; i < len; i++) { const cur = ring[idx]; const nxt = ring[(idx + 1) % N]; const v = (cur + nxt) * .5 * damp; ring[idx] = v; d[i] = cur * .6 + prev * .4; prev = cur; idx = (idx + 1) % N; }
      let mx = 0; for (let i = 0; i < len; i++) mx = Math.max(mx, Math.abs(d[i])); const k = mx > 0 ? .55 / mx : 1; for (let i = 0; i < len; i++) d[i] *= k;
      for (let i = 0; i < 64; i++) d[i] *= i / 64;
      cache[m] = b; return b;
    }
    let body = null, timer = null, nextT = 0, step = 0, bar = 0, prog = 0;
    // Andalusian cadence in A minor, plus a gentler C - G - Am - E turnaround
    const PROGS = [
      [[45, 52, 57, 60, 64], [43, 50, 55, 59, 62], [41, 48, 53, 57, 60], [40, 47, 52, 56, 59]],
      [[48, 52, 55, 60, 64], [43, 50, 55, 59, 62], [45, 52, 57, 60, 64], [40, 47, 52, 56, 59]]
    ];
    const SCALE = [69, 71, 72, 74, 76, 77, 79, 80, 81]; // A harmonic minor, upper octave
    const PAT = [0, 2, 3, 4, 3, 2, 3, 4];
    const BEAT = 60 / 76 / 2;
    function note(m, t, v) {
      const s = ctx.createBufferSource(); s.buffer = pluck(m); s.playbackRate.value = 1 + (Math.random() - .5) * .002;
      const g = ctx.createGain(); g.gain.value = v; s.connect(g); g.connect(body); s.start(t);
    }
    function tick() {
      if (!ctx) return;
      while (nextT < ctx.currentTime + .6) {
        const chord = PROGS[prog][bar % 4]; const i = step % 8;
        const hum = (Math.random() - .5) * .018, v = (i === 0 ? .9 : .5) * (.85 + Math.random() * .3);
        note(chord[PAT[i]], nextT + hum, v * .55);
        if (i === 0) note(chord[0] - (Math.random() < .3 ? 12 : 0), nextT, .5);
        // a sparse melody that leans on chord tones
        if ((i === 0 || i === 3 || i === 6) && Math.random() < (bar % 4 === 3 ? .35 : .55)) {
          const tones = SCALE.filter(n => chord.some(c => (n - c) % 12 === 0)); const pool = Math.random() < .7 && tones.length ? tones : SCALE;
          note(pool[Math.floor(Math.random() * pool.length)], nextT + .01, .42);
        }
        nextT += BEAT * (i % 2 ? .97 : 1.03); step++;
        if (step % 8 === 0) { bar++; if (bar % 8 === 0) prog = Math.random() < .6 ? 0 : 1; }
      }
    }
    return {
      start(wait = 0) {
        if (!ctx || timer) return;
        body = ctx.createBiquadFilter(); body.type = 'peaking'; body.frequency.value = 220; body.Q.value = 1.1; body.gain.value = 4;
        const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 3800; body.connect(lp); lp.connect(musicBus);
        nextT = ctx.currentTime + 1.5 + wait; timer = setInterval(tick, 200);
        musicBus.gain.setTargetAtTime(set.music * .5, ctx.currentTime + 1 + wait, 2.5);
      }
    };
  })();

  function apply(s) {
    Object.assign(set, s);
    if (!ctx) return; const t = ctx.currentTime;
    master.gain.setTargetAtTime(set.sound ? 1 : 0, t, .1);
    musicBus.gain.setTargetAtTime(set.music * .5 * (inCave ? .55 : 1) * duckK, t, .4);
    sfxBus.gain.setTargetAtTime(set.sfx, t, .1); ambBus.gain.cancelScheduledValues(t); ambBus.gain.setTargetAtTime(set.amb * (duckK < 1 ? .6 : 1), t, .1);
  }
  // pause everything when the tab is hidden (phones keep audio alive otherwise)
  document.addEventListener('visibilitychange', () => { if (!ctx) return; if (document.hidden) ctx.suspend(); else ctx.resume(); });

  /* ---------------- voices and the crossing ---------------- */
  // speech goes through its own channel; music steps back while somebody talks, and a cave answers
  const voiceTo = (node, cave, who) => { node.disconnect(); node.connect(voiceBus); voiceRv.gain.setTargetAtTime(cave ? (who === 'keeper' ? 1.5 : .8) : .05, ctx.currentTime, .05); };
  // while the film is watched once more it brings its own sea and its own music
  let hushed = false; const hush = on => { hushed = on; if (!ctx) return; const t = ctx.currentTime; musicBus.gain.cancelScheduledValues(t); musicBus.gain.setTargetAtTime(on ? 0 : set.music * .5 * (inCave ? .55 : 1) * duckK, t + (on ? 0 : 2.5), on ? .15 : 1.4); ambBus.gain.cancelScheduledValues(t); ambBus.gain.setTargetAtTime(on ? 0 : set.amb, t + (on ? 0 : .5), on ? .2 : .9); };
  const duck = k => { duckK = k; if (!ctx) return; const t = ctx.currentTime; musicBus.gain.setTargetAtTime(set.music * .5 * (inCave ? .55 : 1) * k, t, k < 1 ? .12 : .6); ambBus.gain.cancelScheduledValues(t); ambBus.gain.setTargetAtTime(set.amb * (k < 1 ? .6 : 1), t, .3); };
  // a short breath of noise whose pitch rises and falls: wind in the sail, spray, a hull on stone
  function swish(dur, f0, f1, vol, type = 'bandpass', q = .8) {
    if (!ctx || !set.sound) return; const n = Math.floor(ctx.sampleRate * dur), b = ctx.createBuffer(1, n, ctx.sampleRate), d = b.getChannelData(0); for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
    const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain(), t = ctx.currentTime; s.buffer = b; f.type = type; f.Q.value = q;
    f.frequency.setValueAtTime(f0, t); f.frequency.exponentialRampToValueAtTime(f1, t + dur * .5); f.frequency.exponentialRampToValueAtTime(f0, t + dur);
    g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + dur * .3); g.gain.exponentialRampToValueAtTime(.0001, t + dur); s.connect(f); f.connect(g); g.connect(sfxBus); s.start();
  }
  function sail(kind) {
    if (kind === 'gust') swish(2.6, 260, 1150, .34); else if (kind === 'splash') swish(.55, 900, 2600, .10, 'bandpass', .5);
    else if (kind === 'bump') { rumble(.6); swish(.35, 140, 90, .6, 'lowpass'); swish(.9, 1200, 3000, .16, 'bandpass', .4); }
  }
  // a cat: noise through a deep filter, breathed in and out. Returns what lets it fade away at once
  function purr(sec = 6) {
    if (!ctx || !set.sound || ctx.state !== 'running') return () => {}; const t = ctx.currentTime, s = ctx.createBufferSource(), a = ctx.createBiquadFilter(), b = ctx.createBiquadFilter(), am = ctx.createGain(), g = ctx.createGain(), out = ctx.createGain(), o = ctx.createOscillator(), od = ctx.createGain(); s.buffer = noise(); s.loop = true; a.type = 'lowpass'; a.frequency.value = 420; b.type = 'peaking'; b.frequency.value = 130; b.gain.value = 14; b.Q.value = 1.2;
    o.type = 'sawtooth'; o.frequency.value = 26; od.gain.value = .5; am.gain.value = .5; o.connect(od); od.connect(am.gain); g.gain.setValueAtTime(0, t); for (let k = 0; k < sec / .62; k++) { const q = t + k * .62, fro = k % 2; o.frequency.setValueAtTime(fro ? 23.5 : 27, q); g.gain.linearRampToValueAtTime((fro ? .34 : .24) * Math.min(1, (sec - k * .62) / 1.2), q + .24); g.gain.linearRampToValueAtTime(.12, q + .60); } g.gain.linearRampToValueAtTime(0, t + sec);
    s.connect(a); a.connect(b); b.connect(am); am.connect(g); g.connect(out); out.connect(sfxBus); s.start(t, Math.random() * .5); o.start(t); s.stop(t + sec + .05); o.stop(t + sec + .05);
    return () => { const n = ctx.currentTime; if (n > t + sec - .4) return; out.gain.setValueAtTime(1, n); out.gain.linearRampToValueAtTime(0, n + .35); s.stop(n + .4); o.stop(n + .4); };
  }
  // the voice of the cat: a throat (saw tooth) behind a mouth that opens and closes (two formants that glide). say: a short meow with a questioning end · chirp: the rolled little trill with which cats greet · call: longer, "over here"
  const MEW = { say: { T: .46, f: [[0, 470], [.10, 690], [.26, 640], [.46, 560]], open: [[0, .1], [.16, 1], [.46, .25]], v: .11, roll: 0 }, chirp: { T: .34, f: [[0, 430], [.20, 560], [.34, 830]], open: [[0, .1], [.34, .55]], v: .09, roll: 27 }, call: { T: .82, f: [[0, 520], [.16, 760], [.46, 730], [.82, 480]], open: [[0, .1], [.24, 1], [.60, .9], [.82, .1]], v: .14, roll: 0 } };
  function meow(kind = 'say', vol = 1, pan = 0) {
    const m = MEW[kind]; if (!m || !ctx || !set.sound || ctx.state !== 'running') return; const t = ctx.currentTime + .02, r = .95 + Math.random() * .1, o = ctx.createOscillator(), wob = ctx.createOscillator(), wd = ctx.createGain(), a = ctx.createBiquadFilter(), b = ctx.createBiquadFilter(), low = ctx.createBiquadFilter(), g = ctx.createGain(), am = ctx.createGain(), mid = ctx.createGain(), side = ctx.createStereoPanner ? ctx.createStereoPanner() : ctx.createGain();
    o.type = 'sawtooth'; m.f.forEach(([x, f], i) => i ? o.frequency.linearRampToValueAtTime(f * r, t + x) : o.frequency.setValueAtTime(f * r, t)); wob.frequency.value = m.roll || 6.5; wd.gain.value = m.roll ? .5 : 9; wob.connect(wd); am.gain.value = m.roll ? .5 : 1; wd.connect(m.roll ? am.gain : o.detune);
    a.type = b.type = 'bandpass'; a.Q.value = 3.2; b.Q.value = 5; m.open.forEach(([x, k], i) => { for (const [f, from, to] of [[a.frequency, 620, 1250], [b.frequency, 2050, 2700]]) i ? f.linearRampToValueAtTime(from + (to - from) * k, t + x) : f.setValueAtTime(from + (to - from) * k, t); });
    low.type = 'lowpass'; low.frequency.value = 3600; mid.gain.value = .5; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(m.v * vol, t + .05); g.gain.linearRampToValueAtTime(m.v * vol * .8, t + m.T * .6); g.gain.linearRampToValueAtTime(0, t + m.T); if (side.pan) side.pan.value = Math.max(-.8, Math.min(.8, pan));
    o.connect(a); o.connect(b); b.connect(mid); a.connect(low); mid.connect(low); low.connect(am); am.connect(g); g.connect(side); side.connect(sfxBus); o.start(t); wob.start(t); o.stop(t + m.T + .05); wob.stop(t + m.T + .05);
  }
  return { voiceTo, duck, hush, sail, purr, meow, get ctx() { return ctx; }, unlock, play, step, move, rumble, setFire, setPlace, thunder, apply, get started() { return started; }, settings: set };
}
