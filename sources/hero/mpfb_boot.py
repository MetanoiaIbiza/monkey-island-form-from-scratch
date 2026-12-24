# Starts MPFB (MakeHuman plugin for Blender, its models are CC0) inside the bpy module. hero/fetch.sh downloads it to hero/ext/mpfb2.
# Usage: import mpfb_boot; HS, TS, HOP = mpfb_boot.boot()      (HumanService, TargetService, HumanObjectProperties)
import sys, os, importlib, tempfile
S = '/tmp/vedra'
os.environ.setdefault('BLENDER_USER_RESOURCES', S + '/hero/blender_user')
import bpy, addon_utils
def boot():
    ext = os.path.join(bpy.utils.user_resource('EXTENSIONS', create=True), 'user_default')
    os.makedirs(ext, exist_ok=True)
    link = os.path.join(ext, 'mpfb')
    if not os.path.exists(link):
        if os.path.islink(link): os.remove(link)
        try: os.symlink(S + '/hero/ext/mpfb2/src/mpfb', link)
        except FileExistsError: pass
    name = 'bl_ext.user_default.mpfb'
    addon_utils.enable(name, default_set=True, handle_error=lambda e: print('ENABLE ERROR', repr(e)))
    g = lambda m, k: getattr(importlib.import_module(name + '.' + m), k)
    return g('services.humanservice', 'HumanService'), g('services.targetservice', 'TargetService'), g('entities.objectproperties', 'HumanObjectProperties')
