# lay.py PLACE [seconds] [show] : searches how a hand lies on her clothes (HIPL, BELR, HEART, LAUR, ...): nothing of hand and forearm inside the cloth, finger pads and palm just touching, wrist as straight as possible,
# checked in several poses of the clips at once -> wip/lay_<PLACE>.json (values for LAID in acts.py)
import sys,json,time; from tbase import *; import acts; from acts import *
USE=dict(HIPL=(('listen',0.),('listen',3.4),('talk',1.12),('laugh',.8),('point',1.1)),BELR=(('listen',0.),('listen',1.35),('listen',3.4)),HEART=(('talk',1.8),('talk',2.1),('talk',2.4)),LAUR=(('laugh',.55),('laugh',.85),('laugh',1.6)),UNDL=(('think',.8),('think',1.3),('think',1.8)),KEEP=(('offer',.24),('take',1.45),('take',1.7)))
NAME=sys.argv[1]; s=NAME[-1].lower() if NAME!='HEART' and NAME!='KEEP' else 'r'; PL=getattr(acts,NAME); P0={k:(v.copy() if hasattr(v,'copy') else v) for k,v in PL.items()}; P0['fing']={g:tuple(v) for g,v in PL['fing'].items()}
sk=acts.Skel.stored(A+'/wip/rig.npz'); B=load(); names=np.array(list(B.bi)); S_=load_part('skin'); C_=load_part('clothes'); q=np.load(A+'/wip/at_clothes.npz'); nm=[str(n) for n in np.load(A+'/wip/atlas.npz')['names']]; gn=np.array([nm[g] for g in q['G']]); tr_=np.array([(n.split('/')[0] in('bodice','apron','skirt') or n in('blouse/front','blouse/back')) and not n.endswith(('bow','tie','lace')) for n in gn]); Tc=C_['T'][tr_]
W=S_['W'].astype('f8'); T=S_['T']; dv=names[W.argmax(1)]; use=lambda d:np.array([n.endswith('_'+s) and n.split('_')[0] in('hand','index','middle','ring','pinky','thumb','lowerarm') for n in d]); m=use(dv); tk=T[m[T].all(1)]; v=np.concatenate([S_['V'][m],S_['V'][tk].mean(1)]); w=np.concatenate([W[m],W[tk].mean(1)]); dom=names[w.argmax(1)]; us=np.flatnonzero(w.sum(0)>1e-4); w=w[:,us]; vh=np.c_[v,np.ones(len(v))]
tips={g:np.array([d.startswith(g+'_03') for d in dom]) for g in FING}; mids={g:np.array([d.startswith(g+'_02') for d in dom]) for g in FING}; th=np.array([d.startswith('thumb') for d in dom]); t3=np.array([d.startswith('thumb_03') for d in dom]); pal=dom=='hand_'+s; arm=np.array([d.startswith('lowerarm') for d in dom])
def lay(V,W,M): t=np.einsum('ij,jkl->ikl',W,M); return np.einsum('ikl,il->ik',t[:,:3,:3],V)+t[:,:3,3]
CL=[]
for c,t in USE[NAME]:
    M=np.asarray(acts.mats(sk,acts.CLIPS[c][1](sk,t))); at=lambda n:(M[B.bi[n]]@np.r_[B.head[n],1.])[:3]; a0,a1=at('pelvis'),at('neck_01'); CL.append((c,t,BVH(lay(C_['V'],C_['W'].astype('f8'),M),Tc),a0,nrm(a1-a0)))
L=.16
def height(b,a0,ax,p):
    """how far a point lies outside of the clothes (minus: inside), measured away from the axis of the body"""
    o=p-a0; o=nrm(o-(o@ax)[:,None]*ax); h,f=b.ray(p+o*L,-o,L+.10); return np.where(f>=0,h,L+.10)-L
#      dP right/along/off (mm)   turn f n s        c1  step   c2 step   c3    spread fan   thumb                pole (2)
X0=np.zeros(22); SC=np.array([8,8,8, 6,6,6, 8,3, 8,3, 6, 2,.15, 8,8,8,8, 12,12, 0,0,0.]); LIM=np.array([40,40,45, 28,28,28, 45,14, 40,14, 30, 7,.5, 34,34,34,40, 45,45, 1,1,1.])
def make(x):
    f,n=P0['f'],P0['n']; n=nrm(n-(n@f)*f); r=np.cross(f,n); R=rot(f,x[3])@rot(n,x[4])@rot(r,x[5]); f2,n2=R@f,R@n; po=P0['pole']; pr=nrm(np.cross(po,[0,0,1.])); pn=nrm(np.cross(pr,po)); po=rot(pn,x[17])@rot(pr,x[18])@po; k=lambda a,l:float(np.clip(a,l,95)); tc=lambda t:tuple(np.clip(t,(-26,-4,-2,-30),(36,36,42,52)))
    return dict(P0,P=P0['P']+(r*x[0]+f*x[1]-n*x[2])*.001,f=f2,n=n2,pole=po,fing={g:(k(P0['fing'][g][0]+x[6]+(j-1.5)*x[7],-6),k(P0['fing'][g][1]+x[8]+(j-1.5)*x[9],3),k(P0['fing'][g][2]+x[10],2)) for j,g in enumerate(FING)},sp=P0['sp']+x[11],fan=float(np.clip(P0['fan']+x[12],0,.9)),th=tc(np.array(tuple(P0['th'])+(0,)*(4-len(P0['th'])))+x[13:17]))
def cost(x,full=False):
    e=np.maximum(0,abs(x)/LIM-1); pen=60*(e**2).sum(); x=np.clip(x,-LIM,LIM); PL.update(make(x)); S=pen; info=[]
    for c,t,b,a0,ax in CL:
        p=acts.CLIPS[c][1](sk,t); M=np.asarray(acts.mats(sk,p))[us]; y=np.einsum('ij,jkl,il->ik',w,M[:,:3,:],vh); d=height(b,a0,ax,y); i=p.info[s]
        a=(np.minimum(np.maximum(0,.0008-d),.03)**2).sum()*6e4; g=sum((np.maximum(0,d[tips[f]].min()-.0015)*1000)**2*.10+(np.maximum(0,d[mids[f]].min()-.004)*1000)**2*.03 for f in FING); u=(np.maximum(0,d[pal].min()-.003)*1000)**2*.05+(np.maximum(0,d[t3].min()-.002)*1000)**2*.05
        wr=(max(0,i[2]-26)/14)**2+(max(0,abs(i[1])-50)/22)**2+(0 if i[0] else 40); S+=(a+g+u+wr)/len(CL)
        if full: info.append((c,t,dict(inside=int((d<-.001).sum()),deepest=round(float(-d.min()*1000),1),where=str(dom[d.argmin()]),arm=round(float(-d[arm].min()*1000),1),tips=[round(float(d[tips[f]].min()*1000),1) for f in FING],palm=round(float(d[pal].min()*1000),1),thumb=round(float(d[t3].min()*1000),1),wrist=i)))
    r=x/np.maximum(SC,1e-9)*(SC>0); S+=.05*(r**2).sum(); return (S,info) if full else S
def put(j): return dict(P=np.round(j['P'],4).tolist(),f=np.round(j['f'],3).tolist(),n=np.round(j['n'],3).tolist(),pole=np.round(j['pole'],3).tolist(),fing={g:np.round(v,1).tolist() for g,v in j['fing'].items()},sp=round(float(j['sp']),1),fan=round(float(j['fan']),2),th=np.round(j['th'],1).tolist())
if __name__=='__main__':
    t0=time.time(); lim=float(sys.argv[2]) if len(sys.argv)>2 else 70; rng=np.random.default_rng(3); c0,i0=cost(X0,True); t1=time.time(); print(NAME,s,'points',len(v),'before:',round(float(c0),1)); [print('   ',i) for i in i0]; cost(X0); print('one look',round(time.time()-t1,3),'s')
    a=SC>0; N=int(a.sum()); m_=np.zeros(N); sg=.8; C=np.eye(N); la=14; mu=7; wt=np.log(mu+.5)-np.log(np.arange(1,mu+1)); wt/=wt.sum(); me=1/(wt**2).sum(); cc,cs=(4+me/N)/(N+4+2*me/N),(me+2)/(N+me+5); c1=2/((N+1.3)**2+me); cm=min(1-c1,2*(me-2+1/me)/((N+2)**2+me)); da=1+2*max(0,math.sqrt((me-1)/(N+1))-1)+cs; pc,ps=np.zeros(N),np.zeros(N); chi=math.sqrt(N)*(1-1/(4*N)+1/(21*N*N)); best=(c0,X0.copy()); g=0; full=lambda y:(lambda x:(x.__setitem__(a,y*SC[a]),x)[1])(np.zeros(22))
    while time.time()-t0<lim:          # evolution with a learnt covariance
        g+=1; D,Q=np.linalg.eigh((C+C.T)/2); D=np.sqrt(np.maximum(D,1e-12)); z=rng.normal(size=(la,N)); y=z*D@Q.T; X=m_+sg*y; f=np.array([cost(full(q)) for q in X]); o=np.argsort(f)[:mu]
        if f[o[0]]<best[0]: best=(f[o[0]],full(X[o[0]]))
        yw=wt@y[o]; m_=m_+sg*yw; ps=(1-cs)*ps+math.sqrt(cs*(2-cs)*me)*(Q@((Q.T@yw)/D)); h=np.linalg.norm(ps)/math.sqrt(1-(1-cs)**(2*g))/chi<1.4+2/(N+1); pc=(1-cc)*pc+h*math.sqrt(cc*(2-cc)*me)*yw; C=(1-c1-cm)*C+c1*np.outer(pc,pc)+cm*(y[o].T*wt)@y[o]; sg*=math.exp((cs/da)*(np.linalg.norm(ps)/chi-1))
    x=np.clip(best[1],-LIM,LIM); f,i=cost(x,True); print('rounds',g,'after:',round(float(f),2),'step',round(sg,3)); [print('   ',q) for q in i]; print('change',np.round(x[:19],1).tolist()); json.dump(put(make(x)),open(A+f'/wip/lay_{NAME}.json','w'))
