# grip.py [seconds] : searches how her left hand lies on the bowl: palm and fingers outside on the wall, thumb on the rim, wrist as straight as possible -> wip/grip.json (values for RIML in acts.py)
import sys,json,time; from tbase import *; import acts; from acts import *; from scipy.ndimage import distance_transform_edt,map_coordinates; from scipy.optimize import minimize
q=load_part('bowl'); V,T=q['V'],q['T']; C=acts.BC; rng=np.random.default_rng(4); u=rng.random((len(T),400,2)); k=u.sum(2)>1; u[k]=1-u[k]; a,b,c=(V[T[:,i]][:,None] for i in range(3)); X=(a+(b-a)*u[...,:1]+(c-a)*u[...,1:]).reshape(-1,3); r=np.hypot(X[:,0]-C[0],X[:,1]-C[1]); z=X[:,2]
h=.0005; nr,nz=int(.30/h),int(.26/h); z0=C[2]-.03; zi=((z-z0)/h).astype(int); solid=np.zeros((nz,nr),bool); rim=z.max(); soup=np.median(z[(r<.05)&(z>C[2]+.03)]); print('rim',round(rim,4),'soup',round(soup,4))
for i in range(nz):
    m=abs(zi-i)<=1
    if not m.any(): continue
    ro=np.percentile(r[m],99.5); zz=z0+i*h; inn=r[m][r[m]>.045]; ri=0. if zz<=soup+.001 or not len(inn) else np.percentile(inn,1); solid[i,int(ri/h):int(ro/h)+1]=True
solid[:int((C[2]-z0)/h)]=True          # the counter
D=np.where(solid,-distance_transform_edt(solid),distance_transform_edt(~solid))*h
def sd(p): rr=np.hypot(p[:,0]-C[0],p[:,1]-C[1]); return map_coordinates(D,[(p[:,2]-z0)/h,rr/h],order=1,mode='nearest')
sk=acts.Skel.stored(A+'/wip/rig.npz'); B=load(); H_=np.load(A+'/wip/skin_hi.npz'); SV=H_['V']; W=H_['W'].astype('f8'); hb=[B.bi[n] for n in ('hand_l',)+tuple(f'{g}_0{j}_l' for g in FING+('thumb',) for j in (1,2,3))]; k=W[:,hb].sum(1)>.6; v=SV[k]; w=W[k]; dom=np.array(B.names if hasattr(B,'names') else list(B.bi))[w.argmax(1)]; k=np.array([d in set(('hand_l',)+tuple(f'{g}_0{j}_l' for g in FING+('thumb',) for j in (1,2,3))) for d in dom]); v,w,dom=v[k],w[k],dom[k]; used=np.flatnonzero(w.sum(0)>1e-4); w=w[:,used]; vh=np.c_[v,np.ones(len(v))]; print('hand points',len(v))
th=np.array([d.startswith('thumb') for d in dom]); tips={g:np.array([d.startswith(f'{g}_03') for d in dom]) for g in FING}; mids={g:np.array([d.startswith(f'{g}_02') for d in dom]) for g in FING}; pal=dom=='hand_l'
T_=.4; base=None
def make(x):
    te,rho,zz,de,ka,a1,s1,a2,s2,a3,sp,t0,t1,t2,t3,fan=x; te,de,ka=np.radians([te,de,ka]); P=np.array([C[0]+rho*np.cos(te),C[1]+rho*np.sin(te),zz]); f=np.array([np.sin(te)*np.cos(de),-np.cos(te)*np.cos(de),-np.sin(de)]); inw=np.array([-np.cos(te),-np.sin(te),0]); n=inw*np.cos(ka)+np.array([0,0,np.sin(ka)]); fg={g:(a1+j*s1,a2+j*s2,a3+j*s2*.5) for j,g in enumerate(FING)}; return H(P,f,n,(.90,.50,-.35),fg,(t0,t1,t2,t3),fr='Root',turn=0.,fan=fan,sp=sp)
def pose(pl,t=.4):
    global KEEP_; old=acts.RIML; acts.RIML=pl
    try: p=acts.idle(sk,t)
    finally: acts.RIML=old
    return p
LO_=np.array([-45,.118,.940,-12,-10,-2,-6,4,-6,2,-3,-25,-10,-10,-10,0.]); HI_=np.array([50,.190,.998,40,50,38,10,46,10,34,6,40,40,40,40,.8])
def cost(x,full=False):
    e=((np.maximum(0,LO_-x)+np.maximum(0,x-HI_))/(HI_-LO_)); pen=60*(e**2).sum(); x=np.clip(x,LO_,HI_); p=pose(make(x)); M=np.asarray(acts.mats(sk,p))[used]; y=np.einsum('ij,jkl,il->ik',w,M[:,:3,:],vh); d=sd(y); f=~th; i=p.info['l']
    a=(np.maximum(0,.0012-d[f])**2).sum()*4e5+(np.maximum(0,.0006-d[th])**2).sum()*4e5; b=sum((np.maximum(0,d[tips[g]].min()-.0018)*1000)**2*.22+(np.maximum(0,d[mids[g]].min()-.004)*1000)**2*.05 for g in FING); c=(np.maximum(0,d[pal].min()-.003)*1000)**2*.10; tz=y[th][:,2]; tt=dom[th]=='thumb_03_l'; g=(np.maximum(0,d[th][tt].min()-.0012)*1000)**2*.30+(np.maximum(0,soup+.012-tz.min())*1000)**2*.05; yt=y[th][tt].mean(0); on_=(np.maximum(0,rim+.004-yt[2])*1000)**2*.06
    wr=(max(0,i[2]-22)/14)**2+(max(0,abs(i[1])-45)/22)**2+(0 if i[0] else 40); reg=((x[13]-6)/40)**2*.3+((x[12]-10)/40)**2*.3+(x[6]/8)**2*.1+(x[8]/8)**2*.1
    s=pen+a+b+c+g+on_+wr+reg
    return (s,dict(inside=int((d[f]<0).sum()),deepest=round(float(-d.min()*1000),1),tips={g:round(float(d[tips[g]].min()*1000),1) for g in FING},palm=round(float(d[pal].min()*1000),1),thumb=round(float(d[th][tt].min()*1000),1),wrist=i,parts=[round(float(q),2) for q in (pen,a,b,c,g,on_,wr,reg)])) if full else s
if __name__=='__main__':
    t0=time.time(); lim=float(sys.argv[1]) if len(sys.argv)>1 else 80; best=None; cost(np.array([0,.150,.968,8,20,10,2,20,2,14,0,-6,14,10,20,.3])); print('one look',round(time.time()-t0,2),'s')
    seeds=[np.array([te,.150,.968,de,ka,10,2,20,2,14,0,-6,14,10,20,.3],float) for te in (0,20,-20) for de in (5,20) for ka in (15,30)]; pop=np.array([s for s in seeds]+[LO_+(HI_-LO_)*(.25+.5*rng.random(16)) for _ in range(20)]); f=np.array([cost(x) for x in pop]); g=0
    while time.time()-t0<lim:          # differential evolution
        g+=1
        for i in range(len(pop)):
            j,k,l=rng.choice(len(pop),3,replace=False); bi=pop[f.argmin()]; y=pop[i]+rng.uniform(.4,.9)*(bi-pop[i])*(rng.random()<.6)+rng.uniform(.4,.8)*(pop[j]-pop[k]); y=np.where(rng.random(16)<.8,y,pop[i]); cy=cost(y)
            if cy<f[i]: pop[i],f[i]=y,cy
            if time.time()-t0>lim: break
    x=np.clip(pop[f.argmin()],LO_,HI_); s,i=cost(x,True); print('generations',g,'cost',round(float(s),2),i); print(np.round(x,3).tolist()); json.dump(dict(x=np.round(x,4).tolist(),cost=float(s)),open(A+'/wip/grip.json','w'))
