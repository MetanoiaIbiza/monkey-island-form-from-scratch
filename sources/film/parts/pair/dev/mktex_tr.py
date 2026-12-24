# clean film textures of the trousers without the painted folds of the game: cloth colour, seams, stitches, back pocket, hem -> tex/f_trousers_c.png, tex/f_trousers_h.png (height, 16 bit)
import numpy as np, cv2, time; from scipy.ndimage import gaussian_filter as gf, distance_transform_edt as edt
t0=time.time(); CI='clothes/'; d=np.load(CI+'trousers_hi.npz'); names=[str(n) for n in d['names']]; U={}
for k,n in enumerate(names):
    if n.endswith('l'): s=d['shapes'][k]; o=int(d['offs'][k]); U[n[:-1]]=d['uvn'][o:o+s[0]*s[1]].reshape(s[0],s[1],2)
al=np.concatenate([u.reshape(-1,2) for u in U.values()]); umin,vmin,vmax=al[:,0].min(),al[:,1].min(),al[:,1].max(); SZ=max(vmax-vmin+.016,.90); OF=np.array([.006-umin,.008-vmin]); vt=vmax; R=4096; px=SZ/R
print({k:(u.reshape(-1,2).min(0).round(3).tolist(),u.reshape(-1,2).max(0).round(3).tolist()) for k,u in U.items()},'SZ',round(SZ,3))
P=lambda q:np.stack([(q[:,0]+OF[0])/SZ*R,(1-(q[:,1]+OF[1])/SZ)*R],1)
def dist(ls):
    im=np.full((R,R),255,np.uint8); [cv2.polylines(im,[np.round(P(np.asarray(l,float))*16).astype(np.int32)],False,0,1,cv2.LINE_8,4) for l in ls]; return cv2.distanceTransform(im,cv2.DIST_L2,5).astype('f4')*px
yy,xx=np.mgrid[0:R,0:R].astype('f4'); mu=(xx+.5)/R*SZ-OF[0]; mv=(1-(yy+.5)/R)*SZ-OF[1]; ss=lambda a,b,x:(lambda q:q*q*(3-2*q))(np.clip((x-a)/(b-a),0,1)); g=lambda x,c,w:np.exp(-((x-c)/w)**2)
rg=np.random.default_rng(8); ns=lambda s:(lambda z:z/z.std())(cv2.resize(gf(rg.standard_normal((R//4,R//4)).astype('f4'),max(s/px/4,.35)),(R,R),interpolation=cv2.INTER_CUBIC))
T,O,IF,IB=U['T'],U['O'],U['IF'],U['IB']; side=dist([[[0,vmin],[0,vt-.041]]]); inn=dist([IF[0],IB[-1]]); cen=dist([T[0],T[-1],IF[:,-1],IB[:,-1]]); band=dist([np.stack([T[:,0,0],np.full(len(T),vt-.041)],1)]); hem=dist([U[n][:,0] for n in ('IF','O','IB')])
c=np.array([[-.118,vt-.041],[-.090,vt-.085],[-.050,vt-.140],[-.012,vt-.178],[0,vt-.186]]); q=np.linspace(0,1,40)[:,None]; from math import comb; fp=sum(comb(4,i)*q**i*(1-q)**(4-i)*c[i] for i in range(5)); fpd=dist([fp])
# back pocket: a patch with a pointed end, double stitched
u0,u1=.066,.196; top=vt-.066; poly=np.array([[u0,top],[u1,top+.004],[u1-.004,top-.115],[(u0+u1)/2,top-.147],[u0+.004,top-.115]]); im=np.zeros((R,R),np.uint8); cv2.fillPoly(im,[np.round(P(poly)).astype(np.int32)],255); inp=(cv2.distanceTransform(im,cv2.DIST_L2,5)*px).astype('f4'); outp=(cv2.distanceTransform(255-im,cv2.DIST_L2,5)*px).astype('f4'); pk=im>0; ph=(top-mv)
dash=lambda t,p:ss(0,.15,(t/p)%1)*ss(.75,.60,(t/p)%1)
seam=np.maximum.reduce([g(side,0,.0011),g(inn,0,.0011),g(cen,0,.0011),g(band,0,.0012),g(fpd,0,.0011)]); D=dash(mu+mv,.0036)
st=np.maximum.reduce([g(fpd,.0062,.00065)*(mu<0),g(band,.0032,.00065),g(side,.0032,.0006)*(mu>0)*(mv<vt-.05),g(cen,.0032,.0006)*(mv>-.02),g(inp,.0028,.0006)*pk,g(inp,.0085,.0006)*pk*(ph>.02),g(ph,.022,.0006)*pk])*D+g(hem,.024,.0007)*dash(mu,.0036)
n1=ns(.003); pucker=np.exp(-np.minimum.reduce([side,inn,fpd,cen])/.006)+np.exp(-inp/.007)*pk+.8*g(hem,.024,.007); h=-.0007*seam+.00034*n1*pucker+.0004*st-.0004*g(hem,.024,.0012)+.0007*ss(.0255,.0235,hem)+.0008*ss(0,.0012,band)*(mv>vt-.041)+.0010*ss(0,.0016,inp)*pk+.00010*ns(.0010)+.00016*ns(.006)
thr=ns(.0008); weave=.00006*np.sin((mu*.62+mv)/.0026*np.pi); h=h+weave
wear=np.clip(ns(.03)*.5+ns(.012)*.35,-1.6,1.6); edge=np.maximum.reduce([g(side,.002,.0014),g(inn,.002,.0014),g(hem,.001,.0022),g(fpd,.0015,.0014),g(inp,.0008,.0013)*pk,g(ph,.001,.002)*pk])
base=np.array([.205,.245,.372]); k=(1+.05*wear)*(1+.035*thr)*(1-.50*seam)*(1+.22*edge)*(1-.42*g(outp,0,.0022)*(~pk))*(1+.10*g(mu,.13,.07)*g(mv,vt-.13,.09)); col=base*k[...,None]; col=col*(1-st[...,None]*.85)+np.array([.47,.50,.60])*st[...,None]*.85
enc=lambda x:np.where(x<.0031308,12.92*x,1.055*np.clip(x,0,1)**(1/2.4)-.055); im=np.clip(cv2.resize(col.astype('f4'),(2048,2048),interpolation=cv2.INTER_AREA)*255+.5,0,255).astype(np.uint8); cv2.imwrite('tex/f_trousers_c.png',im[...,::-1]); hh=cv2.resize(h.astype('f4'),(2048,2048),interpolation=cv2.INTER_AREA); print('height mm',(hh.min()*1000).round(2),(hh.max()*1000).round(2)); cv2.imwrite('tex/f_trousers_h.png',np.clip((hh+.002)/.004*65535,0,65535).astype(np.uint16)); print(round(time.time()-t0,1),'s')
