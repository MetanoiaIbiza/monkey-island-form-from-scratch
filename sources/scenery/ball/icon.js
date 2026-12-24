// node icon.js <out.webp>     draws the picture of the leather ball for the bag (icon_ball.webp) from the ball of the game itself: makeBall() in game/duo.js
// Needs playwright with its Chromium. three.js comes from the web as in the game, or from the folder of the npm package three@0.170.0 named in THREE
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const GAME = '/tmp/vedra/game', THREE = process.env.THREE, HOME = 'http://ball.test/';
const page = map => `<!doctype html>${map}<body><script type="module">
  import * as THREE from 'three'; import { makeBall } from './duo.js';
  const canvasTex = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w * 4; c.height = h * 4; const g = c.getContext('2d'); g.scale(4, 4); draw(g, w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
  const ball = makeBall(canvasTex); ball.visible = true; ball.geometry = new THREE.SphereGeometry(1, 96, 64); ball.rotation.set(.45, .55, .42); ball.material.roughness = .5;
  const s = new THREE.Scene(); s.add(ball, new THREE.HemisphereLight('#fff3de', '#5a4636', 1.7)); const k = new THREE.DirectionalLight('#ffe9c4', 3.4); k.position.set(-3, 5, 4); s.add(k); const r = new THREE.DirectionalLight('#9fc4ff', 1.1); r.position.set(4, 0, -2); s.add(r);
  const cam = new THREE.PerspectiveCamera(24, 1, .1, 50); cam.position.set(0, .5, 5.5); cam.lookAt(0, 0, 0);
  const g = new THREE.WebGLRenderer({ alpha: true, antialias: true, preserveDrawingBuffer: true }); g.setSize(960, 960); g.toneMapping = THREE.ACESFilmicToneMapping; g.toneMappingExposure = 1.05; g.render(s, cam);
  // in two steps down to 160 pixels, so the edge stays smooth
  const half = (from, n) => { const c = document.createElement('canvas'); c.width = c.height = n; const x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(from, 0, 0, n, n); return c; };
  window.done = half(half(g.domElement, 480), 160).toDataURL('image/webp', .9);
</script></body>`;
(async () => {
  const map = fs.readFileSync(GAME + '/index.html', 'utf8').match(/<script type="importmap">[\s\S]*?<\/script>/)[0];
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 400, height: 400 } });
  p.on('pageerror', e => console.log(e.message));
  const js = f => fs.existsSync(f) ? { contentType: 'text/javascript', headers: { 'access-control-allow-origin': '*' }, body: fs.readFileSync(f) } : { status: 404 };
  if (THREE) await p.route('https://cdn.jsdelivr.net/npm/three@*/**', r => r.fulfill(js(THREE + new URL(r.request().url()).pathname.replace(/^\/npm\/three@[\d.]+/, ''))));
  await p.route(HOME + '**', r => { const u = new URL(r.request().url()).pathname; return r.fulfill(u === '/' ? { contentType: 'text/html', body: page(map) } : js(path.join(GAME, u))); });
  await p.goto(HOME); await p.waitForFunction(() => window.done, null, { timeout: 60000 });
  const d = Buffer.from((await p.evaluate(() => window.done)).split(',')[1], 'base64'); fs.writeFileSync(process.argv[2], d); console.log(process.argv[2], d.length, 'bytes'); await b.close();
})().catch(e => { console.log(e.stack); process.exit(1); });
