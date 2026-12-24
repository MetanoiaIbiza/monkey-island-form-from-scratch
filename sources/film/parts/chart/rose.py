# compass rose and cartouche (part of bake.py)
c0=ROSE; pr=lambda a,r:c0+e(a)*r
def fillp(lay,q,d): cv2.fillPoly(lay.a,[np.round(P(np.array(q))*SS*16).astype(np.int32)],int(d),shift=4)
def ring(r,w,d=230): a=np.linspace(0,2*math.pi,260)+rng.uniform(0,6); ink.pen(c0+r*np.stack([np.cos(a),np.sin(a)],1),w,nib=.15,press=.14,taper=(0,0),d=d,shake=.02)
wash_r=Layer(); wash_g=Layer(); wash_o=Layer()
for r_,w in((RR,.36),(RR-.0013,.16),(RR-.0036,.20),(RR*.60,.22),(RR*.565,.14),(.0052,.22)): ring(r_,w)
for i in range(72):                                                     # degrees
    a=na-i*math.pi/36; ink.pen([pr(a,RR-.0013),pr(a,RR-.0036 if i%2==0 else RR-.0025)],.16,nib=0,taper=(0,0),d=220,shake=0)
    if i%2==0: fillp(ink,[pr(a,RR-.0014),pr(a-math.pi/36,RR-.0014),pr(a-math.pi/36,RR-.0024),pr(a,RR-.0024)],190)
def ray(a,L,b,h,lay,dn):
    t,l,r_=pr(a,L),pr(a+h,b),pr(a-h,b); fillp(ink,[c0,l,t],0); fillp(ink,[c0,r_,t],0); fillp(wash_o,[c0,l,t],60); n=13
    if lay is not None: fillp(lay,[c0,l,t],dn); fillp(lay,[c0,r_,t],dn*.6)
    fillp(ink,[c0,r_,t],150)                                              # the dark half: a thin tone and hatching, not a flat fill
    for k in range(n): u=(k+.5)/n; ink.pen([c0+(t-c0)*u,r_+(t-r_)*u],.21,nib=0,taper=(0,0),d=240,shake=.02)
    for q in(l,r_): ink.pen([q,t],.25,nib=0,taper=(0,.4),d=244,shake=.02)
    ink.pen([c0,t],.19,nib=0,taper=(0,.4),d=240,shake=.02); ink.pen([c0,l],.16,nib=0,taper=(0,0),d=230,shake=0); ink.pen([c0,r_],.16,nib=0,taper=(0,0),d=230,shake=0)
for i in range(8): ray(na-(2*i+1)*math.pi/8,RR*.595,RR*.155,math.pi/8*.8,wash_g,70)
for i in range(4): ray(na-(2*i+1)*math.pi/4,RR*.79,RR*.185,math.pi/4*.72,wash_r,90)
for i in range(4): ray(na-i*math.pi/2,RR*.90 if i else RR*.90,RR*.21,math.pi/4,wash_r,120)
ring(.0022,.3); fillp(ink,[c0+e(a)*.0009 for a in np.linspace(0,6.28,12)],250)
for i,t in enumerate(('','G','','X','M','A','P','T')):                  # winds
    if t: q=pr(na-i*math.pi/4,RR+.0050); write(ink,t,q-[0,.0021],8.0,font='FellPicaIt.ttf')
q=pr(na-math.pi/2,RR+.0050)                                             # cross for the east
for v,l in((e(na-math.pi/2),.0032),(e(na),.0022)): ink.pen([q-v*l,q+v*l],.5,nib=.2,d=245,taper=(0,0),shake=.02)
f=pr(na,RR+.0004); u_,v_=e(na),e(na+math.pi/2); m=lambda x,y:f+v_*x/1000+u_*y/1000        # fleur-de-lis for the north
fillp(ink,[m(*q_) for q_ in((0,0),(-1.0,2.6),(-1.25,4.4),(0,8.4),(1.25,4.4),(1.0,2.6))],215)
for sx in(-1,1):
    ink.pen(spline([m(0,.2),m(sx*1.0,2.6),m(sx*1.25,4.4),m(0,8.4)],.0002),.26,d=246,shake=0,taper=(0,0)); ink.pen(spline([m(sx*.5,1.6),m(sx*2.0,3.5),m(sx*3.6,5.1),m(sx*4.7,4.6),m(sx*4.5,3.4),m(sx*3.6,3.3)],.0002),.62,nib=.5,d=246,shake=0,taper=(.4,.6)); ink.pen(spline([m(sx*.6,1.2),m(sx*1.7,.2),m(sx*2.6,.5)],.0002),.4,nib=.4,d=240,shake=0)
ink.pen([m(-2.2,2.0),m(2.2,2.0)],.55,nib=.1,d=246,shake=0,taper=(.2,.2))
# ---- cartouche: drawn frame of scrolls with a shaded side
cx,cy=CART; C=lambda x,y:np.array([cx+x/1000,cy+y/1000]); hw,hh=34.,21.5
def scroll(o,r,a0,turns,dr,w=.42,sx=1):
    a=np.linspace(0,turns*2*math.pi,80); rr=r*np.exp(-a*dr); q=np.stack([o[0]+sx*np.cos(a+a0)*rr,o[1]+np.sin(a+a0)*rr],1); ink.pen(np.array([C(*v) for v in q]),w,nib=.45,press=.15,taper=(.8,.6),d=244,shake=.04)
def curve(K,w=.42,**k): ink.pen(np.array([C(*v) for v in spline(K,.4)]),w,nib=.45,press=.18,d=k.get('d',242),taper=k.get('taper',(1,1.5)),shake=.05)
inner=[(x,hh-3.2+1.2*math.cos(x/9.)) for x in np.linspace(-hw+4,hw-4,20)]
for s_ in(-1,1):
    curve([(-hw+4.5,s_*(hh-3.4)),(-hw*.5,s_*(hh-2.5)),(0,s_*(hh-3.1)),(hw*.5,s_*(hh-2.4)),(hw-4.5,s_*(hh-3.5))],.24,taper=(1,1))
for sx in(-1,1):
    X=lambda K:[(sx*a,b) for a,b in K]
    curve(X([(hw-4.5,hh-3.5),(hw-2.9,hh*.45),(hw-3.4,0),(hw-2.8,-hh*.5),(hw-4.5,-hh+3.5)]),.24)
    curve(X([(1.2,hh+.6),(7,hh+3.0),(15,hh+1.2),(23,hh+1.0),(30,hh+3.3),(35.2,hh+.2),(33.6,hh-3.6),(30.6,hh-2.2),(31.8,hh+.0)]),.55); curve(X([(5.5,hh+1.2),(14,hh-.6),(24,hh-.9),(29.5,hh+.6)]),.26)
    curve(X([(33.8,hh-4.2),(37.2,hh-9.),(35.6,3.5),(38.2,-1),(36.0,-7),(36.8,-hh+6.5),(33.6,-hh+3.2)]),.52); curve(X([(35.2,hh-7.),(34.6,4),(35.7,-1.),(34.4,-7),(34.9,-hh+7)]),.24)
    curve(X([(1.2,-hh-.9),(8,-hh-2.8),(16,-hh-1.0),(24,-hh-1.2),(30.5,-hh-3.2),(35.4,-hh-.2),(33.5,-hh+3.5),(30.4,-hh+2.0),(31.9,-hh-.1)]),.55); curve(X([(5.5,-hh-1.2),(14,-hh+.5),(24,-hh+.7),(29.5,-hh-.6)]),.26)
    curve(X([(0,hh+7.2),(2.6,hh+6.2),(4.4,hh+3.6),(2.4,hh+2.0),(.6,hh+1.4)]),.42); curve(X([(0,hh+5.6),(1.6,hh+4.4),(.9,hh+2.4)]),.26); curve(X([(37.4,2.2),(40.6,3.6),(41.6,.9),(39.4,.2)]),.40); curve(X([(37.6,-2.4),(40.2,-4.4),(38.6,-6.2)]),.32)
    curve(X([(0,-hh-6.4),(2.0,-hh-4.8),(3.2,-hh-2.6),(1.0,-hh-1.6)]),.40)
for u in np.linspace(0,1,62):                                           # hatching below and at the right: the frame throws a shadow
    x=-31+62*u; ink.pen([C(x,-hh-3.6-.5*math.sin(u*22)),C(x+1.0,-hh-5.0-.7*math.sin(u*9+1))],.19,nib=0,taper=(0,.9),d=205,shake=.04) if abs(x)>4.5 else None
for u in np.linspace(0,1,40): yv=hh-5-(2*hh-9)*u; ink.pen([C(38.4+.6*math.sin(u*14),yv),C(39.9+.7*math.sin(u*9),yv-1.2)],.19,nib=0,taper=(0,.9),d=200,shake=.04)
for u in np.linspace(0,1,50): x=-27+54*u; ink.pen([C(x,hh-3.4),C(x+.3,hh-4.6-.5*math.sin(u*17))],.15,nib=0,taper=(0,.8),d=170,shake=.03)
label('Carta de les',C(0,9.2),11.8,font='FellPicaIt.ttf',pad=0); label('Pitiüses',C(0,-5.4),19.,font='FellPicaIt.ttf',pad=0); label('1712',C(0,-16.4),11.,space=.8,pad=0,guide=False)
for sx in(-1,1): curve([(sx*8.5,-14.6),(sx*12,-13.6),(sx*16.5,-15.2),(sx*20,-14.0)],.3)
log('rose, cartouche')
