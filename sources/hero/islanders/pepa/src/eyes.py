# eyes.py : eyeball = clean part of a sphere (up to about 100 degrees from the line of sight, so it can turn by 30 degrees without showing its edge). the cornea is only in the normals, so the ball turns round its true centre.
import numpy as np
IRIS=5.85e-3      # iris radius in metres (set by the caller for the size of the head)
KS=(0,.32,.68,1.0,1.32,2.0,2.8,3.6,4.2); K1,F1,F2,KM=2.0,.30,.60,4.2      # ring positions in iris radii; the picture gives the iris .30 of the half width, the back of the ball is squeezed into the border
def fuv(k): k=np.asarray(k,float); return np.where(k<=K1,k*F1,F2+(k-K1)/(KM-K1)*(1-F2))
def finv(f): f=np.asarray(f,float); return np.where(f<=F2,f/F1,K1+(f-F2)/(1-F2)*(KM-K1))
def eyeball(c,r,gaze=(0,-1,0),seg=16,rings=KS,cornea=1.6):
    g=np.array(gaze,'f8'); g/=np.linalg.norm(g); up=np.array([0,0,1.]); right=np.cross(up,g); right/=np.linalg.norm(right); up=np.cross(g,right); V=[];N=[];UV=[]; ai=np.arcsin(IRIS/r)
    for k in rings:
        n=1 if k==0 else seg
        for s in range(n):
            t=2*np.pi*(s+.5)/seg; e=np.cos(t)*right+np.sin(t)*up; a=ai*k; b=a*np.interp(k,[0,.7,1.0,1.32],[cornea,cornea,1+(cornea-1)*.55,1]); V.append(np.array(c)+(np.cos(a)*g+np.sin(a)*e)*r); N.append(np.cos(b)*g+np.sin(b)*e); f=float(fuv(k)); UV.append((.5-.5*f*np.cos(t),.5+.5*f*np.sin(t)))
    F=[(0,1+(s+1)%seg,1+s) for s in range(seg)]
    for j in range(1,len(rings)-1):
        a=1+(j-1)*seg; b=a+seg
        for s in range(seg): q=(s+1)%seg; F+=[(a+s,a+q,b+q),(a+s,b+q,b+s)]
    V,N,UV,F=map(np.array,(V,N,UV,F)); fl=(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])*(V[F].mean(1)-np.array(c))).sum(1)<0; F[fl]=F[fl][:,::-1]; return V,F,UV,N
