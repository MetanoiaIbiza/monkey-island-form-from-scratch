import numpy as np
def read(fn):
    b=open(fn,'rb').read(); i=b.index(b'\n\n')+2; j=b.index(b'\n',i); _,h,_,w=b[i:j].split(); h,w=int(h),int(w); a=np.frombuffer(b,np.uint8,offset=j+1); out=np.zeros((h,4,w),np.uint8); p=0
    a=bytes(a)
    for y in range(h):
        assert a[p]==2 and a[p+1]==2; p+=4
        for c in range(4):
            x=0; row=out[y,c]
            while x<w:
                n=a[p]; p+=1
                if n>128: n-=128; row[x:x+n]=a[p]; p+=1
                else: row[x:x+n]=np.frombuffer(a,np.uint8,n,p); p+=n
                x+=n
    o=out.transpose(0,2,1).astype(np.float32); return o[...,:3]*(np.exp2(o[...,3:]-136))
