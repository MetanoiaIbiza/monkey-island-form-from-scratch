# jobs.py : lists for sheet.js (contact sheets). python jobs.py name ... -> wip/job_<name>.json ; add m= for the phone version
import json,sys,math; from paths import A
MD=[q for q in sys.argv[1:] if q.startswith('m=')]; MD=MD[0][2:] if MD else 'out/pepa.gltf.json'; SFX='_m' if '_m.' in MD else ''
def cam(p,t,f): return [list(p),list(t),f]
HEAD=(0,1.475,.10); face=lambda a,d=1.15,h=.02,f=15.5,t=HEAD:cam((t[0]+d*math.sin(math.radians(a)),t[1]+h,t[2]+d*math.cos(math.radians(a))-.06),t,f)
PH=cam((.30,1.62,1.36),(.0,1.415,.12),41); PC=cam((.50,1.60,1.30),(.0,1.33,.12),34); FULL=cam((.9,1.25,2.9),(0,.80,.05),34)
S14='blink_l blink_r squint wide brow_up brow_down brow_sad open ee oo mbp fv smile frown'.split()
MX=[('rest',{}),('open .5 + oo .6',dict(open=.5,oo=.6)),('open .4 + ee .5',dict(open=.4,ee=.5)),('smile .5 + open .4',dict(smile=.5,open=.4)),('blink 1 + brow_up 1',dict(blink_l=1,blink_r=1,brow_up=1)),('blink .5',dict(blink_l=.5,blink_r=.5)),('wink + smile .7',dict(blink_l=1,smile=.7))]
DUR=dict(idle=8.,listen=5.,talk=6.,greet=2.3,point=2.2,shrug=1.9,think=2.5,laugh=2.5,offer=2.1,take=2.2,no=1.9)
J={}
J['first']=[dict(light=l,out=f'preview/v_{l}.jpg',w=520,h=620,cols=4,cells=[dict(label='front',cam=face(0),clip='listen',t=0,hide='prop'),dict(label='three quarters',cam=face(38),clip='listen',t=0,hide='prop'),dict(label='phone',cam=PH,clip='listen',t=1.,hide='ladle'),dict(label='whole',cam=FULL,clip='idle',t=.6)]) for l in ('front','side')]
J['shapes_front']=[dict(light='front',out=f'look/shapes{SFX}_front.jpg',w=380,h=450,cols=7,cells=[dict(label=k,cam=face(0),clip='listen',face=v,hide='prop') for k,v in [(s,{s:1.}) for s in S14]+MX])]
J['shapes_34']=[dict(light='front',out=f'look/shapes{SFX}_three_quarter.jpg',w=380,h=450,cols=7,cells=[dict(label=k,cam=face(40),clip='listen',face=v,hide='prop') for k,v in [(s,{s:1.}) for s in S14]+MX])]
def clip(n,view=None,tag=''): return [dict(label=f'{n} {u*DUR[n]:.2f} s',cam=view or PC,clip=n,t=min(u*DUR[n],DUR[n]-.02),hide='' if n=='idle' else 'ladle') for u in [i/8 for i in range(8)]]
J['clips_a']=[dict(light='front',out=f'look/clips{SFX}_loops.jpg',w=300,h=360,cols=8,cells=clip('idle')+clip('listen')+clip('talk'))]
J['clips_b']=[dict(light='front',out=f'look/clips{SFX}_gestures_1.jpg',w=300,h=360,cols=8,cells=sum((clip(n) for n in ('greet','point','shrug','think')),[]))]
J['clips_c']=[dict(light='front',out=f'look/clips{SFX}_gestures_2.jpg',w=300,h=360,cols=8,cells=sum((clip(n) for n in ('laugh','offer','take','no')),[]))]
J['eyes']=[dict(light='front',out=f'look/eyes{SFX}_turned.jpg',w=420,h=300,cols=5,cells=[dict(label=f'eyes {a},{b}',cam=face(0,.8,.01,9.,(0,1.488,.12)),clip='listen',eyes=[a,b],hide='prop',face=f) for a,b,f in ((0,0,{}),(-30,0,{}),(30,0,{}),(0,-25,{}),(0,25,{}),(20,-15,dict(smile=.6)),(-20,15,dict(squint=.7)),(0,0,dict(wide=1)),(0,0,dict(blink_l=.5,blink_r=.5)),(0,0,dict(blink_l=1,blink_r=1)))])]
J['turn']=[dict(light='side',out=f'look/head{SFX}_turned.jpg',w=420,h=460,cols=5,cells=[dict(label=f'head {a}',cam=cam((.35*math.sin(math.radians(v)),1.60,1.0) if False else (1.25*math.sin(math.radians(v)),1.60,1.25*math.cos(math.radians(v))),(0,1.43,.05),19),clip='listen',turn=[a,0],hide='prop') for v,a in ((0,0),(0,50),(0,-50),(35,50),(-35,-50),(150,0),(150,50),(180,0),(90,0),(90,57))])]
if __name__=='__main__':
    for n in sys.argv[1:]:
        if n.startswith('m='): continue
        for j in J[n]: j['m']=MD
        json.dump(J[n],open(A+f'/wip/job_{n}{SFX}.json','w')); print(n,len(J[n]))
