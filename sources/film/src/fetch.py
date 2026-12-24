# loads everything the film takes from other places and puts it where the scripts look for it (400 MB). The list is src/downloads.txt: place below film/, bytes, md5, address. Files that are there and right are not loaded again.
#   python3 -I src/fetch.py [part of a place ...]     for example: src/fetch.py hdri dem parts/ledge
# Licences: Poly Haven CC0; Copernicus DEM GLO-30 (free, with credit); fonts SIL OFL 1.1. See the SOURCES.md of each part.
import sys,os,hashlib,urllib.request,glob,shutil
F=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); bad=0
for l in open(F+'/src/downloads.txt'):
    p,n,m,u=l.split(); f=os.path.join(F,p)
    if len(sys.argv)>1 and not any(q in p for q in sys.argv[1:]): continue
    ok=lambda b:len(b)==int(n) and hashlib.md5(b).hexdigest()==m
    if os.path.exists(f) and ok(open(f,'rb').read()): print('there',p); continue
    os.makedirs(os.path.dirname(f),exist_ok=True); b=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=600).read()
    if ok(b): open(f,'wb').write(b); print('loaded',p,n)
    else: bad+=1; print('NOT AS EXPECTED, not stored:',p,len(b),'bytes instead of',n)
# the ledge reads the relief pictures of its stones from parts/ledge/tex
for f in glob.glob(F+'/parts/ledge/models/*/textures/*_nor_gl_*.jpg')+glob.glob(F+'/models/namaqualand_boulder_02/textures/*_nor_gl_*.jpg'): os.makedirs(F+'/parts/ledge/tex',exist_ok=True); shutil.copy(f,F+'/parts/ledge/tex/')
sys.exit(bad>0)
