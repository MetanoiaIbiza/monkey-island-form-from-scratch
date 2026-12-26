// older browsers: node t_old.js [en|es]      does the game start there, with the film before it?       CHROME=/path/to/an/older/chrome node t_old.js   uses that one
//                 node t_old.js words        what does the page say in a browser that cannot read or draw the game, and when a file does not arrive?
// The test server asks for a module before the page is read, as claude.ai does. Chrome up to 132, Firefox up to 161 and Safari up to 18.3 take no import map after that, so the game must not need one
const { open, log, book, GAME_DIR } = require('./lib.js'), fs = require('fs'), path = require('path'), GAME = process.env.PAGE || GAME_DIR;
const files = d => fs.readdirSync(d, { withFileTypes: true }).flatMap(e => e.isDirectory() ? files(path.join(d, e.name)) : [path.join(d, e.name)]), see = (x, f, ms) => x.p.waitForFunction(f, null, { timeout: ms, polling: 50 }).then(() => true, () => false);
// what the page says during a start that goes well (nothing, unless this computer is so busy that one step takes 40 seconds), and whether main.js tells it that the island is ready
const WATCH = `document.addEventListener('readystatechange', () => { const b = document.getElementById('loader'); if (!b || window.__said) return; window.__said = []; new MutationObserver(() => { if (b.classList.contains('says')) __said.push(document.getElementById('lmsg').textContent); }).observe(b, { attributes: true }); }); { let f; window.__told = 0; Object.defineProperty(window, 'loadDone', { configurable: true, get: () => f && (() => { __told++; f(); }), set: v => { f = v; } }); }`;
const start = async lang => {
  const K = book('older browsers ' + lang), page = fs.readFileSync(GAME + '/index.html', 'utf8'); K.is(!/importmap/i.test(page), 'the page has no import map');
  const short = files(GAME).filter(f => /\.(js|html)$/.test(f)).flatMap(f => [...fs.readFileSync(f, 'utf8').matchAll(/^\s*(?:(?:import|export)\b[^'"`;\n]*?|\}\s*)from\s*['"]([^'"\n]+)|^\s*import\s*['"]([^'"\n]+)|\bimport\(\s*['"]([^'"\n]+)/gm)].map(m => m[1] || m[2] || m[3]).filter(m => !/^(\.\.?\/|https:\/\/)/.test(m)).map(m => path.relative(GAME, f) + ' loads ' + m)); K.is(!short.length, 'every file names what it loads with its full place', short);
  const other = require('../../tools/helpers.js').compare(GAME + '/lib/three'); K.is(!other.length, 'the helper files of three.js are the original ones', other);
  const x = await open({ lang, init: WATCH }); log('Chrome', x.b.version());
  K.is(await see(x, () => window.INTRO && INTRO.stage && INTRO.stage.playing() && INTRO.stage.total() > .5, 30000), 'the film runs'); K.is(await see(x, () => window.__g || document.querySelector('#loader').classList.contains('says'), 30000) && await x.p.evaluate(() => !!window.__g), 'the game is read', await x.p.evaluate(() => document.querySelector('#lmsg').textContent));
  if (await x.p.evaluate(() => !!window.__g)) {
    await x.done().catch(() => { }); K.is(await see(x, () => !document.getElementById('film') && __g.STATE === 'title' && !document.querySelector('#title').hidden, 60000), 'the title is there, the film is gone'); const r = await x.p.evaluate(() => ({ said: __said.filter(t => !/longer than usual|más de lo normal/.test(t)), told: __told })); K.is(!r.said.length && r.told === 1, 'nothing was said on the way, and main.js has reported the island ready', r);
    await x.p.evaluate(() => __g.startGame(true)); const n = await x.p.evaluate(() => __g.frames); K.is(await see(x, () => __g.STATE === 'play', 10000), 'a new game begins', await x.p.evaluate(() => __g.STATE)); K.is(await x.p.waitForFunction(a => __g.frames > a + 5, n, { timeout: 20000 }).then(() => true, () => false), 'and goes on');
  }
  const bad = x.bad().filter(e => !/was preloaded using link preload/.test(e)); await x.close(); K.end(bad);      // (on a busy computer the figures lie ready for longer than Chrome likes)
};
const NO3D = '{ const get = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (kind, ...more) { return /^webgl/.test(kind) ? null : get.call(this, kind, ...more); }; }';
const LATER = '{ const now = Date.now; let more = 0; Date.now = () => now() + more; window.__later = ms => { more += ms; }; }';
const words = async () => {
  const K = book('older browsers, what the page says'), sea = /\/gfx\/sea\.js$/;
  for (const [what, lang, o, want] of [
    ['a file that this browser cannot read', 'en', { edit: (p, b) => sea.test(p) ? 'let 1 = 2;' : b }, /^This browser is too old for the game\. Please update it\.$/], ['the same in Spanish', 'es', { edit: (p, b) => sea.test(p) ? 'let 1 = 2;' : b }, /^Este navegador es demasiado antiguo para el juego\. Actualízalo, por favor\.$/],
    ['a function that it does not have', 'en', { edit: (p, b) => sea.test(p) ? 'nobody.has(this);\n' + b : b }, /^This browser is too old/], ['a file that does not arrive', 'en', { server: { fail: p => sea.test(p) } }, /^The island could not be loaded\. Check your connection/], ['three.js does not arrive', 'es', { nocdn: true }, /^No se pudo cargar la isla\. Revisa la conexión/],
    ['no 3D graphics', 'en', { init: NO3D }, /^This browser cannot draw the island: it does not allow 3D graphics/], ['no 3D graphics, in Spanish', 'es', { init: NO3D }, /^Este navegador no puede dibujar la isla: no permite gráficos 3D/],
  ]) for (const query of ['film=1', 'test=nointro']) {
    const t0 = Date.now(), x = await open({ lang, query, ...o, init: LATER + (o.init || '') }), said = await see(x, () => document.querySelector('#loader').classList.contains('says'), 15000), t = await x.p.evaluate(() => { const b = document.querySelector('#loader button'), r = b && b.getBoundingClientRect(), e = r && document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); return { text: document.querySelector('#lmsg').textContent, button: !!e && (e === b || b.contains(e)) }; });
    K.is(said && want.test(t.text) && t.button, `${what} (${query}): the right words and a button, after ${((Date.now() - t0) / 1000).toFixed(1)} s`, t);
    if (query === 'film=1') { await x.p.evaluate(() => __later(41000)); await x.p.waitForTimeout(1300); const w = await x.p.textContent('#lmsg'); K.is(want.test(w), 'and 41 seconds later they are still the same', w); } await x.close();
  }
  K.end();
};
(async () => { await (process.argv[2] === 'words' ? words() : start(process.argv[2] || 'en')); process.exit(); })().catch(e => { log('FAILED', e.stack || e); process.exit(1); });
