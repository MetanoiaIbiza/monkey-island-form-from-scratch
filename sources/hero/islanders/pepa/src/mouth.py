# mouth.py [lo] : inside of the mouth -> wip/part_teeth.npz (dark cavity that follows the lips, upper and lower teeth as real arches, gums, tongue) with the 14 face shapes, and its picture tex/mouth.png (256 x 256)
from face import *; import shapes; from PIL import Image; from scipy.ndimage import gaussian_filter
LO='lo' in sys.argv; F_=Face(); B=F_.B; z=np.load(A+'/wip/base.npz'); co=z['co']; n0=len(co); ds=np.load(A+'/wip/shapes.npz'); D_=ds['D'].astype('f8'); NM=list(ds['names']); iO=NM.index('open'); isl=np.load(A+'/wip/islands.npz')['isl']; TA=body_tris(z)[0]; V,N,U,T,D=[],[],[],[],[]; n=0
def add(v,nn,u,t,d): 
    global n; V.append(v); N.append(nrm(nn)); U.append(np.asarray(u,float)); T.append(np.asarray(t)+n); D.append(d); n+=len(v)
R=dict(up=(0,0,256,72),lo=(0,74,256,138),to=(0,140,150,254),cav=(154,140,254,254))      # places in the picture (px, y down)
uv=lambda k,u,v:np.stack([(R[k][0]+1.5+np.asarray(u,float)*(R[k][2]-R[k][0]-3))/256,1-(R[k][3]-1.5-np.asarray(v,float)*(R[k][3]-R[k][1]-3))/256],-1)
# jaw: affine move of the lower teeth in the unit "mouth-open", used for our own lower teeth
g=B.group('helper-lower-teeth'); q=np.c_[co[g],np.ones(len(g))]; JA=np.linalg.lstsq(q,D_[iO][g],rcond=None)[0]; jaw=lambda p:np.c_[p,np.ones(len(p))]@JA; Z=lambda m:np.zeros((14,m,3))
# ------------------------------- teeth
from scipy.interpolate import PchipInterpolator as PI
pts=np.array([(0,-147.4),(8,-146.4),(15.5,-142.2),(21.5,-136.6),(25.6,-131),(28.6,-124.5),(30.6,-117),(31.6,-108),(32,-99)]); sl=np.r_[0,np.cumsum(np.hypot(*np.diff(pts,axis=0).T))]; CX,CY=PI(sl,pts[:,0]),PI(sl,pts[:,1])
yl=np.array([co[TA[isl==1]]]); zm=lambda x:1428.2+4.6*(np.abs(x)/27.)**2       # height of the biting edge, rises to the sides like the smile
OJ=.30       # share of the jaw in the shape oo (shapes.py uses the same)
def arch(up):
    wd=[8.6,6.7,7.7,7.0,6.8,9.4] if up else [5.4,5.9,6.8,7.0,7.0,9.8]; h=[10.2,8.8,10.,8.4,7.8,7.2] if up else [8.8,9.0,10.0,8.6,8.0,7.4]; e=[0.,.55,-.05,.7,.9,1.0] if up else [0.,.1,-.35,.3,.7,.9]; sg=1 if up else -1; back=0 if up else 2.9; tot=sum(wd); P=[];Nn=[];Uu=[];Tt=[]; j=0; cols=[0,.5,1] if not LO else [0,1]
    for s in (1,-1):
        a=.0
        for i in range(len(wd)):
            if LO and i==5: break
            r=np.random.default_rng(10*i+s+5+up); ez=e[i]+r.normal(0,.12); rows=[(h[i]+5.5,-.8,0),(h[i],0,.02),(h[i]*.48,.55,.0),(.0,.05,.0),(.35,-2.1,0),(h[i]*.5,-4.6,0)] if not LO else [(h[i]+5,-.5,0),(h[i],0,0),(.0,.2,0),(.4,-2.4,0)]
            for ri,(hz,out,_) in enumerate(rows):
                for c in cols:
                    l=a+wd[i]*(.012+.976*c); m=c==.5; x,y=float(CX(l)),float(CY(l)); t=np.array([float(CX(l+.1)-CX(l-.1)),float(CY(l+.1)-CY(l-.1))]); t/=np.hypot(*t); nn=np.array([t[1],-t[0]]); o=out-(0 if (m or LO) else .55)*(ri in (1,2,3))+r.normal(0,.06); hh=hz+(.9 if m and ri==1 else 0)+(.30 if (not m) and ri==3 and i<3 else 0)-(.5 if i==2 and m and ri==3 else 0); xx=x+nn[0]*o; yy=y+back+nn[1]*o; zz=zm(x)-(2.4 if up else .3)+sg*(hh+ez); P.append((s*xx,yy,zz)); fn=np.array([s*nn[0],nn[1],(0,.05*sg,0,-.25*sg,-1.*sg,0)[ri] if not LO else (0,0,-.2*sg,-1.*sg)[ri]]); side=np.array([s*t[0],t[1],0]); Nn.append(nrm(fn*(1 if ri<4 or LO else np.array([-1,-1,1]))+side*(c-.5)*.9)); Uu.append((.5+s*l/tot*.49,(1.,.80,.42,.05,.0,.3)[ri] if not LO else (1.,.80,.05,.0)[ri]))
            k=len(cols); 
            for ri in range(len(rows)-1):
                for c in range(k-1): q0=j+ri*k+c; Tt+=[(q0,q0+1,q0+k+1),(q0,q0+k+1,q0+k)]
            j+=k*len(rows); a+=wd[i]
    P=np.array(P)/1000; Nn=np.array(Nn); Tt=np.array(Tt); fl=(np.cross(P[Tt[:,1]]-P[Tt[:,0]],P[Tt[:,2]]-P[Tt[:,0]])*Nn[Tt].sum(1)).sum(1)<0; Tt[fl]=Tt[fl][:,::-1]; d=Z(len(P))
    if not up: d[iO]=jaw(P); d[NM.index('oo')]=jaw(P)*OJ; d[NM.index('fv')]=jaw(P)*.10
    Uu=np.array(Uu); add(P,Nn,uv('up' if up else 'lo',Uu[:,0],Uu[:,1]),Tt,d)
arch(True); arch(False)
# ------------------------------- tongue from the body model
g=B.group('helper-tongue'); s=np.zeros(n0,bool); s[g]=1; Q=z['Q'][s[z['Q']].all(1)]; Tt=np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]); Tt=Tt[(Tt[:,0]!=Tt[:,1])&(Tt[:,1]!=Tt[:,2])&(Tt[:,0]!=Tt[:,2])]; vn=vnorm(co,Tt,False)
i=np.unique(Tt); mp=np.full(n0,-1); mp[i]=np.arange(len(i)); v=co[i]; a=(v[:,0]+.0235)/.047; b=(v[:,1]-v[:,1].min())/np.ptp(v[:,1]); rt=reduce(v,np.stack([a,b],1),vn[i],mp[Tt],60 if LO else 150,err=.3)
rt,v,nn,a,b=compact(rt,v,vn[i],a,b); w=np.interp(v[:,1],[-.139,-.110,-.085,-.068],[1.0,.92,.70,.35])[:,None]; ym=v[:,1]*1000; top=np.interp(ym,[-138,-132,-124,-116,-108,-100,-88,-76],[1430.8,1434,1435.5,1437.2,1438.4,1439.6,1437.5,1431]); want=np.interp(ym,[-138,-130,-118,-104,-90,-72],[1421.8,1424.0,1425.8,1427.0,1426.6,1422.5]); v=np.c_[v[:,0]*np.interp(ym,[-138,-120,-90],[.86,.98,.92]),v[:,1]+.0026,v[:,2]+(want-top)/1000]; d=Z(len(v)); d[iO]=jaw(v)*w; d[NM.index('oo')]=jaw(v)*w*OJ; d[NM.index('ee')]=np.array([0,0,.001])*w; add(v,nn,uv('to',a,1-b),rt,d)
# ------------------------------- cavity: the inner skin of the mouth, seen from the front only
Tc=TA[isl==6]; vn=vnorm(co,Tc,False); loop=np.load(A+'/wip/loops.npz')['1_6'] if os.path.exists(A+'/wip/loops.npz') else np.intersect1d(np.unique(Tc),np.unique(TA[isl==1])); fn=nrm(np.cross(co[Tc[:,1]]-co[Tc[:,0]],co[Tc[:,2]]-co[Tc[:,0]])); from scipy.spatial import cKDTree; dl=cKDTree(co[loop]).query(co)[0]; far=dl[Tc].min(1); Tc=Tc[~((fn[:,1]>.45)&(far>.030))]
i=np.unique(Tc); mp=np.full(n0,-1); mp[i]=np.arange(len(i)); v=co[i]; dep=dl[i]; a=(v[:,0]+.034)/.068; b=1-np.clip(dep/.024,0,1); lock=np.isin(i,loop); rt=reduce(v,np.stack([a,b],1),vn[i],mp[Tc],140 if LO else 300,lock,wn=.25,wu=.35,err=.5); u_=np.unique(rt); rt2,v,nn,a,b,src=compact(rt,v,vn[i],a,b,i); add(v,nn,uv('cav',a,b),rt2,D_[:,src])
# ------------------------------- write
V,N,U,T=map(np.concatenate,(V,N,U,T)); D=np.concatenate(D,1); W=np.zeros((len(V),len(B.bones))); W[:,B.bi['head']]=1; nm='teeth'+('_lo' if LO else ''); save_part(nm,V,T,U[T],N[T],W,material='pepa_teeth',tex='mouth.png',atex='mouth_ao.png',rough=.3); q=dict(np.load(A+f'/wip/part_{nm}.npz')); q['D']=D.astype('f4'); np.savez_compressed(A+f'/wip/part_{nm}.npz',**q)
if not LO:
    im=np.zeros((256,256,3),'f4')+np.array([34,12,12]); ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,'f4')-a)/(b-a),0,1)); rng=np.random.default_rng(3)
    for k,wd in (('up',[8.6,6.7,7.7,7.0,6.8,9.4]),('lo',[5.4,5.9,6.8,7.0,7.0,9.8])):
        x0,y0,x1,y1=R[k]; h,w=y1-y0,x1-x0; u=(np.arange(w)+.5)/w; v_=1-(np.arange(h)+.5)/h; u,v_=np.meshgrid(u,v_); tot=sum(wd); l=np.abs(u-.5)/.49*tot; e=np.r_[0,np.cumsum(wd)]; near=np.min(np.abs(l[...,None]-e),-1); ti=np.clip(np.searchsorted(e,l,'right')-1,0,5); tone=1+rng.normal(0,.022,12)[ti+6*(u>.5)]
        en=np.array([224,198,160.])*(1-.0*v_[...,None])*tone[...,None]; en=en*(1-ss(.35,.8,v_)[...,None]*np.array([.10,.17,.27])); en=en*(1-(1-ss(0,.62,near))[...,None]*np.array([.24,.33,.40])); en=en+(1-ss(.0,.14,v_))[...,None]*np.array([-14,-8,2]); gl=.80-.07*np.clip(1-near/2.6,0,1)**1.5*-1*-1-.0; gl=.80-.10*np.clip(1-near/2.4,0,1)**2; gu=np.array([178,90,72.])*(1-.18*ss(.88,1,v_)[...,None]); t=ss(gl-.012,gl+.02,v_)[...,None]; c=(en*(1-t)+gu*t)*(.95 if k=='up' else .78); ao=(1-.62*ss(12,40,l))*(1-.34*ss(.45,1.,v_)); im[y0:y1,x0:x1]=c*ao[...,None]
    x0,y0,x1,y1=R['to']; h,w=y1-y0,x1-x0; u,v_=np.meshgrid((np.arange(w)+.5)/w,1-(np.arange(h)+.5)/h); t=gaussian_filter(rng.normal(size=(h,w)),1.2); t/=t.std(); c=np.array([188,86,68.])*(1+.05*t[...,None]); c*=(1-.30*np.exp(-((u-.5)/.035)**2)*ss(.95,.7,v_))[...,None]; c*=(.16+.84*ss(.42,1.0,v_))[...,None]; im[y0:y1,x0:x1]=c
    x0,y0,x1,y1=R['cav']; h,w=y1-y0,x1-x0; u,v_=np.meshgrid((np.arange(w)+.5)/w,1-(np.arange(h)+.5)/h); k=np.array([0,.35,.62,.86,1.]); C=np.array([[58,18,14],[74,24,19],[100,37,30],[132,54,42],[158,74,56.]]); im[y0:y1,x0:x1]=np.stack([np.interp(v_,k,C[:,i]) for i in range(3)],-1)
    Image.fromarray(np.clip(im+.5,0,255).astype('u1')).save(A+'/tex/mouth.png')
    # how much of the sky reaches the inside of the mouth (only the light from all sides is weakened by it, not the sun): without it teeth and tongue turn blue in the shade
    oc=np.zeros((256,256),'f4')+.06
    for k,f_,b_ in (('up',.74,.16),('lo',.70,.14)): x0,y0,x1,y1=R[k]; u=(np.arange(x1-x0)+.5)/(x1-x0); l=np.abs(u-.5)/.49*(46.2 if k=='up' else 41.8); v_=1-(np.arange(y1-y0)+.5)/(y1-y0); oc[y0:y1,x0:x1]=(f_+(b_-f_)*ss(9,34,l))[None]*(1-.45*ss(.55,1.,v_))[:,None]
    x0,y0,x1,y1=R['to']; v_=1-(np.arange(y1-y0)+.5)/(y1-y0); oc[y0:y1,x0:x1]=np.interp(v_,[0,.4,.75,1],[.08,.16,.46,.62])[:,None]
    x0,y0,x1,y1=R['cav']; v_=1-(np.arange(y1-y0)+.5)/(y1-y0); oc[y0:y1,x0:x1]=np.interp(v_,[0,.35,.62,.86,1.],[.15,.19,.28,.50,.80])[:,None]
    Image.fromarray(np.clip(oc*255+.5,0,255).astype('u1')).resize((64,64),Image.BOX).convert('RGB').save(A+'/tex/mouth_ao.png')
# how close do the teeth come to lips and cheeks?
b1=BVH(co,TA[(isl==1)|(isl==6)]); k=np.arange(len(V))<(n-len(v)); print({nm_:round(float((BVH(co+D_[j],TA[(isl==1)|(isl==6)]).signed((V+D[j])[k])[0]).min()*1000),1) for j,nm_ in enumerate(NM) if j>6})
