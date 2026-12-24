"""Shared helpers for EDITH glasses builds. 1 Blender unit = 1 mm."""
import bpy, math, mathutils, os

SEG = 3
OUT = r"D:/work/clg/edith/model3d"

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = 'METRIC'
    s.unit_settings.scale_length = 0.001

def act(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True); bpy.context.view_layer.objects.active = o

def rbox(name, size, loc=(0,0,0), bevel=2.0, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=2, location=loc)   # unit cube +/-1
    o = bpy.context.active_object; o.name = name
    o.scale = (size[0]/2, size[1]/2, size[2]/2)
    o.rotation_euler = rot
    act(o); bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if bevel > 0:
        m = o.modifiers.new("b", 'BEVEL'); m.width=bevel; m.segments=SEG; m.limit_method='ANGLE'
        act(o); bpy.ops.object.modifier_apply(modifier=m.name)
    return o

def cyl(name, r, h, loc, rot=(math.radians(90),0,0), v=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=v)
    o = bpy.context.active_object; o.name = name; return o

def boolean(obj, cutter, op='DIFFERENCE'):
    act(obj)
    m = obj.modifiers.new("x", 'BOOLEAN'); m.operation=op; m.object=cutter; m.solver='EXACT'
    bpy.ops.object.modifier_apply(modifier=m.name)
    act(cutter); bpy.ops.object.delete()

def join(objs, name):
    objs = [o for o in objs if o is not None]
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join(); objs[0].name = name
    return objs[0]

def union(objs, name):
    """Weld overlapping bodies into one manifold via boolean union."""
    objs = [o for o in objs if o is not None]
    base = objs[0]
    for o in objs[1:]:
        act(base)
        m = base.modifiers.new("u", 'BOOLEAN'); m.operation='UNION'; m.object=o; m.solver='EXACT'
        bpy.ops.object.modifier_apply(modifier=m.name)
        act(o); bpy.ops.object.delete()
    base.name = name
    return base

def cleanup(o):
    act(o); bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=0.02)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')

def weld_self(o):
    """Union overlapping shells inside one object into a single manifold."""
    act(o); bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    try:
        bpy.ops.mesh.intersect_boolean(operation='UNION', solver='EXACT')
    except Exception as e:
        print("weld_self skip:", e)
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')

def mat(name, rgba, metal=0.0, rough=0.5, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes=True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = rgba
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if "Transmission" in b.inputs: b.inputs["Transmission"].default_value = rgba[3] < 1.0 and 0.0 or 0.0
    if emit is not None:
        if "Emission Color" in b.inputs: b.inputs["Emission Color"].default_value = emit
        if "Emission Strength" in b.inputs: b.inputs["Emission Strength"].default_value = 9.0
    return m

def setmat(o, m):
    o.data.materials.clear(); o.data.materials.append(m)

def save_blend(path): bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, path))
def export_stl(path):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.wm.stl_export(filepath=os.path.join(OUT, path), apply_modifiers=True)

def dims(o): return tuple(round(v,1) for v in o.dimensions)
def report():
    print("PARTS:", [(o.name, dims(o)) for o in bpy.data.objects if o.type=='MESH'])
    xs=[]
    for o in bpy.data.objects:
        if o.type!='MESH': continue
        for v in o.bound_box: xs.append((o.matrix_world@mathutils.Vector(v)).x)
    print("OVERALL_WIDTH_X_mm=", round(max(xs)-min(xs),1))
