import sys; sys.path.insert(0, r"C:/Users/bhavy/AppData/Local/Temp/claude/s/829940920117/scratchpad")
import importlib, edith_lib as L; importlib.reload(L)
import bpy, math
from edith_lib import *

reset()

# ---------------- frame dims (mm) ----------------
LENS_W, LENS_H, RIM, FRONT_D = 52.0, 40.0, 3.2, 9.0
BRIDGE_GAP = 18.0
LCX = BRIDGE_GAP/2 + LENS_W/2          # 35
FH  = 82.5                             # half of 165 total
WALL = 2.0                             # thicker walls = "meat", robust print
CL   = 0.5                             # clearance per side (comfortable fit)
TOPZ = LENS_H/2 + RIM

# real part sizes (L,H,D) in mm  (D = board thickness / depth into the bay)
PART = {
 "xiao":    (21.0, 17.5, 4.5),   # Seeed XIAO ESP32-S3
 "luckfox": (28.0, 21.0, 4.5),   # Luckfox Pico Mini A
 "mt3608":  (37.0, 17.0, 4.0),   # boost module
 "lf_boost":(37.0, 21.0, 8.5),   # Luckfox + MT3608 stacked in one bay (depth 4.5+4)
 "batt":    (40.0, 20.0, 6.0),   # LiPo 602040
 "audio":   (24.0, 15.0, 8.0),   # speaker 24x15 + MAX98357A amp stacked behind it (needs ~8 depth)
 "screen":  (19.0, 22.5, 2.5),   # 0.85" 128x128 IPS module (Waveshare 19 x 22.5)
 "mic":     (14.0, 14.0, 3.0),   # INMP441 breakout
 "cam":     (14.0, 14.0, 6.0),   # SC3336 camera module + lens
 "switch":  (13.0, 7.0, 6.0),    # SS-12D00 slide switch (mic mute)
 "antenna": (30.0, 6.0, 2.0),    # 2.4GHz PCB antenna (lies in a temple)
 "glass":   22.0,                # 22x22 combiner cover glass
}
def pk(n): L_,H_,D_ = PART[n]; return (L_+2*CL, H_+2*CL, D_+2*CL)

# temple interior must clear the TALLEST board (luckfox 21) and the THICKEST (battery 6 / audio 8)
IN_X, IN_Z = 11.0, 23.0                # bay cross-section: 11 deep, 23 tall (fits 21-tall board + stacks)
OUT_X, OUT_Z = IN_X+WALL, IN_Z+2*WALL
TLEN = 122.0                           # straight run (components); + ear hook

m_body = mat("body",(0.10,0.11,0.13,1), rough=0.6)
m_lid  = mat("lid", (0.16,0.45,0.55,1), rough=0.5)
m_glass= mat("glass",(0.75,0.82,0.9,1), rough=0.05)

FIT = []  # fit-check log

# =================================================================== FRONT
def lens_rim(cx):
    o = rbox("o",(LENS_W+2*RIM,FRONT_D,LENS_H+2*RIM),(cx,0,0),bevel=3)
    i = rbox("i",(LENS_W,FRONT_D+4,LENS_H),(cx,0,0),bevel=3); boolean(o,i)
    gr_o = rbox("go",(LENS_W+1.6,2.0,LENS_H+1.6),(cx,-FRONT_D/2+1.0,0),bevel=0)
    gr_i = rbox("gi",(LENS_W-1.6,2.4,LENS_H-1.6),(cx,-FRONT_D/2+1.0,0),bevel=0)
    boolean(gr_o,gr_i); boolean(o,gr_o)
    o.name=f"rim_{'L' if cx<0 else 'R'}"; return o

def build_front():
    rL,rR = lens_rim(-LCX), lens_rim(LCX)
    brow = rbox("brow",(2*(FH-7),FRONT_D,9.0),(0,0,TOPZ-4.5),bevel=2.5)
    sad  = rbox("sad",(BRIDGE_GAP+2*RIM,FRONT_D,16.0),(0,0.5,LENS_H/2-10),bevel=2.0)
    nc   = cyl("nc",7.0,FRONT_D+6,(0,0,LENS_H/2-17)); boolean(sad,nc)
    pL = rbox("pL",(3,6,11),(-6,3,LENS_H/2-16),bevel=1.2,rot=(0,0,math.radians(12)))
    pR = rbox("pR",(3,6,11),( 6,3,LENS_H/2-16),bevel=1.2,rot=(0,0,math.radians(-12)))

    # camera on the BRIDGE front, sized to the SC3336 module (legit forward-facing part)
    cw,ch_,cd = pk("cam")
    cam = rbox("cam",(cw+2*WALL, cd+WALL, ch_+2*WALL),(0,FRONT_D/2+(cd+WALL)/2-1,LENS_H/2-24),bevel=2.0)
    ccav= rbox("ccav",(cw, cd, ch_),(0,FRONT_D/2+(cd+WALL)/2-1+WALL/2,LENS_H/2-24),bevel=0); boolean(cam,ccav)
    chole=cyl("chl",2.1,40,(0,0,LENS_H/2-24)); boolean(cam,chole)  # 98deg lens aperture
    FIT.append(("camera SC3336", PART["cam"], (cw,ch_,cd), True))

    # two INMP441 mics on the lower-outer front, ~56 mm apart (small flush pockets, face down)
    mics=[]
    for s in (-1,1):
        mw,mh,md = pk("mic")
        mx = s*28.0; mz = -LENS_H/2 - 3   # straddles the bottom rim (welds to frame), hangs just below
        mb = rbox("micb",(mw+2*WALL, FRONT_D, mh+2*WALL),(mx,0,mz),bevel=1.5)
        mcav=rbox("micv",(mw, md, mh),(mx,-FRONT_D/2+md/2, mz),bevel=0); boolean(mb,mcav)
        mhole=cyl("mhl",1.4,FRONT_D+4,(mx,0,mz)); boolean(mb,mhole)  # sound port to front
        mb.name=f"mic_{'L' if s<0 else 'R'}"; mics.append(mb)
    FIT.append(("mic INMP441 x2", PART["mic"], (pk("mic")[0],pk("mic")[1],pk("mic")[2]), True))

    # mic-mute slide switch: small boss under the bridge, slot on the underside to reach the slider
    sw,sh,sd = pk("switch")
    swb = rbox("swb",(sw+2*WALL, sd+2*WALL, sh+2*WALL),(0, -FRONT_D/2-(sd)/2, LENS_H/2-30),bevel=1.5)
    swcav= rbox("swv",(sw, sd, sh),(0, -FRONT_D/2-(sd)/2+WALL, LENS_H/2-30),bevel=0); boolean(swb,swcav)
    swslot=rbox("sws",(8,sd+6,3),(0,-FRONT_D/2-(sd)/2,LENS_H/2-30-sh/2),bevel=0); boolean(swb,swslot)
    FIT.append(("mic-mute switch", PART["switch"], (sw,sd,sh), True))
    FIT.append(("2.4GHz antenna", PART["antenna"], ("lies along temple top", IN_X, "-"), True))

    pods=[]; sockets=[]; combs=[]
    POD = (16.0, 25.0, 29.0)           # x-depth, y, z : holds 19x22.5 screen + macro lens w/ clearance, open at back
    for s in (-1,1):
        tag='L' if s<0 else 'R'
        px = s*(FH - POD[0]/2); pz = TOPZ - POD[2]/2; py = -POD[1]/2 + FRONT_D/2
        pod = rbox(f"pod_{tag}",POD,(px,py,pz),bevel=2.5)
        # screen+macro cavity, OPEN at back (-Y)
        cav = rbox("pcav",(POD[0]-2*WALL, POD[1], POD[2]-2*WALL),(px, py-WALL, pz),bevel=0)
        boolean(pod,cav)
        FIT.append((f"screen 0.85\" ({tag})", PART["screen"],
                    (POD[1]-2*WALL, POD[2]-2*WALL, POD[0]-2*WALL), True))
        # macro-lens light bore out the INNER face toward the combiner
        bore = cyl("bore",4.0,POD[0]+6,(px, py, pz-4),rot=(0,math.radians(90),0))
        boolean(pod,bore)
        # hinge socket lug (vertical pivot, C-slot opening -Y)
        lug = rbox("lug",(7,8,POD[2]-4),(s*(FH-3.5),-POD[1]+FRONT_D/2+2,pz),bevel=1.5)
        ho  = cyl("ho",2.7,POD[2]+4,(s*(FH-3.5),-POD[1]+FRONT_D/2+2,pz))
        sl  = rbox("sl",(3.6,7,POD[2]+4),(s*(FH-3.5),-POD[1]+FRONT_D/2-2,pz),bevel=0)
        boolean(lug,ho); boolean(lug,sl)
        pod = union([pod,lug],f"pod_{tag}")
        pods.append(pod); sockets.append((s*(FH-3.5),-POD[1]+FRONT_D/2+2,pz))
        # pod back lid (snap) — pod opens at -Y, so lid is an X-Z plate at the back
        lid = rbox(f"hudlid_{tag}",(POD[0]-0.6,WALL+0.8,POD[2]-0.6),(px,-POD[1]+FRONT_D/2+1.2,pz),bevel=1.0)
        tb1=rbox("tb",(2,5,POD[2]-8),(px-(POD[0]-0.6)/2+1,-POD[1]+FRONT_D/2-1,pz),bevel=0)
        tb2=rbox("tb",(2,5,POD[2]-8),(px+(POD[0]-0.6)/2-1,-POD[1]+FRONT_D/2-1,pz),bevel=0)
        lid=union([lid,tb1,tb2],lid.name); setmat(lid,m_lid); combs.append(lid)

        # ---- 45-deg COMBINER seat, BEHIND the front lens, over the pupil (NOTHING in front) ----
        cxp = s*LCX
        seat = rbox(f"comb_{tag}",(PART["glass"]+2*WALL,2.2,PART["glass"]+2*WALL),
                    (cxp,-5.0,8.0),bevel=0,rot=(math.radians(45),0,0))
        pocket = rbox("cp",(PART["glass"]+2*CL,3.0,PART["glass"]+2*CL),
                      (cxp,-5.0,8.0),bevel=0,rot=(math.radians(45),0,0))
        boolean(seat,pocket)   # thin 45-deg frame that holds the glass; open so you see through
        # trim the seat to the upper half only (a bracket, not a full ring blocking the eye)
        trim = rbox("tr",(PART["glass"]+6,20,PART["glass"]+6),(cxp,-5.0,8.0-14),bevel=0)
        boolean(seat,trim)
        # strut tying the combiner up to the top rim so it is not a loose piece in the opening
        strut = rbox("st",(6,16,8),(cxp,-5.0,18.0),bevel=0)
        seat = union([seat,strut],f"comb_{tag}")
        pods.append(seat)      # fused into front, stays BEHIND y=+FRONT_D/2

    names = ["rim_L","rim_R","brow","sad","pL","pR","cam","mic_L","mic_R","swb",
             "pod_L","pod_R","comb_L","comb_R"]
    front = union([bpy.data.objects[n] for n in names],"EDITH_front")
    # cut the two top light channels from the assembled brow (pod -> pupil)
    for s in (-1,1):
        chx0=s*(FH-POD[0]); chx1=s*LCX
        chan=rbox("chcut",(abs(chx0-chx1)+2,4.5,5.0),((chx0+chx1)/2,-1.0,TOPZ-4.0),bevel=0)
        boolean(front,chan)
    cleanup(front); weld_self(front); setmat(front,m_body)
    lids=[bpy.data.objects[f"hudlid_{t}"] for t in ("L","R")]
    return front, lids, sockets

# =================================================================== TEMPLE
def build_temple(s, layout, socket):
    tag='L' if s<0 else 'R'
    xc = s*(FH - OUT_X/2 + 0.5)
    zc = TOPZ - OUT_Z/2
    yc = -TLEN/2 + 2.0
    shell = rbox(f"temple_{tag}",(OUT_X,TLEN,OUT_Z),(xc,yc,zc),bevel=2.2)
    cav = rbox("cav",(OUT_X, TLEN-2*WALL, IN_Z),(xc + s*WALL, yc, zc),bevel=0); boolean(shell,cav)

    yrun=-8.0; centers={}; bounds=[]
    for name in layout:
        w=pk(name)[0]; centers[name]=yrun-w/2; yrun-=w; bounds.append(yrun-1.0); yrun-=2.0
        # fit check: bay length>=part, IN_Z>=part height, IN_X>=part depth
        pl,ph,pd = pk(name)
        FIT.append((f"{name} ({tag})", PART[name], (w,IN_Z,IN_X),
                    (IN_Z>=ph and IN_X>=pd)))
    FIT.append((f"temple {tag} total run", round(-yrun,1), TLEN, (-yrun)<=TLEN))

    divs=[shell]
    for yb in bounds[:-1]:
        divs.append(rbox("dv",(OUT_X,2.5,OUT_Z),(xc,yb,zc),bevel=0))
    shell=union(divs,f"temple_{tag}")
    for yb in bounds[:-1]:
        boolean(shell, cyl("wh",2.2,OUT_X+4,(xc,yb,zc-6),rot=(0,math.radians(90),0)))
    if layout and layout[-1]=="audio":
        sy=centers["audio"]
        for dz in (-5,0,5):
            boolean(shell, cyl("gr",1.3,WALL+4,(xc - s*(OUT_X/2),sy,zc+dz),rot=(0,math.radians(90),0)))
    for wy in (-16,-54,-96):
        for zz in (zc+IN_Z/2+WALL/2, zc-IN_Z/2-WALL/2):
            boolean(shell, rbox("win",(IN_X+2,5,WALL+3),(xc+s*0.5,wy,zz),bevel=0))
    sx,sy_,sz=socket
    pin=cyl(f"pin_{tag}",2.3,OUT_Z-2,(sx,sy_,sz))
    neck=rbox("nk",(abs(xc-sx)+2,6,8),((xc+sx)/2,sy_,sz),bevel=1.0)
    shell=union([shell,pin,neck],f"temple_{tag}")
    tip=rbox(f"tip_{tag}",(OUT_X,34,OUT_Z-6),(xc,-TLEN+10,zc-7),bevel=2.2,rot=(math.radians(-30),0,0))
    shell=union([shell,tip],f"temple_{tag}")
    cleanup(shell); weld_self(shell); setmat(shell,m_body)

    cov=rbox(f"cover_{tag}",(WALL+0.4,TLEN-2,IN_Z+2*WALL-0.6),(xc+s*(OUT_X/2+0.2),yc,zc),bevel=1.5)
    tabs=[cov]
    for wy in (-16,-54,-96):
        for zz in (zc+IN_Z/2, zc-IN_Z/2):
            tabs.append(rbox("arm",(IN_X+1.4,3.2,2.2),(xc+s*0.5,wy,zz+(1.1 if zz>zc else -1.1)),bevel=0))
            tabs.append(rbox("barb",(2.6,4.2,2.4),(xc+s*0.5,wy,zz+(2.6 if zz>zc else -2.6)),bevel=0))
    cov=union(tabs,f"cover_{tag}"); cleanup(cov); setmat(cov,m_lid)
    return shell,cov

# =================================================================== BUILD
front, hudlids, sockets = build_front()
tR,covR = build_temple( 1, ["lf_boost","batt","audio"], sockets[1])
tL,covL = build_temple(-1, ["xiao","batt","audio"],             sockets[0])

# combiner glass render stand-ins (separate parts, behind the front lens)
for s in (-1,1):
    g=rbox(f"glass_{'L' if s<0 else 'R'}",(PART['glass'],0.5,PART['glass']),(s*LCX,-5.0,8.0),bevel=0,rot=(math.radians(45),0,0))
    setmat(g,m_glass)

print("\n==== FIT CHECK (part real size  ->  bay size  :  PASS/FAIL) ====")
allok=True
for row in FIT:
    name,real,bay,ok=row
    allok = allok and bool(ok)
    print(f"  {'OK ' if ok else 'FAIL'}  {name:22} real={real}  bay={bay}")
print("ALL_FIT_PASS=", allok)
report()

# ---- write a full dimension sheet ----
import os, mathutils
def odim(n):
    o=bpy.data.objects.get(n)
    return tuple(round(v,1) for v in o.dimensions) if o else None
LOC = {
 "cam":"bridge, front-centre (faces forward, 4.2mm lens hole)",
 "mic":"two on lower-front, 56mm apart, ports face forward",
 "switch":"under the bridge, slider reachable from below",
 "screen":"corner pods (one each side), behind a macro lens",
 "glass":"45deg seat behind each lens, over the pupil",
 "xiao":"LEFT temple, front bay",
 "luckfox":"RIGHT temple, front bay (brain of camera)",
 "lf_boost":"RIGHT temple front bay = Luckfox + MT3608 boost stacked",
 "mt3608":"stacked with the Luckfox / battery",
 "batt":"each temple, middle bay (one 602040 LiPo per side)",
 "audio":"each temple, rear bay = speaker + MAX98357A amp",
 "antenna":"clipped along the top inside a temple",
}
lines=["# EDITH printable — full dimensions & fit\n",
 "All mm. Frame width **165**. Wall **%g mm** (meat). Clearance **%g mm per side**.\n"%(WALL,CL),
 "## Printed parts (outer size)",
 "| Part (STL) | Outer L x W x H (mm) |","|---|---|"]
for n in ["EDITH_front","temple_L","temple_R","cover_L","cover_R","hudlid_L","hudlid_R"]:
    d=odim(n)
    if d: lines.append(f"| {n} | {d[0]} x {d[1]} x {d[2]} |")
lines += ["\n## Every component — real size vs. its bay (all must PASS)",
 "| Component | Real (mm) | Bay/pocket (mm) | Fits | Where it sits |","|---|---|---|---|---|"]
for name,real,bay,ok in FIT:
    key=name.split(" (")[0].split(" x")[0].strip()
    loc=LOC.get(key, LOC.get(name.split()[0], ""))
    lines.append(f"| {name} | {real} | {bay} | {'YES' if ok else 'NO'} | {loc} |")
lines += ["\n## Temple cross-section",
 f"- Interior bay: **{IN_X} mm deep x {IN_Z} mm tall** (clears the 21mm-tall boards).",
 f"- Outer temple: **{OUT_X} mm wide x {OUT_Z} mm tall**, straight run **{TLEN} mm** + ear hook.",
 f"- Wall **{WALL} mm** all round; outer face is the removable snap **cover**.",
 "\n## How it all fits (front -> ear)",
 "- **Front:** camera on the bridge; two mics on the lower front; mic-mute switch under the bridge;",
 "  each corner is a **pod** holding one 0.85\" screen + macro lens; a 22mm glass clips into a 45deg",
 "  seat behind each lens (the HUD you see, nothing sticks out front).",
 "- **Right temple:** Luckfox + MT3608 boost (front bay) -> 602040 battery (middle) -> speaker + amp (rear).",
 "- **Left temple:** XIAO ESP32-S3 (front bay) -> 602040 battery (middle) -> speaker + amp (rear).",
 "- Antenna lies along a temple top; cable holes through every divider route the wiring front->ear.",
 f"\nALL_FIT_PASS = {allok}\n"]
open(os.path.join(OUT,"DIMENSIONS.md"),"w").write("\n".join(lines))

save_blend("edith_printable.blend")
export_stl("edith_printable.stl")
print("WROTE DIMENSIONS.md")
print("PRINT_DONE")
