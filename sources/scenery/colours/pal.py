# pal.py '#ffcf90' ... [ex=.66] [sat=1.06] [con=.22] [sh=.94,.99,1.07] [hi=1.04,1,.93]     the way back: wanted colour on the screen -> colour for game/gfx/looks.js,
# as a painter's hex, with a factor where the light has to be brighter than white. ex, sat, con, sh, hi: exposure, sat, contrast, shTint, hiTint of that look
import numpy as np, sys
from film import *
def solve(target,**k):
    t=hx(target); x=s2l(t)*1.2+.01
    for it in range(3000):
        out=l2s(grade(x[None],**k))[0]; e=t-out; x=np.clip(x*np.exp(np.clip(e*2.2,-.2,.2)),1e-4,6)
        if np.abs(e).max()<.002: break
    g=max(1,x.max()); h=l2s(x/g); return '#%02x%02x%02x'%tuple(int(round(np.clip(v,0,1)*255)) for v in h), round(float(g),2), '#%02x%02x%02x'%tuple(int(round(v*255)) for v in out)
if __name__=='__main__':
    kw={}
    for a in sys.argv[1:]:
        if a.startswith('sh=') or a.startswith('hi='): kw[a[:2]]=tuple(float(v) for v in a[3:].split(',')); continue
        if '=' in a: k,v=a.split('='); kw[k]=float(v); continue
        h,g,o=solve(a,**kw); print(a,'->',h,g if g>1 else '', '' if o==a else 'gives '+o)
