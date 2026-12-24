# is the loop seamless and is the film calm?  post/venv/bin/python -I src/loopcheck.py pics=out/x_p [step=2] [ext=jpg]  -> difference between neighbours; the step 599 -> 360 must not stand out
import sys,os,numpy as np,cv2
F='/tmp/vedra/film/'; a=dict(x.split('=',1) for x in sys.argv[1:]); st=int(a.get('step',2)); e=a.get('ext','jpg'); g=lambda i:cv2.resize(cv2.imread(f"{F}{a['pics']}/{i:04d}.{e}"),(480,480),interpolation=cv2.INTER_AREA).astype(np.float32)
fr=[i for i in range(0,600,st) if os.path.exists(f"{F}{a['pics']}/{i:04d}.{e}")]; d={}; prev=None
for i in fr:
    c=g(i)
    if prev is not None: q=np.abs(c-prev[1]).mean(-1); d[i]=(float(q.mean()),float(np.percentile(q,99.5)))
    prev=(i,c)
first=g(360) if 360 in fr else None; q=np.abs(prev[1]-first).mean(-1); print('seam',prev[0],'-> 360: mean %.2f, strongest places %.1f'%(q.mean(),np.percentile(q,99.5))); L=[v for k,v in d.items() if k>366]; print('inside the loop: mean %.2f (max %.2f), strongest places %.1f (max %.1f)'%(np.mean([v[0] for v in L]),max(v[0] for v in L),np.mean([v[1] for v in L]),max(v[1] for v in L)))
m=np.median([v[0] for v in d.values()]); ks=sorted(d); 
for k0,k1 in zip(ks,ks[1:]):
    if d[k1][0]>1.8*d[k0][0]+.4 or d[k0][0]>1.8*d[k1][0]+.4: print('jump of the movement at',k1,f'{k1/30:.2f} s',d[k0],d[k1])
