# mouth.py : inside of the mouth as one part with the face shapes: two rows of rounded teeth, gums, tongue and a dark bag that is only visible from inside. -> wip/part_teeth.npz (V, T, corner uv and normals, D per shape). upper row stays, lower row and tongue turn with the jaw
from facelib import *; import shapes; from shapes import arch,hinge,JAW,NAMES
mm=1e-3; W0=dict(up=[4.4,3.5,4.0,3.6,3.5,4.6,4.4],lo=[2.75,3.1,3.6,3.6,3.6,5.2,4.8])          # half widths of the crowns from the middle outwards; heights below
H0=dict(up=[9.6,8.6,9.4,8.0,7.6,7.0,6.6],lo=[8.2,8.4,9.0,8.0,7.6,7.0,6.6]); E0=dict(up=[0,.7,-.2,.5,.6,.9,1.2],lo=[0,.0,-.3,.3,.4,.6,.8])
def curve(up,n=600):
    """middle line of the tooth row on the side x>0: points and length"""
    x=np.linspace(0,.0305,n); y=arch(x,up)+(.0016 if up else .0014); l=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(y)))]; return x,y,l
def build(low=False):
    V,T,UV,G=[],[],[],[]; o=0                                      # G: 0 upper row, 1 lower row and tongue, 2 bag (its own movement)
    def add(v,t,uv,g):
        nonlocal o
        V.append(v); T.append(np.asarray(t)+o); UV.append(uv); G.append(np.full(len(v),g)); o+=len(v)
    for g,k in ((0,'up'),(1,'lo')):
        up=k=='up'; x,y,l=curve(up); s=0.; zt=(shapes.ZU if up else shapes.ZL); d=1. if up else -1.
        for i,(w,H,e) in enumerate(zip(W0[k],H0[k],E0[k])):
            w*=mm; c=s+w; s+=2*w+.10*mm; yaw_at=lambda q:(np.interp(q,l,x),np.interp(q,l,y)); cx,cy=yaw_at(c); a_,b_=yaw_at(c-.6*mm),yaw_at(c+.6*mm); tx=nrm(np.array([b_[0]-a_[0],b_[1]-a_[1],0])); nx=np.array([tx[1],-tx[0],0]); nx=nx if nx[1]<0 or i>4 else -nx; nx=nx if (nx@np.array([cx,cy+.10,0]))>0 else -nx
            m=5 if not low else 4; r=4 if not low else 3; q=np.linspace(-1,1,m); h_=np.linspace(0,1,r); P,U_=[],[]
            for hv in h_:
                for a in q: wd=w*(1-.10*(1-min(1,hv*2.2))-.20*max(0,hv-.55)); bul=(1-abs(a)**2.6)*(.9+.5*math.sin(math.pi*min(1,hv*1.1)))-.55*(1-min(1,hv*4)); edge=(e*mm+(.55*mm*abs(a)**3 if i<3 else .25*mm*abs(a)**2)*(1-hv)); P.append(np.array([cx,cy,zt])+tx*a*wd+nx*(bul-1.0)*mm+np.array([0,0,d*(edge+hv*H*mm)])); U_.append((.04+.42*(a+1)/2,.03+.55*hv))
            n0=len(P); e0=0
            if i>1: e0=n0; P+=P[:m]; U_+=[(.043,.34)]*m; n0+=m        # from the canines on the top of the crown is dark: seen across the open mouth bright ones look like steps
            for a in q: P.append(np.array([cx,cy,zt])+tx*a*w*.86+nx*(-2.5 if i<3 else -5.2)*mm+np.array([0,0,d*(e*mm+.5*mm)])); U_.append((.042,.30))          # dark towards the back
            F=[]
            for j in range(r-1):
                for b in range(m-1): F.append((j*m+b,j*m+b+1,(j+1)*m+b+1,(j+1)*m+b))
            for b in range(m-1): F.append((n0+b,n0+b+1,e0+b+1,e0+b))
            P=np.array(P); F=np.array(F); t=np.concatenate([F[:,[0,1,2]],F[:,[0,2,3]]]); c0=P.mean(0)+np.array([0,.004,0])
            if ((np.cross(P[t[:,1]]-P[t[:,0]],P[t[:,2]]-P[t[:,0]])*(P[t].mean(1)-c0)).sum(1)>0).mean()<.5: t=t[:,::-1]
            U_=np.array(U_); U_[:,0]=(U_[:,0]+(.0 if i%2 else .0)); add(P,t,U_,g); Q=P*[-1,1,1]; add(Q,t[:,::-1],U_*[1,1],g)
        # gum: a ribbon over the necks of the teeth, scalloped
        n=25 if not low else 15; L_=l[-1]*.985; q=np.linspace(-L_,L_,n); P,U_=[],[]; bnd=np.cumsum([0]+[2*w+.1 for w in W0[k]])*mm
        for a in q:
            aa=abs(a); cx=np.interp(aa,l,x)*np.sign(a); cy=np.interp(aa,l,y); j=min(6,int(np.searchsorted(bnd,aa,'right')-1)); ph=(aa-bnd[j])/max(bnd[j+1]-bnd[j],1e-9); hh=(np.interp(aa,l,np.linspace(H0[k][0],H0[k][-1],len(l)))-2.6+1.5*(1-abs(2*ph-1)**2)) if n>20 else np.interp(aa,l,np.linspace(H0[k][0],H0[k][-1],len(l)))-1.7
            t_=np.array([np.interp(min(aa+.0004,l[-1]),l,x)-np.interp(max(aa-.0004,0),l,x),np.interp(min(aa+.0004,l[-1]),l,y)-np.interp(max(aa-.0004,0),l,y)]); nn=nrm(np.array([t_[1]*np.sign(a if a else 1),-t_[0],0])); nn=nn if nn[1]<=0 else -nn
            for v,(dn,dz) in enumerate(((-.2,hh),(.55,hh+1.2),(.7,hh+3.4),(.0,hh+6.4))): P.append(np.array([cx,cy,zt+d*dz*mm])+nn*dn*mm); U_.append((.56+.40*(a/L_+1)/2,.05+.40*v/3))
        F=[(i*4+v,i*4+v+1,(i+1)*4+v+1,(i+1)*4+v) for i in range(n-1) for v in range(3)]; F=np.array(F); t=np.concatenate([F[:,[0,1,2]],F[:,[0,2,3]]]); P=np.array(P)
        if (np.cross(P[t[:,1]]-P[t[:,0]],P[t[:,2]]-P[t[:,0]])*(P[t].mean(1)-np.array([0,-.115,P[:,2].mean()]))).sum(1).mean()<0: t=t[:,::-1]
        add(P,t,np.array(U_),g)
    # tongue: rests behind the lower teeth, a groove in the middle
    nu,nv=(9,7) if not low else (7,5); P,U_=[],[]
    for j in range(nu):
        a=j/(nu-1); yc=-.1418+.046*a; zc=1.6522+(.0098*math.sin(math.pi*.5*min(1,a*1.25))); hw=(.0125+.0085*min(1,a*1.6))*(1-(1-min(1,a*4.5))**2*.45)
        for i in range(nv): b=2*i/(nv-1)-1; P.append((b*hw,yc+.0035*b*b*(1-a),zc-.0042*abs(b)**2.4-.0012*math.exp(-(b/.22)**2)*(a>.08)-(.0042*(1-min(1,a*4))**2))); U_.append((.04+.42*(b+1)/2,.66+.31*a))
    P=np.array(P); tip=P[:nv]+np.array([0,.0010,-.0052]); P=np.r_[tip,P]; U_=np.array([(.04+.42*i/(nv-1),.63) for i in range(nv)]+U_); F=[(j*nv+i,j*nv+i+1,(j+1)*nv+i+1,(j+1)*nv+i) for j in range(nu) for i in range(nv-1)]; F=np.array(F); t=np.concatenate([F[:,[0,1,2]],F[:,[0,2,3]]]); t=t if np.cross(P[t[:,1]]-P[t[:,0]],P[t[:,2]]-P[t[:,0]])[:,2].mean()>0 else t[:,::-1]; add(P,t,U_,1)
    # bag: begins exactly at the edge of the lips, runs round both rows, closed at the back. faces look inwards only
    h=Head(); M=shapes.Lips(h); R=M.p; n=len(M.L); u=M.u*M.sg; up=np.where(M.corner,0.,np.where(M.up,1.,-1.)); rg=[R]; w=[np.stack([np.where(up<0,1.,np.where(up>0,0.,.5)),np.ones(n)],1)]
    for (bx,by,bz) in ((1.02,-.1475,10.5),(1.33,-.132,13.5),(1.38,-.112,13.0),(1.05,-.092,8.5)): fz=np.maximum(1-np.abs(u)**2.6,0)**.45; e=np.stack([u*M.x0*bx,by+(.0065 if by<-.14 else .004)*np.abs(u)**2,1.6580+up*bz*mm*fz],1); rg.append(e)
    B=np.concatenate(rg+[np.array([[0,-.086,1.658]])]); F=[]; m=len(rg)
    for j in range(m-1):
        for i in range(n): k=(i+1)%n; F+=[(j*n+i,j*n+k,(j+1)*n+k),(j*n+i,(j+1)*n+k,(j+1)*n+i)]
    F+=[((m-1)*n+i,(m-1)*n+(i+1)%n,m*n) for i in range(n)]; F=np.array(F); fn=np.cross(B[F[:,1]]-B[F[:,0]],B[F[:,2]]-B[F[:,0]]); F=F if (fn*(np.array([0,-.12,1.658])-B[F].mean(1))).sum(1).mean()>0 else F[:,::-1]
    dep=np.r_[np.repeat([0,.35,.62,.85,1.],n),1.]; add(B,F,np.stack([.56+.40*np.r_[np.tile((u+1)/2,m),.5],.55+.42*dep],1),2)
    V,T,UV,G=np.concatenate(V),np.concatenate(T),np.concatenate(UV),np.concatenate(G); N=vnorm(V,T); D=np.zeros((14,len(V),3)); z=np.load(A+'/wip/shapes.npz'); S_=dict(zip(z['names'],z['D'].astype('f8'))); b0=np.flatnonzero(G==2)[0]; loj=np.r_[np.tile(np.where(up<0,1.,np.where(up>0,0.,.5)),m),.5]
    JW=dict(open=1.,fv=.13,oo=.42,ee=.02)                                       # how far the jaw opens in the shapes
    for i,nm in enumerate(NAMES):
        a=JW.get(nm,0.)*JAW['deg']
        if a: D[i][G==1]=hinge(V[G==1],a); D[i][b0:]=hinge(V[b0:],a,loj)
        r=S_[nm][M.L]; D[i][b0:b0+n]=r; D[i][b0+n:b0+2*n]=.75*D[i][b0+n:b0+2*n]+.25*r
        if nm=='oo': D[i][G==0]+=np.array([0,.0010,.0015]); D[i][G==1]+=np.array([0,.0010,.0])            # in a small round mouth the teeth stay back in the dark
        if nm=='open': k=(G==1)&(UV[:,0]<.5)&(UV[:,1]>.6); D[i][k]+=np.array([0,-.0022,.0012])*np.clip((UV[k][:,1:2]-.97)/-.3,0,1)
    # with the mouth closed both rows wait 3 mm further back and a little apart, so that no white glints between the lips; the open shapes bring them to their place
    V=V.copy(); bk=np.where((G==0)[:,None],[0,.0030,.0015],np.where((G==1)[:,None],[0,.0030,-.0015],0.)); V+=bk
    for nm in ('open','ee','fv'): D[NAMES.index(nm)]-=bk
    return dict(V=V,T=T,UV=UV,G=G,N=N,D=D,b0=b0)
def preview(mix):
    global _P
    try: P=_P
    except NameError: P=_P=build()
    i=[NAMES.index(k) for k in mix if k in NAMES]; V=P['V']+sum(P['D'][j]*mix[NAMES[j]] for j in i) if i else P['V']; N=vnorm(V,P['T']); out=[]; U_=P['UV'][P['T']].mean(1)
    for m,c in (((U_[:,0]<.5)&(U_[:,1]<.6),(.86,.80,.68)),((U_[:,0]>.5)&(U_[:,1]<.5),(.66,.30,.28)),((U_[:,0]<.5)&(U_[:,1]>.6),(.68,.30,.29)),((U_[:,0]>.5)&(U_[:,1]>.5),(.16,.05,.05))): T=P['T'][m]; out.append(dict(V=V,T=T,TU=np.zeros((len(T),3,2)),NC=N[T],mat=dict(color=c,rough=.35,cull=True)))
    return out
if __name__=='__main__':
    P=build(); print('mouth',len(P['V']),'verts',len(P['T']),'tris'); Q=build(True); print('light',len(Q['T']))
    for g in (0,1,2): q=P['V'][P['G']==g]*1e3; print(g,q.min(0).round(1),q.max(0).round(1))
