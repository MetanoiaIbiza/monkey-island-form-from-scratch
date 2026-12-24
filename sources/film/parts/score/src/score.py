# Film music "The Rock of Es Vedra". 6/8, dotted quarter = 60, one bar = 2 s. Built from the own tune of the game (drafts/, unfinished game music; A: a b c b | a e, B: last cadence, H: e f# in major)
#  bar  0-4 s  A minor   guitar alone: the head of the tune, up-beat on 0.667 so that the c falls on the bar line at 2 s
#       4-6 s  F | G     strings rise a - b - c#: the head of the tune in long notes, now turned to major
#       6-10 s A | D E   flute (with recorder, horn far below) sings the tune in A major; violins answer e f# g# a
#       10 s   A(add9)   title. The tune again, small and fast, in bells and harp
#  loop 12-20  F G Am A  guitar arpeggio with open b and e in every chord; over it one long note a bar: a b c c# = the head of the tune once more
#  end  E7 | Am          last two bars of tune B (g# b d c | a), runs into the A minor of the game's guitar
import sys,time; sys.path.insert(0,'/tmp/vedra/film/parts/score/src'); from band import *
E=1/3.
def T(bar,e=0.): return bar*2+e*E
# name: gain dB, pan, width, place on the stage (m), send to the room dB, first echoes
MIX=dict(gtr=(0,-.06,.5,(-.6,2.4),-13,.30), har=(0,.12,.6,(1.,3.),-6,.4), v1=(0,-.42,.75,(-5,5.5),-7,.35), v2=(0,-.20,.75,(-2.4,6.5),-7,.35), va=(0,.20,.8,(2.6,6.5),-7,.35), vc=(0,.36,.7,(5,5.5),-8,.3), cb=(0,.22,.3,(6,8),-12,.2),
    fl=(0,.10,.45,(1.2,8),-6,.25), hn=(0,.28,.7,(5,12),-3,.4), hp=(0,-.38,.8,(-6,8),-6,.35), gl=(0,.16,.8,(3,11),-3,.35), dr=(0,-.04,.7,(-1,12),-7,.45), cs=(0,-.46,.5,(-9,18),6,.5), cy=(0,.05,1.,(0,13),-4,.2))
GAIN=dict(gtr=-1.5,har=5.,v1=-2.5,v2=-5.,va=-5.,vc=-3.5,cb=-3.5,fl=3.,hn=-.5,hp=-8.5,gl=-4.5,dr=2.5,cs=-17.,cy=-17.5)
LGAIN=dict(gtr=1.3,v1=5.3,v2=6.8,va=6.8,vc=6.3,cb=5.8,hp=1.)          # the bed is played in a smaller room: strings a little nearer
AUTO=dict(gtr=[(0,1.),(4,.8),(5.,-1.5),(5.9,-3.),(9.9,-2.5),(11.,1.3),(16,1.3)])      # the guitar steps back while the orchestra plays
class Sheet:
    """a list of rendered notes: (bus, start time, sound)"""
    def __init__(s,seed): s.ev=[]; s.rng=Rng(seed)
    def put(s,bus,t,note,g=1.,hum=0.): y,on=note; s.ev.append((bus,t-on+(s.rng.u(-hum,hum) if hum else 0),y*g))
def gt(s,t,note,v,dur=2.2,alt=0,hum=.007,**k): s.put('gtr',t,guitar(M(note),round(v*s.rng.u(.95,1.05),3),round(dur,3),alt=alt,cents=round(s.rng.u(-2,2),2),**k),hum=hum)
def roll(s,t,notes,v,dur=3.,step=.017,top=1.12):
    """chord, thumb first; the last note falls on the beat"""
    n=len(notes)
    for i,x in enumerate(notes): gt(s,t-(n-1-i)*step,x,v*(top if i==n-1 else .92 if i else 1.),dur,hum=.002)
def st(s,sec,t,note,dur,dyn,bus=None,vol=1.,**k): k['off']=round(k.get('off',.22)+s.rng.u(0,.18),3); s.put(bus or sec.rstrip('t'),t,bow(sec,M(note),round(dur,3),dyn,**k),vol,hum=.006)
# ------------------------------------------------ loop: written for bars 6-9 (12..20 s), t0 = where it starts
def pattern(s,t,bar,v=1.):
    """guitar of the bed. In every chord the open strings b and e ring; the tune note (marked) comes on the second beat"""
    P=[[('F2',.47),('C3',.31),('A3',.35),('A4',.49),('B3',.31),('E4',.36)],[('G2',.47),('D3',.31),('A3',.33),('B4',.51),('D4',.31),('E4',.37)],[('A2',.45),('E3',.31),('B3',.33),('C5',.45),('C4',.30),('E4',.35)],[('A2',.44),('E3',.31),('B3',.33),('C#5',.49),('C#4',.32),('E4',.36)]][bar]
    for i,(n,x) in enumerate(P):
        # a string rings until its neighbour note comes (no two notes a second apart at the same time), otherwise as long as the hand allows
        near=[j-i for j in range(i+1,6) if abs(M(P[j][0])-M(n))<=2]; gt(s,t+i*E,n,x*v,near[0]*E+.02 if near else 2.2 if i==0 else 2.0,alt=(bar+i)%2 if i in (1,2,4,5) else 0)
def bed(s,t0):
    for b in range(4): pattern(s,t0+2*b,b)
    L=2.0; arc=[.22,.25,.28,.27]; nxt=[.25,.28,.27,.22]
    for b,(cb,vc1,vc2,va,v2,v1) in enumerate([('F1','F2','C3','A3','E4','A4'),('G1','G2','D3','B3','D4','B4'),('A1','A2','E3','C4','E4','C5'),('A1','A2','E3','C#4','E4','C#5')]):
        t=t0+2*b; d=[(0,arc[b]),(L+.3,nxt[b])]; k=dict(att=.42,rel=.55,off=.35)
        st(s,'cb',t,cb,L,[(0,arc[b]*.9),(L,nxt[b]*.9)],**k); st(s,'vc',t,vc1,L,d,**k); st(s,'vc',t,vc2,L,[(0,arc[b]*.8),(L,nxt[b]*.8)],**k); st(s,'va',t,va,L,d,**k); st(s,'va',t,v2,L,[(0,arc[b]*.9),(L,nxt[b]*.9)],bus='v2',**k); st(s,'v1',t,v1,L,[(0,arc[b]),(.9,arc[b]+.07),(L+.3,nxt[b])],**k)
    s.put('hp',t0+T(1,5),harp(M('E5'),.30)); s.put('hp',t0+T(3,4),harp(M('B5'),.26))
# ------------------------------------------------ film 0..12 s
def film(s):
    # bars 0-1: sea, drone, one flageolet, the tune alone
    s.put('har',.03,harmonic(M('E4'),.62,3.4))
    st(s,'cb',.05,'A1',4.0,[(0,.16),(2.,.26),(4.,.32)],att=.9,rel=.4,vol=1.8); st(s,'vc',.05,'A2',4.0,[(0,.14),(2.,.22),(4.,.28)],att=.9,rel=.4,vol=1.9); st(s,'vc',.25,'E3',3.8,[(0,.10),(2.,.18),(3.8,.26)],att=1.,rel=.4,vol=1.8)
    for t,n,v,d in [(T(0,2),'E4',.60,.75),(T(0,3),'A4',.70,.68),(T(0,5),'B4',.60,.33),(T(1,0),'C5',.76,.67),(T(1,2),'B4',.58,.33),(T(1,3),'A4',.62,.10)]: gt(s,t,n,v,d,hum=.004)
    gt(s,T(1,3)+.085,'B4',.34,.08,hum=0,start_soft=.004); gt(s,T(1,3)+.165,'A4',.50,1.6,hum=0,start_soft=.003)      # mordent
    for t,n,v,d in [(T(0,3),'A2',.50,2.6),(T(0,4),'E3',.30,1.6),(T(0,5),'A3',.28,1.2),(T(1,0),'A2',.44,1.9),(T(1,1),'E3',.30,1.5),(T(1,1.98),'C4',.30,1.3),(T(1,3),'A2',.46,1.6),(T(1,4),'E3',.30,1.2),(T(1,5),'C4',.32,1.)]: gt(s,t,n,v,d,alt=1 if n in('E3','A2') and t>2.2 else 0)
    # bar 2: the picture opens. e stays, the bass goes to F: the first lift
    roll(s,T(2,0),['F2','C3','A3','E4'],.56,2.1)
    for i,(n,v) in enumerate([('A3',.33),('C4',.34),('E4',.36),('C4',.36),('A3',.36)]): gt(s,T(2,.5+i*.5),n,v,1.2,alt=i%2)
    for i,(n,v) in enumerate([('G2',.54),('D3',.40),('B3',.44),('D4',.48),('G4',.54),('B4',.60)]): gt(s,T(2,3+i*.5),n,v,1.4,alt=i%2)
    up=lambda a,b:[(0,a),(1.,b)]
    for sec,bus,a,b in [('cb',None,'F1','G1'),('vc',None,'F2','G2'),('vc',None,'C3','D3'),('va',None,'A3','B3'),('va',None,'C4','D4'),('v1','v2','E4','G4'),('v1',None,'A4','B4')]:
        q=.10 if sec!='v1' else .14; st(s,sec,4.0,a,1.03,[(0,.20+q),(1.,.50+q)],bus=bus,att=.40,rel=.30); st(s,sec,5.0,b,1.0,[(0,.48+q),(.95,.76+q)],bus=bus,att=.16,rel=.22)
    for sec,bus,a,b in [('vat','va','A4','B4'),('v1t','v1','A5','B5'),('v1t','v2','C5','D5')]: st(s,sec,4.3,a,.75,[(0,.10),(.75,.42)],bus=bus,att=.5,rel=.25); st(s,sec,5.0,b,1.0,[(0,.42),(.95,.72)],bus=bus,att=.15,rel=.2)
    g=['B2','D3','E3','G3','A3','B3','D4','E4','G4','A4','B4','D5','E5','G5','A5','B5','D6','E6']
    for i,n in enumerate(g): x=i/(len(g)-1); t=5.13+.83*(x**.86); s.put('hp',t,harp(M(n),round(.20+.42*x**1.5,3),round(6.0-t,3),rel=.16))      # both hands on the strings at the downbeat
    s.put('cy',6.0-1.35,shot('vcsl/Idiophones/Struck Idiophones/Suspended Cymbal 1/susCymb1_cresc_2s.wav',1.,5.5,1.,hp=300,lp=9000,rel=1.5,lv=(1.,1.6)))
    # bars 3-4: the rock. Tambor, wide strings, flute
    drum(s,[(6.0,.90,3),(T(3,2),.26,2),(T(3,3),.52,2),(T(3,5),.28,2),(8.0,.72,3),(T(4,2),.30,2),(T(4,3),.58,2),(T(4,4),.30,2),(T(4,5),.44,2),(10.,1.02,3)])
    s.put('cb',6.,pizz('cb',M('A1'),.8),.8); s.put('vc',6.,pizz('vc',M('A2'),.75),.7); s.put('cb',10.,pizz('cb',M('A1'),.8),.8); s.put('vc',10.,pizz('vc',M('A2'),.7),.7)
    w=[(0,.78),(.4,.75),(1.2,.77),(2.,.82)]; k=dict(att=.09,rel=.28)
    for sec,bus,n in [('cb',None,'A1'),('vc',None,'A2'),('vc',None,'E3'),('va',None,'A3'),('va',None,'E4'),('va','v2','A4'),('v1',None,'C#5'),('v1',None,'E5')]: st(s,sec,6.,n,1.98,w,bus=bus,**k)
    up1,up2=[(0,.76),(1.,.82)],[(0,.80),(.80,.96)]
    for sec,bus,a,b in [('cb',None,'D2','E2'),('vc',None,'D3','E3'),('vc',None,'A3','B3'),('va',None,'D4','E4'),('va',None,'F#4','G#4')]: st(s,sec,8.,a,1.,up1,bus=bus,att=.1,rel=.25); st(s,sec,9.,b,.80,up2,bus=bus,att=.08,rel=.13)      # a short breath before the title
    for sec,bus,o in [('v1',None,'5'),('va','v2','4')]:
        a5=dict(att=.09,rel=.16); st(s,sec,8.,'D'+o,.98,up1,bus=bus,**a5); st(s,sec,8.,('F#'+o),.98,up1,bus=bus,**a5)
        for i,n in enumerate(['E','F#','G#']): st(s,sec,9+i*E,n+o,E*1.02 if i<2 else .19,.78+.07*i,bus=bus,att=.05,rel=.12,vol=1.5)
    tune(s)
    roll(s,6.,['A2','E3','A3','C#4','E4','A4'],.60,2.4,step=.015)
    for j,(t,ns) in enumerate([(6.,['','E3','A3','C#4','E4','C#4']),(7.,['A2','A3','C#4','E4','A4','E4']),(8.,['D3','A3','D4','F#4','A4','F#4']),(9.,['E2','B3','E4','G#4','B4',''])]):
        for i,n in enumerate(ns): 
            if n: gt(s,t+i*E/2,n,(.52 if i==0 else .40)+(.03*i if j==3 else 0),1.3,alt=i%2)
    castanets(s)
    # bar 5: the title
    roll(s,10.,['A2','E3','A3','C#4','E4','A4'],.62,2.6,step=.018)
    f=[(0,.88),(.22,1.0),(.5,.87),(1.2,.68),(2.2,.42)]; k=dict(att=.07,rel=.8)
    for sec,bus,n in [('cb',None,'A1'),('vc',None,'A2'),('vc',None,'E3'),('va',None,'C#4'),('va',None,'E4'),('va','v2','A4'),('v1','v2','C#5'),('v1',None,'E5'),('v1',None,'A5')]: st(s,sec,10.,n,2.1,f if n!='A5' else [(0,.84),(.22,.95),(.5,.79),(1.4,.50),(2.2,.20)],bus=bus,**k)
    for n in ('A3','E4','C#4'): s.put('hn',10.,horn(M(n),1.8,[(0,.66),(.6,.54),(1.8,.25)],rel=.6,att=.06,off=.12))
    for i,n in enumerate(['A3','C#4','E4','A4','B4','C#5','E5','A5','B5','C#6','E6','A6']): s.put('hp',10.-.10+.055*i,harp(M(n),.50+.012*i,3.),hum=.004)
    for i,(n,v) in enumerate([('A6',.46),('B6',.36),('C#7',.48),('B6',.32),('A6',.36),('E7',.42)]): s.put('gl',10.+i*E/2,glock(M(n),v),hum=.004); s.put('hp',10.+i*E/2,harp(M(n)-12,v+.22,2.2),hum=.004)
    s.put('gl',11.,glock(M('A6'),.20)); s.put('gl',11.+E,glock(M('C#7'),.16)); s.put('cy',10.,shot('vcsl/Idiophones/Struck Idiophones/Mark Trees/Legacy/windchimes_fastAsc1.wav',1.,3.5,.55,hp=2500,rel=1.5,lv=(.2,1.)))
    s.put('gl',6.02,glock(M('E7'),.30)); s.put('gl',6.02+E/2,glock(M('A7'),.18))      # the sun touches the flank
def tune(s):
    """flute with a recorder in it (the sound of the flauta), horn two octaves below"""
    L=[(6.,'A5',2*E,.72),(T(3,2),'B5',E,.66),(7.,'C#6',2*E,.78),(T(3,5),'B5',E,.68),(8.,'A5',1.,.72),(9.,'E6',1.75,[(0,.76),(.8,.84),(1.2,.70),(1.8,.40)])]
    for i,(t,n,d,v) in enumerate(L):
        last=n=='E6'; s.put('fl',t,flute(M(n),round(d-.03,3),v,kind='expvib',rel=.45 if last else .11,att=.02 if i==0 else .03),1.)      # vibrato only when a note is long enough; s.put('fl',t+.004,recorder(M(n),.30,[(0,.80),(.07,.70),(.18,.25),(.30,.0)],rel=.05),.55)
    for t,n in ((5.93,'B5'),(6.945,'D6')): s.put('fl',t,flute(M(n),.05,.62,rel=.04,att=.012),.8); s.put('fl',t,recorder(M(n),.05,.6,rel=.03),.5)       # short grace notes
    for t,n,d,v in [(6.,'A3',2*E,.55),(T(3,2),'B3',E,.50),(7.,'C#4',2*E,.60),(T(3,5),'B3',E,.52),(8.,'A3',1.,.58),(9.,'E4',.98,[(0,.62),(.95,.72)])]: s.put('hn',t,horn(M(n),d-.02,v,att=.06,rel=.16,off=.12))
def drum(s,L):
    B='vcsl/Membranophones/Struck Membranophones/'
    for i,(t,v,k) in enumerate(L):
        s.put('dr',t,shot(B+f'Frame Drum/HDrumL_Hit_v2_rr{i%2+1}_Sum.wav',(1.015,1.006)[i%2],2.2,v**1.2,lp=1500+4500*v))
        if v>.7: s.put('dr',t,shot(B+f'Frame Drum/HDrumL_Hit_v3_rr{i%2+1}_Sum.wav',.915,2.,.40*v,lp=5000)); s.put('dr',t,shot(B+f'Bass Drum 1/BDrumNew_hit_v3_rr{i%2+1}_Sum.wav',1.01,2.,.34*v,lp=600))
def castanets(s):
    """big juniper castanets, two shells that do not quite meet"""
    W='vcsl/Idiophones/Struck Idiophones/Woodblock/'; P=[(8.,.8),(T(4,1),.45),(T(4,1.5),.5),(T(4,2),.7),(9.,.8),(T(4,4),.5),(T(4,4.25),.45),(T(4,4.5),.5),(T(4,4.75),.55),(T(4,5),.85),(10.,.95)]
    for i,(t,v) in enumerate(P):
        for j,(dt,r,g) in enumerate(((0,.80,1.),(.011,.71,.7))): s.put('cs',t+dt,shot(W+['wood_click_mp.wav','wood_click_pp_rr1.wav','wood_click_pp_rr2.wav'][(i+j)%3],r*s.rng.u(.985,1.015),.25,v*g,hp=350,lp=5200,rel=.1,lv=(0,.06)),hum=.004)
# ------------------------------------------------ ending: may begin on every bar line of the loop
def ending(s):
    t=[0.,.35,.70,1.06,1.44,1.86,2.34]      # eighths, slower and slower: from 60 to the calmer beat of the game
    for x,n,v,d in [(t[0],'G#4',.56,.70),(t[2],'B4',.45,.37),(t[3],'D5',.49,.80),(t[5],'C5',.44,.47)]: gt(s,x+.012,n,v,d,hum=.003)
    for x,n,v in [(t[0],'E2',.52),(t[1],'B2',.28),(t[2],'E3',.28),(t[3],'E3',.34),(t[4],'B3',.28),(t[5],'E4',.28)]: gt(s,x,n,v,2.,hum=.004)
    roll(s,t[6],['A2','E3','A3','C4','E4','A4'],.52,3.4,step=.034,top=1.15); s.put('har',t[6]+.62,harmonic(M('E4'),.42,2.6)); s.put('har',t[6]+1.24,harmonic(M('A3'),.34,2.2))
    e=t[6]
    for sec,bus,a,b,v in [('cb',None,'E1','A1',.24),('vc',None,'E2','A2',.26),('vc',None,'B2','E3',.20),('va',None,'G#3','A3',.26),('va','v2','D4','C4',.24),('v1',None,'B4','A4',.28)]:
        st(s,sec,0.05,a,e-.05,[(0,v),(1.2,v+.05),(e,v)],bus=bus,att=.30,rel=.45); st(s,sec,e,b,1.5,[(0,v),(.5,v+.02),(1.5,.06)],bus=bus,att=.32,rel=1.1)
    s.put('hp',e+.31,harp(M('E5'),.26))
