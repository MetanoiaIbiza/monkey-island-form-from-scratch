# measures every sample in the way it is used and writes the missing cents to trim.json
import sys; sys.path.insert(0,'/tmp/vedra/film/parts/score/src'); import engine,band,score as sc,glob; from engine import *
for f in glob.glob(S+'/tmp/cache/*.npz'): os.remove(f)
got={}; old=band.read
def cents(y,m,wide):
    x=y.mean(1); i=int(.03*SR); x=x[i:i+int(2.4*SR)]; n=1<<18; X=np.abs(np.fft.rfft(x*np.hanning(len(x)),n)); f=np.fft.rfftfreq(n,1/SR); num=den=0; f0=hz(m)
    for h in range(1,6):
        k=np.flatnonzero((f>h*f0*2**(-55/1200))&(f<h*f0*2**(55/1200)))
        if h*f0>9000 or not len(k): continue
        j=k[np.argmax(X[k])]; q=np.abs(1200*np.log2(np.maximum(f,1)/f[j]))<max(wide,1200*np.log2(1+1.3*SR/len(x)/f[j])); c=float((f[q]*X[q]**2).sum()/(X[q]**2).sum()); a=float(X[j]); num+=a*1200*np.log2(c/(h*f0)); den+=a
    return num/den
def read(p,midi=None,dur=2.,*a,**k):
    y=old(p,midi,dur,*a,**k); c=k.get('cents')
    if midi is not None and len(y)>.3*SR: got.setdefault(p,[]).append((len(y),cents(y,midi,30 if 'Strings' in p or 'Wood' in p else 12)-(c if isinstance(c,(int,float)) else 0)))
    return y
band.read=read
for seed,f in ((11,sc.film),(23,lambda s:sc.bed(s,0.)),(37,sc.ending)): f(sc.Sheet(seed))
old_t=json.load(open(S+'/trim.json')) if os.path.exists(S+'/trim.json') else {}; new=dict(old_t); r=[]
for p,v in got.items(): c=sum(a*b for a,b in v)/sum(a for a,b in v); r.append((abs(c),c,p)); new[p]=round(old_t.get(p,0)+c,2)
r.sort(reverse=True); print(len(r),'samples, mean error %.2f cents, over 4 cents: %d'%(np.mean([q[0] for q in r]),sum(q[0]>4 for q in r))); [print('  %+.1f'%c,p[-60:]) for _,c,p in r[:10]]; json.dump(new,open(S+'/trim.json','w'),indent=0)
for f in glob.glob(S+'/tmp/cache/*.npz'): os.remove(f)
