# nostril.py : weight 0..1 per vertex of the body mesh, 1 inside the nostril pockets (rings of edges around the deepest vertex, both sides)
import numpy as np
from paths import S
def nostril(Q,deep=7153,val=(1,1,1,1,.80,.36)):
    c0=np.load(S+'/fit/base.npz')['co'][:13380]; Q=Q[(Q<13380).all(1)]; w=np.zeros(13380,'f4')
    for v0 in (deep,int(np.argmin(((c0-c0[deep]*[-1,1,1])**2).sum(1)))):
        seen=np.zeros(13380,bool); seen[v0]=True; w[v0]=val[0]
        for x in val[1:]:
            q=Q[seen[Q].any(1)]; e=np.concatenate([q[:,[i,(i+1)%4]] for i in range(4)]); e=e[seen[e].any(1)]; n=np.zeros(13380,bool); n[e]=True; n&=~seen; w[n]=x; seen|=n
    return w
