# joins the baked cards to the two pictures of the game: colour + outline, and relief (r, g) with leaf or flower (b)
import sys, os, numpy as np
from PIL import Image
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'out'); C=512
def rd(n,k): return np.asarray(Image.open(f'{D}/{n}_{k}.png').convert('RGBA')).astype(np.float32)/255
def box(a,r):   # mean of a square of 2r+1
    p=np.pad(a,((r+1,r),(r+1,r)),mode='edge').cumsum(0).cumsum(1); n=2*r+1
    return (p[n:,n:]-p[:-n,n:]-p[n:,:-n]+p[:-n,:-n])/(n*n)
def down(a,f): h,w=a.shape[:2]; return a.reshape(h//f,f,w//f,f,-1).mean((1,3))
def cell(n,W=C,H=C,m=8,dark=.42,crop=True):
    c,no,d,l=[rd(n,k) for k in 'cndl']; a=(c[...,3]>.5).astype(np.float32)
    if n=='rosemary':   # flowers only where twigs are, none in the air
        g=a*(l[...,0]>.5)*(l[...,2]<.5); a[(l[...,2]>.5)&(box(g,26)<.3)]=0
    ys,xs=np.where(a>0); h0,w0=a.shape
    if crop:   # the plant fills its cell: foot at the lower edge, the middle stays the middle
        y0,y1=np.quantile(ys,.0005),np.quantile(ys,.9995); hw=np.quantile(abs(xs-w0/2),.998); s=max((y1-y0)/(H-m-2),2*hw/(W-2*m)); 
        box_=(w0/2-W/2*s,y1-(H-3)*s,w0/2+W/2*s,y1+3*s)
    else: box_=(0,0,w0,h0)
    F=4
    def rs(x):
        return np.stack([np.asarray(Image.fromarray(x[...,i]).transform((W*F,H*F),Image.EXTENT,box_,Image.NEAREST if 0 else Image.BILINEAR)) for i in range(x.shape[2])],-1)
    A=a[...,None]; hgt=(1-d[...,:1])
    P=rs(np.concatenate([(c[...,:3]**2.2)*A,no[...,:3]*A,hgt*A,l[...,:3]*A,A],-1)); a=np.clip(P[...,-1:],0,1); 
    P=np.where(a>.01,P/np.maximum(a,.01),0); lin,nn,h,lf=P[...,:3],P[...,3:6],P[...,6],P[...,7:10]; a1=(a[...,0]>.5).astype(np.float32)
    # light that is missing: how much stands higher near by, small and large
    rng=np.ptp(h[a1>0]); occ=0
    for r,s,k in ((6,.05,.5),(20,.10,.6),(64,.20,.65)):
        b=box(a1,r); m_=box(h*a1,r)/np.maximum(b,.02); occ=occ+k*np.clip((m_-h)/(s*rng)+.15*(b-.5),0,1)*np.clip(b*1.6,0,1)
    ao=np.clip(1-occ,0,1); ao=dark+(1-dark)*ao; print(n,'open',round(float(ao[a1>0].mean()),2),'cover',round(float(a1.mean()),2),'colour',[round(float(x),3) for x in lin[a1>0].mean(0)])
    A=a1[...,None]; Q=down(np.concatenate([lin*ao[...,None]*A,nn*A,lf*A,A],-1),F); a=Q[...,-1:]; Q=np.where(a>.004,Q/np.maximum(a,.004),0); return Q[...,:3],Q[...,3:6],Q[...,6:9],a[...,0]
def fill(x,a):   # colours run on under the outline, so that no dark rim appears
    w=(a>.25).astype(np.float32); y=x*w[...,None]; out=y.copy(); have=w.copy(); r=1
    while (have<.5).any() and r<400:
        b=box(w,r); q=np.stack([box(y[...,i],r) for i in range(x.shape[2])],-1)/np.maximum(b,1e-5)[...,None]; t=(have<.5)&(b>1e-4); out[t]=q[t]; have[t]=1; r=int(r*1.7)+1
    return out
def main(out):
    W,H=4*C,2*C; col=np.zeros((H,W,3),np.float32); nor=np.zeros((H,W,3),np.float32); al=np.zeros((H,W),np.float32)
    names=[['pine','juniper','mastic','olive'],['rosemary','dry','dune']]
    def put(n,x,y,w=C,h=C,**k):
        c,no,l,a=cell(n,w,h,**k); a=np.clip(a*1.25,0,1); v=no*2-1; b=np.clip(l[...,0]*.5+l[...,2]*.5,0,1); q=np.dstack([v[...,0]*.5+.5,v[...,1]*.5+.5,b]); s=(slice(y,y+h),slice(x,x+w)); col[s]=fill(c,a); nor[s]=fill(q,a); al[s]=a
    for j,r in enumerate(names):
        for i,n in enumerate(r): put(n,i*C,j*C,dark=.5 if n in('dry','dune') else .34)
    put('stalk',3*C+256,C,256,C,dark=.5)
    t=lambda k:np.asarray(Image.open(os.path.join(D,'../../dl/tex/pine_bark/',k+'.jpg')).convert('RGB').crop((0,0,512,1024)).resize((256,512),Image.LANCZOS)).astype(np.float32)/255
    b=(t('Diffuse')**2.2)*(.35+.65*t('AO')**2); g=b.mean(2,keepdims=True); b=(g+(b-g)*.55)*1.5*np.array([1.02,1,.98]); q=t('nor_gl'); q[...,2]=0; s=(slice(C,H),slice(3*C,3*C+256)); col[s]=b; nor[s]=q; al[s]=1; print('bark',b.mean((0,1)))
    np.savez_compressed(D+'/atlas.npz',c=col,n=nor,a=al)
    enc=lambda c:np.clip(c,0,1)**(1/2.2)
    im=Image.fromarray((np.dstack([enc(col),al])*255+.5).astype(np.uint8),'RGBA'); nm=Image.fromarray((nor*255+.5).astype(np.uint8))
    im.save(out+'/leaves.png'); nm.save(out+'/leaves_n.png')
    return im,nm
if __name__=='__main__':
    im,nm=main(D); bg=Image.new('RGBA',im.size,(150,155,160,255)); bg.alpha_composite(im); bg.convert('RGB').save(D+'/atlas_look.jpg',quality=88)
