# Big towers for storm and the time after the rain: once around the horizon, 2048 x 128 pixels = 360 x 22.5 degrees
import numpy as np, time
from vox import *
t0=time.time()
def tower(L,x,w,h,anvil=0.,lean=0.,seed=0):
    r=np.random.default_rng(seed); Z=L.Z; zc=Z/2
    # wide foot, several shafts that climb to different heights
    L.heap(x,w,h*.42,z=zc,puff=1.1)
    for k in range(int(3+w/34)):
        u=r.uniform(-.55,.55); H=h*(1-abs(u)*1.0)*r.uniform(.72,1.02); r0=np.clip(w*.13,8,19)*r.uniform(.8,1.15); n=int(np.ceil(H/(r0*.62))); z0=np.clip(zc+r.normal()*Z*.13,18,Z-18); cx=x+u*w*.75
        for i in range(n):
            f=i/(n-1); q=r0*(1.12-.38*f+.10*np.sin(f*9+k))*r.uniform(.86,1.12); s=(cx+lean*f*H+r.uniform(-.3,.3)*r0,L.base+r0*.3+f*max(0,H-r0*.3-q),np.clip(z0+r.uniform(-.3,.3)*r0,12,Z-12)); L.ball(*s,q); L.kids(*s,q,14,.28,.54,1)
    if anvil:   # flat top that the high wind pulls out to one side
        y=L.base+h*.97; W=abs(anvil); s=np.sign(anvil)
        for i in range(int(W*1.5)): f=r.uniform(0,1)**1.25; q=(8.5*(1-f)**.7+2.2)*r.uniform(.7,1.2); L.ball(x+lean*h+s*f*W+r.normal()*w*.10,min(Y-q*.8-1,y+r.normal()*2.2+f*3),zc+r.normal()*Z*.16*(1.1-f*.5),q)
        for i in range(int(W*.6)): f=r.uniform(0,.35); q=5*r.uniform(.6,1.1); L.ball(x+lean*h-s*f*W+r.normal()*w*.08,min(Y-q-1,y+r.normal()*2),zc+r.normal()*Z*.12,q)
back=Layer(7,Z=72,base=9.); r=np.random.default_rng(70); x=20
while x<X-60: w=r.uniform(90,210); h=r.uniform(20,46); back.heap(x,w,h,peak=r.uniform(-.3,.3)); x+=w*r.uniform(.55,1.0)
back=back.bake(sig=.17,tilt=.04); print('back',round(time.time()-t0,1))
L=Layer(9,Z=100,base=13.)
for (x,w,h,le,s) in [(120,200,108,.05,1),(330,80,46,.1,12),(480,150,70,.08,2),(700,270,112,-.03,3),(985,130,60,.05,4),(1190,230,98,.06,5),(1400,90,52,-.08,16),(1510,150,82,-.05,6),(1770,280,110,.03,7),(1975,90,54,.04,8)]: tower(L,x,w,h,0,le,s)
o=over(L.bake(sig=.12,tilt=.10,rough=.14,soft=.32),back); np.savez_compressed('tower_raw.npz',out=o); print('all',round(time.time()-t0,1))
