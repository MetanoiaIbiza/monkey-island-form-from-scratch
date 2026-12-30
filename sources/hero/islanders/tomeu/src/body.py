# body.py : the body and face shape of Tomeu. BODY = figure (short, broad), targets.json = face, hands, belly.  run with the bpy python: writes wip/base.npz (same format as heads/A/src/dump.py + bone weights) and wip/rig.npz (rest skeleton)
import sys, json, os
from paths import S,A
sys.path.insert(0,S+'/hero')
import herolib as H
from herolib import *
H.BODY.update(gender=1.0,age=.84,muscle=.62,weight=.70,height=.395,proportions=.45)
def base(): return make_base(json.load(open(A+'/targets.json')))
if __name__=='__main__':
    h,rig=base(); co=eval_co(h).astype('f8'); me=h.data; n=len(co)
    Q=np.array([list(p.vertices)+([p.vertices[-1]] if len(p.vertices)==3 else []) for p in me.polygons],'i4'); ls=np.array([p.loop_start for p in me.polygons]); lt=np.array([p.loop_total for p in me.polygons])
    uv=np.empty(len(me.loops)*2,'f4'); me.uv_layers.active.data.foreach_get('uv',uv); uv=uv.reshape(-1,2).astype('f8'); QUV=np.array([[uv[s+min(k,m-1)] for k in range(4)] for s,m in zip(ls,lt)])
    gn={g.index:g.name for g in h.vertex_groups}; G={}
    for v in me.vertices:
        for g in v.groups: G.setdefault(gn[g.group],[]).append((v.index,g.weight))
    names=sorted(G); ids=[np.array([a for a,b in G[k]],'i4') for k in names]; ws=[np.array([b for a,b in G[k]],'f4') for k in names]
    bn=[b.name for b in rig.data.bones]; bones={b.name:(list(b.head_local),list(b.tail_local)) for b in rig.data.bones}
    W=np.zeros((n,len(bn)))
    for k,b in enumerate(bn):
        if b in G: i,w=ids[names.index(b)],ws[names.index(b)]; W[i,k]=w
    s=W.sum(1); s[s==0]=1; W/=s[:,None]
    np.savez(A+'/wip/base.npz',co=co,Q=Q,QUV=QUV,gnames=np.array(names),gptr=np.cumsum([0]+[len(i) for i in ids]),gid=np.concatenate(ids),gw=np.concatenate(ws),bones=json.dumps(bones),W=W.astype('f4'),bn=np.array(bn))
    np.savez(A+'/wip/rig.npz',names=np.array(bn),parent=np.array([b.parent.name if b.parent else '' for b in rig.data.bones]),head=np.array([b.head_local[:] for b in rig.data.bones]),tail=np.array([b.tail_local[:] for b in rig.data.bones]),mat=np.array([np.array(b.matrix_local) for b in rig.data.bones]))
    m=np.zeros(n,bool); m[ids[names.index('body')]]=True; c=co[m]; P=bones; sl=lambda z,w=.3:c[(abs(c[:,2]-z)<.012)&(abs(c[:,0])<w)]
    import shutil; shutil.copy(A+'/targets.json',A+'/wip/targets_used.json'); shutil.copy(A+'/wip/base.npz',A+'/wip/base0.npz')          # base0 = before restface.py corrects the resting face
    print('verts',n,'faces',len(Q),'body faces',int(m[Q].all(1).sum()),'height',c[:,2].max().round(3),'min z',c[:,2].min().round(4),'shoulder',np.round(P['upperarm_l'][0],3),'elbow',np.round(P['lowerarm_l'][0],3),'hand',np.round(P['hand_l'][0],3),'head',np.round(P['head'][0],3))
    for nm,z in (('hip',P['thigh_l'][0][2]),('waist',P['spine_01'][0][2]+.03),('chest',P['spine_03'][0][2]+.06),('brow',P['head'][0][2]+.10)): q=sl(z,.2 if nm!='hip' else .3); print(nm,'z',round(z,3),'w',np.ptp(q[:,0]).round(3),'y',q[:,1].min().round(3),q[:,1].max().round(3))
