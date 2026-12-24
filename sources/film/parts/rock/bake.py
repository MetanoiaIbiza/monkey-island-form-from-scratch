# colours, plants, haze, what the camera sees, outline, waterline -> vedra.npz (read by rock.py)
from sculpt import *
KNEE=1
mix=lambda a,b,t:a+(b-a)*t[:,None]
def grain(p,s,o,seed,sz=1.): return noise(p[:,0]/s,p[:,1]/s,p[:,2]/(s*sz),o,seed)
def colours(V,N,crk,k=1.,veg=1.,fan=0.):
    p=V; z=p[:,2]; d=beds(p[:,0],p[:,1],z,P); f_,rb=bednum(d,39.*k,30); g_,rs=bednum(d,8.6*k,80); up=N[:,2]
    n8,n2=grain(p,9*k+1,4,71),grain(p,2.6*k+.6,3,72); m=np.clip(.5+.50*n8+.34*n2+.66*(rs-.5)+.62*(rb-.5),0,1); c_=mix(np.array([.135,.112,.098]),np.array([.390,.320,.248]),m)
    c_=mix(c_,np.array([.34,.185,.095]),np.clip(sstep(.05,.42,grain(p,42*k,3,73,1.6)+.45*(rb-.5)),0,1)*.55); c_=mix(c_,np.array([.165,.152,.165]),sstep(.05,.40,grain(p,36*k,3,74,1.4)-.35*(rs-.5))*.55)
    wall=1-sstep(.35,.65,up); st=grain(p,2.9*k+.5,3,75,13.); c_=c_*(1-.42*sstep(.05,.35,st+.25*n8)*wall)[:,None]; st=grain(p,4.2*k+.5,3,76,11.); c_=mix(c_,np.array([.30,.135,.062]),sstep(.12,.42,st)*wall*.45); c_=c_*(1-.55*crk)[:,None]
    ledge=sstep(.45,.75,up); c_=mix(c_,np.array([.30,.25,.19]),ledge*.45)                                     # dust and broken stone lie on every ledge
    zone=sstep(9*k,34*k,z+14*k*grain(p,40*k,3,78)); wood=sstep(-.22,.16,grain(p,34*k,4,79)+.10*(up-.6)); soil=sstep(.42,.70,up+.25*n8)*zone; gr=soil*(.35+.65*wood)*veg; c_=mix(c_,mix(np.array([.105,.100,.050]),np.array([.060,.072,.034]),wood),gr*.9)
    fan=np.broadcast_to(fan,z.shape); c_=mix(c_,mix(np.array([.27,.225,.175]),np.array([.40,.34,.265]),np.clip(.5+.8*grain(p,5,3,91)+.5*grain(p,1.7,2,92),0,1)),fan*.85*(1-.75*gr*(grain(p,16,3,93)>.10))); gr=gr*(1-fan*.85*(grain(p,16,3,93)<.12)); wet=2.0*k**.5+1.6*grain(p,14,2,81)+1.2*n2; c_=c_*(1+.25*sstep(20*k,8*k,z)*sstep(4,8,z))[:,None]; c_=mix(c_,np.array([.030,.028,.026]),sstep(wet+1.8,wet,z)*.92); c_=c_*(1-.93*hole(p,k))[:,None]; return np.clip(c_,.01,.9),gr,wood
def hole(p,k):      # inside the cave it is black
    if k<1: return np.zeros(len(p))
    c_=P.cave; t=np.clip(p[:,2]/c_[2],0,1); w=c_[3]*(1-t)**.55*(1+.25*t); return (np.abs(p[:,0]-c_[0]-c_[4]*t*t)<w+4)*(p[:,2]<c_[2]+3)*CAVE(p)
def CAVE(p): return sstep(CY-7,CY+7,p[:,1])
CY=-1e3
def haze(W,k=1.):
    az,el=azel(W); dist=np.hypot(W[:,0],W[:,1]); a=1-np.exp(-(dist/1350.)**1.2*k*(.105+.140*np.exp(-W[:,2]/110)+.035*np.exp(-W[:,2]/16))); h=[-16,-4,3,9,13,18,27]
    return np.stack([np.interp(az,h,[.33,.35,.42,.62,.82,.80,.76]),np.interp(az,h,[.28,.265,.28,.35,.41,.40,.39]),np.interp(az,h,[.50,.47,.41,.33,.28,.30,.33]),a],1)
def seen(W,T,px=1336*1.7,grow=2):      # triangles the camera sees, plus their neighbours
    X,Y,z=project(W,px); x0,y0=X.min()-2,Y.min()-2; w,h=int(X.max()-x0)+3,int(Y.max()-y0)+3; Z,I=raster(np.stack([X-x0,Y-y0,z],1),T,w,h,True); on=np.zeros(len(T),bool); on[np.unique(I[I>=0])]=True; v=np.zeros(len(W),bool); v[T[on].ravel()]=True
    vis=v.copy()
    for _ in range(grow): on=v[T].any(1); v[T[on].ravel()]=True
    return on,vis
def blob(n=0):
    t=(1+5**.5)/2; v=np.array([[-1,t,0],[1,t,0],[-1,-t,0],[1,-t,0],[0,-1,t],[0,1,t],[0,-1,-t],[0,1,-t],[t,0,-1],[t,0,1],[-t,0,-1],[-t,0,1]],float); q=np.array([[0,11,5],[0,5,1],[0,1,7],[0,7,10],[0,10,11],[1,5,9],[5,11,4],[11,10,2],[10,7,6],[7,1,8],[3,9,4],[3,4,2],[3,2,6],[3,6,8],[3,8,9],[4,9,5],[2,4,11],[6,2,10],[8,6,7],[9,8,1]]); return v/np.linalg.norm(v,axis=1)[:,None],q
def plants(V,N,gr,wood,vis,dens=.10,pines=150,k=1.,seed=5,size=(.8,1.9)):
    r=np.random.default_rng(seed); bv,bq=blob(); out=[]
    i=np.where(vis&(N[:,2]>.30)&(gr>.12))[0]; i=i[r.uniform(size=len(i))<np.clip(gr[i],0,1)**1.3*dens*(.25+1.2*wood[i])]; i=i[r.uniform(size=len(i))<.9]
    def add(c_,s,col,shade=.55):
        n=len(c_); th=r.uniform(0,6.28,n); R=np.stack([np.cos(th),np.sin(th)],1); j=1+r.uniform(-.24,.24,(n,12)); b=bv[None]*j[...,None]*s[:,None,:]; x=b[...,0]*R[:,None,0]-b[...,1]*R[:,None,1]; y=b[...,0]*R[:,None,1]+b[...,1]*R[:,None,0]; v=np.stack([x,y,b[...,2]],-1)+c_[:,None]; q=(bq[None]+12*np.arange(n)[:,None,None]).reshape(-1,3); cc=col[:,None]*(shade+(1-shade)*np.clip(.5+.6*bv[None,:,2:3]+r.uniform(-.2,.2,(n,12,1)),0,1.2)); out.append((v.reshape(-1,3),q,cc.reshape(-1,3)))
    n=len(i); s=r.uniform(*size,n)*(.7+.6*r.uniform(size=n)**3); col=mix(np.array([.040,.052,.022]),np.array([.095,.095,.040]),r.uniform(size=n)**1.6); add(V[i]+N[i]*.25,np.stack([s,s*r.uniform(.8,1.2,n),s*r.uniform(.6,.9,n)],1),col); m=n
    # pines: a few round or flat crowns on a short stem, bent by the wind
    j=np.where(vis&(N[:,2]>.35)&(gr>.25)&(V[:,2]>18*k)&(V[:,2]<290*k))[0]; w=(gr[j]*wood[j])**1.5*(1.25-V[j,2]/(300*k)); j=r.choice(j,min(pines,len(j)),False,w/w.sum()) if pines else j[:0]
    for q in range(4): n=len(j); kt=min(1,.45+.55*k); s=r.uniform(1.5,2.7,n)*kt; off=np.stack([r.uniform(-1.5,1.7,n),r.uniform(-1.4,1.4,n),(1.7+q*1.15)*r.uniform(.8,1.15,n)],1)*kt; add(V[j]+off,np.stack([s,s,s*r.uniform(.5,.75,n)],1)*(1-.13*q),mix(np.array([.030,.044,.020]),np.array([.060,.074,.030]),r.uniform(size=n)),.45)
    v=np.concatenate([o[0] for o in out]); o_=np.cumsum([0]+[len(o[0]) for o in out]); q=np.concatenate([o[1]+a for o,a in zip(out,o_)]); print('bushes',m,'pines',len(j),'triangles',len(q)); return v,q.astype(np.int32),np.concatenate([o[2] for o in out])
def cut(W,Q,on2,arr):
    n=len(Q); q=Q[on2[:n]|on2[n:]]; u=np.unique(q); m=np.full(len(W),-1,np.int32); m[u]=np.arange(len(u)); return W[u],m[q],[a[u] for a in arr],u
def bake():
    T0=time.time(); d=np.load(ME+'work/mesh.npz'); V,Q,W,N=[d[k] for k in 'VQWN']; o={}; t=tri(Q); on,vis=seen(W,t); global CY; m=(np.abs(V[:,0]-P.cave[0])>P.cave[3]+4)&(np.abs(V[:,0]-P.cave[0])<P.cave[3]+14)&(V[:,2]>4)&(V[:,2]<20)&vis; CY=float(np.median(V[m,1])) if m.any() else -1e3; print('cave mouth at',round(CY)); F_=d['sed']; fi_=np.clip(((V[:,1]-Y0)/c).round().astype(int),0,NY-1),np.clip(((V[:,0]-X0)/c).round().astype(int),0,NX-1); fan=F_[fi_]*(np.abs(V[:,2]-d['H'][fi_])<5); col,gr,wood=colours(V,N,V[:,3],1.,1.,fan); hz=haze(W); hz[:,3]*=(1-.62*hole(V,1.))*(1-.50*sstep(4.2,2.2,V[:,2]-1.6*grain(V[:,:3],14,2,81))); w,q,(cc,hh),u=cut(W,Q,on,[col,hz]); o.update(v_main=w,q_main=q,c_main=cc,h_main=hh)
    pv,pq,pc=plants(V[:,:3],N,gr,wood,vis); pw=world(pv); o.update(v_green=pw,q_green=pq,c_green=pc,h_green=haze(pw))
    rim(o); H=d['H']; k=5; hs=H[::k,::k]-7-13*(ys[::k,None]<30); xs2,ys2=np.meshgrid(xs[::k],ys[::k]); m=hs.shape; ii=np.arange(hs.size).reshape(m); bq=np.stack([ii[:-1,:-1],ii[:-1,1:],ii[1:,1:],ii[1:,:-1]],-1).reshape(-1,4); keep=(hs.ravel()[bq]>-9).any(1); bw=world(np.stack([xs2.ravel(),ys2.ravel(),hs.ravel()],1)); bq=bq[keep]; t2=np.concatenate([tri(q),tri(bq)+len(w)]); on2,_=seen(np.concatenate([w,bw]),t2,1336*1.7,0); n0,n1=2*len(q),len(bq); bad=on2[n0:n0+n1]|on2[n0+n1:]; print('hidden back',n1,'seen and dropped',int(bad.sum())); bq=bq[~bad]; pl=world(np.array([[P.cave[0]-24,-172,-4],[P.cave[0]+26,-172,-4],[P.cave[0]+26,-172,36],[P.cave[0]-24,-172,36]],float)); bq=np.concatenate([bq,[[len(bw)+i for i in range(4)]]]); bw=np.concatenate([bw,pl]); cc_=np.full((len(bw),3),.2); cc_[-4:]=.01; o.update(v_core=bw,q_core=bq.astype(np.int32),c_core=cc_,h_core=haze(bw)*np.r_[np.ones(len(bw)-4),np.full(4,.30)][:,None]**np.array([0,0,0,1]))      # the hidden back, only for shadows
    s=np.load(ME+'work/small.npz')
    for n,k_,pn,dn in (('stack',.52,0,.05),('nell',.62,20,.10)):
        V2,Q2,W2,N2=[s[n+'_'+a] for a in 'VQWN']; t2=tri(Q2); on2,vis2=seen(W2,t2); c2,g2,wo2=colours(V2,N2,V2[:,3],k_,.9 if n=='nell' else .5); h2=haze(W2,1.15); h2[:,3]*=1-.45*sstep(2.8,1.4,V2[:,2]); w2,q2,(cc2,hh2),_=cut(W2,Q2,on2,[c2,h2]); o.update({'v_'+n:w2,'q_'+n:q2,'c_'+n:cc2,'h_'+n:hh2}); az,ds=(-11.3,1290.) if n=='stack' else (21.6,1560.)
        pv,pq,pc=plants(V2[:,:3],N2,g2,wo2,vis2,dn,pn,k_,9,(.5,1.3)); pw=world(pv,math.radians(az),ds); o.update({'v_'+n+'g':pw,'q_'+n+'g':pq,'c_'+n+'g':pc,'h_'+n+'g':haze(pw,1.15)})
    fill(o); names=[k[2:] for k in o if k.startswith('v_')]; sv={}
    for n in names: sv['v_'+n]=f32(o['v_'+n]); sv['q_'+n]=o['q_'+n].astype(np.int32); sv['c_'+n]=(np.sqrt(np.clip(o['c_'+n],0,1))*255+.5).astype(np.uint8); sv['h_'+n]=o['h_'+n].astype(np.float16)
    sv['shore']=shore(sv); np.savez(ME+'vedra.npz',**sv); print('baked',{n:len(sv['q_'+n]) for n in names},round(time.time()-T0,1)); outline(sv)
def shore(sv,px=1336*3.):      # line where the rock comes out of the water, as the camera sees it: x, y, piece number
    W,T,I_=[],[],[]; o=0
    for k,n in enumerate(('main','stack','nell')): q=tri(sv['q_'+n]); w=sv['v_'+n]; W.append(w); T.append(q+o); o+=len(w); I_.append(np.full(len(q),k))
    W=np.concatenate(W).astype(np.float32); T=np.concatenate(T); W[:,2]=np.where(W[:,2]<.25,W[:,2]-40,W[:,2]); X,Y,z=project(W,px); x0,x1=X.min()-3,X.max()+3; y0,y1=-26*px/1336,14*px/1336; w,h=int(x1-x0),int(y1-y0); Z,I=raster(np.stack([X-x0,Y-y0,z],1),T,w,h,True); m=I>=0; m2=m&(np.arange(h)[:,None]+y0<9.5*px/1336); r=[]
    X_=np.arange(w); low=np.where(m2.any(0),h-1-np.argmax(m2[::-1],0),-1); ok=low>=0; dz=np.where(ok,Z[np.maximum(low,0),X_],0); pc=np.where(ok,np.concatenate(I_)[np.maximum(I[np.maximum(low,0),X_],0)],-1); a=math.radians(2.5); xx=(X_+.5+x0)/px*dz; x=xx*math.cos(a)+dz*math.sin(a)+CAM[0]; y=-xx*math.sin(a)+dz*math.cos(a)+CAM[1]; step=2; out=np.stack([x,y,pc,np.where(ok,dz,0)],1)[::step]; print('shore',len(out),'columns, on land',int((out[:,2]>=0).sum())); return out.astype(np.float32)
def outer(sky):      # only what is joined to the open sky, no pinholes
    out=np.zeros_like(sky); out[0]=sky[0]; h,w=sky.shape
    for _ in range(40):
        n0=out.sum()
        for y in range(1,h): out[y]|=out[y-1]&sky[y]
        for x in range(1,w): out[:,x]|=out[:,x-1]&sky[:,x]
        for x in range(w-2,-1,-1): out[:,x]|=out[:,x+1]&sky[:,x]
        for y in range(h-2,-1,-1): out[y]|=out[y+1]&sky[y]
        if out.sum()==n0: break
    return out
def rim(o,names=('main','green'),px=1336*2.,wide=3.2):      # plants, dust and edges against the light: a thin line of gold along the outline near the hidden sun
    Ws=np.concatenate([o['v_'+n] for n in names]).astype(np.float32); T,k=[],0
    for n in names: q=o['q_'+n]; T.append((tri(q) if q.shape[1]==4 else q)+k); k+=len(o['v_'+n])
    X,Y,z=project(Ws,px); x0,y0=X.min()-12,Y.min()-12; w,h=int(X.max()-x0)+13,int(Y.max()-y0)+3; Z,I=raster(np.stack([X-x0,Y-y0,z],1),np.concatenate(T).astype(np.int32),w,h,True); sky_=outer(I<0); far=np.where(sky_,0,9).astype(np.float32); far[int(-y0)-2:]=9      # not along the water
    for s in range(1,8):
        g=np.minimum(np.minimum(np.roll(far,1,0),np.roll(far,-1,0)),np.minimum(np.roll(far,1,1),np.roll(far,-1,1))); g2=np.minimum(np.minimum(np.roll(far,(1,1),(0,1)),np.roll(far,(-1,1),(0,1))),np.minimum(np.roll(far,(1,-1),(0,1)),np.roll(far,(-1,-1),(0,1)))); far=np.minimum(far,np.minimum(g+1,g2+1.41))
    k=0
    for n in names:
        m=len(o['v_'+n]); xi=np.clip((X[k:k+m]-x0).astype(int),0,w-1); yi=np.clip((Y[k:k+m]-y0).astype(int),0,h-1); front=z[k:k+m]<Z[yi,xi]+14; d=far[yi,xi]; az,el=azel(o['v_'+n]); a=np.hypot((az-11.4),(el-3.3)); r=np.clip(1-(d-1)/wide,0,1)*front*(.92*np.exp(-a/2.3)+.42*np.exp(-a/7.)); hz=o['h_'+n].astype(float); A=1-(1-hz[:,3])*(1-r); c_=(hz[:,:3]*(hz[:,3]*(1-r))[:,None]+np.array([1.9,.80,.30])*r[:,None])/np.maximum(A,1e-4)[:,None]; o['h_'+n]=np.concatenate([c_,A[:,None]],1); k+=m
FILL=(-148.,42.,np.array([.245,.235,.58]))      # azimuth, height and colour of the soft violet light of the evening sky behind the camera
def fill(o,n_=30):      # this light is baked (no noise, no render time): it brings out beds and ledges in the shade side
    names=[k[2:] for k in o if k.startswith('v_')]; W,T,k=[],[],0
    for n in names: q=o['q_'+n]; W.append(o['v_'+n]); T.append((tri(q) if q.shape[1]==4 else q)+k); k+=len(o['v_'+n])
    W=f32(np.concatenate(W)); T=np.concatenate(T).astype(np.int32); N=normals(W,T); L=dirv(*FILL[:2]); S=np.zeros(len(W)); wsum=0
    for d in fib(n_):
        w=max(0,float(d@L)-.15)**1.2
        if w<=0 or d[2]<.05: continue
        S+=w*shadow(W,N,T,d,1.6,2.0)*np.maximum(N@f32(d),0); wsum+=w
    S/=wsum; k=0
    for n in names: m=len(o['v_'+n]); hz=o['h_'+n].astype(float); a=np.maximum(hz[:,3:],.02); F_=np.asarray(o['c_'+n],float)*FILL[2]*S[k:k+m,None]; o['h_'+n]=np.concatenate([hz[:,:3]+F_*(1-a)/a,a],1); k+=m
    print('fill: mean',round(float(S.mean()),3))
def outline(sv=None):
    sv=sv or np.load(ME+'vedra.npz'); az=np.arange(-30,40,.02); el=np.zeros(len(az))
    for n in ('main','green','stack','stackg','nell','nellg'):
        w=sv['v_'+n].astype(float); q=sv['q_'+n]; q=tri(q) if q.shape[1]==4 else q; p=w-np.array([.22,-3.80,6.81]); a=np.degrees(np.arctan2(p[:,0],p[:,1])); e=np.degrees(np.arctan2(p[:,2],np.hypot(p[:,0],p[:,1])))
        for x,y in ((0,1),(1,2),(2,0)):
            a0,a1,e0,e1=a[q[:,x]],a[q[:,y]],e[q[:,x]],e[q[:,y]]
            for f_ in (0,.25,.5,.75,1): i=np.clip(np.round((a0+(a1-a0)*f_+30)/.02).astype(int),0,len(az)-1); np.maximum.at(el,i,e0+(e1-e0)*f_)
    el=np.maximum(el,0); out=np.concatenate([[[-180,0]],np.stack([az,el],1),[[180,0]]]); np.save(ME+'outline.npy',out); r=.265
    def cover(a): A,E=np.meshgrid(np.linspace(-r,r,81),np.linspace(-r,r,81)); m=A*A+E*E<=r*r; return (np.interp(a+A,az,el)>3.3+E)[m].mean()
    A=np.arange(8,15,.01); cv=np.array([cover(a) for a in A]); i=np.where(cv>=.5)[0]; print('sun half hidden at azimuth',round(A[i[-1]],2) if len(i) else None,'cover at 11.4:',round(cover(11.4),2),'summit el',round(el.max(),2),'az',round(az[el.argmax()],2)); return out
if __name__=='__main__': bake()
