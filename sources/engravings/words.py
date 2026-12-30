# words.py: the small words under the plates, set once and kept as one grey picture -> plate_words.webp. Eight rows: left the line under the picture, right the number of the plate
# The letters: IM Fell English Italic / IM Fell English, (c) Igino Marini, SIL Open Font License 1.1. PLATE_FONT = path of the italic, PLATE_FONT2 = path of the upright (or the italic again)
import os, io, numpy as np
from PIL import Image, ImageDraw, ImageFont
import scipy.ndimage as ND
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.environ.get('PLATE_OUT', os.path.join(HERE, 'out')); F1 = os.environ['PLATE_FONT']; F2 = os.environ.get('PLATE_FONT2', F1)
W, ROW, K = 1000, 92, 3; LEFT = 720      # one row is 92 high: 720 for the line, 280 for the number; drawn at three times the size
WORDS = [('legend', 'Porta sub cælo.'), ('sardine', 'Sardina insolens.'), ('papergoat', 'Capra chartophaga.'), ('ferrer_table', 'Cena frigescit.'), ('ferrer_boat', 'Solus.'), ('signalfires', 'Ignis & responsum.'), ('gullthief', 'Larus latro.'), ('oldrace', 'Capra esuriente velocior.')]
ROMAN = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII']
def text(d, xy, s, f, anchor, track=0.):
    """letter by letter, a little uneven as from the hand of an engraver"""
    g = np.random.RandomState(len(s) * 7); w = [d.textlength(c, font=f) for c in s]; pairs = [d.textlength(s[i:i + 2], font=f) - w[i] - w[i + 1] if i + 1 < len(s) else 0 for i in range(len(s))]; total = sum(w) + sum(pairs) + track * (len(s) - 1); x = xy[0] - total * {'l': 0, 'm': .5, 'r': 1}[anchor]
    for c, a, b in zip(s, w, pairs): d.text((x, xy[1] + g.randn() * K * .28), c, font=f, fill=255, anchor='ls'); x += a + b + track
    return total
im = Image.new('L', (W * K, ROW * K * 8)); d = ImageDraw.Draw(im); f1 = ImageFont.truetype(F1, 62 * K); f2 = ImageFont.truetype(F1, 50 * K); size = {}
for i, (n, s) in enumerate(WORDS): t = text(d, (LEFT * K / 2, (i * ROW + 62) * K), s, f1, 'm', 1.6 * K); text(d, ((W - 14) * K, (i * ROW + 60) * K), 'Tab. ' + ROMAN[i] + '.', f2, 'r', 1.4 * K); size[n] = round(t / K)
a = np.asarray(im, float) / 255; h, w = a.shape; g = np.random.RandomState(3); wob = lambda s, k: ND.zoom(g.randn(h // s + 3, w // s + 3), s, order=3)[:h, :w] * k; yy, xx = np.mgrid[0:h, 0:w]
a = ND.map_coordinates(a, [yy + wob(26, .9), xx + wob(26, .9)], order=1); a = ND.gaussian_filter(a, 1.5) + wob(9, .085) * (a > .02); a = np.clip((a - .34) / .30, 0, 1)      # the line swells a little and its edge is not clean
a = np.asarray(Image.fromarray((255 * a).astype(np.uint8)).resize((W, ROW * 8), Image.LANCZOS), float) / 255; q = np.clip(np.round((1 - a) * 5) / 5, 0, 1); b = io.BytesIO(); Image.fromarray((q * 255).astype(np.uint8)).convert('RGB').save(b, 'WEBP', lossless=True, method=6, exact=False); open(os.path.join(OUT, 'plate_words.webp'), 'wb').write(b.getvalue()); print('plate_words.webp', b.tell(), 'bytes', size)
