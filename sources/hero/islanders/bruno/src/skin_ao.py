# skin_ao.py [step=4] : occlusion of the skin (2048/step texels) with everything that sits on the figure (beret, hair, moustache and beard, clothes) -> wip/skin_ao.npy, read by skin.py
import time; from kit import *
from scipy.ndimage import distance_transform_edt,gaussian_filter
kv=dict(a.split('=') for a in sys.argv[1:]); st=int(kv.get('step',4)); H=np.load(A+'/wip/skin_hi.npz'); m=np.load(A+'/wip/skin_maps.npz'); t=m['tid'][st//4::st,st//4::st]; b=m['bar'][st//4::st,st//4::st]; k=t>=0
T=H['T'][t[k]]; P=(H['V'][T]*b[k][:,:,None]).sum(1); N=nrm((H['N'][T]*b[k][:,:,None]).sum(1)); V=[H['V']]; F=[H['T']]; o=len(H['V'])
for n in ('clothes','hair','face'):
    q=load_part(n,raw=True); Q=q['V']; I=q['T']
    if n=='face': I=I[Q[I][:,:,2].max(1)<1.700]                       # brows and lashes throw no shade of their own
    if n=='hair': c=Q[I].mean(1); I=I[(c[:,2]<1.80)|(np.abs(c[:,0])>.05)]
    V.append(Q); F.append(I+o); o+=len(Q)
b_=BVH(np.concatenate(V),np.concatenate(F)); t0=time.time(); a=.55*ao(P,N,b_,40,.05,.0014,1.0)+.45*ao(P,N,b_,20,.014,.0010,1.0); im=np.ones(t.shape,'f4'); im[k]=a
i=distance_transform_edt(~k,return_distances=False,return_indices=True); im=gaussian_filter(im[i[0],i[1]],.8*4/st); np.save(A+f'/wip/skin_ao{"" if st==4 else "_test"}.npy',im); print('ao',len(P),'points',a.min().round(2),a.mean().round(2),f'{time.time()-t0:.0f} s')
if st!=4:
    from PIL import Image; Image.fromarray((np.clip(im,0,1)*255).astype('u1')).resize((1024,1024)).save(A+'/wip/skin_ao_test.png')
