# light for the pair without rendering: mean irradiance (per watt, with shadows of the pair itself) on the surfaces the film camera sees, for lamps from many directions
import sys; sys.dont_write_bytecode=True; sys.path[:0]=['.','dev']; import numpy as np; from pair_geo import *; from scipy.spatial import cKDTree
import proj as PR
G=Geo(cloth=FILM); C0=np.array([-.25,-.2,6.85]); T_=[float(x) for x in (sys.argv[1] if len(sys.argv)>1 else '12').split(',')]
def setup(t):
    G.pose(t,lambda *a,**k:0.); V=[];N=[];K=[]; names=('trousers','dog_coat','shirt','skin','hero_boots')
    for i,n in enumerate(names):
        p=G.p[n]; v=p['v']; tr=p['vi'][tris(p)]; a,b,c=v[tr[:,0]],v[tr[:,1]],v[tr[:,2]]; nn=np.cross(b-a,c-a); ar=np.linalg.norm(nn,axis=1); V.append((a+b+c)/3); N.append(nn/np.maximum(ar,1e-12)[:,None]); K.append(np.stack([np.full(len(ar),i),ar/2],1))
    V=np.concatenate(V); N=np.concatenate(N); K=np.concatenate(K); q,s,p=PR.proj(t,V); cam=np.array([p[1],p[2],PR.TOP+p[3]]); d=cam-V; dist=np.linalg.norm(d,axis=1); f=(N*d).sum(1)/dist
    ij=np.floor(q[:,:2]/4).astype(int); key=ij[:,0]*100000+ij[:,1]; o=np.argsort(q[:,2]); u,first=np.unique(key[o],return_index=True); near=np.full(len(V),0.); zz=dict(zip(u,q[o[first],2])); near=np.array([zz[k] for k in key]); vis=(f>0)&(q[:,2]<near+.03)&(q[:,2]>0); w=K[:,1]*f/dist**2
    return V,N,K[:,0].astype(int),w*vis,cam,names
for t in T_:
    V,N,I,w,cam,names=setup(t); T=cKDTree(V); az=np.degrees(np.arctan2(cam[0]-C0[0],cam[1]-C0[1]))%360; print('t',t,'camera',cam.round(2),'azimuth seen from the pair',az.round(0))
    rg=np.random.default_rng(3); pick=np.concatenate([rg.choice(np.flatnonzero((I==i)&(w>0)),min(500,int(((I==i)&(w>0)).sum())),replace=False) for i in range(5)]); q=V[pick]; n=N[pick]; k=I[pick]; ww=w[pick]
    def E(L,r=1.):
        ax=C0-L; D=np.linalg.norm(ax); ax/=D; u=np.cross(ax,[0,0,1.]); u/=np.linalg.norm(u); v=np.cross(ax,u); out=np.zeros(len(q)); m=10
        for j in range(m):
            a=j*2.4; rr=r*np.sqrt((j+.5)/m); s=L+rr*(np.cos(a)*u+np.sin(a)*v); d=s-q; dd=np.linalg.norm(d,axis=1); d/=dd[:,None]; cs=np.maximum((n*d).sum(1),0); cl=-(d@ax); free=cs>0
            for h in np.linspace(.05,.9,40):
                ii=np.flatnonzero(free)
                if len(ii)==0: break
                free[ii]&=T.query(q[ii]+n[ii]*.012+d[ii]*h,distance_upper_bound=.013)[0]>.012
            out+=cs*np.maximum(cl,0)/(np.pi*dd**2)*free
        return out/m
    for el in (15,30):
        for a in (90,105,120,135,150,165,180,195,210,225):
            A,B=np.radians(a),np.radians(el); L=C0+4.*np.array([np.sin(A)*np.cos(B),np.cos(A)*np.cos(B),np.sin(B)]); e=E(L); print(f'el {el} az {a}',' '.join(f'{names[i][:8]} {np.average(e[k==i],weights=ww[k==i])*1000:5.1f} (spread {np.sqrt(np.average((e[k==i]-np.average(e[k==i],weights=ww[k==i]))**2,weights=ww[k==i]))*1000:4.1f})' for i in range(5)))
