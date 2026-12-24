# makes view.npy = the sky the camera sees, from crop16.npy: 100 x 55 degrees, slightly sharpened (the drift mixes three shifted copies, that costs a little sharpness), with the haze band on the horizon. Run: ../fit/venv/bin/python -I parts/sky/bake.py
import numpy as np
from scipy.ndimage import gaussian_filter as gf
D='/tmp/vedra/film/parts/sky/'; AZ0,AZ1,EL0,EL1=-58.,42.,-1.,54.; p=16384/360
c=np.load(D+'crop16.npy',mmap_mode='r'); x0,x1=round((62+AZ0)*p),round((62+AZ1)*p); y0,y1=round((58-EL1)*p),round((58-EL0)*p); c=np.asarray(c[y0:y1,x0:x1],np.float32); hz=EL1*p; hm=np.load(D+'haze.npy')
L=np.log(np.maximum(c@np.array([.2126,.7152,.0722],np.float32),1e-3)); el=(hz-np.arange(c.shape[0])-.5)/p; k=np.clip(el/6,0,1)[:,None]; d=.62*(L-gf(L,3.2))+.30*(L-gf(L,8.)); c*=np.exp(np.clip(d,-.25,.25)*k)[...,None]
az=np.linspace(AZ0,AZ1,c.shape[1],endpoint=False); col=np.stack([np.interp(1024+az*2048/360,np.arange(2048),hm[:,i]) for i in range(3)],1).astype(np.float32); m=np.clip(1-(el-.02)/.75,0,1)[:,None,None]; m=m*m*(3-2*m); c=c*(1-m)+col[None]*m
np.save(D+'view.npy',c.astype(np.float16)); print(c.shape,c.max())
