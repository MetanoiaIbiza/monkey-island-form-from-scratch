# the sea: waves of a real wind-sea spectrum, stored by sea_pre.py as cos/sin parts for every frequency n/8 Hz, so it repeats exactly every 8 s. animate() adds them up for the time t
from fx import *
import json,math
D=F+"/parts/sea/"
WATER=(.035,.105,.150)                      # colour of the deep water
SUN_SEA=(.045,(1.,.47,.004),.6)              # the glitter has a sun lamp of its own (the main one does not touch the sea): strength, colour, size in degrees
LANE=((6.2,1.5),(10.4,.1))                  # (seconds, degrees) x 2: the golden lane lies so far right of the sun lamp. First beside the foot of the rock; while the camera moves back it glides below the sun, because in the loop the lantern stands in front of its first place
IOR=(1.27,1.335,1.41)                       # water is 1.333; a little less red and more blue makes it cooler
FACET=.42                                   # share of the slopes too fine for the mesh that becomes roughness: 1 = smooth lane like a band, 0 = only hard single glints
SIDE=.26                                    # away from the lane the water gets darker and cooler by this share (from 9 to 41 degrees beside it, like the sky in src/post.py)
TAIL=.0007                                  # slope variance of the finest ripples = smallest roughness of the water
HAZE=(1300.,6500.,1.3,.84)                  # haze over the sea: begins at (metres; the rock stands at 1350), grows over, steepness, brightness against the sky just above the horizon
CALM=(4.15,5.2)                             # before the first time the sea is only seen out of focus: smooth and quiet light; from the second on every glint
_s={}
def lane(t):
    (a,u),(b,v)=LANE; k=min(max((t-a)/(b-a),0.),1.); return math.radians(u+(v-u)*k*k*(3-2*k))
def load():
    """everything that needs no Blender (also used by caps_pre.py): mesh points, stored waves, gusts, whitecaps"""
    z=np.load(D+'mesh2.npz'); Y,tans=z['Y'].astype(np.float64),z['tans'].astype(np.float64); R,C=len(Y),len(tans); X=z['OX']+Y[:,None]*tans[None]; co=np.zeros((R*C,3),np.float32); co[:,0]=X.ravel(); co[:,1]=np.repeat(Y+z['OY'],C); ms_=np.stack([np.interp(tans,z['ts'],q) for q in z['mss']]).astype(np.float32).ravel()
    inf=json.load(open(D+'waves2.json')); W={k:(np.load(D+f'w2_{k}.npy',mmap_mode='r'),np.array(v['n']),v['fields'],v['rows']*C) for k,v in inf.items()}
    _s.update(co=co,W=W,R=R,C=C,Y=Y,OY=float(z['OY']),mss=ms_,res=np.maximum(.0205-ms_,0),G=gusts_init(Y,tans,float(z['OX']),z['dyp'])); _s['ev']=np.load(D+'caps2.npy').tolist() if os.path.exists(D+'caps2.npy') else caps_init()
def build(ctx):
    load(); co,R,C=_s['co'],_s['R'],_s['C']
    me=mesh_np('sea',co,quads=grid_quads(R,C)[:,::-1] if False else grid_quads(R,C)); ob=link(bpy.data.objects.new('sea',me)); ob.cycles.use_motion_blur=False
    for n,k in (('wn','FLOAT_VECTOR'),('rg','FLOAT'),('foam','FLOAT'),('paw','FLOAT')): me.attributes.new(n,k,'POINT')
    # everything around it: a flat disc a little lower, to the horizon and behind the camera
    a=np.linspace(0,2*math.pi,97)[:-1]; rr=np.array([4.,60,1000,9000,60000]); v=np.stack([(rr[:,None]*np.cos(a)).ravel(),(rr[:,None]*np.sin(a)).ravel(),np.full(5*96,-1.1)],1); i=np.arange(96); q=np.concatenate([np.stack([k*96+i,(k+1)*96+i,(k+1)*96+(i+1)%96,k*96+(i+1)%96],1) for k in range(4)]); far=link(bpy.data.objects.new('sea_far',mesh_np('sea_far',v,quads=q))); fm=far.data
    fm.attributes.new('wn','FLOAT_VECTOR','POINT').data.foreach_set('vector',np.tile(np.array([0,0,1],np.float32),len(v))); fm.attributes.new('rg','FLOAT','POINT').data.foreach_set('value',np.full(len(v),.42,np.float32)); [fm.attributes.new(n,'FLOAT','POINT') for n in ('foam','paw')]
    ms=material(ctx); me.materials.append(ms); fm.materials.append(ms)
    # light: the big sun lamp leaves the sea alone, the sea has a softer one of its own from the same place
    L=[o for o in bpy.data.objects if o.type=='LIGHT' and o.data.type=='SUN']; ex=bpy.data.collections.new('not_the_sea'); [ex.objects.link(o) for o in (ob,far)]
    for l in L:
        l.light_linking.receiver_collection=ex
        for co_ in ex.collection_objects: co_.light_linking.link_state='EXCLUDE'
    own=bpy.data.collections.new('only_the_sea'); [own.objects.link(o) for o in (ob,far)]; e,c,s=SUN_SEA; l=sun(ctx.SUN_AZ,ctx.SUN_EL,e,c,s); l.name='sun_sea'; _s['lamp']=l; l.light_linking.receiver_collection=own; l.light_linking.blocker_collection=own      # only the waves shade the glitter, not the rock: so the path always reaches the foot of the rock, whatever its outline is
    _s.update(ob=ob,me=me); animate(ctx,ctx.T0)
def material(ctx):
    m=bpy.data.materials.new('sea'); m.use_nodes=True; m.cycles.emission_sampling='NONE'; nt=m.node_tree; N,L=nt.nodes,nt.links; N.remove([n for n in N if n.type=='BSDF_PRINCIPLED'][0]); b=N.new('ShaderNodeBsdfMetallic'); b.distribution='BECKMANN'; b.fresnel_type='PHYSICAL_CONDUCTOR'; out=[n for n in N if n.type=='OUTPUT_MATERIAL'][0]
    def attr(n): a=N.new('ShaderNodeAttribute'); a.attribute_name=n; return a
    def ma(o,*a):
        n=N.new('ShaderNodeMath'); n.operation=o
        for i,v in enumerate(a):
            if isinstance(v,(int,float)): n.inputs[i].default_value=v
            else: L.new(v,n.inputs[i])
        return n.outputs[0]
    b.inputs['IOR'].default_value=IOR; b.inputs['Extinction'].default_value=(0,0,0); wn=attr('wn').outputs['Vector']; L.new(wn,b.inputs['Normal']); body=N.new('ShaderNodeBsdfDiffuse'); body.inputs[0].default_value=(*WATER,1); L.new(wn,body.inputs['Normal']); water=N.new('ShaderNodeMixShader'); L.new(b.outputs[0],water.inputs[1]); L.new(body.outputs[0],water.inputs[2]); L.new(attr('rg').outputs['Fac'],b.inputs['Roughness'])
    foam=N.new('ShaderNodeBsdfDiffuse'); foam.inputs[0].default_value=(.88,.85,.88,1); fe=N.new('ShaderNodeEmission'); fe.inputs[0].default_value=(.46,.34,.38,1); fa=N.new('ShaderNodeAddShader'); L.new(foam.outputs[0],fa.inputs[0]); L.new(fe.outputs[0],fa.inputs[1]); mf=N.new('ShaderNodeMixShader'); L.new(attr('foam').outputs['Fac'],mf.inputs[0]); L.new(water.outputs[0],mf.inputs[1]); L.new(fa.outputs[0],mf.inputs[2])
    # haze towards the horizon: the colour of the sky just above the horizon in the same direction
    h=np.load(F+'/parts/sky/haze.npy'); im=bpy.data.images.new('haze',2048,2,float_buffer=True); im.colorspace_settings.name='Non-Color'; B=np.ones((2,2048,4),np.float32); B[...,:3]=h; im.pixels.foreach_set(B.ravel()); im.pack()
    ge=N.new('ShaderNodeNewGeometry'); sp=N.new('ShaderNodeSeparateXYZ'); L.new(ge.outputs['Incoming'],sp.inputs[0]); az=ma('ARCTAN2',ma('MULTIPLY',sp.outputs[0],-1.),ma('MULTIPLY',sp.outputs[1],-1.)); sd=ma('SMOOTH_MIN',ma('DIVIDE',ma('MAXIMUM',ma('SUBTRACT',ma('ABSOLUTE',ma('SUBTRACT',az,math.radians(ctx.SUN_AZ+.8))),math.radians(9)),0.),math.radians(32)),1.,.25); L.new(ma('ADD',ma('MULTIPLY_ADD',attr('paw').outputs['Fac'],.24,.08),ma('MULTIPLY',sd,SIDE)),water.inputs[0]); u=ma('FRACT',ma('ADD',ma('DIVIDE',ma('SUBTRACT',az,math.radians(ctx.SUN_AZ)),2*math.pi),.5)); cb=N.new('ShaderNodeCombineXYZ'); L.new(u,cb.inputs[0]); cb.inputs[1].default_value=.5; ti=N.new('ShaderNodeTexImage'); ti.image=im; ti.extension='EXTEND'; L.new(cb.outputs[0],ti.inputs[0])
    em=N.new('ShaderNodeEmission'); L.new(ti.outputs[0],em.inputs[0]); em.inputs[1].default_value=ctx.data.get('sky_strength',.42)*HAZE[3]; cd=N.new('ShaderNodeCameraData'); f=ma('SUBTRACT',1.,ma('EXPONENT',ma('MULTIPLY',ma('POWER',ma('DIVIDE',ma('MAXIMUM',ma('SUBTRACT',cd.outputs['View Distance'],HAZE[0]),0.),HAZE[1]),HAZE[2]),-1.))); mh=N.new('ShaderNodeMixShader'); L.new(f,mh.inputs[0]); L.new(mf.outputs[0],mh.inputs[1]); L.new(em.outputs[0],mh.inputs[2]); L.new(mh.outputs[0],out.inputs[0]); return m
def gusts_init(Y,tans,OX,dyp):
    """slow patches where the wind touches the water (cat's paws) or leaves it alone (slicks); they travel with the wind and repeat every 8 s"""
    rng=np.random.default_rng(5); r=np.arange(0,len(Y)+5,6).clip(0,len(Y)-1); c=np.arange(0,len(tans)+11,12).clip(0,len(tans)-1); n=np.array([0]*12+[1]*14+[2]*10); a=math.atan2(-.83,.55)+rng.normal(0,.55,len(n)); lam=np.where(n==0,rng.uniform(60,260,len(n)),rng.uniform(3.6,6.5,len(n))*8/np.maximum(n,1)); a=np.where(n==0,rng.uniform(0,2*math.pi,len(n)),a); k=2*math.pi/lam; kx,ky=k*np.cos(a),k*np.sin(a); q=rng.uniform(.22,.7,len(n))
    # along every column a wave may turn by at most q per pixel row, otherwise it would fold into a false pattern
    Yr=Y[r]; m=(q[None]/dyp[r][:,None])[:,None,:]; ke=np.clip((ky[None]+kx[None]*tans[c][:,None])[None],-m,m); km=np.concatenate([ke[:1],.5*(ke[1:]+ke[:-1])]); ph=np.cumsum(km*np.diff(Yr,prepend=0)[:,None,None],0)+OX*kx+rng.uniform(0,2*math.pi,len(n))
    amp=np.where(n==0,1.,1.15)*np.exp(-.5*(np.abs(kx)[None]*Yr[:,None]*.0143*.8)**2)[:,None,:]; amp=amp/np.sqrt((amp**2).sum(-1,keepdims=True)/2+1e-9)
    ri=np.arange(len(Y))/6; r0=np.minimum(ri.astype(int),len(r)-2); ci=np.arange(len(tans))/12; c0=np.minimum(ci.astype(int),len(c)-2); return dict(n=n,ph=ph.astype(np.float32),amp=amp.astype(np.float32),r0=r0,fr=(ri-r0).astype(np.float32)[:,None],c0=c0,fc=(ci-c0).astype(np.float32)[None])
def gusts(t):
    G=_s['G']; g=(G['amp']*np.cos(G['ph']-(2*math.pi*G['n']*((t/8.)%1.)).astype(np.float32))).sum(-1); g=g[:,G['c0']]*(1-G['fc'])+g[:,G['c0']+1]*G['fc']; return g[G['r0']]*(1-G['fr'])+g[G['r0']+1]*G['fr']
def waves(t,only=None):
    """sum of all waves at the time t, for each group a..d: h, dx, dy (metres), sx, sy (slopes), dv (narrowing of the crests)"""
    P=_s['R']*_s['C']; o={}
    for b,(M,n,fl,p) in _s['W'].items():
        w=2*math.pi*n*((t/8.)%1.); c=np.empty(2*len(n),np.float32); c[::2]=np.cos(w); c[1::2]=np.sin(w)
        for i,f in enumerate(fl):
            if only is None or f in only: o[b+f]=np.dot(M[i],c)
    return o
def total(o,f,P,w={}):
    r=np.zeros(P,np.float32)
    for b in 'abcd':
        v=o.get(b+f)
        if v is not None: r[:len(v)]+=v*w[b][:len(v)] if b in w else v
    return r
def caps_init():
    """a few tiny whitecaps far apart, each on a really steep crest: place, time, size"""
    P=_s['R']*_s['C']; C=_s['C']; Y=np.repeat(_s['Y'],C); co=_s['co']; ev=[]; rng=np.random.default_rng(3); ok=(Y>62)&(Y<430)
    for k in range(13):
        t=k*8/13; o=waves(t,('dv','dx','dy')); dv=total(o,'dv',P); dv[~ok]=9; q=np.argpartition(dv,400)[:400]; q=q[np.argsort(dv[q])]; dx,dy=total(o,'dx',P),total(o,'dy',P)
        for i in q:
            x,y=co[i,0]+dx[i],co[i,1]+dy[i]
            if all((x-e[0])**2/900+(y-e[1])**2/3600>1 for e in ev): ev.append((x,y,t,rng.uniform(1.1,2.4),rng.uniform(0,9))); break
    return ev
def foam_shape(a,u,v,L,sd,px):
    """one little breaking crest, a seconds after it breaks (-.5..2.4): u along the wind, v along the crest in metres, px = depth of a pixel there. The front runs on for a moment, the foam stays behind and dissolves into lace"""
    front=2.4*min(max(a,-.2),.7)+.3; grow=float(np.clip((a+.5)/.5,0,1)); w=max(.12,.3*px); e=np.sin(v*1.9+sd)*.20+np.sin(v*5.3+sd*2)*.07; q=front+e-u; age=np.maximum(q-.25,0)/2.1+max(a-.7,0)
    n=.5+.20*np.sin(v*7.3+sd+2.2*np.sin(u*2.1+sd*2))+.17*np.sin(v*13.7-u*3.1+sd*3+1.6*np.sin(v*4.1+u*2.7))+.13*np.sin(u*8.3+v*2.7+sd)+.10*np.sin(v*23.+sd*5+2*np.sin(u*6.))
    th=.10+.60*age; edge=np.clip(1.3*(1-np.abs(v/(L*.6*grow+.01))**2),0,1)*np.clip(q/w+.6,0,1); return (edge*np.clip((n-th)/.3+.35,0,1)*np.clip((2.4-a)/.8,0,1)).astype(np.float32)
def caps(t,x,y):
    f=np.zeros(len(x),np.float32); wx,wy=.5524,-.8336; C=_s['C']; Y=_s['Y']
    for (ex,ey,et,L,sd) in _s['ev']:
        a=(t-et+.5)%8.-.5; px=ey*ey*1.05e-4; L=L*1.25
        if not -.5<a<2.4: continue
        r=np.flatnonzero(np.abs(Y+_s['OY']-ey)<max(7.,2.5*px)); i=np.arange(r[0]*C,(r[-1]+1)*C) if len(r) else np.zeros(0,int); u=(x[i]-ex)*wx+(y[i]-ey)*wy; v=-(x[i]-ex)*wy+(y[i]-ey)*wx; m=np.abs(v)<L; m&=np.abs(u)<9; i,u,v=i[m],u[m],v[m]
        if len(i): f[i]=np.maximum(f[i],foam_shape(a,u,v,L,sd,px)*.92)
    return f
def state(t):
    """places, normals, roughness and foam of all points at the time t"""
    P=_s['R']*_s['C']; o=waves(t); g=gusts(t).ravel(); st=lambda x,a,b:(lambda q:q*q*(3-2*q))(np.clip((x-a)/(b-a),0,1)); paw,slick=st(g,.45,1.7),st(-g,.4,1.7); fd=1+.75*paw-.5*slick; fc=1+.28*paw-.25*slick; w=dict(c=fc,d=fd)
    k=float(st(t,*CALM)) if t<12 else 1.; s=.45+.55*k; mss=FACET*_s['mss']*(fc*fc*.6+fd*fd*.4)+TAIL*fd*fd+(1-s*s)*_s['res']
    x=_s['co'][:,0]+total(o,'dx',P); y=_s['co'][:,1]+total(o,'dy',P); sx,sy=total(o,'sx',P,w)*s,total(o,'sy',P,w)*s; nz=np.maximum(1+total(o,'dv',P,w)*s,.35); l=1/np.sqrt(sx*sx+sy*sy+nz*nz); co=np.stack([x,y,total(o,'h',P)],1); wn=np.stack([-sx*l,-sy*l,nz*l],1); foam=caps(t,x,y)
    return co,wn,np.minimum(mss,.2)**.25,foam,paw
def animate(ctx,t):
    co,wn,rg,foam,paw=state(t); at=_s['me'].attributes; f=lambda v:np.ascontiguousarray(v,np.float32).ravel()
    at['position'].data.foreach_set('vector',f(co)); at['wn'].data.foreach_set('vector',f(wn)); at['rg'].data.foreach_set('value',f(rg)); at['foam'].data.foreach_set('value',f(foam)); at['paw'].data.foreach_set('value',f(paw)); _s['me'].update(); _s['ob'].update_tag()
    a,e=math.radians(ctx.SUN_AZ)+lane(t),math.radians(ctx.SUN_EL); _s['lamp'].rotation_quaternion=Vector((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e))).to_track_quat('Z','Y')
