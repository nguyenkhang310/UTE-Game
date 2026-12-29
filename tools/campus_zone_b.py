"""Khu B (Khoa Hóa học và Khoa học Sự sống, Khoa Xây dựng) và Khu C, dựng mới theo ảnh vệ tinh, ảnh và video thực địa.

Mặt bằng đo trên ảnh vệ tinh: Khu B hình chữ H rộng 55 m, dài 73 m, sân trong 24,5 × 29 m, mái tôn xanh ngọc có dải
lấy sáng; Khu C dài 68 m, thẳng hàng với Khu D. Mặt đứng theo video IMG_4185, IMG_4187 và các ảnh IMG_3714–3742:
lan can bê tông kem đổ nghiêng ra ngoài, tường gạch ở đầu hồi, bậc đá tím nâu, cửa sắt xám song ngang, máng cáp đột lỗ.
Thứ tự phòng khối tây đọc trên biển trong video; vị trí các xưởng Khoa Xây dựng ở khối đông là ước lượng.
"""
import copy
import math

import campus_labs as labs
import campus_lifts as lift
import campus_signs as signs
from campus_halls import Hall, finishes
from campus_kit import Side, classes, lamps, lettering, level, moved, passes, paved, place, props, sheet, solid, span, views
from campus_mesh import Mesh, surface, tiled
from campus_rooms import Decor, electric, limewash, openwall, pattern, steeldoor
from campus_zone_a import BlockD, palette_d

G, R, EDGE = .735, 3.2, 2.4
W0, W1, I0, I1 = -23.6, -21.2, -11.7, -9.3  # cánh tây: hành lang ngoài, phòng, hành lang trong
D0, D1, D2, D3 = 15.7, 18.1, 27.6, 30.0  # cánh đông
S, N = -277.4, -345.4
S2, N2 = S + EDGE, N - EDGE
B0, B1 = -316.8, -307.2  # dãy phòng thanh ngang chữ H
P0, P1 = -313.2, -310.8  # lối gạch xuyên qua mỗi cánh
WELL = (I1, -4.7, -314.6, -309.4)
OUTLINE = [(I1, S2), (W0, S2), (W0, N2), (I1, N2), (I1, B0 - EDGE), (D0, B0 - EDGE), (D0, N2), (D3, N2), (D3, S2), (D0, S2), (D0, B1 + EDGE), (I1, B1 + EDGE)]
PORCH = [('S', -22.4, S2), ('S', -10.5, S2), ('W', -312.0, W0), ('N', -10.5, N2), ('S', 16.9, S2), ('N', 16.9, N2), ('E', -312.0, D3), ('S', 3.2, B1 + EDGE), ('N', 3.2, B0 - EDGE)]
WIDE = 2.1
BRIDGES = [(-11.55, -9.45, -1), (15.85, 17.95, 1)]  # cầu nối tầng 2 sang Thư viện, thang rẽ về phía này

# Mặt cắt lan can (ra ngoài, cao so với sàn): dưới là bản kê, thân nghiêng ra, mép trên phẳng.
PARAPET = [[(.30, .92), (.16, -.42), (0, -.42), (0, 0), (.14, .92)], [(.46, .92), (.32, -.36), (0, -.26), (0, 0), (.28, .92)], [(.40, .34), (.32, -.36), (0, -.26), (0, 0), (.22, .34)]]
EAVE = [(1.0, .36), (.86, -.32), (0, -.28), (0, .36)]


def runs(points, gaps=()):
    """Cắt đường khép kín theo các ô chừa lối đi; trả về các đoạn gấp khúc và cờ khép kín."""
    found, current, broken = [], [points[0]], False
    for a, b in zip(points, points[1:] + points[:1]):
        axis = 0 if a[0] != b[0] else 1
        turn = 1 if b[axis] > a[axis] else -1
        cuts = []
        for x0, x1, z0, z1 in gaps:
            other = a[1 - axis]
            lo, hi, low, high = (x0, x1, z0, z1) if axis == 0 else (z0, z1, x0, x1)
            if low < other < high and min(a[axis], b[axis]) < lo and hi < max(a[axis], b[axis]):
                cuts.append((lo, hi) if turn > 0 else (hi, lo))
        for first, second in sorted(cuts, key=lambda c: c[0] * turn):
            spot = lambda v: (v, a[1]) if axis == 0 else (a[0], v)
            current.append(spot(first))
            found.append(current)
            current, broken = [spot(second)], True
        current.append(b)
    if not broken:
        return [points], True
    found[0] = current + found[0][1:]
    return found, False


def sweep(mesh, path, profile, mat, closed=False):
    """Kéo mặt cắt (ra ngoài, cao) dọc một đường gấp khúc; phía ngoài nằm bên trái hướng đi."""
    n = len(path)
    q = [(x, -z) for x, z in path]
    pairs = [(q[k], q[(k + 1) % n]) for k in range(n if closed else n - 1)]
    heading = []
    for (ax, ay), (bx, by) in pairs:
        d = math.hypot(bx - ax, by - ay)
        heading.append(((bx - ax) / d, (by - ay) / d))
    left = [(-dy, dx) for dx, dy in heading]
    out = []
    for k in range(n):
        if closed:
            a, b = left[k - 1], left[k]
        else:
            a, b = left[max(0, k - 1)], left[min(k, n - 2)]
        s = 1 + a[0] * b[0] + a[1] * b[1]
        out.append(((a[0] + b[0]) / s, (a[1] + b[1]) / s))
    verts = [(q[k][0] + out[k][0] * o, q[k][1] + out[k][1] * o, h) for k in range(n) for o, h in profile]
    size, faces = len(profile), []
    for k in range(n if closed else n - 1):
        a, b = k * size, ((k + 1) % n) * size
        for i in range(size):
            j = (i + 1) % size
            faces.append((a + i, b + i, b + j, a + j))
    if not closed:
        faces += [tuple(range(size)), tuple(range((n - 1) * size, n * size))[::-1]]
    mesh.add(verts, faces, mat)


def palette(m):
    m = copy.copy(finishes(m))
    m.trim = tiled('Bê tông sơn kem trắng Khu B', (.875, .86, .80), 'paint', 3.2)
    m.brick = tiled('Gạch đất nung Khu B', (.50, .30, .225), 'brick', 1.77, size=512)
    m.cream = limewash('Tường vôi kem Khu B', (.90, .865, .755))
    m.slats = limewash('Trần hành lang Khu B', (.87, .865, .83))
    m.gallery = pattern('Gạch hành lang kem Khu B', (.765, .715, .625), 1.6, .30, cols=4, seam=(.55, .51, .44), width=.008, vary=.02, cloud=.06)
    m.purple = tiled('Bậc đá mài tím nâu Khu B', (.50, .425, .425), 'granite', 1.2, .5)
    m.sash = surface('Khung sắt xám Khu B', (.255, .27, .265), .5)
    m.relief = tiled('Gạch xi măng vân nổi sân Khu B', (.60, .60, .575), 'paving', 1.6)
    m.redrail = surface('Tay vịn thang nâu đậm Khu B', (.13, .07, .058), .5)
    m.tray = surface('Máng cáp sơn trắng Khu B', (.62, .64, .63), .45)
    m.duct = surface('Ống hút khí xám Khu B', (.12, .125, .125), .5)
    m.soffit = pattern('Trần tôn nâu xám tầng mái Khu B', (.42, .40, .385), 1.8, .6, stripes=('u', 12), cloud=.05)
    m.lightroof = pattern('Dải tôn sáng mái Khu B', (.74, .77, .755), 2.4, .5, stripes=('u', 9), cloud=.05)
    return m


class BlockB(Hall):
    """Tòa chữ H ba tầng: hành lang vươn ra không cột ngoài, lan can bê tông nghiêng."""
    rails = ('lan-can-thep', 'lan-can-thep-ngan')

    def parapets(self, i, gaps):
        h = self.h(i)
        found, closed = runs(OUTLINE, gaps)
        for path in found:
            sweep(self.body, path, [(o, h + y) for o, y in PARAPET[i]], self.m.trim, closed)
            for (xa, za), (xb, zb) in zip(path, path[1:] + (path[:1] if closed else [])):
                nx, nz = (zb - za), -(xb - xa)  # phía ngoài, tọa độ game
                d = math.hypot(nx, nz)
                nx, nz = nx / d, nz / d
                x0, x1 = sorted((xa, xb))
                z0, z1 = sorted((za, zb))
                solid(min(x0, x0 + nx * .32), max(x1, x1 + nx * .32), min(z0, z0 + nz * .32), max(z1, z1 + nz * .32), h - .45, h + (.92 if i == 0 else 1.35))
                if i == 2:
                    self.rail(h, xa + nx * .3, za + nz * .3, xb + nx * .3, zb + nz * .3, block=False)

    def bracket(self, i, xa, za, xb, zb):
        """Dầm thon dưới sàn tầng i, dày ở chân tường (a), mỏng dần ra mép (b)."""
        top = (self.h(i) if i < 3 else self.h(3)) - .26
        d = math.hypot(xb - xa, zb - za)
        nx, nz = -(zb - za) / d * .11, (xb - xa) / d * .11
        ring = lambda x, z, low: [(x - nx, -(z - nz), low), (x + nx, -(z + nz), low), (x + nx, -(z + nz), top), (x - nx, -(z - nz), top)]
        a, b = ring(xa, za, top - .40), ring(xb, zb, top - .08)
        self.body.add(a + b, [(0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7), (2, 3, 7, 6)], self.m.trim)

    def bracing(self, i, doors):
        """Dầm và trụ áp tường theo bước 4 m dọc mọi hành lang."""
        lower = i - 1
        def line(lo, hi, wall, edge, along_z):
            n = max(1, round((hi - lo) / 4.1))
            for k in range(n + 1):
                t = lo + (hi - lo) * k / n
                a, b = ((wall, t), (edge, t)) if along_z else ((t, wall), (t, edge))
                self.bracket(i, *a, *b)
                s = math.copysign(.09, edge - wall)
                if any(abs((q[1] if along_z else q[0]) - t) < 1.05 and abs((q[0] if along_z else q[1]) - wall) < .5 for q in doors):
                    continue
                x0, x1, z0, z1 = (wall, wall + s, t - .15, t + .15) if along_z else (t - .15, t + .15, wall, wall + s)
                span(self.body, x0, x1, z0, z1, self.h(lower), self.h(i) - .26, self.m.trim)
        for wall, edge in ((W1, W0), (I0, I1), (D1, D0), (D2, D3)):
            line(N + .15, P0 - .15, wall, edge, True)
            line(P1 + .15, S - .15, wall, edge, True)
        for x0, x1 in ((W1, I0), (D1, D2)):
            line(x0 + 1.6, x1 - 1.6, S, S2, False)
            line(x0 + 1.6, x1 - 1.6, N, N2, False)
        line(-4.4, D0 - .15, B1, B1 + EDGE, False)
        line(-4.4, D0 - .15, B0, B0 - EDGE, False)


def porch(hall, face, at, edge):
    """Bậc đá tím nâu giữa hai thành bậc kem vát xuống."""
    m, h, run, n = hall.m, hall.base, 1.75, 5
    rect = (at - WIDE / 2, at + WIDE / 2, edge, edge) if face in 'NS' else (edge, edge, at - WIDE / 2, at + WIDE / 2)
    side = Side(rect, face)
    for k in range(n):
        side.box(hall.body, 0, WIDE, -.02 if not k else 0, run * (n - k) / n, h * k / n, h * (k + 1) / n - (.002 if k == n - 1 else 0), m.purple)
    side.box(hall.body, 0, WIDE, -.1, .06, h - .05, h + .001, m.gallery)
    (xa, za), (xb, zb) = side.at(0, 0), side.at(WIDE, run)
    pair = {'E': (h, 0), 'W': (0, h), 'S': (0, h), 'N': (h, 0)}[face]
    level(min(xa, xb), max(xa, xb), min(za, zb), max(za, zb), *pair, across=face in 'EW')
    for u in (-.10, WIDE + .10):
        ring = lambda w: [(*side.at(w, v), y) for v, y in ((-.05, 0), (run + .12, 0), (run + .12, .62), (.10, h + .92), (-.05, h + .92))]
        a, b = ring(u - .09), ring(u + .09)
        verts = [(x, -z, y) for x, z, y in a + b]
        faces = [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(k, k + 5, (k + 1) % 5 + 5, (k + 1) % 5) for k in range(5)]
        hall.body.add(verts, faces, m.trim)
        hall.body.add(verts, [f[::-1] for f in faces], m.trim)
        side.block(u - .09, u + .09, -.05, run + .12, 0, h + .6)
    line = [(WIDE / 2, -.9, h), (WIDE / 2, 0, h), (WIDE / 2, run, 0), (WIDE / 2, run + .9, 0)]
    passes.append([[round(side.at(u, v)[0], 3), y, round(side.at(u, v)[1], 3)] for u, v, y in line])


def banner(hall, face, u0, u1, key, i=1):
    """Biển khoa căng trên mặt lan can nghiêng của tầng 2."""
    side = Side((W0, I1, N2, S2) if u1 < 0 else (D0, D3, N2, S2), face)
    h = hall.h(i)
    tall = (u1 - u0) / signs.ratio(key)
    low, high = .28 - tall / 2, .28 + tall / 2
    lean = lambda y: .32 + (y + .36) * .1094 + .022
    base = side.x0 if face == 'S' else side.x1
    spot = lambda x: (x - base) if face == 'S' else (base - x)
    a, b = sorted((spot(u0), spot(u1)))
    corners = [(*side.at(a, lean(low)), h + low), (*side.at(b, lean(low)), h + low), (*side.at(b, lean(high)), h + high), (*side.at(a, lean(high)), h + high)]
    signs.quad(hall.fine, [(x, -z, y) for x, z, y in corners], key, lit=True)
    x, z = side.at((a + b) / 2, 2.6)
    lamps.append([round(x, 2), round(h + .5, 2), round(z, 2), 9, 7, 'e8f0ff'])


def halves(lo, hi, codes, kind='lop'):
    """Chia đều dải [lo, hi] từ nam ra bắc theo thứ tự mã; hai phòng kề nhau quay lưng vào nhau."""
    step, rooms = (hi - lo) / len(codes), []
    for k, code in enumerate(codes):
        rooms.append((round(hi - step * (k + 1), 3), round(hi - step * k, 3), code, 'lo' if k % 2 else 'hi', kind))
    return rooms[::-1]


def khu_b(group, m):
    m = palette(m)
    hall = BlockB(group, m, 'b', 'Khu B', base=G, rise=R, walls=m.cream, lit=.42, seed=7)
    hall.under, hall.capwall, hall.frame, hall.glaze = G - .30, m.brick, m.sash, 'sat'
    hall.pane = hall.outpane = (2.55, 2.32, .95, 2.80)
    hall.transom, hall.leafdoor = (2.22, 2.80), lambda room, face, s, width: steeldoor(room, face, s, width, 2.14)
    hall.makers = labs.CHEMISTRY | labs.CIVIL
    hall.bright = {'B109', 'B107', 'B103'}
    hall.boards = {code: code.lower() for code in hall.makers}
    hall.titles = {'B109': 'PTN QUÁ TRÌNH VÀ THIẾT BỊ', 'B108': 'KHO HÓA CHẤT', 'B107': 'XƯỞNG TT CÔNG NGHỆ THỰC PHẨM 3', 'B106A': 'PTN PHÂN TÍCH MÔI TRƯỜNG', 'B106': 'PTN XỬ LÝ CHẤT THẢI', 'B106B': 'PHÂN TÍCH KỸ THUẬT CAO 1',
                   'B101': 'PTN CƠ HỌC ĐẤT', 'B102': 'PTN VẬT LIỆU XÂY DỰNG', 'B103': 'THỰC TẬP NGHỀ XÂY DỰNG', 'B104': 'THỰC HÀNH TRẮC ĐỊA', 'B105': 'THỰC HÀNH MEP',
                   'B201': 'BM CÔNG NGHỆ HÓA HỌC', 'B202': 'BM CÔNG NGHỆ THỰC PHẨM', 'B203': 'BM CÔNG NGHỆ MÔI TRƯỜNG'}
    body, fine = hall.body, hall.fine
    west, east = (W1, I0), (D1, D2)
    for i in range(3):
        h, n = hall.h(i), i + 1
        start = len(passes)
        if i == 0:
            hall.front_door, hall.through = True, set(hall.makers) - {'B108'}
            hall.row(0, (*west, P1, -297.4), 'W', [(P1, -297.4, 'B107', 'lo', 'lab')], building='Khu B')
            hall.row(0, (*west, -297.4, -290.4), 'E', [(-297.4, -290.4, 'B108', 'hi', 'lab')], building='Khu B')
            hall.row(0, (*west, -290.4, S), 'W', [(-290.4, S, 'B109', 'hi', 'lab')], building='Khu B')
            hall.row(0, (*west, N, P0), 'W', [(N, -334.6, 'B106B', 'lo', 'lab'), (-334.6, -323.6, 'B106', 'hi', 'lab'), (-323.6, P0, 'B106A', 'hi', 'lab')], building='Khu B')
            hall.row(0, (*east, N, P0), 'W', [(N, -329.3, 'B101', 'lo', 'lab'), (-329.3, P0, 'B102', 'hi', 'lab')], building='Khu B')
            hall.row(0, (*east, P1, S), 'W', [(P1, -299.4, 'B103', 'lo', 'lab'), (-299.4, -288.4, 'B104', 'lo', 'lab'), (-288.4, S, 'B105', 'hi', 'lab')], building='Khu B')
            hall.front_door, hall.through = False, set()
        else:
            name = lambda k: f'B{n}{k:02d}'
            hall.row(i, (*west, P1, S), 'W', halves(P1, S, [name(9), name(8), name(7)]), building='Khu B')
            hall.row(i, (*west, N, P0), 'W', halves(N, P0, [name(6), name(5), name(4)]), building='Khu B')
            hall.row(i, (*east, P1, S), 'W', halves(P1, S, [name(15), name(14), name(13)]), building='Khu B')
            hall.row(i, (*east, N, P0), 'W', halves(N, P0, [name(12), name(11), name(10)]), building='Khu B')
        codes = ('B110', 'B111', 'B112') if i == 0 else tuple(f'B{n}0{k}' for k in (1, 2, 3))
        hall.row(i, (-4.6, D0, B0, B1), 'S', [(-4.6, -.6, f'WC-B{n}', 'out', 'wc')] + [(-.6 + k * 5.4, 4.8 + k * 5.4 if k < 2 else D0, code, 'out', 'van-phong') for k, code in enumerate(codes)], building='Khu B')
        doors = [(line[1][0], line[1][2]) for line in passes[start:]]
        # Sàn hành lang quanh hai cánh và hai bên thanh ngang.
        floors = [(a, b, N2, S2) for a, b in ((W0, W1), (I0, I1), (D0, D1), (D2, D3))] + [(a, b, *q) for a, b in (west, east) for q in ((S, S2), (N2, N), (P0, P1))] + [(I1, D0, B1, B1 + EDGE), (I1, D0, B0 - EDGE, B0)]
        floors += [(I1, -4.6, B0, B1)] if i == 0 else [(I1, -4.6, B0, WELL[2]), (I1, -4.6, WELL[3], B1)]
        for q in floors:
            hall.plate(i, *q)
        gaps = [(at - WIDE / 2, at + WIDE / 2, edge - .1, edge + .1) if face in 'NS' else (edge - .1, edge + .1, at - WIDE / 2, at + WIDE / 2) for face, at, edge in PORCH] if i == 0 else [(a, b, S2 - .1, S2 + .1) for a, b, _ in BRIDGES] if i == 1 else []
        hall.parapets(i, gaps)
        hall.bracing(i + 1, doors)
        high = h + R - .30
        for x, step in (((W0 + W1) / 2, 7), ((I0 + I1) / 2, 7), ((D0 + D1) / 2, 7), ((D2 + D3) / 2, 9)):
            hall.tubes(i, [(x, N2 + 3.6 + step * k) for k in range(int((S2 - N2 - 4) / step) + 1)], every=2, high=high)
        for z in (B1 + EDGE / 2, B0 - EDGE / 2):
            hall.tubes(i, [(x, z) for x in (-6, .4, 6.8, 13.2)], along='x', every=2, high=high)
        for x in (-16.4, 22.8):
            hall.tubes(i, [(x, z) for z in (S2 - 1.2, N2 + 1.2, (P0 + P1) / 2)], along='x', every=3, high=high)
        # Máng cáp đột lỗ treo sát tường hành lang trong (video 4187).
        for x in (I0 + .42, D1 - .42):
            span(fine, x - .15, x + .15, N + .5, S - .5, high - .50, high - .44, m.tray)
            for k in range(17):
                z = N + 2 + k * 4.05
                fine.tube([(x + .13, -z, high - .46), (x + .13, -z, high)], .008, m.iron, 4)
                span(fine, x - .19, x + .19, z - .02, z + .02, high - .53, high - .50, m.iron)
            if i == 0:
                for k in range(int((S - N - 1.4) / .34)):
                    z = N + .8 + k * .34
                    u = x + (-.06 if k % 2 else .06)
                    fine.add([(u - .012, -z - .05, high - .502), (u + .012, -z - .05, high - .502), (u + .012, -z + .05, high - .502), (u - .012, -z + .05, high - .502)], [(3, 2, 1, 0)], m.black)
    for face, at, edge in PORCH:
        porch(hall, face, at, edge)
    for i in range(2):
        hall.ustair(i, WELL, 'W', sides=('rail', 'rail', 'wall'), cap=i == 1, mat=m.purple)
    x = WELL[1]
    span(body, x, x + .1, B0, B1, 0, hall.h(3) - .28, m.brick)
    roof(hall)
    bridges(hall)
    dress(hall)
    hall.finish()
    for entry in classes:
        if entry[0] == 'B213':
            views['lop-d'] = entry[4:9]


def roof(hall):
    """Bản mái dày sơn trắng và mái tôn xanh ngọc bốn dốc, giữa có dải tôn sáng nhô cao (ảnh vệ tinh)."""
    m, h = hall.m, hall.h(3)
    body = hall.body
    for x0, x1 in ((W0, I1), (D0, D3)):
        span(body, x0, x1, N2, S2, h - .26, h, m.trim)
    span(body, I1, D0, B0 - EDGE, B1 + EDGE, h - .26, h, m.trim)
    for q in ((W0, W1, N2, S2), (I0, I1, N2, S2), (D0, D1, N2, S2), (D2, D3, N2, S2), (W1, I0, S, S2), (D1, D2, S, S2), (W1, I0, N2, N), (D1, D2, N2, N), (I1, D0, B1, B1 + EDGE), (I1, D0, B0 - EDGE, B0)):
        span(body, *q, h - .275, h - .26, m.soffit)
    sweep(body, OUTLINE, [(o, h + y) for o, y in EAVE], m.trim, True)
    # Cột mảnh đỡ mép mái ở tầng 3 và ống thoát nước đi dọc xuống đất.
    for x, sign in ((W0, -1), (D3, 1), (I1, 1), (D0, -1)):
        for z in [N2 + .16 + k * (S2 - N2 - .32) / 9 for k in range(10)]:
            if x in (I1, D0) and B0 - EDGE - .4 < z < B1 + EDGE + .4:
                continue
            span(body, x + sign * .16 - .09, x + sign * .16 + .09, z - .09, z + .09, hall.h(2) + .3, h - .26, m.trim)
        for z in (S2 - 9.4, (S2 + N2) / 2 + 9, N2 + 9.4):
            px = x + sign * .56
            hall.fine.tube([(px, -z, h - .2), (px, -z, .12)], .055, m.trim, 7)
            solid(px - .07, px + .07, z - .07, z + .07, 0, 9)
    top = Mesh('Khu B · mái tôn xanh ngọc', hall.group)
    e, peak = h + .36, h + 1.95
    for x0, x1 in ((W0 - .92, I1 + .92), (D0 - .92, D3 + .92)):
        c, z0, z1 = (x0 + x1) / 2, N2 - .92, S2 + .92
        a, b, y0, y1 = c - 2.3, c + 2.3, z0 + 6.0, z1 - 6.0
        sheet(top, [(x0, z0, e), (x0, z1, e), (a, y1, peak), (a, y0, peak)], m.ribx)
        sheet(top, [(x1, z1, e), (x1, z0, e), (b, y0, peak), (b, y1, peak)], m.ribx)
        sheet(top, [(x0, z1, e), (x1, z1, e), (b, y1, peak), (a, y1, peak)], m.ribz)
        sheet(top, [(x1, z0, e), (x0, z0, e), (a, y0, peak), (b, y0, peak)], m.ribz)
        span(top, a - .2, b + .2, y0 - .2, y1 + .2, peak - .25, peak + .42, m.lightroof)
        for z in (y0, y1):
            span(top, a, b, z - .24, z + .24, peak - .1, peak + .30, m.sash)
    c0, c1, z0, z1 = (W0 + I1) / 2, (D0 + D3) / 2, B0 - EDGE - .92, B1 + EDGE + .92
    mid = (z0 + z1) / 2
    sheet(top, [(c0, z1, e), (c1, z1, e), (c1, mid + .9, peak - .1), (c0, mid + .9, peak - .1)], m.ribz)
    sheet(top, [(c1, z0, e), (c0, z0, e), (c0, mid - .9, peak - .1), (c1, mid - .9, peak - .1)], m.ribz)
    span(top, c0, c1, mid - 1.0, mid + 1.0, peak - .3, peak + .1, m.lightroof)
    top.finish()
    library_roof(hall)


def library_roof(hall):
    """Mái Thư viện theo ảnh vệ tinh: bốn dốc xanh ngọc, nóc thông gió sơn trắng ở giữa, máng xối quanh mép."""
    m, top = hall.m, Mesh('Thư viện · mái tôn xanh ngọc', hall.group)
    x0, x1, z0, z1, e, peak = -15.5, 22.6, -270.2, -248.5, 13.12, 15.7
    a, b, c, d = x0 + 9.2, x1 - 9.2, z0 + 9.0, z1 - 9.0
    span(top, x0 + .12, x1 - .12, z0 + .12, z1 - .12, 12.92, e - .02, m.trim)
    sheet(top, [(x0, z1, e), (x1, z1, e), (b, d, peak), (a, d, peak)], m.ribz)
    sheet(top, [(x1, z0, e), (x0, z0, e), (a, c, peak), (b, c, peak)], m.ribz)
    sheet(top, [(x0, z0, e), (x0, z1, e), (a, d, peak), (a, c, peak)], m.ribx)
    sheet(top, [(x1, z1, e), (x1, z0, e), (b, c, peak), (b, d, peak)], m.ribx)
    span(top, a - .2, b + .2, c - .2, d + .2, peak - .25, peak + .55, m.lightroof)
    for z in (c, d):
        span(top, a, b, z - .24, z + .24, peak - .05, peak + .40, m.sash)
    for x, z, u, w in ((x0, z0, a, c), (x1, z0, b, c), (x0, z1, a, d), (x1, z1, b, d)):  # sống mái
        top.tube([(x, -z, e + .03), (u, -w, peak + .03)], .09, m.lightroof, 6)
    for q in ((x0, x1, z0 - .16, z0), (x0, x1, z1, z1 + .16), (x0 - .16, x0, z0, z1), (x1, x1 + .16, z0, z1)):
        span(top, *q, 12.90, 13.16, m.trim)
    top.finish()


def bridges(hall):
    """Hai cầu nối tầng 2 bụng cong trước Thư viện và thang ngoài rẽ ngang ở cuối cầu."""
    m, h, body = hall.m, hall.h(1), hall.body
    far, z1 = -269.5, S2 - .02
    for x0, x1, turn in BRIDGES:
        hall.plate(1, x0, x1, z1, far, thick=.24)
        n = 10
        arch = lambda t: h - .30 - .62 * (2 * t - 1) ** 4
        for x, s in ((x0, -1), (x1, 1)):
            end = far if s != turn else far - 1.5  # chừa miệng thang
            for k in range(n):
                a, b = k / n, (k + 1) / n
                za, zb = z1 + (far - z1) * a, z1 + (far - z1) * b
                up = .92 if min(zb, end) - za > .1 and zb <= end + .01 else 0
                ring = lambda q: [(q, -za, arch(a)), (q, -zb, arch(b)), (q, -zb, h + up), (q, -za, h + up)]
                p, r = ring(x + (0 if s < 0 else -.14)), ring(x + (.14 if s < 0 else 0))
                body.add(p + r, [(0, 1, 2, 3), (7, 6, 5, 4), (3, 2, 6, 7), (4, 5, 1, 0)], m.trim)
                body.add(p + r, [(3, 2, 1, 0), (4, 5, 6, 7)], m.trim)
            solid(x - .1, x + .1, z1, end, h - .3, h + 1.35)
        for k in range(n):
            a, b = k / n, (k + 1) / n
            za, zb = z1 + (far - z1) * a, z1 + (far - z1) * b
            sheet(body, [(x0, zb, arch(b) + .02), (x1, zb, arch(b) + .02), (x1, za, arch(a) + .02), (x0, za, arch(a) + .02)], m.trim)
        span(body, x0, x1, far - .14, far, h - .92, h + .92, m.trim)
        solid(x0, x1, far - .1, far + .1, h - .3, h + 1.35)
        for x in (x0 + .16, x1 - .16):
            span(body, x - .16, x + .16, far - .34, far - .02, 0, h - .6, m.trim)
            solid(x - .16, x + .16, far - .34, far - .02, 0, h - .6)
        side = Side((x0, x1, far - 1.5, far), 'E' if turn > 0 else 'W')
        run = 5.9
        hall.flight(side, .08, 1.42, run, 0, 0, h, m.purple, n=24)
        for u in (.10, 1.40):
            hall.handrail(side, u, run, 0, 0, h)
            for k in range(4):
                side.block(u - .06, u + .06, run * k / 4, run * (k + 1) / 4, 0, h * (1 - k / 4) + 1.0)
        for k in range(3):  # gầm thang thấp thì không chui vào
            side.block(.1, 1.4, run - .95 * (k + 1), run - .95 * k, 0, max(.05, h * .95 * k / run - .2))
        line = [(.75, run + .9, 0), (.75, run, 0), (.75, 0, h), (.75, -.9, h)]
        passes.append([[round(side.at(u, v)[0], 3), y, round(side.at(u, v)[1], 3)] for u, v, y in line])
        lamps.append([round((x0 + x1) / 2, 2), round(h - 1.0, 2), -272.4, 11, 7, 'fff2dc'])
        hall.fine.tube([((x0 + x1) / 2, 272.4, h - .36), ((x0 + x1) / 2, 272.4, h - .31)], .15, m.tube, 14)


def dress(hall):
    """Biển khoa, chữ B, thông báo, máy lạnh, phuy hóa chất và ống hút khí dọc hành lang (video 4185)."""
    m, fine, h = hall.m, hall.fine, hall.base
    banner(hall, 'S', -18.6, -12.2, 'khoa-hoa')
    banner(hall, 'S', 19.6, 26.0, 'khoa-xay-dung')
    banner(hall, 'N', -19.6, -13.2, 'khoa-hoa')
    banner(hall, 'N', 19.6, 26.0, 'khoa-xay-dung')
    court = Side((I1, D0, B0 - EDGE, B1 + EDGE), 'S')
    lettering(hall.group, 'B', court, 14.4, .50, hall.h(1) + .34, .9, .82, m.signred, hall.kit.bold)
    lamps.append([round(I1 + 14.4, 2), round(hall.h(1) + .6, 2), round(B1 + EDGE + 2.6, 2), 9, 7, 'ffe2c0'])
    # Tường gạch đầu hồi: khung thông báo, sơ đồ phòng, máy lạnh.
    for x0, x1, keys in ((W1, I0, ('to-4', 'to-5', 'to-0', 'so-do-b')), (D1, D2, ('to-4', 'to-3', 'so-do-b'))):
        wall = Side((x0, x1, N, S), 'S')
        for k, key in enumerate(keys):
            signs.board(fine, wall, 3.4 + k * 1.35, .05, h + 1.72, key, height=.86, back=m.white, frame=m.chrome)
        for u in (.9, 1.9):
            wall.box(fine, u - .40, u + .40, .06, .36, h + .10, h + .66, m.white)
            fine.tube([(*[(q[0], -q[1]) for q in [wall.at(u - .1, .361)]][0], h + .38), (*[(q[0], -q[1]) for q in [wall.at(u - .1, .372)]][0], h + .38)], .22, m.sash, 18)
    # Kho hóa chất: biển cấm trên cánh cửa cạnh hành lang trong.
    inner = Side((W1, I0, N, S), 'E')
    signs.board(fine, inner, S + 290.4 + 3.6, .03, h + 1.62, 'nguy-hiem', height=.42)
    for z in (-279.9, -301.0, -326.0):
        signs.board(fine, inner, S - z, .03, h + 2.5, 'bien-cam', width=.62)
    # Ống hút khí và quạt ly tâm trước phòng xử lý chất thải.
    top = h + R - .62
    for z in (-327.4, -340.2):
        fine.tube([(W0 + .3, -z, top), (W1 - .55, -z, top), (W1 - .30, -z, top - .14), (W1 - .30, -z, top - .42)], .095, m.duct, 10)
        fine.tube([(W1 - .46, -z, top - .62), (W1 - .16, -z, top - .62)], .27, m.duct, 18)
        fine.tube([(W1 - .66, -z, top - .62), (W1 - .46, -z, top - .62)], .11, m.iron, 10)
        span(fine, W1 - .50, W1, z - .03, z + .03, top - .96, top - .90, m.iron)
    span(fine, W1 - .95, W1 - .88, -336.0, -328.6, h + .001, h + .005, m.yellow)
    put = lambda kind, x, z, yaw=0.0: props.setdefault(kind, []).append([round(x, 2), round(z, 2), round(yaw, 3), 1, h])
    def beside(kind, z, half, deep, tall, yaw=0.0):
        put(kind, W1 - deep - .04, z, yaw)
        solid(W1 - deep * 2 - .04, W1, z - half, z + half, h, h + tall)
    beside('phuy', -330.0, .32, .31, .95)
    beside('can-nhua', -331.2, .42, .33, .5, -math.pi / 2)
    beside('can-nhua', -334.4, .42, .33, .5, -math.pi / 2)
    beside('tu-lanh', -307.9, .33, .34, 1.7, -math.pi / 2)
    beside('dan-nong', -293.4, .55, .33, 1.65, -math.pi / 2)
    beside('ghe-dai', -304.6, .80, .16, .46, math.pi / 2)
    # Tháp giải nhiệt nhỏ bằng thép xám đứng giữa hành lang (đoạn 019–020).
    x, z = W1 - .46, -295.4
    fine.tube([(x, -z, h + .30), (x, -z, h + .36), (x, -z, h + 1.35), (x, -z, h + 1.62), (x, -z, h + 1.72)], [.30, .38, .38, .20, .20], m.tray, 20)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        fine.tube([(x + .28 * math.cos(a), -z + .28 * math.sin(a), h), (x + .28 * math.cos(a), -z + .28 * math.sin(a), h + .34)], .022, m.iron, 5)
    solid(x - .38, x + .38, z - .38, z + .38, h, h + 1.7)
    for k, z in enumerate((-283.2, -283.6, -286.8)):
        put('ghe-nhua', W0 + .24, z, k)
    for z in (-341.6, -339.2):
        put('ghe-dai', D3 - .22, z, math.pi / 2)


# ---------- Khu C ----------

C0, C1, C2, C3 = -51.0, -49.25, -37.9, -36.0
CN0, CN1, CS0, CS1 = -342.0, -335.2, -280.5, -273.5
LIFT = -275.4  # mặt trước buồng thang máy kính ở cuối hiên phía đường
LAB = (-13.92, -38.40)  # độ dời bốn phòng thí nghiệm điện từ hệ tọa độ cũ
LAB_DOORS = (-324.7, -314.05, -301.0, -289.5)


def training(room, face, s, lit):
    """GE-UTE Training Center: bàn thực hành tủ điện, mô hình truyền động, màn hình."""
    m, W, D = room.m, room.W, room.D
    labs.base(room, lit, floor=m.tile, beams=False, fans=0)
    room.on('F', W * .5 - 1.6, W * .5 + 1.6, .95, 2.35, .02, .06, m.black)
    room.on('F', W * .5 - 1.55, W * .5 + 1.55, 1.0, 2.30, .06, .065, m.tv if lit else m.screen)
    for u in (W * .24, W * .50, W * .76):
        for v in (3.4, 5.6, 7.8):
            if v < D - 1.6:
                room.put('ban-dieu-khien' if v == 5.6 else 'ban-plc', u, v)
                room.put('ghe-luoi', u, v + 1.0, room.rng.uniform(-.4, .4))
    for k in range(5):
        room.put('tu-dien', 1.4 + k * (W - 2.8) / 4, D - .45)
    room.view('ge-ute', W * .62, 1.6, math.pi + .35, -.06)


def switchgear(room, face, s, lit):
    """C-100: phòng thực hành cạnh sảnh, bàn đôi có tủ điện áp tường."""
    m, W, D = room.m, room.W, room.D
    labs.base(room, lit, floor=m.tile, beams=False, fans=2)
    labs.board(room, W * .5, 3.0)
    room.put('ban-gv', W * .72, 1.3, math.pi)
    for u in (W * .30, W * .70):
        for v in (3.7, 5.6):
            room.put('ban-xam', u, v)
            for k in (-.6, .6):
                room.put('ghe-xoay-xanh', u + k, v + .8, k)
    for k in range(6):
        room.put('tu-dien', 1.2 + k * (W - 2.4) / 5, D - .42)


def stair_in(hall, face, z, wide, stone, rails):
    """Bậc lên hiên trệt Khu C: phía sân đá hồng thành trắng, phía đường granite đen tay vịn thép."""
    m, h, n, tread = hall.m, hall.base, 5, .33
    side = Side((C0, C3, z - wide / 2, z + wide / 2), face)
    run = n * tread
    for k in range(n):
        side.box(hall.body, 0, wide, 0, tread * (n - k), h * k / n, h * (k + 1) / n - (.002 if k == n - 1 else 0), stone)
    (xa, za), (xb, zb) = side.at(0, 0), side.at(wide, run)
    level(min(xa, xb), max(xa, xb), min(za, zb), max(za, zb), *((h, 0) if face == 'E' else (0, h)), across=True)
    for u in (0, wide):
        ring = lambda w, up: [(*side.at(w, v), y) for v, y in ((0, 0), (run, 0), (run, .18 + up), (0, h + up))]
        up = .28 if rails else .92
        a, b = ring(u - .10, up), ring(u + .10, up)
        verts = [(x, -zz, y) for x, zz, y in a + b]
        faces = [(0, 1, 2, 3), (7, 6, 5, 4), (3, 2, 6, 7), (1, 5, 6, 2), (0, 3, 7, 4)]
        hall.body.add(verts, faces, m.trim)
        hall.body.add(verts, [f[::-1] for f in faces], m.trim)
        if rails:
            p, q = side.at(u, 0), side.at(u, run)
            for lift_ in (.62, .80, 1.0):
                hall.fine.tube([(p[0], -p[1], h + lift_), (q[0], -q[1], .1 + lift_)], .022, m.rod, 6)
            for t in (0, .5, 1):
                x, y = p[0] + (q[0] - p[0]) * t, h * (1 - t) + .1 * t
                hall.fine.tube([(x, -p[1], y), (x, -p[1], y + 1.0)], .024, m.rod, 6)
        else:
            a, b = ring(u - .13, up), ring(u + .13, up)
            cap = [(x, -zz, y) for x, zz, y in (a[3], a[2], b[2], b[3])]
            low, high = [(x, y, z_ - .002) for x, y, z_ in cap], [(x, y, z_ + .07) for x, y, z_ in cap]
            hall.body.add(low + high, [(4, 5, 6, 7), (7, 6, 5, 4), (0, 1, 5, 4), (4, 5, 1, 0), (3, 7, 6, 2), (2, 6, 7, 3), (1, 2, 6, 5), (5, 6, 2, 1)], m.rosegranite)
        side.block(u - .10, u + .10, 0, run, 0, h + .7)
    line = [(wide / 2, -.9, h), (wide / 2, 0, h), (wide / 2, run, 0), (wide / 2, run + .9, 0)]
    passes.append([[round(side.at(u, v)[0], 3), y, round(side.at(u, v)[1], 3)] for u, v, y in line])


def lab_floor(hall):
    """Tầng 2 Khu C: tường hai mặt cho bốn phòng thí nghiệm dựng sẵn trong campus_rooms.electric()."""
    m, h = hall.m, hall.h(1)
    top, rect = h + hall.rise - .28, (C1, C2, CN1, CS0)
    for face in 'EW':
        side = Side(rect, face)
        to = (lambda z: CS0 - z) if face == 'E' else (lambda z: z - CN1)
        holes = [(to(z) - 1.09, to(z) + 1.09, h, h + 2.30, 'cua') for z in LAB_DOORS] if face == 'E' else []
        stops = sorted([(a - .25, b + .25) for a, b, *_ in holes] + [(-1, .5), (side.length - .5, 99)])
        for (_, a), (b, _) in zip(stops, stops[1:]):
            n = max(1, round((b - a) / 3.0))
            for k in range(n):
                c, w = a + (b - a) * (k + .5) / n, min(2.4, (b - a) / n - .35)
                holes.append((c - w / 2, c + w / 2, h + .95, h + 2.45, 'kinh'))
        openwall(hall.body, m, side, top, holes, m.brick, m.wall, thick=.2, base=h, tall=(h, top))
        if face == 'E':
            for z, key, code in zip(LAB_DOORS, ('c-tdh', 'c-dt', 'c-md', 'c-htd'), ('C204', 'C203', 'C202', 'C201')):
                signs.board(hall.fine, side, to(z), .05, h + 2.62, key, width=1.15, back=m.white)
                x = C2
                passes.append([[round(x + 1.0, 3), h, z], [x, h, z], [round(x - 1.1, 3), h, z]])
                level(C2 - .4, C2 + .1, z - 1.1, z + 1.1, h)
    span(hall.body, *rect, h - .30, h - .04, m.trim)
    for a, b in ((CN1, CN1 + .24), (CS0 - .24, CS0)):
        span(hall.body, C1 + .2, C2 - .2, a, b, h, top, m.brick)
        solid(C1 + .2, C2 - .2, a, b, h, top)


def khu_c(group, decor):
    m = palette_d(decor)
    hall = BlockD(group, m, 'c', 'Khu C', base=.75, rise=3.5, walls=m.brick, lit=.38, seed=9)
    hall.titles = {'C-100': 'THỰC HÀNH TỦ ĐIỆN', 'C-101': 'GE-UTE TRAINING CENTER', 'C-102': 'BM ĐIỆN CÔNG NGHIỆP', 'C-103': 'BM KỸ THUẬT ĐIỆN TỬ CÔNG NGHIỆP', 'C-104': 'BM TỰ ĐỘNG ĐIỀU KHIỂN'}
    hall.boards = {'C-102': 'bm-dcn', 'C-103': 'bm-dtcn', 'C-104': 'bm-tdh'}
    hall.makers = {'C-100': switchgear, 'C-101': training}
    hall.bright = {'C-101'}
    body, fine, kit, base = hall.body, hall.fine, m.kit, hall.base
    top = hall.h(5)
    south, north = (-47.2, -41.8, -277.7, CS1), (-47.2, -41.8, CN0, -337.8)
    step = (CS0 - CN1) / 4
    gates = []
    shaft = Side((C0, C1, LIFT, CS1), 'N')
    for i in range(5):
        if i == 0:
            hall.front_door, hall.through = True, {'C-100'}
            hall.row(0, (C1, C2, CN1, CS0), 'E', [(CN1, -326.4, 'C-105', 'lo', 'lop'), (-326.4, -318.2, 'C-104', 'out', 'van-phong'), (-318.2, -310.0, 'C-103', 'out', 'van-phong'), (-310.0, -301.8, 'C-102', 'out', 'van-phong'),
                                                   (-301.8, -290.4, 'C-101', 'lo', 'lab'), (-290.4, CS0, 'C-100', 'hi', 'lab')], building='Khu C')
            hall.front_door, hall.through = False, set()
        elif i == 1:
            lab_floor(hall)
        else:
            hall.row(i, (C1, C2, CN1, CS0), 'E', [(CN1 + k * step, CN1 + (k + 1) * step, f'C{i + 1}0{4 - k}', 'lo' if k % 2 else 'hi', 'lop') for k in range(4)], building='Khu C')
        floors = [(C0, C1, CN0, LIFT), (C2, C3, CN0, CS1), (C1, C2, CN0, CN1), (C1, C2, CS0, CS1)]
        entries = [(-41.9, -41.7, *south[2:]), (-41.9, -41.7, *north[2:])]
        hall.region(i, floors, holes=[south, north] if i else [], closed=[(C1, C2, CN1, CS0), (C0, C3, CN0 - 1, CN0), (C1, C3, CS1, CS1 + 1), (C0, C1, LIFT, CS1)], entries=entries, rails=i > 0)
        high = None if i < 4 else top - .02
        hall.tubes(i, [((C0 + C1) / 2, z) for z in range(-339, -277, 6)] + [((C2 + C3) / 2, z) for z in range(-339, -274, 6)], every=2, tint='f4f6ff', high=high)
        hall.tubes(i, [(-40.0, CS0 + 1.6), (-45.5, CS0 + 1.6), (-40.0, CN1 - 1.4), (-45.5, CN1 - 1.4)], along='x', every=2, tint='f4f6ff', high=high)
        if i < 4:
            hall.ustair(i, south, 'E', sides=('wall', 'rail', 'wall'), cap=i == 3, mat=decor.purple)
            hall.ustair(i, north, 'E', up='R', sides=('rail', 'wall', 'wall'), cap=i == 3, mat=decor.purple)
        gates.append((str(i + 1), 'Sảnh Khu C' if i == 0 else f'Khu C · Tầng {i + 1}', [lift.gate(fine, m, shaft, shaft.length / 2, hall.h(i))]))
    lift.shaft('Khu C', gates)
    # Trụ trắng ngoài hiên và lam xám giữa các trụ.
    zs = [CN1 + k * (CS0 - CN1) / 8 for k in range(9)]
    openings = {'E': [(-278.9, 2.6), (-306.0, 2.6), (-331.0, 2.2)], 'W': [(-278.9, 2.6), (-306.0, 2.6)]}
    for face, x in (('W', C0 + .10), ('E', C3 - .10)):
        for z in zs:
            if any(abs(z - c) < w / 2 + .3 for c, w in openings[face]):
                z += 1.9
            span(body, x - .17, x + .17, z - .17, z + .17, 0, top, m.trim)
            solid(x - .17, x + .17, z - .17, z + .17, 0, top)
        for i in range(5):
            for k, (a, b) in enumerate(zip(zs, zs[1:])):
                if (k + i) % 3 == 0:
                    hall.blades(i, C0 if face == 'W' else C3, a + .3, b - .3)
    # Hiên trệt: phía sân tường trắng nắp đá hồng chân ốp gạch đỏ; phía đường lan can thép trên bệ gạch.
    for face, x in (('W', C0), ('E', C3)):
        cursor, last = CN0 + .3, LIFT if face == 'W' else -276.6
        for lo, hi in sorted((c - w / 2, c + w / 2) for c, w in openings[face]) + [(last, last)]:
            if lo - cursor > .3:
                span(body, x - .09, x + .09, cursor, lo, 0, .55, m.tileskin)
                if face == 'E':
                    span(body, x - .08, x + .08, cursor, lo, .55, base + .98, m.trim)
                    span(body, x - .15, x + .15, cursor, lo, base + .98, base + 1.06, m.rosegranite)
                    n = max(1, round((lo - cursor) / 2.6))
                    for k in range(n):
                        a = cursor + (lo - cursor) * (k + .18) / n
                        b = cursor + (lo - cursor) * (k + .82) / n
                        span(fine, x - .086, x + .086, a, b, .60, .72, m.slot)
                else:
                    span(body, x - .085, x + .085, cursor, lo, .55, base + .02, m.tileskin)
                    hall.bars(base, x, cursor, x, lo, (.22, .42, .62, .82, 1.04))
                    for z in (cursor + .12, (cursor + lo) / 2, lo - .12):
                        span(body, x - .14, x + .14, z - .14, z + .14, 0, base + 1.12, m.trim)
                solid(x - .1, x + .1, cursor, lo, 0, base + 1.06)
            cursor = hi
        for z, w in openings[face]:
            stair_in(hall, face, z, w, m.rosegranite if face == 'E' else m.darkstep, face == 'W')
    ends(hall)
    hall_c(hall, south)
    hall.finish()
    roof_c(hall)
    with moved(group, *LAB):
        electric(group, decor, hall.h(1), 2.9)
    for key, code, label in (('he-thong-dien', 'C201', 'PTN HỆ THỐNG ĐIỆN'), ('may-dien', 'C202', 'PTN MÁY ĐIỆN'), ('dien-tu-2', 'C203', 'THỰC HÀNH ĐIỆN TỬ'), ('dien-tu', 'C204', 'PTN TỰ ĐỘNG HÓA CÔNG NGHIỆP')):
        x, y, z, yaw, pitch = views[key]
        classes.append([code, 'lab', 'Khu C', 1, x, y, z, yaw, pitch, 1, label])


def ends(hall):
    """Hai đầu hồi ốp gạch thẻ đỏ đai trắng, cửa sổ khung đen, buồng thang máy kính và dốc ra vườn miếu."""
    m, body, fine, kit, base, top = hall.m, hall.body, hall.fine, hall.kit, hall.base, hall.h(5)
    door = (C2 + .12, C3 - .12)  # lối ra phía nam qua tường đầu hồi
    for z0, z1 in ((CN0 - .26, CN0), (CS1, CS1 + .26)):
        x0 = C1 if z0 > -300 else C0
        if z0 > -300:
            span(body, x0, door[0], z0, z1, 0, top + .5, m.tileskin)
            span(body, door[0], door[1], z0, z1, base + 2.62, top + .5, m.tileskin)
            span(body, door[1], C3 + .1, z0, z1, 0, top + .5, m.tileskin)
            solid(x0, door[0], z0, z1)
            solid(door[1], C3 + .1, z0, z1)
            solid(*door, z0, z1, base + 2.62, 99)
        else:
            span(body, x0, C3, z0, z1, 0, top + .5, m.tileskin)
            solid(x0, C3, z0, z1)
        out = Side((x0, C3, z0, z1), 'S' if z0 > -300 else 'N')
        spot = (lambda x: x - x0) if out.face == 'S' else (lambda x: C3 - x)
        for i in range(5):
            y = hall.h(i)
            if i:
                out.box(body, 0, out.length, 0, .05, y - .16, y - .02, m.trim)
            for x, wide, low, tall in ((-48.3, .5, 1.05, 1.0), (-44.5, 1.7, 1.9, 1.15), (-39.4, 1.5, 1.0, 1.35)):
                u = spot(x)
                out.box(body, u - wide / 2, u + wide / 2, 0, .02, y + low, y + low + tall, kit.pane(.10))
                for q0, q1, r0, r1 in ((-wide / 2, wide / 2, low - .05, low), (-wide / 2, wide / 2, low + tall, low + tall + .05), (-wide / 2, -wide / 2 + .05, low, low + tall), (wide / 2 - .05, wide / 2, low, low + tall), (-.02, .02, low, low + tall)):
                    out.box(body, u + q0, u + q1, .0, .05, y + r0, y + r1, kit.frame)
    # Mặt đông cạnh thang: khối ốp gạch đỏ có cửa kính như ảnh IMG_3722, IMG_3737.
    span(body, C3 - .12, C3 + .1, -276.6, CS1, 0, top + .5, m.tileskin)
    solid(C3 - .12, C3 + .1, -276.6, CS1)
    for i in range(5):
        y = hall.h(i)
        span(fine, C3 + .10, C3 + .12, -275.9, -274.4, y + .9, y + 2.5, kit.pane(.12))
        for q in ((-275.95, -275.90, .85, 2.55), (-274.4, -274.35, .85, 2.55), (-275.95, -274.35, .85, .90), (-275.95, -274.35, 2.5, 2.55)):
            span(fine, C3 + .10, C3 + .14, q[0], q[1], y + q[2], y + q[3], kit.frame)
    # Buồng thang máy vách kính, khung thép đen, đai trắng từng tầng.
    for i in range(5):
        y = hall.h(i)
        span(body, C0 - .06, C1, LIFT, CS1, y - .30 if i else 0, y - .02, m.trim)
        for q in ((C0 - .04, C0, LIFT, CS1), (C0, C1, CS1 - .04, CS1), (C1 - .04, C1, LIFT, CS1)):
            span(body, *q, y, y + hall.rise - .30, m.clear)
        for x, z in ((C0, LIFT), (C0, CS1), (C1, CS1), (C0, (LIFT + CS1) / 2)):
            span(fine, x - .05, x + .05, z - .05, z + .05, y - .02, y + hall.rise - .28, kit.frame)
        for z0, z1, x0, x1 in ((LIFT, CS1, C0 - .03, C0 + .03), (CS1 - .03, CS1 + .03, C0, C1)):
            span(fine, x0, x1, z0, z1, y + 2.40, y + 2.46, kit.frame)
        # Vách ốp inox hai bên cửa thang và phần trên cửa.
        face = Side((C0, C1, LIFT, CS1), 'N')
        for a, b, low, high in ((0, .20, 0, 3.2), (1.55, 1.75, 0, 3.2), (.20, 1.55, 2.30, 3.2)):
            face.box(body, a, b, -.06, 0, y + low, y + high, m.clear if low else kit.steel)
    solid(C0, C1, LIFT, CS1)
    span(body, C0 - .06, C1, LIFT, CS1, top - .30, top + .5, m.trim)
    # Dốc nhỏ sọc vàng ở cuối hành lang ra lối vườn miếu (ảnh IMG_3724).
    run = 3.0
    x0, x1 = door
    quad = [(x0, CS1 + run, .02), (x1, CS1 + run, .02), (x1, CS1 + .2, base), (x0, CS1 + .2, base)]
    sheet(body, quad, m.gallery)
    for x in (x0, x1):
        verts = [(x, -(CS1 + .2), 0), (x, -(CS1 + run), 0), (x, -(CS1 + run), .02), (x, -(CS1 + .2), base)]
        body.add(verts, [(0, 1, 2, 3), (3, 2, 1, 0)], m.trim)
        for up in (.55, .95):
            fine.tube([(x, -(CS1 + .4), base + up), (x, -(CS1 + run), up)], .022, m.rod, 6)
        for t in (.08, .5, 1):
            z = CS1 + .2 + (run - .2) * t
            y = base * (1 - t)
            fine.tube([(x, -z, y), (x, -z, y + .95)], .022, m.rod, 6)
        solid(x - .05, x + .05, CS1 + .26, CS1 + run, 0, base + .8)
    for k in range(5):
        z = CS1 + .7 + k * .45
        y = base * (1 - (z - CS1 - .2) / (run - .2)) + .012
        fall = base / (run - .2) * .12
        sheet(fine, [(x0 + .1, z + .12, y - fall), (x1 - .1, z + .12, y - fall), (x1 - .1, z, y), (x0 + .1, z, y)], m.yellow)
    level(x0, x1, CS1 + .2, CS1 + run, 0, base)
    level(x0, x1, CS1 - .1, CS1 + .3, base)
    x = (x0 + x1) / 2
    passes.append([[x, base, CS1 - .9], [x, base, CS1 + .2], [x, 0, CS1 + run], [x, 0, CS1 + run + .8]])


def hall_c(hall, stair):
    """Sảnh trệt cạnh C-100: đồng hồ, ghế inox đục lỗ, chân tường thang xanh nhạt, chữ inox GE-UTE."""
    m, fine, h, kit = hall.m, hall.fine, hall.base, hall.kit
    wall = Side((C1, C2, CN1, CS0), 'S')
    for u in (3.4, 5.4):
        x, z = wall.at(u, .42)
        props.setdefault('ghe-inox', []).append([round(x, 2), round(z, 2), math.pi, 1, h])
        solid(x - .85, x + .85, z - .30, z + .28, h, h + .8)
    x, z = wall.at(7.6, 0)
    fine.tube([(x, -z, h + 2.45), (x, -z - .05, h + 2.45)], .20, m.black, 24)
    fine.tube([(x, -z - .05, h + 2.45), (x, -z - .055, h + 2.45)], .175, m.white, 24)
    for a, r in ((1.1, .10), (2.7, .14)):
        fine.tube([(x, -z - .06, h + 2.45), (x + r * math.cos(a), -z - .06, h + 2.45 + r * math.sin(a))], .006, m.black, 4)
    signs.board(fine, wall, 1.4, .04, h + 1.7, 'to-3', height=.9, frame=m.chrome)
    signs.board(fine, wall, 9.4, .04, h + 1.7, 'to-4', height=.9, frame=m.chrome)
    east = Side((C1, C2, CN1, CS0), 'E')
    lettering(hall.group, 'GE-UTE', east, CS0 + 295.6, .05, h + 1.82, 1.5, .30, kit.steel, kit.bold)
    lettering(hall.group, 'Training Center', east, CS0 + 295.6, .05, h + 1.42, 2.1, .26, kit.steel, kit.bold)
    # Mảng sơn xanh nhạt chạy theo vế thang sát tường nam.
    x0, x1, z0, z1 = stair
    width = z1 - z0
    land = max(1.25, min((width - .16) / 2, 1.7))
    run = (x1 - x0) - land
    for i in range(4):
        a, b = hall.h(i), (hall.h(i) + hall.h(i + 1)) / 2
        for p, q in (((x1, a), (x0 + land, b)), ((x0 + land, b), (x0, b))):
            verts = [(p[0], -(z1 - .012), p[1]), (q[0], -(z1 - .012), q[1]), (q[0], -(z1 - .012), q[1] + 1.25), (p[0], -(z1 - .012), p[1] + 1.25)]
            fine.add(verts, [(0, 1, 2, 3), (3, 2, 1, 0)], m.bluewall)
    x, z = C1 + .5, CS0 + 1.1
    props.setdefault('may-ban-nuoc', []).append([x, z, round(math.pi / 2, 3), 1, h])
    solid(x - .42, x + .42, z - .5, z + .5, h, h + 1.9)


def roof_c(hall):
    """Mái Khu C theo ảnh vệ tinh: nửa bắc tôn trắng, nửa nam tôn đỏ sẫm, nóc buồng thang có tấm pin mặt trời."""
    m, top = hall.m, hall.h(5)
    mesh = Mesh('Khu C · mái', hall.group)
    red = pattern('Tôn đỏ sẫm mái Khu C', (.33, .125, .115), 2.4, .5, stripes=('v', 9), cloud=.05)
    white = pattern('Tôn trắng mái Khu C', (.80, .815, .82), 2.4, .5, stripes=('v', 9), cloud=.04)
    solar = pattern('Tấm pin mặt trời Khu C', (.07, .12, .22), 1.0, .25, cols=4, rows=6, seam=(.45, .48, .52), width=.012, vary=.02)
    a0, a1, b0, b1 = C0 - .8, C3 + .8, CN0 - .5, CS1 + .5
    span(mesh, a0, a1, b0, b1, top - .06, top + .1, m.trim)
    for q in ((a0, a1, b0, b0 + .2), (a0, a1, b1 - .2, b1), (a0, a0 + .2, b0, b1), (a1 - .2, a1, b0, b1)):
        span(mesh, *q, top, top + .6, m.trim)
    mid, split = (a0 + a1) / 2, -320.0
    for z0, z1, mat in ((b0 + 6, split, white), (split, b1 - 7, red)):
        sheet(mesh, [(a0 + .3, z0, top + .5), (a0 + .3, z1, top + .5), (mid, z1, top + 1.9), (mid, z0, top + 1.9)], mat)
        sheet(mesh, [(a1 - .3, z1, top + .5), (a1 - .3, z0, top + .5), (mid, z0, top + 1.9), (mid, z1, top + 1.9)], mat)
    for z in (b0 + 6, b1 - 7):
        tri = [(a0 + .3, z, top + .1), (a1 - .3, z, top + .1), (a1 - .3, z, top + .5), (mid, z, top + 1.9), (a0 + .3, z, top + .5)]
        sheet(mesh, tri if z > -300 else tri[::-1], m.trim)
    for k in range(5):
        x = -48.2 + k * 1.75
        sheet(mesh, [(x, CS1 - .8, top + .75), (x + 1.6, CS1 - .8, top + .75), (x + 1.6, CS1 - 4.6, top + 1.35), (x, CS1 - 4.6, top + 1.35)], solar)
    for x in (-46.5, -44.0, -41.5):
        mesh.tube([(x, -(CN0 + 1.0), top + .85), (x, -(CN0 + 3.0), top + .85)], .48, m.kit.steel, 12)
    mesh.finish()


# ---------- Sân vườn quanh hai tòa ----------

def grounds(group, m, kit):
    walks, beds = Mesh('Sân lát và lối đi Khu B, C', group), Mesh('Bồn cây, bảng và rào sân Khu B, C', group)
    def pave(x0, x1, z0, z1, mat, h=.05):
        span(walks, x0, x1, z0, z1, -.05, h, mat)
        paved.append([x0, x1, z0, z1])
    # Lối gạch vân nổi: trước mặt nam Khu B, dọc hiên Khu C, nối hai tòa.
    pave(-31.0, -24.9, -273.3, -271.3, m.relief)
    pave(-24.9, 30.6, -273.3, -271.3, m.relief)
    pave(-34.4, -31.0, -341.5, -271.3, m.relief)
    pave(-31.0, -25.3, -313.1, -310.9, m.relief)
    pave(-55.0, C0 - 1.6, -280.4, -277.4, kit.concrete)
    pave(-55.0, C0 - 1.6, -307.5, -304.5, kit.concrete)
    pave(-38.0, -34.4, -273.3, -271.3, m.relief)
    pave(31.7, 36.0, -313.2, -310.8, kit.concrete)
    # Bãi xe phía bắc giữa hai tòa và trong sân bắc chữ H.
    for x0, x1, z0, z1 in ((-35.0, -25.6, -350.4, -342.0), (-7.4, 13.8, -350.4, -322.4)):
        pave(x0, x1, z0, z1, kit.concrete, .03)
    pave(2.0, 4.4, -322.4, -320.9, kit.concrete, .03)
    for z in [-346.4 + k * 2.75 for k in range(9)]:
        for x0, x1 in ((-7.2, -2.2), (8.6, 13.6)):
            span(beds, x0, x1, z - .05, z + .05, .03, .036, kit.yellow)
    for k in range(4):
        span(beds, -34.6 + k * 2.9, -34.5 + k * 2.9, -347.4, -342.2, .03, .036, kit.yellow)
    def car(k, x, z, yaw):
        place(f'xe{k}', x, z, yaw, 1)
        w, d = (2.25, 1.0) if abs(math.cos(yaw)) > .5 else (1.0, 2.25)
        solid(x - w, x + w, z - d, z + d, 0, 1.5)
    for k, x, z, yaw in ((1, -4.8, -345.0, 0), (3, -4.8, -339.5, math.pi), (0, -4.8, -334.0, 0), (6, 11.1, -342.3, math.pi), (2, 11.1, -331.2, math.pi), (4, -33.0, -345.0, math.pi / 2), (1, -30.1, -345.0, -math.pi / 2)):
        car(k, x, z, yaw)
    for k in range(9):
        place(f'xm{k % 3}', -4.6 + k * .72, -323.8, math.pi / 2 + .08 * (k % 3 - 1), 1)
    solid(-5.2, 1.5, -324.7, -322.9, 0, 1.1)
    # Sân trong phía nam: lối bê tông dọc hành lang, ghế đá, bồn cây hình lưỡi liềm.
    pave(-8.7, -6.3, -304.6, -273.3, kit.concrete, .045)
    pave(-6.3, 4.6, -303.0, -300.9, kit.concrete, .045)
    pave(-6.3, 15.0, -276.4, -274.6, kit.concrete, .045)
    for z in (-280.6, -284.2, -287.8, -291.4, -295.0):
        place('ghe', -5.6, z, math.pi / 2, 1)
        solid(-5.9, -5.3, z - .75, z + .75, 0, .95)
    cx, cz, n = 6.4, -288.6, 22
    ring = [(-2.5 + 3.9 * k / n) for k in range(n + 1)]
    spot = lambda r, a: (cx + r * math.cos(a), cz + r * math.sin(a))
    for a, b in zip(ring, ring[1:]):
        for r0, r1, h0, h1, mat in ((4.2, 4.36, 0, .48, m.trim), (5.24, 5.4, 0, .48, m.trim), (4.36, 5.24, 0, .40, kit.litter), (4.14, 4.40, .48, .54, m.rosy), (5.20, 5.46, .48, .54, m.rosy)):
            p = [spot(r0, a), spot(r1, a), spot(r1, b), spot(r0, b)]
            verts = [(x, -z, h) for h in (h0, h1) for x, z in p]
            quads = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
            beds.add(verts, quads + [q[::-1] for q in quads], mat)
        x, z = spot(4.8, (a + b) / 2)
        solid(x - .52, x + .52, z - .52, z + .52, 0, .54)
        if int(a * 10) % 2:
            props.setdefault('bui', []).append([round(x, 2), round(z, 2), round(a * 3, 3), .55, .38])
    for x, z, s in ((-2.6, -297.6, .95), (3.4, -280.4, .85), (11.2, -297.4, .9), (-19.6, -269.6, .92)):  # sứ cổ thụ (video 4185, đoạn 001)
        place('su', x, z, x * 1.3, s, .22)
    for x, z in ((6.4, -288.6), (8.0, -290.3), (12.1, -283.4)):
        place('cau', x, z, x, .85, .2)
    place('bang', 1.2, -290.8, .7, .72, .26)
    for z in range(-344, -322, 4):
        place('chuoi-canh', -8.45, z, z, .8)
        place('chuoi-canh', 14.75, z + 1.5, z, .8)
    # Hàng cây cao giữa Khu C và Khu B, ô gốc cây trong lối lát dọc hiên C (video khu C).
    for k, z in enumerate(range(-338, -276, 8)):
        if not -314.5 < z < -309.5:
            place('dau', -32.7, z, z * .7, .74, .24)
            span(walks, -33.4, -32.0, z - .7, z + .7, .04, .056, kit.litter)
    for k, (x, z) in enumerate(((-28.4, -334.5), (-28.0, -327.0), (-28.6, -319.5), (-28.0, -304.5), (-28.6, -297.0), (-28.0, -289.5), (-28.5, -282.0))):
        place('dau', x, z, k * 1.1, .82 + .1 * (k % 3), .26)
        if k % 2:
            place('ghe-trang', x + .6, z + 3.4, math.pi / 2, 1, .4)
    for z in (-335.0, -322.0, -313.0, -298.0, -289.0):  # dọc vỉa hè đường phía tây
        place('dau', -53.4, z, z, .72, .24)
    for x, z in ((33.6, -340), (34.2, -329), (33.4, -320), (34.4, -302), (33.6, -293), (34.0, -283)):
        place('dau', x, z, x + z, .85, .25)
    # Bảng trắng hai chân trước mặt nam (đoạn 003–005) và nắp hố ga.
    for x in (-18.6, -17.2):
        beds.tube([(x, 274.0, 0), (x, 274.0, 2.45)], .025, kit.steel, 6)
    span(beds, -18.7, -17.1, -274.03, -273.97, .55, 2.45, m.white)
    solid(-18.7, -17.1, -274.1, -273.9, 0, 2.45)
    span(beds, -20.6, -19.8, -274.3, -273.6, 0, .10, m.brick)
    # Tủ điện ngoài trời cạnh đầu hồi Khu C.
    span(beds, -40.6, -39.6, -272.6, -271.9, 0, .55, kit.concrete)
    span(beds, -40.5, -39.7, -272.55, -271.95, .55, 2.05, m.pale)
    span(beds, -40.55, -39.65, -272.6, -271.9, 2.05, 2.12, m.grey)
    solid(-40.6, -39.6, -272.6, -271.9, 0, 2.1)
    # Dãy nhà container xanh bên kia đường phía bắc (đoạn 053–055).
    for k, (x0, x1, h0, mat) in enumerate(((-34, -28, 0, m.navybox), (-27.8, -21.8, 0, m.limebox), (-34, -28, 2.7, m.navybox), (-27.8, -21.8, 2.7, m.limebox), (-21.6, -15.6, 0, m.limebox))):
        span(beds, x0, x1, -365.2, -362.4, h0 + .1, h0 + 2.7, mat)
        for j in range(3):
            x = x0 + 1.0 + j * 2.0
            span(beds, x - .45, x + .45, -362.4, -362.37, h0 + 1.0, h0 + 1.9, kit.pane(.3))
        for x in (x0, x1):
            span(beds, x - .06, x + .06, -365.24, -362.36, h0 + .05, h0 + 2.74, m.iron)
    solid(-34, -15.6, -365.2, -362.4)
    for k in range(12):
        span(beds, -21.4 + k * .3, -21.1 + k * .3, -362.3, -361.4, 2.7 - k * .22, 2.76 - k * .22, m.iron)
    solid(-21.5, -17.6, -362.4, -361.3, 0, 2.7)
    walks.finish(noShadow=True)
    beds.finish()
    lamps.extend([[-7.4, 3.0, -288.0, 16, 11, 'ffdca6'], [6.0, 3.2, -297.5, 14, 11, 'ffdca6'], [-32.7, 3.2, -295.0, 16, 12, 'ffdca6'], [-32.7, 3.2, -322.0, 16, 12, 'ffdca6'], [3.0, 3.4, -336.0, 18, 14, 'ffdca6'], [-20.0, 3.2, -270.4, 14, 10, 'ffdca6']])
    for x, z, yaw in ((-6.0, -299.4, 0), (13.6, -277.6, math.pi), (-30.6, -300.6, math.pi), (-30.6, -326.4, math.pi), (-26.2, -273.9, 0)):
        place('den5', x, z, yaw, .9, .12)


def build(group, kit):
    decor = Decor(kit)
    decor.rosy = tiled('Nắp đá hồng bồn cây Khu B', (.70, .62, .55), 'granite', 1.3, .55)
    decor.signred = surface('Chữ đỏ Khu B', (.55, .018, .014), .45)
    decor.navybox = pattern('Vách container xanh dương', (.10, .25, .47), 1.6, .5, stripes=('u', 7), cloud=.05)
    decor.limebox = pattern('Vách container xanh lá', (.35, .60, .16), 1.6, .5, stripes=('u', 7), cloud=.05)
    khu_b(group, decor)
    m = palette_shared(decor)
    khu_c(group, m)
    grounds(group, m, kit)
    return group


def palette_shared(decor):
    m = finishes(decor)
    m.purple = surface('Bậc thang nâu tím Khu C', (.17, .115, .11), .45)
    m.redrail = surface('Tay vịn thang nâu đỏ Khu C', (.20, .045, .035), .45)
    m.relief = tiled('Gạch xi măng vân nổi lối đi', (.62, .60, .56), 'paving', 1.6)
    return m
