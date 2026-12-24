# Es Vedra for the film: reads the finished meshes (made by sculpt.py) and gives them light, haze and surf
import bpy,numpy as np,math,os
from fx import mesh_np,link
from mathutils import Vector
ME=os.path.dirname(os.path.abspath(__file__))+'/'
LAMP_AZ,LAMP_EL,LAMP_E,LAMP_COL,LAMP_SIZE=104.,17.,12.0,(1.,.47,.235),1.5      # warm side light that only the rock and its neighbours receive
def attr(me,name,a):
    a=np.asarray(a,np.float32)
    if a.shape[1]==3: a=np.concatenate([a,np.ones((len(a),1),np.float32)],1)
    t=me.attributes.new(name,'FLOAT_COLOR','POINT'); t.data.foreach_set('color',np.ascontiguousarray(a,np.float32).ravel())
def rock_mat():
    m=bpy.data.materials.new('vedra'); m.use_nodes=True; nt=m.node_tree; N,K=nt.nodes,nt.links; b=[n for n in N if n.type=='BSDF_PRINCIPLED'][0]; o=[n for n in N if n.type=='OUTPUT_MATERIAL'][0]
    a=N.new('ShaderNodeAttribute'); a.attribute_name='col'; K.new(a.outputs['Color'],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.88; b.inputs['Specular IOR Level'].default_value=.25
    h=N.new('ShaderNodeAttribute'); h.attribute_name='haze'; e=N.new('ShaderNodeEmission'); K.new(h.outputs['Color'],e.inputs['Color']); x=N.new('ShaderNodeMixShader'); K.new(h.outputs['Alpha'],x.inputs[0]); K.new(b.outputs[0],x.inputs[1]); K.new(e.outputs[0],x.inputs[2]); K.new(x.outputs[0],o.inputs['Surface']); m.cycles.emission_sampling='NONE' if hasattr(m.cycles,'emission_sampling') else m.cycles.emission_sampling; return m
def build(ctx):
    co=bpy.data.collections.new('vedra'); ctx.sc.collection.children.link(co); m=rock_mat(); d=np.load(ME+'vedra.npz')
    for n in [k[2:] for k in d.files if k.startswith('v_')]:
        q=d['q_'+n]; me=mesh_np('vedra_'+n,d['v_'+n],**({'quads':q} if q.shape[1]==4 else {'tris':q}),smooth=False); 
        if 'c_'+n in d.files: attr(me,'col',(d['c_'+n].astype(np.float32)/255.)**2); attr(me,'haze',d['h_'+n].astype(np.float32))
        ob=bpy.data.objects.new('vedra_'+n,me); co.objects.link(ob); me.materials.append(m)
    l=bpy.data.lights.new('vedra_side','SUN'); l.energy=LAMP_E; l.color=LAMP_COL; l.angle=math.radians(LAMP_SIZE); o=link(bpy.data.objects.new('vedra_side',l)); a,e=math.radians(LAMP_AZ),math.radians(LAMP_EL); o.rotation_mode='QUATERNION'; o.rotation_quaternion=Vector((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e))).to_track_quat('Z','Y')
    o.light_linking.receiver_collection=co; o.light_linking.blocker_collection=co
    surf_build(ctx,co,d['shore'])
# ---- surf: a low white wall of foam along the waterline, seen edge-on from far away; it rises and falls, everything repeats after 8 s
ROWS=np.array([-.6,.0,.30,.55,.78,1.])
def surf_build(ctx,co,sh):
    rng=np.random.default_rng(12); on=sh[:,2]>=0; n=len(sh); s=np.arange(n)*1.0; x,y,dep=sh[:,0].copy(),sh[:,1].copy(),sh[:,3]
    # towards the camera by 1.6 m, so that it stands in front of the rock
    r=np.hypot(x,y); x,y=x-x/r*1.6,y-y/r*1.6; lone=lambda l,seed:np.interp(s,np.arange(-l,n+2*l,l),np.random.default_rng(seed).uniform(0,1,len(np.arange(-l,n+2*l,l))))
    big=np.clip(lone(37,1)*.6+lone(11,2)*.5-.15,0,1); fine=lone(3,3)*.6+lone(1.5,4)*.4; ev=[]
    for k in range(4): ev.append((lone(46,20+k)*8+lone(13,30+k)*1.1,lone(29,40+k)**2.2*(.5+.8*big)))      # four waves in eight seconds, each reaches every place at its own time and height
    link_=(on[1:]&on[:-1]&(sh[1:,2]==sh[:-1,2])&(np.abs(np.diff(dep))<7)); m=len(ROWS); q=[]
    i=np.where(link_)[0]
    for k in range(m-1): q.append(np.stack([i*m+k,(i+1)*m+k,(i+1)*m+k+1,i*m+k+1],1))
    me=mesh_np('surf',np.zeros((n*m,3)),quads=np.concatenate(q)); me.attributes.new('foam','FLOAT_COLOR','POINT'); mt=bpy.data.materials.new('surf'); mt.use_nodes=True; mt.cycles.emission_sampling='NONE'; nt=mt.node_tree; N,K=nt.nodes,nt.links; b=[q for q in N if q.type=='BSDF_PRINCIPLED'][0]; o=[q for q in N if q.type=='OUTPUT_MATERIAL'][0]; b.inputs['Base Color'].default_value=(.80,.80,.80,1); b.inputs['Roughness'].default_value=1; b.inputs['Specular IOR Level'].default_value=0
    a=N.new('ShaderNodeAttribute'); a.attribute_name='foam'; tr=N.new('ShaderNodeBsdfTransparent'); x_=N.new('ShaderNodeMixShader'); K.new(a.outputs['Alpha'],x_.inputs[0]); e_=N.new('ShaderNodeEmission'); e_.inputs['Color'].default_value=(.34,.36,.62,1); y_=N.new('ShaderNodeMixShader'); y_.inputs[0].default_value=.30; K.new(b.outputs[0],y_.inputs[1]); K.new(e_.outputs[0],y_.inputs[2]); K.new(tr.outputs[0],x_.inputs[1]); K.new(y_.outputs[0],x_.inputs[2]); K.new(x_.outputs[0],o.inputs['Surface'])
    ob=bpy.data.objects.new('surf',me); co.objects.link(ob); me.materials.append(mt); ob.cycles.use_motion_blur=False; ob.visible_shadow=False; ctx.data['surf']=dict(ob=ob,x=x,y=y,big=big,fine=fine,ev=ev,on=on,n=n,s=s); surf(ctx,ctx.T0)
def surf(ctx,t):
    S_=ctx.data['surf']; n,m=S_['n'],len(ROWS); h=.55+.5*S_['fine']+.35*S_['big']*(1+np.sin(2*math.pi*(t/4+S_['s']/61)))
    for t0,a in S_['ev']: u=((t-t0)%8.); h=h+4.0*a*np.where(u<1.1,np.sin(np.minimum(u,1.1)/1.1*math.pi/2)**1.5,np.exp(-(u-1.1)/1.5)*(1-((u-1.1)/6.9)**4))      # up quickly, down slowly
    h=h*(.72+.56*S_['fine']); P=np.empty((n,m,3),np.float32); P[...,0]=S_['x'][:,None]; P[...,1]=S_['y'][:,None]; P[...,2]=np.where(ROWS<0,ROWS,ROWS*h[:,None]); me=S_['ob'].data; me.vertices.foreach_set('co',P.ravel())
    al=np.array([.95,.92,.80,.55,.25,0.])[None]*np.clip(.55+.6*S_['fine'][:,None]+.1*h[:,None],0,1); c=np.ones((n,m,4),np.float32); c[...,3]=al; me.attributes['foam'].data.foreach_set('color',c.ravel()); me.update()
def animate(ctx,t): surf(ctx,t)
