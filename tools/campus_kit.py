"""Trợ giúp và vật liệu dùng chung của các script dựng khuôn viên.

Tọa độ viết theo game: x sang đông, z sang nam, h là cao độ (mét). Các danh sách
`colliders`, `floors`, `lamps`, `views`, `props`, `paved` được ghi ra JSON của phần đang dựng.
"""
import math
import random
import sys
from contextlib import contextmanager
from pathlib import Path

import bpy
from mathutils import Matrix

sys.dont_write_bytecode = True
from campus_mesh import collection, surface, tiled
from campus_parts import TALL, principled

rng = random.Random(20261)
colliders, floors, lamps, views = [], [], [], {}
props = {}
paved = []  # mặt đường và lối lát [x0, x1, z0, z1], dùng để tìm đường đi
classes = []  # phòng đi vào được [mã, loại, tòa nhà, tầng, x, y, z, yaw, pitch, đèn sáng]
sounds = []  # nguồn âm {type, position, half}
lifts = []  # thang máy [{name, stops: [{label, title, doors}]}], xem campus_lifts.py
pits = []  # chỗ đào xuống dưới mặt đất [x0, x1, z0, z1, đáy]
seats = []  # chỗ ngồi không phải vật đặt lặp [x, sàn, z, hướng nhìn, cao mặt ghế]


# ---------- Trợ giúp hình học ----------

def solid(x0, x1, z0, z1, bottom=0.0, top=TALL):
    colliders.append([round(v, 3) for v in (min(x0, x1), max(x0, x1), min(z0, z1), max(z0, z1), bottom, top)])


def level(x0, x1, z0, z1, start, end=None, across=False):
    """Sàn hoặc dốc. Dốc dọc đi từ z lớn (start) về z nhỏ (end), dốc ngang từ x nhỏ sang x lớn."""
    floors.append([round(v, 3) for v in (x0, x1, z0, z1, start, start if end is None else end)] + [int(across)])


def span(mesh, x0, x1, z0, z1, h0, h1, mat):
    mesh.span(((min(x0, x1), max(x0, x1)), (-max(z0, z1), -min(z0, z1)), (h0, h1)), mat)


@contextmanager
def moved(group, dx, dz):
    """Dời mọi thứ dựng bên trong khối `with`: lưới, vật cản, sàn, đèn, điểm nhìn, vật đặt lặp."""
    before = set(group.objects)
    marks = [len(colliders), len(floors), len(lamps), len(shells), len(paved), len(classes), len(passes)]
    spots = {kind: len(found) for kind, found in props.items()}
    seen = dict(views)
    yield
    for ob in set(group.objects) - before:
        ob.matrix_world = Matrix.Translation((dx, -dz, 0)) @ ob.matrix_world
    for found, mark in zip((colliders, floors, shells, paved), (marks[0], marks[1], marks[3], marks[4])):
        for box in found[mark:]:
            box[0], box[1], box[2], box[3] = (round(v, 3) for v in (box[0] + dx, box[1] + dx, box[2] + dz, box[3] + dz))
    for entry in lamps[marks[2]:]:
        entry[0], entry[2] = round(entry[0] + dx, 2), round(entry[2] + dz, 2)
    for entry in classes[marks[5]:]:
        entry[4], entry[6] = round(entry[4] + dx, 2), round(entry[6] + dz, 2)
    for line in passes[marks[6]:]:
        for point in line:
            point[0], point[2] = round(point[0] + dx, 3), round(point[2] + dz, 3)
    for kind, found in props.items():
        for spot in found[spots.get(kind, 0):]:
            spot[0], spot[1] = round(spot[0] + dx, 2), round(spot[1] + dz, 2)
    for key, view in views.items():
        if seen.get(key) is not view:
            views[key] = [round(view[0] + dx, 2), view[1], round(view[2] + dz, 2), *view[3:]]


def sheet(mesh, points, mat):
    mesh.sheet([(x, -z, h) for x, z, h in points], mat)


def place(kind, x, z, yaw=0.0, scale=1.0, block=None):
    props.setdefault(kind, []).append([round(x, 2), round(z, 2), round(yaw, 3), round(scale, 3)])
    if block:
        solid(x - block, x + block, z - block, z + block)


def lamp(x, h, z, power, reach, tint='ffd29a'):
    lamps.append([round(x, 2), round(h, 2), round(z, 2), power, reach, tint])


class Side:
    """Một mặt đứng: u từ trái sang phải khi đứng ngoài nhìn vào, v hướng ra ngoài."""
    def __init__(self, rect, face):
        self.x0, self.x1, self.z0, self.z1 = rect
        self.face = face
        self.length = (self.x1 - self.x0) if face in 'SN' else (self.z1 - self.z0)
        self.yaw = {'S': 0, 'E': math.pi / 2, 'N': math.pi, 'W': -math.pi / 2}[face]

    def at(self, u, v):
        return {'S': (self.x0 + u, self.z1 + v), 'N': (self.x1 - u, self.z0 - v),
                'E': (self.x1 + v, self.z1 - u), 'W': (self.x0 - v, self.z0 + u)}[self.face]

    def box(self, mesh, u0, u1, v0, v1, h0, h1, mat):
        (a, b), (c, d) = self.at(u0, v0), self.at(u1, v1)
        span(mesh, a, c, b, d, h0, h1, mat)

    def block(self, u0, u1, v0, v1, bottom=0.0, top=TALL):
        (a, b), (c, d) = self.at(u0, v0), self.at(u1, v1)
        solid(a, c, b, d, bottom, top)


def badge(mesh, side, u, v, h, size, mat):
    """Logo trường (vật liệu `Decor.logo`) áp lên một mặt đứng, tâm tại (u, h)."""
    s = size / 2
    points = [(*side.at(u + a * s, v), h + b * s) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    mesh.add([(x, -z, y) for x, z, y in points], [(0, 1, 2, 3)], mat, uv=[((0, 0), (1, 0), (1, 1), (0, 1))])


def system_font(mac, windows):
    for path in (Path('/System/Library/Fonts/Supplemental') / mac, Path('C:/Windows/Fonts') / windows):
        if path.exists():
            return bpy.data.fonts.load(str(path))
    raise FileNotFoundError(f'Không tìm thấy font {mac} hoặc {windows}')


def lettering(group, words, side, u, v, h, width, height, mat, font):
    """Chữ biển hiệu ít lưới, luôn vừa khung width × height."""
    shape = bpy.data.curves.new(words, 'FONT')
    shape.body, shape.font = words, font
    shape.align_x, shape.align_y = 'CENTER', 'CENTER'
    shape.resolution_u = 2
    shape.extrude = .012
    ob = bpy.data.objects.new(words, shape)
    group.objects.link(ob)
    bpy.context.view_layer.update()
    scale = min(width / max(ob.dimensions.x, .01), height / max(ob.dimensions.y, .01))
    shape.extrude = .012 / scale
    x, z = side.at(u, v)
    ob.location = (x, -z, h)
    ob.rotation_euler = (math.pi / 2, 0, side.yaw)
    ob.scale = (scale,) * 3
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    result = bpy.data.objects.new('Chữ · ' + words[:30], mesh)
    mesh.materials.clear()
    mesh.materials.append(mat)
    result.matrix_world = ob.matrix_world
    group.objects.link(result)
    bpy.data.objects.remove(ob, do_unlink=True)
    result['noShadow'] = True
    return result


def emissive(name, color, strength, base=None):
    mat = surface(name, base or tuple(c * .4 for c in color), .4)
    node = principled(mat)
    node.inputs['Emission Color'].default_value = (*color, 1)
    node.inputs['Emission Strength'].default_value = strength
    return mat


sealed = []  # tòa nhà kín [x0, x1, z0, z1, đáy, đỉnh]: đứng bên trong thì không thấy tầng khác
passes = []  # tim cửa và tim thang [[x, cao độ, z], …]: lối hẹp hơn ô lưới của bộ tìm đường
shells = []  # hộp phòng [x0, x1, z0, z1, sàn, trần] để vẽ góc tối; trần 0 nghĩa là mái dốc


def start(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    return collection('Khuôn viên · ' + name)


class Kit:
    """Vật liệu dùng chung. Tạo khi cần vì mỗi lượt chạy bắt đầu bằng cảnh trống."""
    def __init__(self):
        self.asphalt = tiled('Nhựa đường khuôn viên', (.30, .305, .312), 'asphalt', 4.6)
        self.lawn = tiled('Cỏ khuôn viên', (.262, .335, .165), 'lawn', 5.2)
        self.litter = tiled('Đất rừng nhiều lá khô', (.345, .285, .175), 'soil', 4.1)
        self.paver = tiled('Gạch vỉa hè khuôn viên', (.60, .575, .53), 'paving', 1.6)
        self.slate = tiled('Đá xám lối vườn hoa', (.355, .372, .378), 'granite', 1.9)
        self.concrete = tiled('Bê tông cũ sân trống', (.545, .53, .49), 'concrete', 5.4)
        self.plaster = tiled('Vôi kem ám nước mưa', (.80, .765, .675), 'paint', 3.4)
        self.white = tiled('Sơn trắng ngả xám', (.79, .80, .79), 'paint', 3.4)
        self.peach = tiled('Sơn cam đào nhà F1', (.80, .56, .43), 'paint', 3.6)
        self.brick = tiled('Gạch cam trần khuôn viên', (.66, .345, .22), 'brick', 1.7, size=512)
        self.kerb = surface('Bó vỉa sơn trắng', (.62, .62, .59), .8)
        self.yellow = surface('Vạch vàng tim đường', (.80, .55, .10), .7)
        self.paint = surface('Vạch sơn trắng', (.72, .73, .70), .7)
        self.frame = surface('Khung nhôm nâu đen', (.055, .052, .05), .42, metal=.4)
        self.steel = surface('Thép mạ xám', (.42, .45, .45), .4, metal=.6)
        self.dark = surface('Khoảng tối trong nhà', (.018, .022, .026), .8)
        self.glass = surface('Kính tối phản sáng', (.028, .062, .074), .12, metal=.35)
        self.teal = surface('Kính xanh két nhà F1', (.012, .128, .15), .10, metal=.45)
        self.mint = surface('Tôn mái xanh ngọc', (.30, .53, .46), .48, metal=.3)
        self.blue = surface('Tôn mái xanh dương', (.07, .24, .50), .46, metal=.3)
        self.rust = surface('Tôn mái đỏ gỉ', (.30, .11, .07), .7, metal=.2)
        self.zinc = surface('Tôn mái trắng xám', (.58, .62, .63), .5, metal=.3)
        self.fabric = surface('Bạt căng trắng', (.80, .81, .78), .75, double=True)
        self.sign = surface('Nền biển xanh trường', (.02, .10, .36), .5)
        self.gold = emissive('Chữ biển vàng ấm', (1.0, .70, .28), .9)
        self.letter = emissive('Chữ biển trắng sáng', (.92, .96, 1.0), .75)
        self.warm = emissive('Bóng đèn vàng', (1.0, .72, .38), 5.0)
        self.tube = emissive('Đèn tuýp lạnh', (.78, .92, 1.0), 3.6)
        self.room = [emissive('Phòng còn sáng · vàng', (1.0, .60, .24), 1.1), emissive('Phòng còn sáng · lạnh', (.60, .84, 1.0), .85)]
        for mat in self.room:
            mat['litWindow'] = True
        self.red = surface('Sơn đỏ cảnh báo', (.52, .035, .025), .5)
        self.bold = system_font('Arial Bold.ttf', 'arialbd.ttf')

    def pane(self, chance, normal=None):
        if rng.random() < chance:
            return self.room[0 if rng.random() < .65 else 1]
        return normal or self.glass


def window(kit, mesh, side, u, h, w, tall, *, lit=.07, mullions=1, transom=True, pane=None, sill=True, bars=False):
    """Cửa sổ có khung nổi, đố dọc, đố ngang và bậu cửa."""
    a, b, t = u - w / 2, u + w / 2, .055
    side.box(mesh, a, b, -.02, .02, h, h + tall, kit.pane(lit, pane))
    for u0, u1, h0, h1 in [(a - t, a, h - t, h + tall + t), (b, b + t, h - t, h + tall + t),
                           (a, b, h - t, h), (a, b, h + tall, h + tall + t)]:
        side.box(mesh, u0, u1, -.01, .075, h0, h1, kit.frame)
    for i in range(1, mullions + 1):
        c = a + (b - a) * i / (mullions + 1)
        side.box(mesh, c - .022, c + .022, 0, .06, h, h + tall, kit.frame)
    if transom:
        side.box(mesh, a, b, 0, .055, h + tall * .68, h + tall * .68 + .04, kit.frame)
    if sill:
        side.box(mesh, a - .13, b + .13, 0, .17, h - .13, h - t, kit.plaster)
    if bars:
        for i in range(1, int(w / .22)):
            side.box(mesh, a + i * .22 - .008, a + i * .22 + .008, .09, .106, h, h + tall, kit.steel)


def door(kit, mesh, side, u, w=1.5, tall=2.35, base=0.0, glazed=True):
    side.box(mesh, u - w / 2 - .09, u + w / 2 + .09, 0, .10, base, base + tall + .10, kit.frame)
    side.box(mesh, u - w / 2, u + w / 2, .04, .115, base + .04, base + tall, kit.glass if glazed else kit.red)
    side.box(mesh, u - .02, u + .02, .10, .13, base, base + tall, kit.steel)
    side.box(mesh, u + .08, u + .11, .11, .17, base + .85, base + 1.35, kit.steel)


def shutter(kit, mesh, side, u, w, tall, mat=None):
    """Cửa cuốn nhiều nan ngang."""
    side.box(mesh, u - w / 2 - .14, u + w / 2 + .14, 0, .16, 0, tall + .32, kit.steel)
    for i in range(int(tall / .16)):
        side.box(mesh, u - w / 2, u + w / 2, .10, .185 + (i % 2) * .018, i * .16, i * .16 + .15, mat or kit.zinc)


def aircon(kit, mesh, side, u, h):
    side.box(mesh, u - .42, u + .42, .10, .44, h, h + .62, kit.white)
    side.box(mesh, u - .30, u + .16, .44, .45, h + .08, h + .54, kit.dark)
    for a in (-.33, .33):
        side.box(mesh, u + a - .02, u + a + .02, 0, .46, h - .05, h, kit.steel)


def gable(mesh, rect, eave, rise, mat, wall, *, along='x', over=.7, ribs=True, seam=None):
    """Mái hai dốc có sóng tôn, diềm và tường đầu hồi."""
    x0, x1, z0, z1 = rect
    a0, a1, b0, b1 = (x0, x1, z0, z1) if along == 'x' else (z0, z1, x0, x1)
    mid = (b0 + b1) / 2
    drop = rise * over / ((b1 - b0) / 2)
    P = (lambda a, b, h: (a, b, h)) if along == 'x' else (lambda a, b, h: (b, a, h))
    for b, sign in ((b0, -1), (b1, 1)):
        edge = b + sign * over
        quad = [P(a0 - over, edge, eave - drop), P(a1 + over, edge, eave - drop), P(a1 + over, mid, eave + rise), P(a0 - over, mid, eave + rise)]
        for layer in (0, .09):
            corners = [(x, z, h + layer) for x, z, h in quad]
            flip = (sign > 0) == (along == 'x')
            top = layer > 0
            sheet(mesh, corners if flip == top else corners[::-1], mat)
        if ribs:
            count = int((a1 - a0 + 2 * over) / 1.15)
            for i in range(count + 1):
                a = a0 - over + i * (a1 - a0 + 2 * over) / count
                p, q = P(a, edge, eave - drop + .10), P(a, mid, eave + rise + .10)
                mesh.tube([(p[0], -p[1], p[2]), (q[0], -q[1], q[2])], .028, seam or mat, 4)
    for a, sign in ((a0, -1), (a1, 1)):
        tri = [P(a, b0, eave), P(a, b1, eave), P(a, mid, eave + rise)]
        flip = (sign > 0) == (along == 'x')
        sheet(mesh, tri if not flip else tri[::-1], wall)
    p, q = P(a0 - over, mid, eave + rise + .12), P(a1 + over, mid, eave + rise + .12)
    mesh.tube([(p[0], -p[1], p[2]), (q[0], -q[1], q[2])], .11, seam or mat, 6)


def hip(mesh, rect, eave, rise, mat, over=.8):
    x0, x1, z0, z1 = rect[0] - over, rect[1] + over, rect[2] - over, rect[3] + over
    run = min(x1 - x0, z1 - z0) / 2
    if x1 - x0 >= z1 - z0:
        a, b = (x0 + run, (z0 + z1) / 2), (x1 - run, (z0 + z1) / 2)
        faces = [[(x0, z1), (x1, z1), b, a], [(x1, z0), (x0, z0), a, b], [(x0, z0), (x0, z1), a], [(x1, z1), (x1, z0), b]]
    else:
        a, b = ((x0 + x1) / 2, z0 + run), ((x0 + x1) / 2, z1 - run)
        faces = [[(x0, z0), (x0, z1), b, a], [(x1, z1), (x1, z0), a, b], [(x1, z0), (x0, z0), a], [(x0, z1), (x1, z1), b]]
    for face in faces:
        sheet(mesh, [(x, z, eave + rise if (x, z) in (a, b) else eave) for x, z in face], mat)
    sheet(mesh, [(x0, z0, eave), (x1, z0, eave), (x1, z1, eave), (x0, z1, eave)], mat)
