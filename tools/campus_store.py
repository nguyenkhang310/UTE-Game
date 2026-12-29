"""Tòa siêu thị sinh viên bên hông dãy A2: quán Synary ở góc đông nam, cửa hàng Thành Đạt ở đầu bắc.

Vị trí và mái đỏ nâu theo ảnh vệ tinh. Mặt đứng, bậc đá đen, bồn hoa và nội thất Synary theo ảnh khách chụp ngày khai trương
và trong quán. Nội thất Thành Đạt theo ảnh 360 của cửa hàng tiện lợi cùng chỗ đó (trần xám đèn tuýp, kệ đen, bàn gỗ ghế nhựa đỏ, xanh).
Chỗ ngồi, quầy và kệ xếp lại cho vừa phòng nên khoảng cách là ước lượng.
"""
import copy
import math

import bpy
import numpy as np

import campus_signs as signs
from campus_beehive import halo
from campus_halls import finishes
from campus_kit import Side, classes, emissive, lamp, lamps, lettering, level, passes, paved, props, sealed, solid, span, views
from campus_mesh import Mesh, packed_image, surface, tiled
from campus_rooms import Room, limewash, openwall, pattern

RECT = (-104.6, -75.6, -68.4, -36.8)
FLOOR, SLAB, ROOF = .45, 4.55, 8.35
DEEP = 16.57  # bốn nhịp phía nam, cũng là chiều sâu hai cửa hàng
PITCH = (RECT[3] - RECT[2]) / 8  # nhịp cột mặt đông
SYNARY = (RECT[1] - DEEP, RECT[1], RECT[3] - 4 * PITCH, RECT[3])
SHOP = (RECT[1] - DEEP, RECT[1], RECT[2] + .37, RECT[2] + 3 * PITCH)


def lattice(name, cells=6, size=384):
    """Vách kim loại đen đục lỗ lục giác, phần lỗ trong suốt."""
    rows = round(cells / math.sqrt(3) * 2 / 2) * 2
    y, x = np.mgrid[:size, :size] / size
    x, y = x * cells, y * rows * 1.5 / math.sqrt(3)
    near = np.full((size, size), 9.0)
    for j in range(-1, rows + 1):
        for i in range(-1, cells + 1):
            dx, dy = np.abs(x - (i + .5 * (j % 2) + .25)), np.abs(y - (j + .5) * 1.5 / math.sqrt(3))
            near = np.minimum(near, np.maximum(dx, dx * .5 + dy * math.sqrt(3) / 2))
    alpha = (near > .39).astype(np.float32)
    rgba = np.dstack([np.full((size, size, 3), .10), alpha])
    image = bpy.data.images.new(name, size, size, alpha=True)
    image.pixels.foreach_set(rgba[::-1].astype(np.float32).ravel())
    image.update()
    image.pack()
    mat = surface(name, (.02, .02, .022), .5, image=image, metres=.84, opacity=.99, double=True)
    nodes = mat.node_tree.nodes
    mat.node_tree.links.new(nodes.get('Image Texture').outputs['Alpha'], nodes.get('Principled BSDF').inputs['Alpha'])
    mat['leafCutout'] = True
    return mat


def palette(m):
    m = copy.copy(finishes(m))
    m.cream = tiled('Sơn kem xám tòa siêu thị', (.70, .69, .655), 'paint', 3.2)
    m.pier = tiled('Cột sơn xám xanh tòa siêu thị', (.40, .43, .455), 'paint', 3.0)
    m.greybrick = tiled('Gạch thẻ xám tòa siêu thị', (.40, .39, .385), 'brick', 1.5, size=512)
    m.maroon = surface('Mái phẳng đỏ nâu', (.115, .026, .022), .8)
    m.fascia = surface('Hộp biển xanh đen Synary', (.014, .022, .092), .5)
    m.step = tiled('Đá đen bậc quán', (.13, .13, .14), 'granite', 1.2, .35)
    m.film = surface('Phim xanh chân cửa sổ', (.03, .22, .48), .3)
    m.planks2 = pattern('Sàn gỗ xám nâu Synary', (.46, .39, .33), 2.4, .5, cols=2, rows=14, seam=(.24, .20, .17), width=.006, vary=.06, cloud=.10, stagger=True)
    m.void = limewash('Trần sơn đen Synary', (.105, .108, .115))
    m.creamwall = limewash('Tường kem Synary', (.86, .815, .72))
    m.lath = surface('Nội thất · nan gỗ sáng Synary', (.54, .345, .165), .5)
    m.ribbed = surface('Nội thất · gỗ nhạt mặt quầy', (.52, .45, .36), .5)
    m.osb = tiled('Ván OSB quán', (.68, .50, .28), 'granite', .9, .7)
    m.hexmetal = lattice('Vách lục giác đen Synary')
    m.oakboard = pattern('Gỗ sồi đèn Synary', (.66, .50, .33), 2.4, .5, cols=2, rows=6, seam=(.40, .27, .16), width=.006, vary=.04, cloud=.12)
    m.halo = emissive('Vòng đèn lục giác', (.96, .98, 1.0), 2.6)
    m.bulb = emissive('Bóng đèn mây tre', (1.0, .66, .30), 3.2)
    m.rattan = surface('Nội thất · mây tre đan', (.50, .32, .13), .75, double=True)
    m.beigetile = pattern('Gạch be cửa hàng', (.68, .645, .585), 1.0, .32, cols=2, seam=(.50, .47, .42), width=.008, vary=.02, cloud=.05)
    m.greyceil = pattern('Trần xám cửa hàng', (.565, .575, .58), 2.4, .85, cols=2, rows=2, seam=(.42, .43, .44), width=.01, vary=.012)
    m.paleblue = surface('Nội thất · dải xanh nhạt cửa hàng', (.25, .55, .74), .5)
    return m


def arch(room, along, fixed, a0, a1, mat, high=3.35, wide=2.0, spring=1.35, d=0.0):
    """Vách lục giác có ô vòm ở giữa. `along`: 'u' (vách chạy theo u tại v = fixed) hoặc 'v'."""
    P = (lambda a, h: (a, fixed, h)) if along == 'u' else (lambda a, h: (fixed, a, h))
    mid, r = (a0 + a1) / 2, wide / 2
    room.poly([P(a0, 0), P(mid - r, 0), P(mid - r, high), P(a0, high)], mat, both=False)
    room.poly([P(mid + r, 0), P(a1, 0), P(a1, high), P(mid + r, high)], mat, both=False)
    n = 14
    ring = [(mid + r * math.cos(math.pi * k / n), spring + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
    for (p, h), (q, g) in zip(ring, ring[1:]):
        room.poly([P(q, g), P(p, h), P(p, high), P(q, high)], mat, both=False)
    room.t([P(a, h) for a, h in [(mid + r, 0), *ring, (mid - r, 0)]], .03, room.m.black, 6)
    for a in (a0, a1):
        room.t([P(a, 0), P(a, high)], .028, room.m.black, 4)
    room.t([P(a0, high), P(a1, high)], .028, room.m.black, 4)


def shade(room, u, v, h, m):
    """Đèn mây tre loe treo trên quầy."""
    room.t([(u, v, h + .1), (u, v, 3.7)], .006, m.black, 3)
    room.t([(u, v, h + .12), (u, v, h + .06), (u, v, h - .04)], [.05, .20, .40], m.rattan, 14)
    room.t([(u, v, h + .02), (u, v, h - .06)], .05, m.bulb, 8)


def building(group, m, mesh):
    kit = m.kit
    x0, x1, z0, z1 = RECT
    east, south, west, north = (Side(RECT, f) for f in 'ESWN')
    # Bệ, sàn giữa hai tầng, mái phẳng chìa rộng.
    span(mesh, x0, x1, z0, z1, 0, FLOOR - .03, m.step)
    span(mesh, x0, x1, z0, z1, SLAB - .35, SLAB, m.cream)
    span(mesh, x0 - 1.25, x1 + 1.25, z0 - 1.25, z1 + 1.25, ROOF, ROOF + .55, m.cream)
    span(mesh, x0 - 1.0, x1 + 1.0, z0 - 1.0, z1 + 1.0, ROOF + .55, ROOF + .60, m.maroon)
    span(mesh, x0 + .3, x1 - .3, z0 + .3, z1 - .3, SLAB, SLAB + .02, kit.dark)
    # Cột và khung hai tầng.
    for side, n in ((east, 8), (south, 7), (west, 8), (north, 7)):
        L = side.length
        for k in range(n + 1):
            u = min(L - .35, max(.35, L * k / n))
            side.box(mesh, u - .35, u + .35, -.35, .18, 0, SLAB + .55, m.pier)
            side.box(mesh, u - .35, u + .35, -.35, .18, SLAB + .55, ROOF, m.cream)
            side.box(mesh, u - .42, u + .42, -.35, .25, SLAB + .50, SLAB + .62, m.cream)
            side.block(u - .35, u + .35, -.35, .18)
        for k in range(n):
            a, b = L * k / n + .35, L * (k + 1) / n - .35
            side.box(mesh, a, b, -.22, .02, SLAB - .25, SLAB + .52, m.greybrick)
            side.box(mesh, a, b, -.22, .0, ROOF - .55, ROOF, m.cream)
            low, high = SLAB + .52, ROOF - .55
            side.box(mesh, a, b, -.16, -.12, low + .72, high, kit.pane(.20))
            side.box(mesh, a, b, -.16, -.12, low, low + .72, m.film if side in (east, south) else kit.glass)
            for q in range(6):
                u = a + (b - a) * q / 5
                side.box(mesh, u - .028, u + .028, -.18, -.04, low, high, m.white)
            for y in (low, low + .70, low + 1.95, high - .06):
                side.box(mesh, a, b, -.18, -.04, y, y + .055, m.white)
    # Hai mặt không có cửa hàng: tường kem, vài cửa sổ mờ.
    for side, spans in ((west, [(0, west.length)]), (north, [(0, north.length)]), (south, [(0, south.length - DEEP)])):
        for a, b in spans:
            side.box(mesh, a, b, -.24, -.02, FLOOR, SLAB - .25, m.cream)
            side.block(a, b, -.3, 0, 0, SLAB)
            n = max(1, round((b - a) / 4.1))
            for k in range(n):
                u = a + (b - a) * (k + .5) / n
                side.box(mesh, u - 1.25, u + 1.25, -.05, .0, 1.35, 3.15, kit.pane(.12))
                for q in range(4):
                    side.box(mesh, u - 1.28 + q * .84, u - 1.23 + q * .84, -.03, .05, 1.32, 3.18, m.white)
                for y in (1.32, 2.45, 3.13):
                    side.box(mesh, u - 1.28, u + 1.28, -.03, .05, y, y + .05, m.white)
    solid(x0, SYNARY[0], z0, z1, 0, SLAB)
    solid(SYNARY[0], x1, SHOP[3], SYNARY[2], 0, SLAB)
    solid(x0, x1, z0, z1, SLAB + .02, 40)
    # Hộp biển chạy suốt hai mặt cửa hàng.
    L = east.length
    for side, a, b, mat in ((east, 0, 4 * PITCH + .3, m.fascia), (east, 5 * PITCH - .3, L, m.pier), (south, south.length - DEEP - .2, south.length, m.fascia)):
        side.box(mesh, a, b, .18, .46, 3.30, 4.42, mat)
    side = south
    side.box(mesh, side.length, side.length + .46, .0, .46, 3.30, 4.42, m.fascia)
    signs.board(mesh, east, 6.0, .468, 3.86, 'synary-dong', width=10.8, lit=True)
    signs.board(mesh, south, south.length - 5.6, .468, 3.86, 'synary-nam', width=8.6, lit=True)
    signs.board(mesh, east, 6.5 * PITCH, .468, 3.86, 'thanh-dat', width=7.9, lit=True)
    east.box(mesh, 4 * PITCH + .35, 5 * PITCH - .35, -.10, .02, FLOOR, 3.30, kit.glass)
    for q in range(4):
        u = 4 * PITCH + .35 + (PITCH - .7) * q / 3
        east.box(mesh, u - .03, u + .03, -.06, .08, FLOOR, 3.35, kit.frame)
    east.box(mesh, 4 * PITCH + .35, 5 * PITCH - .35, .0, .10, 3.30, 4.30, m.cream)
    # Mái kính đỡ dầm thép trên cửa Synary.
    a, b = 1.55 * PITCH, 3.4 * PITCH
    for k in range(5):
        u = a + (b - a) * k / 4
        p, q = east.at(u, .1), east.at(u, 1.9)
        mesh.tube([(p[0], -p[1], 5.25), (q[0], -q[1], 4.72)], .06, kit.steel, 5)
    corners = [(*east.at(a - .2, .3), 5.16), (*east.at(b + .2, .3), 5.16), (*east.at(b + .2, 2.0), 4.66), (*east.at(a - .2, 2.0), 4.66)]
    points = [(x, -z, h) for x, z, h in corners]
    mesh.add(points, [(0, 1, 2, 3)], m.glass)
    # Cầu thang ngoài lên tầng 2 ở đầu tây mặt nam, lan can đặc.
    n = 16
    for k in range(n):
        south.box(mesh, 5.4 - .30 * (k + 1), 5.4 - .30 * k, .25, 1.65, 0, SLAB * (k + 1) / n, m.cream)
    for k in range(n):
        t = SLAB * (k + 1) / n
        south.box(mesh, 5.4 - .30 * (k + 1), 5.4 - .30 * k, 1.65, 1.80, max(0, t - .9), t + .95, m.cream)
    south.block(.3, 5.5, .1, 1.85, 0, 6)
    # Tam cấp đá đen dọc mặt đông và góc nam.
    for side, a, b in ((east, 0, 4 * PITCH), (east, 5 * PITCH, L), (south, south.length - DEEP, south.length)):
        for k in range(3):
            side.box(mesh, a, b, .18, .18 + .36 * (3 - k), FLOOR * k / 3, FLOOR * (k + 1) / 3, m.step)
        p, q = side.at(a, .0), side.at(b, 1.26)
        X, Z = sorted((p[0], q[0])), sorted((p[1], q[1]))
        level(X[0], X[1], Z[0], Z[1], FLOOR, 0, across=True) if side is east else level(X[0], X[1], Z[0], Z[1], 0, FLOOR)


def planter(mesh, m, side, u0, u1):
    """Bồn gạch xám trồng hoa trước vách kính."""
    side.box(mesh, u0, u1, .30, 1.45, 0, .62, m.greybrick)
    side.box(mesh, u0 - .04, u1 + .04, .26, 1.49, .62, .70, m.cream)
    side.block(u0, u1, .1, 1.5, 0, 1.5)
    n = round((u1 - u0) / .85)
    for k in range(n):
        x, z = side.at(u0 + (u1 - u0) * (k + .5) / n, .86)
        props.setdefault('hoa-hong' if k % 3 == 1 else 'bui', []).append([round(x, 2), round(z, 2), k * 1.7, .62 if k % 3 != 1 else .9, .60])


def front_glass(mesh, m, side, bays, door, *, thick=.10):
    """Vách kính mặt tiền giữa các cột; nhịp `door` để trống hai cánh mở."""
    h, top = FLOOR, 3.42
    for k, (a, b) in enumerate(bays):
        a, b = a + .35, b - .35
        if k == door:
            c = (a + b) / 2
            side.box(mesh, a, c - 1.05, -.03, .0, h + .05, top, m.glass)
            side.box(mesh, c + 1.05, b, -.03, .0, h + .05, top, m.glass)
            side.box(mesh, c - 1.05, c + 1.05, -.03, .0, h + 2.45, top, m.glass)
            for u in (a, c - 1.05, c + 1.05, b):
                side.box(mesh, u - .035, u + .035, -.08, .05, h, top, m.kit.frame)
            side.box(mesh, a, b, -.08, .05, h + 2.40, h + 2.47, m.kit.frame)
            for s in (-1, 1):
                side.box(mesh, c + s * 1.05 - .02, c + s * 1.05 + .02, -1.02, -.08, h + .04, h + 2.38, m.glass)
                side.box(mesh, c + s * 1.05 - .03, c + s * 1.05 + .03, -1.05, -1.0, h, h + 2.4, m.kit.frame)
            side.block(a, c - 1.05, -.15, .1, 0, SLAB)
            side.block(c + 1.05, b, -.15, .1, 0, SLAB)
        else:
            side.box(mesh, a, b, -.03, .0, h + .05, top, m.glass)
            n = 3
            for q in range(n + 1):
                u = a + (b - a) * q / n
                side.box(mesh, u - .03, u + .03, -.08, .05, h, top, m.kit.frame)
            for y in (h, h + .95, top - .05):
                side.box(mesh, a, b, -.07, .04, y, y + .05, m.kit.frame)
            side.block(a, b, -.15, .1, 0, SLAB)
        side.box(mesh, a - .35, b + .35, -.12, .02, top, SLAB - .25, m.pier)


def synary(group, m):
    room = Room(group, m, 'quan-synary', SYNARY, FLOOR, 3.72, 'W')
    W, D, rng = room.W, room.D, room.rng
    room.ground(m.planks2)
    room.top(m.void)
    for v in (D * .25, D * .5, D * .75):
        room.b(0, W, v - .16, v + .16, 3.40, 3.72, m.void)
    for u in (W * .33, W * .66):
        room.b(u - .13, u + .13, 0, D, 3.46, 3.72, m.void)
        room.t([(u - .5, .4, 3.36), (u - .5, D - .4, 3.36)], .03, m.black, 5)
        for k in range(6):  # đèn rọi trên thanh ray
            v = 1.4 + k * 2.7
            room.t([(u - .5, v, 3.34), (u - .5, v, 3.22), (u - .42, v + .06, 3.12)], .045, m.black, 7)
            room.t([(u - .42, v + .06, 3.12), (u - .41, v + .065, 3.105)], .036, m.spot, 7)
    for f in 'FR':
        room.on(f, 0, W if f == 'F' else D, 0, 3.72, 0, .02, m.creamwall)
    # Vách sau quầy: nan gỗ đứng, logo cam, bảng thực đơn, kệ ly.
    a, b = 3.4, 12.6
    n = int((b - a) / .13)
    room.on('F', a, b, 0, 3.05, .02, .03, m.dark)
    for k in range(n):
        s = a + (k + .5) * (b - a) / n
        room.on('F', s - .038, s + .038, 0, 3.10, .03, .075, m.lath)
    mid = (a + b) / 2
    room.on('F', mid - .85, mid + .85, 2.10, 3.66, .02, .09, m.white)
    signs.room(room, 'F', mid, 2.90, 'synary-cam', height=1.45, d=.10)
    for k, s in enumerate((mid - 3.2, mid - 1.75, mid + 1.75, mid + 3.2)):
        signs.room(room, 'F', s, 2.62, f'menu-{k}', width=.92, d=.09, lit=True, frame=m.dark)
    signs.room(room, 'F', mid, 1.86, 'gia', width=b - a - .8, d=.10, lit=True)
    room.on('F', a + .3, b - .3, 1.42, 1.47, .03, .34, m.lath)
    for k in range(34):  # ly, chai trên kệ
        s = a + .5 + k * (b - a - 1.0) / 33
        u, v = .2, s
        room.t([(s, .20, 1.47), (s, .20, 1.47 + rng.uniform(.10, .26))], rng.uniform(.03, .05), rng.choice([m.chrome, m.white, m.dark, m.amber, m.clear if hasattr(m, 'clear') else m.pale]), 8)
    room.b(a + .2, b - .2, .02, .62, 0, .90, m.black, True)
    room.b(a + .2, b - .2, .02, .66, .90, .94, m.chrome)
    for u, w, h in ((4.6, .42, .46), (5.7, .30, .52), (6.6, .36, .40), (9.4, .44, .36), (10.6, .30, .58), (11.6, .34, .42)):
        room.b(u - w, u + w, .10, .52, .94, .94 + h, rng.choice([m.steel, m.chrome, m.iron]))
        room.b(u - w * .6, u + w * .6, .52, .54, 1.02, .94 + h * .8, m.black)
    # Quầy ốp nan gỗ nhạt, mặt trắng, tủ bánh kính ở đầu phải.
    v = 2.35
    room.b(4.0, 10.4, v - .32, v + .32, 0, 1.02, m.ribbed, True)
    for k in range(64):
        u = 4.05 + k * .1
        room.b(u - .032, u + .032, v + .32, v + .345, .06, 1.0, m.ribbed if k % 2 else m.lath)
    room.b(3.95, 10.45, v - .38, v + .40, 1.02, 1.07, m.pale)
    room.put('tu-banh', 11.2, v, math.pi)
    for u in (6.0, 8.2):
        room.b(u - .18, u + .18, v - .02, v + .02, 1.16, 1.42, m.black)
        room.b(u - .06, u + .06, v - .08, v + .08, 1.07, 1.18, m.black)
    for u in (5.2, 7.2, 9.2):
        shade(room, u, v, 2.75, m)
    signs.room(room, 'F', 1.7, 2.5, 'synary-tron', width=1.35, d=.03)
    # Cây giả hoa vàng, băng gỗ tròn ôm gốc.
    cu, cv = 7.6, 9.2
    room.put('cay-vang', cu, cv)
    ring = [(cu + 1.05 * math.cos(k * math.tau / 24), cv + 1.05 * math.sin(k * math.tau / 24)) for k in range(25)]
    for (p, q), (r, s) in zip(ring, ring[1:]):
        room.poly([(p, q, 0), (r, s, 0), (r, s, .46), (p, q, .46)], m.ribbed)
        f = .5
        room.poly([(p, q, .46), (r, s, .46), (cu + (r - cu) * f, cv + (s - cv) * f, .46), (cu + (p - cu) * f, cv + (q - cv) * f, .46)], m.lath)
    room.block(cu - .95, cu + .95, cv - .95, cv + .95, 0, .47)
    # Bàn tròn, bàn vuông và ba kiểu ghế.
    seats = ('ghe-banh-cam', 'ghe-cafe', 'ghe-banh-xam')
    for k, (u, v, big) in enumerate(((3.2, 6.2, 1), (3.0, 9.6, 0), (3.0, 12.2, 0), (5.2, 13.2, 1), (11.8, 6.4, 1), (12.6, 9.4, 0), (12.6, 11.8, 0), (10.6, 13.0, 1), (7.8, 5.4, 0))):
        room.put('ban-tron-go' if big else 'ban-cafe', u, v)
        around = 4 if big else 2
        for q in range(around):
            t = q * math.tau / around + (.4 if big else 0) + (0 if big or k % 2 else math.pi / 2)
            r = .92 if big else .74
            room.put(seats[(k + q * (k % 2)) % 3], u + r * math.sin(t), v + r * math.cos(t), t + rng.uniform(-.2, .2))
        room.t([(u + .1, v - .05, .765), (u + .1, v - .05, .765 + .15)], [.030, .042], m.pale, 10)
    # Quầy dài sát kính phía nam, ghế cao.
    room.b(.05, .55, 4.4, 12.6, 1.0, 1.05, m.lath, False)
    room.block(.0, .55, 4.4, 12.6, .7, 1.05)
    for k in range(9):
        room.put('ghe-bar', .95, 5.0 + k * .88, math.pi / 2)
    # Vách vòm lục giác đen sau kính.
    for a0, a1 in ((3.6, 7.1), (7.5, 11.0), (11.4, 14.9)):
        arch(room, 'v', .10, a0, a1, m.hexmetal)
    for a0, a1 in ((.4, 3.5), (12.4, 15.4)):
        arch(room, 'u', D - .55, a0, a1, m.hexmetal, wide=1.9)
        room.block(a0, a1, D - .7, D - .4, 0, 3)
    for u in (1.2, 2.7, 13.2, 14.7):
        room.put('chau-cay', u, D - 1.0)
    # Tường bắc màu kem: kệ sách, tranh, cụm ô lục giác nâu.
    for s in (3.2, 6.6):
        v_ = s
        room.put('ke-sach', W - .32, v_, math.pi / 2)
    for k, (s, h) in enumerate(((10.2, 1.9), (11.1, 2.15), (12.0, 1.85), (12.9, 2.1))):
        room.on('R', s - .30, s + .30, h - .38, h + .38, .02, .05, m.black)
        signs.room(room, 'R', s, h, f'ap-phich-{k}', height=.68, d=.055)
    for k, (i, j) in enumerate(((0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (3, 0), (2, -1))):
        s, h = 9.4 - i * .44, 2.55 + j * .50 + (i % 2) * .25
        ring = [(s + .27 * math.cos(q * math.pi / 3), h + .27 * math.sin(q * math.pi / 3)) for q in range(6)]
        room.shape('R', ring, .05 + (k % 3) * .02, [m.dark, m.lath, m.redwood][k % 3])
    signs.room(room, 'R', 14.6, 2.4, 'synary-tea', width=1.9, d=.05)
    room.on('B', .3, 3.4, 0, 2.6, .02, .05, m.osb)
    # Cụm vòng đèn lục giác khung gỗ.
    r = .74
    for i, j in ((0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (-1, 1), (0, -1), (1, -1), (3, 1), (-1, 2)):
        halo(room, cu - .7 + i * 1.5 * r * 1.04, cv - 1.2 + (j + (i % 2) * .5) * math.sqrt(3) * r * 1.04, 2.98 + ((i * 2 + j) % 3) * .10, r, m)
    for u, v, p in ((7.2, 2.6, 15), (3.4, 7.6, 15), (12.4, 7.6, 15), (7.8, 10.6, 17), (4.0, 14.2, 13), (12.0, 14.2, 13)):
        room.lamp(u, v, p, 9.5, 'ffdcae', 3.6)
    room.view('synary-trong', 9.8, D - 2.4, .25, -.02)
    room.done()


def thanh_dat(group, m):
    room = Room(group, m, 'quan-thanh-dat', SHOP, FLOOR, 3.75, 'W')
    W, D, rng = room.W, room.D, room.rng
    room.ground(m.beigetile)
    room.top(m.greyceil)
    for f, L in (('F', W), ('L', D), ('R', D)):
        room.on(f, 0, L, 0, 3.75, 0, .02, m.white)
        room.on(f, 0, L, 2.62, 2.80, .02, .03, m.paleblue)
    for u in (W * .18, W * .39, W * .61, W * .82):
        room.tubes([(u, 1.0 + k * 1.9) for k in range(8)], True, h=3.70)
    for v in (5.6, 11.4):
        for u in (W / 3, W * 2 / 3):
            room.b(u - .18, u + .18, v - .18, v + .18, 0, 3.75, m.white, True)
            room.b(u - .185, u + .185, v - .185, v + .185, 2.30, 2.62, m.paleblue)
    # Tủ mát cuối phòng, kệ tường, ba dãy kệ giữa.
    for k in range(5):
        room.put('tu-mat-ba', 1.25 + k * 2.0 + .3, .45, math.pi)
    signs.room(room, 'F', W / 2, 3.2, 'thanh-dat', width=4.6, d=.05, lit=True)
    for k in range(8):
        room.put('ke-tuong', W - .42, 2.2 + k * 1.22, math.pi / 2)
    for row, u in enumerate((3.1, 5.55, 8.1)):
        for k in range(6 if row != 1 else 5):
            room.put('ke-hang', u, 2.7 + k * 1.24, math.pi / 2)
    # Quầy tính tiền sát tường nam, gần cửa.
    for k, v in enumerate((8.8, 10.75)):
        room.put('quay-tien', 1.55, v, -math.pi / 2)
    room.put('ghe-bar', .85, 9.7)
    room.b(.04, .46, 7.6, 12.0, 0, .92, m.pale, True)
    room.b(.02, .50, 7.6, 12.0, .92, .96, m.lath)
    for v, w, h, mat in ((8.1, .26, .42, m.red), (8.9, .30, .30, m.steel), (9.9, .28, .52, m.chrome), (11.0, .34, .34, m.black)):
        room.b(.08, .42, v - w, v + w, .96, .96 + h, mat)
    room.on('L', D - 12.2, D - 7.4, 1.55, 2.55, .02, .06, m.azure)
    signs.room(room, 'L', D - 9.8, 2.05, 'gia', width=4.4, d=.07, lit=True)
    room.put('tu-kem', 1.2, 13.4, -math.pi / 2)
    # Bàn ăn nhanh cạnh kính, ghế nan đỏ và xanh nõn chuối.
    for k, (u, v) in enumerate(((9.6, 11.6), (9.6, 13.4), (9.4, 15.2), (3.4, 15.2))):
        room.put('ban-cafe', u, v)
        for q, t in enumerate((0, math.pi / 2, math.pi, -math.pi / 2)):
            if (k, q) in ((3, 3), (1, 0)):
                continue
            room.put('ghe-nan-xanh' if (k + q) % 4 == 1 else 'ghe-nan-do', u + .70 * math.sin(t), v + .70 * math.cos(t), t + rng.uniform(-.25, .25))
    room.put('may-ban-nuoc', W - .6, 13.4, math.pi / 2)
    room.fan(5.6, 13.0)
    room.fan(5.6, 7.0)
    signs.room(room, 'B', W / 2, 2.95, 'exit', width=.52, d=.12, lit=True)
    for u, v, p in ((3.2, 4.4, 16), (8.4, 4.4, 16), (3.4, 10.4, 16), (8.6, 10.4, 16), (5.8, 14.8, 16)):
        room.lamp(u, v, p, 9.5, 'eaf4ff', 3.3)
    room.view('thanh-dat-trong', 5.9, D - 1.5, .12, -.04)
    room.done()


def build(group, m):
    m = palette(m)
    kit = m.kit
    mesh = Mesh('Tòa siêu thị sinh viên', group)
    building(group, m, mesh)
    east, south = Side(RECT, 'E'), Side(RECT, 'S')
    L = east.length
    front_glass(mesh, m, east, [(k * PITCH, (k + 1) * PITCH) for k in range(4)], 2)
    front_glass(mesh, m, east, [(k * PITCH, (k + 1) * PITCH) for k in (5, 6, 7)], 1)
    P = south.length / 7
    front_glass(mesh, m, south, [(k * P, (k + 1) * P) for k in (3, 4, 5, 6)], None)
    planter(mesh, m, east, .6, 2 * PITCH - .5)
    planter(mesh, m, south, south.length - 3 * P + .2, south.length - .4)
    # Tường ngăn giữa hai cửa hàng và phần khóa kín phía sau.
    for x0, x1, z0, z1 in ((SYNARY[0], SYNARY[1], SYNARY[2] - .12, SYNARY[2]), (SYNARY[0] - .12, SYNARY[0], SYNARY[2], SYNARY[3]), (SHOP[0], SHOP[1], SHOP[3], SHOP[3] + .12), (SHOP[0] - .12, SHOP[0], SHOP[2], SHOP[3])):
        span(mesh, x0, x1, z0, z1, FLOOR, SLAB - .3, m.cream)
    # Vỉa hè gạch, bàn dù đỏ, hàng cọc thấp bên lối nam.
    side = Mesh('Vỉa hè tòa siêu thị', group)
    span(side, RECT[1], -74.3, RECT[2] - 8.0, RECT[3] + 4.6, -.05, .05, m.kit.paver)
    span(side, RECT[0], RECT[1], RECT[3], RECT[3] + 4.6, -.05, .05, m.kit.paver)
    paved.extend([[RECT[1], -74.3, RECT[2] - 8.0, RECT[3] + 4.6], [RECT[0], RECT[1], RECT[3], RECT[3] + 4.6]])
    span(side, RECT[0], RECT[1], RECT[2] - 9.6, RECT[2], -.05, .04, m.kit.concrete)
    paved.append([RECT[0], RECT[1], RECT[2] - 9.6, RECT[2]])
    for x in np.arange(-103.5, -76.5, 1.8):
        side.tube([(x, -(RECT[3] + 4.3), .05), (x, -(RECT[3] + 4.3), .75)], .05, m.kit.steel, 7)
        solid(x - .07, x + .07, RECT[3] + 4.23, RECT[3] + 4.37, 0, .8)
    side.finish(noShadow=True)
    for z in (-58.6, -61.0, -66.2):
        props.setdefault('ban-du-do', []).append([-72.3, z, z, 1, .05])
        solid(-72.75, -71.85, z - .45, z + .45, 0, .8)
    for k, z in enumerate((-45.4, -43.4)):
        props.setdefault('ban-du-do', []).append([-72.5, z - .5 + k * -.6, z, 1, .05])
        solid(-72.95, -72.05, z - .95 + k * -.6, z - .05 + k * -.6, 0, .8)
    mesh.finish()
    synary(group, m)
    thanh_dat(group, m)
    # Tim cửa để bộ tìm đường đi lọt qua hai cửa vào.
    for u in (2.5 * PITCH, 6.5 * PITCH):
        passes.append([[round(east.at(u, v)[0], 3), h, round(east.at(u, v)[1], 3)] for v, h in ((1.6, 0), (.18, FLOOR), (-1.2, FLOOR))])
    for u, p in ((1.0 * PITCH, 24), (3.0 * PITCH, 24), (6.5 * PITCH, 30)):
        x, z = east.at(u, 1.7)
        lamp(x, 3.0, z, p, 9.5, 'ffe6c4' if u < 5 * PITCH else 'eaf4ff')
    x, z = south.at(south.length - 6, 1.7)
    lamp(x, 3.0, z, 24, 9.5, 'ffe6c4')
    sealed.append([RECT[0], RECT[1], RECT[2], RECT[3], 0, SLAB])
    views['synary'] = [-68.4, 1.74, -40.6, 1.05, .10]
    views['thanh-dat'] = [-69.4, 1.74, -63.6, 1.45, .08]
    return group
