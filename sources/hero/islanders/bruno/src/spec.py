# spec.py [out folder] [model] : writes the list of contact sheets for sheets.js -> wip/spec.json
import json,sys,os
O=sys.argv[1] if len(sys.argv)>1 else 'look'; M=sys.argv[2] if len(sys.argv)>2 else 'bruno'; A=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); rel=os.path.relpath(A,os.path.join(A,'..','..','..')); model=f'{rel}/out/{M}.gltf.json'; S=[]; sf='' if M=='bruno' else '_phone'
N=['blink_l','blink_r','squint','wide','brow_up','brow_down','brow_sad','open','ee','oo','mbp','fv','smile','frown']
c=[dict(cam=v,label='rest' if v=='face' else '') for v in ('face','faceq')]
for n in N: c+=[dict(mix={n:1},cam='face',label=n),dict(mix={n:1},cam='faceq')]
S.append(dict(out=f'{A}/{O}/shapes{sf}.jpg',model=model,light='front',w=300,h=340,cols=10,cells=c))
mx=[('blink .5',dict(blink_l=.5,blink_r=.5)),('blink 1',dict(blink_l=1,blink_r=1)),('blink 1 + brow_up 1',dict(blink_l=1,blink_r=1,brow_up=1)),('open .5 + oo .6',dict(open=.5,oo=.6)),('open .4 + ee .5',dict(open=.4,ee=.5)),('smile .5 + open .4',dict(smile=.5,open=.4)),('smile .8 + squint .6',dict(smile=.8,squint=.6)),('brow_sad .9 + frown .7',dict(brow_sad=.9,frown=.7)),('brow_down .9 + open .3',dict(brow_down=.9,open=.3)),('wide .8 + brow_up .9 + oo .6',dict(wide=.8,brow_up=.9,oo=.6))]
c=[]
for l,m in mx: c+=[dict(mix=m,cam='face',label=l),dict(mix=m,cam='faceq')]
S.append(dict(out=f'{A}/{O}/mixtures{sf}.jpg',model=model,light='front',w=300,h=340,cols=10,cells=c))
c=[dict(gaze=g,cam=v,label=f'eyes {g[0]}, {g[1]}' if v=='eyes' else '') for g in ((0,0),(30,0),(-30,0),(0,20),(0,-25),(25,-15)) for v in ('eyes','eyeq')]
S.append(dict(out=f'{A}/{O}/eyes{sf}.jpg',model=model,light='front',w=480,h=300,cols=4,cells=c))
full=[[1.35,1.35,4.3],[.05,.95,.05],26.5]
def row(clips,n=8): return [dict(clip=k,u=i/n if k in('idle','listen','talk') else i/(n-1),cam=full,label=f'{k} {i}') for k in clips for i in range(n)]
S.append(dict(out=f'{A}/{O}/clips_loops{sf}.jpg',model=model,light='front',w=250,h=430,cols=8,cells=row(('idle','listen','talk'))))
S.append(dict(out=f'{A}/{O}/clips_gestures_1{sf}.jpg',model=model,light='front',w=250,h=430,cols=8,cells=row(('greet','point','shrug','think'))))
S.append(dict(out=f'{A}/{O}/clips_gestures_2{sf}.jpg',model=model,light='front',w=250,h=430,cols=8,cells=row(('laugh','offer','take','no'))))
S.append(dict(out=f'{A}/{O}/head{sf}.jpg',model=model,light='front',w=560,h=620,cols=4,cells=[dict(cam=v) for v in ('head','headq','side','back')]))
S.append(dict(out=f'{A}/{O}/head_side_sun{sf}.jpg',model=model,light='side',w=560,h=620,cols=4,cells=[dict(cam=v) for v in ('head','headq','faceq2','side2')]))
S.append(dict(out=f'{A}/{O}/figure{sf}.jpg',model=model,light='front',w=420,h=800,cols=5,cells=[dict(clip='listen',u=0,cam=k) for k in ([[0,1.15,4.6],[0,.915,0],25.6],[[2.7,1.25,3.8],[0,.915,0],25.6],[[4.6,1.1,.1],[0,.915,0],25.6],[[-2.7,1.25,3.8],[0,.915,0],25.6],[[-1.,1.3,-4.5],[0,.915,0],25.6])]))
json.dump(S,open(A+'/wip/spec.json','w')); print(len(S),'sheets',sum(len(s['cells']) for s in S),'pictures')
