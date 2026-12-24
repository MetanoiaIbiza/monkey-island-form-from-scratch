# a xebec under three lateen sails, drawn with a fine pen (own drawing). ship(place in metres, size): 1 = 19 mm long, bow to the right
def ship(C0,s=1.,rot=0.):
    ca,sa=math.cos(math.radians(rot)),math.sin(math.radians(rot)); C0=np.asarray(C0,float)
    def m(p): p=np.asarray(p,float)*s; return C0+np.stack([p[...,0]*ca-p[...,1]*sa,p[...,0]*sa+p[...,1]*ca],-1)/1000
    def clear(poly):
        for l in(ink,thin,red,pencil): fillp(l,m(poly),0)
    pn=lambda p,w,**k:ink.pen(m(p),w,**{**dict(nib=.25,shake=.03,taper=(.1,.5),d=240),**k}); cr=lambda K:spline(np.asarray(K,float),.25)
    def sail(tack,peak,clew,belly,n,mast):
        tack,peak,clew=[np.array(v,float) for v in(tack,peak,clew)]; yard=cr([tack,(tack+peak)/2+np.array([.25,.35]),peak]); leech=cr([peak,(peak+clew)/2+np.array([-belly,0]),clew]); foot=cr([clew,(clew+tack)/2+np.array([0,-.55]),tack]); poly=np.vstack([yard,leech,foot]); clear(poly)
        fillp(wash_o,m(poly),24); pn([mast[0],mast[1]],.30,taper=(0,0))
        pn(np.vstack([tack+(tack-peak)*.045,yard,peak+(peak-tack)*.03]),.27,taper=(.5,.8)); pn(leech,.17); pn(foot,.17)
        for k in range(1,4):                                                                                        # seams of the cloth, parallel to the leech
            u=k/4.; a_=yard[int((1-u*.92)*(len(yard)-1))]; b_=foot[int(u*.92*(len(foot)-1))]; pn(cr([a_,(a_+b_)/2+np.array([-belly*(1-u)*.8,0]),b_]),.105,d=175,taper=(.3,.6))
        for k in range(n):                                                                                          # shade along the leech
            u=(k+.6)/n; a_=leech[int(u*(len(leech)-1))]; ln=(.75+1.15*u)*(1.+.25*rng.normal()); pn([a_+np.array([.06,0]),a_+np.array([ln,.55*ln])],.125,d=205,taper=(0,.5),nib=0)
    for x0,tp in((-5.3,8.2),(.2,12.4),(5.4,10.2)): pn([(x0,.2),(x0+(.75 if x0>4 else -.10 if x0>-1 else -.35),tp)],.30,taper=(0,.3))
    # pennants
    for x0,y0,l in((-.0,12.3,3.6),(6.1,10.1,2.6),(-5.65,8.1,2.0)): pn(cr([(x0,y0),(x0-l*.35,y0+.42),(x0-l*.7,y0-.05),(x0-l,y0+.35)]),.23,taper=(0,1.6)); pn(cr([(x0,y0-.42),(x0-l*.35,y0+.05),(x0-l*.7,y0-.30),(x0-l,y0+.35)]),.13)
    sail((-2.0,1.5),(-9.2,8.4),(-9.6,2.9),.55,12,((-5.3,.2),(-5.6,7.6))); sail((4.7,1.0),(-4.6,12.9),(-4.4,1.6),.95,20,((.2,.1),(.1,11.6))); sail((10.3,2.5),(2.3,11.2),(1.7,2.0),.85,16,((5.4,.4),(6.0,9.6)))
    # hull
    sheer=cr([(-9.4,2.9),(-7.6,1.55),(-3.5,.45),(1.,.05),(5.,.5),(8.4,1.75)]); keel=cr([(8.4,1.75),(7.3,-.15),(5.6,-1.6),(1.,-2.25),(-4.,-2.15),(-7.3,-1.45),(-8.6,.3),(-9.4,2.9)]); hull=np.vstack([sheer,keel]); clear(hull); fillp(wash_o,m(hull),72); fillp(ink,m(hull),0)
    pn(sheer,.24,taper=(0,0)); pn(keel,.24,taper=(0,0)); pn([(8.4,1.75),(12.6,3.1)],.24); pn([(8.0,1.25),(10.9,2.5)],.13); w1=sheer*[.955,1]+[-.1,-.62]; pn(w1,.16); pn(w1-[0,.38],.11,d=200)
    for k in range(9): x0=-6.4+1.45*k; y0=np.interp(x0,w1[:,0],w1[:,1]); pn([(x0,y0-.70),(x0+.34,y0-.68)],.24,taper=(0,0),d=235,nib=0)
    for k in range(34):
        x0=-7.4+.43*k; lo=np.interp(x0,keel[::-1][:,0],keel[::-1][:,1]); hi=np.interp(x0,w1[:,0],w1[:,1])-1.05; hi=lo+(hi-lo)*(.80 if k%2 else .62)
        if hi>lo+.2: pn([(x0,lo+.05),(x0+.12,hi)],.135,d=225,nib=0,taper=(0,.3))
    pn([(-9.4,2.9),(-9.9,3.5),(-10.2,3.3)],.18); pn([(-9.6,3.1),(-9.8,5.0)],.13); pn(cr([(-9.8,5.0),(-10.9,5.25),(-12.0,4.8)]),.30,nib=0,taper=(0,.8)); pn(cr([(-9.75,4.4),(-10.9,4.6),(-12.0,4.8)]),.12)
    # water: bow wave, wake, reflection
    for k in range(9): x0=-10.2+2.2*k+rng.normal(0,.3); y0=-2.35-.35*(k%2)-(.25 if 2<k<7 else 0); pn(cr([(x0,y0),(x0+.7,y0+.30),(x0+1.5,y0-.02),(x0+2.3,y0+.24)]),.15,d=200,taper=(.4,.8))
    for k in range(6): x0=-7.+2.4*k+rng.normal(0,.4); pn(cr([(x0,-3.45),(x0+.6,-3.2),(x0+1.3,-3.45)]),.12,d=165,taper=(.3,.6))
    pn(cr([(8.0,-1.2),(8.9,-1.0),(9.6,-1.7),(10.8,-1.6)]),.16,taper=(.2,.7))
