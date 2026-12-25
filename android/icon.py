#!/usr/bin/env python3
"""Makes the icon of the Android app from a picture of the intro film (Es Vedrà at sunset, second 6).

  python3 android/icon.py            needs ffmpeg, Pillow and numpy; writes into android/app/res

The icon of newer phones has two layers of 108 dp, of which the phone shows 72 dp in the shape it likes (circle, square with
round corners, drop). The picture fills the whole lower layer, so every shape looks right. One colour: the outline of the rock."""
import io, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, 'app', 'res'); FILM = os.path.join(HERE, '..', 'game', 'media', 'intro_p.mp4')
NIGHT = (6, 19, 28)      # the colour behind the game before the first picture, as in index.html
DPI = {'mdpi': 1, 'hdpi': 1.5, 'xhdpi': 2, 'xxhdpi': 3, 'xxxhdpi': 4}


def frame(second):
    png = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(second), '-i', FILM, '-frames:v', '1', '-f', 'image2pipe', '-c:v', 'png', '-'], check=True, stdout=subprocess.PIPE).stdout
    return Image.open(io.BytesIO(png)).convert('RGB')


def picture():
    """The square of the icon, 1080 pixels wide: stronger light and dark than in the film, so that it still reads when it is small."""
    im = frame(6.0).crop((0, 292, 1080, 1372)); a = np.asarray(im).astype(np.float32) / 255
    soft = np.asarray(im.filter(ImageFilter.GaussianBlur(60))).astype(np.float32) / 255; a = np.clip(a + (a - soft) * .35, 0, 1)      # the rock stands out from the sky
    grey = a @ np.array([.3, .59, .11], np.float32); a = grey[..., None] + (a - grey[..., None]) * 1.18; a = np.clip(a, 0, 1) ** 1.22; a = a * a * (3 - 2 * a) * .5 + a * .5
    y, x = np.mgrid[0:1080, 0:1080] / 540 - 1; a *= (1 - .38 * np.clip(np.hypot(x, y) - .62, 0, 1) ** 1.2)[..., None]      # darker towards the edge
    return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))


def outline():
    """The upper edge of the rock as a line of points, for the icon in one colour: every column of the picture, from the sky down to the first dark pixel."""
    a = np.asarray(frame(6.0).filter(ImageFilter.GaussianBlur(1.5)).convert('L')).astype(np.float32); base = 1021; pts = []
    for x in range(322, 856, 2):
        col = a[560:base, x]; sky = np.median(a[600:700, max(0, x - 260)]) if x < 520 else np.median(a[600:700, min(1079, x + 260)]); d = np.flatnonzero(col < sky * .62)
        if len(d): pts.append((x, 560 + int(d[0])))
    top = np.array([y for _, y in pts]); xs = np.array([x for x, _ in pts]); l, r = xs < 430, xs > 740; top[l] = np.maximum.accumulate(top[l][::-1])[::-1]; top[r] = np.maximum.accumulate(top[r])      # at its feet the rock only falls: the glitter of the sun is no part of it
    pts = [(int(xs[0]) - 14, base)] + [(int(x), int(y)) for x, y in zip(xs, top)] + [(int(xs[-1]) + 14, base)]

    def thin(p, eps):      # Douglas and Peucker: only the points that matter
        if len(p) < 3: return p
        (x0, y0), (x1, y1) = p[0], p[-1]; n = max(1e-6, np.hypot(x1 - x0, y1 - y0)); far = [abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / n for x, y in p]; i = int(np.argmax(far))
        return [p[0], p[-1]] if far[i] < eps else thin(p[:i + 1], eps)[:-1] + thin(p[i:], eps)
    pts = thin(pts, 5); w = pts[-1][0] - pts[0][0]; k = 46 / w; x0 = 54 - 23 - pts[0][0] * k; y0 = 65 - base * k
    return [(round(x * k + x0, 1), round(y * k + y0, 1)) for x, y in pts]


def save(im, folder, name, **how):
    d = os.path.join(RES, folder); os.makedirs(d, exist_ok=True); im.save(os.path.join(d, name), **how)


def main():
    big = picture(); q = dict(quality=92, method=6)
    for k, f in DPI.items():
        n = round(108 * f); save(big.resize((n, n), Image.LANCZOS), f'mipmap-{k}', 'icon_picture.webp', **q)
        # Android 7: a finished square with round corners, 48 dp. It shows what the newer ones show, the middle 72 of 108 dp
        n = round(48 * f); m = Image.new('L', (n * 4, n * 4)); ImageDraw.Draw(m).rounded_rectangle((n * .16, n * .16, n * 3.84, n * 3.84), n * .8, fill=255); s = big.crop((180, 180, 900, 900)).resize((n, n), Image.LANCZOS).convert('RGBA'); s.putalpha(m.resize((n, n), Image.LANCZOS)); save(s, f'mipmap-{k}', 'icon.webp', **q)
    # the picture while the app starts (Android 12 and newer): 288 dp, of which a circle of 192 dp is seen. It fades into the dark of the first screen
    n = 864; s = big.crop((120, 120, 960, 960)).resize((n, n), Image.LANCZOS); y, x = np.mgrid[0:n, 0:n] / (n / 2) - 1; r = np.hypot(x, y) / (192 / 288); a = np.clip((1 - r) / .34, 0, 1); a = a * a * (3 - 2 * a)
    s = s.convert('RGBA'); s.putalpha(Image.fromarray((a * 255).astype(np.uint8))); save(s, 'drawable-xxhdpi', 'start.webp', **q)
    rock = 'M' + ' L'.join(f'{x},{y}' for x, y in outline()) + ' Z'; wave = lambda x, y, w: f'M{x},{y} h{w} a1.25,1.25 0 0 1 0,2.5 h-{w} a1.25,1.25 0 0 1 0,-2.5 Z'
    os.makedirs(os.path.join(RES, 'drawable'), exist_ok=True)
    with open(os.path.join(RES, 'drawable', 'icon_outline.xml'), 'w') as f:
        f.write('<!-- made by android/icon.py -->\n<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">\n'
                + ''.join(f'  <path android:fillColor="#ffffff" android:pathData="{d}"/>\n' for d in (rock, wave(33, 68, 42), wave(41, 73.2, 26))) + '</vector>\n')
    return big


if __name__ == '__main__':
    main()
