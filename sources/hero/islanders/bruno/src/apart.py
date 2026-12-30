# apart.py : the two ends of the neckerchief must stay on top of the smock in every clip, also after the reduction. used by atlas.py with its reduced mesh; run alone it measures the finished parts
from tbase import *
def bary(n): return np.array([(i,j,n-i-j) for i in range(n+1) for j in range(n+1-i)],float)/n
def posed(V,W,M): t=np.einsum('ij,jkl->ikl',W,M); return np.einsum('ikl,il->ik',t[:,:3,:3],V)+t[:,:3,3]
def moments(step): z=np.load(A+'/wip/clips.npz'); return [(str(c),i,z['M'][k]) for c in z['order'] for i,k in enumerate(np.flatnonzero(z['clip']==c)) if i%step==0]
def rim(U):
    """corners on the turned-in border of an end: they may lie in the cloth below"""
    u,v=U[...,0],U[...,1]; return (np.abs(u)>.94*np.abs(u).max())|(v<.985*v.min())
def depth(V,W,T,S,F,n=5,far=.020):
    """points on the triangles T: how far the cloth S below stands out over them at worst (m, > 0 is a visible fault), and in which moment. rays go straight away from the chest"""
    b=bary(n); w=np.full((len(T),len(b)),-far); at=np.zeros(w.shape,int); iv,t=np.unique(T,return_inverse=True); t=t.reshape(-1,3); sv,s=np.unique(S,return_inverse=True); s=s.reshape(-1,3)
    for k,(c,i,M) in enumerate(F):
        X,Y=posed(V[iv],W[iv],M),posed(V[sv],W[sv],M); q=np.cross(Y[s[:,1]]-Y[s[:,0]],Y[s[:,2]]-Y[s[:,0]]); d=nrm(q.sum(0)); B_=BVH(Y,s); P=np.einsum('jk,ikl->ijl',b,X[t]).reshape(-1,3); D=np.broadcast_to(d,P.shape); h,f=B_.ray(P,D,far); g,e=B_.ray(P,-D,far)
        o=np.where((f>=0)&((B_.fn[f]*d).sum(1)>0),h,np.where((e>=0)&((B_.fn[e]*d).sum(1)>0),-g,-far)).reshape(w.shape); m=o>w; w[m]=o[m]; at[m]=k
    return w,at
def lift(V,W,T,U,G,K,names,step=4,gap=.0008,most=.009):
    """moves the scarf ends away from the smock where it would come through; V is changed"""
    F=moments(step); nm=[str(n) for n in names]; fr=T[np.isin(G,[nm.index('smock/Fl'),nm.index('smock/Fr')])&(K==0)]
    for e in ('kerchief/end0','kerchief/end1'):
        m=G==nm.index(e); E=T[m]; R=rim(U[m]); ok=~R.any(1); c=V[np.unique(E)]; S=fr[(np.abs(V[fr].mean(1)-c.mean(0))<[.075,.09,.12]).all(1)]; key=np.unique(np.round(V,6),axis=0,return_inverse=True)[1].ravel(); r0=None
        for rounds in range(5):
            w,a=depth(V,W,E[ok],S,F); r0=r0 or (w.max(),int((w>.0002).sum()),F[a.flat[w.argmax()]][0]); need=np.zeros(key.max()+1); x=np.maximum(w.max(1)+gap,0)*(w.max(1)>0); np.maximum.at(need,key[E[ok]].ravel(),np.repeat(x,3))
            if x.max()<=0: break
            for _ in range(2): z=need.copy(); np.maximum.at(z,key[E].ravel(),np.repeat(need[key[E]].max(1)*.6,3)); need=z          # neighbours come along, so that no spikes grow
            i=np.unique(E); n=nrm(np.cross(V[S[:,1]]-V[S[:,0]],V[S[:,2]]-V[S[:,0]]).sum(0)); V[i]+=n*np.minimum(need[key[i]],.004)[:,None]
        print(f'  {e}: smock stood out by {1000*r0[0]:.1f} mm at {r0[1]} points ({r0[2]}), now {1000*max(w.max(),0):.1f} mm at {int((w>.0002).sum())}, moved by up to {1000*np.linalg.norm(V[np.unique(E)]-c,axis=1).max():.1f} mm, rounds {rounds}')
    return V
if __name__=='__main__':
    Z=np.load(A+'/wip/atlas.npz'); lift(Z['V'].copy(),Z['W'].astype('f8'),Z['T'],Z['TUp'],Z['G'],Z['K'],Z['names'],step=8)
