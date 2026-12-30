# pictures.py <folder with the full pictures> <out>     the three largest textures of the player and the dog in half the size, for phones. main.js asks for them by name (setURLModifier)
import sys
from PIL import Image
for n in ('hero_A_24', 'hero_A_35', 'dog_2'):
    im = Image.open(f'{sys.argv[1]}/{n}.webp'); small = im.resize((im.width // 2, im.height // 2), Image.LANCZOS); small.save(f'{sys.argv[2]}/{n}_m.webp', 'WEBP', quality=88, method=6); print(n, im.size, '->', small.size)
