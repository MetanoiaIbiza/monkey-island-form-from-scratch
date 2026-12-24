# master scene of the intro film. Every part lives in parts/<name>/<name>.py with build(ctx) and animate(ctx, t); a part that is not there (or not asked for) is replaced by a plain stand-in
# use it through src/r (it waits for a free place on the processor):  src/r t=0,5.2,12 h=480 spp=16 parts=rock,sea out=test/my [gate=p|o|l] [crop=x0,y0,x1,y1 in 0..1 from top left of the gate] [skip=pair,ledge] [draft=1]
import sys; sys.path.insert(0,'/tmp/vedra/film/src'); from fx import *
import importlib.util,types,glob,json,re
FPS,T0,LOOP=30,12.0,8.0            # the film runs 0..12 s, then 12..20 s is a loop: everything at 20 s must equal 12 s, in place and in speed
LED,TOP=6.0,6.62                   # height of the rock ledge and of the flat stone the chart lies on, metres above the sea (z=0)
SUN_AZ,SUN_EL=11.4,3.3             # degrees; azimuth from +Y (view to the rock) to the right (+X)
TBL=(.62,.86)                      # middle of the chart on the flat stone (x,y); the sheet is .58 wide (x) and .60 deep (y)
HERO,DOG=(-.50,-.30),(.07,-.12)    # places of the person and the dog on the ledge
ROCK_D,ROCK_AZ=1350.,2.5           # distance (m) and azimuth of Es Vedra
ALL=('sky','rock','sea','ledge','chart','pair','air')
# ---------------- wind: a sea breeze from the rock, it blows to the viewer and a little to the right. gust(): 0..1, repeats every 8 s, travels with the wind
WIND=np.array([.55,-.83,.0]); _G=[(1,.34,.3),(2,.26,1.9),(3,.20,4.1),(5,.12,.7),(8,.08,2.6)]
def gust(t,x=0.,y=0.,seed=0.):
    s=(np.asarray(x)*WIND[0]+np.asarray(y)*WIND[1])/4.5; g=.5
    for k,a,p in _G: g=g+a*.5*np.sin(2*math.pi*k*(t-s)/LOOP+p+seed*k*1.7)
    return np.clip(g,0,1)
# ---------------- camera: t, x, y, z above TOP, pitch, yaw, horizontal field of view of the upright picture, focus distance, f-stop. One take, one camera for all formats
KEY=[(0.0,.60,.60,.200,-72,0,46,.21,2.8),(1.0,.60,.605,.185,-62,.1,46,.205,2.8),(2.5,.60,.635,.155,-38,.8,46,.30,2.8),(3.4,.605,.66,.135,-25,1.3,46,.38,2.8),(4.1,.61,.68,.125,-15,1.6,46,.42,2.8),(5.3,.61,.735,.165,-1.,2.4,44,900,2.8),(6.2,.61,.68,.195,.5,2.6,43.5,900,2.8),(8.3,.60,-.75,.40,3.4,.6,42,900,4),(10.9,.24,-3.62,.20,9.6,-1.6,42,60,5.6),(12.,.22,-3.80,.19,10,-1.8,42,60,5.6)]
# the master picture ("open gate", o) is a square of 1920 x 1920. Cut out of it: upright p = the middle 1080 x 1920, wide l = 1920 x 1080 (its place moves, see gate())
OW,OH,PW=1920,1920,1080
_tab={}
# focus on its own times: seconds, distance, f-stop. The rock is sharp, then the focus comes to the pair while the camera glides back (9.4 - 11 s), at rest both are sharp
FOC=[(0.0,.21,2.8),(1.0,.205,2.8),(2.5,.30,2.8),(3.4,.38,2.8),(4.1,.42,2.8),(5.3,900,2.8),(6.2,900,2.8),(7.7,900,4),(8.7,3.2,4.5),(9.4,2.0,5.),(10.2,2.9,5.6),(11.0,4.2,6.7),(11.7,7.,8.),(12.,7.,8.)]
REST0=10.4      # from here on the camera is led to its place of rest: at 12.0 s it stands still exactly, so that the loop has no joint
def cam_table():
    """camera values for every frame, smooth in place, speed and acceleration"""
    if _tab: return _tab['v']
    K=np.array(KEY,float); K[:,7]=1/K[:,7]; T=K[:,0]; q=8; tt=np.arange(-2*FPS*q,(24*FPS)*q+1)/(FPS*q); n=len(T); m=np.zeros_like(K)
    for i in range(1,n-1):
        a=(K[i]-K[i-1])/(T[i]-T[i-1]); b=(K[i+1]-K[i])/(T[i+1]-T[i]); w1=2*(T[i+1]-T[i])+(T[i]-T[i-1]); w2=(T[i+1]-T[i])+2*(T[i]-T[i-1]); m[i]=np.where(a*b>0,(w1+w2)/(w1/np.where(a==0,1,a)+w2/np.where(b==0,1,b)),0)      # monotone: never swings over a key
    c=np.clip(tt,T[0],T[-1]); i=np.clip(np.searchsorted(T,c,side='right')-1,0,n-2); h=(T[i+1]-T[i])[:,None]; s=(c-T[i])[:,None]/h
    V=(2*s**3-3*s*s+1)*K[i]+(s**3-2*s*s+s)*h*m[i]+(-2*s**3+3*s*s)*K[i+1]+(s**3-s*s)*h*m[i+1]
    r=int(.36*FPS*q); g=np.exp(-.5*(np.arange(-3*r,3*r+1)/r)**2); g/=g.sum()
    V=np.stack([np.convolve(np.pad(V[:,k],3*r,'edge'),g,'valid') for k in range(V.shape[1])],1); V=V[2*FPS*q::q]; rest=V[-1].copy(); w=np.clip((np.arange(len(V))/FPS-REST0)/(T0-REST0),0,1); w=(w**3*(w*(w*6-15)+10))[:,None]; V=V+(rest-V)*w
    K=np.array(FOC,float); K[:,1]=1/K[:,1]; T=K[:,0]; n=len(T); m=np.zeros_like(K); tt=np.arange(-FPS*q,(24*FPS)*q+1)/(FPS*q)
    for i in range(1,n-1):
        a=(K[i]-K[i-1])/(T[i]-T[i-1]); b=(K[i+1]-K[i])/(T[i+1]-T[i]); w1=2*(T[i+1]-T[i])+(T[i]-T[i-1]); w2=(T[i+1]-T[i])+2*(T[i]-T[i-1]); m[i]=np.where(a*b>0,(w1+w2)/(w1/np.where(a==0,1,a)+w2/np.where(b==0,1,b)),0)
    c=np.clip(tt,T[0],T[-1]); i=np.clip(np.searchsorted(T,c,side='right')-1,0,n-2); h=(T[i+1]-T[i])[:,None]; s=(c-T[i])[:,None]/h; U=(2*s**3-3*s*s+1)*K[i]+(s**3-2*s*s+s)*h*m[i]+(-2*s**3+3*s*s)*K[i+1]+(s**3-s*s)*h*m[i+1]
    r=int(.10*FPS*q); g=np.exp(-.5*(np.arange(-3*r,3*r+1)/r)**2); g/=g.sum(); U=np.stack([np.convolve(np.pad(U[:,k],3*r,'edge'),g,'valid') for k in range(3)],1)[FPS*q::q]
    f0=int(6.2*FPS); f1=int(7.0*FPS); e=np.clip((np.arange(len(V))-f0)/(f1-f0),0,1); V[:,7]=V[:,7]*(1-e)+U[:len(V),1]*e; V[:,8]=V[:,8]*(1-e)+U[:len(V),2]*e; V[360:,7:9]=V[-1,7:9]
    V[:,7]=1/np.maximum(V[:,7],1e-4); _tab['v']=V; return V
def cam_at(t):
    V=cam_table(); f=min(max(t*FPS,0),len(V)-1.001); i=int(f); return (V[i]*(1-(f-i))+V[i+1]*(f-i)).copy()
def gate(name,t):
    """part of the master picture that a format shows: x0,y0,x1,y1 in 0..1"""
    if name=='p': x=(OW-PW)/2/OW; return (x,0.,1-x,1.)
    if name=='l': h=1080/OH; w=float(np.clip((t-5.5)/5.,0,1)); w=w*w*(3-2*w); y=.50-h/2+w*.0625; return (0.,y,1.,y+h)
    return (0.,0.,1.,1.)
def set_cam(ctx,t):
    p=cam_at(t); c=ctx.cam; loc=Vector((p[1],p[2],TOP+p[3])); pi,ya=math.radians(p[4]),math.radians(p[5]); d=Vector((math.sin(ya)*math.cos(pi),math.cos(ya)*math.cos(pi),math.sin(pi))); aim(c,loc,loc+d); c.data.sensor_fit='HORIZONTAL'; c.data.angle=2*math.atan(math.tan(math.radians(p[6])/2)*OW/PW); c.data.dof.focus_distance=float(p[7]); c.data.dof.aperture_fstop=float(p[8]); return loc,d,c.data.angle
# ---------------- stand-ins
def bring(n,loc,rot=0,scale=1.,res=None):
    f=glob.glob(f'{F}/models/{n}/*.gltf')
    if not f: return      # only the finished parts are in the repository, some models of the stand-ins are not
    r,m=gltf(f[0],n); r.location=loc; r.rotation_mode='XYZ'; r.rotation_euler=(0,0,math.radians(rot)); r.scale=(scale,)*3; return r
def p_sky(ctx,az=SUN_AZ,k=.42):
    p=F+'/hdri/fire_2k_c.npy'; a=np.load(p); h,w,_=a.shape; hz=h//2; a[hz:]=a[hz-6:hz-2].mean(0)[None]*.35; im=bpy.data.images.new('sky',w,h,float_buffer=True); im.colorspace_settings.name='Non-Color'; B=np.ones((h,w,4),np.float32); B[...,:3]=a[::-1]; im.pixels.foreach_set(B.ravel()); im.pack()
    wd=bpy.data.worlds.new('w'); ctx.sc.world=wd; wd.use_nodes=True; nt=wd.node_tree; bg=[n for n in nt.nodes if n.type=='BACKGROUND'][0]; e=nt.nodes.new('ShaderNodeTexEnvironment'); e.image=im; tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(0,0,-math.radians(90-az)); nt.links.new(tc.outputs['Generated'],mp.inputs[0]); nt.links.new(mp.outputs[0],e.inputs[0]); nt.links.new(e.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=k; sun(SUN_AZ,SUN_EL,5.,(1,.50,.20),1.2)
def p_rock(ctx):
    src=open(S+'/game/gfx/land.js').read(); L=np.array(json.loads(re.search(r"line: (\[\[-112.*?\]\]) }",src).group(1)),float); K1=382/157.; D=ROCK_D; AZ=math.radians(ROCK_AZ); n=900; u=np.linspace(-112,112,n); h=np.interp(u,L[:,0],L[:,1]); v=np.linspace(-1,1,240); U,V=np.meshgrid(u,v); rng=np.random.default_rng(3); jag=sum(np.sin(U*f+V*g*3+p)*a for f,g,p,a in zip(rng.uniform(.2,1.5,14),rng.uniform(-4,4,14),rng.uniform(0,6,14),rng.uniform(.01,.05,14)))
    hh=h[None]*(1-np.abs(V)**1.25)*(1+jag*np.abs(V)); W1=70*(.35+.65*(h/157))[None]; x=U*K1*1.12; y=V*W1*K1; c,s_=math.cos(AZ),math.sin(AZ); Y=y+D; link(bpy.data.objects.new('island',mesh_np('island',np.stack([x*c+Y*s_,-x*s_+Y*c,hh*K1-3],-1).reshape(-1,3),quads=grid_quads(*x.shape),smooth=False))).data.materials.append(mat('rock',(.33,.25,.20),.95))
def p_sea(ctx):
    sea=link(bpy.data.objects.new('sea',mesh_np('sea',np.array([[-30000,-50,0],[30000,-50,0],[30000,40000,0],[-30000,40000,0]],float),quads=np.array([[0,1,2,3]])))); ms=mat('sea',(.012,.03,.045),.16,IOR=1.33); sea.data.materials.append(ms); nt=ms.node_tree; b=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]; g=nt.nodes.new('ShaderNodeNewGeometry'); ns=nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value=.22; ns.inputs['Detail'].default_value=9; bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.9; bp.inputs['Distance'].default_value=.55; nt.links.new(g.outputs['Position'],ns.inputs['Vector']); nt.links.new(ns.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],b.inputs['Normal'])
def p_ledge(ctx):
    led=link(bpy.data.objects.new('ledge',mesh_np('ledge',np.array([[-14,-14,0],[14,-14,0],[14,2.2,0],[-14,2.2,0],[-14,2.6,-7],[14,2.6,-7]],float)+[0,0,LED-.05],quads=np.array([[0,1,2,3],[3,2,5,4]]),smooth=False))); led.data.materials.append(mat('led',(.35,.28,.22),.9))
    if not ctx.draft: bring('coast_land_rocks_04',(0,-3.2,LED-.12),90); bring('coast_land_rocks_03',(4.4,1.2,LED-.3),15); bring('coast_land_rocks_02',(-4.6,.4,LED-.3),80)
    bring('namaqualand_boulder_05',(TBL[0]+.03,TBL[1],LED-.02),0,1.18)
def p_chart(ctx):
    ch=link(bpy.data.objects.new('chart',mesh_np('chart',np.array([[-.29,-.30,0],[.29,-.30,0],[.29,.30,0],[-.29,.30,0]],float)+[TBL[0],TBL[1],TOP+.02],quads=np.array([[0,1,2,3]]),uv=np.array([[0,0],[1,0],[1,1],[0,1]],float)))); mc=mat('paper',(.72,.56,.36),.8); ch.data.materials.append(mc); nt=mc.node_tree; b=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]; tc=nt.nodes.new('ShaderNodeTexCoord'); ck=nt.nodes.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value=8; ck.inputs['Color1'].default_value=(.72,.56,.36,1); ck.inputs['Color2'].default_value=(.60,.45,.27,1); nt.links.new(tc.outputs['UV'],ck.inputs['Vector']); nt.links.new(ck.outputs[0],b.inputs['Base Color'])
def load_pose(blend,rig,act,frame,loc,rot,drop=()):
    with bpy.data.libraries.load(blend,link=False) as (s,d): d.objects=[n for n in s.objects if n not in drop]; d.actions=[act]
    for o in d.objects: link(o)
    r=bpy.data.objects[rig]; r.animation_data_create(); r.animation_data.action=d.actions[0]
    if d.actions[0].slots: r.animation_data.action_slot=d.actions[0].slots[0]
    r.rotation_mode='XYZ'; r.location=loc; r.rotation_euler=(0,0,math.radians(rot)); return r
def p_pair(ctx):
    if not all(os.path.exists(f) for f in (F+'/pair/hero.blend',S+'/hero/out/dog.blend')): return      # made by hero_blend.py and hero/dog/A/make.sh
    load_pose(F+'/pair/hero.blend','hero_rig','idle',20,(*HERO,LED),180); load_pose(S+'/hero/out/dog.blend','dog_rig','sit',60,(*DOG,LED),172,('dog_bow',)); ctx.sc.frame_set(60)
def p_air(ctx): pass
PROXY=dict(sky=p_sky,rock=p_rock,sea=p_sea,ledge=p_ledge,chart=p_chart,pair=p_pair,air=p_air)
def build(parts=ALL,draft=False,skip=()):
    sc=reset(); ctx=types.SimpleNamespace(sc=sc,draft=draft,LED=LED,TOP=TOP,TBL=TBL,HERO=HERO,DOG=DOG,ROCK_D=ROCK_D,ROCK_AZ=ROCK_AZ,FPS=FPS,T0=T0,LOOP=LOOP,SUN_AZ=SUN_AZ,SUN_EL=SUN_EL,WIND=WIND,gust=gust,cam_at=cam_at,OW=OW,OH=OH,PW=PW,mods={},proxy=PROXY,bring=bring,load_pose=load_pose,F=F,S=S,data={})
    c=camera((0,0,8),(0,1,8),fov_x=45); c.data.dof.use_dof=True; ctx.cam=c; ctx.t=T0; ctx.view=set_cam(ctx,T0)
    for n in ALL:
        if n in skip: continue
        f=f'{F}/parts/{n}/{n}.py'; t=time.time()
        if n in parts and os.path.exists(f):
            sys.path.insert(0,os.path.dirname(f)); sp=importlib.util.spec_from_file_location('part_'+n,f); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); m.build(ctx); ctx.mods[n]=m; print('part',n,'built in',round(time.time()-t,1),'s',flush=True)
        else: PROXY[n](ctx)
    split_sky(ctx); o=bpy.data.objects.get('vedra_side'); co=bpy.data.collections.get('vedra')
    if o and co and os.environ.get('SIDE','1')=='1': o.light_linking.receiver_collection=co; print('side lamp of the rock lights only the rock')      # the sea takes itself out of every sun lamp and thereby opened this one to everything
    return ctx
def split_sky(ctx):
    """the sky for the camera (with all its clouds) and the simple sky for light and reflections become two backgrounds: Cycles then skips the costly clouds for every ray that does not come straight from the camera"""
    w=ctx.sc.world
    if not w or not w.use_nodes or w.get('split'): return
    nt=w.node_tree; N,L=nt.nodes,nt.links; bg=[n for n in N if n.type=='BACKGROUND']; out=[n for n in N if n.type=='OUTPUT_WORLD' and n.is_active_output]
    if len(bg)!=1 or not out or not bg[0].inputs[0].is_linked: print('sky: not split'); return
    bg=bg[0]; mx=bg.inputs[0].links[0].from_node
    if mx.type!='MIX' or mx.data_type!='RGBA' or not all(mx.inputs[k].is_linked for k in (0,6,7)) or mx.inputs[0].links[0].from_node.type!='LIGHT_PATH': print('sky: not split, other structure'); return
    A,B,fac=[mx.inputs[k].links[0].from_socket for k in (6,7,0)]; b2=N.new('ShaderNodeBackground'); b2.inputs[1].default_value=bg.inputs[1].default_value; ms=N.new('ShaderNodeMixShader'); L.new(A,bg.inputs[0]); L.new(B,b2.inputs[0]); L.new(fac,ms.inputs[0]); L.new(bg.outputs[0],ms.inputs[1]); L.new(b2.outputs[0],ms.inputs[2]); L.new(ms.outputs[0],out[0].inputs[0]); w['split']=1; print('sky: split for the camera and for light')
def at(ctx,t):
    """sets everything to the time t (seconds)"""
    ctx.t=t; ctx.view=set_cam(ctx,t); bpy.context.view_layer.update()
    for n,m in ctx.mods.items():
        if hasattr(m,'animate'): q=time.time(); m.animate(ctx,t); q=time.time()-q; (q>.5) and print('  animate',n,round(q,1),'s',flush=True)
    if not ctx.data.get('plain_links'): ctx.data['plain_links']=1; plain_links(ctx)
    bpy.context.view_layer.update()
def plain_links(ctx):
    """lamps that were told what they do NOT light (everything but the sea, everything but the lantern) get a list of everything they do light instead. With lists of exceptions the sun reached the things on the ledge in some program starts and in others not, so pictures of different processes did not match"""
    if os.environ.get('LINKS','1')!='1': return
    obs=sorted([o for o in ctx.sc.objects if o.type not in ('LIGHT','CAMERA')],key=lambda o:o.name)
    for l in sorted([o for o in bpy.data.objects if o.type=='LIGHT'],key=lambda o:o.name):
        for k in ('receiver_collection','blocker_collection'):
            c=getattr(l.light_linking,k)
            if c is None or not len(c.collection_objects) or any(q.light_linking.link_state!='EXCLUDE' for q in c.collection_objects): continue
            ex={o.name for o in c.objects}; n=bpy.data.collections.new(l.name+'_lights'); [n.objects.link(o) for o in obs if o.name not in ex]
            for q in n.collection_objects: q.light_linking.link_state='INCLUDE'
            setattr(l.light_linking,k,n); print(l.name,'now has a list of',len(n.objects),'things instead of',len(ex),'exceptions',flush=True)
def look(sc): sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=0.
if __name__=='__main__':
    a=dict(x.split('=',1) for x in sys.argv[sys.argv.index('--')+1:]); H=int(a.get('h',480)); W=round(H*OW/OH); g=a.get('gate','p')
    ctx=build(a.get('parts',','.join(ALL)).split(','),a.get('draft')=='1',a.get('skip','').split(',')); cycles(ctx.sc,W,H,int(a.get('spp',16)),threads=int(a.get('threads',2))); look(ctx.sc); r=ctx.sc.render; r.use_border=True; r.use_crop_to_border=True
    for t in [float(v) for v in a.get('t','12').split(',')]:
        gx0,gy0,gx1,gy1=gate(g,t); x0,y0,x1,y1=[float(v) for v in a.get('crop','0,0,1,1').split(',')]; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=gx0+(gx1-gx0)*x0,gx0+(gx1-gx0)*x1,1-(gy0+(gy1-gy0)*y1),1-(gy0+(gy1-gy0)*y0)
        at(ctx,t); render(f"{os.path.join(F,a.get('out','test/shot'))}_{t:05.2f}.jpg")
