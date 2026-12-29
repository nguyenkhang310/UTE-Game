"""Beehive – khu tự học, sáng tạo dưới tòa Trung tâm và hai dãy A2–A5 (bãi giữ xe cũ, mở cửa 16/09/2023).

Phần khu Debut Center chép theo ảnh khai trương: vách kệ tổ ong gỗ có ô vàng, biển LED đen chữ cam, ghế hộp gấp khúc,
cột xám chân vàng, ống chữa cháy đỏ, vòng đèn lục giác. Lối xuống nằm cạnh vế thang lên trong bốn buồng thang sát tháp,
theo ảnh 20261130_172023. Vị trí thư viện số, CISAT và các phòng học xếp theo mô tả của trường nên là ước lượng.
"""
import copy
import math

import campus_signs as signs
from campus_furniture import FOOT
from campus_halls import Hall, finishes
from campus_kit import Side, emissive, lamps, level, pits, sealed, solid, span, views
from campus_lifts import gate
from campus_lounge import CEILING
from campus_mesh import Mesh, surface
from campus_rooms import Room, glassdoor, limewash, openwall, pattern
from campus_wings import BASE, EDGE, RISE, STAIR, hexes

FLOOR = round(BASE - RISE, 3)
EAST, SOUTH, NORTH, STRIP = 49.2, -45.95, -85.65, -76.6
CORE = (-5.4, 5.4, -66.0, -61.15)  # lõi thang máy, thẳng với lõi ở sảnh
WELLS = ((-58.1, -51.6), (-80.9, -74.4))
PITS = ((-49.4, -12.3, -85.8, -45.8), (12.3, 49.4, -85.8, -45.8), (-12.3, 12.3, -74.6, -48.5))
COLUMNS = (19.4, 26.2, 33.0, 39.8, 46.2)
ROWS = (-49.4, -58.1, -66.3, -74.6)


def palette(m):
    m = copy.copy(finishes(m))
    m.hexfloor = hexes('Gạch lục giác vân gỗ Beehive', (.535, .465, .375), (.33, .285, .23), .56, .45)
    m.soffit = limewash('Trần bê tông sơn trắng Beehive', (.80, .805, .80))
    m.oakboard = pattern('Gỗ sồi vách Beehive', (.655, .50, .335), 2.4, .5, cols=2, rows=6, seam=(.40, .27, .16), width=.006, vary=.04, cloud=.12)
    m.sun = surface('Nội thất · tấm vàng tổ ong', (.80, .62, .010), .5)
    m.sprinkler = surface('Nội thất · ống chữa cháy đỏ', (.36, .014, .014), .5)
    m.halo = emissive('Vòng đèn lục giác', (.96, .98, 1.0), 2.6)
    m.moon = emissive('Ánh trời đêm qua cửa sổ hầm', (.10, .17, .26), .55)
    m.dim = limewash('Tường xám nhạt Beehive', (.74, .755, .76))
    return m


def comb(room, u, v, h, r, mat, deep, *, wall=.026, fill=None):
    """Một ô lục giác nằm dọc trục u, cạnh trên dưới nằm ngang như vách kệ trong ảnh."""
    point = lambda k, q, d: (u + q * math.cos(k * math.pi / 3), v + d, h + q * math.sin(k * math.pi / 3))
    for k in range(6):
        room.poly([point(k, r - wall, -deep / 2), point(k + 1, r - wall, -deep / 2), point(k + 1, r - wall, deep / 2), point(k, r - wall, deep / 2)], mat)
        for d, turn in ((deep / 2, 1), (-deep / 2, -1)):
            ring = [point(k, r - wall, d), point(k + 1, r - wall, d), point(k + 1, r, d), point(k, r, d)]
            room.poly(ring, mat, both=True)
    if fill:
        room.poly([point(k, r - wall, 0) for k in range(6)], fill)


def halo(room, u, v, h, r, m):
    """Vòng đèn LED lục giác khung gỗ treo dưới trần."""
    for k in range(6):
        a, b = k * math.pi / 3, (k + 1) * math.pi / 3
        P = lambda t, q, y: (u + q * math.cos(t), v + q * math.sin(t), y)
        room.poly([P(a, r, h), P(b, r, h), P(b, r - .11, h), P(a, r - .11, h)], m.halo)
        room.poly([P(a, r, h), P(b, r, h), P(b, r, h + .12), P(a, r, h + .12)], m.oakboard)
        room.poly([P(a, r - .11, h), P(b, r - .11, h), P(b, r - .11, h + .12), P(a, r - .11, h + .12)], m.oakboard)
        if k % 2 == 0:
            room.t([P(a, r - .05, h + .12), P(a, r - .05, CEILING)], .006, m.iron, 3)


def plate(room, u, v, h, r, tall, m):
    ring = [(u + r * math.cos(k * math.pi / 3), v + r * math.sin(k * math.pi / 3)) for k in range(6)]
    room.poly([(a, b, h) for a, b in ring], m.oakboard)
    for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]):
        room.poly([(a, b, h), (c, d, h), (c, d, h + tall), (a, b, h + tall)], m.oakboard)


def ceiling(room, holes=()):
    """Trần bê tông trắng, dầm theo lưới cột, ống chữa cháy đỏ và đầu phun."""
    m = room.m
    cuts = sorted({room.z0, room.z1, *(z for a, b, c, d in holes for z in (c, d))})
    for za, zb in zip(cuts, cuts[1:]):
        spans, mid = [(room.x0, room.x1)], (za + zb) / 2
        for a, b, c, d in holes:
            if c < mid < d:
                spans = [piece for x0, x1 in spans for piece in ((x0, min(x1, a)), (max(x0, b), x1)) if piece[1] - piece[0] > .02]
        for x0, x1 in spans:
            span(room.mesh, x0, x1, za, zb, FLOOR + CEILING, FLOOR + CEILING + .03, m.soffit)


def beams(room, xs, zs, x0, x1, z0, z1):
    m, top = room.m, FLOOR + CEILING
    for z in zs:
        span(room.mesh, x0, x1, z - .17, z + .17, top - .30, top, m.soffit)
    for x in xs:
        span(room.mesh, x - .15, x + .15, z0, z1, top - .22, top, m.soffit)
    for z in (zs[0] + 2.6, zs[1] + 2.9, zs[2] + 2.9):
        if not z0 < z < z1:
            continue
        room.mesh.tube([(x0 + .1, -z, top - .46), (x1 - .1, -z, top - .46)], .062, m.sprinkler, 8)
        for x in [x0 + 1.7 + k * 3.4 for k in range(int((x1 - x0 - 1) / 3.4))]:
            a, b = max(z0 + .3, z - 2.7), min(z1 - .3, z + 2.7)
            room.mesh.tube([(x, -a, top - .40), (x, -b, top - .40)], .026, m.sprinkler, 6)
            for q in (a + .1, b - .1):
                room.mesh.tube([(x, -q, top - .40), (x, -q, top - .52)], .012, m.chrome, 5)


def column(x, z, kind='cot-xam'):
    from campus_kit import props
    props.setdefault(kind, []).append([round(x, 2), round(z, 2), 0, 1, FLOOR])
    r = .42 if kind == 'cot-xam' else 1.0
    solid(x - .42, x + .42, z - .42, z + .42, FLOOR, FLOOR + 3.6)
    if kind == 'cot-ong':
        solid(x - .74, x + .74, z - .74, z + .74, FLOOR, FLOOR + .47)
        solid(x - r, x + r, z - .42, z + .42, FLOOR, FLOOR + .47)
        solid(x - .42, x + .42, z - r, z + r, FLOOR, FLOOR + .47)


def zigzag(room, u, v, turn=0.0):
    """Ghế hộp gấp khúc và một bàn lục giác đứng trong góc gấp."""
    room.put('ghe-ong', u, v, turn)
    c, s = math.cos(turn), math.sin(turn)
    for a, b, half in ((0, 0, .46), (-1.27, .52, .52), (1.06, .40, .42), (-.45, .1, .4), (.45, .1, .4)):
        p, q = u + a * c + b * s, v - a * s + b * c
        room.block(p - half, p + half, q - half, q + half, 0, .47)
    p, q = u + -.1 * c + -.95 * s, v + .1 * s - .95 * c
    room.put('ban-ong', p, q)


def windows(room, face, start, stop):
    """Hàng cửa sổ sát trần, bên ngoài là mặt đất."""
    m, s = room.m, start
    while s < stop:
        room.on(face, s - .80, s + .80, 2.57, 3.27, .012, .02, m.moon)
        for a, b, c, d in ((-.86, .86, 2.51, 2.57), (-.86, .86, 3.27, 3.33), (-.86, -.80, 2.57, 3.27), (.80, .86, 2.57, 3.27), (-.02, .02, 2.57, 3.27)):
            room.on(face, s + a, s + b, c, d, 0, .05, m.kit.frame)
        s += 4.9


def glasswall(room_mesh, m, side, u0, u1, doors, *, sign=None):
    """Vách kính khung đen cao 2,9 m, phía trên là vách thạch cao; `doors` là tâm các cửa mở sẵn rộng 1,5 m."""
    h = FLOOR
    cuts = [u0, *(v for d in doors for v in (d - .75, d + .75)), u1]
    for a, b in zip(cuts[::2], cuts[1::2]):
        n = max(1, round((b - a) / 1.45))
        side.box(room_mesh, a, b, -.012, .012, h + .32, h + 2.55, m.glass)
        side.box(room_mesh, a, b, -.03, .03, h, h + .32, m.sun)
        for k in range(n + 1):
            u = a + (b - a) * k / n
            side.box(room_mesh, u - .025, u + .025, -.04, .04, h, h + 2.62, m.kit.frame)
        for y in (.32, 1.05):
            side.box(room_mesh, a, b, -.035, .035, h + y, h + y + .045, m.kit.frame)
        side.block(a, b, -.08, .08, h, h + 3.6)
    side.box(room_mesh, u0, u1, -.05, .05, h + 2.55, h + CEILING, m.dim)
    for d in doors:
        for s in (-1, 1):  # cánh kính mở vuông góc vào trong
            side.box(room_mesh, d + s * .75 - .02, d + s * .75 + .02, -.78, -.04, h + .06, h + 2.45, m.glass)
            side.box(room_mesh, d + s * .75 - .03, d + s * .75 + .03, -.80, -.76, h + .02, h + 2.5, m.kit.frame)
    if sign:
        key, u, wide = sign
        signs.board(room_mesh, side, u, .08, h + 3.02, key, width=wide, lit=True, back=m.black)


def stairs(group, m):
    """Tường quanh bốn buồng thang và biển BEEHIVE treo cạnh vế xuống."""
    mesh = Mesh('Beehive · tường buồng thang', group)
    top = BASE - .02
    for s in (-1, 1):
        X = lambda a, b: tuple(sorted((s * a, s * b)))
        for (z0, z1), back in zip(WELLS, (WELLS[0][1], WELLS[1][0])):
            for x in (EDGE, STAIR):
                span(mesh, *X(x - .07, x + .07), z0, z1, FLOOR, top, m.wall)
                solid(*X(x - .07, x + .07), z0, z1, FLOOR, top)
            span(mesh, *X(EDGE, STAIR), back - .07, back + .07, FLOOR, top, m.wall)
            solid(*X(EDGE, STAIR), back - .07, back + .07, FLOOR, top)
            # Biển treo: mặt đen, tổ ong cam, chữ hai mặt.
            front, out = (z0, -1) if back == z1 else (z1, 1)
            x, z = s * 13.72, front + out * .55
            for face in 'NS':
                board = Side((x - .24, x + .24, z - .02, z + .02), face)
                signs.board(mesh, board, .24, .012, BASE + 2.52, 'beehive', width=.48, lit=True, back=m.black if face == 'N' else None)
            for d in (-.14, .14):
                span(mesh, x + d - .008, x + d + .008, z - .008, z + .008, BASE + 2.78, BASE + 3.56, m.black)
    mesh.finish(noShadow=True)


def shell(group, m):
    """Vỏ hầm: tường chắn đất và tường lõi thang máy."""
    mesh = Mesh('Beehive · tường hầm', group)
    top = FLOOR + CEILING + .03
    def wall(x0, x1, z0, z1, mat=None):
        span(mesh, x0, x1, z0, z1, FLOOR - .05, top, mat or m.wall)
        solid(x0, x1, z0, z1, FLOOR, top)
    for s in (-1, 1):
        X = lambda a, b: tuple(sorted((s * a, s * b)))
        wall(*X(EAST, 49.4), -85.8, -45.8)
        wall(*X(STAIR, EAST), SOUTH, -45.8)
        wall(*X(EDGE - .1, STAIR), WELLS[0][1] + .07, WELLS[0][1] + .25)
        # Tường giữa phần dưới tháp và hai cánh, chừa hai lối rộng.
        for z0, z1 in ((-74.6, -73.0), (-66.9, -65.7), (-58.7, -51.4)):
            wall(*X(EDGE - .15, EDGE + .15), z0, z1, m.dim)
    wall(-12.2, 12.2, -48.6, -48.45)
    wall(-12.2, 12.2, -74.75, -74.6)
    for x0, x1, z0, z1 in ((CORE[0], CORE[1], CORE[3] - .12, CORE[3]), (CORE[0], CORE[1], CORE[2], CORE[2] + .12), (CORE[0], CORE[0] + .12, CORE[2], CORE[3]), (CORE[1] - .12, CORE[1], CORE[2], CORE[3])):
        span(mesh, x0, x1, z0, z1, FLOOR, top, m.oakboard)
    solid(*CORE, FLOOR, top)
    mesh.finish(noShadow=True)


def floors(room, holes=()):
    room.ground(room.m.hexfloor)
    ceiling(room, holes)


def east(group, m):
    """Debut Center và khu tự học mở."""
    room = Room(group, m, 'ham-dong', (EDGE + .15, EAST, STRIP, SOUTH), FLOOR, CEILING)
    U, V = (lambda x: x - room.x0), (lambda z: z - room.z0)
    floors(room, [(EDGE, STAIR, *w) for w in WELLS])
    beams(room, COLUMNS, ROWS, STAIR + .1, EAST, STRIP, SOUTH)
    for x in COLUMNS:
        for z in ROWS:
            column(x, z, 'cot-ong' if (x, z) in ((19.4, -58.1), (39.8, -66.3), (33.0, -49.4), (46.2, -58.1)) else 'cot-xam')
    # Vách kệ tổ ong giữa hai cột, biển LED hai mặt phía trên.
    a, b, z = U(20.0), U(32.45), V(-58.1)
    r = .335
    step, tall = 1.5 * r, math.sqrt(3) * r
    count = int((b - a - .5) / step)
    filled = {(1, 0), (5, 2), (6, 1), (5, 0), (8, 0), (11, 2), (12, 1), (15, 2), (18, 1), (20, 0), (21, 2)}
    for k in range(count):
        for q in range(4 - k % 2):
            comb(room, a + .42 + k * step, z, .42 + (q + (k % 2) * .5) * tall, r, m.oakboard, .34, fill=m.sun if (k, q) in filled else None)
    room.b(a, b, z - .19, z + .19, .02, .10, m.oakboard)
    room.b(a, b, z - .20, z + .20, 2.50, 2.54, m.oakboard)
    room.b(a, b, z - .10, z + .10, 2.54, 3.08, m.black)
    room.block(a, b, z - .20, z + .20, 0, 3.1)
    for face, d in (('S', 1), ('N', -1)):
        side = Side((room.x0 + a, room.x0 + b, room.z0 + z - .10, room.z0 + z + .10), face)
        for u in ((b - a) * .27, (b - a) * .74):
            signs.board(room.mesh, side, u, .012, FLOOR + 2.81, 'debut', width=5.2, lit=True)
    for x, zz, turn in ((23.4, -54.6, .15), (28.4, -53.4, -.35), (24.2, -50.4, math.pi - .2), (37.4, -54.8, .5), (41.6, -52.2, -.2), (37.0, -50.2, math.pi + .3), (43.8, -62.6, .1), (37.0, -62.4, math.pi / 2)):
        zigzag(room, U(x), V(zz), turn)
    # Khu tự học phía bắc vách kệ: bàn dài, ghế, quầy vàng có ổ cắm.
    for x in (22.0, 25.6, 29.2, 32.8):
        for zz in (-71.6, -68.9, -63.2):
            room.put('ban-doc', U(x), V(zz))
            for du in (-.45, .45):
                room.put('ghe-tua', U(x + du), V(zz) + .72, room.rng.uniform(-.25, .25))
                room.put('ghe-tua', U(x + du), V(zz) - .72, math.pi + room.rng.uniform(-.25, .25))
    for x in (39.0, 43.4):
        room.b(U(x) - 1.6, U(x) + 1.6, V(-71.2) - .32, V(-71.2) + .32, 0, .98, m.sun, True)
        room.b(U(x) - 1.66, U(x) + 1.66, V(-71.2) - .40, V(-71.2) + .40, .98, 1.03, m.oakboard)
        for k in range(4):
            for turn, d in ((0, .72), (math.pi, -.72)):
                room.put('ghe-bar', U(x) - 1.2 + k * .8, V(-71.2) + d, turn, h=0)
    # Sân khấu nhỏ và màn hình cuối phòng.
    room.b(U(46.4), U(49.2), V(-56.4), V(-48.4), 0, .16, m.oakboard, True)
    room.on('R', V(-55.0), V(-49.8), .9, 3.1, 0, .06, m.black)
    room.on('R', V(-54.85), V(-49.95), 1.0, 3.0, .06, .066, m.tv)
    windows(room, 'B', 3.4, room.W - 4.6)
    for s, key in ((9.4, 'ap-phich-0'), (14.6, 'ap-phich-1'), (24.2, 'ap-phich-2')):
        signs.room(room, 'B', s, 1.65, key, width=.85, frame=m.chrome)
    for x, zz in ((48.6, -46.6), (16.1, -46.7), (48.6, -75.9), (34.0, -75.9)):
        room.put('chau-cay', U(x), V(zz))
    room.put('dieu-hoa-dung', U(48.8), V(-63.2), math.pi / 2)
    room.put('dieu-hoa-dung', U(15.9), V(-50.4), -math.pi / 2)
    room.put('thung-phan-loai', U(17.6), V(-46.5), 0)
    room.put('may-ban-nuoc', U(16.0), V(-72.2), -math.pi / 2)
    lights(room, [(22.8, -62.4), (29.6, -70.2), (36.4, -58.6), (43.0, -66.4), (29.6, -54.2), (39.6, -51.6), (22.6, -52.4)], U, V, off=(43.0,))
    room.view('beehive', U(17.6), V(-54.0), -1.75, -.05)
    room.done()


def lights(room, spots, U, V, off=()):
    m = room.m
    for k, (x, z) in enumerate(spots):
        on = x not in off
        halo(room, U(x), V(z), 2.86, .62, m)
        plate(room, U(x) + .95, V(z) - .55, 3.05, .62, .30, m)
        if k % 2:
            plate(room, U(x) - .85, V(z) + .75, 3.16, .46, .24, m)
        if on:
            lamps.append([round(x, 2), round(FLOOR + 2.55, 2), round(z, 2), 19, 11.5, 'ffe9c8' if k % 3 == 0 else 'f1f5ff', 1])


def west(group, m):
    """Thư viện số sau vách kính, trung tâm CISAT và lối nối."""
    room = Room(group, m, 'ham-tay', (-EAST, -EDGE - .15, STRIP, SOUTH), FLOOR, CEILING)
    U, V = (lambda x: x - room.x0), (lambda z: z - room.z0)
    floors(room, [(-STAIR, -EDGE, *w) for w in WELLS])
    xs = tuple(-x for x in COLUMNS[::-1])
    beams(room, xs, ROWS, -EAST, -STAIR - .1, STRIP, SOUTH)
    split = -29.6
    for x in xs:
        for z in ROWS:
            column(x, z, 'cot-ong' if (x, z) in ((-19.4, -66.3), (-26.2, -66.3)) else 'cot-xam')
    glass = Side((split - .05, split + .05, STRIP, SOUTH), 'E')
    glasswall(room.mesh, m, glass, 0, SOUTH - STRIP, [SOUTH + 62.2], sign=('thu-vien-so', SOUTH + 62.2, 5.4))
    # Kệ sách dọc tường tây và giữa phòng, bàn đọc dài, máy tra cứu.
    for k in range(7):
        room.put('ke-sach', .34, 3.0 + k * 3.35, -math.pi / 2)
    for x in (-45.4, -42.6):
        for z in (-73.6, -70.4, -54.2, -51.0):
            room.put('ke-sach', U(x), V(z), math.pi / 2)
    for x in (-36.6,):
        for z in (-72.0, -69.0, -63.4, -60.6, -54.6, -51.8):
            room.put('ban-doc', U(x), V(z), 0)
            for du in (-.45, .45):
                room.put('ghe-tua', U(x + du), V(z) + .72, room.rng.uniform(-.2, .2))
                room.put('ghe-tua', U(x + du), V(z) - .72, math.pi + room.rng.uniform(-.2, .2))
    for k in range(4):
        room.put('ban-may', U(-32.0), V(-74.4) + k * 1.9, math.pi / 2)
        room.put('ghe-luoi', U(-32.0) + .66, V(-74.4) + k * 1.9, math.pi / 2 + room.rng.uniform(-.3, .3))
    for a in range(5):
        kind = ('sofa-vang', 'sofa-xanh', 'sofa-la')[a % 3]
        room.put(kind, U(-40.6), V(-62.4), a * math.pi / 6 - math.pi / 3, block=False)
    room.block(U(-42.4), U(-38.8), V(-62.4) + .75, V(-62.4) + 1.9, 0, .9)
    room.put('ban-tron', U(-40.6), V(-62.2))
    room.put('quay', U(-32.0), V(-57.0), math.pi / 2)
    room.put('ghe-luoi', U(-32.6), V(-57.0), -math.pi / 2)
    signs.room(room, 'L', room.D - V(-61.0), 2.42, 'sach-0', width=2.6, d=.02)
    windows(room, 'B', 4.0, room.W - 5.0)
    windows(room, 'L', 4.0, room.D - 3.0)
    # CISAT: phòng kính góc đông nam của cánh tây.
    face = Side((-29.4, -15.6, -58.45, -58.35), 'N')
    glasswall(room.mesh, m, face, 0, 13.8, [6.9], sign=('cisat', 6.9, 4.6))
    span(room.mesh, -15.65, -15.55, -58.4, SOUTH, FLOOR, FLOOR + CEILING, m.dim)
    solid(-15.65, -15.55, -58.4, SOUTH, FLOOR, FLOOR + 3.6)
    for x in (-26.4, -23.0, -19.6):
        for z in (-54.4, -51.6):
            room.put('ban-may', U(x), V(z))
            room.put('ghe-luoi', U(x), V(z) + .66, room.rng.uniform(-.4, .4))
    room.put('ban-hop', U(-20.6), V(-47.9))
    for k in range(3):
        room.put('ghe-tua', U(-21.4 + k * .8), V(-47.9) - .95, math.pi)
    room.put('tivi', U(-28.6), V(-50.0), -math.pi / 2)
    room.put('tu-go', U(-16.9), V(-57.9), math.pi)
    for x, z, turn in ((-21.0, -62.0, .2), (-24.6, -71.6, -.3), (-19.4, -71.4, math.pi / 2)):
        zigzag(room, U(x), V(z), turn)
    room.put('may-ban-nuoc', U(-16.0), V(-72.2), math.pi / 2)
    for x, z in ((-16.0, -75.8), (-28.9, -75.9), (-48.4, -46.7)):
        room.put('chau-cay', U(x), V(z))
    lights(room, [(-22.8, -62.0), (-22.8, -70.2), (-36.4, -66.6), (-36.4, -57.6), (-43.2, -58.6), (-36.4, -49.6), (-22.4, -52.6)], U, V, off=(-43.2,))
    room.view('thu-vien-so', U(-30.8), V(-62.0), 1.35, -.05)
    room.done()


def centre(group, m):
    """Sảnh thang máy, góc sẻ chia và quầy quà lưu niệm."""
    room = Room(group, m, 'ham-giua', (-EDGE + .15, EDGE - .15, -74.6, -48.6), FLOOR, CEILING)
    U, V = (lambda x: x - room.x0), (lambda z: z - room.z0)
    floors(room)
    beams(room, (-8.6, 8.6), (-54.4, -60.4, -69.6), room.x0, room.x1, room.z0, room.z1)
    for s in (-1, 1):  # nền liền qua hai lối nối với hai cánh
        lo, hi = sorted((s * (EDGE - .2), s * (EDGE + .2)))
        span(room.mesh, lo, hi, -73.0, -58.7, FLOOR - .03, FLOOR + .001, m.hexfloor)
        span(room.mesh, lo, hi, -73.0, -58.7, FLOOR + CEILING - .02, FLOOR + CEILING + .03, m.soffit)
        level(lo, hi, -73.0, -58.7, FLOOR)
    face = Side(CORE, 'S')
    for k, x in enumerate((-2.51, 0, 2.51)):
        gate(room.mesh, m, face, 5.4 + x, FLOOR, sign=k == 1)
    for z, kind in ((-54.4, 'cot-ong'), (-69.6, 'cot-xam')):
        for s in (-1, 1):
            column(s * 8.6, z, kind)
    # Góc sẻ chia: thảm, ghế sofa cong, kệ sách trao đổi.
    room.b(U(-3.6), U(3.6), V(-56.4), V(-50.2), .002, .012, m.carpet)
    for k in range(8):
        kind = ('sofa-vang', 'sofa-xanh', 'sofa-la', 'sofa-xanh')[k % 4]
        a = k * math.pi / 6 + (math.pi / 3 if k < 4 else math.pi)
        room.put(kind, U(0), V(-53.2), a, block=False)
    room.put('ban-tron', U(0), V(-53.2))
    for u0, u1, v0, v1 in ((-1.9, -.9, -54.4, -52.0), (.9, 1.9, -54.4, -52.0)):
        room.block(U(u0), U(u1), V(v0), V(v1), 0, .5)
    for x in (-9.6, -6.4, 6.4, 9.6):
        room.put('ke-sach', U(x), V(-48.95), 0)
    signs.room(room, 'B', room.W / 2, 2.35, 'goc-se-chia', width=4.4, lit=True, d=.05, frame=m.black)
    for s, key in ((3.2, 'ap-phich-3'), (room.W - 3.2, 'ap-phich-1')):
        signs.room(room, 'B', s, 2.75, key, width=.62)
    # Quầy quà lưu niệm sau lõi thang máy.
    signs.room(room, 'F', room.W / 2, 2.62, 'gift', width=3.6, lit=True, d=.05, frame=m.black)
    room.put('quay', U(0), V(-71.2), math.pi)
    room.put('ghe-luoi', U(0), V(-72.0), math.pi)
    for x in (-5.6, -3.4, 3.4, 5.6):
        room.put('ke-go', U(x), V(-74.25), math.pi)
        for h in (.42, .78, 1.14):
            signs.strip(room, U(x) - .78, U(x) + .78, V(-74.25) + .235, h, .26, f'ke-{int(h * 10 + x) % 6}', 1)
    room.put('tu-kinh', U(-8.2), V(-73.9), math.pi)
    room.put('tu-kinh', U(8.2), V(-73.9), math.pi)
    room.put('thung-phan-loai', U(-11.4), V(-57.6), -math.pi / 2)
    room.put('chau-cay', U(-6.0), V(-60.6))
    room.put('chau-cay', U(6.0), V(-60.6))
    signs.room(room, 'L', room.D - V(-57.4), 2.75, 'exit', width=.5, lit=True)
    lights(room, [(0, -57.6), (-8.4, -62.6), (8.4, -62.6), (0, -70.0), (-6.2, -52.6), (6.2, -52.6)], U, V, off=(-6.2,))
    room.view('goc-se-chia', U(0), V(-58.6), math.pi, -.06)
    room.done()


def classes(group, m):
    """Dãy phòng học dọc tường bắc."""
    hall = Hall(group, m, 'beehive', 'Beehive', base=FLOOR, rise=RISE, walls=m.dim, lit=.45, seed=5)
    hall.under, hall.clear = FLOOR - .05, CEILING - .06
    # Ô cửa sổ sát trần trùng với hàng cửa sổ chân tường ngoài.
    marks = [s * (EDGE + 1.6 + 4.9 * k) for s in (-1, 1) for k in range(9)]
    hall.bays = lambda lo, hi: [(max(lo + .3, x - .8), min(hi - .3, x + .8), 2.57, 3.27) for x in marks if lo + .6 < x < hi - .6]
    names = iter(range(1, 8))
    hall.titles = {'BEEHIVE ĐOÀN HỘI': 'VĂN PHÒNG ĐOÀN – HỘI'}
    for s in (-1, 1):
        lo, hi = sorted((s * (STAIR + .07), s * EAST))
        step, rooms = (hi - lo) / 4, []
        for k in range(4):
            office = s < 0 and k == 3
            code = 'BEEHIVE ĐOÀN HỘI' if office else f'BEEHIVE {next(names)}'
            rooms.append((round(lo + k * step, 3), round(lo + (k + 1) * step, 3), code, 'out' if office else ('lo' if k % 2 else 'hi'), 'van-phong' if office else 'lop'))
        hall.row(0, (lo, hi, NORTH - .15, STRIP), 'S', rooms, building='Beehive', floor_name=-1)
        span(hall.fine, lo, hi, NORTH - .13, NORTH - .11, FLOOR + 2.4, FLOOR + 3.4, m.moon)
        side = Side((lo, hi, NORTH, STRIP), 'S')
        side.box(hall.body, 0, hi - lo, -.2, 0, FLOOR + RISE - .29, FLOOR + CEILING + .03, m.dim)
        for k in range(4):
            signs.board(hall.fine, side, (k + .5) * step, .03, FLOOR + 1.62, f'ap-phich-{k}', width=.62)
        for x in [s * v for v in (21.4, 29.8, 38.2, 46.6)]:
            from campus_kit import props
            props.setdefault('ghe-cho', []).append([round(x, 2), round(STRIP + .42, 2), math.pi, 1, FLOOR])
            solid(x - 1.05, x + 1.05, STRIP, STRIP + .7, FLOOR, FLOOR + .9)
    hall.finish()


def build(group, m):
    m = palette(m)
    pits.extend([[*box, FLOOR] for box in PITS])
    sealed.append([-49.4, 49.4, -85.8, -45.8, FLOOR - .1, 1.28])
    shell(group, m)
    stairs(group, m)
    east(group, m)
    west(group, m)
    centre(group, m)
    classes(group, m)
    return group
