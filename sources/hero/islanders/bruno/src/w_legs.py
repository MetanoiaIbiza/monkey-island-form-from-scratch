# w_legs.py [r] : narrow trousers, only the legs from the middle of the thigh down (the rest is under the smock): two tubes, a little too long, so they lie in folds over the shoes -> wip/hi_legs.npz
from garm import *
import time; t0=time.time(); r=int(sys.argv[1]) if len(sys.argv)>1 else 4; B=load(); M=np.tile(np.eye(4),(len(B.bones),1,1)); M=sim_pose(B); body=smooth_body(B,lbs(B.co,B.W,M)); lo,hi,h=(-.36,-.36,-.03),(.36,.20,.80),.006; wl=wsum(B,('thigh','calf','foot','ball')); T=B.tri[(wl[B.tri]>.5).all(1)]; col=make_sdf(body,T,lo,hi,h); print('sdf',round(time.time()-t0,1)); zg=lo[2]+np.arange(col.g.shape[2])*h; col.g=col.g-(.004*(1-sstep(.10,.16,zg))).astype('f4')[None,None]
ZT,ZH=.70,.052; nu,nv=10,15; cx=lambda z:np.interp(z,[.05,.12,.20,.30,.42,.54,.62,.70],[.199,.196,.188,.180,.168,.157,.145,.133]); m=Mesh2(); I={}
b=BVH(body,T); pc=PchipInterpolator([.05,.12,.22,.32,.42,.54,.62,.70],[-.004,.000,.004,.004,-.002,-.030,-.036,-.036]); RX=PchipInterpolator([.05,.12,.22,.32,.42,.54,.62,.70],[.069,.067,.068,.072,.074,.076,.083,.093]); RY=PchipInterpolator([.05,.12,.22,.32,.42,.54,.62,.70],[.073,.069,.071,.076,.077,.077,.084,.094])
z=np.linspace(ZH,ZT,nv*r+1); th=np.linspace(0,2*np.pi,nu*r+1)+np.pi
for sd in (1,-1):
    X=np.stack([np.stack([sd*(cx(z_)+RX(z_)*np.sin(th)),pc(z_)-RY(z_)*np.cos(th),0*th+z_],-1) for z_ in z],1); P=np.stack(np.broadcast_arrays(((th-2*np.pi)*.074*sd)[:,None],z[None]),-1)+[0 if sd>0 else 1.,0]; i=m.add('L'+('l' if sd>0 else 'r'),P,X,flip=sd<0); I[sd]=i; m.seam(i[1],i[0],i[-1],i[-2])
m.build(); X3=np.concatenate([p['x'].reshape(-1,3) for p in m.p]); print('verts',m.n)
def scale(n,uv,d):
    y=uv[...,1]
    if d==1: return 1.015+.13*np.exp(-((y-.115)/.055)**2)+.05*np.exp(-((y-.50)/.07)**2)+.03*np.exp(-((y-.30)/.05)**2)
    return 1.0
E=m.edges(stretch=2e-8,shear=6e-7,bend=1.1e-5,seam_bend=1.1e-5,metric=X3,scale=scale,far=(3,9e-6)); x0=m.x0.copy(); x0+=np.random.default_rng(4).standard_normal(x0.shape)*.0007
for _ in range(30): D,n=col(x0); x0+=n*np.minimum(np.maximum(.004-D,0),.02)[:,None]
s=Sim(x0,E,col,thick=.0036); s.rex=.024; s.pr=.0052; s.mu=.45; top=np.unique(np.concatenate([m.vid[I[sd][:,-1]] for sd in (1,-1)])); s.pin(top,x0[top],.6); s.run(.3,k0=0,k1=1,damp=.98,grav=3.); print('ramp',s.strain(),round(time.time()-t0,1)); s.run(1.2,damp=.993); s.run(.5,damp=.985); s.run(.2,damp=.95); x=s.x
hem=np.unique(np.concatenate([m.vid[I[sd][:,0]] for sd in (1,-1)])); print(s.strain(),'min dist',col(x)[0].min().round(4),'hem z',x[hem,2].min().round(3),x[hem,2].max().round(3),round(time.time()-t0,1)); save_hi(A+'/wip/hi_legs.npz',m,x,r)
