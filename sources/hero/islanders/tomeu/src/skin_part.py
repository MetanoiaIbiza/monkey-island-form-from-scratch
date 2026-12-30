# skin_part.py [head=n] [arm=n] [out=_m] : visible skin -> game mesh (reduced, original vertices and uvs kept) and its normal map (fine relief + the shape lost by the reduction) -> wip/part_skin.npz, tex/skin_n.png
from garm import *; from posekit import Skel,unit
H=np.load(A+'/wip/skin_hi.npz'); V,N,T,TU,ch,W,right,PA=(H[k] for k in ('V','N','T','TU','chart','W','right','PA')); tgt=dict(head=4000,arm=1050,out=''); tgt.update(a.split('=') for a in sys.argv[1:]); tgt['head'],tgt['arm']=int(tgt['head']),int(tgt['arm']); SUF=tgt['out']
# skin stays inside the openings of the shirt: points that stand out of the collar or of a rolled cuff (or nearly touch it) are drawn in, softly fading outside of the opening
def inside(piece,sel,axis,margin,most,fade,V):
    """axis: (points, unit directions) of the limb per vertex; margin: how far the skin stays away from the cloth"""
    d_=np.load(A+'/wip/lo_shirt.npz'); ps=[str(n) for n in d_['pieces']]; tn=np.isin(d_['TP'],[ps.index(p) for p in piece]); tN,nN=d_['T'][tn],d_['N'][tn]; bN=BVH(d_['V'],tN); c_=np.flatnonzero(sel); C_,F_,D_,b_=bN.near(V[c_]); n_=nrm((nN[F_]*b_[:,:,None]).sum(1)); P0,X=axis(V[c_]); ra=V[c_]-P0; ra=ra-(ra*X).sum(1,keepdims=True)*X; n_=n_-(n_*X).sum(1,keepdims=True)*X; n_=nrm(n_)*np.where((n_*ra).sum(1)<0,-1,1)[:,None]; n_=nrm(n_+.6*nrm(ra))
    sd=((V[c_]-C_)*n_).sum(1); td=np.sqrt(np.maximum(D_**2-sd**2,0)); mv=np.clip(sd+margin,0,most)*(1-sstep(.003,fade,td)); q=np.zeros((len(V),3)); q[c_]=-n_*np.minimum(mv,np.linalg.norm(ra,axis=1)*.35)[:,None]; e_=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]])
    for _ in range(4):
        a_=np.zeros((len(V),3)); w_=np.zeros(len(V)); [(np.add.at(a_,e_[:,i],q[e_[:,1-i]]),np.add.at(w_,e_[:,i],1)) for i in (0,1)]; a_/=np.maximum(w_,1)[:,None]; on=(np.linalg.norm(q,axis=1)>0)[:,None]; q=np.where(on,.7*q+.3*a_,.45*a_)
    print(piece,'skin drawn in by up to mm',round(np.linalg.norm(q,axis=1).max()*1000,1),'points',int((np.linalg.norm(q,axis=1)>1e-4).sum())); return V+q
CUT=np.zeros(len(T),bool)
if os.path.exists(A+'/wip/lo_shirt.npz'):
    V0_=V.copy(); g_=Skel.stored(A+'/wip/rig.npz').P0; zN=np.load(A+'/wip/lo_shirt.npz')['V'][:,2].max(); V=inside(['N'],(np.abs(V[:,2]-zN)<.06)&(np.abs(V[:,0])<.10),lambda P:(np.array([0,-.035,0])+0*P,np.tile([0,0,1.],(len(P),1))),.0045,.014,.016,V)
    for s_ in 'lr':
        a_,b_=g_['upperarm_'+s_],g_['lowerarm_'+s_]; u_=unit(b_-a_); l_=(V-a_)@u_; at_=np.isin(ch,(2,3))&(np.sign(V[T].mean(1)[:,0])==np.sign(a_[0])); cut_=at_&(l_[T]<.0985).any(1); CUT|=cut_          # the arm ends in one clean ring, drawn up into the dark of the sleeve
        t_=T[at_&~cut_]; e_=np.sort(np.concatenate([t_[:,[0,1]],t_[:,[1,2]],t_[:,[2,0]]]),1); es_,n_=np.unique(e_,axis=0,return_counts=True); bd_=np.unique(es_[n_==1]); bd_=bd_[l_[bd_]<.14]; ab_=np.unique(t_); sh_=np.zeros(len(V)); sh_[ab_]=-.036*(1-sstep(.0985,.135,l_[ab_])); sh_[bd_]=.062-l_[bd_]; V=V+sh_[:,None]*u_; l_=(V-a_)@u_; print('arm',s_,'cut',int(cut_.sum()),'ring of',len(bd_)); k_=np.linalg.norm(V-a_-l_[:,None]*u_,axis=1)
        V=inside(['cuff'+s_,'S'+s_],(l_>.05)&(l_<.34)&(k_<.095)&(np.sign(V[:,0])==np.sign(a_[0])),lambda P:(a_+0*P,np.tile(u_,(len(P),1))),.0060,.014,.030,V)
drop=np.zeros(len(T),bool)
if os.path.exists(A+'/wip/skin_drop.npy'): drop=np.load(A+'/wip/skin_drop.npy')      # covered triangles, found by hide.py
_c=V[T].mean(1); drop=drop&~((np.abs(_c[:,0])>.066)&(_c[:,1]>-.075)&(_c[:,1]<.02)&(_c[:,2]>1.45)&(_c[:,2]<1.56))      # the ears stay whole: one looks into the right one under the edge of the cap
_f=PA[T].mean(1); drop=drop&~((np.abs(_f[:,0])<48)&(_f[:,1]<-88)&(_f[:,2]>1612)&(ch==0))|CUT                 # never round the mouth and the eyes
z=np.load(A+'/wip/lidrings.npz'); src=H['src']; rim=np.isin(src,np.concatenate([z[k] for k in ('in1','out0','out1','out2')])); c0=np.load(S+'/fit/base.npz')['co'][:13380]
from scipy.spatial import cKDTree; mir=cKDTree(c0).query(c0[np.concatenate([z[k] for k in ('out0','out1','out2')])]*[-1,1,1])[1]; rim|=np.isin(src,mir)
SHP=np.load(A+'/wip/shapes.npz'); DS=SHP['D'].astype('f8')[:,src]; loop=np.load(A+'/wip/islands.npz')['1_6']; rim|=np.isin(src,loop); KS_=['blink_l','blink_r','open','smile','oo','brow_down','brow_up','frown']; import gltf_out; SX=np.concatenate([DS[gltf_out.KEYS.index(k)] for k in KS_],1)*1000/6
PR=PA; nearface=np.exp(-(((np.abs(PR[:,0])-0)/62)**2+((PR[:,2]-1665)/62)**2)**2)*(PR[:,1]<-60)
NT=[]; UTo=[]; Vv=[]; Nn=[]; Uu=[]; Ww=[]; Ii=[]; o=0
for charts,n in (((0,1,5,6),tgt['head']),((2,3,4),tgt['arm']*2)):
    k=np.isin(ch,charts)&~drop; v,u,nn,w,t,f=split_corners(V,T[k],TU[k],N[T[k]],W); imp=np.ones(len(v)); pa=PA[T[k].ravel()[0]] if 0 else None
    vid=np.zeros(len(v),int); vid[t.ravel()]=T[k].ravel(); pa=PA[vid]; ear=(np.abs(pa[:,0])>66)&(pa[:,1]>-70); face=(pa[:,1]<-90)&(pa[:,2]>1640)&(ch[k][0]==0)
    keep_w=np.where(face,1.6,np.where(ear,.75,1.)) if charts[0]==0 else np.ones(len(v)); t2=reduce(v,u,nn,t,n,lock=rim[vid] if charts[0]==0 else None,wn=.35,wu=.25,err=.03,extra=SX[vid] if charts[0]==0 else None,we=([.55 if SUF else .16]*6+[.16]*(SX.shape[1]-6)) if charts[0]==0 else ()); t2,v,u,nn,w,vid=compact(t2,v,u,nn,w,vid); Ii.append(vid); Vv.append(v); Uu.append(u); Nn.append(nn); Ww.append(w); NT.append(t2+o); o+=len(v)
Vv,Uu,Nn,Ww,NT,Ii=map(np.concatenate,(Vv,Uu,Nn,Ww,NT,Ii)); print('skin tris',len(NT))
# normal map: object space normal of the full mesh with the relief, seen from the reduced mesh
R=1024; m=np.load(A+'/wip/skin_maps.npz'); tid,bar=m['tid'],m['bar']; k=tid>=0; gr=np.load(A+'/wip/skin_n.npz')['grad'].astype('f4'); n0=np.zeros((2048,2048,3),'f4'); n0[k]=nrm((N[T[tid[k]]]*bar[k][:,:,None]).sum(1)); from scipy.ndimage import gaussian_filter
hm=((ch[np.maximum(tid,0)]==3)&k).astype('f4')[...,None]; g2=gaussian_filter(gr*hm,(3.2,3.2,0))/np.maximum(gaussian_filter(hm,(3.2,3.2,0)),.05); gr=gr*(1-hm)+hm*(g2+.28*(gr-g2))          # backs of the hands: veins and knuckles stay, the fine net of furrows is only hinted at
from scipy.ndimage import median_filter
l_=np.linalg.norm(gr,axis=2); me=median_filter(l_,9); zt=(V[T[np.maximum(tid,0)]][...,2]*bar).sum(2); cr=(l_>4*me+.12)&(zt<1.452)&k; cr=gaussian_filter(cr.astype('f4'),1.2)>.10; gr=np.where(cr[...,None],gaussian_filter(gr*~cr[...,None],(4,4,0))/np.maximum(gaussian_filter((~cr).astype('f4'),4),.05)[...,None],gr); print('cracks smoothed on the neck',int(cr.sum()))
STR=.80; l_=np.linalg.norm(gr,axis=2,keepdims=True); gr=gr*STR/(1+.9*l_); nw=nrm(n0-gr*k[...,None])          # deep folds are held back: in low sun their rims would glitter
nw[~k]=0; nw=nw.reshape(R,2,R,2,3).mean((1,3)); cov=k.reshape(R,2,R,2).mean((1,3))>.4
left=Uu[NT]; mp=Vv[NT]; me=mp[:,:,0].mean(1)<0; isr=np.zeros(len(NT),bool); 
from scipy.spatial import cKDTree as KD; armk=np.concatenate([np.zeros(0)]+[np.ones(0)]); hc=ch; tuv=TU[np.isin(ch,(2,3,4))].reshape(-1,2); isarm=KD(tuv).query(left.reshape(-1,2))[0].reshape(-1,3).max(1)<1e-9; use=~(isarm&me); lo=NT[use]
img,cv,ti=raster(Uu[lo],Nn[lo],R); ln=nrm(img); P3,U3=Vv[lo],Uu[lo]; e1,e2,d1,d2=tangent_frames(P3,U3); t=np.maximum(ti,0); q1,q0=np.cross(e2[t],ln),np.cross(ln,e1[t]); Tn=q1*d1[t][...,:1]+q0*d2[t][...,:1]; Bn=q1*d1[t][...,1:]+q0*d2[t][...,1:]; oo=np.sign((np.cross(e1,e2)[t]*ln).sum(-1,keepdims=True)); Tn*=oo; Bn*=oo; s=1/np.sqrt(np.maximum((Tn*Tn).sum(-1),(Bn*Bn).sum(-1))+1e-30); M=np.stack([Tn*s[...,None],Bn*s[...,None],ln],-1); ok=cv&cov; out=np.zeros((R,R,3)); out[...,2]=1; out[ok]=np.linalg.solve(M[ok]+np.eye(3)*1e-9,nw[ok][...,None])[...,0]; out[...,2]=np.maximum(out[...,2],.25); out=nrm(out); im,_=dilate(out,ok,10); im=nrm(im)
px,_,_=raster(Uu[lo],Vv[lo],R); from scipy.ndimage import median_filter,binary_dilation; ear_=(np.abs(px[...,0])>.068)&(px[...,1]>-.078)&(px[...,2]>1.491)&(px[...,2]<1.565); calm=cv&(px[...,2]>1.40)&((np.abs(px[...,0])>.062)|(px[...,1]>-.085))&~ear_          # (heights before the head is lowered) neck and sides of the head: single wrong points of the bake show there as dark specks
md=nrm(np.stack([median_filter(im[...,i],7) for i in range(3)],-1)); bad=binary_dilation(calm&(np.linalg.norm(im-md,axis=-1)>.26),iterations=1)&calm; im[bad]=md[bad]; print('relief: single wrong points taken out',int(bad.sum()))
Image.fromarray(((im*.5+.5)*255+.5).astype('u1')).save(A+f'/tex/skin_n{SUF}.png')
# movement of points and normals in the 14 shapes (normals from the full mesh)
B_=load(); ZB=np.load(A+'/wip/base.npz'); from uvmap import body_tris; TB,_,_=body_tris(ZB); hd=(ZB['co'][TB][...,2].min(1)>1.36); TB=TB[hd]; N0=vnorm(ZB['co'],TB,False); DB=SHP['D'].astype('f8'); DN=np.zeros((len(DB),len(Vv),3),'f4'); si=src[Ii]
for k in range(len(DB)):
    q=vnorm(ZB['co']+DB[k],TB,False); mv_=np.linalg.norm(q-N0,axis=1)>1e-6; DN[k]=np.where((mv_[si])[:,None],(q-N0)[si],0)
# the pouch below the eye: in a smile the flat triangles of the thinner mesh dipped into the eyeball. where a triangle comes too close to the ball its points move outwards
Dk=DB[:,si].copy(); import lids, gltf_out as go; Ld=lids.Lids(ZB,ZB['co']); fix=0; SQ=go.KEYS.index('squint'); SM=go.KEYS.index('smile'); lock_=rim[Ii]
for sd_ in 'lr':
    ce,r_=Ld.E[sd_][0],Ld.E[sd_][1]; nt=NT[(np.linalg.norm(Vv[NT].mean(1)-ce,axis=1)<r_+.012)&(Vv[NT][...,2].mean(1)<ce[2]-.002)&~lock_[NT].any(1)]; bs=np.array([(1/3,)*3,(.5,.5,0),(0,.5,.5),(.5,0,.5),(.6,.2,.2),(.2,.6,.2),(.2,.2,.6),(1,0,0),(0,1,0),(0,0,1)]); dist=lambda X:np.linalg.norm(np.einsum('bk,nkc->nbc',bs,X[nt])-ce,axis=2)
    d0=dist(Vv)
    for k_,ex in ((SQ,()),(SM,()),(SM,(SQ,)),(SM,(SQ,SQ))):
        for _ in range(12):
            X=Vv+Dk[k_]+sum((.5*Dk[e_] for e_ in ex),np.zeros_like(Vv)); need=np.clip(np.minimum(r_+.0007,d0)-dist(X),0,.004).max(1); q=np.zeros(len(Vv)); [np.maximum.at(q,nt[:,i],need) for i in range(3)]; q[lock_]*=.0
            if q.max()<1e-5: break
            Dk[k_]+=nrm(X-ce)*q[:,None]*.7
        e_=Dk[k_]-DB[k_][si]; l_=np.linalg.norm(e_,axis=1,keepdims=True); Dk[k_]=DB[k_][si]+e_*np.minimum(1,.0012/np.maximum(l_,1e-9)); fix=max(fix,float(np.minimum(l_,.0012).max()))
print('pouch lifted off the eyeball by up to mm',round(fix*1000,2))
save_part('skin'+SUF,Vv,NT,Uu[NT],Nn[NT],Ww,D=Dk,DN=DN,material='tomeu_skin',tex='skin.png',ntex=f'skin_n{SUF}.png',rough=.66)
