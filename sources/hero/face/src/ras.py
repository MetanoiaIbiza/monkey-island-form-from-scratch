# ras.py: quick looks at the figure without a browser (depth buffer in C, light in numpy). Not the light of the game, only for judging shapes. look.html is the real thing.
import ctypes, os, numpy as np; from PIL import Image, ImageDraw, ImageFont; HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(HERE)
if not os.path.exists(A + '/wip/ras.so'): os.system(f'cc -O3 -march=native -shared -fPIC -o {A}/wip/ras.so {HERE}/ras.c -lm')
_c = ctypes.CDLL(A + '/wip/ras.so'); P = lambda a: a.ctypes.data_as(ctypes.c_void_p); _tex = {}; ASSETS = os.environ.get('ASSETS', '/tmp/vedra/game/assets'); WHERE = lambda n: n if '/' in n else f'{A}/out/{n}' if os.path.exists(f'{A}/out/{n}') else f'{ASSETS}/{n}'
def tex(name, lin=True):
    k = (name, lin)
    if k not in _tex:
        a = np.asarray(Image.open(WHERE(name)).convert('RGBA')).astype('f4') / 255
        if lin: a = a.copy(); a[..., :3] = np.where(a[..., :3] <= .04045, a[..., :3] / 12.92, ((a[..., :3] + .055) / 1.055) ** 2.4)
        _tex[k] = a
    return _tex[k]
def samp(t, uv): h, w = t.shape[:2]; x = (uv[:, 0] % 1) * w - .5; y = (uv[:, 1] % 1) * h - .5; x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = (x - x0)[:, None]; fy = (y - y0)[:, None]; g = lambda i, j: t[np.mod(y0 + j, h), np.mod(x0 + i, w)]; return (g(0, 0) * (1 - fx) + g(1, 0) * fx) * (1 - fy) + (g(0, 1) * (1 - fx) + g(1, 1) * fx) * fy
class Obj:
    """pos, tri, and optionally nor, uv, col (picture name or rgb or per-point rgb), nmap, uvn, cut (alpha test), rough, one (drawn from its front only)"""
    def __init__(s, pos, tri, nor=None, uv=None, tex=None, nmap=None, uvn=None, cut=0, rgb=(.8, .8, .8), vc=None, rough=.6, name='', over=False, one=False): s.__dict__.update(over=over, one=one, pos=np.asarray(pos, 'f4'), tri=np.ascontiguousarray(tri, 'i4'), nor=nor, uv=uv, tex=tex, nmap=nmap, uvn=uvn if uvn is not None else uv, cut=cut, rgb=rgb, vc=vc, rough=rough, name=name)
def norm(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def view(objs, cam, w=500, h=500, ss=2, key=(.45, .55, .75), keyc=(2.6, 2.35, 2.1), sky=(.75, .8, .9), ground=(.5, .42, .36), bg=(.30, .37, .45), wire=False):
    p, t, fov = np.array(cam[0], float), np.array(cam[1], float), cam[2]; f = norm(t - p); up = np.array(cam[3] if len(cam) > 3 else (0, 1, 0), float); r = norm(np.cross(f, up)); u = np.cross(r, f); W, H = w * ss, h * ss; k = H / 2 / np.tan(np.radians(fov) / 2)
    late = [o for o in objs if o.over]; objs = [o for o in objs if not o.over]; ID = np.full(W * H, -1, 'i4'); IZ = np.zeros(W * H, 'f4'); BB = np.zeros(W * H, 'f4'); BC = np.zeros(W * H, 'f4'); base = 0; bases = []
    for o in objs:
        d = o.pos - p; z = d @ f; v = np.stack([W / 2 + (d @ r) / np.maximum(z, 1e-6) * k, H / 2 - (d @ u) / np.maximum(z, 1e-6) * k, z], 1).astype('f4'); al = None; tw = th = 0; uv = None
        if o.cut: a = (tex(o.tex)[..., 3] * 255).astype('u1'); al = np.ascontiguousarray(a); th, tw = a.shape; uv = np.ascontiguousarray(o.uv, 'f4')
        _c.ras(W, H, P(v), P(o.tri), len(o.tri), base, P(uv) if uv is not None else None, P(al) if al is not None else None, tw, th, ctypes.c_float(o.cut * 255), int(o.one), P(ID), P(IZ), P(BB), P(BC)); bases.append(base); base += len(o.tri)
    img = np.empty((W * H, 3), 'f4'); img[:] = bg; hit = np.flatnonzero(ID >= 0); own = np.searchsorted(bases, ID[hit], 'right') - 1; L = norm(np.array(key, float)); Lw = L if len(key) == 3 else L
    for i, o in enumerate(objs):
        px = hit[own == i]
        if not len(px): continue
        q = o.tri[ID[px] - bases[i]]; b, c = BB[px][:, None], BC[px][:, None]; a = 1 - b - c; mix = lambda x: a * x[q[:, 0]] + b * x[q[:, 1]] + c * x[q[:, 2]]; pos = mix(o.pos); fn = norm(np.cross(o.pos[q[:, 1]] - o.pos[q[:, 0]], o.pos[q[:, 2]] - o.pos[q[:, 0]])); n = norm(mix(o.nor.astype('f4'))) if o.nor is not None else fn; V = norm(p - pos); 
        if o.nmap is not None:
            e1 = o.pos[q[:, 1]] - o.pos[q[:, 0]]; e2 = o.pos[q[:, 2]] - o.pos[q[:, 0]]; d1 = o.uvn[q[:, 1]] - o.uvn[q[:, 0]]; d2 = o.uvn[q[:, 2]] - o.uvn[q[:, 0]]; det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; det = np.where(abs(det) < 1e-14, 1e-14, det)[:, None]; T = norm((e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det); Bt = norm((e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / det); m = samp(tex(o.nmap, False), mix(o.uvn))[:, :3] * 2 - 1; n = norm(T * m[:, 0:1] - Bt * m[:, 1:2] + n * m[:, 2:3])
        s = np.sign((n * V).sum(1, keepdims=True)); s[s == 0] = 1; n = n * s if o.cut else np.where((fn * V).sum(1, keepdims=True) < 0, -n, n)
        col = samp(tex(o.tex), mix(o.uv))[:, :3] if o.tex else np.tile(np.array(o.rgb, 'f4'), (len(px), 1)); col = col * mix(np.asarray(o.vc, 'f4')) if o.vc is not None else col
        nl = (n * L).sum(1, keepdims=True); dif = np.clip((nl + .15) / 1.15, 0, 1); hem = n[:, 1:2] * .5 + .5; hv = norm(L + V); sp = np.clip((n * hv).sum(1, keepdims=True), 0, 1) ** (2 / max(o.rough, .08) ** 3 * 2) * (.05 / max(o.rough, .15) ** 2) * (nl > 0); img[px] = col * (dif * np.array(keyc) / 2.2 + np.array(sky) * hem * .55 + np.array(ground) * (1 - hem) * .55) + sp * .8
    for o in late:      # thin see-through layers with colour and cover in the points, painted over what is already there (their triangles do not cover each other, apart from the last ones)
        for tri in (o.tri[:o.split], o.tri[o.split:]) if getattr(o, 'split', 0) else (o.tri,):
            d = o.pos - p; z = d @ f; v = np.stack([W / 2 + (d @ r) / np.maximum(z, 1e-6) * k, H / 2 - (d @ u) / np.maximum(z, 1e-6) * k, z], 1).astype('f4'); I2, Z2 = np.full(W * H, -1, 'i4'), IZ.copy(); tri = np.ascontiguousarray(tri, 'i4'); _c.ras(W, H, P(v), P(tri), len(tri), 0, None, None, 0, 0, ctypes.c_float(0), 0, P(I2), P(Z2), P(BB), P(BC)); px = np.flatnonzero(I2 >= 0)
            if not len(px): continue
            q = tri[I2[px]]; b, c = BB[px][:, None], BC[px][:, None]; a = 1 - b - c; mix = lambda x: a * x[q[:, 0]] + b * x[q[:, 1]] + c * x[q[:, 2]]; n = norm(mix(o.nor.astype('f4'))); hem = n[:, 1:2] * .5 + .5; c4 = mix(o.vc.astype('f4')); dif = np.clip(((n * L).sum(1, keepdims=True) + .15) / 1.15, 0, 1); col = c4[:, :3] * (dif * np.array(keyc) / 2.2 + np.array(sky) * hem * .55 + np.array(ground) * (1 - hem) * .55); img[px] = img[px] * (1 - c4[:, 3:]) + col * c4[:, 3:]
    if wire:
        x = np.minimum(np.minimum(BB[hit], BC[hit]), 1 - BB[hit] - BC[hit]); img[hit[x < .035]] *= .35
    a = img.reshape(H, W, 3).reshape(h, ss, w, ss, 3).mean((1, 3)) * .92; a = np.clip(a * (2.51 * a + .03) / (a * (2.43 * a + .59) + .14), 0, 1); return Image.fromarray((np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055) * 255).astype('u1'))
def sheet(pics, cols, path, labels=None, size=15):
    w, h = pics[0].size; rows = -(-len(pics) // cols); s = Image.new('RGB', (w * cols, h * rows), (20, 20, 20)); d = ImageDraw.Draw(s)
    try: fo = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', size)
    except OSError: fo = ImageFont.load_default()
    for i, p in enumerate(pics):
        x, y = i % cols * w, i // cols * h; s.paste(p, (x, y))
        if labels and labels[i]: b = d.textbbox((0, 0), labels[i], font=fo); d.rectangle([x + 3, y + h - b[3] - 9, x + b[2] + 13, y + h - 3], fill=(0, 0, 0)); d.text((x + 8, y + h - b[3] - 6), labels[i], font=fo, fill='white')
    s.save(path, quality=92); return s
