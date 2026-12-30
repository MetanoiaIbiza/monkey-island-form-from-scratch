# quick.py: looks at a displacement of the skin (all body points) without packing anything
from lib import *; from figure import *
FG = Fig(M); INV = np.full(len(SK.pos), -1); INV[HV] = np.arange(len(HV)); HTRI = INV[HT]; HG = GID[HV]; _, WELD = np.unique(HG, return_inverse=True); N0 = vnormals(SK.pos[HV], HTRI, WELD)
def skin(D, wire=False):
    p = SK.pos[HV] + D[HG]; n1 = vnormals(p, HTRI, WELD); m = FG.mat['hero_skin']; n = SK.nor[HV] + (n1 - N0); return Obj(p, HTRI, n / np.linalg.norm(n, axis=1, keepdims=True), SK.uvp[HV], m['tex'], m['nmap'], SK.uvnp[HV], name='hero_skin')
def others(only=('eyes',), **k): return FG.objs(only=only, **k)
EYECAM = [[0.0291, 1.70, 0.42], [0.0291, 1.699, 0.05], 6]; EYESIDE = [[.36, 1.71, .30], [0.0291, 1.699, 0.14], 6]; EYEUP = [[0.05, 1.60, .42], [0.0291, 1.699, 0.14], 6]; FACE = [[0, 1.69, .8], [0, 1.69, .05], 20]; FACE34 = [[.45, 1.70, .65], [0, 1.69, .05], 20]; MOUTH = [[0, 1.64, .45], [0, 1.635, .05], 9.5]; MOUTH34 = [[.28, 1.65, .38], [0, 1.635, .13], 9.5]; MOUTHSIDE = [[.5, 1.635, .15], [0, 1.635, .15], 8]
