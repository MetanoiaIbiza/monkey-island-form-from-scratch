# style.py : measures shared by several pieces of Bruno. angles in radians round the axis C0 of the skull: 0 = front, + = his left
import numpy as np
C0=np.array([0,-.050])
rim=lambda an:1.785+.017*np.cos(an)+.007*np.sin(an)                    # lower edge of the beret (height)
def ring(b,an,z,far=.3):
    """distance of the skin from the axis C0 at angle an and height z (rays from outside)"""
    an,z=np.broadcast_arrays(np.asarray(an,float),np.asarray(z,float)); D=np.stack([np.sin(an),-np.cos(an),0*an],-1).reshape(-1,3); O=np.stack([C0[0]+0*an,C0[1]+0*an,z],-1).reshape(-1,3); H,F=b.ray(O+D*far,-D,far); return np.where(F>=0,far-H,.05).reshape(an.shape),D.reshape(an.shape+(3,))
# brow lines on head A (mm): x and height of the middle line, half thickness over the relative length. key 1 = his left (raised a little), -1 = his right
BROW={1:([8.5,14,20,28,35,41,46,49.5,52],[1706.6,1708.0,1709.4,1710.8,1711.6,1711.4,1709.8,1707.6,1705.6]),-1:([5.8,12,18,26,33,38,42.5,46,49],[1705.2,1706.6,1707.8,1708.7,1709.0,1708.5,1707.0,1704.8,1702.4])}; BTH=([0,.12,.25,.43,.58,.71,.82,.92,1],[2.4,3.1,3.35,3.2,2.9,2.5,2.0,1.3,.7])
