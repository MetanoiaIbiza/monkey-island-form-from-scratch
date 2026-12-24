# draws the grandfather's chart -> pic/*.png, line.npz. Run after coast.py:  ../fit/venv/bin/python -I parts/chart/bake.py [pixels per mm, 10]   (about 2 GB, 2 to 5 minutes); then mesh.py -> pic/sheet.npz
import os; HERE=os.path.dirname(os.path.abspath(__file__))
exec(open(HERE+'/engine.py').read())                       # pen, letters, noise
exec(open(HERE+'/draw.py').read())                         # the drawing (calls hand.py, rose.py, ship.py), then paper.py (paper, ink, relief) and line.py (the fresh line)
