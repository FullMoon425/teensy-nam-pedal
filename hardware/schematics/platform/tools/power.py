"""전원부 시트. 근거: docs/platform-hardware.md 2장"""
from ksch import *
R, C, CP, DS, DZ = 'Device:R', 'Device:C', 'Device:C_Polarized', 'Device:D_Schottky', 'Device:D_Zener'
R6, C6, C8, C12 = 'Resistor_SMD:R_0603_1608Metric', 'Capacitor_SMD:C_0603_1608Metric', 'Capacitor_SMD:C_0805_2012Metric', 'Capacitor_SMD:C_1206_3216Metric'
SOD, G = 'Diode_SMD:D_SOD-123', 2.54
UP = dict(ref_at=(0, -5.5), val_at=(0, -3.2), center=True)     # 가로 부품: 글자를 위에

def draw():
    s = Sheet('power', 'Power')
    tp = lambda ref, net, x, y: s.part(ref, 'Connector:TestPoint', net, x, y, fp='TestPoint:TestPoint_Pad_D1.5mm', ref_at=(1.5, -5), val_at=(1.5, -2.8))
    # ------------------------------------------------ 1. 입력 보호
    s.box(12.7, 17.78, 406.4, 99.06, '1. 9V input: reverse polarity, over-voltage cutoff (~14V), soft start')
    Y = 45.72
    # 3핀: 풋스위치용 2핀과 서로 바꿔 꽂지 못하게 함. DC 잭은 패널 고정, 센터 마이너스
    s.part('J5', 'Connector_Generic:Conn_01x03', 'DC 9V', 27.94, Y + G, mir='y', fp='Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical', ref_at=(3, -8), val_at=(3, -5.5)); s.nc('J5', 2); s.text('Panel DC jack, center-negative:\n1 = sleeve (+9V), 3 = center (GND)', 15, 60, 1.27)
    s.w(s.p('J5', 1), (43.18, Y)); s.w(s.p('J5', 3), (38.1, Y + 2 * G), (38.1, Y + 4 * G)); s.pwr('GND', 38.1, Y + 4 * G)
    s.label('DCIN', 36.83, Y)
    s.part('F1', 'Device:Polyfuse', 'PTC 0.5A hold 30V+', 46.99, Y, 90, fp='Fuse:Fuse_1812_4532Metric', **UP)
    s.w(s.p('F1', 2), (71.12, Y)); s.label('DCIN_F', 53.34, Y)
    s.hang('D1', 'Device:D_TVS', 'SMAJ18CA', 63.5, Y + G, fp='Diode_SMD:D_SMA'); s.w((63.5, Y), (63.5, Y + G))
    q = 76.2
    s.part('Q1', 'Transistor_FET:AO3401A', 'AO3401A', q, Y + G, 90, LCSC='C15127', ref_at=(0, -7), val_at=(0, -4.8), center=True)
    s.w(s.p('Q1', 3), (71.12, Y)); g1 = s.p('Q1', 1)
    s.hang('R1', R, '100k', q, g1[1] + G, fp=R6); s.w(g1, (q, g1[1] + G))
    s.hang('DZ1', DZ, 'BZT52C10', q + 12.7, Y, None, fp=SOD); s.w(g1, (q + 12.7, g1[1]))
    # VMID
    x2 = 190.5
    s.w(s.p('Q1', 2), (x2 - 5.08, Y)); s.label('VMID', 106.68, Y)
    s.hang('C1', C, '100n 50V', 104.14, Y + G, fp=C6); s.w((104.14, Y), (104.14, Y + G))
    tp('TP1', 'VMID', 119.38, Y)
    qx, B, GR = 137.16, Y + 10.16, Y + 15.24
    s.part('Q3', 'Transistor_BJT:MMBT3906', 'MMBT3906', qx, B, mir='x', ref_at=(4.5, -1.2), val_at=(4.5, 1.2))
    s.w(s.p('Q3', 2), (qx + G, Y))
    rb = qx - 12.7
    s.hang('R2', R, '10k', rb, Y + G, None, fp=R6); s.w((rb, Y), (rb, Y + G)); s.w((rb, B), s.p('Q3', 1))
    s.hang('R3', R, '4.7k', rb, B, None, fp=R6); s.hang('DZ3', DZ, 'BZT52C13', rb, B + 7.62, fp=SOD)
    # Q2 게이트 줄
    s.part('Q2', 'Transistor_FET:AO3401A', 'AO3401A', x2, Y + G, 90, 'y', LCSC='C15127', ref_at=(0, -7), val_at=(0, -4.8), center=True)
    s.w(s.p('Q3', 3), (x2 + 12.7, GR)); s.w(s.p('Q2', 1), (x2, GR)); s.label('Q2_G', 144.78, GR)
    for ref, lid, v, x, fp in (('C2', C, '220n 25V', x2 - 30.48, C8), ('DZ2', DZ, 'BZT52C10', x2 - 15.24, SOD)):
        e = s.hang(ref, lid, v, x, Y + 3.81, None, fp=fp); s.w((x, Y), (x, Y + 3.81)); s.w(e, (x, GR))
    xg = x2 + 12.7
    e = s.hang('C3', C, '4.7n 50V', xg, Y + 3.81, None, fp=C6); s.w((xg, Y), (xg, Y + 3.81)); s.w(e, (xg, GR))
    s.hang('R4', R, '470k', x2, GR + G, fp=R6); s.w((x2, GR), (x2, GR + G))
    # V9
    s.w(s.p('Q2', 3), (289.56, Y)); s.pwr('V9', 289.56, Y)
    s.pwr('FLAG', 279.4, Y); tp('TP2', 'V9', 220.98, Y)
    s.hang('R5', R, '10k', 231.14, Y + G, fp=R6); s.w((231.14, Y), (231.14, Y + G))
    s.w((256.54, Y), (256.54, Y + G)); s.hang('R6', R, '180k', 256.54, Y + G, None, fp=R6)
    m = Y + G + 7.62
    s.hang('R7', R, '47k', 256.54, m, fp=R6); s.w((256.54, m), (281.94, m)); s.hang('C4', C, '1n', 271.78, m, fp=C6)
    s.label('V9_SENSE', 281.94, m, 0, 'hierarchical_label')
    s.text('Keep VMID capacitance small (100n only).\nC2 must stay >= 40x C3, or Q2 turns on at plug-in.\nCenter-negative: jack pin 1 (center) = GND.\nC4 <= 1nF: fast power-fail detect for relay mute.', 300, 45, 1.5)
    # ------------------------------------------------ 2. 벅 + USB
    s.box(12.7, 104.14, 406.4, 187.96, '2. USB / 9V selection and 3.3V buck (runs from USB only, too)')
    Y = 129.54
    s.pwr('V9', 20.32, Y); s.w((20.32, Y), (30.48, Y))
    s.part('FB1', 'Device:FerriteBead', 'bead 2A+', 34.29, Y, 90, fp='Inductor_SMD:L_0805_2012Metric', **UP)
    s.w(s.p('FB1', 2), (60.96, Y)); s.label('V9_F', 39.37, Y)
    s.hang('C5', CP, '100u 25V', 50.8, Y + G, fp='Capacitor_SMD:CP_Elec_6.3x7.7'); s.w((50.8, Y), (50.8, Y + G))
    s.part('D2', DS, 'SS14', 64.77, Y, 180, fp='Diode_SMD:D_SMA', **UP)
    ux = 152.4
    s.w(s.p('D2', 1), (ux - 10.16, Y)); s.label('BUCK_IN', 82.55, Y); s.pwr('FLAG', 78.74, Y)
    # USB 경로
    yu = Y + 27.94; qx = 74.93
    s.pwr('VBUS', 22.86, yu); s.w((22.86, yu), (qx - 5.08, yu)); s.pwr('FLAG', 30.48, yu)
    s.part('Q4', 'Transistor_FET:AO3401A', 'AO3401A', qx, yu + G, 90, LCSC='C15127', ref_at=(0, -7), val_at=(0, -4.8), center=True)
    s.w(s.p('Q4', 3), (qx - 5.08, yu)); s.w(s.p('Q4', 2), (91.44, yu), (91.44, Y))
    g = s.p('Q4', 1); gy = g[1] + G
    s.w(g, (qx, gy)); s.hang('R8', R, '100k', qx, gy, fp=R6)
    s.part('D3', DS, 'BAT54WS', qx + 13.97, gy, 0, fp='Diode_SMD:D_SOD-323', ref_at=(0, 3), val_at=(0, 5.2), center=True)
    s.w((qx, gy), s.p('D3', 1)); s.w(s.p('D3', 2), (qx + 22.86, gy)); s.pwr('V9', qx + 22.86, gy)
    s.w((40.64, yu), (40.64, yu + G)); s.hang('R9', R, '100k', 40.64, yu + G, None, fp=R6); m = yu + G + 7.62
    s.hang('R10', R, '150k', 40.64, m, fp=R6); s.w((40.64, m), (48.26, m)); s.label('VBUS_SENSE', 48.26, m, 0, 'hierarchical_label')
    # 벅
    for ref, v, x, fp in (('C6', '10u 25V X7R', 101.6, C12), ('C7', '100n 50V', 119.38, C6)):
        s.hang(ref, C, v, x, Y + G, fp=fp); s.w((x, Y), (x, Y + G))
    s.part('U1', 'Regulator_Switching:TPS563208', 'TPS563208DDCR', ux, Y + G, LCSC='C468250', ref_at=(-7.6, -9.2), val_at=(-7.6, -7))
    s.pwr('GND', *s.p('U1', 1))
    s.part('R11', R, '100k', 134.62, Y + 3.81, 0, fp=R6, ref_at=(-6.5, -1.27), val_at=(-6.5, 1.27)); s.w((134.62, Y + 7.62), (139.7, Y + 7.62), (139.7, Y + 5.08), s.p('U1', 5))
    sw = s.p('U1', 2)
    s.w(sw, (182.88, Y)); s.label('SW', 171.45, Y)
    b = s.p('U1', 6); s.part('C8', C, '100n', 170.18, b[1], 90, fp=C6, ref_at=(0, 3.4), val_at=(0, 5.4), center=True); s.w(b, s.p('C8', 1)); s.w(s.p('C8', 2), (177.8, b[1]), (177.8, Y))
    s.part('L1', 'Device:L', '3.3uH Isat 4A+', 186.69, Y, 90, fp='Inductor_SMD:L_Changjiang_FNR5040S', **UP)
    s.w(s.p('L1', 2), (256.54, Y)); s.label('3V3_REG', 193.04, Y)
    fx = 205.74
    s.w((fx, Y), (fx, Y + G)); s.hang('R12', R, '33.2k 1%', fx, Y + G, None, fp=R6); m = Y + G + 7.62
    s.hang('R13', R, '10.0k 1%', fx, m, fp=R6); f = s.p('U1', 4); s.w(f, (165.1, f[1]), (165.1, m), (fx, m)); s.label('BUCK_FB', 180.34, m)
    for ref, x in (('C9', 223.52), ('C10', 241.3)): s.hang(ref, C, '22u 10V', x, Y + G, fp=C12); s.w((x, Y), (x, Y + G))
    s.part('R14', R, '0R (test link)', 260.35, Y, 90, fp='Resistor_SMD:R_1206_3216Metric', **UP)
    s.w(s.p('R14', 2), (294.64, Y)); s.pwr('+3V3', 294.64, Y); s.pwr('FLAG', 284.48, Y); tp('TP3', '+3V3', 271.78, Y)
    s.text('Vout = 0.768V x (1 + 33.2/10) = 3.32V', 300, 120, 1.5)
    s.text('BUCK_IN: 10u + 100n only (USB inrush limit).\nD3 must stay a diode: it turns Q4 off before V9\nexceeds VBUS, so 9V cannot reach the PC.', 300, 128, 1.5)
    # ------------------------------------------------ 3. 아날로그
    s.box(12.7, 193.04, 406.4, 243.84, '3. Analog rails: +5VA (codec VCC), +3V3C (codec VDD), V9A (op-amps), VDDA (MCU ADC)')
    Y = 210.82
    s.pwr('V9', 20.32, Y); ux = 60.96; s.w((20.32, Y), (ux - 10.16, Y))
    s.hang('C11', C, '10u 25V', 27.94, Y + G, fp=C12); s.w((27.94, Y), (27.94, Y + G))
    s.part('U2', 'platform:TPS7A4901DGN', 'TPS7A4901DGNR', ux, Y + 5.08, LCSC='C16430', ref_at=(-7.6, -11.5), val_at=(-7.6, -9.2))
    e = s.p('U2', 5); s.w(e, (48.26, e[1]), (48.26, Y))
    n = s.p('U2', 6); s.w(n, (38.1, n[1])); s.hang('C12', C, '10n', 38.1, n[1], fp=C6)
    n = s.p('U2', 3); s.w(n, (50.8, n[1] + 5.08)); s.pwr('GND', 50.8, n[1] + 5.08)
    a, b = s.p('U2', 4), s.p('U2', 9); s.w(a, b, (b[0], b[1] + 5.08)); s.pwr('GND', b[0], b[1] + 5.08)
    o = s.p('U2', 1); s.w(o, (129.54, Y)); s.label('5VA_REG', 73.66, Y); m = Y + G + 7.62
    for ref, lid, v, x in (('C13', C, '10n', 86.36), ('R15', R, '32.4k 1%', 99.06)): s.w((x, Y), (x, Y + G)); s.hang(ref, lid, v, x, Y + G, None, fp=C6 if lid == C else R6)
    f = s.p('U2', 2); s.w(f, (78.74, f[1]), (78.74, m), (99.06, m)); s.hang('R16', R, '10.0k 1%', 99.06, m, fp=R6)
    s.hang('C14', C, '10u 16V X7R', 114.3, Y + G, fp=C12); s.w((114.3, Y), (114.3, Y + G))
    s.part('R17', R, '0R link', 133.35, Y, 90, fp=R6, **UP)
    s.w(s.p('R17', 2), (175.26, Y)); s.pwr('+5VA', 144.78, Y); s.pwr('FLAG', 152.4, Y); tp('TP4', '5VA', 157.48, Y)
    s.hang('C15', C, '1u 16V', 165.1, Y + G, fp=C6); s.w((165.1, Y), (165.1, Y + G))
    s.part('U3', 'Regulator_Linear:XC6206PxxxMR', 'XC6206P332MR', 182.88, Y, ref_at=(-6, -7.5), val_at=(-6, -5.2)); s.pwr('GND', *s.p('U3', 1))
    s.w(s.p('U3', 2), (210.82, Y)); s.pwr('+3V3C', 210.82, Y)
    s.hang('C16', C, '1u 16V', 200.66, Y + G, fp=C6); s.w((200.66, Y), (200.66, Y + G))
    x = 238.76
    s.pwr('V9', x - 5.08, Y); s.w((x - 5.08, Y), (x + 5.08, Y)); s.part('R18', R, '10R', x + 8.89, Y, 90, fp='Resistor_SMD:R_1206_3216Metric', **UP)
    s.w(s.p('R18', 2), (x + 43.18, Y)); s.pwr('V9A', x + 43.18, Y); s.pwr('FLAG', x + 35.56, Y); tp('TP5', 'V9A', x + 27.94, Y)
    s.hang('C17', CP, '220u 25V', x + 17.78, Y + G, fp='Capacitor_SMD:CP_Elec_8x10'); s.w((x + 17.78, Y), (x + 17.78, Y + G))
    x = 307.34
    s.pwr('+3V3', x - 7.62, Y); s.w((x - 7.62, Y), (x + 5.08, Y)); s.part('FB2', 'Device:FerriteBead', '600R@100MHz', x + 8.89, Y, 90, fp='Inductor_SMD:L_0603_1608Metric', **UP)
    s.w(s.p('FB2', 2), (x + 55.88, Y)); s.pwr('VDDA', x + 55.88, Y); s.pwr('FLAG', x + 45.72, Y)
    for ref, v, dx, fp in (('C18', '10u 16V', 17.78, C8), ('C19', '100n', 33.02, C6)): s.hang(ref, C, v, x + dx, Y + G, fp=fp); s.w((x + dx, Y), (x + dx, Y + G))
    s.w((383.54, Y), (393.7, Y)); tp('TP6', 'GND', 383.54, Y); s.pwr('FLAG', 393.7, Y); s.w((388.62, Y), (388.62, Y + G)); s.pwr('GND', 388.62, Y + G)
    s.text('Vout = 1.185V x (1 + 32.4/10) = 5.02V. U2 pin 7: do not connect.', 130, 232, 1.5)
    s.text('Vref buffer is on the codec sheet.', 250, 232, 1.5)
    s.save()
    return s
