# rings.py : the rings of points round the eye openings, from the lid edge outwards and inwards -> wip/lidrings.npz
import numpy as np, sys
from paths import A; z=np.load(A+'/wip/base.npz'); co=z['co']; Q=z['Q']; i=np.load(A+'/wip/islands.npz')
n=list(z['gnames']); g=lambda k: z['gid'][z['gptr'][n.index(k)]:z['gptr'][n.index(k)+1]]; body=np.zeros(len(co),bool); body[g('body')]=True
E={}
for q in Q:
    if not body[q].all(): continue
    for k in range(4): a,b=int(q[k]),int(q[(k+1)%4]); E.setdefault(a,set()).add(b); E.setdefault(b,set()).add(a)
face=set(np.unique(np.load(A+'/wip/islands.npz')['1_8']).tolist())
# rings outward (away from the socket): start rim, walk to neighbours not in socket island
import sys; sys.path.insert(0,A+'/src'); from uvmap import body_tris; T,_,_=body_tris(z); isl=i['isl']; sock=set(np.unique(T[isl==8]).tolist()); rim=set(i['1_8'].tolist())
def order(vs):
    vs=set(vs); s=max(vs,key=lambda v:-co[v][0]); L=[s]; 
    while True:
        c=[v for v in E[L[-1]] if v in vs and v not in L]
        if not c: break
        c.sort(key=lambda v:-co[v][2]) if len(L)==1 else None; L.append(c[0])
    return L
R=[rim]; seen=set(sock)|rim
for k in range(9):
    nx=set(); [nx.update(v for v in E[a] if v not in seen) for a in R[-1]]; R.append(nx); seen|=nx
# inward rings
I=[rim]; s2=set(rim)
for k in range(4):
    nx=set(); [nx.update(v for v in E[a] if v in sock and v not in s2) for a in I[-1]]; I.append(nx); s2|=nx
for nm,LL in (('in',I[1:]),('out',R)):
    for k,r in enumerate(LL):
        L=order(r); p=co[L]; xm=.0305; up=[v for v in L if co[v][2]>1.6965]; lo=[v for v in L if co[v][2]<=1.6965]
        f=lambda S: (lambda v: (v,co[v].round(4)))(min(S,key=lambda v:abs(co[v][0]-xm))) if S else None
        print(nm,k,len(r),len(L),'top',f(up),'bot',f(lo),'x',p[:,0].min().round(4),p[:,0].max().round(4))
np.savez(A+'/wip/lidrings.npz',**{f'out{k}':np.array(order(r)) for k,r in enumerate(R)},**{f'in{k+1}':np.array(order(r)) for k,r in enumerate(I[1:])})
