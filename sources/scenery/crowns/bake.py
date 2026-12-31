# python3 bake.py <folder for work>: the small pictures of all trees for the distance, taken with view.c from the trees of game/gfx/crownplan.js. Needs gx_crowns first (pack.py), gcc and node
# gx_pines.webp, 2048 x 1280 (gx_bushes, 1024 x 512, the same way): ten trees, two in a row, four views of each (0, 45, 90, 135 degrees; from behind the game mirrors them) | _m for phones | gx_pines_r, 1024 x 640: which way every point looks (r, g) and b: 0 wood, .25 to .75 leaf, how much light gets there
import sys, os, subprocess, numpy as np
from PIL import Image
from pack import srgb, bleed, O
W = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); NAMES = ['coastA', 'coastB', 'coastC', 'stone', 'woodA', 'woodB', 'young', 'savin', 'olive', 'broad']; BUSHES = ['mastic', 'mastic2', 'juniper', 'rosemary', 'thyme', 'broom']
if not os.path.exists(W + '/view'): subprocess.check_call(['gcc', '-O3', '-o', W + '/view', HERE + '/view.c', '-lm'])
a = np.asarray(Image.open(O + 'gx_crowns.webp').convert('RGBA')) / 255.; b = np.asarray(Image.open(O + 'gx_crowns_r.webp').convert('RGB').resize((a.shape[1], a.shape[0]))) / 255.
x = np.dstack([a[..., :3] ** 2.2, a[..., 3], b]).astype(np.float32); open(W + '/atlas.raw', 'wb').write(np.array([x.shape[1], x.shape[0]], np.int32).tobytes() + x.tobytes())
def bake(names, out, N, HALF, FOOT, gain):
    rows = max(4, (len(names) + 1) // 2); col, al, rel = np.zeros((rows * N, 8 * N, 3)), np.zeros((rows * N, 8 * N)), np.zeros((rows * N, 8 * N, 3))
    for i, n in enumerate(names):
        for v in range(4):
            q = v * np.pi / 4; e = np.array([np.cos(q), .06 if HALF < .6 else .2, np.sin(q)]); d = e / np.linalg.norm(e); R = np.array([np.sin(q), 0, -np.cos(q)]); U = np.cross(R, -d); at = d * 5 + [0, HALF + FOOT, 0]
            subprocess.check_call(['node', HERE + '/mesh.mjs', n, W + '/t.raw', *map(str, d), '0']); subprocess.check_call([W + '/view', W + '/t.raw', W + '/atlas.raw', W + '/p.raw', str(N), str(N), '6', '1', *map(str, at), *map(str, R), *map(str, U), str(HALF), '0.3', '0.8', '0.5'])
            P = np.fromfile(W + '/p.raw', np.float32).reshape(N, N, 12).astype(np.float64); a = P[..., 10]; m = P[..., 3:6]; nx, ny, nz = m @ R, m @ U, np.maximum(m @ d, .25); wood, b = P[..., 9:10] > .5, P[..., 8:9]; leaf, flower = (b > .15) & ~wood, np.clip((b - .75) / .15, 0, 1)
            r = np.dstack([np.clip(nx / nz * .45, -1, 1) * .5 + .5, np.clip(ny / nz * .45, -1, 1) * .5 + .5, np.where(leaf, np.maximum(.25 + .5 * P[..., 6:7], flower), .05)]); c = P[..., :3] * np.where(wood, .55 + .45 * P[..., 6:7], 1); q = bleed(np.dstack([c, r]), a); s = (slice(i // 2 * N, (i // 2 + 1) * N), slice((i % 2 * 4 + v) * N, (i % 2 * 4 + v + 1) * N)); e = 2; a[:e] = 0; a[:, :e] = a[:, -e:] = 0; col[s] = q[..., :3]; rel[s] = q[..., 3:]; al[s] = a
        print(n, 'cover', round(float(al[i // 2 * N:(i // 2 + 1) * N, i % 2 * 4 * N:(i % 2 + 1) * 4 * N].mean()), 3))
    al = np.clip(al * gain, 0, 1); c = Image.fromarray((np.dstack([srgb(col), al]) * 255 + .5).astype(np.uint8), 'RGBA'); half = (4 * N, rows * N // 2); r = Image.fromarray((np.clip(rel, 0, 1) * 255 + .5).astype(np.uint8)).resize(half, Image.LANCZOS)
    c.save(O + out + '.webp', quality=82, alpha_quality=85, method=6, exact=True); Image.merge('RGBA', [x.resize(half, Image.LANCZOS) for x in c.split()]).save(O + out + '_m.webp', quality=82, alpha_quality=85, method=6, exact=True); r.save(O + out + '_r.webp', quality=80, method=6)
    for f in ('', '_m', '_r'): print(out + f, os.path.getsize(O + out + f + '.webp'))
if __name__ == '__main__':
    bake(NAMES, 'gx_pines', 256, .57, -.03, 1.15); bake(BUSHES, 'gx_bushes', 128, .85, -.1, 1.15)
