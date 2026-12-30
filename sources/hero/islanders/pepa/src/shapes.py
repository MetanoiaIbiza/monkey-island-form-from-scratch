# shapes.py : the 14 face shapes of Pepa as point moves of the whole body mesh (metres, Blender space) -> wip/shapes.npz (D[14,n,3], names). raw material: CC0 face units; lids are closed exactly on her own eyeballs, jaw, lips and cheeks are corrected
import sys; from kit import *; from eyeset import eyes_of; from units import unit
NAMES='blink_l blink_r squint wide brow_up brow_down brow_sad open ee oo mbp fv smile frown'.split()
cA=np.load(S+'/hero/heads/A/wip/base.npz')['co']*1000
def blob(c,r,p=1.,both=True):
    """soft region round a place of head A (mm), on both sides"""
    n=len(cA); w=0
    for s in ((1,-1) if both and c[0] else (1,)): w=w+np.exp(-((((cA-np.array(c)*[s,1,1])/np.array(r))**2).sum(1))**p)
    return w
def mirror_index():
    from scipy.spatial import cKDTree; c0=np.load(S+'/fit/base.npz')['co'][:13380]; return cKDTree(c0).query(c0*[-1,1,1])[1]
class Lids:
    """both eyes: rings of 28 columns round the opening. columns 0..16 = upper lid from the inner to the outer corner, 16..28 = lower lid back to the inner corner"""
    UP=dict(in4=.25,in3=.45,in2=.7,in1=.9,out0=1,out1=1,out2=1,out3=.97,out4=.86,out5=.64,out6=.36,out7=.20,out8=.10,out9=.04); LO=dict(in4=.3,in3=.5,in2=.7,in1=.9,out0=1,out1=1,out2=1,out3=.93,out4=.80,out5=.62,out6=.45,out7=.31,out8=.18,out9=.09)
    def __init__(s,co,z):
        r=np.load(A+'/wip/lidrings.npz'); mir=mirror_index(); s.co=co; s.E=eyes_of(dict(gnames=z['gnames'],gptr=z['gptr'],gid=z['gid'],co=co)); s.R={'l':{k:r[k] for k in r.files},'r':{k:mir[r[k]] for k in r.files}}; n=len(co)
        s.lock=np.zeros(n); lk=dict(in4=1,in3=1,in2=1,in1=1,out0=1,out1=1,out2=1,out3=1,out4=.95,out5=.85,out6=.65,out7=.42,out8=.2,out9=.05)       # how strongly the lid keeps to itself when the brow moves
        for e in 'lr':
            for k,v in s.R[e].items(): s.lock[v]=np.maximum(s.lock[v],lk[k])
    def move(s,e,up=0.,lo=0.,bul=.0009,over=.00035):
        """upper lid goes down by the part `up` of the opening, the lower one up by `lo` (both 0..1; up+lo=1 closes)"""
        c,R,_=s.E[e]; D=np.zeros_like(s.co); P={k:s.co[v]-c for k,v in s.R[e].items()}; an=lambda p:np.arctan2(p[...,2],-p[...,1]); q=P['out2']; ph=an(q); X=q[:,0]*(1 if e=='l' else -1); up_i=np.arange(0,17); lo_i=np.r_[np.arange(16,28),0]
        lx,lp=X[lo_i][::-1],ph[lo_i][::-1]; o=np.argsort(lx); low=lambda x:np.interp(x,lx[o],lp[o]); ux=X[up_i]; o2=np.argsort(ux); high=lambda x:np.interp(x,ux[o2],ph[up_i][o2]); clos=(up+lo>.98)
        for k,v in s.R[e].items():
            p=P[k]; x=p[:,0]*(1 if e=='l' else -1); a=an(p); rad=np.hypot(p[:,1],p[:,2]); xx=np.clip(X,X[up_i].min(),X[up_i].max()); gap=np.maximum(high(xx)-low(xx),0)
            for idx,wt,sg,am in ((up_i,s.UP[k],-1,up),(lo_i,s.LO[k],1,lo)):
                i=idx[1:-1] if idx is lo_i else idx; g=gap[i]*am*wt*sg; 
                if clos and sg<0: g=g-(over/R)*wt*np.clip(gap[i]/.25,0,1)
                a2=a[i]+g; b=np.clip(gap[i]/.45,0,1)*abs(am)*wt*bul*(1. if sg<0 else .35); r2=rad[i]+b; new=np.stack([p[i,0],-np.cos(a2)*r2,np.sin(a2)*r2],1); D[v[i]]=new-p[i]
        return D
def smoother(z,n):
    """averages a field of moves over the neighbours on the skin"""
    import scipy.sparse as sp; Q=z['Q']; Q=Q[(Q<n).all(1)]; a=np.concatenate([Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,3]],Q[:,[3,0]]]); a=a[a[:,0]!=a[:,1]]; M=sp.coo_matrix((np.ones(2*len(a)),(np.r_[a[:,0],a[:,1]],np.r_[a[:,1],a[:,0]])),shape=(n,n)).tocsr(); M.data[:]=1; d=np.maximum(np.asarray(M.sum(1)).ravel(),1); M=sp.diags(1/d)@M; w0=np.asarray(M.sum(1)).ravel()[:,None]
    def f(D,it=10,k=.6):
        for _ in range(it): D=np.where(w0>0,D*(1-k)+k*(M@D),D)
        return D
    return f
def follow(D,co,near,c=(29.8,-142.,1436.),r=9.,R=46.):
    """the skin beside the mouth corners goes along with the corner and stays behind evenly towards the cheek: the crease at the corner is carried along, not pulled out into a smear. c: corner in mm in her own body; up to r it goes along fully, at R not at all; upwards (towards the nose) it reaches less far"""
    n=len(D); m=co[:n]*1000; O=D.copy(); sk_=np.arange(n)<13380
    for sx in (1,-1):
        e=m-np.array(c)*[sx,1,1]; q=np.linalg.norm(e*np.stack([np.ones(n),np.full(n,.8),np.where(e[:,2]>0,1.45,1.05)],1),axis=1); x=m[:,0]*sx; C=D[sk_&near&(q<2.6)].mean(0)*[1,.85,.8]; t=np.clip((R-q)/(R-r),0,1); f=t*t*(3-2*t); a=np.where(near,np.clip((x-29.)/2.5,0,1),np.clip((x-19.)/9.,0,1)); f=(f*a*a*(3-2*a)*sk_*(m[:,1]<-95))[:,None]; O+=f*(C-D)
    return O
def ease(D,D0,co,near,z,c=(29.8,-142.,1436.),r=3.6,R=46.,wf=2.6,pf=1.05):
    """between the lips (with a small disc round each corner) and nose, cheek and chin the move runs out as evenly as a stretched skin: no edge and no block round the mouth; the laugh line goes in evenly with the corner, so it gets straight and does not break. D: move with follow(), D0: move before it (holds outside)"""
    import scipy.sparse as sp; from scipy.sparse.linalg import splu; n=len(D); m=co[:n]*1000; ax=np.abs(m[:,0]); q=np.linalg.norm(np.stack([ax,m[:,1],m[:,2]],1)-np.array(c),axis=1); from uvmap import body_tris; from scipy.spatial import cKDTree; il=np.load(A+'/wip/islands.npz')['isl']; tb=body_tris(z)[0]; sk_=np.isin(np.arange(n),tb[il==1]); dl=cKDTree(m[np.intersect1d(tb[il==6],tb[il==1])]).query(m)[0]; near=near&(dl<np.interp(ax,[0,12,22,30],[10.5,9.5,6.5,4.]))       # only the lips themselves are held
    free=sk_&~near&(q>r)&(q<R)&(m[:,1]<-88)&~((ax<np.interp(m[:,2],[1450,1457,1466],[0,16,25]))&(m[:,2]>1450))&~((ax<15)&(m[:,2]<1420)); Q=z['Q']; Q=Q[(Q<13380).all(1)]; e=np.concatenate([Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,3]],Q[:,[3,0]]]); e=np.unique(np.sort(e[e[:,0]!=e[:,1]],1),axis=0); w=1/np.maximum(np.linalg.norm(m[e[:,0]]-m[e[:,1]],axis=1),.3)
    X=np.where((q<R)[:,None],D,D0); h=cA[:n]; hx=np.abs(h[:,0]); L_=np.array([(16.4,1667.6),(20.8,1660.2),(26.2,1651.6),(31.4,1642.4),(34.6,1632.6)]); d_=np.full(n,99.); u_=np.zeros(n); l_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(L_,axis=0),axis=1))]      # the laugh line as skin.py paints it, on head A
    for k in range(4): v=L_[k+1]-L_[k]; t=np.clip(((hx-L_[k,0])*v[0]+(h[:,2]-L_[k,1])*v[1])/(v@v),0,1); dd=np.hypot(hx-L_[k,0]-t*v[0],h[:,2]-L_[k,1]-t*v[1]); g=dd<d_; d_[g]=dd[g]; u_[g]=((l_[k]+t*(l_[k+1]-l_[k]))/l_[-1])[g]
    for sx in (1,-1): i=np.flatnonzero(sk_&~near&(d_<wf)&(h[:,0]*sx>0)&(h[:,1]<-105)); C=D[sk_&(np.linalg.norm(m-np.array(c)*[sx,1,1],axis=1)<3.2)].mean(0)*[.92,.80,.8]; X[i]=C*(u_[i]**pf)[:,None]; free[i]=False
    M=sp.coo_matrix((np.r_[w,w],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); Lp=(sp.diags(np.asarray(M.sum(1)).ravel())-M).tocsr(); f=np.flatnonzero(free); b=np.flatnonzero(~free); lu=splu(Lp[f][:,f].tocsc()); X[f]=lu.solve(-(Lp[f][:,b]@X[b])); return X
def jaw_axis(z,co):
    """rigid turn of the lower jaw that the unit mouth-open does to the lower teeth: axis point, angle"""
    n=list(z['gnames']); g=z['gid'][z['gptr'][n.index('helper-lower-teeth')]:z['gptr'][n.index('helper-lower-teeth')+1]]; p=co[g]; q=p+unit('mouth-open',n=len(co))[g]; a,b=p[:,1:]-p[:,1:].mean(0),q[:,1:]-q[:,1:].mean(0); H=a.T@b; th=np.arctan2(H[0,1]-H[1,0],H[0,0]+H[1,1]); c,s=np.cos(th),np.sin(th); Rm=np.array([[c,-s],[s,c]]); t=q[:,1:].mean(0)-Rm@p[:,1:].mean(0); piv=np.linalg.solve(np.eye(2)-Rm,t); return piv,th
def build(z,co=None):
    co=z['co'] if co is None else co; n=len(co); u=lambda k,w=1.,race='caucasian':unit(k,race,n)*w; lr=lambda k,a=1.,b=None:u(k.replace('*','left'),a)+u(k.replace('*','right'),a if b is None else b); L=Lids(co,z); D={}; off=1-L.lock[:,None]; mm=.001; lm=lambda v:np.array(v)*mm; B=lambda c,r,d,p=1.,both=True: sum(np.exp(-((((cA[:n]-np.array(c)*[s,1,1])/np.array(r))**2).sum(1))**p)[:,None]*lm(d)*[s,1,1] for s in ((1,-1) if both and c[0] else (1,)))
    D['blink_l']=L.move('l',.84,.16); D['blink_r']=L.move('r',.84,.16)
    ck=B((42,-132,1668),(17,24,13),(1.0,-1.6,2.6))+B((34,-142,1679),(13,16,5.5),(0,-.7,1.3)); D['squint']=L.move('l',.10,.30)+L.move('r',.10,.30)+ck*off*.75+B((50,-126,1693),(8,14,9),(-1.3,.2,0))*off+lr('eyebrows-*-down',.18)*off
    sm=smoother(z,n); 
    def bl(k,a=1.,b=None,it=14,keep=.9): q=lr(k,a,b); t=sm(q,it); return t*keep*np.linalg.norm(q,axis=1).max()/max(np.linalg.norm(t,axis=1).max(),1e-9)
    D['wide']=L.move('l',-.24,-.05)+L.move('r',-.24,-.05)+bl('eyebrows-*-up',.25)*off
    D['brow_up']=bl('eyebrows-*-up',1.15,1.25)*off+bl('eyebrows-*-extern-up',.25)*off; D['brow_down']=bl('eyebrows-*-down',1.18)*off+B((9,-150,1704),(9,14,12),(-2.4,-.8,-.7))*off+B((0,-152,1700),(5,12,8),(0,-.9,-.6),both=False)*off
    D['brow_sad']=bl('eyebrows-*-inner-up',1.45,it=24)*off+bl('eyebrows-*-extern-up',-.30)*off+bl('eyebrows-*-down',.10)*off
    # ---- mouth
    op=.47; D['open']=u('mouth-open',op)+B((0,-160,1645),(20,20,8),(0,0,.7),both=False)+B((33,-138,1640),(12,20,14),(-1.2,.8,-.6))
    lipU=blob((0,-168,1640),(27,24,5.2),1.6); lipL=blob((0,-168,1628),(25,24,6.5),1.6); part=lambda a,b:lipU[:n,None]*lm((0,0,a))+lipL[:n,None]*lm((0,0,-b)); import lips; ls_=lips.lipset(z,n); t_=np.clip((1652-cA[:n,2])/12,0,1); t_=t_*t_*(3-2*t_)*np.exp(-(cA[:n,0]/22)**2)*(cA[:n,1]<-120)*np.where(ls_['near'],np.where(ls_['up'],1.,np.where(ls_['low'],0.,.4)),(cA[:n,2]>1634)*1.); lift=lambda q:t_[:,None]*lm((0,-.2,q)); D['open']=D['open']+lift(1.9)       # the upper lip gives way a little, so that the upper teeth show
    D['ee']=u('mouth-retraction',.80)+u('mouth-part-later',.26)+u('mouth-parling',.55)+B((40,-134,1660),(15,22,12),(.6,-.8,1.0)); D['oo']=u('mouth-pursing',1.0)+u('mouth-protusion',.12)+u('mouth-open',op*.30)+part(.0004,-.0006)*0+lipU[:n,None]*lm((0,0,-1.0))+lipL[:n,None]*lm((0,0,2.0))+lift(.5)+B((23,-150,1639),(8,17,8.5),(-.4,-.3,-3.6))          # the corners come down, so the opening is round
    o_=D['oo']; D['oo']=ease(follow(o_,co,ls_['near']),o_,co,ls_['near'],z)
    D['mbp']=u('mouth-compression',.62)+B((0,-168,1634),(24,24,8),(0,1.4,0),both=False); D['fv']=u('mouth-parling',.50)+u('mouth-compression',.18)+lipL[:n,None]*lm((0,3.4,3.0))
    D['smile']=u('mouth-corner-puller',.56)+ck*off*1.0+L.move('l',.03,.13)+L.move('r',.03,.13)+u('nose-left-elevation',.12)+u('nose-right-elevation',.12); D['frown']=u('mouth-corner-puller',-.36)+u('mouth-depression',.86)+B((0,-160,1612),(18,18,9),(0,-.8,1.6),both=False)
    # closed lips stay closed in these three
    for k in ('smile','frown','mbp'): D[k]=lips.seal(co+D[k],z,over=.0006)-co
    return np.stack([D[k] for k in NAMES]),L
MIX={'open+oo':dict(open=.5,oo=.6),'open+ee':dict(open=.4,ee=.5),'smile+open':dict(smile=.5,open=.4),'blink+brow_up':dict(blink_l=1,blink_r=1,brow_up=1),'blink .5':dict(blink_l=.5,blink_r=.5),'wink smile':dict(blink_l=1,smile=.7),'smile+squint':dict(smile=.8,squint=.6)}
if __name__=='__main__':
    z=np.load(A+'/wip/base.npz'); D,L=build(z); np.savez(A+'/wip/shapes.npz',D=D.astype('f4'),names=np.array(NAMES)); print({k:round(float(np.linalg.norm(d,axis=1).max()*1000),1) for k,d in zip(NAMES,D)}); print('jaw',jaw_axis(z,z['co']))
    c,R,_=L.E['l']; r=L.R['l']
    for t in (.25,.5,.75,1.): q=z['co']+D[0]*t; print('blink',t,{k:round(float((np.linalg.norm(q[r[k]]-c,axis=1).min()-R)*1000),2) for k in ('out1','out2','out3','out4','out5')},'opening',round(float((q[r['out2'][8]][2]-q[r['out2'][22]][2])*1000),2))
