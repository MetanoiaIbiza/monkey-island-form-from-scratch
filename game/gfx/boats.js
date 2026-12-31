// The boats of the village: five at anchor, two on the slips and a dinghy keel up on the beach. All have the shape of our boat (boatShape in props.js) and wear their own paint.
// They are instances of one shape, so all of them together cost one or two draw calls: the near ones in detail, the others as a simple shape. The sea mirrors only the simple shape.
import * as THREE from '../lib/three.js';
import { SEA, mirrored, pickQ, ENV, SEE } from './core.js';
import { H } from './terrain.js';
import { solid } from './solid.js';
import { Batch, geometry, boatShape, shade, skinned, rope, HULL, WOOD, CLOTH, SHADE, reseed } from './props.js';
import { slipBoat } from './houses.js';

const { sin, PI } = Math, lerp = (a, b, t) => a + (b - a) * t;
// bottom, side, stripe, top plank
const PAINT = { hero: ['#7d3f33', '#e6e1d4', '#40747f', '#40747f'], green: ['#6f3f34', '#e0dacb', '#557a5e', '#4a6b54'], white: ['#3d6469', '#e8e4da', '#ad5644', '#a04c3b'], blue: ['#7f4335', '#4f7596', '#e5dfd1', '#b89a58'] };
// paint, name, x, z, turn, sail up?
const AT_ANCHOR = [['blue', 'Estrella', -16, -21, .5, 1], ['green', 'Maria', 31, -25, -.4, 0], ['white', 'Tanit', 63, -17, 2.6, 1], ['hero', 'Pinxo', -39, -17, -2.2, 0], ['green', 'Sa Mar', 52.6, -8.6, 3.1, 0]];

// what wears paint keeps white in the shape and says with its second number which paint. 5: a rolled up sail, 6: a sail
const ZONE = { '#6d3a30': 1, '#d8694a': 2, '#efe4cc': 3, '#3f8d97': 4, '#e9dec2': 5, '#f1e6cc': 6 };
class Painted extends Batch { look(p) { super.look(p); const z = ZONE[p.tint]; if (z) { if (z < 5) this.t = [1, 1, 1]; this.w2 = (this.w2 & 0xffff00ff) | z << 8; } } }
function simpleShape() {
  reseed(43); const b = new Painted(1200), N = 12; for (const [u0, u1, c] of [[.2, .52, '#6d3a30'], [.52, .81, '#d8694a'], [.81, .9, '#efe4cc'], [.9, 1, '#3f8d97']]) for (const s of [-1, 1]) b.use(WOOD, { tint: c, vary: 0, rough: .6 }).sheet(N, 1, (u, v) => HULL(.004 + u * .992, lerp(u0, u1, v), s), { flip: s > 0, turn: true, tu: .5, tv: 4 });
  b.use(WOOD, { tint: '#a98d64', l: .8 }).sheet(N, 2, (u, v) => { const p = HULL(.03 + u * .94, .8, 1); return [p[0] * (1 - v * 2), p[1] - .02, p[2]]; }, { turn: true, tu: 1, tv: 4 });                       // a floor higher than the real one hides the water inside
  for (const s of [-1, 1]) b.use(WOOD, { tint: '#b98d5c' }).tube(Array.from({ length: N + 1 }, (_, i) => HULL(.01 + i / N * .98, 1, s)), .05, { k: 3, wrap: 1 });
  for (const [e, y] of [[1, 1.78], [-1, 1.38]]) b.use(WOOD, { tint: e > 0 ? '#efe4cc' : '#3f8d97' }).board([0, .3, e * 3.02], [0, y, e * 3.18], .1, .15, { up: [0, 0, e], j: 0 });
  const A = [.09, .98, 2.72], P = [.09, 5.35, -1.75], C = [.05, 1.12, -2.42], yard = s => [A[0], lerp(A[1], P[1], s) + .16 * sin(s * PI), lerp(A[2], P[2], s)]; b.use(WOOD, { tint: '#c29a66' }).stick([0, .2, .86], [0, 3.62, .94], .06, 4).tube([0, .25, .5, .75, 1].map(yard), .04, { k: 4, wrap: 1 });
  b.use(CLOTH, { tint: '#e9dec2', vary: 0 }).tube([.05, .28, .5, .72, .95].map(s => { const p = yard(s); return [p[0] + .03, p[1] - .08, p[2]]; }), q => .1 - .05 * Math.abs(q - .4), { k: 5, wrap: 1 });
  b.use(CLOTH, { tint: '#f1e6cc', vary: 0 }).sheet(7, 3, (s, v) => { const t = yard(s), q = s < .42 ? s / .42 : (s - .42) / .58, F = s < .42 ? [0, 1, 2].map(k => lerp(A[k], C[k], q)) : [0, 1, 2].map(k => lerp(C[k], P[k], q)), w = .6 * sin(PI * v) * sin(PI * Math.min(1, s * .92 + .04)) ** .7; return [lerp(t[0], F[0], v) + w, lerp(t[1], F[1], v), lerp(t[2], F[2], v)]; }, { tu: 3, tv: 2 });
  shade([b], { cell: .2, ground: null, low: .3 }); return geometry(b);
}
// the buoy every boat at anchor hangs on
function buoyShape() { const b = new Batch(400); b.use({ skin: 'plain', tint: '#e0803a', rough: .55, su: 1, sv: 1 }).ball(0, .03, 5.3, .19, 9); b.use({ skin: 'plain', tint: '#f1e8d6', rough: .6 }).at(0, .03, 5.3).lathe([[.194, -.035], [.198, 0], [.194, .035]], 12).back(); rope(b, [[0, 1.12, 3.0], [0, .62, 3.9], [0, .3, 4.7], [0, .2, 5.28]], .015); shade([b], { cell: .3, ground: null, low: .5 }); return geometry(b); }
const share = g => { const o = new THREE.BufferGeometry(); o.setIndex(g.index); for (const k in g.attributes) o.setAttribute(k, g.attributes[k]); o.userData = g.userData; o.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e4); return o; };

export function buildFleet({ world, camera, props, own }) {
  const fleet = { STANDARD: '', PROPS_FLEET: '' }, solidM = skinned('', { defines: { ...fleet } }, own), openM = skinned('open', { defines: { ...fleet } }, own), thinM = skinned('thin', { defines: { ...fleet } }, own), lidM = new THREE.MeshBasicMaterial({ colorWrite: false, transparent: true, side: THREE.DoubleSide });
  const all = [], add = (paint, name, x, y, z, turn, sail, still) => { const o = new THREE.Object3D(); o.name = name; o.rotation.order = 'YXZ'; o.position.set(x, y, z); o.rotation.y = turn; o.userData = { sail, still, turn, x, z, paint: PAINT[paint].map(c => new THREE.Color(c)), k: all.length }; all.push(o); return o; };
  for (const [paint, name, x, z, turn, sail] of AT_ANCHOR) { const o = add(paint, name, x, -.18, z, turn, sail, false); if (name !== 'Sa Mar') { o.userData.buoy = new THREE.Object3D(); o.userData.buoy.userData = o.userData; } }      // the last one is tied to the jetty
  for (const [paint, name, i, back] of [['blue', 'Nineta', 0, 4.9], ['white', 'Vedranell', 3, 3.9]]) { const s = slipBoat(i, back), o = add(paint, name, s.x, s.y, s.z, PI, 0, true); o.rotation.x = s.pitch; o.updateMatrix(); solid({ x: s.x, z: s.z, hw: 1, hd: 3.1, turn: 0, y: s.y + .7 }); }
  { const x = -35.6, z = 8.6, y = H(x, z), o = add('white', 'Petita', x, y + .47, z, 1.9, 0, true); o.scale.setScalar(.72); o.rotation.z = PI; const c = Math.cos(1.9), s = sin(1.9); o.rotation.x = Math.atan2(H(x + s * 1.8, z + c * 1.8) - H(x - s * 1.8, z - c * 1.8), 3.6); o.updateMatrix(); solid({ x, z, hw: .82, hd: 2.2, turn: 1.9, y: y + .9 }); }

  const { b, t, lid } = boatShape({ made: Painted, lite: true }), N = all.length; for (let i = 10; i < b.n * 12; i += 12) if (b.c[i] > 244) b.c[i] = 244;      // no halo of fx.js at the middle of the world
  const gb = geometry(b), gt = geometry(t), gs = simpleShape();
  // a set of boats of one shape. put(list) says which ones are drawn this time
  const set = (g, mat, painted = true) => { const m = new THREE.InstancedMesh(share(g), mat, N), A = painted ? ['iLow', 'iHull', 'iBand', 'iTop'].map((n, i) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(N * (i < 3 ? 3 : 4)), i < 3 ? 3 : 4); m.geometry.setAttribute(n, a); return a; }) : []; let was = '';
    m.frustumCulled = false; m.receiveShadow = true; m.count = 0; m.raycast = () => {}; m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); world.add(m);
    m.put = list => { m.count = list.length; m.visible = list.length > 0; if (!m.visible) return; let now = '', moved = false; for (let i = 0; i < list.length; i++) { list[i].matrix.toArray(m.instanceMatrix.array, i * 16); now += list[i].userData.k; moved = moved || !list[i].userData.still; } if (now !== was || moved) m.instanceMatrix.needsUpdate = true;
      if (now !== was) { was = now; for (let i = 0; i < list.length; i++) A.forEach((a, k) => { list[i].userData.paint[k].toArray(a.array, i * a.itemSize); if (k === 3) a.array[i * 4 + 3] = list[i].userData.sail; }); for (const a of A) a.needsUpdate = true; } }; return m; };
  const near = set(gb, solidM), cloth = set(gt, thinM), lids = set(lid, lidM, false), buoys = set(buoyShape(), solidM, false), far = set(gs, thinM), glass = mirrored(set(gs, thinM)); near.castShadow = true; near.userData.halos = false; set(gb, openM).visible = false;      // the last one is never drawn: it only brings the shader with the window while the game loads
  lids.renderOrder = .5;
  const { core, fine, shade: simple } = gb.userData; let close = 99; near.onBeforeShadow = () => near.geometry.setDrawRange(core + fine, simple); near.onBeforeRender = () => near.geometry.setDrawRange(0, core + (close < 15 ? fine : 0));
  const view = new THREE.Frustum(), M = new THREE.Matrix4(), ball = new THREE.Sphere(new THREE.Vector3(), 4), L = { near: [], cloth: [], lids: [], buoys: [], far: [], glass: [] };
  function update(dt, tt) {
    camera.updateMatrixWorld(); view.setFromProjectionMatrix(M.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)); for (const k in L) L[k].length = 0; const c = camera.position, reach = pickQ(14, 22, 40); close = 99; glass.layers.mask = 1;
    for (const o of all) { const p = o.position, u = o.userData; ball.center.set(p.x, p.y + 1.6, p.z); if (!o.visible || !view.intersectsSphere(ball)) continue; const d = p.distanceTo(c);
      if (!u.still) { o.rotation.y = u.turn + .1 * sin(tt * .11 + u.k * 2) + .03 * sin(tt * .37 + u.k); props.float(o, tt + u.k * 7, .05, -.18); o.updateMatrix(); L.glass.push(o);
        if (u.buoy && d < 45) { const y = o.rotation.y; u.buoy.rotation.y = y; u.buoy.position.set(p.x, SEA.heightAt(p.x + 5.3 * sin(y), p.z + 5.3 * Math.cos(y)), p.z); u.buoy.updateMatrix(); L.buoys.push(u.buoy); } if (SEA.moor) SEA.moor(p.x, p.z, o.rotation.y, d); }
      if (d < reach) { L.near.push(o); if (u.sail) L.cloth.push(o); if (!u.still) L.lids.push(o); close = Math.min(close, d); } else L.far.push(o); }
    // a boat on the beach between the eye and the person: only then the hulls wear the material with the window of the clear view (gfx/core.js)
    let way = false; if (ENV.see[3] > 0) for (const { position: p, userData: u } of L.near) if (u.still) { const a = SEE.eye, x = SEE.at.x - a.x, z = SEE.at.z - a.z, k = Math.max(0, Math.min(.92, ((p.x - a.x) * x + (p.z - a.z) * z) / (x * x + z * z + 1e-6))); way = way || Math.hypot(a.x + x * k - p.x, a.z + z * k - p.z) < 3.4; } near.material = way ? openM : solidM;
    near.put(L.near); cloth.put(L.cloth); lids.put(L.lids); buoys.put(L.buoys); far.put(L.far); glass.put(L.glass);
  }
  return { boats: all, update };
}
