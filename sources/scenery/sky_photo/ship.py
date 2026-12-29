# clouds_ship.py <folder with fair.webp, many.webp, deck.webp from clouds.py> <assets>: the pictures of the clouds as the game loads them.
# The outline keeps all its steps (alpha_quality 100): with fewer, thin veils get borders like on a map. The faintest rest of haze is taken away, it only looked like dirt in the sky
import sys, os, numpy as np; from PIL import Image, ImageFilter
src, dst = sys.argv[1:3]
for n, q in (('fair', 70), ('many', 70)):
    im = Image.open(f'{src}/{n}.webp').convert('RGBA'); g, a = np.array(im.getchannel('R'), np.float32), np.array(im.getchannel('A').filter(ImageFilter.GaussianBlur(.8)), np.float32) / 255
    k = np.clip((a - .05) / .30, 0, 1); a = a * k * k * (3 - 2 * k)
    im = Image.merge('RGBA', [Image.fromarray(g.astype(np.uint8))] * 3 + [Image.fromarray(np.round(a * 255).astype(np.uint8))])
    # 50 to 60 steps of the outline cannot be seen any more and halve the size
    for m, s in (('', 1), ('_m', 2)):
        f = f'{dst}/gx_sky_photo_{n}{m}.webp'; i = im if s == 1 else im.resize((im.width // 2, im.height // 2), Image.LANCZOS); i.putalpha(i.getchannel('A').point(lambda v, w=4 + s: min(255, round(v / w) * w))); i.save(f, quality=q, alpha_quality=100, method=6); print(f, os.path.getsize(f))
