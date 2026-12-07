"""KiCad 기본 라이브러리에 없는 심볼을 만들어 platform.kicad_sym에 저장"""
import pathlib
def ic(name, ds, desc, fp, w, left, right, h):
    """left, right: (번호, 이름, 종류, y)"""
    e = '(effects (font (size 1.27 1.27)))'
    pin = lambda n, nm, t, x, y, a: '(pin %s line (at %g %g %d) (length 2.54) (name "%s" %s) (number "%s" %s))' % (t, x, y, a, nm, e, n, e)
    pr = lambda k, v, y, hide: '(property "%s" "%s" (at 0 %g 0) (effects (font (size 1.27 1.27))%s))' % (k, v, y, ' (hide yes)' if hide else '')
    P = [pin(n, nm, t, -w - 2.54, y, 0) for n, nm, t, y in left] + [pin(n, nm, t, w + 2.54, y, 180) for n, nm, t, y in right]
    return '(symbol "%s" (exclude_from_sim no) (in_bom yes) (on_board yes)\n%s\n(symbol "%s_0_1" (rectangle (start %g %g) (end %g %g) (stroke (width 0.254) (type default)) (fill (type background))))\n(symbol "%s_1_1" %s))' % (
        name, '\n'.join([pr('Reference', 'U', h + 1.5, 0), pr('Value', name, -h - 1.5, 0), pr('Footprint', fp, 0, 1), pr('Datasheet', ds, 0, 1), pr('Description', desc, 0, 1)]), name, -w, h, w, -h, name, '\n'.join(P))
syms = [ic('TPS7A4901DGN', 'https://www.ti.com/lit/ds/symlink/tps7a49.pdf', '36V 150mA ultralow-noise LDO, adjustable, HVSSOP-8',
    'Package_SO:HVSSOP-8-1EP_3x3mm_P0.65mm_EP1.57x1.89mm_ThermalVias', 7.62,
    [(8, 'IN', 'power_in', 5.08), (5, 'EN', 'input', 2.54), (6, 'NR/SS', 'passive', -2.54), (3, 'NC', 'passive', -5.08)],
    [(1, 'OUT', 'power_out', 5.08), (2, 'FB', 'input', 2.54), (7, 'DNC', 'no_connect', 0), (4, 'GND', 'power_in', -2.54), (9, 'EP', 'passive', -5.08)], 7.62),
  ic('APS6404L-3SQR-ZR', 'https://www.apmemory.com', '64Mbit QSPI PSRAM 3.3V, USON-8 3x2mm',
    'Package_SON:Winbond_USON-8-1EP_3x2mm_P0.5mm_EP0.2x1.6mm', 7.62,
    [(1, '~{CE}', 'input', 5.08), (6, 'SCLK', 'input', 2.54), (4, 'VSS', 'power_in', -2.54), (9, 'EP', 'passive', -5.08)],
    [(8, 'VDD', 'power_in', 5.08), (5, 'SIO0', 'bidirectional', 2.54), (2, 'SIO1', 'bidirectional', 0), (3, 'SIO2', 'bidirectional', -2.54), (7, 'SIO3', 'bidirectional', -5.08)], 7.62)]
(pathlib.Path(__file__).resolve().parent.parent / 'platform.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "platform_lib")\n%s\n)\n' % '\n'.join(syms))
