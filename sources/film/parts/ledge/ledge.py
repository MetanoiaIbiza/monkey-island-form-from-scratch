# the ledge: limestone, table stone with lantern, compass, ink and quill, plants. build(ctx) once, animate(ctx,t) for every picture (period 8 s)
import bpy,numpy as np,math,os,sys
from mathutils import Vector,Matrix,Euler,Quaternion
sys.path.insert(0,'/tmp/vedra/film/src'); from fx import link,mesh_np,gltf
D=os.path.dirname(os.path.abspath(__file__))+'/'; G={}; sys.path.insert(0,D); import flora
# ------------------------------------------------------------------ small tools
def data(n):
    """baked meshes, made by bake_assets.py, bake_ground.py and bake_table.py"""
    return np.load(D+f'data/{n}.npz')
def img(f,col=True):
    n=os.path.basename(f); i=bpy.data.images.get(n) or bpy.data.images.load(f if f[0]=='/' else D+'tex/'+f); i.colorspace_settings.name='sRGB' if col else 'Non-Color'; return i
class NT:
    """short way to write node trees: n('TexNoise',Vector=sock,Scale=3,_detail=..)"""
    def __init__(s,name):
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.b=[n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED'][0]; s.out=[n for n in s.t.nodes if n.type=='OUTPUT_MATERIAL'][0]
    def n(s,typ,**k):
        o=s.t.nodes.new('ShaderNode'+typ)
        for a,v in k.items():
            if a[0]=='_': setattr(o,a[1:],v)
        for a,v in k.items():
            if a[0]!='_': s.put(o.inputs[int(a[1:]) if a[0]=='i' and a[1:].isdigit() else a.replace('_',' ')],v)
        return o
    def put(s,i,v):
        if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,i)
        elif isinstance(v,bpy.types.Node): s.t.links.new(v.outputs[0],i)
        else: i.default_value=(*v,1) if hasattr(v,'__len__') and len(v)==3 and i.type=='RGBA' else v
    def mix(s,f,a,b,mode='MIX'): o=s.n('Mix',_data_type='RGBA',_blend_type=mode,_clamp_factor=True); s.put(o.inputs[0],f); s.put(o.inputs[6],a); s.put(o.inputs[7],b); return o.outputs[2]
    def ma(s,op,a,b=0.,c=0.,clamp=False): o=s.n('Math',_operation=op,_use_clamp=clamp); s.put(o.inputs[0],a); s.put(o.inputs[1],b); s.put(o.inputs[2],c); return o.outputs[0]
    def st(s,x,a,b,lo=0.,hi=1.): o=s.n('MapRange',_interpolation_type='SMOOTHSTEP',Value=x,From_Min=a,From_Max=b,To_Min=lo,To_Max=hi); return o.outputs[0]
    def noise(s,v,sc,det=3.,rough=.55,dist=0.): return s.n('TexNoise',Vector=v,Scale=sc,Detail=det,Roughness=rough,Distortion=dist).outputs[0]
    def im(s,f,v,box=False,col=True): o=s.n('TexImage',Vector=v); o.image=img(f,col); o.interpolation='Linear'; (box and (setattr(o,'projection','BOX'),setattr(o,'projection_blend',.25))); return o.outputs[0]
    def vm(s,op,a,b=(0,0,0)): o=s.n('VectorMath',_operation=op); s.put(o.inputs[0],a); s.put(o.inputs[3] if op=='SCALE' else o.inputs[1],b); return o.outputs[0]
    def set(s,**k):
        for a,v in k.items(): s.put(s.b.inputs[a.replace('_',' ')],v)
        return s.m
def lum(t,c): return t.n('RGBToBW',Color=c).outputs[0]
def grey(t,c,k,m=1.):
    """takes colour out of a picture and dims it"""
    l=lum(t,c); return t.mix(1.,t.mix(k,c,t.n('CombineColor',Red=l,Green=l,Blue=l).outputs[0]),(m*1.02,m,m*.955),'MULTIPLY')
def lichen(t,col,P,up,amount=1.):
    """grey and black crusts that let the stone show through, a few orange rosettes on the sides that see the sky"""
    a=t.noise(P,2.1,4,.62); b=t.noise(t.vm('ADD',P,(7.3,1.9,4.1)),6.5,5,.68); c=t.noise(t.vm('ADD',P,(1.7,8.8,2.6)),3.1,4,.7); L=lum(t,col); pale=t.mix(t.st(L,.02,.40),(.095,.093,.085),(.33,.322,.295))
    col=t.mix(t.ma('MULTIPLY',t.st(b,.55,.61),.62*amount),col,pale); col=t.mix(t.ma('MULTIPLY',t.st(a,.54,.63),.66*amount),col,t.mix(t.st(L,.02,.40),(.022,.021,.019),(.115,.108,.097)))
    v=t.n('TexVoronoi',Vector=P,Scale=19.).outputs[0]; o=t.ma('MULTIPLY',t.st(c,.590,.64),t.st(t.ma('ADD',v,t.ma('MULTIPLY',b,.7)),.80,.62)); o=t.ma('MULTIPLY',o,t.st(up,-.1,.45)); return t.mix(t.ma('MULTIPLY',o,.86*amount),col,t.mix(t.st(L,.05,.35),(.20,.070,.012),(.52,.215,.040)))
def front(t,P,c,k=.50):
    """the front corners of the last picture lie in half shade: darker, greyer"""
    q=t.n('SeparateXYZ',Vector=P).outputs; f=t.ma('MULTIPLY',t.st(q[1],-.9,-2.5),t.st(t.ma('ABSOLUTE',t.ma('ADD',q[0],-.12)),.05,1.0,.35,1.)); return t.mix(f,c,grey(t,c,.35,k))
def m_ground():
    t=NT('ledge_ground'); uv=t.n('UVMap',_uv_map='UVMap').outputs[0]; ge=t.n('NewGeometry'); P=ge.outputs['Position']; sep=t.n('SeparateColor',Color=t.n('VertexColor',_layer_name='m').outputs[0]); soil,cav,r1=sep.outputs; nz=t.n('SeparateXYZ',Vector=ge.outputs['Normal']).outputs[2]; py=t.n('SeparateXYZ',Vector=P).outputs[1]
    A=t.im('marble_rock_01_Diffuse_2k.jpg',uv); B=t.im('rock_2_Diffuse_2k.jpg',t.vm('SCALE',uv,1.37)); f=t.noise(P,1.3,3); rock=t.mix(t.st(t.ma('ADD',f,t.ma('MULTIPLY',r1,.25)),.52,.72),A,B); rock=grey(t,rock,.50,1.12)
    V=t.mix(1.,grey(t,t.im('rock_boulder_dry_Diffuse_2k.jpg',t.vm('SCALE',P,.77),True),.50,1.0),(.92,.88,.82),'MULTIPLY'); rock=t.mix(t.st(nz,.88,.58),rock,V)          # steep little steps: picture laid on from the sides, otherwise it would be drawn out into streaks
    rock=t.mix(1.,rock,t.n('CombineColor',Red=t.ma('MULTIPLY_ADD',r1,.36,.78),Green=t.ma('MULTIPLY_ADD',r1,.34,.78),Blue=t.ma('MULTIPLY_ADD',r1,.28,.80)).outputs[0],'MULTIPLY'); rock=lichen(t,rock,P,nz)
    crust=t.ma('MULTIPLY',t.st(t.ma('MULTIPLY_ADD',t.noise(P,2.7,4,.65),1.3,py),1.55,2.65),.60); rock=t.mix(crust,rock,t.mix(t.st(lum(t,rock),.03,.4),(.022,.021,.021),(.15,.14,.13)))          # black crust towards the sea
    S=t.im('rocks_ground_06_Diffuse_2k.jpg',t.vm('MULTIPLY_ADD',P,(1/2.6,1/2.6,0))); S.node.inputs[0].links[0].from_node.inputs[2].default_value=(.13,.41,0); S=t.mix(1.,grey(t,S,.42,1.),(.86,.74,.62),'MULTIPLY')
    c=front(t,P,t.mix(soil,rock,S))
    k=t.st(cav,.10,.66,.26,1.18); c=t.mix(1.,c,t.n('CombineColor',Red=k,Green=t.ma('MULTIPLY',k,t.st(cav,.1,.55,.86,1.)),Blue=t.ma('MULTIPLY',k,t.st(cav,.1,.55,.74,1.))).outputs[0],'MULTIPLY')
    fine=t.noise(P,120.,3,.7); bp=t.n('Bump',Strength=.8,Distance=.007,Height=t.ma('ADD',lum(t,c),t.ma('MULTIPLY',fine,.16))); return t.set(Base_Color=c,Roughness=.88,Specular_IOR_Level=.25,Normal=bp)
def m_stone(name,nor=None,sc=1/1.3,uvs=1.,tint=(.92,.88,.81),lich=.9,earth=.10,world=False):
    """scanned stone in the clothes of Balearic limestone: colour from limestone pictures laid on from six sides, relief from the scan"""
    t=NT(name); ge=t.n('NewGeometry'); W=ge.outputs['Position']; oi=t.n('ObjectInfo'); P=W if world else t.vm('ADD',t.n('TexCoord').outputs['Object'],t.vm('SCALE',(3.1,5.7,9.2),t.ma('MULTIPLY',oi.outputs['Random'],7.)))
    if not world: sv=P.node.inputs[1].links[0].from_node; sv.inputs[0].default_value=(3.1,5.7,9.2)
    nz=t.n('SeparateXYZ',Vector=ge.outputs['Normal']).outputs[2]; Q=t.vm('SCALE',P,sc); A=t.im('rock_boulder_dry_Diffuse_2k.jpg',Q,True); B=t.im('rock_2_Diffuse_2k.jpg',t.vm('SCALE',P,sc*1.31),True); rock=t.mix(t.st(t.noise(P,1.7,3),.44,.60),A,B); rock=t.mix(1.,grey(t,rock,.45,.98),tint,'MULTIPLY')
    pt=ge.outputs['Pointiness']; k=t.st(pt,.44,.54,.42,1.18); rock=t.mix(1.,rock,t.n('CombineColor',Red=k,Green=t.ma('MULTIPLY',k,t.st(pt,.44,.5,.88,1.)),Blue=t.ma('MULTIPLY',k,t.st(pt,.44,.5,.76,1.))).outputs[0],'MULTIPLY'); rock=lichen(t,rock,P,nz,lich)
    if earth: z=t.n('SeparateXYZ',Vector=W).outputs[2]; rock=t.mix(t.ma('MULTIPLY',t.st(t.ma('ADD',z,t.ma('MULTIPLY',t.noise(P,5.,3),-.16)),6.0-.04+earth*.6,6.0-.14),.8),rock,(.19,.125,.080))
    rock=front(t,W,rock,.27); kw={}
    if nor: nm=t.n('NormalMap',_uv_map='UVMap',Strength=1.,Color=t.im(nor,t.vm('SCALE',t.n('UVMap',_uv_map='UVMap').outputs[0],uvs),col=False)); kw=dict(Normal=nm.outputs[0])
    bp=t.n('Bump',Strength=.45,Distance=.005,Height=lum(t,rock),**kw); return t.set(Base_Color=rock,Roughness=.86,Specular_IOR_Level=.28,Normal=bp)
def mesh_tri(name,co,tri,uv,ma=None,smooth=True):
    m=bpy.data.meshes.new(name); m.vertices.add(len(co)); m.vertices.foreach_set('co',np.ascontiguousarray(co,np.float32).ravel()); m.loops.add(tri.size); m.loops.foreach_set('vertex_index',np.ascontiguousarray(tri,np.int32).ravel()); m.polygons.add(len(tri)); m.polygons.foreach_set('loop_start',np.arange(0,tri.size,tri.shape[1],dtype=np.int32)); m.polygons.foreach_set('use_smooth',np.full(len(tri),smooth))
    if uv is not None: l=m.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.ascontiguousarray(uv,np.float32).ravel())
    m.update()
    if ma: m.materials.append(ma)
    return m
def put(name,me,loc=(0,0,0),rot=(0,0,0),sc=1.):
    o=link(bpy.data.objects.new(name,me)); o.location=loc; o.rotation_euler=[math.radians(a) for a in rot]; o.scale=sc if hasattr(sc,'__len__') else (sc,)*3; return o
_me={}
def rockmesh(n):
    if n not in _me:
        d=data(n); base=n
        for s in ('_a','_b','_c','_d','_e','_f','_g'):
            if n.endswith(s): base=n[:-2]
        res='2k' if base in ('namaqualand_boulder_02','namaqualand_boulder_05') else '1k'; mk='limestone_'+base; ma=bpy.data.materials.get(mk) or m_stone(mk,f'{base}_nor_gl_{res}.jpg'); _me[n]=mesh_tri(n,d['co'],d['tri'],d['uv'],ma)
    return _me[n]
def rock(n,x,y,z,rz=0,sc=1.,tilt=(0,0)): return put('st_'+n,rockmesh(n),(x,y,G['LED']+z),(tilt[0],tilt[1],rz),sc)
# ------------------------------------------------------------------ plants
WD=np.array([.55,-.83]); WD=WD/np.hypot(*WD)
def m_plant(name,ramp,tr=.45,foot=.55,rough=None):
    """ramp: colour over the number 'tone'; darker at the foot, light shines through"""
    t=NT(name); h=t.n('Attribute',_attribute_name='h').outputs['Fac']; tone=t.n('Attribute',_attribute_name='tone').outputs['Fac']; oi=t.n('ObjectInfo').outputs['Random']; r=t.n('ValToRGB',Fac=tone); e=r.color_ramp.elements
    for k,(p,c) in enumerate(ramp): (e[k] if k<2 else e.new(p)).position=p
    for x,(p,c) in zip(sorted(e,key=lambda q:q.position),ramp): x.color=(*c,1)
    k=t.ma('MULTIPLY',t.st(h,0.,.7,foot,1.08),t.ma('MULTIPLY_ADD',oi,.5,.75)); c=t.mix(1.,r.outputs[0],t.n('CombineColor',Red=k,Green=k,Blue=k).outputs[0],'MULTIPLY'); d=t.n('BsdfDiffuse',Color=c); tl=t.n('BsdfTranslucent',Color=t.mix(1.,c,(1.25,1.1,.8),'MULTIPLY')); mx=t.n('MixShader',i0=tr); t.put(mx.inputs[1],d.outputs[0]); t.put(mx.inputs[2],tl.outputs[0]); t.t.links.new(mx.outputs[0],t.out.inputs[0]); return t.m
def pmesh(name,g,ma):
    co,q,h,l,p,k=g; m=mesh_np(name,co,quads=q)
    for a,v in (('h',h),('tone',k)): m.attributes.new(a,'FLOAT','POINT').data.foreach_set('value',np.ascontiguousarray(v,np.float32))
    m.materials.append(ma); return m
class Flora:
    """plants that share a few shapes; every shape belongs to one strip across the wind, so that a gust runs over the ledge. bend: how far the tips give way (part of their length)"""
    def __init__(s,name,ma,make,shapes=5,strips=5,bend=.36,rest=.05,shake=.07):
        s.V=[]; s.ns=shapes; s.st=strips; s.name=name; s.b=(rest,bend,shake)
        for b in range(strips):
            for a in range(shapes): g=make(100*b+a+hash(name)%1); s.V.append(dict(m=pmesh(f'{name}_{b}_{a}',g,ma),co=g[0],h=g[2],l=g[3],p=g[4],at=[]))
    def add(s,x,y,z,sc=1.,rng=None,k=None): i=int(np.clip(((x*WD[0]+y*WD[1])+4)/8*s.st,0,s.st-1)); v=s.V[i*s.ns+(int(rng.integers(s.ns)) if k is None else k)]; o=link(bpy.data.objects.new(s.name,v['m'])); o.location=(x,y,z); o.scale=(sc*(1 if rng.random()<.5 else -1),sc,sc*rng.uniform(.88,1.12)); o.cycles.use_motion_blur=False; v['at'].append((x,y)); return o
    def move(s,ctx,t):
        r,a,f=s.b; w=2*math.pi*t/8
        for v in s.V:
            if not v['at']: continue
            x,y=np.mean(v['at'],0); g=float(ctx.gust(t,x,y)); ph,l,h,co=v['p'],v['l'],v['h'],v['co']; fl=(np.sin(w*9+ph)*.5+np.sin(w*13+ph*2.1)*.35+np.sin(w*5+ph*1.7)*.5)*(.25+.75*g); b=(r+a*g+f*fl)*l*h**1.9; c=co.copy(); c[:,0]+=b*WD[0]; c[:,1]+=b*WD[1]+.4*f*fl*l*h*h; c[:,2]-=.55*b*b/np.maximum(l*h,1e-3); v['m'].vertices.foreach_set('co',c.ravel()); v['m'].update()
class Savina:
    def __init__(s,ctx,x,y,z,H,seed,rot=0.):
        co,q,L=flora.savina(seed,H); s.o=np.array([x,y,z]); s.H=H; s.co=co.astype(np.float32); t=NT('savina_bark'); P=t.n('TexCoord').outputs['Object']; c=t.mix(t.st(t.noise(t.vm('MULTIPLY',P,(1,1,.12)),42.,4,.65),.35,.68),(.045,.032,.024),(.24,.19,.15)); s.m=mesh_np('savina_wood',co,quads=q); s.m.materials.append(t.set(Base_Color=c,Roughness=.9,Normal=t.n('Bump',Strength=.7,Distance=.01,Height=lum(t,c)))); o=put('savina_wood',s.m,(x,y,z)); o.cycles.use_motion_blur=False
        ma=m_plant('savina_leaf',[(0,(.020,.030,.016)),(.55,(.045,.055,.026)),(1.,(.105,.095,.040))],.22,.45); r=np.random.default_rng(seed); V=[pmesh(f'savina_{k}',flora.sprigs(k),ma) for k in range(5)]; s.L=L; s.ob=[]
        for k,(a,b,c,sc) in enumerate(L): e=put('savina_leaf',V[k%5],(x+a,y+b,z+c),(r.uniform(-30,30),r.uniform(-30,30),r.uniform(0,360)),sc*H/2.1); e.cycles.use_motion_blur=False; s.ob.append((e,e.rotation_euler.copy(),r.uniform(0,6.28)))
    def d(s,ctx,t,p): h=np.clip(p[...,2]/s.H,0,1.2); g=ctx.gust(t,s.o[0]+p[...,0],s.o[1]+p[...,1]); w=2*math.pi*t/8; a=.050*s.H*h**2*(g-.2)+.010*np.sin(w*6+p[...,0]*5+p[...,2]*3)*h; return a[...,None]*np.array([WD[0],WD[1],-.12])
    def move(s,ctx,t):
        s.m.vertices.foreach_set('co',(s.co+s.d(ctx,t,s.co)).astype(np.float32).ravel()); s.m.update(); D_=s.d(ctx,t,s.L[:,:3]); w=2*math.pi*t/8
        for (o,e,ph),l,d in zip(s.ob,s.L,D_): o.location=s.o+l[:3]+d; k=.09*float(np.hypot(*d[:2]))/.1; o.rotation_euler=(e[0]+k*.6+.035*math.sin(w*7+ph),e[1]+k*.4+.03*math.sin(w*11+ph*2),e[2])
# ------------------------------------------------------------------ build
def b_ground():
    d=data('ground'); m=mesh_tri('ledge_ground',d['co'],d['quad'],d['uv'],m_ground()); a=m.attributes.new('m','FLOAT_COLOR','POINT'); a.data.foreach_set('color',d['m'].ravel()); G['H']=(d['co'],d['shape']); G['M']=d['m']; return put('ledge_ground',m)
def height(x,y,what=0):
    """height of the ground at a place (nearest points of the net); what=1: share of earth there"""
    if 'grid' not in G:
        co=G['H'][0]; g=.02; X0,Y0=-6.,-4.2; n=(int(13/g),int(8/g)); Z=np.full(n[::-1],-9.,np.float32); S=np.zeros(n[::-1],np.float32); i=((co[:,0]-X0)/g).astype(int); j=((co[:,1]-Y0)/g).astype(int); k=(i>=0)&(j>=0)&(i<n[0])&(j<n[1]); np.maximum.at(Z,(j[k],i[k]),co[k,2]); np.maximum.at(S,(j[k],i[k]),G['M'][k,0]); G['grid']=(Z,S,X0,Y0,g)
    Z,S,X0,Y0,g=G['grid']; i=int((x-X0)/g); j=int((y-Y0)/g); w=Z[max(j-1,0):j+2,max(i-1,0):i+2]; q=w[w>-5]
    if what: return float(np.mean(S[max(j-1,0):j+2,max(i-1,0):i+2][w>-5])) if q.size else 0.
    return float(np.median(q)) if q.size else -9.
def m_table():
    """the slab: light grey-beige limestone with darker weathering in the hollows, water stains, crusts of lichen; colour laid on from six sides"""
    t=NT('limestone_table'); ge=t.n('NewGeometry'); P=ge.outputs['Position']; nz=t.n('SeparateXYZ',Vector=ge.outputs['Normal']).outputs[2]; cav=t.n('Attribute',_attribute_name='cav').outputs['Fac']; A=t.im('rock_boulder_dry_Diffuse_2k.jpg',t.vm('SCALE',P,1/1.15),True); B=t.im('rock_2_Diffuse_2k.jpg',t.vm('SCALE',P,1/.80),True); C=t.im('marble_rock_01_Diffuse_2k.jpg',t.vm('SCALE',P,1/.95),True)
    c=t.mix(t.st(t.noise(P,2.3,3),.42,.62),A,B); c=t.mix(t.ma('MULTIPLY',t.st(t.noise(t.vm('ADD',P,(3,1,7)),1.6,3),.45,.62),.65),c,C); dt=lum(t,t.im('rock_2_Diffuse_2k.jpg',t.vm('MULTIPLY_ADD',P,(4.3,4.3,4.3)),True)); dk=t.ma('MULTIPLY',t.st(dt,.05,.62,.62,1.42),t.st(t.noise(P,820.,2,.6),.30,.72,.90,1.09)); dk=t.mix(1.,(1.,1.,1.),dk); c=t.mix(1.,c,dk,'MULTIPLY'); c=grey(t,c,.55,1.0); st=t.noise(t.vm('MULTIPLY',P,(1.,1.,.16)),9.,4,.62); c=t.mix(t.ma('MULTIPLY',t.st(st,.50,.72),t.st(nz,.5,.1,0.,.45)),c,(.105,.10,.09))          # rain has left dark runs on the walls
    k=t.st(cav,.08,.80,.36,1.16); c=t.mix(1.,c,t.n('CombineColor',Red=k,Green=t.ma('MULTIPLY',k,t.st(cav,.12,.55,.90,1.)),Blue=t.ma('MULTIPLY',k,t.st(cav,.12,.55,.80,1.))).outputs[0],'MULTIPLY'); c=lichen(t,c,P,nz,.72); z=t.n('SeparateXYZ',Vector=P).outputs[2]; c=t.mix(t.st(t.ma('ADD',z,t.ma('MULTIPLY',t.noise(P,5.,3),-.16)),6.05,5.92,0.,.8),c,(.165,.115,.078))
    fine=t.noise(P,210.,3,.7); bp=t.n('Bump',Strength=.6,Distance=.0035,Height=t.ma('ADD',t.ma('ADD',lum(t,c),t.ma('MULTIPLY',fine,.22)),t.ma('MULTIPLY',dt,.35))); return t.set(Base_Color=c,Roughness=.84,Specular_IOR_Level=.3,Normal=bp)
def b_table():
    d=data('table'); co=d['co'].copy(); co[:,2]+=G['LED']; m=mesh_tri('table_stone',co,d['quad'],None,m_table()); a=m.attributes.new('cav','FLOAT','POINT'); a.data.foreach_set('value',d['cav']); k=co[:,2]>G['TOP']-.05; G['T']=co[k]; return put('table_stone',m)
def top(x,y,r=.012):
    """height of the stone's upper side near a place"""
    c=G['T']; k=(np.abs(c[:,0]-x)<r)&(np.abs(c[:,1]-y)<r); return float(c[k,2].max()) if k.any() else G['TOP']-.004
# ------------------------------------------------------------------ things on the table
def lathe(name,pr,ma,n=48,wob=0.,seed=1):
    a=np.linspace(0,2*np.pi,n,endpoint=False); r=np.random.default_rng(seed).normal(0,1,3); R=np.array([p[0] for p in pr])[:,None]*(1+wob*(r[0]*np.cos(2*a+1)+r[1]*np.cos(3*a+2))[None]); Z=np.array([p[1] for p in pr])[:,None]*np.ones((1,n)); co=np.stack([R*np.cos(a),R*np.sin(a),Z],-1).reshape(-1,3); k=len(pr); i=np.arange(k*n).reshape(k,n); j=np.roll(i,-1,1); m=mesh_tri(name,co,np.stack([i[:-1],j[:-1],j[1:],i[1:]],-1).reshape(-1,4),None,ma); return m
def m_glass():
    """old thin panes: clear, a little mirror at flat angles, a veil of dust that glows when the flame is behind it"""
    t=NT('thin_glass'); fr=t.n('LayerWeight',Blend=.18).outputs[0]; P=t.n('TexCoord').outputs['Object']; z=t.n('SeparateXYZ',Vector=P).outputs[2]; veil=t.ma('ADD',t.st(t.noise(P,26.,4,.6),.42,.80,.020,.075),t.st(z,.10,.055,0.,.12)); tr=t.n('BsdfTransparent',Color=(.985,.965,.92)); gl=t.n('BsdfGlossy',Color=(1,1,1),Roughness=.05); d1=t.n('BsdfDiffuse',Color=(.55,.42,.27)); d2=t.n('BsdfTranslucent',Color=(.80,.58,.34)); du=t.n('MixShader',i0=.6); t.put(du.inputs[1],d1.outputs[0]); t.put(du.inputs[2],d2.outputs[0])
    m1=t.n('MixShader',i0=t.ma('MULTIPLY_ADD',fr,.42,.015)); t.put(m1.inputs[1],tr.outputs[0]); t.put(m1.inputs[2],gl.outputs[0]); m2=t.n('MixShader',i0=veil); t.put(m2.inputs[1],m1.outputs[0]); t.put(m2.inputs[2],du.outputs[0]); t.t.links.new(m2.outputs[0],t.out.inputs[0]); return t.m
def tint(m,c):
    """makes the colour picture of a loaded material darker or older"""
    nt=m.node_tree; b=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0].inputs['Base Color']
    if b.links: x=nt.nodes.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1.; x.inputs[7].default_value=(*c,1); nt.links.new(b.links[0].from_socket,x.inputs[6]); nt.links.new(x.outputs[2],b)
def b_lantern(ctx):
    x,y=G['LAN']; rz=G['LRZ']; r=ctx.bring('wooden_lantern_01',(x,y,G['TOP']+.0105),rz,1.0); g=m_glass(); z0=G['TOP']+.0105; G['lantern']=r
    for o in list(r.children):
        k=[i for i,s in enumerate(o.material_slots) if s.material and 'glass' in s.material.name]
        for i in k: o.material_slots[i].material=g
        for sl in o.material_slots:
            if sl.material and 'glass' not in sl.material.name and not sl.material.get('old'): tint(sl.material,(.62,.57,.52)); sl.material['old']=1
        if 'handle' in o.name:                                                                          # the wire handle lies on the roof
            o.data=o.data.copy(); M=o.matrix_local.copy(); H=M.inverted()@Matrix.Translation((0,0,.351))@Matrix.Rotation(math.radians(-79),4,'X')@Matrix.Translation((0,0,-.351))@M; o.data.transform(H)
        if k:                                                                                           # panes as things of their own: they throw no shadow
            me=o.data; mi=np.empty(len(me.polygons),np.int32); me.polygons.foreach_get('material_index',mi); isg=np.isin(mi,k); e=o.copy(); e.data=me.copy(); link(e); e.parent=o.parent; e.matrix_parent_inverse=o.matrix_parent_inverse; import bmesh
            for ob,dele in ((o,isg),(e,~isg)):
                bm=bmesh.new(); bm.from_mesh(ob.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[f for f in bm.faces if dele[f.index]],context='FACES'); bm.to_mesh(ob.data); bm.free()
            e.visible_shadow=False; e.visible_diffuse=False
    # flame: a drop on the wick, bright yellow in the middle, orange at the rim, blue at the foot
    n=32; a=np.linspace(0,2*np.pi,n,endpoint=False); k=26; s=np.linspace(0,1,k); rad=.0090*np.sin(np.pi*np.clip(s,0,1)**.60)**1.10*(1-.22*s); co=np.array([[rad[i]*np.cos(b),rad[i]*np.sin(b),s[i]] for i in range(k) for b in a]); q=np.array([[j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i] for j in range(k-1) for i in range(n)]); m=mesh_np('flame',co,quads=q); at=m.attributes.new('h','FLOAT','POINT'); at.data.foreach_set('value',np.repeat(s,n).astype(np.float32))
    t=NT('flame'); h=t.n('Attribute',_attribute_name='h').outputs['Fac']; f=t.n('LayerWeight',Blend=.35).outputs[1]; c=t.mix(t.st(f,.30,.98),(1.,.66,.25),(1.,.25,.035)); c=t.mix(t.st(h,.20,.02),c,(.10,.12,.55)); e=t.n('Emission',Color=c,Strength=t.ma('MULTIPLY',t.st(h,.0,.32,1.5,G['FL']),t.st(f,1.,.3,.45,1.))); t.t.links.new(e.outputs[0],t.out.inputs[0]); t.m.cycles.emission_sampling='NONE'; m.materials.append(t.m)
    o=put('flame',m,(x,y,z0+.187)); o.scale=(1,1,.052); o.visible_shadow=False; o.visible_diffuse=False; o.cycles.use_motion_blur=False; G['flame']=(o,m,co.astype(np.float32))
    # wax: a shell round the candle of the model, light shines through its upper end
    t=NT('wax'); P=t.n('TexCoord').outputs['Object']; zz=t.n('SeparateXYZ',Vector=P).outputs[2]; g_=t.ma('POWER',t.st(zz,.135,.200),1.6); c=t.mix(t.st(t.noise(P,60.,3),.35,.7),(.66,.50,.30),(.80,.66,.44)); t.set(Base_Color=c,Roughness=.45,Emission_Color=t.mix(g_,(1.,.30,.07),(1.,.50,.17)),Emission_Strength=t.ma('MULTIPLY_ADD',g_,1.9,.10)); t.m.cycles.emission_sampling='NONE'
    w_=put('wax',lathe('wax',[(.0245,.066),(.0222,.071),(.0205,.080),(.0203,.120),(.0201,.165),(.0204,.186),(.0200,.1965),(.0186,.1990),(.0160,.1968),(.0110,.1945),(.0040,.1940)],t.m,40,.012,5),(x,y,z0)); w_.visible_shadow=False; w_.visible_diffuse=False
    l=bpy.data.lights.new('lantern','POINT'); l.color=(1.,.47,.14); l.shadow_soft_size=.022; l.energy=G['LP']; lo=link(bpy.data.objects.new('lantern_light',l)); lo.location=(x,y,z0+.214); lo.visible_camera=False; lo.visible_glossy=False; G['light']=lo
    own=bpy.data.collections.new('lantern_itself'); [own.objects.link(o) for o in ctx.sc.objects if o.name.startswith('wooden_lantern') and o.type=='MESH']; rest=bpy.data.collections.new('all_but_lantern'); [rest.objects.link(o) for o in own.objects]
    l2=l.copy(); l2.energy=G['LP2']; o2=link(bpy.data.objects.new('lantern_inside',l2)); o2.location=lo.location; o2.visible_camera=False; o2.visible_glossy=False; G['light2']=o2; o2.light_linking.receiver_collection=own; lo.light_linking.receiver_collection=rest
    for c in rest.collection_objects: c.light_linking.link_state='EXCLUDE'
def b_compass(ctx):
    r=ctx.bring('seadogs_compass',(0,0,G['TOP']),0,1.05); G['compass']=r; G['needle']=[o for o in r.children if 'needle' in o.name][0]
def b_ink(ctx):
    """dark glazed stoneware with ink, a goose quill in it"""
    x,y=G['INK']; t=NT('old_glaze'); P=t.n('TexCoord').outputs['Object']; nz=t.n('SeparateXYZ',Vector=t.n('NewGeometry').outputs['Normal']).outputs[2]; a=t.noise(P,46.,4,.6); c=t.mix(t.st(a,.38,.66),(.045,.024,.014),(.17,.092,.048)); du=t.ma('MULTIPLY',t.st(nz,.25,.95),t.st(t.noise(P,90.,3),.35,.65,.15,.62)); c=t.mix(du,c,(.27,.22,.17)); ma=t.set(Base_Color=c,Roughness=t.ma('MULTIPLY_ADD',du,.5,.24),Normal=t.n('Bump',Strength=.35,Distance=.0012,Height=t.noise(P,70.,2)))
    pr=[(.0,.0),(.029,.0),(.0325,.003),(.0345,.010),(.0350,.018),(.0335,.026),(.0290,.0325),(.0215,.0365),(.0178,.0385),(.0172,.0410),(.0190,.0435),(.0200,.0452),(.0190,.0466),(.0165,.0463),(.0150,.0440),(.0150,.0360)]; put('inkwell',lathe('inkwell',pr,ma,64,.006,2),(x,y,G['TOP']+.0003))
    t=NT('ink'); put('ink',lathe('ink',[(0,.0385),(.0125,.0385),(.0149,.0389),(.0151,.0396)],t.set(Base_Color=(.012,.005,.006),Roughness=.06,Specular_IOR_Level=.5),40),(x,y,G['TOP']))
    g=flora.quill(.265); ma=m_plant('goose_quill',[(0,(.10,.075,.05)),(.45,(.27,.22,.18)),(.62,(.66,.55,.38)),(.80,(.62,.57,.50)),(1.,(.82,.78,.70))],.38,1.); m=pmesh('quill',g,ma); o=put('quill',m,(x-.006,y-.006,G['TOP']+.012)); az,le=G['QAZ'],G['QLE']; o.rotation_mode='QUATERNION'; ax=Vector((math.sin(math.radians(az)),math.cos(math.radians(az)),0)); o.rotation_quaternion=Quaternion(Vector((0,0,1)).cross(ax).normalized(),math.radians(le))@Quaternion((0,0,1),math.radians(G['QTW'])); o.cycles.use_motion_blur=False; G['quill']=(o,m,g[0],g[2],o.rotation_quaternion.copy())
def b_pebble(ctx):
    """a stone from the beach, round and grey with a white vein: weight on the far right corner"""
    n,k=72,40; u=np.linspace(0,2*np.pi,n,endpoint=False); v=np.linspace(-np.pi/2,np.pi/2,k); V,U=np.meshgrid(v,u,indexing='ij'); d=np.stack([np.cos(V)*np.cos(U),np.cos(V)*np.sin(U),np.sin(V)],-1); r=1+.050*np.sin(2.1*d[...,0]+1.3*d[...,1]+1)+.045*np.sin(2.7*d[...,1]-1.9*d[...,2]+2)+.018*np.sin(6*d[...,0]+4*d[...,2]); co=(d*r[...,None]*np.array([.034,.027,.0175])).reshape(-1,3); co[:,2]-=co[:,2].min(); i=np.arange(k*n).reshape(k,n); j=np.roll(i,-1,1)
    t=NT('beach_stone'); P=t.n('TexCoord').outputs['Object']; a=t.noise(P,60.,5,.65); c=t.mix(t.st(a,.35,.68),(.17,.165,.155),(.36,.345,.315)); w=t.n('SeparateXYZ',Vector=t.vm('ADD',P,t.vm('SCALE',t.n('TexNoise',Vector=P,Scale=30.).outputs[1],.010))).outputs; ve=t.ma('ABSOLUTE',t.ma('MULTIPLY_ADD',w[0],1.,t.ma('MULTIPLY_ADD',w[2],.6,-.017))); c=t.mix(t.st(ve,.0016,.0005),c,(.66,.63,.57)); m=mesh_tri('beach_stone',co,np.stack([i[:-1],j[:-1],j[1:],i[1:]],-1).reshape(-1,4),None,t.set(Base_Color=c,Roughness=.62,Normal=t.n('Bump',Strength=.3,Distance=.0008,Height=t.noise(P,420.,3)))); G['weight']=put('beach_stone',m,(0,0,G['TOP']))
def b_roll(ctx):
    """a second chart, rolled up, tied with a leather strap whose end lies on the stone"""
    x,y,rz=G['ROLL']; rng=np.random.default_rng(8); nt,nl=260,60; th=np.linspace(0,2*np.pi*3.35,nt); l=np.linspace(-.175,.175,nl); TH,Lg=np.meshgrid(th,l,indexing='ij'); R=.0105+.00118*TH/(2*np.pi)*1.9+.0007*np.sin(3*TH+Lg*9)+.0006*np.sin(5*Lg*30+TH); Lg=Lg+.0022*np.sin(TH*1.7+1)*np.sign(Lg)*(np.abs(Lg)>.17)+.0012*np.sin(TH*9.3)*(np.abs(Lg)>.174); fl=(TH/th[-1])**14*.004; co=np.stack([Lg,(R+fl)*np.cos(TH+.6),(R+fl)*np.sin(TH+.6)],-1).reshape(-1,3); zb=-co[:,2].min(); co[:,2]+=zb; i=np.arange(nt*nl).reshape(nt,nl); q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4)
    t=NT('old_parchment'); P=t.n('TexCoord').outputs['Object']; a=t.noise(P,9.,5,.62); c=t.mix(t.st(a,.33,.70),(.50,.35,.19),(.70,.555,.355)); xx=t.ma('ABSOLUTE',t.n('SeparateXYZ',Vector=P).outputs[0]); c=t.mix(t.ma('MULTIPLY',t.st(xx,.135,.178),.65),c,(.21,.125,.060)); c=t.mix(t.st(t.noise(P,38.,3),.62,.74,0.,.5),c,(.27,.17,.09)); d=t.n('BsdfTranslucent',Color=c); mx=t.n('MixShader',i0=.16); t.put(mx.inputs[1],t.b.outputs[0]); t.put(mx.inputs[2],d.outputs[0]); t.t.links.new(mx.outputs[0],t.out.inputs[0]); m=mesh_tri('rolled_chart',co,q,None,t.set(Base_Color=c,Roughness=.8,Specular_IOR_Level=.25,Normal=t.n('Bump',Strength=.35,Distance=.0012,Height=t.noise(P,75.,4,.6)))); ro=float(R.max()); ca_,sa_=math.cos(math.radians(rz)),math.sin(math.radians(rz)); W=lambda a,b:(x+a*ca_-b*sa_,y+a*sa_+b*ca_); zr=max(top(*W(a,0)) for a in np.linspace(-.15,.15,9)); o=put('rolled_chart',m,(x,y,zr-.0012),(0,0,rz))
    # strap: two turns round the roll, then down to the stone and along it
    w=.0085; s=np.linspace(0,1,150); a=np.pi*1.5+s*2*np.pi*2.0; turn=np.stack([.018+.012*s,(ro+.0016)*np.cos(a),zb+(ro+.0016)*np.sin(a)],1); f=np.linspace(0,1,70)[1:]; tail=np.stack([.030+.075*f+.014*np.sin(f*5.),-.004-.150*f**1.1+.018*np.sin(f*4),.0022+.0055*np.clip(np.sin(f*9.)-.15,0,1)*(1-f)],1); tail[:,2]+=np.array([top(*W(a,b),.006) for a,b in tail[:,:2]])-zr+.0012; C=np.concatenate([turn,tail]); T=flora.unit(np.gradient(C,axis=0)); up=np.concatenate([np.stack([0*a,np.cos(a),np.sin(a)],1),np.tile([0,0,1.],(len(tail),1))]); S=flora.unit(np.cross(T,up)); Wd=np.full(len(C),w); Wd[-9:]*=np.linspace(1,.35,9); th_=.0011; co=np.concatenate([np.stack([C-S*Wd[:,None]/2,C-S*Wd[:,None]*.42+up*th_,C+S*Wd[:,None]*.42+up*th_,C+S*Wd[:,None]/2],1)]).reshape(-1,3); i=np.arange(len(C)*4).reshape(-1,4); q=np.concatenate([np.stack([i[:-1,k],i[1:,k],i[1:,(k+1)%4],i[:-1,(k+1)%4]],-1) for k in range(4)]); t=NT('worn_leather'); P=t.n('TexCoord').outputs['Object']; c=t.mix(t.st(t.noise(P,65.,4,.65),.35,.70),(.055,.026,.013),(.20,.105,.050)); m=mesh_tri('strap',co,q,None,t.set(Base_Color=c,Roughness=.58,Normal=t.n('Bump',Strength=.4,Distance=.0007,Height=t.noise(P,300.,3)))); put('strap',m,(x,y,zr-.0012),(0,0,rz))
# ------------------------------------------------------------------ build
CLEAR=[(-.50,-.30,.27),(.07,-.12,.23)]                                                                   # nothing under feet and paws
def free(x,y,r=0.): return all(math.hypot(x-a,y-b)>c+r for a,b,c in CLEAR) and not (-.12-r<x<1.80+r and .30-r<y<1.45+r)
def build(ctx):
    G.clear(); _me.clear(); G.update(LED=ctx.LED,TOP=ctx.TOP,TBL=ctx.TBL,LAN=(1.460,.950),LRZ=184.,LP=22.,LP0=45.,LP2=2.2,FL=50.,INK=(.995,.735),QAZ=2.,QLE=33.,QTW=70.,ROLL=(1.165,.585,-9.),SIDE=(4.8,(1.,.62,.42),14.,104.,20.)); rng=np.random.default_rng(5); before={o.name for o in ctx.sc.objects}
    b_ground(); b_table(); b_lantern(ctx); b_compass(ctx); b_ink(ctx); b_pebble(ctx); b_roll(ctx)
    # big stones: left and right frame, low ones in the corners near the last place of the camera
    for a in ROCKS: rock(*a)
    for k in range(230):                                                                                 # pebbles
        x,y=(rng.uniform(-2.4,2.6),rng.uniform(-2.9,1.9)) if k>70 else (rng.normal(-.2,.75),rng.normal(-.35,.5)); z=height(x,y); e=height(x,y,1)
        if z<5.86 or not free(x,y,-.06) or (e<.25 and rng.random()<.65): continue
        n=('namaqualand_stones_01_a','namaqualand_stones_01_c','namaqualand_stones_01_d','namaqualand_stones_01_e','namaqualand_rocks_01_b','namaqualand_rocks_01_c')[rng.integers(6)]; sc=float(np.exp(rng.normal(-1.15,.45)))*(.62 if 'rocks' in n else 1.); sc=min(sc,.75 if free(x,y,.25) else .34); put('pebble',rockmesh(n),(x,y,z-.016*sc),(rng.uniform(-18,18),rng.uniform(-18,18),rng.uniform(0,360)),sc)
    dry=m_plant('dry_grass',[(0,(.20,.135,.055)),(.45,(.52,.375,.165)),(.55,(.42,.31,.15)),(.85,(.56,.41,.20)),(1,(.70,.60,.42))]); g1=Flora('grass',dry,lambda k:flora.tuft(k,n=62,L=.25,spread=.050,stalks=2,SL=.33),4,5); g2=Flora('oat',dry,lambda k:flora.tuft(k+7,n=44,L=.29,spread=.045,stalks=8,SL=.47),2,4); g3=Flora('hare',dry,lambda k:flora.tuft(k+13,n=36,L=.20,spread=.05,hares=9,HL=.29),2,3)
    ros=Flora('rosemary',m_plant('rosemary',[(0,(.055,.038,.026)),(.3,(.040,.050,.030)),(.65,(.085,.100,.060)),(1,(.30,.27,.46))],.25,.35),lambda k:flora.leafy(k+3,58,.42,(.06,-.09),50,.024,.0034,flower=.5),1,4,.10,.02,.022); thy=Flora('thyme',m_plant('thyme',[(0,(.060,.036,.024)),(.3,(.050,.056,.034)),(.65,(.105,.110,.070)),(1,(.40,.25,.36))],.25,.35),lambda k:flora.leafy(k+4,90,.15,(.0,.0),26,.009,.0036,75.,2.2),1,4,.06,.01,.014); G['plants']=[g1,g2,g3,ros,thy]
    for x,y,s,w in PLANTS: g=dict(g=g1,o=g2,h=g3,r=ros,t=thy)[w]; g.add(x,y,height(x,y)-.010,s,rng)
    for k in range(900):                                                                                 # grass where earth lies in the joints
        x,y=rng.uniform(-3.6,3.6),rng.uniform(-2.7,2.3); e=height(x,y,1); z=height(x,y)
        if z<5.80 or e<.45 or not free(x,y,.12): continue
        d=math.hypot(x+.2,y+.3); s=rng.uniform(.35,.95)*(.55 if d<.95 else 1.); s=min(s,.42) if -1.0<x<.55 and -2.2<y<-.1 else s; u=rng.random(); (g1 if u<.72 else g3 if u<.80 else g2 if u<.90 else thy).add(x,y,z-.012,s*(1. if u<.90 else 1.1),rng)
    G['trees']=[Savina(ctx,x,y,height(x,y)-.05 if height(x,y)>5.4 else 5.75,H,sd) for x,y,H,sd in TREES]; G['mine']=[o.name for o in ctx.sc.objects if o.name not in before]; side_light()
ROCKS=[('boulder_01',-2.75,.85,-.16,35,.70),('rock_moss_set_02_c',2.55,1.25,-.18,20,.62),('rock_moss_set_02_a',-1.75,1.35,-.18,-30,.50),
       ('rock_moss_set_02_e',-.66,-2.62,-.07,200,.36),('rock_moss_set_02_g',.90,-2.62,-.06,20,.32),('namaqualand_boulder_02',2.75,-.25,-.25,60,.50),('rock_moss_set_02_b',-1.62,-1.70,-.14,120,.60),('namaqualand_boulders_01_a',1.80,-1.75,-.05,40,1.25)]
PLANTS=[(-.30,-2.62,.85,'g'),(-.34,-2.40,.95,'o'),(-.55,-2.32,.95,'g'),(-.84,-2.22,.95,'h'),(-1.05,-2.40,1.05,'o'),(-.20,-2.50,.45,'g'),(.62,-2.68,.75,'g'),(.70,-2.36,.95,'o'),(.88,-2.28,.85,'h'),(1.10,-2.25,.95,'g'),(1.25,-2.40,1.05,'o'),(.58,-2.38,.45,'g'),
        (-2.15,.55,1.2,'r'),(-1.95,-.55,.9,'r'),(2.15,.75,1.0,'r'),(2.35,-1.05,1.05,'r'),(-1.35,.95,1.1,'t'),(-1.15,.35,.9,'t'),(1.95,.15,1.1,'t'),(1.75,-1.05,1.0,'t'),(-1.25,-1.15,1.0,'t')]
TREES=[(-3.35,1.05,2.1,7)]
ROCK_AZ=2.5                                                                                              # the needle shows the way to the rock
def flick(t,s=0.):
    w=2*math.pi*t/8; return .42*math.sin(7*w+.4+s)+.30*math.sin(11*w+2.1+s*2)+.22*math.sin(17*w+4.4+s*3)+.14*math.sin(29*w+1.2+s)
def side_light():
    """a large soft light from the right, from the same side as the lamp of the rock (rock.py), only for the things of the ledge: without it the shaded side of everything sinks into black in the look of the film"""
    e,c,size,az,el=G['SIDE']; l=bpy.data.lights.new('ledge_side','SUN'); l.energy=e; l.color=c; l.angle=math.radians(size); o=link(bpy.data.objects.new('ledge_side',l)); a,b=math.radians(az),math.radians(el); o.rotation_mode='QUATERNION'; o.rotation_quaternion=Vector((math.sin(a)*math.cos(b),math.cos(a)*math.cos(b),math.sin(b))).to_track_quat('Z','Y')
    k=bpy.data.collections.new('ledge_lit'); [k.objects.link(bpy.data.objects[n]) for n in G['mine'] if n in bpy.data.objects and bpy.data.objects[n].type=='MESH']; o.light_linking.receiver_collection=k
def own_light(ctx):
    """the ledge is lit by sky, sun and lantern only. rock.py has a strong orange side lamp for the rock alone; sea.py hands every sun lamp to everything but the sea, so that lamp would also shine on the ledge (four times the light of the sky). The things of the ledge are taken out of it"""
    for o in list(bpy.data.objects):
        if o.type!='LIGHT' or o.data.type!='SUN': continue
        r,b=o.light_linking.receiver_collection,o.light_linking.blocker_collection
        if not (r and b) or r==b or any(c.light_linking.link_state!='EXCLUDE' for c in r.collection_objects): continue
        n=bpy.data.collections.new('side_lamp_not_ledge'); q={x for x in r.objects}|{bpy.data.objects[k] for k in G['mine'] if k in bpy.data.objects}; [n.objects.link(x) for x in q]
        for c in n.collection_objects: c.light_linking.link_state='EXCLUDE'
        o.light_linking.receiver_collection=n; print('ledge: not lit by',o.name)
def animate(ctx,t):
    if 'placed' not in G:                                                                               # the chart is built after the ledge: its places are read when the first picture is made
        own_light(ctx); c=ctx.data.get('chart') or {}; G['placed']=1; x,y=G['TBL']; a=c.get('compass',(x-.20,y-.18,G['TOP']+.003)); b=c.get('stone',(x+.24,y+.25,G['TOP']+.003)); G['compass'].location=a; G['compass'].rotation_euler=(0,0,math.radians(G.get('CRZ',38))); G['weight'].location=b; G['weight'].rotation_euler=(0,0,math.radians(25))
    for g in G['plants']: g.move(ctx,t)
    for g in G['trees']: g.move(ctx,t)
    x,y=G['LAN']; f=flick(t); k=min(max((t-3.4)/2.6,0),1); k=k*k*(3-2*k); G['light'].data.energy=(G['LP0']+(G['LP']-G['LP0'])*k)*(1+.12*f); G['light2'].data.energy=G['LP2']*(1+.12*f); o,m,co=G['flame']; h=co[:,2]; c=co.copy(); lx=.0040*flick(t,1.3)+.0015; ly=.003*flick(t,2.6)-.001; c[:,0]+=lx*h**2; c[:,1]+=ly*h**2; c[:,:2]*=(1+.05*flick(t,4.)); m.vertices.foreach_set('co',c.ravel().astype(np.float32)); m.update(); o.scale=(1,1,.052*(1+.13*f)); G['light'].location=G['light2'].location=(x+lx*.5,y+ly*.5,G['TOP']+.2245+.003*f)
    w=2*math.pi*t/8; n=G['needle']; n.rotation_mode='XYZ'; n.rotation_euler=(0,0,math.radians(-ROCK_AZ-G.get('CRZ',38)+1.6*math.sin(9*w+.3)*(.5+.5*math.sin(w+1))+.9*math.sin(14*w+2)+2.*math.sin(2*w)))
    o,m,co,h,q0=G['quill']; g=float(ctx.gust(t,G['INK'][0],G['INK'][1])); tw=.5*math.sin(13*w+1)+.35*math.sin(21*w+2.2)+.3*math.sin(8*w); R=q0.to_matrix().transposed(); d=np.array(R@Vector((WD[0],WD[1],0))); c=co.copy(); th=min(max((t-10.47)/1.5,0),1); th=1+1.3*th*th*(3-2*th)
    if th>1: ce=np.repeat(co[:168].reshape(24,7,3).mean(1),7,0); c[:168]=ce+(co[:168]-ce)*th      # from far away the shaft is thinner than a pixel and the vane seems to float: it grows a little while the camera comes to rest
    k=np.clip((h-.12)/.88,0,1); fl=.0016*np.sin(w*27+h*16+co[:,1]*260)*np.clip((h-.35)/.5,0,1)*np.clip(np.abs(co[:,1])/.010,0,1); c+=((.004+.011*g+.0040*tw*(.35+g))*k**2)[:,None]*d; c[:,0]+=fl*(.35+g); m.vertices.foreach_set('co',c.ravel().astype(np.float32)); m.update()
