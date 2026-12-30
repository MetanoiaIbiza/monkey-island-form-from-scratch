# unseen.py [lo=1] [least=6] : takes the strips of hair away that nobody ever sees (counted from 54 sides in five poses; mostly the inner layers under the cap) -> wip/part_hair.npz (lo=1: part_hair_m)
import gamerender as G, inspect; from gamerender import *; import sys
opt=dict(a.split('=') for a in sys.argv[1:]); suf='_m' if opt.get('lo','0')=='1' else ''; least=int(opt.get('least',6))
s=inspect.getsource(G.grender).replace('def grender(','def ids(').split('; ar=(P[:,1,0]')[0]+'; return tid'; ns=dict(vars(G)); exec(s,ns); ids=ns['ids']          # the viewer up to the point where it knows which triangle stands in front
d=np.load(A+'/wip/clips.npz'); C=d['clip']; KEYS='blink_l blink_r squint wide brow_up brow_down brow_sad open ee oo mbp fv smile frown'.split(); PS=[load_part(n+suf) for n in ('skin','clothes','rope','hair')]
T=PS[3]['T']; n=len(PS[3]['V']); lab=np.arange(n)
while True:                                                     # triangles that hang together are one strip
    m=lab[T].min(1); l2=lab.copy(); np.minimum.at(l2,T.ravel(),np.repeat(m,3)); l2=l2[l2]
    if (l2==lab).all(): break
    lab=l2
u,comp=np.unique(lab[T[:,0]],return_inverse=True); most=np.zeros(len(u),'i8'); off=sum(len(p['T']) for p in PS[:3])
for clip,t,sh in (('listen',1.,{}),('listen',1.,dict(open=1.)),('think',1.3,{}),('laugh',1.2,dict(smile=1.,open=.5)),('greet',1.1,{})):
    m=d['M'][C==clip][int(t*30)]; Q=[]
    for p in PS:
        q=dict(p); V=p['V'].astype('f8')
        if 'D' in p:
            for k,w in sh.items(): V=V+w*p['D'][KEYS.index(k)]
        tm=np.einsum('ij,jkl->ikl',p['W'].astype('f8'),m); q['V']=np.einsum('ikl,il->ik',tm[:,:3,:3],V)+tm[:,:3,3]; Q.append(q)
    for az in range(-160,181,20):
        for el in (-28,-6,18):
            a,e=math.radians(az),math.radians(el); g=np.array([0,-.11,1.36]); v=np.array([math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)]); tid=ids(Q,tuple(g+1.1*v),tuple(g),30.,(620,620),1,'day',-2.4); most=np.maximum(most,np.bincount(comp[tid[tid>=off]-off],minlength=len(u)))
# under the chin the cut ends of a few inner locks stood out between the others like chips: whatever shows its end there from the front goes away
KD_=PS[3]['kind']; V0=PS[3]['V']; g=V0[T]; chip=(KD_[T[:,0]]==0)&(np.abs(g[...,0]).max(1)<.045)&(g[...,1].max(1)>-.150)&(g[...,2].max(1)>1.370)&(g[...,2].max(1)<1.392)&(np.ptp(g[...,1],axis=1)>.021); gone=np.zeros(len(u),bool)
for rnd in range(4):
    see=np.zeros(len(T),int); left=np.flatnonzero(~gone[comp]); H=dict(PS[3],T=T[left],TU=PS[3]['TU'][left],NC=PS[3]['NC'][left])
    for az in (-25,0,25):
        a=math.radians(az); gg=np.array([0,-.13,1.40]); tid=ids([PS[0],H],tuple(gg+np.array([math.sin(a),-math.cos(a),0])*.5),tuple(gg),22.,(700,700),1,'day',-2.4); t=tid[tid>=len(PS[0]['T'])]-len(PS[0]['T']); see[left]=np.maximum(see[left],np.bincount(t,minlength=len(left)))
    b_=np.unique(comp[chip&(see>12)]); b_=b_[~gone[b_]]; gone[b_]=True; print('chips under the chin:',len(b_))
    if not len(b_): break
most[gone]=0
q=dict(np.load(A+f'/wip/part_hair{suf}.npz',allow_pickle=True)); keep=most[comp]>least; used,ix=np.unique(q['T'][keep],return_inverse=True); print('strips',len(u),'| unseen',int((most<=least).sum()),'| triangles',len(T),'->',int(keep.sum()),'| points',n,'->',len(used))
q['T']=ix.reshape(-1,3).astype(q['T'].dtype)
for k in ('TU','NC'): q[k]=q[k][keep]
for k in ('V','W','C','kind'): q[k]=q[k][used]
q['D']=q['D'][:,used]
for k in q:
    if k not in ('V','T','TU','NC','W','C','kind','D','mat'): print('  not cut:',k)
np.savez(A+f'/wip/part_hair{suf}.npz',**q)
