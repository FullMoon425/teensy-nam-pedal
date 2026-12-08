"""부품 번호 정리: /usr/bin/python3 tools/silk.py  (route.py 다음에 실행)
패드·다른 글자·외곽선과 겹치지 않는 자리로 옮기고, 자리가 없으면 실크에서 숨김(Fab 층 번호는 그대로)."""
import pathlib, pcbnew
from pcbnew import VECTOR2I, FromMM
PCB = str(pathlib.Path(__file__).resolve().parent.parent / 'platform.kicad_pcb'); b = pcbnew.LoadBoard(PCB); g = FromMM(.16)
fps = sorted(b.GetFootprints(), key=lambda f: (f.GetReference()[0] in 'RC', f.GetReference()))
box = lambda q, m=0: (q.GetLeft() - m, q.GetTop() - m, q.GetRight() + m, q.GetBottom() + m)
hit = lambda a, c: a[0] < c[2] and a[2] > c[0] and a[1] < c[3] and a[3] > c[1]
hide = []
for silk, cu in ((pcbnew.F_SilkS, pcbnew.F_Cu), (pcbnew.B_SilkS, pcbnew.B_Cu)):
    occ = [box(p.GetBoundingBox(), g) for f in fps for p in f.Pads() if p.IsOnLayer(cu) or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD]
    for f in fps:
        for s in f.GraphicalItems():
            if s.GetLayer() != silk: continue
            if s.Type() == pcbnew.PCB_SHAPE_T and s.GetShape() == pcbnew.SHAPE_T_SEGMENT:     # 비스듬한 선은 잘게 나눔
                a, c = s.GetStart(), s.GetEnd(); n = 1 if a.x == c.x or a.y == c.y else 12
                for i in range(n):
                    p, q = [VECTOR2I(int(a.x + (c.x - a.x) * k / n), int(a.y + (c.y - a.y) * k / n)) for k in (i, i + 1)]; w = s.GetWidth() // 2 + g
                    occ.append((min(p.x, q.x) - w, min(p.y, q.y) - w, max(p.x, q.x) + w, max(p.y, q.y) + w))
            else: occ.append(box(s.GetBoundingBox(), g))
    for d in b.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts: occ.append(box(d.GetBoundingBox(), FromMM(.4)))
    for f in fps:
        t = f.Reference()
        if t.GetLayer() != silk: continue
        t.SetTextSize(VECTOR2I(FromMM(.8), FromMM(.8))); t.SetTextThickness(FromMM(.12)); t.SetVisible(True); t.SetKeepUpright(False)
        fb = box(f.GetCourtyard(pcbnew.B_CrtYd if cu == pcbnew.B_Cu else pcbnew.F_CrtYd).BBox()); cx, cy = (fb[0] + fb[2]) // 2, (fb[1] + fb[3]) // 2; best = None
        for ang in (0, 90):
            t.SetTextAngleDegrees(ang); t.SetPosition(VECTOR2I(cx, cy)); tb = box(t.GetBoundingBox()); ox, oy = cx - (tb[0] + tb[2]) // 2, cy - (tb[1] + tb[3]) // 2; hw, hh = (tb[2] - tb[0]) // 2, (tb[3] - tb[1]) // 2
            rx, ry = (fb[2] - fb[0]) // 2 + hw + FromMM(.5), (fb[3] - fb[1]) // 2 + hh + FromMM(.5); st = FromMM(.2)
            for x in range(-rx, rx + 1, st):
                for y in range(-ry, ry + 1, st):
                    a = (cx + x - hw, cy + y - hh, cx + x + hw, cy + y + hh)
                    if any(hit(a, o) for o in occ): continue
                    c = (abs(x) + abs(y) + (ang and st * 2), x, y, ang, ox, oy, a)
                    if best is None or c < best: best = c
        if best: _, x, y, ang, ox, oy, a = best; t.SetTextAngleDegrees(ang); t.SetPosition(VECTOR2I(cx + x + ox, cy + y + oy)); occ.append(a)
        else: t.SetVisible(False); hide.append(f.GetReference())
pcbnew.SaveBoard(PCB, b); print('번호 표시 %d개, 숨김 %d개:' % (len(fps) - len(hide), len(hide)), *hide)
