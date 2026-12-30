# poseview.py out.jpg clip t,t,... view[,view] [WxH] [cols] [shape:w,...] [nobowl]: dressed figure in moments of a clip. views: talk (upright phone, conversation camera), wide, front, side34, side34r, side, back, top
import sys; from kit import *; from tbase import lbs; import acts
VW=dict(close=((.16,-1.05,1.56),(.0,-.10,1.455),25),close3=((-.62,-.86,1.53),(.0,-.08,1.45),25),neck=((.18,-.95,1.42),(.0,-.10,1.26),20),neckb=((.35,.95,1.55),(.0,.0,1.33),22),bun=((.75,.55,1.75),(.0,.0,1.56),13),bunf=((.45,-1.,1.72),(.0,.0,1.56),13),apr=((.35,-1.1,1.10),(.0,-.14,.98),26),hipl=((1.0,-.75,1.10),(.08,-.12,1.02),26),phone=((.30,-1.36,1.62),(.00,-.12,1.415),41),pc=((.50,-1.30,1.60),(.17,-.12,1.43),28),talk=((-.34,-1.36,1.66),(0,-.05,1.44),37),talkl=((.34,-1.36,1.66),(0,-.05,1.44),37),wide=((-.45,-1.75,1.62),(0,-.10,1.20),45),front=((0,-2.6,1.25),(0,-.08,1.12),30),side34=((1.7,-1.8,1.3),(0,-.12,1.10),30),side34r=((-1.7,-1.8,1.3),(0,-.12,1.10),30),side=((2.6,-.12,1.2),(0,-.12,1.10),30),sider=((-2.6,-.12,1.2),(0,-.12,1.10),30),back=((.6,2.5,1.4),(0,-.05,1.10),30),top=((-.3,-1.2,2.3),(0,-.35,1.05),34),full=((.8,-2.9,1.2),(0,-.08,.80),34))
a=[q for q in sys.argv[1:] if q!='nobowl']; out,clip,ts,vs=a[:4]; sz=tuple(int(v) for v in a[4].split('x')) if len(a)>4 else (330,560); cols=int(a[5]) if len(a)>5 else 8; sh={k:float(v) for k,v in (q.split(':') for q in a[6].split(','))} if len(a)>6 and a[6] else {}
sk=acts.Skel.stored(A+'/wip/rig.npz'); T_,fn=acts.CLIPS[clip]; NM='blink_l blink_r squint wide brow_up brow_down brow_sad open ee oo mbp fv smile frown'.split(); sfx=os.environ.get('SFX','')
P=[]
for n in ['skin','eyes','hair','lashes','teeth','clothes','bowl','ladle']:
    if n in ('bowl','ladle') and ('nobowl' in sys.argv or (clip!='idle' and n=='ladle')): continue
    f=n+sfx if os.path.exists(A+f'/wip/part_{n}{sfx}.npz') else n; q=load_part(f); q['V0']=q['V'].copy()
    if 'D' in q: 
        for k,w in sh.items(): q['V0']+=q['D'][NM.index(k)]*w
        if 'DN' in q and sh and 'nodn' not in os.environ: q['NC']=nrm(q['NC']+sum(q['DN'][NM.index(k)][q['T']]*w for k,w in sh.items()))
    if n in ('clothes','bowl','ladle') and not os.path.exists(A+'/tex/cloth.png'): q['mat']=dict(q['mat']); q['mat'].pop('tex',None); q['mat'].pop('ntex',None); q['mat']['color']=(.75,.68,.55) if n=='clothes' else (.6,.36,.2)
    P.append(q)
def nrms(q,M): t=np.einsum('ij,jkl->ikl',q['W'].astype('f8'),M); return nrm(np.einsum('nckl,ncl->nck',t[q['T']][:,:,:3,:3],q['NC'].astype('f8')))
ims=[]
for v in vs.split(','):
    for t in ts.split(','):
        M=acts.mats(sk,fn(sk,float(t))); R=[]
        for q in P: r=dict(q); r['V']=lbs(q['V0'],q['W'].astype('f8'),M); r['NC']=nrms(q,M); R.append(r)
        e,g,f=VW[v]; ims.append(render(R,np.array(e),np.array(g),f,sz,sun=(-.5,-.75,.55)))
sheet(ims,cols,out)
