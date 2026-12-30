# lashes.py : eyelashes (curved single hairs with a dark root line) and loose hairs of the brows -> wip/part_lashes.npz with the 14 face shapes (D). they are carried by a small frame on the lid edge, so they turn with the lid
from face import *; import shapes; from hairuv import uv
LO='lo' in sys.argv; F_=Face(); B=F_.B; z=np.load(A+'/wip/base.npz'); co=z['co']; D_=np.load(A+'/wip/shapes.npz')['D'].astype('f8'); L=shapes.Lids(co,z); rng=np.random.default_rng(4); V,N,U,T,D=[],[],[],[],[]; n=0
RX=lambda a:np.stack([np.stack([1+0*a,0*a,0*a],-1),np.stack([0*a,np.cos(a),-np.sin(a)],-1),np.stack([0*a,np.sin(a),np.cos(a)],-1)],-2)
def frame(c3,e,cols):
    """roots and axes (sideways, outwards, up) for columns of the lid ring. the axes turn with the lid round the eyeball"""
    r=L.R[e]; k=28; c=L.E[e][0]; cols=np.asarray(cols,float); i=np.floor(cols).astype(int)%k; f=(cols-np.floor(cols))[:,None]; g=lambda q:q[i]*(1-f)+q[(i+1)%k]*f; pt=lambda q:g(.8*q[r['out2']]+.2*q[r['out3']]); P0,P=pt(co),pt(c3); m=nrm(.55*nrm(P0-c)+[0,-.45,0]); u=np.array([0,0,1.])-m*m[:,2:]; u=nrm(u); t=np.cross(m,u); an=lambda p:np.arctan2(p[:,2]-c[2],-(p[:,1]-c[1])); A_=RX(-(an(P)-an(P0))*1.35); q=lambda v:np.einsum('nij,nj->ni',A_,v); return P,q(t),q(m),q(u)
def put(e,cols,loc,nr,tri,uvs):
    """vertices given by lid column and local coordinates (m)"""
    global n; loc=np.asarray(loc,float); f0=frame(co,e,cols); at=lambda f:f[0]+f[1]*loc[:,:1]+f[2]*loc[:,1:2]+f[3]*loc[:,2:3]; v=at(f0); V.append(v); nr=np.asarray(nr,float); N.append(nrm(f0[1]*nr[:,:1]+f0[2]*nr[:,1:2]+f0[3]*nr[:,2:3])); U.append(np.asarray(uvs)); T.append(np.asarray(tri)+n); D.append(np.stack([at(frame(co+d,e,cols))-v for d in D_])); n+=len(v)
for e in 'lr':
    sg=1.; mm=.001
    # upper lid: root line and hairs
    c=np.linspace(.9,15.7,9 if LO else 17); k=len(c); q=(c-c[0])/(c[-1]-c[0]); th=np.interp(q,[0,.15,.6,1],[.10,.35,.62,.45]); lo=np.stack([0*c,.25+0*c,-.40*sg+0*c],1)*mm; hi=np.stack([0*c,np.interp(q,[0,.3,1],[.4,.75,.9]),sg*th],1)*mm; loc=np.stack([lo,hi],1).reshape(-1,3); g=[]
    for i in range(k-1): g+=[(2*i,2*i+1,2*i+3),(2*i,2*i+3,2*i+2)]
    put(e,np.repeat(c,2),loc,np.tile([0,1.,.3*sg],(2*k,1)),g,uv('dark',np.tile([.1,.2],k),np.tile([.3,.6],k)))
    m=20 if LO else 40; cc=np.linspace(1.8,15.4,m)+rng.normal(0,.10,m)
    for i,x in enumerate(cc):
        q=(x-1)/15; ln=np.interp(q,[0,.12,.45,.8,1],[1.5,3.1,5.7,7.6,6.4])*rng.uniform(.70,1.1); side=np.interp(q,[0,.35,.7,1],[-.35,-.05,.35,.75])+rng.normal(0,.12); side*=(1 if frame(co,e,[8.])[1][0,0]*(1 if e=='l' else -1)>0 else -1); w=.34*rng.uniform(.8,1.2)*(1.5 if LO else 1); a0,a1=np.radians(-4+rng.normal(0,5)),np.radians(34+rng.normal(0,8)); d0=np.array([side*.6,np.cos(a0),np.sin(a0)*sg]); d1=np.array([side,np.cos(a1),np.sin(a1)*sg]); p0=np.array([0,.35,.05*sg]); p1=p0+nrm(d0)*ln*.5; p2=p1+nrm(d1)*ln*.5; s=np.array([1.,0,0]); loc=np.array([p0-s*w,p0+s*w,p1-s*w*.62,p1+s*w*.62,p2])*mm
        put(e,np.full(5,x),loc,np.tile([0,.75,.65*sg],(5,1)),[(0,1,3),(0,3,2),(2,3,4)],uv('dark',np.full(5,.5+.3*(i%3-1)),[.2,.2,.5,.5,.8]))
    # lower lid: a few fine hairs in the outer two thirds, the rest is painted on the skin
    m=6 if LO else 13; cc=np.linspace(17.4,23.6,m)+rng.normal(0,.16,m)
    for i,x in enumerate(cc):
        q=(26-x)/9; ln=np.interp(q,[0,.3,.8,1],[1.2,1.9,2.9,2.5])*rng.uniform(.65,1.15); w=.13; side=np.interp(q,[0,1],[-.2,.8])*(1 if frame(co,e,[8.])[1][0,0]*(1 if e=='l' else -1)>0 else -1)+rng.normal(0,.18); d0=nrm([side*.7,1.,-.95]); d1=nrm([side*1.3,.95,-.55]); p0=np.array([0,.22,0]); p1=p0+d0*ln*.55; p2=p1+d1*ln*.45; s_=np.array([w,0,0]); loc=np.array([p0-s_,p0+s_,p1-s_*.7,p1+s_*.7,p2])*mm; put(e,np.full(5,x),loc,np.tile([0,1.,.1],(5,1)),[(0,1,3),(0,3,2),(2,3,4)],uv('dark',[.4,.5,.4,.5,.45],[.2,.2,.5,.5,.8]))
# ---------------- brows: thin tufts that stand off the skin a little
def brow(sx):
    global n; bx=np.array([8.5,13,20,28,36,44,51,57.5])-.9*(sx<0); bz=np.array([1705.4,1707.0,1708.7,1710.2,1711.0,1710.2,1707.6,1703.8])-.5*(sx<0); th=np.array([2.3,3.2,3.7,3.6,3.2,2.6,1.9,1.0]); m=9 if LO else 17
    for i in range(m):
        t=(i+rng.uniform(.2,.8))/m; x=bx[0]+1.5+(bx[-1]-bx[0]-5)*t; dz=rng.uniform(-.55,.45)*np.interp(x,bx,th); an=np.radians(np.interp(t,[0,.12,.3,.55,.8,1],[62,44,22,2,-16,-28])+rng.normal(0,7)); ln=rng.uniform(7.5,10.5)*np.interp(t,[0,.2,.8,1],[.85,1.05,1,.8])
        P,nn=F_.at(np.array([sx*x,sx*(x+np.cos(an)*3)]),np.array([np.interp(x,bx,bz)+dz]*2)+np.array([0,np.sin(an)*3])); g=nrm(P[1]-P[0]); nn=nn[0]; b=np.cross(g,nn); w=rng.uniform(3.6,4.8)*.001; l=ln*.001; a=.20; p0=P[0]-nn*.0002; p1=p0+(g*np.cos(a)+nn*np.sin(a))*l; v=np.array([p0-b*w/2,p0+b*w/2,p1+b*w*.45,p1-b*w*.45]); F0=F_.bvh.near(v); tr=F_.T[F0[1]]; bw=F0[3]
        reg=('b0','b1','b2')[rng.integers(3)]; V.append(v); N.append(np.tile(nrm(nn+.15*g),(4,1))); U.append(uv(reg,[0,1,1,0],[.02,.02,.97,.97])); T.append(np.array([(0,1,2),(0,2,3)])+n); D.append(np.stack([(d[tr]*bw[:,:,None]).sum(1) for d in D_])); n+=4
if 'brows' in sys.argv:
    for sx in (1,-1): brow(sx)
V,N,U,T=map(np.concatenate,(V,N,U,T)); D=np.concatenate(D,1); fl=(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])*N[T].sum(1)).sum(1)<0; T[fl]=T[fl][:,::-1]
W=np.zeros((len(V),len(B.bones))); W[:,B.bi['head']]=1; nm='lashes'+('_lo' if LO else ''); save_part(nm,V,T,U[T],N[T],W,material='pepa_hair',tex='hair.png',rough=.9,alpha='MASK',cut=.45,double=True)
q=dict(np.load(A+f'/wip/part_{nm}.npz')); q['D']=D.astype('f4'); np.savez_compressed(A+f'/wip/part_{nm}.npz',**q); print('lash moves mm',[round(float(np.linalg.norm(d,axis=1).max()*1000),1) for d in D])
