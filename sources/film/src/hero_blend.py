# puts the figure together exactly like the game model (head, clothes, clips) and saves it as a Blender file for the film. Needs the scripts of the figure (sources/hero); the film itself only needs its result, see parts/pair/dev/export.py
import sys,runpy,os
S='/tmp/vedra'; os.chdir(S+'/hero'); sys.path.insert(0,S+'/hero')
sys.argv=['assemble.py','--head','heads/A','--clothes','clothes_island','--out',S+'/film/pair/hero','--nopack']
runpy.run_path('assemble.py',run_name='__main__')
import bpy
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=S+'/film/pair/hero.blend'); print('SAVED',[o.name for o in bpy.data.objects],[a.name for a in bpy.data.actions])
