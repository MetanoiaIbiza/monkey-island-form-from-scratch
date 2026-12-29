# photographed surfaces for the things of props.js: relief (r, g), light and dark (b) in the upper half, where paint chips off first in the lower half. One square of 256 for each skin
import numpy as np, os
from PIL import Image
H=os.path.dirname(os.path.abspath(__file__)); T=H+'/../dl/tex/'; W=256
def im(n,k,box,mode='RGB',size=(W,W)):
    i=Image.open(f'{T}{n}/{k}.jpg').convert(mode); return np.asarray(i.crop(box).resize(size,Image.LANCZOS)).astype(np.float32)/255
def blur(a,r):
    p=np.pad(a,((r+1,r),(r+1,r)),mode='wrap').cumsum(0).cumsum(1); n=2*r+1; return (p[n:,n:]-p[:-n,n:]-p[n:,:-n]+p[:-n,:-n])/(n*n)
def tile(x,k=36,ax=(0,1)):   # makes the edges meet: the last k rows run over into what lies before the first
    for q in ax:
        x=np.moveaxis(x,q,0); n=x.shape[0]-k; w=np.linspace(0,1,k).reshape(-1,*[1]*(x.ndim-1)); w=w*w*(3-2*w); y=x[:n].copy(); y[:k]=x[:k]*w+x[n:]*(1-w); x=np.moveaxis(y,0,q)
    return x
def scan(n,box,seam=True,turn=False,k=36):
    s=(W+k,W+k) if seam else (W,W); c=im(n,'Diffuse',box,size=s)**2.2; no=im(n,'nor_gl',box,size=s)*2-1; ao=im(n,'AO',box,'L',s) if os.path.exists(f'{T}{n}/AO.jpg') else np.ones(s[::-1]); d=im(n,'Displacement',box,'L',s)
    x=np.dstack([c.mean(2),no[...,0],no[...,1],ao,d]); x=tile(x,k) if seam else x
    if turn: x=np.rot90(x).copy(); x[...,1],x[...,2]=-x[...,2].copy(),x[...,1].copy()
    return x
def pack(x,relief=1.,contrast=1.,flat=.6,mean=.93,ao=1.):   # flat: how much of the broad stains goes away
    l=x[...,0]*(1-ao+ao*x[...,3]); l=l/l.mean(); l=l/(1-flat+flat*blur(l,40)); l=np.clip(l/l.mean(),.02,3)**contrast; l=np.clip(l/l.mean()*mean,.08,1.95)
    x=x.copy(); x[...,1]-=x[...,1].mean(); x[...,2]-=x[...,2].mean(); r=np.clip(.5+.5*relief*x[...,1],0,1); g=np.clip(.5+.5*relief*x[...,2],0,1); q=x[...,0]/max(blur(x[...,0],30).mean(),1e-3); w=(q-q.mean())/(q.std()+1e-6)*.13+(x[...,4]-x[...,4].mean())/(x[...,4].std()+1e-6)*.09+.5
    return np.dstack([r,g,l/2]),np.clip(w,0,1)
def planks():   # four boards side by side, each a real one
    out=[]; 
    for n,x0,x1,y0 in (('weathered_planks',178,270,0),('worn_planks',490,566,100),('weathered_planks',624,728,380),('worn_planks',352,436,300)):
        b=scan(n,(x0,y0,x1,y0+560),False); s=np.stack([np.asarray(Image.fromarray(b[...,i]).resize((64,W+36),Image.LANCZOS)) for i in range(5)],-1); s=tile(s,36,(0,)); u=np.abs(np.arange(64)+.5-32); gap=np.clip((32-u)/3.2,0,1); s[...,0]=s[...,0]/s[...,0].mean()*[.92,1.06,.98,1.1][len(out)]*(.32+.68*gap); s[...,4]=(s[...,4]-s[...,4].mean())/(s[...,4].std()+1e-6); out.append(s)
    return np.concatenate(out,1)
L=[('plank',*pack(planks(),1.15,.85,.25,.92)),
   ('bark',*pack(scan('pine_bark',(0,0,620,620)),1.1,.8,.6,.86)),
   ('stone',*pack(scan('medieval_wall_01',(100,60,700,660)),1.0,1.,.7,.95)),
   ('cloth',*pack(scan('rough_linen',(0,0,300,300)),.9,1.3,.8,.97)),
   ('straw',*pack(scan('reed_roof_04',(100,250,612,762)),1.1,1.15,.7,.95)),
   ('metal',*pack(scan('rusty_metal_03',(300,120,812,632)),.8,.55,.5,.92)),
   ('lime',*pack(scan('painted_plaster_wall',(80,80,760,760)),1.2,1.15,.35,.97))]
def twig(box):   # a real twig for everything leafy on walls, in pots and on cypresses: here the lower half is the outline
    a=Image.open(H+'/out/leaves.png'); n=Image.open(H+'/out/leaves_n.png'); k=n.size[0]/a.size[0]; c=np.asarray(a.crop(box).resize((W,W),Image.LANCZOS)).astype(np.float32)/255; m=np.asarray(n.crop([int(v*k) for v in box]).convert('RGB').resize((W,W),Image.LANCZOS)).astype(np.float32)/255
    l=(c[...,:3]**2.2).mean(2); o=c[...,3]; l=l/(l*o).sum()*o.sum(); x=np.dstack([.5+(m[...,0]-.5)*.8,.5+(m[...,1]-.5)*.8,np.clip(.35+.62*l,.2,1.9)/2]); fl=m[...,2]>.72; lm=np.median(l[(o>.5)&~fl]); x[...,2][fl]=np.clip(.35+.62*lm,.2,1.9)/2
    v=np.linspace(1,0,W)[:,None]; u=np.abs(np.linspace(-1,1,W))[None]; o=np.clip((o-.5)*1.6+.55,0,1)*np.clip((.3+v*2.2-u)*9,0,1)   # it grows out of one point
    e=np.ones_like(o); e[:3]=e[-3:]=0; e[:,:3]=e[:,-3:]=0
    return x,o*e
L.append(('sprig',*twig((120,596,330,850))))
img=np.zeros((2*W,W*len(L),3),np.float32)
for i,(n,c,a) in enumerate(L): img[:W,i*W:(i+1)*W]=c[::-1]; img[W:,i*W:(i+1)*W]=a[::-1,:,None]; print(n,c.mean((0,1)).round(2),c.std((0,1)).round(3),a.mean().round(2),a.std().round(3))
o=Image.fromarray((img*255+.5).astype(np.uint8)); o.save(H+'/out/skins.png'); f=H+'/../game/assets/gx_props_skins.webp'; o.save(f,quality=88,method=6); print(os.path.getsize(f))
