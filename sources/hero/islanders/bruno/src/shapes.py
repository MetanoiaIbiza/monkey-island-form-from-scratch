# shapes.py : the 14 face shapes as movement of the base mesh -> wip/shapes.npz (names, D (14,n,3) metres). lids roll round the eyeball, the jaw turns round its hinge, lips and brows start from the CC0 expression units and are corrected for this face
from facelib import *
NAMES=['blink_l','blink_r','squint','wide','brow_up','brow_down','brow_sad','open','ee','oo','mbp','fv','smile','frown']
rings=lambda h,sd,n:_walk(h,h.lid[sd]['rim'],n,set(h.sock[sd].tolist()))
def _walk(h,R,n,sock):
    """ring number of every vertex round the lid edge: 0 the edge, 1.. outwards over the skin, -1.. inwards into the socket"""
    k=np.full(len(h.co),999); k[R]=0
    for sgn,ins in ((1,False),(-1,True)):
        cur=list(R); seen=set(R.tolist())
        for i in range(1,n+1):
            nx=set(v for a in cur for v in h.E[a] if v not in seen and ((v in sock)==ins)); seen|=nx; cur=list(nx); k[cur]=sgn*i
    return k
class Lids:
    """both lids of one eye: edges over the place along the eye, and the movement for given amounts (parts of the opening)"""
    def __init__(s,h,sd):
        s.h,s.o=h,h.lid[sd]; o=s.o; s.k=k=rings(h,sd,15); s.i=i=np.flatnonzero(np.abs(k)<900); s.n=k[i]; s.t,s.ph,s.rho=h.pol(o,h.co[i]); s.off=s.rho-h.ball(o,s.t)
        s.up=np.zeros(len(i),bool); s.E={}
        for n in (3,11):                                        # visible edge (outer rim of the lid margin) and the line that stands still under the brow
            j=np.flatnonzero(s.n==n); a,b=j[np.argmin(s.t[j])],j[np.argmax(s.t[j])]; mid=lambda t:np.interp(t,[s.t[a],s.t[b]],[s.ph[a],s.ph[b]])
            for u in (1,0): q=j[(s.ph[j]>=mid(s.t[j]))==bool(u)]; q=np.unique(np.r_[q,a,b]); q=q[np.argsort(s.t[q])]; s.E[n,u]=(s.t[q],s.ph[q],s.off[q])
        at=lambda n,u,c:np.interp(s.t,s.E[n,u][0],s.E[n,u][c]); s.pu,s.pl=at(3,1,1),at(3,0,1); s.fu=at(11,1,2); s.gap=np.maximum(s.pu-s.pl,0); s.up=s.ph>=(s.pu+s.pl)/2; s.B=sstep(np.radians(2),np.radians(16),s.gap)
        n=np.maximum(s.n,3); s.hu=np.clip(1-(n-3)/8,0,1); s.hl=np.clip(1-(n-3)/9,0,1)
    def move(s,upper=0.,lower=0.,over=0.,roll=0.,puff=0.):
        """upper/lower: how far each edge travels towards the other one (part of the opening, negative = opens wider); roll: how much the upper lid lies smooth on the ball"""
        h=s.h; dp=np.where(s.up,-(upper*s.gap+over*s.B)*s.hu,(lower*s.gap)*s.hl); n=np.maximum(s.n,3); q=np.clip((n-3)/8,0,1); lay=1.35e-3+(s.fu-1.35e-3)*q**2.3; off=s.off.copy(); m=s.up&(s.n>=3)&(s.n<11); off[m]+=(roll*s.B*(np.minimum(lay,s.off+.8e-3)-s.off))[m]
        ml=~s.up&(s.n>=3); off[ml]+=(puff*s.B*np.exp(-((n-6)/2.2)**2))[ml]; P=h.unpol(s.o,s.t,s.ph+dp,h.ball(s.o,s.t)+off); D=np.zeros_like(h.co); D[s.i]=P-h.co[s.i]; return s.calm(D)
    def calm(s,D,n=14):
        """the corners of the eye: the movement runs out softly there instead of puckering"""
        h=s.h; free=s.i[(s.B<.97)&(np.abs(s.n)<13)]; nb=[np.array(sorted(h.E[v])) for v in free]; w=(1-s.B[(s.B<.97)&(np.abs(s.n)<13)])[:,None]
        for _ in range(n): D[free]=D[free]*(1-.8*w)+.8*w*np.array([D[q].mean(0) for q in nb])
        return D
JAW=dict(at=(-.0552,1.7157),deg=8.9)                         # hinge (y,z) and angle of `open` at 1.0
def hinge(P,deg=JAW['deg'],w=None):
    """movement of points with the jaw (Blender space)"""
    P=np.asarray(P,float); c,s_=math.cos(math.radians(deg)),math.sin(math.radians(deg)); y,z=P[...,1]-JAW['at'][0],P[...,2]-JAW['at'][1]; D=np.stack([0*y,c*y-s_*z-y,s_*y+c*z-z],-1); return D if w is None else D*np.asarray(w)[...,None]
# front of the tooth rows (metres): y over x. edges: upper teeth end at z ZU, lower teeth at ZL
ZU,ZL=1.6583,1.6590
arch=lambda x,up:(-.1512 if up else -.1484)+(.0053*(x*1e3)**2+2.73e-5*(x*1e3)**4)*1e-3
def rub(h,D,jaw=0.,gap=.9e-3):
    """keeps the lips in front of the teeth: corrects the movement D of the lip vertices; jaw = part of the full jaw opening in this shape"""
    P=h.co+D; sel=h.lipz; x=np.clip(np.abs(P[sel,0]),0,.031); lo=h.lower[sel]; Y=P[sel,1].copy(); q=P[sel].copy()
    if jaw: q[lo]-=hinge(h.co[sel][lo],JAW['deg']*jaw)*1.0
    lim=np.where(lo,arch(x,0),arch(x,1))-gap; lim0=h.co[sel,1]+1e-4; need=q[:,1]-np.maximum(lim,np.where(h.co[sel,1]>lim,lim0,lim)); D=D.copy(); D[sel,1]-=np.maximum(need,0); return D
class Lips:
    """fits the border of the lips (inner edge, 38 vertices) to a given curve and lets the correction run out over the skin"""
    def __init__(s,h):
        rs=set(h.mring.tolist()); co=h.co; L=[int(h.mring[np.argmin(co[h.mring][:,0])])]
        while True:
            nx=[v for v in h.E[L[-1]] if v in rs and v not in L]
            if not nx: break
            L.append(nx[0])
        L=np.array(L); k=int(np.argmax(co[L][:,0])); a,b=L[:k+1],np.r_[L[k:],L[:1]]; up,lo=(a,b) if co[a][:,2].mean()>co[b][:,2].mean() else (b,a); s.h=h; s.L=L; s.up=np.isin(L,np.setdiff1d(up,lo)); s.corner=np.isin(L,np.intersect1d(up,lo)); s.x0=np.abs(co[L][:,0]).max(); s.u=np.abs(co[L][:,0])/s.x0; s.sg=np.sign(co[L][:,0]); s.p=co[L]
        import scipy.sparse as sp, scipy.sparse.linalg as sl; skin=np.zeros(len(co),bool); skin[np.unique(h.T[h.isl==1])]=True; from scipy.spatial import cKDTree
        d,_=cKDTree(s.p).query(co); s.reg=np.flatnonzero(skin&(d<.034)&(co[:,1]<-.095)); ix=-np.ones(len(co),int); ix[s.reg]=np.arange(len(s.reg)); I,J,V=[],[],[]
        for n,v in enumerate(s.reg): q=[ix[w] for w in h.E[v] if ix[w]>=0]; I+=[n]*len(q)+[n]; J+=q+[n]; V+=[-1/len(q)]*len(q)+[1.]
        A_=sp.csr_matrix((V,(I,J)),shape=(len(s.reg),)*2); B=A_.T@A_; fix=np.isin(s.reg,L)|(d[s.reg]>.027); s.fix=fix; s.free=~fix; s.solve=sl.factorized(sp.csc_matrix(B[s.free][:,s.free])); s.B=B[s.free][:,fix]; s.ix=ix
    def fit(s,D,P):
        """D movement of all vertices, P wanted places of the lip border -> corrected movement"""
        c=np.zeros((len(s.reg),3)); c[s.ix[s.L]]=P-(s.p+D[s.L]); f=c[s.fix]; r=-(s.B@f); c[s.free]=np.stack([s.solve(r[:,k]) for k in range(3)],1); D=D.copy(); D[s.reg]+=c; return D
    def curve(s,xc,zc,top,low,p=2.2,q=None):
        """places on a lens: half width xc, height of the corners zc, top and low edge in the middle (mm over the rest line)"""
        q=q or p; u=s.u; f=np.maximum(1-u**p,0)**(1/q); P=s.p.copy(); P[:,0]=s.sg*xc*1e-3*u; P[:,2]=1.6590+1e-3*np.where(s.up,zc+(top-zc)*f,zc+(low-zc)*f); return P
def bump(h,c,r,v,p=2.):
    """soft push v (metres) round the point c with radii r (x,y,z); both sides of the face for x>0"""
    o=np.zeros_like(h.co)
    for sx in ((1,-1) if c[0] else (1,)):
        q=((h.co-np.array(c)*[sx,1,1])/np.array(r)); w=np.exp(-(q*q).sum(1)**(p/2)); o+=w[:,None]*np.array(v)*[sx,1,1]
    o[h.isl0]=0; return o
def main():
    h=Head(); D={}; co=h.co; n0=13380; U=lambda **k:sum(unit(a.replace('_','-'))*b for a,b in k.items())
    used=np.zeros(len(co),bool); used[np.unique(h.T[np.isin(h.isl,(1,6,7,8))])]=True; used|=(h.nw>.3)&(np.arange(len(co))<n0); h.isl0=~used
    # lips: which vertices belong to the lower lip, and which lie close enough to the teeth to care
    mid=np.interp(np.abs(co[:,0]),[0,.0236],[.5*(co[537,2]+co[540,2]),co[h.mring][:,2][np.abs(co[h.mring][:,0]).argmax()]]); h.lower=co[:,2]<mid; h.lipz=np.flatnonzero(used&(np.abs(co[:,0])<.030)&(co[:,1]<-.130)&(co[:,2]>1.6435)&(co[:,2]<1.6735)&(np.isin(np.arange(len(co)),h.T[h.isl==1])))
    L={s:Lids(h,s) for s in 'lr'}
    # how much brows, cheeks and mouth may move the lids: nothing at their edge, everything from the brow on
    keep=np.ones(len(co))
    for s in 'lr': l=L[s]; keep[l.i]=np.minimum(keep[l.i],sstep(3.5,11,np.where(np.abs(l.n)<900,np.maximum(l.n,0),99)))
    K=keep[:,None]
    for s in 'lr': D['blink_'+s]=L[s].move(.76,.24,over=np.radians(1.5),roll=1.)
    cheek=bump(h,(.044,-.128,1.712),(.020,.030,.013),(0.,-.0012,.0034))
    D['squint']=sum(L[s].move(.14,.34,puff=.8e-3) for s in 'lr')+cheek*K*.9+U(eyebrows_left_down=.25,eyebrows_right_down=.25)*K
    D['wide']=sum(L[s].move(-.27,-.05) for s in 'lr')+U(eyebrows_left_up=.35,eyebrows_right_up=.35)*K
    D['brow_up']=(U(eyebrows_left_up=1.2,eyebrows_right_up=1.2,eyebrows_left_inner_up=1.0,eyebrows_right_inner_up=1.0,eyebrows_left_extern_up=.6,eyebrows_right_extern_up=.6)+bump(h,(.026,-.150,1.790),(.040,.05,.022),(0,-.0005,.0038)))*K
    D['brow_down']=(U(eyebrows_left_down=1.05,eyebrows_right_down=1.05)+bump(h,(.015,-.164,1.752),(.011,.03,.011),(-.0030,-.0012,-.0012))+bump(h,(0,-.164,1.744),(.007,.03,.010),(0,-.0014,-.0010)))*K+sum(L[s].move(.05,.05) for s in 'lr')
    D['brow_sad']=(U(eyebrows_left_inner_up=1.45,eyebrows_right_inner_up=1.45)+bump(h,(.043,-.150,1.757),(.013,.03,.012),(0,0,-.0022))+bump(h,(.012,-.160,1.758),(.013,.03,.014),(-.0014,-.0004,.0016)))*K+sum(L[s].move(.06,.0) for s in 'lr')
    # mouth
    M=Lips(h); u=M.u; mm=1e-3; rest=M.p; low=~M.up&~M.corner; k=JAW['deg']/7.15*.45
    # open: the lower lip goes with the jaw, the corners half of the way, both lips a little off the teeth
    P=M.curve(21.4,-8.2,1.9,-17.6,2.5); jw=np.where(low,1-.5*u**5,np.where(M.corner,.5,.5*u**5)); P[:,1]=rest[:,1]+hinge(rest,JAW['deg'],jw)[:,1]-.4*mm; D['open']=M.fit(U(mouth_open=k),P)
    P=M.curve(27.0,1.6,4.0,-4.2,2.4); P[:,1]=rest[:,1]+.6*mm+3.4*mm*u**2; D['ee']=M.fit(U(mouth_retraction=.70,mouth_upward_retraction=.22)+cheek*K*.25,P)
    P=M.curve(8.6,-1.6,4.4,-7.6,2.0); P[:,0]=M.sg*8.6*mm*np.sin(np.clip(u,0,1)*np.pi/2)**.9; f=np.sqrt(np.maximum(1-(P[:,0]/(8.6*mm))**2,0)); P[:,2]=1.6590+mm*np.where(M.up,-1.6+6.0*f,-1.6-6.0*f); P[:,1]=-.1690+.0068*(P[:,0]/(8.6*mm))**2; D['oo']=M.fit(U(mouth_pursing=.80,mouth_protusion=.72),P)
    P=rest.copy(); P[:,2]=1.6590+mm*np.where(low,-.5,-.1)+(rest[:,2]-1.6590)*.35-.4*mm*u**2; P[:,1]+=2.1*mm*(1-.6*u**2); P[:,0]*=1.02; D['mbp']=M.fit(U(mouth_compression=.85),P)
    P=rest.copy(); f=np.maximum(1-u**2.4,0); P[:,2]+=np.where(M.up,3.3*f,-.4*f)*mm; P[:,1]+=np.where(low,4.4*f,2.0*f)*mm; D['fv']=M.fit(U(mouth_elevation=.30)+bump(h,(0,-.158,1.6535),(.022,.02,.008),(0,.0030,.0022)),P)
    # smile: corners 6 mm up, 6 mm out and back round the teeth, the lips stay closed, cheeks bulge up below the eyes
    P=rest.copy(); P[:,0]=rest[:,0]*(1+.25*u**1.3); P[:,2]+=mm*(6.6*u**2.1-.7*(1-u**2)); P[:,1]+=mm*(4.0*u**2+.5); D['smile']=M.fit(U(mouth_corner_puller=1.25)+cheek*K*1.55+bump(h,(.041,-.138,1.690),(.014,.03,.016),(.0010,-.0020,.0022)),P)
    P=rest.copy(); P[:,0]=rest[:,0]*(1-.03*u**2); P[:,2]+=mm*(-6.2*u**2.0+1.3*(1-u**2)); P[:,1]+=mm*(.8*u**2-.6*(1-u**2)); D['frown']=M.fit(U(mouth_depression=1.15,mouth_elevation=-.10)+bump(h,(0,-.156,1.632),(.018,.02,.010),(0,-.0018,.0020)),P)
    for k_ in ('ee','oo','mbp','fv','smile','frown','open'): D[k_]*=K if k_ in ('smile','ee') else 1.
    cav=np.setdiff1d(np.unique(h.T[h.isl==6]),h.mring)
    for d in D.values(): d[cav]=0; d[h.isl0]=0; d[np.linalg.norm(d,axis=1)<4e-6]=0
    np.savez(A+'/wip/shapes.npz',names=np.array(NAMES),D=np.stack([D[k] for k in NAMES]).astype('f4')); return h,D
if __name__=='__main__': h,D=main(); [print(k,'max mm',(np.linalg.norm(D[k],axis=1).max()*1e3).round(2),'moved',int((np.linalg.norm(D[k],axis=1)>1e-6).sum()),'lower lip',(D[k][493]*1e3).round(1),'upper',(D[k][468]*1e3).round(1)) for k in NAMES]
