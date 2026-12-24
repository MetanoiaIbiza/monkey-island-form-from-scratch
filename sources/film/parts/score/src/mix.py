import sys; sys.path.insert(0,'/tmp/vedra/film/parts/score/src')
# sheet -> stems -> film (0-21 s) and ending. usage: mix.py [fast]
from score import *
import sys,os,json,time,subprocess
X0=11.3          # from here to 12.0 the film dissolves into the end of the loop
def render(sheet,sec,offs=(0.,)):
    b={}
    for bus,t,y in sheet.ev:
        if bus not in b: b[bus]=Bus(sec)
        for o in offs: b[bus].add(y,t+o)
    return {k:v.x for k,v in b.items()}
_ir=None
def stems(b,auto=False,plus={}):
    """dry sound with place, first echoes and the common room for every bus"""
    global _ir
    if _ir is None: _ir=room()
    o={}
    for i,(k,x) in enumerate(b.items()):
        _,pan,wd,pl,send,er=MIX[k]; g=db(GAIN[k]+plus.get(k,0)); x=EQ.get(k,lambda q:q)(x)
        if auto and k in AUTO: x=x*db(curve(AUTO[k],len(x)))[:,None].astype(np.float32)
        y=place(x,pan,wd)*g; wet=conv(flt(place(x,pan*.6,.8)*g,'high',110,1),_ir)*db(send)*1.; o[k]=y+conv(y,echoes(*pl,seed=i+3))*er*.5+wet
    return o
EQ=dict(gtr=lambda x:shelf(bell(bell(flt(x,'high',55,2),240,-1.5,1.),3200,1.5,.8),8000,2.),v1=lambda x:shelf(flt(x,'high',170,2),5000,2.5),v2=lambda x:shelf(flt(x,'high',150,2),5000,2.5),va=lambda x:shelf(flt(x,'high',110,2),4500,2.),vc=lambda x:bell(flt(x,'high',45,2),220,-1.5,1.),cb=lambda x:flt(x,'high',30,2),
    fl=lambda x:shelf(flt(x,'high',350,2),3500,1.5),hn=lambda x:flt(x,'high',90,2),hp=lambda x:flt(x,'high',110,2),gl=lambda x:flt(x,'high',700,2),dr=lambda x:bell(bell(flt(x,'high',32,2),82,-2.,1.2),270,3.,.9),har=lambda x:flt(x,'high',200,2))
def ride(x,amt,fast=.11,slow=1.2):
    """a hand on the fader of a string group in the bed: evens out the slow interference of few players in a big room. Runs in a circle, so the loop stays exact"""
    e=np.sqrt(np.maximum(uniform_filter1d((flt(np.concatenate([x,x]),'high',120,1)[len(x):].astype(np.float64)**2).mean(1),int(fast*SR),mode='wrap'),1e-11)); m=np.exp(uniform_filter1d(np.log(e),int(slow*SR),mode='wrap')); return x*uniform_filter1d(np.clip((m/e)**amt,.4,2.6),int(.04*SR),mode='wrap')[:,None].astype(np.float32)
RIDE=dict(v1=.70,v2=.65,va=.6,vc=.45)
def fold(L):
    """three rounds of the loop -> one round in the steady state (all tails of the round before are in it)"""
    a=int(8*SR); return L[a:2*a]
def join(F,L):
    """film with its tail and the endless loop -> 0..21 s. After 12.0 there is nothing but the loop, so 20+x = 12+x exactly"""
    n=int(21*SR); a,b=int(X0*SR),12*SR; l=8*SR; out=np.zeros((n,2),np.float32); out[:b]=F[:b]; u=np.arange(b-a)/(b-a); g=(.5+.5*np.cos(np.pi*u**1.5))[:,None]      # late and smooth: the great chord is damped just before the harmony changes
    pre=L[l-(b-a):l]; out[a:b]=F[a:b]*g+pre*(1-g); out[b:b+l]=L; out[b+l:]=L[:n-b-l]; return out.astype(np.float32)
def build():
    t=time.time(); f=Sheet(11); film(f); lp=Sheet(23); bed(lp,0.)
    # the guitar of the title bar is already the last bar of the loop: same notes, same hands
    f.ev+=[(k,x+12-8,y) for k,x,y in lp.ev if k in('gtr',) and x>=5.9]
    e=Sheet(37); ending(e); print('notes',len(f.ev),len(lp.ev),len(e.ev),round(time.time()-t,1),'s',flush=True)
    F=stems(render(f,16.),True); L={k:(lambda q:ride(q,RIDE[k]) if k in RIDE else q)(fold(v)) for k,v in stems(render(lp,24.5,(0.,8.,16.)),plus=LGAIN).items()}; Z=stems(render(e,8.),plus=LGAIN); print('room',round(time.time()-t,1),'s',flush=True); return F,L,Z

FILM=21*SR
AIR=lambda x:shelf(x,6500,2.).astype(np.float32)      # a little air over everything (same for film, loop and ending)
def deliver(F,L,Z,target=-17.,ceil=-2.1):
    """music and sounds to files. Only the film part goes through the limiter, the loop stays untouched and so repeats exactly"""
    from sounds import build_sounds,LV
    z=lambda d,n:sum((v[:n] for v in d.values()),np.zeros((n,2),np.float32)); mf,ml=z(F,16*SR),z(L,8*SR); sF,sL=build_sounds(); xf,xl=z(sF,16*SR),z(sL,8*SR); g=0.
    for _ in range(4):
        a,red=limiter(mf*db(g),db(ceil)*.985); m=join(a,ml*db(g)); q=target-lufs((m+join(xf,xl))[:20*SR]); g+=q
        if abs(q)<.03: break
    a,red=limiter(mf*db(g),db(ceil)*.985); m=join(a,ml*db(g)); x=join(xf,xl); k=int(.03*SR); x[:k]*=np.linspace(0,1,k)[:,None]; end=z(Z,8*SR)*db(g); ne=int(5.*SR); end=(end[:ne]*(edge(ne,.002,1.2)*db(curve([(0,-.8),(1.9,-2.4),(3.2,-3.6),(5.,-6.)],ne)))[:,None]).astype(np.float32); t=int(.25*SR); post=lambda y:np.concatenate([y,y[13*SR:13*SR+t]*np.linspace(1,0,t)[:,None]]).astype(np.float32)
    # the ending sinks towards the much softer guitar of the game
    # 12.0 is touched by the fade above only before 0.03 s, so 20..21 stays an exact copy of 12..13
    os.makedirs(S+'/stems',exist_ok=True); w=lambda f,y:sf.write(f,y,SR,subtype='PCM_24'); score=m+x; w(S+'/stems/music.wav',post(m)); w(S+'/stems/sounds.wav',post(x)); w(S+'/score.wav',post(score)); w(S+'/score_end.wav',end)
    for n in ('score','score_end'): subprocess.run(['ffmpeg','-v','error','-y','-i',f'{S}/{n}.wav','-c:a','libmp3lame','-b:a','192k','-write_xing','1',f'{S}/{n}.mp3'],check=True)
    np.savez(S+'/tmp/parts.npz',g=g,red=red,**{'F_'+k:v*db(g) for k,v in F.items()},**{'L_'+k:v*db(g) for k,v in L.items()},**{'SF_'+k:v for k,v in sF.items()},**{'SL_'+k:v for k,v in sL.items()})
    print('gain',round(g,2),'dB, limiter at most',round(red,2),'dB, loudness',round(lufs(score[:20*SR]),2),'true peak',round(20*np.log10(tpeak(score)),2),'| ending',round(lufs(end),1),round(20*np.log10(tpeak(end)),2)); return m,x,score,end,g
if __name__=='__main__':
    F,L,Z=build(); F={k:AIR(v) for k,v in F.items()}; L={k:AIR(np.concatenate([v,v]))[len(v):] for k,v in L.items()}; Z={k:AIR(v) for k,v in Z.items()}; m,x,score,end,g=deliver(F,L,Z); n=16*SR; keys=sorted(set(F)|set(L)); zF=lambda k:F.get(k,np.zeros((n,2),np.float32)); zL=lambda k:L.get(k,np.zeros((8*SR,2),np.float32))
    print('momentary, every half second:',[round(float(v)) for v in lufs(m,False)[::5]]); print('sounds minus music, every half second:',[round(float(b-a)) for a,b in zip(lufs(m,False)[::5],lufs(x,False)[::5])])
    R_=((0,4),(4,6),(6,8),(8,10),(10,12),(12,20)); print('      ',*(f'{a}-{b}s'.rjust(7) for a,b in R_)); J={k:join(zF(k),zL(k))*db(g) for k in keys}
    for k in keys+['MUSIC','SOUNDS']: q=J.get(k,m if k=='MUSIC' else x); print(f'{k:6s}',*(f'{lufs(q[a*SR:b*SR]):7.1f}' for a,b in R_))
    from sounds import build_sounds
    sF,sL=build_sounds()
    for k in sF: q=join(sF[k],sL.get(k,np.zeros((8*SR,2),np.float32))); print(f'{k:6s}',*(f'{lufs(q[a*SR:b*SR]):7.1f}' for a,b in R_))
