# shared helpers of the film scripts (Blender 5.3 as Python module, Cycles on the processor)
import bpy,numpy as np,os,sys,math,time
from mathutils import Vector,Matrix,Euler
S='/tmp/vedra'; F=S+'/film'
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); return bpy.context.scene
def cycles(sc,w,h,spp,denoise=True,threads=0,bounces=(3,1,2,1)):
    sc.render.engine='CYCLES'; c=sc.cycles; c.device='CPU'; sc.render.resolution_x=w; sc.render.resolution_y=h; sc.render.resolution_percentage=100; c.samples=spp; c.use_adaptive_sampling=False; c.use_denoising=denoise; c.denoiser='OPENIMAGEDENOISE'
    c.max_bounces,c.diffuse_bounces,c.glossy_bounces,c.transmission_bounces=bounces; c.transparent_max_bounces=12; c.caustics_reflective=False; c.caustics_refractive=False; sc.view_settings.view_transform='AgX'; sc.render.use_persistent_data=True
    if threads: sc.render.threads_mode='FIXED'; sc.render.threads=threads
def link(o): bpy.context.scene.collection.objects.link(o); return o
def mesh_np(name,co,quads=None,tris=None,smooth=True,uv=None):
    f=quads if quads is not None else tris; k=f.shape[1]; m=bpy.data.meshes.new(name); m.vertices.add(len(co)); m.vertices.foreach_set('co',np.ascontiguousarray(co,np.float32).ravel()); m.loops.add(f.size); m.loops.foreach_set('vertex_index',np.ascontiguousarray(f,np.int32).ravel()); m.polygons.add(len(f)); m.polygons.foreach_set('loop_start',np.arange(0,f.size,k,dtype=np.int32))
    if smooth: m.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
    if uv is not None: l=m.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.ascontiguousarray(uv[f.ravel()],np.float32).ravel())
    m.update(); return m
def grid_quads(ny,nx):
    i=np.arange(ny*nx).reshape(ny,nx); return np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4)
def mat(name,col=(.5,.5,.5),rough=.6,metal=0.,**k):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    for a,v in k.items(): b.inputs[a.replace('_',' ')].default_value=v
    return m
def gltf(path,name=None):
    before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); new=[o for o in bpy.data.objects if o not in before]; root=bpy.data.objects.new(name or os.path.basename(path),None); link(root)
    for o in new:
        if o.parent is None: o.parent=root
    return root,[o for o in new if o.type=='MESH']
def bounds(ms):
    p=np.array([o.matrix_world@Vector(c) for o in ms for c in o.bound_box]); return p.min(0),p.max(0)
def camera(loc,target,fov_x=None,fov_y=None,roll=0,name='cam'):
    c=bpy.data.cameras.new(name); o=link(bpy.data.objects.new(name,c)); aim(o,loc,target,roll); c.clip_start=.01; c.clip_end=60000; bpy.context.scene.camera=o
    if fov_x: c.sensor_fit='HORIZONTAL'; c.angle=math.radians(fov_x)
    if fov_y: c.sensor_fit='VERTICAL'; c.angle=math.radians(fov_y)
    return o
def aim(o,loc,target,roll=0):
    o.location=loc; d=(Vector(target)-Vector(loc)); o.rotation_mode='QUATERNION'; q=d.to_track_quat('-Z','Y'); o.rotation_quaternion=q@Euler((0,0,math.radians(roll))).to_quaternion()
def sun(az,el,strength=3.,col=(1,.62,.32),size=1.5):
    l=bpy.data.lights.new('sun','SUN'); l.energy=strength; l.color=col; l.angle=math.radians(size); o=link(bpy.data.objects.new('sun',l)); a,e=math.radians(az),math.radians(el); d=Vector((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e))); o.rotation_mode='QUATERNION'; o.rotation_quaternion=d.to_track_quat('Z','Y'); return o
def render(path,fmt='JPEG'):
    sc=bpy.context.scene; sc.render.image_settings.file_format=fmt
    if fmt=='JPEG': sc.render.image_settings.quality=92
    sc.render.filepath=os.path.abspath(path); t=time.time(); bpy.ops.render.render(write_still=True); print('rendered',os.path.basename(path),round(time.time()-t,1),'s',flush=True)
def world_plain(col=(.5,.5,.6),k=1.):
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; b=[n for n in w.node_tree.nodes if n.type=='BACKGROUND'][0]; b.inputs[0].default_value=(*col,1); b.inputs[1].default_value=k
