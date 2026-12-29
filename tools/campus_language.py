"""Viện Phát triển Ngôn ngữ (tòa E5): bảy tầng, có thang máy, văn phòng E5.101 ở tầng trệt.

Địa chỉ phòng E5.101 lấy từ trang ttnn.hcmute.edu.vn; vị trí và khối tích theo ảnh vệ tinh. Chưa có ảnh rõ mặt đứng nên
kính, lam và cách chia phòng là ước lượng; phòng học theo ảnh lớp học trên trang của viện.
"""
import copy
import math

import campus_lifts as lift
import campus_signs as signs
from campus_halls import Hall, finishes
from campus_kit import Side, emissive, lamps, lettering, level, passes, props, sealed, solid, span, views
from campus_mesh import Mesh, surface, tiled
from campus_rooms import Decor, Room, limewash, openwall

RECT = (-194.0, -160.0, 21.0, 36.0)
X0, X1, Z0, Z1 = RECT
C = 23.5  # mép trong hành lang phía bắc
FIRST, RISE, FLOORS = 3.7, 3.5, 7
WELL = (-198.4, X0 - .02, C, 29.7)
SHAFT = (X0 + .2, -191.4, C, 25.7)
LOBBY = (-181.6, -170.4)
PITCH = (X1 - X0) / 9
DOOR = -177.0


class Tower(Hall):
    def h(self, i):
        return round(self.base if i == 0 else FIRST + (i - 1) * self.rise, 3)


def panes(lo, hi):
    """Hai ô kính cao trong mỗi nhịp lam mặt nam."""
    found = []
    for k in range(18):
        a, b = X0 + k * PITCH / 2 + .16, X0 + (k + 1) * PITCH / 2 - .16
        a, b = max(a, lo + .3), min(b, hi - .3)
        if b - a > .8:
            found.append((a, b, .42, 2.78))
    return found


def language(room, face, s, lit):
    """Lớp ngoại ngữ: ghế liền bàn viết xếp vòng cung quanh giáo viên, màn hình, áp phích."""
    m, W, D = room.m, room.W, room.D
    room.ground(m.softfloor)
    room.top(m.ceiling)
    room.panels(3, 3, lit)
    room.cassette(W * .5, D * .5)
    if lit:
        room.lamp(W * .5, D * .28, 15, 9)
        room.lamp(W * .5, D * .74, 14, 9)
    room.on('F', 0, W, 0, room.H, .006, .010, m.navywall)
    room.on('F', W * .5 - 2.3, W * .5 + 2.3, .92, 2.18, .012, .04, m.chrome)
    for a, b in ((-2.26, -.92), (.92, 2.26)):
        room.on('F', W * .5 + a, W * .5 + b, .96, 2.14, .04, .046, m.white)
    room.on('F', W * .5 - .88, W * .5 + .88, .94, 2.16, .04, .09, m.black)
    room.on('F', W * .5 - .84, W * .5 + .84, .99, 2.11, .09, .094, m.tv if lit else m.screen)
    signs.room(room, 'F', W * .5 - 3.2, 1.75, 'logo-truong', height=.8, frame=m.white)
    room.put('ban-gv', W * .5 + 2.9, 1.4, math.pi)
    room.put('ghe-xoay-xanh', W * .5 + 2.9, .8, .3)
    door_v = D - s if face == 'L' else s
    for row, r in enumerate((2.9, 4.1, 5.3)):
        n = 7 + row * 2
        for k in range(n):
            a = math.radians(-62 + 124 * k / (n - 1))
            u, v = W * .5 + r * 1.02 * math.sin(a), 1.2 + r * math.cos(a) * 1.05
            if not (.6 < u < W - .6 and v < D - 1.1) or (abs(v - door_v) < 1.3 and (u < 1.9 if face == 'L' else u > W - 1.9)):
                continue
            room.put('ghe-ban-viet', u, v, -a + room.rng.uniform(-.15, .15))
    for k in range(4):
        signs.room(room, 'B', W * (.2 + .2 * k), 1.75, f'to-{(k + int(room.x0)) % 6}', height=.95, frame=m.white)
    room.put('chau-cay', .45, .5)
    room.put('ke-go', W * .5, D - .25)


def testing(room, face, s, lit):
    """Phòng thi trên máy tính: dãy máy có vách ngăn, bàn giám thị."""
    m, W, D = room.m, room.W, room.D
    room.ground(m.greytile)
    room.top(m.ceiling)
    room.panels(3, 3, lit)
    if lit:
        room.lamp(W * .5, D * .3, 15, 9)
        room.lamp(W * .5, D * .75, 14, 9)
    room.on('F', W * .5 - 1.5, W * .5 + 1.5, 1.0, 2.3, .01, .04, m.white)
    signs.room(room, 'F', W * .5 - 2.4, 1.75, 'logo-truong', height=.8, frame=m.white)
    room.put('ban-gv', W * .5, 1.35, math.pi)
    room.put('ghe-luoi', W * .5, .75, math.pi)
    v = 3.0
    while v < D - 3.0:
        for side in (-1, 1):
            for k in range(4):
                u = W * .5 + side * (1.15 + k * 1.24)
                if not .7 < u < W - .7:
                    continue
                room.put('ban-may', u, v)
                room.put('ghe-xoay-xanh', u, v + .72, room.rng.uniform(-.6, .6))
                room.b(u - .635, u - .605, v - .34, v + .30, .75, 1.22, m.sky)
        v += 1.6


def tower(group, decor):
    m = copy.copy(finishes(decor))
    kit = m.kit
    m.gallery = tiled('Gạch hành lang E5', (.72, .71, .68), 'granite', 1.2, .35)
    m.trim = tiled('Sơn trắng E5', (.86, .87, .87), 'paint', 3.4)
    m.navyfin = surface('Lam xanh dương đậm E5', (.018, .075, .22), .45)
    m.navywall = limewash('Tường xanh lớp ngoại ngữ', (.30, .43, .62))
    m.softfloor = tiled('Sàn vinyl xám xanh lớp ngoại ngữ', (.42, .47, .52), 'concrete', 2.4, .5)
    m.glass = surface('Kính xanh nhạt E5', (.05, .12, .16), .08, opacity=.34, metal=.3, double=True)
    m.strip = emissive('Dải đèn mái đón E5', (.80, .90, 1.0), 2.2)
    white = limewash('Tường trắng hành lang E5', (.88, .885, .87))
    hall = Tower(group, m, 'e5', 'Viện Phát triển Ngôn ngữ', base=.06, rise=RISE, walls=white, lit=.46, seed=11)
    hall.back, hall.bays, hall.capwall, hall.under = m.trim, panes, m.trim, -.05
    hall.rails = ('lan-can-thep', 'lan-can-thep-ngan')
    names = {}
    for n in range(2, 8):
        for k in range(1, 4):
            code = f'E5.{n}0{k}'
            if n <= 4:
                hall.makers[code] = language
                names[code] = ('PHÒNG TIẾNG ANH GIAO TIẾP', 'PHÒNG TIẾNG ANH', 'PHÒNG LUYỆN NGHE NÓI')[(n + k) % 3]
            elif n == 5:
                hall.makers[code] = testing
                names[code] = 'PHÒNG THI TRÊN MÁY TÍNH'
    hall.makers['E5.102'] = testing
    hall.titles = names | {'E5.101': 'VĂN PHÒNG VIỆN PHÁT TRIỂN NGÔN NGỮ', 'E5.102': 'PHÒNG KIỂM TRA ĐẦU VÀO'}
    hall.bright = {'E5.101', 'E5.201', 'E5.303'}
    hall.boards = {'E5.101': 'e5101'}
    body, fine = hall.body, hall.fine
    west, gates = SHAFT[1], []
    front = Side(SHAFT, 'N')
    for i in range(FLOORS):
        h = hall.h(i)
        hall.rise = FIRST - hall.base if i == 0 else RISE
        ceil = h + hall.rise
        if i:
            step = (X1 - west) / 3
            kind = lambda n: 'lab' if n == 5 else 'lop'
            hall.row(i, (west, X1, C, Z1), 'N', [(west + k * step, west + (k + 1) * step, f'E5.{i + 1}0{k + 1}', 'hi' if k % 2 else 'lo', kind(i + 1)) for k in range(3)], building='Viện Phát triển Ngôn ngữ')
            hall.plate(i, X0, X1, Z0, C)
        else:
            hall.row(0, (west, LOBBY[0], C, Z1), 'N', [(west, LOBBY[0], 'E5.102', 'lo', 'lab')], building='Viện Phát triển Ngôn ngữ')
            hall.row(0, (LOBBY[1], X1, C, Z1), 'N', [(LOBBY[1], X1, 'E5.101', 'hi', 'van-phong')], building='Viện Phát triển Ngôn ngữ')
            hall.plate(0, X0, X1, Z0, C)
            hall.plate(0, *LOBBY, C, Z1)
        # Mặt kính phía bắc, hai đầu hồi.
        north = Side(RECT, 'N')
        holes = []
        for k in range(9):
            c = PITCH * (k + .5)
            if i == 0 and abs((X1 - c) - DOOR) < PITCH / 2:
                holes.append((X1 - DOOR - 1.3, X1 - DOOR + 1.3, h, h + 2.6, 'cua'))
            else:
                holes.append((c - PITCH / 2 + .22, c + PITCH / 2 - .22, h + (.10 if i else .35), h + 2.86, 'kinh'))
        openwall(body, m, north, ceil - .28, holes, m.trim, m.wall, thick=.2, base=h - (.3 if i else .05), tall=(h, ceil))
        openwall(body, m, Side((X0, X1, Z0, C), 'E'), ceil - .28, [(.6, 1.9, h + .4, h + 2.8, 'kinh')], m.trim, m.wall, thick=.2, base=h - (.3 if i else .05), tall=(h, ceil))
        openwall(body, m, Side((X0, X1, Z0, C), 'W'), ceil - .28, [(.45, 2.05, h, h + 2.4, 'cua')], m.trim, m.wall, thick=.2, base=h - (.3 if i else .05), tall=(h, ceil))
        passes.append([[X0 + .9, h, 22.25], [X0, h, 22.25], [X0 - .9, h, 22.25]])
        level(X0 - .3, X0 + .3, Z0 + .3, C, h)
        # Buồng thang máy và phòng kỹ thuật phía sau.
        for q in ((SHAFT[0] - .2, west, C, C + .2), (SHAFT[0] - .2, SHAFT[0], C, Z1), (SHAFT[0] - .2, west, Z1 - .2, Z1)):
            span(body, *q, h - .3 if i else 0, ceil - .28, m.wall if q[3] < 24 else m.trim)
        solid(SHAFT[0] - .2, west, C, Z1, h, ceil)
        span(body, X0, west, C, Z1, ceil - .30, ceil - .02, m.trim)
        gates.append(('G' if i == 0 else str(i + 1), 'Sảnh E5' if i == 0 else f'E5 · Tầng {i + 1}', [lift.gate(fine, m, front, front.length / 2, h, sign=i == 0)]))
        hall.tubes(i, [(x, 22.25) for x in (-191.5, -186, -180.5, -175, -169.5, -164)], along='x', high=ceil - .30, every=2)
        # Sàn tháp thang ngoài.
        hall.plate(i, WELL[0], X0, Z0, C)
        if i:
            hall.edge(i, WELL[0], Z0, X0, Z0)
            hall.edge(i, WELL[0], Z0, WELL[0], C)
        if i < FLOORS - 1:
            hall.ustair(i, WELL, 'N', sides=('wall', 'wall', 'wall'), cap=i == FLOORS - 2)
    lift.shaft('Viện Phát triển Ngôn ngữ', gates)
    top = hall.h(FLOORS)
    sealed.append([X0, X1, Z0, Z1, FIRST, top])
    span(body, X0, X1, Z0, Z1, top - .29, top, m.trim)
    solid(X0, X1, Z0, Z1, top - .29, top)
    stairwell(hall, top)
    lobby(hall)
    face(hall, group, top)
    hall.finish()


def stairwell(hall, top):
    m, body, low = hall.m, hall.body, WELL[0]
    for q, face in (((low - .2, low, C, WELL[3] + .2), 'W'), ((low, X0, WELL[3], WELL[3] + .2), 'S')):
        side = Side(q, face)
        slots = [(side.length / 2 - .9, side.length / 2 + .9, i * 3.5 + 2.0, i * 3.5 + 3.3, 'song') for i in range(FLOORS)]
        openwall(body, m, side, top + .4, slots, m.trim, m.wall, thick=.2, blocks=False)
        solid(*q, 0, top)
    span(body, low - .4, X0, Z0 - .4, WELL[3] + .4, top + .4, top + .62, m.trim)
    for z in (Z0 + .12, C - .12):
        span(body, low - .12, low + .12, z - .12, z + .12, 0, top + .4, m.trim)
        solid(low - .12, low + .12, z - .12, z + .12, 0, top)
    level(low, X0, Z0 - .4, C, .06)
    lamps.append([-196.2, 2.7, 22.2, 14, 9, 'fff0d6'])


def lobby(hall):
    """Sảnh trệt: quầy tiếp tân, tường xanh có phù hiệu trường, sofa và giá tài liệu."""
    m, group = hall.m, hall.group
    h = hall.base
    a, b = LOBBY
    openwall(hall.body, m, Side((a, b, C, Z1), 'S'), 3.4, [(.5 + k * 2.1, 2.3 + k * 2.1, .5, 2.95, 'kinh') for k in range(5)], m.trim, m.wall, thick=.2, base=0, tall=(0, 3.4))
    span(hall.body, a, b, C, Z1, 3.10, 3.40, m.trim)
    room = Room(group, m, 'sanh-e5', (a, b, C, Z1 - .2), h, 3.04, 'E')
    W, D = room.W, room.D
    room.top(m.ceiling)
    room.panels(3, 3, True)
    room.lamp(W * .35, D * .5, 18, 10)
    room.lamp(W * .75, D * .5, 16, 10)
    room.on('F', .1, W, 0, 3.0, .006, .05, m.navywall)
    signs.room(room, 'F', W * .5, 1.95, 'vien-ngon-ngu', width=5.2, lit=True)
    signs.room(room, 'F', 1.7, 1.85, 'logo-truong', height=1.0, frame=m.white)
    room.put('quay', W * .5 - 1.22, 2.3)
    room.put('quay', W * .5 + 1.22, 2.3)
    for u in (W * .5 - 1.0, W * .5 + 1.0):
        room.put('ghe-xoay-xanh', u, 1.4, .4)
    room.put('chau-cay', .5, .6, 0, 0, 1.3)
    room.put('chau-cay', W - .5, .6, 0, 0, 1.3)
    for k in range(3):
        room.put('ghe-cho', W - .55, 3.6 + k * 2.3, -math.pi / 2)
    for k in range(2):
        room.put('ban-tron', W * .42, 5.4 + k * 2.6)
        for q in range(3):
            t = q * math.tau / 3 + k
            room.put('ghe-xoay-xanh', W * .42 + .85 * math.cos(t), 5.4 + k * 2.6 + .85 * math.sin(t), t)
    for k in range(4):
        signs.room(room, 'B', W * (.28 + .19 * k), 1.75, f'to-{k}', height=1.05, frame=m.white)
    room.put('ke-go', W * .85, D - .3)
    room.put('tivi', W * .12, 3.4, math.pi / 2)
    room.view('sanh-e5', W * .20, D - 2.0, -.42, -.03)
    room.done()


def face(hall, group, top):
    """Lam dọc xanh đậm, gờ tầng, mái đón có biển viện, biển lớn trên tháp thang."""
    m = hall.m
    mesh = Mesh('Viện Phát triển Ngôn ngữ · lam, gờ và mái đón', group)
    for face_, z, out in (('N', Z0, -1), ('S', Z1, 1)):
        side = Side(RECT, face_)
        for k in range(10):
            u = k * PITCH
            low = 0 if face_ == 'S' or not 4 <= k <= 5 else 3.4
            side.box(mesh, u - .12, u + .12, 0, .55, low, top + 1.2, m.trim if k % 3 == 0 else m.navyfin)
            if low == 0:
                x = side.at(u, 0)[0]
                solid(x - .12, x + .12, *sorted((z, z + out * .55)), 0, 3)
        for i in range(1, FLOORS + 1):
            h = hall.h(i)
            side.box(mesh, 0, side.length, 0, .30, h - .34, h + .04, m.trim)
    for face_ in 'EW':
        side = Side((X0, X1, Z0, Z1), face_)
        for i in range(1, FLOORS + 1):
            side.box(mesh, 0 if face_ == 'E' else 2.6, side.length, 0, .10, hall.h(i) - .24, hall.h(i) + .04, m.trim)
        if face_ == 'E':
            side.box(mesh, 5.6, 9.2, .0, .04, .6, top - .4, m.navyfin)
    for q in ((X0, X1, Z0, Z0 + .2), (X0, X1, Z1 - .2, Z1), (X0, X0 + .2, Z0, Z1), (X1 - .2, X1, Z0, Z1)):
        span(mesh, *q, top, top + 1.2, m.trim)
    span(mesh, X0 + 6, X0 + 15, Z0 + 3, Z1 - 3, top, top + 3.0, m.trim)
    # Mái đón và biển trên lối vào.
    span(mesh, DOOR - 4.2, DOOR + 4.2, Z0 - 3.0, Z0, 3.25, 3.50, m.trim)
    span(mesh, DOOR - 4.2, DOOR + 4.2, Z0 - 3.03, Z0 - 3.0, 3.20, 3.55, m.navyfin)
    span(mesh, DOOR - 3.9, DOOR + 3.9, Z0 - 2.9, Z0 - 2.82, 3.235, 3.25, m.strip)
    for x in (DOOR - 3.9, DOOR + 3.9):
        span(mesh, x - .12, x + .12, Z0 - 2.85, Z0 - 2.61, 0, 3.25, m.trim)
        solid(x - .12, x + .12, Z0 - 2.85, Z0 - 2.61, 0, 3.3)
    north = Side((X0, X1, Z0 - .56, Z1), 'N')
    signs.board(mesh, north, X1 - DOOR, .02, 4.62, 'vien-ngon-ngu', width=8.8, back=m.trim, lit=True)
    tower_side = Side((WELL[0] - .2, X0, C, WELL[3] + .2), 'W')
    signs.board(mesh, tower_side, tower_side.length / 2, .06, top - 1.4, 'logo-truong', height=2.6, back=m.trim, lit=True)
    lettering(group, 'E5', tower_side, tower_side.length / 2, .03, top - 4.0, 2.4, 1.5, m.navyfin, hall.kit.bold)
    lamps.append([DOOR, 3.0, Z0 - 2.0, 18, 11, 'eaf2ff'])
    lamps.append([DOOR, 6.4, Z0 - 3.4, 12, 9, 'eaf2ff'])
    mesh.finish()
    # Lát sân trước.
    walk = Mesh('Sân trước Viện Phát triển Ngôn ngữ', group)
    span(walk, X0 - .4, X1, Z0 - 1.6, Z0, -.03, .045, hall.kit.paver)
    span(walk, DOOR - 4.4, DOOR + 4.4, Z0 - 3.2, Z0 - 1.6, -.03, .045, hall.kit.paver)
    span(walk, X0 - .4, X1 + .4, Z1, Z1 + 1.2, -.03, .045, hall.kit.concrete)
    walk.finish(noShadow=True)
    level(DOOR - 1.4, DOOR + 1.4, Z0 - .4, Z0 + .4, .06)
    passes.append([[DOOR, .06, Z0 + 1.0], [DOOR, .06, Z0 + .1], [DOOR, 0, Z0 - 1.2]])
    for x in (DOOR - 5.4, DOOR + 5.4, X0 + 2, X1 - 2):
        props.setdefault('chau', []).append([x, Z0 - 1.2, 0, 1.1])
        solid(x - .4, x + .4, Z0 - 1.6, Z0 - .8, 0, .9)
    views['vien-ngon-ngu'] = [-185.6, 1.69, 9.4, math.pi - .55, .26]


def build(group, kit):
    tower(group, Decor(kit))
    return group
