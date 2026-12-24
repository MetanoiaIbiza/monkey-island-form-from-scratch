# numbers without Blender: is t=12 the same picture as t=20, does anything jump between two neighbouring pictures, does skin come through the cloth
import sys; sys.dont_write_bytecode=True; sys.path[:0]=['.','dev']
import numpy as np, time, proj; from pair_geo import *
g=Geo(cloth=FILM); gu=proj.ns['gust']; H=dict(np.load('data/hair.npz')); top={k[4:]:v for k,v in H.items() if k.startswith('top.')}; F=dict(np.load('data/fur.npz'))
def state(t,hair=True):
    g.pose(t,gu); o={n:p['v'].copy() for n,p in g.p.items()}
    if hair: o['HAIR']=hair_pts(top,g.p['skin'],t,gu)[0]; o['FUR']=fur_pts(F,g.p['dog_coat'],t,gu)[0]
    return o
for a,b in ((12.,20.),(13.7,21.7)):
    x,y=state(a),state(b); print('t',a,'and',b,'largest difference mm',{k:float(np.abs(x[k]-y[k]).max()*1000) for k in x})
q=time.time(); state(12.); print('one state',round(time.time()-q,2),'s')
prev=None; mx={}; T0=float(sys.argv[1]) if len(sys.argv)>1 else 7.5; T1=float(sys.argv[2]) if len(sys.argv)>2 else 20.
for i in range(int(T0*30),int(T1*30)+1):
    s=state(i/30,False)
    if prev is not None:
        for k in s:
            d=np.linalg.norm(s[k]-prev[k],axis=1).max()*1000
            if d>mx.get(k,(0,0))[0]: mx[k]=(round(float(d),1),round(i/30,2))
    prev=s
print('largest step between two pictures (mm, at time)',mx)
