/* Grandfather's chart, drawn by code: parchment, ink and a coast that is only finished where the player has been.
   The same drawing feeds the compass map, the big map and the last page. */
const INK = '#4a2c17', RED = '#9c3a1f', SEA = '#5d8f98';
// outline of the rock as seen from the beach
const ROCK = [[-96.3, 0], [-87.7, 6.2], [-77.4, 24.8], [-67.1, 47.1], [-56.8, 68.2], [-46.4, 89.3], [-37.8, 106.6], [-28.4, 122.8], [-18.9, 137.6], [-10.3, 148.8], [-3.4, 157.5], [1.7, 155], [7.7, 146.3], [12.9, 150], [18.9, 135.2], [25.8, 124], [32.7, 116.6], [40.4, 99.2], [49.9, 76.9], [60.2, 54.6], [72.2, 31], [84.3, 11.2], [96.3, 0]];
function rng(s) { return () => (s = (s * 16807) % 2147483647) / 2147483647; }
export function parchment(g, W, H, seed = 3) {
  const R = rng(seed), u = Math.max(W, H) / 900, grd = g.createRadialGradient(W * .5, H * .45, Math.min(W, H) * .15, W * .5, H * .5, Math.max(W, H) * .75); grd.addColorStop(0, '#f0e0b6'); grd.addColorStop(.7, '#e4cd98'); grd.addColorStop(1, '#c9a868'); g.fillStyle = grd; g.fillRect(0, 0, W, H);
  for (let i = 0; i < 14; i++) { const x = R() * W, y = R() * H, r = (40 + R() * 150) * u, c = g.createRadialGradient(x, y, 0, x, y, r); c.addColorStop(0, `rgba(150,105,50,${.05 + R() * .07})`); c.addColorStop(1, 'rgba(150,105,50,0)'); g.fillStyle = c; g.fillRect(x - r, y - r, 2 * r, 2 * r); }
  g.lineWidth = Math.max(.6, .8 * u); for (let i = 0; i < 260; i++) { const x = R() * W, y = R() * H, l = (6 + R() * 26) * u, a = R() * .5 - .25; g.strokeStyle = R() < .5 ? `rgba(110,75,35,${.05 + R() * .08})` : `rgba(255,248,220,${.1 + R() * .15})`; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke(); }
  for (const f of W > H ? [[1 / 3, 1], [2 / 3, 1]] : [[1 / 3, 0], [2 / 3, 0]]) { const v = f[1]; for (const [o, c] of [[-1, 'rgba(255,250,225,.5)'], [1, 'rgba(95,62,28,.22)']]) { g.strokeStyle = c; g.lineWidth = 1.6 * u; g.beginPath(); if (v) { g.moveTo(W * f[0] + o * u, 0); g.lineTo(W * f[0] + o * u, H); } else { g.moveTo(0, H * f[0] + o * u); g.lineTo(W, H * f[0] + o * u); } g.stroke(); } }
  g.save(); g.strokeStyle = 'rgba(92,56,22,.5)'; g.lineWidth = 10 * u; g.shadowColor = 'rgba(70,40,14,.8)'; g.shadowBlur = 26 * u; g.strokeRect(-5 * u, -5 * u, W + 10 * u, H + 10 * u); g.restore();
}
export function rock(g, cx, base, w, { hatch = true, fill = '#e9d6a6' } = {}) {
  const k = w / 192.6, P = ROCK.map(([a, b]) => [cx + a * k, base - b * k]), path = () => { g.beginPath(); P.forEach(([a, b], i) => i ? g.lineTo(a, b) : g.moveTo(a, b)); };
  path(); g.closePath(); g.fillStyle = fill; g.fill(); g.strokeStyle = INK; g.lineJoin = 'round'; g.lineWidth = Math.max(1.1, w * .014); path(); g.stroke();
  if (!hatch) return; const R = rng(11); g.lineWidth = Math.max(.6, w * .006);
  for (let i = 1; i < P.length - 1; i++) { const [a, b] = P[i], len = (base - b) * (.35 + R() * .4), lean = (a - cx) / w * .5; for (let q = 0; q < (a > cx ? 4 : 2); q++) { const x = a + (q - 1.5) * w * .012, y = b + w * .02 + q * w * .008; g.globalAlpha = .75; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + len * lean * .4, y + len * .5, x + len * lean, y + len * (1 - q * .16)); g.stroke(); } } g.globalAlpha = 1;
}
export function rose(g, x, y, r, col = INK) {
  g.save(); g.translate(x, y); g.strokeStyle = col; g.lineWidth = Math.max(.8, r * .035); g.beginPath(); g.arc(0, 0, r * .74, 0, 7); g.stroke(); g.beginPath(); g.arc(0, 0, r * .66, 0, 7); g.stroke();
  for (let i = 0; i < 16; i++) { const a = i / 16 * Math.PI * 2, l = i % 4 === 0 ? r : i % 2 === 0 ? r * .72 : r * .46, w = r * (i % 4 === 0 ? .15 : .1); g.save(); g.rotate(a); g.beginPath(); g.moveTo(0, -l); g.lineTo(w, -w); g.lineTo(0, 0); g.closePath(); g.fillStyle = i % 4 === 0 ? RED : col; g.fill(); g.beginPath(); g.moveTo(0, -l); g.lineTo(-w, -w); g.lineTo(0, 0); g.closePath(); g.fillStyle = '#f3e4bd'; g.fill(); g.stroke(); g.restore(); }
  g.restore();
}
export function lizard(g, x, y, s, col = '#2f7f8c') {   // s = body length
  g.save(); g.translate(x, y); g.scale(s / 100, s / 100); g.fillStyle = col; g.strokeStyle = INK; g.lineWidth = 2.2; g.lineJoin = g.lineCap = 'round';
  g.beginPath(); g.moveTo(-62, -10); g.quadraticCurveTo(-50, -26, -34, -16); g.quadraticCurveTo(-6, -22, 24, -9); g.quadraticCurveTo(62, 4, 84, -14); g.quadraticCurveTo(100, -30, 118, -20); g.quadraticCurveTo(102, -20, 92, -6); g.quadraticCurveTo(66, 22, 22, 9); g.quadraticCurveTo(-10, 16, -34, 6); g.quadraticCurveTo(-54, 10, -62, -10); g.fill(); g.stroke();
  for (const [a, b, c, d, e, f] of [[-24, 8, -34, 26, -46, 25], [-20, -17, -24, -33, -36, -35], [14, 9, 14, 26, 2, 31], [16, -10, 24, -25, 14, -34]]) { g.lineWidth = 7; g.strokeStyle = INK; g.beginPath(); g.moveTo(a, b); g.quadraticCurveTo(c, d, e, f); g.stroke(); g.lineWidth = 3.6; g.strokeStyle = col; g.stroke(); }
  g.fillStyle = '#f2d27a'; g.beginPath(); g.arc(-50, -12, 3.6, 0, 7); g.fill(); g.fillStyle = INK; g.beginPath(); g.arc(-50.5, -12, 1.7, 0, 7); g.fill(); g.strokeStyle = 'rgba(20,50,60,.5)'; g.lineWidth = 1.6; g.beginPath(); g.moveTo(-34, -8); g.quadraticCurveTo(0, -12, 30, 0); g.stroke(); g.restore();
}
export function makeChart({ H, distPath, t, found, done }) {
  const X0 = -312, X1 = 162, Z0 = -112, Z1 = 102, ST = 2, NX = (X1 - X0) / ST + 1, NZ = (Z1 - Z0) / ST + 1; let hs = null, small = null, dirty = true; const segs = {};
  const grid = () => { if (!hs) { hs = new Float32Array(NX * NZ); for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++) hs[j * NX + i] = H(X0 + i * ST, Z0 + j * ST); } return hs; };
  function contour(lv) {   // marching squares, slightly unsteady like a pen
    if (segs[lv]) return segs[lv]; const h = grid(), out = [], P = (i, j, a, b) => { const k = (lv - a) / (b - a || 1e-6); return k; };
    for (let j = 0; j < NZ - 1; j++) for (let i = 0; i < NX - 1; i++) { const a = h[j * NX + i], b = h[j * NX + i + 1], c = h[(j + 1) * NX + i + 1], d = h[(j + 1) * NX + i], q = []; if ((a > lv) !== (b > lv)) q.push([i + P(0, 0, a, b), j]); if ((b > lv) !== (c > lv)) q.push([i + 1, j + P(0, 0, b, c)]); if ((d > lv) !== (c > lv)) q.push([i + P(0, 0, d, c), j + 1]); if ((a > lv) !== (d > lv)) q.push([i, j + P(0, 0, a, d)]); for (let k = 0; k + 1 < q.length; k += 2) out.push(X0 + q[k][0] * ST, Z0 + q[k][1] * ST, X0 + q[k + 1][0] * ST, Z0 + q[k + 1][1] * ST); }
    return segs[lv] = out;
  }
  const PATHPTS = []; const ZONES = [[X0, -238, 'quarry'], [-238, -195, 'path'], [-195, -128, 'tower'], [-128, -55, 'path'], [-55, 60, 'beach'], [60, X1, 'bar']];
  function draw(g, W, Ht, tall, u0) {
    const at = tall ? (x, z) => [W * (1 - (z - Z0) / (Z1 - Z0)), Ht * (x - X0) / (X1 - X0)] : (x, z) => [W * (x - X0) / (X1 - X0), Ht * (z - Z0) / (Z1 - Z0)], u = (tall ? Ht : W) / (X1 - X0), lw = v => Math.max(.7, v * u);
    parchment(g, W, Ht);
    const ink = document.createElement('canvas'); ink.width = W; ink.height = Ht; const q = ink.getContext('2d'), h = grid(); q.lineCap = q.lineJoin = 'round';
    // washes: sea near the coast, land by height
    const sm = document.createElement('canvas'); sm.width = tall ? NZ : NX; sm.height = tall ? NX : NZ; const sg = sm.getContext('2d'), im = sg.createImageData(sm.width, sm.height);
    for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++) { const v = h[j * NX + i], o = 4 * (tall ? i * sm.width + (NZ - 1 - j) : j * NX + i); let c; if (v < 0) { const a = Math.max(0, 1 + v / 9); c = [92, 146, 156, 40 + 105 * a * a]; } else if (v < .8) c = [238, 212, 150, 210]; else { const k = Math.min(1, v / 36), e = i < NX - 1 && j ? Math.max(-1, Math.min(1, (h[(j - 1) * NX + i + 1] - v) * .5)) : 0; c = [186 - 38 * k + e * 26, 166 - 40 * k + e * 24, 96 - 18 * k + e * 16, 150]; } im.data.set(c, o); }
    sg.putImageData(im, 0, 0); q.imageSmoothingEnabled = true; q.imageSmoothingQuality = 'high'; q.drawImage(sm, 0, 0, W, Ht);
    const stroke = (lv, col, w, al = 1) => { const s = contour(lv); q.strokeStyle = col; q.lineWidth = w; q.globalAlpha = al; q.beginPath(); for (let i = 0; i < s.length; i += 4) { const a = at(s[i], s[i + 1]), b = at(s[i + 2], s[i + 3]); q.moveTo(a[0], a[1]); q.lineTo(b[0], b[1]); } q.stroke(); q.globalAlpha = 1; };
    for (const [lv, al] of [[-.9, .75], [-2, .55], [-3.4, .4], [-5.2, .28]]) stroke(lv, SEA, lw(.55), al);
    for (const lv of [6, 12, 18, 24, 30, 36]) stroke(lv, INK, lw(.4), .42);
    stroke(.02, INK, lw(1.5));
    // the path: dots of red ink where the ground says so
    if (!PATHPTS.length) for (let x = -272; x < -48; x += 5) { let bz = 0, bd = 1e9; for (let z = -20; z < 40; z += 1) { const d = distPath(x, z); if (d < bd) { bd = d; bz = z; } } PATHPTS.push([x, bz]); }
    q.strokeStyle = RED; q.lineWidth = lw(1.3); q.setLineDash([lw(3.4), lw(3)]); q.beginPath(); PATHPTS.forEach(([x, z], i) => { const a = at(x, z); i ? q.lineTo(a[0], a[1]) : q.moveTo(a[0], a[1]); }); q.stroke(); q.setLineDash([]);
    // small trees
    const R = rng(29); q.strokeStyle = INK; for (let n = 0, k = 0; n < 60 && k < 900; k++) { const x = X0 + 8 + R() * (X1 - X0 - 16), z = 8 + R() * 86, v = H(x, z); if (v < 3 || distPath(x, z) < 6 || Math.hypot(x + 150, z + 12) < 16 || Math.hypot(x - 84, z - 14) < 17 || Math.hypot(x + 121, z - 25) < 12) continue; n++; const [a, b] = at(x, z), s = u * (2.2 + R() * 1.4); q.fillStyle = 'rgba(96,116,58,.75)'; q.lineWidth = lw(.45); q.beginPath(); q.moveTo(a, b + s); q.lineTo(a, b); q.stroke(); q.beginPath(); q.ellipse(a, b - s * .5, s * 1.1, s * .75, 0, 0, 7); q.fill(); q.stroke(); }
    // places
    const pic = (x, z, f, s = 1) => { const [a, b] = at(x, z); q.save(); q.translate(a, b); q.scale(u * s, u * s); q.strokeStyle = INK; q.lineWidth = Math.max(.9, .8 / u * .8); q.fillStyle = '#ecd9a8'; f(q); q.restore(); };
    pic(-150, -12, c => { c.beginPath(); c.moveTo(-6, 7); c.lineTo(-5, -11); c.lineTo(5, -11); c.lineTo(6, 7); c.closePath(); c.fill(); c.stroke(); c.beginPath(); for (let i = -5; i <= 3; i += 4) c.rect(i, -14, 2.4, 3); c.fill(); c.stroke(); c.fillStyle = INK; c.beginPath(); c.arc(0, 3, 2, Math.PI, 0); c.lineTo(2, 7); c.lineTo(-2, 7); c.fill(); }, 1.25);
    pic(84, 14, c => { c.beginPath(); c.rect(-9, -3, 18, 8); c.fill(); c.stroke(); c.fillStyle = '#c99a4e'; c.beginPath(); c.moveTo(-12, -3); c.lineTo(-6, -11); c.lineTo(6, -11); c.lineTo(12, -3); c.closePath(); c.fill(); c.stroke(); for (const i of [-5, 0, 5]) { c.beginPath(); c.moveTo(i, -3); c.lineTo(i, 5); c.stroke(); } }, 1.2);
    pic(-121, 27, c => { c.beginPath(); c.rect(-4, -2, 8, 6); c.fill(); c.stroke(); c.beginPath(); c.moveTo(-5.5, -2); c.lineTo(0, -6); c.lineTo(5.5, -2); c.closePath(); c.fillStyle = '#b98a52'; c.fill(); c.stroke(); }, 1.15);
    pic(-286, -9, c => { c.beginPath(); c.rect(-13, -9, 26, 15); c.fill(); c.stroke(); c.fillStyle = INK; for (const i of [-9.5, -3, 3.5]) c.fillRect(i, -5, 5, 8); }, 1.05);
    pic(13, -13, c => { c.fillStyle = '#b5532f'; c.beginPath(); c.moveTo(-8, 0); c.quadraticCurveTo(0, 6, 8, 0); c.closePath(); c.fill(); c.stroke(); c.fillStyle = '#f3e4bd'; c.beginPath(); c.moveTo(0, -1); c.lineTo(0, -14); c.lineTo(8, -3); c.closePath(); c.fill(); c.stroke(); }, 1.05);
    // unfinished parts stay faint
    const gr = tall ? q.createLinearGradient(0, 0, 0, Ht) : q.createLinearGradient(0, 0, W, 0), f = x => Math.max(0, Math.min(1, (x - X0) / (X1 - X0))); for (const [a, b, k] of ZONES) { const al = found(k) ? 1 : .13, e = Math.min(5, (b - a) / 3); gr.addColorStop(f(a + e), `rgba(0,0,0,${al})`); gr.addColorStop(f(b - e), `rgba(0,0,0,${al})`); } q.globalCompositeOperation = 'destination-in'; q.fillStyle = gr; q.fillRect(0, 0, W, Ht);
    g.drawImage(ink, 0, 0);
    // the rock, the rose and a small guardian
    const [rx, ry] = at(-30, tall ? -78 : -70); g.lineCap = 'round'; rock(g, rx, ry + 16 * u, 62 * u); g.strokeStyle = SEA; g.lineWidth = lw(.8); for (let i = 0; i < 3; i++) { g.beginPath(); const w = (46 - i * 9) * u, y = ry + (20 + i * 5) * u; for (let x = -w; x <= w; x += w / 8) g.lineTo(rx + x, y + Math.sin(x / u * .55) * 1.3 * u); g.stroke(); }
    g.fillStyle = INK; g.textAlign = 'center'; g.font = `${Math.round(13 * u)}px "Pirata One", serif`; g.fillText('Es Vedrà', rx, ry + 44 * u);
    const [cx, cy] = at(tall ? -262 : -262, -78); rose(g, cx, cy, 21 * u); const [lx, ly] = at(tall ? 112 : 104, -84); lizard(g, lx - 6 * u, ly, 27 * u);
    return at;
  }
  const K = 2.4; const base = () => { if (!small) { small = document.createElement('canvas'); small.width = Math.round((X1 - X0) * K); small.height = Math.round((Z1 - Z0) * K); } if (dirty) { dirty = false; draw(small.getContext('2d'), small.width, small.height, false); } return { cv: small, k: K, at: (x, z) => [(x - X0) * K, (z - Z0) * K] }; };
  return { draw, base, stale: () => { dirty = true; } };
}
/* The chart grandfather left behind: a coast he knew, a rock he only drew the outline of, and four words */
export function drawNote(g, W, H, words) {
  parchment(g, W, H, 5); const u = W / 1000, R = rng(17); g.lineCap = g.lineJoin = 'round'; g.strokeStyle = INK; g.lineWidth = 3 * u; g.strokeRect(22 * u, 22 * u, W - 44 * u, H - 44 * u); g.lineWidth = 1.4 * u; g.strokeRect(31 * u, 31 * u, W - 62 * u, H - 62 * u);
  const C = [[969, 96], [902, 104], [868, 142], [812, 150], [796, 204], [742, 226], [752, 282], [706, 318], [716, 372], [774, 394], [786, 446], [848, 468], [862, 524], [926, 540], [969, 584]], line = d => { g.beginPath(); C.forEach(([a, b], i) => { const x = (a - d * (i && i < C.length - 1 ? 1 : 0)) * u, y = (b + (b - 330) * d * .0016) * u; i ? g.lineTo(x, y) : g.moveTo((969 - (d ? 0 : 0)) * u, y); }); };
  line(0); g.lineTo(969 * u, 96 * u); g.fillStyle = 'rgba(176,152,84,.45)'; g.fill(); line(0); g.strokeStyle = INK; g.lineWidth = 3.6 * u; g.stroke(); for (const [d, a] of [[11, .7], [24, .45], [40, .28]]) { line(d); g.globalAlpha = a; g.strokeStyle = SEA; g.lineWidth = 2 * u; g.stroke(); } g.globalAlpha = 1;
  g.strokeStyle = INK; for (let i = 0; i < 20; i++) { const x = (812 + R() * 140) * u, y = (236 + R() * 190) * u; if (x < (790 + R() * 40) * u) continue; g.lineWidth = 1.6 * u; g.fillStyle = 'rgba(96,116,58,.7)'; g.beginPath(); g.ellipse(x, y, 9 * u, 6 * u, 0, 0, 7); g.fill(); g.stroke(); g.beginPath(); g.moveTo(x, y + 5 * u); g.lineTo(x, y + 13 * u); g.stroke(); }
  g.strokeStyle = RED; g.lineWidth = 4 * u; g.setLineDash([15 * u, 13 * u]); g.beginPath(); g.moveTo(700 * u, 338 * u); g.quadraticCurveTo(620 * u, 440 * u, 520 * u, 432 * u); g.stroke(); g.setLineDash([]);
  rock(g, 330 * u, 432 * u, 330 * u, { hatch: false, fill: 'rgba(246,234,200,.35)' }); g.strokeStyle = SEA; g.lineWidth = 2.6 * u; for (let i = 0; i < 3; i++) { g.beginPath(); const w = (190 - i * 34) * u; for (let a = -w; a <= w; a += 12 * u) g.lineTo(330 * u + a, (446 + i * 14) * u + Math.sin(a / u * .07 + i) * 4 * u); g.stroke(); }
  rose(g, 118 * u, 132 * u, 66 * u); g.fillStyle = '#2b1a4a'; g.textAlign = 'center'; g.save(); g.translate(430 * u, 566 * u); g.rotate(-.025); g.font = `${Math.round(66 * u)}px "Pirata One", serif`; g.fillText(words, 0, 0); g.restore();
}
/* The last chart: the rock itself with its cave, stair and keeper. `sig` = strokes in 0..1 of the signature box */
export const SIGBOX = [.575, .775, .385, .165];
export function drawLast(g, W, H, { sig = [], person = false, dog = false, label = '', name = '' } = {}) {
  parchment(g, W, H, 7); const u = W / 1000; g.lineCap = g.lineJoin = 'round'; g.strokeStyle = INK; g.lineWidth = 3 * u; g.strokeRect(22 * u, 22 * u, W - 44 * u, H - 44 * u); g.lineWidth = 1.4 * u; g.strokeRect(31 * u, 31 * u, W - 62 * u, H - 62 * u);
  const cx = 412 * u, base = H * .7, w = 476 * u; rock(g, cx, base, w);
  // cut-away: cave, stair and hall
  (u => { g.save(); g.fillStyle = '#6b4a2a'; g.strokeStyle = INK; g.lineWidth = 3 * u; g.beginPath(); g.moveTo(cx - 205 * u, base); g.quadraticCurveTo(cx - 200 * u, base - 74 * u, cx - 118 * u, base - 66 * u); g.quadraticCurveTo(cx - 60 * u, base - 60 * u, cx - 52 * u, base); g.closePath(); g.fill(); g.stroke();
  g.strokeStyle = RED; g.lineWidth = 4.5 * u; g.beginPath(); let x = cx - 62 * u, y = base - 22 * u; g.moveTo(x, y); for (let i = 0; i < 15; i++) { y -= 19 * u; g.lineTo(x, y); x += (i < 5 ? 17 : i < 10 ? -15 : 10) * u; g.lineTo(x, y); } g.stroke(); g.fillStyle = '#f2c46d'; g.strokeStyle = INK; g.lineWidth = 2.5 * u; g.beginPath(); g.arc(x, y - 16 * u, 13 * u, 0, 7); g.fill(); g.stroke();
  g.fillStyle = '#d9b36a'; g.fillRect(cx - 164 * u, base - 14 * u, 70 * u, 6 * u); g.fillStyle = '#b5532f'; g.beginPath(); g.moveTo(cx - 190 * u, base - 7 * u); g.quadraticCurveTo(cx - 168 * u, base + 10 * u, cx - 146 * u, base - 7 * u); g.fill(); g.restore(); })(u * .72);
  g.strokeStyle = SEA; g.lineWidth = 3 * u; for (let i = 0; i < 4; i++) { const ww = (410 - i * 58) * u, yy = base + (16 + i * 19) * u; g.beginPath(); for (let a = -ww; a <= ww; a += 14 * u) g.lineTo(cx + a, yy + Math.sin(a / u * .06 + i) * 5 * u); g.stroke(); }
  rose(g, 850 * u, 150 * u, 88 * u); lizard(g, 165 * u, H * .855, 150 * u); g.fillStyle = INK; g.textAlign = 'left'; g.font = `${Math.round(74 * u)}px "Pirata One", serif`; g.fillText('Es Vedrà', 62 * u, 104 * u);
  // two small figures on top of the rock, one on two legs and one on four
  if (person) { g.save(); g.translate(cx + 3 * u, base - 157 * w / 192.6 + 3 * u); g.scale(u * 1.150, u * 1.150); g.strokeStyle = INK; g.lineWidth = 4; g.beginPath(); g.moveTo(-5, 0); g.lineTo(0, -16); g.lineTo(5, 0); g.moveTo(0, -16); g.lineTo(0, -34); g.moveTo(-11, -22); g.lineTo(0, -30); g.lineTo(13, -42); g.stroke(); g.fillStyle = '#e8c9a0'; g.beginPath(); g.arc(0, -41, 7, 0, 7); g.fill(); g.stroke(); g.fillStyle = '#c8301f'; g.beginPath(); g.arc(0, -43, 7.5, Math.PI, 0); g.closePath(); g.fill(); g.beginPath(); g.moveTo(-7, -43); g.lineTo(-17, -39); g.lineTo(-9, -37); g.fill(); if (dog) { g.fillStyle = INK; g.beginPath(); g.ellipse(24, -7, 10, 5.5, 0, 0, 7); g.arc(34, -13, 5, 0, 7); g.fill(); g.lineWidth = 3; g.beginPath(); for (const a of [17, 22, 28, 32]) { g.moveTo(a, -4); g.lineTo(a, 2); } g.moveTo(15, -9); g.lineTo(9, -16); g.stroke(); } g.restore(); }
  drawSig(g, W, H, sig, label, name);
}
// `name`: written with a pen when nobody has drawn anything
export function drawSig(g, W, H, sig = [], label = '', name = '') {
  const u = W / 1000, [bx, by, bw, bh] = SIGBOX; g.lineCap = g.lineJoin = 'round'; g.strokeStyle = INK; g.lineWidth = 2.6 * u; g.fillStyle = 'rgba(255,250,230,.55)'; g.fillRect(bx * W, by * H, bw * W, bh * H); g.strokeRect(bx * W, by * H, bw * W, bh * H);
  if (name && !sig.length) { g.fillStyle = '#2b1a4a'; g.textAlign = 'center'; g.font = `${Math.round(96 * u)}px "Pirata One", serif`; g.fillText(name, (bx + bw / 2) * W, (by + bh * .74) * H, bw * W * .9); return; }
  if (label && !sig.length) { g.fillStyle = 'rgba(74,44,23,.62)'; g.textAlign = 'center'; g.font = `600 ${Math.round(27 * u)}px Nunito, sans-serif`; g.fillText(label, (bx + bw / 2) * W, (by + bh * .6) * H); }
  g.strokeStyle = '#2b1a4a'; g.lineWidth = 6 * u; for (const s of sig) { g.beginPath(); s.forEach(([a, b], i) => { const X = (bx + a * bw) * W, Y = (by + b * bh) * H; i ? g.lineTo(X, Y) : g.moveTo(X, Y); }); if (s.length === 1) g.lineTo((bx + s[0][0] * bw) * W + .1, (by + s[0][1] * bh) * H); g.stroke(); }
}
