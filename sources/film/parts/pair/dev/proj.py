# where things are in the picture: p gate coordinates (0..1) and size of a pixel, without Blender
import re,math,numpy as np
src=open('/tmp/vedra/film/src/shot.py').read(); ns=dict(np=np,math=math); 
a=src.index('FPS,T0,LOOP'); b=src.index('def gate('); exec(src[a:b],ns)
OW,OH,PW=ns['OW'],ns['OH'],ns['PW']; TOP=ns['TOP']
def proj(t,P):
    p=ns['cam_at'](t); loc=np.array([p[1],p[2],TOP+p[3]]); pi,ya=np.radians(p[4]),np.radians(p[5]); d=np.array([math.sin(ya)*math.cos(pi),math.cos(ya)*math.cos(pi),math.sin(pi)]); r=np.array([math.cos(ya),-math.sin(ya),0]); u=np.cross(r,d); f=PW/2/math.tan(math.radians(p[6])/2)
    q=np.asarray(P,float)-loc; z=q@d; return np.stack([OW/2+f*(q@r)/z,OH/2-f*(q@u)/z,z],-1),f/z,p
if __name__=='__main__':
    for t in (7.0,7.6,8,8.3,8.6,9,9.4,9.8,10,10.3,10.6,11,11.4,12):
        P=[[-.05,-.12,6.78],[-.05,-.30,6.1],[-.42,-.30,7.72],[-.47,-.30,6.9],[-.33,-.30,6.05]]; q,s,p=proj(t,P); x0=(OW-PW)/2; print(t,'cam',p[1:4].round(2),'pitch',p[4].round(1),'yaw',p[5].round(1),'foc',p[7].round(1),'f',p[8].round(1),' | dog head x_p %.2f y %.2f z %.2f px/mm %.2f | dog base y %.2f | person head x_p %.2f y %.2f | hip x_p %.2f | foot y %.2f'%((q[0,0]-x0)/PW,q[0,1]/OH,q[0,2],s[0]/1000,q[1,1]/OH,(q[2,0]-x0)/PW,q[2,1]/OH,(q[3,0]-x0)/PW,q[4,1]/OH))
