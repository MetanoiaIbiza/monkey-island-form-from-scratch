# sculpt.py : the last shaping of the face, after the body targets: a hint of a smile that stays at rest (from the CC0 face units) and soft local moves, named by head A's millimetre places.  run: wip/base_raw.npz -> wip/base.npz
import sys, json, os, shutil; from paths import *; sys.path.append(S+'/hero/clothes_island/venv/lib/python3.13/site-packages'); import numpy as np; from units import unit
cA=np.load(S+'/hero/heads/A/wip/base.npz')['co']*1000
REST={'mouth-corner-puller':.27,'mouth-compression':.14,'mouth-parling':0.0,'eyebrows-left-inner-up':.22,'eyebrows-right-inner-up':.24,'eyebrows-left-extern-up':.08,'eyebrows-right-extern-up':.08}
# (x,y,z of head A in mm), radii, move in mm (both sides when x>0: mirrored)
MOVES=[((40,-128,1662),(17,22,15),(.6,-1.8,1.2)),     # apple of the cheek
       ((0,-160,1590),(22,22,14),(0,1.0,1.0)),        # shorter soft chin
       ]
EYE=1.11      # the eyes with their lids a little larger than the body model has them
SLIM=.030     # the jaw and the lower cheeks narrower than the body targets make them (share of the width at the corner of the jaw)
st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
LONG=dict(chin=8.0,nose=1.6,top=7.0,side=6.8,wing=2.2)      # mm: chin lower, tip of the nose lower, skull higher, sides of the head in, wings of the nose wider: from the body model's short wide head to the proportions of a real one
def proportion(co,L=LONG):
    n=len(co); x,y,z=cA[:n].T; a=np.abs(x); sg=np.sign(x); m=.001; co=co.copy()
    co[:,0]-=sg*st(40,86,a)*st(1530,1600,z)*L['side']*m
    low=np.clip((1652-z)/60,0,1); low=np.where(low<.12,low*low/.24,low-.06)/.94; back=.32+.68*st(-28,-84,y); neck=st(1492,1580,z); co[:,2]-=low*back*neck*L['chin']*m
    co[:,2]-=st(1692,1656,z)*st(-60,-120,y)*np.where(z<1652,back*neck,1.)*L['nose']*m
    co[:,2]+=st(1742,1836,z)*L['top']*m
    co[:,0]+=sg*np.exp(-((a-15)/7.5)**2-((z-1660)/9)**2-((y+157)/15)**2)*L['wing']*m
    return co
SMILE=dict(squint=.18,brow_sad=.06,brow_up=.10,smile=.14)             # what stays of a smile round the eyes at rest
def rest(co,r=None,mv=None,eye=None,slim=None):
    co=co.copy(); n=len(co)
    for s in (1,-1):
        c=np.array([s*31.,-122,1691]); q=(cA[:n]-c)/np.array([25,26,17]); d=np.sqrt((q**2).sum(1)); w=np.where(d<1,1-np.clip((d-.62)/.38,0,1)**2*(3-2*np.clip((d-.62)/.38,0,1)),0); k=(np.abs(cA[:n]-c)<[17,22,9]).all(1); o=co[k].mean(0); co+=(w*((EYE if eye is None else eye)-1))[:,None]*(co-o)
    for k,w in (REST if r is None else r).items(): co+=unit(k,n=n)*w
    for c,rad,d in (MOVES if mv is None else mv):
        for s in ((1,-1) if c[0]>0 else (1,)): q=(cA[:n]-np.array(c)*[s,1,1])/np.array(rad); w=np.exp(-(q**2).sum(1)); co+=w[:,None]*np.array(d)*[s,1,1]*.001
    x,y,z=np.abs(cA[:n,0]),cA[:n,1],cA[:n,2]; w=np.where(z>1606,np.exp(-((z-1606)/40)**2),np.exp(-((z-1606)/34)**2))*st(16,52,x)*st(-40,-72,y); co[:,0]*=1-(SLIM if slim is None else slim)*w; return proportion(co)
def soften(co,z,rounds=7,amount=.5):
    """takes the hard edge out of the fold beside the corners of the mouth"""
    from uvmap import body_tris; from scipy.spatial import cKDTree; T=body_tris(z)[0]; isl=np.load(A+'/wip/islands.npz')['isl']; loop=np.intersect1d(np.unique(T[isl==6]),np.unique(T[isl==1])); T=T[isl==1]; E=np.unique(np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1),axis=0); n=len(co); c_=cA[:n]
    w=amount*np.maximum(*[np.exp(-(((c_-np.array([s*37,-141,1633]))/np.array([9,22,19]))**2).sum(1)) for s in (1,-1)])*(1-np.exp(-(cKDTree(c_[loop]).query(c_)[0]/4.)**2)); g=np.zeros(n); np.add.at(g,E.ravel(),1); w[(w<.02)|(g==0)]=0; co=co.copy()
    for _ in range(rounds): a=np.zeros((n,3)); np.add.at(a,E[:,0],co[E[:,1]]); np.add.at(a,E[:,1],co[E[:,0]]); co+=w[:,None]*(a/np.maximum(g,1)[:,None]-co)
    return co
def relax(z):
    """the lids at rest: the upper one covers the top of the iris, the lower one comes up a little"""
    import shapes; L=shapes.Lids(z['co'],z); z['co']=z['co']+L.move('l',.13,.05)+L.move('r',.125,.05); D,_=shapes.build(z); z['co']=z['co']+sum(D[shapes.NAMES.index(k)]*w for k,w in SMILE.items()); z['co']=soften(z['co'],z); import lips; z=lips.close(z); z['co']=lips.seal(z['co'],z,log=True); return z
if __name__=='__main__':
    if not os.path.exists(A+'/wip/base_raw.npz') or '-new' in sys.argv: shutil.copy(A+'/wip/base.npz',A+'/wip/base_raw.npz')
    z=dict(np.load(A+'/wip/base_raw.npz')); z['co']=rest(z['co']); z=relax(z); np.savez(A+'/wip/base.npz',**z); print('sculpted')
