"""KiCad 연결 목록을 설계 문서(docs/platform-hardware.md)의 연결과 대조
kicad-cli sch export netlist -o /tmp/p.net platform.kicad_sch && python3 tools/check_net.py /tmp/p.net
아래 목록은 회로도 코드가 아니라 설계 문서를 보고 적은 것. 핀: FET 1G 2S 3D, PNP 1B 2E 3C, 다이오드 1K 2A"""
import sys
from ksch import parse, find
WANT = '''
DCIN        J5.1 F1.1
DCIN_F      F1.2 D1.1 Q1.3
Q1_G        Q1.1 R1.1 DZ1.2
VMID        Q1.2 DZ1.1 C1.1 Q2.2 DZ2.1 C2.1 Q3.2 R2.1 TP1.1
OVP_B       Q3.1 R2.2 R3.1
OVP_Z       R3.2 DZ3.1
Q2_G        Q2.1 Q3.3 DZ2.2 C2.2 C3.2 R4.1
V9          Q2.3 C3.1 R5.1 R6.1 FB1.1 D3.2 U2.8 U2.5 C11.1 R18.1 TP2.1
V9_SENSE    R6.2 R7.1 C4.1 U4.16
V9_F        FB1.2 C5.1 D2.2
BUCK_IN     D2.1 Q4.2 C6.1 C7.1 R11.1 U1.3
VBUS        Q4.3 R9.1 J6.A4 J6.A9 J6.B4 J6.B9 C41.1 D4.1 U6.5
Q4_G        Q4.1 D3.1 R8.1
VBUS_SENSE  R9.2 R10.1 U4.68
BUCK_EN     R11.2 U1.5
SW          U1.2 C8.2 L1.1
BST         U1.6 C8.1
3V3_REG     L1.2 R12.1 C9.1 C10.1 R14.1
BUCK_FB     U1.4 R12.2 R13.1
+3V3        R14.2 FB2.1 TP3.1 U4.6 U4.11 U4.27 U4.50 U4.75 U4.100 C22.1 C23.1 C24.1 C25.1 C26.1 C27.1 C28.1 R22.1 R23.1 R24.1 J8.1 U5.8 C36.1 C37.1 J7.4 C38.1 C39.1 R27.1 R28.1 R29.1 R30.1 R31.1 R32.1 K1.1 K2.1 K3.1 D5.1 D6.1 C72.1 R87.1 R89.1 SW1.S1 FB3.1 R99.1 R100.1 R91.1 R92.1 R93.1 R94.1 R95.1 R96.1 R97.1 R98.1
5VA_REG     U2.1 C13.1 R15.1 C14.1 R17.1
LDO_FB      U2.2 C13.2 R15.2 R16.1
LDO_NR      U2.6 C12.1
+5VA        R17.2 C15.1 U3.3 TP4.1 U7.24 C62.1 C63.1 R80.1
+3V3C       U3.2 C16.1 U7.7 C60.1 C61.1 R75.1 R76.1
V9A         R18.2 C17.1 TP5.1 U8.8 U9.8 U10.8 U11.8 C65.1 C66.1 C67.1 C68.1 U12.13 C69.1 R78.1
VDDA        FB2.2 C18.1 C19.1 U4.20 U4.21 C29.1 C30.1 C31.1 C32.1 R81.1 D7.2
GND         J5.3 D1.2 R1.2 C1.2 DZ3.2 R4.2 R5.2 R7.2 C4.2 C5.2 R8.2 R10.2 C6.2 C7.2 U1.1 R13.2 C9.2 C10.2 C11.2 C12.2 U2.3 U2.4 U2.9 R16.2 C14.2 C15.2 U3.1 C16.2 C17.2 C18.2 C19.2 TP6.1 U4.10 U4.26 U4.49 U4.74 U4.99 U4.19 C20.2 C21.2 C22.2 C23.2 C24.2 C25.2 C26.2 C27.2 C28.2 C29.2 C30.2 C31.2 C32.2 C33.2 C34.2 Y1.2 Y1.4 R19.2 C35.2 J8.3 U5.4 U5.9 C36.2 C37.2 J7.6 J7.10 J7.11 C38.2 C39.2 J6.A1 J6.A12 J6.B1 J6.B12 R33.2 C40.2 C41.2 D4.2 R34.2 R35.2 U6.2 U7.8 U7.16 U7.22 U7.23 U7.27 U7.28 C43.2 C45.2 C47.2 C49.2 R36.2 R41.2 R44.2 R49.2 R59.2 R67.2 R77.2 R79.2 U8.4 U9.4 U10.4 U11.4 J1.S J2.S J3.S J4.S J1.TN J2.TN K3.2 K3.5 Q5.2 Q6.2 R84.2 R86.2 D7.1 J10.2 J11.2 H1.1 D8.1 D9.1 J9.2 U12.4 U12.5 U12.6 U12.7 U12.8 U12.9 U12.10 U12.11 C58.2 C59.2 C60.2 C61.2 C62.2 C63.2 C64.2 C65.2 C66.2 C67.2 C68.2 C69.2 C70.2 C71.2 C72.2 C73.2 C74.2 C75.2 C76.2 C77.2 C78.2 C79.2 C80.2 C81.2 C82.2 C83.2 C84.2 SW1.C SW2.C SW3.C SW4.C SW1.MP SW2.MP SW3.MP SW4.MP
VCAP1       U4.48 C20.1
VCAP2       U4.73 C21.1
HSE_IN      U4.12 Y1.1 C33.1
HSE_OUT     U4.13 Y1.3 C34.1
MENU_SW     R19.1 R20.1 R21.1 SW1.S2
BOOT0       R20.2 U4.94
MENU_SW_M   R21.2 U4.7
NRST        U4.14 C35.1 J8.5
PA4_PU      R22.2 U4.28
PA15_PU     R23.2 U4.77
SWCLK       U4.76 J8.2
SWDIO       U4.72 J8.4
SWO         U4.89 J8.6
PSRAM_CS    U4.46 U5.1 R24.2
PSRAM_CLK_M U4.36 R25.1
PSRAM_CLK   R25.2 U5.6
PSRAM_IO0   U4.58 U5.5
PSRAM_IO1   U4.59 U5.2
PSRAM_IO2   U4.52 U5.3
PSRAM_IO3   U4.60 U5.7
SD_D0       U4.65 J7.7 R27.2
SD_D1       U4.66 J7.8 R28.2
SD_D2       U4.78 J7.1 R29.2
SD_D3       U4.79 J7.2 R30.2
SD_CMD      U4.83 J7.3 R31.2
SD_DET      U4.88 J7.9 R32.2
SD_CK_M     U4.80 R26.1
SD_CK       R26.2 J7.5
USB_DM_C    J6.A7 J6.B7 U6.1
USB_DP_C    J6.A6 J6.B6 U6.3
USB_DM      U6.6 U4.70
USB_DP      U6.4 U4.71
USB_CC1     J6.A5 R34.1
USB_CC2     J6.B5 R35.1
USB_SHIELD  J6.S1 R33.1 C40.1
SAI_MCLK    U4.1 R68.1
SAI_ADC     U4.2 R74.1
SAI_LRCK    U4.3 R71.1 R72.1
SAI_BCK     U4.4 R69.1 R70.1
SAI_DAC     U4.5 R73.1
CODEC_SCL   U4.95 U7.1 R75.2
CODEC_SDA   U4.96 U7.2 R76.2
CODEC_RST   U4.97 U7.15 R77.1
OLED_SCK    U4.42 J9.4
OLED_MOSI   U4.44 J9.3
OLED_CS     U4.45 J9.5
OLED_DC     U4.43 J9.6
OLED_RST    U4.40 J9.7
ENC0_A      U4.22 SW1.A R91.2 C73.1
ENC0_B      U4.23 SW1.B R92.2 C74.1
ENC1_A      U4.92 SW2.A R93.2 C75.1
ENC1_B      U4.93 SW2.B R94.2 C76.1
ENC2_A      U4.63 SW3.A R95.2 C77.1
ENC2_B      U4.64 SW3.B R96.2 C78.1
ENC3_A      U4.39 SW4.A R97.2 C79.1
ENC3_B      U4.41 SW4.B R98.2 C80.1
FSW_L       U4.61 J10.1 R99.2 C81.1
FSW_R       U4.62 J11.1 R100.2 C82.1
LED_L       U4.30 R101.1
LED_R       U4.31 R102.1
RELAY_FX    U4.84 R83.1
RELAY_EXP   U4.85 R85.1
PAD_J1      U4.37 R42.1
PAD_J2      U4.38 R50.1
DET_J2      U4.86 R88.2
DET_J4      U4.87 R90.2
EXP_ADC     U4.15 R82.2 C71.1 D7.3
MCLK        R68.2 U7.6 U7.9
BCK1        R69.2 U7.5
BCK2        R70.2 U7.10
LRCK1       R71.2 U7.4
LRCK2       R72.2 U7.11
DIN         R73.2 U7.12
DOUT        R74.2 U7.3
VCOM        U7.21 C58.1 C59.1
VREF_DIV    R78.2 R79.1 C64.1 U11.3
VREF        U11.1 U11.2 U11.5 TP7.1 R38.2 R46.2 U12.3 U12.14 R55.1 R63.1 C52.1 C56.1
SPARE       U11.6 U11.7
SW_VL       R80.2 C70.1 U12.12
IN_L        K1.4 R36.1 R37.1
IN_L1       R37.2 C42.1
IN_L2       C42.2 R38.1 C43.1 U8.3
IN_L3       U8.1 U8.2 R39.1
IN_L4       R39.2 R40.1 U8.5
PAD_L1      R40.2 U12.2
PAD_L2      R42.2 R41.1 U12.1
IN_L5       U8.6 U8.7 C44.1
IN_L6       C44.2 R43.1
ADC_L       R43.2 C45.1 U7.25
IN_R        K2.2 R44.1 R45.1
IN_R1       R45.2 C46.1
IN_R2       C46.2 R46.1 C47.1 U9.3
IN_R3       U9.1 U9.2 R47.1
IN_R4       R47.2 R48.1 U9.5
PAD_R1      R48.2 U12.15
PAD_R2      R50.2 R49.1 U12.16
IN_R5       U9.6 U9.7 C48.1
IN_R6       C48.2 R51.1
ADC_R       R51.2 C49.1 U7.26
DAC_LP      U7.20 R52.1
DAC_LN      U7.19 R53.1
OUT_L1      R52.2 R55.2 R56.1 C50.1
OUT_L2      R53.2 R54.1 R57.1 C50.2
OUT_L3      R56.2 C52.2 U10.3
OUT_L4      R57.2 C51.1 U10.2
OUT_L5      U10.1 R54.2 C51.2 C53.1
OUT_L6      C53.2 R58.1
OUT_L       R58.2 R59.1 K1.5
DAC_RP      U7.18 R60.1
DAC_RN      U7.17 R61.1
OUT_R1      R60.2 R63.2 R64.1 C54.1
OUT_R2      R61.2 R62.1 R65.1 C54.2
OUT_R3      R64.2 C56.2 U10.5
OUT_R4      R65.2 C55.1 U10.6
OUT_R5      U10.7 R62.2 C55.2 C57.1
OUT_R6      C57.2 R66.1
OUT_R       R66.2 R67.1 K3.4
J1_TIP      J1.T K1.3
J2_TIP      J2.T K2.3
J3_TIP      J3.T K1.6
J4_TIP      J4.T K3.3
J2_RING     J2.R K2.6
J4_RING     J4.R R89.2 R90.1
BYP         K1.2 K1.7 K3.6
J2_DET      K2.7 R87.2 R88.1
EXP_WIPER   K2.4 R82.1
EXP_PWR     K2.5 R81.2
COIL_FX     K1.8 K3.8 Q5.3 D5.2
COIL_EXP    K2.8 Q6.3 D6.2
GATE_FX     R83.2 R84.1 Q5.1
GATE_EXP    R85.2 R86.1 Q6.1
OLED_VCC    FB3.2 C83.1 C84.1 J9.1
LED_L1      R101.2 D8.2
LED_R1      R102.2 D9.2
'''
net = parse(open(sys.argv[1]).read())
got = {}
for n in find(find(net, 'nets')[0], 'net'):
    pins = frozenset('%s.%s' % (find(x, 'ref')[0][1], find(x, 'pin')[0][1]) for x in find(n, 'node'))
    name = find(n, 'name')[0][1]
    if not name.startswith('unconnected-'): got[pins] = name.split('/')[-1]
want = {frozenset(l.split()[1:]): l.split()[0] for l in WANT.strip().splitlines()}
bad = 0
for p, name in want.items():
    if p not in got:
        bad += 1; print('다름', name, '설계:', sorted(p), '회로도:', [sorted(g) for g in got if g & p])
for p, name in got.items():
    if p in want:
        if p == {next(iter(p))} and want[p] != name: bad += 1; print('이름 다름', name, want[p], sorted(p))
    else: bad += 1; print('설계 목록에 없음', name, sorted(p))
print('그물 %d개, 핀 %d개: %s' % (len(got), sum(map(len, got)), '모두 일치' if not bad else '불일치 %d' % bad))
nofp = [find(c, 'ref')[0][1] for c in find(find(net, 'components')[0], 'comp') if not find(c, 'footprint')]
print('풋프린트 미정:', nofp)
# 풋프린트 패드 번호가 심볼 핀을 모두 포함하는지
import pathlib, re
for c in find(find(net, 'components')[0], 'comp'):
    ref, fp = find(c, 'ref')[0][1], find(c, 'footprint')
    if not fp or not fp[0][1:]: continue
    lib, name = fp[0][1].split(':'); f = (pathlib.Path(__file__).resolve().parent.parent if lib == 'platform' else pathlib.Path('/usr/share/kicad/footprints')) / (lib + '.pretty') / (name + '.kicad_mod')
    if not f.exists(): bad += 1; print('풋프린트 파일 없음', ref, fp[0][1]); continue
    pads = set(re.findall(r'\(pad "([^"]*)"', f.read_text())) - {''}
    pins = {find(x, 'pin')[0][1] for n in find(find(net, 'nets')[0], 'net') for x in find(n, 'node') if find(x, 'ref')[0][1] == ref}
    if pins != pads: bad += pins > pads or bool(pins - pads); print('패드 차이', ref, name, '심볼에만', sorted(pins - pads), '풋프린트에만', sorted(pads - pins))
sys.exit(bool(bad))
