# computes the pictures of the film as EXR (linear light, with depth and a mask for far things); can be stopped and started again, several at the same time on different ranges
# src/r -s src/render.py out=frames/a a=0 b=621 step=1 h=1920 spp=16 parts=... [order=coarse] [threads=4] [blur=1]
import sys; sys.path.insert(0,'/tmp/vedra/film/src'); import importlib.util
a=dict(x.split('=',1) for x in sys.argv[sys.argv.index('--')+1:]); sys.argv=sys.argv[:1]+['--']
sp=importlib.util.spec_from_file_location('shot','/tmp/vedra/film/src/shot.py'); sh=importlib.util.module_from_spec(sp); sp.loader.exec_module(sh); from fx import *
H=int(a.get('h',1920)); W=round(H*sh.OW/sh.OH/2)*2; out=os.path.join(F,a['out']); os.makedirs(out,exist_ok=True)
ctx=sh.build(a.get('parts',','.join(sh.ALL)).split(','),a.get('draft')=='1',a.get('skip','').split(',')); sc=ctx.sc; cycles(sc,W,H,int(a.get('spp',16)),threads=int(a.get('threads',2))); sh.look(sc)
vl=sc.view_layers[0]; vl.use_pass_z=True; vl.use_pass_mist=True; m=sc.world.mist_settings; m.start=20; m.depth=20; m.falloff='LINEAR'; sc.cycles.denoising_quality=a.get('dq','BALANCED'); sc.cycles.denoising_prefilter=a.get('dp','FAST')
if a.get('ad'): sc.cycles.use_adaptive_sampling=True; sc.cycles.adaptive_threshold=float(a['ad']); sc.cycles.adaptive_min_samples=int(a.get('amin',4))
im=sc.render.image_settings; im.media_type='MULTI_LAYER_IMAGE' if hasattr(im,'media_type') else None; im.file_format='OPEN_EXR_MULTILAYER'; im.color_depth='16'; im.exr_codec=a.get('codec','DWAA'); sc.render.use_overwrite=True
blur=a.get('blur','1')=='1'; sc.render.use_motion_blur=blur; sc.render.motion_blur_shutter=.5
def key_cam(t):
    """camera keys around the current frame, so that Cycles sees how the camera moves while the shutter is open"""
    c=ctx.cam; f=sc.frame_current; c.animation_data_clear(); c.data.animation_data_clear(); q0=None
    for k in (-1,0,1):
        sh.set_cam(ctx,max(t+k/30,0.)); q=c.rotation_quaternion.copy()
        if q0 is not None and q.dot(q0)<0: q.negate(); c.rotation_quaternion=q
        q0=q; c.keyframe_insert('location',frame=f+k); c.keyframe_insert('rotation_quaternion',frame=f+k); c.data.keyframe_insert('lens',frame=f+k)
    for ad in (c.animation_data,c.data.animation_data):
        for fc in fcurves(ad):
            for p in fc.keyframe_points: p.interpolation='LINEAR'
    sh.set_cam(ctx,t); bpy.context.view_layer.update()
def fcurves(ad):
    act=ad.action
    if hasattr(act,'fcurves') and len(getattr(act,'fcurves')): return list(act.fcurves)
    r=[]
    for l in act.layers:
        for s in l.strips:
            for b in s.channelbags: r+=list(b.fcurves)
    return r
fr=list(range(int(a.get('a',0)),int(a.get('b',600)),int(a.get('step',1)))); T1=time.time(); n=0; BOX=[float(v)/1920 for v in a['box'].split(',')] if a.get('box') else None      # box=x0,y0,x1,y1 in pixels of the square master picture from top left: only this part is computed
if BOX: r=sc.render; r.use_border=True; r.use_crop_to_border=False; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=BOX[0],BOX[2],1-BOX[3],1-BOX[1]
if a.get('only'): fr=[int(v) for v in a['only'].split(',')]
if a.get('order')=='coarse': fr=sorted(fr,key=lambda i:(i%8!=0,i%4!=0,i%2!=0,i))
for i in fr:
    src=i if i<600 else i-240                         # 600..620 show the same as 360..380
    p=f'{out}/{i:04d}.exr'
    if os.path.exists(p) or os.path.exists(p+'.lock') and time.time()-os.path.getmtime(p+'.lock')<900: continue
    open(p+'.lock','w').write(str(os.getpid())); t0=time.time(); sc.cycles.seed=src*7+1; sh.at(ctx,src/30); t1=time.time()
    if blur and 0<src<=362: key_cam(src/30)
    elif blur: ctx.cam.animation_data_clear(); ctx.cam.data.animation_data_clear(); sh.set_cam(ctx,src/30); sc.render.use_motion_blur=False
    sc.render.filepath=p+'.tmp.exr'; bpy.ops.render.render(write_still=True); q=p+'.tmp.exr'; os.replace(q,p); os.remove(p+'.lock'); n+=1; open(f'{out}/times.txt','a').write(f'{i} {t1-t0:.1f} {time.time()-t1:.1f}\n'); print(f'{i:04d} set {t1-t0:.1f} s, picture {time.time()-t1:.1f} s, mean {(time.time()-T1)/n:.1f} s',flush=True)
print('DONE',flush=True)
