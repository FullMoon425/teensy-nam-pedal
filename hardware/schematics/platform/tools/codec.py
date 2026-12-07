"""코덱 시트: 입력 버퍼·패드 2벌, PCM3060, 출력 필터 2벌, Vref. 근거: docs/platform-hardware.md 2-4, 3, 4, 5장"""
from ksch import *
from power import R, C, CP, R6, C6, C8, C12, G
OA, SW = 'Amplifier_Operational:TL072', 'Analog_Switch:DG411xY'
OAK = dict(fp='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', ds='https://www.ti.com/lit/ds/symlink/tlv9162.pdf', desc='Dual 16V RRIO low-noise op amp', LCSC='C4368076')
SWK = dict(fp='Package_SO:SOIC-16_3.9x9.9mm_P1.27mm', ds='https://www.vishay.com/docs/61564/dg411.pdf', LCSC='C17218')
E10 = 'Capacitor_SMD:CP_Elec_4x5.4'
UP = dict(ref_at=(0, -4.6), val_at=(0, -2.4), center=True)
UPC = dict(ref_at=(0, -5.8), val_at=(0, -3.6), center=True)

def draw():
    s = Sheet('codec', 'Codec, input and output buffers')
    def h(ref, lid, v, x, y, fp, **k):      # 가로 2핀 부품, 왼쪽이 1번
        s.part(ref, lid, v, x, y, 90, fp=fp, **(k or (UP if lid == R else UPC))); return s.p(ref, 1), s.p(ref, 2)
    def opamp(ref, unit, x, y, follower=True):
        s.part(ref, OA, 'TLV9162', x, y, unit=unit, ref_at=(0, -6.5), val_at=(0, -4.3), **OAK)
        o, p, n = {1: (1, 3, 2), 2: (7, 5, 6)}[unit]; o, p, n = s.p(ref, o), s.p(ref, p), s.p(ref, n)
        if follower: s.w(n, (n[0], y + 7.62), (o[0], y + 7.62), o)
        return p, n, o

    # ------------------------------------------------ 입력
    s.box(12.7, 12.7, 203.2, 152.4, 'Input buffers: 0.9M input, pad 0 / -6dB (GPIO low = pad on)')
    def inp(y, net, u, r, c, su, pad, adc):
        s.label(net, 22.86, y, 180, 'hierarchical_label', 'input'); R_ = lambda i: 'R%d' % (r + i); C_ = lambda i: 'C%d' % (c + i)
        s.hang(R_(0), R, '10M', 30.48, y, fp=R6); a, b = h(R_(1), R, '1k', 40.64, y, R6); s.w((22.86, y), a)
        a, d = h(C_(0), C, '22n C0G', 53.34, y, C12); s.w(b, a)
        p, n, o = opamp(u, 1, 91.44, y + G); s.w(d, p)
        s.hang(R_(2), R, '1M', 62.23, y, 'VREF', fp=R6); s.hang(C_(1), C, '100p C0G', 72.39, y, fp=C6, val_at=(2.54, 3.3))
        y2 = y + G; a, b = h(R_(3), R, '10.0k 1%', 109.22, y2, R6); s.w(o, a)
        p, n, o = opamp(u, 2, 137.16, y2 + G); s.w(b, p)
        x = 119.38; e = s.hang(R_(4), R, '10.0k 1%', x, y2 + G, None, fp=R6, ref_at=(-10.5, -1.27), val_at=(-10.5, 1.27)); s.w((x, y2), (x, y2 + G))
        # 스위치는 R과 Vref 사이: 켜졌을 때 양단이 Vref에 고정되어 왜곡이 없음
        sy = y + 22.86; pin = {1: (2, 1, 3), 4: (15, 16, 14)}[su]
        s.part('U12', SW, 'DG411', 134.62, sy, unit=su, ref_at=(-4, -6), val_at=(2, -6), **SWK)
        s.w(e, (x, sy), s.p('U12', pin[0])); q = s.p('U12', pin[2]); s.w(q, (149.86, sy)); s.pwr('VREF', 149.86, sy)
        g = s.p('U12', pin[1]); gy = g[1] + G; s.w(g, (g[0], gy), (101.6, gy)); s.hang(R_(5), R, '100k', 101.6, gy, fp=R6)
        a, b = h(R_(6), R, '10k', 88.9, gy, R6); s.w(b, (101.6, gy)); s.label(pad, 78.74, gy, 180, 'hierarchical_label', 'input'); s.w((78.74, gy), a)
        a, b = h(C_(2), CP, '10u 16V', 154.94, o[1], E10); s.w(o, a)
        a, d = h(R_(7), R, '1k', 168.91, o[1], R6); s.w(b, a); s.hang(C_(3), C, '1n C0G', 177.8, o[1], fp=C6); s.w(d, (182.88, o[1])); s.label(adc, 182.88, o[1])
    inp(33.02, 'IN_L', 'U8', 36, 42, 1, 'PAD_J1', 'ADC_L')
    inp(101.6, 'IN_R', 'U9', 44, 46, 4, 'PAD_J2', 'ADC_R')

    # ------------------------------------------------ 출력
    s.box(208.28, 12.7, 406.4, 152.4, 'Output: differential to single-ended, gain 0.75, 54kHz LPF (PCM3060 fig. 34b, VREF-based)')
    def outp(y, dp, dn, unit, r, c, net):
        x0 = 228.6; ya, yb = y - 10.16, y + 10.16; R_ = lambda i: 'R%d' % (r + i); C_ = lambda i: 'C%d' % (c + i)
        s.label(dp, x0, ya, 180); s.label(dn, x0, yb, 180)
        xa, xp = x0 + 20.32, x0 + 48.26
        a, b = h(R_(0), R, '10.0k 1%', x0 + 8.89, ya, R6); s.w((x0, ya), a); s.w(b, (xa, ya))
        a, b = h(R_(1), R, '10.0k 1%', x0 + 8.89, yb, R6); s.w((x0, yb), a); s.w(b, (xa, yb))
        e = s.hang(C_(0), C, '1.5n C0G', xa, y - 3.81, None, fp=C6); s.w((xa, ya), (xa, y - 3.81)); s.w(e, (xa, yb))
        a, b = h(R_(4), R, '820R 1%', x0 + 35.56, ya, R6, ref_at=(0, 2.6), val_at=(0, 4.8), center=True); s.w((xa, ya), a); s.w(b, (xp, ya))
        a, b = h(R_(5), R, '820R 1%', x0 + 35.56, yb, R6); s.w((xa, yb), a); s.w(b, (xp, yb))
        for ref, lid, v, x, f in ((R_(3), R, '7.50k 1%', xa, R6), (C_(2), C, '470p C0G', xp, C6)): s.hang(ref, lid, v, x, ya - 7.62, None, fp=f); s.pwr('VREF', x, ya - 7.62)
        p, n, o = opamp('U10', unit, x0 + 63.5, y, False); s.w((xp, ya), (xp, p[1]), p); s.w((xp, yb), (xp, n[1]), n)
        xo = o[0] + 2.54; s.w(o, (xo, y))
        a, b = h(C_(1), C, '470p C0G', x0 + 60.96, yb + 2.54, C6, ref_at=(0, -5), val_at=(0, -3), center=True); s.w((xp, yb), (xp, yb + 2.54), a); s.w(b, (xo, yb + 2.54))
        yf = yb + 12.7; a, b = h(R_(2), R, '7.50k 1%', x0 + 60.96, yf, R6); s.w((xa, yb), (xa, yf), a); s.w(b, (xo, yf), (xo, y))
        a, b = h(C_(3), CP, '10u 16V', x0 + 85.09, y, E10); s.w((xo, y), a)
        a, d = h(R_(6), R, '1k', x0 + 100.33, y, R6); s.w(b, a); xq = x0 + 110.49; s.hang(R_(7), R, '100k', xq, y, fp=R6); s.w(d, (xq + 10.16, y)); s.label(net, xq + 10.16, y, 0, 'hierarchical_label', 'output')
    outp(48.26, 'DAC_LP', 'DAC_LN', 1, 52, 50, 'OUT_L')
    outp(111.76, 'DAC_RP', 'DAC_RN', 2, 60, 54, 'OUT_R')

    # ------------------------------------------------ 코덱
    s.box(12.7, 157.48, 254, 281.94, 'PCM3060: I2C mode, address pin low, common ADC/DAC clocks')
    X, Y = 170.18, 218.44
    s.part('U7', 'Audio:PCM3060', 'PCM3060PWR', X, Y, LCSC='C2651841', ref_at=(12, -20), val_at=(12, -17.5))
    for n, net in ((25, 'ADC_L'), (26, 'ADC_R'), (4, 'LRCK1'), (5, 'BCK1'), (6, 'MCLK'), (12, 'DIN'), (11, 'LRCK2'), (10, 'BCK2'), (9, 'MCLK'), (1, 'CODEC_SCL'), (2, 'CODEC_SDA'), (15, 'CODEC_RST')):
        x, y = s.p('U7', n); k = 5.08 if n > 2 else 2.54; s.w((x, y), (x - k, y)); s.label(net, x - k, y, 180)
    for n in (27, 28): s.pwr('GND', *s.p('U7', n), 270)
    for n, net in ((20, 'DAC_LP'), (19, 'DAC_LN'), (18, 'DAC_RP'), (17, 'DAC_RN'), (3, 'DOUT')): x, y = s.p('U7', n); s.w((x, y), (x + 5.08, y)); s.label(net, x + 5.08, y)
    s.nc('U7', 13); s.nc('U7', 14)
    gy = s.p('U7', 8)[1] + G
    for n in (8, 16, 23, 22): q = s.p('U7', n); s.w(q, (q[0], gy))
    s.w((s.p('U7', 8)[0], gy), (s.p('U7', 22)[0], gy)); s.pwr('GND', X, gy)
    q = s.p('U7', 21); s.w(q, (218.44, q[1])); s.hang('C58', C, '100n', 203.2, q[1], fp=C6); s.hang('C59', CP, '10u 16V', 218.44, q[1], fp=E10); s.label('VCOM', 190.5, q[1])
    t = s.p('U7', 7)[1]
    v = s.p('U7', 7); s.w(v, (v[0], t - 10.16), (134.62, t - 10.16)); s.pwr('+3V3C', 152.4, t - 10.16)
    for ref, x, val, f, l in (('C60', 134.62, '10u 10V', C8, C), ('C61', 149.86, '100n', C6, C)): s.hang(ref, l, val, x, t - 10.16, fp=f)
    v = s.p('U7', 24); s.w(v, (v[0], t - G), (223.52, t - G)); s.pwr('+5VA', 200.66, t - G)
    for ref, x, val, f, l in (('C62', 208.28, '100n', C6, C), ('C63', 223.52, '10u 16V', E10, CP)): s.hang(ref, l, val, x, t - G, fp=f)
    # 클럭·데이터 직렬 저항
    y = 180.34
    for i, (ref, v, a_, b_, d) in enumerate((('R68', '33R', 'SAI_MCLK', 'MCLK', 'input'), ('R69', '330R', 'SAI_BCK', 'BCK1', 'input'), ('R70', '330R', 'SAI_BCK', 'BCK2', ''), ('R71', '330R', 'SAI_LRCK', 'LRCK1', 'input'),
                                         ('R72', '330R', 'SAI_LRCK', 'LRCK2', ''), ('R73', '33R', 'SAI_DAC', 'DIN', 'input'), ('R74', '33R', 'SAI_ADC', 'DOUT', 'output'))):
        yy = y + 8.89 * i; a, b = h(ref, R, v, 55.88, yy, R6); s.w((43.18, yy), a); s.w(b, (64.77, yy)); s.label(b_, 64.77, yy)
        if d: s.label(a_, 43.18, yy, 180, 'hierarchical_label', d)
        else: s.w((43.18, yy), (43.18, yy - 8.89))
    s.text('330R: limits current into BCK/LRCK pins\nwhen the codec is off (USB only).\nPlace 33R at the driving chip.', 78, 177, 1.27)
    y = 248.92
    for i, net in enumerate(('CODEC_SCL', 'CODEC_SDA', 'CODEC_RST')): s.label(net, 43.18, y + 5.08 * i, 180, 'hierarchical_label', 'input' if i == 2 else 'bidirectional')
    s.w((43.18, y), (63.5, y)); s.label('CODEC_SCL', 48.26, y); s.w((43.18, y + 5.08), (76.2, y + 5.08)); s.label('CODEC_SDA', 48.26, y + 5.08); s.w((43.18, y + 10.16), (63.5, y + 10.16)); s.label('CODEC_RST', 48.26, y + 10.16)
    s.hang('R75', R, '4.7k', 63.5, y - 7.62, None, fp=R6); e = s.hang('R76', R, '4.7k', 76.2, y - 7.62, None, fp=R6); s.w(e, (76.2, y + 5.08)); s.w((63.5, y - 7.62), (76.2, y - 7.62)); s.pwr('+3V3C', 76.2, y - 7.62)
    s.hang('R77', R, '10k', 63.5, y + 10.16, fp=R6)

    # ------------------------------------------------ Vref, 전원
    s.box(259.08, 157.48, 406.4, 238.76, 'VREF 3.3V, op-amp and switch supplies')
    y = 180.34
    s.pwr('V9A', 271.78, y - 7.62); s.hang('R78', R, '160k 1%', 271.78, y - 7.62, None, fp=R6); s.hang('R79', R, '100k 1%', 271.78, y, fp=R6)
    s.hang('C64', C, '4.7u 16V', 284.48, y, fp=C8); p, n, o = opamp('U11', 1, 307.34, y + G); s.w((271.78, y), p)
    s.w(o, (337.82, o[1])); s.label('VREF', 337.82, o[1])
    s.part('TP7', 'Connector:TestPoint', 'VREF', 322.58, o[1], fp='TestPoint:TestPoint_Pad_D1.5mm', ref_at=(-2, -8), val_at=(-2, -5.8))
    p, n, o = opamp('U11', 2, 378.46, y + G); s.w(p, (p[0] - 5.08, p[1])); s.pwr('VREF', p[0] - 5.08, p[1])
    s.text('spare (idle follower)', 366, 171, 1.27)
    y = 208.28; s.pwr('V9A', 266.7, y); xe = 375.92; s.w((266.7, y), (xe, y))
    for i, u in enumerate(('U8', 'U9', 'U10', 'U11')):
        x = 276.86 + 20.32 * i
        s.part(u, OA, 'TLV9162', x + G, y + 7.62, unit=3, ref_at=(-6.5, 0), val_at=(-1, 1), hide_value=True, **OAK); s.pwr('GND', *s.p(u, 4))
        s.hang('C%d' % (65 + i), C, '100n', x + 7.62, y + G, fp=C6, ref_at=(1.2, -2.5), val_at=(1.2, 2.5)); s.w((x + 7.62, y), (x + 7.62, y + G))
    s.part('U12', SW, 'DG411', xe, y + 12.7, unit=5, ref_at=(6.5, -1), val_at=(6.5, 1.5), **SWK)
    a, b = s.p('U12', 5), s.p('U12', 4); s.w(a, b); s.pwr('GND', *a)
    v = s.p('U12', 12); x = v[0] + 5.08; s.w(v, (v[0], y - 2.54), (x, y - 2.54)); s.hang('R80', R, '1k', x, y - 10.16, None, fp=R6); s.pwr('+5VA', x, y - 10.16)
    s.hang('C69', C, '100n', 360.68, y + G, fp=C6); s.w((360.68, y), (360.68, y + G)); s.w((x, y - 2.54), (396.24, y - 2.54)); s.pwr('FLAG', 391.16, y - 2.54); s.hang('C70', C, '100n', 396.24, y - 2.54, fp=C6, ref_at=(1.2, -2.5), val_at=(1.2, 2.5))
    # 안 쓰는 스위치 2개: 모두 GND
    for u, x, pn in ((2, 284.48, (6, 8, 7)), (3, 309.88, (10, 9, 11))):
        yy = 248.92; s.part('U12', SW, 'DG411', x, yy, unit=u, ref_at=(-4, -6), val_at=(2, -6), **SWK)
        a, g, b = [s.p('U12', k) for k in pn]; gy = yy + 7.62; s.w(a, (a[0], gy), (b[0], gy), b); s.w(g, (g[0], gy)); s.pwr('GND', g[0], gy)
    s.save()
    return s
