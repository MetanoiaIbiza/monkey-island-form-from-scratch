# restface.py : corrections of the resting face on the base mesh: eyeballs a little lower, upper lids a little higher (iris free), lid edges laid on the eyeball. wip/base0.npz -> wip/base.npz
from lids import *
z=dict(np.load(A+'/wip/base0.npz')); co=z['co'].copy(); n=list(z['gnames']); g=lambda k:z['gid'][z['gptr'][n.index(k)]:z['gptr'][n.index(k)+1]]
for s in 'lr': co[g(f'helper-{s}-eye'),2]-=.0012
z['co']=co; L=Lids(z,co)
for s in 'lr':
    c,r,_=L.E[s]; xu,au=L.rim(s,True); x0,x1=xu.min(),xu.max(); t=lambda x:np.clip((x-x0)/(x1-x0),0,1); bow=lambda x:np.sin(np.pi*t(x)**.9)**.75
    v,d=L.turn(s,True,WU,lambda x:bow(x)*.0012/r); co[v]+=d
    # the edges lie on the ball: ring 0 inside, ring 1 just at the surface, then the thickness of the lid
    want={'in1':.0002,'out0':-.0011,'out1':.0001,'out2':.0008,'out3':.0014}; vmax={'out4':.0012,'out5':.0014}
    for k,w in want.items():
        i=L.R[s][k]; q=co[i]-c; h=np.linalg.norm(q,axis=1,keepdims=True); co[i]=c+q/h*(r+w)
    for k,w in vmax.items():
        i=L.R[s][k]; q=co[i]-c; h=np.linalg.norm(q,axis=1,keepdims=True); co[i]=c+q/h*np.maximum(h,r+w)
    L.co=co; xu,au=L.rim(s,True); xl,al=L.rim(s,False); print(s,'centre mm',(c*1000).round(2),'r',round(r*1000,2),'upper edge above pupil mm',round((np.interp(abs(c[0]),xu,np.sin(au)))*r*1000,2),'lower',round((np.interp(abs(c[0]),xl,np.sin(al)))*r*1000,2),'corners x',x0.round(4),x1.round(4))
z['co']=co; np.savez(A+'/wip/base.npz',**z); print('moved points',int((np.abs(co-np.load(A+'/wip/base0.npz')['co']).max(1)>1e-6).sum()))

# ---------------- lips: the mouth line closes at rest (the raw mesh has a gap of 1 to 3 mm there)
import shapes as H; from scipy.sparse.csgraph import dijkstra
co=z['co'].copy(); lp=H.loop; kr=int(np.argmin(co[lp,0])); up=lp[:kr+1]; lo=np.r_[lp[kr:],lp[:1]][::-1]
def par(v): q=co[v]; a=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; m=np.interp(0,-q[:,0],a); return np.where(a<m,.5*a/m,.5+.5*(a-m)/(a[-1]-m)),q
fu,U=par(up); fl,Lw=par(lo); at=lambda f,F,Q:np.stack([np.interp(f,F,Q[:,k]) for k in range(3)],1); mv_=np.zeros_like(co); mv_[up]=.35*(at(fu,fl,Lw)-U); mv_[lo]=.65*(at(fl,fu,U)-Lw); mv_[[lp[0],lp[kr]]]=0
_,pr,src=dijkstra(H.g_,False,lp,return_predecessors=True,min_only=True,limit=.05); ok=(src>=0)&~np.isin(np.arange(len(co)),lp)&~H.IN; co[lp]+=mv_[lp]; co[ok]+=mv_[src[ok]]*np.exp(-(H.ML[ok]/7.)**2)[:,None]; z['co']=co; np.savez(A+'/wip/base.npz',**z); print('mouth line closed, largest movement mm',np.linalg.norm(mv_,axis=1).max().round(5)*1000)
