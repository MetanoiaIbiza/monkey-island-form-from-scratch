# the grandfather's last chart: one sheet of paper, drawn by bake.py (pictures in pic/), cut and folded by mesh.py. All own work, see SOURCES.md
import bpy,numpy as np,math,os
from fx import *
D=os.path.dirname(os.path.abspath(__file__)); HW,HH=.29,.30; TX=D+'/pic/'
FIT=((.60,-.203),(1.0,-.163),(1.5,-.106),(2.0,-.040),(2.5,.034),(3.0,.100),(3.5,.160),(4.0,.222))      # when the tip of the line is where (time, y on the sheet); follows the focus
_s={}
def _smooth(a,b,x): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
def _curl(s,L,a,p=1.,wave=None):
    """bends paper: s = way beyond the bending line, L = length to the tip, a = angle at the tip (may differ per point), returns (shift along the way, height)"""
    u=np.linspace(0,1,120); n=12; amp=np.linspace(0,1.6,n); Z=np.empty((n,120)); X=np.empty((n,120))
    for i,q in enumerate(amp):
        th=q*u**p+(wave(u)*q if wave else 0); Z[i]=np.r_[0,np.cumsum((np.sin(th[1:])+np.sin(th[:-1]))/2)]/119; X[i]=np.r_[0,np.cumsum((np.cos(th[1:])+np.cos(th[:-1]))/2-1)]/119
    v=np.clip(s/L,0,1)*119; j=np.clip(v.astype(int),0,118); f=v-j; w=np.clip(np.broadcast_to(a,v.shape)/1.6*(n-1),0,n-1.001); k=w.astype(int); g=w-k
    get=lambda T:(T[k,j]*(1-f)+T[k,j+1]*f)*(1-g)+(T[k+1,j]*(1-f)+T[k+1,j+1]*f)*g
    return get(X)*L,get(Z)*L
def shape(x,y,t,z0,gust):
    """rest position on the sheet -> place in local coordinates (x,y,z above the stone + 3 mm)"""
    x,y=np.asarray(x,float),np.asarray(y,float); z=np.asarray(z0,float); X,Y=x.copy(),y.copy(); w8=2*math.pi/8
    g=float(gust(t,.33,1.16)); g2=float(gust(t-.25,.33,1.16)); fl=g*g
    # far left corner: free, trembles
    d=np.array([-.64,.77]); d/=np.hypot(*d); L=.074; s=L-((-HW-x)*d[0]+(HH-y)*d[1]); a=.80+.42*(g-.5)+.07*math.sin(w8*7*t+1.)*fl; wv=lambda u:u**1.5*(.17*fl*np.sin(w8*26*t-u*4.6)+.09*fl*np.sin(w8*41*t+2-u*6.)+.04*math.sin(w8*13*t))/max(a,.1)
    p,h=_curl(s,L,a,1.15,wv); X+=d[0]*p; Y+=d[1]*p; z=z+h
    # far edge: hardly lifted in the middle (the low sun has to reach the sheet), more towards the free corner
    s=y-(HH-.030); a=.10+.42*_smooth(-.075,-.19,x)*(1+.25*(g2-.5))+.05*np.sin(x*41+1)+.05*np.sin(x*17); p,h=_curl(s,.030,np.clip(a,0,1.5),1.2); Y+=p; z=z+h
    # far right corner: behind the small stone, stiff
    d=np.array([.70,.71]); d/=np.hypot(*d); L=.036; s=L-((HW-x)*d[0]+(HH-y)*d[1]); p,h=_curl(s,L,.95+.03*math.sin(w8*5*t)*g,1.); X+=d[0]*p; Y+=d[1]*p; z=z+h
    # near right corner and right edge: a little
    d=np.array([.8,-.6]); L=.055; s=L-((HW-.006-x)*d[0]+(-HH+.012-y)*d[1]); p,h=_curl(s,L,.42+.10*(g2-.5),1.3); X+=d[0]*p; Y+=d[1]*p; z=z+h
    s=x-(HW-.03); p,h=_curl(s,.03,.16+.10*np.sin(y*23+.5),1.2); X+=p; z=z+h
    return X,Y,z
def img(name,cs='Non-Color'):
    i=bpy.data.images.load(TX+name); i.colorspace_settings.name=cs; return i
class N:
    """small helper for node trees"""
    def __init__(s,nt): s.nt=nt
    def new(s,ty,*a,**k):
        n=s.nt.nodes.new('ShaderNode'+ty)
        for q,v in k.items(): setattr(n,q,v)
        for i,v in enumerate(a): s.put(n.inputs[i],v)
        return n
    def put(s,sock,v):
        if v is None: return
        if isinstance(v,bpy.types.NodeSocket): s.nt.links.new(v,sock)
        else: sock.default_value=v
    def m(s,op,a,b=None,c=None,clamp=False): n=s.new('Math',a,b,c,operation=op); n.use_clamp=clamp; return n.outputs[0]
    def sm(s,a,b,x): n=s.new('MapRange',interpolation_type='SMOOTHSTEP'); s.put(n.inputs['Value'],x); s.put(n.inputs['From Min'],a); s.put(n.inputs['From Max'],b); return n.outputs[0]
    def mix(s,f,a,b):
        n=s.new('Mix',data_type='RGBA'); s.put(n.inputs[0],f); s.put(n.inputs[6],a); s.put(n.inputs[7],b); return n.outputs[2]
    def lerp(s,f,a,b): n=s.new('Mix',data_type='FLOAT'); s.put(n.inputs[0],f); s.put(n.inputs[2],a); s.put(n.inputs[3],b); return n.outputs[0]
    def tex(s,im,uv,ext='EXTEND',inter='Linear'): n=s.new('TexImage',uv,image=im,extension=ext,interpolation=inter); return n.outputs[0]
    def val(s,name,v): n=s.new('Value',label=name); n.name=name; n.outputs[0].default_value=v; return n.outputs[0]
def material(ctx):
    m=bpy.data.materials.new('chart_paper'); m.use_nodes=True; nt=m.node_tree; q=N(nt); b=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]; out=[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'][0]
    li=np.load(TX+'line.npz'); bx0,bx1,by0,by1=li['box']; uv=q.new('UVMap').outputs[0]; now=q.val('now',0.); foc=q.val('focus',.3); ap=q.val('aperture',.0085); pxa=q.val('pixel',.0008)
    # size of the blur (or of a pixel) on the paper in mm chooses a softer copy of the drawing: less noise, no flicker far away
    d=q.new('CameraData').outputs['View Z Depth']; spot=q.m('MULTIPLY',q.m('ABSOLUTE',q.m('SUBTRACT',q.m('DIVIDE',d,foc),1.)),q.m('MULTIPLY',ap,1000.)); spot=q.m('MAXIMUM',spot,q.m('MULTIPLY',q.m('MULTIPLY',d,pxa),1200.)); l1,l2=q.sm(.55,1.7,spot),q.sm(3.5,10.,spot)
    col=q.mix(l2,q.mix(l1,q.tex(img('col.png','sRGB'),uv),q.tex(img('col_m.png','sRGB'),uv)),q.tex(img('col_s.png','sRGB'),uv)); col=q.new('MixRGB',1.,col,(.99,1.065,1.085,1),blend_type='MULTIPLY').outputs[0]; hg=q.tex(img('hgt.png'),uv); wax=q.tex(img('gls.png'),uv)
    # the fresh line: field f (mm to the edge of the stroke, wandering with the fibres), time of arrival, density with the streaks of the quill
    mp=q.new('Mapping'); q.put(mp.inputs[0],uv); mp.inputs['Location'].default_value=(-(bx0+HW)/(bx1-bx0),-(by0+HH)/(by1-by0),0); mp.inputs['Scale'].default_value=(2*HW/(bx1-bx0),2*HH/(by1-by0),1); luv=mp.outputs[0]
    f=q.m('MULTIPLY_ADD',q.tex(img('line_f.png'),luv,'CLIP'),2.4,-1.2); u=q.tex(img('line_t.png'),luv,'CLIP'); dn=q.m('MULTIPLY',q.tex(img('line_d.png'),luv,'CLIP'),1.15); fc=q.new('FloatCurve'); q.put(fc.inputs[1],u); c=fc.mapping; c.clip_min_x,c.clip_max_x,c.clip_min_y,c.clip_max_y=0,1,0,1; ku=np.linspace(0,1,41); kt=np.interp(ku,_s['u'],_s['t'])/5
    pt=c.curves[0].points; pt[0].location=(ku[0],kt[0]); pt[1].location=(ku[-1],kt[-1])
    for a_,b_ in zip(ku[1:-1],kt[1:-1]): pt.new(a_,b_)
    for p_ in pt: p_.handle_type='AUTO'
    c.update(); age=q.m('SUBTRACT',now,q.m('MULTIPLY',fc.outputs[0],5.)); born=q.sm(-.004,.010,age); dry=q.sm(.08,.85,age); soak=q.sm(0.,.9,age)
    cov=q.m('MULTIPLY',q.sm(q.lerp(soak,.02,-.15),q.lerp(soak,.09,.06),f),born); dome=q.m('MULTIPLY',q.sm(-.06,.42,f),born); wet=q.m('MULTIPLY',cov,q.m('SUBTRACT',1.,dry))
    dens=q.m('MULTIPLY',cov,q.lerp(dry,q.lerp(.5,dn,1.),dn)); gm=q.new('Gamma',q.mix(dry,(.105,.0105,.007,1),(.040,.0085,.0062,1)),dens).outputs[0]; col=q.new('MixRGB',1.,col,gm,blend_type='MULTIPLY').outputs[0]
    halo=q.m('MULTIPLY',q.m('MULTIPLY',q.sm(-.70,.0,f),born),q.m('MULTIPLY',soak,.30)); col=q.mix(halo,col,q.new('MixRGB',1.,col,(.62,.36,.24,1),blend_type='MULTIPLY').outputs[0])
    q.put(b.inputs['Base Color'],col); q.put(b.inputs['Roughness'],q.lerp(cov,q.lerp(wax,.80,.34),q.lerp(dry,.17,.72))); sh=q.new('VectorMath',luv,(-.5/((bx1-bx0)*1000),0,0)).outputs[0]; g=q.m('SUBTRACT',q.m('MULTIPLY_ADD',q.tex(img('line_f.png'),sh,'CLIP'),2.4,-1.2),f)     # which side of the stroke
    streak=q.m('MULTIPLY',q.m('MULTIPLY',q.sm(.0,.12,g),q.m('SUBTRACT',1.,q.sm(.24,.36,g))),q.m('MULTIPLY',q.sm(.50,.85,dn),q.sm(.10,.30,f)))
    q.put(b.inputs['Specular IOR Level'],q.lerp(cov,q.lerp(wax,.20,.45),q.lerp(dry,q.m('MULTIPLY',streak,1.),0.)))
    m.cycles.emission_sampling='NONE'; b.inputs['Emission Color'].default_value=(1.,.72,.50,1); q.put(b.inputs['Emission Strength'],q.m('MULTIPLY',q.m('MULTIPLY',streak,wet),.42))          # the sky in the wet edge: only seen, never a lamp; zero as soon as the ink is dry
    h=q.m('MULTIPLY',hg,.00046); h=q.m('MULTIPLY',h,q.m('SUBTRACT',1.,q.m('MULTIPLY',wet,.7))); h=q.m('ADD',h,q.m('MULTIPLY',q.m('MULTIPLY',dome,q.lerp(dry,.00009,.00003)),q.m('ADD',q.m('MULTIPLY',dn,.5),.5))); bp=q.new('Bump'); q.put(bp.inputs['Strength'],q.m('SUBTRACT',1.,q.m('MULTIPLY',l1,.92))); q.put(bp.inputs['Distance'],1.); q.put(bp.inputs['Height'],h); q.put(b.inputs['Normal'],bp.outputs[0])
    tr=q.new('BsdfTranslucent'); q.put(tr.inputs[0],q.new('MixRGB',1.,col,(1.,.83,.62,1),blend_type='MULTIPLY').outputs[0]); q.put(tr.inputs[1],bp.outputs[0]); mx=q.new('MixShader',.24,b.outputs[0],tr.outputs[0]); nt.links.new(mx.outputs[0],out.inputs[0]); return m
def timing(ctx):
    """time of arrival for every place along the line: the tip stays in the plane of focus"""
    li=np.load(TX+'line.npz'); y=np.maximum.accumulate(li['L'][:,1]+np.arange(len(li['L']))*1e-9); ty=np.array(FIT); tt=np.linspace(ty[0,0],ty[-1,0],600); from numpy import interp
    yy=interp(tt,ty[:,0],ty[:,1]); k=np.exp(-.5*(np.arange(-60,61)/26.)**2); k/=k.sum(); yy=np.convolve(np.pad(yy,60,'reflect',reflect_type='odd'),k,'valid'); yy=(yy-yy[0])/(yy[-1]-yy[0]); u=interp(y[0]+(y[-1]-y[0])*yy,y,li['u']); _s['t'],_s['u']=tt,np.maximum.accumulate(u+np.arange(600)*1e-9); _s['line']=li
def progress(t): return float(np.interp(t,_s['t'],_s['u'],0.,1.))
def tip(t):
    """place of the wet tip on the sheet (local x,y in metres)"""
    u=progress(t); L=_s['line']; return float(np.interp(u,L['u'],L['L'][:,0])),float(np.interp(u,L['u'],L['L'][:,1]))
def build(ctx):
    timing(ctx); d=np.load(TX+'sheet.npz'); p=d['p'].astype(float); _s.update(p=p,z0=d['z0'].astype(float),o=np.array([ctx.TBL[0],ctx.TBL[1],ctx.TOP+.003]),gust=ctx.gust); X,Y,Z=shape(p[:,0],p[:,1],ctx.T0,_s['z0'],ctx.gust); e=d['edge']; n=len(p); ne=len(e); th=.00042
    co=np.vstack([np.stack([X,Y,Z],1)+_s['o'],np.stack([X[e],Y[e],Z[e]-th],1)+_s['o']]); uv=np.vstack([p,p[e]]); uv=np.stack([(uv[:,0]+HW)/2/HW,(uv[:,1]+HH)/2/HH],1); i=np.arange(ne); j=(i+1)%ne; band=np.vstack([np.stack([e[j],e[i],n+i],1),np.stack([e[j],n+i,n+j],1)]); tri=np.vstack([d['t'],band]).astype(np.int32)
    ob=link(bpy.data.objects.new('chart',mesh_np('chart',co,tris=tri,uv=uv))); ob.data.materials.append(material(ctx)); ob.cycles.use_motion_blur=False; ob['part']='chart'; _s.update(ob=ob,e=e,th=th); move=(p[:,1]>HH-.034)|((-HW-p[:,0])*-.64+(HH-p[:,1])*.77<.080)|(p[:,0]>HW-.032)|(p[:,1]<-HH+.09)&(p[:,0]>HW-.10)
    _s['move']=np.flatnonzero(move); nt=ob.data.materials[0].node_tree; _s['val']={k:nt.nodes[k].outputs[0] for k in('now','focus','aperture','pixel')}
    hold=lambda x,y,r=.012:tuple(float(v) for v in np.array([x,y,Z[np.hypot(p[:,0]-x,p[:,1]-y)<r].max()])+_s['o'])
    ctx.data['chart']=dict(compass=hold(-.20,-.18,.034),stone=hold(.24,.25,.018),progress=progress,tip=lambda t:(tip(t)[0]+ctx.TBL[0],tip(t)[1]+ctx.TBL[1],ctx.TOP+.005),centre=tuple(_s['o']),size=(2*HW,2*HH))
    _s['co']=co.astype(np.float32)
def animate(ctx,t):
    p,o,k,e=_s['p'],_s['o'],_s['move'],_s['e']; q=t if t<ctx.T0 else ctx.T0+(t-ctx.T0)%ctx.LOOP; co=_s['co']; n=len(p); X,Y,Z=shape(p[k,0],p[k,1],q,_s['z0'][k],_s['gust']); co[k]=np.stack([X,Y,Z],1)+o; co[n:]=co[e]; co[n:,2]-=_s['th']
    me=_s['ob'].data; me.vertices.foreach_set('co',co.ravel()); me.update(); v=_s['val']; c=ctx.cam.data; v['now'].default_value=min(q,9.); v['focus'].default_value=c.dof.focus_distance; v['aperture'].default_value=c.lens/1000/c.dof.aperture_fstop; v['pixel'].default_value=2*math.tan(c.angle/2)/ctx.OW
