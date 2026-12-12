"""JLCPCB 주문 파일 생성: /usr/bin/python3 tools/fab.py  -> build/ (git 제외)
  platform-gerber.zip  기판 제작 (4층)
  platform-bom.csv, platform-cpl.csv  아랫면 SMD 조립 (손납땜 부품은 빠짐)
  platform-1to1.pdf    A4 1:1 종이 확인용 (배율 100%로 출력)
DRC 오류나 미연결, LCSC 번호가 없는 부품이 있으면 멈춥니다."""
import csv, json, pathlib, shutil, subprocess, sys, pcbnew
from pcbnew import VECTOR2I, FromMM
ROOT = pathlib.Path(__file__).resolve().parent.parent; PCB = ROOT / 'platform.kicad_pcb'; OUT = ROOT / 'build'
# 손으로 납땜하거나 부품이 아닌 것
HAND = {'J1', 'J2', 'J3', 'J4', 'J5', 'J8', 'J9', 'J10', 'J11', 'SW1', 'SW2', 'SW3', 'SW4', 'D8', 'D9', 'H1',
        'C5', 'C17', 'K1', 'K2', 'K3'}  # JLC Economic 조립 불가(Standard Only): 직접 납땜, 부품은 따로 구매
# (값, 패키지 글자) -> LCSC. 2026-12-08 부품 검색으로 값·전압·패키지 확인. 재고는 주문 때 다시 확인
R = {'0R link': 21189, '33R': 23140, '100R': 22775, '330R': 23138, '470R': 23179, '820R 1%': 23253, '1k': 21190, '4.7k': 23162, '5.1k': 23186, '7.50k 1%': 23234, '10k': 25804, '10.0k 1%': 25804, '33k 1%': 4216, '47k': 25819, '100k': 25803, '100k 1%': 25803, '150k': 22807, '160k 1%': 22813, '180k': 22827, '470k': 23178, '1M': 22935, '10M': 7250}
C = {'15p C0G': 1644, '100p C0G': 14858, '470p C0G': 27694, '1n C0G': 1636, '1.5n C0G': 880279, '1n': 1588, '4.7n': 53987, '4.7n 50V': 53987, '10n': 57112, '100n': 14663, '100n 50V': 14663, '1u': 15849, '1u 16V': 15849, '2.2u 10V': 23630}
PART = {(v, '0603'): n for v, n in {**R, **C}.items()} | {
    ('0R (test link)', '1206'): 17888, ('10R', '1206'): 17903, ('22n C0G', '1206'): 97929, ('10u 50V', '1206'): 13585, ('22u 10V', '1206'): 12891,
    ('220n 25V', '0805'): 5378, ('4.7u 10V', '0805'): 1779, ('4.7u 16V', '0805'): 1779, ('10u 10V', '0805'): 15850, ('10u 16V', '0805'): 15850,
    ('10u 16V', 'CP_Elec_4x5.4'): 3357, ('100u 25V', 'CP_Elec_6.3x7.7'): 72477, ('220u 25V', 'CP_Elec_8x10'): 72497,
    ('600R@100MHz', '0603'): 107335, ('600R@100MHz 0.5A', '0805'): 21519, ('100R@100MHz 0.8A', '0805'): 15957, ('3.3uH Isat 4A+', 'FNR5040S'): 167960, ('PTC 0.5A hold 30V+', '1812'): 12559, ('24.576MHz', '3225'): 70568,
    ('SMAJ18CA', 'SMA'): 151240, ('SS14', 'SMA'): 2480, ('1N5819WS', 'SOD-323'): 191023, ('SMF5.0CA', 'SOD-123F'): 364279, ('1N4148W', 'SOD-123'): 81598, ('BAT54S', 'SOT-23'): 7420333, ('BZT52C10', 'SOD-123'): 19077408, ('BZT52C13', 'SOD-123'): 19077411,
    ('AO3401A', 'SOT-23'): 15127, ('AO3400A', 'SOT-23'): 20917, ('MMBT5401', 'SOT-23'): 8326, ('HFD4/3-SR', 'HFD4'): 90259, ('TYPE-C-31-M-12', 'TYPE-C-31-M-12'): 165948, ('DM3AT-SF-PEJM5', 'DM3AT'): 114218,
    ('TPS563208DDCR', 'SOT-23-6'): 468250, ('TPS7A4901DGNR', 'HVSSOP-8'): 16430, ('XC6206P332MR', 'SOT-23-3'): 5446, ('STM32H723VGT6', 'LQFP-100'): 730142, ('APS6404L-3SQR-ZR', 'USON-8'): 3040877, ('USBLC6-2SC6', 'SOT-23-6'): 2687116,
    ('PCM3060PWR', 'TSSOP-28'): 2651841, ('TLV9162', 'SOIC-8'): 4368076, ('DG411', 'SOIC-16'): 17218}
# 아랫면 회전: JLC는 아랫면 각도를 KiCad와 반대 방향으로 돌리고, LCSC(EasyEDA) 풋프린트의 기준 방향이 KiCad와 다릅니다.
# JLC 각도 = (보정 - KiCad 각도) % 360. 보정값은 EasyEDA 풋프린트 1번 핀과 KiCad 1번 패드를 비교해 구함(2026-12-12),
# JLC 미리보기에서 Q1~Q4, U1, D2, D3로 확인. 2핀 부품은 180, 목록에 없는 부품은 아래 기본값.
ROT_FIX = {15127: 0, 8326: 0, 20917: 0, 7420333: 0, 5446: 0,   # SOT-23 (EasyEDA 1번 핀 오른쪽 아래)
           468250: 90, 16430: 90, 730142: 90, 3040877: 90,     # TSOT-23-6, HVSSOP-8, LQFP-100, USON-8 (1번 핀 왼쪽 아래)
           165948: 0, 114218: 180,                              # USB-C(대칭), microSD
           # EasyEDA 데이터를 못 받아 추정(같은 계열 규칙 적용). JLC 미리보기에서 1번 핀 확인 필요
           2687116: 90, 2651841: 90, 4368076: 90, 17218: 90, 70568: 180}
def jlc_rot(f, n):
    a = f.GetOrientationDegrees()
    return '%g' % (round((ROT_FIX.get(n, 180) - a) % 360) % 360 if f.GetLayer() == pcbnew.B_Cu else a % 360)
def run(*a): subprocess.run(['kicad-cli', *map(str, a)], check=True, stdout=subprocess.DEVNULL)

shutil.rmtree(OUT, ignore_errors=True); OUT.mkdir()
run('pcb', 'drc', '--severity-error', '--schematic-parity', '--format', 'json', '-o', OUT / 'drc.json', PCB); d = json.loads((OUT / 'drc.json').read_text())
bad = [len(d[k]) for k in ('violations', 'unconnected_items', 'schematic_parity')]
if any(bad): sys.exit('DRC 오류 %d, 미연결 %d, 회로도 불일치 %d: 주문 파일을 만들지 않음' % tuple(bad))
b = pcbnew.LoadBoard(str(PCB)); bom, cpl, miss = {}, [], []
for f in sorted(b.GetFootprints(), key=lambda f: (f.GetReference().rstrip('0123456789'), int(''.join(filter(str.isdigit, f.GetReference())) or 0))):
    r, v, fp = f.GetReference(), f.GetValue(), str(f.GetFPID().GetLibItemName())
    if r in HAND or r.startswith('TP'): continue
    n = next((n for (a, p), n in PART.items() if a == v and p in fp), None)
    if not n: miss.append('%s %s %s' % (r, v, fp)); continue
    bom.setdefault(n, [v, fp, []])[2].append(r); p = f.GetPosition()
    cpl.append([r, '%.4fmm' % (p.x / 1e6), '%.4fmm' % (-p.y / 1e6), 'Bottom' if f.GetLayer() == pcbnew.B_Cu else 'Top', jlc_rot(f, n)])
if miss: sys.exit('LCSC 번호 없음:\n' + '\n'.join(miss))
with open(OUT / 'platform-bom.csv', 'w', newline='') as h: csv.writer(h).writerows([['Comment', 'Designator', 'Footprint', 'LCSC Part #']] + [[v, ','.join(q), fp, 'C%d' % n] for n, (v, fp, q) in bom.items()])
with open(OUT / 'platform-cpl.csv', 'w', newline='') as h: csv.writer(h).writerows([['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation']] + cpl)
g = OUT / 'gerber'; g.mkdir()
run('pcb', 'export', 'gerbers', '--subtract-soldermask', '-l', 'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts', '-o', str(g) + '/', PCB)
run('pcb', 'export', 'drill', '--excellon-separate-th', '-o', str(g) + '/', PCB)
shutil.make_archive(str(OUT / 'platform-gerber'), 'zip', g)
# ---- 1:1 종이: 위에서 본 모습. 신용카드(85.6 x 54)로 출력 배율 확인
def rect(x1, y1, x2, y2, w=.2):
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_RECT); s.SetStart(VECTOR2I(FromMM(x1), FromMM(y1))); s.SetEnd(VECTOR2I(FromMM(x2), FromMM(y2))); s.SetLayer(pcbnew.Dwgs_User); s.SetWidth(FromMM(w)); b.Add(s)
def text(s, x, y, h=3):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetPosition(VECTOR2I(FromMM(x), FromMM(y))); t.SetTextSize(VECTOR2I(FromMM(h), FromMM(h))); t.SetTextThickness(FromMM(h / 8)); t.SetLayer(pcbnew.Dwgs_User); t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT); b.Add(t)
rect(30, 30, 169, 145); text('1590XX inside 139 x 115', 32, 142)
rect(67, 58.75, 132, 89.25); text('OLED HAT 65 x 30.5 (screw holes at rear)', 69, 66, 2); rect(72, 73.15, 127, 86.25); text('display area 55 x 13.1', 80, 80, 2)
rect(185, 35, 270.6, 89); text('CREDIT CARD 85.6 x 54', 190, 60); text('print at 100%', 190, 66)
for f in b.GetFootprints(): f.Value().SetVisible(False)
tmp = OUT / 'paper.kicad_pcb'; pcbnew.SaveBoard(str(tmp), b)
run('pcb', 'export', 'pdf', '--mode-single', '--black-and-white', '-l', 'Dwgs.User,Edge.Cuts,F.Mask,F.CrtYd,F.SilkS', '-o', OUT / 'platform-1to1.pdf', tmp)
for q in OUT.glob('paper.*'): q.unlink()
print('부품 %d종 %d개, 손납땜 %d개 -> %s' % (len(bom), len(cpl), len(HAND) - 1, OUT))
