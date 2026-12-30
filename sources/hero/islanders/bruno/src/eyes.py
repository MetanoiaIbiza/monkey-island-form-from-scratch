# eyes.py : eyeball as a clean part of a sphere (100 degrees round the gaze axis, so it can turn 30 degrees to every side), slight dome of the cornea.
# picture: round, centre = pupil, the iris takes the inner half of the radius, the white the outer half. both eyes share it (nose side = u<.5)
import numpy as np, math
IRIS=6.55e-3; AMAX=math.radians(100)            # iris radius on this ball (m), cover
def rho(a,ai): return np.where(a<ai,.5*a/ai,.5+.5*(a-ai)/(AMAX-ai))        # angle from the gaze axis -> radius in the picture (0..1)
def eyeball(c,r,gaze=(0,-1,0),seg=18,light=False,dome=.5e-3):
    c=np.array(c,'f8'); g=np.array(gaze,'f8'); g/=np.linalg.norm(g); up=np.array([0,0,1.]); right=np.cross(up,g); right/=np.linalg.norm(right); up=np.cross(g,right); ai=math.asin(IRIS/r); sx=1. if c[0]>0 else -1.
    R=[0,.40*ai,.80*ai,1.06*ai]+[math.radians(q) for q in ((36,50,66,82,100) if not light else (42,64,100))]; V,UV=[],[]
    for a in R:
        n=1 if a==0 else seg; h=dome*max(0,1-(a/(1.10*ai))**2)**.8 if a<1.10*ai else 0
        for s in range(n):
            t=2*np.pi*(s+.5)/seg; d=np.cos(a)*g+np.sin(a)*(np.cos(t)*right+np.sin(t)*up); V.append(c+d*(r+h)); q=.5*float(rho(a,ai)); x=np.cos(t)*(right[0]*sx); UV.append((.5+q*x/abs(right[0]),.5+q*np.sin(t)))
    F=[(0,1+(s+1)%seg,1+s) for s in range(seg)]
    for j in range(1,len(R)-1):
        a=1+(j-1)*seg; b=a+seg
        for s in range(seg): s2=(s+1)%seg; F+=[(a+s,a+s2,b+s2),(a+s,b+s2,b+s)]
    V,UV,F=np.array(V),np.array(UV),np.array(F); a,b,d=V[F[:,0]],V[F[:,1]],V[F[:,2]]; fl=(np.cross(b-a,d-a)*(V[F].mean(1)-c)).sum(1)<0; F[fl]=F[fl][:,::-1]
    N=V-c; N/=np.linalg.norm(N,axis=1,keepdims=True); k=np.arange(len(V)); ring=np.r_[0,1+(k[1:]-1)//seg]; m=(ring>=1)&(ring<=3); tilt=np.r_[0,.10,.16,.10,np.zeros(len(R))][ring]; ax=N-(N@g)[:,None]*g; ax/=np.maximum(np.linalg.norm(ax,axis=1,keepdims=True),1e-9); N=N+ax*tilt[:,None]*m[:,None]; N/=np.linalg.norm(N,axis=1,keepdims=True); return V,F,UV,N
