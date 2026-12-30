# eyes_part.py [light] : both eyeballs of Bruno -> wip/part_eyes.npz (picture: tex_eyes.py)
from tbase import *; import eyes; from eyeset import eyes_of
z=np.load(A+'/wip/base.npz'); lt=len(sys.argv)>1; B=load(); V,T,U,N=[],[],[],[]; o=0
for s,(c,r,g) in eyes_of(z).items(): v,f,u,n=eyes.eyeball(c,r,g,14 if lt else 18,lt); V.append(v); T.append(f+o); U.append(u[f]); N.append(n[f]); o+=len(v); print(s,'centre (three.js x,y,z)',np.round([c[0],c[2],-c[1]],5),'radius',r)
V=np.concatenate(V); W=np.zeros((len(V),len(B.bones))); W[:,B.bi['head']]=1; save_part('eyes'+('_m' if lt else ''),V,np.concatenate(T),np.concatenate(U),np.concatenate(N),W,material='bruno_eyes',tex='eyes.png',rough=.10)
