// node n_safe.js [crash] [control] [memory] : crash: a phone whose page is closed by the system at "Max" or "High" gets a lighter picture at the next start, step by step, and never stays in a circle. control: when the automatic control says that Max is too much. memory: how much the passes behind the picture take on a phone and on a computer
process.env.LIMIT = process.env.LIMIT || '150'; const { launch } = require('../common.js'), { log, book, GAME, phase } = require('./g_lib.js'), what = process.argv.slice(2), T = book('n_safe ' + what.join(' ')), on = k => !what.length || what.includes(k), KEY = 'esvedra-settings';
(async () => {
  const { b, c } = await launch({ viewport: { width: 195, height: 422 }, isMobile: true, hasTouch: true });
  const plain = async (f, a) => { const p = await c.newPage(); await p.goto(GAME + '/assets/gx_bagheera.json'); const r = await p.evaluate(f, a); await p.close(); return r; };      // a page of the same place without the game
  if (on('crash')) {
    const see = () => plain(k => { const s = JSON.parse(localStorage.getItem(k) || '{}'); return { q: s.q, fell: s.fell, was: s.was, mark: !!localStorage.getItem('esvedra-max') }; }, KEY), put = s => plain(([k, s]) => { localStorage.removeItem('esvedra-max'); localStorage.setItem(k, JSON.stringify({ intro: 1, sound: false, ...s })); }, [KEY, s]);
    const start = async () => { const p = await c.newPage(); await p.addInitScript(() => { window.requestAnimationFrame = f => setTimeout(() => f(performance.now()), 1000); }); await p.goto(GAME + '/index.html?adapt=0&test=nointro', { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => import('/gfx/core.js').then(m => m.GFX.level >= 0)); return p; };
    const crash = async p => { const s = await c.newCDPSession(p), gone = new Promise(r => p.once('crash', r)); s.send('Page.crash').catch(() => {}); await Promise.race([gone, new Promise(r => setTimeout(r, 5000))]); await p.close().catch(() => {}); };
    for (const [name, first, want] of [['Max, chosen at High', { q: 'max', was: 'high' }, ['high', 'med', 'med']], ['Max, chosen at Medium', { q: 'max', was: 'med' }, ['med', 'med']], ['Max from an older version', { q: 'max' }, ['high', 'med']], ['High', { q: 'high' }, ['med', 'med']]]) {
      phase(name); await put(first); let p = await start(); T.is((await see()).mark, name + ': the mark is set while it runs'); const got = [];
      for (let i = 0; i < want.length; i++) { await crash(p); p = await start(); const s = await see(); got.push(s.q); T.is(s.mark === (s.q === 'high'), `${name}: a mark only where it is still risky`, s); if (i === 0) T.is(s.fell === first.q, name + ': the game knows from where it came down', s); }
      T.is(got.join() === want.join(), name + ': after each crash', { got, want }); await p.close(); log(name, got.join(' '));
    }
    await put({ q: 'max', was: 'med' }); let p = await start(); await p.reload({ waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => import('/gfx/core.js').then(m => m.GFX.level >= 0)); T.is((await see()).q === 'max', 'who only reloads the page stays at Max'); await p.close();
  }
  if (on('control')) {
    // time of a picture: a part that never changes, and one that goes with the points. The display shows only multiples of its beat
    const r = await plain(async () => { const { LADDER, speedControl } = await import('/gfx/post.js'), run = (fixed, points, hz = 60, secs = 240) => {
      let step = 0, t = 0, hint = 0; const C = speedControl(LADDER.length - 1, k => { step = k; }); while (t < secs * 1000) { const L = LADDER[step], raw = fixed * (.55 + .45 * L.tiles) + points * L.scale ** 2 * [.78, .9, 1][L.detail], ms = Math.max(1, Math.ceil(raw / (1000 / hz) - .05)) * 1000 / hz; t += ms; C.feed(ms); if (C.low > 45 && !hint) hint = Math.round(t / 1000); } return { hint, step }; };
      return { points: run(12, 48), processor: run(80, 10), triangles: run(50, 10), slow: run(200, 100), fine: run(6, 8), saving: run(8, 6, 30), light: run(8, 10) }; });
    log(JSON.stringify(r)); for (const k of ['points', 'processor', 'triangles', 'slow']) T.is(r[k].hint > 0 && r[k].hint < 120, `${k}: too slow at Max, and the game says so`, r[k]); for (const k of ['fine', 'saving', 'light']) T.is(!r[k].hint, `${k}: nothing to say`, r[k]);
  }
  if (on('memory')) {
    // only the passes, over an empty scene. Bytes per point of the picture
    const sum = async query => { const p = await c.newPage(); await p.goto(GAME + '/assets/gx_bagheera.json'); await p.evaluate(q => history.replaceState(0, '', '/' + q), query); const r = await p.evaluate(async () => {
      const THREE = await import('/lib/three.js'), { GFX } = await import('/gfx/core.js'), { buildPost } = await import('/gfx/post.js'), renderer = new THREE.WebGLRenderer(), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(); renderer.setSize(96, 208, false); const P = buildPost({ renderer }), out = { half: P.state.half };
      for (const [n, l] of [['med', 1], ['high', 2], ['max', 3]]) { GFX.set(l); P.size(); P.render(scene, camera, .02); const T = P.targets; let b = 0; for (const t of Object.values(T)) b += t.width * t.height * 8 * (1 + t.samples) + (t.depthTexture ? t.width * t.height * 4 * (1 + t.samples) : 0); out[n] = +(b / 96 / 208).toFixed(1); } renderer.dispose(); return out; }); await p.close(); return r; };
    const phone = await sum(''), computer = await sum('?full=1'); log('bytes per point: phone', JSON.stringify(phone), 'computer', JSON.stringify(computer)); T.is(phone.half && phone.med < 45 && phone.high < 95, 'medium and high on a phone', phone); T.is(phone.max < phone.high, 'at Max a phone does not need more per point than at high', phone); T.is(computer.max > computer.high, 'a computer works in full size', computer);
  }
  await b.close(); T.end();
})().catch(e => { log('FAILED', e.stack.slice(0, 700)); process.exit(1); });
