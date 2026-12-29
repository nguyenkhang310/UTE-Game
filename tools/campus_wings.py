"""Tòa Trung tâm và hai bên: phòng A1 trong tháp, bốn dãy A2, A3, A4, A5 và hai sân trong.

Bố cục theo ảnh vệ tinh (mỗi bên hai dãy song song, giữa là sân trong lợp vòm kính). Mặt ngoài theo ảnh
01/12/2026 114936–115026 và 03/12/2026 110412–110423; sân trong, hành lang, thang, nhà vệ sinh theo thư mục
ảnh "Tòa trung tâm" 26/11 và 30/11/2026. Số phòng A1, A4, A5 theo bảng "Sơ đồ bố trí khu A1, A4, A5" treo
ở sảnh; A2 và A3 chưa có sơ đồ nên đánh số cùng kiểu.
"""
import copy
import math
import random

import numpy as np

from campus_halls import Hall, finishes
from campus_lifts import gate, shaft
import campus_signs as signs
from campus_kit import Side, badge, emissive, lamps, lettering, level, props, sheet, solid, span
from campus_mesh import Mesh, noise, packed_image, surface, tiled
from campus_rooms import limewash, pattern

BASE, RISE, FLOORS = 1.63, 3.85, 4
EDGE, END = 12.05, 53.0  # sát tháp và đầu hồi, tính theo |x|
LIFT, STAIR = 49.4, 15.4
STEP0, STEP1 = 31.4, 36.6  # tam cấp mặt trước
CORNER = 48.94  # chiếu trên của thang đá góc sau
S0, S1, S2, S3 = -45.6, -48.2, -58.1, -60.5  # dãy trước: hiên nam, phòng, hiên trong
N0, N1, N2, N3 = -72.0, -74.4, -84.2, -86.0  # dãy sau: hiên trong, phòng, ban công bắc
TOP = BASE + FLOORS * RISE
A1 = (-66.35, -63.65)  # hành lang ngang tháp, nối hai sân trong ở cả ba tầng A1
GLASS = (-61.10, -58.15)  # khoảng thông từ sảnh thang máy ra hành lang trong
HALL = -68.6  # mặt trước dãy phòng A1 tầng 2; từ đây ra tới GLASS là sảnh chờ thông hai sân trong
BELOW = 1.34  # đáy sàn trệt phía trên hầm Beehive
CORE, CLEAR = 5.4, 2.95  # nửa bề ngang lõi thang máy và chiều cao thông thủy của vách kính
# Tên phòng ghi từ đầu hồi vào phía tháp. WC là nhà vệ sinh, không có trên sơ đồ.
PLAN = {
    'A2': [['WC', 'A2-201', 'A2-202', 'A2-203'], ['A2-301', 'A2-302', 'A2-303', 'A2-304'], ['A2-401', 'A2-402', 'A2-403', 'A2-404'], ['WC', 'A2-501', 'A2-502', 'A2-503']],
    'A3': [['WC', 'A3-201', 'A3-202', 'A3-203', 'A3-204'], ['A3-301', 'A3-302', 'A3-303', 'A3-304'], ['A3-401', 'A3-402', 'A3-403', 'A3-404'], ['A3-501', 'A3-502', 'A3-503', 'A3-504']],
    'A4': [['WC', 'A4-201', 'A4-202', 'A4-203'], ['A4-301', 'A4-302', 'A4-303', 'A4-304'], ['A4-401', 'A4-402', 'A4-403', 'A4-404'], ['WC', 'A4-501', 'A4-502', 'A4-503']],
    'A5': [['WC', 'A5-201', 'A5-202', 'A5-203', 'A5-204'], ['A5-301A', 'A5-301B', 'A5-302A', 'A5-302B', 'A5-303', 'A5-304A', 'A5-304B'],
           ['A5-401A', 'A5-401B', 'A5-402A', 'A5-402B', 'A5-403A', 'A5-403B', 'A5-404A', 'A5-404B'], ['A5-501', 'A5-502', 'A5-503', 'A5-504']],
}
OFFICES = [
    [('A1-201', 'PHÒNG ĐÀO TẠO'), ('A1-202', 'PHÒNG ĐÀO TẠO'), ('A1-203', 'PHÒNG TUYỂN SINH VÀ CÔNG TÁC SINH VIÊN'), ('A1-204', 'PHÒNG TUYỂN SINH VÀ CÔNG TÁC SINH VIÊN')],
    [('A1-301', 'KHOA KINH TẾ'), ('A1-302', 'KHOA KINH TẾ'), ('A1-303', 'KHOA CÔNG NGHỆ THÔNG TIN'), ('A1-304', 'KHOA CÔNG NGHỆ THÔNG TIN'), ('A1-305', 'KHOA CÔNG NGHỆ THÔNG TIN'),
     ('A1-306', 'KHOA KINH TẾ'), ('A1-307', 'KHOA KINH TẾ')],
    [('A1-401', 'ĐÀO TẠO SAU ĐẠI HỌC'), ('A1-402', 'PHÒNG QUAN HỆ DOANH NGHIỆP'), ('A1-403', 'KHOA KHOA HỌC ỨNG DỤNG'), ('A1-404', 'KHOA KHOA HỌC ỨNG DỤNG'), ('A1-405', 'KHOA KHOA HỌC ỨNG DỤNG'),
     ('A1-406', 'PHÒNG HỢP TÁC VÀ PHÁT TRIỂN ĐÀO TẠO'), ('A1-407', 'PHÒNG HỢP TÁC VÀ PHÁT TRIỂN ĐÀO TẠO')],
]

# Biển có phù hiệu của từng khoa, lấy trong assets/bien-khoa.png.
FACULTY = {'KHOA KINH TẾ': 'vp-kinh-te', 'KHOA CÔNG NGHỆ THÔNG TIN': 'vp-cntt', 'KHOA KHOA HỌC ỨNG DỤNG': 'vp-khud'}


def hexes(name, base, seam, across, rough):
    """Gạch lục giác lớn ở giữa sân trong, lặp liền mép."""
    cols, rows, size = 7, 8, 512
    y, x = (np.mgrid[:size, :size] / size).astype(np.float32)
    x, y = x * cols, y * rows * 1.5 / math.sqrt(3)
    near, second, tone = np.full((size, size), 9, np.float32), np.full((size, size), 9, np.float32), np.zeros((size, size), np.float32)
    shade = np.random.default_rng(len(name)).uniform(-.022, .022, (rows, cols))
    for j in range(-1, rows + 1):
        for i in range(-1, cols + 1):
            d = np.hypot(x - (i + .5 * (j % 2) + .25), y - (j + .5) * 1.5 / math.sqrt(3))
            first = d < near
            second = np.where(first, near, np.minimum(second, d))
            tone = np.where(first, shade[j % rows, i % cols], tone)
            near = np.minimum(near, d)
    line = np.clip(1 - (second - near) / .034, 0, 1)[:, :, None]
    grain = noise(size, 9, 60) * .05 + noise(size, 120, 120) * .03  # vân xước chéo của gạch giả đá
    rgb = (np.array(base) + (tone + grain)[:, :, None]) * (1 - line) + np.array(seam) * line
    return surface(name, tuple(c ** 2.2 for c in base), rough, image=packed_image(name, rgb), metres=across * cols)


def paint(m):
    """Bảng màu riêng của tòa nhà, đo trên ảnh chụp lúc nắng."""
    m = copy.copy(finishes(m))
    m.trim = limewash('Sơn trắng dãy A2', (.885, .915, .925))
    m.fin = limewash('Trụ xanh da trời dãy A2', (.585, .785, .885))
    m.wall = limewash('Sơn trắng hành lang A2', (.885, .91, .915))
    m.stone = pattern('Đá phiến đen chân tường', (.355, .365, .375), 1.5, .72, cols=5, rows=11, seam=(.17, .18, .19), width=.02, vary=.055, cloud=.05, stagger=True)
    m.louvre = surface('Lam nhôm xám dãy A2', (.30, .325, .34), .5, metal=.35)
    m.gallery = pattern('Gạch hành lang sáng dãy A2', (.735, .685, .615), 2.4, .24, cols=4, seam=(.52, .48, .43), width=.006, vary=.015, cloud=.04)
    m.atrium = pattern('Gạch bóng sân trong A2', (.755, .70, .625), 2.4, .16, cols=4, seam=(.55, .51, .455), width=.005, vary=.015, cloud=.05)
    m.grey = tiled('Bê tông xám chân trụ', (.52, .535, .54), 'paint', 3.0)
    m.slats = pattern('Trần trắng hành lang A2', (.80, .81, .81), 2.4, .8, cols=2, seam=(.70, .71, .71), width=.005, vary=.01, cloud=.03)
    m.polished = tiled('Đá granite đen tam cấp', (.115, .12, .128), 'granite', 1.2, .30)
    m.redbrick = tiled('Gạch đỏ thang sau Trung tâm', (.52, .24, .17), 'brick', 1.7, size=512)
    m.clear = surface('Kính tháp thang máy', (.16, .30, .345), .08, opacity=.42, metal=.25, double=True)
    m.poly = surface('Tấm lấy sáng mái vòm', (.52, .60, .62), .35, opacity=.55, double=True)
    m.name = emissive('Chữ nổi xanh cobalt', (.05, .16, .62), .55, base=(.02, .085, .40))
    m.hexagon = hexes('Gạch lục giác nâu xám sân trong', (.485, .445, .365), (.30, .28, .235), .62, .42)
    m.hexblack = hexes('Gạch lục giác đen viền sân trong', (.20, .20, .205), (.33, .33, .33), .62, .30)
    m.inlay = tiled('Đá xám chìm trong gạch hành lang', (.40, .405, .42), 'granite', 1.6, .35)
    m.rim = surface('Khung thép lan can cong', (.36, .38, .39), .4, metal=.6)
    m.pipe = surface('Ống nước kem dưới sàn', (.56, .53, .45), .55)
    m.lobbyglass = surface('Kính tường sảnh', (.18, .28, .27), .08, opacity=.30, metal=.2, double=True)
    m.greenband = surface('Dải mờ xanh trên kính sảnh', (.27, .60, .52), .5, opacity=.62, double=True)
    return m


class Wing(Hall):
    """Hành lang có lan can đặc sơn trắng, lam ngang treo dưới sàn."""
    louvred = ()
    rails = ('lan-can-thep', 'lan-can-thep-ngan')

    def plate(self, i, x0, x1, z0, z1, **options):
        """Sàn trệt nằm trên hầm Beehive chỉ dày bằng bản sàn; ngoài phạm vi hầm vẫn đặc tới đất."""
        if i:
            return super().plate(i, x0, x1, z0, z1, **options)
        cuts = [x0, *(v for v in (-49.4, 49.4) if x0 < v < x1), x1]
        for a, b in zip(cuts, cuts[1:]):
            self.under = BELOW if abs(a + b) / 2 < 49.4 else -.05
            super().plate(i, a, b, z0, z1, **options)
        self.under = BELOW

    def edge(self, i, xa, za, xb, zb, *, rail=True):
        h, t = self.h(i), .07
        a, b, c, d = min(xa, xb), max(xa, xb), min(za, zb), max(za, zb)
        inside = N0 - .1 <= (c + d) / 2 <= S3 + .1
        if inside:  # phía sân trong: dầm trắng, lan can thép có thanh giằng uốn cong ra ngoài
            span(self.body, a - t, b + t, c - t, d + t, h - .46, h + .10, self.m.trim)
            self.rail(h, xa, za, xb, zb)
            if b - a > 6:
                out = 1 if (c + d) / 2 < (N0 + S3) / 2 else -1
                n = round((b - a) / 3.0)
                for k in range(n):
                    x = a + (b - a) * (k + .5) / n
                    z = -((c + d) / 2)
                    self.fine.tube([(x, z - out * .02, h + .98), (x, z - out * .20, h + .80), (x, z - out * .21, h + .45), (x, z - out * .06, h + .16), (x, z - out * .24, h - .02)], .021, self.m.rim, 5)
            return
        span(self.body, a - t, b + t, c - t, d + t, h - .42, h + .01, self.m.trim)
        span(self.body, a - t, b + t, c - t, d + t, h + .17, h + .88, self.m.trim)
        self.fine.tube([(xa, -za, h + .09), (xb, -zb, h + .09)], .045, self.m.trim, 6)
        span(self.body, a - t - .02, b + t + .02, c - t - .02, d + t + .02, h + .40, h + .47, self.m.louvre)
        self.fine.tube([(xa, -za, h + 1.03), (xb, -zb, h + 1.03)], .028, self.m.kit.steel, 6)
        solid(a - t, b + t, c - t, d + t, h - .42, h + 1.06)


    def bulbs(self, i, spots, *, every=2, power=10, reach=8.5):
        """Đèn LED tròn ốp dưới sàn tầng trên như trong ảnh."""
        y = self.h(i + 1) - .29
        for k, (x, z) in enumerate(spots):
            on = self.rng.random() > .14
            self.fine.tube([(x, -z, y), (x, -z, y - .07)], .135, self.m.white, 12)
            self.fine.tube([(x, -z, y - .07), (x, -z, y - .10)], .115, self.m.tube if on else self.m.lamp_off, 12)
            if on and k % every == 0:
                lamps.append([round(x, 2), round(y - .55, 2), round(z, 2), power, reach, 'eef4ff', 2])


def wing(group, m, s):
    """Một bên nhà. s = -1: phía tây (A2, A3), s = 1: phía đông (A4, A5)."""
    front, rear = ('A2', 'A3') if s < 0 else ('A4', 'A5')
    kit = m.kit
    X = lambda a, b: (min(s * a, s * b), max(s * a, s * b))
    outer = 'W' if s < 0 else 'E'
    hall = Wing(group, m, front.lower(), f'Dãy {front} và {rear}', base=BASE, rise=RISE, walls=m.trim, lit=.36, seed=s)
    hall.under = BELOW
    body, fine = hall.body, hall.fine

    def plan(names):
        # Phòng ghi A, B là hai nửa của một phòng lớn.
        weights = [.62 if name == 'WC' else .5 if name[-1] in 'AB' else 1 for name in names]
        step, at, rooms = (LIFT - STAIR) / sum(weights), LIFT, []
        for k, (name, w) in enumerate(zip(names, weights)):
            a, b = at, at - step * w
            at = b
            lo, hi = X(a, b)
            board = 'out' if w < 1 else ('lo' if (k % 2 == 0) == (s < 0) else 'hi')
            toilet = name == 'WC'
            rooms.append((round(lo, 3), round(hi, 3), '' if toilet else name, board, 'wc' if toilet else 'lop'))
        return sorted(rooms)

    for i in range(FLOORS):
        h = hall.h(i)
        for name, z0, z1, face in ((front, S2, S1, 'N'), (rear, N2, N1, 'S')):
            rooms = plan(PLAN[name][i])
            hall.row(i, (*X(STAIR, LIFT), z0, z1), face, rooms, building=f'Dãy {name}', floor_name=i + 1)
            # Trụ tường nhô ra hành lang trong, tủ cứu hỏa đỏ treo cạnh trụ.
            wall, out = (z1, 1) if face == 'S' else (z0, -1)
            for k, x in enumerate([rooms[0][0] + .32] + [r[1] for r in rooms[:-1]] + [rooms[-1][1] - .32]):
                span(body, x - .30, x + .30, wall, wall + out * .20, h, h + RISE - .28, m.trim)
                solid(x - .30, x + .30, wall, wall + out * .20, h, h + RISE - .3)
                if (k + i) % 2 == 0:
                    for y0, y1, w in ((h + .30, h + .86, .25), (h + 1.10, h + 1.72, .19)):
                        span(fine, x - w, x + w, wall + out * .20, wall + out * .36, y0, y1, kit.red)
                        span(fine, x - w + .05, x + w - .05, wall + out * .36, wall + out * .366, y0 + .10, y1 - .10, kit.dark if y0 > h + 1 else m.white)
                    span(fine, x - .13, x + .13, wall + out * .20, wall + out * .212, h + 1.84, h + 2.14, kit.red)
        wells = [(*X(EDGE, STAIR), S2, -51.6), (*X(EDGE, STAIR), -80.9, N1)]
        rects = [(*X(EDGE, END), S1, S0), (*X(EDGE, END), S3, S2), (*X(LIFT, END), S2, S1), (*X(EDGE, STAIR), -51.6, S1),
                 (*X(EDGE, END), N1, N0), (*X(EDGE, END), N3, N2), (*X(LIFT, END), N2, N1), (*X(EDGE, STAIR), N2, -80.9)]
        if i:
            rects.append((*X(EDGE, STAIR), N0, S3))
            if s > 0:  # đầu sân phía đông để trống, chỉ có cầu nối hai dãy ở mỗi tầng (ảnh IMG_4662)
                rects.append((*X(END - 1.9, END), N0, S3))
        closed = [(*X(STAIR, LIFT), S2, S1), (*X(STAIR, LIFT), N2, N1), (*X(END, END + 1), N3, N0), (*X(END, END + 1), S3, S0), (*X(EDGE - 1, EDGE), N3, S0)]
        entries = [(*X(EDGE, STAIR), S2 - .1, S2 + .1), (*X(EDGE, STAIR), N1 - .1, N1 + .1), (*X(EDGE, STAIR), -51.7, -51.5), (*X(EDGE, STAIR), -81.0, -80.8)]
        hall.region(i, rects, holes=wells, closed=closed, entries=entries, rails=i > 0)
        if i == 0:
            hall.region(0, [(*X(EDGE, END), N0, S3)], holes=[(*X(END - 3.4, END), -68.2, -64.2)], tile=m.atrium)
            for z in (-68.2, -64.2):
                hall.rail(BASE, s * (END - 3.4), z, s * (END - .3), z)
            for z, xs in ((S0, ((EDGE, STEP0), (STEP1, 50.9))), (N3, ((EDGE, 38.5), (41.3, 47.4), (CORNER, END)))):
                for a, b in xs:
                    lo, hi = X(a, b)
                    span(body, lo, hi, z - .07, z + .07, h - .3, h + .88, m.trim)
                    fine.tube([(lo, -z, h + 1.03), (hi, -z, h + 1.03)], .028, kit.steel, 6)
                    solid(lo, hi, z - .07, z + .07, 0, h + 1.06)
        if i == 0:  # vế xuống Beehive nằm cạnh vế lên
            hall.ustair(-1, wells[0], 'N', up='L' if s < 0 else 'R', sides=('wall', 'wall', 'wall'), mat=m.curbstone)
            hall.ustair(-1, wells[1], 'S', up='R' if s < 0 else 'L', sides=('wall', 'wall', 'wall'), mat=m.curbstone)
        if i < FLOORS - 1:
            hall.ustair(i, wells[0], 'N', up='L' if s < 0 else 'R', sides=('wall', 'wall', 'wall'), cap=i == FLOORS - 2, mat=m.curbstone)
            hall.ustair(i, wells[1], 'S', up='R' if s < 0 else 'L', sides=('wall', 'wall', 'wall'), cap=i == FLOORS - 2, mat=m.curbstone)
        across = [s * v for v in (20, 26.5, 33, 39.5, 46)]
        for z, power in (((S0 + S1) / 2, 9), ((S2 + S3) / 2, 11), ((N0 + N1) / 2, 11), ((N2 + N3) / 2, 7)):
            hall.bulbs(i, [(x, z) for x in across], every=3 if power < 11 else 2, power=power)
        # Lam ngang treo dưới sàn tầng trên và cục nóng máy lạnh trên hiên.
        for z, out in ((S0, 1), (N3, -1)):
            for k in range(5):
                y = h + RISE - .52 - k * .155
                span(fine, *X(EDGE + .1, END - (3.6 if out > 0 else 0)), z - .10, z + .02, y, y + .05, m.louvre)
        for k, a in enumerate((17.2, 22.6, 24.0, 30.8, 33.4, 39.2, 42.0, 47.6)):
            for wall, face, on in ((S1, 1, (k + i) % 3), (N2, -1, (k + i * 2) % 4)):
                if on:
                    z = wall + face * .26
                    y = h + (.16 if face > 0 else 2.56)  # hiên trước đặt dưới sàn, hiên sau treo sát trần
                    span(fine, s * a - .44, s * a + .44, z - .19, z + .19, y, y + .66, m.white)
                    span(fine, s * a - .30, s * a + .18, z + face * .19, z + face * .21, y + .08, y + .58, kit.dark)
                    if face > 0:
                        solid(s * a - .44, s * a + .44, z - .19, z + .19, h, h + .85)

        x = s * (END - 1.0)
        props.setdefault('ghe-cho', []).append([round(x, 2), -80.0, round(-s * math.pi / 2, 3), 1, round(h, 3)])
        solid(x - .4, x + .4, -81.2, -78.8, h, h + .9)

    # Tường sát tháp: tầng sảnh để trống cả đoạn sảnh chờ, hai tầng trên chừa cửa hành lang A1.
    lo, hi = X(EDGE - .06, EDGE + .06)
    doors = [((HALL, GLASS[1]), BASE, CLEAR), (A1, hall.h(1), 2.56), (A1, hall.h(2), 2.56), ((S1, S0), BASE, 2.56)]
    marks = sorted({N3, S0, -74.6, -48.5} | {z for pair, _, _ in doors for z in pair})
    for z0, z1 in zip(marks, marks[1:]):
        bottom = 1.32 if -74.7 < (z0 + z1) / 2 < -48.4 else 0  # dưới đó là hầm Beehive
        for h, tall in [(h, tall) for pair, h, tall in doors if pair[0] - .01 <= z0 and z1 <= pair[1] + .01]:
            if h - .02 > bottom:
                span(body, lo, hi, z0, z1, bottom, h - .02, m.trim)
                solid(lo, hi, z0, z1, bottom, h - .02)
            bottom = h + tall
        span(body, lo, hi, z0, z1, bottom, TOP, m.trim)
        solid(lo, hi, z0, z1, bottom, 99)
    # Vách kính trong suốt giữa sảnh chờ và sân trong, có dải mờ xanh (ảnh 20261130_172020). Hai khoảng trống là
    # cửa kính lùa đang mở: đi thẳng từ dãy này qua sảnh sang dãy kia.
    pane = Side((*X(EDGE - .06, EDGE + .06), HALL, GLASS[1]), 'W' if s < 0 else 'E')
    at = (lambda z: z - HALL) if pane.face == 'W' else (lambda z: GLASS[1] - z)
    for za, zb in ((HALL, A1[0]), (A1[1], GLASS[0])):
        a, b = sorted((at(za), at(zb)))
        pane.box(fine, a, b, -.068, -.052, BASE + .02, BASE + CLEAR, m.lobbyglass)
        pane.box(fine, a, b, -.050, -.046, BASE + .98, BASE + 1.13, m.greenband)
        n = max(1, round((b - a) / 1.3))
        for k in range(n + 1):
            u = a + (b - a) * k / n
            pane.box(fine, u - .02, u + .02, -.085, -.035, BASE, BASE + CLEAR, m.kit.steel)
        pane.box(fine, a, b, -.085, -.035, BASE, BASE + .06, m.kit.steel)
        pane.block(a, b, -.12, 0, BASE, BASE + CLEAR)
    for za, zb in (A1, GLASS):  # cánh lùa xếp sau vách, ray trên
        a, b = sorted((at(za), at(zb)))
        pane.box(fine, a - .05, b + .05, -.10, -.02, BASE + CLEAR - .14, BASE + CLEAR, m.kit.steel)
        for u, turn in ((a, -1), (b, 1)):
            if .1 < u < pane.length - .1:
                lo_, hi_ = sorted((u, u + turn * 1.05))
                pane.box(fine, lo_, hi_, -.030, -.018, BASE + .03, BASE + CLEAR - .14, m.lobbyglass)
                pane.box(fine, lo_, hi_, -.016, -.012, BASE + .98, BASE + 1.13, m.greenband)
    front_, rear_ = ('A2', 'A3') if s < 0 else ('A4', 'A5')
    inward = Side((*X(EDGE - .06, EDGE + .06), HALL, GLASS[1]), 'E' if s < 0 else 'W')
    where = (lambda z: z - HALL) if inward.face == 'W' else (lambda z: GLASS[1] - z)
    lettering(group, f'{front_} – {rear_}', inward, where((A1[1] + GLASS[0]) / 2), .32, BASE + CLEAR + .20, 2.4, .26, m.name, kit.bold)
    for z in (-51.6, -80.9):  # tường lưng hai buồng thang
        span(body, *X(EDGE, STAIR), z - .06, z + .06, BASE, TOP - .3, m.wall)
    end = Side((*X(END - .24, END), N3, S0), outer)
    U = (lambda z: z - N3) if s < 0 else (lambda z: S0 - z)
    seg = lambda za, zb: tuple(sorted((U(za), U(zb))))
    # Hai khung đầu hồi có cửa sổ và lam, một mảng trắng trơn, tháp thang máy kính ở góc trước.
    for z0, z1, title in ((S3, -50.6, front), (N3, N0, rear)):
        u0, u1 = seg(z0, z1)
        end.block(u0, u1, -.24, 0)
        for i in range(FLOORS):
            h = hall.h(i)
            low, high = 1.05, 2.35
            end.box(body, u0, u1, -.24, 0, h - .30, h + low, m.trim)
            end.box(body, u0, u1, -.24, 0, h + high, h + RISE - .30, m.trim)
            bays = [(u0 + .7, u0 + 1.7)] + [(u0 + 2.5 + 3.3 * k, u0 + 4.9 + 3.3 * k) for k in range(int((u1 - u0 - 2.9) / 3.3))]
            cursor = u0
            for a, b in bays:
                end.box(body, cursor, a, -.24, 0, h + low, h + high, m.trim)
                end.box(body, a, b, -.14, -.10, h + low, h + high, kit.pane(.16))
                for c in (a, (a + b) / 2, b):
                    end.box(fine, c - .03, c + .03, -.12, .01, h + low, h + high, kit.frame)
                end.box(fine, a, b, -.12, .01, h + low, h + low + .05, kit.frame)
                end.box(fine, a, b, -.12, .01, h + high - .05, h + high, kit.frame)
                cursor = b
            end.box(body, cursor, u1, -.24, 0, h + low, h + high, m.trim)
            for k in range(6):  # lam ngang nhô ra trên hàng cửa sổ
                end.box(fine, u0 + .1, u1 - .1, .30, .42, h + high + .08 + k * .15, h + high + .13 + k * .15, m.louvre)
            for u in (u0 + .3, (u0 + u1) / 2, u1 - .3):
                end.box(fine, u - .03, u + .03, 0, .36, h + high + .1, h + high + .16, m.louvre)
            end.box(fine, u0 + .4, u1 - .6, .0, .012, h + .30, h + .40, m.louvre)
            for k, u in enumerate((u0 + 3.1, u0 + 6.6, u0 + 7.7)):
                if (i + k) % 3:
                    end.box(fine, u - .44, u + .44, .06, .44, h + .32, h + .98, m.white)
                    end.box(fine, u - .30, u + .18, .44, .455, h + .40, h + .90, kit.dark)
        end.box(body, u0, u1, -.24, 0, TOP - .30, TOP + .75, m.trim)
        for u in (u0, u1):  # trụ xanh, nửa dưới bê tông xám
            end.box(body, u - .22, u + .22, -.3, .75, 5.4, TOP + 1.25, m.fin)
            end.box(body, u - .24, u + .24, -.3, .80, 0, 5.4, m.grey)
            end.block(u - .24, u + .24, 0, .80)
        u = u0 + (u1 - u0) * (.46 if title in ('A2', 'A5') else .5)
        lettering(group, title, end, u, .02, hall.h(1) + .52, 2.0, .88, m.name, kit.bold)
    u0, u1 = seg(-50.6, S0)
    end.box(body, *seg(-50.6, -48.9), -.24, 0, 0, TOP + .75, m.trim)
    for y in (4.8, 9.2, 13.4):
        end.box(fine, *seg(-50.6, -48.9), 0, .012, y, y + .03, m.louvre)
    end.block(u0, u1, -.24, 0)
    u0, u1 = seg(N0, S3)
    a, b = seg(-68.2, -64.2)
    if s < 0:  # phía tây: mảng tường trắng gân dọc dưới vòm, biển tối trên cửa (ảnh 03/12 110412)
        for p, q in ((u0, a), (b, u1)):
            end.box(body, p, q, -.24, 0, 0, TOP - .6, m.trim)
            end.block(p, q, -.24, 0)
        end.box(body, a, b, -.24, 0, 4.6, TOP - .6, m.trim)
        end.block(a, b, -.24, 0, 4.6)
        for k in range(1, 12):
            u = u0 + (u1 - u0) * k / 12
            end.box(fine, u - .05, u + .05, 0, .10, 6.1, TOP - .6, m.white)
        end.box(body, u0 + 1.6, u1 - 1.6, 0, .16, 4.7, 5.9, m.kit.frame)
        lettering(group, 'CÀ PHÊ SÂN TRONG A2', end, (u0 + u1) / 2, .175, 5.34, 6.4, .52, kit.gold, kit.bold)
    else:  # phía đông: khung cột dầm trắng để trống, nhìn thẳng ra cây ngoài đường
        for u in (a - .3, b + .3):
            end.box(body, u - .24, u + .24, -.48, 0, 0, TOP, m.trim)
            end.block(u - .24, u + .24, -.48, 0)
        for i in range(1, FLOORS + 1):
            end.box(body, u0, u1, -.44, -.02, hall.h(i) - .60, hall.h(i) - .06, m.trim)
        for p, q in ((u0, a - .54), (b + .54, u1)):  # hai ô bên có bồn cây thấp chắn lối
            end.box(body, p, q, -.30, 0, 0, BASE + .55, m.trim)
            end.block(p, q, -.30, 0, 0, BASE + 1.0)
    x0, x1 = X(END - 3.4, END)
    for k in range(10):  # bậc vào nằm trong nhà
        a0, a1 = END - .34 * k, END - .34 * (k + 1)
        span(body, *X(a0, a1), -68.2, -64.2, 0, BASE * (k + 1) / 10, m.curbstone)
    level(x0, x1, -68.2, -64.2, *((0, BASE) if s < 0 else (BASE, 0)), across=True)
    lamps.append([round(s * (END - 5), 2), 5.0, -66.2, 20, 12, 'fff0d8', 2])
    lamps.append([round(s * (END + 1.6), 2), 4.2, -66.2, 18, 9, 'ffe2b4'])

    # Tháp thang máy kính.
    tower = Mesh(f'Tháp thang máy kính {front}', group)
    x0, x1 = X(50.9, END + .55)
    z0, z1, high = -48.9, S0 + .55, TOP + 1.7
    for x in (x0, x1):
        for z in (z0, z1):
            span(tower, x - .07, x + .07, z - .07, z + .07, 0, high, m.kit.steel)
    y = 1.2
    while y < high:
        for q in ((x0, x1, z0 - .04, z0 + .04), (x0, x1, z1 - .04, z1 + .04), (x0 - .04, x0 + .04, z0, z1), (x1 - .04, x1 + .04, z0, z1)):
            span(tower, *q, y - .03, y + .03, m.kit.steel)
        y += 1.45
    for q in ((x0, x1, z1 - .015, z1 + .015), ((x0 - .015, x0 + .015) if s < 0 else (x1 - .015, x1 + .015)) + (z0, z1)):
        span(tower, *q, 1.25, high, m.clear)
    for q in ((x0 - .1, x1 + .1, z0 - .1, z1 + .1),):
        span(tower, *q, high, high + .18, m.trim)
        for k in range(6):
            span(tower, *q, .05 + k * .2, .17 + k * .2, m.louvre)
    span(tower, x0 + .7, x1 - .7, z0 + .7, z1 - .7, 1.7, 4.0, m.kit.zinc)
    span(tower, x0 + .8, x1 - .8, z1 - .72, z1 - .68, 1.8, 3.9, kit.room[1])
    lamps.append([round((x0 + x1) / 2, 2), 3.6, round(z1 + .9, 2), 16, 9, 'cfe6ff'])
    solid(x0 - .1, x1 + .1, z0, z1 + .1, 0, high)
    inner = Side((x0, x1, z0, z1), 'E' if s < 0 else 'W')  # cửa thang mở ra hiên trước của từng tầng
    stops = []
    for i in range(FLOORS):
        names = [name for name in PLAN[front][i] if name != 'WC']
        span(tower, *((x1 - .02, x1 + .07) if s < 0 else (x0 - .07, x0 + .02)), -48.1, S0 - .1, hall.h(i), hall.h(i) + 3.3, m.trim)
        door = gate(tower, m, inner, 1.85 if s < 0 else 2.0, hall.h(i), v=.075, sign=i == 0)
        stops.append((str(i + 1), f'{"Tầng trệt" if i == 0 else f"Tầng {i + 1}"} · {names[0]} đến {names[-1]}', [door]))
    shaft(f'dãy {front}', stops)
    face = Side((x0, x1, z0, z1), 'S')
    lettering(group, 'HCM-UTE', face, face.length / 2, .05, 11.9, 1.9, .34, m.name, kit.bold)
    disc = Side((x0, x1, z0, z1), outer)
    lettering(group, 'HCM-UTE', disc, (z1 - z0) / 2, .05, 11.9, 1.9, .34, m.name, kit.bold)
    for side in (face, disc):
        u = side.length / 2
        a, b = side.at(u, .05), side.at(u, .11)
        tower.tube([(a[0], -a[1], 13.0), (b[0], -b[1], 13.0)], .84, m.white, 28)
        badge(tower, side, u, .125, 13.0, 1.6, m.logo)
    tower.finish()

    # Mặt trước: trụ xanh nhô ra, dầm mái, chân ốp đá, tam cấp đen.
    fins = [13 + k * 6 for k in range(7)]
    for a in fins:
        x = s * a
        span(body, x - .19, x + .19, S0 + .02, S0 + 1.05, 0, TOP + 1.1, m.fin)
        solid(x - .19, x + .19, S0, S0 + 1.05)
        span(body, x - .16, x + .16, N3 - .7, N3 - .02, 0, TOP + .7, m.fin)
        solid(x - .16, x + .16, N3 - .7, N3)
    span(body, *X(EDGE, LIFT), S0 + .55, S0 + .95, TOP + .1, TOP + .62, m.fin)
    span(body, *X(EDGE, LIFT), S0 - .1, S0 + .1, TOP - .3, TOP + .5, m.trim)
    south, north = Side((*X(EDGE, END), N3, S0), 'S'), Side((*X(EDGE, END), N3, S0), 'N')
    along = lambda side, a: (s * a - side.x0) if side.face == 'S' else (side.x1 - s * a)
    for side, spans in ((south, [(EDGE, STEP0), (STEP1, 50.9)]), (north, [(EDGE, 38.5), (41.3, 47.4)]), (end, [(N3, -68.2), (-64.2, -49.0)])):
        for p, q in spans:
            a, b = seg(p, q) if side is end else sorted((along(side, p), along(side, q)))
            side.box(body, a, b, 0, .07, 0, BASE - .28, m.stone)
            side.block(a, b, -.05, .1, 0, BASE)
            u = a + 1.6
            while u < b - 1.6:  # cửa sổ tầng hầm
                side.box(fine, u - .8, u + .8, .06, .10, .35, 1.05, kit.pane(.42) if side is not end else kit.glass)
                side.box(fine, u - .86, u + .86, .06, .12, 1.05, 1.12, kit.frame)
                side.box(fine, u - .86, u + .86, .06, .12, .28, .35, kit.frame)
                u += 4.9
    steps = Side((*X(STEP0, STEP1), S0, S0), 'S')
    for k in range(10):
        steps.box(body, 0, STEP1 - STEP0, 0, .33 * (10 - k), BASE * k / 10, BASE * (k + 1) / 10, m.polished)
    level(*X(STEP0, STEP1), S0, S0 + 3.3, 0, BASE)
    for u in (.05, 2.6, 5.15):
        p, q = steps.at(u, 3.25), steps.at(u, .05)
        fine.tube([(p[0], -p[1], .92), (q[0], -q[1], BASE + .92)], .03, kit.steel, 6)
        for k in range(5):
            t = k / 4
            fine.tube([(p[0], -(p[1] + (q[1] - p[1]) * t), BASE * t), (p[0], -(p[1] + (q[1] - p[1]) * t), .92 + BASE * t)], .022, kit.steel, 6)
    for a in (STEP0, STEP1):
        solid(s * a - .06, s * a + .06, S0, S0 + 3.3, 0, 2.3)
    lettering(group, front, Side((*X(EDGE, END), S0, S0), 'S'), (END - 27.0) if s < 0 else (27.0 - EDGE), .10, hall.h(1) + .40, 1.6, .66, m.name, kit.bold)
    # Thang gạch đỏ phía sau và thang đá ở góc sau dãy A3 (ảnh 115024).
    for k in range(10):
        span(body, *X(38.5, 41.3), N3 - .34 * (10 - k), N3, BASE * k / 10, BASE * (k + 1) / 10, m.redbrick)
    level(*X(38.5, 41.3), N3 - 3.4, N3, BASE, 0)
    for a in (38.4, 41.4):
        span(body, s * a - .09, s * a + .09, N3 - 3.4, N3, 0, .75, m.redbrick)
        solid(s * a - .09, s * a + .09, N3 - 3.4, N3, 0, 2.3)
    lo, hi = X(47.4, END - .1)
    n = 11
    for k in range(n):
        a = END - .1 - .36 * k
        span(body, *X(a, 47.4), N3 - 2.2, N3, BASE * k / n, BASE * (k + 1) / n, m.polished)
    level(*X(END - .1 - .36 * n, END - .1), N3 - 2.2, N3, *((0, BASE) if s < 0 else (BASE, 0)), across=True)
    level(*X(47.4, END - .1 - .36 * n), N3 - 2.2, N3, BASE)
    span(body, *X(47.4, END - .1), N3 - 2.4, N3 - 2.2, 0, BASE - .1, m.stone)
    for k in range(6):  # lan can xiên đặc màu trắng, bậc theo thang
        a, b = END - .1 - .92 * k, END - .1 - .92 * (k + 1)
        t = min(1, (k + .8) / 4.6)
        span(body, *X(a, max(b, 47.4)), N3 - 2.42, N3 - 2.22, BASE * t - .3, BASE * t + .9, m.trim)
    solid(*X(47.4, END - .1), N3 - 2.45, N3 - 2.2, 0, 2.6)
    solid(*X(47.2, 47.4), N3 - 2.4, N3, 0, 2.6)
    span(body, *X(47.2, 47.4), N3 - 2.42, N3, 0, BASE + .9, m.trim)
    span(body, *X(37.6, 42.2), N3 - 2.2, N3, BASE + 2.75, BASE + 2.92, m.trim)

    # Mái tôn xanh bạc hà hơi dốc, sân thượng dãy sau.
    roof = Mesh(f'Mái dãy {front} và {rear}', group)
    for z0, z1, y0, y1 in ((S3 - .4, S0 + 1.2, TOP + .55, TOP + 1.95),):
        lo, hi = X(EDGE + .1, END + .3)
        quad = [(lo, z1, y0), (hi, z1, y0), (hi, z0, y1), (lo, z0, y1)]
        sheet(roof, quad, m.ribx)
        sheet(roof, [(x, z, y - .12) for x, z, y in quad][::-1], m.louvre)
        for a in range(int(EDGE) + 2, int(END), 4):
            roof.tube([(s * a, -z1, y0 - .14), (s * a, -z0, y1 - .14)], .05, kit.steel, 5)
        for z, y in ((z1, y0), (z0, y1)):
            span(roof, lo, hi, z - .05, z + .05, y - .22, y, m.louvre)
    span(roof, *X(EDGE, END), N3, N0, TOP - .30, TOP - .02, m.trim)
    span(roof, *X(EDGE, END), S3, S0, TOP - .30, TOP - .02, m.trim)
    for q in ((*X(EDGE, END), N3 - .08, N3 + .16), (*X(EDGE, END), N0 - .16, N0 + .08)):
        span(roof, *q, TOP - .1, TOP + .75, m.trim)
    for a in (24, 26.4, 46, 48.4):
        roof.tube([(s * a, 79.6, TOP + .75), (s * a, 77.4, TOP + .75)], .55, kit.steel, 14)
        for z in (-79.2, -77.8):
            span(roof, s * a - .5, s * a + .5, z - .05, z + .05, TOP, TOP + .4, kit.steel)
    # Vòm kính trên sân trong.
    mid, half = (N0 + S3) / 2, (S3 - N0) / 2 + .3
    arc = [(mid - half + 2 * half * k / 12, TOP - .1 + 3.3 * (1 - (2 * k / 12 - 1) ** 2)) for k in range(13)]
    lo, hi = X(EDGE + .1, END - .1)
    for (za, ya), (zb, yb) in zip(arc, arc[1:]):
        sheet(roof, [(lo, zb, yb), (hi, zb, yb), (hi, za, ya), (lo, za, ya)], m.poly)
    for k in range(15):
        x = lo + (hi - lo) * k / 14
        roof.tube([(x, -z, y - .06) for z, y in arc], .055, kit.steel, 6)
        roof.tube([(x, -arc[1][0], arc[1][1] - .1), (x, -arc[-2][0], arc[-2][1] - .1)], .025, kit.steel, 4)
    roof.finish()

    atrium(group, m, s, hall)
    hall.finish()


def atrium(group, m, s, hall):
    """Sân trong: nền lục giác viền đen, hai hàng bàn gỗ, chậu cây lớn, ống kỹ thuật chạy dưới hành lang tầng trên."""
    kit = m.kit
    mesh = Mesh('Sân trong hai dãy', group)
    X = lambda a, b: (min(s * a, s * b), max(s * a, s * b))
    inner, outer = 16.9, 48.4
    z0, z1, rim = -70.75, -61.75, .95
    span(mesh, *X(inner, outer), z0, z1, BASE - .01, BASE + .004, m.hexblack)
    span(mesh, *X(inner + rim, outer - rim), z0 + rim, z1 - rim, BASE - .01, BASE + .008, m.hexagon)
    # Đá xám chìm trong gạch sáng: một dải dọc trước sảnh và từng phiến rời dọc hai hành lang.
    span(mesh, *X(EDGE + .3, inner), -66.75, -65.75, BASE - .01, BASE + .004, m.inlay)
    for z in ((S2 + S3) / 2, (N0 + N1) / 2):
        for k in range(12):
            x = s * (14.6 + k * 3.1)
            span(mesh, x - .48, x + .48, z - .24, z + .24, BASE - .01, BASE + .004, m.inlay)
    for k in range(7):
        x = s * (20.6 + k * 3.85)
        for z in (-68.35, -64.15):
            props.setdefault('ban-picnic', []).append([round(x, 2), z, round(math.pi / 2, 3), 1, BASE])
            solid(x - .84, x + .84, z - .92, z + .92, BASE, BASE + .8)
    for k, (a, z) in enumerate(((17.5, -70.1), (17.5, -62.4), (30.2, -70.2), (30.2, -62.3), (47.8, -70.1), (47.8, -62.4))):
        x = s * a
        props.setdefault('chau-xoan' if k in (0, 1, 4) else 'chau-bang', []).append([round(x, 2), z, k * 1.3, 1, BASE])
        solid(x - .30, x + .30, z - .30, z + .30, BASE, BASE + 2.4)
    # Thùng rác phân loại sát tường sảnh.
    x = s * (EDGE + .55)
    props.setdefault('thung-phan-loai', []).append([round(x, 2), -71.0, round(s * math.pi / 2, 3), 1, BASE])
    solid(x - .3, x + .3, -71.8, -70.2, BASE, BASE + 1.1)
    # Ống nước, ống gió treo dưới hành lang tầng trên, có ty treo.
    y = hall.h(1) - .62
    for wall, out in ((S2, -1), (N1, 1)):
        for off, up, r, mat in ((.42, 0, .075, m.pipe), (.62, .05, .05, m.pipe), (.80, -.02, .085, kit.zinc), (1.02, .06, .035, kit.steel)):
            z = wall + off * out
            mesh.tube([(s * 12.4, -z, y + up), (s * 49.2, -z, y + up)], r, mat, 7)
        for k in range(12):
            x = s * (13.6 + k * 3.1)
            z = wall + .72 * out
            span(mesh, x - .015, x + .015, z - .40, z + .40, y - .13, y - .10, kit.steel)
            for dz in (-.38, .38):
                mesh.tube([(x, -(z + dz), y - .11), (x, -(z + dz), y + .36)], .010, kit.steel, 3)
    # Chữ tên dãy màu xanh treo trên dầm hành lang, hướng ra sân.
    front, rear = ('A2', 'A3') if s < 0 else ('A4', 'A5')
    for title, face, rect in ((front, 'N', (*X(EDGE, END), S3, S2)), (rear, 'S', (*X(EDGE, END), N1, N0))):
        side = Side(rect, face)
        lettering(group, title, side, side.length * .5, .10, hall.h(1) - .16, 1.1, .52, m.name, kit.bold)
    for k, a in enumerate((19, 31, 43)):  # đèn pha vòm
        x = s * a
        mesh.tube([(x, 66.2, TOP + 2.7), (x, 66.2, 12.6)], .012, kit.frame, 4)
        mesh.tube([(x, 66.2, 12.6), (x, 66.2, 12.2)], [.10, .36], kit.frame, 12)
        mesh.tube([(x, 66.2, 12.2), (x, 66.2, 12.16)], .31, kit.tube if k != 1 else m.lamp_off, 12)
        if k != 1:
            lamps.append([round(x, 2), 11.4, -66.2, 34, 15, 'f0f3ff', 2])
    mesh.finish(noShadow=True)


def armchair(mesh, x, z, yaw, cloth, wood):
    """Ghế bành xám tay gỗ ở sảnh chờ."""
    c, t = math.cos(yaw), math.sin(yaw)
    def box(u0, u1, v0, v1, h0, h1, mat):
        u, v = (u0 + u1) / 2, (v0 + v1) / 2
        mesh.box((x + u * c + v * t, -(z - u * t + v * c), BASE + (h0 + h1) / 2), (u1 - u0, v1 - v0, h1 - h0), mat, angle=yaw)
    box(-.34, .34, -.30, .34, .16, .42, cloth)
    box(-.34, .34, -.42, -.24, .16, .84, cloth)
    for u in (-.40, .40):
        box(u - .06, u + .06, -.40, .34, .10, .58, cloth)
        box(u - .065, u + .065, -.36, .36, .58, .62, wood)
    solid(x - .45, x + .45, z - .45, z + .45, BASE, BASE + .7)


def waiting(group, m, hall, ceiling):
    """Sảnh chờ quanh lõi thang máy: nền liền với sảnh trước, ghế bành và bồn cây thấp dọc vách kính (ảnh 20261130_172020)."""
    kit = m.kit
    mesh = Mesh('Sảnh chờ thông hai sân trong', group)
    cloth, wood = surface('Nỉ xám ghế bành sảnh', (.27, .275, .28), .9), surface('Gỗ sẫm tay ghế sảnh', (.16, .075, .04), .5)
    top, z1 = BASE + CLEAR, A1[1]
    for s in (-1, 1):
        X = lambda a, b: tuple(sorted((s * a, s * b)))
        # Nền, trần và mép tường của khoảng mở cạnh lõi thang máy.
        span(mesh, *X(CORE, EDGE + .05), z1, -61.38, BASE - .20, BASE, m.gallery)
        span(mesh, *X(11.80, EDGE + .75), HALL, GLASS[1], BASE - .20, BASE - .003, m.gallery)
        span(mesh, *X(11.36, EDGE + .05), -61.42, GLASS[1], BASE - .20, BASE + .002, m.threshold)
        level(*X(CORE - .1, EDGE + .1), z1 - .05, -61.15, BASE)
        level(*X(11.4, EDGE + .1), HALL, GLASS[1], BASE)
        span(mesh, *X(CORE - .02, EDGE), z1 - .02, -60.35, top, top + .05, m.slats)
        span(mesh, *X(11.60, EDGE), HALL, GLASS[1], top, top + .05, m.trim)
        span(mesh, *X(CORE - .10, CORE), z1 - .10, -60.35, BASE, top + .02, m.trim)
        solid(*X(CORE - .3, CORE), z1 - .1, -60.35, BASE, top)
        span(mesh, *X(CORE - .10, CORE + .012), z1 - .10, -60.35, BASE, BASE + .12, m.polished)
        span(mesh, *X(11.66, EDGE + .07), GLASS[1] - .02, GLASS[1] + .08, BASE, top + .05, kit.steel)
        # Bồn trắng thấp trồng cây sát vách kính, ghế bành quay vào giữa sảnh.
        for za, zb in ((HALL + .35, A1[0] - .15), (z1 + .15, GLASS[0] - .15)):
            span(mesh, *X(11.42, 11.80), za, zb, BASE, BASE + .46, m.white)
            solid(*X(11.40, 11.95), za, zb, BASE, BASE + .5)
            for k in range(3):
                props.setdefault('chau-cay', []).append([round(s * 11.61, 2), round(za + (zb - za) * (k + .5) / 3, 2), k * 1.7, .62, round(BASE + .44, 3)])
            for k in range(2):
                armchair(mesh, s * 10.75, za + (zb - za) * (.27 + .46 * k), -s * math.pi / 2, cloth, wood)
        for x, z in ((8.6, -62.5), (8.6, -65.0), (8.6, -67.4), (3.0, -66.2)):
            mesh.tube([(s * x, -z, top), (s * x, -z, top - .05)], .15, kit.tube, 14)
            lamps.append([round(s * x, 2), round(top - .45, 2), z, 12, 9, 'fff1d8', 2])
    mesh.finish(noShadow=True)


def tower(group, m):
    """Ba tầng A1 trong tháp: phòng ban và văn phòng khoa, hành lang nối hai sân trong."""
    hall = Wing(group, m, 'a1', 'Tháp A1', base=BASE, rise=RISE, walls=m.trim, lit=.5, seed=7)
    hall.under = BELOW
    half, back, z1 = 11.45, -74.75, A1[1]
    lift_doors = {}
    for i, names in enumerate(OFFICES):
        h, z0 = hall.h(i), A1[0] if i else HALL
        wide = half + .3 if i else CORE  # tầng sảnh chỉ còn lõi thang máy, hai bên thông ra sảnh trước
        step = 2 * half / len(names)
        rooms = [(round(-half + k * step, 3), round(-half + (k + 1) * step, 3), code, 'out', 'giao-dich' if i == 0 else 'van-phong') for k, (code, _) in enumerate(names)]
        hall.titles = dict(names)
        hall.boards = {code: FACULTY[title] for code, title in names if title in FACULTY}
        hall.row(i, (-half, half, back, z0), 'S', rooms, building='Tháp A1', floor_name=i + 1, door=1.5 if i == 0 else 1.2)
        # Nền trời tối sau cửa sổ vì mặt sau tháp ốp kín bên ngoài.
        span(hall.fine, -half, half, back - .10, back - .06, h + .1, h + 3.0, m.kit.dark)
        hall.plate(i, -half - .55, half + .55, z0, z1)
        span(hall.body, -wide, wide, z1 - .10, z1, h, h + RISE - .28, m.trim)  # tường lưng sảnh
        solid(-wide, wide, z1 - .10, z1 + .2, h, h + RISE - .3)
        ceiling = h + (RISE - .30 if i else CLEAR)
        span(hall.body, -half - .3, half + .3, z0, z1, ceiling, ceiling + .02, m.slats)
        if i:
            hall.bulbs(i, [(x, (z0 + z1) / 2) for x in (-8.6, -2.9, 2.9, 8.6)], every=2, power=9, reach=7.5)
        else:
            waiting(group, m, hall, ceiling)
        for s in (-1, 1) if i else ():  # khung cửa hành lang ở hai hông tháp
            lo, hi = sorted((s * 11.46, s * (EDGE + .08)))
            for a, b in ((z0 - .02, z0 + .08), (z1 - .08, z1 + .02)):
                span(hall.body, lo, hi, a, b, h, h + 2.56, m.kit.frame)
            span(hall.body, lo, hi, z0, z1, h + 2.48, h + 2.58, m.kit.frame)
        board = Side((-half, half, z1 - .10, z1), 'N')
        if i:  # ba cửa thang máy trên tường lưng sảnh, thẳng với cửa ở tầng trệt
            lift_doors[i] = [gate(hall.fine, m, board, half + x, h, sign=x == 0) for x in (2.51, 0, -2.51)]
        for k in (0, 2) if i else (1,):  # bảng tin trên tường đối diện phòng
            u = half + (k - 1) * 6.4
            board.box(hall.fine, u - 1.15, u + 1.15, 0, .03, h + 1.25, h + 2.25, m.kit.steel)
            board.box(hall.fine, u - 1.10, u + 1.10, .03, .034, h + 1.30, h + 2.20, m.azure)
            for q in range(7):
                a, y = u - .88 + (q % 4) * .55 + hall.rng.uniform(-.05, .05), h + 1.40 + (q // 4) * .42 + hall.rng.uniform(-.02, .02)
                board.box(hall.fine, a, a + .21, .034, .037, y, y + .30, m.paper)
        for x in () if i else (-4.25, 4.25):  # phù hiệu trường hai bên cửa thang máy
            signs.board(hall.fine, board, half + x, .03, h + 1.95, 'logo-truong', height=.95, back=m.white, frame=m.chrome)
        for x in (-8.6, 8.6) if i else (-3.6, 3.6):
            props.setdefault('ghe-cho', []).append([round(x, 2), round(z1 - .48, 2), 0, 1, round(h, 3)])
            solid(x - 1.05, x + 1.05, z1 - .8, z1 - .1, h, h + .9)
    front_doors = lambda floor: [[x, round(floor, 3), -61.15, round(math.pi, 4)] for x in (-2.51, 0, 2.51)]
    shaft('Trung tâm', [('B', 'Tầng hầm · Beehive', front_doors(BASE - RISE)), ('1', 'Tầng trệt · sảnh chính', front_doors(BASE)),
                        ('2', 'Tầng 2 · A1-301 đến A1-307', lift_doors[1]), ('3', 'Tầng 3 · A1-401 đến A1-407', lift_doors[2])])
    hall.finish()


def build(group, m):
    m = paint(m)
    for s in (-1, 1):
        wing(group, m, s)
    tower(group, m)
    # Nối hiên trước của hai dãy với mái đón sảnh hành chính.
    link = Mesh('Lối nối mái đón và hai dãy', group)
    for s in (-1, 1):
        lo, hi = sorted((s * 10.7, s * (EDGE + .1)))
        span(link, lo, hi, S1, S0, 0, BASE - .02, m.trim)
        span(link, lo, hi, S1, S0, BASE - .02, BASE, m.gallery)
        level(lo, hi, S1, S0, BASE)
        span(link, lo, hi, S0 - .07, S0 + .07, BASE, BASE + .9, m.trim)
        solid(lo, hi, S0 - .07, S0 + .07, 0, BASE + 1.0)
    link.finish()
