# sheets.py [name ...] : contact sheets of the FINISHED files in out/, drawn in the light of the game (gamerender.py) -> look/*.jpg. names: shapes face eyes sides loops gestures1 gestures2 phone_faces phone_clips (without a name: all, about 6 minutes)
from gamerender import *; from packed import Packed
from PIL import ImageDraw,ImageFont
SH='blink_l blink_r squint wide brow_up brow_down brow_sad open ee oo mbp fv smile frown'.split()
MX=[('open .5 + oo .6',dict(open=.5,oo=.6)),('open .4 + ee .5',dict(open=.4,ee=.5)),('smile .5 + open .4',dict(smile=.5,open=.4)),('blink 1 + brow_up 1',dict(blink_l=1,blink_r=1,brow_up=1)),('blink .5',dict(blink_l=.5,blink_r=.5))]
FACE=dict(laugh=dict(smile=.8,open=.45,squint=.5),greet=dict(smile=.35),shrug=dict(brow_up=.5,frown=.4),no=dict(brow_down=.5,frown=.4),think=dict(brow_down=.35,squint=.3)); LOOPS=('idle','listen','talk')
FONT=ImageFont.load_default(15); MOD={}
def model(n): MOD.setdefault(n,Packed(A+f'/out/{n}.gltf.json')); return MOD[n]
def length(P,c): return max(float(P.a(t['t']).max()) for t in P.clips[c]['tr'])
def turn_eyes(Q,yaw,pitch):
    """turns both balls as the game does it: each round its own centre"""
    for q in Q:
        if not q['mat']['material'].endswith('eyes'): continue
        V=q['V'].copy(); m=V[:,0]>V[:,0].mean(); a,b=math.radians(yaw),math.radians(pitch); R=np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1.]])@np.array([[1,0,0],[0,math.cos(b),-math.sin(b)],[0,math.sin(b),math.cos(b)]])
        for k in (m,~m): X=V[k]; c=np.linalg.lstsq(np.c_[2*X,np.ones(len(X))],(X**2).sum(1),rcond=None)[0][:3]; V[k]=(X-c)@R.T+c
        q['V']=V; k=np.arange(len(q['T'])); q['NC']=q['NC']@R.T
    return Q
def shot(mod,clip,t,shapes,cam,size,fov=34,light='day',shade=False,eyes=None,ss=2):
    P=model(mod); Q=P.parts(clip,t,shapes); Q=turn_eyes(Q,*eyes) if eyes else Q; D_,a_,u,at=cam
    if at in ('head','eyes'): h=[p for p in Q if p['mat']['material'].endswith('eyes')][0]['V']; h=(h.min(0)+h.max(0))/2; tg=(h[0],h[2]-(.030 if at=='head' else 0),-h[1]-(.05 if at=='head' else 0))
    else: tg=(0,at,0)
    e,g=eyecam(tg,D_,a_,u); return np.asarray(grender(Q,e,g,fov,size,ss,light,-2.4,shade=shade))
def write(name,cells,cols):
    ims=[]
    for lab,arg in cells:
        im=shot(**arg); im=im if im.dtype==np.uint8 else (np.clip(im,0,1)*255).astype('u1'); im=Image.fromarray(im[...,:3]); d=ImageDraw.Draw(im); d.rectangle((0,im.height-22,8+d.textlength(lab,font=FONT)+6,im.height),fill=(30,28,26)); d.text((7,im.height-20),lab,fill=(240,236,228),font=FONT); ims.append(np.asarray(im))
    h,w=ims[0].shape[:2]; n=len(ims); r=-(-n//cols); o=np.full((r*h,cols*w,3),60,'u1')
    for i,im in enumerate(ims): y,x=divmod(i,cols); o[y*h:y*h+h,x*w:x*w+w]=im
    Image.fromarray(o).save(A+f'/look/{name}.jpg',quality=88); print('look/'+name+'.jpg',n,'pictures',flush=True)
FR,TQ=(.50,.0,.0,'head'),(.50,.70,.0,'head')
def faces(mod,L,size=(300,320)): return [(n,dict(mod=mod,clip='idle',t=.1,shapes=f,cam=c,size=size)) for n,f in L for c in (FR,TQ)]
def clips(mod,L,n=8):
    o=[]
    for c in L:
        T=length(model(mod),c)
        for i in range(n): t=T*i/(n if c in LOOPS else n-1); k=min(1,max(0,3*(.5-abs(i/(n-1)-.5)))); o.append((f'{c} {t:.2f} s',dict(mod=mod,clip=c,t=min(t,T-.001),shapes={a:b*k for a,b in FACE.get(c,{}).items()},cam=(3.1,.22,.15,.86),size=(230,370))))
    return o
J=dict(shapes=lambda:write('shapes',faces('tomeu',[('at rest',{})]+[(n,{n:1}) for n in SH]+MX),8),
 face=lambda:write('face_at_rest',[(f'{l}{" shade" if s else ""}',dict(mod='tomeu',clip='idle',t=.1,shapes={},cam=(.62,a,.0,'head'),size=(520,560),light=l,shade=s)) for l,s in (('day',False),('day',True),('gold',False),('cave',False)) for a in (.0,.6,-.6)],3),
 eyes=lambda:write('eyes_turned',[(f'left {y}, up {p}'+''.join(f', {k} {v}' for k,v in f.items() if k!='blink_r'),dict(mod='tomeu',clip='idle',t=.1,shapes=f,cam=(.26,.0,.0,'eyes'),size=(430,240),fov=17,eyes=(y,-p))) for y,p,f in ((0,0,{}),(30,0,{}),(-30,0,{}),(0,30,{}),(0,-30,{}),(15,-12,{}),(0,10,dict(wide=.4)),(0,20,dict(wide=1,brow_up=.4)),(0,-18,dict(blink_l=.3,blink_r=.3)))],3),
 sides=lambda:write('all_sides',[(f'{n} {round(d*57.3)}',dict(mod=m,clip='idle',t=2.,shapes={},cam=(2.95,d,.08,.84),size=(270,540))) for n,m in (('computer','tomeu'),('phone','tomeu_m')) for d in (0,.785,1.571,2.356,3.1416,-2.356,-1.571,-.785)],8),
 loops=lambda:write('clips_loops',clips('tomeu',LOOPS),8), gestures1=lambda:write('clips_gestures_1',clips('tomeu',('greet','point','shrug','think')),8), gestures2=lambda:write('clips_gestures_2',clips('tomeu',('laugh','offer','take','no')),8),
 phone_faces=lambda:write('phone_faces',faces('tomeu_m',[('at rest',{}),('open',dict(open=1)),('oo',dict(oo=1)),('ee',dict(ee=1)),('smile',dict(smile=1)),('blink',dict(blink_l=1,blink_r=1)),('brow_down',dict(brow_down=1)),('open .4 + ee .5',dict(open=.4,ee=.5))]),8),
 phone_clips=lambda:write('phone_clips',clips('tomeu_m',('talk','point','laugh')),8))
if __name__=='__main__':
    os.makedirs(A+'/look',exist_ok=True)
    for n in (sys.argv[1:] or J): J[n]()
