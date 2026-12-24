# paths.py : A = the folder of this head, S = the folder three levels above it (/tmp/vedra); the scripts take their paths from here. OpenCV and scipy come from hero/pylib (see hero/fetch.sh)
import os, sys; A=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S=os.path.abspath(A+'/../../..'); sys.path.append(S+'/hero/pylib')
os.makedirs(A+'/tex', exist_ok=True)      # the tex_*.py scripts write their pictures here, pack_tex.py takes them from here
