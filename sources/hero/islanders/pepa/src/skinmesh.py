# skinmesh.py : visible skin of the figure (head below the cap, neck, forearms, hands, ankles) with its own picture layout; right arm and foot share the picture of the left one.  -> wip/skin_hi.npz (full mesh, corner uv), wip/skin_maps.npz (2048 texel maps: triangle, barycentrics)
from tbase import *; from uvmap import body_tris
B=load(); z=np.load(A+'/wip/base.npz'); T,UV,_=body_tris(z); isl=np.load(A+'/wip/islands.npz')['isl']; co=B.co; zA=np.load(S+'/hero/heads/A/wip/base.npz'); cA=zA['co']*1000; N=vnorm(co,T,False); cT=cA[T].mean(1); c=co[T].mean(1)
s=75*np.arctan2(cT[:,0],-(cT[:,1]+75)); from flow import hairline; up=hairline(s)+np.interp(np.abs(s),[0,60,95,125,150,236],[24,24,26,16,20,22])      # the scalp above this line is covered by the hair
wn=lambda *b:B.W[:,[B.bi[x] for x in b]].sum(1)[T].mean(1); al=lambda P,a,b:((P-B.head[a])@nrm(B.tail[b]-B.head[a]) if False else 0)
ch=np.full(len(T),-1); hd=(isl==1)&(cT[:,2]<up); ch[hd]=0; vc=UV[...,1].mean(1); ch[hd&(vc>.668)]=5; ch[hd&(vc<.299)]=6       # nape behind the ears: own small islands
ph=np.abs(np.arctan2(c[:,0],-(c[:,1]+.022))); zn=np.interp(ph,[0,.6,1.1,1.57,2.2,3.14],[1.256,1.262,1.280,1.300,1.312,1.318]); nk=(isl==0)&(c[:,2]>zn)&(np.abs(c[:,0])<.128); ch[nk]=1      # neck and what the wide neckline of the blouse shows
for k,sd in ((1,'l'),(-1,'r')):
    e=B.head['lowerarm_'+sd]; d=nrm(B.head['hand_'+sd]-e); u=nrm(B.head['upperarm_'+sd]-e); q=c-e; arm=(isl==0)&(wn('lowerarm_'+sd,'upperarm_'+sd,'hand_'+sd)>.7)&(c[:,0]*k>0); up_=q@u; ch[arm&((q@d>0)|(up_<.085))]=2; h=isl==(3 if k>0 else 2); ch[h]=3
    ft=(isl==0)&(wn('calf_'+sd,'foot_'+sd)>.7)&(c[:,2]<.20)&(c[:,2]>.035)&(c[:,0]*k>0); ft[:]=False; ch[ft]=4; ff=(isl==(4 if k<0 else 5))|(isl==(5 if k<0 else 4)); 
keep=ch>=0; T,UV,ch,c=T[keep],UV[keep],ch[keep],c[keep]; right=(c[:,0]<0)&(ch>=2)&(ch<=4)
# right side: uv of the mirrored left side
for a,k in ((2,None),(3,None),(4,None)):
    m=(ch==a)&right; 
    if not m.any(): continue
    l=(ch==a)&~right; ul,ur=UV[l].reshape(-1,2),UV[m].reshape(-1,2); cx=(ul[:,0].min()+ul[:,0].max()+ur[:,0].min()+ur[:,0].max())/4; q=UV[m].copy(); q[...,0]=2*cx*1-q[...,0]; UV[m]=q; from scipy.spatial import cKDTree; print('chart',a,'mirror check',np.abs(cKDTree(ul).query(q.reshape(-1,2))[0]).max().round(4))
# neck and neckline: the front gets more picture points than the back
m=ch==1; q=UV[m]; fr=np.abs(co[T[m]][:,:,0]).max(1)<.012; yy=co[T[m]][:,:,1].mean(1); u0=q[fr&(yy<-.05)][...,0].mean(); print('front of the neck at u',u0.round(3)); d=q[...,0]-u0; e=np.abs(d); UV[m]=np.stack([np.sign(d)*(np.minimum(e,.085)*1.08+np.maximum(e-.085,0)*.42),q[...,1]*.66],-1)
# layout: chart -> (scale, quarter turns, x, y) in pixels of the 1024 picture
box={}
for a in [a for a in range(7) if (ch==a).any()]: q=UV[ch==a].reshape(-1,2); box[a]=(q.min(0),q.max(0)); print('chart',a,'tris',int((ch==a).sum()),'box',q.min(0).round(3),q.max(0).round(3),'size px at 2048',((q.max(0)-q.min(0))*2048).round())
LAY=json.load(open(A+'/src/skin_layout.json')) if os.path.exists(A+'/src/skin_layout.json') else {}
out=np.zeros_like(UV)
for a in box:
    lo,hi=box[a]; sc,rot,x,y=LAY.get(str(a),(1.,0,0,0)); q=(UV[ch==a]-lo)*2048*sc; h=(hi-lo)*2048*sc
    if rot==1: q=np.stack([h[1]-q[...,1],q[...,0]],-1); h=h[::-1]
    if rot==3: q=np.stack([q[...,1],h[0]-q[...,0]],-1); h=h[::-1]
    out[ch==a]=np.stack([x+q[...,0],1024-y-h[1]+q[...,1]],-1)/1024; print('chart',a,'px',[round(float(v)) for v in (x,y,x+h[0],y+h[1])])
W=B.W; u,i=np.unique(T,return_inverse=True); T2=i.reshape(-1,3)
np.savez(A+'/wip/skin_hi.npz',V=co[u],N=N[u],T=T2,TU=out,chart=ch,right=right,W=W[u],PA=cA[u],src=u)
if LAY:
    src=~right; tid,bar=uvmap(out[src],2048); ids=np.flatnonzero(src); t=np.where(tid>=0,ids[np.maximum(tid,0)],-1); np.savez(A+'/wip/skin_maps.npz',tid=t.astype('i4'),bar=bar.astype('f4')); print('filled',(t>=0).mean().round(3)); im=np.zeros((1024,1024,3),'u1'); cc=np.array([(230,150,140),(200,200,120),(140,200,160),(150,160,230),(210,150,210),(180,180,180),(150,150,150)]); m=t[::2,::2]; im[m>=0]=cc[ch[m[m>=0]]]; Image.fromarray(im).save(A+'/wip/atlas.png')
