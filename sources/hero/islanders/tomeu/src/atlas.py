# atlas.py : packs the pattern pieces of all clothes and props into one picture (1024) -> wip/atlas.npz (part arrays, uv), wip/part_clothes.npz
from tbase import *
CL=['shirt','vest','trousers','cap','sash','rope','sandals']; R=1024; PAD=5; TGT=dict(shirt=1150,vest=1200,trousers=1300,cap=2220,sash=500,sandals=540)      # triangle budgets
DENS=dict(shirt=1.0,vest=1.0,trousers=.68,cap=1.05,sash=.95,rope=1.2,sandals=.80,cuff=1.0,rim=1.0,N=.9,Bl=.62,Br=.62,Tl=.55,Tr=.55)
SHARE={'ropeA':['rope0','rope1','rope2','rope3'],'soleA':['solel','soler'],'upperA':['upperl','upperr'],'tieA':['tie0l','tie1l','tie0r','tie1r'],'cuffA':['cuffl','cuffr'],'endA':['end0','end1']}
FOLD=np.array([-.176,-.172,1.180])      # middle of the crease, greeting pose
back={n:k for k,v in SHARE.items() for n in v}; mem=lambda n:SHARE[back[n]].index(n) if n in back else 0
V,T,TU,N,W,Vs,Ns,G,K,ME,o=[],[],[],[],[],[],[],[],[],[],0; pcs=[]                         # G global piece index
for g in CL:
    d=dict(np.load(A+f'/wip/lo_{g}.npz')); kf=A+f'/wip/keep_{g}.npy'; k=np.load(kf) if os.path.exists(kf) else np.ones(len(d['T']),bool); 
    if len(k)!=len(d['T']): print('keep mask of',g,'is old, ignored'); k=np.ones(len(d['T']),bool)
    nm=[str(n) for n in d['pieces']]; loc=[]
    for n in nm:
        q=(g,back.get(n,n)); 
        if q not in pcs: pcs.append(q)
        loc.append(pcs.index(q))
    me=np.array([mem(n) for n in nm])[d['TP'][k]]
    if g in TGT:
        g_=np.array(loc)[d['TP'][k]]+100*me; Tk=d['T'][k]; v,u,n_,w,t,f=split_corners(d['V'],Tk,d['TU'][k]+np.stack([g_*7.,g_*0.],-1)[:,None],d['N'][k],d['W']); vid=np.zeros(len(v),int); vid[t.ravel()]=Tk.ravel(); t2=reduce(v,u,n_,t,TGT[g],wn=.5,wu=.15,err=.05); vg=np.zeros(len(v),int); vg[t.ravel()]=np.repeat(g_,3); vk=np.zeros(len(v),int); vk[t.ravel()]=np.repeat(d['TK'][k],3); gg=vg[t2[:,0]]; V.append(d['V'][vid]); Vs.append(d['Vs'][vid]); W.append(d['W'][vid]); T.append(t2+o); TU.append(u[t2]-np.stack([gg*7.,gg*0.],-1)[:,None]); N.append(n_[t2]); Ns.append(n_[t2]); G.append(gg%100); ME.append(gg//100); K.append(vk[t2].max(1)); o+=len(v); continue
    V.append(d['V']); Vs.append(d['Vs']); W.append(d['W']); T.append(d['T'][k]+o); TU.append(d['TU'][k]); N.append(d['N'][k]); Ns.append(d['Ns'][k]); G.append(np.array(loc)[d['TP'][k]]); ME.append(me); K.append(d['TK'][k]); o+=len(d['V'])
V,T,TU,N,W,Vs,Ns,G,K,ME=map(np.concatenate,(V,T,TU,N,W,Vs,Ns,G,K,ME)); box=np.full((len(pcs),4),np.nan)
for i in range(len(pcs)):
    m=G==i
    if m.any(): q=TU[m].reshape(-1,2); box[i]=np.r_[q.min(0),q.max(0)]
def dens(p): g,n=p; return DENS.get(n.rstrip('A'),DENS[g]) if (g not in ('shirt','trousers') or n in ('N','Tl','Tr','cuffA')) and not (g=='trousers' and n not in ('Tl','Tr')) else DENS[g]
def armpit(V,W):
    """0..1 for points of the shirt in and round his left armpit, as he stands (that arm is always bent there: cloth is crumpled and lies in deep shade)"""
    d=np.load(A+'/wip/clips.npz'); M=d['M'][d['clip']=='idle'][0]; tm=np.einsum('ij,jkl->ikl',W.astype('f8'),M); P=np.einsum('ikl,il->ik',tm[:,:3,:3],squash(V))+tm[:,:3,3]; return 1-sstep(.040,.085,np.linalg.norm((P-[.200,-.028,1.100])*[1,1,.80],axis=1)),P
def armpit_r(V,W):
    """the same for the right side: cloth that only shows when he lifts this arm (greet, point); measured in the greeting pose"""
    d=np.load(A+'/wip/clips.npz'); M=d['M'][d['clip']=='greet'][27]; tm=np.einsum('ij,jkl->ikl',W.astype('f8'),M); S=squash(V); P=np.einsum('ikl,il->ik',tm[:,:3,:3],S)+tm[:,:3,3]; return 1-sstep(.050,.105,np.linalg.norm((S-[-.200,-.023,1.098])*[1,.9,.85],axis=1)),P,tm[:,:3,:3]
def unfold_r(V,T,W,N,sh):
    """right side: a crease at the seam of the sleeve gapes when he lifts the arm. it is smoothed in the greeting pose and carried back to the resting figure, where the vest covers it"""
    w_,P,Q=armpit_r(V,W); d=np.load(A+'/wip/clips.npz'); w=1-sstep(.026,.055,np.linalg.norm((P-FOLD)*[1,.7,1],axis=1)); ts=T[sh]; key=np.unique(np.round(V,5),axis=0,return_inverse=True)[1].ravel(); n=key.max()+1; e=np.sort(np.concatenate([key[ts[:,[0,1]]],key[ts[:,[1,2]]],key[ts[:,[2,0]]]]),1); e=e[e[:,0]!=e[:,1]]; u,c=np.unique(e,axis=0,return_counts=True)
    p=np.zeros((n,3)); p[key]=P; g=np.zeros(n); g[key[ts]]=1; k=np.zeros(n); k[key]=w; k*=g; k[u[c==1].ravel()]=0; p0=p.copy(); deg=np.maximum(np.bincount(u.ravel(),minlength=n),1)[:,None]
    for _ in range(60): s=np.zeros((n,3)); np.add.at(s,u[:,0],p[u[:,1]]); np.add.at(s,u[:,1],p[u[:,0]]); p+=.5*k[:,None]*(s/deg-p)
    mv=(p-p0)[key]; back=np.linalg.inv(Q); dV=np.einsum('ikl,il->ik',back,mv); use=np.zeros(len(V),bool); use[ts.ravel()]=True; V2=V+dV*use[:,None]; q=p[key]; fn=np.cross(q[ts[:,1]]-q[ts[:,0]],q[ts[:,2]]-q[ts[:,0]]); vn=np.zeros((n,3)); [np.add.at(vn,key[ts[:,i]],fn) for i in range(3)]; vn=nrm(vn[key]+1e-12); vr=nrm(np.einsum('ikl,il->ik',back,vn)); a=np.zeros(n); a[:]=k; a=np.minimum(1,a*1.5)[key][T][...,None]*sh[:,None,None]
    print('crease of the right sleeve: points',int((k>0).sum()),'moved by up to',round(float(np.linalg.norm(mv,axis=1).max())*1000,1),'mm'); return V2,nrm(N*(1-a)+vr[T]*a)
def hem_l(V,T,W,N,ve,c=(.212,-.045,1.047),r=(.022,.046),n_=12,far=.006):
    """left side: the turned-in hem of the vest is crumpled at the lowest point of the armhole, narrow tips stand out. it is smoothed as he stands (edges along themselves) and carried back"""
    d=np.load(A+'/wip/clips.npz'); M=d['M'][d['clip']=='listen'][0]; tm=np.einsum('ij,jkl->ikl',W.astype('f8'),M); Q=tm[:,:3,:3]; P=np.einsum('ikl,il->ik',Q,squash(V))+tm[:,:3,3]; w=1-sstep(*r,np.linalg.norm(P-np.array(c),axis=1)); ts=T[ve]; key=np.unique(np.round(V,5),axis=0,return_inverse=True)[1].ravel(); n=key.max()+1
    e=np.sort(np.concatenate([key[ts[:,[0,1]]],key[ts[:,[1,2]]],key[ts[:,[2,0]]]]),1); e=e[e[:,0]!=e[:,1]]; u,c=np.unique(e,axis=0,return_counts=True); rim=np.zeros(n,bool); rim[u[c==1].ravel()]=True; x=np.concatenate([u,u[:,::-1]]); x=x[(~rim[x[:,0]])|np.tile(c==1,2)]; deg=np.maximum(np.bincount(x[:,0],minlength=n),1)[:,None]
    p=np.zeros((n,3)); p[key]=P; g=np.zeros(n); g[key[ts]]=1; k=np.zeros(n); k[key]=w; k*=g; p0=p.copy()
    for i in range(2*n_): s=np.zeros((n,3)); np.add.at(s,x[:,0],p[x[:,1]]); p+=(.50 if i%2==0 else -.53)*k[:,None]*(s/deg-p)          # to and fro: takes off the tips, does not shrink
    q=p-p0; l=np.linalg.norm(q,axis=1); p=p0+q*np.minimum(1,far/np.maximum(l,1e-9))[:,None]; mv=(p-p0)[key]; back=np.linalg.inv(Q); use=np.zeros(len(V),bool); use[ts.ravel()]=True; V2=V+np.einsum('ikl,il->ik',back,mv)*use[:,None]; q=p[key]; fn=np.cross(q[ts[:,1]]-q[ts[:,0]],q[ts[:,2]]-q[ts[:,0]]); vn=np.zeros((n,3)); [np.add.at(vn,key[ts[:,i]],fn) for i in range(3)]; vr=nrm(np.einsum('ikl,il->ik',back,nrm(vn[key]+1e-12))); a=np.minimum(1,k*1.5)[key][T][...,None]*ve[:,None,None]
    print('hem of the left armhole: points',int((k>0).sum()),'rim',int((rim&(k>0)).sum()),'moved by up to',round(float(np.linalg.norm(mv,axis=1).max())*1000,1),'mm'); return V2,nrm(N*(1-a)+vr[T]*a)
def pack(sc):
    """maximal rectangles, best short side; returns x,y,w,h,rot per piece or None"""
    free=[(0,0,R,R)]; out={}; q=[]
    for i,b in enumerate(box):
        if np.isfinite(b[0]): d=dens(pcs[i])*sc; q.append((int(math.ceil((b[2]-b[0])*d))+2*PAD,int(math.ceil((b[3]-b[1])*d))+2*PAD,i))
    for w,h,i in sorted(q,key=lambda t:-max(t[0],t[1])*1000-min(t[0],t[1])):
        best=None
        for fx,fy,fw,fh in free:
            for rot,(a,b) in enumerate(((w,h),(h,w))):
                if a<=fw and b<=fh: s=(min(fw-a,fh-b),max(fw-a,fh-b)); best=min(best,(s,fx,fy,a,b,rot)) if best else (s,fx,fy,a,b,rot)
        if not best: return None
        _,x,y,a,b,rot=best; out[i]=(x,y,a,b,rot); nf=[]
        for f in free:
            fx,fy,fw,fh=f
            if x>=fx+fw or x+a<=fx or y>=fy+fh or y+b<=fy: nf.append(f); continue
            if x>fx: nf.append((fx,fy,x-fx,fh))
            if x+a<fx+fw: nf.append((x+a,fy,fx+fw-x-a,fh))
            if y>fy: nf.append((fx,fy,fw,y-fy))
            if y+b<fy+fh: nf.append((fx,y+b,fw,fy+fh-y-b))
        free=[f for f in nf if not any(f!=g and f[0]>=g[0] and f[1]>=g[1] and f[0]+f[2]<=g[0]+g[2] and f[1]+f[3]<=g[1]+g[3] for g in nf)]; free=list(dict.fromkeys(free))
    return out
lo_,hi_=100.,2500.
for _ in range(14): m=(lo_+hi_)/2; lo_,hi_=(m,hi_) if pack(m) else (lo_,m)
P=pack(lo_); tr=np.zeros((len(pcs),6)); area=0          # atlas px = o + M (pattern - box min) ; rows: ox,oy,rot,density,umin,vmin ; y counts upwards
for i,(x,y,a,b,rot) in P.items(): tr[i]=(x+PAD,y+PAD,rot,dens(pcs[i])*lo_,box[i,0],box[i,1]); area+=a*b
def to01(i,uv): ox,oy,rot,d,u0,v0=tr[i]; p=(uv-[u0,v0])*d; p=p if not rot else np.stack([(box[i,3]-v0)*d-p[...,1],p[...,0]],-1); return (p+[ox,oy])/R
if __name__=='__main__':
    U=np.zeros(TU.shape); 
    for i in P: m=G==i; U[m]=to01(i,TU[m])
    # calm shading in the left armpit: the normals of the crumpled cloth are averaged over 2 cm
    w_,P_=armpit(V,W); sh=np.isin(G,[i for i,p in enumerate(pcs) if p[0]=='shirt']); near=np.unique(T[sh]); near=near[w_[near]>0]; vn=np.zeros((len(V),3)); [np.add.at(vn,T[sh][:,k],N[sh][:,k]) for k in range(3)]; vn=nrm(vn+1e-9); d2=((P_[near][:,None]-P_[near][None])**2).sum(2); K_=np.exp(-d2/(2*.020**2)); vs=vn.copy(); vs[near]=nrm(K_@vn[near]); fl=vs.copy(); a_=w_[T][...,None]*sh[:,None,None]; N=nrm(N*(1-a_)+fl[T]*a_); Ns=N if Ns is None else Ns; print('armpit points',len(near))
    V,N=hem_l(V,T,W,N,np.isin(G,[i for i,p in enumerate(pcs) if p[0]=='vest'])); V,N=unfold_r(V,T,W,N,sh); w_,P_,Q_=armpit_r(V,W); near=np.unique(T[sh]); near=near[w_[near]>0]; vn=np.zeros((len(V),3)); [np.add.at(vn,T[sh][:,k],N[sh][:,k]) for k in range(3)]; vn=nrm(vn+1e-9); pn=nrm(np.einsum('ikl,il->ik',Q_[near],vn[near])); d2=((P_[near][:,None]-P_[near][None])**2).sum(2); K_=np.exp(-d2/(2*.022**2))*((pn@pn.T)>-.2); pn=nrm(K_@pn); fl=vn.copy(); fl[near]=nrm(np.einsum('ikl,il->ik',np.linalg.inv(Q_[near]),pn)); a_=w_[T][...,None]*sh[:,None,None]; N=nrm(N*(1-a_)+fl[T]*a_); print('right armpit points',len(near))
    u,inv=np.unique(T,return_inverse=True); T2=inv.reshape(T.shape); np.savez(A+'/wip/atlas.npz',V=V[u],Vs=Vs[u],W=W[u],T=T2,TU=U,N=N,Ns=Ns,G=G,K=K,ME=ME,TUp=TU,tr=tr,box=box,names=np.array(['/'.join(p) for p in pcs]),rect=np.array([P.get(i,(0,0,0,0,0)) for i in range(len(pcs))])); ro=G==pcs.index(('rope','ropeA')); V,W=V[u],W[u]
    for nm,m,mt in (('clothes',~ro,'tomeu_clothes'),('rope',ro,'tomeu_prop_rope')): t2,v,w=compact(T2[m],V,W); save_part(nm,v,t2,U[m],N[m],w,material=mt,tex='cloth.png',ntex='cloth_n.png',rough=.92 if nm=='clothes' else .95,double=True)                 # own roughness: two equal materials would be merged when the file is packed. the rope is a part of its own, the game can hide it
    print('scale',round(lo_),'px per m at density 1, filled',round(area/R/R,3),{'/'.join(pcs[i]):P[i][2:4] for i in P})
