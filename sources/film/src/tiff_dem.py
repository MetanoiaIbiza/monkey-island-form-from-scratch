# plain reader for the Copernicus tile (tiled, deflate, floating point predictor) -> dem/z.npy (metres, row 0 = 39.0 N, column 0 = 1.0 E)
import struct,zlib,numpy as np
b=open('dem/ibiza.tif','rb').read(); e='<' if b[:2]==b'II' else '>'; o=struct.unpack(e+'I',b[4:8])[0]; n=struct.unpack(e+'H',b[o:o+2])[0]; T={}
sz={1:1,2:1,3:2,4:4,5:8,11:4,12:8}; ft={3:'H',4:'I',12:'d',11:'f'}
for k in range(n):
    t,ty,c,v=struct.unpack(e+'HHI4s',b[o+2+k*12:o+14+k*12]); s=sz.get(ty,1)*c; d=v[:s] if s<=4 else b[struct.unpack(e+'I',v)[0]:][:s]; T[t]=struct.unpack(e+str(c)+ft[ty],d) if ty in ft else d
W,H,tw,th=T[256][0],T[257][0],T[322][0],T[323][0]; print('size',W,H,'tile',tw,th,'comp',T[259],'pred',T.get(317),'scale',T.get(33550),'tie',T.get(33922))
Z=np.zeros((H,W),np.float32); nx=(W+tw-1)//tw
for i,(off,cnt) in enumerate(zip(T[324],T[325])):
    r=zlib.decompress(b[off:off+cnt]); a=np.frombuffer(r,np.uint8).reshape(th,tw*4).copy()
    if T.get(317,(1,))[0]==3: a=np.cumsum(a,1,dtype=np.uint8).reshape(th,4,tw).transpose(0,2,1)[:,:,::-1].copy().view('<f4').reshape(th,tw)
    else: a=a.view('<f4').reshape(th,tw)
    y,x=(i//nx)*th,(i%nx)*tw; Z[y:y+th,x:x+tw]=a[:H-y,:W-x]
np.save('dem/z.npy',Z); i0,i1,j0,j1=int(.115*H),int(.148*H),int(.18*W),int(.225*W); z=Z[i0:i1,j0:j1]; k=np.unravel_index(z.argmax(),z.shape); print('Vedra peak',z.max(),'m at',39-(i0+k[0])/H,1+(j0+k[1])/W); print('Ibiza max',Z.max())
