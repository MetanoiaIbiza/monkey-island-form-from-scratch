# atlas.py [lo] : packs the pattern pieces of all clothes and props into one picture (1024) and thins the fine cloth out to its triangle budget
# -> wip/atlas.npz (layout, once), wip/part_clothes.npz, part_bowl.npz, part_ladle.npz ("lo": the same places in the picture, fewer triangles, part_*_lo.npz)
from tbase import *
LO='lo' in sys.argv; CL=['blouse','bodice','skirt','apron','extras','bowl','ladle']; R=1024; PAD=4
TGT=dict(blouse=2900,bodice=1250,skirt=520,apron=1500,extras=1250,bowl=620,ladle=240) if not LO else dict(blouse=1000,bodice=520,skirt=170,apron=520,extras=330,bowl=250,ladle=90)
DENS=dict(blouse=1.0,bodice=1.0,skirt=.20,apron=.42,extras=1.,bowl=.62,ladle=.55, front=1.,back=.55,bib=1.0,band=.62,bow=.40,ribbon=1.2,lace=1.3,hoop=1.6,shoe=.22,stocking=.10,glaze=.45,stew=.72,sleeve=.92,cuff=1.,strap=1.,spoon=.9,hollow=.9)
SHARE={'sleeve':['sleevel','sleever'],'cuff':['cuffl','cuffr'],'strap':['strapl','strapr'],'hoop':['hoopl','hoopr'],'shoe':['shoel','shoer'],'stocking':['stockingl','stockingr']}
back={n:k for k,v in SHARE.items() for n in v}; mem=lambda n:SHARE[back[n]].index(n) if n in back else 0; short=lambda n:back.get(n,n)
def dens(p): g,n=p; return DENS[g]*(.6 if n=='front' else .45)/.6 if g=='skirt' else DENS.get(n,DENS[g]) if n not in ('front','back') else DENS[g]*DENS[n]
def layout():
    pcs,box=[],[]
    for g in CL:
        d=np.load(A+f'/wip/lo_{g}.npz'); nm=[str(n) for n in d['pieces']]
        for k,n in enumerate(nm):
            if mem(n): continue
            q=d['TU'][d['TP']==k].reshape(-1,2); pcs.append((g,short(n))); box.append(np.r_[q.min(0),q.max(0)])
    box=np.array(box)
    def pack(sc):
        """maximal rectangles, best short side; returns x,y,w,h,rot per piece or None"""
        free=[(0,0,R,R)]; out={}; q=[]
        for i,b in enumerate(box): d=dens(pcs[i])*sc; q.append((int(math.ceil((b[2]-b[0])*d))+2*PAD,int(math.ceil((b[3]-b[1])*d))+2*PAD,i))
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
    print('scale',round(lo_),'px per m at density 1, filled',round(area/R/R,3),{'/'.join(pcs[i]):P[i][2:4] for i in P}); np.savez(A+'/wip/atlas.npz',tr=tr,box=box,names=np.array(['/'.join(p) for p in pcs]),rect=np.array([P[i] for i in range(len(pcs))])); return tr,box,pcs
def to01(tr,box,i,uv): ox,oy,rot,d,u0,v0=tr[i]; p=(uv-[u0,v0])*d; p=p if not rot else np.stack([(box[i,3]-v0)*d-p[...,1],p[...,0]],-1); return (p+[ox,oy])/R
def tuck(g,d,k):
    """cloth under other cloth: what lies deep under a strap or a band is left out, the rest is pressed below its cover. so nothing pokes through after the thinning"""
    cov,ps,m_=dict(blouse=('bodice',None,.0030),bodice=('apron',('bib','band'),.0030),skirt=('apron',None,.0045)).get(g,(None,None,0))
    if not cov: return d['V'],k
    from scipy.spatial import cKDTree
    c=np.load(A+f'/wip/lo_{cov}.npz'); cn=[str(n) for n in c['pieces']]; b=BVH(c['V'],c['T']); V=np.array(d['V'],'f8'); L,F,D,_=b.near(V,.02); n=nrm(c['N'][np.maximum(F,0)].mean(1)); q=L-V; s=(q*n).sum(1); lat=np.linalg.norm(q-s[:,None]*n,axis=1); un=(F>=0)&(lat<.0022)&(s>-.006)&(s<.016)
    if ps: un&=np.isin(c['TP'][np.maximum(F,0)],[j for j,x in enumerate(cn) if any(x.startswith(y) for y in ps)])
    dep=np.zeros(len(V)); dep[un]=cKDTree(V[~un]).query(V[un])[0]; t=np.clip(dep/.008,0,1); dv=np.clip(.0005+m_*t-s,0,.009)*np.clip(dep/.003,0,1)*un; V-=n*dv[:,None]; out=k&~(un[d['T']].all(1)&(dep[d['T']].min(1)>.009)) if g!='skirt' else k; print(f'  {g} under {cov}: {int(un.sum())} points, pressed down {int((dv>1e-5).sum())} up to {dv.max()*1000:.1f} mm, left out {int((k&~out).sum())} of {int(k.sum())} faces'); return V,out
def thin(g,tr,box,pcs):
    d=dict(np.load(A+f'/wip/lo_{g}.npz')); kf=A+f'/wip/keep_{g}.npy'; k=np.load(kf) if os.path.exists(kf) and 'all' not in sys.argv else np.ones(len(d['T']),bool)
    if len(k)!=len(d['T']): print('keep mask of',g,'is old, ignored'); k=np.ones(len(d['T']),bool)
    d['V'],k=tuck(g,d,k)
    nm=[str(n) for n in d['pieces']]; loc=np.array([pcs.index((g,short(n))) for n in nm]); me=np.array([mem(n) for n in nm]); hoops=[j for j,n in enumerate(nm) if short(n)=='hoop'] if LO and g=='extras' else []; k=k&~np.isin(d['TP'],hoops); tp=d['TP'][k]; U=np.zeros((k.sum(),3,2)); tu=d['TU'][k]
    for j in range(len(nm)): m=tp==j; U[m]=to01(tr,box,loc[j],tu[m])
    g_=tp; Tk=d['T'][k]; mt=np.array([dens(pcs[i])*1. for i in loc])[tp]; key=U+np.stack([g_*3.,g_*0.],-1)[:,None]; v,u,n_,w,t,f=split_corners(d['V'],Tk,key,d['N'][k],d['W']); vid=np.zeros(len(v),int); vid[t.ravel()]=Tk.ravel(); vg=np.zeros(len(v),int); vg[t.ravel()]=np.repeat(g_,3); vk=np.zeros(len(v),int); vk[t.ravel()]=np.repeat(d['TK'][k],3)
    if g=='apron': v=np.round(v,6)+0.          # both sides of the seam of the waistband have exactly the same places: the thinning keeps them together, no slit
    t2=reduce(v,u,n_,t,TGT[g],wn=.5,wu=.15,err=.05); gg=vg[t2[:,0]]; Uo=u[t2]-np.stack([gg*3.,gg*0.],-1)[:,None]; print(f'  {g}: {len(t)} -> {len(t2)}',{n:int((gg==j).sum()) for j,n in enumerate(nm)}); o=dict(V=v,W=w,T=t2,TU=Uo,N=n_[t2],G=loc[gg],ME=me[gg],K=vk[t2].max(1))
    for j in hoops:       # thin rings do not survive the reduction: every third ring and every second side of the fine one instead
        q=np.where(d['TP']==j)[0]; c=d['T'][q].ravel(); i0=c.min(); nv=c.max()-i0+1; uv=np.zeros((nv,2)); nn=np.zeros((nv,3)); uv[c-i0]=d['TU'][q].reshape(-1,2); nn[c-i0]=d['N'][q].reshape(-1,3); a=np.round(np.linspace(0,40,15)).astype(int); b=np.arange(0,9,2); I=(a[:,None]*9+b).ravel(); m=len(b); T=np.array([t for x in range(len(a)-1) for y in range(m-1) for t in ((x*m+y,x*m+m+y,x*m+m+y+1),(x*m+y,x*m+m+y+1,x*m+y+1))]); X=d['V'][i0:i0+nv][I]; N=nn[I]; fl=(np.cross(X[T[:,1]]-X[T[:,0]],X[T[:,2]]-X[T[:,0]])*N[T].sum(1)).sum(1)<0; T[fl]=T[fl][:,::-1]; U_=to01(tr,box,loc[j],uv[I]); e=len(o['V']); z=np.ones(len(T),int); o=dict(V=np.concatenate([o['V'],X]),W=np.concatenate([o['W'],d['W'][i0:i0+nv][I]]),T=np.concatenate([o['T'],T+e]),TU=np.concatenate([o['TU'],U_[T]]),N=np.concatenate([o['N'],N[T]]),G=np.concatenate([o['G'],z*loc[j]]),ME=np.concatenate([o['ME'],z*me[j]]),K=np.concatenate([o['K'],z*0]))
    return o
if __name__=='__main__':
    if LO: z=np.load(A+'/wip/atlas.npz'); tr,box=z['tr'],z['box']; pcs=[tuple(str(n).split('/')) for n in z['names']]
    else: tr,box,pcs=layout()
    for out,gs in (('clothes',CL[:5]),('bowl',['bowl']),('ladle',['ladle'])):
        L=[thin(g,tr,box,pcs) for g in gs]; o=np.r_[0,np.cumsum([len(q['V']) for q in L])]; V=np.concatenate([q['V'] for q in L]); W=np.concatenate([q['W'] for q in L]); T=np.concatenate([q['T']+o[i] for i,q in enumerate(L)]); c=lambda k:np.concatenate([q[k] for q in L]); u,inv=np.unique(T,return_inverse=True); T=inv.reshape(T.shape); V,W=V[u],W[u]; mt=dict(clothes=dict(material='pepa_clothes',rough=.90),bowl=dict(material='pepa_prop_bowl',rough=.42),ladle=dict(material='pepa_prop_ladle',rough=.62))[out]
        save_part(out+('_lo' if LO else ''),V,T,c('TU'),c('N'),W,tex='cloth.png',ntex='cloth_n.png',double=True,**mt)
        np.savez(A+f'/wip/at_{out}'+('_lo' if LO else '')+'.npz',V=V,W=W,T=T,TU=c('TU'),N=c('N'),G=c('G'),ME=c('ME'),K=c('K'))
        print(out,len(T),'tris',len(V),'verts')
