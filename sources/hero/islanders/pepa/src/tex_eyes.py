# tex_eyes.py : picture of the eyeballs (tex/eyes.png, 2 x 512 px: right eye, left eye of the person), polar projection round the line of sight, radius in iris radii (eyes.fuv squeezes the back of the ball).
# bright chestnut eyes: amber ring round the pupil, dark limbal ring, soft shadow of the upper lid, white that turns pink towards the sides. no highlights are painted: the light of the game makes them, also when the eyes turn
import sys; sys.dont_write_bytecode=True
import numpy as np, cv2; from paths import A; from eyes import finv,fuv,KM
N=1024; v,u=np.mgrid[0:N,0:N]; X=(u+.5)/N*2-1; Y=1-(v+.5)/N*2; q=np.hypot(X,Y); r=finv(np.minimum(q,1)); X,Y=X/np.maximum(q,1e-6)*r,Y/np.maximum(q,1e-6)*r; th=np.arctan2(Y,X)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); mix=lambda a,b,m:a+(np.asarray(b,'f4')/255-a)*np.clip(m,0,1)[...,None]
def ring(n,seed,sm):      # periodic noise over the angle
    w=np.random.default_rng(seed).normal(0,1,n); f=np.fft.rfft(w); k=np.arange(len(f)); f*=np.exp(-(k/sm)**2); w=np.fft.irfft(f,n); w/=w.std(); return np.interp((th/(2*np.pi)%1)*n,np.arange(n+1),np.r_[w,w[0]])
def eye(inner,seed):
    rng=np.random.default_rng(seed); im=np.ones((N,N,3),'f4')*np.array((198,184,171),'f4')/255
    im=mix(im,(196,158,142),ss(1.5,2.6,r)*.55); im=mix(im,(186,122,106),ss(1.25,2.1,X*inner)*.50); im=mix(im,(182,126,110),ss(1.7,2.5,-X*inner)*.45); im=mix(im,(170,104,92),ss(2.3,3.3,r)*.6)
    ve=np.zeros((N,N),'f4')
    for k in range(54):      # fine vessels, from the sides inwards
        a=rng.choice([0,np.pi])+rng.normal(0,.5); rr=3.5; pts=[]
        for j in range(24): pts.append((rr*np.cos(a),rr*np.sin(a))); rr-=rng.uniform(.03,.085); a+=rng.normal(0,.035)
        p=np.array(pts); k_=np.hypot(*p.T)[:,None]; p=p/k_*fuv(k_); p=np.stack([(p[:,0]+1)/2*N,(1-p[:,1])/2*N],1); cv2.polylines(ve,[(p*8).astype(np.int32)],False,float(rng.uniform(.3,.9)),1,cv2.LINE_AA,3)
    im=mix(im,(178,78,66),cv2.GaussianBlur(ve,(0,0),.9)*.34)
    f1,f2,f3,f4=ring(720,seed+1,60),ring(1080,seed+2,170),ring(360,seed+3,9),ring(720,seed+4,34); fib=.5*f1+.45*f2+.3*f4
    iris=np.ones((N,N,3),'f4')*np.array((78,47,30),'f4')/255
    iris=mix(iris,(110,70,41),ss(.97,.50,r)*(.60+.18*fib)); iris=mix(iris,(148,102,58),ss(.66,.36,r+.05*f1+.03*f3)*.62); iris=mix(iris,(62,32,16),ss(.1,1.5,-fib+.3*f3)*ss(.30,.55,r)*.60); iris=mix(iris,(172,128,82),ss(.7,2.0,fib)*ss(.36,.55,r)*ss(.95,.72,r)*.50)
    iris=mix(iris,(128,82,49),np.exp(-((r-.43+.02*f1)/.045)**2)*.35)          # the frill round the pupil
    lo=np.clip(-Y,0,1)*ss(.95,.55,r); iris=mix(iris,(168,118,75),lo*.34)                    # light gathers at the side away from the sun
    iris=mix(iris,(30,16,10),ss(.72,1.0,r+.014*f1)*.86); iris=mix(iris,(9,7,7),ss(.340,.292,r+.008*f1))
    m=ss(1.045,.955,r); im=im*(1-m[...,None])+iris*m[...,None]; im=mix(im,(96,66,52),ss(1.42,1.0,r)*(1-m)*.42)      # soft rim of the iris in the white
    sh=ss(-.58,.40,Y-.58+.085*np.minimum(X**2,5)); sh=sh*(1-.55*ss(.85,1.75,Y)); im*=1-sh[...,None]*np.array((.40,.46,.49),'f4');          # the shadow of the lid is darkest where the lid edge lies at rest and fades above it: when she looks down the white stays white
    lo=ss(-.75,-1.5,Y+.05*X**2); im*=1-lo[...,None]*np.array((.10,.17,.20),'f4'); im*=1-ss(2.1,3.4,r)[...,None]*np.array((.22,.30,.33),'f4')
    return cv2.resize(np.clip(im,0,1),(512,512),interpolation=cv2.INTER_AREA)
cv2.imwrite(A+'/tex/eyes.png',(np.concatenate([eye(-1,5),eye(1,31)],1)[:,:,::-1]*255+.5).astype('u1'))
