# uselaid.py : takes the results of lay.py (wip/lay_*.json) over into src/laid.json, which acts.py reads
import json,glob,os; A=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); f=A+'/src/laid.json'; d=json.load(open(f)) if os.path.exists(f) else {}
for p in sorted(glob.glob(A+'/wip/lay_*.json')): d[os.path.basename(p)[4:-5]]=json.load(open(p))
open(f,'w').write('{\n'+',\n'.join(f'"{k}": {json.dumps(v)}' for k,v in d.items())+'\n}\n'); print(list(d))
