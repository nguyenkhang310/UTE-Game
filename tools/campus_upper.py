"""Các lầu trên của Khu B (hình chữ H, ba tầng) và Khu C (hai tầng): phòng học thật sau hành lang có sẵn.

Khung sàn, lan can và mái lấy từ bản đồ Khu B. Phần tường kính đặc phía sau hành lang được khoét bằng
`carve`/`carveWalk` của khu-b trong layout.json; ở đây dựng lại tường, cửa, phòng, thang và mặt đi bộ.
Số phòng dựa vào hai biển còn đọc được trong video (B109 đầu nam, B106A đầu bắc), các số khác nối tiếp theo.
"""
import copy

from campus_halls import Hall, finishes
from campus_kit import classes, colliders, lamps, level, solid, span, views
from campus_mesh import tiled
from campus_rooms import limewash

G, R = .735, 3.08
W0, W1, I0, I1, D0, D1, D2 = -15.58, -13.2, -3.0, -.62, 10.87, 13.25, 23.72  # hành lang tây, dãy B, hành lang trong, hành lang đông, dãy đông
C0, C1, C2, C3 = -36.9, -35.4, -24.0, -22.53
S, N = -274.7, -329.7
P0, P1 = -302.7, -300.35  # lối gạch xuyên thanh ngang chữ H
B0, B1 = -307.95, -296.15  # thanh ngang
DEEP = 2.38


class Upper(Hall):
    """Hành lang đã có sẵn: chỉ khai báo mặt đi bộ và vật cản, thêm lan can ở mép mới."""
    rails = ('lan-can-thep', 'lan-can-thep-ngan')

    def edge(self, i, xa, za, xb, zb, *, rail=True):
        self.fascia(i, xa, za, xb, zb, up=.06, down=.30)
        self.rail(self.h(i), xa, za, xb, zb)


def palette(m):
    m = copy.copy(finishes(m))
    m.trim = tiled('Sơn kem lầu Khu B', (.86, .838, .763), 'paint', 3.2)
    m.brick = tiled('Gạch đất nung lầu Khu B', (.56, .30, .185), 'brick', 1.77, size=512)
    m.wall = limewash('Vôi ngà lầu Khu B', (.87, .865, .82))
    m.backwall = tiled('Tường kem mặt sau dãy đông Khu B', (.80, .78, .71), 'paint', 3.2)
    return m


def fence(x0, x1, z0, z1, h):
    solid(min(x0, x1) - .07, max(x0, x1) + .07, min(z0, z1) - .07, max(z0, z1) + .07, h - .3, h + 1.02)


def split(lo, hi, codes, kind='lop'):
    """Chia đều dải [lo, hi] từ nam (z lớn) ra bắc theo thứ tự mã; hai phòng kề nhau quay lưng vào nhau."""
    step, rooms = (hi - lo) / len(codes), []
    for k, code in enumerate(codes):
        rooms.append((round(hi - step * (k + 1), 3), round(hi - step * k, 3), code, 'lo' if k % 2 else 'hi', kind))
    return rooms[::-1]


def khu_b(group, m):
    hall = Upper(group, m, 'b', 'Khu B', base=G, rise=R, walls=m.brick, lit=.40, seed=7)
    body, fine, kit = hall.body, hall.fine, m.kit
    for i in (1, 2):
        h, n = hall.h(i), i + 1
        name = lambda k: f'B{n}{k:02d}'
        hall.titles = {name(1): 'BM CÔNG NGHỆ HÓA HỌC', name(2): 'BM CÔNG NGHỆ THỰC PHẨM'}
        # Dãy B: cửa ra hành lang tây như tầng trệt, chừa lối gạch xuyên qua.
        hall.back = None
        hall.row(i, (W1, I0, P1, S), 'W', split(P1, S, [name(9), name(8), name(7)]), building='Khu B')
        hall.row(i, (W1, I0, N, P0), 'W', split(N, P0, [name(6), name(5), name(4)]), building='Khu B')
        hall.back = m.backwall
        hall.row(i, (D1, D2, N + .12, S - .12), 'W', split(N + .12, S - .12, [name(k) for k in range(10, 15)]), building='Khu B')
        hall.back = None
        # Thanh ngang chữ H: một lớp nhỏ phía bắc cạnh thang, hai văn phòng bộ môn phía nam.
        hall.row(i, (3.3, D0, B0, P0), 'S', [(3.3, D0, name(3), 'hi', 'lop')], building='Khu B')
        middle = (I1 + D0) / 2
        hall.row(i, (I1, D0, P1, B1), 'N', [(I1, middle, name(1), 'out', 'van-phong'), (middle, D0, name(2), 'out', 'van-phong')], building='Khu B')
        hall.plate(i, W1, I0, P0, P1, thick=.28)
        hall.plate(i, I1, D0, P0, P1, thick=.28)
        hall.plate(i, I1, 3.3, B0, -307.2, thick=.28, soffit=False)
        for x0, x1, z0, z1 in ((I1, -.42, B0, P0), (3.1, 3.3, B0, P0), (I1, 3.3, B0, B0 + .22)):  # tường buồng thang
            span(body, x0, x1, z0, z1, h - .3, h + R - .28, m.brick)
            solid(x0, x1, z0, z1, h - .3, h + R - .3)
        # Mặt đi bộ trên các hành lang có sẵn.
        for q in ((W0, W1, N - DEEP, S + DEEP), (I0, I1, N - DEEP, S + DEEP), (D0, D1, N, S), (W1, I0, S, S + DEEP), (W1, I0, N - DEEP, N), (I1, D0, B1, B1 + DEEP), (I1, D0, B0 - DEEP, B0)):
            level(*q, h)
        # Vật cản dọc mép lan can, chừa các chỗ nối.
        fence(W0, W0, N - DEEP, S + DEEP, h)
        fence(W0, I1, S + DEEP, S + DEEP, h)
        fence(W0, I1, N - DEEP, N - DEEP, h)
        fence(I1, D0, B1 + DEEP, B1 + DEEP, h)
        fence(I1, D0, B0 - DEEP, B0 - DEEP, h)
        for x in (I1, D0):
            fence(x, x, B1 + DEEP, -276.6 if i == 1 else S, h)
            fence(x, x, N, B0 - DEEP, h)
        fence(I1, I1, S, S + DEEP, h)
        fence(I1, I1, N - DEEP, N, h)
        hall.edge(i, D0, N, D1, N)
        if i == 2:
            hall.edge(i, D0, S, D1, S)
            hall.edge(i, W0, S, W0, S + DEEP)
        for x, z0, z1 in ((W0, S, S + DEEP), (W0, N - DEEP, N), (I1, S, S + DEEP), (I1, N - DEEP, N)):
            hall.rail(h, x, z0, x, z1, block=False)
        hall.tubes(i, [((W0 + W1) / 2, z) for z in range(-326, -276, 7)] + [((I0 + I1) / 2, z) for z in range(-326, -276, 9)] + [((D0 + D1) / 2, z) for z in range(-326, -276, 7)], every=2, high=h + R - .40)
        hall.tubes(i, [(x, (P0 + P1) / 2) for x in (-8, 1.2, 5.4, 9.4)], along='x', high=h + R - .32)
    # Thang trong thanh ngang nối cả ba tầng.
    well = (-.40, 3.08, B0 + .25, P0)
    for i in range(2):
        hall.ustair(i, well, 'S', sides=('wall', 'wall', 'wall'), cap=i == 1)
    for x0, x1, z0, z1 in ((I1, -.42, B0, P0), (3.1, 3.3, B0, P0)):
        span(body, x0, x1, z0, z1, 0, G + R - .28, m.brick)
        solid(x0, x1, z0, z1, 0, G + R - .3)
    # Cầu nối tầng 2 và thang ngoài bên phải cầu.
    high = hall.h(1)
    level(I1 - .1, D0 + .1, -276.57, -274.71, high)
    fence(I1, D0, -276.5, -276.5, high)
    fence(I1, D0, -274.78, -274.78, high)
    outside = (10.92, 13.22, -270.3, S)
    outside = (outside[0], outside[1], S, outside[2])
    hall.ustair(0, outside, 'N', sides=('rail', 'rail', 'rail'), cap=False)
    solid(10.56, 10.84, -274.96, -274.68)
    span(body, 10.7, 13.4, S + .1, -270.1, high + 2.72, high + 2.86, kit.zinc)
    for x in (10.86, 13.28):
        for z in (-272.4, -270.24):
            span(body, x - .06, x + .06, z - .06, z + .06, 0, high + 2.72, m.trim)
    lamps.append([12.0, high + 1.9, -272.4, 13, 9, 'fff0d6'])
    hall.finish()


def khu_c(group, m):
    hall = Upper(group, m, 'c', 'Khu C', base=G, rise=R, walls=m.brick, lit=.40, seed=9)
    h = hall.h(1)
    hall.row(1, (C1, C2, N + .12, S - .12), 'E', split(N + .12, S - .12, ['C201', 'C202', 'C203', 'C204']), building='Khu C')
    end = N - 1.25
    for q in ((C2, C3, N, S), (C0, C1, N, S)):
        level(*q, h)
    fence(C3, C3, N, S, h)
    fence(C2, C3, S, S, h)
    hall.rail(h, C2, S, C3, S, block=False)
    hall.tubes(1, [((C2 + C3) / 2, z) for z in range(-326, -276, 7)], every=2, high=h + R - .42)
    # Thang ngoài ở đầu bắc, chiếu nối từ hành lang ra.
    x0, x1 = -24.75, C3
    for i in (0, 1):
        hall.plate(i, x0, x1, end, N, soffit=False)
    hall.ustair(0, (x0, x1, end - 4.4, end), 'S', up='R', sides=('rail', 'rail', 'rail'), cap=True)
    for y in (hall.base, h):
        for q in ((x0, x0, end, N), (x1, x1, end, N)):
            hall.rail(y, q[0], q[2], q[1], q[3])
    lamps.append([-23.6, h + 2.0, end - .5, 13, 9, 'fff0d6'])
    hall.finish()


# Phòng tầng trệt và xưởng dựng trong campus_rooms.py: gắn mã để xuất hiện trong danh mục phòng.
KNOWN = [
    ('lop-d-0', 'B114', 'lop', 'Khu B', ''), ('lop-d-1', 'B113', 'lop', 'Khu B', ''), ('lop-d-2', 'B112', 'lop', 'Khu B', ''), ('lop-d-3', 'B111', 'lop', 'Khu B', ''), ('lop-d-4', 'B110', 'lop', 'Khu B', ''),
    ('lop-b', 'B106A', 'lop', 'Khu B', ''), ('kho-hoa', 'B107', 'lab', 'Khu B', 'KHO HÓA CHẤT'), ('lab-hoa', 'B108', 'lab', 'Khu B', 'PTN HÓA HỌC'),
    ('dien-tu', 'C104', 'lab', 'Khu C', 'PTN TỰ ĐỘNG HÓA CÔNG NGHIỆP'), ('dien-tu-2', 'C103', 'lab', 'Khu C', 'THỰC HÀNH ĐIỆN TỬ'), ('may-dien', 'C102', 'lab', 'Khu C', 'PTN MÁY ĐIỆN'), ('he-thong-dien', 'C101', 'lab', 'Khu C', 'PTN HỆ THỐNG ĐIỆN'),
    ('xuong-diesel', 'Xưởng Diesel', 'xuong', 'Xưởng thực tập', ''), ('xuong-xang', 'Xưởng động cơ xăng', 'xuong', 'Xưởng thực tập', ''), ('trong-xuong', 'Xưởng khung gầm', 'xuong', 'Xưởng thực tập', ''),
    ('xuong-lanh', 'Xưởng nhiệt lạnh', 'xuong', 'Xưởng thực tập', ''), ('xuong-dong-son', 'Xưởng đồng sơn', 'xuong', 'Xưởng thực tập', ''),
    ('xuong-co-khi', 'Xưởng cơ khí', 'xuong', 'Khu E', ''), ('co-khi-may', 'Khuôn mẫu', 'xuong', 'Khu E', 'PHÒNG CÔNG NGHỆ KHUÔN MẪU'), ('khi-nen', 'Khí nén', 'lab', 'Khu E', 'PHÒNG KHÍ NÉN'),
    ('day-chuyen', 'Chiết rót', 'lab', 'Khu E', 'DÂY CHUYỀN CHIẾT RÓT'), ('xuong-in', 'Xưởng in', 'xuong', 'Khu E', ''), ('co-khi-may-2', 'Xe tự hành', 'lab', 'Khu E', 'PHÒNG XE TỰ HÀNH'), ('co-khi-may-3', 'Cơ điện tử', 'lab', 'Khu E', 'PHÒNG CƠ ĐIỆN TỬ'),
]


def known():
    for key, code, kind, building, label in KNOWN:
        x, y, z, yaw, pitch = views[key]
        floor = 0 if y < 3.5 else round((y - 1.69) / 3.6)
        classes.append([code, kind, building, floor, x, y, z, yaw, pitch, 1, label])
        if key.startswith('lop-d-') or key in ('lop-b', 'kho-hoa'):
            del views[key]


def lower():
    """Vách phòng tầng trệt Khu B, C và khối trắng Khu E khai cao tới nóc; nay bên trên đã có lầu thật nên cắt ở dưới sàn tầng 2."""
    for box in colliders:
        x, z = (box[0] + box[1]) / 2, (box[2] + box[3]) / 2
        if box[4] < 3 and box[5] > 3.45 and (-15.9 < x < 24.2 and -332.4 < z < -272 or -37.2 < x < -22.3 and -330.4 < z < -274.3 or -194.1 < x < -159.9 and 20.9 < z < 36.1):
            box[5] = 3.2 if x < -100 else 3.45


def sills():
    """Lấp khe hở sàn vài phân giữa hành lang và phòng tầng trệt, chặn hai mảng tường phòng hóa còn đi xuyên được."""
    for x0, x1 in ((-13.3, -12.95), (-3.3, -2.9), (13.15, 13.62), (-24.4, -23.95)):
        level(x0, x1, N, S, G)
    for z in (N, S):
        level(-13.3, -2.9, z - .45, z + .45, G)
    solid(-7.15, -3.0, -294.77, -294.62, 0, 3.45)
    solid(-13.2, -9.05, -284.75, -284.61, 0, 3.45)


def build(group, m):
    m = palette(m)
    lower()
    sills()
    khu_b(group, m)
    khu_c(group, m)
    known()
