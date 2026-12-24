from slab import *
# mackerel: small cloudlets in loose rows across the wind. Dense patches that thin out into single flakes at their edge
r=ring(26,9,.95,3)*.75+ring(40,14,1.4,4)*.5; big=power(1.5,2,6,15); fine=power(.9,24,110,6); warp=power(1.4,3,12,8)
m=r*.74+big*.92+fine*.24+warp*.2-.60; h=smooth(-.12,2.3,m)**.85; thick=h*13; l,tau=light(thick,9-thick*.35,24,.20,.10)
al=1-np.exp(-tau*.85); L=fill(np.clip(l*1.12,0,1),al)
# silk: threads of different length and thickness, gathered in bundles that fray at the ends
f=fibres(31,120,.75,32); g=fibres(37,40,.75,32); s=fibres(43,190,.75,32); env=power(1.9,1,4,33); w2=power(1.0,3,20,36); soft=np.real(np.fft.ifft2(np.fft.fft2(f*.6+g*.4)*np.exp(-(K/16)**2)))
c=smooth(-.2,3.4,f*.34+g*.30+s*.18+soft*1.0+env*1.05+w2*.55-.1)
np.savez_compressed('high_raw.npz',l=L,a=al,c=c); print(L.min(),L.max(),al.mean(),c.mean(),c.max())
bg=np.array([.47,.42,.62]); lit=np.array([1.,.74,.55]); sh=np.array([.62,.5,.66]); v=(sh+(lit-sh)*L[...,None])*al[...,None]+bg*(1-al[...,None]); q=lit*c[...,None]+bg*(1-c[...,None]); pic('high_see.png',np.concatenate([v,q],1)**.75)
