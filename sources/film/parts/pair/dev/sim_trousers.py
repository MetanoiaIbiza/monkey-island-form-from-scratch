# trousers in the pose of the film: folds at hip, knee and shoe, light flutter at the calves -> data/trousers_a.npz, then folds_tr.py
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from simcom import *; from scipy.interpolate import PchipInterpolator; ARG=dict(z.split('=',1) for z in sys.argv[1:]); t0=time.time(); os.chdir(HERE+'/..')
r=4; exec(open(HERE+'/pattern_tr.py').read()); print('pattern',m.n,len(E[0]),round(time.time()-t0,1))
d=np.load(CI+'trousers_hi.npz'); assert len(d['x'])==m.n and (d['vid']==m.vid).all(); ft=np.load(CI+'fin_trousers.npz'); n=m.n; vid=m.vid; qn=m.qn; Tr=np.concatenate([vid[qn][:,[0,1,2]],vid[qn][:,[0,2,3]]]); xs=d['x']
W=near_w(ft['V'],xs,ft['W']); ident=H.pose().mats(); x=move(xs,W,ident,M0)
# ---- collider: the trousers themselves, smoothed and drawn in, plus the boots
A_=sparse.csr_matrix((np.ones(6*len(Tr)),(np.r_[Tr[:,0],Tr[:,1],Tr[:,2],Tr[:,1],Tr[:,2],Tr[:,0]],np.r_[Tr[:,1],Tr[:,2],Tr[:,0],Tr[:,0],Tr[:,1],Tr[:,2]])),shape=(n,n)); A_.data[:]=1; dg=np.asarray(A_.sum(1)).ravel(); Gm=sparse.diags(1/dg)@A_
b=xs.copy()
for _ in range(60): b=b+.6*(Gm@b-b)
N=np.zeros((n,3)); normals(b,Tr,N); z=xs[:,2]; inn=np.interp(z,[.10,.20,.30,.45,.52,.62,.80,.95,1.05],[.020,.024,.020,.015,.011,.011,.008,.005,.0025]); b=b-N*inn[:,None]; b=move(b,W,ident,M0)
LO,HI,HH=(-.40,-.42,-.03),(.40,.30,1.12),.0065; col=make_sdf(b,Tr,LO,HI,HH); bv,bT=posed('hero_boots',M0); up=bv[bT][:,:,2].mean(1)>.03; col=col.union(make_sdf(bv,bT[up],LO,HI,HH).offset(.0015)); print('colliders',round(time.time()-t0,1))
gz=LO[2]+np.arange(col.g.shape[2])*HH; col.g[:]=np.minimum(col.g,(gz-.012)[None,None].astype('f4'))                                      # the ground
for _ in range(30): D_,N_=col(x); x+=N_*np.clip(.003-D_,0,.02)[:,None]
s=Sim(x,E,col,thick=.0025); s.xr=xs.copy(); s.rex=.02; s.pr=.0048; s.mu=.5; Tid=np.unique(np.concatenate([m.vid[G[sd,'T']].ravel() for sd in (1,-1)])); wb=np.unique(np.concatenate([m.vid[G[sd,'T'][:,-1-k]] for sd in (1,-1) for k in range(r+1)])); s.pin(wb,x[wb],.5); up_=np.setdiff1d(np.flatnonzero(xs[:,2]>.93),wb); s.pin(up_,x[up_],.004)
s.run(.4,k0=0,k1=1,damp=.98,grav=4.); print('ramp',s.strain(),round(time.time()-t0,1),flush=True); s.run(.9,damp=.994); print('hang',s.strain(),'speed',np.abs(s.v).max().round(2),round(time.time()-t0,1),flush=True)
FR=240; loops=float(ARG.get('loops','.4')); pre=int(loops*FR); X=np.zeros((FR+45,n,3),'f4'); BL=20; dt=1/(30*2*BL); zf=np.clip((.75-xs[:,2])/.35,0,1)[:,None]
for f in range(-pre,FR):
    for h_ in range(2): t=12+(f+h_*.5-1)/30; normals(s.x,Tr,N); s.wind[:]=wind(t,s.x,s.v,N,c=1.5,ct=.35)*(.25+.75*zf); s.run(BL*dt,dt=dt,damp=.9965,block=BL)
    if f>=-45: X[f+45]=s.x
    if f%60==0: print(f,'strain',s.strain(),'speed',np.percentile(np.abs(s.v),[50,99]).round(3),'min dist',col(s.x)[0].min().round(4),round(time.time()-t0,1),flush=True)
o=X[45:].copy(); w=np.linspace(0,1,45); w=w*w*(3-2*w)
for i in range(45): o[FR-45+i]=o[FR-45+i]*(1-w[i])+X[i]*w[i]
Wo=np.argsort(-W,1)[:,:5]; Ww=np.take_along_axis(W,Wo,1); Ww/=Ww.sum(1,keepdims=True)
PAT=m.uvn[qn].copy(); rt=m.qpiece>=4; PAT[rt,:,0]=1.3-PAT[rt,:,0]; print('jump mm',(np.linalg.norm(o[0]-o[-1],axis=1).max()*1000).round(2),'step',(np.linalg.norm(o[1]-o[0],axis=1).max()*1000).round(2)); pack(ARG.get('out','data/trousers_a.npz'),o,int(ARG.get('rank',28)),quad=vid[qn].astype('i4'),uv=((PAT+np.array([.006-m.uvn[:,0].min(),.008-m.uvn[:,1].min()]))/max(np.ptp(m.uvn[:,1])+.016,.90)).astype('f4'),bi=Wo.astype('i2'),bw=Ww.astype('f4'),M0=M0.astype('f4'),piece=m.qpiece.astype('i1'),pat=PAT.astype('f4')); print('done',round(time.time()-t0,1))
