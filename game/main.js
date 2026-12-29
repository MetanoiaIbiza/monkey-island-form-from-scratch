import * as THREE from './lib/three.js';
import { mergeGeometries } from './lib/three/utils/BufferGeometryUtils.js';
import { GLTFLoader } from './lib/three/loaders/GLTFLoader.js';
import { MeshoptDecoder } from './lib/three/libs/meshopt_decoder.module.js';
import * as SkeletonUtils from './lib/three/utils/SkeletonUtils.js';
import { TXT } from './story.js';
import './story_quests.js';
import { initQuests } from './quests.js';
import { createAudio } from './audio.js';
import { createVoices } from './voice.js';
import { createDuo, fillText, CALM } from './duo.js';
import { asPeople, growHair, faceOf, withPores } from './gfx/people.js';
import { createMoods, sheltered } from './moods.js';
import { noise2, fbm, sstep, lerp, tab, rnd, COAST, CLIFF, PATH, FLAT, TIDE, H, distPath, flattenPlaces, levelVillage, inlet } from './gfx/terrain.js';
import { solid, deck, onDeck, pushOut, inSolid } from './gfx/solid.js';
import { findWay, openPlace } from './way.js';
import { createParkour } from './parkour.js';
import { findTops } from './gfx/tops.js';
import { strawHeap, HEAPS } from './gfx/straw.js';
import { MOBILE, LITE, ENV, GFX, TEST, LIGHT, GROUND, SEA, setOwner, every, tickAll, mirrored, sortLayers, cullTiles, seeThrough } from './gfx/core.js';
import * as SkyFile from './gfx/sky.js';
import * as WeatherFile from './gfx/weather.js';
import * as LandFile from './gfx/land.js';
import * as SeaFile from './gfx/sea.js';
import * as FloraFile from './gfx/flora.js';
import * as FxFile from './gfx/fx.js';
import * as CaveFile from './gfx/cave.js';
import * as PostFile from './gfx/post.js';
import { buildProps } from './gfx/props.js';
import { makeGoat, makeKeeper } from './gfx/creatures.js';
import { loadCats, buildCats } from './gfx/cats.js';
import { loadScans } from './gfx/scans.js';
import { loadVedra } from './gfx/vedra.js';
import { buildFinds } from './gfx/finds.js';
import { buildFire } from './gfx/fire.js';
import { buildSigns } from './gfx/signs.js';
import * as VillageFile from './gfx/village.js';
import * as PoolsFile from './gfx/pools.js';
import { createTrip } from './gfx/crossing.js';
import { paintMap, toMap } from './gfx/map.js';
window.ISLAND = true;      // this browser could read all the files: without this sign index.html says that it is too old

const $ = s => document.querySelector(s);
const FILM = window.INTRO && window.INTRO.load ? window.INTRO : { on: false, hold: false, load() {}, begin() {}, quit() {}, logo() {} };      // the film in front of the loader: intro.js
const setLoad = (p, msg) => { FILM.load(p); const b = $('#lbar'); if (b) b.style.width = p + '%'; if (msg && $('#lmsg')) $('#lmsg').textContent = msg; };
const tick = () => new Promise(r => setTimeout(r, 0));

/* ================= language ================= */
const KEY = 'esvedra-3d-v1';
let SAVE = null;
try { SAVE = JSON.parse(localStorage.getItem(KEY)); } catch (e) {}
let LANG = SAVE && ['en', 'es'].includes(SAVE.lang) ? SAVE.lang : ((navigator.language || '').toLowerCase().startsWith('es') ? 'es' : 'en');
const textAt = path => { const at = T => path.split('.').reduce((o, k) => (o == null ? o : o[k]), T); return at(TXT[LANG]) ?? at(TXT.en); };
const t = (path, vars) => fillText(textAt(path), vars, true);   // for innerHTML: {you} and {dog} fill themselves in, typed names are escaped
const tRaw = (path, vars) => fillText(textAt(path), vars);      // the same for textContent and attributes

/* ================= procedural textures ================= */
function canvasTex(w, h, draw, repeat = 1, srgb = true) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); draw(g, w, h);
  const tx = new THREE.CanvasTexture(c); tx.wrapS = tx.wrapT = THREE.RepeatWrapping; tx.repeat.set(repeat, repeat);
  if (srgb) tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 8; return tx;
}
function noiseImage(g, w, h, sc, base, amp, oct = 5) {
  const im = g.createImageData(w, h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    // tileable noise via 4D-ish torus blend
    const u = x / w, v = y / h;
    const n = fbm(u * sc, v * sc, oct) * (1 - u) * (1 - v) + fbm((u - 1) * sc, v * sc, oct) * u * (1 - v) + fbm(u * sc, (v - 1) * sc, oct) * (1 - u) * v + fbm((u - 1) * sc, (v - 1) * sc, oct) * u * v;
    const k = base + n * amp, i = (y * w + x) * 4; im.data[i] = im.data[i + 1] = im.data[i + 2] = Math.max(0, Math.min(255, k)); im.data[i + 3] = 255;
  }
  g.putImageData(im, 0, 0);
}
function normalFromHeight(srcCanvas, strength = 2) {
  const w = srcCanvas.width, h = srcCanvas.height, sg = srcCanvas.getContext('2d').getImageData(0, 0, w, h).data;
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); const im = g.createImageData(w, h);
  const at = (x, y) => sg[(((y + h) % h) * w + ((x + w) % w)) * 4] / 255;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const dx = (at(x + 1, y) - at(x - 1, y)) * strength, dy = (at(x, y + 1) - at(x, y - 1)) * strength;
    const l = Math.hypot(dx, dy, 1), i = (y * w + x) * 4;
    im.data[i] = (-dx / l * .5 + .5) * 255; im.data[i + 1] = (-dy / l * .5 + .5) * 255; im.data[i + 2] = (1 / l * .5 + .5) * 255; im.data[i + 3] = 255;
  }
  g.putImageData(im, 0, 0);
  const tx = new THREE.CanvasTexture(c); tx.wrapS = tx.wrapT = THREE.RepeatWrapping; return tx;
}
function heightCanvas(w, sc, oct, base = 128, amp = 120) { const c = document.createElement('canvas'); c.width = c.height = w; noiseImage(c.getContext('2d'), w, w, sc, base, amp, oct); return c; }

/* ================= renderer / scenes ================= */
const canvas = $('#c');
const savedQ = (() => { try { return (JSON.parse(localStorage.getItem('esvedra-settings')) || {}).q; } catch (e) { return null; } })();
const renderer = (() => {
  try { return new THREE.WebGLRenderer({ canvas, antialias: (TEST.get('q') || savedQ) === 'low', powerPreference: 'high-performance' }); }      // from medium on gfx/post.js smooths the edges itself
  catch (e) { if (window.loadFailed) { loadFailed(); $('#lmsg').textContent = (window.INTRO || {}).lang === 'es' ? 'Este navegador no puede dibujar la isla: no permite gráficos 3D (WebGL 2).' : 'This browser cannot draw the island: it does not allow 3D graphics (WebGL 2).'; } throw e; }
})();
renderer.toneMapping = THREE.CustomToneMapping;            // film curve and colours: gfx/core.js
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true; renderer.shadowMap.autoUpdate = false;
renderer.shadowMap.type = LITE ? THREE.PCFShadowMap : THREE.PCFSoftShadowMap;
renderer.info.autoReset = false;

const world = new THREE.Scene();
const cave = new THREE.Scene();
let active = world;
const camera = new THREE.PerspectiveCamera(55, 1, .1, 9000); camera.layers.enable(1);   // layer 1: everything the sea does not mirror
const clock = new THREE.Clock();

const spots = [];   // interactables
const pickables = [];
const anims = [];   // per-frame callbacks
function spot(o) { o.r = o.r || 2.4; spots.push(o); if (o.obj) { o.obj.traverse(m => { if (m.isMesh) { m.userData.spot = o; pickables.push(m); } }); } return o; }

const std = (c, r = .8, m = 0, extra = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m, ...extra });
function mesh(geo, mat, x = 0, y = 0, z = 0, parent = null, shadow = true) { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = shadow; m.receiveShadow = true; if (parent) parent.add(m); return m; }

/* ---------- textures ---------- */
let TX = {};
function makeTextures() {
  const wc = heightCanvas(256, 4, 4);
  TX.waterN = normalFromHeight(wc, 5); TX.waterN.colorSpace = THREE.NoColorSpace;
  TX.wood = canvasTex(256, 256, (g, w, h) => { g.fillStyle = '#7a5434'; g.fillRect(0, 0, w, h); for (let i = 0; i < 260; i++) { g.strokeStyle = `rgba(${40 + rnd() * 40},${20 + rnd() * 25},10,.35)`; g.beginPath(); const y = rnd() * h; g.moveTo(0, y); g.bezierCurveTo(w * .3, y + rnd() * 6 - 3, w * .6, y + rnd() * 6 - 3, w, y); g.stroke(); } for (let i = 0; i < 8; i++) { g.fillStyle = 'rgba(30,18,8,.6)'; g.fillRect(0, i * 32, w, 1.5); } }, 1);
  TX.sail = canvasTex(128, 128, (g, w, h) => { g.fillStyle = '#efe4cc'; g.fillRect(0, 0, w, h); g.strokeStyle = 'rgba(120,90,60,.25)'; for (let i = 0; i < w; i += 16) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, h); g.stroke(); } }, 1);
  TX.paper = canvasTex(128, 96, (g, w, h) => { g.fillStyle = '#f2e6c8'; g.fillRect(0, 0, w, h); g.strokeStyle = '#6b3f22'; g.lineWidth = 1.4; for (let i = 0; i < 7; i++) { g.beginPath(); g.moveTo(12, 16 + i * 11); for (let x = 12; x < w - 12; x += 6) g.lineTo(x, 16 + i * 11 + Math.sin(x * .7 + i) * 1.4); g.stroke(); } g.strokeStyle = '#c9a77a'; g.lineWidth = 3; g.strokeRect(1, 1, w - 2, h - 2); }, 1);
  const sign = (g, w, h) => { g.fillStyle = '#4a2e18'; g.fillRect(0, 0, w, h); g.strokeStyle = '#2a180a'; g.lineWidth = 10; g.strokeRect(5, 5, w - 10, h - 10); g.font = 'bold 96px "Pirata One", Georgia, serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#f2c46d'; g.fillText("Pepa's", w / 2, h / 2 + 6); };
  TX.sign = canvasTex(512, 160, sign, 1); if (document.fonts) document.fonts.load('bold 96px "Pirata One"').then(() => { sign(TX.sign.image.getContext('2d'), 512, 160); TX.sign.needsUpdate = true; }).catch(() => { });      // painted again as soon as the font is there
  TX.painting = canvasTex(256, 200, (g, w, h) => {
    const gr = g.createLinearGradient(0, 0, 0, 125); gr.addColorStop(0, '#4a78c0'); gr.addColorStop(1, '#f0e2a0'); g.fillStyle = gr; g.fillRect(0, 0, w, 125);
    g.fillStyle = '#28709a'; g.fillRect(0, 125, w, 75); g.fillStyle = '#6e5070'; g.beginPath(); g.moveTo(60, 127); g.lineTo(140, 35); g.lineTo(215, 127); g.fill(); g.fillStyle = '#ffeeb0'; g.beginPath(); g.arc(205, 98, 14, 0, 7); g.fill();
    g.strokeStyle = '#2a1608'; g.lineWidth = 12; g.strokeRect(0, 0, w, h);
  }, 1);
  TX.happySign = canvasTex(256, 96, (g, w, h) => { g.fillStyle = '#8a6a44'; g.fillRect(0, 0, w, h); g.font = 'bold 64px Georgia, serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#2a1608'; g.fillText('HAPPY', w / 2, h / 2 + 4); }, 1);
  TX.plaque = canvasTex(256, 256, (g, w, h) => {
    g.fillStyle = '#d9c09a'; g.fillRect(0, 0, w, h); g.globalAlpha = .3; noiseOverlay(g, w, h); g.globalAlpha = 1;
    g.strokeStyle = '#4a2e18'; g.fillStyle = '#4a2e18'; g.lineWidth = 7; g.lineCap = 'round';
    g.beginPath(); g.arc(70, 70, 20, 0, 7); g.stroke(); for (let a = 0; a < 8; a++) { const c = Math.cos(a * Math.PI / 4), s = Math.sin(a * Math.PI / 4); g.beginPath(); g.moveTo(70 + c * 30, 70 + s * 30); g.lineTo(70 + c * 42, 70 + s * 42); g.stroke(); }
    g.beginPath(); g.moveTo(80, 140); g.quadraticCurveTo(105, 115, 128, 140); g.quadraticCurveTo(152, 165, 176, 140); g.stroke();
    g.beginPath(); g.arc(185, 200, 30, Math.PI * .35, Math.PI * 1.65); g.arc(200, 200, 24, Math.PI * 1.55, Math.PI * .45, true); g.fill();
  }, 1);
  TX.sym = {};
  for (const s of ['moon', 'star', 'sun', 'wave']) TX.sym[s] = canvasTex(128, 128, (g, w, h) => {
    const gr = g.createRadialGradient(64, 60, 10, 64, 64, 64); gr.addColorStop(0, '#c9b08a'); gr.addColorStop(1, '#8a7258'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
    g.fillStyle = g.strokeStyle = '#3e2a1e'; g.lineWidth = 8; g.lineCap = 'round';
    if (s === 'sun') { g.beginPath(); g.arc(64, 64, 18, 0, 7); g.fill(); for (let a = 0; a < 8; a++) { const c = Math.cos(a * Math.PI / 4), si = Math.sin(a * Math.PI / 4); g.beginPath(); g.moveTo(64 + c * 28, 64 + si * 28); g.lineTo(64 + c * 40, 64 + si * 40); g.stroke(); } }
    if (s === 'moon') { g.beginPath(); g.arc(64, 64, 34, Math.PI * .3, Math.PI * 1.7); g.arc(80, 64, 28, Math.PI * 1.6, Math.PI * .4, true); g.fill(); }
    if (s === 'star') { g.beginPath(); for (let i = 0; i < 10; i++) { const r = i % 2 ? 15 : 38, a = -Math.PI / 2 + i * Math.PI / 5; g.lineTo(64 + Math.cos(a) * r, 64 + Math.sin(a) * r); } g.fill(); }
    if (s === 'wave') { g.beginPath(); g.moveTo(22, 70); g.quadraticCurveTo(43, 40, 64, 70); g.quadraticCurveTo(85, 100, 106, 70); g.stroke(); }
  }, 1);
  TX.glow = canvasTex(128, 128, (g, w, h) => { const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, 'rgba(255,230,160,1)'); gr.addColorStop(.3, 'rgba(255,200,110,.5)'); gr.addColorStop(1, 'rgba(255,190,90,0)'); g.fillStyle = gr; g.fillRect(0, 0, w, h); }, 1);
}
function noiseOverlay(g, w, h) { for (let i = 0; i < w * h / 6; i++) { const v = rnd() * 255 | 0; g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(rnd() * w, rnd() * h, 1.5, 1.5); } }

let water, vedraMesh, sky, wx, post, land, fx, fire, finds, quests, moods, village, trip; const _look = new THREE.Vector3();
// who builds what. Each graphics file builds its part of the picture; the picture studio can swap a single one while the game runs
const PARTS = {
  sky: m => { sky = m.buildSky({ renderer, world }); },
  weather: m => { wx = m.buildWeather({ world, cave, camera, renderer, TX }); },
  land: m => { land = m.buildLand({ renderer, world }); vedraMesh = land.vedra; },
  sea: m => { water = m.buildSea({ renderer, world, camera, TX }).water; },
  flora: m => { m.buildFlora({ renderer, world, camera }); },
  fx: m => { fx = m.buildFx({ renderer, world, cave, camera, TX, host }); },
  cave: m => { Object.assign(CAVE, m.buildCaveScene({ renderer, cave, TX, std, mesh })); },
  post: m => { post = m.buildPost({ renderer, camera, world, cave }); },
  pools: m => { m.buildPools({ renderer, world, camera, TX, std, mesh }); },
  village: m => { village = m.buildVillage({ renderer, world, camera, TX, std, mesh, canvasTex, props }); }
};
function putPart(name, file) {
  const had = [new Set(world.children), new Set(cave.children)]; setOwner(name); PARTS[name](file); setOwner('');
  [world, cave].forEach((s, i) => { for (const o of s.children) if (!had[i].has(o)) o.userData.part = name; });
}

/* ---------- Blender assets ---------- */
const GLB = {};
const gltfLoader = new GLTFLoader(); gltfLoader.setMeshoptDecoder(MeshoptDecoder);
// graphics memory: phones get the pictures on the figures at half size, in the light quality at a quarter. The player's face stays sharper than the rest
async function slim(g) {
  const cap = SET.q === 'low' ? 512 : LITE ? 1024 : 4096, jobs = new Map();
  g.scene.traverse(o => { const mt = o.material; if (mt) for (const k in mt) { const x = mt[k], im = x && x.isTexture && x.source.data; if (!im || jobs.has(x.source)) continue;
    const s = cap * (/^hero_skin/.test(mt.name) ? 2 : /^hero_(boots|trousers)/.test(mt.name) && LITE ? .5 : 1) / Math.max(im.width, im.height); if (s < 1) jobs.set(x.source, [x, im, Math.round(im.width * s), Math.round(im.height * s)]); } });
  await Promise.all([...jobs.values()].map(async ([x, im, w, h]) => { try { const b = await createImageBitmap(im, { resizeWidth: w, resizeHeight: h, resizeQuality: 'high', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); if (b.width === w && b.height === h) { x.source.data = b; x.needsUpdate = true; im.close && im.close(); } } catch (e) { /* this browser cannot do it: the picture stays as it is */ } }));
}
// The files of the figures carry their data as text. A page on claude.ai must not open "data:" addresses (GLTFLoader would), so the text is unpacked here and handed on as one binary file (GLB)
async function openModel(url, again) {
  const r = await fetch(url, again ? { cache: 'reload' } : {}); if (!r.ok) throw new Error('HTTP ' + r.status);
  const j = await r.json(), b = { byteLength: 0 }, at = [], rest = []; let raw = '';
  // the movements for jumping and climbing are a second piece of data: all pieces become one
  j.buffers.forEach((x, i) => { if (x.uri) { at[i] = [0, raw.length]; raw += atob(x.uri.slice(x.uri.indexOf(',') + 1)); while (raw.length % 8) raw += '\0'; } else { rest.push(x); at[i] = [rest.length, 0]; } }); b.byteLength = raw.length; j.buffers = [b, ...rest];
  for (const v of j.bufferViews) for (const o of [v, v.extensions && v.extensions.EXT_meshopt_compression]) if (o) { const [n, add] = at[o.buffer]; o.buffer = n; o.byteOffset = (o.byteOffset || 0) + add; }
  const txt = new TextEncoder().encode(JSON.stringify(j)), a = txt.length + 3 & ~3, n = raw.length + 3 & ~3, out = new ArrayBuffer(28 + a + n), v = new DataView(out), u = new Uint8Array(out);
  [0x46546C67, 2, out.byteLength, a, 0x4E4F534A].forEach((x, i) => v.setUint32(i * 4, x, true)); u.fill(32, 20, 20 + a); u.set(txt, 20);
  v.setUint32(20 + a, n, true); v.setUint32(24 + a, 0x004E4942, true); for (let i = 0; i < raw.length; i++) u[28 + a + i] = raw.charCodeAt(i);
  return gltfLoader.parseAsync(out, 'assets/');
}
// gives back the names of the figures that did not arrive, after three tries each
async function loadAssets(onp) {
  const names = ['hero', 'dog', 'tomeu', 'pepa', 'bruno', 'goat', 'keeper'], lost = []; let done = 0;
  const file = n => LITE && ['tomeu', 'pepa', 'bruno'].includes(n) ? n + '_m' : n;   // phones get lighter models
  if (LITE) gltfLoader.manager.setURLModifier(u => u.replace(/(hero_A_24|hero_A_35|dog_2|tomeu_8|bruno_0|pepa_4)\.webp$/, '$1_m.webp'));      // and smaller pictures: slim() would shrink these after loading anyway
  await Promise.all(names.map(async n => {
    for (let k = 0; k < 3 && !GLB[n]; k++) try { if (k) await new Promise(r => setTimeout(r, 500 * k * k)); const g = await openModel(`assets/${file(n)}.gltf.json`, k > 0); await slim(g); GLB[n] = g; } catch (e) { console.warn('asset', n, String(e && e.message || e).slice(0, 200)); }
    if (!GLB[n]) lost.push(n); onp(++done / names.length);
  }));
  return lost;
}
function prepModel(o) { o.traverse(m => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; m.frustumCulled = false;
  if (LITE && m.material.isMeshPhysicalMaterial) { const p = m.material; m.material = new THREE.MeshStandardMaterial(); THREE.MeshStandardMaterial.prototype.copy.call(m.material, p); m.material.name = p.name; }   // plain skin and cloth shading on phones
  const ms = Array.isArray(m.material) ? m.material : [m.material]; ms.forEach(mt => { if (mt) { mt.envMapIntensity = .9; mt.defines = { ...mt.defines, ENV_NOOCC: '', ENV_SOAK: '.45' }; if (mt.sheen) mt.sheen = Math.min(mt.sheen, .5); } }); } }); }
// skin, hair and cloth of the islanders catch the light like those of the player (gfx/people.js)
function peopleLight(mt, kind) { if (kind && mt.isMeshStandardMaterial && !mt.userData.people) { mt.userData.people = kind; const pores = kind === 'SKIN' && !LITE; mt.onBeforeCompile = sh => { if (pores) withPores(sh); sh.fragmentShader = asPeople(sh.fragmentShader, kind); }; mt.customProgramCacheKey = () => 'people' + kind + (pores ? 'p' : ''); } }
const HAIR = { bruno: { beard: ['#22160d', '#8a5f3c'], hair: ['#1c120a', '#74502f'] }, tomeu: { beard: ['#98928a', '#f6f2ea'], hair: ['#98928a', '#efebe2'] } };
const AX = new THREE.Vector3(1, 0, 0), AY = new THREE.Vector3(0, 1, 0), AZ = new THREE.Vector3(0, 0, 1);
// Gestures and sitting: bones turned about axes of the figure's own frame, on top of the running clip. before() takes last frame's turns out again, so nothing adds up
function poser(root, model) {
  const q0 = new THREE.Quaternion(), q1 = new THREE.Quaternion(), q2 = new THREE.Quaternion(), q3 = new THREE.Quaternion(), v = new THREE.Vector3(), was = new Map();
  return {
    bone: n => model.getObjectByName(n) || null,
    before() { for (const [b, q] of was) b.quaternion.copy(q); was.clear(); },
    turn(b, ax, ang) { if (!b || !ang) return; if (!was.has(b)) was.set(b, b.quaternion.clone()); b.parent.getWorldQuaternion(q0); root.getWorldQuaternion(q1); v.copy(ax).applyQuaternion(q1); q2.setFromAxisAngle(v, ang); q3.copy(q0).invert().multiply(q2).multiply(q0); b.quaternion.premultiply(q3); b.updateWorldMatrix(false, false); }
  };
}
function makeChar(name, cfg) { // the people of the coast; the player and the dog are made in duo.js
  const g = GLB[name]; if (!g) return makeHuman(cfg);
  const root = new THREE.Group(); const model = SkeletonUtils.clone(g.scene); root.add(model); prepModel(model);
  { model.updateMatrixWorld(true); const bb = new THREE.Box3().setFromObject(model); if (isFinite(bb.min.y) && Math.abs(bb.min.y) > .02) model.position.y -= bb.min.y; }
  model.traverse(m => { if (m.isMesh) { const ms = Array.isArray(m.material) ? m.material : [m.material]; ms.forEach(mt => { if (!mt) return; const nm = mt.name || '';
    if (mt.alphaTest > 0) { mt.transparent = false; mt.depthWrite = true; m.castShadow = !/lashes|brows/.test(nm); }
    if (/_skin$/.test(nm)) { mt.roughness = .5; if ('sheen' in mt) { mt.sheen = .35; mt.sheenRoughness = .55; mt.sheenColor && mt.sheenColor.set('#ffcfb8'); } }
    if (/_eyes$/.test(nm)) { mt.roughness = .08; }
    if (/_teeth$/.test(nm)) { mt.roughness = .3; mt.envMapIntensity = .35; m.castShadow = false; }
    peopleLight(mt, /_skin$/.test(nm) ? 'SKIN' : /_(hair|brows|lashes)$/.test(nm) ? 'HAIR' : /_(eyes|teeth)$/.test(nm) ? '' : 'CLOTH');
  }); } });
  // beards and short hair grow out of the skin; its vertex colour says where and how long, so it must not tint the skin itself
  let hairFx = null; { const skins = []; model.traverse(m => { if (m.isSkinnedMesh && m.geometry.attributes.color && /_skin$/.test(m.material.name || '')) skins.push(m); }); for (const m of skins) { m.material.vertexColors = false; m.material.needsUpdate = true; if (HAIR[name]) hairFx = growHair(m, { ...HAIR[name], shells: LITE ? 9 : 18 }); } }
  const face = faceOf(model), mixer = new THREE.AnimationMixer(model), acts = {};
  for (const c of g.animations) acts[c.name] = mixer.clipAction(c);
  let curName = 'idle'; if (acts.idle) acts.idle.play();
  // head bone = highest bone near the centre line (names are stripped by compression)
  model.updateMatrixWorld(true); let headBone = null, best = -1e9;
  model.traverse(b => { if (b.isBone) { const p = b.getWorldPosition(new THREE.Vector3()); const score = Math.abs(p.x) < .03 ? p.y : -1e9; if (score > best) { best = score; headBone = b; } } });
  const P = poser(root, model), bn = P.bone, turn = P.turn, B = { tl: bn('thigh_l'), tr: bn('thigh_r'), cl: bn('calf_l'), cr: bn('calf_r'), fl: bn('foot_l'), fr: bn('foot_r'), ur: bn('upperarm_r'), lr: bn('lowerarm_r'), hr: bn('hand_r'), ul: bn('upperarm_l'), ll: bn('lowerarm_l'), hl: bn('hand_l'), sp: bn('spine_02') };
  const gest = { k: 0, want: 0, ph: Math.random() * 9, t: 0 }, head = { rotation: { x: 0, y: 0 } }, self = { sit: 0 };
  const anim = (dt, speed) => {
    let want = speed > 3 ? 'run' : speed > .3 ? 'walk' : 'idle'; if (!acts[want]) want = 'idle';
    if (want !== curName && acts[want]) { const a = acts[want]; a.reset().play(); if (acts[curName]) a.crossFadeFrom(acts[curName], .3, false); curName = want; }
    if (acts.walk) acts.walk.timeScale = Math.max(.6, speed / 1.3); if (acts.run) acts.run.timeScale = Math.max(.8, speed / 3.15);
    P.before(); mixer.update(dt);
    if (headBone && (head.rotation.x || head.rotation.y)) { turn(headBone, AY, head.rotation.y); turn(headBone, AX, head.rotation.x); }
    if (self.sit && B.tl) { turn(B.sp, AX, .10); for (const [a, b, c, s] of [[B.tl, B.cl, B.fl, 1], [B.tr, B.cr, B.fr, -1]]) { turn(a, AX, -1.42); turn(a, AY, s * .16); turn(b, AX, 1.50); turn(c, AX, -.10); } }
    gest.k += (gest.want - gest.k) * Math.min(1, dt * 3.5);
    if (gest.k > .01 && B.ur) {
      gest.t += dt; const g = gest.k, w = gest.t + gest.ph, a = .5 + .5 * Math.sin(w * 1.13), b = .5 + .5 * Math.sin(w * .87 + 2.1), beat = Math.sin(w * 5.2) * .5 + Math.sin(w * 3.1) * .5;
      turn(B.ur, AX, -g * (.16 + .16 * a)); turn(B.ur, AZ, -g * .10 * a); turn(B.lr, AX, -g * (.55 + .75 * a + .09 * beat)); turn(B.lr, AY, g * .35 * a); turn(B.hr, AZ, g * (.25 * a + .10 * beat));
      turn(B.ul, AX, -g * (.06 + .10 * b * b)); turn(B.ll, AX, -g * (.25 + .60 * b * b + .06 * beat)); turn(B.ll, AY, -g * .3 * b * b); turn(B.sp, AY, g * .05 * Math.sin(w * .7));
    }
  };
  return Object.assign(self, { root, head, anim, face, hairFx, headBone, gest, handL: B.hl, arms: [] });
}

/* ---------- characters ---------- */
function capsule(r, len, mat, parent, x, y, z) { return mesh(new THREE.CapsuleGeometry(r, len, 6, 14), mat, x, y, z, parent); }
function makeHuman(o) {
  const root = new THREE.Group(); const skin = std(o.skin, .55), shirt = std(o.shirt, .85), pants = std(o.pants, .85), shoe = std('#2e1e14', .6), dark = std('#1a120c', .3);
  const body = new THREE.Group(); root.add(body);
  const legs = [-1, 1].map(s => { const g = new THREE.Group(); g.position.set(s * .1, .9, 0); body.add(g); capsule(.075, .7, pants, g, 0, -.43, 0); const sh = mesh(new THREE.BoxGeometry(.12, .08, .25), shoe, 0, -.86, .05, g); return g; });
  const torso = capsule(.19, .36, shirt, body, 0, 1.26, 0); torso.scale.set(1, 1, .72);
  if (o.belly) { const b = mesh(new THREE.SphereGeometry(.2, 16, 12), shirt, 0, 1.12, .07, body); b.scale.set(1.05, .9, .9); }
  const arms = [-1, 1].map(s => { const g = new THREE.Group(); g.position.set(s * .25, 1.45, 0); body.add(g); capsule(.055, .48, o.sleeve ? std(o.sleeve, .85) : shirt, g, 0, -.27, 0); mesh(new THREE.SphereGeometry(.06, 12, 10), skin, 0, -.56, 0, g); g.rotation.z = s * .08; return g; });
  const head = new THREE.Group(); head.position.set(0, 1.66, 0); body.add(head);
  capsule(.055, .08, skin, head, 0, -.06, 0);
  const sk = mesh(new THREE.SphereGeometry(.125, 24, 18), skin, 0, .08, 0, head); sk.scale.set(.95, 1.08, 1);
  for (const s of [-1, 1]) { mesh(new THREE.SphereGeometry(.018, 10, 8), dark, s * .045, .1, .112, head); mesh(new THREE.SphereGeometry(.03, 10, 8), skin, s * .118, .07, 0, head); }
  const nose = mesh(new THREE.ConeGeometry(.02, .05, 8), skin, 0, .065, .125, head); nose.rotation.x = Math.PI / 2;
  if (o.extra) o.extra({ root, body, head, torso, std, mesh, capsule });
  root.traverse(m => { if (m.isMesh) { m.castShadow = true; } });
  let ph = 0;
  const anim = (dt, speed) => {
    ph += dt * (2 + speed * 1.7); const sw = Math.min(1, speed / 3) * .7;
    legs[0].rotation.x = Math.sin(ph) * sw; legs[1].rotation.x = -Math.sin(ph) * sw;
    arms[0].rotation.x = -Math.sin(ph) * sw * .8; arms[1].rotation.x = Math.sin(ph) * sw * .8;
    body.position.y = Math.abs(Math.sin(ph)) * .04 * Math.min(1, speed / 2) + (speed < .1 ? Math.sin(clock.elapsedTime * 1.6) * .006 : 0);
  };
  return { root, head, anim, arms };
}
// stand-in for the player if the model cannot be loaded
const HERO = { skin: '#d8a47f', shirt: '#2f6d78', pants: '#25324a', extra: ({ head, body, mesh, std, capsule }) => {
  const hair = std('#4a3324', .85), beard = std('#5a4334', .9), dark = std('#15110e', .25);
  const top = mesh(new THREE.SphereGeometry(.128, 20, 12, 0, Math.PI * 2, 0, Math.PI * .42), hair, 0, .1, -.012, head); top.scale.set(.98, 1.25, 1.04);
  const b = mesh(new THREE.SphereGeometry(.122, 20, 14, 0, Math.PI * 2, Math.PI * .55, Math.PI * .45), beard, 0, .075, .008, head); b.scale.set(.97, 1.14, 1.04);
  for (const s of [-1, 1]) { const g = mesh(new THREE.CylinderGeometry(.036, .036, .014, 18), dark, s * .046, .1, .122, head); g.rotation.x = Math.PI / 2; }
  mesh(new THREE.BoxGeometry(.04, .01, .012), dark, 0, .106, .13, head);
  for (const s of [-1, 1]) { const st = mesh(new THREE.BoxGeometry(.03, .5, .012), std('#1c1a1a', .7), s * .1, 1.28, .145, body); st.rotation.x = -.04; }
} };
const TOMEU = { name: 'Tomeu', skin: '#c48a60', shirt: '#3d5a80', pants: '#6b4f3a', belly: true, extra: ({ head, mesh, std }) => {
  const beard = std('#e8e2d6', .9); const b = mesh(new THREE.SphereGeometry(.12, 16, 12), beard, 0, -.0, .06, head); b.scale.set(1, 1.1, .8);
  mesh(new THREE.CylinderGeometry(.14, .135, .07, 20), std('#25374d', .8), 0, .19, 0, head); const br = mesh(new THREE.CylinderGeometry(.13, .13, .015, 20, 1, false, -Math.PI / 2, Math.PI), std('#25374d', .8), 0, .16, .06, head);
} };
const PEPA = { name: 'Pepa', skin: '#d49c74', shirt: '#9a2f3c', pants: '#9a2f3c', sleeve: '#9a2f3c', extra: ({ head, body, mesh, std }) => {
  const hair = std('#2e1c12', .7); mesh(new THREE.SphereGeometry(.135, 18, 14), hair, 0, .11, -.02, head); mesh(new THREE.SphereGeometry(.07, 14, 10), hair, 0, .2, -.1, head);
  const sk = mesh(new THREE.CylinderGeometry(.2, .32, .6, 20), std('#9a2f3c', .85), 0, .66, 0, body);
  const ap = mesh(new THREE.BoxGeometry(.3, .55, .02), std('#f2ece0', .9), 0, .95, .17, body);
  mesh(new THREE.TorusGeometry(.03, .012, 6, 12), std('#e8483a', .6), .06, .22, -.06, head);
} };
const BRUNO = { name: 'Bruno', skin: '#e0b48e', shirt: '#e2d6ba', pants: '#4a4a5a', extra: ({ head, body, mesh, std }) => {
  const b = mesh(new THREE.SphereGeometry(.15, 18, 10), std('#7a2e3a', .8), -.02, .18, -.01, head); b.scale.set(1.15, .35, 1.1); b.rotation.z = .2;
  const mu = mesh(new THREE.CapsuleGeometry(.014, .06, 4, 8), std('#5a2e14', .8), 0, .035, .118, head); mu.rotation.z = Math.PI / 2;
  const sc = mesh(new THREE.TorusGeometry(.08, .03, 8, 16), std('#c9883a', .8), 0, 1.58, 0, body); sc.rotation.x = Math.PI / 2;
  const smock = mesh(new THREE.CylinderGeometry(.22, .3, .5, 18), std('#e2d6ba', .9), 0, .98, 0, body);
} };

function makeDog() {
  const root = new THREE.Group(), body = new THREE.Group(); root.add(body);
  const blk = std('#1c1a1a', .55), wht = std('#f2efe8', .6), pink = std('#d98a8a', .5), eye = std('#3a1e0e', .2), red = std('#b52a2a', .5);
  const torso = capsule(.17, .42, blk, body, 0, .5, 0); torso.rotation.x = Math.PI / 2; torso.scale.set(1.08, 1, .95);
  const chest = mesh(new THREE.SphereGeometry(.16, 16, 12), wht, 0, .45, .2, body); chest.scale.set(.9, 1.1, .8);
  const belly = mesh(new THREE.SphereGeometry(.14, 14, 10), wht, 0, .4, .02, body); belly.scale.set(.85, .7, 1.6);
  const head = new THREE.Group(); head.position.set(0, .66, .36); body.add(head);
  const sk = mesh(new THREE.SphereGeometry(.14, 20, 16), blk, 0, 0, 0, head); sk.scale.set(1.15, .95, 1.05);
  const muz = mesh(new THREE.SphereGeometry(.09, 16, 12), wht, 0, -.04, .12, head); muz.scale.set(1.1, .8, 1.1);
  const blaze = mesh(new THREE.BoxGeometry(.04, .14, .1), wht, 0, .05, .11, head); blaze.rotation.x = -.4;
  mesh(new THREE.SphereGeometry(.03, 10, 8), std('#111', .3), 0, -.01, .22, head);
  for (const s of [-1, 1]) { mesh(new THREE.SphereGeometry(.022, 10, 8), eye, s * .065, .04, .115, head); const ear = mesh(new THREE.ConeGeometry(.05, .09, 4), blk, s * .1, .12, -.02, head); ear.rotation.set(-.3, 0, s * -.6); }
  const tongue = mesh(new THREE.BoxGeometry(.04, .015, .07), pink, 0, -.1, .15, head); tongue.rotation.x = .5;
  const collar = mesh(new THREE.TorusGeometry(.11, .025, 8, 20), red, 0, .58, .3, body); collar.rotation.x = Math.PI / 2 - .6;
  const legs = [[-.1, .2], [.1, .2], [-.1, -.2], [.1, -.2]].map(([x, z], i) => { const g = new THREE.Group(); g.position.set(x, .42, z); body.add(g); capsule(.048, .26, blk, g, 0, -.2, 0); mesh(new THREE.SphereGeometry(.055, 10, 8), wht, 0, -.37, .02, g); return g; });
  const tail = new THREE.Group(); tail.position.set(0, .56, -.32); body.add(tail); const tl = capsule(.025, .2, blk, tail, 0, .1, -.04); tl.rotation.x = -.5;
  root.traverse(m => { if (m.isMesh) m.castShadow = true; });
  let ph = 0, wag = 0;
  const anim = (dt, speed, sit) => {
    ph += dt * (3 + speed * 2.4); wag += dt * (speed > .2 ? 9 : 14);
    const s = Math.min(1, speed / 3) * .7;
    legs[0].rotation.x = Math.sin(ph) * s; legs[3].rotation.x = Math.sin(ph) * s; legs[1].rotation.x = -Math.sin(ph) * s; legs[2].rotation.x = -Math.sin(ph) * s;
    const sitK = sit ? 1 : 0; body.rotation.x = lerp(body.rotation.x, -.45 * sitK, .1); body.position.y = lerp(body.position.y, -.12 * sitK, .1) + Math.abs(Math.sin(ph)) * .02 * s;
    legs[2].rotation.x += sitK * 1.2; legs[3].rotation.x += sitK * 1.2; legs[0].rotation.x += sitK * .45; legs[1].rotation.x += sitK * .45;
    tail.rotation.y = Math.sin(wag) * .7; head.rotation.x = sit ? .35 : 0; tongue.visible = speed > .5 || sit;
  };
  return { root, head, anim, collar };
}
/* things and animals: how they look is in gfx/props.js and gfx/creatures.js, what they do in the story stays here */
let props;
/* ================= game state ================= */
const fresh = () => ({ v: 1, lang: LANG, scene: 'world', p: [10, 8], yaw: 0, inv: [], f: {}, seq: [], disc: { beach: 1 } });
// saves of every older version load: damaged or missing parts are replaced, all flags stay as they are
function tidy(o) {
  if (!o || o.v !== 1 || !o.f || typeof o.f !== 'object') return fresh();
  const s = { ...fresh(), ...o }, list = (v, ok) => Array.isArray(v) ? [...new Set(v)].filter(ok) : [];
  if (!Array.isArray(s.p) || s.p.length !== 2 || !s.p.every(Number.isFinite)) s.p = fresh().p; if (!Number.isFinite(s.yaw)) s.yaw = 0; if (!s.disc || typeof s.disc !== 'object') s.disc = { beach: 1 };
  for (const k of ['q', 'col', 'cats']) if (!s[k] || typeof s[k] !== 'object' || Array.isArray(s[k])) s[k] = {}; for (const k of ['xp', 'fishN', 'fetchN', 'raceBest']) if (k in s && !Number.isFinite(s[k])) delete s[k];
  s.inv = list(s.inv, i => Object.keys(TXT.en.items).includes(i)); s.seq = list(s.seq, i => STONES.includes(i)); s.scene = s.scene === 'cave' ? 'cave' : 'world';
  if (s.f.free) s.inv = s.inv.filter(i => i !== 'key'); else if (s.f.gotKey && !s.inv.includes('key')) delete s.f.gotKey;     // the key of the chest cannot get lost
  // what was taken and is still needed is in the bag, whatever the flags say
  for (const [got, done, i] of [['drift', 'door', 'driftwood'], ['oar', 'oarGiven', 'oar'], ['shell', 'line', 'shell'], ['bisc', 'goat', 'biscuit'], ['rose', 'gaveRose', 'rosemary'], ['line', 'gotLantern', 'line'], ['gotLantern', 'lanternGiven', 'lantern']]) if (s.f[got] && !s.f[done] && !s.inv.includes(i)) s.inv.push(i);
  if (s.scene === 'cave' && !s.f.lit && !s.inv.includes('lantern')) s.inv.push('lantern');
  return s;
}
const STONES = ['moon', 'star', 'sun', 'wave'], ORDER = ['sun', 'wave', 'moon'];
let S = tidy(SAVE);
const hadSave = !!(SAVE && SAVE.v === 1 && Object.keys(SAVE.f || {}).length + (SAVE.inv || []).length + Object.keys(SAVE.col || {}).length + Math.max(0, Object.keys(SAVE.disc || {}).length - 1));      // who only explored has something to go on with, too
let F = S.f, sel = null;
const has = i => S.inv.includes(i);
const save = () => { if (!player || trip && trip.active) return; S.lang = LANG; if (STATE !== 'title') { S.p = active === world && park && park.busy && park.safe || [player.root.position.x, player.root.position.z]; S.yaw = cam.yaw; } try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {} };
const add = i => { if (!has(i)) { S.inv.push(i); AUDIO.play('pickup'); if (fire && player && active === world) fire.sparkle(_look.copy(player.root.position).setY(player.root.position.y + .9), .7); toast(t('U.gotItem'), t('items.' + i)[0], 'assets/icon_' + i + '.webp'); } renderInv(); };
const drop = i => { S.inv = S.inv.filter(x => x !== i); if (sel === i) sel = null; renderInv(); };
const PAGEKEYS = ['beach', 'bar', 'tower', 'quarry', 'cave'];
const nPages = () => PAGEKEYS.filter(k => F['pg_' + k]).length;

/* ================= world population ================= */
let duo, player, dog, goat, pepa, tomeu, bruno, keeper, tomeuCave;
const npcs = [];
const pageObjs = {};
let doorPivot, oarInTower, roseBush, lampHang, keyObj, boat, caveBoat;
function placeAt(o, x, z, dy = 0) { o.position.set(x, H(x, z) + dy, z); return o; }
const lookAtY = (o, x, z) => { o.rotation.y = Math.atan2(x - o.position.x, z - o.position.z); };

function buildPlaces() {
  props = buildProps({ TX, GLB, std, mesh });
  /* --- beach: Tomeu, boat, driftwood, shell --- */
  boat = props.boat(); boat.position.set(13, 0, -6.5); boat.rotation.y = 1.25; world.add(boat);
  { // the boat rides on the waves the sea really has at this place: height from the middle, tilt from bow, stern and sides
    const X = boat.position.x, Z = boat.position.z, a = boat.rotation.y, fx = Math.sin(a), fz = Math.cos(a); boat.rotation.order = 'YXZ';
    anims.push(tt => {
      if (trip && trip.active) return; const h = SEA.heightAt; if (!h) return props.float(boat, tt, .06, -.18);
      const bow = h(X + fx * 1.6, Z + fz * 1.6), stern = h(X - fx * 1.6, Z - fz * 1.6), left = h(X + fz * .8, Z - fx * .8), right = h(X - fz * .8, Z + fx * .8), k = .12;
      boat.position.y = lerp(boat.position.y, -.18 + (bow + stern + left + right) * .22 + Math.sin(tt * .9) * .02, k); boat.rotation.x = lerp(boat.rotation.x, Math.atan2(stern - bow, 3.2) * .8, k); boat.rotation.z = lerp(boat.rotation.z, Math.atan2(left - right, 1.6) * .5 + Math.sin(tt * .7) * .012, k);
    });
  }
  spot({ id: 'boat', label: 'boat', obj: boat, pos: new THREE.Vector3(13, 0, -4), r: 4, look: () => t('S.boatLook'), take: () => t('S.boatTake'), use: { oar: () => giveTomeu('oar'), lantern: () => giveTomeu('lantern') } });
  tomeu = makeChar('tomeu', TOMEU); placeAt(tomeu.root, 20, 1.5); world.add(tomeu.root); tomeu.root.rotation.y = -2.4; npcs.push(tomeu);
  spot({ id: 'tomeu', label: 'tomeu', obj: tomeu.root, pos: tomeu.root.position, look: () => t('S.tomeuLook'), talk: () => jacket('Tomeu', tomeuTalk), take: () => t('S.tomeuTake'), use: { oar: () => giveTomeu('oar'), lantern: () => giveTomeu('lantern'), biscuit: () => say('Tomeu', t('S.tomeuBiscuit')), driftwood: () => say('Tomeu', t('S.tomeuDrift')) } });
  const dw = props.driftwood();
  placeAt(dw, -26, 5); dw.rotation.y = .4; world.add(dw);
  spot({ id: 'drift', label: 'drift', obj: dw, pos: dw.position, show: () => !F.drift, look: () => t('S.driftLook'), take: () => { F.drift = 1; add('driftwood'); say(null, t('S.driftTake')); } });
  const shell = props.shell();
  placeAt(shell, -42, .8, .02); world.add(shell);
  spot({ id: 'shell', label: 'shell', obj: shell, pos: shell.position, r: 2, show: () => !F.shell, look: () => t('S.shellLook'), take: () => { F.shell = 1; add('shell'); say(null, t('S.shellTake')); } });
  spot({ id: 'sea', label: 'sea', obj: water, isSea: true, pos: new THREE.Vector3(0, 0, -3), look: () => t('S.seaLook'), take: () => t('S.seaTake'), talk: () => say(null, t('S.seaTalk')),
    use: { line: () => { if (!nearWater()) return say(null, t('S.fishFar')); has('mussel') ? fishing() : say(null, t('S.seaBare')); }, mussel: () => say(null, t('S.seaMussel')), fish: () => say(null, t('S.seaFish')) } });

  /* --- chiringuito --- */
  const bar = props.bar(), B = bar.root; placeAt(B, 84, 14); B.rotation.y = .22; world.add(B);
  pepa = makeChar('pepa', PEPA); pepa.root.position.set(1.2, .31, 2.3); pepa.root.rotation.y = Math.PI; B.add(pepa.root); npcs.push(pepa);
  const pw = new THREE.Vector3(); pepa.root.getWorldPosition(pw);
  spot({ id: 'pepa', label: 'pepa', obj: pepa.root, pos: pw.clone().add(new THREE.Vector3(0, 0, -2.4).applyAxisAngle(new THREE.Vector3(0, 1, 0), .22)), r: 3, look: () => t('S.pepaLook'), talk: () => jacket('Pepa', pepaTalk), take: () => t('S.pepaTake'),
    use: { rosemary: () => pepaGive('rosemary'), fish: () => pepaGive('fish'), mussel: () => say('Pepa', t('S.pepaMussel')), biscuit: () => say('Pepa', t('S.pepaBiscuit')), driftwood: () => say('Pepa', t('S.pepaDrift')) } });
  spot({ id: 'jar', label: 'jar', obj: bar.jar, pos: pw.clone().add(new THREE.Vector3(-2.8, 0, -2.4).applyAxisAngle(new THREE.Vector3(0, 1, 0), .22)), r: 3, look: () => t('S.jarLook'), take: () => { if (F.bisc) return say(null, t('S.jarAgain')); F.bisc = 1; add('biscuit'); say('Pepa', t('S.jarTake')); } });
  spot({ id: 'pot', label: 'pot', obj: bar.pot, pos: pw.clone().add(new THREE.Vector3(1.2, 0, -2.4).applyAxisAngle(new THREE.Vector3(0, 1, 0), .22)), r: 3, look: () => t('S.potLook'), take: () => t('S.potTake'), talk: () => say(null, t('S.potTalk')) });
  lampHang = bar.lamp;
  const lw = new THREE.Vector3(); lampHang.getWorldPosition(lw);
  spot({ id: 'lamp', label: 'lamp', obj: lampHang, pos: new THREE.Vector3(lw.x, 0, lw.z), r: 3, show: () => !F.gotLantern, look: () => t('S.lampLook'), take: () => { F.askedLamp = 1; say('Pepa', t('S.lampTake')); } });
  keyObj = bar.key;
  const kw = new THREE.Vector3(); keyObj.getWorldPosition(kw);
  spot({ id: 'keyhook', label: 'keyhook', obj: keyObj, pos: pw.clone().add(new THREE.Vector3(3.5, 0, -2.6).applyAxisAngle(new THREE.Vector3(0, 1, 0), .22)), r: 3.2, show: () => !F.gotKey && !F.free, look: () => t('S.keyLook'),
    take: () => { if (!F.askedDog) return say('Pepa', t('S.keyTakeEarly')); F.gotKey = 1; add('key'); say('Pepa', t('S.keyTake')); } });
  const pageB = props.page(); placeAt(pageB, 74, 7, .7); world.add(pageB); pageObjs.bar = pageB;

  /* --- cliff path: shed, old post, sea chest --- */
  const shed = props.shed(); placeAt(shed, -121, 25); shed.rotation.y = .3; world.add(shed);
  const post = props.post(); placeAt(post, -116.5, 22.5); world.add(post);
  const chest = duo.buildMemory(post, -118.6, 24.05, 1.871);
  spot({ id: 'post', label: 'post', obj: post, pos: post.position, r: 1.9, look: () => t('S.postLook') });
  spot({ id: 'chest', label: 'chest', obj: chest, pos: new THREE.Vector3(-117.5, 0, 23.7), r: 1.8, look: () => F.free ? t('S.chestAfter') : t('S.chestLook'), take: () => F.free ? t('S.chestAfter') : t('S.chestTake'),
    talk: () => F.free ? say(null, t('S.chestAfter')) : say(null, t('fall.talk')), use: { key: openChest } });
  /* --- the dog: always there; a box around him is easier to hit than the moving model --- */
  dog = duo.actor('dog'); world.add(dog.root); let talks = 0;
  const dogBox = new THREE.Mesh(new THREE.BoxGeometry(.46, .85, 1).translate(0, .43, .06), new THREE.MeshBasicMaterial({ visible: false })); dog.root.add(dogBox);
  spot({ id: 'happy', label: 'happy', obj: dogBox, pos: dog.root.position, r: 2.2, look: () => t('S.happyLook'), talk: () => say(null, t(talks++ % 2 ? 'S.happyFollows' : 'S.happyTalk')), take: () => t('S.happyTake'),
    use: { biscuit: () => say(null, t('S.happyBiscuit')), fish: () => say(null, t('S.happyFish')) } });

  /* --- tower --- */
  const tower = props.tower(), T = tower.root, doorA = tower.doorAngle; placeAt(T, -150, -12); world.add(T); doorPivot = tower.door; oarInTower = tower.oar;
  const dw2 = new THREE.Vector3(); tower.doorway.getWorldPosition(dw2);
  const doorFront = dw2.clone().add(new THREE.Vector3(Math.sin(doorA), 0, Math.cos(doorA)).multiplyScalar(1.6));
  spot({ id: 'tower', label: 'tower', obj: tower.body, pos: doorFront, r: 7, look: () => t('S.towerLook'), take: () => t('S.towerTake') });
  spot({ id: 'door', label: 'door', obj: doorPivot, pos: doorFront, r: 2.2, show: () => !F.door || F.oar, look: () => F.door ? t('S.doorOpen') : t('S.doorShut'), take: () => t('S.doorTake'),
    use: { driftwood: () => { if (F.door) return; F.door = 1; drop('driftwood'); say(null, t('S.doorDrift')); }, oar: () => say(null, t('S.doorOar')) } });
  spot({ id: 'oar', label: 'oar', obj: oarInTower, pos: doorFront, r: 2.2, show: () => F.door && !F.oar, look: () => t('S.oarLook'), take: () => { F.oar = 1; add('oar'); say(null, t('S.oarTake')); } });
  const plw = new THREE.Vector3(); tower.plaque.getWorldPosition(plw);
  spot({ id: 'carve', label: 'carve', obj: tower.plaque, pos: new THREE.Vector3(plw.x + 1.3 * Math.sin(doorA + .38), 0, plw.z + 1.3 * Math.cos(doorA + .38)), r: 2.2, look: () => t('S.carveLook') });
  // rosemary + goat
  roseBush = props.rosemary(); placeAt(roseBush, -138, -2); world.add(roseBush);
  spot({ id: 'rose', label: 'rose', obj: roseBush, pos: roseBush.position, r: 2, show: () => !F.rose, look: () => t('S.roseLook'), take: () => { if (!F.goat) return say(null, t('S.roseGoat')); F.rose = 1; add('rosemary'); say(null, t('S.roseTake')); } });
  goat = makeGoat({ GLB, std, mesh }); world.add(goat.root); placeGoat();
  spot({ id: 'goat', label: 'goat', obj: goat.root, pos: goat.root.position, r: 2.4, look: () => F.goat ? t('S.goatLookBusy') : t('S.goatLook'), talk: () => say(null, t('S.goatTalk')), take: () => t('S.goatTake'),
    use: { biscuit: () => { if (F.goat) return; F.goat = 1; drop('biscuit'); placeGoat(true); say(null, t('S.goatBiscuit')); }, rosemary: () => say(null, t('S.goatRose')), driftwood: () => say(null, t('S.goatDrift')) } });
  /* --- quarry --- */
  const cut = props.quarry(-286, -11, .15); world.add(cut.root);
  spot({ id: 'cuts', label: 'cuts', obj: cut.wall, pos: new THREE.Vector3(-285, 0, -6), r: 5, look: () => t('S.cutsLook'), take: () => t('S.cutsTake') });
  bruno = makeChar('bruno', BRUNO); placeAt(bruno.root, -268, -2); bruno.root.rotation.y = 2.7; world.add(bruno.root); npcs.push(bruno);
  spot({ id: 'bruno', label: 'bruno', obj: bruno.root, pos: bruno.root.position, look: () => t('S.brunoLook'), talk: () => jacket('Bruno', brunoTalk), take: () => t('S.brunoTake'),
    use: { shell: () => { F.line = 1; drop('shell'); add('line'); say('Bruno', t('S.brunoShell')); }, biscuit: () => say('Bruno', t('S.brunoBiscuit')), fish: () => say('Bruno', t('S.brunoFish')) } });
  const easel = props.easel(); placeAt(easel, -269.5, -3.6); easel.rotation.y = 2.9; world.add(easel);
  spot({ id: 'easel', label: 'easel', obj: easel, pos: easel.position, r: 2, look: () => t('S.easelLook'), take: () => say('Bruno', t('S.easelTake')) });
  const pool = props.tidePool(); placeAt(pool, -258, -8, .02); world.add(pool);
  solid({ x: TIDE.x, z: TIDE.z, r: 2.25, y: .9 }); for (let k = 0; k < 8; k++) { const a = .3 - k * .53, r = TIDE.edge(a) + 1.15; solid({ x: TIDE.x + Math.cos(a) * r, z: TIDE.z + Math.sin(a) * r, r: 1.05, y: 1.3 }); }
  spot({ id: 'pool', label: 'pool', obj: pool, pos: pool.position, r: 3.2, look: () => t('S.poolLook'), take: () => { if (has('mussel')) return say(null, t('S.poolAgain')); add('mussel'); say(null, t('S.poolTake')); } });

  /* --- pages --- */
  const pageSpots = { beach: [6, 9], tower: [-162, -3], quarry: [-262, 6] };
  for (const [k, [x, z]] of Object.entries(pageSpots)) { const p = props.page(); placeAt(p, x, z, .7); p.traverse(o => { o.castShadow = false; }); world.add(p); pageObjs[k] = p; }      // it floats: in low light its shadow would lie metres away
  for (const k of ['beach', 'bar', 'tower', 'quarry']) { const p = pageObjs[k]; spot({ id: 'page_' + k, label: 'page', obj: p, pos: p.position, r: 2, show: () => !F['pg_' + k], look: () => t('S.pageLook'), take: () => takePage(k) }); }
  anims.push(tt => { for (const [k, p] of Object.entries(pageObjs)) { p.visible = !F['pg_' + k] && (k !== 'cave' || F.lit); p.children[0].rotation.y = tt * .8; p.children[0].position.y = Math.sin(tt * 1.6 + p.position.x) * .08; } });
}
// what nobody walks through, and floors to stand on. The village adds its own (gfx/village.js), the trees theirs (gfx/flora.js)
function buildWalls() {
  const y0 = H(84, 14), c = Math.cos(.22), n = Math.sin(.22), bar = (lx, lz, o) => ({ x: 84 + lx * c + lz * n, z: 14 - lx * n + lz * c, ...o, turn: o.r ? 0 : .22, y: y0 + o.y });
  deck(bar(0, -2.17, { hw: 6.9, hd: 2.83, y: .04, sound: 'wood' })); deck(bar(0, 3.27, { hw: 6.85, hd: 1.55, y: .31, sound: 'wood' }));
  solid(bar(1, 1.2, { hw: 3.87, hd: .7, y: 1.2 })); solid(bar(1.06, 3.12, { hw: 3.65, hd: .2, y: 2.9 }));
  for (const [x, z] of [[-6.7, -4.6], [-2.5, -4.6], [6.7, -4.6], [-6.7, .1], [6.7, .1], [-6.7, 4.6], [-2.5, 4.6], [2.1, 4.6], [6.7, 4.6]]) solid(bar(x, z, { r: .16, y: 3.4 }));
  solid({ x: -150, z: -12, r: 5.1, y: H(-150, -12) + 13 }); solid({ x: -121, z: 25, hw: 2.1, hd: 2.1, turn: .3, y: H(-121, 25) + 2.6 }); solid({ x: -116.5, z: 22.5, r: .15, y: H(-116.5, 22.5) + 1.3 });
  solid({ x: -118.6, z: 24.05, hw: .5, hd: .36, turn: 1.871, y: H(-118.6, 24.05) + .6 }); solid({ x: 13, z: -6.5, hw: .95, hd: 2.7, turn: 1.25, y: .7 });
  for (const p of [tomeu, bruno]) solid({ x: p.root.position.x, z: p.root.position.z, r: .3, y: p.root.position.y + 1.8 });
}
const goatPlace = () => F.goat ? { x: -164, z: 6, yaw: 1 } : { x: -135.8, z: -1, yaw: -1.2 };
let goatWay = null;   // she trots to her new place instead of vanishing
function placeGoat(trot) { const g = goatPlace(); goatWay = trot ? g : null; if (!trot) { placeAt(goat.root, g.x, g.z); goat.root.rotation.y = g.yaw; } }
function updateGoat(dt, tt) {
  const o = goat.root, g = goatWay; goat.update(dt, tt, { walking: !!g, eating: !g && !!F.goat }); if (!g) return;
  const dx = g.x - o.position.x, dz = g.z - o.position.z, d = Math.hypot(dx, dz), step = Math.min(d, 5.2 * dt); if (d < .1) return placeGoat();
  o.position.x += dx / d * step; o.position.z += dz / d * step; o.position.y = H(o.position.x, o.position.z) + Math.abs(Math.sin(tt * 9)) * .16; o.rotation.y = Math.atan2(dx, dz);
}

/* ---------- cave ---------- */
const CAVE = { stones: {}, lights: {} };
function buildCave() {
  putPart('cave', CaveFile); cave.traverse(o => { if (o.isHemisphereLight) { o.intensity = 2.6; o.color.set('#8fb4c0'); o.groundColor.set('#a87b52'); } });      // only the figures use this light: from behind they were nearly black
  keeper = makeKeeper({ GLB, std, mesh }); keeper.root.position.set(3, .2, -3.6); keeper.root.rotation.y = .35; keeper.root.scale.setScalar(.85); cave.add(keeper.root);
  CAVE.chart = keeper.chart; if (!CAVE.chart) { CAVE.chart = new THREE.Group(); const c = mesh(new THREE.CylinderGeometry(.09, .09, .7, 14), std('#f4e7c9', .8), 4.6, .32, -3.4, CAVE.chart); c.rotation.z = Math.PI / 2; cave.add(CAVE.chart); }
  caveBoat = props.boat(); caveBoat.scale.setScalar(.8); caveBoat.position.set(-7.5, -.15, 4.5); caveBoat.rotation.y = .3; cave.add(caveBoat);
  tomeuCave = makeChar('tomeu', TOMEU); tomeuCave.root.position.set(-7.4, .1, 4.4); tomeuCave.root.rotation.y = 1.5; cave.add(tomeuCave.root);
  const pc = props.page(); pc.position.set(7.5, 1.2, 3); cave.add(pc); pageObjs.cave = pc;
  spot({ id: 'page_cave', cave: true, label: 'page', obj: pc, pos: pc.position, r: 2, show: () => F.lit && !F.pg_cave, look: () => t('S.pageLook'), take: () => takePage('cave') });
  spot({ id: 'ctomeu', cave: true, label: 'tomeu', obj: tomeuCave.root, pos: new THREE.Vector3(-5.6, .5, 4.2), r: 2.6, look: () => t('S.tomeuLook'), talk: () => say('Tomeu', F.lit ? t('S.caveTomeuLit') : t('S.caveTomeuDark')) });
  spot({ id: 'niche', cave: true, label: () => F.lit ? 'niche' : 'dark', obj: CAVE.recess, pos: new THREE.Vector3(3, .5, -2.6), r: 2.4, show: () => !F.open, look: () => F.lit ? t('S.nicheLookLit') : t('S.nicheLookDark'),
    use: { lantern: () => { F.lit = 1; AUDIO.play('sparkle', .7, .8); say(null, t('S.nicheLantern')); } }, take: () => t('S.nicheTake'), more: () => F.lit ? STONES.map(k => ({ t: cap(t('L.' + k)), a: () => press(k) })) : [] });
  for (const s of ['moon', 'star', 'sun', 'wave']) spot({ id: s, cave: true, label: s, obj: CAVE.stones[s], pos: new THREE.Vector3(3, .5, -2.6), r: 2.6, show: () => !F.open, direct: () => F.lit ? press(s) : say(null, t('S.stoneDark')) });
  spot({ id: 'keeper', cave: true, label: 'keeper', obj: keeper.root, pos: new THREE.Vector3(3, .5, -1.6), r: 2.4, show: () => F.open, look: () => t('S.keeperLook'), talk: keeperTalk, take: () => t('S.keeperTake'), use: {} });
  anims.push(tt => {
    if (active !== cave) return;
    caveBoat.position.y = -.15 + Math.sin(tt * 1.2) * .04; tomeuCave.root.position.y = caveBoat.position.y + .25; tomeuCave.anim(.016, 0); alive(tomeuCave, tt, .016);
    const open = !!F.open; CAVE.update(.016, tt, { lantern: has('lantern'), lit: !!F.lit, open, seq: S.seq, at: player.root.position });
    const gone = open && !(CAVE.recess && CAVE.recess.visible); keeper.root.visible = gone; CAVE.chart.visible = gone && !has('chart');      // not before the slab has sunk away
    if (open) keeper.update(.016, tt, { look: keeper.root.worldToLocal(_look.copy(player.root.position).setY(player.root.position.y + 1.5)), talk: TALK.who === keeper && tt < TALK.until, mouth: VOICE.who === 'keeper' ? VOICE.mouth('keeper') : null });
  });
}

/* ================= daylight that follows the story ================= */
// 0 = morning, .68 = golden hour, .84 = dusk, 1 = moonlight. Every chapter and every finished side quest moves the sun on, so that the rock is reached in the last light
const HOURS = { day: .2, gold: .68, dusk: .84, night: 1 };
function storyTime() {
  if (trip && trip.active) return trip.hour; const st = [[!!F.metTomeu, .05], [!!F.oarGiven, .34], [!!F.lanternGiven, .58], [!!F.atSea, .72]]; let i = 0; while (i < st.length && st[i][0]) i++;
  if (i === st.length) return has('chart') ? 1 : .88; if (!i) return .05; const next = i < st.length ? st[i][1] : .84; return Math.min(next - .03, st[i - 1][1] + (quests ? quests.nDone() : 0) * .025);
}
// how brightly the lamps of the village burn: from dusk on, and when a storm darkens the day
const lamps = () => Math.max(ENV.night, Math.min(1, Math.max(0, (hourNow() - .74) / .12)), Math.min(1, ENV.storm * .8));
const hourNow = () => TEST.hour !== undefined ? TEST.hour : duo && duo.stage.on ? HOURS.gold : SET.mood === 'auto' ? storyTime() : HOURS[SET.mood];
function daylight(seconds) { if (wx && wx.daylight) wx.daylight(hourNow(), seconds); }

/* ================= settings ================= */
const SKEY = 'esvedra-settings';
const SET = Object.assign({ q: MOBILE ? 'med' : 'high', sens: 1, inv: false, wp: true, mood: 'auto', wx: 'auto', sound: true, music: .55, sfx: .85, amb: .4, voices: true, haptics: true }, (() => { try { return JSON.parse(localStorage.getItem(SKEY)) || {}; } catch (e) { return {}; } })());
if (SET.wx === 'night') { SET.wx = 'auto'; SET.mood = 'night'; }      // moonlight belongs to the light now, not to the weather
if (!['auto', 'day', 'gold', 'dusk', 'night'].includes(SET.mood)) SET.mood = 'auto';
for (const [k, d] of [['music', .55], ['sfx', .85], ['amb', .4], ['sens', 1]]) if (!Number.isFinite(SET[k])) SET[k] = d;
for (const n of ['pagehide', 'visibilitychange']) addEventListener(n, () => { if (STATE !== 'title' && (n === 'pagehide' || document.hidden)) { SET.played = Date.now(); saveSet(); } }, true);
const saveSet = () => { try { localStorage.setItem(SKEY, JSON.stringify(SET)); } catch (e) {} };
let STATE = 'title';
const AUDIO = createAudio({ settings: { sound: SET.sound, music: SET.music, sfx: SET.sfx, amb: SET.amb } }), VOICE = createVoices({ audio: AUDIO, lang: () => LANG, settings: SET }), buzz = p => { try { if (SET.haptics && navigator.vibrate) navigator.vibrate(p); } catch (e) {} };
for (const n of ['pointerdown', 'pointerup', 'click', 'keydown']) addEventListener(n, () => { if (!FILM.on) AUDIO.unlock(); }, true);      // browsers allow sound only after a touch, and after an alarm or a call it has to be woken again
document.addEventListener('click', e => { const b = e.target.closest('button'); if (b && !b.closest('#inv') && b.id !== 'reel') AUDIO.play('pop', .22, 1.15); }, true);
if (MOBILE) document.body.classList.add('touch');

/* ================= player, camera, input ================= */
const cam = { yaw: 0, pitch: .18, dist: 6.4, target: new THREE.Vector3() };   // low enough to see Es Vedrà and the sky, not only the ground
let moveTarget = null, pendingSpot = null, runHeld = false, park = null;
const keys = {};
const joy = { x: 0, y: 0, on: false };
let marker, signs;
function spawnPlayer() {
  player = duo.actor('hero');
  world.add(player.root);
  signs = buildSigns(world); marker = signs.tap;
}
function setState(s) { STATE = s; document.body.classList.toggle('cine', s === 'cine'); if (s === 'cine') { moveTarget = pendingSpot = null; marker.visible = false; for (const k in keys) keys[k] = false; } else if (s === 'play') canvas.focus({ preventScroll: true }); }
function walkable(x, z) {
  if (active === cave) { return x > -7.5 && x < 13.5 && z > -3.2 && z < 5.2 && !(x < -6.1 && z > 1.9); }      // not into the water where the boat lies
  if (x < -300 || x > 150 || z < -45 || z > 95) return false;
  return !!onDeck(x, z) || H(x, z) > -.3;
}
// tall plants are solid: whoever walks against one is pushed to its side
const TRUNK = { pines: .42, agaves: .62, pears: .75 };
function aroundPlants(p) {
  const all = FloraFile.MAP.plants; if (!all || active !== world) return;
  for (const k in TRUNK) for (const { x, z, size } of all[k] || []) { const dx = p.x - x, dz = p.z - z, r = TRUNK[k] * (k === 'pines' ? 1 : size), d = Math.hypot(dx, dz); if (d < r && d > .001) { p.x = x + dx / d * r; p.z = z + dz / d * r; } }
}
function nearWater() { const p = player.root.position; for (let a = 0; a < 6.28; a += .5) for (const r of [1.5, 3, 4.5]) if (H(p.x + Math.cos(a) * r, p.z + Math.sin(a) * r) < -.05) return true; return false; }
function groundY(x, z) { if (active === cave) return .5; const d = onDeck(x, z), y = Math.max(H(x, z), -.25); return d ? Math.max(d.y, y) : y; }
// how fast the player goes, in m/s. Running is normal; walking is for a few steps and for a light touch of the stick; Shift, the run button and a long way to a tapped place are a sprint
const PACE = { walk: 2.3, run: 5.4, sprint: 7.6 }; let pace = 0;
const stickPace = m => m < .5 ? PACE.walk * Math.max(.5, m * 2) : lerp(PACE.walk, PACE.run, Math.min(1, (m - .5) / .35));
function updatePlayer(dt) {
  const p = player.root.position; let vx = 0, vz = 0, mag = 1;
  const fwd = new THREE.Vector3(-Math.sin(cam.yaw), 0, -Math.cos(cam.yaw)), right = new THREE.Vector3(-fwd.z, 0, fwd.x);
  if (STATE === 'play') {
    if (keys.w || keys.arrowup) { vx += fwd.x; vz += fwd.z; } if (keys.s || keys.arrowdown) { vx -= fwd.x; vz -= fwd.z; }
    if (keys.d || keys.arrowright) { vx += right.x; vz += right.z; } if (keys.a || keys.arrowleft) { vx -= right.x; vz -= right.z; }
    if (joy.on && Math.hypot(joy.x, joy.y) > .12) { vx += fwd.x * joy.y + right.x * joy.x; vz += fwd.z * joy.y + right.z * joy.x; mag = Math.min(1, Math.hypot(joy.x, joy.y)); }
  }
  const ox0 = p.x, oz0 = p.z; let speed = 0, near = 99; const run = runHeld || keys.shift, still = duo.hold(!!(vx || vz || moveTarget)); if (still) vx = vz = 0;   // still: petting or throwing
  if (vx || vz) { moveTarget = null; pendingSpot = null; marker.visible = false; const l = Math.hypot(vx, vz); vx /= l; vz /= l; speed = run ? PACE.sprint * Math.max(.45, mag) : stickPace(mag); }
  else if (moveTarget && park.busy && STATE === 'play') {      // up there no way leads to a tapped place: straight on and down over the edge
    const dx = moveTarget.x - p.x, dz = moveTarget.z - p.z, d = Math.hypot(dx, dz), a = player.root.rotation.y; vx = d > .6 ? dx / d : Math.sin(a); vz = d > .6 ? dz / d : Math.cos(a); speed = PACE.run; wayTo = null;
  }
  else if (moveTarget && !still && STATE === 'play') {
    const dx = moveTarget.x - p.x, dz = moveTarget.z - p.z, d = Math.hypot(dx, dz); const stop = pendingSpot ? pendingSpot.r * .8 : .25;
    if (d < stop) { moveTarget = null; marker.visible = false; if (pendingSpot) { const s = pendingSpot; pendingSpot = null; arrive(s); } }
    else { const c = corner(p, stop), l = Math.hypot(c.x - p.x, c.z - p.z) || 1; vx = (c.x - p.x) / l; vz = (c.z - p.z) / l; speed = Math.min(run || d > 16 ? PACE.sprint : d > 2.6 || pace > PACE.walk ? PACE.run : PACE.walk, PACE.walk * .7 + Math.max(0, d - stop) * 3); near = l; }
  }
  const tapped = !!moveTarget, sx = (keys.d || keys.arrowright ? 1 : 0) - (keys.a || keys.arrowleft ? 1 : 0) + (joy.on ? joy.x : 0), sy = (keys.w || keys.arrowup ? 1 : 0) - (keys.s || keys.arrowdown ? 1 : 0) + (joy.on ? joy.y : 0), play = STATE === 'play';
  if ((!still || park.busy) && park.update(dt, { vx, vz, speed: play ? speed : 0, on: !!speed, sx: play ? sx : 0, sy: play ? sy : 0, run, goal: tapped })) {
    speed = pace = park.v; player.act = park.clip; player.rate = park.rate; player.turnNo = park.no; player.skip = park.skip; player.tilt(park.tilt); player.anim(dt, speed); footsteps(dt, park.mode === 'roof' || park.wade ? speed : 0, park.mode === 'roof' ? 'stone' : park.wade ? 'water' : null); return speed;
  }
  player.act = null; if (park.tilt) player.tilt(park.tilt = 0);
  if (speed) {
    pace = speed > pace ? Math.min(speed, Math.max(pace, 1.2) + 15 * dt) : speed; speed = pace; const go = Math.min(speed * dt, near);
    const nx = p.x + vx * go, nz = p.z + vz * go, h0 = groundY(p.x, p.z);
    // the slope is measured over 30 cm, so that a small bump stops nobody. A step up onto a deck is fine
    const okStep = (x, z) => { if (!walkable(x, z)) return false; const l = Math.hypot(x - p.x, z - p.z) || 1e-6, k = Math.max(1, .3 / l), u = p.x + (x - p.x) * k, v = p.z + (z - p.z) * k, up = groundY(u, v) - h0; return (up / (l * k) < climb(p.x, p.z) || up < .5 && active === world && !!(onDeck(p.x, p.z) || onDeck(u, v))) && !overEdge(p.x, p.z, x, z); };
    if (okStep(nx, nz)) { p.x = nx; p.z = nz; }
    else if (okStep(nx, p.z)) p.x = nx; else if (okStep(p.x, nz)) p.z = nz;
    else {      // on the way to a tapped place: a little to the side, if that is free. hitWalls counts how long one gets no further
      let side = 0; if (moveTarget) for (const a of [.5, -.5, 1, -1, 1.5, -1.5]) { const c = Math.cos(a), n = Math.sin(a), u = p.x + (vx * c - vz * n) * go, v = p.z + (vx * n + vz * c) * go; if (okStep(u, v)) { p.x = u; p.z = v; side = 1; break; } }
      if (!side) { if (moveTarget && active !== world) { const s = pendingSpot; pendingSpot = null; moveTarget = null; marker.visible = false; if (s) arrive(s, true); } speed = pace = Math.min(pace, .3); }
    }
    const ang = Math.atan2(vx, vz); let dA = ang - player.root.rotation.y; dA = Math.atan2(Math.sin(dA), Math.cos(dA)); player.root.rotation.y += dA * Math.min(1, dt * 10);
  }
  else pace = 0;
  if (speed) aroundPlants(p);
  if ((speed || moveTarget && !still && STATE === 'play') && active === world) hitWalls(p, ox0, oz0, speed * dt, dt);
  const gy = groundY(p.x, p.z); p.y = lerp(p.y, gy, 1 - Math.exp(-dt * (Math.abs(gy - p.y) > .2 ? 26 : 60)));      // quick enough that nobody wades through a slope
  player.anim(dt, speed); footsteps(dt, speed);
  return speed;
}
const climb = (x, z) => active === world && distPath(x, z) < 4.5 ? 2 : 1.15;      // the path itself never stops you
// nobody walks over the edge of a cliff: it is up to 33 m high, and at its foot one is as good as caught. A place belongs to the edge when the ground falls by 2 m within its next 1.2 m.
// Whoever already stands on the steep side (an old save) may go on from there
const edgeAt = (x, z) => { if (active === cave || onDeck(x, z)) return false; const gx = H(x + .6, z) - H(x - .6, z), gz = H(x, z + .6) - H(x, z - .6), l = Math.hypot(gx, gz); return l > 1.2 && H(x, z) - H(x - gx / l * 1.2, z - gz / l * 1.2) > (distPath(x, z) < 4.5 ? 2.5 : 2); };
const overEdge = (x, z, u, v) => edgeAt(u, v) && !edgeAt(x, z);      // from x, z to u, v
// on the way to a tapped place: the next corner of the way around walls and water, or the place itself
let way = null, wayTo = null; const _w = new THREE.Vector3();
let onFace = false; const standAt = (x, z) => pushOut(_w.set(x, 0, z), .36) || !walkable(x, z) || !onFace && edgeAt(x, z) ? NaN : groundY(x, z), slope = (x, z) => onDeck(x, z) ? 9 : climb(x, z) * .85;      // height of the ground for the search, and how steep it may get
function corner(p, stop) {
  if (wayTo !== moveTarget) { wayTo = moveTarget; onFace = edgeAt(p.x, p.z); way = active === world ? findWay(p, moveTarget, stop, standAt, slope, true) : null; }
  while (way && way.length && Math.hypot(way[0].x - p.x, way[0].z - p.z) < .3) way.shift();
  return way && way.length ? way[0] : moveTarget;
}
const again = () => (moveTarget.tries = (moveTarget.tries || 0) + 1) < 4;      // blocked on the way: look for a way from here, a few times
// walls: you slide along them. Whoever is on the way to something and gets no further is as good as there
let stuck = 0;
function hitWalls(p, x0, z0, step, dt) {
  pushOut(p); if (!walkable(p.x, p.z) || overEdge(x0, z0, p.x, p.z)) { p.x = x0; p.z = z0; }      // a wall or a plant must not push the player into the water or over the edge of a cliff
  if (!moveTarget) { stuck = 0; return; } stuck = Math.hypot(p.x - x0, p.z - z0) < step * .3 + 1e-5 ? stuck + dt : 0; if (stuck < .45) return;
  stuck = 0; if (again()) {      // from here the way did not work: first a step to a free place beside it, then a new way from there
    const to = moveTarget, k = to.tries * 2.4 + p.x; for (let i = 0; i < 24; i++) { const a = k + i * 2.4, l = .7 + i * .06, x = p.x + Math.sin(a) * l, z = p.z + Math.cos(a) * l, y = standAt(x, z); if (y === y && Math.abs(y - p.y) < l * .8 && !findWay(p, { x, z }, .1, standAt, slope)) { wayTo = to; way = findWay({ x, z }, to, pendingSpot ? pendingSpot.r * .8 : .25, standAt, slope, true) || []; way.unshift({ x, z }); return; } }
    wayTo = null; return;
  }
  const s = pendingSpot; pendingSpot = null; moveTarget = null; marker.visible = false; if (s) arrive(s, true);
}
// one sound per step, as long as walking takes
let stride = 0;
function footsteps(dt, speed, kind) {
  if (!speed) { stride = .3; return; } stride += dt * speed / (speed > 3 ? 1.28 : .72); if (stride < 1) return; stride -= 1; const { x, z } = player.root.position, h = H(x, z), vol = speed > 3 ? .8 : .5;
  const d = active === world && onDeck(x, z); AUDIO.step(kind || active === cave ? kind || 'stone' : d ? d.sound || 'wood' : h < SEA.heightAt(x, z) + .04 ? 'water' : h < 1.5 ? 'sand' : 'path', vol);
}
/* ---------- conversations: the camera moves in on whoever is speaking, and they turn round ---------- */
const TALK = { who: null, last: null, until: 0, k: 0, side: 1, top: .5, pos: new THREE.Vector3(), look: new THREE.Vector3(), at: new THREE.Vector3() }, _qa = new THREE.Quaternion();
const PEOPLE = () => ({ [tRaw('L.keeper')]: active === cave && F.open ? keeper : null, Tomeu: active === cave ? tomeuCave : tomeu, Pepa: pepa, Bruno: bruno });
function speaker(who, txt) {
  const L = PEOPLE(), name = who && Object.keys(L).find(k => who.toLowerCase().includes(k.toLowerCase().replace(/^(the|el) /, ''))), n = name && L[name];
  TALK.who = n && n.root.getWorldPosition(TALK.at).distanceTo(player.root.position) < 6.5 ? n : null; if (!txt) return;
  const d = n ? VOICE.speak(voiceOf(n), txt, { cave: active === cave }) : (VOICE.stop(), 0); TALK.until = clock.elapsedTime + (d ? d + .25 : .3 + Math.min(7, txt.replace(/<[^>]+>/g, '').length * .052));      // the mouth moves as long as the sentence takes
}
const voiceOf = n => n === keeper ? 'keeper' : n === pepa ? 'pepa' : n === bruno ? 'bruno' : 'tomeu';
// whoever is spoken to turns towards the player and goes back to what they were doing afterwards
function faceMe(n, dt) {
  if (n.sit) return; if (n.home === undefined) n.home = n.root.rotation.y; let to = n.home;
  if (TALK.who === n) { const w = n.root.getWorldPosition(_look), q = n.root.parent && n.root.parent.rotation ? n.root.parent.rotation.y : 0; to = Math.atan2(player.root.position.x - w.x, player.root.position.z - w.z) - q; }
  let d = to - n.root.rotation.y; d = Math.atan2(Math.sin(d), Math.cos(d)); n.root.rotation.y += Math.sign(d) * Math.min(Math.abs(d), Math.abs(d) * dt * 3.2 + dt * .15);
}
// face and hands: they follow the recorded voice, or a made-up rhythm when a line has none
function alive(n, tt, dt) {
  const talking = TALK.who === n && tt < TALK.until ? 1 : 0, key = voiceOf(n), mo = VOICE.who === key && (n !== tomeuCave || active === cave) && (n !== tomeu || active !== cave) ? VOICE.mouth(key) : null;
  if (n.face) n.face.update(tt, dt, talking, n === pepa ? .3 : .12, mo); if (n.gest) n.gest.want = talking && !n.sit ? 1 : 0;
  n.head.rotation.x = lerp(n.head.rotation.x || 0, talking ? Math.sin(tt * 2.7) * .05 + Math.sin(tt * 4.9) * .03 : 0, .1);
  const far = n.root.getWorldPosition(_look).distanceTo(camera.position); if (n.hairFx) n.hairFx.detail(far < (LITE ? 6 : 11)); if (far < 14 && AUDIO.started) VOICE.warm(key);      // the voice is there before the first word
}
// a crest or a dune between the camera and what it shows (x, y, z): how high it must stand to look over it and the grass on it, at most `most` metres higher than cy
function overCrest(x, y, z, cx, cy, cz, most) { let up = cy; for (let i = 2; i < 10; i++) { const k = i / 10; up = Math.max(up, y + (H(x + (cx - x) * k, z + (cz - z) * k) + .3 - y) / k); } return Math.min(up, cy + most); }
function talkCamera(dt) {
  const on = !!TALK.who && !sheetEl.hidden && STATE === 'play' && !quests.racing; TALK.k = CALM.matches ? on ? 1 : 0 : Math.max(0, Math.min(1, TALK.k + (on ? dt * 1.9 : -dt * 2.4))); document.body.classList.toggle('talking', TALK.k > .25);
  const n = TALK.who || TALK.last; if (TALK.k <= 0 || !n) return; TALK.last = n;
  const P = player.root.position, N = n.root.getWorldPosition(TALK.at), big = n === keeper, bar = n === pepa, tall = camera.aspect < 1, e = TALK.k * TALK.k * (3 - 2 * TALK.k); let dx = N.x - P.x, dz = N.z - P.z; const dist = Math.hypot(dx, dz) || 1; dx /= dist; dz /= dist; const rx = -dz, rz = dx;
  if (on) {
    // in front of the player if there is room, otherwise past the shoulder. Over Pepa's counter, not into it. The Keeper is seen from the side of its nose
    const want = big ? (tall ? 3.1 : 2.5) : bar ? 1.36 : tall ? 1.7 : 2.05, room = dist > want + .1, back = bar ? want : room ? Math.min(dist - .3, want) : Math.max(want, dist < 1.5 ? dist + .75 : want), side = room ? (tall ? .3 : .5) : tall ? .42 : .62;
    let cx = N.x - dx * back + rx * side, cz = N.z - dz * back + rz * side, cy = N.y + (big ? 1.22 : bar ? 1.66 : tall ? 1.52 : 1.58); if (active === world) cy = Math.max(cy, H(cx, cz) + .45);
    // upright phone and both stand close: from the side instead of past the shoulder, which would fill half of the narrow picture. From the side where the light falls on the face
    if (tall && !room && !bar && !big) { if (TALK.k < .05) { const s = ENV.sunDir; TALK.side = active === cave || rx * s.x + rz * s.z > 0 ? 1 : -1; } const a = active === cave ? .55 : .84, l = 1.62; cx = N.x + (-dx * Math.cos(a) + rx * TALK.side * Math.sin(a)) * l; cz = N.z + (-dz * Math.cos(a) + rz * TALK.side * Math.sin(a)) * l; if (active === world) cy = Math.max(N.y + 1.52, H(cx, cz) + .45); }
    if (big) { if (TALK.k < .05) TALK.side = P.x > N.x + .1 ? -1 : 1; const r = n.root.rotation.y, a = r + TALK.side * .8, l = tall ? 3.5 : 2.75; N.x += Math.sin(r) * .8; N.z += Math.cos(r) * .8; cx = N.x + Math.sin(a) * l; cz = N.z + Math.cos(a) * l; cy = N.y + 1.7; }      // its head is held high and far in front of the body
    if (active === world) cy = overCrest(N.x, N.y + .9, N.z, cx, cy, cz, .9);
    const free = sheetEl.getBoundingClientRect().top / innerHeight, snap = TALK.k < .05 || CALM.matches ? 1 : Math.min(1, dt * 5); TALK.top = lerp(TALK.top, Math.max(.22, Math.min(.42, (.1 + free) / 2)), snap === 1 ? 1 : .15);      // the face stands in the middle of what the card leaves free
    const aim = N.y + (big ? 1.95 : 1.52) - (1 - 2 * TALK.top) * Math.tan(camera.fov * Math.PI / 360) * Math.hypot(cx - N.x, cz - N.z), off = tall ? 0 : .12;
    TALK.pos.lerp(_look.set(cx, cy, cz), snap); TALK.look.lerp(_look.set(N.x - rx * off, aim, N.z - rz * off), snap);
    let d = Math.atan2(dx, dz) - player.root.rotation.y; d = Math.atan2(Math.sin(d), Math.cos(d)); player.root.rotation.y += d * Math.min(1, dt * 6);
  }
  _qa.copy(camera.quaternion); camera.position.lerp(TALK.pos, e); camera.lookAt(TALK.look); camera.quaternion.slerp(_qa, 1 - e);
}
// a wall or a hillside between the player and the camera brings the camera closer. With the back to a wall it looks over the head
const _cam = new THREE.Vector3(), _to = new THREE.Vector3();
function clearView(c, dist, dt) {
  const T = cam.target, n = Math.max(6, Math.ceil(dist / .3)); let free = 1, rise = .75; _to.copy(T);
  for (let i = 1; i <= n; i++) { const k = i / n, x = T.x + (c.x - T.x) * k, y = T.y + (c.y - T.y) * k, z = T.z + (c.z - T.z) * k; const wall = inSolid(x, y, z, .2); if (wall || y < H(x, z) + .22) { free = (i - 1) / n; if (wall && !inSolid(x, T.y + 1.4, z, .3)) rise = .3; break; } }      // under the eaves of a low hut there is no room above the head
  const f = cam.free === undefined ? free : cam.free; cam.free = lerp(f, free, Math.min(1, dt * (free < f ? 16 : 2.2))); if (cam.free > .995) return;
  const over = Math.max(0, 1 - cam.free * dist / 1.4); c.lerpVectors(T, c, cam.free); c.y = Math.max(c.y + over * rise, H(c.x, c.z) + .35);
  _to.x -= Math.sin(cam.yaw) * over * 2.5; _to.z -= Math.cos(cam.yaw) * over * 2.5;
}
function updateCamera(dt, tt) {
  if (duo.stage.on) return duo.stage.frame(camera, tt, dt);
  if (STATE === 'cine' && quests.filmCamera(dt)) return;
  cam.yaw += ((keys.q ? 1 : 0) - (keys.r ? 1 : 0)) * dt * 1.8;
  if (park.mode === 'hang' || park.mode === 'climb') { if (!ptrs.size) { const a = player.root.rotation.y + Math.PI - cam.yaw; cam.yaw += Math.atan2(Math.sin(a), Math.cos(a)) * Math.min(1, dt * 2.4); } }      // on a wall it stays behind the climber
  const near = duo.zoom, dist = lerp(cam.dist, Math.min(cam.dist, 3.3), near), pitch = lerp(cam.pitch, Math.min(cam.pitch, .2), near);   // closer while petting
  const p = player.root.position; cam.target.lerp(new THREE.Vector3(p.x, p.y + 1.45 - .75 * near + (park.mode === 'swim' ? .75 : 0), p.z), Math.min(1, dt * 8));
  const maxD = active === cave ? 6.5 : 16; cam.dist = Math.min(cam.dist, maxD);
  const cx = cam.target.x + Math.sin(cam.yaw) * Math.cos(pitch) * dist, cz = cam.target.z + Math.cos(cam.yaw) * Math.cos(pitch) * dist;
  let cy = cam.target.y + Math.sin(pitch) * dist;
  if (active === world) { const up = Math.max(H(cx, cz), 0) + .6; if (up < cam.target.y + 4 || inlet(p.x, p.z) > 1) cy = overCrest(p.x, p.y + .4, p.z, cx, Math.max(cy, up), cz, dist * .55); } else cy = Math.min(Math.max(cy, .9), 9);      // over crests, so that feet and dog stay in the picture on a slope. Under the walls of the cove it comes closer instead of climbing the cliff
  _cam.set(cx, cy, cz); _to.copy(cam.target); if (active === world) clearView(_cam, dist, dt); const at = camera.position;
  at.lerp(_cam, Math.min(1, dt * 10)); if (active === world && inSolid(at.x, at.y, at.z, .1)) { pushOut(at, .12); for (let i = 0; i < 12 && inSolid(at.x, at.y, at.z, .04); i++) at.lerp(cam.target, .12); } camera.lookAt(_to);      // on its way it does not cut the corner of a house either; in the gap between two walls it comes closer
  const hide = active === world && Math.hypot(at.x - p.x, at.y - p.y - 1.57, at.z - p.z) < .72; if (hide || cam.hid) { player.root.visible = !hide; cam.hid = hide; }      // so close that one would see the head from inside
  const up = TALK.who ? 0 : Math.max(liftTo, duo.lift(camera, lift));
  lift = CALM.matches ? up : lerp(lift, up, Math.min(1, dt * 5)); if (lift > .5) camera.setViewOffset(innerWidth, innerHeight, 0, lift, innerWidth, innerHeight); else if (camera.view && camera.view.enabled) camera.clearViewOffset();
  talkCamera(dt);
}
// right behind the player, without flying there
function snapCamera() { const q = player.root.position; cam.target.set(q.x, q.y + 1.45, q.z); camera.position.set(q.x + Math.sin(cam.yaw) * 7, q.y + 3.5, q.z + Math.cos(cam.yaw) * 7); }
// pointer input on the 3D view: drag = look, tap = walk / interact
const ray = new THREE.Raycaster(); ray.layers.enable(1); const ndc = new THREE.Vector2();
const ptrs = new Map(); let dragMoved = 0, pinch0 = 0;
canvas.addEventListener('contextmenu', e => e.preventDefault()); addEventListener('pointerdown', () => { if (STATE === 'cine') quests.skip(); });
canvas.addEventListener('pointerdown', e => { if (STATE !== 'play') return; canvas.setPointerCapture(e.pointerId); ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY, b: e.button }); dragMoved = 0; if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; pinch0 = Math.hypot(a.x - b.x, a.y - b.y); } });
canvas.addEventListener('pointermove', e => {
  const pr = ptrs.get(e.pointerId);
  if (!pr) { if (!MOBILE && STATE === 'play') hover(e); return; }
  const dx = e.clientX - pr.x, dy = e.clientY - pr.y; pr.x = e.clientX; pr.y = e.clientY;
  if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; const d = Math.hypot(a.x - b.x, a.y - b.y); cam.dist = Math.max(3, Math.min(16, cam.dist * pinch0 / d)); pinch0 = d; dragMoved += 99; return; }
  dragMoved += Math.abs(dx) + Math.abs(dy); cam.yaw -= dx * .006 * SET.sens; cam.pitch = Math.max(.05, Math.min(1.25, cam.pitch + dy * .004 * SET.sens * (SET.inv ? -1 : 1)));
});
canvas.addEventListener('pointerup', e => { const pr = ptrs.get(e.pointerId); ptrs.delete(e.pointerId); if (pr && pr.b === 0 && dragMoved < 8 && ptrs.size === 0) clickAt(e); });
canvas.addEventListener('pointercancel', e => ptrs.delete(e.pointerId));
for (const [n, f] of [['pointerdown', 'down'], ['pointermove', 'move'], ['pointerup', 'up'], ['pointercancel', 'up']]) canvas.addEventListener(n, e => { if (STATE !== 'sail' && !(f === 'up' && trip && trip.active)) return; if (f === 'down') canvas.setPointerCapture(e.pointerId); trip[f](e); });
canvas.addEventListener('wheel', e => { e.preventDefault(); cam.dist = Math.max(3, Math.min(16, cam.dist * (1 + Math.sign(e.deltaY) * .1))); }, { passive: false });
// virtual joystick (touch)
{
  const J = $('#joy'), K = J.querySelector('.knob'); let id = null;
  const upd = e => { const r = J.getBoundingClientRect(); let x = (e.clientX - r.left - r.width / 2) / (r.width / 2), y = (e.clientY - r.top - r.height / 2) / (r.height / 2); const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } joy.x = x; joy.y = -y; K.style.transform = `translate(${x * 36}px,${y * 36}px)`; };
  J.addEventListener('pointerdown', e => { id = e.pointerId; J.setPointerCapture(id); joy.on = true; upd(e); });
  J.addEventListener('pointermove', e => { if (e.pointerId === id) upd(e); });
  const end = e => { if (e.pointerId !== id) return; id = null; joy.on = false; joy.x = joy.y = 0; K.style.transform = ''; };
  J.addEventListener('pointerup', end); J.addEventListener('pointercancel', end);
}
// while one thumb is on the stick (or has just left it) browsers send no "click" for a tap of the other thumb: the buttons of the game get it from here
{
  const taps = new Map(), near = (e, d) => Math.hypot(e.clientX - d.x, e.clientY - d.y) < 14; let real = 0, made = null;
  addEventListener('pointerdown', e => { made = null; const b = e.pointerType === 'touch' && e.target.closest('#hud button, #hud [data-k]'); if (b) taps.set(e.pointerId, { b, x: e.clientX, y: e.clientY }); }, true);
  addEventListener('pointercancel', e => taps.delete(e.pointerId), true);
  addEventListener('pointerup', e => { const d = taps.get(e.pointerId), n = real; taps.delete(e.pointerId); if (d && near(e, d)) setTimeout(() => { if (real === n && d.b.isConnected) { made = { ...d, t: performance.now() }; d.b.click(); } }, 80); }, true);
  addEventListener('click', e => { if (!e.isTrusted) return; real++; if (made && performance.now() - made.t < 500 && near(e, made)) { made = null; e.stopImmediatePropagation(); e.preventDefault(); } }, true);      // it came after all, only late
}
addEventListener('keydown', e => {
  const k = (e.key || '').toLowerCase();
  if (k === 'escape') { e.preventDefault(); if (STATE === 'sail') return openPause(); if (STATE === 'play') return duo.menuOpen ? duo.openMenu(false) : openPause(); if (STATE === 'cine') return quests.skip(); if (STATE === 'paused' || stack.length) return backScreen(); return; }
  if (STATE === 'sail') { keys[k] = true; if (k.startsWith('arrow')) e.preventDefault(); return; }
  if (STATE === 'cine' && !e.repeat) return quests.skip(); if (STATE !== 'play') return;
  keys[k] = true;
  if (k === 'e' || k === 'enter' && document.activeElement === canvas) { if (promptSpot) { e.preventDefault(); arrive(promptSpot); } }
  if (k === ' ' && !e.repeat && (e.target === canvas || e.target === document.body)) park.press(); if (k === 'c' && !e.repeat) park.let();
  if (/^[1-9]$/.test(k) && S.inv[k - 1]) pickItem(S.inv[k - 1]);
  if (k === 'm') openScreen('mapscreen'); if (k === 'j') quests.openLog('active'); if (k === 'h') showHint(); if (k === 'f' && !e.repeat) duo.openMenu(!duo.menuOpen, true);
  if (['arrowup', 'arrowdown', 'arrowleft', 'arrowright', ' '].includes(k) && !(k === ' ' && e.target !== canvas && e.target !== document.body)) e.preventDefault();   // the space bar still presses a focused button
});
addEventListener('keyup', e => { keys[(e.key || '').toLowerCase()] = false; if (e.key === ' ') park && park.release(); });
addEventListener('blur', () => { for (const k in keys) keys[k] = false; });
function pick(e) {
  const r = canvas.getBoundingClientRect(); ndc.set((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1); ray.setFromCamera(ndc, camera);
  const cand = pickables.filter(m => { const s = m.userData.spot; return s && !!s.cave === (active === cave) && visibleSpot(s) && !s.isSea; });
  const hits = ray.intersectObjects(cand, false);
  const hit = active === world ? ray.intersectObjects(GROUND, false)[0] : ray.intersectObject(CAVE.ledge, false)[0];
  if (hits[0] && (!hit || hits[0].distance < hit.distance + .5)) return { spot: hits[0].object.userData.spot, point: hits[0].point };
  if (hit) return { ground: hit.point };
  if (active === world) { const wh = ray.intersectObject(water, false)[0]; if (wh) return { sea: wh.point }; }
  return null;
}
let hoverSpot = null;
function hover(e) { const h = pick(e); hoverSpot = h && h.spot; canvas.style.cursor = hoverSpot ? 'pointer' : 'default'; }
function clickAt(e) {
  if (busy) return; const h = pick(e); if (!h) return;
  if (h.spot) return tapSpot(h.spot);
  if (h.sea) {
    const p = player.root.position; const dir = new THREE.Vector3(h.sea.x - p.x, 0, h.sea.z - p.z); const L = dir.length(); dir.normalize(); let best = p.clone();
    for (let s = 0; s < L; s += .5) { const q = p.clone().addScaledVector(dir, s); if (H(q.x, q.z) > -.2) best = q; else break; }
    const sea = spots.find(s => s.id === 'sea'); sea.pos = best; return tapSpot(sea);
  }
  if (h.ground) { const g = active === world ? wallBefore(h.ground) : h.ground; moveTarget = g.clone(); pendingSpot = null; marker.visible = active === world; marker.position.set(g.x, g.y + .05, g.z); }
}
// a tap on the wall of a house means the wall, not the ground behind it
function wallBefore(to) {
  const a = camera.position, n = Math.ceil(a.distanceTo(to) / .25); let out = false;
  for (let i = 0; i < n; i++) { _w.lerpVectors(a, to, i / n); if (!inSolid(_w.x, _w.y, _w.z, 0)) out = true; else if (out) { pushOut(_w, .4); _w.y = groundY(_w.x, _w.z); return _w; } }
  return to;
}
function visibleSpot(s) { return !s.show || s.show(); }
function tapSpot(s) {
  const p = player.root.position; const sp = s.pos; const d = Math.hypot(sp.x - p.x, sp.z - p.z);
  if (s.far) { lookAtY(player.root, sp.x, sp.z); return arrive(s); }
  if (d <= s.r && !(park.busy && active === world)) return arrive(s);
  moveTarget = new THREE.Vector3(sp.x, 0, sp.z); pendingSpot = s; marker.visible = false;
}
function arrive(s, blocked) {
  if (blocked) { const p = player.root.position; if (Math.hypot(s.pos.x - p.x, s.pos.z - p.z) > s.r * 2.2) return say(null, t('tooFar')); }
  if (!s.far) { const v = s.isSea ? { x: s.pos.x, z: s.pos.z - 9 } : s.obj && s.obj.getWorldPosition ? s.obj.getWorldPosition(new THREE.Vector3()) : s.pos; lookAtY(player.root, v.x, v.z); }
  if (s.direct) { s.direct(); save(); return; }
  if (sel) { const k = sel; sel = null; renderInv(); const fn = s.use && s.use[k]; if (fn) fn(); else say(null, t('tryUse', { i: t('items.' + k)[0].toLowerCase(), t: spotName(s) })); save(); return; }
  sheet(s);
}
const spotName = (s, text = t) => text('L.' + (typeof s.label === 'function' ? s.label() : s.label));
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
const spotTitle = (s, text) => s.id === 'happy' ? spotName(s, text) : cap(spotName(s, text));    // a typed name stays as it was typed

/* ================= UI: dialogue, verbs, chest, toasts ================= */
const msg = $('#msg'), inv = $('#inv'), sheetEl = $('#sheet');
let busy = false, inTalk = false, sheetPlainAt = null, said = null, lift = 0, liftTo = 0, byKey = false;
addEventListener('keydown', () => { byKey = true; }, true); addEventListener('pointerdown', () => { byKey = false; }, true);
const cardFocus = () => { if (byKey && STATE === 'play' && !sheetEl.hidden) (msg.querySelector('button') || $('#sheetX')).focus({ preventScroll: true }); };     // players without a pointer go on in the card
function openSheet(plain, who) { duo.hush(); if (!(trip && trip.active)) VOICE.stop(); inTalk = !!who; sheetEl.hidden = false; sheetPlainAt = plain ? player.root.position.clone() : null; sheetEl.scrollTop = 0; liftFor(); cardFocus(); }
// a card covers the lower part of the screen: the picture moves up so that the two stay visible between the panels
let cardTop = 1e4;
function liftFor() { const top = sheetEl.hidden ? innerHeight : sheetEl.getBoundingClientRect().top; cardTop = sheetEl.hidden ? 1e4 : top; const hud = innerWidth < 700 ? 120 : 20; liftTo = sheetEl.hidden ? 0 : Math.max(0, innerHeight / 2 - (Math.min(hud, top * .4) + top) / 2); document.body.classList.toggle('crowded', !sheetEl.hidden && crowded()); }
const crowded = () => { const c = sheetEl.getBoundingClientRect(); return ['.tl', '.tr'].some(q => { const r = $(q).getBoundingClientRect(); return r.bottom > c.top && r.right > c.left && r.left < c.right; }); };      // does the card lie on the display at the top?
function hideSheet() { if (!(trip && trip.active)) VOICE.stop(); const back = sheetEl.contains(document.activeElement); sheetEl.hidden = true; inTalk = false; sheetPlainAt = null; liftTo = 0; cardTop = 1e4; TALK.who = null; document.body.classList.remove('crowded'); if (back) canvas.focus(); }
$('#sheetX').onclick = hideSheet;
function say(who, txt, next) {
  msg.innerHTML = (said ? `<p class="said"><b>${duo.speaker}</b> ${said}</p>` : '') + (who ? `<b class="who">${who}</b>` : '') + `<p>${txt}</p>` + (next ? `<button class="cont">${t('cont')} ›</button>` : '');
  if (next) msg.querySelector('.cont').onclick = () => { next(); save(); };
  openSheet(!next, who); speaker(who, txt);
}
// a card with its own content, e.g. the lock of a chest
function custom(html, bind) { msg.innerHTML = html; bind(msg); openSheet(false); }
function dialog(who, opts, q) {
  msg.innerHTML = `<b class="who">${who}</b>${q ? `<p>${q}</p>` : ''}<div class="opts">${opts.map((o, i) => `<button data-i="${i}"${o.cat ? ` data-cat="${o.cat}"` : ''}>${o.t}</button>`).join('')}</div>`;
  msg.querySelectorAll('.opts button').forEach(b => b.onclick = () => { const o = opts[+b.dataset.i]; said = o.t; try { o.a(); } finally { said = null; } save(); });   // the answer shows what the player asked
  openSheet(false, who); speaker(who, q);
}
const VICON = {
  look: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>',
  take: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M7 11V5a1.5 1.5 0 0 1 3 0v5M10 10V4a1.5 1.5 0 0 1 3 0v6M13 10V5a1.5 1.5 0 0 1 3 0v6M16 11V8a1.5 1.5 0 0 1 3 0v6c0 4-3 7-7 7s-6-2-8-6l-1-3a1.5 1.5 0 0 1 2.7-1.2L7 13"/></svg>',
  talk: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1.2-4.4A8 8 0 1 1 21 12z"/></svg>',
  use: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M14.7 6.3a4 4 0 0 0-5.6 5L3 17.4V21h3.6l6.1-6.1a4 4 0 0 0 5-5.6l-2.5 2.5-2.8-.7-.7-2.8z"/></svg>'
};
function sheet(s) {
  msg.innerHTML = `<b class="who">${spotTitle(s)}</b><div class="verbs">${['look', 'take', 'talk', 'use'].map(v => `<button data-v="${v}">${VICON[v]}<span>${t('verbs.' + v)}</span></button>`).join('')}</div>`;
  const more = s.more ? s.more() : []; if (more.length) { msg.insertAdjacentHTML('beforeend', `<div class="opts two">${more.map((o, i) => `<button data-m="${i}">${o.t}</button>`).join('')}</div>`); msg.querySelectorAll('[data-m]').forEach(b => b.onclick = () => more[+b.dataset.m].a()); }
  msg.querySelectorAll('[data-v]').forEach(b => b.onclick = () => {
    const v = b.dataset.v;
    if (v === 'use') return say(null, t('useWhat', { t: spotName(s) }));
    const h = s[v]; const r = typeof h === 'function' ? h() : h;
    if (typeof r === 'string') say(null, r); else if (r === undefined && !h) say(null, t('fall.' + v));
    save();
  });
  openSheet(false);
}
function renderInv() {
  let h = ''; const n = Math.max(MOBILE ? 1 : 6, S.inv.length); inv.classList.toggle('none', !S.inv.length);      // an empty bag does not cover the picture
  for (let i = 0; i < n; i++) { const k = S.inv[i]; h += k ? `<div class="slot${k === sel ? ' on' : ''}" data-k="${k}" tabindex="0" role="button" title="${t('items.' + k)[0]}" aria-label="${t('items.' + k)[0]}"><img src="assets/icon_${k}.webp" alt="" draggable="false"></div>` : '<div class="slot empty"></div>'; }
  inv.innerHTML = h;
}
const pickItem = k => { if (!k) return; sel = sel === k ? null : k; renderInv(); say(null, sel ? `<b>${t('items.' + k)[0]}.</b> ${t('items.' + k)[1]}<br><i>${t('tapUse')}</i>` : t('putBack', { i: t('items.' + k)[0].toLowerCase() })); };
inv.addEventListener('click', e => { const el = e.target.closest('[data-k]'); if (el) pickItem(el.dataset.k); });
inv.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); const el = e.target.closest('[data-k]'); if (el) pickItem(el.dataset.k); } });
// one message at a time. While somebody talks or a banner is up they wait, so no face is covered
const queue = []; let held = 0;
function toast(small, big, img) { queue.push([small, big, img]); nextToast(); }
function nextToast() {
  const box = $('#toasts'); if (!queue.length || box.children.length) return; clearTimeout(held); if (document.body.classList.contains('talking') || !$('#qbanner').hidden) { held = setTimeout(nextToast, 400); return; } const [small, big, img] = queue.shift();
  const d = document.createElement('div'); d.className = 'toast glass'; d.innerHTML = `${img ? `<img src="${img}" alt="">` : ''}<div><small>${small}</small><b>${big}</b></div>`;
  box.appendChild(d); setTimeout(() => { d.remove(); nextToast(); }, 3700);
}

/* ================= story logic ================= */
function takePage(k) { F['pg_' + k] = 1; AUDIO.play('page'); buzz(20); if (active === world) fire.sparkle(pageObjs[k].position); toast(t('U.pageFound'), t('pages.' + k)[0], 'assets/icon_chart.webp'); say(t('S.pageTitle', { n: nPages() }), t('pages.' + k)[1]); }
const tomeuTalk = hi => dialog(t('D.talkTomeu'), [
  ...quests.talk('tomeu'),
  { t: t('D.t1'), a: () => { F.metTomeu = 1; if (F.oarGiven && F.lanternGiven) return depart(); say('Tomeu', t('D.t1r'), tomeuTalk); } },
  { t: t('D.t2'), a: () => say('Tomeu', t('D.t2r'), tomeuTalk) },
  { t: t('D.t3'), a: () => say('Tomeu', t('D.t3r'), tomeuTalk) },
  ...(!F.free ? [{ t: t('D.t5'), a: () => { F.askedDog = 1; say('Tomeu', t('D.t5r'), tomeuTalk); } }] : []),
  { t: t('D.t4'), a: () => say('Tomeu', t('D.t4r')) }
], hi === 1 ? t('D.tHi') : '');
function giveTomeu(k) {
  if (k === 'oar') { F.oarGiven = 1; drop('oar'); } else { F.lanternGiven = 1; drop('lantern'); }
  if (F.oarGiven && F.lanternGiven) say('Tomeu', t('D.tBoth'), depart);
  else say('Tomeu', k === 'oar' ? t('D.tOarGiven') : t('D.tLampGiven'));
}
// Tomeu gives you the tiller. The trip ends in the cave, also when it is skipped
function depart() { say(null, t('S.depart'), () => { hideSheet(); fade(() => { STATE = 'sail'; trip.start(arriveCave); }); }); VOICE.speak('tomeu', t('S.depart')); }
function arriveCave(clean, st) {
  VOICE.stop(); F.atSea = 1; add('lantern'); enterCave(() => { clean(); if (STATE === 'sail') STATE = 'play'; resize(); if (st.skip) return;
    quests.xp(20 + st.caught * 5 - Math.min(15, st.hits * 5)); setTimeout(() => toast(t('T.done'), t('T.score', { s: Math.round(st.time), g: st.caught, b: st.hits }), 'assets/icon_spyglass.webp'), 1800); });
}
const pepaTalk = hi => dialog(t('D.talkPepa'), [
  ...quests.talk('pepa'),
  { t: t('D.p1'), a: () => say('Pepa', t('D.p1r'), pepaTalk) },
  { t: t('D.p2'), a: () => { F.askedLamp = 1; say('Pepa', F.gotLantern ? t('D.p2have') : t('D.p2r', { r: F.gaveRose ? t('D.p2rose') : '', f: F.gaveFish ? t('D.p2fish') : '' }), pepaTalk); } },
  { t: t('D.p3'), a: () => say('Pepa', t('D.p3r'), pepaTalk) },
  { t: t('D.p5'), a: () => { F.askedDog = 1; say('Pepa', F.free ? t('D.p5free') : t('D.p5r'), pepaTalk); } },
  { t: t('D.p4'), a: () => say('Pepa', t('D.p4r')) }
], hi === 1 ? t('D.pHi') : '');
function pepaGive(k) {
  drop(k); if (k === 'rosemary') F.gaveRose = 1; else F.gaveFish = 1;
  if (F.gaveRose && F.gaveFish) { F.gotLantern = 1; add('lantern'); say('Pepa', t('D.pBoth')); }
  else say('Pepa', k === 'rosemary' ? t('D.pRose') : t('D.pFish'));
}
const brunoTalk = hi => dialog(t('D.talkBruno'), [
  ...quests.talk('bruno'),
  { t: t('D.b1'), a: () => say('Bruno', t('D.b1r'), brunoTalk) },
  { t: t('D.b2'), a: () => say('Bruno', F.line ? t('D.b2have') : t('D.b2r'), brunoTalk) },
  { t: t('D.b3'), a: () => say('Bruno', t('D.b3r'), brunoTalk) },
  { t: t('D.b4'), a: () => say('Bruno', t('D.b4r')) }
], hi === 1 ? t('D.bHi') : '');
// one remark each about the white jacket and about every kind of weather, then the talk itself
function jacket(who, talk) {
  const k = 'gala' + who; if (duo.gala && !F[k] && TXT.en.S[k]) { F[k] = 1; return say(who, t('S.' + k), talk); }
  const w = moods && moods.remark(who); return w ? say(who, w, talk) : talk(1);
}
function openChest() { if (F.free) return say(null, t('S.chestAfter')); F.free = 1; drop('key'); AUDIO.play('open'); setTimeout(() => AUDIO.play('win', .8), 350); toast(t('duo.ballGot'), t('items.ball')[0], 'assets/icon_ball.webp'); say(null, t('S.chestOpen')); duo.unpack(); }
// the goat: at first he only hides behind your legs, with his ball he solves it
function meetGoat() {
  if (F.goat || busy || player.root.position.distanceTo(goat.root.position) > 5) return;
  if (F.free) { const from = goat.root.position; F.goat = 1; duo.chase(from, { ...goatPlace(), go: () => placeGoat(true) }); say(t('L.happy'), t('S.goatHappy')); save(); }
  else if (!F.goatJoke) { F.goatJoke = 1; duo.hide(goat.root.position); say(t('L.happy'), t('S.goatJoke')); save(); }
}
function fishing() {
  let hits = 0, miss = 0, t0 = performance.now(), speed = 1, z0 = Math.random() * .55 + .1, zw = .28, pos = 0, done = false;
  msg.innerHTML = `<b class="who">${t('S.fishTitle')}</b><p>${t('S.fishText')}</p><div class="track"><div class="zone" id="fz"></div><div class="needle" id="fn"></div></div><button class="cont" id="reel">${t('S.reel')}</button>`; openSheet(false);
  const fz = $('#fz'), fn = $('#fn'); const setZone = () => { fz.style.left = z0 * 100 + '%'; fz.style.width = zw * 100 + '%'; }; setZone();
  const tk = now => { if (done || !document.body.contains(fn)) return; pos = (Math.sin((now - t0) / 1000 * speed * Math.PI) + 1) / 2; fn.style.left = pos * 100 + '%'; requestAnimationFrame(tk); }; requestAnimationFrame(tk);
  const reel = () => { if (done) return; if (pos >= z0 && pos <= z0 + zw) { hits++; speed += .3; zw = Math.max(.18, zw - .04); z0 = Math.random() * (1 - zw); AUDIO.play('ding', .8, 1 + hits * .08); buzz(15); } else { miss++; AUDIO.play('bubble', .8, .7); } setZone(); $('#fh').textContent = hits; $('#fm').textContent = miss;
    if (hits >= 3) { done = true; drop('mussel'); add('fish'); F.caught = 1; AUDIO.play('win'); buzz([20, 40, 60]); say(null, t('S.fishWin')); quests.onFish(); save(); } else if (miss >= 3) { done = true; drop('mussel'); AUDIO.play('fail', .7); say(null, t('S.fishLose')); save(); } };
  $('#reel').onpointerdown = e => { e.preventDefault(); reel(); }; $('#reel').onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); reel(); } };
}
function press(s) {
  S.seq.push(s); const ok = S.seq.every((v, i) => v === ORDER[i]); const nm = t('L.' + s);
  AUDIO.step('thud', .5); if (!ok) { S.seq = []; if (CAVE.knock) CAVE.knock(s); AUDIO.play('fail', .5); buzz(40); say(null, t('S.stoneWrong', { s: LANG === 'es' ? nm : s })); }
  else if (S.seq.length === ORDER.length) { F.open = 1; S.seq = []; AUDIO.rumble(3.4); AUDIO.play('sparkle', .8); buzz([60, 40, 60, 40, 160]); say(null, t('S.stoneOpen')); }
  else say(null, t('S.stoneOk', { s: LANG === 'es' ? nm : s }));
  save();
}
const KEEPER = () => cap(t('L.keeper'));
function keeperTalk() { const L = ['S.keeperTalk', ...(duo.glasses ? ['S.keeperGlasses'] : []), 'S.keeperHappy'], card = i => i < L.length ? say(KEEPER(), t(L[i]), () => card(i + 1)) : keeperRiddle(); card(0); }
const keeperRiddle = () => dialog(t('D.keeperAsks'), [
  { t: t('S.riddleA1'), a: () => say(KEEPER(), t('S.riddleR1'), keeperRiddle) },
  { t: t('S.riddleA2'), a: () => { AUDIO.play('win'); say(KEEPER(), t('S.riddleR2'), () => { add('chart'); quests.evaluate(); save(); showEnd(); }); } },
  { t: t('S.riddleA3'), a: () => say(KEEPER(), t('S.riddleR3'), keeperRiddle) }
], t('S.riddleQ'));
function showEnd() {
  const n = nPages();
  $('#endTitle').textContent = tRaw('endTitle'); $('#endP1').innerHTML = t('endP1'); $('#endP2').innerHTML = t('endP2') + ' ' + t('endHappy');
  $('#pages').innerHTML = n === 5 ? t('endAll') : t('endSome', { n }); $('#theEnd').textContent = tRaw('theEnd');
  STATE = 'paused'; document.body.classList.add('menu'); stack.length = 0; show('end');
}
function hint() {
  if (active === cave) { if (!F.lit) return t('H.cave1'); if (!F.open) return t('H.cave2'); return t('H.cave3'); }
  if (has('chart')) return t('H.free'); if (!F.metTomeu) return t('H.meet');
  if (!F.oarGiven) { if (!F.door) return has('driftwood') ? t('H.door') : t('H.drift'); if (!F.oar) return t('H.oar'); return t('H.giveOar'); }
  if (!F.lanternGiven) {
    if (!F.gotLantern) {
      if (wantsLamp()) return t('H.ask'); if (!F.gaveRose) { if (has('rosemary')) return t('H.rose'); if (!F.goat) return F.free ? t('H.goatBall') : has('biscuit') ? t('H.goatB') : t('H.goatJar'); return t('H.pick'); }
      if (has('fish')) return t('H.fishGive');
      if (!F.line) return has('shell') ? t('H.shellB') : t('H.shellFind');
      if (!has('mussel')) return t('H.bait'); return t('H.cast');
    }
    return t('H.giveLamp');
  }
  if (!F.free) return t('H.chest');
  return t('H.row');
}
const showHint = () => say(t('hint'), `${quests.hint() || hint()}<br><i>${t('duo.tip')}</i>`);


/* ================= scene switching ================= */
function fade(fn) { const f = $('#fade'); f.classList.add('on'); busy = true; setTimeout(() => { fn(); setTimeout(() => { f.classList.remove('on'); busy = false; }, 120); }, 650); }
function enterCave(first) {
  fade(() => {
    if (first) first(); moveTarget = pendingSpot = null; marker.visible = false; active = cave; S.scene = 'cave'; cave.add(player.root); player.root.position.set(2, .5, 2.5); player.root.rotation.y = Math.PI; cam.yaw = -.12; cam.pitch = .25; cam.dist = 5.5;
    cave.add(dog.root); duo.reset(); camera.position.set(2, 3, 8); cam.target.set(2, 2, 2.5);
    discover('cave'); say(null, t('S.enterCave')); VOICE.speak('tomeu', t('S.enterCave'), { cave: true }); save(); refreshWhere();
  });
}
function enterWorld(px, pz) { moveTarget = pendingSpot = null; marker.visible = false; active = world; S.scene = 'world'; world.add(player.root); world.add(dog.root); player.root.position.set(px, H(px, pz), pz); duo.reset(); }

/* ================= places, map, fast travel ================= */
const PLACES = { beach: [8, 8, 0], bar: [74, 4, -.9], path: [-108, 26, -1.2], tower: [-140, 0, -.7], quarry: [-254, 5, -.5], cove: [112, -6, -1.9] };
function placeKey() { if (active === cave) return 'cave'; const { x, z } = player.root.position; return x > 117 && z < 2 ? 'cove' : x > 60 ? Math.hypot(x - 84, z - 14) < 14 ? 'bar' : 'village' : x > -55 ? 'beach' : x > -128 ? 'path' : x > -195 ? 'tower' : x > -238 ? 'path' : 'quarry'; }
function discover(k) { S.disc = S.disc || {}; if (!S.disc[k]) { S.disc[k] = 1; if (STATE === 'play' && k !== 'beach') toast(t('U.newPlace'), t('places.' + k)); if (STATE === 'play') AUDIO.play('open', .6); } }
let lastWhere = '';
function refreshWhere() { const k = placeKey(); discover(k); const n = t('places.' + k); if (n !== lastWhere) { lastWhere = n; $('#where').textContent = n; } $('#mapbtn').style.display = active === cave ? 'none' : ''; }
let mapBase = null; const mapC = $('#map'), mg = mapC.getContext('2d');
function drawMarks(cv, g, base, s = 1) {
  g.putImageData(base, 0, 0);
  const dot = (x, z, c, r) => { const [a, b] = toMap(cv, x, z); g.fillStyle = c; g.beginPath(); g.arc(a, b, r * s, 0, 7); g.fill(); g.strokeStyle = '#1a120c'; g.lineWidth = s; g.stroke(); };
  for (const k of ['beach', 'bar', 'tower', 'quarry']) if (!F['pg_' + k]) { const p = pageObjs[k].position; dot(p.x, p.z, '#fff2b0', 2.5); }
  quests.mapMarks(cv, g, s, toMap);
  const p = player.root.position, [a, b] = toMap(cv, p.x, p.z); g.save(); g.translate(a, b); g.rotate(-player.root.rotation.y + Math.PI); g.fillStyle = '#ff6b4a'; g.beginPath(); g.moveTo(0, -7 * s); g.lineTo(5 * s, 5 * s); g.lineTo(-5 * s, 5 * s); g.closePath(); g.fill(); g.strokeStyle = '#fff'; g.lineWidth = 1.5 * s; g.stroke(); g.restore();
}
let bigBase = null;
function renderBigMap() {
  const cv = $('#bigmap'); if (!bigBase) bigBase = paintMap(cv); drawMarks(cv, cv.getContext('2d'), bigBase, 2.2);
  const here = placeKey();
  $('#pins').innerHTML = Object.entries(PLACES).map(([k, [x, z]]) => { const [a, b] = toMap(cv, x, z); const ok = S.disc && S.disc[k]; return `<button class="pin${ok ? '' : ' locked'}${here === k ? ' here' : ''}" data-place="${k}" style="left:${a / cv.width * 100}%;top:${b / cv.height * 100}%"><i></i><span>${ok ? t('places.' + k) : t('U.notFound')}</span></button>`; }).join('');
  $('#plist').innerHTML = Object.keys(PLACES).map(k => { const ok = S.disc && S.disc[k]; return `<button class="mb glass${here === k ? ' here' : ''}" data-place="${k}"${ok ? '' : ' disabled'}><i></i><span>${ok ? t('places.' + k) : t('U.notFound')}</span></button>`; }).join('');
  $('#pins').inert = innerWidth <= 760;                // there the list replaces them
  document.querySelectorAll('#mapscreen [data-place]').forEach(b => b.onclick = () => { const k = b.dataset.place; if (!(S.disc && S.disc[k])) return; travel(k); });
}
// the names on the map keep clear of each other, of the other pins and of the edge
function spreadPins() {
  const box = $('.mapwrap').getBoundingClientRect(), pins = [...document.querySelectorAll('#pins .pin')], taken = pins.map(p => p.querySelector('i').getBoundingClientRect()), hit = (a, b) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
  for (const p of pins) { const sp = p.querySelector('span'); sp.style.transform = ''; const r = sp.getBoundingClientRect(); if (!r.width) return; const h = r.height + 1, w = r.width / 2 + 14;
    for (const [ox, oy] of [[0, 0], [0, h], [w, -h * .8], [-w, -h * .8], [0, -h - 24], [w * .6, h], [-w * .6, h], [0, h * 2], [0, -h * 2 - 24]]) { const x = ox + Math.max(box.left + 6 - r.left - ox, Math.min(0, box.right - 6 - r.right - ox)), at = { left: r.left + x, right: r.right + x, top: r.top + oy, bottom: r.bottom + oy }; if (at.top < box.top + 4 || at.bottom > box.bottom - 4 || taken.some(q => hit(at, q))) continue; sp.style.transform = `translate(${x}px,${oy}px)`; taken.push(at); break; } }
}
function travel(k) {
  closeAll(); STATE = 'play'; document.body.classList.remove('menu');
  fade(() => { if (trip && trip.active) trip.stop(); const [x, z, yw] = PLACES[k]; if (active === cave) enterWorld(x, z); player.root.position.set(x, H(x, z), z); cam.yaw = yw; moveTarget = null; pendingSpot = null; duo.reset(); snapCamera(); hideSheet(); refreshWhere(); save(); });
}
$('#mapbtn').onclick = () => openScreen('mapscreen');

/* ================= objectives, waypoint, interaction prompt ================= */
const SP = id => { const s = spots.find(x => x.id === id); return s ? s.pos : null; };
// nobody has told you yet what Pepa wants for her lantern
const wantsLamp = () => !F.askedLamp && !F.gaveRose && !F.gaveFish && !F.goat && !has('rosemary') && !has('fish');
function objective() {
  let k, tg;
  if (active === cave) { if (!F.lit) [k, tg] = ['cave1', SP('niche')]; else if (!F.open) [k, tg] = ['cave2', SP('niche')]; else [k, tg] = ['cave3', SP('keeper')]; return { k, target: tg }; }
  if (has('chart')) return { k: 'free', target: null };      // the story is told, the island stays open
  if (!F.metTomeu) [k, tg] = ['meet', SP('tomeu')];
  else if (!F.oarGiven) { if (!F.door) [k, tg] = has('driftwood') ? ['door', SP('door')] : ['drift', SP('drift')]; else if (!F.oar) [k, tg] = ['oar', SP('oar')]; else [k, tg] = ['giveOar', SP('tomeu')]; }
  else if (!F.lanternGiven) {
    if (!F.gotLantern) {
      if (wantsLamp()) [k, tg] = ['ask', SP('pepa')];
      else if (!F.gaveRose) { if (has('rosemary')) [k, tg] = ['rose', SP('pepa')]; else if (!F.goat) [k, tg] = has('biscuit') || F.free ? ['goat', SP('goat')] : ['jar', SP('jar')]; else [k, tg] = ['pick', SP('rose')]; }
      else if (has('fish')) [k, tg] = ['fish', SP('pepa')];
      else if (!F.line) [k, tg] = has('shell') ? ['bruno', SP('bruno')] : ['shell', SP('shell')];
      else if (!has('mussel')) [k, tg] = ['bait', SP('pool')];
      else [k, tg] = ['cast', new THREE.Vector3(2, 0, -1)];
    } else [k, tg] = ['lamp', SP('tomeu')];
  } else [k, tg] = ['row', SP('tomeu')];
  return { k, target: tg };
}
function sideQuest() {
  if (F.free || active === cave || !F.metTomeu) return null;
  const p = player.root.position, far = id => p.distanceTo(SP(id)), who = far('tomeu') < far('pepa') ? 'tomeu' : 'pepa';
  if (!F.askedDog) return { k: 'dog1', target: SP(who) };
  if (!has('key') && !F.gotKey) return { k: 'dog2', target: SP('keyhook') };
  return { k: 'dog3', target: SP('chest') };
}
const wpEl = $('#wp'), wpdEl = $('#wpd'); let wpBox = null;
let promptSpot = null, aim = null, letShown = ''; const _aim = new THREE.Vector3();
function updateHUD(tt) {
  const ob = quests.hud(), dist = ob.dist, p = player.root.position;
  // 3D waypoint + edge arrow
  const show = SET.wp && ob.target && dist > 4 && STATE === 'play' && !duo.close && !TALK.who && !quests.racing;       // nothing points elsewhere while the two have their moment
  aim = show && active === world ? { to: _aim.set(ob.target.x, Math.max(H(ob.target.x, ob.target.z), 0), ob.target.z), far: dist } : null;
  wpEl.style.display = 'none'; wpdEl.style.display = 'none'; wpBox = null;
  if (show) {
    const v = new THREE.Vector3(ob.target.x, (active === world ? Math.max(H(ob.target.x, ob.target.z), 0) : 0) + 3.2, ob.target.z).project(camera);
    const W = innerWidth, Hh = innerHeight; let x = (v.x * .5 + .5) * W, y = (-v.y * .5 + .5) * Hh; const behind = v.z > 1;
    const m = 46, off = behind || x < m || x > W - m || y < m + 60 || y > Hh - m - 90;
    if (off) { let dx = v.x, dy = -v.y; if (behind) { dx = -dx; dy = -dy; } const a = Math.atan2(dy, dx); const r = Math.min((W / 2 - m) / Math.abs(Math.cos(a) || 1e-3), (Hh / 2 - m - 70) / Math.abs(Math.sin(a) || 1e-3)); x = W / 2 + Math.cos(a) * r; y = Hh / 2 + Math.sin(a) * r;
      for (const r of topBoxes()) if (x > r.left - 26 && x < r.right + 26 && y > r.top - 20 && y < r.bottom + 26) y = r.bottom + 34;      // not on top of the buttons
      if (y + 50 < cardTop) { wpBox = { left: x - 28, right: x + 28, top: y - 26, bottom: y + 48 }; wpEl.style.display = 'block'; wpEl.style.transform = `translate(${x}px,${y}px) rotate(${a + Math.PI / 2}rad)`; wpdEl.style.display = 'block'; wpdEl.style.transform = `translate(${x}px,${y + 24}px) translateX(-50%)`; wpdEl.textContent = `${Math.round(dist)} ${t('U.m')}`; } }      // not behind an open card
  }
  // interaction prompt for the nearest thing within reach
  let best = null, bd = 1e9;
  for (const s of spots) { if (!!s.cave !== (active === cave) || s.isSea || s.far || s.id === 'happy' || !visibleSpot(s)) continue; const d = Math.hypot(s.pos.x - p.x, s.pos.z - p.z), rank = d + s.r * .05; if (d < s.r + .9 && rank < bd) { bd = rank; best = s; } }   // of two things at one place the smaller one: the door, not the whole tower
  if (!best && active === world && (sel || !MOBILE) && nearWater()) { best = spots.find(s => s.isSea); best.pos = p.clone(); }
  if (!best && !MOBILE && duo.idle) best = spots.find(s => s.id === 'happy');            // with the keyboard he is within reach when nothing else is
  promptSpot = STATE === 'play' && !duo.close && !park.busy ? best : null;
  if (letShown !== park.can) { letShown = park.can; const b = $('#let'); b.classList.toggle('on', !!letShown); b.setAttribute('aria-label', tRaw(letShown === 'drop' ? 'U.letGo' : 'U.climbDown')); b.tabIndex = letShown ? 0 : -1; }
  const pr = $('#prompt');
  if (promptSpot && sheetEl.hidden) { pr.style.display = 'flex'; $('#promptT').textContent = (sel ? tRaw('verbs.use') + ' → ' : '') + spotTitle(promptSpot, tRaw); } else pr.style.display = 'none';
  // plain messages close themselves once you walk away, but not before there was time to read them
  if (sheetPlainAt) { const d = p.distanceTo(sheetPlainAt); if (d > 5 && (clock.elapsedTime > TALK.until || d > 40)) hideSheet(); }
  if (TALK.who && TALK.who.root.getWorldPosition(_look).distanceTo(p) > 7) TALK.who = null;
}
$('#prompt').onclick = () => { if (promptSpot) arrive(promptSpot); };

/* ================= labels ================= */
const lblBox = $('#labels'), hudBoxes = []; let boxAge = 0;
// where the cards and buttons at the top are. Read again now and then, they grow and shrink
function topBoxes() { if (!hudBoxes.length || ++boxAge > 12) { boxAge = 0; hudBoxes.length = 0; for (const el of document.querySelectorAll('.tl > :not([hidden]), .tr > button, .tr > .ibtns')) { const r = el.getBoundingClientRect(); if (r.width && getComputedStyle(el).opacity > .1) hudBoxes.push(r); } } return hudBoxes; }
function updateLabels() {
  if (STATE !== 'play' || duo.close || TALK.who) { lblBox.innerHTML = ''; return; }
  const p = player.root.position; const list = spots.filter(s => !!s.cave === (active === cave) && !s.isSea && !s.far && visibleSpot(s)).map(s => [s, Math.hypot(s.pos.x - p.x, s.pos.z - p.z)]).filter(([s, d]) => d < (active === cave ? 9 : 14) && (s.id !== 'happy' || d > 3.5 || hoverSpot === s || promptSpot === s)).sort((a, b) => a[1] - b[1]).slice(0, 5);
  let h = ''; const W = innerWidth, Hh = innerHeight, v = new THREE.Vector3(), put = [], lit = s => hoverSpot === s || promptSpot === s;
  for (const [s] of list.sort((a, b) => lit(b[0]) - lit(a[0]) || a[1] - b[1])) { if (s.obj && s.obj.getWorldPosition) s.obj.getWorldPosition(v); else v.copy(s.pos); v.y += s.id === 'tower' ? 13 : s.id.startsWith('cat') ? .62 : ['happy', 'shell', 'drift', 'chest'].includes(s.id) || s.id.startsWith('page') || /^q_(?!beacon|kiln|cairn|flag)/.test(s.id) ? .9 : /^(moon|star|sun|wave)$/.test(s.id) ? .45 : 2.1; v.project(camera); if (v.z > 1 || Math.abs(v.x) > 1.05 || Math.abs(v.y) > 1.05) continue;
    const name = spotTitle(s), w = name.length * 7.3 + 24, q = wpBox; let x = Math.min(W - w / 2 - 6, Math.max(w / 2 + 6, (v.x * .5 + .5) * W)), y = (-v.y * .5 + .5) * Hh; if (y < 31) { if (!lit(s)) continue; y = 31; }      // never cut by the edge of the picture
    if (q && x + w / 2 > q.left && x - w / 2 < q.right && y > q.top && y - 26 < q.bottom) { const to = x * 2 > q.left + q.right ? q.right + w / 2 + 4 : q.left - w / 2 - 4; if (to - w / 2 > 5 && to + w / 2 < W - 5) x = to; else y = q.top - 4; }      // beside the arrow or above it
    if (topBoxes().some(r => x + w / 2 > r.left && x - w / 2 < r.right && y > r.top && y - 26 < r.bottom) || put.some(q => Math.abs(q[0] - x) < (q[2] + w) / 2 && Math.abs(q[1] - y) < 27)) continue; put.push([x, y, w]);   // names never cover each other, the nearest wins
    h += `<span class="lb${lit(s) ? ' on' : ''}" style="left:${x}px;top:${y}px">${name}</span>`; }
  lblBox.innerHTML = h;
}

/* ================= menus ================= */
const SCREENS = ['title', 'pause', 'duo', 'settings', 'how', 'mapscreen', 'quests', 'confirm', 'end'];
const stack = [];
function closeAll() { SCREENS.forEach(id => $('#' + id).hidden = true); stack.length = 0; $('#game').inert = false; duo.onScreen(null); }
function show(id) { SCREENS.forEach(s => $('#' + s).hidden = s !== id); $('#game').inert = true; duo.onScreen(id, STATE === 'title'); if (id !== 'title') $('#' + id).focus({ preventScroll: true }); document.querySelectorAll('#' + id + ' :is(.panel, .card)').forEach(el => { el.scrollTop = 0; }); longPanels(); }
// a small arrow above the last button as long as a panel goes on below
function longPanels() { document.querySelectorAll('.screen:not([hidden]) :is(.panel, .card)').forEach(el => el.classList.toggle('more', el.scrollHeight - el.scrollTop - el.clientHeight > 20)); }
document.addEventListener('scroll', longPanels, { capture: true, passive: true }); addEventListener('resize', longPanels);
function openScreen(id) {
  if (STATE === 'play') { STATE = 'paused'; document.body.classList.add('menu'); stack.length = 0; }
  if (id === 'mapscreen') renderBigMap(); if (id === 'quests') quests.renderLog(); if (id === 'settings') renderSettings(); if (id === 'how') renderHow();
  const cur = SCREENS.find(s => !$('#' + s).hidden); if (cur) stack.push(cur);
  show(id); if (id === 'mapscreen') spreadPins();
}
function backScreen() { const cur = SCREENS.find(s => !$('#' + s).hidden), prev = stack.pop(); if (!prev) return resume(); show(prev); const b = $(`#${prev} [data-open="${cur}"]`); if (b) b.focus({ preventScroll: true }); }
function openPause() { if (busy) return; STATE = 'paused'; document.body.classList.add('menu'); stack.length = 0; show('pause'); for (const k in keys) keys[k] = false; }
function resume() { closeAll(); STATE = trip && trip.active ? 'sail' : 'play'; document.body.classList.remove('menu'); canvas.focus(); }
function showTitle() { STATE = 'title'; document.body.classList.add('menu'); stack.length = 0; show('title'); $('#mContinue').hidden = !(hadSave || started); }
document.querySelectorAll('[data-open]').forEach(b => b.onclick = () => openScreen(b.dataset.open));
document.querySelectorAll('[data-back]').forEach(b => b.onclick = backScreen);
$('#menubtn').onclick = openPause; $('#pResume').onclick = resume; $('#pMain').onclick = () => { save(); showTitle(); };
for (const id of ['#jbtn', '#trk', '#rankw']) $(id).onclick = () => quests.openLog('active'); $('#trk2').onclick = () => quests.swap(); $('#pQuests').onclick = () => quests.openLog('active'); $('#hintbtn').onclick = showHint;
if (document.fullscreenEnabled) { const b = $('#pFull'); b.hidden = false; b.onclick = () => { const d = document; (d.fullscreenElement ? d.exitFullscreen() : d.documentElement.requestFullscreen({ navigationUI: 'hide' })).catch(() => { b.hidden = true; }); }; }
// jump: it counts when the finger comes down, not when it leaves
{ const J = $('#jump'), L = $('#let'), down = f => e => { e.preventDefault(); if (STATE === 'play') f(); }; J.addEventListener('pointerdown', down(() => { J.setPointerCapture && J.classList.add('hit'); park.press(); }));
  for (const n of ['pointerup', 'pointercancel', 'pointerleave']) J.addEventListener(n, () => { J.classList.remove('hit'); park && park.release(); }); L.addEventListener('pointerdown', down(() => park.let()));
  J.onclick = e => { if (e.detail === 0 && e.isTrusted && STATE === 'play') { park.press(); park.release(); } }; L.onclick = e => { if (e.detail === 0 && e.isTrusted && STATE === 'play') park.let(); }; }
$('#run').onclick = () => { runHeld = !runHeld; $('#run').classList.toggle('on', runHeld); $('#run').setAttribute('aria-pressed', runHeld); };
let started = false;
function startGame(isNew) {
  if (trip && trip.active) { if (!isNew) return resume(); trip.stop(); }      // from the pause of the crossing to the title and back
  started = true; closeAll();
  if (isNew) newGame(); else { if (S.scene === 'cave' && active !== cave) { active = cave; cave.add(player.root); cave.add(dog.root); player.root.position.set(2, .5, 2.5); player.root.rotation.y = Math.PI; cam.yaw = -.12; cam.dist = 5.5; duo.reset(); } if (active === cave) say(null, t('S.enterCave')); else if (placeKey() === 'beach') say(null, t('S.enterBeach')); else hideSheet(); }
  snapCamera();
  STATE = 'play'; document.body.classList.remove('menu'); canvas.focus(); cardFocus();
}
$('#mContinue').onclick = () => startGame(false);
$('#mNew').onclick = () => { if (hadSave || started) openScreen('confirm'); else startGame(true); };
$('#cYes').onclick = () => startGame(true);
$('#again').onclick = () => openScreen('confirm'); $('#endBack').onclick = () => travel('beach');
function renderHow() { $('#howList').innerHTML = t('U.how').map(([h, d]) => `<li><b class="h">${h}</b><span>${d}</span></li>`).join(''); }
function renderSettings() {
  const mark = (sel, attr, val) => document.querySelectorAll(sel + ' button').forEach(b => { const on = b.dataset[attr] === String(val); b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); });
  mark('#sQ', 'q', SET.q); mark('#sWx', 'w', SET.wx); mark('#sMood', 'm', SET.mood); mark('#sVoi', 'v', SET.voices ? 1 : 0); mark('#sInv', 'v', SET.inv ? 1 : 0); mark('#sWp', 'v', SET.wp ? 1 : 0); $('#sSens').value = SET.sens;
  mark('#sSnd', 'v', SET.sound ? 1 : 0); mark('#sHap', 'v', SET.haptics ? 1 : 0); $('#sMus').value = SET.music; $('#sFx').value = SET.sfx; $('#sAmb').value = SET.amb; $('#rowHap').hidden = !navigator.vibrate;
}
document.querySelectorAll('#sQ button').forEach(b => b.onclick = () => { SET.q = b.dataset.q; saveSet(); applyQuality(); renderSettings(); });
document.querySelectorAll('#sWx button').forEach(b => b.onclick = () => { SET.wx = b.dataset.w; saveSet(); wx.choose(SET.wx, 5); renderSettings(); });   // quick change, so that the choice can be seen behind the panel
document.querySelectorAll('#sMood button').forEach(b => b.onclick = () => { SET.mood = b.dataset.m; saveSet(); daylight(4); renderSettings(); });
document.querySelectorAll('#sVoi button').forEach(b => b.onclick = () => { SET.voices = b.dataset.v === '1'; saveSet(); if (!SET.voices) VOICE.stop(); renderSettings(); });
document.querySelectorAll('#sInv button').forEach(b => b.onclick = () => { SET.inv = b.dataset.v === '1'; saveSet(); renderSettings(); });
document.querySelectorAll('#sWp button').forEach(b => b.onclick = () => { SET.wp = b.dataset.v === '1'; saveSet(); renderSettings(); });
$('#sSens').oninput = e => { SET.sens = +e.target.value; saveSet(); };
const heard = () => { saveSet(); AUDIO.apply({ sound: SET.sound, music: SET.music, sfx: SET.sfx, amb: SET.amb }); };
document.querySelectorAll('#sSnd button').forEach(b => b.onclick = () => { SET.sound = b.dataset.v === '1'; heard(); renderSettings(); });
document.querySelectorAll('#sHap button').forEach(b => b.onclick = () => { SET.haptics = b.dataset.v === '1'; saveSet(); buzz(30); renderSettings(); });
// the film once more: the island rests behind it and its sounds step back
$('#rowFilm').hidden = !FILM.replay; $('#sFilm').onclick = async () => { AUDIO.hush(true); FILM.hold = true; try { await FILM.replay(LANG); } finally { FILM.hold = false; AUDIO.hush(false); $('#sFilm').focus({ preventScroll: true }); } };
$('#sMus').oninput = e => { SET.music = +e.target.value; heard(); }; $('#sAmb').oninput = e => { SET.amb = +e.target.value; heard(); }; $('#sFx').oninput = e => { SET.sfx = +e.target.value; heard(); }; $('#sFx').onchange = () => AUDIO.play('ding');
function applyQuality() {
  const q = SET.q; GFX.set(q === 'low' ? 0 : q === 'med' ? 1 : 2);
  const dpr = Math.min(devicePixelRatio, q === 'low' ? 1 : q === 'med' ? 1.6 : 2); GFX.dpr = dpr; renderer.setPixelRatio(dpr * (GFX.scale || 1));
  if (LIGHT.sun) { const s = q === 'high' && !LITE ? 2048 : 1024, sh = LIGHT.sun.shadow; if (sh.mapSize.x !== s) { sh.mapSize.set(s, s); if (sh.map) { sh.map.dispose(); sh.map = null; } } }
  resize();
}

/* ================= static UI text ================= */
function applyLang() {
  document.documentElement.lang = LANG;
  document.querySelectorAll('[data-t]').forEach(el => { const v = tRaw(el.dataset.t); if (typeof v === 'string') el.textContent = v; });
  document.querySelectorAll('[data-t-aria]').forEach(el => el.setAttribute('aria-label', tRaw(el.dataset.tAria)));
  document.querySelectorAll('[data-t-ph]').forEach(el => { el.placeholder = tRaw(el.dataset.tPh); });
  if (document.querySelector('.logo img')) FILM.logo(LANG);
  document.querySelectorAll('[data-lang]').forEach(b => { const on = b.dataset.lang === LANG; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); });
  if (player) { renderInv(); lastWhere = ''; refreshWhere(); if (!$('#how').hidden) renderHow(); if (quests) quests.relabel(); if (!$('#mapscreen').hidden) renderBigMap(); }
}
document.querySelectorAll('[data-lang]').forEach(b => b.onclick = () => { if (LANG === b.dataset.lang) return; LANG = b.dataset.lang; applyLang(); if (player) { hideSheet(); save(); } });
function newGame() {
  moveTarget = pendingSpot = null; marker.visible = false;
  S = fresh(); F = S.f; sel = null;
  if (active === cave) enterWorld(10, 8); else player.root.position.set(10, H(10, 8), 8);
  player.root.rotation.y = Math.PI; cam.yaw = 0; cam.pitch = .18; cam.dist = 6.4;
  duo.reset(); placeGoat(); doorPivot.rotation.y = 0;
  quests.reset(); save(); renderInv(); refreshWhere(); say(null, t('introP1'), () => say(null, t('introP2'), () => say(null, t('S.enterBeach'))));
}

/* ================= post-processing & loop ================= */
function resize() {
  const w = Math.max(1, innerWidth), h = Math.max(1, innerHeight);
  renderer.setSize(w, h, false); camera.aspect = w / h; camera.fov = w < h ? 68 : 55; camera.updateProjectionMatrix(); if (post) post.size(w, h); liftFor();
}
addEventListener('resize', resize);
let frames = 0, lastSave = 0, walkSpeed = 0;
// what the camera is sharp on: the pair on title, sheet and ending, the people in a conversation, the dog while petting. Otherwise everything is sharp
function focusOn(dt, onStage) {
  const talk = TALK.k > .5 && TALK.last, want = onStage ? .85 : STATE === 'cine' ? 0 : Math.max(duo.zoom || 0, talk ? .8 : inTalk ? .55 : 0), at = onStage ? duo.stage.at : talk ? TALK.last.root.getWorldPosition(_look) : player.root.position;
  if (want > 0) ENV.focus = Math.hypot(camera.position.x - at.x, camera.position.y - at.y - 1, camera.position.z - at.z); ENV.blur += (want - ENV.blur) * (onStage ? 1 : Math.min(1, dt * 4));
  // plants, posts, roofs and cloth between the camera and the person, or the head of the one who speaks, give way (gfx/core.js)
  const p = player.root.position, n = TALK.k > .5 && TALK.last, m = n ? n.headBone ? n.headBone.getWorldPosition(_look) : n.root.getWorldPosition(_look).setY(_look.y + 1.5) : _look.set(p.x, p.y + .98, p.z);
  seeThrough(renderer, camera, STATE === 'play' && !onStage && !trip.active && active === world ? m : null, n ? .42 : .74, n ? .55 : 1.34, n ? m.y - .5 : p.y + .12);
}
// what can be heard: place, weather, fire
function hear(onStage) {
  const p = onStage ? duo.stage.at : trip.active ? boat.position : player.root.position, inCave = !onStage && active === cave, h = H(p.x, p.z), shore = Math.max(0, p.z - tab(COAST, p.x)), b = quests.things.beacon;
  AUDIO.setPlace({ cave: inCave, roof: !inCave && sheltered(p.x, p.z) ? 1 : 0, coast: Math.max(0, 1 - shore / 60) * (h > 12 ? .5 : 1), height: Math.min(1, h / 34), inland: Math.min(1, shore / 45), rain: ENV.rain, wind: Math.min(1, ENV.wind * .7 + ENV.gust * .3), storm: ENV.storm, night: ENV.night });
  AUDIO.setFire(!inCave && F.lit2 && b ? .7 * Math.max(0, 1 - b.position.distanceTo(p) / 22) ** 2 : 0);
}
let wasStage = false;
// islanders far away or outside the picture are not drawn. The ball around them is as large as their shadow is long, and who stands near is always drawn
const VIEW = new THREE.Frustum(), VM = new THREE.Matrix4(), BALL = new THREE.Sphere();
function inView(at) {
  const d = at.distanceTo(camera.position); if (d < 12) return true; if (d > (LITE ? 75 : 160)) return false;
  camera.updateMatrixWorld(); VIEW.setFromProjectionMatrix(VM.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
  BALL.center.copy(at).y += 1; BALL.radius = 2 + 1.8 / Math.max(.17, (ENV.night > .5 ? ENV.moonDir : ENV.sunDir)[1]); return VIEW.intersectsSphere(BALL);
}
function loop() {
  requestAnimationFrame(loop); if (FILM.hold) return;      // the film is still to be seen: the island is ready behind it
  const real = Math.min(.2, clock.getDelta()), dt = Math.min(.05, real), tt = clock.elapsedTime, parts = Math.ceil(real / .05), part = real / parts;      // on a slow device the pair keeps its real pace: several small steps for one picture
  const onStage = duo.stage.on, scene = onStage ? world : active;        // title, sheet and ending play on the beach, wherever the game is
  if (onStage !== wasStage) { wasStage = onStage; daylight(0); }        // the stage always lies in the golden hour: the light changes with the cut, not afterwards
  const atSea = !onStage && trip.active;      // on the crossing the boat carries the pair and holds the camera
  if (atSea) { walkSpeed = 0; if (STATE === 'sail') for (let i = 1; i <= parts; i++) trip.update(part, tt - real + part * i); }
  else { for (let i = 1; i <= parts; i++) { if (!onStage) walkSpeed = updatePlayer(part); moods.before(); duo.update(part, tt - real + part * i); if (!onStage) moods.update(part); updateCamera(part, tt - real + part * i); } trip.idle(tt); }
  updateGoat(dt, tt); if (TEST.cam) TEST.cam(camera); focusOn(dt, onStage);
  for (const n of npcs) { if (active === world && !n.root.visible) continue; n.anim(dt, 0); faceMe(n, dt); alive(n, tt, dt); const pp = player.root.position, np = n.root.getWorldPosition(new THREE.Vector3()); if (active === world && pp.distanceTo(np) < 7) { const a = Math.atan2(pp.x - np.x, pp.z - np.z) - n.root.rotation.y - (n.root.parent && n.root.parent.rotation ? n.root.parent.rotation.y : 0); n.head.rotation.y = lerp(n.head.rotation.y, Math.max(-1, Math.min(1, Math.atan2(Math.sin(a), Math.cos(a)))), .08); } else n.head.rotation.y = lerp(n.head.rotation.y, 0, .05); }
  doorPivot.rotation.y = lerp(doorPivot.rotation.y, F.door ? -1.7 : 0, .06); oarInTower.visible = F.door && !F.oar; roseBush.visible = !F.rose; lampHang.visible = !F.gotLantern; keyObj.visible = !F.gotKey && !F.free;
  for (const s of spots) if (s.obj && ['drift', 'shell'].includes(s.id)) s.obj.visible = visibleSpot(s);
  for (const a of anims) a(tt);
  if (scene === world) { sky.aim(onStage ? duo.stage.at : atSea ? boat.position : player.root.position, camera, onStage); if (STATE === 'play') meetGoat(); if (frames % 8 === 0) { cullTiles(camera.position); } for (const n of npcs) n.root.visible = inView(n.root.getWorldPosition(_look)); }
  if (signs) { const a = STATE === 'play' && active === world ? aim : null; signs.point(a && a.to, a ? a.far : 99, dt, tt); signs.touch(tt); }
  if (STATE === 'play' && !warm.has(cave) && (played += dt) > 12 && renderer.extensions.has('KHR_parallel_shader_compile')) warmUp(cave, 8000, [player.root, dog.root]);
  if (!onStage && (STATE === 'play' || STATE === 'cine')) quests.update(real, tt); if (frames % 15 === 0) hear(onStage);
  if (frames % 20 === 0) { daylight(9); if (village && village.night) village.night(lamps()); } tickAll(dt, tt); wx.apply(scene === cave ? 'cave' : 'world');
  if (!LITE || frames % 2 === 0) renderer.shadowMap.needsUpdate = true;
  if (!TEST.blind && (STATE !== 'paused' || onStage || frames % 3 === 0)) { if (STATE === 'paused') post.rest(); renderer.info.reset(); post.render(scene, camera, dt); }      // behind a menu a third of the pictures is enough: less heat, longer battery
  if (++frames % 3 === 0 && player) { updateLabels(); if (STATE === 'play') { refreshWhere(); updateHUD(tt); } }
  if (frames % 10 === 0 && mapBase && STATE === 'play') drawMarks(mapC, mg, mapBase, 1);
  if (STATE === 'play' && tt - lastSave > 4) { lastSave = tt; save(); }
}

/* ================= boot ================= */
// what the crossing may see and use
const tripHost = () => ({
  $, t, tRaw, world, camera, renderer, SEA, ENV, LITE, MOBILE, CALM, keys, joy, props, fx: () => fx, sky, wx, land: () => land, cam, boat, tomeu: () => tomeu, player: () => player, dog: () => dog, duo,
  say: (who, line) => VOICE.speak(who, line), hush: () => VOICE.stop(), sound: k => AUDIO.sail(k), play: (...a) => AUDIO.play(...a), buzz, poser, sensitivity: () => SET.sens
});
// what duo.js may see and use
const host = {
  GLB, TX, world, cave, camera, cam, spots, npcs, canvasTex, t, tRaw, H, distPath, walkable, groundY, overEdge, objective, sideQuest, hideSheet, resize, snapCamera, has, pages: pageObjs, place: placeKey,
  standIn: { hero: () => makeHuman(HERO), dog: makeDog }, sun: () => LIGHT.sun, pair: () => { const p = duo && duo.stage.on && duo.stage.pair; return p ? [p.you, p.pal] : [player, dog]; }, sheetOpen: () => !sheetEl.hidden, focus: () => canvas.focus(),
  stop() { moveTarget = pendingSpot = null; marker.visible = false; }, go(x, z) { moveTarget = new THREE.Vector3(x, 0, z); }, get going() { return moveTarget; }, renamed() { hideSheet(); applyLang(); },
  scent: p => quests && quests.scent(p), goal: () => quests ? quests.goal() : objective(), onFetch: () => quests.onFetch(), onWood: (x, z) => { const d = onDeck(x, z); return !!d && d.sound !== 'stone'; }, pushOut: (p, r) => active === world && pushOut(p, r), way: (a, b, near) => { if (active !== world) return null; const from = new THREE.Vector3(a.x, 0, a.z); pushOut(from, .37); return findWay(from, b, near, standAt, slope); },      // for the dog, who comes closer to walls than the player
  get F() { return F; }, get player() { return player; }, get dog() { return dog; }, get active() { return active; }, get state() { return STATE; }, get busy() { return busy || !!park && park.busy; }, get speed() { return walkSpeed; },
  get feet() { return park && park.busy ? park.below : player.root.position; }, landed() { if (park) park.reset(); }      // where the dog looks for the player: on the ground below while they climb
};
// what parkour.js may see and use
const parkHost = () => ({
  heaps: HEAPS, walkable, groundY, edgeAt, overEdge, get player() { return player; }, get world() { return active === world; }, dog: () => dog.root.position, speed: () => pace, pace: v => { pace = Math.min(v, PACE.sprint); }, walk: v => { park.v = v; },
  held: () => busy || duo.close, sea: (x, z) => SEA.heightAt(x, z), buzz, sound: k => AUDIO.move(k), touch: (x, z, power, wet) => { if (fx && fx.comeDown) fx.comeDown(x, z, power, wet); }, straw: h => { h.hit(); buzz(20); },
  hurt: () => duo.whisper(t('U.ouch')), cheer: () => { AUDIO.play('win', .7); toast(t('U.leapT'), t('U.leapB')); }
});
// builds the shaders of a scene before it is shown, so nothing stutters when the weather turns or the cave opens. World: while the loading picture is up. Cave: quietly in the background
const warm = new Map(); let played = 0;
// what quests.js may see and use
const questHost = () => ({
  t, tRaw, $, AUDIO, buzz, PAGEKEYS, pages: pageObjs, nPages, has, add, drop, objective, sideQuest, spot, spots, spotPos: SP, placeAt, say, custom, hideSheet, toast, openScreen, discover, save, setState, resize, snapCamera, canvasTex, cap, world, camera, finds, fire: fire.fire, sparkle: fire.sparkle, celebrate: fire.celebrate, necklace,
  S: () => S, F: () => F, player: () => player, active: () => active, state: () => STATE, sheetOpen: () => !sheetEl.hidden, talking: () => inTalk, hush: () => duo.hush(), calm: () => CALM.matches, npc: { tomeu: () => tomeu, pepa: () => pepa, bruno: () => bruno }
});
// the necklace of cowries hangs on the chest of the player
let shells = null;
function necklace(on) {
  const neck = on && !shells && player.root.getObjectByName('neck_01');
  if (neck) {      // it hangs on the neck bone; its place comes from the figure as it stands now
    shells = new THREE.Group(); const o = finds.necklace(), turn = player.root.getWorldQuaternion(new THREE.Quaternion()), size = neck.getWorldScale(new THREE.Vector3()), at = neck.getWorldPosition(new THREE.Vector3()).add(new THREE.Vector3(0, -.015, .012).applyQuaternion(turn));
    shells.add(o); neck.add(shells); shells.position.copy(neck.worldToLocal(at)); shells.quaternion.copy(neck.getWorldQuaternion(new THREE.Quaternion()).invert()).multiply(turn).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(.5, 0, 0))); shells.scale.set(1.3 / size.x, 1.3 / size.y, 1.3 / size.z);
  }
  if (shells) shells.visible = on;
}
function warmUp(scene, wait, guests = []) {      // guests: things that will stand in this scene later on
  if (!warm.has(scene)) warm.set(scene, (async () => {
    const into = post && post.state && post.state.half && GFX.level > 0 ? new THREE.WebGLRenderTarget(4, 4) : null;      // shaders differ between drawing to the screen and into the picture of post.js
    try {
      renderer.setRenderTarget(into);
      if (renderer.extensions.has('KHR_parallel_shader_compile')) { const jobs = [renderer.compileAsync(scene, camera), ...guests.map(o => renderer.compileAsync(o, camera, scene))]; renderer.setRenderTarget(null); await Promise.race([Promise.all(jobs), new Promise(r => setTimeout(r, wait))]); }
      else renderer.compile(scene, camera);
    } catch (e) { /* then they are built at first use */ }
    renderer.setRenderTarget(null); if (into) into.dispose();
  })());
  return warm.get(scene);
}
canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); if (trip && trip.active) { trip.stop(); STATE = 'play'; } if (STATE !== 'title') { S.back = Date.now(); save(); } });
canvas.addEventListener('webglcontextrestored', () => setTimeout(() => location.reload(), 50));
// textures go to the graphics chip one after the other while the film runs; all at once, with the first picture, they would stop it for a moment
async function upload() {
  const all = new Set(), take = x => { if (x && x.isTexture && !x.isRenderTargetTexture && x.version > 0 && x.image && x.image.complete !== false) all.add(x); };
  world.traverse(o => { if (o.visible) for (const m of [].concat(o.material || [])) { for (const k in m) take(m[k]); for (const k in m.uniforms || {}) take(m.uniforms[k].value); } });
  let t0 = performance.now(); for (const x of all) { try { renderer.initTexture(x); } catch (e) { /* then with the first picture */ } if (performance.now() - t0 > 5) { await new Promise(r => setTimeout(r, 14)); t0 = performance.now(); } if (!FILM.on) return; }
}
// where the sun of the title picture stands on the screen
function sunSpot() { const v = new THREE.Vector3(...ENV.sunDir).multiplyScalar(5000).add(camera.position).project(camera); return v.z < 1 && Math.abs(v.x) < 1.3 && Math.abs(v.y) < 1.3 ? [(v.x + 1) / 2 * innerWidth, (1 - v.y) / 2 * innerHeight] : null; }
// the choice made with the sound button of the film counts for the game too; the guitar waits until the last note of the film has faded
function keepSound(wait) { SET.intro = 1; if (FILM.chosen !== undefined) { SET.sound = FILM.chosen; } heard(); if (window.INTRO.ctx && window.INTRO.ctx.state === 'running') AUDIO.unlock(wait); }
async function boot() {
  applyLang();
  setLoad(8, t('loading')); await tick(); await FILM.begin();
  makeTextures(); setLoad(15); await tick();
  const [lost] = await Promise.all([loadAssets(p => setLoad(15 + p * 25)), loadCats(), loadScans(), loadVedra()]); document.documentElement.dataset.figures = lost.length ? 'lost ' + lost.join(' ') : 'ok'; if (lost.length && window.figuresLost && !TEST.has('standins')) await window.figuresLost(); setLoad(40); await tick();
  levelVillage(); flattenPlaces(); putPart('sky', SkyFile); putPart('weather', WeatherFile); putPart('land', LandFile); setLoad(45); await tick();
  putPart('sea', SeaFile);
  spot({ id: 'vedra', label: 'vedra', obj: vedraMesh, far: true, pos: new THREE.Vector3(-30, 0, -485), look: () => t('S.vedraLook'), take: () => t('S.vedraTake') }); setLoad(55); await tick();
  duo = createDuo(host); spawnPlayer(); park = createParkour(parkHost()); buildPlaces(); buildWalls(); setLoad(62); await tick(); putPart('village', VillageFile); putPart('pools', PoolsFile); setLoad(65); await tick();
  finds = buildFinds({ boat: () => props.boat() }); fire = buildFire({ world, fx: { bit: (...a) => fx && fx.bit(...a) }, calm: () => CALM.matches }); quests = initQuests(questHost()); quests.build(); buildCats({ world, camera, spot, groundY, lamp: lamps, S: () => S, t, duo: () => duo, AUDIO, buzz, toast, xp: n => quests.xp(n), save }); setLoad(70); await tick();
  { const lost = findTops(); if (lost.length) console.warn('no wall for these tops:', JSON.stringify(lost)); } strawHeap(world);
  putPart('flora', FloraFile); setLoad(85); await tick();
  buildCave(); putPart('fx', FxFile); trip = createTrip(tripHost()); mapBase = paintMap(mapC); mirrored(boat); sortLayers(world);
  moods = createMoods({ host, wx, duo, t, drops: fx && fx.shake, mayTalk: () => STATE === 'play' && !quests.racing && !busy && !host.sheetOpen() && !duo.stage.on });
  if (!TEST.has('wx')) { if (!['auto', ...WeatherFile.WEATHERS].includes(SET.wx)) SET.wx = 'auto'; if (SET.wx !== 'auto') wx.choose(SET.wx, 0); }
  daylight(0); putPart('post', PostFile); applyQuality(); resize(); cullTiles(camera.position); setLoad(100);
  S.disc = S.disc || { beach: 1 };
  if (S.scene !== 'cave') { if (!walkable(...S.p)) S.p = fresh().p; if (S.p[0] > -222 && S.p[0] < -88 && S.p[1] < -8 && H(...S.p) < 7) S.p = PLACES.tower.slice(0, 2);      // fell down the cliff in an older version: goes on at the top
    const q = { x: S.p[0], z: S.p[1] }; pushOut(q, .37); const out = openPlace(q.x, q.z, standAt, slope) || q; S.p = [out.x, out.z];      // a house may stand today where somebody saved yesterday
    player.root.position.set(S.p[0], groundY(...S.p), S.p[1]); cam.yaw = S.yaw; player.root.rotation.y = S.yaw + Math.PI; }
  duo.reset(); if (wx.onStrike) wx.onStrike((metres, power) => AUDIO.thunder(metres, power));
  quests.bind(); quests.reset(); renderInv(); refreshWhere(); applyLang();
  if (location.hash === '#preview') { const atS = new URLSearchParams(location.search).get('at'); const [px, pz, yw] = (atS || '').split(',').map(Number); startGame(false); hideSheet(); if (atS && !isNaN(px) && !isNaN(pz)) { player.root.position.set(px, H(px, pz), pz); cam.yaw = yw || 0; duo.reset(); snapCamera(); }
    const qs = new URLSearchParams(location.search); if (qs.get('key')) keys[qs.get('key')] = true; if (qs.get('run')) runHeld = true;   // preview-only autopilot for checks
    const lk = new URLSearchParams(location.search).get('look');
    if (lk) { const T = { tomeu, pepa, bruno, dog }[lk];
      if (lk === 'hero') { cam.yaw = player.root.rotation.y; cam.dist = 3.2; cam.pitch = .12; }
      else if (T) { T.root.updateMatrixWorld(true); const wp = T.root.getWorldPosition(new THREE.Vector3()); const fw = new THREE.Vector3(0, 0, 1).applyQuaternion(T.root.getWorldQuaternion(new THREE.Quaternion())); fw.y = 0; fw.normalize();
        const sd = new THREE.Vector3(fw.z, 0, -fw.x); const pp = lk === 'dog' ? wp.clone().addScaledVector(sd, 1.4).addScaledVector(fw, -.3) : wp.clone().addScaledVector(fw, 2.6).addScaledVector(sd, 1.1);
        player.root.position.set(pp.x, groundY(pp.x, pp.z), pp.z); player.root.rotation.y = Math.atan2(-fw.x, -fw.z);
        cam.yaw = Math.atan2(fw.x, fw.z) + (lk === 'dog' ? -.9 : .25); cam.dist = lk === 'dog' ? 2.6 : 3.4; cam.pitch = lk === 'dog' ? .3 : .14; } } }
  else if (hadSave && Date.now() - S.back < 6e5) { delete S.back; startGame(false); }
  else showTitle();
  wasStage = duo.stage.on; daylight(0); wx.apply('world'); sky.bake();      // first the reflections of the sky, then the shaders: without them the first picture had to build many of them a second time
  await warmUp(world, 8000);
  // the film still covers everything: the first pictures are drawn behind it once it stands in its calm loop, then it gives way in the light of its own sun
  const loaded = window.loadDone || (() => { });      // index.html: takes back what it has said about slow loading
  if (FILM.on && STATE === 'title') { await upload(); loaded(); await FILM.ready(); loop(); const wait = await FILM.change({ frames: () => frames, arrive: still => { if (!still) duo.stage.arrive(); $('#loader').classList.add('done'); }, sun: sunSpot, lang: () => LANG }); keepSound(wait); }
  else { loaded(); FILM.quit(); $('#loader').classList.add('done'); loop(); FILM.logo(LANG); }
  // when a new version is published while the page is open, it goes on where it was
  const hot = window.claude && window.claude.hot, back = d => { if (d && d.playing && hadSave && !started) startGame(false); };
  if (hot) { if (hot.snapshot) hot.snapshot(() => { save(); return { playing: STATE !== 'title' }; }); hot.ready ? hot.ready(back) : back(hot.data); }
}
boot().catch(e => { console.error(e); if (window.loadFailed) window.loadFailed(); });
