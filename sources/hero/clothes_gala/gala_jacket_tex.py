# UV packing, details (seams, pockets, weave, buttons) and colours of the jacket; writes textures/jacket_*.png and tmp/jacket.npz
from gala_jacket import *
from PIL import Image
S2L = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
L2S = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
rgb = lambda *c: S2L(np.array(c, float) / 255)
def main():
    t0 = time.time(); J = jacket(); ctx = J['ctx']; VV, FF, re, n = full_cage(ctx); J['re'] = re; Ut, Us, SU, cut = corner_uvs(ctx); pc = {}
    def piece(nm, V, F, uv, grp=None, flip=False): F = F[:, ::-1] if flip else F; uv = uv[:, ::-1] if flip else uv; pc[nm] = dict(V=V, F=F, uv=uv, N=corner_normals(V, F, grp))
    lowb = bvh_of([(J['V'], J['F'][J['mT'][:J['nT']]])])
    p = lapel(ctx); P = p['V'].reshape(p['ni'], p['nj'], 3); P, ws = clear_over(P, lowb, (3, 7), [0, 0, 0, .0045, .0040, .0034, .0030, .0026, 0]); print('lapel clearance missing', round(ws * 1e3, 2), 'mm'); P[:, 8] = P[:, 7] + (P[:, 8] - P[:, 7]) * 1.0; uv = flat_grid(P, 3); g = np.zeros((p['ni'] - 1) * (p['nj'] - 1), int); g[np.arange(len(g)) % (p['nj'] - 1) == p['nj'] - 2] = 1; piece('lapel', *grid_piece(P, uv), grp=g)
    p = collar(ctx); P = p['V'].reshape(p['ni'], p['nj'], 3); P, ws = clear_over(P, lowb, (4, 7), [0, 0, 0, 0, .0048, .0044, .0038, .0032, 0]); P[-1, :, 0] = 0; print('collar clearance missing', round(ws * 1e3, 2), 'mm'); uv = flat_grid(P, 4); g = np.zeros((p['ni'] - 1) * (p['nj'] - 1), int); g[np.arange(len(g)) % (p['nj'] - 1) == p['nj'] - 2] = 1; piece('collar', *grid_piece(P, uv), grp=g)
    p = lining(ctx); P = p['V'].reshape(p['ni'], p['nj'], 3); piece('lining', *grid_piece(P, flat_grid(P), flip=True)); p = edge_wall(ctx); P = p['V'].reshape(p['ni'], p['nj'], 3); piece('edge', *grid_piece(P, flat_grid(P, 0)))      # looks away from the cloth
    P = cuff_turn(J); piece('cuffin', *grid_piece(P, flat_grid(P), flip=True))      # looks at the hand and the arm
    bt = buttons(J, ctx); f, u = [], []; V0 = []; o = 0
    P, U = bt[0][1], bt[0][2]; piece('btn', *grid_piece(P, U)); 
    for _, P, U in bt[1:]: v, ff, uu = grid_piece(P, U); V0.append(v); f.append(ff + o); u.append(uu); o += len(v)
    piece('btc', np.concatenate(V0), np.concatenate(f), np.concatenate(u))
    # packing: metres; hidden parts smaller
    pk = Pack(.0035); pk.add('tl', Ut); pk.add('tr', Ut * [-1, 1]); pk.add('sl', Us, rot=True); pk.add('lapel', pc['lapel']['uv'], scale=1.15); pk.add('collar', pc['collar']['uv'], scale=1.1); pk.add('lining', pc['lining']['uv'], scale=.30); pk.add('edge', pc['edge']['uv'], scale=.5); pk.add('cuffin', pc['cuffin']['uv'], scale=.35); pk.add('btn', pc['btn']['uv'] * .030); pk.add('btc', pc['btc']['uv'] * .022)
    # hand placement: halves side by side, rest above / right
    W = 1.172; pk.W = W; w1 = pk.ch['tl'][1][0]; pad = .004; pk.pos = dict(tl=(pad, pad), tr=(pad * 3 + w1, pad)); y1 = pad * 3 + pk.ch['tl'][1][1]; pk.pos['sl'] = (pad, y1); x2 = pad * 4 + 2 * w1; pk.pos['lapel'] = (x2, pad); y = pad * 3 + pk.ch['lapel'][1][1]; pk.pos['edge'] = (x2, y); pk.pos['btn'] = (x2 + .03, y); pk.pos['btc'] = (x2 + .068, y); pk.pos['cuffin'] = (x2 + .03, y + .036)
    xs = pad * 3 + pk.ch['sl'][1][0]; pk.pos['collar'] = (xs, y1 + .005); pk.pos['lining'] = (xs + pk.ch['collar'][1][0] + .012, y1 + .005)
    for k_, (uv_, sz, _) in pk.ch.items(): a = np.array(pk.pos[k_]); b = a + sz; print('  %-7s %s .. %s %s' % (k_, np.round(a, 3), np.round(b, 3), '' if (b <= W).all() else 'OUT OF RANGE'))
    uvs = {k_: pk.uv(k_) for k_ in pk.ch}; print('charts ready', round(time.time() - t0, 1)); at = textures(J, pc, pk, uvs); N = at.n; px = W / N
    np.savez(T + '/atlas.npz', nor=at.nor, ao=at.extra['ao'], id=at.id, pos=at.pos); finish(J, pc, pk, uvs, at, Ut); print('all', round(time.time() - t0, 1))
def finish(J, pc, pk, uvs, at, Ut):
    N = at.n; W = pk.W; px = W / N; ctx = J['ctx']; sc = 1 / W; nor = at.nor; ao = at.extra['ao'][..., 0]; ident = at.id; mask = ident > 0; off = {k: np.array(pk.pos[k]) - pk.ch[k][0].reshape(-1, 2).min(0) for k in pk.ch}
    lo = Ut.reshape(-1, 2).min(0); toL = lambda q: (np.asarray(q) - lo + np.array(pk.pos['tl'])) / W; Um = Ut * [-1, 1]; loR = Um.reshape(-1, 2).min(0); toR = lambda q: (np.asarray(q) * [-1, 1] - loR + np.array(pk.pos['tr'])) / W
    T2, top, bk = shell_uv(ctx); L, FRo, BK = ctx['L'], ctx['FR'], ctx['BK']; uvf = uv_front(J, Ut); uvt = uv_th(J, Ut); seams = []; fine = []; both = lambda q, w, v, dst: (dst.append((toL(q), w, v)), dst.append((toR(q), w, v)))
    jb = JB + 2; sb = np.concatenate([T2[L[:, jb]], bk[1:, 2]]) ; both(T2[L[:, JB]], .0014, 1., seams)                         # side-back seam
    both(uvf([(.118, 1.262), (.1185, 1.20), (.118, 1.13), (.119, 1.06), (.121, 1.00)]), .0014, .85, seams)                    # front dart
    both(np.concatenate([T2[L[NA:, JF]][::-1], T2[FRo[:, JF]]]), .0030, 1., seams); both(bk[:, 0], .0030, 1., seams); both(T2[L[NA, JF:JB + 1]], .0030, 1., seams); both(T2[FRo[-1]], .0030, 1., seams); both(bk[-1, :JF + 1], .0030, 1., seams)
    both(np.concatenate([T2[L[4:, JC]], bk[1:, -1]]), .0026, 1., seams)
    # breast pocket (left side of the wearer): welt, slightly rising to the outside
    dz_ = .0225; welt = np.concatenate([uvt([(41.0, 1.3120), (62.5, 1.3245)], 6), uvt([(62.2, 1.3245 + dz_), (40.6, 1.3120 + dz_)], 6)]); weltL = toL(welt); h = np.zeros((N, N), 'f4'); wm = poly_mask(N, weltL); h += blur(wm, 1.1) * .0011
    edge = draw_lines(N, [(np.concatenate([weltL, weltL[:1]]), .0012, 1.)], sc); slit = draw_lines(N, [(weltL[7:], .0020, 1.)], sc)
    # hip pockets: two narrow welts with flap line
    hp = []; hw = []; pl = lambda dz: uvt([(38.5, .9905 + dz), (77., .9995 + dz)], 12)
    for t in (0, -.0085): both(pl(t), .0012, 1., hp)
    both(pl(-.0043), .0016, 1., hw); [both(np.stack([pl(0)[e_], pl(-.0085)[e_]]), .0012, 1., hp) for e_ in (0, -1)]
    s1 = draw_lines(N, seams, sc); pk1 = draw_lines(N, hp, sc); pk2 = draw_lines(N, hw, sc); sl0 = np.array(pk.pos['sl'])
    # sleeve: back seam, armhole edge
    US = uvs['sl'].reshape(-1, 4, 2); ns = ctx['SL'].shape[1]; j = (2 * NU - 1); col = np.array([US[i * ns + j][3] for i in range(len(US) // ns)] + [US[(len(US) // ns - 1) * ns + j][0]]); capj = [US[jj][3] for jj in range(ns)]; order = np.argsort([c[1] for c in capj]); cap = np.array(capj)[order]
    s2 = draw_lines(N, [(col, .0014, 1.), (cap, .0030, 1.)], sc); bh = []
    for sx in (.0635,): q = uvf([(sx - .0095, 1.098), (sx + .010, 1.0985)]); bh.append((toL(q), .0011, 1.))          # button hole on the left side
    hole = draw_lines(N, bh, sc); groove = blur(np.maximum(s1, s2), .9); h -= groove * .00075; ridge = blur(np.maximum(s1, s2), 4.) ; h += ridge * .0006; h -= blur(edge, .7) * .0004; h -= blur(np.maximum(pk1, pk2), .8) * .0006; h += blur(np.maximum(pk1, 0), 3) * .0004; h += blur(hole, .8) * .0005
    # weave: very fine irregular twill, only visible close up
    r = np.random.default_rng(4); w0 = r.normal(size=(N, N)).astype('f4'); yy, xx = np.mgrid[0:N, 0:N]; tw = np.sin((xx + yy) * 2 * np.pi / 5.2) * .5 + np.sin((xx - yy * .3) * 2 * np.pi / 7.) * .2; wv = blur(w0, .8) * 1.6 + tw * .5; cloth = (ident == 1) | (ident == 3); h += wv * .000030 * cloth
    sl = (blur(r.normal(size=(N, N)).astype('f4'), .9)); sat = ident == 2; h += sat * sl * .000022
    # buttons: rim, four holes
    bt = ident == 5
    for nm, R in (('btn', .030), ('btc', .022)):
        c = (np.array(pk.pos[nm]) + R / 2) / px; rr = np.hypot(xx - c[0], yy - c[1]) * px / R; inside = rr < .52; hh = -np.clip((rr - .30) / .05, 0, 1) * 0 + np.where(rr < .32, -.0008, 0.); 
        for dx, dy in ((.075, .075), (-.075, .075), (.075, -.075), (-.075, -.075)): q = np.hypot((xx - c[0]) * px / R - dx, (yy - c[1]) * px / R - dy); hh -= np.clip(1 - q / .055, 0, 1) * .0012
        h = np.where(inside, blur(hh.astype('f4'), .9), h)
    nor = add_height(nor, h, px); nor[~mask] = [0, 0, 1]
    # colours (linear)
    white, shade = rgb(243, 243, 244), rgb(196, 199, 212); a = np.clip(ao, 0, 1)[..., None]; a = np.clip((a - .30) / .66, 0, 1) ** 1.05; a = 1 - .50 * (1 - a);      # soft: the arms move, their baked shadow must not stay behind as a dark stripe
    base = white * (a + (1 - a) * (shade / white) ** 1.) ; base = base * (.55 + .45 * a); cv = blur(at.extra['ao'][..., 1], 1.0); base = base * (1 - np.clip(cv / .0024, -.10, 1)[..., None] * [.26, .245, .215]); var = blur(w0, 14) * 14 * .012 + blur(w0, 1.) * .012; base = base * (1 + var[..., None]); ln = np.clip(groove * .30 + blur(np.maximum(pk1 * .42, pk2), .8) * .95 + blur(slit, 1.) * .8 + blur(edge, .8) * .18, 0, 1)[..., None]; base = base * (1 - ln * .62); base = base * (1 - blur(s1, 3.)[..., None] * .03)
    sat_c = rgb(20, 21, 30) * (.45 + .55 * np.clip((ao[..., None] - .3) / .6, 0, 1)) ; lin = rgb(222, 219, 217) * (.42 + .58 * np.clip(ao[..., None], 0, 1) ** 1.3); btc = np.broadcast_to(rgb(22, 22, 26), base.shape)
    # soft shadow around the arm pit: hidden while the arm hangs, it keeps the crease dark when the arm is lifted
    pr = J['V'][J['re'][ctx['SL'][0]]]; pit = pr[pr[:, 2].argmin()]; w = np.exp(-(((abs(at.pos[..., 0]) - abs(pit[0])) / .034) ** 2 + ((at.pos[..., 1] - pit[1]) / .055) ** 2 + ((at.pos[..., 2] - pit[2]) / .042) ** 2)) * (ident == 1); print('arm pit', pit.round(3), 'texels', int((w > .3).sum())); base = base * (1 - w[..., None] * [.44, .425, .39])
    base = base * (1 - blur(hole, .7)[..., None] * .72)
    col = np.where((ident == 2)[..., None], sat_c, np.where((ident == 4)[..., None], lin, np.where(bt[..., None], btc, base)))
    rough = np.where(ident == 2, .36 + sl * .02, np.where(ident == 4, .6, np.where(bt, .28, .70 + wv * .01)))
    def down(im): return im.reshape(TEX, SS, TEX, SS, -1).mean((1, 3))
    m1 = mask; col = dilate(col.astype('f4'), m1, 10); nd = dilate(nor.astype('f4'), m1, 10); rd = dilate(rough[..., None].astype('f4'), m1, 10); far = ~dilate(m1[..., None].astype('f4'), m1, 10)[..., 0].astype(bool); col[far] = white * .93; nd[far] = [0, 0, 1]      # light ground: multisampling at chart borders reads a little outside
    c1 = L2S(down(col)); n1 = nrm(down(nd)); r1 = down(rd); save_png(G + '/textures/jacket_color.png', c1); save_png(G + '/textures/jacket_normal.png', n1 * .5 + .5); mr = np.concatenate([np.ones_like(r1), r1, np.zeros_like(r1)], -1); save_png(G + '/textures/jacket_mr.png', mr)
    np.savez(T + '/jacket.npz', V=J['V'], N=J['N'], F=J['F'], mT=J['mT'], mS=J['mS'], mF=J['mF'], nT=J['nT'], SL=J['re'][ctx['SL']], L=J['re'][ctx['L']], uv_tl=uvs['tl'], uv_tr=uvs['tr'], uv_sl=uvs['sl'], **{'%s_%s' % (k, q): p[q] for k, p in pc.items() for q in ('V', 'F', 'N')}, **{'%s_uv' % k: uvs[k] for k in pc})
def assemble_low():
    """all jacket pieces as one triangle soup with corner data: V (n,3), F quads, uv (m,4,2), N (m,4,3), piece label per face"""
    d = np.load(T + '/jacket.npz'); nT, mF = int(d['nT']), int(d['mF']); V = [d['V']]; F = [d['F']]; UV = np.zeros((len(d['F']), 4, 2)); UV[:nT] = d['uv_tl']; UV[mF:mF + nT] = d['uv_tr'][:, ::-1]; UV[nT:mF] = d['uv_sl']; UV[mF + nT:] = d['uv_sl'][:, ::-1]; uv = [UV]; N = [d['N'][d['F']]]; lab = [np.array((['torso'] * nT + ['sleeve_l'] * (mF - nT) + ['torso'] * nT + ['sleeve_r'] * (mF - nT)))]; o = len(d['V'])
    def add(nm, side, label):
        v, f, n, u = d[nm + '_V'], d[nm + '_F'], d[nm + '_N'], d[nm + '_uv']
        if side < 0: v = v * MIR; f = f[:, ::-1]; n = n[:, ::-1] * MIR; u = u[:, ::-1]
        nonlocal o; V.append(v); F.append(f + o); N.append(n); uv.append(u); lab.append(np.array([label] * len(f))); o += len(v)
    for nm, lb in (('lapel', 'lapel'), ('collar', 'collar'), ('lining', 'lining'), ('edge', 'edge')): add(nm, 1, lb); add(nm, -1, lb)
    add('btn', 1, 'button'); add('cuffin', 1, 'sleeve_l'); add('cuffin', -1, 'sleeve_r'); add('btc', 1, 'sleeve_l'); add('btc', -1, 'sleeve_r'); return np.concatenate(V), np.concatenate(F), np.concatenate(uv), np.concatenate(N), np.concatenate(lab)
def soup(V, F, UV, N): i = np.concatenate([np.arange(len(F))[:, None] * 4 + np.array(t) for t in TRI]); return V[F].reshape(-1, 3), i, UV.reshape(-1, 2), N.reshape(-1, 3)
def preview(path=T + '/jacket.gltf', extra=()):
    V, F, UV, N, lab = assemble_low(); v, i, u, n = soup(V, F, UV, N); print('low quads', len(F), {k: int((lab == k).sum()) for k in np.unique(lab)}); parts = [dict(name='hero_jacket', V=v, F=i, uv=u, N=n, tex=G + '/textures/jacket_color.png', normal=G + '/textures/jacket_normal.png', mr=G + '/textures/jacket_mr.png', color=(1, 1, 1), rough=1., metal=1.)]
    uv, uf = under_scene(True); zt = 1.045 if extra else 9; parts.append(dict(name='under', V=uv, F=uf[~((WA[uf] > .3).any(1) & (D[uf][:, :, 2].min(1) > (1.0 if not extra else .5))) & (D[uf][:, :, 2].max(1) < zt)], color=(.03, .032, .045), rough=.8)); hd = BWN[:, [BI['head'], BI['neck_01']]].sum(1) + WH; hid = np.zeros(len(D), bool)
    if extra: from gala_export import hide_ids; hid[hide_ids()] = True
    parts.append(dict(name='skin', V=D, F=bodyF[((hd[bodyF] > .5).all(1) if not extra else ~hid[bodyF].all(1) & ((D[bodyF][:, :, 2].min(1) > 1.40) | (WA[bodyF] > .3).all(1)))], color=(.75, .5, .38))); write_gltf(path, parts + list(extra))
if __name__ == '__main__':
    if 'preview' not in sys.argv: main()
    preview()
