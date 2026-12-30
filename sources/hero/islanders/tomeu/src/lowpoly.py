# lowpoly.py [clothes=3340] [cap=800] [round=200] [eyes=280] : thinner copies of finished pieces for the phone version -> wip/part_*_m.npz.  same pictures, same places in them
from kit import *
TGT=dict(clothes=3340,cap=800,round=200,eyes=280)          # clothes: all together; the cap (seen from near, next to the face) has its share in it: thinned to cap, then round more triangles where its outline is angular
for a in sys.argv[1:]: k,v=a.split('='); TGT[k]=int(v)
def thin(name,groups):
    """groups: [(triangles that belong together, how many are to be left, how many of them come back for a round outline)]"""
    d=load_part(name,raw=True); V,o=d['V'],[]
    for k,target,more in groups:
        T=d['T'][k].astype('i8'); v,u,n,w,t,f=split_corners(V,T,d['TU'][k].astype('f8'),d['NC'][k].astype('f8'),d['W'].astype('f8'))
        wb=w@np.random.default_rng(1).normal(0,1,(w.shape[1],3))                                                   # borders between bones count a little: folds stay where the arm bends
        t2=reduce(v,u,n,t,target,wn=.35,wu=.9 if name!='eyes' else .3,err=.2,extra=wb,we=(.10,.10,.10),flags=['LockBorder'] if name=='eyes' else ()); t2=refine(v,u,n,t,t2,more) if more else t2; t2,v,u,n,w=compact(t2,v,u,n,w); o.append((v,t2,u[t2],n[t2],w))
    c=np.r_[0,np.cumsum([len(q[0]) for q in o])]; m={k:x for k,x in d['mat'].items()}; save_part(name+'_m',np.concatenate([q[0] for q in o]),np.concatenate([q[1]+c[i] for i,q in enumerate(o)]),*[np.concatenate([q[j] for q in o]) for j in (2,3,4)],**m)
def of(names,part='clothes'):
    """triangles of the clothes whose place in the picture belongs to these pieces"""
    z=np.load(A+'/wip/atlas.npz',allow_pickle=True); c=load_part(part,raw=True)['TU'].mean(1)*1024; k=np.zeros(len(c),bool)
    for n,(x,y,w,h) in zip(z['names'],z['rect'][:,:4].astype(float)):
        if str(n).split('/')[0] in names: k|=(c[:,0]>=x)&(c[:,0]<x+w)&(c[:,1]>=y)&(c[:,1]<y+h)
    return k
kc=of(('cap',)); thin('clothes',[(~kc,TGT['clothes']-TGT['cap']-TGT['round'],0),(kc,TGT['cap'],TGT['round'])]); thin('eyes',[(np.ones(len(load_part('eyes',raw=True)['T']),bool),TGT['eyes'],0)])
def tuck(spot,clip='greet',frame=33,r=(.018,.042),push=(.003,.009,0)):
    """the coarse shirt came through the front edge of the vest when he lifts the right arm: these points of the shirt go back under it, measured in the raised pose"""
    d=load_part('clothes_m',raw=True); q=load_part('clothes_m'); C=np.load(A+'/wip/clips.npz'); M=C['M'][C['clip']==clip][frame]; tm=np.einsum('ij,jkl->ikl',d['W'].astype('f8'),M); P=np.einsum('ikl,il->ik',tm[:,:3,:3],q['V'].astype('f8'))+tm[:,:3,3]; sh=np.zeros(len(P),bool); sh[d['T'][of(('shirt',),'clothes_m')].ravel()]=True
    x=np.linalg.norm(P-np.array(spot),axis=1); w=np.clip((r[1]-x)/(r[1]-r[0]),0,1); w=w*w*(3-2*w)*sh; V=d['V']+np.einsum('ikl,il->ik',np.linalg.inv(tm[:,:3,:3]),w[:,None]*np.array(push)); print('  shirt tucked under the vest: points',int((w>0).sum())); m=dict(d['mat']); save_part('clothes_m',V,d['T'],d['TU'],d['NC'],d['W'],**m)
tuck((-.150,-.170,1.243))
# the rope is not thinned but built with fewer rings (props.py rope_m): a thin tube would break open
if os.path.exists(A+'/wip/lo_rope_m.npz'):
    d=dict(np.load(A+'/wip/lo_rope_m.npz')); z=np.load(A+'/wip/atlas.npz'); i=[str(n) for n in z['names']].index('rope/ropeA'); ox,oy,rot,k,u0,v0=z['tr'][i]; b=z['box'][i]; p=(d['TU']-[u0,v0])*k; p=np.stack([(b[3]-v0)*k-p[...,1],p[...,0]],-1) if rot else p
    m=load_part('rope',raw=True)['mat']; save_part('rope_m',d['V'],d['T'],(p+[ox,oy])/1024,d['N'],d['W'],**m)
