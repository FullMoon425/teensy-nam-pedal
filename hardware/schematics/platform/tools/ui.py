"""조작계 시트: 인코더, 풋스위치, LED, OLED. 근거: docs/platform-hardware.md 9, 10장"""
from ksch import *
from power import R, C, R6, C6, C8, G
UP = dict(ref_at=(0, -4.6), val_at=(0, -2.4), center=True)

def draw():
    s = Sheet('ui', 'Encoders, footswitches, LEDs, OLED')
    s.box(12.7, 12.7, 406.4, 129.54, 'Encoders EC11 x4: 10k pull-up + 10n. Only the menu knob uses its switch (pressed = high, also BOOT0)')
    for i, v in enumerate(('EC11 MENU', 'EC11 KNOB1', 'EC11 KNOB2', 'EC11 KNOB3')):
        ox, oy = 25.4 + 190.5 * (i % 2), 33.02 + 53.34 * (i // 2); x = ox + 101.6; y = oy + 15.24; e = 'SW%d' % (i + 1)
        s.part(e, 'Device:RotaryEncoder_Switch_MP', v, x, y, fp='Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm', ref_at=(-5, -10), val_at=(-5, -7.7))
        a, c, b = s.p(e, 'A'), s.p(e, 'C'), s.p(e, 'B'); s.w(c, (c[0] - 5.08, c[1])); s.pwr('GND', c[0] - 5.08, c[1], 270)
        s.pwr('GND', *s.p(e, 'MP'))
        for k, (q, n) in enumerate(((a, 'A'), (b, 'B'))):
            lx = ox + 12.7; xr = ox + 25.4 + 30.48 * k; yy = oy + 7.62 + 15.24 * k     # A는 위, B는 아래 줄
            s.w(q, (q[0] - G, q[1]), (q[0] - G, yy), (lx, yy)); s.label('ENC%d_%s' % (i, n), lx, yy, 180, 'hierarchical_label', 'output')
            r = 91 + 2 * i + k
            s.hang('R%d' % r, R, '10k', xr, yy - 7.62, None, fp=R6); s.pwr('+3V3', xr, yy - 7.62)
            s.hang('C%d' % (73 + 2 * i + k), C, '10n', xr + 12.7, yy, fp=C6)
        p1, p2 = s.p(e, 'S1'), s.p(e, 'S2')
        if i: s.nc(e, 'S1'); s.nc(e, 'S2')
        else: s.w(p1, (p1[0] + 5.08, p1[1])); s.pwr('+3V3', p1[0] + 5.08, p1[1]); s.w(p2, (p2[0] + 5.08, p2[1])); s.label('MENU_SW', p2[0] + 5.08, p2[1], 0, 'hierarchical_label', 'output')
    s.box(12.7, 134.62, 134.62, 205.74, 'Footswitches: wired, momentary, pressed = low')
    for i, (net, v) in enumerate((('FSW_L', 'LEFT'), ('FSW_R', 'RIGHT'))):
        x, y = 35.56, 154.94 + 27.94 * i; e = 'J%d' % (10 + i)
        s.part(e, 'Connector_Generic:Conn_01x02', 'FSW ' + v, x + 60.96, y, fp='Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical', ref_at=(3, 0), val_at=(3, 2.5)); a, b = s.p(e, 1), s.p(e, 2)
        s.w((x, y), a); s.label(net, x, y, 180, 'hierarchical_label', 'output'); s.w(b, (b[0] - 5.08, b[1]), (b[0] - 5.08, b[1] + G)); s.pwr('GND', b[0] - 5.08, b[1] + G)
        s.hang('R%d' % (99 + i), R, '10k', x + 10.16, y - 7.62, None, fp=R6); s.pwr('+3V3', x + 10.16, y - 7.62); s.hang('C%d' % (81 + i), C, '100n', x + 25.4, y, fp=C6)
    s.box(139.7, 134.62, 248.92, 205.74, 'LEDs 3mm (PWM)')
    for i, (net, v) in enumerate((('LED_L', 'LEFT'), ('LED_R', 'RIGHT'))):
        x, y = 162.56, 154.94 + 27.94 * i; r = 'R%d' % (101 + i)
        s.part(r, R, '470R', x + 17.78, y, 90, fp=R6, **UP); s.w((x, y), s.p(r, 1)); s.label(net, x, y, 180, 'hierarchical_label', 'input')
        s.w(s.p(r, 2), (x + 33.02, y)); s.hang('D%d' % (8 + i), 'Device:LED', v, x + 33.02, y, top='2', fp='LED_THT:LED_D3.0mm', ref_at=(-3, -1.27), val_at=(-3, 1.27))
    s.box(254, 134.62, 406.4, 205.74, 'OLED 2.23in 128x32 SPI (SSD1305), filtered supply')
    y = 157.48; s.part('FB3', 'Device:FerriteBead', '600R@100MHz 0.5A', 274.32, y, 90, fp='Inductor_SMD:L_0805_2012Metric', ref_at=(0, 3.5), val_at=(0, 10.5), center=True)
    s.pwr('+3V3', 264.16, y); s.w((264.16, y), s.p('FB3', 1))
    s.part('J9', 'Connector_Generic:Conn_01x07', 'OLED', 375.92, y + 7.62, fp='Connector_PinHeader_2.54mm:PinHeader_1x07_P2.54mm_Vertical', ref_at=(3, -2.5), val_at=(3, 0))
    s.w(s.p('FB3', 2), s.p('J9', 1)); s.label('OLED_VCC', 312.42, y)
    s.hang('C83', C, '10u 10V', 287.02, y, fp=C8); s.hang('C84', C, '100n', 302.26, y, fp=C6)
    q = s.p('J9', 2); s.w(q, (q[0] - 5.08, q[1])); s.pwr('GND', q[0] - 5.08, q[1], 270)
    for n, net in enumerate(('OLED_MOSI', 'OLED_SCK', 'OLED_CS', 'OLED_DC', 'OLED_RST'), 3):
        q = s.p('J9', n); s.w(q, (350.52, q[1])); s.label(net, 350.52, q[1], 180, 'hierarchical_label', 'input')
    s.text('1 VCC  2 GND  3 DIN  4 CLK  5 CS  6 DC  7 RST\\nSame order as the Waveshare 2.23inch OLED HAT 7-pin side header (wired or bent pins).', 300, 190, 1.27)
    s.save()
    return s
