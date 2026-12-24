# Tiles of the high clouds, seen from below. v runs with the wind, u across; the sun shines along the tile (direction from core.js in tile coordinates).
import numpy as np, sys
from PIL import Image
S=512
def smooth(a,b,x): k=np.clip((x-a)/(b-a),0,1); return k*k*(3-2*k)
fu=np.fft.fftfreq(S)*S; FU,FV=np.meshgrid(fu,fu); K=np.hypot(FU,FV); ANG=np.arctan2(FU,FV)      # rows = v, columns = u
def field(spec,seed):
    r=np.random.default_rng(seed); w=np.fft.fft2(r.normal(size=(S,S))); a=np.real(np.fft.ifft2(w*spec)); a-=a.mean(); return a/a.std()
def ring(k0,width,spread=None,seed=1,turn=0.):     # waves of one length; spread: how far their direction may differ from the wind
    s=np.exp(-((K-k0)/width)**2)
    if spread: d=np.angle(np.exp(2j*(ANG-turn)))/2; s=s*np.exp(-(d/spread)**2)
    return field(s,seed)
def power(p,lo,hi,seed): s=np.where((K>=lo)&(K<=hi),1/np.maximum(K,1)**p,0); return field(s,seed)
def bil(a,u,v): i=np.floor(u).astype(int); j=np.floor(v).astype(int); f=u-i; g=v-j; return (a[j%S,i%S]*(1-f)+a[j%S,(i+1)%S]*f)*(1-g)+(a[(j+1)%S,i%S]*(1-f)+a[(j+1)%S,(i+1)%S]*f)*g
SUN=(-.276,-.9615)                                 # where the sun stands, tile coordinates (u, v)
def light(thick,bottom,H,sig,low=.12):
    # thick, bottom: heights in pixels. A slab of H layers, light travels away from the sun and sinks or rises a little
    y=np.arange(H)[:,None,None]; c=bottom+thick/2; d=smooth(0,1.4,thick/2+.7-np.abs(y-c))*smooth(0,2.,thick); d=d.astype(np.float32)*sig
    A=np.zeros((H,S)); out=np.zeros((S,S)); up=np.zeros((S,S)); U=np.arange(S); du=-SUN[0]/-SUN[1]
    def sh(a): u=(U-du)%S; i=np.floor(u).astype(int); f=u-i; return a[:,i]*(1-f)+a[:,(i+1)%S]*f
    def rise(a): b=np.zeros_like(a); b[1:]=a[:-1]*low; b+=a*(1-low); return b
    for p in (0,1):
        for v in range(S):
            q=d[:,v,:]; l=.6*np.exp(-(A+q*.5))+.28*np.exp(-(A+q*.5)*.35)+.12*np.exp(-(A+q*.5)*.1)
            if p: T=np.exp(-(np.cumsum(q,0)-q*.5)); out[v]=(T*(1-np.exp(-q))*l).sum(0)
            A=rise(sh(A+q))
    tau=d.sum(0); return out/np.maximum(1-np.exp(-tau),1e-3),tau
def fill(l,al,n=5):                                # carries the light out into the empty sky, so soft edges do not get dark
    g=np.exp(-(K/60)**2); f=lambda a: np.real(np.fft.ifft2(np.fft.fft2(a)*g)); w=np.clip(al,0,1)**2+1e-3; b=f(l*w)/np.maximum(f(w),1e-3); k=smooth(.02,.3,al); return l*k+np.clip(b,0,1)*(1-k)
def fibres(seed,L=150,bend=.5,flow=None):                    # silk threads: noise smeared along a gently bent flow
    r=np.random.default_rng(seed); n=(r.uniform(size=(S,S))>.86).astype(float); n=np.real(np.fft.ifft2(np.fft.fft2(n)*np.exp(-(K/150)**2))); w=power(1.6,1,5,flow or seed+1); ang=bend*w*.55; dx=np.sin(ang); dy=np.cos(ang)
    u,v=np.meshgrid(np.arange(S,dtype=float),np.arange(S,dtype=float)); out=np.zeros((S,S)); W=0
    for t in range(L): k=np.exp(-(t/L)**2*2.2)*(1-np.exp(-t/6)); out+=k*bil(n,u,v); W+=k; ax=bil(dx,u,v); ay=bil(dy,u,v); u=u+ax; v=v+ay
    out/=W; out-=out.mean(); return out/out.std()
def pic(name,a): Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).save(name)
