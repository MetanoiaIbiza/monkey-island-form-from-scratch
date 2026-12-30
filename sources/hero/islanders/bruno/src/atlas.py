# atlas.py [m] : reduces all clothes and props and packs their pattern pieces into one picture (1024) -> wip/atlas.npz (all arrays, uv), parts clothes, palette, brush.  m = light meshes for phones in the same picture layout (parts clothes_m, palette_m, brush_m)
from tbase import *
CL=['smock','sash','kerchief','legs','shoes','beret','palette','brush']; R=1024; PAD=5
TGT=dict(smock=3200,sash=500,kerchief=680,legs=600,shoes=860,beret=1000,palette=380,brush=150); TGTM=dict(smock=1450,sash=260,kerchief=420,legs=280,shoes=330,beret=600,palette=230,brush=84)      # triangle budgets
DENS=dict(smock=1.0,sash=.95,kerchief=1.05,legs=.52,shoes=.85,beret=.95,palette=.78,brush=1.2); DENP={'Bl':.74,'Br':.74,'Sl':.92,'Sr':.92,'N':1.0,'board':.78,'rim':.5,'hole':.5}
SHARE={'soleA':['solel','soler'],'toeA':['toel','toer'],'quarterA':['quarterl','quarterr'],'sockA':['sockl','sockr'],'LA':['Ll','Lr'],'knotA':['knot0','knot1']}; SHU=dict(Lr=-1.)                      # pieces that use the same place in the picture (left and right shoe ..); SHU: shift of the pattern so that both lie on each other
back={n:k for k,v in SHARE.items() for n in v}; mem=lambda n:SHARE[back[n]].index(n) if n in back else 0
PART=dict(palette=('palette','bruno_prop_palette'),brush=('brush','bruno_prop_brush'))
def armhole_zone(d,far=.10):
    """the cloth round the armholes always stays: a hole there would show as soon as an arm goes up"""
    from scipy.spatial import cKDTree; nm=np.array([str(n) for n in d['pieces']])[d['TP']]; o=d['TK']==0; s=np.zeros(len(d['V']),bool); b=s.copy(); s[d['T'][o&np.char.startswith(nm,'S')]]=True; b[d['T'][o&np.isin(nm,('Fl','Fr','Bl','Br'))]]=True; q,_=cKDTree(d['V'][s&b]).query(d['V'][d['T']].mean(1)); return q<far
PR=(.5,.15)                                                         # weights of normals and picture places in the reduction of the smock
def collect(budget,only=None):
    V,T,TU,N,W,Vs,Ns,G,K,ME,GA,o=[],[],[],[],[],[],[],[],[],[],[],0
    for gi,g in enumerate(CL):
        if only and g not in only: continue
        d=dict(np.load(A+f'/wip/lo_{g}.npz')); kf=A+f'/wip/keep_{g}.npy'; k=np.load(kf) if os.path.exists(kf) else np.ones(len(d['T']),bool)
        if len(k)!=len(d['T']): print('keep mask of',g,'is old, ignored'); k=np.ones(len(d['T']),bool)
        if g=='smock': k=k|armhole_zone(d)
        nm=[str(n) for n in d['pieces']]; loc=np.array([pcs.index((g,back.get(n,n))) for n in nm]); sh=np.array([SHU.get(n,0.) for n in nm]); d['TU'][...,0]+=sh[d['TP']][:,None]; me=np.array([mem(n) for n in nm])[d['TP'][k]]; g_=loc[d['TP'][k]]+100*me; Tk=d['T'][k]; W_=d['W']
        v,u,n_,w,t,f=split_corners(d['V'],Tk,d['TU'][k]+np.stack([g_*7.,g_*0.],-1)[:,None],d['N'][k],W_); vid=np.zeros(len(v),int); vid[t.ravel()]=Tk.ravel(); lk=np.zeros(len(v),bool); lk[t[(d['TK'][k]==1)|(d['TK'][k]==3)].ravel()]=True; lk&=(v[:,2]>1.40)&(g=='smock'); t2=reduce(v,u,n_,t,budget[g],lock=lk,wn=PR[0] if g=='smock' else .5,wu=PR[1] if g=='smock' else .15,err=.05) if budget[g]<len(t) else t; vg=np.zeros(len(v),int); vg[t.ravel()]=np.repeat(g_,3); vk=np.zeros(len(v),int); vk[t.ravel()]=np.repeat(np.minimum(d['TK'][k],2),3); gg=vg[t2[:,0]]
        V.append(d['V'][vid]); Vs.append(d['Vs'][vid]); W.append(W_[vid]); T.append(t2+o); TU.append(u[t2]-np.stack([gg*7.,gg*0.],-1)[:,None]); N.append(n_[t2]); G.append(gg%100); ME.append(gg//100); K.append(vk[t2].max(1)); GA.append(np.full(len(t2),gi)); o+=len(v)
    return [np.concatenate(a) for a in (V,T,TU,N,W,Vs,G,K,ME,GA)]
pcs=[]                                                               # all pieces (garment, piece), shared ones once
for g in CL:
    for n in np.load(A+f'/wip/lo_{g}.npz')['pieces']:
        q=(g,back.get(str(n),str(n)))
        if q not in pcs: pcs.append(q)
box=np.full((len(pcs),4),np.nan)
for g in CL:                                                         # boxes from the full meshes, so the light version gets the same layout
    d=np.load(A+f'/wip/lo_{g}.npz'); kf=A+f'/wip/keep_{g}.npy'; k=np.load(kf) if os.path.exists(kf) and len(np.load(kf))==len(d['T']) else np.ones(len(d['T']),bool)
    if g=='smock': k=k|armhole_zone(d)
    for j,n in enumerate(d['pieces']):
        m=(d['TP']==j)&k
        if m.any(): i=pcs.index((g,back.get(str(n),str(n)))); q=d['TU'][m].reshape(-1,2)+[SHU.get(str(n),0.),0]; b=np.r_[q.min(0),q.max(0)]; box[i]=b if np.isnan(box[i,0]) else np.r_[np.minimum(box[i,:2],b[:2]),np.maximum(box[i,2:],b[2:])]
def dens(p): g,n=p; return DENP.get(n,DENS[g]) if g in ('smock','palette') else DENS[g]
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
best=(0,None)                                                         # the packing jumps with the scale, so many scales are tried
for sc in np.arange(420,900,4.):
    P_=pack(sc)
    if P_ and sc>best[0]: best=(sc,P_)
SCALE,P=best; tr=np.zeros((len(pcs),6)); area=0                       # atlas px = o + M (pattern - box min) ; rows: ox,oy,rot,density,umin,vmin ; y counts upwards
for i,(x,y,a,b,rot) in P.items(): tr[i]=(x+PAD,y+PAD,rot,dens(pcs[i])*SCALE,box[i,0],box[i,1]); area+=a*b
def to01(i,uv): ox,oy,rot,d,u0,v0=tr[i]; p=(uv-[u0,v0])*d; p=p if not rot else np.stack([(box[i,3]-v0)*d-p[...,1],p[...,0]],-1); return (p+[ox,oy])/R
if __name__=='__main__':
    light='m' in sys.argv[1:]; PR=(.5,.4) if light else PR; V,T,TU,N,W,Vs,G,K,ME,GA=collect(TGTM if light else TGT); U=np.zeros(TU.shape)
    for i in P: m=G==i; U[m]=to01(i,TU[m])
    from apart import lift; V=lift(V.astype(float),W.astype(float),T,TU,G,K,['/'.join(p) for p in pcs])
    if not light: u,inv=np.unique(T,return_inverse=True); T2=inv.reshape(T.shape); np.savez(A+'/wip/atlas.npz',V=V[u],Vs=Vs[u],W=W[u],T=T2,TU=U,N=N,G=G,K=K,ME=ME,GA=GA,TUp=TU,tr=tr,box=box,names=np.array(['/'.join(p) for p in pcs]),rect=np.array([P.get(i,(0,0,0,0,0)) for i in range(len(pcs))])); print('scale',round(SCALE),'px per m at density 1, filled',round(area/R/R,3)); print({'/'.join(pcs[i]):P[i][:4] for i in P})
    for part,gs in (('clothes',[g for g in CL if g not in PART]),('palette',['palette']),('brush',['brush'])):
        m=np.isin(GA,[CL.index(g) for g in gs]); u,inv=np.unique(T[m],return_inverse=True); W2=W[u]
        save_part(part+('_m' if light else ''),V[u],inv.reshape(-1,3),U[m],N[m],W2,material=PART.get(part,(0,'bruno_clothes'))[1],tex='cloth.png',ntex='cloth_n.png',rough=.88 if part=='clothes' else .5,double=part=='clothes',**({'node':'bruno_prop_'+part} if part in PART else {}))
    print({g:int((GA==i).sum()) for i,g in enumerate(CL)})
