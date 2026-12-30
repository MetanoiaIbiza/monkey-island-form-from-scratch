# eyes_part.py : two full eyeballs (clean spheres, open only far at the back) with their picture. polar picture around the gaze: the iris gets the most room -> wip/part_eyes.npz, tex/eyes.png
# the game turns each ball round its centre: nothing that must stay (light spots, shadow of the lid) depends on the side, the shadow only gets stronger upwards
from tbase import *; from eyeset import eyes_of
IR=5.95e-3; TH=np.array([0,8.,15.5,20.2,23.5,29,39,54,74,96,116]); RH=np.array([0,.20,.385,.50,.565,.64,.73,.82,.90,.96,1.0])       # angle from the gaze (degrees) -> radius in the picture
def ball(c,r,g,seg):
    g=nrm(np.array(g,float)); right=nrm(np.cross([0,0,1.],g)); up=np.cross(g,right); V=[c+g*r]; N=[g]; U=[(.5,.5)]
    for th,rh in zip(TH[1:],RH[1:]):
        for s in range(seg): t=2*np.pi*s/seg; a=math.radians(th); d=math.cos(a)*g+math.sin(a)*(math.cos(t)*right+math.sin(t)*up); V.append(c+d*r); N.append(d); U.append((.5-.496*rh*math.cos(t),.5+.496*rh*math.sin(t)))
    F=[(0,1+(s+1)%seg,1+s) for s in range(seg)]
    for j in range(len(TH)-2):
        a=1+j*seg; b=a+seg
        for s in range(seg): q=(s+1)%seg; F+=[(a+s,a+q,b+q),(a+s,b+q,b+s)]
    V,N,U,F=map(np.array,(V,N,U,F)); k=(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])*N[F[:,0]]).sum(1)<0; F[k]=F[k][:,::-1]; return V,F,U,N
def picture(n=1024,out=256):
    ri=math.degrees(math.asin(IR/.0166)); mix=lambda a,b,m:a+(np.asarray(b,'f4')/255-a)*np.clip(m,0,1)[...,None]; ss=sstep; tiles=[]
    v,u=np.mgrid[0:n,0:n]; x=((u+.5)/n-.5)/.496*-1; y=-((v+.5)/n-.5)/.496; rh=np.hypot(x,y); an=np.arctan2(y,x); th=np.interp(rh,RH,TH); q=th/ri; el=np.degrees(np.arcsin(np.clip(np.sin(np.radians(th))*np.sin(an),-1,1))); az=np.degrees(np.arctan2(np.sin(np.radians(th))*np.cos(an),np.cos(np.radians(th))))      # az: + towards his left
    def ring(m,seed,sm): w=np.random.default_rng(seed).normal(0,1,m); f=np.fft.rfft(w); k=np.arange(len(f)); f*=np.exp(-(k/sm)**2); w=np.fft.irfft(f,m); w/=w.std(); return np.interp((an/(2*np.pi)%1)*m,np.arange(m+1),np.r_[w,w[0]])
    for side,inner in ((0,1),(1,-1)):                                       # right eye, left eye; inner: direction of the nose in az
        rng=np.random.default_rng(5+side); im=np.ones((n,n,3),'f4')*np.array((206,194,182),'f4')/255
        im=mix(im,(196,168,150),ss(24,44,th)*.55); im=mix(im,(196,128,112),ss(26,56,az*inner)*.62); im=mix(im,(190,136,120),ss(26,50,-az*inner)*.45); im=mix(im,(150,78,70),ss(62,95,th)*.8); im=mix(im,(206,186,150),np.exp(-(((np.abs(az)-33)/7)**2+(el/6)**2))*.40)
        ve=Image.new('L',(n,n),0); from PIL import ImageDraw; dr=ImageDraw.Draw(ve)
        for k in range(60):                                                 # fine vessels from the corners towards the iris
            a=rng.choice([0,np.pi])+rng.normal(0,.55); r_=1.0; pts=[]
            for j in range(30): pts.append(((.5-.496*r_*math.cos(a))*n,(.5-.496*r_*math.sin(a))*n)); r_-=rng.uniform(.008,.022); a+=rng.normal(0,.035)
            pts=pts[:int(rng.uniform(16,30))]; dr.line(pts,fill=int(rng.uniform(90,220)),width=int(rng.integers(1,4)),joint='curve')
        from PIL import ImageFilter; vv=np.asarray(ve.filter(ImageFilter.GaussianBlur(1.1)),'f4')/255; im=mix(im,(176,66,58),vv*ss(ri*1.05,ri*1.9,th)*.60)
        f1,f2,f3=ring(720,1+side*7,60),ring(720,2+side*7,170),ring(360,3+side*7,8); fib=.5*f1+.45*f2
        ir=np.ones((n,n,3),'f4')*np.array((86,124,146),'f4')/255
        ir=mix(ir,(136,176,194),ss(.98,.50,q)*(.55+.22*fib)); ir=mix(ir,(52,84,108),ss(.0,1.3,-fib+.4*f3)*ss(.34,.62,q)*.55); ir=mix(ir,(168,146,96),ss(.56,.36,q+.05*f1)*.62); ir=mix(ir,(190,214,222),ss(.8,2.1,fib)*ss(.42,.60,q)*ss(.90,.72,q)*.60)
        ir=mix(ir,(20,32,44),ss(.70,.96,q+.012*f1)*.90); ir=mix(ir,(6,6,8),ss(.445,.405,q+.007*f1))       # dark ring, pupil
        ir*=.84*(1+.06*ss(4,-15,el)*ss(.45,.58,q)*(1-ss(.80,.95,q)))[...,None]          # light gathers in the lower half of the iris
        m=ss(1.045,.955,q); im=mix(im,(120,116,118),ss(1.30,1.0,q)*(1-m)*.42); im=im*(1-m[...,None])+ir*m[...,None]
        sh=ss(-5.5,14.,el)*(1-.62*ss(17,34,el)); im*=1-sh[...,None]*np.array((.56,.61,.63),'f4')          # shadow of the upper lid; it fades out further up, otherwise a look down would show a black eye
        lo=ss(-13,-27,el); im*=1-lo[...,None]*np.array((.22,.30,.32),'f4')
        tiles.append(np.asarray(Image.fromarray((np.clip(im,0,1)*255+.5).astype('u1')).resize((out,out),Image.LANCZOS)))
    Image.fromarray(np.concatenate(tiles,1)).save(A+'/tex/eyes.png')
if __name__=='__main__':
    z=np.load(A+'/wip/base.npz'); B=load(); picture(); seg=int(dict(a.split('=') for a in sys.argv[1:]).get('seg',16)); V,T,U,N=[],[],[],[]; o=0
    for s,(c,r,g) in eyes_of(z).items(): v,f,u,n=ball(c,r,(g[0]*.6,-1,-.012),seg); u=u*[.5,1]+[.5*(s=='l'),0]; V.append(v); T.append(f+o); U.append(u[f]); N.append(n[f]); o+=len(v)
    V=np.concatenate(V); W=np.zeros((len(V),len(B.bones))); W[:,B.bi['head']]=1; save_part('eyes',V,np.concatenate(T),np.concatenate(U),np.concatenate(N),W,material='tomeu_eyes',tex='eyes.png',rough=.16)
