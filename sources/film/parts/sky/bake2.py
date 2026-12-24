# makes view2.npy for the drifting clouds in src/post.py: the same crop of the sky as view.npy, but one single layer is shown (not three shifted ones), so it needs less sharpening and shows no grain.  Run: post/venv/bin/python -I parts/sky/bake2.py
import numpy as np,cv2
D='/tmp/vedra/film/parts/sky/'; AZ0,AZ1,EL0,EL1=-58.,42.,-1.,54.; p=16384/360; W3=np.float32([.2126,.7152,.0722])
c=np.load(D+'crop16.npy',mmap_mode='r'); x0,x1=round((62+AZ0)*p),round((62+AZ1)*p); y0,y1=round((58-EL1)*p),round((58-EL0)*p); c=np.asarray(c[y0:y1,x0:x1],np.float32); hm=np.load(D+'haze.npy'); hz=EL1*p
g=lambda v,s:cv2.GaussianBlur(v,(0,0),s)
e=np.log2(np.maximum(c,1e-3)); l=e@W3; q=e-l[...,None]                      # brightness in stops and colour apart
n=l-g(l,1.); act=np.sqrt(g((g(l,1.)-g(l,5.))**2,6.)); print('noise',np.median(np.abs(n))*1.48,'structure 50/90/99%',np.percentile(act[::4,::4],[50,90,99]).round(3))
s=l
for _ in range(2): s=cv2.bilateralFilter(s,9,.10,2.6)                        # flat parts become smooth, edges of the clouds stay
k=np.clip((act-.03)/.09,0,1); k=(k*k*(3-2*k)); l2=g(s,1.1)*(1-k)+g(l,.75)*k    # where there is structure, the picture itself (slightly softened: it is shown smaller), else the smooth one
el=(hz-np.arange(c.shape[0])-.5)/p; up=np.clip(el/6,0,1)[:,None].astype(np.float32); d=.40*(l2-g(l2,3.2))+.30*(l2-g(l2,9.)); l2=l2+np.clip(d,-.3,.3)*up
q=np.dstack([g(q[...,i],2.2) for i in range(3)]); c=np.exp2(l2[...,None]+q).astype(np.float32)
az=np.linspace(AZ0,AZ1,c.shape[1],endpoint=False); col=np.stack([np.interp(1024+az*2048/360,np.arange(2048),hm[:,i]) for i in range(3)],1).astype(np.float32); m=np.clip(1-(el-.02)/.75,0,1)[:,None,None]; m=m*m*(3-2*m); c=c*(1-m)+col[None]*m
np.save(D+'view2.npy',c.astype(np.float16)); print(c.shape,c.max(),'noise now',np.median(np.abs(l2-g(l2,1.)))*1.48)
