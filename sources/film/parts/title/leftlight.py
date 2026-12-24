# light from the left without another rendering, for wide windows (there the sun stands left below the title): leftlight.py (about 10 s)
# The lamps are far away, so the brightness of the gold depends almost only on the slope of the surface. The rendered passes "key" and "sun" (light from the right) give a table slope -> brightness;
# the same table read at the mirrored slope is the light from the left. Scratches, dirt and shadows come from the calm "front" pass. Writes work/r_<part>_keyl.npy and r_<part>_sunl.npy.
import sys,os; T=os.path.dirname(os.path.abspath(__file__)); import numpy as np
from scipy import ndimage as nd
N=72; LIM=1.6      # bins, largest slope
def slopes(lang,part):
    r=np.load(f'{T}/work/relief_{lang}.npz'); k=float(r['k']); s=float(r['scale']); h=(r['h1'] if part=='big' else r['h2']).astype(np.float32); gy,gx=np.gradient(nd.gaussian_filter(h,.8)); H,W=h.shape; hh,ww=int(H/s),int(W/s)
    # the camera looks from a little below: higher parts are shifted up in the picture (render3d.py: dist 95, low 26, side 4 units of 1/100)
    Y,X=np.mgrid[0:hh,0:ww].astype(np.float32); X=(X+.5)*s-.5; Y=(Y+.5)*s-.5; U=1/100./k; x,y=X.copy(),Y.copy()
    for _ in range(4):
        z=nd.map_coordinates(h,[y,x],order=1,mode='nearest')*U; cx=(X-W/2)*U-4; cy=26+(H/2-Y)*U; x=X-cx*z/95/U; y=Y+cy*z/95/U
    f=lambda a:nd.map_coordinates(a,[y,x],order=1,mode='nearest'); return f(gx),f(gy),f(h)
CX=np.linspace(.06,.94,7); SG=.11      # the lamps are not infinitely far: seven tables from left to right
def table(gx,gy,v,m):
    X=np.broadcast_to((np.arange(gx.shape[1])+.5)/gx.shape[1],gx.shape)[m]; b=np.clip(((gy[m]/LIM+1)*.5*N).astype(int),0,N-1)*N+np.clip(((gx[m]/LIM+1)*.5*N).astype(int),0,N-1); V=v[m]; out=[]
    for c in CX:
        q=np.exp(-.5*((X-c)/SG)**2); w=np.bincount(b,q,N*N).reshape(N,N); t=[np.bincount(b,q*V[:,k],N*N).reshape(N,N) for k in range(3)]; g=lambda a:nd.gaussian_filter(a,1.)+2e-2*nd.gaussian_filter(a,2.5)+1e-4*nd.gaussian_filter(a,8); d=g(w)+1e-9; out.append(np.stack([g(a)/d for a in t],-1))
    return out
def read(t,gx,gy,mirror=False):
    """brightness for every point; mirror: the same lamps on the other side = mirrored slope at the mirrored place"""
    X=np.broadcast_to((np.arange(gx.shape[1])+.5)/gx.shape[1],gx.shape); X=1-X if mirror else X; a=-gx if mirror else gx; p=[np.clip((gy/LIM+1)*.5*N-.5,0,N-1),np.clip((a/LIM+1)*.5*N-.5,0,N-1)]; o=0; W=0
    for c,tc in zip(CX,t): q=np.exp(-.5*((X-c)/SG)**2); W=W+q; o=o+q[...,None]*np.stack([nd.map_coordinates(tc[...,k],p,order=1,mode='nearest') for k in range(3)],-1)
    return o/W[...,None]
def run(lang,part):
    n='big' if part=='big' else f'small_{lang}'; gx,gy,h=slopes(lang,part); fr=np.load(f'{T}/work/r_{n}_front.npy'); m=(fr[...,3]>.995)&(h>.5); g=fr[...,:3].mean(-1)/np.maximum(read(table(gx,gy,fr[...,:3],m),gx,gy).mean(-1),1e-4); det=np.clip(g,.3,2.)[...,None]**.25
    for l in ('key','sun'):
        v=np.load(f'{T}/work/r_{n}_{l}.npy'); t=table(gx,gy,v[...,:3],m); o=v.copy(); L=read(t,gx,gy,True)*det*fr[...,3:4]; e=nd.gaussian_filter(m.astype(np.float32),.6)[...,None]; mean=v[...,:3][m].mean(0); o[...,:3]=L*e+(1-e)*np.minimum(v[...,:3],mean*fr[...,3:4]*.8); np.save(f'{T}/work/r_{n}_{l}l.npy',o.astype(np.float32))
        chk=read(t,gx,gy); d=v[...,:3][m]; print(n,l,'tables explain',round(float(1-((chk[m]-d)**2).mean()/((d-d.mean(0))**2).mean()),3),'mean right',np.round(d.mean(0),3),'left',np.round(o[...,:3][m].mean(0),3))
if __name__=='__main__': run('en','big')      # the large letters are the same in both languages
