"""Khu A thật và quãng nối từ sau tòa Trung tâm: Hội trường, sân nhỏ, sàn tầng 2, vành ba
tầng phòng học, hai dãy Tây và Đông, Khu D năm tầng.

Kích thước đo trên ảnh vệ tinh theo hệ tọa độ khuôn viên. Tên và vị trí phòng tầng trệt, tầng 3
chép theo hai bảng sơ đồ treo trong Khu A; tầng 2 chưa có ảnh sơ đồ nên lấy theo tầng trệt.
Hai dãy Tây, Đông hẹp hơn thật khoảng một phần ba vì đường hai bên của bản đồ nằm gần hơn.
"""
import copy
import math

from campus_halls import OPPOSITE, Hall, finishes, rib
from campus_kit import Side, badge, colliders, emissive, lamps, lettering, level, place, props, rng, sheet, solid, sounds, span, views
from campus_mesh import Mesh, surface, tiled
from campus_rooms import Decor, Room, limewash, openwall, pattern

# Vành Khu A: hành lang ngoài, dãy phòng, hành lang trong, sân giữa.
W0, W1, W2, W3 = -18.5, -16.2, -6.4, -4.0
E0, E1, E2, E3 = 11.0, 13.4, 23.2, 25.5
BACK, REAR, YARD_N, YARD_S, FRONT = -250.0, -243.0, -239.0, -182.0, -173.5
WELL = (-.7, 7.7, -249.4, -241.5)
STAIR_W, STAIR_E = (-10.6, -6.8, -173.5, -168.0), (13.8, 17.6, -173.5, -168.0)
COURT = (-4.0, 11.0, -173.5, -160.0)
MAIN, NOSE, NECK = (-18.6, 25.6, -149.6, -124.6), (-8.6, 15.4, -124.6, -116.2), (-8.6, 15.4, -157.0, -149.6)
WELLS = [(-13.2, -10.2, -155.4, -151.4), (17.0, 20.0, -155.4, -151.4)]
WEST, EAST = (-52.5, -31.0, -178.0, -144.0), (26.0, 50.5, -178.0, -154.0)


def grand_stair(hall, i, last):
    """Thang ba vế cuối sân giữa: một vế lên giữa, hai vế rẽ ngược ra hai bên."""
    side = Side(WELL, 'S')
    h0, h1 = hall.h(i), hall.h(i + 1)
    mid, run, deep = (h0 + h1) / 2, 5.4, 7.9
    m = hall.m
    hall.flight(side, 2.6, 5.8, 0, -run, h0, mid, m.darkstep)
    for u0, u1 in ((0, 2.4), (6.0, 8.4)):
        hall.flight(side, u0, u1, -run, 0, mid, h1, m.darkstep)
    side.box(hall.body, 0, 8.4, -deep, -run, mid - .2, mid, m.darkstep)
    (xa, za), (xb, zb) = side.at(0, -deep), side.at(8.4, -run)
    level(min(xa, xb), max(xa, xb), min(za, zb), max(za, zb), mid)
    side.block(.1, 8.3, -deep, -run, h0, mid - .2)
    for u in (2.5, 5.9):
        side.block(u - .1, u + .1, -run, 0, h0, h1 + 1.0)
        hall.handrail(side, u, 0, -run, h0, mid)
        hall.handrail(side, u, -run, 0, mid, h1)
    for u in (0, 8.4):
        side.block(u - .05, u + .05, -deep, 0, h0, h1 + 1.0)
        hall.handrail(side, u, -run, 0, mid, h1)
    if last:
        p, q = side.at(2.6, 0), side.at(5.8, 0)
        hall.fascia(i + 1, *p, *q, up=.12)
        hall.rail(h1, *p, *q)


def ring_roof(m, group, outer, inner, eave, rise, monitors):
    """Mái tôn xanh ngọc khép vòng quanh sân, có dải mái chồng thông gió trên hai cánh."""
    mesh = Mesh('Khu A · mái tôn xanh ngọc', group)
    (a0, a1, b0, b1), (c0, c1, d0, d1) = outer, inner
    ridge = ((a0 + c0) / 2, (a1 + c1) / 2, (b0 + d0) / 2, (b1 + d1) / 2)
    corner = lambda r, h: [(r[0], r[2], h), (r[1], r[2], h), (r[1], r[3], h), (r[0], r[3], h)]
    out, top, into = corner(outer, eave), corner(ridge, eave + rise), corner(inner, eave)
    for k in range(4):
        j = (k + 1) % 4
        mat = rib(m, 'z' if k % 2 == 0 else 'x')
        for quad in ((out[j], out[k], top[k], top[j]), (top[j], top[k], into[k], into[j])):
            sheet(mesh, list(quad), mat)
            sheet(mesh, [(x, z, h - .07) for x, z, h in quad][::-1], m.pale)
        mesh.tube([(top[k][0], -top[k][1], top[k][2] + .03), (top[j][0], -top[j][1], top[j][2] + .03)], .10, m.kit.mint, 6)
        mesh.tube([(out[k][0], -out[k][1], out[k][2] + .03), (top[k][0], -top[k][1], top[k][2] + .03)], .08, m.kit.mint, 6)
        mesh.tube([(top[k][0], -top[k][1], top[k][2] + .03), (into[k][0], -into[k][1], into[k][2] + .03)], .08, m.kit.mint, 6)
    # Máng xối và diềm bê tông quanh mép ngoài, mép sân.
    for r, s in ((outer, 1), (inner, -1)):
        x0, x1, z0, z1 = r
        for q in ((x0 - .14, x1 + .14, z0 - .14, z0 + .14), (x0 - .14, x1 + .14, z1 - .14, z1 + .14), (x0 - .14, x0 + .14, z0, z1), (x1 - .14, x1 + .14, z0, z1)):
            span(mesh, *q, eave - .42, eave + .16, m.trim)
    for x, z0, z1 in monitors:
        h = eave + rise + .55
        span(mesh, x - 1.9, x + 1.9, z0, z1, eave + rise * .55, h, m.pale)
        for s in (-1, 1):
            quad = [(x + s * 2.35, z0 - .4, h - .02), (x + s * 2.35, z1 + .4, h - .02), (x, z1 + .4, h + .55), (x, z0 - .4, h + .55)]
            sheet(mesh, quad if s < 0 else quad[::-1], m.ribx)
        for z in (z0 - .01, z1 + .01):
            tri = [(x - 1.9, z, h), (x + 1.9, z, h), (x, z, h + .48)]
            sheet(mesh, tri if z == z1 + .01 else tri[::-1], m.redrail)
        for k in range(int((z1 - z0) / .55)):
            for s in (-1, 1):
                span(mesh, x + s * 1.9 - .03, x + s * 1.9 + .03, z0 + .2 + k * .55, z0 + .52 + k * .55, eave + rise * .75, h - .12, m.iron)
    mesh.finish()


def barrel(mesh, m, arc, x0, x1, z0, z1, spring, rise, *, n=10, posts=()):
    """Mái vòm tôn thấp trên khung thép, cong theo trục x."""
    mid, half = (arc[0] + arc[1]) / 2, (arc[1] - arc[0]) / 2
    at = lambda x: spring + rise * (1 - ((x - mid) / half) ** 2)
    xs = [x0 + (x1 - x0) * k / n for k in range(n + 1)]
    for a, b in zip(xs, xs[1:]):
        quad = [(a, z1, at(a)), (b, z1, at(b)), (b, z0, at(b)), (a, z0, at(a))]
        sheet(mesh, quad, m.ribz)
        sheet(mesh, [(x, z, h - .05) for x, z, h in quad][::-1], m.pale)
    count = max(2, round((z1 - z0) / 3.4))
    for k in range(count + 1):
        z = z0 + .12 + (z1 - z0 - .24) * k / count
        mesh.tube([(x, -z, at(x) - .12) for x in xs], .045, m.kit.steel, 5)
        mesh.tube([(x0, -z, at(x0) - .45), (x1, -z, at(x1) - .45)], .032, m.kit.steel, 5)
        for x in xs[1:-1:3]:
            mesh.tube([(x, -z, at(x) - .12), (x, -z, at(x0) - .45)], .02, m.kit.steel, 4)
    for x, z, bottom in posts:
        mesh.tube([(x, -z, bottom), (x, -z, at(min(max(x, x0), x1)) - .1)], .075, m.kit.steel, 8)
        solid(x - .1, x + .1, z - .1, z + .1, bottom, spring)


def ring(group, m, hall):
    """Vành ba tầng quanh sân giữa và phần sàn nối ra Hội trường, hai dãy Tây, Đông."""
    kit = m.kit
    west = (W1, W2, REAR, YARD_S)
    east = (E1, E2, REAR, YARD_S)
    # Cạnh dài phòng theo sơ đồ treo, quy về 61 m từ mép trước (z = -182) lùi về sau.
    ground_w = [(f'A{k}', 61 / 6) for k in (113, 112, 111, 110, 109, 108)]
    ground_e = [(f'A10{k}', 7.55) for k in range(1, 7)] + [('wc', 7.3), ('A107', 8.4)]
    third_w = [('A315', 10.45), ('A314', 10.35), ('A313', 15.15), ('A312', 15.0), ('A311', 10.05)]
    third_e = [(f'A30{k}', 5.24) for k in range(1, 10)] + [('wc', 6.1), ('A310', 7.74)]
    plans = [(ground_w, ground_e),
             ([(c.replace('A1', 'A2', 1), s) for c, s in ground_w], [(c.replace('A1', 'A2', 1), s) for c, s in ground_e]), (third_w, third_e)]

    def spread(plan, hall_side):
        rooms, z = [], YARD_S
        for code, long in plan:
            low = max(REAR, z - long)
            if code == plan[-1][0]:
                low = REAR
            kind = 'wc' if code == 'wc' else 'lop'
            front = 'out' if long < 6 and kind == 'lop' else 'lo'
            rooms.append((low, z, '' if code == 'wc' else code, front, kind))
            z = low
        return rooms[::-1]

    top = hall.h(3)
    for i, (plan_w, plan_e) in enumerate(plans):
        hall.row(i, west, 'E', spread(plan_w, 'E'), building='Khu A')
        hall.row(i, east, 'W', spread(plan_e, 'W'), building='Khu A')
        inner = [z for z in range(-240, -183, 4)]
        hall.tubes(i, [((W2 + W3) / 2, z) for z in inner] + [((E0 + E1) / 2, z) for z in inner], high=None if i < 2 else top - .02)
        hall.tubes(i, [((W0 + W1) / 2, z) for z in range(-238, -183, 9)] + [((E2 + E3) / 2, z) for z in range(-238, -183, 9)], every=1, power=9, high=None if i < 2 else top - .02)
        hall.tubes(i, [(x, -177.8) for x in range(-15, 25, 6)] + [(x, -240.2) for x in (-2, 3.5, 9)], along='x', high=None if i < 2 else top - .02)
        if i < 2:
            grand_stair(hall, i, i == 1)
            hall.ustair(i, STAIR_W, 'N', cap=i == 1, mat=m.gallery)
            hall.ustair(i, STAIR_E, 'N', up='R', cap=i == 1, mat=m.gallery)
    # Cột: mép hành lang, sảnh trước, khối thang sau.
    zs = [YARD_S - .2 - k * 5.08 for k in range(1, 12)]
    columns = [(x, z) for x in (W3 - .02, E0 + .02) for z in [YARD_S - .1, *zs]]
    columns += [(x, z) for x in (W0 + .18, E3 - .18) for z in [YARD_S, *zs, REAR + .1]]
    columns += [(x, z) for x in (W0 + .18, -12.4, W2, 0.0, 7.0, E1, 19.4, E3 - .18) for z in (FRONT - .25,)]
    columns += [(x, z) for x in (-12.4, 0.0, 7.0, 19.4) for z in (YARD_S + .1,)]
    columns += [(x, z) for x in (W0 + .3, -12.4, 19.4, E3 - .3) for z in (BACK + .3,)]
    columns += [(x, YARD_N - .2) for x in (0.0, 7.0)] + [(x, z) for x in (W2 + .1, E1 - .1) for z in (REAR - .1, BACK + .3)]
    hall.posts(columns, top)
    for i in (1, 2):
        hall.beams(i, [(x, z) for x in ((W2 + W3) / 2, (E0 + E1) / 2, (W0 + W1) / 2, (E2 + E3) / 2) for z in zs], along='x', length=2.3)
        hall.beams(i, [(x, -177.8) for x in (-12.4, W2, 0.0, 7.0, E1, 19.4)], along='z', length=8.2)
    # Tường gạch lưng khối thang, cửa sang Thư viện ở lối đi bên trái.
    body = hall.body
    door = (-4.5, -2.5)
    for x0, x1 in ((W2, door[0]), (door[1], E1)):
        span(body, x0, x1, BACK, BACK + .24, hall.base, top, m.brick)
        solid(x0, x1, BACK, BACK + .24)
    span(body, *door, BACK, BACK + .24, 2.75, top, m.brick)
    solid(*door, BACK, BACK + .24, 2.75, top)
    for x in door:
        span(body, x - .06, x + .06, BACK - .1, BACK + .34, hall.base, 2.8, kit.frame)
    span(body, door[0], door[1], BACK - .1, BACK + .34, 2.68, 2.80, kit.frame)
    level(door[0], door[1], BACK - 1.2, BACK + .4, .2)
    plate = Side((-6.2, -.8, BACK, BACK + .26), 'S')
    plate.box(hall.fine, .3, 5.1, 0, .05, 2.95, 3.55, kit.sign)
    lettering(group, 'THƯ VIỆN', plate, 2.7, .055, 3.36, 3.0, .26, kit.letter, kit.bold)
    lettering(group, 'LIBRARY', plate, 2.7, .055, 3.10, 2.0, .15, kit.letter, kit.bold)
    # Trần hiên tầng ba và mái.
    for q in ((W0 - .5, W3 + .3, BACK - .4, FRONT + .5), (E0 - .3, E3 + .5, BACK - .4, FRONT + .5), (W3 + .3, E0 - .3, YARD_S - .3, FRONT + .5), (W3 + .3, E0 - .3, BACK - .4, YARD_N + .3)):
        span(body, *q, top, top + .10, m.slats)
    ring_roof(m, group, (W0 - .9, E3 + .9, BACK - .5, FRONT + .9), (W3 + .6, E0 - .6, YARD_N + .6, YARD_S - .6), top + .12, 1.75,
              [((W0 + W3) / 2 - .15, -240.5, -181.0), ((E0 + E3) / 2 + .15, -240.5, -181.0)])


def decks(group, m, hall):
    """Sàn gạch tầng trệt và tầng 2 quanh sân nhỏ, hành lang vành, lối nối hai dãy."""
    west_rooms = [(-52.5, -43.4, -172.6, -146.4), (-40.1, -31.0, -174.0, -146.4), (-52.5, -49.6, -178.0, -172.6)]
    east_rooms = [(30.5, 50.5, -164.0, -155.9), (30.5, 50.5, -176.0, -167.0), (30.5, 50.5, -178.0, -176.0), (26.0, 30.5, -178.0, -173.2)]
    rooms = [(W1, W2, REAR, YARD_S), (E1, E2, REAR, YARD_S), MAIN, NECK, *west_rooms, *east_rooms, (W2, E1, BACK - 1, BACK)]
    corridors = [(W2, W3, REAR, YARD_S), (E0, E1, REAR, YARD_S), (W0, W1, REAR, YARD_S), (E2, E3, REAR, YARD_S), (W0, E3, YARD_S, FRONT), (W2, E1, BACK, YARD_N)]
    deck = [(-20.0, 26.0, -173.5, -149.6), (-31.0, -18.6, -158.0, -144.0), (-31.0, -28.7, -178.0, -158.0), (-31.0, W0, -178.0, -174.0)]
    wing = [(-43.4, -40.1, -178.0, -146.4), (-40.1, -31.0, -178.0, -174.0), (-52.5, -31.0, -146.4, -144.0),
            (26.0, 30.5, -173.2, -154.0), (30.5, 50.5, -167.0, -164.0), (30.5, 50.5, -155.9, -154.0)]
    stair_t, stair_d = (-49.6, -43.4, -178.0, -172.6), (26.6, 30.5, -173.2, -167.0)
    stairs = [WELL, STAIR_W, STAIR_E, stair_t, stair_d]
    entries = [(WELL[0], WELL[1], -241.6, -241.4), (*STAIR_W[:2], -173.6, -173.4), (*STAIR_E[:2], -173.6, -173.4), (-43.5, -43.3, -178.0, -172.6), (26.6, 30.5, -167.1, -166.9)]
    blocked = [*rooms, COURT, NECK, MAIN, *WELLS]
    hall.region(0, [*corridors, *deck, *wing], holes=[COURT, NECK, MAIN, *[(a, b, c, d) for a, b, c, d in WELLS]], closed=[], rails=False)
    hall.region(1, [*corridors, *deck, *wing], holes=[COURT, NECK, MAIN, *WELLS, *stairs], closed=rooms, entries=entries)
    hall.region(2, corridors, holes=[WELL], closed=rooms, entries=[entries[0], (*STAIR_W[:2], -173.6, -173.4), (*STAIR_E[:2], -173.6, -173.4)])
    # Đường viền gạch đen quanh các ô sàn trệt (ảnh 113649) và rãnh thoát nước inox sát sân.
    line = hall.fine
    for x0, x1, z0, z1 in ((-19.4, -11.2, -167.2, -158.4), (12.4, 21.0, -167.2, -158.4), (-29.6, -21.0, -156.6, -146.0), (-3.0, 10.0, -159.4, -157.6)):
        for q in ((x0, x1, z0, z0 + .12), (x0, x1, z1 - .12, z1), (x0, x0 + .12, z0, z1), (x1 - .12, x1, z0, z1)):
            span(line, *q, .195, .205, m.black)
    for q in ((W3 - .02, W3 + .24, YARD_N, YARD_S), (E0 - .24, E0 + .02, YARD_N, YARD_S), (COURT[0], COURT[1], -160.26, -160.0), (COURT[0], COURT[0] + .26, -173.5, -160)):
        span(line, *q, .10, .17, m.steel)
        along_x = q[1] - q[0] > q[3] - q[2]
        for k in range(int((q[1] - q[0] if along_x else q[3] - q[2]) / .5)):
            a = (q[0] if along_x else q[2]) + .1 + k * .5
            span(line, *((a, a + .3, q[2] + .05, q[3] - .05) if along_x else (q[0] + .05, q[1] - .05, a, a + .3)), .17, .172, m.black)
    # Cột đỡ sàn tầng 2.
    spots = [(x, z) for x in (-19.7, -14.6, 21.6, 25.7) for z in (-168.0, -162.4, -157.0)] + [(-19.7, -151.0), (25.7, -151.0)]
    spots += [(x, z) for x in (-5.0, 12.0) for z in (-167.2, -161.2)] + [(3.5, -160.3), (-.6, -160.3), (7.6, -160.3)]
    spots += [(-30.7, z) for z in (-172.0, -166.0, -159.0)] + [(-28.8, z) for z in (-172.0, -166.0)] + [(-24.4, -174.2), (-24.4, -177.8), (-20.0, -144.3), (-24.6, -144.3), (-24.6, -157.8), (-29.0, -157.8)]
    hall.posts(spots, hall.h(1) - .26, .34)
    hall.beams(1, [(-17.2, z) for z in (-168.0, -162.4, -157.0)] + [(23.6, z) for z in (-168.0, -162.4, -157.0)], along='x', length=5.2)
    hall.beams(1, [(x, -165.0) for x in (-14.6, 21.6)], along='z', length=16)
    hall.tubes(0, [(-17.2, z) for z in (-170, -165.2, -159.8, -154)] + [(23.6, z) for z in (-170, -165.2, -159.8, -154)] + [(-12.4, -165), (-12.4, -159.6), (19.2, -165), (19.2, -159.6)], every=2)
    hall.tubes(0, [(x, -158.4) for x in (-6, 1, 6, 13)] + [(-27.0, -150.6), (-23.0, -150.6), (-27, -155.4)], along='x', every=2)


def west_and_east(group, m, hall):
    """Dãy Tây cạnh vườn hoa và dãy Đông nhìn ra sân bê tông, mỗi dãy hai tầng."""
    kit = m.kit
    top = hall.h(2)
    for i in (0, 1):
        n = 100 * (i + 1)
        a, b = -172.6, -146.4
        step = (b - a) / 3
        hall.row(i, (-52.5, -43.4, a, b), 'E', [(a + k * step, a + (k + 1) * step, f'AT{n + k + 1}', 'lo' if k else 'hi', 'lop') for k in range(3)], building='Khu A · dãy Tây', caps=(True, True))
        a = -174.0
        step = (b - a) / 3
        hall.row(i, (-40.1, -31.0, a, b), 'W', [(a + k * step, a + (k + 1) * step, f'AT{n + k + 4}', 'lo', 'lop' if (i, k) != (0, 0) else 'van-phong') for k in range(3)], building='Khu A · dãy Tây')
        a, b = 30.5, 50.5
        hall.row(i, (a, b, -164.0, -155.9), 'N', [(a, 40.5, f'AĐ{n + 1}', 'hi', 'lop'), (40.5, b, f'AĐ{n + 2}', 'lo', 'lop')], building='Khu A · dãy Đông')
        hall.row(i, (a, b, -176.0, -167.0), 'S', [(a, 40.5, f'AĐ{n + 3}', 'hi', 'lop'), (40.5, b, f'AĐ{n + 4}', 'lo', 'lop')], building='Khu A · dãy Đông')
        hall.tubes(i, [(-41.75, z) for z in range(-175, -147, 5)], every=2, high=None if i == 0 else top - .02)
        hall.tubes(i, [(x, -165.5) for x in range(28, 50, 5)] + [(-35.5, -176.0), (-47, -145.2), (-36, -145.2), (34, -155.0), (45, -155.0)], along='x', every=2, high=None if i == 0 else top - .02)
    hall.ustair(0, (-49.6, -43.4, -178.0, -172.6), 'E', sides=('wall', 'wall', 'wall'), cap=True)
    hall.ustair(0, (26.6, 30.5, -173.2, -167.0), 'S', sides=('rail', 'wall', 'rail'), cap=True)
    body = hall.body
    # Vách buồng thang, vách bít góc và mặt gạch.
    for q in ((-52.5, -43.4, -178.0, -177.76), (-52.5, -52.26, -178.0, -172.6), (-49.84, -49.6, -178.0, -172.6), (30.5, 50.5, -178.0, -177.76), (26.0, 30.5, -178.0, -177.76), (26.0, 26.24, -178.0, -173.4)):
        span(body, *q, .2, top - .04, m.brick)
        solid(*q, 0, top)
    columns = [(x, -144.2) for x in (-52.3, -47.0, -41.7, -36.4, -31.2)] + [(x, -154.2) for x in (26.2, 30.6, 35.6, 40.5, 45.4, 50.3)] + [(50.3, -166.8), (50.3, -164.2), (-31.2, -174.2), (-31.2, -177.8), (26.2, -164.0), (26.2, -168.0)]
    hall.posts(columns, top)
    # Mái hông tôn xanh ngọc, trần hiên và diềm bê tông.
    for name, (x0, x1, z0, z1), jack in (('dãy Tây', WEST, (-47.4, -36.2, -166.4, -156.2)), ('dãy Đông', EAST, (33.6, 43.6, -168.0, -164.0))):
        roof = Mesh(f'Khu A · mái {name}', group)
        over = 1.15
        a0, a1, b0, b1 = x0 - over, x1 + over, z0 - over, z1 + over
        span(roof, a0, a1, b0, b1, top - .04, top + .10, m.slats)
        for q in ((a0, a1, b0, b0 + .22), (a0, a1, b1 - .22, b1), (a0, a0 + .22, b0, b1), (a1 - .22, a1, b0, b1)):
            span(roof, *q, top - .04, top + .55, m.trim)
        eave, rise = top + .34, 2.7
        c0, c1, d0, d1 = jack
        base = [(a0, b0, eave), (a1, b0, eave), (a1, b1, eave), (a0, b1, eave)]
        high = [(c0, d0, eave + rise), (c1, d0, eave + rise), (c1, d1, eave + rise), (c0, d1, eave + rise)]
        for k in range(4):
            j = (k + 1) % 4
            sheet(roof, [base[j], base[k], high[k], high[j]], rib(m, 'z' if k % 2 == 0 else 'x'))
            roof.tube([(base[k][0], -base[k][1], eave + .03), (high[k][0], -high[k][1], eave + rise + .03)], .09, kit.mint, 6)
        span(roof, c0 + .4, c1 - .4, d0 + .4, d1 - .4, eave + rise - .3, eave + rise + .5, m.pale)
        mid = (d0 + d1) / 2
        for s, edge in ((-1, d0), (1, d1)):
            quad = [(c0, edge, eave + rise + .45), (c1, edge, eave + rise + .45), (c1, mid, eave + rise + 1.35), (c0, mid, eave + rise + 1.35)]
            sheet(roof, quad if s > 0 else quad[::-1], m.ribz)
        for x, flip in ((c0, 1), (c1, 0)):
            tri = [(x, d0, eave + rise + .45), (x, d1, eave + rise + .45), (x, mid, eave + rise + 1.35)]
            sheet(roof, tri[::-1] if flip else tri, m.pale)
        roof.finish()
    face = Side((26.0, 50.5, -155.9, -154.0), 'S')
    face.box(hall.fine, 1.6, 10.6, .10, .16, hall.h(1) - .30, hall.h(1) + .18, kit.sign)
    lettering(group, 'KHU A · DÃY ĐÔNG', face, 6.1, .165, hall.h(1) - .06, 8.2, .30, kit.letter, kit.bold)
    face = Side((-52.5, -31.0, -146.4, -144.0), 'S')
    face.box(hall.fine, 6.4, 15.4, .10, .16, hall.h(1) - .30, hall.h(1) + .18, kit.sign)
    lettering(group, 'KHU A · DÃY TÂY', face, 10.9, .165, hall.h(1) - .06, 8.2, .30, kit.letter, kit.bold)


def canopies(group, m, hall):
    """Mái vòm trên sàn tầng 2, mái che hai cầu thang, bàn học và chậu hoa giấy."""
    mesh = Mesh('Khu A · mái vòm thép trên sàn tầng 2', group)
    h = hall.h(1)
    spring = h + 3.05
    for arc, cut in (((-17.4, -5.4), (-17.4, -11.0)), ((12.4, 22.6), (18.0, 22.6))):
        barrel(mesh, m, arc, *arc, -167.7, -157.4, spring, .75, posts=[(x, z, h) for x in (arc[0] + .2, arc[1] - .2) for z in (-167.4, -162.5, -157.7)])
        barrel(mesh, m, arc, *cut, -173.0, -167.7, spring, .75, n=5)
    barrel(mesh, m, (-31.0, -20.2), -31.0, -20.2, -157.8, -144.4, spring, 1.25, posts=[(x, z, h) for x in (-30.7, -20.4) for z in (-157.5, -151.0, -144.7)])
    mesh.finish()
    clear = surface('Mái poly trong lượn sóng', (.55, .66, .66), .25, opacity=.34, double=True)
    glass = Mesh('Khu A · mái poly trên thang thép', group)
    for x0, x1, z0, z1 in (STAIR_W, STAIR_E):
        n = 18
        for k in range(n):
            a, b = z0 - .1 + (z1 - z0 + 1.4) * k / n, z0 - .1 + (z1 - z0 + 1.4) * (k + 1) / n
            f = lambda z: 10.35 - (z - z0) * .06 + .12 * math.sin((z - z0) * 5.2)
            sheet(glass, [(x0 - .5, b, f(b)), (x1 + .5, b, f(b)), (x1 + .5, a, f(a)), (x0 - .5, a, f(a))], clear)
        for x in (x0 - .1, x1 + .1):
            glass.tube([(x, -(z1 + .1), hall.base), (x, -(z1 + .1), 10.1)], .07, m.kit.steel, 8)
            glass.tube([(x, -(z1 + 1.0), 9.95), (x, -(z0 + .1), 10.25)], .05, m.kit.steel, 6)
            solid(x - .09, x + .09, z1, z1 + .2)
    glass.finish(noShadow=True)
    put = lambda kind, x, z, yaw, top=h, scale=1.0: props.setdefault(kind, []).append([round(x, 2), round(z, 2), round(yaw, 3), scale, round(top, 3)])

    def table(kind, x, z, yaw, top, half):
        put(kind, x, z, yaw, top)
        a, b = half if abs(math.cos(yaw)) > .5 else half[::-1]
        solid(x - a, x + a, z - b, z + b, top, top + .76)
    # Bàn gỗ, ghế gấp dưới mái vòm phía đông và phía tây (ảnh 115243, 115343).
    for x in (-15.6, -13.0):
        for z in (-171.4, -166.0, -163.4, -160.8):
            table('ban-cam', x, z, math.pi / 2 if z % 2 else 0, h, (.62, .42))
            for s in (-1, 1):
                put('ghe-xep', x + rng.uniform(-.1, .1), z + s * .72, (0 if s > 0 else math.pi) + rng.uniform(-.3, .3))
    for x in (19.6, 21.4):
        for z in (-171.0, -165.6, -162.8, -160.0):
            table('ban-cam', x, z, 0, h, (.62, .42))
            for s in (-1, 1):
                put('ghe-xep', x + rng.uniform(-.1, .1), z + s * .72, (0 if s > 0 else math.pi) + rng.uniform(-.3, .3))
    for i in (1, 2):  # dãy bàn tự học vách cam ở sảnh trước tầng 2, tầng 3
        for x in (-15.4, -13.9, -9.9, -8.4, 1.6, 3.1, 4.6, 9.4, 10.9, 15.6, 17.1, 21.4, 22.9):
            for z in (-180.4, -178.9):
                table('ban-cam', x, z, 0 if z < -179.5 else math.pi, hall.h(i), (.62, .42))
                put('ghe-xep', x + rng.uniform(-.12, .12), z + (-.70 if z < -179.5 else .72), (math.pi if z < -179.5 else 0) + rng.uniform(-.4, .4), hall.h(i))
    for x, z in ((-5.2, -172.0), (-5.2, -164.6), (12.1, -172.0), (12.1, -164.6), (-19.4, -155.6), (-8.0, -159.4), (15.2, -159.4), (25.2, -152.0), (-29.4, -171.0), (-29.4, -162.6), (-22.0, -176.4)):
        put('chau-giay', x, z, x + z, h, round(rng.uniform(.9, 1.15), 2))
        solid(x - .3, x + .3, z - .3, z + .3, h, h + .9)
    for x, z, yaw in ((-4.8, -168.6, math.pi / 2), (11.8, -168.6, -math.pi / 2), (2.0, -158.0, math.pi), (6.0, -158.0, math.pi)):
        put('ghe', x, z, yaw, h)
        a, b = (.3, .75) if abs(math.cos(yaw)) < .5 else (.75, .3)
        solid(x - a, x + a, z - b, z + b, h, h + .9)


def courts(group, m, hall):
    """Sân giữa, sân nhỏ, sân tây: đá xám, bồn cây, cây sứ, thông cao, dù và bàn gỗ."""
    kit = m.kit
    mesh = Mesh('Khu A · các sân trong', group)
    soil = kit.litter
    lawn = kit.lawn
    span(mesh, W3, E0, YARD_N, YARD_S, -.05, .10, kit.slate)
    level(W3, E0, YARD_N, YARD_S, .10)
    span(mesh, *COURT, -.05, .10, kit.slate)
    level(*COURT, .10)
    span(mesh, -28.7, -20.0, -174.0, -158.0, -.05, .10, kit.slate)
    level(-28.7, -20.0, -174.0, -158.0, .10)
    for a, b, c, d in WELLS:
        span(mesh, a, b, c, d, -.05, .06, lawn)

    def bed(x, z, r, plant, scale, ring=6):
        n = 14
        rim = [(x + r * math.cos(k * math.tau / n), z + r * math.sin(k * math.tau / n)) for k in range(n)]
        for (xa, za), (xb, zb) in zip(rim, rim[1:] + rim[:1]):
            sheet(mesh, [(xb, zb, .08), (xa, za, .08), (xa, za, .30), (xb, zb, .30)], kit.kerb)
        sheet(mesh, [(a, b, .30) for a, b in rim][::-1], lawn if ring else soil)
        place(plant, x, z, x * 3 + z, scale, .28)
        solid(x - r * .8, x + r * .8, z - r * .8, z + r * .8, 0, .30)
        for k in range(ring):
            a = k * math.tau / max(1, ring) + .4
            place('bui', x + r * .68 * math.cos(a), z + r * .68 * math.sin(a), a, .42)
    # Sân giữa: hai thảm cỏ phía trước, thông cao, hàng sứ già phía sau.
    for x0, x1, z0, z1 in ((-2.4, 2.2, -199.0, -186.0), (4.8, 9.4, -199.0, -186.0)):
        span(mesh, x0, x1, z0, z1, .08, .17, lawn)
        for q in ((x0 - .1, x1 + .1, z0 - .1, z0), (x0 - .1, x1 + .1, z1, z1 + .1), (x0 - .1, x0, z0, z1), (x1, x1 + .1, z0, z1)):
            span(mesh, *q, .08, .22, kit.kerb)
    place('thong', 6.6, -189.6, .4, 1.75, .34)
    place('su', -.2, -195.2, 1.3, 1.5, .28)
    place('su', 7.6, -196.6, 2.3, 1.35, .28)
    place('bang', -.4, -188.4, 2.0, .72, .3)
    for x, z in ((-2.0, -186.6), (1.8, -186.6), (5.2, -186.6), (9.0, -186.6), (-2.0, -198.4), (1.8, -198.4), (5.2, -198.4), (9.0, -198.4)):
        place('chuoi-canh', x, z, x, rng.uniform(.9, 1.2))
    for x, z, plant, scale in ((-.6, -206.0, 'su', 1.45), (7.6, -210.5, 'su', 1.35), (-.4, -217.6, 'su', 1.5), (7.4, -223.0, 'thong', 1.2), (-.2, -230.4, 'su', 1.3), (7.6, -234.0, 'su', 1.25)):
        bed(x, z, 1.35, plant, scale)
    for x, z in ((3.5, -203.0), (3.5, -213.6), (3.5, -227.0)):
        place('den5', x, z, .3, 1, .14)
        lamps.append([x, 3.25, z, 24, 11, 'fff0d6'])
    for x, z, yaw in ((3.9, -208.0, .2), (3.2, -219.4, 1.5), (3.8, -232.2, -.3), (.6, -224.4, .1), (6.2, -203.6, 1.4)):
        props.setdefault('ban-picnic', []).append([x, z, yaw, 1, .10])
        solid(x - .9, x + .9, z - .8, z + .8, .1, .85)
    # Bàn gỗ dài dưới hiên và ghế chờ xanh dọc hành lang trong.
    for z in (-194.5, -209.6, -224.7, -232.2):  # giữa hai cửa lớp
        props.setdefault('ghe-cho', []).append([E1 - .42, round(z, 2), -math.pi / 2, 1, hall.base])
        solid(E1 - .75, E1 - .1, z - 1.1, z + 1.1, .2, 1.0)
    # Sân nhỏ: bồn tròn, sứ, bonsai lớn và dù xanh (ảnh 113701).
    for x, z, r, plant, scale in ((-1.6, -170.6, 1.3, 'su', 1.35), (8.6, -170.4, 1.3, 'su', 1.25), (-1.8, -163.2, 1.2, 'lieu', .72), (8.8, -163.0, 1.2, 'su', 1.2)):
        bed(x, z, r, plant, scale)
    props.setdefault('bonsai', []).append([3.5, -167.0, .6, 1.25, .10])
    solid(2.7, 4.3, -167.8, -166.2, 0, 1.2)
    for x, z in ((1.0, -163.6), (6.2, -163.8), (3.6, -171.4)):
        props.setdefault('ban-du', []).append([x, z, x, 1, .10])
        solid(x - .5, x + .5, z - .5, z + .5, 0, .85)
        for k in range(3):
            a = k * math.tau / 3 + x
            props.setdefault('ghe-nhua', []).append([round(x + .95 * math.cos(a), 2), round(z + .95 * math.sin(a), 2), a, 1, .10])
    for x, z, plant, scale, r in ((-26.4, -170.8, 'bang', .62, 1.3), (-22.4, -164.6, 'su', 1.35, 1.2), (-26.6, -161.6, 'su', 1.2, 1.1)):
        bed(x, z, r, plant, scale)
    place('ghe', -21.0, -170.4, -math.pi / 2, 1, .5)
    lamps.append([3.5, 3.4, -166.0, 30, 12, 'fff0d6'])
    place('den5', 5.9, -167.6, .3, 1, .14)
    lamps.append([-24.4, 3.3, -166.4, 24, 11, 'fff0d6'])
    place('den5', -24.4, -166.4, .3, 1, .14)
    mesh.finish()
    # Sảnh trệt trước vành: bảng sơ đồ, máy bán nước, ghế chờ, thùng rác.
    b = hall.fine
    for x, z in ((-14.8, -181.9), (17.6, -181.9)):
        span(b, x - 1.1, x + 1.1, z, z + .06, 1.25, 2.55, m.azure)
        span(b, x - 1.02, x + 1.02, z + .06, z + .07, 1.32, 2.48, m.paper)
        for k in range(9):
            span(b, x - .92 + k * .21, x - .76 + k * .21, z + .07, z + .078, 1.45, 1.80, m.sky if k % 2 else m.cream)
            span(b, x - .92 + k * .21, x - .76 + k * .21, z + .07, z + .078, 1.92, 2.26, m.cream if k % 2 else m.sky)
    for x, z, yaw in ((-18.9, -160.4, math.pi / 2), (25.2, -160.4, -math.pi / 2)):
        props.setdefault('may-ban-nuoc', []).append([x, z, yaw, 1, .2])
        solid(x - .45, x + .45, z - .55, z + .55, .2, 2.1)
    for x, z, yaw in ((-14.6, -155.2, math.pi), (22.4, -156.0, math.pi), (-2.0, -174.6, 0), (9.0, -174.6, 0)):
        props.setdefault('ghe-cho', []).append([x, z, yaw, 1, .2])
        solid(x - 1.1, x + 1.1, z - .35, z + .35, .2, 1.0)
    for x, z in ((-11.4, -157.6), (19.0, -168.4), (-5.6, -181.4), (12.6, -181.4), (-5.4, -240.6), (12.4, -240.6)):
        props.setdefault('thung-rac', []).append([x, z, 0, 1, .2])
        solid(x - .2, x + .2, z - .2, z + .2, .2, .9)


def auditorium(group, m, hall):
    """Hội trường: tường gạch đai kem, nan chớp, mái tôn vàng nhạt có máng quanh; bên trong có sân khấu."""
    kit = m.kit
    shell = Mesh('Hội trường · tường và đai', group)
    roof = Mesh('Hội trường · mái tôn vàng nhạt', group)
    wood = surface('Cửa gỗ đỏ Hội trường', (.23, .035, .022), .45)
    pale = tiled('Tôn vàng nhạt Hội trường', (.80, .815, .655), 'paint', 2.2)
    louver = surface('Nan chớp bê tông kem', (.62, .57, .46), .75)
    top = 7.6
    walls = {
        (*MAIN, 'N'): [(4.2, 6.0, 0, 2.6, 'cua'), (38.2, 40.0, 0, 2.6, 'cua')],
        (*MAIN, 'S'): [], (*MAIN, 'W'): [], (*MAIN, 'E'): [], (*NOSE, 'S'): [(1.0, 2.8, 0, 2.6, 'cua'), (21.2, 23.0, 0, 2.6, 'cua')], (*NOSE, 'W'): [], (*NOSE, 'E'): [],
        (*NECK, 'N'): [(10.8, 13.2, 0, 2.6, 'cua')], (*NECK, 'W'): [], (*NECK, 'E'): []}
    gaps = {'S': (NOSE[0], NOSE[1]), 'N': (NECK[0], NECK[1])}
    for (x0, x1, z0, z1, face), holes in walls.items():
        side = Side((x0, x1, z0, z1), face)
        runs = [(0.0, side.length)]
        if (x0, x1, z0, z1) == MAIN and face in 'NS':  # chừa đoạn thông với sân khấu và tiền sảnh
            a, b = gaps[face]
            u = sorted((a - x0, b - x0)) if face == 'S' else sorted((x1 - a, x1 - b))
            runs = [(0.0, u[0] + .3), (u[1] - .3, side.length)]
        for a, b in runs:
            mine = [(u0, u1, .2 + h0, .2 + h1, k) for u0, u1, h0, h1, k in holes if a <= u0 and u1 <= b]
            openwall(shell, m, side, top, mine, m.brick, m.panel, thick=.3, base=0.0, start=a, end=b)
            for h0, h1, out in ((.0, .55, .05), (3.35, 3.8, .10), (6.55, 7.75, .14)):
                cuts = sorted((u0, u1) for u0, u1, *_ in mine) if h0 == 0 else []
                cursor = a
                for u0, u1 in [*cuts, (b, b)]:
                    if u0 - cursor > .05:
                        side.box(shell, cursor, u0, 0, out, h0, h1, m.trim)
                    cursor = u1
            # Nan chớp lấy gió dưới đai mái, trụ kem chia ô.
            n = max(1, round((b - a) / 5.2))
            for k in range(n + 1):
                u = a + (b - a) * k / n
                if not any(u0 - .3 < u < u1 + .3 for u0, u1, *_ in mine):
                    side.box(shell, max(a, u - .2), min(b, u + .2), 0, .16, .0, 6.6, m.trim)
            for k in range(n):
                p, q = a + (b - a) * k / n + .3, a + (b - a) * (k + 1) / n - .3
                side.box(shell, p, q, .0, .012, 4.5, 6.2, kit.dark)
                for j in range(9):
                    side.box(shell, p, q, .01, .13, 4.52 + j * .19, 4.60 + j * .19, louver)
            for u0, u1, h0, h1, _ in mine:
                for s in (0, 1):
                    hinge = u0 + .03 if s == 0 else u1 - .03
                    w = (u1 - u0) / 2
                    side.box(shell, hinge - .03, hinge + .03, -.3 - w, -.3, h0 + .02, h1 - .04, wood)
                side.box(shell, u0 - .5, u1 + .5, .10, .95, h1 + .12, h1 + .24, m.trim)
    # Mái: phần giữa cao, hai bên thấp, máng xám quanh viền có gờ đỏ.
    gutter = tiled('Máng xối ám rêu', (.33, .335, .315), 'concrete', 4.0)
    for x0, x1, z0, z1 in (MAIN, NOSE, NECK):
        span(roof, x0 - .1, x1 + .1, z0 - .1, z1 + .1, 7.35, 7.60, gutter)
    for q in ((MAIN[0] - .14, NOSE[0], MAIN[3], MAIN[3] + .14), (NOSE[1], MAIN[1] + .14, MAIN[3], MAIN[3] + .14), (MAIN[0] - .14, MAIN[0], MAIN[2], MAIN[3]), (MAIN[1], MAIN[1] + .14, MAIN[2], MAIN[3]),
              (MAIN[0] - .14, NECK[0], MAIN[2] - .14, MAIN[2]), (NECK[1], MAIN[1] + .14, MAIN[2] - .14, MAIN[2]), (NOSE[0] - .14, NOSE[1] + .14, NOSE[3], NOSE[3] + .14), (NECK[0] - .14, NECK[1] + .14, NECK[2] - .14, NECK[2]),
              (NOSE[0] - .14, NOSE[0], NOSE[2], NOSE[3]), (NOSE[1], NOSE[1] + .14, NOSE[2], NOSE[3]), (NECK[0] - .14, NECK[0], NECK[2], NECK[3]), (NECK[1], NECK[1] + .14, NECK[2], NECK[3])):
        span(roof, *q, 7.6, 7.98, m.redrail)
    mid = 3.4
    for z0, z1, half, eave, rise in ((-147.4, -126.8, 10.0, 8.3, .95), (-126.8, -118.0, 10.0, 7.75, .7), (-155.2, -147.4, 10.0, 7.75, .7)):
        for s in (-1, 1):
            quad = [(mid + s * half, z0, eave), (mid + s * half, z1, eave), (mid, z1, eave + rise), (mid, z0, eave + rise)]
            sheet(roof, quad if s < 0 else quad[::-1], pale)
        for z in (z0, z1):
            face = [(mid - half, z, 7.55), (mid + half, z, 7.55), (mid + half, z, eave), (mid, z, eave + rise), (mid - half, z, eave)]
            sheet(roof, face if z == z1 else face[::-1], m.pale)
        roof.tube([(mid, -z0, eave + rise + .04), (mid, -z1, eave + rise + .04)], .16, m.pale, 6)
    for s, outer in ((-1, MAIN[0] + 2.0), (1, MAIN[1] - 2.0)):
        quad = [(outer, -147.4, 7.75), (outer, -126.8, 7.75), (mid + s * 10.0, -126.8, 8.15), (mid + s * 10.0, -147.4, 8.15)]
        sheet(roof, quad if s < 0 else quad[::-1], pale)
        for z in (-147.4, -126.8):
            face = [(outer, z, 7.55), (mid + s * 10, z, 7.55), (mid + s * 10, z, 8.15), (outer, z, 7.75)]
            sheet(roof, face if (z > -130) == (s < 0) else face[::-1], m.pale)
        span(roof, outer - .04, outer + .04, -147.4, -126.8, 7.55, 7.76, m.pale)
    for x, z in ((3.4, -145.0), (-1.0, -137.0), (7.8, -137.0), (3.4, -128.6), (-12.0, -142.0), (-12.0, -131.0), (19.6, -142.0), (19.6, -131.0), (3.4, -122.4), (3.4, -153.0)):
        h = 9.1 if abs(x - mid) < 1 else 8.7 if abs(x - mid) < 10 else 7.9
        roof.tube([(x, -z, h - .4), (x, -z, h + .45)], .28, kit.steel, 10)
        roof.tube([(x, -z, h + .45), (x, -z, h + .62), (x, -z, h + .85)], [.30, .42, .12], kit.steel, 10)
    for z in (-154.2, -150.6):
        for k in range(10):
            quad = [(-3.6 + k * 1.14, z + .85, 8.30), (-2.52 + k * 1.14, z + .85, 8.30), (-2.52 + k * 1.14, z - .85, 8.72), (-3.6 + k * 1.14, z - .85, 8.72)]
            sheet(roof, quad, m.navy)
    for x0, x1, z0, z1 in ((MAIN[0] + .3, MAIN[1] - .3, MAIN[2] + .3, MAIN[3] - .3), (NOSE[0] + .3, NOSE[1] - .3, NOSE[2] - .4, NOSE[3] - .3), (NECK[0] + .3, NECK[1] - .3, NECK[2] + .3, NECK[3] + .4)):
        span(shell, x0, x1, z0, z1, 6.4, 6.5, m.slats)
    shell.finish()
    roof.finish()
    front = Side(NOSE, 'S')
    lettering(group, 'HỘI TRƯỜNG', front, 12.0, .17, 7.12, 9.0, .74, kit.gold, kit.bold)
    door = Side(NECK, 'N')
    lettering(group, 'HỘI TRƯỜNG', door, 12.0, .10, 3.26, 3.0, .26, kit.gold, kit.bold)
    # Bên trong: tiền sảnh, khán phòng, sân khấu.
    room = Room(group, m, 'hoi-truong', (MAIN[0] + .3, MAIN[1] - .3, NECK[2] + .3, NOSE[3] - .3), .2, 6.2, 'S')
    floor = tiled('Sàn gạch nâu Hội trường', (.42, .30, .225), 'granite', 1.6, .4)
    for x0, x1, z0, z1 in ((MAIN[0] + .3, MAIN[1] - .3, MAIN[2] + .3, MAIN[3] - .3), (NECK[0] + .3, NECK[1] - .3, NECK[2] + .3, MAIN[2] + .3), (NOSE[0] + .3, NOSE[1] - .3, MAIN[3] - .3, NOSE[3] - .3)):
        span(room.mesh, x0, x1, z0, z1, .10, .2, floor)
        level(x0, x1, z0, z1, .2)
    level(MAIN[0] + 4, MAIN[1] - 4, MAIN[2] - .4, MAIN[2] + .4, .2)
    for x0, x1, z in ((2.2, 4.6, NECK[2]), (19.6, 21.4, MAIN[2]), (-14.4, -12.6, MAIN[2]), (-7.6, -5.8, NOSE[3] - .3), (12.6, 14.4, NOSE[3] - .3)):
        level(x0, x1, z - .1, z + .4, .2)
        span(room.mesh, x0, x1, z, z + .3, .1, .2, m.threshold)
    s0, s1 = -4.2, 11.0  # sân khấu giữa, hai lối bên thông thẳng ra cửa phía đường
    back = NOSE[3] - 2.35
    stage = (s0, s1, -126.6, NOSE[3] - .3)
    span(room.mesh, *stage, .2, 1.1, m.planks)
    level(*stage, 1.1)
    for x in (s0, s1):
        span(room.mesh, x - .1, x + .1, -126.4, NOSE[3] - .3, .2, 6.4, m.panel)
        solid(x - .1, x + .1, -126.4, NOSE[3] - .3, 0, 6.4)
    for x in (s0 + 1.0, s1 - 1.0):  # bậc lên sân khấu
        for j in range(3):
            span(room.mesh, x - .7, x + .7, -127.5 + j * .3, -126.6, .2, .425 + j * .225, m.dark)
            level(x - .7, x + .7, -127.5 + j * .3, -127.2 + j * .3, .425 + j * .225)
    span(room.mesh, s0, s1, back, back + .12, 1.1, 6.4, m.velvet)
    solid(s0, s1, back - .1, back + .2, 0, 6.4)
    for k in range(30):  # nếp màn nhung
        x = s0 + .3 + k * .5
        room.mesh.tube([(x, -back + .02, 1.1), (x, -back + .02, 6.3)], .13, m.velvet, 6)
    span(room.mesh, -.6, 7.4, back - .22, back - .16, 2.2, 5.3, m.black)
    span(room.mesh, -.5, 7.3, back - .25, back - .22, 2.3, 5.2, emissive('Màn LED sân khấu tối', (.03, .07, .20), .35))
    for x0, x1 in ((s0 + .1, s0 + 1.6), (s1 - 1.6, s1 - .1)):  # cánh gà
        span(room.mesh, x0, x1, -125.6, -125.4, 1.1, 6.4, m.velvet)
    span(room.mesh, s0, s1, -125.65, -125.4, 5.4, 6.4, m.velvet)
    x, z = 8.6, -124.6
    span(room.mesh, x - .35, x + .35, z - .25, z + .25, 1.1, 2.2, m.redwood)
    solid(x - .35, x + .35, z - .25, z + .25, 1.1, 2.2)
    for row in range(14):
        z = -129.8 - row * 1.22
        for x in (-13.025, -10.275, -7.525, -4.775, -.625, 2.125, 4.875, 7.625, 11.775, 14.525, 17.275, 20.025):
            props.setdefault('ghe-hoi-truong', []).append([round(x, 2), round(z, 2), 3.142, 1, .2])
            solid(x - 1.36, x + 1.36, z - .34, z + .30, .2, 1.05)
    for x in (-10, 3.4, 17):
        for z in (-130.6, -138.0, -145.0):
            span(room.mesh, x - .6, x + .6, z - .3, z + .3, 6.36, 6.40, m.led if (x, z) == (3.4, -145.0) else m.lamp_off)
    lamps.append([3.4, 4.6, -122.6, 26, 13, 'ff8f6a', 1])
    lamps.append([3.4, 4.4, -146.6, 15, 11, 'dfe9ff', 1])
    views['hoi-truong'] = [3.4, 1.89, -148.2, math.pi, -.02]
    room.done()


class BlockD(Hall):
    """Khu D: sàn và lan can trắng có khe, thanh ngang trắng, trụ xanh bạc hà, lam xám treo dưới dầm."""

    def edge(self, i, xa, za, xb, zb, *, rail=True):
        h, t, m = self.h(i), .08, self.m
        a, b, c, d = min(xa, xb), max(xa, xb), min(za, zb), max(za, zb)
        span(self.body, a - t, b + t, c - t, d + t, h - .44, h + .06, m.trim)
        span(self.body, a - t, b + t, c - t, d + t, h + .20, h + .62, m.trim)
        span(self.body, a - t * .4, b + t * .4, c - t * .4, d + t * .4, h + .06, h + .20, m.slot)
        self.bars(h, xa, za, xb, zb, (.76, .89, 1.04))
        solid(a - t, b + t, c - t, d + t, h - .44, h + 1.06)

    def bars(self, h, xa, za, xb, zb, heights):
        """Lan can thanh ngang trắng, chân đứng cách 1,5 m."""
        for up in heights:
            self.fine.tube([(xa, -za, h + up), (xb, -zb, h + up)], .026 if up > 1 else .018, self.m.rod, 6)
        n = max(1, round(math.hypot(xb - xa, zb - za) / 1.5))
        for k in range(n + 1):
            x, z = xa + (xb - xa) * k / n, za + (zb - za) * k / n
            self.fine.tube([(x, -z, h + .02), (x, -z, h + 1.04)], .022, self.m.rod, 5)

    def blades(self, i, x, z0, z1):
        """Lam xám ngang treo dưới dầm mép."""
        h = self.h(i + 1) - .44
        for k in range(4):
            span(self.fine, x - .10, x + .10, z0, z1, h - .10 - k * .13, h - .07 - k * .13, self.m.blade)
        for z in (z0 + .05, z1 - .05):
            span(self.fine, x - .02, x + .02, z - .02, z + .02, h - .52, h, self.m.blade)


def palette_d(m):
    """Màu Khu D đo từ ảnh 25/11/2026 160014–161042."""
    m = copy.copy(finishes(m))
    m.trim = limewash('Sơn trắng Khu D', (.90, .905, .90))
    m.mintpost = limewash('Trụ xanh bạc hà Khu D', (.585, .775, .785))
    m.gallery = pattern('Gạch bóng kem Khu D', (.80, .765, .70), 2.4, .13, cols=4, seam=(.60, .57, .52), width=.006, vary=.012, cloud=.04)
    m.slats = limewash('Trần hiên trắng Khu D', (.84, .845, .84))
    m.brick = tiled('Gạch cam Khu D', (.745, .40, .27), 'brick', 1.5, size=512)
    m.tileskin = pattern('Gạch thẻ đỏ nâu đầu hồi Khu D', (.585, .285, .235), 1.6, .42, cols=8, rows=16, seam=(.70, .52, .46), width=.010, vary=.045, cloud=.07, stagger=True)
    m.rod = surface('Thanh lan can trắng Khu D', (.78, .79, .78), .4)
    m.slot = surface('Khe tối lan can Khu D', (.05, .06, .065), .8)
    m.blade = surface('Lam xám treo Khu D', (.36, .38, .39), .6)
    m.rosegranite = tiled('Bậc đá hồng nhạt Khu D', (.71, .635, .565), 'granite', 1.3, .55)
    m.porch = surface('Mái đón xanh nhạt Khu D', (.44, .68, .70), .5)
    m.clear = surface('Kính trong sảnh Khu D', (.16, .22, .23), .08, opacity=.24, metal=.2, double=True)
    m.signblue = surface('Nền bảng Khoa Điện', (.008, .085, .36), .5)
    return m


def khu_d(group, m):
    """Khu D: năm tầng, hiên hai mặt, sảnh khoa ở giữa, hai phòng thí nghiệm lớn ở hai đầu (sơ đồ thoát hiểm 160643)."""
    m = palette_d(m)
    hall = BlockD(group, m, 'd', 'Khu D', base=.75, rise=3.5, walls=m.brick, lit=.38, seed=4)
    kit = m.kit
    hall.titles = {'D-VPK': 'P. THƯ KÝ KHOA', 'D201': 'BM ĐIỆN TỬ CÔNG NGHIỆP', 'D202': 'BM TỰ ĐỘNG ĐIỀU KHIỂN', 'D101': 'PTN ĐIỆN TỬ', 'D102': 'PTN KỸ THUẬT SỐ'}
    x0, x1, x2, x3 = -50.5, -48.3, -38.3, -36.0
    n0, n1, s0, s1 = -235.0, -231.4, -189.6, -186.0
    g0, g1 = -215.4, -205.6  # sảnh khoa
    top = hall.h(5)
    core = [(x1, -42.0, n0, n1), (x1, -42.0, s0, s1)]
    step = (s0 - n1) / 4
    exits = (('W', x0, -210.5, 4.5), ('E', x3, -210.5, 2.4), ('W', x0, -192.6, 1.5), ('E', x3, -227.0, 1.5), ('E', x3, -193.4, 1.5))
    for i in range(5):
        floors = [(x0, x1, n0, s1), (x2, x3, n0, s1), (-42.0, x2, n0, n1), (-42.0, x2, s0, s1)]
        if i == 0:
            hall.row(0, (x1, x2, n1, g0), 'W', [(n1, -219.0, 'D101', 'hi', 'lop'), (-219.0, g0, 'WC-D1', 'out', 'wc')], building='Khu D')
            hall.row(0, (x1, x2, g1, s0), 'W', [(g1, -201.6, 'D-VPK', 'out', 'van-phong'), (-201.6, s0, 'D102', 'lo', 'lop')], building='Khu D')
            floors.append((x1, x2, g0, g1))
        elif i == 1:
            hall.row(1, (x1, x2, n1, s0), 'W', [(n1, -221.0, 'D203', 'hi', 'lop'), (-221.0, -215.4, 'D201', 'out', 'van-phong'), (-215.4, -211.6, 'WC-D2', 'out', 'wc'),
                                               (-211.6, -206.0, 'D202', 'out', 'van-phong'), (-206.0, -197.8, 'D204', 'hi', 'lop'), (-197.8, s0, 'D205', 'lo', 'lop')], building='Khu D')
        else:
            hall.row(i, (x1, x2, n1, s0), 'W', [(n1 + k * step, n1 + (k + 1) * step, f'D{i + 1}0{k + 1}', 'lo' if k % 2 else 'hi', 'lop') for k in range(4)], building='Khu D')
        entries = [(x1 - .1, x1 + .1, n0, n1), (x1 - .1, x1 + .1, s0, s1)]
        hall.region(i, floors, holes=core if i else [], closed=[(x1, x2, n1, s0), (x0, x3, n0 - 1, n0), (x0, x3, s1, s1 + 1)], entries=entries, rails=i > 0)
        hall.tubes(i, [((x0 + x1) / 2, z) for z in range(-233, -187, 5)] + [((x2 + x3) / 2, z) for z in range(-231, -187, 9)], every=2, tint='f4f6ff', high=None if i < 4 else top - .02)
        if i < 4:
            hall.ustair(i, core[0], 'W', sides=('wall', 'wall', 'wall'), cap=i == 3)
            hall.ustair(i, core[1], 'W', up='R', sides=('wall', 'wall', 'wall'), cap=i == 3)
    zs = [n1 + k * step / 2 for k in range(9)]
    body, fine = hall.body, hall.fine
    for x in (x0 + .10, x3 - .10):
        for z in zs:
            low = (hall.h(2) if x < -45 else hall.h(1)) - .4 if abs(z + 210.5) < .1 else 0  # chừa lối vào sảnh và bảng tên
            span(body, x - .22, x + .22, z - .22, z + .22, low, top, m.mintpost)
            solid(x - .22, x + .22, z - .22, z + .22, low, top)
    for x, s in ((x1, -1), (x2, 1)):  # trụ áp tường cùng màu
        for z in zs:
            if not g0 < z < g1:
                span(body, min(x, x + s * .12), max(x, x + s * .12), z - .26, z + .26, .75, top - .28, m.mintpost)
    for i in range(5):
        for x in (x0, x3):
            for a, b in zip(zs, zs[1:]):
                hall.blades(i, x, a + .3, b - .3)
    # Hiên trệt: lan can thanh ngang giữa các trụ, chừa lối lên xuống.
    h = hall.base
    for face, x in (('W', x0), ('E', x3)):
        stops = [(z - r, z + r) for f, _, z, r in exits if f == face]
        a = n1
        for lo, hi in sorted(stops) + [(s0, s0)]:
            if lo - a > .3:
                hall.bars(h, x, a, x, lo, (.22, .42, .62, .82, 1.04))
                span(body, x - .08, x + .08, a, lo, 0, h + .10, m.trim)
                solid(x - .08, x + .08, a, lo, 0, h + 1.06)
            a = hi
    for face, x, z, r in exits:
        side = Side((x0, x3, z - r, z + r), face)
        main = face == 'W' and r > 3
        stone = m.darkstep if main else m.rosegranite
        n, tread = 5, .33
        for k in range(n):
            side.box(body, 0, 2 * r, 0, tread * (n - k), h * k / n, h * (k + 1) / n - (0 if k < n - 1 else .002), stone)
        (xa, za), (xb, zb) = side.at(0, 0), side.at(2 * r, tread * n)
        level(min(xa, xb), max(xa, xb), min(za, zb), max(za, zb), *((h, 0) if face == 'E' else (0, h)), across=True)
        for u in (0, 2 * r):  # thành bậc trắng xuôi dốc, tay vịn thanh ngang
            for k in range(n):
                side.box(body, u - .10, u + .10, tread * k, tread * (k + 1), 0, h * (n - k) / n + .42, m.trim)
            side.block(u - .10, u + .10, 0, tread * n, 0, h + .5)
            if main:
                p, q = side.at(u, 0), side.at(u, tread * n)
                for up in (.62, .80, 1.0):
                    fine.tube([(p[0], -p[1], h + up), (q[0], -q[1], up)], .024, m.rod, 6)
                for t in (0, .5, 1):
                    fine.tube([(p[0] + (q[0] - p[0]) * t, -p[1] - (q[1] - p[1]) * t, h * (1 - t)), (p[0] + (q[0] - p[0]) * t, -p[1] - (q[1] - p[1]) * t, h * (1 - t) + 1.0)], .024, m.rod, 6)
    # Mái đón xanh nhạt trên hai trụ và bảng tên khoa.
    high = hall.h(1) - .30
    span(body, x0 - 3.4, x0 - .06, -216.4, -204.6, high - .26, high + .20, m.porch)
    span(body, x0 - 3.3, x0 - .06, -216.3, -204.7, high - .28, high - .26, m.slats)
    for z in (-215.9, -205.1):
        span(body, x0 - 2.96, x0 - 2.54, z - .21, z + .21, 0, high - .26, m.mintpost)
        solid(x0 - 2.96, x0 - 2.54, z - .21, z + .21)
    for z in (-213, -208):
        fine.tube([(x0 - 1.7, -z, high - .28), (x0 - 1.7, -z, high - .33)], .16, m.tube, 14)
    lamps.append([x0 - 1.7, high - 1.0, -210.5, 13, 9, 'f2f5ff'])
    sign = Side((x0 - 3.0, x3, -214.6, -206.4), 'W')
    sign.box(fine, 0, 8.2, .16, .26, high + .24, high + 1.72, m.signblue)
    for u in (1.2, 4.1, 7.0):
        sign.box(fine, u - .03, u + .03, .10, .16, high + .1, high + 1.5, kit.steel)
    for a, b, c, d in ((0, 8.2, high + .24, high + .30), (0, 8.2, high + 1.66, high + 1.72)):
        sign.box(fine, a, b, .26, .28, c, d, m.trim)
    badge(fine, sign, .85, .285, high + .98, 1.12, m.logo)
    for words, y, size, wide in (('TRƯỜNG ĐẠI HỌC CÔNG NGHỆ KỸ THUẬT TP. HỒ CHÍ MINH', 1.46, .15, 6.0), ('KHOA ĐIỆN - ĐIỆN TỬ', 1.02, .44, 6.2), ('FACULTY OF ELECTRICAL & ELECTRONICS ENGINEERING', .56, .17, 6.2)):
        lettering(group, words, sign, 4.75, .265, high + y, wide, size, kit.letter, kit.bold)
    lamps.append([x0 - 5.0, high + 1.9, -210.5, 11, 7, 'fff3dc'])
    # Trong sảnh: vách kính hai mặt có lối mở, quầy tiếp tân vàng, tủ cúp, màn hình, ghế chờ.
    for x in (x1 - .1, x2 + .1):
        for a, b in ((g0, -212.2), (-208.8, g1)):
            span(body, x - .03, x + .03, a, b, h + .06, h + 2.5, m.clear)
            for z in (a, (a + b) / 2, b):
                span(fine, x - .05, x + .05, z - .04, z + .04, h, h + 2.6, m.chrome)
            solid(x - .06, x + .06, a, b, h, h + 2.6)
        span(fine, x - .05, x + .05, g0, g1, h + 2.5, h + 2.62, m.chrome)
        span(body, x - .06, x + .06, g0, g1, h + 2.62, hall.h(1) - .28, m.wall)
    span(body, -46.6, -42.8, -206.7, -206.0, h, h + 1.05, m.oak)
    span(body, -46.7, -42.7, -206.85, -205.95, h + 1.05, h + 1.10, m.granite)
    solid(-46.7, -42.7, -206.85, g1, h, h + 1.1)
    span(body, -46.2, -40.6, g0 + .02, g0 + .42, h, h + 2.1, m.oak)
    for k in range(6):
        for y in (.55, 1.0, 1.45):
            a = -45.9 + k * .92
            fine.tube([(a + .2, -(g0 + .47), h + y), (a + .2, -(g0 + .47), h + y + .12), (a + .2, -(g0 + .47), h + y + .30)], [.03, .02, .09], kit.gold, 8)
    solid(-46.2, -40.6, g0, g0 + .5, h, h + 2.1)
    span(body, -45.4, -43.6, g1 - .06, g1 - .02, h + 1.55, h + 2.55, m.black)
    for z in (-213, -208.6):
        for x in (-45.8, -41.4):
            span(fine, x - .6, x + .6, z - .6, z + .6, hall.h(1) - .34, hall.h(1) - .28, m.tube)
    lamps.append([-43.4, hall.h(1) - .9, -210.5, 15, 10, 'f1f5ff', 2])
    # Đầu hồi gạch thẻ đỏ nâu, đai trắng từng tầng, cửa sổ khung đen.
    for z0, z1 in ((n0 - .26, n0), (s1, s1 + .26)):
        span(body, x0 + 2.4, x3, z0, z1, 0, top + .5, m.tileskin)
        solid(x0, x3, z0, z1)
        side = Side((x0, x3, z0, z1), 'N' if z0 < -200 else 'S')
        flip = (lambda u: side.length - u) if side.face == 'N' else (lambda u: u)
        # Buồng thang góc tây ốp kính khung trắng.
        a, b = sorted((flip(0), flip(2.4)))
        for i in range(5):
            y = hall.h(i)
            side.box(body, a, b, -.26, .06, y - .5, y + .42, m.trim)
            side.box(body, a, b, -.16, -.12, y + .42, y + 3.0, kit.glass)
            for q in (a + .05, (a + b) / 2, b - .05):
                side.box(body, q - .05, q + .05, -.2, .0, y + .42, y + 3.0, m.trim)
            side.box(body, a, b, -.2, .0, y + 1.6, y + 1.68, m.trim)
        side.box(body, a, b, -.26, .06, top - .5, top + .5, m.trim)
        side.box(body, a, b, -.26, .02, 0, .3, m.trim)
        for i in range(5):
            y = hall.h(i)
            c, d = sorted((flip(2.4), flip(side.length)))
            if i:
                side.box(body, c, d, 0, .05, y - .16, y - .02, m.trim)
            for u, wide, low, tall in ((4.6, 1.5, 1.0, 1.35), (7.9, .5, 1.05, 1.0), (11.2, 1.5, 1.0, 1.35)):
                u = flip(u)
                side.box(body, u - wide / 2, u + wide / 2, 0, .02, y + low, y + low + tall, kit.pane(.10))
                for q0, q1, r0, r1 in ((-wide / 2, wide / 2, low - .05, low), (-wide / 2, wide / 2, low + tall, low + tall + .05), (-wide / 2, -wide / 2 + .05, low, low + tall), (wide / 2 - .05, wide / 2, low, low + tall), (-.02, .02, low, low + tall)):
                    side.box(body, u + q0, u + q1, .0, .05, y + r0, y + r1, kit.frame)
    for z0, z1 in ((n0, n1 - .2), (s0 + .2, s1)):  # buồng thang phía đường: khung trắng, kính suốt
        for i in range(5):
            y = hall.h(i)
            span(body, x0 - .06, x0 + .2, z0, z1, y - .5 if i else 0, y + .42, m.trim)
            span(body, x0 + .05, x0 + .09, z0, z1, y + .42, y + 3.0, kit.glass)
            span(body, x0 - .02, x0 + .16, z0, z1, y + 1.6, y + 1.68, m.trim)
            for k in range(4):
                z = z0 + .06 + (z1 - z0 - .12) * k / 3
                span(body, x0 - .04, x0 + .18, z - .06, z + .06, y + .42, y + 3.0, m.trim)
            solid(x0, x0 + .2, z0, z1, y - .4, y + 3.2)
        span(body, x3 - .2, x3, z0, z1, 0, h + .5, m.trim)
        hall.bars(h, x3, z0, x3, z1, (.62, .82, 1.04))
        solid(x3 - .2, x3, z0, z1, 0, h + 1.06)
    roof = Mesh('Khu D · mái tôn xanh ngọc', group)
    a0, a1, b0, b1 = x0 - .9, x3 + .9, n0 - .6, s1 + .6
    span(roof, a0, a1, b0, b1, top - .06, top + .1, m.trim)
    for q in ((a0, a1, b0, b0 + .2), (a0, a1, b1 - .2, b1), (a0, a0 + .2, b0, b1), (a1 - .2, a1, b0, b1)):
        span(roof, *q, top, top + .6, m.trim)
    mid = (a0 + a1) / 2
    for s, x in ((-1, a0 + .3), (1, a1 - .3)):
        quad = [(x, b0 + 5.2, top + .5), (x, b1 - 5.2, top + .5), (mid, b1 - 5.2, top + 2.5), (mid, b0 + 5.2, top + 2.5)]
        sheet(roof, quad if s < 0 else quad[::-1], m.ribx)
    for z in (b0 + 5.2, b1 - 5.2):
        tri = [(a0 + .3, z, top + .1), (a1 - .3, z, top + .1), (a1 - .3, z, top + .5), (mid, z, top + 2.5), (a0 + .3, z, top + .5)]
        sheet(roof, tri if z > -200 else tri[::-1], m.trim)
    for z in (n0 + 1.6, s1 - 1.6):
        for x in (-46.5, -44.6):
            roof.tube([(x, -z + 1.0, top + .85), (x, -z - 1.0, top + .85)], .48, kit.steel, 12)
    roof.finish()
    hall.finish()


def build(group, kit):
    m = Decor(kit)
    hall = Hall(group, m, 'a', 'Khu A', base=.2, rise=3.6, lit=.42)
    decks(group, m, hall)
    ring(group, m, hall)
    west_and_east(group, m, hall)
    canopies(group, m, hall)
    courts(group, m, hall)
    auditorium(group, m, hall)
    hall.finish()
    khu_d(group, m)
    views.update({
        'san-nho': [9.9, 1.79, -161.2, .72, .06], 'tret-06': [-10.5, 1.89, -176.0, -1.45, .02], 'tang-2-06': [2.4, 5.49, -175.0, math.pi - .5, -.05],
        'tang-3-06': [-5.2, 9.09, -184.4, -.62, -.10], 'san-cay': [3.5, 1.79, -183.6, 0, .09], 'san-tang-2': [-7.6, 5.49, -158.4, -.72, -.10]})
    sounds.extend([{'type': 'step', 'position': [3.5, 5.6, -178.0], 'half': [1, 1, 1]}, {'type': 'trigger', 'position': [-12.4, 1.7, -171.0], 'half': [6, 2, 2.2]},
                   {'type': 'trigger', 'position': [19.0, 1.7, -171.0], 'half': [6, 2, 2.2]}, {'type': 'insects', 'position': [3.5, 2.1, -167.0], 'half': [1, 1, 1]}])
    return group
