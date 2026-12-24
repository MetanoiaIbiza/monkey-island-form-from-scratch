# Torn clouds in rows along the wind, seen from below: lumps of different size, lit from the low sun. One tile, 512 x 512
from slab import *
def lumps(n,seed):      # inverted cell noise, tileable: round puffs
    r=np.random.default_rng(seed); p=r.uniform(size=(n,n,2)); g=(np.arange(S)+.5)/S*n; i=np.floor(g).astype(int); m=np.full((S,S),9.)
    for a in (-1,0,1):
        for b in (-1,0,1): q=p[np.ix_((i+a)%n,(i+b)%n)]; m=np.minimum(m,((i+a)[:,None]+q[...,0]-g[:,None])**2+((i+b)[None,:]+q[...,1]-g[None,:])**2)
    m=1-np.minimum(1,np.sqrt(m)); return (m-m.mean())/m.std()
rows=ring(4.2,1.5,.34,61,np.pi/2); mid=ring(9,4,None,62); big=power(1.5,1,4,65); fine=power(1.0,24,130,64); l1=lumps(19,1); l2=lumps(41,2); l3=lumps(83,3)
m=rows*.72+mid*.42+big*.34-.42; body=smooth(-.35,1.9,m+l1*.26+l2*.16+l3*.08+fine*.07)      # how thick the cloud is
thick=body**.72*46; bottom=30-body*13-l1*1.6-l2*1.3; H=64
l,tau=light(thick,bottom,H,.115,.10); al=1-np.exp(-tau*.62); L=fill(np.clip(l*1.15,0,1),al)
d=1-np.exp(-tau*.34)
np.savez_compressed('torn_raw.npz',l=L,d=d); print(L.min(),L.max(),al.mean(),d.mean())
bg=np.array([.36,.45,.72]); lit=np.array([1.,.87,.74]); sh=np.array([.50,.53,.70]); a=smooth(.10,.42,d+fine*.02); v=(sh+(lit-sh)*np.clip(L*1.2-.1,0,1)[...,None])*a[...,None]+bg*(1-a[...,None]); pic('torn_see.png',np.concatenate([v,np.repeat(d[...,None],3,2)],1)**.8)
v=fibres(71,150,.30)*.8+fibres(75,60,.45)*.4; env=power(1.6,1,5,76); veil=smooth(-.2,3.0,v*.6+env*1.1+power(1.1,3,14,77)*.5-.1); np.savez_compressed('torn_raw.npz',l=L,d=d,v=veil); print('veil',veil.mean(),veil.max())
