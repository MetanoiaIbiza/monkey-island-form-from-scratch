# once: takes the meshes, weights, rigs and pictures out of the two Blender files -> data/base.npz, tex/*.png
import sys; sys.path.insert(0,'/tmp/vedra/film/src'); from fx import *
P=F+'/parts/pair'; out={}
def grab(name,lev,pre):
    o=bpy.data.objects[name]; src=o.data
    for m in list(o.modifiers): o.modifiers.remove(m)
    if lev:
        s=o.modifiers.new('s','SUBSURF'); s.levels=lev; s.render_levels=lev; s.uv_smooth='PRESERVE_BOUNDARIES'; s.boundary_smooth='PRESERVE_CORNERS'
    dg=bpy.context.evaluated_depsgraph_get(); dg.update(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg)
    n=len(me.vertices); co=np.empty(n*3,'f4'); me.vertices.foreach_get('co',co); nl=len(me.loops); vi=np.empty(nl,'i4'); me.loops.foreach_get('vertex_index',vi); ls=np.empty(len(me.polygons),'i4'); me.polygons.foreach_get('loop_start',ls); uv=np.empty(nl*2,'f4'); me.uv_layers[0].data.foreach_get('uv',uv)
    names=[g.name for g in o.vertex_groups]; bones=out[pre+'bones'].tolist(); W=np.zeros((n,len(bones)),'f4')
    for v in me.vertices:
        for g in v.groups:
            nm=names[g.group]
            if nm in bones: W[v.index,bones.index(nm)]+=g.weight
    k=np.argsort(-W,1)[:,:5]; w=np.take_along_axis(W,k,1); w/=np.maximum(w.sum(1,keepdims=True),1e-9)
    out.update({name+'.co':co.reshape(-1,3),name+'.vi':vi,name+'.ls':ls,name+'.uv':uv.reshape(-1,2),name+'.bi':k.astype('i2'),name+'.bw':w.astype('f4')}); print(name,'verts',n,'faces',len(ls),'mat',[m.name for m in src.materials])
for blend,rig,pre,objs in ((F+'/pair/hero.blend','hero_rig','h.',dict(skin=1,hero_beard=0,hero_boots=0,hero_brows=0,hero_chain=0,hero_eyes=1,hero_hair_top=0,hero_hair_soft=0,hero_hair_vol=0,hero_lashes=0,hero_shirt=0,hero_straps=1,hero_tee=1,hero_trousers=0)),(S+'/hero/dog/A/dog.blend','dog_rig','d.',dict(dog_coat=1,dog_collar=1,dog_ring=0,dog_eye=1,dog_nose=1))):
    bpy.ops.wm.open_mainfile(filepath=blend); r=bpy.data.objects[rig]; B=r.data.bones; nm=[b.name for b in B]; out[pre+'bones']=np.array(nm); out[pre+'par']=np.array([nm.index(b.parent.name) if b.parent else -1 for b in B]); out[pre+'head']=np.array([b.head_local[:] for b in B]); out[pre+'tail']=np.array([b.tail_local[:] for b in B]); out[pre+'R0']=np.array([np.array(b.matrix_local.to_3x3()) for b in B])
    for a in ('coat_c.png','coat_n.png','coat_orm.png','collar_c.png','collar_n.png','eyes.png','nose_c.png','nose_n.png','nose_orm.png','shirt_c.png','shirt_n.png','skin.png','skin_normal.png','trousers_c.png','trousers_n.png','straps_c.png','straps_n.png','straps_orm.png','boots_c.png','boots_n.png','boots_orm.png','tee_c.png','tee_n.png','fuzz.png','hair.png','small.png','chain_c.png','chain_n.png','chain_orm.png'):
        im=bpy.data.images.get(a)
        if im is None: continue
        q=P+'/tex/'+pre[0]+'_'+a; im.filepath_raw=q; im.file_format='PNG'; im.save(); print('image',a,im.size[:],im.colorspace_settings.name)
    for m in bpy.data.materials:
        if m.name.startswith(('hero_','dog_')):
            b=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]; print('mat',m.name,'col',[round(v,3) for v in b.inputs['Base Color'].default_value],'rough',round(b.inputs['Roughness'].default_value,3),'metal',round(b.inputs['Metallic'].default_value,3),'alpha',round(b.inputs['Alpha'].default_value,3))
    for k,l in objs.items(): grab(k,l,pre)
np.savez(P+'/data/base.npz',**out); print('saved')
