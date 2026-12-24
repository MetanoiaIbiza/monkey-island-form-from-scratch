# where the sun stands in the master picture (0..1 from the left and from the top) at every half second, read from src/shot.py: python3 suntable.py   -> paste into intro.js (SUN)
import re,math,types,sys,numpy as np
src=open('/tmp/vedra/film/src/shot.py').read(); src=src[:src.index('# ---------------- stand-ins')]; src='\n'.join(l for l in src.split('\n') if not l.startswith('import sys;') and not l.startswith('import importlib'))
g={'np':np,'math':math}; src=src[:src.index('def set_cam')]; exec(src,g); cam_at=g['cam_at']; OW,OH,PW=g['OW'],g['OH'],g['PW']; a,e=math.radians(g['SUN_AZ']),math.radians(g['SUN_EL'])
def sun(t,az=a,el=e):
    p=cam_at(t); pi,ya=math.radians(p[4]),math.radians(p[5]); d=np.array([math.sin(az)*math.cos(el),math.cos(az)*math.cos(el),math.sin(el)]); f=np.array([math.sin(ya)*math.cos(pi),math.cos(ya)*math.cos(pi),math.sin(pi)]); r=np.array([math.cos(ya),-math.sin(ya),0]); u=np.cross(r,f); hw=math.tan(math.radians(p[6])/2)*OW/PW; hh=hw*OH/OW; z=d@f
    return (.5+.5*(d@r)/z/hw,.5-.5*(d@u)/z/hh) if z>.05 else None
print([[t/2]+[round(float(v),3) for v in sun(t/2)] for t in range(0,25) if sun(t/2)])
for t in (0,4.1,5.3,8,10,12): print(t,sun(t) and tuple(round(float(v),3) for v in sun(t)),'gate l',g['gate']('l',t),g['gate']('p',t))
