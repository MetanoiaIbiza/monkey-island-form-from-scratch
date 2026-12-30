// node n_moves.js [en|es]      what happens around the moves: a climber leans against the rock one sees, the camera keeps up in a long fall and never dips into the sea, clothes stay wet for a while
const { open, log, book } = require('./g_lib.js'), [lang = 'en'] = process.argv.slice(2);
(async () => {
  const B = book('around the moves ' + lang), g = await open({ lang, touch: false, w: 640, h: 400, save: { v: 1, lang, scene: 'world', p: [8, 8], yaw: 0, inv: [], f: { metTomeu: 1, goatJoke: 1 }, seq: [], disc: { beach: 1, tower: 1 } }, extra: ';window.__crag = () => crag;' }), { p } = g, ev = (f, a) => p.evaluate(f, a);
  await p.click('#mContinue'); await p.waitForFunction(() => __g.STATE === 'play'); await p.waitForFunction(() => !!__crag(), null, { timeout: 20000 }).then(() => B.is(true, 'the shape of the visible rock is known'), () => B.is(false, 'the shape of the visible rock is known'));
  await ev(() => {
    const q = __g.player.root.position, v = new __g.THREE.Vector3(); __g.hideSheet();
    // plays for so many seconds of the game and looks at every picture
    window.play = async (sec, hold, look, until) => { const t0 = __g.clock.elapsedTime; let f = -1; for (const k in __g.keys) __g.keys[k] = false; for (const k of hold) __g.keys[k] = true; for (;;) { if (__g.frames !== f) { f = __g.frames; look && look(); } if (__g.clock.elapsedTime - t0 > sec || until && until()) break; await new Promise(r => setTimeout(r, 0)); } for (const k in __g.keys) __g.keys[k] = false; };
    window.seen = h => { const c = __g.camera; c.updateMatrixWorld(); v.set(q.x, q.y + h, q.z).project(c); return [v.x, v.y]; };
    window.put = (x, z, tx, tz) => { __g.put(x, z, Math.atan2(tx - x, tz - z) + Math.PI); __g.hideSheet(); };
  });
  for (const x of [-178, -134]) {
    const r = await ev(async x => { const q = __g.player.root.position, P = __g.park; let z = -8; for (; z > -40 && !__g.edgeAt(x, z); z -= .2); put(x, z + 1.2, x, z - 10); await play(.3, ['w']); P.let(); await play(1.6, []); const y0 = q.y; let in_ = 0, most = 0, out = 0, n = 0;
      const look = () => { if (P.mode !== 'climb' || P.wall || !P.q) return; const dx = q.x - P.q.x, dz = q.z - P.q.z, l = Math.hypot(dx, dz) || 1; n++; let deep = 0; for (const h of [.4, 1, 1.5]) deep = Math.max(deep, __crag()(q.x, q.y + h, q.z, dx / l, dz / l)); if (deep > .15) in_++; most = Math.max(most, deep); out = Math.max(out, l); };
      await play(5, ['s'], look); return { mode: P.mode, y0, y: q.y, n, in_, most, out }; }, x);
    log('climbing at', x, JSON.stringify(r)); B.is(r.mode === 'climb' && r.y < r.y0 - 3, `goes down the rock at ${x}`, r); B.is(r.n > 20 && r.in_ < r.n * .06, `the climber is never inside the rock one sees, at ${x}`, r); B.is(r.out < 4, `and not far away from it, at ${x}`, r);
  }
  const f = await ev(async () => { const q = __g.player.root.position, P = __g.park; let z = -8; for (; z > -40 && !__g.edgeAt(-140, z); z -= .2); put(-140, z + 5, -140, z - 10); __g.cam.pitch = .25; __g.cam.dist = 7; const c = __g.camera; let up = -9, low = 9, side = 0, cam = 99, n = 0, from = 0; const look = () => { cam = Math.min(cam, c.position.y); if (P.mode !== 'air' || P.vy > -9) return; from = from || q.y; n++; const [x, y] = seen(1); up = Math.max(up, y); low = Math.min(low, y); side = Math.max(side, Math.abs(x)); };
    let t = 0; await play(.62, ['w', 'shift'], look); P.press(); setTimeout(() => P.release(), 0); await play(9, ['w', 'shift'], look, () => P.mode === 'swim' || P.mode === 'climb'); const mode = P.mode; await play(3, [], look); return { mode, up, low, side, cam, n, from }; });
  log('long fall', JSON.stringify(f)); B.is(f.mode === 'swim' && f.n > 10, 'dives from the high cliff', f); B.is(f.low > -.5 && f.up < .5 && f.side < .3, 'the player stays in the middle of the picture while he falls', f); B.is(f.cam > .3, 'the camera never dips into the sea', f);
  const s = await ev(async () => { const { SEA } = await import('./gfx/core.js'), c = __g.camera.position, was = __g.wx.choice; __g.wx.choose('storm', 0); __g.cam.pitch = .05; await play(2, []); let least = 9, crest = -9, n = 0; await play(12, ['w'], () => { const h = SEA.heightAt(c.x, c.z); least = Math.min(least, c.y - h); crest = Math.max(crest, h); n++; }); __g.wx.choose(was || 'clear', 0); return { mode: __g.park.mode, least, crest, n }; });
  log('storm', JSON.stringify(s)); B.is(s.mode === 'swim' && s.n > 40 && s.crest > .3, 'he swims in a storm', s); B.is(s.least > .2, 'and the low camera stays above the waves', s);
  const w = await ev(async () => { const { SOAKED } = await import('./duo.js'), w0 = SOAKED.hero.value; put(24, 6, 24, 20); __g.park.reset(); await play(1, []); const w1 = SOAKED.hero.value; await play(44, []); return [w0, w1, SOAKED.hero.value]; });
  log('wet', JSON.stringify(w)); B.is(w[0] > .8 && w[1] > .5, 'out of the sea the clothes are wet', w); B.is(w[2] < .05, 'and dry after a while', w);
  log('done'); B.end(g.bad()); await g.close(); process.exit(process.exitCode || 0);
})().catch(e => { console.log('FAILED', e.stack.slice(0, 1500)); process.exit(1); });
