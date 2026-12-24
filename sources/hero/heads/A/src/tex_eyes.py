# tex_eyes.py : eye texture 2 x 512 px (right eye, left eye of the figure), polar projection around the gaze axis (iris radius = 1 unit, texture half width = 3.55 units)
import sys; sys.dont_write_bytecode=True; from paths import S,A
import numpy as np, cv2; from paths import A
N=1024; K=3.30; rng=np.random.default_rng(5); v,u=np.mgrid[0:N,0:N]; X=(u+.5)/N*2*K-K; Y=K-(v+.5)/N*2*K; r=np.hypot(X,Y); th=np.arctan2(Y,X)
ss=lambda a,b,x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); mix=lambda a,b,m: a+(np.asarray(b,'f4')/255-a)*np.clip(m,0,1)[...,None]
def ring(n,seed,sm):   # periodic noise over the angle
    w=np.random.default_rng(seed).normal(0,1,n); f=np.fft.rfft(w); k=np.arange(len(f)); f*=np.exp(-(k/sm)**2); w=np.fft.irfft(f,n); w/=w.std(); return np.interp((th/(2*np.pi)%1)*n,np.arange(n+1),np.r_[w,w[0]])
def eye(inner):
    rng=np.random.default_rng(5)
    im=np.ones((N,N,3),'f4')*np.array((146,127,118),'f4')/255
    im=mix(im,(176,132,118),ss(1.5,2.7,r)*.70); im=mix(im,(168,100,88),ss(1.05,1.75,X*inner)*.80); im=mix(im,(150,74,64),ss(1.5,2.0,X*inner)*.8); im=mix(im,(158,104,92),ss(1.8,2.4,-X*inner)*.65)
    ve=np.zeros((N,N),'f4')
    for k in range(46):         # fine vessels from the corners
        a=rng.choice([0,np.pi])+rng.normal(0,.5); rr=3.2; pts=[]; 
        for j in range(22): pts.append((rr*np.cos(a),rr*np.sin(a))); rr-=rng.uniform(.03,.09); a+=rng.normal(0,.035)
        p=np.array([((x+K)/(2*K)*N,(K-y)/(2*K)*N) for x,y in pts]); cv2.polylines(ve,[(p*8).astype(np.int32)],False,float(rng.uniform(.3,.8)),1,cv2.LINE_AA,3)
    im=mix(im,(186,88,78),cv2.GaussianBlur(ve,(0,0),.8)*.42)
    f1,f2,f3=ring(720,1,60),ring(720,2,150),ring(360,3,9); fib=.5*f1+.4*f2
    iris=np.ones((N,N,3),'f4')*np.array((85,82,68),'f4')/255
    iris=mix(iris,(101,97,80),ss(.95,.55,r)*(.50+.18*fib)); iris=mix(iris,(80,79,67),ss(.0,1.3,-fib+.35*f3)*ss(.32,.6,r)*.52); iris=mix(iris,(110,90,64),ss(.58,.34,r+.045*f1)*.45); iris=mix(iris,(113,109,91),ss(.8,2.1,fib)*ss(.42,.62,r)*ss(.92,.72,r)*.55)
    iris=mix(iris,(40,41,35),ss(.74,1.0,r+.012*f1)*.82); iris=mix(iris,(10,9,10),ss(.268,.232,r+.006*f1))
    m=ss(1.035,.965,r); im=im*(1-m[...,None])+iris*m[...,None]
    im=mix(im,(92,72,66),ss(1.35,1.0,r)*(1-m)*.42)                     # soft edge of the iris in the white
    lid=.38-.12*X**2; sh=ss(-.62,.10,Y-lid); im*=1-sh[...,None]*np.array((.70,.76,.78),'f4')      # soft shadow under the upper lid
    lo=ss(.30,-.1,Y+.92-.035*X**2); im*=1-lo[...,None]*np.array((.16,.22,.24),'f4')
    g=np.exp(-(((X+.27)/.155)**2+((Y-.16)/.13)**2)**1.7); im=mix(im,(252,252,250),g*.88); g=np.exp(-(((X-.33)/.22)**2+((Y+.50)/.10)**2)**1.2); im=mix(im,(214,222,206),g*.22)
    return cv2.resize(np.clip(im,0,1),(512,512),interpolation=cv2.INTER_AREA)
cv2.imwrite(A+'/tex/eyes.png',(np.concatenate([eye(-1),eye(1)],1)[:,:,::-1]*255+.5).astype('u1'))     # tiles: right eye, left eye of the figure
