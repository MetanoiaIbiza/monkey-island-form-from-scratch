# film.py '#ffbd7a' ...     what a colour of game/gfx/looks.js becomes on the screen after exposure, film curve and grade (the same formulas as in game/gfx/grade.js)
import numpy as np, sys
def s2l(c): c=np.asarray(c,float); return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def l2s(c): c=np.clip(c,0,None); return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
def hx(h): h=h.lstrip('#'); return np.array([int(h[i:i+2],16)/255 for i in (0,2,4)])
W=np.array([.3,.5,.2])
def film(x):
    d=(x@W)[...,None]; x=d+(x-d)*.84; x=x*(x+.0421)/(x*(.9283*x+.3431)+.09435); return np.clip((x-.16*(x@W)[...,None])/.84,0,1)
def ss(a,b,x): k=np.clip((x-a)/(b-a),0,1); return k*k*(3-2*k)
def grade(hdr,ex=.66,sat=1.06,con=.22,sh=(.92,.98,1.1),hi=(1.04,1,.93)):
    c=np.sqrt(film(np.clip(hdr,0,500)*ex)); l=(c@np.array([.299,.587,.114]))[...,None]; H=c.max(-1,keepdims=True); k=(H-c.min(-1,keepdims=True))/(H+.001)
    c=l+(c-l)*sat*(1.12-.12*k-.34*k**3); h=ss(.3,.95,l); m=ss(0,.55,l); c=c*(1+(np.array(hi)-1)*h)*(np.array(sh)+(1-np.array(sh))*m)
    c=np.clip(c,0,1); c=c+(c*c*(3-2*c)-c)*con; return c*c
def show(h,**k): v=l2s(grade(s2l(hx(h))[None],**k))[0]; return '#%02x%02x%02x'%tuple(int(round(x*255)) for x in v)
if __name__=='__main__':
    for h in sys.argv[1:]: print(h,'->',show(h))
