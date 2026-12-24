"""Assembly film for the EDITH glasses.
Imported by build_edith.py: builds the "Assembly" scene from the final model.
  blender -b EDITH_final.blend -P edith_assembly.py -- frames <outdir> <start> <end> <step> [WxH]
  python edith_assembly.py compose <frames dir> <out.mp4> <stills dir>          (needs Pillow + ffmpeg)
"""
import sys, os, math, json
FPS = 30
CH = [  # title, seconds
    ("All parts", 12), ("Step 1: Front frame", 25), ("Step 2: Right temple", 31), ("Step 3: Left temple", 36),
    ("Step 4: Hinges", 12), ("Step 5: Open and fold", 18), ("Step 6: Charging", 14), ("Step 7: Power on and use", 27)]
T0 = [sum(c[1] for c in CH[:i]) for i in range(len(CH) + 1)]
TOTAL = T0[-1]

# ------------------------------------------------------------------ Blender side
def build(P, E, b):
    import bpy
    from mathutils import Vector, Matrix
    sc = bpy.data.scenes.new("Assembly"); bpy.context.window.scene = sc
    sc.unit_settings.system = 'METRIC'; sc.unit_settings.length_unit = 'MILLIMETERS'; sc.unit_settings.scale_length = .001
    G = b.populate(sc, P, E, " *"); cam = b.studio(sc, (1920, 1080)); sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = TOTAL*FPS - 1
    pr, el, wi, H, ctl = G['P'], G['E'], G['W'], G['H'], G['ctl']
    root = bpy.data.collections.new("Film extras"); sc.collection.children.link(root)
    fr = lambda t: round(t*FPS)
    labels, notes = [], []
    parts = {**pr, **el, **wi}
    home = {o.name: o.location.copy() for o in parts.values()}
    def linear(o, path, how='LINEAR'):
        ad = o.animation_data
        for fc in fcurves(ad):
            if path in fc.data_path:
                for k in fc.keyframe_points: k.interpolation = how
    def fcurves(ad):
        a = ad.action
        try: return list(a.fcurves)
        except AttributeError: return [f for l in a.layers for s in l.strips for cb in s.channelbags for f in cb.fcurves]
    def show(o, t, on=True):
        o.hide_render = not on; o.keyframe_insert('hide_render', frame=fr(t)); o.hide_viewport = not on; o.keyframe_insert('hide_viewport', frame=fr(t))
    def loc(o, t, off=(0, 0, 0)):
        o.location = home[o.name] + Vector(off); o.keyframe_insert('location', frame=fr(t))
    def fly(o, t, off, dur=1.3, via=None):
        """appear at an offset, then travel into place"""
        show(o, t); loc(o, t, off)
        if via: loc(o, t + dur*.6, via)
        loc(o, t + dur)
    def label(text, o, t0, t1, sub=""):
        labels.append(dict(text=text, sub=sub, obj=o.name if hasattr(o, 'name') else None, at=None if hasattr(o, 'name') else list(o), t0=t0, t1=t1))
    def do(text, t0, t1): notes.append(dict(text=text, t0=t0, t1=t1, warn=False))       # numbered instruction at the bottom
    def note(text, t0, t1, warn=False): notes.append(dict(text=text, t0=t0, t1=t1, warn=warn))
    def grow(names, t, dur=1.2):
        for n in names:
            o = wi[n]; show(o, t); c = o.data
            for tt, v in ((t, 0.0), (t + dur, 1.0)): c.bevel_factor_end = v; c.keyframe_insert('bevel_factor_end', frame=fr(tt))
    def center(o): return sum((Vector(c) for c in o.bound_box), Vector())/8
    # chapter visibility: everything off at each cut, then switched on by the chapter
    for o in parts.values():
        show(o, 0, False)
        for t in T0[1:-1]: show(o, t, False)
    def reset(t, objs):
        for o in objs: show(o, t); loc(o, t)
        for o in objs:
            if o.type == 'CURVE': o.data.bevel_factor_end = 1; o.data.keyframe_insert('bevel_factor_end', frame=fr(t))
    see = []
    def K(prop, *kv):
        for t, v in kv: ctl[prop] = float(v); ctl.keyframe_insert(f'["{prop}"]', frame=fr(t))
    # camera: position keys around a target
    tgt = bpy.data.objects.new("Film target", None); root.objects.link(tgt)
    con = cam.constraints.new('TRACK_TO'); con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'; cam.data.lens = 60
    cam_cuts = []
    def shot(t, d, at, dist, cut=False):
        tgt.location = at; tgt.keyframe_insert('location', frame=fr(t))
        cam.location = Vector(at) + Vector(d).normalized()*dist; cam.keyframe_insert('location', frame=fr(t))
        if cut: cam_cuts.append(fr(t))
    L = lambda pre: [o for n, o in wi.items() if n.startswith(pre)]
    front = [pr['front_body'], pr['front_face']] + [o for n, o in el.items() if n[:5] in ('Optic', 'Macro', 'Cover', 'HUD s')] + L('front ')
    right = [pr['temple_R'], pr['plate_R']] + [el[n] for n in ('Battery R', 'Speaker R', 'Mic 2', 'Amp R', 'Main power switch', 'XIAO ESP32-S3', '2.4 GHz antenna')] + [pr['pod_cover_R']] + L('R:')
    left = [pr['temple_L'], pr['plate_L'], pr['camera_cover']] + [el[n] for n in ('Battery L', 'Speaker L', 'Mic 1', 'Amp L', 'Mic mute switch', 'Camera power switch', 'Luckfox Pico Mini A', 'MT3608 boost', 'SC3336 camera', 'Camera ribbon (FFC)')] + [pr['pod_cover_L']] + L('L:')
    hingeR, hingeL = L('hinge R'), L('hinge L')
    allp = front + right + left + hingeR + hingeL

    # ---- 0 all parts
    t = T0[0]
    ex = {'Battery L': (-34, 0, 34), 'Battery R': (34, 0, 34), 'Speaker L': (-34, 12, 0), 'Speaker R': (34, 12, 0), 'Luckfox Pico Mini A': (18, -4, -34), 'MT3608 boost': (18, 14, -34), 'Amp L': (12, 34, 6), 'Amp R': (-18, -4, -32),
          'XIAO ESP32-S3': (-14, 26, -20), '2.4 GHz antenna': (-24, 0, 14), 'Mic 1': (0, 6, 44), 'Mic 2': (0, 18, 44), 'Mic mute switch': (22, 10, 34), 'Camera power switch': (22, 22, 34), 'Main power switch': (-22, -6, 38), 'SC3336 camera': (26, -30, 0), 'Camera ribbon (FFC)': (12, -6, 26),
          'Macro lens L': (-4, -40, -30), 'Macro lens R': (4, -40, -30), 'Cover glass L': (0, -44, 6), 'Cover glass R': (0, -44, 6), 'HUD screen L': (0, -46, 26), 'HUD screen R': (0, -46, 26), 'Optician lens L': (0, -84, -6), 'Optician lens R': (0, -84, -6)}
    for n, v in ex.items(): show(el[n], t + .01); loc(el[n], t + .01, v); loc(el[n], t + 7.4, v); loc(el[n], t + 10.2)
    for i, n in enumerate(pr): show(pr[n], t + 5.6 + i*.12); loc(pr[n], t + 5.6)
    for i, (n, txt) in enumerate((('XIAO ESP32-S3', 'XIAO ESP32-S3'), ('Luckfox Pico Mini A', 'Luckfox Pico Mini A'), ('SC3336 camera', 'SC3336 camera'), ('Battery L', '2x LiPo battery'), ('HUD screen R', '2x HUD screen'), ('Macro lens R', '2x macro lens'),
                      ('Cover glass R', '2x cover glass'), ('MT3608 boost', 'MT3608 boost'), ('Speaker R', '2x speaker'), ('Amp L', '2x MAX98357A amp'), ('Mic 2', '2x INMP441 mic'), ('Main power switch', '3x slide switch'))): label(txt, el[n], t + .4, t + 5.4)
    note("9 printed parts, no screws", t + 6.2, t + 11.6)
    K('see_through', (t, 1), (t + 10, 1), (t + 11.4, 0)); K('fold_L', (0, 0)); K('fold_R', (0, 0))
    shot(t, (.55, -1, .55), (0, 50, 2), 640, True); shot(T0[1] - .04, (-.35, -1, .5), (0, 55, 0), 560)

    # ---- 1 front frame (parts go in from the front)
    t = T0[1]; K('see_through', (t - .04, 0), (t, 0))
    show(pr['front_body'], t); loc(pr['front_body'], t)
    label("Front body (print)", pr['front_body'], t + .3, t + 2.6)
    for s in 'RL':
        d = 0 if s == 'R' else .5
        fly(el[f'Optician lens {s}'], t + 2 + d, (0, -70, 0)); fly(el[f'Macro lens {s}'], t + 5.2 + d, (0, -60, 0)); fly(el[f'Cover glass {s}'], t + 8.4 + d, (0, 0, -45)); fly(el[f'HUD screen {s}'], t + 12.2 + d, (0, -60, 0))
    label("Optician lens", el['Optician lens L'], t + 2.2, t + 5, "drops into the V-groove"); label("Macro lens in its ring", el['Macro lens L'], t + 5.4, t + 8.2, "slides into its holder")
    label("18 x 18 cover glass, 45°", el['Cover glass L'], t + 8.6, t + 12, "slides up into its slot")
    label("HUD screen", el['HUD screen L'], t + 12.4, t + 15.2, "faces the nose")
    grow([n for n in wi if n.startswith('front ')], t + 15.2, 3.4); label("Screen + left-arm wires", (0, 6, 15), t + 15.6, t + 19, "lie in the channel above the lenses")
    fly(pr['front_face'], t + 19.2, (0, -55, 0), 2.2, (0, -6, 0)); label("Front face", pr['front_face'], t + 19.4, t + 23.8, "6 hooks click into the top and bottom edge")
    do("1. Push each optician lens into its groove from the front", t + 2, t + 5.1); do("2. Slide each macro lens into its holder", t + 5.2, t + 8.3)
    do("3. Slide each cover glass up into its slot. Fix it with UV glue or clear nail polish", t + 8.4, t + 12.1); do("4. Put each screen in its corner, facing the nose", t + 12.2, t + 15.1)
    do("5. Lay the wires in the channel above the lenses", t + 15.2, t + 19.1); do("6. Press the front face on until all 6 hooks click", t + 19.2, t + 24.6)
    shot(t, (.25, -1, .35), (6, 12, 0), 400, True); shot(t + 4.6, (.45, -1, .45), (26, 12, 2), 300); shot(t + 9, (.1, -1, .35), (40, 14, 2), 250); shot(t + 15, (.5, -1, .5), (52, 14, 4), 270)
    shot(t + 19, (0, -1, .55), (0, 12, 4), 370); shot(T0[2] - .04, (-.45, -1, .7), (0, 12, 4), 380)

    # ---- 2 and 3: the arms. First the boards go into the arm, then the inner plate gets speaker + battery, then both close
    def close_arm(side, t, tb, inside, wires, n):
        """plate on its own, seen from its open side; then plate and arm come together"""
        sg = -1 if side == 'R' else 1; pl, sp, ba, pc = pr['plate_' + side], el['Speaker ' + side], el['Battery ' + side], pr['pod_cover_' + side]
        late = [w for w in wires if 'Battery' in w or 'Speaker' in w]; lead = [w for w in late if 'Battery' in w]; word = 'Right' if side == 'R' else 'Left'
        for o in [tb] + inside + [wi[w] for w in wires if w not in late]: show(o, t, False); show(o, t + 9.6)
        show(pl, t); loc(pl, t); label("Inner plate with battery pod", pl, t + .3, t + 2.2)
        fly(sp, t + 1.2, (sg*45, 0, 0)); label(word + " speaker", sp, t + 1.4, t + 4, "faces the ear"); do(f"{n}. Press the speaker into its frame on the inner plate", t + 1.2, t + 3.3)
        fly(ba, t + 3.4, (sg*45, 0, 0)); label(word + " battery", ba, t + 3.6, t + 7, "sits behind the ear"); do(f"{n+1}. Put the battery in the pod, leads through the neck", t + 3.4, t + 6.7)
        grow(lead, t + 4.9, 1.2); note("Check polarity: red is +, black is GND", t + 4.2, t + 9.4, True)
        fly(pc, t + 6.8, (sg*45, 0, 0), 1.5, (sg*4, 0, 0)); label("Pod cover", pc, t + 7, t + 9.3, "4 hooks"); do(f"{n+2}. Click the pod cover on", t + 6.8, t + 9.4)
        shot(t, (sg, -.3, .35), (sg*76, 128, -8), 330, True); shot(t + 9.56, (sg, .25, .4), (sg*76, 136, -10), 320)
        grp = [pl, sp, ba, pc] + [wi[w] for w in lead]; q = t + 9.6
        for o in grp: loc(o, q - .04); loc(o, q, (-sg*50, 0, 0)); loc(o, q + 1.4, (-sg*50, 0, 0)); loc(o, q + 3, (-sg*6, 0, 0)); loc(o, q + 3.7)
        for o in grp:                                                                   # jump at the cut, no slide
            for fc in fcurves(o.animation_data):
                if fc.data_path == 'location':
                    for k_ in fc.keyframe_points:
                        if round(k_.co.x) == fr(q - .04): k_.interpolation = 'CONSTANT'
        grow([w for w in late if w not in lead], q + 3.2, .3)
        end = min(q + 6.4, T0[3 if side == 'R' else 4] - .04)                             # must not run into the next chapter
        do(f"{n+3}. Solder the battery leads last, then press the plate on", q + .1, end); label("6 hooks click into the windows", pl, q + 1.8, q + 5.6)
        shot(q, (-sg, -.55, .5), (sg*76, 112, -8), 420, True); shot(end, (-sg*.8, -.8, .4), (sg*78, 108, -8), 440)
    # ---- 2 right temple (open side faces the head: +X here)
    t = T0[2]; tb = pr['temple_R']; show(tb, t); loc(tb, t); label("Right temple (print)", tb, t + .3, t + 2)
    seq = [('2.4 GHz antenna', "Antenna", "flat on the outer wall", "Stick the antenna flat on the outer wall"), ('Amp R', "Right amp", "MAX98357A", "Put in the right amp"),
           ('XIAO ESP32-S3', "XIAO ESP32-S3", "USB-C points down", "Push the USB-C down into the charging hole, then click the top in"), ('Main power switch', "Main power switch", "lever up through the slot", "Put in the main switch, lever up through the slot"), ('Mic 2', "Mic 2", "port at the small hole", "Put in mic 2, port at the small hole")]
    for i, (n, a, c, d_) in enumerate(seq): fly(el[n], t + 1.8 + i*1.8, (55, 0, 6), 1.4, (6, 0, -2 if n[:3] in ('Mai', 'Mic') else 0)); label(a, el[n], t + 2 + i*1.8, t + 4.8 + i*1.8, c); do(f"{i+1}. {d_}", t + 1.8 + i*1.8, t + 3.55 + i*1.8)
    g1 = [n for n in wi if n.startswith('R:')]; early = [n for n in g1 if 'Battery' not in n and 'Speaker' not in n]
    grow([n for n in early if 'Antenna' in n], t + 7, .8); grow([n for n in early if 'Antenna' not in n], t + 11, 3); label("Solder the wires", (-78, 92, 8), t + 11.2, t + 14.6, "colours match the wiring table"); do("6. Solder the wires", t + 11, t + 14.7)
    shot(t, (1, -.35, .5), (-78, 90, 0), 270, True); shot(t + 7, (1, .15, .5), (-78, 92, 0), 230); shot(t + 14.72, (1, -.2, .35), (-78, 90, 0), 225)
    close_arm('R', t + 14.76, tb, [el[q[0]] for q in seq], g1, 7)

    # ---- 3 left temple
    t = T0[3]; tb = pr['temple_L']; show(tb, t); loc(tb, t); label("Left temple (print)", tb, t + .2, t + 1.5)
    fly(el['Mic 1'], t + 1.5, (0, 0, -55), 1.5); label("Mic 1", el['Mic 1'], t + 1.7, t + 3.6, "under the sound hole"); do("1. Put mic 1 in first, from below", t + 1.5, t + 3.3)
    fly(el['SC3336 camera'], t + 3.4, (0, 0, -55), 1.6); label("SC3336 camera", el['SC3336 camera'], t + 3.6, t + 6, "lens in the window"); do("2. Slide the camera up into the bump", t + 3.4, t + 5.3)
    fly(el['Camera ribbon (FFC)'], t + 5.4, (0, 0, -40), 1.3); label("Ribbon cable", el['Camera ribbon (FFC)'], t + 5.6, t + 7.6, "turns back to the Luckfox"); do("3. Bend the ribbon back towards the arm. Do not crease it", t + 5.4, t + 7.2)
    fly(pr['camera_cover'], t + 7.3, (0, 0, -40), 1.3); label("Camera cover", pr['camera_cover'], t + 7.5, t + 9, "4 hooks"); do("4. Click the camera cover on", t + 7.3, t + 9.1)
    seq = [('Luckfox Pico Mini A', "Luckfox Pico Mini A", "ribbon into the CSI socket", "Plug in the ribbon, then put in the Luckfox"), ('MT3608 boost', "MT3608 boost", "5.0 V for the Luckfox", "Put in the MT3608"), ('Amp L', "Left amp", "MAX98357A", "Put in the left amp"), ('Mic mute switch', "Mic mute switch", "lever up through the slot", "Put in the mute switch and the camera switch, levers up")]
    st = [9.4, 11.8, 14.2, 15.8]
    for i, (q, (n, a, c, d_)) in enumerate(zip(st, seq)): fly(el[n], t + q, (-55, 0, 6), 1.4, (-6, 0, -2 if n[:3] == 'Mic' else 0)); label(a, el[n], t + q + .2, t + q + 2.3, c); do(f"{i+5}. {d_}", t + q, t + (st + [17.5])[i+1] - .1)
    fly(el['Camera power switch'], t + 16.1, (-55, 0, 6), 1.3, (-6, 0, -2)); label("Camera power switch", el['Camera power switch'], t + 16.3, t + 18.4, "feeds the MT3608")
    note("Flash the microSD and test before closing", t + 9.6, t + 11.7, True); note("Set to 5.0 V with a multimeter BEFORE connecting the Luckfox", t + 11.9, t + 15.7, True)
    g1 = [n for n in wi if n.startswith('L:')]; early = [n for n in g1 if 'Battery' not in n and 'Speaker' not in n]
    grow(early, t + 17.5, 2.4); label("Solder the wires", (78, 84, 8), t + 17.6, t + 20.1, "colours match the wiring table"); do("9. Solder the wires", t + 17.5, t + 20.2)
    shot(t, (-.7, -1, -.35), (88, 46, 0), 300, True); shot(t + 9, (-.5, -.8, -.45), (88, 44, -4), 290); shot(t + 10.2, (-1, -.35, .4), (80, 74, -2), 310); shot(t + 17, (-1, .1, .5), (80, 82, -2), 290); shot(t + 20.26, (-1, -.1, .4), (80, 84, -2), 290)
    close_arm('L', t + 20.3, tb, [el[q[0]] for q in seq] + [el['Camera power switch'], el['Mic 1'], el['SC3336 camera'], el['Camera ribbon (FFC)'], pr['camera_cover']], g1, 10)

    # ---- 4 hinges
    t = T0[4]; reset(t, front + right + left); K('see_through', (t - .04, 0), (t, .0))
    for s, sg in (('R', 0), ('L', 4.6)):
        h = H[s]; base = h.location.copy()
        if s == 'R':
            for tt in (0, t - .04): h.location = base; h.keyframe_insert('location', frame=fr(tt))
        for tt, dy in ((t, 34), (t + 2.4 + sg, 34), (t + 3.8 + sg, 5), (t + 4.4 + sg, 0)):
            h.location = base + Vector((0, dy, 0)); h.keyframe_insert('location', frame=fr(tt))
        if s == 'L': h.location = base; h.keyframe_insert('location', frame=fr(t - .04)); h.keyframe_insert('location', frame=0)
        h.location = base
    K('see_through', (t + .02, .88), (t + 9, .88), (t + 10.4, 0))
    grow([o for o in wi if o.startswith('hinge R')], t + .8, 1.4); grow([o for o in wi if o.startswith('hinge L')], t + 5.2, 1.4)
    label("16 wires, 30 AWG", (-73.5, 45, 0), t + .8, t + 3.8, "leave about 10 mm of slack as a loop"); label("Cone pins click into the sockets", (-73.5, 48.6, 11), t + 3.9, t + 5.6); label("11 wires on the left", (73.5, 34, 0), t + 5.2, t + 8.2); label("No screws", (73.5, 36, 11), t + 8.4, t + 11)
    do("1. Pass the 16 wires through the open middle of the hinge", t + .4, t + 3.2); do("2. Push the arm on until the cone pins click", t + 3.3, t + 5.1)
    do("3. The same on the left, with 11 wires", t + 5.2, t + 8.6); do("4. Fold it slowly and check that no wire pulls tight", t + 8.7, t + 11.7)
    shot(t, (.9, .55, .55), (-74, 54, 0), 300, True); shot(t + 4.6, (.8, .8, .6), (-74, 52, 0), 240); shot(t + 6.2, (-.7, .7, .6), (74, 44, 0), 270); shot(T0[5] - .04, (-.5, .9, .7), (40, 46, 0), 440)

    # ---- 5 fold
    t = T0[5]; reset(t, allp); FM = b.FOLD_MAX
    K('see_through', (t - .04, 0), (t, .9), (T0[6] - .04, .9)); K('fold_L', (t, 0), (t + 1.5, 0), (t + 5, FM), (t + 13, FM), (t + 16.5, 0)); K('fold_R', (t, 0), (t + 5, 0), (t + 8.5, FM), (t + 9.5, FM), (t + 13, 0))
    label("Left arm folds first", pr['temple_L'], t + 1.2, t + 4.8); label("Right arm folds on top", pr['temple_R'], t + 5, t + 8.4)
    label("Wires bend, never pinched", (-73.5, 48.5, 0), t + 8.6, t + 13, f"0.75 mm free or more, 0-{int(FM)}°")
    do("Close: left arm first, then the right arm", t + 1.2, t + 8.4); do("Open: right arm first, then the left arm", t + 9.6, t + 16.6)
    shot(t, (.2, -.8, 1), (10, 92, 0), 730, True); shot(t + 5, (.05, -.6, 1), (8, 84, 0), 690); shot(t + 8.6, (-.05, -.55, 1), (8, 72, 0), 640); shot(t + 8.64, (.35, .8, .8), (-50, 50, 0), 320, True); shot(t + 13, (.15, .9, .8), (-54, 54, 0), 320); shot(t + 13.04, (-.1, -.55, 1), (8, 80, 0), 700, True); shot(T0[6] - .04, (-.3, -.7, 1), (10, 92, 0), 730)

    # ---- extras for 6 and 7
    glow = {k: b.material("glow " + k, c, .4, emit=e) for k, c, e in (("power", (1, .42, .0), 1.1), ("hud", (.05, .85, 1.), 2.5), ("v33", (1, .08, .02), 1.1), ("v5", (.6, .02, .8), 1.1))}
    def extra(name, data, mat, t0, t1):
        o = bpy.data.objects.new(name, data); root.objects.link(o); o.data.materials.clear(); o.data.materials.append(mat); show(o, 0, False); show(o, t0); show(o, t1, False); return o
    arrow = b.add(b.cyl('Z', 0, 0, 3., 0, 6.6, .05, n=16), b.cyl('Z', 0, 0, 1.2, -4.5, .1, n=12))
    def arrows(pts, mat, t0, t1, n, speed=42.):
        pts = [Vector(p) for p in pts]; seg = [(q - p).length for p, q in zip(pts, pts[1:])]; tot = sum(seg)
        def at(s):
            s %= tot
            for p, q, l in zip(pts, pts[1:], seg):
                if s <= l and l > 0: return p.lerp(q, s/l), q - p
                s -= l
            return pts[-1], pts[-1] - pts[-2]
        for i in range(n):
            o = extra(f"arrow {mat.name} {t0:.1f}.{i}", arrow.copy(), mat, t0, t1); o.rotation_mode = 'QUATERNION'
            f = fr(t0)
            while f <= fr(t1):
                p, d = at((f/FPS - t0)*speed + tot*i/n); o.location = p; o.rotation_quaternion = d.to_track_quat('Z', 'Y')
                o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f); f += 3
            linear(o, 'location'); linear(o, 'rotation'); far = []
            for fc in fcurves(o.animation_data):            # back to the start of the path: jump, do not fly across
                if fc.data_path == 'location': far += [round(a.co.x) for a, c in zip(fc.keyframe_points, fc.keyframe_points[1:]) if abs(c.co.y - a.co.y) > speed*.1*1.2]
            for fc in fcurves(o.animation_data):
                for k_ in fc.keyframe_points:
                    if round(k_.co.x) in far: k_.interpolation = 'CONSTANT'
    mir = lambda q: [Vector((-p[0], p[1], p[2])) for p in q]
    AP = {**{('R', lab): mir(b.rounded(p)) for lab, n, p in b.arm_paths('R')}, **{('L', lab): b.rounded(p) for lab, n, p in b.arm_paths('L')}}
    FP = {n: b.rounded(p) for n, _, p in b.front_paths()}
    hp = lambda n, s: (mir if s == 'R' else list)(b.rounded(b.hinge_path(n, s, 0), 1.2))
    def across(net, right_lab, left_lab):      # right arm pin -> hinge -> front -> hinge -> left arm pin
        return AP['R', right_lab][::-1] + hp(net, 'R')[::-1] + FP[net] + hp(net, 'L') + AP['L', left_lab]
    xi = AP['R', 'Main switch OUT - XIAO BAT+']                      # switch OUT -> BAT+ pad
    usb = Vector((-(b.OW - b.XIAO[2] + 2.6), b.COMP_Y['R']['xiao'] + b.XIAO[1]/2, b.XIAO_ZB))
    # ---- 6 charging
    t = T0[6]; reset(t, allp); K('see_through', (t, .9), (T0[7] - .04, .9)); K('fold_L', (t, 0)); K('fold_R', (t, 0))
    plug = b.add(b.box(usb.x - 3.2, usb.x + 3.2, usb.y - 5.8, usb.y + 5.8, usb.z - 22, usb.z - 2.2), b.box(usb.x - 1.2, usb.x + 1.2, usb.y - 4.1, usb.y + 4.1, usb.z - 4, usb.z + 4), b.cyl('Z', usb.x, usb.y, 2, usb.z - 90, usb.z - 21, n=20))
    pg = extra("USB-C cable", plug, b.material("cable", (.75, .75, .78), .5), t, T0[7])
    for tt, y in ((t, -50), (t + 1, -50), (t + 2.6, 0)): pg.location = (0, 0, y); pg.keyframe_insert('location', frame=fr(tt))
    label("USB-C charger", pg, t + .6, t + 4); label("XIAO charges the batteries", el['XIAO ESP32-S3'], t + 3, t + 7); label("Main switch ON", el['Main power switch'], t + 3.6, t + 12.6); label("Camera switch OFF", el['Camera power switch'], t + 4.2, t + 12.6, "or the batteries drain")
    label("Right battery", el['Battery R'], t + 5, t + 12.6); label("Left battery", el['Battery L'], t + 5.6, t + 12.6, "through the wire in the hinges")
    inn = [usb + Vector((0, 0, -60)), usb, usb + Vector((0, 0, 8)), xi[-1]]
    arrows(inn, glow['power'], t + 2.8, T0[7] - .04, 4); arrows(xi[::-1] + AP['R', 'Battery R + - main switch IN'][::-1], glow['power'], t + 3.6, T0[7] - .04, 5)
    arrows(across('RAW', 'Main switch IN', 'Battery L +'), glow['power'], t + 4.4, T0[7] - .04, 14)
    do("1. Plug USB-C into the bottom of the right arm", t + .4, t + 3.3); note("2. Main switch ON, camera switch OFF", t + 3.4, t + 7); note("About 8-9 hours. The orange light turns off when full.", t + 7.2, t + 13.4)
    shot(t, (-1, .35, -.35), (-70, 96, -14), 330, True); shot(t + 3.2, (-1, .5, -.1), (-60, 98, -10), 400); shot(t + 6, (-.45, .8, .8), (-10, 96, 0), 640); shot(T0[7] - .04, (.2, .65, 1), (10, 96, 0), 700)
    # ---- 7 power on, HUD, camera
    t = T0[7]; reset(t, allp); K('see_through', (t, .9), (t + 20.4, .9), (t + 21.8, 0)); K('fold_L', (T0[-1], 0)); K('fold_R', (T0[-1], 0))
    do("1. Slide on the main switch, then the camera switch", t + .4, t + 3.3); do("2. Check 3.3 V and 5.0 V, then both screens, sound, mics and camera", t + 3.4, t + 9)
    do("HUD: screen, macro lens, 45° glass, eye", t + 9.4, t + 15.4)
    import bmesh
    for name, txt, sd, key, sg, t1 in (('Main power switch', "Main switch: slide ON", 'R', 'sw', -1, t + 1), ('Camera power switch', "Camera switch: slide ON", 'L', 'cam', 1, t + 2.6)):
        sw = el[name]; x, y0 = sg*b.SW_X[sd], b.COMP_Y[sd][key]
        k = extra(name + " lever ON", b.box(x - .9, x + .9, y0 + 2.2, y0 + 4.4, b.ZO + .1, b.ZO + 2.9), glow['power'], t, TOTAL); label(txt, k, t1 - .6, t1 + 2.4)      # on the lever: a hidden object keeps a stale position
        me = sw.data.copy(); q = bmesh.new(); q.from_mesh(me)      # body without its lever
        bmesh.ops.delete(q, geom=[v for v in q.verts if v.co.z > b.ZC + .1 or any(e.other_vert(v).co.z > b.ZC + .1 for e in v.link_edges)], context='VERTS'); q.to_mesh(me); q.free()
        bare = sw.copy(); bare.data = me; bare.animation_data_clear(); bare.name = name + " body"; root.objects.link(bare); show(bare, 0, False); show(bare, t); show(sw, t, False)
        for tt, y in ((t, 0), (t1, 0), (t1 + .6, 2.1)): k.location = (0, y, .05); k.keyframe_insert('location', frame=fr(tt))
    e1 = t + 9.2
    arrows(AP['R', 'Battery R + - main switch IN'] + xi, glow['power'], t + 1.6, e1, 5); arrows(across('BAT', 'Main switch OUT', 'Camera switch IN'), glow['power'], t + 1.9, e1, 12); arrows(AP['L', 'Camera switch OUT - MT3608 IN+'], glow['power'], t + 3.3, e1, 1)
    arrows(AP['R', 'XIAO 3V3'][::-1] + hp('V3', 'R')[::-1] + FP['V3'] + hp('V3', 'L') + AP['L', 'Mute switch IN'] + AP['L', 'Mic 1 VDD'], glow['v33'], t + 3.2, e1, 12); arrows(FP['V3 R'][::-1], glow['v33'], t + 3.2, e1, 2, 15); arrows(FP['V3 L'][::-1], glow['v33'], t + 3.2, e1, 2, 15)
    arrows(AP['L', 'MT3608 OUT+ - Luckfox VBUS'], glow['v5'], t + 4.4, e1, 4)
    label("XIAO makes 3.3 V", el['XIAO ESP32-S3'], t + 3.2, e1 - .2, "for screens and mics"); label("MT3608 makes 5 V", el['MT3608 boost'], t + 4.4, e1 - .2, "for the Luckfox"); label("Luckfox + camera", el['Luckfox Pico Mini A'], t + 5, e1 - .2)
    shot(t, (-.45, .6, 1), (-66, 92, 0), 330, True); shot(t + 3.4, (-.12, .6, 1), (10, 96, 0), 690); shot(t + 9.1, (.15, .6, 1), (10, 96, 0), 690)
    # HUD, right in front of the left eye
    h0 = t + 9.2; h1 = t + 15.6; M = b.TILT
    p0, p1, p2, p3 = (M @ Vector(q) for q in ((b.SCREEN_X - .4, b.HUD_Y, b.HUD_Z), (b.MACRO_X, b.HUD_Y, b.HUD_Z), (b.EYE_X, b.HUD_Y, b.HUD_Z), (b.EYE_X, b.HUD_Y + b.CORNEA_GAP, b.HUD_Z)))
    eye = extra("eye", b.add(b.cyl('Y', p3.x, p3.z, 6, p3.y, p3.y + 1.5, 9, n=40), b.cyl('Y', p3.x, p3.z, 9, p3.y + 1.4, p3.y + 6, 11.5, n=40)), b.material("eye white", (.9, .9, .9), .3), h0, h1)
    extra("iris", b.cyl('Y', p3.x, p3.z, 3.2, p3.y - .25, p3.y + .1, 5.6, n=40), b.material("iris", (.1, .2, .35), .3), h0, h1)
    for (q0, q1), tt in (((p0, p1), 1.4), ((p1, p2), 2.2), ((p2, p3), 3.0)):
        for du in (-1, 0, 1):
            cu = bpy.data.curves.new("ray", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .22; sp = cu.splines.new('POLY'); sp.points.add(1)
            w0, w1 = {1.4: (5, 5), 2.2: (5, 2.6), 3.0: (2.6, 0.4)}[tt]
            sp.points[0].co = (*(q0 + Vector((0, 0, du*w0))), 1); sp.points[1].co = (*(q1 + Vector((0, 0, du*w1))), 1)
            o = extra("light ray", cu, glow['hud'], h0 + tt, h1)
            for f, v in ((h0 + tt, 0.), (h0 + tt + .8, 1.)): cu.bevel_factor_end = v; cu.keyframe_insert('bevel_factor_end', frame=fr(f))
    def text(at, rot, size, t0, t1, body="HEY EDITH\n10:42"):
        cu = bpy.data.curves.new("HUD text", 'FONT'); cu.body = body; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.size = size; cu.extrude = .03
        o = extra("HUD text", cu, glow['hud'], t0, t1); o.location = at; o.rotation_euler = rot; return o
    text(p0 - Vector((.25, 0, 0)), (math.pi/2, 0, -math.pi/2), 2.6, h0 + .4, h1)
    text(p2 + Vector((0, 0, 0)), (math.pi/2, 0, math.pi), 1.9, h0 + 3.0, h1)
    label("Screen shows the text", tuple(p0), h0 + .4, h1 - .2, "mirrored in code"); label("Macro lens", tuple(p1), h0 + 1.4, h1 - .2, "focuses it for the eye"); label("45° cover glass", tuple(p2), h0 + 2.2, h1 - .2, "reflects it"); label("Eye", tuple(p3), h0 + 3, h1 - .2)
    shot(h0, (.0, .75, .95), (54, 18, 2), 200, True); shot(h1 - .04, (-.35, .9, .75), (54, 18, 2), 190)
    c0 = h1; cone = extra("camera view", b.camera_cone(120), b.material("view cone", (.2, .55, 1.), .6, alpha=.22), c0 + .5, t + 20.6)
    label("Camera view 98.3°", (b.CAM_X, b.CAM_FY - 40, b.CAM_Z), c0 + .7, t + 20.4, "nothing of the frame is inside it")
    shot(c0, (.55, -1, .75), (40, 0, 0), 560, True); shot(t + 20.4, (-.2, -1, .9), (40, 0, 0), 600)
    shot(t + 20.6, (.9, -1, .35), (6, 74, -8), 570, True); shot(TOTAL, (-.75, -1, .3), (6, 74, -8), 550)
    note("EDITH: finished", t + 22, TOTAL - .3)
    # hold camera cuts: linear key right before each cut already placed, make the jump itself instant
    for o in (cam, tgt):
        for fc in fcurves(o.animation_data):
            if fc.data_path != 'location': continue
            ks = sorted(fc.keyframe_points, key=lambda k: k.co.x)
            for a, c in zip(ks, ks[1:]):
                if round(c.co.x) in cam_cuts: a.interpolation = 'CONSTANT'
            for k_ in ks: k_.handle_left_type = k_.handle_right_type = 'AUTO_CLAMPED'
    for fc in fcurves(ctl.animation_data):
        for k_ in fc.keyframe_points: k_.handle_left_type = k_.handle_right_type = 'AUTO_CLAMPED'
    for h in H.values():
        for fc in fcurves(h.animation_data):
            for k_ in fc.keyframe_points: k_.handle_left_type = k_.handle_right_type = 'AUTO_CLAMPED'
    txt = bpy.data.texts.new("assembly_labels.json"); txt.write(json.dumps(dict(labels=labels, notes=notes)))
    for i, (n, _) in enumerate(CH): sc.timeline_markers.new(n, frame=T0[i]*FPS)
    sc.frame_set(0)

def render_frames(out, a, z, step, res, engine):
    import bpy, time
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    sc = bpy.data.scenes["Assembly"]; bpy.context.window.scene = sc; W, Hh = res
    sc.render.resolution_x, sc.render.resolution_y = W, Hh; sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 94
    if engine == 'WB':
        sc.render.engine = 'BLENDER_WORKBENCH'; h = sc.display.shading; h.light = 'STUDIO'; h.color_type = 'MATERIAL'; h.show_shadows = True; h.shadow_intensity = .25; h.show_cavity = True; h.cavity_type = 'BOTH'; h.show_specular_highlight = True
        sc.display.render_aa = '8'; sc.world.color = (.62, .63, .65); shell = [m for m in bpy.data.materials if m.name.startswith('Shell') and m.name.endswith('*')][0]
        shell.diffuse_color = (.035, .035, .04, 1)
    else: sc.eevee.taa_render_samples = 8; shell = [m for m in bpy.data.materials if m.name.startswith('Shell') and m.name.endswith('*')][0]
    J = json.loads(bpy.data.texts["assembly_labels.json"].as_string()); os.makedirs(out, exist_ok=True)
    ctl = bpy.data.objects['EDITH controls *']; t0 = time.time(); n = 0
    for f in range(a, z, step):
        fn = os.path.join(out, f"f{f:05d}")
        if os.path.exists(fn + '.json'): continue
        sc.frame_set(f)
        if engine == 'WB': shell.diffuse_color[3] = 1 - .84*ctl['see_through']
        else: shell.surface_render_method = 'BLENDED' if ctl['see_through'] > .02 else 'DITHERED'      # blended glass has no grain
        dg = bpy.context.evaluated_depsgraph_get(); pos = []
        for i, l in enumerate(J['labels']):
            if not l['t0'] <= f/FPS < l['t1']: continue
            if l['obj']:
                o = bpy.data.objects[l['obj']].evaluated_get(dg); p = o.matrix_world @ (sum((Vector(c) for c in o.bound_box), Vector())/8)
                if 'front_face' in l['obj']: p = o.matrix_world @ Vector((58, 1, 20))
                if 'front_body' in l['obj']: p = o.matrix_world @ Vector((72, 14, 20))
            else: p = Vector(l['at'])
            v = world_to_camera_view(sc, sc.camera.evaluated_get(dg), p); pos.append((i, v.x, 1 - v.y))
        sc.render.filepath = fn + '.jpg'; bpy.ops.render.render(write_still=True, scene="Assembly")
        json.dump(pos, open(fn + '.json', 'w')); n += 1
    print("FRAMES", n, round((time.time() - t0)/max(n, 1), 2), "s/frame", flush=True)

# ------------------------------------------------------------------ titles and labels (Pillow)
def compose(src, out, stills, step=1, size=(1920, 1080), only=None):
    import subprocess, glob
    from PIL import Image, ImageDraw, ImageFont
    W, Hh = size; k = Hh/1080
    J = json.load(open(os.path.join(src, 'labels.json')))
    F = lambda s, bold=True: ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf", round(s*k))
    fT, fL, fS, fN = F(56), F(42), F(33, False), F(44)
    rows = [round((180 + i*110)*k) for i in range(7)]; slot = {}
    files = sorted(glob.glob(os.path.join(src, 'f*.jpg')))
    if only: files = [f for f in files if int(os.path.basename(f)[1:6]) in only]
    enc = None
    if out:
        enc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{Hh}', '-r', str(FPS/step), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', str(FPS), '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    dark, mid, accent, warn = (24, 26, 30), (90, 95, 104), (200, 55, 30), (190, 30, 20)
    STILL = {round(t_*FPS)//4*4: n_ for t_, n_ in STILLS.items()}
    for fn in files:
        f = int(os.path.basename(fn)[1:6]); t = f/FPS; im = Image.open(fn).convert('RGB').resize((W, Hh)); ov = Image.new('RGBA', (W, Hh), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        ch = max(i for i in range(len(CH)) if T0[i] <= t); a = lambda t0, t1, q=.3: max(0, min(1, (t - t0)/q, (t1 - t)/q))
        active = json.load(open(fn[:-4] + '.json')); ids = {i for i, _, _ in active}
        for i in [i for i in slot if i not in ids]: del slot[i]
        new = sorted((a_ for a_ in active if a_[0] not in slot), key=lambda q: q[2])
        for sd in (0, 1):                                   # new labels keep the height order of their targets, so leader lines do not cross
            grp = [q for q in new if (q[1] >= .5) == sd]; lo = 0
            for j, (i, x, y) in enumerate(grp):
                free = [r for r in range(len(rows)) if (sd, r) not in slot.values()]; ok = [r for r in free if r >= lo]; ok = ok[:max(1, len(ok) - (len(grp) - j - 1))]
                if ok: slot[i] = (sd, min(ok, key=lambda r: abs(rows[r] - y*Hh + 40*k))); lo = slot[i][1] + 1
        for i, x, y in new:
            if i not in slot:
                free = [(sd, r) for sd in (0, 1) for r in range(len(rows)) if (sd, r) not in slot.values()]
                if free: slot[i] = free[0]
        for i, x, y in active:
            if i not in slot: continue
            l = J['labels'][i]; sd, r = slot[i]; al = int(255*a(l['t0'], l['t1'])); tw = max(d.textlength(l['text'], fL), d.textlength(l['sub'], fS) if l['sub'] else 0); bw = tw + 36*k; bh = (110 if l['sub'] else 68)*k
            bx = 48*k if sd == 0 else W - 48*k - bw; by = rows[r] - bh/2
            px, py = min(max(x*W, 10), W - 10), min(max(y*Hh, 10), Hh - 10); sx = bx + bw if sd == 0 else bx
            d.line([(sx, rows[r]), (px, py)], fill=(*dark, al), width=round(3*k)); q = 7*k; d.ellipse([px - q, py - q, px + q, py + q], fill=(*accent, al), outline=(255, 255, 255, al), width=round(2*k))
            d.rounded_rectangle([bx, by, bx + bw, by + bh], 10*k, fill=(255, 255, 255, int(al*.94)), outline=(*dark, al), width=round(2*k))
            d.text((bx + 18*k, by + 7*k), l['text'], font=fL, fill=(*dark, al))
            if l['sub']: d.text((bx + 18*k, by + 58*k), l['sub'], font=fS, fill=(*mid, al))
        ti = CH[ch][0]; al = 255; tw = d.textlength(ti, fT)
        d.rounded_rectangle([W/2 - tw/2 - 34*k, 26*k, W/2 + tw/2 + 34*k, 110*k], 14*k, fill=(*dark, 235)); d.text((W/2 - tw/2, 30*k), ti, font=fT, fill=(255, 255, 255, 255))
        for n in J['notes']:
            if n['t0'] <= t < n['t1']:
                al = int(255*a(n['t0'], n['t1'])); tx = n['text']; tw = d.textlength(tx, fN); c = warn if n['warn'] else dark; up = 92*k if n['warn'] else 0
                d.rounded_rectangle([W/2 - tw/2 - 30*k, Hh - 112*k - up, W/2 + tw/2 + 30*k, Hh - 32*k - up], 12*k, fill=(*c, int(al*.94))); d.text((W/2 - tw/2, Hh - 105*k - up), tx, font=fN, fill=(255, 255, 255, al))
        im.paste(ov, (0, 0), ov)
        e = min(t - T0[ch], T0[ch + 1] - t); fade = min(1, (e + .04)/.28) if T0[ch] > 0 or t > .3 else 1
        if stills and f in STILL: im.save(os.path.join(stills, STILL[f] + '.png'))
        if fade < 1: im = Image.blend(Image.new('RGB', im.size, (205, 207, 211)), im, max(0, fade))
        if only: im.save(os.path.join(src, f"c{f:05d}.png"))
        if enc: enc.stdin.write(im.tobytes())
    if enc: enc.stdin.close(); assert enc.wait() == 0
STILLS = {T0[0] + 4.8: "step_0_all_parts", T0[1] + 17.8: "step_1_front_frame", T0[2] + 14.4: "step_2_right_temple", T0[2] + 20.4: "step_2b_right_battery", T0[2] + 26.6: "step_2c_right_closing",
          T0[3] + 4.4: "step_3_left_camera", T0[3] + 19.9: "step_3b_left_temple", T0[3] + 25.9: "step_3c_left_battery", T0[4] + 4.6: "step_4_hinges", T0[5] + 10.6: "step_5_open_and_fold", T0[6] + 2.8: "step_6_charging_port", T0[6] + 11: "step_6b_charging", T0[7] + 14.6: "step_7_power_on_and_use"}

if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if A and A[0] == 'frames':
        w, h = map(int, A[5].split('x')); render_frames(A[1], int(A[2]), int(A[3]), int(A[4]), (w, h), A[6])
        import bpy; open(os.path.join(A[1], 'labels.json'), 'w').write(bpy.data.texts["assembly_labels.json"].as_string())
    elif A and A[0] == 'compose': compose(A[1], A[2], A[3], int(A[4]) if len(A) > 4 else 1)
