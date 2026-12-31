# python3 leaves.py <out.webp> [<leaves.png>]     paints the leaves of the spring (gx_spring_leaves.webp): 8 cells of 256 points. Upper half of the picture: relief (red, green) and light (blue), lower half: outline. The second picture shows them in green
import numpy as np, sys
from PIL import Image
from math import *
S=4; C=256*S
rng=np.random.default_rng(7)
def cell(): return dict(h=np.full((C,C),-1e9,np.float32), l=np.zeros((C,C),np.float32), a=np.zeros((C,C),bool))
def leaf(c,x,y,ang,L,W,prof,z,lum,bend=0.,rib=.16,vein=0,dome=.5,tipl=0.,fold=0.,wx=None):
    """x,y foot in cell units (0..256, y up), ang: 0 = up, + = right"""
    x*=S;y*=S;L*=S;W*=S
    R=L*1.05+W; x0=int(max(0,x-R));x1=int(min(C,x+R));y0=int(max(0,y-R));y1=int(min(C,y+R))
    if x1<=x0 or y1<=y0: return
    if wx: x0=max(x0,int(wx[0]*S)); x1=min(x1,int(wx[1]*S))
    if x1<=x0: return
    X,Y=np.meshgrid(np.arange(x0,x1)-x,np.arange(y0,y1)-y)
    t=(X*sin(ang)+Y*cos(ang))/L; s=(X*cos(ang)-Y*sin(ang))-bend*L*t*t
    w=W*prof(np.clip(t,0,1)); q=s/np.maximum(w,1e-3); m=(t>=0)&(t<=1)&(np.abs(q)<1)&(w>.4)
    H=z+dome*W*(1-q*q)*.35; 
    if fold: H=z+fold*np.abs(s)
    l=lum*(.86+.18*(1-q*q)+tipl*t)
    l=l+rib*np.exp(-(s/(1.1*S))**2)
    if vein: l=l+.09*np.maximum(0,np.cos((t*L-np.abs(s)*.8)/L*vein*2*pi))**6-.03
    l=l*(1-.22*np.clip((np.abs(q)-.75)/.25,0,1)); l=l*(.93+.1*q*(1 if rng.random()<.5 else -1))
    hh=c['h'][y0:y1,x0:x1]; m&=H>hh
    hh[m]=H[m]; c['l'][y0:y1,x0:x1][m]=l[m]; c['a'][y0:y1,x0:x1][m]=True
def stem(c,pts,r0,r1,z,lum):
    P=[np.array(p,float) for p in pts]; n=60; out=[]
    for i in range(n+1):
        t=i/n*(len(P)-1); k=min(int(t),len(P)-2); f=t-k
        a=P[max(0,k-1)];b=P[k];d=P[k+1];e=P[min(len(P)-1,k+2)]
        out.append(.5*((2*b)+(d-a)*f+(2*a-5*b+4*d-e)*f*f+(3*b-a-3*d+e)*f**3))
    for i,(px,py) in enumerate(out[:-1]):
        qx,qy=out[i+1]; r=(r0+(r1-r0)*i/n)*S; L=hypot(qx-px,qy-py); ang=atan2(qx-px,qy-py)
        leaf(c,px,py,ang,L+1.2,r/S,lambda t:np.ones_like(t),z,lum,rib=0,dome=1.)
    return out
def fern(c,cx,H,half,lean,wx,seed):
    r=np.random.default_rng(seed); out=stem(c,[(cx,2),(cx+lean*.2,H*.35),(cx+lean*.6,H*.7),(cx+lean,H)],1.5,.5,40,.95)
    n=22
    for i in range(2,n+1):
        t=i/n; k=min(59,int(t*60)); p=out[k]; q=out[min(60,k+1)]; an=atan2(q[0]-p[0],q[1]-p[1])
        ln=half*(sin(min(1,t*.72+.24)*pi))**.8*(.94+.1*r.random())
        if ln<2: continue
        for s in (-1,1):
            nn=max(3,int(ln/6.4)); dr=an+s*(1.28-.5*t+.05*r.standard_normal())
            prof=lambda T,nn=nn:(1-T)**.62*(.56+.44*np.abs(np.cos(T*nn*pi)))
            leaf(c,p[0],p[1],dr,ln,5.6*(1-.5*t)+.7,prof,10+t*6+r.random()*5,.46+.22*r.random()+.1*t,bend=s*-.13,rib=.17,dome=.7,wx=wx)
def fan(c,x,y,ang,r,z,lum):
    x*=S;y*=S;r*=S;R=int(r*1.25);x0=int(max(0,x-R));x1=int(min(C,x+R));y0=int(max(0,y-R));y1=int(min(C,y+R))
    if x1<=x0 or y1<=y0: return
    X,Y=np.meshgrid(np.arange(x0,x1)-x,np.arange(y0,y1)-y); d=np.hypot(X,Y)/r; a=np.arctan2(X,Y)-ang; a=np.arctan2(np.sin(a),np.cos(a))
    ph=rng.random()*6; m=(np.abs(a)<1.02)&(d<.86+.13*np.abs(np.cos(a*3.4+ph*.2)))
    H=z+3*(1-np.abs(a)); l=lum*(.82+.3*d)+.10*np.maximum(0,np.cos(a*15))**4*d-.18*np.clip((np.abs(a)-.8)/.2,0,1)*lum
    hh=c['h'][y0:y1,x0:x1]; m&=H>hh; hh[m]=H[m]; c['l'][y0:y1,x0:x1][m]=l[m]; c['a'][y0:y1,x0:x1][m]=True
def ivyleaf(c,x,y,ang,L,z,lum,wx=None):
    # five lobes: union of leaves from the foot
    for da,k,w in ((0,1.,.34),(.95,.72,.27),(-.95,.72,.27),(1.9,.48,.24),(-1.9,.48,.24)):
        leaf(c,x,y,ang+da,L*k,L*w,lambda t:np.sin(np.clip(t*.8+.18,0,1)*pi)**.9*(1.02-.15*t),z+(.3 if da==0 else 0),lum,rib=.24,vein=0,dome=.25,wx=wx)
def paint():
    cells=[]
    # 0 fern: two fronds
    c=cell(); fern(c,64,250,58,10,(0,127),3); fern(c,192,236,50,-16,(129,256),5); cells.append(c)
    # 1 maidenhair
    c=cell(); r=np.random.default_rng(11)
    for k in range(9):
        a=(k-4)*.2+r.normal()*.05; L=190+40*r.random()-14*abs(k-4); ex=128+sin(a)*L; ey=4+cos(a)*L*.94
        out=stem(c,[(128+(k-4)*2,2),(128+sin(a*.6)*L*.4,cos(a*.6)*L*.42),(ex*.4+.6*(128+sin(a*.9)*L*.8),cos(a*.9)*L*.8),(ex,ey)],1.0,.5,30,.16)
        for i in range(14,60,4):
            p=out[i]; q=out[i+1]; an=atan2(q[0]-p[0],q[1]-p[1])
            for s in (-1,1):
                d=an+s*(.9+.3*r.random()); l=5+8*r.random()*(1.2-i/60); x=p[0]+sin(d)*l; y=p[1]+cos(d)*l
                stem(c,[p,(x,y)],.45,.4,28,.16); fan(c,x,y,d-s*.3+r.normal()*.2,9.5+3.5*r.random(),8+r.random()*16,.52+.2*r.random())
        fan(c,ex,ey,a,11,30,.72)
    cells.append(c)
    # 2 ivy, a closed patch
    c=cell(); r=np.random.default_rng(13); n=50
    for k in range(n):
        a=k*2.4+r.normal()*.12; d=(96+18*sin(a*3+1)+9*sin(a*5))*sqrt((k+.5)/n)*(.94+.14*r.random()); x=128+cos(a)*d; y=128+sin(a)*d; q=(k*29%n)/n
        ivyleaf(c,x,y,a*.0+r.normal()*.7+pi*(.75 if r.random()<.5 else 1.2),30+10*r.random()-11*(d/110)**2,q*40,.26+.52*q)
    cells.append(c)
    # 3 ivy strands, hanging (foot = where it hangs)
    c=cell()
    for w0,cx,sd in ((0,64,1),(128,192,2)):
        r=np.random.default_rng(20+sd); wx=(w0+1,w0+127); 
        for b in range(2 if sd==1 else 3):
            x0=cx+(b-.6)*26; pts=[(x0,0)]+[(x0+r.normal()*11,60*i) for i in range(1,5)]; pts[-1]=(pts[-1][0],250-b*46); out=stem(c,pts if b==0 else pts[:-1]+[(pts[-1][0],250-b*46)],1.3,.6,5,.34)
            for i in range(1,60,4):
                p=out[i]; s=1 if (i//4)%2 else -1; ivyleaf(c,p[0]+s*4,p[1],s*(1.2+.5*r.random()),(21-8*i/60)*(.85+.3*r.random()),8+r.random()*20,.42+.3*r.random(),wx)
            ivyleaf(c,out[-1][0],out[-1][1]-6,0,11,30,.75,wx)
    cells.append(c)
    # 4 mint, two bunches
    c=cell()
    for w0,cx,sd in ((0,64,1),(128,192,2)):
        r=np.random.default_rng(30+sd); wx=(w0+1,w0+127)
        for b in range(5):
            a=(b-2)*.17+r.normal()*.04; L=225-26*abs(b-2)-20*r.random(); out=stem(c,[(cx+(b-2)*3,2),(cx+sin(a*.7)*L*.5,L*.5),(cx+sin(a)*L*.95,cos(a)*L*.97)],1.6,.8,12+b*3%5,.42)
            nn=9
            for i in range(1,nn+1):
                k=min(59,int(i/nn*58)); p=out[k]; q=out[k+1]; an=atan2(q[0]-p[0],q[1]-p[1]); ln=(25-14*(i/nn))*(.9+.2*r.random())+3
                for s in (-1,1):
                    pr=lambda t:np.sin(np.clip(t*.86+.12,0,1)*pi)**.75*(1-.07*np.abs(np.sin(t*24)))
                    if i%2==0 or i>6: leaf(c,p[0],p[1],an+s*(1.15-.5*i/nn),ln,ln*.30,pr,12+i*2+r.random()*8,.47+.16*r.random()+.14*i/nn,bend=-s*.1,rib=.14,vein=5,wx=wx)
                    else: leaf(c,p[0],p[1],an+s*.5,ln*.55,ln*.2,pr,22+i*2,.52+.14*r.random(),rib=.14,vein=4,wx=wx)
    cells.append(c)
    # 5 moss: below a fringe of tiny shoots, above a round cushion from above
    c=cell(); r=np.random.default_rng(41)
    for k in range(92):
        x=(k+r.random())/92*256; L=(34+46*r.random()**1.3)*(.8+.3*sin(x*.05)); an=r.normal()*.34; z=r.random()*20; lu=.40+.28*r.random()
        for ox in (-256,0,256):
            if -40<x+ox<296: leaf(c,x+ox,-1,an*.5,L,2.5+1.5*r.random(),lambda t:(1-t)**.55*(.8+.2*np.sin(np.clip(t*3,0,1)*pi/2)),z,lu,bend=an*.9,rib=.09,tipl=.2,dome=.9)
    for k in range(26):
        x=r.random()*256; y=5+16*r.random()
        for j in range(3): leaf(c,x,y,j*2.094+r.random(),7.5,3.6,lambda t:np.sin(np.clip(t*.8+.2,0,1)*pi)**.6,22+r.random()*6,.50+.2*r.random(),rib=.1)
    cells.append(c); 
    n=2600
    for k in range(n):
        q=k/n; a=r.random()*2*pi; d=44*r.random()**.6*(1+.17*sin(a*3)+.13*sin(a*7+1)+.09*sin(a*13)); x=128+cos(a)*d*1.95; y=188+sin(a)*d; 
        dm=sqrt(max(0,1-(d/62)**2)); o=r.random()*2*pi
        for j in range(5): leaf(c,x,y,o+j*1.257,6.2,1.5,lambda T:(1-T)**.5,dm*40+r.random()*12,(.24+.34*dm)*(.5+1.0*r.random())*(.85+.3*sin(x*.09+1)*sin(y*.13)),rib=0)
    # 6 rush: thin arching blades
    c=cell(); r=np.random.default_rng(51)
    for k in range(64):
        a=r.normal()*.24; L=(120+125*r.random())*(1-.4*abs(a)); leaf(c,128+r.normal()*9,0,a*.55,L,2.0+1.2*r.random(),lambda t:(1-t)**.55*(.75+.25*np.sin(np.clip(t*3,0,1)*pi/2)),r.random()*30,.36+.34*r.random(),bend=a*1.0+r.normal()*.08,rib=.07,tipl=.22,dome=.9)
    cells.append(c)
    # 7 arum: a leaf like an arrow head | hart's tongue
    c=cell(); r=np.random.default_rng(61); stem(c,[(66,2),(62,50),(64,96)],2.6,2.2,3,.62)
    leaf(c,64,86,0,164,54,lambda t:np.sin(np.clip(t*.80+.2,0,1)*pi)**.8*(1-.25*t),6,.52,rib=.26,vein=8,dome=.35,wx=(0,127))
    for s in (-1,1): leaf(c,64+s*2,92,s*2.45,66,24,lambda t:np.sin(np.clip(t*.86+.12,0,1)*pi)**.7,5.5,.50,rib=.16,vein=4,dome=.35,wx=(0,127))
    leaf(c,192,2,.03,248,22,lambda t:np.clip(t*5,0,1)**.8*(1-np.clip((t-.45)/.55,0,1)**2.2)**.6*(1+.06*np.sin(t*40)),6,.54,rib=.26,vein=22,dome=.5,bend=.06,wx=(129,256)); cells.append(c)
    return cells
def finish(c):
    a=c['a'].astype(np.float32); h=np.where(c['a'],c['h'],0); l=np.where(c['a'],c['l'],0)
    d=lambda M:M.reshape(256,S,256,S).mean((1,3)); A=d(a); 
    gy,gx=np.gradient(h/S,1.); m=c['a']; gx=np.where(m,np.clip(gx,-1.4,1.4),0); gy=np.where(m,np.clip(gy,-1.4,1.4),0)
    k=np.maximum(A,1e-3); L=d(l)/k; GX=d(gx)/k; GY=d(gy)/k
    # colour runs on below the outline, so that no dark edge appears
    for _ in range(12):
        hole=A<.02
        if not hole.any(): break
        for M in (L,GX,GY):
            s=np.zeros_like(M);n=np.zeros_like(M)
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)): s+=np.roll(M*(A>.02),(dy,dx),(0,1)); n+=np.roll((A>.02)*1.,(dy,dx),(0,1))
            M[hole&(n>0)]=(s/np.maximum(n,1))[hole&(n>0)]
        A2=A.copy(); nn=sum(np.roll((A>.02)*1.,(dy,dx),(0,1)) for dx,dy in ((1,0),(-1,0),(0,1),(0,-1))); A2[hole&(nn>0)]=.021; A=A2
    L=np.where(A<.02,.5,L); nz=1/np.sqrt(1+GX**2+GY**2)
    rgb=np.stack([.5-.5*GX*nz*.8,.5-.5*GY*nz*.8,np.clip(L,0,1)],-1); A=np.where(A<=.0215,0,A); return rgb,np.clip(A*1.08,0,1)
cells=[finish(c) for c in paint()]
W=1024; img=np.zeros((1024,W,3)); 
for i,(rgb,a) in enumerate(cells):
    x=(i%4)*256; y=(i//4)*256; img[y:y+256,x:x+256]=rgb; img[512+y:512+y+256,x:x+256]=a[...,None]
im=Image.fromarray((img*255+.5).astype(np.uint8)); im.save(sys.argv[1],quality=86,method=6)
prev=np.zeros((512,W,3)); g=np.array([.42,.55,.24]); bg=np.array([.45,.36,.5])
for i,(rgb,a) in enumerate(cells):
    x=(i%4)*256; y=(i//4)*256; prev[y:y+256,x:x+256]=(bg*(1-a[...,None])+a[...,None]*np.clip(g*rgb[...,2:3]*2,0,1))[::-1]
if len(sys.argv)>2: Image.fromarray((np.clip(prev,0,1)*255).astype(np.uint8)).resize((1536,768)).save(sys.argv[2])
