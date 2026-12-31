// The shape of the island beyond the piece of land where the game takes place (AREA in terrain.js): the next capes of the coast, three rows of wooded hills, Sa Talaiassa behind them, and what lies out at sea.
// Pure maths, no drawing: faraway.js builds it, the tests ask it. Like Es Vedra everything stands nearer than in nature and is a little too high for its distance, so the shapes one knows from the real coast can be seen from the beach.
import { AREA, H, hRaw, fbm, lerp, sstep, tab } from './terrain.js';

export const HEART = [-90, 60];                        // the rings of the far land lie round this point
export const REACH = 3300;                             // metres from the edge of AREA to the end of the far land
// where the sea begins: z of the shore for every x. In the west the coast turns north behind a low cape, in the east Cap Llentrisca pushes out into the sea
const SHORE = [[-1700, 3300], [-1330, 2500], [-1060, 1750], [-900, 1080], [-800, 560], [-735, 240], [-680, 40], [-600, -52], [-520, -46], [-430, -10], [-350, -8.4], [170, -21], [250, -34], [330, -16], [410, 6], [500, -36], [590, -140], [672, -236], [742, -292], [792, -270], [836, -150], [880, 0], [960, 150], [1090, 215], [1260, 160], [1440, -30], [1600, -190], [1740, -262], [1850, -170], [1960, 90], [2130, 420], [2450, 900], [2900, 1700], [3400, 3300]];
// how high the coast breaks off
const WALL = [[-900, 12], [-700, 20], [-600, 26], [-430, 22], [-350, 22], [170, 24], [330, 12], [410, 5], [520, 24], [640, 62], [742, 58], [800, 46], [880, 24], [1000, 5], [1260, 6], [1500, 30], [1740, 44], [1900, 20], [2130, 8]];
// summits: x, z, height above the plain, half length, half width, turn. First row: the back of the hills one stands on. Second: the valley of Sant Josep and its ridge. Third: Sa Talaiassa. Last: the hills of the middle of the island
const TOPS = [
  [-560, 190, 62, 190, 130, .2], [-470, 470, 74, 210, 130, -.3], [-262, 540, 76, 190, 110, .15], [-30, 490, 90, 180, 92, -.12], [190, 560, 92, 180, 105, .2], [372, 372, 74, 170, 120, .5], [452, 150, 66, 140, 110, .7], [650, 40, 92, 170, 120, .9], [700, -120, 58, 170, 74, 1.2],
  [-720, 880, 92, 290, 170, -.2], [-330, 1010, 158, 340, 200, .1], [90, 980, 132, 300, 160, -.15], [470, 850, 160, 270, 180, .3], [900, 420, 116, 270, 190, .6],
  [900, 1170, 266, 520, 310, .32], [660, 1040, 158, 260, 190, .1], [1230, 1010, 150, 330, 230, .4],
  [-900, 1980, 150, 520, 260, .1], [-150, 2150, 176, 640, 280, -.05], [700, 2300, 190, 600, 300, .12], [1500, 1700, 176, 560, 300, .3], [1700, 40, 92, 260, 170, .8], [2300, 1500, 150, 520, 300, .2]
].map(([x, z, h, a, b, t]) => [x, z, h, Math.cos(t) / a / 1.22, Math.sin(t) / a / 1.22, -Math.sin(t) / b / 1.3, Math.cos(t) / b / 1.3]);
const ridged = (x, z) => 1 - Math.abs(fbm(x, z, 2)) * 1.7;
export const shoreAt = x => tab(SHORE, x);
// the way to the nearest piece of the shore, for places further inland
const toShore = (x, z) => { let m = 1e12; for (let i = 1; i < SHORE.length; i++) { const [a, b] = SHORE[i - 1], u = SHORE[i][0] - a, v = SHORE[i][1] - b, t = Math.min(Math.max(((x - a) * u + (z - b) * v) / (u * u + v * v), 0), 1); m = Math.min(m, (x - a - t * u) ** 2 + (z - b - t * v) ** 2); } return Math.sqrt(m); };
// how far a place lies outside the land of the game, 0 inside
export const outside = (x, z) => Math.hypot(Math.max(AREA.x0 - x, x - AREA.x1, 0), Math.max(z - AREA.z1, 0));
export function farHeight(x, z) {
  const out = outside(x, z); if (out <= 0) return H(x, z);
  let sum = 0; for (const [tx, tz, h, a, b, c, d] of TOPS) { const dx = x - tx, dz = z - tz, u = dx * a + dz * b, v = dx * c + dz * d, q = u * u + v * v; if (q < 9) { const k = h * Math.exp(-q * 1.15); sum += k * k * k; } }
  const hill = Math.cbrt(sum), k = sstep(0, 190, out);
  // gullies run down the slopes, the plain between the hills is nearly flat
  let h = 34 + 10 * fbm(x * .0021 + 5, z * .0021, 2) + hill * (1.05 - lerp(.22, .08, sstep(100, 190, hill)) * sstep(.1, 1.1, 1 - ridged(x * .0030 + 3, z * .0030 - 7))) + fbm(x * .009, z * .009, 3) * (5 + .055 * Math.min(hill, 120));
  const zc = shoreAt(x), e = 6, turn = (shoreAt(x + e) - shoreAt(x - e)) / (2 * e), near = (z - zc) / Math.sqrt(1 + turn * turn), far = near > 20 ? toShore(x, z) : 0, d = lerp(near, far, sstep(40, 160, far)), rough = fbm(x * .011, z * .011, 2), wall = tab(WALL, x) * (.8 + .5 * rough);
  const low = d < 0 ? Math.max(-14, d * .6 - .3) : wall * sstep(0, 9 + wall * .22, d + rough * 5) + d * (.10 + .32 * sstep(30, 240, d)) + .2; h = d > 420 ? h : Math.min(h, low + 6) - Math.max(0, 6 - Math.abs(h - low)) ** 2 / 24 * (Math.abs(h - low) < 6 ? 1 : 0) - (h < low ? 0 : 6) * (Math.abs(h - low) < 6 ? sstep(-6, 6, h - low) : 1);
  return k >= 1 ? h : lerp(hRaw(x, z), h, k);
}
// how much wood grows there, 0 .. 1: the same groves as in the land of the game at its edge, more and more forest behind it
export const woods = (x, z, out = outside(x, z)) => { const grove = sstep(0, .26, fbm(x * .017 + 3, z * .017 - 8, 3)), wide = sstep(-.34, .12, fbm(x * .0042 - 2, z * .0042 + 6, 3)); return lerp(.12 + .7 * grove, .30 + .70 * wide, sstep(20, 260, out)); };
