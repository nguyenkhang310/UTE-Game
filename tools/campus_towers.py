"""Các lầu vào được của tòa nhà F1 (tám tầng).

Mặt ngoài theo ảnh chụp vẫn nằm trong `f1()` của build_campus.py; ở đây là tường, hành lang, thang và phòng.
Cách chia phòng và số phòng là suy đoán: chưa có ảnh bên trong hay sơ đồ thoát hiểm.
"""
import copy

import campus_lifts as lift
from campus_halls import Hall, finishes
from campus_kit import Side, lamps, level, sealed, solid, span
from campus_mesh import Mesh, surface, tiled
from campus_rooms import limewash, openwall

F1 = (76, 120, -179, -152)
FLOORS, FIRST, RISE = 8, 4.6, 3.7
MODULE = (44 - 9.2) / 14  # nhịp kính mặt tiền
WELLS = ((81.0, 85.2, -176.4, -170.0), (105.0, 109.2, -176.4, -170.0))
DOORS = (82.0, 106.0)  # tim cửa từ sảnh trệt vào hai buồng thang, thẳng vế thang đầu

SHAFT, LIFTS = (89.2, 94.4), (90.5, 93.1)  # buồng hai thang máy, thẳng với cửa thang ở sảnh trệt


class Tower(Hall):
    """Tòa nhà có tầng trệt cao hơn các tầng trên."""
    first = 0.0

    def h(self, i):
        return round(self.base if i == 0 else self.first + (i - 1) * self.rise, 3)


def modules(lo, hi):
    """Các ô kính mặt tiền F1 nằm trong phòng [lo, hi]."""
    found = []
    for k in range(14):
        a, b = max(F1[0] + 4.6 + k * MODULE, lo + .3), min(F1[0] + 4.6 + (k + 1) * MODULE, hi - .3)
        if b - a > .6:
            found.append((a + .05, b - .05, .62, 2.90))
    return found


def f1_floors(group, decor):
    m = copy.copy(finishes(decor))
    kit = m.kit
    m.gallery = tiled('Gạch hành lang F1', (.70, .685, .65), 'paving', 1.2, .4)
    m.glass = surface('Kính xanh két F1', (.045, .20, .215), .08, opacity=.40, metal=.3, double=True)
    hall = Tower(group, m, 'f1', 'Tòa F1', base=.30, rise=RISE, walls=limewash('Tường trắng hành lang F1', (.86, .865, .85)), lit=.34, seed=5)
    hall.first, hall.back, hall.bays = FIRST, kit.teal, modules
    hall.rails = ('lan-can-thep', 'lan-can-thep-ngan')
    x0, x1, z0, z1 = F1
    c0, c1 = -167.4, -163.6  # hành lang giữa, trùng ô kính hai đầu hồi
    body, detail = hall.body, Mesh('Tòa nhà F1 · kính mặt tiền', group)
    lobby = Side((x0, x1, z0, z0 + 9.3), 'S')  # tường sau sảnh trệt
    gates = [('G', 'Sảnh F1', [lift.gate(body, m, lobby, x - x0, .30, sign=x == LIFTS[0]) for x in LIFTS])]
    for i in range(1, FLOORS):
        h, n = hall.h(i), i + 1
        name = lambda k: f'F1-{n}{k:02d}'
        hall.titles = {name(7): 'VĂN PHÒNG KHOA' if i == 1 else 'PHÒNG GIÁO VIÊN'}
        hall.row(i, (x0, x1, c1, z1), 'N', [(x0 + k * 11, x0 + (k + 1) * 11, name(k + 1), 'hi' if k % 2 else 'lo', 'lop') for k in range(4)], building='Tòa F1')
        hall.row(i, (x0, 81.0, z0, c0), 'S', [(x0, 81.0, name(7), 'out', 'van-phong')], building='Tòa F1')
        hall.row(i, (85.2, SHAFT[0], z0, c0), 'S', [(85.2, SHAFT[0], f'WC-F{n}', 'out', 'wc')], building='Tòa F1')
        hall.row(i, (SHAFT[1], 105.0, z0, c0), 'S', [(SHAFT[1], 105.0, name(5), 'hi', 'lop')], building='Tòa F1')
        span(body, *SHAFT, c0 - .2, c0, h, h + RISE - .28, m.wall)
        span(body, *SHAFT, z0 + .2, c0, h - .3, h - .04, m.trim)
        solid(*SHAFT, c0 - .2, c0, h, h + RISE - .3)
        front = Side((x0, x1, z0, c0), 'S')
        gates.append((str(n), f'F1 · Tầng {n}', [lift.gate(body, m, front, x - x0, h, sign=x == LIFTS[0]) for x in LIFTS]))
        hall.row(i, (109.2, x1, z0, c0), 'S', [(109.2, x1, name(6), 'lo', 'lop')], building='Tòa F1')
        hall.plate(i, x0, x1, c0, c1)
        for wx0, wx1, wz0, wz1 in WELLS:
            hall.plate(i, wx0, wx1, wz1, c0)
            span(body, wx0, wx1, z0, z0 + .2, h - .3, h + RISE - .3, kit.teal)
            span(body, wx0, wx1, wz0 - .2, wz0, h - .3, h + RISE - .3, m.wall)
            solid(wx0, wx1, wz0 - .2, wz0, h - .3, h + RISE - .3)
            lamps.append([(wx0 + wx1) / 2, round(h + 2.4, 2), wz1 + 1.2, 9, 7, 'e9f2ff', 2])
        for face in 'WE':  # hai đầu hành lang là vách kính nhìn ra ngoài
            side = Side((x0, x1, c0, c1), face)
            openwall(body, m, side, h + RISE - .28, [(.3, side.length - .3, h + .25, h + 3.0, 'kinh')], kit.white, m.wall, thick=.24, base=h - .3, tall=(h, h + RISE - .28))
        hall.tubes(i, [(x, -165.5) for x in range(79, 119, 5)], along='x', high=h + RISE - .29)
        for face in 'SN':  # nhịp nào không mở vào phòng thì giữ tấm kính đục
            side = Side(F1, face)
            open_spans = [(x0 + k * 11, x0 + (k + 1) * 11) for k in range(4)] if face == 'S' else [(SHAFT[1], 105.0), (109.2, x1)]
            for k in range(14):
                a, b = x0 + 4.6 + k * MODULE, x0 + 4.6 + (k + 1) * MODULE
                if any(lo < (a + b) / 2 < hi for lo, hi in open_spans):
                    continue
                u = sorted(p - x0 if face == 'S' else x1 - p for p in (a, b))
                side.box(detail, u[0] + .03, u[1] - .03, .02, .08, h + .62, h + RISE - .52, kit.pane(.055, kit.teal))
    top = hall.h(FLOORS)
    sealed.append([x0, x1, z0, z1, FIRST, top])
    span(body, x0, x1, z0, z1, top - .29, top, kit.white)
    solid(x0, x1, z0, z1, top - .29, top)
    for i in range(FLOORS - 1):
        for k, well in enumerate(WELLS):
            hall.ustair(i, well, 'S', sides=('wall', 'wall', 'wall'), cap=i == FLOORS - 2)
    for wx0, wx1, wz0, wz1 in WELLS:  # vách buồng thang ở tầng trệt
        for q in ((wx0 - .2, wx0, wz0 - .2, wz1), (wx1, wx1 + .2, wz0 - .2, wz1), (wx0, wx1, wz0 - .2, wz0)):
            span(body, *q, 0, FIRST - .3, m.wall)
            solid(*q, 0, FIRST - .3)
        span(body, wx0, wx1, wz0, wz1, .28, .302, m.gallery)
        lamps.append([(wx0 + wx1) / 2, 2.6, wz1 - 1.2, 9, 7, 'e9f2ff', 2])
    lift.shaft('Tòa F1', gates)
    detail.finish()
    hall.finish()
