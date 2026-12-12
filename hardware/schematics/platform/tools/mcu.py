"""MCU 시트. 근거: docs/platform-hardware.md 10장 (핀 배정), PSRAM 데이터시트 Rev 2.3"""
from ksch import *
from power import R, C, R6, C6, C8, C12, G
# 핀: (그물, 방향). 방향이 없으면 이 시트 안에서만 쓰는 신호
PINS = {
 'PE2': ('SAI_MCLK', 'output'), 'PE5': ('SAI_BCK', 'output'), 'PE4': ('SAI_LRCK', 'output'), 'PE6': ('SAI_DAC', 'output'), 'PE3': ('SAI_ADC', 'input'),
 'PB8': ('CODEC_SCL', 'bidirectional'), 'PB9': ('CODEC_SDA', 'bidirectional'), 'PE0': ('CODEC_RST', 'output'),
 'PB2': ('PSRAM_CLK_M', ''), 'PB10': ('PSRAM_CS', ''), 'PD11': ('PSRAM_IO0', ''), 'PD12': ('PSRAM_IO1', ''), 'PB13': ('PSRAM_IO2', ''), 'PD13': ('PSRAM_IO3', ''),
 'PC8': ('SD_D0', ''), 'PC9': ('SD_D1', ''), 'PC10': ('SD_D2', ''), 'PC11': ('SD_D3', ''), 'PC12': ('SD_CK_M', ''), 'PD2': ('SD_CMD', ''), 'PD7': ('SD_DET', ''),
 'PA11': ('USB_DM', ''), 'PA12': ('USB_DP', ''), 'PA9': ('VBUS_SENSE', 'input'),
 'PE12': ('OLED_SCK', 'output'), 'PE14': ('OLED_MOSI', 'output'), 'PE15': ('OLED_CS', 'output'), 'PE13': ('OLED_DC', 'output'), 'PE10': ('OLED_RST', 'output'),
 'PC6': ('ENC2_A', 'input'), 'PC7': ('ENC2_B', 'input'), 'PC13': ('MENU_SW_M', ''), 'PB6': ('ENC1_A', 'input'), 'PB7': ('ENC1_B', 'input'),
 'PA0': ('ENC0_A', 'input'), 'PA1': ('ENC0_B', 'input'), 'PE9': ('ENC3_A', 'input'), 'PE11': ('ENC3_B', 'input'),
 'PD14': ('FSW_L', 'input'), 'PD15': ('FSW_R', 'input'), 'PA6': ('LED_L', 'output'), 'PA7': ('LED_R', 'output'),
 'PD3': ('RELAY_FX', 'output'), 'PD4': ('RELAY_EXP', 'output'), 'PE7': ('PAD_J1', 'output'), 'PE8': ('PAD_J2', 'output'),
 'PD5': ('DET_J2', 'input'), 'PD6': ('DET_J4', 'input'), 'PC0': ('EXP_ADC', 'input'), 'PC1': ('V9_SENSE', 'input'),
 'PH0': ('HSE_IN', ''), 'PH1': ('HSE_OUT', ''), 'PA13': ('SWDIO', ''), 'PA14': ('SWCLK', ''), 'PB3': ('SWO', ''), 'NRST': ('NRST', ''), 'BOOT0': ('BOOT0', ''),
 'PA4': ('PA4_PU', ''), 'PA15': ('PA15_PU', ''),
}
def draw():
    s = Sheet('mcu', 'MCU, PSRAM, microSD, USB')
    X, Y = 203.2, 139.7
    s.part('U4', 'MCU_ST_STM32H7:STM32H723VGTx', 'STM32H723VGT6', X, Y, ref_at=(12, -76), val_at=(12, -73.5))
    names = {}
    for sub in find(s.lib['MCU_ST_STM32H7:STM32H723VGTx'], 'symbol'):
        for p in find(sub, 'pin'): names.setdefault(find(p, 'name')[0][1].split('(')[0], []).append(find(p, 'number')[0][1])
    done = set()
    for n, nums in names.items():
        if n in PINS:
            net, d = PINS[n]; x, y = s.p('U4', nums[0]); left = x < X; x2 = x - 5.08 if left else x + 5.08
            s.w((x, y), (x2, y)); s.label(net, x2, y, 180 if left else 0, 'hierarchical_label' if d else 'label', d or 'output'); done.add(n)
        elif n[0] == 'P': s.nc('U4', nums[0])
    assert done == set(PINS), set(PINS) - done
    # MCU 전원
    P = lambda n, i=0: s.p('U4', names[n][i])
    t = P('VDD')[1] - 5.08
    for q in [P('VBAT')] + [P('VDD', i) for i in range(5)]: s.w(q, (q[0], t))
    s.w((P('VBAT')[0], t), (P('VDD', 4)[0], t)); s.pwr('+3V3', P('VBAT')[0], t)
    q = P('VDDA'); s.w(q, (q[0], t - 2.54), (q[0] + 5.08, t - 2.54)); s.pwr('VDDA', q[0] + 5.08, t - 2.54)
    q, a = P('VSS'), P('VSSA'); s.w(q, (q[0], q[1] + G), (a[0], q[1] + G), a); s.pwr('GND', q[0], q[1] + G)
    q = P('VREF+'); s.w(q, (q[0] - 5.08, q[1])); s.pwr('VDDA', q[0] - 5.08, q[1], 90)
    for i, ref in ((0, 'C20'), (1, 'C21')):
        q = P('VCAP', i); x = q[0] - 5.08 - 12.7 * i; s.w(q, (x, q[1]), (x, 187.96 + 5.08)); s.hang(ref, C, '2.2u 10V', x, 193.04, fp=C6, ref_at=(-9.5, -1.27), val_at=(-9.5, 1.27))

    def caps(x, y, net, items, flag=None):
        s.pwr(net, x, y); x1 = x
        for ref, v, fp in items:
            s.hang(ref, C, v, x1, y + G, fp=fp); s.w((x1, y), (x1, y + G)); x1 += 15.24
        s.w((x, y), (x1 - 15.24, y)); return x1 - 15.24
    s.box(12.7, 12.7, 134.62, 71.12, 'MCU decoupling (one 100n at each VDD pin)')
    caps(22.86, 27.94, '+3V3', [('C%d' % (22 + i), '100n', C6) for i in range(5)] + [('C27', '4.7u 10V', C8), ('C28', '10u 10V', C8)])
    caps(22.86, 50.8, 'VDDA', [('C29', '1u', C6), ('C30', '100n', C6), ('C31', '1u', C6), ('C32', '100n', C6)])
    # 크리스털
    s.box(12.7, 76.2, 134.62, 116.84, 'HSE 24.576MHz: CL <= 12pF, ESR <= 60R (MCU gm limit)')
    cx, cy = 63.5, 91.44
    s.part('Y1', 'Device:Crystal_GND24', '24.576MHz', cx, cy, fp='Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm', ref_at=(-12, -5), val_at=(3, -5))
    s.pwr('GND', *s.p('Y1', 2))
    for ref, n, x, lab, r in (('C33', 1, 45.72, 'HSE_IN', 180), ('C34', 3, 81.28, 'HSE_OUT', 0)):
        s.w(s.p('Y1', n), (x, cy), (x + (7.62 if r == 0 else -7.62), cy)); s.label(lab, x + (7.62 if r == 0 else -7.62), cy, r)
        s.w((x, cy), (x, cy + G)); s.hang(ref, C, '15p C0G', x, cy + G, fp=C6)
    # 부트, 리셋, 디버그
    s.box(12.7, 121.92, 134.62, 203.2, 'Boot, reset, debug')
    y = 139.7
    s.label('MENU_SW', 27.94, y, 180, 'hierarchical_label', 'input'); s.w((27.94, y), (60.96, y)); s.w((38.1, y), (38.1, y + G)); s.hang('R19', R, '10k', 38.1, y + G, fp=R6)
    UP = dict(ref_at=(0, -4.6), val_at=(0, -2.4), center=True)
    for ref, yy, lab in (('R20', y, 'BOOT0'), ('R21', y + 10.16, 'MENU_SW_M')):
        s.w((55.88, y), (55.88, yy), (60.96, yy)); s.part(ref, R, '1k', 64.77, yy, 90, fp=R6, **UP); s.w(s.p(ref, 2), (73.66, yy)); s.label(lab, 73.66, yy)
    s.text('Menu knob held at power-on = USB DFU recovery. Pressed = high.', 22, 127, 1.27)
    s.label('NRST', 27.94, 162.56, 180); s.w((27.94, 162.56), (38.1, 162.56)); s.hang('C35', C, '100n', 38.1, 162.56, fp=C6)
    s.pwr('+3V3', 73.66, 160.02); s.w((73.66, 160.02), (91.44, 160.02))
    for ref, x, lab in (('R22', 73.66, 'PA4_PU'), ('R23', 91.44, 'PA15_PU')): e = s.hang(ref, R, '10k', x, 160.02, None, fp=R6); s.w(e, (x, e[1] + G)); s.label(lab, x, e[1] + G, 0)
    s.part('J8', 'Connector_Generic:Conn_01x06', 'SWD', 109.22, 187.96, fp='Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical', ref_at=(3, -5), val_at=(3, -2.5))
    for n, net in enumerate(['+3V3', 'SWCLK', 'GND', 'SWDIO', 'NRST', 'SWO'], 1):
        x, yy = s.p('J8', n)
        if net == '+3V3': s.w((x, yy), (x, yy - G)); s.pwr(net, x, yy - G)
        elif net == 'GND': s.w((x, yy), (81.28, yy), (81.28, 193.04)); s.pwr('GND', 81.28, 193.04)
        else: s.w((x, yy), (x - 5.08, yy)); s.label(net, x - 5.08, yy, 180)
    # PSRAM
    s.box(274.32, 12.7, 406.4, 71.12, 'PSRAM 8MB: max 84MHz, CS low < 4us, 1KB page')
    px, py = 340.36, 43.18
    s.part('U5', 'platform:APS6404L-3SQR-ZR', 'APS6404L-3SQR-ZR', px, py, LCSC='C3040877', ref_at=(-7.6, -11.5), val_at=(-7.6, -9.2))
    v = s.p('U5', 8); s.w(v, (381, v[1])); s.pwr('+3V3', 365.76, v[1]); s.hang('C36', C, '100n', 365.76, v[1] + G, fp=C6); s.w((365.76, v[1]), (365.76, v[1] + G)); s.hang('C37', C, '1u', 381, v[1] + G, fp=C6); s.w((381, v[1]), (381, v[1] + G))
    for n, net in ((5, 'PSRAM_IO0'), (2, 'PSRAM_IO1'), (3, 'PSRAM_IO2'), (7, 'PSRAM_IO3')): s.label(net, *s.p('U5', n))
    a, b = s.p('U5', 4), s.p('U5', 9); s.w(a, b, (b[0], b[1] + G)); s.pwr('GND', b[0], b[1] + G)
    q = s.p('U5', 1); s.w(q, (299.72, q[1])); s.label('PSRAM_CS', 299.72, q[1], 180); s.hang('R24', R, '10k', 317.5, q[1] - 7.62, None, fp=R6); s.pwr('+3V3', 317.5, q[1] - 7.62)
    q = s.p('U5', 6); s.part('R25', R, '33R', 309.88, q[1], 90, fp=R6, ref_at=(0, 2.6), val_at=(0, 4.8), center=True); s.w(q, s.p('R25', 2)); s.w(s.p('R25', 1), (299.72, q[1])); s.label('PSRAM_CLK_M', 299.72, q[1], 180)
    # microSD
    s.box(274.32, 76.2, 406.4, 142.24, 'microSD')
    s.part('J7', 'Connector:Micro_SD_Card_Det_Hirose_DM3AT', 'DM3AT-SF-PEJM5', 375.92, 114.3, fp='Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5', ref_at=(-12, -17), val_at=(-4, -17))
    lx = 337.82
    for n, net in ((1, 'SD_D2'), (2, 'SD_D3'), (3, 'SD_CMD'), (7, 'SD_D0'), (8, 'SD_D1'), (9, 'SD_DET')): q = s.p('J7', n); s.w(q, (lx, q[1])); s.label(net, lx, q[1], 180)
    q = s.p('J7', 5); s.part('R26', R, '33R', 313.69, q[1], 90, fp=R6, **UP); s.w(q, s.p('R26', 2)); s.w(s.p('R26', 1), (304.8, q[1])); s.label('SD_CK_M', 304.8, q[1], 180)
    q = s.p('J7', 4); s.pwr('+3V3', *q, 90)
    q = s.p('J7', 6); s.pwr('GND', *q, 270)
    q = s.p('J7', 10); s.pwr('GND', *q, 270); q = s.p('J7', 11); s.w(q, (q[0], q[1] + 5.08)); s.pwr('GND', q[0], q[1] + 5.08)
    y = 127
    s.w((281.94, y), (297.18, y)); s.pwr('+3V3', 281.94, y); s.hang('C38', C, '10u 10V', 281.94, y, None, fp=C8); s.hang('C39', C, '100n', 297.18, y, None, fp=C6)
    s.w((281.94, y + 7.62), (297.18, y + 7.62)); s.pwr('GND', 289.56, y + 7.62)
    s.pwr('+3V3', 281.94, 86.36); s.w((281.94, 86.36), (281.94 + 5 * 12.7, 86.36))
    for i, net in enumerate(['SD_D0', 'SD_D1', 'SD_D2', 'SD_D3', 'SD_CMD', 'SD_DET']):
        x = 281.94 + 12.7 * i; e = s.hang('R%d' % (27 + i), R, '47k', x, 86.36, None, fp=R6); s.w(e, (x, e[1] + G)); s.label(net, x, e[1] + G)
    # USB-C
    s.box(274.32, 147.32, 406.4, 241.3, 'USB-C (device)')
    s.part('J6', 'Connector:USB_C_Receptacle_USB2.0_16P', 'TYPE-C-31-M-12', 294.64, 185.42, fp='Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12', LCSC='C165948', ref_at=(-10, -20.5), val_at=(-3, -20.5))
    q = s.p('J6', 'A1'); s.w(q, (q[0], q[1] + 5.08)); s.pwr('GND', q[0], q[1] + 5.08)
    q = s.p('J6', 'S1'); s.w(q, (q[0], q[1] + G)); s.hang('R33', R, '1M', q[0], q[1] + G, fp=R6); s.w((q[0], q[1] + G), (q[0] - 7.62, q[1] + G)); s.hang('C40', C, '4.7n', q[0] - 7.62, q[1] + G, fp=C6, ref_at=(-1, -6), val_at=(-1, 8))
    q = s.p('J6', 'A4'); s.w(q, (353.06, q[1])); s.pwr('VBUS', 325.12, q[1])
    s.hang('C41', C, '100n', 337.82, q[1] + G, fp=C6); s.w((337.82, q[1]), (337.82, q[1] + G)); s.hang('D4', 'Device:D_TVS', 'SMF5.0CA', 353.06, q[1] + G, fp='Diode_SMD:D_SOD-123F'); s.w((353.06, q[1]), (353.06, q[1] + G))
    a, b = s.p('J6', 'A5'), s.p('J6', 'B5')
    s.label('USB_CC1', *a); s.label('USB_CC2', *b)
    for ref, net, x in (('R34', 'USB_CC1', 373.38), ('R35', 'USB_CC2', 391.16)): s.w((x, 167.64), (x, 170.18)); s.label(net, x, 167.64, 90); s.hang(ref, R, '5.1k', x, 170.18, fp=R6)
    a, b, c, d = [s.p('J6', n) for n in ('A7', 'B7', 'A6', 'B6')]
    s.part('U6', 'Power_Protection:USBLC6-2SC6', 'USBLC6-2SC6', 345.44, 193.04, LCSC='C2687116', ref_at=(5, -7), val_at=(5, -4.8))
    s.w(a, b); s.w(c, d)
    m, pl = s.p('U6', 1), s.p('U6', 3)
    s.w(b, (325.12, b[1]), (325.12, m[1]), m); s.label('USB_DM_C', 311.15, b[1])
    s.w(d, (317.5, d[1]), (317.5, pl[1]), pl); s.label('USB_DP_C', 320.04, pl[1])
    q = s.p('U6', 6); s.w(q, (358.14, q[1])); s.label('USB_DM', 358.14, q[1]); q = s.p('U6', 4); s.w(q, (358.14, q[1])); s.label('USB_DP', 358.14, q[1])
    s.pwr('VBUS', *s.p('U6', 5)); s.pwr('GND', *s.p('U6', 2)); s.nc('J6', 'A8'); s.nc('J6', 'B8')
    s.text('Leave PA2 PA3 PA10 PB11 PD0 PD1 PD8 PD9 open (ROM bootloader listens there).\nDo not enable readout protection: RDP1 disables USB DFU (ES0491 2.2.5).', 18, 212, 1.5)
    s.save()
    return s
