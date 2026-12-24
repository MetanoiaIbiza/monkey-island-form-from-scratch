# lists the recordings that the notes in score.py ask for -> samples_used.txt (fetch_samples.py gets exactly these). Works without the recordings, so run it first after changing notes
import sys; sys.path.insert(0,'/tmp/vedra/film/parts/score/src'); import engine,band,score as sc,numpy as np
from collections import Counter
got=set()
def read(p,midi=None,dur=2.,*a,**k): got.add(p); return np.zeros((int(dur*engine.SR),2),np.float32)
band.read,band.level,band.stroke=read,lambda *a,**k:1.,lambda p:0.      # silence instead of the recordings: only the choice of the files counts
for n in ('guitar','harmonic','bow','pizz','flute','recorder','horn','harp','glock','chime','shot'): setattr(sc,n,getattr(band,n).__wrapped__)      # without the memory of finished notes, otherwise nobody asks for a file
for seed,f in ((11,sc.film),(23,lambda s:sc.bed(s,0.)),(37,sc.ending)): f(sc.Sheet(seed))
open(engine.S+'/samples_used.txt','w').write('\n'.join(sorted(got))+'\n'); print(len(got),'recordings:',dict(Counter(p.rsplit('/',2)[-2] if p[0]=='v' else 'guitar' for p in sorted(got))))
