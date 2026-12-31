// Folds of cloth. The picture of a garment is its sewing pattern laid flat, so it is woven here as a fine net of threads. The coarse garment of the game is put into a pose,
// the net has to follow it within a few millimetres, and its threads keep their length: where the pose leaves too little room the net folds by itself, as cloth does.
// From coarse to fine (large folds first). Result for every knot: height over the garment and direction of the surface, both seen from the garment.
const hyp = Math.hypot;
// knots of the net: for each the triangle it lies in. keep(p): which triangles count (both legs can lie on the same piece of the picture)
export function net(part, rest, N, keep = () => true) {
  const tri = new Int32Array(N * N).fill(-1), w1 = new Float32Array(N * N), w2 = new Float32Array(N * N), { UV, I } = part, P = rest.P;
  for (let t = 0; t < I.length; t += 3) { const [a, b, c] = [I[t], I[t + 1], I[t + 2]]; if (!keep([(P[a * 3] + P[b * 3] + P[c * 3]) / 3, (P[a * 3 + 1] + P[b * 3 + 1] + P[c * 3 + 1]) / 3, (P[a * 3 + 2] + P[b * 3 + 2] + P[c * 3 + 2]) / 3], [(UV[a * 2] + UV[b * 2] + UV[c * 2]) / 3, (UV[a * 2 + 1] + UV[b * 2 + 1] + UV[c * 2 + 1]) / 3])) continue;
    const A = [UV[a * 2] * N - .5, UV[a * 2 + 1] * N - .5], B = [UV[b * 2] * N - .5, UV[b * 2 + 1] * N - .5], C = [UV[c * 2] * N - .5, UV[c * 2 + 1] * N - .5], d = (B[0] - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (B[1] - A[1]); if (Math.abs(d) < 1e-9) continue;
    for (let y = Math.max(0, Math.floor(Math.min(A[1], B[1], C[1]) - 1)); y <= Math.min(N - 1, Math.ceil(Math.max(A[1], B[1], C[1]) + 1)); y++) for (let x = Math.max(0, Math.floor(Math.min(A[0], B[0], C[0]) - 1)); x <= Math.min(N - 1, Math.ceil(Math.max(A[0], B[0], C[0]) + 1)); x++) {
      const u = ((x - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (y - A[1])) / d, v = ((B[0] - A[0]) * (y - A[1]) - (x - A[0]) * (B[1] - A[1])) / d; if (u < -1e-4 || v < -1e-4 || u + v > 1.0001) continue; const k = y * N + x; tri[k] = t; w1[k] = u; w2[k] = v; } }
  return { N, tri, w1, w2, part };
}
export function lay(g, F, dim = 3) { const { N, tri, w1, w2, part: { I } } = g, o = new Float32Array(N * N * dim); for (let k = 0; k < N * N; k++) { const t = tri[k]; if (t < 0) continue; const a = I[t], b = I[t + 1], c = I[t + 2], v = w1[k], w = w2[k], u = 1 - v - w; for (let d = 0; d < dim; d++) o[k * dim + d] = F[a * dim + d] * u + F[b * dim + d] * v + F[c * dim + d] * w; } return o; }
const unit = (V, i) => { const l = hyp(V[i], V[i + 1], V[i + 2]) || 1; V[i] /= l; V[i + 1] /= l; V[i + 2] /= l; };
// two edges of the pattern that are sewn together: knots that lie at the same place on the body but far apart in the picture
function seams(g, B, apart, near) {
  const { N, tri } = g, edge = []; for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const k = y * N + x; if (tri[k] < 0) continue; if (x === 0 || y === 0 || x === N - 1 || y === N - 1 || tri[k - 1] < 0 || tri[k + 1] < 0 || tri[k - N] < 0 || tri[k + N] < 0) edge.push(k); }
  const pairs = [], cell = new Map(), key = (a, b, c) => a + ',' + b + ',' + c, S = near; for (const k of edge) { const q = key(...[0, 1, 2].map(d => Math.floor(B[k * 3 + d] / S))); if (!cell.has(q)) cell.set(q, []); cell.get(q).push(k); }
  for (const k of edge) { const c = [0, 1, 2].map(d => Math.floor(B[k * 3 + d] / S)); let best = -1, bd = near; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (let e = -1; e < 2; e++) for (const j of cell.get(key(c[0] + a, c[1] + b, c[2] + e)) || []) { if (hyp(k % N - j % N, (k / N | 0) - (j / N | 0)) < apart * N) continue; const d = hyp(B[k * 3] - B[j * 3], B[k * 3 + 1] - B[j * 3 + 1], B[k * 3 + 2] - B[j * 3 + 2]); if (d < bd) { bd = d; best = j; } } if (best >= 0) pairs.push(k, best); }
  return pairs;
}
// takes the edges of the coarse triangles away (a mean over so many knots on each side, only inside the piece of cloth)
function round(F, g, list, w) { if (w < 1) return; const { N, tri } = g, was = F.slice(); for (const step of [1, N]) { const src = step === 1 ? was : F.slice(); for (const k of list) for (let d = 0; d < 3; d++) { let s = src[k * 3 + d], n = 1; for (let i = 1; i <= w; i++) { const a = k + i * step, b = k - i * step; if (a >= N * N || b < 0 || tri[a] < 0 || tri[b] < 0) break; if (step === 1 && ((a / N | 0) !== (k / N | 0) || (b / N | 0) !== (k / N | 0))) break; s += src[a * 3 + d] + src[b * 3 + d]; n += 2; } F[k * 3 + d] = s / n; } } }
/* rest, pose: { P, N } of the garment (points and directions). o: sizes [N, N, ...] of the nets, slack(p, uv) -> [along u, along v] extra length of thread (.02 = 2 %), room(p, uv) -> [in, out] metres,
   bend: [[reach in knots, how much the cloth resists sharp folds 0..1], ...], smooth: metres over which the coarse garment is rounded first, pull: gravity (metres per round), seed */
export function fold(part, rest, pose, o) {
  let last = null, s = o.seed || 1; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (const [level, N] of o.sizes.entries()) {
    const g = net(part, rest, N, o.keep), { tri } = g, R = lay(g, rest.P), B = lay(g, pose.P), M = lay(g, pose.N), UV = lay(g, part.UV, 2), n = N * N, X = new Float32Array(n * 3), lo = new Float32Array(n), hi = new Float32Array(n), list = []; for (let k = 0; k < n; k++) if (tri[k] >= 0) { list.push(k); unit(M, k * 3); } for (const F of [R, B, M]) round(F, g, list, Math.round((o.smooth ?? .012) * N / (o.metre || 1))); for (const k of list) unit(M, k * 3);
    const su = new Float32Array(n), sv = new Float32Array(n); for (const k of list) { const p = [R[k * 3], R[k * 3 + 1], R[k * 3 + 2]], uv = [UV[k * 2], UV[k * 2 + 1]]; [su[k], sv[k]] = o.slack(p, uv); [lo[k], hi[k]] = o.room(p, uv); }
    // start: what the coarser net has found, plus a breath of chance
    const amp = (o.chance ?? .0012) * (level > (o.free ?? 1) ? 0 : 1); { const F = 9, grid = Float32Array.from({ length: (N / F + 3 | 0) ** 2 }, () => rnd() - .5), W = N / F + 3 | 0; for (const k of list) { const x = k % N, y = k / N | 0; let h; if (last) { const q = last.N / N, X0 = (x + .5) * q - .5, Y0 = (y + .5) * q - .5; let sum = 0, a = 0; for (let j = 0; j < 2; j++) for (let i = 0; i < 2; i++) { const xi = Math.floor(X0) + i, yi = Math.floor(Y0) + j; if (xi < 0 || yi < 0 || xi >= last.N || yi >= last.N) continue; const kk = yi * last.N + xi; if (last.tri[kk] < 0) continue; const w = (1 - Math.abs(X0 - xi)) * (1 - Math.abs(Y0 - yi)) + 1e-6; sum += w * last.h[kk]; a += w; } h = a ? sum / a : 0; } else h = 0; const gx = x / F, gy = y / F, i = gx | 0, j = gy | 0, u = gx - i, v = gy - j; h += amp / (level + 1) * 2 * ((grid[j * W + i] * (1 - u) + grid[j * W + i + 1] * u) * (1 - v) + (grid[(j + 1) * W + i] * (1 - u) + grid[(j + 1) * W + i + 1] * u) * v); for (let d = 0; d < 3; d++) X[k * 3 + d] = B[k * 3 + d] + M[k * 3 + d] * h; } }
    const E = [], len = (a, b) => hyp(R[a * 3] - R[b * 3], R[a * 3 + 1] - R[b * 3 + 1], R[a * 3 + 2] - R[b * 3 + 2]); // [a, b, length, stiffness against stretch, against pressing together]
    const link = (a, b, m, ks, kc) => { if (b < 0 || b >= n || tri[a] < 0 || tri[b] < 0) return; const L = len(a, b); if (L > 3.5 * m[2] * (o.metre || 1) / N) return; E.push(a, b, L * (1 + m[0] * (su[a] + su[b]) / 2 + m[1] * (sv[a] + sv[b]) / 2), ks, kc); };
    for (const k of list) { const x = k % N, y = k / N | 0; if (x < N - 1) link(k, k + 1, [1, 0, 1], .5, .45); if (y < N - 1) link(k, k + N, [0, 1, 1], .5, .45); if (x < N - 1 && y < N - 1) { link(k, k + N + 1, [.5, .5, 1.4], .2, .12); link(k + 1, k + N, [.5, .5, 1.4], .2, .12); } for (const [w, b] of o.bend || [[2, .2], [4, .12]]) { if (x < N - w && tri[k + (w >> 1)] >= 0) link(k, k + w, [1, 0, w], 0, b); if (y < N - w && tri[k + (w >> 1) * N] >= 0) link(k, k + w * N, [0, 1, w], 0, b); } }
    const C = Float64Array.from(E), S = seams(g, R, .02, 2.2 * (o.metre || 1) / N), T = o.side ?? .008, rounds = (o.rounds || [260, 160, 110, 80])[level];
    for (let r = 0; r < rounds; r++) {
      if (o.pull) for (const k of list) X[k * 3 + 1] -= o.pull;
      for (let q = 0; q < C.length; q += 5) { const a = C[q] * 3, b = C[q + 1] * 3, x = X[b] - X[a], y = X[b + 1] - X[a + 1], z = X[b + 2] - X[a + 2], l = Math.sqrt(x * x + y * y + z * z) || 1e-9, d = l - C[q + 2], f = (d > 0 ? C[q + 3] : C[q + 4]) * d / l * .5; X[a] += x * f; X[a + 1] += y * f; X[a + 2] += z * f; X[b] -= x * f; X[b + 1] -= y * f; X[b + 2] -= z * f; }
      for (const k of list) { const i = k * 3, x = X[i] - B[i], y = X[i + 1] - B[i + 1], z = X[i + 2] - B[i + 2]; const h0 = x * M[i] + y * M[i + 1] + z * M[i + 2], E0 = h0 > 0 ? hi[k] : lo[k], q0 = Math.min(1.5, Math.abs(h0) / (E0 + 1e-6)), h = Math.sign(h0) * E0 * q0 * (1 - .12 * q0 * q0 * q0);      // the further out, the stronger the way back: folds get round backs, no flat ones
        let tx = x - M[i] * h0, ty = y - M[i + 1] * h0, tz = z - M[i + 2] * h0; const l = Math.sqrt(tx * tx + ty * ty + tz * tz), m = (l > T ? T / l : 1) * .97; X[i] = B[i] + M[i] * h + tx * m; X[i + 1] = B[i + 1] + M[i + 1] * h + ty * m; X[i + 2] = B[i + 2] + M[i + 2] * h + tz * m; }
      for (let q = 0; q < S.length; q += 2) { const a = S[q] * 3, b = S[q + 1] * 3; const ha = (X[a] - B[a]) * M[a] + (X[a + 1] - B[a + 1]) * M[a + 1] + (X[a + 2] - B[a + 2]) * M[a + 2], hb = (X[b] - B[b]) * M[b] + (X[b + 1] - B[b + 1]) * M[b + 1] + (X[b + 2] - B[b + 2]) * M[b + 2], e = (hb - ha) * .25; for (let d = 0; d < 3; d++) { X[a + d] += M[a + d] * e; X[b + d] -= M[b + d] * e; } }
    }
    const h = new Float32Array(n); for (const k of list) { const i = k * 3; h[k] = (X[i] - B[i]) * M[i] + (X[i + 1] - B[i + 1]) * M[i + 1] + (X[i + 2] - B[i + 2]) * M[i + 2]; }
    last = { N, tri, h, X, B, M, R, UV, list, net: g };
  }
  return last;
}
// the directions of the folded surface, seen from the garment: [x along u, y against v, z] for every knot, as glTF wants it
export function lean(f) {
  const { N, tri, X, B, M, list } = f, out = new Float32Array(N * N * 3), D = (A, k, s) => { const a = tri[k + s] >= 0 ? k + s : k, b = k - s >= 0 && tri[k - s] >= 0 ? k - s : k; return [0, 1, 2].map(d => A[a * 3 + d] - A[b * 3 + d]); }, cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], nrm = a => { const l = hyp(...a) || 1; return a.map(v => v / l); };
  for (const k of list) { const m = [M[k * 3], M[k * 3 + 1], M[k * 3 + 2]]; let bu = D(B, k, 1), bv = D(B, k, N); if (hyp(...bu) < 1e-7 || hyp(...bv) < 1e-7) { out[k * 3 + 2] = 1; continue; } const n0 = nrm(cross(bu, bv)), side = dot(n0, m) < 0 ? -1 : 1, n1 = nrm(cross(D(X, k, 1), D(X, k, N))).map(v => v * side), nb = n0.map(v => v * side);
    let t = nrm(bu), b = nrm(bv.map((v, d) => v - t[d] * dot(bv, t))); out[k * 3] = dot(n1, t) - dot(nb, t); out[k * 3 + 1] = -(dot(n1, b) - dot(nb, b)); out[k * 3 + 2] = Math.max(.15, dot(n1, nb)); }
  return out;
}
