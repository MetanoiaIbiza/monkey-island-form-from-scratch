# skin_part.py [head=5000] [arm=1150] [suf=_m] : visible skin -> game meshes "head" (face, scalp edge, neck; with the 14 face shapes) and "body" (hands and wrists), original vertices and uvs kept; and their common normal map (fine relief + the form lost by the reduction) -> wip/part_head.npz, wip/morph_head.npz, wip/part_body.npz, tex/skin_n.png
from garm import *; from facelib import Head; import shapes; from tuck import tuck,margin,follow,wrists
H=np.load(A+'/wip/skin_hi.npz'); V,N,T,TU,ch,W,right,PA,src=(H[k] for k in ('V','N','T','TU','chart','W','right','PA','src')); kv=dict(a.split('=') for a in sys.argv[1:]); tgt=dict(head=int(kv.get('head',5000)),arm=int(kv.get('arm',1150))); suf=kv.get('suf','')
drop=np.zeros(len(T),bool)
if os.path.exists(A+'/wip/skin_drop.npy'): drop=np.load(A+'/wip/skin_drop.npy'); drop=drop if len(drop)==len(T) else np.zeros(len(T),bool)      # covered triangles, found by hide.py
drop=margin(V,T,drop,ch)
z=np.load(A+'/wip/lidrings.npz'); lid=np.isin(src,np.concatenate([z[k] for k in ('in1','out0','out1')]+([z['out2']] if not suf else []))); c0=np.load(S+'/fit/base.npz')['co'][:13380]
from scipy.spatial import cKDTree; mir=cKDTree(c0).query(c0[np.concatenate([z[k] for k in ('out0','out1')]+([z['out2']] if not suf else []))]*[-1,1,1])[1]; lid|=np.isin(src,mir); hd=Head(); lip=np.isin(src,shapes.Lips(hd).L); z=np.load(A+'/wip/shapes.npz'); names=[str(n) for n in z['names']]; D=z['D'].astype('f8'); nD=D.shape[1]
Dv=np.zeros((14,len(V),3)); ok=src<nD; Dv[:,ok]=D[:,src[ok]]; ix=lambda *n:[names.index(k) for k in n]
def low(charts,n,shp):
    k=np.isin(ch,charts)&~drop; Tk=T[k]; v,u,nn,w,t,f=split_corners(V,Tk,TU[k],N[Tk],W); vid=np.zeros(len(v),int); vid[t.ravel()]=Tk.ravel(); lock=None; ex=None; we=()
    if shp:                                                          # the reduction also looks at how the shapes move the skin (mm / 10), so folds and lids keep their edge loops
        d=Dv[:,vid]; ex=np.concatenate([d[ix('open')[0]],d[ix('smile')[0]],d[ix('blink_l')[0]]+d[ix('blink_r')[0]],d[ix('oo')[0]],d[ix('brow_down')[0]]+d[ix('brow_sad')[0]]],1)*60; we=(.5,)*ex.shape[1]; wet=np.zeros(len(V),bool); wet[np.unique(T[ch==7])]=True; lock=lid[vid]|lip[vid]|wet[vid]
    t2=reduce(v,u,nn,t,n,lock=lock,wn=.35,wu=.25,err=.03,extra=ex,we=we); t2,v,u,nn,w,vid=compact(t2,v,u,nn,w,vid); return v,u,nn,w,t2,vid
hv,hu,hn,hw,ht,hid=low((0,1,5,6,7),tgt['head'],True); av,au,an,aw,at,aid=low((2,3),tgt['arm']*2,False); print('head',len(ht),'hands',len(at))
if os.path.exists(A+f'/wip/part_clothes{suf}.npz'): c_=load_part('clothes'+suf); hv=tuck(hv,ht,hn[ht],c_['V'],c_['T']); av,aw=wrists(av,aw,c_['V'].astype(float),c_['T'],c_['W'].astype(float)); c_=np.load(A+'/wip/lo_smock.npz'); hw=follow(hv,hw,c_['V'],c_['T'][c_['TK']!=2],c_['W'].astype('f8'))
mat=dict(material='bruno_skin',tex='skin.png',ntex='skin_n.png',rough=.62)
save_part('head'+suf,hv,ht,hu[ht],hn[ht],hw,**mat); np.savez_compressed(A+f'/wip/morph_head{suf}.npz',names=np.array(names),D=Dv[:,hid].astype('f4')); save_part('body'+suf,av,at,au[at],an[at],aw,**mat)
if suf: sys.exit()
# normal map: object space normal of the full mesh with the relief, seen from the reduced meshes
Vv,Uu,Nn=np.concatenate([hv,av]),np.concatenate([hu,au]),np.concatenate([hn,an]); NT=np.concatenate([ht,at+len(hv)]); R=1024; m=np.load(A+'/wip/skin_maps.npz'); tid,bar=m['tid'],m['bar']; k=tid>=0; gr=np.load(A+'/wip/skin_n.npz')['grad'].astype('f4'); n0=np.zeros((2048,2048,3),'f4'); n0[k]=nrm((N[T[tid[k]]]*bar[k][:,:,None]).sum(1)); nw=nrm(n0-gr*k[...,None]); nw[~k]=0; nw=nw.reshape(R,2,R,2,3).mean((1,3)); cov=k.reshape(R,2,R,2).mean((1,3))>.4
arm=np.r_[np.zeros(len(ht),bool),np.ones(len(at),bool)]; use=~(arm&(Vv[NT][:,:,0].mean(1)<0)); lo=NT[use]                  # both hands share one picture: the left one is used
img,cv,ti=raster(Uu[lo],Nn[lo],R); ln=nrm(img); P3,U3=Vv[lo],Uu[lo]; e1,e2,d1,d2=tangent_frames(P3,U3); t=np.maximum(ti,0); q1,q0=np.cross(e2[t],ln),np.cross(ln,e1[t]); Tn=q1*d1[t][...,:1]+q0*d2[t][...,:1]; Bn=q1*d1[t][...,1:]+q0*d2[t][...,1:]; oo=np.sign((np.cross(e1,e2)[t]*ln).sum(-1,keepdims=True)); Tn*=oo; Bn*=oo; s=1/np.sqrt(np.maximum((Tn*Tn).sum(-1),(Bn*Bn).sum(-1))+1e-30); M=np.stack([Tn*s[...,None],Bn*s[...,None],ln],-1); ok=cv&cov; out=np.zeros((R,R,3)); out[...,2]=1; out[ok]=np.linalg.solve(M[ok]+np.eye(3)*1e-9,nw[ok][...,None])[...,0]; out[...,2]=np.maximum(out[...,2],.25); out=nrm(out); im,_=dilate(out,ok,10); im=nrm(im); Image.fromarray(((im*.5+.5)*255+.5).astype('u1')).save(A+'/tex/skin_n.png')
