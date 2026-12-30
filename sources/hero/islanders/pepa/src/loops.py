# loops.py : the islands of the picture layout of the base mesh and the closed edges between them (mouth, eyes, neck) -> wip/islands.npz
import numpy as np, sys
from paths import S,A
from uvmap import *
z=np.load(A+'/wip/base.npz'); T,UV,_=body_tris(z); co=z['co']
# uv islands: union by (vertex, rounded uv)
key={}; par=list(range(len(T)))
def f(i):
    while par[i]!=i: par[i]=par[par[i]]; i=par[i]
    return i
for t in range(len(T)):
    for k in range(3):
        q=(T[t,k],round(UV[t,k,0],5),round(UV[t,k,1],5))
        if q in key: a,b=f(t),f(key[q]); par[a]=b
        else: key[q]=t
r=np.array([f(i) for i in range(len(T))]); u,c=np.unique(r,return_counts=True); o=np.argsort(-c)
isl={}
for n,i in enumerate(o):
    m=r==u[i]; p=co[np.unique(T[m])]; print(n,c[i],'uv',UV[m].reshape(-1,2).min(0).round(2),UV[m].reshape(-1,2).max(0).round(2),'pos',p.min(0).round(3),p.max(0).round(3)); isl[n]=m
def shared(a,b): return np.intersect1d(np.unique(T[isl[a]]),np.unique(T[isl[b]]))
def order(vs):
    s=set(vs.tolist()); adj={v:set() for v in s}
    Q=z['Q']
    for q in Q:
        for k in range(4):
            a,b=int(q[k]),int(q[(k+1)%4])
            if a in s and b in s and a!=b: adj[a].add(b); adj[b].add(a)
    st=vs[0]; L=[int(st)]; seen={int(st)}
    while True:
        nx=[v for v in adj[L[-1]] if v not in seen]
        if not nx: break
        L.append(nx[0]); seen.add(nx[0])
    return L
out={}
for a in range(len(o)):
    for b in range(a+1,len(o)):
        s=shared(a,b)
        if len(s): print('islands',a,b,'share',len(s),co[s].mean(0).round(3)); out[f'{a}_{b}']=s
np.savez(A+'/wip/islands.npz',isl=np.array([next(n for n in isl if isl[n][t]) for t in range(len(T))]),**out)
