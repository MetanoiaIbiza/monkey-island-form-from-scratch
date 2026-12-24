# corrective shape of the sitting film dog: narrow brisket between the elbows, tucked belly, light between forelegs and belly. measured in the pose, written back into the rest shape
import sys; sys.dont_write_bytecode=True; sys.path[:0]=['.','dev']
import numpy as np, shutil; shutil.copy('dev/_dog0.npz','data/dog.npz'); import pair_act as A; from pair_geo import Geo,skin,tris; from pair_kit import *; from scipy import sparse
ss=lambda a,b,x:(lambda q:q*q*(3-2*q))(np.clip((x-a)/(b-a),0,1)); g=Geo(names=('dog_coat',),cloth={}); D=g.D; A.AMP[0]=0.; p,_=A.dog_pose(D,12.,lambda *a:.45); A.AMP[0]=1.; c=g.p['dog_coat']; co=c['co'].astype('f8'); v,T=skin(co,c['bi'],c['bw'].astype('f8'),p.mats()); n=len(v)
W=np.zeros((n,len(D.names))); np.add.at(W,(np.arange(n)[:,None].repeat(5,1),c['bi']),c['bw']); leg=W[:,[i for i,m in enumerate(D.names) if m.split('.')[0] in('humer','fore','pastern','fpaw','thigh','shin','meta','hpaw','t0','t1')]].sum(1); hind=W[:,[i for i,m in enumerate(D.names) if m.split('.')[0] in('thigh','shin','meta','hpaw')]].sum(1)
z=v[:,2]; w=1-ss(.15,.75,leg)
# 1 profile of the underside: how far the front of the trunk goes back at each height
want=lambda z:np.interp(z,[.16,.20,.24,.28,.32,.36,.42],[.10,.018,-.052,-.108,-.158,-.196,-.232]); b=np.linspace(.12,.48,37); m=w>.6; fr=np.array([v[m&(np.abs(z-q)<.012)][:,1].min() if (m&(np.abs(z-q)<.012)).any() else np.nan for q in b]); bk=np.array([v[m&(np.abs(z-q)<.012)][:,1].max() if (m&(np.abs(z-q)<.012)).any() else np.nan for q in b]); ok=~np.isnan(fr); fr=np.interp(z,b[ok],fr[ok]); bk=np.interp(z,b[ok],bk[ok]); sh=np.maximum(want(z)-fr,0)*ss(.13,.17,z); u=np.clip((bk-v[:,1])/(bk-fr+1e-6),0,1); d=np.zeros((n,3)); d[:,1]=sh*u**1.6*w
# 2 brisket narrower between the elbows
k=1-.40*ss(.40,.27,z)*ss(.06,-.05,v[:,1])*ss(.14,.18,z); d[:,0]=v[:,0]*(k-1)*w
tr=c['vi'][tris(c)] if False else np.asarray(c['vi']).astype('i8')[tris(c)]; e=np.concatenate([tr[:,[0,1]],tr[:,[1,2]],tr[:,[2,0]]]); G=sparse.csr_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)); G.data[:]=1; G=sparse.diags(1/np.maximum(np.asarray(G.sum(1)).ravel(),1))@G
for _ in range(14): d=d*.35+.65*(G@d)
d*=(1-ss(.55,.95,leg))[:,None]; print('largest correction mm',(np.linalg.norm(d,axis=1).max()*1000).round(1)); c2=co+np.einsum('nji,nj->ni',np.linalg.inv(T[:,:,:3]).transpose(0,2,1),d); B=dict(np.load('data/dog.npz')); B['dog_coat.co']=c2.astype(B['dog_coat.co'].dtype); np.savez_compressed('data/dog.npz',**B); print('written')
