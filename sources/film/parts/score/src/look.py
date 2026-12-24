# pictures and numbers that replace the ear: spectrogram (log), level curves, chroma, onsets against the grid, seam
import sys; sys.path.insert(0,'/tmp/vedra/film/parts/score/src'); from engine import *
from scipy.ndimage import uniform_filter1d
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
NOTE='C C# D D# E F F# G G# A A# B'.split()
def cqt(x,f0=55*2**(-9/12)/1,bins=36,octs=8,hop=480,Q=None):
    """spectrum with equal steps in pitch, window as long as the pitch needs (at most .35 s)"""
    m=x.mean(1) if x.ndim>1 else x; N=len(m); out=[]; nf=16384*2; T=np.arange(0,N,hop); X=np.pad(m,(nf//2,nf//2)); res=[]
    for wl,lo,hi in ((24576,0,130),(12288,130,520),(6144,520,2100),(3072,2100,20000)):
        w=np.hanning(wl); fr=np.fft.rfftfreq(nf,1/SR); S_=np.empty((len(T),nf//2+1),np.float32)
        for i,t in enumerate(T): s=X[t+nf//2-wl//2:t+nf//2+wl//2]*w; S_[i]=np.abs(np.fft.rfft(s,nf))/w.sum()*2
        res.append((S_,fr,lo,hi))
    f=f0*2**(np.arange(bins*octs)/bins); o=np.zeros((len(f),len(T)),np.float32)
    for k,g in enumerate(f):
        for S_,fr,lo,hi in res:
            if lo<=g<hi: d=fr[1]; a,b=int(g*2**(-.5/bins)/d),int(np.ceil(g*2**(.5/bins)/d))+1; o[k]=S_[:,a:b].max(1)
    return T/SR,f,o
def onsets(x,lo=None,hi=None,hop=96,smooth=.012):
    m=x.mean(1) if x.ndim>1 else x
    if lo: m=sosfilt(butter(2,(lo,hi),'band',fs=SR,output='sos'),m)
    n=len(m)//hop; e=np.log(np.sqrt((m[:n*hop].reshape(n,hop)**2).mean(1))+1e-4); k=max(1,int(smooth*SR/hop)); e=np.convolve(e,np.ones(k)/k,'same'); d=np.maximum(0,np.diff(e,prepend=e[0])); return np.arange(n)*hop/SR,d
def flux(x,hop=120,wl=1024,lo=200,hi=9000):
    """spectral flux: how much new sound begins at every moment (2.5 ms steps)"""
    m=x.mean(1) if x.ndim>1 else x; m=np.pad(m,(wl//2,wl)); w=np.hanning(wl); n=(len(m)-wl)//hop; F_=np.lib.stride_tricks.sliding_window_view(m,wl)[::hop][:n]*w; X=np.abs(np.fft.rfft(F_,axis=1))[:,int(lo/SR*wl):int(hi/SR*wl)]; L_=np.log(X+.004*np.sqrt((X**2).mean())*3+1e-5); d=np.maximum(0,L_[4:]-L_[:-4]).mean(1); return (np.arange(len(d))+2)*hop/SR,d
def peaks(t,d,th,gap=.07):
    o=[]
    for i in range(2,len(d)-2):
        if d[i]>th and d[i]==d[max(0,i-int(gap*400)):i+int(gap*400)+1].max(): o.append((float(t[i]),float(d[i])))
    return o
def ltas(x):
    m=x.mean(1); X=np.abs(np.fft.rfft(m*np.hanning(len(m))))**2; f=np.fft.rfftfreq(len(m),1/SR); r=[]
    for c in (50,63,80,100,125,160,200,250,315,400,500,630,800,1000,1250,1600,2000,2500,3150,4000,5000,6300,8000,10000,12500,16000): k=(f>=c/2**(1/6))&(f<c*2**(1/6)); r.append((c,10*np.log10(X[k].sum()+1e-12)))
    q=max(v for c,v in r); return {c:round(float(v-q),1) for c,v in r}
def clicks(x,th=9.):
    """single hard steps that no instrument makes: the second difference against its surroundings"""
    m=x.mean(1) if x.ndim>1 else x; d=np.abs(np.diff(m,3)); e=np.sqrt(uniform_filter1d(d**2,480)+1e-14); r=d/e; i=np.flatnonzero((r>th)&(d>2e-4)); o=[]
    for j in i:
        if not o or j-o[-1][0]>480: o.append((j,round(float(r[j]),1)))
    return [(round(j/SR,4),v) for j,v in o]
def chroma(x,t0,t1):
    m=(x.mean(1))[int(t0*SR):int(t1*SR)]; w=np.hanning(len(m)); X=np.abs(np.fft.rfft(m*w,1<<18))**2; f=np.fft.rfftfreq(1<<18,1/SR); k=(f>75)&(f<2100); p=np.round(12*np.log2(f[k]/440)+69).astype(int)%12; c=np.bincount(p,X[k]/f[k]**.5,12); return c/c.max()
def page(out,score,music,sounds,parts=None,t1=21.,grid=2.):
    fig,ax=plt.subplots(4,1,figsize=(19,17),gridspec_kw=dict(height_ratios=[4.2,2,1.6,1.6])); T,f,o=cqt(score); D=20*np.log10(o+1e-7); ax[0].pcolormesh(T,np.arange(len(f)),D,vmin=-92,vmax=-22,cmap='magma',rasterized=True); y=[36*k+27-0 for k in range(8)]
    ax[0].set_yticks([36*k+q*3 for k in range(8) for q in (0,4,9)]); ax[0].set_yticklabels([NOTE[q]+str(k+1) for k in range(8) for q in (0,4,9)],fontsize=7)
    h=.4
    def lv(x): l=lufs(x,False); return np.arange(len(l))*.1+.2,l
    ax[1].plot(*lv(music),lw=2.2,c='k',label='music'); ax[1].plot(*lv(sounds),lw=1.6,c='tab:blue',label='sounds')
    for k,v in (parts or {}).items(): ax[1].plot(*lv(v),lw=1.,label=k)
    ax[1].set_ylim(-60,-8); ax[1].legend(ncol=9,fontsize=7,loc='lower left'); ax[1].grid(alpha=.35); ax[1].set_ylabel('LUFS (400 ms)')
    C=np.stack([chroma(score,max(0,t),min(t+.5,len(score)/SR)) for t in np.arange(0,t1,.5)],1); im=ax[2].imshow(C,aspect='auto',origin='lower',extent=(0,t1,-.5,11.5),cmap='viridis'); ax[2].set_yticks(range(12)); ax[2].set_yticklabels(NOTE,fontsize=7)
    t,d=flux(music); ax[3].plot(t,d,lw=.8,c='k'); 
    for a in ax: a.set_xlim(0,t1); a.set_xticks(np.arange(0,t1+.1,1)); a.tick_params(labelsize=7); [a.axvline(b,c='c' if a is ax[0] or a is ax[2] else 'r',lw=.7,alpha=.7) for b in np.arange(0,t1+.1,grid)]
    [ax[3].axvline(b/3,c='g',lw=.4,alpha=.45) for b in range(int(t1*3))]; plt.tight_layout(); plt.savefig(out,dpi=66); plt.close()
if __name__=='__main__':
    n=sys.argv[1] if len(sys.argv)>1 else 'v1'; m,_=sf.read(S+'/stems/music.wav',dtype='float32'); x,_=sf.read(S+'/stems/sounds.wav',dtype='float32'); s,_=sf.read(S+'/score.wav',dtype='float32'); z=np.load(S+'/tmp/parts.npz'); from mix import join
    def J(ks): return sum(join(z['F_'+k] if 'F_'+k in z else np.zeros((16*SR,2),np.float32),z['L_'+k] if 'L_'+k in z else np.zeros((8*SR,2),np.float32)) for k in ks)
    P=dict(guitar=J(['gtr','har']),strings=J(['v1','v2','va','vc','cb']),flute=J(['fl']),horn=J(['hn']),harp_bells=J(['hp','gl']),drum=J(['dr']),castanets=J(['cs'])); os.makedirs(S+'/check',exist_ok=True); page(f'{S}/check/{n}.png',s,m,x,P)
    print('loudness curve (1 s):',[round(float(v),1) for v in lufs(m,False)[3::10]]); print('spectrum 0-4  ',ltas(m[:4*SR])); print('spectrum 6-10 ',ltas(m[6*SR:10*SR])); print('spectrum loop ',ltas(m[12*SR:20*SR]))
    print('clicks music',clicks(m)[:12]); print('clicks guitar',clicks(P['guitar'])[:8],'strings',clicks(P['strings'])[:8],'flute',clicks(P['flute'])[:8]); k=np.corrcoef(s[:,0],s[:,1])[0,1]; mono=s.mean(1,keepdims=True).repeat(2,1); print('L/R correlation',round(float(k),2),'mono sum',round(lufs(mono[:20*SR])-lufs(s[:20*SR]),2),'LU; over 200 Hz only',[round(lufs(flt(s,'high',200,4)[a*SR:b*SR])-lufs(s[a*SR:b*SR]),1) for a,b in ((0,4),(4,6),(6,10),(10,12),(12,20))])
