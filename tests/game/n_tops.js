// node n_tops.js      every roof and block one can stand on (game/gfx/tops.js): does the drawn world lie where the feet stand?
const { open, log, book } = require('./g_lib.js');
(async () => { const B = book('tops'), g = await open({ w: 480, h: 320, draw: false }), { p } = g; log('loaded');
  const r = await p.evaluate(() => { const { THREE, world, SOLIDS } = __g, ms = []; world.updateMatrixWorld(true);
    world.traverse(o => { if (!o.isMesh || o.isSkinnedMesh || !o.geometry.attributes.position) return; let b; if (o.isInstancedMesh) { o.computeBoundingBox(); o.computeBoundingSphere(); b = o.boundingBox.clone().applyMatrix4(o.matrixWorld); } else { o.geometry.computeBoundingBox(); b = o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld); } ms.push({ o, b }); });
    const ray = new THREE.Raycaster(); ray.layers.enableAll();
    return SOLIDS.filter(s => s.top).map(s => { const pts = s.r ? [[0, 0], [.6, 0], [-.6, 0], [0, .6], [0, -.6]].map(([a, b]) => [s.x + a * s.r, s.z + b * s.r]) : [[0, 0], [.7, 0], [-.7, 0], [0, .7], [0, -.7]].map(([a, b]) => { const u = a * s.hw, v = b * s.hd; return [s.x + u * s.c + v * s.s, s.z - u * s.s + v * s.c]; });
      const off = pts.map(([x, z]) => { let best = 99; for (const { o, b } of ms) { if (x < b.min.x || x > b.max.x || z < b.min.z || z > b.max.z) continue; ray.set(new THREE.Vector3(x, 80, z), new THREE.Vector3(0, -1, 0)); for (const q of ray.intersectObject(o, false)) { const d = q.point.y - s.y; if (Math.abs(d) < Math.abs(best)) best = d; } } return +best.toFixed(2); });
      return { x: +s.x.toFixed(1), z: +s.z.toFixed(1), off }; }); });
  log(r.length, 'tops'); B.is(r.length >= 30, 'all tops found their walls', r.length); for (const s of r) { const bad = s.off.filter(d => Math.abs(d) > .25).length; if (bad) log(JSON.stringify(s)); B.is(bad <= 1 && Math.abs(s.off[0]) < .25, 'feet stand on the drawn top at ' + s.x + ' ' + s.z, s.off); }
  B.end(g.bad()); await g.close(); })().catch(e => { console.log('FAILED', e.stack.slice(0, 900)); process.exit(1); });
