# finds the places of the whitecaps (steepest crests, far apart) once and stores them in caps2.npy; run after sea_pre.py and sea_pre_far.py: ../fit/venv/bin/python -I parts/sea/caps_pre.py
import os,sys,math,time,types,numpy as np
S='/tmp/vedra'; F=S+'/film'; D=F+'/parts/sea/'; os.path.exists(D+'caps2.npy') and os.remove(D+'caps2.npy')      # sea.py searches the places itself when the file is not there
fx=types.ModuleType('fx'); fx.__dict__.update(np=np,math=math,os=os,sys=sys,time=time,F=F,S=S); sys.modules['fx']=fx      # stands in for src/fx.py, which needs Blender
sys.path[:0]=[D,F+'/src']; import sea; sea.load(); np.save(D+'caps2.npy',np.array(sea._s['ev'])); print(np.round(np.array(sea._s['ev']),1))
