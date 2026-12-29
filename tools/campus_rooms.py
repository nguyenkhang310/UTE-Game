"""Nội thất vào được: lớp học một kiểu, xưởng thực tập, phòng thí nghiệm, thư viện.

Lớp học chép theo ảnh chụp Khu A (bảng xanh ba tấm có màn hình giữa, bàn đôi vân gỗ sáng,
ghế nhựa xanh khung trắng, trần thả ô 60). Xưởng và phòng thực hành chép theo các phòng
tương ứng trong tour VR360 của trường. Tên trường trên biển dùng tên hiện tại.

Trục phòng: đứng nhìn về mặt chính (`front`), u sang phải, v lùi về cuối phòng, h từ mặt sàn.
"""
import math
import random
from pathlib import Path

import bpy
import numpy as np

from campus_furniture import FOOT, Paint
from campus_kit import Side, colliders, emissive, lamps, lettering, level, moved, props, shells, solid, span, views
from campus_mesh import Mesh, noise, packed_image, surface, tiled

ROOT = Path(__file__).resolve().parent.parent
TURN = {'N': 0.0, 'E': -math.pi / 2, 'S': math.pi, 'W': math.pi / 2}
WALL_TURN = {'F': 0.0, 'R': -math.pi / 2, 'B': math.pi, 'L': math.pi / 2}


def pattern(name, base, metres, roughness, *, cols=2, rows=None, seam=(.5, .5, .5), width=.012, vary=.03, cloud=.05, grain=.02, size=512, stagger=False, stripes=None):
    """Ảnh gạch, trần thả hoặc tôn sóng tự sinh, lặp liền mép."""
    rows = rows or cols
    y, x = np.mgrid[:size, :size] / size
    value = noise(size, 7, 7) * cloud + noise(size, 90, 80) * grain
    rgb = np.array(base) + value[:, :, None]
    if stripes:
        axis = x if stripes[0] == 'u' else y
        wave = np.abs(((axis * stripes[1]) % 1) - .5) * 2
        shade = np.clip((wave - .18) / .16, 0, 1) - np.clip((wave - .80) / .12, 0, 1) * .55
        rgb = rgb * (.62 + .42 * shade)[:, :, None]
    else:
        row = np.floor(y * rows).astype(int)
        shift = (row % 2) * .5 if stagger else 0
        column = np.floor(x * cols + shift).astype(int) % cols
        tone = np.random.default_rng(len(name)).uniform(-vary, vary, (rows, cols))
        rgb = rgb + tone[row % rows, column][:, :, None]
        edge = np.minimum(np.abs((x * cols + shift) % 1 - .5) * -metres / cols + metres / cols / 2, np.abs(y * rows % 1 - .5) * -metres / rows + metres / rows / 2)
        line = np.clip(1 - (edge - width * .3) / (width * .5), 0, 1)[:, :, None]
        rgb = rgb * (1 - line) + np.array(seam) * line
    return surface(name, tuple(max(0, c) ** 2.2 for c in base), roughness, image=packed_image(name, rgb), metres=metres)


def limewash(name, base):
    """Tường sơn trong phòng: phẳng, chỉ loang rất nhẹ."""
    value = noise(512, 5, 4) * .030 + noise(512, 17, 13) * .016 + noise(512, 120, 110) * .010
    return surface(name, tuple(c ** 2.2 for c in base), .85, image=packed_image(name, np.array(base) + value[:, :, None]), metres=3.0)


def herring(name, base, dark, metres):
    """Thảm xương cá: thanh dài gấp bốn bề rộng, khe đen."""
    n, size = 4, 512
    y, x = np.mgrid[:size, :size] / size * 2 * n
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    k = (i - j) % (2 * n)
    flat = k < n
    along = np.where(flat, k + x % 1, (2 * n - 1 - k) + y % 1)
    across = np.where(flat, y % 1, x % 1)
    gap = (across < .14) | (across > .86) | (along < .14) | (along > n - .14)
    tone = np.where(flat, .0, -.055) + noise(size, 110, 110) * .10
    rgb = np.where(gap[:, :, None], np.array(dark), np.array(base) + tone[:, :, None])
    return surface(name, tuple(c ** 2.2 for c in base), .95, image=packed_image(name, rgb), metres=metres)


class Decor(Paint):
    """Vật liệu của phòng, thêm vào bảng màu đồ đạc."""
    def __init__(self, kit):
        super().__init__()
        self.kit = kit
        self.tile = pattern('Gạch bóng kem 60', (.775, .745, .675), 1.2, .28, seam=(.60, .565, .50), width=.008, vary=.018)
        self.whitetile = pattern('Gạch trắng vân mây', (.83, .83, .82), 1.2, .28, seam=(.62, .62, .62), width=.008, vary=.02, cloud=.09)
        self.lighttile = pattern('Gạch sáng xưởng chiết rót', (.68, .655, .615), 1.2, .34, seam=(.54, .52, .48), width=.008, vary=.03, cloud=.08)
        self.greytile = pattern('Gạch xám xưởng in', (.53, .54, .55), .8, .35, seam=(.34, .35, .36), width=.008, vary=.025)
        self.terra = pattern('Gạch tàu xưởng cơ khí', (.69, .44, .245), 1.2, .55, cols=4, seam=(.42, .26, .15), width=.012, vary=.055, cloud=.13)
        self.walltile = pattern('Gạch men trắng ốp tường', (.80, .825, .835), 1.2, .3, cols=4, rows=5, seam=(.60, .62, .64), width=.008, vary=.02)
        self.ceiling = pattern('Trần thả ô 60', (.80, .80, .79), 1.2, .9, seam=(.62, .62, .61), width=.026, vary=.012, grain=.05)
        self.roofx = pattern('Tôn sóng trần · ngang', (.60, .575, .53), 1.8, .6, stripes=('u', 9), cloud=.10)
        self.roofz = pattern('Tôn sóng trần · dọc', (.60, .575, .53), 1.8, .6, stripes=('v', 9), cloud=.10)
        self.silver = pattern('Tôn trần bạc', (.66, .67, .69), 1.5, .5, stripes=('u', 10), cloud=.04)
        self.sheet = pattern('Vách tôn xám', (.60, .61, .61), 1.8, .6, stripes=('u', 9), cloud=.08)
        self.checker = pattern('Gạch trắng chấm đen', (.84, .84, .83), 1.0, .3, cols=3, seam=(.66, .66, .66), width=.006, vary=.01)
        self.herring = herring('Thảm xương cá', (.46, .47, .49), (.10, .105, .115), .84)
        self.carpet = pattern('Thảm xám', (.27, .28, .30), 1.0, .95, cols=1, seam=(.24, .25, .27), width=.004, grain=.10)
        self.planks = pattern('Ván sàn đỏ nâu', (.42, .185, .125), 1.8, .35, cols=1, rows=12, seam=(.20, .08, .05), width=.006, vary=.05, cloud=.12, stagger=True)
        self.panel = pattern('Vách ván vàng mật', (.70, .48, .24), 1.8, .5, cols=3, rows=2, seam=(.33, .20, .09), width=.02, vary=.04, cloud=.12)
        self.epoxy = tiled('Nền sơn epoxy kem', (.735, .725, .625), 'concrete', 4.2, .38)
        self.greyfloor = tiled('Nền sơn epoxy xám', (.43, .44, .44), 'concrete', 4.2, .42)
        self.polish = tiled('Nền bê tông mài', (.56, .535, .50), 'concrete', 3.4, .40)
        self.wall = limewash('Vôi kem trong phòng', (.86, .83, .765))
        self.plain = limewash('Vôi trắng trong phòng', (.86, .865, .855))
        self.bluewall = limewash('Vôi xanh nhạt trong phòng', (.68, .775, .87))
        self.lilac = limewash('Vôi xám tím trong phòng', (.745, .745, .79))
        self.threshold = tiled('Đá mài ngưỡng cửa', (.50, .49, .47), 'concrete', 1.2, .5)
        self.glass = surface('Kính trong cửa sổ', (.035, .055, .062), .12, opacity=.24, double=True)
        self.frost = surface('Kính mờ vách ngăn', (.55, .60, .61), .5, opacity=.80, double=True)
        self.led = emissive('Tấm đèn LED trần', (.90, .95, 1.0), 1.5)
        self.tube = emissive('Đèn tuýp trong nhà', (.88, .95, 1.0), 2.5)
        self.off = surface('Đèn trần tắt', (.40, .41, .41), .5)
        self.spot = emissive('Đèn âm trần', (1.0, .90, .76), 2.2)
        self.tv = emissive('Màn hình đang mở', (.42, .60, .85), .55)
        self.green = surface('Nội thất · sơn xanh lá máy', (.050, .190, .070), .5)
        self.sky = surface('Nội thất · xanh trời nhạt', (.26, .52, .70), .5)
        self.slate = surface('Nội thất · xám đá phiến', (.115, .150, .185), .5)
        self.greenscreen = surface('Nội thất · phông xanh', (.01, .42, .04), .75, double=True)
        self.velvet = surface('Nội thất · nhung đỏ', (.24, .008, .020), .75, double=True)
        image = bpy.data.images.load(str(ROOT / 'assets/hcmute-logo.png'))
        image.pack()
        self.logo = surface('Phù hiệu trường trên tường', (.8, .8, .8), .6, image=image, opacity=.99, double=True)
        nodes = self.logo.node_tree.nodes
        self.logo.node_tree.links.new(nodes.get('Image Texture').outputs['Alpha'], nodes.get('Principled BSDF').inputs['Alpha'])
        self.logo['leafCutout'] = True


class Wall:
    """Mặt tường trong phòng: s từ trái sang phải khi nhìn vào tường, d hướng ra giữa phòng."""
    def __init__(self, room, face):
        self.room, self.face = room, face
        self.yaw = room.yaw + WALL_TURN[face]
        self.length = room.W if face in 'FB' else room.D

    def uv(self, s, d):
        W, D = self.room.W, self.room.D
        return {'F': (s, d), 'R': (W - d, s), 'B': (W - s, D - d), 'L': (d, D - s)}[self.face]

    def at(self, s, d):
        return self.room.at(*self.uv(s, d))


class Room:
    def __init__(self, group, m, batch, rect, floor, height, front='N'):
        self.group, self.m, self.kit, self.batch, self.front = group, m, m.kit, batch, front
        self.x0, self.x1, self.z0, self.z1 = rect
        self.floor_at, self.H = floor, height
        self.yaw = TURN[front]
        self.W, self.D = (self.x1 - self.x0, self.z1 - self.z0) if front in 'NS' else (self.z1 - self.z0, self.x1 - self.x0)
        self.mesh = Mesh(f'Phòng · {batch}', group)
        self.rng = random.Random(f'{batch}{rect}')

    def at(self, u, v):
        return {'N': (self.x0 + u, self.z0 + v), 'S': (self.x1 - u, self.z1 - v), 'E': (self.x1 - v, self.z0 + u), 'W': (self.x0 + v, self.z1 - u)}[self.front]

    def b(self, u0, u1, v0, v1, h0, h1, mat, block=False):
        (a, b), (c, d) = self.at(u0, v0), self.at(u1, v1)
        f = self.floor_at
        span(self.mesh, a, c, b, d, f + h0, f + h1, mat)
        if block:
            solid(a, c, b, d, round(f + h0, 3), round(f + h1, 3))

    def block(self, u0, u1, v0, v1, h0=0, h1=2.4):
        (a, b), (c, d) = self.at(u0, v0), self.at(u1, v1)
        solid(a, c, b, d, self.floor_at + h0, self.floor_at + h1)

    def t(self, points, radius, mat, sides=6):
        out = []
        for u, v, h in points:
            x, z = self.at(u, v)
            out.append((x, -z, self.floor_at + h))
        self.mesh.tube(out, radius, mat, sides)

    def poly(self, points, mat, both=True, uv=None):
        out = []
        for u, v, h in points:
            x, z = self.at(u, v)
            out.append((x, -z, self.floor_at + h))
        self.mesh.add(out, [tuple(range(len(out)))], mat, uv=uv and [uv])
        if both:
            self.mesh.add(out[::-1], [tuple(range(len(out)))], mat, uv=uv and [uv[::-1]])

    def on(self, face, s0, s1, h0, h1, d0, d1, mat, block=False):
        wall = Wall(self, face)
        (a, b), (c, d) = wall.uv(s0, d0), wall.uv(s1, d1)
        self.b(a, c, b, d, h0, h1, mat, block)

    def shape(self, face, points, d, mat):
        """Hình phẳng dán tường, điểm (s, h)."""
        wall = Wall(self, face)
        self.poly([(*wall.uv(s, d), h) for s, h in points], mat)

    def disc(self, face, s, h, r, d, mat, n=24, inner=0):
        ring = [(math.cos(k * math.tau / n), math.sin(k * math.tau / n)) for k in range(n)]
        if not inner:
            self.shape(face, [(s + r * a, h + r * b) for a, b in ring], d, mat)
            return
        for (a, b), (c, e) in zip(ring, ring[1:] + ring[:1]):
            self.shape(face, [(s + r * a, h + r * b), (s + r * c, h + r * e), (s + inner * c, h + inner * e), (s + inner * a, h + inner * b)], d, mat)

    def picture(self, face, s, h, width, height, mat, d=.02):
        wall = Wall(self, face)
        pts = [(*wall.uv(a, d), c) for a, c in ((s - width / 2, h - height / 2), (s + width / 2, h - height / 2), (s + width / 2, h + height / 2), (s - width / 2, h + height / 2))]
        self.poly(pts, mat, both=False, uv=((0, 0), (1, 0), (1, 1), (0, 1)))

    def text(self, words, face, s, h, width, height, mat, d=.025, font=None):
        ob = lettering(self.group, words, Wall(self, face), s, d, self.floor_at + h, width, height, mat, font or self.kit.bold)
        ob['room'] = self.batch

    def put(self, kind, u, v, turn=0.0, h=0.0, scale=1.0, block=True):
        x, z = self.at(u, v)
        yaw = self.yaw + turn
        props.setdefault(kind, []).append([round(x, 2), round(z, 2), round(yaw, 3), round(scale, 3), round(self.floor_at + h, 3)])
        foot = FOOT.get(kind)
        if block and foot:
            u0, u1, v0, v1, top = foot
            spots = [(x + a * math.cos(yaw) + b * math.sin(yaw), z - a * math.sin(yaw) + b * math.cos(yaw)) for a in (u0, u1) for b in (v0, v1)]
            solid(min(p[0] for p in spots), max(p[0] for p in spots), min(p[1] for p in spots), max(p[1] for p in spots), self.floor_at + h, self.floor_at + h + top)

    def lamp(self, u, v, power=16, reach=10, tint='f8f6ef', h=None):
        x, z = self.at(u, v)
        # Đèn thật đặt thấp hơn trần để trần và tường nhận sáng đều, máng đèn phía trên chỉ phát quang.
        lamps.append([round(x, 2), round(self.floor_at + (h or self.H) * .74, 2), round(z, 2), power, reach, tint, 1])

    def view(self, key, u, v, turn=0.0, pitch=-.03):
        x, z = self.at(u, v)
        views[key] = [round(x, 2), round(self.floor_at + 1.69, 2), round(z, 2), round(self.yaw + turn, 3), pitch]

    def ground(self, mat, walk=True):
        self.b(0, self.W, 0, self.D, -.03, .002, mat)
        if walk:
            level(self.x0, self.x1, self.z0, self.z1, self.floor_at)
            shells.append([round(v, 3) for v in (self.x0, self.x1, self.z0, self.z1, self.floor_at, 0)])

    def top(self, mat, h=None):
        h = h or self.H
        if shells and shells[-1][:2] == [round(self.x0, 3), round(self.x1, 3)]:
            shells[-1][5] = round(self.floor_at + h, 3)
        self.b(0, self.W, 0, self.D, h, h + .02, mat)

    def line(self, u0, u1, v0, v1, mat, h=.006):
        self.b(u0, u1, v0, v1, .002, h, mat)

    def tubes(self, spots, on=True, along='v', h=None, hang=0.0, length=1.2):
        """Máng đèn tuýp đôi; `hang` là chiều dài dây treo."""
        h = (h or self.H) - hang
        for u, v in spots:
            a, b = (.09, length / 2) if along == 'v' else (length / 2, .09)
            self.b(u - a, u + a, v - b, v + b, h - .05, h - .012, self.m.white)
            for s in (-1, 1):
                c = s * .045
                if along == 'v':
                    self.b(u + c - .016, u + c + .016, v - b + .03, v + b - .03, h - .082, h - .05, self.m.tube if on else self.m.off)
                else:
                    self.b(u - a + .03, u + a - .03, v + c - .016, v + c + .016, h - .082, h - .05, self.m.tube if on else self.m.off)
            if hang > .1:
                for s in (-1, 1):
                    du, dv = (0, s * b * .8) if along == 'v' else (s * a * .8, 0)
                    self.t([(u + du, v + dv, h - .012), (u + du, v + dv, h + hang)], .006, self.m.iron, 3)

    def panels(self, cols, rows, on=True):
        """Tấm LED 60×60 trên trần thả."""
        for i in range(cols):
            for j in range(rows):
                u, v = self.W * (i + .5) / cols, self.D * (j + .5) / rows
                self.b(u - .30, u + .30, v - .30, v + .30, self.H - .012, self.H + .01, self.m.led if on else self.m.off)
                self.b(u - .315, u + .315, v - .315, v + .315, self.H - .006, self.H + .008, self.m.white)

    def cassette(self, u, v):
        m, h = self.m, self.H
        self.b(u - .47, u + .47, v - .47, v + .47, h - .045, h, m.white)
        self.b(u - .23, u + .23, v - .23, v + .23, h - .055, h - .045, m.pale)
        for s in (-1, 1):
            self.b(u - .32, u + .32, v + s * .36 - .035, v + s * .36 + .035, h - .058, h - .045, m.black)
            self.b(u + s * .36 - .035, u + s * .36 + .035, v - .32, v + .32, h - .058, h - .045, m.black)

    def splitac(self, face, s, h=2.35):
        self.on(face, s - .45, s + .45, h, h + .30, .0, .21, self.m.white)
        self.on(face, s - .42, s + .42, h + .015, h + .06, .20, .215, self.m.black)

    def poster(self, face, s, h, width, height, ground=None, seed=0, frame=None):
        m = self.m
        ground = ground or m.paper
        self.on(face, s - width / 2, s + width / 2, h - height / 2, h + height / 2, 0, .012, ground)
        if frame:
            e = .035
            for a, b, c, d in ((-e, width + e, -e, 0), (-e, width + e, height, height + e), (-e, 0, 0, height), (width, width + e, 0, height)):
                self.on(face, s - width / 2 + a, s - width / 2 + b, h - height / 2 + c, h - height / 2 + d, 0, .03, frame)
        pick = random.Random(seed * 31 + int(s * 100))
        dark = [m.ink, m.azure, m.red, m.iron] if ground is not m.azure else [m.white, m.paper, m.white, m.sky]
        self.on(face, s - width * .40, s + width * .40, h + height * .36, h + height * .42, .012, .015, dark[0])
        for k in range(5):
            w, t = width * pick.uniform(.10, .20), height * pick.uniform(.07, .15)
            a, c = s + width * pick.uniform(-.30, .30), h + height * pick.uniform(-.34, .24)
            self.on(face, a - w, a + w, c - t, c + t, .012, .0135 + k * .0006, pick.choice(dark) if k % 2 else m.sky)
        for k in range(7):
            c = h - height * .40 + k * height * .035
            self.on(face, s - width * .40, s - width * .40 + width * pick.uniform(.2, .7), c, c + height * .010, .0165, .0175, dark[3])

    def fan(self, u, v):
        self.put('quat-tran', u, v, self.rng.uniform(0, 2), self.H, block=False)

    def done(self):
        ob = self.mesh.finish(room=self.batch, noShadow=True)
        return ob


# ---------- Tường có cửa và cửa sổ thật ----------

def openwall(mesh, m, side, height, openings, outside, inside, *, thick=.24, base=0.0, skirt=None, blocks=True, frame=None, start=0.0, end=None, tall=None):
    """Tường dày chừa ô cửa. Mỗi ô là (u0, u1, h0, h1, loại); loại 'cua' đi qua được.

    `tall` là (đáy, đỉnh) của vật cản khi tường nằm ở tầng trên; bỏ trống thì chặn suốt chiều cao.
    """
    end = side.length if end is None else end
    frame = frame or m.kit.frame
    half = thick / 2
    def wall(u0, u1, h0, h1):
        if u1 - u0 > .004 and h1 - h0 > .004:
            side.box(mesh, u0, u1, -half, 0, h0, h1, outside)
            side.box(mesh, u0, u1, -thick, -half, h0, h1, inside)
    cursor = start
    for u0, u1, h0, h1, kind in sorted(openings):
        wall(cursor, u0, base, height)
        wall(u0, u1, base, h0)
        wall(u0, u1, h1, height)
        cursor = u1
        t = .05
        for a, b, c, d in ((u0, u0 + t, h0, h1), (u1 - t, u1, h0, h1), (u0, u1, h1 - t, h1)) + (() if kind == 'cua' else ((u0, u1, h0, h0 + t),)):
            side.box(mesh, a, b, -half - .06, -half + .06, c, d, frame)
        if kind == 'cua':
            continue
        side.box(mesh, u0, u1, -half - .004, -half + .004, h0, h1, m.glass)
        if kind == 'song':  # song sắt trắng ô vuông như xưởng Diesel
            for i in range(1, int((u1 - u0) / .16)):
                side.box(mesh, u0 + i * .16 - .007, u0 + i * .16 + .007, -thick + .02, -thick + .034, h0, h1, m.white)
            for i in range(1, int((h1 - h0) / .32)):
                side.box(mesh, u0, u1, -thick + .018, -thick + .032, h0 + i * .32 - .007, h0 + i * .32 + .007, m.white)
        else:
            n = max(1, round((u1 - u0) / 1.1))
            for i in range(1, n):
                u = u0 + (u1 - u0) * i / n
                side.box(mesh, u - .025, u + .025, -half - .04, -half + .04, h0, h1, frame)
            if h1 - h0 > 1.0:
                side.box(mesh, u0, u1, -half - .035, -half + .035, h1 - .42, h1 - .38, frame)
    wall(cursor, end, base, height)
    # Va chạm: chỉ chừa cửa đi.
    if blocks:
        cursor = start
        for u0, u1, h0, h1, kind in [*sorted(o for o in openings if o[4] == 'cua'), (end, end, 0, 0, '')]:
            if u0 - cursor > .05:
                side.block(cursor, u0, -thick, 0, *(tall or (0.0, 99.0)))
            cursor = max(cursor, u1)
    if skirt:
        mat, tall, proud = skirt
        cursor = start
        for u0, u1, *_ in [*sorted(o for o in openings if o[4] == 'cua'), (end, end)]:
            if u0 - cursor > .05:
                side.box(mesh, cursor, u0, 0, proud, base, base + tall, mat)
            cursor = max(cursor, u1)


def partition(room, face, s0, s1, thick, mat, h1=None, h0=0.0, block=True):
    room.on(face, s0, s1, h0, h1 or room.H, 0, thick, mat, False)
    if block:
        wall = Wall(room, face)
        (a, b), (c, d) = wall.uv(s0, 0), wall.uv(s1, thick)
        room.block(a, c, b, d)


def sill(room, face, s, width, out=.30):
    """Ngưỡng cửa: lát kín bề dày tường và nối mặt sàn trong phòng với hành lang."""
    a, b = s - width / 2, s + width / 2
    room.on(face, a, b, -.09, .004, -out, .03, room.m.threshold)
    wall = Wall(room, face)
    (x0, z0), (x1, z1) = wall.at(a, -out - .05), wall.at(b, .12)
    level(min(x0, x1), max(x0, x1), min(z0, z1), max(z0, z1), room.floor_at)


def glassdoor(room, face, s, width=1.3, tall=2.15, swing=1.25):
    """Cửa nhôm nâu đen kính mờ, hai cánh đã mở vào trong."""
    m, wall = room.m, Wall(room, face)
    sill(room, face, s, width, .22)
    for side in (-1, 1):
        hinge, w = s + side * width / 2, width / 2 - .02
        a = math.pi / 2 - (swing - 1.25)
        tip = (hinge - side * w * math.cos(a + 0.28), .06 + w * math.sin(a + .28))
        p, q = wall.uv(hinge, .06), wall.uv(*tip)
        room.poly([(*p, .10), (*q, .10), (*q, tall - .1), (*p, tall - .1)], m.frost)
        for h0, h1 in ((.03, .12), (.95, 1.03), (tall - .10, tall - .02)):
            room.poly([(*p, h0), (*q, h0), (*q, h1), (*p, h1)], room.kit.frame)
        room.t([(*p, .03), (*p, tall - .02)], .028, room.kit.frame, 4)
        room.t([(*q, .03), (*q, tall - .02)], .028, room.kit.frame, 4)


# ---------- Lớp học ----------

def classroom(room, *, lit=True, logo_left=True, door=None, messy=.10, last=None, blank=''):
    """Một kiểu lớp duy nhất cho mọi khu, theo ảnh chụp: mặt bảng, bục, bàn đôi ghép cụm."""
    m, W, D, H, rng = room.m, room.W, room.D, room.H, room.rng
    room.ground(m.tile)
    room.top(m.ceiling)
    cols = 3 if W > 8 else 2
    room.panels(cols, max(2, round(D / 2.4)), lit)
    for v in ((D * .30, D * .72) if D > 10 else (D * .5,)):
        room.cassette(W * (.5 if cols % 2 == 0 else .335), v)
    for u, v in ((W * .25, D * .2), (W * .75, D * .55), (W * .25, D * .85)):
        room.t([(u, v, H - .012), (u, v, H)], .11, m.pale, 14)
    for f in 'FB' + blank:  # mặt trong tường đặc của nhà cũ vẫn là vôi ngoài trời, phủ lại
        room.on(f, 0, Wall(room, f).length, 0, H, 0, .006, m.wall)
    # Mặt bảng: hai tấm xanh, màn hình tương tác ở giữa, đồng hồ, phù hiệu, bục gỗ nâu.
    small = W < 5.7
    mid = W / 2 + (0 if small else (.35 if logo_left else -.35) * (W < 8))
    half = 1.85 if small else 2.15 if W < 8 else 2.6
    room.on('F', mid - half - .04, mid + half + .04, .96, 2.18, 0, .035, m.chrome)
    for a, b in ((mid - half, mid - .86), (mid + .86, mid + half)):
        room.on('F', a, b, 1.0, 2.14, .035, .05, m.board)
    room.on('F', mid - .88, mid + .88, .97, 2.17, .035, .10, m.black)
    room.on('F', mid - .83, mid + .83, 1.04, 2.11, .10, .104, m.screen)
    room.on('F', mid - half, mid + half, .93, .965, 0, .12, m.chrome)
    for s, mat in ((mid - half + .5, m.white), (mid + half - .7, m.white), (mid - .3, m.azure)):
        room.on('F', s - .05, s + .05, .965, .985, .05, .08, mat)
    room.disc('F', mid, 2.47, .17, .035, m.white)
    room.disc('F', mid, 2.47, .185, .03, m.black)
    room.on('F', mid - .008, mid + .008, 2.47, 2.59, .036, .04, m.black)
    room.shape('F', [(mid, 2.46), (mid + .08, 2.40), (mid + .085, 2.41), (mid + .005, 2.475)], .04, m.black)
    s = mid - half - .48 if logo_left else mid + half + .48
    if .35 < s < W - .35:
        room.picture('F', s, 2.10, .52, .52, m.logo)
        room.text('HCMUTE', 'F', s, 1.74, .58, .11, m.ink)
    room.b(mid - half - .1, mid + half + .1, .0, 1.05, 0, .14, m.dark, True)
    # Bàn giáo viên trắng có phù hiệu, ghế tựa xanh.
    u = .95 if logo_left else W - .95
    room.put('ban-gv', u, 1.75)
    room.picture('F', u, .48, .22, .22, m.logo, 2.03)
    room.put('ghe-tua', u + .1, 1.10, math.pi + rng.uniform(-.3, .3))
    # Dãy bàn đôi ghép cặp, lối đi giữa các cụm.
    groups = [2, 1] if small else [2] * (4 if W > 13 else cols)
    if small and door and door[0] > W / 2:
        groups.reverse()
    aisle = .95
    total = sum(groups) * 1.22
    left = (W - total - (len(groups) - 1) * aisle) / 2
    if left < .16:
        aisle = max(.7, (W - total - .32) / (len(groups) - 1))
        left = .16
    v = 3.05
    while v < (last or D - (2.1 if D > 12 else 1.5)):
        for c, pair in enumerate(groups):
            for k in range(pair):
                u = left + sum(groups[:c]) * 1.22 + c * aisle + .61 + k * 1.22
                # Cửa mở giữa phòng: bỏ cụm bàn chắn lối từ cửa vào lối đi giữa lớp.
                if door and -1.40 < v - door[1] < 1.05 and c == (0 if door[0] < W / 2 else len(groups) - 1):
                    continue
                room.put('ban', u + rng.uniform(-.01, .01), v + rng.uniform(-.02, .02), rng.uniform(-.012, .012))
                for s in (-.29, .29):
                    pushed = rng.random()
                    if pushed < messy:
                        room.put('ghe-hs', u + s + rng.uniform(-.06, .06), v + .52 + rng.uniform(.0, .10), rng.uniform(-.9, .9))
                    else:
                        room.put('ghe-hs', u + s, v + .40 + rng.uniform(-.03, .05), rng.uniform(-.07, .07))
        v += 1.17
    # Loa hộp trên tường, thùng rác, tờ giấy sót lại.
    for f, s in (('R', D * .36), ('R', D * .40), ('L', D * .62)):
        room.on(f, s - .12, s + .12, 2.18, 2.46, 0, .16, m.pale)
        room.on(f, s - .09, s + .09, 2.20, 2.44, .16, .166, m.black)
    room.t([(W - .35, .45, 0), (W - .35, .45, .34)], .13, m.azure, 12)
    for _ in range(6):
        a, c = rng.uniform(.5, W - .5), rng.uniform(1.4, D - .5)
        t = rng.uniform(0, 3)
        room.poly([(a + .10 * math.cos(t), c + .10 * math.sin(t), .008), (a - .14 * math.sin(t), c + .14 * math.cos(t), .008), (a - .10 * math.cos(t), c - .10 * math.sin(t), .008), (a + .14 * math.sin(t), c - .14 * math.cos(t), .008)], m.paper)
    if lit:
        for v in ((D * .27, D * .74) if D > 10 else (D * .5,)):
            room.lamp(W / 2, v, 14, 9.5)


# Tim các cửa (Z toàn khuôn viên) trên ba mặt hành lang Khối B, D; khớp danh sách trong build_courtyard.py.
HALL_DOORS = {
    'D': [-287.4, -278.75, -270.53, -261.05, -252.2],
    'B-ngoai': [-(y + 264) for y in (-14.9, -8.05, -.15, 14.35, 20.87, 28.05)],
    'B-san': [-(y + 264) for y in (-17.6, -10.65, -5.1, .25, 11.9, 19.0, 26.6)],
}


def hall_lining(room, face, hall, mat, depth=.02):
    """Ốp vôi mặt trong tường gạch giáp hành lang, chừa đúng dải cửa sổ và ô cửa đi của mặt ngoài."""
    middle, half = -269.2, 27.5
    H = room.H
    # Cùng quy tắc chia cửa sổ với gallery() trong build_courtyard.py; đổi bên kia thì đổi cả ở đây.
    cuts = [(z - 1.079, z + 1.079) for z in HALL_DOORS[hall]]
    passage = [] if hall == 'D' else [(-268.52 - 1.19, -268.52 + 1.19)]

    def panel(z0, z1, h0, h1):
        z0, z1 = max(z0, room.z0), min(z1, room.z1)
        if z1 - z0 < .02:
            return
        v0, v1 = (z0 - room.z0, z1 - room.z0) if room.front == 'N' else (room.z1 - z1, room.z1 - z0)
        s0, s1 = (v0, v1) if face == 'R' else (room.D - v1, room.D - v0)
        room.on(face, s0, s1, h0, h1, 0, depth, mat)

    for a, b in cuts:
        panel(a, b, 2.24, H)
    cursor = middle - half
    for a, b in [*sorted(cuts + passage), (middle + half, 0)]:
        width, centre = a - cursor, (a + cursor) / 2
        if width >= .10:
            if width < .94 or abs(centre - middle) > half - 4.6:
                panel(cursor, a, 0, H)
            else:
                glass = max(.61, width - .58) / 2 - .02
                panel(cursor, a, 0, .80)
                panel(cursor, a, 2.56, H)
                panel(cursor, centre - glass, .80, 2.56)
                panel(centre + glass, a, .80, 2.56)
        cursor = max(cursor, b)


def rooms_b(group, m):
    """Dãy B, C, D: vỏ nhà đã có cửa sổ kính trong; thêm sàn, trần, vách ngăn và đồ đạc."""
    G, H = .735, 2.90
    # Dãy D: năm lớp học dọc hành lang phía tây.
    cuts = [-296.58, -283.1, -274.6, -265.8, -256.6, -241.82]
    doors = [-287.4, -278.75, -270.53, -261.05, -252.2]
    fronts = ['N', 'S', 'S', 'S', 'N']
    lights = [1, 0, 1, 1, 0]
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
        room = Room(group, m, f'day-D-{k // 2}', (13.52, 23.46, a + (.07 if k else 0), b - (.07 if k < 4 else 0)), G, H, fronts[k])
        face = 'L' if fronts[k] == 'N' else 'R'
        v = doors[k] - room.z0 if fronts[k] == 'N' else room.z1 - doors[k]
        classroom(room, lit=bool(lights[k]), door=(0 if face == 'L' else room.W, v), logo_left=face == 'R', messy=.16, last=8.2 if k == 0 else None, blank='R' if face == 'L' else 'L')
        hall_lining(room, face, 'D', m.wall)
        steeldoor(room, face, (room.D - v) if face == 'L' else v)
        if k:
            back = 'F' if fronts[k] == 'N' else 'B'
            x0, z0 = 13.40, a - .07
            span(room.mesh, x0, 23.5, a - .07, a + .07, G - .1, G + H + .02, m.wall)
            solid(x0, 23.5, a - .07, a + .07)
        if k == 0:
            room.view('lop-d', 3.1, room.D - .75, -.24, -.09)
        room.view(f'lop-d-{k}', *((1.05, v) if face == 'L' else (room.W - 1.05, v)), -.75 if face == 'L' else .75, -.07)
        room.done()
    # Khối giữa B, nửa bắc: một lớp học sát đầu nhà.
    room = Room(group, m, 'day-B', (-13.07, -3.13, -296.45, -287.50), G, H, 'S')
    classroom(room, lit=True, door=(room.W, room.z1 + 292.05), logo_left=False)
    hall_lining(room, 'R', 'B-ngoai', m.wall, .125)
    hall_lining(room, 'L', 'B-san', m.wall, .125)
    steeldoor(room, 'R', room.z1 + 292.05)
    steeldoor(room, 'L', room.D - (room.z1 + 290.6))
    room.view('lop-b', room.W - 1.1, room.z1 + 292.05, .8, -.07)
    span(room.mesh, -13.1, -3.1, -287.50, -287.36, G - .1, G + H + .02, m.wall)
    solid(-13.1, -3.1, -287.50, -287.36)
    room.done()
    store = Room(group, m, 'day-B', (-13.07, -7.24, -282.31, -269.90), G, H, 'N')
    store.ground(m.whitetile)
    store.top(m.plain)
    for v in (2, 4.2, 6.4, 8.6):
        store.put('ke-thep' if v != 4.2 else 'tu-kinh', 3.6, v, 0)
    store.put('thung', 4.9, 11.2, .4)
    store.put('tu-say', .5, 10.6, math.pi / 2)
    store.tubes([(2.4, 3), (2.4, 9)], False)
    steeldoor(store, 'L', store.D - (-278.35 - store.z0))
    store.view('kho-hoa', 1.1, store.D - (-278.35 - store.z0), -1.9, -.07)
    span(store.mesh, -9.05, -7.2, -282.45, -282.31, G - .1, G + H, m.wall)
    solid(-9.05, -7.2, -282.45, -282.31)
    store.done()
    chemistry(group, m, G, H)
    electric(group, m, G, H)


def steeldoor(room, face, s, width=2.02, tall=2.16):
    """Cửa sắt kính khung bao như dãy B, hai cánh mở ép vào tường."""
    m, wall = room.m, Wall(room, face)
    sill(room, face, s, width + .16)
    for side in (-1, 1):
        hinge = s + side * width / 2
        w = width / 2 - .03
        a = 2.25
        tip = (hinge - side * w * math.cos(a), .05 + w * math.sin(a))
        p, q = wall.uv(hinge, .05), wall.uv(*tip)
        at = lambda k: (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)
        room.poly([(*p, .04), (*q, .04), (*q, .74), (*p, .74)], m.pale)
        room.poly([(*p, .74), (*q, .74), (*q, tall), (*p, tall)], m.glass)
        for k in (0, .25, .5, .75, 1):
            room.t([(*at(k), .03), (*at(k), tall)], .020 if k in (0, 1) else .009, m.grey, 4)
        for h in (.04, .74, 1.1, 1.46, 1.82, tall):
            room.t([(*p, h), (*q, h)], .014, m.grey, 4)


# ---------- Khối B: phòng thí nghiệm Hóa ----------

def chemistry(group, m, G, H):
    room = Room(group, m, 'day-B', (-13.07, -3.13, -261.62, -251.75), G, H, 'N')
    room.ground(m.whitetile)
    room.top(m.plain)
    for z0, z1, x0, x1 in ((-261.76, -261.62, -13.1, -7.15), (-251.75, -251.61, -9.05, -3.1)):
        span(room.mesh, x0, x1, z0, z1, G - .1, G + H, m.plain)
        solid(x0, x1, z0, z1)
    for v in (3.2, 6.6):
        room.b(0, room.W, v - .16, v + .16, H - .32, H, m.plain)
    room.tubes([(u, v) for u in (2.5, 7.5) for v in (1.6, 4.9, 8.3)], True, 'u')
    room.fan(3.6, 4.9)
    room.fan(6.6, 8.2)
    # Bảng xanh, bàn giáo viên gỗ đỏ, kệ cam, tủ hút.
    room.on('F', 2.7, 5.1, .92, 2.12, 0, .04, m.dark)
    room.on('F', 2.74, 5.06, .96, 2.08, .04, .05, m.board)
    rng = random.Random(4)
    for k in range(16):
        s, h = rng.uniform(2.85, 4.2), 1.08 + rng.randrange(10) * .09
        room.on('F', s, s + rng.uniform(.15, .7), h, h + .012, .05, .052, m.paper)
    room.put('ban-lanh-dao', 3.9, 1.35, math.pi)
    room.put('ghe-go', 3.9, .72, math.pi)
    room.put('ke-go', 1.15, .26, math.pi)
    room.poster('F', 1.2, 2.2, .8, 1.0, m.azure, 3)
    room.put('tu-lanh', .42, 2.6, -math.pi / 2)
    room.put('tu-hut', 6.5, .45, math.pi)
    room.put('tu-hut', 7.9, .45, math.pi)
    room.put('tu-say', 5.55, .42, math.pi)
    room.put('ban-hoa', 3.0, 5.3)
    room.put('ban-hoa', 5.55, 5.3)
    room.put('ban-hoa', 5.55, 8.2)
    for u, v in ((2.2, 4.25), (3.4, 4.2), (5.0, 4.25), (6.1, 4.2), (2.4, 6.3), (3.6, 6.3), (4.9, 7.1), (6.3, 7.1), (5.2, 9.25), (6.2, 9.2)):
        room.put('ghe-nhua', u, v, u)
    room.put('tu-kinh', 1.6, 9.5)
    room.put('binh-chua-chay', 9.6, 5.2, -math.pi / 2)
    room.text('NỘI QUY PHÒNG THÍ NGHIỆM', 'F', 1.2, 2.77, .9, .07, m.ink)
    room.lamp(3.2, 4.4, 15, 9)
    room.lamp(6.8, 7.4, 13, 8)
    hall_lining(room, 'L', 'B-ngoai', m.plain, .125)
    hall_lining(room, 'R', 'B-san', m.plain, .125)
    steeldoor(room, 'L', room.D - (-255.95 - room.z0))
    steeldoor(room, 'R', -258.9 - room.z0)
    steeldoor(room, 'R', -253.35 - room.z0)
    room.view('lab-hoa', 8.9, 8.45, .80, -.10)
    room.done()
    for rect in ((-13.07, -7.24, -267.15, -261.76), ):
        prep = Room(group, m, 'day-B', rect, G, H, 'W')
        prep.ground(m.whitetile)
        prep.top(m.plain)
        prep.put('ke-thep', 1.0, 3.2, math.pi / 2)
        prep.put('tu-lanh', 4.8, 5.2)
        prep.put('tu-kinh', 3.2, 5.5)
        steeldoor(prep, 'F', prep.W - (-263.85 - prep.z0))
        prep.done()
    # Phần cuối khối B không có cửa vào: vẫn có sàn và trần khi nhìn qua cửa sổ.
    for rect in ((-9.05, -7.24, -251.6, -246.55), (-13.07, -7.24, -246.5, -241.95), (-7.24, -3.13, -243.85, -241.95), (-9.05, -7.24, -287.36, -282.45)):
        rest = Room(group, m, 'day-B', rect, G, H, 'N')
        rest.ground(m.whitetile, walk=False)
        rest.top(m.plain)
        rest.done()


# ---------- Dãy C: điện tử, máy điện ----------

def electric(group, m, G, H):
    X = (-35.13, -24.26)
    cuts = [-296.56, -281.0, -269.1, -256.9, -241.84]
    rooms = []
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
        room = Room(group, m, f'day-C-{k}', (*X, a + (.07 if k else 0), b - (.07 if k < 3 else 0)), G, H, 'N')
        if k:
            span(room.mesh, -35.2, -24.2, a - .07, a + .07, G - .1, G + H + .02, m.plain)
            solid(-35.2, -24.2, a - .07, a + .07)
        rooms.append(room)
    doors = [-286.3, -275.65, -262.6, -251.1]
    for room, z in zip(rooms, doors):
        steeldoor(room, 'R', z - room.z0)
    automation(rooms[0])
    electronics(rooms[1])
    machines(rooms[2])
    power(rooms[3])
    for room in rooms:
        room.done()


def automation(room):
    """Phòng tự động hóa công nghiệp: bàn gỗ gắn bảng PLC, tường chữ xám đỏ."""
    m, W, D, H = room.m, room.W, room.D, room.H
    room.ground(m.tile)
    for f in 'FB':
        room.on(f, 0, W, 0, H, 0, .006, m.plain)
    room.top(m.plain)
    for v in (5.2, 10.4):
        room.b(0, W, v - .18, v + .18, H - .30, H, m.plain)
    room.tubes([(u, v) for u in (1.8, 5.4, 9.0) for v in (1.9, 7.8, 13)], True, 'u')
    for u, v in ((3.6, 2.6), (7.2, 7.8), (3.6, 13)):
        room.fan(u, v)
    room.text('WHAT WE LEARN', 'F', 7.4, 2.45, 2.7, .24, m.red)
    room.on('F', .9, 2.6, 1.86, 1.875, 0, .01, m.red)
    room.text('TỰ ĐỘNG HÓA CÔNG NGHIỆP', 'F', 1.75, 2.06, 1.7, .13, m.iron)
    birds = [((1.1, 1.0), (1.45, 1.30), (1.75, 1.05)), ((1.45, 1.30), (1.72, 1.62), (1.80, 1.22)), ((1.75, 1.05), (2.05, 1.22), (1.80, 1.35)), ((.85, 1.45), (1.05, 1.62), (1.08, 1.38))]
    for k, tri in enumerate(birds):
        room.shape('F', tri, .012, m.red if k % 3 != 1 else m.grey)
    room.put('bang-trang', 4.1, .75)
    room.on('F', 6.5, 8.0, 1.15, 2.05, .03, .08, m.black)
    room.on('F', 6.54, 7.96, 1.19, 2.01, .08, .083, m.screen)
    room.put('ban-lanh-dao', 8.6, 1.9, math.pi)
    room.put('ghe-luoi', 8.6, 1.2, math.pi + .4)
    # Vách sau: mảng đá phiến, sọc đỏ chéo, sơ đồ mạng.
    room.shape('B', [(1.2, .9), (4.4, .9), (4.4, 2.45), (1.95, 2.45)], .012, m.slate)
    room.shape('B', [(.92, .9), (1.14, .9), (1.89, 2.45), (1.67, 2.45)], .012, m.red)
    room.text('WHAT WE PRACTICE', 'B', 3.15, 2.1, 1.9, .16, m.white, .02)
    for k, (word, s) in enumerate((('MOTION', 6.2), ('CONTROLLER', 7.9), ('VISUALIZATION', 9.7))):
        room.text(word, 'B', s, 2.35, 1.2, .11, m.iron)
    rng = random.Random(3)
    pts = [(rng.uniform(5.3, 10.4), rng.uniform(1.35, 2.2)) for _ in range(22)]
    for a in pts:
        for b in sorted(pts, key=lambda q: math.dist(a, q))[1:3]:
            d = math.dist(a, b)
            nx, ny = (a[1] - b[1]) / d * .004, (b[0] - a[0]) / d * .004
            room.shape('B', [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)], .010, m.grey)
        room.disc('B', *a, .022, .012, m.iron, 8)
    room.on('B', 5.2, 10.4, 1.20, 1.215, 0, .015, m.red)
    for u, v in ((3.1, 5.0), (3.1, 8.3), (3.1, 11.6), (7.4, 5.0), (7.4, 13.1)):
        room.put('ban-plc', u, v)
        for a, b in ((-.7, -.95), (.4, -1.0), (-.4, .95), (.6, .98)):
            room.put('don-go', u + a, v + b, a)
    room.put('ban-tron', 7.3, 8.2, 0, 0, 1.0)
    for a in (0, 2.1, 4.2):
        room.put('don-go', 7.3 + .8 * math.cos(a), 8.2 + .8 * math.sin(a), a)
    room.put('tu-go', .42, 6.2, -math.pi / 2)
    room.put('tu-go', .42, 8.3, -math.pi / 2)
    room.put('ke-go', .42, 12.4, math.pi / 2)
    room.lamp(3.2, 4.5, 16, 10)
    room.lamp(6.4, 11.0, 16, 10)
    room.view('dien-tu', 9.7, 2.6, 2.60, -.10)


def electronics(room):
    """Phòng thực hành điện tử: bàn xám đánh số, chân tường xanh dương, tủ thùng vàng."""
    m, W, D, H = room.m, room.W, room.D, room.H
    room.ground(m.tile)
    room.top(m.plain)
    room.b(0, W, D * .5 - .18, D * .5 + .18, H - .30, H, m.plain)
    room.tubes([(u, v) for u in (2.2, 5.4, 8.6) for v in (1.8, 4.4, 7.6, 10.2)], True, 'u')
    room.fan(3.6, 3.2)
    room.fan(7.0, 8.8)
    for f in 'FB':
        room.on(f, 0, W, 0, 1.02, 0, .012, m.azure)
    for a, b in ((1.6, 3.7), (3.75, 6.1), (6.15, 8.2)):
        room.on('F', a, b, .98, 2.15, .012, .04, m.dark if a > 3.7 and a < 6 else m.chrome)
        room.on('F', a + .04, b - .04, 1.02, 2.11, .04, .05, m.white)
    rng = random.Random(8)
    for k in range(18):
        s, h = rng.uniform(1.8, 5.2), 1.15 + rng.randrange(9) * .10
        room.on('F', s, s + rng.uniform(.1, .5), h, h + .010, .05, .052, m.red if k % 4 == 0 else m.ink)
    room.on('F', 3.9, 5.9, 2.42, 2.50, .05, .12, m.black)
    room.disc('F', 1.2, 2.3, .16, .03, m.white)
    room.disc('F', 1.2, 2.3, .175, .025, m.black)
    room.text('THỰC HÀNH ĐIỆN TỬ CÔNG NGHIỆP', 'B', W / 2, 2.35, 3.4, .20, m.azure)
    for v in (4.9, 7.4):
        for u in (6.6, 8.55):
            for turn, dv in ((0, 0), (math.pi, .88)):
                room.put('ban-ngan', u, v + dv, turn)
    for k, u in enumerate((6.6, 8.55)):  # số bàn sơn trên vách ngăn đầu dãy
        for j, v in enumerate((4.9, 7.4)):
            room.text(str(10 - k * 4 - j), 'B', W - u + .55, .82, .3, .28, m.ink, D - v + .43)
    for v in (4.0, 6.4):
        room.put('ban-hop', 3.0, v, math.pi / 2, 0)
    for u, v in ((1.95, 3.4), (1.95, 4.3), (1.95, 5.4), (1.95, 6.5), (4.05, 3.8), (4.05, 5.0), (4.05, 6.3), (4.05, 7.2)):
        room.put('don-go', u, v, v)
    for u in (1.4, 2.7, 4.0):
        room.put('tu-kinh', u, D - .28)
    for k in range(10):  # thùng vàng đánh số trên nóc tủ
        u, h = 1.1 + (k % 5) * .72, 1.90 + (k // 5) * .32
        room.b(u - .30, u + .30, D - .48, D - .10, h, h + .30, m.yellow)
        room.b(u - .12, u + .12, D - .486, D - .48, h + .08, h + .22, m.white)
    room.put('ke-thep', .32, 9.6, math.pi / 2)
    room.put('ke-thep', .32, 2.4, math.pi / 2)
    room.put('ban-hop', 8.6, 1.35, 0, 0)
    for k, u in enumerate((7.8, 8.2, 8.6, 9.0, 9.4)):
        for j in range(4):
            room.b(u - .15, u + .15, 1.2, 1.42, .76 + j * .09, .84 + j * .09, [m.azure, m.paper, m.white, m.cream][(j + k) % 4])
    room.put('ghe-tua', 8.8, .55, math.pi)
    room.put('thung', 10.2, 11.3, .3)
    room.lamp(3.0, 4.0, 14, 9)
    room.lamp(7.6, 8.2, 14, 9)
    room.view('dien-tu-2', 9.8, 9.8, .78, -.12)


def machines(room):
    """Phòng máy điện: bàn mặt đỏ, ghế tựa xanh, vách kính mờ khung nhôm."""
    m, W, D, H = room.m, room.W, room.D, room.H
    room.ground(m.tile)
    room.top(m.plain)
    room.b(0, W, 5.8, 6.16, H - .34, H, m.plain)
    room.tubes([(u, v) for u in (2.4, 5.4, 8.4) for v in (1.6, 4.3, 7.6, 10.4)], False, 'v')
    room.fan(4.0, 3.0)
    room.fan(6.5, 9.0)
    for f in 'FB':
        room.on(f, 0, W, 0, 1.0, 0, .010, m.cream)
    # Vách ngăn nhôm: tôn xám phía dưới, kính mờ phía trên.
    s0, s1, v = .0, 7.4, 8.4
    room.b(s0, s1, v - .02, v + .02, 0, .95, m.pale)
    room.b(s0, s1, v - .012, v + .012, .95, 2.35, m.frost)
    for k in range(8):
        u = s0 + k * (s1 - s0) / 7
        room.b(u - .025, u + .025, v - .03, v + .03, 0, 2.38, m.chrome)
    for h in (.93, 2.34):
        room.b(s0, s1, v - .03, v + .03, h, h + .05, m.chrome)
    room.block(s0, s1, v - .05, v + .05)
    for u in (2.3, 4.72):
        for vv in (3.2, 5.8):
            room.put('ban-do', u, vv)
            for a in (-.7, .1, .8):
                room.put('ghe-tua', u + a, vv - .85, math.pi + a * .3)
                room.put('ghe-tua', u + a, vv + .85, a * .3)
    room.put('bang-trang', 1.3, 7.7, math.pi)
    room.put('ban-may', 6.6, 7.8, math.pi)
    for u in (4.4, 5.5):
        room.put('tu-kinh', u, .27, math.pi)
    room.put('ke-thep', 3.0, .3, math.pi)
    room.on('F', 6.1, 7.0, 0, 1.95, 0, .42, m.red, True)
    for h in (.35, 1.0, 1.6):
        room.on('F', 6.18, 6.92, h, h + .42, .42, .425, m.pane)
    room.poster('F', 4.95, 2.42, 1.1, .8, m.azure, 9)
    room.put('tivi', 8.4, 1.2, math.pi * .9)
    room.put('ban-kinh', 9.9, 3.2, math.pi / 2)
    room.put('ban-go', .55, 4.4, math.pi / 2)
    room.put('binh-chua-chay', 10.6, 7.9, -math.pi / 2)
    for u, vv in ((2.0, 10.2), (5.0, 10.2)):
        room.put('ban-thep', u, vv)
        room.put('dong-co', u + 1.9, vv + .4, .4)
    room.put('tu-dien', 8.0, 11.5)
    room.put('tu-dien', 9.0, 11.5)
    room.tubes([(5.4, 7.62)], True, 'v', H - .014)
    room.lamp(5.4, 7.4, 7, 9, 'eef2f6')
    room.view('may-dien', 10.1, 5.3, 1.15, -.12)


def power(room):
    """Phòng thí nghiệm hệ thống điện: dãy bàn khung xám, vòm xanh nhạt, tủ điện kem."""
    m, W, D, H = room.m, room.W, room.D, room.H
    room.ground(m.whitetile)
    room.top(m.ceiling)
    room.panels(4, 6, True)
    for f in 'FB':
        room.on(f, 0, W, 0, H, 0, .008, m.plain)
    room.splitac('F', 2.2)
    room.splitac('B', 7.8)
    for f in 'FB':
        for s in (3.4, 7.4):
            room.shape(f, [(s - 1.5, .0), (s + 1.5, .0), (s + 1.5, 2.1), (s + 1.25, 2.45), (s - 1.25, 2.45), (s - 1.5, 2.1)], .010, m.sky)
            room.on(f, s - 1.2, s + 1.2, .95, 2.2, .010, .04, m.white)
            room.on(f, s - 1.1, s - .05, 1.05, 1.80, .04, .048, m.azure)
            room.on(f, s + .05, s + 1.1, 1.05, 1.80, .04, .048, m.azure)
            for k in range(4):
                room.on(f, s - 1.0 + k * .55, s - .72 + k * .55, 1.15, 1.35 + (k % 2) * .2, .048, .052, m.red if k == 1 else m.paper)
            room.text('NĂNG LƯỢNG ĐIỆN', f, s, 2.02, 1.7, .12, m.ink, .045)
    room.on('F', 4.95, 5.95, 0, 2.15, 0, .05, m.teal)
    for s in (5.2, 5.7):
        room.on('F', s - .14, s + .14, 1.2, 1.7, .05, .055, m.white)
    for v in (4.0, 6.6, 9.2, 11.8):
        for u in (2.9, 4.85):
            room.put('ban-ngan', u, v)
            room.put('ghe-tua', u + .2, v + .95, room.rng.uniform(-.5, .5))
    for v in (4.4, 6.2, 8.0, 9.8):
        room.put('ban-xam', 8.0, v, math.pi / 2)
    for k, v in enumerate((1.0, 2.0)):
        room.put('tu-dien', 10.4, v + .2, math.pi / 2)
    for v in (12.4, 13.4, 14.3):
        room.put('tu-dien', 10.45, v, math.pi / 2)
    room.put('mo-hinh-xanh', 9.0, 13.9)
    room.put('dan-pin', 7.2, 13.6, .3, 0, .8)
    room.put('ban-tron', 2.0, 1.8)
    for a in (.4, 2.5, 4.4):
        room.put('ghe-tua', 2.0 + .95 * math.cos(a), 1.8 + .95 * math.sin(a), math.atan2(math.cos(a), math.sin(a)))
    room.lamp(3.4, 4.6, 15, 9)
    room.lamp(6.6, 11.0, 15, 9)
    room.view('he-thong-dien', 9.5, 3.2, 2.45, -.10)


# ---------- Xưởng ô tô ----------

def diesel(group, m):
    room = Room(group, m, 'xuong-diesel', (70.24, 89.88, -205.76, -189.24), .05, 4.35, 'W')
    W, D, H = room.W, room.D, room.H
    room.ground(m.greyfloor)
    room.top(m.plain)
    for v in (3.3, 6.6, 9.9, 13.2, 16.5):
        room.b(0, W, v - .16, v + .16, H - .42, H, m.plain)
    room.b(W / 2 - .15, W / 2 + .15, 0, D, H - .34, H, m.plain)
    for f, gaps in (('F', []), ('B', []), ('L', []), ('R', [(13.6, 17.9)])):
        cursor = 0
        for a, b in [*gaps, (Wall(room, f).length,) * 2]:
            room.on(f, cursor, a, 0, 1.0, 0, .012, m.walltile)
            cursor = b
    for f in 'FB':
        room.on(f, 0, W, 1.0, 1.95, 0, .012, m.walltile)
    # Bàn nguội dài sát cửa sổ: tủ trắng mặt gỗ sậm, cụm bơm cao áp, tranh sơ đồ động cơ.
    room.b(.02, .80, 3.0, 16.6, 0, .86, m.white)
    room.b(.0, .86, 2.95, 16.65, .86, .92, m.dark)
    room.block(0, .86, 2.95, 16.65, 0, .92)
    for k in range(17):
        room.b(.80, .815, 3.1 + k * .79, 3.8 + k * .79, .08, .80, m.pale)
        room.b(.815, .83, 3.4 + k * .79, 3.5 + k * .79, .62, .64, m.chrome)
    rng = random.Random(40)
    for k, v in enumerate((5.0, 5.7, 6.5, 8.6, 9.4, 13.0, 14.1)):
        pump(room, .42 + rng.uniform(-.1, .1), v, .92, rng)
    room.b(.12, .66, 10.6, 11.7, .92, .96, m.steel)
    s = D - 7.4
    room.on('L', s - .78, s + .78, 1.02, 2.12, .10, .14, m.dark)
    room.on('L', s - .72, s + .72, 1.08, 2.06, .14, .15, m.cream)
    for k, (a, c, w, t, mat) in enumerate([(-.32, .30, .22, .16, m.grey), (-.28, .33, .10, .08, m.tangerine), (.34, .32, .20, .12, m.tangerine), (.34, .30, .12, .07, m.grey), (-.46, -.28, .13, .10, m.tangerine), (0, -.28, .14, .10, m.grey), (.02, -.26, .07, .05, m.tangerine), (.46, -.28, .13, .10, m.tangerine), (0, .44, .55, .02, m.ink), (.05, .0, .10, .10, m.pale)]):
        room.on('L', s + a - w, s + a + w, 1.57 + c - t, 1.57 + c + t, .15, .152 + k * .0008, mat)
    # Bàn thực hành gỗ cam và ghế dài.
    for u in (4.6, 8.2, 11.6):
        for v in (5.0, 8.4, 11.6):
            if u > 11 and v > 11:
                continue
            for d in (-.80, .80):
                room.put('ban-go', u, v + d, math.pi / 2)
            for d in (-.80, .80):
                room.put('ghe-dai', u - .62, v + d, math.pi / 2)
            room.put('don-go', u + .66, v - .5, .2)
            room.put('don-go', u + .68, v + .7, -.3)
            if (u + v) % 2 < 1.2:
                pump(room, u, v - .6, .76, rng)
    # Vách sau: băng thử bơm màu lục, kệ gỗ đỏ, tủ đỏ.
    for s, paint in ((9.6, m.lime), (12.2, m.green)):
        room.on('B', s - 1.1, s + 1.1, 0, .92, .05, .85, paint, True)
        room.on('B', s - 1.05, s + 1.05, .92, 1.45, .05, .40, m.iron if paint is m.lime else paint)
        room.on('B', s - .5, s + .5, 1.0, 1.35, .40, .42, m.pane)
        for k in range(8):
            room.on('B', s - .75 + k * .2, s - .69 + k * .2, .92, 1.22, .50, .56, m.chrome)
            room.on('B', s - .74 + k * .2, s - .70 + k * .2, 1.22, 1.30, .51, .55, m.lime)
        for k in range(5):
            room.on('B', s - .9 + k * .42, s - .55 + k * .42, .15, .80, .85, .86, m.belt if paint is m.lime else m.iron)
    room.put('ke-go', W - 8.8, D - .35)
    room.put('ke-go', W - .45, 11.6, -math.pi / 2)
    room.put('tu-do', W - .5, 10.2, -math.pi / 2)
    room.put('tu-do', W - .5, 9.3, -math.pi / 2)
    room.put('bang-dung', 7.0, 1.0)
    room.put('tivi', 9.8, 1.0, math.pi)
    room.put('quat-dung', 3.0, 2.0, .5)
    for u, v in ((4.2, 4.9), (4.2, 11.5), (12.2, 4.9), (12.2, 11.5)):
        room.fan(u, v)
    room.tubes([(u, 1.4 + k * 1.85) for u in (2.8, 6.4, 10.2, 13.8) for k in range(10)], True, 'v', None, .55, 1.5)
    room.poster('B', 6.0, 2.2, .6, .8, m.paper, 5)
    room.poster('F', 12.6, 2.1, .7, .95, m.azure, 6)
    room.on('B', 2.0, 3.6, 2.75, 3.15, 0, .02, m.dark)
    for v in (4.2, 11.0):
        room.lamp(W / 2, v, 26, 13)
    room.view('xuong-diesel', 13.6, 14.4, .62, -.10)
    room.done()


def pump(room, u, v, h, rng):
    """Bơm cao áp tháo rời trên bàn."""
    m = room.m
    room.b(u - .13, u + .13, v - .07, v + .07, h, h + .13, m.alloy)
    for k in range(4):
        room.t([(u - .09 + k * .06, v, h + .13), (u - .09 + k * .06, v, h + .20)], .016, m.chrome, 6)
        a = rng.uniform(-.1, .1)
        room.t([(u - .09 + k * .06, v, h + .20), (u - .05 + k * .05, v + .06, h + .27), (u + a, v + .16, h + .16)], .006, m.iron, 4)
    room.t([(u + .13, v, h + .065), (u + .20, v, h + .065)], .055, m.alloy, 10)
    room.t([(u - .13, v, h + .06), (u - .18, v, h + .06)], .035, m.iron, 8)


def glassoffice(room, face, depth, s0, s1, *, sill=1.0, head=2.35, top=3.2, frame=None, doors=(), interior=True):
    """Vách văn phòng trong xưởng: chân trắng, kính khung nâu, dải trắng treo biển."""
    m, wall = room.m, Wall(room, face)
    frame = frame or m.dark
    t = .10
    cursor = s0
    for s, w in [*doors, (s1, 0)]:
        a, b = s - w / 2, s + w / 2
        room.on(face, cursor, a, 0, sill, depth - t, depth, m.plain)
        room.on(face, cursor, a, sill, head, depth - .056, depth - .044, m.glass)
        n = max(1, round((a - cursor) / 1.15))
        for k in range(n + 1):
            u = cursor + (a - cursor) * k / n
            room.on(face, u - .03, u + .03, sill, head, depth - .085, depth - .015, frame)
        if w:
            room.on(face, a, b, 0, 1.0, depth - .07, depth - .03, frame)
            room.on(face, a, b, 1.0, 2.1, depth - .056, depth - .044, m.glass)
            for u in (a, b):
                room.on(face, u - .04, u + .04, 0, head, depth - .09, depth - .01, frame)
            room.on(face, a, b, 2.08, 2.16, depth - .09, depth - .01, frame)
            room.on(face, b - .16, b - .12, .95, 1.10, depth - .03, depth + .02, m.chrome)
        cursor = b
    for h in (sill, head):
        room.on(face, s0, s1, h - .03, h + .03, depth - .09, depth - .01, frame)
    room.on(face, s0, s1, head, top, depth - t, depth, m.plain)
    (a, b), (c, d) = wall.uv(s0, depth - .14), wall.uv(s1, depth)
    room.block(a, c, b, d)
    if interior:
        for k in range(int((s1 - s0) / 2.4)):
            u, v = wall.uv(s0 + 1.3 + k * 2.4, .30)
            room.put('tu-kinh' if k % 2 else 'ke-thep', u, v, WALL_TURN[face] + math.pi, 0, 1, False)


def gasoline(group, m):
    room = Room(group, m, 'xuong-xang', (90.12, 115.76, -205.76, -189.24), .05, 5.4, 'E')
    W, D = room.W, room.D
    room.ground(m.tile)
    glassoffice(room, 'F', 3.6, 0, W, doors=[(12.4, 1.0)])
    room.on('F', 1.2, 9.4, 2.46, 3.10, 3.6, 3.65, m.white)
    room.on('F', 1.15, 9.45, 2.43, 2.46, 3.6, 3.67, m.chrome)
    room.on('F', 1.15, 9.45, 3.10, 3.13, 3.6, 3.67, m.chrome)
    room.picture('F', 1.75, 2.78, .50, .50, m.logo, 3.66)
    room.text('TRƯỜNG ĐẠI HỌC CÔNG NGHỆ KỸ THUẬT TP.HCM · KHOA CƠ KHÍ ĐỘNG LỰC', 'F', 5.6, 2.93, 6.6, .13, m.red, 3.66)
    room.text('XƯỞNG ĐỘNG CƠ XĂNG', 'F', 5.6, 2.67, 5.4, .24, m.azure, 3.66)
    room.put('bang-dung', 2.6, 4.4)
    room.put('bang-dung', 9.6, 4.4)
    room.put('tivi', 7.6, 4.5, math.pi)
    room.put('tu-dien', 14.0, 4.15)
    room.b(4.0, 5.6, 4.7, 5.3, 0, .80, m.teal, True)
    room.b(3.95, 5.65, 4.65, 5.35, .80, .84, m.dark)
    # Bàn dài mặt đỏ xếp chữ U, khay nhôm và chi tiết máy.
    rng = random.Random(41)
    for u, v, turn in [(4.0, 8.4, math.pi / 2), (4.0, 10.8, math.pi / 2), (6.4, 12.2, 0), (8.8, 12.2, 0), (11.6, 8.4, math.pi / 2), (11.6, 10.8, math.pi / 2), (4.8, 16.6, 0), (7.2, 16.6, 0), (9.6, 16.6, 0), (4.8, 19.4, 0), (7.2, 19.4, 0), (9.6, 19.4, 0)]:
        room.put('ban-do', u, v, turn)
        for k in range(rng.randrange(2, 5)):
            a, b = rng.uniform(-.8, .8), rng.uniform(-.25, .25)
            if turn:
                a, b = b, a
            if k == 0:
                room.b(u + a * .5 - .26, u + a * .5 + .26, v + b * .5 - .20, v + b * .5 + .20, .858, .90, m.steel)
            pump(room, u + a * .5, v + b * .5, .90 if k == 0 else .858, rng)
        for s in (-1, 1):
            for q in (-.7, .1, .8):
                if rng.random() < .75:
                    room.put('don-go', u + (s * .72 if turn else q), v + (q if turn else s * .72), rng.uniform(-.4, .4))
    # Tủ mô hình động cơ cam và xanh dọc tường, vạch vàng khoanh vùng.
    for k, v in enumerate((7.0, 8.3, 15.6, 16.9, 18.2, 19.5, 20.8)):
        room.put('mo-hinh-cam' if k % 3 else 'mo-hinh-xanh', .55, v, math.pi / 2)
    for k, v in enumerate((6.4, 7.7, 9.0, 13.0, 14.3, 17.4, 18.7)):
        room.put('mo-hinh-xanh' if k % 3 else 'mo-hinh-cam', W - .55, v, -math.pi / 2)
    for k, u in enumerate((3.4, 5.2, 7.0, 8.8, 10.6)):
        room.put('dong-co', u, D - .8, k * .1)
    for a, b, c, d in ((13.2, 15.9, 5.6, 5.68), (13.2, 15.9, 21.6, 21.68), (13.2, 13.28, 5.6, 21.68)):
        room.line(a, b, c, d, m.yellow)
    # Bảng dụng cụ treo tường.
    for s in (3.4, 5.0, 6.6):
        room.on('B', s - .72, s + .72, 1.15, 2.15, 0, .03, m.white)
        for k in range(26):
            a, c = s + rng.uniform(-.62, .62), rng.uniform(1.22, 2.05)
            room.on('B', a - rng.uniform(.01, .05), a + rng.uniform(.01, .05), c - rng.uniform(.02, .07), c, .03, .055, rng.choice([m.iron, m.alloy, m.black, m.red]))
    room.poster('B', 9.0, 1.9, .7, 1.0, m.azure, 1)
    room.poster('B', 10.2, 1.9, .7, 1.0, m.paper, 2)
    room.tubes([(u, 5.0 + k * 1.62) for u in (3.6, 8.2, 12.8) for k in range(12)], True, 'v', 4.4, .0, 1.5)
    for u in (3.6, 8.2, 12.8):
        for v in (6, 12, 18):
            room.t([(u, v, 4.4), (u, v, 5.8 if abs(u - W / 2) > 3 else 7.0)], .006, m.iron, 3)
    for u, v in ((5.8, 8), (10.4, 8), (5.8, 15), (10.4, 15), (5.8, 21), (10.4, 21)):
        room.put('quat-tran', u, v, u, 4.7, 1, False)
    for v in (7.6, 14.5, 21.0):
        room.lamp(W / 2, v, 25, 13, h=4.0)
    room.view('xuong-xang', 13.9, 14.2, 1.0, -.10)
    room.done()


def bay(room, u0, u1, v0, v1, cut, mats):
    """Ô thao tác nền xám viền trắng, vát góc phía lối đi như xưởng khung gầm."""
    m = room.m
    grey, white = mats
    s = 1 if cut > 0 else -1
    c = abs(cut)
    ring = [(u0, v0), (u1 - c, v0), (u1, v0 + c), (u1, v1 - c), (u1 - c, v1), (u0, v1)] if s > 0 else [(u1, v0), (u1, v1), (u0 + c, v1), (u0, v1 - c), (u0, v0 + c), (u0 + c, v0)]
    e = .06
    mid = (sum(p[0] for p in ring) / 6, sum(p[1] for p in ring) / 6)
    grow = [(p[0] + math.copysign(e, p[0] - mid[0]), p[1] + math.copysign(e, p[1] - mid[1])) for p in ring]
    room.poly([(*p, .005) for p in grow], white)
    room.poly([(*p, .008) for p in ring], grey)


def chassis(group, m):
    room = Room(group, m, 'xuong-khung-gam', (99.24, 120.76, -256.76, -219.24), .05, 5.3, 'N')
    W, D = room.W, room.D
    room.ground(m.tile)
    two = (m.greyfloor, m.white)
    for v0, v1 in ((4.6, 13.0), (20.4, 29.8), (33.2, 37.2)):
        bay(room, .2, 7.2, v0, v1, .9, two)
    for v0, v1 in ((4.6, 13.0), (14.4, 23.4), (24.8, 37.2)):
        bay(room, 14.0, W - .2, v0, v1, -.9, two)
    # Đầu bắc: vách trắng, dãy tranh hướng dẫn, cửa văn phòng.
    glassoffice(room, 'F', 3.4, 0, W, doors=[(8.2, 1.0), (13.0, 1.0)], sill=1.1, head=2.2, top=3.3)
    for k in range(7):
        room.poster('F', 2.2 + k * 2.85, 2.75, 1.5, .72, m.cream if k != 4 else m.azure, k + 11)
        room.on('F', 1.45 + k * 2.85, 2.95 + k * 2.85, 2.39, 3.11, 3.405, 3.41, m.cream if k != 4 else m.azure)
        for j in range(5):
            room.on('F', 1.6 + k * 2.85 + j * .26, 1.78 + k * 2.85 + j * .26, 2.55 + (j % 2) * .12, 2.85, 3.41, 3.414, [m.grey, m.tangerine, m.iron, m.grey, m.azure][j])
    room.text('XƯỞNG KHUNG GẦM Ô TÔ', 'F', W / 2, 3.22, 3.6, .14, m.ink, 3.43)
    rng = random.Random(43)
    # Xe van trên cầu nâng vàng, cầu dẫn đỏ vàng phía trước.
    room.put('cau-vang', 17.6, 30.6)
    room.put('van', 17.6, 30.6, 0, .42)
    for s in (-.55, .55):
        room.poly([(17.6 + s - .22, 33.4, .30), (17.6 + s + .22, 33.4, .30), (17.6 + s + .22, 36.2, .02), (17.6 + s - .22, 36.2, .02)], m.yellow)
        room.b(17.6 + s - .24, 17.6 + s + .24, 27.8, 33.4, .24, .30, m.yellow)
    # Xe trắng hạ cánh, tủ điều khiển xanh ngọc trong góc tường trắng.
    room.put('xe1', 11.0, 8.0, math.pi / 2, 0, 1, False)
    room.block(10.05, 11.95, 5.8, 10.2, 0, 1.45)
    room.b(W - .4, W - .28, 4.6, 13.0, 0, 3.0, m.plain)
    for k, v in enumerate((5.8, 8.6, 11.4)):
        room.put('ban-dieu-khien', 18.6, v, -math.pi / 2)
    room.put('dong-co', 15.6, 7.2, .5)
    room.put('dong-co', 15.7, 10.4, -.4)
    # Bàn nguội chân xanh, đôn gỗ, cụm máy tháo rời.
    for u, v in ((2.4, 6.4), (4.9, 9.0), (2.4, 11.4), (2.4, 22.4), (5.0, 24.8), (2.4, 27.6), (17.2, 16.4), (19.4, 19.6), (16.6, 21.8), (3.0, 35.2), (12.2, 33.4)):
        turn = rng.choice([0, math.pi / 2])
        room.put('ban-khung-xanh', u, v, turn)
        for a in range(4):
            q = a * math.pi / 2 + .5
            room.put('don-go', u + 1.05 * math.cos(q), v + .98 * math.sin(q), q)
    # Cụm thực hành cạnh cầu nâng: bàn điều khiển xanh, động cơ trên giá.
    room.put('mo-hinh-xanh', 14.7, 31.6, -.3)
    room.put('dong-co', 14.5, 34.6, .7)
    for v, kind in ((21.4, 'mo-hinh-xanh'), (26.0, 'mo-hinh-xanh'), (28.8, 'mo-hinh-cam')):
        room.put(kind, 6.3, v, -math.pi / 2)
    room.put('tu-do', 13.2, 14.0, .4)
    room.put('tu-do', 7.9, 24.2, -.5)
    for v in (5.6, 7.7, 9.8, 11.9, 21.6, 23.7, 25.8, 27.9):
        room.put('ke-thep', .32, v, math.pi / 2)
    for v in (15.4, 17.5, 19.6, 21.7):
        room.put('ke-thep', W - .32, v, -math.pi / 2)
    room.put('binh-chua-chay', .3, 20.2, math.pi / 2)
    room.poster('L', D - 12.9, 2.3, .8, 1.1, m.azure, 1)
    room.poster('R', 24.2, 1.9, .8, 1.1, m.azure, 2)
    room.poster('R', 25.4, 1.9, .8, 1.1, m.paper, 3)
    for u in (3.8, 8.4, 13.2, 17.8):
        room.tubes([(u, 4.6 + k * 1.62) for k in range(20)], True, 'v', 4.35, 0, 1.5)
        for v in (6, 14, 22, 30):
            room.t([(u, v, 4.35), (u, v, 5.7)], .006, m.iron, 3)
    for u in (6.1, 15.5):
        for v in (8, 16, 24, 32):
            room.put('quat-tran', u, v, v, 4.75, 1, False)
    for v in (8.5, 17.5, 27.5):
        room.lamp(W / 2, v, 28, 14, h=3.9)
    room.view('trong-xuong', 8.9, 20.0, -2.45, -.05)
    room.done()


def cooling(group, m):
    room = Room(group, m, 'xuong-nhiet-lanh', (70.24, 91.76, -256.76, -219.24), .05, 5.1, 'N')
    W, D = room.W, room.D
    room.ground(m.epoxy)
    # Vách trong trắng cao 3 m, cửa nâu, tủ mát, bảng xanh.
    glassoffice(room, 'F', .5, 0, W, sill=.05, head=.1, top=3.0, interior=False, frame=m.white)
    for s in (4.6, 9.4):
        room.on('F', s - 1.6, s + 1.6, .95, 2.15, .5, .54, m.dark)
        room.on('F', s - 1.56, s + 1.56, .99, 2.11, .54, .55, m.board)
    for s in (13.6, 17.4):
        room.on('F', s - .48, s + .48, 0, 2.1, .5, .55, m.dark)
        room.on('F', s - .30, s + .30, 1.2, 1.8, .55, .555, m.pane)
        room.text('PHÒNG THÍ NGHIỆM', 'F', s, 2.28, .9, .09, m.ink, .52)
    for k, s in enumerate((15.0, 15.8)):
        room.poster('F', s, 1.7, .62, .85, m.paper, k)
        room.on('F', s - .31, s + .31, 1.28, 2.12, .5, .515, m.paper)
        room.on('F', s - .24, s + .24, 1.4, 1.9, .515, .52, m.lime if k else m.redwood)
    room.put('tu-mat', 11.7, 1.0, math.pi)
    room.put('tu-locker', 19.6, .85, math.pi)
    room.text('XƯỞNG NHIỆT - ĐIỆN LẠNH', 'F', 7.0, 2.62, 4.6, .24, m.azure, .53)
    rng = random.Random(44)
    for u in (3.0, 6.6, 10.2):
        for v in (4.0, 6.2, 8.4):
            for d in (-.8, .8):
                room.put('ban-go', u + d, v)
                room.put('ghe-dai', u + d, v + .68)
                room.put('ghe-dai', u + d, v - .68)
    # Vạch vàng chừa lối đi từ cửa lớn.
    for a, b, c, d in ((13.0, 13.1, 2.5, 36.5), (17.6, 17.7, 13.4, 23.2), (0, 13.0, 10.2, 10.3), (0, 13.0, 21.4, 21.5)):
        room.line(a, b, c, d, m.yellow)
    # Khu thực tập máy lạnh.
    for u, v, turn in ((3.2, 13.4, .2), (5.6, 13.0, -.2), (8.2, 13.6, .1), (3.6, 17.2, 3.0), (6.2, 17.6, 3.3), (9.0, 17.0, 2.8), (11.0, 15.2, 1.6)):
        room.put('dan-nong', u, v, turn)
    room.put('ban-kinh', 6.0, 15.4)
    room.put('ban-may', 1.0, 15.4, math.pi / 2)
    for v in (12.4, 19.4):
        room.put('ke-thep', .35, v, math.pi / 2)
    room.t([(4.4, 12.0, .02), (6.0, 12.4, .02), (7.4, 12.0, .02), (8.6, 12.5, .02)], .012, m.black, 5)
    # Khu sấy: thùng quay bọc tôn bạc, đầu lục, ống gió, dàn ống nước nóng.
    room.b(1.8, 9.2, 26.2, 27.8, .32, .44, m.redwood)
    for u in (2.2, 5.4, 8.8):
        room.b(u - .06, u + .06, 26.2, 27.8, 0, .32, m.redwood)
    room.t([(2.4, 27.0, 1.10), (8.4, 27.0, 1.24)], .55, m.steel, 22)
    for k in range(6):
        a = 2.8 + k * 1.05
        room.t([(a, 27.0, 1.11 + k * .024), (a + .05, 27.0, 1.111 + k * .024)], .565, m.chrome, 22)
    room.t([(8.4, 27.0, 1.24), (9.1, 27.0, 1.255)], .66, m.lime, 22)
    room.b(1.4, 2.4, 26.4, 27.6, .44, 1.7, m.lime)
    room.b(9.1, 10.0, 26.5, 27.5, .3, 1.75, m.lime)
    room.b(1.55, 2.25, 26.6, 27.4, 1.7, 5.0, m.steel)
    room.block(1.4, 10.0, 26.2, 27.8, 0, 1.8)
    room.put('dan-pin', 4.0, 32.0, .2)
    room.put('dan-pin', 6.6, 32.4, -.1)
    room.put('dan-nong', 9.6, 31.4, 2.6)
    room.t([(11.4, 29.6, 0), (11.4, 29.6, 1.35)], .02, m.chrome, 6)
    room.b(10.95, 11.85, 29.58, 29.62, 1.35, 1.85, m.azure)
    sign = Wall(room, 'B')
    ob = lettering(room.group, 'KHU VỰC SẤY', sign, W - 11.4, D - 29.63, room.floor_at + 1.62, .74, .12, m.white, room.kit.bold)
    ob['room'] = room.batch
    # Bàn học phía nam, bảng xanh.
    for u in (15.6, 18.8):
        for v in (28.6, 30.8, 33.0):
            room.put('ban-go', u, v)
            room.put('ghe-dai', u, v + .68)
            room.put('ghe-dai', u, v - .68)
    room.on('B', 2.0, 5.2, .95, 2.15, 0, .04, m.board)
    room.on('B', 0, W, 0, 3.0, -.02, .0, m.plain)
    room.poster('L', D - 23.6, 2.0, .8, 1.1, m.azure, 4)
    room.poster('R', 18.4, 2.0, 1.0, 1.3, m.paper, 7)
    room.put('binh-chua-chay', W - .3, 20.8, -math.pi / 2)
    for u in (4.4, 10.8, 17.2):
        room.tubes([(u, 2.4 + k * 1.62) for k in range(21)], True, 'v', 4.2, 0, 1.5)
        for v in (5, 13, 21, 29):
            room.t([(u, v, 4.2), (u, v, 5.6)], .006, m.iron, 3)
    for u in (7.6, 14.0):
        for v in (6, 14, 22, 30):
            room.put('quat-tran', u, v, v, 4.6, 1, False)
    for v in (6.5, 17.0, 28.5):
        room.lamp(W / 2, v, 28, 14, h=3.8)
    room.view('xuong-lanh', 18.1, 34.6, .55, -.05)
    room.done()


def bodyshop(group, m):
    room = Room(group, m, 'xuong-dong-son', (113.24, 128.76, -290.76, -272.24), .05, 4.7, 'N')
    W, D = room.W, room.D
    room.ground(m.tile)
    two = (m.greyfloor, m.white)
    bay(room, .2, 5.6, 5.6, 17.8, .8, two)
    bay(room, 9.6, W - .2, 4.4, 17.8, -.8, two)
    glassoffice(room, 'F', 2.8, 4.8, W, doors=[(7.4, .95), (11.2, .95)], sill=1.0, head=2.1, top=2.8)
    room.on('F', 8.0, 13.0, 2.95, 3.65, .02, .06, m.cream)
    room.text('XƯỞNG THÂN VỎ VÀ SƠN Ô TÔ', 'F', 10.5, 3.42, 4.4, .20, m.ink, .07)
    room.text('KHOA CƠ KHÍ ĐỘNG LỰC', 'F', 10.5, 3.12, 2.8, .14, m.red, .07)
    # Buồng sơn xanh dương góc trái.
    room.b(.3, 4.5, .3, 4.2, 0, 2.75, m.azure, True)
    room.b(4.5, 4.52, .8, 3.7, .15, 2.55, m.sky)
    for v in (1.5, 3.0):
        room.b(4.52, 4.54, v - .48, v + .48, .1, 2.3, m.azure)
        room.b(4.54, 4.55, v - .26, v + .26, 1.1, 1.9, m.pane)
        room.b(4.55, 4.60, v + .34, v + .38, 1.0, 1.3, m.chrome)
    room.b(.6, 4.2, 4.2, 4.22, .3, 2.4, m.sky)
    room.t([(2.4, 2.2, 2.75), (2.4, 2.2, 4.6)], .28, m.steel, 12)
    # Cầu nâng xanh với xe cũ, hai thân xe trần.
    room.put('cau-xanh', 12.6, 7.6)
    room.put('xe3', 12.6, 7.6, math.pi / 2, .55, 1, False)
    room.block(11.7, 13.5, 5.4, 9.8, .4, 2.0)
    room.put('than-xe', 11.2, 13.4, .25)
    room.put('than-xe', 14.0, 14.0, -.1)
    # Bàn thép khung xanh, bàn gỗ dài, xe dụng cụ đỏ, bình khí.
    room.put('ban-thep', 2.4, 8.4, math.pi / 2)
    room.put('ban-thep', 2.4, 11.0, math.pi / 2)
    room.put('xe-do', 4.3, 10.2, 1.2)
    room.put('xe-do', 9.0, 12.0, .4)
    for v in (7.4, 9.0, 10.6):
        room.put('ban-go', 7.6, v, math.pi / 2)
        room.put('ghe-dai', 8.25, v, math.pi / 2)
    for u, v, mat in ((.5, 6.2, m.azure), (.82, 6.2, m.navy), (.5, 6.55, m.green)):
        room.t([(u, v, 0), (u, v, 1.25), (u, v, 1.36), (u, v, 1.45)], [.115, .115, .05, .03], mat, 12)
    room.block(.3, 1.0, 6.0, 6.7, 0, 1.4)
    room.put('ke-thep', .35, 14.0, math.pi / 2)
    room.put('ke-thep', .35, 16.1, math.pi / 2)
    room.put('quat-dung', 6.6, 4.0, 2.8)
    room.b(9.7, 10.5, 16.6, 17.2, 0, .5, m.red, True)
    room.poster('L', D - 12.2, 1.9, 1.0, 1.3, m.paper, 8)
    for u in (3.0, 7.7, 12.4):
        room.tubes([(u, 4.6 + k * 1.62) for k in range(8)], True, 'v', 4.1, 0, 1.5)
        for v in (6, 14):
            room.t([(u, v, 4.1), (u, v, 5.2)], .006, m.iron, 3)
    room.lamp(5.6, 7.6, 24, 12, h=3.7)
    room.lamp(10.0, 13.2, 24, 12, h=3.7)
    room.view('xuong-dong-son', 7.3, 16.4, -.28, -.05)
    room.done()


# ---------- Khu E: cơ khí, in, mô hình sản xuất ----------

def lathes(group, m):
    room = Room(group, m, 'xuong-co-khi', (-249.76, -214.24, -17.76, 23.9), .05, 5.4, 'N')
    W, D = room.W, room.D
    room.ground(m.terra)
    # Cột và dầm bê tông trắng theo nhịp răng cưa.
    step = 62 / 9
    for k in range(7):
        v = k * step - .24
        if k and v < D:
            room.b(0, W, v - .16, v + .16, 4.15, 4.75, m.plain)
        for u in (11.9, 23.7):
            if k and v < D:
                room.b(u - .19, u + .19, v - .19, v + .19, 0, 5.5, m.plain, True)
                room.b(u - .20, u + .20, v - .20, v + .20, 0, 1.3, m.pale)
                for s in (-1, 1):
                    room.t([(u + s * .15, v, 3.3), (u + s * 1.5, v, 4.2)], .09, m.plain, 4)
        for u in np.arange(3.0, W, 5.9):
            a, b = v + .24, min(D, v + .24 + step)
            if k < 7 and b - a > 2:
                room.poly([(u - .09, a, 7.5), (u + .09, a, 7.5), (u + .09, b, 5.35), (u - .09, b, 5.35)], m.plain)
    for a, b in ((12.3, 12.4), (14.5, 14.6), (24.1, 24.2), (26.3, 26.4)):
        room.line(a, b, 1.4, D - .8, m.yellow)
    for v in (6.2, 8.9):
        room.line(0, W, v, v + .1, m.yellow)
    rng = random.Random(19)
    for v in np.arange(11.2, D - 1.6, 3.25):
        for u in (3.0, 8.2):
            room.put('tien', u, v + (0 if u < 5 else .6), .0 if u < 5 else .0)
        for u in (17.0, 20.9):
            room.put('tien-kem', u, v + .3, math.pi if u > 18 else 0)
        for k, u in enumerate((28.6, 32.8)):
            kind = ('phay', 'may-xanh', 'may-xanh')[(int(v) + k) % 3]
            room.put(kind, u, v, 0 if k else math.pi)
    for k, u in enumerate((2.0, 3.4, 4.8, 6.2, 9.0, 10.2)):
        room.put('khoan', u, 1.0, math.pi)
    for u in (17.0, 20.0):
        room.put('may-xanh', u, 1.4, math.pi)
        room.put('may-xanh', u, 4.2)
    for u in (28.0, 31.0, 33.6):
        room.put('phay', u, 2.0, math.pi)
    for u in (3.0, 7.4):
        room.put('ban-khung-xanh', u, 4.4)
    for v in (12.0, 18.5, 25.0, 31.5, 37.5):
        room.put('ke-thep', .32, v + 1.6, math.pi / 2)
    room.put('tu-do', 11.0, 9.9, .2)
    room.put('binh-chua-chay', 23.7, 9.6)
    # Biển xanh treo dây, quạt trần, đèn tuýp nối dài.
    for u, v, word in ((6.0, 10.2, 'MÁY TIỆN 1'), (6.0, 27.0, 'MÁY TIỆN 1'), (19.0, 10.2, 'MÁY TIỆN 2'), (19.0, 27.0, 'MÁY TIỆN 2'), (30.6, 10.2, 'MÁY PHAY'), (30.6, 27.0, 'MÁY MÀI')):
        room.b(u - .75, u + .75, v - .015, v + .015, 3.25, 3.80, m.azure)
        for s in (-.6, .6):
            room.t([(u + s, v, 3.8), (u + s, v, 5.0)], .006, m.iron, 3)
        ob = lettering(group, 'KHU VỰC', Wall(room, 'B'), W - u, D - v - .02, room.floor_at + 3.67, .7, .12, m.white, room.kit.bold)
        ob['room'] = room.batch
        ob = lettering(group, word, Wall(room, 'B'), W - u, D - v - .02, room.floor_at + 3.43, 1.25, .19, m.white, room.kit.bold)
        ob['room'] = room.batch
    for u in (5.6, 13.4, 19.0, 25.2, 30.8):
        room.tubes([(u, 2 + k * 2.4) for k in range(17)], u not in (30.8,), 'v', 4.1, 0, 1.5)
    for u in (9.0, 21.5, 28.0):
        for v in (5, 15, 25, 35):
            room.put('quat-tran', u, v, v, 4.75, 1, False)
    # Tường: xám dưới, trắng trên, bảng nội quy.
    for f in 'FL':
        room.on(f, 0, Wall(room, f).length, 0, 1.3, 0, .010, m.pale)
    room.poster('F', 14.0, 2.4, 1.0, 1.4, m.azure, 1)
    for u, v in ((6, 7), (19, 14), (6, 24), (19, 31), (29, 21)):
        room.lamp(u, v, 27, 15, h=3.6)
    room.view('xuong-co-khi', 13.4, 9.6, 2.72, -.06)
    room.b(0, W, D, D + .2, 0, 5.6, m.plain)
    room.block(0, W, D, D + .2, 0, 6)
    room.done()


def hexagon(room, face, s, h, r, d, mat, inner):
    ring = lambda q: [(s + q * math.cos(k * math.pi / 3), h + q * math.sin(k * math.pi / 3)) for k in range(6)]
    a, b = ring(r), ring(inner)
    for k in range(6):
        j = (k + 1) % 6
        room.shape(face, [a[k], a[j], b[j], b[k]], d, mat)


def moulding(group, m):
    """Cơ khí máy 1: máy ép nhựa, bàn khuôn xanh, cẩu trục đen, tường lục giác."""
    room = Room(group, m, 'co-khi-may-1', (-235.9, -214.24, 24.12, 43.76), .05, 4.0, 'N')
    W, D, H = room.W, room.D, room.H
    room.ground(m.polish)
    room.top(m.ceiling)
    room.b(-.14, 0, 0, D, 0, H + .3, m.plain)
    room.block(-.14, 0, 0, D)
    for i in range(7):
        for j in range(6):
            u, v = W * (i + .5) / 7, D * (j + .5) / 6
            room.t([(u, v, H - .012), (u, v, H + .005)], .085, m.spot, 12)
    for f, marks in (('F', (3.0, 13.6)), ('L', (4.4, 12.6)), ('B', (6.0, 15.0))):
        L = Wall(room, f).length
        room.on(f, 0, L, 0, .55, 0, .012, m.azure)
        for s in marks:
            room.shape(f, [(s - 2.8, 1.0), (s + 2.8, 1.0), (s + 3.3, 1.5), (s + 3.3, 2.9), (s - 2.3, 2.9), (s - 2.8, 2.4)], .010, m.grey)
            hexagon(room, f, s + 1.6, 1.62, .52, .016, m.azure, .38)
            hexagon(room, f, s + .82, 1.18, .52, .018, m.white, .38)
            hexagon(room, f, s + 1.6, .78, .46, .018, m.azure, .33)
            room.shape(f, [(s - 2.6, .95), (s - .4, .95), (s - .1, .72), (s - .1, .66), (s - .45, .89), (s - 2.6, .89)], .016, m.azure)
            room.shape(f, [(s + 2.3, 2.35), (s + 3.6, 2.35), (s + 3.9, 2.62), (s + 3.9, 2.70), (s + 3.55, 2.43), (s + 2.3, 2.43)], .016, m.white)
        room.picture(f, marks[0] - .9, 1.72, .46, .46, m.logo, .02)
        room.text('CÔNG NGHỆ KHUÔN MẪU', f, marks[0] - 1.0, 1.32, 2.0, .15, m.white, .02)
    # Màn hình lớn, bàn điều khiển, nhóm bàn học.
    room.on('F', 7.4, 9.9, 1.15, 2.60, .01, .08, m.black)
    room.on('F', 7.46, 9.84, 1.21, 2.54, .08, .084, m.tv)
    for k in range(3):
        room.on('F', 7.7, 8.3, 1.35 + k * .38, 1.62 + k * .38, .084, .086, [m.azure, m.belt, m.cream][k])
        room.on('F', 8.4, 9.5, 1.50 + k * .38, 1.53 + k * .38, .084, .086, m.white)
    room.put('ban-may', 9.6, 2.2, math.pi)
    room.put('ghe-luoi', 9.6, 1.4, math.pi)
    for u in (2.0, 3.6, 5.2):
        for v in (4.6, 6.0, 7.4):
            room.put('ban', u, v)
            for s in (-.29, .29):
                room.put('ghe-hs', u + s, v + .42, s * .3)
    # Máy ép nhựa: thân trắng, cửa kính xanh, phễu, tay máy.
    u, v = 15.6, 6.4
    room.b(u - 3.0, u + 3.0, v - .75, v + .75, .0, .62, m.navy)
    room.b(u - 2.9, u - .5, v - .78, v + .78, .62, 1.72, m.white)
    room.b(u - .5, u + 1.6, v - .85, v + .85, .55, 1.95, m.white)
    room.b(u - .3, u + .8, v + .85, v + .87, .80, 1.78, m.azure)
    room.b(u - .15, u + .65, v + .87, v + .875, .95, 1.62, m.pane)
    room.b(u + 1.6, u + 3.0, v - .55, v + .55, .62, 1.35, m.white)
    room.t([(u + 1.6, v, 1.62), (u + 3.1, v, 1.62)], .20, m.chrome, 16)
    room.t([(u + 2.5, v, 1.75), (u + 2.5, v, 2.05), (u + 2.5, v, 2.55)], [.10, .16, .40], m.chrome, 16)
    room.t([(u + 2.5, v, 2.55), (u + 2.5, v, 2.72)], .42, m.white, 16)
    room.b(u - 2.6, u - 2.3, v - .1, v + .1, 1.72, 2.9, m.white)
    room.b(u - 2.6, u + .6, v - .10, v + .10, 2.75, 2.95, m.white)
    room.b(u + .2, u + .5, v - .10, v + 1.9, 2.95, 3.10, m.azure)
    room.b(u + .28, u + .42, v + 1.2, v + 1.35, 2.2, 3.0, m.black)
    room.t([(u + .3, v + .2, 3.1), (u + .6, v + .7, 3.45), (u + .4, v + 1.3, 3.1)], .05, m.black, 7)
    for k in range(9):
        room.t([(u + 1.7 + k * .12, v + .5, 1.3), (u + 1.8 + k * .10, v + .75, .9 - k * .03), (u + 1.6 + k * .14, v + .55, .3)], .014, m.black, 4)
    room.text('MÁY ÉP PHUN', 'F', u - 1.6, 1.30, 1.3, .16, m.azure, v + .795)
    room.block(u - 3.0, u + 3.0, v - .85, v + .9)
    room.b(u - 3.9, u - 3.2, v + .4, v + 1.5, .08, 1.05, m.azure, True)
    room.b(u - 3.85, u - 3.25, v + 1.5, v + 1.51, .5, .95, m.navy)
    # Băng tải lục trước máy.
    a, b, c = u - 1.8, u + 1.6, v + 1.9
    room.b(a, b, c - .55, c + .55, .84, .90, m.belt)
    for s in (-1, 1):
        room.b(a - .15, b + .15, c + s * .58 - .03, c + s * .58 + .03, .78, .94, m.chrome)
    for x in (a + .1, (a + b) / 2, b - .1):
        for s in (-1, 1):
            room.b(x - .03, x + .03, c + s * .5 - .03, c + s * .5 + .03, 0, .84, m.chrome)
        room.b(x - .02, x + .02, c - .5, c + .5, .25, .29, m.chrome)
    room.block(a - .15, b + .15, c - .6, c + .6, 0, .94)
    # Bàn khuôn, cẩu trục, xe nâng, kệ cam.
    room.put('ban-khuon', 11.6, 14.6, .0)
    room.put('ban-khuon', 14.4, 15.8, .0)
    room.put('cau-truc', 11.6, 14.6, math.pi / 2)
    for s in (-1, 1):
        room.block(11.5, 11.7, 14.6 + s * 1.25 - .1, 14.6 + s * 1.25 + .1)
    room.put('xe-nang', 6.6, 1.5, 2.6)
    for s in (3.2, 5.4):
        room.put('ke-cam', s, D - .5)
    room.put('ke-cam', 8.4, D - .5)
    room.put('thung', 1.0, 15.0, .3)
    for u0, u1, v0, v1 in ((8.0, 8.1, 3.2, 18.4), (.6, 8.0, 9.0, 9.1), (18.0, 18.1, 10.6, 18.4), (8.0, 18.1, 18.3, 18.4)):
        room.line(u0, u1, v0, v1, m.yellow)
    room.splitac('F', 5.0, 3.2)
    room.splitac('B', 10.6, 3.2)
    room.lamp(6.0, 5.4, 22, 12, h=3.4)
    room.lamp(14.4, 11.0, 24, 13, h=3.4)
    room.view('co-khi-may', 19.4, 13.4, .92, -.06)
    room.done()
    back = Room(group, m, 'co-khi-may-1', (-249.76, -236.04, 24.12, 43.76), .05, 4.0, 'N')
    back.ground(m.polish, walk=False)
    back.top(m.plain)
    for v in (3, 6, 9, 12, 15):
        back.put('ke-cam', 6.4, v, 0, 0, 1, False)
    back.done()


def pneumatic(group, m):
    """Phòng khí nén: bàn gỗ dài, tủ thực hành ngăn kéo, bình khí xanh, tường sơ đồ xanh nhạt."""
    room = Room(group, m, 'phong-khi-nen', (-181.76, -164.24, -2.9, 8.76), .05, 3.5, 'W')
    W, D, H = room.W, room.D, room.H
    room.ground(m.checker)
    room.top(m.silver)
    for i in range(int(W / .333)):
        for j in range(int(D / .333)):
            if (i + j) % 2 == 0:
                c, e, s = i * .3333, j * .3333, .028
                room.poly([(c - s, e, .004), (c, e + s, .004), (c + s, e, .004), (c, e - s, .004)], m.black, both=True)
    for f in 'FBLR':
        L = Wall(room, f).length
        gap = [(W - 9.0, W - 5.4)] if f == 'B' else []
        cursor = 0
        for a, b in [*gap, (L, L)]:
            room.on(f, cursor, a, 0, H, -.02, .010, m.lilac)
            room.on(f, cursor, a, .86, .96, .010, .016, m.azure)
            room.on(f, cursor, a, 0, .86, .010, .014, m.slate)
            cursor = b
    room.tubes([(u, v) for u in (3.6, 8.2) for v in (2.0, 5.6, 9.2, 12.8, 16.0)], True, 'v')
    # Tường sơ đồ hai bên.
    for f, title in (('L', 'HỆ THỐNG KHÍ NÉN'), ('R', 'SƠ ĐỒ XỬ LÝ KHÍ NÉN')):
        room.on(f, 3.4, 13.8, 1.15, 2.95, .010, .03, m.sky)
        room.on(f, 3.4, 13.8, 1.15, 1.42, .03, .032, m.white)
        room.text(title, f, 6.0, 2.70, 3.6, .22, m.ink, .034)
        rng = random.Random(14)
        spots = [(5.0, 1.9), (6.8, 2.2), (8.6, 1.75), (10.2, 2.35), (11.6, 1.8), (13.0, 2.4)]
        for (a, b), (c, d) in zip(spots, spots[1:]):
            q = math.dist((a, b), (c, d))
            nx, ny = (b - d) / q * .008, (c - a) / q * .008
            room.shape(f, [(a + nx, b + ny), (c + nx, d + ny), (c - nx, d - ny), (a - nx, b - ny)], .033, m.azure)
        for a, b in spots:
            room.disc(f, a, b, .30, .035, m.azure, 22)
            room.disc(f, a, b, .24, .037, m.white, 22)
            room.on(f, a - .13, a + .13, b - .07, b + .09, .037, .045, rng.choice([m.grey, m.iron, m.pale]))
            room.on(f, a + .02, a + .10, b + .09, b + .15, .037, .045, rng.choice([m.red, m.azure, m.black]))
    for k in range(5):
        v = 5.6 + k * 2.4
        room.put('ban-hop', 5.7, v, math.pi / 2)
        for s in (-1, 1):
            for d in (-.6, .6):
                room.put('ghe-go', 5.7 + s * .92, v + d, s * math.pi / 2)
    for k, v in enumerate((4.4, 8.2, 12.0)):
        for u, turn in ((.55, math.pi / 2), (W - .55, -math.pi / 2)):
            room.put('tu-smc', u, v, turn)
            room.b(u - .42, u + .42, v + 1.0, v + 2.5, 0, .74, m.orange, True)
            room.b(u - .44, u + .44, v + .98, v + 2.52, .74, .77, m.orange)
            room.b(u - .22, u + .22, v + 1.3, v + 1.8, .77, .86, m.steel)
            room.b(u - .20, u + .20, v + 1.95, v + 2.35, .77, 1.08, m.paper)
    room.put('binh-khi', 8.6, .6, math.pi)
    room.put('may-nen', 6.7, .75, math.pi)
    room.put('tu-lanh', 9.6, .6, math.pi)
    room.on('F', 1.6, 2.9, 1.5, 2.3, .01, .07, m.black)
    room.on('F', 1.65, 2.85, 1.55, 2.25, .07, .074, m.tv)
    room.poster('F', 4.2, 1.9, .7, 1.0, m.paper, 3)
    room.poster('F', 5.2, 1.9, .7, 1.0, m.lime, 4)
    room.put('ban-vang', 3.6, 2.2)
    room.put('ghe-go', 3.4, 2.95)
    room.put('ghe-go', 2.6, 2.0, math.pi / 2)
    room.put('ke-thep', 1.6, D - .4)
    room.put('ke-thep', W - 1.2, D - .4)
    room.splitac('L', 8.6, 3.05)
    room.splitac('R', 8.6, 3.05)
    room.lamp(W / 2, 5.0, 19, 11)
    room.lamp(W / 2, 12.4, 19, 11)
    room.view('khi-nen', 7.2, 16.2, .16, -.05)
    room.done()


def bottling(group, m):
    """Mô hình dây chuyền chiết rót: máy inox, băng tải lục chở chai, tủ khóa xám."""
    room = Room(group, m, 'day-chuyen', (-181.76, -164.24, -20.76, -3.1), .05, 3.7, 'W')
    W, D, H = room.W, room.D, room.H
    room.ground(m.lighttile)
    room.top(m.plain)
    room.b(0, W, D, D + .02, 0, 0.01, m.plain)
    room.on('L', 0, D, 0, H, -.10, .0, m.plain, True)
    for u in (4.4, 13.2):
        for v in (4.0, 9.6):
            room.b(u - .2, u + .2, v - .2, v + .2, 0, H, m.walltile, True)
    for u, v in ((3, 3), (8.8, 6), (14.4, 3), (3, 12), (8.8, 13), (14.4, 12)):
        room.fan(u, v)
    room.tubes([(u, v) for u in (5.8, 11.8) for v in (3.4, 8.8, 14.2)], True, 'u')
    room.put('chiet-rot', 7.0, 5.2)
    for k in range(3):
        room.put('bang-tai', 9.0 + k * 2.0, 5.2)
    room.put('dan-nhan', 14.6, 5.2)
    room.put('bang-tai', 5.0, 5.2)
    room.b(2.0, 4.0, 4.9, 5.5, .85, 1.35, m.steel, True)
    for u in (2.1, 3.9):
        room.b(u - .03, u + .03, 4.95, 5.45, 0, .85, m.steel)
    room.t([(3.0, 5.2, 1.35), (3.0, 5.2, 1.55)], [.1, .5], m.steel, 18)
    # Hầm co màng, thùng điện vàng, tủ xanh trắng để chai.
    room.b(9.0, 11.6, 8.0, 8.7, .78, 1.35, m.steel, True)
    for u in (9.2, 11.4):
        for v in (8.05, 8.65):
            room.b(u - .03, u + .03, v - .03, v + .03, 0, .78, m.steel)
    room.b(8.95, 9.0, 8.1, 8.6, .82, 1.2, m.black)
    room.b(12.4, 13.0, 8.2, 8.6, .55, 1.15, m.yellow, True)
    for u in (12.45, 12.95):
        room.b(u - .03, u + .03, 8.25, 8.55, 0, .55, m.black)
    room.b(14.2, 15.2, 8.0, 8.7, .1, .9, m.white, True)
    room.b(14.2, 14.65, 7.985, 8.0, .15, .82, m.azure)
    room.b(14.15, 15.25, 7.95, 8.75, .9, .93, m.azure)
    for a in range(6):
        for b in range(3):
            room.t([(14.3 + a * .16, 8.1 + b * .2, .93), (14.3 + a * .16, 8.1 + b * .2, 1.10), (14.3 + a * .16, 8.1 + b * .2, 1.17)], [.032, .032, .012], m.clear, 7)
    for v in (1.2, 3.1):
        room.put('tu-locker', .32, v, -math.pi / 2)
    for v in (7.4, 9.4, 11.4):
        room.put('ke-thep', .35, v, math.pi / 2)
    room.put('dieu-hoa-dung', .35, 5.9, -math.pi / 2)
    room.put('dieu-hoa-dung', W - .35, D - .8, math.pi / 2)
    room.b(.1, 1.1, 14.6, 15.6, 0, 1.2, m.card, True)
    room.put('chau-cay', 1.0, D - 1.0, 0, 0, 1.5)
    room.put('chau-cay', 1.9, D - .8, 1, 0, 1.2)
    room.put('ban-go', 2.6, 12.4)
    room.put('ghe-nhua', 2.2, 13.3)
    room.put('ghe-nhua', 3.0, 11.6)
    for s in (5.4, 14.4):
        room.put('may-nen', s, 13.2, .4)
    room.poster('L', D - 4.3, 2.7, 1.6, .7, m.azure, 6)
    room.lamp(6.4, 6.4, 20, 11)
    room.lamp(12.0, 12.0, 20, 11)
    room.view('day-chuyen', 10.2, 13.6, .10, -.06)
    room.done()


def printing(group, m):
    """Xưởng in: máy in offset bốn đơn vị, bàn ghép vàng, chân tường xanh dương."""
    room = Room(group, m, 'xuong-in', (-191.76, -182.24, -12.76, 8.76), .05, 3.9, 'N')
    W, D, H = room.W, room.D, room.H
    room.ground(m.greytile)
    room.top(m.ceiling)
    for v in (5.4, 10.8, 16.1):
        room.b(0, W, v - .15, v + .15, H - .35, H, m.plain)
    for f in 'FBLR':
        L = Wall(room, f).length
        gaps = [(D - 18.4, D - 15.2)] if f == 'L' else []
        cursor = 0
        for a, b in [*gaps, (L, L)]:
            room.on(f, cursor, a, 0, .98, 0, .012, m.azure)
            cursor = b
    room.tubes([(u, 1.2 + k * 2.4) for u in (2.6, 6.9) for k in range(9)], True, 'v')
    # Máy in lớn: bệ tôn nhám, bốn tháp nghiêng xám trắng, khối nạp giấy và bàn điều khiển.
    u0, u1 = W - 3.1, W - .7
    room.b(u0 - .75, u1, 1.6, 10.4, 0, .22, m.iron, True)
    for k in range(4):
        v = 3.3 + k * 1.62
        room.b(u0 + .05, u1, v - .46, v + .46, .22, .95, m.grey)
        a, b = v - .46, v + .30
        room.poly([(u0, a, .55), (u0, b, .55), (u0, b - .06, 2.0), (u0, a + .10, 2.2)], m.white)
        room.poly([(u0, a, .55), (u0, a + .10, 2.2), (u1, a + .10, 2.2), (u1, a, .55)], m.pale)
        room.poly([(u0, b, .55), (u0, b - .06, 2.0), (u1, b - .06, 2.0), (u1, b, .55)], m.pale)
        room.poly([(u0, a + .10, 2.2), (u0, b - .06, 2.0), (u1, b - .06, 2.0), (u1, a + .10, 2.2)], m.white)
        room.b(u0 + .15, u1 - .1, v + .30, v + 1.16, .95, 1.75, m.iron)
        for j in range(5):
            room.b(u0 + .14, u0 + .15, v + .34, v + 1.12, 1.0 + j * .14, 1.02 + j * .14, m.black)
        room.b(u0 - .01, u0, v - .30, v - .16, 1.72, 1.92, m.black)
        for j, mat in enumerate((m.lime, m.red)):
            room.b(u0 - .02, u0 - .01, v - .26, v - .20, 1.75 + j * .08, 1.80 + j * .08, mat)
    room.b(u0 + .1, u1, 1.75, 2.75, .22, 1.55, m.grey)
    room.b(u0 + .3, u1 - .2, 1.55, 1.75, .30, .85, m.paper)
    room.b(u0 + .1, u1, 9.5, 10.35, .22, 1.35, m.grey)
    room.t([(u0 + .1, 9.4, 1.4), (u0 + .1, 10.4, 1.9), (u0 + .1, 11.0, 1.7)], .05, m.black, 6)
    room.block(u0, u1, 1.6, 10.4)
    room.poly([(u0 - 1.6, 11.6, .92), (u0 + .2, 11.6, .92), (u0 + .2, 12.4, 1.12), (u0 - 1.6, 12.4, 1.12)], m.white)
    room.b(u0 - 1.55, u0 + .15, 11.7, 12.3, 0, .92, m.pale, True)
    room.b(u0 - .9, u0 - .3, 12.4, 12.45, 1.15, 1.55, m.black)
    # Bàn ghép vàng với ghế gỗ vàng.
    for u, v, turn in ((2.2, 6.0, 0), (2.2, 6.82, math.pi), (2.2, 8.2, 0), (2.2, 9.02, math.pi)):
        room.put('ban-vang', u, v, turn)
    for u, v, turn in ((1.6, 5.1, math.pi), (2.8, 5.1, math.pi), (.9, 6.4, -math.pi / 2), (3.5, 6.4, math.pi / 2), (.9, 8.6, -math.pi / 2), (3.5, 8.6, math.pi / 2), (1.7, 9.9, 0), (2.8, 9.9, 0)):
        room.put('ghe-vang', u, v, turn)
    room.put('may-in-nho', 7.6, 15.2, math.pi / 2)
    room.put('may-in-nho', 7.4, 18.6, math.pi / 2)
    room.put('ban-kinh', 5.0, 19.6, .2)
    room.put('ban-hop', 2.4, 20.5)
    room.b(1.6, 3.2, 20.1, 20.9, .76, .86, m.paper)
    room.put('ke-thep', 1.2, .35, math.pi)
    room.put('ke-thep', 3.2, .35, math.pi)
    room.put('tivi', 4.8, .8, math.pi)
    room.put('dieu-hoa-dung', .35, 2.2, -math.pi / 2)
    room.put('chau-cay', 4.2, 10.8)
    for a, b, c, d in ((4.55, 4.65, 1.2, 20.8), (.4, 4.6, 11.4, 11.5), (4.6, 5.6, 11.2, 11.3)):
        room.line(a, b, c, d, m.yellow)
    # Dải gạch bông gió trên cửa.
    room.on('B', 1.6, 7.6, 2.75, 3.20, .012, .02, m.redwood)
    for k in range(24):
        for j in range(2):
            room.on('B', 1.66 + k * .247, 1.82 + k * .247, 2.80 + j * .20, 2.94 + j * .20, .02, .024, m.white)
    room.poster('F', 6.6, 1.9, 1.4, .9, m.paper, 5)
    room.poster('B', 8.6, 1.8, .7, 1.0, m.azure, 5)
    room.lamp(3.2, 6.0, 20, 11, h=3.3)
    room.lamp(4.6, 15.4, 20, 11, h=3.3)
    room.view('xuong-in', 3.4, 15.4, -.42, -.06)
    room.done()


def studio(group, m):
    """Cơ khí máy 2 và 3 ở tầng trệt khối trắng: phòng xe tự hành phông xanh, phòng cơ điện tử."""
    F, H = .06, 3.05
    hall = Room(group, m, 'khoi-trang', (-179.2, -174.8, 21.3, 35.7), F, H, 'S')
    hall.ground(m.tile)
    hall.top(m.ceiling)
    hall.panels(1, 4, True)
    hall.lamp(2.2, 7, 15, 9)
    hall.poster('L', 9.0, 1.7, .8, 1.1, m.azure, 2)
    hall.poster('R', 6.0, 1.7, .8, 1.1, m.paper, 3)
    hall.put('chau-cay', .5, 1.0)
    hall.put('chau-cay', 3.9, 1.0)
    hall.text('KHOA CƠ KHÍ CHẾ TẠO MÁY', 'F', 2.2, 2.3, 3.0, .18, m.azure)
    hall.picture('F', 2.2, 1.6, .8, .8, m.logo)
    door = 24.6
    for x0, x1 in ((-179.35, -179.2), (-174.8, -174.65)):
        for z0, z1 in ((21.3, door - .75), (door + .75, 35.7)):
            span(hall.mesh, x0, x1, z0, z1, 0, 3.2, m.plain)
            solid(x0, x1, z0, z1)
        span(hall.mesh, x0, x1, door - .75, door + .75, 2.3, 3.2, m.plain)
    hall.done()
    # Máy 2: dãy máy tính bao quanh, khung truss và phông xanh cuối phòng.
    room = Room(group, m, 'co-khi-may-2', (-193.7, -179.35, 21.3, 35.7), F, H, 'W')
    W, D = room.W, room.D
    room.ground(m.herring)
    room.top(m.plain)
    room.panels(3, 4, True)
    for s in (0, W):
        room.b(s - .01, s + .01, 0, D, 0, H, m.plain)
    room.on('F', 0, W, 0, H, 0, .01, m.greenscreen)
    for s in (0, W - .02):
        room.b(s, s + .02, 0, 4.0, 0, H, m.greenscreen)
    room.b(.4, W - .4, .3, 3.9, .004, .012, m.pale)
    for u, v in ((.5, 4.3), (W - .5, 4.3), (4.9, 4.3), (W - 4.9, 4.3)):
        truss(room, (u, v, 0), (u, v, 2.8))
    truss(room, (.5, 4.3, 2.7), (W - .5, 4.3, 2.7))
    for u0, u1 in ((.7, 1.9), (W - 1.9, W - .7)):
        n = 9
        for k in range(n):
            a, b = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n
            room.poly([(a, 4.45 + (k % 2) * .10, .05), (b, 4.45 + ((k + 1) % 2) * .10, .05), (b, 4.45 + ((k + 1) % 2) * .10, 2.6), (a, 4.45 + (k % 2) * .10, 2.6)], m.greenscreen)
    for u in (5.0, 9.4):
        room.b(u - .8, u + .8, 4.55, 4.62, 1.65, 2.55, m.black)
        room.b(u - .77, u + .77, 4.62, 4.625, 1.68, 2.52, m.screen)
    for u in (2.0, 3.24, 4.48, 5.72, 8.68, 9.92, 11.16, 12.4):
        room.put('ban-may', u, 6.4, 0)
        room.put('ghe-luoi', u, 7.2, room.rng.uniform(-.4, .4))
        room.put('ban-may', u, 9.6, 0)
        room.put('ghe-luoi', u, 10.4, room.rng.uniform(-.4, .4))
    for u in (4.8, 6.04, 7.28, 8.52):
        room.put('ban-may', u, 13.0, 0)
        room.put('ghe-luoi', u, 13.75, room.rng.uniform(-.4, .4))
    for k, s in enumerate((3.4, 5.0)):
        room.poster('R', s + 3.6, 1.75, .8, 1.15, m.paper if k else m.red, 20 + k, m.black)
    room.text('PHÒNG NGHIÊN CỨU XE TỰ HÀNH', 'B', 9.4, 2.5, 3.4, .20, m.ink)
    room.splitac('L', 6.0, 2.45)
    room.lamp(W / 2, 5.4, 15, 9)
    room.lamp(W / 2, 11.0, 15, 9)
    glassdoor(room, 'B', W - (35.7 - door), 1.4, 2.2)
    room.view('co-khi-may-2', 2.7, 12.3, -.40, -.09)
    room.done()
    # Máy 3: trạm cơ điện tử trên sàn trắng, tường xanh nhạt, tranh công nghệ.
    room = Room(group, m, 'co-khi-may-3', (-174.65, -160.3, 21.3, 35.7), F, H, 'E')
    W, D = room.W, room.D
    room.ground(m.carpet)
    room.top(m.ceiling)
    room.panels(3, 4, False)
    for f in 'FLR':
        room.on(f, 0, Wall(room, f).length, 0, H, 0, .008, m.bluewall)
    room.b(1.2, W - 1.2, 3.4, 11.4, .004, .05, m.white)
    for s, mats in ((3.6, (m.navy, m.tangerine, m.cream)), (6.6, (m.navy, m.sky, m.azure)), (9.0, (m.navy, m.azure, m.sky))):
        w = 1.1 if s < 4 else .8
        room.on('F', s - w, s + w, 1.35, 2.25, .008, .05, m.black)
        room.on('F', s - w + .05, s + w - .05, 1.40, 2.20, .05, .054, mats[0])
        for k in range(14):
            a, r = k * 2.4, .06 + k * .018
            room.disc('F', s + r * 1.6 * math.cos(a), 1.8 + r * math.sin(a), .035, .056, mats[1 + k % 2], 7)
    for u, v, turn in ((3.0, 5.2, 0), (4.15, 5.2, 0), (5.3, 5.2, 0), (3.0, 9.2, math.pi), (4.15, 9.2, math.pi), (9.6, 9.0, math.pi), (10.75, 9.0, math.pi)):
        room.put('tram-co', u, v, turn, .05)
    room.put('tu-bao', 11.4, 5.4, 0, .05)
    room.put('tram-co', 10.2, 5.4, 0, .05)
    room.put('dieu-hoa-dung', W - .4, 1.6, math.pi / 2)
    room.put('quat-dung', 7.4, 6.0, 2.0, .05)
    for s in (4.6, 8.6):
        for f in 'LR':
            room.on(f, s - 1.3, s + 1.3, 1.0, 2.25, .01, .03, m.pale)
            room.on(f, s - 1.35, s + 1.35, 2.25, 2.33, .01, .07, m.chrome)
    for u in (5.6, 7.6, 9.6, 11.6):
        room.put('ban-may', u, 12.8, math.pi)
        room.put('ghe-luoi', u, 12.0, math.pi + .2)
    room.b(7.8, 9.4, 11.5, 11.56, 1.9, 2.8, m.black)
    room.b(7.83, 9.37, 11.49, 11.5, 1.93, 2.77, m.screen)
    room.lamp(4.4, 7.0, 14, 9)
    glassdoor(room, 'B', W - (door - 21.3), 1.4, 2.2)
    room.view('co-khi-may-3', 6.4, 10.6, .38, -.12)
    room.done()


def truss(room, a, b, size=.12):
    """Thanh giàn thép đen bốn ống có đan chéo."""
    m = room.m
    a, b = np.array(a, float), np.array(b, float)
    axis = (b - a) / np.linalg.norm(b - a)
    side = np.array([0, 1, 0]) if abs(axis[2]) > .9 else np.array([0, 0, 1])
    other = np.cross(axis, side)
    corners = [side * s + other * t for s in (-size, size) for t in (-size, size)]
    for c in corners:
        room.t([tuple(a + c), tuple(b + c)], .02, m.black, 5)
    n = int(np.linalg.norm(b - a) / .3)
    for k in range(n):
        p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
        for i, j in ((0, 1), (2, 3), (0, 2), (1, 3)):
            c, d = (corners[i], corners[j]) if k % 2 else (corners[j], corners[i])
            room.t([tuple(p + c), tuple(q + d)], .010, m.black, 4)


# ---------- Thư viện, sảnh F1 ----------

def library(group, m):
    rect = (-12.4, 21.05, -234.45, -217.80)
    room = Room(group, m, 'thu-vien', rect, .12, 2.92, 'N')
    W, D, H = room.W, room.D, room.H
    room.ground(m.whitetile)
    room.top(m.ceiling)
    x0, x1 = 2.2 - rect[0], 4.7 - rect[0]
    sx0, sx1 = -4.5 - rect[0], -2.5 - rect[0]  # cửa nam thông sang khối thang của vành Khu A
    # Lớp vách trong: ván vàng mật, ô kính tối, tranh đá quý.
    for f in 'FBLR':
        L = Wall(room, f).length
        cursor = 0
        for a, b in ([(x0, x1)] if f == 'F' else [(W - sx1, W - sx0)] if f == 'B' else []) + [(L, L)]:
            room.on(f, cursor, a, 0, H, -.05, .0, m.panel)
            room.on(f, cursor, a, 0, .12, 0, .03, m.dark)
            cursor = b
        if f in 'FB':
            for k in range(9):
                s = 1.9 + k * 3.7
                if f == 'F' and x0 - 1.4 < s < x1 + 1.4 or f == 'B' and W - sx1 - 2.4 < s < W - sx0 + 1.4:
                    continue
                room.on(f, s - .75, s + .75, 1.55, 2.60, .0, .03, m.kit.frame)
                room.on(f, s - .70, s + .70, 1.60, 2.55, .03, .036, m.kit.glass)
                room.on(f, s - .02, s + .02, 1.60, 2.55, .036, .05, m.kit.frame)
                if k % 3 == 0:
                    room.on(f, s + 1.35, s + 2.35, 1.85, 2.50, .0, .05, m.azure)
                    room.on(f, s + 1.42, s + 2.28, 1.92, 2.43, .05, .055, m.belt if k % 2 else m.sky)
    room.on('F', x0, x1, 2.45, H, -.05, .0, m.panel)
    room.on('B', W - sx1, W - sx0, 2.45, H, -.05, .0, m.panel)
    room.b(sx0, sx1, D - .02, D + .75, -.04, .004, m.threshold)
    level(-4.5, -2.5, -217.95, -216.9, .14)
    for a, b, c, d in ((-.3, x0, -.53, 0), (x1, W + .3, -.53, 0), (-.3, sx0, D, D + .38), (sx1, W + .3, D, D + .38), (-.3, 0, 0, D), (W, W + .3, 0, D)):
        room.block(a, b, c, d)
    # Cột trắng.
    for u in (7.2, 13.6, 20.0, 26.4):
        for v in (5.6, 11.4):
            room.b(u - .2, u + .2, v - .2, v + .2, 0, H, m.plain, True)
    # Đèn tuýp nối dài và quạt.
    for v in (2.6, 8.4, 14.2):
        room.tubes([(1.4 + k * 1.75, v) for k in range(18)], True, 'u')
    for u in (4, 10.6, 17, 23.4, 30):
        for v in (5.6, 11.4):
            room.fan(u, v)
    # Kệ sách hai mặt ở nửa đông, biển dãy.
    for k in range(9):
        u = 17.6 + k * 1.72
        for v in (8.4, 12.2):
            room.put('ke-sach', u, v, math.pi / 2)
        room.b(u - .30, u + .30, 6.60, 6.66, 2.06, 2.34, m.azure)
        room.text(('GIÁO TRÌNH', 'THAM KHẢO', 'CƠ KHÍ', 'ĐIỆN - ĐIỆN TỬ', 'HÓA HỌC', 'XÂY DỰNG', 'KINH TẾ', 'NGOẠI NGỮ', 'LUẬN VĂN')[k], 'B', W - u, 2.24, .5, .07, m.white, D - 6.59)
        room.text(f'DÃY {k + 1}', 'B', W - u, 2.13, .32, .07, m.white, D - 6.59)
    # Bàn đọc phía tây.
    rng = random.Random(34)
    for u in (2.0, 5.2, 8.9, 12.0):
        for v in (4.0, 7.8, 10.2, 12.9, 15.3):
            if u < 6 and v < 4.5 or u == 8.9 and v > 12:
                continue
            room.put('ban-doc', u, v)
            for a in (-.45, .45):
                for s in (-1, 1):
                    if rng.random() < .85:
                        room.put('ghe-go', u + a, v + s * (.72 + rng.uniform(0, .08)), (0 if s > 0 else math.pi) + rng.uniform(-.15, .15))
            if rng.random() < .5:
                room.b(u - .3, u - .08, v - .15, v + .15, .755, .80, rng.choice([m.azure, m.cream, m.redwood]))
                room.b(u - .28, u - .10, v - .13, v + .13, .80, .83, rng.choice([m.paper, m.navy, m.lime]))
    # Quầy thủ thư, cổng từ, cây, máy lạnh đứng, xe đẩy sách.
    for u in (21.4, 23.9):
        room.put('quay', u, 2.4, math.pi)
    room.put('ghe-tua', 21.4, 1.3, math.pi)
    room.put('ghe-tua', 23.9, 1.3, math.pi)
    room.put('quay', 27.6, 2.4, math.pi)
    for u in (x0 - .3, x1 + .3):
        room.put('chau-cay', u, 1.1, 0, 0, 1.15)
    for u in (x0 + .35, x1 - .35):
        room.b(u - .10, u + .10, 2.0, 3.1, 0, .98, m.steel, True)
        room.b(u - .11, u + .11, 1.98, 3.12, .98, 1.02, m.black)
    for u in (1.0, 32.4):
        room.put('dieu-hoa-dung', u, .35, math.pi)
    room.put('tu-kinh', 30.6, .35, math.pi)
    room.put('tu-kinh', 31.6, .35, math.pi)
    for k in range(4):
        room.put('ban-may', 7.6 + k * 1.25, .75, math.pi)
        room.put('ghe-luoi', 7.6 + k * 1.25, 1.6, 0)
    room.b(19.2, 20.0, 4.2, 4.6, .15, .85, m.pale, True)
    for k in range(6):
        room.b(19.25 + k * .12, 19.35 + k * .12, 4.25, 4.55, .85, 1.10, [m.azure, m.paper, m.redwood, m.cream, m.lime, m.navy][k])
    room.text('THƯ VIỆN · TRUNG TÂM HỌC LIỆU', 'F', 25.4, 2.76, 4.2, .15, m.ink, .01)
    room.lamp(5.2, 8.4, 17, 11)
    room.lamp(14.6, 5.2, 16, 10)
    room.lamp(24.4, 4.6, 15, 10)
    room.view('trong-thu-vien', x0 + .55, 4.5, -2.62, -.05)
    room.done()
    # Vỏ cửa ngoài: khung nhôm quanh ô cắt và mái hắt.
    door = Mesh('Cửa thư viện', group)
    side = Side((2.2, 4.7, -234.9, -230), 'N')
    for a, b in ((-.06, .04), (2.46, 2.56)):
        side.box(door, a, b, -.45, .24, 0, 2.55, m.kit.frame)
    side.box(door, -.06, 2.56, -.45, .24, 2.45, 2.56, m.kit.frame)
    side.box(door, -.2, 2.7, .0, .95, -.02, .12, m.kit.concrete)
    side.box(door, .85, 1.65, .02, .16, 2.68, 2.80, m.kit.warm)
    door.finish()
    lamps.append([3.45, 2.9, -235.9, 18, 10, 'ffd9a8'])
    level(2.0, 4.9, -235.95, -234.3, .12)


def lounge(group, m):
    """Sảnh F1: sàn gỗ đỏ uốn lượn, cụm ghế tròn vàng, xanh lá, xanh dương."""
    room = Room(group, m, 'sanh-f1', (76.3, 119.7, -169.7, -152.3), .30, 4.05, 'N')
    room.b(0, room.W, 0, room.D - .3, .001, .004, m.tile)
    room.b(0, room.W, 0, room.D, 4.042, 4.048, m.ceiling)
    for a, b, low in ((0, 4.85, 0), (4.85, 6.55, 2.6), (6.55, 28.85, 0), (28.85, 30.55, 2.6), (30.55, room.W, 0)):  # chừa hai cửa buồng thang
        room.on('F', a, b, low, 4.04, 0, .012, m.wall)
    room.view('sanh-f1', 6.6, 16.1, -.92, -.08)
    rng = random.Random(32)
    for cu, cv, r in ((7.4, 9.6, 2.6), (36.0, 9.6, 2.6), (13.2, 13.0, 2.2), (30.2, 13.0, 2.2)):
        ring = []
        for k in range(40):
            a = k * math.tau / 40
            q = r * (1.18 + .10 * math.sin(3 * a + cu) + .05 * math.sin(5 * a))
            ring.append((cu + q * math.cos(a), cv + q * math.sin(a), .012))
        room.poly(ring, m.planks)
        room.poly([(cu + (u - cu) * 1.02, cv + (v - cv) * 1.02, .008) for u, v, _ in ring], m.dark)
        skip = rng.randrange(12)
        for k in range(12):
            if k in (skip, (skip + 1) % 12, (skip + 6) % 12) or r < 2.4 and k in ((skip + 2) % 12, (skip + 7) % 12):
                continue
            a = k * math.tau / 12
            sofa(room, cu, cv, a, ('sofa-vang', 'sofa-la', 'sofa-xanh')[(k // 2 + int(cu)) % 3])
        room.put('ban-tron', cu, cv, 0, 0, 1.15)
    for u in (4, 13, 22, 31, 39.6):
        for v in (4.6, 11.2):
            room.fan(u, v)
    room.on('F', 15.0, 28.4, 0, .02, 9.4, 9.42, m.dark)
    room.done()


def sofa(room, cu, cv, a, kind):
    """Múi ghế: tâm vòng ở (cu, cv), mặt ghế quay vào bàn."""
    # Vật mẫu có tâm vòng tại v = 0 lệch 0; lưng ở phía v dương.
    x, z = room.at(cu, cv)
    yaw = room.yaw + a
    props.setdefault(kind, []).append([round(x, 2), round(z, 2), round(yaw, 3), 1, room.floor_at])
    u, v = cu + 1.42 * math.sin(a), cv + 1.42 * math.cos(a)
    room.block(u - .36, u + .36, v - .36, v + .36, 0, .92)


def build(group, kit):
    m = Decor(kit)
    with moved(group, 0, -33):  # khớp độ dời của Khu B trong layout.json
        rooms_b(group, m)
        library(group, m)
    diesel(group, m)
    gasoline(group, m)
    chassis(group, m)
    cooling(group, m)
    bodyshop(group, m)
    lathes(group, m)
    moulding(group, m)
    pneumatic(group, m)
    bottling(group, m)
    printing(group, m)
    studio(group, m)
    lounge(group, m)
    return group, m
