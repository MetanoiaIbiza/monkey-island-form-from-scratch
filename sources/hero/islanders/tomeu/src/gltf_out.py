# gltf_out.py : writes the figure as glTF without Blender: parts (kit.save_part) + 53 bones + clips + the 14 face shapes
from kit import *; from posekit import Skel,to_q; import struct
KEYS=['blink_l','blink_r','squint','wide','brow_up','brow_down','brow_sad','open','ee','oo','mbp','fv','smile','frown']
C3=np.array([[1.,0,0],[0,0,1],[0,-1,0]])                                 # build space (z up, looks along -y) -> game (y up, looks along +z)
def quat(R): q=to_q(R); v=np.array([q.x,q.y,q.z,q.w]); return v/np.linalg.norm(v)
class Out:
    def __init__(s): s.b=bytearray(); s.v=[]; s.a=[]
    def acc(s,x,kind,target=None,mm=False):
        x=np.ascontiguousarray(x); ct={'f4':5126,'u4':5125,'u2':5123,'u1':5121}[x.dtype.str[1:]]
        while len(s.b)%4: s.b.append(0)
        s.v.append(dict(buffer=0,byteOffset=len(s.b),byteLength=x.nbytes,**({'target':target} if target else {}))); s.b+=x.tobytes(); d=dict(bufferView=len(s.v)-1,componentType=ct,count=len(x),type=kind)
        if mm: q=x.reshape(len(x),-1); d['min']=[float(t) for t in q.min(0)]; d['max']=[float(t) for t in q.max(0)]
        s.a.append(d); return len(s.a)-1
def corners(p):
    """one vertex per different (vertex, uv, normal); vertices that move apart in a shape stay apart"""
    T,TU,NC=p['T'],p['TU'],p['NC']; k=np.concatenate([T.reshape(-1,1).astype('f8'),np.round(TU.reshape(-1,2),6),np.round(NC.reshape(-1,3),2)],1); _,i,inv=np.unique(k,axis=0,return_index=True,return_inverse=True); return T.ravel()[i],TU.reshape(-1,2)[i],nrm(NC.reshape(-1,3)[i].astype('f8')),inv.reshape(-1,3)
def write(path,parts,clips,fps,scene='tomeu',shape_normals=('skin',),still=()):
    """clips: {name: skin matrices (frames, bones, 4, 4)}; still: joints that keep their mean turn in all clips (finger tips of the phone version)"""
    o=Out(); sk=Skel.stored(A+'/wip/rig.npz'); nb=len(sk.names); C4=np.eye(4); C4[:3,:3]=C3; R=np.stack([np.eye(4)]*nb)
    for i,n in enumerate(sk.names): R[i,:3,:3]=sk.R0[n]; R[i,:3,3]=sk.P0[n]
    par=[sk.names.index(sk.par[n]) if sk.par[n] else -1 for n in sk.names]; W0=C4@R; loc=lambda W:np.stack([W[i] if par[i]<0 else np.linalg.inv(W[par[i]])@W[i] for i in range(nb)])
    nodes=[]; L0=loc(W0)
    for i,n in enumerate(sk.names): nodes.append(dict(name=n,translation=[float(x) for x in L0[i,:3,3]],rotation=[float(x) for x in quat(L0[i,:3,:3])],children=[k for k in range(nb) if par[k]==i]))
    for n in nodes:
        if not n['children']: del n['children']
    LC={n:np.stack([loc(C4@M[f]@R) for f in range(len(M))]) for n,M in clips.items()}                               # local matrices of every clip
    for b in [sk.names.index(n) for n in still]:
        Q_=np.concatenate([[quat(x[f,b,:3,:3]) for f in range(0,len(x),3)] for x in LC.values()]); Q_*=np.sign(Q_@Q_[0])[:,None]; q_=np.linalg.eigh(Q_.T@Q_)[1][:,-1]; x_,y_,z_,w_=q_; R_=np.array([[1-2*(y_*y_+z_*z_),2*(x_*y_-z_*w_),2*(x_*z_+y_*w_)],[2*(x_*y_+z_*w_),1-2*(x_*x_+z_*z_),2*(y_*z_-x_*w_)],[2*(x_*z_-y_*w_),2*(y_*z_+x_*w_),1-2*(x_*x_+y_*y_)]])
        for x in LC.values(): x[:,b,:3,:3]=R_
    for b in range(nb):                                                                                            # a joint that does not move in most clips (toes, the fist on the rope) gets that turn as its own: its tracks need not be stored
        c=[x[0,b] for x in LC.values() if np.abs(x[:,b,:3,:3]-x[0,b,:3,:3]).max()<2e-3]
        if len(c)>len(LC)*.6 and max(np.abs(a[:3,:3]-c[0][:3,:3]).max() for a in c)<2e-3 and sk.names[b] not in ('root','pelvis','spine_01','spine_02','spine_03','neck_01','head'): L0[b,:3,:3]=c[0][:3,:3]; nodes[b]['rotation']=[float(x) for x in quat(c[0][:3,:3])]
    ibm=o.acc(np.linalg.inv(W0).transpose(0,2,1).astype('f4'),'MAT4'); skins=[dict(joints=list(range(nb)),inverseBindMatrices=ibm,skeleton=par.index(-1))]
    images,textures,mats,meshes,mid,tid=[],[],[],[],{},{}; mj={}
    def tex(p):
        p=tex_path(p)
        if p not in tid: tid[p]=len(textures); images.append(dict(uri=os.path.relpath(p,os.path.dirname(path)))); textures.append(dict(source=len(images)-1,sampler=0))
        return dict(index=tid[p])
    order=[]; by={}
    for p in parts: by.setdefault(p['mat']['material'],[]).append(p)
    for name,ps in by.items():
        m=ps[0]['mat']; q=dict(name=name,pbrMetallicRoughness=dict(roughnessFactor=m.get('rough',.8),metallicFactor=0),doubleSided=bool(m.get('double',False)),alphaMode=m.get('alpha','OPAQUE'))
        if m.get('tex'): q['pbrMetallicRoughness']['baseColorTexture']=tex(m['tex'])
        if m.get('color'): q['pbrMetallicRoughness']['baseColorFactor']=[float(x)**2.2 for x in m['color']]+[1]
        if m.get('ntex'): q['normalTexture']=tex(m['ntex'])
        if q['alphaMode']=='MASK': q['alphaCutoff']=m.get('cut',.5)
        mats.append(q); mj[name]=dict(alphaMode=q['alphaMode'],doubleSided=q['doubleSided'],rough=m.get('rough',.8),metal=0,**({'alphaCutoff':q['alphaCutoff']} if 'alphaCutoff' in q else {}),**m.get('pack',{})); V,N,U,T,W,D,DN,CC=[],[],[],[],[],[],[],[]; n0=0; tint=any('C' in p for p in ps); morph=any('D' in p for p in ps); mn=any('DN' in p for p in ps)
        for p in ps:
            f,u,n,t=corners(p); V.append(p['V'][f]); N.append(n); U.append(u); T.append(t+n0); W.append(p['W'][f]); n0+=len(f)
            if morph: D.append(p['D'][:,f] if 'D' in p else np.zeros((len(KEYS),len(f),3)))
            if tint: CC.append(p['C'][f] if 'C' in p else np.ones((len(f),3)))
            if mn: DN.append(p['DN'][:,f] if 'DN' in p else np.zeros((len(KEYS),len(f),3)))
        V,N,U,T,W=map(np.concatenate,(V,N,U,T,W)); i=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,i,1); w=w/w.sum(1,keepdims=True); i=np.where(w>0,i,0)
        at=dict(POSITION=o.acc((V@C3.T).astype('f4'),'VEC3',34962,True),NORMAL=o.acc((N@C3.T).astype('f4'),'VEC3',34962),TEXCOORD_0=o.acc(np.stack([U[:,0],1-U[:,1]],1).astype('f4'),'VEC2',34962),JOINTS_0=o.acc(i.astype('u2'),'VEC4',34962),WEIGHTS_0=o.acc(w.astype('f4'),'VEC4',34962)); pr=dict(attributes=at,indices=o.acc(T.ravel().astype('u4'),'SCALAR',34963),material=len(mats)-1,mode=4); me=dict(name=name,primitives=[pr])
        if tint: at['COLOR_0']=o.acc(np.c_[np.concatenate(CC),np.ones(n0)].astype('f4'),'VEC4',34962)
        if morph:
            D=np.concatenate(D,1); pr['targets']=[]
            for k in range(len(KEYS)):
                d=D[k].astype('f8').copy(); d[np.linalg.norm(d,axis=1)<2e-5]=0; g=dict(POSITION=o.acc((d@C3.T).astype('f4'),'VEC3',34962,True))
                if mn: dn=np.concatenate([x[k] for x in DN]).copy(); dn[np.linalg.norm(dn,axis=1)<.012]=0; g['NORMAL']=o.acc((dn@C3.T).astype('f4'),'VEC3',34962)
                pr['targets'].append(g)
            me['weights']=[0.]*len(KEYS); me['extras']=dict(targetNames=KEYS)
        meshes.append(me); nodes.append(dict(name=name,mesh=len(meshes)-1,skin=0)); order.append(len(nodes)-1); print(f'   {name}: {len(T)} tris, {len(V)} vertices'+(', shapes' if morph else ''))
    anims=[]
    for n,M in clips.items():
        F=len(M); t=o.acc((np.arange(F)/fps).astype('f4'),'SCALAR',None,True); ch,sa=[],[]; Lc=LC[n]
        for b in range(nb):
            still=np.abs(Lc[:,b,:3,:3]-L0[b,:3,:3]).max()<2e-3; q=np.stack([quat(L0[b,:3,:3] if still else Lc[f,b,:3,:3]) for f in range(F)])
            for f in range(1,F):
                if q[f]@q[f-1]<0: q[f]*=-1
            sa.append(dict(input=t,output=o.acc(q.astype('f4'),'VEC4'),interpolation='LINEAR')); ch.append(dict(sampler=len(sa)-1,target=dict(node=b,path='rotation')))
            if np.abs(Lc[:,b,:3,3]-L0[b,:3,3]).max()>1e-5: sa.append(dict(input=t,output=o.acc(Lc[:,b,:3,3].astype('f4'),'VEC3'),interpolation='LINEAR')); ch.append(dict(sampler=len(sa)-1,target=dict(node=b,path='translation')))
        anims.append(dict(name=n,channels=ch,samplers=sa))
    root=dict(name=scene+'_rig',children=[par.index(-1)]+order); nodes.append(root); b=os.path.splitext(path)[0]+'.bin'; open(b,'wb').write(bytes(o.b))
    json.dump(dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[len(nodes)-1])],nodes=nodes,meshes=meshes,skins=skins,materials=mats,textures=textures,images=images,samplers=[dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)],animations=anims,accessors=o.a,bufferViews=o.v,buffers=[dict(uri=os.path.basename(b),byteLength=len(o.b))]),open(path,'w')); return mj
