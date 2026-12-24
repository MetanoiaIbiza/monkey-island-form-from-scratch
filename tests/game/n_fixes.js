// node n_fixes.js <load|logic|sea|far>      small corrections, one by one
const { open, log, book, phase, GAME } = require('./g_lib.js'), { launch } = require('../common.js'), part = process.argv[2] || 'logic';
const KEY = 'esvedra-3d-v1', fresh = (f = {}, more = {}) => ({ v: 1, lang: 'en', scene: 'world', p: [10, 8], yaw: 0, inv: [], f, seq: [], disc: { beach: 1 }, ...more });
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const B = book('corrections, ' + part);
  if (part === 'load') {      // the loading picture says what is wrong
    for (const [name, url, lang] of [['a part of the game is missing', '**/gfx/fx.js*', 'en-US'], ['the game file is missing', '**/main.js*', 'es-ES'], ['the library is blocked', '**/build/three.module.js*', 'en-US']]) {
      const { b, p } = await launch({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, locale: lang }); await p.route(url, r => r.fulfill({ status: 404, body: '' })); await p.goto(GAME + '/index.html?' + Date.now()); await sleep(2500);
      const q = await p.evaluate(() => { const b = document.querySelector('#loader button'); return { text: document.querySelector('#lmsg').textContent, button: b && b.textContent, box: b && b.getBoundingClientRect().toJSON(), done: document.querySelector('#loader').classList.contains('done') }; }); log(name, JSON.stringify(q));
      B.is(!q.done && (lang === 'en-US' ? /could not be loaded/.test(q.text) && q.button === 'Try again' : /No se pudo/.test(q.text) && q.button === 'Probar de nuevo'), name + ': a clear message', q); B.is(q.box && q.box.height >= 44 && q.box.top > 0 && q.box.bottom < 844, name + ': the button can be tapped', q.box);
      if (name.startsWith('a part')) { await p.unroute(url); await Promise.all([p.waitForNavigation(), p.tap('#loader button')]); await p.waitForFunction(() => document.querySelector('#loader').classList.contains('done'), null, { timeout: 60000, polling: 200 }).catch(() => 0); B.is(await p.evaluate(() => document.querySelector('#loader').classList.contains('done') && !document.querySelector('#loader button')), 'Try again loads the game'); }
      await b.close();
    }
    return B.end();
  }
  if (part === 'logic') {
    const g = await open({ save: fresh({}, { col: { a: 1 }, disc: { beach: 1, bar: 1 } }), settings: { music: 'loud', sfx: null, sens: 1.4 } }), { p } = g, ev = (f, a) => p.evaluate(f, a); log('loaded');
    B.is(await ev(() => !document.querySelector('#mContinue').hidden), 'who only explored can continue'); B.is(await ev(() => [__g.SET.music, __g.SET.sfx, __g.SET.sens].join()) === '0.55,0.85,1.4', 'damaged sound settings are replaced', await ev(() => __g.SET));
    await p.tap('#mContinue'); await p.waitForFunction(() => __g.STATE === 'play'); await sleep(400); B.is(await ev(() => __g.AUDIO.ctx && __g.AUDIO.ctx.state) === 'running', 'sound runs after the first tap', await ev(() => __g.AUDIO.ctx && __g.AUDIO.ctx.state));
    await ev(() => __g.AUDIO.ctx.suspend()); await sleep(200); const was = await ev(() => __g.AUDIO.ctx.state); await p.touchscreen.tap(200, 300); await sleep(300); B.is(was === 'suspended' && await ev(() => __g.AUDIO.ctx.state) === 'running', 'sound comes back after an interruption with the next tap', was);
    // a new voyage forgets where the figure was going
    await ev(() => { __g.hideSheet(); __g.tapSpot(__g.spots.find(s => s.id === 'bruno')); }); await sleep(200); B.is(await ev(() => !!__g.moveTarget), 'on the way to Bruno'); await ev(() => { __g.openPause(); }); await p.tap('#pMain'); await p.tap('#mNew'); await p.tap('#cYes'); await p.waitForFunction(() => __g.STATE === 'play'); await sleep(900);
    B.is(await ev(() => !__g.moveTarget && !__g.pendingSpot && Math.abs(__g.player.root.position.x - 10) < .3), 'after a new voyage nobody walks off', await ev(() => [__g.player.root.position.x, !!__g.moveTarget]));
    // a menu cannot open while the picture is dark
    await ev(() => { __g.hideSheet(); __g.travel('bar'); __g.openPause(); }); B.is(await ev(() => __g.STATE) === 'play', 'no menu while the picture is dark'); await p.waitForFunction(() => !__g.busy); await sleep(300);
    // settings: every group has a name
    const names = await ev(() => { __g.openPause(); __g.openScreen('settings'); return [...document.querySelectorAll('#settings .seg, #settings .wx')].map(e => { const l = document.getElementById(e.getAttribute('aria-labelledby') || ''); return e.getAttribute('role') === 'group' && l && l.textContent.trim(); }); }); B.is(names.length >= 9 && names.every(Boolean) && new Set(names).size === names.length, 'every group in the settings has a name', names);
    B.is(await ev(() => getComputedStyle(document.querySelector('#settings .panel')).backdropFilter) === 'none', 'no blur over the picture on phones'); await ev(() => { __g.resume(); });
    // the voices: a file that cannot be loaded is asked for again after 10 seconds only
    let asked = 0; await p.route('**/voice/*.mp3', r => { asked++; r.abort(); }); await ev(() => { __g.put(20, 4, 0); }); await sleep(3000); log('requests for a voice in 3 s:', asked); B.is(asked <= 3, 'a missing voice is not asked for in every frame', asked);
    for (const e of g.bad()) if (!/ERR_FAILED|Failed to load/.test(e)) B.is(false, 'browser', e); await g.close(); return B.end();
  }
  if (part === 'sea') {
    const f = { metTomeu: 1, drift: 1, door: 1, oar: 1, oarGiven: 1, bisc: 1, goat: 1, rose: 1, gaveRose: 1, shell: 1, line: 1, caught: 1, gaveFish: 1, gotLantern: 1, lanternGiven: 1 };
    const g = await open({ touch: true, w: 900, h: 600, save: fresh(f, { p: [18, 3], disc: { beach: 1, bar: 1 } }) }), { p } = g, ev = (f, a) => p.evaluate(f, a); await p.tap('#mContinue'); await p.waitForFunction(() => __g.STATE === 'play');
    const go = async () => { await ev(() => { __g.hideSheet(); __g.depart(); }); await sleep(100); const b = await p.$('#msg .cont, #msg button'); for (let i = 0; i < 4 && await ev(() => !__g.trip.active); i++) { const c = await p.$('#msg .cont') || await p.$('#msg button'); if (c) await c.click().catch(() => 0); await sleep(900); } return ev(() => __g.trip.active && __g.STATE); };
    const s1 = await go(); log('at sea:', s1); if (!B.is(s1 === 'sail', 'the boat leaves', s1)) return B.end(g.bad());
    const cdp = await p.context().newCDPSession(p), touch = (type, x) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x, y: 330, id: 1 }] });
    await touch('touchStart', 500); await touch('touchMove', 530); await touch('touchMove', 560); await sleep(120); const d1 = await ev(() => __g.trip.S.drag); await ev(() => __g.openPause()); await sleep(200); await touch('touchEnd'); await sleep(150); await ev(() => __g.resume()); await sleep(250); const d2 = await ev(() => __g.trip.S.drag); B.is(Math.abs(d1) > .2 && d2 === 0, 'the tiller is free again when the finger was lifted behind the menu', [d1, d2]);
    await ev(() => __g.openPause()); await sleep(200); await ev(() => { __g.travel('bar'); }); await p.waitForFunction(() => !__g.busy, null, { timeout: 9000 }); await sleep(400);
    const q = await ev(() => ({ st: __g.STATE, trip: __g.trip.active, x: __g.player.root.position.x, z: __g.player.root.position.z, in: __g.player.root.parent === __g.world, dog: __g.dog.root.parent === __g.world, tomeu: !!__g.tomeu.root.parent })); B.is(q.st === 'play' && !q.trip && Math.abs(q.x - 74) < 3 && q.in && q.dog, 'the map at sea leads to the bar, the trip is over', q);
    await ev(() => { __g.keys.w = 1; }); const x0 = q.x, z0 = q.z; await sleep(700); await ev(() => { __g.keys.w = 0; }); B.is(await ev(([x, z]) => Math.hypot(__g.player.root.position.x - x, __g.player.root.position.z - z), [x0, z0]) > .5, 'and one can walk there');
    await g.close(); return B.end(g.bad());
  }
  if (part === 'far') {      // drawn: no mirror picture inland, back at once at the shore; islanders outside the picture are not drawn
    const g = await open({ draw: true, w: 300, h: 500, save: fresh({ metTomeu: 1 }, { p: [10, 8] }) }), { p } = g, ev = (f, a) => p.evaluate(f, a); await p.tap('#mContinue'); await p.waitForFunction(() => __g.STATE === 'play'); await ev(() => __g.hideSheet());
    const see = async (x, z, yaw) => { await ev(([x, z, yaw]) => { __g.put(x, z, yaw); }, [x, z, yaw]); const f = await ev(() => __g.frames); await p.waitForFunction(f => __g.frames > f + 9, f, { timeout: 40000 }); return ev(() => { const M = window.__m || (window.__m = { n: 0 }); return { npc: [__g.tomeu, __g.pepa, __g.bruno].map(n => n.root.visible) }; }); };
    log('beach', JSON.stringify(await see(10, 8, 0))); const a = await see(84, 6, -2.6), b = await see(20, 6, 0); log('bar', JSON.stringify(a), 'boat', JSON.stringify(b)); B.is(b.npc[0], 'Tomeu is drawn at his boat', b); const c = await see(-60, 40, 2.6); log('inland', JSON.stringify(c)); B.is(!c.npc[0] && !c.npc[2], 'far away nobody is drawn', c);
    const d = await see(74, 4, -.9 + Math.PI); const e = await see(74, 4, -2.45); log('back to the bar', JSON.stringify(d), 'facing it', JSON.stringify(e)); B.is(e.npc[1], 'Pepa is drawn when one looks at the bar', e);
    await g.close(); return B.end(g.bad());
  }
})().catch(e => { console.log('FAILED', e.stack.slice(0, 1200)); process.exit(1); });
