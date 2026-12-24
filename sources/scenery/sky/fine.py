# Towers at twice the resolution: the small cells of the cloud model are too coarse for the big towers on a phone, so fine bulges are worked in here:
# they fray the outline and catch the light from the left or from the right. Result: 4 pictures of 512 x 512 with two rows each, 4080 x 256 pixels around the horizon
import numpy as np, sys, time
from PIL import Image
from pack import blur,spread,tidy,save
W,H=4080,256; t0=time.time()
def up(a): p=np.concatenate([a[:,-8:],a,a[:,:8]],1); w=a.shape[1]; k=W/w; im=np.asarray(Image.fromarray(p.astype(np.float32)).resize((round(p.shape[1]*k),H),Image.BICUBIC)); o=round(8*k); return im[:,o:o+W]
def bumps(cell,seed):       # height of round bulges, tiles around the horizon
    nx=round(W/cell); ny=int(np.ceil(H/cell))+2; r=np.random.default_rng(seed); px=r.random((ny+1,nx)); py=r.random((ny+1,nx)); hh=r.uniform(.75,1.,(ny+1,nx)); x=(np.arange(W)+.5)/W*nx; y=(np.arange(H)+.5)/cell+1; X,Y=np.meshgrid(x,y); i=np.floor(X).astype(int); j=np.floor(Y).astype(int); m=np.full((H,W),9.)
    for a in(-1,0,1):
        for b in(-1,0,1):
            J=np.clip(j+b,0,ny); I=(i+a)%nx; d=((i+a+.15+.7*px[J,I]-X)**2+(j+b+.15+.7*py[J,I]-Y)**2)/hh[J,I]**2; m=np.minimum(m,d)
    return np.sqrt(np.clip(1-m,0,1))
def at(a,x,y):
    i=np.floor(x).astype(int); j=np.floor(y).astype(int); f=x-i; g=y-j; Y=lambda k:np.clip(k,0,H-1); return (a[Y(j),i%W]*(1-f)+a[Y(j),(i+1)%W]*f)*(1-g)+(a[Y(j+1),i%W]*(1-f)+a[Y(j+1),(i+1)%W]*f)*g
def grad(a): gx=(np.roll(a,-1,1)-np.roll(a,1,1))*.5; gy=np.zeros_like(a); gy[1:-1]=(a[2:]-a[:-2])*.5; return gx,gy
def fine(raw,crumbs,holes,gain=1.12,td=.30,relief=1.,fray=1.,seed=5,size=1.,dark=.32,swell=1.):
    o=np.load(raw)['out']; L,R,T,tau=[a.T for a in o]; al=1-np.exp(-tau); n=np.maximum(al,1e-3); l=spread(np.clip(L/n*gain,0,1),al); r=spread(np.clip(R/n*gain,0,1),al); d0=1-np.exp(-td*tau); d=tidy(d0,crumbs,holes)
    f=np.clip(blur(np.clip((d-d0)*6,0,1),1.5)*1.6,0,1); solid=np.clip(d0*3-.6,0,1)+1e-3; l,r=[v*(1-f)+f*blur(v*solid,4)/blur(solid,4) for v in(l,r)]      # filled holes take the light of their surroundings
    l,d,r=np.clip(up(l),0,1),np.clip(up(d),0,1),np.clip(up(r),0,1); X,Y=np.meshgrid(np.arange(W,dtype=float),np.arange(H,dtype=float))
    a=bumps(30*size,seed); b=bumps(14*size,seed+1); c=bumps(7*size,seed+2); gx,gy=grad(blur(a,3)); x1=X-gx*26*swell; y1=Y-gy*26*swell; gx,gy=grad(blur(b,1.5)); x1-=gx*9*swell; y1-=gy*9*swell     # the big shapes swell along the bulges
    l,d,r=[at(v,x1,y1) for v in(l,d,r)]; B=.5*a+.32*b+.18*c; gx,gy=grad((blur(a,1.6)*.5*30+blur(b,1.)*.32*14*1.2+blur(c,.7)*.18*7*1.5)*size); gx=np.tanh(gx*.55); gy=np.tanh(gy*.55)
    edge=np.clip(1-np.abs(d-.3)/.35,0,1); d=np.clip(d+(B-.60)*.62*fray*edge*np.clip(d*8,0,1),0,1)
    ao=1-dark*(1-B)*1.35; l=l*ao*(1+relief*(.50*gx-.22*gy)); r=r*ao*(1+relief*(-.50*gx-.22*gy)); return np.clip(l,0,1),d,np.clip(r,0,1)
def pictures(name,rows,im,q):   # rows of 510 pixels (and one more at both ends) in pictures of 512 x 512
    im=np.concatenate([im[:,-1:],im,im[:,:1]],1); n=W//510//rows
    for t in range(n): save(f'gx_sky_{name}{t+1 if n>1 else ""}.webp',np.concatenate([im[:,k*510:k*510+512] for k in range(rows*t,rows*t+rows)],0),q)
if __name__=='__main__':
    if 'tower' in sys.argv: l,d,r=fine('tower_raw.npz',430,600,relief=1.6,dark=.6,size=1.5,swell=1.3); im=np.stack([np.sqrt(l),d,np.sqrt(r)],-1); np.save('fine_tower.npy',im.astype(np.float32)); pictures('tower',2,im,86)
    if 'fair' in sys.argv: W,H=2040,128; l,d,r=fine('fair_raw.npz',430,300,relief=1.5,dark=.5,size=.5,swell=.8,fray=.8,seed=11); im=np.stack([np.sqrt(l),d,np.sqrt(r)],-1); np.save('fine_fair.npy',im.astype(np.float32)); pictures('fair',4,im,88)
