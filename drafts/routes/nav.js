/* Solid things and walking routes.
   Everything is flat 2D (x, z): round obstacles and turned boxes. Routes are found on a 1.25 m grid that is measured only where needed. */
export function makeNav({ height, inside, x0, x1, z0, z1, maxSlope = 1 }) {
  const CELL = 1.25, W = Math.ceil((x1 - x0) / CELL), D = Math.ceil((z1 - z0) / CELL), R = .34;
  const round = [], boxes = [], hash = new Map(), key = (i, j) => i * 4096 + j, B = 6;

  function put(o, r) { for (let i = Math.floor((o.x - r) / B); i <= Math.floor((o.x + r) / B); i++) for (let j = Math.floor((o.z - r) / B); j <= Math.floor((o.z + r) / B); j++) { const k = key(i + 500, j + 500); if (!hash.has(k)) hash.set(k, []); hash.get(k).push(o); } }
  const near = (x, z) => hash.get(key(Math.floor(x / B) + 500, Math.floor(z / B) + 500)) || [];
  function addRound(x, z, r, opt = {}) { const o = { x, z, r, ...opt }; round.push(o); put(o, r + R + .1); return o; }
  // half sizes w, d; a = turn around the vertical axis, same sense as Object3D.rotation.y
  function addBox(x, z, w, d, a = 0, opt = {}) { const o = { box: true, x, z, w, d, c: Math.cos(a), s: Math.sin(a), ...opt }; boxes.push(o); put(o, Math.hypot(w, d) + R + .1); return o; }

  // distance outside (+) or inside (-) an obstacle, with the push direction
  function clear(o, x, z, out) {
    const dx = x - o.x, dz = z - o.z;
    if (!o.box) { const l = Math.hypot(dx, dz) || 1e-4; out[0] = dx / l; out[1] = dz / l; return l - o.r; }
    const lx = dx * o.c - dz * o.s, lz = dx * o.s + dz * o.c, qx = Math.abs(lx) - o.w, qz = Math.abs(lz) - o.d; let nx, nz, d;
    if (qx > 0 && qz > 0) { d = Math.hypot(qx, qz); nx = Math.sign(lx) * qx / d; nz = Math.sign(lz) * qz / d; } else if (qx > qz) { d = qx; nx = Math.sign(lx) || 1; nz = 0; } else { d = qz; nx = 0; nz = Math.sign(lz) || 1; }
    out[0] = nx * o.c + nz * o.s; out[1] = -nx * o.s + nz * o.c; return d;
  }
  const n = [0, 0];
  function push(x, z, r = R) { for (let k = 0; k < 3; k++) { let moved = false; for (const o of near(x, z)) { if (o.off && o.off()) continue; const d = clear(o, x, z, n); if (d < r - .001) { x += n[0] * (r - d); z += n[1] * (r - d); moved = true; } } if (!moved) break; } return [x, z]; }
  function blocked(x, z, r = R) { for (const o of near(x, z)) { if (o.off && o.off()) continue; if (clear(o, x, z, n) < r) return true; } return false; }
  // tall things stop the camera
  function hidesCamera(x, y, z) { for (const o of near(x, z)) if (o.top !== undefined && y < o.top && y > (o.bottom ?? -1e9) && clear(o, x, z, n) < .3) return true; return false; }

  /* ---- routes (A*) ---- */
  const free = new Int8Array(W * D), hs = new Float32Array(W * D), g = new Float32Array(W * D), from = new Int32Array(W * D), stamp = new Int32Array(W * D), shut = new Int32Array(W * D); let run = 0;
  const X = i => x0 + (i + .5) * CELL, Z = j => z0 + (j + .5) * CELL, cellOf = (x, z) => [Math.max(0, Math.min(W - 1, Math.floor((x - x0) / CELL))), Math.max(0, Math.min(D - 1, Math.floor((z - z0) / CELL)))];
  function open(i, j) { const k = j * W + i; if (!free[k]) { const x = X(i), z = Z(j); hs[k] = height(x, z); free[k] = inside(x, z) && !blocked(x, z, R + .12) ? 1 : -1; } return free[k] === 1; }
  function nearestOpen(i, j) { if (open(i, j)) return [i, j]; for (let r = 1; r < 9; r++) { let best = null, bd = 1e9; for (let a = -r; a <= r; a++) for (let b = -r; b <= r; b++) { if (Math.max(Math.abs(a), Math.abs(b)) !== r) continue; const u = i + a, v = j + b; if (u < 0 || v < 0 || u >= W || v >= D || !open(u, v)) continue; const d = a * a + b * b; if (d < bd) { bd = d; best = [u, v]; } } if (best) return best; } return null; }
  function lineFree(ax, az, bx, bz) { const L = Math.hypot(bx - ax, bz - az), m = Math.ceil(L / .5); let h = height(ax, az); for (let k = 1; k <= m; k++) { const x = ax + (bx - ax) * k / m, z = az + (bz - az) * k / m; if (!inside(x, z) || blocked(x, z, R + .06)) return false; const h2 = height(x, z); const sl = (h2 - h) / (L / m); if (sl > maxSlope || sl < -1.6) return false; h = h2; } return true; }
  function route(ax, az, bx, bz) {
    if (lineFree(ax, az, bx, bz)) return [[bx, bz]];
    const s = nearestOpen(...cellOf(ax, az)), e = nearestOpen(...cellOf(bx, bz)); if (!s || !e) return null; run++;
    const S = s[1] * W + s[0], E = e[1] * W + e[0], heap = [[0, S]]; g[S] = 0; from[S] = -1; stamp[S] = run;
    const up = (q) => { let i = heap.push(q) - 1; while (i) { const p = (i - 1) >> 1; if (heap[p][0] <= q[0]) break; heap[i] = heap[p]; i = p; } heap[i] = q; };
    const pop = () => { const t = heap[0], q = heap.pop(); if (heap.length) { let i = 0; for (;;) { let c = i * 2 + 1; if (c >= heap.length) break; if (c + 1 < heap.length && heap[c + 1][0] < heap[c][0]) c++; if (heap[c][0] >= q[0]) break; heap[i] = heap[c]; i = c; } heap[i] = q; } return t; };
    let found = false, guard = 0;
    while (heap.length && guard++ < 60000) { const [, k] = pop(); if (shut[k] === run) continue; shut[k] = run; if (k === E) { found = true; break; } const i = k % W, j = (k / W) | 0;
      for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) { if (!a && !b) continue; const u = i + a, v = j + b; if (u < 0 || v < 0 || u >= W || v >= D) continue; const q = v * W + u; if (shut[q] === run || !open(u, v)) continue; if (a && b && (!open(i, v) || !open(u, j))) continue;
        const l = (a && b ? 1.4142 : 1) * CELL, sl = (hs[q] - hs[k]) / l; if (sl > maxSlope * .92 || sl < -1.5) continue; const c = g[k] + l * (1 + Math.max(0, sl) * 1.6 + Math.max(0, -sl) * .5); if (stamp[q] !== run || c < g[q]) { stamp[q] = run; g[q] = c; from[q] = k; const dx = Math.abs(u - e[0]), dz = Math.abs(v - e[1]); up([c + (Math.max(dx, dz) + .4142 * Math.min(dx, dz)) * CELL, q]); } } }
    if (!found) return null;
    const raw = []; for (let k = E; k !== -1; k = from[k]) raw.push([X(k % W), Z((k / W) | 0)]); raw.reverse(); if (!blocked(bx, bz) && inside(bx, bz)) raw.push([bx, bz]);
    const out = []; let cx = ax, cz = az, i = 0; while (i < raw.length) { let f = i; for (let k = Math.min(raw.length - 1, i + 28); k > i; k--) if (lineFree(cx, cz, raw[k][0], raw[k][1])) { f = k; break; } out.push(raw[f]); [cx, cz] = raw[f]; i = f + 1; } return out;
  }
  return { addRound, addBox, push, blocked, hidesCamera, route, reset: () => free.fill(0), round, boxes };
}
