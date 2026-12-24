# second step after sea_pre.py: computes the rows from 45 m to the horizon again. There a wave that is too short for the rows also keeps its width as seen from the camera, otherwise rows and columns fold into arcs like a fingerprint.
# Run: ../fit/venv/bin/python -I parts/sea/sea_pre_far.py  (some minutes, one core); works on w2_*.npy and mesh2.npz
D_='/tmp/vedra/film/parts/sea/'; src=open(D_+'sea_pre.py').read(); head=src[:src.index("    P=r*C; M=np.lib.format.open_memmap(")]
body='''
    R0=int((Y<45).sum()); M=np.lib.format.open_memmap(D+f'w2_{name}.npy','r+'); full=float(v_.sum()); dY=np.diff(Y[:r],prepend=Y[0]); lim=1/dyp[:r]; far=r-R0; DN=3.; nsa=np.array(ns); ni=np.searchsorted(nsa,n[jy,jx]).astype(np.int64); acc=np.zeros((len(F),far,C,2*len(ns)),np.float32)
    for si,ts in enumerate(TS):
        cs=np.flatnonzero(WS[si]>0); wc=WS[si][cs]; ks=ky_+kx_*np.float32(ts); wide=np.interp(abs(ts-.2),[.12,.24],[1.,1.62]); dt=PX*1.35*wide; ph=(ky_*OY+ks*Y[0]).astype(np.float64)+kx_*OX; kl=None
        for r0 in range(0,R0,96):
            rr=np.arange(r0,min(r0+96,R0)); lm=q_[None]*lim[rr,None].astype(np.float32); ke=np.clip(ks[None],-lm,lm); before=np.concatenate([ke[:1] if kl is None else kl[None],ke[:-1]]); kl=ke[-1]; ph+=(.5*(ke+before)*dY[rr,None]).sum(0)
        L=kx_.astype(np.float64)*Y[R0-1]; nb=int(np.ceil(1.7*2.6/dt/DN))+2; B=2*nb+1; Ex=(np.exp(1j*np.outer((np.arange(B)-nb)*DN,tans[cs]-ts))*wc[None]).astype(np.complex64); G=np.zeros((len(F),len(ns),far,B),np.complex64); mss_all[R0:r,si]=0
        for r0 in range(R0,r,48):
            rr=np.arange(r0,min(r0+48,r)); h_=len(rr); lm=q_[None]*lim[rr,None].astype(np.float32); ke=np.clip(ks[None],-lm,lm); before=np.concatenate([kl[None],ke[:-1]]); kl=ke[-1]; p_=ph[None]+np.cumsum(.5*(ke+before)*dY[rr,None],0); ph=p_[-1]
            Lr=L[None]+np.cumsum(kx_[None]*(np.abs(ks)[None]<lm)*dY[rr,None],0); L=Lr[-1]; b=Lr/DN+nb; use=(b>0)&(b<B-1.001); b=np.clip(b,0,B-1.001); i0=b.astype(np.int64); f1=(b-i0).astype(np.float32); f0=(1-f1)*use; f1=f1*use; lat=LAT(np.abs(Lr)*dt).astype(np.float32)
            e=np.exp(1j*np.remainder(p_,TAU).astype(np.float32))*a_[None]*lat; Ws=SLO(np.abs(ks)[None]*dyp[rr,None].astype(np.float32)); eg,es=e*GEO(np.abs(ks)[None]*dyc[rr,None].astype(np.float32)),e*Ws; mss_all[rr,si]=full-((Ws*lat)**2*v_[None]*use).sum(1)
            idx=((ni[None]*h_+np.arange(h_)[:,None])*B+i0).ravel(); mlen=len(ns)*h_*B
            for b_,(fn,mu,geo) in enumerate(F):
                q=eg if geo else es; q=q if mu is None else q*mu.astype(np.complex64)[None]
                for f_,o_ in ((f0,0),(f1,1)):
                    g_=np.bincount(idx+o_,(q.real*f_).ravel(),mlen)+1j*np.bincount(idx+o_,(q.imag*f_).ravel(),mlen); G[b_][:,rr-R0]+=g_.reshape(len(ns),h_,B).astype(np.complex64)
        for a in range(len(ns)):
            for b_ in range(len(F)): v=G[b_,a]@Ex; acc[b_][:,cs,2*a]+=v.real; acc[b_][:,cs,2*a+1]+=v.imag
        print(name,'far, sector',round(ts,2),'rows',R0,r,'bins',B,round(time.time()-t0,1),'s',flush=True)
    for b_ in range(len(F)): M[b_].reshape(r,C,2*len(ns))[R0:]=acc[b_]
    M.flush(); del M,acc
    MS=MS+mss_all if 'MS' in globals() else mss_all.copy(); mss_all[:]=0; RB=globals().get('RB',[])+[(R0,r,full)]
z=dict(np.load(D+'mesh2.npz')); m_=z['mss']; R0=RB[0][0]; new=np.zeros((R,len(TS)))
new=MS.copy()
for a_0,r_,full in RB: new[r_:]+=full
m_[R0:]=new[R0:]; z['mss']=m_; np.savez(D+'mesh2.npz',**z); print('done',round(time.time()-T_,1),'s')
for q in (R0,600,700,800,R-1): print(round(Y[q],1),np.round(m_[q],4)[::3])
'''
exec(compile(head+body,'sea_pre_far','exec'))
