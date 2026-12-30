# skin_ao.py : occlusion of the skin (512 texels) with everything that sits on the figure (cap, hair, beard, clothes) as far as the parts exist
from tbase import *
H=np.load(A+'/wip/skin_hi.npz'); m=np.load(A+'/wip/skin_maps.npz'); t=m['tid'][1::4,1::4]; b=m['bar'][1::4,1::4]; k=t>=0; T=H['T'][t[k]]; P=(H['V'][T]*b[k][:,:,None]).sum(1); N=nrm((H['N'][T]*b[k][:,:,None]).sum(1)); V=[H['V']]; F=[H['T']]; o=len(H['V']); w=np.ones(1)
for n in sys.argv[1:]:
    if os.path.exists(A+f'/wip/part_{n}.npz'): q=load_part(n,raw=True); V.append(q['V']); F.append(q['T']+o); o+=len(q['V'])
b_=BVH(np.concatenate(V),np.concatenate(F)); a=.55*ao(P,N,b_,48,.05,.0012,1.0)+.45*ao(P,N,b_,24,.014,.0008,1.0); im=np.ones(t.shape,'f4'); im[k]=a
from scipy.ndimage import distance_transform_edt; i=distance_transform_edt(~k,return_distances=False,return_indices=True); im=im[i[0],i[1]]; np.save(A+'/wip/skin_ao.npy',im); print('ao',a.min().round(2),a.mean().round(2))
