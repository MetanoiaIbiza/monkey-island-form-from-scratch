# w_shirt.py [r] : old linen shirt: loose body tucked into the sash, sleeves to above the elbow, band collar (pattern scheme of hero/clothes_island/tee.py with the measures of this figure) -> wip/hi_shirt.npz
from garm import *
import time; t0=time.time(); r=int(sys.argv[1]) if len(sys.argv)>1 else 4
B=load(); M=sim_pose(B); sdf=torso_sdf(B,M).union(layer_sdf('trousers',.002)); print('sdf',round(time.time()-t0,1))
HEM=.925; HPS=(.082,1.432); TIP=(.226,1.396); UA=(.284,1.180); CFN,CBN=1.352,1.414; HW=.286
nu,ns,na=7,7,7; nv=ns+na
side=lambda:bez((HW-.006,HEM),(HW,1.05),UA,n=40); arm_f=bez(UA,(.232,1.184),(.200,1.290),TIP,n=60); arm_b=bez(UA,(.238,1.184),(.212,1.290),TIP,n=60)
neck_f=bez((0,CFN),(.050,CFN),(.078,CFN+.045),HPS,n=50); neck_b=bez((0,CBN),(.045,CBN),(.072,CBN+.004),HPS,n=50)
def half(front):
    neck=neck_f if front else neck_b; cn=CFN if front else CBN; k=4 if front else 3
    L=join(resample(poly((0,HEM),(0,cn)),nv-k),resample(neck,k)); R=join(resample(side(),ns),resample(arm_f if front else arm_b,na)); return resample(poly((0,HEM),(HW-.006,HEM)),nu),resample(poly(HPS,TIP),nu),L,R
m=Mesh2(); I={}
for sd in (1,-1):
    for fr in (1,0):
        bo,to,L,R=[fine(c,r) for c in half(fr)]; P=coons(bo,to,L,R); X=dome(P[...,0],P[...,1],fr,HW+.006,.208,.185,.135,yc=-.028,z0=1.20,hps=(.076,1.438),tip=(.228,1.402),ysh=-.010); X[...,0]*=sd; P=P*[sd,1.]+([0,0] if fr else [1.3,0]); I[sd,fr]=m.add(('F' if fr else 'B')+('l' if sd>0 else 'r'),P,X,flip=(sd>0)^(not fr))
for fr in (1,0): k=(nv-(4 if fr else 3))*r+1; m.seam(I[1,fr][1,:k],I[1,fr][0,:k],I[-1,fr][0,:k],I[-1,fr][1,:k])
alen=arclen(arm_f)[-1]+arclen(arm_b)[-1]; WU,WH,CAP,SL=.385,.365,.100,.222
from scipy.optimize import brentq
def cap(c): return join(bez((-WU/2,-CAP),(-WU/2+.08,-CAP+.012),(-.095,0+c),(0,0),n=60),bez((0,0),(.095,0+c),(WU/2-.075,-CAP+.008),(WU/2,-CAP),n=60))
c0=brentq(lambda c:arclen(cap(c))[-1]-alen*1.015,0.,.2); CC=cap(c0); print('armhole',round(alen,3),'cap bulge',round(c0,3)); nsl=5
for sd in (1,-1):
    top=join(resample(CC[:60],na),resample(CC[59:],na)); bo=resample(poly((-WH/2,-SL),(WH/2,-SL)),2*na); L=resample(poly((-WH/2,-SL),(-WU/2,-CAP)),nsl); R=resample(poly((WH/2,-SL),(WU/2,-CAP)),nsl); bo,top,L,R=[fine(c,r) for c in (bo,top,L,R)]; P=coons(bo,top,L,R)
    A0,d,f,lat=arm_frame(M,B,sd); b,fr_=I[sd,0],I[sd,1]; k=ns*r; xa=np.concatenate([p['x'].reshape(-1,3) for p in m.p]); hole=np.concatenate([xa[b[-1,k:]],xa[fr_[-1,k:][::-1]][1:]]); X=sleeve_start(A0,d,f,lat,hole,P.shape[1]-1,.17,.215,.064); P2=P*[1,1]+[2.4+(0 if sd>0 else .5),1.2]
    I['S',sd]=i=m.add('S'+('l' if sd>0 else 'r'),P2,X,flip=sd<0)
    m.seam(i[1],i[0],i[-1],i[-2]); m.seam(i[:na*r+1,-2],i[:na*r+1,-1],b[-1,k:],b[-2,k:]); m.seam(i[na*r:,-2],i[na*r:,-1],fr_[-1,k:][::-1],fr_[-2,k:][::-1]); m.seam(b[-2,:k+1],b[-1,:k+1],fr_[-1,:k+1],fr_[-2,:k+1]); m.seam(b[:,-2],b[:,-1],fr_[:,-1],fr_[:,-2])
def nb_path(fr,sd): k=4 if fr else 3; return I[sd,fr][0,(nv-k)*r:]
ring=np.concatenate([nb_path(1,1),nb_path(0,1)[::-1][1:],nb_path(0,-1)[1:],nb_path(1,-1)[::-1][1:]])
pn=np.concatenate([p['uv'].reshape(-1,2) for p in m.p]); seg=np.linalg.norm(np.diff(pn[ring],axis=0),axis=1); seg[seg>.05]=0; bad=seg==0; seg[bad]=np.median(seg[~bad]); s_=np.concatenate([[0],np.cumsum(seg)]); print('neck line',round(s_[-1],3))
xn=np.concatenate([p['x'].reshape(-1,3) for p in m.p])[ring]; hb=.032; nh=r; P=np.stack(np.broadcast_arrays(s_[:,None]*.97,np.linspace(0,hb,nh+1)[None]),-1)+[0,1.9]
cen=np.array([0,-.035]); X=np.repeat(xn[:,None],nh+1,1).copy(); q=np.linspace(0,1,nh+1)[None,:]; X[...,:2]=cen+(X[...,:2]-cen)*(1-.12*q[...,None]); X[...,2]+=.026*q
i=m.add('N',P,X,flip=True); m.weld(i[:,0],ring); m.weld(i[0],i[-1]); m.p[-1]['bend']=8e-7; I['N']=i; m.build(); print('verts',m.n,'quads',len(m.q))
def scale(name,uv,d):
    """a little extra length: soft folds of old linen above the sash and in the sleeve"""
    y=uv[...,1]
    if name[0]=='S': return 1.02+.05*np.exp(-((y-1.2+SL-.03)/.03)**2) if d==1 else 1.
    if name[0] in 'FB': return 1.02+.10*np.exp(-((y-1.03)/.05)**2) if d==1 else 1.
    return 1.
x0=m.x0.copy()
for _ in range(30): D,n=sdf(x0); x0+=n*np.minimum(np.maximum(.004-D,0),.02)[:,None]
s=Sim(x0,m.edges(stretch=2e-8,shear=6e-7,bend=1.8e-5,seam_bend=1.6e-5,scale=scale,far=(3,2.4e-5)),sdf,thick=.0026); s.rex=.022; s.pr=.0048; s.mu=.40
hem=np.unique(np.concatenate([m.vid[I[sd,fr][:,0]] for sd in (1,-1) for fr in (1,0)])); s.run(.35,k0=0,k1=1,damp=.97,grav=1.); print('ramp',s.strain(),round(time.time()-t0,1))
hp=s.x[hem].copy(); hp[:,2]=.952; D,n=sdf(hp); hp-=n*(D-.003)[:,None]; hp[:,2]=.952; s.pin(hem,hp,.05); s.run(.3,damp=.97,grav=6.); s.run(1.2,damp=.992); s.run(.8,damp=.985); s.run(.25,damp=.95); x=s.x
print(s.strain(),'speed',np.abs(s.v).max().round(3),'min dist',sdf(x)[0].min().round(4),round(time.time()-t0,1)); print('CFneck',x[m.vid[I[1,1][0,(nv-4)*r]]].round(3),'CBneck',x[m.vid[I[1,0][0,(nv-3)*r]]].round(3),'HPS',x[m.vid[I[1,1][0,-1]]].round(3),'tip',x[m.vid[I[1,1][-1,-1]]].round(3),'sleeve hem',x[m.vid[I['S',1][:,0]]].mean(0).round(3)); save_hi(A+'/wip/hi_shirt.npz',m,x,r)
