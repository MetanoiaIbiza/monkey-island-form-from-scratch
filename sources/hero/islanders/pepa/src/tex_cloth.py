# tex_cloth.py [noao|oldao] : colour and normal picture of all clothes and props (places from atlas.py): folds baked from the fine sewn cloth, weave, gathers, stitches, painted lacing, stains on the apron, gold of the hoops, clay, glaze and stew, wood of the ladle, soft occlusion -> tex/cloth.png, tex/cloth_n.png
from garm import *; import atlas as at_; from atlas import back,mem
import time; t0=time.time(); Z=dict(np.load(A+'/wip/atlas.npz')); names=[str(n) for n in Z['names']]; tr,box,rect=Z['tr'],Z['box'],Z['rect']; R0=1024; SS=2; R=R0*SS; log=lambda *a:print(f'{time.time()-t0:5.1f}s',*a,flush=True)
to01=lambda i,uv: at_.to01(tr,box,i,uv)
LQ=[dict(np.load(A+f'/wip/at_{g}.npz')) for g in ('clothes','bowl','ladle')]; o_=np.r_[0,np.cumsum([len(q['V']) for q in LQ])]; L={k:np.concatenate([q[k] for q in LQ]) for k in ('V','W','TU','N','G','ME','K')}; L['T']=np.concatenate([q['T']+o_[i] for i,q in enumerate(LQ)])
# pattern coordinates of every texel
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
n_big,n_mid,n_sm,n_fine=noise(60,60,1),noise(16,16,2),noise(7,7,12),noise(3,3,3); slub_u,slub_v=noise(1.0,16,4),noise(16,1.0,5); grain=noise(.8,.8,6); str_u,str_v=noise(2.5,60,7),noise(60,2.5,8); gath=noise(46,3.2,9); gath2=noise(30,1.7,10)
# ---- bake of the folds
at=[]
for g in at_.TGT:
    d=dict(np.load(A+f'/wip/lo_{g}.npz')); nm=[str(n) for n in d['pieces']]; uv=np.zeros(d['TU'].shape); ok=np.zeros(len(d['T']),bool)
    for k,n in enumerate(nm):
        q=g+'/'+back.get(n,n)
        if q in names and mem(n)==0: m=d['TP']==k; uv[m]=to01(names.index(q),d['TU'][m]); ok|=m
    at.append((uv[ok],d['N'][ok],d['V'][d['T'][ok]],d['TK'][ok]))
hU,hN,hP,hK=[np.concatenate(q) for q in zip(*at)]; lo=L['ME']==0; lP,lN,lU=L['V'][L['T'][lo]],L['N'][lo],L['TU'][lo]; nm_,ok=bake_normal(hP,hN,hU,lP,lN,lU,R); nm_[...,2]=np.maximum(nm_[...,2],.3); nm_=nrm(nm_); nm_[~ok]=[0,0,1]; nm_,_=dilate(nm_,ok,8); log('folds baked')
_,edge_,_=raster(hU[hK==1],hN[hK==1],R); ED=np.full((R,R),1.)
for i in range(len(names)):
    x,y,a,b,_r=rect[i].astype(int); sl=(slice(R-(y+b)*SS,R-y*SS),slice(x*SS,(x+a)*SS)); e=edge_[sl]; ED[sl]=distance_transform_edt(~e)*PX[sl] if e.any() else 1.
ss=sstep; rgb=lambda *q:np.ones((R,R,3))*np.array(q,'f8')/255; mix=lambda c,to,m:c+(np.array(to,'f8')/255-c)*np.clip(m,0,1)[...,None]; mul=lambda c,m:c*np.asarray(m)[...,None]; col=np.ones((R,R,3))*.5; hgt=np.zeros((R,R)); hat=lambda d,w:np.exp(-(d/w)**2)
def seg(u,v,a,b):
    """distance to a line from a to b and the way along it"""
    a,b=np.array(a,float),np.array(b,float); d=b-a; t=np.clip(((u-a[0])*d[0]+(v-a[1])*d[1])/(d@d),0,1); return np.hypot(u-a[0]-t*d[0],v-a[1]-t*d[1]),t*np.linalg.norm(d)
def stitch(d,t,w=.0009,pitch=.0075): return hat(d,w)*ss(.0,.25,np.sin(2*np.pi*t/pitch)+.55)
def put(m,c): col[m]=c[m]
RED,RED2=(112,27,38),(84,20,29); OCH=(188,132,58)
# ---- blouse: cream linen, washed soft, gathers at the drawstring, the cuffs and the shoulder
m=G('blouse'); c=rgb(229,217,192); c=mul(c,1+.014*slub_u+.014*slub_v+.016*grain+.030*n_big+.018*n_mid); c=mix(c,(206,186,148),.22*ss(.5,1.9,n_big)+.12*ss(.6,2.,n_mid)); hgt+=m*(.000028*slub_u+.000028*slub_v+.00002*grain)
bd=G('blouse/front')|G('blouse/back'); g_=ss(.085,.004,V)*ss(-.026,-.010,V); gz=np.clip(gath*.6+gath2*.6,-2,2); c=mul(c,1-bd*g_*(.10*ss(.1,1.4,-gz)-.03*ss(.2,1.5,gz))); hgt+=bd*g_*.00055*gz; c=mul(c,1-bd*(.16*hat(V-.0005,.0016)+.07*hat(V-.0065,.0011))); FR=bd*ss(.014,.004,V)          # FR: the frill at the neck stays light
c=mix(c,(168,146,108),bd*.55*(stitch(V-.0046,U,.0008,.0058))); rim=ss(-.0185,-.0215,V); c=mix(c,(240,232,214),bd*.60*rim); c=mul(c,1-bd*rim*.10*ss(.1,.8,-np.sin(2*np.pi*U/.0072))); hgt+=bd*.0004*rim*np.sin(2*np.pi*U/.0072)
c=mix(c,(192,158,118),bd*.20*ss(.030,-.02,V))                     # warm rim where it lies on the skin
sl_=G('blouse/sleeve'); e=ss(.108,.166,V)+.7*ss(.030,-.02,V); c=mul(c,1-sl_*e*(.10*ss(.1,1.4,-gz)-.03*ss(.2,1.5,gz))); hgt+=sl_*e*.0006*gz; c=mul(c,1-sl_*.16*ss(.150,.170,V))
cu_=G('blouse/cuff'); c=mix(c,(236,226,204),cu_*.35); c=mul(c,1-cu_*(.09*ss(.2,1.6,str_u)+.05*ss(.2,1.5,-n_mid))); hgt+=cu_*.0004*str_u; c=mix(c,(170,148,110),cu_*.5*stitch(V-.050,U,.0008,.0062)); c=mul(c,1-cu_*.20*hat(V-.0535,.0012)); put(m,c)
# ---- bodice and straps: wine-red wool cloth, seams, stitched edges, laced with an ochre cord over the linen
m=G('bodice'); tw=np.sin(2*np.pi*(U+V)/.0040); c=rgb(*RED); c=mul(c,1+.055*grain+.045*n_fine+.07*n_big+.045*n_mid+.035*tw); c=mix(c,(150,58,62),.20*ss(.3,1.8,n_big+.4*n_mid)); hgt+=m*(.00011*tw+.00008*n_fine)
c=mix(c,(148,62,62),.42*hat(ED-.0012,.0022)*(.7+.4*np.clip(n_mid,-1,1))); c=mix(c,(70,14,24),.45*hat(ED-.0072,.0015)); c=mix(c,OCH,.80*stitch(ED-.0052,U+V,.00075,.0060)); hgt+=m*(-.0005*hat(ED-.0052,.0014)+.0004*ss(.006,.001,ED))
f=G('bodice/front'); 
for us in (.082,.150): d=np.abs(U)-(us-.018*(V-.98)/.22); c=mix(c,(62,12,20),f*.65*hat(d,.0010)); c=mix(c,(154,70,64),f*.20*hat(d-.0026,.0020)); c=mix(c,(172,110,70),f*.45*stitch(d+.0036,V,.0006,.0052)); hgt-=f*.0011*hat(d,.0016)
hw=.0125+.0085*ss(1.00,1.18,V); op=f*ss(.0006,-.0006,np.abs(U)-hw)                                        # the gap with the blouse under it
li=rgb(218,204,176); li=mul(li,1+.03*grain+.05*np.clip(gath2,-1.5,1.5)); li=mul(li,1-.62*ss(.0055,.0,hw-np.abs(U))); c=c*(1-op[...,None])+li*op[...,None]; hgt-=op*.0016; c=mix(c,OCH,f*.75*stitch(np.abs(U)-hw-.0030,V,.0007,.0055)); hgt+=f*.0007*hat(np.abs(U)-hw-.0022,.0020)
zs=np.arange(1.176,.965,-.0215); lm=np.zeros((R,R)); la=np.zeros((R,R)); sh=np.zeros((R,R))
for k,zb in enumerate(zs):
    w0=.0125+.0085*float(ss(1.00,1.18,np.array(zb)))+.0062
    for s in (-1,1):
        r_=np.hypot(U-s*w0,V-zb); c=mix(c,(206,164,96),f*.9*hat(r_-.0024,.0008)); c=mix(c,(34,8,12),f*ss(.0019,.0012,r_)); hgt+=f*(.0007*hat(r_-.0024,.0010)-.0010*ss(.0018,.0010,r_))
        if k+1<len(zs): w1=.0125+.0085*float(ss(1.00,1.18,np.array(zs[k+1])))+.0062; d,t=seg(U,V,(s*w0,zb),(-s*w1,zs[k+1])); mk=ss(.0019,.0013,d); up=(k%2==0)==(s>0); lm=np.maximum(lm,mk*(1. if up else .9)); la=np.where(mk>.3,np.sin(2*np.pi*(t/.0034+d/.0032)),la); d2,_=seg(U,V+.0016,(s*w0,zb),(-s*w1,zs[k+1])); sh=np.maximum(sh,hat(d2,.0022))
c=mul(c,1-f*.50*sh*(1-lm)); cord=mul(rgb(*OCH),.86+.20*la+.05*grain); c=c*(1-(f*lm)[...,None])+cord*(f*lm)[...,None]; hgt+=f*lm*(.0017+.00025*la)
st_=G('bodice/strap'); c=mix(c,(148,62,62),st_*.22*hat(np.abs(U),.006)); put(m,c)
# ---- skirt: darker wool, faded on the ridges of the folds, two woven bands above the hem
m=G('skirt'); c=rgb(*RED2); c=mul(c,1+.05*grain+.05*n_fine+.10*n_big+.05*n_mid+.05*str_v); 
for zb,wd in ((.150,.006),(.176,.0025)): c=mix(c,(168,114,54),.75*ss(wd+.002,wd-.001,np.abs(V-zb)))
c=mix(c,(118,86,70),.35*ss(.135,.075,V)*(.6+.4*n_mid)); hgt+=m*.0002*str_v; put(m,c)
# ---- apron: raw linen, coarse weave, folded for years along the same lines, wiped hands, saffron and tomato
m=G('apron'); c=rgb(206,192,162); we=np.sin(2*np.pi*U/.0030)*np.sin(2*np.pi*V/.0030); c=mul(c,1+.032*slub_u+.032*slub_v+.03*grain+.018*we+.045*n_big+.03*n_mid); c=mix(c,(178,156,116),.26*ss(.3,1.8,n_big)+.16*ss(.6,2.,n_mid)); hgt+=m*(.00008*slub_u+.00008*slub_v+.00005*we)
pa,bi,ba,bo=(G('apron/'+n) for n in ('panel','bib','band','bow'))
for u0 in (-.19,0.,.19): d=U-u0; c=mul(c,1-pa*(.09*hat(d,.0016)-.05*hat(d-.0035,.0028))); hgt+=pa*.0009*hat(d,.0030)
for v0 in (.53,.68,.83): d=V-v0; c=mul(c,1-pa*(.09*hat(d,.0016)-.05*hat(d-.0035,.0028))); hgt-=pa*.0009*hat(d,.0030)
d=U; c=mul(c,1-bi*(.07*hat(d,.0012)-.04*hat(d-.003,.002))); hgt+=bi*.0007*hat(d,.0022); d=V-1.055; c=mul(c,1-bi*(.07*hat(d,.0012)-.04*hat(d-.003,.002))); hgt-=bi*.0007*hat(d,.0022)
c=mix(c,(150,126,86),(pa|bi)*.62*stitch(ED-.0125,U+V,.0009,.0068)); c=mul(c,1-(pa|bi)*.17*hat(ED-.0150,.0013)); hgt+=(pa|bi)*(.0008*ss(.0150,.0128,ED)-.0006*hat(ED-.0125,.0014)); c=mix(c,(222,210,184),(pa|bi)*.35*hat(ED-.002,.004))
c=mix(c,(150,126,86),(ba|bo)*.55*stitch(np.abs(V)-.0128,U,.0009,.0066)); c=mul(c,1-ba*(.10*ss(.2,1.6,str_u))); hgt+=ba*.0006*str_u-(ba|bo)*.0004*hat(np.abs(V)-.0128,.0014); c=mul(c,1-bo*.12*ss(.2,1.6,str_u))
sd=np.maximum(np.abs(U-.125)-.075,np.abs(V-.735)-.080); c=mix(c,(214,200,170),pa*.5*ss(.001,-.001,sd)); c=mix(c,(140,116,78),pa*.7*stitch(sd+.0045,U+V,.0010,.0070)); c=mul(c,1-pa*.34*hat(sd-.0010,.0016)); hgt+=pa*.0009*ss(.001,-.0014,sd); c=mul(c,1-pa*.25*hat(V-.806,.0016)*ss(.075,.072,np.abs(U-.125)))    # pocket
roll=lambda a,k:np.roll(a,(k*211%R,k*347%R),(0,1))
def stain(cu,cv,r,to,k,seed,mask,rim=.30,drops=3):
    """a spill that soaked in and was washed many times: works like a dye (the weave stays visible), crooked edge that creeps along the threads, uneven inside, thin darker rim where it dried, a few splashes beside it"""
    global c
    q=np.random.default_rng(seed); dye=np.array(to,'f8')/LIN; an=q.uniform(0,6.3); st_=q.uniform(1.05,1.5); wa,wb=roll(n_mid,seed)*.34+roll(n_sm,seed)*.13,roll(n_mid,seed+40)*.34+roll(n_sm,seed+40)*.13; L_=[(cu,cv,r,1.)]+[(cu+r*g*math.cos(an+t),cv+r*g*math.sin(an+t),r*b,.85) for g,t,b in zip(q.uniform(1.35,2.9,drops),q.normal(0,.45,drops),q.uniform(.07,.24,drops))]
    for x,y,a,f in L_:
        if a<.0009: continue
        g=min(1.,a/.006); u,v=U-x,V-y; p_,s_=u*math.cos(an)+v*math.sin(an),-u*math.sin(an)+v*math.cos(an); d=np.hypot(p_/a/st_+wa*g,s_/a*st_**.5+wb*g)+.045*(slub_u+slub_v)*g; m_=mask*(d<1.5); in_=ss(1.05,.84,d)*(.50+.50*ss(-1.1,1.1,roll(n_mid,seed+7)*.7+roll(n_sm,seed+9)*.6))*(.72+.28*ss(.15,.95,d))
        w=np.clip(k*f*in_*m_,0,1)[...,None]; c=c*(1-w+w*dye); w=np.clip(rim*k*f*hat(d-.95,.055)*ss(-1.2,.9,roll(n_sm,seed+3))*m_,0,1)[...,None]; c=c*(1-w+w*dye*.80)
LIN=np.array((206,192,162),'f8')
SAF,TOM,OIL,WIN=(206,140,40),(172,72,42),(172,142,92),(128,58,66)
for a_ in ((.050,1.090,.0105,SAF,.74,1),(.031,1.064,.0036,TOM,.80,3),(-.043,1.038,.0165,OIL,.62,4),(-.030,1.098,.0034,TOM,.78,5),(.014,1.030,.0058,TOM,.62,6),(-.070,1.084,.0050,SAF,.62,7),(.076,1.028,.0080,OIL,.56,8)): stain(*a_,bi)
for a_ in ((-.120,.905,.030,OIL,.60,11),(-.155,.840,.019,SAF,.62,12),(-.095,.800,.011,TOM,.72,13),(.040,.884,.014,TOM,.62,14),(.064,.842,.0065,TOM,.74,15),(-.020,.760,.024,SAF,.48,16),(.180,.900,.026,OIL,.56,17),(-.215,.700,.016,TOM,.46,18),(.090,.600,.020,SAF,.42,19),(-.060,.560,.012,OIL,.62,20),(.010,.945,.0085,WIN,.42,21)): stain(*a_,pa)
for u0,v0,an,l_,to,k_,sd_ in ((-.055,1.066,.5,.030,TOM,.34,31),(-.185,.945,-.9,.055,SAF,.36,32),(.120,.955,.25,.060,TOM,.26,33),(.205,.840,1.2,.045,SAF,.26,34)):          # fingers wiped across it: thin parallel streaks that run out
    p_,s_=(U-u0)*math.cos(an)+(V-v0)*math.sin(an),-(U-u0)*math.sin(an)+(V-v0)*math.cos(an)
    for e in range(3): f_=ss(0,.006,p_)*ss(l_*(1-.18*e),l_*.35,p_)*hat(s_-(e-1)*.0085-.0012*n_mid,.0030)*ss(-1.1,1.2,roll(n_sm,sd_+e)+.6*(slub_u+slub_v)); w=np.clip(k_*f_*(bi|pa),0,1)[...,None]; c=c*(1-w+w*np.array(to,'f8')/LIN)
wipe=(hat(np.abs(U)-.150,.055)*hat(V-.900,.060))*ss(-.6,1.2,noise(3.2,34,21)); c=mix(c,(166,134,88),pa*.42*wipe); put(m,c)
# ---- hoops of gold (painted light, the cloth material does not shine), hair ribbon, laces, shoes, stockings
m=G('extras/hoop'); a_=(V-0.)/.007*2*np.pi; li_=.5+.5*np.cos(a_-.6); c=mix(rgb(122,74,22),(236,182,84),ss(.10,.80,li_)); c=mix(c,(255,240,190),.95*hat(li_-1.,.07)); c=mul(c,1+.10*np.sin(U/.070*2*np.pi*2+1)); put(m,c)
m=G('extras/ribbon'); c=rgb(178,104,38); cr=np.clip(noise(1.4,30,22)+.6*noise(2.6,60,23),-2,2); c=mul(c,1+.13*cr+.03*grain+.04*slub_u); c=mix(c,(214,150,70),.35*ss(.4,1.6,cr)); c=mix(c,(118,62,22),.5*hat(ED,.0010)); hgt+=m*.0006*cr; put(m,c)
m=G('extras/lace'); c=mul(rgb(*OCH),.86+.18*np.sin(2*np.pi*(U/.0036+V/.0034))+.05*grain); hgt+=m*.0003*np.sin(2*np.pi*(U/.0036+V/.0034)); put(m,c)
m=G('extras/shoe'); c=mul(rgb(58,40,30),1+.10*n_mid+.08*grain); c=mix(c,(96,72,52),.4*ss(.4,1.8,n_mid)); put(m,c); m=G('extras/stocking'); c=mul(rgb(66,54,50),1+.06*grain+.06*str_v); put(m,c)
# ---- bowl: thrown clay with turning rings and a slip pattern, glaze inside that ran over the rim, stew with saffron
m=G('bowl/clay'); rg=np.sin(2*np.pi*V/.0072+.8*n_big)*.6+.6*np.clip(str_u,-2,2); c=rgb(176,100,62); c=mul(c,1+.045*rg+.05*grain+.05*n_mid+.07*n_big); c=mix(c,(134,72,46),.30*ss(.3,1.8,-n_mid)); c=mix(c,(196,130,90),.25*ss(.4,1.8,n_big)); hgt+=m*(.00045*rg+.00008*grain)
for vb,wd in ((.128,.0024),(.168,.0024)): c=mix(c,(230,206,164),.80*ss(wd+.0010,wd-.0004,np.abs(V-vb+.0008*n_mid))); 
pt=.786/18; uu=((U/pt)%1-.5)*pt; dv_=V-.148; dr=np.hypot(uu/.0105,dv_/.0150); c=mix(c,(230,206,164),.80*hat(dr-1.,.16)*ss(-1.6,-.2,n_sm)); c=mix(c,(104,34,34),.75*ss(.62,.50,dr)); c=mix(c,(230,206,164),.75*ss(.0026,.0016,np.hypot(uu-pt/2*np.sign(uu),dv_)))
vm=float(box[names.index('bowl/clay'),3]); run=vm-.026-.010*np.clip(noise(2,22,24),-1,2.2)-.004*n_mid*0; gl=ss(-.0010,.0010,V-run); GL=rgb(150,140,58); GL=mul(GL,1+.10*n_mid+.05*n_big); GL=mix(GL,(196,176,92),.35*ss(.3,1.6,n_mid)); c=c*(1-gl[...,None])+GL*gl[...,None]; c=mix(c,(96,84,34),.45*hat(V-run-.0012,.0013)); hgt+=m*.0007*gl; put(m,c)
m=G('bowl/glaze'); c=mul(GL,1-.30*ss(.045,.0,V)*0+.03*str_u); c=mix(c,(112,98,38),.35*ss(.2,1.6,-n_mid)); c=mix(c,(214,146,48),.45*ss(.028,.004,np.minimum(V,box[names.index('bowl/glaze'),3]-V)+.004*n_mid)); put(m,c)
m=G('bowl/stew'); r_=np.hypot(U,V); c=rgb(206,116,34); c=mul(c,1+.08*n_mid+.05*n_sm); c=mix(c,(168,64,24),.55*ss(-.1,1.5,n_mid)); q=np.random.default_rng(5)
for k in range(46):
    a_,rr=q.uniform(0,2*np.pi),.108*math.sqrt(q.uniform(.02,1)); cu,cv=rr*math.cos(a_),rr*math.sin(a_); kd=q.integers(0,4); an=q.uniform(0,3.1); p_,s_=(U-cu)*math.cos(an)+(V-cv)*math.sin(an),-(U-cu)*math.sin(an)+(V-cv)*math.cos(an); 
    if kd==0: w,h=q.uniform(.008,.013),q.uniform(.006,.010); sd=np.maximum(np.abs(p_)-w,np.abs(s_)-h)+.0010*n_sm; to=(232,190,104)          # potato
    elif kd==1: w=q.uniform(.006,.011); sd=np.hypot(p_/1.3,s_)-w+.0012*n_sm; to=(186,46,26)                                          # tomato
    elif kd==2: w=q.uniform(.0025,.004); sd=np.hypot(p_/2.2,s_)-w+.0008*n_sm; to=(86,98,36)                                          # herbs
    else: w=q.uniform(.004,.0075); sd=np.abs(np.hypot(p_,s_)-w)-.0011; to=(238,196,120)                                              # onion ring
    c=mul(c,1-.40*hat(sd-.0012,.0018)); c=mix(c,to,.92*ss(.0008,-.0008,sd)); hgt+=m*.0016*ss(.0010,-.0030,sd)
for k in range(60): a_,rr=q.uniform(0,2*np.pi),.110*math.sqrt(q.uniform(0,1)); w=q.uniform(.0012,.0042); d=np.hypot(U-rr*math.cos(a_),V-rr*math.sin(a_)); c=mix(c,(244,178,66),.40*ss(w,w-.0008,d)); c=mix(c,(255,226,150),.55*hat(d-w,.0005))   # eyes of fat
c=mul(c,1-.30*ss(.098,.116,r_)); put(m,c)
# ---- ladle: olive wood
m=G('ladle'); rad=np.hypot(U,V); wo=np.where(G('ladle/handle'),np.sin(2*np.pi*(U/.0088+.35*np.sin(V*21)+.22*n_big)),np.sin(2*np.pi*(U/.0070+.9*np.sin(V*36)*.4+.25*n_big))); c=rgb(170,120,72); c=mul(c,1+.10*wo+.06*str_v+.04*grain+.05*n_mid); c=mix(c,(104,66,36),.45*ss(.35,1.,wo)); hd=G('ladle/handle'); c=mix(c,(142,82,38),hd*.55*ss(-.050,-.125,V)); sp=G('ladle/spoon')|G('ladle/hollow'); c=mix(c,(150,78,30),sp*.50); c=mix(c,(206,120,36),G('ladle/hollow')*.55*ss(.030,.010,rad)*(.7+.3*n_mid)); c=mul(c,1-G('ladle/hollow')*.28*ss(.030,.006,rad)); hgt+=m*.00012*wo; put(m,c); log('painted')
# ---- creases: valleys darker, ridges lighter
n=nm_; sm=gaussian_filter(n,(3.2,3.2,0)); nx,ny=sm[...,0],sm[...,1]; dv=(np.roll(nx,-1,1)-np.roll(nx,1,1))+(np.roll(ny,1,0)-np.roll(ny,-1,0)); dv=gaussian_filter(dv,1.6)/PX*.0005*4; cl=G('blouse')|G('bodice')|G('skirt')|G('apron'); col*=(1+np.where(cl,np.clip(.55*dv,-.30,.13)*(1-.55*FR),0))[...,None]
SA=np.full((R,R),.80); SA[G('blouse')]=.52; SA[G('apron')]=.64; SA=np.where(FR>0,SA*(1-.45*FR),SA)          # strength of the soft occlusion: cream linen shines through
def lifted(a):
    """places of the blouse that lie deep in a crease while the arms hang down but open when an arm goes up: (almost) as light as they are then, so no dark patch comes out of the armpit"""
    r5=512; C=np.load(A+'/wip/clips.npz'); S_=load_part('skin'); Q=LQ[0]; T=Q['T']; bl=np.array([n.startswith('blouse') for n in names]); a5=a.reshape(r5,R//r5,r5,R//r5).mean((1,3)); best=np.zeros((r5,r5))
    for c,u in (('greet',.45),('greet',.7),('point',.5),('think',.5),('laugh',.5),('take',.4),('talk',.35),('talk',.8)):
        k=np.flatnonzero(C['clip']==c); M=C['M'][k[int(u*(len(k)-1))]].astype('f8'); tq=np.einsum('ij,jkl->ikl',Q['W'].astype('f8'),M); ts=np.einsum('ij,jkl->ikl',S_['W'].astype('f8'),M); P=np.einsum('ikl,il->ik',tq[:,:3,:3],Q['V'])+tq[:,:3,3]; Ps=np.einsum('ikl,il->ik',ts[:,:3,:3],S_['V'])+ts[:,:3,3]; bv=BVH(np.concatenate([Ps,P]),np.concatenate([S_['T'],T+len(Ps)])); Np=nrm(np.einsum('nckl,ncl->nck',tq[T][:,:,:3,:3],Q['N'].astype('f8')))
        for g in range(int(Q['ME'].max())+1):
            t=(Q['ME']==g)&(Q['K']!=2)&bl[Q['G']]
            if not t.any(): continue
            pi,cv,_=raster(Q['TU'][t],np.concatenate([P[T[t]],Np[t]],-1),r5); cv=cv&(a5<.62)
            if cv.any(): best[cv]=np.maximum(best[cv],ao(pi[cv][:,:3],pi[cv][:,3:],bv,32,.16,.004,.9)*.6+ao(pi[cv][:,:3],pi[cv][:,3:],bv,20,.035,.003,1.)*.4)
    g=np.clip(.86*best-a5,0,1); print('  opened creases: texels',int((g>.05).sum()),'of the dark ones',int((best>0).sum())); g=gaussian_filter(g,1.1); return np.clip(a+np.asarray(Image.fromarray(g.astype('f4')).resize((R,R),Image.BICUBIC)),0,1)
if 'oldao' in sys.argv: a=lifted(np.load(A+'/wip/cloth_ao.npy').astype('f8')); log('creases opened'); col*=(1-(1-a)*SA)[...,None]**np.array([1.,1.05,1.07])
elif 'noao' not in sys.argv:
    C=np.load(A+'/wip/clips.npz'); fr=[int(np.flatnonzero(C['clip']==k)[int(u*((C['clip']==k).sum()-1))]) for k,u in (('listen',0.),('talk',.07),('shrug',.5))]; r5=512; tot=np.zeros((r5,r5)); cnt=np.zeros((r5,r5)); S_=load_part('skin'); H_=load_part('hair')
    for f in fr:
        M=C['M'][f]; ps=[(S_['V'],S_['T'],S_['W']),(H_['V'],H_['T'],H_['W']),(LQ[0]['V'],LQ[0]['T'],LQ[0]['W'])]; ly=lambda X,W:(lambda tm:np.einsum('ikl,il->ik',tm[:,:3,:3],X)+tm[:,:3,3])(np.einsum('ij,jkl->ikl',W.astype('f8'),M)); O=[(ly(a,w),t) for a,t,w in ps]; o=np.r_[0,np.cumsum([len(a) for a,_ in O])]; bv=BVH(np.concatenate([a for a,_ in O]),np.concatenate([t+o[i] for i,(_,t) in enumerate(O)])); P=O[-1][0]; Q=LQ[0]; tm=np.einsum('ij,jkl->ikl',Q['W'].astype('f8'),M); T=Q['T']; Np=nrm(np.einsum('nckl,ncl->nck',tm[T][:,:,:3,:3],Q['N'].astype('f8')))
        for g in range(int(Q['ME'].max())+1):
            k=(Q['ME']==g)&(Q['K']!=2); pi,cv,_=raster(Q['TU'][k],np.concatenate([P[T[k]],Np[k]],-1),r5); a=ao(pi[cv][:,:3],pi[cv][:,3:],bv,32,.16,.004,.9)*.6+ao(pi[cv][:,:3],pi[cv][:,3:],bv,20,.035,.003,1.)*.4; tot[cv]+=a; cnt[cv]+=1
        log('occlusion of frame',f)
    cv=cnt>0; a=np.ones((r5,r5)); a[cv]=tot[cv]/cnt[cv]; a,_=dilate(a[...,None],cv,10); a=gaussian_filter(a[...,0],.8); a=np.clip(np.asarray(Image.fromarray(a.astype('f4')).resize((R,R),Image.BICUBIC)),0,1); np.save(A+'/wip/cloth_ao.npy',a.astype('f4')); a=lifted(a); log('creases opened'); col*=(1-(1-a)*SA)[...,None]**np.array([1.,1.05,1.07])
g=np.clip(col,.0,1); im=g.reshape(R0,SS,R0,SS,3).mean((1,3)); print('brightness',{k:im[G(k)[::SS,::SS]].mean(0).round(2).tolist() for k in ('blouse','bodice','skirt','apron','bowl','ladle')}); Image.fromarray((np.clip(im,0,1)*255+.5).astype('u1')).save(A+'/tex/cloth.png')
gx=(np.roll(hgt,-1,1)-np.roll(hgt,1,1))/(2*PX); gy=(np.roll(hgt,1,0)-np.roll(hgt,-1,0))/(2*PX); lim=1.1; l=np.hypot(gx,gy); k=np.minimum(1,lim/np.maximum(l,1e-6)); gx*=k; gy*=k; zc=np.maximum(nm_[...,2],.2); nn=nrm(np.stack([nm_[...,0]/zc-gx,nm_[...,1]/zc-gy,np.ones((R,R))],-1)); nn=nrm(nn.reshape(R0,SS,R0,SS,3).mean((1,3))); Image.fromarray(((nn*.5+.5)*255+.5).astype('u1')).save(A+'/tex/cloth_n.png'); log('done')
