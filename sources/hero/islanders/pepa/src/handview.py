# handview.py out.jpg clip:second:l|r ... : a hand from four sides at a moment of a clip, to see how it lies on the clothes
import sys; a=sys.argv[1:]; sys.argv=sys.argv[:1]; from tbase import *; import acts
sk=acts.Skel.stored(A+'/wip/rig.npz'); B=load(); IM=[]; P0=[load_part(n) for n in ('skin','clothes')]
def pose(q,M):
    q=dict(q); t=np.einsum('ij,jkl->ikl',q['W'].astype('f8'),M); q['V']=np.einsum('ikl,il->ik',t[:,:3,:3],q['V'])+t[:,:3,3]; q['NC']=nrm(np.einsum('nckl,ncl->nck',t[q['T']][:,:,:3,:3],q['NC'].astype('f8'))); return q
for j in a[1:]:
    c,t,s=j.split(':')[:3]; M=np.asarray(acts.mats(sk,acts.CLIPS[c][1](sk,float(t)))); P=[pose(q,M) for q in P0]; c_=P[0]['V'][P0[0]['W'][:,B.bi['middle_01_'+s]]>.4].mean(0); o=1 if s=='l' else -1
    for d in ((.1*o,-1.,.25),(.9*o,-.55,.25),(-.6*o,-.9,.45),(.1*o,-.35,1.)): d=nrm(np.array(d,float)); IM.append(render(P,c_+d*.9,c_,19.,(560,500),sun=(-.5,-.75,.55)))
sheet(IM,4,a[0])
