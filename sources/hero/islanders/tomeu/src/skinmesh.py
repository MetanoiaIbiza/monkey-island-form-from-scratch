# skinmesh.py : visible skin of the figure (head below the cap, neck, forearms, hands, ankles) with its own picture layout; right arm and foot share the picture of the left one.  -> wip/skin_hi.npz (full mesh, corner uv), wip/skin_maps.npz (2048 texel maps: triangle, barycentrics)
from tbase import *; from uvmap import body_tris
B=load(); z=np.load(A+'/wip/base.npz'); T,UV,_=body_tris(z); isl=np.load(A+'/wip/islands.npz')['isl']; co=B.co; zA=np.load(S+'/hero/heads/A/wip/base.npz'); cA=zA['co']*1000; N=vnorm(co,T,False); cT=cA[T].mean(1); c=co[T].mean(1)
s=75*np.arctan2(cT[:,0],-(cT[:,1]+75)); CAPL=np.array([(0,1744),(40,1742),(70,1732),(95,1722),(130,1712),(180,1700),(236,1694)],float); up=np.interp(np.abs(s),*CAPL.T)+15
wn=lambda *b:B.W[:,[B.bi[x] for x in b]].sum(1)[T].mean(1); al=lambda P,a,b:((P-B.head[a])@nrm(B.tail[b]-B.head[a]) if False else 0)
ch=np.full(len(T),-1); hd=(isl==1)&(cT[:,2]<up); ch[hd]=0; vc=UV[...,1].mean(1); ch[hd&(vc>.668)]=5; ch[hd&(vc<.299)]=6       # nape behind the ears: own small islands
nk=(isl==0)&((wn('neck_01')>.35)|(wn('head')>.3))&(c[:,2]>1.36); ch[nk]=1
for k,sd in ((1,'l'),(-1,'r')):
    e=B.head['lowerarm_'+sd]; d=nrm(B.head['hand_'+sd]-e); u=nrm(B.head['upperarm_'+sd]-e); q=c-e; arm=(isl==0)&(wn('lowerarm_'+sd,'upperarm_'+sd,'hand_'+sd)>.7)&(c[:,0]*k>0); up_=q@u; ch[arm&((q@d>0)|(up_<.085))]=2; h=isl==(3 if k>0 else 2); ch[h]=3
    ft=(isl==0)&(wn('calf_'+sd,'foot_'+sd)>.7)&(c[:,2]<.20)&(c[:,2]>.035)&(c[:,0]*k>0); ch[ft]=4; ff=(isl==(4 if k<0 else 5))|(isl==(5 if k<0 else 4)); 
keep=ch>=0; T,UV,ch,c=T[keep],UV[keep],ch[keep],c[keep]; right=(c[:,0]<0)&(ch>=2)&(ch<=4)
# right side: uv of the mirrored left side
for a,k in ((2,None),(3,None),(4,None)):
    m=(ch==a)&right; 
    if not m.any(): continue
    l=(ch==a)&~right; ul,ur=UV[l].reshape(-1,2),UV[m].reshape(-1,2); cx=(ul[:,0].min()+ul[:,0].max()+ur[:,0].min()+ur[:,0].max())/4; q=UV[m].copy(); q[...,0]=2*cx*1-q[...,0]; UV[m]=q; from scipy.spatial import cKDTree; print('chart',a,'mirror check',np.abs(cKDTree(ul).query(q.reshape(-1,2))[0]).max().round(4))
# layout: chart -> (scale, quarter turns, x, y) in pixels of the 1024 picture
box={}
for a in range(7): q=UV[ch==a].reshape(-1,2); box[a]=(q.min(0),q.max(0)); print('chart',a,'tris',int((ch==a).sum()),'box',q.min(0).round(3),q.max(0).round(3),'size px at 2048',((q.max(0)-q.min(0))*2048).round())
LAY=json.load(open(A+'/src/skin_layout.json')) if os.path.exists(A+'/src/skin_layout.json') else {}
out=np.zeros_like(UV)
for a in range(7):
    lo,hi=box[a]; sc,rot,x,y=LAY.get(str(a),(1.,0,0,0)); q=(UV[ch==a]-lo)*2048*sc; h=(hi-lo)*2048*sc
    if rot==1: q=np.stack([h[1]-q[...,1],q[...,0]],-1); h=h[::-1]
    if rot==3: q=np.stack([q[...,1],h[0]-q[...,0]],-1); h=h[::-1]
    out[ch==a]=np.stack([x+q[...,0],1024-y-h[1]+q[...,1]],-1)/1024; print('chart',a,'px',[round(float(v)) for v in (x,y,x+h[0],y+h[1])])
# the piece of the face: eyes, nose, cheeks and brow get most of its room, what lies under cap and beard little (smooth curves, so the picture stays in one piece)
from scipy.interpolate import PchipInterpolator as Pc
k=ch==0; X,Y=out[k][...,0]*1024,1024-out[k][...,1]*1024; mid=np.abs(cA[T[k]][...,0])<.5; x0=np.median(X[mid&(cA[T[k]][...,2]>1660)]); y0,y1=Y.min(),Y.max(); zf=lambda z_:float(np.median(Y[mid&(np.abs(cA[T[k]][...,2]-z_)<4)&(cA[T[k]][...,1]<-100)])); print('face middle',x0.round(1),'rows',y0.round(),y1.round(),'nose base',zf(1650),'lip',zf(1634))
r=min(x0-X.min(),X.max()-x0); fx=Pc([-r-40,-r,-r*.82,-r*.42,-r*.20,0,r*.20,r*.42,r*.82,r,r+40],np.array([-1.03,-1.,-.93,-.63,-.32,0,.32,.63,.93,1.,1.03])*r); h=y1-y0; ya,yb=(zf(1648)-y0)/h,(zf(1622)-y0)/h; fy=Pc([0,.03,ya,yb,1],[0,.022,ya*1.36,ya*1.36+(yb-ya)*1.12,1.]); print('rows: nose base',ya.round(3),'->',(ya*1.36).round(3),'under lip',yb.round(3),'->',float(fy(yb)).__round__(3))
out[k]=np.stack([(x0+fx(np.clip(X-x0,-r-39,r+39)))/1024,1-(y0+fy((Y-y0)/h)*h)/1024],-1)
W=B.W; u,i=np.unique(T,return_inverse=True); T2=i.reshape(-1,3)
np.savez(A+'/wip/skin_hi.npz',V=co[u],N=N[u],T=T2,TU=out,chart=ch,right=right,W=W[u],PA=cA[u],src=u)
if LAY:
    src=~right; tid,bar=uvmap(out[src],2048); ids=np.flatnonzero(src); t=np.where(tid>=0,ids[np.maximum(tid,0)],-1); np.savez(A+'/wip/skin_maps.npz',tid=t.astype('i4'),bar=bar.astype('f4')); print('filled',(t>=0).mean().round(3)); im=np.zeros((1024,1024,3),'u1'); cc=np.array([(230,150,140),(200,200,120),(140,200,160),(150,160,230),(210,150,210),(180,180,180),(150,150,150)]); m=t[::2,::2]; im[m>=0]=cc[ch[m[m>=0]]]; Image.fromarray(im).save(A+'/wip/atlas.png')
