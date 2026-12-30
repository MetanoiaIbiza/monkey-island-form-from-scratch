# under.py [m] : 1. keeps the brows on top of the skin in all face shapes (runs after skin_part.py and hairs.py)  2. tucks the upper ends of the hair under the beret, so that no cut end of a lock lies on the band. works on the finished (thinned) beret, so it runs after atlas.py and after every hairs.py. changes wip/part_hair.npz
from kit import *; from style import *
def tuck_hair(SUF='',gap=.0009,rounds=40):
    p=A+f'/wip/part_hair{SUF}.npz'; d=dict(np.load(p)); V,T=d['V'].copy(),d['T']; c=load_part('clothes'+SUF,raw=True); Tc=c['T'][c['V'][c['T']][...,2].min(1)>1.752]; b=BVH(c['V'],Tc)
    q=np.array([(i,j,6-i-j) for i in range(7) for j in range(7-i)])/6.; top=np.flatnonzero(V[T][...,2].max(1)>1.755); T_=T[top]; worst=[]
    for _ in range(rounds):
        P=np.einsum('sk,tkd->tsd',q,V[T_]).reshape(-1,3); r=np.hypot(P[:,0]-C0[0],P[:,1]-C0[1]); D=np.c_[(P[:,:2]-C0)/np.maximum(r,1e-6)[:,None],np.zeros(len(P))]; O=np.c_[C0[0]+D[:,0]*.3,C0[1]+D[:,1]*.3,P[:,2]]; H,F=b.ray(O,-D,.3); ro=.3-H; ex=np.where(F>=0,r-(ro-gap),0); worst.append(ex.max())
        if ex.max()<1e-5: break
        k=np.flatnonzero(ex>0); t,s_=k//len(q),k%len(q); zl=P[k,2]; move=np.zeros((len(V),)); cnt=np.zeros(len(V))
        for a in range(3):                                              # only the corners that are above the edge give way
            v=T_[t,a]; up=(V[v,2]>=zl-.0005)*q[s_,a]; den=np.maximum((q[s_]**2*(V[T_[t]][...,2]>=zl[:,None]-.0005)).sum(1),.05); m=ex[k]*up/den; np.maximum.at(move,v,m)
        rr=np.maximum(np.hypot(V[:,0]-C0[0],V[:,1]-C0[1]),1e-6); V[:,:2]-=(V[:,:2]-C0)/rr[:,None]*np.minimum(move,.004)[:,None]
    print('hair under the beret'+SUF,': stood out by mm',round(worst[0]*1e3,2),'->',round(worst[-1]*1e3,2),'after',len(worst),'rounds, corners moved',int((np.abs(V-d['V']).max(1)>1e-5).sum()),'largest',round(float(np.linalg.norm(V-d['V'],axis=1).max()*1e3),1)); d['V']=V; np.savez_compressed(p,**d)
def brows_on_top(SUF='',gap=.00035,rounds=30):
    """a brow card moves as one piece, the skin under it bulges: in every shape the hairs are lifted until none lies deeper in the skin than at rest. changes wip/part_face.npz and wip/morph_face.npz"""
    pf,pm=A+f'/wip/part_face{SUF}.npz',A+f'/wip/morph_face{SUF}.npz'; d,m=dict(np.load(pf)),dict(np.load(pm)); h,g=load_part('head'+SUF,raw=True),np.load(A+f'/wip/morph_head{SUF}.npz'); T,V,D=d['T'],d['V'].astype(float).copy(),m['D'].astype(float).copy(); col=np.floor(d['TU'][...,0].mean(1)/(102/1024.)).astype(int); t=T[(V[T][...,2].min(1)>1.7405)&(col==8)]; vs=np.unique(t)
    near=h['T'][(h['V'][h['T']][...,1].max(1)<-.05)&(h['V'][h['T']][...,2].min(1)>1.70)]; q=np.array([(1,0,0),(0,1,0),(0,0,1),(.5,.5,0),(0,.5,.5),(.5,0,.5),(1/3,1/3,1/3)]); log=[]
    for k in range(-1,len(D)):                                          # -1: at rest
        S_=h['V']+(g['D'][k] if k>=0 else 0); X=V+(D[k] if k>=0 else 0)
        if k>=0 and np.abs(g['D'][k][np.unique(near)]).max()<2e-4: continue
        b=BVH(S_,near); worst=[]
        for _ in range(rounds):
            P=np.einsum('sk,tkd->tsd',q,X[t]).reshape(-1,3); sd,_,F,_=b.signed(P,.02); goal=np.minimum(sd,gap) if k<0 else goal; ex=np.where(F>=0,goal-sd,0); worst.append(ex.max())
            if ex.max()<2e-5: break
            e=np.maximum(ex,0); n=b.fn[np.maximum(F,0)]; mv=np.zeros_like(X); w=np.zeros(len(X))
            for c in range(3): v=np.repeat(t[:,c],len(q)); wt=np.tile(q[:,c],len(t))*(e>0); np.add.at(mv,v,n*(e*wt)[:,None]); np.add.at(w,v,wt)
            X=X+mv/np.maximum(w,1e-9)[:,None]*np.where(w>0,1.,0)[:,None]
        if k<0: V=X
        else: D[k]=X-V
        log.append(((['rest']+m['names'].tolist())[k+1],round(max(worst[0],0)*1e3,2),round(max(worst[-1],0)*1e3,2)))
    print('brows'+SUF,len(t),'triangles, deeper than at rest by mm before and after:',[(a,float(x),float(y)) for a,x,y in log if x>.05]); d['V']=V.astype(d['V'].dtype); m['D']=D.astype('f4'); np.savez_compressed(pf,**d); np.savez_compressed(pm,**m)
if __name__=='__main__':
    for s in (['_m'] if 'm' in sys.argv[1:] else ['']): tuck_hair(s); brows_on_top(s)
