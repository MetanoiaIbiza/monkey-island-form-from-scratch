# skin.py : paints the weathered skin of Tomeu (2048 texels, own picture layout, reduced to 1024 at the end). tools and region numbers from hero/heads/A (mm on head A), colours, wrinkles, spots, veins and scars are his own. Everything is computed.
# -> wip/skin_raw.png (skintone.py makes tex/skin.png of it), wip/skin_n.npz (object space normals with the fine relief, for the normal map bake), wip/skin_pts.npz (what the hair needs)
import sys, os, math; sys.dont_write_bytecode=True; from paths import S,A
from paint import *; from regions import *; T0=time.time(); rng=np.random.default_rng(23); c=Canvas(); g=Regions(c); p,n,x,y,z,ax,s_,as_=c.p,c.n,c.x,c.y,c.z_,g.ax,g.s,g.as_; sg=np.sign(x)
def log(*a): print(f'{time.time()-T0:5.1f}s',*a,flush=True)
HEAD=c.isl==1; HAND=c.isl==3; ARM=c.ch==2; NECK=c.ch==1; NAPE=(c.ch==5)|(c.ch==6); ANK=c.ch==4; FACE=HEAD&(y<-60); f=FACE.astype('f4'); hd=f
ao=np.ones(len(x),'f4')
if os.path.exists(A+'/wip/skin_ao.npy'): ao_=np.load(A+'/wip/skin_ao.npy').astype('f4'); ao_=.35*ao_+.65*cv2.GaussianBlur(ao_,(0,0),ao_.shape[0]*.011); ao=np.clip(c.flat(cv2.resize(ao_,(R,R),interpolation=cv2.INTER_LINEAR)),0,1)          # soft: the edge of the beard throws no hard line on the neck
n1,n2,n3,n4=fbm(p,1/28,3,1),fbm(p,1/9,2,5),fbm(p,1/2.6,2,9),fbm(p,1/16,3,14)
# ---------------------------------------------------------------- sun-tanned base
c.col[:]=rgb(171,122,99); c.col*=1+(.050*n1+.045*n2+.030*n3)[:,None]; c.col[:,0]+=.012*n2; c.col[:,1]-=.012*fbm(p,1/7,2,21); c.mix(ss(.05,.55,n4),rgb(146,101,79),.34); c.mix(ss(.05,.6,-n4),rgb(188,142,119),.28)      # brown from sun and salt, not orange
c.mix(f*ss(1706,1730,z),rgb(163,115,88),.55); c.mix(f*ss(48,74,as_),rgb(158,110,87),.45); c.mix(np.maximum((NAPE|NECK).astype('f4'),HEAD*np.maximum(ss(88,112,as_)*(1-ss(1712,1730,z)),1-ss(1572,1592,z))*(1-g.earm)),rgb(152,105,82),.65); c.mix(ANK.astype('f4'),rgb(180,136,111),.5)
for sx in (-1,1):
    k=f*(x*sx>0); c.mix(f*c.blob((sx*42,-138,1668),(18,30,15))*(.72+.75*n2+.35*n3),rgb(178,96,83),.50); c.mix(f*c.blob((sx*56,-112,1662),(20,32,22)),rgb(168,103,85),.38)
    c.mix(f*c.blob((sx*30,-148,1701),(18,16,10)),rgb(146,96,80),.52); c.mix(f*c.blob((sx*31,-147,1685),(16,12,6)),rgb(152,102,95),.50); c.mix(f*c.blob((sx*20,-150,1695),(7,12,10)),rgb(124,76,68),.45); c.mix(f*c.blob((sx*46,-140,1700),(9,14,8)),rgb(166,116,95),.4); c.mix(f*c.blob((sx*30,-150,1676),(15,14,5)),rgb(186,140,120),.35)
c.mix(f*c.blob((0,-184,1659),(15,18,12))*(.80+.5*n2+.3*n3),rgb(180,86,76),.74); c.mix(f*c.blob((0,-176,1672),(9,18,16)),rgb(178,98,84),.52); c.mix(f*c.blob((0,-185,1662),(6,10,7)),rgb(199,122,108),.40); c.mix(f*c.blob((0,-172,1684),(7,16,9)),rgb(176,120,98),.35)
for sx in (-1,1): c.mix(f*c.blob((sx*14,-166,1656),(6.5,12,8)),rgb(164,74,66),.60)
c.mix(HEAD*g.earm,rgb(176,104,88),.62); c.mix(HEAD*g.earm*(1-ss(1652,1666,z)),rgb(184,100,86),.45); c.mix(HEAD*g.earm*ss(1698,1708,z),rgb(178,98,84),.42)
log('base')
# ---------------------------------------------------------------- lids
L=g.lid; c.mix(HEAD*L['up'],rgb(150,99,85),.58); c.mix(HEAD*np.exp(-(L['fold']/1.4)**2)*L['side_up'],rgb(106,62,52),.52); c.h-=.55*HEAD*np.exp(-(L['fold']/1.0)**2)*L['side_up']
c.mix(HEAD*L['water'],rgb(192,118,106),.9); c.mix(HEAD*np.exp(-(L['caruncle']/2.0)**2),rgb(182,92,84),.8); c.mix(HEAD*L['lash_band'],rgb(112,72,62),.42); c.mix(HEAD*L['lash_up'],rgb(84,56,48),.50); c.mix(HEAD*L['lash_lo'],rgb(154,88,78),.45)
wob=1.1*vnoise(p,1/8,31)+.5*vnoise(p,1/3.1,37)
def line(px,py,pts,w,a,col=(84,42,30),hd=.5,fade=(.15,.15),mask=1,lip=.40,tone=.45):
    a=a*.46; hd=hd*1.22; col=tuple(.62*u+.38*v for u,v in zip(col,(128,76,62))); tone=.62
    """wrinkle: dark groove, soft shade around it, raised rims that catch the light. w half width mm, hd depth mm"""
    q=np.asarray(pts,float); mk_=np.zeros(len(px),'f4')+mask; j=np.flatnonzero((mk_>.01)&(px>q[:,0].min()-12)&(px<q[:,0].max()+12)&(py>q[:,1].min()-12)&(py<q[:,1].max()+12))
    if not len(j): return
    d,t=dcurve(px[j]+wob[j]*.55,py[j]+wob[j]*.55,pts); e=ss(0,fade[0],t)*(1-ss(1-fade[1],1,t))*mk_[j]*(1+.35*vnoise(p[j],1/7,33)); w_=w*(.75+.35*e); m=np.exp(-(d/w_)**2)*e; C_=np.array(rgb(*col)); c.col[j]+=(C_-c.col[j])*np.clip(m*a+np.exp(-(d/(w_*3.2))**2)*e*a*tone*.5,0,1)[:,None]
    r=np.exp(-((d-2.9*w_)/(1.5*w_))**2)*e; c.col[j]*=(1+.085*a*2*r)[:,None]; c.h[j]+=hd*(-np.exp(-(d/(w_*1.15))**2)*e+lip*r)
# ---------------------------------------------------------------- forehead, brow, eyes, nose, cheeks
W1=(.80+.30*vnoise(p,1/12,77)).clip(.35,1.2)*f; LC=(96,56,44)
for pts,w,a,h_ in (([(-55,1712),(-46,1720.0),(-33,1724.4),(-20,1723.6),(-9,1720.4),(0,1719.4),(10,1720.8),(22,1724.0),(34,1724.2),(47,1719.4),(56,1711)],1.25,.62,1.05),([(-57,1722),(-44,1730.6),(-30,1733.4),(-16,1732.0),(-3,1729.6),(9,1730.4),(23,1733.6),(37,1732.6),(50,1727.0),(58,1720)],1.2,.60,1.0),([(-52,1734),(-38,1740.6),(-23,1742.0),(-8,1739.8),(6,1739.4),(20,1741.8),(36,1740.4),(52,1733)],1.1,.52,.85),([(-30,1728.6),(-18,1728.2),(-8,1725.6)],.7,.32,.4),([(8,1735.4),(19,1737.6),(31,1736.8)],.7,.32,.4),([(28,1719.4),(38,1718.8),(48,1714.6)],.7,.32,.4),([(-50,1717),(-41,1722.6),(-34,1728.0)],.6,.26,.35)): line(x,z,pts,w,a,LC,h_,(.14,.14),W1)
line(x,z,[(-4.4,1702),(-5.6,1708),(-7.4,1714),(-7.0,1721)],1.25,.62,LC,1.1,(.1,.35),f); line(x,z,[(5.0,1701),(6.4,1707),(8.8,1713.6),(9.4,1719)],1.15,.58,LC,1.0,(.1,.35),f); line(x,z,[(-9,1699.6),(-3,1697.6),(3,1697.4),(9,1699.4)],1.1,.55,LC,.9,(.2,.2),f); line(x,z,[(-7,1694.4),(0,1692.8),(7,1694.2)],.8,.36,LC,.5,(.25,.25),f)
for sx in (-1,1):
    k=f*(x*sx>0); a=ax; o=.8*(sx<0)
    for q,w,al,h_ in (([(45.5,1697.4),(51,1701.6),(57,1707.4),(63,1714.5)],.85,.55,.70),([(46.5,1695.8),(53,1698.0),(61,1701.2),(69,1706)],.95,.62,.80),([(46.8,1694.0),(54,1693.8),(62,1694.2),(71,1696.4)],.95,.62,.80),([(46.2,1692.4),(53,1689.6),(61,1686.6),(69,1685.0)],.90,.58,.75),([(45,1690.8),(51,1686.0),(58,1680.8),(64,1676.4)],.80,.50,.65),([(56,1696.0),(63,1697.8),(70,1700.4)],.55,.34,.4),([(55,1691.6),(63,1690.4),(70,1690.6)],.55,.34,.4)): line(a,z+o,q,w,al,LC,h_,(.10,.30),k)
    line(a,z,[(16.5,1692.5),(20.5,1686.8),(27,1682.2),(34,1680.6),(41,1682.8),(46.5,1687.6)],1.15,.56,(104,50,40),.95,(.12,.18),k); line(a,z,[(17.5,1688),(22,1680.8),(29,1675.8),(37,1674.4),(45,1677.4),(51,1682.4)],1.05,.46,(112,54,42),.80,(.15,.22),k); line(a,z,[(21,1690.4),(28,1686.4),(35,1685.2),(42,1687)],.6,.34,(112,56,46),.35,(.2,.2),k)
    line(a,z,[(15.8,1668.5),(20.4,1660),(26.4,1650.5),(31.6,1641),(34.5,1630)],1.9,.62,(96,42,32),1.6,(.05,.3),k); line(a,z,[(16.9,1665.8),(18.9,1661.2),(18.4,1656.2),(15.4,1653)],.9,.55,(100,42,32),.5,(.1,.2),k)
    line(a,z+4*o,[(47,1679),(50.5,1668),(50,1656),(46.5,1644),(42,1634)],1.5,.13,LC,.30,(.3,.4),k); line(a+3*o,z,[(57,1685),(60.5,1672),(60,1658),(57,1645),(52.5,1634)],1.3,.11,LC,.24,(.3,.4),k); line(a,z-5*o,[(66,1688),(69,1676),(68.5,1663),(66,1650)],1.0,.12,LC,.24,(.3,.4),k)          # soft folds of the cheek, not the same on both sides
    line(a,z,[(6.0,1690),(9.6,1687),(13.2,1681.5)],.6,.34,LC,.4,(.2,.3),k); line(a,z,[(6.6,1685.5),(10.6,1682),(13.8,1676.6)],.6,.30,LC,.35,(.2,.3),k)
    kk=HEAD*(x*sx>0); line(as_,z,[(84,1716),(82.5,1702),(83.5,1688),(81.5,1674)],.95,.38,LC,.6,(.2,.25),kk); line(as_,z,[(77,1706),(75.5,1694),(76.5,1682)],.7,.28,LC,.4,(.25,.3),kk)
# fine lines between and beside the deep ones: forehead, corner of the eye, bags, bridge of the nose
rf=np.random.default_rng(61)
for i in range(26):
    zz=rf.uniform(1709,1746); xa=rf.uniform(-50,34); ln_=rf.uniform(12,34); xs_=np.linspace(xa,xa+ln_,4); line(x,z,np.c_[xs_,zz+3.2*np.cos(xs_/23)+rf.normal(0,.7,4)],rf.uniform(.35,.6),rf.uniform(.22,.40),LC,rf.uniform(.12,.30),(.3,.3),W1*(ss(1707,1712,z)))
for sx in (-1,1):
    k=f*(x*sx>0)
    for i in range(15): t_=rf.uniform(-.75,.75); r0_,r1_=rf.uniform(46,54),rf.uniform(60,76); a0=np.array([r0_,1693+(r0_-40)*t_*.9]); a1=np.array([r1_,1693+(r1_-40)*t_*1.05+rf.normal(0,1.5)]); m_=(a0+a1)/2+rf.normal(0,.7,2); line(ax,z,[a0,m_,a1],rf.uniform(.3,.5),rf.uniform(.22,.38),LC,rf.uniform(.10,.24),(.25,.35),k)
    for i in range(12): q_=rf.uniform(0,1); xa=rf.uniform(18,34); ln_=rf.uniform(8,17); xs_=np.linspace(xa,xa+ln_,4); zz=1686.5-q_*10; line(ax,z,np.c_[xs_,zz-3.6*np.sin((xs_-15)/34*np.pi)+rf.normal(0,.35,4)],rf.uniform(.25,.42),rf.uniform(.18,.32),(104,62,54),rf.uniform(.08,.18),(.3,.3),k)
    for i in range(16): xa,zz=36+26*((i*5)%16+rf.uniform(0,1))/16,rf.uniform(1640,1684); an_=rf.uniform(1.15,1.75)+.012*(xa-46); ln_=rf.uniform(8,20); d_=np.array([math.cos(an_)*.6,-math.sin(an_)])*ln_; line(ax,z,[(xa,zz),(xa+d_[0]*.5+rf.normal(0,.8),zz+d_[1]*.5),(xa+d_[0],zz+d_[1])],rf.uniform(.3,.5),rf.uniform(.07,.15),LC,rf.uniform(.06,.16),(.3,.3),k)
log('wrinkles')
import math
# leathery skin: crossing fine furrows, stronger on neck, cheeks and the backs of the hands
def furrows(q,ang,sp,seed,sharp=2.2):
    """family of slightly irregular parallel furrows on the unrolled surface coordinates q (n,2)"""
    ca,sa=math.cos(ang),math.sin(ang); u=q[:,0]*ca+q[:,1]*sa+sp*.55*vnoise(np.c_[q*.9,np.zeros(len(q))],1/(sp*2.6),seed); w=np.abs(((u/sp)%1)-.5)*2; return (w**sharp*0+np.exp(-((1-w)*sp/.42)**2)).astype('f4')
import math
uv_=np.c_[s_,z]; back=ss(-40,10,y); nk=(NAPE|NECK).astype('f4')*back
for a_,sp,sd in ((.62,8.5,3),(-.60,9.5,5),(.05,14,7)): v=furrows(uv_,a_+math.pi/2*0,sp,sd)*nk*(.35+.65*ss(-.25,.45,n2)); c.mix(v,rgb(112,70,54),.24); c.h-=.60*v
sk=f*ss(30,46,ax)*(z<1700); 
for a_,sp,sd in ((.9,3.6,11),(-.7,4.2,13)): v=furrows(uv_,a_,sp,sd,2)*sk*(.35+.65*ss(-.2,.5,n2)); c.mix(v,rgb(122,76,62),.13); c.h-=.16*v
rg=1-np.abs(vnoise(p,1/1.35,61)); rg2=1-np.abs(vnoise(p,1/2.3,62)); br_=.25+.75*ss(-.35,.45,n3+.6*n2); c.h-=(HEAD|NECK|ARM|HAND)*(.055*ss(.78,1,rg)*(1.25-.5*br_)+np.where(HEAD,.034,.062)*ss(.84,1,rg2)*br_); c.mix((HEAD|NECK|ARM)*ss(.86,1,rg2)*br_,rgb(128,84,66),.10)          # fine net of the skin, broken up, no large cells
# ---------------------------------------------------------------- pores, red veins, sun spots, moles, scar
def dots(dens,rmin,rmax,mask,seed):
    r=np.random.default_rng(seed); im=np.zeros((R,R),'f4'); q,k=c.seeds(dens*mask,r)
    for sg_ in np.linspace(rmin,rmax,4): j=r.random(len(q))<.25; w=np.zeros((R,R),'f4'); np.add.at(w,(np.clip(q[j,1].round().astype(int),0,R-1),np.clip(q[j,0].round().astype(int),0,R-1)),r.uniform(.5,1,j.sum()).astype('f4')); im+=cv2.GaussianBlur(w,(0,0),float(sg_))*2*np.pi*sg_*sg_
    return np.clip(c.flat(im),0,1.4)
nose=f*np.clip(c.blob((0,-182,1664),(17,24,20)),0,1); pz=f*(.30+.7*np.clip(1.2*c.blob((0,-180,1668),(22,26,22))+c.blob((40,-140,1664),(18,30,20))+c.blob((-40,-140,1664),(18,30,20)),0,1))
po=dots(np.full(len(x),1.0,'f4'),.6,1.05,pz,3); c.mul(po*pz,(.965,.935,.925)); c.h-=.13*po*pz; po=dots(np.full(len(x),.42,'f4'),1.0,1.5,nose,5); c.mul(po*nose,(.955,.90,.885)); c.h-=.17*po*nose
rz=f*np.clip(c.blob((0,-180,1662),(20,24,16))+c.blob((40,-140,1668),(17,26,14))+c.blob((-40,-140,1668),(17,26,14)),0,1); q,k=c.seeds(rz*.055,rng); dv=rng.normal(0,1,(len(k),3)); c.strokes(q,dv,rng.uniform(3,8,len(k)),np.tile(rgb(150,52,50),(len(k),1)),  .30*rng.uniform(.5,1.3,len(k)),rng,K=8,jit=.5,bend=rng.normal(0,2.2,len(k)),wide=.9)
spots=np.zeros(len(x),'f4')
def spot(ctr,r,a,col=(112,62,40),seed=0,msk=None):
    d=p-np.array(ctr,'f4'); j=np.flatnonzero((np.abs(d)<r*2.4+1).all(1)&(True if msk is None else msk)); 
    if len(j): e=np.linalg.norm(d[j],axis=1)/r*(1+.40*vnoise(p[j],1.1/r,seed)+.18*vnoise(p[j],2.6/r,seed+1)); m=1-ss(.72,1.12,e); c.col[j]+=(np.array(rgb(*col))-c.col[j])*(m*a*(.8+.3*vnoise(p[j],1/1.2,7)))[:,None]
r2=np.random.default_rng(77)
for m_,cnt,rr in ((f*(z>1660)*(1-nose)*(1-L['up'])*(.25+ss(1712,1725,z)+ss(52,66,as_)),70,(1.0,4.2)),(NAPE*1.,26,(1.,3.2)),(HAND*ss(-.1,.5,(n@np.array([.55,-.0,.80],'f4'))),44,(.9,3.1)),(ARM*ss(-.1,.6,g.ax*0+(n[:,2]*.6+sg*n[:,0]*.55)),60,(1.1,4.4))):
    if m_.max()<=0: continue
    w=m_*c.flat(c.area); cs=np.cumsum(w,dtype='f8'); k=np.minimum(np.searchsorted(cs,r2.uniform(0,cs[-1],cnt)),len(w)-1)
    for i_ in k: spot(p[i_],r2.uniform(*rr)*r2.uniform(.6,1),r2.uniform(.20,.50),((122,80,58),(134,90,66),(108,68,50))[r2.integers(3)],int(r2.integers(900)),m_>0)
for q,r,a in (((-37.0,-143,1657.5),1.35,.85),((20.5,-158,1668),1.0,.75),((56,-122,1702),1.2,.7)): spot(q,r,a,(66,34,26),5,FACE)
line(x,z,[(37,1712),(41,1718),(46,1723.5)],.7,.20,(204,164,142),.22,(.3,.3),f,lip=.1)          # old scar over the left brow
log('spots')
# ---------------------------------------------------------------- lips, mouth line (mostly under the moustache)
lp=g.lip*HEAD; up=lp*(z>g.mz(x)); lo=lp*(z<=g.mz(x)); c.mix(up,rgb(156,94,83),.8); c.mix(lo,rgb(168,102,91),.85); vl=vnoise(np.c_[x*1.15,z*.12,y*.1],1,41); c.col*=(1-.16*lp*np.clip(vl,-.3,1))[:,None]; c.h-=.25*lp*np.clip(vl,0,1); c.mix(HEAD*np.exp(-(g.mline/.9)**2),rgb(70,28,24),.9)
# ---------------------------------------------------------------- soft occlusion, nostrils
o=np.clip(1-ao,0,1)**1.1; c.col*=1-o[:,None]*np.array([.46,.56,.58],'f4'); nz=c.flat(cv2.GaussianBlur(c.img(g.nost),(0,0),3.2)); c.mix(HEAD*ss(.15,.75,nz),rgb(112,58,48),.6); c.mix(HEAD*ss(.55,.97,nz),rgb(48,20,16),.95); c.h-=.5*HEAD*g.nost
# ---------------------------------------------------------------- hands: structure from head A, then age, sun, work
b0=c.col.copy(); h0=c.h.copy(); exec(open(A+'/src/hands.py').read()); k=HAND
if k.any():
    c.h[k]=h0[k]+(c.h[k]-h0[k])*1.9; e=c.col[k]; e=e*np.array([.86,.84,.82],'f4'); c.col[k]=e
    side='l'; hw=bh('hand_l'); mc=[bh(f'{q}_01_l') for q in FN[1:]]; ax1=unit(mc[1]-hw); ac=unit(mc[0]-mc[3]); dors=unit(np.cross(ax1,ac)); dors=dors if (n[(nl>.6)&k].mean(0)@dors)>0 else -dors; bk=ss(-.05,.5,n[k]@dors); u=(p[k]-hw)@ax1; v=(p[k]-hw)@unit(ac-(ac@ax1)*ax1); q2=np.c_[v,u]; ci=np.flatnonzero(k)
    c.col[ci]+=(rgb(146,102,80)-c.col[ci])*(bk*.42*(.8+.5*n2[k]))[:,None]
    for a_,sp,sd in ((.75,3.1,21),(-.70,3.5,23),(1.55,4.6,25)): w=furrows(q2,a_,sp,sd)*bk*(.5+.5*ss(-.3,.4,n3[k])); c.col[ci]*=(1-.04*w)[:,None]; c.h[ci]-=.06*w
    Lh=np.linalg.norm(mc[1]-hw); v2=v/Lh; u2=u/Lh
    for pts,w_ in (([(-.10,-.16),(.12,-.13),(.34,-.18),(.58,-.09),(.84,-.05)],2.5),([(.34,-.18),(.52,-.29),(.78,-.31)],2.1),([(-.08,.10),(.14,.14),(.38,.11),(.62,.19),(.86,.17)],2.4),([(.38,.11),(.54,.04),(.70,.045),(.86,.06)],1.9),([(.14,-.13),(.26,-.01),(.38,.10)],1.8)): d,t_=dcurve(u2*Lh+1.4*vnoise(p[k],1/11,93),v2*Lh+1.4*vnoise(p[k],1/9,95),np.array(pts)*Lh); w=np.exp(-(d/w_)**2)*bk*ss(0,.12,t_)*(1-ss(.85,1,t_)); c.h[ci]+=.85*w; c.col[ci]+=(rgb(126,92,84)-c.col[ci])*(.30*w)[:,None]
    dirt=np.exp(-((c.flat(c.img(nl))[k]-.42)/.16)**2); c.col[ci]+=(rgb(92,54,40)-c.col[ci])*(.35*dirt)[:,None]
f=hd; log('hands')
# the brown of the hand runs out over the wrist: gain between the two sides of the joint, spread over the last third of the forearm
if ARM.any() and HAND.any():
    e=bh('lowerarm_l'); w_=bh('hand_l'); d=unit(w_-e); L_=np.linalg.norm(w_-e); al=((p-e)@d)/L_; wide=np.abs(al-1)<.10; dz=ss(-.35,.35,n[:,2]*.6+sg*n[:,0]*.4); g_=[]
    for t_ in (0,1): q=(dz>.5)==bool(t_); a_,h_=c.col[ARM&wide&q],c.col[HAND&wide&q]; g_.append(np.clip(np.median(h_,0)/np.median(a_,0),.6,1.4) if len(a_)>50 and len(h_)>50 else np.ones(3)); print('wrist gain',t_,len(a_),len(h_),g_[-1].round(2))
    G_=g_[0][None]*(1-dz[:,None])+g_[1][None]*dz[:,None]; k_=(.5*ss(.62,1.0,al)*ARM)[:,None]; c.col*=G_**k_; k_=(-.5*(1-ss(1.0,1.30,al))*HAND)[:,None]; c.col*=G_**k_
# forearm: veins and long pale hairs
if ARM.any():
    e=bh('lowerarm_l'); w_=bh('hand_l'); d=unit(w_-e); q=p-e; al=q@d; L_=np.linalg.norm(w_-e); r_=q-al[:,None]*d; ref=unit(np.array([0,-1.,.25])-d*(np.array([0,-1.,.25])@d)); lt=np.cross(d,ref); an=np.arctan2(r_@lt,r_@ref)*38; m=ARM.astype('f4')
    for pts,ww in (([(-20,14),(40,20),(95,10),(150,16),(220,8)],3.0),([(-20,-22),(50,-16),(110,-26),(170,-18),(230,-20)],2.6),([(95,10),(125,-6),(170,-18)],2.2)): dd,t_=dcurve(al+2*vnoise(p,1/14,97),an+3*vnoise(p,1/17,99),pts); w=np.exp(-(dd/ww)**2)*m*ss(0,.1,t_)*(1-ss(.9,1,t_)); c.h+=.65*w; c.mix(w,rgb(136,98,84),.22)
    FA=m*ss(-.5,.5,n[:,2]*.5+sg*n[:,0]*.6); da=g.dir_arm(); qk,k=c.seeds(FA*.050,rng); wh=np.array([(226,214,196),(206,192,172),(180,160,136)],'f4')/255; c.strokes(qk,da[k],rng.uniform(7,16,len(k)),wh[rng.integers(3,size=len(k))],.22*rng.uniform(.5,1.4,len(k)),rng,K=6,jit=.3,bend=rng.normal(0,.5,len(k)),wide=.8,hh=.03)
# ---------------------------------------------------------------- white hair on the skin: stubble above the beard line, roots under beard, brows and hair
BL=np.array([(0,1650),(10,1655),(18,1661),(26,1654),(36,1647),(48,1651),(58,1661),(68,1674),(78,1688),(88,1700),(96,1712),(104,1720),(150,1720)],float); bl=np.interp(as_,BL[:,0],BL[:,1]); under=HEAD*ss(6,-9,z-bl+3.0*n4)*(as_<118)*(1-g.earm); tem=HEAD*ss(70,84,as_)*ss(1690,1704,z)*(1-g.earm); wh=[(236,228,212),(220,210,192),(200,186,166),(178,160,140)]
def pal(cols,w,k,jit=.05): cols=np.array(cols,'f4')/255; i=rng.choice(len(cols),k,p=np.array(w)/sum(w)); return np.clip(cols[i]*(1+rng.normal(0,jit,(k,1)).astype('f4')),0,1)
c.mix(np.maximum(under,tem*.8),rgb(186,163,143),.55); mo=ss(1630,1640,z)*(1-ss(30,44,as_)); tem=tem*(1-ss(86,92,as_)); db=np.stack([sg*(.18+.75*mo*ss(0,8,as_)),-.15*np.ones(len(x),'f4'),-1+.35*mo],1).astype('f4'); ds=np.stack([0*x,.40+0*x,-1+0*x],1).astype('f4')
for m_,d_ in ((under,db),(tem,ds)): q,k=c.seeds(m_*.95,rng); c.strokes(q,d_[k],rng.uniform(3,6,len(k)),pal(wh,[3,4,3,1.5],len(k)),.62,rng,K=5,jit=.35,bend=rng.normal(0,.6,len(k)),hh=.10)
st=HEAD*ss(17,1,z-bl)*(z>bl-2)*(as_<100)*(1-g.earm)*(1-nose); q,k=c.seeds(st*.30,rng); c.strokes(q,db[k],rng.uniform(.8,2.0,len(k)),pal(wh,[4,3,2,1],len(k)),.55*rng.uniform(.5,1.4,len(k)),rng,K=2,jit=.6,hh=.06)
bx=[8.5,14,20,28,35,41,46,49.5,52]; bz=[1706.6,1708.0,1709.4,1710.8,1711.6,1711.4,1709.8,1707.6,1705.6]; dz=(z-np.interp(ax,bx,bz)); br=f*np.exp(-(dz/4.6)**4)*ss(6,13,ax)*(1-ss(48,55,ax)); c.mix(br,rgb(168,136,115),.30); dd=np.zeros_like(p); dd[:,0]=sg*.8; dd[:,2]=np.interp(ax,[8,20,35,52],[.9,.5,.1,-.4]); q,k=c.seeds(br*.5,rng); c.strokes(q,dd[k],rng.uniform(4,8,len(k)),pal(wh,[4,4,2,1],len(k)),.42,rng,K=5,jit=.3,hh=.1)
log('white hair')
# ---------------------------------------------------------------- write: colour with dilated borders, object space normals of this figure with the relief
col=np.clip(c.col,0,1); im=c.img(col); ii=ndi.distance_transform_edt(~c.valid,return_distances=False,return_indices=True); im=im[ii[0],ii[1]]; cv2.imwrite(A+'/wip/skin_raw.png',(cv2.resize(im,(1024,1024),interpolation=cv2.INTER_AREA)[:,:,::-1]*255+.5).astype('u1'))
H=c.img(c.h)[ii[0],ii[1]]; H=cv2.GaussianBlur(H,(0,0),.7); hu,hv=np.gradient(H,axis=1),np.gradient(H,axis=0); a=(c.Qu**2).sum(2); b=(c.Qu*c.Qv).sum(2); d=(c.Qv**2).sum(2); det=np.maximum(a*d-b*b,1e-6); gu=(d[...,None]*c.Qu-b[...,None]*c.Qv)/det[...,None]; gv=(a[...,None]*c.Qv-b[...,None]*c.Qu)/det[...,None]; gr=(hu[...,None]*gu+hv[...,None]*gv); l=np.linalg.norm(gr,axis=2,keepdims=True); gr*=np.minimum(1,1.3/np.maximum(l,1e-6)); np.savez(A+'/wip/skin_n.npz',grad=gr.astype('f2'),valid=c.valid)
hs=np.flatnonzero(HEAD); np.savez(A+'/wip/skin_pts.npz',pA=p[hs],q=c.q[hs]/1000,area=c.flat(c.area)[hs],s=s_[hs],bl=(z-bl)[hs]); log('done')
