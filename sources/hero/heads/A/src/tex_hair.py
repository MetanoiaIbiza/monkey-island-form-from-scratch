# tex_hair.py : opaque hair texture 512 x 1024 for the solid ribbons, root = bottom, tip = top; 5 tonal columns (0 darkest ... 4 lightest), a ribbon takes a random narrow slice of a column
import sys; sys.dont_write_bytecode=True; import paths
import numpy as np, cv2; from scipy import ndimage as ndi
from paths import A; N=1024; rng=np.random.default_rng(21)
ss=lambda a,b,x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
root,mid,tip=(np.array(q,'f4') for q in ((33,25,21),(63,49,41),(111,93,80)))
def tone(v): v=np.asarray(v,'f4')[...,None]; g1,g2=ss(.0,.42,v),ss(.42,1.0,v); return (root*(1-g1)+mid*g1)*(1-g2)+tip*g2
out=np.zeros((N,N,3),'f4'); al=np.ones((N,N),'f4'); v=(1-(np.arange(N)+.5)/N)
def noise1(n,sig): w=rng.normal(0,1,n+400); w=cv2.GaussianBlur(w[None].astype('f4'),(0,0),sig)[0][200:-200]; return w/w.std()
BR=[.56,.74,.90,1.08,1.28]; ed=np.linspace(0,512,6).round().astype(int)
for k in range(5):
    W=ed[k+1]-ed[k]; a=np.zeros((N,W),'f4'); u=np.arange(W)
    for sig,am in ((.7,.55),(1.6,.60),(4.0,.50),(10,.35)):
        b1,b2,b3=(noise1(W*3,sig) for _ in range(3)); wv=(noise1(N,150)*W*.030+noise1(N,50)*W*.008)[:,None]; x=(u[None]+W+wv).clip(0,3*W-1); f=lambda b: np.interp(x.ravel(),np.arange(W*3),b).reshape(N,W); vv=v[:,None]; m1,m2=ss(.18,.5,vv+.06*noise1(N,70)[:,None]),ss(.52,.85,vv+.06*noise1(N,70)[:,None]); a+=am*((f(b1)*(1-m1)+f(b2)*m1)*(1-m2)+f(b3)*m2)
    c=tone(v)[:,None]*BR[k]; s=1+.225*np.clip(a,-2.2,2.6)+.12*np.exp(-((v[:,None]-.52)/.15)**2)*(1+.5*np.clip(a,0,2)); out[:,ed[k]:ed[k+1]]=c*s[...,None]+np.clip(a,0,2.5)[...,None]*np.array((3.2,2.7,2.1),'f4')*(.3+v[:,None,None])
cv2.imwrite(A+'/tex/hair.png',np.clip(out[:,:512,::-1],0,255).round().astype('u1'))
