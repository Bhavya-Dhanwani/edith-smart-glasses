"""All diagrams, drawn from the model data.  python docs/src/diagrams.py <dump folder>   (needs matplotlib, trimesh, scipy)"""
import sys, os, json, math, numpy as np, trimesh
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Wedge, Circle, Rectangle
from matplotlib.collections import PolyCollection
from matplotlib.path import Path
from matplotlib.patches import PathPatch
from scipy.spatial import ConvexHull
D = sys.argv[1]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'images', 'diagrams')
J = json.load(open(os.path.join(D, 'parts.json'))); K = J['params']; PARTS = J['parts']
plt.rcParams.update({'font.family': 'Segoe UI', 'font.size': 12})
INK, MID, TEAL, PALE, LINE = '#1e2630', '#56616d', '#1f6f78', '#e4efef', '#7d8896'
C = dict(BCLK='#1f6fd1', WS='#8a3fd1', SD='#1b9e5a', DIN='#0f9aa0', SCK='#c27d0e', MOSI='#d1407a', DC='#6b6f76', CSR='#a0522d', CSL='#556b2f', TX='#d1462f', RX='#e08a00',
         BAT='#8b1a1a', RAW='#8b1a1a', V3='#c8371e', MIC3='#e0662f', V5='#a3007d', GND='#111111', SPK='#6b6f76', ANT='#b08d1a')
PC = dict(xiao='#4a90e2', luckfox='#4cbf7a', camera='#e0584f', screen='#4cc3d0', battery='#f2d84a', speaker='#f08ab8', amp='#f0a03c', mic='#b573e0', boost='#4f9fb0', switch='#ffffff', macro='#a9acb8', antenna='#d8b83a', ffc='#efece0', mirror='#a8d8e0', optic='#dcecf5')

def fig(w, h, title, note=None):
    f = plt.figure(figsize=(w, h)); a = f.add_axes([.03, .07 if note else .03, .94, .83]); a.axis('off')
    f.text(.03, .945, title, size=20, weight='bold', color=INK)
    if note: f.text(.03, .025, note, size=12, color=INK)
    return f, a
def save(f, n): f.savefig(os.path.join(OUT, n + '.png'), dpi=130, facecolor='white'); plt.close(f); print(n)
def block(a, x, y, w, h, t, sub='', hot=False):
    a.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=1.2', fc=PALE if hot else 'white', ec=TEAL if hot else LINE, lw=2, zorder=3))
    a.text(x + w/2, y + h/2 + (2.0 if sub else 0), t, ha='center', va='center', weight='bold', color=INK, size=13, zorder=4)
    if sub: a.text(x + w/2, y + h/2 - 2.6, sub, ha='center', va='center', color=MID, size=11, zorder=4)
def arrow(a, pts, col=MID, lw=2.2, two=False):
    a.plot(*zip(*pts), color=col, lw=lw, solid_joinstyle='round', zorder=2)
    for p, q in ([(pts[-2], pts[-1])] + ([(pts[1], pts[0])] if two else [])): a.annotate('', q, p, arrowprops=dict(arrowstyle='-|>', color=col, lw=lw, shrinkA=0, shrinkB=0, mutation_scale=16), zorder=2)

def netlist(name, title, note, left, right, h=9.5, lw=26, rw=30, gap=46):
    """left: (title, [(pin, net)]); right: [(title, sub, [(pin, net, left pin or None, text)])]"""
    n = sum(len(r[2]) + 2.6 for r in right); f, a = fig(14, h, title, note); a.set_xlim(-1, lw + gap + rw + 1); a.set_ylim(-n - .5, .5)
    y = 0; end = {}
    pins = left[1]; lh = n - .8; step = (lh - 2.6)/len(pins); lp = {}
    a.add_patch(FancyBboxPatch((0, -lh), lw, lh, boxstyle='round,pad=0,rounding_size=.5', fc=PALE, ec=TEAL, lw=2)); a.text(lw/2, -1.2, left[0], ha='center', va='center', weight='bold', size=14, color=INK)
    for i, (p, net) in enumerate(pins): lp[p] = -2.4 - step*(i + .5); a.text(lw - 1.4, lp[p], p, ha='right', va='center', size=12, color=INK); a.plot([lw], [lp[p]], 'o', color=C[net], ms=8, zorder=5)
    x1 = lw + gap
    for t, sub, ps in right:
        hh = len(ps) + 1.8; a.add_patch(FancyBboxPatch((x1, y - hh), rw, hh, boxstyle='round,pad=0,rounding_size=.5', fc='white', ec=LINE, lw=2)); a.text(x1 + 1, y - .85, t, va='center', weight='bold', size=13, color=INK)
        if sub: a.text(x1 + rw - 1, y - .85, sub, va='center', ha='right', size=10.5, color=MID)
        for i, (p, net, src, txt) in enumerate(ps):
            q = y - 2 - i; a.text(x1 + 1.4, q, p, va='center', size=12, color=INK); a.plot([x1], [q], 'o', color=C[net], ms=8, zorder=5)
            if txt: a.text(x1 + rw - 1, q, txt, va='center', ha='right', size=10.5, color=MID)
            if src: a.add_patch(PathPatch(Path([(lw, lp[src]), (lw + gap*.45, lp[src]), (lw + gap*.55, q), (x1, q)], [1, 4, 4, 4]), fc='none', ec=C[net], lw=2.4, zorder=2))
        y -= hh + .8
    save(f, name)

# ---------------------------------------------------------------- 1 all wire routes, on the model
V = {}
for p in PARTS: V[p['name']] = [trimesh.load(os.path.join(D, f)) for f, _ in p['files']]
def draw(a, ax, prints=True, elec=True, only=None, lab=False, skip=()):
    if prints:
        for p in PARTS:
            if p['kind'] == 'print' and p['name'] not in skip:
                for m in V[p['name']]: a.add_collection(PolyCollection(m.triangles[:, :, ax], fc='#e9ecef', ec='#e9ecef', lw=.3, zorder=1))
                for m in V[p['name']]:
                    e = m.face_adjacency_edges[m.face_adjacency_angles > .6]; s = m.vertices[e][:, :, ax]; a.plot(np.r_['1', s[:, :, 0], np.full((len(s), 1), np.nan)].ravel(), np.r_['1', s[:, :, 1], np.full((len(s), 1), np.nan)].ravel(), color='#c3cad1', lw=.5, zorder=2)
    if elec:
        for p in PARTS:
            if p['kind'] in PC and p['kind'] not in ('optic',) and (only is None or p['group'] in only):
                for m in V[p['name']]:
                    q = m.vertices[:, ax]; h = q[ConvexHull(q + np.random.default_rng(0).normal(0, 1e-4, q.shape)).vertices]
                    a.add_patch(Polygon(h, fc=PC[p['kind']], ec='#5b6570', lw=.7, alpha=.8, zorder=3))
def wires(a, ax, side=None):
    for l, n, s, p in J['wires']:
        if side is None or s in side: p = np.array(p); a.plot(p[:, ax[0]], p[:, ax[1]], color=C[n.split()[0]], lw=1.1, zorder=5, solid_joinstyle='round')
f = plt.figure(figsize=(14, 13)); f.text(.03, .955, 'All wire routes', size=20, weight='bold', color=INK); f.text(.03, .02, f"{len(J['wires'])} routes. None passes through the plastic. Smallest gap in the hinges: 0.75 mm, at every angle from 0° to 90°.", size=12)
a = f.add_axes([.03, .06, .60, .86]); draw(a, [0, 1]); wires(a, [0, 1]); a.set_aspect('equal'); a.set_xlim(118, -106); a.set_ylim(198, -8); a.axis('off')      # seen from above the wearer's left is on the left; a.set_title('From above, front of the face at the top', size=13)
for t, x, y, ha in (('Right arm', -48, 100, ''), ('Left arm', 48, 100, '')): a.text(x, y, t, ha='center', size=13, color=MID)
a = f.add_axes([.67, .53, .31, .36]); draw(a, [1, 2], only=['R'], skip=[p['name'] for p in PARTS if p['name'].endswith('_L') or p['name'] == 'camera_cover']); wires(a, [1, 2], 'R'); a.set_aspect('equal'); a.autoscale(); a.axis('off'); a.set_title('Right arm from the side', size=13)
a = f.add_axes([.67, .13, .31, .36]); draw(a, [1, 2], only=['L'], skip=[p['name'] for p in PARTS if p['name'].endswith('_R')]); wires(a, [1, 2], 'L'); a.set_aspect('equal'); a.autoscale(); a.axis('off'); a.set_title('Left arm from the side', size=13)
save(f, 'wiring_overview')

# ---------------------------------------------------------------- 2 power
f, a = fig(14, 9.6, 'Power wiring', 'Set the MT3608 to 5.0 V before you connect the Luckfox. Join all grounds. Check the battery voltages match within 0.05 V before joining them.'); a.set_xlim(0, 140); a.set_ylim(6, 98)
block(a, 0, 56, 24, 13, 'Right battery', '3.7 V, 420 mAh'); block(a, 0, 34, 24, 13, 'Left battery', '3.7 V, 420 mAh, via hinges'); block(a, 34, 45, 20, 13, 'Main switch', 'right arm')
arrow(a, [(24, 62.5), (29, 62.5), (29, 53), (34, 53)], C['BAT'], two=True); arrow(a, [(24, 40.5), (29, 40.5), (29, 50), (34, 50)], C['BAT'], two=True)
block(a, 66, 60, 26, 14, 'XIAO ESP32-S3', 'BAT+ pad. Makes 3.3 V', True); block(a, 66, 35, 26, 13, 'Both amps', 'VIN, straight from battery'); block(a, 66, 10, 26, 14, 'MT3608', 'set to 5.0 V')
arrow(a, [(54, 53), (60, 53), (60, 67), (66, 67)], C['BAT'], two=True); arrow(a, [(54, 50), (60, 50), (60, 41.5), (66, 41.5)], C['BAT']); arrow(a, [(60, 41.5), (60, 17), (54, 17)], C['BAT']); block(a, 34, 10, 20, 14, 'Camera switch', 'left arm. OFF to charge', True); arrow(a, [(44, 10), (44, 7.5), (79, 7.5), (79, 10)], C['BAT'])
block(a, 106, 66, 32, 11, 'Both screens', 'VCC, RST, BL'); block(a, 106, 51, 32, 11, 'Mute switch', 'left arm'); block(a, 106, 34, 32, 11, 'Both mics', '3.3 V only when not muted'); block(a, 106, 10, 32, 14, 'Luckfox + camera', 'VBUS, 5.0 V')
arrow(a, [(92, 70), (106, 70)], C['V3']); arrow(a, [(92, 64), (99, 64), (99, 56.5), (106, 56.5)], C['V3']); arrow(a, [(122, 51), (122, 45)], C['MIC3']); arrow(a, [(92, 17), (106, 17)], C['V5'])
block(a, 66, 84, 26, 11, 'USB-C charger', 'under the right arm'); arrow(a, [(79, 84), (79, 74)], C['V5'])
a.text(31, 88, 'While charging, current runs backwards along the\ndark red lines, from XIAO BAT+ to both batteries.', ha='center', va='center', size=11, color=MID)
save(f, 'power_wiring')

# ---------------------------------------------------------------- 3 signals
f, a = fig(14, 9, 'Signal flow', 'Both amps and both mics share one I²S bus. The two boards talk over one serial link.'); a.set_xlim(0, 140); a.set_ylim(0, 76)
block(a, 54, 28, 32, 20, 'XIAO ESP32-S3', 'Wi-Fi, sound, screens', True)
block(a, 0, 56, 30, 13, 'Mic 1 and mic 2', 'left and right channel'); block(a, 0, 31.5, 30, 13, 'Phone or Wi-Fi', '2.4 GHz antenna'); block(a, 0, 7, 30, 13, 'SC3336 camera', '3 MP, 98.3°')
block(a, 110, 56, 30, 13, 'Two amps, two speakers', 'left and right'); block(a, 110, 31.5, 30, 13, 'Two screens', '128 × 128, one per eye'); block(a, 54, 5, 32, 13, 'Luckfox Pico Mini A', 'camera and video', True)
block(a, 110, 7, 30, 13, 'Your eye', 'macro lens, then 45° glass')
arrow(a, [(30, 62.5), (62, 62.5), (62, 48)], C['SD']); a.text(46, 64, 'I²S sound in  (D9, D0, D3)', ha='center', size=11, color=C['SD'])
arrow(a, [(78, 48), (78, 62.5), (110, 62.5)], C['DIN']); a.text(94, 64, 'I²S sound out  (D4, D0, D3)', ha='center', size=11, color=C['DIN'])
arrow(a, [(30, 38), (54, 38)], C['ANT'], two=True); a.text(42, 39.5, 'Wi-Fi', ha='center', size=11, color=C['ANT'])
arrow(a, [(86, 38), (110, 38)], C['MOSI']); a.text(98, 39.5, 'SPI  (D8, D10, D2)', ha='center', size=11, color=C['MOSI'])
arrow(a, [(70, 28), (70, 18)], C['TX'], two=True); a.text(71.5, 23, 'Serial  (D6 TX, D7 RX)', va='center', size=11, color=C['TX'])
arrow(a, [(30, 11.5), (54, 11.5)], MID); a.text(42, 13, 'CSI ribbon', ha='center', size=11, color=MID); arrow(a, [(125, 31.5), (125, 20)], '#2aa7b5'); a.text(126.5, 26, 'light', va='center', size=11, color='#2aa7b5')
save(f, 'signal_flow')

# ---------------------------------------------------------------- 4-6 pin by pin
netlist('wiring_right_arm', 'Right arm, pin by pin', 'Main switch OUT also goes to the left arm. Join every GND. Leave GAIN and the XIAO 5V pin empty.',
    ('XIAO ESP32-S3', [('D0', 'BCLK'), ('D3', 'WS'), ('D4', 'DIN'), ('D9', 'SD'), ('GND, BAT−', 'GND'), ('BAT+ pad', 'BAT')]),
    [('Right amp', 'MAX98357A', [('BCLK', 'BCLK', 'D0', ''), ('LRC', 'WS', 'D3', ''), ('DIN', 'DIN', 'D4', ''), ('GND', 'GND', 'GND, BAT−', ''), ('VIN', 'BAT', None, 'from main switch OUT'), ('SD', 'BAT', None, '330 kΩ: test, see report'), ('+ and −', 'SPK', None, 'to right speaker')]),
     ('Mic 2', 'INMP441', [('SCK', 'BCLK', 'D0', ''), ('WS', 'WS', 'D3', ''), ('SD', 'SD', 'D9', ''), ('GND', 'GND', 'GND, BAT−', ''), ('VDD and L/R', 'MIC3', None, 'from mute switch OUT')]),
     ('Main switch', 'SS-12D00', [('OUT', 'BAT', 'BAT+ pad', ''), ('IN', 'RAW', None, 'both batteries +')])])
netlist('wiring_left_arm', 'Left arm, pin by pin', 'The left column is the 11 wires that come through the left hinge.',
    ('From the left hinge', [('BCLK (D0)', 'BCLK'), ('WS (D3)', 'WS'), ('DIN (D4)', 'DIN'), ('Mic data (D9)', 'SD'), ('GND', 'GND'), ('3V3', 'V3'), ('Mic 3.3 V', 'MIC3'), ('TX (D6)', 'TX'), ('RX (D7)', 'RX'), ('Battery + after switch', 'BAT'), ('Battery + before switch', 'RAW')]),
    [('Left amp', 'MAX98357A', [('BCLK', 'BCLK', 'BCLK (D0)', ''), ('LRC', 'WS', 'WS (D3)', ''), ('DIN', 'DIN', 'DIN (D4)', ''), ('GND', 'GND', 'GND', ''), ('VIN and SD', 'BAT', 'Battery + after switch', '')]),
     ('Mic 1', 'INMP441', [('SCK', 'BCLK', 'BCLK (D0)', ''), ('WS', 'WS', 'WS (D3)', ''), ('SD', 'SD', 'Mic data (D9)', ''), ('GND and L/R', 'GND', 'GND', ''), ('VDD', 'MIC3', 'Mic 3.3 V', '')]),
     ('Mute switch', 'SS-12D00', [('IN', 'V3', '3V3', ''), ('OUT', 'MIC3', 'Mic 3.3 V', 'feeds both mics')]),
     ('Camera switch', 'SS-12D00', [('IN', 'BAT', 'Battery + after switch', ''), ('OUT', 'BAT', None, 'to MT3608 IN+')]),
     ('Luckfox Pico Mini A', '', [('RX', 'TX', 'TX (D6)', ''), ('TX', 'RX', 'RX (D7)', ''), ('VBUS', 'V5', None, 'from MT3608 OUT+, 5.0 V'), ('GND', 'GND', None, 'from MT3608 OUT−')]),
     ('MT3608', 'set to 5.0 V first', [('IN+', 'BAT', None, 'from camera switch OUT'), ('IN−', 'GND', 'GND', '')]),
     ('Left battery', '', [('+', 'RAW', 'Battery + before switch', ''), ('−', 'GND', 'GND', '')])], h=14)
netlist('wiring_front_screens', 'Front frame: the two screens', 'The text must be mirrored in the code, because the 45° glass flips it.',
    ('XIAO, through the right hinge', [('D1', 'CSR'), ('D8', 'SCK'), ('D10', 'MOSI'), ('D2', 'DC'), ('3V3', 'V3'), ('GND', 'GND'), ('D5', 'CSL')]),
    [(f'{s} screen', 'GC9107, 128 × 128', [('CS', c, d, ''), ('SCL', 'SCK', 'D8', ''), ('SDA', 'MOSI', 'D10', ''), ('DC', 'DC', 'D2', ''), ('VCC, RST, BL', 'V3', '3V3', ''), ('GND', 'GND', 'GND', '')]) for s, c, d in (('Right', 'CSR', 'D1'), ('Left', 'CSL', 'D5'))])

# ---------------------------------------------------------------- 7 hinge
R = [('SCK', 'Screen clock'), ('MOSI', 'Screen data'), ('DC', 'Screen DC'), ('CSR', 'Right screen CS'), ('CSL', 'Left screen CS'), ('V3', '3V3'), ('GND', 'GND'), ('BCLK', 'BCLK'), ('WS', 'WS'), ('DIN', 'Amp data'), ('SD', 'Mic data'), ('TX', 'TX'), ('RX', 'RX'), ('BAT', 'Battery + after switch'), ('RAW', 'Battery + before switch'), ('MIC3', 'Mic 3.3 V')]
Lh = [n for n, _ in R if n not in ('SCK', 'MOSI', 'DC', 'CSR', 'CSL')]; assert len(R) == 16 and len(Lh) == 11
f, a = fig(14, 9, 'Wires through the hinges: 16 right, 11 left', '30 AWG silicone wire, 0.6 mm. Opening 5.2 × 9.8 mm. Leave about 10 mm of slack in each arm.'); a.set_xlim(0, 140); a.set_ylim(-17.4, 1.2)
a.add_patch(Rectangle((44, -16.4), 5, 16.6, fc='#e9ecef', ec=LINE)); a.add_patch(Rectangle((91, -16.4), 5, 16.6, fc='#e9ecef', ec=LINE))
a.text(46.5, .5, 'Right hinge', ha='center', weight='bold'); a.text(93.5, .5, 'Left hinge', ha='center', weight='bold'); a.text(70, .5, 'Front frame', ha='center', color=MID); a.text(22, .5, 'Right arm', ha='center', color=MID); a.text(118, .5, 'Left arm', ha='center', color=MID)
for i, (n, t) in enumerate(R):
    y = -i - .5; far = 118 if n in Lh else 70; a.plot([32, far], [y, y], color=C[n], lw=3, zorder=3, solid_capstyle='round'); a.text(30.5, y, t, ha='right', va='center', color=INK)
    if far == 70: a.plot([70], [y], 's', color=C[n], ms=9, zorder=4); a.text(72, y, {'CSR': 'right screen', 'CSL': 'left screen'}.get(n, 'both screens'), va='center', color=MID, size=11)
    else: a.text(119.5, y, 'also to both screens' if n in ('V3', 'GND') else '', va='center', color=MID, size=11)
save(f, 'hinge_wires')

# ---------------------------------------------------------------- 8 pin map
f, a = fig(14, 8.6, 'XIAO ESP32-S3 pin map', 'All 11 data pins are used. Seen from the top, USB-C at the top.'); a.set_xlim(-70, 70); a.set_ylim(-9.2, 1.5)
a.add_patch(FancyBboxPatch((-16, -8.6), 32, 9, boxstyle='round,pad=0,rounding_size=.4', fc=PALE, ec=TEAL, lw=2)); a.add_patch(Rectangle((-6, -.2), 12, 1.1, fc='#b8bec6', ec=LINE)); a.text(0, .35, 'USB-C', ha='center', va='center', size=10); a.text(0, -4.3, 'XIAO\nESP32-S3', ha='center', va='center', weight='bold', size=15, color=INK)
lft = [('D0', 'BCLK', 'I²S clock: amps and mics'), ('D1', 'CSR', 'Right screen CS'), ('D2', 'DC', 'Screens DC'), ('D3', 'WS', 'I²S word select: amps and mics'), ('D4', 'DIN', 'Sound out to both amps'), ('D5', 'CSL', 'Left screen CS'), ('D6 / TX', 'TX', 'Luckfox RX')]
rgt = [('5V', None, 'not connected'), ('GND', 'GND', 'All grounds'), ('3V3', 'V3', 'Screens and mute switch'), ('D10', 'MOSI', 'Screens SDA'), ('D9', 'SD', 'Sound in from both mics'), ('D8', 'SCK', 'Screens SCL'), ('D7 / RX', 'RX', 'Luckfox TX')]
for s, L in ((-1, lft), (1, rgt)):
    for i, (p, n, t) in enumerate(L):
        y = -1.3 - i*1.02; c = C[n] if n else '#c3cad1'; a.plot([s*16, s*26], [y, y], color=c, lw=3); a.plot([s*16], [y], 'o', color=c, ms=10, zorder=5); a.text(s*14.3, y, p, ha='left' if s < 0 else 'right', va='center', weight='bold', color=INK); a.text(s*27.5, y, t, ha='right' if s < 0 else 'left', va='center', color=INK if n else MID)
a.text(0, -8.2, 'underneath: BAT+ and BAT−', ha='center', size=10.5, color=MID)
save(f, 'xiao_pin_map')

# ---------------------------------------------------------------- 9 HUD optics, true scale
f, a = fig(14, 9.4, 'HUD optics, right eye, from above', f"Drawn to scale. Lens-to-screen is set to {K['LENS_SCREEN']:.0f} mm. This is a guess until you measure your macro lens's focal length.")
ex, hy, mx, sx = K['EYE_X'], K['HUD_Y'], K['MACRO_X'], K['SCREEN_X']; g = K['MIRROR']/2*math.sqrt(.5); cor = hy + K['CORNEA_GAP']
a.set_xlim(-2, 100); a.set_ylim(57, -9); a.set_aspect('equal')
lens = np.array(J['lens']); w = math.radians(K['WRAP']); a.plot([ex - 21.9*math.cos(w), ex + 21.9*math.cos(w)], [K['LENS_Y'] - 21.9*math.sin(w), K['LENS_Y'] + 21.9*math.sin(w)], color='#9cc4dd', lw=9, alpha=.7, solid_capstyle='butt'); a.text(8, 0, 'Optician lens', color='#4b87a8', ha='center')
a.plot([ex - g, ex + g], [hy + g, hy - g], color='#2aa7b5', lw=4); a.text(ex - g - 1, hy + g + 1.5, 'Cover glass, 45°', ha='right', color='#1a7f8b')
a.add_patch(Rectangle((mx - K['RING_T']/2, hy - K['RING_D']/2), K['RING_T'], K['RING_D'], fc='#c9ccd6', ec=LINE)); a.add_patch(Rectangle((mx - 1.4, hy - K['GLASS_D']/2), 2.8, K['GLASS_D'], fc='#dff1fa', ec=LINE)); a.text(mx, hy - 14, 'Macro lens', ha='center')
a.add_patch(Rectangle((sx, hy - K['SCR_W']/2), K['SCR_T'], K['SCR_W'], fc='#4cc3d0', ec=LINE)); a.text(sx + 5, hy - 5, 'Screen', va='center')
for o in (-5.5, 0, 5.5): a.plot([sx, ex + o], [hy + o*-1, hy - o], color='#e0584f', lw=1.6); arrow(a, [(ex + o, hy - o), (ex + o, cor + 1)], '#e0584f', 1.6)
a.add_patch(Circle((ex, cor + 12), 12, fc='#fbfbfb', ec=LINE, lw=1.6)); a.add_patch(Circle((ex, cor + 3.2), 3.0, fc='#4a6d8c', ec='none')); a.text(ex + 14, cor + 14, 'Your eye', va='center')
def dim(x0, y0, x1, y1, t, dx=0, dy=0): a.annotate('', (x1, y1), (x0, y0), arrowprops=dict(arrowstyle='<->', color=INK, lw=1.2, shrinkA=0, shrinkB=0)); a.text((x0 + x1)/2 + dx, (y0 + y1)/2 + dy, t, ha='center', va='center', size=11.5, bbox=dict(fc='white', ec='none', pad=1))
dim(mx, 33, sx, 33, f'{sx - mx:.0f} mm', 0, 2.6); dim(ex, 33 - 0, mx, 33, f'{mx - ex:.1f} mm', 6, 2.6); dim(ex + 16, hy + 1, ex + 16, cor, f'{cor - hy:.0f} mm', 5.5, 1.5)
a.text(sx + 6, hy + 2, f"lit area {K['SCR_ACT']} mm", size=11, color=MID); save(f, 'hud_optics')

# ---------------------------------------------------------------- 10 camera view
f, a = fig(12, 11, 'Camera view from above', f"{K['CAM_FOV']}° is Waveshare's published view angle. No printed part is inside it when the arms are open.")
draw(a, [0, 1], elec=True); h = math.radians(K['CAM_FOV']/2); r = 150; cx, cy = K['CAM_X'], K['CAM_FY']; th = np.linspace(-h, h, 60)
a.add_patch(Polygon([(cx, cy)] + [(cx + r*math.sin(t), cy - r*math.cos(t)) for t in th], fc='#7fb2ea', ec='#3b7dc4', alpha=.33, lw=1.5, zorder=4)); a.text(cx, cy - 95, f"{K['CAM_FOV']}°", ha='center', size=20, weight='bold', color='#2b5f98', zorder=6)
a.annotate('Camera', (cx + 4, cy + 10), (cx + 42, cy + 34), arrowprops=dict(arrowstyle='-', color=MID), va='center'); a.set_aspect('equal'); a.set_xlim(210, -108); a.set_ylim(200, -165); save(f, 'camera_view')

# ---------------------------------------------------------------- 11 balance
M = sum(p['mass'] for p in PARTS); com = sum(np.array(p['com'])*p['mass'] for p in PARTS)/M
NOSE_Y = 20.0; EAR_Y = K['Y_BEND']; ear = M*(com[1] - NOSE_Y)/(EAR_Y - NOSE_Y); nose = M - ear; dl = M*com[0]/K['HEAD_X']; el, er = (ear + dl)/2, (ear - dl)/2
json.dump(dict(mass=M, com=list(com), nose=nose, ear_l=el, ear_r=er, nose_y=NOSE_Y, ear_y=EAR_Y), open(os.path.join(D, 'balance.json'), 'w'))
f, a = fig(12, 11, 'Balance, from above', f"Total {M:.0f} g without wires. Assumes the glasses rest on the nose {NOSE_Y:.0f} mm behind the front, and on both ears where the arms bend.")
draw(a, [0, 1]); a.plot([0, 0], [-12, 195], ls='--', color='#9aa3ad', lw=1.2, zorder=4)
for x, y, m, t in ((0, NOSE_Y, nose, 'Nose'), (K['HEAD_X'], EAR_Y, el, 'Left ear'), (-K['HEAD_X'], EAR_Y, er, 'Right ear')):
    a.add_patch(Circle((x, y), 3 + math.sqrt(m), fc=TEAL, ec='white', lw=2, alpha=.85, zorder=6)); a.text(x + (0 if x == 0 else -20 if x > 0 else 20), y + (24 if x == 0 else 0), f'{t}\n{m:.0f} g', ha='center', va='center', size=14, weight='bold', color=INK, zorder=7, bbox=dict(fc='white', ec='none', alpha=.85, pad=2))
a.plot(*com[:2], marker='X', ms=20, color='#d1462f', mec='white', zorder=8); a.annotate(f'Centre of mass\n{com[0]:.0f} mm to the left', com[:2], (com[0] + 2, com[1] + 24), ha='center', va='center', color='#d1462f', weight='bold', size=13, arrowprops=dict(arrowstyle='-', color='#d1462f'))
a.set_aspect('equal'); a.set_xlim(112, -112); a.set_ylim(200, -15); save(f, 'balance')
print('BAL', round(M, 1), com.round(1), round(nose), round(el), round(er))
