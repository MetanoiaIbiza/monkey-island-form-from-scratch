# skin.py : paints the skin of Bruno (2048 texels, own picture layout, reduced to 1024 at the end). tools and region numbers from hero/heads/A (mm on head A), colours, lines, stubble and paint are his own. Everything is computed.
# -> tex/skin.png and tex/skin_m.png (phone, stronger drawn brows), wip/skin_n.npz (relief for the normal map bake), wip/skin_pts.npz (what the hair needs)
import sys, os, math; sys.dont_write_bytecode=True; from paths import S,A
from paint import *; from regions import *; import brows; T0=time.time(); rng=np.random.default_rng(41); c=Canvas(); g=Regions(c); p,n,x,y,z,ax,s_,as_=c.p,c.n,c.x,c.y,c.z_,g.ax,g.s,g.as_; sg=np.sign(x)
def log(*a): print(f'{time.time()-T0:5.1f}s',*a,flush=True)
HEAD=c.isl==1; HAND=c.isl==3; ARM=c.ch==2; NECK=c.ch==1; NAPE=(c.ch==5)|(c.ch==6); FACE=HEAD&(y<-60); f=FACE.astype('f4'); hd=f
ao=np.ones(len(x),'f4')
if os.path.exists(A+'/wip/skin_ao.npy'): ao=np.clip(c.flat(cv2.resize(np.load(A+'/wip/skin_ao.npy').astype('f4'),(R,R),interpolation=cv2.INTER_LINEAR)),0,1)
n1,n2,n3,n4=fbm(p,1/28,3,1),fbm(p,1/9,2,5),fbm(p,1/2.6,2,9),fbm(p,1/16,3,14)
# ---------------------------------------------------------------- olive skin, tanned by standing outside all day
c.col[:]=rgb(194,143,110); c.col*=1+(.038*n1+.030*n2+.024*n3)[:,None]; c.col[:,0]+=.012*n2; c.col[:,1]-=.013*fbm(p,1/7,2,21); c.mix(ss(.05,.55,n4),rgb(178,122,90),.30); c.mix(ss(.05,.6,-n4),rgb(208,160,126),.26)
c.mix(f*ss(1716,1746,z),rgb(202,156,124),.55)                                              # the beret keeps the upper forehead paler
c.mix(f*ss(48,74,as_),rgb(180,126,94),.40); c.mix(np.maximum((NAPE|NECK).astype('f4'),HEAD*np.maximum(ss(88,112,as_)*(1-ss(1712,1730,z)),1-ss(1572,1592,z))*(1-g.earm)),rgb(180,124,92),.60)
for sx in (-1,1):
    k=f*(x*sx>0); c.mix(f*c.blob((sx*44,-138,1674),(18,30,13))*(.80+.7*n2),rgb(196,108,84),.50); c.mix(f*c.blob((sx*52,-114,1650),(20,36,26)),rgb(168,114,88),.40)      # red on the cheekbone, shade in the hollow under it
    c.mix(f*c.blob((sx*30,-148,1702),(18,16,10)),rgb(168,106,86),.55); c.mix(f*c.blob((sx*31,-147,1684),(17,12,6.5)),rgb(150,92,86),.62); c.mix(f*c.blob((sx*20,-150,1695),(7,12,10)),rgb(140,82,70),.55); c.mix(f*c.blob((sx*46,-140,1699),(9,14,8)),rgb(178,120,96),.4)
c.mix(f*c.blob((0,-184,1659),(13,18,11)),rgb(204,112,88),.70); c.mix(f*c.blob((0,-176,1674),(8,18,18)),rgb(200,128,98),.50); c.mix(f*c.blob((0,-187,1664),(5,10,6)),rgb(222,152,126),.35)
for sx in (-1,1): c.mix(f*c.blob((sx*14,-166,1656),(6.5,12,8)),rgb(182,88,70),.60)
c.mix(HEAD*g.earm,rgb(200,114,92),.62); c.mix(HEAD*g.earm*(1-ss(1652,1666,z)),rgb(208,110,92),.5); c.mix(HEAD*g.earm*ss(1698,1708,z),rgb(204,108,86),.45)
log('base')
# ---------------------------------------------------------------- lids: tired, a little violet, wet rims
L=g.lid; c.mix(HEAD*L['up'],rgb(156,98,84),.60); c.mix(HEAD*np.exp(-(L['fold']/1.3)**2)*L['side_up'],rgb(96,52,44),.60); c.h-=.45*HEAD*np.exp(-(L['fold']/1.0)**2)*L['side_up']
c.mix(HEAD*L['water'],rgb(226,150,134),.92); c.mix(HEAD*np.exp(-(L['caruncle']/2.0)**2),rgb(206,104,92),.8); c.mix(HEAD*L['lash_band'],rgb(92,54,46),.60); c.mix(HEAD*L['lash_up'],rgb(42,27,24),.72); c.mix(HEAD*L['lash_lo'],rgb(122,72,62),.40)
wob=1.1*vnoise(p,1/8,31)+.5*vnoise(p,1/3.1,37)
def line(px,py,pts,w,a,col=(104,58,42),hd=.5,fade=(.15,.15),mask=1,lip=.40,tone=.45):
    """wrinkle: dark groove, soft shade around it, raised rims that catch the light. w half width mm, hd depth mm"""
    q=np.asarray(pts,float); mk_=np.zeros(len(px),'f4')+mask; j=np.flatnonzero((mk_>.01)&(px>q[:,0].min()-12)&(px<q[:,0].max()+12)&(py>q[:,1].min()-12)&(py<q[:,1].max()+12))
    if not len(j): return
    d,t=dcurve(px[j]+wob[j]*.55,py[j]+wob[j]*.55,pts); e=ss(0,fade[0],t)*(1-ss(1-fade[1],1,t))*mk_[j]*(1+.35*vnoise(p[j],1/7,33)); w_=w*(.75+.35*e); m=np.exp(-(d/w_)**2)*e; C_=np.array(rgb(*col)); c.col[j]+=(C_-c.col[j])*np.clip(m*a+np.exp(-(d/(w_*3.2))**2)*e*a*tone*.5,0,1)[:,None]
    r=np.exp(-((d-2.9*w_)/(1.5*w_))**2)*e; c.col[j]*=(1+.075*a*2*r)[:,None]; c.h[j]+=hd*(-np.exp(-(d/(w_*1.15))**2)*e+lip*r)
W1=(.75+.35*vnoise(p,1/12,77)).clip(.30,1.2)*f; LC=(116,66,48)
# forehead (more on the side of the raised brow), the two lines of the arguer between the brows
for pts,w,a,h_ in (([(-46,1721.0),(-33,1724.6),(-20,1723.8),(-9,1721.0),(0,1720.2),(10,1721.8),(22,1725.4),(34,1726.6),(47,1722.4),(56,1715)],1.0,.31,.52),([(-42,1731.8),(-28,1734.0),(-14,1732.6),(-2,1730.8),(9,1731.8),(23,1735.4),(37,1735.6),(50,1730.4)],.95,.28,.46),([(-24,1742.0),(-8,1740.4),(6,1740.6),(20,1743.6),(36,1743.0),(48,1738)],.9,.25,.40),([(12,1729.4),(24,1731.0),(36,1730.4)],.6,.20,.25)): line(x,z,pts,w,a,LC,h_,(.18,.18),W1)
line(x,z,[(-4.6,1701),(-5.8,1707),(-7.2,1713),(-6.8,1719)],1.15,.58,LC,.95,(.12,.35),f); line(x,z,[(5.2,1700),(6.4,1706),(8.4,1712.6),(8.8,1718)],1.0,.48,LC,.80,(.12,.35),f); line(x,z,[(-8,1699.0),(-3,1697.6),(3,1697.4),(8,1698.8)],.9,.30,LC,.45,(.25,.25),f)
for sx in (-1,1):
    k=f*(x*sx>0); a=ax; o=.8*(sx<0)
    for q,w,al,h_ in (([(46.5,1696.6),(52,1700.0),(58,1705.0),(63,1711)],.65,.15,.20),([(46.8,1694.6),(53.5,1695.8),(61,1698.2),(68,1702)],.70,.19,.25),([(46.8,1692.8),(54,1691.6),(62,1691.0),(69,1692.6)],.70,.17,.23),([(46.0,1691.0),(52,1687.4),(59,1684.0),(65,1682.0)],.60,.13,.17)): line(a,z+o,q,w,al,LC,h_,(.10,.35),k)          # laughing and squinting lines
    line(a,z,[(16.8,1692.0),(20.5,1686.4),(27,1682.6),(34,1681.2),(41,1683.2),(46,1687.4)],1.05,.42,(122,66,58),.62,(.12,.20),k); line(a,z,[(18.5,1686.6),(23,1680.2),(30,1676.0),(38,1675.4),(46,1678.8)],.95,.28,(128,72,60),.42,(.18,.25),k)          # bags of short nights
    line(a,z,[(15.8,1668.5),(20.4,1660),(26.0,1650.5),(30.6,1641),(32.8,1630)],1.45,.38,(118,64,50),1.15,(.05,.35),k); line(a,z,[(16.9,1665.8),(18.9,1661.2),(18.4,1656.2),(15.4,1653)],.85,.46,(118,58,46),.42,(.1,.2),k)
    line(a,z,[(47,1674),(49.5,1662),(48.5,1650),(44.5,1638),(40.5,1629)],1.6,.07,LC,.34,(.2,.3),k); line(a,z,[(56,1678),(58,1664),(56.5,1650),(52.5,1637)],1.2,.05,LC,.18,(.25,.3),k)              # the furrows of a thin cheek
    kk=HEAD*(x*sx>0); line(as_,z,[(84,1714),(82.5,1700),(83.5,1688),(81.5,1676)],.8,.11,LC,.2,(.3,.3),kk)
log('lines')
def furrows(q,ang,sp,seed):
    """family of slightly irregular parallel furrows on the unrolled surface coordinates q (n,2)"""
    ca,sa=math.cos(ang),math.sin(ang); u=q[:,0]*ca+q[:,1]*sa+sp*.55*vnoise(np.c_[q*.9,np.zeros(len(q))],1/(sp*2.6),seed); w=np.abs(((u/sp)%1)-.5)*2; return np.exp(-((1-w)*sp/.42)**2).astype('f4')
uv_=np.c_[s_,z]; back=ss(-40,10,y); nk=(NAPE|NECK).astype('f4')
for a_,sp,sd in ((.62,9,3),(-.60,10,5)): v=furrows(uv_,a_,sp,sd)*nk*back*(.3+.6*ss(-.25,.45,n2)); c.mix(v,rgb(130,78,58),.16); c.h-=.35*v
for q,al,h_ in (([(-52,1580),(-34,1570),(-14,1565.5),(6,1565),(28,1568.5),(50,1579)],.20,.30),([(-46,1561),(-26,1552.5),(-4,1549),(18,1550.5),(44,1560)],.15,.24)): line(x,z,q,1.5,al,LC,h_,(.30,.30),NECK*(y<-20))
rg=1-np.abs(vnoise(p,1/1.7,61)); rg2=1-np.abs(vnoise(p,1/3.4,62)); c.h-=(HEAD|NECK|ARM|HAND)*(.045*ss(.80,1,rg)+.050*ss(.84,1,rg2)); c.mix((HEAD|NECK|ARM)*ss(.86,1,rg2),rgb(150,94,72),.10)
# ---------------------------------------------------------------- pores, fine red veins, freckles, two moles
def dots(dens,rmin,rmax,mask,seed):
    r=np.random.default_rng(seed); im=np.zeros((R,R),'f4'); q,k=c.seeds(dens*mask,r)
    for sg_ in np.linspace(rmin,rmax,4): j=r.random(len(q))<.25; w=np.zeros((R,R),'f4'); np.add.at(w,(np.clip(q[j,1].round().astype(int),0,R-1),np.clip(q[j,0].round().astype(int),0,R-1)),r.uniform(.5,1,j.sum()).astype('f4')); im+=cv2.GaussianBlur(w,(0,0),float(sg_))*2*np.pi*sg_*sg_
    return np.clip(c.flat(im),0,1.4)
nose=f*np.clip(c.blob((0,-182,1664),(16,24,20)),0,1); pz=f*(.30+.7*np.clip(1.2*c.blob((0,-180,1668),(20,26,22))+c.blob((40,-140,1666),(18,30,18))+c.blob((-40,-140,1666),(18,30,18)),0,1))
po=dots(np.full(len(x),1.0,'f4'),.6,1.05,pz,3); c.mul(po*pz,(.94,.90,.88)); c.h-=.10*po*pz; po=dots(np.full(len(x),.40,'f4'),1.0,1.5,nose,5); c.mul(po*nose,(.93,.86,.84)); c.h-=.14*po*nose
rz=f*np.clip(c.blob((0,-180,1662),(17,24,15))+c.blob((42,-140,1672),(15,26,11))+c.blob((-42,-140,1672),(15,26,11)),0,1); q,k=c.seeds(rz*.030,rng); c.strokes(q,rng.normal(0,1,(len(k),3)),rng.uniform(3,7,len(k)),np.tile(rgb(164,58,54),(len(k),1)),.26*rng.uniform(.5,1.3,len(k)),rng,K=8,jit=.5,bend=rng.normal(0,2.2,len(k)),wide=.9)
def spot(ctr,r,a,col=(112,62,40),seed=0,msk=None):
    d=p-np.array(ctr,'f4'); j=np.flatnonzero((np.abs(d)<r*2.4+1).all(1)&(True if msk is None else msk)); 
    if len(j): e=np.linalg.norm(d[j],axis=1)/r*(1+.40*vnoise(p[j],1.1/r,seed)+.18*vnoise(p[j],2.6/r,seed+1)); m=1-ss(.72,1.12,e); c.col[j]+=(np.array(rgb(*col))-c.col[j])*(m*a*(.8+.3*vnoise(p[j],1/1.2,7)))[:,None]
r2=np.random.default_rng(77)
for m_,cnt,rr in ((f*(z>1660)*(1-nose)*(1-L['up'])*(.3+ss(1712,1725,z)),34,(.6,1.8)),(NAPE*1.,14,(.8,2.4)),(HAND*ss(-.1,.5,(n@np.array([.55,-.0,.80],'f4'))),16,(.7,1.8)),(ARM*1.,10,(.8,2.0))):
    if m_.max()<=0: continue
    w=m_*c.flat(c.area); cs=np.cumsum(w,dtype='f8'); k=np.minimum(np.searchsorted(cs,r2.uniform(0,cs[-1],cnt)),len(w)-1)
    for i_ in k: spot(p[i_],r2.uniform(*rr),r2.uniform(.18,.42),((134,80,54),(146,90,62))[r2.integers(2)],int(r2.integers(900)),m_>0)
for q,r,a in (((-38.5,-143,1660),1.2,.85),((51,-124,1690),1.0,.7)): spot(q,r,a,(72,40,32),5,FACE)
log('spots')
# ---------------------------------------------------------------- lips
lp=g.lip*HEAD; up=lp*(z>g.mz(x)); lo=lp*(z<=g.mz(x)); c.mix(up,rgb(158,94,80),.74); c.mix(lo,rgb(178,108,92),.74); vl=vnoise(np.c_[x*1.15,z*.12,y*.1],1,41); c.col*=(1-.12*lp*np.clip(vl,-.3,1))[:,None]; c.h-=.20*lp*np.clip(vl,0,1); c.mix(HEAD*c.blob((0,-165,1629),(11,14,2.6)),rgb(214,142,126),.45); c.mix(HEAD*np.exp(-(g.mline/1.1)**2),rgb(128,56,50),.85)
# ---------------------------------------------------------------- soft occlusion, nostrils
o=np.clip(1-ao,0,1)**1.1; c.col*=1-o[:,None]*np.array([.42,.52,.54],'f4'); nz=c.flat(cv2.GaussianBlur(c.img(g.nost),(0,0),3.2)); c.mix(HEAD*ss(.15,.75,nz),rgb(118,54,44),.6); c.mix(HEAD*ss(.55,.97,nz),rgb(46,20,17),.95); c.h-=.5*HEAD*g.nost
# ---------------------------------------------------------------- hands, then the wrists take over their colour
exec(open(A+'/src/hands.py').read()); hk=HAND; e=c.col[hk]*np.array([.955,.935,.925],'f4'); c.col[hk]=e; f=hd; log('hands')
if ARM.any() and HAND.any():
    e=bh('lowerarm_l'); w_=bh('hand_l'); d=unit(w_-e); L_=np.linalg.norm(w_-e); al=((p-e)@d)/L_; wide=np.abs(al-1)<.10; dz=ss(-.35,.35,n[:,2]*.6+sg*n[:,0]*.4); g_=[]
    for t_ in (0,1): q=(dz>.5)==bool(t_); a_,h_=c.col[ARM&wide&q],c.col[HAND&wide&q]; g_.append(np.clip(np.median(h_,0)/np.median(a_,0),.6,1.4) if len(a_)>50 and len(h_)>50 else np.ones(3)); print('wrist gain',t_,len(a_),len(h_),g_[-1].round(2))
    G_=g_[0][None]*(1-dz[:,None])+g_[1][None]*dz[:,None]; k_=(.5*ss(.62,1.0,al)*ARM)[:,None]; c.col*=G_**k_; k_=(-.5*(1-ss(1.0,1.30,al))*HAND)[:,None]; c.col*=G_**k_
    ref=unit(np.array([0,-1.,.25])-d*(np.array([0,-1.,.25])@d)); FA=ARM*ss(-.5,.5,n[:,2]*.5+sg*n[:,0]*.6); da=g.dir_arm(); qk,k=c.seeds(FA*.055,rng); wh=np.array([(64,46,36),(84,60,46),(50,36,30)],'f4')/255; c.strokes(qk,da[k],rng.uniform(6,14,len(k)),wh[rng.integers(3,size=len(k))],.34*rng.uniform(.5,1.4,len(k)),rng,K=6,jit=.3,bend=rng.normal(0,.5,len(k)),wide=.8,hh=.03)
# ---------------------------------------------------------------- dark hair on the skin: stubble, shade under moustache, chin beard, brows and hair
dk=[(44,33,29),(60,45,38),(34,26,24),(86,68,58),(128,118,110)]
def pal(cols,w,k,jit=.05): cols=np.array(cols,'f4')/255; i=rng.choice(len(cols),k,p=np.array(w)/sum(w)); return np.clip(cols[i]*(1+rng.normal(0,jit,(k,1)).astype('f4')),0,1)
BL=np.array([(0,1650),(10,1655),(18,1658),(26,1650),(36,1641),(48,1641),(58,1648),(68,1660),(78,1676),(88,1692),(96,1706),(104,1720),(150,1720)],float); bl=np.interp(as_,BL[:,0],BL[:,1])
mzx=g.mz(x); mou=HEAD*ss(0,3.5,z-mzx-3.0)*(1-ss(1649,1656.5,z+.10*as_+1.5*n3))*(1-ss(18,33,as_+2.5*n4))*(1-g.lip); mid_=HEAD*np.exp(-(x/5.5)**4)*ss(0,1.6,z-mzx-2.6)*(1-ss(1652,1658,z+1.2*n3))*(1-g.lip); mou=np.maximum(mou,mid_); goat=HEAD*np.exp(-np.abs(x/(12.5+.10*np.maximum(1618-z,0)))**3.2)*ss(1582,1592,z)*(1-ss(1621,1626,z))*(y<-90); soul=HEAD*np.exp(-(x/5.0)**2)*ss(1618,1622,z)*(1-ss(1627,1630,z))*(1-g.lip)
stub=np.clip((HEAD|NECK)*ss(5,-10,z-bl+3.2*n4)*ss(122,97,as_+4.5*n4+2.2*n3)*(1-g.earm)*ss(1556,1584,z+.12*(y+110))*(1-g.lip)*(1-ss(.1,.4,g.nost)),0,1)
stub=stub*np.where(NECK,.50,1.).astype('f4'); c.mix(stub,rgb(134,108,96),.36*1.0); c.mix(np.clip(.78*mou+goat+soul,0,1),rgb(96,71,60),.60)
db=np.stack([sg*(.18+.75*mou*ss(0,8,as_)),-.15*np.ones(len(x),'f4'),-1+.35*mou],1).astype('f4')
sn=np.where(NECK,.40,1.).astype('f4'); q,k=c.seeds(stub*.62*sn,rng); c.strokes(q,db[k],rng.uniform(.8,1.9,len(k)),pal(dk,[4,4,3,2,1.2],len(k)),.58*sn[k]*rng.uniform(.4,1.3,len(k)),rng,K=2,jit=.55,hh=.05)        # few and faint ones on the neck: it has less room in the picture, there they turn into blots
q,k=c.seeds(np.clip(mou+goat+soul,0,1)*1.1,rng); c.strokes(q,db[k],rng.uniform(2.5,5,len(k)),pal(dk,[4,4,3,2,.6],len(k)),.62,rng,K=5,jit=.35,bend=rng.normal(0,.6,len(k)),hh=.09)
# hair line under beret and locks: dark roots, so that no bright skin shines through
HL=np.array([(0,1757),(20,1757),(40,1754),(56,1748),(64,1739),(70,1728),(74,1716),(80,1707),(88,1701),(97,1698),(126,1696)],float); hl=np.interp(as_,HL[:,0],HL[:,1]); inh=np.where(as_<126,ss(-5.5,4.5,z-hl+2.6*n4+1.6*n3),0)*HEAD*(1-g.earm); behind=(HEAD|NAPE)*ss(0,7,as_+2*n4-np.interp(z,[1600,1640,1662,1688,1700,1724],[166,158,150,142,120,103]))*(1-g.earm)*ss(1606,1618,z+3*n4); sc=np.maximum(inh,behind)
c.mix(sc,rgb(58,43,36),.84); q,k=c.seeds(sc*.62+HEAD*(1-sc)*ss(-11,-1,z-hl)*(as_<78)*(as_>46)*.26,rng); hc=[(40,29,24),(58,43,35),(30,22,19),(84,64,52),(108,86,70)]; c.strokes(q,np.stack([0*x,.62+0*x,-1+0*x],1).astype('f4')[k],rng.uniform(5,12,len(k)),pal(hc,[4,4,3,2.4,1.2],len(k)),.62,rng,K=6,jit=.22,hh=.06)
# brows: roots of single hairs, the card hairs stand on top
BK=[(78,57,45),(98,73,57),(62,46,37),(118,90,70),(132,118,104)]
for sx in (1,-1):
    bx,bz=BROW[sx]; bz=np.array(bz)+(1.0 if sx>0 else .6); xi,xo=bx[0]-1.0,bx[-1]+3; tb=np.clip((ax-xi)/(xo-xi),0,1); k=f*(x*sx>0); th=np.interp(tb,*BTH)*1.10; zc=np.interp(ax,bx,bz); dz=(z-zc)/th; br=k*np.exp(-np.abs(dz)**2.4)*ss(xi-2,xi+7,ax+1.4*n3)*(1-ss(xo-5,xo+1,ax)); c.mix(br,rgb(134,98,78),.34); an=np.radians(np.interp(tb,[0,.13,.26,.44,.61,.77,.92],[78,50,26,8,-6,-22,-36])-22*np.clip(dz,-1.4,1.4)); d=np.zeros_like(p); d[:,0]=sx*np.cos(an); d[:,2]=np.sin(an); q,j=c.seeds(br*1.15,rng); c.strokes(q,d[j],rng.uniform(3.5,7,len(j)),pal(BK,[4,5,3,1.6,.4],len(j)),.55,rng,K=5,jit=.22,bend=rng.normal(0,.35,len(j)),hh=.09)
log('dark hair')
# ---------------------------------------------------------------- paint: nails, finger tips, palm edge, a smear on the cheekbone where he rubbed his eye
PAINT=dict(blue=(38,66,140),sky=(120,160,190),ochre=(190,128,44),red=(176,48,34),white=(226,220,206),green=(70,104,62),violet=(98,62,112)); PM=np.zeros(len(x),'f4')
def daub(m,col,a=.92,h=.10,sd=0,cut=(-.05,.22),fr=1/3.2): v=m*ss(cut[0],cut[1],fbm(p,fr,3,sd)+.9*(m-.55)); c.mix(v,rgb(*PAINT[col]),a); c.h[:]+=h*v; PM[:]=np.maximum(PM,v); return v
if HAND.any():
    tips=np.array([bh(f'{q}_03_l')*1.75-bh(f'{q}_02_l')*.75 for q in FN]); nl_=c.flat(c.img(nl)); near=np.linalg.norm(p[:,None]-tips[None],axis=2); own=near.argmin(1); d1=near.min(1)
    for i_,(cl,cl2,r_) in enumerate((('blue','white',9.5),('blue','sky',11),('red','ochre',9.5),('ochre','white',8.0),('green','sky',6.5))): m=HAND*(own==i_)*np.exp(-(d1/r_)**2.6); daub(m*.95,cl,.90,.10,200+i_,(.02,.30)); daub(m*.8,cl2,.85,.10,230+i_,(.30,.50),1/2.2)
    rim=HAND*np.exp(-((nl_-.40)/.17)**2)*(d1<13); mixc=np.array([PAINT['blue'],(54,44,58),(120,40,34),(96,72,44),(52,72,50)],'f4')/255; c.col+=(mixc[own]-c.col)*(.80*rim*(.7+.5*n3).clip(0,1))[:,None]          # paint under and round the nails
    J_=lambda q,k:bh(f'{q}_0{k}_l'); hw=bh('hand_l'); k5,k2,k3=J_('pinky',1),J_('index',1),J_('middle',1); up_=unit(np.cross(unit(k3-hw),unit(k2-k5))); up_=up_ if c.n[(nl>.6)&HAND].mean(0)@up_>0 else -up_; bk=HAND*ss(-.10,.40,c.n@up_); inner=HAND*ss(-.05,.45,-(c.n@up_))
    def wipe(c0,c1,L_,w_,col,a,sd,msk=None):                              # a wiped stroke of paint from c0 to c1: half length, half width (mm), streaks along the stroke
        d_=unit(c1-c0); q_=p-(c0+c1)/2; a_=q_@d_; b_=q_@unit(np.cross(d_,up_)); m=(bk if msk is None else msk)*np.exp(-(np.abs(a_)/L_)**2.6-(np.abs(b_+.010*a_**2)/w_)**2.4)*(np.linalg.norm(q_,axis=1)<L_*1.7); st=vnoise(np.c_[b_*1.25,a_*.10,0*a_],1,sd); v=m*ss(-.36,.20,st+1.4*(m-.58)); c.mix(v,rgb(*PAINT[col]),a); c.h[:]+=.08*v; PM[:]=np.maximum(PM,v)
    web=k2*.72+J_('thumb',2)*.28; wipe(web,web*.55+hw*.45,17,5.2,'blue',.82,251); wipe(web*.9+hw*.1,web*.45+hw*.55,9,2.3,'sky',.80,252)                         # crook of the thumb, where the brush lies
    wipe(k2,J_('index',2),10,3.4,'ochre',.80,253); wipe(J_('index',2),J_('index',3),7.5,3.2,'blue',.84,254); wipe(J_('middle',2),J_('middle',3),7,3.0,'red',.80,255); wipe(k3,J_('middle',2),7,2.3,'white',.78,256)
    wipe(J_('ring',1),J_('ring',2),9,2.9,'sky',.78,257); wipe(J_('pinky',2),J_('pinky',3),5.5,2.4,'ochre',.72,258); wipe(J_('thumb',2),J_('thumb',3),9,3.8,'blue',.80,259); wipe(J_('thumb',3)*.8+J_('thumb',2)*.2,J_('thumb',3)*1.5-J_('thumb',2)*.5,6,2.4,'white',.75,260)
    wipe(k5*.86+hw*.14,k5*.35+hw*.65,17,4.0,'sky',.74,261); wipe(k3*.62+hw*.38,k3*.2+hw*.8,10,2.6,'ochre',.70,262); wipe(J_('thumb',1)*.75+hw*.25,J_('thumb',2)*.8+hw*.2,14,5.5,'blue',.45,263,inner)
    for i_ in range(16): w_=rng.uniform(0,1); t_=hw+((k2-hw)*w_+(k5-hw)*(1-w_))*rng.uniform(.25,1.10); t_=p[np.argmin(np.linalg.norm(p-t_-up_*12,axis=1)+99*(1-(bk>.5)))]; spot(t_,rng.uniform(.6,1.5),.9,PAINT[('blue','sky','ochre','red','white','green')[i_%6]],270+i_,HAND)      # drops
u_=(x-50)*.86+(z-1672)*.51; v_=-(x-50)*.51+(z-1672)*.86; sm=f*np.exp(-(np.abs(u_)/8.2)**2.6-(np.abs(v_+.02*u_**2)/2.5)**2.4); st_=vnoise(np.c_[v_*1.5,u_*.10,0*u_],1,301); v=sm*ss(-.30,.25,st_+1.5*(sm-.62)); c.mix(v,rgb(54,82,136),.74); c.h+=.10*v; v=f*np.exp(-(np.abs(u_-2)/5)**2.6-(np.abs(v_-1.7)/.9)**2.4)*ss(-.2,.3,st_); c.mix(v,rgb(124,154,176),.62)
for q_,r_,cl in (((-26,-150,1735),1.5,'ochre'),((-29.5,-150,1731.5),.8,'ochre'),((57,-110,1660.5),.9,'blue')): spot(q_,r_,.95,PAINT[cl],9,FACE)
log('paint')
# ---------------------------------------------------------------- write: colour with dilated borders, relief of this figure
col=np.clip(c.col,0,1); im=c.img(col); ii=ndi.distance_transform_edt(~c.valid,return_distances=False,return_indices=True); im=im[ii[0],ii[1]]; im[2016:,2016:]=rgb(196,104,94); brows.write((cv2.resize(im,(1024,1024),interpolation=cv2.INTER_AREA)[:,:,::-1]*255+.5).astype('u1'))
H=c.img(c.h)[ii[0],ii[1]]; H=cv2.GaussianBlur(H,(0,0),.7); hu,hv=np.gradient(H,axis=1),np.gradient(H,axis=0); a=(c.Qu**2).sum(2); b=(c.Qu*c.Qv).sum(2); d=(c.Qv**2).sum(2); det=np.maximum(a*d-b*b,1e-6); gu=(d[...,None]*c.Qu-b[...,None]*c.Qv)/det[...,None]; gv=(a[...,None]*c.Qv-b[...,None]*c.Qu)/det[...,None]; gr=(hu[...,None]*gu+hv[...,None]*gv); l=np.linalg.norm(gr,axis=2,keepdims=True); gr*=np.minimum(1,1.3/np.maximum(l,1e-6)); gr[2010:,2010:]=0; np.savez(A+'/wip/skin_n.npz',grad=gr.astype('f2'),valid=c.valid)
hs=np.flatnonzero(HEAD); np.savez(A+'/wip/skin_pts.npz',pA=p[hs],q=c.q[hs]/1000,area=c.flat(c.area)[hs],s=s_[hs],bl=(z-bl)[hs]); log('done')
