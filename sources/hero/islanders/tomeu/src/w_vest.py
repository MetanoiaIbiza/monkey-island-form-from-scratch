# w_vest.py [r] : brown waistcoat, open in front, draped over the shirt -> wip/hi_vest.npz
from garm import *
import time; t0=time.time(); r=int(sys.argv[1]) if len(sys.argv)>1 else 4
B=load(); M=sim_pose(B); sdf=torso_sdf(B,M).union(layer_sdf('trousers',.002)).union(layer_sdf('shirt',.0022)); print('sdf',round(time.time()-t0,1))
HPS=(.098,1.432); TIP=(.208,1.404); UA=(.283,1.138); CBN=1.405; HW=.289; HS=.955; HF=.918; FX=.058; VZ=1.215
nu,ns,na=6,6,6; nv=ns+na
arm_f=bez(UA,(.205,1.146),(.182,1.290),TIP,n=60); arm_b=bez(UA,(.212,1.146),(.196,1.290),TIP,n=60); neck_b=bez((0,CBN),(.050,CBN),(.082,CBN+.006),HPS,n=50); side=lambda:bez((HW-.004,HS),(HW,1.05),UA,n=40)
front=join(bez((FX+.006,HF),(FX,1.0),(FX-.002,1.12),(FX,VZ),n=40),bez((FX,VZ),(FX+.004,VZ+.030),(.078,1.34),HPS,n=40))
def half(fr):
    R=join(resample(side(),ns),resample(arm_f if fr else arm_b,na)); to=resample(poly(HPS,TIP),nu)
    if fr: L=resample(front,nv); bo=resample(bez((FX+.006,HF),(FX+.050,HF+.004),(.170,HS-.006),(HW-.004,HS),n=40),nu)
    else: k=3; L=join(resample(poly((0,HS-.002),(0,CBN)),nv-k),resample(neck_b,k)); bo=resample(poly((0,HS-.002),(HW-.004,HS)),nu)
    return bo,to,L,R
m=Mesh2(); I={}
for sd in (1,-1):
    for fr in (1,0):
        bo,to,L,R=[fine(c,r) for c in half(fr)]; P=coons(bo,to,L,R); X=dome(P[...,0],P[...,1],fr,HW+.006,.222,.215,.155,yc=-.028,z0=1.24,hps=(.090,1.446),tip=(.212,1.420),ysh=-.010); X[...,0]*=sd; P=P*[sd,1.]+([0,0] if fr else [1.3,0]); I[sd,fr]=m.add(('F' if fr else 'B')+('l' if sd>0 else 'r'),P,X,flip=(sd>0)^(not fr))
k=(nv-3)*r+1; m.seam(I[1,0][1,:k],I[1,0][0,:k],I[-1,0][0,:k],I[-1,0][1,:k]); k=ns*r
for sd in (1,-1): b,f=I[sd,0],I[sd,1]; m.seam(b[-2,:k+1],b[-1,:k+1],f[-1,:k+1],f[-2,:k+1]); m.seam(b[:,-2],b[:,-1],f[:,-1],f[:,-2])
m.build(); print('verts',m.n,'quads',len(m.q)); x0=m.x0.copy()
for _ in range(40): D,n=sdf(x0); x0+=n*np.minimum(np.maximum(.005-D,0),.02)[:,None]
E=m.edges(stretch=1.5e-8,shear=4e-7,bend=5e-6,seam_bend=5e-6,far=(3,8e-6)); add=[]
def firm(i,c=1.5e-7):
    for a,b in ((0,1),(0,2)): add.append((m.vid[i[:,a]],m.vid[i[:,b]],np.linalg.norm(m.uvn[i[:,a]]-m.uvn[i[:,b]],axis=1),c))
    for st_ in (2,4): add.append((m.vid[i[:-st_,0]],m.vid[i[st_:,0]],np.linalg.norm(m.uvn[i[:-st_,0]]-m.uvn[i[st_:,0]],axis=1),1.5e-6))
for sd in (1,-1): firm(I[sd,1].T); firm(I[sd,1]); firm(I[sd,0]); firm(I[sd,1][::-1,ns*r:].T); firm(I[sd,0][::-1,ns*r:].T)
E=tuple(np.concatenate([E[q]]+[np.broadcast_to(a[q],a[0].shape) for a in add]) for q in range(4))
s=Sim(x0,E,sdf,thick=.0034); s.rex=.022; s.pr=.0052; s.mu=.5; ed=lambda a:m.vid[np.concatenate([I[1,1][:a,:].ravel(),I[-1,1][:a,:].ravel()])]
for sd in (1,-1): e=m.vid[I[sd,1][0]]; s.sg[e]=sd; s.lim[e]=.040; s.lim2[e]=.092
s.limk=.12; s.run(.35,k0=0,k1=1,damp=.97,grav=1.); print('ramp',s.strain(),round(time.time()-t0,1)); s.run(1.2,damp=.992); s.run(.8,damp=.985); s.run(.25,damp=.95); x=s.x
print(s.strain(),'speed',np.abs(s.v).max().round(3),'min dist',sdf(x)[0].min().round(4),round(time.time()-t0,1)); f=I[1,1]; print('front edge',x[m.vid[f[0,::r*3]]].round(3).tolist(),'side hem',x[m.vid[f[-1,0]]].round(3),'HPS',x[m.vid[f[0,-1]]].round(3),'tip',x[m.vid[f[-1,-1]]].round(3)); save_hi(A+'/wip/hi_vest.npz',m,x,r)
