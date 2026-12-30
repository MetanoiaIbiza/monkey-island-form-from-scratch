# palmat.py : where the open right palm lies in the axes of the bone hand_r (for a thing the game puts there), and when it looks up in offer and take
import json; from tbase import *; import acts
j=json.load(open(A+'/out/pepa.gltf.json')); N=j['nodes']; up={c:i for i,n in enumerate(N) for c in n.get('children',[])}
def loc(n):
    if 'matrix' in n: return np.array(n['matrix'],float).reshape(4,4).T
    x,y,z,w=n.get('rotation',(0,0,0,1)); R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]); M=np.eye(4); M[:3,:3]=R*np.array(n.get('scale',(1,1,1)),float); M[:3,3]=n.get('translation',(0,0,0)); return M
i=next(i for i,n in enumerate(N) if n.get('name')=='hand_r'); W_=loc(N[i])
while i in up: i=up[i]; W_=loc(N[i])@W_
I=np.linalg.inv(W_)
g=lambda v:np.array([v[0],v[2],-v[1]]); B=load(); S_=acts.Skel.stored(A+'/wip/rig.npz'); f,n,a=acts.palm(S_,'r'); c=S_.P0['hand_r']+(S_.P0['middle_01_r']-S_.P0['hand_r'])*.62; Q=np.load(A+'/wip/skin_hi.npz'); V=Q['V']; q=V-c; k=(np.linalg.norm(q-np.outer(q@n,n),axis=1)<.012)&(q@n>0)&(q@n<.05); h=np.median((q@n)[k]); p=c+n*h
print('palm (surface) in the axes of hand_r',(I@np.r_[g(p),1])[:3].round(4),'palm looks along',(I[:3,:3]@g(n)).round(2),'fingers along',(I[:3,:3]@g(f)).round(2),'determinant',round(float(np.linalg.det(I[:3,:3])),3))
for cl in ('offer','take'):
    T,fn=acts.CLIPS[cl]; r=[]
    for t in np.arange(0,T+.01,.1): M=acts.mats(S_,fn(S_,float(t))); i=B.bi['hand_r']; r.append((round(float(t),1),round(float((M[i][:3,:3]@n)[2]),2),*(g(M[i][:3,:3]@p+M[i][:3,3]).round(3))))
    print(cl,'time, palm up (1 = straight up), place of the palm (left, up, front)'); print(r)
