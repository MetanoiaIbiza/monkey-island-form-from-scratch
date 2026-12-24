# step 2 of the preparation: the ledge itself. A net of points that is fine where the camera sees it large (spacing grows with the distance), heights from joints, steps, solution holes and scanned relief -> data/ground.npz.  ../fit/venv/bin/python -I parts/ledge/bake_ground.py
import numpy as np,cv2,time,sys,os; sys.path.insert(0,'/tmp/vedra/film/parts/ledge'); from nz import *
D='/tmp/vedra/film/parts/ledge/'; os.makedirs(D+'data',exist_ok=True); LED=6.0; HERO,DOG=(-.50,-.30),(.07,-.12); T=time.time(); Q=float(sys.argv[1]) if len(sys.argv)>1 else 1.
C=(.22,-4.75); dth=.0012*Q; a=np.arange(0,.62,dth); b=.62+np.cumsum(dth*1.035**np.arange(1,75)); th=np.concatenate([-b[::-1],-a[:0:-1],a,b]); r=[1.45]
while r[-1]<8.4: r.append(r[-1]*(1+dth*1.25))
r=np.array(r); TH,R=np.meshgrid(th,r); X=(C[0]+R*np.sin(TH)); Y=(C[1]+R*np.cos(TH)); print('net',X.shape,X.size,'angle',np.degrees(th[-1]))
# ---- line of the edge (s: distance to it, positive on the ledge)
E=np.array([(-3.9,-6),(-3.6,-4.4),(-3.25,-2.8),(-2.95,-1.5),(-2.72,-.45),(-2.4,.45),(-1.85,1.2),(-1.25,1.72),(-.55,2.02),(.1,2.16),(.8,2.34),(1.5,2.40),(2.1,2.12),(2.5,1.5),(2.72,.6),(3.0,-.4),(3.3,-1.6),(3.7,-3),(4.1,-4.6),(4.4,-6)])
def edge(x,y):
    d=np.full(x.shape,1e9,np.float32); inside=np.zeros(x.shape,bool); P=np.vstack([E,E[:1]])
    for (x0,y0),(x1,y1) in zip(P[:-1],P[1:]):
        ex,ey=x1-x0,y1-y0; t=np.clip(((x-x0)*ex+(y-y0)*ey)/(ex*ex+ey*ey),0,1)
        if (x0,y0)!=tuple(E[-1]): d=np.minimum(d,np.hypot(x-x0-t*ex,y-y0-t*ey))
        c=((y0>y)!=(y1>y))&(x<(x1-x0)*(y-y0)/((y1-y0) if y1!=y0 else 1e-9)+x0); inside^=c
    return np.where(inside,d,-d)
# ---- joints: big blocks lying along the coast, broken once more into smaller ones
wx=X+.13*fbm(X,Y,.75,3,1)+.030*fbm(X,Y,.16,3,2); wy=Y+.13*fbm(X,Y,.75,3,3)+.030*fbm(X,Y,.16,3,4); ca,sa=np.cos(np.radians(21)),np.sin(np.radians(21)); S1=(1.15,.74)
u=(wx*ca+wy*sa)/S1[0]+.31; v=(-wx*sa+wy*ca)/S1[1]+.17; d1,b1,i1,j1,cx,cy=cells(u,v,11); b1=b1*np.sqrt(S1[0]*S1[1])
cu=(cx-.31)*S1[0]; cv=(cy-.17)*S1[1]; BX=cu*ca-cv*sa; BY=cu*sa+cv*ca                 # middle of the block on the ground
d2,b2,i2,j2,cx2,cy2=cells((wx*ca+wy*sa)/.40+3.3,(-wx*sa+wy*ca)/.29+1.9,23); b2=b2*.34
R1=lambda s: rnd(i1,j1,s); R2=lambda s: rnd(i2,j2,s)
s=edge(X,Y)+.16*fbm(X,Y,.9,3,8)+.05*fbm(X,Y,.22,3,9); sb=edge(BX,BY)
f=np.minimum(np.hypot(X-HERO[0],Y-HERO[1]),np.hypot(X-DOG[0],Y-DOG[1])); f=np.minimum(f,np.hypot(X+.2,Y+.2)); flat=1-sm(.36,.54,f+.05*fbm(X,Y,.3,2,5))
tb=1-sm(.0,.35,np.maximum(np.abs(X-.80)-.75,np.abs(Y-.84)-.40))                       # under the table
# ---- big shape: falls a little to the sea, rises a little to the viewer (so that the low sun touches it), waves
base=-.050*np.clip(Y-.9,0,9)+.055*np.clip(-1.15-Y,0,9)+.045*fbm(X,Y,1.7,3,6)
rock=base+(1-flat)*((R1(1)-.5)*.075+(R1(2)-.5)*.05*(X-BX)+(R1(3)-.5)*.05*(Y-BY))+(1-flat)*(R2(4)-.5)*.016*(R1(5)>.35)
step=np.clip((.42-sb)/.75,0,1); rock-=step*(.05+.30*R1(6))+np.clip(-.05-sb,0,3)*1.3                 # blocks at the edge have sunk or are gone
b1=np.maximum(b1+.022*fbm(X,Y,.07,3,61)+.030*np.clip(fbm(X,Y,.13,2,62)-.12,0,1),0); w1=.013+.026*np.clip(.5+fbm(X,Y,.8,2,12),0,1)**2; k1=np.exp(-(b1/w1)**3); rock-=(1-.93*flat)*((.06+.17*np.clip(.55+.9*fbm(X,Y,.7,2,13),0,1))*k1+.024*np.exp(-b1/.022)+.012*np.exp(-b1/.12))
k2=np.exp(-(b2/.0095)**2)*np.clip(.25+1.5*fbm(X,Y,.9,2,14),0,1); rock-=(1-.8*flat)*(.050*k2+.012*np.exp(-b2/.03)*np.clip(.25+1.5*fbm(X,Y,.9,2,14),0,1))
# solution holes of three sizes
for sc,dp,sd,cut in ((.30,.050,31,.62),(.115,.022,32,.45),(.046,.009,33,.35)):
    d,_,i,j,_,_=cells(wx/sc,wy/sc,sd,.7); q=rnd(i,j,sd+1); rad=.22+.26*rnd(i,j,sd+2); rock-=(1-.9*flat)*dp*(q>cut)*(1-sm(.55,1.,d/rad))*(.5+.5*rnd(i,j,sd+3))
karst=np.clip(.35+1.6*fbm(X,Y,1.3,2,15),0,1); rock+=(1-.85*flat)*(karst*(.022*fbm(X,Y,.10,4,16,.6,True)+.012*fbm(X,Y,.026,2,17,.6,True))+.007*fbm(X,Y,.045,3,18,.6,True))
# scanned relief of weathered limestone: every block has its own piece of the picture, turned and moved
def tex(n): a=cv2.imread(D+f'dl/tex/{n}_Displacement_2k.png',cv2.IMREAD_UNCHANGED); a=a[...,0] if a.ndim==3 else a; return a.astype(np.float32)/65535
def look(im,U,V): h,w=im.shape; return cv2.remap(im,((U%1)*w).astype(np.float32),(((1-V)%1)*h).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
an=R1(21)*6.2832; ou,ov=R1(22)*7,R1(23)*7; TS=1.9; UU=(X*np.cos(an)+Y*np.sin(an))/TS+ou; VV=(-X*np.sin(an)+Y*np.cos(an))/TS+ov
m1=tex('marble_rock_01'); m1=m1-cv2.GaussianBlur(m1,(0,0),160,borderType=cv2.BORDER_REFLECT); rock+=(1-.72*flat)*look(m1,UU,VV)*.095; r2=tex('rock_2'); r2=r2-cv2.GaussianBlur(r2,(0,0),60,borderType=cv2.BORDER_REFLECT); rock+=(1-.7*flat)*look(r2,UU*1.7+.3,VV*1.7+.6)*.030
# ---- red earth with small stones lies in the hollows
g6=tex('rocks_ground_06'); g6=g6-g6.mean(); GS=2.6; soil=-.030+base+.055*fbm(X,Y,.95,3,41)+.012*fbm(X,Y,.2,3,42)+look(g6,X/GS+.13,Y/GS+.41)*.075-.10*flat-np.clip(.30-s,0,9)*.55-.05*tb
soil-=np.where(sb<.1,.25,0)
k=.010; hh=np.clip(.5+.5*(soil-rock)/k,0,1); H=rock*(1-hh)+soil*hh+k*hh*(1-hh); msoil=sm(-.006,.010,soil-rock)
# ---- the place where the two stand
mic=np.clip(.0045*fbm(X,Y,.25,3,51)+look(m1,UU,VV)*.012+look(r2,UU*1.7+.3,VV*1.7+.6)*.014+.0022*fbm(X,Y,.022,3,52,.6,True),-.006,.0035)-.030*np.exp(-(b1/.0075)**2)-.016*k2; H=H*(1-flat)+mic*flat; msoil=msoil*(1-sm(.2,.8,flat)); H=H*(1-tb)+np.minimum(H,.0)*tb
# ---- beyond the edge it falls to the sea in two broken steps
o=np.clip(-s-.05,0,9); H-=o*1.1+1.5*sm(.12,.40,o)+2.2*sm(.7,1.25,o)+.35*sm(.0,.08,o); H=np.maximum(H,-LED-.8); Z=H+LED
# ---- what the material needs: hollow/ridge, earth, chance numbers of the block
lo=[cv2.GaussianBlur(Z.astype(np.float32),(0,0),q/Q) for q in (4,14)]; cav=np.clip(.5+(Z-lo[0])*28+(Z-lo[1])*12,0,1)
M=np.stack([msoil,cav,R1(61),R2(62)],-1).astype(np.float32); co=np.stack([X,Y,Z],-1).astype(np.float32).reshape(-1,3)
ny,nx=X.shape; F_=np.arange(ny*nx).reshape(ny,nx); q=np.stack([F_[:-1,:-1],F_[1:,:-1],F_[1:,1:],F_[:-1,1:]],-1).reshape(-1,4)                      # seen from above counter-clockwise? checked in the build
fa=an[:-1,:-1].reshape(-1,1); fo=np.stack([ou,ov],-1)[:-1,:-1].reshape(-1,1,2); P=co[q][...,:2]; uv=np.stack([(P[...,0]*np.cos(fa)+P[...,1]*np.sin(fa))/TS,(-P[...,0]*np.sin(fa)+P[...,1]*np.cos(fa))/TS],-1)+fo
keep=(Z.reshape(-1)[q]>-.5+0).any(1)&(co[q][...,2].max(1)>1.0); q=q[keep]; uv=uv[keep]; print('faces',len(q))
np.savez(D+'data/ground.npz',co=co,quad=q.astype(np.int32),uv=uv.astype(np.float32),m=M.reshape(-1,4),shape=np.array([ny,nx]))
fz=flat.reshape(-1)>.98; print('flat place: z',np.round(Z.reshape(-1)[fz].min()-LED,4),np.round(Z.reshape(-1)[fz].max()-LED,4),'| all z',Z.min(),Z.max(),'| earth',msoil[s>0].mean(),'time',round(time.time()-T,1))
im=np.clip((Z-LED+.35)/.6,0,1); v=(np.dstack([im,im,im])*255).astype(np.uint8); v[...,2]=np.clip(v[...,2]+msoil*60,0,255); cv2.imwrite(D+'data/ground_heights.jpg',v[::-1][::2,::2])      # the heights as a picture, only to look at
