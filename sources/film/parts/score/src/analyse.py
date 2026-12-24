# measures every sample: true pitch (Hz, midi, cents off), onset, level, attack time. Result: samples.json
import sys,os,re,json,glob,time
import numpy as np, soundfile as sf
from scipy.signal import butter,sosfilt,get_window
R='/tmp/vedra/film/parts/score/smp'
def f0_of(x,sr,fmin=25.,fmax=5000.):
    """autocorrelation for the octave, then the strongest harmonics for the fine value"""
    n=len(x); 
    if n<2048: return 0.,0.
    x=x-x.mean(); w=get_window('hann',n); N=1<<int(np.ceil(np.log2(2*n))); X=np.fft.rfft(x*w,N); ac=np.fft.irfft(np.abs(X)**2,N)[:n]; wc=np.fft.irfft(np.abs(np.fft.rfft(w,N))**2,N)[:n]; ac=ac/np.maximum(wc,wc[0]*.02); ac/=ac[0]+1e-20
    lo=max(2,int(sr/fmax)); hi=min(n//2,int(sr/fmin)); 
    if hi<=lo+3: return 0.,0.
    a=ac[lo:hi]; pk=np.flatnonzero((a[1:-1]>a[:-2])&(a[1:-1]>=a[2:]))+1
    if not len(pk): return 0.,0.
    best=a[pk].max(); c=pk[a[pk]>best-.06*abs(best)][0]; i=c+lo; d=(ac[i-1]-ac[i+1])/(2*(ac[i-1]-2*ac[i]+ac[i+1])+1e-20); f=sr/(i+d); conf=float(ac[i])
    M=np.abs(X); df=sr/N; num=den=0.
    for k in range(1,9):
        g=f*k
        if g>sr*.42: break
        a0,a1=int(g*.985/df),int(g*1.015/df)+2
        if a1>=len(M)-1 or a1-a0<3: continue
        j=a0+int(np.argmax(M[a0:a1])); 
        if j<=0 or j>=len(M)-1: continue
        l0,l1,l2=np.log(M[j-1]+1e-20),np.log(M[j]+1e-20),np.log(M[j+1]+1e-20); q=(l0-l2)/(2*(l0-2*l1+l2)+1e-20); fk=(j+np.clip(q,-1,1))*df/k; wt=M[j]/k**.5; num+=wt*fk; den+=wt
    return (num/den if den else f),conf
NAME={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
def nominal(p):
    b=os.path.basename(p); m=re.findall(r'(?:^|[_ ])([A-G]#?)(-?\d)(?=[_.])',b); 
    if not m: return None
    n,o=m[-1] if len(m)>1 and 'Strumstick' not in b else m[0]; return NAME[n[0]]+('#' in n)+12*(int(o)+1)
def one(p):
    x,sr=sf.read(p,dtype='float32',always_2d=True); m=x.mean(1); n=len(m)
    e=np.sqrt(np.convolve(m**2,np.ones(int(sr*.004))/int(sr*.004),'same')+1e-14); pk=e.max(); on=int(np.argmax(e>pk*.03)); on=max(0,on-int(sr*.002)); ip=int(np.argmax(e>pk*.7)); 
    pc=bool(re.search(r'Harp|guitar|Glock|glock|Pizz|pizz|Chimes|bowed',p)); a=on+int(sr*(.10 if pc else .5)); L=int(sr*(1.2 if pc else 2.2)); s=m[a:a+L]
    f,c=f0_of(s,sr) if nominal(p) is not None else (0.,0.); md=69+12*np.log2(f/440) if f>0 else None
    # drift: pitch in quarters of a second
    r=np.sqrt(np.mean(s**2)) if len(s) else 0; tail=m[-int(sr*.05):]
    return dict(p=os.path.relpath(p,R),sr=sr,ch=x.shape[1],dur=round(n/sr,3),on=round(on/sr,4),rise=round(max(0,ip-on)/sr,4),peak=round(float(np.abs(x).max()),4),rms=round(20*np.log10(r+1e-9),1),nom=nominal(p),f0=round(float(f),3),midi=None if md is None else round(float(md),3),conf=round(float(c),3),tail=round(20*np.log10(np.sqrt(np.mean(tail**2))+1e-9),1),corr=round(float(np.corrcoef(x[:,0],x[:,1])[0,1]),3) if x.shape[1]>1 else 1.)
if __name__=='__main__':
    os.makedirs(R+'/../tmp',exist_ok=True); fs=[f for f in sorted(glob.glob(R+'/**/*.wav',recursive=True)+glob.glob(R+'/**/*.flac',recursive=True)) if '/amb/' not in f]; k,n=int(sys.argv[1]),int(sys.argv[2]); out=[]; t=time.time()
    for p in fs[k::n]:
        try: out.append(one(p))
        except Exception as e: print('bad',p,e)
    json.dump(out,open(f'{R}/../tmp/an{k}.json','w'),default=float); print(k,len(out),round(time.time()-t,1),'s')
