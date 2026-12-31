// The course on the ground: whoever asks for a hint sees the golden line of the conversations drawn into the world, from their feet to the goal.
// Dashes as on a sea chart, a ring where it ends. It is only a flat ribbon of a few hundred points and is not drawn at all while nobody has asked.
import * as THREE from '../lib/three.js';
const MAX = 460, STEP = .4, GOLD = 'vec3(.80,.415,.105)', LIGHT = 'vec3(1.,.72,.33)', NIGHT = 'vec3(.012,.026,.045)';
const VS = 'attribute vec2 side; attribute vec2 way; uniform float uWide; varying vec3 vWay; void main(){ vec3 q = position; float w = uWide * clamp(distance(cameraPosition, q) / 6., 1., 3.2); q.xz += side * way.y * w; vWay = vec3(way, w); gl_Position = projectionMatrix * viewMatrix * vec4(q, 1.); }';
const FS = `uniform float uHead, uFoot, uEnd, uOn, uT; varying vec3 vWay;
void main(){ float s = vWay.x, w = vWay.z; if (s > uHead) discard; vec2 q = vec2(max(abs(mod(s, 1.7) - .56) - .56 + w, 0.), vWay.y * w); float d = length(q) / w, core = 1. - smoothstep(.5, .62, d), a = max(core, .5 * (1. - smoothstep(.62, 1., d)));
 a *= smoothstep(uFoot + .55, uFoot + 1.5, s) * (1. - smoothstep(uEnd - 14., uEnd, s)) * uOn; if (a < .01) discard; float run = exp(-pow((s - uHead + .8) * .7, 2.)) + .55 * exp(-pow((mod(s - uT * 8., 30.) - 15.) * .45, 2.));
 gl_FragColor = vec4(mix(${NIGHT}, mix(${GOLD}, ${LIGHT}, .3 + .3 * sin(s * .8)) * (1.1 + run * 1.7), core), a * .96); }`;
const RVS = 'varying vec2 vP; void main(){ vP = position.xz; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }';
const RFS = `uniform float uOn, uRing, uT; varying vec2 vP; void main(){ float r = length(vP), g = abs(r - .5), on = step(atan(vP.y, vP.x) / 6.2832 + .5, uRing), dot = smoothstep(.75, 1., uRing), core = max((1. - smoothstep(.045, .06, g)) * on, (1. - smoothstep(.13, .15, r)) * dot), a = max(core, .6 * max((1. - smoothstep(.06, .13, g)) * on, (1. - smoothstep(.15, .23, r)) * dot)); float wave = fract(uT * .5), h = (1. - smoothstep(.02, .05, abs(r - .5 - wave * .42))) * (1. - wave) * .5 * step(1., uRing);
 core = max(core, h); a = max(a, h) * uOn; if (a < .01) discard; gl_FragColor = vec4(mix(${NIGHT}, mix(${GOLD}, ${LIGHT}, .45) * 1.25, core), a); }`;

/* scene, height(x, z) of the ground, calm() = nothing moves */
export function createTrail({ scene, height, calm }) {
  const g = new THREE.BufferGeometry(), P = new Float32Array(MAX * 6), N = new Float32Array(MAX * 4), W = new Float32Array(MAX * 4), I = []; for (let i = 0; i < MAX - 1; i++) { const k = i * 2; I.push(k, k + 2, k + 1, k + 1, k + 2, k + 3); }
  g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('side', new THREE.BufferAttribute(N, 2)); g.setAttribute('way', new THREE.BufferAttribute(W, 2)); g.setIndex(I);
  const U = { uHead: { value: 0 }, uFoot: { value: 0 }, uEnd: { value: 0 }, uOn: { value: 0 }, uT: { value: 0 }, uWide: { value: .066 }, uRing: { value: 0 } }, o = { uniforms: U, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -6, side: THREE.DoubleSide };
  const line = new THREE.Mesh(g, new THREE.ShaderMaterial({ ...o, name: 'course', vertexShader: VS, fragmentShader: FS })), ring = new THREE.Mesh(new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ ...o, name: 'goal', vertexShader: RVS, fragmentShader: RFS }));
  for (const m of [line, ring]) { m.visible = false; m.frustumCulled = false; m.renderOrder = 4; scene.add(m); } let pts = [], L = 0, t = 0, stay = 0, at = 0, whole = false;
  const up = new THREE.Vector3(0, 1, 0), n = new THREE.Vector3();
  function hide(now) { if (now) { U.uOn.value = 0; stay = 0; line.visible = ring.visible = false; } else stay = Math.min(stay, t); }
  return {
    get on() { return line.visible; }, hide,
    // way: corners from the feet to the goal. open: it does not get there, so no ring at its end
    show(way, { seconds = 14, far = 90, open = false } = {}) {
      let c = way; for (let k = 0; k < 2 && c.length > 2; k++) { const d = [c[0]]; for (let i = 0; i < c.length - 1; i++) { const a = c[i], b = c[i + 1]; if (i) d.push({ x: a.x * .78 + b.x * .22, z: a.z * .78 + b.z * .22 }); if (i < c.length - 2) d.push({ x: a.x * .22 + b.x * .78, z: a.z * .22 + b.z * .78 }); } d.push(c[c.length - 1]); c = d; }      // no sharp corners
      pts = []; let s = 0, left = 0; for (let i = 0; i < c.length - 1 && pts.length < MAX; i++) { const a = c[i], b = c[i + 1], l = Math.hypot(b.x - a.x, b.z - a.z); if (l < .01) continue; const dx = (b.x - a.x) / l, dz = (b.z - a.z) / l; let u = left; for (; u <= l && pts.length < MAX && s <= far; u += STEP) { const w = (Math.sin(s * .37) + Math.sin(s * .16 + 2)) * .035; pts.push({ x: a.x + dx * u - dz * w, z: a.z + dz * u + dx * w, dx, dz, s }); s += STEP; } left = u - l; if (s > far) break; }
      if (pts.length < 3) return hide(true); const e = c[c.length - 1], q = pts[pts.length - 1]; whole = !open && Math.hypot(e.x - q.x, e.z - q.z) < 1.2; const M = pts.length;
      pts.forEach((p, i) => { const y = Math.max(height(p.x, p.z), 0) + .06, k = i * 2; for (const j of [0, 1]) { P.set([p.x, y, p.z], (k + j) * 3); N.set([-p.dz, p.dx], (k + j) * 2); W.set([p.s, j ? 1 : -1], (k + j) * 2); } });
      for (const a of ['position', 'side', 'way']) g.attributes[a].needsUpdate = true; g.setDrawRange(0, (M - 1) * 6); L = q.s; t = 0; stay = seconds; at = 0; U.uEnd.value = whole ? L + 40 : L; U.uHead.value = calm() ? L : 0; U.uFoot.value = 0; U.uRing.value = 0; U.uOn.value = 1; line.visible = true; ring.visible = whole;
      if (whole) { const h = (x, z) => Math.max(height(x, z), 0), r = .6; ring.position.set(e.x, h(e.x, e.z) + .07, e.z); n.set(h(e.x - r, e.z) - h(e.x + r, e.z), 2 * r, h(e.x, e.z - r) - h(e.x, e.z + r)).normalize(); ring.quaternion.setFromUnitVectors(up, n); U.uEnd.value = L + 40; }
    },
    // feet: where the player stands. What has been walked is wiped away behind them
    update(dt, feet) {
      if (!line.visible) return; t += dt; U.uT.value = calm() ? 0 : t; U.uHead.value = Math.min(L + (whole ? -.7 : 0), U.uHead.value + dt * Math.max(14, L * .75)); if (whole && U.uHead.value >= L - .8) U.uRing.value = Math.min(1, calm() ? 1 : U.uRing.value + dt / .45);
      let b = at, d = 1e9; for (let i = Math.max(0, at - 12); i < Math.min(pts.length, at + 40); i++) { const e = Math.hypot(pts[i].x - feet.x, pts[i].z - feet.z); if (e < d) { d = e; b = i; } } if (d < 3) { at = b; U.uFoot.value += (Math.max(U.uFoot.value, pts[b].s) - U.uFoot.value) * Math.min(1, dt * 8); } if (d > 9 || L - U.uFoot.value < 1.6) stay = Math.min(stay, t);
      if (t > stay) { U.uOn.value -= dt / .9; if (U.uOn.value <= 0) hide(true); }
    }
  };
}
