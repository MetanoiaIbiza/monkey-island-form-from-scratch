# tex_eyes.py : picture of the eyes 512 px, round, for both eyes (nose side left). pale grey-green iris with amber round the pupil, dark limbal ring, tired pinkish white, soft shadow of the upper lid by height, so it stays right when the eye turns to the side. no painted highlights, the game's sun and sky make them
import sys; sys.dont_write_bytecode=True; from paths import S,A; import numpy as np, cv2, math; from paths import A; import eyes
N=1024; RB=.01522; ai=math.asin(eyes.IRIS/RB); v,u=np.mgrid[0:N,0:N]; X=(u+.5)/N*2-1; Y=1-(v+.5)/N*2; q=np.hypot(X,Y); th=np.arctan2(Y,X); ang=np.where(q<.5,q/.5*ai,ai+(q-.5)/.5*(eyes.AMAX-ai)); r=ang/ai      # r: 1 = edge of the iris
sa=np.sin(ang); hx,hy=sa*np.cos(th),sa*np.sin(th)                               # place on the ball (parts of the radius): hx to the temple, hy up
ss=lambda a,b,x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); mix=lambda a,b,m: a+(np.asarray(b,'f4')/255-a)*np.clip(m,0,1)[...,None]
def ring(n,seed,sm):
    w=np.random.default_rng(seed).normal(0,1,n); f=np.fft.rfft(w); k=np.arange(len(f)); f*=np.exp(-(k/sm)**2); w=np.fft.irfft(f,n); w/=w.std(); return np.interp((th/(2*np.pi)%1)*n,np.arange(n+1),np.r_[w,w[0]])
rng=np.random.default_rng(12); im=np.ones((N,N,3),'f4')*np.array((196,184,172),'f4')/255
im=mix(im,(214,176,160),ss(.45,.80,np.abs(hx))*.70); im=mix(im,(206,134,120),ss(.62,.95,-hx)*.85); im=mix(im,(206,150,134),ss(.72,.98,hx)*.7)
ve=np.zeros((N,N),'f4'); vf=ve.copy()
for k in range(70):                                                              # fine vessels from the corners towards the iris
    a=(np.pi if rng.random()<.58 else 0)+rng.normal(0,.42); rr=rng.uniform(.80,.95); pts=[]
    for j in range(26): pts.append((rr*np.cos(a),rr*np.sin(a))); rr-=rng.uniform(.004,.020); a+=rng.normal(0,.035)
    p=np.array([((x+1)/2*N,(1-y)/2*N) for x,y in pts if math.hypot(x,y)>.60]); 
    if len(p)>2: cv2.polylines(ve if k%3 else vf,[(p*8).astype(np.int32)],False,float(rng.uniform(.3,.9)),1 if k%3 else 2,cv2.LINE_AA,3)
im=mix(im,(190,78,70),cv2.GaussianBlur(ve,(0,0),.9)*.42+cv2.GaussianBlur(vf,(0,0),1.3)*.34)
f1,f2,f3=ring(900,1,70),ring(900,2,170),ring(360,3,9); fib=.5*f1+.45*f2
ir=np.ones((N,N,3),'f4')*np.array((98,106,92),'f4')/255
ir=mix(ir,(126,133,114),ss(.98,.55,r)*(.55+.20*fib)); ir=mix(ir,(76,92,82),ss(.0,1.3,-fib+.35*f3)*ss(.36,.6,r)*.62); ir=mix(ir,(168,126,66),ss(.66,.36,r+.05*f1+.03*f3)*.78); ir=mix(ir,(168,172,146),ss(.7,2.0,fib)*ss(.42,.62,r)*ss(.94,.72,r)*.60); ir=mix(ir,(94,72,44),ss(.45,.33,r+.02*f1)*.55)
cr=ss(.05,.32,-hy+.35*0)*ss(.40,.62,r)*ss(.98,.80,r); ir=mix(ir,(160,164,136),cr*.26)                          # light that falls through the cornea gathers in the lower part
ir=mix(ir,(26,32,32),ss(.80,1.0,r+.010*f1)*.93); ir=mix(ir,(7,6,8),ss(.335,.295,r+.008*f1))
m=ss(1.055,.955,r)[...,None]; im=im*(1-m)+ir*m; im=mix(im,(84,78,76),ss(1.28,1.0,r)*(1-m[...,0])*.45)
lid=.15-.10*hx**2; sh=ss(-.15,.07,hy-lid); im*=1-sh[...,None]*np.array((.36,.41,.42),'f4'); sh=ss(-.03,.12,hy-lid); im*=1-sh[...,None]*np.array((.17,.18,.18),'f4')   # soft shadow of the upper lid and its lashes. never darker than half, because it comes into view when the eye looks down
lo=ss(-.30,-.44,hy+.05*hx**2); im=mix(im,(214,160,146),lo*.55)                     # wet pink light from the lower lid
sd=ss(.72,1.0,np.abs(hx)); im*=1-sd[...,None]*np.array((.30,.40,.42),'f4')
cv2.imwrite(A+'/tex/eyes.png',(cv2.resize(np.clip(im,0,1),(512,512),interpolation=cv2.INTER_AREA)[:,:,::-1]*255+.5).astype('u1')); print('eyes ok, iris angle',round(math.degrees(ai),1))
