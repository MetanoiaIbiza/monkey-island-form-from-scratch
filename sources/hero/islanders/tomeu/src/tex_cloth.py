# tex_cloth.py [noao|keepao|quick] : colour and normal picture of all clothes and props (atlas.py): folds baked from the fine draped cloth, weave, knit, stitches, patches, rope twist, soft occlusion in the standing pose, worn and salty places -> tex/cloth.png, tex/cloth_n.png
from garm import *; import atlas as at_; from atlas import SHARE,back,mem
import time; t0=time.time(); Z=dict(np.load(A+'/wip/atlas.npz')); names=[str(n) for n in Z['names']]; tr,box,rect=Z['tr'],Z['box'],Z['rect']; R0=1024; QU='quick' in sys.argv; SS=1 if QU else 2; R=R0*SS; rng=np.random.default_rng(4); log=lambda *a:print(f'{time.time()-t0:5.1f}s',*a,flush=True)
def to01(i,uv): ox,oy,rot,d,u0,v0=tr[i]; p=(uv-[u0,v0])*d; p=p if not rot else np.stack([(box[i,3]-v0)*d-p[...,1],p[...,0]],-1); return (p+[ox,oy])/R0
# pattern coordinates of every texel
yy,xx=np.mgrid[0:R,0:R]; X_=(xx+.5)/SS; Y_=R0-(yy+.5)/SS; pid=np.full((R,R),-1); U=np.zeros((R,R)); V=np.zeros((R,R)); PX=np.ones((R,R))*1e-3
for i in range(len(names)):
    x,y,a,b,rot=rect[i].astype(int); 
    if a==0: continue
    sl=(slice(R-(y+b)*SS,R-y*SS),slice(x*SS,(x+a)*SS)); ox,oy,rot,d,u0,v0=tr[i]; p,q=X_[sl]-ox,Y_[sl]-oy; pid[sl]=i; PX[sl]=1/d/SS
    if rot: U[sl],V[sl]=q/d+u0,(box[i,3]-v0)-p/d+v0
    else: U[sl],V[sl]=p/d+u0,q/d+v0
ROT=np.where(pid>=0,tr[np.maximum(pid,0),2]>0,False); G=lambda n:np.isin(pid,[i for i,m in enumerate(names) if m.startswith(n)])
def noise(sv,su,seed):
    """noise with the grain sizes su, sv (texels of the 2048 picture) along the pattern directions u and v"""
    w=np.random.default_rng(seed).standard_normal((R,R)).astype('f4'); a=gaussian_filter(w,(sv,su),mode='wrap'); b=gaussian_filter(w,(su,sv),mode='wrap'); a/=a.std(); b/=b.std(); return np.where(ROT,b,a)
n_big,n_mid,n_fine=noise(60,60,1),noise(16,16,2),noise(3,3,3); slub_u,slub_v=noise(1.0,16,4),noise(16,1.0,5); grain=noise(.8,.8,6); str_u,str_v=noise(2.5,60,7),noise(60,2.5,8)
# ---- bake of the folds
def relief(d,rounds):
    """how far every vertex of the fine cloth stands out of (or lies behind) its own smoothed shape, in metres"""
    from scipy.sparse import coo_matrix
    u,inv=np.unique(np.round(d['V'],5),axis=0,return_inverse=True); inv=inv.ravel(); t=inv[d['T']]; n=len(u); e=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); es,c=np.unique(np.sort(e,1),axis=0,return_counts=True); fx=np.zeros(n,bool); fx[es[c==1].ravel()]=True
    i=np.r_[es[:,0],es[:,1]]; j=np.r_[es[:,1],es[:,0]]; G_=coo_matrix((np.ones(len(i)),(i,j)),(n,n)).tocsr(); dg=np.maximum(np.asarray(G_.sum(1)).ravel(),1)[:,None]; x=u.astype('f8').copy(); f=np.cross(u[t[:,1]]-u[t[:,0]],u[t[:,2]]-u[t[:,0]]); vn=np.zeros((n,3)); [np.add.at(vn,t[:,k],f) for k in range(3)]; vn=nrm(vn)
    for _ in range(rounds): y=(G_@x)/dg; x=np.where(fx[:,None],x,.4*x+.6*y)
    h=((u-x)*vn).sum(1); return h[inv]
RO=dict(shirt=26,vest=20,trousers=34,cap=10,sash=1,sandals=1); rel=[]
at=[]; 
for g in at_.TGT:
    d=dict(np.load(A+f'/wip/lo_{g}.npz')); nm=[str(n) for n in d['pieces']]; uv=np.zeros(d['TU'].shape); ok=np.zeros(len(d['T']),bool)
    for k,n in enumerate(nm):
        q=g+'/'+back.get(n,n)
        if q in names and mem(n)==0 and rect[names.index(q)][2]>0: m=d['TP']==k; uv[m]=to01(names.index(q),d['TU'][m]); ok|=m
    at.append((uv[ok],d['N'][ok],d['V'][d['T'][ok]],d['TK'][ok])); rel.append(relief(d,RO[g])[d['T'][ok]] if RO[g]>1 else np.zeros((ok.sum(),3)))
hU,hN,hP,hK=[np.concatenate(q) for q in zip(*at)]; lo=Z['ME']==0; lP,lN,lU=Z['V'][Z['T'][lo]],Z['N'][lo],Z['TU'][lo]; nm_,ok=bake_normal(hP,hN,hU,lP,lN,lU,R); nm_[G('rope')]=[0,0,1]; nm_[...,2]=np.maximum(nm_[...,2],.3); nm_=nrm(nm_); nm_[~ok]=[0,0,1]; nm_,_=dilate(nm_,ok,8); log('folds baked'); q_,cq,_=raster(hU,np.concatenate(rel)[...,None].repeat(3,-1),R); q_,_=dilate(q_,cq,8); REL=q_[...,0]
_,edge_,_=raster(hU[hK==1],hN[hK==1],R); ED=np.full((R,R),1.)
for i in range(len(names)):
    x,y,a,b,_r=rect[i].astype(int)
    if a: sl=(slice(R-(y+b)*SS,R-y*SS),slice(x*SS,(x+a)*SS)); e=edge_[sl]; ED[sl]=distance_transform_edt(~e)*PX[sl] if e.any() else 1.
ss=sstep; mix=lambda c,to,m:c+(np.array(to,'f8')/255-c)*np.clip(m,0,1)[...,None]; col=np.ones((R,R,3))*.5; hgt=np.zeros((R,R)); hat=lambda d,w:np.exp(-(d/w)**2)
def box_sd(u,v,cu,cv,hu,hv,rot=0.): a=math.radians(rot); p,q=(u-cu)*math.cos(a)+(v-cv)*math.sin(a),-(u-cu)*math.sin(a)+(v-cv)*math.cos(a); dx,dy=np.abs(p)-hu,np.abs(q)-hv; return np.where((dx>0)&(dy>0),np.hypot(np.maximum(dx,0),np.maximum(dy,0)),np.maximum(dx,dy)),p,q
def stitch(d,t,w=.0009,pitch=.0075): return hat(d,w)*ss(.0,.25,np.sin(2*np.pi*t/pitch)+.55)
def put(m,c): col[m]=c[m]
# ---- shirt: old washed linen
m=G('shirt'); c=np.ones((R,R,3))*np.array([214,201,172])/255; c*=(1+.016*slub_u+.016*slub_v+.02*grain+.05*n_big+.03*n_mid)[...,None]; c=mix(c,(186,164,122),.30*ss(.4,1.8,n_big)+.18*ss(.5,2.,n_mid)); hgt+=m*(.000035*slub_u+.000035*slub_v+.00003*grain)
F=G('shirt/F'); z=V; c=mix(c,(170,146,104),F*.35*ss(1.02,.955,z)); d=np.abs(np.abs(U)-.016); c*=(1-F*.30*hat(np.abs(U)-.0185,.0009))[...,None]; c=mix(c,(150,130,96),F*.55*stitch(np.abs(U)-.0145,V,.0008,.0062)); hgt+=F*(.0010*ss(.0190,.0178,np.abs(U))); 
for zb in (.985,1.045,1.105,1.165,1.225): r_=np.hypot(U,V-zb); c=mix(c,(92,74,54),F*.6*ss(.0085,.0062,r_)); c=mix(c,(226,216,194),F*ss(.0062,.0055,r_)); c=mix(c,(120,100,76),F*ss(.0022,.0012,r_)); hgt+=F*.0012*ss(.0062,.0050,r_)*(1-.5*ss(.003,.001,r_))
N_=G('shirt/N'); c=mix(c,(168,142,102),N_*.40*(.6+.4*n_mid)); C_=G('shirt/cuff'); c=mix(c,(222,210,184),C_*.35); c*=(1-.10*C_*ss(.2,1.5,str_u))[...,None]; hgt+=C_*.00035*str_u; put(m,c)
# ---- waistcoat: brown wool, worn at the edges
m=G('vest'); c=np.ones((R,R,3))*np.array([98,69,47])/255; tw=np.sin(2*np.pi*(U+V)/.0042); c*=(1+.06*grain+.05*n_fine+.07*n_big+.05*n_mid+.035*tw)[...,None]; c=mix(c,(138,104,74),.45*hat(ED,.0040)*(.6+.5*np.clip(n_mid,-1,1))); c=mix(c,(70,47,33),.35*ss(.5,2,-n_big)); c=mix(c,(172,138,98),.75*stitch(ED-.0085,U+V,.0008,.0065)); c*=(1-.18*hat(ED-.0105,.0014))[...,None]; hgt+=m*(.00012*tw+.00010*n_fine-.0005*hat(ED-.0085,.0016))
for s,sx in (('vest/Fl',1),('vest/Fr',-1)):
    f=G(s); u=U*sx; sd,p,q=box_sd(u,V,.150,1.075,.046,.0085,-4); c=mix(c,(112,80,56),f*ss(.001,-.001,sd)*.8); c=mix(c,(34,22,16),f*hat(q-.0068,.0011)*ss(.047,.045,np.abs(p))); c=mix(c,(176,142,100),f*.7*stitch(sd+.0022,p+q,.0007,.0055)); hgt+=f*(.0009*ss(.0012,-.0012,sd)-.0010*hat(q-.0068,.0012)*ss(.047,.045,np.abs(p)))
    for zb in (.965,1.030,1.095,1.160,1.225):
        if sx<0: r_=np.hypot(u-.0735,V-zb); c*=(1-f*.55*ss(.0125,.0070,np.hypot(u-.0735,V-zb+.0015)))[...,None]; c=mix(c,(74,54,38),f*ss(.0082,.0075,r_)); c=mix(c,(128,98,68),f*.8*hat(r_-.0060,.0011)); c=mix(c,(28,19,14),f*ss(.0014,.0008,np.minimum(np.hypot(u-.0757,V-zb),np.hypot(u-.0713,V-zb)))); hgt+=f*(.0020*ss(.0082,.0068,r_)+.0005*hat(r_-.0062,.0010))
        else: sd,p,q=box_sd(u,V,.0755,zb,.0085,.0011); c=mix(c,(160,126,88),f*.8*ss(.0022,.0010,sd)); c=mix(c,(30,20,15),f*ss(.0004,-.0006,sd)); hgt+=f*(.0006*ss(.0030,.0012,sd)-.0010*ss(.0006,-.0006,sd))
f=G('vest/Fr'); sd,p,q=box_sd(-U,V,.128,1.012,.027,.023,7); pc=np.ones((R,R,3))*np.array([116,96,66])/255*(1+.05*grain+.10*(np.sin(2*np.pi*p/.011)>.55)-.10*(np.sin(2*np.pi*q/.011)>.55))[...,None]; k=(f*ss(.0006,-.0006,sd))[...,None]; c=c*(1-k)+pc*k; c=mix(c,(206,182,140),f*.85*stitch(sd+.0030,p+q,.0008,.0070)); c*=(1-f*.35*hat(sd-.0008,.0012))[...,None]; hgt+=f*(.0008*ss(.0008,-.0012,sd)); put(m,c)
# ---- trousers: heavy dark cotton twill, washed out over thighs and knees, salt from the sea above the hem, double seams, slit pockets, one patched knee
m=G('trousers'); T_=dict(np.load(A+'/wip/lo_trousers.npz')); ti=[str(n) for n in T_['pieces']]; pos,cv,_=raster(np.concatenate([to01(names.index('trousers/'+n),T_['TU'][T_['TP']==k]) for k,n in enumerate(ti)]),np.concatenate([T_['V'][T_['T'][T_['TP']==k]] for k,n in enumerate(ti)]),R); pos,_=dilate(pos,cv,10); x3,y3,z3=pos[...,0],pos[...,1],pos[...,2]
def noise3(sp,seed):
    """noise in space with grains of about 2 sp metres: runs on over the seams between the pattern pieces"""
    from scipy.ndimage import map_coordinates; g=gaussian_filter(np.random.default_rng(seed).standard_normal((int(.9/sp)+4,int(.7/sp)+4,int(1.2/sp)+4)),1.0); g/=g.std(); o=np.zeros((R,R)); o[m]=map_coordinates(g,[(x3[m]+.45)/sp,(y3[m]+.35)/sp,z3[m]/sp],order=1,mode='nearest'); return o
nb3,nm3=noise3(.030,31),noise3(.009,32)
c=np.ones((R,R,3))*np.array([57,59,68])/255; tw=np.sin(2*np.pi*(U*.8+V)/.0050); c*=(1+.045*grain+.034*slub_v+.026*slub_u+.055*nb3+.040*nm3+.03*tw)[...,None]; fr=ss(-.03,-.10,y3); c=mix(c,(106,105,108),fr*(.44*hat(z3-.47,.10)+.30*hat(z3-.68,.13))*(.85+.2*np.clip(nm3,-1,1))); c=mix(c,(104,103,107),.26*hat(np.abs(x3)-.27,.022)*ss(.2,.4,z3)); c=mix(c,(108,107,110),.20*ss(.0015,.0060,REL)*m)
edge=.195+.030*nb3+.010*nm3; c=mix(c,(150,147,142),.20*ss(.05,-.07,z3-edge)*(.75+.3*np.clip(nm3,-1,1))); c=mix(c,(124,112,94),.30*ss(.150,.100,z3)); c=mix(c,(112,110,108),.45*hat(ED,.0035)); c=mix(c,(158,154,146),.60*stitch(ED-.012,U,.0010,.008)); hgt+=m*(.00010*tw+.00012*slub_v-.0004*hat(ED-.012,.0018))
uo=np.where(U>.65,U-1.3,U)*np.where(U>.65,-1,1); se=m&(G('trousers/O')|G('trousers/T')); c*=(1-se*.45*hat(uo,.0014))[...,None]; c=mix(c,(158,154,146),se*.60*np.maximum(stitch(uo+.0052,V,.0009,.0075),stitch(uo+.0098,V,.0009,.0075))); hgt+=se*(.0011*ss(.0002,-.0012,uo)*ss(-.016,-.012,uo)-.0006*hat(uo,.0015))      # side seam, felled to the front: raised band with two rows of stitches
to_=G('trousers/T'); px_=-.040-.30*(V-.02); pk=to_*ss(.205,.195,V)*ss(.015,.025,V); c*=(1-pk*.62*hat(uo-px_,.0020))[...,None]; c=mix(c,(158,154,146),pk*.6*stitch(uo-px_+.0065,V,.0009,.0075)); hgt+=pk*(.0012*ss(-.001,.0015,uo-px_)*ss(.030,.004,uo-px_)-.0010*hat(uo-px_,.0018))
fl=to_*ss(.250,.2535,np.abs(uo))*(uo<0); c*=(1-fl*.40*hat(np.abs(uo)-.2565,.0018))[...,None]
nsd=np.abs(x3)*0+1.
f=m&(x3<0); j=np.argmin(((T_['V']-[-.178,-.105,.455])**2).sum(1)); w_=np.flatnonzero((T_['T']==j).any(1))[0]; uvp=T_['TU'][w_][np.flatnonzero(T_['T'][w_]==j)[0]]; kn=f&(pid==names.index('trousers/'+ti[T_['TP'][w_]])); sd,p,q=box_sd(U,V,uvp[0],uvp[1],.050,.058,-6); pc=np.ones((R,R,3))*np.array([116,102,86])/255*(1+.06*grain+.06*slub_u+.05*nm3)[...,None]; k=(kn*ss(.0008,-.0008,sd))[...,None]; c=c*(1-k)+pc*k; c=mix(c,(188,176,150),kn*.8*stitch(sd+.0042,p+q,.0011,.0095)); c*=(1-kn*.35*hat(sd-.0010,.0018))[...,None]; hgt+=kn*.0010*ss(.001,-.0015,sd); put(m,c)
# ---- sash: red wool band wound several times, creases along the band
m=G('sash'); c=np.ones((R,R,3))*np.array([132,38,33])/255; c*=(1+.05*grain+.07*str_u+.05*slub_v+.05*n_big)[...,None]; b=G('sash/band'); vv=V+.006*np.sin(U*7)+.004*np.sin(U*17+1); wr=(vv/.027)%1; c*=(1-b*(.42*ss(.16,.0,wr)+.10*ss(.84,1.,wr)))[...,None]; c=mix(c,(162,58,47),b*.30*hat(wr-.72,.15)); hgt+=b*(.0020*ss(.0,.35,wr)*ss(1.02,.80,wr)+.0004*str_u); e=G('sash/end'); c=mix(c,(98,25,24),e*.5*(np.sin(2*np.pi*V/.034)>.86)); c=mix(c,(198,150,86),e*.8*(hat(V+.236,.0035)+hat(V+.222,.0025))); hgt+=e*(.0003*np.sin(2*np.pi*U/.0042)); c=mix(c,(118,30,26),e*ss(-.205,-.32,V)*.0); put(m,c)
# ---- cap: red knitted wool, faded on top, darker rolled rim
m=G('cap'); kn=np.sin(2*np.pi*U/.0066); pu=np.sin(2*np.pi*V/.0052+np.abs(((U/.0066+.25)%1)-.5)*4.5); c=np.ones((R,R,3))*np.array([151,55,46])/255; c*=(1+.030*kn+.010*pu+.045*grain+.045*n_fine+.06*n_big+.05*n_mid)[...,None]; c=mix(c,(182,92,74),.42*ss(.0,1.8,n_big+.5*n_mid)); hgt+=m*(.00017*kn+.00005*pu+.00006*n_fine); r_=G('cap/rim'); c=mix(c,(88,30,30),r_*.72); hgt+=r_*.0002*pu; put(m,c)
# ---- rope: three strands
m=G('rope'); CI=2*np.pi*.0072; ph=(3*U/CI+3*V/.050)%1; prof=np.sqrt(np.clip(1-(2*ph-1)**2,0,1)); fib=np.sin(2*np.pi*(9*U/CI-V/.0075)+2.2*n_mid)*.5+.5*noise(1.2,5,9); c=np.ones((R,R,3))*np.array([190,163,116])/255; c*=(.50+.55*prof**.8)[...,None]*(1+.10*fib+.05*grain+.05*n_big)[...,None]; c=mix(c,(126,98,62),.55*ss(.35,.0,prof)); hgt+=m*(.0021*prof+.00018*fib); put(m,c)
# ---- sandals: sewn rope sole, washed canvas, dark ribbons
m=G('sandals/sole'); st=np.abs(np.sin(np.pi*V/.0062)); dia=np.sin(2*np.pi*(U/.0070+V/.0062*.5)); c=np.ones((R,R,3))*np.array([184,154,104])/255; c*=(.62+.42*st+.10*dia+.06*grain)[...,None]; c=mix(c,(116,92,62),.5*ss(.010,.0,V)); hgt+=m*(.0011*st+.0004*dia); put(m,c)
m=G('sandals/upper'); c=np.ones((R,R,3))*np.array([190,177,148])/255; c*=(1+.05*slub_u+.05*slub_v+.03*grain+.05*n_big)[...,None]; c=mix(c,(150,122,84),.55*ss(.022,.0,np.minimum(V,.15-V))+.2*ss(.3,1.5,n_mid)); c=mix(c,(120,96,66),.6*stitch(np.minimum(V,.15-V)-.012,U,.0010,.007)); hgt+=m*.00012*(slub_u+slub_v); put(m,c)
m=G('sandals/tie'); c=np.ones((R,R,3))*np.array([58,48,44])/255*(1+.08*grain+.06*slub_u)[...,None]; put(m,c); log('painted')
# ---- creases: valleys darker, ridges rubbed lighter
n=nm_; sm=gaussian_filter(n,(3.2,3.2,0)); nx,ny=sm[...,0],sm[...,1]; dv=(np.roll(nx,-1,1)-np.roll(nx,1,1))+(np.roll(ny,1,0)-np.roll(ny,-1,0)); dv=gaussian_filter(dv,1.6)/PX*.0005*4; tk=G('trousers'); col*=np.where(tk,1+np.clip(.45*dv,-.26,.14),1+np.clip(.55*dv,-.34,.16))[...,None]; rs=np.zeros((R,R)); [rs.__setitem__(G(k),v) for k,v in (('shirt',.26),('vest',.24),('trousers',.16),('cap',.16))]; col*=(1+rs*np.clip(REL/.0055,-1.,.55))[...,None]      # valleys of the folds lie in shade, ridges are rubbed
AK=np.full((R,R),.86); AK[G('shirt')]=.60          # the shirt keeps some light in the armpit: the arm also lifts
if QU or 'keepao' in sys.argv: a=np.load(A+'/wip/cloth_ao.npy'); a=a.reshape(R,2048//R,R,2048//R).mean((1,3)); col*=(1-(1-a)*AK)[...,None]          # occlusion of the last full run
elif 'noao' not in sys.argv:
    from hide import C,turn; M=C['idle'][0]; B=load(); ps=[]; q=np.load(A+'/wip/skin_hi.npz'); ch=q['chart']; ps.append((squash(q['V']),q['T'][~np.isin(ch,(2,3))],q['W'])); 
    for nme in ('hair',): d=load_part(nme); ps.append((d['V'],d['T'],d['W']))
    ps.append((squash(Z['V']),Z['T'],Z['W'])); ly=lambda X,W: (lambda tm:np.einsum('ikl,il->ik',tm[:,:3,:3],X)+tm[:,:3,3])(np.einsum('ij,jkl->ikl',W.astype('f8'),M)); O=[(ly(a,w),t) for a,t,w in ps]; o=np.r_[0,np.cumsum([len(a) for a,_ in O])]; bv=BVH(np.concatenate([a for a,_ in O]),np.concatenate([t+o[i] for i,(_,t) in enumerate(O)])); P=O[-1][0]; tm=np.einsum('ij,jkl->ikl',Z['W'].astype('f8'),M); T=Z['T']; Np=nrm(np.einsum('nckl,ncl->nck',tm[T][:,:,:3,:3],Z['N'].astype('f8'))); r5=512; res=np.zeros((r5,r5)); cnt=np.zeros((r5,r5))
    for g in range(int(Z['ME'].max())+1):
        k=(Z['ME']==g)&(Z['K']!=2); pi,cv,_=raster(Z['TU'][k],np.concatenate([P[T[k]],Np[k]],-1),r5); a=ao(pi[cv][:,:3],pi[cv][:,3:],bv,40,.16,.004,.9)*.6+ao(pi[cv][:,:3],pi[cv][:,3:],bv,24,.035,.003,1.)*.4; res[cv]+=a; cnt[cv]+=1
    cv=cnt>0; a=np.ones((r5,r5)); a[cv]=res[cv]/cnt[cv]; a,_=dilate(a[...,None],cv,10); a=gaussian_filter(a[...,0],.7); a=np.asarray(Image.fromarray(a.astype('f4')).resize((R,R),Image.BICUBIC)); a=np.clip(a,0,1); np.save(A+'/wip/cloth_ao.npy',a.astype('f4')); col*=(1-(1-a)*AK)[...,None]**np.array([1.,1.04,1.06]); log('occlusion',a[cv.repeat(R//r5,0).repeat(R//r5,1)].min().round(2),a.mean().round(2))
# his left armpit lies in deep shade and is painted calm; the two ends of the rim of the cap meet in front: same brightness there
def pit(pw):
    k=np.isin(Z['G'],[i for i,n in enumerate(names) if n.startswith('shirt')])&(pw[Z['T']].max(1)>0); q,cv,_=raster(Z['TU'][k],pw[Z['T'][k]][...,None],R); q,_=dilate(q,cv,8); return np.clip(gaussian_filter(q[...,0],2.),0,1)
PIT=pit(at_.armpit(Z['V'],Z['W'])[0]); PR=pit(at_.armpit_r(Z['V'],Z['W'])[0]); col*=(1-PIT[...,None]*np.array([.60,.62,.64]))*(1-PR[...,None]*np.array([.26,.29,.32])); PIT=np.maximum(PIT,PR)          # the right one only shows when he lifts the arm: less dark
i=names.index('cap/rim'); x,y,a,b,_r=rect[i].astype(int); sl=slice(R-(y+b)*SS,R-y*SS); c0,c1=(x+at_.PAD)*SS,(x+a-at_.PAD)*SS; n_=44*SS; e=6*SS; lf=lambda q:gaussian_filter(q.mean(1),(3*SS,0)); m0,m1=lf(col[sl,c0:c0+e]),lf(col[sl,c1-e:c1]); t_=(m0+m1)/2; f_=(1-sstep(0,n_,np.arange(n_)))[None,:,None]; col[sl,c0:c0+n_]*=1+(np.clip(t_/np.maximum(m0,1e-3),.4,2.5)[:,None]-1)*f_; col[sl,c1-n_:c1]*=1+(np.clip(t_/np.maximum(m1,1e-3),.4,2.5)[:,None]-1)*f_[:,::-1]; col[sl,x*SS:c0]=col[sl,c0:c0+1]; col[sl,c1:(x+a)*SS]=col[sl,c1-1:c1]
g=np.clip(col,.0,1); im=g.reshape(R0,SS,R0,SS,3).mean((1,3)); lum=im.mean(2); print('brightness',{k:im[G(k)[::SS,::SS]].mean(0).round(2).tolist() for k in ('shirt','vest','trousers','cap','sash','rope')}); Image.fromarray((np.clip(im,0,1)*255+.5).astype('u1')).save(A+'/tex/cloth.png')
nn=np.zeros_like(nm_); gx=(np.roll(hgt,-1,1)-np.roll(hgt,1,1))/(2*PX); gy=(np.roll(hgt,1,0)-np.roll(hgt,-1,0))/(2*PX); lim=1.1; l=np.hypot(gx,gy); k=np.minimum(1,lim/np.maximum(l,1e-6)); gx*=k; gy*=k; zc=np.maximum(nm_[...,2],.2); nn=nrm(np.stack([nm_[...,0]/zc-gx,nm_[...,1]/zc-gy,np.ones((R,R))],-1)); nn=nrm(nn*(1-.85*PIT[...,None])+np.array([0,0,1.])*.85*PIT[...,None]); nn=nrm(nn.reshape(R0,SS,R0,SS,3).mean((1,3))); Image.fromarray(((nn*.5+.5)*255+.5).astype('u1')).save(A+'/tex/cloth_n.png'); log('done')
