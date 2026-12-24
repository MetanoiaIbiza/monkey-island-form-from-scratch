# Fair weather heaps in perspective: small and low far away, bigger and higher up close by. 2048 x 128 around half the horizon
import numpy as np, time
from vox import *
t0=time.time()
def row(seed,base,Z,ws,hs,gap,puff=1.,lean=0.):
    L=Layer(seed,Z=Z,base=base); r=np.random.default_rng(seed+100); x=r.uniform(0,60)
    while x<X-ws[0]*.7:
        w=r.uniform(*ws)*(1.35 if r.uniform()<.2 else 1); h=min(w*r.uniform(.34,.62),r.uniform(*hs)*(1.3 if r.uniform()<.25 else 1)); L.heap(x,w,h,puff=puff,lean=lean+r.normal()*.08,peak=r.uniform(-.35,.35))
        if r.uniform()<.7: k=r.choice([-1,1]); L.heap(x+k*w*r.uniform(.62,.95),w*r.uniform(.12,.3),h*r.uniform(.16,.4))      # a small one beside it
        x+=w*.5+r.uniform(*gap)
    return L
def banks(seed,base,Z,ws,hs,gap,dens,rmax,**k):      # long low banks that melt into each other
    L=Layer(seed,Z=Z,base=base); r=np.random.default_rng(seed+200); x=r.uniform(0,80)
    while x<X-ws[0]*.7: w=r.uniform(*ws); h=r.uniform(*hs); L.heap(x,w,h,dens=dens,rmax=rmax,peak=r.uniform(-.5,.5)); L.heap(x+r.uniform(-.3,.3)*w,w*.3,h*1.7,dens=dens,rmax=rmax*1.2); x+=w*.5+r.uniform(*gap)
    return L.bake(**k)
mid=banks(2,12.,60,(70,210),(9,24),(40,170),1.8,9.,sig=.19,tilt=.05,rough=.17,wisp=.15,soft=.36); print('mid',round(time.time()-t0,1))
near=row(5,31.,88,(100,230),(34,68),(120,300),lean=.05).bake(sig=.15,tilt=.13,rough=.17,wisp=.16); print('near',round(time.time()-t0,1))
np.savez_compressed('fair_raw.npz',out=over(near,mid))
