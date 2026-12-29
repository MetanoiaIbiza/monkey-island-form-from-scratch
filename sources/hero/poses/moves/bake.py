# bake.py [air|wall ...]: every clip of air.py and wall.py (if it is there) as JSON to stdout: {clip: {dur, bones, turn: [per picture, per bone, x y z w], pelvis: [per picture, x y z]}}. Used by pack.mjs
# a module offers CLIPS = {name: (seconds, loop, function(sk) -> list of poses)} (air.py) or wall_clips(sk) -> {name: (seconds, list of poses)} (wall.py) or add_clips(rig) that calls posekit.write
import sys, os, json, importlib, contextlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); out = {}; ask = [a for a in sys.argv[1:] if a in ('air', 'wall')] or ['air', 'wall']
with contextlib.redirect_stdout(sys.stderr):
    from kit import *
    import posekit
    sk = load_sk(); got, sec = {}, {}; write0 = posekit.write
    def catch(s, name, poses, fps=30): got[name] = list(poses); return write0(s, name, poses, fps)
    posekit.write = catch
    for name in ask:
        if not os.path.exists('%s/%s.py' % (HERE, name)): print('no', name + '.py'); continue
        m = importlib.import_module(name)
        if hasattr(m, 'CLIPS'): got.update({n: v[2](sk) for n, v in m.CLIPS.items()}); sec.update({n: v[0] for n, v in m.CLIPS.items()})
        elif hasattr(m, 'wall_clips'): r = m.wall_clips(sk); got.update({n: v[1] for n, v in r.items()}); sec.update({n: v[0] for n, v in r.items()})
        else: m.add_clips(sk.rig)
    for n, P in got.items():
        N = [nodes(sk, p) for p in P]; bones = [b for b in sk.names if b in N[0][0]]
        for i in range(1, len(N)):
            for b in bones:
                if sum(x * y for x, y in zip(N[i][0][b], N[i - 1][0][b])) < 0: N[i][0][b] = tuple(-x for x in N[i][0][b])
        out[n] = dict(dur=sec.get(n, (len(P) - 1) / FPS), bones=bones, turn=[[[round(x, 6) for x in q[b]] for b in bones] for q, _ in N], pelvis=[[round(float(x), 6) for x in t] for _, t in N])
        for f, p in enumerate(P):
            if getattr(p, 'bad', None): print('out of reach', n, f, p.bad)
json.dump(out, sys.stdout)
