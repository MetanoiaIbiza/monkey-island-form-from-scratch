# units.py : reads the CC0 face units (expression targets of the same body mesh) as point moves in Blender space (metres)
import gzip, glob, os; import numpy as np; from paths import S,A
UD=S+'/hero/blender_user/extensions/user_default/mpfb/data/targets/expression/units/'
def unit(name,race='caucasian',n=None):
    I,D=[],[]
    for l in gzip.open(f'{UD}{race}/{name}.target.gz','rt'):
        q=l.split()
        if len(q)==4 and not l.startswith('#'): I.append(int(q[0])); D.append([float(x) for x in q[1:]])
    D=np.array(D).reshape(-1,3); d=np.zeros((n or 19158,3)); d[np.array(I,int)]=np.stack([D[:,0],-D[:,2],D[:,1]],1)*.1; return d
if __name__=='__main__':
    z=np.load(A+'/wip/base.npz'); n=len(z['co']); gn=list(z['gnames']); g=lambda k:z['gid'][z['gptr'][gn.index(k)]:z['gptr'][gn.index(k)+1]]; print('points',n)
    body=np.zeros(n,bool); body[g('body')]=True; te=np.r_[g('helper-lower-teeth')]; ut=g('helper-upper-teeth'); to=g('helper-tongue'); lp=g('lips'); la=np.r_[g('helper-l-eyelashes-1'),g('helper-l-eyelashes-2')]
    for p in sorted(glob.glob(UD+'caucasian/*.target.gz')):
        k=os.path.basename(p)[:-10]; d=unit(k,n=n); m=np.linalg.norm(d,axis=1)*1000; mx=lambda i:round(float(m[i].max()),1); j=np.argmax(np.where(body,m,0)); print(f'{k:34s} body {mx(body):5.1f} mm at {np.round(z["co"][j],3)} by {np.round(d[j]*1000,1)}  low teeth {mx(te)} up teeth {mx(ut)} tongue {mx(to)} lips {mx(lp)} lashes {mx(la)}')
