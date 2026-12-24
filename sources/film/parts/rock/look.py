# quick look without Blender at the baked rock: python3 look.py az=100 el=17 e=9 out=rock_q [file=vedra.npz] [px=1336] [x0= x1= y0= y1= scale=]
import sys; sys.path.insert(0,'/tmp/vedra/film/parts/rock'); from tools import *
def look(az=104,el=17,e=17.,out='rock_q',x0=-380,x1=380,y0=-420,y1=20,scale=1.6,ss=2,px=1336.,file='vedra.npz',ex=1.,n=36,line=0):
    d=np.load(ME+file); W,T,C_,Hz=[],[],[],[]; o=0
    for k in [k[2:] for k in d.files if k.startswith('v_')]:
        q=d['q_'+k]; q=tri(q) if q.shape[1]==4 else q; W.append(d['v_'+k]); T.append(q+o); o+=len(W[-1]); C_.append((d['c_'+k]/255.)**2); Hz.append(d['h_'+k].astype(np.float32))
    W,T,al,hz=[np.concatenate(a) for a in (W,T,C_,Hz)]; N=normals(W,T); lamp=(dirv(az,el),np.array([1,.42,.18])*e); sunb=(dirv(11.4,3.3),np.array([1,.5,.2])*5.); E,ao=light(W,N,T,[lamp,sunb],int(n)); col=tone((E*al*(1-hz[:,3:])+hz[:,:3]*hz[:,3:])*ex); im,Z,I=picture(W,T,col,px,tuple(int(v) for v in (x0,x1,y0,y1)),int(ss))
    if line:
        G=game(); L_=G[0]['line']; u=np.linspace(-112,112,2000); X,Y,_=project(world(np.stack([u*2.725,u*0,np.interp(u,L_[:,0],L_[:,1])*382/157],1)),px); X=(X-x0).astype(int); Y=(Y-y0).astype(int); m=(X>=0)&(X<im.shape[1])&(Y>=0)&(Y<im.shape[0]); im[Y[m],X[m]]=[0,1,1]
    os.makedirs(F+'/test',exist_ok=True); save(im,F+f'/test/{out}.jpg',scale)
if __name__=='__main__': look(**{k:(v if k in ('out','file') else float(v)) for k,v in (x.split('=') for x in sys.argv[1:])})
