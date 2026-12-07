"""KiCad 9 회로도(.kicad_sch)를 파이썬으로 그리는 작은 도우미. 좌표는 mm, y는 아래로 증가."""
import re, uuid, pathlib
SYM = pathlib.Path('/usr/share/kicad/symbols')
HERE = pathlib.Path(__file__).resolve().parent.parent
PROJECT = 'platform'
def uid(*a): return str(uuid.uuid5(uuid.NAMESPACE_URL, 'nam-platform/' + '/'.join(map(str, a))))
ROOT = uid('root')

class Q(str): pass            # 따옴표 문자열
def parse(t):
    stack, cur = [], []
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)', t):
        if m.group(2) == '(': stack.append(cur); cur = []
        elif m.group(2) == ')': p = stack.pop(); p.append(cur); cur = p
        elif m.group(3) is not None: cur.append(m.group(3))
        else: cur.append(Q(m.group(1)))
    return cur[0]
def dump(e, d=0):
    if isinstance(e, Q): return '"%s"' % e
    if not isinstance(e, list): return str(e)
    if not any(isinstance(x, list) for x in e): return '(' + ' '.join(dump(x) for x in e) + ')'
    out = '('
    for i, x in enumerate(e): out += ('\n' + '\t' * (d + 1) if isinstance(x, list) else (' ' if i else '')) + dump(x, d + 1)
    return out + '\n' + '\t' * d + ')'
def find(e, k): return [x for x in e if isinstance(x, list) and x and x[0] == k]

_libs = {}
def libsym(lid):
    lib, name = lid.split(':')
    if lib not in _libs:
        f = HERE / (lib + '.kicad_sym') if (HERE / (lib + '.kicad_sym')).exists() else SYM / (lib + '.kicad_sym')
        _libs[lib] = {s[1]: s for s in find(parse(f.read_text()), 'symbol')}
    s = _libs[lib][name]
    ext = find(s, 'extends')
    if ext:                   # 파생 심볼은 부모 그림 + 자기 속성으로 펼침
        par = parse(dump(_libs[lib][ext[0][1]])); props = {p[1]: p for p in find(s, 'property')}
        have = {p[1] for p in find(par, 'property')}
        body = [props.get(x[1], x) if isinstance(x, list) and x[0] == 'property' else x for x in par]
        at = next(i for i, x in enumerate(body) if isinstance(x, list) and x[0] == 'symbol')
        body[at:at] = [p for k, p in props.items() if k not in have]
        for x in find(body, 'symbol'): x[1] = Q(x[1].replace(ext[0][1], name, 1))
        s = body
    s = parse(dump(s)); s[1] = Q(lid)
    return s

class Sheet:
    def __init__(self, name, title, paper='A3'):
        self.name, self.title, self.paper = name, title, paper
        self.path = '/%s/%s' % (ROOT, uid('sheet', name))
        self.lib, self.items, self.pins, self.wires, self.n, self.ends = {}, [], {}, [], 0, []
    def id(self): self.n += 1; return uid(self.name, self.n)
    def part(self, ref, lid, value, x, y, rot=0, mir=None, fp=None, ref_at=None, val_at=None, center=False, unit=1, hide_value=False, ds=None, desc=None, **fields):
        if lid not in self.lib: self.lib[lid] = libsym(lid)
        s = self.lib[lid]; power = ref.startswith('#'); name = lid.split(':')[1]
        pr = {p[1]: p[2] for p in find(s, 'property')}
        if fp is None: fp = pr.get('Footprint', '')
        x, y = round(x, 3), round(y, 3)
        nums = []
        for sub in find(s, 'symbol'):
            u = int(sub[1].rsplit('_', 2)[1])
            if u not in (0, unit): continue
            for p in find(sub, 'pin'):
                at = find(p, 'at')[0]; px, py = float(at[1]), float(at[2]); num = find(p, 'number')[0][1]
                dx, dy = {0: (px, -py), 90: (-py, -px), 180: (-px, py), 270: (py, px)}[rot]
                if mir == 'y': dx = -dx
                if mir == 'x': dy = -dy
                self.pins[ref, num] = (round(x + dx, 3), round(y + dy, 3)); nums.append(num)
        ra, va = ref_at or (2.54, -1.27), val_at or (2.54, 1.27)
        def prop(k, v, at, hide):
            j = '' if power or center else ' (justify left)'
            a = 90 if rot in (90, 270) else 0      # 글자는 항상 가로로
            return '(property "%s" "%s" (at %g %g %d) (effects (font (size 1.27 1.27))%s%s))' % (
                k, v, x + at[0], y + at[1], a, j, ' (hide yes)' if hide else '')
        P = [prop('Reference', ref, ra, power), prop('Value', value, va, hide_value), prop('Footprint', fp, (0, 0), True),
             prop('Datasheet', ds or pr.get('Datasheet', ''), (0, 0), True), prop('Description', desc or pr.get('Description', ''), (0, 0), True)]
        P += [prop(k, v, (0, 0), True) for k, v in fields.items()]
        self.items.append('(symbol (lib_id "%s") (at %g %g %d)%s (unit %d) (exclude_from_sim no) (in_bom %s) (on_board yes) (dnp no) (uuid "%s")\n%s\n%s\n(instances (project "%s" (path "%s" (reference "%s") (unit %d)))))' % (
            lid, x, y, rot, ' (mirror %s)' % mir if mir else '', unit, 'no' if power or lid.endswith((':TestPoint', ':MountingHole_Pad')) else 'yes', uid(self.name, ref, unit), '\n'.join(P),
            '\n'.join('(pin "%s" (uuid "%s"))' % (n, uid(self.name, ref, unit, n)) for n in nums), PROJECT, self.path, ref, unit))
        self.ends += [self.pins[ref, n] for n in nums]
        return ref
    def p(self, ref, num): return self.pins[ref, str(num)]
    def w(self, *pts):
        """점들을 잇는 선. 연속한 두 점은 가로나 세로로 나란해야 함"""
        for a, b in zip(pts, pts[1:]):
            a, b = [(round(q[0], 3), round(q[1], 3)) for q in (a, b)]
            assert a[0] == b[0] or a[1] == b[1], ('비스듬한 선', a, b)
            if a != b: self.wires.append((a, b))
    def pwr(self, net, x, y, rot=0):
        """전원 기호. GND는 아래로, 나머지는 위로 향함. 그물 이름 = Value"""
        if net == 'VREF': return self.label(net, x, y, 90 if rot == 0 else 270)     # 오피앰프 출력이라 전원 기호 대신 라벨
        lid = {'GND': 'power:GND', 'FLAG': 'power:PWR_FLAG'}.get(net, 'power:+9V')
        self.np = getattr(self, 'np', 0) + 1
        pre = '#FLG' if net == 'FLAG' else '#PWR'
        base = 100 * (1 + sorted(['power', 'mcu', 'codec', 'jacks', 'ui']).index(self.name))
        va = (0, 3.81) if (net == 'GND') == (rot == 0) else (0, -3.81)
        if rot == 90: va = (-5.5, 0) if net != 'GND' else (5.5, 0)     # 왼쪽(전원) / 오른쪽(GND)을 향함
        if rot == 270: va = (5.5, 0) if net != 'GND' else (-5.5, 0)
        self.part('%s%03d' % (pre, base + self.np), lid, 'PWR_FLAG' if net == 'FLAG' else net, x, y, rot, val_at=va, hide_value=net in ('GND', 'FLAG'))
    def label(self, net, x, y, rot=0, kind='label', shape='output'):
        j = {0: 'left', 90: 'left', 180: 'right', 270: 'right'}[rot]
        sh = ' (shape %s)' % shape if kind != 'label' else ''
        self.items.append('(%s "%s"%s (at %g %g %d) (effects (font (size 1.27 1.27)) (justify %s%s)) (uuid "%s"))' % (
            kind, net, sh, x, y, rot, j, ' bottom' if kind == 'label' else '', self.id()))
        if kind == 'hierarchical_label': self.hl = getattr(self, 'hl', []) + [(net, shape)]
    def text(self, t, x, y, size=1.5):
        self.items.append('(text "%s" (exclude_from_sim no) (at %g %g 0) (effects (font (size %g %g)) (justify left top)) (uuid "%s"))' % (t.replace('\n', '\\n'), x, y, size, size, self.id()))
    def box(self, x1, y1, x2, y2, title):
        self.items.append('(rectangle (start %g %g) (end %g %g) (stroke (width 0.15) (type dash)) (fill (type none)) (uuid "%s"))' % (x1, y1, x2, y2, self.id()))
        self.text(title, x1 + 1.5, y1 + 1.5, 2)
    def nc(self, ref, num): x, y = self.p(ref, num); self.items.append('(no_connect (at %g %g) (uuid "%s"))' % (x, y, self.id()))
    # 세로로 매다는 2핀 부품: 위 핀이 (x, y). top = 위로 갈 핀 번호
    def hang(self, ref, lid, value, x, y, end='GND', top='1', **k):
        kind = lid.split(':')[1]
        if kind.startswith(('D', '1N', 'LED')): rot = 270 if top == '1' else 90      # 다이오드: 1 = 캐소드
        else: rot = 0 if top == '1' else 180
        self.part(ref, lid, value, x, y + 3.81, rot, **k)
        assert self.p(ref, top) == (round(x, 3), round(y, 3)), (ref, self.p(ref, top), (x, y))
        if end: self.pwr(end, x, y + 7.62, 0 if end == 'GND' else 180)
        return (x, y + 7.62)
    def save(self):
        # 선 중간에 닿는 핀·선 끝에서 선을 나누고 접점을 찍음
        pts = set(self.ends) | {q for s in self.wires for q in s}
        seg = set()
        for a, b in self.wires:
            on = sorted(q for q in pts if min(a[0], b[0]) <= q[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= q[1] <= max(a[1], b[1]))
            seg |= set(zip(on, on[1:]))
        cnt = {}
        for q in [q for s in seg for q in s] + self.ends: cnt[q] = cnt.get(q, 0) + 1
        W = ['(wire (pts (xy %g %g) (xy %g %g)) (stroke (width 0) (type default)) (uuid "%s"))' % (*a, *b, self.id()) for a, b in sorted(seg)]
        J = ['(junction (at %g %g) (diameter 0) (color 0 0 0 0) (uuid "%s"))' % (*q, self.id()) for q, n in sorted(cnt.items()) if n > 2]
        out = '(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "%s") (paper "%s")\n(title_block (title "%s") (rev "0.1"))\n(lib_symbols\n%s\n)\n%s\n(embedded_fonts no))' % (
            uid('file', self.name), self.paper, self.title, '\n'.join(dump(s) for s in self.lib.values()), '\n'.join(J + W + self.items))
        (HERE / (self.name + '.kicad_sch')).write_text(dump(parse(out)) + '\n')

def save_root(sheets):
    out = []
    for i, s in enumerate(sheets):
        x, y, hl = 25.4 + 127 * (i % 3), 38.1 + 127 * (i // 3), getattr(s, 'hl', [])
        st = 2.54; h = max(20.32, st * (len(hl) + 1))
        pins = ''.join('(pin "%s" %s (at %g %g 0) (uuid "%s") (effects (font (size 1.27 1.27)) (justify right)))' % (n, sh, x + 60.96, y + st * (k + 1), uid('pin', s.name, n)) for k, (n, sh) in enumerate(hl))
        out.append('(sheet (at %g %g) (size 60.96 %g) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (stroke (width 0.15) (type solid)) (fill (color 0 0 0 0)) (uuid "%s")'
                   '(property "Sheetname" "%s" (at %g %g 0) (effects (font (size 1.5 1.5)) (justify left bottom))) (property "Sheetfile" "%s.kicad_sch" (at %g %g 0) (effects (font (size 1.27 1.27)) (justify left top)))%s'
                   '(instances (project "%s" (path "/%s" (page "%d")))))' % (x, y, h, uid('sheet', s.name), s.name, x, y - 0.7, s.name, x, y + h + 0.6, pins, PROJECT, ROOT, i + 2))
        for k, (n, sh) in enumerate(hl):
            out.append('(wire (pts (xy %g %g) (xy %g %g)) (stroke (width 0) (type default)) (uuid "%s"))' % (x + 60.96, y + st * (k + 1), x + 71.12, y + st * (k + 1), uid('w', s.name, n)))
            out.append('(label "%s" (at %g %g 0) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "%s"))' % (n, x + 71.12, y + st * (k + 1), uid('l', s.name, n)))
    (HERE / (PROJECT + '.kicad_sch')).write_text(dump(parse('(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "%s") (paper "A3")(title_block (title "Modular DSP Pedal") (rev "0.1"))(lib_symbols)%s(sheet_instances (path "/" (page "1")))(embedded_fonts no))' % (ROOT, ''.join(out)))) + '\n')
