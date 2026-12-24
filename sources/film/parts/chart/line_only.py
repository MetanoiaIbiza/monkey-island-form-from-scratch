# only the fresh line again (10 seconds): ../fit/venv/bin/python -I parts/chart/line_only.py pic
import sys,os; O=sys.argv[1]; sys.argv=['x','10']; HERE=os.path.dirname(os.path.abspath(__file__)); exec(open(HERE+'/engine.py').read()); OUT=HERE+'/'+O
d=open(HERE+'/draw.py').read(); a=d.index('LINE=spline'); exec(d[a:d.index('land=np.load')]); p=open(HERE+'/paper.py').read(); Y0,Y1=0,H; noise_full=noise; FS={}; exec(p[p.index('def noise('):p.index('def dots(')]); exec(open(HERE+'/line.py').read())
