// The mosaic of Ses Païsses: the dancing god Bes in a round of little stones. Calculated, no picture file.
// The same stones lie on the floor in the world (gfx/ruins.js) and on the card where the floor is put together (places/ruins.js).
// First the drawing in flat colours, then a stone for every place: rows around the middle, each stone with the colour the drawing has there, no two quite alike.
const { sin, cos, floor, round, min, max, hypot, atan2, PI } = Math, TAU = PI * 2, clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
// where the rings that turn begin and end (1 = the whole round). Inside the first and outside the last nothing turns
export const RINGS = [.22, .43, .64, .86];
const ROWS = 100;      // rows of stones from the middle to the edge
const C = { ground: '#eadfc6', line: '#2a2f38', red: '#a63f28', wine: '#74261f', ochre: '#d3963a', gold: '#e2b562', skin: '#dba574', shade: '#985c34', blue: '#47788f', green: '#6f7d44', white: '#f8f3e6' };

/* ================= the drawing ================= */
// x to the right, y down, the round has the radius 1
function drawing(size) {
  const cv = document.createElement('canvas'); cv.width = cv.height = size; const g = cv.getContext('2d', { willReadFrequently: true }); g.scale(size / 2, size / 2); g.translate(1, 1); g.lineJoin = g.lineCap = 'round';
  const shape = (pts, fill, line = C.line, w = .02) => { g.beginPath(); pts.forEach((p, i) => i ? p.length > 2 ? g.quadraticCurveTo(...p) : g.lineTo(...p) : g.moveTo(...p)); g.closePath(); if (fill) { g.fillStyle = fill; g.fill(); } if (line) { g.strokeStyle = line; g.lineWidth = w; g.stroke(); } },
    oval = (x, y, rx, ry, fill, line, w = .02, turn = 0) => { g.beginPath(); g.ellipse(x, y, rx, ry, turn, 0, TAU); if (fill) { g.fillStyle = fill; g.fill(); } if (line) { g.strokeStyle = line; g.lineWidth = w; g.stroke(); } },
    stroke = (pts, colour, w) => { g.beginPath(); pts.forEach((p, i) => i ? p.length > 2 ? g.quadraticCurveTo(...p) : g.lineTo(...p) : g.moveTo(...p)); g.strokeStyle = colour; g.lineWidth = w; g.stroke(); },
    // an arm or a leg: dark first, the skin on top, so the outline runs around the joint as well
    limb = (pts, w) => { stroke(pts, C.line, w + .04); stroke(pts, C.skin, w); };
  g.fillStyle = C.ground; g.fillRect(-1, -1, 2, 2);
  // the frame: a running wave between two bands
  g.fillStyle = C.red; g.beginPath(); g.arc(0, 0, 1.5, 0, TAU); g.arc(0, 0, .975, 0, TAU, true); g.fill();
  oval(0, 0, .872, .872, null, C.line, .022); oval(0, 0, .966, .966, null, C.line, .02);
  for (let i = 0, n = 22; i < n; i++) { const at = (t, h) => { const a = (i + t) / n * TAU, r = .958 - h * .076; return [cos(a) * r, sin(a) * r]; }; g.beginPath(); [[-.04, 0], [.14, .3], [.34, .72], [.56, .98], [.82, 1], [.98, .78], [.94, .5], [.76, .42], [.7, .62], [.56, .5], [.6, .22], [.8, .06], [.96, 0]].forEach(([t, h], k) => g[k ? 'lineTo' : 'moveTo'](...at(t, h))); g.closePath(); g.fillStyle = C.line; g.fill(); }
  // flowers and signs around him: the sign of the goddess Tanit, the moon with the sun
  for (const [x, y, c] of [[-.44, -.58, C.red], [.44, -.58, C.red], [-.6, .47, C.blue], [.6, .47, C.blue]]) { for (let i = 0; i < 6; i++) { const a = i / 6 * TAU; oval(x + cos(a) * .052, y + sin(a) * .052, .034, .021, c, null, 0, a); } oval(x, y, .024, .024, C.gold); }
  shape([[-.755, .07], [-.68, .22], [-.83, .22]], C.red); stroke([[-.835, .05], [-.675, .05]], C.line, .026); stroke([[-.835, .05], [-.835, .005]], C.line, .024); stroke([[-.675, .05], [-.675, .005]], C.line, .024); oval(-.755, -.02, .04, .04, C.gold, C.line);
  g.beginPath(); g.arc(.75, .05, .1, 0, PI); g.quadraticCurveTo(.75, .12, .85, .05); g.closePath(); g.fillStyle = C.blue; g.fill(); g.strokeStyle = C.line; g.lineWidth = .018; g.stroke(); oval(.75, -.03, .05, .05, C.gold, C.line);

  // the crown of feathers
  for (const [i, c] of [[-2, C.red], [2, C.red], [-1, C.blue], [1, C.blue], [0, C.ochre]]) { const a = i * .235, s = sin(a), k = -cos(a), at = (d, r) => [s * r - k * d * -1, k * r + s * d]; const tip = i ? .8 : .83;
    shape([at(-.045, .24), at(-.085, .62), [...at(-.105, tip), ...at(0, tip)], [...at(.105, tip), ...at(.085, .62)], at(.045, .24)], c); stroke([at(0, .3), at(0, tip - .07)], C.white, .016); for (const q of [.46, .56, .66]) for (const e of [-1, 1]) stroke([at(0, q - .03), at(e * .05, q + .02)], C.white, .011); }
  // the tail of his lion skin
  stroke([[0, .6], [.02, .72], [-.07, .79, -.02, .8]], C.line, .05); stroke([[0, .6], [.02, .72], [-.07, .79, -.02, .8]], C.ochre, .022);
  // legs: one stands, one dances
  limb([[-.1, .6], [-.33, .62, -.27, .7], [-.21, .78]], .085); limb([[-.21, .795], [-.33, .81]], .05); limb([[.1, .6], [.36, .5, .37, .59], [.3, .7]], .085); limb([[.3, .71], [.38, .775]], .05);
  // body, arms, what he holds
  shape([[-.23, .24], [-.27, .4, -.19, .5], [0, .62, .19, .5], [.27, .4, .23, .24]], C.skin); oval(0, .47, .13, .085, C.gold, null); stroke([[-.17, .345], [-.09, .4, -.02, .35]], C.shade, .018); stroke([[.17, .345], [.09, .4, .02, .35]], C.shade, .018); oval(0, .475, .013, .013, C.line);
  shape([[-.2, .52], [0, .58, .2, .52], [.25, .63], [.12, .69], [.05, .63], [0, .68], [-.05, .63], [-.12, .69], [-.25, .63]], C.ochre); for (const [x, y] of [[-.17, .6], [-.1, .625], [.1, .625], [.17, .6], [0, .605], [-.05, .585], [.06, .585]]) oval(x, y, .012, .012, C.line);
  shape([[-.545, .16], [-.465, .15], [-.485, -.12], [-.5, -.34, -.58, -.34], [-.67, -.33, -.63, -.12]], C.shade); for (const [x, y] of [[-.6, -.24], [-.545, -.2], [-.585, -.13], [-.54, -.08]]) oval(x, y, .013, .013, C.gold);
  limb([[-.21, .31], [-.47, .41, -.46, .3], [-.5, .09]], .085); oval(-.505, .06, .05, .045, C.skin, C.line);
  { const snake = [[.6, .3], [.7, .2, .58, .14], [.44, .06, .53, -.04], [.64, -.14, .53, -.22], [.44, -.3, .56, -.36]]; stroke(snake, C.line, .085); stroke(snake, C.green, .048); for (const [x, y] of [[.6, .22], [.505, .03], [.585, -.13], [.49, -.26]]) oval(x, y, .012, .012, C.gold); oval(.58, -.365, .06, .036, C.green, C.line, .018, .15); oval(.595, -.375, .011, .011, C.white); stroke([[.64, -.355], [.69, -.35]], C.red, .014); }
  limb([[.21, .31], [.47, .41, .46, .3], [.5, .09]], .085); oval(.505, .06, .05, .045, C.skin, C.line);
  for (const s of [-1, 1]) { oval(s * .47, .29, .062, .02, C.gold, C.line, .014, s * .5); }

  // the head: a mane like a lion, a beard, the tongue out
  const lock = (a, r0, r1, w, c) => { const s = sin(a), k = -cos(a), at = (d, r) => [s * r + k * d, k * r - s * d]; shape([at(-w, r0), [...at(-w * 1.2, (r0 + r1) / 2), ...at(w * .4, r1)], [...at(w * 1.1, (r0 + r1) / 2), ...at(w, r0)]], c, C.line, .015); };
  for (let i = 0; i < 22; i++) { const a = (i + .5) / 22 * TAU, low = max(0, -cos(a)); lock(a, .13, .275 + .075 * low, .042, i % 2 ? C.ochre : C.shade); }
  for (const s of [-1, 1]) { oval(s * .225, -.12, .05, .06, C.skin, C.line, .018, s * .4); oval(s * .225, -.115, .02, .028, C.wine, null, 0, s * .4); }
  oval(0, 0, .185, .18, C.skin, C.line, .018);
  for (const s of [-1, 1]) { stroke([[s * .03, -.075], [s * .09, -.125, s * .15, -.07]], C.line, .028); oval(s * .082, -.035, .05, .033, C.white, C.line, .014); oval(s * .078, -.033, .02, .024, C.line); stroke([[s * .05, .045], [s * .12, .05, s * .13, .02]], C.shade, .016); }
  shape([[-.018, -.05], [-.05, .035], [0, .062, .05, .035], [.018, -.05]], C.gold, C.shade, .014); oval(-.024, .036, .011, .008, C.line); oval(.024, .036, .011, .008, C.line);
  shape([[-.1, .078], [0, .1, .1, .078], [.08, .15, 0, .152], [-.08, .15, -.1, .078]], C.wine, C.line, .014); shape([[-.075, .09], [0, .106, .075, .09], [.06, .118], [-.06, .118]], C.white, null); shape([[-.04, .12], [-.045, .21, 0, .212], [.045, .21, .04, .12]], C.red, C.line, .013); stroke([[0, .135], [0, .185]], C.wine, .012);
  stroke([[-.02, .068], [-.09, .066, -.14, .1]], C.line, .024); stroke([[.02, .068], [.09, .066, .14, .1]], C.line, .024);
  // the band of the crown
  shape([[-.17, -.175], [0, -.235, .17, -.175], [.185, -.245], [0, -.305, -.185, -.245]], C.gold, C.line, .018); for (let i = -3; i <= 3; i++) oval(i * .047, -.25 - .016 + i * i * .0052, .013, .013, i % 2 ? C.red : C.blue);
  return g.getImageData(0, 0, size, size);
}

/* ================= the stones ================= */
const hash = (a, b) => { let h = Math.imul(a + 1, 374761393) ^ Math.imul(b + 7, 668265263); h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) >>> 0) / 4294967296; };
let plan = null;
function stones() {
  if (plan) return plan; const W = 720, d = drawing(W).data, first = [], many = [], turn = []; let n = 0; for (let k = 0; k < ROWS; k++) { first.push(n); many.push(max(3, round(TAU * (k + .5)))); turn.push(hash(k, 3)); n += many[k]; }
  const rgb = new Uint8Array(n * 3), dim = new Uint8Array(n);
  for (let k = 0; k < ROWS; k++) for (let i = 0; i < many[k]; i++) {
    const a = (i + turn[k]) / many[k] * TAU, r = (k + .5) / ROWS, x = floor((1 + cos(a) * r) * W / 2), y = floor((1 + sin(a) * r) * W / 2), q = (y * W + x) * 4, o = first[k] + i, h = hash(k, i), h2 = hash(i, k + 200), pale = (d[q] + d[q + 1] + d[q + 2]) / 765, l = 1 + (h - .5) * (pale > .75 ? .2 : .34), w = (h2 - .5) * .1;
    // no quarry gives the same colour twice: some stones are warmer, some cooler, a few are simply wrong
    const odd = hash(k + 50, i) > .985 ? .8 : 1; rgb[o * 3] = clamp(d[q] * l * (1 + w) * odd, 0, 255); rgb[o * 3 + 1] = clamp(d[q + 1] * l * odd, 0, 255); rgb[o * 3 + 2] = clamp(d[q + 2] * l * (1 - w) * odd, 0, 255); dim[o] = h2 * 255;
  }
  return plan = { first, many, turn, rgb };
}
const soft = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
// lays the round into a picture. r: its radius in pixels, inner and outer: only this part of it (0..1), bare(x, y): 1 where the stones are missing and only the mortar with their marks is left
export function layStones(img, cx, cy, r, { inner = 0, outer = 1, bare = null, fresh = 1 } = {}) {
  const { first, many, turn, rgb } = stones(), { width: W, height: Hh, data: d } = img, cell = r / ROWS, gap = min(.8, cell * .13), x0 = max(0, floor(cx - r)), x1 = min(W, Math.ceil(cx + r)), y0 = max(0, floor(cy - r)), y1 = min(Hh, Math.ceil(cy + r));
  for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) {
    const X = x + .5 - cx, Y = y + .5 - cy, q = hypot(X, Y) / r; if (q >= outer + .7 / r || q < inner - .7 / r) continue;
    const edge = min(clamp((outer - q) * r + .5), inner ? clamp((q - inner) * r + .5) : 1); if (edge <= 0) continue;
    const s = min(q, .9999) * ROWS, k = floor(s), f = s - k, a = ((atan2(Y, X) / TAU + 1) * many[k] - turn[k] + .5) % many[k], i = floor(a) % many[k], e = a - floor(a), o = (first[k] + i) * 3, h = hash(k, i + 900),
      j = min(min(f, 1 - f) * cell, min(e, 1 - e) * TAU * (k + .5) / many[k] * cell), body = soft(0, gap * 2, j - gap * (.1 + .7 * h)), m = bare ? bare(X / r, Y / r) : 0, gone = m > h * .5 + .25 ? 1 : 0, p = (y * W + x) * 4;
    // light from the upper left on every stone, the joints are full of fine sand
    const lit = 1 + (.5 - f) * .07 + (.5 - e) * .05; let R, G, B; if (gone) { const g = .82 + .1 * body + .1 * (hash(x, y) - .5); R = 150 * g; G = 126 * g; B = 98 * g; } else { const g = lit * fresh; R = 168 + (rgb[o] * g - 168) * body; G = 147 + (rgb[o + 1] * g - 147) * body; B = 116 + (rgb[o + 2] * g - 116) * body; }
    const A = edge, old = d[p + 3] / 255 * (1 - A), T = A + old; d[p] = (R * A + d[p] * old) / T; d[p + 1] = (G * A + d[p + 1] * old) / T; d[p + 2] = (B * A + d[p + 2] * old) / T; d[p + 3] = T * 255;
  }
  return img;
}
// A Punic pavement: mortar red with crushed pots, white stones set into it like a net of lozenges. Repeats after NET pixels
export const NET = 144;
export function layNet(img) {
  const { width: W, height: Hh, data: d } = img, dots = []; for (let i = 0; i < 12; i++) dots.push([i * 12, i * 12], [i * 12, (NET - i * 12) % NET], [i * 12, (i * 12 + 72) % NET], [i * 12, (NET - i * 12 + 72) % NET]);
  const net = new Uint8Array(NET * NET * 3); for (let y = 0; y < NET; y++) for (let x = 0; x < NET; x++) {
    let q = 9; dots.forEach(([a, b], n) => { const dx = (x - a + NET * 1.5) % NET - NET / 2, dy = (y - b + NET * 1.5) % NET - NET / 2, t = .785 + (hash(n, 5) - .5) * .5, c = cos(t), s = sin(t); q = min(q, max(Math.abs(dx * c + dy * s), Math.abs(dy * c - dx * s))); });
    const w = soft(3.4, 2.4, q), h = hash(x, y), pot = hash(x >> 1, (y >> 1) + 500), k = .95 + .1 * h, o = (y * NET + x) * 3, base = pot > .95 ? [160, 102, 80] : pot < .05 ? [206, 176, 148] : [186, 139, 113], ring = 1 - .16 * soft(4.6, 3.2, q) * (1 - w);
    for (let c = 0; c < 3; c++) net[o + c] = clamp((base[c] * k * ring) * (1 - w) + [236, 226, 204][c] * (.95 + .1 * h) * w, 0, 255); }
  for (let y = 0; y < Hh; y++) for (let x = 0; x < W; x++) { const p = (y * W + x) * 4, o = ((y % NET) * NET + x % NET) * 3; d[p] = net[o]; d[p + 1] = net[o + 1]; d[p + 2] = net[o + 2]; d[p + 3] = 255; }
  return img;
}
