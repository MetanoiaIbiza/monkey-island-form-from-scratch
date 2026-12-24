"""Makes the six whole files of the film again from the pieces in the game, without computing a picture anew:  python3 -I join.py <out folder> [game folder]
The .mp4 files are there as a whole. Each .webm is put together from its four pieces; the pieces end at 20 s, where the loop starts again, so its first 21 pictures are added at the end, as in the rendered film. Needs ffmpeg."""
import os,shutil,subprocess,sys,tempfile
OUT=sys.argv[1]; M=(sys.argv[2] if len(sys.argv)>2 else '/tmp/vedra/game')+'/media'; os.makedirs(OUT,exist_ok=True); ff=lambda *a: subprocess.run(['ffmpeg','-v','error','-y',*a],check=True)
for g in 'pol':
    shutil.copy(f'{M}/intro_{g}.mp4',OUT)
    with tempfile.TemporaryDirectory() as T:
        ff('-i',f'{M}/intro_{g}_3.webm','-c','copy','-frames:v','21',f'{T}/again.webm'); n=[120,120,120,240,21]      # pictures in each part, 30 a second
        open(f'{T}/list.txt','w').write(''.join(f"file '{os.path.abspath(f)}'\nduration {k/30:.6f}\n" for f,k in zip([f'{M}/intro_{g}_{i}.webm' for i in range(4)]+[f'{T}/again.webm'],n)))
        ff('-f','concat','-safe','0','-i',f'{T}/list.txt','-c','copy',f'{OUT}/intro_{g}.webm')
    print(f'intro_{g}.mp4 and intro_{g}.webm are in {OUT}')
