# step 1 of the preparation: takes the scanned stones (Poly Haven, CC0) apart into data/<name>.npz (points, triangles, uv), thins them out where they are only seen small.  src/r -s parts/ledge/bake_assets.py
import sys; sys.path.insert(0,'/tmp/vedra/film/src'); from fx import *
import glob
D=F+'/parts/ledge/'
def grab(o,ratio=1.):
    if ratio<1: m=o.modifiers.new('d','DECIMATE'); m.ratio=ratio; m.use_collapse_triangulate=True
    dg=bpy.context.evaluated_depsgraph_get(); me=o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); n=len(me.vertices); co=np.empty(n*3,np.float32); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); T=len(me.loop_triangles); vi=np.empty(T*3,np.int32); me.loop_triangles.foreach_get('vertices',vi); li=np.empty(T*3,np.int32); me.loop_triangles.foreach_get('loops',li); uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers.active.data.foreach_get('uv',uv); uv=uv.reshape(-1,2)[li]
    M=np.array(o.matrix_world); co=co@M[:3,:3].T+M[:3,3]; return co.astype(np.float32),vi.reshape(-1,3),uv.reshape(-1,3,2)
jobs=[('parts/ledge/models','boulder_01',1.),('parts/ledge/models','namaqualand_boulders_01',.35),('parts/ledge/models','rock_moss_set_02',1.),('parts/ledge/models','namaqualand_stones_01',.05),('parts/ledge/models','namaqualand_rocks_01',.035),('models','namaqualand_boulder_02',.7)]; os.makedirs(D+'data',exist_ok=True)
for d,n,r in jobs:
    reset(); root,ms=gltf(glob.glob(f'{F}/{d}/{n}/*.gltf')[0]); bpy.context.view_layer.update()
    for k,o in enumerate(ms):
        co,tr,uv=grab(o,r); a,b=co.min(0),co.max(0); c=(a+b)/2; c[2]=a[2]; co-=c; nm=n if len(ms)==1 else f'{n}_{chr(97+k)}'; np.savez(D+f'data/{nm}.npz',co=co,tri=tr,uv=uv); print(nm,'verts',len(co),'tris',len(tr),'size',np.round(b-a,3),flush=True)
