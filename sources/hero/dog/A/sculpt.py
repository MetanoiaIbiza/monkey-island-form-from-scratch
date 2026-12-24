"""step 1: evaluates the sculpture on grids and keeps them in cache/ (body 2.5 mm, head 1.2 mm, paws 1.1 mm, nose .6 mm);  ./run sculpt.py [body|head|nose|paws ...]"""
import time; from shape import *
t = time.time(); C = A + '/cache/'; want = sys.argv[1:] or ['body', 'head', 'nose', 'paws']
for n, g, fn in (('body', lambda: grid_all(.0025), lambda F: build(F)), ('head', lambda: grid_head(.0012), lambda F: build(F, 'head')), ('nose', lambda: grid_nose(.0006), nose)):
    if n not in want: continue
    g = g(); fn(g); np.savez(C + 'f_' + n + '.npz', f=g.f, lo=g.lo, h=g.h); n == 'head' and np.savez(C + 'mouth.npz', C=MOUTH['C'], f=MOUTH['D'].f, lo=MOUTH['D'].lo, h=MOUTH['D'].h); print(n, g.f.shape, round(time.time() - t, 1), 's', flush=True)
if 'paws' in want:
    L = {}
    for n in PAWS:
        g = paw(n); np.savez(C + 'f_' + n + '.npz', f=g.f, lo=g.lo, h=g.h); L.update({f'{n}{i}': q for i, q in enumerate(toe_lines(g, n))}); print(n, g.f.shape, round(time.time() - t, 1), 's', flush=True)
    np.savez(C + 'toe_lines.npz', **L)
