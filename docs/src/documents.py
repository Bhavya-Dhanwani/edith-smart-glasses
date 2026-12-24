"""Writes the PDF report, analysis.md, BOM_printed.md and PRINT_NOTES.md from the model data.
python docs/src/documents.py <dump folder>     (needs Pillow and Microsoft Edge; run diagrams.py first)"""
import sys, os, json, subprocess, html, io, base64
from PIL import Image
D = sys.argv[1]; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); R = lambda *p: os.path.join(ROOT, *p)
J = json.load(open(os.path.join(D, 'parts.json'))); K = J['params']; B = json.load(open(os.path.join(D, 'balance.json'))); C = json.load(open(R('blender', 'checks.json'))); W = C['weight']; assert C['PASS']
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

# ---------------------------------------------------------------- sums
CAP, USABLE, VB, EFF = 840, .9, 3.7, .9                     # two 420 mAh in parallel; the 90% figures are assumptions
luck = lambda ma5: ma5*5.1/EFF/VB                           # mA at 5.1 V -> mA from the battery
load = [("XIAO, Wi-Fi on", 100, 100, "Seeed wiki"), ("Luckfox with camera", luck(175), luck(215), "175 to 215 mA at 5.1 V, measured by a user on a Pico Mini B; boost efficiency assumed 90%"),
        ("Two screens with backlight", 2*38, 2*70, "Waveshare panel sheet: 8 to 10 mA, plus 30 to 60 mA for the backlight"), ("Two amps, silent", 5, 5, "2.4 mA each, Analog Devices"), ("Two mics", 3, 3, "Estimate")]
lo, hi = sum(l[1] for l in load), sum(l[2] for l in load); H = lambda ma: CAP*USABLE/ma
nl, nh = lo - luck(175) + luck(44), hi - luck(215) + luck(44)           # camera not running, Luckfox idle
CH = 100
P = {'front_body': ("Front body", "Lens rims, HUD pockets, wire channel, hinge posts", "Split side down", "Yes: under the raised side and the hinge posts"), 'front_face': ("Front face", "Snap-on front, 6 hooks", "Front down", "No"),
     'temple_L': ("Left arm", "Boards, mute and camera switches, camera bump", "Top down", "Yes: inside the arm and under the far hinge arm"), 'plate_L': ("Left inner plate", "Speaker, battery pod, 6 hooks", "Flat", "No"), 'pod_cover_L': ("Left battery cover", "4 hooks", "Flat", "No"),
     'camera_cover': ("Camera cover", "Closes the bump from below, 4 hooks", "Flat", "No"), 'temple_R': ("Right arm", "XIAO, amp, mic 2, main switch", "Outer side down", "Yes: a little, under the hinge arms"), 'plate_R': ("Right inner plate", "Speaker, battery pod, 6 hooks", "Flat", "No"), 'pod_cover_R': ("Right battery cover", "4 hooks", "Flat", "No")}
FITS = {'front_body': "front face, both arms", 'front_face': "front body", 'temple_L': "front body, left plate, camera cover", 'plate_L': "left arm, left battery cover", 'pod_cover_L': "left plate", 'camera_cover': "left arm", 'temple_R': "front body, right plate", 'plate_R': "right arm, right battery cover", 'pod_cover_R': "right plate"}
def stl(k):
    import struct
    b = open(R('print', k + '.stl'), 'rb').read(); n = struct.unpack('<I', b[80:84])[0]; vol = 0; lo_, hi_ = [1e9]*3, [-1e9]*3
    for i in range(n):
        v = struct.unpack('<9f', b[96 + 50*i:132 + 50*i]); a, c, d = v[:3], v[3:6], v[6:]
        vol += (a[0]*(c[1]*d[2] - c[2]*d[1]) - a[1]*(c[0]*d[2] - c[2]*d[0]) + a[2]*(c[0]*d[1] - c[1]*d[0]))/6
        for q in (a, c, d):
            for j in range(3): lo_[j] = min(lo_[j], q[j]); hi_[j] = max(hi_[j], q[j])
    return " × ".join(f"{h - l:.1f}" for l, h in zip(lo_, hi_)), vol
S = {k: stl(k) for k in [*P, 'fit_gauge', 'test_hinge', 'test_hook']}; g = lambda k: S[k][1]*K['PETG']
FLOW = 3.5                                                  # mm3/s, my assumption for 0.14 mm layers
def tm(k): m = S[k][1]/FLOW/60; return f"{int(m//60)} h {int(m%60)} min" if m >= 60 else f"{m:.0f} min"
tot = sum(g(k) for k in P); TH = sum(S[k][1] for k in P)/FLOW/3600; assert abs(tot - W['print_total']) < .3

checks = [("Electronic parts against printed parts, open and folding", "0 collisions"), ("Electronic parts against each other", "0 collisions"), ("Printed parts against each other, 0° to 90° in 5° steps", f"0 collisions. The hinge click bump touches on purpose ({C['detent_rub']:.2f} mm³)"),
          (f"Camera view of {K['CAM_FOV']}°, arms open", "Clear"), ("Light path: screen, macro lens, cover glass, eye", "Clear on both sides"), ("Hinge wires, every 5° from 0° to 90°", f"Never pinched. Smallest gap {C['wires']['hinge_min_gap']} mm"), ("Wires inside the front and arms", "Clear of the plastic"),
          ("All 9 meshes closed, one piece each, no self-intersections", "0 problems"), ("Walls of at least 1.2 mm", "Met, except the snap hooks (1.0 mm, as you asked)")]
fails = [("Fold to 95°", "Stops at 90°, or the arms hit the display housings"), ("Printed weight of 100 g or less", f"{tot:.0f} g before supports"), ("Equal weight left and right", f"Left arm {W['left_arm']:.0f} g, right arm {W['right_arm']:.0f} g"), ("Looks like normal glasses", "No. The camera bump is large and the front is thick"),
         ("Charges while the camera runs", f"No. Turn the camera switch off. The Luckfox uses {luck(175):.0f} to {luck(215):.0f} mA and the charger gives about {CH} mA"), ("Main switch rated for the current", f"Too close. {lo:.0f} to {hi:.0f} mA before any sound, and the switch is rated for 500 mA")]
SRC = [("XIAO sizes", "Seeed datasheet", "https://files.seeedstudio.com/wiki/XIAO/Seeed_Studio_XIAO_ESP32-S3_Series_Datasheet-26.11.3.pdf"), ("XIAO current and charging", "Seeed wiki", "https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/"), ("SC3336 camera", "Waveshare", "https://www.waveshare.com/sc3336-3mp-camera-b.htm"), ("Luckfox board", "Waveshare", "https://www.waveshare.com/luckfox-pico-min.htm"),
       ("Luckfox current, user measurements", "GitHub, themrleon", "https://github.com/themrleon/luckfox-pico-mini-b"), ("Screen module", "Waveshare", "https://www.waveshare.com/0.85inch-lcd-module.htm"), ("Screen current", "Waveshare panel sheet", "https://files.waveshare.com/wiki/1.83inch_Touch_LCD_Module/0.85inch_LCD.pdf"),
       ("Amp current", "Analog Devices", "https://www.analog.com/en/products/max98357a.html"), ("Amp channel pin", "Adafruit", "https://learn.adafruit.com/adafruit-max98357-i2s-class-d-mono-amp/pinouts"), ("Slide switch, 0.5 A at 50 V DC", "Jianfu spec sheet", "https://akizukidenshi.com/goodsaffix/SS-12D00-G5_spec.pdf"),
       ("Cover glass, 18 × 18 mm", "Fisher Scientific", "https://www.fishersci.com/shop/products/glass-microscope-slides-coverslips/S13604"), ("Hook formula", "Fictiv", "https://www.fictiv.com/articles/how-to-design-snap-fit-components"), ("Ray-Ban Meta weight, 48 to 52 g", "Android Central", "https://www.androidcentral.com/apps-software/meta/ray-ban-meta-smart-glasses-gen-2-vs-gen-1")]
BUY = [("Seeed XIAO ESP32-S3", 1, "xiao", K['XIAO'], "yes"), ("2.4 GHz antenna, U.FL", 1, "antenna", K['ANT'], "no"), ("Luckfox Pico Mini A", 1, "luckfox", K['LUCK'], "length and width"), ("SC3336 3MP Camera (B)", 1, "camera", (K['CAM_W'], K['CAM_H'], K['CAM_LEN']), "yes"), ("0.85 inch screen, GC9107", 2, "screen", (K['SCR_W'], K['SCR_H'], K['SCR_T']), "yours is generic"),
       ("INMP441 mic", 2, "mic", (f"Ø{K['MIC_D']:g}", K['MIC_T']), "no"), ("MAX98357A amp", 2, "amp", K['AMP'], "no"), ("Speaker, 8 Ω 1 W", 2, "speaker", K['SPK'], "no"), ("LiPo 602040, 420 mAh", 2, "battery", K['BAT'], "no"), ("MT3608 boost module", 1, "boost", K['BOOST'], "no"), ("SS-12D00 slide switch", 3, "switch", K['SW'], "no"),
       ("Macro lens in its ring", 2, "macro", (f"Ø{K['RING_D']:g}", K['RING_T']), "no"), ("Cover glass", 2, "mirror", (K['MIRROR'], K['MIRROR'], K['MIRROR_T']), "yes"), ("Optician lens", 2, "optic", (K['LENS_W'], K['LENS_H'], K['LENS_T']), "cut to the template")]
dims = lambda t: " × ".join(x if isinstance(x, str) else f"{x:g}" for x in t)

# ---------------------------------------------------------------- markdown files
def md(rows, head): return "| " + " | ".join(head) + " |\n|" + "---|"*len(head) + "\n" + "".join("| " + " | ".join(str(c) for c in r) + " |\n" for r in rows)
def put(p, s): open(R(*p.split('/')), 'w', encoding='utf8', newline='\n').write(s); print(p)
loadrows = [(n, f"{a:.0f}" if round(a) == round(b) else f"{a:.0f} to {b:.0f}", s) for n, a, b, s in load] + [("**Total, silent**", f"**{lo:.0f} to {hi:.0f}**", "Speakers and Wi-Fi bursts add to this")]
massrows = [("Front", f"{W['electronics']['F']:.1f}", f"{W['front'] - W['electronics']['F']:.1f}", f"{W['front']:.1f}"), ("Left arm", f"{W['electronics']['L']:.1f}", f"{W['left_arm'] - W['electronics']['L']:.1f}", f"{W['left_arm']:.1f}"), ("Right arm", f"{W['electronics']['R']:.1f}", f"{W['right_arm'] - W['electronics']['R']:.1f}", f"{W['right_arm']:.1f}"), ("Wires", "", "", f"{W['wires']:.1f}"), ("**Whole glasses**", "", f"**{tot:.1f}**", f"**{W['total']:.1f}**")]
put('report/analysis.md', f"""# Analysis

The numbers come from the check run of `blender/build_edith.py`. Lengths are mm. x is the wearer's left, y goes from the front face to the ears, z is up. Nothing has been printed or measured on a real part.

## Checks that pass
{md(checks, ("Check", "Result"))}
## Targets that are not met
{md(fails, ("Target", "Result"))}
## Overall size
{C['overall'][0]} wide, {C['overall'][1]} deep, {C['overall'][2]} high, open. Each arm is 12.0 thick and 24.8 high. The battery pods are 9.8 thick.

## Weight, grams
{md(massrows, ("Group", "Electronics and lenses", "Print", "Total"))}
Published weights: XIAO, antenna, camera, battery and MT3608. The other bought parts are estimates.

## Balance
Centre of mass: {B['com'][0]:.1f} to the left, {B['com'][1]:.1f} behind the front, {-B['com'][2]:.1f} below the lens centre line.

{md([("Nose", f"{B['nose']:.0f}"), ("Left ear", f"{B['ear_l']:.0f}"), ("Right ear", f"{B['ear_r']:.0f}")], ("Rests on", "Grams"))}
This assumes the nose carries weight {B['nose_y']:.0f} behind the front and the ears where the arms bend ({B['ear_y']:.1f}). Wires are left out.

## Battery current, all on
{md(loadrows, ("Load", "mA from the battery", "Source"))}
| State | Run time |
|---|---|
| Everything on, camera streaming | {H(hi):.1f} to {H(lo):.1f} hours |
| Luckfox on but no camera running | {H(nh):.1f} to {H(nl):.1f} hours |

Uses 840 mAh, 90% of it usable. These are estimates. Measure the real current with a multimeter in series with the battery.

## Charging
- The XIAO charges at about {CH} mA, so 840 mAh takes about 8 to 9 hours with the main switch on and the camera switch off.
- The Luckfox is on the same line through the MT3608. It takes {luck(175):.0f} to {luck(215):.0f} mA from the batteries, more than the charger gives. **If the camera switch is left on, the batteries drain while plugged in.**
- The camera switch is on top of the left arm, behind the mute switch. It sits in the wire to MT3608 IN+ and carries only the Luckfox current, below its 500 mA rating.
- With it off, the glasses also run without the camera for roughly {H(hi - luck(215)):.0f} to {H(lo - luck(175)):.0f} hours.

## Snap hooks
Bending strain {1.5*K['HOOK_T']*K['HOOK_O']/K['HOOK_L']**2*100:.1f}% (1.5 × thickness × overhang ÷ length²). Print the hook test before the full set.
""")
put('docs/BOM_printed.md', f"""# Printed parts

9 parts, all matte black PETG, {tot:.0f} g before supports.

{md([(P[k][0], f"[{k}.stl](../print/{k}.stl)", 1, S[k][0], f"{g(k):.1f}", FITS[k], P[k][1]) for k in P], ("Part", "File", "Qty", "Size as printed, mm", "Grams", "Snaps to", "Job"))}
## Print these first
{md([("Fit gauge", "[fit_gauge.stl](../print/fit_gauge.stl)", S['fit_gauge'][0], f"{g('fit_gauge'):.1f}", "Shows whether your real parts match the sizes in the model"), ("Hinge test", "[test_hinge.stl](../print/test_hinge.stl)", S['test_hinge'][0], f"{g('test_hinge'):.1f}", "Click and swing of the hinge"), ("Hook test", "[test_hook.stl](../print/test_hook.stl)", S['test_hook'][0], f"{g('test_hook'):.1f}", "Snap force and opening")], ("Part", "File", "Size, mm", "Grams", "Tests"))}
Pictures of every part are in [blender/renders](../blender/renders), named `part_...png`.
""")
put('print/PRINT_NOTES.md', f"""# Print notes

1. Print `fit_gauge.stl`, `test_hinge.stl` and `test_hook.stl` first. Together they are about {g('fit_gauge') + g('test_hinge') + g('test_hook'):.0f} g.
2. Push each real part through its window in the gauge. It should drop through with a little play. Then slide its thickest point into its slot on the lower edge.
3. If a part does not fit, or is very loose, measure it with calipers. Correct the number in `blender/parts_dimensions.yaml` and rebuild.
4. Try the hinge and the hooks. Too tight: raise `CLR` (hinge) or `FIT` (hooks) by 0.05 and rebuild.
5. Then print the 9 parts.

The gauge cannot check the macro lens focal length. Do the test in the report first, because it changes the width of the front.

## Settings
- PETG, matte black. Not PLA: the hooks would crack.
- 0.4 mm nozzle, 0.12 to 0.16 mm layers, 4 walls, 30% gyroid.
- The STL files already lie the right way. Do not rotate them. Units are millimetres.
- Largest part: {S['front_body'][0]} mm, so a 180 × 180 mm bed is enough.
- Remove all support from the lens groove, the wire channel and the hinge sockets.

## The 9 parts: {tot:.0f} g, about {TH:.0f} hours before supports
{md([(P[k][0], f"`{k}.stl`", P[k][2], P[k][3], f"{g(k):.1f}", tm(k)) for k in P], ("Part", "File", "Lies on", "Supports", "Grams", "Time"))}
Times are rough. They use the volume and {FLOW} mm³ per second, without supports or travel. Trust your slicer or print service instead.

## Test pieces
{md([(k, f"{g(k):.1f}", tm(k), "Labels up" if k == 'fit_gauge' else "As it lies in the file", "No" if k != 'test_hinge' else "Yes: a little, under the hinge arms") for k in ('fit_gauge', 'test_hinge', 'test_hook')], ("File", "Grams", "Time", "Lies on", "Supports"))}""")

# ---------------------------------------------------------------- PDF
def img(p, w=1500, cls=''):
    im = Image.open(R(*p.split('/'))).convert('RGB'); 
    if '/diagrams/' in p:                                   # cut the empty border, so the drawing is as large as the page allows
        from PIL import ImageChops; q = ImageChops.difference(im, Image.new('RGB', im.size, 'white')).getbbox(); im = im.crop((max(0, q[0] - 10), max(0, q[1] - 10), q[2] + 10, q[3] + 10))
    im.thumbnail((w, w)); b = io.BytesIO(); im.save(b, 'JPEG', quality=88); return f'<img class="{cls}" src="data:image/jpeg;base64,{base64.b64encode(b.getvalue()).decode()}">'
bold = lambda s: __import__('re').sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', html.escape(str(s)))
def tab(rows, head, cls=''): return f'<table class="{cls}"><thead><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{bold(c)}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table>"
def page(t, *b): return f'<section><h1>{t}</h1>' + "".join(b) + '</section>'
fg = lambda p, c, w=1500, cls='': f'<figure class="{cls}">{img(p, w)}<figcaption>{c}</figcaption></figure>'
pr = lambda s: f'<p>{s}</p>'; ul = lambda *x: "<ul>" + "".join(f"<li>{i}</li>" for i in x) + "</ul>"; ol = lambda *x: "<ol>" + "".join(f"<li>{i}</li>" for i in x) + "</ol>"
two = lambda *x: '<div class="two">' + "".join(x) + '</div>'; r_ = 'blender/renders/'; d_ = 'images/diagrams/'; s_ = 'assembly/'
lens = J['lens']; xs, ys = [p[0] for p in lens], [p[1] for p in lens]
def outline(mir): sg = -1 if mir else 1; return f'<svg width="60mm" height="44mm" viewBox="-30 -22 60 44"><path d="M' + "L".join(f"{sg*x:.3f},{-y:.3f}" for x, y in lens) + 'Z" fill="none" stroke="#111" stroke-width=".2"/><path d="M-3,0H3M0,-3V3" stroke="#111" stroke-width=".15"/><text x="0" y="9" font-size="3.4" text-anchor="middle">' + ("Right" if mir else "Left") + ' lens</text><text x="0" y="13.4" font-size="2.4" text-anchor="middle">seen from the front</text></svg>'
body = [
 f'<section class="cover"><div class="kick">Design report, December 2026</div><div class="title">EDITH smart glasses</div><div class="sub">A camera, two displays, sound and Wi-Fi in a 3D-printed frame that clicks together without screws.</div>{img(r_ + "02_perspective.png", 1800)}<div class="facts">' + "".join(f"<div><b>{a}</b><span>{b}</span></div>" for a, b in ((f"{W['total']:.0f} g", "total weight"), ("12 mm", "arm thickness"), ("9", "printed parts"), (f"{H(hi):.1f} to {H(lo):.1f} h", "estimated run time"))) + '</div></section>',
 page("Summary", pr("The glasses are designed, checked on the computer and ready for a first test print. Every part fits, the arms fold and no wire is pinched. Nothing has been printed yet, so the snap fits and hinges are untested."),
  "<h2>Decide or fix before you build</h2>", ol(
   f"<b>Turn the camera switch off to charge.</b> The Luckfox takes more current ({luck(175):.0f} to {luck(215):.0f} mA) than the XIAO charges with (about {CH} mA), so the batteries drain if it is on.",
   f"<b>The main switch is too small for comfort.</b> All the current goes through it: {lo:.0f} to {hi:.0f} mA before any sound. It is rated for 500 mA. Use one rated for 1 A or more.",
   f"<b>Measure your parts.</b> Many sizes are assumptions. The fit gauge finds the wrong ones for about {g('fit_gauge'):.0f} g of plastic.",
   "<b>Measure the macro lens focal length.</b> It sets how far the screen sits from the lens. If it is wrong, the text is blurred.",
   "<b>Check the right amp's resistor.</b> The plan sends it to GND. VIN is more likely to be right.",
   "<b>Protect your eyes.</b> The cover glass is 0.15 mm thin and 15 mm from your eye. Cover it with clear film, or use thin clear plastic."),
  "<h2>What it does not do yet</h2>", tab(fails, ("Target", "Result"))),
 page("How it looks", fg(r_ + "01_front.png", f"From the front. The bump on the wearer's left is the camera. Open: {C['overall'][0]} mm wide, {C['overall'][1]} mm deep, {C['overall'][2]} mm high."), two(fg(r_ + "04_side_left.png", "Left side", 1000), fg(r_ + "05_side_right.png", "Right side", 1000)), two(fg(r_ + "03_top.png", "From above", 1000), fg(r_ + "06_back.png", "From behind", 1000))),
 page("Folding", two(fg(r_ + "07_folded.png", "Folded, from the front", 1000), fg(r_ + "08_folded_back.png", "Folded, from behind", 1000)), pr("Fold the <b>left</b> arm first, then the <b>right</b> arm on top. To open, move the right arm first. The right hinge sits about 13 mm further back, so that one arm can lie on the other. A small bump in each hinge holds the arm open."), two(fg(r_ + "18_hinge_wires_open.png", "Right hinge open, see-through", 1000), fg(r_ + "19_hinge_wires_folded.png", "Right hinge folded", 1000)), pr(f"The wires pass through the open middle of the hinge, so they bend but do not stretch. The smallest gap to the plastic is {C['wires']['hinge_min_gap']} mm.")),
 page("Everything inside", fg(r_ + "11_exploded.png", "All parts pulled apart"), fg(r_ + "09_see_through.png", "The same parts in place, with see-through plastic")),
 page("Inside the left arm", fg(r_ + "13_cutaway_left_boards.png", "Boards: camera, Luckfox, MT3608, amp, mic 1, the mute switch and the camera switch"), fg(r_ + "12_cutaway_left_temple.png", "With the speaker and battery in place")),
 page("Inside the right arm", fg(r_ + "15_cutaway_right_boards.png", "Boards: antenna, mic 2, XIAO, amp and the main switch"), fg(r_ + "14_cutaway_right_temple.png", "With the speaker and battery in place")),
 page("Inside the front", fg(r_ + "16_cutaway_front.png", "Front face removed"), fg(r_ + "17_cutaway_front_detail.png", "One display: screen, macro lens and 45° cover glass")),
 page("Where things sit, and why", tab([("Batteries", "In a pod behind each ear", "It is the only way to get 12 mm arms. It also breaks your rule of a thin part behind the ear"), ("Camera", "Left, just behind the hinge", "Your choice. Its ribbon never crosses a hinge, and the front does not block its view"), ("XIAO", "Right arm, USB-C facing down", "The battery pod now blocks the back end of the arm"), ("Antenna", "Outer wall, right arm", "Away from your head and from metal"), ("Mic 1", "Top of the camera bump", "The only place wide enough to lie flat"), ("Mic 2", "Outer wall, right arm", "14 mm wide, so it cannot lie flat in a 12 mm arm"), ("Speakers", "Inner side, in front of the ear", "They face the ear through a grille"), ("Switch levers", "Top edge of each arm. On the left, mute is in front and camera is behind", "Easy to reach while wearing"), ("microSD and MT3608 trim screw", "Inside the left arm", "Take the inner plate off to reach them")], ("Part", "Place", "Reason")), "<h2>Gaps and walls</h2>", tab([("General walls", K['WALL']), ("Hinge knuckles", K['KNUCKLE']), ("Around each part, each side", K['CLR']), ("Hinge moving faces", K['CLR']), ("Snap fits", K['FIT']), ("Hooks: length, thickness, overhang", f"{K['HOOK_L']:g}, {K['HOOK_T']:g}, {K['HOOK_O']:g}")], ("", "mm"))),
 page("Printed parts", tab([(P[k][0], S[k][0], f"{g(k):.1f}", P[k][1]) for k in P] + [("**Total**", "", f"**{tot:.1f}**", "Before supports")], ("Part", "Size as printed, mm", "Grams", "Job")), '<div class="three">' + "".join(fg(r_ + f"part_{k}.png", P[k][0], 700) for k in P) + '</div>'),
 page("Bought parts", tab([(n, q, dims(s), f"{K['WEIGHT'][k]:g}", c) for n, q, k, s, c in BUY], ("Part", "Qty", "Size in the model, mm", "Grams each", "Size confirmed")), pr("“Yes” means the size is on the maker's page. It does not mean your part was measured. The others are typical sizes for generic modules, so check them with the fit gauge."), pr("You also need 30 AWG silicone wire in different colours, UV glue or clear nail polish, thin foam tape, and one 330 kΩ resistor. For the main switch, look for one rated for at least 1 A, and check its size against the model before you print.")),
 page("The display", fg(d_ + "hud_optics.png", "Light leaves the screen, passes the macro lens, and reflects off the 45° glass into your eye"), ul("The glass is clear, so you see the text and the world behind it. Plain glass reflects only about a tenth of the light, so expect the text to be faint in daylight.", "The text must be mirrored in the code, because the glass flips it.", "Changing the lens-to-screen distance makes each front corner wider or narrower."), "<h2>Measure the focal length</h2>", ol("Turn on a small screen with text.", "Hold the macro lens over it and look through, with your eye close to the lens.", "Move the lens until the text is sharp and your eye feels relaxed, as if you were looking far away.", f"Measure from the lens to the screen. Put that number in <code>LENS_SCREEN</code> (now {K['LENS_SCREEN']:.0f} mm).")),
 page("The camera", fg(d_ + "camera_view.png", "The view from above", 1500, "tall"), pr("The camera has a manual-focus lens. Focus it and test the picture before it goes into the bump. The bump is this large because the camera is 25 × 24 mm and 23.95 mm deep. Only a smaller camera would fix that.")),
 page("Wiring: all routes", fg(d_ + "wiring_overview.png", "Every wire in the model, in its real colour", 1900, "big")),
 page("Wiring: signals and pins", fg(d_ + "signal_flow.png", "What talks to what"), fg(d_ + "xiao_pin_map.png", "Every XIAO data pin is used, so there is no spare one for a new feature")),
 page("Wiring: right arm", fg(d_ + "wiring_right_arm.png", ""), "<h2>Check the 330 kΩ resistor</h2>", pr("The amp picks its channel from the voltage on its SD pin. About 0.77 to 1.4 V means the right channel. Your plan sends SD through 330 kΩ to GND, which can only lower the voltage. 330 kΩ to <b>VIN</b> should give roughly 0.8 to 1.2 V. Test this on the bench and measure SD before you solder.")),
 page("Wiring: left arm", fg(d_ + "wiring_left_arm.png", "", 1900, "big")),
 page("Wiring: front and hinges", fg(d_ + "wiring_front_screens.png", ""), fg(d_ + "hinge_wires.png", "")),
 page("Power", fg(d_ + "power_wiring.png", ""), tab(loadrows, ("Load", "mA from the battery", "Source")), tab([("Everything on, camera streaming", f"{H(hi):.1f} to {H(lo):.1f} hours"), ("Luckfox on, no camera running", f"{H(nh):.1f} to {H(nl):.1f} hours")], ("State", "Estimated run time")), '<p class="small">840 mAh in total, 90% of it usable. These are estimates from published and user-measured currents, not tests of these glasses.</p>'),
 page("Using the switches", "<h2>1. Camera switch off to charge</h2>", pr(f"The main switch must be on to charge, because it sits between the batteries and the charger. But the same line also feeds the MT3608 and the Luckfox. The Luckfox takes {luck(175):.0f} to {luck(215):.0f} mA from the batteries, and the charger gives about {CH} mA. With the camera on, the batteries lose charge even while plugged in."), pr(f"The camera switch sits in the wire from the main switch to MT3608 IN+. Turn it off to charge, which then takes about 8 to 9 hours. It also lets you use the glasses without the camera, for roughly {H(hi - luck(215)):.0f} to {H(lo - luck(175)):.0f} hours."), tab([("Charging", "On", "**Off**"), ("Everything on", "On", "On"), ("Sound and screens only", "On", "Off"), ("Stored", "Off", "Off")], ("What you are doing", "Main switch", "Camera switch")), "<h2>2. The main switch is near its limit</h2>", pr(f"The SS-12D00 is rated for 0.5 A. The estimate is {lo:.0f} to {hi:.0f} mA in silence, and sound and Wi-Fi bursts add to that. A switch above its rating gets warm and wears out. Use one rated for 1 A or more. If its body is larger than {dims(K['SW'])} mm, change <code>SW</code> and rebuild."), "<h2>Battery safety</h2>", ul("Use cells with a protection board.", "Charge both fully and match them within 0.05 V before you join them.", "Red is +, black is −. Check every joint with a multimeter first.", "Do not wear the glasses while they charge, and do not leave them charging alone.")),
 page("Weight and balance", fg(d_ + "balance.png", "", 1300), tab(massrows, ("Group, grams", "Electronics and lenses", "Print", "Total")), pr("Ray-Ban Meta glasses weigh about 48 to 52 g, so these are more than three times heavier. A neck strap helps for a first version. In order of effect, these make it lighter: a smaller camera, one display instead of two, and a smaller macro lens.")),
 page("Every check", tab(checks, ("Check", "Result")), pr("These are checks of the geometry on the computer. Blender's 3D-Print Toolbox is not installed, so the build script runs the same kinds of test. All STL files were also opened in a second program and are closed solids."), "<h2>Not checked</h2>", ul("Snap force, hinge feel and wear", "How bright and sharp the display is", "Real current, heat and battery life", "Wi-Fi range with the antenna next to your head", "Comfort on a real head"), pr("Seeed says the XIAO's thermal pad can reach about 78 °C under constant load. PETG softens at about that temperature. After 10 minutes of use, feel both arms.")),
 page("Print plan", pr(f"PETG, matte black. 0.4 mm nozzle, 0.12 to 0.16 mm layers, 4 walls, 30% gyroid. The files already lie the right way. In total: {tot:.0f} g and roughly {TH:.0f} hours, before supports."), tab([(P[k][0], P[k][2], P[k][3], f"{g(k):.1f}", tm(k)) for k in P], ("Part", "Lies on", "Supports", "Grams", "Time")), '<p class="small">Times are rough estimates from volume only.</p>', "<h2>Print these three first</h2>", '<div class="three">' + fg(r_ + "part_fit_gauge.png", f"Fit gauge, {g('fit_gauge'):.0f} g", 800) + fg(r_ + "part_test_hinge.png", f"Hinge test, {g('test_hinge'):.0f} g", 800) + fg(r_ + "part_test_hook.png", f"Hook test, {g('test_hook'):.0f} g", 800) + '</div>', ol("Push each real part through its window in the gauge. It should drop through with a little play.", "Slide its thickest point into its slot on the lower edge.", "Wrong size? Measure it, correct <code>parts_dimensions.yaml</code> and rebuild.", "Hinge too tight: raise <code>CLR</code> by 0.05. Hooks too tight: raise <code>FIT</code> by 0.05.")),
 page("Building it, in short", '<div class="three steps">' + "".join(fg(s_ + f + ".png", c, 900) for f, c in (("step_1_front_frame", "1. Lenses, screens and wires go in the front"), ("step_2_right_temple", "2. Boards go in the right arm"), ("step_2b_right_battery", "2. Speaker and battery go in the plate"), ("step_3_left_camera", "3. The camera slides into its bump"), ("step_3b_left_temple", "3. Boards go in the left arm"), ("step_4_hinges", "4. Wires pass the hinges, arms click on"), ("step_5_open_and_fold", "5. Fold left first, then right"), ("step_6_charging_port", "6. USB-C goes in under the right arm"), ("step_7_power_on_and_use", "7. Main switch on, camera switch on, test"))) + '</div>', "<h2>Never skip these</h2>", ul("Set the MT3608 to 5.0 V <b>before</b> the Luckfox is connected.", "Check battery polarity before every joint, and solder the batteries last.", "Leave both inner plates off until every wire is soldered and everything is tested."), pr("The full guide, with every wire in a table, is <code>assembly/ASSEMBLY.md</code>. The video is <code>assembly/EDITH_assembly.mp4</code>.")),
 page("Lens template for the optician", pr(f"Actual size. Print this page at 100%, not “fit to page”, and check the ruler first. Outside edge {max(xs) - min(xs):.1f} × {max(ys) - min(ys):.1f} mm, {K['LENS_T']:g} mm thick, with a standard V-shaped edge."), f'<div class="lens">{outline(True)}{outline(False)}</div>', '<svg width="107mm" height="12mm" viewBox="-2 0 107 12">' + "".join(f'<path d="M{i},0V{5 if i % 10 == 0 else 2.5}" stroke="#111" stroke-width=".2"/>' for i in range(101)) + "".join(f'<text x="{i}" y="9.5" font-size="3" text-anchor="middle">{i}</text>' for i in range(0, 101, 20)) + '</svg>', pr("This ruler must measure 100 mm."), ul(f"Bridge {K['BRIDGE']:g} mm, {K['LENS_W'] + K['BRIDGE']:g} mm between the lens centres. Tell the optician your own pupil distance.", f"Lens tilt {K['PANTO']:g}°, wrap {K['WRAP']:g}°.", "Ask for impact-resistant lenses. They also stand between the cover glass and the outside world.", "If you change the lens size, build this report again before you order.")),
 page("Files and sources", tab([("print/", "STL files, fit gauge, print notes"), ("blender/EDITH_final.blend", "The model, with folding and assembly animations"), ("blender/parts_dimensions.yaml", "Every size. Change numbers here"), ("blender/build_edith.py", "Builds and checks everything"), ("cad/EDITH_assembly.step", "The whole model for CAD programs. Curves are made of small flat faces"), ("assembly/", "Videos (whole, part 1 and part 2), step pictures and the build guide"), ("images/diagrams/", "The 11 diagrams in this report"), ("report/analysis.md", "The main numbers as text")], ("File", "What it is")), "<h2>Sources</h2>", '<table class="src"><tbody>' + "".join(f'<tr><td>{a}</td><td><a href="{u}">{b}</a></td></tr>' for a, b, u in SRC) + '</tbody></table>')]
css = """@page{size:A4;margin:16mm 16mm 17mm;@bottom-right{content:counter(page);font:9pt 'Segoe UI';color:#7d8896}@bottom-left{content:'EDITH design report';font:9pt 'Segoe UI';color:#7d8896}}@page:first{margin:0;@bottom-right{content:''}@bottom-left{content:''}}
*{box-sizing:border-box}body{font:10.3pt/1.5 'Segoe UI';color:#1e2630;margin:0}section{break-before:page}section:first-child{break-before:auto}h1{font-size:22pt;line-height:1.2;margin:0 0 5mm;font-weight:650}h2{font-size:13pt;margin:6mm 0 2mm;font-weight:650;break-after:avoid}p{margin:0 0 3mm}li{margin:0 0 1.6mm}ul,ol{margin:0 0 3mm;padding-left:6mm}
figure{margin:0 0 4mm;break-inside:avoid;text-align:center}figure img{max-width:100%;max-height:108mm;border-radius:1.5mm}.big img{max-height:200mm!important}.tall img{max-height:150mm!important}figcaption{font-size:9pt;color:#56616d;margin-top:1mm}.two{display:grid;grid-template-columns:1fr 1fr;gap:4mm}.three{display:grid;grid-template-columns:1fr 1fr 1fr;gap:3mm}.three figure{margin:0 0 1mm}
table{border-collapse:collapse;width:100%;margin:0 0 4mm;font-size:9.3pt;line-height:1.4}th{text-align:left;font-weight:650;border-bottom:.5mm solid #1f6f78;padding:1.4mm 2mm}td{border-bottom:.2mm solid #d5dade;padding:1.4mm 2mm;vertical-align:top}tr{break-inside:avoid}.small{font-size:8.8pt;color:#56616d}code{font:9.4pt Consolas}a{color:#1f6f78}
.lens{display:flex;gap:8mm;margin:4mm 0}.cover{height:297mm;padding:26mm 18mm 0;background:#cdced1}.cover img{width:calc(100% + 36mm);margin:4mm -18mm 0;display:block}.kick{font-size:11pt;color:#454e58}.title{font-size:38pt;font-weight:700;line-height:1.15;margin:3mm 0}.sub{font-size:14pt;max-width:140mm}.facts{display:grid;grid-template-columns:repeat(4,auto);justify-content:space-between;margin-top:14mm}.facts b{display:block;font-size:18pt}.facts span{font-size:10pt;color:#454e58}"""
h = os.path.abspath(os.path.join(D, 'report.html')); open(h, 'w', encoding='utf8').write(f'<!doctype html><html lang="en"><meta charset="utf-8"><title>EDITH smart glasses: design report</title><style>{css}</style><body>{"".join(body)}</body></html>')
out = R('report', 'EDITH_Design_Report.pdf'); subprocess.run([EDGE, '--headless=new', '--disable-gpu', '--no-pdf-header-footer', '--user-data-dir=' + os.path.abspath(os.path.join(D, 'edge')), '--print-to-pdf=' + out, 'file:///' + h.replace('\\', '/')], check=True, timeout=90, capture_output=True)
print('PDF', round(os.path.getsize(out)/1e6, 1), 'MB', len(body), 'sections'); print(f"load {lo:.0f}-{hi:.0f} run {H(hi):.2f}-{H(lo):.2f} / {H(nh):.2f}-{H(nl):.2f} luck {luck(175):.0f}-{luck(215):.0f}")
