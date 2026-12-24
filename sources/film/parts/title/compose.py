# mixes the lights, grades, puts the soft dark halo behind and writes the eight webp files. compose.py [out folder] [quality]
import sys,os,io; T=os.path.dirname(os.path.abspath(__file__)); import numpy as np
from scipy import ndimage as nd
from PIL import Image
P=lambda n:np.load(f'{T}/work/r_{n}.npy')
WARM=np.array([1.,.72,.40]); SUN=np.array([1.,.84,.56]); VIO=np.array([.30,.33,1.55]); PALE=np.array([1.,.80,.52])
BASE=dict(sky=.05,key=8.5*WARM,top=1.2*VIO,front=2.4*PALE,sun=4.*SUN); LIT=dict(sky=.10,key=12.*WARM,top=.8*VIO,front=5.5*PALE,sun=17.*SUN)      # tuned on the final look of the film
PARTS=2; EX=1.8,1.8; GRADE=(1.17,1.33),(1.08,1.15)      # exposure; saturation and contrast of the base and of the lit set
SMALL=dict(front=7.,top=.3,key=1.35,sun=2.,sky=0.)      # the small line gets more of the calm light, so that it reads at phone size
def tone(c,expo,sat=1.08,con=1.22):
    """soft shoulder that keeps the gold warm: works on the brightest channel, then lets the hottest spots go to a pale yellow"""
    c=np.maximum(c*expo,0); m=c.max(-1,keepdims=True)+1e-6; t=1-np.exp(-m*1.12); t=np.clip((t-.012)/.975,0,1); t=t**con*(1-.12*(1-t)) if con!=1 else t; r=c/m; w=np.clip((m-1.1)/4.,0,1)**.8; r=r+(np.array([1.,.90,.66])-r)*w*.8; g=(r*[.3,.6,.1]).sum(-1,keepdims=True); r=np.clip(g+(r-g)*sat,0,1.2); o=np.clip(r*t,0,1); return np.where(o<=.0031308,o*12.92,1.055*o**(1/2.4)-.055)
LEFT={'key':'keyl','sun':'sunl'}; KL=dict(key=.36,sun=.36,front=.62,top=1.2)      # lamps of the set for wide windows (leftlight.py): the sun stands left below the title; they come out brighter and flatter, KL evens that out
def layer(lang,mix,expo,tag='',left=False):
    A=0; C=0; h,w=P('big_key'+tag).shape[:2]; y,x=np.mgrid[0:h,0:w]; near=(.80+.40*(1-x/w if left else x/w)+.16*(y/h-.6))[...,None].astype(np.float32)      # nearer to the sun (lower right) a little brighter
    for part in ('big','small_'+lang)[:PARTS]:
        c=0; al=None
        for l,k in mix.items():
            v=P(f'{part}_{LEFT.get(l,l) if left and part=="big" else l}{tag}');      # the small line lives on the frontal light, it needs no second set
            c=c+v[...,:3]*np.asarray(k)*(near if l in ('key','sun') else 1.)*(KL.get(l,1.) if left and part=='big' else 1.)*(SMALL.get(l,1.) if part!='big' else 1.); al=v[...,3]
        C=C*(1-al[...,None])+c; A=A+al*(1-A)
    col=C/np.maximum(A,1e-3)[...,None]; return tone(col,expo,*GRADE[mix is LIT]),np.clip(A,0,1)
def halo(A):
    s=A.shape[1]/1400; near=nd.gaussian_filter(A,7*s,mode='constant'); wide=nd.gaussian_filter(A,26*s,mode='constant'); h=1-(1-np.clip(near*1.15,0,1)*.50)*(1-np.clip(wide*1.5,0,1)*.42); H,W=A.shape; y,x=np.mgrid[0:H,0:W]; e=np.minimum(np.minimum(x,W-1-x),np.minimum(y,H-1-y))/(34*s); e=np.clip(e,0,1); return h*(e*e*(3-2*e))
def rgba(col,A,ha,c0=(.105,.045,.11)):
    al=A+ha*(1-A); o=(col*A[...,None]+np.array(c0)*(ha*(1-A))[...,None])/np.maximum(al,1e-4)[...,None]; return (np.clip(np.dstack([o,al]),0,1)*255+.5).astype(np.uint8)
def ease(im,A,ha):
    """makes the halo cheap to store without visible lines: steps of transparency follow the slope, coarse where it falls steeply beside the letters, full depth where it fades slowly into the sky"""
    g=nd.gaussian_filter(nd.gaussian_gradient_magnitude(ha*255,1.2),2.5); s=2.**np.round(np.log2(np.clip(2*g,1,16))); al=(A+ha*(1-A))*255; im=im.copy(); im[...,3]=np.where(A<.004,np.clip(np.round(al/s)*s,0,255),im[...,3]).astype(np.uint8); return im
def save(im,path,q,aq=100):
    Image.fromarray(im).save(path,'WEBP',quality=q,method=6,alpha_quality=aq,exact=False); return round(os.path.getsize(path)/1024,1)
if __name__=='__main__':
    out=sys.argv[1] if len(sys.argv)>1 else T; q=int(sys.argv[2]) if len(sys.argv)>2 else 80; tag=sys.argv[3] if len(sys.argv)>3 else ''
    for lang in ('en','es'):
        for left in (False,True):
            if left and not all(os.path.exists(f'{T}/work/r_{p}_{l}{tag}.npy') for p in ('big',) for l in LEFT.values()): continue
            n=f'{out}/title_{lang}'+('_w' if left else ''); c,A=layer(lang,BASE,EX[0],tag,left); print(os.path.basename(n),A.shape,save(ease(rgba(c,A,halo(A)),A,halo(A)),n+'.webp',q),'KB',end=' '); c,A=layer(lang,LIT,EX[1],tag,left); print('lit',save(rgba(c,A,0*A),n+'_lit.webp',q,80),'KB')
