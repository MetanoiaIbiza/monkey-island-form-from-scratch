# real 3D letters: the relief as a mesh with side walls, old gold, path traced with transparent background. src/r -s parts/title/render3d.py lang=en part=big|small light=sky,key,sun spp=64 w=1400 [crop=x0,y0,x1,y1]
# every light is rendered on its own and stored linear (work/r_<part>_<light>.npy), compose.py mixes them: so the light can be graded without rendering again
import sys; sys.path.insert(0,'/tmp/vedra/film/src'); from fx import *
T=F+'/parts/title'; a=dict(x.split('=',1) for x in sys.argv[sys.argv.index('--')+1:]); lang,part=a.get('lang','en'),a.get('part','big'); W=int(a.get('w',1400)); spp=int(a.get('spp',64)); tag=a.get('tag','')
r=np.load(f'{T}/work/relief_{lang}.npz'); D,h,q=(r['big'],r['h1'],r['q1']) if part=='big' else (r['small'],r['h2'],r['q2']); k=float(r['k']); sc_=float(r['scale']); gh,gw=D.shape; U=1/100.      # one unit of the lettering = 1 cm
def build():
    ins=D>0.; sq=ins[:-1,:-1]&ins[:-1,1:]&ins[1:,1:]&ins[1:,:-1]; use=np.zeros_like(ins); use[:-1,:-1]|=sq; use[:-1,1:]|=sq; use[1:,1:]|=sq; use[1:,:-1]|=sq
    cnt=np.zeros(D.shape,np.int8); cnt[:-1,:-1]+=sq; cnt[:-1,1:]+=sq; cnt[1:,1:]+=sq; cnt[1:,:-1]+=sq; rim=use&(cnt<4)
    idx=np.full(D.shape,-1,np.int64); yy,xx=np.nonzero(use); idx[yy,xx]=np.arange(len(yy)); X=np.stack([xx+.5,yy+.5],1).astype(np.float32); Z=h[yy,xx].copy(); R=rim[yy,xx]; X[R]=q[yy,xx][R]; Z[R]=0
    y,x=np.nonzero(sq); Qd=np.stack([idx[y+1,x],idx[y+1,x+1],idx[y,x+1],idx[y,x]],1)
    # side walls: every border edge of the front goes back in depth
    E=np.concatenate([Qd[:,[i,(i+1)%4]] for i in range(4)]); key=np.minimum(E[:,0],E[:,1])*len(X)+np.maximum(E[:,0],E[:,1]); u,first,c=np.unique(key,return_index=True,return_counts=True); B=E[first[c==1]]; n=len(X); rv=np.unique(B); mp=np.full(n,-1,np.int64); depth=(float(a.get('depth',46)) if part=='big' else 20)*k; rows=[rv]; P=[X]; Zs=[Z]
    lev=[.12,1.]; base=n
    for j,f in enumerate(lev): P.append(X[rv]); Zs.append(np.full(len(rv),-depth*f,np.float32)); rows.append(np.arange(base,base+len(rv))); base+=len(rv)
    F_=[Qd]; pos=np.searchsorted(rv,B)
    for j in range(len(lev)): A0,A1=rows[j],rows[j+1]; F_.append(np.stack([A0[pos[:,1]],A0[pos[:,0]],A1[pos[:,0]],A1[pos[:,1]]],1))
    X=np.concatenate(P); Z=np.concatenate(Zs); s=U/k; co=np.stack([(X[:,0]-gw/2)*s,-Z*s,(gh/2-X[:,1])*s],1); me=mesh_np('t_'+part,co,quads=np.concatenate(F_)); wall=np.zeros(len(X),np.float32); wall[n:]=1
    # attributes for the gold: hollow (dirt), edge (polished by wear)
    import builtins
    def blur(z,r):
        g=np.exp(-.5*(np.arange(-3*r,3*r+1)/r)**2); g/=g.sum(); z=np.apply_along_axis(lambda v:np.convolve(v,g,'same'),0,z); return np.apply_along_axis(lambda v:np.convolve(v,g,'same'),1,z)
    c1=(blur(h,int(3*sc_))-h)/(3*sc_); c2=(blur(h,int(10*sc_))-h)/(10*sc_); hollow=np.zeros(len(X),np.float32); worn=np.zeros(len(X),np.float32); hollow[:n]=np.clip(c1[yy,xx]*3.2+c2[yy,xx]*1.6,0,1); worn[:n]=np.clip(-c1[yy,xx]*4.5,0,1); hollow[n:]=.35
    for nm,v in (('hollow',hollow),('worn',worn),('wall',wall)): at=me.attributes.new(nm,'FLOAT','POINT'); at.data.foreach_set('value',v)
    sharp=np.zeros(len(me.polygons),bool); sharp[len(Qd):]=True
    print(part,len(X),'points',len(me.polygons),'faces',flush=True); return link(bpy.data.objects.new('t_'+part,me))
def gold():
    m=bpy.data.materials.new('gold'); m.use_nodes=True; nt=m.node_tree; N,L=nt.nodes,nt.links; b=[n for n in N if n.type=='BSDF_PRINCIPLED'][0]; b.inputs['Metallic'].default_value=1.
    def nd(t,**k):
        n=N.new(t)
        for p,v in k.items(): setattr(n,p,v)
        return n
    def math_(op,x,y=None,cl=False):
        n=nd('ShaderNodeMath',operation=op,use_clamp=cl)
        for i,v in enumerate((x,y)):
            if v is None: continue
            if hasattr(v,'is_output'): L.new(v,n.inputs[i])
            else: n.inputs[i].default_value=v
        return n.outputs[0]
    def noise(scale,detail,vec,rough=.55): n=nd('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail; n.inputs['Roughness'].default_value=rough; L.new(vec,n.inputs['Vector']); return n.outputs[0]
    geo=nd('ShaderNodeNewGeometry').outputs['Position']; mp=nd('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(0,.5,0); mp.inputs['Scale'].default_value=(1,1,.09); L.new(geo,mp.inputs[0])
    at=lambda n:nd('ShaderNodeAttribute',attribute_name=n).outputs['Fac']; hol,worn,wall=at('hollow'),at('worn'),at('wall')
    z=1. if part=='big' else 2.4; soft=1. if part=='big' else .35      # the small line is polished more, so that it reads
    big=noise(1.1*z,3,geo); mid=noise(5.5*z,4,geo); scr=noise(26*z,2,mp.outputs[0],.4)
    def mix(f,A,B):
        n=nd('ShaderNodeMix',data_type='RGBA')
        for i,v in ((0,f),(6,A),(7,B)):
            if hasattr(v,'is_output'): L.new(v,n.inputs[i])
            else: n.inputs[i].default_value=(*v,1) if isinstance(v,tuple) else v
        return n.outputs[2]
    dirt=math_('MULTIPLY',math_('MULTIPLY',hol,soft*.5+.5),math_('ADD',.55,math_('MULTIPLY',mid,.9)),True); patch=math_('MULTIPLY',math_('SUBTRACT',big,.52),2.2*soft,True)
    c=mix(patch,(.98,.62,.235),(.80,.42,.155)); c=mix(worn,c,(1.,.76,.38)); c=mix(math_('MULTIPLY',dirt,.92,True),c,(.10,.045,.022)); c=mix(math_('MULTIPLY',wall,.62),c,(.20,.085,.035)); L.new(c,b.inputs['Base Color'])
    ro=math_('ADD',math_('ADD',.20,math_('MULTIPLY',mid,.17)),math_('ADD',math_('MULTIPLY',dirt,.35),math_('MULTIPLY',worn,-.07)),True); L.new(ro,b.inputs['Roughness'])
    bp=nd('ShaderNodeBump'); bp.inputs['Strength'].default_value=.22; bp.inputs['Distance'].default_value=.022; L.new(math_('ADD',math_('MULTIPLY',scr,.6),math_('MULTIPLY',noise(34,3,geo),.8)),bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal']); return m
def lamp(az,el,size,energy,col,dist=60.):
    """soft lamp seen from the lettering under az (0 = straight behind the viewer, + right) and el"""
    A_,E_=math.radians(az),math.radians(el); d=Vector((math.sin(A_)*math.cos(E_),-math.cos(A_)*math.cos(E_),math.sin(E_))); l=bpy.data.lights.new('l','AREA'); l.shape='RECTANGLE'; l.size,l.size_y=size; l.energy=energy; l.color=col; o=link(bpy.data.objects.new('l',l)); o.location=d*dist; o.rotation_mode='QUATERNION'; o.rotation_quaternion=d.to_track_quat('Z','Y'); return o
def sky(rot,k):
    s=np.load(F+'/hdri/fire_2k_c.npy')[::2,::2]; hh,ww,_=s.shape; im=bpy.data.images.new('sky',ww,hh,float_buffer=True); im.colorspace_settings.name='Non-Color'; B=np.ones((hh,ww,4),np.float32); B[...,:3]=np.minimum(s[::-1],60); im.pixels.foreach_set(B.ravel()); im.pack()
    wd=bpy.data.worlds.new('w'); bpy.context.scene.world=wd; wd.use_nodes=True; nt=wd.node_tree; bg=[n for n in nt.nodes if n.type=='BACKGROUND'][0]; e=nt.nodes.new('ShaderNodeTexEnvironment'); e.image=im; tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(0,0,-math.radians(90-rot)); nt.links.new(tc.outputs['Generated'],mp.inputs[0]); nt.links.new(mp.outputs[0],e.inputs[0]); nt.links.new(e.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=k
def black(): world_plain((0,0,0),0.)
LIGHTS={'sky':lambda:sky(float(a.get('rot',100)),1.),                                                                       # the evening sky of the film, turned so that its bright side lies to the right
 # the lamps are white, compose.py gives them their colour
 'key':lambda:(black(),lamp(62,-24,(46,16),26000,(1,1,1))),                                                                 # low light from the lower right, where the sun stands
 'top':lambda:(black(),lamp(-28,58,(60,30),26000,(1,1,1))),                                                                 # sky from above
 'front':lambda:(black(),lamp(14,-16,(44,26),26000,(1,1,1))),                                                               # calm light on the flat faces
 'sun':lambda:(black(),lamp(74,-16,(10,10),30000,(1,1,1)),lamp(38,-34,(7,7),9000,(1,1,1))),
 # the same two from the left, for wide windows, where the sun stands left below the title
 'keyl':lambda:(black(),lamp(-62,-24,(46,16),26000,(1,1,1))),'sunl':lambda:(black(),lamp(-74,-16,(10,10),30000,(1,1,1)),lamp(-38,-34,(7,7),9000,(1,1,1)))}                                 # the sun itself, for the lit version
if __name__=='__main__':
    for li in a.get('light','sky,key,top,front,sun').split(','):
        sc=reset(); t=time.time(); ob=build(); ob.data.materials.append(gold()); LIGHTS[li]()
        for o in sc.objects:
            if o.type=='LIGHT': o.visible_camera=False
        w,hh=gw*U/k,gh*U/k; c=bpy.data.cameras.new('c'); co=link(bpy.data.objects.new('c',c)); sc.camera=co; dist=float(a.get('dist',95)); low=float(a.get('low',26)); side=float(a.get('side',4)); co.location=(side,-dist,-low); co.rotation_euler=(math.pi/2,0,0); c.type='PERSP'; c.sensor_fit='HORIZONTAL'; c.sensor_width=36; c.lens=36*dist/w; c.shift_x=-side/w; c.shift_y=low/w; c.clip_end=1000
        cycles(sc,W,int(round(W*gh/gw)),spp,denoise=a.get('dn','1')=='1',threads=2,bounces=(3,1,3,0)); sc.render.film_transparent=True; sc.cycles.filter_width=1.2; sc.view_settings.view_transform='Raw'; sc.cycles.sample_clamp_indirect=4
        if 'crop' in a: x0,y0,x1,y1=[float(v) for v in a['crop'].split(',')]; sc.render.use_border=True; sc.render.border_min_x,sc.render.border_max_x,sc.render.border_min_y,sc.render.border_max_y=x0,x1,1-y1,1-y0
        ims=sc.render.image_settings; ims.file_format='OPEN_EXR'; ims.color_mode='RGBA'; ims.color_depth='32'; p=f'{T}/work/tmp_{lang}_{part}_{li}{tag}.exr'; sc.render.filepath=p; bpy.ops.render.render(write_still=True); im=bpy.data.images.load(p); im.colorspace_settings.name='Non-Color'; w2,h2=im.size; v=np.empty(w2*h2*4,np.float32); im.pixels.foreach_get(v); v=v.reshape(h2,w2,4)[::-1]; np.save(f'{T}/work/r_{part if part=="big" else part+"_"+lang}_{li}{tag}.npy',v.astype(np.float32)); os.remove(p); print(part,li,v.shape,'mean',v[...,:3][v[...,3]>.5].mean(0).round(3),round(time.time()-t,1),'s',flush=True)
