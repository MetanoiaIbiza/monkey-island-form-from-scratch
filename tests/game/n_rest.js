// node n_rest.js [en|es]    while nobody does anything the two look about and at each other, stretch after a while, and stop at once when somebody walks, talks or opens a page
const { open, log } = require('./g_lib'), lang = process.argv[2] || 'en';
(async () => {
  const g = await open({ lang, w: 390, h: 844, touch: true, draw: false, settings: { q: 'low', sound: false }, save: { v: 1, lang, scene: 'world', p: [20.7, 3.4], yaw: 2.5, inv: [], flags: { met: 1 }, seen: {} } }), p = g.p; let bad = 0;
  const check = (name, ok, more = '') => { log((ok ? 'ok   ' : 'FAIL ') + name, more); if (!ok) bad++; };
  await p.evaluate(() => document.querySelector('#mContinue').click()); await p.waitForFunction(() => __g.STATE === 'play', null, { timeout: 90000 });
  // what happens in so many pictures of the game (each .05 s): how far head and dog turn, which gestures play
  const watch = n => p.evaluate(async n => { const L = __g.player.life, D = __g.dog.life, o = { turned: 0, turns: 0, dog: 0, acts: [], dogs: [], wrong: 0 }, f0 = __g.frames; let was = false; while (__g.frames < f0 + n) { await new Promise(requestAnimationFrame); const y = Math.abs(L.yaw); o.turned = Math.max(o.turned, y); if ((y > .15) !== was) { was = !was; if (was) o.turns++; } o.dog = Math.max(o.dog, Math.abs(D.yaw)); const a = __g.player.act, d = D.act; if (a && o.acts[o.acts.length - 1] !== a) o.acts.push(a); if (d && o.dogs[o.dogs.length - 1] !== d) o.dogs.push(d); if (![y, D.yaw, D.pitch].every(Number.isFinite)) o.wrong++; } return o; }, n);
  await p.evaluate(() => { __g.hideSheet(); __g.put(20.7, 3.4, 2.5); }); const a = await watch(1600), names = await p.evaluate(() => Object.keys(__g.player.acts).filter(n => n.startsWith('rest_')));
  check('the player looks about', a.turns >= 4 && a.turned < 1.3, JSON.stringify(a)); check('the dog answers', a.dog > .05 && a.dogs.length > 1, a.dogs.join(' ')); check('stretches after a while', names.length === 3 && a.acts.length >= 1, a.acts.join(' ') + ' of ' + names.join(' ')); check('numbers', !a.wrong);
  if (names.length) {
    const w = await p.evaluate(async () => { __g.player.gesture('rest_hips'); const nap = n => new Promise(r => { const f = __g.frames; const t = () => __g.frames >= f + n ? r() : requestAnimationFrame(t); t(); }); await nap(12); const on = __g.player.act; __g.keys.w = __g.keys.KeyW = 1; dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyW', key: 'w' })); await nap(16); const off = __g.player.act; dispatchEvent(new KeyboardEvent('keyup', { code: 'KeyW', key: 'w' })); await nap(30); return [on, off]; });
    check('walking ends it', w[0] === 'rest_hips' && !w[1], w.join(' -> '));
    const s = await p.evaluate(async () => { __g.player.gesture('rest_hips'); const nap = n => new Promise(r => { const f = __g.frames; const t = () => __g.frames >= f + n ? r() : requestAnimationFrame(t); t(); }); await nap(10); __g.arrive(__g.spots.find(s => s.id === 'tomeu')); await nap(10); const o = [__g.film.on, __g.player.act]; __g.hideSheet(); await nap(10); return o; });
    check('a talk ends it', s[0] && !s[1], s.join(' '));
  }
  const b = g.bad(); check('no message of the browser', !b.length, b.slice(-3).join(' | ').slice(0, 400)); await g.close(); console.log(bad ? 'FAILED ' + bad : 'PASSED'); process.exit(0);
})().catch(e => { console.log('FAILED', e.message.slice(0, 900)); process.exit(1); });
