# phone.py: the phone model: the same points, pictures, shapes and clips, about half the triangles. Reads wip/game (the model without shapes) and wip/face_m (from "face.py 1"), writes wip/phone.json + .bin for pack.mjs
#   lid edges and lips stay whole; hair cards lose segments and some cards; everything else goes through reduce.mjs. Triangles wanted per part: GOAL
import sys, os, json, subprocess, numpy as np
from gl import *; from store import Store; from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(HERE)
SEEN = np.load(A + '/wip/seen.npz') if os.path.exists(A + '/wip/seen.npz') else {}; ALONE = dict(hero_jacket=.5, hero_shirt=.5, hero_shirt_black=.6); TUCK = dict(hero_shirt_black=.012, hero_tee=.004, hero_trousers=.005); UNDER = ('hero_boots', 'hero_trousers', 'hero_tee', 'hero_shirt_black', 'hero_straps', 'hero_chain', 'hero_pendant'); DOUBLE = ('hero_jacket', 'hero_shirt', 'hero_shirt_black', 'hero_cap', 'hero_tee', 'hero_trousers', 'hero_boots', 'hero_straps', 'hero_chain', 'hero_pendant')
GOAL = dict(hero_boots=(690, .004), hero_cap=(640, .0015), hero_chain=(360, .0015), hero_eyes=(520, .0004), hero_glasses_frame=(680, .0007), hero_glasses_lens=(120, .0002), hero_hat=(780, .003), hero_jacket=(1980, .004), hero_pendant=(330, .0011), hero_rings=(380, .0014), hero_shirt=(1770, .004), hero_shirt_black=(500, .003), hero_straps=(640, .003), hero_tee=(420, .003), hero_trousers=(1240, .005), hero_watch=(420, .0014), hero_skin=(4500, .0009), hero_skin_hands=(2700, .0008), hero_skin_island=(640, .0015), hero_skin_gala=(12, .001))
BLEND = ('hero_beard', 'hero_brows', 'hero_hair_top_soft'); BEARD, SOFT, TOP = .68, .70, .86      # share of the cards that stay
LESS = {'hero_hair_top_soft': {8: [[0, 1, 4], [0, 4, 5], [5, 4, 6], [5, 6, 7]], 10: [[0, 1, 4], [0, 4, 5], [5, 4, 8], [5, 8, 9]], 14: [[0, 1, 4], [0, 4, 5], [5, 4, 8], [5, 8, 9], [9, 8, 12], [9, 12, 13]]}, 'hero_hair_top': {9: [[0, 1, 4], [0, 4, 5], [5, 4, 8]]}}      # cards with fewer segments
OPEN = dict(hero_shirt_black=.00005, hero_tee=.012); from figure import mats; ONE = {n for n, m in mats().items() if m['one']}; HIDE = .002
G = Model(A + '/wip/game'); add = json.load(open(A + '/wip/face_m.json')); raw = open(A + '/wip/face_m.bin', 'rb').read()
def arr(k): a = add['arrays'][k]; n = int(np.prod(a['shape'])); return np.frombuffer(raw, np.dtype('<' + a['dt']), n, a['off']).reshape(a['shape'])
JOINT = ('hero_jacket', 'hero_trousers', 'hero_skin_island'); BEND = dict(hero_jacket=.3, hero_trousers=.12); FOLD = np.linalg.qr(np.random.default_rng(1).normal(size=(53, 8)))[0] * np.sqrt(53 / 8)
class Src: pass
def sources():
    """every part of the new model with all its points: old ones by number, new ones behind them"""
    out = []; byb = {}
    for q in add['parts']: byb.setdefault(q.get('base'), []).append(q)
    for p in G.parts:
        for q in byb.get(p.node, [{}]):
            s = Src(); s.p = p; s.q = q; s.name = q.get('name') or p.name; s.order = arr(q['order']).astype(int).ravel() if 'order' in q else np.arange(len(p.pos)); s.n0 = len(s.order); s.pos = p.pos[s.order]; s.nor = p.nor[s.order]; s.uv = p.uv0[s.order] if p.uv0 is not None else np.zeros((s.n0, 2)); s.more = None
            if 'more' in q:
                m = {k: arr(v) for k, v in q['more'].items()}; s.more = m; st = {k: len(v) // max(len(m['NORMAL']) // 1, 1) if v.ndim == 1 else 1 for k, v in m.items()}; P = m['POSITION'].reshape(len(m['NORMAL'].reshape(-1, 3)), -1)[:, :3]; s.pos = np.r_[s.pos, P * np.array(p.scale) + np.array(p.translation)]; s.nor = np.r_[s.nor, m['NORMAL'].reshape(-1, 3)]; s.uv = np.r_[s.uv, m['TEXCOORD_0'].reshape(len(P), -1)[:, :2] / 65535.]
            s.tri = arr(q['idx']).astype(int).reshape(-1, 3) if 'idx' in q else p.tri; s.T = q.get('targets'); s.scale = np.array(p.scale); out.append(s)
    return out, [q for q in add['parts'] if q.get('base') is None]
def cards(s, share, rows, keep=None):
    """fewer hair cards and fewer segments: rows = {points of the card: triangles out of its own points}; which cards go: those that keep says (see hair.py), or always the one with the closest neighbours"""
    c = comps(len(s.pos), s.tri); n = c.max() + 1; first = np.full(n, len(c)); np.minimum.at(first, c, np.arange(len(c))); cnt = np.bincount(c); mid = np.stack([np.bincount(c, s.pos[:, k]) for k in range(3)], 1) / cnt[:, None]; drop = 0 if keep is not None else int(round(n * (1 - share))); keep = np.ones(n, bool) if keep is None else keep
    if drop > 0:
        d, j = cKDTree(mid).query(mid, k=9); alive = keep
        for _ in range(drop): dd = np.where(alive[j[:, 1:]], d[:, 1:], .02); near = np.sort(dd, 1)[:, :3].mean(1); near[~alive] = 9; alive[np.argmin(near)] = False
    t = [s.tri[(cnt[c[s.tri[:, 0]]] == k) & keep[c[s.tri[:, 0]]]] for k in np.unique(cnt) if k not in rows]
    for k, r in rows.items(): f = first[(cnt == k) & keep]; t.append((f[:, None, None] + np.array(r)[None]).reshape(-1, 3))
    return np.concatenate(t)
def hair(src):
    """the hair on the head: first the strands, then the soft cards over what is left of them"""
    import hair as H; m = mats()['hero_hair_top_soft']; skin = next(s for s in src if s.name == 'hero_skin'); cap, st = sorted((s for s in src if s.name == 'hero_hair_top'), key=lambda s: len(s.pos)); soft = next(s for s in src if s.name == 'hero_hair_top_soft'); O = lambda s, t=None, **k: H.Obj(s.pos, s.tri if t is None else t, **k); under = [(O(skin), 'skin'), (O(cap), 'cap')]
    t = cards(st, TOP, LESS['hero_hair_top'], H.keep(O(st), under, TOP)); return {st.name: t, soft.name: cards(soft, SOFT, LESS[soft.name], H.keep(O(soft, uv=soft.p.uvp[soft.order], tex=m['tex'], cut=.3), under + [(O(st, t), 'strands')], SOFT))}
def along(s, t):
    """hair cards in an order that runs over the face in small steps (neighbours in the file = neighbours on the skin): packs much better"""
    c = comps(len(s.pos), t)[t[:, 0]]; u, inv = np.unique(c, return_inverse=True); inv = inv.ravel(); mid = np.stack([np.bincount(inv, s.pos[t].mean(1)[:, k]) for k in range(3)], 1) / np.bincount(inv)[:, None]; a = np.arctan2(mid[:, 0], mid[:, 2] - .02); q = np.stack([a / np.ptp(a), (mid[:, 1] - mid[:, 1].min()) / max(np.ptp(mid[:, 1]), np.ptp(a) * .1)], 1); q = ((q - q.min(0)) / np.ptp(q, axis=0).max() * 63).astype(int)
    def hilbert(x, y, n=64):
        d = 0; m = n // 2
        while m: rx, ry = int(x & m > 0), int(y & m > 0); d += m * m * ((3 * rx) ^ ry); x, y = (x, y) if ry else ((n - 1 - x, n - 1 - y) if rx else (x, y)); x, y = (x, y) if ry else (y, x); m //= 2
        return d
    rank = np.empty(len(u), int); rank[np.argsort([hilbert(*p) for p in q], kind='stable')] = np.arange(len(u)); return t[np.argsort(rank[inv], kind='stable')]
def lining(s, share):
    """triangles of double cloth that nobody looks at: hardly ever seen, with the outer cloth (seen much more) less than 12 mm behind them. Cloth that is drawn from both sides shows its other side there; cloth drawn from its front only (cap, jacket, black shirt) would open a hole, so its lining goes only where really nobody sees it"""
    P, t = s.pos, s.tri; c = P[t].mean(1); n = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); d, j = cKDTree(c).query(c, k=40, distance_upper_bound=.03); ok = np.isfinite(d); j = np.where(ok, j, 0)
    v = c[j] - c[:, None]; behind = (v * n[:, None]).sum(2); side = np.linalg.norm(v - behind[..., None] * n[:, None], axis=2); partner = ok & (behind < .001) & (behind > -.012) & (side < .02) & ((n[j] * n[:, None]).sum(2) < -.5); best = np.where(partner, share[j], 0).max(1); thin = (share < (HIDE if s.name in ONE else .022)) & (best > .05) & (best > 3 * share)
    # and what is covered by other clothes in every pose (boots inside the trousers ...), apart from a margin round everything that shows
    _, w = np.unique(np.round(P, 5), axis=0, return_inverse=True); w = w.ravel()[t]; near = np.zeros(w.max() + 1, bool); near[w[share > .001].ravel()] = True
    for _ in range(2): g = near[w].any(1); near[w[g].ravel()] = True
    if s.name in UNDER: return thin | ((share < .0006) & ~near[w].any(1))
    # lining looks at the bone it hangs on
    b = s.p.J[s.order][np.arange(s.n0), s.p.W[s.order].argmax(1)][t[:, 0]]; axis = AXIS[b]; r = c - axis[:, 0]; ln = np.linalg.norm(axis[:, 1], axis=1, keepdims=True); u = axis[:, 1] / np.maximum(ln, 1e-6); out = r - (r * u).sum(1, keepdims=True) * u; bend = np.min([np.linalg.norm(c - AXIS[G.joints.index(k), 0], axis=1) for k in ('lowerarm_l', 'lowerarm_r')], 0); return thin & ((n * out).sum(1) < 0) & (bend > .075)      # in the folds of the elbow the outer cloth looks inwards too
def metric(s):
    """metres of cloth per unit of the picture coordinates"""
    P, U, t = s.pos, s.uv, s.tri; a = np.linalg.norm(np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]), axis=1); e1, e2 = U[t[:, 1]] - U[t[:, 0]], U[t[:, 2]] - U[t[:, 0]]; b = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]); g = (a > 1e-9) & (b > 1e-13); return float(np.sqrt(np.median(a[g] / b[g]))) if g.any() else 1.
def targets(s, name): t = s.T[NAMES.index(name)]; return arr(t['POSITION']).reshape(-1, 3) * s.scale if t.get('POSITION') else np.zeros((len(s.pos), 3))
NAMES = add['targetNames']
def bones_axis():
    """start and direction of every bone in the pose of the model (metres), in the order of the joint numbers"""
    ibm = G.get('ibm').astype(float).reshape(-1, 4, 4).transpose(0, 2, 1); p0 = G.parts[0]; W = np.linalg.inv(ibm); at = {n: W[i, :3, 3] * np.array(p0.scale) + np.array(p0.translation) for i, n in enumerate(G.joints)}; kids = {n['name']: [G.nodes[c]['name'] for c in n['c'] if G.nodes[c]['name'] in at] for n in G.nodes}; o = []
    for n in G.joints: k = [at[c] - at[n] for c in kids[n] if np.linalg.norm(at[c] - at[n]) > .02]; o.append([at[n], max(k, key=np.linalg.norm) if k else np.array([0, .1, 0])])
    return np.array(o)
def main():
    global AXIS; AXIS = bones_axis()
    src, new = sources(); jobs = Store(A + '/wip/jobs'); jl = []; res = {}; tops = hair(src)
    for i, s in enumerate(src):
        key = f'{s.name}.{i}'; s.key = key
        if s.name in ('hero_beard', 'hero_brows'): res[key] = along(s, cards(s, BEARD if s.name == 'hero_beard' else 1., {}))
        elif s.name in LESS and len(s.pos) > 1000: res[key] = tops[s.name]
        elif s.name in GOAL:
            goal, err = GOAL[s.name]; ext = (s.pos.max(0) - s.pos.min(0)).max(); cols = [s.nor, s.uv]; w = [.045] * 3 + [max(1., .7 * metric(s) / ext)] * 2; lock = np.zeros(len(s.pos), 'u1'); k = str(s.p.id); tri = s.tri
            if k in SEEN and len(SEEN[k]) == len(s.tri) and s.name in DOUBLE: d = lining(s, SEEN[k]); tri = s.tri[~d]; print(f'  {s.name}: {d.sum()} triangles of hidden cloth left out, picture weight {w[3]:.1f}')
            if s.name == 'hero_skin':
                bl = targets(s, 'blink_l') + targets(s, 'blink_r'); lid = np.linalg.norm(bl, axis=1) > .00035; mouth = lips(s); lock[lid | mouth] = 1; print('locked: lids', lid.sum(), 'mouth', mouth.sum(), 'of', len(lock))
                for n in ('open', 'smile', 'oo', 'brow_up', 'brow_down', 'frown'): cols.append(targets(s, n)); w += [1.2 / ext] * 3
            if s.name == 'hero_eyes': w[3:5] = [6., 6.]
            if s.name == 'hero_shirt_black': lock[collar(s)] = 1
            if s.name in ('hero_cap', 'hero_hat'): lock[rim(s)] = 1
            # where the bones share the cloth it bends: there the triangles stay small (the weights of all bones folded into 8 numbers)
            B = np.zeros((s.n0, 53)); J = s.p.J[s.order]; Wt = s.p.W[s.order] / 255.
            for q in range(4): np.add.at(B, (np.arange(s.n0), J[:, q]), Wt[:, q])
            if len(np.unique(J[Wt > .02])) > 1 and s.more is None: cols.append(B @ FOLD); w += [BEND.get(s.name, .06) / ext] * 8
            # elbows and knees keep their rings as they are: long thin triangles would turn over when the joint bends
            for up_, low in (('upperarm', 'lowerarm'), ('thigh', 'calf')) if s.name in JOINT else ():
                for sd in 'lr': a_, b_ = B[:, G.joints.index(f'{up_}_{sd}')], B[:, G.joints.index(f'{low}_{sd}')]; j_ = AXIS[G.joints.index(f'{low}_{sd}'), 0]; lock[(a_ > .12) & (b_ > .12) & (np.linalg.norm(s.pos - j_, axis=1) < .14)] = 1
            a = np.concatenate(cols, 1).astype('f4'); print(f'  {s.name}: {int(lock.sum())} points kept as they are') if lock.any() else None
            # buttons and studs on their own, so they stay round; the lapels keep their outline
            if s.name in ALONE:
                c = comps(len(s.pos), tri)[tri[:, 0]]; rest = np.ones(len(tri), bool)
                for q in np.unique(c):
                    m = c == q; P = s.pos[tri[m]].reshape(-1, 3); ln = np.linalg.norm(np.ptp(P, axis=0)); n = int(m.sum()); g, fl = (max(int(n * ALONE[s.name]), 12), []) if ln < .03 and n > 14 else (100, ['LockBorder']) if s.name == 'hero_jacket' and .4 < ln < .45 and n > 90 else (0, [])
                    if g: rest[m] = False; jl.append(dict(name=f'{key}+{q}', P=jobs.put(key + '/P', s.pos.astype('f4')), A=jobs.put(key + '/A', a), w=[.004] * 3 + [0.] * (a.shape[1] - 3), lock=jobs.put(key + '/L', lock), idx=jobs.put(f'{key}/i{q}', tri[m].ravel().astype('u4')), target=g, error=.0025, flags=fl))
                tri = tri[rest]
            jl.append(dict(name=key, P=jobs.put(key + '/P', s.pos.astype('f4')), A=jobs.put(key + '/A', a), w=w, lock=jobs.put(key + '/L', lock), idx=jobs.put(key + '/i', tri.ravel().astype('u4')), target=goal, error=err))
        else: res[key] = s.tri
    jobs.meta = dict(jobs=jl); jobs.save(); subprocess.run(['node', HERE + '/reduce.mjs', A + '/wip/jobs.json', A + '/wip/jobs_out.json'], check=True); done = {k: np.array(v).reshape(-1, 3) for k, v in json.load(open(A + '/wip/jobs_out.json')).items()}; res.update({k: np.concatenate([v] + [done[q] for q in done if q.startswith(k + '+')]) for k, v in done.items() if '+' not in k})
    # points and triangles in the order that packs best (parts with new points keep theirs)
    use = {}; ask = {}
    for s in src:
        t = res[s.key]
        if s.name in BLEND: v = t.ravel(); f = np.sort(np.unique(v, return_index=True)[1]); u = v[f]        # drawn on top of each other: the order of the cards stays
        else: u = np.unique(t)
        inv = np.full(len(s.pos), -1); inv[u] = np.arange(len(u)); use[s.key] = u; ask[s.key] = dict(n=len(u), idx=inv[t].ravel().tolist())
    json.dump(ask, open(A + '/wip/tidy.json', 'w')); subprocess.run(['node', HERE + '/tidy.mjs', A + '/wip/tidy.json', A + '/wip/tidy_out.json'], check=True); neat = json.load(open(A + '/wip/tidy_out.json'))
    st = Store(A + '/wip/phone'); parts = []; tot = 0; pts = 0; coarse = lambda n, a, v: (np.round(v / 4.) * 4).clip(-124, 124).astype('i1') if a == 'NORMAL' else v
    for s in src:
        t = res[s.key]; u = use[s.key]; o = np.array(neat[s.key]['order'])
        if s.more is None and s.name not in BLEND: u = u[o]; t = u[np.array(neat[s.key]['idx']).reshape(-1, 3)]
        push = None
        if s.name in TUCK and str(s.p.id) in SEEN:      # cloth under other cloth goes inwards where nobody sees it, so the coarser cloth above cannot be cut by it
            sh = SEEN[str(s.p.id)]; _, wd = np.unique(np.round(s.pos, 5), axis=0, return_inverse=True); wd = wd.ravel(); most = np.zeros(wd.max() + 1); np.maximum.at(most, wd[s.tri].ravel(), np.repeat(sh, 3)); open_ = np.unique(wd[s.tri][sh > OPEN.get(s.name, .012)]); pp = np.zeros((wd.max() + 1, 3)); pp[wd] = s.pos; far = cKDTree(pp[open_]).query(s.pos)[0]; nn = np.zeros((wd.max() + 1, 3)); np.add.at(nn, wd, s.nor); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9); push = -nn[wd] * (TUCK[s.name] * np.clip((far - .004) / .022, 0, 1) * (1 - collar(s)))[:, None]
        inv = np.full(len(s.pos), -1); inv[u] = np.arange(len(u)); old = u[u < s.n0]; mo = u[u >= s.n0] - s.n0; k = s.key; q = dict(base=s.p.node, name=s.name, order=st.put(k + '/o', s.order[old].astype('i4')), idx=st.put(k + '/i', inv[t].ravel().astype('i4'))); tot += len(t); pts += len(u)
        if push is not None: q['shift'] = st.put(k + '/s', np.round(push[u] / s.scale).astype('i4')); print(f'  {s.name}: {int((np.abs(push[u]).max(1) > .001).sum())} of {len(u)} points tucked in')
        if s.more is not None and len(mo): q['more'] = {a: st.put(f'{k}/m{a}', v.reshape(len(s.pos) - s.n0, -1)[mo]) for a, v in s.more.items()}
        if s.T: q['targets'] = [{a: st.put(f'{k}/{n}/{a}', coarse(n, a, arr(v).reshape(-1, 3)[u])) for a, v in T_.items()} for n, T_ in zip(NAMES, s.T)]; q['normals'] = bool(s.q.get('normals'))
        parts.append(q)
    for q in new:
        r = dict(q); [r.__setitem__(a, st.put(f"{q['name']}/{a}", arr(q[a]))) for a in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0', 'COLOR_0', 'idx') if a in q]
        if q.get('targets'): r['targets'] = [{a: st.put(f"{q['name']}/{n}/{a}", arr(v)) for a, v in T_.items()} for n, T_ in zip(NAMES, q['targets'])]
        parts.append(r); tot += len(arr(q['idx'])) // 3 if arr(q['idx']).ndim == 1 else len(arr(q['idx'])); pts += len(arr(q['POSITION']))
    st.meta = dict(small=dict(turns=12, coarse='hair|beard|brows|boots|jacket|shirt|tee$|trousers|straps|cap|hat|pendant|rings|watch|chain'), parts=parts, targetNames=NAMES, materials=add['materials'], images=add['images']); st.save(); print('phone: triangles', tot, 'points', pts)
def collar(s):
    """the front of the black collar: its band and the shirt below only just meet, every moved point opens a slit"""
    x, y, z = np.abs(s.pos[:, 0]), s.pos[:, 1], s.pos[:, 2]; return (s.name == 'hero_shirt_black') & (x < .09) & (y > 1.455) & (y < 1.535) & (z > .055)
def rim(s):
    """hat and cap: the open edges inside stay as they are, and the band of the cap round the head"""
    P = s.pos; _, w = np.unique(np.round(P, 5), axis=0, return_inverse=True); w = w.ravel(); t = w[s.tri]; e, n = np.unique(np.sort(t[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), 1), axis=0, return_counts=True); m = np.isin(w, e[n == 1])
    if s.name == 'hero_hat':      # and the whole inner band down to the brim: no light must come through between it and the head
        near = np.zeros(w.max() + 1, bool); near[w[m]] = True
        for _ in range(2): g = near[t].any(1); near[t[g].ravel()] = True
        m = near[w]
    if s.name == 'hero_cap': c = comps(len(P), s.tri); big = c == np.argmax(np.bincount(c)); b = ((np.arctan2(P[:, 0], P[:, 2] - .045) / (2 * np.pi) + .5) * 36).astype(int) % 36; low = np.full(36, 9.); np.minimum.at(low, b[big], P[big, 1]); m |= big & (P[:, 1] < low[b] + .003)
    return m
def lips(s):
    """points close to the slit of the mouth: where 'open' tears neighbours apart"""
    d = targets(s, 'open'); T = cKDTree(s.pos); m = (np.abs(s.pos[:, 0]) < .034) & (np.abs(s.pos[:, 1] - 1.6215) < .016) & (s.pos[:, 2] > .11); v = np.flatnonzero(m); edge = np.zeros(len(s.pos), bool)
    for i in v:
        j = [k for k in T.query_ball_point(s.pos[i], .0035) if m[k]]; edge[i] = np.abs(d[j, 1] - d[i, 1]).max() > .004
    return edge
if __name__ == '__main__': main()
