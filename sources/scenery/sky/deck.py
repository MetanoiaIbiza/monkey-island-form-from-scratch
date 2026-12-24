from slab import *
# closed ceiling seen from below: hanging folds, lit from the open horizon
a=ring(6,2.5,.9,51)*.75+ring(12,5,None,52)*.5+power(1.5,2,5,53)*.5+power(1.35,14,120,54)*.34
H=44; bottom=np.clip(17-a*5.2,2,34); y=np.arange(H)[:,None,None]
def ceil_light(b,sig,low):
    d=smooth(-1.2,1.6,y-b).astype(np.float32)*sig; A=np.zeros((H,S)); out=np.zeros((S,S)); U=np.arange(S); du=SUN[0]/SUN[1]
    def sh(a): u=(U-du)%S; i=np.floor(u).astype(int); f=u-i; return a[:,i]*(1-f)+a[:,(i+1)%S]*f
    def rise(a): q=np.zeros_like(a); q[1:]=a[:-1]*low; q[0]=0; return q+a*(1-low)
    for p in (0,1):
        for v in range(S):
            q=d[:,v,:]; l=.62*np.exp(-(A+q*.5))+.26*np.exp(-(A+q*.5)*.3)+.12*np.exp(-(A+q*.5)*.08)
            if p: T=np.exp(-(np.cumsum(q,0)-q*.5)); out[v]=(T*(1-np.exp(-q))*l).sum(0)
            A=rise(sh(A+q))
    return out
L=ceil_light(bottom,.22,.30); L=L/np.percentile(L,99.5); th=smooth(-2.1,2.1,a)
# streets: torn heaps in rows along the wind
s=ring(5,1.6,.30,61,np.pi/2)*.85+ring(13,5,None,62)*.55+ring(27,10,None,63)*.34+power(1.1,30,140,64)*.22+power(1.5,1,4,65)*.35; st=smooth(-1.4,2.2,s-.25)
np.savez_compressed('deck_raw.npz',l=np.clip(L,0,1),t=th,s=st); print(L.mean(),th.mean(),st.mean())
dk=np.array([.30,.33,.42]); lt=np.array([.95,.72,.52]); v=dk*(.6+.5*(1-th[...,None]))+(lt-dk)*np.clip(L,0,1)[...,None]*.8; q=np.repeat(st[...,None],3,2); pic('deck_see.png',np.concatenate([v,q],1)**.8)
