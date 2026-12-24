# sculpts Es Vedra: outline of the game, ridges -> rain, falling stones -> beds and cliffs -> volume with blocks and overhang -> mesh.  ../fit/venv/bin/python -I parts/rock/sculpt.py [voxel in metres, 1 as in the film; 1.6 is quicker]   writes work/mesh.npz, then bake.py makes vedra.npz and outline.npy out of it. With -b no bake
import sys; sys.path.insert(0,'/tmp/vedra/film/parts/rock'); from tools import *
KX,KZ=2.725,382/157.; c=1.5; X0,Y0=-366.,-330.; NX,NY=489,391; xs=X0+c*np.arange(NX); ys=Y0+c*np.arange(NY); XX,YY=np.meshgrid(xs,ys)
G=game(); gx,gh=ridge(G[0]); _l=np.interp(gx,G[0]['line'][:,0],G[0]['line'][:,1]); gh=_l+(gh-_l)*.40; gh=gh-sum(a*np.exp(-((gx-m)/s)**2) for m,s,a in ((-21,4.5,5),(-28,2.2,5),(6.5,3.,5),(24.5,3.8,6),(-64,4,3),(53,4,4)))+sum(a*np.exp(-((gx-m)/s)**2) for m,s,a in ((-37,5.,8),(12,5,2),(38,5,6),(-52,4,4))); gh=np.maximum(gh,0); gx=gx*KX; gh=gh*KZ      # the game's outline, its saddles a little deeper, its shoulders broader
def smooth(a,s):
    r=int(3*s+1); k=np.exp(-.5*(np.arange(-r,r+1)/s)**2); k/=k.sum()
    for q in ((0,1) if a.ndim==2 else (0,)): a=np.apply_along_axis(lambda v:np.convolve(np.pad(v,r,'edge'),k,'valid'),q,a)
    return a
P=Par(a=.33,b=.10,thick=39.,fault=24.,k=1.,s=30,amp=1.,cave=(C.c_float*6)(33.,-172.,27.,8.5,6.,42.),notch=1.6)
vc=lambda u:np.interp(u,[-310,-250,-190,-130,-60,-8,40,90,150,210,310],[20,-18,-36,-12,14,0,18,34,12,-14,10])      # the crest wanders to and fro
ZK=np.array([-60,0,40,85,140,215,400.]); SL=np.array([1.0,.92,1.15,1.9,3.1,3.7]); FK=np.r_[0,np.cumsum(np.diff(ZK)/SL)]; fi=lambda z:np.interp(z,ZK,FK); zi=lambda p:np.interp(p,FK,ZK)      # the higher, the steeper: slope as a function of height
def crest():
    u=np.arange(-306,306.1,2.5); z=np.interp(u,gx,gh); return np.stack([u,vc(u),fi(z)],1)
ARMS=[ # x, y (minus = towards us), z ; the first one is the great ridge between light and shade
 [(-4,-2,372),(10,-40,322),(30,-84,246),(44,-124,170),(66,-172,96),(84,-218,38),(94,-250,0)],
 [(-57,8,312),(-55,-40,262),(-74,-92,196),(-70,-142,122),(-92,-192,54),(-108,-232,0)],
 [(-128,-12,250),(-150,-50,208),(-176,-94,146),(-172,-140,82),(-186,-178,30),(-190,-202,0)],
 [(71,26,290),(104,-10,232),(130,-48,160),(140,-92,92),(160,-134,36),(166,-164,0)],
 [(126,28,250),(168,2,190),(196,-34,118),(212,-70,56),(230,-96,0)],
 [(-218,-26,86),(-236,-58,46),(-250,-92,0)],
 [(212,-14,100),(240,-34,46),(256,-56,0)],
 [(-92,2,268),(-110,-30,210),(-124,-70,140),(-138,-104,84),(-140,-140,32),(-148,-164,0)],
 [(18,4,336),(56,-22,262),(82,-60,176),(92,-104,104),(112,-150,46),(116,-186,0)],
 [(-30,-86,158),(-28,-116,126),(-10,-150,84),(6,-196,36),(4,-224,0)],
]
CUTS=[ # deep clefts that run down aslant: x, y, depth, width
 [(-34,-6,14),(-38,-50,40),(-44,-96,50),(-40,-150,44),(-46,-200,26),(-58,-240,8)],
 [(40,0,14),(62,-34,52),(104,-62,54),(118,-112,46),(138,-164,24),(142,-196,8)],
 [(-112,-18,12),(-126,-52,40),(-148,-96,48),(-150,-150,36),(-158,-200,12)],
 [(-80,-8,10),(-86,-46,34),(-104,-90,44),(-104,-140,38),(-124,-190,14)],
 [(-196,-46,8),(-212,-86,26),(-222,-124,12)],
 [(150,4,12),(176,-40,40),(187,-84,36),(198,-118,12)],
 [(204,4,8),(221,-32,24),(231,-66,14)],
 [(74,-70,8),(82,-104,26),(92,-150,28),(100,-196,20),(104,-236,6)],
 [(8,-30,8),(16,-90,20),(26,-140,30),(36,-190,26),(44,-240,10)],
]
def arm(p,seed,n=40):
    r=np.random.default_rng(seed); p=np.array(p,float); t=np.r_[0,np.cumsum(np.hypot(*np.diff(p[:,:2],axis=0).T))]; q=np.linspace(0,t[-1],n); a=np.stack([np.interp(q,t,p[:,k]) for k in range(3)],1); a[:,0]=smooth(a[:,0],1.5); a[:,1]=smooth(a[:,1],1.5); f_=q/t[-1]; e=np.sin(f_*math.pi)**.5
    stp=q/r.uniform(30,44)+r.uniform(); fr=stp-np.floor(stp); dz=-np.gradient(a[:,2],q)*36; a[:,2]+=(fr-np.clip((fr-.6)/.4,0,1))*dz*.85*e+noise(q/24,seed*3.3,0,3,5)*30*e; return a      # goes down in steps, with teeth
def spurs(A,seed):      # smaller ribs that leave a ridge to both sides
    r=np.random.default_rng(seed+100); out=[]; n=len(A); T=np.arange(.12,.88,.12)
    for k,t in enumerate(T+r.uniform(-.045,.045,len(T))):
        if r.uniform()<.2: continue
        i_=int(t*n); d=A[min(i_+2,n-1),:2]-A[max(i_-2,0),:2]; d/=np.hypot(*d)+1e-6; s=1 if (k+seed)%2 else -1; an=s*math.radians(r.uniform(35,75)); l=r.uniform(.35,.95)*min(105,A[i_,2]*.6+14); m=12; q=np.linspace(0,1,m); an=an*(1-.5*q); e=np.stack([d[0]*np.cos(an)-d[1]*np.sin(an),d[0]*np.sin(an)+d[1]*np.cos(an)],1); b=A[i_,:2]+np.cumsum(e,0)*l/m; z=A[i_,2]-3-q*l*r.uniform(1.1,1.9)-noise(q*3,k+seed*7.7,2,2,6)*24*q; out.append(np.concatenate([b,z[:,None]],1))
    return out
six=lambda a:np.concatenate([np.stack([a[:,0],a[:,1],fi(a[:,2])],1),np.ones((len(a),2)),np.full((len(a),1),50.)],1)
def warp(): 
    near=sstep(6,40,np.abs(YY-vc(XX))); return XX+near*(24*noise(XX/105,YY/105,1,2,41)+9*noise(XX/34,YY/34,1,2,42)),YY+near*(24*noise(XX/105,YY/105,5,2,43)+9*noise(XX/34,YY/34,5,2,44))
def crestform(): c_=crest(); return np.concatenate([c_,np.ones((len(c_),2)),np.full((len(c_),1),50.)],1)
def form():
    A=[arm(a,k) for k,a in enumerate(ARMS)]; R=[crestform()]+[six(a) for a in A]
    for k,a in enumerate(A): R+=[six(s) for s in spurs(a,k)]
    wx,wy=warp(); H,w=ridges(np.full((NY,NX),0.,np.float32),R,wx,wy); H=H+sstep(0,30,np.abs(YY-vc(XX)))*sstep(20,60,H)*(13*noise(XX/75,YY/75,0,3,3)); H=zi(H)
    for p in CUTS:
        p=np.array(p,float); q=np.linspace(0,len(p)-1,40); a=np.stack([np.interp(q,np.arange(len(p)),p[:,k]) for k in range(3)],1); d2=np.full(H.shape,1e9); dp=np.zeros(H.shape)
        for x,y,z in a: e=np.hypot(wx-x,wy-y); m=e<d2; d2[m]=e[m]; dp[m]=z
        H=H-dp*np.maximum(1-d2/(dp*.62+4),0)**.8*sstep(0,14,H)
    return H,w
def limit():      # height at which a place would rise above the outline
    c_=crest(); W=world(np.stack([c_[:,0],c_[:,1],np.interp(c_[:,0],gx,gh)],1)); az,el=azel(W); G_=world(np.stack([XX.ravel(),YY.ravel(),0*XX.ravel()],1)); a,_=azel(G_); r=np.hypot(G_[:,0]-CAM[0],G_[:,1]-CAM[1]); return (np.tan(np.radians(np.interp(a,az,el,left=-.6,right=-.6)))*r+CAM[2]).reshape(XX.shape)
def fans(H):      # fallen stone fills the hollows of the clefts in the lower half
    B=smooth(H,8.5)-4-7*np.abs(noise(XX/48,YY/48,0,3,31)); lo=sstep(165,95,H+30*noise(XX/60,YY/60,1,2,33))*sstep(1,12,H)*sstep(20,50,np.abs(YY-vc(XX))); hol=np.maximum(B-H,0)*lo; H2=H+hol*.9+.0*XX; m=smooth(sstep(.8,3.5,hol),1.); return H2,m
def sculpt(log=True):
    T=time.time(); H,w=form(); far=sstep(0,30,np.abs(YY-vc(XX))); print('form',round(time.time()-T,1))
    d=beds(XX,YY,H,P); f_,rb=bednum(d,P.thick,P.s); K=np.clip(.3+.9*rb+.9*noise(XX/60,YY/60,H/60,3,9),.05,1.3)*(.2+.8*far)
    H,s1=rain(H,K,c,90000,90,.18,3.4,.40,.25,.012,3,1); H,s2=slide(H,3.1,c,14); tal=np.where(H<150,np.clip(.80+1.2*noise(XX/70,YY/70,8,2,14),.70,3.),3.); H,s5=slide(H,tal,c,40); H,s3=rain(H,K,c,50000,60,.08,3.0,.35,.3,.02,2,2); H=H*(1-.7*far)+smooth(H,1.2)*.7*far; print('rain',round(time.time()-T,1))
    cr=zi(ridges(np.full((NY,NX),0.,np.float32),[crestform()],XX,YY)[0]); H=np.maximum(H,cr-np.abs(noise(XX/16,YY/16,3,3,55))*14*sstep(3,14,np.abs(YY-vc(XX)))-60*sstep(14,40,np.abs(YY-vc(XX))))
    H,fan=fans(H)
    H=np.minimum(H,limit()-sstep(8,40,np.abs(YY-vc(XX)))*(2+22*np.abs(noise(XX/30,YY/30,6,3,66))))
    front=sstep(20,60,np.abs(YY-vc(XX))); hc=20+34*noise(XX/60,YY/60,3,3,12); hc=hc*(1-.6*fan); lo=np.where(H<hc,hc+(H-hc)*3.4,H); H=H*(1-front)+lo*front      # the sea has cut a cliff into the foot
    return H,fan,sstep(4,34,np.abs(YY-vc(XX)))
def slopes(H): gy,gx_=np.gradient(H,c); g=np.hypot(gx_,gy); return 1/np.sqrt(1+smooth(g,1.)**2),np.maximum(sstep(.6,1.3,smooth(g,1.5)),.45*sstep(.3,.7,g))
def main(h=1.6,box=((-330,-310,-5),(330,110,392))):
    H,sed,M=sculpt(); N,St=slopes(H); St=St*(1-.93*smooth(sed,1.5)*(np.abs(H)>6)); T=time.time(); V,Q=nets(H,N,St,M,X0,Y0,c,box,h,P); V,Q=clean(V,Q); W=world(V[:,:3]); Nn=normals(W,tri(Q)); print('nets',len(V),len(Q),round(time.time()-T,1)); np.savez(ME+'work/mesh.npz',V=V,Q=Q,W=W,N=Nn,H=H,sed=sed)
if __name__=='__main__':
    main(float(sys.argv[1]) if len(sys.argv)>1 else 1.,((-110,-260,60),(150,70,300)) if '-d' in sys.argv else ((-330,-310,-5),(330,110,392)))
    if '-b' not in sys.argv: import bake; bake.bake()
