"""Dựng phần khuôn viên còn thiếu và ghép bốn khu thành một cảnh Blender.

  blender -b --python-exit-code 1 -P tools/build_campus.py -- nen      # nền, đường, vườn, tường rào, phố
  blender -b --python-exit-code 1 -P tools/build_campus.py -- mat-tien # cổng, đại lộ cong, vườn, phòng A1 và dãy A2–A5 (campus_front.py, campus_wings.py)
  blender -b --python-exit-code 1 -P tools/build_campus.py -- khu-f    # F1, Việt Đức, xưởng, ký túc xá, sân mái che
  blender -b --python-exit-code 1 -P tools/build_campus.py -- noi-that # lớp học, xưởng, phòng thí nghiệm, thư viện (campus_rooms.py)
  blender -b --python-exit-code 1 -P tools/build_campus.py -- mau      # cây, đèn, xe và đồ đạc dùng lặp lại (campus_furniture.py)
  blender -b --python-exit-code 1 -P tools/build_campus.py -- ghep     # khuon-vien.blend từ các GLB đã xuất

Tọa độ trong file này viết theo game: x sang đông, z sang nam, h là cao độ (mét).
Bố trí đối chiếu sơ đồ hiện trạng, ảnh vệ tinh, tour VR360 và ảnh thực địa tháng 11–12/2026.
"""
import json
import math
import random
import sys
from pathlib import Path
from types import SimpleNamespace

import bmesh
import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
from campus_mesh import Mesh, collection, foliage_material, noise, packed_image, strip, surface, tiled
from campus_parts import OUT, ROOT, TALL, export, principled
from campus_kit import (Kit, Side, aircon, classes, colliders, door, emissive, floors, gable, hip, lamp, lamps, lettering, level, lifts, moved, passes, paved,
                        pits, place, props, rng, sealed, seats, sheet, shells, shutter, solid, sounds, span, start, views, window)
import campus_beehive as beehive
import campus_front as front
import campus_furniture as furniture
import campus_garden as garden
import campus_lounge as lounge
import campus_rooms as rooms
import campus_signs as signs
import campus_store as store
import campus_towers as towers
import campus_vehicles as vehicles
import campus_zone_a as zone_a
import campus_zone_b as zone_b
import campus_labs as labs
import campus_language as language
import campus_machines as machines
import campus_mechanical as mechanical

# Tim đường Võ Văn Ngân theo ảnh vệ tinh; mặt đường dựng trong campus_front.street().
STREET = [(x, z + 16) for x, z in front.STREET_N]


# ---------- Phần 1: nền, đường, vườn, tường rào, phố ----------

def rect_road(kit, mesh, marks, x0, x1, z0, z1, *, axis, dash='yellow', kerbs=(True, True), gaps=()):
    span(mesh, x0, x1, z0, z1, -.05, .006, kit.asphalt)
    paved.append([x0, x1, z0, z1])
    along_x = axis == 'x'
    a0, a1 = (x0, x1) if along_x else (z0, z1)
    mat = kit.yellow if dash == 'yellow' else kit.paint
    mid = (z0 + z1) / 2 if along_x else (x0 + x1) / 2
    a = a0 + 2
    while dash and a + 2 < a1:
        if not any(g0 - 2 < a < g1 for g0, g1 in gaps):
            if along_x:
                span(marks, a, a + 2, mid - .06, mid + .06, .007, .016, mat)
            else:
                span(marks, mid - .06, mid + .06, a, a + 2, .007, .016, mat)
        a += 5
    for index, edge in enumerate((z0, z1) if along_x else (x0, x1)):
        if not kerbs[index]:
            continue
        cuts = sorted(g for g in gaps if g[1] > a0 and g[0] < a1)
        cursor = a0
        for g0, g1 in [*cuts, (a1, a1)]:
            if g0 - cursor > .3:
                if along_x:
                    span(mesh, cursor, g0, edge - .09, edge + .09, 0, .13, kit.kerb)
                else:
                    span(mesh, edge - .09, edge + .09, cursor, g0, 0, .13, kit.kerb)
            cursor = max(cursor, g1)


def zebra(kit, marks, x, z, width, length, along='x'):
    """Vạch qua đường: width là bề ngang mặt đường, length là chiều đi bộ của vạch."""
    n = int(width / 1.05)
    for i in range(n):
        o = (i - (n - 1) / 2) * 1.05
        if along == 'x':
            span(marks, x + o - .28, x + o + .28, z - length / 2, z + length / 2, .007, .018, kit.paint)
        else:
            span(marks, x - length / 2, x + length / 2, z + o - .28, z + o + .28, .007, .018, kit.paint)


def wall_line(kit, mesh, points, height=2.6, mat=None, fence=False):
    """Tường rào theo đường gấp khúc. Đoạn xiên chia ô để hộp va chạm bám sát."""
    for (xa, za), (xb, zb) in zip(points, points[1:]):
        length = math.hypot(xb - xa, zb - za)
        straight = abs(xb - xa) < .01 or abs(zb - za) < .01
        angle = math.atan2(-(zb - za), xb - xa)
        n = max(1, round(length / 3.6))
        for i in range(n + 1):
            x, z = xa + (xb - xa) * i / n, za + (zb - za) * i / n
            mesh.box((x, -z, (height + .22) / 2), (.34, .34, height + .22), kit.plaster, angle=angle)
        cx, cz = (xa + xb) / 2, (za + zb) / 2
        body = .75 if fence else height
        mesh.box((cx, -cz, body / 2), (length, .18, body), mat or kit.plaster, angle=angle)
        mesh.box((cx, -cz, body + .04), (length, .28, .09), kit.kerb, angle=angle)
        if fence:
            for h in (1.0, height - .12):
                mesh.box((cx, -cz, h), (length, .05, .05), kit.frame, angle=angle)
            for i in range(int(length / .34)):
                t = (i + .5) / int(length / .34)
                mesh.box((xa + (xb - xa) * t, -(za + (zb - za) * t), (body + height) / 2), (.03, .03, height - body), kit.frame, angle=angle)
        if straight:
            solid(min(xa, xb) - .15, max(xa, xb) + .15, min(za, zb) - .15, max(za, zb) + .15, 0, TALL)
        else:
            steps = max(1, round(length / 1.2))
            for i in range(steps):
                x, z = xa + (xb - xa) * (i + .5) / steps, za + (zb - za) * (i + .5) / steps
                solid(x - .62, x + .62, z - .62, z + .62)


def scatter(x0, x1, z0, z1, spacing, avoid=()):
    """Rải điểm không đều nhưng giữ khoảng cách tối thiểu."""
    points = []
    for _ in range(int((x1 - x0) * (z1 - z0) / spacing ** 2 * 9)):
        x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
        if any(a - .6 < x < b + .6 and c - .6 < z < d + .6 for a, b, c, d in avoid):
            continue
        if all((x - p) ** 2 + (z - q) ** 2 > spacing ** 2 for p, q in points):
            points.append((x, z))
    return points


def hedge_line(xa, za, xb, zb):
    length = math.hypot(xb - xa, zb - za)
    n = max(1, round(length / 2))
    yaw = math.atan2(-(zb - za), xb - xa)
    for i in range(n):
        t = (i + .5) / n
        place('hang', xa + (xb - xa) * t, za + (zb - za) * t, yaw, length / n / 2)
    if abs(xb - xa) < .1 or abs(zb - za) < .1:
        solid(min(xa, xb) - .32, max(xa, xb) + .32, min(za, zb) - .32, max(za, zb) + .32, 0, .78)


def street_lamp(x, z, yaw, power=62, reach=19):
    """Trụ cao 7 m, tay đèn vươn 1,7 m theo hướng yaw (0 = đông)."""
    place('den', x, z, yaw, 1, .14)
    lamp(x + 1.65 * math.cos(yaw), 6.65, z - 1.65 * math.sin(yaw), power, reach, 'ffc37d')


def garden_lamp(x, z):
    place('den5', x, z, rng.uniform(0, 3), 1, .14)
    lamp(x, 3.25, z, 24, 11, 'fff0d6')


def city_material(name, base, seed, lit):
    """Mặt phố có cửa sổ, một phần cửa sáng đèn (ảnh phát sáng riêng)."""
    size, cells = 512, 8
    y, x = np.mgrid[:size, :size]
    color = np.array(base) + (noise(size, 40, 9) * .10 + noise(size, 6, 6) * .10)[:, :, None]
    glow = np.zeros((size, size, 3))
    picker = random.Random(seed)
    step = size // cells
    for row in range(cells):
        for col in range(cells):
            x0, y0 = col * step + step // 4, row * step + step // 4
            area = (slice(y0, y0 + step // 2), slice(x0, x0 + step // 2 + 4))
            color[area] = (.05, .065, .08)
            if picker.random() < lit:
                tint = picker.choice([(1.0, .62, .26), (1.0, .72, .40), (.66, .86, 1.0), (.95, .85, .62)])
                shade = picker.uniform(.35, 1)
                glow[area] = np.array(tint) * shade
                color[area] = np.array(tint) * .5
            color[y0 + step // 2:y0 + step // 2 + 4, x0 - 3:x0 + step // 2 + 7] *= .72
        color[row * step:row * step + 3] *= .8
    mat = surface(name, base, .9, image=packed_image(name, color), metres=1)
    nodes = mat.node_tree
    tex = nodes.nodes.new('ShaderNodeTexImage')
    tex.image = packed_image(name + ' · đèn', glow)
    node = principled(mat)
    nodes.links.new(tex.outputs['Color'], node.inputs['Emission Color'])
    node.inputs['Emission Strength'].default_value = 1.0
    mat['litWindow'] = True
    return mat


def city(kit, group):
    walls = [city_material('Phố · vôi kem', (.29, .265, .225), 3, .15), city_material('Phố · xám xanh', (.225, .25, .27), 5, .13),
             city_material('Phố · hồng đất', (.29, .205, .17), 9, .14)]
    roofs = [surface('Mái phố ' + str(i), c, .85) for i, c in enumerate([(.17, .07, .05), (.22, .235, .24), (.20, .08, .04), (.15, .15, .148), (.12, .19, .17), (.10, .12, .15)])]
    south = STREET
    street = [(214, 70), (212, -92), (216, -180), (160, -272), (97, -354), (52, -440), (20, -540)]

    def near_street(x, z, limit, line=street):
        for (xa, za), (xb, zb) in zip(line, line[1:]):
            d2 = (xb - xa) ** 2 + (zb - za) ** 2
            t = max(0, min(1, ((x - xa) * (xb - xa) + (z - za) * (zb - za)) / d2))
            if math.hypot(x - xa - t * (xb - xa), z - za - t * (zb - za)) < limit:
                return True
        return False

    def block(mesh, x0, x1, z0, z1, tall):
        wall, roof = rng.choice(walls), rng.choice(roofs)
        u0, v0 = rng.randrange(8) / 8, rng.randrange(8) / 8
        for (xa, za), (xb, zb) in zip([(x0, z1), (x1, z1), (x1, z0), (x0, z0)], [(x1, z1), (x1, z0), (x0, z0), (x0, z1)]):
            w = max(1, round((abs(xb - xa) + abs(zb - za)) / 2.3)) / 8
            h = max(1, round(tall / 3.2)) / 8
            mesh.add([(xa, -za, 0), (xb, -zb, 0), (xb, -zb, tall), (xa, -za, tall)], [(0, 1, 2, 3)], wall,
                     uv=[((u0, v0), (u0 + w, v0), (u0 + w, v0 + h), (u0, v0 + h))])
        if rng.random() < .45:
            mesh.add([(x0, -z1, tall), (x1, -z1, tall), (x1, -z0, tall + 1.3), (x0, -z0, tall + 1.3)], [(0, 1, 2, 3)], roof)
        else:
            sheet(mesh, [(x0, z1, tall), (x1, z1, tall), (x1, z0, tall), (x0, z0, tall)], roof)
            if rng.random() < .5:
                cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
                span(mesh, cx - 1.3, cx + 1.3, cz - 1.5, cz + 1.5, tall, tall + 2.2, roofs[1])

    count = 0
    for label, (x0, x1, z0, z1) in {'tây': (-330, -83, -420, -132), 'bắc': (-330, 150, -548, -424), 'nam': (-330, 330, 92, 230),
                                    'đông': (236, 345, -330, 50), 'tây nam': (-345, -284, -130, 80)}.items():
        tiles = {}
        z = z0
        row = 0
        while z < z1 - 9:
            depth = rng.uniform(10, 14)
            x = x0
            while x < x1 - 5:
                w = rng.uniform(4.6, 9.5)
                sparse = label == 'đông'
                clear = near_street(x + w / 2, z + depth / 2, 17) or near_street(x + w / 2, z + depth / 2, 25, south) or (sparse and rng.random() < .55)
                clear = clear or (label == 'nam' and (-20 < x < 0 or (150 < x and z < 110))) or (label == 'tây' and x + w > -83)
                if not clear and rng.random() > .05:
                    tall = 3.2 * rng.choice([1, 2, 2, 3, 3, 3, 4, 4, 5, 6 if rng.random() < .3 else 3])
                    key = (int(x // 110), int(z // 110))
                    if key not in tiles:
                        tiles[key] = Mesh(f'Phố phía {label} {key}', group)
                    block(tiles[key], x, x + w - .12, z, z + depth, tall)
                    count += 1
                x += w
                if rng.random() < .09:
                    x += 5
            z += depth + (6.5 if row % 2 else .4)
            row += 1
        for mesh in tiles.values():
            mesh.finish(noShadow=True, far=True)
    road = Mesh('Đường Lê Văn Chí và phố nhỏ', group)
    strip(road, [(x, -z) for x, z in street], 15, kit.asphalt, z=-.02)
    for offset in (-6.9, 6.9):
        strip(road, [(x, -z) for x, z in street], .15, kit.paint, z=-.008, offset=offset)
    strip(road, [(x, -z) for x, z in street], .15, kit.yellow, z=-.008)
    # Tuyến metro trên cao và Xa lộ Hà Nội ở phía đông nam, thấy rõ trong ảnh flycam.
    line = [(430, -60), (330, 32), (262, 106), (205, 190), (165, 280), (140, 380)]
    deck = [(x, -z) for x, z in line]
    strip(road, [(x + 24, y - 20) for x, y in deck], 34, kit.asphalt, z=-.03)
    for offset, width, h in ((0, 9.5, 11.2), (-4.9, .4, 12.3), (4.9, .4, 12.3), (-1.8, .16, 11.35), (1.8, .16, 11.35)):
        strip(road, deck, width, kit.zinc if width > 1 else kit.steel, z=h, offset=offset)
        if width > 1:
            strip(road, deck[::-1], width, kit.zinc, z=h - .9)
    for (xa, ya), (xb, yb) in zip(deck, deck[1:]):
        n = round(math.hypot(xb - xa, yb - ya) / 27)
        for i in range(n):
            x, y = xa + (xb - xa) * i / n, ya + (yb - ya) * i / n
            road.tube([(x, y, 0), (x, y, 10.3)], .95, kit.zinc, 8)
            road.box((x, y, 11.7), (.25, .25, 1.6), kit.warm)
    road.finish(noShadow=True, far=True)
    return count


def ground():
    group = start('Nền và cảnh quan')
    kit = Kit()
    base = Mesh('Nền đất ngoài khuôn viên', group)
    soil = surface('Đất phố xám', (.10, .098, .09), .95)
    def flat(mesh, x0, x1, z0, z1, h, mat):
        sheet(mesh, [(x0, z1, h), (x1, z1, h), (x1, z0, h), (x0, z0, h)], mat)
    def around(mesh, west, east, h, mat):  # dải đất ngang tòa Trung tâm, chừa chỗ đào hầm Beehive
        (wa, wb), (ea, eb) = west, east
        sheet(mesh, [(wa, -45.8, h), (-49.4, -45.8, h), (-49.4, -85.8, h), (wb, -85.8, h)], mat)
        sheet(mesh, [(49.4, -45.8, h), (ea, -45.8, h), (eb, -85.8, h), (49.4, -85.8, h)], mat)
        flat(mesh, -12.3, 12.3, -85.8, -74.6, h, mat)
        flat(mesh, -12.3, 12.3, -48.5, -45.8, h, mat)
    flat(base, -2600, 2600, -45.8, 2500, -.10, soil)
    flat(base, -2600, 2600, -2700, -85.8, -.10, soil)
    around(base, (-2600, -2600), (2600, 2600), -.10, soil)
    base.finish(noShadow=True)
    land = Mesh('Cỏ trong khuôn viên', group)
    sheet(land, [(-277, 40, -.03), (205, 40, -.03), (206.23, -45.8, -.03), (-277, -45.8, -.03)], kit.lawn)
    around(land, (-277, -277), (206.23, 206.8), -.03, kit.lawn)
    sheet(land, [(-277, -85.8, -.03), (206.8, -85.8, -.03), (208, -170, -.03), (150, -264, -.03), (98, -380, -.03), (-80, -380, -.03), (-80, -112, -.03), (-277, -112, -.03)], kit.lawn)
    sheet(land, [(-277, 40, -.03), (-277, 84, -.03), (-205, 80, -.03), (-146, 75.4, -.03), (-90, 69, -.03), (-43, 62.8, -.03), (-36.2, 62, -.03), (-36.2, 40, -.03)], kit.lawn)
    land.finish(noShadow=True)

    roads, marks = Mesh('Đường nội bộ nối các khu', group), Mesh('Vạch đường khuôn viên', group)
    road = lambda *a, **k: rect_road(kit, roads, marks, *a, **k)
    road(131, 206, -89, -80.2, axis='x', gaps=[(131, 133)])
    road(-73, -64.3, -31.5, -23.4, axis='x', dash=None)
    road(-64.3, -55.0, -377, -89, axis='z', gaps=[(-112.2, -103.8), (-216, -205), (-272.0, -266.0), (-357.4, -350.4)])
    road(-55.0, 64.3, -357.4, -350.4, axis='x', gaps=[(54.4, 64.3), (-35.0, -25.6), (-7.4, 13.8)])
    road(54.4, 64.3, -350.4, -89, axis='z', gaps=[(-268.7, -260.5), (-215.5, -209), (-184.6, -180.2), (-167.2, -163.8), (-151, -141), (-122, -112), (-110, -98)])
    road(54.4, 64.3, -378, -357.4, axis='z')
    road(27.8, 54.4, -268.7, -262.5, axis='x', dash='white')
    garden.rear_road(kit, roads, marks, zebra)
    road(64.3, 124.8, -215.5, -209, axis='x', gaps=[(66, 70)])
    road(64.3, 124.8, -267, -260.5, axis='x', gaps=[(94, 98)])
    road(124.8, 131, -267, -89, axis='z', gaps=[(-267, -260.5), (-242, -234), (-215.5, -209), (-150, -142)])
    road(-207, -200, -23.4, 82, axis='z', dash='white', gaps=[(10, 19), (58, 66)])
    for x, z, w, along in [(59.35, -94.2, 9.4, 'x'), (59.35, -206.3, 9.4, 'x'), (59.35, -347, 9.4, 'x'), (59.35, -113.4, 9.4, 'x'), (-59.65, -115.6, 8.4, 'x'),
                           (127.9, -92.4, 5.8, 'x'), (69, -212.2, 6, 'z'), (69, -263.7, 6, 'z'), (-203.5, 74, 6.4, 'x'), (-203.5, -20.2, 6.4, 'x')]:
        zebra(kit, marks, x, z, w, 2.7, along)
    roads.finish(noShadow=True)
    marks.finish(noShadow=True)

    walks = Mesh('Vỉa hè, sân lát và lối vườn', group)
    for x0, x1, z0, z1, mat, h in [
        (64.4, 66.6, -209, -89.1, kit.paver, .052), (64.4, 66.6, -260.5, -215.6, kit.paver, .052), (64.4, 66.6, -350, -267.1, kit.paver, .052),
        (52.2, 54.3, -262.4, -110.1, kit.paver, .052), (52.2, 54.3, -97.9, -89.1, kit.paver, .052), (52.2, 54.3, -350, -268.8, kit.paver, .052),
        (31.4, 52.1, -149.4, -113.2, kit.concrete, .085),
        (25.5, 54.3, -184.4, -180.4, kit.concrete, .046), (26.6, 29.8, -262.4, -184.4, kit.concrete, .044), (50.6, 54.3, -167.0, -164.0, kit.concrete, .05),
        (-54.9, -50.6, -216.0, -205.0, kit.paver, .05), (-53.4, -50.6, -194.6, -190.6, kit.paver, .05), (-54.9, -52.4, -205.0, -144.0, kit.paver, .05), (-54.9, -52.4, -266.0, -216.0, kit.paver, .05),
        (-36.0, -18.6, -211.6, -208.8, kit.slate, .046), (-22.4, -19.6, -262.0, -178.4, kit.slate, .044), (-55, -36.0, -238.6, -235.8, kit.slate, .046), (-36, -19.6, -238.6, -235.8, kit.slate, .046),
        (-18.5, 25.5, -250.0, -243.2, kit.slate, .05), (25.5, 29.8, -250.0, -243.2, kit.slate, .05), (-22.4, -18.5, -250.0, -243.2, kit.slate, .05), (-52.4, -31, -143.9, -143.0, kit.slate, .05),
        (66.7, 124.7, -152, -140, kit.concrete, .03), (66.7, 76, -188.4, -152, kit.concrete, .03), (120, 124.7, -188.4, -152, kit.concrete, .03),
        (66.7, 124.7, -218.9, -215.6, kit.concrete, .03), (92.2, 98.8, -260.4, -218.9, kit.concrete, .03), (121.2, 124.7, -260.4, -218.9, kit.concrete, .03),
        (66.7, 131, -271, -267.1, kit.concrete, .03), (131.1, 204, -94.8, -89.1, kit.concrete, .03), (131.1, 137.8, -204, -94.8, kit.concrete, .03),
        (-4, 54.3, -361.0, -357.5, kit.concrete, .03), (-213.4, -207.1, -18, 56, kit.concrete, .03), (-199.9, -120, 9.6, 19, kit.concrete, .03),
        (-199.9, -128, 37.4, 40, kit.paver, .036), (-199.9, -156, 58, 66, kit.concrete, .03), (-158.6, -114, -6.4, 37.4, kit.paver, .036), (-116, -76.5, 3.6, 38.6, kit.paver, .034),
        (152, 158.8, -80, 10, kit.asphalt, .01), (158.8, 200, -80.1, 10, kit.concrete, .028),
    ]:
        span(walks, x0, x1, z0, z1, -.05, h, mat)
        paved.append([x0, x1, z0, z1])
    yard = Mesh('Vạch kẻ sân bê tông', group)
    for x in np.arange(32.4, 51.6, 2.6):
        for z0, z1 in ((-149.2, -144.6), (-118.0, -113.4)):
            span(yard, x, x + .09, z0, z1, .086, .094, kit.paint)
    for q in ((32.4, 51.0, -144.6, -144.5), (32.4, 51.0, -118.1, -118.0), (34.2, 49.4, -141.0, -140.9), (34.2, 49.4, -121.8, -121.7), (34.2, 34.3, -141.0, -121.7), (49.3, 49.4, -141.0, -121.7), (34.2, 49.4, -131.4, -131.3)):
        span(yard, *q, .086, .094, kit.yellow)
    yard.finish(noShadow=True)
    garden.verge(kit, walks)
    walks.finish(noShadow=True)

    litter = Mesh('Đất rừng cây dãy A và Khu F', group)
    woods = [(31.6, 52.1, -262, -186, []), (36.4, 51.8, -348.6, -270, [(30, 40, -316, -308)]), (67.5, 124, -110.5, -90.5, [(70, 122, -112, -111)]),
             (-78.6, -65.4, -376, -141, []), (-35.6, -23.0, -247, -180, [(-36, -18, -213, -207.4), (-36, -18, -239.6, -234.8)]), (132, 137.5, -258, -206, [])]
    for x0, x1, z0, z1, _ in woods:
        span(litter, x0, x1, z0, z1, -.05, -.004, kit.litter)
    litter.finish(noShadow=True)

    garden.flower_garden(kit, group)
    garden.cars(kit)

    # Cây rừng thân thẳng cao giữa dãy A và đường phía đông (ảnh 093839–094100).
    for x0, x1, z0, z1, avoid in woods:
        for x, z in scatter(x0 + 1, x1 - 1, z0 + 1, z1 - 1, 5.4, avoid):
            kind = 'dau' if rng.random() < .8 else 'bang'
            place(kind, x, z, rng.uniform(0, 6.28), rng.uniform(.82, 1.22) * (.8 if kind == 'bang' else 1), .26)
    for x, z in scatter(143, 199, -91.5, -89.5, 8):
        place('dau', x, z, x, .8, .2)
    # Hàng rào cắt thẳng hai bên lối bê tông sát vành Khu A (ảnh 113528–113558).
    for za, zb in ((-242.4, -214), (-206, -186)):
        hedge_line(31.0, za, 31.0, zb)
    hedge_line(31.0, -261.6, 31.0, -251)
    for z in (-238, -224, -200, -190):
        place('ghe', 33.2, z, -math.pi / 2, 1, .5)
    for x in np.arange(26.4, 52, 5.6):
        place('su', x + 1.4, -179.2, x, .95, .2)
    # Vườn giữa Khu D và vành Khu A, hàng rào thấp trước Khu D.
    for za, zb in ((-234, -217), (-204, -195.6)):
        hedge_line(-52.0, za, -52.0, zb)
    for za, zb in ((-234.0, -213.4), (-207.2, -181)):
        hedge_line(-23.4, za, -23.4, zb)
    for z in (-229, -221, -200):
        place('dau', -53.6, z, z, .9, .24)
    for x, z, yaw in ((-53.7, -218.6, math.pi / 2), (-53.7, -202.6, math.pi / 2), (-26.0, -205.6, 0), (-26.0, -214.8, math.pi)):
        place('ghe', x, z, yaw, 1, .5)
    for z in np.arange(-346, -112, 11):
        if not (-152 < z < -140 or -218 < z < -206 or -271 < z < -258 or -188 < z < -161):
            place('bang' if rng.random() < .4 else 'su', 53.2, z, z, .72 if rng.random() < .5 else .9, .2)
    for z in np.arange(-204, -96, 9):
        if not -152 < z < -139:
            place('hoangnam', 67.4, z, z, 1.0, .2)
    # Hai hàng cây dọc đường ra cổng phụ và vườn quanh khối bát giác.
    for z in np.arange(-16, 78, 7.8):
        if not 9 < z < 20:
            place('bang', -210.3, z, z, rng.uniform(.85, 1.1), .3)
            if not 57 < z < 67:
                if not 17 < z + 2 < 34:  # chừa tháp thang khối trắng Khu E
                    place('dau', -197.6, z + 2, z, rng.uniform(.8, 1.05), .26)
    for x, z in scatter(-152, -106, -20, -8, 7, [(-151, -103, -21, -3)]) + scatter(-275, -266, -14, 78, 8) + scatter(-194, -160, 42, 56, 6) + scatter(-122, -114, 41, 45, 4):
        place(rng.choice(['bang', 'dau', 'dau']), x, z, x, rng.uniform(.8, 1.1), .26)
    for x in np.arange(136, 200, 9):
        place('dau', x, 24 + (x % 5), x, .75, .22)
    for x in np.arange(-50, 52, 8.5):
        place('dau', x, -377.4 + (x % 2), x, .95, .22)
    for z in np.arange(-372, -146, 8.6):  # hàng dầu cao dọc đường phía tây (tour VR360, điểm 57)
        place('dau', -65.6, z, z, rng.uniform(.95, 1.25), .26)

    # Tường rào, cổng phụ.
    fence = Mesh('Tường rào quanh khuôn viên', group)
    wall_line(kit, fence, [(-79, -112.6), (-79, -379), (96, -379)])
    wall_line(kit, fence, [(-277, -112.6), (-277, 84), (-210.2, 80.2)])
    wall_line(kit, fence, [(74.4, 35.4), (84, 39.3), (205, 39.3), (205, -78.5)], height=2.4, fence=True)
    wall_line(kit, fence, [(205, -90.8), (208, -170), (150, -264), (96, -379)])
    solid(-277, -79, -114, -112.4)
    fence.finish()
    gates = Mesh('Cổng phụ Lê Văn Chí và cổng phụ Võ Văn Ngân', group)
    for side, u, name in ((Side((205, 205.6, -91.6, -77.8), 'E'), 6.9, 'CỔNG LÊ VĂN CHÍ'), (Side((-210.2, -196.8, 79.2, 79.8), 'S'), 6.7, 'CỔNG PHỤ VÕ VĂN NGÂN'),
                          (Side((52.6, 66, -379.3, -378.7), 'N'), 6.7, 'CỔNG KÝ TÚC XÁ')):
        for a in (0, side.length):
            side.box(gates, a - .55, a + .55, -.85, .25, 0, 5.2, kit.brick)
            side.block(a - .55, a + .55, -.85, .25)
        side.box(gates, -.7, side.length + .7, -.95, .35, 5.2, 6.35, kit.sign)
        side.box(gates, -.8, side.length + .8, -1.0, .40, 6.35, 6.5, kit.kerb)
        lettering(group, 'TRƯỜNG ĐẠI HỌC CÔNG NGHỆ KỸ THUẬT TP. HỒ CHÍ MINH', side, u, .37, 6.02, side.length - 1, .34, kit.letter, kit.bold)
        lettering(group, name, side, u, .37, 5.56, side.length * .6, .42, kit.gold, kit.bold)
        inner = Side((side.x0, side.x1, side.z0, side.z1), {'S': 'N', 'N': 'S', 'E': 'W'}[side.face])
        lettering(group, 'HCMUTE', inner, side.length - u, .97 + .02, 5.78, side.length * .5, .62, kit.letter, kit.bold)
        for i in range(int((side.length - 1.2) / .32)):
            a = .7 + i * .32
            side.box(gates, a, a + .045, -.35, -.30, .12, 2.15 + .18 * math.sin(i * .7), kit.frame)
        for h in (.12, 1.1, 1.95):
            side.box(gates, .55, side.length - .55, -.36, -.29, h, h + .06, kit.frame)
        side.block(.3, side.length - .3, -.45, -.2)
        x, z = side.at(u, -2.2)
        lamp(x, 4.9, z, 36, 13)
        px, pz = side.at(side.length + 2.4, -2.6)
        span(gates, px - 1.3, px + 1.3, pz - 1.3, pz + 1.3, 0, 2.6, kit.white)
        span(gates, px - 1.7, px + 1.7, pz - 1.7, pz + 1.7, 2.6, 2.78, kit.mint)
        solid(px - 1.3, px + 1.3, pz - 1.3, pz + 1.3)
        booth = Side((px - 1.3, px + 1.3, pz - 1.3, pz + 1.3), 'S')
        for face in 'SNEW':
            window(kit, gates, Side((px - 1.3, px + 1.3, pz - 1.3, pz + 1.3), face), 1.3, 1.05, 1.6, 1.05, lit=.8, mullions=1, transom=False, sill=False)
    gates.finish()

    # Bảng LED ở góc giao lộ phía Khu F (ảnh 161259).
    board = Mesh('Bảng LED góc giao lộ', group)
    face = Side((67.6, 73.2, -95.4, -95.0), 'S')
    face.box(board, 0, 5.6, -.4, 0, 1.0, 4.2, kit.frame)
    face.box(board, .12, 5.48, 0, .02, 1.12, 4.08, emissive('Màn LED xanh', (.02, .10, .42), 1.0))
    for u in (.5, 5.1):
        face.box(board, u - .1, u + .1, -.35, -.15, 0, 1.0, kit.steel)
    face.block(0, 5.6, -.4, .05)
    board.finish()
    lettering(group, 'HCMUTE', face, 2.8, .035, 3.15, 4.4, .95, kit.letter, kit.bold)
    lettering(group, 'NHÂN BẢN · SÁNG TẠO · HỘI NHẬP', face, 2.8, .035, 2.05, 4.7, .34, kit.gold, kit.bold)
    lamp(70.4, 2.8, -93.6, 16, 9, '5f9dff')

    # Đèn đường, đèn vườn. Khu cũ giữ nguyên mốc đèn đã có.
    for z in np.arange(-330, -96, 22):
        street_lamp(65.2, z, math.pi)
    for z in np.arange(-366, -118, 22):
        street_lamp(-54.4, z - (6 if abs(z + 211) < 4 else 0), math.pi)  # tránh che lối vào Khoa Điện
    for x in (-46, -27, -12.2, 11, 30, 48):
        street_lamp(x, -97.2 if x > -20 else -101.0 + (x + 27) * .09, math.pi / 2)
    for x in (-15.2, 22.6):
        street_lamp(x, -111.6, -math.pi / 2)
    for x in np.arange(140, 204, 20):
        street_lamp(x, -89.8, -math.pi / 2)
    for z in (-240, -196, -160, -124):
        street_lamp(131.9, z, math.pi)
    for x, z, yaw in [(82, -208, math.pi / 2), (108, -208, math.pi / 2), (84, -259.6, math.pi / 2), (112, -259.6, math.pi / 2), (36, -349.6, math.pi / 2), (21, -349.6, math.pi / 2), (-20, -349.6, math.pi / 2), (-44, -349.6, math.pi / 2),
                      (-199, 35, math.pi), (-199, -6, math.pi), (-199, 52, math.pi), (-199, 70, math.pi), (156, -40, 0), (156, 4, 0), (30.7, -131, 0), (52.4, -124, math.pi), (52.4, -142, math.pi)]:
        street_lamp(x, z, yaw)
    for z in (-256, -236, -220, -204, -190):
        garden_lamp(30.6, z)
    for x, z in [(38, -179.8), (48, -185.0), (-23.0, -187), (-23.0, -210.2), (-23.0, -232), (-20.4, -246.6), (28.2, -246.6), (-45, -238.9), (28.0, -152.4), (28.2, -121.0), (-53.2, -160), (-53.2, -178), (-100, 1.6), (-126, -8.2), (-136.6, 37.2), (-160, 39)]:
        garden_lamp(x, z)

    # Xe đỗ dọc đường và sân bê tông.
    for x, z, yaw, k in [(33.7, -116.0, math.pi / 2, 3), (48.0, -147.0, math.pi / 2, 1), (62.9, -168, math.pi / 2, 0), (62.9, -190, math.pi / 2, 1), (55.7, -250, math.pi / 2, 2), (122.6, -146, 0, 0), (-190, 12.4, 0, 1), (-183, 12.6, 0, 3)]:
        place(f'xe{k}', x, z, yaw, 1)
        w, d = (2.2, 1.0) if abs(math.cos(yaw)) > .5 else (1.0, 2.2)
        solid(x - w, x + w, z - d, z + d, 0, 1.5)
    houses = city(kit, group)
    print(f'[khuôn viên] phố xung quanh: {houses} nhà')

    views.update({
        'vuon-hoa': [-20.6, 1.69, -112.2, .72, -.04], 'san-be-tong': [30.6, 1.69, -121.4, -.9, -.02], 'rung-cay': [28.2, 1.69, -186, -.10, .05],
        'sau-trung-tam': [22.0, 1.69, -104.2, 1.44, .05], 'duong-sau': [-30.5, 1.69, -105.8, -1.38, .05],
        'giao-lo': [59.4, 1.69, -104, 1.5, .04], 'cong-lvc': [186, 1.69, -84.6, -math.pi / 2, .03], 'duong-tay': [-59.6, 1.69, -118, 0, .05],
        'cong-phu': [-203.5, 1.69, 66, math.pi, .04]})
    return group


# ---------- Phần 2: các tòa nhà còn thiếu ----------

def f1(kit, decor, group):
    rect = (76, 120, -179, -152)
    x0, x1, z0, z1 = rect
    fh, count = 3.7, 8
    top = 4.6 + fh * (count - 1)
    shell = Mesh('Tòa nhà F1 · thân nhà', group)
    detail = Mesh('Tòa nhà F1 · kính, lam và khung', group)
    # Tầng trệt là sảnh mở phía nam, tường ba phía còn lại.
    towers.f1_floors(group, decor)
    span(shell, x0, x0 + .3, z0, z1, 0, 4.35, kit.white)
    span(shell, x1 - .3, x1, z0, z1, 0, 4.35, kit.white)
    span(shell, x0, x1, z0, z0 + .3, 0, 4.35, kit.white)
    span(shell, x0 + .3, x1 - .3, z0 + .3, z1, -.03, .30, kit.paver)
    for wall in ((x0, x0 + .3, z0, z1), (x1 - .3, x1, z0, z1), (x0, x1, z0, z0 + .3)):
        solid(*wall)
    cursor = x0 + .3
    for c in (*towers.DOORS, None):  # tường sau sảnh, chừa cửa vào hai buồng thang
        end = c - .85 if c else x1 - .3
        span(shell, cursor, end, z0 + 9, z0 + 9.3, .3, 4.35, kit.white)
        solid(cursor, end, z0 + 9, z0 + 9.3, 0, 4.3)
        if c:
            span(shell, end, c + .85, z0 + 9, z0 + 9.3, 2.75, 4.35, kit.white)
            for x in (c - .85, c + .85):
                span(detail, x - .06, x + .06, z0 + 8.96, z0 + 9.36, .3, 2.81, kit.frame)
            span(detail, c - .91, c + .91, z0 + 8.96, z0 + 9.36, 2.75, 2.87, kit.frame)
            cursor = c + .85
    level(x0, x1, z0, z1, .30)
    south, north, west, east = (Side(rect, f) for f in 'SNWE')
    for side in (south, north):
        # Khung cam đào viền mảng kính xanh két, dải ngang trắng từng tầng.
        L = side.length
        side.box(shell, 0, 4.6, 0, .55, 4.35, top, kit.peach)
        side.box(shell, L - 4.6, L, 0, .55, 4.35, top, kit.peach)
        side.box(shell, 0, L, 0, .55, top - 1.5, top + .9, kit.peach)
        for f in range(1, count):
            h = 4.6 + (f - 1) * fh
            for i in range(14):
                u = 4.6 + (i + .5) * (L - 9.2) / 14
                w = (L - 9.2) / 14
                side.box(detail, u - w / 2 - .03, u - w / 2 + .03, .02, .17, h + .55, h + fh - .45, kit.frame)
            side.box(shell, 6.6, L - 6.6, 0, .72, h - .45, h + .55, kit.white)
            side.box(detail, 4.6, L - 4.6, .04, .16, h + 1.9, h + 1.95, kit.frame)
            for u in (2.3, L - 2.3):
                window(kit, detail, Side((x0, x1, z0 - .55, z1 + .55), side.face), u, h + 1.0, 1.5, 1.6, lit=.08)
    for side in (west, east):
        for f in range(1, count):
            h = 4.6 + (f - 1) * fh
            side.box(detail, 11.4, 15.6, 0, .35, h - .1, h + .16, kit.white)
            for h1 in (.55, .85, 1.15):
                side.box(detail, 11.6, 15.4, .28, .32, h + h1, h + h1 + .04, kit.steel)
            for u in (4.2, 7.2, 19.8, 22.8):
                window(kit, detail, side, u, h + 1.1, .95, 1.25, lit=.06, mullions=0)
    # Mái: lan can, giàn lam, tum kỹ thuật.
    span(shell, x0 - .2, x1 + .2, z0 - .75, z1 + .75, top + .9, top + 1.05, kit.white)
    span(shell, x0 + 12, x0 + 31, z0 + 8, z0 + 19, top, top + 4.4, kit.peach)
    for i in range(20):
        span(detail, x0 + 5 + i * 1.8, x0 + 5.16 + i * 1.8, z1 - 5.5, z1 + .4, top + 2.6, top + 2.85, kit.white)
    for u in (5, 14, 23, 32, 39):
        span(detail, x0 + u, x0 + u + .22, z1 - .1, z1 + .12, top + .9, top + 2.6, kit.white)
        span(detail, x0 + u, x0 + u + .22, z1 - 5.4, z1 - 5.18, top + .9, top + 2.6, kit.white)
    # Sảnh: cột ốp đá, quầy, thang máy, trần đèn, tam cấp.
    for u in (4, 11.2, 18.4, 25.6, 32.8, 40):
        for z in (z1 - .7, z1 - 8.8):
            span(shell, x0 + u - .38, x0 + u + .38, z - .38, z + .38, .3, 4.35, kit.plaster)
            solid(x0 + u - .38, x0 + u + .38, z - .38, z + .38, 0, 4.3)
    for i in range(5):
        z = z1 + (5 - i) * .36
        span(shell, x0 + 8, x1 - 8, z1, z, -.03, .06 * (i + 1), kit.slate)
    level(x0 + 8, x1 - 8, z1, z1 + 1.8, .02, .30)
    for u0, u1 in ((.3, 8), (36, 43.7)):
        span(shell, x0 + u0, x0 + u1, z1 - .25, z1, .3, 1.2, kit.plaster)
        solid(x0 + u0, x0 + u1, z1 - .25, z1, 0, 1.2)
    span(detail, x0 + 18, x0 + 26, z0 + 12, z0 + 13, .3, 1.42, kit.brick)
    span(detail, x0 + 17.8, x0 + 26.2, z0 + 11.85, z0 + 13.2, 1.42, 1.5, kit.slate)
    solid(x0 + 17.8, x0 + 26.2, z0 + 11.85, z0 + 13.2, 0, 1.5)
    back = Side((x0, x1, z0, z0 + 9.3), 'S')
    for u in (37,):
        door(kit, detail, back, u, 1.7, 2.4, .3)
    for u in (6, 14, 22, 30, 38):
        for z in (z1 - 4.5, z1 - 13):
            span(detail, x0 + u - 1.1, x0 + u + 1.1, z - .09, z + .09, 4.27, 4.35, kit.tube)
    for u in (10, 22, 34):
        lamp(x0 + u, 3.1, z1 - 5.5, 24, 13, 'f8f6ef')
        lamps[-1].append(1)
    # Mái đón trước sảnh.
    span(shell, x0 + 12, x1 - 12, z1, z1 + 5.2, 4.1, 4.45, kit.white)
    for u in (13, 31):
        span(shell, x0 + u - .22, x0 + u + .22, z1 + 4.4, z1 + 4.84, 0, 4.1, kit.white)
        solid(x0 + u - .22, x0 + u + .22, z1 + 4.4, z1 + 4.84)
    shell.finish()
    detail.finish()
    sign = Side((x0 + 12, x1 - 12, z0, z1 + 5.2), 'S')
    lettering(group, 'TÒA NHÀ F1', sign, 10, .06, 4.95, 7.5, .78, kit.gold, kit.bold)
    board = Mesh('Tòa nhà F1 · biển khoa', group)
    signs.board(board, back, 22.6, .06, 3.05, 'vp-fae', width=4.4, back=kit.white, lit=True)
    signs.board(board, back, 27.6, .06, 2.75, 'logo-truong', height=1.3, back=kit.white)
    board.finish()
    views['f1'] = [98, 1.69, -141.5, 0, .22]


def viet_duc(kit, group):
    rect = (72, 118, -140, -113)
    x0, x1, z0, z1 = rect
    mesh = Mesh('Trung tâm Việt Đức', group)
    span(mesh, x0, x1, z0, z1, 0, 8.2, kit.white)
    solid(*rect)
    span(mesh, x0 - .03, x1 + .03, z0 - .03, z1 + .03, 0, .85, kit.slate)
    gable(mesh, rect, 8.2, 3.1, kit.mint, kit.white, along='x')
    west, south, north = Side(rect, 'W'), Side(rect, 'S'), Side(rect, 'N')
    # Mặt tây nhìn ra giao lộ: khối kính xanh hai tầng, mái đón.
    west.box(mesh, 5, 22, 0, .5, 3.6, 8.0, surface('Ốp nhôm xanh Việt Đức', (.02, .19, .30), .35, metal=.4))
    for i in range(8):
        west.box(mesh, 5.6 + i * 2, 7.35 + i * 2, .5, .55, 4.3, 6.7, kit.pane(.12, kit.teal))
        west.box(mesh, 5.6 + i * 2, 7.35 + i * 2, .02, .08, .95, 3.2, kit.pane(.12))
        west.box(mesh, 7.35 + i * 2, 7.6 + i * 2, .02, .12, .3, 3.5, kit.frame)
    west.box(mesh, 9, 18, .5, 3.2, 3.35, 3.6, kit.white)
    door(kit, mesh, Side((x0 - .1, x1, z0, z1), 'W'), 13.5, 2.6, 2.7)
    for side in (south, north):
        for f, h in ((0, 1.25), (1, 5.1)):
            for i in range(11):
                window(kit, mesh, side, 2.6 + i * 4.08, h, 2.7, 1.75, lit=.06, mullions=2)
        for i in range(12):
            side.box(mesh, .45 + i * 4.08 - .16, .45 + i * 4.08 + .16, 0, .24, 0, 8.2, kit.plaster)
        for i in (1, 4, 7, 9):
            aircon(kit, mesh, side, 4.6 + i * 4.08, 3.55)
    mesh.finish()
    lettering(group, 'TRUNG TÂM VIỆT ĐỨC', west, 13.5, .56, 7.35, 11, .62, kit.letter, kit.bold)
    lamp(x0 - 2, 3.1, -126.5, 30, 12)
    views['viet-duc'] = [61.6, 1.69, -107, -1.06, .10]


def workshop(kit, group, name, rect, eave, rise, roof, wall, *, along='x', doors=(), sign=None, sign_face='S', windows=1.9):
    x0, x1, z0, z1 = rect
    mesh = Mesh(name, group)
    span(mesh, x0, x1, z0, z1, 0, eave, wall)
    span(mesh, x0 - .04, x1 + .04, z0 - .04, z1 + .04, 0, .7, kit.concrete)
    solid(*rect)
    gable(mesh, rect, eave, rise, roof, wall, along=along, seam=roof)
    taken = {}
    for face, u, w in doors:
        shutter(kit, mesh, Side(rect, face), u, w, min(3.6, eave - .8))
        taken.setdefault(face, []).append((u - w / 2 - .6, u + w / 2 + .6))
        x, z = Side(rect, face).at(u, 1.4)
        lamp(x, 3.6, z, 20, 10)
        Side(rect, face).box(mesh, u - .22, u + .22, .1, .5, 3.95, 4.08, kit.warm)
    for face in 'SNEW':
        side = Side(rect, face)
        n = max(1, int(side.length / 4.4))
        for i in range(n):
            u = (i + .5) * side.length / n
            side.box(mesh, i * side.length / n - .14, i * side.length / n + .14, 0, .2, 0, eave, kit.plaster)
            if any(a < u + 1.2 and b > u - 1.2 for a, b in taken.get(face, [])):
                continue
            window(kit, mesh, side, u, windows, 2.3, 1.3, lit=.045, mullions=3, transom=False, bars=True)
            if i % 3 == 1:
                aircon(kit, mesh, side, u + 1.75, 2.2)
    mesh.finish()
    if sign:
        side = Side(rect, sign_face)
        width = min(side.length * .6, len(sign) * .55)
        plate = Mesh('Biển · ' + sign, group)
        side.box(plate, side.length / 2 - width / 2 - .3, side.length / 2 + width / 2 + .3, .2, .28, eave - .78, eave - .06, kit.sign)
        plate.finish()
        lettering(group, sign, side, side.length / 2, .30, eave - .42, width, .44, kit.letter, kit.bold)


def hollow(kit, decor, group, name, rect, eave, rise, roof, wall, inner, *, along='x', doors=(), sign=None, sign_face='S',
           windows=(1.9, 1.3, 2.3), extra=(), truss=None):
    """Xưởng vào được: tường dày có ô cửa thật, mái tôn hai lớp, vì kèo. Đồ đạc nằm trong campus_rooms.py."""
    x0, x1, z0, z1 = rect
    mesh = Mesh(name, group)
    span(mesh, x0, x1, z0, z1, -.03, .045, kit.concrete)
    for face in 'SNEW':
        side = Side(rect, face)
        holes = [(u - w / 2, u + w / 2, 0, tall, 'cua') for f, u, w, tall in doors if f == face] + [(u0, u1, h0, h1, kind) for f, u0, u1, h0, h1, kind in extra if f == face]
        n = max(1, int(side.length / 4.4))
        for i in range(n):
            u = (i + .5) * side.length / n
            side.box(mesh, i * side.length / n - .14, i * side.length / n + .14, 0, .12, 0, eave, kit.plaster)
            if not any(a < u + 1.4 and b > u - 1.4 for a, b, *_ in holes):
                holes.append((u - windows[2] / 2, u + windows[2] / 2, windows[0], windows[0] + windows[1], 'song'))
                if i % 3 == 1:
                    aircon(kit, mesh, side, u + 1.75, 2.2)
        rooms.openwall(mesh, decor, side, eave, holes, wall, inner, skirt=(kit.concrete, .7, .04))
        for f, u, w, tall in doors:
            if f != face:
                continue
            for s in (-1, 1):
                side.box(mesh, u + s * w / 2 - .06, u + s * w / 2 + .06, -.02, .16, 0, tall, kit.steel)
            if w > 2.2:  # cửa cuốn đang kéo lên
                side.box(mesh, u - w / 2 - .1, u + w / 2 + .1, .04, .42, tall, tall + .40, kit.zinc)
                for k in range(3):
                    side.box(mesh, u - w / 2, u + w / 2, .08, .11, tall - .16 - k * .15, tall - .02 - k * .15, kit.zinc)
            side.box(mesh, u - .22, u + .22, .1, .5, tall + .50, tall + .62, kit.warm)
            x, z = side.at(u, 1.4)
            lamp(x, tall + .3, z, 20, 10)
            level(*sorted((side.at(u - w / 2, -.3)[0], side.at(u + w / 2, .1)[0])), *sorted((side.at(u - w / 2, -.3)[1], side.at(u + w / 2, .1)[1])), .05)
    gable(mesh, rect, eave, rise, roof, wall, along=along, seam=roof)
    a0, a1, b0, b1 = (x0, x1, z0, z1) if along == 'x' else (z0, z1, x0, x1)
    mid = (b0 + b1) / 2
    P = (lambda a, b, h: (a, b, h)) if along == 'x' else (lambda a, b, h: (b, a, h))
    sheeting = decor.roofx if along == 'x' else decor.roofz
    for b in (b0, b1):
        quad = [P(a0, b, eave - .10), P(a1, b, eave - .10), P(a1, mid, eave + rise - .10), P(a0, mid, eave + rise - .10)]
        sheet(mesh, quad if (b == b0) == (along == 'x') else quad[::-1], sheeting)
    for a, inward in ((a0 + .24, 1), (a1 - .24, -1)):
        tri = [P(a, b0, eave), P(a, b1, eave), P(a, mid, eave + rise)]
        sheet(mesh, tri if (inward > 0) != (along == 'x') else tri[::-1], inner)
    truss = truss or kit.steel
    count = max(2, round((a1 - a0) / 5.4))
    for i in range(count + 1):
        a = min(a1 - .4, max(a0 + .4, a0 + (a1 - a0) * i / count))
        line = [P(a, b0 + .3, eave - .28), P(a, mid, eave + rise - .32), P(a, b1 - .3, eave - .28)]
        mesh.tube([(x, -z, h) for x, z, h in line], .13, truss, 4)
        if 0 < i < count:
            tie = [P(a, b0 + .3, eave - .30), P(a, b1 - .3, eave - .30)]
            mesh.tube([(x, -z, h) for x, z, h in tie], .035, truss, 5)
    for b in np.arange(b0 + 1.6, b1 - 1, 1.9):
        h = eave + rise * (1 - abs(b - mid) / ((b1 - b0) / 2)) - .16
        mesh.tube([(x, -z, q) for x, z, q in (P(a0 + .2, b, h), P(a1 - .2, b, h))], .045, truss, 4)
    mesh.finish()
    if sign:
        side = Side(rect, sign_face)
        width = min(side.length * .6, len(sign) * .55)
        plate = Mesh('Biển · ' + sign, group)
        side.box(plate, side.length / 2 - width / 2 - .3, side.length / 2 + width / 2 + .3, .13, .20, eave - .78, eave - .06, kit.sign)
        plate.finish()
        lettering(group, sign, side, side.length / 2, .22, eave - .42, width, .44, kit.letter, kit.bold)


def dormitory(kit, group):
    rect = (-2, 46, -342, -328)
    x0, x1, z0, z1 = rect
    fh, storeys = 3.3, 4
    mesh, rails = Mesh('Ký túc xá D · thân nhà', group), Mesh('Ký túc xá D · lan can và phơi đồ', group)
    top = fh * storeys
    span(mesh, x0, x1, z0, z1 - 2.1, 0, top, kit.plaster)
    solid(x0, x1, z0, z1 - 2.1)
    side, back = Side((x0, x1, z0, z1 - 2.1), 'S'), Side(rect, 'N')
    cloth = [surface('Áo phơi ' + str(i), c, .9, double=True) for i, c in enumerate([(.62, .64, .62), (.05, .12, .35), (.45, .06, .06), (.65, .55, .2)])]
    for f in range(storeys):
        h = f * fh
        span(mesh, x0, x1, z1 - 2.1, z1, h - .16 if f else -.03, h + .06, kit.white if f else kit.concrete)
        for i in range(13):
            u = 1.9 + i * 3.7
            door(kit, rails, side, u, .92, 2.15, h + .06, glazed=False)
            window(kit, rails, side, u + 1.55, h + 1.15, 1.2, 1.2, lit=.14, mullions=1, transom=False, bars=True)
            window(kit, rails, back, u, h + 1.2, 1.5, 1.2, lit=.12, mullions=1, transom=False)
            if f and rng.random() < .55:
                a = u + rng.uniform(-.8, .8)
                w = rng.uniform(.4, .62)
                x = x0 + a
                sheet(rails, [(x - w / 2, z1 - .32, h + 1.55), (x + w / 2, z1 - .32, h + 1.55), (x + w / 2, z1 - .28, h + 2.3), (x - w / 2, z1 - .28, h + 2.3)], rng.choice(cloth))
        if f:
            span(rails, x0, x1, z1 - .12, z1, h + .06, h + .36, kit.white)
            span(rails, x0, x1, z1 - .10, z1 - .03, h + 1.02, h + 1.09, kit.red)
            for i in range(int((x1 - x0) / .30)):
                a = x0 + i * .30
                span(rails, a, a + .03, z1 - .08, z1 - .05, h + .36, h + 1.02, kit.steel)
        for i in range(14):
            a = x0 + .15 + i * (x1 - x0 - .3) / 13
            span(mesh, a - .15, a + .15, z1 - .3, z1, h, h + fh, kit.plaster)
            if not f:
                solid(a - .15, a + .15, z1 - .3, z1)
        for i in (2, 6, 10):
            a = x0 + 3.4 + i * 3.7
            span(rails, a - .6, a + .6, z1 - 1.2, z1 - 1.1, h + fh - .26, h + fh - .2, kit.tube)
    gable(mesh, (x0, x1, z0, z1), top, 2.2, kit.mint, kit.plaster, along='x')
    mesh.finish()
    rails.finish()
    lettering(group, 'KÝ TÚC XÁ D', Side((x0, x1, z0, z1 + .05), 'S'), 24, .02, fh + .21 + .02, 4.2, .26, kit.red, kit.bold)
    for u in (8, 24, 40):
        lamp(x0 + u, 2.8, z1 - .9, 15, 9, 'd9ecff')
    views['ktx'] = [14.4, 1.69, -316.2, -.3, .16]


def shelter(kit, group):
    """Hai mái bạt trắng lớn phía Khu E, dưới là sân bóng rổ và bóng chuyền."""
    court = tiled('Sơn sân thể thao xanh lục', (.16, .34, .27), 'paint', 3.8)
    zone = tiled('Sơn sân thể thao xanh lam', (.13, .25, .42), 'paint', 3.8)
    for index, (x0, x1, z0, z1) in enumerate([(-157, -119, -4, 33), (-114.5, -78.5, 5, 37)]):
        mesh = Mesh(f'Sân mái che {index + 1}', group)
        span(mesh, x0, x1, z0, z1, -.03, .06, court if index else zone)
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        half_x, half_z = 14, 7.6
        for a, b, c, d in [(cx - half_x, cx + half_x, cz - half_z, cz - half_z + .07), (cx - half_x, cx + half_x, cz + half_z - .07, cz + half_z),
                           (cx - half_x, cx - half_x + .07, cz - half_z, cz + half_z), (cx + half_x - .07, cx + half_x, cz - half_z, cz + half_z), (cx - .035, cx + .035, cz - half_z, cz + half_z)]:
            span(mesh, a, b, c, d, .06, .07, kit.paint)
        strip(mesh, [(cx + 1.8 * math.cos(t * math.tau / 32), -cz + 1.8 * math.sin(t * math.tau / 32)) for t in range(33)], .07, kit.paint, z=.071)
        n, rows = 12, 6
        for r in range(rows + 1):
            z = z0 + (z1 - z0) * r / rows
            for x in (x0, x1):
                mesh.tube([(x, -z, 0), (x, -z, 6.2)], .16, kit.white, 10)
                solid(x - .17, x + .17, z - .17, z + .17)
            arch = [(x0 + (x1 - x0) * i / n, -z, 6.2 + 3.2 * math.sin(math.pi * i / n)) for i in range(n + 1)]
            mesh.tube(arch, .10, kit.steel, 6)
        for r in range(rows):
            za, zb = z0 + (z1 - z0) * r / rows, z0 + (z1 - z0) * (r + 1) / rows
            for i in range(n):
                xa, xb = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
                ha, hb = (6.35 + 3.2 * math.sin(math.pi * k / n) for k in (i, i + 1))
                sheet(mesh, [(xa, zb, ha), (xb, zb, hb), (xb, za, hb), (xa, za, ha)], kit.fabric)
        for s in (-1, 1):
            if index == 0:
                x = cx + s * (half_x + .9)
                mesh.tube([(x, -cz, 0), (x, -cz, 2.9), (x - s * 1.1, -cz, 3.25)], .08, kit.steel, 8)
                span(mesh, x - s * 1.1 - .03, x - s * 1.1 + .03, cz - .9, cz + .9, 2.85, 3.9, kit.white)
                ring = [(x - s * 1.42 + .23 * math.cos(k * math.tau / 14), -cz + .23 * math.sin(k * math.tau / 14), 3.05) for k in range(15)]
                mesh.tube(ring, .014, kit.red, 5)
                solid(x - .12, x + .12, cz - .12, cz + .12)
            else:
                mesh.tube([(cx, -(cz + s * (half_z + .7)), 0), (cx, -(cz + s * (half_z + .7)), 2.5)], .05, kit.steel, 8)
        if index:
            for h in (1.6, 1.85, 2.1, 2.35):
                span(mesh, cx - .008, cx + .008, cz - half_z - .7, cz + half_z + .7, h, h + .016, kit.white)
            for k in range(60):
                z = cz - half_z - .7 + k * (2 * half_z + 1.4) / 59
                span(mesh, cx - .006, cx + .006, z - .006, z + .006, 1.6, 2.36, kit.white)
        for dx in (-9, 0, 9):
            span(mesh, cx + dx - .7, cx + dx + .7, cz - .12, cz + .12, 7.4, 7.5, kit.tube)
        lamp(cx - 8, 7, cz, 60, 21, 'd9ecff')
        lamp(cx + 8, 7, cz, 60, 21, 'd9ecff')
        mesh.finish()
    views['san-mai-che'] = [-112, 1.69, -4.6, 2.19, .08]


def octagon(kit, group):
    """Khối lớp học bát giác E.4: vành hai tầng quanh sân giữa."""
    mesh = Mesh('Khối lớp học bát giác E4', group)
    cx, cz, outer, inner = -141, 52, 12.4, 6.0
    ring = lambda r, h: [(cx + r * math.cos(math.pi / 8 + k * math.pi / 4), cz + r * math.sin(math.pi / 8 + k * math.pi / 4), h) for k in range(8)]
    for k in range(8):
        if k == 5:
            continue  # chừa lối vào sân giữa phía bắc
        j = (k + 1) % 8
        lo, hi = 0, 7.0
        o0, o1, i0, i1 = ring(outer, lo), ring(outer, hi), ring(inner, lo), ring(inner, hi)
        sheet(mesh, [o0[j], o0[k], o1[k], o1[j]], kit.plaster)
        sheet(mesh, [i0[k], i0[j], i1[j], i1[k]], kit.brick)
        for a, b, c, d in (((o0[k], i0[k], i1[k], o1[k])), ((i0[j], o0[j], o1[j], i1[j]))):
            sheet(mesh, [a, b, c, d], kit.plaster)
        r0, r1 = ring(outer + .9, 6.7), ring(inner - .8, 6.7)
        mid = ring((outer + inner) / 2, 9.0)
        sheet(mesh, [r0[j], r0[k], mid[k], mid[j]], kit.mint)
        sheet(mesh, [mid[j], mid[k], r1[k], r1[j]], kit.mint)
        sheet(mesh, [r0[k], r0[j], r1[j], r1[k]], kit.white)
        # Cửa sổ hai mặt, hai tầng.
        for points, sign in ((ring(outer + .02, 0), 1), (ring(inner - .02, 0), -1)):
            ax, az, _ = points[k]
            bx, bz, _ = points[j]
            n = 3 if sign > 0 else 2
            for i in range(n):
                t0, t1 = (i + .22) / n, (i + .78) / n
                for h in (1.1, 4.4):
                    quad = [(ax + (bx - ax) * t0, az + (bz - az) * t0, h), (ax + (bx - ax) * t1, az + (bz - az) * t1, h),
                            (ax + (bx - ax) * t1, az + (bz - az) * t1, h + 1.5), (ax + (bx - ax) * t0, az + (bz - az) * t0, h + 1.5)]
                    sheet(mesh, quad if sign < 0 else quad[::-1], kit.pane(.09))
        # Va chạm gần đúng bằng các ô nhỏ theo vành.
        for s in range(5):
            for r in np.arange(inner + .9, outer, 2.2):
                a = math.pi / 8 + (k + (s + .5) / 5) * math.pi / 4
                rr = r * math.cos(math.pi / 8) / math.cos((s + .5) / 5 * math.pi / 4 - math.pi / 8)
                solid(cx + rr * math.cos(a) - 1.15, cx + rr * math.cos(a) + 1.15, cz + rr * math.sin(a) - 1.15, cz + rr * math.sin(a) + 1.15)
    sheet(mesh, ring(inner, .03)[::-1], kit.slate)
    mesh.finish()
    place('su', cx, cz + 1, 0, 1.5, .3)
    lamp(cx + 2.6, 3.4, cz - 1, 20, 11)
    place('den5', cx + 2.6, cz - 1, 0, 1, .14)
    views['bat-giac'] = [cx + 14.4, 1.69, 36.6, 2.36, .06]


def solar_parking(kit, group):
    """Bãi giữ xe sinh viên phía đông sân bóng: mái tôn đỏ gỉ, dải pin mặt trời."""
    panel = surface('Tấm pin mặt trời bãi xe', (.016, .035, .10), .16, metal=.5)
    mesh = Mesh('Bãi xe sinh viên mái pin mặt trời', group)
    for i, z in enumerate(np.arange(-77, 6, 8.3)):
        x0, x1 = 159.5, 199.5 - max(0, (z + 10)) * .5
        a, b = z, z + 5.4
        for x in np.arange(x0 + 1, x1, 7.6):
            for zz, h in ((a + .4, 2.75), (b - .4, 3.45)):
                span(mesh, x - .07, x + .07, zz - .07, zz + .07, 0, h, kit.steel)
                solid(x - .1, x + .1, zz - .1, zz + .1)
        for d, mat in ((0, kit.rust), (.05, kit.rust)):
            quad = [(x0, a, 2.72 + d), (x1, a, 2.72 + d), (x1, b, 3.52 + d), (x0, b, 3.52 + d)]
            sheet(mesh, quad if d == 0 else quad[::-1], mat)
        for x in np.arange(x0 + 7, x1 - 8, 2.1):
            sheet(mesh, [(x, a + .3, 2.86), (x, b - .3, 3.58), (x + 2.0, b - .3, 3.58), (x + 2.0, a + .3, 2.86)], panel)
        if i % 2 == 0:
            for x in (170, 186):
                if x < x1:
                    span(mesh, x - .6, x + .6, a + 2.6, a + 2.7, 2.9, 2.96, kit.tube)
                    lamp(x, 2.7, a + 2.7, 18, 10, 'd9ecff')
        for x in np.arange(x0 + 1.6, x1 - 1, .82):
            if rng.random() < (.42 if i % 3 else .16):
                place(f'xm{rng.randrange(3)}', x, z + 2.7 + rng.uniform(-.1, .1), math.pi / 2 + rng.uniform(-.09, .09), 1)
        solid(x0 + 1.2, x1 - .6, z + 1.8, z + 3.6, 0, 1.05) if i % 3 else None
    mesh.finish()
    views['bai-xe'] = [155.4, 1.69, -30, -math.pi / 2, .02]


def sawtooth_hall(kit, decor, group, name, rect, bays, roofs, eave, front, wide=None):
    """Nhà xưởng mái răng cưa, kính lấy sáng quay về phía bắc."""
    x0, x1, z0, z1 = rect
    mesh = Mesh(name, group)
    span(mesh, *rect, -.03, .045, kit.concrete)
    depth = (z1 - z0) / bays
    for i in range(bays):
        a, b, mat = z0 + i * depth, z0 + (i + 1) * depth, roofs[i % len(roofs)]
        sheet(mesh, [(x0 - .4, b, eave), (x1 + .4, b, eave), (x1 + .4, a, eave + 2.3), (x0 - .4, a, eave + 2.3)], mat)
        light = [(x1 + .4, a, eave), (x0 - .4, a, eave), (x0 - .4, a, eave + 2.3), (x1 + .4, a, eave + 2.3)]
        sheet(mesh, light, kit.glass)
        sheet(mesh, light[::-1], kit.glass)
        for k in range(int((x1 - x0) / 1.1) + 1):
            x = x0 + k * 1.1
            span(mesh, x - .025, x + .025, a - .03, a + .03, eave, eave + 2.25, kit.white)
        sheet(mesh, [(x0, a, eave + 2.18), (x1, a, eave + 2.18), (x1, b, eave - .12), (x0, b, eave - .12)], decor.roofx)
        for x, flip in ((x0, False), (x1, True)):
            tri = [(x, a, eave), (x, b, eave), (x, a, eave + 2.25)]
            sheet(mesh, tri[::-1] if flip else tri, kit.plaster)
            sheet(mesh, tri if flip else tri[::-1], kit.plaster)
        span(mesh, x0 - .5, x1 + .5, b - .12, b + .06, eave - .05, eave + .12, kit.steel)
    for face in 'EWNS':
        side = Side(rect, face)
        n = max(2, int(side.length / 5))
        holes = []
        for i in range(n):
            u = (i + .5) * side.length / n
            side.box(mesh, i * side.length / n - .14, i * side.length / n + .14, 0, .12, 0, eave, kit.plaster)
            if face == front and i in (1, n - 2):
                holes.append((u - 1.8, u + 1.8, 0, 3.4, 'cua'))
                side.box(mesh, u - 1.9, u + 1.9, .04, .42, 3.4, 3.78, kit.zinc)
                for s in (-1, 1):
                    side.box(mesh, u + s * 1.8 - .06, u + s * 1.8 + .06, -.02, .16, 0, 3.4, kit.steel)
                x, z = side.at(u, 1.4)
                lamp(x, 3.9, z, 18, 10)
            elif wide and wide(face, *side.at(u, 0)):  # ô lưới sắt lớn sát nền
                holes.append((u - 2.0, u + 2.0, .35, 3.2, 'song'))
            else:
                holes.append((u - 1.2, u + 1.2, 1.7, 3.2, 'song'))
                if i % 3 == 0:
                    aircon(kit, mesh, side, u + 1.9, 2.5)
        rooms.openwall(mesh, decor, side, eave, holes, kit.plaster, decor.plain, skirt=(kit.concrete, .8, .04))
    mesh.finish()


def south_e(kit, decor, group):
    """Các khối phía nam Khu E theo ảnh vệ tinh: xưởng nhỏ, dãy nhà ven đường. Tòa E5 nằm trong campus_language.py."""
    hollow(kit, decor, group, 'Xưởng in mái xanh ngọc', (-192, -182, -13, 9), 4.4, 1.5, kit.mint, kit.plaster, decor.plain, along='z',
           doors=[('W', 17, 3.0, 2.6)], sign='XƯỞNG IN', sign_face='W', windows=(1.4, 1.5, 2.2))
    shed = Mesh('Nhà kho mái xanh dương', group)
    blue = (-264, -253, 0, 46)
    span(shed, *blue, 0, 4.0, kit.white)
    solid(*blue)
    gable(shed, blue, 4.0, 1.3, kit.blue, kit.white, along='z')
    shed.finish()
    row = Mesh('Dãy nhà ven đường Khu E', group)
    for house, mat, wall in [((-256, -218, 62, 72), kit.mint, kit.plaster), ((-190, -164, 66.5, 72), kit.rust, kit.plaster)]:
        span(row, *house, 0, 4.2, wall)
        solid(*house)
        gable(row, house, 4.2, 1.9, mat, wall, along='x')
        side = Side(house, 'N')
        n = int(side.length / 4.2)
        for i in range(n):
            u = (i + .5) * side.length / n
            if i % 3 == 1:
                door(kit, row, side, u, 1.5, 2.3)
            else:
                window(kit, row, side, u, 1.1, 2.0, 1.5, lit=.16)
    # Dù và bàn ghế ngoài trời.
    for x, z in [(-190, 61.5), (-184.6, 63), (-179, 61.2), (-173.4, 62.8), (-167.8, 61.3)]:
        row.tube([(x, -z, 0), (x, -z, 2.7)], .035, kit.steel, 6)
        for k in range(8):
            a, b = k * math.tau / 8, (k + 1) * math.tau / 8
            sheet(row, [(x, z, 2.75), (x + 1.5 * math.cos(b), z + 1.5 * math.sin(b), 2.25), (x + 1.5 * math.cos(a), z + 1.5 * math.sin(a), 2.25)], kit.fabric if k % 2 else kit.red)
            sheet(row, [(x, z, 2.74), (x + 1.5 * math.cos(a), z + 1.5 * math.sin(a), 2.24), (x + 1.5 * math.cos(b), z + 1.5 * math.sin(b), 2.24)], kit.fabric)
        row.tube([(x, -z, .70), (x, -z, .74)], .55, kit.white, 14)
        for k in range(4):
            a = k * math.tau / 4 + x
            row.box((x + .85 * math.cos(a), -z - .85 * math.sin(a), .22), (.36, .36, .44), kit.red)
        solid(x - .5, x + .5, z - .5, z + .5, 0, .75)
    row.finish()
    lamp(-177, 3.2, 63.5, 22, 12)
    lamp(-237, 3.2, 60.4, 18, 11)


def zone_f():
    group = start('Khu F, xưởng và ký túc xá')
    kit = Kit()
    decor = rooms.Decor(kit)
    f1(kit, decor, group)
    viet_duc(kit, group)
    hollow(kit, decor, group, 'Xưởng khung gầm', (99, 121, -257, -219), 5.4, 2.6, kit.rust, kit.brick, decor.sheet, along='z',
           doors=[('W', 17, 6, 4.2), ('W', 31.8, 1.6, 2.5)], sign='XƯỞNG KHUNG GẦM Ô TÔ', sign_face='W', truss=decor.dark)
    hollow(kit, decor, group, 'Xưởng động cơ', (70, 116, -206, -189), 5.6, 2.3, kit.blue, kit.plaster, decor.plain,
           doors=[('N', 12, 4.2, 3.6), ('N', 30, 4.2, 3.6)], sign='XƯỞNG ĐỘNG CƠ', sign_face='N', extra=[('S', 5.0, 10.4, 1.05, 3.5, 'song'), ('S', 12.0, 16.4, 1.05, 3.5, 'song')], truss=decor.dark)
    split = Mesh('Vách giữa hai xưởng động cơ', group)
    span(split, 89.88, 90.12, -205.8, -189.2, 0, 7.6, decor.plain)
    solid(89.88, 90.12, -205.8, -189.2)
    split.finish()
    hollow(kit, decor, group, 'Xưởng nhiệt - điện lạnh', (70, 92, -257, -219), 5.2, 2.2, kit.zinc, kit.white, decor.plain, along='z',
           doors=[('E', 12, 3.8, 3.4), ('E', 27, 3.8, 3.4)], sign='XƯỞNG NHIỆT - ĐIỆN LẠNH', sign_face='E')
    views['xuong-oto'] = [95.4, 1.69, -240, -math.pi / 2, .02]
    hollow(kit, decor, group, 'Xưởng thực tập gỗ', (70, 109, -291, -272), 4.9, 2.2, kit.mint, kit.plaster, decor.sheet, doors=[('S', 9, 3.6, 3.4), ('S', 28, 3.6, 3.4)], sign='XƯỞNG THỰC TẬP GỖ')
    hollow(kit, decor, group, 'Xưởng đồng sơn', (113, 129, -291, -272), 4.8, 1.9, kit.mint, kit.brick, decor.sheet, doors=[('S', 8, 4, 3.6)], sign='XƯỞNG ĐỒNG SƠN')
    workshop(kit, group, 'Khoa Cơ khí Động lực', (139, 149, -240, -206), 6.4, 1.7, kit.mint, kit.white, along='z', doors=[], sign='KHOA CƠ KHÍ ĐỘNG LỰC', sign_face='W', windows=1.2)
    workshop(kit, group, 'Khu thực hành xây dựng', (139, 178, -197, -96), 7.6, 3.6, kit.mint, kit.zinc, along='z', doors=[('S', 12, 5), ('S', 27, 5), ('W', 30, 5), ('W', 70, 5)], sign='KHU THỰC HÀNH XÂY DỰNG')
    workshop(kit, group, 'Trung tâm dịch vụ ô tô', (181, 201, -160, -96), 6.6, 1.6, kit.zinc, kit.white, along='z', doors=[('S', 6, 4), ('S', 14, 4)], sign='TRUNG TÂM Ô TÔ')
    office = (73, 87, -312, -299)
    mesh = Mesh('Văn phòng phía cổng ký túc xá', group)
    span(mesh, *office, 0, 6.6, kit.plaster)
    solid(*office)
    hip(mesh, office, 6.6, 3.4, surface('Ngói cam văn phòng', (.52, .16, .05), .8))
    for face in 'SNEW':
        for i in range(4):
            for h in (1.1, 4.3):
                side = Side(office, face)
                window(kit, mesh, side, (i + .5) * side.length / 4, h, 1.7, 1.4, lit=.12)
    door(kit, mesh, Side(office, 'W'), 6.5, 1.8, 2.4)
    mesh.finish()
    sawtooth_hall(kit, decor, group, 'Xưởng mái răng cưa Khu E', (-250, -214, -18, 44), 9, [surface('Tôn mái vàng xám', (.44, .42, .30), .55, metal=.2)], 5.6, 'E')
    sawtooth_hall(kit, decor, group, 'Xưởng thực hành mái xanh', (-182, -164, -21, 9), 5, [kit.blue], 4.6, 'E',
                  wide=lambda face, x, z: z < -5 and face in 'NW')
    south_e(kit, decor, group)
    with moved(group, 0, -33):  # ký túc xá nằm phía bắc Khu B, dời cùng Khu B về đúng khoảng cách vệ tinh
        dormitory(kit, group)
    shelter(kit, group)
    octagon(kit, group)
    solar_parking(kit, group)
    return group


# ---------- Phần 3: vật mẫu dùng lặp lại ----------

def round_normals(ob, centre, blend=.75):
    """Pháp tuyến hướng ra ngoài tán giúp mảng lá đón ánh trăng mềm như một khối."""
    mesh = ob.data
    c = Vector(centre)
    normals = []
    for loop in mesh.loops:
        v = mesh.vertices[loop.vertex_index].co
        out = (v - c).normalized()
        normals.append((out * blend + Vector((0, 0, 1)) * (1 - blend)).normalized())
    mesh.normals_split_custom_set(normals)


class Prototype:
    def __init__(self, group, kind, lod):
        self.kind, self.lod = kind, lod
        self.wood = Mesh(f'mau · {kind} · {lod or "chung"} · thân', group)
        self.leaf = Mesh(f'mau · {kind} · {lod or "chung"} · lá', group)

    def done(self, centre=None):
        for part, mesh in (('than', self.wood), ('la', self.leaf)):
            if mesh.faces:
                ob = mesh.finish(proto=self.kind, part=part, **({'lod': self.lod} if self.lod else {}))
                if part == 'la' and centre:
                    round_normals(ob, centre)


def card(mesh, centre, width, height, yaw, lean, mat, pick, cols=1):
    """Một mảng lá: tấm chữ nhật dùng ảnh cụm lá, nghiêng ngẫu nhiên."""
    c = Vector(centre)
    u = Vector((math.cos(yaw), math.sin(yaw), 0)) * width / 2
    v = Vector((-math.sin(yaw) * math.sin(lean), math.cos(yaw) * math.sin(lean), math.cos(lean))) * height / 2
    uv = ((0, 0), (1, 0), (1, 1), (0, 1))
    k = pick.randrange(4)
    uv = uv[k:] + uv[:k]
    mesh.add([c - u - v, c + u - v, c + u + v, c - u + v], [(0, 1, 2, 3)], mat, uv=[uv])


def crown(mesh, blobs, cards, size, mat, pick):
    total = sum(b[3] * b[4] for b in blobs)
    for x, y, z, r, t in blobs:
        for _ in range(max(2, round(cards * r * t / total))):
            a, s = pick.uniform(0, math.tau), pick.uniform(-1, 1)
            rad = pick.uniform(.45, 1) ** .5
            q = math.sqrt(1 - s * s)
            w = size * pick.uniform(.75, 1.25)
            card(mesh, (x + r * rad * q * math.cos(a), y + r * rad * q * math.sin(a), z + t * rad * s), w, w * .9, a + math.pi / 2 + pick.uniform(-.7, .7),
                 pick.uniform(-.9, .9), mat, pick)


def prototypes():
    group = start('Vật mẫu')
    kit = Kit()
    leaf = foliage_material()
    leaf['windLeaf'] = True
    bark = tiled('Vỏ cây khuôn viên', (.30, .262, .215), 'bark', 1.5)
    pale = tiled('Vỏ cây sứ xám bạc', (.44, .42, .385), 'bark', 1.3)
    mottled = front.dipterocarp('Vỏ dầu loang trắng xám')
    rough = tiled('Vỏ phượng nâu sẫm', (.225, .185, .155), 'bark', 1.2)

    def tree(kind, wood, height, radius, blobs, near, far, size, branches=6, lean=.3, seed=1):
        for lod, cards, sides in (('near', near, 8), ('far', far, 5)):
            pick = random.Random(seed)
            p = Prototype(group, kind, lod)
            bend = (pick.uniform(-lean, lean), pick.uniform(-lean, lean))
            stem = [(bend[0] * t * t, bend[1] * t * t, height * t) for t in ((0, .04, .3, .6, .85, 1) if lod == 'near' else (0, .5, 1))]
            taper = [1.5, 1.05, .9, .7, .45, .16] if lod == 'near' else [1.2, .8, .2]
            p.wood.tube(stem, [radius * t for t in taper], wood, sides, irregular=.09)
            if lod == 'near':
                for i in range(branches):
                    x, y, z, r, t = blobs[i % len(blobs)]
                    a = i * 2.39996
                    begin = height * pick.uniform(.45, .8)
                    tip = (x + r * .6 * math.cos(a), y + r * .6 * math.sin(a), z + t * pick.uniform(-.2, .4))
                    root = (bend[0] * .4, bend[1] * .4, min(begin, tip[2] - .2))
                    mid = tuple((q + w) / 2 for q, w in zip(root, tip))
                    p.wood.tube([root, (mid[0], mid[1], mid[2] - .15), tip], [radius * .42, radius * .26, .02], wood, 5)
            crown(p.leaf, blobs, cards, size if lod == 'near' else size * 1.75, leaf, pick)
            centre = (sum(b[0] for b in blobs) / len(blobs), sum(b[1] for b in blobs) / len(blobs), min(b[2] - b[4] * .5 for b in blobs))
            p.done(centre)

    tree('dau', mottled, 16, .24, [(0, 0, 13.6, 2.7, 2.6), (1.0, .5, 11.4, 2.1, 1.7), (-.9, -.6, 15.4, 1.8, 1.7), (-.8, 1.0, 12.2, 1.7, 1.3)], 120, 26, 1.75, 7, .5, 11)
    tree('bang', bark, 8.2, .34, [(0, 0, 7.6, 3.2, 1.7), (2.6, .6, 6.7, 2.2, 1.2), (-2.3, 1.4, 6.9, 2.3, 1.3), (-.6, -2.6, 6.6, 2.3, 1.2), (1.2, 2.4, 7.2, 1.9, 1.1)], 150, 30, 1.65, 9, .3, 23)
    tree('hoangnam', bark, 8.4, .13, [(0, 0, 1.9 + i * .82, 1.12 - i * .115, .62) for i in range(9)], 96, 22, .95, 0, .05, 5)
    tree('thong', bark, 11.5, .20, [(0, 0, 2.4 + i * 1.15, 2.35 - i * .25, .42) for i in range(9)], 130, 28, 1.05, 9, .12, 31)
    tree('su', pale, 2.9, .15, [(0, 0, 3.7, 1.25, .5), (1.2, .4, 3.3, .8, .4), (-1.0, .7, 3.4, .85, .42), (.1, -1.2, 3.35, .85, .4)], 46, 14, .78, 10, .25, 41)
    # Phượng tán dù dọc đại lộ: thân chia ba từ thấp, cành sẫm vươn ngang, tán phẳng rộng 13 m.
    for lod, count, sides in (('near', 240, 9), ('far', 50, 5)):
        pick = random.Random(71)
        p = Prototype(group, 'phuong', lod)
        p.wood.tube([(0, 0, 0), (.05, .02, .35), (.12, .05, 1.6), (.10, .02, 2.7)], [.62, .44, .36, .34], rough, sides, irregular=.14)
        blobs = [(0, 0, 9.3, 3.2, 1.1)]
        for k in range(8):
            a, r, z = k * math.tau / 8 + pick.uniform(-.2, .2), pick.uniform(3.7, 5.3), pick.uniform(7.3, 8.6)
            blobs.append((r * math.cos(a), r * math.sin(a), z, pick.uniform(2.1, 2.9), pick.uniform(.75, 1.1)))
            fork = (.9 * math.cos(a - a % 2.09), .9 * math.sin(a - a % 2.09), 4.3)
            p.wood.tube([(.1, .02, 2.5), fork, (r * .55 * math.cos(a), r * .55 * math.sin(a), 6.3), (r * math.cos(a), r * math.sin(a), z)], [.27, .20, .11, .03], rough, 6 if lod == 'near' else 4)
            if lod == 'near':
                b = a + pick.uniform(.3, .6)
                p.wood.tube([(r * .55 * math.cos(a), r * .55 * math.sin(a), 6.3), (r * .85 * math.cos(b), r * .85 * math.sin(b), z + .3)], [.09, .02], rough, 5)
        crown(p.leaf, blobs, count, 1.55 if lod == 'near' else 3.0, leaf, pick)
        p.done((0, 0, 5.2))
    # Đa cổ thụ ở vườn hoa: thân nhiều múi, tán rất rộng, rễ phụ buông từ cành.
    for lod, count, sides in (('near', 250, 9), ('far', 56, 6)):
        pick = random.Random(53)
        p = Prototype(group, 'da', lod)
        for k in range(7 if lod == 'near' else 3):
            a = k * 2.39996
            r = .42 if k else 0
            p.wood.tube([(r * 1.7 * math.cos(a), r * 1.7 * math.sin(a), 0), (r * math.cos(a), r * math.sin(a), 1.4), (r * 1.4 * math.cos(a + .6), r * 1.4 * math.sin(a + .6), 4.2)], [.50, .36, .26], bark, sides, irregular=.18)
        blobs = [(0, 0, 9.6, 4.2, 2.4)]
        for k in range(9):
            a, r, z = k * math.tau / 9, pick.uniform(4.6, 6.2), pick.uniform(6.4, 8.4)
            blobs.append((r * math.cos(a), r * math.sin(a), z, pick.uniform(2.6, 3.4), pick.uniform(1.5, 2.0)))
            if lod == 'near':
                p.wood.tube([(.3 * math.cos(a), .3 * math.sin(a), 3.6), (r * .5 * math.cos(a), r * .5 * math.sin(a), 5.6), (r * math.cos(a), r * math.sin(a), z)], [.28, .18, .04], bark, 6)
        if lod == 'near':
            for k in range(46):
                a, r = pick.uniform(0, math.tau), pick.uniform(.8, 5.4)
                top = 5.0 + r * .22
                low = pick.uniform(0, 3.6) if k % 3 else 0
                x, y = r * math.cos(a), r * math.sin(a)
                p.wood.tube([(x, y, top), (x + pick.uniform(-.1, .1), y + pick.uniform(-.1, .1), (top + low) / 2), (x + pick.uniform(-.15, .15), y + pick.uniform(-.15, .15), low)], [.022, .018, .010] if k % 6 else [.07, .06, .08], bark, 4)
        crown(p.leaf, blobs, count, 1.75 if lod == 'near' else 3.2, leaf, pick)
        p.done((0, 0, 5.5))
    # Liễu rủ: chùm lá dài buông xuống.
    for lod, count, sides in (('near', 120, 8), ('far', 28, 5)):
        pick = random.Random(7)
        p = Prototype(group, 'lieu', lod)
        p.wood.tube([(0, 0, 0), (.25, .1, 1.7), (.1, .3, 3.6), (.3, .2, 5.4)], [.30, .22, .17, .05], bark, sides, irregular=.12)
        for i in range(8 if lod == 'near' else 0):
            a = i * math.tau / 8
            p.wood.tube([(.1, .2, 3.2 + i * .14), (1.2 * math.cos(a), 1.2 * math.sin(a), 5.3), (2.3 * math.cos(a), 2.3 * math.sin(a), 5.0)], [.10, .05, .015], bark, 5)
        for _ in range(count):
            a, r = pick.uniform(0, math.tau), pick.uniform(.4, 1) ** .5 * 2.7
            top = 6.1 - r * r * .16
            long = pick.uniform(1.6, 3.1)
            w = pick.uniform(.45, .8) * (1 if lod == 'near' else 1.9)
            card(p.leaf, (r * math.cos(a), r * math.sin(a), top - long / 2), w, long, a + math.pi / 2 + pick.uniform(-.5, .5), pick.uniform(-.12, .12), leaf, pick)
        p.done((0, 0, 3.0))
    # Bụi tròn, hàng rào cây, chậu hoa.
    for lod, count, w in (('near', 46, .62), ('far', 12, 1.15)):
        pick = random.Random(3)
        p = Prototype(group, 'bui', lod)
        crown(p.leaf, [(0, 0, .55, .56, .5)], count, w, leaf, pick)
        p.done((0, 0, .1))
        p = Prototype(group, 'hang', lod)
        p.wood.box((0, 0, .33), (2.0, .52, .62), surface('Lõi hàng rào cây', (.028, .058, .018), .95))
        for i in range(34 if lod == 'near' else 8):
            x = pick.uniform(-.95, .95)
            s = pick.random()
            y, z, lean = (pick.uniform(-.28, .28), pick.uniform(.62, .74), pick.uniform(1.0, 1.5)) if s < .4 else ((.3 if s < .7 else -.3), pick.uniform(.15, .62), pick.uniform(-.2, .2))
            card(p.leaf, (x, y, z), w * .85, w * .62, pick.uniform(-.25, .25), lean, leaf, pick)
        p.done((0, 0, -.6))
    pot = surface('Chậu nhựa trắng', (.66, .66, .62), .5)
    for kind, tint in (('chau', (.60, .022, .018)), ('chau2', (.56, .035, .30))):
        petals = surface('Hoa ' + kind, tint, .7, double=True)
        pick = random.Random(9)
        p = Prototype(group, kind, '')
        p.wood.tube([(0, 0, 0), (0, 0, .04), (0, 0, .34)], [.15, .17, .24], pot, 12)
        crown(p.leaf, [(0, 0, .52, .27, .18)], 11, .42, leaf, pick)
        for i in range(26):
            a, r = pick.uniform(0, math.tau), pick.uniform(.05, .34)
            x, y, z = r * math.cos(a), r * math.sin(a), .72 - r * .5 + pick.uniform(-.04, .05)
            s = pick.uniform(.035, .06)
            p.wood.add([(x - s, y, z), (x, y - s, z + .015), (x + s, y, z), (x, y + s, z + .015)], [(0, 1, 2, 3)], petals)
        p.done((0, 0, .3))
    # Hoa giấy trong chậu đất, chuối cảnh, bonsai, cau vua và bụi cắt tròn quanh Khu A.
    clay = tiled('Chậu đất nung', (.55, .30, .20), 'granite', 1.0)
    bract = surface('Hoa giấy hồng đậm', (.62, .030, .16), .7, double=True)
    pick = random.Random(17)
    p = Prototype(group, 'chau-giay', '')
    p.wood.tube([(0, 0, 0), (0, 0, .06), (0, 0, .34), (0, 0, .40)], [.17, .19, .30, .29], clay, 14)
    for k in range(6):
        a = k * math.tau / 6
        p.wood.tube([(0, 0, .3), (.2 * math.cos(a), .2 * math.sin(a), .8), (.55 * math.cos(a), .55 * math.sin(a), 1.0 + .1 * (k % 2))], [.03, .02, .006], bark, 5)
    crown(p.leaf, [(0, 0, .95, .60, .32)], 20, .46, leaf, pick)
    for k in range(70):
        a, r = pick.uniform(0, math.tau), pick.uniform(.1, 1) ** .5 * .68
        x, y, z, s = r * math.cos(a), r * math.sin(a), 1.22 - r * .42 + pick.uniform(-.12, .10), pick.uniform(.05, .09)
        p.wood.add([(x - s, y, z), (x, y - s, z + .02), (x + s, y, z), (x, y + s, z + .03)], [(0, 1, 2, 3)], bract)
    p.done((0, 0, .5))
    blade = surface('Lá chuối cảnh', (.085, .205, .045), .6, double=True)
    p = Prototype(group, 'chuoi-canh', '')
    pick = random.Random(29)
    for k in range(13):
        a, lean, long = k * 2.39996, pick.uniform(.25, .8), pick.uniform(.75, 1.25)
        base = (pick.uniform(-.2, .2), pick.uniform(-.2, .2), 0)
        tip = Vector((math.cos(a) * lean, math.sin(a) * lean, 1)).normalized()
        mid = Vector(base) + tip * long * .5
        p.wood.tube([base, tuple(mid)], [.02, .012], blade, 4)
        p.wood.leaf(mid, tip + Vector((math.cos(a) * .4, math.sin(a) * .4, 0)), long * .75, .26, blade, droop=.35)
    p.done()
    p = Prototype(group, 'bonsai', '')
    pick = random.Random(13)
    p.wood.tube([(0, 0, 0), (0, 0, .12), (0, 0, .48), (0, 0, .56)], [.34, .40, .66, .64], clay, 18)
    p.wood.tube([(0, 0, .5), (.16, .05, .95), (-.12, .02, 1.35), (.10, .06, 1.8)], [.14, .11, .08, .03], bark, 8, irregular=.2)
    pads = [(.55, .1, 1.18, .42, .14), (-.52, -.1, 1.42, .40, .13), (.36, -.3, 1.62, .34, .12), (-.1, .3, 1.30, .36, .12), (.08, .04, 1.95, .42, .18)]
    for x, y, z, r, t in pads:
        p.wood.tube([(0, 0, z - .22), (x, y, z - .05)], [.05, .02], bark, 5)
    crown(p.leaf, pads, 46, .34, leaf, pick)
    p.done((0, 0, 1.0))
    for lod, fronds, cuts in (('near', 13, 16), ('far', 9, 5)):
        p = Prototype(group, 'cau', lod)
        pick = random.Random(37)
        p.wood.tube([(0, 0, 0), (0, 0, .4), (0, 0, 2.6), (0, 0, 5.4), (0, 0, 5.5), (0, 0, 6.6)], [.24, .17, .19, .14, .10, .07] if lod == 'near' else [.2, .17, .19, .14, .1, .07], pale, 10 if lod == 'near' else 6)
        p.wood.tube([(0, 0, 5.4), (0, 0, 6.5)], [.115, .07], blade, 8)
        for k in range(fronds):
            a, up, long = k * 2.39996, pick.uniform(.15, .95), pick.uniform(2.1, 2.7)
            path = [Vector((math.cos(a) * long * t * (1 - .15 * t), math.sin(a) * long * t * (1 - .15 * t), 6.45 + up * long * t * .75 - t * t * long * .62)) for t in (0, .25, .5, .75, 1)]
            if lod == 'near':
                p.wood.tube(path, [.03, .025, .02, .012, .004], blade, 4)
            across = Vector((-math.sin(a), math.cos(a), 0))
            for q in range(cuts):
                t = .12 + .86 * q / cuts
                j = min(3, int(t * 4))
                spot = path[j].lerp(path[j + 1], t * 4 - j)
                ahead = (path[j + 1] - path[j]).normalized()
                reach = .62 * math.sin(math.pi * min(1, t * .8 + .18)) * (1 if lod == 'near' else 1.1)
                for s in (-1, 1):
                    p.wood.leaf(spot, across * s + ahead * .7 + Vector((0, 0, -.25)), reach, .075 if lod == 'near' else .30, blade, droop=.35)
        p.done()
    for lod, count, w in (('near', 90, .42), ('far', 22, .95)):  # bụi cắt tròn dọc đường
        pick = random.Random(41)
        p = Prototype(group, 'bui-tron', lod)
        for k in range(count):
            z = 1 - 2 * (k + .5) / count
            a, q = k * 2.39996, math.sqrt(max(0, 1 - z * z))
            card(p.leaf, (.50 * q * math.cos(a), .50 * q * math.sin(a), .58 + .50 * z), w, w, a + math.pi / 2, -math.asin(z) * .9, leaf, pick)
        p.wood.globe((0, 0, .56), (.46, .46, .46), [surface('Lõi bụi tròn', (.03, .062, .02), .95)], pick, sides=9 if lod == 'near' else 6, rings=6 if lod == 'near' else 4)
        p.done((0, 0, .5))
    p = Prototype(group, 'tru-nuoc', '')  # trụ cứu hỏa đỏ nắp vàng
    red_paint, cap = surface('Trụ cứu hỏa đỏ', (.52, .02, .012), .5), surface('Nắp trụ vàng', (.78, .46, .02), .5)
    p.wood.tube([(0, 0, 0), (0, 0, .06), (0, 0, .07), (0, 0, .62)], [.17, .17, .11, .11], red_paint, 12)
    p.wood.tube([(0, 0, .62), (0, 0, .70), (0, 0, .82)], [.15, .14, .03], cap, 12)
    for a in (0, math.pi / 2, math.pi):
        p.wood.tube([(0, 0, .45), (.20 * math.cos(a), .20 * math.sin(a), .45)], [.06, .07], cap, 9)
    p.done()
    # Đèn đường tay đơn và đèn vườn năm bóng.
    p = Prototype(group, 'den', '')
    p.wood.tube([(0, 0, 0), (0, 0, .5), (0, 0, .52), (0, 0, 6.6)], [.13, .13, .075, .055], kit.steel, 10)
    p.wood.tube([(0, 0, 6.4), (.5, 0, 6.85), (1.35, 0, 6.95)], .038, kit.steel, 6)
    p.wood.box((1.65, 0, 6.93), (.72, .27, .10), kit.steel)
    p.leaf.box((1.67, 0, 6.87), (.58, .20, .035), kit.warm)
    p.done()
    p = Prototype(group, 'den5', '')
    bulb = emissive('Bóng tulip vườn', (1.0, .88, .68), 3.4)
    p.wood.tube([(0, 0, 0), (0, 0, .22), (0, 0, .25), (0, 0, 2.95)], [.12, .10, .05, .04], kit.frame, 9)
    for i in range(5):
        a = i * math.tau / 5
        r = 0 if i == 4 else .42
        a = i * math.tau / 4
        x, y, h = r * math.cos(a), r * math.sin(a), 3.0 if r else 3.35
        if r:
            p.wood.tube([(0, 0, 2.7), (x * .6, y * .6, 2.72), (x, y, h)], .02, kit.frame, 5)
        p.leaf.tube([(x, y, h), (x, y, h + .12), (x, y, h + .34), (x, y, h + .44)], [.05, .12, .10, .02], bulb, 9)
    p.done()
    # Ghế đá mài lưng cong.
    p = Prototype(group, 'ghe', '')
    seat = tiled('Đá mài ghế sân trường', (.62, .60, .55), 'granite', 1.0)
    p.wood.box((0, 0, .43), (1.45, .40, .07), seat)
    p.wood.box((0, .21, .72), (1.45, .07, .42), seat)
    for x in (-.5, .5):
        p.wood.box((x, .02, .2), (.12, .36, .40), seat)
    p.done()
    # Ghế gỗ bạc màu dọc đại lộ, ghế đá trắng Công viên Trung tâm, bụi hoa hồng góc đường.
    plank = [tiled(f'Gỗ ghế bạc màu {k}', c, 'bark', 1.1) for k, c in enumerate(((.42, .37, .31), (.36, .315, .265)))]
    p = Prototype(group, 'ghe-vuon', '')
    for k in range(3):
        p.wood.box((0, -.17 + k * .15, .44), (1.75, .135, .045), plank[k % 2])
    for k in range(2):
        p.wood.box((0, .26 + k * .035, .66 + k * .17), (1.75, .04, .145), plank[(k + 1) % 2])
    for x in (-.66, .66):
        p.wood.box((x, .0, .21), (.10, .42, .42), plank[1])
        p.wood.box((x, .30, .62), (.08, .06, .50), plank[1])
    p.done()
    granite = tiled('Đá trắng ghế công viên', (.76, .745, .70), 'granite', 1.0, .5)
    p = Prototype(group, 'ghe-trang', '')
    p.wood.box((0, 0, .43), (1.5, .44, .08), granite)
    p.wood.box((0, .24, .74), (1.5, .08, .44), granite)
    for x in (-.55, .55):
        p.wood.box((x, .02, .2), (.12, .38, .40), granite)
        p.wood.box((x, -.12, .36), (.10, .20, .10), granite)
    p.done()
    rose = surface('Hoa hồng li ti', (.66, .12, .20), .7, double=True)
    for lod, count, w, blooms in (('near', 60, .42, 90), ('far', 14, .9, 22)):
        pick = random.Random(67)
        p = Prototype(group, 'hoa-hong', lod)
        crown(p.leaf, [(0, 0, .34, .72, .34)], count, w, leaf, pick)
        for i in range(blooms):
            a, r = pick.uniform(0, math.tau), pick.uniform(.05, 1) ** .5 * .74
            x, y, z, q = r * math.cos(a), r * math.sin(a), .74 - r * r * .42 + pick.uniform(-.08, .06), pick.uniform(.03, .05) * (1 if lod == 'near' else 1.8)
            p.wood.add([(x - q, y, z), (x, y - q, z + .02), (x + q, y, z), (x, y + q, z + .02)], [(0, 1, 2, 3)], rose)
        p.done((0, 0, .1))
    # Ô tô và xe máy.
    vehicles.build(lambda kind, lod: Prototype(group, kind, lod), SimpleNamespace(
        trim=surface('Nhựa đen và lốp xe', (.016, .017, .018), .78), metal=surface('Mâm bạc', (.52, .54, .55), .3, metal=.6),
        glass=surface('Kính ô tô', (.012, .016, .020), .07, metal=.25), clear=surface('Đèn pha xe tắt', (.62, .65, .66), .15, metal=.3),
        beam=emissive('Dải đèn chữ V', (.82, .90, 1.0), .55), red=emissive('Đèn hậu xe', (.62, .012, .008), .22), plate=surface('Biển số xe', (.74, .74, .70), .5),
        steel=surface('Đĩa phanh và chóa đèn', (.20, .21, .22), .35, metal=.6), amber=surface('Xi nhan gương xe', (.60, .25, .02), .4)))
    return group


def interiors():
    group, decor = rooms.build(start('Nội thất'), Kit())
    return group


def khu_a():
    return zone_a.build(start('Khu A'), Kit())


def khu_bc():
    return zone_b.build(start('Khu B và C'), Kit())


def co_khi():
    return mechanical.build(start('Khoa Cơ khí'), Kit())


def vien_ngon_ngu():
    return language.build(start('Viện Phát triển Ngôn ngữ'), Kit())


def cellar():
    return beehive.build(start('Beehive'), rooms.Decor(Kit()))


def shops():
    return store.build(start('Tòa siêu thị sinh viên'), rooms.Decor(Kit()))


def mat_tien():
    helpers = SimpleNamespace(zebra=zebra, wall_line=wall_line, scatter=scatter, street_lamp=street_lamp, garden_lamp=garden_lamp, shutter=shutter, window=window)
    return front.build(start('Mặt trước và dãy A1–A5'), Kit(), helpers)


# ---------- Gộp, xuất ----------

def flatten(group):
    """Thay vật liệu một màu bằng màu đỉnh và gộp lưới cùng loại theo ô, như các khu cũ."""
    import campus_parts as parts
    batches = {}
    graph = bpy.context.evaluated_depsgraph_get()
    for ob in list(group.objects):
        if ob.type != 'MESH':
            continue
        p, normal, uv, slot, materials = parts.soup(ob, graph)
        far, room = bool(ob.get('far')), ob.get('room', '')
        for index, mat in enumerate(materials):
            mask = slot == index
            if not mask.any():
                continue
            target, color = parts.describe(mat, {})
            q = p[mask]
            size = 110 if far else parts.CELL
            cells = np.floor(q.mean(1)[:, :2] / size).astype(int)
            if ob.name.startswith('Nền') or ob.name.startswith('Cỏ trong'):
                cells[:] = 0
            if room:  # mỗi cụm phòng một lô để tắt vẽ khi ở xa
                cells[:] = 0
            for cell in np.unique(cells, axis=0):
                m = (cells == cell).all(1)
                batches.setdefault((target.name, bool(ob.get('noShadow')), far, room, *map(int, cell)), []).append(
                    (q[m], normal[mask][m], uv[mask][m], None if color is None else np.tile(color, (m.sum(), 1))))
    for ob in list(group.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    objects, triangles = [], 0
    for index, ((name, shadowless, far, room, _, _), items) in enumerate(sorted(batches.items())):
        tags = {'zone': 'moi', **({'noShadow': True} if shadowless else {}), **({'far': True} if far else {}), **({'indoor': True, 'room': room} if room else {})}
        p = np.concatenate([i[0] for i in items])
        triangles += len(p)
        objects.append(parts.write_mesh(f'{index:03} · {name}'[:60], group, p, np.concatenate([i[1] for i in items]), np.concatenate([i[2] for i in items]),
                                        None if items[0][3] is None else np.concatenate([i[3] for i in items]), bpy.data.materials[name], **tags))
    return objects, triangles


def save(name, objects, triangles):
    export(OUT / f'{name}.glb', objects)
    data = {'offset': [0, 0], 'colliders': colliders, 'floors': floors, 'lamps': lamps, 'views': views, 'sounds': sounds, 'landmarks': [], 'props': props, 'paved': paved, 'rooms': shells, 'classes': classes, 'passes': passes, 'sealed': sealed, 'lifts': lifts, 'pits': pits, 'seats': seats}
    floors.sort(key=lambda f: (f[1] - f[0]) * (f[3] - f[2]))
    (OUT / f'{name}.json').write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':'), default=float), encoding='utf8')
    print(f'[khuôn viên] {name}: {len(objects)} lưới, {triangles:,} tam giác, {(OUT / (name + ".glb")).stat().st_size / 1e6:.1f} MB, '
          f'{len(colliders)} vật cản, {len(lamps)} đèn, {sum(map(len, props.values()))} vật đặt lặp')


def tidy(mesh):
    """Hàn các đỉnh mà glTF tách rời: file nhỏ hơn nhiều và dễ chỉnh tay trong Blender."""
    if 'custom_normal' in mesh.attributes:
        mesh.attributes.remove(mesh.attributes['custom_normal'])
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0002)
    for face in bm.faces:
        face.smooth = True
    bm.to_mesh(mesh)
    bm.free()
    mesh.set_sharp_from_angle(angle=math.radians(32))


def assemble():
    """Một file .blend để xem và chỉnh toàn trường, mỗi khu một Collection."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    layers = {}
    protos = {}
    for name in ('nen', 'khu-f', 'trung-tam', 'mat-tien', 'khu-a', 'khu-b', 'khu-e', 'noi-that', 'ham', 'quan', 'khu-bc', 'co-khi', 'vien-ngon-ngu', 'mau'):
        group = collection({'nen': '01 · Nền, đường và cảnh quan', 'khu-f': '02 · Khu F, xưởng, ký túc xá', 'trung-tam': '03 · Tòa nhà Trung tâm', 'mat-tien': '03 · Mặt trước, dãy A1–A5', 'khu-a': '04 · Khu A',
                            'khu-b': '05 · Vườn miếu và Thư viện', 'khu-bc': '05 · Khu B và C', 'co-khi': '06 · Khoa Cơ khí', 'vien-ngon-ngu': '06 · Viện Phát triển Ngôn ngữ (E5)', 'khu-e': '06 · Khu E', 'noi-that': '10 · Nội thất lớp học và xưởng', 'ham': '11 · Tầng hầm Beehive', 'quan': '12 · Tòa siêu thị, Synary, Thành Đạt', 'mau': '08 · Vật mẫu'}[name])
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(OUT / f'{name}.glb'))
        for ob in set(bpy.data.objects) - before:
            for owner in list(ob.users_collection):
                owner.objects.unlink(ob)
            group.objects.link(ob)
            if name == 'mau' and ob.type == 'MESH' and ob.get('lod') != 'far':
                protos.setdefault(ob['proto'], []).append(ob)
        layers[name] = group
    for mesh in bpy.data.meshes:
        tidy(mesh)
    placed = collection('07 · Cây, đèn, xe đặt lặp')
    for part in ('nen', 'khu-f', 'trung-tam', 'mat-tien', 'khu-a', 'khu-b', 'khu-e', 'noi-that', 'ham', 'quan', 'khu-bc', 'co-khi', 'vien-ngon-ngu'):
        for kind, spots in json.loads((OUT / f'{part}.json').read_text(encoding='utf8')).get('props', {}).items():
            for x, z, yaw, scale, *rise in spots:
                for source in protos.get(kind, []):
                    copy = bpy.data.objects.new(kind, source.data)
                    placed.objects.link(copy)
                    copy.location = (x, -z, rise[0] if rise else 0)
                    copy.rotation_euler = (0, 0, yaw)
                    copy.scale = (scale,) * 3
    layers['mau'].hide_viewport = layers['mau'].hide_render = True
    moon = bpy.data.lights.new('Ánh trăng', 'SUN')
    moon.energy, moon.color, moon.angle = .35, (.62, .74, 1.0), math.radians(1.2)
    sun = bpy.data.objects.new('Ánh trăng', moon)
    scene.collection.objects.link(sun)
    sun.rotation_euler = Vector((.45, .55, -.75)).to_track_quat('-Z', 'Y').to_euler()
    lights = collection('09 · Đèn')
    for part in ('nen', 'khu-f', 'trung-tam', 'mat-tien', 'khu-a', 'khu-b', 'khu-e', 'noi-that'):
        for x, h, z, power, reach, tint, *_ in json.loads((OUT / f'{part}.json').read_text(encoding='utf8'))['lamps']:
            data = bpy.data.lights.new('Đèn', 'POINT')
            data.energy = power * 9
            data.color = tuple((int(tint[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))
            data.shadow_soft_size = .2
            ob = bpy.data.objects.new('Đèn', data)
            lights.objects.link(ob)
            ob.location = (x, -z, h)
    world = bpy.data.worlds.new('Trời đêm')
    scene.world = world
    world.use_nodes = True
    sky = world.node_tree.nodes.get('Background')
    sky.inputs['Color'].default_value, sky.inputs['Strength'].default_value = (.012, .020, .042, 1), 1.0
    for name, eye, target, lens in [('Toàn trường', (20, -330, 260), (-20, 120, 0), 30), ('Trục Trung tâm', (0, -10, 1.7), (0, 48, 20), 18), ('Giao lộ F1', (59, 86, 1.7), (95, 160, 10), 22)]:
        data = bpy.data.cameras.new(name)
        data.lens, data.clip_end = lens, 1500
        ob = bpy.data.objects.new(name, data)
        scene.collection.objects.link(ob)
        ob.location = eye
        ob.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        scene.camera = scene.camera or ob
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = 1.2
    bpy.context.preferences.filepaths.save_version = 0
    target = ROOT / 'khuon-vien.blend'
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    print(f'[khuôn viên] {target.name}: {len(bpy.data.objects)} vật thể, {target.stat().st_size / 1e6:.1f} MB')


if __name__ == '__main__':
    for task in sys.argv[sys.argv.index('--') + 1:]:
        if task == 'ghep':
            assemble()
        elif task == 'mau':
            made = prototypes()
            furniture.build(made)
            lounge.build(made)
            labs.build(made)
            machines.build(made)
            items = [ob for ob in made.objects if ob.type == 'MESH']
            clash = {ob['proto'] for ob in items if ob.get('indoor')} & {ob['proto'] for ob in items if not ob.get('indoor')}
            assert not clash, f'Trùng tên vật mẫu trong nhà và ngoài trời: {clash}'
            save('mau', items, sum(len(ob.data.polygons) for ob in items))
        else:
            made = {'nen': ground, 'mat-tien': mat_tien, 'khu-a': khu_a, 'khu-f': zone_f, 'noi-that': interiors, 'ham': cellar, 'quan': shops, 'khu-bc': khu_bc, 'co-khi': co_khi, 'vien-ngon-ngu': vien_ngon_ngu}[task]()
            save(task, *flatten(made))
