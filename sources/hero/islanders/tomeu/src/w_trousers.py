# w_trousers.py [r] : wide dark fisherman's trousers: lofted start shape (pattern of hero/clothes_island/trousers.py with the measures of this figure), draped with a little extra width and length -> wip/hi_trousers.npz
from garm import *
t0=time.time() if 'time' in globals() else __import__('time').time(); import time
r=int(sys.argv[1]) if len(sys.argv)>1 else 6; B=load(); M=sim_pose(B); body=smooth_body(B,lbs(B.co,B.W,M)); lo,hi,h=(-.34,-.33,-.03),(.34,.20,1.10),.006
wa=wsum(B,ARMB); tb=B.tri[(wa[B.tri]<.5).all(1)]; col=make_sdf(body,tb,lo,hi,h); print('sdf',round(time.time()-t0,1))
P_=lambda *p:PchipInterpolator([q[0] for q in p][::-1],[q[1] for q in p][::-1])
cx=P_((.83,.100),(.76,.110),(.70,.121),(.60,.134),(.50,.150),(.40,.164),(.30,.172),(.20,.178),(.08,.184)); cy=P_((.83,-.026),(.76,-.030),(.70,-.031),(.60,-.028),(.50,-.022),(.40,-.008),(.30,-.002),(.20,-.002),(.08,-.006))
hx=P_((.83,.102),(.76,.105),(.70,.106),(.60,.106),(.50,.107),(.40,.109),(.30,.112),(.20,.114),(.08,.116)); hy=P_((.83,.112),(.76,.111),(.70,.110),(.60,.109),(.50,.109),(.40,.110),(.30,.112),(.20,.113),(.08,.114))
wx=P_((1.0,.160),(.97,.165),(.94,.174),(.91,.182),(.88,.189),(.85,.195),(.82,.201)); wf=P_((1.0,-.199),(.97,-.197),(.94,-.190),(.91,-.176),(.88,-.162),(.85,-.151),(.82,-.143)); wb=P_((1.0,.073),(.97,.080),(.94,.092),(.91,.101),(.88,.103),(.85,.098),(.82,.086))
M_,K1,K2,NTp,NL=10,2,2,4,11; F0=np.array([0,-.143,.822]); B0=np.array([0,.092,.830])
phi=np.concatenate([np.linspace(-50,223,M_*r+1),np.linspace(223,310,(K1+K2)*r+1)[1:]])           # leg ring angles, 0 = front, 90 = lateral
def legring(z,ph,e=2.2): a=np.radians(ph); s,c=np.sin(a),np.cos(a); rr=(np.abs(s)**e+np.abs(c)**e)**(-1/e); return np.stack([cx(z)+hx(z)*s*rr,cy(z)-hy(z)*c*rr,np.broadcast_to(z,ph.shape)],-1)
def waistring(z,t,e=2.3):
    a=np.linspace(0,np.pi,200); s,c=np.sin(a),np.cos(a); rr=(s**e+np.abs(c)**e)**(-1/e); yc=-.03; y=yc+np.where(c>0,c*rr*(wf(z)-yc),-c*rr*(wb(z)-yc)); C=np.stack([wx(z)*s*rr,y],1); return at(np.concatenate([C,np.full((200,1),z)],1),t*arclen(C)[-1])
nO=M_*r; t=np.arange(nO+1)/nO
crotch_o=np.stack([waistring(z_,np.array([q]))[0] for q,z_ in zip(t,np.interp(t,[0,.25,.5,.75,1],[.822,.806,.800,.810,.830]))]); crotch_o[0]=F0; crotch_o[-1]=B0
crotch_i=resample(bez(B0,(0,.070,.780),(0,.010,.757),(0,-.080,.762),F0,n=80),(K1+K2)*r)
zt=np.interp(np.arange(NTp+1),[0,1,NTp],[.998,.955,.82]); zr=fine(zt[:,None],r)[:,0]
top=np.stack([waistring(z_,t) for z_ in zr],1); w=np.clip((np.arange(top.shape[1])/(top.shape[1]-1)-.35)/.65,0,1)[None,:,None]**1.3; top=top*(1-w)+(crotch_o[:,None]+(top-top[:,-1:])*[0,0,1])*w; top[:,-1]=crotch_o; top[0,:,0]=0; top[-1,:,0]=0
zl=np.array([.745,.685,.62,.555,.495,.435,.37,.305,.24,.170,.105]); assert len(zl)==NL
def legs(ids,start): R1=[legring(z_,phi[ids]) for z_ in zl]; return np.stack([fine(c,r) for c in np.stack([start]+R1,1)])
O=legs(np.arange(nO+1),crotch_o); I_=legs(np.arange(nO,nO+(K1+K2)*r+1),crotch_i); IB,IF=I_[:K2*r+1],I_[K2*r:]
ring=np.concatenate([IF[:-1],O,IB[1:]],0); a_=np.concatenate([np.zeros((1,ring.shape[1])),np.cumsum(np.linalg.norm(np.diff(ring,axis=0),axis=2),0)]); mid=len(IF)-1+nO//2; u=a_-a_[mid]; v=-np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(ring[mid],axis=0),axis=1))]); v=np.broadcast_to(v[None],u.shape); nf=len(IF)-1
at_=np.concatenate([np.zeros((1,top.shape[1])),np.cumsum(np.linalg.norm(np.diff(top,axis=0),axis=2),0)]); ut=at_-at_[nO//2]; vt=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(top[nO//2],axis=0),axis=1))]); vt=vt[-1]-vt
m=Mesh2(); G={}; mir=lambda X:X*[-1,1,1]
for sd in (1,-1):
    s_='l' if sd>0 else 'r'; f=(lambda X:X) if sd>0 else mir; uo=0 if sd>0 else 1.3
    G[sd,'T']=m.add('T'+s_,np.stack([sd*ut+uo,np.broadcast_to(vt[None],ut.shape)],-1)[:,::-1],f(top)[:,::-1],flip=sd>0)
    for nm,X,sl in (('O',O,slice(nf,nf+nO+1)),('IF',IF,slice(0,nf+1)),('IB',IB,slice(nf+nO,None))): G[sd,nm]=m.add(nm+s_,np.stack([sd*u[sl]+uo,v[sl]],-1)[:,::-1],f(X)[:,::-1],flip=sd>0)
    a,b,c,d=(G[sd,x] for x in ('T','O','IF','IB')); m.seam(a[:,1],a[:,0],b[:,-1],b[:,-2]); m.seam(c[-2],c[-1],b[0],b[1]); m.seam(b[-2],b[-1],d[0],d[1]); m.seam(d[-2],d[-1],c[0],c[1])
a,b=G[1,'T'],G[-1,'T']; m.seam(a[1],a[0],b[0],b[1]); m.seam(a[-2],a[-1],b[-1],b[-2])
for nm in ('IF','IB'): a,b=G[1,nm],G[-1,nm]; m.seam(a[:,-2],a[:,-1],b[:,-1],b[:,-2])
m.build(); print('verts',m.n,'quads',len(m.q)); X3=np.concatenate([p['x'].reshape(-1,3) for p in m.p]); rg=np.random.default_rng(5)
def scale(name,uv,d):
    """extra cloth: gathered waist, length that breaks into folds over knee and shin"""
    y=uv[...,1]; k=1.
    if name[0]=='T': return 1.10 if d==0 else 1.05 if d==2 else 1.015
    z=.80+y; g=.075*np.exp(-((z-.47)/.085)**2)+.062*np.exp(-((z-.17)/.10)**2)+.045*np.exp(-((z-.70)/.07)**2)+.020; w_=.085*sstep(.30,.75,z)+.045; return 1+(g if d==1 else w_ if d==0 else .5*(g+w_))      # d=1 along the leg: bags at the knee, bunches above the foot, breaks below the hip
E=m.edges(stretch=2e-8,shear=6e-7,bend=1.5e-5,seam_bend=1.6e-5,metric=X3,scale=scale,far=(3,2e-5)); x0=m.x0.copy(); add=[]
for sd in (1,-1):                                    # firm hem
    for nm in ('O','IF','IB'):
        i=G[sd,nm]
        for a_,b_,c_ in ((0,2,3e-7),(0,1,3e-7)): add.append((m.vid[i[:,a_]],m.vid[i[:,b_]],np.linalg.norm(X3[i[:,a_]]-X3[i[:,b_]],axis=1),c_))
        for st_ in (2,4): add.append((m.vid[i[:-st_,0]],m.vid[i[st_:,0]],np.linalg.norm(X3[i[:-st_,0]]-X3[i[st_:,0]],axis=1),4e-6))
E=tuple(np.concatenate([E[k]]+[np.broadcast_to(a[k],a[0].shape) for a in add]) for k in range(4))
for _ in range(30): D,nn=col(x0); x0+=nn*np.minimum(np.maximum(.004-D,0),.02)[:,None]
s=Sim(x0,E,col,thick=.004); s.rex=.024; s.pr=.0056; s.mu=.45; s.x+=rg.standard_normal(x0.shape)*.0006
top_=np.unique(np.concatenate([m.vid[G[sd,'T'][:,-1]] for sd in (1,-1)])); s.pin(top_,x0[top_],.6)
s.run(.4,k0=0,k1=1,damp=.98,grav=3.); print('ramp',s.strain(),round(time.time()-t0,1)); s.run(1.4,damp=.995); s.run(.7,damp=.985); s.run(.25,damp=.95); x=s.x
hem=np.unique(np.concatenate([m.vid[G[sd,nm][:,0]] for sd in (1,-1) for nm in ('O','IF','IB')])); print(s.strain(),'speed',np.abs(s.v).max().round(3),'min dist',col(x)[0].min().round(4),'hem z',x[hem,2].min().round(3),x[hem,2].max().round(3),round(time.time()-t0,1)); save_hi(A+'/wip/hi_trousers.npz',m,x,r)
