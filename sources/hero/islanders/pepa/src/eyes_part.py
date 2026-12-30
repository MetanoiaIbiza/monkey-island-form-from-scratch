# eyes_part.py [seg] : the two eyeballs of Pepa -> wip/part_eyes.npz (picture: tex_eyes.py) and wip/eyes.json (centre and radius of each ball)
from tbase import *; import eyes; from eyeset import eyes_of
B=load(); z=np.load(A+'/wip/base.npz'); rA=eyes_of(np.load(S+'/hero/heads/A/wip/base.npz'))['l'][1]; V,T,U,N=[],[],[],[]; o=0; J={}; seg=int(sys.argv[1]) if len(sys.argv)>1 else 16
for s,(c,r,g) in eyes_of(z).items():
    eyes.IRIS=5.85e-3*1.045; v,f,u,n=eyes.eyeball(c,r,(-(1 if s=='l' else -1)*.03,-1,0),seg,eyes.KS if seg>13 else (0,.32,1.0,1.4,2.4,3.4,4.2)); u=u*[.5,1]+[.5*(s=='l'),0]; V.append(v); T.append(f+o); U.append(u[f]); N.append(n[f]); o+=len(v); J['left' if s=='l' else 'right']=dict(centre=[float(round(x,5)) for x in (c[0],c[2],-c[1])],radius=round(float(r),5))
V=np.concatenate(V); W=np.zeros((len(V),len(B.bones))); W[:,B.bi['head']]=1; save_part('eyes'+('_lo' if seg<16 else ''),V,np.concatenate(T),np.concatenate(U),np.concatenate(N),W,material='pepa_eyes',tex='eyes.png',rough=.16); json.dump(J,open(A+'/wip/eyes.json','w')); print(J,'tris',sum(len(t) for t in T))
