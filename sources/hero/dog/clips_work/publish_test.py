# checks that a clips file works inside the shared export (stick dog written into clips_work, nothing shared is touched). usage: publish_test.py <clips file>
import sys; sys.path.insert(0, '/tmp/vedra/hero/dog')
import doglib; from doglib import *
import importlib.util
sp = importlib.util.spec_from_file_location('dogclips', sys.argv[1]); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
rig, clips, _ = load_rig(); m.add_clips(rig); assert {'idle', 'walk', 'run', 'sit', 'pet', 'sniff'} <= {a.name for a in bpy.data.actions}
me = bpy.data.meshes.new('t'); me.from_pydata([(0, 0, .5), (.1, 0, .5), (0, .1, .5)], [], [(0, 1, 2)]); o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); g = o.vertex_groups.new(name='spine'); g.add([0, 1, 2], 1, 'REPLACE'); me.materials.append(bpy.data.materials.new('dog_coat')); me.uv_layers.new(name='UV'); bind(o, rig); export_dog([o], rig, S + '/hero/dog/clips_work/pt'); print('PUBLISH TEST OK', sorted(a.name for a in bpy.data.actions))
