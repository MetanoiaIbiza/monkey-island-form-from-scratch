// node n_stride.js: how fast the standing foot moves back when the swing of the legs is made larger (A.far) and the clip runs at its natural pace. Gives the numbers for GAIT.gain in duo.js
const { robot } = require('./g_robot.js'), { log, save } = require('./g_lib.js');
(async () => {
  const R = await robot({ name: 'x', save: (save || (x => x))({ metTomeu: 1 }, [], { p: [6, 12] }) }), { ev } = R; await R.tap('#mContinue'); await R.close();
  const r = await ev(() => {
    const V = __g.player.root.position.constructor, q = a => a.sort((x, y) => x - y)[a.length >> 1], out = [];
    const go = (A, feet, far, v0) => { const o = A.root, rot = o.rotation.y, L = feet.map(n => o.getObjectByName(n) || o.getObjectByName(n.replace('.', ''))).filter(Boolean), rec = L.map(() => []), dt = 1 / 240; o.rotation.y = 0; A.far = far; const G = v0 * (1 + (far - 1)); for (let i = 0; i < 90; i++) A.anim(1 / 60, G); let top = -9, low = 9; const n0 = A.root.getObjectByName(A.kind === 'hero' ? 'pelvis' : 'hips'), p = new V();
      for (let i = 0; i < 740; i++) { A.anim(dt, G); o.updateMatrixWorld(true); L.forEach((b, k) => rec[k].push(b.getWorldPosition(new V()))); n0.getWorldPosition(p); top = Math.max(top, p.y); low = Math.min(low, p.y); } o.rotation.y = rot; const ts = A.acts.run.timeScale; A.far = 0;
      const v = rec.map(P => { const lo = Math.min(...P.map(p => p.y)), h = (Math.max(...P.map(p => p.y)) - lo) * .12, s = []; for (let i = 1; i < P.length; i++) if (P[i].y < lo + h && P[i - 1].y < lo + h && P[i].z < P[i - 1].z) s.push((P[i - 1].z - P[i].z) / dt); return [q(s) / ts, s.length / P.length]; });
      return [far, +(v.reduce((s, x) => s + x[0], 0) / v.length / v0).toFixed(2), 'on the ground ' + Math.round(100 * v.reduce((s, x) => s + x[1], 0) / v.length) + '%', 'hips ' + low.toFixed(2) + '..' + top.toFixed(2)]; };
    for (const far of [1, 1.2, 1.4, 1.6]) out.push(['hero', ...go(__g.player, ['ball_l', 'ball_r'], far, 3.56)]); for (const far of [1, 1.2, 1.4, 1.5]) out.push(['dog', ...go(__g.dog, ['fpaw.L', 'fpaw.R', 'hpaw.L', 'hpaw.R'], far, 4.5)]); return out; });
  for (const x of r) log(x.join('  ')); await R.b.close();
})().catch(e => { console.log('FAILED', e.stack.slice(0, 900)); process.exit(1); });
