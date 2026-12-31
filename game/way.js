// The way around walls and water: whoever is sent somewhere by a tap also gets there when a house stands in between. Pure maths, no drawing.
//   near           how close to the goal is close enough
//   at(x, z)       height of the ground there, NaN where nobody can stand
//   climb(x, z)    how steep one can go up there (metres per metre)
//   wide           if the way is not found close by, look again further around: some yards have their only gate on the far side. May be a list of footpaths [[x, z], ...]:
//                  a place high above, with a cliff in between, is only reached by one of them, and so is the coast from up there
// Returns the corners of the way [{ x, z }, ...], or null when the straight line is free or nothing better can be found.
const PIECE = .3;
export function findWay(from, to, near, at, climb, wide = false) {
  const a = search(from, to, near, at, climb, 14, 14000, 7000); if (!wide || a.there) return a.way;
  const long = wide.length && gap(from, to) > REACH && !(a.way && gap(a.way[a.way.length - 1], to) < near + 3), up = long && byPath(from, to, near, at, climb, wide, true); if (up) return up;
  let stand = false; for (let k = 0; k < 9 && !stand; k++) { const l = k ? near * .9 : 0, y = at(to.x + Math.sin(k * .785) * l, to.z + Math.cos(k * .785) * l); stand = y === y; }      // nobody can stand there: no need to look for a way
  const b = stand && search(from, to, near, at, climb, 32, 26000, 26000); return b && b.there ? b.way : long && byPath(from, to, near, at, climb, wide, false) || a.way;
}
// By a footpath, up from the coast to a goal near its end or down from there: to where one steps on it, along it, and on from its other end. Null if that does not work either
const REACH = 26, gap = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
function byPath(from, to, near, at, climb, paths, up) {
  const end = P => P[P.length - 1], P = paths.flatMap(P => { const Q = P.map(([x, z]) => ({ x, z })); return [Q, Q.slice().reverse()]; }).find(P => up ? gap(end(P), to) < REACH && gap(end(P), from) > REACH : gap(P[0], from) < REACH && gap(P[0], to) > REACH && gap(end(P), to) < gap(P[0], to)); if (!P) return null;
  for (const i of P.map((q, i) => i).sort((a, b) => gap(P[a], from) - gap(P[b], from)).slice(0, 3)) {      // from the nearest point of it. A rock may stand before that one, then from the next
    if (gap(P[i], from) > 130) return null; const way = []; let here = from, ok = true;
    for (const q of P.slice(i)) { if (gap(here, q) < 1.2) continue; const s = search(here, q, 1.2, at, climb, 14, 14000, 7000); if (!s.there) { ok = false; break; } way.push(...(s.way || [q])); here = end(way); } if (!ok) continue;
    const s = search(here, to, near, at, climb, 14, 14000, 7000); if (s.way) way.push(...s.way); if (s.there || !up || gap(end(way), to) < near + 4) return way;      // down on the coast the rest of a long way may stay open
  }
  return null;
}
// M: how far around both to look, `most`: into how many cells to cut that, `last`: how many of them to try. there: the way leads to the goal
function search(from, to, near, at, climb, M, most, last) {
  // a grid around both. A cell is an edge when a neighbour is blocked or lies much lower: ways keep away from edges if they can
  const x0 = Math.min(from.x, to.x) - M, z0 = Math.min(from.z, to.z) - M, w = Math.abs(from.x - to.x) + 2 * M, d = Math.abs(from.z - to.z) + 2 * M, c = Math.max(.5, Math.sqrt(w * d / most)), nx = Math.ceil(w / c) + 1, nz = Math.ceil(d / c) + 1, n = nx * nz;
  const X = i => x0 + (i % nx) * c, Z = i => z0 + (i / nx | 0) * c, height = new Float32Array(n), known = new Uint8Array(n), edges = new Uint8Array(n), steep = new Float32Array(n);
  const h = i => { if (!known[i]) { known[i] = 1; height[i] = at(X(i), Z(i)); } return height[i]; };
  const edge = i => { if (!edges[i]) { edges[i] = 1; const a = i % nx, b = i / nx | 0, me = h(i); for (let u = -1; u < 2; u++) for (let v = -1; v < 2; v++) { const p = a + u, q = b + v; if ((u || v) && p >= 0 && q >= 0 && p < nx && q < nz) { const o = h(q * nx + p); if (!(me - o < .55)) edges[i] = 2; } } } return edges[i] === 2; };
  const cell = (x, z) => Math.round((z - z0) / c) * nx + Math.round((x - x0) / c), ok = (h0, h1, l, x, z) => h1 <= h0 || h1 - h0 < l * climb(x, z), up = i => steep[i] || (steep[i] = climb(X(i), Z(i)));
  // is the straight line free? `edgy`: how many pieces of it may lie in edge cells
  const free = (a, b, stop, edgy) => {
    const l = Math.hypot(b.x - a.x, b.z - a.z), m = Math.ceil((l - stop) / PIECE); let x = a.x, z = a.z, y = at(x, z);
    for (let i = 1; i <= m; i++) { const k = Math.min(1, i * PIECE / l), u = a.x + (b.x - a.x) * k, v = a.z + (b.z - a.z) * k, g = at(u, v); if (!(g === g) || y === y && !ok(y, g, PIECE, x, z)) return false; if (i * PIECE > .8 && edge(cell(u, v)) && --edgy < 0) return false; x = u; z = v; y = g; }
    return true;
  };
  if (free(from, to, near, 0)) return { way: null, there: true };
  // the shortest way through the grid (A*)
  const left = i => Math.hypot(X(i) - to.x, Z(i) - to.z), cost = new Float32Array(n).fill(1e9), back = new Int32Array(n).fill(-1), done = new Uint8Array(n), heap = [];
  const push = (i, f) => { let k = heap.length; heap.push([f, i]); while (k) { const q = (k - 1) >> 1; if (heap[q][0] <= heap[k][0]) break; [heap[q], heap[k]] = [heap[k], heap[q]]; k = q; } };
  const pop = () => { const top = heap[0], last = heap.pop(); if (heap.length) { heap[0] = last; for (let k = 0; ;) { let s = k; for (const q of [2 * k + 1, 2 * k + 2]) if (q < heap.length && heap[q][0] < heap[s][0]) s = q; if (s === k) break; [heap[s], heap[k]] = [heap[k], heap[s]]; k = s; } } return top[1]; };
  const first = cell(from.x, from.z), y0 = at(from.x, from.z); known[first] = 1; height[first] = y0 === y0 ? y0 : 0; let best = first, end = -1; cost[first] = 0; push(first, left(first));
  for (let steps = 0; heap.length && steps < last; steps++) {      // enough for every way round the houses; a place nobody can reach is given up in time
    const i = pop(); if (done[i]) continue; done[i] = 1; const l = left(i); if (l < left(best)) best = i; if (l < near) { end = i; break; }
    const a = i % nx, b = i / nx | 0, y = h(i);
    for (let u = -1; u < 2; u++) for (let v = -1; v < 2; v++) {
      if (!u && !v || a + u < 0 || b + v < 0 || a + u >= nx || b + v >= nz) continue; const j = (b + v) * nx + a + u; if (done[j]) continue;
      const s = (u && v ? 1.414 : 1) * c, y1 = h(j); if (!(y1 === y1) || y1 > y && y1 - y >= s * up(i)) continue;
      const g = cost[i] + s * (edge(j) ? 2.5 : 1); if (g >= cost[j]) continue; cost[j] = g; back[j] = i; push(j, g + left(j));
    }
  }
  if (end < 0 && left(best) > Math.hypot(from.x - to.x, from.z - to.z) - .6) return { way: null, there: false };      // no way at all: as before, straight on up to the wall
  const cells = []; for (let i = end < 0 ? best : end; i !== first && i >= 0; i = back[i]) cells.unshift({ x: X(i), z: Z(i), e: edge(i) ? 1 : 0 });
  // only the corners that are needed
  const way = []; let here = from; for (let i = 0; i < cells.length;) { let k = i; for (let j = Math.min(cells.length - 1, i + 40); j > i; j--) { let e = 0; for (let q = i; q <= j; q++) e += cells[q].e; if (free(here, cells[j], 0, e * 2)) { k = j; break; } } way.push(here = cells[k]); i = k + 1; }
  return { way: way.length ? way : null, there: end >= 0 };
}
// Can one get away from here on foot? A closed room or a gap between two walls has no way out: then the nearest place that has one, otherwise null
export function openPlace(x, z, at, climb, far = 9) {
  const c = .5, free = (x, z) => {
    const seen = new Set([0]), todo = [[0, 0, at(x, z)]]; if (!(todo[0][2] === todo[0][2])) return false;
    while (todo.length) {
      const [i, j, y] = todo.pop(); if (Math.hypot(i, j) * c > far) return true;
      for (const [u, v] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const a = i + u, b = j + v, k = a * 1000 + b; if (seen.has(k)) continue; const h = at(x + a * c, z + b * c); if (!(h === h) || h > y && h - y > c * climb(x + i * c, z + j * c)) continue; seen.add(k); todo.push([a, b, h]); }
    }
    return false;
  };
  if (free(x, z)) return null;
  for (let r = .5; r < 25; r += .5) for (let k = 0, n = Math.ceil(r * 6); k < n; k++) { const a = k / n * 6.283, u = x + Math.sin(a) * r, v = z + Math.cos(a) * r; if (free(u, v)) return { x: u, z: v }; }
  return null;
}
