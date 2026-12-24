// what all tests share: where things are, and the test browser
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '..'), OUT = path.join(__dirname, 'out'), THREE = path.join(__dirname, 'node_modules', 'three');
exports.ROOT = ROOT; exports.GAME_DIR = path.join(ROOT, 'game'); exports.OUT = OUT; exports.THREE = THREE;
// folder for results below tests/out (not saved in the repository)
exports.outDir = name => { const d = path.join(OUT, name); fs.mkdirSync(d, { recursive: true }); return d; };
// three.js comes from tests/node_modules if it is installed there (npm install, see README), otherwise from the web as in the real game
exports.threeFile = url => { const f = THREE + new URL(url).pathname.replace(/^\/npm\/three@[\d.]+/, ''); return fs.existsSync(f) ? f : null; };
// the browser draws without a graphics chip, so pictures look right but take long
exports.ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'];
exports.launch = async (o = {}) => {
  const b = await chromium.launch({ args: [...exports.ARGS, '--autoplay-policy=no-user-gesture-required'] });
  const c = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'en-US', ...o });
  await c.route('https://cdn.jsdelivr.net/npm/three@*/**', r => { const f = exports.threeFile(r.request().url()); return f ? r.fulfill({ status: 200, contentType: 'text/javascript', headers: { 'access-control-allow-origin': '*' }, body: fs.readFileSync(f) }) : r.continue(); });
  const p = await c.newPage(), errs = [];
  p.on('console', m => { if (['error', 'warning'].includes(m.type())) errs.push(m.type() + ': ' + m.text().slice(0, 300)); });
  p.on('pageerror', e => errs.push('PAGEERR ' + e.message + '\n' + (e.stack || '').slice(0, 400)));
  p.on('requestfailed', r => errs.push('REQFAIL ' + r.url().slice(0, 120) + ' ' + (r.failure() || {}).errorText));
  return { b, c, p, errs };
};
