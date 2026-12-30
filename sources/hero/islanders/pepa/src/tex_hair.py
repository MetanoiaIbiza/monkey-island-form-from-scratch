# tex_hair.py : one picture (1024 x 512, colour + mask) for hair, brows and lashes -> tex/hair.png. strands run upwards (root = bottom). regions in pixels are listed in hairuv.py
# dark brown hair, warmer and lighter where the sun has bleached it, with single thin grey hairs. alpha is never below 16 and carries the hair colour, so no light or dark fringe can appear
import sys; sys.dont_write_bytecode=True
import numpy as np, cv2; from paths import A; from hairuv import REG,W,H
Q=3; rng=np.random.default_rng(12); ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); C=np.zeros((H*Q,W*Q,3),'f4'); AL=np.zeros((H*Q,W*Q),'f4')
DK,MD,LT,GR=(np.array(c,'f4') for c in ((49,35,28),(79,57,44),(114,84,63),(166,154,140)))
def noise1(n,k,seed):      # smooth periodic noise over n points, k waves
    r=np.random.default_rng(seed); f=np.zeros(n//2+1,complex); m=min(k*3,n//2); f[1:m]=(r.normal(size=m-1)+1j*r.normal(size=m-1))*np.exp(-(np.arange(1,m)/k)**2); w=np.fft.irfft(f,n); return w/max(w.std(),1e-6)
def strands(reg,n,wd,L=(1.2,1.4),st=(-.3,-.1),solid=False,wav=.02,frizz=.0,conv=None,tip=.75,bright=1.,grey=.03,fan=0.,cl=0,root=None,over=1.,seed=0,gl=1.,gc=()):
    """n hairs in region reg=(x0,y0,x1,y1 px, y down): wd width px, L length and st start as part of the height, conv = where the tips gather (0..1), fan = how much the tips spread, grey = share of grey hairs everywhere, gc = bundles of grey (place, width, share): hair turns grey in soft streaks, not evenly"""
    r=np.random.default_rng(100+seed); x0,y0,x1,y1=[int(v*Q) for v in reg]; w,h=x1-x0,y1-y0; v=1-(np.arange(h)+.5)/h; rgb=C[y0:y1,x0:x1]; al=AL[y0:y1,x0:x1]; tone=noise1(w,7,seed+5)*.5+noise1(w,18,seed+6)*.5
    if solid: rgb[:]=(DK*.92)[None,None]; al[:]=1; 
    ct=(np.arange(cl)+.5+r.uniform(-.3,.3,cl))/cl if cl else None
    for i in range(int(n*over)):
        q=(i+r.uniform(0,1))/(n*over) if not solid else r.uniform(-.02,1.02); u0=.5+(q-.5)*(1 if solid else .92); s0=r.uniform(*st); ln=r.uniform(*L); t=np.clip((v-s0)/ln,0,1); ok=(v>=s0)&(v<=s0+ln)
        if ct is not None: c=ct[np.argmin(np.abs(ct-u0+r.normal(0,.5/cl)))]; u1=c+(u0-c)*.35+r.normal(0,.02)
        else: u1=u0
        if conv is not None: u1=conv+(u1-conv)*(1-abs(fan)) if fan<0 else conv+(u0-conv)*(1+fan)
        x=u0+(u1-u0)*ss(0,1,t)+wav*np.sin(v*r.uniform(4,10)+r.uniform(0,6.3))*(.3+.7*t)+frizz*np.interp(v,np.linspace(0,1,14),r.normal(0,1,14))
        g=r.random(); k=np.clip(.42+.20*tone[int(np.clip(u0,0,.999)*w)]+r.normal(0,.17),0,1); col=DK+(MD-DK)*min(1,k*2) if k<.5 else MD+(LT-MD)*(k*2-1); isg=r.random()<grey+sum(p_*np.exp(-((u0-c_)/w_)**2) for c_,w_,p_ in gc)
        cg=GR*gl*r.uniform(.62,.95) if isg else None; gp,gk=r.uniform(0,6.3),r.uniform(.25,.7)
        rad=wd*Q/2*r.uniform(.7,1.25)*(.58 if isg else 1)*(1-.75*ss(tip,1.,t))*np.interp(t,[0,root or .10],[.35 if root else .12,1]); y=np.flatnonzero(ok); 
        if not len(y): continue
        hw=int(np.ceil(rad.max()))+1; off=np.arange(-hw,hw+1); cx=x[y]*w; px=np.round(cx).astype(int)[:,None]+off[None]; d=np.abs(px-cx[:,None])/np.maximum(rad[y],.55)[:,None]; px_=px%w if solid else px; m=(d<1)&(px_>=0)&(px_<w); sh=(1.08-.36*d**2)*bright*(.90+.16*np.sin(v[y]*3+i))[:,None]; yy=np.repeat(y[:,None],len(off),1); cl_=np.repeat(col[None],len(y),0) if not isg else col[None]+(cg-col)[None]*(.52+.39*ss(-.9,.9,np.sin(v[y]*np.pi*gk+gp)))[:,None]; rgb[yy[m],px_[m]]=(cl_[:,None]*sh[...,None])[m]; al[yy[m],px_[m]]=1
    return rgb,al
R=REG; GC=((.33,.11,.60),(.79,.09,.52),(.58,.045,.33))
strands(R['cap'],1500,2.3,(.5,1.3),(-.5,.7),solid=True,wav=.008,grey=.022,gc=GC,seed=1); strands(R['cap'],260,1.7,(.45,1.1),(-.3,.6),solid=False,wav=.022,grey=.02,gc=GC,seed=2,bright=1.05)
def roots(reg,h0,n,wd,seed):
    """the lowest part of a closed area (h0 of its height): only single hairs that start one after the other, closed again at h0"""
    r=np.random.default_rng(seed); x0,y0,x1,y1=[int(v*Q) for v in reg]; w,h=x1-x0,y1-y0; al=AL[y0:y1,x0:x1]; v=1-(np.arange(h)+.5)/h; low=np.flatnonzero(v<h0*1.02); al[low]=0
    for i in range(n):
        u0=(i+r.uniform(0,1))/n; s0=h0*(1-r.uniform(0,1)**.55)*.93 if i%5 else h0*r.uniform(0,.25); y=low[v[low]>s0]; t=(v[y]-s0)/h0; rad=np.maximum(wd*Q/2*r.uniform(.75,1.3)*np.clip(.22+t*1.7,0,1.9),.5); cx=(u0+.010*np.sin(v[y]*60+r.uniform(0,6.3))*r.uniform(-1,1)*(1-t))*w; hw=int(np.ceil(rad.max()))+1; off=np.arange(-hw,hw+1); px=np.round(cx).astype(int)[:,None]+off[None]; m=np.abs(px-cx[:,None])<rad[:,None]; al[np.repeat(y[:,None],len(off),1)[m],(px%w)[m]]=1
roots(R['cap'],.105,330,1.3,7)
strands(R['coil'],620,2.3,(.6,1.4),(-.6,.6),solid=True,wav=.012,grey=.02,gc=((.28,.07,.42),(.74,.05,.30)),seed=3,bright=1.04)
for i,k in enumerate(('s0','s1','s2')): strands(R[k],(34,30,26)[i],2.5,(.55,1.0),(.0,.22),wav=.018,cl=(4,3,4)[i],grey=.03,gc=(((.72,.09,.40),),((.30,.13,.70),),())[i],tip=.55,root=.30,seed=10+i,bright=1.05,over=1.5,gl=.90)
strands(R['g0'],26,2.2,(.6,1.0),(.0,.2),wav=.02,cl=3,grey=.54,tip=.5,root=.3,seed=16,bright=1.0,over=1.3)
for i,k in enumerate(('w0','w1')): strands(R[k],(12,9)[i],2.2,(.6,.95),(.0,.12),wav=.05,cl=2,grey=.12,tip=.5,seed=20+i,bright=1.06)
for i,k in enumerate(('c0','c1')): strands(R[k],(30,24)[i],2.4,(.80,1.0),(-.05,.05),wav=.02,cl=(3,2)[i],grey=.07,tip=.68,seed=24+i,bright=1.4,over=1.9)
for i,k in enumerate(('h0','h1','h2','h3')): strands(R[k],(23,20,17,20)[i],1.95,(.45,.90),(.0,.30),wav=.045,frizz=.008,grey=(.03,.05,.02,.20)[i],tip=.30,root=.40,seed=30+i,conv=.5,fan=(-.10,.30,.15,.0)[i],bright=1.05,gl=.66)
for i,k in enumerate(('b0','b1','b2')): strands(R[k],(12,11,9)[i],2.8,(.55,.98),(.0,.14),wav=.02,grey=(.05,.12,.0)[i],tip=.45,root=.2,seed=40+i,conv=(.5,.42,.6)[i],fan=-.35,bright=.80)
x0,y0,x1,y1=[int(v*Q) for v in R['dark']]; C[y0:y1,x0:x1]=(27,18,15); AL[y0:y1,x0:x1]=1
dn=lambda q:q.reshape(H,Q,W,Q,-1).mean((1,3)); a=AL[...,None]; A_=dn(a); K=dn(C*a)/np.maximum(A_,1e-3); m=A_[...,0]>.03
# carry the hair colour far under the mask: nothing but hair colour is ever sampled at an edge
from scipy.ndimage import distance_transform_edt as edt
for name,(x0,y0,x1,y1) in R.items():
    k=K[y0:y1,x0:x1]; mm=m[y0:y1,x0:x1]
    if mm.any() and not mm.all(): d,i=edt(~mm,return_indices=True); f=k[i[0],i[1]]; md=np.median(k[mm],0); w=np.clip(1-(d-1.2)/2.5,0,1)[...,None]*.7; k[~mm]=(w*f+(1-w)*md)[~mm]
K[~m&(K.sum(2)==0)]=DK; A_=np.clip(A_[...,0]*1.12,0,1)
out=np.dstack([np.clip(K,0,255)[...,::-1],np.maximum(A_*255,17)]); cv2.imwrite(A+'/tex/hair.png',out.round().astype('u1')); print('hair picture',{k:round(float(A_[y0:y1,x0:x1].mean()),2) for k,(x0,y0,x1,y1) in R.items()})
