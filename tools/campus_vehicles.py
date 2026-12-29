"""Ô tô và xe máy đỗ trong trường: thân cong liền khối, hốc bánh, kính, đèn, mâm. Đầu xe quay về +x.

Ô tô theo dáng dàn xe VinFast: VF 3, VF 5, VF 8 và Lux A2.0, nhận ra nhờ dải đèn chữ V ở đầu và đuôi. Kích thước lấy gần
đúng, không gắn logo hay tên hãng.
"""
import math
import random

import bpy
from mathutils import Vector

from campus_kit import system_font
from campus_mesh import surface


def lerp(table, x):
    """Nội suy theo bảng [(x, giá trị), …]."""
    if x <= table[0][0]:
        return table[0][1]
    for (xa, a), (xb, b) in zip(table, table[1:]):
        if x <= xb:
            return a + (b - a) * (x - xa) / (xb - xa)
    return table[-1][1]


def skin(mesh, rows, pick, toward):
    """Lưới điểm rows[i][j]. pick(i, j, tâm) trả vật liệu hoặc None, toward(tâm) là phía mặt phải quay ra."""
    groups = {}
    for i in range(len(rows) - 1):
        for j in range(len(rows[0]) - 1):
            quad = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            p = [Vector(rows[a][b]) for a, b in quad]
            normal = (p[2] - p[0]).cross(p[3] - p[1])
            if normal.length < 1e-7:
                continue
            centre = sum(p, Vector()) / 4
            mat = pick(i, j, centre)
            if mat is not None:
                groups.setdefault(mat.name, (mat, []))[1].append(quad if normal.dot(toward(centre)) > 0 else quad[::-1])
    for mat, quads in groups.values():
        index, verts = {}, []
        for quad in quads:
            for key in quad:
                if key not in index:
                    index[key] = len(verts)
                    verts.append(tuple(rows[key[0]][key[1]]))
        mesh.add(verts, [tuple(index[key] for key in quad) for quad in quads], mat, smooth=True)


def turn(mesh, x, y, z, profile, mat, sides, out):
    """Khối tròn xoay quanh trục ngang y; out = ±1 là phía ngoài của xe."""
    rows = [[(x + r * math.cos(a), y + out * d, z + r * math.sin(a)) for r, d in profile] for a in (k * math.tau / sides for k in range(sides + 1))]
    middle = sum(d for _, d in profile) / len(profile)
    hub = sum(r for r, _ in profile) / len(profile)
    def toward(c):
        ray = Vector((c.x - x, 0, c.z - z))
        return ray.normalized() * (ray.length - hub + .001) + Vector((0, (c.y - y) - out * middle, 0))
    skin(mesh, rows, lambda *_: mat, toward)


def wheel(mesh, m, x, y, out, radius, width, fine):
    sides = 22 if fine else 10
    rim = radius * .66
    turn(mesh, x, y, radius, [(rim, -.01), (radius - .035, 0), (radius, -.03), (radius, .03 - width), (radius - .03, -width), (rim, -width)], m.trim, sides, out)
    disc = lambda r, d, mat: skin(mesh, [[(x, y + out * d, radius)] + [(x + r * math.cos(a), y + out * d, radius + r * math.sin(a))] for a in (k * math.tau / sides for k in range(sides + 1))],
                                  lambda *_: mat, lambda c: Vector((0, out, 0)))
    disc(rim, -.07 if fine else -.015, m.trim if fine else m.metal)
    if not fine:
        return
    turn(mesh, x, y, radius, [(rim, -.012), (rim - .022, -.012), (rim - .03, -.06)], m.metal, sides, out)
    for k in range(5):
        for spread in (-.17, .17):
            a = k * math.tau / 5 + .3
            root, tip = Vector((math.cos(a), 0, math.sin(a))), Vector((math.cos(a + spread), 0, math.sin(a + spread)))
            side = Vector((-math.sin(a), 0, math.cos(a))) * .016
            c = Vector((x, y, radius))
            p, q = c + root * .03 + Vector((0, out * -.03, 0)), c + tip * (rim - .015) + Vector((0, out * -.022, 0))
            quad = [p - side, q - side, q + side, p + side]
            normal = (quad[1] - quad[0]).cross(quad[2] - quad[0])
            mesh.add(quad if normal.y * out > 0 else quad[::-1], [(0, 1, 2, 3)], m.metal)
    disc(.052, -.018, m.metal)
    turn(mesh, x, y, radius, [(.06, -.062), (rim * .74, -.062), (rim * .74, -.068)], m.steel, sides, out)
    for k in range(5):
        a = k * math.tau / 5 + .92
        mesh.box((x + .034 * math.cos(a), y - out * .016, radius + .034 * math.sin(a)), (.010, .006, .010), m.trim)
    mesh.box((x - rim * .62, y - out * .055, radius + .02), (.045, .028, .10), m.red)


# Dáng xe: nửa dài, nửa rộng, bánh, cao độ thân theo x, chân kính (sau, trước), nóc (sau, trước, cao), ô kính hông,
# ốp nhựa đen chân thân, kiểu đầu xe, độ ngả đầu xe.
SHAPES = {
    'lux': dict(half=2.3, wide=.90, axle=(-1.42, 1.48), radius=.34, deck=[(-2.3, 1.0), (-1.7, 1.02), (1.0, .96), (1.8, .85), (2.3, .72)],
                base=(-1.80, 1.12), roof=(-1.02, .26), high=1.47, wins=((.10, .47), (.52, .93)), clad=False, nose='grille', rake=1),
    'vf8': dict(half=2.3, wide=.93, axle=(-1.42, 1.46), radius=.375, deck=[(-2.3, 1.13), (-1.9, 1.11), (1.0, 1.04), (1.8, .97), (2.3, .82)],
                base=(-2.18, 1.12), roof=(-1.50, .22), high=1.67, wins=((.08, .24), (.28, .57), (.61, .93)), clad=True, nose='ev', rake=1),
    'vf5': dict(half=1.98, wide=.86, axle=(-1.22, 1.28), radius=.335, deck=[(-1.98, 1.07), (.9, 1.02), (1.6, .95), (1.98, .82)],
                base=(-1.88, .98), roof=(-1.46, .20), high=1.59, wins=((.08, .20), (.24, .55), (.60, .93)), clad=True, nose='ev', rake=.9),
    'vf3': dict(half=1.60, wide=.83, axle=(-1.0, 1.05), radius=.34, deck=[(-1.6, 1.04), (.8, 1.0), (1.25, .97), (1.6, .90)],
                base=(-1.55, .86), roof=(-1.42, .38), high=1.63, wins=((.07, .42), (.47, .93)), clad=True, nose='mini', rake=.45),
}


def car(mesh, m, paint, roofing, shape, fine, plate='', taxi=False):
    s = SHAPES[shape]
    half, wide, radius = s['half'], s['wide'], s['radius']
    arch = radius + .055
    top = lambda x: lerp(s['deck'], x)
    away = lambda c: Vector((c.x * .55, c.y * 1.4, (c.z - .62) * .5))

    # Đường bao nhìn từ trên: đầu xe → hông → đuôi, rồi đối xứng sang bên kia.
    steps, round_ = (8, 9) if fine else (2, 2)
    front = [(half - .10 * (y / wide) ** 2, y) for y in (wide * .60 * k / steps for k in range(steps + 1))]
    nose, tail = half - .10 * .36, -half + .06 * .36
    corner = [(nose - .42 + .42 * math.cos(a), wide * .60 + wide * .40 * math.sin(a)) for a in (math.pi / 2 * k / round_ for k in range(1, round_ + 1))]
    angles = [math.pi * k / (18 if fine else 4) for k in range(19 if fine else 5)]
    side = sorted({round(w + arch * math.cos(a), 4) for w in s['axle'] for a in angles} | ({.8, .62, .45, .28, .1, -.1, -.28, -.45, -.62} if fine else set()), reverse=True)
    side = [(x, wide) for x in side if -half + .34 < x < nose - .43]
    back = [(tail + .30 - .30 * math.sin(a), wide * .70 + wide * .30 * math.cos(a)) for a in (math.pi / 2 * k / round_ for k in range(round_ + 1))]
    rear = [(-half + .06 * (y / wide) ** 2, y) for y in (wide * .70 * (1 - k / steps) for k in range(1, steps + 1))]
    ring = front + corner + side + back + rear
    count = len(ring)
    ring += [(x, -y) for x, y in ring[-2:0:-1]]
    ring.append(ring[0])
    levels = (0, .05, .10, .17, .24, .31, .38, .45, .52, .58, .64, .70, .76, .82, .88, .93, .97, 1) if fine else (0, .24, .52, .76, 1)
    flank = [(.18, .055), (.24, .022), (.32, .012), (.44, .022), (.58, .006), (.72, .016), (.79, .001), (.86, .010), (.94, .024), (1.0, .055)]
    face = [(.18, .09), (.28, .02), (.42, 0), (.54, .01), (.62, .05), (.72, .11), (.90, .20)]
    stern = [(.18, .08), (.30, .015), (.50, 0), (.58, .012), (.64, .05), (.95, .08), (1.1, .13)]
    rows, low = [], []
    for i, (x, y) in enumerate(ring):
        a, b = ring[i - 1 if i else -2], ring[(i + 1) % len(ring) or 1]
        n = Vector((a[1] - b[1], b[0] - a[0], 0)).normalized()
        n = n if n.x * x / half + n.y * y / wide > 0 else -n
        bottom = .20
        if abs(abs(y) - wide) < .01:
            for w in s['axle']:
                if abs(x - w) < arch:
                    bottom = max(bottom, radius + math.sqrt(arch ** 2 - (x - w) ** 2))
        ceiling, line = top(x), []
        for t in levels:
            z = bottom + (ceiling - bottom) * t
            q = (z - .2) / (ceiling - .2) * (1 if n.x < .5 else .74) + (.2 if n.x < .5 else .14)  # quy về bảng cao độ chuẩn
            inset = n.y ** 2 * lerp(flank, q) + n.x ** 2 * (lerp(face, z) * s['rake'] if n.x > 0 else lerp(stern, z))
            line.append((x - n.x * inset, y - n.y * inset, z))
        lip = Vector(line[0]) - Vector((n.x, n.y, 0)) * .27
        rows.append([tuple(lip)] + line)
        low.append(bottom)

    def paintwork(i, j, c):
        t = levels[j] if j else 0
        if j == 0:
            return m.trim
        if s['clad'] and t < .2 or t < .08:
            return m.trim
        if c.x > nose - .30:
            y, kind = abs(c.y) / wide, s['nose']
            if .10 <= t < .36 and y < .56:
                return m.trim
            if kind == 'grille':
                if .50 <= t < .74 and y < .44:
                    return m.trim
                if .60 <= t < .74 and y > .52 and c.x > nose - .26:
                    return m.clear
            elif kind == 'mini' and .50 <= t < .86 and y < .93:
                return m.trim
            elif kind == 'ev' and .36 <= t < .60 and .60 < y and c.x > nose - .24:  # đèn pha đặt thấp trong hốc cản
                return m.clear if t > .45 else m.trim
        if c.x < tail + .20 and abs(c.y) > wide * .62 and .64 <= t < .80:
            return m.red
        return paint

    def under(c):
        for w in s['axle']:
            if abs(c.x - w) < arch and c.z > .21:
                return Vector((w - c.x, 0, radius - c.z))
        return Vector((0, 0, -1))
    skin(mesh, rows, lambda i, j, c: paintwork(i, j, c) if j else None, away)
    skin(mesh, rows, lambda i, j, c: m.trim if j == 0 else None, under)
    # Nắp máy, vai và cốp.
    spans = (-1, -.86, -.7, -.5, -.25, 0, .25, .5, .7, .86, 1) if fine else (-1, -.6, 0, .6, 1)
    swell = lambda q: .036 * (1 - q * q) + .010 * max(0, 1 - ((abs(q) - .62) / .22) ** 2)  # hai gân nổi trên nắp máy
    deck = []
    for i in range(count):
        x, y, z = rows[i][-1]
        deck.append([(x, abs(y) * q, z + swell(q) * min(1, abs(y) / .5)) for q in spans])
    skin(mesh, deck, lambda *_: paint, lambda c: Vector((0, 0, 1)))
    mesh.box((0, 0, .24), (2 * half - .5, 2 * wide - .58, .06), m.trim)

    # Khoang kính: mặt hông, kính trước, kính sau, nóc.
    (xr, xf), (tr, tf), high = s['base'], s['roof'], s['high']
    foot = lambda u: Vector((xr + (xf - xr) * u, wide - .085 - .05 * (2 * u - 1) ** 2, top(xr + (xf - xr) * u) - .012))
    rail = lambda u: Vector((tr + (tf - tr) * u, wide - .285 - .02 * (2 * u - 1) ** 2, high - .055 - .05 * abs(2 * u - 1) ** 2.4))
    def flankpoint(u, t):
        p = foot(u).lerp(rail(u), t)
        p.y += .035 * math.sin(math.pi * t)
        return p
    edges = sorted({0, 1} | {round(e + d, 4) for a, b in s['wins'] for e, d in ((a, 0), (b, 0), (a, -.014), (b, .014))})
    us = edges if not fine else sorted(set(edges) | {round((a + b) / 2, 4) for a, b in s['wins']})
    ts = (0, .05, .10, .3, .5, .7, .84, .89, .95, 1) if fine else (0, .05, .10, .5, .84, .89, 1)
    def window(i, j, c):
        u, t = (us[i] + us[i + 1]) / 2, (ts[j] + ts[j + 1]) / 2
        if .05 < t < .89 and any(a - .014 < u < b + .014 for a, b in s['wins']):
            return m.glass if .10 < t < .84 and any(a < u < b for a, b in s['wins']) else m.trim
        return m.trim if t < .05 else roofing
    for sign in (-1, 1):
        grid = [[(p.x, p.y * sign, p.z) for p in (flankpoint(u, t) for t in ts)] for u in us]
        skin(mesh, grid, window, lambda c: Vector((0, c.y, .1)))
    qs = (-1, -.93, -.7, -.45, -.2, 0, .2, .45, .7, .93, 1) if fine else (-1, -.93, -.5, 0, .5, .93, 1)
    for u, bulge in ((1, .10), (0, -.08)):
        tall = (0, .07, .28, .5, .72, .94, 1) if fine else (0, .07, .5, .94, 1)
        grid = []
        for t in tall:
            p = flankpoint(u, t)
            grid.append([(p.x + bulge * (1 - .3 * t) * (1 - q * q), p.y * q, p.z + .05 * t * (1 - q * q)) for q in qs])
        border = m.trim if u or shape == 'lux' else roofing
        skin(mesh, grid, lambda i, j, c: m.glass if 0 < i < len(grid) - 2 and 0 < j < len(qs) - 2 else border, lambda c, b=bulge: Vector((b, 0, .05)))
    grid = []
    for k in range(9 if fine else 4):
        u = k / (8 if fine else 3)
        p, push = flankpoint(u, 1), .07 * u ** 5 - .056 * (1 - u) ** 5
        grid.append([(p.x + push * (1 - q * q), p.y * q, p.z + .05 * (1 - q * q)) for q in qs])
    skin(mesh, grid, lambda *_: roofing, lambda c: Vector((0, 0, 1)))

    for w in s['axle']:
        for sign in (-1, 1):
            wheel(mesh, m, w, sign * (wide - .025), sign, radius, .21, fine)
            fan = [(w, sign * (wide - .29), radius)] + [(w + arch * math.cos(a), sign * (wide - .29), radius + arch * math.sin(a)) for a in (math.pi * k / 8 for k in range(9))]
            mesh.add(fan, [(0, k + 1, k + 2) if sign < 0 else (0, k + 2, k + 1) for k in range(8)], m.trim)
    for sign in (-1, 1):  # gương
        x = xf - .30
        mesh.globe((x, sign * (wide + .055), top(x) + .09), (.075, .095, .065), [roofing], random.Random(1), sides=8 if fine else 5, rings=5 if fine else 3)
        mesh.box((x + .02, sign * (wide - .04), top(x) + .035), (.07, .14, .035), m.trim)
    def probe(y, z, ahead):
        """Điểm trên vỏ xe ở đầu (ahead) hoặc đuôi xe tại độ lệch y, cao z."""
        found = []
        for row in rows[:count]:
            line = row[1:]
            if (line[0][0] > 0) != ahead or not line[0][2] <= z <= line[-1][2]:
                continue
            k = next(k for k in range(len(line) - 1) if line[k + 1][2] >= z)
            f = (z - line[k][2]) / max(1e-6, line[k + 1][2] - line[k][2])
            found.append((line[k][1] + (line[k + 1][1] - line[k][1]) * f, line[k][0] + (line[k + 1][0] - line[k][0]) * f))
        return lerp(sorted(found), y)

    def vee(points, ahead, mat, tall, raised=.014, upright=False):
        """Dải mảnh ôm theo vỏ đầu hoặc đuôi xe, đối xứng hai bên: đèn chữ V, khe nắp, nan lưới."""
        path = []
        for (ya, za), (yb, zb) in zip(points, points[1:]):
            parts = 5 if fine else 1
            path += [(ya + (yb - ya) * k / parts, za + (zb - za) * k / parts) for k in range(parts)]
        path.append(points[-1])
        out = raised if ahead else -raised
        dy, dz = (tall, 0) if upright else (0, tall)
        for sign in (-1, 1):
            for (ya, za), (yb, zb) in zip(path, path[1:]):
                quad = [(probe(y, z, ahead) + out, sign * (y + d * dy), z + d * dz) for y, z, d in ((ya, za, -1), (yb, zb, -1), (yb, zb, 1), (ya, za, 1))]
                flip = ((Vector(quad[1]) - Vector(quad[0])).cross(Vector(quad[2]) - Vector(quad[0]))).x * out < 0
                mesh.add(quad[::-1] if flip else quad, [(0, 1, 2, 3)], mat)
    brow, stern_top = top(half) - .02, top(-half)
    v = wide / .9
    if s['nose'] == 'mini':
        for sign in (-1, 1):
            x = probe(.52, .72, True)
            mesh.tube([(x - .02, sign * .54, .72), (x + .015, sign * .54, .72)], .095, m.clear, 14 if fine else 7)
        vee([(0, .64), (.20, .70), (.40, .72)], True, m.metal, .012)
        vee([(0, .74), (.20, .80), (.62, .82)], False, m.red, .016)
        mesh.tube([(-half - .02, 0, .70), (-half - .06, 0, .70)], .02, m.trim, 6)
    else:
        lift = brow - .74
        vee([(0, .57 + lift), (.16 * v, .645 + lift), (.42 * v, .675 + lift), (.80 * v, .70 + lift)], True, m.beam, .011)
        vee([(0, stern_top - .24), (.18 * v, stern_top - .17), (.80 * v, stern_top - .13)], False, m.red, .016)
    mesh.box((probe(0, .43, True) + .012, 0, .43), (.02, .50, .12), m.plate)
    low_ = .60 if s['nose'] != 'grille' else .70
    mesh.box((probe(0, low_, False) - .012, 0, low_), (.02, .34, .165), m.plate)
    if not fine:
        return
    extras(mesh, m, s, shape, probe, vee, flankpoint, top, rows[:count], swell, brow, stern_top, plate, taxi)
    skin_y = lambda x, z: wide - lerp(flank, (z - .2) / (top(x) - .2) + .2) + .003
    doors = [xf - .28, xr + (xf - xr) * (s['wins'][-1][0] - .02), s['axle'][0] + arch + .05][:2 if shape == 'vf3' else 3]
    for sign in (-1, 1):
        for x in doors:  # khe cửa
            zs = [.27, .42, .56, .70, .80, top(x) - .03]
            for za, zb in zip(zs, zs[1:]):
                quad = [(x + d, sign * skin_y(x, z), z) for z, d in ((za, -.005), (za, .005), (zb, .005), (zb, -.005))]
                mesh.add(quad[::-1] if sign > 0 else quad, [(0, 1, 2, 3)], m.trim)
        for x in (doors[1] + .16, doors[-1] + .16)[:len(doors) - 1]:  # tay nắm
            mesh.box((x, sign * (skin_y(x, .83) + .012), top(x) - .135), (.16, .03, .024), m.metal)


def words(mesh, line, centre, right, height, mat):
    """Chữ phẳng ít lưới, tâm tại centre, chạy theo hướng right."""
    font = next((f for f in bpy.data.fonts if f.name.startswith('Arial Bold')), None) or system_font('Arial Bold.ttf', 'arialbd.ttf')
    shape = bpy.data.curves.new('chữ', 'FONT')
    shape.body, shape.font, shape.resolution_u, shape.align_x, shape.align_y = line, font, 1, 'CENTER', 'CENTER'
    ob = bpy.data.objects.new('chữ', shape)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    flat = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    high = max(v.co.y for v in flat.vertices) - min(v.co.y for v in flat.vertices)
    c, u = Vector(centre), Vector(right)
    mesh.add([tuple(c + u * (v.co.x * height / high) + Vector((0, 0, v.co.y * height / high))) for v in flat.vertices], [tuple(p.vertices) for p in flat.polygons], mat)
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.meshes.remove(flat)


def extras(mesh, m, s, shape, probe, vee, flankpoint, top, half_rows, bulge, brow, stern_top, plate, taxi):
    """Chi tiết chỉ có ở bản gần: khe nắp, chóa đèn, nan lưới, gạt mưa, giá nóc, vây cá, chữ biển số."""
    half, wide = s['half'], s['wide']
    (xr, xf), (tr, tf), high = s['base'], s['roof'], s['high']
    rim = sorted((row[-1][0], abs(row[-1][1])) for row in half_rows)
    edge = lambda x: lerp(rim, x)

    def seam(points, width=.0045):
        """Khe mảnh trên nắp máy hoặc cốp, đi theo (x, tỉ lệ bề ngang)."""
        for sign in (-1, 1):
            line = [Vector((x, sign * edge(x) * q, top(x) + bulge(q) * min(1, edge(x) / .5) + .004)) for x, q in points]
            for p, q in zip(line, line[1:]):
                d = (q - p).normalized()
                n = Vector((-d.y, d.x, 0)).normalized() * width
                quad = [p - n, q - n, q + n, p + n]
                up = (quad[1] - quad[0]).cross(quad[2] - quad[0]).z
                mesh.add(quad if up > 0 else quad[::-1], [(0, 1, 2, 3)], m.trim)
    front = half - .13
    seam([(xf + .02 + (front - xf - .02) * k / 8, .90 - .04 * k / 8) for k in range(9)])
    seam([(front + .035 * (1 - q * q), q) for q in (.86, .7, .5, .25, 0)])
    if shape == 'lux':
        seam([(xr - .04 - (half + xr - .10) * k / 5, .88) for k in range(6)])
        vee([(0, .60), (wide * .60, .60)], False, m.trim, .0045, .006)
        for h in (.52, .565, .61, .655):
            vee([(0, h), (wide * .40, h)], True, m.metal, .006, .010)
    else:
        vee([(0, .50), (wide * .60, .50)], False, m.trim, .0045, .006)
        vee([(wide * .60, .50), (wide * .60, stern_top - .27)], False, m.trim, .0045, .006, True)
    if s['nose'] == 'ev':
        for h in (.29, .335):
            vee([(0, h), (wide * .50, h)], True, m.metal, .004, .008)
    vee([(wide * .56, .38), (wide * .72, .38)], False, m.red, .013, .008)
    # Chóa đèn pha: vòng mạ và thấu kính.
    if s['nose'] != 'mini':
        z, places = (.50, (.70, .80)) if s['nose'] == 'ev' else (.605, (.62, .74))
        for sign in (-1, 1):
            for q in places:
                y = wide * q
                x = probe(y, z, True)
                mesh.tube([(x - .01, sign * y, z), (x + .008, sign * y, z)], .036, m.steel, 14)
                mesh.globe((x + .006, sign * y, z), (.012, .026, .026), [m.beam], random.Random(3), sides=10, rings=5)
    # Gạt mưa nằm trên kính trước.
    def windscreen(t, q):
        p = flankpoint(1, t)
        return (p.x + .10 * (1 - .3 * t) * (1 - q * q) + .012, p.y * q, p.z + .05 * t * (1 - q * q) + .012)
    for q0, q1 in ((-.62, .02), (.06, .72)):
        mesh.tube([windscreen(.02, q0), windscreen(.10, q0 + .10), windscreen(.13, q1)], [.010, .008, .005], m.trim, 5)
    x, z = tr + .16, high - .02
    mesh.add([(x - .13, 0, z + .085), (x - .16, .022, z), (x - .16, -.022, z), (x + .10, 0, z + .005)], [(0, 1, 2), (0, 3, 1), (0, 2, 3)], m.trim)
    if s['clad'] and shape != 'vf3':  # giá nóc
        for sign in (-1, 1):
            rail = [flankpoint(u, 1) for u in (.06, .12, .45, .78, .84)]
            mesh.tube([(p.x, sign * (p.y - .035), p.z + lift) for p, lift in zip(rail, (.012, .05, .055, .05, .012))], .013, m.metal, 6)
    # Nẹp chân kính, xi nhan trên tai xe, cổng sạc.
    for sign in (-1, 1):
        line = [flankpoint(u, .035) for u in (.05, .2, .4, .6, .8, .95)]
        mesh.tube([(p.x, sign * (p.y + .004), p.z) for p in line], .007, m.metal, 5)
        mesh.box((xf - .30, sign * (wide + .135), top(xf) + .10), (.05, .012, .014), m.amber)
    for ahead, z in ((True, .43), (False, .60 if s['nose'] != 'grille' else .70)):
        x = probe(0, z, ahead) + (.024 if ahead else -.024)
        if ahead:
            words(mesh, plate, (x, 0, z), (0, 1, 0), .072, m.trim)
        else:
            words(mesh, plate[:3], (x, 0, z + .036), (0, -1, 0), .056, m.trim)
            words(mesh, plate[4:], (x, 0, z - .036), (0, -1, 0), .056, m.trim)
    if taxi:  # đèn mào
        x = (tr + tf) / 2 + .25
        mesh.box((x, 0, high + .075), (.17, .50, .13), m.beam)
        mesh.box((x, 0, high + .012), (.20, .54, .025), m.trim)
        for sign in (-1, 1):
            words(mesh, 'TAXI', (x + sign * .088, 0, high + .078), (0, sign, 0), .075, m.trim)


def loft(mesh, sections, mat, sides):
    """Khối thon dọc theo đường (x, z), mặt cắt bầu dục nửa rộng hw, nửa dày hh."""
    rows = []
    for i, (x, z, hw, hh) in enumerate(sections):
        a, b = sections[max(i - 1, 0)], sections[min(i + 1, len(sections) - 1)]
        d = Vector((b[0] - a[0], 0, b[1] - a[1])).normalized()
        up = Vector((-d.z, 0, d.x))
        rows.append([tuple(Vector((x, 0, z)) + Vector((0, 1, 0)) * hw * math.copysign(abs(math.cos(t)) ** .8, math.cos(t)) + up * hh * math.copysign(abs(math.sin(t)) ** .8, math.sin(t)))
                     for t in (k * math.tau / sides for k in range(sides + 1))])
    spine = [(Vector((x, 0, z))) for x, z, _, _ in sections]
    def toward(c):
        near = min(spine, key=lambda p: (p - Vector((c.x, 0, c.z))).length)
        best = min(((a + (b - a) * max(0, min(1, (c - a).dot(b - a) / (b - a).length_squared))) for a, b in zip(spine, spine[1:])), key=lambda p: (p - c).length)
        return c - best
    skin(mesh, rows, lambda *_: mat, toward)
    for row, d in ((rows[0], spine[0] - spine[1]), (rows[-1], spine[-1] - spine[-2])):
        ring = row[:-1]
        normal = (Vector(ring[1]) - Vector(ring[0])).cross(Vector(ring[2]) - Vector(ring[0]))
        mesh.sheet(ring if normal.dot(d) > 0 else ring[::-1], mat)


def scooter(mesh, m, paint, fine):
    """Xe tay ga: yếm, sàn để chân, yên, chắn bùn, ống xả, tay lái có gương."""
    sides, pick = (10, random.Random(2)) if fine else (6, random.Random(2))
    for x in (-.62, .63):
        turn(mesh, x, 0, .28, [(.185, .035), (.255, .045), (.28, 0), (.255, -.045), (.185, -.035)], m.trim, 18 if fine else 9, 1)
        for k in range(5 if fine else 3):
            a = k * math.tau / (5 if fine else 3)
            mesh.tube([(x, 0, .28), (x + .195 * math.cos(a), 0, .28 + .195 * math.sin(a))], .016, m.metal, 4)
        mesh.tube([(x, -.05, .28), (x, .05, .28)], .045, m.metal, 6)
    loft(mesh, [(-.88, .83, .03, .025), (-.74, .78, .10, .065), (-.50, .70, .15, .12), (-.22, .60, .16, .17), (0, .50, .15, .17), (.10, .42, .12, .11)], paint, sides)
    loft(mesh, [(-.70, .875, .08, .02), (-.52, .87, .13, .04), (-.20, .815, .135, .045), (.06, .79, .10, .04), (.13, .77, .04, .02)], m.trim, sides)
    loft(mesh, [(-.10, .33, .13, .05), (.12, .30, .16, .035), (.34, .31, .165, .035), (.44, .37, .15, .035)], m.trim, sides)
    loft(mesh, [(.42, .33, .13, .03), (.485, .50, .19, .04), (.495, .68, .175, .05), (.455, .86, .11, .055), (.41, .96, .06, .05)], paint, sides)
    loft(mesh, [(.31, 1.00, .06, .04), (.38, 1.02, .12, .065), (.47, .99, .11, .065), (.53, .96, .05, .04)], paint, sides)
    mesh.globe((.515, 0, .975), (.035, .075, .045), [m.clear], pick, sides=8, rings=5)
    loft(mesh, [(.63 + .325 * math.cos(a), .28 + .325 * math.sin(a), .062, .012) for a in (math.radians(d) for d in ((20, 55, 90, 125, 155) if fine else (20, 90, 155)))], paint, sides)
    for y in (-.07, .07):
        mesh.tube([(.63, y, .28), (.49, y, .64)], .018, m.metal, 5)
    mesh.tube([(.29, -.33, 1.03), (.36, -.12, 1.06), (.36, .12, 1.06), (.29, .33, 1.03)], [.02, .013, .013, .02], m.trim, 5)
    for y in (-1, 1):
        mesh.tube([(.34, y * .20, 1.05), (.37, y * .29, 1.24)], .007, m.trim, 4)
        mesh.globe((.37, y * .31, 1.27), (.02, .065, .042), [m.trim], pick, sides=7, rings=4)
    mesh.box((-.40, -.02, .36), (.46, .16, .20), m.trim)
    mesh.tube([(-.12, -.13, .25), (-.40, -.15, .26), (-.44, -.16, .28), (-.86, -.18, .35)], [.02, .02, .052, .045], m.metal, 8 if fine else 5)
    loft(mesh, [(-.76, .72, .07, .02), (-.90, .58, .06, .012), (-.95, .44, .055, .01)], m.trim, 6)
    mesh.box((-.925, 0, .60), (.02, .19, .13), m.plate)
    mesh.globe((-.875, 0, .80), (.03, .08, .03), [m.red], pick, sides=7, rings=4)
    mesh.tube([(-.22, .12, .30), (-.18, .22, .02)], .012, m.trim, 4)


CARS = [('vf8', (.46, .48, .49), None), ('lux', (.74, .75, .74), None), ('vf5', (.42, .014, .018), (.020, .022, .025)), ('lux', (.020, .023, .030), None),
        ('vf3', (.72, .47, .03), (.74, .75, .74)), ('vf5', (.015, .40, .39), None), ('vf8', (.016, .045, .13), None)]
BIKES = [(.36, .015, .02), (.018, .05, .22), (.04, .042, .045)]


def build(prototype, look):
    """Thêm mẫu xe0…xe6 và xm0…xm2, mỗi mẫu có bản gần và bản xa ít lưới."""
    for index, (shape, tint, second) in enumerate(CARS):
        paint = surface(f'Sơn xe {index}', tint, .26, metal=.25, coat=.5)
        roofing = surface(f'Sơn nóc xe {index}', second, .24, metal=.2, coat=.5) if second else paint
        for lod in ('near', 'far'):
            p = prototype(f'xe{index}', lod)
            car(p.wood, look, paint, roofing, shape, lod == 'near', f'UTE-19.{62 + index}', index == 5)
            p.done()
    for index, tint in enumerate(BIKES):
        paint = surface(f'Vỏ xe máy {index}', tint, .3, metal=.15, coat=.4)
        for lod in ('near', 'far'):
            p = prototype(f'xm{index}', lod)
            scooter(p.wood, look, paint, lod == 'near')
            p.done()
