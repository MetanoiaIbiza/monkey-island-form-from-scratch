# plants made of thin strips and tubes (numpy only): dry grass, hare's-tail grass, seed stalks, rosemary, thyme, savina (juniper). Everything stands on the origin, z up
import numpy as np
def ribbon(C,W,side):
    """strips along the lines C (n,k,3) with widths W (n,k), flat in the direction side (n,3) or (n,k,3)"""
    side=side[:,None] if side.ndim==2 else side; d=side*W[...,None]*.5; n,k,_=C.shape; co=np.stack([C-d,C+d],2).reshape(-1,3); b=np.arange(n)[:,None]*2*k; i=np.arange(k-1)[None]*2; return co,np.stack([b+i,b+i+1,b+i+3,b+i+2],-1).reshape(-1,4)
def unit(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def arcs(r,az,inc,cur,l,seg,root,wob=0.):
    """bent lines: start direction inc from the vertical, bending by cur more along the way"""
    n=len(az); s=np.linspace(0,1,seg+1); th=inc[:,None]+cur[:,None]*s[None]**1.5; ds=l[:,None]/seg; h=np.concatenate([np.zeros((n,1)),np.cumsum(np.sin((th[:,1:]+th[:,:-1])/2)*ds,1)],1); z=np.concatenate([np.zeros((n,1)),np.cumsum(np.cos((th[:,1:]+th[:,:-1])/2)*ds,1)],1); C=np.stack([root[:,None,0]+h*np.cos(az)[:,None],root[:,None,1]+h*np.sin(az)[:,None],z],-1)
    if wob: C[:,1:]+=np.cumsum(r.normal(0,wob,(n,seg,3)),1)*l[:,None,None]
    return C,s
class Mesh:
    """collects pieces with: h = way along the blade, l = length, ph = chance phase, tone = colour number"""
    def __init__(s): s.c=[];s.q=[];s.h=[];s.l=[];s.p=[];s.t=[];s.n=0
    def add(s,co,q,h,l,p,t): m=len(co); s.c.append(co); s.q.append(q+s.n); s.h.append(np.broadcast_to(h,m)); s.l.append(np.broadcast_to(l,m)); s.p.append(np.broadcast_to(p,m)); s.t.append(np.broadcast_to(t,m)); s.n+=m
    def get(s): f=lambda a:np.concatenate(a).astype(np.float32); return f(s.c),np.concatenate(s.q).astype(np.int32),f(s.h),f(s.l),f(s.p),f(s.t)
def tuft(seed,n=70,L=.26,spread=.055,w=.0030,seg=5,fan=1.,stalks=0,SL=.42,hares=0,HL=.30):
    r=np.random.default_rng(seed); M=Mesh(); az=r.uniform(0,2*np.pi,n); rad=spread*np.sqrt(r.uniform(0,1,n)); l=L*r.uniform(.40,1.,n)*(1-.35*rad/spread); root=np.stack([rad*np.cos(az),rad*np.sin(az)],1); C,s=arcs(r,az+r.normal(0,.5,n),np.radians(np.abs(r.normal(7,7,n))+fan*30*rad/spread),np.radians(r.uniform(8,80,n)**1.02),l,seg,root,.012); tw=az+np.pi/2+r.normal(0,.8,n)
    W=w*r.uniform(.7,1.3,n)[:,None]*(1-.92*s[None]**2.4); co,q=ribbon(C,W,np.stack([np.cos(tw),np.sin(tw),0*tw],1)); k=2*(seg+1); M.add(co,q,np.repeat(np.tile(s,n),2),np.repeat(l,k),np.repeat(r.uniform(0,6.28,n),k),np.repeat(r.uniform(0,.5,n),k))
    if stalks:                                                                                        # thin stalks with an ear of small grains
        n=stalks; az=r.uniform(0,6.28,n); l=SL*r.uniform(.7,1.,n); C,s=arcs(r,az,np.radians(r.uniform(2,14,n)),np.radians(r.uniform(5,38,n)),l,9,root[r.integers(len(root),size=n)],.006); co,q=ribbon(C,np.full((n,10),.0017),np.tile([1.,0,0],(n,1))); p=r.uniform(0,6.28,n); M.add(co,q,np.repeat(np.tile(s,n),2),np.repeat(l,20),np.repeat(p,20),.55)
        for i in range(n):
            m=26; u=r.uniform(.66,1.,m); P=np.stack([np.interp(u,s,C[i,:,a]) for a in range(3)],1); d=unit(np.stack([r.normal(0,1,m),r.normal(0,1,m),r.uniform(.6,2.,m)],1)); gl=r.uniform(.010,.019,m)*(1.25-u*.5); G=np.stack([P,P+d*gl[:,None]*.5,P+d*gl[:,None]],1); co,q=ribbon(G,np.tile([.0006,.0034,.0004],(m,1)),unit(np.cross(d,r.normal(0,1,(m,3))))); M.add(co,q,np.repeat(u,6),l[i],p[i],.85)
    if hares:                                                                                         # hare's-tail grass: soft oval heads
        n=hares; az=r.uniform(0,6.28,n); l=HL*r.uniform(.6,1.,n); C,s=arcs(r,az,np.radians(r.uniform(2,20,n)),np.radians(r.uniform(5,45,n)),l,8,root[r.integers(len(root),size=n)]*1.3,.005); co,q=ribbon(C,np.full((n,9),.0015),np.tile([1.,0,0],(n,1))); p=r.uniform(0,6.28,n); M.add(co,q,np.repeat(np.tile(s,n),2),np.repeat(l,18),np.repeat(p,18),.5)
        for i in range(n):
            m=110; ax=unit(C[i,-1]-C[i,-2]); hl=r.uniform(.020,.030); u=r.uniform(0,1,m); e=unit(np.cross(ax,r.normal(0,1,(m,3)))); base=C[i,-1]+ax*(u[:,None]*hl)+e*(.0045*np.sin(np.pi*np.clip(u*.9+.08,0,1)))[:,None]; d=unit(e*.75+ax*r.uniform(.5,1.6,m)[:,None]); hl2=r.uniform(.007,.013,m); G=np.stack([base,base+d*hl2[:,None]*.5,base+d*hl2[:,None]],1); co,q=ribbon(G,np.tile([.0022,.0016,.0002],(m,1)),unit(np.cross(d,r.normal(0,1,(m,3))))); M.add(co,q,1.,l[i],p[i],1.)
    return M.get()
def leafy(seed,stems,L,lean,nl,ll,lw,open_=60.,flower=0.,thin=.0028):
    """small woody shrub: curved twigs set with narrow leaves (rosemary, thyme)"""
    r=np.random.default_rng(seed); M=Mesh(); n=stems; az=r.uniform(0,6.28,n); q0=np.sqrt(r.uniform(0,1,n)); l=L*r.uniform(.55,1.,n)*(1-.30*q0); C,s=arcs(r,az,np.radians(open_*q0+r.uniform(0,8,n)),np.radians(-open_*.72*q0+r.normal(0,14,n)),l,8,np.stack([.05*L*q0*np.cos(az),.05*L*q0*np.sin(az)],1),.02); C[...,0]+=lean[0]*C[...,2]**2/L; C[...,1]+=lean[1]*C[...,2]**2/L; co,q=ribbon(C,thin*(1-.6*s)[None]*np.ones((n,1))*1.0,np.tile([1.,0,0],(n,1))); p=r.uniform(0,6.28,n); M.add(co,q,np.repeat(np.tile(s,n),2),np.repeat(l,18),np.repeat(p,18),0.); co,q=ribbon(C,thin*(1-.6*s)[None]*np.ones((n,1)),np.tile([0,1.,0],(n,1))); M.add(co,q,np.repeat(np.tile(s,n),2),np.repeat(l,18),np.repeat(p,18),0.)
    m=n*nl; i=np.repeat(np.arange(n),nl); u=r.uniform(.22,1.,m)**.8; f=u*8; a=np.minimum(f.astype(int),7); f=(f-a)[:,None]; P=C[i,a]*(1-f)+C[i,a+1]*f; T=unit(C[i,a+1]-C[i,a]); e=unit(np.cross(T,r.normal(0,1,(m,3)))); d=unit(e*r.uniform(.6,1.1,m)[:,None]+T*r.uniform(.5,1.1,m)[:,None]); L2=ll*r.uniform(.65,1.15,m)*(1.15-.45*u); G=np.stack([P,P+d*L2[:,None]*.45,P+d*L2[:,None]],1); co,q=ribbon(G,np.tile([lw*.5,lw,lw*.15],(m,1)),unit(np.cross(d,T))); M.add(co,q,np.repeat(u,6),np.repeat(l[i],6),np.repeat(p[i],6),np.repeat(.35+.3*r.uniform(0,1,m),6))
    if flower:
        m=int(n*flower); i=r.integers(n,size=m); u=r.uniform(.7,1.,m); f=u*8; a=np.minimum(f.astype(int),7); f=(f-a)[:,None]; P=C[i,a]*(1-f)+C[i,a+1]*f; d=unit(r.normal(0,1,(m,3))+[0,0,.6]); G=np.stack([P,P+d*.004,P+d*.008],1); co,q=ribbon(G,np.tile([.002,.0062,.003],(m,1)),unit(np.cross(d,r.normal(0,1,(m,3))))); M.add(co,q,np.repeat(u,6),np.repeat(l[i],6),np.repeat(p[i],6),1.)
    return M.get()
def tube(P,R,sides=7):
    k=len(P); T=unit(np.gradient(P,axis=0)); a=np.array([.3,.9,.2]); N1=unit(np.cross(T,a)); N2=np.cross(T,N1); w=np.linspace(0,2*np.pi,sides,endpoint=False); co=P[:,None]+R[:,None,None]*(np.cos(w)[None,:,None]*N1[:,None]+np.sin(w)[None,:,None]*N2[:,None]); i=np.arange(k*sides).reshape(k,sides); j=np.roll(i,-1,1); return co.reshape(-1,3),np.stack([i[:-1],j[:-1],j[1:],i[1:]],-1).reshape(-1,4)
def sprigs(seed,n=52,R=.17):
    """one cushion of juniper: scaly twigs that fan out"""
    r=np.random.default_rng(seed); M=Mesh(); d=unit(r.normal(0,1,(n,3))+[0,0,.35]); L=R*r.uniform(.55,1.,n); s=np.linspace(0,1,4); C=d[:,None]*(L[:,None]*(.18+.82*s[None]))[...,None]; C[...,2]+=.10*R*s[None]**2; C+=np.cumsum(r.normal(0,.05*R,(n,4,3)),1)*.5; sd=unit(np.cross(d,r.normal(0,1,(n,3)))); co,q=ribbon(C,.0065*(1.1-.7*s)[None]*np.ones((n,1)),sd); M.add(co,q,np.repeat(np.tile(s,n),2),1.,0.,np.repeat(r.uniform(0,1,n),8))
    m=n*11; i=np.repeat(np.arange(n),11); u=r.uniform(.15,1.,m); f=u*3; a=np.minimum(f.astype(int),2); f=(f-a)[:,None]; P=C[i,a]*(1-f)+C[i,a+1]*f; e=unit(sd[i]*np.where(r.random(m)<.5,-1,1)[:,None]+r.normal(0,.35,(m,3))); g=unit(d[i]*1.1+e); l=R*.24*r.uniform(.6,1.2,m)*(1.2-.6*u); G=np.stack([P,P+g*l[:,None]*.5,P+g*l[:,None]+d[i]*l[:,None]*.2],1); co,q=ribbon(G,np.tile([.0040,.0062,.0022],(m,1)),unit(np.cross(g,r.normal(0,1,(m,3))))); M.add(co,q,np.repeat(u,6),1.,0.,np.repeat(r.uniform(0,1,m),6)); return M.get()
def savina(seed,H=2.1,wind=(.55,-.83)):
    """an old juniper bent by the wind: mesh of the wood, places of the cushions (x,y,z,size)"""
    r=np.random.default_rng(seed); co=[];qq=[];n=0; leaf=[]; wd=np.array([*wind,0.])
    def grow(p,d,L,R0,R1,lev,seg):
        nonlocal n
        P=[p]; D_=[d]
        for k in range(seg): d=unit(d+r.normal(0,.17 if lev else .13,3)+wd*(.05+.05*lev)+np.array([0,0,.10 if lev<2 else .04])); p=p+d*L/seg; P.append(p); D_.append(d)
        P=np.array(P); u=np.linspace(0,1,len(P)); R=R0+(R1-R0)*u**.8; R=R*(1+.10*np.sin(u*19+seed+lev)); c,q=tube(P,R,9 if lev==0 else 6 if lev==1 else 4); co.append(c); qq.append(q+n); n+=len(c)
        if lev>=2:
            for k in range(1,len(P)): (r.random()<.86) and leaf.append((*(P[k]+r.normal(0,.05,3)),r.uniform(.7,1.2)))
            return
        for c in range((5,5)[lev]):
            t=r.uniform(.42,1.) if c else 1.; f=t*seg; a=min(int(f),seg-1); q0=P[a]+(P[a+1]-P[a])*(f-a); b=D_[a]; sd=unit(np.cross(b,r.normal(0,1,3))); grow(q0,unit(b*.55+sd*r.uniform(.6,1.1)+[0,0,.12]+wd*.25),H*(.42,.24)[lev]*r.uniform(.7,1.15),np.interp(t,[0,1],[R0,R1])*.68,(.012,.004)[lev],lev+1,(6,4)[lev])
    grow(np.zeros(3),unit(np.array([.10,.25,1.])),H*.50,.088,.050,0,8); grow(np.array([.05,.03,0.]),unit(np.array([.75,-.35,.8])),H*.42,.060,.028,1,7)
    return np.concatenate(co),np.concatenate(qq),np.array(leaf)
def quill(L=.25):
    """goose feather: shaft and vane of single barbs, lying along +z, curved to +x; h = way along the feather"""
    r=np.random.default_rng(4); M=Mesh(); s=np.linspace(0,1,24); cx=.030*s**2; P=np.stack([cx,0*s,s*L],1); c,q=tube(P,.0021*(1-.78*s)+.0002,7); M.add(c,q,np.repeat(s,7),1.,0.,.62)
    for side,wd in ((1,.0165),(-1,.0095)):
        m=150; u=np.linspace(.30,.985,m)+r.normal(0,.0008,m); B=np.stack([np.interp(u,s,P[:,a]) for a in range(3)],1); env=np.clip((u-.27)/.13,0,1)**.7*np.clip((1.012-u)/.20,0,1)**.55; w=wd*env*(1+.05*r.normal(0,1,m)); split=np.sin(u*47+side)>.93; ang=np.radians(37+9*split-12*u); d=np.stack([0*u,side*np.sin(ang),np.cos(ang)],1); t=np.linspace(0,1,4)[None,:,None]; G=B[:,None]+d[:,None]*(w/np.sin(ang))[:,None,None]*t+np.array([1.,0,0])*(.10*w)[:,None,None]*t**2; G[...,2]+=.10*w[:,None]*t[...,0]**2; W=np.tile([.0019,.0020,.0017,.0005],(m,1)); sd=unit(np.cross(d,[1.,0,0])); co,q=ribbon(G,W,sd); M.add(co,q,np.repeat(u,8),1.,0.,np.repeat(.80+.2*r.uniform(0,1,m)-.35*np.clip((u-.80)/.2,0,1),8))
    return M.get()
