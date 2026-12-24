# the proof on the finished files: loop seam, copy at the end, mp3, loudness by ffmpeg, onsets against the bar grid, sea against music
import sys; sys.path.insert(0,'/tmp/vedra/film/parts/score/src'); from look import *; import subprocess,re
w,_=sf.read(S+'/score.wav',dtype='float32'); print('score.wav',w.shape,round(len(w)/SR,3),'s')
def dec(f): r=subprocess.run(['ffmpeg','-v','error','-i',f,'-f','f32le','-ac','2','-ar','48000','-'],capture_output=True,check=True).stdout; return np.frombuffer(r,np.float32).reshape(-1,2)
q=dec(S+'/score.mp3'); n=8*SR; a=12*SR; b=20*SR; k=SR
print('wav: 20+x against 12+x, 1 s, greatest difference %.2e'%np.abs(w[b:b+k]-w[a:a+k]).max(),'| step at the jump 20.0->12.0: %.5f, usual step there %.5f'%(np.abs(w[a]-w[b-1]).max(),np.abs(np.diff(w[a-200:a+200],axis=0)).max()))
c=np.correlate(q[:4*SR].mean(1)[:SR*4],w[int(.5*SR):int(2.5*SR)].mean(1),'valid') if False else None
x=np.fft.irfft(np.fft.rfft(q[:6*SR].mean(1),1<<20)*np.conj(np.fft.rfft(w[:6*SR].mean(1),1<<20))); d=int(np.argmax(x)); d=d-(1<<20) if d>1<<19 else d; print('mp3',q.shape,round(len(q)/SR,3),'s, delay against wav',d,'samples; error %.1f dB'%(20*np.log10(np.sqrt(((q[max(0,d):][:20*SR]-w[:20*SR][:len(q)])**2).mean()/(w[:20*SR]**2).mean()))))
print('mp3: 20+x against 12+x: rms difference %.1f dB below the music'%(10*np.log10((w[a:a+k]**2).mean()/((q[b:b+k]-q[a:a+k])**2).mean())),'| step at the jump %.5f, usual %.5f'%(np.abs(q[a]-q[b-1]).max(),np.abs(np.diff(q[a-200:a+200],axis=0)).max()))
for f in ('score.wav','score.mp3','score_end.wav','score_end.mp3','stems/music.wav','stems/sounds.wav'):
    r=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',f'{S}/{f}','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr; r=r[r.rindex('Summary'):]; g=lambda p:re.search(p,r).group(1); print(f'{f:18s} I {g(r"I:\s+(-?[\d.]+)")} LUFS, LRA {g(r"LRA:\s+(-?[\d.]+)")}, true peak {g(r"Peak:\s+(-?[\d.]+)")} dBFS')
m,_=sf.read(S+'/stems/music.wav',dtype='float32'); s,_=sf.read(S+'/stems/sounds.wav',dtype='float32')
from mix import join; z=np.load(S+'/tmp/parts.npz'); J=lambda ks:sum(join(z['F_'+k],z['L_'+k] if 'L_'+k in z else np.zeros((8*SR,2),np.float32)) for k in ks); y=J(['gtr','dr']); t,d=flux(y,hi=6000); o=[]
for b in range(2,21,2): i=np.flatnonzero(np.abs(t-b)<.055); o.append((b,(t[i[np.argmax(d[i])]]-b)*1000))
print('stroke of guitar and tambor on the bar lines:',' '.join(f'{b}s {v:+.0f}ms' for b,v in o)); P=[(a,v) for a,v in peaks(t,d,.30,.06) if a<4 or a>11.9]; g=np.array([(a-round(a*3)/3)*1000 for a,v in P]); g=g[np.abs(g)<60]; print(len(g),'solo guitar notes against the eighths: mean %+.1f ms, spread %.1f ms'%(g.mean(),g.std()))
z=np.load(S+'/tmp/parts.npz'); from mix import join; sea=join(z['SF_sea'],z['SL_sea']); print('sea below music (LU):',' '.join(f'{a}-{b}s {lufs(m[a*SR:b*SR])-lufs(sea[a*SR:b*SR]):.1f}' for a,b in ((0,4),(4,6),(6,10),(10,12),(12,20))),'| all sounds below music, whole:',round(lufs(m[:20*SR])-lufs(s[:20*SR]),1))
e,_=sf.read(S+'/score_end.wav',dtype='float32'); print('ending',round(len(e)/SR,2),'s, last sample',float(np.abs(e[-1]).max()),'level by half second',[round(float(v)) for v in lufs(e,False)[::5]]); print('clipped samples',int((np.abs(w)>=.999).sum()),'dc',np.round(w.mean(0),6))
