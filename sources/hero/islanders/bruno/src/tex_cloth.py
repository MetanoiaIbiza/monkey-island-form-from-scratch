# tex_cloth.py : colour and normal picture of all clothes and props (atlas.py): folds baked from the fine draped cloth, linen, seams, yoke, buttons, pockets, many paint stains, sash, neckerchief, beret, trousers, shoes, palette with its colours, brush -> wip/cloth_base.npy; with the shade of cloth_ao.py -> tex/cloth.png, tex/cloth_n.png
from garm import *; import atlas as at_; from atlas import SHARE,back,mem,SHU
import cloth_ao
if not os.path.exists(A+'/wip/cloth_ao.npy') or os.path.getmtime(A+'/wip/cloth_ao.npy')<os.path.getmtime(A+'/wip/atlas.npz'): cloth_ao.bake()             # the shade belongs to the layout of the atlas
import time; t0=time.time(); Z=dict(np.load(A+'/wip/atlas.npz')); names=[str(n) for n in Z['names']]; tr,box,rect=Z['tr'],Z['box'],Z['rect']; R0=1024; SS=2; R=R0*SS; log=lambda *a:print(f'{time.time()-t0:5.1f}s',*a,flush=True); ss=sstep
def to01(i,uv): ox,oy,rot,d,u0,v0=tr[i]; p=(uv-[u0,v0])*d; p=p if not rot else np.stack([(box[i,3]-v0)*d-p[...,1],p[...,0]],-1); return (p+[ox,oy])/R0
# ---------------------------------------------------------------- pattern coordinates (metres) of every texel
yy,xx=np.mgrid[0:R,0:R]; X_=(xx+.5)/SS; Y_=R0-(yy+.5)/SS; pid=np.full((R,R),-1); U=np.zeros((R,R)); V=np.zeros((R,R)); PX=np.ones((R,R))*1e-3
for i in range(len(names)):
    x,y,a,b,rot=rect[i].astype(int)
    if a==0: continue
    sl=(slice(R-(y+b)*SS,R-y*SS),slice(x*SS,(x+a)*SS)); ox,oy,rot,d,u0,v0=tr[i]; p,q=X_[sl]-ox,Y_[sl]-oy; pid[sl]=i; PX[sl]=1/d/SS
    if rot: U[sl],V[sl]=q/d+u0,(box[i,3]-v0)-p/d+v0
    else: U[sl],V[sl]=p/d+u0,q/d+v0
ROT=np.where(pid>=0,tr[np.maximum(pid,0),2]>0,False); G=lambda n:np.isin(pid,[i for i,m in enumerate(names) if m.startswith(n)])
def noise(sv,su,seed):
    """noise with the grain sizes su, sv (texels of the 2048 picture) along the pattern directions u and v"""
    w=np.random.default_rng(seed).standard_normal((R,R)).astype('f4'); a=gaussian_filter(w,(sv,su),mode='wrap'); b=gaussian_filter(w,(su,sv),mode='wrap'); a/=a.std(); b/=b.std(); return np.where(ROT,b,a)
n_big,n_mid,n_fine=noise(60,60,1),noise(16,16,2),noise(3,3,3); slub_u,slub_v=noise(1.0,16,4),noise(16,1.0,5); grain=noise(.8,.8,6); str_u,str_v=noise(2.5,60,7),noise(60,2.5,8)
# ---------------------------------------------------------------- bake of the folds
at=[]
for g in at_.CL:
    d=dict(np.load(A+f'/wip/lo_{g}.npz')); nm=[str(n) for n in d['pieces']]; uv=np.zeros(d['TU'].shape); ok=np.zeros(len(d['T']),bool)
    for k,n in enumerate(nm):
        q=g+'/'+back.get(n,n)
        if q in names and mem(n)==0 and rect[names.index(q)][2]>0: m=d['TP']==k; uv[m]=to01(names.index(q),d['TU'][m]+[SHU.get(n,0.),0]); ok|=m
    at.append((uv[ok],d['N'][ok],d['V'][d['T'][ok]],d['TK'][ok]))
hU,hN,hP,hK=[np.concatenate(q) for q in zip(*at)]; lo=Z['ME']==0; lP,lN,lU=Z['V'][Z['T'][lo]],Z['N'][lo],Z['TU'][lo]; nm_,ok=bake_normal(hP,hN,hU,lP,lN,lU,R); nm_[G('palette')|G('brush')]=[0,0,1]; nm_[...,2]=np.maximum(nm_[...,2],.3); nm_=nrm(nm_); nm_[~ok]=[0,0,1]; nm_,_=dilate(nm_,ok,8); log('folds baked')
_,edge_,_=raster(hU[hK==1],hN[hK==1],R); ED=np.full((R,R),1.)                                                # distance to the next hem (m)
for i in range(len(names)):
    x,y,a,b,_r=rect[i].astype(int)
    if a: sl=(slice(R-(y+b)*SS,R-y*SS),slice(x*SS,(x+a)*SS)); e=edge_[sl]; ED[sl]=distance_transform_edt(~e)*PX[sl] if e.any() else 1.
mix=lambda c,to,m:c+(np.array(to,'f8')/255-c)*np.clip(m,0,1)[...,None]; col=np.ones((R,R,3))*.5; hgt=np.zeros((R,R)); hat=lambda d,w:np.exp(-(d/w)**2); flat=lambda rgb:np.ones((R,R,3))*np.array(rgb)/255.
def box_sd(u,v,cu,cv,hu,hv,rot=0.): a=math.radians(rot); p,q=(u-cu)*math.cos(a)+(v-cv)*math.sin(a),-(u-cu)*math.sin(a)+(v-cv)*math.cos(a); dx,dy=np.abs(p)-hu,np.abs(q)-hv; return np.where((dx>0)&(dy>0),np.hypot(np.maximum(dx,0),np.maximum(dy,0)),np.maximum(dx,dy)),p,q
def stitch(d,t,w=.0009,pitch=.0075): return hat(d,w)*ss(.0,.25,np.sin(2*np.pi*t/pitch)+.55)
def put(m,c): col[m]=c[m]
# ---------------------------------------------------------------- paint: everything he spilled. colours of his palette
PIG=dict(ultra=(38,56,138),cerul=(62,128,176),ochre=(196,140,52),sienna=(140,68,38),verm=(192,58,38),virid=(36,104,84),white=(240,236,224),rose=(206,132,122),olive=(112,116,54),sky=(150,186,206),yellow=(226,184,72))
class Paint:
    """stains in the pattern coordinates (u,v) of one piece; keeps colour, cover and thickness and lays them over the cloth at the end"""
    def __init__(s,m,u,v): s.i=np.flatnonzero(m.ravel()); s.u,s.v=u.ravel()[s.i],v.ravel()[s.i]; s.px=PX.ravel()[s.i]; s.c=np.zeros((len(s.i),3)); s.a=np.zeros(len(s.i)); s.h=np.zeros(len(s.i)); s.g=grain.ravel()[s.i]; s.su=slub_u.ravel()[s.i]+slub_v.ravel()[s.i]
    def lay(s,k,a,c,h=0.):
        a=np.clip(a,0,1); c=np.asarray(c,float)/255; c=np.broadcast_to(c,(len(a),3)); A_=s.a[k]; n=a+A_*(1-a); s.c[k]=np.where(n[:,None]>1e-6,(c*a[:,None]+s.c[k]*(A_*(1-a))[:,None])/np.maximum(n,1e-6)[:,None],s.c[k]); s.a[k]=n; s.h[k]=s.h[k]*(1-a)+a*h
    def near(s,u,v,r): return np.flatnonzero((np.abs(s.u-u)<r)&(np.abs(s.v-v)<r))
    def blob(s,u,v,r,c,rng,thick=.00035,op=.96,lob=.22):
        k=s.near(u,v,r*1.7); 
        if not len(k): return
        x,y=s.u[k]-u,s.v[k]-v; t=np.arctan2(y,x); p=rng.uniform(0,6.3,4); q=r*(1+lob*np.sin(2*t+p[0])+lob*.7*np.sin(3*t+p[1])+lob*.45*np.sin(5*t+p[2])+lob*.25*np.sin(8*t+p[3])); d=np.hypot(x,y)-q; w=np.maximum(s.px[k],.0004); a=op*ss(w,-w,d+.0004*s.g[k]); s.lay(k,a,np.array(c)*(1-.12*ss(-.0025,0,d))[:,None],thick*(.55+.45*ss(-.0022,-.0006,d)))
    def drip(s,u,v,l,w,c,rng):
        s.blob(u,v,w*1.5,c,rng); k=np.flatnonzero((np.abs(s.u-u)<w*2+.004)&(s.v<v)&(s.v>v-l-.006)); x=s.u[k]-u-.0012*np.sin((s.v[k]-v)*160); t=(v-s.v[k])/l; q=w*(.75-.35*t); s.lay(k,.95*ss(.0005,-.0005,np.abs(x)-q)*(t<1),c,.0003); s.blob(u-.0012*math.sin(-l*160),v-l,w*.85,c,rng)
    def wipe(s,u0,v0,ang,l,w,c,rng,c2=None,dry=1.,op=.95,bend=0.):
        """a brush wiped off on the cloth: streaks of bristles that run dry towards the end"""
        a=math.radians(ang); r=max(l,w)*.75+.01; cu,cv=u0+math.cos(a)*l/2,v0+math.sin(a)*l/2; k=s.near(cu,cv,r); 
        if not len(k): return
        x,y=s.u[k]-u0,s.v[k]-v0; t=(x*math.cos(a)+y*math.sin(a))/l; q=(-x*math.sin(a)+y*math.cos(a))-bend*l*t*t; e=q/(w/2); n=int(w/.0011)+3; st=gaussian_filter1d(rng.standard_normal(n+8),.7); st/=st.std(); sn=np.interp((e+1)/2*n,np.arange(n+8),st); fr=.50+.16*sn-.10*np.abs(e)**2; bg=.03*np.interp((e+1)/2*n*.5,np.arange(n+8),st); inside=ss(1.0,.93,np.abs(e+.05*np.sin(t*9)))*ss(bg-.015,bg+.03,t); run=ss(fr+.55/dry,fr-.10,t+.05*s.su[k]*t+.04*s.g[k]*t); al=op*inside*run; cc=np.array(c,float)[None]*(1+.05*sn)[:,None]
        if c2 is not None: m=ss(-.4,.5,sn+.8*e*rng.choice([-1,1])); cc=cc*(1-m[:,None])+np.array(c2,float)[None]*m[:,None]
        s.lay(k,al,np.clip(cc,0,255),.00028*(.5+.5*np.clip(sn,-1,1)))
    def hand(s,u,v,ang,cols,rng,n=4,l=.10,op=.9):
        """wiped off fingers: parallel tracks, the middle one longest"""
        a=math.radians(ang); 
        for i in range(n):
            o=(i-(n-1)/2)*.0195; L=l*(1-.13*abs(i-1.3))*rng.uniform(.85,1.1); s.wipe(u-math.sin(a)*o+math.cos(a)*rng.uniform(-.006,.006),v+math.cos(a)*o+math.sin(a)*rng.uniform(-.006,.006),ang+(i-1.5)*2.4,L,.0125,cols[i%len(cols)],rng,dry=.75,op=op*rng.uniform(.75,1.),bend=.05)
    def smear(s,u,v,ru,rv,ang,c,op,seed):
        a=math.radians(ang); k=s.near(u,v,max(ru,rv)*1.6); x,y=s.u[k]-u,s.v[k]-v; p,q=(x*math.cos(a)+y*math.sin(a))/ru,(-x*math.sin(a)+y*math.cos(a))/rv; d=np.hypot(p,q); nz=n_mid.ravel()[s.i[k]]*.22+n_fine.ravel()[s.i[k]]*.10+.10*s.su[k]; s.lay(k,op*ss(1.15,.35,d+nz*.6)*(.70+.30*np.clip(.5+nz,0,1)),c,.00006)
    def spray(s,u,v,su,sv,n,cols,rng,r=(.0007,.0024)):
        for i in range(n): q=rng.normal(0,1,2); s.blob(u+q[0]*su,v+q[1]*sv,rng.uniform(*r)*(1.9 if rng.random()<.10 else 1),cols[rng.integers(len(cols))],rng,thick=.0002,lob=.12)
    def over(s,c):
        """lays the paint over the cloth colour c"""
        f=c.reshape(-1,3); a=(s.a*(1-.10*np.clip(-s.su,0,1.5)))[:,None]; f[s.i]=f[s.i]*(1-a)+s.c*(1+.035*s.g+.02*s.su)[:,None]*a; hgt.reshape(-1)[s.i]+=s.h; return c
from scipy.ndimage import gaussian_filter1d
P=PIG; pick=lambda *n:[P[k] for k in n]
# ---------------------------------------------------------------- smock: strong pale linen, often washed
m=G('smock'); c=flat((213,204,182)); c*=(1+.018*slub_u+.018*slub_v+.018*grain+.035*n_big+.022*n_mid)[...,None]; c=mix(c,(186,170,136),.24*ss(.4,1.9,n_big)+.12*ss(.6,2.,n_mid)); hgt+=m*(.000040*slub_u+.000040*slub_v+.00003*grain)
F=G('smock/Fl')|G('smock/Fr'); Bk=G('smock/Bl')|G('smock/Br'); FB=F|Bk; Ub=np.where(Bk,U-1.3,U); Sl,Sr=G('smock/Sl'),G('smock/Sr'); SL=Sl|Sr; Us=np.where(Sl,U-2.6,U-3.2)
c=mix(c,(158,140,108),.42*(FB)*ss(.60,.455,V)*(.65+.35*np.clip(n_mid,-1,1))); c=mix(c,(170,150,116),.45*SL*ss(.78,.70,V)*(.7+.3*np.clip(n_mid,-1,1))); c=mix(c,(186,164,126),.35*G('smock/N')); c=mix(c,(190,172,138),.30*FB*ss(1.50,1.58,V))                                                    # hem, cuffs, collar carry the dirt of years
yk=np.where(F,1.452-.10*np.abs(Ub),1.462-.02*np.abs(Ub)); dy=V-yk; c*=(1-FB*(.26*hat(dy+.0008,.0013)))[...,None]; c=mix(c,(150,132,98),FB*.60*stitch(dy-.0048,Ub,.0007,.0058)); gat=FB*np.exp(-np.clip(-dy,0,1)/.034)*(dy<0)*ss(.02,.05,np.abs(Ub)); hgt+=FB*.0008*ss(-.0007,.0009,dy)*ss(.05,.03,dy)+gat*.00055*np.clip(str_v,-1.6,1.6); c*=(1+.05*gat*np.clip(str_v,-1.5,1.5))[...,None]      # yoke, gathers below it
sd=np.abs(U)-.0165; pl=F*ss(1.085,1.095,V); c*=(1-pl*.30*hat(sd-.0012,.0010))[...,None]; c=mix(c,(150,132,98),pl*.60*stitch(np.abs(U)-.0132,V,.0007,.0058)); hgt+=pl*.0010*ss(.0006,-.0008,sd)                                               # button strip
for zb in (1.132,1.208,1.284,1.360,1.436): r_=np.hypot(U,V-zb); c=mix(c,(96,80,60),pl*.55*ss(.0092,.0064,np.hypot(U,V-zb+.0012))); c=mix(c,(206,186,150),pl*ss(.0066,.0059,r_)); c=mix(c,(164,138,100),pl*.7*hat(r_-.0048,.0009)); c=mix(c,(70,54,40),pl*ss(.0011,.0006,np.minimum(np.hypot(np.abs(U)-.0017,V-zb-.0017),np.hypot(np.abs(U)-.0017,V-zb+.0017)))); hgt+=pl*(.0016*ss(.0066,.0052,r_)-.0005*ss(.0042,.0030,r_))
for sx in (-1,1):                                                    # patch pockets on the skirt
    sd,p,q=box_sd(Ub*sx,V,.150,.862,.066,.074,2.); f=F*(Ub*sx>0); c*=(1-f*.30*hat(sd-.0010,.0013))[...,None]; c=mix(c,(150,132,98),f*.60*np.maximum(stitch(sd+.0040,p+q,.0007,.0058)*(q<.066),stitch(q-.056,p,.0007,.0058)*(sd<-.002))); c*=(1-f*.34*hat(q-.0755,.0030)*ss(.066,.060,np.abs(p)))[...,None]; c=mix(c,(176,156,120),f*.30*ss(.045,.074,q)*ss(0,-.004,sd)); hgt+=f*(.0009*ss(.0010,-.0010,sd)+.0004*ss(.055,.057,q)*(sd<0))
cu=SL*ss(.7265,.7255,V); c*=(1-SL*.26*hat(V-.7268,.0013))[...,None]; c=mix(c,(150,132,98),SL*.6*stitch(V-.7225,Us,.0007,.0058)); gs=SL*ss(.7268,.730,V)*np.exp(-np.clip(V-.7268,0,1)/.05); hgt+=cu*.0007+gs*.00060*np.clip(str_v,-1.6,1.6); c*=(1+.05*gs*np.clip(str_v,-1.5,1.5))[...,None]                                                    # cuffs with gathers
c=mix(c,(150,132,98),.50*FB*stitch(ED-.0125,U,.0008,.0062)); c*=(1-.12*FB*hat(ED-.0150,.0016))[...,None]
rng=np.random.default_rng(21); Q=Paint(F,U,V); old=[(-.19,.80,.10,.13,80,'ultra',.17),(.12,1.24,.09,.06,20,'ochre',.20),(-.06,.62,.11,.07,10,'olive',.16),(.20,.66,.07,.10,70,'rose',.18),(-.17,1.24,.06,.09,60,'cerul',.15),(.06,.93,.10,.05,0,'sienna',.14)]
for i,(u,v,a,b,g,k,o_) in enumerate(old): Q.smear(u,v,a,b,g,P[k],o_,i)
Q.smear(.215,1.165,.085,.026,6,P['cerul'],.55,1); Q.smear(.185,1.150,.060,.016,4,P['white'],.55,2); Q.smear(.235,1.180,.045,.012,8,P['verm'],.50,3)                                                              # where the edge of the palette rubs on him
AL=list(PIG)
def wipes(Q,n,u,v,su,sv,ang,sa,l,w,seed,ops=(.35,.97)):
    """many wiped brushes one over the other: the old ones pale, the last ones strong"""
    r=np.random.default_rng(seed)
    for i in range(n): k,k2=AL[r.integers(len(AL))],AL[r.integers(len(AL))]; q=i/max(n-1,1); Q.wipe(u+r.normal(0,su),v+r.normal(0,sv),ang+r.normal(0,sa),r.uniform(*l),r.uniform(*w),P[k],rng,P[k2] if r.random()<.7 else None,dry=r.uniform(.8,1.2),op=ops[0]+(ops[1]-ops[0])*q**.7)
Q.smear(-.165,.915,.075,.085,85,P['ultra'],.30,9); Q.smear(-.135,.950,.050,.060,70,P['ochre'],.26,10)
wipes(Q,17,-.165,.990,.043,.026,-95,9,(.060,.135),(.017,.030),5); wipes(Q,5,-.255,.840,.022,.050,-88,12,(.05,.10),(.016,.024),6); wipes(Q,4,.215,.800,.030,.060,-92,14,(.05,.09),(.015,.022),7,(.3,.8))
for u,v,g,l,w,k,k2 in ((-.120,.660,-100,.070,.020,'ultra','cerul'),(-.040,.905,-76,.070,.020,'olive','yellow'),(.085,.690,-95,.060,.018,'rose','white')): Q.wipe(u,v,g,l,w,P[k],rng,P[k2])
Q.hand(-.225,1.215,-68,pick('cerul','ultra','cerul','sky'),rng,4,.085,.9); Q.hand(.105,.950,-104,pick('rose','verm','ochre'),rng,3,.095,.9); Q.hand(-.085,1.405,-60,pick('ochre','sienna'),rng,2,.050,.85); Q.hand(.150,.905,-88,pick('ultra','virid','ultra','cerul'),rng,4,.075,.85)
Q.blob(.070,1.300,.0085,P['verm'],rng); Q.drip(.062,1.255,.040,.0024,P['verm'],rng); Q.blob(-.050,1.180,.0100,P['white'],rng); Q.blob(.120,1.380,.0055,P['cerul'],rng); Q.blob(-.140,1.330,.0060,P['white'],rng); Q.drip(.030,.880,.055,.0026,P['ultra'],rng); Q.drip(-.020,.740,.045,.0024,P['ochre'],rng); Q.blob(.235,.780,.0120,P['ochre'],rng); Q.blob(.180,.600,.0095,P['white'],rng); Q.blob(.050,.580,.0080,P['virid'],rng); Q.drip(.260,.700,.060,.0026,P['cerul'],rng)
al_=list(P.values()); Q.spray(.0,1.20,.13,.09,60,al_,rng); Q.spray(-.05,.75,.16,.15,120,al_,rng); Q.spray(.15,.62,.10,.10,45,al_,rng); Q.spray(.03,1.42,.07,.05,16,al_,rng,(.0006,.0018)); c=Q.over(c)
Q=Paint(Bk,Ub,V); Q.smear(-.16,.86,.09,.12,85,P['ultra'],.16,7); Q.hand(-.200,.960,-84,pick('sienna','ochre','sienna','rose'),rng,4,.105,.85); Q.wipe(-.275,.840,-90,.10,.024,P['cerul'],rng,P['white']); Q.blob(.080,1.240,.0060,P['white'],rng); Q.spray(-.12,.75,.12,.14,45,al_,rng); Q.spray(.12,.60,.12,.08,18,al_,rng); c=Q.over(c)
Q=Paint(Sl,U-2.6,V)                                                   # left arm: the brush is wiped off on it while he paints
Q.smear(-.045,.850,.075,.055,0,P['ultra'],.24,12); wipes(Q,13,-.090,.860,.028,.040,4,12,(.055,.100),(.015,.026),11)
Q.smear(.02,.722,.12,.020,0,P['cerul'],.40,4); Q.blob(-.090,1.020,.0080,P['ochre'],rng); Q.blob(.040,1.080,.0050,P['white'],rng); Q.spray(.0,.90,.09,.10,60,al_,rng); c=Q.over(c)
Q=Paint(Sr,U-3.2,V); Q.smear(-.03,.720,.14,.022,0,P['ochre'],.42,5); Q.smear(.06,.735,.06,.018,10,P['ultra'],.45,6); Q.wipe(.055,.960,-70,.08,.020,P['rose'],rng,P['white']); Q.hand(-.070,1.105,-80,pick('ultra','ultra','sky'),rng,3,.060,.8); Q.blob(.020,.850,.0085,P['white'],rng); Q.blob(-.050,.800,.0060,P['verm'],rng); Q.spray(.0,.86,.10,.10,60,al_,rng); c=Q.over(c); put(m,c); log('smock')
# ---------------------------------------------------------------- sash: red wool band wound several times (u = way round the waist from the knot over his left hip, 0.944 m; the waves fit together there)
m=G('sash'); c=flat((150,30,28)); c*=(1+.05*grain+.07*str_u+.05*slub_v+.05*n_big)[...,None]; b=G('sash/band'); vv=V+.006*np.sin(U*6.656)+.004*np.sin(U*19.97+1); wr=(vv/.027)%1; c*=(1-b*(.42*ss(.16,.0,wr)+.10*ss(.84,1.,wr)))[...,None]; c=mix(c,(182,52,42),b*.30*hat(wr-.72,.15)); hgt+=b*(.0018*ss(.0,.35,wr)*ss(1.02,.80,wr)+.0004*str_u); e=G('sash/end'); c=mix(c,(108,20,22),e*.5*(np.sin(2*np.pi*V/.034)>.86)); c=mix(c,(206,150,82),e*.8*(hat(V+.262,.0035)+hat(V+.247,.0025))); hgt+=e*(.0003*np.sin(2*np.pi*U/.0042)); c=mix(c,(112,20,20),(e|G('sash/knot'))*.45*ss(.6,1.8,str_v))
Q=Paint(b,U,V); Q.hand(.698,-.022,-76,pick('ultra','sky','ultra'),rng,3,.045,.8); Q.wipe(.758,-.03,-60,.04,.018,P['ochre'],rng,P['yellow'],op=.85); Q.blob(.895,-.05,.0050,P['white'],rng); Q.blob(.068,-.035,.0035,P['cerul'],rng); Q.spray(.90,-.05,.12,.015,12,pick('white','sky','ochre'),rng); c=Q.over(c); Q=Paint(e,U,V); Q.spray(.035,-.16,.018,.08,7,pick('white','ochre','sky'),rng); c=Q.over(c); put(m,c)
# ---------------------------------------------------------------- neckerchief: thin cotton, deep blue green with small pale dots, faded on the ridges
m=G('kerchief'); c=flat((30,82,98)); c*=(1+.04*grain+.05*slub_u+.05*slub_v+.08*n_big+.05*n_mid)[...,None]; c=mix(c,(74,128,138),.35*ss(.2,1.8,n_mid+.5*n_big)); g_=.0125; ru=np.round(V/(g_*.87)); du=U-g_*np.where(ru%2==0,np.round(U/g_),np.round(U/g_-.5)+.5); dv=V-ru*g_*.87; dt=np.hypot(du,dv); c=mix(c,(214,206,184),.80*ss(.0019,.0012,dt)*(.8+.2*np.clip(n_fine,-1,1))); c=mix(c,(18,48,60),.45*ss(.5,1.8,-n_mid)); hgt+=m*(.00004*slub_u+.00004*slub_v); e=G('kerchief/end'); c=mix(c,(20,54,66),e*.5*hat(np.abs(U)-.020,.003)); Q=Paint(e,U,V); Q.blob(.006,-.070,.0034,P['ochre'],rng); Q.spray(0,-.06,.012,.03,4,pick('ochre','rose'),rng); c=Q.over(c); put(m,c)
# ---------------------------------------------------------------- beret: thick black felt, brownish where the sun has been, lint and two specks of paint
m=G('beret'); c=flat((30,29,31)); fz=noise(1.4,1.4,15); c*=(1+.12*grain+.12*fz+.10*n_mid)[...,None]; r_=np.hypot(U,V); cr=G('beret/crown'); c=mix(c,(58,51,47),cr*.35*ss(.4,1.7,n_big+.5*n_mid)); c=mix(c,(52,48,46),cr*.30*hat(r_-.150,.030)); lint=noise(1.0,1.0,16); c=mix(c,(120,116,110),.35*ss(2.6,3.4,lint)); bd=G('beret/band'); c=mix(c,(20,19,21),bd*.55); c*=(1-bd*.35*hat(V-.027,.0025))[...,None]; hgt+=m*(.00010*fz+.00006*grain); Q=Paint(cr,U,V); Q.blob(.105,-.085,.0042,P['white'],rng); Q.blob(-.060,-.130,.0030,P['cerul'],rng); Q.blob(.120,-.060,.0018,P['white'],rng); c=Q.over(c); put(m,c)
# ---------------------------------------------------------------- trousers: dark blue grey drill, worn, spattered below the hem of the smock
m=G('legs'); c=flat((62,65,76)); tw=np.sin(2*np.pi*(U*.8+V)/.0050); c*=(1+.05*grain+.035*slub_v+.035*slub_u+.09*n_big+.06*n_mid+.03*tw)[...,None]; c=mix(c,(98,99,106),.30*ss(.1,1.6,n_mid+n_big)*hat(np.abs(U)-.0,.10)); c=mix(c,(122,112,94),.40*ss(.150,.090,V)); c=mix(c,(112,110,108),.50*hat(ED,.0035)); c=mix(c,(134,130,124),.5*stitch(ED-.012,U,.0009,.008)); hgt+=m*(.00010*tw+.00012*slub_v-.0004*hat(ED-.012,.0018)); Q=Paint(m,U,V); Q.spray(0,.28,.12,.13,70,al_,rng,(.0010,.0032)); Q.blob(.118,.250,.0045,P['ochre'],rng); Q.blob(-.112,.390,.0050,P['white'],rng); c=Q.over(c); put(m,c)
# ---------------------------------------------------------------- shoes: brown leather that has seen better days, drops of paint
m=G('shoes'); c=flat((104,66,42)); c*=(1+.07*n_fine+.10*n_mid+.10*n_big+.03*grain)[...,None]; c=mix(c,(148,108,76),.55*ss(.5,1.9,n_mid+.4*n_fine)); t_=G('shoes/toe'); c=mix(c,(132,92,62),t_*.55*ss(.235,.290,U)); c*=(1-t_*.35*ss(.45,1.,np.abs(np.sin(U*150+.6*n_mid)))*hat(U-.205,.016))[...,None]; hgt+=t_*.0006*np.sin(U*150+.6*n_mid)*hat(U-.205,.018)+m*.00006*n_fine; qv=G('shoes/quarter'); c=mix(c,(52,34,24),qv*.6*ss(.070,.078,V)); c=mix(c,(176,140,100),qv*.5*stitch(V-.066,U,.0008,.0055)); so=G('shoes/sole'); c2=flat((66,48,36))*(1+.10*n_fine+.10*str_u)[...,None]; c2=mix(c2,(150,120,86),.5*stitch(V+.004,U,.0010,.0075)); c=np.where(so[...,None],c2,c); sk=G('shoes/sock'); c3=flat((128,94,54))*(1+.10*np.sin(2*np.pi*U/.0045)+.05*grain+.05*n_mid)[...,None]; c=np.where(sk[...,None],c3,c); Q=Paint(m&~sk,U,V); Q.blob(.255,.018,.0060,P['white'],rng); Q.blob(.215,-.030,.0045,P['cerul'],rng); Q.blob(.272,-.012,.0035,P['ochre'],rng); Q.blob(.180,.040,.0040,P['verm'],rng); Q.drip(.120,.055,.022,.0020,P['white'],rng); Q.spray(.22,.0,.04,.035,26,al_,rng,(.0008,.0024)); Q.spray(.15,.04,.07,.02,12,al_,rng,(.0008,.0022)); c=Q.over(c); put(m,c)
# ---------------------------------------------------------------- palette: oiled wood, dry paint, wet heaps along the edge, mixed colours in the middle
HEAP=pick('white','yellow','ochre','sienna','verm','ultra','cerul','virid','rose'); H_=[(d*math.cos(a),d*math.sin(a)) for d,a,_ in ((.096,.86,0),(.108,.50,0),(.118,.16,0),(.117,-.18,0),(.106,-.52,0),(.090,-.90,0),(.078,-1.36,0),(.048,.18,0),(.050,-.80,0))]
m=G('palette'); w=np.sin(V*2*np.pi/.011+1.6*np.sin(U*14)+1.2*n_big)*.5+.6*noise(2.0,70,18); c=flat((150,108,68)); c*=(1+.10*w+.03*grain+.05*n_big)[...,None]; c=mix(c,(112,70,38),.35*ss(.3,1.8,-w)); bo=G('palette/board'); rm=G('palette/rim')|G('palette/hole'); c=mix(c,(118,78,44),rm*.55); top=bo&(V>-.13); ub,vb=U,V; Q=Paint(top,U,V)
for (hu,hv),k in zip(H_,HEAP): Q.smear(hu,hv,.021,.019,0,k,.85,1); q=np.array([hu,hv]); d_=-q/np.linalg.norm(q); g=math.degrees(math.atan2(d_[1],d_[0])); Q.wipe(hu,hv,g+rng.uniform(-18,18),.052,.018,k,rng,P['white'] if rng.random()<.5 else None,dry=.9)
for u,v,g,l,w_,k,k2 in ((-.010,.020,14,.060,.026,'sky','white'),(.010,-.020,-20,.055,.024,'rose','ochre'),(-.020,-.045,30,.050,.022,'cerul','sky'),(.030,.050,100,.040,.022,'olive','yellow')): Q.wipe(u,v,g,l,w_,P[k],rng,P[k2],dry=.8)
Q.spray(.03,.0,.05,.045,30,al_,rng,(.0008,.0022)); c=Q.over(c)
for i,k in enumerate(HEAP): h=G(f'palette/heap{i}'); du,dv=U-(box[names.index(f'palette/heap{i}')][0]+box[names.index(f'palette/heap{i}')][2])/2,V-(box[names.index(f'palette/heap{i}')][1]+box[names.index(f'palette/heap{i}')][3])/2; t=flat(k)*(1+.10*np.sin(np.arctan2(dv,du)*2+np.hypot(du,dv)*900+i)+.05*n_fine)[...,None]; t=mix(t,np.minimum(255,np.array(k)*1.15+18),.35*ss(.4,1.,np.sin(np.arctan2(dv,du)*3+np.hypot(du,dv)*1200+i))); c=np.where(h[...,None],t,c); hgt+=h*.0010*np.sin(np.arctan2(dv,du)*2+np.hypot(du,dv)*900+i)
put(m,c)
# ---------------------------------------------------------------- brush: worn wooden handle, tin, bristles full of blue
m=G('brush/handle'); c=flat((168,98,52))*(1+.10*noise(50,2,19)+.04*grain)[...,None]; c=mix(c,(206,164,112),.5*ss(.5,1.6,n_mid)); c=mix(c,(120,40,30),.85*ss(.050,.046,V)); c=mix(c,(226,210,176),.8*hat(V-.052,.0016)); Q=Paint(m,U,V); Q.spray(.014,.19,.010,.030,18,al_,rng,(.0008,.0022)); Q.smear(.012,.225,.014,.018,0,P['ultra'],.7,2); c=Q.over(c); put(m,c); m=G('brush/ferrule'); c=flat((176,176,178))*(1+.05*n_fine+.10*np.sin(U/.028*2*np.pi*2))[...,None]; c*=(1-.35*(hat(V-.254,.0010)+hat(V-.258,.0010)))[...,None]; put(m,c); m=G('brush/hair'); bs=noise(40,1.0,20); c=flat((176,140,92))*(1+.12*bs)[...,None]; c=mix(c,(40,62,150),ss(.284,.294,V+.002*bs)); c=mix(c,(120,156,206),.4*ss(.6,1.6,bs)*ss(.290,.30,V)); hgt+=m*.0003*bs; put(m,c); log('painted')
# ---------------------------------------------------------------- creases: valleys darker, ridges rubbed lighter
n=nm_; sm=gaussian_filter(n,(3.2,3.2,0)); nx,ny=sm[...,0],sm[...,1]; dv=(np.roll(nx,-1,1)-np.roll(nx,1,1))+(np.roll(ny,1,0)-np.roll(ny,-1,0)); dv=gaussian_filter(dv,1.6)/PX*.0005*4; col*=(1+np.clip(.50*dv,-.32,.12))[...,None]
im=np.clip(col,0,1).reshape(R0,SS,R0,SS,3).mean((1,3)); print('brightness',{k:im[G(k)[::SS,::SS]].mean(0).round(2).tolist() for k in ('smock','sash','kerchief','beret','legs','shoes')}); np.save(A+'/wip/cloth_base.npy',im.astype('f4')); np.save(A+'/wip/cloth_props.npy',(G('palette')|G('brush'))[::SS,::SS]); cloth_ao.shade()
gx=(np.roll(hgt,-1,1)-np.roll(hgt,1,1))/(2*PX); gy=(np.roll(hgt,1,0)-np.roll(hgt,-1,0))/(2*PX); lim=1.1; l=np.hypot(gx,gy); k=np.minimum(1,lim/np.maximum(l,1e-6)); gx*=k; gy*=k; zc=np.maximum(nm_[...,2],.2); nn=nrm(np.stack([nm_[...,0]/zc-gx,nm_[...,1]/zc-gy,np.ones((R,R))],-1)); nn=nrm(nn.reshape(R0,SS,R0,SS,3).mean((1,3))); Image.fromarray(((nn*.5+.5)*255+.5).astype('u1')).save(A+'/tex/cloth_n.png'); log('done')
