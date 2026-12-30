# face.py: puts the shapes of shapes.py on every part that must follow (skin of the head, brows, lashes, beard), builds the inside of the mouth and closes the eyeballs at the back. Writes wip/face.json + .bin for pack.mjs
#   face.py [level]   level 1 = phone model: works on wip/game_m instead (see phone.mjs) and uses the simpler teeth
import sys; from shapes import *; import eyes as EY; LEVEL = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 0
INV = np.full(len(SK.pos), -1); INV[HV] = np.arange(len(HV)); HTRI = INV[HT]; HG = GID[HV]; _, WELD = np.unique(HG, return_inverse=True); HP = SK.pos[HV]
st = Store(A + '/wip/face' + ('_m' if LEVEL else '')); parts = []; STEP3 = np.array(SK.scale); q16 = lambda d: np.round(d / STEP3).astype('i2')
def norm(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
# ---------- skin of the head as a part of its own ----------
def skin_part(sh):
    N0 = vnormals(HP, HTRI, WELD); nr = SK.nor[HV]; T_ = []
    for n in NAMES:
        d = q16(sh[n]['D'][HG]); p = HP + d * STEP3; n1 = vnormals(p, HTRI, WELD); r = norm(nr + (n1 - N0)) - nr; r[(np.abs(d).sum(1) == 0) & (np.linalg.norm(r, axis=1) < .02)] = 0; r = np.round(r * 127); r[np.abs(r).max(1) < 2] = 0; T_.append(dict(POSITION=st.put(f'skin/{n}/P', d), NORMAL=st.put(f'skin/{n}/N', np.clip(r, -127, 127).astype('i1'))))
    rest = np.flatnonzero(PIECE != HEADP); i2 = np.full(len(SK.pos), -1); i2[rest] = np.arange(len(rest)); rt = SK.tri[PIECE[SK.tri[:, 0]] != HEADP]
    parts.append(dict(base=SK.node, name='hero_skin', order=st.put('skin/o', HV.astype('i4')), idx=st.put('skin/i', HTRI.ravel().astype('i4')), targets=T_, normals=True)); parts.append(dict(base=SK.node, name='hero_skin_hands', order=st.put('hands/o', rest.astype('i4')), idx=st.put('hands/i', i2[rt].ravel().astype('i4'))))
# ---------- hair cards: every card sits on a triangle of the skin and moves and turns with it as one piece ----------
OUTT = HTRI[(OUT[HG][HTRI]).all(1)]; TC = HP[OUTT].mean(1); TT = cKDTree(TC)
def closest(p, a, b, c):
    ab, ac, ap = b - a, c - a, p - a; d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1); bp = p - b; d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1); cp = p - c; d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1); va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2; s = np.where(np.abs(va + vb + vc) < 1e-20, 1e-20, va + vb + vc); v, w = vb / s, vc / s
    v, w = np.clip(v, 0, 1), np.clip(w, 0, 1); k = np.maximum(v + w, 1); v, w = v / k, w / k; q = a + v[:, None] * ab + w[:, None] * ac; return q, np.stack([1 - v - w, v, w], 1), np.linalg.norm(q - p, axis=1)
def seat(p, k=16):
    """nearest place on the outer skin: triangle, weights, distance"""
    o = TT.query(p, k=k)[1]; best = [None] * 3; bd = np.full(len(p), 9.)
    tr, ww = np.zeros(len(p), int), np.zeros((len(p), 3))
    for j in range(k): t = OUTT[o[:, j]]; q, w, d = closest(p, HP[t[:, 0]], HP[t[:, 1]], HP[t[:, 2]]); m = d < bd; bd[m] = d[m]; tr[m] = o[m, j]; ww[m] = w[m]
    return tr, ww, bd
def frames(D):
    """turn of every skin triangle (polar part of its change), a little smoothed over the neighbours"""
    e = lambda P: np.stack([P[OUTT[:, 1]] - P[OUTT[:, 0]], P[OUTT[:, 2]] - P[OUTT[:, 0]], np.zeros((len(OUTT), 3))], 2); a, b = e(HP), e(HP + D[HG])
    for m in (a, b): n = np.cross(m[..., 0], m[..., 1]); m[..., 2] = n / np.sqrt(np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-14))
    F = b @ np.linalg.inv(a + 1e-12 * np.eye(3)); w = np.exp(-(NBD / .004) ** 2); F = (F[NBI] * w[..., None, None]).sum(1) / w.sum(1)[:, None, None]; u, s, v = np.linalg.svd(F); R = u @ v; R[np.linalg.det(R) < 0] = np.eye(3); return R
NBD, NBI = TT.query(TC, k=7)
def cards(p, sh, prefix, turn=1.):
    lab = comps(len(p.pos), p.tri, p.pos); n = lab.max() + 1; tr, ww, dd = seat(p.pos); o = np.lexsort((dd, lab)); first = o[np.r_[True, np.diff(lab[o]) != 0]]; root = first[lab]; tri, w = tr[root], ww[root]; c = (HP[OUTT[tri]] * w[..., None]).sum(1); T_ = []
    for k in NAMES:
        D = sh[k]['D']; m = (D[HG][OUTT[tri]] * w[..., None]).sum(1)
        if np.abs(m).max() < STEP3[0] * .5: T_.append({}); continue
        R = frames(D)[tri]; d = m + (R @ (p.pos - c)[..., None])[..., 0] - (p.pos - c); T_.append(dict(POSITION=st.put(f'{prefix}/{k}', q16(d))))
    return T_
def lash_ways(p, sh, turn=.62, off=.30e-3):
    """lashes hang on the edge of the upper lid and turn with it around the eyeball; when the lid comes down they stand off a little, so that no tip dips into the skin. -> {shape: way of the points}"""
    lab = comps(len(p.pos), p.tri, p.pos); T_ = {}; info = []
    for e in (L_, R_):
        q = CO[e.up['out3']]; o = np.argsort(e.polar(q)[0]); e.rail = (e.polar(q)[0][o], q[o], e.up['out3'][o])
    for i in range(lab.max() + 1):
        v = np.flatnonzero(lab == i); e = L_ if p.pos[v, 0].mean() > 0 else R_; rail = lambda x, e=e: np.stack([np.interp(x, e.rail[0], e.rail[1][:, j]) for j in range(3)], -1)
        if len(v) > 12: info.append((v, e, rail(np.clip(e.polar(p.pos[v])[0], e.rail[0][0], e.rail[0][-1]))))      # the dark line along the lid: every point has its own place on the edge
        else: r = v[np.argsort(cKDTree(e.rail[1]).query(p.pos[v])[0])[:2]]; info.append((v, e, np.tile(p.pos[r].mean(0), (len(v), 1))))      # one hair: moves as one piece
    for k in NAMES:
        D = sh[k]['D']; d = np.zeros_like(p.pos)
        for v, e, root in info:
            x = np.clip(e.polar(root)[0], e.rail[0][0], e.rail[0][-1]); m = np.stack([np.interp(x, e.rail[0], D[e.rail[2], j]) for j in range(3)], 1); lid = sh[k]['lid'].get(e.side); a = lid[0](x) if lid else np.zeros(len(v)); R = np.stack([rot(e.a * e.sg, -q * (turn if q < 0 else .8) * e.sg) for q in a]); w = p.pos[v] - root; g = np.clip(np.linalg.norm(w, axis=1) / .004, 0, 1); n = norm(root + m - e.c); d[v] = m + (R @ w[..., None])[..., 0] - w + n * (g * off * np.clip(-a / 20, 0, 1) * 2)[:, None]
        T_[k] = d
    return T_
def lashes(p, sh): return [dict(POSITION=st.put(f'lash/{k}', q16(d))) if np.abs(d).max() > STEP3[0] * .5 else {} for k, d in lash_ways(p, sh).items()]
# ---------- eyeballs: the front cap gets three more rings behind, so that the edge never shows when the eye turns ----------
def eyeballs():
    p = M['hero_eyes']; more = {k: [] for k in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0')}; tri = [p.tri]; n = len(p.pos); info = []
    for sd in (1, -1):
        v = np.flatnonzero(p.pos[:, 0] * sd > 0); c, r = fit_ball(p.pos[v]); t = p.tri[(p.pos[p.tri[:, 0], 0] * sd > 0)]; ed = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1); P_ = {}; key = lambda i: tuple(np.round(p.pos[i], 6)); cnt = {}
        for a, b in ed: kk = tuple(sorted((key(a), key(b)))); cnt[kk] = cnt.get(kk, 0) + 1
        bd = sorted({i for a, b in ed if cnt[tuple(sorted((key(a), key(b))))] == 1 for i in (a, b)}); uniq = {}
        for i in bd: uniq.setdefault(key(i), i)
        ids = np.array(list(uniq.values())); d = norm(p.pos[ids] - c); g = np.array([0, 0, 1.]); ang = np.arctan2(d[:, 1], d[:, 0]); o = np.argsort(ang); ids, d, ang = ids[o], d[o], ang[o]; th0 = np.degrees(np.arccos(np.clip(d[:, 2], -1, 1))); info.append((sd, c, r, len(ids), th0.min(), th0.max())); prev = ids; rr = np.linalg.norm(p.pos[ids] - c, axis=1)
        for th in (93, 110, 126):
            q = c + (r - .02e-3) * np.stack([np.sin(np.radians(th)) * np.cos(ang), np.sin(np.radians(th)) * np.sin(ang), np.full(len(ang), np.cos(np.radians(th)))], 1); raw = np.round((q - np.array(p.translation)) / np.array(p.scale)).astype('u2'); new = n + np.arange(len(ids)); n += len(ids)
            nn = norm(q - c); more['POSITION'].append(np.c_[raw, np.zeros(len(raw), 'u2')].astype('u2')); more['NORMAL'].append(nn); more['TEXCOORD_0'].append(p.T[ids]); more['JOINTS_0'].append(p.J[ids]); more['WEIGHTS_0'].append(p.W[ids])
            for a in range(len(ids)): b = (a + 1) % len(ids); tri.append([[prev[a], new[a], new[b]], [prev[a], new[b], prev[b]]])
            prev = new
    tri = [np.array(t).reshape(-1, 3) for t in tri]; allp = np.r_[p.pos, np.concatenate(more['POSITION'])[:, :3] * np.array(p.scale) + np.array(p.translation)]; add = np.concatenate(tri[1:]); c2 = np.where(allp[add[:, 0], 0][:, None] > 0, info[0][1], info[1][1]); f = np.cross(allp[add[:, 1]] - allp[add[:, 0]], allp[add[:, 2]] - allp[add[:, 0]]); flip = (f * (allp[add].mean(1) - c2)).sum(1) < 0
    f0 = np.cross(p.pos[p.tri[:, 1]] - p.pos[p.tri[:, 0]], p.pos[p.tri[:, 2]] - p.pos[p.tri[:, 0]]); c0 = np.where(p.pos[p.tri[:, 0], 0][:, None] > 0, info[0][1], info[1][1]); outw = (f0 * (p.pos[p.tri].mean(1) - c0)).sum() > 0; add[flip if outw else ~flip] = add[flip if outw else ~flip][:, ::-1]
    mo_ = dict(POSITION=st.put('eyes/P', np.concatenate(more['POSITION'])), NORMAL=st.put('eyes/N', np.concatenate(more['NORMAL']).astype('f4')), TEXCOORD_0=st.put('eyes/T', np.concatenate(more['TEXCOORD_0'])), JOINTS_0=st.put('eyes/J', np.concatenate(more['JOINTS_0'])), WEIGHTS_0=st.put('eyes/W', np.concatenate(more['WEIGHTS_0'])))
    parts.append(dict(base=p.node, more=mo_, idx=st.put('eyes/i', np.r_[p.tri, add].ravel().astype('i4')))); return info
# ---------- what the lids do to the look of the eye: a thin see-through shell in front of the balls that goes with the lids ----------
def lid_shade(sh):
    P, tri, nr, col, ways, split = EY.shade(sh, NAMES, *((11, EY.ROWS_M) if LEVEL else ())); raw = np.round((P - np.array(SK.translation)) / STEP3).astype('u2'); n = len(P); hb = M.joints.index('head')
    parts.append(dict(name='hero_lashes_shade', material='hero_lashes_shade', POSITION=st.put('shade/P', raw), NORMAL=st.put('shade/N', nr.astype('f4')), COLOR_0=st.put('shade/C', np.round(col * 255).astype('u1')), JOINTS_0=st.put('shade/J', np.tile(np.array([hb, 0, 0, 0], 'u1'), (n, 1))), WEIGHTS_0=st.put('shade/W', np.tile(np.array([255, 0, 0, 0], 'u1'), (n, 1))), idx=st.put('shade/i', tri.ravel().astype('i4')), targets=[dict(POSITION=st.put(f'shade/{k}', q16(ways[k]))) if np.abs(ways[k]).max() > STEP3[0] * .5 else {} for k in NAMES])); return n, len(tri)
# ---------- inside of the mouth ----------
def mouth(sh):
    m = T.build(LEVEL); P = m['pos']; t0, s0 = np.array(SK.translation), np.array(SK.scale); raw = np.round((P - t0) / s0).astype('u2'); W = np.unique(np.round(P, 6), axis=0, return_inverse=True)[1].ravel(); nr = vnormals(P, m['tri'], W); nr = norm(nr * (1 - m['bend'])[:, None] - np.outer(m['bend'], [0, 1, 0])); hb = M.joints.index('head'); n = len(P); T_ = []
    for k in NAMES:
        d = T.way(m, k, sh[k]['jaw'], sh[k].get('tongue'))
        T_.append(dict(POSITION=st.put(f'teeth/{k}', q16(d))) if np.abs(d).max() > 1e-6 else {})
    parts.append(dict(name='hero_teeth', material='hero_teeth', POSITION=st.put('teeth/P', raw), NORMAL=st.put('teeth/N', nr.astype('f4')), COLOR_0=st.put('teeth/C', np.c_[np.round(m['col'] * 255), np.full(n, 255)].astype('u1')), JOINTS_0=st.put('teeth/J', np.tile(np.array([hb, 0, 0, 0], 'u1'), (n, 1))), WEIGHTS_0=st.put('teeth/W', np.tile(np.array([255, 0, 0, 0], 'u1'), (n, 1))), idx=st.put('teeth/i', m['tri'].ravel().astype('i4')), targets=T_)); return n, len(m['tri'])
if __name__ == '__main__':
    sh = make(); skin_part(sh); parts.append(dict(base=M['hero_brows'].node, targets=cards(M['hero_brows'], sh, 'brow'))); parts.append(dict(base=M['hero_beard'].node, targets=cards(M['hero_beard'], sh, 'beard'))); parts.append(dict(base=M['hero_lashes'].node, targets=lashes(M['hero_lashes'], sh))); info = eyeballs(); mt = mouth(sh); ls = lid_shade(sh)
    st.meta = dict(parts=parts, targetNames=NAMES, materials={'hero_teeth': dict(pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.5), doubleSided=True), 'hero_lashes_shade': dict(pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=1), alphaMode='BLEND')}, images={'hero_A_9.webp': 'hero_A_39.webp'}); st.save(); print('eyes', [(s, np.round(c, 5).tolist(), round(r, 5), k, round(a, 1), round(b, 1)) for s, c, r, k, a, b in info], 'teeth points, triangles', mt, 'lid shade', ls)
