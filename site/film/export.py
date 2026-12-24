"""Writes the live model for the page: every part is its own node, arms hang on their hinges.
  blender -b blender/EDITH_final.blend -P site/film/export.py -- out.glb
Then: npx gltfpack -i out.glb -o site/src/assets/edith.glb -cc -kn -km
"""
import bpy, math, os, sys
OUT = sys.argv[-1]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'film.py'), encoding='utf-8').read()
sys.argv = ['', '--', 'web', '0', '0', '1']
exec(compile(src[:src.index('# ---------------------------------------------------------------- stage')], 'film.py', 'exec'), {**globals(), '__file__': os.path.abspath(__file__)})   # same materials and board details as the films
C = bpy.data.collections; sc = bpy.data.scenes['Glasses']; dg = bpy.context.evaluated_depsgraph_get
def bake(o):
    """Modifiers and curves become plain meshes, because only those can be exported."""
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg())); n = bpy.data.objects.new(o.name, me); sc.collection.objects.link(n)
    n.parent = o.parent; n.matrix_parent_inverse = o.matrix_parent_inverse.copy(); n.matrix_basis = o.matrix_basis.copy(); return n
def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); objs[0].name = name; return objs[0]
keep = []
for o in list(C['Printed parts'].objects):      # a fine rounded edge catches the light, like a real print
    b = o.modifiers.new('edge', 'BEVEL'); b.width = .35; b.segments = 1; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(50); b.harden_normals = True
    keep.append((o.name, bake(o)))
for o in list(C['Electronics'].objects):
    kids = [bake(c) for c in o.children]; n = bake(o)
    keep.append((o.name, join([n, *kids], o.name) if kids else n))
ws = {'front': [], 'L': [], 'R': []}
for o in C['Wires'].objects:
    o.data.resolution_u = 4; o.data.bevel_resolution = 0
bpy.context.view_layer.update()
for o in C['Wires'].objects: ws['front' if o.name.startswith('front') else o.name[6] if o.name.startswith('hinge') else o.name[0]].append(o)
for s, l in ws.items(): keep.append(('Wires ' + s, join([bake(o) for o in l], 'Wires ' + s)))
for o in list(sc.objects):
    if o.type != 'EMPTY' and o not in [k for _, k in keep]: o.name = 'old ' + o.name
bpy.ops.object.select_all(action='DESELECT')
for n, o in keep: o.name = n; o.select_set(True); print('PART', o.name, len(o.data.polygons))
for s in 'LR': bpy.data.objects['Hinge ' + s].select_set(True); print('HINGE', s, tuple(bpy.data.objects['Hinge ' + s].matrix_world.translation))
bpy.ops.export_scene.gltf(filepath=OUT, use_selection=True, export_apply=False, export_animations=False, export_texcoords=False, export_yup=True)
