# skin_part.py [lo] [head=N] [arm=N] : visible skin -> game mesh (thinned out, original points and picture places kept, denser where the face moves) with the 14 face shapes, and its normal map (fine relief + the shape lost by thinning)
# -> wip/part_skin.npz (D[14,n,3], src = point of the body mesh), tex/skin_n.png ("lo": wip/part_skin_lo.npz, same pictures)
from garm import *
LO='lo' in sys.argv; H=np.load(A+'/wip/skin_hi.npz'); V,N,T,TU,ch,W,right,PA,src=(H[k] for k in ('V','N','T','TU','chart','W','right','PA','src')); tgt=dict(head=3700,arm=1000) if not LO else dict(head=2300,arm=470); tgt.update({k:int(v) for k,v in (a.split('=') for a in sys.argv[1:] if '=' in a)})
# the tip of the elbow belongs to the lower arm, as in a real arm: otherwise it sinks in when she bends the arm
import acts; from tbase import load as body_,lbs as lbs_; BB=body_(); sk_=acts.Skel.stored(A+'/wip/rig.npz'); bent=[acts.mats(sk_,acts.CLIPS[c_][1](sk_,t_)) for c_,t_ in (('talk',.7),('think',1.2),('listen',0.))]; W=W.astype('f8')
def elbow(s):
    u,l=BB.bi['upperarm_'+s],BB.bi['lowerarm_'+s]; e=BB.head['lowerarm_'+s]; sh,ha=BB.head['upperarm_'+s],BB.head['hand_'+s]; best=None
    for M in bent:
        Ru,Rl=M[u][:3,:3],M[l][:3,:3]; a,b=nrm(Ru@(sh-e)),nrm(Rl@(ha-e)); o=-nrm(a+b); ang=np.degrees(np.arccos(np.clip(a@b,-1,1)))
        if best is None or ang<best[0]: best=(ang,nrm(nrm(Ru.T@o)+nrm(Rl.T@o)))
    q=V-e; ax=nrm(ha-sh); al=q@ax; r=q-al[:,None]*ax; f=np.clip((nrm(r)@best[1]-.05)/.65,0,1); k=.80*np.exp(-(al/.036)**2)*f*f*(3-2*f)*(np.linalg.norm(q,axis=1)<.12); m=W[:,u]*k; W[:,u]-=m; W[:,l]+=m; print('elbow',s,'bent to',round(best[0]),'degrees, changed points',int((m>.02).sum()))
import scipy.sparse as sp_; iw_=np.unique(np.round(V,6),axis=0,return_inverse=True)[1].ravel(); nq_=iw_.max()+1; e_=iw_[np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]])]; e_=e_[e_[:,0]!=e_[:,1]]; Mx=sp_.coo_matrix((np.ones(2*len(e_)),(np.r_[e_[:,0],e_[:,1]],np.r_[e_[:,1],e_[:,0]])),shape=(nq_,nq_)).tocsr(); Mx.data[:]=1; Mx=sp_.diags(1/np.maximum(np.asarray(Mx.sum(1)).ravel(),1))@Mx; Wq=np.zeros((nq_,W.shape[1])); Wq[iw_]=W; Pq=np.zeros((nq_,3)); Pq[iw_]=V          # weights run softly over the joint: no sharp folds
near_=np.minimum(*[np.linalg.norm(Pq-BB.head['lowerarm_'+s_],axis=1) for s_ in 'lr']); g_=np.clip((.095-near_)/.03,0,1)[:,None]
for _ in range(14): Wq=Wq+(Mx@Wq-Wq)*g_*.8
W=Wq[iw_]; elbow('l'); elbow('r')
drop=np.zeros(len(T),bool)
if os.path.exists(A+'/wip/skin_drop.npy'): drop=np.load(A+'/wip/skin_drop.npy')      # covered triangles, found by hide.py
S_=np.load(A+'/wip/shapes.npz'); DS=S_['D']; NM=[str(n) for n in S_['names']]; n0=DS.shape[1]; D=np.where((src<n0)[None,:,None],DS[:,np.minimum(src,n0-1)],0).astype('f8')
drop&=~((np.abs(D).max((0,2))>.001)[T].any(1)&(V[T].mean(1)[:,2]>1.39))      # hide.py sees the resting face only: what a shape moves stays (the rolled-in lip at the corners of the mouth)
z=np.load(A+'/wip/lidrings.npz'); rim=np.isin(src,np.concatenate([z[k] for k in (('in1','out0','out1','out2') if not LO else ('in1','out0','out1'))])); c0=np.load(S+'/fit/base.npz')['co'][:13380]
from scipy.spatial import cKDTree; mir=cKDTree(c0).query(c0[np.concatenate([z[k] for k in (('in1','out0','out1','out2') if not LO else ('in1','out0','out1'))])]*[-1,1,1])[1]; rim|=np.isin(src,mir); from uvmap import body_tris; zb_=np.load(A+'/wip/base.npz'); is_=np.load(A+'/wip/islands.npz')['isl']; tb_=body_tris(zb_)[0]; rim|=np.isin(src,np.intersect1d(tb_[is_==6],tb_[is_==1]))      # rings of the lids, edge of the lips where the inside of the mouth begins: no slit there
cAl=np.load(S+'/hero/heads/A/wip/base.npz')['co'][:19158]*1000; from lips import _L,seal; zz_=np.load(A+'/wip/base.npz'); seal(zz_['co'],zz_,rounds=1)          # the lines where the lips touch stay as they are
qi=np.flatnonzero(_L['near']); q_=zz_['co'][qi]; lo_=_L['low'][qi]; bx_=np.round(q_[:,0]*1000/2.2).astype(int); keep_=[]
for b_ in np.unique(bx_):
    for l_ in (True,False):
        k_=np.flatnonzero((bx_==b_)&(lo_==l_)); keep_+=[qi[k_[np.argmax(q_[k_,2]*(1 if l_ else -1))]]] if len(k_) else []
rim|=np.isin(src,keep_)
NT,Vv,Nn,Uu,Ww,Sr,Dd,VI=[],[],[],[],[],[],[],[]; o=0
for charts,n in (((0,1,5,6),tgt['head']),((2,3,4),tgt['arm']*2)):
    k=np.isin(ch,charts)&~drop; v,u,nn,w,t,f=split_corners(V,T[k],TU[k],N[T[k]],W); vid=np.zeros(len(v),int); vid[t.ravel()]=T[k].ravel(); hd=charts[0]==0; ex=we=None
    if hd: ks=[NM.index(q) for q in ('open','smile','oo','ee','blink_l','brow_up','frown')]; bl=D[NM.index('blink_l')]+D[NM.index('blink_r')]; ex=np.concatenate([(bl if NM[q]=='blink_l' else D[q])[vid] for q in ks],1); we=[2.2]*ex.shape[1]
    else: ex=np.concatenate([(lbs_(V,W,M)-V)[vid] for M in bent],1); we=[1.3]*ex.shape[1]
    t2=reduce(v,u,nn,t,n,lock=rim[vid] if hd else None,wn=.30,wu=.2,err=.05,extra=ex,we=we or ()); a=np.unique(t2); t2,v,u,nn,w,vi=compact(t2,v,u,nn,w,vid); Vv.append(v); Uu.append(u); Nn.append(nn); Ww.append(w); Sr.append(src[vi]); Dd.append(D[:,vi]); VI.append(vi); NT.append(t2+o); o+=len(v)
Vv,Uu,Nn,Ww,NT,Sr=map(np.concatenate,(Vv,Uu,Nn,Ww,NT,Sr)); Dd=np.concatenate(Dd,1); print('skin tris',len(NT))
if not LO:
    # normal map: object space normal of the full mesh with the relief, seen from the thinned mesh
    R=1024; m=np.load(A+'/wip/skin_maps.npz'); tid,bar=m['tid'],m['bar']; k=tid>=0; gr=np.load(A+'/wip/skin_n.npz')['grad'].astype('f4'); n0=np.zeros((2048,2048,3),'f4'); n0[k]=nrm((N[T[tid[k]]]*bar[k][:,:,None]).sum(1)); STR=1.0; nw=nrm(n0-gr*STR*k[...,None]); nw[~k]=0; nw=nw.reshape(R,2,R,2,3).mean((1,3)); cov=k.reshape(R,2,R,2).mean((1,3))>.4
    left=Uu[NT]; mp=Vv[NT]; me=mp[:,:,0].mean(1)<0
    tuv=TU[np.isin(ch,(2,3,4))].reshape(-1,2); isarm=cKDTree(tuv).query(left.reshape(-1,2))[0].reshape(-1,3).max(1)<1e-9; use=~(isarm&me); lo=NT[use]
    img,cv,ti=raster(Uu[lo],Nn[lo],R); ln=nrm(img); P3,U3=Vv[lo],Uu[lo]; e1,e2,d1,d2=tangent_frames(P3,U3); t=np.maximum(ti,0); q1,q0=np.cross(e2[t],ln),np.cross(ln,e1[t]); Tn=q1*d1[t][...,:1]+q0*d2[t][...,:1]; Bn=q1*d1[t][...,1:]+q0*d2[t][...,1:]; oo=np.sign((np.cross(e1,e2)[t]*ln).sum(-1,keepdims=True)); Tn*=oo; Bn*=oo; s=1/np.sqrt(np.maximum((Tn*Tn).sum(-1),(Bn*Bn).sum(-1))+1e-30); M=np.stack([Tn*s[...,None],Bn*s[...,None],ln],-1); ok=cv&cov; out=np.zeros((R,R,3)); out[...,2]=1; out[ok]=np.linalg.solve(M[ok]+np.eye(3)*1e-9,nw[ok][...,None])[...,0]; out[...,2]=np.maximum(out[...,2],.25); out=nrm(out); im,_=dilate(out,ok,10); im=nrm(im); Image.fromarray(((im*.5+.5)*255+.5).astype('u1')).save(A+'/tex/skin_n.png')
# skin under cloth is drawn in a little, the nearer to the edge of the cloth the less: it never shows through a fold
from kit import BVH; cv_,ct_,o_=[],[],0
for m_ in ('blouse','bodice','skirt'): d_=np.load(A+f'/wip/lo_{m_}.npz'); cv_.append(d_['V']); ct_.append(d_['T']+o_); o_+=len(d_['V'])
bc_=BVH(np.concatenate(cv_),np.concatenate(ct_)); uq,iv=np.unique(np.round(Vv,6),axis=0,return_inverse=True); iv=iv.ravel(); nq=np.zeros((len(uq),3)); np.add.at(nq,iv,Nn); nq/=np.linalg.norm(nq,axis=1,keepdims=True)+1e-12; co_=(bc_.ray(uq-nq*.003,nq,.035)[1]>=0)&(uq[:,2]<1.37)
if co_.any() and (~co_).any(): dd_=np.where(co_,cKDTree(uq[~co_]).query(uq)[0],0.); t_=np.clip((dd_-.003)/.011,0,1); uq2=uq-nq*(.0028*t_*t_*(3-2*t_))[:,None]; Vv=Vv+(uq2-uq)[iv]; print('drawn in under cloth',int((dd_>.003).sum()),'of',len(uq))
nm='skin'+('_lo' if LO else ''); save_part(nm,Vv,NT,Uu[NT],Nn[NT],Ww,material='pepa_skin',tex='skin.png',ntex='skin_n.png',rough=.62); p=A+f'/wip/part_{nm}.npz'; q=dict(np.load(p)); 
# save_part may have renumbered nothing: the points keep their order
assert len(q['V'])==len(Vv); q['D']=Dd.astype('f4'); q['src']=Sr
if not LO:          # how the normals turn with each shape, from the full mesh: folds deepen when she smiles. the phone version does without
    vi_=np.concatenate(VI); nb=vnorm(V,T); q['DN']=np.stack([np.where((np.linalg.norm(d,axis=1)>2e-5)[:,None],(vnorm(V+d,T)-nb)*.75,0)[vi_] for d in D]).astype('f4'); print('normals turn up to',[round(float(np.linalg.norm(d,axis=1).max()),2) for d in q['DN']])
np.savez(p,**q); print(nm,'points',len(Vv),'largest move mm',{a:round(float(np.linalg.norm(d,axis=1).max()*1000),1) for a,d in zip(NM,Dd)})
