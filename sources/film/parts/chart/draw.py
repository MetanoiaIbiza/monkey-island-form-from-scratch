# ---------- the plan of the sheet (metres). second part of bake.py
import hand
ROSE=np.array([.0585,-.036]); RR=.034; CART=np.array([-.092,-.012])
LINE=spline([START+[0,-.003],(-.0335,-.168),(-.0315,-.11),(-.020,-.05),(-.002,.01),(.012,.06),(.0180,.11),(.0165,.15),(.0125,.187),END],.0002)
FX,FY=.121,.046
land=np.load(HERE+'/land.npz'); M=land['M'].astype(np.float32); Q=land['Q'].astype(np.float32); lh,lw=M.shape; LK=2.                       # 2 px per mm
lx=(np.arange(lw)+.5)/LK/1000-.29; ly=.30-(np.arange(lh)+.5)/LK/1000; X2,Y2=np.meshgrid(lx,ly); M[(Y2>.03)|((X2>.0)&(Y2>-.172))]=0.; Q[Y2>.03]=0
n2=lambda c,s:noise(c,s,lw,lh,LK); Mn=M+.10*n2(5,1)*(M>.02)*(M<.98)+.06*n2(1.6,2)*(M>.02)*(M<.98); Mn=np.where(Y2>.03,0,Mn)
cg=contourpy.contour_generator(lx,ly,Mn); coast=[c for c in cg.lines(.5) if len(c)>12]
LM=np.zeros((lh,lw),np.uint8); LM[Mn>.5]=1; sea_d=ni.distance_transform_edt(LM==0)/LK; land_d=ni.distance_transform_edt(LM==1)/LK
def at2(F_,q): return ni.map_coordinates(F_,[(.30-np.asarray(q)[...,1])*1000*LK-.5,(np.asarray(q)[...,0]+.29)*1000*LK-.5],order=1,mode='nearest')
def at1(F_,q):
    r=(.30-q[1])*1000*LK-.5; c=(q[0]+.29)*1000*LK-.5; r=min(max(r,0),lh-1.001); c=min(max(c,0),lw-1.001); i,j=int(r),int(c); r-=i; c-=j; return float((F_[i,j]*(1-c)+F_[i,j+1]*c)*(1-r)+(F_[i+1,j]*(1-c)+F_[i+1,j+1]*c)*r)
ink,thin,pencil,red,blk=Layer(),Layer(),Layer(),Layer(),Layer()
OK_=6; occ=np.zeros((600*OK_,580*OK_),np.uint8)                          # what is taken already (6 px per mm)
def op(q): return ((q[0]+.29)*1000*OK_,(.30-q[1])*1000*OK_)
def block(x0,y0,x1,y1): a,b=op((x0,y1)),op((x1,y0)); occ[max(int(a[1]),0):int(b[1])+1,max(int(a[0]),0):int(b[0])+1]=255
def taken(q,r=0.):
    c=op(q); i,j=int(c[1]),int(c[0]); k=int(r*1000*OK_); return not(0<=i<occ.shape[0] and 0<=j<occ.shape[1]) or occ[max(i-k,0):i+k+1,max(j-k,0):j+k+1].any()
def label(t,at,size,font='FellEnglishIt.ttf',pad=.0008,guide=True,lay=None,**k):
    """name with its place kept free and two faint pencil lines the letters stand on"""
    f=ImageFont.truetype(f'{HERE}/fonts/{font}',200); w=f.getlength(t)/200*size*k.get('sx',1)+k.get('space',0)*len(t); a=dict(l=0,m=-.5,r=-1)[k.get('anchor','m')]*w/1000; rot=math.radians(k.get('rot',0)); c,s=math.cos(rot),math.sin(rot)
    for u in np.linspace(a,a+w/1000,max(3,int(w/3))): q=(at[0]+u*c,at[1]+u*s); block(q[0]-.0015-pad,q[1]-size*.00022-pad,q[0]+.0015+pad,q[1]+size*.00062+pad)
    if guide:
        for h in(0.,.00036*size): pencil.pen([(at[0]+(a-.002)*c-h*s,at[1]+(a-.002)*s+h*c),(at[0]+(a+w/1000+.003)*c-h*s,at[1]+(a+w/1000+.003)*s+h*c)],.13,nib=0,press=.3,d=95,shake=.02,taper=(3,6))
    write(lay or ink,t,at,size,font=font,**k)
N_=np.array([ri[1],up[1]]); na=math.atan2(N_[1],N_[0]); e=lambda a:np.array([math.cos(a),math.sin(a)])
log('plan')
# faint pencil grid for copying the older chart, only where he has finished
for v in np.arange(-.26,.29,.04):
    pencil.pen([(v,-.292),(v,.035)],.12,nib=0,press=.35,d=62,shake=.015,taper=(6,25),step=1.)
for v in np.arange(-.28,.03,.04): pencil.pen([(-.283,v),(.283,v)],.12,nib=0,press=.35,d=62,shake=.015,taper=(6,25),step=1.)
# ---- rhumb lines
def ruled(c,ang,r0,lay,w,d,pr=.12):
    en=e(ang); s=np.arange(r0,.75,.0005); q=np.asarray(c)+en*s[:,None]; ok=(np.abs(q[:,0])<.283)&(np.abs(q[:,1])<.292)&(at2(sea_d,q)>.7)&(np.hypot(*(q-END).T)>.040)&(np.hypot(*(q-ROSE).T)>RR+.0005)&~((np.abs(q[:,0]-CART[0])<.0365)&(np.abs(q[:,1]-CART[1])<.0235))
    k=np.flatnonzero(np.diff(np.r_[0,ok.astype(int),0])); fade=np.clip((np.hypot(*(q-END).T)-.040)/.03,.25,1)
    for a,b in zip(k[::2],k[1::2]):
        if b-a>12: lay.pen(q[a:b],w,nib=.1,press=pr,taper=(0,1.5),d=d*float(fade[a:b].mean()),step=1.2,shake=.02)
for i in range(32): ruled(ROSE,na-i*math.pi/16,RR+.001,(thin if i%2==0 else red),.21 if i%4==0 else .16,185 if i%4==0 else 150)
for c in((-.262,.262),(.268,.150),(.268,-.262),(-.262,-.262)):
    for i in range(32): ruled(c,na-i*math.pi/16,.004,(thin if i%2==0 else red),.15,112)
# ---- coast, water lines
for c in coast: ink.pen(c,.50,nib=.55,press=.25,taper=(0,0),d=248,shake=.03); q=resample(c,.0004); q=q+np.stack([wob(len(q),6),wob(len(q),6)],1)*.00007; ink.pen(q,.20,nib=.4,taper=(0,0),d=220)
sd=cv2.GaussianBlur(sea_d.astype(np.float32),(0,0),1.5); cw=contourpy.contour_generator(lx,ly,sd)
for k,(dd,w,dn) in enumerate(((1.0,.25,225),(2.05,.21,205),(3.3,.19,185),(4.9,.17,160),(6.9,.15,138),(9.3,.14,115))):
    for c in cw.lines(dd):
        if len(c)<10: continue
        c=resample(c,.0005); n=len(c); gap=wob(n,24)>-1.15+.12*k; ed=np.flatnonzero(np.diff(np.r_[0,gap.astype(int),0]))
        for a,b in zip(ed[::2],ed[1::2]):
            if b-a>8: thin.pen(c[a:b],w,nib=.35,press=.22,taper=(1.5,2.5),d=dn,shake=.07)
log('sea')
# ---- names first, so that nothing is drawn under them
label("Cala d'Hort",(-.031,-.2300),14.2); label('Cala Carbó',(.066,-.2385),8.2); label('Es Savinar',(-.128,-.118),10.5,rot=3); label('Cap des Jueu',(-.216,.004),8.2); label('Mar de Ponent',(.196,.058),20,space=1.4,rot=3,d=205); label('a Cala Vedella',(.176,-.262),8,rot=-34); label('Ses Roques',(.030,-.1505),5.2,rot=0); label('arena',(-.040,-.1815),4.6,font='Italianno.ttf',sy=1.1,guide=False); label('aigua dolça',(-.079,-.2575),5.6,font='Italianno.ttf',sy=1.1,guide=False)
for q in LINE[::20]: block(q[0]-.0022,q[1]-.0005,q[0]+.0022,q[1]+.0005)
block(CART[0]-.045,CART[1]-.030,CART[0]+.045,CART[1]+.031); block(ROSE[0]-RR-.008,ROSE[1]-RR-.008,ROSE[0]+RR+.008,ROSE[1]+RR+.009); block(-.120,.088,.112,.172); block(END[0]-.034,END[1]-.034,END[0]+.034,END[1]+.06)
# ---- houses, fields, tracks
def house(q,s=1.4,fl=1):
    m=lambda *v:np.asarray(q)+np.array(v,float)*[fl,1]*s/1000; f=[m(-1.3,0),m(1.3,0),m(1.3,1.7),m(-1.3,1.7),m(-1.3,0)]; ink.pen(f,.175,nib=.2,taper=(0,0),d=240,shake=.03); ink.pen([m(1.3,0),m(2.35,.5),m(2.35,2.15),m(1.3,1.7)],.16,nib=.2,taper=(0,0),d=235,shake=.03); ink.pen([m(-1.3,1.7),m(-.25,2.15),m(2.35,2.15)],.15,nib=.2,taper=(0,0),d=225,shake=.03)
    for u in np.arange(.16,1,.20): ink.pen([m(1.3+1.05*u,.5*u+.05),m(1.3+1.05*u,1.68+.45*u)],.115,nib=0,taper=(0,.2),d=215,shake=.02)
    ink.pen([m(-.25,0),m(-.25,.8)],.42*s/1.4,nib=0,taper=(0,0),d=245,shake=0); ink.pen([m(.62,.95),m(.62,1.22)],.3,nib=0,taper=(0,0),d=235,shake=0)
    for u in range(4): ink.pen([m(-1.5+u*.5,-.12-.10*u),m(.2+u*.75,-.12-.12*u)],.15,nib=0,taper=(.2,.6),d=170)
    block(q[0]-.0030*s/1.4*1.2,q[1]-.0012,q[0]+.0042*s/1.4,q[1]+.0040)
for q,s,f in(((-.0605,-.2462),1.55,1),((-.0535,-.2490),1.1,-1),((.0060,-.2585),1.5,-1),((-.0935,-.2235),1.3,1),((.0330,-.2700),1.35,1),((-.018,-.2790),1.25,-1),((-.145,-.150),1.3,1),((-.0830,-.1500),1.2,-1),((.090,-.262),1.2,1)): house(q,s,f)
def track(K,w=.0006):
    c=resample(spline(K),.0003); t=np.gradient(c,axis=0); t/=np.hypot(*t.T)[:,None]; nn=np.stack([-t[:,1],t[:,0]],1)*w
    for sg in(-1,1):
        q=c+nn*sg; i=0
        while i<len(q)-4: j=i+int(rng.uniform(4,7)); 
        # dashes
    for sg in(-1,1):
        pass
def track(K,w=.00055):
    c=resample(spline(K),.0003); t=np.gradient(c,axis=0); t/=np.hypot(*t.T)[:,None]; nn=np.stack([-t[:,1],t[:,0]],1)*w
    for sg in(-1,1):
        q=c+nn*sg; i=0
        while i<len(q)-4: j=min(i+int(rng.uniform(4,8)),len(q)); ink.pen(q[i:j],.17,nib=.2,taper=(.1,.3),d=205,shake=.03); i=j+int(rng.uniform(2,4))
    for v in c[::3]: block(v[0]-.0011,v[1]-.0011,v[0]+.0011,v[1]+.0011)
track([(-.0265,-.2085),(-.0205,-.2170),(-.0100,-.2215),(-.0035,-.2300),(-.0145,-.2400),(-.036,-.2425),(-.0560,-.2478)]); track([(-.0145,-.2400),(-.003,-.2480),(.0035,-.2600),(.010,-.2720),(.004,-.2850),(.008,-.2930)]); track([(-.0600,-.2480),(-.0780,-.2440),(-.0900,-.2290),(-.1000,-.2050),(-.112,-.18),(-.140,-.1530)]); track([(.0035,-.2600),(.022,-.2640),(.036,-.2715),(.060,-.268),(.0880,-.264)])
def field(c,w,h,rot,row=.95,kind=0):
    r=math.radians(rot); A=np.array([[math.cos(r),-math.sin(r)],[math.sin(r),math.cos(r)]])/1000; m=lambda x,y:np.asarray(c)+A@np.array([x,y]); b=[m(-w/2,-h/2),m(w/2,-h/2+.4),m(w/2-.3,h/2),m(-w/2+.4,h/2-.3),m(-w/2,-h/2)]; ink.pen(b,.17,nib=.3,taper=(0,0),d=205,shake=.07)
    for y in np.arange(-h/2+row*.7,h/2-row*.4,row):
        x=-w/2+.7
        while x<w/2-.9:
            l=rng.uniform(.35,.6) if kind==0 else rng.uniform(1.4,3.2); p=m(x,y+rng.normal(0,.05)); 
            if kind==0: ink.pen([p,p+A@np.array([.10,.42])],.17,nib=.2,taper=(0,.2),d=200,shake=0); ink.pen([p+A@np.array([-.16,.30]),p+A@np.array([.10,.48]),p+A@np.array([.34,.28])],.14,nib=.2,taper=(.1,.1),d=190,shake=0); x+=.98
            else: ink.pen([p,p+A@np.array([min(l,w/2-.5-x),0])],.14,nib=.2,taper=(.1,.4),d=170,shake=.03); x+=l+.35
    for u in np.linspace(-w/2,w/2,7):
        for v in np.linspace(-h/2,h/2,6): q=m(u,v); block(q[0]-.0012,q[1]-.0012,q[0]+.0012,q[1]+.0012)
for f in(((-.0720,-.2705),11,8,8,.95,0),((-.0590,-.2720),9,7,6,.9,1),((-.0450,-.2560),10,7,-10,.95,0),((.0190,-.2535),9,6.5,14,.95,0),((.0215,-.2800),11,7,-6,.9,1),((-.0320,-.2760),10,8,12,.95,0),((-.0360,-.2875),12,6,3,.9,1),((-.1080,-.2300),9,7,20,.95,0),((-.1550,-.1580),10,7,-14,.95,0)): field(*f)
# spring with a small channel
q=np.array([-.0885,-.2510]); a=np.linspace(0,2*math.pi,30); ink.pen(q+np.stack([np.cos(a)*.0009,np.sin(a)*.0007],1),.22,nib=0,taper=(0,0),d=240,shake=0); thin.pen(spline([q+[.001,0],q+[.004,.0012],q+[.0075,.0005],q+[.012,.0025]]),.25,d=220)
log('names, houses')
# ---- hachures: every stroke runs down the slope until it meets another one
Qs=ni.gaussian_filter(Q,1.5); Qs=Qs+.45*n2(9,7)+.25*n2(4,8); gy,gx=np.gradient(Qs); gy=-gy; g_=LK*1000/SC; SX,SY=gx*g_,gy*g_; slope=np.hypot(SX,SY); tone_=np.clip((SX*.62-SY*.78)/np.maximum(slope,1e-5),-1,1)                      # light from the upper left; tone_ > 0 means slope looks away from it
# ---- pines and junipers
def pine(q,s):
    """Aleppo pine: uneven round crown of small scallops, shaded on the right, short trunk, shadow on the ground"""
    q=np.asarray(q); c=q+np.array([rng.normal(.05,.12),2.35*s])/1000; n=int(rng.integers(6,9)); a0=rng.uniform(0,6.3); ex,ey=rng.uniform(.95,1.25)*s,rng.uniform(.66,.86)*s; o=[]
    for k in range(n):
        a=a0+2*math.pi*k/n; m=np.array([ex*math.cos(a),ey*math.sin(a)])*rng.uniform(.88,1.12); b=np.linspace(a-1.25,a+1.25,7); o.append(m+np.stack([np.cos(b)*.46*s,np.sin(b)*.40*s],1))
    o=np.concatenate(o); o=np.vstack([o,o[:2]]); ink.pen(c+o/1000,.175,nib=.45,d=240,shake=.03,taper=(.1,.5),press=.25)
    for k in range(6):
        u=-.55+.36*k+rng.normal(0,.05); x0=u*ex; y0=-ey*math.sqrt(max(1-min(abs(u),.95)**2,0))*.95; ink.pen([c+np.array([x0,y0])/1000,c+np.array([x0+.42*s,y0+(.55+.22*k*(k<4))*s*rng.uniform(.8,1.2)])/1000],.135,nib=0,d=232,shake=.02,taper=(0,.35))
    for k in range(2): b=rng.uniform(-.5,.2,2)*[ex,ey*1.2]; a=np.linspace(.4,2.6,6); ink.pen(c+(b+np.stack([np.cos(a)*.30*s,np.sin(a)*.24*s],1))/1000,.13,nib=.3,d=205,shake=.02)
    for dx in(-.13,.13): ink.pen([q+np.array([dx*1.5,0])/1000,q+np.array([dx*.8+.05,.8*s])/1000,c+np.array([dx*.8,-ey*.9])/1000],.15,nib=.1,taper=(0,0),d=242,shake=.02)
    for k in range(3): ink.pen([q+np.array([.10+.12*k,-.02-.17*k])/1000,q+np.array([(2.1-.45*k)*s,.10-.17*k])/1000],.135,nib=0,d=205-15*k,taper=(0,.9),shake=.03)
def savina(q,s):
    """juniper (Es Savinar = the place of junipers): a flame, dark on the right"""
    q=np.asarray(q); h=rng.uniform(2.6,3.4)*s; w=rng.uniform(.62,.80)*s; l=rng.normal(0,.16); f=lambda sx:[q+np.array(v)/1000 for v in((sx*.10,.35),(sx*w,.38*h),(sx*w*.62+l*.6,.72*h),(l,h))]
    ink.pen(spline(f(-1)),.15,nib=.3,d=238,shake=.05,taper=(0,.3)); ink.pen(spline(f(1)),.20,nib=.3,d=242,shake=.05,taper=(0,.3)); ink.pen([q,q+np.array([0,.4])/1000],.26,nib=0,taper=(0,0),d=242)
    for k in range(6): y=.45+k*h*.115; e=w*(1-.12*k); ink.pen([q+np.array([e*.92,y])/1000,q+np.array([e*.05+l*.3,y+.42*s])/1000],.13,nib=0,d=228,shake=.02,taper=(0,.3))
    for k in range(2): ink.pen([q+np.array([.08+.1*k,-.02-.16*k])/1000,q+np.array([(1.5-.4*k)*s,.08-.16*k])/1000],.13,nib=0,d=200,taper=(0,.7),shake=.03)
def bush(q,s):
    for k in range(3): o=q+np.array([(k-1)*.5*s,.1])/1000; a=np.linspace(.0,math.pi,8); ink.pen(o+np.stack([np.cos(a)*.42*s,np.sin(a)*.5*s],1)/1000,.14,nib=.3,d=215,shake=.04)
np_=0
for i in range(14000):
    q=np.array([rng.uniform(-.284,.18),rng.uniform(-.292,.0)]); dn=math.sin(q[0]*61+1)+math.sin(q[1]*74+2)+.8*math.sin(q[0]*33-q[1]*41)
    if at1(land_d,q)<2.2 or at1(slope,q)>.24 or dn+rng.normal(0,.6)<.45-1.1*(at1(slope,q)<.12) or taken(q+[0,.0015],.0023): continue
    if rng.uniform()<.86: s=rng.uniform(.88,1.18); (savina if (q[0]<-.075)*.6+.12>rng.uniform() else pine)(q,s); block(q[0]-.0017*s,q[1]-.0006,q[0]+.0021*s,q[1]+.0036*s)
    else: bush(q,1.); block(q[0]-.0010,q[1]-.0003,q[0]+.0010,q[1]+.0009)
    np_+=1
    if np_>330: break
log('trees',np_)
cnt=0; cand=[]; N1=300000; qx=rng.uniform(-.287,.205,N1); qy=rng.uniform(-.297,.012,N1); S_=at2(slope,np.stack([qx,qy],1)); L_ok=(at2(LM.astype(np.float32),np.stack([qx,qy],1))>.6)&(S_>.125)&(rng.uniform(0,1,N1)<np.clip((S_-.11)*5.,.03,1)); qx,qy,S_=qx[L_ok],qy[L_ok],S_[L_ok]; order=np.argsort(-at2(Qs,np.stack([qx,qy],1))+rng.uniform(0,26,len(qx)),kind='stable')
for o in order:
    q=(qx[o],qy[o]); s=S_[o]
    if taken(q): continue
    Lm=rng.uniform(1.6,4.6)*(.75+1.1*min(s,.6)); p=[np.array(q)]; tn=at1(tone_,q)
    while (len(p)-1)*.3<Lm:
        v=np.array([at1(SX,p[-1]),at1(SY,p[-1])]); m=math.hypot(*v)
        if m<.055: break
        nx=p[-1]-v/m*.0003
        if at1(LM,nx)<.45 or taken(nx): break
        p.append(nx)
    if len(p)*.3<1.05: continue
    p=np.array(p); sp=np.clip(.86-1.25*s-.12*tn,.27,.80); dark=.5+.5*tn; w=np.clip(.13+.42*s,.14,.36)*(.66+.62*dark)
    ink.pen(p,w,nib=.22,press=.14,taper=(.12,len(p)*.3*.72),d=int(np.clip(165+120*s+30*dark,150,246)),shake=.05,step=.3); cv2.polylines(occ,[np.round(np.array([op(v) for v in p])*16).astype(np.int32)],False,200,max(1,int(round(2*sp*OK_*.62))),shift=4); cnt+=1
log('hachures',cnt)
# edge of the cliffs: a broken line on top of the steep coast and rock teeth at the water
for c in coast:
    c=resample(c,.0003); i=0
    while i<len(c)-30:
        n_=int(rng.uniform(5,16)); q=c[i]; k_=at1(slope,q)
        if k_>.16: 
            t=c[min(i+3,len(c)-1)]-c[max(i-3,0)]; t/=max(np.hypot(*t),1e-9); nn=np.array([-t[1],t[0]]); nn*=1 if at1(land_d,q+nn*.001)>at1(land_d,q-nn*.001) else -1; l=rng.uniform(.6,1.7)*min(1,k_*2.2); ink.pen(spline([q,q+nn*l*.0006+t*rng.normal(0,.0002),q+nn*l*.001+t*rng.normal(0,.0003)]),.30,nib=.3,taper=(0,l*.7),d=245)
        i+=max(2,n_//3)
# ---- scale bar
y=-.1225; x0,x1=.010,.078; s=(x1-x0)/4; block(x0-.004,y-.011,x1+.005,y+.007)
for yy in(y,y-.0024): ink.pen([(x0,yy),(x1,yy)],.24,nib=0,taper=(0,0),d=235,shake=.03)
for i in range(5): ink.pen([(x0+i*s,y+.0013),(x0+i*s,y-.0026)],.24,nib=0,taper=(0,0),d=235,shake=.02)
for i in(0,2):
    for v in np.arange(.06,1,.055): ink.pen([(x0+(i+v)*s,y-.0002),(x0+(i+v-.03)*s,y-.0022)],.25,nib=0,taper=(0,.3),d=230,shake=.03)
for i,tx in enumerate(('0','250','500','750','1000')): write(ink,tx,(x0+i*s,y+.0024),5.2)
label('Varas Castellanas',((x0+x1)/2,y-.0084),7.0)
exec(open(HERE+'/rose.py').read())
exec(open(HERE+'/ship.py').read()); ship((-.0660,-.0900),1.25,1.5); block(-.0835,-.0955,-.0485,-.0715)
# ---- soundings
ns=0
for i in range(5200):
    q=np.array([rng.uniform(-.272,.272),rng.uniform(-.272,.278)]); d_=at1(sea_d,q); far_=d_>75 or q[1]>.06
    if d_<4 or taken(q,.0058 if not far_ else .010): continue
    dep=int(np.clip(2.5+33*(1-math.exp(-d_/62))+2.2*math.sin(q[0]*31+q[1]*17)+rng.normal(0,1.1),2,44)); write(ink,str(dep),q-[0,.0012],5.4*rng.uniform(.93,1.07),d=205); block(q[0]-.0045,q[1]-.0035,q[0]+.0045,q[1]+.0035); ns+=1
    if ns>330: break
# small crosses: rocks under water; anchor
for q in((.0215,-.1735),(.0255,-.1715),(.0085,-.1745),(.0600,-.1915),(.0560,-.1890)):
    for a in(0,math.pi/2): v=e(a+.2)*.0011; ink.pen([np.array(q)-v,np.array(q)+v],.22,nib=.2,d=225,taper=(.2,.3))
def anchor(q,s):
    m=lambda x,y:np.asarray(q)+np.array([x,y])*s/1000; ink.pen([m(0,-2),m(0,1.5)],.32,nib=0,taper=(0,0),d=240); a=np.linspace(0,2*math.pi,16); ink.pen(m(0,1.95)+np.stack([np.cos(a),np.sin(a)],1)*.45*s/1000,.2,nib=0,taper=(0,0),d=235); ink.pen([m(-1.0,1.05),m(1.0,1.05)],.3,nib=0,taper=(.2,.2),d=240); a=np.linspace(math.pi*1.12,math.pi*1.88,18); ink.pen(m(0,-.35)+np.stack([np.cos(a),np.sin(a)],1)*1.65*s/1000,.34,nib=.2,taper=(.5,.5),d=245)
    for sx in(-1,1): ink.pen([m(sx*1.95,-.55),m(sx*1.5,-.95),m(sx*1.15,-.72)],.26,nib=0,d=240,taper=(.1,.1))
anchor((-.0130,-.1905),1.15); anchor((.0820,-.2085),.9)
log('soundings',ns)
# ---- the empty place: pencil circle, axes, bearings
for r_,d_,w_,a0,a1 in((.0275,250,.44,.4,2*math.pi+.75),(.0269,195,.30,2,2*math.pi+1.4)): a=np.linspace(a0,a1,300); pencil.pen(END+r_*np.stack([np.cos(a)*1.004,np.sin(a)],1)+([.0004,.0001] if r_<.027 else 0),w_,nib=0,press=.3,d=d_,shake=.02,taper=(3,8))
for tgt,l0,l1,d_ in((to_sheet(38.8711,1.2236),-.050,.082,235),((-.101,-.073),-.046,.040,210),((.112,-.225),-.048,.040,210),((.29,.13),-.040,.085,220)):
    v=(np.asarray(tgt)-END); v/=np.hypot(*v); pencil.pen([END+v*l0,END+v*l1],.33,nib=0,press=.35,d=d_,shake=.015,taper=(9,16))
for a in np.arange(0,2*math.pi,math.pi/18): pencil.pen([END+e(a)*.0275,END+e(a)*(.0290 if round(a*18/math.pi)%3 else .0303)],.2,nib=0,d=150,taper=(0,.4))
# ---- the four words
hand.words(blk,P,spline,[('El guardián',(-.1125,.1180),1.),('te espera',(.0290,.1200),1.)],9.75,2.05,rot=1.2)
log('words')
exec(open(HERE+'/paper.py').read())
