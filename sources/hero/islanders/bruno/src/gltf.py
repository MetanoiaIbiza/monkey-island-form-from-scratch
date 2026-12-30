# gltf.py <output name> <part,part,...> [key=value ...] : writes the figure as glTF without Blender (skeleton, skinned pieces, face shapes, clips), then packs it with gltfpack -> out/<name>.gltf.json + pictures
#   fps=30        pictures a second of the clips        suf=_m     use the light pieces wip/part_<name>_m.npz and light pictures where they exist
#   nn=8 vp=14    bits of normals and positions          clips=a,b  only these clips
# src/pictures.json: number, longest side and quality of every picture; m = the smaller one for phones (bruno_<i>_m.webp)
# Blender space (z up, figure looks along -y) -> glTF space (y up, figure looks along +z): (x,y,z) -> (x,z,-y)
import sys,os,json,math,base64,subprocess,tempfile,shutil; from paths import S,A
from kit import *; from rest import rest
C3=np.array([[1.,0,0],[0,0,1],[0,-1,0]]); C4=np.eye(4); C4[:3,:3]=C3; N_=lambda p:'bruno_'+p
def quat(R):
    """rotation matrices (n,3,3) -> quaternions x,y,z,w, neighbours on the same half of the sphere"""
    R=np.asarray(R,float); q=np.empty((len(R),4)); m00,m11,m22=R[:,0,0],R[:,1,1],R[:,2,2]; K=np.empty((len(R),4,4)); K[:,0]=np.stack([m00-m11-m22,R[:,0,1]+R[:,1,0],R[:,0,2]+R[:,2,0],R[:,2,1]-R[:,1,2]],1); K[:,1]=np.stack([R[:,0,1]+R[:,1,0],m11-m00-m22,R[:,1,2]+R[:,2,1],R[:,0,2]-R[:,2,0]],1); K[:,2]=np.stack([R[:,0,2]+R[:,2,0],R[:,1,2]+R[:,2,1],m22-m00-m11,R[:,1,0]-R[:,0,1]],1); K[:,3]=np.stack([R[:,2,1]-R[:,1,2],R[:,0,2]-R[:,2,0],R[:,1,0]-R[:,0,1],m00+m11+m22],1)
    w,v=np.linalg.eigh(K/3); q=v[:,:,-1]; q[q[:,3]<0]*=-1
    for i in range(1,len(q)):
        if q[i]@q[i-1]<0: q[i]*=-1
    return q
class Out:
    def __init__(s): s.j=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(name='Scene',nodes=[])],nodes=[],meshes=[],materials=[],textures=[],images=[],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)],accessors=[],bufferViews=[],buffers=[],skins=[],animations=[]); s.b=bytearray()
    def acc(s,a,kind,ct,target=None,mm=False,norm=False):
        a=np.ascontiguousarray(a); s.b+=b'\0'*(-len(s.b)%4); v=dict(buffer=0,byteOffset=len(s.b),byteLength=a.nbytes)
        if target: v['target']=target
        s.b+=a.tobytes(); s.j['bufferViews'].append(v); d=dict(bufferView=len(s.j['bufferViews'])-1,componentType=ct,count=len(a),type=kind)
        if norm: d['normalized']=True
        if mm: d['min']=a.min(0).reshape(-1).tolist(); d['max']=a.max(0).reshape(-1).tolist()
        s.j['accessors'].append(d); return len(s.j['accessors'])-1
def skeleton(o):
    r=np.load(A+'/wip/rig.npz'); names=[str(n) for n in r['names']]; par=[names.index(str(p)) if str(p) else -1 for p in r['parent']]; M=r['mat'].astype(float); G=np.einsum('ij,njk->nik',C4,M); node={}; kids={}
    for i,n in enumerate(names):
        L=G[i] if par[i]<0 else np.linalg.inv(G[par[i]])@G[i]; q=quat(L[None,:3,:3])[0]; o.j['nodes'].append(dict(name=n,translation=[round(float(x),7) for x in L[:3,3]],rotation=[round(float(x),7) for x in q])); node[i]=len(o.j['nodes'])-1; kids.setdefault(par[i],[]).append(i)
    for i,c in kids.items():
        if i>=0: o.j['nodes'][node[i]]['children']=[node[k] for k in c]
    if os.path.exists(A+'/wip/clips.npz'):                            # fingers rest in the grip of 'listen': their tracks fall away wherever they do not move
        z=np.load(A+'/wip/clips.npz'); k=[str(c) for c in z['clip']].index('listen'); P=np.einsum('nij,njk->nik',z['M'][k].astype(float),M)
        for i,n in enumerate(names):
            if n.split('_')[0] in ('thumb','index','middle','ring','pinky'): L=np.linalg.inv(P[par[i]])@P[i]; o.j['nodes'][node[i]]['rotation']=[round(float(x),7) for x in quat(L[None,:3,:3])[0]]
    I=np.linalg.inv(G).transpose(0,2,1).astype('f4').reshape(-1,16); I[:,[3,7,11]]=0; I[:,15]=1; o.j['skins']=[dict(name='bruno_rig',joints=[node[i] for i in range(len(names))],inverseBindMatrices=o.acc(I,'MAT4',5126))]; return names,par,M,node,[node[i] for i in kids[-1]]
def texture(o,png,used):
    if png not in used: used[png]=len(o.j['textures']); o.j['images'].append(dict(name=os.path.basename(png)[:-4],uri=png,mimeType='image/webp')); o.j['textures'].append(dict(sampler=0,source=len(o.j['images'])-1))
    return used[png]
def material(o,m,done,used,suf):
    n=m['material']
    if n in done: return done[n]
    def pic(t): l=t[:-4]+suf+'.png'; return l if suf and os.path.exists(tex_path(l)) else t
    p=dict(metallicFactor=0,roughnessFactor=m.get('rough',.8))
    if m.get('tex'): p['baseColorTexture']=dict(index=texture(o,pic(m['tex']),used))
    if m.get('color'): p['baseColorFactor']=list(m['color'])+[1]
    d=dict(name=n,pbrMetallicRoughness=p)
    if m.get('rtex'): p['metallicRoughnessTexture']=dict(index=texture(o,pic(m['rtex']),used))
    if m.get('ntex'): d['normalTexture']=dict(index=texture(o,pic(m['ntex']),used),**({'scale':m['nscale']} if 'nscale' in m else {}))
    if m.get('alpha','OPAQUE')=='MASK': d.update(alphaMode='MASK',alphaCutoff=m.get('cut',.5))
    if m.get('double'): d['doubleSided']=True
    o.j['materials'].append(d); done[n]=len(o.j['materials'])-1; return done[n]
def piece(o,name,suf,done,used,skin,NN):
    f=name+suf if suf and os.path.exists(A+f'/wip/part_{name}{suf}.npz') else name; q=load_part(f); T=q['T']; mp=A+f'/wip/morph_{f}.npz'; D=None
    if os.path.exists(mp):
        z=np.load(mp); names=[str(x) for x in z['names']]; k=np.unique(np.round(q['V'],6),axis=0,return_inverse=True)[1].ravel(); V0=q['V'].astype(float); V1,D=rest(V0,z['D'].astype('f8'),names); q['NC']=nrm(q['NC']+(_vn(V1,T,k)-_vn(V0,T,k))[T]) if name=='head' else q['NC']; q['V']=V1
    V,U,N,W,I,src=split_corners(q['V'],T,q['TU'],q['NC'],q['W']); at={}
    J=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,J,1); w=w/np.maximum(w.sum(1,keepdims=True),1e-9); J=np.where(w>0,J,0); w8=np.floor(w*255+.5); w8[:,0]+=255-w8.sum(1)
    at=dict(POSITION=o.acc((V@C3.T).astype('f4'),'VEC3',5126,34962,True),NORMAL=o.acc(nrm(N@C3.T).astype('f4'),'VEC3',5126,34962),TEXCOORD_0=o.acc(np.stack([U[:,0],1-U[:,1]],1).astype('f4'),'VEC2',5126,34962),JOINTS_0=o.acc(J.astype('u1'),'VEC4',5121,34962),WEIGHTS_0=o.acc(w8.astype('u1'),'VEC4',5121,34962,norm=True)); pr=dict(attributes=at,indices=o.acc(I.astype('u4').ravel(),'SCALAR',5125,34963),material=material(o,q['mat'],done,used,suf)); me=dict(name=q['mat']['material'],primitives=[pr])
    if D is not None:
        tg=[]; base=_vn(q['V'],T,k)
        for d in D:
            d=np.where(np.abs(d)<2e-5,0,d); t=dict(POSITION=o.acc((d[src]@C3.T).astype('f4'),'VEC3',5126,34962,True))
            if NN: dn=_vn(q['V']+d,T,k)-base; dn[np.abs(dn).max(1)<.012]=0; t['NORMAL']=o.acc((dn[src]@C3.T).astype('f4'),'VEC3',5126,34962)
            tg.append(t)
        pr['targets']=tg; me['weights']=[0]*len(D); me['extras']=dict(targetNames=names)
    o.j['meshes'].append(me); o.j['nodes'].append(dict(name=q['mat'].get('node',q['mat']['material']),mesh=len(o.j['meshes'])-1,skin=0)); print(f'  {f:12s} {q["mat"]["material"]:20s} {len(T):6d} triangles {len(V):6d} vertices',len(D) if 'targets' in pr else 0,'shapes'); return len(o.j['nodes'])-1,len(T)
def _vn(V,T,k):
    a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]]; fn=nrm(np.cross(b-a,c-a)); N=np.zeros((k.max()+1,3))
    for i,(p,q,r) in enumerate(((a,b,c),(b,c,a),(c,a,b))): u,v=nrm(q-p),nrm(r-p); np.add.at(N,k[T[:,i]],fn*np.arccos(np.clip((u*v).sum(1),-1,1))[:,None])
    return nrm(N)[k]
def clips(o,names,par,M,node,only):
    """skin matrices of every picture (wip/clips.npz from acts.py) -> local turns of the bones"""
    z=np.load(A+'/wip/clips.npz'); cn=[str(x) for x in z['clip']]; order=[str(x) for x in z['order']]; dur={str(a):float(b) for a,b in zip(z['order'],z['seconds'])}
    for c in order:
        if only and c not in only: continue
        i=[k for k,x in enumerate(cn) if x==c]; Sm=z['M'][i].astype(float); t=(z['u'][i]*dur[c]).astype('f4'); G=np.einsum('fnij,njk->fnik',Sm,M); an=dict(name=c,channels=[],samplers=[]); ti=o.acc(t,'SCALAR',5126,mm=True)
        for b in range(len(names)):
            L=np.einsum('ij,fjk->fik',C4,G[:,b]) if par[b]<0 else np.linalg.inv(G[:,par[b]])@G[:,b]; q=quat(L[:,:3,:3]).astype('f4'); an['samplers'].append(dict(input=ti,output=o.acc(q,'VEC4',5126),interpolation='LINEAR')); an['channels'].append(dict(sampler=len(an['samplers'])-1,target=dict(node=node[b],path='rotation'))); tr=L[:,:3,3]
            if np.ptp(tr,axis=0).max()>2e-5 or np.abs(tr[0]-np.array(o.j['nodes'][node[b]]['translation'])).max()>2e-5: an['samplers'].append(dict(input=ti,output=o.acc(tr.astype('f4'),'VEC3',5126),interpolation='LINEAR')); an['channels'].append(dict(sampler=len(an['samplers'])-1,target=dict(node=node[b],path='translation')))
        o.j['animations'].append(an)
    return dur
def build(name,parts,fps=30,suf='',nn=8,vp=14,only=None,vt=12,normals=('head',),picname=None):
    o=Out(); names,par,M,node,roots=skeleton(o); done,used={},{}; tris=0; top=list(roots)
    for p in parts: i,n=piece(o,p,suf,done,used,0,p in normals); top.append(i); tris+=n
    o.j['nodes'].append(dict(name='bruno',children=top)); o.j['scenes'][0]['nodes']=[len(o.j['nodes'])-1]; dur=clips(o,names,par,M,node,only) if os.path.exists(A+'/wip/clips.npz') else {}
    if not o.j['animations']: del o.j['animations']
    out=A+'/out'; os.makedirs(out,exist_ok=True); tmp=tempfile.mkdtemp(dir=A+'/wip'); env=dict(os.environ,NPMTOOLS=S+'/npmtools'); P=json.load(open(A+'/src/pictures.json')); kb=0
    for im in o.j['images']:
        k=im['uri']; e=P[k]; m=e.get('m') if suf else None; f=f"bruno_{e['i']}{'_m' if m else ''}.webp"; m=m or e; im['uri']=f; r=subprocess.run(['node',A+'/src/webp.mjs',tex_path(k),out+'/'+f,str(m.get('side',1024)),str(m.get('q',82))],env=env,capture_output=True,text=True); print('  ',r.stdout.strip(),r.stderr[-300:]); kb+=os.path.getsize(out+'/'+f)/1024; shutil.copy(out+'/'+f,tmp+'/'+f)
    o.j['buffers']=[dict(uri='b.bin',byteLength=len(o.b))]; open(tmp+'/b.bin','wb').write(o.b); json.dump(o.j,open(tmp+'/b.gltf','w'))
    subprocess.run([S+'/npmtools/node_modules/.bin/gltfpack','-i',tmp+'/b.gltf','-o',tmp+'/c.gltf','-cc','-tr','-kn','-km','-ke','-si','1','-vp',str(vp),'-vt',str(vt),'-vn',str(nn),'-af',str(fps)],check=True)
    c=json.load(open(tmp+'/c.gltf'))
    for b in c['buffers']:
        if 'uri' in b and not b['uri'].startswith('data:'): b['uri']='data:application/octet-stream;base64,'+base64.b64encode(open(tmp+'/'+b['uri'],'rb').read()).decode()
    for n in c['nodes']:
        if 'mesh' in n: n['name']=c['materials'][c['meshes'][n['mesh']]['primitives'][0]['material']]['name']
    for im in c['images']: im['uri']=os.path.basename(im['uri'])
    short=lambda v:float(f'{v:.7g}') if isinstance(v,float) else v
    for a in c['accessors']:
        for k in ('min','max'):
            if k in a: a[k]=[short(v) for v in a[k]]
    c['asset']=dict(version='2.0',generator='gltfpack'); f=out+f'/{name}.gltf.json'; json.dump(c,open(f,'w'),separators=(',',':')); shutil.rmtree(tmp); tt=sum(c['accessors'][p['indices']]['count']//3 for m in c['meshes'] for p in m['primitives']); sh=[len(m.get('extras',{}).get('targetNames',[])) for m in c['meshes']]
    print(f'{name}.gltf.json: {tt} triangles, {os.path.getsize(f)/1024:.0f} KB, pictures {kb:.0f} KB, {len(c["materials"])} materials: '+', '.join(m['name'] for m in c['materials'])+f' | shape names per mesh {sh} | clips '+', '.join(f'{a["name"]} {dur[a["name"]]:.1f} s' for a in c.get('animations',[])))
if __name__=='__main__':
    kv=dict(a.split('=') for a in sys.argv[3:]); build(sys.argv[1],sys.argv[2].split(','),float(kv.get('fps',30)),kv.get('suf',''),int(kv.get('nn',8)),int(kv.get('vp',14)),kv['clips'].split(',') if 'clips' in kv else None)
