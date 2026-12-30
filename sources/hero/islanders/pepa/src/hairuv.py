# hairuv.py : what lies where in tex/hair.png (1024 x 512; x0,y0,x1,y1 in pixels, y down). cap and coil are closed areas, the others are cut-out strands
W,H=1024,512
REG=dict(cap=(0,0,320,512),coil=(322,0,442,512),s0=(446,2,510,510),s1=(514,2,570,510),s2=(574,2,626,510),g0=(630,2,682,510),w0=(686,2,722,510),w1=(726,2,756,510),c0=(760,2,800,510),c1=(804,2,838,510),
 h0=(842,2,900,170),h1=(904,2,962,170),h2=(966,2,1022,170),h3=(842,174,900,342),b0=(904,174,942,300),b1=(946,174,984,300),b2=(988,174,1022,300),dark=(904,304,1022,342))
def uv(name,u,v,pad=1.0):
    """u,v 0..1 inside a region (v = 0 at the root) -> picture coordinates"""
    import numpy as np; x0,y0,x1,y1=REG[name]; return np.stack([(x0+pad+np.asarray(u,float)*(x1-x0-2*pad))/W,1-(y1-pad-np.asarray(v,float)*(y1-y0-2*pad))/H],-1)
