from PIL import Image
import os
B=os.path.dirname(os.path.abspath(__file__)); A=B+'/../game/assets/'; c=Image.open(B+'/out/leaves.png').convert('RGBA'); n=Image.open(B+'/out/leaves_n.png').convert('RGB')
c.save(A+'gx_flora_cards.webp',quality=82,alpha_quality=80,method=6,exact=True); n.resize((1024,512),Image.LANCZOS).save(A+'gx_flora_relief.webp',quality=80,method=6)
Image.merge('RGBA',[x.resize((1024,512),Image.LANCZOS) for x in c.split()]).save(A+'gx_flora_cards_m.webp',quality=82,alpha_quality=80,method=6,exact=True)
for f in ('gx_flora_cards','gx_flora_relief','gx_flora_cards_m'): print(f,os.path.getsize(A+f+'.webp'))
