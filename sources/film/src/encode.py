# film pictures (square PNG 1920 x 1920) -> the three formats as H.264 and VP9, posters.  post/venv/bin/python -I src/encode.py pics=out/m1_f fmt=p|o|l codec=ffv1|h264|vp9 out=out/mid [poster=1] [crf=21] [scale=1] [a=0 b=621]
import sys,os,subprocess,numpy as np,cv2,math
F='/tmp/vedra/film'; a=dict(x.split('=',1) for x in sys.argv[1:]); D=os.path.join(F,a['pics']); f=a['fmt']; W,H=dict(p=(1080,1920),o=(1440,1440),l=(1920,1080))[f]; W,H=[round(v*float(a.get('scale',1))/2)*2 for v in (W,H)]; X=a.get('ext','png'); N0,N1=int(a.get('a',0)),int(a.get('b',621)); O=os.path.join(F,a['out']); os.makedirs(O,exist_ok=True); cv2.setNumThreads(1)
def band(t):
    w=min(max((t-5.5)/5,0),1); w=w*w*(3-2*w); return .5-.28125+w*.0625
def cut(im,i):
    """the master picture is square, of any size; every format is cut out of it and brought to its size"""
    t=(i if i<600 else i-240)/30; N=im.shape[0]
    if f=='p':      # upright: at the end the cut moves 56 (of 1080) to the right, so that the lantern is whole on long narrow phones, which show only the middle of the picture. intro.js sunAt() knows this way
        w=min(max((t-10.2)/1.8,0),1); w=w*w*(3-2*w); x=(.21875+56/1920*w)*N; k=.5625*N/W
        if w>0 and w<1 or abs(N-1920)>1 or W!=1080: return cv2.warpAffine(im,np.float32([[k,0,x+(k-1)/2],[0,k,(k-1)/2]]),(W,H),flags=(cv2.INTER_AREA if k>1.3 else cv2.INTER_LANCZOS4)|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
        c=im[:,int(round(x)):int(round(x))+1080]
    elif f=='o': c=im
    else:
        y=band(t)*N; k=N/1920*(1920/W); M=np.float32([[k,0,0],[0,k,y]])      # sub-pixel exact, so the band moves smoothly
        M[0,2]=(k-1)/2; M[1,2]=y+(k-1)/2; return cv2.warpAffine(im,M,(W,H),flags=(cv2.INTER_AREA if k>1.3 else cv2.INTER_LANCZOS4)|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
    return c if c.shape[:2]==(H,W) else cv2.resize(c,(W,H),interpolation=cv2.INTER_AREA if N>H else cv2.INTER_CUBIC)
base=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-an','-pix_fmt','yuv420p','-vf','scale=out_color_matrix=bt709:out_range=tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv']
if a['codec']=='h264': q=base+['-c:v','libx264','-preset',a.get('preset','slow'),'-crf',a.get('crf','21'),'-profile:v','high','-level','4.2' if f!='o' else '4.0','-maxrate',a.get('max','9M'),'-bufsize','12M','-g','120','-sc_threshold','0','-force_key_frames','0,4,8,12,16,20','-x264-params','aq-mode=3:aq-strength=0.9:deblock=-1,-1','-movflags','+faststart',f'{O}/intro_{f}.mp4']
elif a['codec']=='ffv1': q=base+['-c:v','ffv1','-level','3','-g','1','-slices','4','-threads','2',f'{O}/mid_{f}.mkv']      # lossless in-between file, so that settings can be tried without cutting the pictures again
else: q=base+['-c:v','libvpx-vp9','-crf',a.get('crf','31'),'-b:v','0','-row-mt','1','-threads',a.get('threads','2'),'-cpu-used',a.get('speed','2'),'-g','240','-force_key_frames','0,4,8,12,16,20','-tile-columns','2',f'{O}/intro_{f}.webm']
p=subprocess.Popen(q,stdin=subprocess.PIPE)
for i in range(N0,N1):
    im=cv2.imread(f'{D}/{i if i<600 else i-240:04d}.{X}')      # the end of the file shows the start of the loop again
    if im is None: raise SystemExit(f'picture {i} is missing')
    c=cut(im,i); p.stdin.write(np.ascontiguousarray(c).tobytes())
    if i==360 and a.get('poster')=='1': cv2.imwrite(f'{O}/intro_{f}.png',c)
p.stdin.close(); print('exit',p.wait(),q[-1],os.path.getsize(q[-1])/1e6 if os.path.exists(q[-1]) else '-','MB')
