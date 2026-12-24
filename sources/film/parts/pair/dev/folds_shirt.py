# sculpts drape folds into the simulated shirt: long folds that hang from the straps and wander slowly sideways, creases at the bent waist, pull at the shoulders, cloth puffed up between the straps.  data/shirt_sim.npz -> data/shirt.npz
import sys; sys.dont_write_bytecode=True; sys.path[:0]=['.']; import numpy as np; from scipy import sparse; from scipy.spatial import cKDTree; from pair_geo import *
G=float(sys.argv[1]) if len(sys.argv)>1 else 1.7      # strength of the folds
d=dict(np.load('data/shirt_sim.npz')); m=d['mean'].astype('f8'); q=d['quad'].astype('i8'); pc=d['piece']; Fl,Bl,Fr,Br,Sl,Sr,C=range(7); n=len(m); T=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]])
f=np.cross(m[T[:,1]]-m[T[:,0]],m[T[:,2]]-m[T[:,0]]); N=np.zeros_like(m); [np.add.at(N,T[:,k],f) for k in range(3)]; N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-15
i,j=q.ravel(),q[:,[1,2,3,0]].ravel(); A=sparse.csr_matrix((np.ones(2*len(i)),(np.r_[i,j],np.r_[j,i])),shape=(n,n)); A.data[:]=1; A=sparse.diags(1/np.asarray(A.sum(1)).ravel())@A
for _ in range(12): N=N+.6*(A@N-N)
N/=np.linalg.norm(N,axis=1,keepdims=True); inn=lambda *k:np.isin(np.arange(n),np.unique(q[np.isin(pc,k)]))
p=Geo(cloth={}).p['hero_straps']; sv=skin(p['co'],p['bi'],p['bw'],d['M0'].astype('f4'))[0]; ds=cKDTree(sv).query(m)[0]; ss=lambda u:np.clip(u,0,1)**2*(3-2*np.clip(u,0,1)); free=ss((ds-.009)/.030)
x,y,z=m.T; back=ss((y+.005)/.05)*inn(Bl,Br,Fl,Fr); H=np.zeros(n); MD=[]; rng=np.random.default_rng(11); ridge=lambda u,s,v=.26:np.exp(-(u/s)**2)-v*np.exp(-((u-2.0*s)/(1.1*s))**2)-v*np.exp(-((u+2.0*s)/(1.1*s))**2)
# long folds: place at the hem, slope, where they begin, height mm, width
for k,(x0,sl,zt,a,s) in enumerate(((.178,-.10,1.20,6.5,.0135),(.128,-.16,1.225,9.,.0165),(.073,-.12,1.17,6.5,.013),(.016,-.06,1.255,9.5,.017),(-.044,.04,1.13,6.5,.013),(-.096,-.03,1.17,8.5,.0155),(-.150,-.10,1.05,6.5,.0135))):
    h=np.clip((zt-z)/(zt-.82),0,1.05); c=x0+sl*(z-.83)+.007*np.sin(z*17+k*2.1)*h; w=back*free*h**.75*a; H+=w*ridge(x-c,s*(.8+.35*h)); e=.002; dv=(ridge(x-c-e,s*(.8+.35*h))-ridge(x-c+e,s*(.8+.35*h)))/(2*e); MD.append((k,w*dv*h*.0085))
seg=lambda P,Q,s,a,soft=.35:(lambda r,L,t:a*ridge((x-P[0])*-(Q[1]-P[1])/L+(z-P[1])*(Q[0]-P[0])/L,s)*ss(t/soft)*ss((1-t)/soft))(None,np.hypot(Q[0]-P[0],Q[1]-P[1]),((x-P[0])*(Q[0]-P[0])+(z-P[1])*(Q[1]-P[1]))/((Q[0]-P[0])**2+(Q[1]-P[1])**2))
for P,Q,s,a in (((-.30,1.142),(-.01,1.070),.0095,3.1),((-.29,1.088),(-.09,.982),.0125,3.7),((-.26,1.020),(-.11,.978),.0090,1.7),((.21,1.120),(.06,1.060),.011,3.0),       # bent waist
                ((.215,1.385),(.055,1.225),.0105,4.6),((.225,1.330),(.095,1.190),.0115,4.2),((.17,1.445),(.05,1.330),.0095,3.4),                                                    # from the left shoulder to the strap
                ((-.255,1.300),(-.115,1.205),.0100,4.4),((-.25,1.350),(-.075,1.265),.0105,3.8),((-.20,1.410),(-.07,1.335),.0095,3.0)): H+=back*free*seg(P,Q,s,a)
H+=back*5.5*(1-np.exp(-(ds/.032)**2))*ss((z-1.10)/.10)*ss((1.47-z)/.05)                                                                                                     # puffed up between the straps
for S,sg in ((Sl,1),(Sr,-1)):
    k=inn(S); c=m[k].mean(0); u,_,vt=np.linalg.svd(m[k]-c,full_matrices=False); J=d['M0']; ax=vt[np.argmax(np.abs(vt@np.array([sg*.5,0,-.86])))]; ax=ax*np.sign(ax@np.array([sg*.5,0,-.86])); l=(m[k]-c)@ax; e1=np.cross(ax,[0,1.,0]); e1/=np.linalg.norm(e1); e2=np.cross(ax,e1); ps=np.arctan2((m[k]-c)@e2,(m[k]-c)@e1); lo,hi=l.min(),l.max(); t=(l-lo)/(hi-lo); h=np.zeros(k.sum())
    for l0,am,p0,s,a in ((.30,.10,.6,.055,4.5),(.50,-.12,2.2,.060,5.0),(.70,.09,-1.2,.055,4.2)): h+=a*ridge(t-l0-am*np.cos(ps-p0),s)*(.55+.45*np.cos(ps-p0-1.))
    H[k]+=h*ss((t-.10)/.15)*ss((1.02-t)/.12)*ss((ds[k]-.012)/.03)
for _ in range(2): H=H+.5*(A@H-H)
U=[d['U'].astype('f4')]; V=[d['V']]; u=np.arange(240)/240*2*np.pi
for k,D in MD:
    D=D+.5*(A@D-D); v=(N*(D*G/1000)[:,None]).ravel(); s=np.abs(v).max()/32000; r=rng.uniform(0,6.283,3); w=.62*np.sin(u+r[0]+k*.5)+.34*np.sin(2*u+r[1]-k*.9)+.22*np.sin(5*u+r[2]-k*1.1); U.append((w*s).astype('f4')[:,None]); V.append(np.round(v/s).astype('i2')[None])
d['mean']=(m+N*(H*G/1000)[:,None]).astype('f4'); d['U']=np.concatenate(U,1); d['V']=np.concatenate(V); np.savez('data/shirt.npz',**d); print('folds mm',np.percentile(H,[1,50,95,99.9]).round(1),'shapes',d['V'].shape)
