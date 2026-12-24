# tex_small.py : 256 px atlas for beard, brows and lashes: 4 opaque tonal columns (dark, middle, light, grey), root = bottom, tip = top. The hairs are solid slivers, no transparency.
import sys; sys.dont_write_bytecode=True; import paths
import numpy as np, cv2
from paths import A; N=256; rng=np.random.default_rng(8)
ss=lambda a,b,x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
out=np.zeros((N,N,3),'f4'); v=1-(np.arange(N)+.5)/N
PAL=[((49,36,30),(67,50,42),(86,65,54)),((60,45,37),(88,66,55),(115,88,73)),((75,57,47),(113,86,71),(149,118,99)),((94,81,72),(136,124,113),(166,155,144))]
def tone(p,v): r,m,t=(np.array(q,'f4') for q in p); v=np.asarray(v,'f4')[...,None]; g1,g2=ss(0,.45,v),ss(.45,1,v); return (r*(1-g1)+m*g1)*(1-g2)+t*g2
for k in range(4):
    w=cv2.GaussianBlur(rng.normal(0,1,(1,64)).astype('f4'),(0,0),1.1)[0]; w/=w.std(); w2=cv2.GaussianBlur(rng.normal(0,1,(1,64)).astype('f4'),(0,0),3)[0]; w2/=w2.std(); out[:,k*64:(k+1)*64]=tone(PAL[k],v)[:,None]*(1+.16*w+.10*w2)[None,:,None]
cv2.imwrite(A+'/tex/small.png',np.clip(out,0,255)[:,:,::-1].round().astype('u1'))
