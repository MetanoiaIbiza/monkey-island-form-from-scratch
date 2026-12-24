# Makes the small test film in this folder: every picture carries its number as ten black and white blocks, so a test can tell which picture is on.
#   python3 tests/page/film/make.py [folder with install.py]        needs ffmpeg, numpy and Pillow, takes about a minute
# Results: intro_p_code.webm (whole film), intro_p_0..3.webm and .mp4 (the four pieces the page loads) and pieces.txt (the list of the pieces, as in game/intro.js)
import os,re,shutil,subprocess,sys,tempfile,math,numpy as np
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.abspath(HERE+'/../../..'); CUT=(sys.argv[1] if len(sys.argv)>1 else ROOT+'/sources/film/parts/page')+'/install.py'
W,H,FPS,N=540,960,30,621                       # 0-12 s film, 12-20 s loop, and a few pictures of the next round, like the real film
base=np.asarray(Image.open(ROOT+'/game/media/intro_p.webp').convert('RGB').resize((W,H),Image.LANCZOS),np.float32); yy=np.mgrid[0:H,0:W][0].astype(np.float32)
def frame(n):
    t=n/FPS; k=1+.03*math.sin(2*math.pi*(t-12)/8)*np.clip(1-yy/600,0,1)[...,None] if t>=12 else 1; im=np.clip(base*k*(min(1,.25+t/9) if t<12 else 1),0,255).astype(np.uint8)
    w=30; x0,y0=120,450; im[y0-9:y0+w+9,x0-9:x0+10*w+9]=(255,0,0)
    for b in range(10): im[y0:y0+w,x0+b*w:x0+(b+1)*w]=255 if n>>(9-b)&1 else 0
    return im.tobytes()
with tempfile.TemporaryDirectory() as T:
    src=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-pix_fmt','yuv420p','-force_key_frames','expr:not(mod(n,120))']
    a=subprocess.Popen(src+['-c:v','libx264','-preset','veryfast','-profile:v','high','-crf','30','-g','120','-movflags','+faststart',f'{T}/intro_p_code.mp4'],stdin=subprocess.PIPE)
    b=subprocess.Popen(src+['-c:v','libvpx-vp9','-deadline','realtime','-cpu-used','8','-row-mt','1','-crf','40','-b:v','0','-g','120','-cluster_time_limit','1000','-cues_to_front','1',f'{T}/intro_p_code.webm'],stdin=subprocess.PIPE)
    for n in range(N): f=frame(n); a.stdin.write(f); b.stdin.write(f)
    for p in (a,b): p.stdin.close(); assert p.wait()==0
    os.makedirs(T+'/game/media'); [shutil.copy(f'{ROOT}/game/{f}',T+'/game/') for f in ('index.html','intro.js')]
    print(subprocess.run([sys.executable,'-I',CUT,T,T+'/game','_code'],capture_output=True,text=True,check=True).stdout)      # complaints about the other two shapes are expected: only the upright one is made
    for i in range(4):
        for e in ('webm','mp4'): shutil.copy(f'{T}/game/media/intro_p_{i}.{e}',HERE)
    shutil.copy(f'{T}/intro_p_code.webm',HERE); open(HERE+'/pieces.txt','w').write(re.search(r'/\*FILM\*/\{(p:\{.*?\})',open(T+'/game/intro.js',encoding='utf-8').read())[1]+'\n')
print(sum(os.path.getsize(f'{HERE}/{f}') for f in os.listdir(HERE))//1024,'KB in',HERE)
