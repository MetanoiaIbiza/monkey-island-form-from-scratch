# facelib.py : the face as numbers: vertex groups, eye frames (corner to corner axis, lid edges as angles), jaw joint, expression units (CC0) on the base mesh. used by shapes.py, eyes, lashes, teeth
import gzip; from tbase import *; from uvmap import body_tris; from eyeset import eyes_of
UN=S+'/hero/blender_user/extensions/user_default/mpfb/data/targets/expression/units/caucasian/'
_u={}
def unit(n):
    """expression unit as (n,3) field in Blender metres"""
    if n not in _u:
        d=np.zeros((19158,3))
        for l in gzip.open(UN+n+'.target.gz','rt'):
            q=l.split()
            if len(q)==4 and not l.startswith('#'): x,y,z=map(float,q[1:]); d[int(q[0])]=(x*.1,-z*.1,y*.1)
        _u[n]=d
    return _u[n]
class Head:
    def __init__(s):
        z=np.load(A+'/wip/base.npz'); s.z=z; s.co=z['co']; s.T,s.UV,_=body_tris(z); I=np.load(A+'/wip/islands.npz'); s.isl=I['isl']; n=list(z['gnames']); s.g=lambda k:z['gid'][z['gptr'][n.index(k)]:z['gptr'][n.index(k)+1]]; bn=list(z['bn']); W=z['W']; s.hw=W[:,bn.index('head')]; s.nw=W[:,bn.index('neck_01')]; s.eyes=eyes_of(z); s.N=vnorm(s.co,s.T,False)
        E={}
        for q in z['Q']:
            if q.max()>=13380: continue
            for k in range(4):
                a,b=int(q[k]),int(q[(k+1)%4])
                if a!=b: E.setdefault(a,set()).add(b); E.setdefault(b,set()).add(a)
        s.E=E; s.lid={'l':s._lids(I['1_8'],8),'r':s._lids(I['1_7'],7)}; s.mring=I['1_6']; s.sock={'l':np.unique(s.T[s.isl==8]),'r':np.unique(s.T[s.isl==7])}
        tm=s.co[s.g('ears')]; s.tmj=np.array([0,tm[:,1].min()-.004,s.co[s.g('joint-mouth')].mean(0)[2]+.004])      # hinge of the jaw: just in front of the ears
    def _lids(s,rim,isl):
        """edge of the lids as a loop, eye frame and the lid edges as angle over the place along the eye"""
        sd='l' if isl==8 else 'r'; c,r,_=s.eyes[sd]; p=s.co[rim]; L=[int(rim[np.argmax(p[:,2])])]; rs=set(int(v) for v in rim)
        while True:
            nx=[v for v in s.E[L[-1]] if v in rs and v not in L]
            if not nx: break
            L.append(nx[0])
        L=np.array(L); p=s.co[L]; i0,i1=int(np.argmin(np.abs(p[:,0]))),int(np.argmax(np.abs(p[:,0]))); a,b=p[i0],p[i1]; e1=nrm(b-a); f=np.array([0,-1.,0]); f=nrm(f-e1*(f@e1)); up=np.cross(f,e1); up=up if up[2]>0 else -up
        o=dict(c=np.array(c),r=float(r),e1=e1,e2=up,e3=f,rim=L,inner=int(L[i0]),outer=int(L[i1])); t,ph,rho=s.pol(o,p); k0,k1=sorted((i0,i1)); A_=np.arange(k0,k1+1); B_=np.r_[np.arange(k1,len(L)),np.arange(0,k0+1)]; u,l=(A_,B_) if ph[A_].mean()>ph[B_].mean() else (B_,A_)
        for k,i in (('u',u),('l',l)): j=i[np.argsort(t[i])]; o[k]=(t[j],ph[j],rho[j],L[j])
        return o
    @staticmethod
    def pol(o,p):
        """place along the eye t, angle phi (up +) round the axis through both corners, distance rho from that axis"""
        q=np.asarray(p)-o['c']; h=q@o['e2']; d=q@o['e3']; return q@o['e1'],np.arctan2(h,d),np.hypot(h,d)
    @staticmethod
    def unpol(o,t,ph,rho): return o['c']+t[...,None]*o['e1']+(rho*np.sin(ph))[...,None]*o['e2']+(rho*np.cos(ph))[...,None]*o['e3']
    def ball(s,o,t): return np.sqrt(np.maximum(o['r']**2-t*t,(.25*o['r'])**2))
if __name__=='__main__':
    h=Head(); print('jaw joint',h.tmj.round(4),'mouth ring',len(h.mring))
    for s in 'lr': o=h.lid[s]; tu,pu,ru,_=o['u']; tl,pl,rl,_=o['l']; print(s,'centre',o['c'].round(4),'r',round(o['r'],5),'corners',h.co[o['inner']].round(4),h.co[o['outer']].round(4)); print('  upper t mm',(tu*1e3).round(1),'deg',np.degrees(pu).round(0),'off mm',((ru-h.ball(o,tu))*1e3).round(2)); print('  lower t mm',(tl*1e3).round(1),'deg',np.degrees(pl).round(0),'off mm',((rl-h.ball(o,tl))*1e3).round(2))
    for u in ('eye-left-closure','mouth-open','mouth-retraction','mouth-pursing','mouth-protusion','mouth-compression','mouth-corner-puller','mouth-depression','eyebrows-left-up','eyebrows-left-down','eyebrows-left-inner-up'): d=unit(u); L=np.linalg.norm(d,axis=1); i=L.argmax(); print(u,'max mm',(L.max()*1e3).round(1),'at',h.co[i].round(3),'moved',int((L>1e-5).sum()))
