# third part of bake.py: ink soaks into paper, the paper itself, all pictures for the shader. Worked out in strips, so that memory stays below about 2 GB
LY={}
for nm in('ink','thin','pencil','red','blk','wash_r','wash_g','wash_o'): LY[nm]=cv2.resize(globals()[nm].a,(W,H),interpolation=cv2.INTER_AREA); globals()[nm].a=None
log('layers down'); Y0,Y1=0,H; noise_full=noise; FS={}
def noise(cell,seed,w=None,h=None,r=None):
    """as in engine.py, but only the rows Y0..Y1 of the sheet"""
    if w is not None: return noise_full(cell,seed,w,h,r)
    g=np.random.default_rng(seed); s=cell*R; a=g.standard_normal((int(H/s)+4,int(W/s)+4)).astype(np.float32); n0=int(a.shape[0]*s); a=cv2.resize(a,(int(a.shape[1]*s),a.shape[0]),interpolation=cv2.INTER_CUBIC)[:,:W]
    y=(np.arange(Y0,Y1)+.5)*a.shape[0]/n0-.5; i=np.floor(y).astype(int); t=(y-i).astype(np.float32); A_=-.75; w0=((A_*(t+1)-5*A_)*(t+1)+8*A_)*(t+1)-4*A_; w1=((A_+2)*t-(A_+3))*t*t+1; u=1-t; w2=((A_+2)*u-(A_+3))*u*u+1; w3=1-w0-w1-w2; o=0
    for k,wk in enumerate((w0,w1,w2,w3)): o=o+a[np.clip(i+k-1,0,a.shape[0]-1)]*wk[:,None]
    return o
def fibres(seed,mm=1.5,nd=7,w=None,h=None,r=None):
    """felt of fibres, mean 0, spread 1"""
    full=w is not None; w,h,r=(w,h,r) if full else (W,H,R); g=np.random.default_rng(seed); wn=g.standard_normal((h,w),np.float32); rows=np.arange(h) if full else np.arange(Y0,Y1); out=np.full((len(rows),w),-9.,np.float32); L=max(5,int(mm*r)|1)
    for i in range(nd):
        a=math.pi*(i+g.uniform(-.3,.3))/nd; k=np.zeros((L,L),np.float32); c=L//2; dx,dy=math.cos(a)*c,math.sin(a)*c; b=g.uniform(-.18,.18)*L; q=np.array([[c-dx,c-dy],[c+b*math.sin(a),c+b*math.cos(a)],[c+dx,c+dy]]); t=np.linspace(0,1,24)[:,None]; q=(1-t)**2*q[0]+2*t*(1-t)*q[1]+t*t*q[2]; cv2.polylines(k,[np.round(q*16).astype(np.int32)],False,1.,1,cv2.LINE_AA,4); k/=np.sqrt((k**2).sum()); np.maximum(out,cv2.filter2D(np.roll(wn[(rows-i*37)%h],i*91,1),-1,k),out=out)
    if (seed,mm,r) not in FS: FS[seed,mm,r]=(float(out.mean()),float(out.std()))
    m_,s_d=FS[seed,mm,r]; out-=m_; out/=s_d; return out
def dots(n,lo,hi,k0,k1,seed,arr):
    g=np.random.default_rng(seed)
    for i in range(n):
        r=lo+(hi-lo)*g.uniform()**3; x_,y_=int(g.uniform(0,W)),int(g.uniform(0,H)); w_=int(r*R*2.6)+2; a0,a1,b0,b1=max(y_-w_,0),min(y_+w_,H),max(x_-w_,0),min(x_+w_,W); u=np.hypot(*np.meshgrid((np.arange(b0,b1)-x_)*g.uniform(.7,1.3),np.arange(a0,a1)-y_))/R; arr[a0:a1,b0:b1]+=(g.uniform(k0,k1)*np.exp(-(u/r)**2.5)).astype(np.float16)
spots=np.zeros((H,W),np.float16); dots(150,.25,1.7,.10,.38,66,spots); dots(5200,.05,.16,.15,.75,67,spots)                    # fox marks, bran specks
g=np.random.default_rng(68); hair_=np.zeros((H,W),np.uint8); hai2_=np.zeros((H,W),np.uint8)                        # single long fibres, darker and lighter
for i in range(5200):
    c=np.array([g.uniform(0,W),g.uniform(0,H)]); a=g.uniform(0,6.28); L=g.uniform(.6,2.6)*R; k=g.normal(0,1.1); s=np.linspace(-.5,.5,9); q=c+np.stack([np.cos(a+k*s)*s,np.sin(a+k*s)*s],1)*L; cv2.polylines(hair_ if i%3 else hai2_,[np.round(q*16).astype(np.int32)],False,int(g.uniform(60,210)),1,cv2.LINE_AA,4)
def soak(a,mpx,mpy,Fb,b=.045,lo=.22,hi=.62,k=.10):
    a=cv2.remap(a,mpx,mpy,cv2.INTER_LINEAR); s=blur(a,b); return sm(lo,hi,s+k*Fb*np.minimum(s*3,1)*.5)*np.clip(blur(a,.25)*1.3+.38,0,1)
def srgb(a): a=np.clip(a,0,1); return np.where(a<=.0031308,a*12.92,1.055*a**(1/2.4)-.055)
def strip():
    """rows Y0..Y1: colour (linear), relief (mm), gloss of the wax"""
    lay=lambda n:LY[n][Y0:Y1].astype(np.float32)/255; h_=Y1-Y0; up2=lambda a:cv2.resize(a.astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)[Y0:Y1].copy()
    Fb=fibres(5); xx=((np.arange(W)+.5)/R/1000-.29).astype(np.float32)[None]; yy=(.30-(np.arange(Y0,Y1)+.5)/R/1000).astype(np.float32)[:,None]
    # ---- folds: where, how worn
    dfy=np.abs(yy-FY-.0012*np.sin(xx*31))*1000; dfx=np.abs(xx-FX-.0008*np.sin(yy*37))*1000; nf=noise(1.1,101)*.5+noise(4.5,102)*.6; worn=np.clip(np.exp(-(dfy/.75)**2)*sm(-.55,1.0,nf+.25)+np.exp(-(dfx/.65)**2)*sm(-.45,1.0,nf+.15),0,1); crease=np.exp(-(dfy/.10)**2)+np.exp(-(dfx/.09)**2); dirt=np.exp(-dfy/2.6)*.5+np.exp(-dfx/2.2)*.45
    # ---- ink soaks in: edges wander with the fibres, thin strokes break up, dense strokes get a dark rim
    gy_,gx_=np.mgrid[0:h_,0:W].astype(np.float32); mpx=gx_+(noise(.45,21)*.040+noise(2.5,22)*.05)*np.float32(R); mpy=gy_+(noise(.45,23)*.040+noise(2.5,24)*.05)*np.float32(R); del gx_,gy_
    I,Th,Pe,Re,Bk=[lay(n) for n in('ink','thin','pencil','red','blk')]
    flow=1+.15*fract(6,31,3)+.10*noise(1.1,33); D=soak(I,mpx,mpy,Fb)*flow; D=np.clip(D*.90+np.clip(D-blur(D,.15),0,1)*.6,0,1.3)*(1-.75*worn); Dt=soak(Th,mpx,mpy,Fb,.04,.10,.50,.14)*np.clip(1+.32*fract(5,41,3),.3,1.5)*.72; Rd=soak(Re,mpx,mpy,Fb,.04,.10,.50,.14)*np.clip(1+.35*fract(5,43,3),.3,1.5)*.62
    B=soak(Bk,mpx,mpy,Fb,.05,.18,.55,.08)*(1+.10*fract(9,35,3)+.07*noise(1.3,36)); B=np.clip(B*.93+np.clip(B-blur(B,.22),0,1)*.75,0,1.35)*(1-.6*worn); halo=blur(D,.42)*.075+blur(D,1.4)*.03+blur(B,.5)*.09+blur(B,1.7)*.05
    Pn=Pe*np.clip(.62+.42*Fb,0,1.4)*np.clip(.95+.35*noise(3,45),.35,1.4); del mpx,mpy,I,Th,Re,Pe,Bk
    # ---- absorption: everything that darkens the paper is added up here (three colours), one exp at the end
    A=np.zeros((h_,W,3),np.float32)
    def add(k,v):
        for c in range(3): A[...,c]+=k*np.float32(v[c])
    edge=np.minimum(np.minimum(xx+.29,.29-xx),np.minimum(yy+.30,.30-yy))*1000                                  # mm to the edge
    add(-(.032*fract(70,51,4)+.020*fract(9,52,3)+.009*Fb+.010*noise(.5,53)+.012*noise(.22,56)),(1.,1.2,1.6)); add(np.exp(-np.clip(edge+6*fract(22,54,3),0,None)/13)*.50+np.exp(-np.clip(edge+2*fract(5,55,3),0,None)/3)*.35,(.36,.52,.74))
    def stain(c,r,seed,k,ring=.6):
        dd=np.hypot(xx-c[0],yy-c[1])*1000+r*.10*fract(r*.9,seed,3)+r*.025*noise(max(1.5,r*.1),seed+9); return k*(.35*sm(r,r*.72,dd)+ring*np.exp(-((dd-r*.985)/(.016*r+.30))**2)+.25*ring*np.exp(-((dd-r*.86)/(.05*r))**2))*(1+.35*fract(8,seed+3,3))
    st=stain((.19,-.10),46,61,.34)+stain((-.235,.17),36,62,.30)+stain((.085,.262),15,63,.22)+stain((-.055,-.300),27,64,.36)+stain((.104,.024),9,65,.22)
    st=st+spots[Y0:Y1]
    add(np.clip(st,0,2.5)+dirt*.16*(1+.5*nf),(.52,.78,1.08)); del st
    hair=hair_[Y0:Y1].astype(np.float32)/255; hai2=hai2_[Y0:Y1].astype(np.float32)/255; add(hair*.13-hai2*.10,(.8,1.1,1.5))
    # washes: thin water colour along the coast (sea green-blue), land ochre and rose
    sd_,ld_=up2(sea_d),up2(land_d); f12=2.2*fract(12,72,3); wv=1+.32*fract(14,71,4)+.10*Fb; sea_w=np.where(sd_>0,np.clip(np.exp(-sd_/7.5)*.95,0,1)*sm(13,8.5,sd_-f12)+np.exp(-((sd_-9.6-f12)/.5)**2)*.22,0)*sm(-.6,.5,sd_+.5*noise(3,73)-.3)*wv; add(np.clip(sea_w,0,2),(.60,.24,.17)); del sea_w
    sh=up2(np.where(LM==1,np.clip(slope*(.35+.75*np.clip(tone_,-.4,1)),0,.6),0)); land_w=np.where(ld_>0,.38*np.exp(-ld_/9)+.22,0)*sm(-.5,.6,ld_+.5*noise(3,74)-.3)*(1+.35*fract(18,75,4)+.10*Fb); add(np.clip(land_w,0,2),(.08,.27,.40)); add(np.clip(blur(sh,1.1),0,1)*sm(-.2,.8,ld_)*wv*.75,(.52,.68,.80)); del land_w,sh,sd_,ld_
    for w_,v in((lay('wash_r'),(.24,1.75,1.65)),(lay('wash_g'),(.95,.35,.75)),(lay('wash_o'),(.06,.36,1.15))): add(blur(w_,.12)*wv*.9,v)
    add(halo,(.9,1.5,2.0)); add(Dt,(1.15,1.62,2.05)); add(Rd,(.24,1.85,1.75)); add(Pn,(1.0,.97,.90)); add(D,(2.15,2.80,3.25)); add(B,(3.0,3.45,3.7)); del halo,Dt,Rd,Pn
    wl=worn*.9; col=np.exp(-A)*np.array([.800,.738,.608],np.float32); del A; col=col*(1-wl[...,None]*.75)+np.array([.77,.72,.61],np.float32)*(wl*.75)[...,None]; col*=(1-np.clip(crease,0,1)*.42*(1+.4*nf))[...,None]
    # ---- wax of the lantern candle: raised drops, paper round them soaked and darker
    wax=np.zeros((h_,W),np.float32); gl=np.zeros((h_,W),np.float32); wob_=1+.05*noise(3,111)
    for x_,y_,r in((.0965,-.0835,4.3),(.1035,-.0775,1.9),(.0900,-.0900,1.2),(-.0715,.0555,2.4),(.133,.115,3.4)):
        d_=np.hypot(xx-x_,yy-y_)*1000*wob_/r; wax=np.maximum(wax,.42*min(r/3,1.2)*np.sqrt(np.clip(1-np.clip(d_,0,1)**2.6,0,1))); gl=np.maximum(gl,sm(1.02,.93,d_)); col*=(1-.13*sm(1.75,1.2,d_+.08*fract(2,112,2)))[...,None]*np.stack([np.ones_like(d_),1-.05*sm(1.75,1.2,d_),1-.12*sm(1.75,1.2,d_)],-1)
    col=col*(1-gl[...,None]*.35)+np.array([.80,.66,.42],np.float32)*(gl*.35)[...,None]
    # ---- relief (mm): felt, single fibres, laid and chain lines of the paper mould, cockles, creases with cracks, ink a hair proud, wax
    laid=np.sin(2*math.pi*(yy*1000+.35*fract(30,81,2))/1.12)*.5+.5*np.exp(-(((xx*1000+.5*noise(40,82)+500)%25.5-12.7)/.42)**2)
    hgt=(.0125*Fb+.017*fract(1.3,83,3)+.0050*laid+.020*fract(7,84,3)+.016*(hair+hai2))*(1-.8*gl)+.010*np.clip(D,0,1)+.014*np.clip(B,0,1)-.050*np.clip(crease,0,1)*(1+.5*nf)+.030*worn*noise(.5,85)+wax; hgt=np.clip(hgt,-.16,.60)
    return col,hgt,gl
c8=np.empty((H,W,3),np.uint8); h16=np.empty((H,W),np.uint16); gl4=np.empty((H//4,W//4),np.uint8); lin=np.empty((H//4,W//4,3),np.float32); lo_,hi_=-.16,.60; MG=int(6.5*R)//4*4; NB=max(1,round(H/1500)); eb=[int(round(H/4*k/NB))*4 for k in range(NB)]+[H]
for b0,b1 in zip(eb[:-1],eb[1:]):
    Y0,Y1=max(0,b0-MG),min(H,b1+MG); col,hgt,gl=strip(); m=slice(b0-Y0,b1-Y0); col,hgt,gl=col[m],hgt[m],gl[m]; h16[b0:b1]=np.round((hgt-lo_)/(hi_-lo_)*65535).astype(np.uint16)
    for i in range(0,b1-b0,400): c8[b0+i:min(b0+i+400,b1)]=np.round(srgb(col[i:i+400])*255).astype(np.uint8)[...,::-1]
    r0,r1=b0//4,min(b1//4,H//4); n4=r1-r0; lin[r0:r1]=cv2.resize(col[:n4*4],(W//4,n4),interpolation=cv2.INTER_AREA); gl4[r0:r1]=np.round(cv2.resize(gl[:n4*4],(W//4,n4),interpolation=cv2.INTER_AREA)*255).astype(np.uint8); del col,hgt,gl; log('strip',b0,b1)
Y0,Y1=0,H; png=[cv2.IMWRITE_PNG_COMPRESSION,1]; cv2.imwrite(OUT+'/col.png',c8,png); cv2.imwrite(OUT+'/hgt.png',h16,png); cv2.imwrite(OUT+'/gls.png',gl4)
for k,nm in((1,'col_m'),(5,'col_s')): cv2.imwrite(f'{OUT}/{nm}.png',np.round(srgb(cv2.resize(lin,(W//4//k,H//4//k),interpolation=cv2.INTER_AREA))*255).astype(np.uint8)[...,::-1])
import resource; log('colour and relief written, peak memory GB',round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6,2)); del c8,h16
exec(open(HERE+'/line.py').read())
