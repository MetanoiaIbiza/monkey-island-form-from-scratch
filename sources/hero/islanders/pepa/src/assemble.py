# assemble.py [full|m|both] : all finished pieces (wip/part_*.npz) + clips -> out/pepa.gltf.json (30 pictures a second) and out/pepa_m.gltf.json (phones, 15 a second), pictures out/pepa_*.webp
from gltf_out import *; import subprocess,shutil,re
OUT=os.environ.get('OUT',A+'/out'); PARTS='skin,eyes,teeth,lashes,hair,clothes,bowl,ladle'.split(','); LIM=dict(pepa=(22000,700),pepa_m=(11000,340))
def clips(step=1):
    d=np.load(A+'/wip/clips.npz'); M,c=d['M'],d['clip']; o={}
    for n in dict.fromkeys(c.tolist()):
        if n=='rest': continue
        m=M[c==n]
        if (len(m)-1)%step: m=np.concatenate([m,m[-1:]])          # an odd number of steps: the last pose stands one picture longer
        o[n]=m[::step]
    return o
FLAGS=dict(pepa='-vp 14 -vt 12 -vn 8 -af 30 -ar 12'.split(),pepa_m='-vp 14 -vt 11 -vn 7 -af 15 -ar 11 -at 14'.split())
# size and quality of the pictures: the face first, cloth relief last. the phone version gets pictures of its own only where that saves much
PICS=dict(pepa=dict(pepa_skin=dict(maxTex=1024,q=92,maxNormal=1024,qn=90),pepa_eyes=dict(q=90),pepa_teeth=dict(q=84),pepa_hair=dict(q=86),pepa_clothes=dict(maxTex=1024,q=84,maxNormal=1024,qn=84)),
    pepa_m=dict(pepa_skin=dict(maxTex=1024,q=84,maxNormal=1024,qn=80),pepa_eyes=dict(q=90),pepa_teeth=dict(q=84),pepa_hair=dict(q=80),pepa_clothes=dict(maxTex=1024,q=74,maxNormal=512,qn=82)))
def build(name,suffix,step):
    out=OUT; tmp=A+'/wip/raw_'+name; shutil.rmtree(tmp,ignore_errors=True); os.makedirs(tmp+'/o'); P=[]
    for p in PARTS:
        if p=='bowl': P.append(load_part(p)); continue          # the bowl stands right in front of the camera: round on phones too
        q=p+suffix if os.path.exists(A+f'/wip/part_{p}{suffix}.npz') else p; P.append(load_part(q))
        if suffix and q==p: print('   thick part used for the phone:',p)
    mj=write(tmp+'/f.gltf',P,clips(step),30//step)
    for k_,v_ in PICS[name].items(): mj.setdefault(k_,{}).update(v_)
    json.dump(mj,open(tmp+'/mats.json','w')); r=subprocess.run(['node',A+'/src/pack.mjs',tmp+'/f.gltf',tmp+'/o',name,'1','0.0005',tmp+'/mats.json',*FLAGS[name]],capture_output=True,text=True); print(r.stdout[-1500:],r.stderr[-1500:]); f=tmp+f'/o/{name}.gltf.json'; j=json.load(open(f))
    for n in j['nodes']:          # the lashes are the mesh with shapes that uses the hair material
        if 'mesh' in n and n['name']=='pepa_hair' and (j['meshes'][n['mesh']].get('extras') or {}).get('targetNames'): n['name']='pepa_lashes'
    json.dump(j,open(f,'w'),separators=(',',':')); return j,tmp+'/o'
if __name__=='__main__':
    what=sys.argv[1] if len(sys.argv)>1 else 'both'; out=OUT; os.makedirs(out,exist_ok=True)
    if what in('full','both'):
        j,d=build('pepa','',1)
        for f in os.listdir(out):
            if re.fullmatch(r'pepa_\d+\.webp',f): os.remove(out+'/'+f)
        for f in os.listdir(d): shutil.copy(d+'/'+f,out+'/'+f)
    if what in('m','both'):
        # the phone file uses the same picture numbers; a picture of its own is only kept where it is much smaller
        j,d=build('pepa_m','_lo',2); kb=0
        for f in os.listdir(out):
            if re.fullmatch(r'pepa_\d+_m\.webp',f): os.remove(out+'/'+f)
        for im in j['images']:
            k=re.search(r'_(\d+)\.webp',im['uri']).group(1); a,b=d+'/'+im['uri'],out+f'/pepa_{k}.webp'; sa,sb=os.path.getsize(a),os.path.getsize(b) if os.path.exists(b) else 1e12
            if sa<.8*sb: im['uri']=f'pepa_{k}_m.webp'; shutil.copy(a,out+'/'+im['uri']); kb+=sa/1024
            else: im['uri']=f'pepa_{k}.webp'; kb+=sb/1024
        if os.path.exists(out+'/pepa_4.webp') and os.path.getsize(out+'/pepa_4.webp')<4000 and not os.path.exists(out+'/pepa_4_m.webp'): shutil.copy(out+'/pepa_4.webp',out+'/pepa_4_m.webp')      # the loader of the game renames pepa_4 on phones (an old rule for the hair): the same small picture under that name too, so nothing is missing as long as the rule stays
        json.dump(j,open(out+'/pepa_m.gltf.json','w'),separators=(',',':')); print('phone version: pictures KB',round(kb),'model KB',round(os.path.getsize(out+'/pepa_m.gltf.json')/1024))
    for n,(t,k) in LIM.items():
        p=out+f'/{n}.gltf.json'
        if os.path.exists(p): j=json.load(open(p)); tr=sum(j['accessors'][q['indices']]['count']//3 for m in j['meshes'] for q in m['primitives']); s=os.path.getsize(p)/1024; pic=sum(os.path.getsize(out+'/'+i['uri'])/1024 for i in j['images']); print(n,'triangles',tr,'of',t,'| model KB',round(s),'of',k,'| pictures KB',round(pic),'| materials',len(j['materials']),'| shapes kept',[len((m.get('extras') or {}).get('targetNames',[])) for m in j['meshes']],'| clips',[a['name'] for a in j['animations']])
    for n in ('pepa','pepa_m'): shutil.rmtree(A+'/wip/raw_'+n,ignore_errors=True)
