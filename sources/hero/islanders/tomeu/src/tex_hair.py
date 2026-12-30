# tex_hair.py : one picture (1024 x 512, colour + mask) for beard, moustache, hair, brows and lashes. root = bottom, tip = top. The game sees it from 60 cm to 2 m, that is at a quarter to a tenth of its size:
# so every column is built from a few locks of 15 to 30 px with a light ridge, dark seams and pointed ends, which stay visible in the small copies of the picture; single hairs lie on top of that for very close looks.
# 8 columns of 128 px: 0 full lock light, 1 full lock middle, 2 full lock shaded, 3 loose lock, 4 thin wisp, 5 closed inner volume, 6 brow hairs, 7 left half: finer brow hairs, right half: lashes
import sys; sys.dont_write_bytecode=True
import numpy as np, cv2; from paths import A
W,H,Q=128,512,3; rng=np.random.default_rng(21); ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); h_=H*Q; v=(1-(np.arange(h_)+.5)/h_)[:,None]
ROOT,MID,TIP=(np.array(c,'f4') for c in ((150,139,123),(196,187,173),(226,220,209))); GREY,YEL=np.array((.945,.965,.98),'f4'),np.array((1.025,1.,.945),'f4')
def tone(t): t=np.asarray(t,'f4')[...,None]; a,b=ss(0,.42,t),ss(.35,1.,t); return (ROOT*(1-a)+MID*a)*(1-b)+TIP*b
def smooth(n,k): r=rng.normal(0,1,n+6); x=np.linspace(2,n+3,k); i=x.astype(int); f=x-i; f=f*f*(3-2*f); return r[i]*(1-f)+r[i+1]*f
def lock(c,x0,x1,w,L,br,v0=0.,wave=.6,pt=1.5,keep=.55,ribs=5,fine=13,rib=.12,fn=.07,ridge=.30,blunt=0.,rt=.16,t0=0.):
    """one lock: from x0 at the root to x1 at the tip (px), w half width (px), L length 0..1, keep: up to here it has its full width, br brightness. hairs run together towards its point"""
    rgb,al,wd=c; t=np.clip((v-v0)/(L-v0),0,1.0001); ph=rng.uniform(0,6.28); xc=x0+(x1-x0)*ss(0,1,t)**.9+wave*w*(np.sin(t*4.2+ph)-np.sin(ph))*t**.7; hw=w*(blunt+(1-blunt)*(1-np.clip((t-keep)/(1-keep),0,1)**pt))*(.82+.18*ss(0,.3,t))*(np.clip(t/rt,0,1)**.6 if rt else 1.); hw=np.maximum(hw,.0); xx=(np.arange(wd*Q)+.5)[None]/Q; q=(xx-xc)/np.maximum(hw,.35); ins=(np.abs(q)<1)&(v<L)&(v>=v0)
    k=np.clip((q*.5+.5)*255,0,255).astype(int); R=smooth(ribs,256)*rib; F=smooth(fine,256)*fn; tint=GREY if rng.random()<.28 else (YEL if rng.random()<.22 else np.ones(3,'f4')); s=br*(1.0+ridge*.33-ridge*np.abs(q)**2.2)*(1+R[k]+F[k])*(1-.16*ss(.80,1.,np.abs(q))); col=tone(np.broadcast_to(t0+(1-t0)*v/max(L,.6)*.98,k.shape))*s[...,None]*tint; rgb[ins]=col[ins]; al[ins]=1
def new(wd): return np.full((h_,wd*Q,3),np.nan,'f4'),np.zeros((h_,wd*Q),'f4'),wd
def hair_(c,x0,x1,w,L,br,v0=0.,wave=2.): lock(c,x0,x1,w,L,br,v0,wave,1.2,.25,2,3,.04,.02,.22)
def full(br,n=6,L=(.74,1.),side=1.):
    """a closed lock that falls apart into n pointed ones in its lower half"""
    c=new(W); xs=(np.arange(n)+.5)/n*104+12
    for x in xs[rng.permutation(n)]+rng.uniform(-3,3,n): lock(c,np.clip(x,16,112),np.clip(64+(x-64)*.88,20,108),104/n*.86,rng.uniform(.50,.66),br*rng.uniform(.66,.76),v0=rng.uniform(0,.05),wave=.25,keep=.70)          # shaded hair behind
    o=rng.permutation(n); l=np.linspace(*L,n)[rng.permutation(n)]; e=1-np.abs(xs/64-1)
    for i in o: lock(c,xs[i]+rng.uniform(-2,2),64+(xs[i]-64)*rng.uniform(.72,.92)+rng.uniform(-3,3),104/n*rng.uniform(.52,.66),l[i]*(.84+.16*min(1,e[i]*2.5)),br*rng.uniform(.84,1.07),v0=rng.uniform(.0,.20),wave=.42,keep=rng.uniform(.36,.50),pt=rng.uniform(1.0,1.5))
    for i in range(5): x=rng.uniform(16,112); hair_(c,x,64+(x-64)*rng.uniform(.6,1.0)+rng.uniform(-9,9),rng.uniform(1.8,3.2),rng.uniform(.62,.97),br*rng.uniform(.98,1.12),v0=rng.uniform(0,.2))
    return c
def loose(br,n=4,x=(20,108),w=(9.5,12.5),L=(.66,1.),stray=4):
    c=new(W); xs=np.linspace(*x,n); l=np.linspace(*L,n)[rng.permutation(n)]
    for i in rng.permutation(n): lock(c,xs[i]+rng.uniform(-3,3),64+(xs[i]-64)*rng.uniform(.6,1.05)+rng.uniform(-7,7),rng.uniform(*w),l[i],br*rng.uniform(.88,1.07),v0=rng.uniform(0,.10),wave=.7,keep=rng.uniform(.25,.42),pt=1.15)
    for i in range(stray): q=rng.uniform(*x); hair_(c,q,q+rng.uniform(-14,14),rng.uniform(2.,3.4),rng.uniform(.6,.98),br*rng.uniform(.98,1.1),v0=rng.uniform(0,.15))
    return c
def core():
    c=new(W); c[0][:]=tone(np.broadcast_to(v*.6,c[1].shape))*.52; c[1][:]=1
    for i in range(26): x=rng.uniform(-6,134); lock(c,x,x+rng.uniform(-10,10),rng.uniform(7,13),1.4,.80*rng.uniform(.80,1.08),wave=.4,keep=1.,ridge=.26,rt=0)
    return c
def brow(wd,hairs,br,wv):
    """few thick hairs with a long point: in the game each of them is one or two points of the picture wide"""
    c=new(wd)
    for x0,x1,w,L in hairs: lock(c,x0,x1,w,L,br*rng.uniform(.93,1.06),wave=wv,keep=.22,pt=1.05,rt=.05,ribs=3,fine=9,rib=.13,fn=.12,ridge=.24,t0=.34)
    return c
def lash():
    """lashes only fill the lowest eighth of their half column: the strip is short, so the game takes a coarse level of the picture there, and with a tall picture the light hair of the neighbours would run in"""
    c=new(64)
    for i,x in enumerate(np.linspace(2,62,10)): lock(c,x+rng.uniform(-1,1),x+rng.uniform(-5,5),rng.uniform(2.3,3.0),rng.uniform(.075,.122),.30*rng.uniform(.9,1.1),wave=.2,keep=.15,pt=1.2,rt=0,ribs=2,fine=3,rib=.05,fn=.03,ridge=.2)
    return c
def pair(a,b): return np.concatenate([a[0],b[0]],1),np.concatenate([a[1],b[1]],1),a[2]+b[2]
cols=[full(1.03),full(.98,7),full(.90,6),loose(1.02),loose(1.05,3,(30,98),(6.0,8.5),(.6,1.),3),core(),
      brow(W,[(16,30,8.5,.86),(40,46,10.,1.0),(66,58,9.0,.74),(88,84,10.5,.94),(112,98,8.0,.80)],1.10,.55),pair(brow(64,[(14,22,7.0,.92),(34,34,8.0,1.0),(52,44,6.5,.78)],1.12,.6),lash())]
rgb=np.concatenate([c[0] for c in cols],1); al=np.concatenate([c[1] for c in cols],1); al[:,5*W*Q:6*W*Q]=1; dn=lambda q:q.reshape(H,Q,1024,Q,-1).mean((1,3)); A_=dn(al)[...,0]; C=dn(np.nan_to_num(rgb)*al[...,None])/np.maximum(A_,1e-3)[...,None]
# the free places get the colour of the hair beside them, so nothing dark or grey bleeds in when the picture is made smaller. each column for itself
for k in range(9):
    a,b=(k*W,(k+1)*W) if k<7 else ((7*W,7*W+64) if k==7 else (7*W+64,8*W)); X,w=C[:,a:b]*A_[:,a:b,None],A_[:,a:b].copy(); out,ow=X.copy(),w.copy(); base=X.sum((0,1))/w.sum()
    for s in (2,5,12,30): g=cv2.GaussianBlur(X,(0,0),s,borderType=cv2.BORDER_REPLICATE); gw=cv2.GaussianBlur(w,(0,0),s,borderType=cv2.BORDER_REPLICATE); m=np.clip(1-ow,0,1)*np.clip(gw*6,0,1); out+=g/np.maximum(gw,1e-4)[...,None]*m[...,None]; ow+=m
    C[:,a:b]=out+base*np.clip(1-ow,0,1)[...,None]
A_[-5:,:5*W]*=np.linspace(1,0,5)[:,None]; out=np.dstack([np.clip(C,0,255)[...,::-1],np.maximum(A_*255,17)]); cv2.imwrite(A+'/tex/hair.png',out.round().astype('u1')); print('hair picture, covered',[round(float(A_[:,k*W:(k+1)*W].mean()),2) for k in range(8)],'mean colour',[np.round((C*A_[...,None])[:,k*W:(k+1)*W].sum((0,1))/A_[:,k*W:(k+1)*W].sum()).astype(int).tolist() for k in (0,1,2,6)])
# preview over brown: full size, and what is left at a quarter and at a tenth with the alpha test
bg=np.array((90,110,150),'f4'); prev=[]
for f in (1,4,8): o=cv2.resize(out.astype('f4'),(1024//f,512//f),interpolation=cv2.INTER_AREA); m=o[...,3:]>.42*255; o=np.where(m,o[...,:3],bg); prev.append(cv2.resize(o,(1024,512),interpolation=cv2.INTER_NEAREST))
cv2.imwrite(A+'/pic/hairtex.png',np.concatenate(prev,0))
