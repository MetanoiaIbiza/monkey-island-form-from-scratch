# assemble.py [full|m|both] : all finished pieces (wip/part_*.npz) + clips -> out/tomeu.gltf.json (30 pictures a second) and out/tomeu_m.gltf.json (phones, 15 a second), pictures out/tomeu_*.webp
from gltf_out import *; import subprocess,shutil,re
PARTS='skin,eyes,teeth,hair,brows,clothes,rope'.split(','); LIM=dict(tomeu=(22000,700),tomeu_m=(11000,340))
def clips(step=1):
    d=np.load(A+'/wip/clips.npz'); M,c=d['M'],d['clip']; o={}
    for n in dict.fromkeys(c.tolist()):
        if n=='rest': continue
        m=M[c==n]; assert (len(m)-1)%step==0,n; o[n]=m[::step]
    return o
def faceout(d):
    """the game turns the normal of a two-sided face round when it is wound the wrong way (the face goes dark): the winding of every face follows its normals"""
    V,T=d['V'],d['T']; c=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); b=(c*d['NC'].sum(1)).sum(1)<0
    if b.any():
        o=np.arange(3)[None].repeat(len(T),0); o[b]=[0,2,1]; r=np.arange(len(T))[:,None]; d['T'],d['TU'],d['NC']=T[r,o],d['TU'][r,o],d['NC'][r,o]; print('   turned round:',int(b.sum()),'faces of',d['name'])
    return d
def coarse(d,n=32):
    """phone version: weights in steps of 1/32 (packs better; moves a point by a millimetre at most)"""
    W=d['W']; q=np.round(W*n); q[np.arange(len(q)),W.argmax(1)]+=n-q.sum(1); d['W']=(q/n).astype('f4')
    # shifts of the face shapes that nobody sees on a phone fade out: below a quarter of a millimetre, turns below three degrees
    for k,a,b in (('D',.00012,.00032),('DN',.026,.060)):
        if k in d: l=np.linalg.norm(d[k],axis=2,keepdims=True); d[k]=d[k]*sstep(a,b,l)
    return d
FLAGS=dict(tomeu='-vp 14 -vt 12 -vn 8 -af 30 -ar 12'.split(),tomeu_m='-vp 13 -vt 10 -vn 7 -af 15 -ar 11 -at 13'.split())
# phones: smaller pictures for relief and cloth; colour of the face, hair, eyes and teeth are the same files as in the full version
PHONE=dict(tomeu_skin=dict(maxNormal=768,qn=84),tomeu_clothes=dict(maxTex=768,maxNormal=768,q=80,qn=80),tomeu_prop_rope=dict(maxTex=768,maxNormal=768,q=80,qn=80))
# picture quality: what is seen from near gets more
QUAL=dict(tomeu_skin=dict(q=91,qn=90),tomeu_hair=dict(q=90),tomeu_eyes=dict(q=92),tomeu_teeth=dict(q=90),tomeu_clothes=dict(q=86,qn=88),tomeu_prop_rope=dict(q=86,qn=88))
def build(name,suffix,step):
    out=A+'/out'; tmp=A+'/wip/raw_'+name; shutil.rmtree(tmp,ignore_errors=True); os.makedirs(tmp+'/o'); P=[]
    for p in PARTS:
        q=p+suffix if os.path.exists(A+f'/wip/part_{p}{suffix}.npz') else p
        if os.path.exists(A+f'/wip/part_{q}.npz'): P.append((coarse if suffix else lambda d:d)(load_part(q) if p=='teeth' else faceout(load_part(q))))          # inside of the mouth: its normals look down on purpose, see mouth_part.py
        else: print('   no part',q)
    mj=write(tmp+'/f.gltf',P,clips(step),30//step,still=[f+'_03_r' for f in ('index','middle','ring','pinky','thumb')] if suffix else ()); [mj.get(k,{}).update(v) for t_ in (QUAL,PHONE if suffix else {}) for k,v in t_.items()]; json.dump(mj,open(tmp+'/mats.json','w')); r=subprocess.run(['node',A+'/src/pack.mjs',tmp+'/f.gltf',tmp+'/o',name,'1','0.0005',tmp+'/mats.json',*FLAGS[name]],capture_output=True,text=True); print(r.stdout[-1500:],r.stderr[-1500:]); j=json.load(open(tmp+f'/o/{name}.gltf.json')); return j,tmp+'/o'
if __name__=='__main__':
    what=sys.argv[1] if len(sys.argv)>1 else 'both'; out=A+'/out'; os.makedirs(out,exist_ok=True)
    if what in('full','both'):
        j,d=build('tomeu','',1)
        for f in os.listdir(out):
            if re.fullmatch(r'tomeu_\d+\.webp',f): os.remove(out+'/'+f)
        for f in os.listdir(d): shutil.copy(d+'/'+f,out+'/'+f)
    if what in('m','both'):
        # the phone file uses the same picture numbers; a picture of its own is only kept where it is much smaller
        j,d=build('tomeu_m','_m',2); kb=0
        for f in os.listdir(out):
            if re.fullmatch(r'tomeu_\d+_m\.webp',f): os.remove(out+'/'+f)
        for im in j['images']:
            k=re.search(r'_(\d+)\.webp',im['uri']).group(1); a,b=d+'/'+im['uri'],out+f'/tomeu_{k}.webp'; sa,sb=os.path.getsize(a),os.path.getsize(b) if os.path.exists(b) else 1e12
            if sa<.8*sb: im['uri']=f'tomeu_{k}_m.webp'; shutil.copy(a,out+'/'+im['uri']); kb+=sa/1024
            else: im['uri']=f'tomeu_{k}.webp'; kb+=sb/1024
        [m.pop('weights',0) for m in j['meshes']]; json.dump(j,open(out+'/tomeu_m.gltf.json','w'),separators=(',',':')); print('phone version: pictures KB',round(kb),'model KB',round(os.path.getsize(out+'/tomeu_m.gltf.json')/1024))
    # inside of the mouth: the game gives it nearly no sky light and its own shadow, so it stayed a black hole. a weak light of its own, through its own picture (the deep parts of the picture are dark and stay dark)
    for n in LIM:
        p=out+f'/{n}.gltf.json'
        if os.path.exists(p):
            j=json.load(open(p))
            for m in j['materials']:
                if m['name']=='tomeu_teeth': m['emissiveTexture']=dict(m['pbrMetallicRoughness']['baseColorTexture']); m['emissiveFactor']=[.22,.20,.19]
            json.dump(j,open(p,'w'),separators=(',',':'))
    for n,(t,k) in LIM.items():
        p=out+f'/{n}.gltf.json'
        if os.path.exists(p): j=json.load(open(p)); tr=sum(j['accessors'][q['indices']]['count']//3 for m in j['meshes'] for q in m['primitives']); s=os.path.getsize(p)/1024; pic=sum(os.path.getsize(out+'/'+i['uri'])/1024 for i in j['images']); print(n,'triangles',tr,'of',t,'| model KB',round(s),'of',k,'| pictures KB',round(pic),'| materials',len(j['materials']),'| shapes kept',[(m.get('extras') or {}).get('targetNames',[])[:1] and len(m['extras']['targetNames']) for m in j['meshes']],'| clips',[a['name'] for a in j['animations']])
