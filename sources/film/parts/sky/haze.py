# colours of the haze on the horizon, taken from the sky picture itself: one colour for each azimuth (2048 = 360 degrees, sunset in the middle), smooth from side to side. Used by sky.py and sea.py. Run: ../fit/venv/bin/python -I parts/sky/haze.py
import numpy as np
D='/tmp/vedra/film/'
a=np.load(D+'hdri/fire_c.npy',mmap_mode='r'); h,w,_=a.shape; hz=h//2; p=w/360
def band(e0,e1,s):
    b=np.median(np.asarray(a[hz-round(e1*p):hz-round(e0*p)],np.float32),0); b=b.reshape(2048,4,3).mean(1); k=np.exp(-.5*(np.arange(-300,301)/(s*2048/360))**2); k/=k.sum(); return np.stack([np.convolve(np.concatenate([b[-300:,c],b[:,c],b[:300,c]]),k,'valid') for c in range(3)],1)
H=band(.05,.7,1.6); np.save(D+'parts/sky/haze.npy',H.astype(np.float32))
W=band(-2.2,-.5,2.5)
for az in (-60,-45,-30,-20,-10,-5,0,5,10,20,30,45,60):
    i=1024+round(az*2048/360); q=lambda e0,e1:np.asarray(a[hz-round(e1*p):hz-round(e0*p),w//2+round((az-1.5)*p):w//2+round((az+1.5)*p)],np.float32).reshape(-1,3).mean(0); print(az,'haze',H[i].round(2),'real sea -.5..-2.2',W[i].round(2),'sky 3..8',q(3,8).round(2),'sky 10..20',q(10,20).round(2),'sky 25..40',q(25,40).round(2))
