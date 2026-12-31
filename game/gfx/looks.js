// All looks of the island: a table with two directions, time of day and weather. weather.js blends in both of them, nothing else holds colours of light or sky.
// Written by hand are: a clear day at five times (TIMES), every weather in the golden evening (GOLD), and how a weather changes the light at any other time (CHANGE).
// The other looks are worked out from these three; FIX corrects single ones by hand.
// Colours are written the way a painter would (sRGB) and turned into linear light when they are packed.
// [colour, factor]: light that is brighter than white paper, for example the sky close to the sun. The film curve of the last pass brings it back into the picture.
import * as THREE from '../lib/three.js';

// what a look consists of. c = colour, n = number
const FIELDS = {
  hor: 'c', low: 'c', mid: 'c', top: 'c', sunCol: 'c', cloudLit: 'c', cloudDark: 'c',            // sky: horizon, just above, 15 degrees, zenith, glow of the sun, clouds
  sun: 'c', sunI: 'n', amb: 'c', ground: 'c', ambI: 'n', fill: 'c', fillI: 'n', envI: 'n',       // lights: sun, sky from above, bounce from below, soft light from behind, reflections
  sunVis: 'n', disc: 'n', cover: 'n', cloudSoft: 'n', cloudS: 'n',                               // sun through the clouds, size of the disc, cloud cover, softness (not used), strength of cloud shadows
  fogD: 'n', mist: 'n', fogF: 'n', dust: 'n',                                                    // haze per metre, mist per metre near the sea, how fast it thins out, sand/pollen in the air
  wind: 'n', waves: 'n', rain: 'n', storm: 'n', wet: 'n', puddle: 'n', rainbow: 'n', night: 'n', moon: 'n',
  exposure: 'n', sat: 'n', contrast: 'n', vig: 'n', shTint: 'n3', hiTint: 'n3'                   // grading
};
export const KEYS = []; { let o = 0; for (const [k, t] of Object.entries(FIELDS)) { const s = t === 'n' ? 1 : 3; KEYS.push([k, o, s, t]); o += s; } KEYS.size = o; }

/* ================= every weather in the golden evening ================= */
// The measure is a photograph: white in the shade is nearly grey, the light of the sun is only yellow while it stands low, and no colour of the sky is stronger than the real one.
const CLEAR = {
  hor: ['#ffac6e', 2.1], low: ['#fbc4a0', 1.5], mid: ['#b9cfea', 1.02], top: '#668abb', sunCol: ['#ff9e54', .75], cloudLit: ['#ffb889', 2.6], cloudDark: '#9299a8',
  sun: '#ffcf9f', sunI: 6.9, amb: '#a9bee2', ground: '#a48f78', ambI: 1.95, fill: '#f4e3d9', fillI: .56, envI: .6,
  sunVis: 1, disc: 1, cover: .38, cloudSoft: .5, cloudS: .2, fogD: .0007, mist: 0, fogF: .09, dust: .1,
  wind: .28, waves: .25, rain: 0, storm: 0, wet: 0, puddle: 0, rainbow: 0, night: 0, moon: 0,
  exposure: .78, sat: 1.07, contrast: .49, vig: .22, shTint: [.932, .989, 1.07], hiTint: [1.02, 1, .97]
};
const like = (base, o) => ({ ...base, ...o });
const GOLD = {
  // golden evening: warm low light, a cream-coloured horizon that turns into a quiet blue, small clouds high up, heaps far out
  clear: CLEAR,
  // fresh sea wind: cooler and very clear, many clouds, their shadows run over the land, white caps
  windy: like(CLEAR, { hor: ['#ffbd84', 2.2], low: ['#ffc9a0', 1.65], mid: ['#b4cdf0', 1.12], top: '#6b90c0', sunCol: ['#ffa860', 1.3], cloudLit: ['#ffd0aa', 2.1], cloudDark: '#959eb0', sun: '#ffd9b0', sunI: 6.5, amb: '#b4c5dc', fillI: .55, cover: .62, cloudS: .5, cloudSoft: .35, fogD: .0006, wind: .85, waves: .7, dust: .5, contrast: .42 }),
  // sea mist in the last light: Es Vedra floats above it
  mist: like(CLEAR, { hor: ['#ffd9bb', 1.9], low: ['#fbdcc8', 1.5], mid: ['#d5dae2', 1.2], top: '#aebbcb', sunCol: ['#ffbd8c', 1], cloudLit: ['#ffdcc2', 2.1], cloudDark: '#c3c5cc', sun: '#ffe0c2', sunI: 2.8, amb: '#cbcdd4', ground: '#a4968a', ambI: 2, envI: .6, cover: .3, cloudS: 0, fogD: .001, mist: .017, fogF: .1, dust: .1, wind: .1, waves: .12, wet: .18, sat: .95, contrast: .32 }),
  // warm summer rain under a closed grey ceiling, a pale strip stays open at the horizon
  rain: like(CLEAR, { hor: ['#f2c9a0', 1.5], low: '#c9c3bd', mid: '#9ba2ab', top: '#80868e', sunCol: ['#d8a274', .6], cloudLit: ['#e2dbd4', 1.05], cloudDark: '#6a6f78', sun: '#ffdcc0', sunI: 1.5, amb: '#b3bac6', ground: '#77706a', ambI: 2, fillI: .5, envI: .75, sunVis: .3, disc: .2, cover: .92, cloudSoft: .7, cloudS: .3, fogD: .0011, mist: .0012, dust: 0, wind: .45, waves: .5, rain: .65, wet: 1, puddle: .8, exposure: .86, sat: .82, contrast: .44, shTint: [.885, .985, 1.115], vig: .26 }),
  // thunderstorm: slate, black bellies of the clouds, a pale strip of light far out
  storm: like(CLEAR, { hor: ['#e9dcc4', 1.15], low: '#8b929a', mid: '#626a74', top: '#434a55', sunCol: ['#c9a076', .6], cloudLit: '#b4b7ba', cloudDark: '#30353e', sun: '#d8d8d6', sunI: .8, amb: '#a0abbc', ground: '#595753', ambI: 2.1, fill: '#d8d6d2', fillI: .5, envI: .8, sunVis: .2, disc: 0, cover: 1, cloudSoft: .8, cloudS: .2, fogD: .0012, mist: .0016, dust: 0, wind: 1, waves: 1, rain: 1, storm: 1, wet: 1, puddle: 1, exposure: 1, sat: .82, contrast: .4, vig: .3, shTint: [.89, .985, 1.11], hiTint: [1.01, 1, .98] }),
  // the rain has just gone: washed blue, everything shines, rainbow opposite the sun
  after: like(CLEAR, { hor: ['#ffc592', 2.1], low: ['#ffcfac', 1.6], mid: ['#a9c8f2', 1.12], top: '#638bc0', sunCol: ['#ffa050', 1.5], cloudLit: ['#ffd0aa', 2.1], cloudDark: '#8590a6', sun: '#ffd3a2', sunI: 6.8, amb: '#b4c6de', cover: .55, cloudS: .35, fogD: .00055, mist: .0008, dust: 0, wind: .3, waves: .35, wet: .85, puddle: 1, rainbow: 1, sat: 1.02, contrast: .44, exposure: .79 })
};
export const WEATHERS = Object.keys(GOLD);

/* ================= a clear day at the other times ================= */
const TIMES = {
  // high sun: nearly white light, a blue that pales towards the horizon, white clouds with grey bellies, short clear shadows
  day: like(CLEAR, { hor: ['#bcddfb', 1.6], low: ['#a5cdf8', 1.4], mid: ['#86b5f2', 1.08], top: ['#5288d2', .92], sunCol: ['#fff3dc', .42], cloudLit: ['#fffaf0', 3.1], cloudDark: '#a9b6c9', sun: '#fff4e4', sunI: 8.2, amb: '#bfd2ec', ground: ['#ccb292', 1.4], ambI: 1.55, fill: '#fff6ec', fillI: .45, envI: .6, cloudS: .3, fogD: .00068, dust: .12, exposure: .595, sat: 1.1, contrast: .43, vig: .18, shTint: [.95, .994, 1.048], hiTint: [1.006, 1, .99] }),
  // the light turns yellow and long, the sky over the sea gets creamy
  late: like(CLEAR, { hor: ['#ffe9c8', 1.55], low: ['#e6eef0', 1.2], mid: ['#9cc3f4', 1.06], top: ['#5b8bca', .95], sunCol: ['#ffdaa4', .8], cloudLit: ['#ffe9cc', 2.9], cloudDark: '#a2acbd', sun: '#ffe6c6', sunI: 7.6, amb: '#b2c8ea', ground: ['#bfa587', 1.25], ambI: 1.75, fill: '#f8efe7', fillI: .55, cloudS: .28, fogD: .00074, dust: .16, exposure: .67, sat: 1.03, contrast: .43, vig: .2, shTint: [.94, .993, 1.058], hiTint: [1.014, 1, .978] }),
  // the sun touches the sea: a glowing strip, above it pale and then deep blue, first stars
  dusk: like(CLEAR, { hor: ['#fb9a5c', 1.4], low: ['#d9a588', .88], mid: ['#869cba', .84], top: ['#3e597f', .8], sunCol: ['#ff8a4c', 1.15], cloudLit: ['#ffa980', 1.1], cloudDark: ['#646d80', .8], sun: '#ffb585', sunI: 3, amb: '#92a4d0', ground: '#6a6362', ambI: 1.9, fill: '#e2c3b4', fillI: .65, envI: .7, sunVis: .64, cloudS: .12, fogD: .0009, dust: .12, wind: .24, waves: .22, night: .36, moon: .25, exposure: 1.12, sat: 1, contrast: .41, vig: .24, shTint: [.87, .972, 1.135], hiTint: [1.03, 1, .95] }),
  // the sun is gone, its light still stands over the water
  blue: like(CLEAR, { hor: ['#d9946c', .95], low: ['#94909c', .74], mid: ['#5f7492', .72], top: ['#304868', .7], sunCol: ['#ff8a58', 1.3], cloudLit: ['#a39aa6', .86], cloudDark: ['#4c5468', .74], sun: '#d8a49c', sunI: 1.9, amb: '#7b93c4', ground: '#504f5a', ambI: 2, fill: '#b4aab8', fillI: .62, envI: .74, sunVis: .15, disc: .1, cloudS: .1, fogD: .0008, dust: .1, wind: .22, waves: .2, night: .47, moon: .45, exposure: 1.15, sat: 1.02, contrast: .4, vig: .25, shTint: [.86, .97, 1.15], hiTint: [1.02, 1, .97] }),
  // clear starry night with moon
  night: like(CLEAR, { hor: '#5b6c80', low: '#4b5d74', mid: '#36475e', top: '#1e2a3f', sunCol: '#000000', cloudLit: ['#94a6c8', .55], cloudDark: '#28334a', sun: '#b4c7f0', sunI: 2.1, amb: '#6f88b6', ground: '#383d48', ambI: 1.75, fill: '#98a8cc', fillI: .62, envI: .75, sunVis: 0, disc: 0, cover: .3, cloudS: .12, fogD: .0007, dust: .1, wind: .22, waves: .2, night: 1, moon: 1, exposure: 1.12, sat: 1.03, contrast: .37, vig: .26, shTint: [.83, .966, 1.165], hiTint: [1, 1, 1.02] })
};
// where these looks stand on the way through the day: 0 morning .. .68 golden hour .. 1 moonlight
export const STOPS = [[0, 'day'], [.38, 'day'], [.54, 'late'], [.68, 'gold'], [.84, 'dusk'], [.9, 'blue'], [1, 'night']];
// inside Es Vedra. "sky" is the colour the dark air of the cave takes on
const CAVE = like(CLEAR, { hor: '#0d2a38', low: '#0b2330', mid: '#081a24', top: '#050f16', sunCol: '#000000', cloudLit: '#000000', cloudDark: '#000000', sun: '#000000', sunI: 0, ambI: 0, fillI: 0, envI: .3, sunVis: 0, disc: 0, cover: 0, cloudS: 0, fogD: .022, mist: 0, dust: .3, wind: .04, waves: .05, wet: .35, puddle: .3, exposure: .84, sat: 1.05, contrast: .36, vig: .45, shTint: [.9, 1, 1.1], hiTint: [1.05, 1, .93] });

/* ================= what a weather does to the light at any other time ================= */
// How much brighter or darker a weather makes each part of the light is read off the golden evening. Here is only written what colour it takes on:
// [tone, how far the colour goes there: sky low, sky high, clouds, light of the sun, light of the sky], 0 keeps the colour of the hour, 1 is the tone itself
const CHANGE = {
  windy: ['#bccfe8', .05, .08, .06, .06, .08],
  mist: ['#e2e5ea', .5, .6, .55, .4, .5],
  rain: ['#abb0b8', .5, .88, .88, .5, .65],
  storm: ['#98a0aa', .68, .92, .94, .85, .6],
  after: ['#b2cbea', .05, .08, .06, 0, .06]
};
const PART = { hor: 1, low: 1, mid: 2, top: 2, cloudLit: 3, cloudDark: 3, sun: 4, sunCol: 4, fill: 4, amb: 5, ground: 5 };
// numbers that belong to the weather alone, to the hour alone; all others are changed by the same share as in the golden evening
const OF_WEATHER = ['cover', 'cloudS', 'cloudSoft', 'mist', 'fogF', 'rain', 'storm', 'wet', 'puddle', 'rainbow', 'wind', 'waves', 'dust'], OF_HOUR = ['night'], ADDED = ['contrast', 'vig'];
// shadows of the clouds and rainbows lose strength with the sun. The moon hides behind every closed ceiling
const WANE = { cloudS: { dusk: .6, blue: .4, night: .5 }, rainbow: { day: .8, dusk: .7, blue: .4, night: .3 } }, MOON = { windy: 1, mist: .75, rain: .16, storm: .05, after: .9 };

// single corrections, 'hour weather': fields as above
const FIX = {
  'day storm': { exposure: .89, sat: .84, hiTint: [.998, 1, 1.006] }, 'day rain': { exposure: .82, sat: .85, shTint: [.915, .99, 1.085], hiTint: [.998, 1, 1.006] }, 'dusk storm': { exposure: 1.45 }, 'dusk rain': { exposure: 1.25 }, 
  // at night the weather may not swallow the rock: the ceiling keeps a little grey light, Es Vedra stands before it as a dark shape
  'night storm': { exposure: 1.85, hor: '#5c697d', low: '#4b586b', mid: '#3a4658', top: '#2f3a4b', cloudLit: '#76849b', cloudDark: '#303b4c' },
  'night rain': { exposure: 1.5, hor: '#5c697d', low: '#4b586b', mid: '#3a4658', top: '#2f3a4b', cloudLit: '#76849b', cloudDark: '#303b4c' }
};

const C = new THREE.Color(), bright = (a, o) => a[o] * .3 + a[o + 1] * .55 + a[o + 2] * .15;
export function pack(look, a = new Float32Array(KEYS.size)) {
  for (const [k, o, , t] of KEYS) { const v = look[k]; if (v === undefined) continue; if (t === 'c') { const [hex, f] = Array.isArray(v) ? v : [v, 1]; C.set(hex).multiplyScalar(f).toArray(a, o); } else if (t === 'n3') a.set(v, o); else a[o] = v; }
  return a;
}
// the look of an hour in clear weather -> the same hour in another weather
function weathered(hour, w, clear, base, gold) {
  const a = base.slice(), [tone, ...far] = CHANGE[w], T = C.set(tone).toArray(), l = bright(T, 0), keep = 1 - .55 * base[AT.night[0]];      // keep: by moonlight everything stays blue, whatever the weather
  for (const [k, o, , t] of KEYS) {
    if (t === 'c') { const b = bright(base, o), f = bright(gold, o) / bright(clear, o), m = far[PART[k] - 1] * keep; for (let i = 0; i < 3; i++) a[o + i] = (base[o + i] * (1 - m) + T[i] / l * b * m) * f; }
    else if (t === 'n3') for (let i = 0; i < 3; i++) a[o + i] = base[o + i] * gold[o + i] / clear[o + i];
    else if (OF_WEATHER.includes(k)) a[o] = gold[o] * ((WANE[k] || {})[hour] ?? 1); else if (ADDED.includes(k)) a[o] = base[o] + gold[o] - clear[o]; else if (k === 'moon') a[o] = base[o] * MOON[w]; else if (!OF_HOUR.includes(k)) a[o] = base[o] * (clear[o] ? gold[o] / clear[o] : 1);
  }
  return pack(FIX[hour + ' ' + w] || {}, a);
}
const AT = Object.fromEntries(KEYS.map(([k, o, s]) => [k, [o, s]]));
export const read = (a, k) => { const [o, s] = AT[k]; return s === 1 ? a[o] : a.subarray(o, o + s); };
export const write = (a, k, v) => { const [o, s] = AT[k]; if (s === 1) a[o] = v; else a.set(v, o); };
export function mix(out, a, b, k) { for (let i = 0; i < out.length; i++) out[i] = a[i] + (b[i] - a[i]) * k; return out; }

// PACKED[hour][weather] and PACKED.cave
export const PACKED = { gold: Object.fromEntries(WEATHERS.map(w => [w, pack(GOLD[w])])), cave: pack(CAVE) };
for (const [hour, look] of Object.entries(TIMES)) { const base = pack(look); PACKED[hour] = Object.fromEntries(WEATHERS.map(w => [w, w === 'clear' ? base : weathered(hour, w, PACKED.gold.clear, base, PACKED.gold[w])])); }
// the look of a weather at any moment of the day, T = 0..1
export function lookAt(out, w, T) { let i = 0; while (i < STOPS.length - 2 && T >= STOPS[i + 1][0]) i++; const [t0, a] = STOPS[i], [t1, b] = STOPS[i + 1]; return mix(out, PACKED[a][w], PACKED[b][w], Math.min(1, Math.max(0, (T - t0) / (t1 - t0)))); }

/* ================= the way of the sun ================= */
// [moment, degrees above the horizon, direction (180 is straight out to sea, 270 the left end of the beach)]. By day it stands behind the left shoulder of somebody who looks out to sea and lights the front of Es Vedra;
// then it wanders round to the left and forward, and sets beside the rock
const WAY = [[0, 50, 306], [.38, 44, 296], [.54, 26, 266], [.68, 7, 226], [.84, 1.6, 223], [.9, -1.6, 222], [1, -9, 220]], RAD = Math.PI / 180;
// smooth curve through the points that never swings beyond them (Fritsch and Carlson 1980)
const SLOPE = [1, 2].map(c => { const d = WAY.slice(1).map((p, i) => (p[c] - WAY[i][c]) / (p[0] - WAY[i][0])); return WAY.map((_, i) => i === 0 ? d[0] : i === WAY.length - 1 ? d[i - 1] : d[i - 1] * d[i] <= 0 ? 0 : 3 / (2 / d[i - 1] + 1 / d[i])); });
function along(T, c) { let i = 0; while (i < WAY.length - 2 && T >= WAY[i + 1][0]) i++; const a = WAY[i], b = WAY[i + 1], h = b[0] - a[0], t = Math.min(1, Math.max(0, (T - a[0]) / h)), m = SLOPE[c - 1]; return t === 0 ? a[c] : (1 + 2 * t) * (1 - t) * (1 - t) * a[c] + t * (1 - t) * (1 - t) * h * m[i] + t * t * (3 - 2 * t) * b[c] - t * t * (1 - t) * h * m[i + 1]; }
const S = new THREE.Vector3(), on = (out, up, turn) => S.setFromSphericalCoords(1, (90 - up) * RAD, turn * RAD).toArray(out);
export const sunAt = (out, T) => on(out, along(T, 1), along(T, 2));
// a bow stands opposite the sun and sinks as the sun climbs. By day the real one would be below the horizon: here it stays low over the sea
export const bowAt = (out, T) => { const up = along(T, 1); return on(out, up > 7 ? 7 + (up - 7) * .28 : up, along(T, 2)); };
