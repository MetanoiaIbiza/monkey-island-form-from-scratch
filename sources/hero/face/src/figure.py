# figure.py: the parts of a packed model as objects for ras.py, with face shapes and eye turn. fig(M) -> F; F.objs(w={'smile': 1}, eyes=(left, up), only=..., hide=...)
import json, os, numpy as np; from gl import *; from ras import *
MAT = None
def mats(f=os.environ.get('IN', '/tmp/vedra/game/assets/hero.gltf.json')):
    d = json.load(open(f)); o = {}
    for m in d['materials']:
        g = lambda k: d['images'][d['textures'][k['index']]['source']]['uri'] if k else None; p = m.get('pbrMetallicRoughness', {}); o[m['name']] = dict(tex=g(p.get('baseColorTexture')), nmap=g(m.get('normalTexture')), blend=m.get('alphaMode') == 'BLEND', one=not m.get('doubleSided', False), rough=p.get('roughnessFactor', 1), rgb=p.get('baseColorFactor', [1, 1, 1])[:3])
    return o
WEAR = lambda n, wear, hat, glasses: not ((wear != 'gala' and any(k in n for k in ('skin_gala', 'jacket', 'shirt_black', 'pendant'))) or (wear == 'gala' and (any(k in n for k in ('skin_island', 'tee', 'straps', 'chain')) or n == 'hero_shirt')) or ('hair_top' in n and hat) or ('cap' in n and hat != 'cap') or ('hero_hat' in n and hat != 'black') or ('glasses' in n and not glasses))
class Fig:
    def __init__(s, M, mfile=None): s.M = M; s.mat = mats(mfile) if mfile else mats()
    def objs(s, w={}, eyes=(0, 0), only=None, hide=(), wear='island', hat=None, glasses=False, skin=None):
        out = []
        for p in s.M.parts:
            n = p.material
            if not WEAR(n, wear, hat, glasses) or (only and not any(k in n for k in only)) or any(k in n for k in hide): continue
            pos, nor = p.pos.copy(), p.nor.copy()
            for k, v in w.items():
                if k in p.targets and v: i = p.targets.index(k); pos += v * s.M.get(f'{p.id}/T{i}/POSITION') * np.array(p.scale); 
                if k in p.targets and v and f'{p.id}/T{i}/NORMAL' in s.M.arr: nor += v * s.M.get(f'{p.id}/T{i}/NORMAL') / 127
            if n.endswith('_eyes') and any(eyes):
                y, x = np.radians(eyes[0]), np.radians(-eyes[1]); R = np.array([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]]) @ np.array([[1, 0, 0], [0, np.cos(x), -np.sin(x)], [0, np.sin(x), np.cos(x)]])
                for sd in (1, -1): m = pos[:, 0] * sd > 0; c = ball(pos[m])[0]; pos[m] = (pos[m] - c) @ R.T + c; nor[m] = nor[m] @ R.T
            if skin is not None: pos, nor = skin(p, pos, nor)
            m = s.mat.get(n, dict(tex=None, nmap=None, blend=False, rough=.6, rgb=(.8, .8, .8))); vc = None
            if f'{p.id}/COLOR_0' in s.M.arr: vc = s.M.get(f'{p.id}/COLOR_0')[:, :4] / 255.; vc = vc if n.endswith('_shade') else vc[:, :3]
            out.append(Obj(pos, p.tri, nor, p.uvp, m['tex'] if p.uvp is not None else None, m['nmap'], p.uvnp, .33 if m['blend'] and 'lens' not in n and not n.endswith('_shade') else (.4 if n.endswith('lashes') else 0), m['rgb'], vc, m['rough'], n, n.endswith('_shade'), m.get('one', False)))
        return out
def ball(p): A = np.c_[2 * p, np.ones(len(p))]; x = np.linalg.lstsq(A, (p ** 2).sum(1), rcond=None)[0]; return x[:3], float(np.sqrt(x[3] + (x[:3] ** 2).sum()))
