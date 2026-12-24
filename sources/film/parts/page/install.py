#!/usr/bin/env python3
"""Puts a finished film into the game folder:  python3 -I install.py <folder with intro_{p,o,l}.{mp4,webm}> [game folder] [tag, for test files]
Cuts every file at its key pictures into four pieces without computing anything anew (about 0-4, 4-8, 8-12, 12-20 s), makes the title pictures and the two tiny ones inside index.html,
writes the list of the pieces into intro.js, copies lettering and score from parts/title and parts/score, and says what is wrong with the files. Needs ffmpeg and PIL.
Only lettering and score:  python3 -I install.py -"""
import sys,os,subprocess,json,base64,io,shutil,re
from PIL import Image
S='/tmp/vedra'; SRC=sys.argv[1]; GAME=sys.argv[2] if len(sys.argv)>2 else S+'/game'; TAG=sys.argv[3] if len(sys.argv)>3 else ''; M=GAME+'/media'; os.makedirs(M,exist_ok=True); FPS=30; bad=[]; film={}; WANT=[0,4,8,12]
run=lambda *a: subprocess.run(a,check=True,capture_output=True).stdout
def packets(f): return [(float(p['pts_time']),'K' in p['flags'],int(p['size'])) for p in json.loads(run('ffprobe','-v','error','-select_streams','v:0','-show_entries','packet=pts_time,flags,size','-of','json',f))['packets']]
def boxes(d,a,e):
    while a+8<=e:
        n=int.from_bytes(d[a:a+4],'big'); yield d[a+4:a+8],a+8,a+n; a+=n
def retime(f,show):
    """H.264 pieces: ffmpeg's cut without computing makes the first picture three times as long and everything behind it late. Here every picture gets its true time again: one step of decoding after the other from 0,
    the time it is shown as an offset (it may be negative: trun version 1, as in CMAF). show = picture numbers of the piece in the order of the file"""
    d=bytearray(open(f,'rb').read()); step=round(float(run('ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=time_base','-of','csv=p=0',f).decode().strip().strip(',').split('/')[1])/FPS); i=0
    I=lambda a:int.from_bytes(d[a:a+4],'big')
    for k,a,e in boxes(d,0,len(d)):
        if k!=b'moof': continue
        for k2,a2,e2 in boxes(d,a,e):
            if k2!=b'traf': continue
            for k3,a3,e3 in boxes(d,a2,e2):
                if k3==b'tfdt': d[a3+4:e3]=(i*step).to_bytes(e3-a3-4,'big')
                if k3!=b'trun': continue
                fl=I(a3)&0xffffff; n=I(a3+4); q=a3+8+4*bool(fl&1)+4*bool(fl&4); w=4*sum(bool(fl&b) for b in (0x100,0x200,0x400,0x800)); assert fl&0x800,'no offsets in the file'; d[a3]=1
                for _ in range(n):
                    if fl&0x100: d[q:q+4]=step.to_bytes(4,'big')
                    d[q+w-4:q+w]=((show[i]-i)*step).to_bytes(4,'big',signed=True); q+=w; i+=1
    assert i==len(show),(i,len(show)); open(f,'wb').write(d)
def picture(f,t): return Image.open(io.BytesIO(run('ffmpeg','-v','error','-ss',f'{t:.3f}','-i',f,'-frames:v','1','-f','image2pipe','-c:v','png','-'))).convert('RGB')
def webp(im,q): b=io.BytesIO(); im.save(b,'WEBP',quality=q,method=6); return b.getvalue()
for g in 'pol':
    film[g]={}
    for e in ('webm','mp4'):
        f=f'{SRC}/intro_{g}{TAG}.{e}'
        if not os.path.exists(f): bad.append(f'{os.path.basename(f)} is missing'); continue
        pk=packets(f); keys=sorted(round(t*FPS) for t,k,_ in pk if k); n=len(pk); rate=sum(s for *_,s in pk)*8/(n/FPS)/1e6; start=sum(s for t,_,s in pk if t<2)
        for k in (0,360,600):
            if k not in keys: bad.append(f'{os.path.basename(f)}: no key picture at {k/FPS:g} s')
        cuts=[]
        for w in WANT:
            c=[k for k in keys if abs(k-w*FPS)<=30 and k<=360]; c=min(c,key=lambda k:abs(k-w*FPS)) if c else None
            if c is not None and c not in cuts: cuts.append(c)
            elif c is None: bad.append(f'{os.path.basename(f)}: no key picture near {w} s, the pieces get longer')
        if 360 not in cuts: continue
        rows=[]
        for i,c in enumerate(cuts):
            end=cuts[i+1] if i+1<len(cuts) else 600; out=f'{M}/intro_{g}_{i}.{e}'
            fr=['-movflags','+frag_keyframe+empty_moov+default_base_moof+negative_cts_offsets'] if e=='mp4' else ['-cluster_time_limit','600']
            run('ffmpeg','-v','error','-y','-ss',f'{c/FPS+.002:.3f}','-i',f,'-c','copy','-an','-frames:v',str(end-c),'-avoid_negative_ts','make_zero',*fr,out)
            if e=='mp4': at=next(i for i,(t,_,_s) in enumerate(pk) if round(t*FPS)==c); retime(out,[round(t*FPS)-c for t,*_ in pk[at:at+end-c]])
            q=packets(out); first=min(t for t,*_ in q) if e=='webm' else 0      # (ffprobe moves H.264 with negative offsets by its own two pictures; browsers do not. tests/page/t_pieces.js looks at every picture)
            if len(q)!=end-c or not q[0][1] or first>.003: bad.append(f'{os.path.basename(out)}: {len(q)} pictures instead of {end-c}, starts at {first:.3f}, key {q[0][1]}')
            rows.append([round(c/FPS,4),os.path.getsize(out)]+([round(first,4)] if first>.001 else []))      # third number: only if the pictures of a piece came later than it begins
        for j in range(len(rows),4):
            old=f'{M}/intro_{g}_{j}.{e}'
            if os.path.exists(old): os.remove(old)
        film[g][e]=rows; print(f'{g} {e}: {n} pictures, {os.path.getsize(f)/1e6:.1f} MB, {rate:.1f} Mbit/s, first 2 s {start/1e6:.2f} MB, pieces '+' '.join(f'{b/1e6:.2f}' for _,b,*_ in rows)+' MB')
        if rate>2.6: bad.append(f'{os.path.basename(f)}: {rate:.1f} Mbit/s is much for phones and slow lines (aim at 2 to 2.5)')
        if e=='mp4': shutil.copy(f,f'{M}/intro_{g}.mp4')
    best=next((x for x in (f'{SRC}/intro_{g}{TAG}.png',) if os.path.exists(x)),None); src=next((f'{SRC}/intro_{g}{TAG}.{e}' for e in ('mp4','webm') if os.path.exists(f'{SRC}/intro_{g}{TAG}.{e}')),None)
    if best or src: d=webp(Image.open(best).convert('RGB') if best else picture(src,12.0),76); open(f'{M}/intro_{g}.webp','wb').write(d); print(f'{g} title picture {len(d)//1000} kB')
src=next((f'{SRC}/intro_o{TAG}.{e}' for e in ('mp4','webm') if os.path.exists(f'{SRC}/intro_o{TAG}.{e}')),None)
if src:
    h=open(GAME+'/index.html',encoding='utf-8').read()
    for i,t in enumerate((1.2,12.0)):
        b=webp(picture(src,t).resize((26,26),Image.LANCZOS),62); u='data:image/webp;base64,'+base64.b64encode(b).decode(); h=re.sub(r'url\((data:image/webp;base64,[^)]*)?\)/\*T%d\*/'%i,lambda m:'url(%s)/*T%d*/'%(u,i),h); print('tiny',i,len(u),'characters')
    open(GAME+'/index.html','w',encoding='utf-8').write(h)
# the smaller kind of file stands first in the list (index.html still prefers the one the device decodes in its chip)
if all(film[g].get(e) for g in film for e in ('webm','mp4')):
    size={e:sum(r[1] for g in film for r in film[g][e]) for e in ('webm','mp4')}; order=sorted(size,key=size.get); h=open(GAME+'/index.html',encoding='utf-8').read(); h=re.sub(r'/\*PREF\*/.*?/\*END\*/',lambda m:"/*PREF*/['%s','%s']/*END*/"%tuple(order),h); open(GAME+'/index.html','w',encoding='utf-8').write(h); print('first choice',order[0],{k:round(v/3e6,2) for k,v in size.items()},'MB each')
# lettering and score, if they have just been made anew (otherwise those in the game stay). ".cap" is also a class of the game (form "You and your dog"), so the captions of the film get a name of their own
def copy_if(a,b):
    if os.path.exists(a): shutil.copy(a,b); return True
T,Z=S+'/film/parts/title',S+'/film/parts/score'
if os.path.exists(T+'/title.js'):
    js=open(T+'/title.js',encoding='utf-8').read(); css=open(T+'/title.css',encoding='utf-8').read(); assert re.search(r"el\('p', 'f?cap', root\)",js),'title.js has changed: look for the class of the captions'
    open(M+'/title.js','w',encoding='utf-8').write(js.replace("el('p', 'cap', root)","el('p', 'fcap', root)")); open(M+'/title.css','w',encoding='utf-8').write(re.sub(r'\.cap\b','.fcap',css))
    copy_if(T+'/vedra-text.woff2',M+'/vedra-text.woff2'); copy_if(T+'/vedra-text-OFL.txt',M+'/vedra-text-OFL.txt')
    for l in ('en','es'):
        for k in ('','_lit','_w','_w_lit'): copy_if(f'{T}/title_{l}{k}.webp',f'{M}/title_{l}{k}.webp')
wide=all(os.path.exists(f'{M}/title_{l}_w.webp') for l in ('en','es'))      # broad windows get a title of their own, if there is one
for f in ('score.mp3','score_end.mp3'): print(f,'copied' if copy_if(f'{Z}/{f}',f'{M}/{f}') else 'not there yet')
j=open(GAME+'/intro.js',encoding='utf-8').read(); j=re.sub(r"/\*WIDE\*/.*?/\*END\*/",lambda m:"/*WIDE*/'%s'/*END*/"%('_w' if wide else ''),j)
if any(film[g] for g in film): j=re.sub(r'/\*FILM\*/.*?/\*END\*/',lambda m:'/*FILM*/'+json.dumps(film,separators=(',',':')).replace('"','')+'/*END*/',j)
open(GAME+'/intro.js','w',encoding='utf-8').write(j)
print('\n'.join('!! '+b for b in bad if SRC!='-' ) or 'all fine')
