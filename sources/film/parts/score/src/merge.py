# joins the two results of analyse.py (tmp/an0.json, tmp/an1.json) to samples.json, sorted by pitch
import json
S='/tmp/vedra/film/parts/score'
a=json.load(open(S+'/tmp/an0.json'))+json.load(open(S+'/tmp/an1.json'))
a.sort(key=lambda d:d['p']); json.dump(a,open(S+'/samples.json','w')); print(len(a))
from collections import defaultdict
g=defaultdict(list)
for d in a: g[d['p'].rsplit('/',1)[0]].append(d)
for k,v in g.items():
    o=[round(d['midi']-d['nom'],2) for d in v if d['midi'] and d['nom']]
    print(k,len(v),'sr',set(d['sr'] for d in v),'ch',set(d['ch'] for d in v),'dur',min(d['dur'] for d in v),max(d['dur'] for d in v),'| off (semitones):',sorted(set(round(x) for x in o)))
