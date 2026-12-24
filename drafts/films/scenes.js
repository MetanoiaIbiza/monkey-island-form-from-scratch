// Four short films: opening, crossing by rowing boat, the arch opens, the way home under the stars.
// Cut out of an older state of game/main.js. It does not run alone: README.md says which names came from the rest of that file and what they are called now.

/* ---- opening: the unfinished chart unrolls, then the camera comes down to the beach ---- */
function intro() {
  const p = player.root.position, far = view(V3(-70, 30, -40), V3(-52, 16, -150), V3(-30, 52, -485), V3(-30, 62, -485), 40);
  playFilm([
    { txt: t('introP1'), sec: 5.6, cam: k => far(k * .5) },
    { txt: t('introP1b'), sec: 5.6, start: () => { note(true); snd.play('page'); }, cam: k => far(.5 + k * .5) },
    { txt: t('introP2'), sec: 6.4, start: () => { note(false); cullTiles(); }, cam: view(V3(p.x + 1.5, p.y + .32, p.z + 1.7), V3(p.x + 1.25, p.y + 2.05, p.z + 4.1), V3(p.x - .1, p.y + .22, p.z - .1), V3(p.x - 5, p.y + 6.4, p.z - 60), 36, 46) }
  ], () => { note(false); endFilm(); snapCam(); refreshWhere(); save(); });
}

/* ---- everybody sits in the boat; Tomeu rows ---- */
let ride = null, oars, wake;
function buildRide() {
  boat.rotation.order = 'YXZ'; const w = std('#b07a45', .7); mesh(new THREE.BoxGeometry(1.05, .05, 1), std('#6b4426', .8), 0, .5, 2.05, boat);
  oars = new THREE.Group(); oars.userData.arms = [1, -1].map(s => { const o = new THREE.Group(); o.position.set(s * 1.02, .66, .52); mesh(new THREE.CylinderGeometry(.03, .03, 3.1, 7).rotateZ(Math.PI / 2), w, s * .62, 0, 0, o); mesh(new THREE.BoxGeometry(.62, .03, .17), w, s * 2.3, 0, 0, o); const h = new THREE.Object3D(); h.position.set(-s * .72, 0, 0); o.add(h); oars.add(o); return { s, o, h }; }); oars.visible = false; boat.add(oars);
  wake = new THREE.Mesh(new THREE.PlaneGeometry(9, 20).rotateX(-Math.PI / 2).translate(0, 0, -8), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { t: { value: 0 }, a: { value: .5 } }, vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `varying vec2 u; uniform float t, a; float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);} float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
      void main(){ float d = u.y, x = abs(u.x - .5), v = .07 + d*.36; float arm = smoothstep(.05 + d*.05, .0, abs(x - v)), mid = smoothstep(.07, .0, x) * smoothstep(.55, .1, d) * step(.1, d);
        float k = n(vec2(u.x*42., d*34. + t*1.6))*.6 + n(vec2(u.x*90., d*70. + t*2.4))*.4; gl_FragColor = vec4(vec3(1.,.97,.93), (arm*.8 + mid*.7) * smoothstep(.3,.7,k) * (1. - d) * smoothstep(.0,.08,d) * a); }` })); wake.visible = false; wake.position.y = .05; world.add(wake);
}
const hipOf = c => (c.bones.pelvis ? c.bones.pelvis.getWorldPosition(_ba).y - c.root.getWorldPosition(_bb).y : .9);
function board(home) {
  hideSheet(); stopRoute(); pace = 0; ride = { home, t: 0, n: 0, a: [0, 0], b: [0, 0], k: 0 }; const seat = c => .74 - hipOf(c); const sp = seat(player), st = seat(tomeu);
  boat.add(player.root); player.root.position.set(0, sp, -.84); player.root.rotation.y = 0; boat.add(tomeu.root); tomeu.root.position.set(0, st, .96); tomeu.root.rotation.y = Math.PI; tomeu.root.visible = player.root.visible = true;
  if (F.free) { boat.add(dog.root); dog.root.visible = true; if (home) { dog.root.position.set(.1, -.02, .02); dog.root.rotation.set(0, 1.45, 1.45); } else { dog.root.position.set(0, .53, 2.02); dog.root.rotation.set(0, 0, 0); } }
  if (!boat.userData.lamp) { const l = makeLantern(true); l.position.set(.45, .4, -1.35); const gl = new THREE.Sprite(new THREE.SpriteMaterial({ map: TX.glow, color: '#ffb050', transparent: true, opacity: .8, depthWrite: false, blending: THREE.AdditiveBlending })); gl.scale.setScalar(2.6); gl.position.y = .16; l.add(gl); l.traverse(o => o.layers.set(1)); boat.add(l); boat.userData.lamp = l; } boat.userData.lamp.visible = true; boat.userData.lamp.children.at(-1).scale.setScalar(home ? 3.6 : 1.6); oars.visible = wake.visible = true; for (const o of boat.userData.rig) o.visible = false; marker.visible = false;
}
function unboard() {
  ride = null; boat.position.set(13, 0, -6.5); boat.rotation.y = 1.25; oars.visible = wake.visible = boat.userData.lamp.visible = false; for (const o of boat.userData.rig) o.visible = true; world.add(tomeu.root); placeAt(tomeu.root, 20, 1.5); tomeu.root.rotation.y = tomeu.home ?? -2.4;
  dog.root.rotation.set(0, 0, 0); if (F.free) world.add(dog.root); world.add(player.root); player.root.rotation.set(0, Math.PI, 0);
}
function updateRide(dt, tt) {
  const r = ride, e = r.k; r.t += dt; boat.position.x = lerp(r.a[0], r.b[0], e); boat.position.z = lerp(r.a[1], r.b[1], e); boat.rotation.y = Math.atan2(r.b[0] - r.a[0], r.b[1] - r.a[1]); wake.position.set(boat.position.x, .05, boat.position.z); wake.rotation.y = boat.rotation.y; wake.material.uniforms.t.value = tt; wake.material.uniforms.a.value = r.home ? .3 : .62;
  const ph = r.t * 2.5, th = -.5 * Math.cos(ph), dip = .17 + .1 * Math.sin(ph); for (const { s, o } of oars.userData.arms) o.rotation.set(0, s * th, -s * dip); if (Math.floor(ph / 6.283) !== r.n) { r.n = Math.floor(ph / 6.283); snd.play('oar'); }
  boat.updateMatrixWorld(true); tomeu.anim(dt, 0); sit(tomeu, .06 + .34 * Math.cos(ph)); { const X = sideAxis(tomeu); for (const { s, h } of oars.userData.arms) { const side = s > 0 ? 'l' : 'r'; turnBone(tomeu.bones['lowerarm_' + side], X, -.7); handTo(tomeu, side, h.getWorldPosition(_np), 1); } }
  player.anim(dt, 0); sit(player, .12); { const X = sideAxis(player); for (const s of 'lr') { turnBone(player.bones['upperarm_' + s], X, -.5); turnBone(player.bones['lowerarm_' + s], X, -.55); } } if (F.free) dog.anim(dt, 0, false);
}
const leg = (x0, z0, x1, z1, cam) => ({ start() { ride.a = [x0, z0]; ride.b = [x1, z1]; ride.k = 0; cullTiles(); }, cam: k => { ride.k = k; updateBoatNow(); cam(k); } });
const updateBoatNow = () => { const r = ride; boat.position.x = lerp(r.a[0], r.b[0], r.k); boat.position.z = lerp(r.a[1], r.b[1], r.k); boat.rotation.y = Math.atan2(r.b[0] - r.a[0], r.b[1] - r.a[1]); };

/* ---- crossing ---- */
function crossing() {
  fade(() => {
    board(false); snd.place('sea'); const tall = camera.aspect < 1;
    playFilm([
      { sec: 5.4, txt: t(F.free ? 'S.cross1h' : 'S.cross1'), ...leg(11, -13, 9.6, -28, view(V3(16.6, 1.75, -7), V3(15.4, 2.5, -10.5), V3(9.4, .9, -17), V3(6.6, 4.4, -40), 38, 42)) },
      { sec: 6, who: 'Tomeu', txt: t('S.cross2'), ...leg(-4, -150, -9, -164, deckView(V3(1.2, 1.74, -2.5), V3(1.08, 1.68, -2.3), V3(-.14, 1.0, .25), V3(-.14, 1.06, .25), 42, 39)) },
      { sec: 5.6, txt: t('S.cross3'), ...leg(-16, -290, -20, -304, deckView(V3(4.4, 1.35, -7.6), V3(3.3, 1.05, -9.4), V3(-.7, 2, 6), V3(-.7, 4.6, 12), 40, 46)) },
      { sec: 5, who: 'Tomeu', txt: t('S.cross4'), ...leg(-30, -392, -33, -404, deckView(V3(-2.5, 1.95, -6.9), V3(-1.9, 1.6, -5.9), V3(0, 1.9, 8), V3(0, 3.4, 12), 42, 48)) }
    ], () => fade(() => { unboard(); endFilm(); toCave(); discover('cave'); say(null, t('S.enterCave')); save(); refreshWhere(); }));
  });
}

/* ---- the arch ---- */
// the third stone: the wall sinks, light pours out, and somebody large looks round the corner
function openArch() {
  hideSheet(); CAVE.t0 = clock.elapsedTime + .7; const p = player.root.position; p.set(.4, .5, .9); player.root.rotation.y = Math.PI - .5; if (F.free) { dog.root.position.set(-.9, .5, 1.5); dog.root.rotation.y = Math.PI - .5; } snd.play('arch'); setTimeout(() => snd.play('keeper'), 3600);
  const a = view(V3(5.2, 2, 2.4), V3(4.6, 2.2, 2.9), V3(3, 3.1, -5.4), V3(3, 2.6, -5.4), 46), b = view(V3(1.2, 1.5, 3.9), V3(1.7, 1.75, 2.6), V3(3, 2.1, -5), V3(3, 1.7, -3), 48, 42);
  playFilm([{ txt: t('S.stoneOpen'), sec: 3.6, cam: (k, s) => { a(k); const q = s > .6 && !CALM ? .02 : 0; camera.position.x += Math.sin(s * 71) * q; camera.position.y += Math.sin(s * 83) * q; } }, { txt: t('S.stoneOpen2'), sec: 6, cam: b }], () => { endFilm(); CAVE.t0 = -99; p.set(3, .5, .4); player.root.rotation.y = Math.PI; snapCam(); save(); });
}

/* ---- the way home, then the end card ---- */
function wayHome() {
  fade(() => {
    if (active === cave) enterWorld(8, 8); setNight(1); board(true); snd.place('night'); const free = !!F.free;
    playFilm([
      { sec: 6.6, txt: t('endP2'), ...leg(-34, -330, -31, -316, deckView(V3(3.9, 1.5, 6.8), V3(3.1, 1.4, 6.3), V3(-.7, 1.7, -4), V3(-1.1, 2.9, -8), 46, 44)) },
      free ? { sec: 6.4, txt: t('endHappy'), ...leg(-22, -250, -19.5, -238, deckView(V3(2.75, 2.0, .35), V3(2.35, 1.85, .22), V3(0, .5, .06), V3(0, .56, .04), 42, 40)) }
        : { sec: 6.4, txt: t('endNoHappy'), start() { ride.a = [-22, -250]; ride.b = [-19.5, -238]; const d = dog.root.position; camera.position.set(d.x + 3, d.y + 1.3, d.z + 3.4); cullTiles(); snd.play('bark'); }, cam: k => { const d = dog.root.position; view(V3(d.x + 1.9, d.y + .9, d.z + 3.3), V3(d.x + 1.5, d.y + .8, d.z + 2.7), V3(d.x - .4, d.y + 1.2, d.z - 1), V3(d.x - .6, d.y + 1.7, d.z - 2), 44)(k); } }
    ], () => fade(() => { unboard(); endFilm(); player.root.position.set(8, groundY(8, 8), 8); if (free) placeAt(dog.root, 6.5, 9); S.scene = 'world'; snapCam(); showEnd(); save(); }));
  });
}
$('#stay').onclick = () => { closeAll(); setNight(0); STATE = 'play'; body.classList.remove('menu'); lastWhere = ''; refreshWhere(); snapCam(); save(); canvas.focus(); };
// night: stars, moon, cool light
let hemi, fill;
function setNight(k) {
  sky.material.uniforms.night.value = k; sunLight.color.set(k ? '#a9c0ea' : '#ffbe82'); sunLight.intensity = k ? 1.5 : 4.2; hemi.intensity = k ? .75 : 2; hemi.color.set(k ? '#6f8fc4' : '#b7b4e0'); hemi.groundColor.set(k ? '#4a3220' : '#9a7656'); fill.intensity = k ? .12 : .8; world.environmentIntensity = k ? .14 : 1; world.fog.color.set(k ? 0x15233a : 0xe0a07c);
  const u = water.material.uniforms; u.sunColor.value.set(k ? 0x9fb8dd : 0xffd2a0); u.sunDirection.value.copy(k ? MOON : SUN); u.waterColor.value.set(k ? 0x02101c : 0x082f45); lightFrom(k ? MOON : SUN); renderer.shadowMap.needsUpdate = true;
}
