# computes the waves of the sea once and stores them in parts/sea/w2_*.npy (sea.py only adds them up). Run: ../fit/venv/bin/python -I parts/sea/sea_pre.py   (4.5 min, one core), then sea_pre_far.py (5 min), then caps_pre.py (some seconds)
# idea: every wave has a frequency of n/8 Hz, so the whole sea is  sum over n of  C_n(place)*cos(2 pi n t/8)+S_n(place)*sin(2 pi n t/8).  C_n and S_n are stored for every point of a mesh that is made for the camera
# (rows about one pixel apart, columns about two). Waves that are too small for a place are left out there and counted as roughness (rough.npy: slope variance that is not in the mesh)
import numpy as np,time,sys,json
D='/tmp/vedra/film/parts/sea/'; g=9.81; TAU=2*np.pi; T_=time.time()
U10=4.3; FETCH=45e3; WDIR=np.arctan2(-.83,.55); LOOP=8.
# ---- mesh: rows at distance Y from the origin (OX,OY), columns at X=Y*tan
OX,OY=.40,-1.2; HC=6.8; PX=7.2e-4
tl=[-.80]
while tl[-1]<.88: tl.append(tl[-1]+PX*np.interp(tl[-1],[-.04,.08,.32,.44],[1.9,1.1,1.1,1.9]))
tans=np.array(tl); fine=np.clip((1.9-np.gradient(tans)/PX)/.8,0,1).astype(np.float32); u=1/9.6; us=[]
while u>1/9500.:
    us.append(u); y=1/u; px=np.interp(y,[12,30,50,75,700,1500],[1.35,1.25,1.0,.62,.6,.8]); u-=px*PX/HC
Y=1/np.array(us); R,C=len(Y),len(tans); X=OX+Y[:,None]*tans[None]; dyc=np.gradient(Y); dyp=Y*Y*PX/HC; dx=Y*PX*1.35
print('rows',R,'cols',C,'points',R*C,flush=True)
# ---- spectrum of Elfouhaily et al. 1997 (young wind sea, down to the ripples) plus a low swell
def omni(k):
    Xf=g*FETCH/U10**2; Om=.84*np.tanh((Xf/2.2e4)**.4)**-.75; kp=g*Om**2/U10**2; cp=np.sqrt(g/kp); km=370.; cm=.23; c=np.sqrt(g/k*(1+(k/km)**2)); us_=.035*U10
    ap=.006*np.sqrt(Om); sg=.08*(1+4*Om**-3); ga=1.7+(6*np.log(Om) if Om>1 else 0); G=np.exp(-(np.sqrt(k/kp)-1)**2/(2*sg**2)); pm=np.exp(-1.25*(kp/k)**2); Fp=pm*ga**G*np.exp(-Om/np.sqrt(10)*(np.sqrt(k/kp)-1)); Bl=.5*ap*cp/c*Fp
    am=.01*(1+np.log(us_/cm)*(1 if us_<=cm else 3)); Bh=.5*am*cm/c*np.exp(-.25*(k/km-1)**2)*pm*ga**G; return (Bl+Bh)/k**3
def spread(k,ph):
    s=np.interp(np.log(k),np.log([.3,.6,2.,12,90]),[9,8,3.6,1.6,1.2]); a=np.cos((ph-WDIR)/2)**2; d=a**s; q=np.linspace(0,TAU,181)[:-1]; n=(np.cos(q/2)**2)[None]**np.linspace(1,9.2,40)[:,None]; nn=n.mean(1)*TAU; return d/np.interp(s,np.linspace(1,9.2,40),nn)
def swell(kx,ky):            # long, low, from a little further left than the wind: 100 m (8 s) and a bit of 25..40 m
    out=0
    for lam,hs,di,wk,wd in ((98,.30,-96,.16,9),(30,.17,-82,.2,14)):
        k0=TAU/lam; a=np.radians(di); k=np.hypot(kx,ky); d=np.angle(np.exp(1j*(np.arctan2(ky,kx)-a))); s=np.exp(-.5*((k-k0)/(wk*k0))**2-.5*(d/np.radians(wd))**2); out=out+(hs/4)**2*s/(TAU*wk*k0*np.radians(wd)*k0)
    return out
kk=np.geomspace(.05,2500,4000); Sk=omni(kk); dk=np.gradient(kk); print('Hs wind',round(4*np.sqrt((Sk*dk).sum()),3),'mss',round((kk**2*Sk*dk).sum(),4),flush=True)
BANDS=[('a',1400.,900.,0.03,TAU/5,1,1e9),('b',173.,121.,TAU/5,TAU/2,1,2600.),('c',61.,43.,TAU/2,TAU/.5,1,700.),('d',16.3,11.7,TAU/.5,TAU/.085,3,150.)]
rng=np.random.default_rng(11); info={}
GEO=lambda q:np.exp(-.5*(q/1.55)**2); SLO=lambda q:np.sqrt(.46+.54*(1+(q/2.2)**2)**-.55); LAT=lambda q:np.exp(-.5*(q/1.7)**2)
# sectors: towards the sides one looks along the columns at an angle. In every sector the waves are followed along its own middle direction (tan = TS) and shortened there to what a row can carry; neighbours are blended over a narrow strip
TS=np.arange(-.72,.90,.18); BL=.035; sm=lambda q:(lambda v:v*v*(3-2*v))(np.clip(q,0,1)); edge=.5*(TS[1:]+TS[:-1]); up=np.stack([sm((tans-e+BL)/(2*BL)) for e in edge]); WS=np.stack([(up[i-1] if i else np.ones(C))*(1-up[i] if i<len(edge) else 1.) for i in range(len(TS))]).astype(np.float32); mss_all=np.zeros((R,len(TS)))
for name,Lx,Ly,k0,k1,nq,ymax in BANDS:
    t0=time.time(); r=int((Y<ymax).sum()); mm=int(np.ceil(k1*Lx/TAU)); m=np.arange(-mm,mm+1); kx=TAU*m/Lx; dky=TAU/Ly; ny0,ny1=-int(np.ceil(k1/dky)),int(np.ceil(.45*k1/dky)); ky=(np.arange(ny0,ny1+1)+rng.uniform(-.45,.45,ny1-ny0+1))*dky
    KX,KY=np.meshgrid(kx,ky); K=np.hypot(KX,KY)+1e-9; ok=(K>=k0)&(K<k1); S2=np.where(ok,omni(K)/K*spread(K,np.arctan2(KY,KX)),0); S2+=swell(KX,KY)*ok if name=='a' else 0; var=S2*(TAU/Lx)*dky
    A=np.sqrt(var)*(rng.normal(size=K.shape)+1j*rng.normal(size=K.shape)); w=np.sqrt(g*K*(1+(K/370)**2)); n=np.maximum(np.round(w*LOOP/TAU/nq).astype(int)*nq,1); ok&=var>var.max()*1e-9; ns=[int(q) for q in np.unique(n[ok])]; ql=np.broadcast_to(rng.uniform(.7,1.7,len(ky))[:,None],K.shape)
    # list of the waves, sorted by frequency and kx, so that all with the same frequency and kx can be added up at once
    jy,jx=np.nonzero(ok); o=np.lexsort((jx,n[jy,jx])); jy,jx=jy[o],jx[o]; key=n[jy,jx].astype(np.int64)*100000+jx; st=np.flatnonzero(np.diff(key,prepend=-1)); gn,gx=key[st]//100000,key[st]%100000
    a_=A[jy,jx].astype(np.complex64); kx_,ky_,k_,q_,v_=[np.asarray(q[jy,jx],np.float32) for q in (KX,KY,K,ql,K**2*var)]; N=4096 if name=='a' else 2048 if name in 'cd' else 1024
    F=[('h',None,1),('dx',1j*kx_/k_,1),('dy',1j*ky_/k_,1),('sx',1j*kx_,0),('sy',1j*ky_,0),('dv',-k_,0)] if name!='d' else [('sx',1j*kx_,0),('sy',1j*ky_,0)]
    P=r*C; M=np.lib.format.open_memmap(D+f'w2_{name}.npy','w+',np.float32,(len(F),P,2*len(ns))); full=float(v_.sum()); dY=np.diff(Y[:r],prepend=Y[0])
    for si,ts in enumerate(TS):
        cs=np.flatnonzero(WS[si]>0); wc=WS[si][cs]; ks=ky_+kx_*np.float32(ts); ph=(ky_*OY+ks*Y[0]).astype(np.float64); kl=None; G=np.zeros((len(F),r,len(st)),np.complex64); wide=np.interp(abs(ts-.2),[.12,.24],[1.,1.62]); Lt=LAT(np.abs(kx)[None]*dx[:r,None]*wide).astype(np.float32)
        for r0 in range(0,r,48):
            rr=np.arange(r0,min(r0+48,r)); ke=np.minimum(np.abs(ks)[None],q_[None]/dyp[rr,None].astype(np.float32))*np.sign(ks)[None]; before=np.concatenate([ke[:1] if kl is None else kl[None],ke[:-1]]); kl=ke[-1]; p_=ph[None]+np.cumsum(.5*(ke+before)*dY[rr,None],0); ph=p_[-1]
            e=np.exp(1j*np.remainder(p_,TAU).astype(np.float32))*a_[None]; Wg=GEO(np.abs(ks)[None]*dyc[rr,None].astype(np.float32)); Ws=SLO(np.abs(ks)[None]*dyp[rr,None].astype(np.float32)); eg,es=e*Wg,e*Ws
            mss_all[rr,si]+=full-((Ws**2*v_[None])*Lt[rr][:,jx]**2).sum(1)
            for b_,(fn,mu,geo) in enumerate(F): q=eg if geo else es; G[b_,rr]=np.add.reduceat(q if mu is None else q*mu.astype(np.complex64)[None],st,axis=1)
        Xs=OX+Y[:r,None]*(tans[cs]-ts)[None]; j=((Xs/Lx)%1.)*N; i0=np.floor(j).astype(np.int64); fr=(j-i0).astype(np.float32).ravel(); i0%=N; i1=(i0+1)%N; off=(np.arange(r)*N)[:,None]; i0=(i0+off).ravel(); i1=(i1+off).ravel(); at=(np.arange(r)[:,None]*C+cs[None]).ravel(); wt=np.tile(wc,r)
        for a,q in enumerate(ns):
            sel=np.flatnonzero(gn==q); col=m[gx[sel]]%N; l_=Lt[:,gx[sel]]
            for b_ in range(len(F)):
                Z=np.zeros((r,N),np.complex64); Z[:,col]=G[b_][:,sel]*l_; z=(np.fft.ifft(Z,axis=1)*N).astype(np.complex64).ravel(); v=z[i0]; v+=(z[i1]-v)*fr; v*=wt; M[b_,at,2*a]+=v.real; M[b_,at,2*a+1]+=v.imag
        print(name,'sector',round(ts,2),round(time.time()-t0,1),'s',flush=True)
    if r<R: mss_all[r:]+=full
    M.flush(); info[name]=dict(rows=r,n=ns,fields=[f[0] for f in F]); print(name,'rows',r,'modes',len(jy),'n',ns,'mss',round(full,4),'MB',round(M.nbytes/1e6),'t',round(time.time()-t0,1),flush=True); del M
tail=(kk**2*Sk*dk)[kk>=TAU/.085].sum(); np.save(D+'tail.npy',tail); print('tail',round(tail,4)); 
np.savez(D+'mesh2.npz',Y=Y,tans=tans,OX=OX,OY=OY,mss=mss_all,ts=TS,dyp=dyp,dx=dx); json.dump(info,open(D+'waves2.json','w'))
for q in (0,200,400,500,600,700,800,R-1): print(round(Y[min(q,R-1)],1),'rough mss',np.round(mss_all[min(q,R-1)],4)[::2])
print('all',round(time.time()-T_,1),'s')
