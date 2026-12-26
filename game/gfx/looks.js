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
  sunVis: 'n', disc: 'n', cover: 'n', cloudSoft: 'n', cloudS: 'n',                               // sun through the clouds, size of the disc, cloud cover, softness, strength of cloud shadows
  fogD: 'n', mist: 'n', fogF: 'n', dust: 'n',                                                    // haze per metre, mist per metre near the sea, how fast it thins out, sand/pollen in the air
  wind: 'n', waves: 'n', rain: 'n', storm: 'n', wet: 'n', puddle: 'n', rainbow: 'n', night: 'n', moon: 'n',
  exposure: 'n', sat: 'n', contrast: 'n', vig: 'n', shTint: 'n3', hiTint: 'n3'                   // grading
};
export const KEYS = []; { let o = 0; for (const [k, t] of Object.entries(FIELDS)) { const s = t === 'n' ? 1 : 3; KEYS.push([k, o, s, t]); o += s; } KEYS.size = o; }

/* ================= every weather in the golden evening ================= */
const CLEAR = {
  hor: ['#ffbd7a', 1.8], low: ['#ff9d74', 1.7], mid: '#bdaaea', top: '#6373b4', sunCol: ['#ff9a4e', 1.4], cloudLit: ['#ffb78e', 2.4], cloudDark: '#a193cc',
  sun: '#ffc48a', sunI: 6, amb: '#a4b8d6', ground: '#8f8272', ambI: 2.35, fill: '#ffd2b0', fillI: .75, envI: .6,
  sunVis: 1, disc: 1, cover: .38, cloudSoft: .5, cloudS: .22, fogD: .0006, mist: 0, fogF: .09, dust: .25,
  wind: .28, waves: .25, rain: 0, storm: 0, wet: 0, puddle: 0, rainbow: 0, night: 0, moon: 0,
  exposure: .66, sat: 1.06, contrast: .22, vig: .3, shTint: [.94, .99, 1.07], hiTint: [1.04, 1, .93]
};
const like = (base, o) => ({ ...base, ...o });
const GOLD = {
  // golden evening: warm low light, lilac air above, small clouds high up, big heaps on the horizon
  clear: CLEAR,
  // fresh sea wind: cooler and very clear, rows of torn clouds, their shadows run over the land, white caps
  windy: like(CLEAR, { hor: ['#ffd49a', 1.9], low: ['#ffb89a', 1.7], mid: ['#93acff', 1.35], top: '#6084c6', sunCol: ['#ffa860', 1.3], cloudLit: ['#ffe1ca', 3], cloudDark: '#9caadc', sun: '#ffd4a0', sunI: 6.4, amb: '#a2b9dc', fillI: .65, cover: .62, cloudS: .6, cloudSoft: .35, fogD: .00045, wind: .85, waves: .7, dust: .6, sat: 1.08, contrast: .26 }),
  // sea mist in the last light: Es Vedra floats above it
  mist: like(CLEAR, { hor: ['#ffc4a8', 2.2], low: ['#ffbeb2', 1.8], mid: ['#beb4ff', 1.5], top: '#a0b0f4', sunCol: ['#ffb27c', 1.1], cloudLit: ['#ffd1be', 2.4], cloudDark: '#c7c1f4', sun: '#ffd6ae', sunI: 2.8, amb: '#cbc4dc', ground: '#a48c78', ambI: 2, envI: .6, cover: .3, cloudS: 0, fogD: .0008, mist: .017, fogF: .1, dust: .1, wind: .1, waves: .12, wet: .18, sat: .98, contrast: .12 }),
  // warm summer rain under a closed grey ceiling, a golden strip stays open at the horizon
  rain: like(CLEAR, { hor: ['#ffb06e', 2.4], low: '#d8bcb0', mid: '#949bb2', top: '#747a8a', sunCol: ['#e09a62', .8], cloudLit: '#f0cdb6', cloudDark: '#6c7182', sun: '#ffcfa6', sunI: 1.6, amb: '#aab4d0', ground: '#77695c', ambI: 2, fillI: .5, envI: .75, sunVis: .35, disc: .3, cover: .92, cloudSoft: .7, cloudS: .3, fogD: .00062, mist: .0009, dust: 0, wind: .45, waves: .5, rain: .65, wet: 1, puddle: .8, exposure: .72, sat: 1, contrast: .18, vig: .34 }),
  // thunderstorm: slate and sulphur, black towers, a pale strip of light far out
  storm: like(CLEAR, { hor: ['#ffd596', 1.8], low: '#7c8792', mid: '#5c6674', top: '#3a4252', sunCol: ['#d99a5c', .8], cloudLit: '#c4c4bc', cloudDark: '#2f3542', sun: '#d5d3d0', sunI: .8, amb: '#93a4c6', ground: '#57554f', ambI: 2.1, fill: '#d8d4d0', fillI: .5, envI: .8, sunVis: .22, disc: 0, cover: 1, cloudSoft: .8, cloudS: .2, fogD: .0007, mist: .0012, dust: 0, wind: 1, waves: 1, rain: 1, storm: 1, wet: 1, puddle: 1, exposure: .82, sat: 1, contrast: .26, vig: .4, shTint: [.88, .98, 1.14], hiTint: [1.02, 1, .96] }),
  // the rain has just gone: washed blue, everything shines, rainbow opposite the sun
  after: like(CLEAR, { hor: ['#ffd9a2', 1.9], low: ['#ffbfa0', 1.6], mid: ['#88aafb', 1.35], top: '#5a83c9', sunCol: ['#ffa050', 1.5], cloudLit: ['#ffe0c6', 2.2], cloudDark: '#8f9ad4', sun: '#ffcc90', sunI: 6.4, amb: '#a4bada', cover: .55, cloudS: .35, fogD: .00045, mist: .001, dust: 0, wind: .3, waves: .35, wet: .85, puddle: 1, rainbow: 1, sat: 1.12, contrast: .24, exposure: .68 })
};
export const WEATHERS = Object.keys(GOLD);

/* ================= a clear day at the other times ================= */
const TIMES = {
  // high sun over a deep blue sky with white clouds: bright warm sand, turquoise water, short blue shadows
  day: like(CLEAR, { hor: ['#cfe6f4', 1.25], low: ['#9fcbf0', 1.2], mid: ['#5c9ee6', 1.15], top: ['#2a62c0', 1.1], sunCol: ['#fff0d2', .45], cloudLit: ['#fffaf2', 1.9], cloudDark: '#9cb6de', sun: '#fff0d4', sunI: 7.4, amb: '#a3c3f2', ground: '#b89f7e', ambI: 2.3, fill: '#fff2e2', fillI: .6, envI: .62, cloudS: .3, fogD: .00042, dust: .15, exposure: .6, sat: 1.12, contrast: .26, vig: .2, shTint: [.94, 1, 1.07], hiTint: [1.02, 1, .96] }),
  // the light turns yellow and long, the sky over the sea gets creamy
  late: like(CLEAR, { hor: ['#ffe6bc', 1.45], low: ['#ecd8c4', 1.25], mid: ['#88b0ee', 1.12], top: ['#3f6fc2', 1.05], sunCol: ['#ffd294', .85], cloudLit: ['#fff0da', 2.1], cloudDark: '#92a2d2', sun: '#ffdcac', sunI: 7, amb: '#a3bde4', ground: '#a4907a', ambI: 2.3, fill: '#ffe6cc', fillI: .65, cloudS: .28, fogD: .0005, dust: .2, exposure: .62, sat: 1.1, contrast: .25, vig: .25, shTint: [.94, .99, 1.07], hiTint: [1.03, 1, .95] }),
  // the sun touches the sea: a glowing strip, plum and deep blue above it, first stars
  dusk: like(CLEAR, { hor: ['#ff9c52', 1.5], low: ['#e8906e', .95], mid: ['#6c7eb2', .74], top: ['#2c4678', .7], sunCol: ['#ff8444', 1.8], cloudLit: ['#ffa27c', 1.35], cloudDark: ['#5a6498', .72], sun: '#ffaa74', sunI: 2.9, amb: '#8a9ed2', ground: '#6a5e60', ambI: 2, fill: '#f0b898', fillI: .7, envI: .7, sunVis: .64, cloudS: .12, fogD: .0007, dust: .15, wind: .24, waves: .22, night: .36, moon: .25, exposure: .86, sat: 1.02, contrast: .22, vig: .34, shTint: [.91, .98, 1.1], hiTint: [1.04, 1, .94] }),
  // the sun is gone, its light still stands over the water
  blue: like(CLEAR, { hor: ['#f0885a', 1.05], low: ['#a2748a', .72], mid: ['#4e629c', .6], top: ['#22386a', .6], sunCol: ['#ff6e3c', 5], cloudLit: ['#c08a9a', 1.02], cloudDark: ['#444a80', .66], sun: '#e0948c', sunI: 2, amb: '#7a8cc8', ground: '#4e4c5c', ambI: 2.1, fill: '#b8a4bc', fillI: .65, envI: .74, sunVis: .15, disc: .1, cloudS: .1, fogD: .0006, dust: .1, wind: .22, waves: .2, night: .47, moon: .45, exposure: .98, sat: 1.03, contrast: .21, vig: .35, shTint: [.9, .98, 1.12], hiTint: [1.04, 1, .95] }),
  // clear starry night with moon
  night: like(CLEAR, { hor: '#667b98', low: '#53688a', mid: '#3c4f6c', top: '#253250', sunCol: '#000000', cloudLit: ['#88a9ff', 1.1], cloudDark: '#43547a', sun: '#a9c2ff', sunI: 2, amb: '#6f86ba', ground: '#363c4c', ambI: 1.8, fill: '#8fa8e0', fillI: .62, envI: .75, sunVis: 0, disc: 0, cover: .3, cloudS: .12, fogD: .0005, dust: .1, wind: .22, waves: .2, night: 1, moon: 1, exposure: .95, sat: 1, contrast: .2, vig: .36, shTint: [.88, .97, 1.15], hiTint: [1.03, 1, .95] })
};
// where these looks stand on the way through the day: 0 morning .. .68 golden hour .. 1 moonlight
export const STOPS = [[0, 'day'], [.38, 'day'], [.54, 'late'], [.68, 'gold'], [.84, 'dusk'], [.9, 'blue'], [1, 'night']];
// inside Es Vedra. "sky" is the colour the dark air of the cave takes on
const CAVE = like(CLEAR, { hor: '#0d2a38', low: '#0b2330', mid: '#081a24', top: '#050f16', sunCol: '#000000', cloudLit: '#000000', cloudDark: '#000000', sun: '#000000', sunI: 0, ambI: 0, fillI: 0, envI: .3, sunVis: 0, disc: 0, cover: 0, cloudS: 0, fogD: .022, mist: 0, dust: .3, wind: .04, waves: .05, wet: .35, puddle: .3, exposure: .8, sat: 1.05, contrast: .22, vig: .45, shTint: [.9, 1, 1.1], hiTint: [1.05, 1, .93] });

/* ================= what a weather does to the light at any other time ================= */
// How much brighter or darker a weather makes each part of the light is read off the golden evening. Here is only written what colour it takes on:
// [tone, how far the colour goes there: sky low, sky high, clouds, light of the sun, light of the sky], 0 keeps the colour of the hour, 1 is the tone itself
const CHANGE = {
  windy: ['#a9c4ff', .05, .12, .1, .1, .1],
  mist: ['#dfe4f4', .45, .55, .5, .4, .5],
  rain: ['#a4abbc', .4, .84, .86, .5, .6],
  storm: ['#93a0b2', .62, .9, .92, .85, .5],
  after: ['#9cc0ff', .05, .12, .1, 0, .1]
};
const PART = { hor: 1, low: 1, mid: 2, top: 2, cloudLit: 3, cloudDark: 3, sun: 4, sunCol: 4, fill: 4, amb: 5, ground: 5 };
// numbers that belong to the weather alone, to the hour alone; all others are changed by the same share as in the golden evening
const OF_WEATHER = ['cover', 'cloudS', 'cloudSoft', 'mist', 'fogF', 'rain', 'storm', 'wet', 'puddle', 'rainbow', 'wind', 'waves', 'dust'], OF_HOUR = ['night'], ADDED = ['contrast', 'vig'];
// shadows of the clouds and rainbows lose strength with the sun. The moon hides behind every closed ceiling
const WANE = { cloudS: { dusk: .6, blue: .4, night: .5 }, rainbow: { day: .8, dusk: .7, blue: .4, night: .3 } }, MOON = { windy: 1, mist: .75, rain: .16, storm: .05, after: .9 };

// single corrections, 'hour weather': fields as above
const FIX = {
  'day storm': { exposure: .84 }, 'day rain': { exposure: .72 }, 'dusk storm': { exposure: 1.2 }, 'dusk rain': { exposure: 1.03 }, 'night storm': { exposure: 1.72 }, 'night rain': { exposure: 1.4 }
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
