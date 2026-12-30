# sheets.py: contact sheets of the packed model with the quick renderer. sheets.py <unpacked folder> <what> <out.jpg> [w h]
import sys; from figure import *; from ras import *
EYECAM = [[0.0291, 1.70, 0.42], [0.0291, 1.699, 0.05], 6]; EYESIDE = [[.36, 1.71, .30], [0.0291, 1.699, 0.14], 6]; FACE = [[0, 1.70, .8], [0, 1.695, .05], 21]; FACE34 = [[.45, 1.71, .65], [0, 1.695, .05], 21]; MOUTH = [[0, 1.64, .45], [0, 1.635, .05], 12]; MOUTH34 = [[.28, 1.65, .38], [0.005, 1.635, .12], 12]; BROW = [[0, 1.71, .55], [0, 1.71, .05], 12]
NAMES = 'blink_l blink_r squint wide brow_up brow_down brow_sad open ee oo mbp fv smile frown'.split(); B2 = dict(blink_l=1, blink_r=1)
MIX = [{'open': .5, 'oo': .6}, {'open': .4, 'ee': .5}, {'smile': .5, 'open': .4}, {**B2, 'brow_up': 1}]; lab = lambda w: ' + '.join(f'{k} {v:g}' for k, v in w.items()) or 'at rest'
def draw(F, cells, cols, out, w, h, **k): sheet([view(F.objs(w_, **{**k, **o}), c, w, h) for w_, c, o in cells], cols, out, [lab(w_) for w_, c, o in cells], 13)
if __name__ == '__main__':
    F = Fig(Model(sys.argv[1]), sys.argv[4] if len(sys.argv) > 4 and sys.argv[4].endswith('.json') else None); what, out = sys.argv[2:4]; W = [{}] + [{n: 1} for n in NAMES] + MIX
    if what == 'face': draw(F, [(w, c, {}) for w in W for c in (FACE, FACE34)], 8, out, 330, 360)
    if what == 'mouth': draw(F, [(w, c, {}) for w in [{}] + [{n: 1} for n in NAMES[7:]] + MIX[:3] for c in (MOUTH, MOUTH34)], 6, out, 400, 330)
    if what == 'eyes': draw(F, [(w, c, {}) for w in [{}, {'blink_l': .5}, {'blink_l': 1}, {'squint': 1}, {'wide': 1}, {'squint': 1, 'blink_l': 1}, {'smile': 1, 'blink_l': 1}, {'brow_down': 1}] for c in (EYECAM, EYESIDE)], 4, out, 480, 380)
    if what == 'brows': draw(F, [(w, c, {}) for w in [{}, {'brow_up': 1}, {'brow_down': 1}, {'brow_sad': 1}, {'wide': 1}, {'squint': 1}, {'brow_up': 1, 'wide': 1}, {'brow_down': 1, 'squint': .6}] for c in (BROW,)], 4, out, 560, 400)
