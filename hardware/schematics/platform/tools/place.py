"""PCB 1차 배치 생성 (배선 전): kicad-cli sch export netlist -o /tmp/p.net platform.kicad_sch && /usr/bin/python3 tools/place.py /tmp/p.net
주의: platform.kicad_pcb를 새로 만듭니다. 배선을 시작한 뒤에는 실행하지 마세요(파일이 있으면 --force 필요).
좌표 = 1590XX 안쪽 윗면 기준(mm, 왼쪽 뒤 = 0,0, 위에서 본 모습). 기판 윗면(F)은 인코더·LED, 아랫면(B)은 나머지 전부."""
import sys, math, pathlib, pcbnew
from pcbnew import VECTOR2I, FromMM
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ksch import parse, find, HERE
OUT = HERE / 'platform.kicad_pcb'
if OUT.exists() and '--force' not in sys.argv: sys.exit('platform.kicad_pcb가 이미 있음 (--force로 덮어씀)')
OFF = 30
OUTLINE = [(12, 1.5), (127.3, 1.5), (127.3, 12), (138, 12), (138, 88.5), (1, 88.5), (1, 12), (12, 12)]
HOLE = (36, 28, 103, 60)                                   # OLED HAT 자리
KEEP = [(10, 0, 28, 26)]                                   # 패널 DC 잭 몸통
# 고정 부품: ref -> (중심 x, y, 회전, 면). 중심 = 코트야드 중심(잭·인코더·LED·헤더는 따로 계산)
E_X = (18.5, 52.5, 86.5, 120.5)
ANCH = {'U4': (35.5, 72, 0), 'J7': (69.5, 79.6, 180), 'U7': (103.5, 70, None), 'K3': (110, 32.8, 90), 'K1': (121, 32.8, 90), 'K2': (132, 32.8, 90),
        'U10': (109.5, 47.5, 90), 'U8': (121, 45, 90), 'U9': (131.5, 45, 90), 'U12': (126, 57, 90), 'U11': (134, 69, 90), 'U2': (120.5, 71.5, 0), 'C17': (131.5, 83.5, 0), 'C53': (110, 64.3, 90), 'R37': (114.6, 40, 90), 'R36': (116.3, 40, 90),   # C53(출력)은 C42·R37(기타 입력)에서 멀리
        # MCU·코덱 디커플링은 핀 바로 옆, 크리스털은 인코더 고정핀 안쪽, USB 보호 칩은 커넥터 옆
        'C22': (25.95, 74.3, 270), 'Y1': (24.5, 68.4, None), 'C32': (25.1, 65.6, 180), 'C30': (25.1, 64, 180), 'C23': (29.2, 61.7, 180), 'C20': (39.7, 61.7, 180), 'C24': (42.8, 61.7, 0), 'C21': (45.9, 76.6, 0), 'C25': (45.9, 78.2, 0), 'C26': (30.3, 81.6, 0),
        'C58': (109, 69.5, 0), 'C62': (109, 71.1, 0), 'C45': (109, 72.7, 0), 'C49': (109, 74.3, 0), 'U6': (36, 14, 270),
        # 직렬 저항은 신호를 내보내는 핀 옆
        'R68': (24.5, 79.6, 180), 'R69': (24.5, 81.2, 180), 'R70': (24.5, 82.8, 180), 'R73': (24.5, 84.4, 180), 'R71': (27.7, 83.3, 180), 'R72': (27.7, 84.9, 180), 'R26': (39.5, 82.5, 270), 'R25': (36, 61.7, 0), 'R6': (9, 53.2, 0), 'R7': (14.4, 53.2, 0),
        # 전원부: 전류가 흐르는 순서대로 손으로 배치. 벅은 C7이 VIN-GND 핀에 붙고 SW는 칩 아래로 L1까지
        'F1': (5.5, 28.5, 270), 'D1': (6.5, 34.2, 0), 'Q1': (4.5, 38.2, 90), 'DZ1': (9, 38.2, 180), 'R1': (9, 40.3, 0), 'TP1': (3.1, 42.3, 0), 'C1': (6.2, 42.3, 0), 'Q2': (4.5, 46.4, 270),
        'DZ2': (10, 44.8, 0), 'C2': (10, 47.1, 0), 'C3': (10, 49, 0), 'R4': (13.6, 49, 0), 'Q3': (15, 45.6, 180), 'R2': (18.6, 45.6, 90), 'R3': (18.6, 42.3, 90), 'DZ3': (15, 42, 180), 'R5': (7.5, 51.3, 0), 'TP2': (3.3, 50.6, 0),
        'FB1': (14, 29.2, 0), 'C5': (22, 30.6, 0), 'D2': (22, 36.3, 180), 'Q4': (29, 35.9, 0), 'R8': (28.6, 38.5, 0), 'D3': (28.6, 40.35, 180),
        'U1': (26, 44.2, 0), 'C7': (22.9, 44.2, 270), 'C6': (20.9, 44.2, 270), 'L1': (26, 52.2, 270), 'C8': (27.9, 47.6, 270), 'C9': (21.8, 53.2, 90), 'C10': (19.2, 53.2, 90),
        'R13': (30, 42.4, 0), 'R12': (30, 44.1, 180), 'R11': (30.3, 45.8, 180), 'R14': (24.5, 58.2, 0), 'TP3': (29.4, 58.3, 0), 'J5': (5.2, 20, 90), 'J10': (51, 84.7, 0), 'J11': (88, 84.7, 0), 'J8': (69.5, 63, 90), 'H1': (5.5, 84, 0)}
NEAR = dict(C22='U4.11', C23='U4.27', C24='U4.50', C25='U4.75', C26='U4.100', C20='U4.48', C21='U4.73', C29='U4.21', C30='U4.21', C31='U4.20', C32='U4.20', C27='U4.50', C28='U4.11',
            C36='U5.8', C37='U5.8', C38='J7.4', C39='J7.4', C65='U8.8', C66='U9.8', C67='U10.8', C68='U11.8', C69='U12.13', C70='U12.12', C61='U7.7', C60='U7.7', C62='U7.24', C63='U7.24', C58='U7.21', C59='U7.21',
            C72='K1.1', R58='C53.2', R59='C53.2', R74='U7.3', R43='U7.25', C45='U7.25', R51='U7.26', C49='U7.26', C4='U4.16', R9='Q4.3', R10='Q4.3', C11='U2.8', C14='U2.1', C15='U3.3', C16='U3.2', FB2='U4.21', C18='U4.21', C19='U4.21', C83='J9.1', C84='J9.1', C41='J6.A4', D4='J6.A4', D7='U4.15', C71='U4.15', TP6='U2.4')
# 오디오는 다른 부품보다 먼저: 코덱 주변 -> 입력 버퍼 -> 출력 필터
FIRST = ['C62', 'C61', 'C58', 'C45', 'C49', 'R43', 'R51', 'R74', 'C63', 'C59', 'C60', 'C65', 'C66', 'C67', 'C69', 'C70', 'C43', 'R38', 'C42', 'R39', 'R40', 'C47', 'R46', 'C46', 'R45',
         'R44', 'R47', 'R48', 'C51', 'C52', 'R56', 'R57', 'C50', 'R54', 'R55', 'R52', 'R53', 'C55', 'C56', 'R64', 'R65', 'C54', 'R62', 'R63', 'R60', 'R61', 'R58', 'R59', 'C57', 'R66',
         'R67', 'C44', 'C48', 'R80', 'R41', 'R42', 'R49', 'R50', 'C68', 'R79', 'R78', 'C64', 'C20', 'C21', 'C24', 'C22', 'C23', 'C25', 'C26', 'C30', 'C32', 'C29', 'C31', 'FB2', 'Y1', 'C33',
         'C34', 'U5', 'C36', 'U6', 'D4', 'C14', 'C11', 'C13', 'R15', 'R16', 'C12', 'U3']
POWER = {'GND', '+3V3', '+5VA', '+3V3C', 'V9A', 'VDDA', 'V9', 'VREF', 'VBUS'}

net = parse(open(sys.argv[1]).read())
b = pcbnew.NewBoard(str(OUT)); b.SetCopperLayerCount(4)
b.SetLayerName(pcbnew.In1_Cu, 'PWR'); b.SetLayerName(pcbnew.In2_Cu, 'GND')   # 부품이 아랫면이라 GND는 아랫면 옆 층
mm = lambda v: v / 1e6
P = lambda x, y: VECTOR2I(FromMM(x + OFF), FromMM(y + OFF))
fps, pins = {}, {}
for c in find(find(net, 'components')[0], 'comp'):
    ref = str(find(c, 'ref')[0][1]); lib, name = find(c, 'footprint')[0][1].split(':')
    f = pcbnew.FootprintLoad(str(HERE / 'platform.pretty') if lib == 'platform' else '/usr/share/kicad/footprints/%s.pretty' % lib, name)
    f.SetFPID(pcbnew.LIB_ID(lib, name)); f.SetReference(ref); f.SetValue(str(find(c, 'value')[0][1]))
    f.SetPath(pcbnew.KIID_PATH(str(find(find(c, 'sheetpath')[0], 'tstamps')[0][1]) + str(find(c, 'tstamps')[0][1])))
    b.Add(f); fps[ref] = f
for n in find(find(net, 'nets')[0], 'net'):
    full = str(find(n, 'name')[0][1]); ni = pcbnew.NETINFO_ITEM(b, full); b.Add(ni)
    for x in find(n, 'node'):
        ref, num = str(find(x, 'ref')[0][1]), str(find(x, 'pin')[0][1]); pins[ref, num] = full.split('/')[-1]
        for p in fps[ref].Pads():
            if p.GetNumber() == num: p.SetNet(ni)
TOP = {'SW1', 'SW2', 'SW3', 'SW4', 'D8', 'D9', 'J9'}        # J9: 윗면에서 HAT 헤더 핀을 꽂음
for r, f in fps.items():
    if r not in TOP: f.Flip(VECTOR2I(0, 0), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
ROTS = (0, 90, 180, 270)
geo = {}                                                    # (ref, 회전) -> (외곽, {패드: (x, y)})
def G(ref, rot):
    if (ref, rot) not in geo:
        f = fps[ref]; f.SetPosition(VECTOR2I(0, 0)); f.SetOrientationDegrees(rot)
        f.BuildCourtyardCaches(); bb = f.GetCourtyard(f.GetLayer() == pcbnew.B_Cu and pcbnew.B_CrtYd or pcbnew.F_CrtYd).BBox()
        geo[ref, rot] = ((mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())), [(p.GetNumber(), mm(p.GetPosition().x), mm(p.GetPosition().y), mm(max(p.GetSize().x, p.GetSize().y)) / 2) for p in f.Pads()])
    return geo[ref, rot]
occ, padpos, done = [], {}, {}
for r_ in fps:                                              # 먼저 모두 재 둠(재는 동안 부품이 원점으로 움직임)
    for q_ in ROTS: G(r_, q_)
def put(ref, x, y, rot, box=True, m=0.0):
    f = fps[ref]; bb, pads = G(ref, rot); f.SetOrientationDegrees(rot); f.SetPosition(P(x, y)); done[ref] = (x, y, rot)
    for n, px, py, r in pads:
        padpos.setdefault(pins.get((ref, n)), []).append((x + px, y + py, ref, n))
        if not box and n: occ.append((x + px - r - .4, y + py - r - .4, x + px + r + .4, y + py + r + .4))
    if box: occ.append((x + bb[0] - m, y + bb[1] - m, x + bb[2] + m, y + bb[3] + m))
def center(ref, x, y, rot):
    bb = G(ref, rot)[0]; return x - (bb[0] + bb[2]) / 2, y - (bb[1] + bb[3]) / 2
# 윗면 부품: 아랫면에서는 핀만 장애물
for i, x in enumerate(E_X):
    c = fps['SW%d' % (i + 1)]; put('SW%d' % (i + 1), x - 2.5, 72 + 7.5, 90, False)
put('D8', 34 - 1.27, 85, 0, False); put('D9', 105 - 1.27, 85, 0, False); put('J9', 33, 39.3, 0, False)
# 뒤쪽 잭: 하우징 앞면이 벽에서 3mm, T 핀은 벽에서 19.7mm. 아랫면이라 좌우가 뒤집힘
for ref, x in (('J3', 54), ('J4', 75), ('J2', 96), ('J1', 117)):
    for rot in (90, 270):
        pd = {n: (px, py) for n, px, py, r in G(ref, rot)[1]}
        if pd['S'][1] < pd['T'][1]: put(ref, x - (pd['T'][0] + pd['TN'][0]) / 2, 19.7 - pd['T'][1], rot)
    occ.append((x - 10.2, 0, x + 10.2, 27))
for rot in (0, 180):                                        # USB-C: 신호 패드가 안쪽(앞), 입구가 뒤쪽 벽
    pd = {n: (px, py) for n, px, py, r in G('J6', rot)[1]}
    if pd['A6'][1] > 0: put('J6', 36, 5.2, rot)
occ.append((29, 0, 43, 4)); occ += KEEP
def cost(ref, x, y, rot):
    t = 0
    for n, px, py, r in G(ref, rot)[1]:
        nm = pins.get((ref, n)); L = [q for q in padpos.get(nm, []) if q[2] != ref]
        if not L or nm == 'GND' or nm is None: continue
        t += (.15 if nm in POWER else 1) * min(math.hypot(x + px - a, y + py - c) for a, c, _, _ in L)
    return t
for ref, (x, y, rot) in ANCH.items():
    if rot is None:
        rot = min((0, 90, 180, 270), key=lambda r: cost(ref, *center(ref, x, y, r), r)) if ref != 'U7' else next(r for r in (0, 180) if dict((n, px) for n, px, py, q in G('U7', r)[1])['21'] > 0)
    put(ref, *center(ref, x, y, rot), rot, m={'U4': 2, 'U7': .8}.get(ref, 0))
occ += [(22.5, 34, 25.8, 44), (1.8, 38.4, 9.7, 48), (1.8, 46.6, 7.5, 57.2), (14.2, 27.9, 21.6, 37.9), (23.8, 43.6, 28.8, 51.2), (17.8, 53.5, 28.4, 59.7)]   # route.py의 전원 구리 면 자리
def inside(a):
    x1, y1, x2, y2 = a
    if x1 < 1.6 or x2 > 137.4 or y1 < 2.1 or y2 > 87.9: return False
    if y1 < 12.6 and (x1 < 12.6 or x2 > 126.7): return False
    return not (x1 < HOLE[2] + .6 and x2 > HOLE[0] - .6 and y1 < HOLE[3] + .6 and y2 > HOLE[1] - .6)
def auto(ref):
    tgt = None; L = []
    if ref in NEAR:
        r, n = NEAR[ref].split('.'); L = [q for q in padpos[pins[r, n]] if q[2] == r and q[3] == n]
    if L: tgt = L[0][:2]
    else:
        for n, *_ in G(ref, 0)[1]:
            nm = pins.get((ref, n)); L += [q for q in padpos.get(nm, []) if nm not in POWER and nm]
        if not L: L = [q for n, *_ in G(ref, 0)[1] for q in padpos.get(pins.get((ref, n)), []) if pins.get((ref, n)) != 'GND']
        tgt = (sum(q[0] for q in L) / len(L), sum(q[1] for q in L) / len(L)) if L else (20, 50)
    best = None
    for R in (9, 18, 40, 90):
        st = .5 if R < 20 else 1; k = int(R / st); cand = []
        for rot in (0, 90, 180, 270):
            for i in range(-k, k + 1):
                for j in range(-k, k + 1):
                    x, y = round((tgt[0] + i * st) * 4) / 4, round((tgt[1] + j * st) * 4) / 4; bb = G(ref, rot)[0]; g = .12
                    a = (x + bb[0] - g, y + bb[1] - g, x + bb[2] + g, y + bb[3] + g)
                    if not inside(a) or any(a[0] < o[2] and a[2] > o[0] and a[1] < o[3] and a[3] > o[1] for o in occ): continue
                    if ref in NEAR:
                        nm = pins[tuple(NEAR[ref].split('.'))]; c = min([math.hypot(x + px - tgt[0], y + py - tgt[1]) for n, px, py, r in G(ref, rot)[1] if pins.get((ref, n)) == nm] or [math.hypot(x - tgt[0], y - tgt[1])])
                    else: c = cost(ref, x, y, rot)
                    cand.append((c, x, y, rot))
        if cand: best = min(cand); break
    if not best: print('자리 없음', ref); return
    put(ref, *best[1:], m=.12)
for r in FIRST:
    if r not in done: auto(r)
left = [r for r in fps if r not in done]
def link(ref):
    s = 0
    for (r, n), nm in pins.items():
        if r == ref and nm in padpos: s += 0 if nm == 'GND' else .1 if nm in POWER else 1
    return s + (5 if ref in NEAR and NEAR[ref].split('.')[0] in done else 0) - (3 if ref.startswith('TP') else 0)
while left:
    r = max(left, key=lambda q: (link(q), -len(q))); left.remove(r); auto(r)
# 외곽, 구멍 (구리 면과 배선은 route.py)
def line(p, q):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(P(*p)); s.SetEnd(P(*q)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(FromMM(.1)); b.Add(s)
for a, c in zip(OUTLINE, OUTLINE[1:] + OUTLINE[:1]): line(a, c)
h = [(HOLE[0], HOLE[1]), (HOLE[2], HOLE[1]), (HOLE[2], HOLE[3]), (HOLE[0], HOLE[3])]
for a, c in zip(h, h[1:] + h[:1]): line(a, c)
for f in fps.values():
    f.Reference().SetTextSize(VECTOR2I(FromMM(.8), FromMM(.8))); f.Reference().SetTextThickness(FromMM(.12)); f.Value().SetVisible(False)
b.BuildConnectivity()
pcbnew.SaveBoard(str(OUT), b)
wl = sum(min(math.hypot(q[0] - w[0], q[1] - w[1]) for w in L if w is not q) for nm, L in padpos.items() if nm and nm != 'GND' and len(L) > 1 for q in L)
print('배치 %d / %d개, 배선 길이 지표 %.0f' % (len(done), len(fps), wl))
for r, t in sorted(NEAR.items()):
    if r in done:
        rr, n = t.split('.'); q = next(q for q in padpos[pins[rr, n]] if q[2] == rr and q[3] == n); d = min([math.hypot(w[0] - q[0], w[1] - q[1]) for w in padpos[pins[rr, n]] if w[2] == r] or [0])
        if d > 4: print('멀다', r, t, round(d, 1))
