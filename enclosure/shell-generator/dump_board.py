import sys, json, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
TM = lambda v: v / 1e6
ec = b.GetBoardEdgesBoundingBox()
out = {"edge": [TM(ec.GetLeft()), TM(ec.GetTop()), TM(ec.GetRight()), TM(ec.GetBottom())], "fp": {}}
for f in b.GetFootprints():
    ref = f.GetReference()
    try:
        cy = f.GetCourtyard(pcbnew.F_CrtYd); bb = cy.BBox()
        box = [TM(bb.GetLeft()), TM(bb.GetTop()), TM(bb.GetRight()), TM(bb.GetBottom())]
        if box[2] - box[0] <= 0: raise Exception
    except Exception:
        bb = f.GetBoundingBox(False); box = [TM(bb.GetLeft()), TM(bb.GetTop()), TM(bb.GetRight()), TM(bb.GetBottom())]
    p = f.GetPosition()
    out["fp"][ref] = dict(box=[round(v, 3) for v in box], at=[round(TM(p.x), 3), round(TM(p.y), 3)], rot=f.GetOrientationDegrees(),
                          val=f.GetValue(), fpid=str(f.GetFPID().GetLibItemName()), back=f.IsFlipped(),
                          models=[m.m_Filename for m in f.Models()])
json.dump(out, open(sys.argv[2], "w"), indent=0)
print(out["edge"], len(out["fp"]))
