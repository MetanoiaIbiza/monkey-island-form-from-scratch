# photograph of a whole sky (HDR, equal angles) -> picture of its clouds: grey = light on them, alpha = how much of them. The blue behind is taken out, sky.js paints its own
import sys,os,numpy as np; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from hdr import read
from PIL import Image
from scipy import ndimage as N
src,out,mode,W,turn=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]),float(sys.argv[5]); H=W//4; P=.72      # turn: degrees the photo is turned, P: row = (height/90)^P, more rows near the horizon
a=read(src); h=a.shape[0]//2; a=a[:h+40]; w=a.shape[1]; Y=a@np.array([.3,.55,.15],np.float32)
sy,sx=np.unravel_index(N.gaussian_filter(np.minimum(Y,1e5),3,mode='wrap')[:h].argmax(),(h,w)); print('sun at',sx/w*360,'height',90-sy/h*90,'median',np.median(Y[:h]))
rot=int(turn/360*w); a=np.roll(a,rot-sx,1); Y=np.roll(Y,rot-sx,1); sx=rot%w
el=(np.arange(h+40)+.5)/h*90; el=90-el
if mode=='broken':
    f=a[...,0]/np.maximum(a[...,2],1e-6); q=int(w/360*4)
    small=f[::8,::8]; n=small.shape[1]; lo=N.percentile_filter(np.concatenate([small[:,-40:],small,small[:,:40]],1),8,size=(9,61),mode='nearest')[:,40:40+n]; lo=N.gaussian_filter(lo,(5,20),mode=('nearest','wrap')); lo=N.zoom(lo,8,order=1)[:h+40,:w]; lo=np.pad(lo,((0,h+40-lo.shape[0]),(0,w-lo.shape[1])),'edge')
    K=float(sys.argv[6]) if len(sys.argv)>6 else .85; al=np.clip((f-lo*1.05)/np.maximum(K-lo*1.05,.12),0,1)
    skyY=N.gaussian_filter(np.where(al<.1,Y,0),25,mode=('nearest','wrap'))/np.maximum(N.gaussian_filter((al<.1).astype(np.float32),25,mode=('nearest','wrap')),1e-3)
    C=np.where(al>.04,(Y-(1-al)*skyY)/np.maximum(al,.04),0); C=np.maximum(C,0)
else: al=np.ones_like(Y); C=Y
# the light of the clouds grows towards the sun: divide by its wide average, so every part of the sky has the same range
wt=al*al+1e-4; loc=N.gaussian_filter(C[::4,::4]*wt[::4,::4],(30,90),mode=('nearest','wrap'))/N.gaussian_filter(wt[::4,::4],(30,90),mode=('nearest','wrap')); loc=N.zoom(loc,4,order=1); loc=np.pad(loc,((0,max(0,h+40-loc.shape[0])),(0,max(0,w-loc.shape[1]))),'edge')[:h+40,:w]
L=C/loc; m=al>.5; p=np.percentile(L[m],[2,20,50,80,98]); print('light',p,'cover',m.mean())
L=np.clip((L-p[0]*.8)/(p[4]-p[0]*.8),0,1)
if mode=='broken':
    # the thin rim of a cloud takes the light of the cloud behind it, otherwise it is drawn with a dark line
    wt=np.where(al>.7,al,0)+1e-5; near=N.gaussian_filter(L*wt,6,mode=('nearest','wrap'))/N.gaussian_filter(wt,6,mode=('nearest','wrap')); t=np.clip((al-.35)/.5,0,1); L=near*(1-t)+L*t; L=.16+.84*L**.9; al=np.clip((al-.06)/.94,0,1)
# around the sun of the photo everything is burnt out: take the part of the sky on the other side
dx=(np.arange(w)-sx+w/2)%w-w/2; ang=np.hypot(dx/w*360*np.cos(np.radians(el))[:,None],el[:,None]-(90-sy/h*90)); k=np.clip((62-ang)/22,0,1); k=k*k*(3-2*k)*(mode=='broken')
idx=(np.arange(w)+w//2+w//9)%w; al2,L2=al[:,idx],L[:,idx]; L=np.where(k>0,(L*al*(1-k)+L2*al2*k)/np.maximum(al*(1-k)+al2*k,1e-4),L); al=al*(1-k)+al2*k
# rows: 0 = zenith .. H = horizon
v=1-(np.arange(H)+.5)/H; row=(90-90*v**(1/P))/90*h-.5; sc=w/W; yy,xx=np.meshgrid(row,(np.arange(W)+.5)*sc-.5,indexing='ij')
s=max(0,.5*sc-.5); S=lambda z:N.map_coordinates(N.gaussian_filter(z.astype(np.float32),s,mode=('nearest','wrap')) if s else z.astype(np.float32),[yy,xx],order=1,mode='grid-wrap')
G,A=S(L*al)/np.maximum(S(al),1e-3),S(al); G=np.clip(G,0,1); far=np.exp(-((A-0)/.03)); 
im=np.dstack([np.round(G*255)]*3+[np.round(A*255)]).astype(np.uint8)
im=Image.fromarray(im) if mode=='broken' else Image.fromarray(im[...,0]); im.save(out,quality=int(os.environ.get('QU',95)),alpha_quality=int(os.environ.get('QA',95)),method=6); print(out,os.path.getsize(out),im.size)
