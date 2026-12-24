"""EDITH smart glasses - parametric build.

  blender -b -P blender/build_edith.py                      geometry + checks + .blend
  blender -b -P blender/build_edith.py -- stl render        also STLs / still renders

Units mm. X = width (+X = wearer's left), Y = depth (0 = front face, + to the ears), Z = up.
Both sides are modelled at +X; the right side is mirrored.
"""
import bpy, bmesh, math, os, sys, json, time, random
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

# ============================ PARAMETERS (mm) ============================
# all sizes live in parts_dimensions.yaml, one "NAME: value" per line (Blender has no YAML library, so it is read line by line)
import ast
with open(os.path.join(ROOT, 'blender', 'parts_dimensions.yaml'), encoding='utf8') as f:
    for l in f:
        l = l.split('#')[0].strip()
        if l: k, v = l.split(':', 1); v = ast.literal_eval(v.strip()); globals()[k] = tuple(v) if isinstance(v, list) else v

# --- layout
HUD_Y, HUD_Z = 16.0, 3.0                        # optical axis, in the front's own (tilted) frame
SPLIT, SKIRT, SKW = 4.0, 2.8, 1.4                         # face / body split plane, skirt depth
RIM_BACK = 9.2
NECK = 79.3                                     # outer x of the hinge neck
LENS_Y = 4.6                                    # lens mid-plane at its centre
FOLD_MAX = 90.0
# ========================================================================
EYE_X = (LENS_W + BRIDGE) / 2
MACRO_X = 60.5 + RING_T / 2
SCREEN_X = MACRO_X + LENS_SCREEN
X_END = SCREEN_X + SCR_T + 1.3 + WALL           # outer end of the front
BOX_BACK = HUD_Y + RING_D / 2 + CLR + WALL
SCR_BACK = HUD_Y + SCR_W / 2 + CLR + WALL
AX = HEAD_X + 3.5                               # hinge axis x
AY_L = 36.0
CX0 = HEAD_X + 2.0                              # inner component layer (speaker) starts
XW = CX0 + max(SPK[2] + 0.8 + AMP[2], BOOST[2] + 1.8, LUCK[2] + 2.3) + CLR   # inside of outer wall
OW = XW - CLR                                   # outer face of the boards
XO = XW + WALL
AY_R = AY_L + (XO - AX) + 3.5 + 0.6             # right hinge set back by one arm thickness
ZC, ZO = 11.0, 11.0 + WALL                      # cavity / outer half height
Y_END = Y_BEND - WALL
# battery pod behind the ear: local axes u = along the pod, v = up, w = outward from the head
POD_A, POD_FLOOR, POD_LID = math.radians(38), 1.2, 1.6
POD_L, POD_H = BAT[0] + 0.6 + 2*1.2 + 2*WALL, BAT[1] + 0.6 + 2*WALL
POD_T = POD_FLOOR + BAT[2] + 1.0 + POD_LID
POD = Matrix(((0, 0, 1, HEAD_X), (math.cos(POD_A), math.sin(POD_A), 0, Y_BEND + 8.5), (-math.sin(POD_A), math.cos(POD_A), 0, -4.6), (0, 0, 0, 1)))
NECK_T = 5.0                                    # solid neck between arm and pod
CAM_X = X_END + 1.2 + WALL + CLR + CAM_D / 2
CAM_EAR = 2.0                                   # ears of the lens holder: M
CAM_PY = 32.9                                   # PCB front face
CAM_FY = CAM_PY + CAM_PCB - CAM_LEN             # lens front
CAM_Z = ZC - CLR - CAM_CTOP
CAM_ZB = ZC - 2 * CLR - CAM_H - 1.8             # bump cavity floor (room for the ribbon bend)
CAM_ZO = CAM_ZB - 1.8
TILT = Matrix.Translation((0, 28, 0)) @ Matrix.Rotation(math.radians(PANTO), 4, 'X') @ Matrix.Translation((0, -28, 0))
MIRX = Matrix.Scale(-1, 4, (1, 0, 0))

# ============================ tiny CSG kit ============================
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = 'METRIC'; s.unit_settings.length_unit = 'MILLIMETERS'
    s.unit_settings.scale_length = 0.001
    for sc in bpy.data.scenes: sc.name = "Glasses"

def from_bm(bm, name="tmp"):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return me

def hull(pts):
    bm = bmesh.new()
    for p in pts: bm.verts.new(p)
    r = bmesh.ops.convex_hull(bm, input=bm.verts)
    junk = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=junk, context='VERTS')
    return from_bm(bm)

def box(x0, x1, y0, y1, z0, z1):
    return hull([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])

AXMAP = {'X': lambda u, v, w: (w, u, v), 'Y': lambda u, v, w: (u, w, v), 'Z': lambda u, v, w: (u, v, w)}

def area2(p): return sum(p[i-1][0]*p[i][1] - p[i][0]*p[i-1][1] for i in range(len(p)))

def inset(poly, d):
    """miter offset; d > 0 shrinks"""
    if area2(poly) < 0: poly = poly[::-1]
    out, n = [], len(poly)
    for i in range(n):
        a, b, c = Vector(poly[i-1]), Vector(poly[i]), Vector(poly[(i+1) % n])
        e1, e2 = (b-a).normalized(), (c-b).normalized()
        n1, n2 = Vector((-e1.y, e1.x)), Vector((-e2.y, e2.x))
        m = n1 + n2
        out.append(tuple(b + m * (d / max(0.35, 1 + n1.dot(n2)))))
    return out

def loft(rings, axis):
    """closed solid through equal-length polygons [(poly, w), ...]"""
    bm = bmesh.new(); f = AXMAP[axis]
    vs = [[bm.verts.new(f(u, v, w)) for u, v in p] for p, w in rings]
    n = len(vs[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n): bm.faces.new((a[i-1], a[i], b[i], b[i-1]))
    for ring, (p, w) in ((vs[0], rings[0]), (vs[-1], rings[-1])):
        for t in tessellate_polygon([[Vector((u, v, 0)) for u, v in p]]):
            bm.faces.new([ring[i] for i in t])
    return from_bm(bm)

def prism(poly, axis, a, b, ch0=0.0, ch1=0.0):
    r = []
    if ch0: r += [(inset(poly, ch0), a), (inset(poly, 0), a + ch0)]
    else: r += [(inset(poly, 0), a)]
    if ch1: r += [(inset(poly, 0), b - ch1), (inset(poly, ch1), b)]
    else: r += [(inset(poly, 0), b)]
    return loft(r, axis)

def circ(cu, cv, r, n=40): return [(cu + r*math.cos(2*math.pi*i/n), cv + r*math.sin(2*math.pi*i/n)) for i in range(n)]
def cyl(axis, cu, cv, r, a, b, r2=None, n=40):
    return loft([(circ(cu, cv, r, n), a), (circ(cu, cv, r if r2 is None else r2, n), b)], axis)

def xf(me, m):
    me = me.copy(); me.transform(m)
    if m.determinant() < 0: me.flip_normals()
    return me

def closed(me):
    bm = bmesh.new(); bm.from_mesh(me); bad = sum(not (e.is_manifold and e.is_contiguous) for e in bm.edges); bm.free(); return bad == 0

def boolean(a, b, op):
    # the MANIFOLD solver silently returns `a` when an input is open, so never let that through
    assert closed(a) and closed(b), f"open mesh in {op}: {closed(a)} {closed(b)} {where(b)}"
    if not a.polygons or not b.polygons: return (b if op == 'UNION' and not a.polygons else bpy.data.meshes.new('e') if op == 'INTERSECT' else a).copy()
    oa, ob = bpy.data.objects.new("a", a), bpy.data.objects.new("b", b)
    sc = bpy.context.scene.collection
    sc.objects.link(oa); sc.objects.link(ob)
    m = oa.modifiers.new("m", 'BOOLEAN'); m.object, m.operation, m.solver = ob, op, 'MANIFOLD'
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(oa.evaluated_get(dg))
    bpy.data.objects.remove(oa); bpy.data.objects.remove(ob)
    return me

def add(*ms):
    r = ms[0]
    for m in ms[1:]: r = boolean(r, m, 'UNION')
    return r
def cut(a, *ms):
    for m in ms: a = boolean(a, m, 'DIFFERENCE')
    return a
def common(a, b): return boolean(a, b, 'INTERSECT')

def where(me):
    c = [v.co for v in me.vertices]
    return tuple(f"{min(v[i] for v in c):.1f}..{max(v[i] for v in c):.1f}" for i in range(3))

def volume(me):
    if not me.polygons: return 0.0
    bm = bmesh.new(); bm.from_mesh(me); v = bm.calc_volume(); bm.free(); return v

def tidy(me, tries=4):
    """triangulate and merge slivers, but only as far as the solid stays closed"""
    for d, how in ((d, h) for d in (1e-3, 1e-4, 1e-5, 0) for h in ('BEAUTY', 'EAR_CLIP')):
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.triangulate(bm, faces=bm.faces, ngon_method=how)
        if d:
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=d)
            bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=d)
            bmesh.ops.triangulate(bm, faces=bm.faces)
        ok = all(e.is_manifold and e.is_contiguous for e in bm.edges)
        if ok:
            out = bpy.data.meshes.new("t"); bm.to_mesh(out); bm.free(); return out
        bm.free()
    # an ngon got the same diagonal twice: slice the solid through that spot and try again
    if not tries: raise RuntimeError("could not triangulate " + str(where(me)))
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces)
    zs = [(e.verts[0].co.z + e.verts[1].co.z)/2 for e in bm.edges if not (e.is_manifold and e.is_contiguous)]
    bm.free(); bm = bmesh.new(); bm.from_mesh(me)
    for z in zs: bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z + .003*tries), plane_no=(0, 0, 1))
    out = bpy.data.meshes.new("t"); bm.to_mesh(out); bm.free()
    return tidy(out, tries - 1)

HOOK_ZONES = []
# ============================ planar snap hook ============================
def hook(frame, u):
    """Cantilever lying IN the plate, so its length runs along the print layers.
    frame maps (u along, v outward, w depth); v=0 is the cavity wall, w=0 the plate's outer face.
    Returns (cutter for the plate, strip to add, window to cut in the mating wall)."""
    f = frame; e = FIT
    slot = f(box(u - 0.01, u + HOOK_L + 0.7, -e - HOOK_T - 0.8, 1.0, -1, 5))
    strip = f(box(u - 0.6, u + HOOK_L, -e - HOOK_T, -e, 0, 2.4))
    t0, t1 = u + HOOK_L - 2.4, u + HOOK_L
    nub = f(hull([(a, -e - 0.3, w) for a in (t0, t1) for w in (1.4, 2.4)] +
                 [(a, HOOK_O, w) for a in (t0, t1) for w in (1.4, 1.75)]))
    win = f(box(t0 - FIT, t1 + FIT, -0.5, 6, 1.2, 2.7))
    return slot, add(strip, nub), win

# ============================ front ============================
def lens_outline(d=0.0, n=72):
    """soft Wayfarer lens, centred on 0,0; d expands"""
    p = []
    for i in range(n):
        t = 2*math.pi*i/n; c, s = math.cos(t), math.sin(t)
        z = LENS_H/2 * math.copysign(abs(s)**(2/2.9), s)
        x = LENS_W/2 * math.copysign(abs(c)**(2/2.9), c) * (1 + 0.10*(z/(LENS_H/2) - 0.35))
        p.append((x, z))
    k = LENS_W / (max(q[0] for q in p) - min(q[0] for q in p))
    p = [(x*k, z) for x, z in p]
    return inset(p, -d) if d else inset(p, 0)

LF = Matrix.Translation((EYE_X, LENS_Y, 0)) @ Matrix.Rotation(math.radians(WRAP), 4, 'Z')  # lens frame

def smooth(pts, k=6):
    """Catmull-Rom through the points"""
    out = []
    for i in range(len(pts) - 1):
        a, b, c, d = (Vector(pts[max(0, min(len(pts)-1, j))]) for j in (i-1, i, i+1, i+2))
        for t in (j/k for j in range(k)):
            out.append(tuple(0.5*((2*b) + (c-a)*t + (2*a-5*b+4*c-d)*t*t + (3*b-a-3*c+d)*t**3)))
    return out + [tuple(pts[-1])]
TROUGH = smooth([(-8, 17.0), (-4, 15.8), (0, 15.4), (4, 15.8), (8, 17.0), (13, 19.2), (20, 20.15), (33, 20.2), (46, 20.2), (58, 20.1), (70, 19.6), (79, 18.9)])
def off(line, d):
    out = []
    for i, p in enumerate(line):
        t = (Vector(line[min(i+1, len(line)-1)]) - Vector(line[max(i-1, 0)])).normalized()
        out.append((p[0] - t.y*d, p[1] + t.x*d))
    return out
def brow(d=0.0):
    top = [q for q in off(TROUGH, 4.4) if q[0] < 78.5] + smooth([(79, 23.4), (82, 22.4), (X_END, 19.6)], 4)
    zb = HUD_Z - RING_D/2 - CLR - WALL
    poly = [(-8, 4.5), (0, 5.4), (8, 4.5), (30, 14), (50, 5), (56, zb - 1.5), (62, zb), (X_END - 2, zb), (X_END, zb + 2)] + top[::-1]
    poly = inset(poly, d) if d else inset(poly, 0)
    return poly

def front_silhouette(y0, y1, d=0.0, ch0=0.0):
    a = prism(brow(d), 'Y', y0, y1, ch0)
    rim = prism([(x + EYE_X, z) for x, z in lens_outline(5.0 - d)], 'Y', y0, y1, ch0)
    return common(add(a, rim), box(-0.05, 200, -50, 50, -60, 60))

def cone_f(extra):
    """camera view cone, brought into the front's tilted frame"""
    return xf(camera_cone(extra=extra), TILT.inverted())

def front_half(side):
    """left half (+X) of face and body in the front's own frame"""
    z0, z1 = HUD_Z - RING_D/2 - CLR, HUD_Z + RING_D/2 + CLR
    # ---- body
    body = add(front_silhouette(SPLIT + 0.1, SPLIT + SKIRT + 0.4, SKW + FIT),
               front_silhouette(SPLIT + SKIRT + FIT, RIM_BACK),
               box(59.0, MACRO_X + 6, SPLIT + SKIRT + FIT, BOX_BACK, z0 - WALL, z1 + WALL),
               box(MACRO_X, X_END, SPLIT + SKIRT + FIT, SCR_BACK, z0 - WALL, z1 + WALL),
               # shoulder + neck: wire duct from the brow, over the screen box, down to the hinge
               box(69.5, X_END, SPLIT + SKIRT + FIT, SCR_BACK, z1, 21.2),
               box(69.5, NECK, SCR_BACK - 1, 31.2, -8.0, 21.2))
    # nose pad: blade reaching back beside the nose
    pad = hull([(7.6, 7, 2), (10.6, 7, 2), (8.6, 7, -13), (11.8, 7, -13),
                (9.2, 24, -2), (12.8, 24, -2), (11.0, 27, -13), (13.9, 27, -13), (10.1, 26, -5), (12.9, 26, -5)])
    body = add(body, pad)
    # see-through + lens drop-in (tilted split following the lens plane)
    zone = xf(prism(lens_outline(1.65), 'Y', -9, 0), LF)
    seat = cut(xf(prism(lens_outline(2.9), 'Y', 0, 2.4), LF), prism(off(TROUGH, -2.6) + [(80, 40), (-9, 40)], 'Y', -9, 30))
    body = add(body, common(seat, box(0, 80, -5, RIM_BACK, -40, 40)))
    body = cut(body, zone, xf(prism(lens_outline(-GROOVE), 'Y', -12, 12), LF))
    vee = xf(loft([(lens_outline(-GROOVE - 0.2), -LENS_T/2 - 0.35), (lens_outline(0.15), -0.25), (lens_outline(0.15), 0.25),
                   (lens_outline(-GROOVE - 0.2), LENS_T/2 + 0.35)], 'Y'), LF)
    body = cut(body, vee)
    # HUD shelf, web and 45 degree glass bar
    g = MIRROR/2/math.sqrt(2)
    c0, c1 = (EYE_X + g + 1.1, HUD_Y - g - 1.1), (EYE_X - g - 1.1, HUD_Y + g + 1.1)
    ztop = HUD_Z + MIRROR/2; zsh = max(ztop + 0.4, HUD_Z + GLASS_D/2 + 1.4)       # shelf stays above the light channel
    n = 1.5
    bar = prism([(c0[0]-n, c0[1]-n), (c0[0]+n, c0[1]+n), (c1[0]+n, c1[1]+n), (c1[0]-n, c1[1]-n)], 'Z', ztop - 2.2, zsh + 1.6)
    shelf = prism([(59.5, HUD_Y - g - 1), (59.5, BOX_BACK - 2), (50, BOX_BACK - 3), (c1[0] + n, c1[1] + n), (c1[0] - n, c1[1] - n),
                   (c0[0] - n, c0[1] - n)], 'Z', zsh, zsh + 1.6)
    web = box(c1[0] - n, 60, RIM_BACK - 0.6, RIM_BACK + 0.9, zsh, 20.5)
    hud = cut(add(bar, shelf, web), xf(prism(lens_outline(0.5), 'Y', -9, LENS_T/2 + 0.4), LF))
    body = add(body, hud)
    # cavities, all open to the split plane
    y0 = SPLIT - 1
    d2 = MACRO_X + RING_T/2 + CLR                       # diaphragm behind the ring
    d3 = SCREEN_X - CLR - 1.2                           # diaphragm in front of the screen
    zs0, zs1 = HUD_Z - SCR_H/2 - CLR, HUD_Z + SCR_H/2 + CLR
    ys = HUD_Y - SCR_W/2 - CLR
    cavs = [
        box(MACRO_X - RING_T/2 - CLR, d2, y0, BOX_BACK - WALL, z0, z1),
        box(d2 + 1.2, d3, y0, SCR_BACK - WALL, HUD_Z - 10.5, HUD_Z + 10.5),
        box(d3 + 1.2, X_END - WALL, y0, SCR_BACK - WALL, zs0, zs1),
        cyl('X', HUD_Y, HUD_Z, GLASS_D/2, 50, d2 + 2),
        box(d3 - 1, d3 + 2, HUD_Y - SCR_ACT/2 - .5, HUD_Y + SCR_ACT/2 + .5, HUD_Z - SCR_ACT/2 - .5, HUD_Z + SCR_ACT/2 + .5),
        box(d3 + 1.2, X_END - WALL, HUD_Y - 4, HUD_Y + 4, 10, 19.8)]
    keep = cone_f(0.7 + 1.25/math.cos(math.radians(CAM_FOV/2)))
    if side == 'L': cavs = [cut(c, keep) for c in cavs]
    body = cut(body, *cavs)
    # glass slot
    s = 0.25
    a0, a1 = (EYE_X + g + 0.2, HUD_Y - g - 0.2), (EYE_X - g - 0.2, HUD_Y + g + 0.2)
    body = cut(body, prism([(a0[0]-s, a0[1]-s), (a0[0]+s, a0[1]+s), (a1[0]+s, a1[1]+s), (a1[0]-s, a1[1]-s)], 'Z', ztop - 5, ztop + 0.1))
    # wire trough and duct
    tr = prism(off(TROUGH, -1.3) + off(TROUGH, 1.3)[::-1], 'Y', y0, RIM_BACK - 1.3)
    if side == 'L': tr = cut(tr, keep)
    band = [box(58.6, X_END + 1, y0, SPLIT + SKIRT + FIT, -30, HUD_Z - 10.4), box(X_END - WALL - 1.2, X_END + 1, y0, SPLIT + SKIRT + FIT, -30, 17)]
    if side == 'L': band = [cut(b, keep) for b in band]
    body = cut(body, tr, *band,
               box(71.4, NECK - WALL, y0, 29.8, 17.0, 19.8), box(71.4, NECK - WALL, SCR_BACK, 29.8, -4.9, 19.8),
               box(71.4, 76.6, 28, 33, -4.9, 4.9))
    # ---- face
    face = add(front_silhouette(0, SPLIT, 0, 1.0), cut(front_silhouette(SPLIT - 0.5, SPLIT + SKIRT), front_silhouette(SPLIT, 9, SKW)))
    lip = xf(prism(lens_outline(1.45), 'Y', -9, -0.05), LF)
    face = cut(face, xf(prism(lens_outline(2.9 + FIT), 'Y', -0.02, 9), LF))
    face = add(face, common(lip, box(0, 80, 1.0, 12, -40, 40)))
    face = cut(face, xf(loft([(lens_outline(-GROOVE + 1.0), -14), (lens_outline(-GROOVE), -LENS_T/2 - 0.8), (lens_outline(-GROOVE), 5)], 'Y'), LF), vee,
               *[cut(q, keep) if side == 'L' else q for q in [box(59.13, X_END - 1.4, SPLIT, 9, z0 + 0.3, z1 - 0.3)]])
    # lighten the face behind the end-piece; ribs keep ring and screen seated
    pk = [box(a, b, 1.8, 9, z0 + 1, z1 - 1) for a, b in ((d2 + 0.6, d3 - 0.6), (60.6, MACRO_X - 1), (MACRO_X + 1, d2 - .6))]
    face = cut(face, *([cut(c, keep) for c in pk] if side == 'L' else pk))
    if side == 'L': body, face = cut(body, cone_f(0.7)), cut(face, cone_f(0.7))
    return body, face

def front_hooks(body, face):
    """6 hooks: the outer wall of the wire trough (4) and the lower rim (2) carry the strips"""
    wall = 1.2
    def put(x, z, sgn):
        nonlocal body, face
        # strip lies along X at the skirt's inside face z; sgn = outward direction
        L, T = HOOK_L, HOOK_T
        zi = z - sgn*FIT                               # outer face of body wall
        def bz(x0, x1, y0, y1, a, b):
            lo, hi = sorted((zi - sgn*a, zi - sgn*b)); return box(x0, x1, y0, y1, lo, hi)
        body = cut(body, bz(x, x + L + 0.6, SPLIT - 1, SPLIT + SKIRT + FIT, -1, T + 0.9),
                   bz(x, x + L + 0.6, SPLIT - 1, RIM_BACK - 1.3, 0, T + (1.6 if sgn > 0 else 0.9)), bz(x, x + L + 0.6, SPLIT - 1, 4.55, -1, T + (1.6 if sgn > 0 else 2.6)))
        strip = bz(x - 0.8, x + L, SPLIT + 0.1, SPLIT + 2.5, 0, T)
        o = FIT + HOOK_O
        nub = hull([(a, y, zi - sgn*0.3) for a in (x + L - 2.4, x + L) for y in (SPLIT + 0.1, SPLIT + 1.8)] +
                   [(a, y, zi + sgn*o) for a in (x + L - 2.4, x + L) for y in (SPLIT + 0.55, SPLIT + 1.0)])
        HOOK_ZONES.append((x - 1, x + L + 1, SPLIT - 1, SPLIT + 4, *sorted((zi + sgn*1.2, zi - sgn*2.4)), 'F'))
        body = add(body, strip, nub)
        lo, hi = sorted((z - sgn*0.3, z + sgn*4))
        face = cut(face, box(x + L - 2.7, x + L + 0.3, SPLIT + 0.05, SPLIT + 1.55, lo, hi))
    zt = 20.2 + 4.4 - SKW
    zb = min(z for _, z in lens_outline(5.0)) + SKW
    for x in (27.0, 38.0): put(x, zt, 1)
    put(EYE_X - 4, zb, -1)
    return body, face

def hinge_posts(ay, y_from):
    """front half of the hinge: two solid posts, cone sockets top and bottom, open middle for wires"""
    out = []
    zt = ZO - KNUCKLE - CLR
    for s in (1, -1):
        lo, hi = sorted((s*5.2, s*zt))
        p = add(box(HEAD_X + 0.1, AX + 3.4, y_from, ay, lo, hi), cyl('Z', AX, ay, 3.4, lo, hi),
                box(AX, NECK, y_from, ay - 0.6, lo, hi))
        sock = [(circ(AX, ay, 1.6), s*(zt - 1.4)), (circ(AX, ay, 2.0), s*zt), (circ(AX, ay, 2.0), s*(zt + 1))]
        ramp = hull([(AX + dx, ay + y, s*(zt - d)) for dx in (-1.9, 1.9) for y, d in ((0.8, 0.05), (3.6, 0.6))] +
                    [(AX + dx, ay + y, s*(zt + 1)) for dx in (-1.9, 1.9) for y in (0.8, 3.6)])
        p = cut(p, loft(sock, 'Z'), ramp)
        for a in (0, math.radians(90)):                 # detents: open and folded
            cx, cy = AX + 2.7*math.sin(a), ay - 2.7*math.cos(a)
            p = cut(p, loft([(circ(cx, cy, 0.35, 16), s*(zt - 0.35)), (circ(cx, cy, 0.85, 16), s*(zt + 0.05)), (circ(cx, cy, 0.85, 16), s*(zt + 1))], 'Z'))
        out.append(p)
    return add(*out)

def standoff():
    """right side only: hollow neck that carries the hinge one arm-thickness further back"""
    ye = AY_R - 4.0
    pl = [(69.5, SCR_BACK - 1), (X_END, SCR_BACK - 1), (XO, SCR_BACK + 5), (XO, ye), (HEAD_X, ye), (HEAD_X, SCR_BACK + 5)]
    pi = [(71.4, SCR_BACK + 2.6), (min(X_END, XO) - WALL, SCR_BACK + 2.6), (XO - WALL, SCR_BACK + 5.8), (XO - WALL, ye - WALL), (HEAD_X + WALL, ye - WALL), (HEAD_X + WALL, SCR_BACK + 5.4)]
    outer = prism(pl, 'Z', -ZO, ZO, 1.0, 1.0)
    return outer, prism(pi, 'Z', -ZO + WALL, ZO - WALL)

def build_front():
    keepout = xf(box(50, X_END + 3, -5, SCR_BACK - 0.5, -40, 40), TILT)     # hinge blocks may not enter the screen box
    b, f = front_hooks(*front_half('L'))
    duct = [xf(box(71.4, NECK - WALL, SCR_BACK, 29.8, -4.9, 19.8), TILT), box(71.4, 76.6, 28, 33, -4.9, 4.9)]
    L = cut(add(xf(b, TILT), cut(hinge_posts(AY_L, SCR_BACK - 1), keepout)), *duct)      # posts must not plug the duct
    b2, f2 = front_hooks(*front_half('R'))
    so, si = standoff()
    R = add(xf(b2, TILT), cut(so, keepout), hinge_posts(AY_R, AY_R - 5))
    R = cut(R, cut(si, xf(box(50, X_END + 3, 0, SCR_BACK, -40, 40), TILT)), xf(box(71.4, NECK - WALL, SCR_BACK, 34, -4.9, 10), TILT), xf(box(71.4, NECK - WALL, SCR_BACK, 29.8, 9, 19.8), TILT),
            box(71.4, 76.6, AY_R - 8, AY_R - 2, -4.9, 4.9))
    return tidy(add(L, xf(R, MIRX))), tidy(add(xf(f, TILT), xf(xf(f2, TILT), MIRX)))

# ============================ temples ============================
def rel(ay): return ay + 0.0

def bump_poly(d=0.0):
    x0, x1 = CAM_X - CAM_D/2 - CLR - WALL, CAM_X + CAM_D/2 + CLR + WALL
    xp = CAM_X + CAM_W/2 + CLR + WALL
    yb = CAM_PY - CAM_EAR - CLR - WALL
    xi = CAM_X - CAM_W/2 - CLR - WALL
    p = [(x0, CAM_FY + 0.3), (x1, CAM_FY + 0.3), (x1, yb - 3.0), (xp - 1.0, yb), (xp, yb + 1.0), (xp, 42.0), (XO - 1, 42.0), (XO - 1, 40.0), (xi, 40.0), (xi, yb), (x0, yb)]
    return inset(p, d) if d else inset(p, 0)

WEDGE = [(CAM_X + CAM_W/2 + CLR + WALL, 42.0), (XO, 62.0), (XO - 1, 62.0)]     # slim fairing behind the camera, holds mic 1
MIC1 = (XO + CLR + MIC_D/2 + .3, 44.5)

def temple(side):
    """returns tub, lid, extra parts dict; modelled at +X"""
    ay = AY_L if side == 'L' else AY_R
    zt = ZO - KNUCKLE
    pl = [(AX + 3.9, ay - 0.3), (XO - 1.5, ay - 0.3), (XO, ay + 2), (XO, Y_BEND - 2), (XO - 2, Y_BEND), (HEAD_X, Y_BEND), (HEAD_X, ay + 3.7), (AX + 3.9, ay + 3.7)]
    tub = prism(pl, 'Z', -ZO, ZO, 1.0, 1.0)
    cav = prism([(AX + 3.9 + WALL, ay - 0.3 + WALL), (XO - 1.5 - WALL*.42, ay - 0.3 + WALL), (XW, ay + 2 + WALL*.42), (XW, Y_BEND - 2 - WALL*.42), (XO - 2 - WALL*.42, Y_END),
                 (HEAD_X - 2, Y_END), (HEAD_X - 2, ay + 1), (AX + 3.9 + WALL, ay + 1)], 'Z', -ZC, ZC)
    extra = {}
    if side == 'L':
        tub = add(tub, prism(bump_poly()[:6] + [(bump_poly()[-3][0], 42.0)] + bump_poly()[-2:], 'Z', CAM_ZO, 0), prism(bump_poly()[:5] + WEDGE + bump_poly()[-4:], 'Z', -ZO, ZO, 0, 1.0))
    tub = cut(tub, cav)
    # knuckle arms = the top and bottom walls carried forward, free to spread outward
    La = 9.5
    for s in (1, -1):
        lo, hi = sorted((s*zt, s*ZO))
        tub = cut(tub, box(HEAD_X - 1, AX + 3.9, ay - 5, ay + La, *sorted((s*(ZC - 0.5), s*(ZO + 1)))))
        arm = add(cyl('Z', AX, ay, 3.4, lo, hi), box(HEAD_X + 0.1, AX + 3.4, ay, ay + La + 1.0, lo, hi))
        cone = loft([(circ(AX, ay, 1.7), s*(zt + 0.2)), (circ(AX, ay, 1.7), s*zt), (circ(AX, ay, 1.3), s*(zt - 1.3))], 'Z')
        nub = loft([(circ(AX, ay - 2.7, 0.75, 16), s*(zt + 0.2)), (circ(AX, ay - 2.7, 0.7, 16), s*zt), (circ(AX, ay - 2.7, 0.3, 16), s*(zt - 0.5))], 'Z')
        tub = add(tub, arm, cone, nub)
    # camera bump cavity
    if side == 'L':
        wx = CAM_D/2 + CLR
        yb = CAM_PY - CAM_EAR - CLR
        tub = cut(tub, box(CAM_X - wx, CAM_X + wx, CAM_FY + 0.3 + WALL, 38, CAM_ZO - 1, ZC),
                  box(CAM_X - CAM_W/2 - CLR, CAM_X + CAM_W/2 + CLR, yb, 40.4, CAM_ZO - 1, ZC),
                  prism([(XO, 38), (CAM_X + CAM_W/2 + CLR, 38), (CAM_X + CAM_W/2 + CLR, 41.2), (XO, 60.2)], 'Z', -ZC, ZC),
                  box(XW - 1, XO + 1, ay + 1.1, 44.5, -ZC, ZC),
                  cyl('Y', CAM_X, CAM_Z, CAM_D/2 + CLR, CAM_FY - 3, CAM_FY + 5))
        # PCB guide posts: board drops in from below between front wall and these
        for x0, x1 in ((CAM_X - CAM_W/2 - CLR - 0.5, CAM_X - CAM_W/2 + 1.6), (CAM_X + CAM_W/2 - 1.6, CAM_X + CAM_W/2 + CLR + 0.5)):
            tub = add(tub, box(x0, x1, CAM_PY + CAM_PCB + CLR, CAM_PY + CAM_PCB + CLR + 1.3, 1.0, ZC + 0.3),
                      box(x0, x1, CAM_PY - CLR - 1.3, CAM_PY - CLR, CAM_Z + 4, ZC + 0.3) if x0 > CAM_X else box(x0, x1, CAM_PY - CLR - 1.3, CAM_PY - CLR, CAM_Z + 4, ZC + 0.3))
        # bottom cover, inlaid, planar hooks
        bx0, bx1 = CAM_X - wx, CAM_X + wx
        px0, px1 = CAM_X - CAM_W/2 - CLR, CAM_X + CAM_W/2 + CLR
        f = FIT
        cov = prism([(bx0 + f, CAM_FY + .3 + WALL + f), (bx1 - f, CAM_FY + .3 + WALL + f), (bx1 - f, yb + f), (px1 - f, yb + f), (px1 - f, 40.4 - f),
                     (px0 + f, 40.4 - f), (px0 + f, yb + f), (bx0 + f, yb + f)], 'Z', CAM_ZO, CAM_ZO + 1.6)
        def fx(x, sg): # u=+Y, v=outward x, w=+z
            m = Matrix(((0, sg, 0, x), (1, 0, 0, 0), (0, 0, 1, CAM_ZO), (0, 0, 0, 1)))
            return lambda me: xf(me, m)
        for x, sg, u in ((bx0, -1, 14.5), (bx1, 1, 14.5), (px0, -1, 31.6), (px1, 1, 31.6)):
            sl, st, wi = hook(fx(x, sg), u)
            HOOK_ZONES.append((*sorted((x + sg*1, x - sg*2.1)), u - 1, u + HOOK_L + 1, CAM_ZO - 1, CAM_ZO + 3, side))
            cov = add(cut(cov, sl), st); tub = cut(tub, wi)
        # stops the cover from sinking in
        tub = add(tub, box(bx0 - .3, bx0 + 1.2, 22.5, 26.5, CAM_ZO + 1.7, CAM_ZO + 4.7), box(bx1 - 1.2, bx1 + .3, 22.5, 26.5, CAM_ZO + 1.7, CAM_ZO + 4.7),
                  box(CAM_X - 4, CAM_X + 4, 39.0, 40.7, CAM_ZO + 1.7, CAM_ZO + 3.4))
        extra['camera_cover'] = tidy(cov)
    # ---- inner plate ("lid") with the ear piece
    y0 = ay + 4.0
    w = 1.6
    pz = ZC - FIT
    lid = prism([(y0, -pz + .4), (ay + La + 1.2, -pz + .4), (ay + La + 1.2, -pz), (Y_END - FIT, -pz), (Y_END - FIT, pz), (ay + La + 1.2, pz), (ay + La + 1.2, pz - .4), (y0, pz - .4)], 'X', HEAD_X, HEAD_X + w)
    lid = add(lid, box(HEAD_X, HEAD_X + 1.4, ay + 1.5, y0 + 1, -4.8, 4.8))      # covers the hinge wires on the head side
    # neck and battery pod
    pl_ = lambda u, v: tuple((POD @ Vector((u, v, 0)))[i] for i in (1, 2))
    h = POD_H/2
    neck = [(Y_END - .3, -9.9), (Y_BEND, -9.9), pl_(0, -h + 1), pl_(3, -h + 1), pl_(3, h - 1), pl_(0, h - 1), (Y_BEND, 10.4), (Y_END - .3, 10.4)]
    lid = add(lid, prism(neck, 'X', HEAD_X, HEAD_X + NECK_T, 0, 0.8),
              xf(prism([(1.5, -h), (POD_L - 2, -h), (POD_L, -h + 2), (POD_L, h - 2), (POD_L - 2, h), (1.5, h), (0, h - 1.5), (0, -h + 1.5)], 'Z', 0, POD_T, 0.8, 0), POD))
    pc = [(WALL, -h + WALL), (POD_L - WALL - 1.2, -h + WALL), (POD_L - WALL, -h + WALL + 1.2), (POD_L - WALL, h - WALL - 1.2), (POD_L - WALL - 1.2, h - WALL), (WALL, h - WALL)]
    lid = cut(lid, xf(prism(pc, 'Z', POD_FLOOR, POD_T + 1), POD))
    zl = POD_T - POD_LID                                                        # underside of the pod cover
    lid = add(lid, xf(box(WALL - .3, WALL + 1.2, -h + 1, 0, POD_FLOOR - .3, zl), POD), xf(box(POD_L - WALL - 1.2, POD_L - WALL + .3, -5.6, 5.6, POD_FLOOR - .3, zl), POD))
    a0, a1 = Vector((Y_END - 1.0, 8.0)), Vector(pl_(WALL + .6, 6.0)); nn = Vector((-(a1 - a0).y, (a1 - a0).x)).normalized()*1.1
    lid = cut(lid, prism([tuple(a0 - nn), tuple(a1 - nn), tuple(a1 + nn), tuple(a0 + nn)], 'X', HEAD_X + 1.3, HEAD_X + 3.4))     # wire tunnel, runs over the speaker
    cov = prism(inset(pc, FIT), 'Z', zl, POD_T)
    for sg in (1, -1):
        for u in (9.0, 31.0):
            m = POD @ Matrix(((1, 0, 0, 0), (0, sg, 0, sg*(h - WALL)), (0, 0, -1, POD_T), (0, 0, 0, 1)))
            sl, st, wi = hook(lambda me: xf(me, m), u)
            q = [m @ Vector((a, b, w_)) for a in (u - 1, u + HOOK_L + 1) for b in (-2.1, 1) for w_ in (-1, 3)]
            HOOK_ZONES.append((*[f(c[i] for c in q) for i in range(3) for f in (min, max)], side))
            cov = add(cut(xf(cov, POD) if cov.name[:3] != 'pod' else cov, sl), st); cov.name = 'pod'; lid = cut(lid, wi)
    extra['pod_cover_' + side] = tidy(cov)
    tub = cut(tub, box(HEAD_X - 1, HEAD_X + NECK_T + FIT, Y_END - 0.5, Y_BEND + 1, -9.9 - FIT, 10.4 + FIT),
              box(HEAD_X - 1, HEAD_X + w + 0.1, Y_END - 0.5, Y_END + 0.01, -ZC, ZC))
    hooks = {'L': (47.8, 88.0, 116.0), 'R': (62.0, 92.0, 116.0)}[side]
    for sg in (1, -1):
        m = Matrix(((0, 0, 1, HEAD_X), (1, 0, 0, 0), (0, sg, 0, sg*ZC), (0, 0, 0, 1)))
        for u in hooks:
            sl, st, wi = hook(lambda me: xf(me, m), u)
            HOOK_ZONES.append((HEAD_X - 1, HEAD_X + 3, u - 1, u + HOOK_L + 1, *sorted((sg*(ZC + 1), sg*(ZC - 2.1))), side))
            lid = add(cut(lid, sl), st); tub = cut(tub, wi)
    # speaker frame + grille on the plate
    sy, sz = COMP_Y[side]['spk'], -1.0
    q = CLR
    fr = cut(box(HEAD_X + w - .2, CX0 + SPK[2] - 1, sy - q - 1.2, min(sy + SPK[0] + q, Y_END - .1), sz - SPK[1]/2 - q - 1.2, sz + SPK[1]/2 + q + 1.2),
             box(HEAD_X, CX0 + 9, sy - q, sy + SPK[0] + q + 5, sz - SPK[1]/2 - q, sz + SPK[1]/2 + q + 5))
    fr = add(fr, box(HEAD_X + w - .2, CX0 + SPK[2] - 1, sy + SPK[0] - 2, Y_END - .1, sz - SPK[1]/2 - q - 1.2, sz - SPK[1]/2 - q))
    fr = common(fr, box(0, 200, sy - q + .05, 200, -50, 50))
    lid = add(lid, fr)
    for i in range(5):
        for j in range(3):
            lid = cut(lid, cyl('X', sy + 4 + i*3.4, sz - 3.4 + j*3.4, 0.8, HEAD_X - 1, HEAD_X + 6, n=12))
    # ---- tub ribs, clips and openings
    ribs = []
    if side == 'L':
        l, b, am = COMP_Y['L']['luck'], COMP_Y['L']['boost'], COMP_Y['L']['amp']
        ribs.append(box(OW - 2.4, XW + .3, b + BOOST[0] + CLR, b + BOOST[0] + CLR + 1.2, -ZC - .3, 5.5))
        ribs.append(box(XW - 5, XW + .3, b + 18.4, b + 23.4, -ZC + BOOST[1] + 2*CLR, -ZC + BOOST[1] + 2*CLR + 1.2))
        ribs.append(box(XW - 3, XW + .3, am + 2, am + 8, -ZC + AMP[1] + 2*CLR, -ZC + AMP[1] + 2*CLR + 1.2))
    else:
        am, x = COMP_Y['R']['amp'], COMP_Y['R']['xiao']
        ribs.append(box(XW - 3, XW + .3, am - CLR - 1.2, am - CLR, -ZC - .3, -8.6))
        ribs.append(box(XW - 3, XW + .3, am + 15, am + 18, -ZC + AMP[1] + 2*CLR, -ZC + AMP[1] + 2*CLR + 1.2))
        for y in (x - CLR - 1.2, x + XIAO[1] + CLR): ribs.append(box(XW - 4.6, XW + .3, y, y + 1.2, -ZC - .3, 4.5))
        # XIAO: USB nose goes down into its hole first, then the top clicks behind a low foot
        ribs.append(box(OW - XIAO[2] - CLR - 1.2, OW - XIAO[2] - CLR, x + 2, x + 6, ZC - .9, ZC + .3))
        # antenna rail; the ceiling is the second one. Mic 2 stands between two ribs
        ay0, my = COMP_Y['R']['ant'], COMP_Y['R']['mic']
        ribs.append(box(XW - 1.2, XW + .3, ay0 + 2, my - 2, ANT_Z - CLR - 1.2, ANT_Z - CLR))
        ribs.append(box(XW - 3, XW + .3, my - CLR - 1.2, my - CLR, -ZC - .3, -2))
    # plate rests
    rests = [(sy + SPK[0] - 9, sy + SPK[0] - 3, -1)] + ([(60, 66, -1), (96, 102, 1)] if side == 'L' else [(72, 78, -1), (105.5, 108.5, 1)])
    for a0, a1, sg in rests:
        ribs.append(box(HEAD_X + 2.6, HEAD_X + 4.2, a0, a1, *sorted((sg*(ZC + .3), sg*(ZC - .85)))))
    tub = add(tub, *ribs)
    # mic: cradle under the sound hole
    if side == 'L': (mx, my) = MIC1; tub = cut(tub, loft([(circ(mx, my, 1.0, 20), ZC - 1), (circ(mx, my, 1.0, 20), ZO - .6), (circ(mx, my, 1.7, 20), ZO + .1)], 'Z'))
    else: tub = cut(tub, loft([(circ(COMP_Y['R']['mic'] + MIC_D/2, MIC2_Z, 1.0, 20), XW - 1), (circ(COMP_Y['R']['mic'] + MIC_D/2, MIC2_Z, 1.0, 20), XO - .6), (circ(COMP_Y['R']['mic'] + MIC_D/2, MIC2_Z, 1.7, 20), XO + .1)], 'X'))
    # switch: slot for the lever, two cheeks
    sx = SW_X[side]
    for sy0 in [COMP_Y[side][k] for k in ('sw', 'cam') if k in COMP_Y[side]]:
        tub = add(tub, *[box(sx - SW[1]/2, sx + SW[1]/2, y, y + 1.2, ZC - 2.6, ZC + .3) for y in (sy0 - CLR - 1.2, sy0 + SW[0] + CLR)])
        tub = cut(tub, box(sx - 1.2, sx + 1.2, sy0 + SW[0]/2 - 2.6, sy0 + SW[0]/2 + 2.6, ZC - .1, ZO + 1))
    if side == 'R':      # USB-C opening in the underside: hidden when worn
        ux, uy, rr, hw = OW - XIAO[2] + 2.6, COMP_Y['R']['xiao'] + XIAO[1]/2, 1.9, 4.7
        tub = cut(tub, hull([(ux + rr*math.cos(t), uy + sg*(hw - rr) + rr*math.sin(t), z) for sg in (1, -1) for z in (-ZO - 1, -ZC + 1) for t in [k*math.pi/8 for k in range(16)]]))
    return tidy(tub), tidy(lid), extra

# where each part starts along the arm
COMP_Y = {'L': dict(luck=41.3, boost=41.3 + LUCK[0] + 0.8, spk=Y_END - CLR - SPK[0], amp=110.0, sw=78.0, cam=94.3),
          'R': dict(ant=54.0, mic=70.5, xiao=86.5, spk=Y_END - CLR - SPK[0], amp=110.0, sw=114.5)}
SW_X = {'L': OW - 2.0, 'R': OW - 2.0}
XIAO_ZB = -ZC + CLR                             # lower board edge; the USB nose points down
ANT_Z = ZC - CLR - ANT[1]
MIC2_Z = -ZC + CLR + MIC_D/2

# ============================ electronics (dummies) ============================
COL = dict(xiao=(.05, .35, .9), antenna=(.95, .75, .1), luckfox=(.1, .65, .25), camera=(.9, .1, .1), screen=(.1, .8, .9), mic=(.65, .2, .9),
           amp=(.95, .45, .05), speaker=(.95, .3, .6), battery=(.98, .85, .1), boost=(.1, .45, .55), switch=(.95, .95, .95), macro=(.35, .35, .4),
           mirror=(.6, .9, 1), optic=(.7, .85, .95), metal=(.75, .75, .78), ffc=(.95, .95, .9), glass=(.55, .8, 1.0), lcd=(.02, .05, .08), wire=(.2, .2, .2))

def electronics():
    """[(name, kind, group, [(mesh, colour)])]  group F / L / R; R meshes are already mirrored"""
    out = []
    def put(name, kind, g, parts):
        if g == 'R' : parts = [(xf(m, MIRX), c) for m, c in parts]
        out.append((name, kind, g, parts))
    # front, both eyes
    g = MIRROR/2
    rotm = Matrix.Translation((EYE_X, HUD_Y, HUD_Z)) @ Matrix.Rotation(math.radians(-45), 4, 'Z')
    for s, m in (('L', TILT), ('R', MIRX @ TILT)):
        F = lambda me: xf(me, m)
        lens = xf(loft([(lens_outline(-GROOVE - .1), -LENS_T/2), (lens_outline(-GROOVE - .1), -LENS_T/2 + .01), (lens_outline(-0.1), 0),
                        (lens_outline(-GROOVE - .1), LENS_T/2)], 'Y'), LF)
        out.append((f"Optician lens {s}", 'optic', 'F', [(F(lens), 'optic')]))
        ring = cut(cyl('X', HUD_Y, HUD_Z, RING_D/2, MACRO_X - RING_T/2, MACRO_X + RING_T/2, n=64), cyl('X', HUD_Y, HUD_Z, GLASS_D/2, 40, 90, n=64))
        out.append((f"Macro lens {s}", 'macro', 'F', [(F(ring), 'macro'), (F(cyl('X', HUD_Y, HUD_Z, GLASS_D/2 - .01, MACRO_X - 1.4, MACRO_X + 1.4, n=64)), 'glass')]))
        out.append((f"Cover glass {s}", 'mirror', 'F', [(F(xf(box(-g, g, -MIRROR_T/2, MIRROR_T/2, -g, g), rotm)), 'mirror')]))
        a = SCR_ACT/2
        out.append((f"HUD screen {s}", 'screen', 'F', [
            (F(box(SCREEN_X + 1.5, SCREEN_X + SCR_T, HUD_Y - SCR_W/2, HUD_Y + SCR_W/2, HUD_Z - SCR_H/2, HUD_Z + SCR_H/2)), 'screen'),
            (F(box(SCREEN_X, SCREEN_X + 1.5, HUD_Y - 8.79, HUD_Y + 8.79, HUD_Z - 10.41, HUD_Z + 10.41)), 'lcd'),
            (F(box(SCREEN_X - .02, SCREEN_X + .3, HUD_Y - a, HUD_Y + a, HUD_Z - a, HUD_Z + a)), 'glass')]))
    for s in 'LR':
        c = COMP_Y[s]; zb = -ZC + CLR
        b0 = WALL + 1.2 + 0.3; w0 = POD_FLOOR + .1
        put(f"Battery {s}", 'battery', s, [(xf(box(b0 + 4, b0 + BAT[0], -BAT[1]/2, BAT[1]/2, w0, w0 + BAT[2]), POD), 'battery'),
                                         (xf(box(b0, b0 + 4, -8, 8, w0 + 1, w0 + BAT[2] - 1), POD), 'boost')])
        sz = -1.0
        put(f"Speaker {s}", 'speaker', s, [(box(CX0, CX0 + SPK[2], c['spk'], c['spk'] + SPK[0], sz - SPK[1]/2, sz + SPK[1]/2), 'speaker')])
        if s == 'L': (mx, my) = MIC1; put("Mic 1", 'mic', s, [(cyl('Z', mx, my, MIC_D/2, ZC - CLR - 1.6, ZC - CLR), 'mic'), (box(mx - 2.4, mx + 2.4, my - 1.9, my + 1.9, ZC - CLR - MIC_T, ZC - CLR - 1.6), 'metal')])
        else: my = c['mic'] + MIC_D/2; put("Mic 2", 'mic', s, [(cyl('X', my, MIC2_Z, MIC_D/2, OW - 1.6, OW), 'mic'), (box(OW - MIC_T, OW - 1.6, my - 2.4, my + 2.4, MIC2_Z - 1.9, MIC2_Z + 1.9), 'metal')])
        ax = OW
        put(f"Amp {s}", 'amp', s, [(box(ax - 1.6, ax, c['amp'], c['amp'] + AMP[0], zb, zb + AMP[1]), 'amp'),
                                  (box(ax - AMP[2], ax - 1.6, c['amp'] + 5, c['amp'] + 13, zb + 4, zb + 12), 'metal')])
        x = SW_X[s]
        for name, y in (("Mic mute switch", c['sw']), ("Camera power switch", c['cam'])) if s == 'L' else (("Main power switch", c['sw']),):
            put(name, 'switch', s, [
                (box(x - SW[1]/2, x + SW[1]/2, y, y + SW[0], ZC - CLR/2 - SW[2], ZC - CLR/2), 'metal'),
                (box(x - .75, x + .75, y + SW[0]/2 - 2, y + SW[0]/2, ZC - CLR/2, ZC - CLR/2 + SW_LEVER), 'switch')])
    c = COMP_Y['R']; ux = OW - XIAO[2] + 1.0; yc = c['xiao'] + XIAO[1]/2; zb = XIAO_ZB
    put("XIAO ESP32-S3", 'xiao', 'R', [(box(ux - 1.0, ux, c['xiao'], c['xiao'] + XIAO[1], zb, zb + XIAO[0]), 'xiao'),
        (hull([(ux + 1.6 + 1.6*math.cos(t), yc + sg*2.85 + 1.6*math.sin(t), z) for sg in (1, -1) for z in (zb - XIAO_USB, zb + 6) for t in [k*math.pi/8 for k in range(16)]]), 'metal'),
        (box(ux, OW, yc - 5, yc + 5, zb + 7, zb + 18), 'metal')])
    put("2.4 GHz antenna", 'antenna', 'R', [(box(XW - ANT[2] - .1, XW - .1, c['ant'], c['ant'] + ANT[0], ANT_Z, ANT_Z + ANT[1]), 'antenna')])
    c = COMP_Y['L']; zb = -ZC + CLR
    lx = XW - CLR - LUCK[2]
    put("Luckfox Pico Mini A", 'luckfox', 'L', [(box(lx + 1.8, lx + 2.8, c['luck'], c['luck'] + LUCK[0], -LUCK[1]/2, LUCK[1]/2), 'luckfox'),
        (box(lx + 2.8, lx + 6.0, c['luck'] + LUCK[0] - 7, c['luck'] + LUCK[0], -4.5, 4.5), 'metal'),
        (box(lx, lx + 1.8, c['luck'] + LUCK[0] - 7, c['luck'] + LUCK[0], -6, 6), 'metal'),
        (box(lx + .6, lx + 1.8, c['luck'] + 6, c['luck'] + 16, -5, 5), 'lcd'),
        (box(lx + 2.8, lx + 4.8, c['luck'] + 1, c['luck'] + 4, -8, 8), 'ffc')])
    put("MT3608 boost", 'boost', 'L', [(box(XW - CLR - 1.6, XW - CLR, c['boost'], c['boost'] + BOOST[0], zb, zb + BOOST[1]), 'boost'),
        (box(XW - CLR - BOOST[2], XW - CLR - 1.6, c['boost'] + 22, c['boost'] + 28, zb + 1, zb + 7), 'metal'),
        (box(XW - CLR - 6.0, XW - CLR - 1.6, c['boost'] + 10, c['boost'] + 19, zb + 11.5, zb + 16.5), 'xiao')])
    zt = ZC - CLR
    cz = CAM_Z
    put("SC3336 camera", 'camera', 'L', [
        (box(CAM_X - CAM_W/2, CAM_X + CAM_W/2, CAM_PY, CAM_PY + CAM_PCB, zt - CAM_H, zt), 'camera'),
        (cyl('Y', CAM_X, cz, CAM_D/2, CAM_FY, CAM_FY + 5.5, n=48), 'lcd'),
        (cyl('Y', CAM_X, cz, 6.6, CAM_FY + 5.5, CAM_PY - CAM_BASE[2], n=48), 'macro'),
        (box(CAM_X - 6.6, CAM_X + 6.6, CAM_PY - CAM_BASE[2], CAM_PY, cz - CAM_BASE[1]/2, cz + 6.6), 'macro'),
        (box(CAM_X - CAM_BASE[0]/2, CAM_X + CAM_BASE[0]/2, CAM_PY - 2, CAM_PY, cz - 2.5, cz + 2.5), 'macro'),
        (cyl('Y', CAM_X, cz, CAM_FRONT_R, CAM_FY - .05, CAM_FY + .5, n=48), 'glass'),
        (box(CAM_X - 7.1, CAM_X + 7.1, CAM_PY + CAM_PCB, CAM_PY + CAM_PCB + CAM_CONN, zt - CAM_H + .5, zt - CAM_H + 5.5), 'ffc')])
    # ribbon: down out of the camera socket, back, then turns 90 degrees into the Luckfox CSI socket
    path = [((CAM_X - 1, 36.9, -10.5), (1, 0, 0), 5.5), ((CAM_X - 1, 37.6, -10.2), (1, 0, 0), 5.5), ((CAM_X - 3, 38.4, -6), (.95, .1, .3), 5.5), ((CAM_X - 5.5, 39.4, -2.5), (.55, .1, .85), 5.5),
            ((CAM_X - 8, 40.3, -.5), (.1, .02, 1), 5.5), ((lx + 3.9, 41.6, 0), (0, 0, 1), 5.5), ((lx + 3.9, 42.4, 0), (0, 0, 1), 5.5)]
    bm = bmesh.new(); prev = None
    for p, d, h in path:
        d = Vector(d).normalized(); v = [bm.verts.new(Vector(p) + d*k) for k in (-h, h)]
        if prev: bm.faces.new((prev[0], prev[1], v[1], v[0]))
        prev = v
    r = bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.12)
    put("Camera ribbon (FFC)", 'ffc', 'L', [(from_bm(bm), 'ffc')])
    return out

def fold_matrix(side, deg):
    s = 1 if side == 'L' else -1
    p = Vector((AX*s, AY_L if side == 'L' else AY_R, 0))
    return Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg)*s, 4, 'Z') @ Matrix.Translation(-p)

def camera_cone(length=70, extra=0.0):
    r = CAM_FRONT_R + extra
    return cyl('Y', CAM_X, CAM_Z, r + length*math.tan(math.radians(CAM_FOV/2)), CAM_FY - length, CAM_FY - .06, r, n=72)

# ============================ checks ============================
def bvh(me, m=None):
    bm = bmesh.new(); bm.from_mesh(me)
    if m: bm.transform(m)
    t = BVHTree.FromBMesh(bm); bm.free(); return t

def in_hook(p):
    q = Vector((abs(p.x), p.y, p.z)); t = TILT.inverted() @ q
    return any(z[0] <= c.x <= z[1] and z[2] <= c.y <= z[3] and z[4] <= c.z <= z[5] for z in HOOK_ZONES for c in [t if z[6] == 'F' else q])

rnd = random.Random(1)
def mesh_check(me):
    """same tests as the 3D-Print Toolbox: non-manifold edges, zero faces, self-intersection, ray thickness"""
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    nonman = sum(not e.is_manifold for e in bm.edges); noncont = sum(e.is_manifold and not e.is_contiguous for e in bm.edges)
    # islands
    seen, isl = set(), 0
    for v in bm.verts:
        if v in seen: continue
        isl += 1; st = [v]; seen.add(v)
        while st:
            for e in st.pop().link_edges:
                for o in e.verts:
                    if o not in seen: seen.add(o); st.append(o)
    t = BVHTree.FromBMesh(bm, epsilon=0)
    selfx = 0
    for a, b in t.overlap(t):
        if a < b and not set(bm.faces[a].verts) & set(bm.faces[b].verts):
            selfx += 1; print('selfx', [tuple(round(c, 3) for c in v.co) for f in (a, b) for v in bm.faces[f].verts])
    thin = []
    for f in bm.faces:
        A = f.calc_area()
        if A < 0.05: continue
        vs = [v.co for v in f.verts]
        n = f.normal
        for _ in range(min(80, 4 + int(A/1.5))):
            q, w = math.sqrt(rnd.random()), rnd.random()
            p = vs[0]*(1-q) + vs[1]*(q*(1-w)) + vs[2]*(q*w) - n*1e-3
            h = t.ray_cast(p, -n, 10)
            # only opposite, roughly parallel walls count as a "wall"
            if h[0] and h[1].dot(n) < -0.94 and h[3] < 1.19 and not in_hook(p): thin.append((round(h[3], 2), tuple(round(c, 1) for c in p), round(A, 2)))
    bm.free()
    thin.sort()
    return dict(nonmanifold=nonman, flipped=noncont, islands=isl, self_intersections=selfx, thin=thin)

def run_checks(P, E):
    R = {}
    R['volume_mm3'] = {k: round(volume(m)) for k, m in P.items()}
    R['mesh'] = {k: mesh_check(m) for k, m in P.items()}
    grp = lambda k: 'F' if k.startswith('front') else k[-1] if k[-1] in 'LR' else 'L'
    hits = []
    for n, kind, g, parts in E:
        for me, _ in parts:
            for k, pm in P.items():
                c = common(me, pm); v = volume(c)
                if v > 1e-3: hits.append((n, k, round(v, 3), where(c)))
    R['part_vs_print_open'] = hits
    ee = []
    for i, a in enumerate(E):
        for b in E[i+1:]:
            if a[2] != b[2]: continue
            v = sum(volume(common(x, y)) for x, _ in a[3] for y, _ in b[3])
            if v > 1e-3: ee.append((a[0], b[0], round(v, 3)))
    R['part_vs_part'] = ee
    R['print_vs_print_open'] = [(a, b, round(volume(c), 3), where(c)) for i, a in enumerate(P) for b in list(P)[i+1:] for c in [common(P[a], P[b])] if volume(c) > 1e-3]
    # folding: left goes down first, then right on top of it; opens in reverse
    front = [(k, P[k]) for k in P if grp(k) == 'F'] + [(n, m) for n, _, g, ps in E if g == 'F' for m, _ in ps]
    arm = {s: [(k, P[k]) for k in P if grp(k) == s] + [(n, m) for n, _, g, ps in E if g == s for m, _ in ps] for s in 'LR'}
    fold = []
    def test(A, ma, B, tag):
        for na, a in A:
            am = xf(a, ma) if ma else a
            ta = bvh(am)
            for nb, b in B:
                if ta.overlap(b[1]) :
                    c = common(am, b[0]); v = volume(c)
                    if v > 1e-3: fold.append((tag, na, nb, round(v, 3), where(c)))
    pre = lambda L, m=None: [(n, (lambda q: (q, bvh(q)))(xf(x, m) if m else x)) for n, x in L]
    F = pre(front); R0 = pre(arm['R']); L90 = pre(arm['L'], fold_matrix('L', FOLD_MAX))
    steps = [i*5 for i in range(int(FOLD_MAX//5) + 1)]
    for d in steps:
        test(arm['L'], fold_matrix('L', d), F, f"L{d}/front"); test(arm['L'], fold_matrix('L', d), R0, f"L{d}/R0")
    for d in steps:
        test(arm['R'], fold_matrix('R', d), F, f"R{d}/front"); test(arm['R'], fold_matrix('R', d), L90, f"R{d}/L90")
    R['detent_rub'] = max([f[3] for f in fold if f[3] < .2 and 'temple' in f[1] and f[2] == 'front_body'] or [0])
    fold = [f for f in fold if not (f[3] < .2 and 'temple' in f[1] and f[2] == 'front_body')]   # detent nub, 0.2 mm by design
    R['fold'] = fold; R['fold_steps'] = steps
    cone = camera_cone()
    R['camera_cone'] = [(k, round(v, 2)) for k, m in P.items() for v in [volume(common(cone, m))] if v > 1e-3]
    # HUD: eye -> glass -> macro lens -> screen, a bundle of rays over the active area
    solids = {k: bvh(P[k]) for k in P if grp(k) == 'F'}
    hud = []
    for s, M in (('L', TILT), ('R', MIRX @ TILT)):
        for u in (-.45, 0, .45):
            for v in (-.45, 0, .45):
                a = SCR_ACT
                scr = Vector((SCREEN_X - .3, HUD_Y + u*a, HUD_Z + v*a)); mac = Vector((MACRO_X, HUD_Y + u*a*.8, HUD_Z + v*a*.8))
                gl = Vector((EYE_X - (0 + u*a*.5), HUD_Y + u*a*.5, HUD_Z + v*a*.5)); eye = Vector((EYE_X, HUD_Y + CORNEA_GAP, HUD_Z))
                for p, q in ((scr, mac), (mac, gl), (gl, eye)):
                    p, q = M @ p, M @ q; d = q - p
                    for k, t in solids.items():
                        h = t.ray_cast(p, d.normalized(), d.length)
                        if h[0]: hud.append((s, u, v, k, tuple(round(c, 1) for c in h[0])))
    R['hud_blocked'] = hud
    kw = {}
    for n, kind, g, parts in E: kw[g] = kw.get(g, 0) + WEIGHT.get(kind, 0)
    pr = {k: v*PETG for k, v in R['volume_mm3'].items()}
    R['weight'] = dict(electronics=kw, prints={k: round(v, 1) for k, v in pr.items()},
                       left_arm=round(kw['L'] + sum(v for k, v in pr.items() if grp(k) == 'L'), 1),
                       right_arm=round(kw['R'] + sum(v for k, v in pr.items() if grp(k) == 'R'), 1),
                       front=round(kw['F'] + sum(v for k, v in pr.items() if grp(k) == 'F'), 1),
                       print_total=round(sum(pr.values()), 1), wires=WEIGHT['wire'],
                       total=round(sum(kw.values()) + sum(pr.values()) + WEIGHT['wire'], 1))
    def bb(m): return [round(max(v.co[i] for v in m.vertices) - min(v.co[i] for v in m.vertices), 1) for i in range(3)]
    R['bbox'] = {k: bb(m) for k, m in P.items()}
    allv = [v.co for m in P.values() for v in m.vertices]
    R['overall'] = [round(max(v[i] for v in allv) - min(v[i] for v in allv), 1) for i in range(3)]
    return R

def exposure(P, E):
    """can a part be seen from outside through a hole that should not be there?"""
    bm = bmesh.new()
    for m in list(P.values()) + [m for n, k, g, ps in E if k in ('macro', 'optic') for m, _ in ps]: bm.from_mesh(m)
    T = BVHTree.FromBMesh(bm); bm.free()
    N = 160; dirs = []
    for i in range(N):
        z = 1 - 2*(i + .5)/N; a = i*2.399963; q = math.sqrt(1 - z*z); dirs.append(Vector((q*math.cos(a), q*math.sin(a), z)))
    out = {}
    for n, kind, g, ps in E:
        if kind in ('macro', 'optic', 'mirror'): continue
        seen = {}
        for me, _ in ps:
            own = bvh(me); V = [p.center + p.normal*.02 for p in me.polygons]; V = V[::max(1, len(V)//24)]
            for p in V:
                for d in dirs:
                    if own.ray_cast(p, d)[0]: continue
                    if not T.ray_cast(p, d)[0]:
                        key_ = max(((abs(d[i]), ('+' if d[i] > 0 else '-') + 'XYZ'[i]) for i in range(3)))[1]; seen[key_] = seen.get(key_, 0) + 1
        if seen: out[n] = seen
    return out

def build_prints():
    P = {}
    P['front_body'], P['front_face'] = build_front()
    tub, lid, ex = temple('L'); P['temple_L'], P['plate_L'] = tub, lid; P.update(ex)
    tub, lid, ex = temple('R'); P['temple_R'], P['plate_R'] = tidy(xf(tub, MIRX)), tidy(xf(lid, MIRX)); P.update({k: tidy(xf(m, MIRX)) for k, m in ex.items()})
    return P

# ============================ wires ============================
WCOL = {k: tuple((int(h[i:i+2], 16)/255)**2.2 for i in (0, 2, 4)) for k, h in dict(BCLK='1f6fd1', WS='8a3fd1', SD='1b9e5a', DIN='0f9aa0', SCK='c27d0e', MOSI='d1407a',
        DC='6b6f76', CSR='a0522d', CSL='556b2f', TX='d1462f', RX='e08a00', BAT='8b1a1a', RAW='8b1a1a', V3='c8371e', MIC3='e0662f', V5='a3007d', GND='0a0a0a', SPK='bbbbbb', ANT='333333').items()}
HINGE_R = ['SCK', 'MOSI', 'DC', 'CSR', 'CSL', 'V3', 'GND', 'BCLK', 'WS', 'DIN', 'SD', 'TX', 'RX', 'BAT', 'RAW', 'MIC3']
HINGE_L = ['V3', 'GND', 'BCLK', 'WS', 'DIN', 'SD', 'TX', 'RX', 'BAT', 'RAW', 'MIC3']
CROSS = [n for n in HINGE_R if n != 'CSR']

def hslot(net, side):
    """place of a wire in the hinge bundle: two columns, 0.75 pitch"""
    L = HINGE_R if side == 'R' else HINGE_L
    i = L.index(net); rows = (len(L) + 1)//2
    return (-.45 if i % 2 else .45), (i//2 - (rows - 1)/2)*0.75

def tslot(net):
    """place in the brow trough: 3 across, 5 deep"""
    i = CROSS.index(net) if net in CROSS else 0
    return (i % 3 - 1)*0.75, 4.55 + (i//3)*0.74

def hinge_path(net, side, deg):
    ay = AY_L if side == 'L' else AY_R
    dx, z = hslot(net, side)
    a = math.radians(deg)
    P = [Vector((AX + dx, ay + y, z)) for y in (-5, -3.4, -1.9)]
    P.append(Vector((AX + dx*math.cos(a/2), ay + dx*math.sin(a/2), z)))
    P += [Vector((AX + dx*math.cos(a) - y*math.sin(a), ay + dx*math.sin(a) + y*math.cos(a), z)) for y in (1.6, 2.2)]
    return P

def front_paths():
    """[(net, side or None, points)] for the fixed wires inside the front, world space"""
    out = []
    def side_run(net, side):
        """hinge -> duct -> trough entry"""
        ay = AY_L if side == 'L' else AY_R
        dx, z = hslot(net, side); u, y = tslot(net)
        k = HINGE_R.index(net)
        xd = 73.4 + (k % 6)*0.7; yd = 28.0 + (k//6)*0.68
        T = lambda x, yy, zz: TILT @ Vector((x, yy, zz))
        return [Vector((AX + dx, ay - 5, z))] + ([Vector((AX + dx, ay - 12, z))] if side == 'R' else []) + \
               [T(xd, yd + .4, z*.6), T(xd, yd, 6), T(xd, yd, 17.6 + (k//6)*.7), T(xd, yd - 4, 17.7 + (k//6)*.7)], (xd, k)
    tr = lambda net: [TILT @ Vector((p[0], tslot(net)[1], p[1])) for p in off(TROUGH, tslot(net)[0]) if 0 <= p[0] <= 71]
    m = lambda P: [Vector((-p.x, p.y, p.z)) for p in P]
    for net in CROSS:
        a, (xd, k) = side_run(net, 'R')
        u, y = tslot(net)
        half = [TILT @ Vector((max(xd, 74.0), y, 19.2 + u*.35))] + tr(net)[::-1]
        if net in HINGE_L: b, _ = side_run(net, 'L')
        else:                                                       # ends at the left screen
            b = screen_drop(net); 
        out.append((net, 'F', m(a + half) + tr(net) + [TILT @ Vector((max(xd, 74.0), y, 19.2 + u*.35))] + b[::-1]))
    for net in ('SCK', 'MOSI', 'DC', 'CSR', 'V3', 'GND'):           # taps to the right screen
        out.append((net + ' R', 'F', m(screen_drop(net))))
    for net in ('V3', 'GND'): out.append((net + ' L', 'F', screen_drop(net)))
    return out

def screen_drop(net):
    i = ['V3', 'GND', 'MOSI', 'SCK', 'CSL', 'DC', 'CSR'].index(net); i = 4 if net == 'CSR' else i
    T = lambda x, y, z: TILT @ Vector((x, y, z))
    xs = SCREEN_X + SCR_T
    return [T(xs + .35, HUD_Y - 3 + i*1.1, HUD_Z + 2 - i*.3), T(xs + .65, HUD_Y - 3 + i*1.1, 9), T(xs + .5, HUD_Y - 2.8 + i*1.1, 16.5), T(79.3, HUD_Y - 2.8 + i*1.1, 18.6), T(76.4, HUD_Y - 2.8 + i*1.1, 18.5)]

def arm_paths(side):
    """wires that live inside one arm, in +X model space: [(label, net, points)]"""
    ay = AY_L if side == 'L' else AY_R
    c = COMP_Y[side]; out = []; lane = {}
    def L(net):                                 # lanes: a flat bundle under the arm's ceiling, next to the inner plate
        i = lane.setdefault(net, len(lane)); return CX0 + .75 + (i % 3)*0.72, 9.6 - (i//3)*0.8
    def route(label, net, a, b, up=True):
        """a (or a height on the lane) -> along the lane -> over and down to b"""
        x, z = L(net); b = Vector(b); a = Vector((x, a, z)) if isinstance(a, (int, float)) else Vector(a)
        P = [a] + ([] if abs(a.x - x) < 1e-6 else [Vector((x, a.y, z))]) + [Vector((x, b.y, z))]
        out.append((label, net, P + ([Vector((b.x, b.y, z))] if up else []) + [b]))
    def from_hinge(label, net, b, up=True):
        dx, z0 = hslot(net, side); x, z = L(net); b = Vector(b)
        out.append((label, net, [Vector((AX + dx, ay + 2.2, z0)), Vector((AX + dx, ay + 3.0, z0)), Vector((x, ay + 8.5, z)), Vector((x, b.y, z))] + ([Vector((b.x, b.y, z))] if up else []) + [b]))
    def pod(label, net, i, end):                # battery lead: pod -> neck tunnel -> over the speaker -> end
        x, z = L(net); w = HEAD_X + 1.9 + i*.85
        p = lambda u, v: Vector((w, *(POD @ Vector((u, v, 0)))[1:]))
        out.append((label, net, [p(WALL + 2.2, 4.5 - i), p(WALL + .6, 6.0), Vector((w, Y_END - .6, 8.0)), Vector((x, Y_END - 5, z)), Vector((x, end[1], z)), Vector(end)]))
    amp = lambda i: (OW - 1.6 - .32, c['amp'] + 1.4, 5.4 - i*2.4)
    sw = lambda i, k='sw': (SW_X[side], c[k] + 1.8 + 2.5*i, ZC - SW[2] - .5)
    spk = lambda i: (CX0 + SPK[2] + .32, c['spk'] + 1.6, 2 - i*3)
    lane_at = lambda n, y: (L(n)[0], y, L(n)[1])
    if side == 'R':
        for n in ('BCLK', 'WS', 'DIN', 'BAT', 'GND', 'RAW'): L(n)       # the ones that go past the speaker sit on top
        px = OW - XIAO[2] - .32; yc = c['xiao'] + XIAO[1]/2
        lc = ['D0', 'D1', 'D2', 'D3', 'D4', 'D5', 'D6']; rc = ['5V', 'GND', '3V3', 'D10', 'D9', 'D8', 'D7']
        def pin(n):
            col, y = (lc, yc - 7.6) if n in lc else (rc, yc + 7.6)
            return (px, y, XIAO_ZB + 2.9 + 2.54*col.index(n))
        my = c['mic'] + MIC_D/2; mic = lambda i: (OW - 1.6 - .32, my - 2 + i*1.0, MIC2_Z + 5.2)
        for net, p in dict(SCK='D8', MOSI='D10', DC='D2', CSR='D1', CSL='D5', V3='3V3', GND='GND', BCLK='D0', WS='D3', DIN='D4', SD='D9', TX='D6', RX='D7').items():
            from_hinge(f"XIAO {p}", net, pin(p), False)
        from_hinge('Main switch OUT', 'BAT', sw(1), False); from_hinge('Main switch IN', 'RAW', sw(0), False); from_hinge('Mic 2 VDD', 'MIC3', mic(0), False)
        route('Main switch OUT - XIAO BAT+', 'BAT', sw(1), (px, yc + 2, XIAO_ZB + 12), False); route('GND - XIAO BAT-', 'GND', yc + 6, (px, yc - 2, XIAO_ZB + 12), False)
        pod('Battery R + - main switch IN', 'RAW', 0, sw(0)); pod('Battery R - - GND', 'GND', 1, lane_at('GND', c['amp']))
        for i, (n, t) in enumerate((('BCLK', 'BCLK'), ('WS', 'LRC'), ('DIN', 'DIN'), ('BAT', 'VIN'), ('GND', 'GND'))): route(f"Amp R {t}", n, c['amp'] - 6, amp(i))
        for i, (n, t) in enumerate((('BCLK', 'SCK'), ('WS', 'WS'), ('SD', 'SD'), ('GND', 'GND'))): route(f"Mic 2 {t}", n, my - 7, mic(i + 1), False)
        out.append(('Antenna cable', 'ANT', [Vector((OW - 2.2, c['xiao'] + 2.4, XIAO_ZB + 19.4)), Vector((OW - 2.0, c['xiao'] - 1.6, 8.6)), Vector((XW - .85, c['ant'] + ANT[0] - 3, ANT_Z + 3))]))
    else:
        yb = c['boost']; bx = OW - 1.6 - .32
        lf = lambda k: (OW - LUCK[2] + 1.8 - .32, c['luck'] + LUCK[0] - 1.3 - 2.54*k, 9.2)
        IN, OUT = yb + 34.6, yb + 1.4
        mic = lambda i: (MIC1[0] - 2 + i*1.0, MIC1[1] - 5.2, ZC - CLR - 1.95)
        def to_mic(label, net, i):              # in front of the Luckfox, over the camera ribbon
            dx, z0 = hslot(net, side); q = Vector(mic(i))
            out.append((label, net, [Vector((AX + dx, ay + 2.2, z0)), Vector((AX + dx, ay + 3.0, z0)), Vector((OW - 1.5, ay + 3.2, 6.6 + i*.62)), Vector((XO + 2.5, ay + 3.2, 6.6 + i*.62)), q]))
        from_hinge('Luckfox RX', 'TX', lf(4), False); from_hinge('Luckfox TX', 'RX', lf(3), False); from_hinge('Mute switch IN', 'V3', sw(0), False)
        pod('Battery L +', 'RAW', 0, lane_at('RAW', ay + 8.5)); out[-1] = (out[-1][0], out[-1][1], [Vector((AX + hslot('RAW', side)[0], ay + 2.2, hslot('RAW', side)[1])), Vector((AX + hslot('RAW', side)[0], ay + 3.0, hslot('RAW', side)[1]))] + out[-1][2][::-1])
        from_hinge('Camera switch IN', 'BAT', sw(0, 'cam'), False); o = sw(1, 'cam')      # off while charging: the Luckfox uses more than the charger gives
        out.append(('Camera switch OUT - MT3608 IN+', 'BAT', [Vector(o), Vector((bx, IN, o[2])), Vector((bx, IN, 4.4))])); from_hinge('MT3608 IN-', 'GND', (bx - .7, IN, -9.4))
        for i, (n, t) in enumerate((('BCLK', 'BCLK'), ('WS', 'LRC'), ('DIN', 'DIN'))): from_hinge(f"Amp L {t}", n, amp(i))
        route('Amp L VIN + SD', 'BAT', o[1] - 2.5, amp(3)); route('Amp L GND', 'GND', IN, amp(4))
        to_mic('Mic 1 SD', 'SD', 3); from_hinge('Mute switch OUT', 'MIC3', sw(1), False); to_mic('Mic 1 VDD', 'MIC3', 0)
        for i, (n, t) in enumerate((('BCLK', 'SCK'), ('WS', 'WS'), ('GND', 'GND + L/R'))): to_mic(f"Mic 1 {t}", n, (1, 2, 4)[i])
        pod('Battery L - - GND', 'GND', 1, lane_at('GND', IN))
        route('MT3608 OUT+ - Luckfox VBUS', 'V5', (bx, OUT, 4.4), lf(0), False); route('MT3608 OUT- - Luckfox GND', 'GND', (bx, OUT, -9.4), lf(1), False)
    for i in (0, 1): route(f"Speaker {side} {'+-'[i]}", 'SPK', (OW - 1.6 - .32, c['amp'] + 16.4, 5 - i*2.4), spk(i))
    return out

def rounded(P, r=0.9, k=3):
    """round the corners of a polyline"""
    P = [Vector(p) for p in P]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, v = a - b, c - b; d = min(r, u.length*.45, v.length*.45)
        if d < 1e-3: out.append(b); continue
        p, q = b + u.normalized()*d, b + v.normalized()*d
        out += [(p*(1-t)**2 + b*2*t*(1-t) + q*t*t) for t in (i/k for i in range(k + 1))]
    return out + [P[-1]]

def is_inside(t, q, d=Vector((.3713, .5571, .7428)).normalized()):
    n, o = 0, q.copy()
    while n < 99:
        h = t.ray_cast(o, d)
        if not h[0]: break
        n += 1; o = h[0] + d*1e-4
    return n % 2 == 1

def check_wires(P, E):
    """distance of every wire centre-line to printed parts; hinge bundle at each fold angle"""
    res = dict(static=[], hinge=[], hinge_min_gap=9)
    def probe(tag, pts, trees, lim, store):
        pts = [Vector(p) for p in pts]
        for a, b in zip(pts, pts[1:]):
            n = max(1, int((b - a).length/.4))
            for i in range(n + 1):
                q = a.lerp(b, i/n)
                for k, t in trees.items():
                    h = t.find_nearest(q, 3)
                    if not h[0]: continue
                    inside = h[3] < 4 and is_inside(t, q) and is_inside(t, q, Vector((-.613, .271, -.742)).normalized())      # two rays: one can graze an edge
                    if inside or h[3] < lim: store.append((tag, k, tuple(round(c, 1) for c in q), round(-h[3] if inside else h[3], 2)))
                    if store is res['hinge'] or tag.startswith('H '): res['hinge_min_gap'] = min(res['hinge_min_gap'], round((-h[3] if inside else h[3]) - WIRE_D/2, 2))
    T = {k: bvh(m) for k, m in P.items()}
    F = {k: T[k] for k in T if k.startswith('front')}
    for net, _, pts in front_paths(): probe('F ' + net, rounded(pts), F, .29, res['static'])
    for s in 'LR':
        A = {k: T[k] for k in T if k[-1] == s or (s == 'L' and k.startswith('cam'))}
        for lab, net, pts in arm_paths(s):
            pts = rounded(pts)
            if s == 'R': pts = [Vector((-p.x, p.y, p.z)) for p in pts]
            probe(f"{s} {lab}", pts, A, .29, res['static'])
        for d in range(0, int(FOLD_MAX) + 1, 5):
            Td = dict(F); Td.update({k: bvh(P[k], fold_matrix(s, d)) for k in A})
            for net in (HINGE_L if s == 'L' else HINGE_R):
                pts = hinge_path(net, s, d)
                if s == 'R': pts = [Vector((-p.x, p.y, p.z)) for p in pts]
                probe(f"H {s}{d} {net}", rounded(pts, 1.2), Td, .3, res['hinge'])
    return res

# ============================ scene ============================
def material(name, col, rough=.45, metal=0., alpha=None, ctl=None, emit=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    m.diffuse_color = (*col, 1 if alpha is None else alpha)
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    if alpha is not None: b.inputs['Alpha'].default_value = alpha; m.surface_render_method = 'BLENDED'; m.use_transparency_overlap = False
    if ctl:
        m.surface_render_method = 'DITHERED'
        d = b.inputs['Alpha'].driver_add('default_value').driver; d.type = 'SCRIPTED'
        v = d.variables.new(); v.name = 's'; v.targets[0].id = ctl; v.targets[0].data_path = '["see_through"]'; d.expression = '1 - 0.86*s'
    return m

def drive(idblock, path, idx, ctl, prop, expr):
    d = (idblock.driver_add(path, idx) if idx is not None else idblock.driver_add(path)).driver; d.type = 'SCRIPTED'
    v = d.variables.new(); v.name = 'f'; v.targets[0].id = ctl; v.targets[0].data_path = f'["{prop}"]'; d.expression = expr

def populate(sc, P, E, tag=""):
    """objects, rig and materials for one scene. Returns a dict of everything animatable."""
    G = dict(P={}, E={}, W={}, H={})
    def coll(n):
        c = bpy.data.collections.new(n + tag); sc.collection.children.link(c); return c
    cp, ce, cw, cr = coll("Printed parts"), coll("Electronics"), coll("Wires"), coll("Rig")
    ctl = bpy.data.objects.new("EDITH controls" + tag, None); cr.objects.link(ctl); ctl.empty_display_size = 12; ctl.location = (0, 60, 45)
    for k, hi, txt in (('fold_L', FOLD_MAX, 'left arm, degrees'), ('fold_R', FOLD_MAX, 'right arm, degrees (fold the left one first)'), ('see_through', 1.0, '1 = shells transparent')):
        ctl[k] = 0.0; ctl.id_properties_ui(k).update(min=0.0, max=hi, soft_min=0.0, soft_max=hi, description=txt)
    G['ctl'] = ctl
    for s in 'LR':
        e = bpy.data.objects.new(f"Hinge {s}{tag}", None); cr.objects.link(e); e.empty_display_type = 'SINGLE_ARROW'; e.empty_display_size = 20
        e.location = (AX if s == 'L' else -AX, AY_L if s == 'L' else AY_R, 0)
        drive(e, 'rotation_euler', 2, ctl, f'fold_{s}', ('' if s == 'L' else '-') + 'radians(f)'); G['H'][s] = e
    shell = material("Shell - matte black PETG" + tag, (.011, .011, .012), .62, ctl=ctl)
    G['shell'] = shell
    M = {}
    for k, c in COL.items():
        M[k] = material(k + tag, c, .4, .7 if k in ('metal', 'macro') else 0, alpha={'glass': .35, 'mirror': .35, 'optic': .16}.get(k))
    G['M'] = M
    def place(o, g, c):
        c.objects.link(o)
        if g in 'LR':
            o.parent = G['H'][g]; o.matrix_parent_inverse = Matrix.Translation(-G['H'][g].location)
    for k, me in P.items():
        me2 = me.copy(); me2.name = k; me2.materials.clear(); me2.materials.append(shell)
        for pf in me2.polygons: pf.material_index = 0
        o = bpy.data.objects.new(k + tag, me2); place(o, 'F' if k.startswith('front') else 'L' if k[-1] == 'L' or k.startswith('cam') else 'R', cp); G['P'][k] = o
    for n, kind, g, parts in E:
        bm = bmesh.new(); names = []
        for me, c in parts:
            if c not in names: names.append(c)
            n0 = len(bm.faces); bm.from_mesh(me); bm.faces.ensure_lookup_table()
            for f in bm.faces[n0:]: f.material_index = names.index(c)
        me = bpy.data.meshes.new(n); bm.to_mesh(me); bm.free()
        for c in names: me.materials.append(M[c])
        o = bpy.data.objects.new(n + tag, me); place(o, g, ce); G['E'][n] = o
    WM = {k: material("wire " + k + tag, c, .5) for k, c in WCOL.items()}; G['WM'] = WM
    def curve(name, net, pts, g, keys=None):
        cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = WIRE_D/2; cu.bevel_resolution = 2; cu.use_fill_caps = True
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for q, p in zip(sp.points, pts): q.co = (*p, 1)
        cu.materials.append(WM[net.split()[0]])
        o = bpy.data.objects.new(name + tag, cu); place(o, g, cw)
        if keys:
            o.shape_key_add(name="0")
            for d, kp in keys[1]:
                kb = o.shape_key_add(name=str(d))
                for q, p in zip(kb.data, kp): q.co = p
                drive(kb, 'value', None, ctl, f'fold_{keys[0]}', f'max(0, 1 - abs(f - {d})/15)')
        G['W'][name] = o; return o
    for net, _, pts in front_paths(): curve("front " + net, net, rounded(pts), 'F')
    for s in 'LR':
        mir = (lambda q: [Vector((-p.x, p.y, p.z)) for p in q]) if s == 'R' else (lambda q: q)
        for lab, net, pts in arm_paths(s): curve(f"{s}: {lab} [{net}]", net, mir(rounded(pts)), s)
        for net in (HINGE_L if s == 'L' else HINGE_R):
            f = lambda d: mir(rounded(hinge_path(net, s, d), 1.2))
            curve(f"hinge {s} {net}", net, f(0), 'F', (s, [(d, f(d)) for d in range(15, int(FOLD_MAX) + 1, 15)]))
    return G

def key(o, prop, frames):
    for f, v in frames: o[prop] = float(v); o.keyframe_insert(f'["{prop}"]', frame=f)

def studio(sc, res=(1600, 1000), floor=None):
    w = bpy.data.worlds.new("studio"); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.80, .81, .83, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .75
    sc.world = w; sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 32
    sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y = res
    for n, rot, e, ang in (("key", (50, 0, 35), 2.6, 12), ("fill", (60, 0, -60), 1.3, 40), ("rim", (55, 0, 180), 2.2, 20), ("under", (160, 0, 0), .5, 60)):
        l = bpy.data.lights.new(n, 'SUN'); l.energy = e; l.angle = math.radians(ang); l.use_shadow = n == "key"
        o = bpy.data.objects.new(n, l); o.rotation_euler = [math.radians(a) for a in rot]; sc.collection.objects.link(o)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = 70; cam.data.clip_start = 5; cam.data.clip_end = 5000
    return cam

def aim(cam, d, at, dist):
    d = Vector(d).normalized(); cam.location = Vector(at) + d*dist; cam.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()

# ============================ print files ============================
def print_orient(P):
    """each part as it lies on the bed (z = 0)"""
    y_up = Matrix.Rotation(math.radians(90), 4, 'X'); o = {}
    m = {'front_face': y_up @ TILT.inverted(), 'front_body': y_up @ TILT.inverted(),
         'temple_L': Matrix.Rotation(math.pi, 4, 'X'), 'camera_cover': Matrix(),
         'temple_R': Matrix.Rotation(math.radians(-90), 4, 'Y'), 'plate_R': Matrix.Rotation(math.radians(90), 4, 'Y'),
         'plate_L': Matrix.Rotation(math.radians(-90), 4, 'Y'),
         'pod_cover_L': Matrix.Rotation(math.radians(90), 4, 'Y'), 'pod_cover_R': Matrix.Rotation(math.radians(-90), 4, 'Y')}
    for k, me in P.items():
        q = xf(me, m[k]); c = [v.co for v in q.vertices]
        lo = [min(v[i] for v in c) for i in range(3)]; hi = [max(v[i] for v in c) for i in range(3)]
        q.transform(Matrix.Translation((-(lo[0] + hi[0])/2, -(lo[1] + hi[1])/2, -lo[2]))); o[k] = q
    return o

def join_beside(a, b, gap=6):
    b = xf(b, Matrix.Translation((max(v.co.x for v in a.vertices) - min(v.co.x for v in b.vertices) + gap, 0, 0)))
    bm = bmesh.new(); bm.from_mesh(a); bm.from_mesh(b); me = bpy.data.meshes.new("t"); bm.to_mesh(me); bm.free(); return me

def test_pieces(P):
    big = 300
    fb = tidy(common(P['front_body'], box(-big, 0, AY_R - 9, AY_R + 6, -40, 40))); tr = tidy(common(P['temple_R'], box(-big, 0, 0, AY_R + 15, -40, 40)))
    hp = tidy(common(P['plate_R'], box(-big, 0, 88, 102, -40, 40))); ht = tidy(common(P['temple_R'], box(-big, 0, 86, 104, -40, 40)))
    def lay(me, m):
        q = xf(me, m); lo = [min(v.co[i] for v in q.vertices) for i in range(3)]; q.transform(Matrix.Translation([-c for c in lo])); return q
    ry = Matrix.Rotation(math.radians(-90), 4, 'Y')
    return {'test_hinge': join_beside(lay(fb, Matrix.Rotation(math.radians(90), 4, 'X')), lay(tr, ry)),
            'test_hook': join_beside(lay(hp, Matrix.Rotation(math.radians(90), 4, 'Y')), lay(ht, ry))}

BOLD = r'C:\Windows\Fonts\arialbd.ttf'
def label(t, x, y, z, size=3.9, h=.6):
    """raised text, overlapping the plate by 0.3"""
    c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.size = size; c.space_character = 1.15; c.align_x = 'CENTER'; c.extrude = (h + .3)/2; c.resolution_u = 3
    if os.path.exists(BOLD): c.font = bpy.data.fonts.load(BOLD, check_existing=True)       # thick strokes, so a 0.4 nozzle can print them
    o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.transform(bm, matrix=Matrix.Translation((x, y, z + (h - .3)/2)), verts=bm.verts)
    return from_bm(bm)

def fit_gauge(T=1.6, gap=5.0):
    """one window per bought part (the same size as its pocket) and one slot per thickness"""
    c2 = 2*CLR; W = 136.0
    rows = [[('BATTERY', BAT[0], BAT[1]), ('MT3608', BOOST[0], BOOST[1]), ('LUCKFOX', LUCK[0], LUCK[1])],
            [('CAMERA', CAM_W, CAM_H), ('XIAO', XIAO[0], XIAO[1]), ('SCREEN', SCR_W, SCR_H), ('SPEAKER', SPK[0], SPK[1]), ('AMP', AMP[0], AMP[1])],
            [('MACRO RING', RING_D, None), ('CAM HOLDER', CAM_BASE[0], CAM_BASE[1]), ('CAM LENS', CAM_D, None), ('MIC', MIC_D, None), ('SWITCH', SW[0], SW[1])]]
    slots = [('BAT', BAT[2]), ('3608', BOOST[2]), ('LUCK', LUCK[2]), ('XIAO', XIAO[2]), ('RING', RING_T), ('SPK', SPK[2]), ('SCR', SCR_T), ('AMP', AMP[2]), ('MIC', MIC_T)]
    holes, text = [], []; D = 11.0
    p = (W - sum(t + CLR for _, t in slots))/(len(slots) + 1); x = p
    for n, t in slots: holes.append(box(x, x + t + CLR, -1, D, -1, T + 1)); text.append((n, x + (t + CLR)/2, D + 1.6)); x += t + CLR + p
    y = D + 1.6 + gap + 1
    for row in rows[::-1]:
        hh = max((h or w) + c2 for _, w, h in row); p = (W - sum(w + c2 for _, w, _ in row))/(len(row) + 1); x = p
        for n, w, h in row:
            w += c2; h = (h or w - c2) + c2
            holes.append(cyl('Z', x + w/2, y + h/2, w/2, -1, T + 1, n=64) if n in ('MACRO RING', 'CAM LENS', 'MIC') else box(x, x + w, y, y + h, -1, T + 1))
            text.append((n, x + w/2, y + h + 1.4)); x += w + p
        y += hh + gap + 1.8
    return add(cut(box(0, W, 0, y - .6, 0, T), *holes), *[label(n, u, v, T) for n, u, v in text])

def dump(P, E, out):
    """placed meshes plus weights and centres, for the STEP file, the diagrams and the report"""
    os.makedirs(out, exist_ok=True); J = dict(parts=[], params={k: v for k, v in globals().items() if k.isupper() and isinstance(v, (int, float, tuple, str)) or k == 'WEIGHT'})
    def centre(ms):
        V = 0; S = Vector()
        for me in ms:
            me.calc_loop_triangles()
            for q in me.loop_triangles:
                a, b, c = (me.vertices[i].co for i in q.vertices); v = a.dot(b.cross(c))/6; V += v; S += v*(a + b + c)/4
        return list(S/V)
    def one(name, kind, g, meshes, mass):
        i = len(J['parts']); files = []
        for k, (me, col) in enumerate(meshes): f = f"{i:02d}_{k}.stl"; write_stl(os.path.join(out, f), me); files.append((f, col))
        J['parts'].append(dict(name=name, kind=kind, group=g, mass=mass, com=centre([m for m, _ in meshes]), files=files))
    for k, me in P.items(): one(k, 'print', 'F' if k.startswith('front') else 'R' if k.endswith('_R') else 'L', [(me, 'shell')], volume(me)*PETG)
    for n, kind, g, ms in E: one(n, kind, g, ms, WEIGHT.get(kind, 0))
    J['wires'] = [(l, n, s, [list(Vector(p) if s != 'R' else Vector((-p[0], p[1], p[2]))) for p in pts]) for s, src in (('F', front_paths()), ('L', [(a, b, c) for a, b, c in arm_paths('L')]), ('R', [(a, b, c) for a, b, c in arm_paths('R')]))
                  for l, n, pts in ([(a, a.split()[0], c) for a, _, c in src] if s == 'F' else src)]
    J['lens'] = [list(p) for p in lens_outline(-.1)]; J['hinge'] = dict(L=[AX, AY_L], R=[-AX, AY_R])
    with open(os.path.join(out, 'parts.json'), 'w') as f: json.dump(J, f)

def write_stl(path, me):
    import struct
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces)
    with open(path, 'wb') as f:
        f.write(b'EDITH glasses, millimetres'.ljust(80, b' ')); f.write(struct.pack('<I', len(bm.faces)))
        for t in bm.faces: f.write(struct.pack('<12fH', *t.normal, *[c for v in t.verts for c in v.co], 0))
    bm.free()

# ============================ still renders ============================
def stills(sc, G, P, cam, out, names=None):
    os.makedirs(out, exist_ok=True); ctl = G['ctl']; pr, el, wi = G['P'], G['E'], G['W']
    if ctl.animation_data: ctl.animation_data.action = None
    everything = list(pr.values()) + list(el.values()) + list(wi.values())
    home = {o: o.location.copy() for o in everything}
    def shot(name, d, at, dist, fl=0, fr=0, see=0, hide=(), move=None, lens=70):
        if names and name not in names: return
        for o in everything:
            o.location = home[o]; o.hide_render = any(o.name.startswith(h) for h in hide)
        for n, v in (move or {}).items():
            for o in everything:
                if o.name.startswith(n): o.location = home[o] + Vector(v)
        ctl['fold_L'], ctl['fold_R'], ctl['see_through'] = float(fl), float(fr), float(see); ctl.update_tag(); sc.frame_set(sc.frame_current); bpy.context.view_layer.update()
        for m in bpy.data.materials:
            if m.name.startswith('Shell'): m.surface_render_method = 'BLENDED' if see else 'DITHERED'
        cam.data.lens = lens; aim(cam, d, at, dist); sc.render.filepath = os.path.join(out, name + ".png"); bpy.ops.render.render(write_still=True, scene=sc.name)
    shot("01_front", (0, -1, .03), (14, 0, -4), 450)
    shot("02_perspective", (.62, -1, .42), (8, 70, -6), 520)
    shot("03_top", (0, .001, 1), (12, 96, 0), 680)
    shot("04_side_left", (1, .001, .02), (0, 94, -14), 520)
    shot("05_side_right", (-1, .001, .02), (0, 94, -14), 520)
    shot("06_back", (-.35, 1, .35), (10, 66, -16), 690)
    shot("07_folded", (.35, -1, .75), (10, 34, 0), 420, FOLD_MAX, FOLD_MAX)
    shot("08_folded_back", (.2, 1, .8), (10, 34, 0), 430, FOLD_MAX, FOLD_MAX)
    shot("09_see_through", (.62, -1, .42), (8, 70, -6), 520, see=1)
    shot("10_see_through_top", (0, .001, 1), (12, 96, 0), 680, see=1)
    exp = {'front_face': (0, -45, 0), 'Optician': (0, -24, 0), 'plate_L': (-62, 0, 0), 'plate_R': (62, 0, 0), 'camera_cover': (0, 0, -34), 'pod_cover_L': (22, 0, 0), 'pod_cover_R': (-22, 0, 0), 'Battery L': (-30, 0, 0), 'Battery R': (30, 0, 0),
           'Speaker L': (-46, 0, 0), 'Speaker R': (46, 0, 0), 'Luckfox': (-22, 0, 0), 'MT3608': (-22, 0, 0), 'Amp L': (-22, 0, 0), 'Amp R': (22, 0, 0), 'XIAO': (22, 0, 0), '2.4': (12, 0, 0),
           'Mic 1': (-30, 0, 14), 'Mic 2': (30, 0, 14), 'Mic mute': (-30, 0, 26), 'Camera power': (-30, 0, 26), 'Main power': (30, 0, 26), 'SC3336': (0, 0, -20), 'Camera ribbon': (-8, 0, -20),
           'Macro': (0, -24, 0), 'HUD screen': (0, -34, 0), 'Cover glass': (0, 0, -26), 'temple_L': (40, 14, 0), 'temple_R': (-40, 14, 0)}
    shot("11_exploded", (.5, -1, .75), (0, 60, 0), 684, hide=('front ', 'L:', 'R:', 'hinge'), move=exp)
    shot("12_cutaway_left_temple", (-1, -.25, .42), (84, 104, -10), 430, hide=('plate_', 'pod_', 'temple_R', 'R:', 'Battery R', 'Amp R', 'XIAO', 'Speaker R', 'Mic 2', 'Main', '2.4', 'front_', 'Optician', 'HUD', 'Macro', 'Cover', 'front'))
    shot("13_cutaway_left_boards", (-1, -.25, .42), (84, 104, -10), 430, hide=('plate_', 'pod_', 'temple_R', 'R:', 'Battery', 'Amp R', 'XIAO', 'Speaker', 'Mic 2', 'Main', '2.4', 'front_', 'Optician', 'HUD', 'Macro', 'Cover', 'front'))
    shot("14_cutaway_right_temple", (1, -.25, .42), (-80, 108, -10), 400, hide=('plate_', 'pod_', 'temple_L', 'L:', 'Battery L', 'Amp L', 'Luck', 'MT', 'SC3', 'Camera r', 'camera', 'Speaker L', 'Mic 1', 'Mic mute', 'Camera p', 'front_', 'Optician', 'HUD', 'Macro', 'Cover', 'front'))
    shot("15_cutaway_right_boards", (1, -.25, .42), (-80, 108, -10), 400, hide=('plate_', 'pod_', 'temple_L', 'L:', 'Battery', 'Amp L', 'Luck', 'MT', 'SC3', 'Camera r', 'camera', 'Speaker', 'Mic 1', 'Mic mute', 'Camera p', 'front_', 'Optician', 'HUD', 'Macro', 'Cover', 'front'))
    shot("16_cutaway_front", (.1, -1, .30), (0, 10, 3), 385, hide=('front_face', 'Optician', 'temple', 'plate', 'pod', 'camera', 'L:', 'R:', 'Battery', 'Amp', 'Luck', 'MT', 'SC3', 'Camera r', 'Speaker', 'Mic', 'Main', '2.4', 'XIAO'))
    shot("17_cutaway_front_detail", (.25, -1, .55), (62, 12, 4), 152, hide=('front_face', 'Optician', 'temple', 'plate', 'pod', 'camera', 'L:', 'R:', 'Battery', 'Amp', 'Luck', 'MT', 'SC3', 'Camera r', 'Speaker', 'Mic', 'Main', '2.4', 'XIAO'))
    shot("18_hinge_wires_open", (-.75, .75, .45), (-73, 52, 0), 129, see=1, hide=('plate_', 'pod_',))
    shot("19_hinge_wires_folded", (-.2, 1, .6), (-73, 56, 0), 144, FOLD_MAX, FOLD_MAX, 1, hide=('plate_', 'pod_',))
    for o in everything: o.location = home[o]; o.hide_render = False
    ctl['fold_L'] = ctl['fold_R'] = ctl['see_through'] = 0.0; ctl.update_tag()

if __name__ == "__main__":
    t0 = time.time(); say = lambda *a: print(*a, f"[{time.time() - t0:.1f}s]", flush=True)
    clear_scene()
    P = build_prints(); E = electronics(); say("built")
    if 'nocheck' not in ARGS:
        R = run_checks(P, E); R['wires'] = check_wires(P, E); R['exposed'] = exposure(P, E); say("checked"); print('EXPOSED', R['exposed'])
        bad = {k: R[k] for k in ('part_vs_print_open', 'part_vs_part', 'print_vs_print_open', 'fold', 'camera_cone', 'hud_blocked') if R[k]}
        bad.update({k: c for k, c in R['mesh'].items() if c['nonmanifold'] or c['flipped'] or c['self_intersections'] or c['thin'] or c['islands'] != 1})
        if R['wires']['static'] or R['wires']['hinge']: bad['wires'] = (R['wires']['static'][:4], R['wires']['hinge'][:4])
        R['PASS'] = not bad
        with open(os.path.join(ROOT, 'blender', 'checks.json'), 'w') as f: json.dump(R, f, indent=1)
        print("CHECKS", "ALL PASS" if not bad else "FAIL", str(bad)[:1500]); print("WEIGHT", R['weight'], "OVERALL", R['overall'], "HINGE WIRE GAP", R['wires']['hinge_min_gap'])
    if 'stl' in ARGS:
        os.makedirs(os.path.join(ROOT, 'print'), exist_ok=True)
        for k, me in {**print_orient(P), **test_pieces(P), 'fit_gauge': fit_gauge()}.items():
            c = mesh_check(me); assert not c['nonmanifold'] and not c['flipped'], k
            write_stl(os.path.join(ROOT, 'print', k + '.stl'), me)
            print("STL", k, [round(max(v.co[i] for v in me.vertices) - min(v.co[i] for v in me.vertices), 1) for i in range(3)])
    for a in ARGS:
        if a.startswith('dump='): dump(P, E, a[5:])
    if 'checkonly' in ARGS: raise SystemExit
    sc = bpy.context.scene; G = populate(sc, P, E); cam = studio(sc)
    cone = bpy.data.objects.new("Camera view 98.3 deg (check)", camera_cone(90)); sc.collection.objects.link(cone); cone.hide_render = True; cone.display_type = 'WIRE'; cone.hide_set(True)
    if 'render' in ARGS:
        w = [a[5:].split(',') for a in ARGS if a.startswith('only=')]
        stills(sc, G, P, cam, os.path.join(ROOT, 'blender', 'renders'), w[0] if w else None); say("rendered")
    # open -> folded -> open: left arm first, then the right one on top; reverse to open
    key(G['ctl'], 'fold_L', [(1, 0), (15, 0), (60, FOLD_MAX), (170, FOLD_MAX), (215, 0)]); key(G['ctl'], 'fold_R', [(1, 0), (60, 0), (105, FOLD_MAX), (125, FOLD_MAX), (170, 0)])
    sc.frame_start, sc.frame_end = 1, 230; sc.render.fps = 30; sc.frame_set(1)
    aim(cam, (.62, -1, .42), (8, 62, -4), 620); cam.data.lens = 70
    if 'nosave' not in ARGS:
        if 'noassembly' not in ARGS:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import edith_assembly; edith_assembly.build(P, E, sys.modules[__name__])
            bpy.context.window.scene = sc
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'blender', 'EDITH_final.blend'), compress=True); say("saved")
