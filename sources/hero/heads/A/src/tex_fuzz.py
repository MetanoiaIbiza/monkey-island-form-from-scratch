# tex_fuzz.py : atlas 1024 x 512 with soft alpha, root = bottom, tip = top. Left half: beard and brow tufts, 4 tones (dark, middle, light, grey) x 2 rows (bottom full, top thin). Right half: 4 long tufts of fine strands for the top hair (0 dense ... 3 few, light, wild).
import sys; sys.dont_write_bytecode=True; import paths
import numpy as np, cv2
from paths import A; W,H,Q=128,256,4; rng=np.random.default_rng(21); ss=lambda a,b,x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
PAL=[((46,35,30),(66,50,43),(88,69,59)),((58,45,39),(93,72,62),(126,101,87)),((80,62,53),(131,105,90),(171,144,125)),((98,86,76),(148,136,124),(188,178,167))]
def tone(p,v): r,m,t=(np.array(q,'f4') for q in p); v=np.asarray(v,'f4')[...,None]; g1,g2=ss(0,.45,v),ss(.45,1,v); return (r*(1-g1)+m*g1)*(1-g2)+t*g2
out=np.zeros((2*H,4*W,4),'f4'); vv=1-(np.arange(H*Q)+.5)/(H*Q)
for k in range(4):
    for row,(n,w0,L0) in enumerate(((9,.030,(.62,.97)),(4,.027,(.40,.72)))):
        rgb=np.repeat(tone(PAL[k],vv)[:,None],W*Q,1).copy(); al=np.zeros((H*Q,W*Q),'f4'); xs=np.linspace(.12,.88,n)+rng.uniform(-.04,.04,n); rng.shuffle(xs)
        for x0 in xs:
            L=rng.uniform(*L0); y0=rng.uniform(.0,.10); lean=(x0-.5)*rng.uniform(.0,.30)+rng.normal(0,.07); bow=rng.normal(0,.07); w=w0*rng.uniform(.75,1.3); m=np.zeros((H*Q,W*Q),'f4')
            for t in np.linspace(0,1,150):
                x=np.clip(x0+lean*t+bow*t*t,.05,.95); y=y0+L*t; r=w*W*Q/2*(1-.80*t**1.7); cv2.circle(m,(int(x*W*Q*16),int((1-y)*H*Q*16)),int(max(r,1.)*16),1.,-1,cv2.LINE_8,4)
            m=cv2.GaussianBlur(m,(0,0),1.6); t=np.clip((vv-y0)/L,0,1); a=m*(ss(-.02,.16,t)*(1-.45*ss(.78,1,t)))[:,None]; c=tone(PAL[k],t)*rng.uniform(.86,1.14)*(1+rng.normal(0,.02,3)); rgb=rgb*(1-a[:,:,None])+c[:,None]*a[:,:,None]; al=1-(1-al)*(1-.96*a)
        im=np.dstack([rgb*al[:,:,None],al]); im=cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA); a=im[:,:,3:]; base=cv2.resize(rgb.astype('f4'),(W,H),interpolation=cv2.INTER_AREA); c=np.where(a>.02,im[:,:,:3]/np.maximum(a,.02),base); y=H*(1-row); out[y:y+H,k*W:(k+1)*W]=np.dstack([c,np.maximum(a,3/255)*255])
# ---- long tufts: strands gather in small clumps towards their tips
HAIR=((37,27,22),(84,65,53),(162,133,113)); long=np.zeros((512,512,4),'f4'); WL,HL=128,512; vl=1-(np.arange(HL*Q)+.5)/(HL*Q)
for k,(ncl,nst,w0,br,short,spread) in enumerate(((6,6,2.7,.64,.62,.92),(5,6,2.5,.88,.60,.92),(4,6,2.3,1.12,.62,.94),(3,5,2.1,1.28,.68,1.0))):
    rgb=np.repeat((tone(HAIR,vl)*br)[:,None],WL*Q,1).copy(); al=np.zeros((HL*Q,WL*Q),'f4'); S_=[]
    for c in range(ncl):
        xc=(c+rng.uniform(.25,.75))/ncl-.5; xt=np.clip(xc*spread+rng.normal(0,.07),-.40,.40); le=rng.uniform(short,.97); ph=rng.uniform(0,6.28)
        for j in range(nst): S_.append((xc+rng.normal(0,.085),xt+rng.normal(0,.030)+(rng.normal(0,.10) if rng.random()<.22 else 0),le*rng.uniform(.80,1.0),ph+rng.normal(0,.5),rng.uniform(.82,1.2),rng.uniform(0,.24)*(rng.random()<.8)))
    for i_ in rng.permutation(len(S_)):
        x0,x1,L,ph,b,st=S_[i_]; m=np.zeros((HL*Q,WL*Q),'f4'); t=np.linspace(0,1,90); g=ss(.0,.92,t); x=np.clip(.5+x0*(1-g)+x1*g+.018*np.sin(t*4.5+ph)*t,.045,.955)*WL*Q; y=(1-st-t*(L-st))*HL*Q; w=w0*Q*rng.uniform(.75,1.25)*(.70+.30*ss(0,.25,t))*(1-.72*t**2.2)
        for i in range(89): cv2.line(m,(int(x[i]*16),int(y[i]*16)),(int(x[i+1]*16),int(y[i+1]*16)),1.,max(1,int(round(w[i]))),cv2.LINE_AA,4)
        m=cv2.GaussianBlur(m,(0,0),1.5); tt=np.clip((vl-st)/(L-st),0,1); a=m*(ss(.0,.22,tt)*(1-.55*ss(.80,1,tt)))[:,None]; c=tone(HAIR,vl/L*.94)*br*b; rgb=rgb*(1-a[:,:,None])+c[:,None]*a[:,:,None]; al=1-(1-al)*(1-.95*a)
    im=cv2.resize(np.dstack([rgb*al[:,:,None],al]),(WL,HL),interpolation=cv2.INTER_AREA); a=im[:,:,3:]; base=cv2.resize(rgb.astype('f4'),(WL,HL),interpolation=cv2.INTER_AREA); long[:,k*WL:(k+1)*WL]=np.dstack([np.where(a>.02,im[:,:,:3]/np.maximum(a,.02),base),np.maximum(a,3/255)*255])
print('long',[round(float(long[:,k*128:(k+1)*128,3].mean()/255),2) for k in range(4)]); out=np.concatenate([out,long],1)
cv2.imwrite(A+'/tex/fuzz.png',np.clip(out,0,255)[:,:,[2,1,0,3]].round().astype('u1')); print('fuzz',[round(float(out[H*(1-r):H*(2-r),:,3].mean()/255),2) for r in (0,1)])
