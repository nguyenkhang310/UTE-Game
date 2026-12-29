"""Mặt trước trường: từ đường Võ Văn Ngân qua cổng, đại lộ cong, vườn cây dầu tới dãy A2 và khu A.

Mép đường, gờ vườn, dãy hàng quán và công viên đo trên ảnh vệ tinh; màu và chi tiết theo 63 ảnh thực địa
"Trung tâm đến khu A" (01/12/2026 114030–115042, 03/12/2026 110412–110423). Bốn dãy A2–A5 và phòng A1 nằm
trong campus_wings.py. Tên hàng quán là tên chung, không dùng nhãn hiệu thật.

Bản đồ chung hẹp hơn ngoài đời nên phía trước vườn co lại 9,5 m theo chiều bắc nam.
"""
import math
import random

import bpy
import numpy as np

import campus_wings as wings
from campus_garden import along, hedge, offset, ribbon, smooth
from campus_kit import Side, badge, emissive, lamp, level, paved, place, props, sheet, solid, span, views
from campus_mesh import Mesh, noise, packed_image, surface, tiled
from campus_rooms import Decor, pattern

HALF = 4.65
ROAD = [(-22.8, 47.0), (-23.0, 40), (-23.4, 34), (-27.0, 26), (-35.5, 14.5), (-44.5, 3.5), (-52.5, -9), (-57.6, -20), (-59.4, -29), (-59.65, -38), (-59.65, -89.2)]
FRONT = (13.0, 22.4)  # đường trước vườn
LANE = (-41.0, -36.2)  # đường sát mặt tòa nhà
STREET_N = [(240, 58), (45, 58), (-38, 66), (-90, 73), (-146, 80), (-205, 85), (-345, 95)]


def veined(name):
    """Đá granite be vân xám xanh của tường UTE."""
    size = 512
    y, x = np.mgrid[:size, :size] / size
    warp = noise(size, 4, 4) * .9 + noise(size, 11, 9) * .22
    wave = np.sin((x * 1 + y * 3 + warp) * math.tau * 2)
    dark = np.exp(-(wave / .22) ** 2) * (.5 + noise(size, 5, 6))
    fine = np.exp(-(np.sin((x * 2 + y * 6 + warp * 2) * math.tau * 2) / .18) ** 2) * .35
    rgb = np.array((.68, .61, .505)) + (noise(size, 70, 70) * .10 + noise(size, 9, 9) * .10)[:, :, None]
    rgb = rgb - (np.clip(dark, 0, 1) * .85 + fine * .5)[:, :, None] * np.array((.26, .20, .10))
    return surface(name, (.42, .33, .22), .32, image=packed_image(name, rgb), metres=3.6)


def dipterocarp(name):
    """Vỏ cây dầu: nền xám nâu loang mảng địa y trắng, có vết nứt dọc."""
    size = 512
    value = noise(size, 9, 5) + noise(size, 21, 13) * .5
    pale = np.clip((value - np.quantile(value, .52)) * 5, 0, 1)[:, :, None]
    dark = np.clip((np.quantile(value, .20) - value) * 6, 0, 1)[:, :, None]
    crack = np.clip((noise(size, 60, 6) - .16) * 3, 0, 1)[:, :, None]
    rgb = np.array((.44, .405, .35)) * (1 - pale) + np.array((.655, .65, .61)) * pale
    rgb = rgb * (1 - dark * .45) * (1 - crack * .28) + noise(size, 130, 90)[:, :, None] * .05
    return surface(name, (.22, .19, .15), .95, image=packed_image(name, np.clip(rgb, 0, 1)), metres=1.8)


class Look:
    """Bảng màu đo từ ảnh."""
    def __init__(self, kit):
        self.kit = kit
        self.asphalt = tiled('Nhựa đường đại lộ', (.355, .358, .362), 'asphalt', 4.6)
        self.slate = pattern('Đá xám vỉa hè đại lộ', (.505, .52, .54), 2.4, .62, cols=4, rows=8, seam=(.37, .38, .39), width=.010, vary=.028, cloud=.06, stagger=True)
        self.bay = pattern('Gạch vàng chỗ đỗ xe', (.79, .70, .60), 2.0, .8, cols=5, seam=(.58, .50, .42), width=.014, vary=.035, cloud=.07)
        self.plaza = pattern('Gạch đất sân trước', (.735, .585, .475), 2.4, .8, cols=6, seam=(.55, .43, .35), width=.012, vary=.04, cloud=.08)
        self.letters = surface('Gạch đỏ chữ HCMUTE', (.55, .085, .085), .8)
        self.pinktile = pattern('Gạch hồng sân quán', (.70, .54, .47), 1.6, .8, cols=4, seam=(.50, .39, .34), width=.012, vary=.03, cloud=.07)
        self.brick = tiled('Gạch cam cổng trường', (.775, .435, .255), 'brick', 1.7, size=512)
        self.black = tiled('Granite đen chân cổng', (.19, .19, .205), 'granite', 1.2, .35)
        self.stone = veined('Granite be vân tường UTE')
        self.cream = surface('Nắp cổng sơn kem', (.80, .74, .64), .7)
        self.beam = surface('Lam trắng dầm cổng', (.80, .79, .75), .6)
        self.ink = surface('Chữ inox sậm trên cổng', (.055, .06, .075), .35, metal=.4)
        self.cobalt = emissive('Chữ UTE xanh cobalt', (.03, .10, .75), .55, base=(.012, .05, .42))
        self.chrome = surface('Viền inox chữ UTE', (.70, .72, .74), .2, metal=.7)
        self.cyan = emissive('Chữ Since 1962', (.0, .22, .55), .45, base=(.0, .12, .30))
        self.navy = surface('Cột xanh đậm gift shop', (.020, .048, .16), .5)
        self.crown = surface('Lam xám mái gift shop', (.20, .235, .27), .5, metal=.3)
        self.eave = tiled('Trần gỗ sáng mái hiên', (.72, .66, .58), 'bark', 2.4, .7)
        self.offwhite = tiled('Tường trắng kem gift shop', (.88, .865, .82), 'concrete', 4.0, .8)
        self.pane = surface('Kính trong mặt tiền', (.10, .16, .17), .08, opacity=.28, metal=.2, double=True)
        self.redtrim = surface('Viền đỏ kính', (.42, .035, .035), .45)
        self.hoarding = surface('Rào tôn xanh công trường', (.085, .245, .50), .55)
        self.awning = surface('Bạt xanh ngọc căn tin', (.010, .29, .24), .6, double=True)
        self.white = tiled('Khung trắng quán cà phê', (.86, .87, .86), 'concrete', 4.0, .8)
        self.bluefascia = surface('Dải xanh bảng hiệu', (.015, .075, .27), .5)
        self.signposts = surface('Cột chỉ đường xanh', (.012, .14, .58), .4)
        self.brown = surface('Bảng chỉ đường nâu', (.075, .035, .028), .5)
        self.fascias = [surface('Bảng hiệu ' + n, c, .5) for n, c in (('đỏ đô', (.24, .018, .035)), ('xanh dương', (.012, .10, .42)), ('cam', (.66, .17, .015)), ('đỏ tươi', (.50, .022, .020)), ('xanh ngọc', (.02, .24, .22)))]
        self.shutter = surface('Cửa cuốn kem', (.60, .53, .41), .6)
        self.bus = surface('Sơn xe buýt xanh', (.02, .16, .50), .3, metal=.2)
        self.busglass = surface('Kính xe buýt', (.02, .03, .04), .1, metal=.4)
        self.pebble = tiled('Sỏi trắng gốc cây', (.68, .65, .59), 'granite', .8)
        self.soil = tiled('Đất bồn cây đại lộ', (.34, .27, .19), 'soil', 2.0)
        self.parasol = surface('Dù quán xanh tím', (.10, .11, .30), .8, double=True)
        self.sunshade = surface('Dù quán cam', (.62, .20, .05), .8, double=True)


def flat_text(group, words, x, z, width, height, mat, yaw=math.pi, h=.056):
    """Chữ lát trên mặt sân; yaw = pi đọc xuôi khi đứng ở tòa nhà nhìn ra cổng."""
    shape = bpy.data.curves.new(words, 'FONT')
    shape.body, shape.align_x, shape.align_y, shape.resolution_u = words, 'CENTER', 'CENTER', 2
    shape.font = next((f for f in bpy.data.fonts if 'Bold' in f.name or 'Bold' in f.filepath), None) or shape.font
    ob = bpy.data.objects.new(words, shape)
    group.objects.link(ob)
    bpy.context.view_layer.update()
    ob.scale = (width / ob.dimensions.x, height / ob.dimensions.y, 1)
    ob.location, ob.rotation_euler = (x, -z, h), (0, 0, yaw)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    result = bpy.data.objects.new('Chữ sân · ' + words, mesh)
    mesh.materials.clear()
    mesh.materials.append(mat)
    result.matrix_world = ob.matrix_world
    result['noShadow'] = True
    group.objects.link(result)
    bpy.data.objects.remove(ob, do_unlink=True)


def edge_at(line, z):
    """x của đường gấp khúc (z giảm dần) tại z."""
    pts = sorted((q, p) for p, q in line)
    return float(np.interp(z, [p[0] for p in pts], [p[1] for p in pts]))


def curb(mesh, points, mat, skip=lambda x, z: False, *, wide=.20, high=.15):
    """Bó vỉa đá theo đường cong, bỏ trống các chỗ mở đường và lối lên xuống."""
    for x, z, a in along(points, 1.2):
        cx, cz = x + .6 * math.cos(a), z - .6 * math.sin(a)
        if not skip(cx, cz):
            mesh.box((cx, -cz, high / 2 - .02), (1.24, wide, high + .04), mat, angle=a)


def rim(mesh, points, mat, wide=.14, high=.16):
    """Bó vỉa bám đúng từng cạnh của bồn hoa khép kín."""
    for (xa, za), (xb, zb) in zip(points, [*points[1:], points[0]]):
        mesh.box(((xa + xb) / 2, -(za + zb) / 2, high / 2), (math.hypot(xb - xa, zb - za) + wide, wide, high), mat, angle=math.atan2(-(zb - za), xb - xa))


def arrow(mesh, x, z, yaw, mat, turn=0):
    """Mũi tên sơn trắng dài 3 m; turn = 1 có thêm nhánh rẽ phải, -1 rẽ trái."""
    c, s = math.cos(yaw), math.sin(yaw)
    def put(points):
        sheet(mesh, [(x + u * c + v * s, z - u * s + v * c, .014) for u, v in points], mat)
    put([(-1.5, .09), (.7, .09), (.7, -.09), (-1.5, -.09)])
    put([(.7, .28), (1.6, 0), (.7, -.28)])
    if turn:
        k = turn
        quads = [[(-.7, .08 * k), (-.5, .08 * k), (.0, .62 * k), (-.2, .62 * k)], [(-.35, .62 * k), (.15, .62 * k), (.0, 1.15 * k)]]
        for q in quads:
            put(q if k > 0 else q[::-1])


def manhole(mesh, kit, x, z, yaw=0.0):
    mesh.box((x, -z, .009), (1.25, 1.0, .012), kit.kerb, angle=yaw)
    mesh.box((x, -z, .015), (1.0, .76, .012), kit.steel, angle=yaw)
    for k in range(6):
        d = -.4 + k * .16
        mesh.box((x + d * math.cos(yaw), -(z - d * math.sin(yaw)), .022), (.05, .68, .006), kit.dark, angle=yaw)


def avenue(group, look, tools):
    """Đại lộ cong từ cổng tới góc dãy A2 rồi chạy dọc hông nhà, kèm vỉa hè hai bên."""
    kit = look.kit
    roads, marks, walks = Mesh('Đại lộ cong và đường trước vườn', group), Mesh('Vạch sơn đại lộ', group), Mesh('Vỉa hè đại lộ, sân trước', group)
    centre = smooth(ROAD, 6)
    west, east = offset(centre, -HALF), offset(centre, HALF)
    ribbon(roads, west, east, .006, look.asphalt)
    span(roads, -31.5, 54.3, *FRONT, -.05, .004, look.asphalt)
    for a, b in ((-56.0, -29.2), (29.2, 54.3)):
        span(roads, a, b, *LANE, -.05, .004, look.asphalt)
        paved.append([a, b, *LANE])
    paved.append([-30, 54.3, *FRONT])
    for x, z, _ in along(centre, 2.0):
        paved.append([x - 4.4, x + 4.4, z - 1.3, z + 1.3])
    near_front = lambda z: FRONT[0] - 2.5 < z < FRONT[1] + 2.5
    near_lane = lambda z: LANE[0] - 1 < z < LANE[1] + 1
    west_gap = lambda x, z: -32.2 < z < -22.8 or 23.5 < z < 28.5 or z > 42.2
    east_gap = lambda x, z: near_front(z) or near_lane(z) or 24.5 < z < 28 or z > 42.2 or -50.5 < z < -46 or -88 < z < -84
    curb(roads, west, kit.kerb, west_gap)
    curb(roads, east, kit.kerb, east_gap)
    for a, b in ((-56, 51.5),):
        curb(roads, [(edge_at(east, FRONT[0]) + .9, FRONT[0]), (54.3, FRONT[0])], kit.kerb, lambda x, z: 20 < x < 23.5 or x > 53)
        curb(roads, [(-16.5, FRONT[1]), (54.3, FRONT[1])], kit.kerb, lambda x, z: 20 < x < 23.5 or x > 53)
    for s in (-1, 1):
        a, b = sorted((s * 29.4, s * 54.6))
        curb(roads, [(a, LANE[0]), (b, LANE[0])], kit.kerb, lambda x, z: 31 < abs(x) < 37 or abs(x) > 52.6)
        curb(roads, [(a, LANE[1]), (b, LANE[1])], kit.kerb, lambda x, z: abs(x) < 47 or abs(x) > 53.5, high=.05)
    # Vạch: tim vàng đứt, mép trắng liền.
    for x, z, a in along(centre, 5.0):
        if not (near_front(z) or near_lane(z) or -35 < z < -21 or z > 41 or 23 < z < 29):
            marks.box((x, -z, .012), (2.1, .14, .010), kit.yellow, angle=a)
    for side, gap in ((offset(centre, -HALF + .28), west_gap), (offset(centre, HALF - .28), east_gap)):
        for x, z, a in along(side, 1.0):
            if not gap(x, z):
                marks.box((x + .5 * math.cos(a), -(z - .5 * math.sin(a)), .011), (1.04, .13, .010), kit.paint, angle=a)
    for x in np.arange(-22, 51, 5):
        span(marks, x, x + 2, 17.63, 17.77, .006, .014, kit.yellow)
    for z in (FRONT[0] + .3, FRONT[1] - .3):
        span(marks, -20 if z < 20 else -14, 51, z - .06, z + .06, .006, .014, kit.paint)
    for s in (-1, 1):
        a, b = sorted((s * 30, s * 51.5))
        span(marks, a, b, LANE[0] + .24, LANE[0] + .36, .006, .014, kit.paint)
        span(marks, a, b, LANE[1] - .36, LANE[1] - .24, .006, .014, kit.paint)
    tools.zebra(kit, marks, edge_at(centre, 26.2), 26.2, 8.4, 3.0, 'x')
    tools.zebra(kit, marks, -14.5, 17.7, 8.4, 3.0, 'z')
    tools.zebra(kit, marks, 21.8, 17.7, 8.4, 2.8, 'z')
    tools.zebra(kit, marks, 51.2, 17.7, 8.4, 2.6, 'z')
    tools.zebra(kit, marks, -59.65, -33.8, 8.4, 3.0, 'x')
    tools.zebra(kit, marks, -59.65, -48.4, 8.4, 3.0, 'x')
    tools.zebra(kit, marks, -59.65, -86.2, 8.4, 3.0, 'x')
    tools.zebra(kit, marks, -53.6, -38.6, 4.2, 2.8, 'z')
    tools.zebra(kit, marks, 52.6, -38.6, 4.2, 2.8, 'z')
    tools.zebra(kit, marks, -66.4, -27.4, 7.2, 3.0, 'z')
    for t, turn in ((-13.5, 0), (-16.5, 1), (-58, 0), (-74, 0)):
        x = edge_at(centre, t)
        ahead = math.atan2(1, 0) if t < -40 else math.atan2(9.5, -(edge_at(centre, t - 5) - edge_at(centre, t + 4.5)) * -1)
        arrow(marks, x + 2.3, t, ahead, kit.paint, turn)
    for z in (2.0, 34.5):
        x = edge_at(centre, z)
        arrow(marks, x - 2.2, z, math.atan2(-9, -(edge_at(centre, z - 4.5) - edge_at(centre, z + 4.5))), kit.paint)
    for x, z, a in ((-55.6, -13.6, 1.1), (-41.5, 7.6, .9), (-61.8, -52.5, 0), (-57.6, -69.0, 0), (-26.0, 24.4, .4), (12.0, 15.2, 0), (-47.0, -38.0, 0)):
        manhole(marks, kit, x, z, a)

    # Vỉa hè đá xám phía vườn, rộng 3 m, ghế gỗ quay ra đường, hàng rào cây thấp phía trong.
    inner, outer = offset(centre, HALF + .12), offset(centre, HALF + 3.15)
    def strip_between(a, b, z0, z1, mat, h):
        """Dải giữa hai đường cong trong khoảng z."""
        zs = np.linspace(z1, z0, max(2, int((z1 - z0) / 1.2)))
        for q, r in zip(zs, zs[1:]):
            sheet(walks, [(edge_at(b, q), q, h), (edge_at(b, r), r, h), (edge_at(a, r), r, h), (edge_at(a, q), q, h)], mat)
            paved.append([min(edge_at(a, q), edge_at(a, r)), max(edge_at(b, q), edge_at(b, r)), r, q])
    strip_between(inner, outer, -35.4, 12.8, look.slate, .05)
    strip_between([(-55.0, 40), (-55.0, -100)], [(-53.12, 40), (-53.12, -100)], -89.0, -41.3, look.slate, .05)
    for x0, x1, z0, z1, mat, h in [(-24.5, 54.2, 9.7, 12.9, look.slate, .05), (51.2, 54.2, -35.4, 9.7, look.slate, .05), (-52.6, -29.4, -42.3, -41.1, look.slate, .055), (29.4, 54.2, -42.3, -41.1, look.slate, .055),
                                   (-17.6, -10.7, 22.5, 42.4, look.slate, .05), (-17, 54.2, 22.5, 25.9, look.slate, .05), (-52.8, -29.2, -36.2, -31.6, look.bay, .02), (29.2, 51.2, -36.2, -31.6, look.bay, .02),
                                   (31.4, 36.6, -42.4, -41.0, look.slate, .058), (-36.6, -31.4, -42.4, -41.0, look.slate, .058)]:
        span(walks, x0, x1, z0, z1, -.05, h, mat)
        paved.append([x0, x1, z0, z1])
    for s in (-1, 1):  # vạch vàng từng ô đỗ trên dải gạch
        for k in range(5):
            x = s * (31.5 + k * 4.9)
            span(marks, x - .04, x + .04, -36.1, -31.8, .021, .028, kit.yellow)
        a, b = sorted((s * 31.5, s * 51.1))
        span(marks, a, b, -31.9, -31.8, .021, .028, kit.yellow)
    # Quảng trường trong cổng phía tây: đá xám, ô gốc cây rải sỏi.
    zs = np.linspace(42.4, 21.0, 18)
    for q, r in zip(zs, zs[1:]):
        a, b = edge_at(west, q) - .1, edge_at(west, r) - .1
        far = lambda z: -53.5 if z > 26 else -53.5 + (26 - z) * 1.2
        sheet(walks, [(a, q, .05), (b, r, .05), (far(r), r, .05), (far(q), q, .05)], look.slate)
        paved.append([min(far(q), far(r)), max(a, b), r, q])
    # Sân gạch trước sảnh: dải ngang và nửa vòng tròn, chữ 60 HCMUTE lát gạch đỏ.
    span(walks, -31.0, 31.0, -36.4, -28.0, -.05, .045, look.plaza)
    paved.append([-31, 31, -36.4, -28])
    paved.append([-14, 14, -28, -16])
    ring = [(17.2 * math.cos(math.pi * k / 40), -28 + 17.2 * math.sin(math.pi * k / 40)) for k in range(41)]
    for (xa, za), (xb, zb) in zip(ring, ring[1:]):
        sheet(walks, [(0, -28, .045), (xb, zb, .045), (xa, za, .045)], look.plaza)
    curb(walks, ring[::-1], kit.kerb, lambda x, z: abs(x) < 1.6, wide=.16, high=.12)
    flat_text(group, 'HCMUTE', 0, -23.6, 17.5, 3.6, look.letters)
    flat_text(group, '60', 0, -17.4, 5.6, 3.4, look.letters)
    span(walks, -1.4, 1.4, -10.9, 9.8, -.05, .045, look.slate)
    paved.append([-1.4, 1.4, -11, 9.8])
    for mesh in (roads, marks, walks):
        mesh.finish(noShadow=True)
    return centre, west, east


def wood_benches(line, step, skip, turn):
    for x, z, a in along(line, step):
        if not skip(x, z):
            place('ghe-vuon', x, z, a + turn, 1, .55)


def garden(group, look, tools, centre, west, east):
    """Vườn cây dầu trước tòa nhà: thân cao loang xám, cỏ, ghế gỗ và hàng rào thấp dọc vỉa hè."""
    kit, pick = look.kit, random.Random(1962)
    bed = offset(centre, HALF + 3.75)
    for a, b in ((-20.5, -9.5), (-7.0, 6.5)):
        pts = [(edge_at(bed, z), z) for z in np.linspace(b, a, 8)]
        for p, q in zip(pts, pts[1:]):
            hedge(*p, *q, .9)
    wood_benches([(edge_at(offset(centre, HALF + 2.75), z), z) for z in np.linspace(8, -34, 40)], 8.4, lambda x, z: z > 7 or z < -33, math.pi)
    for x0, x1 in ((-18, -3), (3, 20), (24, 47)):
        hedge(x0, 9.0, x1, 9.0)
    for x in (-14, -6.5, 6, 14, 27, 35, 43):
        place('ghe-vuon', x, 10.35, 0, 1, .55)
    for z in (-24, -14, -4, 5):
        place('ghe-vuon', 51.75, z, -math.pi / 2, 1, .55)
    hedge(50.6, -30.4, 50.6, 7.6)
    clear = lambda x, z: math.hypot(x, z + 28) < 19.4 or abs(x) < 2.6 or x < edge_at(bed, z) + 1.6 or (14 < x < 34 and -22 < z < -2 and (x + z * 1.7) % 9 > 1.6)
    spots = [p for p in tools.scatter(-54, 49, -29.5, 7.6, 4.9) if not clear(*p)]
    for x, z in spots:
        far = x > 36 or x < -6
        kind = 'dau' if pick.random() < (.80 if far else .55) else 'bang'
        place(kind, x, z, pick.uniform(0, 6.28), pick.uniform(1.05, 1.42) if kind == 'dau' else pick.uniform(.7, 1.0), .28)
    for x, z in ((-43.5, -27.0), (-48.2, -21.0)):  # hai gốc lớn ở góc đường (ảnh 114936)
        place('phuong', x, z, x, .95, .55)
    place('thong', -14.6, -30.2 + 6, .4, 1.1, .3)
    place('thong', 19.8, -26.4, 1.4, .95, .3)
    for k in range(19):  # bụi cắt tròn quanh nửa vòng tròn
        a = math.pi * (k + .5) / 19
        if abs(math.cos(a)) > .12:
            place('bui-tron', 18.2 * math.cos(a), -28 + 18.2 * math.sin(a), k, pick.uniform(1.0, 1.3), .5)
    for s in (-1, 1):
        for k in range(7):
            place('bui-tron', s * (20.5 + k * 1.45), -27.2, k, pick.uniform(.9, 1.15), .45)
        for a in np.arange(12.6, 52, 3.35):  # hai hàng cau trước dãy phòng
            if not STEPS[0] - 1.6 < a < STEPS[1] + 1.6:
                place('cau', s * a, -43.6 + pick.uniform(-.35, .35), a, pick.uniform(1.0, 1.28), .22)
        for a in (13.8, 19, 25.5, 40.6, 45.0, 48.8):
            place('bui-tron', s * a, -42.8, a, pick.uniform(1.1, 1.5), .5)
        for a in np.arange(14, 30, 2):
            place('hang', s * a, -44.85, 0, 1)
    # Xe đỗ trên dải gạch.
    for x, k in ((-44.6, 1), (-35.2, 4), (39.0, 3), (48.4, 6)):
        place(f'xe{k}', x, -34.0, math.pi / 2, 1)
        solid(x - 1, x + 1, -36.2, -31.8, 0, 1.5)
    # Đèn: cột đường dọc đại lộ, đèn vườn trong sân.
    lamps_line = offset(centre, HALF + .75)
    for z in (4, -13, -30):
        x = edge_at(lamps_line, z)
        tools.street_lamp(x, z, math.pi - (.65 if z > 0 else .35 if z > -20 else 0))
    for z in (-56, -78):
        tools.street_lamp(-54.6, z, math.pi)
    for x in (-10, 10, 30, 47):
        tools.street_lamp(x, 12.4, -math.pi / 2)
    for x, z in ((-30, -21), (-22, -4), (24, -14), (40, -20), (38, 2), (-19.6, -29.2), (19.6, -29.2), (-1.9, -4), (12, 4)):
        tools.garden_lamp(x, z)
    for s in (-1, 1):
        tools.street_lamp(s * 40, -41.6, -math.pi / 2, 44, 15)
        lamp(s * 20, 3.4, -43.4, 14, 10, 'dce8ff')


STEPS = (wings.STEP0, wings.STEP1)


def tree_box(mesh, look, x, z, s=.95):
    """Ô vuông rải sỏi quanh gốc cây trên vỉa hè."""
    mesh.box((x, -z, .06), (s * 2, s * 2, .05), look.pebble, angle=.6)
    for k in range(4):
        a = .6 + k * math.pi / 2
        mesh.box((x + s * math.cos(a), -z + s * math.sin(a), .07), (.16, s * 2 + .16, .10), look.kit.kerb, angle=a)


def park(group, look, tools, centre, west):
    """Công viên Trung tâm phía tây đại lộ: lối đá, ghế đá trắng, bụi tròn, biển tên (ảnh 114844–114858)."""
    kit, pick = look.kit, random.Random(2016)
    mesh = Mesh('Công viên Trung tâm và góc giao lộ', group)
    path0, path1 = offset(centre, -HALF - 6.0), offset(centre, -HALF - 9.0)
    zs = np.linspace(24, -17.5, 30)
    for q, r in zip(zs, zs[1:]):
        sheet(mesh, [(edge_at(path0, q), q, .05), (edge_at(path0, r), r, .05), (edge_at(path1, r), r, .05), (edge_at(path1, q), q, .05)], look.slate)
        paved.append([min(edge_at(path1, q), edge_at(path1, r)), max(edge_at(path0, q), edge_at(path0, r)), r, q])
    curb(mesh, [(edge_at(path1, z) - .06, z) for z in np.linspace(21, -17, 30)], kit.kerb, wide=.12, high=.10)
    # Khoảng lát nối công viên với chỗ qua đường và Đường Khu E.
    x = edge_at(west, -20)
    sheet(mesh, [(x - .1, -16.6, .052), (x - 1.6, -22.9, .052), (-79, -22.9, .052), (-79, -19.6, .052), (edge_at(path1, -16.6), -16.6, .052)], look.slate)
    paved.append([-79, x, -22.9, -16.6])
    line = offset(centre, -HALF - .75)
    pts = [(edge_at(line, z), z) for z in np.linspace(20.5, -14.5, 18)]
    for p, q in zip(pts, pts[1:]):
        hedge(*p, *q, .95)
    for x, z, a in along([(edge_at(offset(centre, -HALF - 9.6), z), z) for z in np.linspace(19, -15, 30)], 5.2):
        if not -3.5 < z < 2.5:
            place('ghe-trang', x, z, a, 1, .55)
    # Biển tên công viên, hai chân inox.
    bx, bz, turn = edge_at(path1, -.6) - 1.3, -.6, math.atan2(1.0, .8)
    sign = Mesh('Biển Công viên Trung tâm', group)
    c, s = math.cos(turn), math.sin(turn)
    for d in (-.75, .75):
        sign.tube([(bx + d * c, -bz + d * s, 0), (bx + d * c, -bz + d * s, 1.1)], .035, kit.steel, 6)
    sign.box((bx, -bz, 1.75), (2.3, .07, 1.35), surface('Nền biển công viên', (.74, .73, .67), .6), angle=turn)
    sign.box((bx, -bz, 1.75), (2.36, .05, 1.41), kit.steel, angle=turn)
    sign.finish()
    face = Turned(bx, bz, turn)
    red, blue = surface('Chữ đỏ biển công viên', (.50, .02, .02), .6), surface('Chữ xanh biển công viên', (.02, .05, .26), .6)
    face.text(group, 'TRƯỜNG ĐẠI HỌC CÔNG NGHỆ KỸ THUẬT TP. HỒ CHÍ MINH', 0, .045, 2.26, 1.95, .09, red, kit.bold)
    face.text(group, 'CÔNG VIÊN TRUNG TÂM', 0, .045, 1.90, 2.05, .24, red, kit.bold)
    face.text(group, 'CENTRAL PARK', 0, .045, 1.58, 1.5, .19, blue, kit.bold)
    solid(bx - .8, bx + .8, bz - .8, bz + .8, 0, 2.4)
    # Cỏ, cây tán tròn và cây dầu cao.
    for x, z in tools.scatter(-104, -40, -15, 21, 5.6):
        if x < edge_at(path1, z) - 2.2 and not (-119 < x < -73.5 and z > .5) and not (bx - 4 < x < bx + 6 and abs(z - bz) < 4):
            r = pick.random()
            if r < .34:
                place('bui-tron', x, z, x, pick.uniform(1.5, 2.2), .9)
            else:
                place('bang' if r < .74 else 'dau', x, z, x, pick.uniform(.62, .95) if r < .74 else pick.uniform(.9, 1.15), .28)
        elif edge_at(path0, z) + .9 < x < edge_at(line, z) - 1.0 and pick.random() < .55:
            place('dau', x, z, x, pick.uniform(1.0, 1.25), .28)
    for z in (12, -8):
        x = edge_at(offset(centre, -HALF - 3.4), z)
        place('phuong', x, z, z, pick.uniform(.9, 1.05), .6)
    for x, z in ((-62, 24), (-70, 15), (-83, 4), (-76, -11)):
        tools.garden_lamp(x, z)
    # Lối mòn cong qua bãi cỏ phía tây gift shop, theo ảnh vệ tinh.
    trail = smooth([(-71.0, 11.5), (-66.5, 20), (-64.0, 31), (-62.5, 44), (-60.5, 60)], 5)
    ribbon(mesh, offset(trail, -.75), offset(trail, .75), .045, look.bay)
    # Bồn hoa hồng và cột chỉ đường ở góc Khu E (ảnh 114048, 114052).
    bed = [(-66.2, -22.0), (-71.6, -22.4), (-71.8, -20.4), (-66.4, -18.9), (-65.2, -20.0)]
    sheet(mesh, [(x, z, .10) for x, z in bed][::-1], look.soil)
    rim(mesh, bed, kit.kerb)
    for x, z in ((-66.6, -20.6), (-68.0, -21.0), (-69.4, -21.3), (-70.7, -21.4), (-67.4, -19.9), (-68.9, -20.4), (-70.3, -20.7)):
        place('hoa-hong', x, z, x * 3, 1.05)
    solid(-71.8, -65.4, -22.4, -19.2, 0, .8)
    px, pz = -65.6, -21.5
    mesh.tube([(px, -pz, 0), (px, -pz, 4.1), (px, -pz, 4.2)], [.09, .09, .02], look.signposts, 10)
    solid(px - .12, px + .12, pz - .12, pz + .12)
    plates = [('KHOA CƠ KHÍ CHẾ TẠO MÁY', math.pi, 3.75), ('KHOA ĐIỆN - ĐIỆN TỬ', .5 * math.pi, 3.35), ('GIẢNG ĐƯỜNG A, B, C, D', .5 * math.pi, 3.0), ('HỘI TRƯỜNG LỚN', .5 * math.pi, 2.65),
              ('THƯ VIỆN', .5 * math.pi, 2.30), ('GIẢNG ĐƯỜNG E', math.pi, 1.95), ('GIÁO DỤC THỂ CHẤT', math.pi, 1.60)]
    for words, a, h in plates:  # bảng nâu chữ trắng, đầu nhọn chỉ hướng
        c, s = math.cos(a), math.sin(a)
        cx, cz = px + c * .98, pz - s * .98
        mesh.box((cx, -cz, h), (1.7, .05, .27), look.brown, angle=a)
        tip = [(px + c * 1.83, -(pz - s * 1.83), h - .135), (px + c * 2.06, -(pz - s * 2.06), h), (px + c * 1.83, -(pz - s * 1.83), h + .135)]
        mesh.add([*tip], [(0, 1, 2), (2, 1, 0)], look.brown)
        for back in (0, math.pi):
            Turned(cx, cz, a + back).text(group, words, 0, .03, h, 1.5, .15, kit.letter, kit.bold)
    # Bồn granite đen có gốc phượng lớn ở góc quán cà phê (ảnh 114030, 114033).
    x0, x1, z0, z1 = -73.4, -66.2, -39.6, -33.9
    for q in ((x0, x1, z0, z0 + .32), (x0, x1, z1 - .32, z1), (x0, x0 + .32, z0, z1), (x1 - .32, x1, z0, z1)):
        span(mesh, *q, 0, .52, look.black)
        solid(*q, 0, .54)
    span(mesh, x0 + .3, x1 - .3, z0 + .3, z1 - .3, 0, .38, look.soil)
    for x in np.arange(x0 + .9, x1 - .4, 1.15):
        for z in np.arange(z0 + .9, z1 - .4, 1.15):
            place('bui', x, z, x * z, .62)
    place('phuong', -70.0, -36.8, .7, 1.18, .75)
    # Cột tên đường, nửa dưới sơn cam.
    for x, z in ((-51.4, -34.9),):
        mesh.tube([(x, -z, 0), (x, -z, 1.7)], .045, surface('Cột tên đường sơn cam', (.70, .14, .02), .5), 8)
        mesh.tube([(x, -z, 1.7), (x, -z, 2.9)], .045, kit.steel, 8)
        for a, h, words in ((.0, 2.72, 'ĐẠI LỘ ISAAC NEWTON'), (math.pi / 2, 2.42, 'ĐẠI LỘ ADA LOVELACE')):
            mesh.box((x, -z, h), (1.35, .03, .27), look.brown, angle=a)
            for back in (0, math.pi):
                Turned(x, z, a + back).text(group, words, 0, .02, h, 1.2, .11, kit.letter, kit.bold)
        solid(x - .08, x + .08, z - .08, z + .08)
    mesh.finish()


class Turned:
    """Mặt chữ hoặc khối xoay góc bất kỳ quanh trục đứng: u sang phải khi nhìn vào mặt, v ra ngoài."""
    def __init__(self, x, z, yaw):
        self.x, self.z, self.yaw = x, z, yaw
        self.c, self.s = math.cos(yaw), math.sin(yaw)

    def at(self, u, v):
        return self.x + u * self.c + v * self.s, self.z - u * self.s + v * self.c

    def box(self, mesh, u0, u1, v0, v1, h0, h1, mat):
        x, z = self.at((u0 + u1) / 2, (v0 + v1) / 2)
        mesh.box((x, -z, (h0 + h1) / 2), (abs(u1 - u0), abs(v1 - v0), h1 - h0), mat, angle=self.yaw)

    def block(self, u0, u1, v0, v1, bottom=0.0, top=99.0):
        """Vật cản của khối xoay: chuỗi ô vuông nhỏ theo cạnh dài."""
        long = abs(u1 - u0) >= abs(v1 - v0)
        a, b = (u0, u1) if long else (v0, v1)
        n = max(1, round(abs(b - a) / .5))
        r = max(.16, min(abs(u1 - u0), abs(v1 - v0)) / 2)
        for k in range(n):
            t = a + (b - a) * (k + .5) / n
            x, z = self.at(t, (v0 + v1) / 2) if long else self.at((u0 + u1) / 2, t)
            solid(x - r - .1, x + r + .1, z - r - .1, z + r + .1, bottom, top)

    def text(self, group, words, u, v, h, width, height, mat, font):
        from campus_kit import lettering
        x, z = self.at(u, v)
        yaw = self.yaw
        flat = type('Mat', (), {'yaw': yaw, 'at': staticmethod(lambda a, b: (x, z))})
        return lettering(group, words, flat, 0, 0, h, width, height, mat, font)


def flag(mesh, x, z, h, tint, pick):
    mesh.tube([(x, -z, h), (x, -z, h + 2.6)], .022, tint[2], 5)
    a = pick.uniform(-.5, .5)
    pts = [(x + k * .26 * math.cos(a + .25 * math.sin(k)), -z + k * .26 * math.sin(a + .25 * math.sin(k)), h + 2.55 - k * .10) for k in range(5)]
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        quad = [(p[0], p[1], p[2] - .85), (q[0], q[1], q[2] - .85), q, p]
        mesh.sheet(quad, tint[i % 2 if tint[1] else 0] or tint[0])
        mesh.sheet(quad[::-1], tint[i % 2 if tint[1] else 0] or tint[0])


def gate(group, look, tools):
    """Cổng chính: khung gạch cam, dầm lam trắng chữ sậm, chốt bảo vệ, tường đá UTE (ảnh 114225–114807)."""
    kit, pick = look.kit, random.Random(5)
    mesh = Mesh('Cổng chính gạch cam và dầm trắng', group)
    z0, z1 = 42.7, 46.3
    def pier(x0, x1, top, z0=z0, z1=z1):
        span(mesh, x0, x1, z0, z1, .62, top, look.brick)
        span(mesh, x0 - .03, x1 + .03, z0 - .03, z1 + .03, 0, .62, look.black)
        solid(x0, x1, z0, z1)
    pier(-35.0, -31.2, 4.0)
    pier(-28.2, -27.2, 4.0)
    span(mesh, -31.2, -28.2, z0, z1, 3.0, 4.0, look.brick)  # trán lối đi bộ
    span(mesh, -31.2, -28.2, z0 + .02, z1 - .02, 2.96, 3.0, look.cream)
    span(mesh, -35.2, -27.0, z0 - .25, z1 + .25, 4.0, 4.28, look.cream)
    span(mesh, -34.5, -33.1, z1, z1 + .05, 1.0, 3.4, look.black)  # bảng đá tên trường
    mesh.tube([(-29.7, -(z0 + z1) / 2, 2.95), (-29.7, -(z0 + z1) / 2, 2.90)], .32, kit.warm, 18)
    lamp(-29.7, 2.6, 44.5, 20, 8, 'ffe2b0')
    # Chốt bảo vệ bên phải lối xe.
    pier(-18.6, -17.4, 4.7)
    pier(-14.6, -13.4, 4.7)
    span(mesh, -17.4, -14.6, z0, z1, 0, .62, look.black)
    span(mesh, -17.4, -14.6, z0 + .12, z1 - .12, .62, 4.7, look.brick)
    solid(-17.4, -14.6, z0, z1)
    south, north = Side((-18.6, -13.4, z0, z1), 'S'), Side((-18.6, -13.4, z0, z1), 'N')
    for side in (south, north):
        side.box(mesh, 3.9, 4.0, .01, .05, 2.4, 2.5, kit.frame)
        side.box(mesh, .25, 1.0, .01, .05, 1.1, 2.6, kit.room[0])
        side.box(mesh, .18, 1.07, 0, .04, 1.03, 2.67, kit.frame)
    c = south.at(2.6, .02)
    decor = look.decor
    mesh.tube([(c[0], -(c[1] - .02), 2.62), (c[0], -(c[1] + .06), 2.62)], .86, kit.white, 40)
    badge(mesh, south, 2.6, .086, 2.62, 1.70, decor.logo)
    from campus_kit import lettering
    lettering(group, 'HCM-UTE', south, 2.6, .04, 1.42, 1.9, .30, kit.letter, kit.bold)
    # Dầm lam dọc trắng, chữ tên trường hai mặt, đáy dầm có đèn.
    b0, b1, low, high = -30.6, -12.4, 5.0, 7.05
    span(mesh, b0, b1, z0 + .3, z1 - .1, low, high, look.beam)
    for k in range(int((b1 - b0) / .26)):
        x = b0 + .13 + k * .26
        for z in (z0 + .24, z1 - .04):
            span(mesh, x - .045, x + .045, z - .06, z + .06, low - .02, high + .04, look.beam)
    span(mesh, b0 - .08, b1 + .08, z0 + .15, z1 + .05, high, high + .10, look.cream)
    span(mesh, -28.2, -27.2, z0 + .3, z1 - .3, 4.28, low, look.beam)
    span(mesh, -18.6, -13.4, z0 + .2, z1 - .2, 4.7, low, look.beam)
    front, back = Side((b0, b1, z0 + .18, z1 + .02), 'S'), Side((b0, b1, z0 + .18, z1 + .02), 'N')
    for side in (front, back):
        lettering(group, 'ĐẠI HỌC CÔNG NGHỆ KỸ THUẬT TP. HỒ CHÍ MINH', side, 9.1, .05, 6.38, 15.6, .60, look.ink, kit.bold)
        lettering(group, 'HCMC UNIVERSITY OF TECHNOLOGY AND ENGINEERING', side, 9.1, .05, 5.60, 14.2, .40, look.ink, kit.bold)
    for x in (-25.4, -23, -20.6):
        mesh.tube([(x, -44.5, low), (x, -44.5, low - .04)], .20, kit.warm, 14)
    lamp(-23, 4.4, 44.5, 34, 12, 'ffe2b0')
    for z, dz in ((z1 + 1.5, 1), (z0 - 1.5, -1)):  # đèn hắt lên dầm để đọc được tên trường ban đêm
        lamp(-26.4, 8.3, z + dz * .4, 20, 9, 'fff1d8')
        lamp(-17.0, 8.3, z + dz * .4, 20, 9, 'fff1d8')
    tints = [(look.fascias[3], None), (surface('Cờ vàng', (.80, .52, .02), .8), None), (surface('Cờ xanh dương', (.03, .14, .50), .8), surface('Cờ trắng', (.70, .70, .68), .8)), (surface('Cờ xanh lá', (.03, .30, .10), .8), None)]
    for k in range(13):
        a, b = tints[(k * 3 + 1) % 4]
        flag(mesh, b0 + 1.0 + k * 1.36, 44.4, high + .1, (a, b, kit.steel), pick)
    for x in (-27.0, -18.8):  # thanh chắn xe và chân trụ
        mesh.box((x, -41.4, .55), (.34, .34, 1.1), kit.frame)
        solid(x - .2, x + .2, 41.2, 41.6, 0, 1.1)
    mesh.tube([(-26.9, -41.4, 1.0), (-24.4, -41.4, 3.6)], .045, kit.white, 6)
    for k in range(14):  # vạch vàng cấm dừng trước chốt
        x = -18.4 + k * .4
        sheet(mesh, [(x, 48.4, .014), (x + .16, 48.4, .014), (x + .85, 46.6, .014), (x + .69, 46.6, .014)], kit.yellow)
    mesh.finish()

    wall = Mesh('Tường đá UTE và ô kính nhìn vào vườn', group)
    side = Side((-36.5, -36.05, 46.3, 62.4), 'E')  # u chạy từ nam lên bắc
    L = side.length
    def panel(u0, u1, top=2.75):
        side.box(wall, u0, u1, -.45, 0, 0, top, look.stone)
        side.box(wall, u0 - .02, u1 + .02, -.48, .03, top, top + .06, look.cream)
    def window(u0, u1):
        side.box(wall, u0, u1, -.42, -.03, 0, .82, look.stone)
        side.box(wall, u0, u1, -.24, -.20, .88, 2.42, look.pane)
        for a, b, h0, h1 in ((u0, u1, .82, .90), (u0, u1, 2.40, 2.56), (u0, u0 + .09, .82, 2.5), (u1 - .09, u1, .82, 2.5)):
            side.box(wall, a, b, -.32, -.12, h0, h1, look.chrome)
    panel(0, .8)
    window(.8, 3.6)
    panel(3.6, 10.6)
    window(10.6, 15.2)
    panel(15.2, L)
    side.block(0, L, -.45, .05)
    # Chữ UTE nổi 25 cm, viền inox.
    for k, (glyph, u, w) in enumerate((('U', 5.15, 1.25), ('T', 6.95, 1.35), ('E', 8.85, 1.35))):
        t, h0, h1 = .30, 1.02, 2.42
        parts = {'U': [(0, t, 0, 1), (1 - t, 1, 0, 1), (0, 1, 0, .24)], 'T': [(.5 - t / 2, .5 + t / 2, 0, 1), (0, 1, .76, 1)], 'E': [(0, t, 0, 1), (0, 1, 0, .22), (0, .86, .40, .61), (0, 1, .78, 1)]}[glyph]
        for a, b, c, d in parts:
            p, q, r, s = u - w / 2 + a * w, u - w / 2 + b * w, h0 + c * (h1 - h0), h0 + d * (h1 - h0)
            side.box(wall, p - .035, q + .035, .10, .20, r - .035, s + .035, look.chrome)
            side.box(wall, p, q, .02, .235, r, s, look.cobalt)
    script = None
    try:
        from campus_kit import system_font
        script = system_font('Brush Script.ttf', 'segoesc.ttf')
    except Exception:
        script = kit.bold
    lettering(group, 'Since 1962', side, 7.0, .06, .62, 2.9, .46, look.cyan, script)
    wall.finish()
    x = -34.4
    lamp(x, 3.4, 55.4, 26, 9, 'e8f0ff')
    lamp(x, 3.2, 49.6, 14, 8, 'ffe7c4')
    tools.wall_line(kit, tools.fence, [(-36.3, 62.4), (-43, 63.0), (-90, 69.4), (-146, 76.0), (-196.8, 80.6)], height=2.5, fence=True)


def gift_shop(group, look, tools):
    """Gift shop cột xanh đậm, mái phẳng vươn xa, trong sáng đèn và vào được (ảnh 114202, 114824, 114825)."""
    kit = look.kit
    t = Turned(-46.4, 33.6, math.radians(38))
    mesh = Mesh('Gift shop HCM-UTE', group)
    W, D = 10.4, 7.2
    b = lambda *a: t.box(mesh, *a)
    b(-W / 2, W / 2, -D / 2, D / 2, 0, .16, look.white)
    b(-W / 2, W / 2, -D / 2, D / 2, .16, .18, look.decor.whitetile)
    b(-W / 2 - 1.7, W / 2 + 1.7, -D / 2 - 1.5, D / 2 + 1.9, 3.35, 3.40, look.eave)
    b(-W / 2 - 1.75, W / 2 + 1.75, -D / 2 - 1.55, D / 2 + 1.95, 3.40, 3.62, look.crown)
    b(-W / 2, W / 2, -D / 2, D / 2 - .4, 3.62, 4.75, look.crown)
    b(-W / 2 - 1.7, W / 2 + 1.7, -D / 2 - 1.5, D / 2 + 1.9, 3.62, 3.65, kit.mint)
    b(-W / 2 - .1, W / 2 + .1, -D / 2 - .1, D / 2 - .3, 4.75, 4.86, kit.mint)
    for k in range(7):
        b(-W / 2 - .05, W / 2 + .05, -D / 2 - .05, D / 2 - .35, 3.70 + k * .155, 3.76 + k * .155, kit.steel)
    badge(mesh, t, -4.1, D / 2 - .27, 4.22, .84, look.decor.logo)
    t.text(group, 'GIFT SHOP - HCM UTE', 0, D / 2 - .28, 4.22, 6.4, .50, kit.letter, kit.bold)
    for u in (-W / 2, W / 2):
        for v in (-D / 2, D / 2 + 1.3):
            b(u - .19, u + .19, v - .19, v + .19, 0, 3.36, look.navy)
            t.block(u - .19, u + .19, v - .19, v + .19)
    b(-W / 2, W / 2, D / 2 - .06, D / 2 + .1, 3.0, 3.35, look.navy)
    # Tường sau và hông trái trắng, chữ GIFT; ba mặt còn lại kính viền đỏ, chừa cửa ở giữa mặt trước.
    b(-W / 2, W / 2, -D / 2 - .1, -D / 2 + .1, 0, 3.36, look.offwhite)
    b(-W / 2 - .1, -W / 2 + .1, -D / 2, D / 2, 0, 3.36, look.offwhite)
    b(-W / 2 - .13, -W / 2 + .13, -D / 2, D / 2, 0, .42, look.navy)
    b(-W / 2 - .12, -W / 2 - .08, -1.0, 1.2, 1.3, 2.5, kit.glass)
    t.block(-W / 2, W / 2, -D / 2 - .1, -D / 2 + .1)
    t.block(-W / 2 - .1, -W / 2 + .1, -D / 2, D / 2)
    left = Turned(*t.at(-W / 2 - .1, 0), t.yaw - math.pi / 2)
    left.text(group, 'GIFT SHOP', 0, .03, .92, 2.8, .52, look.navy, kit.bold)
    for u0, u1 in ((-W / 2, -1.1), (1.1, W / 2)):
        b(u0, u1, D / 2 - .03, D / 2 + .03, .30, 3.0, look.pane)
        for h in (.18, 2.94):
            b(u0, u1, D / 2 - .06, D / 2 + .06, h, h + .12, look.redtrim)
        t.block(u0, u1, D / 2 - .06, D / 2 + .06)
    b(W / 2 - .03, W / 2 + .03, -D / 2, D / 2, .30, 3.0, look.pane)
    for h in (.18, 2.94):
        b(W / 2 - .06, W / 2 + .06, -D / 2, D / 2, h, h + .12, look.redtrim)
    t.block(W / 2 - .06, W / 2 + .06, -D / 2, D / 2)
    b(-1.7, 1.7, D / 2, D / 2 + .75, 0, .10, look.black)
    # Kệ áo, tủ quà, quầy tính tiền.
    m = look.decor
    for k, u in enumerate((-3.6, -1.2, 1.2, 3.6)):
        b(u - .95, u + .95, -D / 2 + .12, -D / 2 + .55, .18, 2.5, m.pale)
        back = -D / 2 + .55
        for row, h in enumerate((.65, 1.15, 1.65, 2.10)):
            b(u - .92, u + .92, back - .05, back + .30, h - .03, h, m.oak)
            for q in range(5):
                a, cloth = u - .72 + q * .36, [m.azure, m.white, m.red, m.navy, m.sky][(q * 2 + k + row) % 5]
                emblem = m.navy if cloth is m.white else m.white
                if row == 0:  # chồng áo gấp
                    for s in range(4):
                        fold = [m.azure, m.white, m.navy][(s + q) % 3]
                        b(a - .13, a + .13, back + .02, back + .27, h + s * .055, h + s * .055 + .045, fold)
                elif row == 3:  # nón lưỡi trai
                    b(a - .085, a + .085, back + .02, back + .19, h, h + .10, cloth)
                    b(a - .06, a + .06, back + .04, back + .17, h + .10, h + .125, cloth)
                    b(a - .08, a + .08, back + .19, back + .28, h + .01, h + .025, cloth)
                    badge(mesh, t, a, back + .194, h + .056, .07, m.logo)
                elif (q + k) % 3 == 2:  # ly sứ và bình nước
                    for s in (-.08, .02, .11):
                        tall = .20 if s > .1 else .095
                        b(a + s - .036, a + s + .036, back + .10, back + .172, h, h + tall, cloth if s > .1 else m.white)
                        b(a + s - .037, a + s + .037, back + .099, back + .173, h + tall * .35, h + tall * .6, m.azure if cloth is m.white else emblem if s > .1 else cloth)
                else:  # áo dựng mặt trước: thân, hai tay, cổ, phù hiệu ngực
                    b(a - .085, a + .085, back + .02, back + .05, h, h + .29, cloth)
                    for s in (-1, 1):
                        b(a + s * .135 - .05, a + s * .135 + .05, back + .02, back + .045, h + .17, h + .28, cloth)
                    b(a - .035, a + .035, back + .05, back + .054, h + .255, h + .29, emblem)
                    badge(mesh, t, a, back + .054, h + .185, .085, m.logo)
    t.block(-W / 2, W / 2, -D / 2, -D / 2 + .6, 0, 2.5)
    for u, v in ((-2.7, .4), (2.6, .6)):  # giá treo áo
        b(u - .7, u + .7, v - .03, v + .03, 1.62, 1.66, m.chrome)
        for s in (-.7, .7):
            b(u + s - .02, u + s + .02, v - .25, v + .25, .18, .22, m.chrome)
            b(u + s - .02, u + s + .02, v - .02, v + .02, .18, 1.66, m.chrome)
        for q in range(8):
            a = u - .56 + q * .16
            cloth = [m.azure, m.white, m.navy, m.azure][q % 4]
            b(a - .022, a + .022, v - .19, v + .19, .92, 1.52, cloth)
            for s in (-1, 1):
                b(a - .018, a + .018, v + s * .245 - .055, v + s * .245 + .055, 1.27, 1.50, cloth)
            b(a - .012, a + .012, v - .20, v + .20, 1.52, 1.545, m.oak)
            b(a - .004, a + .004, v - .004, v + .004, 1.54, 1.64, m.chrome)
        t.block(u - .7, u + .7, v - .25, v + .25, 0, 1.7)
    b(-4.7, -3.9, 1.0, 3.0, .18, 1.15, m.white)
    b(-4.75, -3.85, .95, 3.05, 1.15, 1.20, m.granite)
    t.block(-4.7, -3.9, 1.0, 3.0, 0, 1.2)
    for u in (-3, 0, 3):
        for v in (-1.6, 1.4):
            x, z = t.at(u, v)
            mesh.tube([(x, -z, 3.34), (x, -z, 3.30)], .16, kit.tube, 12)
    x, z = t.at(-1.5, 0)
    lamp(x, 2.7, z, 26, 9, 'f4f7ff')
    x, z = t.at(3, D / 2 + 1)
    lamp(x, 2.9, z, 14, 8, 'ffe9c8')
    mesh.finish()
    level(-52.4, -40.4, 28.0, 39.4, .05)
    # Bàn ghế đá trắng trước tiệm, hoa giấy.
    for x, z, a in ((-39.4, 38.6, .7), (-37.0, 40.4, .7), (-54.6, 39.4, .3)):
        place('ghe-trang', x, z, a, 1, .55)
    for x, z in ((-52.6, 41.2), (-50.6, 41.8), (-35.6, 41.6), (-54.8, 28.0)):
        place('chau-giay', x, z, x, 1.25, .35)
    views['gift-shop'] = [-38.2, 1.74, 38.8, .95, .03]


def shops(group, look, tools):
    """Dãy hàng quán giữa cổng và sân bóng: mái xanh bạc hà, bảng hiệu đủ màu, bàn dù ngoài hiên."""
    kit, pick = look.kit, random.Random(24)
    mesh = Mesh('Dãy hàng quán trước cổng', group)
    x0, x1, z0, z1, top = -10.4, 74.0, 26.6, 35.6, 4.1
    span(mesh, x0, x1, z0, z1, 0, top, look.white)
    solid(x0, x1, z0, z1)
    span(mesh, x0 - .8, x1 + .8, z0 - 1.0, z1 + 1.4, top, top + .16, kit.zinc)
    quad = [(x0 - .8, z1 + 1.4, top + .2), (x1 + .8, z1 + 1.4, top + .2), (x1 + .8, z0 - 1.0, top + 1.5), (x0 - .8, z0 - 1.0, top + 1.5)]
    sheet(mesh, quad, look.decor_rib)
    span(mesh, x0 - .8, x1 + .8, z0 - 1.05, z0 - .95, top + .1, top + 1.5, kit.zinc)
    for x in (x0 - .75, x1 + .75):
        for a, b, c, d in ((z0 - 1, z1 + 1.4, .2, 1.5),):
            pts = [(x, b, top + .1), (x, a, top + .1), (x, a, top + d), (x, b, top + c)]
            sheet(mesh, pts, kit.zinc)
            sheet(mesh, pts[::-1], kit.zinc)
    for a, b, c, d in ((26.4, 26.8, z0 - 1.2, z1 + 1.6), (38.2, 38.6, z0 - 1.2, z1 + 1.6), (26.4, 38.6, z0 - 1.25, z0 - .85), (26.4, 38.6, z1 + 1.2, z1 + 1.6)):
        span(mesh, a, b, c, d, top + (1.45 if c < z0 - 1 and d < z0 else .1), top + 1.75, look.bluefascia)  # khung xanh khoang giữa
    names = ['TIỆN LỢI 24 GIỜ', 'PHOTOCOPY - IN ẤN', 'TRÀ SỮA', 'NHÀ SÁCH SINH VIÊN', 'CƠM TRƯA', 'CÀ PHÊ MANG ĐI', 'SỬA MÁY TÍNH', 'BÁNH MÌ - XÔI', 'MẮT KÍNH', 'ĐỒ DÙNG KỸ THUẬT', 'ĂN VẶT', 'SIM - THẺ']
    south, north = Side((x0, x1, z0, z1), 'S'), Side((x0, x1, z0, z1), 'N')
    from campus_kit import lettering
    wide = (x1 - x0) / len(names)
    for k, name in enumerate(names):
        a, b = k * wide, (k + 1) * wide
        tint = look.fascias[(k * 2 + k // 5) % 5]
        south.box(mesh, a + .04, b - .04, 0, .85, 2.95, 4.05, tint)
        lettering(group, name, south, (a + b) / 2, .87, 3.5, wide * .78, .52, kit.letter, kit.bold)
        opened = k in (0, 2, 5, 7)
        u = a + .35
        if opened:
            south.box(mesh, u, b - .35, .01, .05, .35, 2.8, kit.room[k % 2])
            south.box(mesh, u, b - .35, .10, .12, .35, 2.8, look.pane)
            for j in range(4):
                p = u + (b - .7 - a) * j / 3
                south.box(mesh, p - .04, p + .04, .05, .16, 0, 2.86, kit.frame)
            for j in range(3):
                p = u + 1.2 + j * 1.7
                south.box(mesh, p - .5, p + .5, .055, .075, .5, 1.3 + pick.uniform(0, .9), kit.frame)
            x, z = south.at((a + b) / 2, 2.0)
            lamp(x, 2.7, z, 26, 10, 'ffe3b8' if k % 2 else 'e6f1ff')
        else:
            tools.shutter(kit, mesh, south, (a + b) / 2, wide - .9, 2.55, look.shutter if k % 3 else None)
        north.box(mesh, north.length - b + .1, north.length - a - .1, 0, .35, 3.2, 4.0, look.fascias[(k * 3 + 1) % 5] if k % 3 else kit.white)
        tools.shutter(kit, mesh, north, north.length - (a + b) / 2, wide - 1.2, 2.5, look.shutter)
    # Tường gạch cam đầu dãy, nối với chốt cổng.
    span(mesh, -13.4, -10.4, 43.6, 44.2, 0, 3.2, look.brick)
    span(mesh, -11.0, -10.4, 35.6, 44.2, 0, 3.2, look.brick)
    span(mesh, -10.9, -10.4, 26.0, 36.0, 0, 3.2, look.brick)
    span(mesh, -11.1, -10.3, 35.6, 44.3, 3.2, 3.34, look.cream)
    solid(-13.4, -10.4, 43.6, 44.2)
    solid(-11.0, -10.4, 35.6, 44.2)
    span(mesh, x0, x1, z1, 41.4, -.05, .05, look.pinktile)
    paved.append([x0, x1, z1, 41.4])
    for k, x in enumerate((3.5, 11.5, 27.0, 40.5, 47.0)):
        z = 38.8 + (k % 2) * .9
        tint = look.parasol if k % 2 else look.sunshade
        mesh.tube([(x, -z, .05), (x, -z, 2.7)], .03, kit.white, 6)
        for j in range(8):
            a, b = j * math.tau / 8, (j + 1) * math.tau / 8
            mesh.add([(x, -z, 2.75), (x + 1.5 * math.cos(a), -z + 1.5 * math.sin(a), 2.25), (x + 1.5 * math.cos(b), -z + 1.5 * math.sin(b), 2.25)], [(0, 1, 2)], tint)
        mesh.tube([(x, -z, .76), (x, -z, .80)], .42, kit.white, 14)
        mesh.tube([(x, -z, .05), (x, -z, .76)], [.22, .05], kit.steel, 8)
        solid(x - .4, x + .4, z - .4, z + .4, 0, .8)
        for j in range(3):
            a = j * math.tau / 3 + k
            props.setdefault('ghe-nhua', []).append([round(x + .85 * math.cos(a), 2), round(z + .85 * math.sin(a), 2), round(-a, 2), 1, .05])
    for x in np.arange(17, 24.5, .75):
        place(f'xm{int(x * 4) % 3}', x, 39.6 + pick.uniform(-.1, .1), math.pi / 2 + pick.uniform(-.1, .1), 1)
    solid(16.5, 24.6, 38.7, 40.5, 0, 1.0)
    for x in np.arange(54, 70, .8):
        if pick.random() < .8:
            place(f'xm{int(x * 5) % 3}', x, 38.6 + pick.uniform(-.1, .1), math.pi / 2 + pick.uniform(-.1, .1), 1)
    solid(53.5, 70.2, 37.7, 39.5, 0, 1.0)
    for x in (32, 50):
        place('bang', x, 40.6, x, .85, .28)
    mesh.finish()


def coach(group, look, x, z, yaw, mirror=False):
    """Xe buýt xanh đỗ trước cổng."""
    kit = look.kit
    t = Turned(x, z, yaw)
    mesh = Mesh('Xe buýt xanh', group)
    b = lambda *a: t.box(mesh, *a)
    b(-5.6, 5.6, -1.22, 1.22, .38, 3.05, look.bus)
    b(-5.4, 5.4, -1.10, 1.10, 3.05, 3.22, kit.white)
    b(-5.2, 5.3, -1.24, 1.24, 1.55, 2.60, look.busglass)
    b(5.55, 5.63, -1.08, 1.08, 1.30, 2.75, look.busglass)
    b(-5.63, -5.55, -.95, .95, 1.75, 2.65, look.busglass)
    b(-5.6, 5.6, -1.235, 1.235, 1.02, 1.14, kit.white)
    for u in (-3.6, 3.4):
        for v in (-1.0, 1.0):
            p, q = t.at(u, v - .16), t.at(u, v + .26 * (1 if v > 0 else -1) + (.16 if v < 0 else 0))
            mesh.tube([(p[0], -p[1], .48), (q[0], -q[1], .48)], .48, kit.frame, 14)
    for v in (-.85, .85):
        b(5.6, 5.66, v - .18, v + .18, .75, .95, kit.zinc)
        b(-5.66, -5.6, v - .10, v + .10, .80, 1.25, kit.red)
    t.block(-5.6, 5.6, -1.2, 1.2, 0, 3.2)
    mesh.finish()


def street(group, look, tools):
    """Sân nhựa trước cổng và đường Võ Văn Ngân có dải phân cách."""
    kit, pick = look.kit, random.Random(62)
    mesh, marks = Mesh('Sân nhựa trước cổng và đường Võ Văn Ngân', group), Mesh('Vạch đường Võ Văn Ngân', group)
    north = STREET_N
    south = [(x, z + 32) for x, z in north]
    ribbon(mesh, south, north, .004, look.asphalt)
    for q in ((-31.4, 58, 46.4, 66), (-13.4, 160, 41.4, 47.6), (-31.4, -13.4, 41.0, 46.5), (58, 160, 47.6, 48.0)):
        span(mesh, *q, -.05, .002, look.asphalt)
        paved.append(list(q))
    span(mesh, -36.05, -31.4, 46.3, 65.4, -.05, .06, look.slate)
    span(mesh, -31.5, -31.3, 47.4, 65.4, -.05, .15, kit.kerb)
    paved.append([-36, -31.4, 46.3, 65])
    # Vỉa hè đá dọc tường rào phía tây và vỉa hè bên kia đường.
    for (xa, za), (xb, zb) in zip(north[2:], north[3:]):
        for t0 in range(4):
            a, b = t0 / 4, (t0 + 1) / 4
            p, q = (xa + (xb - xa) * a, za + (zb - za) * a), (xa + (xb - xa) * b, za + (zb - za) * b)
            sheet(mesh, [(p[0], p[1], .06), (p[0], p[1] - 3.1, .06), (q[0], q[1] - 3.1, .06), (q[0], q[1], .06)], look.slate)
    curb(mesh, north[2:], kit.kerb)
    far = [(x, z + 3.4) for x, z in south]
    ribbon(mesh, far, south, .06, look.slate)
    # Dải cây giữa sân trước hàng quán và đường lớn.
    span(mesh, 45, 160, 48.2, 57.6, -.05, .10, kit.lawn)
    for z in (48.2, 57.6):
        span(mesh, 45, 160, z - .1, z + .1, 0, .17, kit.kerb)
    span(mesh, 44.9, 45.1, 48.2, 57.6, 0, .17, kit.kerb)
    for x in np.arange(49, 158, 7.4):
        for z in (50.6, 55.4):
            place('bang' if pick.random() < .6 else 'dau', x + pick.uniform(-1, 1), z, x, pick.uniform(.8, 1.05), .28)
    # Vạch làn và dải phân cách thấp.
    middle = [(x, z + 16) for x, z in north]
    for x, z, a in along(middle, 2.4):
        if not (-34 < x < 30):
            mesh.box((x, -z, .28), (2.42, .36, .56), kit.zinc, angle=a)
            solid(x - 1.2, x + 1.2, z - .4, z + .4, 0, .75)
            mesh.box((x, -z, .66), (2.42, .05, .05), kit.steel, angle=a)
    for shift in (8, 24):
        for x, z, a in along([(x, z + shift) for x, z in north], 7.0):
            marks.box((x, -z, .010), (3.0, .13, .010), kit.paint, angle=a)
    for shift in (.6, 31.4):
        for x, z, a in along([(x, z + shift) for x, z in north], 4.0):
            if shift > 1 or x < -38 or x > 45:
                marks.box((x, -z, .010), (4.02, .13, .010), kit.paint, angle=a)
    for k in range(20):  # vạch băng qua đường trước cổng
        z = 66.6 + k * 1.5
        span(marks, -34.4, -31.0, z, z + .7, .006, .015, kit.paint)
    solid(-62, 240, 93.6, 97)
    paved.append([-60, 148, 66, 91])
    for (xa, za), (xb, zb) in zip(south[2:], south[3:]):
        for t0 in range(12):
            t1 = (t0 + .5) / 12
            x, z = xa + (xb - xa) * t1, za + (zb - za) * t1
            solid(x - 6.5, x + 6.5, z + 2, z + 5)
    for x, yaw in ((-72, 0), (150, 0)):  # rào chắn hai đầu đoạn đường đi bộ được
        z0 = float(np.interp(x, [p[0] for p in north[::-1]], [p[1] for p in north[::-1]])) - (3.4 if x < 0 else 17)
        for z in np.arange(z0 + 1.2, z0 + (39 if x < 0 else 53), 2.6):
            span(mesh, x - .22, x + .22, z - 1.15, z + 1.15, 0, .55, kit.zinc)
            for k in range(4):
                span(mesh, x - .235, x + .235, z - 1.15 + k * .6, z - .85 + k * .6, .16, .42, kit.red)
            span(mesh, x - .04, x + .04, z - 1.1, z + 1.1, .95, 1.10, kit.red if int(z) % 2 else kit.zinc)
        solid(x - .3, x + .3, z0 - .2, 99)
        lamp(x + (1 if x < 0 else -1), 1.5, 78, 9, 8, 'ff5a2a')
    for x, z, yaw, k in ((-52, 88.4, .13, 5), (18, 82, 0, 1), (64, 66, math.pi, 3), (92, 83, 0, 2), (112, 65.6, math.pi, 0), (6, 52.6, .2, 4), (22, 53.0, .1, 5)):
        place(f'xe{k}', x, z, yaw, 1)
        solid(x - 2.2, x + 2.2, z - 1.1, z + 1.1, 0, 1.5)
    mesh.finish(noShadow=True)
    marks.finish(noShadow=True)
    coach(group, look, 36, 52.2, math.pi)
    coach(group, look, -14, 72.6, math.pi - .1)
    for x in (-20, 4, 28):
        tools.street_lamp(x, 63.4, math.pi / 2, 70, 21)
    for x in (56, 84, 112, 140):
        tools.street_lamp(x, 58.4, -math.pi / 2, 62, 19)
    for x, z in ((-52, 66.4), (-30, 98), (10, 91.6), (50, 91.6), (100, 91.6)):
        tools.street_lamp(x, z, -math.pi / 2 if z < 80 else math.pi / 2, 62, 20)


def west_side(group, look, tools):
    """Bên kia đường hông A2: quán cà phê hai tầng, căn tin mái bạt xanh ngọc, hàng phượng tán rộng, rào công trường."""
    from campus_kit import lettering
    kit, pick = look.kit, random.Random(38)
    mesh = Mesh('Quán cà phê, căn tin và vỉa hè phía tây', group)
    span(mesh, -74.4, -64.4, -103, -42.6, -.05, .05, look.slate)
    paved.append([-74.4, -64.4, -103, -42.6])
    curb(mesh, [(-64.35, -32.0), (-64.35, -103)], kit.kerb, lambda x, z: -50.5 < z < -46 or -88 < z < -84)
    span(mesh, -74.4, -64.4, -42.6, -32.2, -.05, .048, look.slate)
    paved.append([-74.4, -64.4, -42.6, -32.2])
    # Quán cà phê: khung trắng, dải bảng hiệu xanh rồi đỏ.
    rect = (-91.4, -75.2, -71.0, -43.0)
    x0, x1, z0, z1 = rect
    solid(*rect)
    span(mesh, *rect, 0, 7.9, look.white)
    span(mesh, x0 - .6, x1 + .9, z0 - .6, z1 + .6, 7.9, 8.25, look.white)
    span(mesh, x0 - .2, x1 + .3, z0 - .2, z1 + .2, 8.25, 8.32, kit.rust)
    east, south, north = Side(rect, 'E'), Side(rect, 'S'), Side(rect, 'N')
    for side in (east, south, north):
        L = side.length
        n = round(L / 4.0)
        split = L * .52 if side is east else L
        side.box(mesh, 0, split, .0, 1.5, 3.35, 4.35, look.bluefascia)
        if split < L:
            side.box(mesh, split, L, .0, 1.5, 3.35, 4.35, look.fascias[3])
        for k in range(n + 1):
            u = L * k / n
            side.box(mesh, max(0, u - .22), min(L, u + .22), 0, .42, 0, 7.9, look.white)
        for k in range(n):
            u = L * (k + .5) / n
            w = L / n - .7
            side.box(mesh, u - w / 2, u + w / 2, .02, .05, .15, 3.2, kit.room[0] if side is east and k in (0, 1, 2, 5) else kit.glass)
            side.box(mesh, u - w / 2, u + w / 2, .07, .09, .15, 3.2, look.pane)
            for j in range(4):
                p = u - w / 2 + w * j / 3
                side.box(mesh, p - .03, p + .03, .05, .13, .1, 3.25, kit.frame)
            tools.window(kit, mesh, side, u, 5.25, w - .3, 1.75, lit=.25, mullions=3)
            for j in range(5):
                side.box(mesh, u - w / 2, u + w / 2, .30, .38, 7.15 + j * .13, 7.20 + j * .13, look.white)
    lettering(group, 'CÀ PHÊ GÓC PHỐ', east, east.length * .24, 1.53, 3.85, 6.6, .55, kit.letter, kit.bold)
    lettering(group, 'CÀ PHÊ GÓC PHỐ', south, south.length * .5, 1.53, 3.85, 7.0, .55, kit.letter, kit.bold)
    lettering(group, 'CỬA HÀNG TIỆN ÍCH SINH VIÊN', east, east.length * .76, 1.53, 3.85, 10.6, .52, kit.gold, kit.bold)
    for z in (-47, -53.5, -66):
        lamp(-73.4, 2.9, z, 26, 10, 'ffd9a0')
    # Căn tin tầng trệt mở, mái bạt xanh ngọc.
    rect = (-91.4, -76.6, -100.5, -79.0)
    x0, x1, z0, z1 = rect
    span(mesh, x0, x1, z0, z1, 3.5, 7.4, look.white)
    span(mesh, x0 - .4, x1 + .8, z0 - .4, z1 + .4, 7.4, 7.7, kit.mint)
    span(mesh, x0, x1, z0, z1, -.05, .06, look.decor.lighttile)
    span(mesh, x0, x0 + .3, z0, z1, 0, 3.5, look.white)
    solid(x0, x0 + .3, z0, z1)
    paved.append([x0 + .5, x1, z0, z1])
    side = Side(rect, 'E')
    for k in range(6):
        u = side.length * k / 5
        side.box(mesh, max(0, u - .2), min(side.length, u + .2), -.4, 0, 0, 3.5, look.white)
        side.block(max(0, u - .2), min(side.length, u + .2), -.4, 0)
        if k < 5:
            tools.window(kit, mesh, side, u + side.length / 10, 4.6, side.length / 5 - .9, 1.7, lit=.2, mullions=3)
    for q in ((0, side.length, 3.45),):
        a, b = side.at(q[0], 0), side.at(q[1], 0)
        c, d = side.at(q[0], 2.5), side.at(q[1], 2.5)
        pts = [(a[0], a[1], 3.45), (c[0], c[1], 2.75), (d[0], d[1], 2.75), (b[0], b[1], 3.45)]
        sheet(mesh, pts, look.awning)
        for k in range(6):
            p = side.at(side.length * k / 5 * .98 + .2, 2.45)
            mesh.tube([(p[0], -p[1], 0), (p[0], -p[1], 2.76)], .035, kit.steel, 6)
            solid(p[0] - .06, p[0] + .06, p[1] - .06, p[1] + .06)
        side.box(mesh, 0, side.length, 2.46, 2.50, 2.42, 2.78, look.awning)
    lettering(group, 'CĂN TIN SINH VIÊN', side, side.length / 2, .03, 4.05, 7.5, .55, look.navy, kit.bold)
    for i in range(3):
        for j in range(5):
            x, z = -88 + i * 3.7, -98 + j * 4.1
            props.setdefault('ban-doc', []).append([x, z, 0, 1, .06])
            solid(x - .9, x + .9, z - .45, z + .45, 0, .8)
            for a in (-.5, .5):
                for s in (-1, 1):
                    props.setdefault('ghe-nhua', []).append([round(x + a, 2), round(z + s * .72, 2), 0 if s > 0 else 3.14, 1, .06])
    span(mesh, x0 + .35, x0 + 1.1, z0 + 2, z1 - 2, .06, 1.1, look.decor.white)
    solid(x0, x0 + 1.1, z0 + 2, z1 - 2, 0, 1.2)
    for z in (-96, -89.6, -83):
        span(mesh, -84.6, -83.4, z - .08, z + .08, 3.40, 3.48, kit.tube)
        lamp(-84, 3.0, z, 20, 9, 'e9f4ff')
    # Bàn dù và xe máy trên vỉa hè.
    for k, z in enumerate((-46.8, -51.4, -56.4, -62.8, -67.6)):
        x = -72.6
        tint = look.parasol if k % 2 else look.sunshade
        mesh.tube([(x, -z, .05), (x, -z, 2.6)], .03, kit.white, 6)
        for j in range(8):
            a, b = j * math.tau / 8, (j + 1) * math.tau / 8
            mesh.add([(x, -z, 2.65), (x + 1.3 * math.cos(a), -z + 1.3 * math.sin(a), 2.2), (x + 1.3 * math.cos(b), -z + 1.3 * math.sin(b), 2.2)], [(0, 1, 2)], tint)
        mesh.tube([(x, -z, .70), (x, -z, .74)], .40, look.brown, 12)
        solid(x - .35, x + .35, z - .35, z + .35, 0, .75)
        for a in (.6, 2.7, 4.6):
            props.setdefault('ghe-nhua', []).append([round(x + .8 * math.cos(a), 2), round(z + .8 * math.sin(a), 2), round(-a, 2), 1, .05])
    for z in np.arange(-77.5, -72, .75):
        place(f'xm{int(-z * 4) % 3}', -70.4, z, pick.uniform(-.1, .1), 1)
    solid(-71.4, -69.4, -78, -71.8, 0, 1.0)
    # Hàng phượng tán rộng.
    for x, z, s in ((-68.4, -45.4, 1.0), (-68.2, -58.6, 1.12), (-68.4, -69.0, 1.0), (-68.3, -81.6, 1.08), (-68.5, -93.8, 1.05)):
        tree_box(mesh, look, x, z)
        place('phuong', x, z, z, s, .6)
    for z, k in ((-55.0, 3), (-60.6, 6), (-66.0, 2), (-72.6, 0), (-78.4, 4)):
        place(f'xe{k}', -63.2, z, math.pi / 2 if z > -65 else -math.pi / 2, 1)
        solid(-64.2, -62.2, z - 2.2, z + 2.2, 0, 1.5)
    # Rào tôn xanh trắng của công trường, nhà cũ có trạm ăng ten phía sau.
    for z in np.arange(-118.0, -102.4, 2.6):
        span(mesh, -72.8, -72.66, z, z + 2.55, 0, 2.6, look.hoarding)
        span(mesh, -72.65, -72.63, z + .3, z + 2.2, 1.2, 1.5, kit.white)
        span(mesh, -72.65, -72.63, z + .3, z + 1.6, .8, .9, kit.white)
    solid(-73, -72.5, -118.0, -101.6)
    solid(-92, -73, -103.6, -102.4)
    span(mesh, -92, -73, -103.0, -102.8, 0, 2.6, look.hoarding)
    solid(-92.6, -91.4, -112, -20)
    span(mesh, -92.2, -91.9, -112, -31.8, 0, 2.6, look.white)
    span(mesh, -91.4, -76, -118, -106, 0, 10.5, look.white)
    for k in range(3):
        for j in range(4):
            tools.window(kit, mesh, Side((-91.4, -76, -118, -106), 'E'), 1.8 + j * 2.8, 1.4 + k * 3.2, 1.5, 1.4, lit=.3)
    mast = (-85, 112)
    for a in (0, 2.09, 4.19):
        mesh.tube([(mast[0] + .8 * math.cos(a), mast[1] + .8 * math.sin(a), 10.5), (mast[0] + .25 * math.cos(a), mast[1] + .25 * math.sin(a), 22)], .06, kit.zinc, 5)
        mesh.box((mast[0] + .7 * math.cos(a), mast[1] + .7 * math.sin(a), 20.6), (.28, .28, 2.0), kit.white, angle=a)
    for h in np.arange(11.5, 21, 1.6):
        mesh.tube([(mast[0] + .6 * math.cos(a), mast[1] + .6 * math.sin(a), h) for a in (0, 2.09, 4.19, 6.28)], .03, kit.zinc, 4)
    mesh.finish()
    for z in (-52, -74, -97):
        tools.street_lamp(-65.2, z, 0, 50, 16)


def trees_by_gate(group, look, tools):
    """Cây lớn quanh cổng và quảng trường trong cổng."""
    mesh = Mesh('Ô gốc cây quanh cổng', group)
    for x, z, kind, s in ((-34.6, 38.2, 'phuong', 1.15), (-30.6, 30.6, 'dau', 1.05), (-37.8, 27.6, 'bang', 1.0), (-14.2, 38.8, 'bang', .95), (-13.6, 30.2, 'dau', 1.1), (-44.0, 24.6, 'dau', 1.2)):
        tree_box(mesh, look, x, z)
        place(kind, x, z, x, s, .5 if kind == 'phuong' else .3)
    mesh.finish()
    pick = random.Random(9)
    for x, z in tools.scatter(-118, -40, 44.5, 60, 7.2):
        if z < 58 + (-43 - x) * .1:
            place(pick.choice(['bang', 'bang', 'dau', 'bui-tron']), x, z, x, pick.uniform(.8, 1.1), .3)
    for x, z in tools.scatter(-73, -57, 24, 44, 6.5):
        if abs(x - float(np.interp(z, [13, 24, 40, 61], [-72, -66, -63, -60.5]))) > 2.2:
            place(pick.choice(['bang', 'dau']), x, z, x, pick.uniform(.8, 1.1), .3)
    for x, z in ((-41, 47.5), (-41.5, 52), (-44.5, 56), (-40.0, 58.5)):
        place('hoa-hong', x, z, x, 1.25)
    tools.garden_lamp(-40.5, 26.2)
    tools.garden_lamp(-52.6, 43.6)
    tools.street_lamp(-32.6, 25.0, math.pi / 5)
    tools.street_lamp(-16.8, 40.6, math.pi)


def build(group, kit, tools):
    look = Look(kit)
    look.decor = Decor(kit)
    wings.build(group, look.decor)
    look.decor_rib = look.decor.ribx if hasattr(look.decor, 'ribx') else kit.mint
    tools.fence = Mesh('Tường rào phía Võ Văn Ngân', group)
    centre, west, east = avenue(group, look, tools)
    garden(group, look, tools, centre, west, east)
    park(group, look, tools, centre, west)
    gate(group, look, tools)
    gift_shop(group, look, tools)
    shops(group, look, tools)
    street(group, look, tools)
    west_side(group, look, tools)
    trees_by_gate(group, look, tools)
    tools.fence.finish()
    views.update({
        'cong': [-24.6, 1.69, 61.0, .05, .10], 'sau-cong': [-24.8, 1.69, 36.0, .55, .08], 'tuong-ute': [-29.5, 1.75, 60.0, 1.1, .05],
        'toa-nha': [0, 1.69, -12.6, 0, .24], 'cong-vien': [edge_at(offset(centre, -HALF - 7.4), 5.0), 1.74, 5.0, .75, .02],
        'hanh-chinh': [-59.6, 1.69, -31.0, -.42, .12], 'quan-ca-phe': [-66.6, 1.74, -49.8, 1.45, .05], 'can-tin': [-73.6, 1.74, -88.2, 1.45, .0],
        'duong-truoc': [-50.8, 1.69, -39.6, -1.45, .07], 'san-a2': [-14.6, wings.BASE + 1.69, -66.2, math.pi / 2, .05], 'san-a4': [14.6, wings.BASE + 1.69, -66.2, -math.pi / 2, .05],
        'hang-quan': [-4.0, 1.69, 47.5, -1.2, .03]})
    return group
