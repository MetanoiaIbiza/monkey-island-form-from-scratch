# regions.py : where beard, brows, clipped hair, lips and lids lie on the head (numbers in mm, measured proportions, own shapes) and how the hair grows there
from paint import *; from nostril import nostril
HAIRLINE=[(-40,1768),(0,1768),(16,1768.6),(30,1768),(45,1766.4),(56,1764),(62.5,1760.5),(70,1754),(80,1746.5),(90,1737.5),(98,1727),(103,1715),(105,1705),(103.5,1696),(100,1688)]       # front line, temple corner, temple, sideburn (|s|, z)
HAIRBACK=[(121,1684),(120,1700),(126,1709.5),(140,1709),(151,1700),(158,1684),(166,1664),(182,1648),(208,1640),(236,1638),(280,1638)]                                          # round the ear, neck line
CHEEK=[(0,1651.0),(3.0,1651.6),(5.0,1653.6),(7.2,1655.0),(9.4,1654.0),(12.5,1650.8),(17.5,1647.0),(25,1641.8),(30.6,1638),(36,1633.5),(41,1628.5),(46,1627.5),(52,1631.5),(59,1640),(65,1650),(72,1659.5),(80,1667),(89,1674.5),(97,1683),(102,1691),(104,1698)]   # upper beard line
CHIN=[(-40,1602.6),(0,1602.6),(8,1602.8),(16,1604.6),(23.0,1608.4),(26.8,1613.0),(28.0,1619.0),(27.0,1624.0),(24.6,1629),(0,1634),(-40,1634)]                                                     # bare area under the lower lip
JS=[0,20,40,60,80,100,115,135]; JZ=[1591,1592,1597,1603,1607,1611,1615,1622]; JR=[86,73,60,55,52,50.5,51,54]; JT=[-17,-16,-14.5,-13.5,-12,-10,-9,-8]
BROW={1:([8.5,14,20,28,35,41,46,49.5,52],[1706.6,1708.0,1709.4,1710.8,1711.6,1711.4,1709.8,1707.6,1705.6]),-1:([5.8,12,18,26,33,38,42.5,46,49],[1705.2,1706.6,1707.8,1708.7,1709.0,1708.5,1707.0,1704.8,1702.4])}; BTH=([0,.12,.25,.43,.58,.71,.82,.92,1],[2.4,3.1,3.35,3.2,2.9,2.5,2.0,1.3,.7])      # half thickness over the relative length
def nrm3(v): return v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-6)
class Regions:
    def __init__(g,c,full=False):
        g.c=c; x,y,z=c.x,c.y,c.z_; g.ax=np.abs(x); ph=np.arctan2(x,-(y+75)); g.s=75*ph; g.as_=np.abs(g.s); g.r=np.hypot(x,y+75); H=c.isl==1; s=g.as_; n4=fbm(c.p,1/6,2,51); n1=vnoise(c.p,1/1.6,53)
        ev=np.unique(c.grp('ears')); ev=ev[ev<13380]; d,_=cKDTree(c.co[ev]).query(c.p,distance_upper_bound=20,workers=4); g.eard=np.minimum(d,20).astype('f4'); g.earm=np.exp(-(g.eard/2.2)**2)*H
        if not full: g.lips(); g.lids(); return
        # clipped hair
        k=H; poly=HAIRLINE+HAIRBACK+[(280,1900),(-40,1900)]; sd=np.full(len(x),-50,'f4'); sd[k]=sdpoly(s[k],z[k],poly); g.hsd=sd; e=sd+1.6*n4+1.1*n1
        zb=np.interp(s,[60,85,100,110,126,142,152,160,170,190,236],[1722,1712,1702,1697,1712,1711,1704,1690,1668,1652,1642]); lo=.31-.26*ss(144,174,s); fade=lo+(.85-lo)*ss(2,66,z-zb)**.95; side=np.interp(s,[60,75,100],[1,.9,1]); fr0=1-ss(50,62,s); g.hair=(ss(-1.5,8+1.5*fr0,e+1.2*n4*fr0)*fade*side*ss(.4,4.5,g.eard)).astype('f4')*H; g.hair*=1-.0*n4
        zl=np.interp(s,[0,56,63,72,90,110,150,200,236],[1768,1765,1764,1760,1757,1756,1757,1755,1753]); g.zl=zl; fr_=1-ss(50,62,s); g.long=(ss(-1,12,z-zl+3.0*n4+1.5*n1)*np.where(fr_>0,ss(2.0+1.6*fr_,9.0+2.0*fr_,e+1.4*n4*fr_),ss(2.0,9.0,e))).astype('f4')*H; g.hair=np.maximum(g.hair,g.long)
        g.haircontour=(ss(-4.0,5.0,e)*(1-ss(12,20,e))*(1-ss(52,64,s))*(z>1700)).astype('f4')
        # beard
        g.lips(); t=(z-np.interp(s,JS,JZ))+(g.r-np.interp(s,JS,JR)); g.t=t; top=np.interp(s,*np.array(CHEEK).T); d_top=(top-z)*np.interp(s,[0,20,30,44,60,80,100],[1,.88,.85,.98,.70,.66,.62]); d_bot=(t-np.interp(s,JS,JT))*.72; d_bk=np.where(z<1652,-(y+72)*.8,-(y+72)*.9); d_b=np.minimum(np.minimum(d_top,d_bot),d_bk)
        ch=sdpoly(s,z,CHIN); ch=np.where(y<-118,ch,-20); e=d_b+1.1*n4+.9*n1; soft=np.interp(s,[0,30,42,60,110],[1,1,1.9,2.2,2.0])*(1+.75*ss(36,50,s)*ss(-3,5,np.minimum(d_bot,d_bk)-d_top)); ed=ss(-1.3*soft,2.7*soft,e); mo=(z>g.mz(x)-1)&(s<36)&(y<-105); sm=np.interp(s,[0,5,10,16,24,32,36],[1.3,1.5,2.1,2.7,2.6,2.0,1.5]); ed=np.where(mo,ss(-.75*sm,3.5*sm,e)**.85,ed); inner=1-ss(-3.6,2.2,ch+1.2*n4+1.0*n1); D=ed*inner*((c.isl==1)|((c.isl==0)&(z>1570)))
        D*=1-.55*np.exp(-(((s-45)/6.5)**2+((z-1622)/10)**2)**1.3)                       # sparse spot between the mouth band and the jaw band
        D*=np.interp(s,[0,26,36,60,78,95,105],[1,1,.90,.80,.70,.58,.50]); D*=1-.30*np.exp(-(((z-1690)/10)**2)); D*=1-.24*np.exp(-(((s-29)/7.5)**2+((z-1627)/13)**2)**1.2)-.10*ss(1630,1637,z)*(s<34); D*=1-ss(.10,.45,g.nost); D*=.92+.22*n4; D*=np.where(z>g.mz(x),ss(2.5,4.1,g.mline+.9*n4+.5*n1),1-ss(.15,.5,g.lipe)); g.beard=np.clip(D*(1+.12*np.exp(-((x/13)**2+((z-1644)/6)**2))),0,1).astype('f4')
        soul=.17*np.exp(-((x/7.0)**2+((z-1610.5)/4.6)**2)**1.2)*(y<-140)*(1-ss(.1,.4,g.lipe))
        nb=((c.isl<=1)&(y<-40)&(g.ax<110)&(z>1500)); g.stub=(np.clip(ss(-40,-13,t+3*n4)*(1-ed)*(d_bot<1)*(z<1625),0,1)*.75*ss(-52,-84,y)+.52*ss(-1,4,ch)+.35*ss(-9,-1,d_b)*(1-ed)*(d_top<2)*ss(32,40,s)*(1-ss(80,98,s))).astype('f4')*nb*(1-ss(.1,.4,g.lipe))
        # brows
        g.brow=np.zeros(len(x),'f4'); g.brow_soft=g.brow.copy(); g.bdz=g.brow.copy(); g.brt=g.brow.copy()
        for sx in (1,-1):
            bx=BROW[sx][0]; xi,xo=bx[0],bx[-1]; tb=np.clip((g.ax-xi)/(xo-xi),0,1); th=np.interp(tb,*BTH); zc=np.interp(g.ax,*BROW[sx]); dz=(z-zc)/th; k=(x*sx>0)&(y<-100)&H; env=ss(xi-3,xi+8.5,g.ax+1.6*n1)*(1-ss(xo-6,xo+1,g.ax+.8*n1)); m=np.exp(-np.abs(dz*(1+.16*n1))**2.1)*env*np.interp(tb,[0,.17,.35,.7,.92],[.40,.70,.92,1,.8]); g.brt=np.where(k,tb,g.brt); g.brow+=np.where(k,m,0).astype('f4'); g.brow_soft+=np.where(k,np.exp(-(dz/1.9)**2)*env,0).astype('f4'); g.bdz=np.where(k,np.clip(dz,-1.5,1.5),g.bdz)
        g.lids()
        w=c.n; b=np.array([.0,.35,0]); g.armout=(w[:,1]*.20+np.sign(x)*w[:,0]*.72+w[:,2]*.55)      # outer and back side of the forearm
    def lips(g):
        c=g.c; m=np.zeros(len(c.co)); m[c.grp('lips')]=1; tri=c.tri; b=c.b; e=(m[tri]*b).sum(1); g.lipe=np.where(c.isl==1,e,0).astype('f4'); wn=np.zeros(len(c.co)); wn[:13380]=nostril(c.z['Q']); g.nost=np.where(c.isl==1,(wn[tri]*b).sum(1),0).astype('f4'); g.lip=ss(.42,.78,g.lipe)
        q=c.co[np.unique(c.I['1_6'])]; o=np.argsort(q[:,0]); q=q[o]; mx=q[:,0]; mz=q[:,2]; g.mz=lambda x: np.interp(x,mx,ndi.gaussian_filter1d(mz,3)); d=[]; I=c.I['1_6']; loop=c.co[I]; dens=np.concatenate([loop[i]+(loop[(i+1)%len(loop)]-loop[i])*np.linspace(0,1,8,endpoint=False)[:,None] for i in range(len(loop))]); d,_=cKDTree(dens).query(c.p,distance_upper_bound=12,workers=4); g.mline=np.minimum(d,12).astype('f4')
    def lids(g):
        c=g.c; Z=np.load(S+'/fit/base.npz'); c0=Z['co'][:13380]; r=np.load(A+'/wip/lidrings.npz'); tr=cKDTree(c0); mir=lambda v: tr.query(c0[v]*[-1,1,1])[1]; g.ring={}; o={k:np.zeros(len(c.x),'f4') for k in ('up','fold','side_up','water','caruncle','lash_up','lash_lo','lash_ls','lash_band')}; o['fold'][:]=9; o['caruncle'][:]=9
        def dens(v): L=c.co[v]; return np.concatenate([L[i]+(L[(i+1)%len(L)]-L[i])*np.linspace(0,1,10,endpoint=False)[:,None] for i in range(len(L))])
        near=np.flatnonzero((c.isl==1)&(c.y<-110)&(c.z_>1665)&(c.z_<1735)&(g.ax<62)); p=c.p[near]
        for side in ('l','r'):
            R_={k:(r[k] if side=='l' else mir(r[k])) for k in r.keys()}; g.ring[side]=R_; m=c.co[R_['out2']]; ctr=m.mean(0); inn=m[np.argmin(np.abs(m[:,0]))]; out=m[np.argmax(np.abs(m[:,0]))]; q=(p[:,0]>0)==(side=='l'); lev=lambda P: P[:,2]-np.interp(np.abs(P[:,0]),[abs(inn[0]),abs(out[0])],[inn[2],out[2]])
            dm=dens(R_['out2']); dt,i=cKDTree(dm).query(p,workers=4); upm=lev(dm)[i]>0; ax_=np.abs(dm[i][:,0]); u=np.clip((ax_-abs(inn[0]))/(abs(out[0])-abs(inn[0])),0,1); fd=dens(R_['out6']); fd=fd[lev(fd)>1]; df,_=cKDTree(fd).query(p,workers=4); sd=np.where(lev(p)>0,1,0)*ss(-1,2,lev(p)+0*df)
            di,_=cKDTree(dens(R_['in1'])).query(p,workers=4); do,_=cKDTree(dens(R_['out3'])).query(p,workers=4); d9=cKDTree(dens(R_['out5'])).query(p,workers=4)[0]
            put=lambda k,v: o[k].__setitem__(near[q],v[q].astype('f4'))
            put('fold',df); put('side_up',sd); put('up',np.clip(1-df/7,0,1)*(dt<8)*sd); put('water',(di<do)*(dt<3)*(1-upm)*1.); w=.35+.55*ss(.1,.8,u); rt=.35*dens(R_['out2'])[cKDTree(dens(R_['out2'])).query(dens(R_['out3']))[1]]+.65*dens(R_['out3']); dr_,ir=cKDTree(rt).query(p,workers=4); upr=lev(rt)[ir]>0; put('lash_up',np.maximum(np.exp(-(dt/w)**2)*upm*ss(.02,.2,u),np.exp(-(dr_/(.30+.42*u))**2)*upr*ss(.04,.30,u)*(.70+.30*u))); put('lash_band',np.exp(-np.maximum(dt-.2,0)**2/(.55+1.05*ss(.1,.75,u))**2)*upm*ss(.06,.58,u)*(1-.35*ss(.88,1.,u))); put('lash_lo',np.exp(-((dt-.5)/.45)**2)*(~upm)*ss(.25,.6,u)); put('caruncle',np.linalg.norm(p-inn,axis=1))
            # lower lashes: soft single strokes that lean outwards
            r_=np.random.default_rng(5 if side=='l' else 6); sk=np.sort(r_.uniform(3.,28.,30)); Lk=r_.uniform(1.4,3.0,len(sk))*np.interp(sk/28,[0,.3,.85,1],[.5,.8,1.,.8]); s_=u*28.-.38*dt; j_=np.clip(np.searchsorted(sk,s_),1,len(sk)-1); st=0.
            for j in (j_-1,j_): w_=.19*(1-.5*np.clip(dt/Lk[j],0,1)); st=np.maximum(st,np.exp(-((s_-sk[j])/w_)**2)*(1-np.clip(dt/Lk[j],0,1)**1.6))
            put('lash_ls',st*(~upm)*(dt>.12)*(dt<3.4)*ss(.1,.35,u))
        g.lid=o
    # ---- growth directions (3D, projected to the surface by the stroke painter)
    def dir_side(g):
        c=g.c; d=np.zeros_like(c.p); d[:,1]=np.interp(g.as_,[60,100,130,170,236],[.55,.30,.45,.35,.0]); d[:,2]=-1; d[:,0]=-.25*np.sign(c.x)*ss(170,225,g.as_); k=(1-ss(-6,10,g.zl-c.z_))[:,None]; w=nrm3(c.p-np.array([13,-4,1838],'f4')); w=nrm3(w-c.n*(w*c.n).sum(1,keepdims=True)); return nrm3(d)*(1-k)+w*k      # under the long hair the clipped hair flows away from the whorl, no parting line at the border
    def dir_front(g):
        c=g.c; d=np.zeros_like(c.p); w=ss(58,80,g.as_); d[:,0]=np.where(c.x>10,.35,-.55)*(1-w); d[:,1]=.3+.6*w; d[:,2]=(1-w)*1.-.7*w; return d
    def dir_brow(g):
        a=np.radians(np.interp(g.brt,[0,.13,.26,.44,.61,.77,.92],[72,46,24,8,-4,-20,-34])-22*g.bdz*np.interp(g.brt,[0,.26,.8],[.4,1,.6])); d=np.zeros_like(g.c.p); d[:,0]=np.sign(g.c.x)*np.cos(a); d[:,2]=np.sin(a); d[:,1]=.0; return d
    def dir_beard(g):
        c=g.c; s=g.as_; z=c.z_; sx=np.sign(c.x); d=np.zeros_like(c.p); mo=ss(1628,1636,z)*(1-ss(38,46,s)); lat=np.interp(s,[0,3,10,22,34],[.0,.35,.62,.95,.75]); jaw=ss(36,60,s); d[:,0]=sx*(lat*mo+(1-mo)*np.interp(s,[0,15,34,60,100],[.0,.05,.10,.10,0])); d[:,2]=-1*(1-.25*mo); d[:,1]=(1-mo)*np.interp(s,[0,25,50,100],[-.12,-.05,.12,.22]); un=g.t<-2; d[un,1]=np.interp(s[un],[0,60,110],[.55,.5,.35]); d[un,2]=-.35; return d
    def dir_arm(g):
        c=g.c; d=np.zeros_like(c.p); d[:,0]=np.sign(c.x)*.52; d[:,1]=-.45; d[:,2]=-.62; t=np.cross(c.n,nrm3(d)); return nrm3(d)+(.38+.35*vnoise(c.p,1/38,61))[:,None]*np.sign(c.x)[:,None]*t
