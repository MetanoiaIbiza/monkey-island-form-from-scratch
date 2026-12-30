# w_smock.py [r] : long painter's smock of pale linen: wide body gathered by a sash at the waist, long sleeves gathered at the wrist, soft turned-down collar, open at the throat -> wip/hi_smock.npz
from garm import *
import time; t0=time.time(); r=int(sys.argv[1]) if len(sys.argv)>1 else 3
B=load(); M=sim_pose(B); lo,hi,hh=(-.50,-.40,.40),(.50,.28,1.68),.0070; body=smooth_body(B,lbs(B.co,B.W,M)); J=arm_frame(M,B,1)[0]; hd=B.W[:,B.bi['head']]; T=B.tri[(hd[B.tri]<.5).all(1)]; N=vert_normals(body,B.tri); sdf=armpit(make_sdf(body,T,lo,hi,hh,N=N),c=(J[0]+.033,-.015,J[2]-.165)); zg=lo[2]+np.arange(sdf.g.shape[2])*hh; sdf.g=sdf.g-(.013*(1-sstep(.90,1.02,zg))).astype('f4')[None,None]; print('sdf',round(time.time()-t0,1),sdf.g.shape)
HEM=.455; HPS=(.082,1.592); TIP=(.243,1.524); UA=(.292,1.285); CFN,CBN=1.492,1.578; HWH,HWW=.345,.302; BELT,ZB=1.087,1.100
nu,ns,na=8,20,6; nv=ns+na
side=lambda:bez((HWH-.004,HEM),(HWH-.022,.78),(HWW-.02,1.06),UA,n=60); arm_f=bez(UA,(.236,1.292),(.206,1.405),TIP,n=60); arm_b=bez(UA,(.242,1.292),(.218,1.405),TIP,n=60)
neck_f=bez((0,CFN),(.044,CFN+.004),(.076,CFN+.045),HPS,n=50); neck_b=bez((0,CBN),(.045,CBN),(.072,CBN+.003),HPS,n=50); wside=lambda z:np.interp(z,[HEM,.80,1.06,1.285,1.6],[HWH,.325,.300,.292,.292])
def half(front):
    neck=neck_f if front else neck_b; cn=CFN if front else CBN; k=4 if front else 3
    L=join(resample(poly((0,HEM),(0,cn)),nv-k),resample(neck,k)); R=join(resample(side(),ns),resample(arm_f if front else arm_b,na)); return resample(poly((0,HEM),(HWH-.004,HEM)),nu),resample(poly(HPS,TIP),nu),L,R
def tent(px,pz,front):
    """start shape: a bell that narrows to the shoulders"""
    q=np.clip(px/wside(pz),0,1.0)*np.pi/2; k=1-sstep(.62,1.05,pz); a=.222+.055*k; bf,bb=.205+.03*k,.150+.05*k; x=a*np.sin(q); b=bf if front else -bb; yc,z0,ysh=-.030,1.36,-.008
    zs=np.interp(x,[0,HPS[0],TIP[0],.3],[HPS[1]+.01,HPS[1],TIP[1],TIP[1]-.05])+.012; t=np.clip((pz-z0)/(zs-z0),0,1); z=np.where(pz>z0,z0+(zs-z0)*np.sin(t*np.pi/2),pz); kk=np.where(pz>z0,np.cos(t*np.pi/2),1.); y=yc-b*np.cos(q); y=ysh+(y-ysh)*kk; return np.stack([x,y,z],-1)
m=Mesh2(); I={}
for sd in (1,-1):
    for fr in (1,0):
        bo,to,L,R=[fine(c,r) for c in half(fr)]; P=coons(bo,to,L,R); X=tent(P[...,0],P[...,1],fr); X[...,0]*=sd; P=P*[sd,1.]+([0,0] if fr else [1.3,0]); I[sd,fr]=m.add(('F' if fr else 'B')+('l' if sd>0 else 'r'),P,X,flip=(sd>0)^(not fr))
for fr in (1,0): k=(nv-(4 if fr else 3))*r+1; k-=2*r if fr else 0; m.seam(I[1,fr][1,:k],I[1,fr][0,:k],I[-1,fr][0,:k],I[-1,fr][1,:k])       # front seam ends below the throat: open slit
alen=arclen(arm_f)[-1]+arclen(arm_b)[-1]; WU,WH,CAP,SL=.415,.330,.100,.605
from scipy.optimize import brentq
def cap(c): return join(bez((-WU/2,-CAP),(-WU/2+.08,-CAP+.012),(-.095,0+c),(0,0),n=60),bez((0,0),(.095,0+c),(WU/2-.075,-CAP+.008),(WU/2,-CAP),n=60))
c0=brentq(lambda c:arclen(cap(c))[-1]-alen*1.02,-.05,.2); CC=cap(c0); print('armhole',round(alen,3),'cap bulge',round(c0,3)); nsl=14; HP={}
def armline(sd):
    s='l' if sd>0 else 'r'; a=lambda b:(M[B.bi[b]]@np.r_[B.rest[b][:3,3],1])[:3]; return a('upperarm_'+s),a('lowerarm_'+s),a('hand_'+s)
def tube(sd,hole,nv_,WR=.034):
    """start of the sleeve round the bent arm, row 0 = wrist"""
    A0,A1,A2=armline(sd); d1,d2=nrm(A1-A0),nrm(A2-A1); u=arclen(hole); th=u/u[-1]*2*np.pi; f=np.array([0,-1.,0]); f=nrm(f-(f@d1)*d1); lat=np.cross(f,d1)*sd; lat*=np.sign(lat[0]*sd); f2=nrm(f-(f@d2)*d2+np.array([0,0,-.0])); l2=np.cross(f2,d2)*sd; l2=nrm(l2*np.sign(l2[0]*sd)); rows=[]
    l1_,l2_=np.linalg.norm(A1-A0),np.linalg.norm(A2-A1); tot=l2_-.018+l1_-.055
    for k in range(nv_+1):
        q=k/nv_; s_=q*tot; e=sstep(-.05,.05,s_-(l2_-.018)); c=A2-d2*(.018+min(s_,l2_-.018)) if s_<l2_-.018 else A1-d1*(s_-(l2_-.018)); f_,l_=nrm(f2*(1-e)+f*e),nrm(l2*(1-e)+lat*e); R=np.interp(q,[0,.08,.3,.5,1],[WR+.004,.052,.062,.070,.080]); ring=c+R*(-np.cos(th)[:,None]*l_-np.sin(th)[:,None]*f_); w=sstep(.62,1.,q); rows.append(ring*(1-w)+hole*w)
    c=A2-d2*.016; HP[sd]=c+np.array([1.,1,1])*(WR*(-np.cos(th)[:,None]*l2-np.sin(th)[:,None]*f2*.86)); return np.stack(rows,1)
for sd in (1,-1):
    top=join(resample(CC[:60],na),resample(CC[59:],na)); bo=resample(poly((-WH/2,-SL),(WH/2,-SL)),2*na); L=resample(poly((-WH/2,-SL),(-WU/2,-CAP)),nsl); R=resample(poly((WH/2,-SL),(WU/2,-CAP)),nsl); bo,top,L,R=[fine(c,r) for c in (bo,top,L,R)]; P=coons(bo,top,L,R)
    b,fr_=I[sd,0],I[sd,1]; k=ns*r; xa=np.concatenate([p['x'].reshape(-1,3) for p in m.p]); hole=np.concatenate([xa[b[-1,k:]],xa[fr_[-1,k:][::-1]][1:]]); X=tube(sd,hole,P.shape[1]-1); P2=P+[2.6+(0 if sd>0 else .6),1.3]; I['S',sd]=i=m.add('S'+('l' if sd>0 else 'r'),P2,X,flip=sd<0)
    m.seam(i[1],i[0],i[-1],i[-2]); m.seam(i[:na*r+1,-2],i[:na*r+1,-1],b[-1,k:],b[-2,k:]); m.seam(i[na*r:,-2],i[na*r:,-1],fr_[-1,k:][::-1],fr_[-2,k:][::-1]); m.seam(b[-2,:k+1],b[-1,:k+1],fr_[-1,:k+1],fr_[-2,:k+1]); m.seam(b[:,-2],b[:,-1],fr_[:,-1],fr_[:,-2])
nb=lambda fr,sd:I[sd,fr][0,(nv-(4 if fr else 3))*r:]
ring=np.concatenate([nb(1,1),nb(0,1)[::-1][1:],nb(0,-1)[1:],nb(1,-1)[::-1][1:]]); pn=np.concatenate([p['uv'].reshape(-1,2) for p in m.p]); seg=np.linalg.norm(np.diff(pn[ring],axis=0),axis=1); seg[seg>.05]=0; bad=seg==0; seg[bad]=np.median(seg[~bad]); s_=np.concatenate([[0],np.cumsum(seg)]); print('neck line',round(s_[-1],3))
xn=np.concatenate([p['x'].reshape(-1,3) for p in m.p])[ring]; HB,HS=.034,.034; nh=3; q=np.linspace(0,1,nh+1); P=np.stack(np.broadcast_arrays(((s_-s_[-1]/2)[:,None])*(1+0*q)[None]+s_[-1]/2,(q*HB)[None]),-1)+[0,2.0]; cen=np.array([0,-.030]); X=np.repeat(xn[:,None],nh+1,1).copy()
for j,a in enumerate(q*HB):
    up=min(a,HS)/HS; dn=0.; X[:,j,:2]=cen+(X[:,j,:2]-cen)*(1-.12*up+.52*dn); X[:,j,2]+=.024*up-.050*dn+.010*(dn>0)
i=m.add('N',P,X,flip=True); m.weld(i[:,0],ring); m.p[-1]['bend']=6e-6; I['N']=i; m.build(); print('verts',m.n,'quads',len(m.q))
def scale(name,uv,d):
    y=uv[...,1]
    if name[0]=='S': yy=y-1.3; return 1.02+.06*np.exp(-((yy+SL-.05)/.04)**2)+.05*np.exp(-((yy+.33)/.05)**2) if d==1 else 1.
    if name[0] in 'FB': return 1.01+.05*np.exp(-((y-1.14)/.05)**2) if d==1 else 1.
    return 1.
x0=m.x0.copy()
for _ in range(30): D,n=sdf(x0); x0+=n*np.minimum(np.maximum(.004-D,0),.02)[:,None]
s=Sim(x0,m.edges(stretch=2e-8,shear=6e-7,bend=4.5e-5,seam_bend=4e-5,scale=scale,far=(3,8e-5)),sdf,thick=.0032); s.rex=.030; s.pr=.0062; s.mu=.40
# belt: one pattern row is drawn to the waist, the cloth above it bags a little
bv,ba=[],[]; bb_=BVH(body,B.tri[(wsum(B,ARMB)[B.tri]<.3).all(1)])
for sd in (1,-1):
    for fr in (1,0): i=I[sd,fr]; uv=m.uvn[i]; kb=np.argmin(np.abs(uv[...,1]-BELT),1); c_=np.arange(len(i)); q=(np.abs(uv[c_,kb,0]-(0 if fr else 1.3)))/wside(uv[c_,kb,1])*np.pi/2; a=q if fr else np.pi-q; bv.append(m.vid[i[c_,kb]]); ba.append(a*sd)
bv,ba=np.concatenate(bv),np.concatenate(ba); bv,ix=np.unique(bv,return_index=True); ba=ba[ix]; D_=np.stack([np.sin(ba),-np.cos(ba),0*ba],-1); O=np.c_[0*ba,0*ba-.035,0*ba+ZB]; H,F=bb_.ray(O+D_*.6,-D_,.6); rb=.6-H+.0075+.0035*np.sin(ba*23); r0_=np.linalg.norm(s.x[bv][:,:2]-[0,-.035],axis=1)
wr=[(m.vid[I['S',sd][:,0]],HP[sd]) for sd in (1,-1)]
def pins(k,kz=1.,st=.35):
    s.unpin(); rr=r0_*(1-k)+rb*k; s.pin(bv,np.c_[D_[:,:2]*rr[:,None]+[0,-.035],np.full(len(bv),BELT*(1-kz)+(ZB+.006*np.cos(ba))*kz)],st)
    for w_,p_ in wr: s.pin(w_,p_,.3)
pins(0,0); s.run(.25,k0=0,k1=1,damp=.97,grav=1.); print('ramp',s.strain(),round(time.time()-t0,1),flush=True)
for j in range(8): pins((j+1)/8,min(1,(j+1)/5)); s.run(.05,damp=.985,grav=6.)
s.run(1.6,damp=.993); print('hang',s.strain(),round(time.time()-t0,1),flush=True); s.run(.9,damp=.990); s.run(.25,damp=.95); x=s.x
print(s.strain(),'speed',np.abs(s.v).max().round(3),'min dist',sdf(x)[0].min().round(4),round(time.time()-t0,1)); hem=np.unique(np.concatenate([m.vid[I[sd,fr][:,0]] for sd in (1,-1) for fr in (1,0)])); print('hem z',x[hem,2].min().round(3),x[hem,2].max().round(3),'neck front',x[m.vid[I[1,1][0,(nv-4)*r]]].round(3),'HPS',x[m.vid[I[1,1][0,-1]]].round(3),'tip',x[m.vid[I[1,1][-1,-1]]].round(3)); save_hi(A+'/wip/hi_smock.npz',m,x,r)
