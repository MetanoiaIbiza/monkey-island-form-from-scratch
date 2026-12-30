# skintone.py : last step of the skin colour: the painted picture (wip/skin_raw.png) -> tex/skin.png. The light of the game (warm sun, strong grading) pulls every skin towards salmon; here the redness is taken back so that he looks
# tanned and dry, not boiled: nose, cheeks and ears stay redder than the rest, but gently
import sys; sys.dont_write_bytecode=True
import numpy as np; from PIL import Image; from paths import A,S; sys.path.append(S+"/hero/clothes_island/venv/lib/python3.13/site-packages")      # scipy (read only)
def tone(c,base=.268,red=.52,yel=.018,light=1.05,low=.80):
    """c: sRGB 0..1. red against green is measured as ln(r/g); .336 is the old base colour"""
    c=np.clip(c,.004,1).astype('f8'); r,g,b=c[...,0],c[...,1],c[...,2]; Y=.30*r+.59*g+.11*b; a=np.log(r/g); d=np.log(g/b); a2=np.where(a<.336,a*(base/.336),base+(a-.336)*red); d2=np.where(a<.15,d,d+yel+.10*np.maximum(a-.336,0)); G=np.ones_like(Y); R=np.exp(a2); B=np.exp(-d2); k=Y/(.30*R+.59*G+.11*B); o=np.stack([R*k,G*k,B*k],-1)
    y=Y[...,None]; o=o*(light+(1-light)*np.clip((y-.62)/.25,0,1)); lo=np.clip((.42-y)/.30,0,1); return np.clip(o*(1+lo*(1/low-1)*.5),0,1)          # dark folds are lifted a little: the relief darkens them again
def hands(im):
    """the painted net of furrows on the hand would look like a fishing net in the game: thin dark lines are closed; and the colours of forearm and hand meet at the wrist"""
    from scipy.ndimage import grey_closing,gaussian_filter,distance_transform_edt; from scipy.spatial import cKDTree
    R=im.shape[0]; H=np.load(A+'/wip/skin_hi.npz'); m=np.load(A+'/wip/skin_maps.npz'); k_=m['tid'].shape[0]//R; tid,bar=m['tid'][k_//2::k_,k_//2::k_],m['bar'][k_//2::k_,k_//2::k_]; ok=tid>=0; ch=np.where(ok,H['chart'][np.maximum(tid,0)],-1); P=(H['V'][H['T'][np.maximum(tid,0)]]*bar[...,None]).sum(2); h=ch==3; a=ch==2
    cl=np.stack([grey_closing(im[...,i],size=(7,7)) for i in range(3)],-1); cl=gaussian_filter(cl,(1.0,1.0,0)); hm=gaussian_filter(h.astype('f8'),1.5)[...,None]*h[...,None]; im=im*(1-.86*hm)+cl*.86*hm
    # wrist: points of both pictures that touch each other in space
    ph,pa=P[h],P[a]; d,j=cKDTree(pa).query(ph); seam=ph[d<.0022]; print('points on the seam of the wrist',len(seam))
    if len(seam)>20:
        t=cKDTree(seam); ih,ia=np.flatnonzero(h.ravel()),np.flatnonzero(a.ravel()); F=im.reshape(-1,3); near=lambda ids,pp:(lambda q:(ids[q[0]<.006],q[1][q[0]<.006]))(t.query(pp)); mean=np.zeros((2,len(seam),3)); w=np.zeros((2,len(seam)))
        for s_,(ids,pp) in enumerate(((ih,ph),(ia,pa))): q,r=near(ids,pp); np.add.at(mean[s_],r,F[q]); np.add.at(w[s_],r,1)
        dd,jj=t.query(seam,k=min(60,len(seam))); g=np.exp(-(dd/.009)**2); M=[(mean[s_][jj]*g[...,None]).sum(1)/np.maximum((w[s_][jj]*g).sum(1),1e-6)[:,None] for s_ in (0,1)]; mid=(M[0]+M[1])/2
        for s_,(ids,pp,far) in enumerate(((ih,ph,.045),(ia,pa,.075))): dq,jq=t.query(pp,k=8); gq=np.exp(-(dq/(dq[:,:1]+.006))**2); gain=((mid/np.maximum(M[s_],.01))[jq]*gq[...,None]).sum(1)/gq.sum(1)[:,None]; f=(1-np.clip(dq[:,0]/far,0,1))**1.6; F[ids]*=np.clip(gain,.6,1.6)**f[:,None]
        im=F.reshape(im.shape); print('steps at the wrist before',np.abs(M[0]-M[1]).mean().round(3))
        # the fine hairs of the forearm get fewer towards the wrist, the hand has none; and the rim outside of both pictures takes the colours next to it again (it showed as a row of dark dots along the seam)
        dw=np.full(im.shape[:2],1.); dw[a]=t.query(pa)[0]; s=a.astype('f8'); soft=np.stack([gaussian_filter(im[...,i]*s,3.5) for i in range(3)],-1)/np.maximum(gaussian_filter(s,3.5),.02)[...,None]; x=np.clip((dw-.003)/.027,0,1); f=((1-x*x*(3-2*x))*.92*a)[...,None]; im=im*(1-f)+soft*f
        e,(iy,ix)=distance_transform_edt(~(h|a),return_indices=True); rim=(~ok)&(e<7); im[rim]=im[iy[rim],ix[rim]]; print('rim texels',int(rim.sum()))
    return np.clip(im,0,1)
def lips(im):
    """lips without hairs, warmer and a little darker than the chin, with fine upright creases; a dark line between them, soft shade below; the painted stubble next to them is held back. otherwise the mouth disappears in shade. measured along the skin from the line where the lips touch"""
    from scipy.ndimage import grey_opening,gaussian_filter,distance_transform_edt; from face import Face
    ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); R=im.shape[0]; H=np.load(A+'/wip/skin_hi.npz'); m=np.load(A+'/wip/skin_maps.npz'); k_=m['tid'].shape[0]//R; tid,bar=m['tid'][k_//2::k_,k_//2::k_],m['bar'][k_//2::k_,k_//2::k_]; P=(H['V'][H['T'][np.maximum(tid,0)]]*bar[...,None]).sum(2); q=np.load(A+'/wip/shapes.npz')
    s=(tid>=0)&(np.abs(P[...,0])<.040)&(P[...,2]>1.440)&(P[...,2]<1.496)&(P[...,1]<-.085); y,x=np.nonzero(s); y0,y1,x0,x1=y.min(),y.max()+1,x.min(),x.max()+1; c=im[y0:y1,x0:x1].copy(); p=P[y0:y1,x0:x1]; ok=s[y0:y1,x0:x1]; F=Face(); _,f,_,b=F.bvh.near(p[ok]); t=F.T[f]; d=np.zeros(ok.shape); lo=np.zeros(ok.shape); d[ok]=(q['ml'][t]*b).sum(1); lo[ok]=(q['low'][t]*b).sum(1)
    e_,(iy,ix)=distance_transform_edt(~ok,return_indices=True); d,lo,ax=d[iy,ix],lo[iy,ix]>.5,np.abs(p[...,0][iy,ix]); gap=(~ok)&(ax<.0276)&(d<4)          # the opening between the lips takes the values of its edge
    prof=np.sqrt(np.clip(1-(ax/.0278)**2,0,1)); hl,hu=9.6*prof,7.6*prof*(1-.16*np.exp(-(ax/.0035)**2)); h=np.where(lo,hl,hu); w=(1-ss(h-1.8,h+1.2,d))*ss(.0282,.0240,ax)
    base=np.stack([grey_opening(c[...,j],size=(7,5)) for j in range(3)],-1); base=gaussian_filter(base,(1.6,1.6,0)); near=np.exp(-(np.maximum(d-h,0)/6.)**2)*ss(.040,.026,ax); c=base+(c-base)*(1-.55*near)[...,None]
    rng=np.random.default_rng(12); cr=gaussian_filter(rng.normal(0,1,c.shape[1]),1.1); cr/=cr.std(); n2=gaussian_filter(rng.normal(0,1,c.shape[:2]),(5,1.2)); n2/=n2.std(); big=gaussian_filter(rng.normal(0,1,c.shape[:2]),(6,9)); big/=big.std()
    T=np.where(lo[...,None],np.array([148,99,84.])/255,np.array([130,86,73.])/255)*(1+(.030*cr[None]+.035*n2+.045*big)*ss(0,3,d))[...,None]; T=T*(1+.08*np.exp(-((d-h*.62)/2.2)**2)*lo)[...,None]; c=c*(1-.80*w[...,None])+T*.80*w[...,None]
    c=c*(1-.17*lo*np.exp(-((d-h-3.0)/2.4)**2)*ss(.030,.016,ax))[...,None]; line=np.where(gap,1,np.exp(-(d/2.0)**2)*ss(.0300,.0270,ax)); line=gaussian_filter(line,.7); c=c*(1-line[...,None]*np.array([.58,.66,.68]))
    e=(ss(0,6,np.minimum(np.arange(y1-y0),np.arange(y1-y0)[::-1]))[:,None]*ss(0,6,np.minimum(np.arange(x1-x0),np.arange(x1-x0)[::-1]))[None])[...,None]; im=im.copy(); im[y0:y1,x0:x1]=im[y0:y1,x0:x1]*(1-e)+np.clip(c,0,1)*e; return im
if __name__=='__main__':
    kw=dict((k,float(v)) for k,v in (a.split('=') for a in sys.argv[1:])); im=np.asarray(Image.open(A+'/wip/skin_raw.png').convert('RGB'))/255.; o=lips(tone(hands(im),**kw)); Image.fromarray((o*255+.5).astype('u1')).save(A+'/tex/skin.png')
    for nm,q in (('base',(171,122,99)),('nose',(180,86,76)),('cheek',(178,96,83)),('ear',(176,104,88)),('forearm',(150,104,80)),('fold',(100,58,46)),('hair',(226,214,196))): print(nm,q,'->',(tone(np.array(q)/255.,**kw)*255).round().astype(int).tolist())
