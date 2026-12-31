"""Makes the small animals for the game: gx_life.json (shapes) and gx_life_c.webp (one picture for all, _m for phones). See README.md"""
import pickle
from life_kit import *
import lizard, hen, birds, ground
ALL = {'lizard': (lizard.make, 512), 'hen': (lambda: hen.make(False), 512), 'cock': (lambda: hen.make(True), 448), 'gull': (birds.gull, 384), 'gullF': (birds.gull_fly, 256), 'hoopoe': (birds.hoopoe, 320), 'hoopoeF': (birds.hoopoe_fly, 256), 'shag': (birds.shag, 256), 'shagW': (lambda: birds.shag(True), 256), 'falcon': (birds.falcon, 256), 'bat': (birds.bat, 128), 'sheep': (ground.sheep, 384), 'crab': (ground.crab, 320), 'fish': (ground.fish, 160), 'bee': (ground.bee, 64)}
W, H = 2048, 1024
def shelf(q):      # squares of falling size side by side in rows; a smaller one goes under the last if there is room
    free = [(0, 0, W, H)]; out = {}
    for n, s in sorted(q.items(), key=lambda a: -a[1]):
        i = min((i for i, (x, y, w, h) in enumerate(free) if w >= s and h >= s), key=lambda i: (min(free[i][2] - s, free[i][3] - s), free[i][1])); x, y, w, h = free.pop(i); out[n] = (x, y); free += [(x + s, y, w - s, s), (x, y + s, w, h - s)] if w - s < h - s else [(x + s, y, w - s, h), (x, y + s, s, h - s)]
    return out
if __name__ == '__main__':
    at = shelf({n: s for n, (_, s) in ALL.items()}); src = hashlib.md5(b''.join(open(f'{HERE_L}/{f}', 'rb').read() for f in ('life_kit.py',))).hexdigest(); img = np.zeros((H, W, 3)); out = {}; tn = tf = 0; where = {'lizard': 'lizard', 'hen': 'hen', 'cock': 'hen', 'sheep': 'ground', 'crab': 'ground', 'fish': 'ground', 'bee': 'ground'}
    for n, (f, s) in ALL.items():
        key = hashlib.md5((src + open(f"{HERE_L}/{where.get(n, 'birds')}.py").read() + str(s)).encode()).hexdigest()[:10]; c = f'{WORK}/m_{n}_{key}.pkl'
        if os.path.exists(c): m = pickle.load(open(c, 'rb'))
        else:
            m = f().make(s); [os.remove(f'{WORK}/{q}') for q in os.listdir(WORK) if q.startswith(f'm_{n}_')]; k = Model.__new__(Model); k.name, k.size, k.B, k.names, k.o, k.Ta, k.Tb, k.img = m.name, m.size, m.B, m.names, m.o, m.Ta, m.Tb, m.img; pickle.dump(k, open(c, 'wb')); m = k
        x, y = at[n]; img[y:y + s, x:x + s] = m.img; o = m.o; d = m.data(0, 0, 1, 1); U = (o['U'] * s + np.array((x, y))) / np.array((W, H)); d['u'] = base64.b64encode(np.clip(np.round(U * 65535), 0, 65535).astype(np.uint16).tobytes()).decode(); out[n] = d
    json.dump(out, open(WORK + '/gx_life.json', 'w'), separators=(',', ':')); p = Image.fromarray((srgb(img) * 255 + .5).astype(np.uint8)); p.save(WORK + '/gx_life_c.webp', quality=82, method=6); p.resize((W // 2, H // 2), Image.LANCZOS).save(WORK + '/gx_life_c_m.webp', quality=82, method=6); p.save(WORK + '/atlas.png')
    print({f: os.path.getsize(f'{WORK}/{f}') // 1024 for f in ('gx_life.json', 'gx_life_c.webp', 'gx_life_c_m.webp')}, 'KB')
