# the person and the dog, seen from behind. Skinning, fur and hair are computed with numpy in every picture (no armatures, no particle systems, no simulation while rendering)
import bpy,numpy as np,os,sys,math,time
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from pair_geo import Geo,FILM,hair_pts,fur_pts,fur_col
S={}; FILL=float(os.environ.get('PAIR_FILL','1'))      # strength of the pair's own soft light, 1 = as designed, 0 = off
def img(n,cs='sRGB'):
    im=bpy.data.images.load(f'{HERE}/tex/{n}.png',check_existing=False); im.colorspace_settings.name=cs; return im
class NT:
    """small helper to write materials"""
    def __init__(s,name): s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.b=[n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED'][0]; s.o=[n for n in s.t.nodes if n.type=='OUTPUT_MATERIAL'][0]
    def n(s,typ,**k):
        q=s.t.nodes.new('ShaderNode'+typ)
        for a,v in k.items():
            if a.startswith('i_'): q.inputs[int(a[2:]) if a[2:].isdigit() else a[2:].replace('_',' ')].default_value=v
            else: setattr(q,a,v)
        return q
    def l(s,a,b): s.t.links.new(a if not hasattr(a,'outputs') else a.outputs[0],b); return s
    def tex(s,n,cs='sRGB'): q=s.n('TexImage'); q.image=img(n,cs); return q
    def set(s,**k):
        for a,v in k.items(): s.b.inputs[a.replace('_',' ')].default_value=v
        return s
    def nrm(s,n,k=1.): t=s.tex(n,'Non-Color'); q=s.n('NormalMap'); q.inputs['Strength'].default_value=k; s.l(t,q.inputs['Color']); return q
    def math(s,op,a,b=None,c=None,clamp=False):
        q=s.n('Math',operation=op,use_clamp=clamp)
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if isinstance(v,(int,float)): q.inputs[i].default_value=v
            else: s.l(v,q.inputs[i])
        return q
    def hsv(s,col,sat=1.,val=1.,hue=.5): q=s.n('HueSaturation'); q.inputs['Saturation'].default_value=sat; q.inputs['Value'].default_value=val; q.inputs['Hue'].default_value=hue; s.l(col,q.inputs['Color']); return q
    def slub(s,k,dist,hmap=None,hd=.004):
        """woven cloth: irregular threads in both directions (stretched noise, 1 to 3 mm long), optional height picture for seams and pockets"""
        uv=s.n('UVMap'); hs=[]
        for sx,sy in ((k,k*.10),(k*.10,k)):
            mp=s.n('Mapping'); mp.inputs['Scale'].default_value=(sx,sy,1); s.l(uv,mp.inputs[0]); q=s.n('TexNoise',noise_dimensions='2D'); q.inputs['Scale'].default_value=1.; q.inputs['Detail'].default_value=1.; s.l(mp,q.inputs['Vector']); hs.append(q)
        b=s.n('Bump'); b.inputs['Strength'].default_value=1.; b.inputs['Distance'].default_value=dist; s.l(s.math('ADD',hs[0],hs[1]),b.inputs['Height'])
        if hmap: t=s.tex(hmap,'Non-Color'); b2=s.n('Bump'); b2.inputs['Strength'].default_value=1.; b2.inputs['Distance'].default_value=hd; s.l(t,b2.inputs['Height']).l(b,b2.inputs['Normal']); return b2
        return b
    def thin(s,col,k):
        """light of the low sun shines through thin cloth"""
        t=s.n('BsdfTranslucent'); s.l(col,t.inputs['Color']); x=s.n('MixShader'); x.inputs[0].default_value=k; s.l(s.b,x.inputs[1]).l(t,x.inputs[2]).l(x,s.o.inputs[0]); return s
def mats():
    M={}
    a=NT('p_skin').set(Roughness=.46,Subsurface_Weight=.22,Subsurface_Radius=(1.,.28,.13),Subsurface_Scale=.010); mu=a.n('Mix',data_type='RGBA',blend_type='MULTIPLY',i_0=1.); a.l(a.tex('h_skin'),mu.inputs[6]); mu.inputs[7].default_value=(.70,.69,.60,1); a.l(mu.outputs[2],a.b.inputs['Base Color']).l(a.nrm('h_skin_normal',.8),a.b.inputs['Normal']); M['skin']=a.m
    a=NT('p_boots').set(Metallic=0.); o=a.n('SeparateColor'); a.l(a.tex('h_boots_orm','Non-Color'),o.inputs[0]).l(o.outputs[1],a.b.inputs['Roughness']); a.l(a.tex('h_boots_c'),a.b.inputs['Base Color']).l(a.nrm('h_boots_n'),a.b.inputs['Normal']); M['hero_boots']=a.m
    a=NT('p_shirt').set(Roughness=.72); a.l(a.tex('h_shirt_c'),a.b.inputs['Base Color']).l(a.nrm('h_shirt_n'),a.b.inputs['Normal']); M['hero_shirt']=a.m
    a=NT('p_shirt_film').set(Roughness=.58,Sheen_Weight=.30,Sheen_Roughness=.35,Sheen_Tint=(1,.93,.85,1)); c=a.hsv(a.tex('h_shirt_c'),1.06,1.12); a.l(c,a.b.inputs['Base Color']).l(a.slub(760,.0003),a.b.inputs['Normal']); a.thin(c,.16); M['shirt']=a.m
    a=NT('p_trousers_film').set(Roughness=.80,Sheen_Weight=.22,Sheen_Roughness=.45,Sheen_Tint=(.80,.86,1.,1)); a.l(a.hsv(a.tex('f_trousers_c'),.95,1.45),a.b.inputs['Base Color']).l(a.slub(520,.0003,'f_trousers_h',.0040),a.b.inputs['Normal']); M['trousers']=a.m
    a=NT('p_tee').set(Roughness=.95); a.l(a.tex('h_tee_c'),a.b.inputs['Base Color']); M['hero_tee']=a.m
    a=NT('p_trousers').set(Roughness=.85); a.l(a.tex('h_trousers_c'),a.b.inputs['Base Color']).l(a.nrm('h_trousers_n'),a.b.inputs['Normal']); M['hero_trousers']=a.m
    a=NT('p_straps').set(Roughness=.55); a.l(a.tex('h_straps_c'),a.b.inputs['Base Color']).l(a.nrm('h_straps_n'),a.b.inputs['Normal']); M['hero_straps']=a.m
    a=NT('p_eyes').set(Roughness=.12); a.l(a.tex('h_eyes'),a.b.inputs['Base Color']); M['hero_eyes']=a.m
    for n in ('hero_beard','hero_brows'): a=NT(n).set(Roughness=.6); q=a.tex('h_fuzz'); a.l(q,a.b.inputs['Base Color']).l(q.outputs[1],a.b.inputs['Alpha']); M[n]=a.m
    a=NT('d_coat').set(Roughness=.6,Subsurface_Weight=.12,Subsurface_Radius=(1.,.3,.15),Subsurface_Scale=.006); at=a.n('Attribute',attribute_name='ear'); mx=a.n('Mix',data_type='RGBA'); a.l(at.outputs[3],mx.inputs[0]).l(a.tex('d_coat_c'),mx.inputs[6]).l(at.outputs[0],mx.inputs[7]).l(mx.outputs[2],a.b.inputs['Base Color']); M['dog_coat']=a.m
    a=NT('d_collar').set(Roughness=.5); a.l(a.tex('d_collar_c'),a.b.inputs['Base Color']).l(a.nrm('d_collar_n'),a.b.inputs['Normal']); M['dog_collar']=a.m
    M['dog_ring']=NT('d_ring').set(Base_Color=(.8,.8,.81,1),Metallic=.9,Roughness=.28).m
    a=NT('d_eye').set(Roughness=.08); a.l(a.tex('d_eyes'),a.b.inputs['Base Color']); M['dog_eye']=a.m
    a=NT('d_nose').set(Roughness=.35); a.l(a.tex('d_nose_c'),a.b.inputs['Base Color']).l(a.nrm('d_nose_n'),a.b.inputs['Normal']); M['dog_nose']=a.m
    return M
def mesh(name,co,vi,ls,uv,m):
    me=bpy.data.meshes.new(name); me.vertices.add(len(co)); me.vertices.foreach_set('co',np.ascontiguousarray(co,'f4').ravel()); me.loops.add(len(vi)); me.loops.foreach_set('vertex_index',np.ascontiguousarray(vi,'i4')); me.polygons.add(len(ls)); me.polygons.foreach_set('loop_start',np.ascontiguousarray(ls,'i4')); me.polygons.foreach_set('use_smooth',np.ones(len(ls),bool))
    l=me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.ascontiguousarray(uv,'f4').ravel()); me.update(calc_edges=True); me.materials.append(m); o=bpy.data.objects.new('pair_'+name,me); bpy.context.scene.collection.objects.link(o); o.cycles.use_motion_blur=False; return o
def put(o,co): me=o.data; me.vertices.foreach_set('co',np.ascontiguousarray(co,'f4').ravel()); me.update()
# ---------------------------------------------------------------- strands (Blender hair curves)
def hair_mat(name,rough=.32,rad=.42,diff=.45,gain=1.,spec=1.55,tint=(1,1,1),tip=None):
    """colour per strand; a mix of a real hair shader (sheen, light that shines through at the edges) and a matt part that replaces the many bounces between hairs the film cannot afford"""
    a=NT(name); at=a.n('Attribute',attribute_name='col'); mul=a.n('Mix',data_type='RGBA',blend_type='MULTIPLY',i_0=1.); a.l(at.outputs[0],mul.inputs[6]); mul.inputs[7].default_value=(gain*tint[0],gain*tint[1],gain*tint[2],1)
    if tip: ci=a.n('HairInfo'); mr=a.n('MapRange'); a.l(ci.outputs['Intercept'],mr.inputs[0]); mr.inputs[3].default_value=tip[0]; mr.inputs[4].default_value=tip[1]; cb=a.n('CombineColor'); [a.l(mr,cb.inputs[i]) for i in range(3)]; a.l(cb,mul.inputs[7])
    h=a.n('BsdfHairPrincipled',parametrization='COLOR'); h.inputs['Roughness'].default_value=rough; h.inputs['Radial Roughness'].default_value=rad; h.inputs['IOR'].default_value=spec; a.l(mul.outputs[2],h.inputs['Color']); d=a.n('BsdfDiffuse'); a.l(mul.outputs[2],d.inputs['Color']); x=a.n('MixShader'); x.inputs[0].default_value=diff; a.l(h,x.inputs[1]).l(d,x.inputs[2]).l(x,a.o.inputs[0]); a.t.nodes.remove(a.b); return a.m
def strands(name,N,J,m,col):
    cu=bpy.data.hair_curves.new(name); cu.add_curves([J]*N); cu.attributes.new('radius','FLOAT','POINT'); c=cu.attributes.new('col','FLOAT_COLOR','CURVE'); q=np.ones((N,4),'f4'); q[:,:3]=col; c.data.foreach_set('color',q.ravel()); cu.materials.append(m); o=bpy.data.objects.new('pair_'+name,cu); bpy.context.scene.collection.objects.link(o); o.cycles.use_motion_blur=False; return o
def put_strands(o,P,R):
    cu=o.data; cu.attributes['position'].data.foreach_set('vector',np.ascontiguousarray(P,'f4').ravel()); cu.attributes['radius'].data.foreach_set('value',np.ascontiguousarray(R,'f4').ravel()); cu.update_tag()
def px_at(ctx,P):
    """size of a picture point (m) of the full size film at the places P"""
    lo,d,fv=ctx.view; z=np.maximum((P-np.array(lo,'f4'))@np.array(d,'f4'),.25); return z*(2*math.tan(min(fv,2.2)/2)/getattr(ctx,'OW',1920))
def head_hair(ctx,t):
    for nm in ('top','side','beard'): d=S[nm]; P,r=hair_pts(d,S['by']['skin'],t,ctx.gust); w=np.maximum(px_at(ctx,r)*(.27 if nm=='top' else .24),.00006); put_strands(d['o'],P,w[:,None]*d['prof'][None])
def fur(ctx,t):
    d=S['fur']; P,r=fur_pts(d,S['by']['dog_coat'],t,ctx.gust); w=np.maximum(px_at(ctx,r)*.25,.00013); w=w*np.where(d['guard'],.9,1.); put_strands(d['o'],P,w[:,None]*np.array([.95,1.,.72,.22],'f4')[None])
# the pair's own soft light: name, direction seen from the pair (degrees clockwise from the rock, height), watt, colour, size (m). "up": shirt, skin, straps; "low": the dark things (trousers, shoes, hair, black dog), which would be black in the finished look
LAMPS=(('up_sky',205,20,19.,(.86,.84,1.),2.),('up_sun',106,17,105.,(1.,.64,.40),.7),('low_sky',205,20,50.,(.86,.84,1.),2.),('low_sun',106,17,230.,(1.,.64,.40),.7))
LOW=('trousers','hero_boots','hair_','dog_','fur')
def fill(k=1.):
    """soft violet light of the sky from behind (a little left of the viewer) and a smaller warm light that grazes the backs from the side of the sun, so that fur and folds get relief; 4 m away. Light linking: they reach only the person and the dog. Directions and strengths are calculated with dev/lampfind.py for the surfaces the film camera sees"""
    from mathutils import Vector
    Q=[q for q in bpy.data.objects if q.name.startswith('pair_')]; al=bpy.data.collections.new('pair_all'); [al.objects.link(q) for q in Q]; C=Vector((-.25,-.2,6.85)); co={}
    for g in ('up','low'): co[g]=c=bpy.data.collections.new('pair_lit_'+g); [c.objects.link(q) for q in Q if q.name[5:].startswith(LOW)==(g=='low')]
    for nm,az,el,pw,col,si in LAMPS:
        l=bpy.data.lights.new('pair_fill_'+nm,'AREA'); l.shape='DISK'; l.size=si; l.energy=pw*k; l.color=col; o=bpy.data.objects.new('pair_fill_'+nm,l); a,e=math.radians(az),math.radians(el); d=Vector((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e))); o.location=C+d*4.; o.rotation_mode='QUATERNION'; o.rotation_quaternion=d.to_track_quat('Z','Y'); bpy.context.scene.collection.objects.link(o)
        o.light_linking.receiver_collection=co[nm.split('_')[0]]; o.light_linking.blocker_collection=al; o.visible_camera=False
def own_light():
    """the strong orange side lamp belongs to the rock alone, but sea.py hands every sun lamp to everything except the sea, so it would also shine on the pair (black dog looks tan). Taken away here, as ledge.py does for its own things; does nothing once sea.py leaves lamps alone that are linked already"""
    mine={o for o in bpy.data.objects if o.name.startswith('pair_') and o.type!='LIGHT'}
    for o in [o for o in bpy.data.objects if o.type=='LIGHT' and o.data.type=='SUN']:
        r,b=o.light_linking.receiver_collection,o.light_linking.blocker_collection
        if not (r and b) or r==b or any(c.light_linking.link_state!='EXCLUDE' for c in r.collection_objects): continue
        n=bpy.data.collections.new('side_lamp_not_pair'); [n.objects.link(x) for x in {x for x in r.objects}|mine]
        for c in n.collection_objects: c.light_linking.link_state='EXCLUDE'
        o.light_linking.receiver_collection=n; print('pair: not lit by',o.name)
def build(ctx):
    S.clear(); G=S['G']=Geo(cloth=FILM); M=mats(); B=G.B
    for n,p in G.p.items():
        p['o']=o=mesh(n,p['co'],p['vi'],p['ls'],p['uv'],M[n])
        if 'cloth' in p: m=o.modifiers.new('sub','SUBSURF'); m.levels=m.render_levels=1; m.uv_smooth='PRESERVE_CORNERS'
    me=G.p['dog_coat']['o'].data; tag=B['dog_coat.tag']; q=np.zeros((len(tag),4),'f4'); q[tag==2]=(.20,.095,.080,1); q[tag==1]=(.022,.018,.017,1); p=G.p['dog_coat']; nm=list(G.D.names); w=sum((p['bw']*(p['bi']==nm.index(b))).sum(1)*k for b,k in (('t9',.5),('t10',1.),('t11',1.))); w=np.clip(w,0,1); k=(w>.02)&(tag==0); q[k,:3]=(.20,.175,.16); q[k,3]=w[k]; a=me.color_attributes.new('ear','FLOAT_COLOR','POINT'); a.data.foreach_set('color',q.ravel())
    f=dict(np.load(HERE+'/data/fur.npz')); f['o']=strands('fur',len(f['V']),f['O'].shape[1],hair_mat('d_fur'),fur_col(f)); S['fur']=f
    h=dict(np.load(HERE+'/data/hair.npz')); hm=hair_mat('p_hair',.26,.36,.22,.30,tip=(.21,.46)); bm=hair_mat('p_beard',.32,.4,.3,.30,tip=(.25,.42))
    for nm in ('top','side','beard'):
        d={k[len(nm)+1:]:v for k,v in h.items() if k.startswith(nm+'.')}; J=d['O'].shape[1]; q=np.linspace(0,1,J); d['prof']=(np.interp(q,[0,.6,1],[1.,1.,.35]) if nm=='top' else np.interp(q,[0,.5,1],[1.,.9,.3])).astype('f4'); d['o']=strands('hair_'+nm,len(d['V']),J,bm if nm=='beard' else hm,d['C']); S[nm]=d
    if 'hero_beard' in G.p: G.p['hero_beard']['o'].hide_render=True
    if FILL>0: fill(FILL)
def animate(ctx,t):
    if 'lit' not in S: S['lit']=1; own_light()
    G=S['G']; S['info']=G.pose(t,ctx.gust); S['by']=G.p
    for p in G.p.values(): put(p['o'],p['v'])
    fur(ctx,t); head_hair(ctx,t)
