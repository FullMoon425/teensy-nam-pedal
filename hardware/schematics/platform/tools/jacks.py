"""잭·릴레이 시트. 근거: docs/platform-hardware.md 2-5, 6, 7, 8장. HFD4 접점: 1+ 8- 코일, 3·6 공통, 2·7 NC, 4·5 NO (2024 Rev 1.00)"""
from ksch import *
from power import R, C, R6, C6, C8, G
JT = 'Connector_Audio:AudioJack3_Switch'
UP = dict(ref_at=(0, -4.6), val_at=(0, -2.4), center=True)

def draw():
    s = Sheet('jacks', 'Jacks, bypass and expression relays')
    def h(ref, v, x, y): s.part(ref, R, v, x, y, 90, fp=R6, **UP); return s.p(ref, 1), s.p(ref, 2)
    def jack(ref, v, x, y, tip, ring, tn):
        s.part(ref, JT, v, x, y, fp='Connector_Audio:Jack_6.35mm_Neutrik_NMJ6HCD2_Horizontal', ds='https://www.neutrik.com/en/product/nmj6hcd2', MPN='NMJ6HCD2', LCSC='C368502', ref_at=(-5, -12), val_at=(-5, -9.7)); s.nc(ref, 'SN'); s.nc(ref, 'RN')
        q = s.p(ref, 'S'); s.w(q, (q[0] + 17.78, q[1])); s.pwr('GND', q[0] + 17.78, q[1], 90)
        q = s.p(ref, 'R')
        if ring: s.w(q, (q[0] + 5.08, q[1])); s.label(ring, q[0] + 5.08, q[1])
        else: s.nc(ref, 'R')
        q = s.p(ref, 'T'); s.w(q, (q[0] + 5.08, q[1])); s.label(tip, q[0] + 5.08, q[1])
        q = s.p(ref, 'TN')
        if tn: s.w(q, (q[0] + 5.08, q[1]), (q[0] + 5.08, q[1] + G)); s.pwr('GND', q[0] + 5.08, q[1] + G)
        else: s.nc(ref, 'TN')
    s.box(12.7, 12.7, 101.6, 190.5, 'Jacks: TRS x4. J1, J2 grounded when empty')
    jack('J1', 'IN', 35.56, 45.72, 'J1_TIP', None, True)
    jack('J2', 'RETURN / EXP / IN R', 35.56, 86.36, 'J2_TIP', 'J2_RING', True)
    jack('J3', 'OUT / OUT L', 35.56, 127, 'J3_TIP', None, False)
    jack('J4', 'SEND / OUT R', 35.56, 167.64, 'J4_TIP', 'J4_RING', False)

    def relay(ref, x, y, coil, nets):
        """nets: 핀 번호 -> 그물 이름, 'GND', 계층 라벨(이름, 방향), None(미연결)"""
        s.part(ref, 'Relay:G6K-2', 'HFD4/3-SR', x, y, fp='platform:Relay_DPDT_Hongfa_HFD4-S', ds='https://datasheet.lcsc.com/datasheet/pdf/59ff853d5a970e012add9fdcb7e5ee79.pdf',
               desc='DPDT signal relay, 3V coil, non-latching', LCSC='C90259', ref_at=(17.78, -1.27), val_at=(17.78, 1.27))
        q = s.p(ref, 1); s.w(q, (q[0], q[1] - G)); s.pwr('+3V3', q[0], q[1] - G)
        q = s.p(ref, 8); s.w(q, (q[0], q[1] + G)); s.label(coil, q[0], q[1] + G, 270)
        for n, net in nets.items():
            x1, y1 = s.p(ref, n); d = -1 if n not in (3, 6) else 1
            if net is None: s.nc(ref, n)
            elif net == 'GND': s.pwr('GND', x1, y1, 180)
            else:
                k = dict(kind='hierarchical_label', shape=net[1]) if isinstance(net, tuple) else {}
                s.w((x1, y1), (x1, y1 + d * G)); s.label(net[0] if k else net, x1, y1 + d * G, 90 if d < 0 else 270, **k)
    s.box(106.68, 12.7, 243.84, 101.6, 'K1 true bypass + K3 (J4 mute, bypass line grounded while FX on). Off = bypass')
    relay('K1', 134.62, 58.42, 'COIL_FX', {3: 'J1_TIP', 2: 'BYP', 4: ('IN_L', 'output'), 6: 'J3_TIP', 7: 'BYP', 5: ('OUT_L', 'input')})
    relay('K3', 198.12, 58.42, 'COIL_FX', {3: 'J4_TIP', 2: 'GND', 4: ('OUT_R', 'input'), 6: 'BYP', 7: None, 5: 'GND'})
    s.box(248.92, 12.7, 406.4, 101.6, 'K2: J2 audio (off) / expression (on)')
    relay('K2', 276.86, 58.42, 'COIL_EXP', {3: 'J2_TIP', 2: ('IN_R', 'output'), 4: 'EXP_WIPER', 6: 'J2_RING', 7: 'J2_DET', 5: 'EXP_PWR'})
    y = 35.56; a, b = h('R81', '470R', 345.44, y); s.w(b, (358.14, y)); s.label('EXP_PWR', 358.14, y); s.w((335.28, y), a); s.pwr('VDDA', 335.28, y)
    y = 58.42; a, b = h('R82', '1k', 345.44, y); s.w((335.28, y), a); s.label('EXP_WIPER', 335.28, y, 180); s.w(b, (381, y)); s.label('EXP_ADC', 381, y, 0, 'hierarchical_label', 'output')
    s.hang('C71', C, '100n', 355.6, y, fp=C6)
    s.part('D7', 'Diode:BAT54S', 'BAT54S', 373.38, y + 17.78, 90, ref_at=(-3, -1), val_at=(-3, 1.5)); q = s.p('D7', 3)
    s.w(q, (q[0], y) if q[0] < 381 else (381, q[1])); k, an = s.p('D7', 2), s.p('D7', 1)
    s.pwr('VDDA', *k); s.pwr('GND', *an)

    s.box(106.68, 106.68, 243.84, 190.5, 'Relay drivers (3.3V coil rail, off at boot)')
    for i, (net, coil, q, r, d) in enumerate((('RELAY_FX', 'COIL_FX', 'Q5', 83, 'D5'), ('RELAY_EXP', 'COIL_EXP', 'Q6', 85, 'D6'))):
        x, y = 160.02 + 63.5 * i, 154.94
        s.part(q, 'Transistor_FET:AO3400A', 'AO3400A', x, y, LCSC='C20917', ref_at=(5.08, -1.27), val_at=(5.08, 1.27))
        s.pwr('GND', *s.p(q, 2)); g = s.p(q, 1); a, b = h('R%d' % r, '100R', x - 17.78, y); s.w(b, g); s.hang('R%d' % (r + 1), R, '100k', x - 10.16, y, fp=R6)
        s.w((x - 24.13, y), a); s.label(net, x - 24.13, y, 180, 'hierarchical_label', 'input')
        t = s.p(q, 3); s.hang(d, 'Diode:1N4148W', '1N4148W', t[0], t[1] - 12.7, None); s.w((t[0], t[1] - 5.08), t); s.w((t[0], t[1] - G), (t[0] + 7.62, t[1] - G)); s.label(coil, t[0] + 7.62, t[1] - G)
        s.pwr('+3V3', t[0], t[1] - 12.7)
    s.pwr('+3V3', 121.92, 121.92); s.hang('C72', C, '10u 10V', 121.92, 121.92, fp=C8)
    s.box(248.92, 106.68, 406.4, 190.5, 'Jack detect: TS plug shorts ring to sleeve = low')
    for i, (src, net, r) in enumerate((('J2_DET', 'DET_J2', 87), ('J4_RING', 'DET_J4', 89))):
        x, y = 284.48, 137.16 + 30.48 * i
        s.label(src, x - 10.16, y, 180); s.hang('R%d' % r, R, '100k', x, y - 7.62, None, fp=R6); s.pwr('+3V3', x, y - 7.62)
        a, b = h('R%d' % (r + 1), '10k', x + 15.24, y); s.w((x - 10.16, y), a); s.w(b, (x + 27.94, y)); s.label(net, x + 27.94, y, 0, 'hierarchical_label', 'output')
    # 플라스틱 잭이라 케이스가 저절로 접지되지 않음
    s.box(12.7, 195.58, 101.6, 226.06, 'Chassis ground (plastic jacks)')
    s.part('H1', 'Mechanical:MountingHole_Pad', 'CHASSIS M3', 30.48, 210.82, fp='MountingHole:MountingHole_3.2mm_M3_Pad_Via', ref_at=(5, -1.27), val_at=(5, 1.27)); s.pwr('GND', *s.p('H1', 1))
    s.save()
    return s
