# lids.py : the eyelids as rings of points around each eye (0 = edge at the eyeball ... 9 = hood and bag). turns them round the eyeball's cross axis, so that they always slide on the ball
import sys; from kit import *; from eyeset import eyes_of; from scipy.spatial import cKDTree
KS=['in4','in3','in2','in1']+['out%d'%i for i in range(10)]
class Lids:
    def __init__(s,z,co=None):
        s.co=z['co'] if co is None else co; s.E=eyes_of(dict(co=s.co,gnames=z['gnames'],gid=z['gid'],gptr=z['gptr'])); R=np.load(A+'/wip/lidrings.npz'); c0=np.load(S+'/fit/base.npz')['co'][:13380]; m=cKDTree(c0).query(c0*[-1,1,1])[1]; s.R={'l':{k:R[k] for k in KS},'r':{k:m[R[k]] for k in KS}}; s.up=np.arange(1,15); s.lo=np.r_[np.arange(15,28),0]      # columns of the upper and of the lower lid (0 inner corner, 14 outer corner)
    def ang(s,sd,p): c,r,_=s.E[sd]; q=p-c; return np.arctan2(q[:,2],-q[:,1]),np.hypot(q[:,2],q[:,1])
    def rim(s,sd,up,k='out1',co=None):
        """edge of a lid as a table |x| -> angle round the cross axis"""
        co=s.co if co is None else co; v=s.R[sd][k][np.r_[0,s.up] if up else np.r_[14,s.lo]]; a,_=s.ang(sd,co[v]); x=np.abs(co[v,0]); o=np.argsort(x); return x[o],a[o]
    def turn(s,sd,up,w,f,radial=None,co=None):
        """moves lid points: ring weights w (dict ring -> 0..1), angle f(|x|) in radians for the edge; radial(k): added distance from the eyeball centre. returns (points, movement)"""
        co=s.co if co is None else co; c,r,_=s.E[sd]; I,D=[],[]
        for k in KS:
            if not w.get(k,0) and radial is None: continue
            v=s.R[sd][k][s.up if up else s.lo]; p=co[v]; a,h=s.ang(sd,p); a2=a+w.get(k,0)*f(np.abs(p[:,0])); q=p.copy(); q[:,1]=c[1]-np.cos(a2)*h; q[:,2]=c[2]+np.sin(a2)*h
            if radial is not None: q+=nrm(q-c)*np.asarray(radial(k,np.abs(p[:,0])))[:,None]
            I.append(v); D.append(q-p)
        return np.concatenate(I),np.concatenate(D)
WU={'in3':.4,'in2':.75,'in1':1,'out0':1,'out1':1,'out2':1,'out3':1,'out4':.93,'out5':.80,'out6':.62,'out7':.42,'out8':.17,'out9':.05}
WL={'in3':.3,'in2':.6,'in1':1,'out0':1,'out1':1,'out2':1,'out3':1,'out4':.90,'out5':.76,'out6':.60,'out7':.43,'out8':.24,'out9':.10}
