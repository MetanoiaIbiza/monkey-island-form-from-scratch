# packs the raw clouds into the pictures of the game: red = light from the left, blue = light from the right (square roots), green = thickness
import numpy as np, sys, os
from PIL import Image, ImageFilter
A='./'      # raw clouds are read from the current folder, the pictures are written there too
def blur(a,s):
    k=np.arange(-int(3*s),int(3*s)+1); g=np.exp(-(k/s)**2/2); g/=g.sum(); a=np.apply_along_axis(lambda m: np.convolve(np.pad(m,(len(k)//2,),'wrap'),g,'valid'),1,a); return np.apply_along_axis(lambda m: np.convolve(np.pad(m,(len(k)//2,),'edge'),g,'valid'),0,a)
def spread(l,al):          # light values also outside of the cloud, so soft edges stay bright
    k=np.clip((al-.16)/.4,0,1); w=al**1.5+1e-4
    b=np.zeros_like(l); f=np.zeros_like(l)
    for s in (2,5,14): q=blur(w,s); v=blur(l*w,s)/np.maximum(q,1e-6); t=np.clip(q*6,0,1)*(1-f); b+=v*t; f+=t
    b+= (1-f)*l[al>.5].mean() if (al>.5).any() else 0; return l*k+b*(1-k)
def label(m):               # connected areas of a mask that closes around the horizon
    h,w=m.shape; lab=np.zeros(m.shape,int); n=0; size=[0]; edge=[True]
    for y0,x0 in zip(*np.nonzero(m)):
        if lab[y0,x0]: continue
        n+=1; lab[y0,x0]=n; todo=[(y0,x0)]; c=0; e=False
        while todo:
            y,x=todo.pop(); c+=1; e|=y in(0,h-1)
            for a,b in((y-1,x),(y+1,x),(y,(x-1)%w),(y,(x+1)%w)):
                if 0<=a<h and m[a,b] and not lab[a,b]: lab[a,b]=n; todo.append((a,b))
        size.append(c); edge.append(e)
    return lab,np.array(size),np.array(edge)
def closing(d,r):           # fills gaps narrower than 2 r
    h,w=d.shape; p=np.pad(d,((0,0),(3*r,3*r)),'wrap'); p=np.pad(p,((3*r,3*r),(0,0)),'edge'); im=Image.fromarray((p*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2*r+1)).filter(ImageFilter.MinFilter(2*r+1)); return np.asarray(im)[3*r:3*r+h,3*r:3*r+w]/255.
def tidy(d,crumbs,holes):   # no crumbs beside the clouds, no holes in them
    m=d>.05; lab,n,e=label(m); bad=(n<crumbs)[lab]&m; k=blur(bad.astype(float),1.2); d=d*np.clip(1-k*3,0,1)
    m=d>.12; lab,n,e=label(~m); h=((n<holes)&~e)[lab]&~m; w=np.clip(blur(h.astype(float),3.)*5,0,1); near=blur(d*m,5)/np.maximum(blur(m.astype(float),5),1e-3); print('crumbs',int(bad.sum()),'holes',int(h.sum()))
    e=np.maximum(d,np.maximum(near*.8,closing(d,4))*w); k=np.clip(blur((e-d>.03).astype(float),1.6)*3,0,1); return e*(1-k)+blur(e,1.6)*k      # soft filling: hard steps in green would scratch red and blue when the picture is compressed
def save(name,rgb,q=88):
    im=Image.fromarray((np.clip(rgb,0,1)*255+.5).astype(np.uint8)[::-1]); p=A+name; im.save(p,'WEBP',quality=q,method=6,use_sharp_yuv=True); b=np.asarray(Image.open(p).convert('RGB'))[::-1]/255.; e=b-np.clip(rgb,0,1); print(name,os.path.getsize(p)//1024,'KB   error rgb',np.sqrt((e**2).mean((0,1))).round(3),'max',np.abs(e).max((0,1)).round(2))
def pano(raw,name,crumbs,holes,q=88,gain=1.12,td=.30):
    o=np.load(raw)['out']; L,R,T,tau=[a.T for a in o]; al=1-np.exp(-tau); n=np.maximum(al,1e-3); l=spread(np.clip(L/n*gain,0,1),al); r=spread(np.clip(R/n*gain,0,1),al); d=1-np.exp(-td*tau)
    a=np.stack([np.sqrt(l),d,np.sqrt(r)],-1); b=np.stack([np.asarray(Image.fromarray(a[...,c].astype(np.float32)).resize((2040,128),Image.LANCZOS)) for c in range(3)],-1); old=b[...,1].copy(); b[...,1]=tidy(old,crumbs,holes)
    fill=np.clip(blur(np.clip((b[...,1]-old)*6,0,1),1.5)*1.6,0,1); solid=np.clip(old*3-.6,0,1)+1e-3
    for c in (0,2):
        b[...,c]=b[...,c]*(1-fill)+fill*blur(b[...,c]*solid,4)/blur(solid,4)     # filled holes take the light of their surroundings
    b=np.concatenate([b[:,-1:],b,b[:,:1]],1)
    save(name,np.concatenate([b[:,k*510:k*510+512] for k in range(4)],0),q)
if __name__=='__main__':
    w=sys.argv[1:] or ['tower','high','deck','torn']      # the fair weather heaps get their picture in fine.py
    if 'tower' in w: pano('tower_raw.npz','gx_sky_tower.webp',430,600)
    if 'high' in w: h=np.load('high_raw.npz'); save('gx_sky_high.webp',np.stack([np.sqrt(np.clip(h['l'],0,1)),h['a'],h['c']],-1),84)
    if 'deck' in w: h=np.load('deck_raw.npz'); save('gx_sky_deck.webp',np.stack([np.sqrt(np.clip(h['l'],0,1)),h['t'],h['s']],-1),84)
    if 'torn' in w: h=np.load('torn_raw.npz'); save('gx_sky_torn.webp',np.stack([np.sqrt(np.clip(h['l'],0,1)),h['d'],h['v']],-1),84)
