# outlines -> relief: exact distance to the outline for every grid point inside the letters, then a chiselled profile. Writes work/relief_<lang>.npz (read by render3d.py) ; relief.py <lang> [scale]
import sys,os,time; T=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,T); os.makedirs(T+'/work',exist_ok=True)
import numpy as np,glyphs as g
from scipy.spatial import cKDTree
from scipy import ndimage as nd
from PIL import Image,ImageDraw
FW=1400                                   # width of the finished picture in pixels
def noise(shape,wave,seed,oct=1,gain=.5):
    """smooth noise -1..1, wave = size of one bump in grid points"""
    r=np.random.default_rng(seed); out=0; a=1; tot=0
    for o in range(oct):
        w=max(wave/2**o,2.); n=(int(shape[0]/w)+4,int(shape[1]/w)+4); out=out+a*nd.zoom(r.standard_normal(n).astype(np.float32),(w,w),order=3)[int(w):int(w)+shape[0],int(w):int(w)+shape[1]]; tot+=a; a*=gain
    return out/tot
def rings(p):
    for q in (p.geoms if hasattr(p,'geoms') else [p]): yield np.array(q.exterior.coords); yield from (np.array(i.coords) for i in q.interiors)
def raster(polys,k,ox,oy,W,H,ss=4):
    m=np.zeros((H,W),np.float32)
    for p in polys:
        x0,y0,x1,y1=p.bounds; a,b=max(int(ox+x0*k)-2,0),max(int(oy-y1*k)-2,0); c,d=min(int(ox+x1*k)+3,W),min(int(oy-y0*k)+3,H); im=Image.new('L',((c-a)*ss,(d-b)*ss),0); dr=ImageDraw.Draw(im)
        for q in (p.geoms if hasattr(p,'geoms') else [p]):
            t=Image.new('L',im.size,0); e=ImageDraw.Draw(t); f=lambda r:[((ox+x*k-a)*ss,(oy-y*k-b)*ss) for x,y in r]; e.polygon(f(q.exterior.coords),fill=255); [e.polygon(f(i.coords),fill=0) for i in q.interiors]; im.paste(255,(0,0),t)
        m[b:d,a:c]=np.maximum(m[b:d,a:c],np.asarray(im.resize((c-a,d-b),Image.BOX),np.float32)/255)
    return m
def field(polys,k,ox,oy,W,H,step=.2):
    """signed distance (grid points, >0 inside) from every grid point near the letters to the outline"""
    cov=raster(polys,k,ox,oy,W,H); pts=[]; arc=[]; a0=0.
    for p in polys:
        for r in rings(p):
            q=np.stack([ox+r[:,0]*k,oy-r[:,1]*k],1); s=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))]; n=max(int(s[-1]/step),8); u=np.linspace(0,s[-1],n,endpoint=False); pts.append(np.stack([np.interp(u,s,q[:,0]),np.interp(u,s,q[:,1])],1)); arc.append(a0+u/k); a0+=s[-1]/k+97.3
    P=np.concatenate(pts); near=nd.maximum_filter(cov,9)>0; yy,xx=np.nonzero(near); d,i=cKDTree(P).query(np.stack([xx+.5,yy+.5],1).astype(np.float32),workers=1); D=np.full((H,W),-9.,np.float32); inside=cov[yy,xx]>.5; D[yy,xx]=np.where(inside,d,-d); Q=np.zeros((H,W,2),np.float32); Q[yy,xx]=P[i]; Sx=np.zeros((H,W),np.float32); Sx[yy,xx]=np.concatenate(arc)[i]; return D,cov,Q,Sx
def cuts(S,L=27.,seed=4):
    """hand-cut facets: along the outline the chisel sets in anew every L units (irregular), every cut is slightly hollow; 0 on the crests, 1 in the middle of a cut, and a small random tilt per cut"""
    r=np.random.default_rng(seed); e=np.cumsum(L*r.uniform(.62,1.5,int(S.max()/L*1.25)+8)); i=np.searchsorted(e,S); a=np.where(i>0,e[np.maximum(i-1,0)],0); b=e[np.minimum(i,len(e)-1)]; u=(S-a)/np.maximum(b-a,1e-3)*2-1; dep=r.uniform(.45,1.,len(e))[np.minimum(i,len(e)-1)]; tilt=r.uniform(-1,1,len(e))[np.minimum(i,len(e)-1)]; return (1-u*u)*dep,u*tilt
def profile(d,big):
    """height (units) of the chiselled letter over the distance d from the outline: steep polished edge, fine groove, then the slope up to the ridge"""
    if big: a,b=8.,14.; h=np.where(d<a,d*1.55,a*1.55+(np.minimum(d,b)-a)*.12); return h-3.4*np.exp(-((d-b-1.2)/2.4)**2)+np.maximum(d-b,0)*.68
    a=26.; return np.where(d<a,d*.95,a*.95+(np.minimum(d,46.)-a)*.16)      # small size: narrow bevel, calm bright face
def make(lang,scale=2.,cut=.46,**kw):
    big,small,box=g.layout(lang,**kw); x0,y0,x1,y1=box; k=FW*scale/(x1-x0); W=int(FW*scale); H=int(round((y1-y0)*k/scale/2)*2*scale); ox,oy=-x0*k,y1*k; A,c1,q1,s1=field(big,k,ox,oy,W,H); B,c2,q2,s2=field(small,k,ox,oy,W,H)
    sh=(H,W); n1=noise(sh,90*k,3,2); n2=noise(sh,26*k,5,2); n3=noise(sh,9*k,8,2); d=np.maximum(A/k,0)
    # worn: the outer edge is not a perfect line, here and there a nick; the slopes carry the cuts of the chisel
    nick=np.clip(noise(sh,15*k,21,2)-1.25,0,1)*7.; dd=np.maximum(d-nick*np.exp(-(d/11.)**2)+n2*.55*np.exp(-(d/14.)**2),0); h=profile(dd,True); c,t=cuts(s1,38.); wear=np.clip(.62+noise(sh,120*k,41,2)*.55,.12,1.15); c=c*wear; t=t*wear; face=np.clip((d-17)/6,0,1); h=h-face*(c*cut+t*.30)+face*(n1*.9+n3*.05); rd=np.clip(noise(sh,40*k,31,2)-.5,0,1); h1=np.where(A>0,h,0)*k
    d2=np.maximum(B/k,0); c2_,t2=cuts(s2,17.,9); h2=np.where(B>0,profile(d2/g.SIZE,False)*g.SIZE-np.clip(d2/6,0,1)*c2_*.12+n2*.10*np.clip(d2/6,0,1),0)*k
    h1=nd.gaussian_filter(h1.astype(np.float32),1.35*k); h2=nd.gaussian_filter(h2.astype(np.float32),.65*k); h1=h1-rd*np.maximum(h1-nd.gaussian_filter(h1,5*k),0)*.7      # ridges rubbed round in some places
    return dict(big=A,small=B,q1=q1,q2=q2,h1=h1,h2=h2,cov=np.maximum(c1,c2),k=k,scale=scale)
if __name__=='__main__':
    for lang in sys.argv[1].split(','):
        t=time.time(); r=make(lang,float(sys.argv[2]) if len(sys.argv)>2 else 2.); np.savez(f'{T}/work/relief_{lang}.npz',**r); print(lang,r['big'].shape,'k',round(r['k'],3),round(time.time()-t,1),'s')
