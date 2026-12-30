# way.py clip ... : leads the hands round the body. at every moment of the clip in which a hand or forearm lies under the clothes (see touch.py) the way of the hand is pushed outwards there, soft in time; the first and the last pose stay. writes src/way.json, which acts.py reads
import json,os,sys; from touch import *; from scipy.ndimage import gaussian_filter1d
F_=A+'/src/way.json'; D=json.load(open(F_)) if os.path.exists(F_) else {}; FP=30
def look(M,s):
    """depth and outward direction of the deepest point of the arm s"""
    X,Y=lay(S_,M),lay(C_,M); b=BVH(Y,Tc); at=lambda n:(M[B.bi[n]]@np.r_[B.head[n],1.])[:3]; a0,a1=at('pelvis'),at('neck_01'); ax=nrm(a1-a0); r={}
    for s in 'lr': p=X[ARM[s]]; o=p-a0-((p-a0)@ax)[:,None]*ax; o=nrm(o); h,f=b.ray(p,o,.07); d=np.where(f>=0,h,0.); j=int(np.argmax(d)); r[s]=(float(d[j]),o[j],int((d>.002).sum()))
    return r
ARM={s:np.flatnonzero([d.endswith('_'+s) and d.split('_')[0] in('hand','index','middle','ring','pinky','thumb','lowerarm') for d in dom]) for s in 'lr'}
for c in sys.argv[1:]:
    T,fn=acts.CLIPS[c]; n=int(round(T*FP))+1; O={s:np.zeros((n,3)) for s in 'lr'}; acts.WAY[c]=O; t=np.arange(n)/FP; sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1)); end=sm(t/.10)*sm((T-t)/.10)
    for r in range(7):
        P={s:np.zeros((n,3)) for s in 'lr'}; w={s:0. for s in 'lr'}
        for i in range(1,n-1):
            q=look(np.asarray(acts.mats(sk,fn(sk,float(t[i])))),0)
            for s in 'lr':
                d,o,k=q[s]
                if d>.0025 and k>3: P[s][i]=o*(d+.002); w[s]=max(w[s],d)
        print(c,'round',r,{s:(round(w[s]*1000,1),int((np.linalg.norm(P[s],axis=1)>0).sum())) for s in 'lr'},flush=True)
        if not max(w.values()): break
        for s in 'lr':
            m=np.linalg.norm(P[s],axis=1)
            if not m.any(): continue
            k=np.arange(-9,10); W=np.exp(-(k/4.2)**2); e=np.max([np.roll(np.pad(m,9),j)[9:-9]*g for j,g in zip(k,W)],0); u=gaussian_filter1d(P[s],4.,axis=0,mode='constant'); u/=np.linalg.norm(u,axis=1,keepdims=True)+1e-9; O[s]+=gaussian_filter1d(u*e[:,None],1.2,axis=0)*end[:,None]*1.05
    D[c]={s:np.round(O[s],4).tolist() for s in 'lr' if np.abs(O[s]).max()>5e-4}; print(c,'largest detour mm',{s:round(float(np.linalg.norm(O[s],axis=1).max()*1000),1) for s in 'lr'},flush=True)
    open(F_,'w').write('{\n'+',\n'.join(f'"{k}": {json.dumps(v)}' for k,v in D.items() if v)+'\n}\n')
