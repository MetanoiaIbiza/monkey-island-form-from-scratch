# check.py [folder] : does the hand-in meet the demands? names and order of the shapes, clips and their lengths, sizes, materials, bones, pictures, no private words. python3 src/check.py
import json,os,sys,re
A=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D=sys.argv[1] if len(sys.argv)>1 else A+'/out'; bad=[]
S='blink_l blink_r squint wide brow_up brow_down brow_sad open ee oo mbp fv smile frown'.split()
C=dict(idle=(6,9),listen=(4,6),talk=(5,7),greet=(1.4,2.6),point=(1.4,2.6),shrug=(1.4,2.6),think=(1.4,2.6),laugh=(1.4,2.6),offer=(1.4,2.6),take=(1.4,2.6),no=(1.4,2.6)); bones=None
def ok(c,t): print('ok ' if c else 'BAD',t); c or bad.append(t)
for n,(tri,kb,pic) in dict(pepa=(22000,700,650),pepa_m=(11000,340,None)).items():
    f=f'{D}/{n}.gltf.json'; j=json.load(open(f)); a=j['accessors']; k=os.path.getsize(f)/1024; print('--',n)
    t=sum(a[q['indices']]['count']//3 for m in j['meshes'] for q in m['primitives']); ok(t<=tri,f'triangles {t} of {tri}'); ok(k<=kb,f'model {k:.0f} KB of {kb}')
    im=[i['uri'] for i in j['images']]; miss=[i for i in im if not os.path.exists(D+'/'+i)]; ok(not miss,f'all {len(im)} pictures there {miss}'); p=sum(os.path.getsize(D+'/'+i) for i in im)/1024
    ok(p<=pic if pic else p+k<=700,f'pictures {p:.0f} KB'+('' if pic else f', with the model {p+k:.0f} of 700')); mt=[m['name'] for m in j['materials']]; ok(len(mt)<=7 and all(m.startswith('pepa_') for m in mt),f'materials {mt}')
    for m in j['meshes']:
        ns=(m.get('extras') or {}).get('targetNames'); mn=[mt[q['material']] for q in m['primitives']]
        if ns or any(q.get('targets') for q in m['primitives']): ok(ns==S and all(len(q.get('targets',[]))==14 for q in m['primitives']),f'14 shapes in order on {mn}')
    ok(sum(bool((m.get('extras') or {}).get('targetNames')) for m in j['meshes'])==3,'shapes on skin, teeth and lashes'); ok('pepa_lashes' in [q.get('name') for q in j['nodes']],'mesh pepa_lashes')
    L={c['name']:max(a[s['input']]['max'][0] for s in c['samplers']) for c in j['animations']}; ok(set(L)==set(C),'11 clips'); ok(all(C[c][0]<=v+.01 and v<=C[c][1]+.01 for c,v in L.items() if c in C),'lengths '+', '.join(f'{c} {v:.2f}' for c,v in L.items()))
    b=[j['nodes'][i]['name'] for i in j['skins'][0]['joints']]; ok(len(b)==53,'53 bones'); bones=bones or b; ok(b==bones,'same bones in both versions')
    w=re.findall(r'/tmp/|/home/|[\w.]+@[\w.]+\.\w+',json.dumps({q:v for q,v in j.items() if q!='buffers'}),re.I); ok(not w,f'no private words {w[:3]}')
print('ALL GOOD' if not bad else f'{len(bad)} FAULTS'); sys.exit(bool(bad))
