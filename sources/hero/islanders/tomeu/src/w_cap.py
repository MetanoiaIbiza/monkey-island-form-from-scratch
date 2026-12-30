# w_cap.py [r] : barretina (long red wool cap): band round the head, the long bag falls over to his right side -> wip/hi_cap.npz
from garm import *; from face import Face
import time; t0=time.time(); r=int(sys.argv[1]) if len(sys.argv)>1 else 4
f=Face(); B=f.B; M=sim_pose(B); body=smooth_body(B,lbs(B.co,B.W,M)); lo,hi,h=(-.33,-.32,1.36),(.28,.22,2.02),.006; ear=(f.cA[:,0]>69)&(f.cA[:,1]>-66)&(f.cA[:,2]<1722)&(f.cA[:,2]>1640); T=B.tri; T=T[~ear[T].any(1)]; sdf=make_sdf(body,T,lo,hi,h,N=vert_normals(body,B.tri)); print('sdf',round(time.time()-t0,1))
nu,nv=20,13; H=.36; BAND=.040
# rim: sampled by direction around the head axis, high at the front, low at the nape, a little higher on his left side
an=np.linspace(0,2*np.pi,240,endpoint=False); C0=np.array([0,-.048]); zr=1.572+.0165*np.cos(an)+.004*np.sin(an)-.003*np.cos(2*an)      # an = 0 front, +90 deg his left
def skull(an,z): D=np.stack([np.sin(an),-np.cos(an),0*an],-1); O=np.stack([0*an+C0[0],0*an+C0[1],z],-1); d,F=f.bvh.ray(O+D*.3,-D,.3); d=.3-d; ok=F>=0; q=np.arange(len(an)); d=np.interp(q,np.r_[q[ok]-len(an),q[ok],q[ok]+len(an)],np.r_[d[ok],d[ok],d[ok]]); return O+D*d[:,None],D
fb=BVH(body,T); f.bvh=fb
def ringpts(z,off): P,D=skull(an,z); k=np.exp(-.5*(np.fft.fftfreq(240)*240/9)**2); r_=np.linalg.norm(P[:,:2]-C0,axis=1); r_=np.maximum(r_,np.fft.ifft(np.fft.fft(r_)*k).real); return np.c_[C0+D[:,:2]*(r_+off)[:,None],z]
R0=ringpts(zr,.0045); L=np.linalg.norm(np.diff(np.r_[R0,R0[:1]],axis=0),axis=1).sum(); print('head girth',round(L,3)); s_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.r_[R0,R0[:1]],axis=0),axis=1))]
nU=nu*r; u=np.linspace(0,1,nU+1); th=np.interp(u*L,s_,np.r_[an,2*np.pi]); vs=np.r_[np.linspace(0,BAND,2*r+1),np.linspace(BAND,H,(nv-2)*r+1)[1:]]; nV=len(vs)-1
wid=np.interp(vs,[0,BAND,.10,.18,.26,.32,.36],[1,1.0,1.03,.92,.70,.50,.34]); UV=np.stack(np.broadcast_arrays((u[:,None]-.5)*L*wid[None],vs[None]),-1).copy()
# start: cone that leans to his right and a little forward
P=np.zeros((nU+1,nV+1,3)); base=lambda v:ringpts(zr+v*.97-.10*max(0,v-.03),.0050+.02*max(0,v-.04))
for j,v in enumerate(vs):
    if v<=.062: Q=base(v)
    else:
        Q=base(.062); c=Q.mean(0); k=(v-.062)/(H-.062); a=1.05*sstep(0,.8,k); cc=np.array([c[0]-.13*k*k-.05*k,c[1]+.05*k*k,c[2]+.235*k-.05*k*k]); Q=cc+(Q-c)*[1,1,1]*max(.05,(1-k**1.7)*.98)*np.array([1,1,.55])
    P[:,j]=np.stack([np.interp(th,np.r_[an,2*np.pi],np.r_[Q[:,i],Q[0,i]]) for i in range(3)],-1)
m=Mesh2(); i=m.add('C',UV,P,flip=True); m.seam(i[1],i[0],i[-1],i[-2]); k=np.arange(1,nU//2); m.weld(i[k,-1],i[nU-k,-1]); m.build(); print('verts',m.n,'quads',len(m.q))
E=m.edges(stretch=4e-8,shear=8e-7,bend=9e-6,seam_bend=9e-6,far=(3,1.2e-5)); x0=m.x0.copy()
for _ in range(20): D,n=sdf(x0); x0+=n*np.minimum(np.maximum(.0045-D,0),.02)[:,None]
s=Sim(x0,E,sdf,thick=.0045); s.rex=.034; s.pr=.0075; s.mu=.5; pin=np.unique(m.vid[i[:,:2*r+1]]); s.pin(pin,x0[pin],.5); s.wind[:]=[-1.8,.55,0]
s.run(.4,k0=0,k1=1,damp=.985,grav=6.); print('ramp',s.strain(),round(time.time()-t0,1)); s.run(1.0,damp=.992); s.wind[:]=[-.3,.1,0]; s.run(1.0,damp=.988); s.run(.3,damp=.95); x=s.x
print(s.strain(),'speed',np.abs(s.v).max().round(3),'min dist',sdf(x)[0].min().round(4),'low point',x[x[:,2].argmin()].round(3),'tip',x[m.vid[i[nU//2,-1]]].round(3),round(time.time()-t0,1)); save_hi(A+'/wip/hi_cap.npz',m,x,r)
