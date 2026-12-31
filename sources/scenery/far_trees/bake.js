// Takes a picture of the game's own pines and bushes from the side, for the woods far inland (game/gfx/faraway.js): so a tree on the horizon is the same tree as the one beside the path.
// Usage: node tools/serve.js game 8105, then  node sources/scenery/far_trees/bake.js <folder>  and  python3 sources/scenery/far_trees/pack.py <folder>
// Writes <n>_c.png (colour, outline) and <n>_n.png (which way the leaves look: right, up; blue: how much sky they see), 1024 x 1024 each.
const { open, log } = require('../../../tests/game/g_lib.js'), fs = require('fs'), dir = process.argv[2] || '.';
// kind: pine | grove (2 = carob, 0 = olive) | bush (0 = juniper, 1 = mastic). one: [x, z, size, turn, bend or kind, tint, chance]. size: width of the picture in units
const PICTURES = [
  { kind: 'pine', size: 1.08, one: [[0, 0, 1, .4, .16, .5, .13]] }, { kind: 'pine', size: 1.08, one: [[0, 0, 1, 2.1, .3, .5, .37]] }, { kind: 'pine', size: 1.08, one: [[0, 0, 1, 3.9, .1, .5, .61]] }, { kind: 'pine', size: 1.08, one: [[0, 0, 1, 5.3, .42, .5, .83]] },
  // a piece of wood: several crowns that grow into each other
  { kind: 'pine', size: 2.3, one: [[-.62, 0, .92, .4, .2, .4, .21], [-.2, .3, 1.02, 1.9, .14, .55, .43], [.28, -.2, .95, 3.3, .22, .5, .67], [.68, .2, .8, 4.6, .3, .6, .91], [.05, .5, .7, 5.5, .2, .35, .29], [-.42, -.3, .74, 2.6, .25, .6, .77]] },
  { kind: 'grove', size: 1.25, one: [[0, 0, 1, .9, 2, .5, .31]] }, { kind: 'bush', size: 2.3, one: [[0, 0, 1, .7, 1, .5, .27]] }, { kind: 'bush', size: 1.9, one: [[0, 0, 1, 2.2, 0, .5, .58]] }
];
(async () => {
  const g = await open({ draw: true, w: 400, h: 300, touch: false, query: '&adapt=0', settings: { q: 'high', qSet: 1 }, save: { v: 1, lang: 'en', scene: 'world', p: [10, 8], yaw: 0, inv: [], f: { metTomeu: 1 }, seq: [], disc: {} } }), { p } = g; await p.click('#mContinue'); await p.waitForFunction(() => __g.STATE === 'play' && __g.frames > 20); fs.mkdirSync(dir, { recursive: true });
  for (let k = 0; k < PICTURES.length; k++) {
    const out = await p.evaluate(o => {
      const { THREE, world, renderer } = __g, has = (m, s) => m.material && m.material.isShaderMaterial && m.material.vertexShader.includes(s), all = []; world.traverse(m => { if (m.isMesh && m.geometry.isInstancedBufferGeometry) all.push(m); });
      const fit = { pine: m => has(m, 'attribute vec4 puff') && !m.material.vertexShader.includes('#define GROVE'), grove: m => has(m, 'attribute vec4 puff') && m.material.vertexShader.includes('#define GROVE'), bush: m => has(m, 'uniform vec4 uCard[') }[o.kind], src = all.filter(m => fit(m) && !m.material.defines.SHADOW).sort((a, b) => b.geometry.index.count - a.geometry.index.count)[0];
      const n = o.one.length, geo = new THREE.InstancedBufferGeometry(); for (const k in src.geometry.attributes) if (k !== 'place' && k !== 'look') geo.setAttribute(k, src.geometry.attributes[k]); geo.setIndex(src.geometry.index);
      geo.setAttribute('place', new THREE.InstancedBufferAttribute(new Float32Array(o.one.flatMap(q => [q[0], 0, q[1], q[3]])), 4)); geo.setAttribute('look', new THREE.InstancedBufferAttribute(new Float32Array(o.one.flatMap(q => [q[2], q[4], q[5], q[6]])), 4)); geo.instanceCount = n;
      const m = src.material.clone(); m.uniforms = { ...src.material.uniforms, uEye: { value: new THREE.Vector3(0, 6, 90) }, uWind: { value: new THREE.Vector4() }, uSwap: { value: new THREE.Vector2(9e3, 9.1e3) } }; m.alphaToCoverage = false; m.fog = false;
      m.vertexShader = m.vertexShader.replace('varying vec3 vSun,', 'varying vec3 vS_, vU_, vF_; varying float vO_; varying vec3 vSun,').replace('vec3 sky = uSkyC', 'vS_ = s; vU_ = u; vF_ = f; vO_ = open; vec3 sky = uSkyC').replace('return smoothstep( r * .7 + .2', 'return 1.; return smoothstep( r * .7 + .2').replaceAll('windAt( place.xz, look.w )', 'vec3( 0. )');
      const frag = what => `#include <common>
        uniform sampler2D uLeaf, uRelief; varying vec2 vUv; varying vec3 vS_, vU_, vF_, vTint, vBloom, vH; varying float vO_;
        void main() { vec4 s = texture2D( uLeaf, vUv ); if ( s.a < .42 ) discard; vec3 m = texture2D( uRelief, vUv ).rgb, n = normalize( vec3( m.xy * 2. - 1., .35 ) + vH * 1.1 ); float leaf = smoothstep( .15, .4, m.b );
          n = normalize( vS_ * n.x + vU_ * n.y + vF_ * n.z ); vec3 c = s.rgb * mix( ${o.kind === 'bush' ? 'vTint * vTint.b * 1.15' : 'vec3( 1.15 )'}, vTint * 1.4, leaf );
          gl_FragColor = ${what ? 'vec4( n.xy * .5 + .5, clamp( vO_ * .8, 0., 1. ), 1. )' : 'vec4( pow( c, vec3( 1. / 2.2 ) ), 1. )'}; }`;
      const N = 1024, rt = new THREE.WebGLRenderTarget(N, N, { minFilter: THREE.LinearFilter }), w = o.size / 2, cam = new THREE.OrthographicCamera(-w, w, w * 2 - .03 * w, -.03 * w, 1, 200), scene = new THREE.Scene(), mesh = new THREE.Mesh(geo, m); mesh.frustumCulled = false; scene.add(mesh); cam.position.set(0, 90 * Math.tan(.05), 90); cam.rotation.x = -.05; cam.updateMatrixWorld();
      const res = []; for (const what of [0, 1]) { m.fragmentShader = frag(what); m.needsUpdate = true; const old = renderer.getRenderTarget(), hue = renderer.getClearColor(new THREE.Color()), al = renderer.getClearAlpha(); renderer.setRenderTarget(rt); renderer.setClearColor(0, 0); renderer.clear(); renderer.render(scene, cam); const raw = new Uint8Array(N * N * 4); renderer.readRenderTargetPixels(rt, 0, 0, N, N, raw); renderer.setRenderTarget(old); renderer.setClearColor(hue, al);
        const c = document.createElement('canvas'); c.width = c.height = N; const x = c.getContext('2d'), im = x.createImageData(N, N); for (let j = 0; j < N; j++) im.data.set(raw.subarray((N - 1 - j) * N * 4, (N - j) * N * 4), j * N * 4); x.putImageData(im, 0, 0); res.push(c.toDataURL('image/png').split(',')[1]); }
      return res;
    }, PICTURES[k]);
    fs.writeFileSync(`${dir}/${k}_c.png`, Buffer.from(out[0], 'base64')); fs.writeFileSync(`${dir}/${k}_n.png`, Buffer.from(out[1], 'base64')); log('picture', k);
  }
  for (const e of g.bad()) log('BROWSER', e); await g.close(); log('PASSED'); process.exit(0);
})().catch(e => { console.log('FAILED', e.stack.slice(0, 900)); process.exit(1); });
