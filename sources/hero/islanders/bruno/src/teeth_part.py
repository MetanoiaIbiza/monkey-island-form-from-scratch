# teeth_part.py : inside of the mouth (mouth.py) as part "teeth" with its face shapes, normal and light, and its picture tex/teeth.png (256)
from facelib import *; import mouth
from tbase import *; from scipy.ndimage import gaussian_filter
def picture(R=256,S_=3):
    n=R*S_; yy,xx=np.mgrid[0:n,0:n]; u=(xx+.5)/n; v=1-(yy+.5)/n; rng=np.random.default_rng(3); no=lambda s: (lambda a:a/a.std())(gaussian_filter(rng.standard_normal((n,n)),s)); ss=sstep; c=np.zeros((n,n,3)); mix=lambda c,to,m:c+(np.array(to,float)/255-c)*np.clip(m,0,1)[...,None]; big,fine=no(14),no(1.5)
    # teeth: v 0 (cutting edge) .. .58 (neck)
    m=(u<.5)&(v<.605); a=np.clip((u-.04)/.42*2-1,-1,1); h=np.clip((v-.03)/.55,0,1); t=np.ones((n,n,3))*np.array([204,188,156])/255; t=mix(t,(186,186,178),.45*ss(.22,.0,h)); t=mix(t,(172,140,98),.80*ss(.45,1.,h)); t=mix(t,(128,92,60),.80*ss(.72,1.0,np.abs(a))*(.55+.45*h)); t=mix(t,(120,70,52),.8*ss(.90,1.,h)); t*=(1+.02*big+.012*fine)[...,None]; t*=.82*(1-.35*ss(.86,1.,np.abs(a)))[...,None]; c[m]=t[m]          # a mouth is dark: brighter teeth look like porcelain in the sun
    # gums
    m=(u>=.5)&(v<.5); h=np.clip((v-.05)/.40,0,1); t=np.ones((n,n,3))*np.array([176,96,88])/255; t=mix(t,(196,124,112),.5*ss(.35,.05,h)); t=mix(t,(96,36,34),.85*ss(.35,1.,h)); t*=(1+.05*big+.02*fine)[...,None]; c[m]=t[m]
    # tongue
    m=(u<.5)&(v>=.605); a=np.clip((u-.04)/.42*2-1,-1,1); h=np.clip((v-.63)/.34,0,1); t=np.ones((n,n,3))*np.array([152,76,70])/255; t=mix(t,(158,90,82),.45*ss(.7,.1,np.abs(a))*ss(.0,.15,h)*ss(.45,.15,h)); t=mix(t,(120,48,46),.6*np.exp(-(a/.07)**2)*ss(.1,.3,h)); t=mix(t,(40,13,12),.92*ss(.20,.95,h)); t*=(1-.45*ss(.55,1.,np.abs(a)))[...,None]*(1+.05*fine+.05*big)[...,None]; c[m]=t[m]
    # bag: lips -> throat
    m=(u>=.5)&(v>=.5); h=np.clip((v-.55)/.42,0,1); t=np.ones((n,n,3))*np.array([150,66,60])/255; t=mix(t,(128,54,50),ss(.0,.40,h)); t=mix(t,(84,33,31),ss(.45,.86,h)); t=mix(t,(34,12,12),ss(.84,1.,h)); t*=(1+.06*big)[...,None]; c[m]=t[m]          # a warm palate: a black one makes a hole of every laugh
    im=np.clip(c,0,1).reshape(R,S_,R,S_,3).mean((1,3)); Image.fromarray((im*255+.5).astype('u1')).save(A+'/tex/teeth.png')
B=load(); hd=B.bi['head']
for low,name in ((False,'teeth'),(True,'teeth_m')):
    P=mouth.build(low); W=np.zeros((len(P['V']),len(B.bones))); W[:,hd]=1; save_part(name,P['V'],P['T'],P['UV'][P['T']],P['N'][P['T']],W,material='bruno_teeth',tex='teeth.png',rough=.30); np.savez_compressed(A+f'/wip/morph_{name}.npz',names=np.array(mouth.NAMES),D=P['D'].astype('f4')); g=P['G'][P['T'][:,0]]; print(name,{k:int((g==i).sum()) for i,k in enumerate(('upper row','lower row and tongue','bag'))})
h=Head(); import shapes; M=shapes.Lips(h); w=B.W[M.L]; print('weight of the head bone at the lip border',w[:,hd].min().round(3)); picture()
