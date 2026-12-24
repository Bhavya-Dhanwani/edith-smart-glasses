import sys; sys.path.insert(0, r"C:/Users/bhavy/AppData/Local/Temp/claude/s/829940920117/scratchpad")
import importlib, edith_lib as L; importlib.reload(L)
import bpy, math
from edith_lib import *

reset()

# ---- dims (mm) ----
LENS_W, LENS_H, RIM, FRONT_D = 52.0, 40.0, 3.0, 8.0
BRIDGE_GAP = 18.0
LCX = BRIDGE_GAP/2 + LENS_W/2
FH  = 82.5
TOPZ = LENS_H/2 + RIM

m_frame = mat("frame",(0.03,0.03,0.035,1), metal=0.4, rough=0.35)
m_lens  = mat("lens", (0.02,0.02,0.025,1), metal=0.0, rough=0.08)   # clean dark smoke lens, NO screen on it
m_cam   = mat("cam",  (0.05,0.06,0.09,1), metal=0.6, rough=0.2)

# ---- lens rims ----
def rim(cx):
    o = rbox("o",(LENS_W+2*RIM,FRONT_D,LENS_H+2*RIM),(cx,0,0),bevel=4)
    i = rbox("i",(LENS_W,FRONT_D+4,LENS_H),(cx,0,0),bevel=4); boolean(o,i)
    o.name=f"rim_{'L' if cx<0 else 'R'}"; return o
rL,rR = rim(-LCX), rim(LCX)
brow = rbox("brow",(2*(FH-8),FRONT_D,8.0),(0,0,TOPZ-4.0),bevel=3)
sad  = rbox("sad",(BRIDGE_GAP+2*RIM,FRONT_D,15.0),(0,0.5,LENS_H/2-10),bevel=2.5)
nc   = cyl("nc",7.0,FRONT_D+6,(0,0,LENS_H/2-17)); boolean(sad,nc)
pL = rbox("pL",(3,6,11),(-6,3,LENS_H/2-16),bevel=1.2,rot=(0,0,math.radians(12)))
pR = rbox("pR",(3,6,11),( 6,3,LENS_H/2-16),bevel=1.2,rot=(0,0,math.radians(-12)))

# ---- slim hinge pod at each outer corner (like the site's slightly thicker hinge) ----
POD=(11,13,16)
for s in (-1,1):
    px=s*(FH-POD[0]/2); pz=TOPZ-POD[2]/2; py=-POD[1]/2+FRONT_D/2
    rbox(f"pod_{'L' if s<0 else 'R'}",POD,(px,py,pz),bevel=3)

# ---- small camera on the FRONT-RIGHT corner (like the site's lens dot) ----
cam = cyl("cam_body",4.5,6,(FH-14, FRONT_D/2+1, TOPZ-8),rot=(math.radians(90),0,0))
camlens= cyl("cam_lens",3.0,2,(FH-14, FRONT_D/2+4, TOPZ-8),rot=(math.radians(90),0,0))

# ---- SLIM tapered temples (hinge -> ear), like normal glasses arms ----
def temple(s):
    x0=s*(FH-2)
    segs=[]
    # overlapping segments stepping DOWN in height = smooth taper (tops aligned, bottom tapers)
    top = TOPZ-RIM+1.0
    specs=[(5.0,10.0,  4, -34),   # front (at hinge, a touch taller)
           (4.6, 8.5,-30, -82),   # mid
           (4.2, 7.0,-78,-122)]   # rear (thin, toward ear)
    for i,(w,h,y0,y1) in enumerate(specs):
        segs.append(rbox(f"ts{i}",(w,abs(y0-y1)+4,h),(x0 - s*w/2,(y0+y1)/2, top-h/2),bevel=2.2))
    tip=rbox("tp",(4.2,32,7.0),(x0 - s*2.1, -126, top-3.5-9),bevel=2.2,rot=(math.radians(-30),0,0))
    segs.append(tip)
    t=join(segs,f"temple_{'L' if s<0 else 'R'}"); return t
tL,tR = temple(-1), temple(1)

front = join([rL,rR,brow,sad,pL,pR,bpy.data.objects["pod_L"],bpy.data.objects["pod_R"],cam,camlens],"EDITH_front")
cleanup(front); cleanup(tL); cleanup(tR)
setmat(front,m_frame); setmat(tL,m_frame); setmat(tR,m_frame)

# ---- clean dark lenses (NO screen shown on them) ----
for cx,nm in [(-LCX,"lensL"),(LCX,"lensR")]:
    p=rbox(nm,(LENS_W-1,1.4,LENS_H-1),(cx,0,0),bevel=3); setmat(p,m_lens)

setmat(bpy.data.objects.get("cam_lens") or front, m_cam) if False else None
report()
save_blend("edith_final_look.blend")
export_stl("edith_final_look.stl")
print("FINAL_DONE")
