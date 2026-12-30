# rest.py : the last correction of the face, made while packing (gltf.py calls it for every part with shapes, so skin, lashes, brows, beard and teeth stay together)
# 1. the face at rest is a little mixture of its own shapes: lids lower and tired, inner ends of the brows a touch up. the shapes then start from there and still end where they ended
# 2. smile and frown reach further, and a smile also narrows the eyes
import numpy as np
REST=dict(blink_l=.20,blink_r=.20,brow_sad=.14)
MORE=dict(smile=dict(smile=1.28,squint=.30),frown=dict(frown=1.20,brow_sad=.10),brow_up=dict(brow_up=1.15))
def rest(V,D,names):
    """V places, D (14,n,3) movements -> new places, new movements"""
    i={n:k for k,n in enumerate(names)}; D=np.asarray(D,float); E=D.copy(); V=V+sum(a*D[i[n]] for n,a in REST.items())
    for n,m in MORE.items(): E[i[n]]=sum(a*D[i[k]] for k,a in m.items())
    for s in 'lr': E[i['blink_'+s]]=D[i['blink_'+s]]*(1-REST['blink_'+s])                      # closed stays exactly closed
    E[i['wide']]=D[i['wide']]-sum(REST['blink_'+s]*D[i['blink_'+s]] for s in 'lr')            # wide opens as far as before
    E[i['brow_sad']]=D[i['brow_sad']]*(1-REST['brow_sad']); E[i['brow_down']]=D[i['brow_down']]-REST['brow_sad']*D[i['brow_sad']]
    return V,E
