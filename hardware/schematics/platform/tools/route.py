"""전체 배선: /usr/bin/python3 tools/route.py  (tools/place.py 다음에 실행, g++ 필요)
기존 선과 구리 면을 지우고 다시 그립니다. KiCad에서 손으로 배선한 뒤에는 실행하지 마세요. 좌표는 place.py와 같음."""
import subprocess, sys, tempfile, pathlib, pcbnew
from pcbnew import VECTOR2I, FromMM, F_Cu, B_Cu, In1_Cu, In2_Cu
HERE = pathlib.Path(__file__).resolve().parent; PCB = str(HERE.parent / 'platform.kicad_pcb'); OFF = 30
b = pcbnew.LoadBoard(PCB); mm = lambda v: v / 1e6 - OFF; P = lambda x, y: VECTOR2I(FromMM(x + OFF), FromMM(y + OFF))
for t in list(b.GetTracks()) + list(b.Zones()): b.Delete(t)
OUT = [(12, 1.5), (127.3, 1.5), (127.3, 12), (138, 12), (138, 88.5), (1, 88.5), (1, 12), (12, 12)]
nets = {str(n): i for n, i in b.GetNetsByName().items()}
full = {}
for n in nets: full.setdefault(n.split('/')[-1], n)
net = lambda s: nets[full[s]]
# ---- 큰 전류가 흐르는 구리 면 (그물, 층, 꼭짓점)
Z = [('DCIN', B_Cu, [(3.8, 21.4), (7.4, 21.4), (7.4, 27.3), (3.6, 27.3)]),
     ('DCIN_F', B_Cu, [(3.3, 29.7), (7.5, 29.7), (7.5, 31.9), (6.2, 32.6), (6.2, 35.6), (5.4, 37.9), (3.3, 37.9)]),
     ('VMID', B_Cu, [(2, 38.6), (4.2, 38.6), (4.2, 41.2), (6, 41.2), (6, 43.3), (9.5, 43.3), (9.5, 47.9), (8.2, 47.9), (6.3, 46.2), (4.8, 46.2), (4.8, 44.2), (2, 43.8)]),
     ('V9', B_Cu, [(3.6, 46.8), (5.5, 46.8), (5.5, 48.2), (9.75, 48.2), (9.75, 49.8), (7.3, 50.2), (7.3, 57), (2, 57), (2, 48.2), (3.6, 48.2)]),
     ('V9', F_Cu, [(2.5, 51), (10.6, 51), (10.6, 27.8), (14, 27.8), (14, 57), (2.5, 57)]),
     ('V9', B_Cu, [(10.6, 27.9), (13.7, 27.9), (13.7, 31.9), (10.6, 31.9)]),
     ('V9_F', B_Cu, [(14.4, 28.1), (21.4, 28.1), (21.4, 37.7), (18.4, 37.7), (18.4, 31.9), (14.4, 31.9)]),
     ('BUCK_IN', B_Cu, [(22.7, 34.3), (28.7, 34.3), (28.7, 35.5), (25.6, 35.8), (25.6, 43.6), (22.1, 44), (19.7, 43.7), (19.7, 41.8), (22.7, 41.6)]),
     ('SW', B_Cu, [(24.2, 43.85), (26.35, 43.85), (26.35, 46.5), (28.6, 47.5), (28.6, 49), (28, 51), (24, 51), (24, 49.7), (25.55, 48.4), (25.55, 44.55), (24.2, 44.55)]),
     ('3V3_REG', B_Cu, [(18, 53.8), (23, 53.8), (23.2, 53.3), (28.2, 53.3), (28.2, 55.3), (24.2, 56.2), (24.2, 59.5), (21.8, 59.5), (21.8, 56.1), (18, 56.1)]),
     ('+3V3', B_Cu, [(25, 56.9), (30.4, 56.9), (30.4, 59.7), (25, 59.7)])]
VIAS = [('V9', x, y) for x in (3.3, 4.6, 5.9) for y in (54, 55.5)] + [('V9', 11.3, y) for y in (28.7, 29.9, 31.1)] + [('V9', 12.6, 31.1)] + [('+3V3', x, y) for x in (27.4, 28.2) for y in (57.4, 58.3, 59.2)]
VIAS += [('GND', x, y) for x, y in ((20, 47.2), (21, 47.2), (22, 47.2), (23, 47.2), (24, 46.6), (20.5, 50), (21.8, 50), (19.2, 50), (23, 50.4), (9.2, 32), (8.2, 32), (9.9, 36), (25, 32.2), (26, 32.2), (25.5, 28.8))]
# ---- 선으로 잇는 그물: (그물 또는 부품.핀, 폭, 간격, 비아 비용, 아랫면 비용). 위에서부터 순서대로
B_, F_ = .4, 4                                               # 아랫면 우선 / 윗면 우선
def grp(names, w=.25, c=.16, v=12, e=1): return [(n, w, c, v, e) for n in names.split()]
LINES = grp('HSE_IN HSE_OUT C20.1 C21.1', .2, .16, 60, B_) + grp('USB_DP_C USB_DM_C PSRAM_CLK_M U5.6 PSRAM_IO0 PSRAM_IO1 PSRAM_IO2 PSRAM_IO3 PSRAM_CS', .15, .16, 15, 1)
LINES += grp('BUCK_FB U1.5 DZ1.2 Q3.1 R3.2 D3.1', .2) + grp('U1.6 BUCK_IN', .3) + grp('3V3_REG Q2_G') + grp('VMID', .4)
# 기타 입력(고임피던스): 아랫면, 넓은 간격, 비아를 되도록 안 씀
LINES += grp('U8.3 U9.3 C42.1 C46.1 IN_L IN_R J1_TIP J2_TIP', .25, .3, 80, B_)
LINES += grp('U10.2 U10.3 U10.5 U10.6 C50.1 C50.2 C54.1 C54.2 U8.2 U9.2 U8.5 U9.5 R40.2 R48.2 ADC_L ADC_R VCOM U2.2 U2.6', .2, .16, 25, 1)
LINES += grp('U10.1 U10.7 C53.2 C57.2 C44.2 C48.2 DAC_LP DAC_LN DAC_RP DAC_RN U8.6 U9.6 U11.3 U11.6 U12.12 U12.1 U12.16', .2, .16, 12, 1.5)
# 출력과 바이패스 선: 입력과 반대쪽인 윗면
LINES += grp('OUT_L OUT_R J3_TIP J4_TIP BYP', .3, .3, 12, 8)
LINES += grp('5VA_REG', .4) + grp('VREF +5VA +3V3C V9A', .3, .16, 12, 3) + grp('COIL_FX COIL_EXP', .4, .2, 12, 2) + grp('Q5.1 Q6.1 J2_DET J2_RING J4_RING EXP_WIPER EXP_PWR', .2, .16, 12, 3)
LINES += grp('VBUS', .5, .16, 12, 3) + grp('V9', .4, .16, 12, 3) + grp('VDDA', .25, .16, 12, 3)
DIG = 'USB_DP USB_DM SAI_MCLK MCLK SAI_BCK BCK1 BCK2 SAI_LRCK LRCK1 LRCK2 SAI_DAC DIN SAI_ADC DOUT SD_CK_M J7.5 SD_CMD SD_D0 SD_D1 SD_D2 SD_D3'
LINES += grp(DIG, .15, .16, 12, 1)

def inpoly(p, x, y):
    c = False
    for (x1, y1), (x2, y2) in zip(p, p[1:] + p[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c
L = []; nid = {}; key = lambda n: 'n%d' % nid.setdefault(n, len(nid)) if n else '-'
for f in b.GetFootprints():
    for p in f.Pads():
        bb = p.GetBoundingBox(); r = 0; x1, y1, x2, y2 = mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()); th = p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
        if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE: r = (x2 - x1) / 2; x1 = x2 = (x1 + x2) / 2; y1 = y2 = (y1 + y2) / 2
        if p.GetShape() == pcbnew.PAD_SHAPE_OVAL: r = min(x2 - x1, y2 - y1) / 2; x1 += r; x2 -= r; y1 += r; y2 -= r
        if p.GetNumber() == '' and not th: continue                # 납 인쇄용 조각
        n = key(p.GetNetname()) if p.GetNetname() else 'nc%s%s' % (f.GetReference(), p.GetNumber())
        L.append('S %s %d %.3f %.3f %.3f %.3f %.3f' % (n, 2 if th else (0 if p.IsOnLayer(F_Cu) else 1), x1, y1, x2, y2, r))
        if th: L.append('H %s %.3f %.3f %.3f' % (n, mm(p.GetPosition().x), mm(p.GetPosition().y), max(p.GetDrillSize().x, p.GetDrillSize().y) / 2e6))
for n, l, p in Z:
    y = min(q[1] for q in p)
    while y < max(q[1] for q in p):
        xs = [i / 10 for i in range(0, 1390) if inpoly(p, i / 10 + .001, y + .101)]
        if xs: L.append('Z %s %d %.2f %.2f %.2f %.2f 0' % (key(full[n]), l == B_Cu, min(xs), y - .07, max(xs), y + .27))
        y += .2
    z = pcbnew.ZONE(b); z.SetLayer(l); z.SetNet(net(n)); z.Outline().NewOutline(); [z.Outline().Append(P(*q)) for q in p]
    z.SetAssignedPriority(10); z.SetLocalClearance(FromMM(.16)); z.SetMinThickness(FromMM(.2)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); b.Add(z)
def via(n, x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(FromMM(.5)); v.SetDrill(FromMM(.3)); v.SetNet(n); b.Add(v)
for n, x, y in VIAS:
    via(net(n), x, y); L.append('S %s 2 %.2f %.2f %.2f %.2f .25' % (key(full[n]), x, y, x, y)); L.append('H %s %.2f %.2f .15' % (key(full[n]), x, y))
for q in ((-5, -5, 12, 12), (127.3, -5, 145, 12), (-5, -5, 1, 95), (138, -5, 145, 95), (-5, 88.5, 145, 95), (-5, -5, 145, 1.5), (36, 28, 103, 60)): L.append('E %g %g %g %g' % q)
for f in b.GetFootprints():                                       # 풋프린트 안의 배선 금지 구역(microSD)
    for z in f.Zones(): q = z.GetBoundingBox(); L.append('E %.2f %.2f %.2f %.2f' % (mm(q.GetLeft()) + .3, mm(q.GetTop()) + .3, mm(q.GetRight()) - .3, mm(q.GetBottom()) - .3))
# 안쪽 면으로 내려가는 비아: GND와 +3V3 패드마다
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname() in ('GND', '+3V3') and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and p.GetNumber(): L.append('V %s %.3f %.3f .3' % (key(p.GetNetname()), mm(p.GetPosition().x), mm(p.GetPosition().y)))
def netof(s):
    if '.' in s: r, n = s.split('.'); return next(p.GetNetname() for p in b.FindFootprintByReference(r).Pads() if p.GetNumber() == n)
    return full[s]
LOCK = {netof(q) for q in 'HSE_IN HSE_OUT C20.1 C21.1 U8.3 U9.3 C42.1 C46.1 IN_L IN_R J1_TIP J2_TIP BUCK_FB U1.6 BUCK_IN'.split()}   # 다시 긋지 않음
# 위 목록에 없는 그물은 짧은 것부터 모두
jobs = [(netof(n), *v) for n, *v in LINES]; seen = {q[0] for q in jobs} | {'GND', '+3V3', ''}; box = {}
for f in b.GetFootprints():
    for p in f.Pads(): box.setdefault(p.GetNetname(), []).append((mm(p.GetPosition().x), mm(p.GetPosition().y)))
span = lambda n: sum(max(q[i] for q in box[n]) - min(q[i] for q in box[n]) for i in (0, 1))
jobs += [(n, .15, .16, 12, 1) for n in sorted(box, key=span) if n not in seen and len(box[n]) > 1]
exe = pathlib.Path(tempfile.gettempdir()) / 'nam_router'
subprocess.run(['g++', '-O3', '-march=native', '-std=c++17', '-o', str(exe), str(HERE / 'router.cpp')], check=True)
inp = L + ['N %s %g %g %g %g %d' % (key(q[0]), *q[1:], q[0] in LOCK) for q in jobs]; name = {'n%d' % i: n for n, i in nid.items()}
out = subprocess.run([str(exe), sys.argv[1] if len(sys.argv) > 1 else '400'], input='\n'.join(inp), stdout=subprocess.PIPE, text=True, check=True).stdout; fail = 0
for l in out.splitlines():
    k, n, *v = l.split(); ni = nets[name[n]]
    if k == 'X': fail += 1; print('배선 실패', name[n], *v); continue
    v = [float(q) for q in v]
    if k == 'W': via(ni, *v); continue
    t = pcbnew.PCB_TRACK(b); t.SetLayer((F_Cu, B_Cu, In1_Cu)[int(v[0])]); t.SetStart(P(*v[1:3])); t.SetEnd(P(*v[3:5])); t.SetWidth(FromMM(v[5])); t.SetNet(ni); b.Add(t)
for r in ('U1', 'C5', 'C6', 'C7', 'C9', 'C10', 'D1', 'J6', 'U6'):                # 벅 루프와 서지 경로: GND 패드를 면에 완전히 붙임
    for p in b.FindFootprintByReference(r).Pads():
        if p.GetNetname() == 'GND': p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
# 바닥 면: In2 = GND 전체, In1 = +3V3, F·B 빈 곳 = GND
for l, n in ((In2_Cu, 'GND'), (In1_Cu, '+3V3'), (F_Cu, 'GND'), (B_Cu, 'GND')):
    z = pcbnew.ZONE(b); z.SetLayer(l); z.SetNet(net(n)); z.Outline().NewOutline(); [z.Outline().Append(P(*q)) for q in OUT]
    z.SetLocalClearance(FromMM(.16 if l == In1_Cu else .25)); z.SetMinThickness(FromMM(.2)); z.SetThermalReliefGap(FromMM(.25)); z.SetThermalReliefSpokeWidth(FromMM(.4)); b.Add(z)
pcbnew.SaveBoard(PCB, b); b = pcbnew.LoadBoard(PCB); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(PCB, b)
print('선 %d개, 실패 %d' % (len(out.splitlines()) - fail, fail))
