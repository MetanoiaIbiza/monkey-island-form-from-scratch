# the neighbours: a sea stack on the left, the long low Es Vedranell on the right -> work/small.npz, run before sculpt.py.  ../fit/venv/bin/python -I parts/rock/small.py [voxel, 1]
import sys; sys.path.insert(0,'/tmp/vedra/film/parts/rock'); from sculpt import *
def isle(k,az,dist,sx,sz,sy,seed,h,arms=True,bend=0.):
    I=G[k]; gx_,gh_=ridge(I); gx_=gx_*sx; gh_=gh_*sz; top=gh_.max(); w=gx_[-1]-gx_[0]; dp=sy; cc=max(.5,w/330); x0,y0=gx_[0]-20,-dp*1.6-14; nx,ny=int((w+40)/cc),int((dp*3.0+34)/cc); X,Y=np.meshgrid(x0+cc*np.arange(nx),y0+cc*np.arange(ny)); q=min(1,top/110)
    y_c=lambda u:bend*np.sin(u/w*5+seed)*dp*.3; zk=np.array([-30,0,.25,.5,.8,1.6])*np.array([1,1]+[top]*4); sl=np.array([.8,.9,1.2,1.9,2.6])*top/dp*1.15; FKs=np.r_[0,np.cumsum(np.diff(zk)/sl)]; F1=lambda z:np.interp(z,zk,FKs); Z1=lambda p:np.interp(p,FKs,zk)
    u=np.linspace(gx_[0],gx_[-1],160); line=np.stack([u,y_c(u),F1(np.interp(u,gx_,gh_)),*(np.ones((2,160))),np.full(160,1e3)],1); R=[line]; r=np.random.default_rng(seed)
    for a in np.linspace(.12,.88,max(3,int(w/26))):
        uu=gx_[0]+w*(a+r.uniform(-.04,.04)); zt=np.interp(uu,gx_,gh_); t=np.linspace(0,1,14); l=dp*(zt/top)**.6*r.uniform(1.0,1.45); R.append(np.stack([uu+t*l*r.uniform(-.5,.5)+3*np.sin(t*5+a*9),y_c(uu)-t*l,F1(np.maximum(zt*(1-t)*(1+.35*noise(t*4,a*30.,0,2,seed))-1,0)),np.ones(14),np.ones(14),np.full(14,1e3)],1))
    s=top/6; wx=X+s*noise(X/(s*4),Y/(s*4),1,3,seed); wy=Y+s*noise(X/(s*4),Y/(s*4),5,3,seed+1); H,_=ridges(np.zeros((ny,nx),np.float32),R,wx,wy); H=Z1(H+0*X); far=sstep(0,top*.12,np.abs(Y-y_c(X))); H=H+far*top*.13*noise(X/(top*.5),Y/(top*.5),0,4,seed+2)*sstep(0,top*.2,H); K=np.clip(.5+noise(X/top,Y/top,0,3,seed+3),.1,1); H,_=rain(H,K,cc,nx*ny//4,60,.1,3.,.35,.3,.02,2,seed)
    hc=top*(.16+.22*noise(X/(top*.7),Y/(top*.7),3,3,seed+5)); H=np.where(H<hc,hc+(H-hc)*2.6,H); gy,gx2=np.gradient(H,cc); g=np.hypot(gx2,gy); Nn=1/np.sqrt(1+smooth(g,1.)**2); St=sstep(.5,1.2,smooth(g,1.5)); Pn=Par(a=.33,b=.10,thick=30.,fault=20.,k=(.52 if k==2 else .62),s=30+seed,amp=1.,cave=(C.c_float*6)(),notch=1.0)
    V,Q=nets(H,Nn,St,sstep(top*.02,top*.2,np.abs(Y-y_c(X))),x0,y0,cc,((x0+4,y0+4,-3),(x0+w+36,dp*.9,top*1.12+4)),h,Pn); V,Q=clean(V,Q); W=world(V[:,:3],math.radians(az),dist); return dict(V=V,Q=Q,W=W,N=normals(W,tri(Q)),H=H)
def small(h=1.):
    out={}
    for n,a in dict(stack=(2,-11.3,1290.,2.0,2.75,17.,21,h*.6),nell=(1,21.6,1560.,1.24,1.04,52.,8,h*.9,True,1.)).items(): T=time.time(); d=isle(*a); print(n,len(d['V']),round(time.time()-T,1),'az',[round(float(v),2) for v in (azel(d['W'])[0].min(),azel(d['W'])[0].max(),d['W'][:,2].max(),azel(d['W'])[1].max())]); out.update({n+'_'+k:v for k,v in d.items()})
    np.savez(ME+'work/small.npz',**out)
if __name__=='__main__': small(float(sys.argv[1]) if len(sys.argv)>1 else 1.)
