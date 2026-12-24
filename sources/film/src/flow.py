# finishes the film while it is still being computed: every stretch of 20 pictures as soon as all computed pictures it needs are there.
# python3 -I src/flow.py <name> [size=1920] [until=600] [nice=15]     several may run at the same time (a folder per stretch is the lock); ends when everything is finished
import os,sys,subprocess,time,shutil
F='/tmp/vedra/film'; n=sys.argv[1]; a=dict(x.split('=',1) for x in sys.argv[2:]); size=a.get('size','1920'); until=int(a.get('until',600)); d=f'{F}/out/{n}'; o=f'{F}/out/{n}_f'; L=f'{F}/out/{n}_lock'; os.makedirs(o,exist_ok=True); os.makedirs(L,exist_ok=True); STEP=20
have=lambda i:os.path.exists(f'{d}/{i:04d}.exr')
def ready(c):
    x0,x1=c*STEP-7,c*STEP+STEP+7
    if x1>326 and not os.path.exists(d+'/base.npz'): return False          # from 11 s on the still things come from the mean of the whole loop
    return all(have(i) for i in range(max(0,x0),min(600,x1)) if i%2==0 or 236<=i<=313)
alive=lambda p:os.path.exists(f'/proc/{p}')
while True:
    left=[c for c in range(0,(until+STEP-1)//STEP) if not os.path.exists(f'{L}/{c}/done')]
    if not left: break
    for c in left:
        k=f'{L}/{c}'
        if os.path.isdir(k):
            try: p=open(k+'/pid').read()
            except OSError: continue
            if p and not alive(p): shutil.rmtree(k)          # the process that had it was stopped
            else: continue
        if not ready(c): continue
        try: os.mkdir(k)
        except FileExistsError: continue
        open(k+'/pid','w').write(str(os.getpid())); t=time.time()
        r=subprocess.run(['nice','-n',a.get('nice','15'),F+'/post/venv/bin/python','-I',F+'/src/post.py',f'frames=out/{n}',f'out=out/{n}_f',f'a={c*STEP}',f'b={c*STEP+STEP}','fill=1','calm=2',f'size={size}','ext=png','again=1'],cwd=F,capture_output=True,text=True)
        good=r.returncode==0 and all(os.path.exists(f'{o}/{i:04d}.png') for i in range(c*STEP,c*STEP+STEP)); print(time.strftime('%H:%M:%S',time.gmtime()),f'{c*STEP}-{c*STEP+STEP-1}','finished' if good else 'FAILED '+r.stderr[-400:],round(time.time()-t),'s',' '.join(l.strip() for l in r.stdout.split('\n') if 'dots' in l),flush=True)
        if good: open(k+'/done','w').write('1')
        else: time.sleep(20); shutil.rmtree(k)
        break
    else: time.sleep(8)
print('ALL FINISHED',len([f for f in os.listdir(o) if f.endswith('.png')]),flush=True)
