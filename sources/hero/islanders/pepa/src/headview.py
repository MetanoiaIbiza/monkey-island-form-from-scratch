# headview.py out.jpg view[,view] [shape:weight,...|rest] [WxH] [parts,..] : the full resolution head with the painted skin and the head parts that exist. views: front side34 side34r side sider back low high eye mouth
import sys; from kit import *
Vw=dict(corner2=((.80,-.60,.02),(.026,-.130,1.437),1.5),above=((.25,-.90,.36),(.006,-.14,1.432),1.9),below=((.2,-.95,-.25),(.006,-.14,1.432),1.9),seam=((.05,-1,.02),(.006,-.14,1.432),1.9),corner=((.55,-.83,.02),(.024,-.135,1.436),1.5),curl=((.75,-.68,.05),(.070,-.075,1.455),6.5),curlf=((.25,-1,.02),(.070,-.075,1.455),6.5),nape=((.35,1.,.05),(.02,.03,1.42),8),hl=((.12,-1,.18),(.010,-.13,1.555),6.2),hls=((.75,-.62,.10),(.055,-.085,1.52),7.5),front=((0,-1.,.03),(0,-.10,1.475),15),side34=((.62,-.78,.05),(0,-.07,1.475),15.5),side34r=((-.62,-.78,.05),(0,-.07,1.475),15.5),side=((1.,-.02,.03),(0,-.04,1.475),16.5),sider=((-1.,-.02,.03),(0,-.04,1.475),16.5),back=((.25,1.,.12),(0,-.03,1.48),17),back34=((.8,.62,.15),(0,-.03,1.48),17),low=((.15,-1,-.30),(0,-.10,1.47),15),high=((.3,-.9,.5),(0,-.08,1.49),16),eye=((.05,-1,.02),(.030,-.13,1.490),4.6),eyes=((0,-1,.02),(0,-.13,1.490),7),mouth=((.1,-1,.02),(0,-.14,1.432),5.5),bust=((.35,-1.25,.12),(0,-.04,1.36),24))
def shaped(w):
    if not w: return 0
    s=np.load(A+'/wip/shapes.npz'); n=list(s['names']); return sum(s['D'][n.index(k)]*v for k,v in w.items())
def parts(w={},names=('teeth','eyes','lashes','brows','hair','hoops'),nm=False,skin=True):
    H=np.load(A+'/wip/skin_hi.npz'); D=shaped(w); V=H['V']+(D[H['src']] if w else 0); P=[dict(V=V,T=H['T'],TU=H['TU'],NC=vnorm(V,H['T'])[H['T']],mat=dict(tex='skin.png',rough=.55))] if skin else []
    for k in names:
        if os.path.exists(A+f'/wip/part_{k}.npz'):
            q=np.load(A+f'/wip/part_{k}.npz',allow_pickle=True); p=load_part(k); 
            if w and 'D' in q.files: s=list(np.load(A+'/wip/shapes.npz')['names']); p['V']=p['V']+sum(q['D'][s.index(a)]*b for a,b in w.items())
            P.append(p)
    return P
if __name__=='__main__':
    a=sys.argv; w={} if len(a)<4 or a[3]=='rest' else {k.split(':')[0]:float(k.split(':')[1]) for k in a[3].split(',')}; sz=tuple(int(v) for v in a[4].split('x')) if len(a)>4 else (520,600); ns=a[5].split(',') if len(a)>5 else ('teeth','eyes','lashes','brows','hair','hoops'); P=parts(w,ns); ims=[]
    for v in a[2].split(','): d,t,f=Vw[v]; d=nrm(np.array(d,float)); ims.append(render(P,np.array(t)+d*1.05,np.array(t),f,sz,sun=tuple(float(q) for q in os.environ.get('SUN','-.5,-.75,.55').split(','))))
    sheet(ims,min(len(ims),int(os.environ.get('COLS','4'))),a[1])
