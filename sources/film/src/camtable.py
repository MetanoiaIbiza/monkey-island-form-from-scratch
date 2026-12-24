# camera of every picture (place, direction, field of view, focus) -> out/cam.npz, read by post.py.  src/r -s src/camtable.py
import sys; sys.path.insert(0,'/tmp/vedra/film/src'); import importlib.util
sys.argv=sys.argv[:1]+['--']; sp=importlib.util.spec_from_file_location('shot','/tmp/vedra/film/src/shot.py'); sh=importlib.util.module_from_spec(sp); sp.loader.exec_module(sh); from fx import *
import types
sc=reset(); ctx=types.SimpleNamespace(cam=camera((0,0,8),(0,1,8),fov_x=45)); loc,R,tx,foc,fs=[],[],[],[],[]
for i in range(621):
    s=i if i<600 else i-240; sh.set_cam(ctx,s/30); bpy.context.view_layer.update(); m=ctx.cam.matrix_world; loc.append(m.translation[:]); R.append([list(r)[:3] for r in m.to_3x3()]); tx.append(math.tan(ctx.cam.data.angle/2)); p=sh.cam_at(s/30); foc.append(p[7]); fs.append(p[8])
os.makedirs(F+'/out',exist_ok=True); np.savez(F+'/out/cam.npz',loc=np.array(loc),R=np.array(R),tx=np.array(tx),focus=np.array(foc),fstop=np.array(fs),sun=np.array([sh.SUN_AZ,sh.SUN_EL])); print('camera table saved')
