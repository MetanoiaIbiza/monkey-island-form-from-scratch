# pack_tex.py : puts tex/*.png (from the tex_*.py scripts) into head.blend. head.blend carries its own pictures, so this is needed after every change of them
import sys, os, bpy; from paths import A
out = sys.argv[1] if len(sys.argv) > 1 else A + '/head.blend'; bpy.ops.wm.open_mainfile(filepath=A + '/head.blend'); n = 0
for im in bpy.data.images:
    p = f'{A}/tex/{os.path.basename(im.filepath)}'
    if im.source != 'FILE' or not os.path.exists(p): continue
    im.unpack(method='REMOVE') if im.packed_file else None; im.filepath = p; im.reload(); im.pack(); im.filepath = '//tex/' + os.path.basename(p); print('packed', im.name, tuple(im.size)); n += 1
if not n: sys.exit('nothing packed: there is no picture for head.blend in ' + A + '/tex, run the tex_*.py scripts first')
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True, relative_remap=False)
if os.path.exists(out + '1'): os.remove(out + '1')
