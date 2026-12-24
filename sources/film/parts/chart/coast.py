# coast and heights of the shown area in sheet coordinates (metres on the paper), written to land.npz.  ../fit/venv/bin/python -I parts/chart/coast.py
import numpy as np,cv2,sys,os
from scipy import ndimage as ni
F='/tmp/vedra/film'; Z=np.load(F+'/dem/z.npy'); H,W=Z.shape
LA0,LO0=38.8897,1.2240; MX,MY=111320*np.cos(np.radians(38.88)),110950.
START=np.array([-.030,-.200]); END=np.array([.008,.222]); VED=np.array([(1.1975-LO0)*MX,(38.8668-LA0)*MY])     # Cala d'Hort -> Es Vedra in metres east, north
d=END-START; SC=np.hypot(*VED)/np.hypot(*d); AZ=np.arctan2(VED[0],VED[1])-np.arctan2(d[0],d[1]); up=np.array([np.sin(AZ),np.cos(AZ)]); ri=np.array([np.sin(AZ+np.pi/2),np.cos(AZ+np.pi/2)])
def to_sheet(la,lo): v=np.stack([(np.asarray(lo)-LO0)*MX,(np.asarray(la)-LA0)*MY],-1); return START+np.stack([v@ri,v@up],-1)/SC
def grid(k=1.):
    """k = pixels per mm; row 0 = far edge (y=+.30)"""
    w,h=int(580*k),int(600*k); x=(np.arange(w)+.5)/k/1000-.29; y=.30-(np.arange(h)+.5)/k/1000; X,Y=np.meshgrid(x,y); dx,dy=(X-START[0])*SC,(Y-START[1])*SC; E=dx*ri[0]+dy*up[0]; N=dx*ri[1]+dy*up[1]; r=(39-(LA0+N/MY))*H-.5; c=(LO0+E/MX-1)*W-.5; return X,Y,r,c
if __name__=='__main__':
    print('up azimuth',np.degrees(AZ)%360,'scale 1:',round(SC)); X,Y,r,c=grid(2.); m=(Z>1.2).astype(np.float32); m=ni.gaussian_filter(m,.8); z=ni.gaussian_filter(np.maximum(Z,0),.7)
    M=ni.map_coordinates(m,[r,c],order=3,mode='nearest'); Q=ni.map_coordinates(z,[r,c],order=3,mode='nearest'); np.savez_compressed(F+'/parts/chart/land.npz',M=M.astype(np.float32),Q=Q.astype(np.float32)); print(M.shape,Q.max())
