# executed inside skin.py : knuckles, folds, nails, tendons, veins, palms. Every finger has its own frame, the nails show which side is the back of the hand.
bo=json.loads(str(c.z['bones'])) if c.z['bones'].dtype.kind in 'US' else c.z['bones'].item()
bo=json.loads(bo) if isinstance(bo,str) else bo
def bh(b): v=bo[b]; v=v['head'] if isinstance(v,dict) else v[0]; return np.array(v,'f4')*(1000 if abs(np.array(v)).max()<10 else 1)
unit=lambda v: v/max(np.linalg.norm(v),1e-6)
nail_v=np.unique(c.grp('fingernails')); m=np.zeros(len(c.co)); m[nail_v]=1; tri=c.tri; bb=c.b; nl=(m[tri]*bb).sum(1)*HAND
FN=('thumb','index','middle','ring','pinky')
for side,i,sx in (('l',3,1),('r',2,-1)):
    k=c.isl==i
    if not k.any(): continue
    sub=np.flatnonzero(k); P_=p[k]; nn=c.n[k]; hw=bh(f'hand_{side}'); mc=[bh(f'{f}_01_{side}') for f in FN[1:]]; ax1=unit(mc[1]-hw); ac=unit(mc[0]-mc[3]); dors=unit(np.cross(ax1,ac)); dors=dors if c.n[(nl>.6)&k].mean(0)@dors>0 else -dors
    dn=nn@dors; back=ss(-.15,.45,dn); palm=ss(-.05,.5,-dn); u=(P_-hw)@ax1; wr=ss(-14,26,u); mt=(1+.10*n2[k]+.05*n3[k])      # wr: the hand colours come in softly behind the wrist
    def mixk(v,cl,a): c.col[sub]+=(np.asarray(cl,'f4')-c.col[sub])*np.clip(v*a,0,1)[:,None].astype('f4')
    def dent(v): c.h[sub]-=v.astype('f4')
    mixk(back*wr*mt,rgb(203,146,119),.62); mixk(palm*wr*mt,rgb(214,148,127),.68)
    tipv=np.array([bh(f'{f}_03_{side}')*1.8-bh(f'{f}_02_{side}')*.8 for f in FN]); nr=nail_v[c.co[nail_v][:,0]*sx>0]; own=np.argmin(np.linalg.norm(c.co[nr][:,None]-tipv[None],axis=2),1)
    for fi,f in enumerate(FN):
        J=[bh(f'{f}_0{j}_{side}') for j in (1,2,3)]; nv=c.co[nr[own==fi]]; cN=nv.mean(0); tx=(nl[k]>.6)&(np.linalg.norm(P_-cN,axis=1)<12); nN=unit(nn[tx].mean(0)); un=cN-J[2]; un=unit(un-nN*(un@nN)); eN=np.cross(nN,un); La,Lb=np.ptp(nv@un)/2*1.02,np.ptp(nv@eN)/2*.98
        q=P_-cN; a,b,h_=q@un/La,q@eN/Lb,q@nN; rr=(np.abs(a)**2.8+np.abs(b)**2.8)**(1/2.8); on=(np.abs(h_)<7)*(nn@nN>.05)
        tip=J[2]+unit(J[2]-J[1])*np.linalg.norm(cN-J[2])*1.05; mixk(np.exp(-(np.linalg.norm(P_-tip,axis=1)/11)**2.4),rgb(212,136,118),.42)
        fd=nN                               # back direction of this finger
        for j in range(3):
            aj=J[j]; uu=unit((J[min(j+1,2)]-J[max(j-1,0)]) if j else (J[1]-J[0])); lt=unit(np.cross(fd,uu)); q2=P_-aj; al=q2@uu; la=q2@lt; rad=np.linalg.norm(q2-al[:,None]*uu,axis=1); lim=(rad<13)*(np.abs(al)<14); fb=ss(.0,.5,nn@unit(fd-uu*(fd@uu))); fp=ss(.0,.5,-(nn@unit(fd-uu*(fd@uu))))
            mixk((back if j==0 else fb)*np.exp(-(np.linalg.norm(q2,axis=1)/(13 if j==0 else 9.5))**2.4)*mt,rgb(198,120,101),.40 if (j or f!='thumb') else .15)
            if j==0:
                if f!='thumb': dent(-.9*back*np.exp(-(np.linalg.norm(q2,axis=1)/8.5)**2))
                if f!='thumb': v=np.exp(-((al-13-.02*la**2)/.8)**2)*palm*(rad<13); mixk(v,rgb(166,94,80),.30); dent(.12*v)
                continue
            wv=.35*vnoise(P_,1/3.1,71+j)
            for o_,cv,am in ((-2.9,.050,.27),(-1.3,.022,.38),(.1,.0,.32),(1.5,-.022,.38),(3.0,-.050,.25)): v=np.exp(-((al-o_-cv*la**2-wv)/.50)**2)*fb*lim*np.exp(-(la/6.5)**4); mixk(v,rgb(134,76,62),am); dent(.13*v)
            dent(-.35*fb*np.exp(-(np.linalg.norm(q2,axis=1)/6.)**2))
            for o_,am in ((-1.0,.34),(1.1,.22)): v=np.exp(-((al-o_-wv)/.62)**2)*fp*lim; mixk(v,rgb(166,92,78),am); dent(.16*v)
        # nail: soft pink plate, pale moon, light free edge, darker fold around it
        plate=(1-ss(.90,1.02,rr))*on; fold=np.exp(-((rr-1.09)/.085)**2)*on*(1-ss(.55,.95,a)); mixk(np.exp(-((rr-1.15)/.22)**2)*on,rgb(196,122,104),.35); mixk(fold,rgb(150,86,70),.42); mixk(plate,rgb(217,158,140),.88); mixk(plate*(1-ss(.0,.35,np.hypot((a+1.02)/1.1,b/1.0)-.32)),rgb(229,186,171),.55); mixk(plate*ss(.80,.92,a+.10*b*b),rgb(232,208,190),.70); mixk(plate*np.exp(-((b-.28)/.22)**2)*(np.abs(a)<.8),rgb(233,190,176),.25); dent(.30*fold-.12*plate)
    e2=unit(ac-(ac@ax1)*ax1); v_=(P_-hw)@e2; Lh=np.linalg.norm(mc[1]-hw); nz=.55+.45*vnoise(P_,1/9,83)
    for pts,am in (([(.88,.34),(.80,.12),(.74,-.14),(.77,-.30)],.26),([(.76,.36),(.66,.14),(.52,-.12),(.45,-.28)],.24),([(.76,.36),(.62,.20),(.36,.10),(.14,.09)],.30)): d,t_=dcurve(u/Lh,v_/Lh,pts); w=np.exp(-(d*Lh/.85)**2)*palm*ss(0,.12,t_)*(1-ss(.80,1,t_))*nz.clip(.2,1); mixk(w,rgb(158,88,74),am*1.25); dent(.16*w); mixk(np.exp(-(d*Lh/3.)**2)*palm,rgb(190,112,96),.10)
    mixk(palm*np.exp(-(((u/Lh-.38)/.30)**2+((v_/Lh-.30)/.22)**2)),rgb(214,134,114),.35); mixk(palm*np.exp(-(((u/Lh-.35)/.32)**2+((v_/Lh+.28)/.16)**2)),rgb(214,134,114),.30)
    for w_,q_ in zip((0,1,2,3),mc):       # tendons
        ub,vb=(q_-hw)@ax1,(q_-hw)@e2; d=np.abs(v_-np.interp(u,[0,ub],[vb*.35,vb])); w=np.exp(-(d/2.1)**2)*back*ss(6,24,u)*(1-ss(ub-16,ub-4,u)); dent(-.32*w); mixk(w,rgb(214,160,133),.20)
    for pts in ([(.10,.10),(.34,.13),(.60,.20),(.80,.16)],[(.08,-.05),(.32,-.13),(.58,-.05),(.84,-.02)],[(.32,-.13),(.52,-.24),(.80,-.26)]): d,t_=dcurve(u/Lh,v_/Lh,pts); w=np.exp(-(d*Lh*(1+.25*vnoise(P_,1/7,91))/1.7)**2)*back*ss(0,.15,t_)*(1-ss(.8,1,t_)); mixk(w,rgb(168,130,118),.22); dent(-.28*w)
