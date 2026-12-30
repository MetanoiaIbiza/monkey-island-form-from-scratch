# touch.py [clip ...] : do hands and forearms go under the clothes of the trunk, in any tenth of a second of the clips? from every point of the arm a ray goes outwards, away from the body axis: cloth on its way = the point lies underneath.
# prints per arm how many moments have more than three points deeper than 2 mm, and the worst ones: (depth in mm, points, second, bone, garment)
import sys; from tbase import *; import acts
sk=acts.Skel.stored(A+'/wip/rig.npz'); B=load(); names=np.array(list(B.bi)); S_=load_part('skin'); C_=load_part('clothes'); q=np.load(A+'/wip/at_clothes.npz'); nm=[str(n) for n in np.load(A+'/wip/atlas.npz')['names']]; gn=np.array([nm[g] for g in q['G']]); trunk=np.array([(n.split('/')[0] in('bodice','apron','skirt')) and not n.endswith(('bow','tie','lace')) for n in gn]); Tc=C_['T'][trunk]; Gc=gn[trunk]; dom=names[S_['W'].argmax(1)]
def lay(p,M): t=np.einsum('ij,jkl->ikl',p['W'].astype('f8'),M); return np.einsum('ikl,il->ik',t[:,:3,:3],p['V'])+t[:,:3,3]
if __name__=='__main__':
    for c in (sys.argv[1:] or list(acts.CLIPS)):
        T,fn=acts.CLIPS[c]; out={'l':[],'r':[]}
        for t in np.arange(0,T,.1):
            M=np.asarray(acts.mats(sk,fn(sk,float(t)))); X,Y=lay(S_,M),lay(C_,M); b=BVH(Y,Tc); at=lambda n:(M[B.bi[n]]@np.r_[B.head[n],1.])[:3]; a0,a1=at('pelvis'),at('neck_01'); ax=nrm(a1-a0)
            for s in 'lr':
                k=np.flatnonzero([d.endswith('_'+s) and d.split('_')[0] in('hand','index','middle','ring','pinky','thumb','lowerarm') for d in dom]); p=X[k]; o=p-a0-((p-a0)@ax)[:,None]*ax; h,f=b.ray(p,nrm(o),.06); d=np.where(f>=0,h,0.); n=int((d>.002).sum())
                if n>3: j=int(np.argmax(d)); out[s].append((round(float(d[j]*1000),1),n,round(float(t),1),str(dom[k[j]]),str(Gc[f[j]])))
        for s in 'lr': o=sorted(out[s],reverse=True); print(f'{c:7}{s}: {len(o):3} moments under the cloth',o[:4],flush=True)
