# writes wip/base.npz: mesh of the agreed body with the targets of this head (Blender space, metres), quads, UVs, groups
import sys, json, os
from paths import S,A
sys.path.insert(0,S+'/hero')
from herolib import *
T=json.load(open(sys.argv[1] if len(sys.argv)>1 else A+'/src/targets.json')); out=sys.argv[2] if len(sys.argv)>2 else A+'/wip/base.npz'
h,rig=make_base(T); co=eval_co(h).astype('f8'); me=h.data
Q=np.array([list(p.vertices)+([p.vertices[-1]] if len(p.vertices)==3 else []) for p in me.polygons],'i4'); ls=np.array([p.loop_start for p in me.polygons]); lt=np.array([p.loop_total for p in me.polygons])
uvl=me.uv_layers.active.data; uv=np.array([u.uv[:] for u in uvl],'f8'); QUV=np.array([[uv[s+min(k,n-1)] for k in range(4)] for s,n in zip(ls,lt)])
gn={g.index:g.name for g in h.vertex_groups}; G={}
for v in me.vertices:
    for g in v.groups: G.setdefault(gn[g.group],[]).append((v.index,g.weight))
names=sorted(G); ids=[np.array([a for a,b in G[n]],'i4') for n in names]; ws=[np.array([b for a,b in G[n]],'f4') for n in names]
bones={b.name:(list(b.head_local),list(b.tail_local)) for b in rig.data.bones}
np.savez(out,co=co,Q=Q,QUV=QUV,gnames=np.array(names),gptr=np.cumsum([0]+[len(i) for i in ids]),gid=np.concatenate(ids),gw=np.concatenate(ws),bones=json.dumps(bones))
print('verts',len(co),'faces',len(Q),'uvlayers',[u.name for u in me.uv_layers]); print([ (n,len(i)) for n,i in zip(names,ids)])
