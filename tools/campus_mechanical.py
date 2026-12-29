"""Khoa Cơ khí (khối E1): dựng lại toàn khối bốn tầng để vào được mọi phòng.

Mặt đứng giữ theo mô hình cũ dựng từ ảnh: hai cánh xanh xám ốp gạch cam, sảnh lõm có lam trắng, mái đón giàn thép xanh.
Bên trong chưa có sơ đồ: cách chia phòng và mã E1-xxx là ước lượng; nội thất phòng thí nghiệm theo ảnh trên trang khoa.
"""
import copy

import campus_machines as machines
import campus_signs as signs
from campus_halls import Hall, finishes
from campus_kit import Side, aircon, lamps, level, passes, place, props, sheet, solid, span, views
from campus_mesh import Mesh, surface, tiled
from campus_rooms import Decor, limewash, openwall

X0, XA, XB, X1 = -188.0, -166.0, -149.6, -126.6  # hai đầu và hai mép sảnh lõm
F0, C1, C0, B0 = -73.2, -82.6, -85.6, -98.2  # mặt trước, hành lang giữa, mặt sau
BASE, RISE, FLOORS = .93, 3.56, 4
OPEN = F0 - 4.4  # mép ban công sảnh lõm
STAIR = (-160.9, -154.7, B0 + .2, -91.7)
BAYS = [x0 + (k + .5) * (x1 - x0) / 5 for x0, x1 in ((X0, XA), (XB, X1)) for k in range(5)]
FINS = (2.85, 4.64, 6.42, 8.2, 9.98, 11.76, 13.55)


def bays(lo, hi):
    return [(max(x - 1.80, lo + .30), min(x + 1.80, hi - .30), 1.14, 2.68) for x in BAYS if lo < x < hi]


def palette(decor):
    m = copy.copy(finishes(decor))
    m.trim = tiled('Vữa sáng ấm Khoa Cơ khí', (.826, .807, .745), 'paint', 3.3)
    m.bluegrey = tiled('Sơn xanh xám Khoa Cơ khí', (.635, .699, .754), 'paint', 3.1)
    m.facebrick = tiled('Gạch ốp cam so le Khoa Cơ khí', (.687, .354, .224), 'brick', 1.68, size=512)
    m.step = tiled('Bê tông xám bậc thềm Khoa Cơ khí', (.498, .472, .432), 'granite', 1.48)
    m.whiteband = surface('Viền trắng Khoa Cơ khí', (.81, .846, .845))
    m.canopy = surface('Mái đón xanh Khoa Cơ khí', (.104, .336, .307), .6, double=True)
    m.alu = surface('Khung nhôm Khoa Cơ khí', (.522, .607, .602), .38, metal=.46)
    m.cream = limewash('Tường vôi hành lang Khoa Cơ khí', (.87, .86, .81))
    m.orangewall = limewash('Tường sơn cam phòng thí nghiệm', (.93, .52, .13))
    m.greentile = tiled('Gạch men xanh xám phòng thí nghiệm', (.40, .47, .42), 'paving', 1.4, .35)
    return m


class BlockE(Hall):
    """Ban công sảnh lõm có tường lửng ốp gạch và nẹp trắng."""

    def parapet(self, i, x0, x1, z):
        h = self.h(i)
        span(self.body, x0, x1, z - .10, z + .13, h - .34, h - .02, self.m.trim)
        span(self.body, x0, x1, z - .10, z + .10, h - .02, h + 1.02, self.m.facebrick)
        span(self.body, x0, x1, z - .13, z + .13, h + 1.02, h + 1.10, self.m.whiteband)
        solid(x0, x1, z - .12, z + .12, h - .3, h + 1.35)


def khoa(group, decor):
    m = palette(decor)
    hall = BlockE(group, m, 'e1', 'Khoa Cơ khí', base=BASE, rise=RISE, walls=m.cream, lit=.40, seed=4)
    hall.under, hall.back, hall.bays, hall.capwall, hall.frame = 0, m.bluegrey, bays, m.bluegrey, m.alu
    hall.makers = dict(machines.LABS)
    hall.bright = {'E1-102', 'E1-104', 'E1-105', 'E1-107'}
    hall.boards = {'E1-101': 'ck-cnc', 'E1-102': 'ck-hub', 'E1-103': 'ck-hoc', 'E1-104': 'ck-iot', 'E1-105': 'ck-smc', 'E1-107': 'ck-uav'}
    hall.titles = {'E1-101': 'PTN CNC VÀ ROBOT', 'E1-102': 'AUTOMATION HUB', 'E1-103': 'PHÒNG HỌC TÀI TRỢ', 'E1-104': 'PTN IOT', 'E1-105': 'INDUSTRY FACTORY LAB', 'E1-106': 'PTN CƠ ĐIỆN TỬ', 'E1-107': 'PHÒNG BAY UAV', 'E1-108': 'PHÒNG MÁY CAD/CAM',
                   'E1-109': 'VĂN PHÒNG KHOA CƠ KHÍ', 'E1-209': 'BM CƠ ĐIỆN TỬ', 'E1-309': 'BM CÔNG NGHỆ CHẾ TẠO MÁY', 'E1-409': 'BM THIẾT KẾ MÁY', 'E1-206': 'PHÒNG MÁY CAD/CAM', 'E1-306': 'PHÒNG MÁY CAE'}
    hall.makers |= {'E1-206': machines.cadcam, 'E1-306': machines.cadcam}
    body, fine = hall.body, hall.fine
    top = hall.h(FLOORS)
    for i in range(FLOORS):
        h, n = hall.h(i), i + 1
        c = lambda k: f'E1-{n}{k:02d}'
        kind = 'lab' if i == 0 else 'lop'
        pc = 'lab' if i in (1, 2) else 'lop'
        hall.row(i, (X0, XA, C1, F0), 'N', [(X0, X0 + 8.8, c(1), 'lo', kind), (X0 + 8.8, XA, c(2), 'hi', kind)], building='Khoa Cơ khí')
        hall.row(i, (XB, X1, C1, F0), 'N', [(XB, XB + 9.2, c(3), 'lo', kind if i else 'lop'), (XB + 9.2, X1, c(4), 'hi', kind)], building='Khoa Cơ khí')
        hall.row(i, (X0, XA, B0, C0), 'S', [(X0, X0 + 13.2, c(5), 'lo', kind), (X0 + 13.2, XA, c(6), 'hi', kind if i == 0 else pc)], building='Khoa Cơ khí')
        hall.row(i, (XB, X1, B0, C0), 'S', [(XB, XB + 13.8, c(7), 'lo', kind), (XB + 13.8, X1, c(8), 'hi', kind)], building='Khoa Cơ khí')
        hall.bays = None
        hall.row(i, (XA, STAIR[0], B0, C0), 'S', [(XA, STAIR[0], f'WC-E{n}', 'out', 'wc')], building='Khoa Cơ khí')
        hall.row(i, (STAIR[1], XB, B0, C0), 'S', [(STAIR[1], XB, c(9), 'out', 'van-phong')], building='Khoa Cơ khí')
        hall.bays = bays
        # Hành lang giữa, sảnh và ban công nhìn ra vườn.
        hall.plate(i, X0, X1, C0, C1)
        hall.plate(i, STAIR[0], STAIR[1], STAIR[3], C0)
        if i:
            hall.plate(i, XA, XB, C1, OPEN)
            hall.parapet(i, XA, XB, OPEN)
        for x, side in ((X0, 'W'), (X1, 'E')):
            wall = Side((min(x, x + .2) if side == 'W' else x - .2, x + .2 if side == 'W' else x, C0, C1), side)
            openwall(body, m, wall, h + RISE - .28, [(.45, 2.55, h + .95, h + 2.6, 'kinh')], m.bluegrey, m.cream, thick=.2, base=h, tall=(h, h + RISE), frame=m.alu)
        back = Side((STAIR[0], STAIR[1], B0, B0 + .2), 'N')
        openwall(body, m, back, h + RISE, [(1.2, back.length - 1.2, h + 1.0, h + 2.7, 'song')], m.bluegrey, m.cream, thick=.2, base=h if i else 0, tall=(h, h + RISE), frame=m.alu)
        if i < FLOORS - 1:
            hall.ustair(i, STAIR, 'S', sides=('wall', 'wall', 'wall'), cap=i == FLOORS - 2, mat=m.step)
        hall.tubes(i, [(x, (C0 + C1) / 2) for x in range(-184, -127, 6)], along='x', every=2)
        hall.tubes(i, [(-157.8, -88.6)] + ([(-162.4, -80.1), (-153.2, -80.1)] if i else []), along='x')
        for x in (XA + 1.0, XA + 4.55, XB - 4.55, XB - 1.0):
            span(body, x - .185, x + .185, C1 - .05, C1 + .38, h, h + RISE - .26, m.bluegrey)
            solid(x - .185, x + .185, C1 - .05, C1 + .38, h, h + RISE - .3)
        for x, z in ((-163.4, C0 + .36), (-152.2, C0 + .36)):
            props.setdefault('ghe-cho', []).append([x, z, 0, 1, h]) if i else None
    lobby(hall)
    front(hall)
    skin(hall, group)
    # Mái.
    for x0, x1, z0, z1 in ((X0 - .53, XA + .53, B0 - .43, F0 + .73), (XB - .53, X1 + .53, B0 - .43, F0 + .73), (XA, XB, B0 - .43, F0 - 3.91)):
        span(body, x0, x1, z0, z1, top - .10, top + .315, m.trim)
    span(body, X0, X1, B0, F0, top - .26, top - .10, m.trim)
    for x0, x1 in ((X0, XA), (XB, X1)):
        for q in ((x0, x1, F0 - .75, F0 - .59), (x0, x1, B0 + .53, B0 + .69), (x0 + .56, x0 + .73, B0, F0), (x1 - .73, x1 - .56, B0, F0)):
            span(body, *q, top + .3, top + .57, m.trim)
    hall.finish()


def lobby(hall):
    """Sảnh trệt: vách kính, bảng tên các phòng thí nghiệm, phù hiệu khoa trên mảng gạch cạnh thang."""
    m, body, fine, h = hall.m, hall.body, hall.fine, hall.base
    span(body, XA, XB, C1, F0 + .05, 0, h - .02, m.trim)
    span(body, XA, XB, C1, F0 + .05, h - .02, h, m.gallery)
    level(XA, XB, C1, F0, h)
    z = F0 - 7.77
    head = hall.h(1) - .26
    for x0, x1 in ((1.12, 5.42), (5.96, 10.44), (10.97, 15.27)):
        a, b = XA + x0, XA + x1
        span(body, a, b, z - .105, z + .105, h + 2.25, head, m.bluegrey)
        for x in (a, b):
            span(fine, x - .05, x + .05, z - .06, z + .06, h, h + 2.25, m.alu)
        if x1 < 6 or x0 > 10:
            for k in range(3):
                p, q = a + (b - a) * k / 3, a + (b - a) * (k + 1) / 3
                span(body, p + .03, q - .03, z - .012, z + .012, h + .03, h + 2.22, m.clear)
                span(fine, q - .03, q + .03, z - .06, z + .06, h, h + 2.25, m.alu)
            solid(a, b, z - .08, z + .08, h, head)
    for x0, x1 in ((0, 1.12), (5.42, 5.96), (10.44, 10.97), (15.27, 16.4)):
        span(body, XA + x0, XA + x1, z - .16, z + .16, h, head, m.bluegrey)
        solid(XA + x0, XA + x1, z - .16, z + .16, h, head)
    # Hai mảng gạch cạnh lối vào sảnh thang: phù hiệu khoa và sơ đồ phòng.
    for x0, x1, key, tall in ((XA, STAIR[0], 'logo-khoa-co-khi', 1.0), (STAIR[1], XB, 'to-4', 1.0)):
        wall = Side((x0, x1, B0, C0), 'S')
        signs.board(fine, wall, wall.length * .72, .05, h + 1.80, key, height=tall, back=m.white, frame=m.chrome)
    for x in (XA + 1.6, XB - 1.6):
        props.setdefault('chau-cay', []).append([x, C1 + 1.0, 0, 1.1, h])
        solid(x - .25, x + .25, C1 + .75, C1 + 1.25, h, h + 1)
    for x in (-163.2, -152.4):
        lamps.append([x, round(h + 2.9, 2), -78.6, 15, 10, 'fff0d6'])


def front(hall):
    """Bậc thềm ba khoang, trụ gạch, cột mái đón và giàn thép tam giác."""
    m, body = hall.m, hall.body
    for x0, x1 in ((1.07, 5.47), (5.88, 10.52), (10.93, 15.31)):
        a, b = XA + x0, XA + x1
        for k in range(6):
            z = F0 + 2.52 - k * .42
            span(body, a, b, z - .42, z, 0, BASE * (k + 1) / 6, m.step)
        level(a, b, F0, F0 + 2.52, 0, BASE)
        x = (a + b) / 2
        passes.append([[round(x, 3), BASE, F0 - .9], [round(x, 3), BASE, F0], [round(x, 3), 0, F0 + 2.52], [round(x, 3), 0, F0 + 3.4]])
    for x in (.75, 5.67, 10.72, 15.62):
        x += XA
        span(body, x - .18, x + .18, F0, F0 + 2.8, 0, .88, m.facebrick)
        span(body, x - .215, x + .215, F0 - .01, F0 + 2.82, .845, .935, m.step)
        solid(x - .2, x + .2, F0, F0 + 2.8, 0, .94)
    for x in (1.0, 5.6, 10.7, 15.4):
        x += XA
        span(body, x - .19, x + .19, F0 - 3.26, F0 - 2.70, BASE, 4.4, m.bluegrey)
        solid(x - .18, x + .18, F0 - 3.26, F0 - 2.70)
    canopy = Mesh('Khoa Cơ khí · mái đón giàn thép', hall.group)
    for k in range(12):
        a = XA + .42 + k * 1.30
        tube = lambda pts, r: canopy.tube([(x, -z, y) for x, z, y in pts], r, m.canopy, 7)
        z0, z1, z2 = F0 + .56, F0 - 1.88, F0 - 4.30
        sheet(canopy, [(a, z0, 4.87), (a + 1.28, z0, 4.87), (a + 1.28, F0 - 4.28, 5.13), (a, F0 - 4.28, 5.13)], m.canopy)
        for z in (z0, z1, z2):
            tube([(a, z, 4.69), (a + 1.30, z, 4.69)], .043)
        for z, d in ((z0, 2.44), (z1, 2.42)):
            tube([(a, z, 4.82), (a + .65, z - d * .5, 4.30), (a + 1.30, z - d, 4.99)], .041)
            tube([(a + 1.30, z, 4.82), (a + .65, z - d * .5, 4.30), (a, z - d, 4.99)], .041)
        tube([(a, z0, 4.84), (a, F0 - 4.3, 5.11)], .031)
    canopy.finish()
    # Lam trắng và biển khoa trước sảnh lõm.
    top = hall.h(FLOORS)
    for x in FINS:
        x += XA
        span(body, x - .12, x + .12, F0 - 4.34, F0 - 4.0, BASE + 3.45, top, m.whiteband)
    sign = Side((XA, XB, B0, F0 - 3.98), 'S')
    signs.board(hall.fine, sign, 8.2, .10, BASE + 6.12, 'khoa-co-khi', width=8.4, back=m.whiteband, frame=m.alu, lit=True)
    lamps.append([XA + 8.2, 7.4, F0 - 1.6, 13, 10, 'e8f0ff'])


def skin(hall, group):
    """Mặt ngoài hai cánh: trụ xanh xám, mảng gạch dưới cửa sổ, song nhôm, máy lạnh, gờ tầng trắng, lam dọc phía sau."""
    m, kit = hall.m, hall.kit
    facade = Mesh('Khoa Cơ khí · trụ, song cửa và máy lạnh', group)
    for x0, x1 in ((X0, XA), (XB, X1)):
        pitch = (x1 - x0) / 5
        for face, z, out in (('S', F0, 1), ('N', B0, -1)):
            wall = Side((x0, x1, B0, F0), face)
            u = (lambda x: x - x0) if face == 'S' else (lambda x: x1 - x)
            wall.box(facade, 0, x1 - x0, 0, .02, 0, BASE, m.bluegrey)
            for k in range(6):
                c = u(x0 + k * pitch)
                wall.box(facade, c - .235, c + .235, 0, .375, 0, hall.h(FLOORS) - .1, m.bluegrey)
                solid(x0 + k * pitch - .235, x0 + k * pitch + .235, *sorted((z, z + out * .375)), 0, 99)
            for i in range(FLOORS):
                h = hall.h(i)
                wall.box(facade, -.2, x1 - x0 + .2, 0, .59, h - .10, h + .11, m.whiteband)
                for k in range(5):
                    c = u(x0 + (k + .5) * pitch)
                    wall.box(facade, c - pitch / 2 + .235, c + pitch / 2 - .235, 0, .045, h + .14, h + 1.02, m.facebrick)
                    wall.box(facade, c - 1.90, c + 1.90, 0, .22, h + 1.04, h + 1.12, m.whiteband)
                    for q in ((-1.86, 1.86, 2.68, 2.75), (-1.86, -1.79, 1.12, 2.75), (1.79, 1.86, 1.12, 2.75)):
                        wall.box(facade, c + q[0], c + q[1], 0, .07, h + q[2], h + q[3], m.whiteband)
                    if i < 3:
                        for j in range(1, 8):
                            wall.box(facade, c - 1.8, c + 1.8, .12, .14, h + 1.12 + j * .20, h + 1.14 + j * .20, m.alu)
                        for j in range(5):
                            wall.box(facade, c - 1.44 + j * .72, c - 1.415 + j * .72, .10, .16, h + 1.10, h + 2.72, m.alu)
                    if face == 'S' or k % 2 == 0:
                        aircon(kit, facade, wall, c + 1.27, h + .62)
                        wall.box(facade, c + 1.60, c + 1.63, .02, .05, h + 1.0, h + RISE - .1, m.whiteband)
        for k in range(13) if x1 else ():
            x = x0 + .71 + k * (x1 - x0 - 1.38) / 12
            span(facade, x - .04, x + .04, B0 - .48, B0 - .36, 4.9, 13.1, m.alu)
        # Mặt bên quay vào sảnh lõm: mảng gạch dưới dải kính giả tường trong như ảnh.
        inner = Side((x0, x1, B0, F0), 'E' if x1 == XA else 'W')
        for i in range(FLOORS):
            h = hall.h(i)
            for k in range(3):
                z = F0 - 1.95 - 3.16 * k
                if z < C1 + 1.4:
                    continue
                c = (F0 - z) if inner.face == 'E' else (z - B0)
                inner.box(facade, c - 1.28, c + 1.28, 0, .045, h + .14, h + 1.02, m.facebrick)
                inner.box(facade, c - 1.19, c + 1.19, 0, .05, h + 1.27, h + 2.66, kit.pane(.10))
                for d in (-1.19, -.6, 0, .6, 1.19):
                    inner.box(facade, c + d - .025, c + d + .025, .05, .10, h + 1.25, h + 2.68, m.alu)
    facade.finish()


def build(group, kit):
    decor = Decor(kit)
    decor.duct = surface('Ống gió bạc xưởng gỗ', (.56, .58, .60), .35, metal=.6)
    khoa(group, decor)
    views['khoa'] = [-158.27, 1.69, -60.4, -.02, .16]
    views['sanh-co-khi'] = [-157.8, round(BASE + 1.69, 2), -80.2, 0, .02]
    return group
