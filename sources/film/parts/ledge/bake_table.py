# step 3 of the preparation: the flat stone, a loose slab of bedded limestone, broken along natural planes; level, worn top -> data/table.npz (x,y world, z above LED). Made from scratch (no scan), relief from noise and the scanned relief pictures.  ../fit/venv/bin/python -I parts/ledge/bake_table.py
import numpy as np,sys,os,cv2; sys.path.insert(0,'/tmp/vedra/film/parts/ledge'); from nz import *
D='/tmp/vedra/film/parts/ledge/'; os.makedirs(D+'data',exist_ok=True); TOP=.62; TBL=(.62,.86); C=np.array([.845,.850])
def n3(x,y,z,size,o=3,s=0,**k): return (fbm(x+z*.71,y-z*.43,size,o,s,**k)+fbm(y+31+x*.37,z*1.07-7,size,o,s+5,**k)+fbm(z*1.03+5,x-y*.31+13,size,o,s+9,**k))/1.9      # cheap noise in space
# broken faces: angle, distance from the middle, lean (positive: goes under)
UP=[(-93,.452,.06),(-7,.815,.05),(50,.730,.0),(92,.478,.02),(177,.800,.10),(224,.760,.04),(-44,.800,.10)]
LO=[(-86,.372,-.05),(-15,.690,.06),(46,.650,.0),(96,.440,.0),(188,.650,.03),(236,.545,.05),(-52,.610,-.04)]
def outline(th,z,F,z0):
    r=np.full(np.broadcast(th,z).shape,9.)
    q=[]
    for a,h,l in F:
        c=np.cos(th-np.radians(a)); v=np.where(c>.05,(h-l*(z0-z))/np.maximum(c,.05),9.); q.append(v)
    q=np.stack(q); k=150.; return -np.log(np.exp(-k*q).sum(0))/k                                                                    # planes meet in slightly rounded edges
# columns: dense at the side of the camera
def cols():
    t=[-np.pi*1.02]; 
    while t[-1]<np.pi*.98:
        a=t[-1]; r=float(outline(np.array(a),np.array(.5),UP,.6)); y=r*np.sin(a); d=.0028 if y<.12 else .0075; t.append(a+d/ r*max(.35,abs(1.)))
    t=np.array(t); return t[0]+(t-t[0])*(2*np.pi/(t[-1]-t[0]))
th=cols()[:-1]; nt=len(th)
zs=np.concatenate([TOP-np.array([.0,.0006,.0018,.004,.007]),np.arange(TOP-.010,.20,-.0030),np.arange(.20,-.10,-.006)]); s=np.concatenate([[0.],np.linspace(.06,.90,150),np.linspace(.904,.998,34)])
TH=th[None]; Z=zs[:,None]*np.ones((1,nt)); up=outline(TH,Z,UP,TOP); lo=outline(TH,Z,LO,.34); jz=.315+.018*np.sin(TH*2+.6)+.014*np.sin(TH*5+2); w=sm(-.010,.014,Z-jz); R=lo*(1-w)+up*w
ax,ay=C[0]+R*np.cos(TH),C[1]+R*np.sin(TH)
# relief of the broken sides, square to the wall: bedding, joints, shell-shaped breaks, holes
warp=.016*n3(ax,ay,Z,.42,2,3); zz=Z+warp; bed=np.zeros_like(Z); arc=np.cumsum(np.hypot(np.diff(ax[0],prepend=ax[0,-1]),np.diff(ay[0],prepend=ay[0,-1])))[None]*np.ones_like(Z)
for h,dp,wd,cut in ((.492,.020,.0055,.05),(.425,.011,.004,.18),(.205,.018,.007,.0),(.110,.012,.005,.10)): bed-=dp*np.exp(-np.abs((zz-h)/wd)**1.5)*np.clip(.5+2.2*(n3(ax,ay,Z*0,.36,2,int(h*1000))-cut),0,1)          # open bedding planes, only here and there
lay=np.floor((zz+.010)/.118); bed+=(rnd(lay,lay*0,4)-.5)*.034*np.clip(.6+.9*n3(ax,ay,Z*0,.45,2,77),0,1)
# broken faces: the wall is made of flat pieces, each leaning a little differently
for sx,sz,am,tl,sd in ((.27,.150,.030,.15,61),(.105,.070,.0055,.075,62)):
    _,b_,i,j,mx,my=cells(arc/sx+.35*n3(ax,ay,Z,.2,2,sd),zz/sz+.30*n3(ax,ay,Z,.2,2,sd+3),sd,.85); bed+=am*(rnd(i,j,sd+1)-.62)+tl*sx*(rnd(i,j,sd+2)-.5)*(arc/sx-mx)*.6+tl*sz*(rnd(i,j,sd+4)-.5)*(zz/sz-my)
chip=n3(ax,ay,Z,.17,3,21); rel=bed+.018*np.clip(chip-.05,-.5,.6)+.0045*n3(ax,ay,Z,.060,3,22,ridge=True)+.0030*n3(ax,ay,Z,.019,3,23)
jx=np.minimum(np.abs(ax-1.215-.03*np.sin(Z*17)-.02*np.sin(Z*41+1)),np.abs(ax-.17+.05*Z-.012*np.sin(Z*33))); rel-=.030*np.exp(-(jx/.0055)**2)*(ay<C[1])
d,_,i,j,_,_=cells((ax*1.3+ay*.6)/.030,Z/.026,5,.8); rel-=.0055*(rnd(i,j,6)>.62)*(1-sm(.12,.42,d))*sm(-.15,.25,n3(ax,ay,Z,.2,2,31))
fade=sm(0,.035,TOP-Z); R0=.012+.024*np.clip(.5+1.2*n3(ax,ay,Z*0,.16,3,41),0,1)+.085*np.clip(n3(ax,ay,Z*0,.085,2,42)-.13,0,1); q=np.clip((R0-(TOP-Z))/R0,0,1); worn=R0*(1-np.sqrt(np.clip(1-q*q,0,1)))
ib=(Z[:,0]<TOP-.030)&(Z[:,0]>TOP-.075); low_=cv2.GaussianBlur(np.pad(rel[ib].mean(0,keepdims=True),((0,0),(60,60)),'wrap').astype(np.float32),(0,0),9)[:,60:-60]; Rs=R+rel*fade+low_*(1-fade)-worn; side=np.stack([C[0]+Rs*np.cos(TH),C[1]+Rs*np.sin(TH),Z],-1)
# upper side: from the middle to the rim
r0=Rs[0]; S=s[:,None]; tx,ty=C[0]+S*r0*np.cos(TH),C[1]+S*r0*np.sin(TH); rim=(1-S)*r0
def tex(n): a=cv2.imread(D+f'dl/tex/{n}_Displacement_2k.png',cv2.IMREAD_UNCHANGED); a=a[...,0] if a.ndim==3 else a; return a.astype(np.float32)/65535
def look(im,U,V): h,w=im.shape; return cv2.remap(im,((U%1)*w).astype(np.float32),(((1-V)%1)*h).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
r2=tex('rock_2'); r2-=cv2.GaussianBlur(r2,(0,0),90); d,_,i,j,_,_=cells(tx/.055,ty/.055,8,.8); pit=(rnd(i,j,9)>.72)*(1-sm(.10,.46,d))*sm(-.1,.3,fbm(tx,ty,.3,2,51))
wave=.0050*fbm(tx,ty,.24,3,52)+.0100*look(r2,tx/1.1+.3,ty/1.1+.2)-.0085*pit+.0022*fbm(tx,ty,.03,3,53); crack=np.minimum(np.abs(tx-1.215-.018*fbm(tx,ty,.12,3,54)-.03*(ty-.5)),np.abs(tx-.17-.02*fbm(tx,ty,.1,3,55))); wave-=.013*np.exp(-(crack/.0035)**2)+.003*np.exp(-crack/.012)
sheet=np.maximum(np.abs(tx-TBL[0])-.312,np.abs(ty-TBL[1])-.322); keep=np.maximum.reduce([1-np.clip(np.maximum(sheet,0)/(.028+.075*np.clip(.5+1.4*fbm(tx,ty,.11,3,71),0,1)),0,1)**1.5,1-sm(.150,.195,np.hypot(tx-1.46,ty-.95)),1-sm(.040,.075,np.hypot(tx-.995,ty-.735))])
low=-.0045-.017*sm(.16,.0,rim)**1.6; tz=TOP+(np.minimum(low+wave,-.0006))*(1-keep)+(-.0009+.0006*fbm(tx,ty,.05,2,56))*keep
edge=sm(.030,.0,rim); tz=tz*(1-edge)+(side[0,:,2]+low*.9)*edge; drop=(tz[-1]-side[0,:,2]); side[...,2]+=drop[None]*sm(.05,0.,TOP-Z)
top=np.stack([tx,ty,tz],-1); P=np.concatenate([top,side],0); ny=len(P)
ii=np.arange(ny*nt).reshape(ny,nt); jj=np.roll(ii,-1,1); quad=np.stack([ii[:-1],ii[1:],jj[1:],jj[:-1]],-1).reshape(-1,4); co=P.reshape(-1,3)
u=(np.abs(co[:,0]-TBL[0])<.31)&(np.abs(co[:,1]-TBL[1])<.32)&(co[:,2]>.5); print('points',len(co),'faces',len(quad),'under the sheet z',np.round([co[u,2].min(),co[u,2].max()],4),'extent',np.round(co.min(0),3),np.round(co.max(0),3))
c=np.cross(co[quad[:,1]]-co[quad[:,0]],co[quad[:,3]]-co[quad[:,0]]); print('normal of the upper side z',c[nt*20:nt*40,2].mean()>0)
# hollows get darker, ridges lighter: difference to the smoothed form
RR=np.concatenate([tz-cv2.GaussianBlur(tz.astype(np.float32),(0,0),5),np.zeros((1,nt))-0]) ; rf=(rel*fade+low_*(1-fade)); cs=rf-cv2.GaussianBlur(np.pad(rf,((0,0),(30,30)),'wrap').astype(np.float32),(0,0),6)[:,30:-30]+.0022*np.exp(-(TOP-Z)/.016)+.0012*chip*np.exp(-(TOP-Z)/.03); cav=np.concatenate([np.clip(.55+(tz-cv2.GaussianBlur(np.pad(tz,((0,0),(30,30)),'wrap').astype(np.float32),(0,0),5)[:,30:-30])*110,0,1),np.clip(.55+cs*55,0,1)],0)
np.savez(D+'data/table.npz',co=co.astype(np.float32),quad=quad.astype(np.int32),cav=cav.reshape(-1).astype(np.float32))
