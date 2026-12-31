// node icon.js <out.webp>     draws the picture of the jug of spring water for the bag (icon_jug.webp), after the outline of the jug in the game: JUG in game/gfx/spring.js
// Needs playwright with its Chromium, and the folder of the npm package three@0.170.0 in THREE. GAME: the folder of the game, otherwise three folders above
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const GAME = process.env.GAME || path.resolve(__dirname, '../../../game'), THREE = process.env.THREE, HOME = 'http://jug.test/';
const JUG = JSON.parse(/export const JUG = (\[.*?\]\]);/.exec(fs.readFileSync(path.join(GAME, 'gfx/spring.js'), 'utf8'))[1].replace(/([[\s,])\./g, '$10.'));
const page = `<!doctype html><body><script type="module">
  import * as THREE from './three/build/three.module.min.js';
  const V = (x, y, z) => new THREE.Vector3(x, y, z), cv = (n, f) => { const c = document.createElement('canvas'); c.width = c.height = n; f(c.getContext('2d'), n); return c; };
  // clay: turning marks, specks, dark where the water has soaked through
  let q = 7; const R = () => (q = q * 16807 % 2147483647) / 2147483647, skin = cv(1024, (g, n) => { g.fillStyle = '#b9794c'; g.fillRect(0, 0, n, n); for (let y = 0; y < n; y += 3) { g.fillStyle = R() < .5 ? 'rgba(70,30,10,' + R() * .10 + ')' : 'rgba(255,215,170,' + R() * .10 + ')'; g.fillRect(0, y, n, 2 + R() * 5); }
    for (let i = 0; i < 5200; i++) { g.fillStyle = R() < .6 ? 'rgba(60,28,12,' + R() * .28 + ')' : 'rgba(255,226,190,' + R() * .25 + ')'; g.fillRect(R() * n, R() * n, 1 + R() * 3, 1 + R() * 3); } const w = g.createLinearGradient(0, n, 0, n * .3); w.addColorStop(0, 'rgba(66,34,20,.62)'); w.addColorStop(.45, 'rgba(76,40,24,.38)'); w.addColorStop(1, 'rgba(90,50,30,0)'); g.fillStyle = w; g.fillRect(0, 0, n, n); });
  const map = new THREE.CanvasTexture(skin); map.colorSpace = THREE.SRGBColorSpace; map.wrapS = THREE.RepeatWrapping; const clay = new THREE.MeshStandardMaterial({ map, bumpMap: map, bumpScale: 1.2, roughness: .62 }), jug = new THREE.Group();
  const line = new THREE.SplineCurve(${JSON.stringify(JUG)}.slice(1).map(p => new THREE.Vector2(p[0], p[1]))).getPoints(90).filter(p => p.x > .0005); jug.add(new THREE.Mesh(new THREE.LatheGeometry([new THREE.Vector2(0, 0), new THREE.Vector2(.06, 0), ...line], 80), clay));
  const tube = (pts, r, end = r) => { const c = new THREE.CatmullRomCurve3(pts.map(p => V(...p))), g = new THREE.TubeGeometry(c, 60, r, 14), P = g.attributes.position; for (let i = 0; i <= 60; i++) { const m = c.getPointAt(i / 60), k = 1 + (end / r - 1) * i / 60; for (let j = 0; j <= 14; j++) { const n = i * 15 + j; P.setXYZ(n, m.x + (P.getX(n) - m.x) * k, m.y + (P.getY(n) - m.y) * k, m.z + (P.getZ(n) - m.z) * k); } } g.computeVertexNormals(); jug.add(new THREE.Mesh(g, clay)); };
  tube([[0, .345, -.05], [0, .372, -.1], [0, .335, -.148], [0, .25, -.148], [0, .19, -.115]], .0145); tube([[0, .27, .07], [0, .31, .118], [0, .348, .142]], .021, .0135);
  const water = new THREE.MeshStandardMaterial({ color: '#7fb4c4', roughness: .08, metalness: .1 }), top = new THREE.Mesh(new THREE.CircleGeometry(.047, 40), water); top.rotation.x = -Math.PI / 2; top.position.y = .357; jug.add(top);
  // it sweats: drops on the belly
  const wet = new THREE.MeshPhysicalMaterial({ color: '#cfe6ea', roughness: .1, transparent: true, opacity: .5 }), r = y => { const c = line.filter(p => p.y < .3); return c.reduce((b, p) => Math.abs(p.y - y) < Math.abs(b.y - y) ? p : b).x; };
  for (let i = 0; i < 90; i++) { const a = R() * 6.283, y = .05 + R() * .2, s = .0016 + R() * .0028, d = new THREE.Mesh(new THREE.SphereGeometry(s, 12, 10), wet), k = r(y) + s * .2; d.position.set(Math.sin(a) * k, y, Math.cos(a) * k); d.scale.y = 1 + R() * 1.4; jug.add(d); }
  jug.rotation.y = Math.PI / 2 + .42; const s = new THREE.Scene(); s.add(jug, new THREE.HemisphereLight('#fff3de', '#5a4636', 1.5)); const k = new THREE.DirectionalLight('#ffe9c4', 3.3); k.position.set(-3, 5, 4); s.add(k); const b = new THREE.DirectionalLight('#9fc4ff', 1.3); b.position.set(4, 1, -2); s.add(b);
  const cam = new THREE.PerspectiveCamera(16, 1, .1, 50); cam.position.set(0, .62, 1.62); cam.lookAt(0, .19, 0);
  const g = new THREE.WebGLRenderer({ alpha: true, antialias: true, preserveDrawingBuffer: true }); g.setSize(960, 960); g.toneMapping = THREE.ACESFilmicToneMapping; g.toneMappingExposure = 1.05; g.render(s, cam);
  // in two steps down to 160 pixels, so the edge stays smooth
  const half = (from, n) => cv(n, x => { x.imageSmoothingQuality = 'high'; x.drawImage(from, 0, 0, n, n); }); window.done = half(half(g.domElement, 480), 160).toDataURL('image/webp', .9);
</script></body>`;
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 400, height: 400 } }); p.on('pageerror', e => console.log(e.message));
  await p.route(HOME + '**', r => { const u = new URL(r.request().url()).pathname, f = path.join(THREE, u.replace('/three/', '/')); return r.fulfill(u === '/' ? { contentType: 'text/html', body: page } : fs.existsSync(f) ? { contentType: 'text/javascript', body: fs.readFileSync(f) } : { status: 404 }); });
  await p.goto(HOME); await p.waitForFunction(() => window.done, null, { timeout: 60000 }); const d = Buffer.from((await p.evaluate(() => window.done)).split(',')[1], 'base64'); fs.writeFileSync(process.argv[2], d); console.log(process.argv[2], d.length, 'bytes'); await b.close();
})().catch(e => { console.log(e.stack); process.exit(1); });
