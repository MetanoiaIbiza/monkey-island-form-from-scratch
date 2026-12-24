# finishing of the film pictures: steady picture (neighbours are lined up with the known camera and averaged), sun behind the rock with rays, glow, dust in the light, lens, colour
# post/venv/bin/python -I src/post.py frames=out/x out=out/y a=0 b=621 step=1 [calm=2] [still=1]  ; settings in LOOK, single ones can be given as name=value
import os,sys,math,json,time,glob
import numpy as np,cv2,OpenEXR,PyOpenColorIO as ocio
S='/tmp/vedra'; F=S+'/film'; cv2.setNumThreads(2)
LOOK=dict(exposure=-.12,sun=90.,aureole=1.6,aur2=.10,rays=1.4,star=3.5,bloom=.12,vignette=.24,grain=.0045,motes=1.,sat=1.05,warm=0.,calm=2,fade=.8,near_g=.0,near_p=.55,near_e=.10,near_s=.80,rock_g=.0,rock_e=-.5,skyg=3.,skyw=6.,skyfar=.40,veil=.35,pool=.8,gold=1.,con=.35,cool=1.2,rich=.35,gild=1.,lamp=-.12,crisp=.35,shutter=.5,ring=.08,piv=.24,ink=.55,gr=1.40,gg=.72,gb=.18,haze=.42,coat=.45,fur=.45,hair=.7,jeans=.7,face=1.,clouds=1.)
FPS,T0,LOOP=30,12.,8.
C=dict(np.load(F+'/out/cam.npz')); SUN=C['sun']
def read(d,i):
    with OpenEXR.File(f'{d}/{i:04d}.exr',separate_channels=True) as e:
        ch={}
        for p in e.parts:
            for k,v in p.channels.items(): ch[k]=v.pixels
    g=lambda n:next(v for k,v in ch.items() if k.endswith(n)); rgb=np.stack([g('Combined.R'),g('Combined.G'),g('Combined.B')],-1).astype(np.float32); z=g('Depth.Z' if any(k.endswith('Depth.Z') for k in ch) else 'Z').astype(np.float32); far=next((v for k,v in ch.items() if 'Mist' in k),None)
    return np.nan_to_num(rgb,posinf=1e3),np.minimum(z,1e6),np.clip(far,0,1).astype(np.float32) if far is not None else None
_c={}
PATCH=[]      # parts of the loop that move: (folder, x0,y0,x1,y1); everything else comes from one very clean picture (LOOPBASE)
def patched(i):
    b=frame.base
    if b is None: b=frame.base=read(os.path.join(F,PATCH[0]),int(PATCH[1]))
    rgb,z,far=[v.copy() for v in b]; H,W=z.shape
    for d,x0,y0,x1,y1,step in PATCH[2]:
        j=i if step==1 else None; src=[(i,1.)] if step==1 or (i-360)%step==0 else [(360+((i-360)//step)*step,1-((i-360)%step)/step),(360+(((i-360)//step+1)*step)%240,((i-360)%step)/step)]
        p=None
        for k,w in src:
            q=read(os.path.join(F,d),k); p=[v*w for v in q] if p is None else [u+v*w for u,v in zip(p,q)]
        k=H/1920; X0,Y0,X1,Y1=[int(round(v*k)) for v in (x0,y0,x1,y1)]; m=np.zeros((H,W),np.float32); f=max(int(14*k),2); m[Y0+(f if y0>0 else 0):Y1-(f if y1<1920 else 0),X0+(f if x0>0 else 0):X1-(f if x1<1920 else 0)]=1; m=cv2.blur(m,(2*f-1,2*f-1)); m[:Y0]=0; m[Y1:]=0; m[:,:X0]=0; m[:,X1:]=0
        rgb+=(p[0]-rgb)*m[...,None]; hard=m>.5; z[hard]=p[1][hard]; far+=(p[2]-far)*m
    return rgb,z,far
CEN=[None]    # the picture that is being finished; pictures far from it are forgotten
def forget(i):
    c=i if CEN[0] is None else CEN[0]; dist=lambda k:min(abs(k-c),240-abs(k-c)) if c>=360 and k>=360 else abs(k-c)
    for k in [k for k in _c if dist(k)>WIDE+3]: del _c[k]
_raw={}
def raw(d,i):
    if i not in _raw:
        if len(_raw)>9: del _raw[next(iter(_raw))]
        _raw[i]=read(d,i)
    return _raw[i]
def nodots(d,i):
    """a computed picture without single white dots: where the computed pictures before and after agree and this one is much brighter on a small spot, their mean is taken. Not for the part with the moving pair"""
    if i>=246: return read(d,i)
    rgb,z,far=raw(d,i); has=lambda j:os.path.exists(f'{d}/{j:04d}.exr'); js=[next((i+q*g for g in range(1,5) if has(i+q*g)),None) for q in (-1,1)]
    if None in js or far is None: return rgb,z,far
    H,W=z.shape; P=world(i,z,W,H); c=[]; ok=(z<25)&(far<.5)
    for j in js:
        o=raw(d,j); u,v,q=project(j,P-C['loc'][j].astype(np.float32),W,H); u,v=u.astype(np.float32),v.astype(np.float32); c.append(cv2.remap(o[0],u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=(1e6,1e6,1e6))); zz=cv2.remap(np.minimum(o[1],3e5),u,v,cv2.INTER_NEAREST,borderMode=cv2.BORDER_CONSTANT,borderValue=-1); ok&=np.abs(np.log(np.maximum(zz,.01)/np.maximum(q,.01)))<.03
    l=lambda v:cv2.blur(np.log2(np.maximum(v,0)+.01).mean(-1),(3,3)); e,a,b=l(rgb),l(c[0]),l(c[1]); hi=np.maximum(a,b); bad=ok&(np.abs(a-b)<.35)&(e-hi>.6)&(hi<.8); n,lab,st,_=cv2.connectedComponentsWithStats(bad.astype(np.uint8)); keep=np.zeros(n,bool); keep[1:]=(st[1:,4]>=9)&(st[1:,4]<900)
    if not keep.any(): return rgb,z,far
    print(f'  {i}: {int(keep.sum())} white dots removed',flush=True); m=cv2.GaussianBlur(cv2.dilate(keep[lab].astype(np.float32),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11))),(0,0),1.6)[...,None]; return (rgb*(1-m)+(c[0]+c[1])*.5*m).astype(np.float32),z,far
def frame(d,i):
    if i not in _c:
        forget(i); _c[i]=patched(i) if PATCH and i>=360 else nodots(d,i) if os.path.exists(f'{d}/{i:04d}.exr') else between(d,i)
    return _c[i]
def rays(i,W,H):
    """direction of every pixel in the world (length: 1 along the axis of view)"""
    tx=C['tx'][i]; x=((np.arange(W)+.5)/W*2-1)*tx; y=-((np.arange(H)+.5)/H*2-1)*tx*H/W; X,Y=np.meshgrid(x.astype(np.float32),y.astype(np.float32)); return X,Y
def project(i,P,W,H):
    """world points (or directions with w=0) to pixels"""
    q=P@C['R'][i].astype(np.float32); z=-q[...,2]; tx=C['tx'][i]; s=1/np.maximum(z,1e-6); return ((q[...,0]*s/tx+1)*W/2-.5,(-q[...,1]*s/(tx*H/W)+1)*H/2-.5,z)
SIZE=0
NEARMAX=25.  # metres: everything that stands on the ledge is nearer, sea and rock are farther away
GAP=4        # a picture that was not computed is made from its neighbours if they are at most so many pictures away
def sides(d,i):
    """the computed pictures before and after picture i, and how far i lies between them (0..1)"""
    has=lambda j:os.path.exists(f'{d}/{j:04d}.exr'); a=next((i-g for g in range(1,GAP) if i-g>=0 and has(i-g)),None); b=None
    for g in range(1,GAP):
        j=i+g; j=j-240 if j>=600 and i>=360 else j
        if has(j): b=(j,i+g); break
    if a is None or b is None or b[1]-a>GAP: return None
    return a,b[0],(i-a)/(b[1]-a)
def world(i,z,W,H):
    X,Y=rays(i,W,H); D=np.stack([X,Y,-np.ones_like(X)],-1)@C['R'][i].T.astype(np.float32); return C['loc'][i].astype(np.float32)+D*np.minimum(z,3e5)[...,None]
def same_cam(i,j): return np.abs(C['loc'][i]-C['loc'][j]).max()<1e-5 and np.abs(C['R'][i]-C['R'][j]).max()<1e-6
def splat(d,j,i):
    """distance picture of picture j, moved to the camera of picture i"""
    z=frame(d,j)[1]; H,W=z.shape
    if same_cam(i,j): return z.copy()
    u,v,q=project(i,world(j,z,W,H)-C['loc'][i].astype(np.float32),W,H); x=np.rint(u).astype(np.int32); y=np.rint(v).astype(np.int32); ok=(x>=0)&(x<W)&(y>=0)&(y<H)&(q>0); k=(y[ok]*W+x[ok]); q=q[ok]; o=np.argsort(-q,kind='stable'); Z=np.full(H*W,1e9,np.float32); Z[k[o]]=q[o]; Z=Z.reshape(H,W)
    for _ in range(2): e=cv2.erode(Z,np.ones((3,3),np.uint8)); Z=np.where(Z>9e8,e,Z)
    return Z
def between(d,i):
    """a picture that was not computed: both neighbours are moved to the known camera of this moment; what moves by itself close by (the pair, plants) follows the optical flow, the glitter of the sea keeps its strength"""
    s=sides(d,i)
    if s is None: return None
    a,b,f=s; A,B=frame(d,a),frame(d,b)
    if A is None or B is None: return None
    H,W=A[1].shape; Z=np.minimum(splat(d,a,i),splat(d,b,i)); hole=Z>9e8
    if hole.any(): Z=np.where(hole,np.where(cv2.dilate(np.where(hole,0,Z),np.ones((9,9),np.uint8))>0,cv2.dilate(np.where(hole,0,Z),np.ones((9,9),np.uint8)),1e6),Z)
    r=2+int(round(H/720)); K=np.ones((2*r+1,2*r+1),np.uint8); kk=2*(r+4)+1; ZN=[cv2.erode(o[1],K) for o in (A,B)]      # the nearest thing in the surroundings: next to an outline the soft edge of the thing in front already lies on the ground behind it
    def take(Z):
        out=[]
        for j,o,zn in ((a,A,ZN[0]),(b,B,ZN[1])):
            if same_cam(i,j): c,zz,m,q,nn=o[0],o[1],o[2],Z,zn
            else: u,v,q=project(j,world(i,Z,W,H)-C['loc'][j].astype(np.float32),W,H); u,v=u.astype(np.float32),v.astype(np.float32); c=cub(lg(o[0]),u,v); zz=cv2.remap(o[1],u,v,cv2.INTER_NEAREST,borderMode=cv2.BORDER_CONSTANT,borderValue=-1); nn=cv2.remap(zn,u,v,cv2.INTER_NEAREST,borderMode=cv2.BORDER_REPLICATE); m=cv2.remap(o[2],u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
            q=np.minimum(q,2e5); zz=np.minimum(zz,2e5); nn=np.minimum(nn,2e5)      # the sky has no distance
            see=(((np.abs(np.log(np.maximum(zz,.01)/np.maximum(q,.01)))<.04)&(zz>0))|((zz>60)&(q>60))).astype(np.float32); clean=see*((nn>q/1.12)|(nn>60)); out.append((c,zz,m,clean+.02*see+2e-4))
        (ca,_,ma,sa),(cb,_,mb,sb)=out; wa=sa*(1-f); wb=sb*f; ka=cv2.blur(wa/(wa+wb),(3,3))[...,None]; return ca,cb,ka,ma*ka[...,0]+mb*(1-ka[...,0])
    ca,cb,ka,far=take(Z)
    for _ in range(2):      # around an outline the moved distances are a few pixels too wide: what shows sky or sea there gets their distance and is fetched again
        ring=(far>.5)&(Z<NEARMAX)
        if not ring.any(): break
        Zf=cv2.dilate(np.where((far>.5)&(Z>=NEARMAX),Z,0).astype(np.float32),np.ones((kk,kk),np.uint8)); Z=np.where(ring&(Zf>0),Zf,Z).astype(np.float32); ca,cb,ka,far=take(Z)
    near=1-far
    if near.max()>.5:     # things close by that move: optical flow between the two lined up pictures
        enc=lambda c:(np.clip((np.log2(np.maximum(c@np.float32([.3,.6,.1]),1e-4)+.01)+6.7)/9.5,0,1)*255).astype(np.uint8); ga,gb=enc(ca),enc(cb); D=between.dis; Fab=D.calc(ga,gb,None); mv=np.abs(Fab).max(-1); k=np.clip(cv2.blur((near>.5).astype(np.float32),(9,9)),0,1)*np.clip((cv2.GaussianBlur(mv,(0,0),4)-.10)/.25,0,1)
        if k.max()>0:
            F_=Fab*k[...,None]; y,x=np.mgrid[0:H,0:W].astype(np.float32); G=F_
            for _ in range(3): G=cv2.remap(F_,x-f*G[...,0],y-f*G[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
            ca=cub(lg(ca),x-f*G[...,0],y-f*G[...,1]); cb=cub(lg(cb),x+(1-f)*G[...,0],y+(1-f)*G[...,1]); za=cv2.remap(Z,x-f*G[...,0],y-f*G[...,1],cv2.INTER_NEAREST,borderMode=cv2.BORDER_REPLICATE); Z=np.where(k>.5,za,Z)
    mix=ca*ka+cb*(1-ka)
    r=max(3,W//160)|1; sea=cv2.erode(((far>.98)&(Z>25)&(Z<3e5)).astype(np.uint8),np.ones((2*r+1,2*r+1),np.uint8)).astype(np.float32)          # two waves that do not match get weaker when they are mixed: bring their strength back; only on open water, never at the outline of a thing
    if sea.max()>0:
        lm=lambda c:c@np.float32([.3,.6,.1]); bl=lambda v:cv2.blur(v,(r,r)); hp=lambda v:v-bl(v); va,vb,vm=[bl(hp(lm(c))**2) for c in (ca,cb,mix)]; g=np.sqrt(np.clip((va*(1-f)+vb*f)/np.maximum(vm,1e-9),1,1.9)); g=1+(cv2.blur(g,(r,r))-1)*cv2.blur(sea,(5,5)); lo=cv2.blur(mix,(r,r)); k3=np.ones((3,3),np.uint8); dn=np.minimum(cv2.erode(ca.astype(np.float32),k3),cv2.erode(cb.astype(np.float32),k3)); up=np.maximum(cv2.dilate(ca.astype(np.float32),k3),cv2.dilate(cb.astype(np.float32),k3)); mix=np.clip(lo+(mix-lo)*g[...,None],np.minimum(dn,mix),np.maximum(up,mix))      # never darker or brighter than the two computed pictures around the place: beside glints the correction would swing below black
    return mix.astype(np.float32),Z.astype(np.float32),np.clip(far,0,1).astype(np.float32)
between.dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); between.dis.setFinestScale(1)
WIDE=6       # (see steady) still things (stones, table, rock) are averaged over so many pictures before and after
def steady(d,i,calm):
    """averages the picture with its neighbours, each moved to where the same thing stands in this picture; what moved by itself or was hidden is left out.
    still things take part over a longer time (WIDE), the sea and the pair only over the nearest pictures (calm)"""
    rgb,z,far=frame(d,i)
    if not calm: return rgb
    H,W=z.shape; enc=lambda c:np.log2(np.maximum(c,0)+.01); b5=lambda v:cv2.blur(v,(5,5)); e0=enc(rgb); lum=e0.mean(-1); mu=b5(lum); sd=np.sqrt(np.maximum(b5(lum*lum)-mu*mu,0)); tol=.10+1.2*sd; acc=rgb.copy(); w=np.ones((H,W),np.float32); i0=i if i<600 else i-240; P=world(i0,z,W,H); eb=b5(e0)
    still=np.where(z>2e5,0,np.where((far>.5)&(P[...,2]<1.2),0,1)).astype(np.float32)          # neither sky nor sea
    still=cv2.erode(still,np.ones((3,3),np.uint8)); hz=np.minimum(z,2e5)
    ks=[k for k in range(-WIDE,WIDE+1) if k and (abs(k)<=calm or os.path.exists(f'{d}/{(i0+k if i0<360 else 360+(i0-360+k)%240):04d}.exr'))]
    for k in ks:
        j=i0+k if i0<360 else 360+(i0-360+k)%240
        if j<0 or j>599 or (i0<360 and j>=600): continue
        o=frame(d,j)
        if o is None: continue
        near_=abs(k)<=calm
        if same_cam(i0,j): c,zz,q=o[0],np.minimum(o[1],2e5),hz
        else:
            u,v,q=project(j,P-C['loc'][j].astype(np.float32),W,H); u,v=u.astype(np.float32),v.astype(np.float32); out_=((u<0)|(v<0)|(u>W-1)|(v>H-1))[...,None]; c=np.where(out_,1e6,cub(lg(o[0]),u,v)).astype(np.float32); zz=np.minimum(cv2.remap(o[1],u,v,cv2.INTER_NEAREST,borderMode=cv2.BORDER_CONSTANT,borderValue=-1),2e5); q=np.minimum(q,2e5)
        e=enc(c); same=np.exp(-(np.abs(e-e0).max(-1)/tol)**2); g=np.zeros((H,W),np.float32)
        if near_: g=math.exp(-.5*(k/1.6)**2)*same
        solid=(np.abs(np.log(np.maximum(zz,.01)/np.maximum(q,.01)))<.03)          # the same surface is seen there; noise of single pixels must not decide: compare the surroundings
        calm_=np.exp(-(np.abs(b5(e)-eb).max(-1)/(.09+.25*sd))**2)*solid; g=np.where(still>0,np.maximum(g,math.exp(-.5*(k/4.2)**2)*calm_),g).astype(np.float32); acc+=c*g[...,None]; w+=g
    out=acc/w[...,None]; b=base(d)
    if b is not None and i0>=330:      # the still camera at the end: everything that does not move comes from the mean of the whole loop
        img,m,zb=b; f=min(max((i0-330)/30,0),1); f=f*f*(3-2*f)
        if not same_cam(i0,400):
            u,v,q=project(400,P-C['loc'][400].astype(np.float32),W,H); u,v=u.astype(np.float32),v.astype(np.float32); img=cub(lg(img),u,v); m=cv2.remap(m,u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0)
        out=out+(img-out)*(m*f)[...,None]
    return out
def base(d):
    """mean picture of the loop and a mask of everything that stands still in it (made once with base=1)"""
    if base.c is None:
        p=f'{d}/base.npz'
        if USEBASE and os.path.exists(p): b=np.load(p); base.c=(b['img'].astype(np.float32),b['m'].astype(np.float32),None)
        else: base.c=0
    return base.c or None
base.c=None; USEBASE=True
def make_base(d,lo=.035,hi=.080):
    fr=[i for i in range(360,600) if os.path.exists(f'{d}/{i:04d}.exr')]; st=min(b-a for a,b in zip(fr,fr[1:])); enc=lambda c:np.log2(np.maximum(c@np.float32([.3,.6,.1]),0)+.01); S0=None; prev=first=None; n=0
    for i in fr:
        rgb,z,far=read(d,i); rgb=np.minimum(rgb,60); e=enc(rgb)
        if S0 is None: S0=np.zeros(rgb.shape,np.float64); E=np.zeros(e.shape,np.float64); E2=E.copy(); X=E.copy(); first=e; Z=z; FA=far
        S0+=rgb; E+=e; E2+=e.astype(np.float64)**2
        if prev is not None: X+=prev.astype(np.float64)*e
        prev=e; n+=1; Z=np.minimum(Z,z)
    X+=prev.astype(np.float64)*first; m=E/n; var=np.maximum(E2/n-m*m,0); c1=X/n-m*m; b=lambda v,r=5:cv2.blur(v.astype(np.float32),(r,r)); H,W=Z.shape; sig=np.sqrt(np.maximum(b(c1,max(9,int(W/110)|1)),0)); P=world(400,Z,W,H); sea=((FA>.5)&(P[...,2]<1.2)&(Z<2e5)).astype(np.float32); k=1-np.clip((sig-lo)/(hi-lo),0,1); k=k*k*(3-2*k); k=cv2.erode(k,np.ones((5,5),np.uint8)); rk=((FA>.98)&(Z>300)&(Z<9000)&(P[...,2]>=1.2)).astype(np.float32); k=np.maximum(k,cv2.erode(rk,np.ones((3,3),np.uint8))); k*=1-cv2.dilate(sea,np.ones((3,3),np.uint8)); k=cv2.blur(k,(7,7)); np.savez(f'{d}/base.npz',img=(S0/n).astype(np.float32),m=k.astype(np.float16)); print('base of',n,'pictures, step',st,'still part',round(float(k.mean()),3),'noise',round(float(np.sqrt(var).mean()),3),'movement',round(float(sig.mean()),3)); return S0/n,k,sig
def cam_between(i,e):
    """the camera a part of a picture (e, -1..1) before or after picture i"""
    j=min(max(i+(1 if e>0 else -1),0),len(C['tx'])-1); f=abs(e); R=C['R'][i]*(1-f)+C['R'][j]*f; u,_,v=np.linalg.svd(R); return C['loc'][i]*(1-f)+C['loc'][j]*f,u@v,C['tx'][i]*(1-f)+C['tx'][j]*f
def lg(img): return np.log2(np.maximum(img,0)+.004)
def cub(e,u,v,flag=cv2.INTER_CUBIC,border=cv2.BORDER_REPLICATE,**k):
    """soft resampling of a picture given as lg(img). Beside very bright edges the cubic curve swings below zero in linear light and draws a dark line; on a scale of stops it does not"""
    return np.maximum(np.exp2(cv2.remap(e,u,v,flag,borderMode=border,**k))-.004,0)
def shutter(img,z,i,open_=.5,n=13,masks=None):
    """what the camera sees while its shutter is open: the picture (and the masks that belong to it) is moved to the camera of n moments and averaged"""
    back=lambda a,m:(a,m) if masks is not None else a
    if i>=360 or open_<=0: return back(img,masks)
    H,W=z.shape; X,Y=np.meshgrid(((np.arange(W,dtype=np.float32)+.5)/W*2-1),-((np.arange(H,dtype=np.float32)+.5)/H*2-1)); es=np.linspace(-.5,.5,n)*open_; far_=np.float32([H/2,W/2]); l0=C['loc'][i]; big=0.
    cams=[cam_between(i,e) for e in es]; z=cv2.erode(np.minimum(z,3e5),np.ones((3,3),np.uint8))      # the mixed pixels of an edge move with the thing in front, else a row of dots stays behind
    for l,R,tx in (cams[0],cams[-1]):      # how far does a thing at a usual distance move in the picture
        for d in (float(np.percentile(z,10)),float(np.median(z)),3e5):
            for x,y in ((0,0),(.7,.7),(-.7,.7),(.7,-.7),(-.7,-.7)): p=l0+np.array([x*C['tx'][i],y*C['tx'][i],-1.])@C['R'][i].T*d; q=(p-l)@R; big=max(big,math.hypot(q[0]/-q[2]/tx-x,q[1]/-q[2]/tx-y)*W/2)
    if big<.12: return back(img,masks)
    n=int(min(max(3,math.ceil(big*2/1.2)|1),n)); am=None if masks is None else np.zeros_like(masks); es=np.linspace(-.5,.5,n)*open_; acc=np.zeros_like(img); o32=lambda v:v.astype(np.float32)
    ei=lg(img) if n<=5 else None; k=2*int(math.ceil(big*open_*1.2))+3; zn=cv2.erode(z,np.ones((k,k),np.uint8))
    for e in es:
        if abs(e)<1e-6:
            acc+=img
            if am is not None: am+=masks
            continue
        l,R,tx=cam_between(i,e); D=np.stack([X*tx,Y*tx*H/W,-np.ones_like(X)],-1)@R.T.astype(np.float32); at=lambda d:[o32(v) for v in project(i,o32(l-l0)+D*d[...,None],W,H)[:2]]; look=lambda u,v:cv2.remap(z,u,v,cv2.INTER_NEAREST,borderMode=cv2.BORDER_REPLICATE)
        u,v=at(z); zz=look(u,v); u,v=at(zz); zz=look(u,v); u,v=at(zz)      # the thing this pixel shows itself
        a_,b_=at(zn); zf=look(a_,b_); hit=(zf<zn*1.2)&(zf<zz*.98)            # does something nearer pass in front of it at this moment?
        if hit.any(): a2,b2=at(np.where(hit,zf,zn)); u=np.where(hit,a2,u).astype(np.float32); v=np.where(hit,b2,v).astype(np.float32)
        acc+=cv2.remap(img,u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE) if n>5 else cub(ei,u,v)
        if am is not None: am+=cv2.remap(masks,u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return back(np.maximum(acc/n,0),None if am is None else am/n)
def disc(r,soft=1.):
    n=int(math.ceil(r+soft+1)); y,x=np.mgrid[-n:n+1,-n:n+1].astype(np.float32); k=np.clip((r-np.hypot(x,y))/soft+.5,0,1); return k/k.sum()
frame.base=None
_ol=None
def outline(az):
    """upper edge of the rock (degrees) at an azimuth, seen from the camera"""
    global _ol
    if _ol is None:
        p=F+'/parts/rock/outline.npy'; _ol=np.load(p) if os.path.exists(p) else np.array([[-180,0],[180,0]],float); _ol=_ol if _ol.shape[1]==2 else _ol.T; _ol=_ol[np.argsort(_ol[:,0])]
    return np.interp(az,_ol[:,0],_ol[:,1])
def coc(i,W):
    """radius in pixels of the blur of things very far away"""
    f=18/C['tx'][i]; s=C['focus'][i]*1000; return .5*f/C['fstop'][i]*f/max(s-f,1)/36*W if s<5e4 else .5*f/C['fstop'][i]*f/s/36*W
def add(img,k,x,y,col):
    """adds a small picture k with its middle at x,y (parts of a pixel are respected)"""
    n=k.shape[0]//2; xi,yi=int(math.floor(x)),int(math.floor(y)); M=np.float32([[1,0,x-xi],[0,1,y-yi]]); k=cv2.warpAffine(k,M,(k.shape[1]+1,k.shape[0]+1)); H,W=img.shape[:2]; x0,y0=xi-n,yi-n; a0,b0=max(0,-x0),max(0,-y0); a1,b1=min(k.shape[1],W-x0),min(k.shape[0],H-y0)
    if a1>a0 and b1>b0: img[y0+b0:y0+b1,x0+a0:x0+a1]+=k[b0:b1,a0:a1,None]*np.asarray(col,np.float32)
def star(n,seed=4):
    y,x=np.mgrid[-n:n+1,-n:n+1].astype(np.float32); r=np.hypot(x,y)+1e-3; a=np.arctan2(y,x); k=np.zeros_like(r); g=np.random.default_rng(seed)
    for q in range(7):
        b=q*math.pi/7+.21; l=n*(.35+.6*g.random()); d=np.abs(np.sin(a-b))*r; k+=np.exp(-(d/(.55+.010*r))**2)*np.exp(-r/(l*.33))*np.clip(1-r/n,0,1)
    return k
_star={}
def skymask(z,i,W):      # the last rows of the sea lie farther than 20 km in some pixels and nearer in others: there the horizon itself (from the camera) divides sea and sky, not the depth
    j=min(i,599); X,Y=rays(j,W,z.shape[0]); M=C['R'][j]; hp=((X*float(M[2,0])+Y*float(M[2,1])-float(M[2,2]))*W/2/C['tx'][j]).astype(np.float32)
    return cv2.GaussianBlur(np.where((z>2e5)|((z>3500)&(np.abs(hp)<2.5)),np.clip(hp+.5,0,1),0).astype(np.float32),(0,0),max(.8,coc(j,W)*.6))
def sunlight(img,z,far,i,L,part='both',sky=None):
    """part 'sky': only the brightness of the sky itself; 'light': sun, glow, rays and star over the picture; the masks far and sky may be smeared by the shutter"""
    H,W=z.shape; t=min(i,599)/30 if i<600 else (i-240)/30; az,el=map(math.radians,SUN); d=np.array([math.sin(az)*math.cos(el),math.cos(az)*math.cos(el),math.sin(el)],np.float32); x,y,q=project(i,d,W,H); ppd=W/2/C['tx'][i]*math.pi/180; R=coc(i,W); r=.2665*ppd
    if q<=0 or not -W<x<2*W or not -H<y<1.6*H: return img,None
    # how much of the sun looks out behind the rock
    n=max(int(r*4)+4,8); u=(np.arange(-n,n+1))/(n)*(r+1.5)/ppd; A,E=np.meshgrid(u,u[::-1]); free=np.clip((SUN[1]+E-outline(SUN[0]+A/math.cos(el)))*ppd+.5,0,1); dsc=np.clip((r-np.hypot(A,E)*ppd)+.5,0,1); vis=float((free*dsc).sum()/dsc.sum()); m=2*int(math.ceil(r+1.5))+1; small=cv2.resize((free*dsc).astype(np.float32),(m,m),interpolation=cv2.INTER_AREA)
    lay=np.zeros((H,W,3),np.float32); k=small if part!='sky' else small*0
    if R>.6: g=disc(R); pad=g.shape[0]//2; k=cv2.filter2D(cv2.copyMakeBorder(small,pad,pad,pad,pad,cv2.BORDER_CONSTANT),-1,g,borderType=cv2.BORDER_CONSTANT)
    add(lay,k,x,y,np.array([1.,.72,.40])*L['sun'])
    # glow of the air around it: on the sky fully, over the rock and the sea a veil
    X,Y=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32)); th=np.hypot(X-x,(Y-y)*1.15)/ppd; sky=skymask(z,i,W) if sky is None else sky; near=cv2.GaussianBlur((z<60).astype(np.float32),(0,0),max(.7,R*.25)) if far is None else 1-far
    # the sky itself is brighter and more golden towards the sun and darker far away from it, so that the picture has one centre of light
    g=L['skyg']*np.exp(-th/L['skyw'])*(.45+.55*vis); far_=np.clip((th-9)/32,0,1); far_=far_*far_*(3-2*far_); img=img if part=='light' else img*(1+sky[...,None]*(g[...,None]*np.array([1.,.78-.10*L['gold'],.46-.22*L['gold']],np.float32)-L['skyfar']*far_[...,None]))
    if part=='sky': return img,None
    pw=.35+.65*vis; aur=(L['aureole']*np.exp(-th/1.6)+L['aur2']*np.exp(-th/7.))*pw; lay+=(aur*(L['veil']+(1-L['veil'])*sky))[...,None]*np.array([1.,.55,.24-.08*L['gold']],np.float32)
    # rays: the bright gap beside the rock is drawn away from the sun
    if L['rays'] and R<6:
        s=4; b=cv2.resize(sky*np.exp(-th/3.2),(W//s,H//s),interpolation=cv2.INTER_AREA); acc=np.zeros_like(b); w=0
        for q in range(30): f=1+q*.085; g=.93**q; acc+=g*cv2.warpAffine(b,np.float32([[f,0,(1-f)*x/s],[0,f,(1-f)*y/s]]),(W//s,H//s),borderMode=cv2.BORDER_CONSTANT); w+=g
        lay+=(cv2.resize(acc/w,(W,H),interpolation=cv2.INTER_LINEAR)*L['rays']*pw*(1-R/6))[...,None]*np.array([1.,.60,.30],np.float32)
    lay*=(1-near)[...,None]
    if L['star'] and vis>.02 and R<3:
        n=int(4.6*ppd); s_=_star.setdefault(n,star(n)); tw=1+.10*math.sin(2*math.pi*3*t/LOOP)+.06*math.sin(2*math.pi*5*t/LOOP+1); bx,by=int(np.clip(x,0,W-1)),int(np.clip(y,0,H-1)); add(lay,s_,x,y,np.array([1.,.74,.44])*L['star']*(vis**.7)*tw*(1-R/3)*float(1-near[by,bx]))
    return img+lay,(float(x),float(y),vis,R)
def bloom(img,L):
    H,W=img.shape[:2]; b=np.minimum(np.maximum(img-1.2,0),40); out=np.zeros_like(img); s=cv2.resize(b,(W//4,H//4),interpolation=cv2.INTER_AREA)
    for sg,g in ((2,.45),(6,.28),(16,.17),(42,.10)): out+=g*cv2.resize(cv2.GaussianBlur(s,(0,0),sg),(W,H),interpolation=cv2.INTER_LINEAR)
    return img+out*L['bloom']*np.array([1.,.86,.72],np.float32)
def motes(img,z,i,L):
    """dust that floats over the paper in the light of lantern and sun"""
    t=i/30
    if t>9.5 or not L['motes']: return img
    g=np.random.default_rng(11); N=170; H,W=z.shape; p=np.stack([g.uniform(.25,1.05,N),g.uniform(.35,1.75,N),6.62+g.uniform(.006,.24,N)],-1); v=np.stack([g.normal(.012,.008,N),g.normal(-.022,.010,N),g.normal(.001,.004,N)],-1); ph=g.uniform(0,6.28,(N,3)); w=g.uniform(.5,1.6,(N,3))
    p=p+v*t+.006*np.sin(ph+w*t); sz=g.lognormal(0,.45,N); x,y,q=project(i,(p-C['loc'][i]).astype(np.float32),W,H); f=18/C['tx'][i]; s=C['focus'][i]*1000; k=np.clip((9.5-t)/2,0,1)
    for a in range(N):
        d=q[a]*1000
        if d<45 or not(-60<x[a]<W+60 and -60<y[a]<H+60): continue
        R=abs(f/C['fstop'][i]*f*(d-s)/(d*(s-f)))/36*W/2; r=math.hypot(R,.9); xi,yi=int(np.clip(x[a],0,W-1)),int(np.clip(y[a],0,H-1))
        if z[yi,xi]<q[a]*.98: continue
        e=5.5*sz[a]*(60/max(d,60))**1.2*(.6+.4*math.sin(ph[a,0]+3*w[a,0]*t))**2*k; add(img,disc(min(r,46),max(1.,r*.12)),x[a],y[a],np.array([1.,.66,.36])*e*L['motes'])
    return img
_p=None
def display(img):
    """scene light to the screen, exactly as Blender does it (AgX, Medium High Contrast)"""
    global _p
    if _p is None:
        c=ocio.Config.CreateFromFile(glob.glob(S+'/bl/venv/lib/python3*/site-packages/bpy/*/datafiles/colormanagement/config.ocio')[0]); lin='Linear Rec.709'; g=ocio.GroupTransform(); l=ocio.LookTransform(); l.setSrc(lin); l.setDst(lin); l.setLooks('AgX - Medium High Contrast'); g.appendTransform(l); v=ocio.DisplayViewTransform(); v.setSrc(lin); v.setDisplay('sRGB'); v.setView('AgX'); g.appendTransform(v); _p=c.getProcessor(g).getDefaultCPUProcessor()
    a=np.ascontiguousarray(img,np.float32).copy(); H,W=a.shape[:2]; _p.applyRGB(a.reshape(-1,3)) if False else _p.apply(ocio.PackedImageDesc(a,W,H,3)); return a
def planes(img,z,far,i,L):
    """three planes, three brightnesses: ground and figures darker with the light kept on their edges, the rock a dark giant before the sky"""
    t=i/30 if i<600 else i/30-8; near=(1-far) if far is not None else (z<60).astype(np.float32); k=np.clip((t-5.6)/3.2,0,1); k=k*k*(3-2*k); w=near*k; H,W=z.shape; X,Y=rays(min(i,599),W,H); R=C['R'][min(i,599)]; up=X*float(R[2,0])+Y*float(R[2,1])-float(R[2,2]); hh=C['loc'][min(i,599)][2]+up*np.minimum(z,3e5); rock=((z>300)&(z<9000)).astype(np.float32)*np.clip((hh-1.)/2.5,0,1).astype(np.float32); c_=coc(min(i,599),W); rock=cv2.GaussianBlur(rock,(0,0),max(.7,c_*.75))*(1-near); l=np.maximum(img@np.float32([.2126,.7152,.0722]),1e-4)
    o=np.clip((5.2-t)/2.6,0,1); o=o*o*(3-2*o)
    if o>0 and L['pool']:      # the chart lies in a pool of lantern light: the edges of the picture sink into the violet of the evening
        y,x=np.mgrid[0:H,0:W].astype(np.float32); r=np.hypot((x/W-.53)*1.9,(y/H-.50)*1.25); k2=np.clip((r-.22)/.85,0,1); k2=k2*k2*(3-2*k2)*o*near*L['pool']; g=(l/L['piv'])**(L['ink']*o*near); lo=l*g; g=g*(1+o*near*.03*np.exp(-lo/.03)/np.maximum(lo,.003)); img=img*g[...,None]*(1-k2[...,None]*np.array([.88,.95,.80],np.float32))
        q=(near*o*L['gild'])[...,None]; tint=np.float32([L['gr'],L['gg'],L['gb']]); gray=(img@np.float32([.2126,.7152,.0722]))[...,None]; warm=np.clip(1-k2*1.25,0,1)[...,None]; img=img*(1-q)+q*(gray*(tint*warm+np.float32([.80,.86,1.20])*(1-warm))*1.06*.62+img*np.float32([.97,1.03,.90])*.38); img=img*2**(-L['lamp']*o*near)[...,None]      # paper in lamp light is golden, towards the edges the blue of the evening
    if k<1:      # as soon as the rock is the subject, the paper in front of it goes back: darker and less orange
        b=np.clip((t-3.3)/1.7,0,1); b=b*b*(3-2*b); q=(near*(1-k)*(.30+.08*b))[...,None]; lq=(img@np.float32([.2126,.7152,.0722]))[...,None]; img=(img+(lq*np.float32([1.08,1.,.88])-img)*q)*2**(-.95*b*(1-k)*near)[...,None]
    f=(l/L['near_p'])**(L['near_g']*w)*2**(L['near_e']*w)*(l/.6)**(L['rock_g']*rock)*2**(L['rock_e']*rock); img=img*f[...,None]; q=w*(1-L['near_s'])
    if q.max()>.01: l=(img@np.float32([.2126,.7152,.0722]))[...,None]; img=img+(l*np.float32([1.06,1.,.94])-img)*q[...,None]
    if k>0 and L['haze']: a=(L['haze']*k*np.exp(-np.maximum(hh,0)/42.).astype(np.float32)*rock)[...,None]; img=img*(1-a)+np.float32([.26,.151,.139])*a      # the air over the water at the foot of the rock: head and ears of the dog stand out from it
    return img
W3=np.float32([.2126,.7152,.0722])
def ss(v,a,b): t=np.clip((v-a)/(b-a),0,1); return (t*t*(3-2*t)).astype(np.float32)
def figures(img,z,far,i,L):
    """light on the pair, found by its place in the world: fur and hair come out of the black, the trousers look like denim, the sunlit cheek is skin and not a white line"""
    if i<236: return img
    H,W=z.shape; s=W/1440; near=(z<8).astype(np.float32)
    if near.sum()<9: return img
    P=world(i,z,W,H); x,y,h=P[...,0],P[...,1],P[...,2]; g1=lambda v,r:cv2.GaussianBlur(v.astype(np.float32),(0,0),r*s); k3=np.ones((3,3),np.uint8); box=lambda *c:((x>c[0])&(x<c[1])&(y>c[2])&(y<c[3])&(h>c[4])&(h<c[5])); o=img
    # the cheek between nose and beard: never brighter than the sky behind it, warm like skin; the mixed pixels of its outline are held at the brightness of the sky beside them
    if L['face']:
        q=box(-.40,.02,-.42,.06,7.42,7.82)&(near>0)
        if q.any():
            l=o@W3; n8=cv2.dilate(q.astype(np.uint8),np.ones((5,5),np.uint8)).astype(np.float32); fr=(z>300).astype(np.float32); sky=cv2.blur(l*fr,(41,41))/np.maximum(cv2.blur(fr,(41,41)),1e-3); have=cv2.blur(fr,(41,41))>.02; r=g1(q,1.5); kn,top=.13,.12; n=np.where(l>kn,kn+(l-kn)/(1+(l-kn)/top),l); w=(np.clip((l-kn)/.25,0,1)*.92)[...,None]; t=np.float32([1.70,.84,.50]); c=o*(n/np.maximum(l,1e-4))[...,None]*(1-w)+w*n[...,None]*t/(t@W3)
            edge=(n8>0)&(near==0)&have; lim=np.minimum(1,sky*1.02/np.maximum(l,1e-4)); o=np.where(edge[...,None],o*lim[...,None],o*(1-(L['face']*near*np.minimum(r*1.6,1))[...,None])+c*(L['face']*near*np.minimum(r*1.6,1))[...,None])
    l=np.maximum(o@W3,1e-4); e=np.log2(l); d6=np.clip(e-g1(e,6),-.8,.9); cold=o[...,2]>o[...,0]*1.25; skin=(o[...,0]>o[...,1]*2.35)&(l>.045)
    m=(box(-.215,.42,-.68,.30,6.022,6.98)&~skin&~cold).astype(np.float32); m=g1(cv2.morphologyEx(m,cv2.MORPH_OPEN,k3),1.2)*near; low=1-ss(l,.05,.14); g=m*low*(L['coat']*(1-.45*ss(h,6.70,6.82))+L['fur']*d6)          # coat of the dog: only its dark parts
    t=g1(box(-.62,-.05,-.75,.10,7.50,9.),1)*near*(1-ss(l,.03,.09)); g=g+t*L['hair']*(1+.7*d6)                                                                                                                  # hair
    c=np.exp(-(((x+.47)/.05)**2+((h-6.765)/.055)**2)).astype(np.float32)*(y>-.32)*near; c=g1(cv2.erode(np.clip(c*1.6,0,1),k3),.8)*ss(o[...,0]/np.maximum(o[...,2],1e-4),1.1,1.8); g=g-2.6*c                       # a spot of sun inside the trouser leg looks like a hole
    f=np.maximum(np.exp(-(((x+.46)**2+(y+.37)**2+(h-7.46)**2)/.0049)),np.exp(-(((x+.26)**2+(y+.41)**2+(h-7.39)**2)/.0049))).astype(np.float32); f=np.clip(f*2,0,1)*near*ss(l,.07,.13)*ss(o[...,1]/np.maximum(o[...,0],1e-4),.78,.90); g=g-1.*f          # cool white petals beside the straps
    o=o*np.exp2(g)[...,None]*(1+(m*low)[...,None]*(np.float32([1.04,1.,.94])-1))*(1+f[...,None]*(np.float32([1.12,1.,.76])-1))
    if L['jeans']:
        l=np.maximum(o@W3,1e-4); e=np.log2(l); m=box(-.80,-.17,-.62,.12,6.07,9.).astype(np.float32)*near; m=g1(cv2.erode(m,k3),1)*(1-ss(h,6.72,6.82))*g1(ss(o[...,2]/np.maximum(o[...,0],1e-4),.70,.95),1.5)
        g=m*(L['jeans']*np.clip(e-g1(e,3),-.5,.5)+.5*L['jeans']*np.clip(e-g1(e,14),-.8,.8)-.35*ss(l,.05,.10)); c=o*np.exp2(g)[...,None]; q=(m*.25)[...,None]; o=c*(1-q)+q*(c@W3)[...,None]*np.float32([.72,.95,1.95])
    return o.astype(np.float32)
_V=None
def specks(b,sky,W):
    """of the mask b only the small spots that stand free in the sky"""
    n,lab,st,_=cv2.connectedComponentsWithStats(b.astype(np.uint8)); o=np.zeros_like(sky); k=max(2,round(3*W/1440))
    for q in range(1,n):
        x,y,w,h,a=st[q]
        if a>60*(W/1440)**2: continue
        v=np.s_[max(y-k,0):y+h+k,max(x-k,0):x+w+k]; me=lab[v]==q; ring=~(lab[v]>0)
        if ring.any() and sky[v][ring].mean()>.97: o[v][me]=1.
    return o
def clouds(img,z,i,L):
    """lets the clouds drift with the wind. Blender drew a sky that stands almost still; it is rebuilt here from the same picture (parts/sky) and only the difference between the moving and the still sky is added, so all edges stay as they were computed.
    The clouds lie like a flat ceiling 2000 m up: slow near the horizon, faster high up. In the last seconds of the loop the sky of its beginning is faded in"""
    global _V
    if not L['clouds']: return img
    if _V is None: _V=[np.load(F+f'/parts/sky/{n}.npy').astype(np.float32) for n in ('view','view2')]      # what Blender showed, and the same without grain
    h,w,_=_V[0].shape; a0,a1,e0,e1=-58.,42.,-1.,54.; H,W=z.shape; t=i/30; X,Y=rays(i,W,H); D=np.stack([X,Y,-np.ones_like(X)],-1)@C['R'][i].T.astype(np.float32); D/=np.linalg.norm(D,axis=-1,keepdims=True); m=(z>2e5).astype(np.float32)      # made pictures carry 3e5 for the sky, computed ones 1e6
    A=(np.degrees(np.arctan2(D[...,0],D[...,1]))-SUN[0]+180)%360-180; E=np.degrees(np.arcsin(D[...,2])); look=lambda A,E,k=1:cv2.remap(_V[k],((A-a0)/(a1-a0)*w-.5).astype(np.float32),((e1-E)/(e1-e0)*h-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    r=np.sqrt(A*A+E*E+4); q=(ss(E,2.,45.)*.32+.30)*ss(E,.6,6.)/r; old=0      # exactly what parts/sky/sky.py draws
    for k in range(3): ph=(t/LOOP+k/3)%1; f=1-q*(ph-.5); old=old+2/3*math.sin(math.pi*ph)**2*look(A*f,E*f,0)
    d=1/np.tan(np.radians(np.clip(E,.25,89))); a=np.radians(A); gx,gy=d*np.sin(a),d*np.cos(a); damp=ss(E,.4,7.)*L['clouds']
    def at(u):
        x=gx-.0065*damp*u; y=gy+.0022*damp*u; return look(np.degrees(np.arctan2(x,y)),np.where(E>.25,np.degrees(np.arctan(1/np.hypot(x,y))),E))
    new=at(t-14.); f=min(max((t-(T0+LOOP-3.5))/3.5,0),1); f=f*f*(3-2*f)
    if f>0: b=at(t-14.-LOOP); g=lambda v:cv2.GaussianBlur(v,(0,0),10*W/1440); l1,l2=g(new),g(b); new=(1-f)*l1+f*l2+math.sqrt(1-f)*(new-l1)+math.sqrt(f)*(b-l2)      # large shapes are faded, fine detail keeps its strength
    new=(new*.42).astype(np.float32); dif=new-(old*.42).astype(np.float32); R=coc(i,W)
    if R>.6: new,dif=[cv2.filter2D(v,-1,disc(R),borderType=cv2.BORDER_REPLICATE) for v in (new,dif)]
    gu=specks((z>40)&(z<1105)&(E>.3),m,W); kp=cv2.dilate(gu*(1-ss(z,100.,140.)),np.ones((5,5),np.uint8)); ms=np.maximum(m,gu)      # gulls that are only one to three pixels small look like dirt: they fade out with the distance, between 100 and 140 m
    e=max(2,int(math.ceil(R))+2)*2+1; w=cv2.GaussianBlur(cv2.erode(ms,np.ones((e,e),np.uint8)),(0,0),max(.8,e/6))[...,None]*ms[...,None]; w=np.clip(w*2-1,0,1)*(1-kp[...,None])      # free sky: exactly the moved sky, without the grain of the sky picture; only beside rock, person and birds the difference is added to the computed picture
    return np.maximum(w*new+(1-w)*(img+dif*m[...,None]),0).astype(np.float32)
def finish(d,i,L):
    CEN[0]=i if i<600 else i-240
    img=steady(d,i,int(L['calm'])); _,z,far=frame(d,i)
    j=i if i<600 else i-240; far=np.ones_like(z) if far is None else far; sky=skymask(z,j,z.shape[1]); img=clouds(img,z,j,L); img=planes(img,z,far,i,L); img=figures(img,z,far,j,L); img,_=sunlight(img,z,far,i,L,'sky',sky)      # first everything that belongs to a surface, with sharp masks; then the shutter smears picture and masks together
    if L['shutter']: img,m2=shutter(img,z,j,L['shutter'],masks=np.dstack([far,sky])); far,sky=m2[...,0],m2[...,1]
    if SIZE and SIZE!=z.shape[0]:      # finished at a larger size than it was computed: glow, star and grain are then as fine as the final picture
        e=np.log2(np.maximum(img,0)+.004); q=(SIZE,SIZE); l1=cv2.resize(e,q,interpolation=cv2.INTER_LINEAR); e=cv2.resize(e,q,interpolation=cv2.INTER_CUBIC); lo=cv2.GaussianBlur(e,(0,0),1.1); e=e+(e-lo)*L['crisp']; k3=np.ones((3,3),np.uint8); e=np.clip(e,cv2.erode(l1,k3)-L['ring'],cv2.dilate(l1,k3)+L['ring'])      # no dark or bright line beside hard edges
        img=np.maximum(np.exp2(e)-.004,0).astype(np.float32); z=cv2.resize(z,q,interpolation=cv2.INTER_NEAREST); far=cv2.resize(far,q,interpolation=cv2.INTER_LINEAR); sky=cv2.resize(sky,q,interpolation=cv2.INTER_LINEAR)
    H,W=z.shape; img=motes(img,z,i,L); img,info=sunlight(img,z,far,i,L,'light',sky); img=bloom(img,L); y,x=np.mgrid[0:H,0:W].astype(np.float32); r2=((x/W*2-1)**2*.55+(y/H*2-1)**2*.75); img*=(1-L['vignette']*np.clip(r2,0,1.6))[...,None]*2**L['exposure']
    t=i/30; img*=np.clip(t/L['fade'],0,1)**2*(3-2*np.clip(t/L['fade'],0,1)) if t<L['fade'] and i<600 else 1
    s=display(img); l=s@np.float32([.2126,.7152,.0722]); s=l[...,None]+(s-l[...,None])*L['sat']
    if L['con']:      # a gentle S curve on the brightness; the colours keep their ratio
        q=np.clip(l,1e-4,1); m=.44; c=np.where(q<m,m*(q/m)**(1+L['con']),1-(1-m)*((1-q)/(1-m))**(1+.75*L['con'])); s=s*((c/q)*.65+.35)[...,None]+(c-q)[...,None]*.35; l=s@np.float32([.2126,.7152,.0722])
    if L['rich']:     # pale colours in the middle and bright tones get their colour back
        k=np.clip(l/.35,0,1)*np.clip((1.02-l)/.30,0,1)*L['rich']; s=l[...,None]+(s-l[...,None])*(1+k[...,None])
    if L['cool']:     # shadows towards blue violet, lights towards gold
        d=(np.clip(1-l/.42,0,1)**1.5)[...,None]; h=(np.clip((l-.55)/.4,0,1))[...,None]; s=s+L['cool']*(d*np.float32([-.012,-.002,.030])+h*np.float32([.020,.004,-.050]))
    if L['warm']: s*=np.float32([1+.03*L['warm'],1,1-.03*L['warm']])
    if L['grain']: g=np.random.default_rng(1000+(i if i<600 else i-240)); n=cv2.GaussianBlur(g.standard_normal((H,W)).astype(np.float32),(0,0),.7)*1.9; s+=(n*L['grain']*(.5+1.2*np.sqrt(np.clip(l,0,1))*(1-np.clip(l,0,1))))[...,None]
    s+=np.random.default_rng(i).uniform(-.5,.5,s.shape).astype(np.float32)/255; return np.clip(s,0,1),info
if __name__=='__main__':
    a=dict(x.split('=',1) for x in sys.argv[1:])
    if a.get('patch'): q=json.load(open(os.path.join(F,a['patch']))); PATCH+=[q['base'][0],q['base'][1],q['parts']]
    SIZE=int(a.get('size',0))
    L={**LOOK,**{k:float(v) for k,v in a.items() if k in LOOK}}; d,o=os.path.join(F,a['frames']),os.path.join(F,a.get('out',a['frames'])); os.makedirs(o,exist_ok=True); ext=a.get('ext','png')
    USEBASE=a.get('usebase','1')=='1'
    if a.get('base')=='1': make_base(d); sys.exit()
    for i in range(int(a.get('a',0)),int(a.get('b',600)),int(a.get('step',1))):
        p=f'{o}/{i:04d}.{ext}'
        if (not os.path.exists(f'{d}/{i:04d}.exr') and not (PATCH and i>=360) and (a.get('fill')!='1' or sides(d,i) is None)) or (os.path.exists(p) and a.get('again')!='1'): continue
        t=time.time(); s,info=finish(d,i,L); u=(s[...,::-1]*255+.5).astype(np.uint8); q=p+'.tmp.'+ext; cv2.imwrite(q,u,[cv2.IMWRITE_PNG_COMPRESSION,1] if ext=='png' else [cv2.IMWRITE_JPEG_QUALITY,93]); os.replace(q,p); print(i,round(time.time()-t,1),'s',info and [round(v,2) for v in info],flush=True)
