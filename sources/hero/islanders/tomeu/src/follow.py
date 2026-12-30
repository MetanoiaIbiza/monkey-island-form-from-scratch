# follow.py : lets loose parts (hair, lashes, teeth, wet edge of the lids) follow the 14 shapes of the skin
from face import *; from lids import *
class Follow:
    def __init__(s,F=None):
        import shapes as H; s.H=H; q=np.load(A+'/wip/shapes.npz'); s.D=q['D'].astype('f8'); s.K=H.KEYS; s.jaw=q['jaw']; s.low=q['low']; s.ml=q['ml']; s.F=F or Face(); s.L=H.L; s.nk=len(s.K)
        s.up_T=s.F.T[(~s.low[s.F.T]).any(1)]; s.lo_T=s.F.T[s.low[s.F.T].all(1)]; s.bu=BVH(s.F.co,s.up_T); s.bl=BVH(s.F.co,s.lo_T); s.JS=dict(open=1.,ee=.10/H.KO,oo=.14,fv=.05/H.KO)                      # share of the jaw turn in a shape
    def skin(s,P,where=None):
        """movement of the skin next to the points P in all shapes -> (14,n,3). where: 'up' only skin above the mouth line, 'low' only the lower jaw"""
        b,T={None:(s.F.bvh,s.F.T),'up':(s.bu,s.up_T),'low':(s.bl,s.lo_T)}[where]; P=np.asarray(P,float).reshape(-1,3); L,F,D,B=b.near(P); t=T[F]; return np.einsum('knvc,nv->knc',s.D[:,t],B)
    def lid(s,P,sd,up,ring='out2'):
        """points that sit on a lid turn with its edge round the eyeball"""
        P=np.asarray(P,float); c,r,_=s.L.E[sd]; v=s.L.R[sd][ring][np.r_[0,s.L.up,s.L.lo[0]] if up else np.r_[14,s.L.lo]]; x0=np.abs(s.F.co[v,0]); o=np.argsort(x0); a0,h0=s.L.ang(sd,s.F.co[v]); out=np.zeros((s.nk,len(P),3)); q=P-c; a=np.arctan2(q[:,2],-q[:,1]); h=np.hypot(q[:,2],q[:,1]); ax=np.abs(P[:,0])
        for k in range(s.nk):
            m=s.F.co[v]+s.D[k][v]; a1,h1=s.L.ang(sd,m); da=np.interp(ax,x0[o],(a1-a0)[o]); dh=np.interp(ax,x0[o],(h1-h0)[o]); dx=np.interp(ax,x0[o],s.D[k][v,0][o]); n=np.stack([P[:,0]+dx,c[1]-np.cos(a+da)*(h+dh),c[2]+np.sin(a+da)*(h+dh)],1); out[k]=n-P
        return out
    def jawturn(s,P,k=1.):
        """points fixed to the lower jaw"""
        o=np.zeros((s.nk,len(P),3))
        for n,w in s.JS.items(): o[s.K.index(n)]=w*s.H.jawturn(P,s.H.JA,k)
        return o
