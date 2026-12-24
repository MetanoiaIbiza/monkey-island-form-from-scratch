# pictures side by side: mont.py out.jpg <height> a.jpg b.jpg ...
import sys
from PIL import Image,ImageDraw
out,h,*fs=sys.argv[1:]; h=int(h); im=[]
for f in fs:
    try: i=Image.open(f).convert('RGB'); im.append((i.resize((round(i.width*h/i.height),h)),f))
    except Exception as e: print(f,e)
W=sum(i.width+6 for i,_ in im); S=Image.new('RGB',(W,h+16),(20,20,20)); x=0; d=ImageDraw.Draw(S)
for i,f in im: S.paste(i,(x,16)); d.text((x+2,2),f.split('/')[-1][:-4],fill=(255,255,255)); x+=i.width+6
S.save(out,quality=88)
