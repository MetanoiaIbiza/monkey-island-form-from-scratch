// The voices of the animals of gfx/life.js, the owl and the tree frogs of the night and the bell of the church. All of it is made from tones and noise while it is heard, no files.
// It belongs to the sounds of the surroundings: the same slider moves it. Everything is quiet, gets less and duller with the distance and comes from the side on which the animal is.

const { exp, hypot, max, min, random } = Math, TAU = Math.PI * 2, rnd = (a, b) => a + random() * (b - a);
// name: loudness, metres at which half of it is left, metres beyond which nothing is played, seconds until the same animal may be heard again
const VOICES = {
  hen: [.16, 7, 34, .5], cock: [.15, 9, 60, .8], crow: [.10, 26, 130, 70], gull: [.09, 14, 90, 2.5], hoopoe: [.13, 16, 70, 6], sheep: [.12, 14, 80, 5], bell: [.075, 15, 110, .2], falcon: [.05, 45, 170, 9],
  wings: [.16, 6, 28, .3], lizard: [.12, 2.5, 8, .4], crab: [.10, 2.5, 8, .5], bat: [.02, 5, 14, .6], bees: [.05, 2.6, 10, 0], owl: [.085, 30, 120, 0], frog: [.055, 14, 60, 0], church: [.30, 60, 420, 0]
};

// level(): 0 .. 1, how much of it may be heard at this moment (nothing in the cave, in a menu or under the film, less while somebody talks)
export function createLifeSound({ audio, camera, level, trees = [], ponds = [], church = [0, 0, 0] }) {
  let ctx = null, out = null, noise = null, hum = null, humAt = 0, now = 0, owl = null, frogs = 2, hour = null, held = 0; const last = {}, log = [];
  function ready() {
    if (!audio.ctx || !audio.started || audio.ctx.state !== 'running') return false; if (ctx) return true;
    ctx = audio.ctx; out = ctx.createGain(); out.gain.value = 0; const c = ctx.createDynamicsCompressor(); c.threshold.value = -20; c.ratio.value = 4; out.connect(c); c.connect(ctx.destination);
    noise = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate); const d = noise.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = random() * 2 - 1; return true;
  }
  // a place in the world becomes a loudness, a dullness and a side
  function from(x, y, z, vol, half) {
    const p = camera.position, dx = x - p.x, dy = y - p.y, dz = z - p.z, d = hypot(dx, dy, dz), e = camera.matrixWorld.elements, side = d > .5 ? (dx * e[0] + dy * e[1] + dz * e[2]) / d : 0, g = ctx.createGain(), f = ctx.createBiquadFilter(); g.gain.value = vol / (1 + (d / half) ** 1.7); f.type = 'lowpass'; f.frequency.value = max(1100, 14000 * exp(-d / (half * 3.2)));
    f.connect(g); if (ctx.createStereoPanner) { const s = ctx.createStereoPanner(); s.pan.value = side * .6; g.connect(s); s.connect(out); } else g.connect(out); return f;
  }
  // tone: pitches [seconds, Hz] …, loudness [seconds, 0..1] …
  function tone(to, t, type, pitch, loud, o = {}) {
    const s = ctx.createOscillator(), g = ctx.createGain(), end = loud[loud.length - 1][0]; s.type = type; s.frequency.setValueAtTime(pitch[0][1], t); for (const [a, f] of pitch.slice(1)) s.frequency.exponentialRampToValueAtTime(f, t + a);
    g.gain.setValueAtTime(.0001, t); for (const [a, v] of loud) g.gain.linearRampToValueAtTime(max(v, .0001), t + max(a, .003)); let into = g;
    if (o.wobble) { const l = ctx.createOscillator(), k = ctx.createGain(); l.frequency.value = o.wobble[0]; k.gain.value = o.wobble[1]; l.connect(k); k.connect(s.frequency); l.start(t); l.stop(t + end + .02); }
    s.connect(g); for (const [f, q, db] of o.form || []) { const b = ctx.createBiquadFilter(); b.type = db === undefined ? 'bandpass' : 'peaking'; b.frequency.value = f; b.Q.value = q; if (db !== undefined) b.gain.value = db; into.connect(b); into = b; } into.connect(to); s.start(t); s.stop(t + end + .03);
  }
  function puff(to, t, f, q, a, dec, vol, type = 'bandpass') { const s = ctx.createBufferSource(), b = ctx.createBiquadFilter(), g = ctx.createGain(); s.buffer = noise; s.loop = true; b.type = type; b.frequency.value = f; b.Q.value = q; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + a); g.gain.exponentialRampToValueAtTime(vol * .01 + 1e-5, t + a + dec); s.connect(b); b.connect(g); g.connect(to); s.start(t, random() * .7, a + dec + .05); }
  // struck metal: every part of the sound rings for its own time
  function strike(to, t, f, parts, vol) { for (const [r, v, dec] of parts) { const s = ctx.createOscillator(), g = ctx.createGain(); s.frequency.value = f * r; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol * v, t + .004); g.gain.exponentialRampToValueAtTime(vol * v * .002 + 1e-6, t + dec); s.connect(g); g.connect(to); s.start(t); s.stop(t + dec + .05); } }

  const SAY = {
    hen(to, t) { const n = 2 + (random() * 3 | 0), p = rnd(.9, 1.12); for (let i = 0; i < n; i++) { const a = t + i * rnd(.15, .24), hi = i === n - 1 && random() < .45; tone(to, a, 'sawtooth', hi ? [[0, 420 * p], [.06, 760 * p], [.22, 610 * p]] : [[0, 470 * p], [.07, 330 * p]], hi ? [[.02, .8], [.16, .6], [.26, 0]] : [[.008, .7], [.04, .4], [.085, 0]], { form: [[1150 * p, 2.4, 10], [2600, 2, 4], [900, .5]] }); } },
    cock(to, t) { for (let i = 0; i < 3; i++) tone(to, t + i * .19, 'sawtooth', [[0, 330], [.08, 240]], [[.01, .8], [.05, .5], [.11, 0]], { form: [[850, 2, 10], [800, .5]] }); },
    crow(to, t) { const p = rnd(.95, 1.05); for (const [a, l, f0, f1, f2, v] of [[0, .14, 520, 640, 600, .5], [.20, .13, 640, 760, 700, .6], [.38, .26, 720, 900, 860, .8], [.70, .95, 900, 830, 430, 1]]) tone(to, t + a, 'sawtooth', [[0, f0 * p], [l * .3, f1 * p], [l, f2 * p]], [[.03, v], [l * .7, v * .8], [l, 0]], { form: [[1500, 1.6, 9], [2900, 2, 7], [1400, .4]], wobble: [31, 14] }); },
    gull(to, t) { const n = 1 + (random() * 3 | 0), p = rnd(.92, 1.1); for (let i = 0; i < n; i++) tone(to, t + i * .34, 'sawtooth', [[0, 620 * p], [.05, 1080 * p], [.16, 980 * p], [.27, 640 * p]], [[.03, .7], [.14, .8], [.29, 0]], { form: [[2100, 1.5, 9], [1900, .5]], wobble: [47, 26] }); },
    hoopoe(to, t) { const n = random() < .7 ? 3 : 2, f = rnd(490, 530); for (let r = 0; r < 2; r++) for (let i = 0; i < n; i++) { const a = t + r * 1.5 + i * .21; tone(to, a, 'sine', [[0, f * .93], [.03, f], [.12, f * .97]], [[.018, .9], [.08, .8], [.135, 0]]); tone(to, a, 'triangle', [[0, f * 2], [.1, f * 1.95]], [[.02, .05], [.11, 0]]); } },
    sheep(to, t) { const f = rnd(230, 285), l = rnd(.55, .95); tone(to, t, 'sawtooth', [[0, f * .92], [.08, f], [l, f * .86]], [[.05, .6], [l * .7, .55], [l, 0]], { form: [[720, 2.5, 11], [1750, 3, 9], [2600, 3, 5], [1100, .4]], wobble: [7.6, f * .055] }); },
    bell(to, t) { const f = 1130, n = random() < .5 ? 2 : 1; for (let i = 0; i < n; i++) strike(to, t + i * rnd(.13, .24), f * rnd(.995, 1.005), [[1, .9, .5], [2.32, .5, .32], [2.95, .4, .24], [4.1, .25, .13], [5.6, .12, .07]], i ? .5 : 1); },
    falcon(to, t) { const n = 4 + (random() * 4 | 0); for (let i = 0; i < n; i++) tone(to, t + i * .13, 'sawtooth', [[0, 2100], [.03, 2700], [.08, 2150]], [[.012, .6], [.05, .4], [.09, 0]], { form: [[2600, 2]] }); },
    wings(to, t, k) { const n = 6; for (let i = 0; i < n; i++) puff(to, t + i * .072, 620 + 380 * random(), .9, .02, .05, .9 * (1 - i / 8) * k); },
    lizard(to, t) { for (let i = 0; i < 5; i++) puff(to, t + i * .035 + random() * .015, 3400 + 2200 * random(), 1.2, .004, .022, .6 * (1 - i / 7)); },
    crab(to, t) { for (let i = 0; i < 7; i++) puff(to, t + i * .045 + random() * .02, 2300 + 1200 * random(), 5, .002, .012, .7); },
    bat(to, t) { for (let i = 0; i < 4; i++) tone(to, t + i * .07, 'sine', [[0, 9800], [.012, 6900]], [[.002, .8], [.014, 0]]); },
    owl(to, t, k, f = 1360) { tone(to, t, 'sine', [[0, f * .94], [.05, f], [.24, f * .955]], [[.04, .9], [.16, .75], [.29, 0]]); },
    frog(to, t) { const n = 4 + (random() * 9 | 0), f = rnd(.93, 1.08); for (let i = 0; i < n; i++) for (let j = 0; j < 5; j++) tone(to, t + i * .165 + j * .017, 'triangle', [[0, 1150 * f], [.012, 1020 * f]], [[.003, .5 + .1 * j], [.014, 0]], { form: [[2300 * f, 2.2, 12]] }); },
    church(to, t) { strike(to, t, 466, [[.5, .5, 6.5], [1, .85, 4.2], [1.19, .6, 3.4], [1.51, .32, 2.4], [2.01, .9, 2.1], [2.55, .22, 1.2], [3.03, .3, 1.0], [4.05, .22, .7], [5.4, .1, .35]], .5); puff(to, t, 1800, .8, .002, .05, .12); }
  };
  function make(name, x, y, z, k = 1, ...more) {
    const v = VOICES[name]; if (!v || k <= 0) return; const p = camera.position, d = hypot(x - p.x, y - p.y, z - p.z); if (d > v[2]) return; if (name === 'bees') { humAt = { x, y, z, k, t: now }; return; }
    if (v[3] && now - (last[name] ?? -99) < v[3]) return; last[name] = now; log.push(name); if (log.length > 200) log.shift(); if (!ready() || level() <= 0) return; SAY[name](from(x, y, z, v[0] * k, v[1]), ctx.currentTime + .01, min(k, 1), ...more);
  }
  // a swarm: five wings that are never quite in tune
  function humming(dt) {
    const want = humAt && now - humAt.t < 1.6 ? humAt : null; if (!want && !hum || !ready()) return;
    if (!hum) { const g = ctx.createGain(), f = ctx.createBiquadFilter(); g.gain.value = 0; f.type = 'bandpass'; f.frequency.value = 520; f.Q.value = .5; f.connect(g); g.connect(out); hum = { g, o: [187, 203, 226, 241, 259].map((h, i) => { const o = ctx.createOscillator(), l = ctx.createOscillator(), k = ctx.createGain(), a = ctx.createGain(); o.type = 'sawtooth'; o.frequency.value = h; l.frequency.value = .23 + i * .17; k.gain.value = h * .06; a.gain.value = .3; l.connect(k); k.connect(o.frequency); o.connect(a); a.connect(f); o.start(); l.start(); return [o, l]; }), off: 0 }; }
    const v = VOICES.bees, d = want ? hypot(want.x - camera.position.x, want.y - camera.position.y, want.z - camera.position.z) : 99; hum.g.gain.setTargetAtTime(want ? v[0] * want.k / (1 + (d / v[1]) ** 2) : 0, ctx.currentTime, .5); hum.off = want ? 0 : hum.off + dt; if (hum.off > 5) { for (const l of hum.o) for (const o of l) o.stop(); hum.g.disconnect(); hum = null; }
  }
  // how often the bell of the church strikes: as at home, one to twelve
  const strokes = h => (Math.floor(h) + 11) % 12 + 1; let ring = null;
  function tick(dt, { t: h, dark, rain, wind, x, z }) {
    now += dt; if (ctx) out.gain.setTargetAtTime(audio.settings.sound && !document.hidden ? audio.settings.amb * 2.2 * level() : 0, ctx.currentTime, .12);
    // the clock of the story runs from eight in the morning to ten at night and jumps with the chapters: the bell waits until it stands still, and strikes the hour that it is then
    const full = Math.floor(h); if (hour === null) hour = full; if (full !== hour) { held += dt; if (held > 4) { hour = full; held = 0; ring = { left: strokes(full), n: strokes(full), wait: 0 }; } } else held = 0;
    if (ring && level() > 0 && (ring.wait -= dt) <= 0) { make('church', ...church, 1); ring.wait = 1.75; if (--ring.left <= 0) ring = null; }
    humming(dt); if (level() <= 0) return;
    if (dark > .5 && rain < .15 && wind < .8) {      // an owl that calls every three seconds from a tree nearby, sometimes a second one answers
      if (!owl || owl.n <= 0 && (owl.rest -= dt) <= 0) { const near = trees.filter(p => { const d = hypot(p[0] - x, p[2] - z); return d > 16 && d < 75; }), a = near.length ? near[random() * near.length | 0] : null, b = near.length > 1 ? near[random() * near.length | 0] : null; owl = { a, b: b !== a && random() < .6 ? b : null, n: a ? 8 + (random() * 8 | 0) : 0, rest: rnd(9, 22), wait: 1, f: rnd(1330, 1400) }; }
      if (owl.n > 0 && (owl.wait -= dt) <= 0) { owl.n--; owl.wait = rnd(2.7, 3.0); make('owl', ...owl.a, 1, owl.f); if (owl.b) { owl.late = 1.35; } } if (owl.late > 0 && (owl.late -= dt) <= 0) make('owl', ...owl.b, .8, owl.f * 1.07);
    } else owl = null;
    if ((frogs -= dt) < 0) { frogs = rnd(1.4, 5); const p = ponds[random() * ponds.length | 0]; if (p && dark > .35 && wind < .8) make('frog', p[0] + rnd(-2, 2), p[1], p[2] + rnd(-2, 2), rain > .1 ? 1 : .8); }
  }
  return { make, tick, strokes, log, SAY, VOICES, ready, get ringing() { return ring && ring.left; } };
}
