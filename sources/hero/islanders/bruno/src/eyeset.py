# where the eyeballs sit: centre, radius, gaze
import numpy as np
def eyes_of(z):
    co=z['co']; n=list(z['gnames']); g=lambda k: z['gid'][z['gptr'][n.index(k)]:z['gptr'][n.index(k)+1]]; out={}
    for s in 'lr':
        p=co[g(f'helper-{s}-eye')]; B=np.c_[2*p,np.ones(len(p))]; q=np.linalg.lstsq(B,(p**2).sum(1),rcond=None)[0]; c=q[:3]; r=np.sqrt(q[3]+(c**2).sum()); sx=1 if s=='l' else -1
        out[s]=(c+np.array([0,-.0005,-.0018]),.01522,(-sx*.012,-1,0.))      # lower than the lids' own ball, so that the upper lid rests on the iris and no white shows under it; gaze almost parallel
    return out
