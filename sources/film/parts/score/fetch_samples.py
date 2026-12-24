# Gets the recordings of the instruments from GitHub at exactly the versions used here and checks each file:
#   python3 -I fetch_samples.py          the recordings that sound in the film music (samples_used.txt)
#   python3 -I fetch_samples.py all      all recordings that were measured (samples.json), useful for changing the notes; about 1 GB
import hashlib,os,subprocess,sys,time,urllib.parse,urllib.request
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__))
FROM={'guitar':'freepats/spanish-classical-guitar/6f4eb1b092acc88f5448cea1a0001bd07b971af8','vcsl':'sgossner/VCSL/c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e','vsco':'sgossner/VSCO-2-CE/440300901dfe9275fd84e0b7763af1f8443ae62e'}
SUM=dict(reversed(l.rstrip('\n').split('  ',1)) for l in open(HERE+'/samples.sha256',encoding='utf-8'))
want=sorted(SUM) if 'all' in sys.argv[1:] else open(HERE+'/samples_used.txt',encoding='utf-8').read().split('\n')[:-1]
want+=[k+'/LICENSE' for k in FROM]
def get(p):
    f=f'{HERE}/smp/{p}'; ok=lambda b: p not in SUM or hashlib.sha256(b).hexdigest()==SUM[p]
    if os.path.exists(f) and ok(open(f,'rb').read()): return 0
    lib,path=p.split('/',1); url=f'https://raw.githubusercontent.com/{FROM[lib]}/{urllib.parse.quote(path)}'
    for i in range(5):
        try:
            b=urllib.request.urlopen(url,timeout=60).read()
            if not ok(b): raise OSError('the file has changed')
            os.makedirs(os.path.dirname(f),exist_ok=True); open(f+'.part','wb').write(b); os.replace(f+'.part',f); return len(b)
        except OSError as e:
            if i==4: print('!!',p,e); return -1
            time.sleep(2**i)
# sea and wind are the recordings of the game itself (needs ffmpeg)
os.makedirs(HERE+'/smp/amb',exist_ok=True)
for n in ('waves','wind'): subprocess.run(['ffmpeg','-v','error','-y','-i',f'/tmp/vedra/game/assets/audio/amb_{n}.mp3','-ar','48000','-c:a','pcm_f32le',f'{HERE}/smp/amb/{n}.wav'],check=True)
with ThreadPoolExecutor(2) as pool: r=list(pool.map(get,want))
print(sum(n>0 for n in r),'files loaded,',r.count(0),'were there already,',r.count(-1),'failed,',round(sum(n for n in r if n>0)/1e6),'MB'); sys.exit(1 if -1 in r else 0)
