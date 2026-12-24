# grip of the throwing hand around a ball: every finger closes joint by joint until it rests on the sphere, the thumb looks for the place opposite. prints GRIP, GRIP_SPREAD, GRIP_T for poses.py
# usage: grip_fit.py [radius of the ball]
import sys, json, importlib.util; S='/tmp/vedra'; W=S+'/hero/poses/work'; sys.path[:0]=[S+'/hero/poses']; r=float(sys.argv[1]) if len(sys.argv)>1 else .058
import bpy; bpy.ops.wm.open_mainfile(filepath=W+'/rig.blend'); rig=bpy.data.objects['hero_rig']; sp=importlib.util.spec_from_file_location('pm', S+'/hero/poses/poses.py'); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); from posekit import *; sk=Skel(rig)
f0,n0,a0=m.palm(sk,'r'); H=sk.P0['hand_r']; T=dict(index=(.012,.0105,.0095), middle=(.012,.0105,.0095), ring=(.0115,.010,.009), pinky=(.0105,.009,.008), thumb=(.016,.0125,.011))
def gaps(p,g,C):
    out=[]
    for j in (1,2,3):
        b='%s_%02d_r'%(g,j); a,e=p.pos(b),p.at(b,sk.T0[b]); d=e-a; t=min(1.,max(0.,float((C-a)@d/(d@d)))); out.append(float(np.linalg.norm(a+d*t-C))-r-T[g][j-1])
    return out
def grasp(spread, along, press):
    C=lerp(H,sk.P0['middle_01_r'],along)+n0*(.021-press+r); curl={g:[-6.,2.,2.] for g in m.FING}
    def pose(th=(0,0,0)): p=sk.pose(); m.fingers(p,'r',{k:tuple(v) for k,v in curl.items()},spread,th); return p
    for g in m.FING:
        for j,top in ((0,75),(1,85),(2,55)):
            while curl[g][j]<top:
                q=gaps(pose(),g,C)
                if min(q[j:])<.0005: break
                curl[g][j]+=1.
    best=None
    for ac in range(-20,61,5):
        for be in range(-20,41,5):
            for ti in (0,8,16,24):
                q=gaps(pose((ac,be,ti)),'thumb',C); pen=sum(max(0,-x) for x in q); cost=abs(q[2])+.7*abs(q[1])+4*pen+.0002*(abs(be)+abs(ti))*.3
                if best is None or cost<best[0]: best=(cost,(ac,be,ti),[round(1000*x) for x in q])
    p=pose(best[1]); G={g:[round(1000*x) for x in gaps(p,g,C)] for g in m.FING}; tips=[unit(p.at(g+'_03_r',sk.T0[g+'_03_r'])-C) for g in ('thumb','index','middle','ring')]
    return dict(spread=spread,along=along,C=C,curl={k:tuple(v) for k,v in curl.items()},thumb=best[1],thumb_gap=best[2],gaps=G,oppose=round(float(np.degrees(np.arccos(np.clip(tips[0]@unit(tips[1]+tips[2]+tips[3]),-1,1))))))
for spread in (0,4):
    for along in (.72,.86):
        g=grasp(spread,along,0.); print('GRIP spread',spread,'along',along,'curl',g['curl'],'thumb',g['thumb'],'gap thumb',g['thumb_gap'],'gaps',g['gaps'],'thumb opposite',g['oppose'],'deg')
