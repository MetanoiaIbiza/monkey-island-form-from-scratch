# sizes.py file.gltf.json : where the bytes of a packed model go
import json,sys
j=json.load(open(sys.argv[1])); A=j['accessors']; B=j['bufferViews']; use={}
def put(a,k): use.setdefault(A[a]['bufferView'],set()).add(k)
for m in j['meshes']:
    for p in m['primitives']:
        n=j['materials'][p['material']]['name'].replace('bruno_','')
        put(p['indices'],n+' index')
        for k,a in p['attributes'].items(): put(a,'mesh '+k)
        for t in p.get('targets',[]):
            for k,a in t.items(): put(a,'shape '+k)
for an in j.get('animations',[]):
    for s in an['samplers']: put(s['input'],'clip times'); put(s['output'],'clip values')
S={}
for i,b in enumerate(B): k=' + '.join(sorted({x.split(' ')[0]+' '+x.split(' ')[1] for x in use.get(i,{'other x'})})) if i in use else 'other'; e=b.get('extensions',{}).get('EXT_meshopt_compression',b); S[k]=S.get(k,0)+e['byteLength']
for k,v in sorted(S.items(),key=lambda t:-t[1]): print(f'{v/1024:7.1f} KB  {k}')
print('binary',round(sum(S.values())/1024,1),'KB; json without data',round(len(json.dumps({**j,"buffers":[]}))/1024,1),'KB; channels',sum(len(a['channels']) for a in j.get('animations',[])))
