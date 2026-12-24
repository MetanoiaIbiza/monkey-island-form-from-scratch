# Changes a finished islander in Blender.
#   python edit.py open tomeu     unpacks the model of the game and makes tmp/tomeu/tomeu.blend. Change it in Blender and save it
#   python edit.py pack tomeu     packs tmp/tomeu/tomeu.blend for the game, into tmp/packed/
# Needs Python with Blender's module bpy, and node with the packages of ../../npmtools. WORK: another folder instead of tmp/
import bpy, json, os, subprocess, sys
what, name = sys.argv[1:3]; WORK = os.path.abspath(os.environ.get('WORK') or os.path.dirname(os.path.abspath(__file__)) + '/tmp'); D = f'{WORK}/{name}'; TOOLS = '/tmp/vedra/npmtools'
if what == 'open':
    subprocess.run(['node', TOOLS + '/plain.mjs', f'/tmp/vedra/game/assets/{name}.gltf.json', D, name], check=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 30                 # before the import: the clips have 30 steps a second. At Blender's own 24 the feet would be up to 2 cm off
    bpy.ops.import_scene.gltf(filepath=f'{D}/{name}.gltf'); bpy.ops.wm.save_as_mainfile(filepath=f'{D}/{name}.blend')
elif what == 'pack':
    bpy.ops.wm.open_mainfile(filepath=f'{D}/{name}.blend')
    bpy.ops.export_scene.gltf(filepath=f'{D}/changed.gltf', export_format='GLTF_SEPARATE', export_animation_mode='ACTIONS')
    # sizes and quality of the pictures: nothing gets smaller than it was
    json.dump({m.name: {'maxTex': 2048, 'maxNormal': 2048, 'q': 90} for m in bpy.data.materials}, open(f'{D}/mats.json', 'w'))
    os.makedirs(f'{WORK}/packed', exist_ok=True); subprocess.run(['node', TOOLS + '/pack.mjs', f'{D}/changed.gltf', f'{WORK}/packed', name, '1', '0.001', f'{D}/mats.json'], check=True)
else: sys.exit('open or pack')
