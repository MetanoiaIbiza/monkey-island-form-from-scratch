// opens a version of the game in the test browser under the rules of the real page: open({ game, w, h, touch, rate, lat, range, lang, calm, query, storage, save, settings, autoplay, fast }), with CHROME=/path/to/chrome in another browser
const { chromium } = require('playwright'), srv = require('./server.js'), fs = require('fs'), { GAME_DIR, THREE, ARGS, outDir, threeFile } = require('../common.js'); exports.GAME_DIR = GAME_DIR; exports.OUT = outDir('page') + '/'; exports.FILM = __dirname + '/film/';
if (!fs.existsSync(THREE)) { console.log('FAILED three.js is missing: please run "npm install" in the folder tests first (its size counts in these tests)'); process.exit(1); }
// the texts of the game for the stand-in of the island, made from story.js when they are missing or older
const TEXTS = exports.OUT + 'texts.js'; if (!fs.existsSync(TEXTS) || fs.statSync(TEXTS).mtimeMs < fs.statSync(GAME_DIR + '/story.js').mtimeMs) require('child_process').execFileSync(process.execPath, [__dirname + '/mktexts.mjs', TEXTS]);
const T0 = Date.now(); exports.log = (...a) => console.log(((Date.now() - T0) / 1000).toFixed(1).padStart(6) + 's', ...a); exports.sleep = ms => new Promise(r => setTimeout(r, ms));
const LIMIT = +(process.env.LIMIT || 170); setTimeout(() => { exports.log('FAILED not finished after', LIMIT, 's'); process.exit(1); }, LIMIT * 1000).unref();
// logic only: what WebGL would have to compute is left out (a computer without a graphics chip draws far too slowly for it), so the times are those of the code and the line
const FAST = `;renderer.render = (s, c) => { if (s && s.isScene) s.updateMatrixWorld(); if (c && c.isCamera && !c.parent) c.updateMatrixWorld(); };`;
exports.HOOK = `
;window.__g = { THREE, world, renderer, camera, SET, clock, keys, AUDIO, get duo() { return duo; }, get stage() { return duo && duo.stage; }, get S() { return S; }, get STATE() { return STATE; }, get frames() { return frames; }, get LANG() { return LANG; }, startGame, showTitle, openScreen, openPause, resume, player: () => player };`;
exports.open = async (o = {}) => {
  const { game = process.env.PAGE || GAME_DIR, w = 390, h = 844, touch = true, rate = 0, lat = 0, range = true, lang = 'en', calm = false, query = 'film=1', hash = '', autoplay = true, fast = true, dpr = 1, hook = true, wait = false } = o, log = [];
  const s = await srv.start({ root: game, rate, lat, range, log, ...(o.server || {}) });
  const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: [...ARGS, `--ignore-certificate-errors-spki-list=${s.spki}`, ...(autoplay ? ['--autoplay-policy=no-user-gesture-required'] : ['--autoplay-policy=document-user-activation-required']), ...(o.args || [])] });
  const c = await b.newContext({ viewport: { width: w, height: h }, isMobile: touch, hasTouch: touch, deviceScaleFactor: dpr, locale: lang === 'es' ? 'es-ES' : 'en-US', reducedMotion: calm ? 'reduce' : 'no-preference', ...(o.context || {}) });
  const zlib = require('zlib'), packed = {};
  await c.route(/^https:\/\/(cdn\.jsdelivr\.net|fonts\.(googleapis|gstatic)\.com)\//, async r => {
    const u = new URL(r.request().url()), f = u.host === 'cdn.jsdelivr.net' ? threeFile(u.href) || '' : u.host === 'fonts.googleapis.com' ? __dirname + '/fonts/css.css' : __dirname + '/fonts' + u.pathname; if (o.nocdn || !fs.existsSync(f)) return r.abort();
    const body = fs.readFileSync(f), n = /\.(js|css)$/.test(f) ? (packed[f] = packed[f] || zlib.gzipSync(body).length) : body.length; await s.line(u.host.split('.')[1] + ':' + u.pathname.split('/').pop(), n, /css|woff2/.test(f) ? 2 : 1);
    await r.fulfill({ status: 200, contentType: f.endsWith('.js') ? 'text/javascript' : f.endsWith('.css') ? 'text/css' : 'font/woff2', headers: { 'access-control-allow-origin': '*', 'timing-allow-origin': '*' }, body }).catch(() => { });
  });
  await c.addInitScript(({ save, settings, storage }) => {
    if (storage) { const no = () => { throw new DOMException('denied', 'SecurityError'); }; if (storage === 'off') Object.defineProperty(window, 'localStorage', { get: no }); else Storage.prototype.setItem = no; }
    else if (!sessionStorage.getItem('g_once')) { sessionStorage.setItem('g_once', 1); if (save) localStorage.setItem('esvedra-3d-v1', JSON.stringify(save)); if (settings) localStorage.setItem('esvedra-settings', typeof settings === 'string' ? settings : JSON.stringify(settings)); }
  }, { save: o.save, settings: o.settings, storage: o.storage });
  if (o.init) await c.addInitScript(o.init);
  const p = await c.newPage(), errs = []; p.on('console', m => { if (['error', 'warning'].includes(m.type())) errs.push(m.type() + ': ' + m.text().slice(0, 300)); }); p.on('pageerror', e => errs.push('PAGEERR ' + e.message + '\n' + (e.stack || '').slice(0, 500)));
  if (o.stub) { const near = [[390, 844], [905, 1255], [1366, 768], [844, 390]].map(z => ({ z, d: Math.abs(Math.log(w / h * z[1] / z[0])) })).sort((q, r) => q.d - r.d)[0].z, bg = `${__dirname}/pictures/bg_${near[0]}x${near[1]}.jpg`; s.set({ map: { ...(o.map || {}), '/__bg.jpg': bg, '/__texts.js': TEXTS } }); }
  else if (o.map) s.set({ map: o.map });
  s.set({ edit: (path, body) => { if (o.stub && path.endsWith('/main.js')) return fs.readFileSync(__dirname + '/stub.js'); if (!path.endsWith('/main.js')) return o.edit ? o.edit(path, body) : body; let t = body.toString(); if (hook) t += exports.HOOK; if (fast) t = t.replace('await warmUp(world, 8000);', '') + FAST; if (o.patch) t = o.patch(t); return t; } });
  const t0 = Date.now(), at = () => Date.now() - t0, shift = Date.now() - s.t0;
  await p.goto(`https://localhost:${s.port}/index.html?${query}${hash}`, { waitUntil: 'commit', timeout: 60000 });
  // every question Playwright asks counts as a touch for the browser. Where sound is not allowed without one, the page is left alone until the film has looked whether it may play
  if (!autoplay) { const q = await c.newCDPSession(p), end = Date.now() + 2500; while (Date.now() < end) { const r = await q.send('Runtime.evaluate', { expression: '!!(window.INTRO && INTRO.stage && INTRO.stage.total() > .8)', userGesture: false, returnByValue: true }).catch(() => null); if (r && r.result && r.result.value) break; await new Promise(f => setTimeout(f, 50)); } await q.detach().catch(() => { }); }
  await p.waitForFunction(() => window.INTRO || document.readyState !== 'loading', null, { timeout: 60000, polling: 20 });      // the first script of the page has run
  const bad = () => [...new Set(errs)].filter(e => !/GPU stall|swiftshader|GL Driver|software WebGL|Automatic fallback|both allow-scripts and allow-same-origin|crossing: rock near by/i.test(e));
  return { b, c, p, s, errs, bad, log, at, shift, done: (ms = 120000) => p.waitForFunction(() => (document.querySelector('#loader') || document.body || document.documentElement).classList.contains('done'), null, { timeout: ms, polling: 50 }), close: async () => { await b.close(); s.stop(); } };
};
// slow motion: page time, animations and video run k times slower, so that every picture of a quick movement can be looked at on a busy machine
exports.SLOW = `(() => { const now = performance.now.bind(performance), st = window.setTimeout, si = window.setInterval; let k = 1, b0 = 0, r0 = 0; const page = () => b0 + (now() - r0) / k; performance.now = page; window.__slow = n => { b0 = page(); r0 = now(); k = n; document.querySelectorAll('video').forEach(v => { v.playbackRate = Math.max(.0625, 1 / n); }); }; const pl = HTMLMediaElement.prototype.play; HTMLMediaElement.prototype.play = function () { const r = pl.call(this); this.playbackRate = Math.max(.0625, 1 / k); return r; }; window.setTimeout = (f, ms, ...a) => st(f, (ms || 0) * k, ...a); window.setInterval = (f, ms, ...a) => si(f, ms, ...a); })();`;
exports.slow = async (x, k) => { const c = await x.c.newCDPSession(x.p); await c.send('Animation.enable'); await c.send('Animation.setPlaybackRate', { playbackRate: 1 / k }); await x.p.evaluate(n => window.__slow(n), k); };
exports.book = name => { let ok = 0; const fails = []; return { is(cond, text, info) { if (cond) { ok++; exports.log('  ok  ', text); } else { fails.push(text); exports.log('  FAIL', text, info === undefined ? '' : JSON.stringify(info).slice(0, 600)); } return cond; }, end(errs = []) { for (const e of errs) { fails.push('browser: ' + e); exports.log('  BROWSER', e); } exports.log(`${fails.length ? 'FAILED' : 'PASSED'} ${name}: ${ok} ok, ${fails.length} failed`); process.exitCode = fails.length ? 1 : 0; } }; };
