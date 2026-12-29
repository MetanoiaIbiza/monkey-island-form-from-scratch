// helpers for the tests of the game code (g_*.js). The hook below is added to main.js inside the test browser only
const { launch, ROOT, outDir } = require('../common.js'), fs = require('fs');
exports.ROOT = ROOT; exports.outDir = outDir; const T0 = Date.now(), GAME = process.env.GAME || 'http://localhost:8105'; exports.GAME = GAME;
// nothing runs for ever: after LIMIT seconds (90) every script stops and says so
const LIMIT = +(process.env.LIMIT || 90); let phase = 'loading the game'; exports.phase = s => { phase = s; };
setTimeout(() => { console.log(((Date.now() - T0) / 1000).toFixed(1).padStart(5) + 's', `FAILED not finished after ${LIMIT} s, last step: ${phase}`); process.exit(1); }, LIMIT * 1000 - 1500).unref(); exports.log = (...a) => { if (!/^ *(FAIL|BROWSER|NOT RUN)/.test(String(a[0]))) phase = a.join(' ').slice(0, 160); console.log(((Date.now() - T0) / 1000).toFixed(1).padStart(5) + 's', ...a); };
const HOOK = `
;window.__g = { THREE, world, cave, renderer, camera, spots, H, cam, SET, CAVE, clock, GLB, host, keys, joy, PLACES, ptrs: () => ptrs, stack, pickables, pickAt: (x, y) => pick({ clientX: x, clientY: y }), get moveTarget() { return moveTarget; }, get pendingSpot() { return pendingSpot; },
 get park() { return park; }, goTo(x, z) { moveTarget = new THREE.Vector3(x, 0, z); pendingSpot = null; }, get moving() { return !!moveTarget; }, openPlace, standAt, slope,  HEAPS, get SOLIDS() { return window.__solids || []; }, get duo() { return duo; }, get quests() { return quests; }, get fire() { return fire; }, get wx() { return wx; }, AUDIO, TALK, get tomeu() { return tomeu; }, get pepa() { return pepa; }, get bruno() { return bruno; }, get S() { return S; }, get F() { return F; }, get player() { return player; }, get dog() { return dog; }, get goat() { return goat; }, get active() { return active; }, get sunLight() { return LIGHT.sun; }, get goatWay() { return goatWay; },
 get STATE() { return STATE; }, get busy() { return busy; }, get sel() { return sel; }, get prompt() { return promptSpot && promptSpot.id; }, get moveTarget() { return moveTarget; }, get composer() { return composer; }, get frames() { return frames; }, get LANG() { return LANG; }, get lastSave() { return lastSave; },
 get trip() { return trip; }, get VOICE() { return VOICE; }, get village() { return village; }, get moods() { return moods; }, get boat() { return boat; }, get keeper() { return keeper; }, get tomeuCave() { return tomeuCave; }, get stage() { return duo.stage; }, ENV, SEA, GFX, storyTime, hourNow, daylight, depart, arriveCave, nearWater, hitWalls, get lift() { return lift; }, get hadSave() { return hadSave; }, resume, openPause, showTitle, visibleSpot, pushOut, inSolid, onDeck, get standAt() { return standAt; }, get slope() { return slope; }, get openPlace() { return openPlace; },
 load(o) { S = tidy(o); F = S.f; renderInv(); }, press, fishing, TXT,
 t, tRaw, has, add, drop, save, hint, objective, sideQuest, walkable, groundY, edgeAt: typeof edgeAt === "undefined" ? () => false : edgeAt, say, dialog, openScreen, backScreen, startGame, showEnd, enterCave, travel, hideSheet, applyLang, applyQuality, tapSpot, arrive, clickAt, placeKey, snapCamera, tidy, fresh, resize,
 put(x, z, yaw) { const q = player.root.position; q.set(x, groundY(x, z), z); if (yaw != null) { cam.yaw = yaw; player.root.rotation.y = yaw + Math.PI; } duo.reset(); snapCamera(); } };
`;
// o: lang, w, h, touch, draw (false = logic only, about 15 times faster than real time), save, profile, hash, models { hero, dog }, storage 'off' | 'full', calm, dpr, extra
exports.open = async (o = {}) => {
  const { lang = 'en', w = 390, h = 844, touch = true, draw = false, save, profile, models = {}, storage, calm = false, dpr = 1, extra = '', patch, settings } = o;
  const { b, c, p, errs } = await launch({ viewport: { width: w, height: h }, isMobile: touch, hasTouch: touch, deviceScaleFactor: dpr, locale: lang === 'es' ? 'es-ES' : 'en-US', reducedMotion: calm ? 'reduce' : 'no-preference' });
  await c.addInitScript(({ draw, save, profile, storage, settings }) => {
    if (storage) { const no = () => { throw new DOMException('denied', 'SecurityError'); }; if (storage === 'off') Object.defineProperty(window, 'localStorage', { get: no }); else Storage.prototype.setItem = no; }
    else if (!sessionStorage.getItem('g_once')) { sessionStorage.setItem('g_once', 1); if (save) localStorage.setItem('esvedra-3d-v1', typeof save === 'string' ? save : JSON.stringify(save)); if (settings) localStorage.setItem('esvedra-settings', typeof settings === 'string' ? settings : JSON.stringify(settings)); if (profile) localStorage.setItem('esvedra-duo', typeof profile === 'string' ? profile : JSON.stringify(profile)); }
    for (const n of ['alert', 'confirm', 'prompt']) window[n] = () => { throw new Error(n + ' must not be used'); };
    window.__clicks = 0; addEventListener('click', () => { window.__clicks++; }, true);
    if (!draw) window.requestAnimationFrame = f => setTimeout(() => f(performance.now()), 0);
  }, { draw, save, profile, storage, settings });
  await p.route('**/gfx/solid.js*', async r => { const x = await r.fetch(); r.fulfill({ response: x, body: await x.text() + '\n;if (typeof window !== "undefined") window.__solids = SOLIDS;' }); });
  await p.route('**/main.js*', async r => { const x = await r.fetch(); let s = await x.text(); if (!draw) s = s.replace('await warmUp(world, 8000);', '').replace(/warmUp\(cave, 8000, \[player\.root, dog\.root\]\);/, ';'); if (patch) s = patch(s);   /* tests without drawing do not need the shaders warmed up */ r.fulfill({ response: x, body: s + HOOK + (draw ? '' : ';renderer.render = (s, c) => { if (s && s.isScene) s.updateMatrixWorld(); if (c && c.isCamera && !c.parent) c.updateMatrixWorld(); }; clock.getDelta = function () { this.elapsedTime += .05; return .05; };') + extra, headers: { ...x.headers(), 'content-type': 'text/javascript' } }); });
  for (const [n, f] of Object.entries(models)) await p.route(`**/assets/${n}.gltf.json`, r => f ? r.fulfill({ status: 200, contentType: 'application/json', body: fs.readFileSync(f) }) : r.fulfill({ status: 404, body: '' }));
  if (Object.keys(models).length) await p.route('**/assets/*.webp', r => { const n = new URL(r.request().url()).pathname.split('/').pop(); for (const d of [...Object.values(models).filter(Boolean).map(f => require('path').dirname(f)), `${ROOT}/game/assets`]) if (fs.existsSync(`${d}/${n}`)) return r.fulfill({ status: 200, contentType: 'image/webp', body: fs.readFileSync(`${d}/${n}`) }); r.continue(); });
  p.on('dialog', d => { errs.push('DIALOG ' + d.message()); d.dismiss(); });
  await p.goto(GAME + '/index.html?' + Date.now() + (o.query || '') + (o.hash || ''));
  let note = null; if (Object.values(models).some(f => !f)) {      // files of figures are missing: the loading picture must say so and let the player choose
    note = await p.waitForFunction(() => { const b = [...document.querySelectorAll('#loader button')]; return b.length === 2 && { text: document.querySelector('#lmsg').textContent, buttons: b.map(x => x.textContent), seen: b.every(x => { const r = x.getBoundingClientRect(); return r.width > 60 && r.height > 30 && r.top >= 0 && r.bottom <= innerHeight; }), lost: document.documentElement.dataset.figures }; }, null, { timeout: 60000, polling: 100 }).then(h => h.jsonValue(), () => null);
    if (note) await (touch ? p.tap('#loader button:nth-of-type(2)') : p.click('#loader button:nth-of-type(2)')); }
  await p.waitForFunction(() => window.__g && document.querySelector('#loader').classList.contains('done'), null, { timeout: 240000, polling: 200 });
  if (!Object.keys(models).length) { const f = await p.evaluate(() => document.documentElement.dataset.figures); if (f !== 'ok') errs.push('FIGURES ' + f); }
  const bad = () => [...new Set(errs)].filter(e => !/GPU stall|swiftshader|GL Driver|software WebGL|fonts\.g|Automatic fallback|both allow-scripts and allow-same-origin/i.test(e) && (draw || !/crossing: rock near by/.test(e)));      // without drawing there are no pixels to read back: expected
  return { b, c, p, errs, bad, note, close: () => b.close() };
};
// small test book
exports.book = name => { let ok = 0; const fails = [], skipped = []; return {
  is(cond, text, info) { if (cond) ok++; else { fails.push(text); exports.log('  FAIL', text, info === undefined ? '' : JSON.stringify(info).slice(0, 600)); } return cond; }, skip(text) { skipped.push(text); exports.log('  NOT RUN', text); },
  end(errs = []) { for (const e of errs) { fails.push('browser: ' + e); exports.log('  BROWSER', e); } exports.log(`${fails.length ? 'FAILED' : 'PASSED'} ${name}: ${ok} ok, ${fails.length} failed, ${skipped.length} not run`); process.exitCode = fails.length ? 1 : 0; } }; };
