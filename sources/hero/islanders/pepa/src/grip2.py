# grip2.py [seconds] : searches how her right hand closes round the handle of the ladle: fingers and palm touch it, nothing goes through it, thumb lies over the fingers -> wip/grip2.json (values for LADG in acts.py and wear.py)
import sys,json,time; from tbase import *; import acts; from acts import *
sk=acts.Skel.stored(A+'/wip/rig.npz'); B=load(); H_=np.load(A+'/wip/skin_hi.npz'); names=list(B.bi) if not hasattr(B,'names') else list(B.names); HB=('hand_r',)+tuple(f'{g}_0{j}_r' for g in FING+('thumb',) for j in (1,2,3)); W=H_['W'].astype('f8'); dom=np.array(names)[W.argmax(1)]; k=np.isin(dom,HB); v,w,dom=H_['V'][k],W[k],dom[k]; used=np.flatnonzero(w.sum(0)>1e-4); w=w[:,used]; vh=np.c_[v,np.ones(len(v))]
P={n:B.head[n+'_r'] for n in ('hand','middle_01','index_01','pinky_01')}; f=nrm(P['middle_01']-P['hand']); a=nrm(P['index_01']-P['pinky_01']); n=-nrm(np.cross(f,a)); a=nrm(a-f*(a@f)); c0=P['hand']+(P['middle_01']-P['hand'])*.80+n*.026; e0=nrm(np.cross(-a,n)); RAD=.0070
J={}          # finger bones as capsules: ends and radius from the mesh
for g in FING+('thumb',):
    pts=[B.head[f'{g}_0{j}_r'] for j in (1,2,3)]; tv=v[dom==f'{g}_03_r']; ax=nrm(pts[2]-pts[1]); tip=pts[2]+ax*np.percentile((tv-pts[2])@ax,96); pts.append(tip)
    for j in (1,2,3):
        A_,B_=pts[j-1],pts[j]; q=v[dom==f'{g}_0{j}_r']; t=np.clip((q-A_)@(B_-A_)/((B_-A_)@(B_-A_)),0,1); rr=np.linalg.norm(q-A_-t[:,None]*(B_-A_),axis=1); J[g,j]=(A_,B_-(nrm(B_-A_)*np.median(rr) if j==3 else 0),float(np.median(rr[(t>.1)&(t<.9)]))) 
print({k_:round(v_[2]*1000,1) for k_,v_ in J.items()})
def seg(p1,q1,p2,q2):          # distance of two segments
    d1,d2,r=q1-p1,q2-p2,p1-p2; A_,E=d1@d1,d2@d2; F=d2@r; c=d1@r; b=d1@d2; den=A_*E-b*b; s=np.clip((b*F-c*E)/den,0,1) if den>1e-12 else 0.; t=(b*s+F)/E
    if t<0: t=0.; s=np.clip(-c/A_,0,1)
    elif t>1: t=1.; s=np.clip((b-c)/A_,0,1)
    return np.linalg.norm(p1+d1*s-p2-d2*t)
N0=['a1','s1','a2','s2','a3','s3','sp','fan','t0','t1','t2','t3','dn','df','tilt','tip_n']; LO_=np.array([30,-6,55,-6,25,-8,-3,0,-30,-10,-10,-70,-.012,-.020,-.30,-.15]); HI_=np.array([80,8,105,8,80,8,4,.6,65,60,75,50,.012,.022,.45,.15]); x0=np.array([60,2,84,1,47,0,0,.1,34,30,26,0,0,0,.10,0])
def parts(x): return {g:(x[0]+j*x[1],x[2]+j*x[3],x[4]+j*x[5]) for j,g in enumerate(FING)},tuple(x[8:12])
def handle(x): return c0+n*x[12]+f*x[13],nrm(-a+x[14]*f+x[15]*n)
def cost(x,full=False):
    e=((np.maximum(0,LO_-x)+np.maximum(0,x-HI_))/(HI_-LO_)); pen=60*(e**2).sum(); x=np.clip(x,LO_,HI_); fg,th=parts(x); p=sk.pose(); fingers(p,'r',fg,x[6],th,x[7]); M_=np.asarray(acts.mats(sk,p)); M=M_[used]; y=np.einsum('ij,jkl,il->ik',w,M[:,:3,:],vh); c,d=handle(x); q=y-c; t=np.clip(q@d,-.12,.19); D=np.linalg.norm(q-t[:,None]*d,axis=1)-RAD
    a_=(np.maximum(0,.0004-D)**2).sum()*3e5; m=lambda b:D[dom==b+'_r'].min()*1000; b_=sum(max(0,m(f'{g}_03')-.9)**2*.30+max(0,m(f'{g}_02')-2.)**2*.06 for g in FING)+max(0,min(m('hand'),*(m(f'{g}_01') for g in FING))-1.)**2*.3
    cp={}
    for (g,j),(A_,B_,r) in J.items(): K=M_[B.bi[f'{g}_0{j}_r']]; cp[g,j]=(K[:3,:3]@A_+K[:3,3],K[:3,:3]@B_+K[:3,3],r)
    gap=lambda u,v_:(seg(*cp[u][:2],*cp[v_][:2])-cp[u][2]-cp[v_][2])*1000; th_=min(gap(('thumb',3),(g,j)) for g in ('index','middle') for j in (2,3)); th2=min(gap(('thumb',2),(g,j)) for g in ('index',) for j in (1,2,3)); s_=min(gap((g,j),(g2,j2)) for g,g2 in (('index','middle'),('middle','ring'),('ring','pinky')) for j in (2,3) for j2 in (2,3))
    dt=min(D[dom=='thumb_03_r'].min()*1000,99); A3,B3,r3=cp['thumb',3]; tc=B3; gh=(np.linalg.norm(tc-c-d*((tc-c)@d))-RAD-r3)*1000; ps=lambda u:np.linalg.norm(tc-u[0]-(u[1]-u[0])*np.clip((tc-u[0])@(u[1]-u[0])/((u[1]-u[0])@(u[1]-u[0])),0,1))-u[2]-r3; gf=min(ps(cp[g,j])*1000 for g in ('index','middle') for j in (2,3)); up=nrm(B3-A3)@d; ac=(tc-c)@f*1000
    c_=max(0,-.6-th_)**2*.8+max(0,min(gh,gf)-.8)**2*.35+max(0,-1.-th2)**2*.5+max(0,-2.0-s_)**2*.3+max(0,-.15-up)**2*8+max(0,2.-ac)**2*.03+max(0,gf-6)**2*.05          # thumb goes across the handle and ends on the fingers
    ha=y[dom=='hand_r']; pl=1e9
    for g in FING: A_,B_,r=cp[g,3]; tt=np.clip((ha-A_)@(B_-A_)/((B_-A_)@(B_-A_)),0,1); pl=min(pl,(np.linalg.norm(ha-A_-tt[:,None]*(B_-A_),axis=1)-r).min()*1000)
    h_=max(0,-.8-pl)**2*.5; pt=cp['thumb',3][1]; along=(pt-c)@d; g_=0          # thumb stays on the hand
    old=acts.LD; hc=c+d*.217-n*.012; acts.LD=dict(tip=hc-n*.012,d=d,n=n); wr=0; inf=[]
    try:
        for tm in (.4,6.0): i=acts.idle(sk,tm).info['r']; inf.append(i); wr+=(max(0,i[2]-24)/14)**2*.7+(max(0,abs(i[1])-60)/25)**2*.5+(0 if i[0] else 20)
    finally: acts.LD=old
    reg=((x[8]-30)/60)**2*.1+((x[9]-25)/40)**2*.2+((x[10]-25)/40)**2*.2+(x[11]/50)**2*.1; s=pen+a_+b_+c_+h_+wr+reg
    return (s,dict(inside=int((D<0).sum()),deepest=round(float(-D.min()*1000),1),tips={g:round(m(g+'_03'),1) for g in FING},palm=round(m('hand'),1),thumb_to_fingers=round(th_,1),thumb_to_handle=round(dt,1),tip=(round(gh,1),round(gf,1),round(float(up),2),round(float(ac),1)),tip_to_palm=round(pl,1),wrist=inf,parts=[round(float(q_),2) for q_ in (pen,a_,b_,c_,h_,wr,reg)])) if full else s
if __name__=='__main__':
    t0=time.time(); lim=float(sys.argv[1]) if len(sys.argv)>1 else 80; rng=np.random.default_rng(3); print('now',cost(x0,True)); print('one look',round(time.time()-t0,2)); j_=__import__('os').path.exists(A+'/wip/grip2.json') and json.load(open(A+'/wip/grip2.json'))['x']; al=[np.array(list(j_[:8])+[a_,b_,c_,e_]+list(j_[12:])) for a_,b_,c_,e_ in ((45,30,30,-25),(20,30,40,-45),(55,10,40,-50),(35,45,20,-10),(0,20,30,-40),(60,30,10,-60))] if j_ else []; pop=np.array(al+[x0]+[LO_+(HI_-LO_)*(.2+.6*rng.random(16)) for _ in range(19)]); fv=np.array([cost(x) for x in pop]); g=0
    while time.time()-t0<lim:
        g+=1
        for i in range(len(pop)):
            j,k,l=rng.choice(len(pop),3,replace=False); bi=pop[fv.argmin()]; y=pop[i]+rng.uniform(.4,.9)*(bi-pop[i])*(rng.random()<.6)+rng.uniform(.4,.8)*(pop[j]-pop[k]); y=np.where(rng.random(16)<.8,y,pop[i]); cy=cost(y)
            if cy<fv[i]: pop[i],fv[i]=y,cy
            if time.time()-t0>lim: break
    x=np.clip(pop[fv.argmin()],LO_,HI_); s,i=cost(x,True); print('generations',g,'cost',round(float(s),2),i); print(dict(zip(N0,np.round(x,3).tolist()))); json.dump(dict(x=np.round(x,4).tolist(),cost=float(s)),open(A+'/wip/grip2.json','w'))
