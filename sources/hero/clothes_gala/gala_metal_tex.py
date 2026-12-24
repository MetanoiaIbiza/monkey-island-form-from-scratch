# Paints the small shared atlas of pendant, watch and rings (own designs, no logos, no lettering)
from gala_metal import *
SS = 2; N = A * SS; METAL = .58      # below 1: the small sky map of the game would turn pure metal into dark brown
C = np.zeros((N, N, 3)); C[:] = (.72, .73, .74); H = np.zeros((N, N)); Rg = np.full((N, N), .3); Mt = np.ones((N, N)); rng = np.random.default_rng(5)
srgb = lambda *c: np.array(c, float)
STEEL = srgb(.86, .875, .89); SILVER = srgb(.945, .94, .925); PATINA = srgb(.13, .125, .12); TURQ = srgb(.10, .56, .60); TURQ2 = srgb(.30, .72, .72); LAPIS = srgb(.06, .13, .34); LAPIS2 = srgb(.13, .25, .52)
def reg(k): x0, y0, x1, y1 = [int(q * SS) for q in REG[k]]; h, w = y1 - y0, x1 - x0; v, u = np.meshgrid((np.arange(h) + .5) / h, (np.arange(w) + .5) / w, indexing='ij'); return (slice(y0, y1), slice(x0, x1)), u, v, w, h
def noise(h, w, sx, sy, seed=0):
    from scipy.ndimage import gaussian_filter
    n = gaussian_filter(np.random.default_rng(seed).standard_normal((h, w)), (sy, sx), mode='wrap'); return n / n.std()
def mix(a, b, w): w = np.clip(w, 0, 1); w = w[..., None] if np.ndim(a) > np.ndim(w) or np.ndim(b) >= 1 and np.shape(b)[-1:] == (3,) else w; return a * (1 - w) + b * w
cov = lambda d, px: np.clip(.5 - d / px, 0, 1)          # signed distance (negative inside) -> coverage
rot = lambda x, y, a: (x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a))
def put(s, c=None, h=None, r=None, m=None, w=1.):
    global C, H, Rg, Mt
    w = np.asarray(w, float)
    if c is not None: C[s] = C[s] * (1 - w[..., None]) + np.asarray(c) * w[..., None] if w.ndim else np.broadcast_to(c, C[s].shape)
    for A_, v in ((H, h), (Rg, r), (Mt, m)):
        if v is not None: A_[s] = A_[s] * (1 - w) + v * w
def dial():
    s, u, v, w, h = reg('dial'); x, y = (u - .5) * 2, (v - .5) * 2; r = np.hypot(x, y); a = np.arctan2(x, y); px = 2 / w      # a: turn from 12 o'clock
    n1 = noise(1, 2048, 3, 0, 1)[0] * .5 + noise(1, 2048, 12, 0, 2)[0] * .5; ray = np.interp((a + np.pi) / (2 * np.pi) * 2048, np.arange(2048), n1); sun = .5 + .5 * np.cos(2 * (a - .7)); b = srgb(.10, .30, .58); l = srgb(.38, .66, .90); base = mix(b, l, (.30 + .50 * sun + .05 * ray)[..., None] if False else np.clip(.30 + .50 * sun + .05 * ray, 0, 1)); base = base * (1 - .35 * smoothstep(.55, .92, r))[..., None]; put(s, base, 0., .30, .55)
    # chapter ring with minute marks
    ring_ = cov(abs(r - .945) - .055, px); put(s, srgb(.10, .20, .36), None, .35, .6, ring_); mn = (a / (2 * np.pi) * 60 + .5) % 1 - .5; five = (np.round(a / (2 * np.pi) * 60) % 5) == 0; d = np.maximum(abs(mn) * 2 * np.pi / 60 * r - np.where(five, .010, .0055), abs(r - .945) - np.where(five, .045, .030)); put(s, srgb(.92, .94, .96), .02, .3, .6, cov(d, px)); put(s, STEEL, .10, .25, 1., cov(-(r - .992), px))
    # applied hour marks, with a soft shadow
    for k in range(12):
        al = k * np.pi / 6; q = [(-.045), .045] if k == 0 else [0]
        for off in q:
            X, Y = rot(x, y, -al); X = X - off; L = .115 if k % 3 == 0 else .09; d = np.maximum(abs(X) - .030, abs(Y - .775) - L); put(s, srgb(.03, .07, .16), None, None, None, .55 * cov(np.maximum(abs(X - .012) - .036, abs(Y - .765) - L), .05)); put(s, srgb(.93, .94, .95), .14, .18, 1., cov(d, px)); put(s, srgb(.55, .58, .62), None, .18, 1., cov(np.maximum(d, X * -1 + .002), px) * .55)
    # hands at ten past ten
    for al, L, wd, tail in ((np.radians(305), .50, .052, .10), (np.radians(60), .80, .040, .12)):
        for sh in (1, 0):
            X, Y = rot(x - .015 * sh, y + .02 * sh, -al); wx = np.interp(Y, [-tail, 0, L * .75, L], [wd * .7, wd, wd * .8, .006]); d = np.maximum(abs(X) - wx, np.maximum(-Y - tail, Y - L))
            if sh: put(s, srgb(.02, .05, .12), None, None, None, .5 * cov(d, .05))
            else: put(s, srgb(.95, .96, .97), .22, .16, 1., cov(d, px)); put(s, srgb(.52, .55, .60), None, .16, 1., .6 * cov(np.maximum(d, -X), px))
    X, Y = rot(x, y, -np.radians(178)); d = np.maximum(abs(X) - .010, np.maximum(-Y - .2, Y - .84)); put(s, srgb(.95, .95, .96), .26, .2, 1., cov(d, px)); put(s, srgb(.93, .94, .95), .30, .16, 1., cov(r - .062, px)); put(s, srgb(.35, .37, .40), .30, .16, 1., cov(r - .022, px))
def star(x, y, k, off, L, wd):
    """distance and side of a compass point"""
    a = off + k; X, Y = rot(x, y, -a); d = np.maximum(-Y, (abs(X) * L + Y * wd - wd * L) / np.hypot(L, wd)); wi = np.maximum((abs(X) * .30 - Y * wd) / np.hypot(.30, wd), d); return wi, X
def pend():
    s, u, v, w, h = reg('pend'); x, y = (u - .5) * 2, (v - .5) * 2; r = np.hypot(x, y); a = np.arctan2(x, y); px = 2 / w; st = noise(h, w, 2.2, 2.2, 7); put(s, SILVER * .92, 0., .34, 1.); field = cov(r - .775, px); put(s, srgb(.66, .74, .73), -.05, .42, .75, field); C[s] = C[s] * (1 - .10 * field * np.clip(st, 0, 2))[..., None]
    # inner ring of small beads
    k = 40; m = (a / (2 * np.pi) * k) % 1 - .5; bd = np.hypot(m * 2 * np.pi / k * r, r - .735) - .036; put(s, PATINA * 1.4, -.10, .6, .8, cov(abs(r - .735) - .050, px)); put(s, SILVER, .14, .25, 1., cov(bd, px)); H[s] += .10 * np.clip(1 - np.hypot(m * 2 * np.pi / k * r, r - .735) / .036, 0, 1)
    # compass rose: dark blue main points, turquoise side points, silver walls
    for (L, wd, off, c1, c2) in ((.52, .125, np.pi / 4, TURQ, TURQ2), (.665, .150, 0., LAPIS, LAPIS2)):
        for q in range(4):
            d, X = star(x, y, q * np.pi / 2, off, L, wd); put(s, SILVER, .10, .25, 1., cov(d - .022, px)); put(s, np.where((X > 0)[..., None], c1, c2), .06, .16, .15, cov(d, px)); put(s, SILVER, .10, .25, 1., cov(np.maximum(abs(X) - .008, d), px))
    for q in range(8): al = np.pi / 8 + q * np.pi / 4; d = np.hypot(x - .565 * np.sin(al), y - .565 * np.cos(al)) - .062; put(s, SILVER, .10, .25, 1., cov(d - .02, px)); put(s, TURQ, .12, .14, .1, cov(d, px)); H[s] += .10 * np.clip(-d / .06, 0, 1)
    put(s, SILVER, .16, .22, 1., cov(r - .165, px)); mt = noise(h, w, 9, 9, 11); put(s, mix(TURQ, srgb(.05, .36, .40), np.clip(mt * .35, 0, 1)), .2, .12, .05, cov(r - .125, px)); H[s] += .35 * np.sqrt(np.clip(1 - (r / .125) ** 2, 0, 1)) * cov(r - .125, px)
    # twisted rope at the rim
    k = 46; tw = (a / (2 * np.pi) * k + (r - .90) * 7.5) % 1; rim = cov(abs(r - .905) - .075, px); hh = np.abs(np.sin(tw * np.pi)) ** .6 * np.sqrt(np.clip(1 - ((r - .905) / .08) ** 2, 0, 1)); C[s] = C[s] * (1 - rim[..., None]) + mix(np.broadcast_to(PATINA * 1.3, C[s].shape), SILVER, np.clip((hh - .18) * 3.2, 0, 1)) * rim[..., None]; H[s] = H[s] * (1 - rim) + .55 * hh * rim; Rg[s] = Rg[s] * (1 - rim) + (.55 - .3 * np.clip(hh * 1.6, 0, 1)) * rim
    g = cov(abs(r - .805) - .018, px); put(s, PATINA, -.12, .6, .8, g)
def scratch(h, w, seed, n=70, amp=1.):
    r = np.random.default_rng(seed); o = np.zeros((h, w)); yy, xx = np.mgrid[0:h, 0:w]
    for _ in range(n): x0, y0, al, L = r.uniform(0, w), r.uniform(0, h), r.uniform(0, np.pi), r.uniform(.05, .35) * w; X = (xx - x0) * np.cos(al) + (yy - y0) * np.sin(al); Y = -(xx - x0) * np.sin(al) + (yy - y0) * np.cos(al); o = np.maximum(o, (abs(X) < L / 2) * np.clip(1 - abs(Y) / 1.3, 0, 1) * r.uniform(.2, 1.))
    return o * amp
def plates():
    for k, seed, bev in (('signet', 3, .060), ('plate', 4, .0)):
        s, u, v, w, h = reg(k); n = noise(h, w, 26, 26, seed); f = noise(h, w, 1.6, 1.6, seed + 20); sc = scratch(h, w, seed); put(s, SILVER * 1.0, 0., .24, 1.); e = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)); C[s] = C[s] * (1 - .018 * np.clip(n, 0, 2) - .13 * sc - .012 * f)[..., None]; H[s] += .015 * n - .03 * sc; Rg[s] = .24 + .05 * np.clip(n, -1, 2) + .10 * sc
        if k == 'signet': d = abs(e - .105) - .008; g = cov(d, 1 / w * 1.5); put(s, PATINA * 1.2, -.35, .6, .85, g)
        else: put(s, None, None, .34); C[s] = C[s] * (.93 + .07 * smoothstep(0, .15, e))[..., None]
        ed = smoothstep(.05, .0, e); C[s] = C[s] * (1 - .02 * ed)[..., None]; Rg[s] = Rg[s] * (1 - .3 * ed)
    s, u, v, w, h = reg('backs'); put(s, mix(np.broadcast_to(PATINA * 1.2, u.shape + (3,)), SILVER * .92, smoothstep(.05, .65, v)), 0., .36, 1.); C[s] *= (1 - .05 * np.clip(noise(h, w, 5, 5, 9), 0, 2))[..., None]
def bands():
    # signet band: smooth, lightly dented; dark rims at the lower edges
    for k, seed in (('sband', 31), ('layer', 32), ('plain', 33), ('dark', 34)):
        s, u, v, w, h = reg(k); n = noise(h, w, 22, 22, seed); f = noise(h, w, 9, 1.1, seed + 9); sc = scratch(h, w, seed, 50); put(s, SILVER * .98, 0., .27, 1.); e = np.minimum(v, 1 - v); C[s] = C[s] * (1 - .02 * np.clip(n, 0, 2) - .10 * sc - .012 * f)[..., None]; H[s] += .05 * n - .03 * sc; C[s] = mix(np.broadcast_to(PATINA * 1.5, C[s].shape), C[s], smoothstep(.02, .17, e)); px = 1. / h
        if k == 'plain':
            for c in (.34, .66): put(s, PATINA * 1.2, -.5, .55, .85, cov(abs(v - c) - .022, px))
        if k == 'layer':
            for c in (.30, .5, .70): put(s, PATINA * 1.1, -.5, .55, .85, cov(abs(v - c) - .016, px))
        if k == 'dark':
            m = cov(abs(v - .5) - .245, px); t = (u * 34 + v * 3.) % 1; put(s, srgb(.055, .055, .065), -.25, .38, .75, m); put(s, srgb(.36, .36, .37), -.10, .32, 1., m * cov(abs(t - .5) / 34 * w / h - .008, px)); put(s, PATINA * .8, -.45, .6, .8, cov(abs(abs(v - .5) - .255) - .014, px))
    # cord ends: engraved silver sleeves
    s, u, v, w, h = reg('tip'); put(s, SILVER * .97, 0., .27, 1.); px = 1. / h; C[s] *= (1 - .06 * np.clip(noise(h, w, 9, 9, 41), 0, 2))[..., None]
    for c, d in ((.24, .02), (.31, .012), (.74, .012), (.81, .02)): put(s, PATINA * 1.2, -.5, .55, .85, cov(abs(v - c) - d, px))
    zg = .40 + .24 * abs(((u * 16) % 1) - .5) * 2; put(s, PATINA * 1.4, -.35, .5, .85, cov((abs(v - zg) - .018) * .6, px))
def link():
    for k in ('link', 'clasp'):
        s, u, v, w, h = reg(k); br = noise(h, w, 1.0, 14, 51); px = 1. / w; mid = cov(abs(u - .5) - .20, px); put(s, STEEL * .93, 0., .36, 1.); C[s] *= (1 - .05 * br)[..., None]; H[s] += .012 * br
        if k == 'link': put(s, STEEL * 1.08, .10, .14, 1., mid); g = cov(abs(abs(u - .5) - .205) - .013, px); put(s, srgb(.10, .11, .12), -.5, .5, .9, g); e = np.minimum(v, 1 - v); dk = smoothstep(.09, .0, e); C[s] *= (1 - .70 * dk)[..., None]
        else: e = np.minimum(np.minimum(u * 1.6, (1 - u) * 1.6), .5); C[s] *= (1 - .12 * smoothstep(.12, 0, e))[..., None]
def steel():
    s, u, v, w, h = reg('steel'); br = noise(h, w, 16, .8, 61); put(s, STEEL * .95, 0., .30, 1.); C[s] *= (1 - .04 * br)[..., None]; H[s] += .01 * br; b = cov(abs(v - .72) - .115, 1 / h); put(s, STEEL * 1.06, 0., .13, 1., b); put(s, srgb(.14, .15, .17), -.3, .5, .9, cov(abs(v - .585) - .018, 1 / h)); C[s] *= (1 - .45 * smoothstep(.12, 0, v))[..., None]
def cord():
    s, u, v, w, h = reg('cord'); k = 74; a = (u * k + v * 2) % 1; b = (u * k - v * 2) % 1; ha = np.sin(a * np.pi) ** .7; hb = np.sin(b * np.pi) ** .7; t = np.where(((np.floor(u * k + v * 2) + np.floor(u * k - v * 2)) % 2) == 0, ha, hb); put(s, mix(np.broadcast_to(srgb(.035, .028, .026), u.shape + (3,)), srgb(.20, .155, .13), t), 0., .55 - .12 * t, 0.); H[s] = .55 * t
def main():
    from scipy.ndimage import gaussian_filter
    dial(); pend(); plates(); bands(); link(); steel(); cord()
    f = lambda a: a.reshape(A, SS, A, SS, -1).mean((1, 3)); c, r, m = f(np.clip(C, 0, 1)), f(Rg)[..., 0], f(Mt)[..., 0]; hh = f(H)[..., 0]; hh = gaussian_filter(hh, .45); gy, gx = np.gradient(hh); k = 5.0; n = nrm(np.stack([-gx * k, -gy * k, np.ones_like(gx)], -1)); X = G + '/textures/'
    save_png(X + 'metal_color.png', c); save_png(X + 'metal_normal.png', n * .5 + .5); save_png(X + 'metal_mr.png', np.stack([np.ones_like(r), np.clip(r * 1.05 + .02, 0, 1), m * METAL], -1)); print('metal atlas', A)
if __name__ == '__main__': main()
