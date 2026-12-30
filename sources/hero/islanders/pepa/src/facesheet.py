# facesheet.py out.jpg [view] [WxH] [lo] : all 14 shapes and the mixtures on the finished meshes with the own renderer (no browser)
from headview import *
LO_='_lo' if 'lo' in sys.argv else ''; a=[q for q in sys.argv if q!='lo']; v=a[2] if len(a)>2 else 'front'; sz=tuple(int(q) for q in a[3].split('x')) if len(a)>3 else (300,340); NM='blink_l blink_r squint wide brow_up brow_down brow_sad open ee oo mbp fv smile frown'.split()
L=[('rest',{})]+[(s,{s:1.}) for s in NM]+[('open .5 oo .6',dict(open=.5,oo=.6)),('open .4 ee .5',dict(open=.4,ee=.5)),('smile .5 open .4',dict(smile=.5,open=.4)),('blink brow_up',dict(blink_l=1,blink_r=1,brow_up=1)),('blink .5',dict(blink_l=.5,blink_r=.5)),('wink smile .7',dict(blink_l=1,smile=.7))]
Q=[load_part(n+LO_) for n in ('skin','eyes','lashes','teeth','hair')]
def face(w):
    P=[]
    for q in Q:
        p=dict(q)
        if 'D' in q and w: p['V']=q['V']+sum(q['D'][NM.index(k)]*b for k,b in w.items())
        if 'DN' in q and w: p['NC']=nrm(q['NC']+sum(q['DN'][NM.index(k)][q['T']]*b for k,b in w.items()))
        P.append(p)
    return P
if __name__=='__main__': d,t,f=Vw[v]; d=nrm(np.array(d,float)); sheet([render(face(w),np.array(t)+d*1.05,np.array(t),f*.92,sz,sun=(-.5,-.75,.55)) for _,w in L],7,a[1])
