# the evening sky: "The Sky Is On Fire" (Poly Haven, CC0). Two pictures: light and reflections use the small one, exactly as the stand-in did; the camera sees a crop of the 16k one with slowly drifting clouds
# position: the glow sits at ctx.SUN_AZ; strength of the world: K; strength/colour/size of the sun lamp: SUN. The horizon is z=0 seen from the camera = elevation 0 of the sky (row in the middle of the picture)
from fx import *
D=F+'/parts/sky/'; K=.42; SUN=(5.,(1.,.50,.20),1.2)
AZ0,AZ1,EL0,EL1=-58.,42.,-1.,54.           # part of the 16k picture in view.npy (made by bake.py), degrees from the sunset / above the horizon
DRIFT=(.30,.62)                            # degrees that the clouds move in one loop of 8 s, near the horizon and high up, away from the sun
_n={}
class Calc:
    """small helper to write shader maths as formulas"""
    def __init__(s,nt): s.nt=nt
    def op(s,o,*a,clamp=False):
        n=s.nt.nodes.new('ShaderNodeMath'); n.operation=o; n.use_clamp=clamp
        for i,v in enumerate(a):
            if isinstance(v,(int,float)): n.inputs[i].default_value=v
            else: s.nt.links.new(v,n.inputs[i])
        return n.outputs[0]
    def smooth(s,x,a,b):
        n=s.nt.nodes.new('ShaderNodeMapRange'); n.interpolation_type='SMOOTHSTEP'; s.nt.links.new(x,n.inputs[0]); n.inputs[1].default_value=a; n.inputs[2].default_value=b; n.inputs[3].default_value=0; n.inputs[4].default_value=1; return n.outputs[0]
    def val(s,v,name): n=s.nt.nodes.new('ShaderNodeValue'); n.outputs[0].default_value=v; n.name=name; _n[name]=n; return n.outputs[0]
    def mix(s,f,a,b):
        n=s.nt.nodes.new('ShaderNodeMix'); n.data_type='RGBA'; n.clamp_factor=False
        for k,v in ((0,f),(6,a),(7,b)):
            if isinstance(v,(int,float)): n.inputs[k].default_value=v
            elif isinstance(v,tuple): n.inputs[k].default_value=(*v,1)
            else: s.nt.links.new(v,n.inputs[k])
        return n.outputs[2]
def picture(name,a):
    h,w,_=a.shape; im=bpy.data.images.new(name,w,h,float_buffer=True); im.colorspace_settings.name='Non-Color'; B=np.ones((h,w,4),np.float32); B[...,:3]=a[::-1]; im.pixels.foreach_set(B.ravel()); im.pack(); return im
def build(ctx):
    a=np.load(F+'/hdri/fire_2k_c.npy'); h,w,_=a.shape; hz=h//2; a[hz:]=a[hz-6:hz-2].mean(0)[None]*.35; small=picture('sky',a)
    big=picture('sky_big',np.load(D+'view.npy').astype(np.float32))
    wd=bpy.data.worlds.new('w'); ctx.sc.world=wd; wd.use_nodes=True; nt=wd.node_tree; N,L=nt.nodes,nt.links; bg=[n for n in N if n.type=='BACKGROUND'][0]; bg.inputs[1].default_value=K; C=Calc(nt)
    tc=N.new('ShaderNodeTexCoord'); e=N.new('ShaderNodeTexEnvironment'); e.image=small; mp=N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(0,0,-math.radians(90-ctx.SUN_AZ)); L.new(tc.outputs['Generated'],mp.inputs[0]); L.new(mp.outputs[0],e.inputs[0])
    # the sky the camera sees: azimuth and elevation in degrees, measured from the sunset
    nv=N.new('ShaderNodeVectorMath'); nv.operation='NORMALIZE'; L.new(tc.outputs['Generated'],nv.inputs[0]); sp=N.new('ShaderNodeSeparateXYZ'); L.new(nv.outputs[0],sp.inputs[0]); x,y,z=sp.outputs
    A=C.op('SUBTRACT',C.op('MULTIPLY',C.op('ARCTAN2',x,y),180/math.pi),ctx.SUN_AZ); E=C.op('MULTIPLY',C.op('ARCSINE',z),180/math.pi)
    r=C.op('SQRT',C.op('ADD',C.op('ADD',C.op('MULTIPLY',A,A),C.op('MULTIPLY',E,E)),4.)); mag=C.op('MULTIPLY',C.op('MULTIPLY_ADD',C.smooth(E,2.,45.),DRIFT[1]-DRIFT[0],DRIFT[0]),C.smooth(E,.6,6.)); q=C.op('DIVIDE',mag,r); cols=[]
    for i in range(3):
        s=C.op('SUBTRACT',1.,C.op('MULTIPLY',q,C.val(0.,f'drift{i}'))); u=C.op('DIVIDE',C.op('SUBTRACT',C.op('MULTIPLY',A,s),AZ0),AZ1-AZ0); v=C.op('DIVIDE',C.op('SUBTRACT',C.op('MULTIPLY',E,s),EL0),EL1-EL0); cb=N.new('ShaderNodeCombineXYZ'); L.new(u,cb.inputs[0]); L.new(v,cb.inputs[1]); im=N.new('ShaderNodeTexImage'); im.image=big; im.extension='EXTEND'; L.new(cb.outputs[0],im.inputs[0]); cols.append(im.outputs[0])
    see=C.mix(C.val(0.,'blend2'),C.mix(C.val(0.,'blend1'),cols[0],cols[1]),cols[2]); lp=N.new('ShaderNodeLightPath'); L.new(C.mix(lp.outputs['Is Camera Ray'],e.outputs[0],see),bg.inputs[0])
    try: wd.cycles.sampling_method='MANUAL'; wd.cycles.sample_map_resolution=1024
    except Exception as ex: print('world',ex)
    sun(ctx.SUN_AZ,ctx.SUN_EL,*SUN); ctx.data['sky_strength']=K; animate(ctx,ctx.T0)
def animate(ctx,t):
    # three copies of the clouds, a third of the loop apart; each one slides away from the sun and is invisible when it jumps back. Three, because then the sharpness stays the same all the time
    ph=[(t/ctx.LOOP+i/3)%1. for i in range(3)]; w=[2/3*math.sin(math.pi*p)**2 for p in ph]
    for i in range(3): _n[f'drift{i}'].outputs[0].default_value=ph[i]-.5
    _n['blend1'].outputs[0].default_value=w[1]/max(w[0]+w[1],1e-6); _n['blend2'].outputs[0].default_value=w[2]
