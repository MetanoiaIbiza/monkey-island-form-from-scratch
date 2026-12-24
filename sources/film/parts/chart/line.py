# the fresh line: own pictures, 14 px per mm: field (mm to the edge of the stroke, wandering with the fibres), arrival (0..1 along the line), ink (density with the streaks of the quill)
LR=14.; bx0,bx1,by0,by1=-.050,.034,-.216,.238; lw_,lh_=int((bx1-bx0)*1000*LR),int((by1-by0)*1000*LR); L_=resample(LINE,.0002); s_=np.r_[0,np.cumsum(np.hypot(*np.diff(L_,axis=0).T))]; u=s_/s_[-1]; n=len(L_)
L_=L_+np.stack([wob(n,28,3),wob(n,28,4)],1)*.00007+np.stack([wob(n,120,5),wob(n,120,6)],1)*.00025; t=np.gradient(ni.gaussian_filter1d(L_,20,axis=0),axis=0); th=np.arctan2(t[:,1],t[:,0])
RE=(0.,.352,.668); ld=np.zeros(n); off=np.zeros(n); blot=np.zeros(n)                                                       # the quill is dipped three times: full of ink, then drier and drier
for k,a_ in enumerate(RE):
    e_=(RE+(1.,))[k+1]; m=(u>=a_)&(u<=e_); v=(u[m]-a_)/(e_-a_); ld[m]=np.clip(1.12-(1.0 if k<2 else .62)*v**1.25,.0,1)
    if k: off+=np.where(u>=a_,(.24 if k==1 else -.27)*np.exp(-(u-a_)*s_[-1]*1000/9.),0); blot+=np.exp(-((u-a_)*s_[-1]*1000/np.where(u>a_,2.6,.55))**2)
ld=np.maximum(ld,np.exp(-((1-u)/.008)**2)); ld=ni.gaussian_filter1d(ld,2.5); L_=L_+np.stack([-np.gradient(L_[:,1]),np.gradient(L_[:,0])],1)/.0002*(ni.gaussian_filter1d(off,1.5)/1000)[:,None]
wd=(1.10+1.0*u)*(.80+.27*ld)*(1+.42*blot)*(.86+.34*np.abs(np.sin(th-.7)))*(1+.13*wob(n,120,7)+.07*wob(n,45,8)+.02*wob(n,8,12)); wd*=1+.75*np.exp(-(u/.0085)**2); wd*=1+.35*np.exp(-((1-u)/.012)**2)+.95*np.exp(-((1-u)/.0036)**4)                       # wider towards the far end, a pool where the pen is set down and lifted
pp=np.stack([(L_[:,0]-bx0)*1000*LR,(by1-L_[:,1])*1000*LR],1); sd1=np.zeros((lh_,lw_),np.uint8); nn=np.stack([-t[:,1],t[:,0]],1); nn/=np.hypot(*nn.T)[:,None]; nn[:,1]*=-1; al=1+.13*wob(n,34,13)+.05*wob(n,10,15); ar=1+.13*wob(n,34,14)+.05*wob(n,10,16); l=pp+nn*(wd*al*LR/2)[:,None]; r_=pp-nn*(wd*ar*LR/2)[:,None]
for i in range(n-1): cv2.fillConvexPoly(sd1,np.round(np.stack([l[i],l[i+1],r_[i+1],r_[i]])*16).astype(np.int32),255,shift=4)
for i in(0,1,2,n-1,n-2): cv2.circle(sd1,tuple(int(v) for v in np.round(pp[i])),int(wd[i]*LR/2),255,-1)
drops=[]; gd=np.random.default_rng(5)
for uu,off,rr in((.012,3.2,.34),(.021,-4.4,.20),(.026,-2.6,.16),(.335,3.4,.24),(.345,4.6,.15),(.62,-3.1,.20),(.988,2.9,.30),(.994,4.4,.17),(.975,-3.3,.20)):
    i=int(np.searchsorted(u,uu)); c=pp[min(i,n-1)]+nn[min(i,n-1)]*off*LR; drops.append((c,rr*LR,uu)); cv2.ellipse(sd1,(int(c[0]*16),int(c[1]*16)),(int(rr*LR*16),int(rr*LR*13)),float(gd.uniform(0,180)),0,360,255,-1,shift=4)
from scipy.spatial import cKDTree
hr=np.zeros((lh_,lw_),np.uint8); gh=np.random.default_rng(31)                                                                    # hairs: ink runs out along single fibres
for i in range(1150):
    k=int(gh.integers(4,n-4)); sg_=gh.choice((-1,1)); ln=min(.22+gh.exponential(.38),1.7)*LR; a_=math.atan2(*(nn[k]*sg_)[::-1])+gh.normal(0,.75); b_=gh.normal(0,.8); q0=pp[k]+nn[k]*sg_*wd[k]*LR*.46; q_=[q0]; m_=9; wh=gh.uniform(.8,1.9)
    for j in range(m_): q_.append(q_[-1]+np.array([math.cos(a_+b_*j/m_),math.sin(a_+b_*j/m_)])*ln/m_)
    q_=np.round(np.array(q_)*16).astype(np.int32); v0=gh.uniform(150,255)*(.55+.45*ld[k])
    for j in range(m_-1,-1,-1): tmp=int(v0*(1-.82*j/m_)); cv2.line(hr,tuple(int(v) for v in q_[j]),tuple(int(v) for v in q_[j+1]),tmp,2 if j<m_*.45 and wh>1.25 else 1,cv2.LINE_AA,4)
near=cv2.dilate(np.maximum(sd1,(hr>0)*np.uint8(255)),np.ones((17,17),np.uint8))>0; jy,jx=np.nonzero(near); dq,ii=cKDTree(pp).query(np.stack([jx,jy],1)); tm=np.zeros((lh_,lw_),np.float32); hwd=wd[ii]/2*LR; tm[jy,jx]=u[ii]+(hwd-np.sqrt(np.clip(hwd**2-np.minimum(dq,hwd)**2,0,None)))/LR/1000/s_[-1]          # round front
for c,r_d,uu in drops: a0,b0=int(c[1])-20,int(c[0])-20; tm[max(a0,0):a0+40,max(b0,0):b0+40]=np.where(np.hypot(*np.meshgrid(np.arange(max(b0,0),b0+40)[:lw_-max(b0,0)]-c[0],np.arange(max(a0,0),a0+40)[:lh_-max(a0,0)]-c[1]))<r_d+6,uu+.006,tm[max(a0,0):a0+40,max(b0,0):b0+40])
inside=ni.distance_transform_edt(sd1>0); outside=ni.distance_transform_edt(sd1==0); sdm=(inside-outside)/LR; nk=dict(w=lw_,h=lh_,r=LR); Fl=fibres(15,1.2,**nk); fl=np.clip(sdm+.050*Fl+.045*noise(.8,91,**nk)+.03*noise(.3,92,**nk),-1.2,1.2)
fl=np.maximum(fl,np.where(hr>12,-.165+.165*hr.astype(np.float32)/255,-1.2)); LD=np.ones((lh_,lw_),np.float32); LD[jy,jx]=ld[ii]
side=np.zeros((lh_,lw_),np.float32); sg=((np.stack([jx,jy],1)-pp[ii])*nn[ii]).sum(1)/hwd; side[jy,jx]=np.clip(sg,-1.4,1.4); sl=np.zeros((lh_,lw_),np.float32); sl[jy,jx]=s_[ii]*1000                    # across -1..1, along in mm
g=np.random.default_rng(77); ns_=64; na_=int(s_[-1]*1000/2.2)+4; str_=cv2.resize(g.standard_normal((na_,ns_)).astype(np.float32),(ns_*4,na_*8),interpolation=cv2.INTER_CUBIC); sv=cv2.remap(str_,((side+1.4)/2.8*(ns_*4-1)).astype(np.float32),np.clip(sl/2.2*8,0,na_*8-1).astype(np.float32),cv2.INTER_LINEAR)
dn=(.71+.18*LD)+(.10+.20*(1-LD))*sv*(.4+.6*np.clip(np.interp(sl,np.arange(0,450,9),g.uniform(0,1.4,50)),0,1.4)).astype(np.float32)+.20*np.exp(-((np.abs(side)-.86)/.16)**2)+.05*Fl+.06*noise(2.5,93,**nk)-(.05+.30*(1-LD))*np.exp(-(side/.38)**2)*np.clip(.55+noise(11,94,**nk),0,1.4); dn=np.clip(dn,.15,1.15)
cv2.imwrite(OUT+'/line_f.png',np.round((fl+1.2)/2.4*65535).astype(np.uint16)); cv2.imwrite(OUT+'/line_t.png',np.round(np.clip(np.where(near,tm,0),0,1)*65535).astype(np.uint16)); cv2.imwrite(OUT+'/line_d.png',np.round(dn/1.15*255).astype(np.uint8)); np.savez(OUT+'/line.npz',box=(bx0,bx1,by0,by1),L=L_,u=u,len=s_[-1],wd=wd,fold=(FX,FY)); log('fresh line, length mm',round(s_[-1]*1000),'done')
