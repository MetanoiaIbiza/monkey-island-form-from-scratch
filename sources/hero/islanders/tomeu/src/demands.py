# demands.py : checks the finished files against the demands: names, order of the shapes, clips, sizes, eyes. says PASS or what is wrong
import json,os,sys
O=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','out'); SH='blink_l blink_r squint wide brow_up brow_down brow_sad open ee oo mbp fv smile frown'.split(); CL='idle listen talk greet point shrug think laugh offer take no'.split(); bad=[]
def need(c,t):
    if not c: bad.append(t)
for n,tris,kb,total in (('tomeu',22000,700,1350),('tomeu_m',11000,340,700)):
    p=f'{O}/{n}.gltf.json'; j=json.load(open(p)); T=0; img=0; A=j['accessors']
    need(sorted(a['name'] for a in j['animations'])==sorted(CL),n+' clips'); need(len(j['materials'])<=7,n+' materials')
    for m in j['meshes']:
        for q in m['primitives']:
            T+=A[q['indices']]['count']//3; mat=j['materials'][q['material']]['name']; k=len(q.get('targets',[])); need(mat.startswith('tomeu_'),'name '+mat)
            if any(w in mat for w in ('skin','teeth','hair','brows')): need(k==14 and m.get('extras',{}).get('targetNames')==SH,f'{n} {mat} shapes')
            else: need(k==0,f'{n} {mat} must have no shapes')
    for i in j['images']:
        f=f"{O}/{i['uri']}"; need(os.path.exists(f) and i['uri'].endswith('.webp'),'picture '+i['uri']); img+=os.path.getsize(f)
    s=os.path.getsize(p)/1024; img/=1024; need(T<=tris,n+' triangles'); need(s<=kb,n+' model size'); need(img<=650,n+' pictures'); need(s+img<total,n+' together')
    d={a['name']:round(max(A[c['input']]['max'][0] for c in a['samplers']),2) for a in j['animations']}
    print(n,T,'triangles | model',round(s),'KB | pictures',round(img),'KB |',len(j['materials']),'materials |',d)
    e=[x for x in j['nodes'] if 'eye' in x.get('name','')]; print('  eye nodes',[x['name'] for x in e])
print('PASS' if not bad else 'WRONG: '+', '.join(bad)); sys.exit(bool(bad))
