# drape and flutter of the shirt in the pose of the film -> data/shirt_sim.npz, then folds_shirt.py.   sim_shirt.py [loops=1] [out=data/shirt_sim.npz]
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from simcom import *; a=dict(z.split('=',1) for z in sys.argv[1:]); t0=time.time(); os.chdir(HERE+'/..')
d=np.load(CI+'shirt_hi.npz'); ps=np.load(CI+'pose_shirt.npz'); names=[str(n) for n in d['names']]; r,na,ns,kf,kb=[int(d[k]) for k in ('r','na','ns','kf','kb')]; nv=na+ns; fold=int(d['fold']); n=len(d['x']); vid,uvn,qn=d['vid'],d['uvn'],d['qn']; Tr=np.concatenate([vid[qn][:,[0,1,2]],vid[qn][:,[0,2,3]]])
chk=posed('hero_shirt',MS)[0]; dd=cKDTree(ps['V']).query(chk)[0]; print('check: game shirt in the pattern pose, distance mm',np.percentile(dd*1000,[50,99]).round(2)); hw=np.zeros((len(chk),len(H.names))); p=G.p['hero_shirt']; np.add.at(hw,(np.arange(len(chk))[:,None].repeat(5,1),p['bi']),p['bw'])
W=near_w(chk,d['x'],hw); x=move(d['x'],W,MS,M0)
# ---- the pattern pieces and seams once more (constraints)
m=Mesh2(); I={}; pcs={}
for k,nm in enumerate(names): s=d['shapes'][k]; o=int(d['offs'][k]); m.p.append(dict(name=nm,ids=o+np.arange(s[0]*s[1]).reshape(s),uv=None,flip=bool(d['flips'][k]))); I[nm]=m.p[-1]['ids']
m.uvn=uvn; m.vid=vid; m.n=n; m.sbend=[]; iC=I['C']; sm=lambda a_,b_,c_,e_: m.sbend.append((a_,(b_,c_),e_)); kk=(nv-kb)*r+1; sm(I['Bl'][1,:kk],I['Bl'][0,:kk],I['Br'][0,:kk],I['Br'][1,:kk]); k=ns*r
for s_ in 'lr':
    i,b,f=I['S'+s_],I['B'+s_],I['F'+s_]; sm(i[1],i[0],i[-1],i[-2]); sm(i[:na*r+1,-2],i[:na*r+1,-1],b[-1,k:],b[-2,k:]); sm(i[na*r:,-2],i[na*r:,-1],f[-1,k:][::-1],f[-2,k:][::-1]); sm(b[-2,:k+1],b[-1,:k+1],f[-1,:k+1],f[-2,:k+1]); sm(b[:,-2],b[:,-1],f[:,-1],f[:,-2])
MT=uvn.copy(); HEM=.832; TAKE=.05
for nm in ('Fl','Fr','Bl','Br'): j=I[nm].ravel(); off=1.3 if nm[0]=='B' else (.02 if nm[1]=='l' else -.02); kq=np.interp(uvn[j,1],[HEM,.98,1.10,1.32,1.46],[.50,.70,1.,1.,.1]); MT[j,0]=off+(uvn[j,0]-off)*(1-TAKE*kq)
def scale(name,uv,dr):
    if name!='C': return 1.
    h=np.clip((uv[...,1]-2.0-.028)/.05,0,1.5); return (1. if dr==1 else .975+.11*h if dr==0 else 1.+.08*h)
m.p[-1].update(bend=1.2e-6,stretch=1e-8,shear=1e-7,far=(0,0)); E=m.edges(stretch=2e-8,shear=9e-7,bend=5e-6,seam_bend=8e-6,scale=scale,metric=MT,far=(2*r,1.5e-4)); cr={(int(u),int(v)) for u,v in zip(vid[iC[:,fold-1]],vid[iC[:,fold+1]])}; keep=np.array([(int(u),int(v)) not in cr for u,v in zip(E[0],E[1])]); E=tuple(e[keep] for e in E)
# ---- colliders in the pose of the film
LO,HI,HH=(-.56,-.33,.72),(.45,.27,1.70),.0065; pt=np.load(CI+'pose_tee.npz'); th_=np.load(CI+'tee_hi.npz'); ft=np.load(CI+'fin_trousers.npz'); tr_=np.load(CI+'trousers_hi.npz'); q2t=lambda q:np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]); hiT=lambda d_:q2t(d_['vid'][d_['qn']])
tv=move(th_['x'],near_w(pt['V'],th_['x'],pt['W']),MS,M0); hv=move(tr_['x'],near_w(ft['V'],tr_['x'],ft['W']),MS,M0); sv,sT=posed('skin',M0); sw=np.zeros((len(sv),len(H.names))); np.add.at(sw,(np.arange(len(sv))[:,None].repeat(5,1),G.p['skin']['bi']),G.p['skin']['bw']); arm=sw[:,[i for i,b in enumerate(H.names) if b.split('_')[0] in('upperarm','lowerarm','hand')]].sum(1); sz=G.p['skin']['co'][:,2]; ok=((arm>.6)|((sz>1.515)&(sz<1.70)&(arm<.1))); sT=sT[ok[sT].all(1)]
col=make_sdf(tv,hiT(th_),LO,HI,HH).offset(.0015).union(make_sdf(hv,hiT(tr_),LO,HI,HH).offset(.0035)); ax=[col.org[k]+np.arange(col.g.shape[k])*HH for k in range(3)]; Gx=np.stack(np.meshgrid(*ax,indexing='ij'),-1).astype('f4')
for s_ in 'lr':                                                              # upper arms between the hem of the T-shirt and the elbow (not part of the game's skin): tapered capsule
    J=[M0[H.ix[b]][:,:3]@H.P0[b]+M0[H.ix[b]][:,3] for b in ('upperarm_'+s_,'lowerarm_'+s_)]; e=J[1]-J[0]; k=np.clip(((Gx-J[0].astype('f4'))@e.astype('f4'))/(e@e),0,1); dd=np.linalg.norm(Gx-(J[0]+k[...,None]*e).astype('f4'),axis=-1)-(.050-.006*k); col.g=np.minimum(col.g,dd.astype('f4'))
sk=make_sdf(sv,sT,LO,HI,HH).offset(.002); col=col.union(sk); print('colliders',round(time.time()-t0,1))
# leather straps in the pose of the film: the cloth stays below them
e_=np.load(CI+'straps_path.npz'); bs=posed('hero_straps',MS)[0]; bw=np.zeros((len(bs),len(H.names))); np.add.at(bw,(np.arange(len(bs))[:,None].repeat(5,1),G.p['hero_straps']['bi']),G.p['hero_straps']['bw']); SP,SW,SN,SHt=[],[],[],[]; b0=posed('hero_straps',M0)[0]; btree=cKDTree(b0)
for k in range(int(e_['n'])):
    P0_=e_[f'P{k}']; q=np.linspace(0,44,177); f_=lambda y:np.interp(q,np.arange(45),y); P_=np.stack([f_(P0_[:,j]) for j in range(3)],1); P_=move(P_,near_w(bs,P_,bw,12),MS,M0); w_=f_(e_[f'w{k}']); T_=np.gradient(P_,axis=0); T_/=np.linalg.norm(T_,axis=1,keepdims=True); D_,N_=col(P_); nb_=btree.query_ball_point(P_,.030); lo=np.array([col(b0[i])[0].min() if len(i) else .004 for i in nb_]); from scipy.ndimage import gaussian_filter1d as g1d; lo=g1d(lo,4); SP.append(P_); SW.append(w_); SN.append(N_); SHt.append(np.clip(lo-.0012,.0036,.05))
SP,SW,SN,SHt=[np.concatenate(z) for z in (SP,SW,SN,SHt)]; stree=cKDTree(SP); print('strap height above the T-shirt mm',np.percentile(SHt*1000,[5,50,95]).round(1)); inC=np.zeros(n,bool); inC[vid[iC[:,1:]]]=True
def corridor(x,soft=False):
    """largest distance from the body: under the strap low, beside it rising at 50 degrees (no edge at which cloth could snap in and out); soft: closes in slowly from where the cloth is now"""
    dd_,i=stree.query(x); v=x-SP[i]; h=(v*SN[i]).sum(1); lat=np.sqrt(np.maximum(dd_**2-h*h,0)); c_=np.where((np.abs(h)<.07)&~inC,SHt[i]+1.25*np.maximum(lat-SW[i]-.001,0),9.); return np.maximum(c_,col(x)[0]-.0012) if soft else c_
# the arms hang outside the shirt: the side of the body panels is drawn in between arm and trunk before the simulation starts
for s_,o_ in (('l',1),('r',-1)):
    J=[M0[H.ix[b]][:,:3]@H.P0[b]+M0[H.ix[b]][:,3] for b in ('upperarm_'+s_,'lowerarm_'+s_,'hand_'+s_,'middle_03_'+s_)]; q=np.linspace(0,3,61); A_=np.stack([np.interp(q,range(4),[j[k] for j in J]) for k in range(3)],1); ra=np.interp(q,[0,1,2,3],[.056,.046,.034,.040]); A_,ra=A_[7:],ra[7:]
    for nm in ('F'+s_,'B'+s_):
        i=np.unique(vid[I[nm]]); i=i[x[i,2]<A_[0,2]]; k_=np.array([np.abs(A_[:,2]-z).argmin() for z in x[i,2]]); below=x[i,2]<A_[-1,2]; lim=o_*A_[k_,0]-ra[k_]-.010; dy_=x[i,1]-A_[k_,1]; w_=1-np.clip((np.where(dy_>0,dy_*.35,-dy_)-ra[k_]-.03)/.05,0,1); ex_=np.maximum(o_*x[i,0]-lim,0)*w_*w_*(3-2*w_)*(~below); x[i,0]-=o_*ex_; print(nm,'pulled in',int((ex_>.001).sum()),'max mm',(ex_.max()*1000).round(1))
for _ in range(40): D_,N_=col(x); x+=N_*np.clip(.004-D_,0,.02)[:,None]
s=Sim(x,E,col,thick=.0032); xr=d['x'].copy(); s.xr=xr; s.rex=.024; s.pr=.8*.0245/r; s.mu=.35; s.maxd=corridor(x); s.thick[inC]=.0045
s.run(.45,k0=0,k1=1,damp=.97,grav=2.); print('ramp',s.strain(),round(time.time()-t0,1),flush=True); [(s.run(.1,damp=.992),s.maxd.__setitem__(slice(None),corridor(s.x))) for _ in range(9)]; print('hang',s.strain(),'speed',np.abs(s.v).max().round(2),round(time.time()-t0,1),flush=True)
FR=240; loops=float(a.get('loops','1')); pre=int(loops*FR); N=np.zeros((n,3)); X=np.zeros((FR+45,n,3),'f4'); BL=20; dt=1/(30*2*BL)
for f in range(-pre,FR):
    for h in range(2): s.maxd[:]=corridor(s.x,True); t=12+(f+h*.5-1)/30; normals(s.x,Tr,N); s.wind[:]=wind(t,s.x,s.v,N); s.run(BL*dt,dt=dt,damp=.9975,block=BL)
    if f>=-45: X[f+45]=s.x
    if f%60==0: print(f,'strain',s.strain(),'speed',np.percentile(np.abs(s.v),[50,99]).round(3),'min dist',col(s.x)[0].min().round(4),round(time.time()-t0,1),flush=True)
o=X[45:].copy(); w=np.linspace(0,1,45); w=w*w*(3-2*w)
for i in range(45): o[FR-45+i]=o[FR-45+i]*(1-w[i])+X[i]*w[i]
Wo=np.argsort(-W,1)[:,:5]; Ww=np.take_along_axis(W,Wo,1); Ww/=Ww.sum(1,keepdims=True); SZ=1.25; OFF=dict(Br=(.625-1.3,.010-.822),Bl=(.625-1.3,.010-.822),Fl=(.935-.02+.004,.010-.822),Fr=(.315+.02-.004,.010-.822),Sl=(.232-2.4,.754-.938),Sr=(.232+.462-2.95,.754-.938),C=(.022,1.032-2.0)); uv=np.stack([(uvn[qn[k]]+np.array(OFF[names[d['qpiece'][k]]]))/SZ for k in range(len(qn))])
print('jump at the seam of the loop mm',(np.linalg.norm(o[0]-o[-1],axis=1).max()*1000).round(2),'normal step',(np.linalg.norm(o[1]-o[0],axis=1).max()*1000).round(2)); pack(a.get('out','data/shirt_sim.npz'),o,int(a.get('rank',64)),quad=vid[qn].astype('i4'),uv=uv.astype('f4'),bi=Wo.astype('i2'),bw=Ww.astype('f4'),M0=M0.astype('f4'),piece=d['qpiece'].astype('i1'),pat=uvn[qn].astype('f4')); print('done',round(time.time()-t0,1))
