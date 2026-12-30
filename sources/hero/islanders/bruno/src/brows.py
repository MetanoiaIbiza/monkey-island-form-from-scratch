# brows.py : draws the single hairs of the brows into the skin picture (skin.py calls it last). the raised hairs of hairs.py stand on top; where they thin out, on a phone or from afar, the drawn ones keep the brow closed.
# run alone it draws them again on the last skin picture (wip/skin_plain.png) -> tex/skin.png, tex/skin_m.png
import sys,numpy as np,cv2; from paths import A; from regions import BROW,BTH
SS=8                                                                   # drawn eight times larger, then reduced
def surface():
    """triangles round the brows: place on head A (mm, seen from the front) and place in the picture"""
    z=np.load(A+'/wip/skin_hi.npz',allow_pickle=True); P,T,TU=z['PA'].astype(float),z['T'],z['TU'].astype(float); P=P*(1000 if np.abs(P).max()<10 else 1); c=P[T].mean(1); m=(np.abs(c[:,0])<66)&(c[:,2]>1692)&(c[:,2]<1726)&(c[:,1]<-95)&(z['chart']==0); return P[T[m]][:,:,[0,2]],TU[m]
def to_uv(q,tri,uv):
    """points (x,z) -> place in the picture"""
    a,b,c=tri[:,0],tri[:,1],tri[:,2]; d=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*(b[:,1]-a[:,1]); d=np.where(np.abs(d)<1e-6,1e-6,d); o=np.empty((len(q),2))
    for i,(x,z) in enumerate(q):
        w1=((x-a[:,0])*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*(z-a[:,1]))/d; w2=((b[:,0]-a[:,0])*(z-a[:,1])-(x-a[:,0])*(b[:,1]-a[:,1]))/d; w=np.stack([1-w1-w2,w1,w2],1); j=np.argmax(w.min(1)); o[i]=np.clip(w[j],0,1)@uv[j]/np.clip(w[j],0,1).sum()
    return o
def paint(im,n=230,tone=.40,strength=.86):
    """im: picture (BGR, 8 bit) -> picture with brows. n hairs a side, tone: soft shade under them"""
    H,W=im.shape[:2]; tri,uv=surface(); rng=np.random.default_rng(77); hairs=[]; soft=[]
    for sx in (1,-1):
        bx,bz=BROW[sx]; bz=np.array(bz)+(1.0 if sx>0 else .6); xi,xo=bx[0]-.2,bx[-1]+.6
        for i in range(n):
            tb=((i+rng.uniform(0,1))/n)**.92; d=np.clip(rng.normal(0,.48),-1.0,1.0); xa=xi+(xo-xi)*tb; za=np.interp(xa,bx,bz)+d*np.interp(tb,*BTH); an=np.radians(np.interp(tb,[0,.13,.26,.44,.61,.77,.92],[78,54,30,11,-6,-22,-36])-24*d+rng.normal(0,8)); L=rng.uniform(4.6,9)*np.interp(tb,[0,.15,.6,.85,1],[.62,1,1.05,.80,.50])*(1-.25*abs(d))
            t=np.linspace(0,1,7); a=an-np.radians(rng.normal(9,7))*t; s=np.c_[np.cos(a)*sx,np.sin(a)]; q=np.array([sx*xa,za])+np.r_[[[0,0]],np.cumsum(.5*(s[1:]+s[:-1])*L/6,0)]; hairs.append((to_uv(q,tri,uv),rng.uniform(.22,.38)*np.interp(tb,[0,.14,.80,1],[.60,1,1,.62]),rng.uniform(0,1)))
        for tb in np.linspace(.02,.97,46): xa=xi+(xo-xi)*tb; za=np.interp(xa,bx,bz); soft.append((to_uv(np.array([[sx*xa,za],[sx*xa,za+np.interp(tb,*BTH)]]),tri,uv),np.interp(tb,[0,.12,.8,1],[.45,1,1,.35])))
    al=np.concatenate([h[0] for h in hairs]); px=np.c_[al[:,0]*W,(1-al[:,1])*H]; x0,y0=np.maximum(px.min(0).astype(int)-8,0); x1,y1=np.minimum(px.max(0).astype(int)+9,[W,H]); w,h=x1-x0,y1-y0; at=lambda u:np.c_[(u[:,0]*W-x0)*SS,((1-u[:,1])*H-y0)*SS]
    print('  brows: window',w,'x',h,'picture points'); sh=np.zeros((h*SS,w*SS),'f4')
    for u,k in soft: q=at(u); r=np.linalg.norm(q[1]-q[0]); cv2.circle(sh,tuple(int(v) for v in q[0]),max(int(r*.80),1),float(k),-1,cv2.LINE_AA)
    sh=cv2.GaussianBlur(sh,(0,0),1.5*SS); mm=np.median([np.linalg.norm(np.diff(at(h_[0]),axis=0),axis=1).sum() for h_ in hairs])/7.4          # picture points a millimetre
    col=np.zeros((h*SS,w*SS,3),'f4'); cov=np.zeros((h*SS,w*SS),'f4'); C0,C1=np.array([52,37,30.]),np.array([112,82,63.])
    for u,wd,k in hairs:
        q=at(u); m=len(q)-1; g0=np.maximum(q.min(0).astype(int)-12,0); g1=np.minimum(q.max(0).astype(int)+13,[w*SS,h*SS]); lay=np.zeros((g1[1]-g0[1],g1[0]-g0[0]),'u1'); q=q-g0; win=(slice(g0[1],g1[1]),slice(g0[0],g1[0]))
        for i in range(m): cv2.line(lay,tuple(int(v*16) for v in q[i]),tuple(int(v*16) for v in q[i+1]),255,max(int(round(wd*mm*(1-.62*(i/m)**1.6))),1),cv2.LINE_AA,4)
        l=(lay/255.).astype('f4'); c=(C0+(C1-C0)*k**1.7)[::-1]; col[win]=col[win]*(1-l[...,None])+c*l[...,None]; cov[win]=np.maximum(cov[win],l)
    dn=lambda a:cv2.resize(a,(w,h),interpolation=cv2.INTER_AREA); pre=dn(col*cov[...,None]); a=dn(cov)[...,None]; s=dn(sh)[...,None]*tone; o=im.astype('f4'); r=o[y0:y1,x0:x1]; r=r*(1-s)+np.array([58,76,108.])*s; r=r*(1-a*strength)+pre/np.maximum(a,1e-4)*a*strength; o[y0:y1,x0:x1]=r; return np.clip(o+.5,0,255).astype('u1'),(x0,y0,x1,y1)
def write(im):
    """skin picture without drawn brows -> the pictures of both versions. on the phone fewer raised hairs stand on top, so the drawn ones are stronger there"""
    cv2.imwrite(A+'/wip/skin_plain.png',im); cv2.imwrite(A+'/tex/skin.png',paint(im,tone=.30,strength=.55)[0]); cv2.imwrite(A+'/tex/skin_m.png',paint(im,strength=.82)[0])
if __name__=='__main__': write(cv2.imread(A+'/wip/skin_plain.png'))
