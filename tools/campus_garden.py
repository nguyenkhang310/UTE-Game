"""Quãng từ mặt sau tòa Trung tâm tới Hội trường và Khu A: đường cong, dốc cỏ, vườn hoa có hồ súng.

Mép đường, lối vườn hình chữ X, hồ và hàng cây đo trên ảnh vệ tinh; cây hoa, chậu, đèn, trụ cứu
hỏa và xe đỗ theo ảnh chụp ngày 01/12/2026 và cảnh flycam trong tour VR360. Riêng bề ngang vườn
hoa co còn khoảng ba phần tư vì đường phía tây của bản đồ nằm gần hơn ngoài đời.
"""
import math
import random

import numpy as np

from campus_kit import emissive, lamp, lamps, level, paved, place, props, rng, sheet, solid, span
from campus_mesh import Mesh, strip, surface, tiled

NORTH = [(-55.0, -112.2), (-48, -112.0), (-40, -111.5), (-32, -110.4), (-25, -108.7), (-20.6, -107.3), (-18.6, -108.0), (-16.8, -109.7), (-14, -110.0), (54.4, -110.0)]
SOUTH = [(-55.0, -103.8), (-48, -103.6), (-40, -103.0), (-32, -101.7), (-25, -100.2), (-19, -98.9), (-14, -98.2), (-8, -98.0), (54.4, -98.0)]
POND = (-33.6, -129.6)
# Bốn nhánh lối đá: từ bờ hồ ra sảnh trệt, dãy Tây, góc đường tây và vỉa hè trước Hội trường.
PATHS = [[(-29.6, -132.6), (-26.4, -136.0), (-25.6, -140.0), (-25.4, -144.2)], [(-37.4, -132.8), (-41.6, -136.4), (-45.6, -139.6), (-46.6, -144.0)],
         [(-37.6, -126.8), (-42.4, -123.0), (-47.6, -119.4), (-51.4, -112.6)], [(-29.8, -126.4), (-25.6, -122.6), (-22.4, -117.6), (-20.0, -109.0)]]


def along(points, step):
    """Các điểm cách đều trên đường gấp khúc, kèm góc hướng đi."""
    out, carry = [], 0.0
    for (xa, za), (xb, zb) in zip(points, points[1:]):
        length = math.hypot(xb - xa, zb - za)
        s = carry
        while s < length:
            t = s / length
            out.append((xa + (xb - xa) * t, za + (zb - za) * t, math.atan2(-(zb - za), xb - xa)))
            s += step
        carry = s - length
    return out


def smooth(points, n=7):
    """Làm mềm đường gấp khúc theo Catmull-Rom."""
    p = [points[0], *points, points[-1]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for k in range(n):
            t = k / n
            out.append(tuple(.5 * (2 * b[i] + (c[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t * t + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t ** 3) for i in (0, 1)))
    return [*out, points[-1]]


def ribbon(mesh, left, right, h, mat):
    for a, b, c, d in zip(left, left[1:], right[1:], right):
        sheet(mesh, [(*d, h), (*c, h), (*b, h), (*a, h)], mat)


def offset(points, d):
    out = []
    for i, (x, z) in enumerate(points):
        (xa, za), (xb, zb) = points[max(0, i - 1)], points[min(len(points) - 1, i + 1)]
        n = math.hypot(xb - xa, zb - za) or 1
        out.append((x - (zb - za) / n * d, z + (xb - xa) / n * d))
    return out


def kerbing(mesh, points, mat, gaps=(), wide=.18, high=.14):
    for (xa, za), (xb, zb) in zip(points, points[1:]):
        length = math.hypot(xb - xa, zb - za)
        n = max(1, round(length / 2.4))
        for k in range(n):
            a, b = k / n, (k + 1) / n
            x, z = xa + (xb - xa) * (a + b) / 2, za + (zb - za) * (a + b) / 2
            if any(g0 < x < g1 for g0, g1 in gaps):
                continue
            mesh.box((x, -z, high / 2), (length / n + .02, wide, high), mat, angle=math.atan2(-(zb - za), xb - xa))


def rear_road(kit, roads, marks, zebra):
    """Đường sau tòa Trung tâm: hai mép cong khác nhau, tim vàng đứt, dải đỗ xe bên phía tòa nhà."""
    north, south = smooth(NORTH[:-2]) + NORTH[-2:], smooth(SOUTH[:-2]) + SOUTH[-2:]
    xs = sorted({round(p[0], 3) for p in north} | {round(p[0], 3) for p in south})
    # Mép bắc có mũi bo quanh x = -20 nên nội suy theo x cho cả hai mép.
    at = lambda line, x: float(np.interp(x, [p[0] for p in line], [p[1] for p in line]))
    for a, b in zip(xs, xs[1:]):
        if b - a > .01:
            sheet(roads, [(a, at(south, a), .006), (b, at(south, b), .006), (b, at(north, b), .006), (a, at(north, a), .006)], kit.asphalt)
    kerbing(roads, north, kit.kerb, gaps=[(-52.8, -50.0), (-21.2, -18.8), (-8.2, -5.4), (11.8, 15.0), (26.4, 29.4)])
    kerbing(roads, south, kit.kerb, gaps=[(-41.2, -38.4), (-2.6, 9.6), (38.4, 41.2)])
    mid = lambda x: (at(north, x) + at(south, x)) / 2 if x < -22 else -105.0
    line = lambda x: at(north, x) + .32 if x < -23 else -109.6
    edge = lambda x: at(south, x) - .32 if x < -14 else -101.4
    x = -54.0
    while x < 53:
        a, b = (x, mid(x)), (x + 2, mid(x + 2))
        marks.box(((a[0] + b[0]) / 2, -(a[1] + b[1]) / 2, .012), (2.0, .13, .010), kit.yellow, angle=math.atan2(-(b[1] - a[1]), 2.0))
        for f, long, step in ((line, 1.0, 1), (edge, 1.0 if x < -14 else .5, 1)):
            for q in range(5):
                u = x + q
                marks.box((u + .5, -(f(u) + f(u + 1)) / 2, .012), (long + .02, .12, .010), kit.paint, angle=math.atan2(-(f(u + 1) - f(u)), 1.0))
        x += 5
    for x in np.arange(-12.4, 51, 5.4):  # vạch chia ô đỗ xe
        span(marks, x - .05, x + .05, -101.3, -98.3, .007, .015, kit.paint)
    zebra(kit, marks, -50.6, -107.9, 7.4, 2.8, 'z')
    zebra(kit, marks, 50.2, -104.0, 11.0, 2.8, 'z')
    for x, z in ((-30.5, -104.6), (3.4, -103.0), (28.2, -107.2)):  # nắp hố ga
        span(marks, x - .55, x + .55, z - .4, z + .4, .007, .02, kit.steel)
        for k in range(7):
            span(marks, x - .5 + k * .15, x - .44 + k * .15, z - .34, z + .34, .02, .023, kit.dark)
    paved.extend([[-55, -40, -112, -103.6], [-40, -27, -111, -101.6], [-27, -16, -108.4, -99.6], [-16, 54.4, -110, -98]])


def verge(kit, walks):
    """Hai bên đường: dốc cỏ và hàng sứ sau tòa Trung tâm, hàng hoàng nam và hàng rào cây phía Khu A."""
    pick = random.Random(77)
    span(walks, -10, 54.3, -97.9, -96.5, -.05, .06, kit.paver)
    span(walks, -2.4, 9.4, -96.5, -78.2, -.05, .05, kit.concrete)
    for x in (-39.9, 39.9):
        span(walks, x - 1.2, x + 1.2, -103.0 if x < 0 else -98.0, -89.3, -.05, .045, kit.concrete)
        paved.append([x - 1.2, x + 1.2, -103.0 if x < 0 else -98.0, -89.3])
    span(walks, -55.0, -53.12, -103.6, -88.9, -.05, .05, kit.slate)
    span(walks, -7.8, -5.6, -116.2, -109.9, -.05, .045, kit.concrete)
    span(walks, 12.4, 14.6, -116.2, -109.9, -.05, .045, kit.concrete)
    span(walks, 26.8, 29.0, -154.0, -109.9, -.05, .05, kit.concrete)
    paved.extend([[-10, 54.3, -97.9, -96.5], [-2.4, 9.4, -96.5, -78.2], [-55.0, -53.1, -103.6, -88.9], [-7.8, -5.6, -116.2, -109.9], [12.4, 14.6, -116.2, -109.9], [26.8, 29.0, -154.0, -109.9]])
    # Phía tòa Trung tâm: sứ trắng già, bụi tròn, cột đèn, hàng cục nóng máy lạnh sát chân nhà.
    for x in (-49.5, -45.2, -34.6, -30.4, -22.6, -17.8, -12.8, -6.8, 13.4, 18.2, 23.6, 29.4, 34.6, 45.2, 49.6):
        place('su', x, -93.4 + pick.uniform(-1.4, 1.2), x, pick.uniform(1.45, 1.95), .3)
    for x in np.arange(-50, 53, 3.1):
        if -41.6 < x < -38 or -3.4 < x < 10.4 or 38 < x < 41.6:
            continue
        place('bui-tron', x, -95.2 + pick.uniform(-.25, .25) - (0 if x > -14 else 1.4), x, pick.uniform(.95, 1.25), .42)
    for x in (-24.0, 20.8, 32.0, -47.5):
        place('bui', x, -90.4 + pick.uniform(-.9, .9), x, pick.uniform(1.0, 1.4), .6)
    for x, z in ((-27.4, -89.6), (15.6, -89.8), (44.2, -91.2)):
        place('cau', x, z, x, pick.uniform(.9, 1.15), .2)
    units = Mesh('Dàn nóng máy lạnh sau tòa Trung tâm', walks.group)
    for x in [-11.2 + k * 1.05 for k in range(7)] + [10.6 + k * 1.05 for k in range(3)] + [14.5 + k * 1.05 for k in range(6)] + [-24.5 + k * 1.05 for k in range(7)]:
        z = -78.9 if abs(x) < 11.4 else -86.85
        span(units, x - .45, x + .45, z - .2, z + .2, .22, .92, kit.white)
        span(units, x - .32, x + .20, z - .22, z - .2, .30, .84, kit.dark)
        for s in (-.36, .36):
            span(units, x + s - .03, x + s + .03, z - .2, z + .2, 0, .22, kit.steel)
        solid(x - .45, x + .45, z - .2, z + .2, 0, .92)
    units.finish()
    # Phía Khu A: hàng rào cây sát lề, hoàng nam thẳng hàng, cau vua, trụ cứu hỏa.
    for xa, xb in ((-16.4, -8.4), (-5.0, 11.8), (15.2, 26.2), (29.6, 52.0)):
        hedge(xa, -110.9, xb, -110.9)
    x = -48.0
    while x < 26:
        z = -115.0 if x < -22 else -113.6
        if not (-22.6 < x < -17.6 or -9.2 < x < -4.2 or 11.0 < x < 16.0):
            place('hoangnam', x, z + pick.uniform(-.2, .2), x, pick.uniform(.98, 1.22), .22)
        x += 5.4
    for x in (31.0, 36.4, 41.8, 47.2):
        place('hoangnam', x, -111.9, x, pick.uniform(.7, .85), .2)
    for x, z in ((-45.4, -116.8), (-34.6, -116.6), (-28.6, -115.8), (-11.4, -115.4), (18.8, -115.6), (23.4, -119.0)):
        place('cau', x, z, x, pick.uniform(.85, 1.1), .2)
    for x, z, s in ((-13.8, -119.4, 1.1), (-15.6, -122.6, .8), (20.4, -121.2, 1.2), (18.0, -118.4, .85), (23.6, -115.6, .9), (-11.0, -117.8, .8)):
        place('bui', x, z, x, s, .5 * s)
    for x, z in ((14.0 + 3.2, -111.7), (-29.0, -111.6)):
        place('tru-nuoc', x, z, .4, 1.05, .2)
    # Dải cây giữa Hội trường và sân bê tông.
    for x, z in ((30.0, -116.5), (30.0, -123.0), (29.9, -130.0), (30.0, -137.0), (29.9, -144.0)):
        place('su' if int(-z) % 2 else 'bang', x + .2, z, z, 1.15 if int(-z) % 2 else .62, .22)


def hedge(xa, za, xb, zb, scale=1.0):
    length = math.hypot(xb - xa, zb - za)
    n = max(1, round(length / 2))
    yaw = math.atan2(-(zb - za), xb - xa)
    for i in range(n):
        t = (i + .5) / n
        x, z = xa + (xb - xa) * t, za + (zb - za) * t
        place('hang', x, z, yaw, length / n / 2 * scale)
        if abs(xb - xa) > .1 and abs(zb - za) > .1:
            solid(x - .5, x + .5, z - .5, z + .5, 0, .78)
    if abs(xb - xa) < .1 or abs(zb - za) < .1:
        solid(min(xa, xb) - .32, max(xa, xb) + .32, min(za, zb) - .32, max(za, zb) + .32, 0, .78)


def cars(kit):
    """Xe đỗ song song trong dải đỗ sau tòa Trung tâm và vài xe trên đường phía tây."""
    pick = random.Random(8)
    for i, x in enumerate((-9.6, 12.2, 17.6, 23.0, 28.4, 33.9, 44.7)):
        kind = (3, 0, 5, 2, 4, 1, 6)[i]
        place(f'xe{kind}', x, -99.8 + pick.uniform(-.12, .12), math.pi if i % 4 else 0, 1)
        solid(x - 2.2, x + 2.2, -100.8, -98.8, 0, 1.5)
    for i, z in enumerate((-146.0, -152.4, -171.0, -204.8, -221.0, -244.0)):
        place(f'xe{(i * 3 + 1) % 7}', -56.4, z, math.pi / 2 if i % 3 else -math.pi / 2, 1)
        solid(-57.4, -55.4, z - 2.2, z + 2.2, 0, 1.5)


def flower_garden(kit, group):
    """Vườn hoa có hồ súng nhỏ giữa đường, Hội trường và dãy Tây (ảnh 092348–092445)."""
    pick = random.Random(23)
    tile = surface('Gạch men xanh hồ súng', (.012, .18, .34), .2)
    water = surface('Nước hồ súng', (.010, .055, .065), .06, metal=.25)
    rim = tiled('Đá mài viền hồ', (.66, .53, .46), 'granite', .9)
    pads = [surface('Lá súng non', (.10, .24, .05), .7, double=True), surface('Lá súng ánh đỏ', (.115, .13, .045), .7, double=True)]
    rock = tiled('Đá non bộ', (.27, .255, .23), 'bark', 1.6)
    lilies = [surface('Hoa súng tím hồng', (.62, .10, .34), .6, double=True), surface('Hoa súng trắng', (.82, .80, .74), .6, double=True)]
    heart = surface('Nhụy hoa súng', (.80, .50, .04), .6)
    mesh = Mesh('Vườn hoa và hồ súng trước Khu A', group)
    cx, cz = POND
    wave = lambda t: 1 + .20 * math.cos(2 * t + .5) + .10 * math.sin(3 * t) + .05 * math.cos(5 * t + 1)

    def outline(grow, h):
        return [(cx + (4.5 * wave(i * math.tau / 60) + grow) * math.cos(i * math.tau / 60), cz + (2.9 * wave(i * math.tau / 60) + grow) * math.sin(i * math.tau / 60), h) for i in range(60)]

    rings = [outline(.40, .02), outline(.40, .50), outline(.02, .50), outline(.02, .30)]
    for a, b, mat in zip(rings, rings[1:], (tile, rim, tile)):
        for i in range(60):
            j = (i + 1) % 60
            sheet(mesh, [a[j], a[i], b[i], b[j]], mat)
    sheet(mesh, outline(.03, .34)[::-1], water)
    for i in range(84):  # lá súng nằm sát mặt nước, khuyết một khe
        t, r = i * 2.39996, math.sqrt((i + .6) / 84) * .90
        x, z = cx + 4.2 * r * wave(t) * math.cos(t), cz + 2.65 * r * wave(t) * math.sin(t)
        if math.hypot(x - cx + 1.4, z - cz) < 1.0:
            continue
        size, up = pick.uniform(.11, .22), .352 + (i % 4) * .003
        disk = [(x, z, up)] + [(x + size * math.cos(k * (math.tau - .5) / 10 + t), z + size * math.sin(k * (math.tau - .5) / 10 + t), up) for k in range(11)]
        sheet(mesh, disk[::-1], pads[i % 5 == 2])
        if i % 9 == 4:
            tone = lilies[i % 2]
            for ring, (long, lift) in enumerate(((.15, .07), (.10, .13))):
                for k in range(8):
                    a = (k + ring * .5) * math.tau / 8
                    sheet(mesh, [(x, z, up + .02), (x + long * .55 * math.cos(a - .32), z + long * .55 * math.sin(a - .32), up + .03 + lift * .6),
                                 (x + long * math.cos(a), z + long * math.sin(a), up + .03 + lift), (x + long * .55 * math.cos(a + .32), z + long * .55 * math.sin(a + .32), up + .03 + lift * .6)], tone)
            mesh.tube([(x, -z, up + .03), (x, -z, up + .09)], [.03, .015], heart, 6)
    # Gốc gỗ hóa thạch dựng giữa hồ.
    for i in range(7):
        a = i * 2.4
        x, z, tall = cx - 1.4 + .5 * math.cos(a), cz + .45 * math.sin(a), pick.uniform(.9, 2.3)
        mesh.tube([(x, -z, .25), (x + pick.uniform(-.2, .2), -z + pick.uniform(-.2, .2), .25 + tall * .55), (x + pick.uniform(-.25, .25), -z, .25 + tall)],
                  [.40, .28, .10], rock, 7, irregular=.34)
    for k in range(12):  # vật cản bám theo dáng hồ
        a, b = k * math.tau / 12, (k + .5) * math.tau / 12
        for t in (a, b):
            r = wave(t)
            x, z = cx + (4.5 * r + .1) * math.cos(t), cz + (2.9 * r + .1) * math.sin(t)
            solid(x - .55, x + .55, z - .55, z + .55, 0, 99)
    solid(cx - 3.2, cx + 3.2, cz - 2.0, cz + 2.0, 0, 99)
    # Lối đá xám: vòng quanh hồ và bốn nhánh cong chữ X.
    ring_in, ring_out = outline(.40, .045), outline(3.0, .045)
    for i in range(60):
        j = (i + 1) % 60
        sheet(mesh, [ring_in[i], ring_in[j], ring_out[j], ring_out[i]][::-1], kit.slate)
    curves = [smooth(path) for path in PATHS]
    for curve in curves:
        ribbon(mesh, offset(curve, -1.35), offset(curve, 1.35), .042, kit.slate)
        for (x, z), (u, w) in zip(curve[::3], curve[3::3] + [curve[-1]]):
            paved.append([min(x, u) - 1.1, max(x, u) + 1.1, min(z, w) - 1.1, max(z, w) + 1.1])
    paved.extend([[cx - 7.4, cx + 7.4, cz + 3.4, cz + 5.8], [cx - 7.4, cx + 7.4, cz - 5.8, cz - 3.4], [cx - 7.6, cx - 5.2, cz - 5, cz + 5], [cx + 5.2, cx + 7.6, cz - 5, cz + 5]])
    # Chậu hoa trắng nối đuôi hai bên lối và quanh hồ; hàng rào cây thấp phía sau chậu.
    busy = lambda x, z, own: any(math.hypot(x - p, z - q) < 1.75 for n, c in enumerate(curves) if n != own for p, q in c)
    for n, curve in enumerate(curves):
        for s in (-1, 1):
            for k, (x, z, a) in enumerate(along(offset(curve, s * 1.62), .82)):
                near = math.hypot((x - cx) / (4.5 + 3.4), (z - cz) / (2.9 + 3.4))
                if near < 1.02 or busy(x, z, n) or z > -112.9 or z < -143.4:
                    continue
                place('chau' if (k + n) % 3 else 'chau2', x, z, pick.uniform(0, 6), pick.uniform(.92, 1.15), .20)
            for x, z, a in along(offset(curve, s * 2.45), 2.0):
                near = math.hypot((x - cx) / (4.5 + 4.2), (z - cz) / (2.9 + 4.2))
                if near < 1.05 or busy(x, z, n) or z > -114.2 or z < -142.6:
                    continue
                place('hang', x, z, a, 1.0)
                solid(x - .55, x + .55, z - .55, z + .55, 0, .78)
    for grow, step, kinds in ((3.25, 34, ('chau', 'chau2')), (.72, 30, ('chau2', 'chau'))):
        for i in range(step):
            t = i * math.tau / step
            x, z = cx + (4.5 * wave(t) + grow) * math.cos(t), cz + (2.9 * wave(t) + grow) * math.sin(t)
            if grow > 1 and any(math.hypot(x - p, z - q) < 1.7 for c in curves for p, q in c):
                continue
            place(kinds[i % 3 == 0], x, z, t, pick.uniform(.9, 1.1), .20)
    # Gò cỏ thoai thoải giữa các nhánh.
    for x, z, rx, rz, tall in ((-35.8, -139.6, 6.4, 3.0, .55), (-45.6, -130.0, 4.6, 5.6, .60), (-24.0, -130.4, 3.0, 5.4, .50), (-35.6, -118.8, 7.6, 2.8, .55)):
        n = 26
        for k in range(6):
            a0, a1 = k / 6, (k + 1) / 6
            f = lambda r: tall * (1 - r * r) ** 2 - .02
            for i in range(n):
                p, q = i * math.tau / n, (i + 1) * math.tau / n
                quad = [(x + rx * r * math.cos(t), z + rz * r * math.sin(t), f(r)) for r, t in ((a0, p), (a1, p), (a1, q), (a0, q))]
                sheet(mesh, (quad if k else quad[1:])[::-1], kit.lawn)
        for i in range(int(-rx), int(rx) + 1):
            for j in range(int(-rz), int(rz) + 1):
                r = math.hypot(i / rx, j / rz)
                if r < .92 and tall * (1 - r * r) ** 2 > .05:
                    level(x + i - .5, x + i + .5, z + j - .5, z + j + .5, round(tall * (1 - r * r) ** 2, 3))
    # Cây: đa cổ thụ rễ phụ, liễu rủ, sứ già, bụi tròn, chuối cảnh quanh hồ.
    place('da', -48.0, -128.6, .7, 1.0, .9)
    for x, z, s in ((-39.6, -121.6, 1.15), (-27.0, -127.4, 1.1), (-30.0, -138.6, 1.2), (-41.4, -140.4, .95), (-22.4, -124.6, 1.05), (-34.8, -117.0, 1.0)):
        place('lieu', x, z, x, s, .22)
    for x, z, s in ((-36.4, -141.0, 1.5), (-20.9, -133.4, 1.35), (-44.0, -117.2, 1.4), (-28.0, -119.0, 1.3)):
        place('su', x, z, z, s, .24)
    for x, z, s in ((-39.4, -137.2, 1.9), (-24.6, -133.8, 1.5), (-43.2, -126.6, 1.6), (-30.8, -120.4, 1.4), (-20.6, -137.8, 1.7), (-50.2, -121.0, 1.5), (-51.0, -138.6, 1.6)):
        place('bui-tron', x, z, x, s, .5 * s)
    for i in range(16):
        t = i * math.tau / 16 + .15
        x, z = cx + (4.5 * wave(t) - .35) * math.cos(t), cz + (2.9 * wave(t) - .35) * math.sin(t)
        if i % 3 != 1:
            place('chuoi-canh', x, z, t, pick.uniform(.65, .95))
    for x, z in ((-21.6, -141.6), (-22.0, -143.0), (-50.6, -142.4), (-49.2, -143.0), (-19.6, -129.0), (-19.8, -139.2)):
        place('chuoi-canh', x, z, x, pick.uniform(1.0, 1.4))
    for x, z in ((-40.6, -128.8), (-26.6, -130.8), (-30.6, -123.2), (-44.4, -121.8), (-23.4, -119.8), (-28.6, -139.2), (-44.0, -139.2)):
        place('den5', x, z, pick.uniform(0, 3), 1, .14)
        lamp(x, 3.25, z, 24, 11, 'fff0d6')
    for x, z, yaw in ((-39.9, -124.4, .8), (-27.2, -134.8, -2.3), (-41.0, -132.6, 2.4)):
        place('ghe', x, z, yaw, 1, .55)
    # Rào chắn công trường xanh trắng bên kia đường phía tây (ảnh 092404, 092424).
    panel = surface('Tôn rào xanh lam', (.015, .19, .52), .5)
    for k in range(13):
        z = -139.0 + k * 1.95
        span(mesh, -66.6, -66.5, z - .97, z + .97, .05, 2.3, kit.zinc)
        span(mesh, -66.49, -66.47, z - .97, z + .97, .75, 1.55, panel)
        span(mesh, -66.75, -66.65, z - 1.0, z - .9, 0, 2.35, kit.steel)
    solid(-66.8, -66.4, -140, -114.6)
    mesh.finish()
