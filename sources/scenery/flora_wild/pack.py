# python3 pack.py <folder for the pictures>: the plants of out/ become gx_flora_wild.webp (colour and outline), its half size for phones (_m), and gx_flora_wild_r.webp (slope of the leaves, leaf or flower)
# How a plant becomes a card (shade between the leaves, colours that run on under the outline) is the same as for the scanned ones: ../flora_photo/pack.py
import sys, os, numpy as np
from PIL import Image
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(H,'../flora_photo')); import pack
pack.D=os.path.join(H,'out'); S=1024
# name, x, y, width, height of its cell. gfx/wood.js knows the same list
CELLS=[('bough',0,0,512,512),('cane',512,0,256,512),('asphodel',768,0,128,512),('fennel',896,0,128,512),('oleander',0,512,256,512),('lavender',256,512,256,256),('thistle',256,768,256,256),('fern',512,512,256,256),('ivy',512,768,256,256),('cistus',768,512,256,256),('litter',768,768,256,256)]
col=np.zeros((S,S,3),np.float32); nor=np.zeros((S,S,3),np.float32); al=np.zeros((S,S),np.float32)
for n,x,y,w,h in CELLS:
    c,no,l,a=pack.cell(n,w,h,m=5,dark={'bough':.4,'litter':.55,'ivy':.38}.get(n,.45),crop=n not in('ivy','litter')); a=np.clip(a*1.3,0,1); v=no*2-1; b=np.clip(l[...,0]*.5+l[...,2]*.9,0,1); s=(slice(y,y+h),slice(x,x+w))
    col[s]=pack.fill(c,a); nor[s]=pack.fill(np.dstack([v[...,0]*.5+.5,v[...,1]*.5+.5,b]),a); al[s]=a
# the bark of the pines lies above the bough, along the trunk = from left to right. It is the scan that is already in the picture of the other plants (its half of a cell), turned by a quarter
G=os.path.join(H,'../../../game/assets/'); q=lambda f,k: np.asarray(Image.open(G+f).convert('RGB').crop([round(v*k) for v in (1542,524,1784,1012)]).resize((160,512),Image.LANCZOS),np.float32)/255
b=np.rot90(q('gx_flora_cards.webp',1))**2.2; t=np.rot90(q('gx_flora_relief.webp',.5)); s=(slice(0,160),slice(0,512)); col[s]=b; al[s]=1; nor[s]=np.dstack([1-t[...,1],t[...,0],t[...,2]*0])
c=Image.fromarray((np.dstack([np.clip(col,0,1)**(1/2.2),al])*255+.5).astype(np.uint8),'RGBA'); n=Image.fromarray((np.clip(nor,0,1)*255+.5).astype(np.uint8)); O=sys.argv[1]+'/'
c.save(O+'gx_flora_wild.webp',quality=84,alpha_quality=85,method=6,exact=True); n.resize((512,512),Image.LANCZOS).save(O+'gx_flora_wild_r.webp',quality=82,method=6)
Image.merge('RGBA',[x.resize((512,512),Image.LANCZOS) for x in c.split()]).save(O+'gx_flora_wild_m.webp',quality=82,alpha_quality=85,method=6,exact=True)
for f in ('gx_flora_wild','gx_flora_wild_m','gx_flora_wild_r'): print(f,os.path.getsize(O+f+'.webp'))
if len(sys.argv)>2: b=Image.new('RGBA',c.size,(150,155,160,255)); b.alpha_composite(c); b.convert('RGB').save(sys.argv[2],quality=90)
