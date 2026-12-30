# check.py : looks at the finished files in out/ and says for every demand (names, order of shapes, clips, sizes, both versions) if it is met
import json,os,sys,re; O=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'out'); N='bruno'; bad=0
SH='blink_l blink_r squint wide brow_up brow_down brow_sad open ee oo mbp fv smile frown'.split(); LEN=dict(idle=(6,9),listen=(4,6),talk=(5,7),**{k:(1.4,2.6) for k in 'greet point shrug think laugh offer take no'.split()})
def say(ok,t):
    global bad; bad+=not ok; print('ok   ' if ok else 'FAULT',t)
kb=lambda f:os.path.getsize(os.path.join(O,f))/1024; bones={}
for v,(tri,mk,pk) in {N:(22000,700,650),N+'_m':(11000,340,None)}.items():
    f=v+'.gltf.json'; g=json.load(open(os.path.join(O,f))); acc=g['accessors']; print(f); M=[g['materials'][m['primitives'][0]['material']]['name'] for m in g['meshes']]
    t=sum(acc[p['indices']]['count']//3 for m in g['meshes'] for p in m['primitives']); im=sorted({i['uri'] for i in g['images']}); p=sum(kb(i) for i in im)
    say(t<=tri,f'{t} triangles (limit {tri})'); say(kb(f)<=mk,f'model {kb(f):.0f} KB (limit {mk})'); say(p<=pk if pk else p+kb(f)<=700,f'pictures {p:.0f} KB, with the model {p+kb(f):.0f} KB: '+' '.join(im)); say(len(g['materials'])<=7,f"{len(g['materials'])} materials"); say(all(m.startswith(N+'_') for m in M),'names '+' '.join(sorted(set(M))))
    say(all(N+k in M for k in ('_skin','_eyes','_teeth','_hair','_prop_palette','_prop_brush')),'needed parts are there')
    for m,n in zip(g['meshes'],M):
        q=m.get('extras',{}).get('targetNames'); k=len(m['primitives'][0].get('targets',[]))
        if q or k: say(q==SH and k==14,f'{n}: 14 shapes in the right order')
    say(sum(bool(m.get('extras',{}).get('targetNames')) for m in g['meshes'])==3,'shapes on skin, face hair and mouth'); say(not any(m.get('extras',{}).get('targetNames') for m,n in zip(g['meshes'],M) if n.endswith('_eyes')),'eyes have no shapes')
    c={a['name']:max(acc[s['input']]['max'][0] for s in a['samplers']) for a in g['animations']}; say(set(c)==set(LEN),'clip names'); [say(LEN[k][0]-.01<=c[k]<=LEN[k][1]+.01,f'{k} {c[k]:.2f} s') for k in LEN if k in c]
    bones[v]=[g['nodes'][j]['name'] for j in g['skins'][0]['joints']]; say(len(bones[v])==53,f'{len(bones[v])} bones'); say(not re.search(r'/tmp|/home|/root|@[a-z]',re.sub(r'base64,[^"]+','',json.dumps(g))),'no path or address in the file')
say(bones[N]==bones[N+'_m'],'same bones in both versions'); print('faults:',bad); sys.exit(bad>0)
