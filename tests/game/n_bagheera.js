// node n_bagheera.js [sheet ...]   Bagheera alone on a floor in the light of the game: contact sheets of every gait and action into tests/out/bagheera, and with no name the checks:
// paws that stand do not slide, none sinks into the ground, triangles and draw calls, no model file no cat.
// Needs a running server of the folder game (PORT, default 8080). Sheets: walk trot run turn slope sit lie groom stretch pounce pet jump climb look drink stand light face
const { launch, outDir } = require('../common.js'), fs = require('fs'), path = require('path'), PORT = process.env.PORT || (process.env.GAME || '').split(':')[2] || 8080, names = process.argv.slice(2);
const page = () => `<!doctype html><meta charset="utf-8"><style>body{margin:0;background:#222}canvas{display:block}</style><canvas id="c"></canvas><script type="module">
import * as THREE from './lib/three.js'; import { GFX, ENV, LIGHT, tickAll } from './gfx/core.js'; import { buildSky } from './gfx/sky.js'; import { buildWeather } from './gfx/weather.js'; import * as BAG from './gfx/bagheera.js';
const cv = document.querySelector('#c'), R = new THREE.WebGLRenderer({ canvas: cv, antialias: true, preserveDrawingBuffer: true }); R.toneMapping = THREE.CustomToneMapping; R.outputColorSpace = THREE.SRGBColorSpace; R.shadowMap.enabled = true; R.shadowMap.autoUpdate = false; R.shadowMap.type = THREE.PCFSoftShadowMap; R.autoClear = false; R.info.autoReset = false;
const world = new THREE.Scene(), cam = new THREE.PerspectiveCamera(30, 1, .05, 5000); cam.layers.enable(1); GFX.set(2); const sky = buildSky({ renderer: R, world }), wx = buildWeather({ world, camera: cam, renderer: R });
let slope = 0; const floor = new THREE.Mesh(new THREE.PlaneGeometry(400, 400, 2, 2).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: '#b39a74', roughness: .95 })); floor.receiveShadow = true; world.add(floor);
const marks = new THREE.GridHelper(400, 2000, '#8f7a58', '#a18a66'); marks.position.y = .001; world.add(marks); const wall = new THREE.Mesh(new THREE.BoxGeometry(6, 6, .4), new THREE.MeshStandardMaterial({ color: '#a89c86', roughness: .9 })); wall.visible = false; wall.receiveShadow = true; world.add(wall);
const ground = (x, z) => slope * z; await BAG.loadBagheera(); const cat = BAG.makeBagheera({ camera: cam, lamp: () => window.LAMP || 0, ground }); world.add(cat.root); let tt = 0, light = '';
const seen = {};
window.T = { cat, cam, R, world, GFX, ENV, THREE, BAG, get tt() { return tt; },
  light(l) { if (l === light) return; light = l; const [w, h] = { gold: ['clear', .68], noon: ['clear', 0], dusk: ['clear', .84], night: ['clear', 1], grey: ['mist', .3], rain: ['rain', .4] }[l] || ['clear', .68]; wx.choose(w, 0); wx.daylight(h, 0); wx.apply('world'); for (let i = 0; i < 3; i++) tickAll(.05, tt); wx.apply('world'); sky.bake(); },
  slope(s) { slope = s; floor.rotation.x = marks.rotation.x = -Math.atan(s); }, wall(on, z) { wall.visible = on; wall.position.set(0, 2.9, z + .2); },
  step(dt) { tt += dt; if (T.drive) T.drive(dt, tt); cat.update(dt, tt); tickAll(dt, tt); }, run(sec, dt = 1 / 60) { for (let k = 0; k < Math.round(sec / dt); k++) T.step(dt); },
  size(w, h, cols, rows) { R.setPixelRatio(1); R.setSize(w * cols, h * rows, false); cv.style.width = w * cols + 'px'; T.w = w; T.h = h; T.cols = cols; T.rows = rows; R.setScissorTest(false); R.clear(); },
  // view: [direction to the side in degrees (0 from the front, 90 from the left of the cat), height, distance, height of the point looked at]
  shot(i, [side, up, dist, aim = .17, fov = 24], label) {
    const c = i % T.cols, r = Math.floor(i / T.cols), p = cat.root.position, a = cat.root.rotation.y + side * Math.PI / 180, y = p.y; cam.fov = fov; cam.aspect = T.w / T.h; cam.position.set(p.x + Math.sin(a) * dist, y + up, p.z + Math.cos(a) * dist); if (aim === 'head') { const h = cat.head(new THREE.Vector3()); cam.position.set(h.x + Math.sin(a) * dist, h.y + up, h.z + Math.cos(a) * dist); cam.lookAt(h); } else cam.lookAt(p.x, y + aim, p.z); cam.updateProjectionMatrix(); cam.updateMatrixWorld(); cat.far = dist;
    cat.update(1e-5, tt); wx.apply('world'); sky.aim(p, cam); R.setViewport(c * T.w, (T.rows - 1 - r) * T.h, T.w, T.h); R.setScissor(c * T.w, (T.rows - 1 - r) * T.h, T.w, T.h); R.setScissorTest(true); R.shadowMap.needsUpdate = true; R.info.reset(); R.clear(); R.render(world, cam);
  },
  reset(o = {}) { cat.root.position.set(0, 0, 0); cat.root.rotation.set(0, o.yaw || 0, 0); cat.act = 'free'; cat.v = 0; cat.air = 0; cat.lookAt = null; cat.wet = o.wet || 0; cat.reset(); T.drive = null; T.slope(o.slope || 0); T.wall(!!o.wall, o.wall || 0); T.light(o.light || 'gold'); },
  go(v, w = 0) { T.drive = dt => { cat.v = v; const q = cat.root; q.rotation.y += w * dt; q.position.x += Math.sin(q.rotation.y) * v * dt; q.position.z += Math.cos(q.rotation.y) * v * dt; q.position.y = ground(q.position.x, q.position.z); }; }
}; window.READY = true;
</script>`;
const SIDE = [90, .22, 1.95, .17], QUART = [38, .46, 1.95, .16], FRONT = [6, .26, 1.95, .17], BACK = [146, .5, 1.95, .16], TOP = [90, 2.1, .5, .1], NEAR = [24, .32, .95, .24], CLOSE = [28, .33, .62, .29];
// n pictures, sec apart, after a run-up; every view one row (or more)
const row = (o, setup, views, n, sec, before = 1.2) => ({ o, setup, views, n, sec, before });
const SHEETS = {
  walk: row({}, 'T.go(.75)', [SIDE, QUART, FRONT], 8, 1 / 1.775 / 8), trot: row({}, 'T.go(2.3)', [SIDE, QUART, FRONT], 6, 1 / 3.095 / 6), run: row({}, 'T.go(7)', [SIDE, QUART, BACK], 8, 1 / 4.146 / 8), canter: row({}, 'T.go(3.8)', [SIDE, QUART], 8, 1 / 3.602 / 8),
  turn: row({}, 'T.go(0, 2.2)', [SIDE, QUART], 8, .15, .4), curve: row({}, 'T.go(.9, 1.5)', [QUART, TOP], 8, .1), slope: row({ slope: .35 }, 'T.go(.8)', [SIDE, QUART], 8, .08), down: row({ slope: -.35 }, 'T.go(.8)', [SIDE, QUART], 8, .08),
  stand: row({}, 'T.drive = null', [SIDE, QUART, FRONT, BACK], 4, 1.1, .5), start: row({}, 'T.go(.75)', [SIDE], 12, .09, .01), stop: row({}, 'T.go(2.2); T.run(1); T.go(0)', [SIDE], 12, .07, .01),
  ...Object.fromEntries(Object.entries({ sit: [.12, 6], lie: [.14, 6], groom: [.42, 16], stretch: [.38, 12], pounce: [.16, 14], pet: [.32, 8], look: [.3, 6], drink: [.16, 8] }).map(([a, [sec, n]]) => [a, row({}, `T.run(.6); T.cat.act = '${a}'`, a === 'groom' || a === 'stretch' || a === 'pounce' ? [SIDE, QUART] : [SIDE, QUART, FRONT], n, sec, .02)])),
  sitting: row({}, `T.cat.act = 'sit'; T.run(1.5)`, [SIDE, QUART, FRONT, BACK], 3, 1.3), lying: row({}, `T.cat.act = 'lie'; T.run(3)`, [SIDE, QUART, FRONT, BACK], 3, 5.2),
  up: row({}, `T.run(.3); T.cat.act = 'free'; T.cat.act = 'sit'; T.run(1.5); T.cat.act = 'free'`, [SIDE, QUART], 8, .08, .01),
  jump: row({}, `let a = 0, z = 0; T.cat.act = 'pounce'; T.run(.5); T.drive = dt => { a = Math.min(1.6, a + dt / .62); const k = Math.min(1, a), q = T.cat.root; T.cat.act = a < 1 ? 'jump' : 'free'; T.cat.air = k; q.position.z = k * 1.5; q.position.y = 4 * .55 * k * (1 - k); };`, [SIDE, QUART], 12, .062, .01),
  climb: row({ wall: .105 }, `T.cat.act = 'climb'; T.drive = dt => { T.cat.root.position.y += .8 * dt; if (T.cat.root.position.y > 2.2) T.cat.root.position.y -= 2; T.cat.v = .8; }`, [[90, .5, 1.95, .25], [150, .6, 1.95, .25]], 8, .05, .8)
};
(async () => {
  const { b, p, errs } = await launch({ viewport: { width: 1600, height: 900 }, isMobile: false, hasTouch: false }); await p.route('**/bagheera_test.html*', r => r.fulfill({ contentType: 'text/html', body: page() })); const out = outDir('bagheera'), t0 = Date.now(), say = (...a) => console.log(((Date.now() - t0) / 1000).toFixed(1), ...a);
  await p.goto(`http://localhost:${PORT}/bagheera_test.html?q=high`); const ok = await p.waitForFunction(() => window.READY, null, { timeout: 60000 }).then(() => true, () => false); if (!ok) { console.log('FAILED the page did not start', errs); await b.close(); process.exit(1); }
  const save = async name => { const d = await p.evaluate(() => document.querySelector('#c').toDataURL('image/jpeg', .9)); fs.writeFileSync(path.join(out, name + '.jpg'), Buffer.from(d.split(',')[1], 'base64')); say(name); };
  const [W, H] = (process.env.CELL || '320x230').split('x').map(Number);
  for (const name of names) {
    const s = SHEETS[name]; if (s) { const cols = Math.min(s.n, 8), per = Math.ceil(s.n / cols); await p.evaluate(([s, W, H, cols, per]) => { T.reset(s.o); T.size(W, H, cols, per * s.views.length); new Function(s.setup)(); T.run(s.before); for (let i = 0; i < s.n; i++) { if (i) { const m = Math.max(1, Math.round(s.sec * 60)); for (let k = 0; k < m; k++) T.step(s.sec / m); } s.views.forEach((v, r) => T.shot((Math.floor(i / cols) * s.views.length + r) * cols + i % cols, v)); } }, [s, W, H, cols, per]); await save(name); }
    else if (name === 'light') { await p.evaluate(([V, F]) => { T.size(480, 340, 4, 3); let i = 0; for (const [l, yaw, wet, act] of [['gold', 0, 0, 'free'], ['gold', 2.6, 0, 'free'], ['noon', .6, 0, 'free'], ['noon', 3.4, 0, 'sit'], ['dusk', 0, 0, 'free'], ['grey', 0, 0, 'sit'], ['rain', .5, 1, 'free'], ['night', 0, 0, 'free'], ['night', 3, 0, 'sit'], ['gold', 1.2, 0, 'sit'], ['noon', .6, 0, 'lie'], ['gold', 4.4, 0, 'free']]) { T.reset({ light: l, yaw, wet }); T.cat.act = act; T.run(1.4); T.shot(i++, V); } }, [QUART.map((x, i) => i === 2 ? 1.6 : x)]); await save(name); }
    else if (name === 'face') { await p.evaluate(V => { T.size(480, 420, 4, 2); let i = 0; for (const [l, yaw, act] of [['gold', 0, 'free'], ['gold', 2.4, 'free'], ['noon', .5, 'sit'], ['night', 0, 'sit']]) for (const v of V) { T.reset({ light: l, yaw }); T.cat.act = act; T.run(1.5); T.shot(i++, [v[0], v[1], .60, 'head', 22]); } }, [[30, .04], [4, .02]]); await save(name); }
    else console.log('no such sheet', name);
  }
  if (!names.length) {
    let bad = 0; const is = (x, what, more) => { if (!x) bad++; console.log(x ? 'ok     ' : 'FAILED ', what, more === undefined ? '' : JSON.stringify(more)); };
    // name, what it does, seconds, how many seconds of run-up are not measured, how far a standing paw may slide in one picture (mm; at full gallop the leg is shorter than the ground it has to follow)
    const GAITS = [['walk .5', 'T.go(.5)', 3, 1, 2], ['walk .8', 'T.go(.8)', 3, 1, 4], ['trot 2.2', 'T.go(2.2)', 2, 1, 3], ['trot 3', 'T.go(3)', 2, 1, 3], ['run 5', 'T.go(5)', 2, 1, 20], ['run 9.6', 'T.go(9.6)', 2, 1, 40], ['curve', 'T.go(.8,1)', 3, 1, 3], ['on the spot', 'T.go(0,2)', 3, .5, 2], ['uphill', 'T.slope(.35);T.go(.8)', 3, 1, 4], ['downhill', 'T.slope(-.35);T.go(.8)', 3, 1, 4]];
    for (const [name, code, sec, warm, slide] of [...GAITS, ...['sit', 'lie', 'groom', 'stretch', 'pet', 'look', 'drink', 'pounce'].map(a => [a, `T.run(.5);T.cat.act='${a}'`, a === 'lie' ? 10 : 7, 0, 1])]) {
      const r = await p.evaluate(([code, sec, warm]) => {
        T.reset(); new Function(code)(); const c = T.cat, P = ['pawL', 'pawR', 'toeL', 'toeR'].map(n => c.bones.find(b => b.name === 'bag_' + n)), v = new T.THREE.Vector3(), last = P.map(() => null), s = { slide: 0, sink: 0, gap: 0, jump: 0, bad: 0 }, old = {}; T.run(warm);
        for (let i = 0; i < sec * 60; i++) { T.step(1 / 60); c.root.updateMatrixWorld(true); c.bones.forEach((b, k) => { const e = b.matrixWorld.elements; if (!e.every(Number.isFinite)) s.bad++; if (old[k] && i > 1) { const a = 2 * Math.acos(Math.min(1, Math.abs(old[k].dot(b.quaternion)))); if (a > s.jump) { s.jump = a; s.who = b.name + ' ' + (i / 60).toFixed(2); } } old[k] = b.quaternion.clone(); });
          P.forEach((b, k) => { b.getWorldPosition(v); const f = c.feet[k], g = c.ground(v.x, v.z), up = v.y - g - .0125 * 1.04; if (f.k >= 1 && f.free < .02) { if (last[k]) s.slide = Math.max(s.slide, Math.hypot(v.x - last[k].x, v.z - last[k].z)); s.gap = Math.max(s.gap, up); last[k] = v.clone(); } else last[k] = null; s.sink = Math.min(s.sink, up); }); }
        return s; }, [code, sec, warm]);
      const fast = +name.split(' ')[1] || 0; is(!r.bad && r.slide < slide / 1000 && r.sink > -.009 && r.gap < .02 && r.jump < (fast > 4 ? 2 : fast > 1.5 || warm ? 1.1 : .65), name, { slidemm: +(r.slide * 1000).toFixed(1), sinkmm: +(r.sink * 1000).toFixed(1), gapmm: +(r.gap * 1000).toFixed(1), jump: +r.jump.toFixed(2), who: r.who, bad: r.bad });
    }
    for (const level of [0, 1, 2]) for (const dist of [2, 12, 30, 70]) { const q = await p.evaluate(([level, dist]) => { T.reset(); T.GFX.set(level); T.size(320, 240, 1, 1); T.run(.1); T.shot(0, [40, .5, dist]); const all = { ...T.R.info.render }; T.cat.root.parent.remove(T.cat.root); T.shot(0, [40, .5, dist]); const none = { ...T.R.info.render }; T.world.add(T.cat.root); return { tris: all.triangles - none.triangles, calls: all.calls - none.calls }; }, [level, dist]); is(q.calls <= 3 && (level === 2 || q.tris <= 9000 * (dist < 8 ? 1 : .6)) && (dist < 60 || q.calls === 0), `level ${level}, ${dist} m`, q); }
    is(await p.evaluate(async () => { const m = await import('./gfx/bagheera.js?again'); const w = console.warn; console.warn = () => {}; await m.loadBagheera('assets/no_such_file.json'); console.warn = w; return m.makeBagheera({ camera: T.cam }) === null; }), 'no model file: no cat, and no error');
    const e2 = errs.filter(x => !/no_such_file|404|favicon|ReadPixels/.test(x)); is(!e2.length, 'no messages of the browser', e2.slice(0, 4)); console.log(bad ? bad + ' FAILED' : 'PASSED, all good'); process.exitCode = bad ? 1 : 0;
  } else if (errs.length) console.log(errs.slice(0, 6));
  await b.close();
})();
