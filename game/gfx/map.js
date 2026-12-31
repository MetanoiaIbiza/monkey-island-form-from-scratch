// The map of the island: a small one in the corner and the large one of the map screen. Both are drawn once, like a sea chart of 1712: iron ink and thin washes on old paper, the shapes from the real heights
import { H, PATH, TRACKS, WAYS, POOLS, SPOTS, HUTS, JETTY, TERRACES, FIELDS, GROVES, seeded, fbm } from './terrain.js';
// where the three places inland are drawn: beside their rings, not below them
const INNER = { ruins: [25, 88.5], spring: [-53, 89.5], orchard: [-267, 89.6] };
// drawings the names of the large chart keep clear of: x, z, how far above that point their middle lies and half their size, both as parts of the width of the chart
export const DRAWN = [[-150, -12, .0125, .013], ...Object.values(INNER).map(([x, z]) => [x, z, .0085, .0135])];
const X0 = -305, X1 = 155, Z0 = -55, Z1 = 100;
export const toMap = (cv, x, z) => [(x - X0) / (X1 - X0) * cv.width, (z - Z0) / (Z1 - Z0) * cv.height];
const ink = a => `rgba(58,34,18,${a})`, PAPER = [238, 219, 178], TAU = Math.PI * 2;

// fine: points of the canvas for one point of the drawing. The large chart is drawn 1200 wide; phones held upright show it larger than that
export function paintMap(cv, fine = 1) {
  // big: every detail. The small one is 140 points wide on the screen, there only a few strong shapes can be read
  const w = cv.width / fine, h = cv.height / fine, big = w > 800, g = cv.getContext('2d'), m = w / (X1 - X0), R = seeded(1712), at = (x, z) => toMap({ width: w, height: h }, x, z), step = big ? 2 : 1, nx = Math.ceil(w / step) + 2, nz = Math.ceil(h / step) + 2, hs = new Float32Array(nx * nz), grain = new Float32Array(nx * nz);
  for (let j = 0, k = 0; j < nz; j++) for (let i = 0; i < nx; i++, k++) { hs[k] = H(X0 + i * step / m, Z0 + j * step / h * (Z1 - Z0)); grain[k] = fbm(i * step / w * 34, j * step / w * 34, 3); }
  const pick = (a, x, y) => { const i = Math.min(x / step | 0, nx - 2), j = Math.min(y / step | 0, nz - 2), u = x / step - i, v = y / step - j, k = j * nx + i; return (a[k] * (1 - u) + a[k + 1] * u) * (1 - v) + (a[k + nx] * (1 - u) + a[k + nx + 1] * u) * v; };
  // the coast: the first land in every column, seen from the sea
  const coast = []; for (let x = 0; x <= w; x += big ? 3 : 2) { let y = 0; while (y < h && pick(hs, x, y) < 0) y += .5; coast.push([x, y]); }

  // paper and washes
  const im = g.createImageData(w, h), px = im.data;
  for (let y = 0, k = 0; y < h; y++) for (let x = 0; x < w; x++, k += 4) {
    const hh = pick(hs, x, y), n = pick(grain, x, y), e = Math.min(x, w - x, y, h - y) / h, old = 1 - .20 * Math.exp(-e * 13) - .035 * Math.max(0, n) + (R() - .5) * .028; let r = PAPER[0], gr = PAPER[1], b = PAPER[2];
    if (hh > 0) {
      const sx = pick(hs, x + step, y) - hh, sy = pick(hs, x, y + step) - hh, shade = Math.max(-.5, Math.min(.5, (sx + sy) * m / step * .55)), k1 = Math.min(1, hh / 34), sand = Math.max(0, 1 - hh / 2.6), t = big ? .62 : .88;
      const c = [218 - 40 * k1 + 20 * sand, 190 - 24 * k1 + 14 * sand, 120 - 28 * k1 + 38 * sand]; r += (c[0] - r) * t; gr += (c[1] - gr) * t; b += (c[2] - b) * t; const s = 1 + shade * (big ? .34 : .5) + n * .05; r *= s; gr *= s; b *= s * .99;
    } else { const t = big ? .42 : .72, f = 1 + n * .10; r += (142 * f - r) * t; gr += (186 * f - gr) * t; b += (180 * f - b) * t; }
    px[k] = r * old; px[k + 1] = gr * old; px[k + 2] = b * old * (.94 + .06 * old); px[k + 3] = 255;
  }
  if (fine > 1) { const c = document.createElement('canvas'); c.width = w; c.height = h; c.getContext('2d').putImageData(im, 0, 0); g.imageSmoothingQuality = 'high'; g.drawImage(c, 0, 0, cv.width, cv.height); } else g.putImageData(im, 0, 0);
  g.save(); g.scale(fine, fine); g.lineCap = g.lineJoin = 'round';

  // a hand that is never quite steady
  const shaky = (p, a) => p.map(([x, y]) => [x + (R() - .5) * a, y + (R() - .5) * a]), trace = (p, close) => { g.beginPath(); g.moveTo(...p[0]); for (let i = 1; i < p.length - 1; i++) g.quadraticCurveTo(...p[i], (p[i][0] + p[i + 1][0]) / 2, (p[i][1] + p[i + 1][1]) / 2); g.lineTo(...p[p.length - 1]); if (close) g.closePath(); };
  const pen = (lw, c, dash = []) => { g.lineWidth = lw; g.strokeStyle = c; g.setLineDash(dash); g.stroke(); }, line = (p, lw, c, dash) => { trace(p); pen(lw, c, dash); }, along = (P, a = 0) => shaky(P.slice(1).flatMap((q, i) => { const p = P[i], n = Math.ceil(Math.hypot(q[0] - p[0], q[1] - p[1]) / 5); return Array.from({ length: n + (i === P.length - 2) }, (_, k) => at(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n)); }), a);
  const sea = () => { g.beginPath(); g.moveTo(0, 0); for (const p of coast) g.lineTo(...p); g.lineTo(w, 0); g.closePath(); g.clip(); };

  // sea: deeper washes towards the coast, lines of the compass, engraved water lines
  g.save(); sea(); g.globalCompositeOperation = 'multiply'; for (const [d, a] of big ? [[74, .13], [48, .15], [26, .17], [11, .20]] : [[26, .22], [12, .30]]) line(shaky(coast, big ? 5 : 2), d, `rgba(96,160,160,${a})`); g.globalCompositeOperation = 'source-over';
  const [cx, cy] = at(-46, -28.4), rr = big ? 37 : 0;
  if (big) {
    for (let k = 0; k < 32; k++) { const a = k / 32 * TAU; line([[cx + Math.cos(a) * rr * 1.1, cy + Math.sin(a) * rr * 1.1], [cx + Math.cos(a) * w, cy + Math.sin(a) * w]], .7, k % 4 ? ink(.10) : k % 8 ? 'rgba(150,50,30,.24)' : ink(.26)); }
    const L = document.createElement('canvas'); L.width = cv.width; L.height = cv.height; const l = L.getContext('2d'); l.scale(fine, fine); l.lineJoin = 'round'; for (const [d, a] of [[25, .22], [18.5, .30], [13, .40], [8.4, .52], [4.6, .66]]) { const p = shaky(coast, 1.1); for (const [o, mode] of [[1.1, 'source-over'], [-1.1, 'destination-out']]) { l.globalCompositeOperation = mode; l.lineWidth = d * 2 + o; l.strokeStyle = o > 0 ? `rgba(38,74,84,${a})` : '#000'; l.beginPath(); p.forEach(q => l.lineTo(...q)); l.stroke(); } }
    g.drawImage(L, 0, 0, w, h);
  }
  g.restore();

  // land: strokes down the slopes, woods on the hills, dots in the sand
  if (big) {
    for (let y = 4; y < h; y += 7) for (let x = 3; x < w; x += 6.4) { const a = x + (R() - .5) * 6, b = y + (R() - .5) * 6, hh = pick(hs, a, b); if (hh < .5) continue; const dx = (pick(hs, a + 3, b) - pick(hs, a - 3, b)) / 6 * m, dy = (pick(hs, a, b + 3) - pick(hs, a, b - 3)) / 6 * m, s = Math.hypot(dx, dy); if (s < .16 || R() > s * 2.6) continue; const l = Math.min(10, 3.4 + s * 5), u = dx / s, v = dy / s, dark = .5 + .5 * (u + v) * .7; line([[a + u * l * .5, b + v * l * .5], [a + v * .6, b - u * .6], [a - u * l * .5, b - v * l * .5]], .55 + Math.min(1, s) * .75, ink(.16 + .34 * dark * Math.min(1, s * 1.5))); }
    g.fillStyle = ink(.42); for (let k = 0; k < 2600; k++) { const [x, y] = coast[R() * coast.length | 0], b = y + 2 + R() * R() * 34, hh = pick(hs, x, Math.min(b, h - 2)); if (hh > .05 && hh < 1.7) g.fillRect(x + R() * 3, b, 1.1, 1.1); }
  }
  // fields: furrows in red earth behind a stone border. Those of the hidden orchard are left out, its orange trees stand for them
  for (const [x, z, a, b, own] of FIELDS) { if (own) continue; const q = shaky([at(x - a, z - b), at(x + a, z - b), at(x + a, z + b), at(x - a, z + b)], big ? 3 : 1); g.beginPath(); q.forEach(p => g.lineTo(...p)); g.closePath(); g.fillStyle = big ? 'rgba(176,100,56,.42)' : 'rgba(170,92,50,.5)'; g.fill(); if (big) for (let i = 1; i < 7; i++) { const f = i / 7, l = (u, v) => [u[0] + (v[0] - u[0]) * f, u[1] + (v[1] - u[1]) * f]; line(shaky([l(q[0], q[3]), at(x, z - b + 2 * b * f), l(q[1], q[2])], 1), .8, 'rgba(110,50,26,.6)'); } g.beginPath(); q.forEach(p => g.lineTo(...p)); g.closePath(); pen(big ? 2.2 : 1.2, ink(.7), big ? [3.4, 1.6] : []); }
  const spots = [...Object.values(SPOTS), ...HUTS, [84, 14], [-150, -12], ...Object.values(INNER).map(([x, z]) => [x, z, 1.35])], far = (x, z, d) => spots.every(s => Math.hypot(s[0] - x, s[1] - z) > d * (s[2] > 1 ? s[2] : 1)) && [PATH, ...TRACKS].every(P => P.every((p, i) => !i || Math.hypot(p[0] - x, p[1] - z) > d * .6));
  const tree = (x, y, k) => { g.beginPath(); g.ellipse(x + 1.6 * k, y + .6 * k, 4.2 * k, 1.3 * k, 0, 0, TAU); g.fillStyle = ink(.18); g.fill(); line([[x, y], [x + .3, y - 3.4 * k]], .9 * k, ink(.75)); g.beginPath(); for (let i = 0; i < 3; i++) g.ellipse(x + (i - 1) * 2.4 * k, y - (4.6 + (i === 1) * 1.5) * k, 2.6 * k, 1.9 * k, 0, 0, TAU); g.fillStyle = 'rgba(104,122,62,.92)'; g.fill(); g.beginPath(); g.arc(x - 1 * k, y - 5.2 * k, 3.6 * k, Math.PI * 1.02, Math.PI * 1.9); pen(.8 * k, ink(.75)); };
  { const T = big ? GROVES.filter((_, i) => i % 3 !== 1).map(o => [o[0], o[1]]) : []; for (let k = 0; k < (big ? 900 : 260); k++) { const x = X0 + 6 + R() * (X1 - X0 - 12), z = 22 + R() * 74, hh = H(x, z); if (hh < 3.4 || fbm(x * .024 + 4, z * .024, 2) < -.02 || !far(x, z, 11) || FIELDS.some(f => Math.abs(x - f[0]) < f[2] + 3 && Math.abs(z - f[1]) < f[3] + 3) || T.some(t => Math.hypot(t[0] - x, t[1] - z) < (big ? 6.4 : 17))) continue; T.push([x, z]); } T.sort((a, b) => a[1] - b[1]).forEach(([x, z]) => tree(...at(x, z), big ? 1.2 : .95)); }

  // coast, ways, carts and feet
  line(shaky(coast, big ? .9 : .3), big ? 2.6 : 2.4, ink(.92)); if (big) line(shaky(coast.map(([x, y]) => [x, y + 2.4]), 1.2), .8, ink(.34));
  for (const P of WAYS) line(along(P), big ? 1.7 : 1.5, ink(big ? .62 : .5), big ? [.1, 5] : [.1, 4]);
  for (const P of TRACKS) { const p = along(P, big ? .8 : 0); line(p, big ? 6 : 4.4, ink(.8)); line(p, big ? 3.8 : 2, 'rgb(240,222,182)'); }
  { const p = along(PATH, big ? 1 : 0); line(p, big ? 7 : 6, 'rgba(243,226,186,.92)'); line(p, big ? 3 : 2.8, 'rgb(142,44,24)', big ? [9, 6.5] : [7, 5]); }

  // the quarry: cut steps in the rock, pools
  { const [a, b, c, d] = TERRACES; for (let k = 0; k < 4; k++) { const z = c + (d - c) * k / 3, p = shaky([at(a, z), at((a * 2 + b) / 3, z), at((a + b * 2) / 3, z), at(b, z)], big ? 1 : 0); if (k < 3 || big) line(p, big ? 1.5 : 1.6, ink(.85)); if (big && k < 3) for (let x = a + R() * 4; x < b; x += 3.4 + R() * 4) line([at(x, z), at(x + .2, z + (d - c) / 3)], .8, ink(.6)); } }
  const box = (x0, x1, z0, z1, fill, lw = big ? 1.4 : 1.3) => { const p = shaky([at(x0, z0), at(x1, z0), at(x1, z1), at(x0, z1)], big ? .8 : 0); g.beginPath(); p.forEach(q => g.lineTo(...q)); g.closePath(); g.fillStyle = fill; g.fill(); pen(lw, ink(.9)); };
  for (const [x0, x1, z0, z1] of POOLS) box(x0 - (big ? .4 : 1), x1 + (big ? .4 : 1), z0 - (big ? .4 : 1), z1 + (big ? .4 : 1), 'rgb(64,158,164)');
  box(JETTY - .9, JETTY + .9, -13.5, 2.5, 'rgb(176,132,84)'); if (big) for (let z = -12; z < 2; z += 1.5) line([at(JETTY - .9, z), at(JETTY + .9, z)], .8, ink(.7));

  // houses as people drew them then: from the front, with a dark side and a small shadow
  const K = big ? 1.22 : 1.06, LW = big ? 1.15 : 1.5, WHITE = 'rgb(252,243,222)', SIDE = 'rgb(208,178,130)', RED = 'rgb(178,82,50)', shape = (p, fill) => { g.beginPath(); p.forEach(([x, y]) => g.lineTo(x + (R() - .5) * .5, y + (R() - .5) * .5)); g.closePath(); if (fill) { g.fillStyle = fill; g.fill(); } pen(LW, ink(.95)); }, rect = (x, y, a, b, fill) => shape([[x, y], [x + a, y], [x + a, y + b], [x, y + b]], fill), dark = (x, y, a, b) => { g.fillStyle = ink(.9); g.fillRect(x, y, a, b); }, bar = (...p) => { g.beginPath(); p.forEach(q => g.lineTo(...q)); pen(LW, ink(.95)); };
  const draw = (x, z, fn, r = 12) => { g.save(); g.translate(...at(x, z)); g.scale(K, K); g.beginPath(); g.ellipse(3, .4, r, 2.6, 0, 0, TAU); g.fillStyle = ink(.20); g.fill(); fn(); g.restore(); };
  const STONE = 'rgb(232,212,170)', WATER = 'rgb(64,158,164)', wet = (...p) => { trace(p); pen(LW * 2.6, ink(.8)); trace(p); pen(LW * 1.5, WATER); };
  // an orange tree: a round crown with a few dots of fruit
  const orange = (x, y, k) => { bar([x, y], [x, y - 4 * k]); g.beginPath(); g.arc(x, y - 6.6 * k, 4 * k, 0, TAU); g.fillStyle = 'rgb(118,136,70)'; g.fill(); pen(LW * .8, ink(.85)); g.fillStyle = 'rgb(222,116,36)'; for (const [a, b] of [[-1.7, -7.6], [1.5, -8.2], [.4, -5.6], [2.2, -5.5], [-1.9, -4.9]]) { g.beginPath(); g.arc(x + a * k, y + b * k, (big ? .85 : 1.1) * k, 0, TAU); g.fill(); } };
  const SIGNS = [
    // Ses Païsses: a bit of wall, one column that stands and one that does not quite
    [...INNER.ruins, 0, () => { shape([[-15, 0], [-15, -8.6], [-11.4, -8.6], [-11.4, -11], [-6.6, -11], [-6.6, -7], [-3, -7], [-3, -3.6], [0, -3.6], [0, 0]], STONE); if (big) { bar([-15, -4.2], [-3, -4.2]); bar([-11.4, -8], [-6.6, -8]); for (const [x, y] of [[-11, 0], [-6, 0], [-12.6, -4.2], [-8.4, -4.2]]) bar([x, y], [x, y - 3.8]); }
      for (const [x, y] of [[2.6, -16.5], [10, -9.4]]) { shape([[x, -1.4], [x + .3, y], [x + (y < -12 ? 3.7 : 2), y - (y < -12 ? 0 : 1.6)], [x + 3.8, y + (y < -12 ? 0 : .8)], [x + 4, -1.4]], WHITE); g.fillStyle = ink(.2); g.fillRect(x + 2.6, y + 1, 1.3, -y - 2.4); rect(x - 1, -1.8, 6, 1.8, STONE); } rect(1.4, -18.8, 6.4, 2.4, STONE); }, 15],
    // the spring: its small vaulted house between pines, and the brook
    [...INNER.spring, 0, () => { tree(-10, -1.5, big ? 2.1 : 1.8); tree(10.5, -2, big ? 2.3 : 2); shape([[-4.6, 0], [-4.6, -5.4], [-2.6, -8], [0, -8.8], [2.6, -8], [4.6, -5.4], [4.6, 0]], WHITE); dark(-1.7, -4.8, 3.4, 3.4); wet([0, -1.6], [.6, 1.6], [-2.6, 3.4], [-1.4, 6]); if (big) tree(-3.6, -9.5, 1.5); }, 14],
    // the orchard: the water wheel with its pots, orange trees on both sides
    [...INNER.orchard, 0, () => { orange(-12.5, -1, 1.15); orange(12.5, -1.6, 1.2); if (big) orange(17.6, 1.6, .95); bar([-7, 0], [0, -8.4], [7, 0]); g.beginPath(); g.arc(0, -8.4, 7.2, 0, TAU); g.fillStyle = 'rgba(214,176,118,.55)'; g.fill(); pen(LW * 1.5, ink(.95)); for (let k = 0; k < 8; k++) { const a = k / 8 * TAU + .2, c = Math.cos(a), q = Math.sin(a); bar([0, -8.4], [c * 7.2, -8.4 + q * 7.2]); if (big || k % 2) { g.beginPath(); g.arc(c * 8.4, -8.4 + q * 8.4, big ? 1.35 : 1.5, 0, TAU); g.fillStyle = RED; g.fill(); pen(LW * .6, ink(.9)); } } g.beginPath(); g.arc(0, -8.4, 1.5, 0, TAU); g.fillStyle = ink(.95); g.fill(); wet([-5, 1.4], [0, 1.9], [5, 1.4]); }, 15],
    [...SPOTS.church, () => { rect(5, -9, 7, 9, SIDE); shape([[5, -9], [12, -9], [8, -14], [1, -15]], RED); shape([[-7, 0], [-7, -9], [-1, -15], [5, -9], [5, 0]], WHITE); rect(-3.4, -20, 5, 5.4, WHITE); bar([-.9, -20], [-.9, -27]); bar([-3.4, -24.6], [1.6, -24.6]); dark(-2.6, -5, 3.2, 5); }, 13],
    [...SPOTS.finca, () => { rect(-2, -13, 8, 5, WHITE); rect(4, -7, 9, 7, SIDE); rect(-11, -9, 15, 9, WHITE); dark(-6, -5, 3, 5); dark(-1, -6, 1.8, 1.8); dark(7, -4.4, 1.6, 1.6); }, 14],
    [...SPOTS.small, () => { rect(3, -6, 6, 6, SIDE); rect(-7, -8, 10, 8, WHITE); dark(-3.4, -4.6, 2.8, 4.6); }, 10],
    [...SPOTS.mill, () => { shape([[-5.4, 0], [-4, -11], [4, -11], [5.4, 0]], WHITE); shape([[-5, -11], [0, -17], [5, -11]], RED); dark(-1.4, -4.6, 2.8, 4.6); for (let k = 0; k < 6; k++) { const a = k / 6 * TAU + .3, c = Math.cos(a) * 9.5, s = Math.sin(a) * 9.5; bar([0, -12.4], [c, -12.4 + s]); if (big) { g.beginPath(); g.moveTo(c * .3, -12.4 + s * .3); g.lineTo(c, -12.4 + s); g.lineTo(c * .9 - s * .3, -12.4 + s * .9 + c * .3); g.closePath(); g.fillStyle = 'rgba(252,243,222,.9)'; g.fill(); pen(LW * .6, ink(.8)); } } }, 8],
    [-150, -12, 0, () => { shape([[-8.4, 0], [-6.8, -18], [6.8, -18], [8.4, 0]], 'rgb(226,192,140)'); g.fillStyle = ink(.20); g.fillRect(1.6, -17.4, 5.2, 17); rect(-8.2, -22, 16.4, 4.4, 'rgb(226,192,140)'); for (const x of [-8.2, -2, 4.2]) rect(x, -25, 4, 3.2, 'rgb(226,192,140)'); dark(-1.8, -6, 3.4, 6); dark(-1, -13, 1.8, 2.6); }, 12],
    [84, 14, 0, () => { bar([-8, 0], [-8, -6]); bar([8, 0], [8, -6]); rect(-5, -3.6, 10, 3.6, SIDE); shape([[-12, -5.4], [-6, -12], [6, -12], [12, -5.4]], 'rgb(214,168,86)'); if (big) for (const x of [-7, -3.5, 0, 3.5, 7]) bar([x * .75, -11], [x, -6]); }, 12],
    ...(big ? HUTS : [[102, 4]]).map(([x, z]) => [x, z, 0, () => { const k = big ? 1 : 1.5; shape([[-4 * k, 0], [-4 * k, -4 * k], [0, -7 * k], [4 * k, -4 * k], [4 * k, 0]], 'rgb(206,158,104)'); dark(-1.7 * k, -3.4 * k, 3.4 * k, 3.4 * k); }, 5])];
  SIGNS.sort((a, b) => a[1] - b[1]).forEach(([x, z, , fn, r]) => draw(x, z, fn, r));

  if (big) {
    const text = (s, x, y, size, o = {}) => { g.save(); g.translate(x, y); g.rotate(o.turn || 0); g.font = o.bold ? `400 ${size}px "Pirata One", Georgia, serif` : `italic 400 ${size}px Grenze, Georgia, serif`; g.textAlign = 'center'; g.fillStyle = o.c || ink(.88); let a = -(s.length - 1) / 2 * (o.gap || 0); if (o.gap) for (const c of s) { g.fillText(c, a, 0); a += o.gap; } else g.fillText(s, 0, 0); g.restore(); };
    // Es Vedrà as it is seen from the beach
    { const [x, y] = at(36, -25.4), k = 1.12, P = [[-37, 0], [-31, -7], [-26, -9], [-21, -21], [-16, -26], [-12, -38], [-7, -44], [-3, -51], [1, -46], [4, -41], [8, -36], [12, -25], [17, -19], [22, -9], [30, -5], [36, 0]], Q = [[40, 0], [45, -8], [50, -11], [57, -7], [64, 0]];
      g.save(); g.translate(x, y); g.scale(k, k); for (const p of [P, Q]) { g.beginPath(); p.forEach(q => g.lineTo(...q)); g.closePath(); g.fillStyle = 'rgb(224,196,146)'; g.fill(); g.save(); g.clip(); for (let i = 0; i < 90; i++) { const a = -34 + R() * 98, b = -R() * 46, dir = a > (p === P ? -3 : 50) ? 1 : -1, l = 4 + R() * 9; line([[a, b], [a + dir * l * .28, b + l * .5], [a + dir * l * .42, b + l]], .8, ink(dir > 0 ? .62 : .26)); } g.restore(); trace(shaky(p, .8)); pen(1.5, ink(.95)); } for (let i = 0; i < 9; i++) { const a = -44 + i * 13 + R() * 4; line([[a, 2 + i % 3 * 2.4], [a + 5, 1.2 + i % 3 * 2.4], [a + 10, 2.2 + i % 3 * 2.4]], 1, 'rgba(38,74,84,.7)'); } g.restore(); text('Es Vedrà', x + 62, y - 34, 17); }
    // compass, north is up
    { g.save(); g.translate(cx, cy); g.beginPath(); g.arc(0, 0, rr, 0, TAU); g.fillStyle = 'rgba(240,222,182,.86)'; g.fill(); pen(1.4, ink(.9)); g.beginPath(); g.arc(0, 0, rr - 4, 0, TAU); pen(.7, ink(.8)); for (let k = 0; k < 32; k++) { const a = k / 32 * TAU, c = Math.cos(a), s = Math.sin(a); g.beginPath(); g.moveTo(c * rr, s * rr); g.lineTo(c * (rr - 4), s * (rr - 4)); pen(1, ink(.8)); }
      for (const [n, o, r1, r2] of [[4, Math.PI / 4, rr * .70, 6], [4, 0, rr * .96, 7.4]]) for (let k = 0; k < n; k++) { const a = k / n * TAU + o; for (const s of [-1, 1]) { g.beginPath(); g.moveTo(0, 0); g.lineTo(Math.cos(a) * r1, Math.sin(a) * r1); g.lineTo(Math.cos(a + s * Math.PI / n) * r2, Math.sin(a + s * Math.PI / n) * r2); g.closePath(); g.fillStyle = s > 0 ? (o ? 'rgb(168,64,38)' : 'rgb(58,34,18)') : 'rgb(246,232,200)'; g.fill(); pen(.7, ink(.9)); } }
      g.fillStyle = 'rgb(168,64,38)'; g.beginPath(); g.moveTo(0, -rr - 13); g.quadraticCurveTo(5, -rr - 6, 0, -rr + 1); g.quadraticCurveTo(-5, -rr - 6, 0, -rr - 13); g.fill(); for (const s of [-1, 1]) { g.beginPath(); g.moveTo(0, -rr - 2); g.quadraticCurveTo(s * 7, -rr - 11, s * 8, -rr - 4); pen(1.6, 'rgb(168,64,38)'); } g.restore(); }
    // a boat with a lateen sail and a fish that looks at it
    { const [x, y] = at(-196, -35.6); g.save(); g.translate(x, y); g.scale(1.25, 1.25); shape([[-15, -3], [-12, 3], [11, 3], [17, -5], [10, -2.4], [-9, -1.6]], 'rgb(168,64,38)'); bar([-1, -2], [1, -21]); shape([[-12, -8], [15, -30], [13, -6]], WHITE); for (const o of [0, 1, 2]) line([[-20 + o * 13, 6 + o % 2 * 2], [-15 + o * 13, 5 + o % 2 * 2], [-9 + o * 13, 6.4 + o % 2 * 2]], 1, 'rgba(38,74,84,.75)'); g.restore();
      const [a, b] = at(-262, -34.6); g.save(); g.translate(a, b); trace([[-15, 3], [-8, -7], [4, -8], [13, 0], [17, 3]]); pen(1.5, ink(.85)); bar([-2, -7.6], [2, -13], [5, -7.4]); shape([[-15, 3], [-23, -4], [-20, 3], [-24, 7]], WHITE); dark(8, -3.4, 1.8, 1.8); line([[-22, 7], [-10, 5], [2, 7.4], [14, 5.4], [24, 7]], 1, 'rgba(38,74,84,.75)'); g.restore(); }
    // title and scale, in the open sea where nothing else is drawn
    { const [x, y] = at(110, -34.8), a = 88, b = 31; g.save(); g.translate(x, y); g.beginPath(); g.moveTo(-a, -b + 6); g.bezierCurveTo(-a * .5, -b - 5, a * .5, -b + 9, a, -b); g.bezierCurveTo(a + 5, -b * .3, a - 5, b * .4, a, b - 3); g.bezierCurveTo(a * .4, b + 6, -a * .5, b - 7, -a, b); g.bezierCurveTo(-a - 5, b * .3, -a + 5, -b * .4, -a, -b + 6); g.fillStyle = 'rgb(243,227,189)'; g.fill(); pen(1.8, ink(.9)); for (const s of [-1, 1]) { g.beginPath(); g.arc(s * a, s * -b * .86, 6, s > 0 ? -1.4 : 1.7, s > 0 ? 3.6 : 6.7); pen(1.5, ink(.9)); }
      g.restore(); text('CALA D’HORT', x, y - 5, 19, { bold: 1 }); text('Eivissa · 1712', x, y + 12, 14, { c: 'rgb(142,44,24)' }); const u = 10 * m; for (let k = 0; k < 5; k++) { g.beginPath(); g.rect(x + (k - 2.5) * u, y + 18, u, 4); g.fillStyle = k % 2 ? 'rgb(246,232,200)' : ink(.9); g.fill(); pen(.8, ink(.9)); } }
    // frame with a scale of 10 metres
    const round = (d, r) => { g.beginPath(); g.moveTo(d + r, d); g.arcTo(w - d, d, w - d, h - d, r); g.arcTo(w - d, h - d, d, h - d, r); g.arcTo(d, h - d, d, d, r); g.arcTo(d, d, w - d, d, r); g.closePath(); }; g.lineCap = 'butt'; round(15, 14); pen(5.4, ink(.9)); round(15, 14); pen(3.6, 'rgb(240,222,182)'); round(15, 14); pen(3.6, ink(.85), [10 * m, 10 * m]); round(20.5, 9); pen(.9, ink(.8));      // (its edge is torn off by display.tear)
  } else { const t = g.createLinearGradient(0, 0, 0, h); t.addColorStop(0, 'rgba(60,36,18,.22)'); t.addColorStop(.12, 'rgba(60,36,18,0)'); t.addColorStop(.88, 'rgba(60,36,18,0)'); t.addColorStop(1, 'rgba(60,36,18,.28)'); g.fillStyle = t; g.fillRect(0, 0, w, h); }
  g.restore(); return g.getImageData(0, 0, cv.width, cv.height);
}
