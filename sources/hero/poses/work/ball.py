# where the ball lies in the right hand during the clip throw: sphere that touches the pads of thumb, index, middle and ring finger and the palm.
# writes throw.json = data for the game: ball offset in the local axes of the bone hand_r, moment, place and velocity of the release (three.js, person at the origin looking along +z)
# usage: ball.py [radius]
import sys, json, importlib.util; S='/tmp/vedra'; W=S+'/hero/poses/work'; sys.path[:0]=[S+'/hero/poses']; r=float(sys.argv[1]) if len(sys.argv)>1 else .058
import bpy; bpy.ops.wm.open_mainfile(filepath=W+'/rig.blend'); rig=bpy.data.objects['hero_rig']; sp=importlib.util.spec_from_file_location('pm', S+'/hero/poses/poses.py'); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); m.add_clips(rig,['throw']); from posekit import *; sk=Skel(rig)
f0,n0,a0=m.palm(sk,'r'); H=sk.P0['hand_r']; res=[]
for f in range(4,15):
    p=read(sk,'throw',f); R=p.D('hand_r'); back=lambda x: R.T@(x-p.pos('hand_r'))+H; pts=[]
    for b,t in (('index_03_r',.010),('middle_03_r',.010),('ring_03_r',.009),('thumb_03_r',.012),('index_02_r',.013),('middle_02_r',.013)):
        for s in (.4,1.): pts.append((back(p.at(b, lerp(sk.P0[b],sk.T0[b],s))), t))
    K=lerp(H, sk.P0['middle_01_r'], .85); pts.append((K, .020)); X=K+n0*(.02+r)+f0*.02; 
    for it in range(400):
        g=np.zeros(3)
        for q,t in pts: d=X-q; L=np.linalg.norm(d); w=1. if L<r+t else .25; g+=w*(L-(r+t))*d/L
        X=X-.12*g
    gap=[round(1000*(np.linalg.norm(X-q)-r-t)) for q,t in pts]; res.append(X); print('BALL frame',f,'centre in the rest pose',np.round(X,4),'gaps mm',gap)
C=np.mean(res[4:10],0); print('BALL mean',np.round(C,4),'spread mm',np.round(1000*np.ptp(np.array(res[4:10]),axis=0),1)); T=lambda v: [round(float(v[0]),3), round(float(v[2]),3), round(float(-v[1]),3)]; L=np.array((rig.matrix_world @ rig.data.bones['hand_r'].matrix_local).inverted()); off=(L@np.append(C,1))[:3]; F=m.RELEASE*30; f=int(F); q=[read(sk,'throw',i).at('hand_r',C) for i in (f-1,f,f+1,f+2)]; v=lerp((q[2]-q[0])*15,(q[3]-q[1])*15,F-f); x=lerp(q[1],q[2],F-f)
d=dict(clip='throw', release=m.RELEASE, ball=dict(radius=r, bone='hand_r', offset=[round(float(x),4) for x in off]), point=T(x), velocity=T(v), speed=round(float(np.linalg.norm(v)),2)); json.dump(d, open(S+'/hero/poses/throw.json','w'), indent=1); print('BALL throw.json', json.dumps(d))
