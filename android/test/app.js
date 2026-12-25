// The page inside the finished app, in the test browser: node app.js <case> [en|es] [size]      (android/test/run.sh starts the server and all cases)
// The page gets the address it has on the phone. Every other address is unknown to this browser, as if the phone had no internet.
const { chromium } = require('playwright'), { book, log, outDir } = require('../../tests/game/g_lib.js'), { ARGS } = require('../../tests/common.js');
const HOST = 'appassets.androidplatform.net', START = `https://${HOST}/game/index.html`, PORT = process.env.PORT || 8801, OUT = outDir('app'), sleep = ms => new Promise(r => setTimeout(r, ms));
const AGENT = 'Mozilla/5.0 (Linux; Android 15; Phone; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/140.0.0.0 Mobile Safari/537.36';
const open = async (o = {}) => {
  const { lang = 'en', w = 412, h = 915, save, settings, init, route, keep, browser = {} } = o, errs = [], asked = [];
  const b = await chromium.launch({ args: [...ARGS, '--autoplay-policy=no-user-gesture-required', '--disable-blink-features=AutomationControlled', `--host-resolver-rules=MAP ${HOST}:443 127.0.0.1:${PORT},MAP * ~NOTFOUND`], proxy: { server: 'http://127.0.0.1:9', bypass: HOST }, ...browser });      // nobody listens on port 9
  const c = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: lang === 'es' ? 'es-ES' : 'en-US', userAgent: AGENT, ignoreHTTPSErrors: true });
  await c.addInitScript(({ save, settings }) => { if (sessionStorage.getItem('once')) return; sessionStorage.setItem('once', 1); if (save) localStorage.setItem('esvedra-3d-v1', JSON.stringify(save)); if (settings) localStorage.setItem('esvedra-settings', JSON.stringify(settings)); }, { save, settings }); if (init) await c.addInitScript(init);
  // stands in for Keep.java: what the app itself remembers. It outlives the browser in this object
  if (keep) { await c.exposeBinding('keepNote', (_, k, v) => { if (v === null) delete keep[k]; else keep[k] = v; keep.puts = (keep.puts || 0) + 1; }); await c.addInitScript(all => { const own = { ...all }; delete own.puts; window.AppKeep = { all: () => JSON.stringify(own), put: (k, v) => { own[k] = v; keepNote(k, v); }, drop: k => { delete own[k]; keepNote(k, null); } }; }, { ...keep }); }
  const p = await c.newPage(); p.on('console', m => { if (['error', 'warning'].includes(m.type())) errs.push(m.type() + ': ' + m.text().slice(0, 300)); }); p.on('pageerror', e => errs.push('PAGEERR ' + e.message)); p.on('requestfailed', r => { if (r.failure().errorText !== 'net::ERR_ABORTED') errs.push(`REQFAIL ${r.url().slice(0, 140)} ${r.failure().errorText}`); });
  p.on('response', r => asked.push({ url: r.url(), status: r.status(), type: r.headers()['content-type'] })); p.on('request', r => { if (!/^(blob|data):/.test(r.url()) && !r.url().startsWith(`https://${HOST}/game/`)) errs.push('OUTSIDE ' + r.url().slice(0, 160)); });
  if (route) await route(p); await p.goto(START, { waitUntil: 'domcontentloaded' });
  const back = () => p.evaluate(() => window.appBack ? appBack() : 'leave'), seen = id => p.evaluate(i => { const e = document.getElementById(i); return !!e && !e.hidden && e.getClientRects().length > 0; }, id);
  const until = (f, a, ms = 100000) => p.waitForFunction(f, a, { timeout: ms, polling: 100 }), shown = id => until(i => !document.getElementById(i).hidden, id), title = () => until(() => document.querySelector('#loader').classList.contains('done') && !document.getElementById('film') && !document.getElementById('title').hidden);
  const bad = () => [...new Set(errs)].filter(e => !/GPU stall|swiftshader|GL Driver|software WebGL|Automatic fallback|preloaded using link preload/i.test(e));
  return { b, p, errs, asked, back, seen, until, shown, title, bad, shot: n => p.screenshot({ path: `${OUT}/${n}.jpg`, type: 'jpeg', quality: 85 }), close: () => b.close() };
};
const CASES = {
  // the first start: film, title, names, the game, and the back button everywhere
  async start(K, lang) {
    const x = await open({ lang }); await x.until(() => window.INTRO && INTRO.stage && INTRO.stage.total() > 1.5); const s = await x.p.evaluate(() => ({ way: INTRO.way, ext: INTRO.ext, mode: INTRO.stage.mode, engine: document.getElementById('film').dataset.engine, ct: document.querySelector('.fpic video').currentTime, wd: navigator.webdriver }));
    K.is(s.way === 'film' && s.mode === 'film' && s.ext === 'mp4' && s.ct > .5, 'the film runs', s); await x.shot(`film_${lang}`);
    K.is(await x.back() === 'stay', 'back during the film stays in the app'); await x.until(() => INTRO.stage.titled); K.is(true, 'and goes on to the title'); await x.title(); await sleep(400); await x.shot(`title_${lang}`);
    const f = await x.p.evaluate(async () => { await document.fonts.ready; return [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/['"]/g, '')); }); K.is(f.includes('Nunito') && f.includes('Pirata One'), 'both fonts come out of the app', f);
    K.is(await x.back() === 'leave', 'back on the title leaves the app');
    await x.p.tap('#title [data-open="settings"]'); await x.shown('settings'); K.is(/Version \d{4}-\d\d-\d\d \/ \d+, Android app \d{4}\.\d\d\.\d\d/.test(await x.p.textContent('#settings')), 'the version of the app stands in the settings'); K.is(await x.p.isHidden('#pFull'), 'no button for the full screen: the app always fills it');
    K.is(await x.back() === 'stay' && await x.seen('title') && !await x.seen('settings'), 'back closes the settings');
    await x.p.tap('#title [data-open="duo"]'); await x.shown('duo'); await x.p.tap('#dYou'); await x.p.fill('#dYou', 'Ana'); K.is(await x.back() === 'stay' && await x.seen('title'), 'back closes the screen with the names, also out of a text field');
    await x.p.tap('#mNew'); await x.until(() => !document.body.classList.contains('menu')); K.is(await x.back() === 'stay', 'back in the game stays'); await sleep(300); let q = await x.seen('pause');
    if (!q) { await x.p.evaluate(() => { const c = document.querySelector('#sheet .x, #msg .x, .sheet button'); if (c) c.click(); }); await sleep(600); await x.back(); await sleep(300); q = await x.seen('pause'); } K.is(q, 'and opens the pause'); K.is(await x.back() === 'stay', 'back in the pause'); await sleep(200); K.is(!await x.seen('pause') && !await x.seen('title'), 'goes on playing'); await x.shot(`play_${lang}`);
    K.is(await x.p.evaluate(() => JSON.parse(localStorage.getItem('esvedra-3d-v1')).v) === 1, 'the game is saved'); K.is(await x.p.evaluate(() => document.documentElement.lang) === lang, 'in the language of the phone');
    return x;
  },
  // the app is opened again with a saved game
  async again(K, lang) {
    const save = { ...JSON.parse(require('fs').readFileSync(`${__dirname}/../../tests/game/saves/live_${lang}.json`)).tower.save, lang }, x = await open({ lang, save, settings: { intro: 1 } }); await x.title(); K.is(await x.p.isVisible('#mContinue'), 'the game can be continued'); await x.p.tap('#mContinue'); await x.until(() => !document.body.classList.contains('menu')); await sleep(500);
    const was = await x.p.evaluate(() => JSON.parse(localStorage.getItem('esvedra-3d-v1')).f); K.is(Object.keys(save.f).every(k => was[k]), 'nothing of it is lost', was);
    // the page is closed by the phone and opened again
    await x.p.reload({ waitUntil: 'domcontentloaded' }); K.is(await x.p.evaluate(() => INTRO.way) === 'still', 'soon after playing there is no film'); await x.title(); K.is(await x.p.isVisible('#mContinue') && await x.p.evaluate(() => document.documentElement.lang) === lang, 'the game can be continued again, in its language'); return x;
  },
  // the app is swiped away in the middle of the game: everything is still there the next time, although the web view has written nothing to the phone yet
  async kept(K, lang) {
    const G = 'esvedra-3d-v1', saved = JSON.parse(require('fs').readFileSync(`${__dirname}/../../tests/game/saves/live_${lang}.json`)).tower.save, enc = o => encodeURIComponent(JSON.stringify(o)), dec = s => JSON.parse(decodeURIComponent(s)), keep = { [G]: enc({ ...saved, lang }), 'esvedra-settings': enc({ intro: 1, played: Date.now() }) };
    let x = await open({ lang, keep }); await x.title(); K.is(await x.p.isVisible('#mContinue'), 'the page gets its saved game from the app'); const got = await x.p.evaluate(g => JSON.parse(localStorage.getItem(g)), G); K.is(JSON.stringify([got.p, got.lang]) === JSON.stringify([saved.p, lang]) && Object.keys(saved.f).every(k => got.f[k]) && got.inv.length > 2 && got.inv.every(i => saved.inv.includes(i)), 'as it was', [got.p, got.inv]);      // the game itself sorts out things that no longer exist
    await x.p.tap('#title [data-open="duo"]'); await x.shown('duo'); await x.p.fill('#dYou', 'Zoë 🐕 "Ñ"'); await x.p.tap('#duo .primary, #duo [data-back], #duo button.mb'); await sleep(300); if (!await x.seen('title')) await x.back();
    await x.p.tap('#mContinue'); await x.until(() => !document.body.classList.contains('menu')); const n = keep.puts || 0; for (let i = 0; i < 60 && (keep.puts || 0) < n + 2; i++) await sleep(500); K.is(keep.puts >= n + 2, 'the game saves while it is played', keep.puts); const last = await x.p.evaluate(g => localStorage.getItem(g), G); await sleep(200);
    const bad = x.bad(); await x.close(); K.is(!bad.length, 'no errors', bad); const at = dec(keep[G]); K.is(Object.keys(saved.f).every(k => at.f[k]) && !!last, 'the app holds the whole saved game'); K.is(/^[\x20-\x7e]*$/.test(Object.entries(keep).filter(([k]) => k !== 'puts').map(e => e.join('')).join('')), 'in plain signs only');
    x = await open({ lang, keep }); await x.title(); const now = await x.p.evaluate(g => JSON.parse(localStorage.getItem(g)), G); K.is(JSON.stringify(now.p) === JSON.stringify(at.p) && now.inv.join() === at.inv.join(), 'after the app was swiped away the player stands where they stood', [now.p, at.p]); K.is(await x.p.isVisible('#mContinue'), 'and can go on');
    K.is(await x.p.evaluate(() => Object.keys(localStorage).some(k => (localStorage.getItem(k) || '').includes('Zoë 🐕 \\"Ñ\\"'))), 'the name with its special signs is still there');
    const r = await x.p.evaluate(() => { localStorage.setItem('a', 1); localStorage.removeItem('a'); const gone = !('a' in JSON.parse(AppKeep.all())); localStorage.clear(); return [gone, AppKeep.all()]; }); K.is(r[0] && r[1] === '{}', 'what the game deletes is deleted in the app too', r); return x;
  },
  // nothing of the game is missing in the app, and every file has the right kind
  async files(K, lang) {
    const x = await open({ lang, settings: { intro: 1, played: Date.now() } }); await x.title(); const wrong = x.asked.filter(a => a.status !== 200); K.is(!wrong.length, 'every file is there', wrong); K.is(x.asked.length > 60, 'files were loaded', x.asked.length);
    const T = { js: /^text\/javascript/, css: /^text\/css/, html: /^text\/html/, json: /^application\/json/, webp: /^image\/webp$/, mp3: /^audio\/mpeg$/, mp4: /^video\/mp4$/, woff2: /^font\/woff2$/ }, odd = x.asked.filter(a => !(T[new URL(a.url).pathname.split('.').pop()] || /$^/).test(a.type)); K.is(!odd.length, 'with the right kind', odd);
    K.is(await x.p.evaluate(() => document.documentElement.dataset.figures) === 'ok', 'the figures are the real ones'); const r = await x.p.evaluate(async () => { const o = {}; for (const u of ['../secret.txt', 'media/none.webp', '/favicon.ico', '/game/', 'assets', 'https://example.org/']) o[u] = await fetch(u).then(a => a.status, () => 'refused'); o.post = await fetch('index.html', { method: 'POST' }).then(a => a.status); return o; });
    K.is(r['../secret.txt'] === 404 && r['media/none.webp'] === 404 && r['/favicon.ico'] === 404 && r['/game/'] === 404 && r.assets === 404 && r['https://example.org/'] === 'refused' && r.post === 405, 'everything else is refused', r); x.errs.length = 0; return x;
  },
  // a web view that cannot play the film: its picture stands there instead, nobody waits
  async nofilm(K, lang) {
    const x = await open({ lang, init: 'delete window.MediaSource; delete window.ManagedMediaSource;' }); await x.title(); K.is(true, 'without a film the title comes all the same'); x.errs.splice(0, 1e3, ...x.errs.filter(e => !/404/.test(e))); return x;
  },
  // too old for the game, which does not even start there: the page says what to do
  async old(K, lang) {
    const x = await open({ lang, init: 'const s = HTMLScriptElement.supports; HTMLScriptElement.supports = t => t === "importmap" ? false : s.call(HTMLScriptElement, t);', route: p => p.route('**/main.js', r => r.fulfill({ status: 200, contentType: 'text/javascript', body: '' })) }); await x.until(() => document.querySelector('#loader').classList.contains('says')); const t = await x.p.textContent('#lmsg'); K.is(/Android System WebView/.test(t), 'the message names the part of Android that is too old', t); K.is(await x.back() === 'leave', 'back leaves the app'); await x.shot(`old_${lang}`); return x;
  },
  // the keyboard is open: the app makes the page smaller, the field stays in sight
  async keyboard(K, lang, size = '412x915x560') {
    const [w, h, small] = size.split('x').map(Number), x = await open({ lang, w, h, settings: { intro: 1, played: Date.now() } }); await x.title(); await x.p.tap('#title [data-open="duo"]'); await x.shown('duo');
    for (const id of ['dYou', 'dDog']) { await x.p.tap('#' + id); await x.p.setViewportSize({ width: w, height: small }); await sleep(500); const r = await x.p.evaluate(i => { const e = document.getElementById(i), b = e.getBoundingClientRect(), o = document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2); return { top: b.top, bottom: b.bottom, high: innerHeight, free: o === e, on: document.activeElement === e }; }, id); K.is(r.on && r.free && r.top >= 0 && r.bottom <= r.high, `${w} x ${h}: the field ${id} is in sight above the keyboard`, r); if (id === 'dYou') await x.shot(`keyboard_${w}_${lang}`); await x.p.setViewportSize({ width: w, height: h }); await sleep(250); }
    return x;
  },
};
(async () => { const [name, lang = 'en', more] = process.argv.slice(2), K = book(`app ${name} ${lang} ${more || ''}`.trim()); let x; try { x = await CASES[name](K, lang, more); } catch (e) { K.is(false, 'came to the end', String(e.message || e).slice(0, 400)); } K.is(!!x, 'the test has run'); K.end(x ? x.bad() : []); process.exit(); })();
