// How the things and buildings look. The story (what you can do with them) is in main.js, so every returned part must keep its name and place.
// Units are metres, y is up. Everything here is built once at the start, from code:
//   skins    small tiling pictures (wood, bark, reed, rope, stone ...) stacked in one texture, so a whole place can be one draw call
//   Batch    collects shapes (boards, tubes, turned things, cloth, stones) for one draw call
//   shade    works out once how much sky and lamp light reaches every corner: depth for free
import * as THREE from '../lib/three.js';
import { H, TIDE, noise2, seeded, sstep, lerp } from './terrain.js';
import { STONE } from './scans.js';
import { ENV, GFX, SEA, envUniforms, every, noiseTex, GLSL_SEE, SEE } from './core.js';

const { sin, cos, abs, min, max, floor, round, PI, sqrt, hypot, sign } = Math, TAU = PI * 2, clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;

/* ================= skins ================= */
// each skin has four channels. First two: relief (slope), third: light and dark, fourth: where paint chips off first; for the skins from `fringe` on it is the outline
const SKINS = ['plain', 'plank', 'bark', 'reed', 'rope', 'weave', 'stone', 'cloth', 'straw', 'metal', 'cut', 'lime', 'fringe', 'net', 'sprig', 'petal', 'twig', 'thread', 'shell', 'posy'], SKIN = Object.fromEntries(SKINS.map((n, i) => [n, i])),
  OUTLINED = SKIN.fringe;
function makeSkins() {
  const W = 256, M = 255, S = W * W, all = new Uint8ClampedArray(S * 4 * SKINS.length), h = new Float32Array(S), l = new Float32Array(S), a = new Float32Array(S), R = seeded(31),
    noise = noiseTex.image.data;
  const T = Float32Array.from({ length: 256 }, R), nz = (c, x, y) => noise[(((y & M) << 8) | (x & M)) * 4 + c] / 255;           // shared noise. 0 soft clouds, 1 billows, 2 fine, 3 white
  const line = (x, n) => { const i = floor(x), f = x - i, u = f * f * (3 - 2 * f), p = ((i % n) + n) % n; return T[p] + (T[(p + 1) % n] - T[p]) * u; };   // one row of random numbers that repeats after n
  const each = f => { for (let y = 0, i = 0; y < W; y++) for (let x = 0; x < W; x++, i++) f(x, y, i); };
  const wrapD = (d, p) => { d = ((d % p) + p) % p; return d > p / 2 ? d - p : d; };
  // a rounded strand from one point to another
  const strand = (x0, y0, x1, y1, r, tone, lift, bow = 0) => {
    const L = hypot(x1 - x0, y1 - y0), n = Math.ceil(L), nx = -(y1 - y0) / L, ny = (x1 - x0) / L;
    for (let s = 0; s <= n; s++) { const k = s / n, b = bow * sin(k * PI), cx = x0 + (x1 - x0) * k + nx * b, cy = y0 + (y1 - y0) * k + ny * b, rr = r * min(1, (1 - k) * 6 + .35);
      for (let j = -Math.ceil(rr); j <= rr; j++) { const c = sqrt(max(0, 1 - j * j / (rr * rr + .01))), i = (((cy + ny * j) & M) << 8) | ((cx + nx * j) & M); if (lift + c * r < h[i]) continue;
        h[i] = lift + c * r;
        l[i] = tone * (.55 + .5 * c); a[i] = 1; } }
  };
  // full: how opaque the inside of an outline is. Far away the smaller copies of a picture melt twigs and gaps into one; with 1 the gaps close first and a twig becomes a flat leaf, with about .57 both stay as wide as they are
  const store = (name, relief, full = 1) => {
    let o = SKIN[name] * S * 4; const soft = SKIN[name] >= OUTLINED, k = relief * 127.5;
    for (let y = 0, i = 0; y < W; y++) { const row = y << 8, up = ((y + 1) & M) << 8, dn = ((y - 1) & M) << 8; for (let x = 0; x < W; x++, i++) { const l0 = (x - 1) & M, r0 = (x + 1) & M;
      all[o] = 127.5 - (h[row | r0] - h[row | l0]) * k; all[o + 1] = 127.5 - (h[up | x] - h[dn | x]) * k; all[o + 2] = l[i] * 127.5;
      all[o + 3] = (soft ? (a[i] * 2 + a[row | l0] + a[row | r0] + a[up | x] + a[dn | x]) / 6 * full : a[i]) * 255; o += 4; } }
  };
  const blank = (v = 0) => { h.fill(v); l.fill(1); a.fill(0); };

  each((x, y, i) => { const s = nz(0, x, y), f = nz(2, x, y); h[i] = s * 4 + f * 1.4; l[i] = .88 + .16 * s + .08 * f; a[i] = s * .55 + f * .45; }); store('plain', .22);
  // four boards side by side, grain along y, a knot in some
  { const kn = [0, 1, 2, 3].map(() => [18 + R() * 28, R() * W, 5 + R() * 4, R() > .25 ? 1 : 0]), tone = [.93, 1.05, .98, 1.08];
    each((x, y, i) => { const b = x >> 6, u = x & 63, e = min(u, 63 - u), k = kn[b], dx = u - k[0], dy = wrapD(y - k[1], W) * .42, d = sqrt(dx * dx + dy * dy) / k[2],
        q = k[3] * Math.exp(-d * d * .35);
      const p = u + (nz(0, x + b * 40, y) - .5) * 15 + sign(dx) * -q * k[2] * 1.3, ring = q > .6 ? .5 + .5 * sin(d * 9) : 0, g = line(p * .42 + b * 61, 251) * .6 + line(p * 1.3 + b * 97, 251) * .4,
        crack = sstep(.86, .97, line(p * .3 + b * 31 + 7, 251)) * sstep(.45, .7, nz(1, x * 2, y));
      const gap = sstep(.3, 3.4, e); l[i] = (.66 + .52 * g - ring * .25 - crack * .42 + (nz(2, x, y) - .5) * .14) * (.3 + .7 * gap) * tone[b] + .1 * Math.exp(-(e - 5) * (e - 5) * .16);
      h[i] = g * 1.5 - crack * 2.6 - (1 - sstep(0, 8, e)) * 4.4; a[i] = g * .42 + nz(0, x + 60, y) * .42 + .3 * (1 - sstep(1, 11, e)) + crack * .3; }); store('plank', .33); }
  // old juniper: twisted, torn into long strips
  each((x, y, i) => { const p = x + (nz(0, x, y) - .5) * 44 + (nz(0, x * 2 + 90, y * 2) - .5) * 15, g = line(p * 15 / W, 15), f = line(p * 58 / W + 3, 58), c = 1 - sstep(.02, .36, g);
    h[i] = g * 7 + f * 2.2 - c * 3; l[i] = .5 + .5 * g + .2 * f - c * .22; a[i] = g; });
  store('bark', .27);
  // sixteen canes side by side with their knots
  each((x, y, i) => { const r = x >> 4, u = ((x & 15) + .5) / 8 - 1, c = sqrt(max(0, 1 - u * u)), d = (y - T[r + 20] * 128 + 256) & 127, n = d < 5 ? 1 - abs(d - 2) / 3 : 0; h[i] = c * 7 + n * 1.2 * c;
    l[i] = (.74 + .42 * T[r]) * (.26 + .82 * c) * (1 - n * .36) + (nz(2, x * 2, y) - .5) * .16 + (d > 5 && d < 26 ? .07 * (26 - d) / 21 : 0); a[i] = T[r + 40]; });
  store('reed', .23);
  each((x, y, i) => { const f = ((x * 2 + y * 3) / W) % 1, c = sin(f * PI), g = line(f * 7 + floor((x * 2 + y * 3) / W) * 9, 251); h[i] = c * 9 + g * 1.4;
    l[i] = .4 + .62 * c + .2 * (g - .5) + (nz(2, x, y) - .5) * .2; a[i] = nz(2, x, y); });
  store('rope', .22);
  each((x, y, i) => { const cx = x >> 5, cy = y >> 5, o = (cx + cy) & 1, u = ((o ? y : x) & 31) / 32, v = ((o ? x : y) & 31) / 32, c = sin(u * PI), b = sin(v * PI), t = T[(o ? cy : cx + 60) & M];
    h[i] = (.35 + .65 * b) * (sqrt(c) * 7 + cos(u * TAU * 4) * .7); l[i] = (.72 + .4 * t) * (.22 + .8 * sqrt(c) * (.35 + .65 * b)) - .07 * cos(u * TAU * 4); a[i] = t; });
  store('weave', .22);
  // limestone: a small picture of a scan. If it did not arrive: pitted stone made of noise
  if (STONE.light) { each((x, y, i) => { h[i] = STONE.high[i] * 42 + nz(3, x, y) * .5; l[i] = min(1.5, .92 * STONE.light[i] ** .75); a[i] = nz(0, x, y) * .5 + nz(2, x, y) * .5; }); } else
  each((x, y, i) => { const s = nz(0, x, y), f = nz(2, x, y), p = sstep(.7, .86, nz(1, x * 2, y * 2)) * sstep(.42, .6, nz(0, x + 99, y + 31)); h[i] = s * 13 + f * 2.8 - p * 5;
    l[i] = .78 + .32 * s + .16 * (f - .5) - p * .3; a[i] = s * .5 + f * .5; });
  store('stone', .2);
  each((x, y, i) => { const s = nz(0, x, y), w = sin(x * TAU / 8) * sin(y * TAU / 8); h[i] = s * 9 + w * .7; l[i] = .9 + .14 * s + .05 * w; a[i] = nz(2, x, y) * .5 + s * .5; }); store('cloth', .2);
  blank(-9); l.fill(.3); for (let k = 0; k < 620; k++) { const x = R() * W, y = R() * W, L = 60 + R() * 70, q = (R() - .5) * .42;
    strand(x + W, y + W, x + W + L * q, y + W + L, 1.6 + R() * 1.1, .6 + .6 * R(), (k / 620) * 5 - 6, (R() - .5) * 8); } store('straw', .2);
  each((x, y, i) => { const s = nz(0, x, y), b = nz(1, x, y); h[i] = b * 5 + s * 3; l[i] = .8 + .26 * s + .08 * (nz(2, x, y) - .5); a[i] = s * .7 + nz(2, x, y) * .3; }); store('metal', .13);
  // stone cut with the pick: slanting strokes in rows, a joint between the rows
  each((x, y, i) => { const b = y >> 6, v = y & 63, s = nz(0, x, y), g = ((x * 14 / W + (b & 1 ? 1 : -1) * v / 64 * 1.6 + (s - .5) * 1.1) % 1 + 1) % 1, e = min(v, 63 - v), j = 1 - sstep(.4, 3, e),
      c = abs(g - .5) * 2; h[i] = c * 3.4 + s * 8 + nz(2, x, y) * 1.5 - j * 5; l[i] = .72 + .13 * c + .26 * s + .13 * (nz(2, x, y) - .5) - j * .26; a[i] = s;
    if (STONE.light) { h[i] = c * 1.9 + STONE.high[i] * 30 - j * 4; l[i] = min(1.4, .95 * STONE.light[i] ** .6) * (.94 + .08 * c - j * .22); } });
  store('cut', .22);
  // whitewash laid on by hand: soft hollows, strokes of a broad brush in two directions, a few hairline cracks. It comes off in islands
  { const cr = new Float32Array(S); for (let k = 0; k < 9; k++) { let x = R() * W, y = R() * W, d = R() * TAU; const N = 34 + R() * 60; for (let n = 0; n < N; n++) { d += (R() - .5) * (R() < .12 ? 2.4 : .3); x += cos(d); y += sin(d) + .2; const w = .25 + .75 * sin(n / N * PI);
      for (const [a, b, c] of [[0, 0, 1], [1, 0, .4], [0, 1, .4]]) { const i = (((y + b) & M) << 8) | ((x + a) & M); cr[i] = max(cr[i], c * w); } } }
    each((x, y, i) => { const s = nz(0, x, y), b = nz(1, x, y), f = nz(2, x, y), k = sstep(.38, .62, nz(0, x + 91, y + 37)), g = line((x * 2 + y * 5) / W * 9 + s * 2, 9 * 7) * k + line((x * 5 - y * 3) / W * 9 + s * 2 + 90, 9 * 8) * (1 - k);
      h[i] = s * 11 + b * 2.4 + g * 1.5 + f * .8 - cr[i] * 1.3; l[i] = .925 + .1 * s + .05 * (g - .5) + .05 * (f - .5) - cr[i] * .2; a[i] = nz(0, x * 2 + 40, y * 2 + 9) * .62 + f * .24 + b * .14; }); store('lime', .2); }
  // from here on with an outline. Hanging ends of reed and straw, thick at the top (y = 255)
  blank(-9); l.fill(.4); each((x, y, i) => { if (y > 214) { a[i] = 1; h[i] = -4; l[i] = .42; } });
  for (let k = 0; k < 104; k++) { const x = (k * 97) % W + R() * 6, L = 96 + 150 * sqrt(R()), q = (R() - .5) * (k > 80 ? 60 : 22);
    strand(x + W, 254 + W, x + W + q, 254 + W - L, k % 5 ? 2.2 + R() * .9 : 1.5, .58 + .62 * R(), k / 26 - 4, (R() - .5) * 10); } store('fringe', .24);
  blank(-9);
  each((x, y, i) => { const p = (x + y) / 32, q = (x - y) / 32 + 64, dp = abs(p - Math.round(p)) * 22.6, dq = abs(q - Math.round(q)) * 22.6, d = min(dp, dq), knot = sqrt(dp * dp + dq * dq);
    h[i] = max(2.6 - d, 4.4 - knot, 0) * 2; a[i] = d < 2.1 || knot < 4 ? 1 : 0; l[i] = .72 + .1 * h[i]; });
  store('net', .2);
  // twigs with narrow leaves, as rosemary has them
  blank(-9); for (let s = 0; s < 6; s++) { const x0 = 128 + (s - 2.5) * 14, x1 = 128 + (s - 2.5) * 42, L = 178 + R() * 62; strand(x0, 1, x1, L, 2.4, .5, -3, (s - 2.5) * 4);
    for (let y = 14; y < L; y += 5.2) { const k = y / L, x = lerp(x0, x1, k), sd = (floor(y / 5.2) & 1) ? 1 : -1, n = (26 - 9 * k) * (.8 + .4 * R()), an = .62 + R() * .3;
      strand(x, y, x + sd * sin(an) * n, min(254, y + cos(an) * n), 2.6, .58 + .5 * k + .22 * R(), R() * 3, sd * 2); } } store('sprig', .24);
  // a bunch of round leaves or blossoms
  blank(-9);
  for (let k = 0; k < 24; k++) { const an = k * 2.4, d = 104 * sqrt(k / 24) * (.86 + .2 * R()), cx = 128 + cos(an) * d * .82, cy = 128 + sin(an) * d * .82, ro = an + (R() - .5) * 1.4,
      rx = 26 + R() * 9, ry = 18 + R() * 6, tone = .72 + .45 * R(), up = R() * 8, co = cos(ro), si = sin(ro);
    for (let y = -36; y <= 36; y++) for (let x = -36; x <= 36; x++) { const u = (x * co + y * si) / rx, v = (y * co - x * si) / (ry * (1.12 - .5 * max(0, u) * max(0, u))), d2 = u * u + v * v;
      if (d2 > 1) continue;
      const X = cx + x | 0, Y = cy + y | 0; if (X < 1 || Y < 1 || X > 254 || Y > 254) continue; const i = (Y << 8) | X, z = up + (1 - d2) * 5; if (z < h[i]) continue; h[i] = z; a[i] = 1;
      l[i] = tone * (.8 + .3 * u + .15 * (1 - d2)) - (abs(v) < .1 ? .16 : 0); } } store('petal', .16);
  // a spray that forks again and again. an: direction, d: which fork, o: how it goes on from fork to fork
  const spray = (x, y, an, L, r, d, o) => { const X = x + sin(an) * L, Y = y + cos(an) * L; if (X < 5 || X > 250 || Y > 250 || Y < 2) return; strand(x, y, X, Y, r, (.3 + .5 * Y / 255) * (.7 + .6 * R()), d * .6 + R() * 5, (R() - .5) * L * .2); if (d >= o.deep) return;
    for (let k = 1, n = Math.round(L / o.gap[d]); k <= n; k++) for (let m = 0; m <= o.pair; m++) { const q = (k - .3 * R()) / (n + .3), s = (k + m) & 1 ? 1 : -1; spray(x + (X - x) * q, y + (Y - y) * q, an + s * (o.open[d] + o.wild * (R() - .5)), L * o.arm[d] * o.shape(q, d) * (.8 + .4 * R()), r * o.thin, d + 1, o); } };
  const close = () => each((x, y, i) => { if (a[i] || !x || !y || x > 254 || y > 254) return; let n = 0, t = 0; for (const q of [i - 1, i + 1, i - W, i + W]) if (a[q] === 1) { n++; t += l[q]; } if (n > 2) { a[i] = .99; l[i] = t / n * .9; h[i] = h[i - 1] > -9 ? h[i - 1] : h[i + 1]; } });
  // twigs of cords full of tiny scales, as thyme and the juniper of the coast have them. The gaps between them are wide enough to be still there far away
  blank(-9); for (let k = 0; k < 6; k++) spray(128 + (k - 2.5) * 5, 2, (k - 2.5) * .225 + (R() - .5) * .1, 236 - 14 * abs(k - 2.5) - 26 * R(), 4.4, 0, { deep: 2, gap: [27, 17], arm: [.25, .5], shape: q => 1.25 - .7 * q, open: [.62, .6], wild: .3, thin: .86, pair: 0 });
  each((x, y, i) => { l[i] *= .72 + .56 * nz(3, x * 2, y * 2); }); store('twig', .24, .57);
  // a leaf of threads, thin as hair: fennel and chamomile. Feathers of threads left and right of a rib
  blank(-9); spray(128, 2, 0, 246, 3, 0, { deep: 2, gap: [18, 8], arm: [.36, .27], shape: (q, d) => d ? 1.2 - .7 * q : (sin(min(1, q * .75 + .28) * PI) + .12) * 1.05, open: [.86, .62], wild: .22, thin: .72, pair: 0 }); store('thread', .2, .56);
  // shells. Lower half: a cowrie unrolled, x: once around it from lip to lip (128: the middle of its back), y: from end to end. Upper half: a turn of a sea snail, x: from the seam down to the beak, y: from one rib to the next
  blank(); each((x, y, i) => { const s = nz(0, x, y); if (y < 128) { const n = min(x, 255 - x), tooth = .5 + .5 * cos(y * TAU * 17 / 128), on = sstep(6, 11, n) * (1 - sstep(24, 38, n)), back = sstep(56, 92, n);
      h[i] = on * tooth * 3; l[i] = (.34 + .66 * sstep(3, 11, n)) * (1 - .46 * on * (1 - tooth)) + back * (.24 * Math.exp(-((((y + 36) % 40 - 20) / 7) ** 2)) + .4 * Math.exp(-(((x - 128 - 5 * sin(y * .07)) / 4) ** 2)) + .16 * (s - .5));
    } else { const c = .5 + .5 * cos(x * TAU / 12.8), g = line(y * .5 + s * 3, 251); h[i] = c * 2.6 + g * 1.6; l[i] = (.76 + .16 * c + .24 * g) * (1 - (.5 * s + .1) * (Math.exp(-(((x - 84) / 15) ** 2)) + .8 * Math.exp(-(((x - 150) / 12) ** 2)))); } });
  for (let k = 0; k < 74; k++) { const X = 58 + 140 * ((k * .618) % 1) + R() * 5, Y = 4 + 120 * (k + R()) / 74, r = (1.5 + 3.6 * R() * R()) * (abs(X - 128) > 56 ? .6 : 1); for (let y = -7; y <= 7; y++) for (let x = -7; x <= 7; x++) { const d = hypot(x, y * 1.1), j = Y + y | 0; if (j < 0 || j > 127) continue; l[(j << 8) | (X + x | 0)] *= (1 - .74 * sstep(r + .8, r - 1, d)) * (1 + .12 * Math.exp(-((d - r - 1.6) ** 2))); } }
  store('shell', .2);
  // four small bunches, one in each quarter (see POSY): round leaves with a dark ring | pointed leaves of a climber | papery blossoms, three to a flower | a ball of little flowers
  blank(-9); const leaf = (X, Y, ro, rx, ry, tone, up, tip, ring) => { const co = cos(ro), si = sin(ro), n = Math.ceil(rx) + 1, x0 = X > 127 ? 130 : 2, y0 = Y > 127 ? 130 : 2; for (let y = -n; y <= n; y++) for (let x = -n; x <= n; x++) { const u = (x * co + y * si) / rx, w = 1 - u * u, v = (y * co - x * si) / (ry * (1 - tip * max(0, u))), q = w > 0 ? v * v / w : 9; if (q > 1) continue;
      const cx = X + x | 0, cy = Y + y | 0; if (cx < x0 || cy < y0 || cx > x0 + 123 || cy > y0 + 123) continue; const i = cy << 8 | cx, d = sqrt(u * u + v * v), z = up + (1 - q) * 3; if (z < h[i]) continue; h[i] = z; a[i] = 1; l[i] = tone * (.78 + .16 * u + .16 * (1 - q) - .2 * sstep(.8, 1, d) - ring * Math.exp(-(((d - .56) / .15) ** 2))) + (abs(v * ry) < .8 ? .1 : 0); } };
  const bunch = (n, r, f) => { for (let k = 0; k < n; k++) { const an = k * 2.4 + R(), d = r * sqrt((k + .3) / n); f(cos(an) * d, sin(an) * d, an, k * 7 % n / n); } };
  bunch(19, 47, (x, y, an, q) => leaf(64 + x, 64 + y, an + R() - .5, 15 + 3 * R(), 14 + 3 * R(), .52 + .6 * q, q * 12, -.12, .24)); bunch(27, 50, (x, y, an, q) => leaf(192 + x, 64 + y, an + 1.6 * (R() - .5), 14 + 4 * R(), 8 + 2 * R(), .46 + .7 * q, q * 12, .7, 0));
  bunch(15, 48, (x, y, an, q) => { const o = R() * 6; for (let j = 0; j < 3; j++) { const b = o + j * TAU / 3; leaf(64 + x + cos(b) * 8, 192 + y + sin(b) * 8, b, 12 + 2 * R(), 10 + R(), (.55 + .5 * q) * (.86 + .3 * R()), q * 14 + j * 2, .62, 0); } leaf(64 + x, 192 + y, o, 2.4, 2.4, 1.7, 40, 0, 0); });
  bunch(25, 45, (x, y, an, q) => { const o = R() * 6, m = 1 - .3 * hypot(x, y) / 45; for (let j = 0; j < 5; j++) leaf(192 + x + cos(o + j * 1.257) * 6, 192 + y + sin(o + j * 1.257) * 6, o + j * 1.257, 7, 5.6, (.62 + .5 * q) * m * (.9 + .2 * R()), q * 14 + j, -.1, 0); leaf(192 + x, 192 + y, 0, 2, 2, .5, 40, 0, 0); }); store('posy', .16, .72);

  const t = new THREE.DataArrayTexture(new Uint8Array(all.buffer), W, W, SKINS.length);
  // Photographed surfaces take the place of eight calculated ones as soon as their picture is here (upper half: relief and light, lower half: where paint chips off first, or the outline of a twig). Without it the calculated ones stay
  const scans = ['plank', 'bark', 'stone', 'cloth', 'straw', 'metal', 'lime', 'sprig'], photo = new Image();
  photo.onload = () => {
    const c = document.createElement('canvas'); c.width = W * scans.length; c.height = W * 2; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(photo, 0, 0); let p; try { p = g.getImageData(0, 0, c.width, c.height).data; } catch (e) { return; }
    const d = t.image.data; scans.forEach((n, k) => { let o = SKIN[n] * S * 4; for (let y = 0; y < W; y++) for (let x = 0; x < W; x++, o += 4) { const i = (y * c.width + k * W + x) * 4; d[o] = p[i]; d[o + 1] = p[i + 1]; d[o + 2] = p[i + 2]; d[o + 3] = p[i + W * c.width * 4]; } }); t.needsUpdate = true;
  };
  photo.src = 'assets/gx_props_skins.webp'; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t;
}

/* ================= materials ================= */
// all materials here are one: a standard material whose colour, skin, gloss, soft shade and lamp light come from the corners of the triangles
//   aTint: colour (root, so dark tones stay fine) and number of the skin | aSurf: open sky 0..1, roughness, metal, lamp light | aMove: swing, phase, own glow, how worn the paint is (ropes: how thick they are)
const U = { uSkin: { value: null }, uLamp: { value: new THREE.Vector3() }, uRows: { value: 1000 } };          // uRows: lines of pixels in the picture
const V_HEAD = `
#ifdef PROPS_FLEET
  attribute vec3 iLow, iHull, iBand; attribute vec4 iTop;
#endif
uniform float uRows; attribute vec2 aSkin; attribute vec4 aTint, aSurf, aMove; varying vec3 vSkin; varying vec3 vTint; varying vec4 vSurf; varying vec2 vWear;`;
const V_BODY = `
  vTint = aTint.rgb * aTint.rgb; vSkin = vec3( aSkin, aTint.a * 255. ); vSurf = aSurf; vWear = aMove.zw; mat4 mm_ = modelMatrix;
  #ifdef USE_INSTANCING
    mm_ = mm_ * instanceMatrix;
  #endif
  #ifdef PROPS_FLEET   // boats.js: many boats of one shape. The second number of what stands still says which paint it wears, 5: only without sail, 6: only with sail
    if ( aMove.x == 0. && aMove.y > .002 ) { float zone_ = aMove.y * 255.; if ( zone_ < 4.5 ) vTint *= zone_ < 1.5 ? iLow : zone_ < 2.5 ? iHull : zone_ < 3.5 ? iBand : iTop.rgb; else if ( zone_ < 5.5 == iTop.a > .5 ) transformed = vec3( 0. ); }
  #endif
  if ( abs( vSkin.z - ${SKIN.rope}. ) < .5 ) { vWear.y = 0.; transformed += normal * max( 0., length( ( viewMatrix * mm_ * vec4( position, 1. ) ).xyz ) * 1.5 / ( projectionMatrix[ 1 ][ 1 ] * uRows ) - aMove.w * .06 ); }   // a rope is never thinner than a pixel, or it would break into dots far away
  if ( aMove.x > 0. ) {   // what hangs swings in the wind, wet it is heavy
    vec3 wd_ = ( vec4( E_WINDX, 0., E_WINDZ, 0. ) * mm_ ).xyz; float ph_ = aMove.y * 6.2831853;
    float a_ = sin( fract( E_WINDT * .21 ) * 6.2831853 + ph_ ), b_ = sin( fract( E_WINDT * .37 ) * 6.2831853 + ph_ * 2.3 );
    vec3 off_ = ( wd_ * ( .4 * E_WIND + ( .8 * E_GUST + ( .1 + .5 * E_WIND ) * a_ ) * ( 1. - E_STILL ) ) + vec3( -wd_.z, 0., wd_.x ) * ( .07 + .3 * E_WIND ) * b_ * ( 1. - E_STILL ) ) * aMove.x * ( .5 - .22 * E_WET ); transformed += off_; transformed.y += .9 * dot( off_, off_ );      // what is blown aside also rises, or it would grow longer
  }`;
const F_HEAD = `
uniform highp sampler2DArray uSkin; uniform vec3 uLamp; varying vec3 vSkin; varying vec3 vTint; varying vec4 vSurf; varying vec2 vWear;
#if defined( PROPS_THIN ) || defined( PROPS_OPEN )${GLSL_SEE}
#endif`;
const F_COLOUR = `
  vec4 surf_ = clamp( vSurf, 0., 1. ); vec2 wear_ = clamp( vWear, 0., 1. );      // on an edge thinner than a pixel the graphics chip works these out far beyond their corners (-200 instead of 0..1): that gave blue and white patches in the mirror of the sea
  float ly_ = floor( vSkin.z + .5 ), lum_, out_ = step( ${OUTLINED - .5}, ly_ ), soak_ = smoothstep( .3, .75, surf_.x ) * ( .72 + .22 * smoothstep( .84, .94, surf_.y ) ); vec4 sk_ = texture( uSkin, vec3( vSkin.xy, ly_ ) );
  vec3 tint_ = clamp( vTint, 0., 1. ); lum_ = sk_.b * 2.;
  // years of sun and salt: colours bleach in patches, dust and rain leave broad stains, and dirt gathers where little sky gets in
  #if defined( USE_FOG ) && ! defined( PROPS_GLASS )
    vec2 at_ = vec2( vWpos.x * .83 + vWpos.z * .67, vWpos.y ); float big_ = texture2D( uNoise, at_ * vec2( .11, .13 ) + vWpos.z * .021 ).r, run_ = texture2D( uNoise, vec2( at_.x * .9, at_.y * .055 + .3 ) ).r, fine_ = texture2D( uNoise, at_ * 1.7 ).r;
    float grey_ = dot( tint_, vec3( .3, .55, .15 ) ), wall_ = 1. - step( .5, abs( ly_ - ${SKIN.lime}. ) ), old_ = smoothstep( .35, .7, big_ * .6 + fine_ * .4 );
    tint_ = mix( tint_, vec3( grey_ ) * vec3( 1.06, 1., .93 ), ( .1 + .22 * old_ ) * ( 1. - wall_ ) );
    float dirt_ = ( .5 * smoothstep( .42, .72, run_ ) * smoothstep( .3, .62, big_ ) + .75 * smoothstep( .85, .35, surf_.x + ( fine_ - .5 ) * .5 ) ) * mix( .55, 1., wall_ );
    tint_ *= mix( vec3( 1. ), mix( vec3( .74, .69, .62 ), vec3( .77, .71, .61 ), wall_ ), dirt_ * .62 ) * ( .95 + .1 * big_ );
  #endif
  diffuseColor.rgb *= tint_;
  float bare_ = wear_.y > .004 ? smoothstep( -.07, .07, sk_.a - 1. + wear_.y ) : 0.; diffuseColor.rgb = mix( diffuseColor.rgb, abs( ly_ - ${SKIN.lime}. ) < .5 ? vec3( .60, .45, .29 ) : vec3( .30, .215, .145 ), bare_ );   // paint has come off
  diffuseColor.rgb *= lum_ * vec3( 1.16 - .16 * lum_, 1., .78 + .22 * lum_ );                                                                                          // dark places warm, light places a little cooler
  #ifdef PROPS_THIN
    { float green_ = smoothstep( .04, .35, 1. - max( diffuseColor.r, diffuseColor.b ) / max( diffuseColor.g, .01 ) ); diffuseColor.rgb = mix( diffuseColor.rgb, dot( diffuseColor.rgb, vec3( .3, .55, .15 ) ) * vec3( .70, .88, .98 ), .65 * E_NIGHT * green_ ); }      // leaves by moonlight have hardly any colour, as those of flora.js (moonEye)
    vec2 px_ = fwidth( vSkin.xy ) * 256.; diffuseColor.a = mix( 1., sk_.a * ( 1. + .22 * max( 0., log2( max( px_.x, px_.y ) + 1e-4 ) ) ), out_ );                         // far away the outline must not melt away
  #endif`;
// the clear view of core.js: walls and rock stay, the camera goes around them (solid.js)
const F_OPEN = `
#if ( defined( PROPS_THIN ) || defined( PROPS_OPEN ) ) && defined( USE_FOG )
  if ( abs( ly_ - ${SKIN.stone}. ) > .5 && abs( ly_ - ${SKIN.lime}. ) > .5 && abs( ly_ - ${SKIN.cut}. ) > .5 && hides( smoothstep( E_SEELOW, E_SEELOW + .3, vWpos.y ) ) ) discard;
#endif`;
const F_NORMAL = `
  { vec3 q0 = dFdx( - vViewPosition ), q1 = dFdy( - vViewPosition ); vec2 s0 = dFdx( vSkin.xy ), s1 = dFdy( vSkin.xy ); vec3 p1 = cross( q1, nonPerturbedNormal ), p0 = cross( nonPerturbedNormal, q0 );
    vec3 T_ = p1 * s0.x + p0 * s1.x, B_ = p1 * s0.y + p0 * s1.y; float m_ = max( dot( T_, T_ ), dot( B_, B_ ) ); vec2 r_ = ( sk_.rg * 2. - 1. ) * ( m_ > 0. ? inversesqrt( m_ ) : 0. );
    normal = normalize( nonPerturbedNormal + T_ * r_.x + B_ * r_.y );
  #ifdef PROPS_THIN
    vec3 sd_ = ( viewMatrix * vec4( E_NIGHT > .5 ? E_MOONDIR : E_SUNDIR, 0. ) ).xyz; float back_ = dot( normal, sd_ ); float bk_ = smoothstep( 0., .45, - back_ ); if ( back_ < 0. ) normal = normalize( normal - 1.7 * back_ * sd_ ); diffuseColor.rgb *= mix( vec3( 1. ), vec3( .92, .8, .5 ), bk_ );   // the low sun shines through reed, leaves and cloth
  #endif
  }`;
const F_SHADE = `
  { float ao_ = surf_.x, sp_ = ao_ * ao_; vec3 bounce_ = mix( vec3( ao_ ), vec3( 1. ), diffuseColor.rgb * ao_ * .5 );
    reflectedLight.indirectDiffuse *= bounce_; reflectedLight.indirectSpecular *= sp_; reflectedLight.directDiffuse *= .5 + .5 * ao_;
    reflectedLight.indirectDiffuse += material.diffuseColor * uLamp * ( surf_.w * surf_.w * 1.3 ); totalEmissiveRadiance += diffuseColor.rgb * uLamp * wear_.x * 5.; }`;
function skinned(kind = '', extra = {}, own = U) {
  const m = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 1, ...(kind === 'thin' ? { side: THREE.DoubleSide, alphaTest: .5 } : kind === 'glass' ? { transparent: true,
    depthWrite: false } : {}), ...extra });
  m.defines = { ...m.defines, ENV_SOAK: 'soak_', ...(kind === 'thin' ? { PROPS_THIN: '' } : kind === 'glass' ? { PROPS_GLASS: '' } : kind === 'open' ? { PROPS_OPEN: '' } : {}) };
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, own); const put = (src, chunk, add) => src.replace(`#include <${chunk}>`, `#include <${chunk}>${add}`);
    s.vertexShader = put(put(s.vertexShader, 'common', V_HEAD), 'begin_vertex', V_BODY);
    let f = put(put(s.fragmentShader, 'common', F_HEAD), 'color_fragment', F_COLOUR);
    f = put(f, 'alphatest_fragment', F_OPEN); f = put(f, 'roughnessmap_fragment', '\n  roughnessFactor = clamp( mix( surf_.y, .9, bare_ ) + ( .5 - sk_.b ) * .45, .04, 1. );');
    f = put(f, 'metalnessmap_fragment', '\n  metalnessFactor = surf_.z * ( 1. - bare_ );');
    f = put(put(f, 'normal_fragment_maps', F_NORMAL), 'aomap_fragment', F_SHADE);
    // clear glass is seen by its edges, coloured glass holds back more of what is behind it
    if (kind === 'glass') f = put(f, 'normal_fragment_maps',
      '\n  { float fr_ = 1. - abs( dot( normal, normalize( vViewPosition ) ) ); float body_ = 1. - min( diffuseColor.r, min( diffuseColor.g, diffuseColor.b ) ); diffuseColor.a = mix( mix( .13, .64, smoothstep( .45, .95, body_ ) ), .93, fr_ * fr_ * fr_ ); }');
    s.fragmentShader = f;
  };
  m.customProgramCacheKey = () => 'props-' + kind;
  // Solid things have a twin with the window of the clear view. A shader that can drop points costs phones their quick test of what is hidden, so a batch wears it only while
  // some of its wood, straw or cloth really stands between the eye and the person (see VEILS)
  if (!kind && !extra.map && !extra.defines) m.userData.open = skinned('open', extra, own); return m;
}

/* ================= shapes ================= */
const V3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), C3 = new THREE.Color(), tones = {};
// colours are written the way they look on the screen; the root of the linear value goes into the corners of the triangles
// stone: the tints were chosen for the evening sun, in daylight limestone is nearly grey. Bright colours (a starfish wears the skin of stone too) stay as they are
// stone is greyer than its tint says; how much of the colour stays: .42, sandstone more
const greyed = {}, stony = (hex, keep = .42) => greyed[hex + keep] || (greyed[hex + keep] = (c => { const [r, g, b] = c.map(v => v * v), m = .3 * r + .59 * g + .11 * b, k = Math.max(r, g, b) - Math.min(r, g, b) > .8 * Math.max(r, g, b) ? 1 : keep; return [r, g, b].map(v => sqrt((m + (v - m) * k) * (k < 1 ? .92 : 1))); })(tone(hex)));
const tone = hex => tones[hex] || (tones[hex] = C3.set(hex) && [sqrt(C3.r), sqrt(C3.g), sqrt(C3.b)]);
const PEN = { skin: 'plain', tint: '#ffffff', rough: .85, metal: 0, wear: 0, glow: 0, sway: 0, phase: 0, su: 1.6, sv: 1.6, vary: .12, l: 1, keep: .42 };
const CORE = 0, FINE = 1, SHADE = 2;                         // parts of a batch: always drawn | only when near | simple shape that throws the shadow
let R = seeded(97);
const cloud = (x, y) => .5 + .5 * noise2(x, y);            // soft noise 0..1

class Batch {
  constructor(size = 6000) { this.size = size; this.n = 0; this.p = new Float32Array(size * 3); this.nor = new Float32Array(size * 3); this.uv = new Float32Array(size * 2);
    this.c = new Uint8Array(size * 12);
    this.c4 = new Uint32Array(this.c.buffer); this.tri = [[], [], []]; this.part = CORE; this.pen = { ...PEN }; this.m = new THREE.Matrix4(); this.stack = []; this.pic = null; this.use({}); }
  grow() { this.size *= 2; for (const [k, s] of [['p', 3], ['nor', 3], ['uv', 2], ['c', 12]]) { const a = new this[k].constructor(this.size * s); a.set(this[k]); this[k] = a;
    } this.c4 = new Uint32Array(this.c.buffer);
    if (this.pic) { const a = new Float32Array(this.size * 2); a.set(this.pic); this.pic = a; } }
  // the pen: colour, skin and so on of everything that follows
  use(...o) { const p = Object.assign(this.pen, PEN, ...o); this.look(p); return this; }
  also(o) { this.look(Object.assign(this.pen, o)); return this; }
  look(p) { this.t = p.skin === 'stone' || p.skin === 'cut' ? stony(p.tint, p.keep) : tone(p.tint); this.k = SKIN[p.skin] << 24; this.w1 = 255 | p.rough * 255 << 8 | p.metal * 255 << 16; this.w2 = (p.phase * 255 & 255) << 8 | p.glow * 255 << 16 | p.wear * 255 << 24;
    this.sway = p.sway; }
  // everything that follows is placed here; back() returns
  at(x = 0, y = 0, z = 0, ry = 0, rx = 0, rz = 0, s = 1) { this.stack.push(this.m); const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz, 'YXZ'));
    this.m = this.m.clone().multiply(new THREE.Matrix4().compose(V3(x, y, z), q, V3(s, s, s))); return this; }
  back() { this.m = this.stack.pop(); return this; }
  v(x, y, z, nx, ny, nz, u, v, l = 1) {
    if (this.n >= this.size) this.grow(); const i = this.n++, a = i * 3, b = i * 2, c = i * 3, t = this.t, q = sqrt(max(0, l * this.pen.l)) * 255; let L = sqrt(nx * nx + ny * ny + nz * nz);
    if (L < 1e-9) L = ny = 1;
    // never an empty direction: it would turn black
    if (this.stack.length) { const e = this.m.elements, X = x, Y = y, Z = z, A = nx, B = ny, C = nz; x = e[0] * X + e[4] * Y + e[8] * Z + e[12]; y = e[1] * X + e[5] * Y + e[9] * Z + e[13];
      z = e[2] * X + e[6] * Y + e[10] * Z + e[14]; nx = e[0] * A + e[4] * B + e[8] * C; ny = e[1] * A + e[5] * B + e[9] * C; nz = e[2] * A + e[6] * B + e[10] * C;
      L = sqrt(nx * nx + ny * ny + nz * nz); }
    const P = this.p, N = this.nor; P[a] = x; P[a + 1] = y; P[a + 2] = z; N[a] = nx / L; N[a + 1] = ny / L; N[a + 2] = nz / L; this.uv[b] = u; this.uv[b + 1] = v;
    this.c4[c] = min(255, t[0] * q) | min(255, t[1] * q) << 8 | min(255, t[2] * q) << 16 | this.k; this.c4[c + 1] = this.w1; this.c4[c + 2] = this.w2 | this.sway * 255; return i;
  }
  f(a, b, c) { this.tri[this.part].push(a, b, c); }
  q(a, b, c, d) { this.tri[this.part].push(a, b, c, a, c, d); }                // corners against the clock
  lot() { return 1 + (R() - .5) * 2 * this.pen.vary; }                           // no two pieces have quite the same colour

  // a board or beam from a to b with soft edges. w: width, h: thickness. o: e bevel, n pieces along, j crookedness, up direction of the thickness, open no underside, lean only the upper side with its soft edges, end lightness of the cut ends, to width at the end
  board(a, b, w, h, o = {}) {
    const { e = min(w, h) * .16, n = 1, j = .006, lean = false, open = false, end = .8, to = 1, twist = 0, many = 0, bow = 0 } = o, P = this.pen, l = this.lot();
    const z = V3(b[0] - a[0], b[1] - a[1], b[2] - a[2]), L = z.length(); z.divideScalar(L); const up = o.up ? V3(...o.up) : abs(z.y) > .9 ? V3(0, 0, 1) : V3(0, 1, 0),
      x = up.clone().cross(z).normalize(), y = z.clone().cross(x);
    const wood = P.skin === 'plank', off = R(), rnd = () => (R() - .5) * 2, ring = []; let s0 = floor(R() * 4), W = w / 2, D = h / 2;
    // places of the eight long edges, then on which face they lie and how far across it
    const E = [[1, 0, W, -D + e], [1, 0, W, D - e], [0, 1, W - e, D], [0, 1, -W + e, D], [-1, 0, -W, D - e], [-1, 0, -W, -D + e], [0, -1, -W + e, -D], [0, -1, W - e, -D]].slice(lean ? 1 : 0,
      lean ? 5 : 8), k0 = lean ? 1 : 0;
    const across = (k, wide) => { const q = wide ? w : h, s = k & 1 ? 1 : 0; if (!wood) return (s ? q : 0) * P.su + off; if (many) return (wide ? s * many : s * .25) / 4;
      const part = min(1, q / .15) * .92, c = ((s0 + (k >> 1)) % 4 + .5) / 4; return c + (s - .5) * part / 4; };
    const U = E.map((q, k) => across(k + k0, q[1] !== 0)), put = (t, inset, nz, lit) => {
      const s = lerp(1, to, t), tw = twist * (t - .5), ct = cos(tw), st = sin(tw), ox = rnd() * j, oy = rnd() * j + bow * sin(t * PI), d = t * L + inset, r = [];
      const pts = nz ? [[W - e, -D + e, U[0]], [W - e, D - e, U[2]], [-W + e, D - e, U[3]], [-W + e, -D + e, U[6]]] : E;
      for (let k = 0; k < pts.length; k++) { const px = (nz ? pts[k][0] : pts[k][2]) * s + rnd() * j * .5, py = (nz ? pts[k][1] : pts[k][3]) + rnd() * j * .4, qx = px * ct - py * st + ox,
          qy = px * st + py * ct + oy, nx = nz ? 0 : pts[k][0] * ct - pts[k][1] * st, ny = nz ? 0 : pts[k][0] * st + pts[k][1] * ct;
        r.push(this.v(a[0] + x.x * qx + y.x * qy + z.x * d, a[1] + x.y * qx + y.y * qy + z.y * d, a[2] + x.z * qx + y.z * qy + z.z * d, x.x * nx + y.x * ny + z.x * nz, x.y * nx + y.y * ny + z.y * nz,
          x.z * nx + y.z * ny + z.z * nz, nz ? (wood ? pts[k][2] : pts[k][0] * P.su + off) : U[k], nz ? pts[k][1] * P.sv * 4 + off : d * P.sv + off, l * lit));
      }
      return r; };
    for (let i = 0; i <= n; i++) ring.push(put(i / n, i === 0 ? e : i === n ? -e : 0, 0, 1));
    const last = lean ? 3 : open ? 5 : 8; for (let i = 0; i < n; i++) for (let k = 0; k < last; k++) { const k1 = (k + 1) % 8; this.q(ring[i][k], ring[i][k1], ring[i + 1][k1], ring[i + 1][k]); }
    if (!lean) for (const s of [0, 1]) { const c = put(s, 0, s ? 1 : -1, end), g = ring[s * n], F = s ? (a, b, c) => this.f(a, b, c) : (a, b, c) => this.f(a, c, b); F(c[0], c[1], c[2]);
      F(c[0], c[2], c[3]);
      for (const [p, q, i, k] of [[0, 1, 0, 1], [1, 2, 2, 3], [2, 3, 4, 5], ...(open ? [] : [[3, 0, 6, 7]])]) { F(g[i], g[k], c[q]); F(g[i], c[q], c[p]); }
      F(g[1], g[2], c[1]); F(g[3], g[4], c[2]); if (!open) { F(g[5], g[6], c[3]); F(g[7], g[0], c[0]); } }
    return this;
  }
  // a thin rod: chair legs, rungs, nails
  stick(a, b, r, k = 5, r1 = r) { return this.tube([a, b], t => t ? r1 : r, { k }); }
  // a block standing at x, y (its foot), z
  box(x, y, z, w, h, d, o = {}) { return this.board([x, y + h / 2, z - d / 2], [x, y + h / 2, z + d / 2], w, h, { j: 0, ...o }); }
  // a round thing along a line: rope, branch, trunk. r: thickness, or function of the way 0..1. o: k sides, knob bumps, cap lightness of cut ends (0: open), wrap how often the skin goes around
  tube(pts, r, o = {}) {
    const { k = 6, knob = 0, cap = 0, wrap = 0, flat = 1 } = o, P = this.pen, l = this.lot(), n = pts.length, rad = typeof r === 'function' ? r : () => r, A = pts.map(p => p.isVector3 ? p : V3(...p)),
      off = R(), T = V3(), N = V3(1, 0, 0), B = V3(), rows = [];
    let s = 0;
    if (P.skin === 'rope') this.w2 = this.w2 & 0xffffff | min(255, rad(.5) / .06 * 255) << 24;                 // the shader must know how thick a rope is
    const rep = wrap || max(1, Math.round(rad(.5) * TAU * P.su)); if (o.side) N.set(...o.side); let first, lastC;
    for (let i = 0; i < n; i++) {
      T.copy(A[min(n - 1, i + 1)]).sub(A[max(0, i - 1)]).normalize(); if (i === 0 && abs(T.dot(N)) > .9) N.set(0, 0, 1); N.addScaledVector(T, -N.dot(T)).normalize(); B.copy(T).cross(N);
      if (i) s += A[i].distanceTo(A[i - 1]);
      const t = i / (n - 1), q = rad(t), row = [];
      for (let c = 0; c <= k; c++) { const a = c / k * TAU, ca = cos(a), sa = sin(a) * flat, z = q * (knob && c < k ? 1 + (R() - .5) * 2 * knob : 1); if (c === k) { const f = row[0] * 3;
        row.push(this.v(0, 0, 0, 1, 0, 0, rep, s * P.sv + off, l)); const g = row[k] * 3;
        for (let m = 0; m < 3; m++) { this.p[g + m] = this.p[f + m]; this.nor[g + m] = this.nor[f + m]; } continue; }
        row.push(this.v(A[i].x + (N.x * ca + B.x * sa) * z, A[i].y + (N.y * ca + B.y * sa) * z, A[i].z + (N.z * ca + B.z * sa) * z, N.x * ca + B.x * sa, N.y * ca + B.y * sa, N.z * ca + B.z * sa,
          c / k * rep, s * P.sv + off, l)); }
      rows.push(row); if (i === 0) first = T.clone(); lastC = T.clone();
    }
    for (let i = 0; i < n - 1; i++) for (let c = 0; c < k; c++) this.q(rows[i][c], rows[i][c + 1], rows[i + 1][c + 1], rows[i + 1][c]);
    if (cap) for (const [row, c, d, s] of [[rows[0], A[0], first.negate(), -1], [rows[n - 1], A[n - 1], lastC, 1]]) { const m = this.m; this.m = new THREE.Matrix4(); const old = this.k;
      this.k = SKIN.plain;
      const w = c.clone().applyMatrix4(m), dn = d.clone().transformDirection(m), mid = this.v(w.x + dn.x * .004, w.y + dn.y * .004, w.z + dn.z * .004, dn.x, dn.y, dn.z, .5, .5, l * cap * .8),
        e = [];
      for (let q = 0; q < k; q++) { const f = row[q] * 3; e.push(this.v(this.p[f], this.p[f + 1], this.p[f + 2], dn.x, dn.y, dn.z, .5 + cos(q / k * TAU) * .1, .5 + sin(q / k * TAU) * .1, l * cap)); }
      for (let q = 0; q < k; q++) s > 0 ? this.f(mid, e[q], e[(q + 1) % k]) : this.f(mid, e[(q + 1) % k], e[q]); this.m = m; this.k = old; }
    return this;
  }
  // a turned thing around y. line: [radius, height] from below to above; hard corners stay hard
  lathe(line, k = 8, o = {}) {
    const P = this.pen, l = o.l || this.lot(), n = line.length, seg = [], off = R(), wob = o.wob || 0; let s = 0;
    for (let i = 0; i < n - 1; i++) { const dx = line[i + 1][0] - line[i][0], dy = line[i + 1][1] - line[i][1], L = hypot(dx, dy) || 1; seg.push([dy / L, -dx / L, L]); }
    const rep = o.wrap || max(1, Math.round(max(...line.map(p => p[0])) * TAU * P.su)), W = wob ? Array.from({ length: k }, () => 1 + (R() - .5) * 2 * wob) : null;
    const row = (r, y, nr, ny, v, li) => { const a = []; for (let c = 0; c <= k; c++) { const t = c / k * TAU, ca = cos(t), sa = sin(t), q = W ? r * W[c % k] : r;
      a.push(this.v(ca * q, y, -sa * q, ca * nr, ny, -sa * nr, c / k * rep, v, l * li)); } return a; };
    let low = null; for (let i = 0; i < n - 1; i++) { const [nr, ny, L] = seg[i], pr = seg[i - 1], nx = seg[i + 1], soft = (a, b) => a && a[0] * b[0] + a[1] * b[1] > (o.round ? .1 : .55);
      const li = line[i][2] ?? 1, lj = line[i + 1][2] ?? 1; if (!low || !soft(pr, seg[i])) low = row(line[i][0], line[i][1], nr, ny, s * P.sv + off, li);
      const sm = soft(nx, seg[i]), up = row(line[i + 1][0], line[i + 1][1], sm ? nr + nx[0] : nr, sm ? ny + nx[1] : ny, (s += L) * P.sv + off, lj);
      for (let c = 0; c < k; c++) { if (line[i][0] > 1e-4) this.f(low[c], low[c + 1], up[c + 1]); if (line[i + 1][0] > 1e-4) this.f(low[c], up[c + 1], up[c]); } low = up; }
    return this;
  }
  ball(x, y, z, r, k = 6, sq = 1, o = {}) { const m = max(2, k >> 1), a = []; for (let i = 0; i <= m; i++) { const t = -PI / 2 + i / m * PI; a.push([max(0, cos(t)) * r, sin(t) * r * sq]); } this.at(x,
    y, z, R() * 6);
    this.lathe(a, k, { round: true, ...o }); return this.back(); }
  // a surface from a formula: f(u, v) gives [x, y, z], and optionally the lightness, a tone() and the place in the skin. back: also seen from behind, that far away. turn: the grain runs along u instead of v
  sheet(nu, nv, f, o = {}) {
    const { back = 0, tu = 1, tv = 1, flip = false, turn = false } = o, P = this.pen, l = this.lot(), pts = [], W = nu + 1, off = o.off ?? R();
    for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) pts.push(f(i / nu, j / nv));
    const at = (i, j) => pts[min(nv, max(0, j)) * W + min(nu, max(0, i))], side = (sg, gap) => { const id = [];
      for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { let a = at(i - 1, j), b = at(i + 1, j), c = at(i, j - 1), d = at(i, j + 1);
        const p = at(i, j), one = (p, q) => abs(p[0] - q[0]) + abs(p[1] - q[1]) + abs(p[2] - q[2]) < 1e-5;
        if (one(a, b)) { const m = j ? j - 1 : 1; a = at(i - 1, m); b = at(i + 1, m); } if (one(c, d)) { const m = i ? i - 1 : 1; c = at(m, j - 1); d = at(m, j + 1); }   // where a row shrinks to a point its neighbour decides
        const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = d[0] - c[0], vy = d[1] - c[1], vz = d[2] - c[2]; let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
        const L = sg / (hypot(nx, ny, nz) || 1); nx *= L; ny *= L; nz *= L; if (p[4]) this.t = p[4];
        id.push(this.v(p[0] + nx * gap, p[1] + ny * gap, p[2] + nz * gap, nx, ny, nz, p[5] ?? (turn ? j / nv : i / nu) * tu + off, p[6] ?? (turn ? i / nu : j / nv) * tv + off, l * (p[3] ?? 1))); }
      for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = id[j * W + i], b = id[j * W + i + 1], c = id[(j + 1) * W + i + 1], d = id[(j + 1) * W + i];
        sg > 0 ? this.q(a, b, c, d) : this.q(a, d, c, b); } };
    side(flip ? -1 : 1, 0); if (back) side(flip ? 1 : -1, back); return this;
  }
  // a stone in a wall: pillow-shaped face, soft edges down to the joint. c: its four corners [x, y] against the clock, d: how far it stands out, edge: how light the joint is.
  // The wall is a function put(x along, y up, d out) -> [x, y, z]
  face(put, c, d, o = {}) {
    const P = this.pen, l = this.lot() * (o.l || 1), mx = (c[0][0] + c[1][0] + c[2][0] + c[3][0]) / 4, my = (c[0][1] + c[1][1] + c[2][1] + c[3][1]) / 4, off = R() * 3, out = [], inn = [], q = V3(),
      g = V3(), h = V3(), t0 = (R() - .5) * .3, t1 = (R() - .5) * .3, soft = o.soft ?? .045, edge = o.edge ?? .68;
    const add = (x, y, z, tx, ty, li) => { const a = put(x, y, 0), b = put(x + .02, y, 0), k = put(x, y + .02, 0), p = put(x, y, z); g.set(b[0] - a[0], b[1] - a[1], b[2] - a[2]).normalize();
      h.set(k[0] - a[0], k[1] - a[1], k[2] - a[2]).normalize(); q.copy(g).cross(h).normalize().addScaledVector(g, tx).addScaledVector(h, ty);
      return this.v(p[0], p[1], p[2], q.x, q.y, q.z, x * P.su + off, y * P.sv + off, l * li); };
    for (const [x, y] of c) { const dx = mx - x, dy = my - y, L = hypot(dx, dy), k = min(.34, soft * 1.4 / L), sx = dx / L, sy = dy / L; out.push(add(x, y, -.02, -sx * 1.1, -sy * 1.1, edge));
      inn.push(add(x + dx * k, y + dy * k, d * (.85 + t0 * sign(dx) + t1 * sign(dy)), -sx * .4, -sy * .4, 1)); }
    const mid = add(mx, my, d * (o.flat ? 1 : 1.2), 0, 0, 1.05); for (let k = 0; k < 4; k++) { const m = (k + 1) % 4; this.q(out[k], out[m], inn[m], inn[k]); this.f(inn[k], inn[m], mid);
    } return this;
  }
  // a loose stone or a boulder: a dented ball with flat sides
  rock(x, y, z, sx, sy, sz, o = {}) {
    const P = this.pen, l = this.lot(), n = o.n || 2, ry = o.ry ?? R() * 6, off = R() * 9, dent = o.dent ?? .22, id = {},
      D = Array.from({ length: 7 }, () => { const v = V3(R() - .5, R() - .5, R() - .5).normalize(); return [v.x, v.y, v.z, .72 + R() * .24]; }), q = V3();
    this.at(x, y, z, ry, 0, 0);
    const pos = (a, b, c) => { q.set(a, b, c).normalize(); let r = 1; for (const d of D) { const k = q.x * d[0] + q.y * d[1] + q.z * d[2]; if (k > .3) r = min(r, d[3] / k); } r *= 1 - R() * dent * .4;
      return [q.x * r, q.y * r, q.z * r]; }, F = [], pt = [];
    const corner = (a, b, c) => { const key = a + ',' + b + ',' + c; if (id[key] === undefined) { id[key] = pt.length; pt.push(pos(a, b, c)); } return id[key]; };
    for (let ax = 0; ax < 3; ax++) for (const s of [-1, 1]) for (let i = 0; i < n; i++) for (let j = 0; j < n;
      j++) { const g = (u, v) => { const a = [0, 0, 0]; a[ax] = s; a[(ax + 1) % 3] = u / n * 2 - 1;
      a[(ax + 2) % 3] = v / n * 2 - 1; return corner(...a.map(t => Math.round(t * 1e4) / 1e4)); }, a = g(i, j), b = g(i + 1, j), c = g(i + 1, j + 1), d = g(i, j + 1);
      s > 0 ? F.push([a, b, c], [a, c, d]) : F.push([a, c, b], [a, d, c]);
    }
    const N = pt.map(() => [0, 0, 0]);
    for (const [a, b, c] of F) { const A = pt[a], B = pt[b], K = pt[c], ux = B[0] - A[0], uy = B[1] - A[1], uz = B[2] - A[2], vx = K[0] - A[0], vy = K[1] - A[1], vz = K[2] - A[2],
        nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
      for (const i of [a, b, c]) { N[i][0] += nx; N[i][1] += ny; N[i][2] += nz; } }
    const V = pt.map((p, i) => this.v(p[0] * sx, p[1] * sy, p[2] * sz, N[i][0] / sx, N[i][1] / sy, N[i][2] / sz, (p[0] * sx + p[1] * sy * .5) * P.su + off, (p[2] * sz + p[1] * sy * .8) * P.sv + off,
      l * (.86 + .16 * p[1])));
    for (const [a, b, c] of F) this.f(V[a], V[b], V[c]); return this.back();
  }
  // a flat picture card with the light of a round body (n), for leaves and hanging ends. o0, u, v: corner and the two sides. kite: with a point at its foot and one at its end, for buds
  card(o0, u, v, n, o = {}) { const l = this.lot(), [u0, v0, u1, v1] = o.uv || [0, 0, 1, 1], lo = o.lo ?? 1, hi = o.hi ?? 1, sw = this.sway,
      C = (o.kite ? [[.5, 0], [1, .42], [.5, 1], [0, .42]] : [[0, 0], [1, 0], [1, 1], [0, 1]]).map(([a, b]) => { this.sway = sw * (o.hang ? 1 - b : b);
      return this.v(o0[0] + u[0] * a + v[0] * b, o0[1] + u[1] * a + v[1] * b, o0[2] + u[2] * a + v[2] * b, n[0], n[1], n[2], lerp(u0, u1, a), lerp(v0, v1, b), l * lerp(lo, hi, b)); });
    this.sway = sw; this.q(...C); return this; }
}

/* ================= baked light ================= */
// How open to the sky every corner of a place is and how much light its lamps send there. All shapes go into a coarse grid. For the cells next to a surface, short walks
// find out what is in the way, separately for the six sides of the cell; a corner then mixes the three sides it looks to.
// WAYS: for the sides +x -x +y -y +z -z the directions light comes from: x, y, z, weight. WALK: the steps, in cells
const WALK = [1, 2.1, 3.9, 7, 13], WAYS = Array.from({ length: 6 }, (_, f) => {
  const a = []; let all = 0;
  for (let i = 0; i < 15; i++) { const y = 1 - (i + .5) / 7.5, r = sqrt(1 - y * y), t = i * 2.39996, d = [cos(t) * r, y, sin(t) * r], k = d[f >> 1] * (f & 1 ? -1 : 1), w = k * (.62 + .38 * y);
    if (k > .2) { all += w;
      a.push(...d, w); } }
  return Float32Array.from(a, (v, i) => i % 4 === 3 ? v / all : v);
});
// cell: size of the grid, ground(x, z): height of the ground or null, lamps: [x, y, z, power], low: light in the darkest corner, soft: batches that throw no shade (leaves, glass), lift: their least openness
function shade(list, { cell = .16, ground = () => 0, lamps = [], low = .16, soft = [], lift = 0 } = {}) {
  let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9, all = 1;
  for (const b of list) { const p = b.p; all += b.n; for (let i = 0; i < b.n * 3; i += 3) { const x = p[i], y = p[i + 1], z = p[i + 2]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y;
    if (y > y1) y1 = y;
    if (z < z0) z0 = z; if (z > z1) z1 = z; } }
  x0 -= cell; y0 -= cell; z0 -= cell;
  const nx = floor((x1 - x0) / cell) + 3, ny = floor((y1 - y0) / cell) + 3, nz = floor((z1 - z0) / cell) + 3, sl = nx * ny, grid = new Float32Array(sl * nz),
    land = new Float32Array(nx * nz).fill(-1e6), q = 1 / cell;
  if (ground) {   // the ground is smooth: asked for at every fourth cell, the rest lies in between
    const mx = (nx >> 2) + 2, mz = (nz >> 2) + 2, G = new Float32Array(mx * mz); for (let z = 0; z < mz; z++) for (let x = 0; x < mx;
      x++) G[z * mx + x] = (ground(x0 + (x * 4 + .5) * cell, z0 + (z * 4 + .5) * cell) - y0) * q;
    for (let z = 0; z < nz; z++) for (let x = 0; x < nx; x++) { const i = (z >> 2) * mx + (x >> 2), u = (x & 3) / 4, v = (z & 3) / 4;
      land[z * nx + x] = (G[i] * (1 - u) + G[i + 1] * u) * (1 - v) + (G[i + mx] * (1 - u) + G[i + mx + 1] * u) * v; }
  }
  // how much of each cell is filled. Small triangles count where they are, large ones are sampled from their shortest side to the corner across from it
  for (const b of list) { if (soft.includes(b)) continue; const p = b.p; for (let part = 0; part < 2; part++) { const t = b.tri[part]; for (let i = 0; i < t.length; i += 3) {
    const a = t[i] * 3, c = t[i + 1] * 3, d = t[i + 2] * 3;
    let ax = (p[a] - x0) * q, ay = (p[a + 1] - y0) * q, az = (p[a + 2] - z0) * q, ux = (p[c] - x0) * q - ax, uy = (p[c + 1] - y0) * q - ay, uz = (p[c + 2] - z0) * q - az, vx = (p[d] - x0) * q - ax,
      vy = (p[d + 1] - y0) * q - ay, vz = (p[d + 2] - z0) * q - az;
    const cx = uy * vz - uz * vy, cy = uz * vx - ux * vz, cz = ux * vy - uy * vx, area = sqrt(cx * cx + cy * cy + cz * cz) * .65; let lu = ux * ux + uy * uy + uz * uz,
      lv = vx * vx + vy * vy + vz * vz;
    if (lu < 1.4 && lv < 1.4) { grid[(ax + (ux + vx) * .333 | 0) + (ay + (uy + vy) * .333 | 0) * nx + (az + (uz + vz) * .333 | 0) * sl] += area; continue; }
    const wx = vx - ux, wy = vy - uy, wz = vz - uz, lw = wx * wx + wy * wy + wz * wz;
    if (lv < lu && lv <= lw) { const x = ux, y = uy, z = uz, l = lu; ux = vx; uy = vy; uz = vz; lu = lv; vx = x; vy = y; vz = z; lv = l; } else if (lw < lu) { ax += ux; ay += uy; az += uz; vx = -ux;
      vy = -uy; vz = -uz; lv = lu;
      ux = wx; uy = wy; uz = wz; lu = lw; }
    const n = Math.ceil(sqrt(lu) * .9) || 1, m = Math.ceil(sqrt(lv) * .9) || 1, w = area * 2 / (n * m);
    for (let j = 0; j < m; j++) { const f = (j + .5) / m, r = 1 - f; for (let k = 0; k < n; k++) { const g = (k + .5) / n * r;
      grid[(ax + ux * g + vx * f | 0) + (ay + uy * g + vy * f | 0) * nx + (az + uz * g + vz * f | 0) * sl] += w * r; } } } } }
  const far = 6 * q, slot = new Int32Array(grid.length), sky = new Float32Array(all * 6).fill(-1), glow = new Float32Array(all * 6); let used = 0;
  const open = (x, y, z, f) => { const W = WAYS[f]; let sum = 0; for (let w = 0; w < W.length; w += 4) { let o = 1;
    for (let n = 0; n < 5; n++) { const s = WALK[n], i = x + W[w] * s | 0, j = y + W[w + 1] * s | 0, k = z + W[w + 2] * s | 0; if (i < 0 || k < 0 || i >= nx || k >= nz) break;
      if (j < land[k * nx + i]) { o *= .45; break;
      } if (j < 0 || j >= ny) break; const g = grid[i + j * nx + k * sl]; if (g > .02) { o *= 1 - (g < 1 ? g : 1) * (1 - s * .022); if (o < .04) break; } }
    sum += W[w + 3] * o; } return low + (1 - low) * sum ** .75; };
  const lit = (x, y, z, at) => { for (const [lx, ly, lz, power] of lamps) { const dx = (lx - x0) * q - x, dy = (ly - y0) * q - y, dz = (lz - z0) * q - z, d = sqrt(dx * dx + dy * dy + dz * dz) + .01;
    if (d > far) continue;
    const m = d * cell; let t = power / (.35 + m * m * .55) * (1 - m / 6);
    for (let s = 1.2; t > .006 && s < d - 1.6; s += 1.8) { const k = s / d, g = grid[(x + dx * k | 0) + (y + dy * k | 0) * nx + (z + dz * k | 0) * sl]; if (g > .02) t *= 1 - (g < 1 ? g : 1) * .88; }
    if (t > .006) for (let f = 0; f < 6; f++) glow[at + f] += t * max(0, (f < 2 ? dx : f < 4 ? dy : dz) / d * (f & 1 ? -.8 : .8) + .2); } };
  for (const b of list) { const p = b.p, N = b.nor, C = b.c, least = soft.includes(b) ? lift : 0; for (let i = 0; i < b.n; i++) {
    const a = i * 3, X = N[a], Y = N[a + 1], Z = N[a + 2], x = clamp((p[a] - x0) * q + X * 1.15 | 0, 0, nx - 1), y = clamp((p[a + 1] - y0) * q + Y * 1.15 | 0, 0, ny - 1),
      z = clamp((p[a + 2] - z0) * q + Z * 1.15 | 0, 0, nz - 1), c = x + y * nx + z * sl;
    let s = slot[c]; if (!s) { s = slot[c] = ++used; if (lamps.length) lit(x + .5, y + .5, z + .5, s * 6); } let o = 0, l = 0;
    for (let k = 0; k < 3; k++) { const n = N[a + k], w = n * n; if (w < .04) continue; const at = s * 6 + k * 2 + (n < 0 ? 1 : 0);
      if (sky[at] < 0) sky[at] = open(x + .5, y + .5, z + .5, k * 2 + (n < 0 ? 1 : 0));
      o += w * sky[at]; l += w * glow[at]; }
    C[i * 12 + 4] = 255 * min(1, max(least, o)); C[i * 12 + 7] = 255 * sqrt(min(1, l)); } }
}
// where a batch has something that can be in the way (everything but walls and rock): a coarse grid of 1 m around its core
const VEIL = 1, STAY = [SKIN.stone, SKIN.lime, SKIN.cut];
function veil(b) {
  const p = b.p, c = b.c; let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9; const t = b.tri[CORE], own = [];
  for (let i = 0; i < t.length; i += 3) { if (STAY.includes(c[t[i] * 12 + 3])) continue; _a.fromArray(p, t[i] * 3); _b.fromArray(p, t[i + 1] * 3).sub(_a); _c.fromArray(p, t[i + 2] * 3).sub(_a).cross(_b).normalize(); if (abs(_c.y) > .985) continue;      // floors and table tops hide nobody
    own.push(i); for (let k = 0; k < 3; k++) { const a = t[i + k] * 3; x0 = min(x0, p[a]); x1 = max(x1, p[a]); y0 = min(y0, p[a + 1]); y1 = max(y1, p[a + 1]); z0 = min(z0, p[a + 2]); z1 = max(z1, p[a + 2]); } }
  if (!own.length || max(x1 - x0, y1 - y0, z1 - z0) < .7) return null; x0 -= VEIL * 1.5; y0 -= VEIL * 1.5; z0 -= VEIL * 1.5;      // small things hide nobody
  const nx = floor((x1 - x0) / VEIL) + 3, ny = floor((y1 - y0) / VEIL) + 3, nz = floor((z1 - z0) / VEIL) + 3, on = new Uint8Array(nx * ny * nz);
  for (const i of own) { const a = t[i] * 3, d = t[i + 1] * 3, e = t[i + 2] * 3, n = Math.ceil(max(hypot(p[d] - p[a], p[d + 1] - p[a + 1], p[d + 2] - p[a + 2]), hypot(p[e] - p[a], p[e + 1] - p[a + 1], p[e + 2] - p[a + 2])) / .5) || 1;
    for (let j = 0; j <= n; j++) for (let k = 0; k <= n - j; k++) { const u = j / n, v = k / n, at = m => p[a + m] + (p[d + m] - p[a + m]) * u + (p[e + m] - p[a + m]) * v; on[floor((at(0) - x0) / VEIL) + floor((at(1) - y0) / VEIL) * nx + floor((at(2) - z0) / VEIL) * nx * ny] = 1; } }
  return { x0, y0, z0, nx, ny, nz, on };
}
const NORM = (b, k, i) => new THREE.InterleavedBufferAttribute(b, 4, i, true);
function geometry(b) {
  if (b.geo) return b.geo; const g = b.geo = new THREE.BufferGeometry(), n = b.n, [a, f, s] = b.tri, idx = new (n > 65535 ? Uint32Array : Uint16Array)(a.length + f.length + s.length); idx.set(a);
  idx.set(f, a.length);
  idx.set(s, a.length + f.length);
  const nor = new Int8Array(n * 4); for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) nor[i * 4 + k] = Math.round(b.nor[i * 3 + k] * 127);
  g.setAttribute('position', new THREE.BufferAttribute(b.p.slice(0, n * 3), 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 4, true));
  g.setAttribute('aSkin', new THREE.BufferAttribute(b.uv.slice(0, n * 2), 2));
  const c = new THREE.InterleavedBuffer(b.c.slice(0, n * 12), 12); ['aTint', 'aSurf', 'aMove'].forEach((k, i) => g.setAttribute(k, NORM(c, k, i * 4)));
  if (b.pic) g.setAttribute('uv', new THREE.BufferAttribute(b.pic.slice(0, n * 2), 2));
  g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeBoundingSphere(); g.userData = { core: a.length, fine: f.length, shade: s.length, veil: veil(b) }; return g;
}
// one draw call. near: distance up to which the small things are drawn, far: from there on only the simple shape of the shadow is drawn
const _a = V3(), _b = V3();
function piece(b, mat, parent, { shadow = true, near = 34, far = 95 } = {}) {
  const g = geometry(b), { core, fine, shade: simple } = g.userData, m = new THREE.Mesh(g, mat), c = g.boundingSphere.center; m.castShadow = shadow; m.receiveShadow = true;
  if (simple) m.onBeforeShadow = () => g.setDrawRange(core + fine, simple);
  if (fine || simple) m.onBeforeRender = (r, s, cam) => { const d = _a.setFromMatrixPosition(cam.matrixWorld).distanceTo(_b.copy(c).applyMatrix4(m.matrixWorld));
    simple && d > far ? g.setDrawRange(core + fine, simple) : g.setDrawRange(0, core + (d < near ? fine : 0)); };
  if (g.userData.veil && mat.userData.open) VEILS.push({ m, mat, open: mat.userData.open, v: g.userData.veil, c, r: g.boundingSphere.radius });
  parent.add(m); return m;
}
// Every frame: which batches have something in the line of sight right now? These wear the material with the window
const VEILS = [], _m = new THREE.Matrix4(), _eye = V3(), _you = V3(), _c = V3();
every(() => {
  const on = ENV.see[3] > 0, eye = SEE.eye, you = SEE.at;
  for (const q of VEILS) {
    let need = false;
    if (on && q.m.parent.visible) {   // first the ball around the batch, then steps along the line: at the line itself, above and below it
      _c.copy(q.c).applyMatrix4(q.m.matrixWorld); _a.subVectors(you, eye); const l = _a.lengthSq(), t = clamp(_b.subVectors(_c, eye).dot(_a) / l, 0, 1), r = q.r + 1.2; if (_b.copy(eye).addScaledVector(_a, t).distanceToSquared(_c) < r * r) {
        _m.copy(q.m.matrixWorld).invert(); _eye.copy(eye).applyMatrix4(_m); _you.copy(you).applyMatrix4(_m); const { x0, y0, z0, nx, ny, nz, on: G } = q.v, n = Math.ceil(sqrt(l) / .4);
        for (let i = 0; i < n * .94 && !need; i++) { const k = i / n, x = (_eye.x + (_you.x - _eye.x) * k - x0) / VEIL, y = (_eye.y + (_you.y - _eye.y) * k - y0) / VEIL, z = (_eye.z + (_you.z - _eye.z) * k - z0) / VEIL;
          for (let j = 0; j < 27; j++) { const X = floor(x + (j % 3 - 1) * .7), Y = floor(y + (floor(j / 3) % 3 - 1) * (.4 + k)), Z = floor(z + (floor(j / 9) - 1) * .7); if (X >= 0 && Y >= 0 && Z >= 0 && X < nx && Y < ny && Z < nz && G[X + Y * nx + Z * nx * ny]) { need = true; break; } } } } }
    const w = need ? q.open : q.mat; if (q.m.material !== w) q.m.material = w;
  }
});
// an invisible block that can be tapped on
const NONE = new THREE.MeshBasicMaterial({ visible: false });
const touch = (parent, x, y, z, w, h, d) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), NONE); m.position.set(x, y, z); parent.add(m); return m; };

/* ================= pictures, steam, light of the lamps ================= */
const LAMPS = [];                                            // functions that get the strength of all lamps, 0..1
export const LAMP = { light: null, lent: false };              // the only real point light of the world. It hangs in the beach bar; an open fire far away from there may borrow it (fire.js)
// fx.js draws a soft halo at every object with this mark
function glows(parent, x, y, z, size = .9, color = '#a86a28') { const o = new THREE.Object3D(); o.position.set(x, y, z); o.userData.halo = { size, color }; o.updateMatrix();
  o.matrixAutoUpdate = false; parent.add(o); }
let PIC = null;
// a page of the old letter: brown edges, closely written, with a small drawing of the rock in the sea
function letter(g, X, Y, W, H) {
  const R = seeded(7), side = (x0, y0, x1, y1) => { const q = g.createLinearGradient(x0, y0, x1, y1); q.addColorStop(0, 'rgba(112,64,24,.75)'); q.addColorStop(.35, 'rgba(150,96,44,.25)');
    q.addColorStop(1, 'rgba(170,120,60,0)');
    g.fillStyle = q; g.fillRect(0, 0, W, H); };
  g.save(); g.translate(X, Y); g.fillStyle = '#f3e5c3'; g.fillRect(0, 0, W, H); for (let i = 0; i < 9; i++) { g.fillStyle = `rgba(160,110,56,${.04 + R() * .07})`; g.beginPath();
    g.ellipse(R() * W, R() * H, 14 + R() * 34, 10 + R() * 24, R() * 3, 0, TAU); g.fill(); }
  side(0, 0, 26, 0); side(W, 0, W - 26, 0); side(0, 0, 0, 24); side(0, H, 0, H - 24); g.strokeStyle = 'rgba(120,76,36,.4)'; g.lineWidth = 2; g.beginPath(); g.moveTo(W / 2, 0); g.lineTo(W / 2, H);
  g.stroke();
  g.strokeStyle = '#4a2a18'; g.lineWidth = 1.5; g.lineJoin = 'round'; for (let i = 0; i < 10; i++) { const y = 28 + i * 15.5, end = i > 5 ? 134 : W - 24; let x = 22 + R() * 5; g.beginPath();
    while (x < end) { g.moveTo(x, y);
      for (const stop = x + 9 + R() * 30; x < stop && x < end; x += 4.4) g.quadraticCurveTo(x + 1.6, y - (R() < .2 ? 10 : 5.5), x + 4.4, y + (R() < .12 ? 4 : 0)); x += 6; } g.stroke(); }
  g.lineWidth = 1.8; g.beginPath(); g.moveTo(146, 166); [[162, 134], [170, 140], [182, 112], [189, 108], [199, 126], [206, 124], [218, 150], [232, 166]].forEach(p => g.lineTo(...p)); g.stroke();
  g.lineWidth = 1; g.beginPath();
  for (let i = 0; i < 9; i++) { g.moveTo(170 + i * 5, 163 - i * 1.5); g.lineTo(184 + i * 2.6, 126 + i * 3); } for (const y of [170, 175]) { g.moveTo(142, y);
    for (let x = 142; x < 236; x += 8) g.quadraticCurveTo(x + 4, y - 3, x + 8, y); } g.stroke();
  g.beginPath(); g.arc(222, 122, 6, 0, TAU); for (let i = 0; i < 9; i++) { const a = i / 9 * TAU; g.moveTo(222 + cos(a) * 9, 122 + sin(a) * 9); g.lineTo(222 + cos(a) * 13, 122 + sin(a) * 13);
  } g.stroke(); g.restore();
}
// the painter's picture of the island: the rock is done, the sky is done, only the pink of the sunset is missing. There the canvas is still bare
function oil(g, X, Y, W, H) {
  const R = seeded(23), r2 = a => (R() - .5) * 2 * a, css = (c, k, a = 1) => `rgba(${[1, 3, 5].map(i => clamp(parseInt(c.slice(i, i + 2), 16) * k, 0, 255) | 0)},${a})`, any = l => l[floor(R() * l.length)];
  // one stroke of a flat brush: its body, and two hairs in it that are lighter or darker
  const stroke = (x, y, dx, dy, w, c, a = .94) => { x *= W; y *= H; dx *= W; dy *= H; const L = hypot(dx, dy), nx = -dy / L, ny = dx / L, k = .92 + .16 * R(), bow = r2(.1) * L; [[0, w, css(c, k, a)], [r2(w * .34), w * .2, css(c, k * 1.16, .55)], [r2(w * .34), w * .2, css(c, k * .82, .5)]].forEach(([o, q, s]) => { const ox = nx * o, oy = ny * o;
    g.strokeStyle = s; g.lineWidth = q; g.beginPath(); g.moveTo(x + ox - dx / 2, y + oy - dy / 2); g.quadraticCurveTo(x + ox + nx * bow, y + oy + ny * bow, x + ox + dx / 2, y + oy + dy / 2); g.stroke(); }); };
  const shape = (l, c) => { g.beginPath(); l.forEach(([x, y]) => g.lineTo(x * W, y * H)); g.closePath(); g.fillStyle = c; g.fill(); };
  g.save(); g.translate(X, Y); g.beginPath(); g.rect(0, 0, W, H); g.clip(); g.fillStyle = '#e8dcc2'; g.fillRect(0, 0, W, H); g.lineCap = 'round'; const SEA = .67;
  const wash = (y0, y1, list) => { const q = g.createLinearGradient(0, y0 * H, 0, y1 * H); for (const [t, c] of list) q.addColorStop(t, c); g.fillStyle = q; g.fillRect(0, y0 * H, W, (y1 - y0) * H); };      // first thin colour, over it the strokes
  wash(0, SEA, [[0, '#4270ae'], [.3, '#6b9ac3'], [.52, '#b4cbc8'], [.62, '#ecd9b6'], [.84, '#efd6ac'], [1, '#f2c46c']]); wash(SEA, 1, [[0, '#6798b0'], [.3, '#41789a'], [1, '#235878']]);
  for (let i = 0; i < 620; i++) { const y = .02 + .63 * (i / 620), t = (y + r2(.03)) / SEA, x = .04 + .92 * R(); if (t > .52 && t < .84 && R() < .93 - 2.2 * max(0, t - .76) - 3 * max(0, .60 - t)) continue; stroke(x, y, .05 + .06 * R(), r2(.06), 3.5 + 4 * R(), t < .2 ? any(['#3a68aa', '#4676b4', '#3f6fa8']) : t < .4 ? any(['#5a8cbd', '#6d9cc4', '#5586b8']) : t < .56 ? any(['#8db2c8', '#a9c4c9', '#c3d0c0']) : t < .84 ? '#efd9b4' : any(['#f0bd62', '#f4cc78', '#eaae54', '#f8dc92']), .6); }
  for (let i = 0; i < 20; i++) stroke(.1 + .8 * R(), .17 + .16 * R(), .10, r2(.01), 5, any(['#e9ecdf', '#d3dfe0', '#f3ead2']), .8);
  g.strokeStyle = 'rgba(80,66,60,.32)'; g.lineWidth = 1; for (let i = 0; i < 7; i++) { const y = (.40 + i * .024) * H, x = (.06 + .1 * R()) * W; g.beginPath(); g.moveTo(x, y); g.lineTo(x + W * (.2 + .1 * R()), y - 2 + r2(3)); g.moveTo(W * (.70 + .1 * R()), y); g.lineTo(W * .95, y + r2(3)); g.stroke(); }      // pencil: here it goes on
  g.fillStyle = '#ffeeb4'; g.beginPath(); g.arc(.83 * W, .60 * H, .034 * W, 0, 7); g.fill();
  shape([[.03, SEA], [.06, .64], [.1, .615], [.14, .60], [.17, .625], [.2, SEA]], '#7d6c98'); for (let i = 0; i < 14; i++) stroke(.06 + .11 * R(), .645, .012, .03, 3, any(['#8f7ba2', '#685885', '#a78a9d']));
  const rock = [[.2, SEA], [.235, .60], [.262, .555], [.283, .47], [.318, .415], [.338, .30], [.37, .24], [.392, .145], [.418, .09], [.44, .13], [.46, .112], [.488, .175], [.515, .25], [.545, .30], [.585, .345], [.612, .425], [.65, .475], [.688, .545], [.73, .585], [.775, SEA]];
  shape(rock, '#584775'); g.save(); g.beginPath(); rock.forEach(([x, y]) => g.lineTo(x * W, y * H)); g.closePath(); g.clip();
  for (let i = 0; i < 330; i++) { const y = .1 + .58 * sqrt(R()), x = .2 + .57 * R(), ridge = .43 + .035 * sin(y * 19) + .02 * sin(y * 47), lit = x > ridge + r2(.045), d = lit ? .30 + r2(.25) : -.28 + r2(.25), l = .05 + .06 * R(); stroke(x, y, d * l * .8, l, 4 + 4 * R(), lit ? any(['#b67f8a', '#c89a8a', '#a26d88', '#d9b394', '#8e6286', '#c58a82']) : any(['#453868', '#564a80', '#392f58', '#65578f', '#4b4376'])); }
  for (let i = 0; i < 26; i++) { const x = .25 + .47 * R(), y = .3 + .33 * R(); stroke(x, y, r2(.02), .09, 2.2, '#2d2547', .75); } for (let i = 0; i < 16; i++) { const x = .44 + .22 * R(), y = .16 + .9 * (x - .42) + .2 * R(); stroke(x, y, .016, .035, 3, '#ecd0ac', .85); }
  for (let i = 0; i < 26; i++) stroke(.2 + .57 * R(), .648 + .02 * R(), .06, 0, 5, '#9a8bb0', .35); g.restore();
  for (let i = 0; i < 520; i++) { const q = i / 520, y = SEA + .012 + .285 * q, x = .04 + .92 * R(), sun = abs(x - .83) < .015 + .09 * q, isle = x > .24 - .02 * q && x < .72 + .02 * q && q < .55; if (q > .12 && q < .62 && x > .44 && !sun && R() < .5) continue;
    stroke(x, y, .03 + .05 * R(), r2(.006), 2 + 3.6 * q, sun && R() < .7 ? any(['#f6d684', '#efbd5e', '#fbe9b0']) : isle && R() < .8 ? any(['#4b4678', '#5c568c', '#3d4574']) : q < .3 ? any(['#5d93ae', '#4a84a4', '#74a6b8']) : any(['#2a678a', '#21587c', '#357898', '#1c4c6e']), .7); }
  g.strokeStyle = '#f8f2e2'; g.lineWidth = 3; g.beginPath(); g.moveTo(.135 * W, .735 * H); g.lineTo(.150 * W, .66 * H); g.lineTo(.168 * W, .728 * H); g.closePath(); g.fillStyle = '#f8f2e2'; g.fill(); g.strokeStyle = '#6d3428'; g.lineWidth = 4; g.beginPath(); g.moveTo(.122 * W, .748 * H); g.quadraticCurveTo(.15 * W, .762 * H, .182 * W, .745 * H); g.stroke();      // a llaut on its way home
  g.strokeStyle = 'rgba(40,28,40,.8)'; g.lineWidth = 1.6; g.beginPath(); g.moveTo(.905 * W, .965 * H); g.lineTo(.91 * W, .925 * H); g.quadraticCurveTo(.935 * W, .925 * H, .915 * W, .944 * H); g.quadraticCurveTo(.945 * W, .955 * H, .905 * W, .965 * H); g.quadraticCurveTo(.93 * W, .975 * H, .96 * W, .955 * H); g.stroke(); g.restore();
}
// the drawn signs, the plaque, the painting and the letter share one texture
function pictures(TX) {
  const c = document.createElement('canvas'), W = c.width = 768, HH = c.height = 512, g = c.getContext('2d'),
    at = { sign: [0, 0, 512, 160], happySign: [0, 160, 256, 96], plaque: [0, 256, 256, 256], painting: [384, 212, 384, 299], paper: [512, 0, 256, 192] },
    given = Object.keys(at).filter(k => k !== 'paper' && k !== 'painting' && TX[k] && TX[k].image);
  g.fillStyle = '#6b4a2c'; g.fillRect(0, 0, W, HH); letter(g, ...at.paper); oil(g, ...at.painting); const copy = () => { for (const k of given) g.drawImage(TX[k].image, ...at[k]); }; copy();
  PIC = {}; for (const [k, [x, y, w, h]] of Object.entries(at)) PIC[k] = [(x + 1) / W, 1 - (y + h - 1) / HH, (x + w - 1) / W, 1 - (y + 1) / HH];
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  // when main.js draws a sign again (its lettering may arrive late), the copy follows
  const state = () => { let n = 0; for (const k of given) n += TX[k].version; return n; }; let seen = state();
  every(() => { const n = state(); if (n !== seen) { seen = n; copy(); t.needsUpdate = true; } }); return t;
}
// a picture on n boards one above the other. It looks towards z, turned by ry
function panel(b, name, x, y, z, ry, w, h, n, pen, o = {}) {
  const [u0, v0, u1, v1] = PIC[name], nu = o.nu || 6; if (!b.pic) b.pic = new Float32Array(b.size * 2); b.at(x, y, z, ry, o.rx || 0, o.rz || 0).use(pen);
  for (let i = 0; i < n; i++) { const a = i / n, e = (i + 1) / n, gap = n > 1 ? .004 : 0, k = b.n, sh = n > 1 ? jit(.012) : 0, off = R();
    b.sheet(nu, 1, (u, v) => [(u - .5) * w + sh, (lerp(a, e, v) - .5) * h + (v ? -gap : gap), o.bend ? o.bend(u, lerp(a, e, v)) : 0],
      { turn: pen.skin === 'plank', tu: .24 * (pen.skin === 'plank' ? 1 : 4 * h), tv: w * .7, off: pen.skin === 'plank' ? floor(R() * 4) / 4 + .005 : off });
    for (let j = 0; j < 2; j++) for (let q = 0; q <= nu; q++) { const m = (k + j * (nu + 1) + q) * 2; b.pic[m] = lerp(u0, u1, q / nu); b.pic[m + 1] = lerp(v0, v1, j ? e : a); } }
  b.back();
}
// puffs of steam that rise, grow and drift with the wind: one draw call, moved in the shader. list: [x, y, z, size]
function steam(parent, list, n = 9) {
  const P = [], C = [], I = []; for (const [x, y, z, s] of list) for (let i = 0; i < n; i++) { const k = P.length / 3; for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { P.push(x, y, z);
    C.push(a, b, (i + R() * .4) / n, s); } I.push(k, k + 1, k + 2, k, k + 2, k + 3); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('aPuff', new THREE.Float32BufferAttribute(C, 4)); g.setIndex(I);
  g.computeBoundingSphere();
  g.boundingSphere.radius += 2;
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, fog: true, uniforms: envUniforms({ uLamp: U.uLamp }), vertexShader: `
#include <common>
#include <fog_pars_vertex>
attribute vec4 aPuff; varying vec3 vQ; varying float vA;
void main() {
  float k = fract( E_TIME * .11 + aPuff.z ), s = aPuff.w * ( .5 + 1.5 * k ), t = aPuff.z * 6.2831853; vec3 w = ( vec4( E_WINDX, 0., E_WINDZ, 0. ) * modelMatrix ).xyz;
  vec3 p = position + vec3( sin( t * 3. + k * 5. ) * .05, k * aPuff.w * 3.8, cos( t * 5. + k * 4. ) * .05 ) + w * k * k * ( .15 + 1.6 * E_WIND ) * max( 1., aPuff.w * 3.2 );
  vec4 mvPosition = modelViewMatrix * vec4( p, 1. ); float a = t * 7. + k * 1.2, c = cos( a ), q = sin( a ); mvPosition.xy += mat2( c, q, -q, c ) * aPuff.xy * s; gl_Position = projectionMatrix * mvPosition;
  vQ = vec3( aPuff.xy, k ); vA = smoothstep( 0., .18, k ) * ( 1. - k ) * ( 1. - k );
  #include <fog_vertex>
}`, fragmentShader: `
#include <common>
#include <fog_pars_fragment>
uniform vec3 uLamp; varying vec3 vQ; varying float vA;
void main() {
  float d = dot( vQ.xy, vQ.xy ), n = texture2D( uNoise, vQ.xy * .11 + vec2( vQ.z * .3, vA ) ).r, a = vA * smoothstep( 1., .1, d + ( n - .5 ) * 1.1 ) * .55; if ( a < .004 ) discard;
  vec3 c = E_MID * .62 + E_SUNCOL * E_SUNVIS * .3 + uLamp * .22; gl_FragColor = vec4( mix( vec3( dot( c, vec3( .3, .5, .2 ) ) ), c, .45 ) * 1.12, a );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}` });
  const s = new THREE.Mesh(g, m); s.renderOrder = 12; parent.add(s); return s;
}
// clear standing water: mirrors the sky, shows the ground, with a net of light that dances on it. One draw call.
// list: [x, y, z, w, d] rectangles, or { at: [x, y, z], edge: [[x, z] ...], deep } with the deepest place in the middle
function still(parent, list) {
  const P = [], D = [], I = []; for (const w of list) { const k = P.length / 3; if (Array.isArray(w)) { const [x, y, z, a, c] = w;
    for (const [u, v] of [[-.5, -.5], [.5, -.5], [.5, .5], [-.5, .5]]) { P.push(x + u * a, y, z + v * c); D.push(.45); } I.push(k, k + 2, k + 1, k, k + 3, k + 2); }
    else { const n = w.edge.length; P.push(...w.at); D.push(w.deep); for (const q of [.72, 1]) for (const [x, z] of w.edge) { P.push(lerp(w.at[0], x, q), w.at[1], lerp(w.at[2], z, q));
      D.push(q < 1 ? w.deep * .8 : 0);
      } for (let i = 0; i < n; i++) { const j = (i + 1) % n, a = k + 1 + i, c = k + 1 + j; I.push(k, c, a, a, c, c + n, a, c + n, a + n); } } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('aDeep', new THREE.Float32BufferAttribute(D, 1)); g.setIndex(I);
  g.computeBoundingSphere();
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, fog: true, uniforms: envUniforms({}), vertexShader: `
#include <common>
#include <fog_pars_vertex>
attribute float aDeep; varying float vDeep;
void main() { vec4 mvPosition = modelViewMatrix * vec4( position, 1. ); gl_Position = projectionMatrix * mvPosition; vDeep = aDeep;
  #include <fog_vertex>
}`, fragmentShader: `
#include <common>
#include <fog_pars_fragment>
varying float vDeep;
void main() {
  vec3 v = normalize( cameraPosition - vWpos ); vec2 q = vWpos.xz; vec4 n1 = texture2D( uNoise, q * .31 + E_TIME * vec2( .011, .007 ) ), n2 = texture2D( uNoise, q.yx * .37 - E_TIME * vec2( .008, -.012 ) );
  vec2 g = ( vec2( n1.r, n2.r ) - .5 + ( vec2( n2.b, n1.b ) - .5 ) * .2 ) * ( .09 + .3 * E_WIND ); float ring = 0.;
  if ( E_RAIN > .01 ) for ( int i = 0; i < 2; i++ ) {   // rings of the drops
    vec2 p = q * 3.7 + float( i ) * vec2( .37, .71 ), c = floor( p ), f = p - c - .5; float h = fract( sin( dot( mod( c, 57. ), vec2( 12.99, 78.23 ) ) + float( i ) ) * 4375.5 ), k = fract( E_TIME * 1.4 + h ), d = length( f - ( h - .5 ) * .4 ); 
    float w = smoothstep( .09, 0., abs( d - k * .42 ) ) * ( 1. - k ) * step( 1. - E_RAIN * .8, fract( h * 7.7 + floor( mod( E_TIME * 1.4 + h, 64. ) ) * .37 ) ); g += f / max( d, .01 ) * w * .5; ring += w; }
  vec3 n = normalize( vec3( g.x, 1., g.y ) ), r = reflect( -v, n ); r.y = abs( r.y ) + .01; float up = max( v.y, .12 ), fr = .02 + .98 * pow( 1. - clamp( dot( n, v ), 0., 1. ), 5. );
  // where two slow patterns are equal, light gathers in lines; they lie on the ground, so they move against the surface when you walk
  vec2 s = q - v.xz / up * vDeep * .75 + g * .5; float a = texture2D( uNoise, s * .63 + E_TIME * vec2( .019, .013 ) ).r, b = texture2D( uNoise, s.yx * .71 - E_TIME * vec2( .014, -.018 ) ).r, web = smoothstep( 0., 1., 1. - abs( a - b ) * 4. ); web *= .3 + .7 * web * web;
  vec3 sun = E_SUNCOL * E_SUNVIS, sky = envSky( r ); sky += sun * pow( max( dot( r, E_SUNDIR ), 0. ), 260. ) * 3. * envCloud( vWpos );
  // turquoise only while the sun shines into it (dull 0), grey and darker under clouds and in the evening
  float murk = 1. - exp( -vDeep / up * 1.5 ), body = ( 1. - fr ) * murk, light = web * smoothstep( 0., .16, vDeep ) * ( 1. - fr ) * ( .05 + .11 * E_SUNVIS ) * ( 1. - .7 * E_STORM );
  float dull = 1. - E_SUNVIS * smoothstep( .05, .45, E_SUNDIR.y ) * ( 1. - .5 * E_STORM ) * ( 1. - .6 * min( 1., E_MIST * 60. ) ); vec3 sea = ( E_MID * .55 + E_TOP * .25 + sun * .06 ) * mix( vec3( .22, .66, .62 ), vec3( .15, .27, .25 ), dull ); float al = min( 1., fr + body * .62 + light * .5 + ring * .1 );
  gl_FragColor = vec4( ( sky * fr + sea * body * .62 + ( sea * 1.1 + E_MID * .7 + sun * .3 ) * light + sky * ring * .1 ) / max( al, .002 ), al * smoothstep( -.001, .02, vDeep + .01 ) );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}` });
  const s = new THREE.Mesh(g, m); s.renderOrder = 6; s.raycast = () => {}; parent.add(s); return s;
}

/* ================= what things are made of ================= */
const WOOD = { skin: 'plank', tint: '#b79a74', rough: .84, sv: .7, vary: .16 }, GREY = { ...WOOD, tint: '#a99c86' }, DARK = { ...WOOD, tint: '#86674a' },
  BARK = { skin: 'bark', tint: '#a48a6c', rough: .92, su: 1.2, sv: .55, vary: .1 };
const REED = { skin: 'reed', tint: '#d8b574', rough: .8, su: 1, sv: .8, vary: .12 }, STRAW = { skin: 'straw', tint: '#c39c5a', rough: .95, su: 1.1, sv: 1.1, vary: .14 },
  ROPE = { skin: 'rope', tint: '#cbb088', rough: .95, su: 6, sv: 7, vary: .06 }, WICKER = { skin: 'weave', tint: '#b8864e', rough: .8, su: 2.2, sv: 2.2, vary: .1 };
const CLAY = { skin: 'plain', tint: '#b9683e', rough: .78, su: 1.4, sv: 1.4, vary: .1 }, GLAZE = { skin: 'plain', tint: '#e9dfc8', rough: .28, su: 1, sv: 1, vary: .06 },
  TIN = { skin: 'metal', tint: '#a8a69c', rough: .4, metal: .85, su: 1, sv: 1, vary: .06 }, IRON = { skin: 'metal', tint: '#544840', rough: .62, metal: .55, su: 1.5, sv: 1.5, vary: .08 },
  RUST = { ...IRON, tint: '#8a4e2c', rough: .85, metal: .2 };
const CLOTH = { skin: 'cloth', tint: '#e6dcc4', rough: .95, su: 1.2, sv: 1.2, vary: .06 }, LIME = { skin: 'stone', tint: '#cfb68e', rough: .95, su: .7, sv: .7, vary: .16 },
  FLESH = { skin: 'plain', rough: .5, su: 3, sv: 3, vary: .1 }, GLOW = { skin: 'plain', tint: '#ffd08a', rough: .6, glow: 1, vary: 0 };
const PAINT = ['#4aa3a4', '#e9e0cb', '#e0a04a', '#d0674a', '#5e86ab', '#b99a72', '#7fb8a4'];
const pick = a => a[floor(R() * a.length)], jit = s => (R() - .5) * 2 * s;

/* ================= small things that several places use ================= */
// a crooked line between two points
const crook = (a, b, n, s, sag = 0) => Array.from({ length: n + 1 }, (_, i) => { const t = i / n, k = i && i < n ? s : 0;
  return [lerp(a[0], b[0], t) + jit(k), lerp(a[1], b[1], t) + jit(k) - sag * 4 * t * (1 - t), lerp(a[2], b[2], t) + jit(k)]; });
// trunk of an old juniper used as a post, with the stumps of its branches
function trunk(b, x, y0, z, y1, r, o = {}) {
  const n = 7, bx = jit(.07), bz = jit(.07), p = Array.from({ length: n + 1 }, (_, i) => { const t = i / n;
    return [x + bx * sin(t * PI) + jit(.018), lerp(y0, y1, t), z + bz * sin(t * PI * 1.4) + jit(.018)]; });
  b.use(BARK, { tint: o.tint || BARK.tint }).tube(p, t => r * (1.22 - .42 * t + .5 * Math.exp(-t * 14)), { k: 8, knob: .09, cap: o.cap || 0 });
  for (let i = 0; i < (o.stumps ?? 2); i++) { const t = .3 + R() * .5, a = R() * TAU, q = p[floor(t * n)], l = r * 1.6 + R() * .12;
    b.tube([q, [q[0] + cos(a) * l, q[1] + l * .7, q[2] + sin(a) * l]], u => r * (.5 - .18 * u), { k: 5, cap: 1.5 }); }
  if (o.fork) for (const s of [-1, 1]) b.tube([p[n - 1], [x + s * .22, y1 - .2, z], [x + s * .36, y1 + .06, z]], u => r * (.62 - .2 * u), { k: 6 });
}
const rope = (b, pts, r = .014, o = {}) => b.use(ROPE, o.tint ? { tint: o.tint } : {}).tube(pts, r, { k: o.k || 5, wrap: 1 });
// windings of a rope around something upright
function lashing(b, x, y, z, r, turns = 4, t = .014) { const p = []; for (let i = 0; i <= turns * 7; i++) { const a = i / 7 * TAU; p.push([x + cos(a) * r, y + i / 7 * t * 1.7, z + sin(a) * r]);
  } rope(b, p, t, { k: 3 }); }
function coil(b, x, y, z, r, turns = 3, t = .02) { const p = []; for (let i = 0; i <= turns * 12; i++) { const a = i / 12 * TAU, k = 1 - (i / 12 % 1) * .06 - floor(i / 12) * .1;
  p.push([x + cos(a) * r * k, y + t + floor(i / 12) * t * 1.5 + jit(t * .25), z + sin(a) * r * k]); } rope(b, p, t, { k: 5 }); }
// bottle with liquid colour; it stands on y
function bottle(g, x, y, z, h, tint, o = {}) { const r = o.r || h * .15;
  g.at(x, y, z).use({ skin: 'plain', tint, rough: .1, vary: .06, su: .5, sv: .5 }).lathe([[r * .96, 0], [r, h * .56], [r * .8, h * .67], [r * .34, h * .77], [r * .32, h]], o.k || 6).back(); }
const cork = (b, x, y, z, r) => b.at(x, y, z).use({ skin: 'plain', tint: '#b58a5a', rough: .9 }).lathe([[r, 0], [r, r * 1.4], [0, r * 1.45]], 5).back();
function basket(b, x, y, z, r, h, o = {}) { const t = o.tint || pick(['#b8864e', '#c79a5e', '#a5733f']), k = o.k || 9;
  b.at(x, y, z).use(WICKER, { tint: t }).lathe([[r * .72, 0], [r * .9, h * .35], [r, h]], k, { wob: .02 });
  b.lathe([[r * .94, h], [r * .84, h * .4], [0, h * .3]], k, { l: .5 }); b.use(WICKER, { tint: t }).tube(Array.from({ length: k + 1 }, (_, i) => [cos(i / k * TAU) * r, h, sin(i / k * TAU) * r]),
    r * .07, { k: 4 });
  if (o.handle) b.tube(Array.from({ length: 8 }, (_, i) => [cos(i / 7 * PI) * r * .96, h + sin(i / 7 * PI) * r * .9, 0]), r * .055, { k: 4 }); b.back(); }
function bowl(b, x, y, z, r, tint, o = {}) { b.at(x, y, z).use(GLAZE, { tint, ...o.pen }); if (o.under) { b.lathe([[r * .7, r * .2], [r, r * .62]], o.k || 9).back(); return;
  } b.lathe([[r * .45, 0], [r * .5, .015], [r * .86, r * .34], [r, r * .62]], o.k || 9); b.lathe([[r * .93, r * .62], [r * .78, r * .34], [0, r * .14]], o.k || 9, { l: .8 }); b.back(); }
function fruit(b, x, y, z, r, n, kinds) { b.part = FINE; for (let i = 0; i < n; i++) { const a = i * 2.4, d = r * sqrt(i / n), s = r * .3;
  b.use({ skin: 'plain', tint: pick(kinds), rough: .55, vary: .12, su: 2, sv: 2 }).ball(x + cos(a) * d, y + s * .7 + (1 - (d / r) ** 2) * r * .42, z + sin(a) * d, s * (.86 + R() * .24), 8);
  } b.part = CORE; }
function fish(b, x, y, z, ry, L, tint, belly = '#e6dfd0') { b.at(x, y, z, ry);
  b.use({ skin: 'plain', tint, rough: .3, metal: .12, su: 3, sv: 3 }).tube([[-L * .5, 0, 0], [-L * .36, 0, 0], [-L * .1, 0, 0], [L * .2, 0, 0], [L * .4, 0, 0]],
    t => L * [.035, .11, .15, .09, .025][Math.round(t * 4)], { k: 6, flat: .5, side: [0, 1, 0] });
  b.also({ tint: '#7d5a4a' }).sheet(1, 1, (u, v) => [L * (.36 + .16 * u), 0, L * (v - .5) * (.06 + .3 * u)], { back: .004 }); b.also({ tint: belly }).ball(-L * .37, L * .055, L * .035, L * .02, 4);
  b.back(); }
function crate(b, x, y, z, ry, w, h, d, o = {}) { b.at(x, y, z, ry).use(o.pen || GREY); const n = o.rows || 3, bh = h / n - .012; for (let i = 0; i < n; i++) { const Y = (i + .5) * h / n;
  for (const s of [-1, 1]) { b.board([-w / 2, Y, s * d / 2], [w / 2, Y, s * d / 2], .016, bh, { e: .004, j: .004 });
    b.board([s * (w / 2 - .01), Y, -d / 2], [s * (w / 2 - .01), Y, d / 2], .016, bh, { e: .004, j: .004 }); } }
  for (const s of [-1, 1]) for (const q of [-1, 1]) b.board([s * (w / 2 - .03), 0, q * (d / 2 - .025)], [s * (w / 2 - .03), h, q * (d / 2 - .025)], .035, .03, { e: .004 });
  b.board([0, .012, -d / 2], [0, .012, d / 2], w - .02, .016, { many: 4, l: .7 }); b.back(); }
function barrel(b, x, y, z, r, h, o = {}) { footed(b, x, y, z, r * .9); b.at(x, y, z, R() * 6).use(DARK, { tint: o.tint || '#9a7550', su: .55, sv: .9 });
  b.lathe([[r * .84, 0], [r * .96, h * .25], [r, h * .5], [r * .96, h * .75], [r * .84, h], [r * .78, h], [r * .78, h - .04], [0, h - .04, .8]], 12, { wrap: 3 }); b.use(IRON);
  for (const t of [.06, .28, .72, .94]) { const q = r * (1 - .16 * (2 * t - 1) ** 2) + .006; b.lathe([[q, h * t - .022], [q + .004, h * t], [q, h * t + .022]], 12); } b.back(); }
// tin lantern with a warm heart. glass goes into its own batch
function lampion(b, g, x, y, z, s = 1, ring = true) { b.at(x, y, z, 0, 0, 0, s).use(TIN, { tint: '#8d8a80', rough: .5 });
  b.lathe([[.105, 0], [.115, .015], [.1, .04], [.075, .05], [0, .05]], 8); b.lathe([[.088, .25], [.125, .262], [.1, .3], [.052, .345], [.05, .385], [.066, .39], [.02, .41], [0, .41]], 8);
  for (let i = 0; i < 4; i++) { const a = (i + .5) * PI / 2; b.board([cos(a) * .088, .04, sin(a) * .088], [cos(a) * .088, .26, sin(a) * .088], .012, .012, { e: .003, j: 0 }); }
  if (ring) b.tube(Array.from({ length: 9 }, (_, i) => [cos(i / 8 * PI) * .085, .36 + sin(i / 8 * PI) * .13, 0]), .006, { k: 4 });
  b.use({ skin: 'plain', tint: '#efe2c4', rough: .7, glow: .25 }).lathe([[.032, .05], [.032, .12], [0, .122]], 7); b.use(GLOW).ball(0, .155, 0, .026, 6, 1.7);
  if (g) g.at(x, y, z, 0, 0, 0, s).use({ skin: 'plain', tint: '#fff0cc', rough: .06, su: .3, sv: .3 }).lathe([[.074, .05], [.088, .11], [.088, .19], [.07, .25]], 8).back(); b.back(); }
// round leaves or needles on short twigs, for pots and bushes: cards that stand around a centre
function bush(t, x, y, z, r, h, n, o = {}) { for (let i = 0; i < n; i++) { const a = i * 2.4 + jit(.3), e = (i + .5) / n, up = 1 - e * (o.flat ?? .8), out = sqrt(max(0, 1 - up * up)),
    dx = cos(a) * out, dz = sin(a) * out, s = r * (o.size || .8) * (.8 + .4 * R()), L = o.long || 1.2, cx = x + dx * r * .45, cz = z + dz * r * .45, cy = y + up * h * .42, sx = -sin(a), sz = cos(a);
  t.use({ skin: o.skin || 'petal', tint: pick(o.tints), rough: .8, sway: o.sway ?? .12, phase: R(), vary: .16, su: 1, sv: 1 });
  const ux = sx * s, uz = sz * s, vx = dx * s * L * .8, vy = (.25 + up * .75) * s * L, vz = dz * s * L * .8, l = 1 / hypot(dx, up + .35, dz);
  t.card([cx - ux / 2, cy, cz - uz / 2], [ux, jit(.1) * s, uz], [vx, vy, vz], [dx * l, (up + .35) * l, dz * l], { lo: .62, hi: 1.12 }); } }
// one of the four bunches of the skin `posy` on a card. p: its middle, n: where it looks to, s: size; how it is turned is left to chance
const POSY = { round: [.004, .004, .496, .496], leaf: [.504, .004, .996, .496], bract: [.004, .504, .496, .996], ball: [.504, .504, .996, .996] };
function bunch(t, uv, p, n, s, tint, l = 1, sway = .1) {
  const L = hypot(...n) || 1, [x, y, z] = n.map(e => e / L), q = R() * TAU, h = hypot(x, z), ax = h > .05 ? -z / h : 1, az = h > .05 ? x / h : 0, c = cos(q) * s, d = sin(q) * s, bx = y * az, by = z * ax - x * az, bz = -y * ax,
    u = [ax * c + bx * d, by * d, az * c + bz * d], v = [bx * c - ax * d, by * c, bz * c - az * d];
  t.use({ skin: 'posy', tint, rough: .75, sway, phase: R(), vary: .16, su: 1, sv: 1, l }).card(p.map((e, i) => e - (u[i] + v[i]) / 2), u, v, [x, y, z], { uv: POSY[uv] });
}
// The soft dark under pots, jars and barrels where the sun does not reach. They write themselves down in b.feet [x, y, z, radius]; footing makes one mesh of all of them, a disc with a dark middle for each. It takes light away and never adds any
const FOOTING = new THREE.ShaderMaterial({ name: 'foot shade', transparent: true, depthWrite: false, blending: THREE.MultiplyBlending, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
  vertexShader: 'attribute float dark; varying float vK; void main() { vec4 p = modelMatrix * vec4( position, 1. ); vec3 e = cameraPosition - p.xyz; float d = length( e ); vK = dark * ( 1. - smoothstep( 16., 30., d ) ); gl_Position = projectionMatrix * viewMatrix * vec4( p.xyz + e / d * .03, 1. ); }',
  fragmentShader: 'varying float vK; void main() { gl_FragColor = vec4( mix( vec3( 1. ), vec3( .34, .33, .36 ), vK * vK * ( 3. - 2. * vK ) ), 1. ); }' });
const footed = (b, x, y, z, r) => { if (y < .15) (b.feet = b.feet || []).push([x, y, z, r]); };
function footing(b, root) {
  if (!b.feet) return; const P = [], D = [], I = [], N = 14;
  for (const [x, y, z, r] of b.feet) { const o = D.length; P.push(x, y + .012, z); D.push(1); for (const [q, k] of [[.85, .95], [1.25, .5], [1.9, 0]]) for (let i = 0; i < N; i++) { const a = i / N * TAU; P.push(x + cos(a) * r * q, y + .012, z + sin(a) * r * q); D.push(k); }
    for (let i = 0; i < N; i++) { const j = (i + 1) % N; I.push(o, o + 1 + j, o + 1 + i); for (let k = 0; k < 2; k++) { const u = o + 1 + k * N; I.push(u + i, u + j, u + N + i, u + j, u + N + j, u + N + i); } } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('dark', new THREE.Float32BufferAttribute(D, 1)); g.setIndex(I); const m = new THREE.Mesh(g, FOOTING); m.raycast = () => {}; root.add(m); return m;
}
// a clay pot full of earth and what grows in it: a geranium with balls of blossom on long stems (o.bloom), the same without flowers, or lavender (o.spikes)
function plantPot(b, t, x, y, z, r, o = {}) {
  footed(b, x, y, z, r * .66); if (t) { const part = b.part; b.part = SHADE; const w = r * (o.big || 1.7); b.at(x, y, z).use(CLAY).lathe([[r * .6, 0], [r * 1.05, r * 1.7], [0, r * 1.7]], 7); b.use({ skin: 'plain', tint: '#4c6136' }).lathe(o.spikes ? [[r * .7, r * 1.6], [w * .62, r * 1.6 + w * .75], [0, r * 1.6 + w * .85]] : [[r * .7, r * 1.6], [w * .92, r * 1.6 + w * .3], [w * .7, r * 1.6 + w * .85], [0, r * 1.6 + w]], 7).back(); b.part = part; }      // its shadow: the leaves throw none
  b.at(x, y, z, R() * 6).use(CLAY, { tint: o.tint || pick(['#b9683e', '#c27a4c', '#a55a38']) }).lathe([[r * .6, 0], [r * .84, r * 1.0], [r * .93, r * 1.36], [r * 1.09, r * 1.39], [r * 1.12, r * 1.65], [r * 1.05, r * 1.73], [r * .96, r * 1.7], [r * .93, r * 1.45, .5]], 14);
  b.use({ skin: 'stone', tint: '#5a4636', rough: 1 }).lathe([[r * .95, r * 1.53, .7], [0, r * 1.6]], 10).back(); if (!t) return; const W = r * (o.big || 1.7), Y = y + r * 1.62, green = o.leaf || ['#6f8a4c', '#5d7a44', '#82985a'];
  if (o.spikes) { for (let i = 0; i < 46; i++) { const e = sqrt((i + .5) / 46), a = i * 2.4 + jit(.4), c = cos(a), d = sin(a), l = W * (1.5 - .45 * e) * (.8 + .3 * R()), k = .2 + .75 * e, g = 1 / hypot(1, k), p = [x + c * e * r * .8, Y - .02, z + d * e * r * .8], q = [p[0] + c * k * g * l, Y + g * l, p[2] + d * k * g * l], w = i % 2 ? .1 : .13, f = [-d * w, 0, c * w];
      if (i % 2) { b.use({ skin: 'plain', tint: '#93a078', rough: .8 }).stick(p, q, .003, 3); for (const s of [1, 0]) { const m = s ? [-d * .035, 0, c * .035] : [c * .035, 0, d * .035]; t.use({ skin: 'twig', tint: pick(o.spikes), rough: .8, sway: .2, phase: a, vary: .2, su: 1, sv: 1 }).card(q.map((v, j) => v - m[j] / 2), m, [c * k * .1, .13, d * k * .1], [c * .5, .8, d * .5], { uv: [.3, .3, .72, .98], lo: .8, hi: 1.15 }); } }
      else t.use({ skin: 'twig', tint: pick(green), rough: .8, sway: .14, phase: a, vary: .2, su: 1, sv: 1 }).card(p.map((v, j) => v - f[j] / 2), f, [c * k * g * l * .8, g * l * .8, d * k * g * l * .8], [c * .7, .7, d * .7], { lo: .5, hi: 1.12 }); } return; }
  for (let i = 0, n = round((o.n || 16) * 1.6); i < n; i++) { const up = 1 - (i + .5) / n * 1.2, q = sqrt(max(0, 1 - up * up)), a = i * 2.4 + jit(.4), c = cos(a) * q, d = sin(a) * q; bunch(t, o.kind || 'round', [x + c * W * .62, Y + W * (.12 + .62 * up), z + d * W * .62], [c, .4 + up * .7, d], W * (.72 + .3 * R()), pick(green), .66 + .42 * (up * .5 + .5)); }
  if (o.bloom) for (let i = 0, n = o.blooms || 8; i < n; i++) { const e = sqrt((i + .4) / n), a = i * 2.4 + 1 + jit(.4), c = cos(a), d = sin(a), q = [x + c * W * .86 * e, Y + W * (1.12 - .5 * e * e) + jit(.02), z + d * W * .86 * e], s = max(.085, W * (.3 + .1 * R())), m = pick(o.bloom);
      b.use({ skin: 'plain', tint: '#8fa35c', rough: .7 }).stick([x + c * W * .3 * e, Y, z + d * W * .3 * e], q, .0035, 3); for (const f of [[c, .5, d], [-d, .4, c], [.2 * c, 1, .2 * d]]) bunch(t, 'ball', q, f, s, m, 1.02, .16); }
}
// a wall of single stones in rows, from x0 to x1 and y0 to y1. o: hh, ww smallest and largest size, d how far they stand out, tints (or a function of the height), gap joint, holes(y0, y1) -> list of [from, to] that stay free, stain(x, y) -> lightness
function masonry(b, put, x0, x1, y0, y1, o) {
  const { hh = [.3, .44], ww = [.45, .95], d = .05, gap = .012, j = .02, tints, holes, stain } = o; const r = a => a[0] + (a[1] - a[0]) * R();
  for (let y = y0; y < y1 - .04;) { let h = r(hh); if (y1 - y - h < hh[0] * .7) h = y1 - y; const free = holes ? holes(y, y + h) : []; let x = x0;
    while (x < x1 - .05) { let w = r(ww) * (h > (hh[0] + hh[1]) / 2 ? 1.12 : .9), e = x1 - x - w < ww[0] * .5 ? x1 : x + w, skip = false;
      for (const [p, q] of free) { if (x >= p - .06 && x < q) { x = q; skip = true;
        } else if (x < p && e > p - .16) e = p; } if (skip) continue; if (e - x > .1) { const l = stain ? stain((x + e) / 2, y + h / 2) : 1, J = () => jit(j);
        b.use(o.pen || LIME, { tint: typeof tints === 'function' ? tints(y) : pick(tints) }).face(put,
          [[x + gap + J(), y + gap + J()], [e - gap + J(), y + gap + J()], [e - gap + J(), y + h - gap + J()], [x + gap + J(), y + h - gap + J()]], d * (.6 + .9 * R()), { l, edge: o.edge, soft: o.soft });
      } x = e; } y += h; }
}

/* ================= furniture ================= */
function table(b, x, z, r, h, y = 0) { b.at(x, y, z, R()).use(WOOD, { tint: '#a9855c' }); const n = 5;
  for (let i = 0; i < n; i++) { const c = ((i + .5) / n * 2 - 1) * r, l = sqrt(max(.02, r * r - (abs(c) - r / n * .4) ** 2));
    b.board([-l, h - .025, c], [l, h - .025, c], r * 2 / n - .008, .045, { up: [0, 1, 0], n: 2, j: .005 }); }
  b.use(DARK); for (const s of [-1, 1]) b.board([s * r * .45, h - .07, -r * .8], [s * r * .45, h - .07, r * .8], .06, .04); trunk(b, 0, 0, 0, h - .06, .075, { stumps: 1 });
  b.use(DARK).board([-r * .62, .04, 0], [r * .62, .04, 0], .09, .07).board([0, .045, -r * .62], [0, .045, r * .62], .09, .07); b.back(); }
// the simple chair of every bar on the island: painted wood, seat of rushes
function chair(b, x, z, ry, tint, y = 0) { b.at(x, y, z, ry); const P = { ...WOOD, tint, wear: .34, rough: .7, vary: .08 }; b.use(P);
  for (const s of [-1, 1]) { b.stick([s * .19, 0, .18], [s * .18, .45, .17], .021);
    b.tube([[s * .19, 0, -.19], [s * .187, .46, -.2], [s * .185, .94, -.25]], .021, { k: 5, cap: .9 }); b.stick([s * .185, .2, -.19], [s * .185, .2, .18], .013, 4); }
  for (const h of [.14, .27]) b.stick([-.18, h, .18], [.18, h, .18], .013, 4); for (const h of [.6, .73, .86]) b.board([-.17, h, -.213 - (h - .6) * .08], [.17, h, -.213 - (h - .6) * .08], .02, .07,
    { bow: -.012 });
  b.use(STRAW, { tint: '#cfa662', su: 3, sv: 3 });
  b.sheet(3, 3, (u, v) => [(u - .5) * .4, .455 + .012 * cos((u - .5) * 3) * cos((v - .5) * 3) - (abs(u - .5) > .4 || abs(v - .5) > .4 ? .012 : 0), .2 - v * .4], { tu: 1.2, tv: 1.2 });
  b.use(STRAW, { tint: '#b98f50', l: .7 }).box(0, .405, 0, .39, .045, .38, { e: .014 }); b.back(); }
function stool(b, x, z, h, y = 0) { b.at(x, y, z, R() * 3).use(WOOD, { tint: '#a27c54' }); for (let i = 0; i < 4; i++) { const a = i * PI / 2 + .78;
  b.stick([cos(a) * .2, 0, sin(a) * .2], [cos(a) * .12, h - .03, sin(a) * .12], .024); const c = a + PI / 2;
  for (const q of [.28, .56]) b.stick([cos(a) * (.2 - .08 * q), h * q, sin(a) * (.2 - .08 * q)], [cos(c) * (.2 - .08 * q), h * q, sin(c) * (.2 - .08 * q)], .014, 4); }
  b.use(STRAW, { tint: '#c79d5c', su: 3, sv: 3 }).lathe([[.165, h - .055], [.186, h - .044], [.195, h - .024], [.186, h - .004], [.15, h + .007], [0, h + .014]], 20, { wrap: 4, round: true }); b.back(); }

/* ================= the beach bar ================= */
// Space of the bar: z runs away from the beach, the counter stands at z 1.2 and is 1.2 high; jar and pot stand on boxes, so that their place is y 1.5. Guests stay on boards that lie in the sand, behind the counter the floor is a step higher.
// The corridor from the beach to the counter (x -2.5 .. 5) stays free.
function makeBar(M) {
  R = seeded(97); const root = new THREE.Group(), b = new Batch(30000), t = new Batch(4000), g = new Batch(1600), pic = new Batch(200), HX = 7.6, HZ = 5.6, RX = 3.3, EAVE = 3.4, TOP = 5.5,
    drop = TOP - EAVE;
  const lamps = [[-1.5, 2.72, .75, .9], [1.25, 2.86, .7, .9], [3.75, 2.76, .8, .9], [-4.2, 1.1, 2.6, .5], [-1.5, 1.1, -2.8, .5], [-1.6, 2.5, 2.9, .45], [3.3, 2.5, 2.9, .45], [-4.5, 3, -2, .35],
    [1.2, 2.9, 2.8, .4], [5.7, 1.2, -3.4, .4], [-6.3, 3, -6.15, .22], [-3.7, 3, -6.15, .22], [-1.1, 3, -6.15, .22], [1.5, 3, -6.15, .22], [4, 3, -6.15, .22], [6.5, 3, -6.15, .22],
    [-1.1, 5.42, -5.62, .5], [0, 5.42, -5.62, .5], [1.1, 5.42, -5.62, .5]];

  /* ground: boards in the sand, a step up behind the counter */
  b.use(GREY, { tint: '#b7a58a', vary: .2, rough: .93 }); for (let i = 0, x = -6.85; x < 6.8; i++) { const w = .2 + R() * .07; let z = -4.95 - R() * .22; const cut = -2.6 + R() * 2.2;
    for (const e of [cut, .62]) { const y = .012 + R() * .016; if (R() > .035) b.board([x + w / 2, y, z], [x + w / 2 + jit(.006), y + jit(.006), e - .008], w + .006, .045,
      { lean: true, n: 2, j: .003, e: .007, up: [0, 1, 0] });
      z = e; } x += w; }
  b.use(GREY, { tint: '#a08a6c', vary: .16 }); for (let z = 2; z < 4.75; z += .4) { let x = -6.8; while (x < 6.7) { const e = min(6.8, x + 2.4 + R() * 2.4);
    b.board([x, .28, z], [e - .01, .28, z], .39, .05, { lean: true, n: 2, j: .004, up: [0, 1, 0] }); x = e; } }
  b.use(DARK); for (const [x0, x1] of [[-6.8, -2.7], [4.7, 6.8]]) b.board([x0, .13, 1.8], [x1, .13, 1.8], .05, .25, { n: 3 }); b.box(-3.6, 0, 1.55, 1.5, .15, .34, { e: .02 });
  b.use(WICKER, { tint: '#b89058', su: 1.6, sv: 1.6 }).sheet(5, 3, (u, v) => [lerp(2.35, -.25, u) + jit(.015), .052 + .006 * R(), lerp(-1.25, .05, v) + jit(.015)], { tu: 5, tv: 2.6, flip: false });

  /* posts and beams of old juniper */
  const POSTS = [[-6.7, -4.6, .16], [-2.5, -4.6, .15], [6.7, -4.6, .16], [-6.7, .1, .13], [6.7, .1, .13], [-6.7, 4.6, .14], [-2.5, 4.6, .13], [2.1, 4.6, .13], [6.7, 4.6, .14]];
  for (const [x, z, r] of POSTS) trunk(b, x, -.25, z, roof(x, z) - .16, r, { stumps: 3, fork: z < 0 });
  for (const x of [-2.5, 4.62]) trunk(b, x, .1, 2.98, roof(x, 2.98) - .1, .1, { stumps: 1 });
  function roof(x, z) { return TOP - drop * max(abs(z) / HZ, (abs(x) - RX) / (HX - RX)); }
  const beam = (a, c, r) => b.use(BARK, { tint: '#9a7f60' }).tube(crook(a, c, 5, .035), q => r * (1.1 - .25 * q), { k: 6, knob: .06, cap: 1.6 });
  for (const z of [-4.6, 4.6]) { const y = EAVE + drop * (1 - 4.6 / HZ) - .2; beam([-7.5, y, z], [.6, y + .02, z], .12); beam([7.5, y, z + .02], [-.4, y - .02, z - .05], .115); }
  beam([-7, roof(-6.7, 0) - .12, -4.7], [-7, roof(-6.7, 0) - .1, 4.7], .1); beam([7, roof(6.7, 0) - .12, 4.7], [7, roof(6.7, 0) - .1, -4.7], .1); beam([-4, TOP - .2, 0], [4, TOP - .2, .04], .12);
  for (const z of [-2.4, 2.4]) beam([-5.7, roof(0, z) - .19, z], [5.7, roof(0, z) - .19, z], .09);
  for (const x of [-4.5, -2.5, 1.9, 4.62]) beam([x, 3.42, -4.75], [x + .05, 3.42, 4.75], .095);                  // tie beams; the lantern hangs from the first
  for (let i = 0; i <= 17; i++) for (const s of [-1, 1]) { const x = -6.6 + i * 13.2 / 17 + jit(.1), x0 = clamp(x, -RX, RX), k = max(0, abs(x) - RX) / (HX - RX), z0 = HZ * k;
    b.use(BARK, { tint: pick(['#a78c6c', '#93785a', '#b39a78']) }).tube(crook([x0 + (x - x0) * .98, TOP - drop * k - .14, s * (z0 + .02)],
      [x + jit(.12), EAVE - .13 - R() * .04, s * (HZ - .06 + jit(.05))], 2, .025), q => .052 - .014 * q, { k: 4, knob: .08 });
  }
  for (let i = 0; i < 7; i++) for (const s of [-1, 1]) { const z = -3.9 + i * 1.3 + jit(.08), k = abs(z) / HZ;
    b.use(BARK).tube(crook([s * (RX + (HX - RX) * k), TOP - drop * k - .13, z], [s * (HX - .06 + jit(.05)), EAVE - .13, z + jit(.1)], 2, .02), q => .05 - .012 * q, { k: 4 }); }

  /* roof: reed mats below, five courses of bundles above, ragged ends everywhere */
  const SIDES = [(u, v) => [lerp(-1, 1, u) * (RX + (HX - RX) * v), -HZ * v], (u, v) => [lerp(1, -1, u) * (RX + (HX - RX) * v), HZ * v], (u, v) => [-RX - (HX - RX) * v, lerp(1, -1, u) * HZ * v],
    (u, v) => [RX + (HX - RX) * v, lerp(-1, 1, u) * HZ * v]], NZ = [[0, -1], [0, 1], [-1, 0], [1, 0]];
  SIDES.forEach((f, s) => {
    const wide = s < 2, len = v => wide ? 2 * (RX + (HX - RX) * v) : 2 * HZ * v, run = wide ? HZ : HX - RX, dn = hypot(run, drop), ny = run / dn, no = drop / dn, [ax, az] = NZ[s],
      lift = (p, v, d) => [p[0] + ax * no * d, TOP - drop * v + ny * d, p[1] + az * no * d];
    b.use(REED, { tint: '#c9a05e' }); b.sheet(wide ? 10 : 6, 3, (u, v) => { const p = f(u, max(.001, v)); return [p[0], TOP - drop * v - .06 + jit(.012), p[1]]; },
      { flip: true, turn: true, tu: dn / 1.1, tv: 9 });
    const K = 5;
    for (let c = 0; c < K; c++) { const v0 = max(0, c / K - .05), v1 = (c + 1) / K + (c === K - 1 ? .012 : .03), n = max(4, Math.round(len(v1) / .54)),
        up = Array.from({ length: n + 1 }, () => [jit(.026), jit(.022)]), T = [[0, .015, .7], [.45, .05, 1], [.92, .085, 1.08], [1, .065, 1], [1, -.03, .7]];
      b.use(STRAW, { tint: pick(['#e0ba74', '#d6ac64', '#e6c484']) }); let row = 0;
      b.sheet(n, 4, (u, w) => { const i = Math.round(u * n), [k, d, l] = T[Math.round(w * 4)], v = lerp(v0, v1, k) + (k === 1 ? up[i][1] : 0), p = lift(f(u, v), v, d + up[i][0] * k);
        return [...p, l * (1 + up[i][0] * 5)]; }, { tu: len(v1) * .95, tv: 1.3 });
      const L = len(v1), m = Math.round(L / (c === K - 1 ? .62 : .8));
      for (let q = 0; q < (c === K - 1 ? 3 : 1); q++) for (let i = 0; i < m; i++) { const w = (c === K - 1 ? .95 : 1.05) * (.85 + .3 * R()), u = (i + .5) / m + jit(.3 / m),
          h = c === K - 1 ? .62 - q * .13 + jit(.08) : .46 + jit(.08), P = f(u, v1), p = lift(P, v1, c === K - 1 ? .1 - q * .05 : .075), hang = c === K - 1 ? .75 + .2 * q : .04, X = az * w, Zz = -ax * w;
        const dx = -ax * ny * (1 - hang), dy = no * (1 - hang) + hang, dz = -az * ny * (1 - hang), dl = h / hypot(dx, dy, dz), ti = jit(.09), ft = R();
        t.use({ skin: 'fringe', tint: pick(['#e2bb72', '#d3a75e', '#c79c60', '#ecca86', '#b89a6a']), rough: .95, sway: c === K - 1 ? .16 : .04, phase: R(), vary: .1 });
        if (c < K - 1 && i % 2) t.part = FINE;
        t.card([p[0] - X / 2 - dx * dl, p[1] - dy * dl - ti, p[2] - Zz / 2 - dz * dl], [X, ti * 2, Zz], [dx * dl, dy * dl, dz * dl],
          [ax * (no + hang * .5), ny * (1 - hang * .5), az * (no + hang * .5)], { hang: true, lo: c === K - 1 ? .95 : 1.02, hi: c === K - 1 ? .7 : 1.1, uv: [ft, 0, ft + w * .85, 1] });
        t.part = CORE; } } });
  b.use(STRAW, { tint: '#d3a964' }).tube(crook([-RX - .1, TOP + .06, 0], [RX + .1, TOP + .06, 0], 9, .02), .15, { k: 7, cap: .9 });
  for (const x of [-1, 1]) for (const z of [-1, 1]) b.use(STRAW, { tint: '#d3a964' }).tube(crook([x * RX, TOP + .05, 0], [x * (HX + .06), EAVE + .1, z * (HZ + .06)], 7, .02), .11,
    { k: 6, cap: .9 });
  b.part = FINE; for (let x = -3; x <= 3; x += .75) rope(b, Array.from({ length: 7 }, (_, i) => [x + jit(.01), TOP + .06 + sin(i / 6 * PI * 1.3 - .47) * .165, cos(i / 6 * PI * 1.3 - .47) * .165]),
    .014, { k: 3 }); b.part = CORE;
  for (let i = 0; i < 90; i++) { const u = R(), s = R() < .62 ? 0 : floor(R() * 4), p = SIDES[s](u, 1.012), a = NZ[s];
    b.use(REED, { tint: pick(['#d9b26a', '#caa05a', '#b48c50']), su: .5 }).tube([[p[0] - a[0] * .2, EAVE + .1 + jit(.04), p[1] - a[1] * .2],
      [p[0] + a[0] * (.1 + R() * .14) + jit(.05), EAVE - .04 - R() * .1, p[1] + a[1] * (.1 + R() * .14)]], q => .013 - .005 * q, { k: 3 });
  }

  /* counter: the planks of an old boat, on top one thick slab. It is 1.2 high, so that the cook can be seen down to her apron */
  { const x0 = -2.68, x1 = 4.68, zf = .72, up = [0, 0, -1]; for (let r = 0, y = .09; r < 6; r++) { let x = x0; const h = .168;
    while (x < x1 - .05) { let e = x + 1 + R() * 1.7; if (x1 - e < .7) e = x1;
      b.use(WOOD, { tint: pick(r % 3 === 1 ? [PAINT[1], PAINT[1], PAINT[5]] : PAINT), wear: .3 + R() * .22, rough: .62, vary: .07 }).board([x + .004, y + h / 2, zf + jit(.006)],
        [e - .004, y + h / 2, zf + jit(.006)], h - .006, .035, { lean: true, up, n: 2, j: .004, e: .009 });
      x = e; } y += h; }
    for (const x of [x0, x1]) { b.use(DARK); for (let r = 0, y = .09; r < 6; r++, y += .168) b.board([x, y + .084, zf], [x, y + .084, 1.72], .162, .035, { lean: true, up: [sign(x), 0, 0], j: .004 });
      b.board([x + (x < 0 ? .03 : -.03), 0, zf - .035], [x + (x < 0 ? .03 : -.03), 1.12, zf - .035], .09, .05); }
    b.use({ skin: 'plain', tint: '#20150e', rough: .95, vary: 0 }).box(1, .09, zf + .028, 7.32, 1, .008, { e: 0, n: 1 });   // darkness behind the gaps between the planks
    b.use(DARK); for (const x of [-.85, .98, 2.85]) b.board([x, 0, zf - .03], [x, 1.12, zf - .03], .08, .035); b.box(1, .02, zf - .05, 7.4, .1, .06);
    b.use(WOOD, { tint: '#c99f6a', rough: .5, sv: .5, vary: .06 }).sheet(22, 5, (u, v) => { const x = lerp(-2.86, 4.86, u), e = .04 * sin(u * 23) + .03 * sin(u * 57 + 1),
        T = [[.52, 1.085], [.5, 1.14], [.535, 1.197], [.6, 1.2], [1.86, 1.2], [1.88, 1.1]][Math.round(v * 5)];
      return [x, T[1] + (v > .3 && v < .9 ? jit(.0015) : 0), T[0] + (v < .7 ? e : 0), [.6, .9, 1.12, 1, 1, .7][Math.round(v * 5)]]; }, { turn: true, tu: 1.4, tv: 5.2, flip: true });
    b.use(WOOD, { tint: '#a37b4c', l: .6 }).box(1, 1.06, 1.2, 7.68, .06, 1.24, { e: .02 }); b.use(WOOD, { tint: '#d2aa72', rough: .6 });
    for (const x of [-2.87, 4.87]) b.box(x, 1.09, 1.2, .03, .105, 1.28, { e: .012 });
    b.use(IRON).tube([[-2.5, .2, .5], [1, .2, .5], [4.5, .2, .5]], .02, { k: 5 }); for (const x of [-2.1, .1, 2.1, 4.1]) b.stick([x, .2, .5], [x, .2, .72], .014, 4);
    const sw = []; for (let i = 0; i <= 35; i++) { const u = i / 35, k = (u * 5) % 1; sw.push([lerp(-2.7, 4.7, u), 1.06 - .14 * 4 * k * (1 - k), .56]); } rope(b, sw, .017, { k: 4 });
    for (let i = 0; i < 5; i++) for (const k of [.36, .5, .64]) { const u = (i + k) / 5;
      b.use({ skin: 'plain', tint: pick(['#c98d55', '#e8dfca', '#d0674a']), rough: .8 }).ball(lerp(-2.7, 4.7, u), 1.06 - .14 * 4 * k * (1 - k) - .02, .56, .052, 6, .72); } }

  /* on the counter. In front of the cook (x 1.2) nothing stands in the way */
  const Y = 1.2; crate(b, -.6, Y, 1.2, 0, .4, .3, .36, { rows: 2, pen: { ...WOOD, tint: '#c59a5e' } }); b.use(WOOD, { tint: '#c59a5e' }).box(-.6, 1.47, 1.2, .42, .03, .38, { e: .006 });
  b.at(-.6, 1.5, 1.2); g.at(-.6, 1.5, 1.2);
  g.use({ skin: 'plain', tint: '#cfe4d8', rough: .06, su: .4, sv: .4 }).lathe([[.125, 0], [.152, .012], [.16, .04], [.16, .235], [.148, .275], [.119, .298], [.117, .318], [.127, .324]], 20);
  // round biscuits with raisins, piled up in threes, the last one leans against the glass
  for (let i = 0; i < 17; i++) { const n = i / 3 | 0, up = i > 15, a = i * 2.094 + n * .55 + jit(.15), d = up ? .078 : .066; b.at(cos(a) * d, up ? .224 : .02 + n * .036 + jit(.004), sin(a) * d, -a, 0, up ? 1.0 : jit(.16)).use({ skin: 'plain', tint: pick(['#d9974a', '#cb863c', '#e0a75c']), rough: .85, su: 5, sv: 5, vary: .1 })
      .lathe([[0, -.011, .7], [.044, -.011, .7], [.056, -.003, .66], [.057, .003, .78], [.047, .010, 1], [0, .012, 1.06]], 14, { round: true }); b.use({ skin: 'plain', tint: '#5a3423', rough: .6, vary: .2 }); for (let k = 0; k < 6; k++) { const e = k * 2.4 + i, r = .012 + .029 * sqrt(k / 6); for (const m of [1, -1]) b.also({}).at(cos(e) * r, m * .0095, sin(e) * r, e, m > 0 ? 0 : PI).lathe([[.0065, 0], [0, .0045]], 4).back(); } b.back(); }
  b.use({ skin: 'plain', tint: '#c08f58', rough: .95, su: 3, sv: 3 }).lathe([[.108, .30, .7], [.119, .322, .8], [.129, .328], [.131, .356], [.122, .369], [0, .374]], 20, { round: true }); rope(b, Array.from({ length: 17 }, (_, i) => [cos(i / 8 * PI) * .124, .309 + .003 * sin(i * 2), sin(i / 8 * PI) * .124]), .0065, { k: 4 }); b.back(); g.back();
  b.at(3.4, Y, 1.2).use(CLAY, { tint: '#b0683f' }).lathe([[.245, 0, .8], [.255, .012], [.235, .045], [.232, .08], [.262, .17], [.30, .225], [.312, .245], [.312, .268], [.302, .278], [.27, .274], [.2, .2, .3], [0, .19, .16]], 26, { round: true });
  // its mouth, with embers in it
  { const mouth = (h0, h1, w, d, pen) => b.use(pen).sheet(8, 2, (u, v) => { const y = lerp(h0, h1, v), a = (u - .5) * w * sqrt(max(.02, 1 - max(0, v - .5) ** 2 * 3.6)), r = .232 + max(0, y - .08) * .34 + d; return [sin(a) * r, y, -cos(a) * r]; }, { flip: true }); mouth(.05, .165, 1.05, .010, { skin: 'plain', tint: '#1b100a', rough: 1, vary: 0 }); mouth(.056, .092, .80, .014, { ...GLOW, tint: '#ff7a30', glow: .75 }); }
  b.back(); b.at(3.4, 1.44, 1.2);
  b.use({ skin: 'metal', tint: '#3f7fa6', rough: .22, metal: .05, vary: 0, su: 1, sv: 1 }).lathe([[.22, .045], [.27, .06], [.3, .1], [.31, .34]], 30);
  b.also({ tint: '#f0ead8' }).lathe([[.31, .335], [.332, .35], [.337, .366], [.326, .377], [.31, .374], [.302, .35]], 30, { round: true });
  b.also({ tint: '#3f7fa6' }).lathe([[.302, .35], [.285, .3], [0, .3]], 24, { l: .5 }); b.use({ skin: 'plain', tint: '#d9762c', rough: .22, su: 3, sv: 3 }).lathe([[.294, .325], [0, .33]], 24);
  for (const s of [-1, 1]) b.use(IRON).tube([[s * .3, .27, -.07], [s * .39, .3, -.04], [s * .39, .3, .04], [s * .3, .27, .07]], .016, { k: 5 });
  b.part = FINE; for (let i = 0; i < 11; i++) { const a = i * 2.4, d = .06 + .19 * sqrt(i / 11);
    b.use({ skin: 'plain', tint: pick(['#e8b04a', '#f0d9b0', '#c9482c', '#e9a07a', '#5f7d3a']), rough: .4 }).ball(cos(a) * d, .335, sin(a) * d, .035 + R() * .02, 6, .7); } b.part = CORE;
  fish(b, .06, .36, .04, 1, .34, '#c96a4e');
  b.use(TIN).tube([[-.12, .33, .08], [-.2, .5, .14], [-.3, .66, .2]], .011, { k: 5 }); b.back();
  bowl(b, -1.55, Y, 1.02, .24, '#4a88a8'); fruit(b, -1.55, Y + .1, 1.02, .21, 11, ['#ee9a2e', '#f0c23c', '#f0c23c', '#c8452c', '#8aa03c']);
  for (const [x, z, a] of [[-1.98, .98, .3], [-1.86, 1.14, 1.4]]) { b.at(x, Y, z, a).use({ skin: 'plain', tint: '#d9432e', rough: .5, vary: .05 }).sheet(6, 1,
    (u, v) => [cos(u * PI) * .13 * v, sin(u * PI) * .13 * v + .004, 0], { back: .035 });
    b.use({ skin: 'plain', tint: '#4b7a3c', rough: .5 }).tube(Array.from({ length: 7 }, (_, i) => [cos(i / 6 * PI) * .138, sin(i / 6 * PI) * .138 + .004, -.017]), .02, { k: 4 }); b.back(); }
  [['#7a9a3a', .34], ['#c7a83a', .38], ['#7a2430', .33], ['#d8c98a', .36], ['#4d6f4a', .3]].forEach(([c, h], i) => { const x = -2.52 + (i % 3) * .15 + (i > 2 ? .07 : 0), z = 1.28 + (i > 2 ? .17 : 0);
    bottle(g, x, Y, z, h, c); cork(b, x, Y + h - .012, z, .016); b.use({ skin: 'plain', tint: pick(['#efe3c8', '#e6c98a']), rough: .9 }).at(x, Y, z).lathe([[h * .153, h * .16], [h * .153, h * .42]],
      7).back(); });
  b.at(2.36, Y, .98, .12); crate(b, 0, 0, 0, 0, .78, .13, .46, { rows: 1, pen: { ...WOOD, tint: '#7fb0b4', wear: .4 } });
  b.use({ skin: 'plain', tint: '#e8f2f6', rough: .15, su: 4, sv: 4 }).sheet(7, 4, (u, v) => [lerp(-.37, .37, u), .09 + jit(.014), lerp(.21, -.21, v)]);
  for (let i = 0; i < 6; i++) fish(b, -.28 + i * .11, .135 + jit(.01), jit(.03), 1.45 + jit(.2), .36, pick(['#d2604a', '#8fa3b0', '#a8b4b8', '#d98a62']));
  b.use({ skin: 'plain', tint: '#f2cf3a', rough: .5 });
  for (const x of [-.33, .34]) b.ball(x, .13, -.15, .034, 6, .8); b.back();
  b.at(.22, Y, 1.42, .3).use(WOOD, { tint: '#b98a58' }).box(0, 0, 0, .46, .025, .27); b.use({ skin: 'plain', tint: '#c98a48', rough: .8, su: 4, sv: 4 }).ball(-.09, .085, 0, .115, 9, .62);
  b.use({ skin: 'plain', tint: '#efcf74', rough: .5 }).lathe([[.07, .026], [.072, .08], [0, .082]], 9); b.back(); b.at(2.98, Y, 1.55);
  for (let i = 0; i < 5; i++) b.use(GLAZE, { tint: ['#e9dfc8', '#7fb0b4', '#e9dfc8', '#d9a04a', '#e9dfc8'][i] }).at(0, i * .018, 0).lathe([[.07, 0], [.13, .016], [.128, .021], [0, .01, .8]],
    18).back(); b.back();
  for (let i = 0; i < 5; i++) g.use({ skin: 'plain', tint: '#dfeee6', rough: .05, su: .3, sv: .3 }).at(1.95 + (i % 3) * .1, Y, 1.5 + (i > 2 ? .1 : 0)).lathe([[.028, 0], [.036, .11]], 7).back();
  lampion(b, g, 4.42, Y, 1.05, 1.05);
  b.use(GLAZE, { tint: '#d8c8a8' }); b.at(-2.6, Y, .95).lathe([[.05, 0], [.075, .06], [.05, .13], [.06, .16]], 8).back();
  for (let i = 0; i < 16; i++) { const e = sqrt((i % 9 + .5) / 9), k = i * 2.4 + 1, c = cos(k), d = sin(k), low = i > 8, q = [-2.6 + c * .12 * e, Y + (low ? .20 : .37 - .10 * e), .95 + d * .12 * e]; if (low) { bunch(t, 'leaf', q, [c, .7, d], .17, pick(['#7f9a5a', '#6d8a4c']), .8); continue; }
    b.use({ skin: 'plain', tint: '#8fa35c', rough: .7 }).stick([-2.6, Y + .12, .95], q, .0025, 3); const m = pick(['#e8c94a', '#f0e6d2', '#e8c94a', '#c77fb5']); for (const f of [[c, .4, d], [.2 * c, 1, .2 * d]]) bunch(t, 'ball', q, f, .085, m, 1.05); }

  /* behind the counter: a wall of reed with shelves, a free place behind the head of the cook */
  b.use(REED, { tint: '#c99f60', su: 1 }).sheet(14, 6, (u, v) => [lerp(-2.45, 4.55, u), lerp(.3, 3.32, v), 3.3 + jit(.012)], { back: .03, flip: true, tu: 7.2, tv: 2.2 });
  for (const y of [.5, 1.7, 3.05]) b.use(REED, { tint: '#8f6f45' }).tube(crook([-2.5, y, 3.26], [4.6, y, 3.26], 6, .01), .024, { k: 5 });
  const shelf = (x0, x1, y) => { b.use(WOOD, { tint: '#a9825a' }).board([x0, y, 3.1], [x1, y, 3.1], .3, .035, { n: 3, up: [0, 1, 0], many: 2 });
    for (const x of [x0 + .15, x1 - .15]) b.use(DARK).board([x, y - .2, 3.26], [x, y - .02, 3.0], .035, .03); };
  for (const y of [1.36, 1.86, 2.36]) { shelf(-2.4, .5, y); shelf(1.95, 4.5, y); }
  b.part = FINE; g.part = CORE;
  for (const [x0, x1] of [[-2.3, .42], [2.02, 4.35]]) [1.38, 1.88, 2.38].forEach((y, r) => { for (let x = x0 + .06; x < x1;) { const k = R(), z = 3.08 + jit(.03);
    if (r === 1 || k < .34) { const h = .27 + R() * .1; bottle(g, x, y, z, h, pick(['#7a9a3a', '#c7a83a', '#7a2430', '#d8c98a', '#4d6f4a', '#a85a2a', '#dfe8dc', '#2f7f9a']));
      cork(b, x, y + h - .01, z, .014); x += .13 + R() * .04; } else if (k < .55) { b.use(CLAY, { tint: pick(['#b9683e', '#c98a52', '#8f5236', '#e2d6bc']) }).at(x + .06, y,
      z).lathe([[.05, 0], [.1, .08], [.095, .15], [.05, .2], [.065, .24]], 8).back(); x += .25; } else if (k < .78) { for (let i = 0; i < 4; i++) bowl(b, x + .08, y + i * .035, z, .11,
      pick(['#e9dfc8', '#7fb0b4', '#4a88a8', '#d9a04a']), { k: 8, under: i < 3 }); x += .28; } else { basket(b, x + .1, y, z, .12, .15, { k: 8 });
      fruit(b, x + .1, y + .08, z, .1, 5, ['#ee9a2e', '#f0c23c', '#c8452c']); x += .3; } } });
  b.part = CORE;
  b.use(IRON).tube([[4.6, 1.93, 2.87], [4.6, 1.94, 2.78]], .008, { k: 4 });
  // plates and herbs around the free place
  for (const [x, y, r, c] of [[.86, 2.75, .13, '#7fb0b4'], [1.62, 2.78, .15, '#e2b45a'], [1.24, 2.98, .16, '#e9dfc8']]) b.at(x, y, 3.27, 0, -PI / 2).use(GLAZE,
    { tint: c }).lathe([[r, 0], [r * .96, .02], [r * .6, .012], [0, .008]], 12).back();

  /* hanging things: garlic, chillies, dried fish, pans, a net, lamps of wicker and a chain of bulbs */
  b.part = FINE; const hang = (x, y, z, l) => rope(b, [[x, y, z], [x, y - l, z]], .006, { k: 3 });
  for (const [x, z] of [[-.4, .72], [.35, .7], [2.55, .72], [-2.1, .74], [4.35, .74]]) { const y = 3.36, k = pick([0, 1, 0, 1, 2]);
    hang(x, y, z, .16); for (let i = 0; i < 11; i++) { const h = y - .16 - i * .045, a = i * 2.2, d = .035;
      if (k === 0) b.at(x + cos(a) * d, h, z + sin(a) * d, a, .4).use({ skin: 'plain', tint: pick(['#d9c9b0', '#cbb3a6', '#e2d4bc']), rough: .75, su: 3, sv: 3 }).lathe([[.004, -.034], [.03, -.022],
        [.036, .002], [.02, .024], [.005, .044]], 7, { round: true }).back();
      else if (k === 1) b.use({ skin: 'plain', tint: pick(['#c7301f', '#d8442a', '#a82318']), rough: .35 }).tube([[x, h + .03, z], [x + cos(a) * .05, h - .01, z + sin(a) * .05],
        [x + cos(a) * .06, h - .07, z + sin(a) * .06]], q => .014 * (1.05 - q), { k: 4 });
      else if (i % 3 === 0) fish(b, x, h - .08, z + .02 * i, a, .3, '#a58a62', '#c9b48a'); } }
  for (const [x, y, r] of [[2.95, 2.68, .13], [3.35, 2.72, .1], [-2.2, 2.7, .12]]) { hang(x, 3.36, 1.5, .4);
    b.at(x, y + .14, 1.5, .4, PI / 2 + .1).use(TIN, { tint: '#c07a4a', rough: .3 }).lathe([[r * .9, 0], [r, .05], [r * 1.02, .052], [r * .88, .01], [0, .008]], 11).back(); } b.part = CORE;
  for (const [x, y, z] of lamps.slice(0, 3)) { rope(b, [[x, 3.45, z], [x, y + .2, z]], .009, { k: 4 });
    b.at(x, y, z).use(WICKER, { tint: '#d79c56', glow: .32, su: 3, sv: 3 }).lathe([[.27, -.1], [.25, .02], [.17, .14], [.06, .2]], 13);
    b.lathe([[.06, .19], [.165, .13], [.24, .015], [.26, -.1]], 13, { l: 1.2 });
    b.use(GLOW).ball(0, .0, 0, .06, 8, 1.15); b.back(); glows(root, x, y - .03, z); }
  const chain = (p) => { const o = []; for (let k = 0; k < p.length - 1; k++) for (let i = 0; i < 8; i++) { const u = i / 8;
    o.push([lerp(p[k][0], p[k + 1][0], u), lerp(p[k][1], p[k + 1][1], u) - .24 * 4 * u * (1 - u), lerp(p[k][2], p[k + 1][2], u)]); } o.push(p[p.length - 1]);
    b.use(ROPE, { tint: '#2f2a26' }).tube(o, .007, { k: 3 });
    o.forEach((q, i) => { if (i % 2) { b.use(IRON).at(q[0], q[1] - .035, q[2]).lathe([[.013, 0], [.013, .035]], 5); b.use(GLOW, { tint: '#ffc878' }).ball(0, -.03, 0, .034, 4, 1.15); b.back();
      glows(root, q[0], q[1] - .065, q[2], .3, '#7a4a1c'); } });
  };
  chain([[-7.7, 3.2, -5.9], [-5, 3.3, -6.02], [-2.4, 3.28, -6], [.2, 3.3, -6.04], [2.8, 3.28, -6], [5.3, 3.3, -6.02], [7.7, 3.2, -5.9]]);
  chain([[-7.7, 3.2, -5.9], [-7.95, 3.25, -2.6], [-7.95, 3.25, .8], [-7.95, 3.25, 4]]);
  t.use({ skin: 'net', tint: '#c8b48c', rough: .95, sway: .16, phase: .3, vary: 0 }).sheet(10, 5,
    (u, v) => [-6.78 + .05 * sin(u * 9) * (1 - v), 3.08 - (1 - v) * (1.5 - .5 * sin(u * PI)) - .1 * sin(u * PI * 3) ** 2 * v, lerp(-4.5, -.1, u)], { tu: 8, tv: 2.6 });
  for (let i = 0; i < 9; i++) { const u = (i + .5) / 9; cork(b, -6.78, 1.55 + .5 * sin(u * PI), lerp(-4.5, -.1, u), .045); }

  /* sign on the roof, held by two poles */
  for (const x of [-1.86, 1.86]) { b.use(BARK).tube(crook([x, 3.45, -5.02], [x + jit(.04), 5.62, -5.12], 5, .02), q => .062 - .014 * q, { k: 6, cap: 1.6 }); lashing(b, x, 5.1, -5.13, .072, 3);
    lashing(b, x, 4.6, -5.12, .075, 3);
  } b.use(BARK).tube(crook([-2.1, 5.5, -5.1], [2.1, 5.52, -5.1], 5, .02), .045, { k: 6, cap: 1.6 });
  for (let i = 0; i < 3; i++) b.use(DARK, { tint: '#7a5535' }).board([-1.78 + jit(.05), 4.55 + i * .352, -5.2], [1.78 + jit(.05), 4.55 + i * .352, -5.2], .05, .345, { n: 4, e: .012 });
  panel(pic, 'sign', 0, 4.9, -5.232, PI, 3.4, 1.02, 3, { skin: 'plank', rough: .7, wear: .2, su: 1, sv: 1 });
  for (const x of [-1.1, 0, 1.1]) { b.use(IRON).tube([[x, 5.46, -5.12], [x, 5.62, -5.3], [x, 5.6, -5.5]], .012, { k: 4 });
    b.at(x, 5.56, -5.52).use(TIN, { tint: '#5a7d80', rough: .4, metal: .3 }).lathe([[.1, -.05], [.07, .02], [.02, .05]], 8); b.lathe([[.02, .045], [.065, .015], [.095, -.05]], 8);
    b.use(GLOW).ball(0, -.02, 0, .035, 6); b.back();
    glows(root, x, 5.52, -5.52, .45); }

  /* tables, chairs, things in the corners */
  table(b, -4.2, 2.6, .52, .77); lampion(b, g, -4.2, .8, 2.6, .9); chair(b, -4.95, 2.35, 1.3, PAINT[4]); chair(b, -3.95, 1.75, .1, PAINT[0]); table(b, -1.5, -2.8, .52, .77);
  lampion(b, g, -1.5, .8, -2.8, .9);
  chair(b, -.72, -3.0, -1.7, PAINT[4]); chair(b, -1.62, -3.75, .1, PAINT[0]); stool(b, -.22, .12, .72); stool(b, 3.5, .1, .74);
  b.use(GLAZE).at(-1.33, .8, -2.62).lathe([[.05, 0], [.1, .012], [.1, .018], [0, .008]], 9).back();
  g.use({ skin: 'plain', tint: '#dfeee6', rough: .05 }).at(-1.68, .8, -2.98).lathe([[.03, 0], [.038, .11]], 7).back();
  bottle(g, -1.3, .8, -3.02, .3, '#4d6f4a'); bottle(g, -4.02, .8, 2.42, .3, '#c7a83a');
  barrel(b, 6, 0, 3.4, .36, .92); barrel(b, 5.85, 0, -2.3, .34, .9, { tint: '#86654a' }); basket(b, 5.85, .9, -2.3, .24, .2, { handle: true });
  fruit(b, 5.85, 1.0, -2.3, .2, 9, ['#ee9a2e', '#f0c23c', '#ee9a2e']);
  crate(b, 5.8, .03, -3.5, .2, .72, .3, .48); crate(b, 5.85, .33, -3.46, -.1, .68, .3, .46, { pen: { ...WOOD, tint: '#d9a35a', wear: .4 } }); lampion(b, g, 5.7, .64, -3.4, 1);
  fruit(b, 5.95, .5, -3.5, .17, 9, ['#7a4a78', '#5d3a62', '#8a5a80']); coil(b, 5.1, .05, -4.05, .24, 4, .024);
  b.use(CLAY, { tint: '#b98560' }).at(6.1, -.04, -4.95, 1, .05).lathe([[.05, 0], [.17, .2], [.21, .45], [.14, .66], [.07, .74], [.09, .84], [.075, .86]], 11);
  for (const s of [-1, 1]) b.tube([[s * .07, .8, 0], [s * .18, .76, 0], [s * .17, .6, 0]], .018, { k: 5 }); b.back();
  // in front of the boards the sand falls away: the outer pots stand a little lower. The ground there is the levelled one (levelVillage, flattenPlaces), so measure it in the game
  plantPot(b, t, -6.95, -.095, -5.15, .24, { n: 18, bloom: ['#d8447a', '#e2628e'], big: 1.9 }); plantPot(b, t, -6.3, -.06, -5.35, .16, { leaf: ['#a3ad8c', '#8f9b78'], spikes: ['#9a7fc9', '#8468b8', '#b39ada'], big: 2.1 });
  plantPot(b, t, -2.62, -.005, -5.12, .17, { n: 12, bloom: ['#e8503a', '#f06a4a'] }); plantPot(b, t, 6.75, -.095, -5.4, .22, { n: 16, bloom: ['#efe6da', '#f4d8c8'], big: 1.9 });
  plantPot(b, t, 4.95, .3, 2.35, .16, { n: 14, kind: 'leaf', leaf: ['#7fa048', '#6b8f3c', '#93b258'] });
  b.use(GREY, { tint: '#8f7f68' }); for (const [x0, x1] of [[-6.9, -3], [3.9, 6.4]]) b.use(BARK, { tint: '#b3a084' }).tube(crook([x0, .03, -5.02], [x1, .02, -5.05], 5, .03), .075, { k: 7, cap: 1.5 });
  b.use(REED, { tint: '#b99158' }).sheet(8, 3, (u, v) => [-6.82 + jit(.01), lerp(.02, 1.9, v) + (v === 1 ? jit(.05) : 0), lerp(4.5, .2, u)], { back: .03, tu: 4.6, tv: 1.6 });
  b.sheet(12, 3, (u, v) => [lerp(-2.6, -6.6, u), lerp(.02, 2.1, v) + (v === 1 ? jit(.05) : 0), 4.72 + jit(.01)], { back: .03, tu: 4.3, tv: 1.6, flip: true });

  /* the simple shape that throws the shadow and stands for the bar from far away */
  b.part = SHADE; b.use(STRAW); SIDES.forEach(f => b.sheet(1, 1, (u, v) => { const p = f(u, max(.001, v)); return [p[0], TOP - drop * v - .02, p[1]]; })); b.use(BARK);
  for (const [x, z, r] of POSTS) b.tube([[x, -.1, z], [x, 1.6, z], [x, roof(x, z) - .1, z]], r * .86, { k: 5 });
  for (const x of [-2.5, 4.62]) b.tube([[x, .1, 2.98], [x, 3.4, 2.98]], .085, { k: 4 });
  b.use(WOOD, { tint: '#9fae9c' }).box(1, .05, 1.2, 7.2, 1.42, .9, { e: .01 }); b.use(REED).box(1.05, .3, 3.32, 7, 3, .03); b.use(GREY).box(0, -.02, -2.2, 13.6, .04, 5.4);
  b.use(DARK).box(0, 5, -5.18, 3.5, .95, .03);
  for (const [x, z] of [[-4.2, 2.6], [-1.5, -2.8]]) b.use(WOOD).box(x, .7, z, .9, .05, .9); b.box(5.85, .02, -2.4, .55, .85, .55); b.box(5.85, .02, -3.5, .6, .6, .42); b.part = CORE;

  /* behind the wall of reed: a small stove of clay with a hood of tin, its pipe goes out through the straw. The smoke is made in village.js */
  for (const far of [false, true]) { b.part = far ? SHADE : CORE; const PIPE = { ...TIN, tint: '#7f837e', rough: .55, metal: .6 }, up = roof(3.1, 3.95) - .305; b.at(3.1, .305, 3.95).use(CLAY, { tint: '#b98059', wear: .25 }).box(0, .06, 0, .86, .66, .64, { e: .05 }); b.use(PIPE).tube([[0, 1.8, 0], [.012, 3.4, 0], [0, 5.72, .01]], .082, { k: far ? 5 : 9 });
    if (!far) { b.use(CUT, { tint: '#c9b58f' }).box(0, 0, 0, 1.02, .08, .8, { e: .02 }); b.use(IRON).box(0, .72, 0, .78, .03, .56, { e: .008 }); b.use({ skin: 'plain', tint: '#1b120c', rough: .95, vary: 0 }).box(.05, .16, .315, .34, .3, .02, { e: 0 }); b.use(GLOW, { tint: '#ff7e34', glow: .7 }).box(.05, .17, .322, .27, .06, .02, { e: .008 });
      b.at(-.17, .75, .02).use(IRON, { tint: '#3b3937' }).lathe([[.12, 0], [.175, .05], [.185, .19], [.195, .2], [.17, .19], [0, .17, .5]], 12).back(); b.at(.24, .75, -.08).use(GLAZE, { tint: '#3f7fa6' }).lathe([[.08, 0], [.1, .05], [.085, .14], [.05, .17], [0, .19]], 10).back();
      b.at(0, 1.42, 0).use(PIPE).lathe([[.43, 0], [.44, .05], [.3, .2], [.085, .42]], 12); b.also({ l: .5 }).lathe([[.085, .4], [.29, .18], [.42, .01]], 12).back(); for (const s of [-1, 1]) b.use(IRON).stick([s * .4, 1.46, -.12], [s * .4, 2.7, -.3], .007, 4);
      b.at(0, up - .04, .02, 0, .36).use(PIPE, { tint: '#6f736e' }).lathe([[.3, 0], [.27, .035], [.1, .2]], 11).back(); for (let i = 0; i < 3; i++) { const a = i * 2.094; b.use(IRON).stick([cos(a) * .08, 5.68, sin(a) * .08], [cos(a) * .1, 5.86, sin(a) * .1], .007, 3); } b.at(0, 5.85, 0).use(PIPE).lathe([[.19, 0], [.17, .03], [0, .12]], 10); b.also({ l: .45 }).lathe([[0, .09], [.17, .005]], 10).back(); } b.back(); } b.part = CORE;

  shade([b, t, g, pic], { cell: .19, ground: () => .0, lamps, soft: [t, g, pic], low: .2 });
  const wood = piece(b, M.solid, root, { near: 40, far: 110 }), twin = new THREE.Mesh(wood.geometry, M.solid.userData.open); twin.visible = false; root.add(twin);      // never drawn: so the shader of the twin is built with all others while the game loads
  footing(b, root);
  piece(t, M.thin, root, { shadow: false, near: 26 }); piece(g, M.glass, root, { shadow: false }).renderOrder = 11;
  for (const [x, y, z] of [[-4.2, .96, 2.6], [-1.5, .96, -2.8], [4.42, 1.36, 1.05], [5.7, .8, -3.4]]) glows(root, x, y, z, .7); piece(pic, M.picture, root, { shadow: false });

  /* things that main.js hides or asks for */
  const own = (x, y, z, f, s = 1) => { const o = new THREE.Group(), k = new Batch(400), kg = new Batch(60); o.position.set(x, y, z); f(k, kg);
    shade([k, kg], { cell: .05, ground: null, low: .5, soft: [kg] });
    piece(k, M.solid, o, { shadow: false }); if (kg.n) piece(kg, M.glass, o, { shadow: false }).renderOrder = 11; root.add(o); return o; };
  const lamp = own(-4.5, 2.9, -2, (k, kg) => { rope(k, [[0, .5, 0], [0, .16, 0]], .008, { k: 4 }); lampion(k, kg, 0, -.33, 0, 1.15); }),
    key = own(4.6, 1.8, 2.75, k => { k.use(RUST).tube(Array.from({ length: 11 }, (_, i) => [sin(i / 10 * TAU) * .055, .075 + cos(i / 10 * TAU) * .055, 0]), .013, { k: 5 });
    k.tube([[0, .03, 0], [0, -.2, 0]], .014, { k: 6, cap: 1 }); k.lathe([[.022, -.0], [.026, .012], [.022, .024]], 7); k.box(.035, -.19, 0, .06, .06, .016, { e: .004 });
    k.box(.06, -.2, 0, .02, .035, .016, { e: .003 }); });
  touch(lamp, 0, .05, 0, .5, .9, .5); touch(key, 0, -.05, 0, .35, .5, .35);
  const jar = new THREE.Group(), pot = new THREE.Group(); jar.position.set(-.6, 1.5, 1.2); pot.position.set(3.4, 1.5, 1.2); root.add(jar, pot); touch(jar, 0, .2, 0, .42, .48, .42);
  touch(pot, 0, .25, 0, .8, .6, .75);
  steam(pot, [[0, .42, 0, .34]]);
  const light = new THREE.PointLight('#ffb050', 5, 9, 1.7); light.position.set(1, 2.5, .3); root.add(light); LAMP.light = light; LAMPS.push(k => { if (!LAMP.lent) light.intensity = 9 * k; });
  return { root, jar, pot, lamp, key };
}

/* ================= the boat ================= */
// A small llaut: round and pointed at both ends, bow at +z, lateen sail. The water line lies at y .18, the boards inside at .28. Between z -.5 and .6 the floor stays free, somebody stands there in the cave
const HULL = (t, u, s, inn = 0) => { const k = 2 * t - 1, a = abs(k), e = u * PI / 2, sheer = .66 + (k > 0 ? .6 : .46) * a ** 3.2, keel = -.55 + .2 * a ** 5, b = 1.06 * max(0, 1 - a ** 2.6) ** .62,
    p = lerp(.7, 1.25, a ** 3), x = max(0, b * sin(e) ** p - inn);
  return [s * x, keel + (sheer - keel) * lerp(1 - cos(e), u, a * a * .8) + inn * (1 - u) * .8, (3.1 - inn) * k * (1 - .08 * (1 - u) ** 2)]; };
let BOAT;                                                   // built once: the boat in the cave has the same shape
// o: made = own kind of batch, lite = fewer corners and no small things, for boats that lie further away. off(...): parts that the boat under way (makeRig) does not have; set: neither has the one with its sail rolled up
function boatShape(o = {}) {
  R = seeded(41); const { made: B = Batch, lite = false } = o, b = new B(9000), t = new Batch(700), g = new Batch(80), cut = [[], [], []], off = (f, set = false) => { const a = b.tri.map(l => l.length); f(); b.tri.forEach((l, i) => l.length > a[i] && cut[i].push([a[i], l.length, set])); }, NT = lite ? 14 : 24, HUE = { hull: '#d8694a', low: '#6d3a30', band: '#efe4cc', top: '#3f8d97', wood: '#b98d5c' };
  /* skin of the boat: planks with seams; paint in stripes, worn */
  const strakes = (u0, u1, rows, tint, pen, inn = 0) => { for (const s of [-1, 1]) b.use(WOOD, { tint, rough: .5, wear: .24, vary: 0, ...pen }).sheet(NT, lite ? rows + 1 >> 1 : rows,
    (u, v) => { const p = HULL(.004 + u * .992, lerp(u0, u1, v), s, inn); return [...p, inn ? .9 : 1]; }, { flip: inn ? s < 0 : s > 0, turn: true, tu: rows / 4, tv: 4.4, off: 0 });
  };
  strakes(.12, .5, 3, HUE.low, { wear: .1, rough: .7 }); strakes(.5, .8, 4, HUE.hull, { wear: .3 }); strakes(.8, .9, 1, HUE.band, { wear: .26 }); strakes(.9, 1, 1, HUE.top, { wear: .3 });
  strakes(.2, 1, 6, '#c9b796', { wear: .2, rough: .8 }, .05);
  const rail = (u, r, tint, o, w = 0) => { for (const s of [-1, 1]) b.use(WOOD, { tint, rough: .6, wear: w, vary: 0 }).tube(Array.from({ length: NT + 1 },
    (_, i) => { const p = HULL(.01 + i / NT * .98, u, s); return [p[0] + s * o, p[1], p[2]]; }), r, { k: lite ? 4 : 6, wrap: 1 });
  };
  rail(1, .046, HUE.wood, -.015); rail(.8, .026, '#e9dcc0', .008, .2); rail(.9, .02, HUE.wood, .006);
  if (!lite) for (let i = 1; i < 13; i++) { const T = i / 13; for (const s of [-1, 1]) b.use(WOOD, { tint: '#a98a62' }).tube([.22, .4, .58, .76, .97].map(u => HULL(T, u, s, .06)), .026, { k: 4 }); }

  /* stem and stern post, keel, small decks, floor, benches */
  const post = (e, y1, r) => { b.use(WOOD, { tint: HUE.wood, sv: .9 }).board([0, -.2, e * 2.86], [0, .55, e * 3.06], .075, .13, { up: [0, 0, e], n: 2 });
    b.board([0, .5, e * 3.05], [0, y1, e * 3.18], .078, .14, { up: [0, 0, e], n: 2, to: .92 });
    b.use(WOOD, { tint: r, rough: .5, wear: .2 }).board([0, y1 - .02, e * 3.18], [0, y1 + .16, e * 3.2], .098, .165, { up: [0, 0, e], e: .035 }); };
  post(1, 1.62, HUE.band); post(-1, 1.22, HUE.top);
  for (const [e, z0, n] of [[1, 2.05, 5], [-1, 2.2, 4]]) for (let i = 0; i < n; i++) { const z = z0 + (i + .5) * (3 - z0) / n, p = HULL(.5 + e * z / 6.2, .94, 1);
    b.use(WOOD, { tint: pick(['#b48f62', '#a88254']) }).board([-p[0] + .03, p[1], e * z], [p[0] - .03, p[1], e * z], (3 - z0) / n - .006, .035, { up: [0, 1, 0], n: 2, bow: .02, open: true }); }
  b.use(GREY, { tint: '#a8916f' }); for (let i = 0; i < 6; i++) { const x = -.58 + i * .232, l = sqrt(max(0, 1 - (x / .95) ** 2)) * 2.15;
    b.board([x, .268, -l], [x, .268, l], .215, .03, { up: [0, 1, 0], n: 4, lean: true }); }
  for (const z of [-.98, .86]) { const w = HULL(.5 + z / 6.2, .8, 1)[0] - .05; b.use(WOOD, { tint: '#c09a68' }).board([-w, .56, z], [w, .56, z], .25, .045, { up: [0, 1, 0], n: 3 });
    b.use(DARK).box(0, .28, z, .07, .26, .16); }

  /* mast, long yard, sail and ropes */
  const A = [.09, .98, 2.72], P = [.09, 5.35, -1.75], C = [.05, 1.12, -2.42], SC = .42, yard = s => [A[0], lerp(A[1], P[1], s) + .16 * sin(s * PI), lerp(A[2], P[2], s)];
  b.use(WOOD, { tint: '#c29a66', su: 1, sv: .6 }).tube([[0, .2, .86], [0, 1.6, .88], [0, 3.62, .94]], q => .07 - .022 * q, { k: 7, wrap: 1, cap: 1.2 });
  off(() => b.tube(Array.from({ length: 9 }, (_, i) => { const p = yard(-.03 + i / 8 * 1.06); return p; }), q => .046 - .02 * abs(q - .4), { k: 6, wrap: 1, cap: 1.2 })); b.use(ROPE);      // off: these parts are left out when makeRig() below sets sail
  lashing(b, .05, 3.0, .92, .085, 5, .013);
  const sail = (s, v, d = 0) => { const top = yard(s), q = s < SC ? s / SC : (s - SC) / (1 - SC),
      F = s < SC ? [lerp(A[0], C[0], q), lerp(A[1], C[1], q) + .1 * sin(q * PI), lerp(A[2], C[2], q)] : [lerp(C[0], P[0], q), lerp(C[1], P[1], q), lerp(C[2], P[2], q) + .12 * sin(q * PI)],
      belly = .62 * sin(PI * v) ** .8 * sin(PI * clamp(s * .92 + .04)) ** .7 * (1 + .05 * sin(s * 17) * (1 - v));
    return [lerp(top[0], F[0], v) + belly + d, lerp(top[1], F[1], v), lerp(top[2], F[2], v)]; };
  const SAIL = { ...CLOTH, tint: '#f1e6cd', sway: .1, phase: .2, vary: 0 }; t.use(SAIL).sheet(lite ? 11 : 18, lite ? 5 : 8, (s, v) => [...sail(s, v), .94 + .06 * sin(s * 40)], { tu: 4.5, tv: 3 });
  if (lite) b.use(CLOTH, { tint: '#e9dec2', vary: 0 }).tube(Array.from({ length: 13 }, (_, i) => { const p = yard(.05 + i / 12 * .9); return [p[0] + .03, p[1] - .07 - .02 * sin(i * 2.1), p[2] - .03]; }), q => .072 + .022 * sin(q * 37), { k: 6, wrap: 1 });   // a sail rolled up on its yard
  t.use(SAIL, { tint: '#d8c49c' }); if (!lite) for (let i = 1; i < 8; i++) t.sheet(1, 8, (u, v) => { const s = i / 8 + (u - .5) * .005; return sail(s, v, .006); });
  if (!lite) for (let i = 1; i < 8; i++) t.sheet(1, 8, (u, v) => { const s = i / 8 + (u - .5) * .005; return sail(s, v, -.006); });
  for (const [s0, s1, v0, v1, c] of [[.26, .37, .5, .7, '#c9885a'], [.56, .67, .2, .36, '#7f9fae'], [.5, .58, .6, .78, '#dcb878'], [.74, .82, .4, .66, '#c96a50']]) for (const d of [.01,
    -.01]) t.use(SAIL, { tint: c }).sheet(2, 3, (u, v) => sail(lerp(s0, s1, u) + v * .012, lerp(v0, v1, v), d));
  b.part = FINE; off(() => { for (let i = 0; i <= 9; i++) { const p = yard(.02 + i * .105); b.use(ROPE).tube(Array.from({ length: 5 },
    (_, k) => [p[0] + cos(k / 4 * TAU) * .055, p[1] + sin(k / 4 * TAU) * .055, p[2]]), .008, { k: 3 });
  } }); b.part = CORE;
  const line = (a, c, sag = .02, r = .009) => rope(b, crook(a, c, 5, 0, sag), r, { k: 4 }); line([0, 3.58, .94], [0, 1.6, 3.12], .03); line([.02, 3.55, .93], [.72, .74, -.35], .04);
  line([-.02, 3.55, .93], [-.78, .74, -.2], .04);
  off(() => line(C, [.28, .98, -2.75], .05, .011), true); off(() => { line(P, [-.3, .95, -2.7], .25, .007); rope(b, crook([0, 1.1, 3.25], [.3, -.6, 6.4], 6, 0, .22), .016, { k: 4 }); });

  const set = t.tri.map(l => l.length);      // up to here: the sail

  /* rudder, pegs for the oars, the broken oar, net with corks, crate, basket */
  off(() => { b.use(WOOD, { tint: HUE.hull, wear: .34, rough: .55 }).board([0, -.5, -3.3], [0, 1.02, -3.36], .05, .34, { up: [0, 0, -1], n: 2, many: 2, to: .7 });
    b.use(WOOD, { tint: '#b48a58' }).tube([[0, 1.0, -3.3], [0, 1.14, -2.8], [.05, 1.12, -2.05]], q => .03 - .008 * q, { k: 6, cap: 1.2 }); });
  for (const z of [-.42, 1.35]) for (const s of [-1, 1]) { const p = HULL(.5 + z / 6.2, 1, s); b.use(DARK).stick([p[0] - s * .01, p[1] - .02, z], [p[0] - s * .01, p[1] + .15, z], .016, 5);
    b.part = FINE;
    rope(b, Array.from({ length: 8 }, (_, i) => [p[0] - s * .01 + cos(i / 7 * TAU) * .045, p[1] + .07 + .015 * sin(i), z + sin(i / 7 * TAU) * .05]), .01, { k: 4 }); b.part = CORE; }
  b.use(WOOD, { tint: '#cfa974', rough: .7 }).tube(crook([-.7, .61, -1.45], [-.66, .63, .72], 4, .006), .026, { k: 6, cap: 1.3 });
  for (let i = 0; i < 5; i++) b.board([-.66 + jit(.015), .63 + jit(.012), .7], [-.66 + jit(.03), .635 + jit(.03), .8 + R() * .12], .01, .012, { e: .002, to: .2 });
  b.tube(crook([-.42, .61, 1.5], [-.46, .6, .3], 3, .005), .026, { k: 6, cap: 1.4 }); b.board([-.42, .605, 1.45], [-.36, .6, 2.05], .15, .022, { up: [0, 1, 0], e: .008, to: 1.15 });
  const heap = (u, v) => { const a = u * TAU, r = .46 * v; return [cos(a) * r * 1.15 + .12, .28 + .27 * max(0, cos(v * PI / 2)) ** .8 * (1 + .16 * sin(a * 3 + v * 4)), -1.72 + sin(a) * r * .8,
    .7 + .3 * R()]; };
  off(() => b.use(ROPE, { tint: '#8d8462', su: 1, sv: 1 }).sheet(12, 4, heap, { tu: 3, tv: 1.4 }));
  t.use({ skin: 'net', tint: '#b8ab84', rough: .95, vary: 0 }).sheet(12, 4, (u, v) => { const p = heap(u, v * 1.12); return [p[0], p[1] + .02, p[2]]; }, { tu: 6, tv: 2.4 });
  off(() => { for (let i = 0; i < 9; i += lite ? 2 : 1) { const a = i * 2.4, r = .16 + .3 * sqrt(i / 9);
    b.use({ skin: 'plain', tint: pick(['#c98d55', '#e08a3c', '#efe2c8']), rough: .7 }).ball(cos(a) * r * 1.1 + .12, .36 + .2 * (1 - r * 1.6), -1.72 + sin(a) * r * .8, .05, 6, .7); } });
  crate(b, .28, .285, 1.62, .15, .46, .24, .34, { rows: 2 }); b.part = FINE; for (let i = 0; i < 4; i++) fish(b, .16 + i * .08, .47, 1.62 + jit(.04), 1.4 + jit(.3), .3,
    pick(['#8fa3b0', '#d2604a', '#a8b4b8'])); b.part = CORE;
  basket(b, -.34, .285, 1.72, .17, .2, { handle: true }); off(() => { coil(b, 0, 1.03, 2.42, .15, 3, .016); coil(b, .3, .3, -1.12, .17, 3, .018); });

  /* the lamp for fishing at night hangs over the stern */
  b.use(IRON).tube([[0, 1.16, -3.26], [0, 1.72, -3.25], [0, 1.95, -3.38], [0, 1.98, -3.56], [0, 1.9, -3.66], [0, 1.83, -3.66]], .014, { k: 5 }); lampion(b, g, 0, 1.35, -3.66, 1);

  /* simple shape for the shadow */
  b.part = SHADE; b.use(WOOD, { tint: HUE.hull }); for (const s of [-1, 1]) b.sheet(10, 3, (u, v) => HULL(.01 + u * .98, lerp(.2, .98, v), s, .03), { flip: s > 0 });
  if (!lite) off(() => b.use(CLOTH).sheet(8, 3, (s, v) => sail(.01 + s * .98, .02 + v * .96, -.14)), true); b.use(WOOD).stick([0, .2, .86], [0, 3.6, .94], .05, 4); b.part = CORE;
  shade([b, t, g], { cell: .13, ground: null, soft: [t, g], low: .24, lamps: [[0, 1.5, -3.66, .7]] });
  // an unseen lid over the opening keeps the sea out: it only writes depth, after the solid things and before the water
  const lid = new THREE.BufferGeometry(), L = []; for (let i = 0; i < 20; i++) { const a = HULL(.02 + i / 20 * .96, .97, 1), c = HULL(.02 + (i + 1) / 20 * .96, .97, 1);
    L.push(-a[0], a[1], a[2], a[0], a[1], a[2], c[0], c[1], c[2], -a[0], a[1], a[2], c[0], c[1], c[2], -c[0], c[1], c[2]); } lid.setAttribute('position', new THREE.Float32BufferAttribute(L, 3));
  return { b, t, g, lid, cut, set, yard };
}
// the lamp of the boat in the dark: a glow around it and its light on the water, a broken path that always leads to the eye
let shineM = null, shineG = null;
function shine(parent, x, y, z) {
  if (!shineM) { shineG = new THREE.PlaneGeometry(1, 1).translate(0, .5, 0); const p = shineG.attributes.position.array, all = [...p, ...p]; for (let i = 0; i < 4; i++) all[12 + i * 3 + 2] = 1;
    shineG = new THREE.BufferGeometry();
    shineG.setAttribute('position', new THREE.Float32BufferAttribute(all, 3)); shineG.setIndex([0, 2, 1, 2, 3, 1, 4, 6, 5, 6, 7, 5]); shineG.boundingSphere = new THREE.Sphere(V3(), 6);
    shineM = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, fog: true, defines: { ENV_GLOW: '' },
      uniforms: envUniforms({ uLamp: U.uLamp }), vertexShader: `
#include <common>
#include <fog_pars_vertex>
varying vec3 vQ;   // across -1 .. 1, along 0 .. 1, 0 glow or 1 path
void main() { vQ = vec3( position.x * 2., position.yz ); vec3 w = modelMatrix[ 3 ].xyz; vec4 mvPosition = viewMatrix * vec4( w, 1. ); mvPosition.xy += ( position.xy - vec2( 0., .5 ) ) * 1.5;
  if ( position.z > .5 ) { vec2 to = cameraPosition.xz - w.xz; float far = max( length( to ), .1 ); to /= far; vec2 p = w.xz + to * ( .1 + position.y * min( far * .45, 8. ) ) + vec2( to.y, - to.x ) * position.x * ( .45 + position.y * .9 ); mvPosition = viewMatrix * vec4( p.x, .07 + .22 * E_WAVES, p.y, 1. ); }
  gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`, fragmentShader: `
#include <common>
#include <fog_pars_fragment>
uniform vec3 uLamp; varying vec3 vQ;
void main() { float s = 1. - min( 1., length( vec2( vQ.x, vQ.y * 2. - 1. ) ) ), dark = max( E_NIGHT, E_STORM ); s *= s * ( .15 + .45 * s );
  if ( vQ.z > .5 ) { vec2 p = vWpos.xz; float side = abs( vQ.x ), glint = texture2D( uNoise, p * vec2( .43, 1.15 ) + vec2( E_TIME * .021, - E_TIME * .037 ) ).r * .6 + texture2D( uNoise, p * vec2( .71, 1.9 ) + vec2( .37 - E_TIME * .029, E_TIME * .046 ) ).g * .4;
    s = ( 1. - side * side ) * smoothstep( 0., .05, vQ.y ) * ( 1. - vQ.y ) * smoothstep( .44 + .16 * side, .6 + .16 * side, glint ) * .75 * dark; }   // small glints, fewer towards the sides
  gl_FragColor = vec4( uLamp * s * ( .3 + .7 * dark ), 1. );
  #include <fog_fragment>
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}` }); }
  const m = new THREE.Mesh(shineG, shineM); m.position.set(x, y, z); m.renderOrder = 13; m.raycast = () => {}; parent.add(m);
}
// furled: at rest, the sail is rolled up on its yard. It shares its corners with the other one
function makeBoat(M, furled = false) {
  const { b, t, g, lid, cut, set, yard } = BOAT || (BOAT = boatShape()), root = new THREE.Group(), lm = new THREE.Mesh(lid, M.lid); root.rotation.order = 'YXZ';
  const less = (b, keep) => { const full = geometry(b), g = new THREE.BufferGeometry(), tri = b.tri.map((l, i) => l.filter((_, k) => keep(i, k))); for (const k in full.attributes) g.setAttribute(k, full.attributes[k]); g.setIndex(tri.flat()); g.boundingSphere = full.boundingSphere.clone(); g.userData = { core: tri[0].length, fine: tri[1].length, shade: tri[2].length }; return { geo: g }; };
  piece(furled ? less(b, (i, k) => !cut[i].some(([a, e, set]) => set && k >= a && k < e)) : b, M.solid, root, { near: 26, far: 1e9 }); piece(furled ? less(t, (i, k) => k >= set[i]) : t, M.thin, root, { shadow: false });
  if (furled) { const r = new Batch(900), at = s => { const p = yard(s); return [p[0] + .035, p[1] - .075 - .018 * sin(s * 19), p[2] - .035]; }; R = seeded(43);
    r.use(CLOTH, { tint: '#eadfc4', vary: 0 }).tube(Array.from({ length: 27 }, (_, i) => at(.035 + i / 26 * .93)), q => (.05 + .05 * sin(PI * clamp(q * .94 + .06)) ** .5) * (1 + .16 * sin(q * 41) + .08 * sin(q * 97)), { k: 9, wrap: 1, cap: 1.1 });
    for (let i = 0; i < 10; i++) { const s = .08 + i * .094, p = at(s); for (const d of [-.016, .016]) r.use(ROPE).tube(Array.from({ length: 9 }, (_, k) => { const a = k / 8 * TAU; return [p[0] - .012 + cos(a) * .108, p[1] + .03 + sin(a) * .108 + d, p[2] + .012 + d]; }), .008, { k: 4 }); } piece(r, M.solid, root); } piece(g, M.glass, root, { shadow: false }).renderOrder = 6; lm.renderOrder = .5; lm.raycast = () => {}; root.add(lm); shine(root, 0, 1.5, -3.66);
  return root;
}
// The same boat under way (gfx/crossing.js): the yard swings round the mast, the sail fills and flaps, the rudder turns with the tiller, up to four ropes run between any two places.
// The hull shares its corners with the moored boat, so all this costs no second baking. The sail lies in the plane x = 0; the shader pushes it out to leeward (-x)
const GRIP = [0, 1.1, 1.22], MASTZ = .92, STERNZ = -3.3;
function makeRig(M, root) {
  const { b, cut } = BOAT, still = root.children.slice(0, 2), under = [], add = o => { o.visible = false; under.push(o); return o; }, group = z => { const o = new THREE.Group(); o.position.z = z; root.add(o); return add(o); };
  R = seeded(47); const full = geometry(b), hull = new THREE.BufferGeometry(), keep = b.tri.map((l, i) => l.filter((_, k) => !cut[i].some(([a, e]) => k >= a && k < e)));
  for (const k in full.attributes) hull.setAttribute(k, full.attributes[k]); hull.setIndex(keep.flat()); hull.boundingSphere = full.boundingSphere.clone(); hull.userData = { core: keep[0].length, fine: keep[1].length, shade: keep[2].length };
  add(piece({ geo: hull }, M.solid, root, { near: 26, far: 1e9 }));
  /* rudder and tiller */
  const helm = group(STERNZ), h = new Batch(200); h.use(WOOD, { tint: '#d8694a', wear: .34, rough: .55 }).board([0, -.5, 0], [0, 1.02, -.06], .05, .34, { up: [0, 0, -1], n: 2, many: 2, to: .7 });
  h.use(WOOD, { tint: '#c79a62' }).tube([[0, 1.0, 0], [0, 1.13, .42], [0, 1.13, .85], [0, GRIP[1], GRIP[2] + .07]], q => .034 - .009 * q, { k: 7, wrap: 1, cap: 1.2 }); piece(h, M.solid, helm);
  /* yard and sail: corner at the bow, tip, loose corner */
  const A = [2.05, 2.62 - MASTZ], P = [5.75, -1.62 - MASTZ], C = [1.52, -2.32 - MASTZ], SC = .42, swing = group(MASTZ), y = new Batch(500), yard = s => [lerp(A[0], P[0], s) + .16 * sin(s * PI), lerp(A[1], P[1], s)];
  y.use(WOOD, { tint: '#c29a66', su: 1, sv: .6 }).tube(Array.from({ length: 9 }, (_, i) => { const p = yard(-.03 + i / 8 * 1.06); return [.05, p[0], p[1]]; }), q => .046 - .02 * abs(q - .4), { k: 6, wrap: 1, cap: 1.2 });
  for (let i = 0; i <= 9; i++) { const p = yard(.02 + i * .105); y.use(ROPE).tube(Array.from({ length: 5 }, (_, k) => [.045 + cos(k / 4 * TAU) * .055, p[0] + sin(k / 4 * TAU) * .055, p[1]]), .008, { k: 3 }); } piece(y, M.solid, swing);
  const flat = (s, v) => { const t = yard(s), q = s < SC ? s / SC : (s - SC) / (1 - SC), F = s < SC ? [lerp(A[0], C[0], q) + .1 * sin(q * PI), lerp(A[1], C[1], q)] : [lerp(C[0], P[0], q), lerp(C[1], P[1], q) + .12 * sin(q * PI)]; return [lerp(t[0], F[0], v), lerp(t[1], F[1], v)]; },
    belly = (s, v) => sin(PI * clamp(v)) * sin(PI * clamp(s * .92 + .04)) ** .7, loose = (s, v) => v * (s < SC ? s / SC : 1 - (s - SC) / (1 - SC)), at = [], c = new Batch(900), e = .012;
  const cloth = (nu, nv, f, d, o) => c.sheet(nu, nv, (u, v) => { const [s, w, l] = f(u, v), p = flat(s, w); at.push([s, w]); return [d, p[0], p[1], l || 1]; }, o), SAIL = { ...CLOTH, tint: '#f1e6cd', vary: 0 };
  c.use(SAIL); cloth(20, 10, (s, v) => [s, v, .94 + .06 * sin(s * 40)], 0, { tu: 4.5, tv: 3 });
  for (const d of [.014, -.014]) { c.use(SAIL, { tint: '#d8c49c' }); for (let i = 1; i < 8; i++) cloth(1, 8, (u, v) => [i / 8 + (u - .5) * .005, v], d);
    for (const [s0, s1, v0, v1, t] of [[.26, .37, .5, .7, '#c9885a'], [.56, .67, .2, .36, '#7f9fae'], [.5, .58, .6, .78, '#dcb878'], [.74, .82, .4, .66, '#c96a50']]) { c.use(SAIL, { tint: t }); cloth(4, 6, (u, v) => [lerp(s0, s1, u) + v * .012, lerp(v0, v1, v)], d * 1.6); } }
  const g = geometry(c), a = new Float32Array(at.length * 4); at.forEach(([s, v], i) => {      // how far the wind pushes this place out, how that grows upwards and to the bow, share of the loose corner
    const s0 = clamp(s - e), s1 = clamp(s + e), v0 = clamp(v - e), v1 = clamp(v + e), p0 = flat(s0, v), p1 = flat(s1, v), q0 = flat(s, v0), q1 = flat(s, v1), ys = p1[0] - p0[0], zs = p1[1] - p0[1], yv = q1[0] - q0[0], zv = q1[1] - q0[1], bs = belly(s1, v) - belly(s0, v), bv = belly(s, v1) - belly(s, v0), D = ys * zv - yv * zs;
    a.set([belly(s, v), abs(D) > 1e-7 ? (bs * zv - bv * zs) / D : 0, abs(D) > 1e-7 ? (ys * bv - yv * bs) / D : 0, loose(s, v)], i * 4); });
  g.setAttribute('aSail', new THREE.BufferAttribute(a, 4)); g.boundingSphere.radius += 2;
  const py = P[0] - A[0], pz = P[1] - A[1], cy = C[0] - A[0], cz = C[1] - A[1], D = py * cz - pz * cy, u = { uSail: { value: new THREE.Vector4(.6, 1, 0, 0) }, uSailW: { value: new THREE.Vector2(-pz / D, py / D) } }, patch = (m, key, uni, head, nor, pos) => {
    const was = m.onBeforeCompile; m.onBeforeCompile = s => { was(s); Object.assign(s.uniforms, uni); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + head).replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n' + nor).replace('#include <project_vertex>', pos + '\n#include <project_vertex>'); };
    m.customProgramCacheKey = () => 'props-' + key; m.userData.open = null; return m; };
  const sail = piece(c, patch(skinned('thin'), 'sail', u, 'attribute vec4 aSail; uniform vec4 uSail; uniform vec2 uSailW;',
    '{ vec2 g_ = uSail.x * aSail.yz + uSail.y * uSailW; objectNormal = normalize( vec3( 1., g_ ) ) * ( objectNormal.x < 0. ? -1. : 1. ); }',
    'transformed.x -= uSail.x * aSail.x + uSail.y * aSail.w + uSail.z * aSail.x * sin( position.z * 2.6 + position.y * 1.9 - uSail.w );'), swing); sail.receiveShadow = false;
  /* ropes: rope i goes from uRope[ 2 i ] to uRope[ 2 i + 1 ], the fourth number of the first is how far it sags */
  const ends = Array.from({ length: 8 }, () => new THREE.Vector4()), r = new Batch(260); for (let i = 0; i < 4; i++) { r.use(ROPE).tube(Array.from({ length: 9 }, (_, k) => [0, i * 2 + k / 8, 0]), .012, { k: 5, wrap: 1 }); }
  const lines = add(piece(r, patch(skinned(), 'line', { uRope: { value: ends } }, 'uniform vec4 uRope[ 8 ];', '', `{ int i_ = int( floor( position.y * .5 + .001 ) ) * 2; float t_ = position.y - float( i_ ); vec3 a_ = uRope[ i_ ].xyz, d_ = uRope[ i_ + 1 ].xyz - a_, z_ = normalize( d_ + 1e-4 ), x_ = normalize( cross( z_, vec3( .02, 1., .01 ) ) ), y_ = cross( x_, z_ );
    transformed = a_ + d_ * t_ + x_ * transformed.x + y_ * transformed.z - vec3( 0., uRope[ i_ ].w * 4. * t_ * ( 1. - t_ ), 0. ); }`), root, { shadow: false })); lines.frustumCulled = false;
  const turned = (v, x, y, z, o) => { const c = cos(o.rotation.y), s = sin(o.rotation.y); return v.set(x * c + z * s, y, z * c - x * s + o.position.z); };
  const rig = {
    on(k) { for (const o of still) o.visible = !k; for (const o of under) o.visible = k; },
    // side: yard round the mast, fill: belly in metres, out: how far the loose corner has been let out, flap 0..1, turn: tiller
    set(side, fill, out, flap, phase, turn) { swing.rotation.y = side; helm.rotation.y = turn; u.uSail.value.set(fill, out, flap, phase % TAU); },
    clew: v => turned(v, -u.uSail.value.y, C[0], C[1], swing), tack: v => turned(v, .04, A[0] - .06, A[1] + .04, swing), grip: (v, back = 0) => turned(v, 0, GRIP[1] + .01, GRIP[2] - back, helm),
    rope(i, a, b, sag = .05) { ends[i * 2].set(a.x, a.y, a.z, sag); ends[i * 2 + 1].set(b.x, b.y, b.z, 0); }, helm, swing, sail
  };
  return rig;
}

/* ================= the old watchtower ================= */
// Round tower of field stones with a frame of cut stone around the door. The door opens outwards (main.js turns it), behind it is a dark room where the oar leans.
// x along the wall is the angle times 5, so stones keep about their size all the way up
const SAND = ['#dcc298', '#cfb48a', '#e3cfa9', '#c3a57c', '#cdb28a', '#bfae92', '#d6b684'], CUT = { skin: 'cut', tint: '#e2cba2', rough: .92, su: .8, sv: .8, vary: .08 };
function makeTower(M) {
  R = seeded(53);
  const root = new THREE.Group(), b = new Batch(14000), t = new Batch(400), pic = new Batch(60), A0 = .35, rad = y => 4.34 + .6 * (1 - y / 11.3) + .08 * Math.exp(-y * 1.8),
    put = (x, y, d) => { const a = x / 5, r = rad(y) + d;
    return [sin(a) * r, y + (sin(a * 3 + 1) + sin(a * 5)) * .05 * sstep(3.6, 5.2, y) * sstep(10.7, 9.6, y), cos(a) * r]; }, FULL = TAU * 5, XD = A0 * 5, XP = (A0 + .38) * 5, XM = XD;
  const slits = [[0, 6.5], [2.1 * 5, 6.1], [3.7 * 5, 7], [5.1 * 5, 5.6]], inn = (y0, y1, a, c) => y1 > a + .03 && y0 < c - .03;
  // free places in a row of stones: door with its arch, plaque, windows, the oriel above the door
  const holes = (y0, y1) => { const h = []; if (y0 < 3.24) { const w = y1 < 2.2 ? 1.08 : sqrt(max(0, 1.15 ** 2 - max(0, y0 - 2.15) ** 2)); if (w > .1) h.push([XD - w, XD + w]);
    } if (inn(y0, y1, 1.08, 2.12)) h.push([XP - .52, XP + .52]); for (const [x, y] of slits) for (const k of [0, FULL]) if (inn(y0, y1, y - .72, y + .78)) h.push([x + k - .42, x + k + .42]);
    return h.sort((p, q) => p[0] - q[0]); };
  const streak = (x, y) => { let l = 1 - .16 * clamp((y - 9.4) / 1.4) - .14 * Math.exp(-y * 1.2);
    for (const [sx, sy] of slits) for (const k of [0, FULL]) if (abs(x - sx - k) < .45 && y < sy - .6) l -= .2 * Math.exp(-(sy - y) * .45); return l + (cloud(x * .5, y * .4) - .55) * .5; };
  b.use(LIME, { tint: '#a08a68', su: 1, sv: 1, l: .62, vary: 0 }).sheet(44, 7, (u, v) => put(u * FULL, lerp(3.2, 11.3, v), 0), { tu: 26, tv: 6 });
  b.sheet(40, 3, (u, v) => put(lerp(XD + .95, XD + FULL - .95, u), lerp(-.3, 3.22, v), 0), { tu: 25, tv: 3 });
  b.sheet(10, 1, (u, v) => { const x = (u - .5) * 1.94; return put(XD + x, v ? 3.26 : abs(x) < .78 ? 2.13 + sqrt(max(0, .608 - x * x)) : -.3, 0); }, { tu: 1.6, tv: 1 });
  masonry(b, put, 0, FULL, -.12, 4.6, { hh: [.3, .5], ww: [.42, .95], d: .06, tints: SAND, holes, stain: streak });
  masonry(b, put, 0, FULL, 4.6, 10.7, { hh: [.4, .6], ww: [.65, 1.3], d: .06, tints: SAND, holes, stain: streak });

  /* moulding, walkway, battlements that time has bitten */
  const ring = (n, y, h, dp, dd, tint, o = {}) => { for (let i = 0; i < n; i++) { if (o.miss && o.miss.includes(i)) continue; const a = (i + .5) / n * TAU, r = rad(y) + dd,
      w = TAU * r / n - (o.gap ?? .02);
    b.use(CUT, { tint: pick(tint) }).at(sin(a) * r, y + jit(.012), cos(a) * r, a + jit(.012)).box(0, 0, 0, w, h * (o.low && o.low.includes(i) ? .5 : 1), dp, { e: .035, j: .008 }).back(); } };
  ring(34, 10.66, .24, .5, -.02, SAND); ring(30, 10.9, .3, .56, .04, ['#dcc298', '#e3cfa9', '#cfb48a']); ring(26, 11.2, .46, .5, -.02, SAND);
  ring(28, 11.66, .62, .5, -.05, SAND, { miss: [1, 3, 5, 7, 9, 11, 13, 15, 16, 17, 19, 21, 23, 25, 27], low: [14, 2] });
  ring(28, 12.26, .5, .47, -.03, SAND, { miss: [1, 2, 3, 5, 7, 8, 9, 11, 13, 14, 15, 16, 17, 19, 20, 21, 23, 25, 27], low: [10, 26] });
  b.use(LIME, { tint: '#b59d78' }).at(0, 11.25, 0).lathe([[4.3, 0], [0, .02]], 20).back();
  // oriel above the door: from here the watchmen threw down stones
  { b.at(sin(A0) * (rad(9.2) - .1), 0, cos(A0) * (rad(9.2) - .1), A0); for (const x of [-.72, 0, .72]) { b.use(CUT).box(x, 8.1, .16, .26, .34, .5, { e: .04 });
    b.box(x, 8.42, .32, .27, .34, .82, { e: .04 });
    } b.box(0, 8.76, .36, 2.05, .2, .92, { e: .03 }); for (let i = 0; i < 4; i++) { const y = 8.96 + i * .36;
      for (const [x, w] of i % 2 ? [[-.68, .62], [0, .7], [.68, .62]] : [[-.5, .98], [.5, .98]]) { b.use(CUT, { tint: pick(SAND) });
        if (i === 1 && x === 0) { b.use({ skin: 'plain', tint: '#1c140e', vary: 0 }).box(0, y, .62, .3, .36, .1); for (const s of [-1, 1]) b.use(CUT).box(s * .25, y, .68, .2, .35, .24, { e: .02 });
        } else b.box(x, y, .66, w - .02, .345, .26, { e: .03, j: .01 }); } for (const s of [-1, 1]) b.use(CUT, { tint: pick(SAND) }).box(s * .9, y, .28, .24, .345, .66, { e: .03, j: .01 });
    } b.use(CUT).box(0, 10.4, .34, 2.1, .16, 1, { e: .03 }); b.back(); }
  // narrow windows
  for (const [x, y] of slits) { const a = x / 5, r = rad(y); b.at(sin(a) * r, y, cos(a) * r, a); b.use({ skin: 'plain', tint: '#17110c', vary: 0 }).box(0, -.42, -.05, .34, .9, .1); b.use(CUT);
    for (const s of [-1, 1]) for (const k of [0, 1]) b.box(s * .29, -.46 + k * .48, .02, .24 + (k ? -.02 : .03), .47, .2, { e: .025 });
    b.box(0, .5, .02, .86, .24, .24, { e: .03 }).box(0, -.68, .05, .84, .2, .28, { e: .03 });
    b.back(); }

  /* doorway */
  const dg = new THREE.Group(); dg.position.set(sin(A0) * 4.86, 0, cos(A0) * 4.86); dg.rotation.y = A0; root.add(dg);
  const loc = (x, y, z) => { const q = V3(x, y, z).applyAxisAngle(V3(0, 1, 0), A0).add(dg.position);
    return [q.x, q.y, q.z]; };
  for (const s of [-1, 1]) { let y = -.05; for (const h of [.48, .34, .52, .36, .5]) { const x0 = XD + s * .735, x1 = XD + s * 1.09, l = min(x0, x1), r = max(x0, x1);
    b.use(CUT, { tint: pick(['#e6d1aa', '#dcc49a', '#ead8b6']) }).face(put, [[l, y + .006], [r, y + .006], [r, y + h - .006], [l, y + h - .006]], .1, { soft: .03, flat: true }); y += h; } }
  for (let i = 0; i < 9; i++) { const a0 = PI * i / 9 + .012, a1 = PI * (i + 1) / 9 - .012, q = (a, r) => [XD + cos(a) * r, 2.13 + sin(a) * r], out = i === 4 ? 1.24 : 1.14;
    b.use(CUT, { tint: pick(['#e6d1aa', '#d9c094', '#ead8b6']) }).face(put, [q(a1, .735), q(a0, .735), q(a0, out), q(a1, out)], i === 4 ? .15 : .1, { soft: .03, flat: true }); }
  const ARCH = [[.735, 0], [.735, 1.1], [.735, 2.13], ...Array.from({ length: 9 }, (_, i) => [cos((i + 1) / 10 * PI) * .735, 2.13 + sin((i + 1) / 10 * PI) * .735]), [-.735, 2.13], [-.735, 1.1],
    [-.735, 0]];
  b.use(CUT, { tint: '#cdb48c', l: .8 }).sheet(ARCH.length - 1, 3, (u, v) => { const p = ARCH[Math.round(u * (ARCH.length - 1))];
    return [...loc(p[0], p[1], lerp(.2, -.8, v)), [1, .8, .5, .22][Math.round(v * 3)]]; }, { tu: 5, tv: .9 });
  b.use({ skin: 'stone', tint: '#6a543c', vary: 0, l: .3 }); const room = [[-.9, -.8], [-1.7, -.85], [-1.7, -2.6], [1.7, -2.6], [1.7, -.85], [.9, -.8]];
  b.sheet(5, 2, (u, v) => { const p = room[Math.round(u * 5)]; return [...loc(p[0], v * 3.1, p[1]), .55]; }, { tu: 5, tv: 2 });
  b.sheet(1, 1, (u, v) => loc(lerp(-1.7, 1.7, u), 3.1, lerp(-.8, -2.6, v)), { flip: true });
  b.also({ l: .7 }).sheet(1, 1, (u, v) => loc(lerp(-1.7, 1.7, u), .015, lerp(.1, -2.6, v)));
  b.use(CUT, { tint: '#d8c096' }); b.at(...loc(0, 0, 0), A0); b.box(0, -.12, .28, 1.9, .17, .5, { e: .035, n: 2, j: .012 }).box(.08, -.14, .66, 2.3, .1, .5, { e: .03, n: 2, j: .012 }); b.back();
  for (let i = 0; i < 12; i++) { const a = A0 + .55 + R() * 5.2, r = 5.35 + R() * 1.1, s = .14 + R() * .22; b.use(LIME, { tint: pick(SAND) }).rock(sin(a) * r, s * .25, cos(a) * r, s * 1.3, s * .8, s);
  }
  // plaque with sun, wave and moon in a frame of cut stone
  const XF = (x, y, d) => put(XP + x, 1.6 + y, d); b.use(CUT, { tint: '#e0c9a0' });
  for (const c of [[[-.52, -.52], [.52, -.52], [.4, -.4], [-.4, -.4]], [[.52, -.52], [.52, .52], [.4, .4], [.4, -.4]], [[.52, .52], [-.52, .52], [-.4, .4], [.4, .4]],
    [[-.52, .52], [-.52, -.52], [-.4, -.4], [-.4, .4]]]) b.face(XF, c, .14, { soft: .022, flat: true });
  const pa = A0 + .38, pr = rad(1.6) + .06; b.use(LIME, { tint: '#d9c09a' }).at(sin(pa) * (pr - .05), 1.2, cos(pa) * (pr - .05), pa).box(0, 0, 0, .82, .8, .1, { e: .02 }).back();
  panel(pic, 'plaque', sin(pa) * (pr + .006), 1.6, cos(pa) * (pr + .006), pa, .78, .78, 1, { skin: 'stone', rough: .92, su: 1, sv: 1, wear: 0 });

  /* wild plants in the joints */
  for (const [x, y, s] of [[XD - 2.4, 3.6, .3], [XD + 3.3, 5.2, .34], [XD - 4.2, 7.4, .3], [XD + 1.5, 10.5, .4], [XD - 1.9, 11.7, .42], [XD + 6, 2.4, .3], [XD - 7, 4.4, .36], [XD + 12, 5.4, .4],
    [XD + 9, 9.6, .36]]) { const p = put(x, y, .1), up = R() > .45;
    bush(t, p[0], p[1] - s * .3, p[2], s * .8, s, 11, { tints: ['#a3ad6a', '#b9bd7c', '#8f9d5c'], skin: up ? 'sprig' : 'petal', size: up ? .9 : .6, sway: .14 }); }

  // an old lantern on an iron arm between door and plaque, so that both can be found and read in the dark
  const g = new Batch(60), XL = XD + 1.36, lp = put(XL, 2.32, .37);
  b.use(IRON).tube([put(XL, 2.98, .02), put(XL, 3.03, .2), put(XL, 2.96, .34), put(XL, 2.82, .37)], .014, { k: 5 }).stick(put(XL, 2.7, .02), put(XL, 2.99, .24), .01, 5);
  lampion(b, g, lp[0], lp[1], lp[2], 1.05);
  glows(root, lp[0], lp[1] + .17, lp[2]);

  /* simple shape for the shadow */
  b.part = SHADE; b.use(LIME, { tint: '#cfb68e' }).lathe([[4.98, -.1], [4.78, 3], [4.42, 9.6], [4.36, 10.7], [4.5, 11], [4.3, 11.6]], 20);
  for (const i of [0, 2, 4, 6, 8, 10, 12, 18, 20, 22, 24, 26]) { const a = (i + .5) / 28 * TAU; b.at(sin(a) * 4.22, 11.6, cos(a) * 4.22, a).box(0, 0, 0, .88, 1.05, .4).back();
  } b.at(sin(A0) * 4.4, 0, cos(A0) * 4.4, A0).box(0, 8.5, .4, 1.9, 1.95, .75).back(); b.part = CORE;
  shade([b, t, pic, g], { cell: .22, soft: [t, pic, g], low: .2, lamps: [[lp[0], lp[1] + .17, lp[2], 1.3]] }); piece(b, M.solid, root, { near: 1e9, far: 75 });
  piece(t, M.thin, root, { shadow: false });
  piece(pic, M.picture, root, { shadow: false }); piece(g, M.glass, root, { shadow: false }).renderOrder = 6;

  /* door, oar: main.js moves and hides them */
  const own = (parent, f) => { const k = new Batch(1500); f(k); shade([k], { cell: .06, ground: null, low: .55 }); const p = piece(k, M.solid, parent); p.raycast = () => {}; return p; };
  const door = new THREE.Group(); door.position.set(-.72, 0, .12); dg.add(door);
  own(door, k => { const Z = -.13, n = 6, top = x => 2.13 + sqrt(max(0, .712 ** 2 - (x - .72) ** 2));
    for (let i = 0; i < n; i++) { const x0 = .008 + i / n * 1.424 + .004, x1 = .008 + (i + 1) / n * 1.424 - .004, c = floor(R() * 4) / 4;
      k.use(WOOD, { tint: pick(['#8b7456', '#98805e', '#7f694d']), wear: 0, rough: .86 }); k.sheet(2, 7,
        (u, v) => { const x = lerp(x0, x1, u), y = lerp(.03 + jit(.006), top(x), v); return [x, y, Z + .035 + jit(.002), (.62 + .38 * min(1, y * 2.2)) * (1 - .25 * clamp((y - 2.3) * 2))]; },
        { tu: .25, tv: 1.9, off: c, back: 0 }); k.sheet(2, 5, (u, v) => { const x = lerp(x0, x1, u); return [x, lerp(.03, top(x), v), Z - .035]; }, { tu: .25, tv: 1.9, off: c, flip: true }); }
    k.use(WOOD, { tint: '#6d5038' }); k.sheet(14, 1, (u, v) => { const a = u * PI; return [.72 + cos(a) * .712, 2.13 + sin(a) * .712, Z + lerp(.035, -.035, v)]; });
    k.board([1.432, .03, Z], [1.432, 2.13, Z], .012, .07);
    for (const y of [.34, 1.9]) k.board([.05, y, Z - .06], [1.38, y, Z - .06], .05, .14, { n: 2 });
    k.use(IRON); for (const y of [.42, 1.22, 2.02]) { k.board([.0, y, Z + .042], [1.12, y, Z + .044], .014, .075, { n: 3, to: .55 });
      k.at(1.2, y, Z + .044, 0, 0, PI / 4).box(0, -.04, 0, .08, .08, .012, { e: .003 }).back();
      k.stick([.0, y - .06, Z + .05], [.0, y + .06, Z + .05], .026, 7); }
    for (let r = 0; r < 7; r++) for (let i = 0; i < n; i++) { const x = .008 + (i + .5) / n * 1.424, y = .2 + r * .37; if (y > top(x) - .1) continue;
      k.use(IRON, { tint: '#5d4f44' }).at(x, y, Z + .036, 0, PI / 2).lathe([[.02, 0], [.014, .012], [0, .015]], 5).back(); }
    k.use(IRON, { tint: '#6a5a4c', rough: .5 }).tube(Array.from({ length: 11 }, (_, i) => [1.2 + sin(i / 10 * TAU) * .085, 1.0 + cos(i / 10 * TAU) * .085, Z + .062 - .012 * cos(i / 10 * TAU)]), .012,
      { k: 5 });
    k.box(1.2, 1.05, Z + .046, .09, .13, .012, { e: .004 }); k.box(1.32, .82, Z + .044, .1, .16, .012, { e: .004 }); });
  touch(door, .71, 1.4, 0, 1.42, 2.8, .32);
  const oar = new THREE.Group(); oar.position.set(.2, .1, -.25); oar.rotation.z = -.15; oar.rotation.x = -.1; dg.add(oar);
  own(oar, k => { k.use(WOOD, { tint: '#d3a870', rough: .6, sv: 1 }).tube(crook([0, -.08, 0], [0, 1.95, 0], 4, .004), .028, { k: 7, cap: 1.2, wrap: 1 });
    k.use(WOOD, { tint: '#d9b27c', rough: .55 }).board([0, 1.9, 0], [0, 2.52, 0], .12, .028, { up: [0, 0, 1], e: .01, n: 2, to: 1.5 });
    k.use(WOOD, { tint: PAINT[0], rough: .5, wear: .3 }).board([0, 2.3, 0], [0, 2.54, 0], .178, .031, { up: [0, 0, 1], e: .01, to: 1.06 });
    k.use(ROPE).tube(Array.from({ length: 25 }, (_, i) => [cos(i / 8 * TAU) * .036, .55 + i * .006, sin(i / 8 * TAU) * .036]), .009, { k: 4 }); });
  touch(oar, 0, 1.25, 0, .5, 2.6, .4);
  const plaque = touch(root, sin(pa) * (pr + .05), 1.6, cos(pa) * (pr + .05), 1, 1, .3); plaque.rotation.y = pa;
  const body = new THREE.Group(); root.add(body); { const c = new THREE.Mesh(new THREE.CylinderGeometry(4.3, 4.75, 13, 16), NONE); c.position.y = 6.4; body.add(c); }
  return { root, body, doorway: dg, door, oar, plaque, doorAngle: A0 };
}

/* ================= the shed on the cliff path, the old post ================= */
// Dry stone walls, a flat roof of juniper logs, reed and clay, as the sheds of the fishermen are built. The sea chest stands in front of the +x side (duo.js puts it there), so this side has the most to see
const DRY = ['#cbb591', '#bda37c', '#d8c4a0', '#a99272', '#c4ad86', '#b3a184', '#dccbab', '#b88f68'];
function makeShed(M) {
  R = seeded(61); const root = new THREE.Group(), b = new Batch(9000), t = new Batch(900), g = new Batch(60);
  const east = (s, y, d) => [2 + d, y, -s], south = (s, y, d) => [s, y, 2 + d], north = (s, y, d) => [-s, y, -2 - d],
    o = { hh: [.13, .27], ww: [.2, .56], d: .07, gap: .006, j: .018, tints: DRY, pen: { ...LIME, vary: .2 } }, damp = (x, y) => .74 + .26 * sstep(0, .7, y) + (cloud(x * .9 + 7, y * .9) - .5) * .4;
  b.use(LIME, { tint: '#8f7a5e', l: .62, vary: 0 }); for (const f of [east, south, north]) b.sheet(1, 1, (u, v) => f(lerp(-1.95, 1.95, u), lerp(-.2, 2.42, v), 0));
  b.sheet(1, 1, (u, v) => [-2, lerp(-.2, 2.42, v), lerp(-1.95, 1.95, u)]);
  masonry(b, east, -1.72, 1.74, -.1, 2.4, { ...o, stain: damp, holes: (y0) => y0 < 1.98 ? [[-1.72, -.7]] : [] });
  masonry(b, south, -1.74, 1.72, -.1, 2.4, { ...o, stain: damp, holes: (y0, y1) => y1 > 1.02 && y0 < 1.68 ? [[-.42, .3]] : [] });
  masonry(b, north, -1.74, 1.9, -.1, 2.4, { ...o, ww: [.3, .8], hh: [.2, .36], stain: damp });
  // big stones hold the corners
  for (const [x, z] of [[1, 1], [1, -1]]) { let y = -.08; for (let i = 0; y < 2.3; i++) { const h = min(.24 + R() * .1, 2.42 - y), w = .3 + R() * .06, l = .42 + R() * .14, a = i % 2;
    b.use(LIME, { tint: pick(DRY), l: damp(x * 2, y + .1) }).box(x * (2.04 - (a ? l : w) / 2), y, z * (2.04 - (a ? w : l) / 2), a ? l : w, h - .015, a ? w : l, { e: .04, j: .012 }); y += h; } }

  /* roof */
  for (let i = 0; i < 6; i++) { const z = -1.7 + i * .68 + jit(.06), r = .07 + R() * .02;
    b.use(BARK, { tint: '#b19a7c' }).tube([[-1.9, 2.44, z], [.4, 2.45 + jit(.02), z + jit(.04)], [2.38 + R() * .14, 2.43, z + jit(.05)]], r, { k: 7, cap: 1.7, knob: .06 }); }
  b.use({ skin: 'straw', tint: '#8f7040', rough: 1, su: 1, sv: 1 }).box(.04, 2.52, 0, 4.9, .05, 4.72, { e: .015, n: 1 });
  const edge = (u, v) => { const x = lerp(-2.42, 2.5, u), z = lerp(-2.38, 2.38, v), e = min(u, 1 - u, v, 1 - v), n = cloud(x * 1.7 + 3, z * 1.7), k = sstep(0, .12, e);
    return [x + (n - .5) * .16 * (1 - k), 2.565 + (e > 0 ? .16 + .1 * n + .07 * k : 0), z + (cloud(z * 1.9, x * 1.9 + 8) - .5) * .24 * (1 - k), .78 + .3 * n]; };
  const V = [0, .035, .16, .33, .5, .67, .84, .965, 1];
  b.use({ skin: 'stone', tint: '#b38f68', rough: 1, su: .4, sv: .4, vary: 0 }).sheet(8, 8, (u, v) => edge(V[Math.round(u * 8)], V[Math.round(v * 8)]), { flip: true, tu: 2.4, tv: 2.4 });
  for (let i = 0; i < 9; i++) { const x = -1.9 + R() * 4.1, z = (R() < .5 ? -1 : 1) * (1.2 + R() * 1.05);
    bush(t, x, 2.74, z, .13 + R() * .08, .2 + R() * .1, 8, { tints: ['#d6c67c', '#bfbd70', '#aab46a'], skin: 'sprig', size: .8, long: 1.5, sway: .3 }); }

  /* door, half in the shade of a small roof of reed */
  const DZ = [.72, 1.64], zd = (DZ[0] + DZ[1]) / 2; b.use(DARK, { tint: '#6d543c' }).box(1.96, 1.9, zd, .3, .17, 1.24, { e: .03, n: 2, j: .012 });
  for (const z of [DZ[0] + .03, DZ[1] - .03]) b.board([2.0, 0, z], [2.0, 1.92, z], .14, .09, { n: 2 });
  b.use({ skin: 'plain', tint: '#1d1610', vary: 0, l: .5 }).box(1.9, 0, zd, .04, 1.9, .9); b.use(WOOD, { tint: '#6fa3ac', wear: .46, rough: .7 });
  for (let i = 0; i < 5; i++) { const z = DZ[0] + .1 + (i + .5) * .144;
    b.board([1.985, .05 + R() * .03, z], [1.985, 1.86, z], .034, .138, { e: .006, n: 1, j: .003 }); } for (const y of [.36, 1.52]) b.board([2.014, y, DZ[0] + .11], [2.014, y, DZ[1] - .11], .028,
    .13, { e: .008 });
  b.board([2.014, .46, DZ[0] + .16], [2.014, 1.42, DZ[1] - .18], .026, .1, { e: .008, up: [1, 0, 0] });
  b.use(IRON); for (const y of [.36, 1.52]) b.board([2.034, y, DZ[1] - .06], [2.034, y, DZ[1] - .44], .01, .05, { e: .003, to: .5 }); b.box(2.03, .94, DZ[0] + .17, .02, .15, .07, { e: .004 });
  b.tube(Array.from({ length: 9 }, (_, i) => [2.05 + sin(i / 8 * PI) * .025, .93 + cos(i / 8 * TAU) * .035, DZ[0] + .17 + sin(i / 8 * TAU) * .035]), .008, { k: 4 });
  b.use(LIME, { tint: '#c9b591' }).box(2.12, -.06, zd, .5, .12, 1.15, { e: .04, n: 2, j: .012 });
  b.use(BARK, { tint: '#a78f70' }); for (const z of [.52, 1.86]) { b.tube([[2.0, 1.72, z], [2.72, 2.1, z]], .03, { k: 6, cap: 1.4 });
    b.tube([[1.95, 2.24, z], [2.86, 2.1, z]], .032, { k: 6, cap: 1.5 });
  } b.tube(crook([2.74, 2.17, .3], [2.74, 2.16, 2.06], 3, .012), .03, { k: 6, cap: 1.5 });
  b.use(REED, { tint: '#d3ae6b', su: .9, sv: .9 }).sheet(5, 2, (u, v) => [lerp(1.98, 3.02, 1 - v), lerp(2.31, 2.145, 1 - v) - .025 * sin(u * 9), lerp(.34, 2.04, u), 1 - .3 * v],
    { back: .03, tu: 1.7, tv: 1 });
  for (let i = 0; i < 4; i++) { const z = .34 + i * .425;
    t.use({ skin: 'fringe', tint: '#c9a35e', rough: .9, sway: .12, phase: R(), vary: .1 }).card([3.0, 1.93, z + .46], [0, 0, -.5], [.03, .26, 0], [.9, .4, 0],
      { uv: [i * .25, .3, i * .25 + .45, 1], hang: true, lo: .7 }); }
  // lantern beside the door
  b.use(IRON).tube([[2.74, 2.14, .46], [2.74, 2.02, .46]], .006, { k: 4 }); lampion(b, g, 2.74, 1.535, .46, 1);

  /* net, oars, floats, ropes, pots for lobsters */
  b.use(DARK); for (const z of [-1.02, -.26, .5]) b.stick([1.98, 2.02, z], [2.17, 2.07, z], .018, 5);
  const net = (u, v) => { const z = lerp(-1.06, .54, u), s = abs(sin(u * TAU)), k = u * 2 % 1;
    return [2.12 + .05 * sin(u * 34) * v + .1 * sin(v * 3) * (.5 + .5 * s), 2.03 - .13 * (4 * k * (1 - k)) - v * (.86 + .22 * sin(u * 7 + 1) + .1 * s), z, .82 + .3 * abs(sin(u * 17 + .6))]; };
  t.use({ skin: 'net', tint: '#c3c6a8', rough: .95, vary: 0, sway: .04, phase: .3 }).sheet(22, 5, net, { tu: 5, tv: 3.2, flip: true });
  t.also({ tint: '#c9bd98' }).sheet(16, 4, (u, v) => { const p = net(.12 + u * .7, v * .72); return [p[0] + .035 + .02 * sin(u * 21), p[1] + .02, p[2] + .05]; },
    { tu: 3.3, tv: 2.1, flip: true, off: .33 });
  rope(b, Array.from({ length: 13 }, (_, i) => { const p = net(i / 12, 0); return [p[0] + .02, p[1], p[2]]; }), .014); for (let i = 0; i < 11; i++) { const p = net((i + .5) / 11, 0);
    b.use({ skin: 'plain', tint: pick(['#c98d55', '#d8a066', '#b87c48']), rough: .8 }).ball(p[0] + .035, p[1] - .02, p[2], .045, 6, .8); }
  for (const [x0, z0, z1, c] of [[2.62, -1.16, -1.42, PAINT[3]], [2.5, -1.5, -1.24, '#e3d6b8']]) { b.use(WOOD, { tint: '#c9a372', rough: .7 }).tube([[x0, 0, z0], [2.13, 1.78, lerp(z0, z1, .75)]],
    .027, { k: 6, wrap: 1, cap: 1.3 });
    const a = [2.14, 1.74, lerp(z0, z1, .735)], e = [2.02 + .04, 2.36, z1]; b.use(WOOD, { tint: c, wear: .3, rough: .6 }).board(a, e, .15, .026, { up: [1, .3, 0], e: .01, to: 1.12, n: 2 }); }
  for (const [y, c, dz] of [[1.5, '#d0674a', 0], [1.3, '#e9e0cb', .09], [1.4, '#5e86ab', -.11]]) { b.at(2.17, y, -1.8 + dz, R() * 6, 0,
    dz).use({ skin: 'plain', tint: c, rough: .5, wear: .3 }).lathe([[.02, -.14], [.055, -.1], [.066, -.03]], 8);
    b.also({ tint: c === '#e9e0cb' ? '#d0674a' : '#efe6d2' }).lathe([[.067, -.03], [.067, .035]], 8); b.also({ tint: c }).lathe([[.066, .035], [.052, .1], [.02, .14]], 8).back();
    rope(b, [[2.17, y + .12, -1.8 + dz], [2.12, 1.86, -1.8]], .008, { k: 4 }); } b.use(DARK).stick([1.98, 1.84, -1.8], [2.16, 1.9, -1.8], .018, 5);
  const pot = (x, y, z, ry, rx) => { b.at(x, y, z, ry, rx).use(WICKER, { tint: pick(['#a9804e', '#bb9259']), su: 2.6, sv: 2.6 }).lathe([[.25, 0], [.28, .1], [.265, .26], [.17, .4], [.1, .45],
    [.115, .5]], 10, { wob: .02 });
    b.lathe([[.105, .5], [.08, .44], [0, .4]], 10, { l: .3 }); b.use(WICKER, { tint: '#8d6a40' });
    for (const [r, h] of [[.262, .015], [.285, .13], [.116, .5]]) b.tube(Array.from({ length: 11 }, (_, i) => [cos(i / 10 * TAU) * r, h, sin(i / 10 * TAU) * r]), .013, { k: 4 }); b.back(); };
  pot(2.4, 0, -2.0, 1, 0); pot(2.36, .47, -2.02, 2, .06); pot(2.86, .27, -1.72, .5, PI / 2); coil(b, 2.55, .02, -2.62, .2, 4, .02);

  /* the side that looks to the sea: window with its shutter, anchor, firewood */
  b.use({ skin: 'plain', tint: '#1a130e', vary: 0, l: .5 }).box(-.06, 1.02, 1.97, .7, .64, .05); b.use(DARK, { tint: '#735a42' }).box(-.06, 1.66, 2.0, .94, .13, .24, { e: .025, j: .01 });
  b.use(LIME, { tint: '#d3bf9b' }).box(-.06, .93, 2.04, .92, .1, .26, { e: .03 }); b.use(DARK); for (const x of [-.4, .28]) b.board([x, 1.02, 2.0], [x, 1.67, 2.0], .07, .1, { e: .01 });
  b.board([-.06, 1.02, 2.01], [-.06, 1.67, 2.01], .035, .035, { e: .006 });
  b.at(.32, 1.03, 2.07, -.5).use(WOOD, { tint: '#6fa3ac', wear: .5, rough: .7 }); for (let i = 0; i < 3; i++) b.board([.08 + i * .125, 0, 0], [.08 + i * .125, .62, 0], .12, .025, { e: .005 });
  for (const y of [.12, .5]) b.board([.02, y, .02], [.38, y, .02], .02, .07, { e: .005 }); b.back();
  b.use(RUST, { tint: '#7d5138' }); const an = [1.28, .1, 2.62], tp = [1.12, 1.2, 2.16]; b.tube([an, tp], .03, { k: 6, cap: 1 });
  b.tube(Array.from({ length: 9 }, (_, i) => { const a = (i / 8 - .5) * 2.1; return [an[0] + sin(a) * .42, an[1] + (1 - cos(a)) * .4, an[2] - (1 - cos(a)) * .17]; }), q => .036 - .03 * abs(q - .5),
    { k: 6 });
  for (const s of [-1, 1]) b.board([an[0] + s * .27, an[1] + .1, an[2] - .03], [an[0] + s * .385, an[1] + .24, an[2] - .09], .14, .02, { up: [0, -.4, 1], to: .25, e: .004 });
  b.use(DARK).tube([[tp[0] - .36, tp[1] - .12, tp[2] + .03], [tp[0] + .36, tp[1] - .1, tp[2] + .06]], .035, { k: 6, cap: 1.2 });
  b.use(RUST).tube(Array.from({ length: 10 }, (_, i) => [tp[0] + cos(i / 9 * TAU) * .07, tp[1] + .07 + sin(i / 9 * TAU) * .07, tp[2]]), .012, { k: 4 });
  rope(b, [[tp[0], tp[1] + .12, tp[2]], [1.0, .62, 2.36], [.72, .1, 2.6], [.44, .03, 2.7], [.36, .03, 2.52]], .018);
  for (let r = 0, y = .075; r < 4; r++, y += .125) for (let i = 0; i < 6 - r; i++) { const x = -1.62 + r * .075 + i * .152 + jit(.01), q = .062 + R() * .016;
    b.use(BARK, { tint: pick(['#a48a6c', '#8f7355', '#b59d7e']) }).tube([[x, y, 2.05], [x + jit(.02), y + jit(.01), 2.5 + R() * .08]], q, { k: 6, cap: 1.75 }); }
  barrel(b, .1, 0, 2.38, .27, .72, { tint: '#8e6f4e' }); b.part = FINE;
  for (let i = 0; i < 9; i++) { const a = R() * TAU, s = .06 + R() * .1, q = [[2.5 + R() * .9, 2.2 + R() * .9], [2.3 + R() * .5, -2.6 - R() * .7], [-1.5 + R() * 3, 2.75 + R() * .4]][i % 3];
    b.use(LIME, { tint: pick(DRY) }).rock(q[0], s * .3, q[1], s * 1.3, s * .8, s, { n: 2 }); } b.part = CORE;

  b.part = SHADE; b.use(LIME); b.box(0, 0, 0, 4.05, 2.45, 4.05); b.box(.04, 2.5, 0, 4.9, .22, 4.76); b.box(2.5, 2.13, 1.19, 1, .1, 1.7); b.part = CORE;
  shade([b, t, g], { cell: .14, soft: [t, g], lift: .5, lamps: [[2.74, 1.69, .46, 1.05]] }); piece(b, M.solid, root, { near: 26, far: 60 }); piece(t, M.thin, root, { shadow: false });
  piece(g, M.glass, root, { shadow: false }).renderOrder = 6; glows(root, 2.74, 1.69, .46); return root;
}

// the old post: an open chain hangs from its ring (duo.js), the board with the name of the dog, his bowl
function makePost(M) {
  R = seeded(68); const root = new THREE.Group(), b = new Batch(1200), pic = new Batch(40), X0 = -116.5, Z0 = 22.5, land = (x, z) => H(X0 + x, Z0 + z) - H(X0, Z0);
  b.use(BARK, { tint: '#b7a184', su: 1.4 }).tube([[0, -.2, 0], [.004, .1, .002], [.012, .4, -.006], [.006, .75, .004], [-.012, 1.0, 0], [-.02, 1.16, .006]],
    q => .098 + .05 * Math.exp(-q * 9) - .012 * q, { k: 9, knob: .07, cap: 1.25 });
  b.tube([[.03, .82, -.05], [.12, .93, -.13], [.17, 1.01, -.16]], q => .036 - .012 * q, { k: 6, cap: 1.6 });
  b.use(IRON).tube([[.04, .66, .06], [.086, .664, .1], [.092, .62, .112], [.05, .6, .07]], .011, { k: 5 });
  b.tube(Array.from({ length: 11 }, (_, i) => [.09 + sin(i / 10 * TAU) * .026, .628 + cos(i / 10 * TAU) * .036, .112 + sin(i / 10 * TAU) * .03]), .0085, { k: 5 });
  lashing(b, 0, .955, 0, .097, 3, .011);
  b.at(0, .85, .112, 0, 0, -.045).use(WOOD, { tint: '#a98459', rough: .8 }); for (const y of [-.055, .057]) b.board([-.275 + jit(.012), y, 0], [.275 + jit(.012), y, 0], .108, .024,
    { up: [0, 0, 1], e: .007, n: 2, j: .003 });
  b.use(IRON); for (const [x, y] of [[-.02, .075], [.024, -.075]]) b.at(x, y, .013, 0, PI / 2).lathe([[.011, 0], [.008, .007], [0, .009]], 6).back(); b.back();
  panel(pic, 'happySign', 0, .85, .1255, 0, .5, .2, 1, { skin: 'plank', rough: .8, tint: '#ffffff' }, { nu: 2, rz: -.045 });
  const h = land(.7, .4); b.at(.7, h, .4, .6).use(TIN, { tint: '#9aa3a6', rough: .42 }).lathe([[.15, 0], [.165, .012], [.135, .085], [.15, .094]], 14);
  b.lathe([[.148, .095], [.13, .09], [.105, .03], [0, .025]], 14, { l: .8 });
  b.use({ skin: 'plain', tint: '#5c7274', rough: .12, vary: 0, su: .4, sv: .4 }).lathe([[.123, .066], [0, .067]], 14).back();
  for (const [x, z, s] of [[.17, .1, .1], [-.16, .12, .12], [.05, -.19, .13], [-.12, -.14, .09], [.19, -.1, .07]]) b.use(LIME, { tint: pick(DRY) }).rock(x, land(x, z) + s * .2, z, s, s * .7, s * .9,
    { n: 2 });
  shade([b, pic], { cell: .07, ground: land, soft: [pic], low: .3 }); piece(b, M.solid, root); piece(pic, M.picture, root, { shadow: false }); touch(root, 0, .62, 0, .7, 1.24, .4); return root;
}

/* ================= the old quarry in the sea, the painter's place ================= */
// A tongue of sandstone runs from the cliff into the water. Stonemasons have cut it into steps, square rooms and gates. The low sun stands behind it and shines through the gates
const SANDS = ['#e6c898', '#dfbf8c', '#ead09f', '#dab985', '#e2c391', '#dcbd8e'], MARES = { ...CUT, keep: .64 };      // the sandstone of the island is as warm as the terraces on the land
function makeQuarry(M, x, z, turn) {
  R = seeded(71); const root = new THREE.Group(), b = new Batch(12000), t = new Batch(700), A = turn + .42, ca = cos(A), sa = sin(A),
    land = (lx, lz) => H(x + lx * ca + lz * sa, z - lx * sa + lz * ca); root.position.set(x, 0, z);
  root.rotation.y = A;
  const C = .55, wet = y => y < .3, tint = y => wet(y) ? pick(['#8a7a56', '#7c7350', '#958260']) : pick(SANDS),
    O = { hh: [C, C], ww: [1.3, 3.4], d: .03, gap: -.012, j: .01, edge: .74, soft: .03, tints: tint, pen: { ...MARES, vary: .1 },
    stain: (s, y) => (wet(y) ? .7 : 1) + (cloud(s * .35 + 3, y * .5) - .5) * .5 };
  const front = f => (s, y, d) => [s, y, f + d], right = e => (s, y, d) => [e + d, y, -s], left = e => (s, y, d) => [e - d, y, s],
    block = (x0, x1, y0, y1, z0, z1, o = {}) => b.use(MARES, { tint: o.tint || pick(SANDS), vary: .08 }).box((x0 + x1) / 2, y0, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0, { e: o.e ?? .05, n: 1, j: .012 });
  // the masses from the cliff outwards: from x, to x, height, front, back
  const MASS = [[-17, -12, 16, 1.5, -5], [-12, -7.2, 13, .5, -4], [-7.2, 3.4, 11, 0, -1.5], [3.4, 6.4, 7, .4, -2], [6.4, 8.6, 4, .9, -1.8],
    [8.6, 10.4, 2, .3, -1.6]].map(([a, c, n, f, g]) => [a, c, n * C, f, g]);
  const gates = [[-6.2, -3.9], [-2.8, -.5], [.6, 2.6]], G0 = C, G1 = 6 * C, rooms = [[-11, -8.9, 4, 8, 1.6], [-15.6, -13.6, 5, 9, 1.4], [-10.6, -9.2, 9, 11, .9], [4.2, 5.5, 2, 5, .9]],
    slots = [[-5.6, -4.6, 7, 9], [-2.1, -1.1, 7, 9], [1.1, 2.1, 7, 9]];
  MASS.forEach(([x0, x1, y1, f, g], i) => {
    const holes = (a, c) => [...(i === 2 && a > G0 - .1 && c < G1 + .1 ? gates : []),
      ...(i === 2 ? slots : rooms).filter(q => q[0] >= x0 && q[1] <= x1 && a > q[2] * C - .1 && c < q[3] * C + .1).map(q => [q[0], q[1]])].sort((p, q) => p[0] - q[0]);
    masonry(b, front(f), x0, x1, -2 * C, y1, { ...O, holes }); const nx = MASS[i + 1], pv = MASS[i - 1]; if (nx) { if (nx[2] < y1) masonry(b, right(x1), -f, -g, max(-2 * C, nx[2]), y1, O);
      if (nx[3] < f) masonry(b, right(x1), -f, -nx[3], -2 * C, nx[2], O); } else masonry(b, right(x1), -f, -g, -2 * C, y1, O); if (pv && pv[3] < f) masonry(b, left(x0), pv[3], f, -2 * C, y1, O);
    const top = (u, v) => { const X = lerp(x0, x1, u), Z = lerp(g, f, v); return [X, y1 + .012 + (cloud(X * .8, Z * .8 + 5) - .5) * (i < 2 ? .5 : .06) * min(1, (1 - v) * 3), Z,
      .95 + (cloud(X * 1.3 + 9, Z * 1.3) - .5) * .4]; };
    b.use(MARES, { tint: '#e3c797', vary: 0 }).sheet(i < 2 ? 5 : 3, 3, top, { flip: true, tu: (x1 - x0) * .6, tv: (f - g) * .6 });
    b.use(MARES, { tint: '#c9a878', vary: 0 }).sheet(1, 1, (u, v) => [lerp(x1, x0, u), lerp(-1.1, y1, v), g], { tu: 4, tv: 4 });
    // the masses are not equally deep: the sides that stand out at the back, or one could look through the wall from the sea
    for (const [n, x, z0, z1] of [[nx, x1, nx && nx[4], g], [pv, x0, g, pv && pv[4]]]) if (n && n[4] > g) b.sheet(1, 1, (u, v) => [x, lerp(-1.1, min(y1, n[2]), v), lerp(z0, z1, u)], { tu: n[4] - g, tv: 4 }); });
  // rooms cut into the rock: side walls, floor, ceiling, back
  const inside = (x0, x1, y0, y1, f, g, open) => { const S = (n, F, w, h, li) => b.use(MARES, { tint: pick(SANDS), vary: .05, l: li }).sheet(n, 1, F, { tu: w * .8, tv: h * .8 }), w = f - g, h = y1 - y0;
    S(2, (u, v) => [x0, lerp(y0, y1, v), lerp(f, g, u)], w, h, .92); S(2, (u, v) => [x1, lerp(y0, y1, v), lerp(g, f, u)], w, h, .92);
    S(2, (u, v) => [lerp(x0, x1, u), y1, lerp(f, g, v)], x1 - x0, w, .8);
    S(2, (u, v) => [lerp(x0, x1, u), y0, lerp(f, g, v)], x1 - x0, w, 1.02); if (!open) S(2, (u, v) => [lerp(x0, x1, u), lerp(y0, y1, v), g], x1 - x0, h, .62); };
  for (const [a, c] of gates) { inside(a, c, G0, G1, 0, -1.5, true); block(a - .06, c + .06, G0 - .12, G0 + .02, -1.6, .16, { e: .03 }); } for (const [a, c, p, q] of slots) inside(a, c, p * C, q * C,
    0, -1.5, true);
  rooms.forEach(([a, c, p, q, w]) => { const f = MASS.find(m => a >= m[0] && c <= m[1])[3]; inside(a, c, p * C, q * C, f, f - w); });
  /* steps and basins at the foot, blocks that were never fetched */
  const basin = (x0, x1, z0, z1, y, wall) => { masonry(b, front(z1), x0, x1, -C, y, O); masonry(b, right(x1), -z1, -z0, -C, y, O); masonry(b, left(x0), z0, z1, -C, y, O);
    const p = [x0 + wall, x1 - wall * 1.3, z0 + wall, z1 - wall], T = (a, c, d, e) => b.use(MARES, { tint: '#e6cd9f', vary: .04 }).sheet(1, 1, (u, v) => [lerp(a, c, u), y + .01, lerp(e, d, v)],
      { tu: (c - a) * .8, tv: (e - d) * .8 });
    T(x0, x1, z0, p[2]); T(x0, x1, p[3], z1); T(x0, p[0], p[2], p[3]); T(p[1], x1, p[2], p[3]); const d = y - .28; b.use(MARES, { tint: '#b9a574', l: .8 });
    b.sheet(1, 1, (u, v) => [lerp(p[0], p[1], u), lerp(d, y, v), p[2]]);
    b.sheet(1, 1, (u, v) => [p[0], lerp(d, y, v), lerp(p[3], p[2], u)]); b.sheet(1, 1, (u, v) => [p[1], lerp(d, y, v), lerp(p[2], p[3], u)]);
    b.also({ tint: '#7fa79a' }).sheet(1, 1, (u, v) => [lerp(p[0], p[1], u), d, lerp(p[3], p[2], v)]); return [(p[0] + p[1]) / 2, y - .1, (p[2] + p[3]) / 2, p[1] - p[0], p[3] - p[2]]; };
  const pools = [basin(3.0, 7.6, .4, 3.7, .32, .5), basin(-11.6, -7.0, .5, 4.6, .87, .55)]; masonry(b, front(6.2), -14.5, -9.4, -C, .4, O); masonry(b, right(-9.4), -6.2, -4.4, -C, .4, O);
  b.use(MARES, { tint: '#e3c797' }).sheet(3, 2, (u, v) => [lerp(-14.5, -9.4, u), .41, lerp(6.2, 4.4, v)], { tu: 4, tv: 1.5 });
  for (const [X, Y, Z, w, h, d, r] of [[8.9, -.45, 2.6, 1.3, .75, .8, .3], [10.4, -.5, 1.2, 1.1, .85, .9, -.5], [6.7, .32, 1.1, .9, .5, .6, .1], [-5.6, -.7, 3.4, 1.4, .8, .85, .5],
    [-1.6, -.75, 2.6, 1.2, .72, .8, -.24], [-1.0, -.1, 2.75, 1.05, .6, .7, .3], [-12.8, .41, 5.3, 1.1, .56, .7, .16], [-11.5, .41, 5.4, 1.1, .56, .7, -.1], [-12.2, .97, 5.35, 1.1, .56, .7, .4],
    [2.1, G0, -.6, .7, .55, .6, .4]]) b.use(MARES, { tint: Y < -.2 ? '#cdb184' : pick(SANDS) }).at(X, Y, Z, r).box(0, 0, 0, w, h, d, { e: .05, j: .02 }).back();
  // one pillar was left standing when everything around it had been taken away: thin where the waves work on it, a groove for every layer that was cut, a corner of the top broken off
  { const P = [[-1, 1.34, 1.3], [-.1, 1.2, 1.16], [.2, .98, .95], [.5, .97, .93], [.8, 1.1, 1.05], [.99, 1.12, 1.07], [1.01, 1.08, 1.03], [1.05, 1.13, 1.08], [1.48, 1.12, 1.06], [1.5, 1.07, 1.02], [1.54, 1.12, 1.07], [1.93, 1.09, 1.03], [1.97, 1.0, .94]], N = 14;
    const at = (q, k) => { const [y, w, d] = P[k], t = q * TAU, cx = cos(t), cz = sin(t), r = 1 / max(abs(cx), abs(cz)), e = 1 - .1 * (r - 1) / .414, n = 1 + (cloud(cx * 2.1 + 7, y * 2.3 + cz * 1.7) - .5) * .1, X = cx * r * e * w / 2 * n, Z = cz * r * e * d / 2 * n;
      return [X, y - (k > 9 ? .3 * max(0, X + Z - .55) * (k - 9) : 0) + (cloud(X * 2 + 3, Z * 2) - .5) * .04, Z]; };
    b.at(12.6, 0, -.4, .2, .02, -.03); for (let k = 0; k < P.length - 1; k++) b.use(MARES, { tint: P[k][0] < .1 ? '#8a7a56' : P[k][0] < .4 ? '#b39a6c' : SANDS[k % 6], vary: .06, l: k === 5 || k === 8 ? .72 : 1 }).sheet(N * 2, 1, (u, v) => at(1 - u, k + v), { tu: 4, tv: (P[k + 1][0] - P[k][0]) * .9 });
    b.use(MARES, { tint: SANDS[2] }).sheet(N * 2, 1, (u, v) => { const p = at(1 - u, P.length - 1); return [p[0] * (1 - v), p[1] + (v ? .015 : 0), p[2] * (1 - v)]; }, { tu: 2, tv: .5 }).back(); }
  // a row of holes for the wedges and a rusty pick that was left there
  for (let i = 0; i < 9; i++) b.use({ skin: 'plain', tint: '#3a2b1d', vary: 0, l: .8 }).box(-14 + i * .42, .405, 4.72, .16, .012, .07, { e: .004 });
  b.use(WOOD, { tint: '#a98a66' }).tube([[-9.9, .41, 5.9], [-9.72, 1.1, 5.0]], .022, { k: 5, cap: 1.2 });
  b.use(RUST).tube([[-10.12, 1.02, 4.95], [-9.73, 1.13, 4.98], [-9.34, 1.0, 4.93]], q => .034 - .044 * abs(q - .5), { k: 5 });
  /* the old derrick: two juniper poles, a rope, a block that still hangs */
  b.use(BARK, { tint: '#8c745a' }); const D = [4.6, 7 * C, -.7], T = [6.3, 9.0, 1.5]; b.tube(crook([D[0] - .5, D[1], D[2] - .8], T, 4, .03), q => .1 - .035 * q, { k: 7, cap: 1.3 });
  b.tube(crook([D[0] + 1.5, D[1], D[2] - 1], T, 4, .03), q => .095 - .035 * q, { k: 7, cap: 1.3 }); b.tube([[D[0] - .2, 5.0, -.86], [D[0] + 1.25, 5.05, -.96]], .05, { k: 6, cap: 1.3 });
  lashing(b, T[0], T[1] - .22, T[2] - .05, .1, 5, .02); rope(b, [T, [6.3, 6.2, 1.55], [6.3, 3.5, 1.55]], .022, { k: 4 });
  rope(b, crook([T[0], T[1] - .05, T[2]], [-.6 + D[0], D[1] + .02, -1.7], 5, 0, .5), .018, { k: 4 });
  rope(b, crook(T, [6.6, 7 * C - 1.6, -1.9], 3, 0, .1), .018, { k: 4 }); b.use(MARES, { tint: '#ecd6ac' }).at(6.3, 2.55, 1.55, .5, .03, .05).box(0, 0, 0, .95, .55, .62, { e: .035 });
  rope(b, [[0, 1.0, 0], [-.3, .56, .1], [-.49, .2, .1], [-.3, -.02, .1], [.3, -.02, .1], [.49, .2, .1], [.3, .56, .1], [0, 1.0, 0]], .018, { k: 4 }); b.back();
  /* natural rock and bushes on the crown */
  for (let i = 0; i < 9; i++) { const u = R(), X = lerp(-16.4, -7.6, u), Y = X < -12 ? 16 * C : 13 * C, s = .5 + R() * .7;
    b.use(LIME, { tint: pick(['#cdb188', '#bb9d76', '#d6bd94']) }).rock(X, Y + s * .16, X < -12 ? -4 + R() * 4.4 : -3.4 + R() * 3, s * 1.4, s * .7, s, { n: 2 }); }
  for (const [X, Y, Z, s] of [[-14.6, 16 * C, .6, .7], [-13, 16 * C, -1.6, .8], [-10.8, 13 * C, -.4, .55], [-7.9, 13 * C, -2, .7], [-9.6, 13 * C, -1.2, .6], [-3.4, 11 * C, -.8, .4],
    [2.4, 11 * C, -.5, .34], [-7.2, 7.2, .4, .3], [3.5, 3.9, .5, .26], [-12.1, 5.2, 1.0, .3]]) bush(t, X, Y - .05, Z, s, s * 1.2, 13,
    { tints: ['#7f8f52', '#93a060', '#6d7f49', '#a8a868'], skin: R() > .4 ? 'petal' : 'sprig', size: .75, sway: .16 });

  b.part = SHADE; b.use(LIME); MASS.forEach(([x0, x1, y1, f, g], i) => { if (i !== 2) b.box((x0 + x1) / 2, -.5, (f + g) / 2, x1 - x0, y1 + .5, f - g - .1); }); { const [x0, x1, y1] = MASS[2];
    b.box((x0 + x1) / 2, G1, -.75, x1 - x0, 7 * C - G1, 1.4); b.box((x0 + x1) / 2, 9 * C, -.75, x1 - x0, y1 - 9 * C, 1.4); const cols = (list, y0, h) => { let a = x0;
      for (const [p, q] of [...list, [x1]]) { b.box((a + p) / 2, y0, -.75, p - a, h, 1.4); a = q; } }; cols(gates, -.5, G1 + .5); cols(slots, 7 * C, 2 * C); } b.part = CORE;
  shade([b, t], { cell: .36, ground: (lx, lz) => max(-.2, land(lx, lz)), soft: [t], lift: .4, low: .2 }); const wall = piece(b, M.solid, root, { near: 1e9, far: 120 });
  piece(t, M.thin, root, { shadow: false });
  still(root, pools); beams(root, [...gates.map(([a, c]) => [a, c, G0, G1]), ...slots.map(([a, c, p, q]) => [a, c, p * C, q * C])], -1.5, A); return { root, wall };
}
// light that falls through the gates towards the land: only while the sun is out
function beams(root, list, z0, turn) {
  const P = [], C = [], I = []; for (const [x0, x1, y0, y1] of list) for (let i = 0; i < 4; i++) { const k = P.length / 3, x = lerp(x0, x1, (i + .5) / 4), w = (x1 - x0) * .32;
    for (const [a, c] of [[0, 0], [1, 0], [1, 1], [0, 1]]) { P.push(x, c ? y1 : y0, z0); C.push(a, c, i / 4 + x * .13, w); } I.push(k, k + 1, k + 2, k, k + 2, k + 3); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('aRay', new THREE.Float32BufferAttribute(C, 4)); g.setIndex(I);
  g.computeBoundingSphere();
  g.boundingSphere.radius += 10;
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, fog: true, defines: { ENV_GLOW: '' }, uniforms: envUniforms({}),
    vertexShader: `
#include <common>
#include <fog_pars_vertex>
attribute vec4 aRay; varying vec3 vR; varying float vN;
void main() {   // each ray is a band that starts in the gate and follows the direction of the light
  vec3 p = ( modelMatrix * vec4( position, 1. ) ).xyz; float l = 9.; p -= E_SUNDIR * l * aRay.x; vN = fract( aRay.z * 1.7 );
  vec4 mvPosition = viewMatrix * vec4( p, 1. ); gl_Position = projectionMatrix * mvPosition; vR = vec3( aRay.xy, p.y );
  #include <fog_vertex>
}`, fragmentShader: `
#include <common>
#include <fog_pars_fragment>
varying vec3 vR; varying float vN;
void main() {
  float n = texture2D( uNoise, vec2( vR.x * .22 - E_TIME * .004, vR.y * .3 + vN ) ).r, a = smoothstep( 0., .06, vR.x ) * ( 1. - vR.x ) * ( 1. - vR.x ) * smoothstep( 0., .22, vR.y ) * smoothstep( 1., .78, vR.y ) * ( .35 + 1.1 * n ) * smoothstep( -.05, .5, vR.z );
  gl_FragColor = vec4( E_SUNCOL * E_SUNVIS * a * .11, 1. );
  #include <fog_fragment>
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}` }); const s = new THREE.Mesh(g, m); s.renderOrder = 11; s.raycast = () => {}; root.add(s); return s;
}

/* ================= the painter's easel ================= */
// main.js turns the whole thing; inside it is turned again, so that the picture looks at the painter and at whoever comes along the shore
function makeEasel(M) {
  R = seeded(83); const root = new THREE.Group(), b = new Batch(3200), t = new Batch(200), lit = new Batch(80), pic = new Batch(60), T = -2.33, g = new THREE.Group(); g.rotation.y = T; root.add(g);
  const X0 = -268.4, Z0 = -2.88, a = 2.9 + T, land = (x, z) => H(X0 + x * cos(a) + z * sin(a), Z0 - x * sin(a) + z * cos(a)) - H(X0, Z0), W = { ...WOOD, tint: '#b98f5e', rough: .7 };
  const F = [0, 1.86, .02], leg = (x, z) => { b.use(W).board([x, land(x, z) - .02, z], [F[0] + sign(x) * .05, F[1] - (z < 0 ? .1 : 0), F[2] - (z < 0 ? .06 : 0)], .045, .026,
    { e: .006, up: [0, 0, 1] }); }; leg(-.42, .3);
  leg(.42, .3); leg(0, -.62);
  b.use(W).board([0, .66, .255], [0, 2.02, .0], .05, .022, { e: .006, up: [0, 0, 1] }); b.board([-.5, .985, .235], [.5, .985, .235], .05, .07, { e: .008, up: [0, 1, .15] });
  b.board([-.3, .5, .235], [.3, .5, .235], .04, .02, { e: .005, up: [0, 0, 1] }); b.use(TIN, { tint: '#b99a55' });
  for (const [x, y, z] of [[0, 1.0, .27], [0, 1.84, .06]]) b.at(x, y, z, 0, PI / 2 - .15).lathe([[.018, 0], [.018, .02], [0, .024]], 7).back();
  b.at(0, 1.35, .205, 0, -.15); b.use({ skin: 'cloth', tint: '#e8dfc9', vary: 0 }).box(0, -.35, -.018, .9, .7, .03, { e: .004 }); b.use(W);
  for (const s of [-1, 1]) { b.board([s * .42, -.34, -.04], [s * .42, .34, -.04], .05, .018, { e: .003, up: [0, 0, 1] });
    b.board([-.44, s * .32, -.04], [.44, s * .32, -.04], .05, .018, { e: .003, up: [0, 0, 1] });
  } b.board([0, .34, .012], [0, .4, .0], .06, .05, { e: .008 }); b.back(); panel(pic, 'painting', 0, 1.35, .205, 0, .9, .7, 1, { skin: 'cloth', rough: .72, su: 4, sv: 4, vary: 0 },
    { rx: -.15, nu: 5 });
  // a lantern on a hook lights the canvas when it gets dark
  b.use(IRON).tube([[0, 1.84, .03], [.2, 1.99, .14], [.42, 2.02, .32], [.5, 1.97, .38], [.5, 1.93, .38]], .009, { k: 5 }); lampion(b, lit, .5, 1.5, .38, .8);
  // stool with the open box of colours, palette, brushes, a jar and a rag; a bag and a straw hat on the ground
  const sx = .92, sz = .5, sy = land(sx, sz); b.use(W, { tint: '#a57d52' });
  for (const [x, z] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) b.stick([sx + x * .19, sy - .02, sz + z * .15], [sx + x * .13, sy + .45, sz + z * .1], .016, 5);
  b.board([sx - .24, sy + .46, sz], [sx + .24, sy + .46, sz], .36, .03, { e: .008, up: [0, 1, 0], many: 2 });
  for (const z of [-1, 1]) b.stick([sx - .17, sy + .16, sz + z * .135], [sx + .17, sy + .16, sz + z * .135], .01, 4);
  b.at(sx - .04, sy + .476, sz - .02, .3); b.use(W, { tint: '#8d6440' }); for (const [x, z, w, d] of [[0, .1, .3, .012], [0, -.1, .3, .012], [-.15, 0, .012, .2], [.15, 0, .012, .2]]) b.box(x, 0, z, w,
    .05, d, { e: .002 });
  b.box(0, 0, 0, .3, .012, .2, { e: .002 }); b.board([-.15, .055, -.11], [.15, .055, -.11], .012, .012, { e: .002 });
  b.board([0, .06, -.115], [0, .235, -.18], .3, .012, { e: .003, up: [0, .3, 1] });
  const HUES = ['#c8402e', '#e08a2c', '#f0c23c', '#4f8f4a', '#2f7f9c', '#28488c', '#7a4a90', '#f1ead8']; b.part = FINE;
  HUES.forEach((h, i) => { b.use({ skin: 'plain', tint: i & 1 ? '#c9ccc9' : '#dad8cf', rough: .35, metal: .5, vary: .05 }).tube([[-.12 + i * .034, .022, -.07], [-.12 + i * .034, .024, .035]],
    q => .011 - .004 * q, { k: 5, flat: .7 }); b.use({ skin: 'plain', tint: h, rough: .5 }).stick([-.12 + i * .034, .022, -.04], [-.12 + i * .034, .023, .0], .0125, 5); });
  b.part = CORE; b.back();
  b.at(sx + .17, sy + .476, sz + .06).use(CLAY, { tint: '#d9c8a4' }).lathe([[.035, 0], [.042, .05], [.036, .11], [.033, .11], [.03, .06]], 8);
  for (let i = 0; i < 6; i++) { const q = i * 1.05, e = [cos(q) * .055, .27 + jit(.03), sin(q) * .055], m = [cos(q) * .03, .13, sin(q) * .03];
    b.use(WOOD, { tint: pick(['#c8553a', '#e0b04c', '#3f6f8c', '#c79f68']), rough: .4 }).stick([-cos(q) * .012, .02, -sin(q) * .012], m, .004, 4); b.stick(m, e, .0045, 4);
    b.use({ skin: 'bark', tint: pick(['#4a3524', '#8c6a40', '#2f5f80']) }).tube([e, [e[0] * 1.12, e[1] + .035, e[2] * 1.12]], u => .0085 - .006 * u, { k: 5 }); } b.back();
  // the palette hangs on the easel; a rag over the bar
  b.at(-.3, .9, .3, .1, -.35, .2).use(W, { tint: '#b07c48', rough: .45 }).sheet(10, 10, (u, v) => { const x = u * 2 - 1, y = v * 2 - 1, X = x * sqrt(1 - y * y / 2), Y = y * sqrt(1 - x * x / 2), q = Math.atan2(Y, X), r = .18 + .024 * cos(q * 2 - .3) - .035 * Math.exp(-(((q + 2.2) / .32) ** 2));
    return [X * r * 1.2, Y * r, 0]; }, { back: .008, tu: .5, tv: .4 });
  b.use({ skin: 'plain', tint: '#2a1c12', rough: .9, vary: 0 }); b.sheet(12, 1, (u, v) => [-.115 + cos(u * TAU) * .024 * v, -.03 + sin(u * TAU) * .031 * v, .004]);
  HUES.forEach((h, i) => { const q = .9 + i * .56; b.use({ skin: 'plain', tint: h, rough: .3 }).ball(cos(q) * .15, sin(q) * .118, .004, .019, 6, .55); }); b.back();
  t.use(CLOTH, { tint: '#8fb0b8', sway: .1, phase: .4 }).sheet(4, 4, (u, v) => [.24 + u * .16 + .012 * sin(v * 5), 1.03 - v * .3 + .02 * sin(u * 9),
    .285 + .02 * sin(u * 7 + v * 2) - .05 * (1 - v) ** 4], { tu: .4, tv: .6 });
  const hy = land(-.72, .55); b.at(-.72, hy, .55, .4).use(STRAW, { tint: '#e3c078', su: 2 }); b.lathe([[.2, .012], [.125, .03], [.108, .11], [.07, .135], [0, .14]], 14, { wob: .03 });
  b.use({ skin: 'plain', tint: '#7a2f28' }).lathe([[.127, .032], [.121, .058]], 14); b.back();
  b.at(1.32, land(1.32, .1), .1, -.5).use(CLOTH, { tint: '#8a6b48', su: 3, sv: 3 }).rock(0, .13, 0, .2, .17, .1, { n: 2, ry: 0, dent: .1 });
  b.tube([[-.14, .2, 0], [-.08, .4, .02], [.08, .41, .02], [.14, .2, 0]], .012, { k: 4 });
  b.back();
  shade([b, t, lit, pic], { cell: .06, ground: land, soft: [t, lit, pic], lift: .5, low: .3, lamps: [[.5, 1.66, .38, .5]] }); piece(b, M.solid, g, { near: 20 });
  piece(t, M.thin, g, { shadow: false });
  piece(lit, M.glass, g, { shadow: false }).renderOrder = 6; glows(g, .5, 1.64, .38, .7); piece(pic, M.picture, g, { shadow: false }); return root;
}

/* ================= what lies on the way ================= */
// a weathered limb: its ridges wind around it like the strands of a rope, the ends are broken. pts: the line it follows, r0, r1: thickness
function limb(b, pts, r0, r1, o = {}) {
  const { k = 8, n = pts.length * 4, ridge = .15, ribs = 3, spin = 1.1, flare = 0, light = tone('#efe3cd'), dark = tone('#8a7763') } = o,
    P = new THREE.CatmullRomCurve3(pts.map(p => V3(...p))).getPoints(n), N = V3(.3, 1, .2), F = P.map((p, i) => { const t = P[min(n, i + 1)].clone().sub(P[max(0, i - 1)]).normalize();
    N.addScaledVector(t, -N.dot(t)).normalize(); return [p, N.clone(), t.cross(N)]; }), wild = R() * 9;
  b.sheet(k, n + 2, (u, v) => { const j = Math.round(v * (n + 2)) - 1, i = clamp(j, 0, n), q = i / n, a = u * TAU, h = .5 + .5 * cos(ribs * a + spin * TAU * q + sin(q * 7 + wild)),
      end = j < 0 || j > n, r = end ? 0 : lerp(r0, r1, q ** .85) * (1 + flare * Math.exp(-q * 16)) * (1 - ridge + 2 * ridge * h) * (1 + .1 * sin(q * 23 + wild) + .06 * sin(a * 2 + q * 11)),
      [p, x, y] = F[i], c = cos(a) * r, d = sin(a) * r, g = end ? .25 : h; return [p.x + x.x * c + y.x * d, p.y + x.y * c + y.y * d, p.z + x.z * c + y.z * d, end ? .7 : 1,
      [0, 1, 2].map(m => lerp(dark[m], light[m], sstep(.05, .75, g)))]; }, { tu: max(1, Math.round(r0 * 9)), tv: .8 * n * r0 * 2 + 1 });
}
// a twisted branch of juniper, bleached by sun and salt
function makeDriftwood(M) {
  R = seeded(89); const root = new THREE.Group(), b = new Batch(3200), X0 = -26, Z0 = 5, c = cos(.4), s = sin(.4), land = (x, z) => H(X0 + x * c + z * s, Z0 - x * s + z * c) - H(X0, Z0),
    y = (x, z, h) => [x, land(x, z) + h, z];
  const arm = (pts, r0, r1, o) => { b.use(BARK, { tint: '#ffffff', rough: .82, vary: .08 }); limb(b, pts, r0, r1, o); };
  arm([y(-1.34, .16, .2), y(-1.0, .02, .15), y(-.5, .12, .24), y(.05, .0, .17), y(.55, -.16, .13), y(1.0, -.02, .3), y(1.3, .14, .62), y(1.42, .06, .9)], .15, .038,
    { k: 10, n: 26, ridge: .2, spin: 1.7, flare: .5 });
  arm([y(-.02, .02, .22), y(.14, -.16, .5), y(.02, -.3, .84), y(.2, -.5, 1.12), y(.46, -.52, 1.34)], .082, .014, { n: 15, spin: 1.4 });
  arm([y(.08, -.27, .74), y(-.16, -.36, .98), y(-.24, -.3, 1.24)], .04, .009, { k: 6, n: 8 });
  arm([y(.16, -.46, 1.06), y(.12, -.7, 1.2), y(.24, -.86, 1.3)], .026, .007, { k: 5, n: 6 });
  arm([y(-.62, .1, .24), y(-.5, .36, .42), y(-.14, .5, .5), y(.06, .74, .72)], .066, .012, { n: 11 }); arm([y(-.2, .48, .48), y(-.02, .4, .7), y(.12, .46, .86)], .03, .008, { k: 5, n: 6 });
  arm([y(.7, -.12, .18), y(1.02, -.36, .16), y(1.36, -.46, .08), y(1.62, -.66, .14)], .058, .012, { n: 10 });
  for (const [x, h, z] of [[-1.55, .5, -.02], [-1.6, .08, -.12], [-1.62, .22, .4], [-1.42, .02, .44]]) arm([y(-1.28, .14, .2),
    [(-1.28 + x) / 2 - .04, land(x, z) + (h + .2) / 2 + .02, (z + .14) / 2], [x, land(x, z) + h, z]], .062, .012, { k: 6, n: 7 });
  for (let i = 0; i < 6; i++) { const x = -1.4 + R() * 2.8, z = jit(.55), q = .05 + R() * .07;
    b.use(LIME, { tint: pick(['#d8c6a8', '#b8a78c', '#c9a98c']) }).rock(x, land(x, z) + q * .2, z, q * 1.3, q * .7, q, { n: 2 }); }
  for (let i = 0; i < 9; i++) { const x = -.9 + R() * 1.5, z = -.25 + jit(.22), a = R() * TAU, l = .1 + R() * .16;
    b.use({ skin: 'plain', tint: pick(['#6f5b36', '#836a3c', '#5b4c30']), rough: .7 }).tube([[x, land(x, z) + .012, z], [x + cos(a) * l * .5, land(x, z) + .03, z + sin(a) * l * .5],
      [x + cos(a) * l, land(x, z) + .012, z + sin(a) * l]], u => .009 - .006 * u, { k: 4, flat: .5 });
  }   // dry seagrass caught under it
  shade([b], { cell: .08, ground: land, low: .3 }); piece(b, M.solid, root); touch(root, 0, .4, 0, 2.5, .8, 1.1); return root;
}
// a pink scallop that stands in the sand and leans back a little, with a small snail shell beside it
function makeShell(M) {
  R = seeded(91);
  const root = new THREE.Group(), b = new Batch(1300), P = { skin: 'plain', rough: .24, su: 1, sv: 1, vary: 0 }, RIBS = 9, ROSE = tone('#fb8b7b'), PALE = tone('#ffe6da'), DEEP = tone('#d4585a'),
    mix = (p, q, k) => p.map((c, i) => lerp(c, q[i], k));
  // u: across the fan, v: from the hinge to the wavy rim, d: how far behind the outside
  const fan = d => (u, v) => {
    const a = lerp(-1.2, 1.2, u), rib = .5 + .5 * cos(u * TAU * RIBS), r = .198 * v * (.955 + .045 * rib) * cos(a) ** .36, h = (.07 * sin(min(1, v * 1.04) * PI * .6) + .012 * rib * v) * (1 - .3 * (a / 1.2) ** 2) - d,
      ring = abs(sin(v * 9.5)) ** 6;
    return [sin(a) * r * 1.1, cos(a) * r, h, .78 + .32 * rib, d ? PALE : mix(mix(ROSE, PALE, rib * .6 + .4 * (1 - v)), DEEP, ring * .6), sin(a) * v, cos(a) * v];
  };
  b.at(0, -.05, .03, .25, -.5).use(P, { tint: '#ffffff' }).sheet(RIBS * 4, 7, fan(0)); b.sheet(18, 4, fan(.007), { flip: true });
  b.use(P, { tint: '#f0988a' }).board([-.062, .02, .012], [.062, .02, .012], .036, .02, { e: .006, up: [0, 0, 1] }); b.back();
  // beside it a moon snail: a round line that runs around the axis and grows. t: turns, f: from the seam (over the outside) down to the navel
  const TURNS = 3.3, grow = t => 2.3 ** (t - TURNS), snail = (t, f, k = 1) => { const g = grow(t), a = t * TAU, r = g * (.021 + .027 * k * cos(f)); return [cos(a) * r, g * (.027 * k * sin(f) - .041), sin(a) * r]; }, CREAM = tone('#f2bf86'), NUT = tone('#94502a'), DARKM = tone('#4a2416');
  b.at(.2, .045, .08, -.5, .95, .1).use(P, { skin: 'shell', rough: .16 }).sheet(43, 6, (u, v) => { const t = u * TURNS, f = lerp(1.9, -2.3, v); return [...snail(t, f), 1, mix(CREAM, NUT, .8 * (1 - u)), (8 + 240 * v) / 256, (130 + 123 * abs((t * 5) % 2 - 1)) / 256]; }, { off: 0 });
  b.use(P, { rough: .3 }).sheet(10, 2, (u, v) => { const p = snail(TURNS, u * TAU, 1 - v), q = snail(TURNS - .12 * v, u * TAU, 1 - v); return [...(v ? q : p), 1 - .5 * v, mix(CREAM, DARKM, v ** .5)]; }); b.back();
  shade([b], { cell: .02, low: .45 }); piece(b, M.solid, root); touch(root, 0, .1, 0, .4, .25, .4); return root;
}
// a page of the old letter that floats in the air and shines a little. main.js turns and lifts the first child
function makePage(M) {
  R = seeded(93); const root = new THREE.Group(), b = new Batch(200), g = new THREE.Group(), NU = 10, NV = 6; root.add(g); b.pic = new Float32Array(b.size * 2);
  b.use({ skin: 'cloth', tint: '#ffffff', rough: .85, su: 1, sv: 1, vary: 0, glow: .1 });
  // folded once in the middle, two corners curl up
  const [u0, v0, u1, v1] = PIC.paper, rim = Array.from({ length: 40 }, () => 1 - .035 * R()),
    sheet = (u, v) => { const c = max(0, u + v - 1.5) * 2, d = max(0, .5 - u - v) * 2, q = rim[Math.round((u + v * 3) * 9)];
    return [(u - .5) * .44 * q, (v - .5) * .34 * q, .11 * abs(u - .5) + .07 * c * c + .05 * d * d + .008 * sin(v * 7 + u * 4)]; };
  for (const side of [1, -1]) { const n = b.n; b.sheet(NU, NV, (u, v) => { const p = sheet(u, v); p[2] -= side < 0 ? .003 : 0; return p; }, { flip: side < 0, tu: 2, tv: 2 });
    for (let j = 0, i = n * 2; j <= NV; j++) for (let k = 0; k <= NU; k++) { b.pic[i++] = lerp(u0, u1, k / NU); b.pic[i++] = lerp(v0, v1, j / NV); } }   // the ink shows through on the back
  const p = piece(b, M.picture, g, { shadow: true }); p.raycast = () => {}; halo(g, 1.05, '#ffdf9c', .7); touch(root, 0, 0, 0, 1, 1, 1); return root;
}
// a soft ball of light that always looks at you
const halos = {};
function halo(parent, size, tint, power) {
  const k = tint + power, m = halos[k] || (halos[k] = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: true, defines: { ENV_GLOW: '' },
    uniforms: envUniforms({ uTint: { value: new THREE.Color(tint).multiplyScalar(power) } }), vertexShader: `
#include <common>
#include <fog_pars_vertex>
varying vec2 vQ;
void main() { vQ = position.xy * 2.; vec4 mvPosition = modelViewMatrix * vec4( 0., 0., 0., 1. ); mvPosition.xy += position.xy * length( modelMatrix[ 0 ].xyz ); gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`, fragmentShader: `
#include <common>
#include <fog_pars_fragment>
uniform vec3 uTint; varying vec2 vQ;
void main() { float d = 1. - min( 1., length( vQ ) ); d *= d; gl_FragColor = vec4( uTint * d * ( .2 + .8 * d ) * ( .8 + .2 * sin( fract( E_TIME * .3 ) * 6.2831853 ) ) * ( .7 + .5 * max( E_NIGHT, E_STORM ) ), 1. );
  #include <fog_fragment>
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}` })); const s = new THREE.Mesh(halo.g || (halo.g = new THREE.PlaneGeometry(1, 1)), m); s.scale.setScalar(size); s.renderOrder = 13; s.raycast = () => {}; parent.add(s); return s;
}
// tin lantern to carry
function makeLantern(M, lit) { R = seeded(95); const root = new THREE.Group(), b = new Batch(500), g = new Batch(60); lampion(b, g, 0, 0, 0, 1);
  shade([b, g], { cell: .03, ground: null, soft: [g], low: .5, lamps: lit ? [[0, .16, 0, .3]] : [] }); piece(b, M.solid, root); piece(g, M.glass, root, { shadow: false }).renderOrder = 6;
  if (lit) halo(root, 1.1, '#ffb45a', .6).position.y = .16; return root; }
// rosemary in full bloom: crooked wood that comes up from one foot, on it slim shoots full of needles, all of them striving upwards, small pale blossoms close to their stems
function makeRosemary(M) {
  R = seeded(97);
  const root = new THREE.Group(), b = new Batch(900), t = new Batch(1800), GREEN = ['#90a47c', '#7c9068', '#a2b38e', '#6d825c'], BLOOM = ['#b4a9ea', '#9d92dc', '#c8bff3', '#8d82ce'], d = V3(), s = V3(), n = V3(), arms = [];
  for (let i = 0; i < 11; i++) { const a = i * 2.4 + jit(.25), q = .04 + .40 * sqrt(i / 10), h = .52 - .26 * i / 10 + jit(.06), p = [[cos(a) * .04, -.05, sin(a) * .04], [cos(a + .3) * q * .62, h * .36, sin(a + .3) * q * .62], [cos(a) * q, h, sin(a) * q]]; arms.push([a, i / 10, p]);
    b.use(BARK, { tint: '#94795c' }).tube(p, u => .026 - .021 * u, { k: 5 }); }
  for (let i = 0; i < 200; i++) {   // the first ones, at the ends of the branches, are two cards that cross; the others only fill the bush
    const [a, e, p] = arms[i % 11], q = i < 22 ? 1 : .12 + .88 * R(), k = q < .5 ? 0 : 1, f = q * 2 - k, o = p[k].map((v, j) => lerp(v, p[k + 1][j], f)), g = a + jit(i < 22 ? .8 : 2.4), lean = (.10 + .62 * e + .75 * (1 - q)) * (.65 + .6 * R()), L = (.40 - .10 * e) * (.70 + .5 * R()), w = .088 + .034 * R();
    d.set(cos(g) * sin(lean), cos(lean), sin(g) * sin(lean)); s.set(-sin(g + jit(1.4)), jit(.2), cos(g + jit(1.4))); n.copy(s).cross(d).normalize(); s.copy(d).cross(n); const up = [cos(g) * .6, .75, sin(g) * .6];
    t.use({ skin: 'thread', tint: pick(GREEN), rough: .8, sway: .14, phase: R(), vary: .18, su: 1, sv: 1 }); for (const c of i < 30 ? [s, n] : [i % 2 ? s : n]) t.card([o[0] - c.x * w / 2, o[1] - c.y * w / 2, o[2] - c.z * w / 2], [c.x * w, c.y * w, c.z * w], [d.x * L, d.y * L, d.z * L], up, { lo: .5, hi: 1.2, uv: [0, .04, 1, max(1, Math.round(L / w * .45)) - .02] });
    if (i < 96) for (let m = 0; m < 2; m++) { const v = L * (.44 + .28 * m + .18 * R()), h = .036 + .018 * R(), z = m ? 1 : -1; bunch(t, 'ball', [o[0] + d.x * v + s.x * z * .012, o[1] + d.y * v + .006, o[2] + d.z * v + s.z * z * .012], [cos(g) * .7 + jit(.8), .55, sin(g) * .7 + jit(.8)], h, pick(BLOOM), 1, .14); }
  }
  shade([b, t], { cell: .1, ground: () => 0, soft: [t], lift: .45, low: .3 }); piece(b, M.solid, root); const m = piece(t, M.thin, root); m.raycast = () => {}; touch(root, 0, .45, 0, 1.3, 1, 1.3);
  return root;
}

/* ================= the rock pool ================= */
// A bank of limestone, eaten away by the sea, holds a basin of clear water. Its water lies higher than the sea, so the two never meet. Heights in here are heights over the sea
function makePool(M) {
  R = seeded(101); const root = new THREE.Group(), g = new THREE.Group(), b = new Batch(9000), t = new Batch(900), X0 = -258, Z0 = -8, OFF = H(X0, Z0) + .02; g.position.y = -OFF; root.add(g);
  const land = (x, z) => H(X0 + x, Z0 + z);
  const W = .26, N = 52, cz = TIDE.z - Z0, shore = TIDE.edge,
    near = a => max(0, sin(a)) ** 2;
  const outer = a => shore(a) + lerp(2.1 + .5 * sin(a * 3 + 1) + .32 * sin(a * 5), .5, near(a)) + .16 * sin(a * 11),
    rim = a => lerp(.5 + .24 * cloud(cos(a) * 1.4 + 3, sin(a) * 1.4) - .3 * min(0, sin(a)), .32, near(a));
  // rings from the middle of the basin over the rim into the sea: [how far, height, lightness, colour]
  const T = { sand: tone('#dfe6c4'), deep: tone('#9cc4a6'), algae: tone('#7a9a50'), pink: tone('#cf8f92'), dark: tone('#5a4a3a'), rock: stony('#cfb691'), pale: stony('#ecdcbc'), wet: stony('#86725a') };
  const ring = [[0, .03, 1, 'sand'], [.42, .025, 1, 'sand'], [.72, .035, .95, 'deep'], [.87, .08, .9, 'algae'], [.95, .16, .95, 'pink'], [.985, .23, .85, 'algae'], [1.005, .3, .75, 'dark'],
    [1.04, 1, .92, 'rock']], out = [[.12, 1, 1.02, 'pale'], [.36, .93, .96, 'rock'], [.62, .96, 1, 'pale'], [.82, .82, .94, 'rock'], [.91, .45, .8, 'dark'], [.98, .08, .62, 'dark'],
    [1.08, -.9, .6, 'wet']];
  // the top is full of steps and pits
  const pits = (x, z) => { const c = cloud(x * 1.15 + 4, z * 1.15) * 3.2, f = floor(c); return (f + sstep(.62, .95, c - f)) * .1 - .15 + (cloud(x * 4.4, z * 4.4 + 9) - .5) * .13; };
  const rock = (i, j) => { const a = i / N * TAU, s = shore(a), ca = cos(a), sa = sin(a), in_ = j < ring.length, q = in_ ? ring[j] : out[j - ring.length],
      r = in_ ? q[0] * s : lerp(s * 1.04, outer(a), q[0]), x = ca * r, z = sa * r + cz, low = in_ && j < 7, m = pits(x, z) * lerp(1, .35, near(a));
    return [x + (low ? 0 : (cloud(z * 2, x * 2) - .5) * .22), low ? q[1] + (j ? (cloud(x * 2.4, z * 2.4) - .5) * .05 * (1 - near(a)) : 0) : max(q[1] * rim(a) + m * max(0, q[1]), q[1] > .5 ? W + .045 : -9),
      z + (low ? 0 : (cloud(z * 2 + 7, x * 2) - .5) * .22), q[2] * (.84 + .3 * cloud(x * 2.4 + 5, z * 2.4)) * (low ? 1 : 1 + m * .8), T[q[3]], x * .95 + q[1] * .6, z * .95 - q[1] * .6];
  };
  b.use(LIME, { tint: '#ffffff', vary: 0, su: 1, sv: 1, rough: .9 }); const NR = ring.length + out.length; b.sheet(N, NR - 1, (u, v) => rock(Math.round(u * N) % N, Math.round(v * (NR - 1))));
  // slabs that broke along the layers of the rock
  for (let i = 0; i < 17; i++) { const a = i / 17 * TAU + jit(.12), q = lerp(1.25, 2.6, R()) * (1 - .45 * near(a)), x = cos(a) * (shore(a) + q * .7), z = sin(a) * (shore(a) + q * .7) + cz;
    b.use(LIME, { tint: pick(['#d9c39c', '#c8ae88', '#e4d2ae']) }).rock(x, rim(a) + pits(x, z) * lerp(1, .3, near(a)) - .02, z, .3 + R() * .34, .09 + R() * .07, .22 + R() * .22, { n: 2, dent: .3 });
  }
  // boulders on the seaward side and in the shallow water around
  for (const [x, z, s, y] of [[-2.9, -2.9, .74, .5], [-1.5, -3.7, .5, .5], [2.1, -3.3, .86, .5], [3.4, -2.0, .56, .5], [.5, -4.7, .5, .1], [-4.2, -1.4, .6, .3], [4.4, -.9, .5, .2],
    [-3.9, .9, .42, .3], [-1.0, -4.9, .34, 0], [4.9, .6, .34, .1], [3.3, -4.4, .44, 0], [2.6, 1.7, .34, .24], [-2.5, 1.9, .3, .24]]) b.use(LIME, { tint: pick(['#cbb28c', '#bca27e', '#dac6a2']) }).rock(x,
    y, z, s * 1.3, s * .72, s, { n: 3, dent: .34 });
  /* what lives in it */
  const wall = (a, h, d = 0) => { const s = shore(a) * lerp(.9, 1.0, clamp((h - .06) / .2)) - d; return [cos(a) * s, h, sin(a) * s + cz]; };
  // mussels: blue-black and glossy, close together like roof tiles, the round end up and into the water
  const SHELL = [tone('#8a86a0'), tone('#2b355c'), tone('#1f2a50'), tone('#3a4d82'), tone('#7d93bd')];
  const mussel = (p, n, len) => { const ax = V3(n[0] * .72 + jit(.22), .7 + jit(.18), n[1] * .72 + jit(.22)).normalize(), s = V3(-n[1] + jit(.35), jit(.3), n[0] + jit(.35)),
      f = V3().crossVectors(s, ax).normalize();
    s.crossVectors(ax, f).normalize(); b.use({ skin: 'plain', tint: '#2b355c', rough: .2, vary: .3, su: 3, sv: 3 });
    b.sheet(6, 4, (u, v) => { const q = u * TAU, w = len * .33 * [.12, .62, 1, .9, .1][Math.round(v * 4)], y = len * [0, .22, .58, .88, 1.02][Math.round(v * 4)], c = cos(q) * w, d = sin(q) * w * .66;
      return [p[0] + ax.x * y + s.x * c + f.x * d, p[1] + ax.y * y + s.y * c + f.y * d, p[2] + ax.z * y + s.z * c + f.z * d, 1, SHELL[Math.round(v * 4)]]; });
  };
  for (const [a0, wide, rows, h0] of [[-1.62, 11, 4, .13], [-2.55, 7, 3, .14], [-.62, 9, 4, .12], [2.75, 5, 2, .15], [.35, 5, 2, .15]]) for (let i = 0; i < rows; i++) for (let k = 0;
    k < wide - abs(i - 1); k++) { if (R() < .12) continue;
    const a = a0 + ((k + (i & 1) * .5) - wide / 2) * .1 / shore(a0) + jit(.012), h = h0 + i * .075 + jit(.014), p = wall(a, h, -.02); mussel(p, [-cos(a), -sin(a)], .15 + R() * .06); }
  // sea urchins: a dark ball full of needles
  for (const [x, z, s, c] of [[-.75, -1.15, .13, '#3b1f3c'], [-.32, -1.5, .1, '#2b1a30'], [1.05, -1.1, .12, '#4a2438'], [.62, .62, .11, '#33203a'], [-1.35, .25, .1, '#5a2c3e']]) { const y = .06;
    b.use({ skin: 'plain', tint: c, rough: .5, vary: .1 }).ball(x, y + s * .3, z, s * .62, 8, .75);
    for (let i = 0; i < 30; i++) { const e = acosish(1 - (i + .5) / 30 * 1.25), a = i * 2.4, d = [sin(e) * cos(a), cos(e), sin(e) * sin(a)], l = s * (1.25 + R() * .5);
      b.also({ tint: i % 3 ? c : '#7a4a72' }).tube([[x + d[0] * s * .5, y + s * .3 + d[1] * s * .4, z + d[2] * s * .5], [x + d[0] * l, y + s * .3 + d[1] * l * .85, z + d[2] * l]],
        q => s * (.075 - .068 * q), { k: 3 }); } }
  // anemones: a foot and a crown of soft arms
  for (const [x, z, s, c, tip] of [[.35, -1.62, .14, '#b8452e', '#e9785a'], [1.42, -.35, .12, '#7f9a4c', '#c79ad8'], [-1.5, -.62, .13, '#c2553a', '#f09a70'], [-.15, .72, .11, '#86a054', '#b98ad0'],
    [.0, -1.25, .09, '#d0694c', '#f7b08a']]) { const y = .05 + (abs(x) > 1.3 ? .06 : 0);
    b.use({ skin: 'plain', tint: c, rough: .4, vary: .05 }).at(x, y - .03, z).lathe([[s * .55, 0], [s * .46, s * .45], [s * .52, s * .7], [s * .2, s * .62], [0, s * .56]], 9).back();
    for (let i = 0; i < 18; i++) { const a = i * 2.4, q = .35 + .65 * (i / 18), h = s * (1.25 - .5 * q);
      b.use({ skin: 'plain', tint: tip, rough: .4, vary: .12, sway: .05, phase: R() }).tube([[x + cos(a) * s * .34 * q, y + s * .5, z + sin(a) * s * .34 * q],
        [x + cos(a) * s * .8 * q, y + h, z + sin(a) * s * .8 * q], [x + cos(a + .3) * s * 1.3 * q, y + h * (.95 - .3 * q), z + sin(a + .3) * s * 1.3 * q]], u => s * (.1 - .06 * u), { k: 4 });
  } }
  // a starfish, pebbles, shells, green and brown weed
  { const x = .95, z = .2; for (let i = 0; i < 5; i++) { const a = i / 5 * TAU + .4, e = [x + cos(a) * .17, .035 + .012 * (i & 1), z + sin(a) * .17];
    b.use({ skin: 'stone', tint: '#e0703a', rough: .7, su: 4, sv: 4, vary: .04 }).tube([[x - cos(a) * .015, .06, z - sin(a) * .015], [x + cos(a + .08) * .09, .058, z + sin(a + .08) * .09], e],
      q => .042 - .03 * q, { k: 6, flat: .6, side: [0, 1, 0], cap: .9 });
  } }
  for (let i = 0; i < 34; i++) { const a = R() * TAU, r = sqrt(R()) * 1.75, s = .03 + R() ** 2 * .11, x = cos(a) * r, z = sin(a) * r * .9 + cz;
    b.use(LIME, { tint: pick(['#e9ddc4', '#b9a58a', '#8f8674', '#d9b99a', '#a7b0a0', '#cf9f86']), rough: .7 }).rock(x, .025 + s * .25, z, s * 1.2, s * .7, s, { n: 2, dent: .1 }); }
  for (let i = 0; i < 9; i++) { const a = [-2.0, -1.0, -.1, .7, 2.3, 3.0, -2.8, 1.5, -1.6][i], p = wall(a, .1, .12);
    bush(t, p[0], p[1] - .06, p[2], .2, .2, 7, { tints: i % 3 ? ['#6f9a3e', '#86b04c', '#5b8636'] : ['#8a6a34', '#a07d40'], skin: 'sprig', size: 1, long: 1.2, sway: .1 }); }
  for (let i = 0; i < 7; i++) { const a = -2.6 + i * .5 + jit(.1), p = [cos(a) * outer(a) * .93, .1, sin(a) * outer(a) * .93 + cz];
    bush(t, p[0], p[1], p[2], .26, .2, 6, { tints: ['#5f7a34', '#77602e', '#6d8c3c'], skin: 'sprig', size: 1, long: 1.3, sway: .2 }); }
  // a small crab watches from the rim
  { const a = -.62, p = [cos(a) * shore(a) * 1.12, rim(a) + .1, sin(a) * shore(a) * 1.12 + cz], C = { skin: 'plain', tint: '#b8452c', rough: .38, vary: .06, su: 3, sv: 3 };
    b.at(p[0], p[1], p[2], 2.2).use(C);
    b.sheet(8, 3, (u, v) => { const q = u * TAU, r = sin((v * .5 + .5) * PI); return [cos(q) * .085 * r, .045 + .035 * -cos((v * .5 + .5) * PI), sin(q) * .062 * r]; }, { flip: true });
    for (const s of [-1, 1]) { for (let i = 0; i < 4; i++) { const z = -.045 + i * .028, f = (i - 1.5) * .035;
      b.tube([[s * .07, .045, z], [s * .125, .075, z + f * .6], [s * .175, -.02, z + f * 1.6]], q => .011 - .006 * q, { k: 4 });
      } b.tube([[s * .06, .05, .05], [s * .105, .06, .1], [s * .075, .06, .145]], q => [.013, .02, .012][Math.round(q * 2)], { k: 5 });
      b.tube([[s * .075, .06, .145], [s * .045, .066, .175]], q => .012 - .008 * q, { k: 4 });
      b.use({ skin: 'plain', tint: '#171210', rough: .2 }).ball(s * .022, .095, .052, .009, 5); b.use(C); } b.back(); }

  b.part = SHADE;
  b.use(LIME).sheet(16, 2, (u, v) => { const a = u * TAU, r = [shore(a) * 1.05, lerp(shore(a), outer(a), .5), outer(a)][Math.round(v * 2)];
    return [cos(a) * r, [.8, .9, -.3][Math.round(v * 2)] * rim(a), sin(a) * r + cz]; });
  b.part = CORE;
  shade([b, t], { cell: .11, ground: null, soft: [t], lift: .4, low: .34 }); piece(b, M.solid, g, { near: 1e9, far: 70 }); piece(t, M.thin, g, { shadow: false });
  const edge = Array.from({ length: N }, (_, i) => { const a = i / N * TAU, s = shore(a) * 1.03; return [cos(a) * s, sin(a) * s + cz]; }), water = still(g, [{ at: [0, W, cz], deep: .46, edge }]);
  water.renderOrder = .4;
  // An unseen body fills the basin from the water up to the rim. It is drawn after the pool and before the sea, so the waves of the sea never show inside
  { const P = [0, .6, cz], I = [];
    edge.forEach(([x, z], i) => { const sa = sin(i / N * TAU), a = 1 + i * 2, c = 1 + (i + 1) % N * 2; P.push(x, sa > .15 ? .6 : min(.6, rim(i / N * TAU) - .03), z, x, W - .05, z);
      I.push(0, a, c, a, a + 1, c, c, a + 1, c + 1); });
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); geo.setIndex(I); const lid = new THREE.Mesh(geo, M.lid); lid.renderOrder = .5;
    lid.raycast = () => {}; g.add(lid); }
  // in a storm the sea washes over the low side of the rim and lifts the water of the pool
  let up = 0; every(dt => { const s = ENV.waves > .2 ? clamp(SEA.heightAt(X0, Z0 + cz + 2.1) - W, 0, .4) : 0; up += (s - up) * min(1, dt * 3); water.position.y = up; });
  touch(g, 0, .4, -.4, 5, .5, 4.4); return root;
}
// for the village (houses.js, boats.js) and the things of the quests (finds.js). reseed(n), sow(n): from here on the same chance every time
export const reseed = n => { R = seeded(n); }, sow = reseed, chance = () => R();
export const apart = (n, fn) => { const was = R; R = seeded(n); try { return fn(); } finally { R = was; } };      // builds something with its own dice, nobody else's change
export { Batch, geometry, boatShape, shade, piece, skinned, steam, glows, tone, cloud, pick, jit, crook, trunk, rope, lashing, coil, basket, bowl, bottle, cork, fish, crate, barrel, lampion, bush, bunch, plantPot, footed, footing, table, chair, stool, masonry, limb, HULL, U as SKINNED, CORE, FINE, SHADE,
  WOOD, GREY, DARK, BARK, REED, STRAW, ROPE, WICKER, CLAY, GLAZE, TIN, IRON, RUST, CLOTH, LIME, GLOW, CUT, DRY, PAINT, R, V3, touch, SANDS };
const acosish = x => Math.acos(clamp(x, -1, 1));
export function buildProps({ TX }) {
  U.uSkin.value = makeSkins(); const picT = pictures(TX);
  const M = { solid: skinned(), thin: skinned('thin'), glass: skinned('glass'), picture: skinned('', { map: picT, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 }),
    lid: new THREE.MeshBasicMaterial({ colorWrite: false, transparent: true, side: THREE.DoubleSide }) };
  LAMPS.length = 0;
  // warm lamps: a little in the evening light, fully when it gets dark outside; they flicker calmly
  every((dt, tt) => { const dark = 1 - ENV.sunVis, k = (.34 + .66 * dark) * (1 + .035 * sin(tt * 6.1) + .025 * sin(tt * 9.7 + 1.3)); U.uLamp.value.set(1, .54, .21).multiplyScalar(k * 1.7);
    U.uRows.value = innerHeight * GFX.dpr * (GFX.scale || 1); for (const f of LAMPS) f(k); });

  // the boat rides the waves: the sea at bow, stern and both sides sets its height and tilt. Around the height y, with a small slow swing (amp) of its own
  const float = (boat, tt, amp, y) => {
    const { x, z } = boat.position, s = sin(boat.rotation.y), c = cos(boat.rotation.y), sea = (a, b) => SEA.heightAt(x + c * a + s * b, z - s * a + c * b), bow = sea(0, 2.2), stern = sea(0, -2.2),
      right = sea(.9, 0), left = sea(-.9, 0);
    boat.position.y = y + (bow + stern + right + left) * .25 + sin(tt * 1.1) * amp * .5; boat.rotation.x = clamp((stern - bow) / 4.4, -.2, .2) + sin(tt * .7) * .012;
    boat.rotation.z = clamp((right - left) / 1.8 * .7, -.2, .2) + sin(tt * .9) * .02;
  };
  return { lantern: lit => makeLantern(M, lit), boat: furled => makeBoat(M, furled), rig: boat => makeRig(M, boat), page: () => makePage(M), float, driftwood: () => makeDriftwood(M), shell: () => makeShell(M), bar: () => makeBar(M),
    shed: () => makeShed(M), post: () => makePost(M),
    tower: () => makeTower(M), rosemary: () => makeRosemary(M), quarry: (x, z, turn) => makeQuarry(M, x, z, turn), easel: () => makeEasel(M), tidePool: () => makePool(M) };
}
