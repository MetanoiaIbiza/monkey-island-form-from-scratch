# skin.py : paints Pepa's skin (2048 texels, own picture layout, reduced to 1024 at the end). places are named in mm on head A (same mesh, so they hold for her too), colours, lines, brows, hairline and spots are her own. Everything is computed.
# -> tex/skin.png, wip/skin_n.npz (relief for the normal map bake)
import sys, os, math; sys.dont_write_bytecode=True; from paths import S,A
from paint import *; from regions import *; from flow import HL, BUN, hairline; T0=time.time(); rng=np.random.default_rng(23); c=Canvas(); g=Regions(c); p,n,x,y,z,ax,s_,as_=c.p,c.n,c.x,c.y,c.z_,g.ax,g.s,g.as_; sg=np.sign(x)
def log(*a): print(f'{time.time()-T0:5.1f}s',*a,flush=True)
HEAD=c.isl==1; HAND=c.isl==3; ARM=c.ch==2; NECK=c.ch==1; NAPE=(c.ch==5)|(c.ch==6); ANK=c.ch==4; FACE=HEAD&(y<-60); f=FACE.astype('f4'); hd=f
ao=np.ones(len(x),'f4')
if os.path.exists(A+'/wip/skin_ao.npy'): ao=np.clip(c.flat(cv2.resize(np.load(A+'/wip/skin_ao.npy').astype('f4'),(R,R),interpolation=cv2.INTER_LINEAR)),0,1)
n1,n2,n3,n4=fbm(p,1/28,3,1),fbm(p,1/9,2,5),fbm(p,1/2.6,2,9),fbm(p,1/16,3,14); B=lambda q,r,pw=1.: c.blob(q,r,pw)
# ---------------------------------------------------------------- olive base with warm and cool islands
c.col[:]=rgb(190,142,110); c.col*=1+(.026*n1+.024*n2+.020*n3)[:,None]; c.col[:,0]+=.010*n2; c.col[:,1]-=.008*fbm(p,1/7,2,21); c.mix(ss(.05,.6,n4),rgb(178,126,94),.30); c.mix(ss(.05,.6,-n4),rgb(200,154,122),.24)
c.mix(f*ss(1706,1732,z),rgb(188,138,102),.45); c.mix((NAPE|NECK).astype('f4'),rgb(180,130,100),.45); c.mix(HEAD*(1-ss(1574,1600,z)),rgb(178,128,98),.5); c.mix(ANK.astype('f4'),rgb(192,146,116),.5)
for sx in (-1,1):
    c.mix(f*B((sx*44,-136,1664),(18,30,15))*(.86+.55*n2),rgb(208,112,88),.50); c.mix(f*B((sx*56,-114,1660),(20,32,20)),rgb(200,118,92),.34); c.mix(f*B((sx*36,-142,1672),(9,16,6)),rgb(214,150,120),.30)
    c.mix(f*B((sx*30,-148,1701),(17,16,8)),rgb(168,116,90),.42); c.mix(f*B((sx*30,-147,1683.5),(14,12,4.6)),rgb(156,104,86),.46); c.mix(f*B((sx*19,-150,1691),(5.5,12,8)),rgb(150,96,78),.46); c.mix(f*B((sx*33,-150,1711),(20,16,5)),rgb(200,150,116),.35)
    c.mix(f*B((sx*14,-166,1656),(6.2,12,7.5)),rgb(188,98,78),.50); c.mix(f*B((sx*26,-150,1640),(9,16,9)),rgb(196,146,116),.30)
c.mix(f*B((0,-184,1659),(13,18,10)),rgb(206,112,90),.62); c.mix(f*B((0,-176,1674),(7,18,16)),rgb(202,140,110),.45); c.mix(f*B((0,-162,1606),(17,18,11)),rgb(202,128,100),.42); c.mix(f*B((0,-162,1622),(13,18,4)),rgb(168,112,88),.36)
c.mix(HEAD*g.earm,rgb(200,116,92),.55); c.mix(HEAD*g.earm*(1-ss(1652,1666,z)),rgb(206,114,92),.5); c.mix(NECK*B((0,-120,1470),(60,80,40)),rgb(192,120,90),.45)
log('base')
# ---------------------------------------------------------------- lids: shadow in the fold, warm rim, wet line, dark root of the lashes
L=g.lid; c.mix(HEAD*L['up'],rgb(172,118,92),.55); c.mix(HEAD*np.exp(-(L['fold']/1.1)**2)*L['side_up'],rgb(110,62,46),.60); c.mix(HEAD*np.exp(-(L['fold']/3.2)**2)*L['side_up'],rgb(144,92,70),.36); c.h-=.35*HEAD*np.exp(-(L['fold']/.9)**2)*L['side_up']
c.mix(HEAD*L['water'],rgb(210,134,116),.85); c.mix(HEAD*np.exp(-(L['caruncle']/1.9)**2),rgb(204,112,98),.72); c.mix(HEAD*L['lash_band'],rgb(92,56,44),.52); c.mix(HEAD*L['lash_up'],rgb(38,24,20),.92); c.mix(HEAD*L['lash_lo'],rgb(110,66,52),.62); c.mix(HEAD*L['lash_ls'],rgb(66,42,33),.60)
wob=.8*vnoise(p,1/8,31)+.35*vnoise(p,1/3.1,37)
def line(px,py,pts,w,a,col=(120,70,50),hd=.3,fade=(.18,.22),mask=1,lip=.35,tone=.5):
    """soft line of the skin: darker groove, wide faint shade, raised rims. w half width mm, hd depth mm"""
    q=np.asarray(pts,float); mk_=np.zeros(len(px),'f4')+mask; j=np.flatnonzero((mk_>.01)&(px>q[:,0].min()-12)&(px<q[:,0].max()+12)&(py>q[:,1].min()-12)&(py<q[:,1].max()+12))
    if not len(j): return
    d,t=dcurve(px[j]+wob[j]*.55,py[j]+wob[j]*.55,pts); e=ss(0,fade[0],t)*(1-ss(1-fade[1],1,t))*mk_[j]*(1+.30*vnoise(p[j],1/7,33)); w_=w*(.7+.4*e); m=np.exp(-(d/w_)**2)*e; C_=np.array(rgb(*col)); c.col[j]+=(C_-c.col[j])*np.clip(m*a+np.exp(-(d/(w_*3.4))**2)*e*a*tone*.55,0,1)[:,None]
    r=np.exp(-((d-2.9*w_)/(1.6*w_))**2)*e; c.col[j]*=(1+.05*a*2*r)[:,None]; c.h[j]+=hd*(-np.exp(-(d/(w_*1.2))**2)*e+lip*r)
# ---------------------------------------------------------------- the lines of a face that laughs a lot
LC=(134,80,58); W1=(.82+.30*vnoise(p,1/12,77)).clip(.35,1.2)*f
for pts,w,a,h_ in (([(-47,1722.0),(-33,1726.4),(-18,1726.0),(-4,1723.4),(10,1723.8),(24,1726.6),(38,1725.6),(49,1720.6)],1.0,.17,.26),([(-45,1734.4),(-28,1738.0),(-10,1736.4),(8,1736.8),(26,1738.4),(44,1734.0)],1.0,.15,.24),([(-34,1746.6),(-14,1748.2),(8,1747.6),(30,1747.4)],.9,.07,.12)): line(x,z,pts,w,a,LC,h_,(.22,.22),W1)
line(x,z,[(-4.0,1701),(-4.9,1706),(-5.6,1712)],.9,.10,LC,.10,(.2,.4),f); line(x,z,[(4.6,1700.4),(5.6,1705),(6.6,1710)],.85,.08,LC,.08,(.2,.4),f)
for sx in (-1,1):
    k=f*(x*sx>0); a=ax; o=.7*(sx<0)
    for q,w,al,h_ in (([(47.5,1696.4),(52,1699.4),(56.5,1703.0),(60,1706.4)],.58,.22,.28),([(48.4,1694.4),(54,1695.6),(59.5,1697.6),(64,1700)],.62,.28,.34),([(48.6,1692.4),(54.5,1691.6),(60,1691.6),(65,1692.6)],.62,.27,.34),([(47.8,1690.6),(53,1687.8),(58,1685.4),(62,1684.4)],.56,.23,.28)): line(a,z+o,q,w,al,LC,h_,(.12,.40),k)
    line(a,z,[(17.5,1690.4),(21.5,1685.4),(28,1681.8),(35,1680.8),(41.5,1683.0),(46.5,1687.4)],1.1,.30,(140,88,70),.24,(.20,.28),k); line(a,z,[(20,1684.4),(27,1677.2),(35,1675.2),(43,1677.4)],1.1,.15,(150,94,74),.15,(.25,.35),k); line(a,z,[(21.5,1689.0),(28,1685.8),(35,1684.9),(42,1686.8)],.6,.18,(150,94,76),.10,(.25,.3),k)
    line(a,z,[(16.4,1667.6),(20.8,1660.2),(26.2,1651.6),(31.4,1642.4),(34.6,1632.6)],1.6,.38,(142,82,62),.75,(.10,.52),k); line(a,z,[(33.6,1636.6),(36.4,1631.6),(36.6,1626.0)],1.1,.13,(142,86,66),.30,(.3,.5),k)        # laugh line from the nose to the mouth corner
    line(a,z,[(42.5,1650),(45.0,1641),(44.6,1632)],1.9,.11,(154,94,72),.20,(.35,.45),k); line(a,z,[(29.2,1628.0),(31.8,1620.0),(31.6,1609)],1.9,.10,(150,92,70),.16,(.35,.55),k)
log('lines')
nk=(NECK|HEAD)*(z<1585)*ss(-40,-70,y); uv_=np.c_[s_,z]
for q,a_,w_ in (([(-60,1556),(-38,1545),(-14,1539),(14,1539.4),(38,1546),(60,1557)],.17,1.3),([(-52,1524),(-34,1516),(-12,1512.5),(9,1513.5),(30,1517)],.13,1.3)): line(x,z,q,w_*1.9,a_*.80,(146,92,70),.09,(.34,.34),nk,lip=.22)
rg=1-np.abs(vnoise(p,1/1.7,61)); rg2=1-np.abs(vnoise(p,1/3.4,62)); c.h-=(HEAD|NECK|ARM|HAND)*(.030*ss(.80,1,rg)+.036*ss(.84,1,rg2)); c.mix((HEAD|NECK|ARM)*ss(.88,1,rg2),rgb(150,98,74),.09)
# ---------------------------------------------------------------- pores, small red veins, sun spots, a beauty mark
def dots(dens,rmin,rmax,mask,seed):
    r=np.random.default_rng(seed); im=np.zeros((R,R),'f4'); q,k=c.seeds(dens*mask,r)
    for sg_ in np.linspace(rmin,rmax,4): j=r.random(len(q))<.25; w=np.zeros((R,R),'f4'); np.add.at(w,(np.clip(q[j,1].round().astype(int),0,R-1),np.clip(q[j,0].round().astype(int),0,R-1)),r.uniform(.5,1,j.sum()).astype('f4')); im+=cv2.GaussianBlur(w,(0,0),float(sg_))*2*np.pi*sg_*sg_
    return np.clip(c.flat(im),0,1.4)
nose=f*np.clip(B((0,-182,1664),(16,24,18)),0,1); pz=f*(.25+.75*np.clip(1.2*B((0,-180,1668),(22,26,22))+B((38,-140,1664),(16,30,18))+B((-38,-140,1664),(16,30,18)),0,1))
po=dots(np.full(len(x),.9,'f4'),.6,1.05,pz,3); c.mul(po*pz,(.95,.915,.90)); c.h-=.07*po*pz; po=dots(np.full(len(x),.36,'f4'),1.0,1.4,nose,5); c.mul(po*nose,(.94,.88,.86)); c.h-=.10*po*nose
rz=f*np.clip(B((0,-180,1662),(18,24,14))+B((42,-138,1666),(16,26,13))+B((-42,-138,1666),(16,26,13)),0,1); q,k=c.seeds(rz*.045,rng); dv=rng.normal(0,1,(len(k),3)); c.strokes(q,dv,rng.uniform(3,7,len(k)),np.tile(rgb(182,64,58),(len(k),1)),.20*rng.uniform(.5,1.3,len(k)),rng,K=8,jit=.5,bend=rng.normal(0,2.2,len(k)),wide=.9)
def spot(ctr,r,a,col=(140,88,60),seed=0,msk=None):
    d=p-np.array(ctr,'f4'); j=np.flatnonzero((np.abs(d)<r*2.4+1).all(1)&(True if msk is None else msk))
    if len(j): e=np.linalg.norm(d[j],axis=1)/r*(1+.35*vnoise(p[j],1.1/r,seed)+.18*vnoise(p[j],2.6/r,seed+1)); m=1-ss(.62,1.16,e); c.col[j]+=(np.array(rgb(*col))-c.col[j])*(m*a*(.8+.3*vnoise(p[j],1/1.2,7)))[:,None]
r2=np.random.default_rng(77)
for m_,cnt,rr in ((f*(z>1650)*(1-nose*.4)*(1-L['up'])*(.35+ss(1712,1725,z)*.5+ss(40,62,as_)),54,(.7,2.1)),(NECK*ss(-20,-90,y),30,(.8,2.6)),(HAND*ss(-.1,.5,(n@np.array([.55,-.0,.80],'f4'))),30,(.8,2.4)),(ARM*ss(-.1,.6,g.ax*0+(n[:,2]*.6+sg*n[:,0]*.55)),56,(.9,2.8))):
    if m_.max()<=0: continue
    w=m_*c.flat(c.area); cs=np.cumsum(w,dtype='f8'); k=np.minimum(np.searchsorted(cs,r2.uniform(0,cs[-1],cnt)),len(w)-1)
    for i_ in k: spot(p[i_],r2.uniform(*rr)*r2.uniform(.6,1),r2.uniform(.18,.42),((146,92,62),(156,100,68),(134,82,56))[r2.integers(3)],int(r2.integers(900)),m_>0)
for q,r,a in (((-31.0,-146,1650.0),1.15,.92),((23,-156,1681),.7,.6),((52,-124,1652),.8,.55)): spot(q,r,a,(74,42,32),5,FACE); c.h+=.22*np.exp(-(((p-np.array(q,'f4'))/r)**2).sum(1))
log('spots')
# ---------------------------------------------------------------- lips: natural warm red with fine upright lines, soft edge
lp=g.lip*HEAD; lq=np.abs(z-g.mz(x)); _P=lambda a,b: __import__('scipy.interpolate',fromlist=['x']).PchipInterpolator(a,b); lL=np.where(z>g.mz(x),_P([0,8,11,17,22,26,60],[20,12,7.6,5.2,3.1,1.0,1.0])(np.minimum(ax,60)),_P([0,5,11,17,22,26,60],[11.6,11.2,9.7,6.8,3.7,1.0,1.0])(np.minimum(ax,60))); lp=lp*(1-ss(lL-1.0,lL+1.0,lq+.30*vnoise(p,1/2.,45)))*(1-ss(23.5,26.2,ax)); up=lp*(z>g.mz(x)); lo=lp*(z<=g.mz(x)); so=c.flat(cv2.GaussianBlur(c.img(lp),(0,0),4.0)); c.mix(HEAD*np.clip(so-lp,0,1),rgb(196,118,96),.5); c.mix(up,rgb(160,86,76),.76); c.mix(lo,rgb(178,100,88),.76); c.mix(lo*B((0,-170,1629),(15,16,4)),rgb(208,124,108),.45); vl=vnoise(np.c_[x*1.05,z*.10,y*.1],1,41); vl2=vnoise(np.c_[x*2.1,z*.16,y*.1],1,43); c.col*=(1-.060*lp*np.clip(vl,-.3,1)-.045*lp*vl2)[:,None]; c.h-=.13*lp*np.clip(vl,0,1); c.mix(HEAD*np.exp(-(g.mline/.8)**2),rgb(92,38,34),.88); c.mix(HEAD*np.exp(-(g.mline/2.0)**2),rgb(140,64,56),.35)
inner=HEAD*(g.lipe>.5)*(y>-150)
# ---------------------------------------------------------------- soft occlusion, nostrils
o=np.clip(1-ao,0,1)**1.1; c.col*=1-o[:,None]*np.array([.38,.50,.54],'f4'); nz=c.flat(cv2.GaussianBlur(c.img(g.nost),(0,0),3.2)); c.mix(HEAD*ss(.15,.75,nz),rgb(134,66,52),.55); c.mix(HEAD*ss(.55,.97,nz),rgb(60,26,20),.95); c.h-=.5*HEAD*g.nost
# ---------------------------------------------------------------- hands: structure from head A, then sun and work
b0=c.col.copy(); h0=c.h.copy(); exec(open(A+'/src/hands.py').read()); k=HAND
if k.any():
    c.h[k]=h0[k]+(c.h[k]-h0[k])*1.25; e=c.col[k]; l_=e.mean(1,keepdims=True); e=l_+(e-l_)*np.array([.80,.92,.86],'f4'); e=e*np.array([.965,1.0,.955],'f4'); c.col[k]=e
    side='l'; hw=bh('hand_l'); mc=[bh(f'{q}_01_l') for q in FN[1:]]; ax1=unit(mc[1]-hw); ac=unit(mc[0]-mc[3]); dors=unit(np.cross(ax1,ac)); dors=dors if (n[(nl>.6)&k].mean(0)@dors)>0 else -dors; bk=ss(-.05,.5,n[k]@dors); u=(p[k]-hw)@ax1; v=(p[k]-hw)@unit(ac-(ac@ax1)*ax1); ci=np.flatnonzero(k)
    c.col[ci]+=(rgb(176,118,86)-c.col[ci])*(bk*.34*(.8+.5*n2[k]))[:,None]; Lh=np.linalg.norm(mc[1]-hw); v2=v/Lh; u2=u/Lh
    for pts,w_ in (([(-.10,-.16),(.12,-.13),(.34,-.18),(.58,-.09),(.84,-.05)],2.3),([(-.08,.10),(.14,.14),(.38,.11),(.62,.19),(.86,.17)],2.2),([(.38,.11),(.54,.04),(.70,.045),(.86,.06)],1.8)): d,t_=dcurve(u2*Lh+1.4*vnoise(p[k],1/11,93),v2*Lh+1.4*vnoise(p[k],1/9,95),np.array(pts)*Lh); w=np.exp(-(d/w_)**2)*bk*ss(0,.12,t_)*(1-ss(.85,1,t_)); c.h[ci]+=.42*w; c.col[ci]+=(rgb(150,114,100)-c.col[ci])*(.20*w)[:,None]
f=hd; log('hands')
if ARM.any() and HAND.any():      # one tone over the wrist
    e=bh('lowerarm_l'); w_=bh('hand_l'); d=unit(w_-e); L_=np.linalg.norm(w_-e); al=((p-e)@d)/L_; wide=np.abs(al-1)<.10; dz=ss(-.35,.35,n[:,2]*.6+sg*n[:,0]*.4); g_=[]
    for t_ in (0,1): q=(dz>.5)==bool(t_); a_,h_=c.col[ARM&wide&q],c.col[HAND&wide&q]; g_.append(np.clip(np.median(h_,0)/np.median(a_,0),.6,1.4) if len(a_)>50 and len(h_)>50 else np.ones(3))
    G_=g_[0][None]*(1-dz[:,None])+g_[1][None]*dz[:,None]; k_=(.5*ss(.62,1.0,al)*ARM)[:,None]; c.col*=G_**k_; k_=(-.5*(1-ss(1.0,1.30,al))*HAND)[:,None]; c.col*=G_**k_
if ARM.any():
    e=bh('lowerarm_l'); w_=bh('hand_l'); d=unit(w_-e); q=p-e; al=q@d; r_=q-al[:,None]*d; ref=unit(np.array([0,-1.,.25])-d*(np.array([0,-1.,.25])@d)); lt=np.cross(d,ref); an=np.arctan2(r_@lt,r_@ref)*38; m=ARM.astype('f4'); out_=ss(-.4,.6,n[:,2]*.55+sg*n[:,0]*.6)
    c.mix(m*out_,rgb(178,120,88),.42); c.mix(m*np.exp(-(((al+8)/26)**2))*out_,rgb(186,112,88),.40)
    for pts,ww in (([(-20,14),(40,20),(95,10),(150,16),(220,8)],3.0),([(-20,-22),(50,-16),(110,-26),(170,-18),(230,-20)],2.6)): dd,t_=dcurve(al+2*vnoise(p,1/14,97),an+3*vnoise(p,1/17,99),pts); w=np.exp(-(dd/ww)**2)*m*ss(0,.1,t_)*(1-ss(.9,1,t_)); c.h+=.28*w; c.mix(w,rgb(158,116,98),.13)
    FA=m*out_; da=g.dir_arm(); qk,k=c.seeds(FA*.030,rng); wh=np.array([(120,84,62),(104,70,50),(140,104,80)],'f4')/255; c.strokes(qk,da[k],rng.uniform(5,11,len(k)),wh[rng.integers(3,size=len(k))],.16*rng.uniform(.5,1.4,len(k)),rng,K=6,jit=.3,bend=rng.normal(0,.5,len(k)),wide=.7,hh=.01)
# ---------------------------------------------------------------- hair painted on the skin: brows of single hairs, soft hairline with fine short hair, temples and nape
def pal(cols,w,k,jit=.06): cols=np.array(cols,'f4')/255; i=rng.choice(len(cols),k,p=np.array(w)/sum(w)); return np.clip(cols[i]*(1+rng.normal(0,jit,(k,1)).astype('f4')),0,1)
DK=[(40,28,23),(54,38,30),(70,50,38),(30,22,19)]; GR=(150,142,134)
for sx in (1,-1):
    bx=np.array([10.5,15,21.5,29,36.5,44,51,57.5])-.7*(sx<0); bz=np.array([1708.4,1709.5,1710.6,1711.6,1712.0,1710.7,1707.7,1703.4])-.5*(sx<0); th=np.array([2.0,2.9,3.4,3.3,2.9,2.5,2.1,1.6])
    t_=np.clip((ax-bx[0])/(bx[-1]-bx[0]),0,1); dz=(z-np.interp(ax,bx,bz))/np.interp(ax,bx,th); env=ss(bx[0]-2.5,bx[0]+5,ax+1.2*vnoise(p,1/2.2,71))*(1-ss(bx[-1]-11,bx[-1]+1.5,ax))*np.interp(t_,[0,.55,1],[1,1,.62]); k=f*(x*sx>0); soft=k*np.exp(-np.abs(dz/1.25)**2.4)*env; c.mix(soft,rgb(86,58,44),.50)
    ang=np.radians(np.interp(t_,[0,.10,.24,.44,.62,.8,1],[70,50,29,11,-6,-26,-42])-24*np.clip(dz,-1.3,1.3)*np.interp(t_,[0,.3,.8],[.3,1,.6])); d_=np.zeros_like(p); d_[:,0]=sx*np.cos(ang); d_[:,2]=np.sin(ang)
    br=k*np.exp(-np.abs(dz*.98)**2.6)*env; q,j=c.seeds(br*1.25,rng); c.strokes(q,d_[j],rng.uniform(3.6,8.0,len(j))*np.interp(t_[j],[0,.25,.8,1],[.8,1.1,1,.7]),pal(DK+[GR],[4,4,2,3,.55],len(j)),.80*rng.uniform(.5,1.3,len(j)),rng,K=6,jit=.16,bend=rng.normal(-.25*sx,.35,len(j)),wide=.95,hh=.05)
hl=hairline(s_)+2.6*fbm(p,1/9,2,81)+1.6*vnoise(p,1/3,83); u_=np.where(HEAD|NAPE|(NECK&(z>1600)),z-hl,-99.)*(1-.0*g.earm); eo=1-g.earm; root_=vnoise(np.stack([s_*1.,z*.10,0*s_],1).astype('f4'),1/1.5,87); full=np.clip(ss(-6.,10.,u_)*(1+.22*root_*(1-ss(6,14,u_))),0,1)*eo; dg=.80*np.sqrt(full)[:,None]; c.col[:]=c.col*(1-dg)+(c.col@np.array([.35,.5,.15],'f4'))[:,None]*np.array([1.02,.93,.86],'f4')*dg; c.mix(full,rgb(47,42,40),.92)         # the hair begins thinly on the skin well before the strands do: no edge
to=np.array(BUN,'f4')-p; to/=np.linalg.norm(to,axis=1,keepdims=True); to[:,2]+=.35*np.exp(-(as_/46)**2)
for dn,m_,ln,al_,jt in ((.95,ss(-4,9,u_)*(1-ss(24,36,u_)),(7,16),.60,.16),(.34,ss(-12,-3,u_)*(1-ss(1,8,u_)),(3.5,9),.34,.24)):
    q,j=c.seeds(m_*eo*dn*(HEAD|NAPE),rng); gw=np.where(as_[j]>58,.16,.07); col=pal(DK+[(92,68,52)],[4,4,3,2,1.5],len(j)); gr=rng.random(len(j))<gw; col[gr]=pal([(158,150,141),(128,119,110)],[1,1],gr.sum()); c.strokes(q,to[j],rng.uniform(*ln,len(j)),col,al_*rng.uniform(.4,1.3,len(j)),rng,K=6,jit=jt,bend=rng.normal(0,.5,len(j)),wide=.8)
log('hair')
# ---------------------------------------------------------------- write: colour with dilated borders, relief as gradient
col=np.clip(c.col,0,1); im=c.img(col); ii=ndi.distance_transform_edt(~c.valid,return_distances=False,return_indices=True); im=im[ii[0],ii[1]]; cv2.imwrite(A+'/tex/skin.png',(cv2.resize(im,(1024,1024),interpolation=cv2.INTER_AREA)[:,:,::-1]*255+.5).astype('u1'))
H=c.img(c.h)[ii[0],ii[1]]; H=cv2.GaussianBlur(H,(0,0),.7); hu,hv=np.gradient(H,axis=1),np.gradient(H,axis=0); a=(c.Qu**2).sum(2); b=(c.Qu*c.Qv).sum(2); d=(c.Qv**2).sum(2); det=np.maximum(a*d-b*b,1e-6); gu=(d[...,None]*c.Qu-b[...,None]*c.Qv)/det[...,None]; gv=(a[...,None]*c.Qv-b[...,None]*c.Qu)/det[...,None]; gr=(hu[...,None]*gu+hv[...,None]*gv); l=np.linalg.norm(gr,axis=2,keepdims=True); gr*=np.minimum(1,1.3/np.maximum(l,1e-6)); np.savez(A+'/wip/skin_n.npz',grad=gr.astype('f2'),valid=c.valid)
log('done')
import skin_warm; skin_warm.warm()
