# how far the soles of the real boots lie below the zero of the body, by the rule of the game (makeChar lifts a model only if its lowest point is more than 2 cm off the ground). result: sole.json
# usage: sole.py <sole.json (out)>
import sys, json, os; S = '/tmp/vedra'; import bpy; f = sys.argv[1]; lo = []
for d in ('clothes_island', 'clothes_gala'):
    p = S + '/hero/%s/clothes.blend' % d
    if not os.path.exists(p): continue
    with bpy.data.libraries.load(p, link=False) as (a, b): b.objects = [n for n in a.objects if 'boot' in n.lower()]
    for o in b.objects:
        if o and o.type == 'MESH': lo.append((d + '/' + o.name, min((o.matrix_world @ v.co).z for v in o.data.vertices)))
m = min([z for _, z in lo], default=0.); sole = round(-m, 4) if abs(m) > .02 else 0.; json.dump(dict(sole=sole), open(f, 'w')); print('SOLE', sole, 'measured', [(n, round(z, 4)) for n, z in lo])
