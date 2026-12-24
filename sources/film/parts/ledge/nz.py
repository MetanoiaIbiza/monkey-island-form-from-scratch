# noise tools for the preparation scripts (numpy, repeatable)
import numpy as np
def _h(i,j,s):
    i=i.astype(np.int64); j=j.astype(np.int64); n=(i*374761393+j*668265263+s*1274126177)&0xffffffff; n=((n^(n>>13))*1274126177)&0xffffffff; n=((n^(n>>16))*2246822519)&0xffffffff; return (n^(n>>15))&0xffffffff
def rnd(i,j,s): return (_h(i,j,s)/4294967296.).astype(np.float32)
def perlin(x,y,s=0):
    xi=np.floor(x); yi=np.floor(y); xf=(x-xi).astype(np.float32); yf=(y-yi).astype(np.float32); u=xf*xf*xf*(xf*(xf*6-15)+10); v=yf*yf*yf*(yf*(yf*6-15)+10); r=0
    for a in (0,1):
        for b in (0,1):
            t=rnd(xi+a,yi+b,s)*6.2831853; g=np.cos(t)*(xf-a)+np.sin(t)*(yf-b); r=r+g*(u if a else 1-u)*(v if b else 1-v)
    return r*1.45
def fbm(x,y,size,octv=4,s=0,gain=.5,ridge=False):
    r=0; a=1.; n=0; f=1./size
    for k in range(octv):
        p=perlin(x*f+17.3*k,y*f-9.1*k,s+k*31); p=1-2*np.abs(p) if ridge else p; r=r+a*p; n+=a; a*=gain; f*=2.03
    return r/n
def sm(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def cells(x,y,s=0,jit=.86):
    """irregular cells: distance to the middle, distance to the border, cell number (i,j), middle of the cell"""
    xi=np.floor(x); yi=np.floor(y); d=np.full(x.shape,1e9,np.float32); ci=np.zeros(x.shape,np.int32); cj=ci.copy(); px=np.zeros(x.shape,np.float32); py=px.copy()
    for a in (-1,0,1):
        for b in (-1,0,1):
            i=xi+a; j=yi+b; qx=(a+.5+(rnd(i,j,s)-.5)*jit+(xi-x)).astype(np.float32); qy=(b+.5+(rnd(i,j,s+7)-.5)*jit+(yi-y)).astype(np.float32); e=qx*qx+qy*qy; m=e<d; d=np.where(m,e,d); ci=np.where(m,i,ci).astype(np.int32); cj=np.where(m,j,cj).astype(np.int32); px=np.where(m,qx,px); py=np.where(m,qy,py)
    bd=np.full(x.shape,1e9,np.float32)
    for a in (-2,-1,0,1,2):
        for b in (-2,-1,0,1,2):
            i=ci+a; j=cj+b
            if a==0 and b==0: continue
            qx=(i+.5+(rnd(i,j,s)-.5)*jit-x).astype(np.float32); qy=(j+.5+(rnd(i,j,s+7)-.5)*jit-y).astype(np.float32); ex=qx-px; ey=qy-py; l=np.sqrt(ex*ex+ey*ey)+1e-6; bd=np.minimum(bd,((px+qx)*.5*ex+(py+qy)*.5*ey)/l)
    return np.sqrt(d),bd,ci,cj,px+x,py+y
