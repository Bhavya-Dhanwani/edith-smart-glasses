"""EDITH_assembly.step from the placed meshes that build_edith.py exports (run from the project folder):

  blender -b -P blender/build_edith.py -- nocheck checkonly dump=<folder>
  python cad/make_step.py <folder>            needs: pip install cadquery

The model is built as meshes, so curved faces arrive as small flat faces. Flat faces are merged back into one.
"""
import sys, os, json, time
from concurrent.futures import ProcessPoolExecutor
COL = dict(shell=(.10, .10, .12), xiao=(.16, .45, .85), luckfox=(.20, .70, .42), camera=(.85, .25, .22), screen=(.20, .75, .82), lcd=(.10, .12, .16), battery=(.95, .85, .25), speaker=(.95, .50, .72),
           amp=(.95, .62, .20), mic=(.72, .40, .88), boost=(.25, .62, .70), switch=(.95, .95, .95), metal=(.72, .73, .76), macro=(.62, .63, .70), antenna=(.90, .75, .20), ffc=(.93, .92, .88))
CLEAR = dict(glass=(.70, .85, .95, .45), optic=(.80, .90, .97, .35), mirror=(.65, .85, .90, .5))

def solid(path):
    """closed triangle mesh -> solid with its flat faces merged; returns BREP text (picklable), volumes"""
    import cadquery as cq, struct, io
    from OCP.StlAPI import StlAPI_Reader
    from OCP.TopoDS import TopoDS_Shape, TopoDS
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Sewing, BRepBuilderAPI_MakeSolid
    from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_SHELL
    from OCP.BRepLib import BRepLib
    s = TopoDS_Shape(); StlAPI_Reader().Read(s, path)
    w = BRepBuilderAPI_Sewing(1e-4); w.Add(s); w.Perform(); e = TopExp_Explorer(w.SewedShape(), TopAbs_SHELL); out = []
    while e.More():
        k = BRepBuilderAPI_MakeSolid(TopoDS.Shell_s(e.Current())).Solid(); BRepLib.OrientClosedSolid_s(k); out.append(k); e.Next()
    r = []
    for k in out:
        best = cq.Shape.cast(k)
        for tol in (1e-3, 1e-4, 1e-5):                  # merging can break a face on rounded shapes: then try tighter, else keep the triangles
            u = ShapeUpgrade_UnifySameDomain(k, True, True, False); u.SetLinearTolerance(tol); u.SetAngularTolerance(tol); u.Build(); m = cq.Shape.cast(u.Shape())
            if m.isValid() and abs(m.Volume() - best.Volume()) < 1e-3*best.Volume(): best = m; break
        r.append(best)
    c = r[0] if len(r) == 1 else cq.Compound.makeCompound(r); b = io.BytesIO(); c.exportBrep(b)
    return b.getvalue(), c.Volume(), len(c.Faces()), c.isValid()

if __name__ == "__main__":
    import cadquery as cq, io
    d = sys.argv[1]; J = json.load(open(os.path.join(d, 'parts.json'))); t = time.time()
    fs = [(p, f, c) for p in J['parts'] for f, c in p['files']]
    with ProcessPoolExecutor(4) as ex: res = list(ex.map(solid, [os.path.join(d, f) for _, f, _ in fs]))
    a = cq.Assembly(name="EDITH_glasses"); groups = {g: cq.Assembly(name=n) for g, n in dict(F="Front", L="Left_arm", R="Right_arm").items()}
    sub = {}
    for (p, f, c), (b, v, n, ok) in zip(fs, res):       # the 0.12 mm camera ribbon is kept as a surface, not a solid
        assert (v > 0 and ok) or p['kind'] == 'ffc', (p['name'], f, v, ok)
        s = sub.setdefault(p['name'], (p['group'], cq.Assembly(name=p['name'].replace(' ', '_').replace('"', ''))))[1]
        s.add(cq.Shape.importBrep(io.BytesIO(b)), name=f"{s.name}_{f[:-4]}", color=cq.Color(*CLEAR.get(c, (*COL.get(c, (.6, .6, .6)), 1))))
        if p['kind'] == 'print':
            assert abs(v*J['params']['PETG'] - p['mass']) < .01*p['mass'], (p['name'], v)
            print(p['name'], n, "faces", round(v), "mm3")
    for g, s in sub.values(): groups[g].add(s)
    for g in groups.values(): a.add(g)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'EDITH_assembly.step'); a.export(out)
    q = cq.importers.importStep(out); bb = cq.Compound.makeCompound(q.vals()).BoundingBox()
    print("STEP", round(os.path.getsize(out)/1e6, 1), "MB", len(sub), "parts, read back", [round(x, 1) for x in (bb.xlen, bb.ylen, bb.zlen)], f"{time.time() - t:.0f}s")
