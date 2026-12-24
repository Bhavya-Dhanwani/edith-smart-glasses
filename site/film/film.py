"""Renders the site films from the real glasses model (picture only; cut.py adds text and sound).
  blender -b blender/EDITH_final.blend -P site/film/film.py -- <wide|tall|build|stills> <first frame> <last frame> <step> [scale %]
Frames go to site/film/_frames/<cut>/. Existing frames are skipped, so a stopped render can be continued.
Units are mm. The wearer looks towards -Y; +X is the wearer's left.
"""
import bpy, math, os, random, sys, time
from mathutils import Vector

FPS = 24
SHOTS = {'wake': 3.2, 'camera': 2.6, 'pov': 5.0, 'arm': 2.6, 'hero': 4.2}   # keep in step with cut.py
BUILD = 33.0
SIZE = {'wide': (1280, 720), 'tall': (576, 1024), 'build': (1280, 800), 'stills': (1600, 1200)}

cut, first, last, step = sys.argv[sys.argv.index('--') + 1:][:4]
scale = int(sys.argv[-1]) if len(sys.argv) - sys.argv.index('--') > 5 else 100
TALL = cut == 'tall'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_frames', cut)
os.makedirs(OUT, exist_ok=True)

sc = bpy.data.scenes['Glasses']; bpy.context.window.scene = sc
parts = {o.name: o for o in bpy.data.collections['Printed parts'].objects}
elec = {o.name: o for o in bpy.data.collections['Electronics'].objects}
wires = list(bpy.data.collections['Wires'].objects)
home = {o.name: o.location.copy() for o in [*parts.values(), *elec.values()]}
for o in list(sc.objects):
    if o.type == 'LIGHT': bpy.data.objects.remove(o)

clamp = lambda v: max(0., min(1., v))
def ease(a, b, t): t = clamp((t - a)/(b - a)); return t*t*t*(t*(6*t - 15) + 10)
def out(a, b, t): return 1 - (1 - clamp((t - a)/(b - a)))**4
def mix(a, b, k): return Vector(a).lerp(Vector(b), k)

# ---------------------------------------------------------------- materials
def principled(name, col, rough, metal=0., coat=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat
    return m

def printed_shell():
    m = principled('film shell', (.013, .013, .0145), .4); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    co = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 2.5; n.inputs['Detail'].default_value = 3
    bev = nt.nodes.new('ShaderNodeBevel'); bev.samples = 4; bev.inputs['Radius'].default_value = .7
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .12; bump.inputs['Distance'].default_value = .12
    for a, z in ((co.outputs['Object'], n.inputs['Vector']), (n.outputs[0], bump.inputs['Height']), (bev.outputs[0], bump.inputs['Normal']), (bump.outputs[0], b.inputs['Normal'])): nt.links.new(a, z)
    return m

def thin_glass(name, tint, base=.03):
    """Clear from the front, mirror-like at an angle. No refraction, so it stays noise-free."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o, mx, tr, gl = (nt.nodes.new('ShaderNode' + k) for k in ('OutputMaterial', 'MixShader', 'BsdfTransparent', 'BsdfGlossy'))
    fr = nt.nodes.new('ShaderNodeLayerWeight'); fr.inputs['Blend'].default_value = .12
    ad = nt.nodes.new('ShaderNodeMath'); ad.inputs[1].default_value = base; ad.use_clamp = True
    gl.inputs['Roughness'].default_value = .03; gl.inputs['Color'].default_value = (*tint, 1)
    for a, z in ((fr.outputs['Fresnel'], ad.inputs[0]), (ad.outputs[0], mx.inputs[0]), (tr.outputs[0], mx.inputs[1]), (gl.outputs[0], mx.inputs[2]), (mx.outputs[0], o.inputs[0])): nt.links.new(a, z)
    return m

def glow(name, col, power):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = power
    nt.links.new(e.outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs[0]); return m

SHELL = printed_shell()
CHIP, PAD = principled('chip', (.012, .012, .014), .35), principled('pad', (.75, .72, .68), .25, 1.)
MAT = dict(
    battery=principled('foil', (.62, .63, .66), .32, 1.), boost=principled('pcb blue', (.004, .02, .09), .35, coat=.5),
    speaker=principled('speaker', (.03, .03, .032), .45), mic=principled('pcb mic', (.05, .008, .06), .35, coat=.5),
    metal=principled('steel', (.7, .7, .72), .25, 1.), amp=principled('pcb amp', (.05, .006, .07), .35, coat=.5),
    switch=principled('lever', (.05, .05, .052), .4), xiao=principled('pcb black', (.008, .009, .012), .3, coat=.6),
    antenna=principled('flex', (.35, .17, .03), .35, .4), luckfox=principled('pcb green', (.003, .045, .02), .35, coat=.5),
    lcd=principled('lcd', (.004, .004, .006), .08), ffc=principled('ribbon', (.55, .5, .42), .4), camera=principled('pcb cam', (.003, .03, .06), .35, coat=.5),
    macro=principled('anodised', (.045, .045, .05), .28, 1.), glass=thin_glass('glass', (.75, .82, 1.), .05), screen=principled('pcb screen', (.004, .018, .07), .35, coat=.5),
    mirror=thin_glass('mirror', (.8, .9, 1.), .16), optic=thin_glass('optic', (.86, .92, 1.), .015))
for o in parts.values():
    for i in range(len(o.data.materials)): o.data.materials[i] = SHELL
    o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(28))
boards = {}
for o in elec.values():
    for i, m in enumerate(o.data.materials):
        k = m.name.split('.')[0].replace(' *', '')
        if k in ('xiao', 'luckfox', 'amp', 'boost', 'screen') and not o.name.startswith(('Battery', 'MT3608')) or (k == 'boost' and o.name.startswith('MT')): boards[o.name] = i
        o.data.materials[i] = MAT[k]
    if len(o.data.vertices) > 60: o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(35))

def dress_boards():
    """The model's circuit boards are plain blocks. Small chips and solder pads make them read as boards."""
    rnd = random.Random(4)
    for name, slot in boards.items():
        o = elec[name]; vs = [o.data.vertices[v].co for p in o.data.polygons if p.material_index == slot for v in p.vertices]
        lo = [min(v[i] for v in vs) for i in range(3)]; hi = [max(v[i] for v in vs) for i in range(3)]
        ax = min(range(3), key=lambda i: hi[i] - lo[i]); u, w = [i for i in range(3) if i != ax]
        V, F, M = [], [], []
        def block(cu, cw, su, sw, h, mat):
            for side in (0, 1):
                a, b = (lo[ax] - h, lo[ax]) if side == 0 else (hi[ax], hi[ax] + h); n = len(V)
                for x in (a, b):
                    for du, dw in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                        p = [0, 0, 0]; p[ax] = x; p[u] = cu + du*su/2; p[w] = cw + dw*sw/2; V.append(p)
                F.extend([[n + k for k in f] for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]); M.extend([mat]*6)
        U, W = hi[u] - lo[u], hi[w] - lo[w]
        n = int(U/2.54)
        for i in range(n):
            for e in (lo[w] + .9, hi[w] - .9): block(lo[u] + (i + .5)*U/n, e, 1.3, 1.1, .06, 1)
        block(lo[u] + U*.42, lo[w] + W*.5, min(6, U*.3), min(6, W*.42), .9, 0)
        for _ in range(26): block(lo[u] + rnd.uniform(.1, .9)*U, lo[w] + rnd.uniform(.17, .83)*W, *rnd.choice(((1.6, .8), (.8, 1.6), (1.1, .6), (2.4, 1.8))), rnd.uniform(.3, .6), rnd.choice((0, 0, 1)))
        me = bpy.data.meshes.new(name + ' parts'); me.from_pydata(V, [], F); me.materials.append(CHIP); me.materials.append(PAD)
        for p, m in zip(me.polygons, M): p.material_index = m
        c = bpy.data.objects.new(name + ' parts', me); sc.collection.objects.link(c); c.parent = o
dress_boards()

# ---------------------------------------------------------------- stage
world = bpy.data.worlds.new('film'); world.use_nodes = True; sc.world = world; BG = world.node_tree.nodes['Background']
def backdrop(col, power=1.): BG.inputs[0].default_value = (*col, 1); BG.inputs[1].default_value = power
SETS = {}
def member(o, shot): SETS.setdefault(shot, []).append(o); return o
def new(name, data, shot): o = bpy.data.objects.new(name, data); sc.collection.objects.link(o); return member(o, shot)
def point(o, at): o.rotation_euler = (o.location - Vector(at)).to_track_quat('Z', 'Y').to_euler()
def softbox(shot, p, at, sx, sy, power, col=(1, 1, 1)):
    l = bpy.data.lights.new('softbox', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy, l.color = sx, sy, power, col
    o = new('softbox', l, shot); o.location = p; point(o, at); return o
WARM, COOL = (1, .87, .74), (.76, .87, 1)

cam = sc.camera; cam.data.clip_start = .5; cam.data.clip_end = 40000; cam.data.dof.use_dof = True; cam.data.sensor_fit = 'AUTO'
def shoot(p, at, lens, focus=None, aperture=3., roll=0.):
    """aperture is the real width of the opening in mm: bigger means a shallower focus."""
    cam.location = p; point(cam, at); cam.rotation_euler.rotate_axis('Z', roll); cam.data.lens = lens
    f = Vector(focus if focus is not None else at); d = cam.matrix_basis.to_3x3() @ Vector((0, 0, -1))
    cam.data.dof.focus_distance = max(5, (f - Vector(p)).dot(d)); cam.data.dof.aperture_fstop = lens/1000/aperture

# wake: one long strip light travels over the frame
wk = softbox('wake', (-300, 40, 240), (0, 10, 0), 70, 420, 1.5e6)
softbox('wake', (330, 260, 150), (40, 40, 0), 60, 420, 1.3e6, WARM); softbox('wake', (-420, 160, 40), (-60, 40, 0), 60, 400, 5e5, COOL)
wf = softbox('wake', (-260, -420, 120), (0, 0, 0), 260, 200, 3.5e5, COOL)
def wake(t):
    k = t/SHOTS['wake']; wk.location = mix((-330, 30, 250), (300, 30, 230), ease(-.1, 1.05, k)); point(wk, (0, 15, 0))
    wf.data.energy = 1.7e6*ease(.2, 1, k)
    p = mix((165, -350, 40), (105, -385, 66), ease(-.3, 1.3, k)); at = (14, 25, -4)
    if TALL: p, at = p*1.95 + Vector((0, 0, 10)), (12, 25, -30)
    shoot(p, at, 68, (45, 0, 0), 5)

# camera: macro of the camera's front element
fv = [v.co for v in elec['SC3336 camera'].data.vertices if v.co.y < 11.0]
CAM = Vector([(min(p[j] for p in fv) + max(p[j] for p in fv))/2 for j in range(3)])
def lens_stack():
    """Curved front glass over black rings: what you see when you look into a small camera."""
    def ring(r0, r1, y0, y1, m, n=96):
        V = [(CAM.x + r*math.cos(a), y, CAM.z + r*math.sin(a)) for r, y in ((r0, y0), (r1, y1)) for a in (2*math.pi*i/n for i in range(n))]
        me = bpy.data.meshes.new('ring'); me.from_pydata(V, [], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]); me.materials.append(m); me.shade_smooth()
        o = bpy.data.objects.new('ring', me); sc.collection.objects.link(o); o.parent = elec['SC3336 camera']
    y = CAM.y - .35; blk, hole = principled('barrel', (.01, .01, .011), .3), glow('iris', (0, 0, 0), 0)
    for i in range(4): ring(5.6 - i*.95, 5.05 - i*.95, y + .05 + i*.02, y + .06 + i*.02, blk if i % 2 else MAT['macro'])
    ring(2.0, 0, y + .02, y + .02, hole); ring(4.65, 2., y + .1, y + .1, blk)
    coat = thin_glass('coating', (.42, .4, 1.), .13)
    prof = [(4.9*math.sin(a), y - 1.1*math.cos(a)) for a in (math.pi/2*i/14 for i in range(15))]
    for (r0, a), (r1, b) in zip(prof, prof[1:]): ring(r0, r1, a, b, coat)
lens_stack()
cs = softbox('camera', (60, -160, 120), CAM, 90, 60, 1.6e5); softbox('camera', (210, 20, 40), CAM, 30, 200, 5e5, WARM); softbox('camera', (-120, -190, 70), CAM, 120, 120, 4.5e5, COOL)
softbox('camera', (95, 40, 190), CAM, 160, 30, 3e5); cr = softbox('camera', (160, -190, -60), CAM, 25, 120, 9e4, COOL)
def camera(t):
    k = t/SHOTS['camera']; cs.location = mix((10, -170, 120), (120, -170, 120), k); point(cs, CAM); cr.location = mix((190, -190, -80), (120, -200, -30), k); point(cr, CAM)
    p = CAM + mix((34, -92, 16), (20, -78, 9), ease(-.4, 1.4, k)); at = CAM + Vector((-13 if not TALL else -1, 0, 0 if not TALL else -4))
    if TALL: p += Vector((8, -60, 0))
    shoot(p, at, 70, CAM + Vector((0, mix((0, -40, 0), (0, -1, 0), ease(0, .45, k)).y, 0)), 5)

# pov: the wearer's own eye, looking through the left lens at the Moon
EYE = Vector((32.5, 33, 0)); sky = new('sky', None, 'pov'); sky.location = EYE
def moon():
    m = bpy.data.materials.new('moon'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 1; b.inputs['Specular IOR Level'].default_value = 0
    co = nt.nodes.new('ShaderNodeTexCoord'); L = nt.links.new
    def tex(kind, **k):
        n = nt.nodes.new('ShaderNodeTex' + kind); L(co.outputs['Object'], n.inputs['Vector'])
        for a, v in k.items(): n.inputs[a].default_value = v
        return n
    sea = tex('Noise', Scale=1.55, Detail=7, Roughness=.56, Distortion=.35); ramp = nt.nodes.new('ShaderNodeValToRGB'); L(sea.outputs[0], ramp.inputs[0])
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = .42, (.13, .128, .125, 1); ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = .6, (.52, .505, .48, 1)
    fine = tex('Noise', Scale=9, Detail=10, Roughness=.7); mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'OVERLAY'; mul.inputs[0].default_value = .55
    L(ramp.outputs[0], mul.inputs[6]); L(fine.outputs[0], mul.inputs[7]); L(mul.outputs[2], b.inputs['Base Color'])
    prev = None
    for s, h in ((5, .05), (12, .028), (28, .014)):
        v = tex('Voronoi', Scale=s); r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'B_SPLINE'
        e = r.color_ramp.elements; e[0].position, e[0].color = .0, (.35, .35, .35, 1); e[1].position, e[1].color = .5, (.6, .6, .6, 1); q = e.new(.3); q.color = (1, 1, 1, 1); q = e.new(.18); q.color = (.35, .35, .35, 1)
        L(v.outputs['Distance'], r.inputs[0]); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = h*1000; bp.inputs['Strength'].default_value = .5
        L(r.outputs[0], bp.inputs['Height'])
        if prev: L(prev.outputs[0], bp.inputs['Normal'])
        prev = bp
    L(prev.outputs[0], b.inputs['Normal'])
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=1); o = bpy.context.object; o.data.shade_smooth(); o.data.materials.append(m); member(o, 'pov')
    o.parent = sky; o.scale = (1900 if not TALL else 1500,)*3; o.location = (2700, -12000, 1150) if not TALL else (-100, -12000, -500); o.rotation_euler = (.3, .5, 1.1)
moon()
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 7; sun.angle = .01; so = new('sun', sun, 'pov'); so.rotation_euler = Vector((.75, .62, .3)).to_track_quat('Z', 'Y').to_euler()
def city():
    """Out-of-focus street lights far below, as soft discs."""
    rnd = random.Random(11); cols = ((1, .46, .16), (1, .6, .28), (1, .74, .48), (.55, .72, 1), (1, .3, .12))
    ms = [glow(f'bokeh {i}', c, .26) for i, c in enumerate(cols)]
    for m in ms: m.cycles.emission_sampling = 'NONE'      # they are only looked at; as real lamps they cost minutes a frame
    for m in ms:
        nt = m.node_tree; e = next(n for n in nt.nodes if n.type == 'EMISSION'); o = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); a = nt.nodes.new('ShaderNodeAddShader')
        nt.links.new(e.outputs[0], a.inputs[0]); nt.links.new(nt.nodes.new('ShaderNodeBsdfTransparent').outputs[0], a.inputs[1]); nt.links.new(a.outputs[0], o.inputs[0])
    for i in range(420):
        a = rnd.uniform(-.85, .85); d = 9000 + i*8; q = rnd.random()**2.2; el = -.2 - .5*q; r = rnd.uniform(40, 90)*(1 + 5*q)
        me = bpy.data.meshes.new('light'); me.from_pydata([(r*math.cos(q*math.pi/16), 0, r*math.sin(q*math.pi/16)) for q in range(32)], [], [list(range(32))]); me.materials.append(rnd.choices(ms, (5, 6, 4, 1.4, .8))[0])
        o = new('light', me, 'pov'); o.parent = sky; o.location = (d*math.sin(a), -d*math.cos(a), d*el); o.rotation_euler.z = a
city()
softbox('pov', (32, 130, 160), (32, 0, 5), 160, 60, 1.5e5, COOL)
def pov_layers():
    """The eye never moves inside the glasses, so this shot is two stills: the glasses, and a larger sky that cut.py slides behind them."""
    for name in ('front', 'sky'):
        path = os.path.join(OUT, f'pov_{name}.png')
        if os.path.exists(path): continue
        stage('pov'); behind = name == 'sky'; k = 1.4 if behind else 1
        for o in SETS['pov']: o.hide_render = o.type == 'MESH' and not behind
        for o in [*parts.values(), *elec.values(), *extras]: o.hide_render = behind
        shoot(EYE, EYE + Vector((0, -100, 0)), (21 if not TALL else 24)/k, EYE + Vector((0, -9000, 0)), .01 if behind else 3.2)
        r.resolution_x, r.resolution_y = [round(v*k) for v in SIZE[cut]]; r.film_transparent = not behind; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB' if behind else 'RGBA'; c.samples = 96
        r.filepath = path; t0 = time.time(); bpy.ops.render.render(write_still=True); print(f'LAYER {name} {time.time() - t0:.1f}s', flush=True)
    r.resolution_x, r.resolution_y = SIZE[cut]; r.film_transparent = False; r.image_settings.color_mode = 'RGB'; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 96; c.samples = 14
    for o in [*parts.values(), *elec.values(), *extras]: o.hide_render = False

# arm: along the inside of the right arm to the speaker holes beside the ear
softbox('arm', (60, 170, 210), (-70, 110, 0), 70, 300, 1.7e6); softbox('arm', (-260, 260, 60), (-75, 120, 0), 60, 300, 1.5e6, WARM); al = softbox('arm', (60, 20, 30), (-70, 110, 0), 60, 200, 6e5, COOL)
def arm(t):
    k = t/SHOTS['arm']; al.location = mix((70, 0, 40), (70, 220, 40), k); point(al, (-70, 115, 0))
    p, at = mix((62, 250, 58), (50, 205, 40), ease(-.4, 1.4, k)), mix((-70, 95, -8), (-70, 108, -8), k)
    if TALL: p = Vector(at) + (p - Vector(at))*1.5
    shoot(p, at, 62, (-70, 118, 0), 6)

# hero: pale studio
def studio():
    pf = [(-1500, 0), (500, 0)] + [(500 + 700*math.sin(a), 700 - 700*math.cos(a)) for a in (math.pi/2*i/16 for i in range(1, 17))] + [(1200, 4000)]
    V = [(x, y, z - 43.3) for x in (-5000, 5000) for y, z in pf]; n = len(pf)
    me = bpy.data.meshes.new('paper'); me.from_pydata(V, [], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]); me.shade_smooth(); me.materials.append(principled('paper', (.86, .86, .85), .9)); new('paper', me, 'hero')
studio()
softbox('hero', (-280, -120, 620), (0, 60, 0), 420, 420, 5.2e6); softbox('hero', (460, -160, 240), (0, 50, 0), 160, 360, 1.3e6, WARM)
turn = bpy.data.objects.new('turn', None); sc.collection.objects.link(turn); turn.location = (0, 80, 0)
roots = [o for o in [*parts.values(), *elec.values()] if not o.parent] + [o for o in bpy.data.collections['Rig'].objects if o.name.startswith('Hinge')]
bpy.context.view_layer.update()
for o in roots: mw = o.matrix_world.copy(); o.parent = turn; o.matrix_parent_inverse = turn.matrix_world.inverted()
def hero(t):
    k = t/SHOTS['hero']; turn.rotation_euler.z = math.radians(-46 + 24*out(0, .95, k))
    if TALL: shoot((0, -900, 330), (0, 60, -75), 75, (0, 0, 0), 4)
    else: shoot(mix((0, -590, 215), (0, -560, 200), k), (-44, 60, -14), 62, (0, 0, 0), 4)

# build: the glasses go together in the order of assembly/ASSEMBLY.md, one part at a time, each along the direction it really slides in
STAGE = {'R': Vector((-160, 60, 0)), 'L': Vector((160, 60, 0))}      # where each arm is built, away from the front
hinge = {s: bpy.data.objects['Hinge ' + s] for s in 'RL'}; hinge_home = {s: h.location.copy() for s, h in hinge.items()}
def group(name): return [w for w in wires if w.name.startswith(name)]
late = [w for w in wires if 'Battery' in w.name or 'Speaker' in w.name]      # these run to the inner plates
F_, D_, U_ = (0, -65, 0), (0, 0, 210), (0, 0, -210)
MOVES = {}      # name: start, seconds, last push into place, way in
def put(t, names, push, way, d=1.15, gap=.14):
    for i, n in enumerate(names): MOVES[n] = (t + i*gap, d, Vector(push), Vector(way))
put(.6, ['Optician lens R', 'Optician lens L'], F_, D_); put(1.7, ['Macro lens R', 'Macro lens L'], F_, D_); put(2.8, ['Cover glass R', 'Cover glass L'], (0, 0, -45), U_); put(3.9, ['HUD screen R', 'HUD screen L'], F_, D_)
put(6.0, ['front_face'], (0, -70, 0), (0, 0, 230), 1.5)
for i, n in enumerate(('2.4 GHz antenna', 'Amp R', 'XIAO ESP32-S3', 'Main power switch', 'Mic 2')): put(9.0 + i*.75, [n], (45, 0, 0), (0, 0, 170))
for i, n in enumerate(('Mic 1', 'SC3336 camera', 'Camera ribbon (FFC)', 'camera_cover')): put(15.7 + i*.8, [n], (0, 0, -50), (0, 0, -190))
for i, n in enumerate(('Luckfox Pico Mini A', 'MT3608 boost', 'Amp L', 'Mic mute switch', 'Camera power switch')): put(19.1 + i*.65, [n], (-45, 0, 0), (0, 0, 170))
SWITCHES = ('Main power switch', 'Mic mute switch', 'Camera power switch')      # their levers go up through a slot, so they come in low
for s, sg in (('R', -1), ('L', 1)):
    put(27.0, ['Speaker ' + s], (sg*22, 0, 0), (0, 0, 190)); put(27.7, ['Battery ' + s], (sg*22, 0, 0), (0, 0, 190)); put(28.5, ['pod_cover_' + s], (sg*22, 0, 0), (0, 0, 190))
GROW = {}
for names, t, d in ((group('front '), 5.0, 1.1), (group('R:'), 12.9, 1.3), (group('L:'), 22.5, 1.2), (group('hinge'), 25.3, .4)):
    for i, w in enumerate(names): GROW[w.name] = (t + .5*i/len(names), d) if w not in late else (30.2, .2)
LOOK = [      # time, target, turn around it (0 is the front, 90 the wearer's left), height angle, distance
    (0, (0, 14, 0), 16, 20, 372), (4.6, (0, 14, 0), 30, 24, 345), (7.2, (0, 12, 0), 8, 22, 362),
    (8.8, (-236, 150, 2), 74, 24, 205), (14.0, (-236, 150, 2), 96, 27, 192),
    (15.8, (245, 118, -6), -38, -10, 250), (18.6, (245, 126, -5), -52, -4, 250), (19.6, (240, 138, 2), -74, 24, 238), (23.4, (240, 138, 2), -88, 27, 228),
    (25.0, (0, 84, 0), -150, 36, 610), (26.6, (0, 114, -6), -166, 46, 530), (29.6, (0, 114, -6), -178, 46, 515), (31.8, (6, 62, -10), -331, 17, 470), (33.0, (6, 62, -10), -335, 17, 455)]
AWAY = {'front': (9.2, 23.7), 'R': (15.4, 23.9)}      # finished pieces leave the set while another is being built, or they block the camera
front = {n for n in [*parts, *elec, *(w.name for w in wires)] if n.startswith(('front', 'Optician', 'Macro', 'Cover', 'HUD'))}
def away(t, s): return s in AWAY and AWAY[s][0] < t < AWAY[s][1]
key = softbox('build', (0, 0, 1), (0, 0, 0), 260, 260, 1); fill = softbox('build', (0, 0, 1), (0, 0, 0), 420, 200, 1, COOL); rim = softbox('build', (0, 0, 1), (0, 0, 0), 60, 420, 1, WARM)
for o in (key, fill, rim): o.visible_camera = False
def around(at, turn_, up, d): a, e = math.radians(turn_), math.radians(up); return Vector(at) + d*Vector((math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e)))
def build(t):
    for n, (t0, d, push, way) in MOVES.items():
        o = parts.get(n) or elec[n]; o.hide_render = t < t0
        for c_ in o.children: c_.hide_render = t < t0
        low = Vector((0, 0, -3*(1 - ease(t0 + .8*d, t0 + d, t)))) if n in SWITCHES else Vector()
        o.location = home[n] + push*(1 - ease(t0 + .42*d, t0 + d, t)) + way*(1 - ease(t0 - .1*d, t0 + .62*d, t)) + low
    for w in wires:
        t0, d = GROW[w.name]; g = ease(t0, t0 + d, t); w.hide_render = g <= 0; w.data.bevel_factor_end = g
    for s, sg, t0 in (('R', -1, 7.2), ('L', 1, 13.7)):      # an arm slides in to be built, then travels to its hinge
        hinge[s].location = hinge_home[s] + Vector((STAGE[s].x*(1 - ease(23.6, 25.0, t)) + sg*320*(1 - out(t0, t0 + 1.5, t)), 60*(1 - ease(24.5, 25.7, t)), 0)); parts['temple_' + s].hide_render = t < t0
        pl = 'plate_' + s; q = Vector((-sg*48*(1 - ease(29.3, 30.3, t)), 0, 230*(1 - ease(25.7, 26.9, t)))); parts[pl].hide_render = t < 25.7; parts[pl].location = home[pl] + q
        for n in ('Speaker ' + s, 'Battery ' + s, 'pod_cover_' + s): (parts.get(n) or elec[n]).location += Vector((q.x, 0, 0))
    for o in [*parts.values(), *elec.values(), *wires]:
        side = 'front' if o.name in front else o.parent.name[-1] if o.parent in hinge.values() else o.name[6]
        if o.name == 'front_body': o.hide_render = False
        if away(t, side):
            for x in (o, *o.children): x.hide_render = True
    i = max(j for j in range(len(LOOK) - 1) if LOOK[j][0] <= t + 1e-6); (t0, *p0), (t1, *p1) = LOOK[i], LOOK[i + 1]; k = clamp((t - t0)/(t1 - t0)); k = k*k*(3 - 2*k)
    at = mix(p0[0], p1[0], k); a, e, d = (x + (y - x)*k for x, y in zip(p0[1:], p1[1:]))
    for l, (da, up, r_, pw) in ((key, (-38, 52, 420, 2.2e6)), (fill, (45, 8, 520, 1.1e6)), (rim, (160, 38, 420, 1.6e6))): l.location = around(at, a + da, up, r_); point(l, at); l.data.energy = pw
    shoot(around(at, a, e, d), at, 60, at, 1.2)

# stills for the page
for p_, sx, sy, pw, col in (((-420, 60, 460), 120, 460, 4.2e6, (1, 1, 1)), ((420, 330, 200), 60, 420, 5e6, (1, 1, 1)), ((-430, 260, 60), 60, 300, 4e6, (1, 1, 1)), ((40, -260, -330), 520, 200, 2.4e6, (1, 1, 1)), ((330, -420, 120), 50, 300, 1.5e6, (1, 1, 1)), ((-160, -520, 200), 300, 60, 9e5, (1, 1, 1))):
    softbox('cutout', p_, (0, 60, 0), sx, sy, pw, col).visible_camera = False
def cutout(_): turn.rotation_euler.z = math.radians(-24); shoot((-8, -400, 105), (-8, 60, -9), 68, (0, 0, 0), 2)
STILLS = {'glasses': ('cutout', cutout, (2400, 1250)), 'sees': ('camera', lambda _: camera(2.2), (2000, 1250)), 'speaks': ('arm', lambda _: arm(1.6), (2000, 1250))}

# ---------------------------------------------------------------- render
if os.name == 'nt':   # stay out of the way of whatever else the computer is doing
    import ctypes; k32 = ctypes.windll.kernel32; k32.GetCurrentProcess.restype = ctypes.c_void_p; k32.SetPriorityClass(ctypes.c_void_p(k32.GetCurrentProcess()), 0x4000)
r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = SIZE[cut]; r.resolution_percentage = scale; r.use_persistent_data = True
r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 96; r.film_transparent = False
c = sc.cycles; c.samples = 14; c.adaptive_threshold = .05; c.use_denoising = True; c.denoising_prefilter = 'FAST'; c.denoising_quality = 'BALANCED'; c.max_bounces = 5; c.transparent_max_bounces = 12; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'

def stage(shot):
    for name, objs in SETS.items():
        for o in objs: o.hide_render = name != shot
    turn.rotation_euler.z = 0
    for w in wires: w.hide_render = True
    backdrop((.80, .81, .83), .55) if shot == 'hero' else backdrop((1, 1, 1), .5) if shot == 'cutout' else backdrop((.86, .84, .82), 1.) if shot == 'build' else backdrop((.0012, .0025, .006) if shot == 'pov' else (.0024, .0024, .0027))
    sc.view_settings.exposure = dict(wake=.9, camera=.6, pov=.35, arm=.25, hero=.55, build=.35, cutout=.45)[shot]
ACT = dict(wake=wake, camera=camera, arm=arm, hero=hero)
extras = [o for o in sc.objects if o.parent and o.parent.name in elec]
if cut in ('wide', 'tall'): pov_layers()
if cut == 'stills':
    c.samples = 128 if scale == 100 else 24; r.image_settings.file_format = 'PNG'
    for name, (shot, pose, size) in STILLS.items():
        path = os.path.join(OUT, name + '.png')
        if os.path.exists(path): continue
        r.resolution_x, r.resolution_y = size; r.film_transparent = shot == 'cutout'; r.image_settings.color_mode = 'RGBA' if shot == 'cutout' else 'RGB'; stage(shot); pose(0); r.filepath = path; bpy.ops.render.render(write_still=True); print('STILL', name, flush=True)
    sys.exit()
if cut == 'build': r.film_transparent = True; r.image_settings.file_format = 'WEBP'; r.image_settings.color_mode = 'RGBA'; r.image_settings.quality = 95
EXT = 'webp' if cut == 'build' else 'jpg'
total = round((BUILD if cut == 'build' else sum(SHOTS.values()))*FPS); now = None
for f in range(int(first), min(int(last), total - 1) + 1, int(step)):
    path = os.path.join(OUT, f'{f:04d}.{EXT}')
    if os.path.exists(path): continue
    t = f/FPS; shot = 'build'
    if cut != 'build':
        for shot, d in SHOTS.items():
            if t < d - 1e-6: break
            t -= d
    if shot == 'pov': continue
    if shot != now: stage(shot); now = shot
    (build if shot == 'build' else ACT[shot])(t)
    r.filepath = path + '.part.' + EXT; t0 = time.time(); bpy.ops.render.render(write_still=True); os.replace(path + '.part.' + EXT, path)
    print(f'FRAME {f} {shot} {time.time() - t0:.1f}s', flush=True)
