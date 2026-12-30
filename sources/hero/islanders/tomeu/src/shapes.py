# shapes.py : the 14 face shapes as movements of every point of the base mesh (skin, inside of the mouth, eye sockets). raw material: the CC0 expression units of the same base mesh, corrected and completed here -> wip/shapes.npz (D: 14 x points x 3, metres, build space; jaw: how much a point belongs to the lower jaw)
import gzip; from lids import *; from uvmap import body_tris
KEYS=['blink_l','blink_r','squint','wide','brow_up','brow_down','brow_sad','open','ee','oo','mbp','fv','smile','frown']
UN=S+'/hero/blender_user/extensions/user_default/mpfb/data/targets/expression/units/caucasian/'
def unit(n):
    I,D=[],[]
    for l in gzip.open(UN+n+'.target.gz','rt'):
        q=l.split()
        if len(q)==4 and not l.startswith('#'): I.append(int(q[0])); D.append([float(x) for x in q[1:]])
    D=np.array(D).reshape(-1,3); o=np.zeros((19158,3)); o[np.array(I,int)]=np.stack([D[:,0],-D[:,2],D[:,1]],1)*.1; return o
z=np.load(A+'/wip/base.npz'); co=z['co']; T,_,_=body_tris(z); II=np.load(A+'/wip/islands.npz'); isl=II['isl']; X,Y,Z=(co*1000).T; aX=np.abs(X); sX=np.sign(X); L=Lids(z,co); E=L.E; N=vnorm(co,T,False)
head=np.zeros(len(co),bool); head[np.unique(T[np.isin(isl,(0,1,6,7,8))])]=True; head&=Z>1380; skin=np.zeros(len(co),bool); skin[np.unique(T[isl==1])]=True; bag=np.zeros(len(co),bool); bag[np.unique(T[isl==6])]=True
n_=list(z['gnames']); grp=lambda k:z['gid'][z['gptr'][n_.index(k)]:z['gptr'][n_.index(k)+1]]
G=lambda c,r,p=1.:np.exp(-(((aX-c[0])/r[0])**2+((Y-c[1])/r[1])**2+((Z-c[2])/r[2])**2)**p)                       # soft region round a place on both sides (mm)
def mv(w,dx=0.,dy=0.,dz=0.): return np.stack(np.broadcast_arrays(w*dx*sX,w*dy,w*dz),1)*1e-3       # dx: outwards
ss=sstep
# ------------------------------------------------------------------ jaw: the raw open mouth is a turn of the lower teeth; angle and axis are read off it
O=unit('mouth-open'); P0=co[grp('helper-lower-teeth')]; P1=P0+O[grp('helper-lower-teeth')]; h=(P0-P0.mean(0)).T@(P1-P1.mean(0)); U_,_,Vt=np.linalg.svd(h); R_=Vt.T@np.diag([1,1,np.sign(np.linalg.det(Vt.T@U_.T))])@U_.T; ANG=math.atan2(R_[2,1],R_[1,1]); PIV=np.linalg.solve((np.eye(3)-R_)[1:,1:],(P1.mean(0)-R_@P0.mean(0))[1:])
KO=.58; JA=ANG*KO                                                        # opening of the shape `open`
def jawturn(P,a=JA,k=1.):
    """movement of points that belong to the lower jaw (k = share)"""
    P=np.asarray(P); c,s=math.cos(a),math.sin(a); y,z_=P[:,1]-PIV[0],P[:,2]-PIV[1]; return np.stack([0*y,(c*y-s*z_)-y,(s*y+c*z_)-z_],1)*np.reshape(k,(-1,1))
# ------------------------------------------------------------------ upper or lower lip? points of the mouth line are sorted by the raw open mouth, all others follow along the mesh
def walk(v):
    """mouth line as an ordered ring: left corner -> upper lip -> right corner -> lower lip (left = +x)"""
    s_=set(v.tolist()); f=lambda q:{tuple(sorted(e)) for t in T[isl==q] for e in ((t[0],t[1]),(t[1],t[2]),(t[2],t[0])) if e[0] in s_ and e[1] in s_}; E_=f(1)&f(6); nb={}
    for a,b in E_: nb.setdefault(a,[]).append(b); nb.setdefault(b,[]).append(a)
    a=int(v[np.argmax(co[v,0])]); o=[a]; c=[max(nb[a],key=lambda q:np.interp(0,[0,1],[co[q,2],0]))][0]
    while c!=a: o.append(int(c)); k=[q for q in nb[c] if q!=o[-2]]; c=k[0]
    return np.array(o)
loop=walk(II['1_6']); kr=int(np.argmin(co[loop,0])); low=np.arange(len(loop))>kr
if co[loop[1:kr],2].mean()<co[loop[kr+1:],2].mean(): loop=np.r_[loop[:1],loop[1:][::-1]]; kr=int(np.argmin(co[loop,0])); low=np.arange(len(loop))>kr
CORN=loop[[0,kr]]; e=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import dijkstra
w=np.linalg.norm(co[e[:,0]]-co[e[:,1]],axis=1); g_=coo_matrix((w,(e[:,0],e[:,1])),shape=(len(co),)*2).tocsr()
du=dijkstra(g_,False,loop[~low],min_only=True,limit=.09); dl=dijkstra(g_,False,loop[low],min_only=True,limit=.09); LOW=dl<du; ML=np.minimum(du,dl)*1000; ML[~np.isfinite(ML)]=99.       # ML: distance from the mouth line along the skin, mm
IN=bag&~np.isin(np.arange(len(co)),loop)                                 # inside of the mouth
_s=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(len(co),)*2).tocsr(); _s.data[:]=1; _d=np.maximum(np.asarray(_s.sum(1)).ravel(),1)
def soft(d,n=4,k=.5,keep=None):
    """evens out a movement over the mesh (n rounds); keep: share 0..1 of the points that are left alone"""
    a=1. if keep is None else (1-keep)[:,None]
    for _ in range(n): d=d+k*a*((_s@d)/_d[:,None]-d)*(_d>1)[:,None]
    return d
CX=aX[loop].max(); lipx=np.sqrt(np.clip(1-(aX/(CX+1.5))**2,0,1))        # 1 in the middle, 0 at the corners
if __name__=='__main__': print('jaw angle raw',round(math.degrees(ANG),1),'used',round(math.degrees(JA),1),'axis y,z mm',(PIV*1000).round(1),'corner x',CX.round(1),'loop',len(loop),'lower',int(low.sum()))
D={}
# ------------------------------------------------------------------ eyelids
def lid(up,f,W=None,rad=None,sides='lr'):
    d=np.zeros_like(co)
    for s in sides: v,q=L.turn(s,up,W or (WU if up else WL),(lambda x,s=s:f(x,s)),rad); d[v]+=q
    return d
def rims(s): xu,au=L.rim(s,True); xl,al=L.rim(s,False); return xu,au,xl,al
UPL=.20                                                                  # share of the opening that the lower lid rises in a blink
def close(x,s): xu,au,xl,al=rims(s); a,b=np.interp(x,xu,au),np.interp(x,xl,al); return b+UPL*np.maximum(a-b,0)-a-.0003/E[s][1]
def lower(x,s,k=UPL): xu,au,xl,al=rims(s); return k*np.maximum(np.interp(x,xu,au)-np.interp(x,xl,al),0)
lift=lambda k,x:np.full(x.shape,{'out0':.0002,'out1':.0004,'out2':.0005,'out3':.0005,'out4':.0006,'out5':.0005,'out6':.0004,'out7':.0002}.get(k,0.))
for s in 'lr':
    sd=(X>0) if s=='l' else (X<0); D['blink_'+s]=lid(True,close,rad=lift,sides=s)+lid(False,lower,sides=s)+mv(G((33,-140,1557),(20,16,9))*sd,0,0,-.9)+mv(G((46,-136,1531),(18,16,8))*sd,-.2,0,.6)
r=E['l'][1]; bow=lambda x,s:np.sin(np.pi*np.clip((x-L.rim(s,True)[0].min())/np.ptp(L.rim(s,True)[0]),0,1)**.95)**.8
cheek=lambda k:mv(G((45,-134,1519),(20,20,13)),.2*k,-.55*k,1.0*k)+mv(G((53,-126,1541),(11,14,13)),-.55*k,0,.25*k)
D['squint']=lid(False,lambda x,s:bow(x,s)*.0027/r)+lid(True,lambda x,s:-bow(x,s)*.0013/r)+cheek(2.6)+mv(G((40,-142,1555),(22,18,9)),-.2,0,-1.0)
D['wide']=lid(True,lambda x,s:bow(x,s)*.0025/r)+lid(False,lambda x,s:-bow(x,s)*.0005/r)+mv(G((32,-140,1557),(24,20,12)),0,0,1.0)
# ------------------------------------------------------------------ brows
zb=np.interp(aX,[0,10.9,20,29.8,40,52.4,62],[1549.5,1551.7,1554.5,1556.1,1555.5,1552.2,1548]); q=Z-zb; bz=np.where(q>0,np.exp(-(q/19)**2),np.exp(-(q/8.0)**2)); bz*=skin*ss(-88,-112,Y)*(1-ss(56,72,aX)); inn=1-ss(12,36,aX); out=ss(30,50,aX); mid=np.clip(1-inn-out,0,1)
# the hood above the lid must not sink below the lid: lid rings follow the brow by their share only
D['brow_up']=mv(bz,0,0,5.0*inn+7.2*mid+6.4*out)+mv(bz,0,.5,0)
D['brow_down']=mv(bz,-3.6*inn-2.2*mid-.6*out,-1.5*inn-.6*mid,-5.6*inn-3.9*mid-1.3*out)+mv(G((0,-150,1549),(9,16,11)),0,-1.4,-1.5)+mv(G((8,-150,1560),(8,16,12)),-.8,-.9,0)
D['brow_sad']=mv(bz,-2.4*inn-1.0*mid,-.4*inn,6.6*inn+1.8*mid-2.6*out)
for k in ('brow_down','brow_sad'): lim=.40*aX*1e-3; D[k][:,0]=np.clip(D[k][:,0]*sX,-lim,lim)*sX          # nothing crosses the middle
# ------------------------------------------------------------------ mouth
def jaw_share(): 
    q=jawturn(co,ANG); m=np.linalg.norm(q,axis=1); return np.clip((O*q).sum(1)/np.maximum(m*m,1e-9),0,1)*head
JAW=jaw_share()
D['open']=O*KO
D['smile']=1.32*unit('mouth-corner-puller')+cheek(6.4)+lid(False,lambda x,s:bow(x,s)*.0016/r)+mv(bz,0,0,3.4*inn+2.6*mid-.6*out)+mv(G((14,-150,1553),(10,16,12)),.7,0,0)          # his brows lie in a frown at rest: a smile loosens them. the moustache hides the corners of the mouth: the smile must be read from the cheeks, the lower lids and the tips of the moustache (hairs.py)
lipk=np.exp(-(ML/3.5)**2)                                                 # the lips themselves keep their exact movement
D['frown']=soft(1.42*unit('mouth-depression'),6,.5,lipk)+mv(G((0,-143,1447),(16,14,11))*LOW,0,-.8,2.0)
D['ee']=soft(.95*unit('mouth-retraction')+1.0*unit('mouth-parling')+.35*unit('mouth-upward-retraction')+.10*O,3,.5,lipk)
q=soft(.70*unit('mouth-pursing')+.62*unit('mouth-protusion'),3,.5,lipk); q[:,1]*=.70                    # rounder and smaller than the raw shape: corners further in, less gap
D['oo']=q+mv(np.exp(-(ML/15.)**2)*aX/27.,-4.6,0,0)+mv(np.exp(-(ML/9.)**2)*lipx*LOW,0,0,2.6)+mv(np.exp(-(ML/9.)**2)*lipx*~LOW,0,0,-.9)
D['mbp']=.55*unit('mouth-compression')+mv(np.exp(-(ML/9.)**2)*lipx,0,1.7,0)+mv(np.exp(-((ML-6)/4.)**2)*lipx*~LOW,0,0,-1.6)+mv(np.exp(-((ML-6)/4.)**2)*lipx*LOW,0,0,2.0)
D['fv']=mv(np.exp(-(ML/9.)**2)*lipx*LOW,0,3.9,.4)+mv(np.exp(-((ML-7)/5.)**2)*lipx*LOW,0,.8,1.6)+mv(np.exp(-(ML/11.)**2)*lipx**2.4*~LOW,0,-.5,3.7)
if __name__=='__main__':
    A_=np.stack([D[k] for k in KEYS]); np.savez_compressed(A+'/wip/shapes.npz',D=A_.astype('f4'),jaw=JAW.astype('f4'),low=LOW,ml=ML.astype('f4'),inside=IN,loop=loop,looplow=low)
    m=lambda i,k:(D[k][i]*1000).round(1).tolist()
    for k in KEYS: print(f'{k:10s} largest {np.linalg.norm(D[k][head],axis=1).max()*1000:.1f} mm; upper lip edge {m(474,k)} lower lip edge {m(495,k)} chin {m(5162,k)} corner {m(loop[np.argmax(X[loop])],k)}')
