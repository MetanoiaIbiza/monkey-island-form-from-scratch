# every note that sounds in film, loop and ending: how far is it from its pitch (a = 440 Hz, equal temperament)?
import sys; sys.path.insert(0,'/tmp/vedra/film/parts/score/src'); import score as sc; from engine import *
rec=[]
def wrap(name,f,at):
    def w(*a,**k): r=f(*a,**k); rec.append((name,a,k,r[0],at(a))); return r
    return w
for n,at in (('guitar',lambda a:a[0]),('bow',lambda a:a[1]),('flute',lambda a:a[0]),('recorder',lambda a:a[0]),('horn',lambda a:a[0]),('harp',lambda a:a[0]),('glock',lambda a:a[0]),('pizz',lambda a:a[1]),('harmonic',lambda a:a[0]+12)): setattr(sc,n,wrap(n,getattr(sc,n),at))
for seed,f in ((11,sc.film),(23,lambda s:sc.bed(s,0.)),(37,sc.ending)): f(sc.Sheet(seed))
def cents(y,m):
    """weighted deviation of the first partials from the wanted pitch"""
    x=y.mean(1); i=int(.02*SR); x=x[i:i+int(min(1.6,max(.12,len(x)/SR*.8))*SR)]; n=1<<18; X=np.abs(np.fft.rfft(x*np.hanning(len(x)),n)); f=np.fft.rfftfreq(n,1/SR); num=den=0; f0=hz(m)
    for h in range(1,6):
        k=np.flatnonzero((f>h*f0*2**(-55/1200))&(f<h*f0*2**(55/1200))); 
        if not len(k) or h*f0>9000: continue
        w=X[k]; j=k[np.argmax(w)]; q=np.abs(f-f[j])<max(2.,1.5*SR/len(x)); c=float((f[q]*X[q]**2).sum()/(X[q]**2).sum()); a=float(X[j]); num+=a*1200*np.log2(c/(h*f0)); den+=a
    return num/den if den else 0
seen={}
for name,a,k,y,m in rec:
    if len(y)<.15*SR: continue
    key=(name if name!='bow' else 'bow '+a[0],round(m,1)); c=cents(y,m); seen.setdefault(key,[]).append(c)
T={}
for (n,m),c in seen.items(): T.setdefault(n,[]).append((abs(np.mean(c)),m,np.mean(c)))
print(len(rec),'notes'); 
for n,v in T.items(): v.sort(reverse=True); print(f'{n:10s} {len(v):3d} pitches, mean {np.mean([q[0] for q in v]):4.1f} cents, worst: '+', '.join(f'{int(q[1])}:{q[2]:+.1f}' for q in v[:5]))
