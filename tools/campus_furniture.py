"""Bàn ghế, máy móc và thiết bị đặt lặp trong lớp học, xưởng và phòng thí nghiệm.

Mỗi mẫu dựng ở gốc tọa độ, viết theo trục phòng: u sang phải, v lùi về cuối phòng, h lên cao.
Người dùng ghế hay máy quay mặt về phía v âm (phía bảng). Hình dáng, màu sơn và cỡ vật
đối chiếu ảnh lớp học chụp tháng 11–12/2026 và các phòng thực hành trong tour VR360.
"""
import math
import random

import numpy as np

import campus_parts as parts
from campus_mesh import Mesh, surface

# Vùng chiếm chỗ (u0, u1, v0, v1, cao) dùng cho va chạm. Vật không có tên ở đây thì đi xuyên qua được.
FOOT = {
    'ban': (-.60, .60, -.25, .24, .75), 'ghe-hs': (-.21, .21, -.20, .24, .46), 'ban-gv': (-.75, .75, -.30, .30, .76), 'ghe-tua': (-.27, .27, -.26, .28, .5),
    'ban-go': (-.80, .80, -.35, .35, .76), 'ghe-dai': (-.78, .78, -.14, .14, .46), 'don-go': (-.17, .17, -.17, .17, .5), 'ban-do': (-1.2, 1.2, -.45, .45, .86),
    'ban-khung-xanh': (-.80, .80, -.40, .40, .84), 'ban-thep': (-1.25, 1.25, -.68, .68, .88), 'xe-do': (-.38, .38, -.21, .21, .95), 'tu-do': (-.36, .36, -.26, .26, 1.05),
    'ke-thep': (-.92, .92, -.24, .24, 1.9), 'ke-go': (-.92, .92, -.22, .22, 1.5), 'ke-cam': (-1.0, 1.0, -.34, .34, 2.0),
    'tien': (-1.35, 1.35, -.58, .55, 1.45), 'tien-kem': (-1.2, 1.2, -.50, .50, 1.35), 'may-xanh': (-.75, .75, -.45, .45, 1.15), 'phay': (-.75, .75, -.75, .75, 2.1), 'khoan': (-.28, .28, -.35, .35, 2.0),
    'mo-hinh-cam': (-.52, .52, -.36, .36, 1.05), 'mo-hinh-xanh': (-.52, .52, -.36, .36, 1.05), 'dong-co': (-.60, .60, -.42, .42, 1.25), 'ban-dieu-khien': (-.95, .95, -.45, .45, 1.15),
    'cau-vang': (-1.62, 1.62, -.22, .22, 2.9), 'cau-xanh': (-1.62, 1.62, -.22, .22, 2.9), 'van': (-.95, .95, -2.35, 2.35, 2.0), 'than-xe': (-.85, .85, -2.1, 2.1, 1.5),
    'dan-nong': (-.55, .55, -.32, .32, 1.7), 'tu-kinh': (-.50, .50, -.24, .24, 1.9), 'tu-mat': (-.42, .42, -.36, .36, 2.0), 'quat-dung': (-.25, .25, -.25, .25, 1.6),
    'bang-dung': (-1.0, 1.0, -.28, .28, 1.95), 'tivi': (-.75, .75, -.30, .30, 1.8), 'ban-vang': (-.80, .80, -.40, .40, .75), 'ghe-vang': (-.22, .22, -.22, .24, .47), 'ghe-go': (-.22, .22, -.22, .24, .47),
    'ban-khuon': (-1.2, 1.2, -.60, .60, .95), 'cau-truc': None, 'xe-nang': (-.40, .40, -.75, .55, 1.95), 'ban-may': (-.62, .62, -.34, .30, .78), 'ghe-luoi': (-.28, .28, -.28, .28, .5),
    'tram-co': (-.55, .55, -.42, .42, 1.6), 'tu-bao': (-.62, .62, -.62, .62, 2.0), 'dieu-hoa-dung': (-.28, .28, -.20, .20, 1.85), 'chiet-rot': (-1.0, 1.0, -.62, .62, 2.1), 'dan-nhan': (-.50, .50, -.45, .45, 2.05),
    'bang-tai': (-1.0, 1.0, -.16, .16, .98), 'tu-locker': (-.90, .90, -.24, .24, 1.85), 'ban-hop': (-1.2, 1.2, -.60, .60, .76), 'tu-smc': (-.55, .55, -.40, .40, 1.25), 'binh-khi': (-.34, .34, -.34, .34, 2.1), 'may-nen': (-.85, .85, -.45, .45, 1.2),
    'ban-xam': (-1.2, 1.2, -.42, .42, .78), 'ban-plc': (-1.2, 1.2, -.62, .62, .82), 'tu-go': (-.95, .95, -.24, .24, 2.0), 'ban-lanh-dao': (-.80, .80, -.40, .40, .78), 'bang-trang': (-.95, .95, -.30, .30, 1.95), 'ban-ngan': (-.95, .95, -.42, .42, 1.12),
    'ban-hoa': (-1.25, 1.25, -.72, .72, .92), 'ghe-nhua': (-.17, .17, -.17, .17, .46), 'tu-hut': (-.65, .65, -.42, .42, 2.2), 'tu-say': (-.36, .36, -.36, .36, 1.05), 'tu-lanh': (-.32, .32, -.33, .33, 1.7),
    'ke-sach': (-1.5, 1.5, -.30, .30, 2.05), 'ban-doc': (-.90, .90, -.45, .45, .76), 'quay': (-1.2, 1.2, -.36, .36, 1.1), 'chau-cay': (-.24, .24, -.24, .24, 1.2), 'tu-dien': (-.45, .45, -.32, .32, 1.55),
    'sofa': None, 'ban-tron': (-.45, .45, -.45, .45, .5), 'binh-chua-chay': (-.12, .12, -.10, .10, .6), 'dan-pin': (-.95, .95, -1.1, .9, 1.5), 'thung': (-.45, .45, -.32, .32, .7),
    'may-in-nho': (-1.0, 1.0, -.62, .62, 1.75), 'ban-kinh': (-.70, .70, -.45, .45, .85),
}


class Paint:
    """Bảng màu sơn, gỗ, kim loại. Màu ghi theo hệ tuyến tính; chỉ dùng ba độ nhám để gộp được lưới."""
    def __init__(self):
        flat = lambda name, color, rough=.5, metal=0.0, double=False: surface('Nội thất · ' + name, color, rough, metal=metal, double=double)
        self.oak = flat('mặt bàn vân gỗ sáng', (.66, .54, .40))
        self.edge = flat('viền nhựa xám', (.17, .19, .21))
        self.white = flat('khung sơn trắng', (.72, .73, .73))
        self.black = flat('nhựa đen', (.016, .016, .018))
        self.blue = flat('nhựa xanh dương', (.012, .135, .42))
        self.cloth = flat('nệm xanh', (.010, .14, .40), .75)
        self.orange = flat('gỗ vàng cam', (.60, .265, .060))
        self.honey = [self.orange, flat('gỗ vàng cam sẫm', (.50, .205, .042)), flat('gỗ vàng cam nhạt', (.66, .315, .085)), flat('gỗ vàng cam vừa', (.56, .238, .050))]
        self.dark = flat('gỗ nâu sậm', (.135, .045, .020))
        self.redwood = flat('gỗ nâu đỏ', (.34, .075, .022))
        self.redtop = flat('mặt bàn đỏ', (.33, .010, .012), .25)
        self.red = flat('sơn đỏ', (.50, .012, .012))
        self.palegreen = flat('khung xanh nhạt', (.42, .54, .50))
        self.tangerine = flat('sơn cam', (.82, .125, .015))
        self.azure = flat('sơn xanh lam', (.008, .125, .40))
        self.navy = flat('sơn xanh đen', (.012, .020, .055))
        self.teal = flat('sơn xanh ngọc', (.055, .30, .24))
        self.green = flat('sơn xanh lá máy', (.050, .190, .070))
        self.lime = flat('sơn lục chuối', (.22, .52, .04))
        self.belt = flat('băng tải xanh', (.012, .33, .14))
        self.yellow = flat('sơn vàng', (.78, .46, .020))
        self.amber = flat('gỗ vàng tươi', (.80, .42, .035))
        self.grey = flat('sơn xám', (.33, .35, .36))
        self.pale = flat('sơn xám sáng', (.52, .54, .54))
        self.cream = flat('sơn kem', (.62, .57, .46))
        self.chrome = flat('mạ sáng', (.60, .62, .63), .25, .6)
        self.steel = flat('inox', (.50, .52, .53), .25, .6)
        self.iron = flat('thép sậm', (.085, .088, .095), .5, .6)
        self.alloy = flat('gang nhôm', (.30, .31, .32), .5, .6)
        self.rust = flat('thép trần ố', (.20, .165, .135), .5, .6)
        self.rubber = flat('cao su', (.014, .014, .015), .75)
        self.screen = flat('màn hình tắt', (.006, .007, .009), .25)
        self.pane = flat('kính tủ', (.055, .085, .095), .25)
        self.board = flat('bảng xanh', (.012, .105, .070))
        self.paper = flat('giấy', (.70, .69, .63), .75)
        self.card = flat('thùng giấy', (.36, .215, .105), .75)
        self.granite = flat('đá granite', (.26, .215, .195), .25)
        self.leaf = flat('lá cây', (.045, .145, .030), .75, double=True)
        self.lemon = flat('nệm vàng', (.80, .42, .02))
        self.apple = flat('nệm xanh lá', (.32, .55, .03))
        self.amberglass = flat('chai nâu', (.12, .035, .008), .25)
        self.clear = flat('chai trong', (.42, .50, .50), .25)
        self.ink = flat('chữ xanh đậm', (.010, .035, .16))


class Item:
    """Một vật mẫu. `lod` rỗng nghĩa là dùng chung cho gần và xa.

    `out` là đồ ngoài trời (thấy được từ trên cao); `near`, `reach` là khoảng cách đổi sang bản xa và thôi vẽ.
    """
    def __init__(self, group, kind, lod='', *, out=False, near=None, reach=None):
        self.group, self.kind, self.lod = group, kind, lod
        self.tags = {} if out else {'indoor': True}
        self.tags |= {name: value for name, value in (('near', near), ('reach', reach)) if value}
        self.mesh = Mesh(f'mau · {kind} · {lod or "chung"}', group)

    def b(self, u0, u1, v0, v1, h0, h1, mat):
        self.mesh.span(((min(u0, u1), max(u0, u1)), (-max(v0, v1), -min(v0, v1)), (h0, h1)), mat)

    def planks(self, u0, u1, v0, v1, h0, h1, tones, wide=.115):
        """Mặt gỗ ghép thanh: mỗi thanh một sắc độ, chạy theo cạnh dài."""
        long_u = u1 - u0 >= v1 - v0
        a, b = (v0, v1) if long_u else (u0, u1)
        n = max(2, round((b - a) / wide))
        for k in range(n):
            p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
            mat = tones[(k * 5 + n) % len(tones)]
            self.b(*((u0, u1, p, q) if long_u else (p, q, v0, v1)), h0, h1, mat)

    def t(self, points, radius, mat, sides=6):
        self.mesh.tube([(u, -v, h) for u, v, h in points], radius, mat, sides)

    def c(self, u, v, h0, h1, radius, mat, sides=10):
        self.t([(u, v, h0), (u, v, h1)], radius, mat, sides)

    def cu(self, u0, u1, v, h, radius, mat, sides=10):
        self.t([(u0, v, h), (u1, v, h)], radius, mat, sides)

    def cv(self, v0, v1, u, h, radius, mat, sides=10):
        self.t([(u, v0, h), (u, v1, h)], radius, mat, sides)

    def poly(self, points, mat, both=False):
        q = [(u, -v, h) for u, v, h in points]
        self.mesh.sheet(q, mat)
        if both:
            self.mesh.sheet(q[::-1], mat)

    def loft(self, a, b, mat):
        """Khối nối hai vòng điểm cùng số đỉnh, tự quay mặt ra ngoài."""
        ring = [(u, -v, h) for u, v, h in [*a, *b]]
        n = len(a)
        faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        q = np.array(ring)
        centre = q.mean(0)
        volume = sum(np.dot(q[f[0]] - centre, np.cross(q[f[k]] - centre, q[f[k + 1]] - centre)) for f in faces for k in range(1, len(f) - 1))
        self.mesh.add(ring, faces if volume > 0 else [f[::-1] for f in faces], mat)

    def along_u(self, profile, u0, u1, mat):
        """Kéo dài mặt cắt [(v, h)] theo bề ngang."""
        self.loft([(u0, v, h) for v, h in profile], [(u1, v, h) for v, h in profile], mat)

    def along_v(self, profile, v0, v1, mat):
        self.loft([(u, v0, h) for u, h in profile], [(u, v1, h) for u, h in profile], mat)

    def slab(self, profile, h0, h1, mat):
        """Tấm phẳng theo mặt bằng [(u, v)]."""
        self.loft([(u, v, h0) for u, v in profile], [(u, v, h1) for u, v in profile], mat)

    def legs(self, u, v, h, size, mat, rail=None, top=None):
        """Bốn chân vuông, có thể thêm đố giằng ở cao độ `rail`."""
        for a in (-u, u):
            for b in (-v, v):
                self.b(a - size, a + size, b - size, b + size, 0, h, mat)
        for level in [r for r in (rail, top) if r is not None]:
            for b in (-v, v):
                self.b(-u, u, b - size * .8, b + size * .8, level, level + size * 1.6, mat)
            for a in (-u, u):
                self.b(a - size * .8, a + size * .8, -v, v, level, level + size * 1.6, mat)

    def wheels(self, u, v, mat, radius=.05):
        for a in (-u, u):
            for b in (-v, v):
                self.cu(a - .02, a + .02, b, radius, radius, mat, 8)

    def done(self):
        """Đổi vật liệu một màu sang màu đỉnh để mỗi vật mẫu chỉ còn một đến ba lượt vẽ."""
        import bpy
        ob = self.mesh.finish()
        p, normal, uv, slot, materials = parts.soup(ob, bpy.context.evaluated_depsgraph_get())
        bins = {}
        for index, mat in enumerate(materials):
            mask = slot == index
            if mask.any():
                target, color = parts.describe(mat, {})
                bins.setdefault(target.name, []).append((p[mask], normal[mask], uv[mask], None if color is None else np.tile(color, (mask.sum(), 1))))
        bpy.data.objects.remove(ob, do_unlink=True)
        for k, (name, found) in enumerate(sorted(bins.items())):
            tint = None if found[0][3] is None else np.concatenate([f[3] for f in found])
            parts.write_mesh(f'mau · {self.kind} · {self.lod or "chung"} · {k}', self.group, *(np.concatenate([f[i] for f in found]) for i in range(3)), tint,
                             bpy.data.materials[name], proto=self.kind, part=str(k), **self.tags, **({'lod': self.lod} if self.lod else {}))


def spread(rng, u0, u1, step):
    u = u0
    while u < u1 - step * .4:
        w = min(step * rng.uniform(.6, 1.3), u1 - u)
        yield u, u + w
        u += w


def clutter(item, m, rng, u0, u1, v0, v1, h, count, size=.16, mats=None):
    """Chi tiết máy, dụng cụ nằm rải trên mặt bàn."""
    mats = mats or [m.alloy, m.iron, m.alloy, m.rust, m.red, m.azure]
    for _ in range(count):
        u, v = rng.uniform(u0, u1), rng.uniform(v0, v1)
        a, b, c = (rng.uniform(.3, 1) * size for _ in range(3))
        mat = rng.choice(mats)
        if rng.random() < .4:
            item.c(u, v, h, h + c, a * .5, mat, 9)
        elif rng.random() < .3:
            item.cu(u - a, u + a, v, h + b * .35, b * .35, mat, 8)
        else:
            item.b(u - a / 2, u + a / 2, v - b / 2, v + b / 2, h, h + c * .8, mat)


def engine(i, m, base, rng, paint=None):
    """Cụm động cơ trên giá: lốc máy, nắp giàn cò, puly, quạt, ống xả."""
    paint = paint or m.alloy
    i.b(-.34, .30, -.20, .20, base, base + .34, m.alloy)
    i.b(-.31, .27, -.15, .13, base + .34, base + .52, paint)
    i.b(-.28, .24, -.10, .08, base + .52, base + .58, m.iron)
    i.b(-.30, .26, -.16, .16, base - .12, base, m.iron)
    i.cu(.30, .36, 0, base + .12, .11, m.iron, 14)
    i.cu(.30, .355, -.14, base + .34, .06, m.alloy, 12)
    i.cu(.30, .355, .13, base + .30, .05, m.alloy, 12)
    for k in range(5):
        a = k * math.tau / 5
        i.poly([(.40, 0, base + .22), (.405, .16 * math.cos(a), base + .22 + .16 * math.sin(a)), (.415, .16 * math.cos(a + .5), base + .22 + .16 * math.sin(a + .5))], m.black, True)
    for k in range(4):
        u = -.24 + k * .14
        i.t([(u, .13, base + .42), (u, .24, base + .38), (u + .02, .27, base + .22)], .022, m.rust)
        i.t([(u, -.14, base + .46), (u, -.23, base + .52), (u + .05, -.25, base + .44)], .02, m.alloy)
    i.cu(-.22, .24, .27, base + .20, .03, m.rust, 8)
    i.cu(-.55, -.34, 0, base + .14, .13, m.alloy, 12)
    i.c(-.12, -.27, base + .05, base + .24, .05, m.azure, 9)


def build(group):
    """Dựng toàn bộ vật mẫu trong nhà vào Collection đang xuất."""
    m = Paint()
    new = lambda kind, lod='': Item(group, kind, lod)
    R = random.Random

    # ---------- Lớp học, theo ảnh chụp Khu A ----------

    for lod in ('near', 'far'):
        near = lod == 'near'
        i = new('ban', lod)
        i.b(-.595, .595, -.235, .235, .728, .750, m.oak)
        if near:
            for v in (-.247, .235):
                i.b(-.605, .605, v, v + .012, .715, .752, m.edge)
            for u in (-.607, .595):
                i.b(u, u + .012, -.247, .247, .715, .752, m.edge)
            for u in (-.36, .36):  # rãnh để bút
                i.b(u - .13, u + .13, -.243, -.205, .750, .757, m.edge)
            for s in (-1, 1):
                u = s * .53
                i.t([(u, .22, .035), (u, -.10, .035), (u, -.185, .06), (u, -.215, .14), (u, -.175, .42), (u, -.135, .63), (u, -.07, .70), (u, .20, .71)], .021, m.white)
                i.t([(u, .10, .036), (u, .265, .030)], .029, m.black)
                i.t([(u, -.215, .028), (u, -.12, .036)], .029, m.black)
            i.b(-.53, .53, -.155, -.135, .40, .64, m.white)  # tấm chắn trước
            i.cu(-.53, .53, -.02, .055, .015, m.white, 6)
            for k in range(6):  # giỏ lưới dưới mặt bàn
                i.b(-.50, .50, -.12 + k * .055, -.116 + k * .055, .595, .599, m.white)
            for k in range(9):
                i.b(-.48 + k * .12, -.476 + k * .12, -.12, .155, .595, .599, m.white)
            i.b(-.50, .50, .155, .159, .595, .64, m.white)
        else:
            for u in (-.55, .51):
                i.b(u, u + .04, -.20, -.15, .03, .72, m.white)
                i.b(u, u + .04, -.22, .26, .0, .05, m.black)
            i.b(-.53, .53, -.155, -.135, .40, .64, m.white)
        i.done()
        i = new('ghe-hs', lod)
        if near:
            i.slab([(-.19, -.19), (-.12, -.215), (.12, -.215), (.19, -.19), (.21, -.10), (.20, .15), (.14, .19), (-.14, .19), (-.20, .15), (-.21, -.10)], .435, .462, m.blue)
            # Lưng ghế uốn cong, có khe tay cầm.
            us, hs = [-.215, -.15, -.085, 0, .085, .15, .215], [.565, .66, .745, .785, .85]
            at = lambda u, h, d: (u, .185 + (h - .56) * .22 - (u / .215) ** 2 * .045 + d, h - (abs(u) / .215) ** 3 * (.03 if h > .8 else 0))
            for a in range(6):
                for c in range(4):
                    if c == 2 and 2 <= a <= 3:
                        continue
                    quad = [(us[a], hs[c]), (us[a + 1], hs[c]), (us[a + 1], hs[c + 1]), (us[a], hs[c + 1])]
                    i.poly([at(u, h, 0) for u, h in quad][::-1], m.blue)
                    i.poly([at(u, h, .024) for u, h in quad], m.blue)
            edge = [(u, hs[-1]) for u in us]
            for (u0, h0), (u1, h1) in zip(edge, edge[1:]):
                i.poly([at(u0, h0, 0), at(u0, h0, .024), at(u1, h1, .024), at(u1, h1, 0)], m.blue, True)
            for s in (-1, 1):
                i.poly([at(s * .215, .565, 0), at(s * .215, .565, .024), at(s * .215, .85, .024), at(s * .215, .85, 0)], m.blue, True)
                u = s * .185
                i.t([(u, .215, .70), (u, .175, .50), (u, .185, .40), (u, .235, .16), (u, .225, .07), (u, .16, .035), (u, -.20, .035)], .0165, m.white)
                i.t([(u, .175, .44), (u, -.16, .43)], .013, m.white)
                i.t([(u, .235, .10), (u, .235, .045), (u, .15, .034)], .024, m.black)
                i.t([(u, -.12, .034), (u, -.235, .028)], .024, m.black)
            i.cu(-.185, .185, .02, .045, .012, m.white, 6)
        else:
            i.b(-.20, .20, -.20, .18, .435, .462, m.blue)
            i.poly([(-.21, .19, .57), (.21, .19, .57), (.21, .25, .85), (-.21, .25, .85)], m.blue, True)
            for u in (-.20, .17):
                i.b(u, u + .03, .17, .20, 0, .60, m.white)
                i.b(u, u + .03, -.22, .20, 0, .04, m.black)
        i.done()

    i = new('ban-gv')
    i.b(-.75, .75, -.30, .30, .735, .765, m.white)
    i.b(-.72, .72, .25, .275, .16, .735, m.white)
    for u in (-.72, .69):
        i.b(u, u + .03, -.28, .27, 0, .735, m.white)
    i.b(.28, .69, -.27, .20, .38, .735, m.pale)
    for k in range(3):
        i.b(.30, .67, -.285, -.27, .40 + k * .11, .49 + k * .11, m.white)
    i.done()

    for kind, fabric in (('ghe-tua', m.cloth),):
        i = new(kind)
        i.b(-.24, .24, -.24, .20, .43, .50, fabric)
        i.along_u([(.19, .56), (.245, .56), (.31, .98), (.265, .99)], -.225, .225, fabric)
        for s in (-1, 1):
            u = s * .265
            i.t([(u, .27, .72), (u, .20, .46), (u, -.20, .44), (u, -.24, .40), (u, -.22, .04), (u, -.18, .02), (u, .24, .02)], .014, m.chrome)
            i.t([(u, .22, .68), (u, .02, .68), (u, -.18, .66), (u, -.20, .50)], .022, m.black)
        i.cu(-.265, .265, .24, .02, .014, m.chrome, 6)
        i.done()

    # ---------- Xưởng ô tô: Diesel, xăng, khung gầm, đồng sơn ----------

    i = new('ban-go')
    i.planks(-.80, .80, -.35, .35, .725, .755, m.honey)
    i.legs(.74, .29, .725, .022, m.pale, .16, .66)
    i.done()
    i = new('ghe-dai')
    i.planks(-.78, .78, -.14, .14, .43, .458, m.honey, .09)
    i.legs(.68, .10, .43, .018, m.pale, .12)
    i.done()
    i = new('don-go')
    i.b(-.16, .16, -.16, .16, .47, .505, m.dark)
    for a in (-1, 1):
        for b in (-1, 1):
            i.t([(a * .165, b * .165, 0), (a * .125, b * .125, .47)], .021, m.dark, 4)
    for h, r in ((.16, .15), (.32, .135)):
        for s in (-1, 1):
            i.b(-r, r, s * r - .012, s * r + .012, h, h + .03, m.dark)
            i.b(s * r - .012, s * r + .012, -r, r, h + .04, h + .07, m.dark)
    i.done()
    i = new('ban-do')
    i.b(-1.2, 1.2, -.45, .45, .815, .855, m.redtop)
    i.legs(1.10, .36, .815, .028, m.palegreen, .14, .74)
    i.b(-1.08, 1.08, -.34, .34, .16, .18, m.palegreen)
    i.done()
    rng = R(4)
    i = new('ban-khung-xanh')
    i.b(-.80, .80, -.40, .40, .80, .84, m.dark)
    i.legs(.72, .32, .80, .028, m.azure, .14, .72)
    for s in (-1, 1):
        i.t([(-.72, s * .32, .16), (.72, s * .32, .72)], .016, m.azure, 5)
    clutter(i, m, rng, -.65, .65, -.28, .28, .84, 13, .19, [m.alloy, m.iron, m.alloy, m.rust])
    i.done()
    i = new('ban-thep')
    i.b(-1.25, 1.25, -.68, .68, .85, .872, m.steel)
    i.legs(1.15, .58, .85, .038, m.azure, .16, .76)
    for u in (-.38, .38):
        for v in (-.58, .58):
            i.b(u - .035, u + .035, v - .035, v + .035, 0, .85, m.azure)
    i.b(-1.12, 1.12, -.55, .55, .19, .21, m.iron)
    clutter(i, m, R(8), -1.0, 1.0, -.45, .45, .21, 16, .34, [m.rust, m.iron, m.alloy, m.black])
    clutter(i, m, R(9), -1.0, 1.0, -.5, .5, .872, 9, .20)
    i.done()
    i = new('xe-do')
    for h in (.14, .48, .82):
        i.b(-.37, .37, -.20, .20, h, h + .02, m.red)
        for v in (-.20, .185):
            i.b(-.37, .37, v, v + .015, h, h + .10, m.red)
        for u in (-.37, .355):
            i.b(u, u + .015, -.20, .20, h, h + .10, m.red)
        clutter(i, m, R(int(h * 100)), -.30, .30, -.14, .14, h + .02, 9, .15, [m.iron, m.alloy, m.black, m.steel])
    for u in (-.35, .35):
        for v in (-.18, .18):
            i.b(u - .015, u + .015, v - .015, v + .015, .10, .92, m.red)
    i.t([(-.37, -.16, .90), (-.47, -.16, .95), (-.47, .16, .95), (-.37, .16, .90)], .014, m.iron)
    i.wheels(.32, .15, m.rubber)
    i.done()
    i = new('tu-do')
    i.b(-.36, .36, -.25, .25, .12, .96, m.red)
    for k in range(6):
        i.b(-.33, .33, -.262, -.25, .16 + k * .13, .275 + k * .13, m.red)
        i.b(-.28, .28, -.272, -.262, .25 + k * .13, .262 + k * .13, m.chrome)
    i.b(-.37, .37, -.26, .26, .96, .98, m.black)
    i.wheels(.30, .20, m.rubber, .06)
    clutter(i, m, R(5), -.28, .28, -.18, .18, .98, 5, .12)
    i.done()
    for kind, frame, shelf, seed, heights in (('ke-thep', m.pale, m.pale, 12, (.10, .55, 1.0, 1.45, 1.85)), ('ke-go', m.redwood, m.orange, 13, (.06, .50, .94, 1.42))):
        i = new(kind)
        top = heights[-1]
        for u in (-.90, .87):
            if kind == 'ke-go':
                i.b(u, u + .03, -.22, .22, 0, top + .03, frame)
            else:
                for v in (-.22, .19):
                    i.b(u, u + .03, v, v + .03, 0, top + .06, frame)
        for h in heights:
            i.b(-.90, .90, -.22, .22, h, h + .025, shelf)
        for k, h in enumerate(heights[:-1]):
            clutter(i, m, R(seed + k), -.78, .78, -.12, .12, h + .025, 9, .27, [m.alloy, m.rust, m.iron, m.alloy, m.azure if k % 2 else m.card])
        if kind == 'ke-go':
            i.b(-.90, .90, .20, .22, 0, top, frame)
        i.done()
    i = new('ke-cam')
    for u in (-.97, .97):
        for v in (-.32, .29):
            i.b(u - .03, u + .03, v, v + .04, 0, 2.05, m.azure)
        i.t([(u, -.30, .3), (u, .30, .9)], .012, m.azure, 4)
    for k, h in enumerate((.15, .80, 1.42, 1.95)):
        for v in (-.33, .30):
            i.b(-.97, .97, v, v + .035, h, h + .10, m.tangerine)
        i.b(-.95, .95, -.30, .30, h + .08, h + .10, m.pale)
        if k < 3:
            clutter(i, m, R(40 + k), -.80, .80, -.18, .18, h + .10, 9, .34, [m.alloy, m.card, m.paper, m.iron, m.azure])
    i.done()

    # Động cơ và mô hình: tủ cam, tủ xanh, giá động cơ.
    for kind, paint, seed in (('mo-hinh-cam', m.tangerine, 1), ('mo-hinh-xanh', m.azure, 2)):
        i = new(kind)
        i.b(-.50, .50, -.34, .34, .12, .80, paint)
        i.b(-.46, .46, -.35, -.34, .18, .74, paint)
        i.b(-.012, .012, -.356, -.34, .18, .74, m.black)
        i.along_u([(-.36, .80), (.36, .80), (.36, 1.06), (.26, 1.08), (-.36, .88)], -.52, .52, m.white if seed == 2 else paint)
        i.loft([(-.46, -.33, .892), (.46, -.33, .892), (.46, .22, 1.078), (-.46, .22, 1.078)], [(-.46, -.335, .90), (.46, -.335, .90), (.46, .215, 1.09), (-.46, .215, 1.09)], m.white)
        pick = R(seed)
        for k in range(12):
            u, w = -.38 + (k % 6) * .15, .03
            v = -.22 + (k // 6) * .24
            h = .90 + (v + .335) * .345
            i.b(u - w, u + w, v - .05, v + .05, h - .01, h + .035, pick.choice([m.black, m.red, m.alloy, m.black]))
        i.b(-.52, .52, .30, .36, 1.05, 1.10, paint)
        i.wheels(.42, .27, m.rubber, .06)
        i.done()
    i = new('dong-co')
    for u in (-.50, .50):
        for v in (-.32, .32):
            i.b(u - .025, u + .025, v - .025, v + .025, .08, .52, m.azure)
        i.b(u - .025, u + .025, -.32, .32, .10, .15, m.azure)
    for v in (-.32, .32):
        i.b(-.55, .55, v - .025, v + .025, .48, .53, m.azure)
        i.b(-.55, .55, v - .02, v + .02, .10, .14, m.azure)
    engine(i, m, .62, R(3))
    i.b(.52, .57, -.34, .34, .55, 1.10, m.black)
    i.t([(.34, -.1, 1.12), (.46, -.12, 1.16), (.53, -.12, 1.06)], .025, m.black)
    i.b(-.62, -.56, -.30, .30, .80, 1.25, m.white)
    for k in range(5):
        i.cu(-.545, -.558, -.22 + k * .11, 1.10, .035, m.black, 8)
    i.wheels(.50, .32, m.rubber, .06)
    i.done()
    i = new('ban-dieu-khien')  # tủ thực hành xanh ngọc của xưởng khung gầm
    i.b(-.90, .90, -.30, .36, .12, .70, m.teal)
    i.along_u([(-.40, .70), (.36, .70), (.36, 1.12), (.22, 1.12), (-.40, .86)], -.92, .92, m.teal)
    pick = R(6)
    for k in range(21):
        u, r = -.78 + (k % 7) * .26, k // 7
        v = -.28 + r * .17
        h = .912 + (v + .28) * .42
        if (k * 7) % 5 < 2:
            i.c(u, v, h - .02, h + .025, .05, pick.choice([m.black, m.white]), 10)
        else:
            i.b(u - .035, u + .035, v - .03, v + .03, h - .02, h + .02, pick.choice([m.red, m.lime, m.black, m.white]))
    for u in (-.45, .0, .45):
        i.b(u - .20, u + .20, -.306, -.30, .18, .64, m.palegreen)
    i.cv(.02, .10, .58, 1.36, .24, m.black, 16)
    i.cv(-.02, .14, .58, 1.36, .07, m.alloy, 10)
    i.cv(.04, .12, -.10, 1.30, .17, m.iron, 14)
    i.b(-.70, .80, .02, .10, 1.12, 1.16, m.iron)
    i.wheels(.80, .26, m.rubber, .06)
    i.done()

    # Cầu nâng hai trụ, xe van trắng, thân xe trần.
    for kind, paint in (('cau-vang', m.yellow), ('cau-xanh', m.azure)):
        i = new(kind)
        for s in (-1, 1):
            i.b(s * 1.42, s * 1.60, -.16, .16, 0, 2.75, paint)
            i.b(s * 1.40, s * 1.42, -.10, .10, .1, 2.6, m.iron)
            i.b(s * 1.28, s * 1.66, -.26, .26, 0, .025, m.iron)
            i.b(s * 1.36, s * 1.44, -.14, .14, .24, .62, m.iron)
            for v in (-1, 1):
                i.t([(s * 1.38, v * .08, .30), (s * .80, v * .95, .28)], .05, paint, 4)
                i.c(s * .80, v * .95, .28, .37, .06, m.rubber, 10)
            i.b(s * 1.60, s * 1.68, .02, .22, 1.35, 1.65, m.pale)
        i.b(-1.4, 1.4, -.13, .13, 0, .035, m.iron)
        i.done()
    i = new('van')
    half = lambda h: .83 - max(0, h - 1.15) * .13
    side = [(-2.32, .42), (-2.32, 1.02), (-2.22, 1.92), (-2.0, 2.02), (1.35, 2.02), (1.72, 1.80), (2.18, 1.12), (2.34, 1.0), (2.36, .42)]
    i.loft([(-half(h), v, h) for v, h in [(-a, b) for a, b in side]], [(half(h), v, h) for v, h in [(-a, b) for a, b in side]], m.white)
    for s in (-1, 1):
        for a, c in ((-2.0, -.95), (-.88, .12), (.20, 1.02)):
            q = [(a, 1.22), (c, 1.22), (c, 1.80), (a, 1.80)]
            pts = [(s * (half(h) + .006), -x, h) for x, h in q]
            i.poly(pts if s < 0 else pts[::-1], m.pane, True)
        q = [(1.08, 1.22), (2.02, 1.22), (1.66, 1.78), (1.08, 1.78)]
        i.poly([(s * (half(h) + .006), -x, h) for x, h in q], m.pane, True)
        for x in (-1.35, 1.55):
            i.cu(s * .66, s * .84, -x, .36, .33, m.rubber, 14)
            i.cu(s * .84, s * .855, -x, .36, .19, m.chrome, 10)
            i.cu(s * .80, s * .835, -x, .42, .41, m.black, 12)
        i.b(s * .62, s * .80, 2.30, 2.335, .72, 1.02, m.red)
        i.b(s * .52, s * .80, -2.37, -2.33, .74, .92, m.pane)
        i.b(s * .84, s * .98, -1.72, -1.62, 1.25, 1.45, m.black)
        i.b(s * .828, s * .836, -2.2, 2.2, .78, .84, m.azure)
    i.poly([(-.64, 2.264, 1.22), (.64, 2.264, 1.22), (.60, 2.195, 1.78), (-.60, 2.195, 1.78)], m.pane, True)
    i.poly([(-.70, -2.13, 1.22), (.70, -2.13, 1.22), (.66, -1.77, 1.78), (-.66, -1.77, 1.78)], m.pane, True)
    i.b(-.82, .82, 2.30, 2.42, .40, .60, m.pale)
    i.b(-.82, .82, -2.46, -2.34, .40, .62, m.pale)
    i.b(-.25, .25, 2.33, 2.345, .84, .98, m.azure)
    i.b(-.80, .80, -2.2, 2.2, .30, .42, m.iron)
    i.done()
    i = new('than-xe')
    d = .62
    for s in (-1, 1):
        u = s * .70
        arc = [(u, 2.0, d + .30), (u, 1.45, d + .42), (u * .82, .95, d + .92), (u * .80, -.35, d + .94), (u * .88, -1.0, d + .48), (u, -1.95, d + .36)]
        i.t(arc, .038, m.rust, 5)
        i.t([(u, .30, d + .02), (u * .97, .28, d + .45), (u * .80, .22, d + .94)], .034, m.rust, 5)
        i.t([(u, -1.0, d + .48), (u, -.95, d + .02)], .036, m.rust, 5)
        i.b(u - .05, u + .05, -1.0, 1.2, d - .02, d + .12, m.rust)
        i.poly([(u, 1.05, d + .05), (u, 2.05, d + .10), (u, 2.0, d + .30), (u, 1.45, d + .42), (u, 1.05, d + .42)], m.rust, True)
        i.poly([(u, -1.95, d + .10), (u, -1.75, d + .10), (u, -1.68, d + .30), (u, -1.40, d + .36), (u, -1.10, d + .30), (u, -1.0, d + .08), (u, -1.0, d + .46), (u, -1.95, d + .36)], m.rust, True)
        i.cu(s * .52, s * .60, 1.48, d + .10, .22, m.iron, 10)
        i.t([(s * .45, -1.0, d + .1), (s * .45, -2.05, d + .14)], .045, m.rust, 4)
    i.b(-.70, .70, -1.0, 1.35, d - .02, d + .01, m.rust)
    i.b(-.70, .70, -1.04, -.98, d, d + .46, m.rust)
    i.b(-.70, .70, 1.30, 1.36, d, d + .44, m.rust)
    for v, h, w in ((-1.95, .34, .70), (.95, .92, .58), (-.35, .94, .56), (2.02, .30, .70), (-2.05, .12, .62), (.30, .94, .56)):
        i.t([(-w, v, d + h), (w, v, d + h)], .034, m.rust, 5)
    i.b(-.55, .55, -.2, .9, d + .92, d + .945, m.rust)
    for v in (-1.25, 1.25):
        i.b(-.58, .58, v - .035, v + .035, .44, .52, m.red)
    for u in (-.42, .42):
        i.b(u - .035, u + .035, -1.45, 1.45, .36, .44, m.black)
        for v in (-1.35, 1.35):
            i.b(u - .03, u + .03, v - .03, v + .03, .14, .60, m.red)
            i.cu(u - .035, u + .035, v, .09, .09, m.rubber, 10)
    i.done()

    # ---------- Nhiệt - điện lạnh ----------

    i = new('dan-nong')  # giá thực tập: dàn nóng, dàn lạnh, đồng hồ gas
    for u in (-.52, .52):
        for v in (-.28, .28):
            i.b(u - .018, u + .018, v - .018, v + .018, .08, 1.62, m.chrome)
    for h in (.12, .78, 1.60):
        i.b(-.52, .52, -.29, -.26, h, h + .035, m.chrome)
        i.b(-.52, .52, .26, .29, h, h + .035, m.chrome)
    i.b(-.42, .40, -.17, .17, .16, .74, m.white)
    i.cv(-.185, -.17, -.12, .45, .24, m.pale, 16)
    i.cv(-.195, -.182, -.12, .45, .05, m.black, 8)
    for k in range(6):
        i.b(-.36, .12, -.20, -.19, .25 + k * .08, .256 + k * .08, m.white)
    i.b(-.40, .40, -.12, .12, 1.16, 1.44, m.white)
    i.b(-.38, .38, -.135, -.12, 1.17, 1.21, m.pale)
    i.t([(.42, 0, .5), (.50, -.05, .7), (.46, -.05, 1.1), (.40, 0, 1.25)], .012, m.orange)
    i.t([(.42, .05, .45), (.55, .05, .8), (.40, .04, 1.2)], .012, m.black)
    for u in (-.2, .0):
        i.cv(-.31, -.29, u, .92, .045, m.yellow if u else m.red, 10)
    i.wheels(.50, .27, m.rubber, .05)
    i.done()
    i = new('dan-pin')  # dàn ống nước nóng năng lượng mặt trời
    for k in range(14):
        u = -.80 + k * .123
        i.t([(u, -1.0, .30), (u, .62, 1.28)], .028, m.ink, 7)
    i.cu(-.95, .95, .72, 1.38, .21, m.steel, 14)
    for s in (-1, 1):
        i.cu(s * .95, s * 1.02, .72, 1.38, .22, m.azure, 14)
        i.t([(s * .85, .72, 1.2), (s * .85, .86, 0)], .02, m.chrome, 5)
        i.t([(s * .85, -1.05, .28), (s * .85, .66, 1.30)], .02, m.chrome, 5)
        i.t([(s * .85, -1.02, .28), (s * .85, -1.02, 0)], .02, m.chrome, 5)
    i.b(-.88, .88, -1.08, -1.0, .26, .32, m.chrome)
    i.done()

    # ---------- Tủ, bảng, tivi, quạt ----------

    i = new('tu-kinh')
    i.b(-.49, .49, -.23, .23, 0, 1.88, m.pale)
    for s in (-1, 1):
        a, b = sorted((s * .02, s * .47))
        i.b(a, b, -.245, -.23, .70, 1.80, m.pane)
        i.b(a, b, -.245, -.23, .06, .64, m.white)
        for k in range(1, 3):
            i.b(a, b, -.25, -.243, .70 + k * .36, .72 + k * .36, m.white)
        i.b(s * .05, s * .07, -.262, -.245, 1.1, 1.25, m.chrome)
    pick = R(15)
    for k in range(3):
        for u0, u1 in spread(pick, -.44, .44, .13):
            i.b(u0, u1 - .01, -.249, -.246, .74 + k * .36, .74 + k * .36 + pick.uniform(.12, .28), pick.choice([m.azure, m.card, m.paper, m.red, m.iron]))
    i.done()
    i = new('tu-mat')
    i.b(-.41, .41, -.34, .34, .06, 2.0, m.black)
    i.b(-.36, .36, -.352, -.34, .16, 1.74, m.pane)
    i.b(-.40, .40, -.355, -.34, 1.78, 1.97, m.white)
    for k in range(5):
        for u0, u1 in spread(R(20 + k), -.34, .34, .09):
            i.b(u0, u1 - .015, -.356, -.352, .24 + k * .30, .42 + k * .30, [m.red, m.azure, m.lime, m.clear][int((u0 + 1) * 37 + k) % 4])
    i.done()
    i = new('quat-dung')
    i.t([(-.24, 0, .02), (.24, 0, .02)], .02, m.black, 5)
    i.t([(0, -.24, .02), (0, .24, .02)], .02, m.black, 5)
    i.c(0, 0, 0, 1.25, .02, m.black, 7)
    ring = lambda r, v: [(r * math.cos(k * math.tau / 20), v, 1.42 + r * math.sin(k * math.tau / 20)) for k in range(21)]
    i.t(ring(.32, -.06), .010, m.iron, 4)
    i.t(ring(.32, .02), .010, m.iron, 4)
    i.t(ring(.18, -.10), .006, m.iron, 4)
    for k in range(18):
        a = k * math.tau / 18
        i.t([(.05 * math.cos(a), -.12, 1.42 + .05 * math.sin(a)), (.32 * math.cos(a), -.06, 1.42 + .32 * math.sin(a))], .004, m.iron, 3)
    for k in range(3):
        a = k * math.tau / 3
        i.poly([(0, -.02, 1.42), (.28 * math.cos(a), -.04, 1.42 + .28 * math.sin(a)), (.28 * math.cos(a + .8), .0, 1.42 + .28 * math.sin(a + .8))], m.azure, True)
    i.cv(-.02, .16, 0, 1.42, .07, m.black, 10)
    i.done()
    for kind, face in (('bang-dung', m.board), ('bang-trang', m.white)):
        i = new(kind)
        i.b(-.98, .98, -.03, .0, .85, 1.95, m.chrome)
        i.b(-.95, .95, .0, .008, .88, 1.92, face)
        i.b(-.95, .95, .0, .05, .83, .85, m.chrome)
        for u in (-.96, .96):
            i.b(u - .02, u + .02, -.035, -.005, .08, 1.95, m.chrome)
            i.b(u - .02, u + .02, -.28, .28, .06, .10, m.chrome)
        i.b(-.96, .96, -.03, -.01, .30, .34, m.chrome)
        i.wheels(.96, .25, m.rubber, .035)
        if kind == 'bang-trang':  # nét viết còn sót
            pick = R(9)
            for k in range(22):
                u, h = pick.uniform(-.85, .5), 1.05 + pick.randrange(9) * .09
                i.b(u, u + pick.uniform(.06, .32), .008, .010, h, h + .010, m.ink)
        i.done()
    i = new('tivi')
    i.b(-.74, .74, -.02, .03, 1.0, 1.84, m.black)
    i.b(-.715, .715, .03, .034, 1.03, 1.815, m.screen)
    i.b(-.05, .05, -.10, -.02, .1, 1.5, m.black)
    i.b(-.30, .30, -.12, .22, .72, .75, m.black)
    for u in (-.40, .40):
        i.t([(0, -.05, .14), (u, .26, .06)], .035, m.black, 5)
        i.t([(0, -.05, .14), (u, -.28, .06)], .035, m.black, 5)
    i.done()
    i = new('binh-chua-chay')
    for u in (-.07, .08):
        i.c(u, 0, 0, .46, .07, m.red, 12)
        i.c(u, 0, .46, .54, .025, m.black, 8)
        i.t([(u, 0, .52), (u + .09, -.03, .42), (u + .08, -.05, .18)], .010, m.black, 5)
    i.done()
    i = new('thung')
    pick = R(33)
    for u, v, h, w in ((-.20, 0, 0, .44), (.24, .02, 0, .36), (-.16, .02, .34, .36)):
        i.b(u - w / 2, u + w / 2, v - .20, v + .20, h, h + .33, m.card)
        i.b(u - .03, u + .03, v - .203, v + .203, h + .1, h + .332, m.cream)
    i.done()

    # ---------- Xưởng cơ khí: máy tiện, phay, khoan ----------

    i = new('tien')  # máy tiện trắng, đế xanh dương, tấm chắn phoi phía sau
    for u0, u1 in ((-1.32, -.52), (.72, 1.30)):
        i.b(u0, u1, -.34, .28, 0, .56, m.azure)
    for k in range(6):
        i.b(-1.10, -.80, -.345, -.34, .16 + k * .05, .18 + k * .05, m.navy)
    i.along_u([(-.42, .34), (.36, .34), (.42, .52), (.36, .56), (-.36, .56), (-.46, .52)], -.52, .95, m.azure)
    i.b(-1.32, -.62, -.30, .30, .56, 1.22, m.white)
    i.b(-1.28, -.70, -.315, -.30, .74, 1.12, m.pale)
    for k in range(6):
        i.cv(-.35, -.31, -1.18 + (k % 3) * .19, .86 + (k // 3) * .16, .035, m.black, 8)
    i.b(-.62, 1.24, -.16, .12, .66, .80, m.iron)
    for v in (-.14, .08):
        i.b(-.62, 1.22, v, v + .03, .80, .825, m.chrome)
    i.cu(-.62, -.46, -.02, 1.00, .15, m.chrome, 16)
    i.cu(-.46, -.42, -.02, 1.00, .05, m.iron, 10)
    i.b(.05, .40, -.30, .16, .82, .90, m.iron)
    i.b(.12, .32, -.20, .04, .90, 1.04, m.alloy)
    i.cv(-.37, -.31, .22, .74, .10, m.chrome, 12)
    i.b(.90, 1.20, -.14, .10, .82, 1.08, m.white)
    i.cu(.80, .92, -.02, 1.00, .035, m.chrome, 8)
    i.cu(1.20, 1.26, -.02, 1.00, .09, m.chrome, 12)
    i.along_u([(.30, .60), (.34, .58), (.55, .92), (.50, 1.30), (.46, 1.30), (.50, .92)], -.95, 1.28, m.white)
    for h in (.78, .92, 1.06):
        i.b(-.93, 1.26, .505, .56, h, h + .012, m.pale)
    i.b(-.86, -.66, -.02, .02, 1.22, 1.62, m.azure)
    i.t([(-.75, .1, 1.22), (-.35, .0, 1.55), (-.05, -.1, 1.45)], .012, m.black, 5)
    i.done()
    i = new('tien-kem')  # máy tiện kem, đế xanh đen
    i.b(-1.18, -.45, -.36, .36, 0, .50, m.navy)
    i.b(.55, 1.12, -.32, .32, 0, .50, m.navy)
    i.b(-.45, .55, -.05, .34, .10, .46, m.navy)
    i.loft([(-1.16, -.34, .50), (-.44, -.34, .50), (-.44, .34, .50), (-1.16, .34, .50)], [(-1.12, -.26, 1.28), (-.48, -.26, 1.28), (-.48, .30, 1.28), (-1.12, .30, 1.28)], m.cream)
    for k, (u, h, r) in enumerate([(-1.0, 1.08, .07), (-.78, 1.10, .05), (-.60, 1.05, .05), (-.98, .84, .04), (-.78, .84, .05), (-.60, .82, .04)]):
        i.cv(-.38, -.27, u, h, r, m.black if k % 3 else m.alloy, 10)
    i.b(-.60, .60, -.36, -.29, .60, .64, m.red)
    i.b(-.46, 1.10, -.20, .16, .52, .72, m.iron)
    i.b(-.46, 1.08, -.18, -.13, .72, .75, m.chrome)
    i.b(-.46, 1.08, .09, .14, .72, .75, m.chrome)
    i.cu(-.46, -.30, -.02, .95, .16, m.chrome, 16)
    i.b(.10, .42, -.32, .18, .75, .84, m.alloy)
    i.b(.18, .36, -.20, .02, .84, .99, m.iron)
    i.cv(-.40, -.33, .26, .64, .11, m.chrome, 12)
    i.b(.78, 1.08, -.16, .12, .75, 1.04, m.cream)
    i.cu(.68, .80, -.02, .95, .03, m.chrome, 8)
    i.cu(1.08, 1.15, -.02, .95, .09, m.chrome, 12)
    i.along_u([(.34, .50), (.40, .50), (.44, 1.20), (.38, 1.20)], -.44, 1.12, m.cream)
    i.done()
    i = new('may-xanh')  # tủ máy cũ sơn lục
    i.b(-.74, .74, -.44, .44, .04, .92, m.green)
    for u in (-.37, .37):
        i.b(u - .34, u + .34, -.452, -.44, .12, .84, m.green)
        i.b(u - .30, u + .30, -.456, -.452, .60, .62, m.iron)
    i.b(-.70, .70, -.40, .40, .92, .96, m.iron)
    i.b(-.62, -.12, -.24, .30, .96, 1.32, m.green)
    i.cu(-.12, .02, .02, 1.14, .11, m.chrome, 12)
    i.b(.30, .60, -.14, .20, .96, 1.18, m.green)
    i.b(-.05, .30, -.20, .10, .96, 1.02, m.alloy)
    i.done()
    i = new('phay')
    i.b(-.35, .35, -.30, .55, 0, .22, m.green)
    i.b(-.24, .24, .10, .52, .22, 1.62, m.green)
    i.loft([(-.24, -.55, 1.55), (.24, -.55, 1.55), (.24, .54, 1.55), (-.24, .54, 1.55)], [(-.20, -.50, 1.88), (.20, -.50, 1.88), (.20, .50, 1.88), (-.20, .50, 1.88)], m.green)
    i.b(-.14, .14, -.62, -.34, 1.28, 1.76, m.green)
    i.c(0, -.48, 1.06, 1.28, .05, m.chrome, 10)
    i.c(0, -.48, .98, 1.06, .02, m.iron, 8)
    i.b(-.17, .17, -.55, .12, .60, .80, m.green)
    i.b(-.70, .70, -.66, -.24, .80, .92, m.alloy)
    i.b(-.17, .17, -.58, -.34, .92, 1.0, m.iron)
    for s in (-1, 1):
        i.cu(s * .70, s * .80, -.45, .86, .10, m.chrome, 12)
    i.cv(-.74, -.55, 0, .68, .09, m.chrome, 12)
    i.c(.0, .35, 1.88, 2.10, .13, m.alloy, 12)
    i.b(-.42, -.28, -.30, -.10, 1.30, 1.62, m.pale)
    i.done()
    i = new('khoan')
    i.b(-.25, .25, -.32, .28, 0, .10, m.green)
    i.c(0, .14, .10, 1.85, .05, m.chrome, 10)
    i.b(-.22, .22, -.32, .10, .86, .92, m.alloy)
    i.b(-.14, .14, -.32, .24, 1.45, 1.80, m.green)
    i.c(0, -.18, 1.20, 1.45, .035, m.chrome, 9)
    i.c(0, -.18, 1.08, 1.20, .012, m.iron, 6)
    i.c(0, .22, 1.62, 1.95, .09, m.azure, 10)
    for k in range(3):
        a = k * math.tau / 3
        i.t([(.15, -.18, 1.52), (.18, -.18 + .20 * math.cos(a), 1.52 + .20 * math.sin(a))], .010, m.chrome, 5)
    i.done()

    # ---------- Xưởng in, Cơ khí máy, mô hình sản xuất ----------

    for kind, wood in (('ghe-vang', m.amber), ('ghe-go', m.orange)):
        i = new(kind)
        i.slab([(-.20, -.20), (.20, -.20), (.21, .18), (-.21, .18)], .435, .455, wood)
        for k in range(5):
            h = .60 + k * .058
            i.poly([(-.20, .20 + (h - .55) * .2, h), (.20, .20 + (h - .55) * .2, h), (.20, .21 + (h - .55) * .2, h + .038), (-.20, .21 + (h - .55) * .2, h + .038)], wood, True)
        for s in (-1, 1):
            i.poly([(s * .20, .20, .56), (s * .15, .20, .56), (s * .15, .27, .90), (s * .20, .27, .90)], wood, True)
            i.t([(s * .19, .26, .86), (s * .19, .19, .50), (s * .19, .23, 0)], .013, m.pale, 6)
            i.t([(s * .19, .19, .43), (s * .19, -.17, .43), (s * .19, -.20, 0)], .013, m.pale, 6)
        i.poly([(-.20, .262, .88), (.20, .262, .88), (.20, .27, .93), (-.20, .27, .93)], wood, True)
        i.done()
    i = new('ban-vang')
    i.slab([(-.80, .40), (.80, .40), (.42, -.40), (-.42, -.40)], .72, .75, m.amber)
    for u, v in ((-.68, .33), (.68, .33), (-.36, -.32), (.36, -.32)):
        i.b(u - .025, u + .025, v - .025, v + .025, 0, .72, m.amber)
    i.done()
    i = new('may-in-nho')
    i.b(-.95, .95, -.55, .55, .10, .62, m.cream)
    i.b(-.30, .55, -.50, .50, .62, 1.62, m.grey)
    i.b(-.26, .51, -.515, -.50, .72, 1.52, m.iron)
    for k in range(4):
        i.cv(-.50, .50, -.12 + k * .16, 1.0 + (k % 2) * .26, .09, m.black, 12)
    i.along_v([(-.95, .62), (-.30, .62), (-.30, 1.28), (-.62, 1.28), (-.95, .92)], -.46, .46, m.cream)
    i.b(.55, .95, -.46, .46, .62, .92, m.cream)
    i.b(.58, .92, -.30, .30, .92, 1.02, m.paper)
    i.b(-.90, -.66, -.40, .30, .94, .98, m.paper)
    i.b(-.24, -.02, -.525, -.515, 1.30, 1.44, m.red)
    i.done()
    i = new('ban-kinh')
    i.b(-.70, .70, -.45, .45, .78, .80, m.pane)
    i.legs(.64, .39, .78, .03, m.palegreen, .20, .70)
    i.b(-.60, .60, -.35, .35, .24, .26, m.palegreen)
    for k in range(3):
        i.cv(-.30, .30, -.36 + k * .30, .36, .09, m.rubber, 10)
    clutter(i, m, R(14), -.5, .5, -.3, .3, .80, 5, .15, [m.lime, m.white, m.black, m.azure])
    i.done()
    i = new('ban-khuon')
    i.b(-1.2, 1.2, -.60, .60, .82, .90, m.azure)
    i.legs(1.10, .50, .82, .05, m.azure, .20, .74)
    i.b(-1.05, 1.05, -.46, .46, .26, .28, m.azure)
    i.b(-1.05, .95, -.55, -.46, .52, .80, m.azure)
    for u in (-.7, .0, .6):
        i.b(u - .10, u + .10, -.565, -.55, .64, .67, m.chrome)
    for u, v, w, d, h in ((-.70, .10, .36, .30, .26), (-.10, -.10, .46, .34, .30), (.62, .12, .34, .30, .24)):
        i.b(u - w / 2, u + w / 2, v - d / 2, v + d / 2, .90, .90 + h, m.iron)
        i.b(u - w / 2 - .004, u + w / 2 + .004, v - d / 2 - .004, v + d / 2 + .004, .90 + h * .46, .90 + h * .52, m.chrome)
        i.cv(v - d / 2 - .02, v - d / 2, u, .90 + h * .5, .045, m.alloy, 10)
        i.c(u, v, .90 + h, .94 + h, .03, m.chrome, 8)
    clutter(i, m, R(21), -.9, .9, -.4, .4, .28, 8, .28)
    i.done()
    i = new('cau-truc')
    for s in (-1, 1):
        i.b(s * 1.25 - .04, s * 1.25 + .04, -.04, .04, .16, 2.75, m.black)
        i.b(s * 1.25 - .05, s * 1.25 + .05, -.75, .75, .12, .20, m.black)
        for v in (-.68, .68):
            i.t([(s * 1.25, v, .20), (s * 1.25, v * .08, 1.35)], .025, m.black, 5)
            i.cu(s * 1.25 - .03, s * 1.25 + .03, v, .06, .06, m.rubber, 10)
        i.t([(s * 1.25, 0, 2.35), (s * .85, 0, 2.72)], .03, m.black, 5)
    i.b(-1.35, 1.35, -.06, .06, 2.72, 2.88, m.black)
    i.b(-.62, -.42, -.10, .10, 2.48, 2.72, m.tangerine)
    i.t([(-.52, 0, 2.48), (-.52, 0, 1.75)], .012, m.chrome, 5)
    i.b(-.57, -.47, -.04, .04, 1.58, 1.75, m.tangerine)
    i.t([(-.45, .05, 2.50), (-.43, .06, 1.2)], .008, m.chrome, 4)
    i.done()
    i = new('xe-nang')
    for u in (-.30, .30):
        i.b(u - .04, u + .04, .20, .30, .08, 1.95, m.yellow)
        i.b(u * .7 - .07, u * .7 + .07, -.75, .20, .06, .11, m.yellow)
    for h in (.5, 1.2, 1.9):
        i.b(-.30, .30, .22, .28, h, h + .06, m.yellow)
    i.b(-.36, .36, .28, .52, .10, .85, m.yellow)
    i.t([(0, .50, .85), (0, .60, 1.15), (-.14, .62, 1.2)], .02, m.black, 5)
    i.wheels(.30, .42, m.rubber, .07)
    i.done()
    i = new('ban-may')  # bàn máy tính trắng, màn hình đen
    i.b(-.62, .62, -.34, .30, .73, .76, m.white)
    i.b(-.60, .60, -.33, -.31, .10, .73, m.white)
    for u in (-.61, .58):
        i.b(u, u + .03, -.33, .28, 0, .73, m.white)
    for u in (-.31, .31):
        i.loft([(u - .27, -.18, .90), (u + .27, -.18, .90), (u + .27, -.21, 1.24), (u - .27, -.21, 1.24)], [(u - .27, -.145, .905), (u + .27, -.145, .905), (u + .27, -.175, 1.245), (u - .27, -.175, 1.245)], m.black)
        i.poly([(u - .255, -.1445, .925), (u + .255, -.1445, .925), (u + .255, -.1715, 1.23), (u - .255, -.1715, 1.23)], m.screen, True)
        i.b(u - .03, u + .03, -.22, -.18, .76, 1.0, m.black)
        i.b(u - .12, u + .12, -.27, -.11, .76, .772, m.black)
        i.b(u - .21, u + .21, .0, .14, .76, .778, m.black)
        i.b(u + .235, u + .29, .03, .12, .76, .785, m.black)
        i.b(u - .10, u + .10, -.30, .10, .02, .42, m.black)
    i.done()
    i = new('ghe-luoi')
    i.b(-.25, .25, -.24, .22, .45, .485, m.black)
    i.along_u([(.20, .50), (.225, .50), (.27, .80), (.23, 1.06), (.205, 1.05), (.245, .80)], -.235, .235, m.black)
    for s in (-1, 1):
        i.t([(s * .27, .26, .74), (s * .28, .0, .70), (s * .28, -.20, .68), (s * .27, -.20, .48)], .014, m.chrome)
    i.c(0, 0, .12, .45, .03, m.chrome, 8)
    for k in range(5):
        a = k * math.tau / 5
        i.t([(0, 0, .13), (.27 * math.cos(a), .27 * math.sin(a), .08)], .018, m.chrome, 5)
        i.b(.27 * math.cos(a) - .025, .27 * math.cos(a) + .025, .27 * math.sin(a) - .025, .27 * math.sin(a) + .025, 0, .07, m.black)
    i.done()
    i = new('tram-co')  # trạm MPS: khung nhôm, tủ điều khiển, xi lanh xanh
    i.b(-.55, .55, -.40, .40, .82, .86, m.pale)
    for u in (-.53, .53):
        for v in (-.38, .38):
            i.b(u - .02, u + .02, v - .02, v + .02, .06, .82, m.chrome)
    i.b(-.50, .50, -.30, .34, .10, .13, m.pale)
    i.b(-.46, .10, -.10, .30, .13, .62, m.pane)
    i.b(.16, .48, -.15, .30, .13, .55, m.white)
    i.loft([(-.52, -.40, .86), (-.02, -.40, .86), (-.02, -.18, .86), (-.52, -.18, .86)], [(-.52, -.36, .92), (-.02, -.36, .92), (-.02, -.18, 1.04), (-.52, -.18, 1.04)], m.white)
    i.b(-.42, -.14, -.31, -.30, .93, .99, m.azure)
    for u in (-.40, .40):
        i.b(u - .025, u + .025, .18, .23, .86, 1.60, m.chrome)
    i.b(-.45, .45, .18, .23, 1.55, 1.60, m.chrome)
    i.c(.12, .10, .86, 1.28, .10, m.azure, 14)
    i.c(.12, .10, 1.28, 1.36, .11, m.pale, 14)
    i.c(-.14, .16, 1.10, 1.45, .06, m.azure, 12)
    i.c(.36, -.20, .86, 1.10, .035, m.chrome, 8)
    for k in range(5):
        i.cu(.10 + k * .085, .13 + k * .085, -.40, .74, .02, [m.lime, m.red, m.yellow, m.black, m.azure][k], 6)
    clutter(i, m, R(60), -.4, .45, -.1, .3, .86, 9, .13, [m.chrome, m.azure, m.black, m.white, m.red])
    i.t([(-.2, .2, 1.4), (.1, .0, 1.5), (.35, -.1, 1.1)], .007, m.azure, 4)
    i.t([(-.3, .2, 1.2), (.0, -.1, 1.3), (.3, -.2, 1.0)], .007, m.black, 4)
    i.wheels(.50, .35, m.rubber, .04)
    i.done()
    i = new('tu-bao')
    i.b(-.60, .60, -.60, .60, .08, .78, m.white)
    i.b(-.57, .57, -.57, .57, .78, 1.94, m.pane)
    for u in (-.59, .55):
        for v in (-.59, .55):
            i.b(u, u + .04, v, v + .04, .78, 1.98, m.white)
    for h in (.78, 1.94):
        i.b(-.60, .60, -.60, -.55, h, h + .06, m.white)
        i.b(-.60, .60, .55, .60, h, h + .06, m.white)
        i.b(-.60, -.55, -.60, .60, h, h + .06, m.white)
        i.b(.55, .60, -.60, .60, h, h + .06, m.white)
    i.b(-.02, .02, -.605, -.57, .84, 1.94, m.white)
    i.b(-.40, .10, -.612, -.60, .30, .60, m.pale)
    i.done()
    i = new('dieu-hoa-dung')
    i.b(-.27, .27, -.19, .19, 0, 1.85, m.white)
    for k in range(9):
        i.b(-.22, .22, -.198, -.19, 1.30 + k * .045, 1.32 + k * .045, m.pale)
    i.b(-.22, .22, -.198, -.19, .18, .78, m.pale)
    i.b(-.10, .10, -.198, -.19, 1.12, 1.18, m.black)
    i.done()
    i = new('chiet-rot')  # máy chiết rót inox, cửa kính tay nắm lục
    i.b(-1.0, 1.0, -.58, .58, .10, .86, m.steel)
    for u in (-1.0, -.35, .30, .94):
        i.b(u, u + .06, -.60, -.54, .86, 1.95, m.steel)
        i.b(u, u + .06, .54, .60, .86, 1.95, m.steel)
    i.b(-1.0, 1.0, -.60, .60, 1.95, 2.08, m.steel)
    i.c(-.20, 0, .86, 1.30, .30, m.steel, 18)
    i.c(-.20, 0, 1.34, 1.52, .32, m.chrome, 18)
    for k in range(10):
        a = k * math.tau / 10
        i.c(-.20 + .30 * math.cos(a), .30 * math.sin(a), 1.08, 1.62, .022, m.chrome, 6)
    i.c(.60, .0, .86, 1.70, .10, m.chrome, 12)
    i.c(-.05, .05, 2.08, 2.34, .14, m.alloy, 12)
    for u in (-.65, -.02, .62):
        i.b(u - .30, u + .30, -.592, -.584, .16, .80, m.chrome)
        i.b(u + .20, u + .23, -.62, -.592, .42, .58, m.belt)
    for u, h in ((-.68, 1.62), (.02, 1.62), (.66, 1.62)):
        i.cv(-.63, -.60, u, h, .045, m.tangerine, 10)
    i.b(1.0, 1.06, -.40, -.05, 1.30, 1.65, m.iron)
    for u in (-.9, .9):
        for v in (-.48, .48):
            i.c(u, v, 0, .10, .05, m.rubber, 8)
    i.done()
    i = new('dan-nhan')
    i.b(-.48, .48, -.42, .42, .08, .92, m.steel)
    for u in (-.48, .43):
        for v in (-.42, .37):
            i.b(u, u + .05, v, v + .05, .92, 2.0, m.steel)
    i.b(-.48, .48, -.42, .42, 1.96, 2.05, m.steel)
    i.b(-.43, .43, .36, .40, .92, 1.96, m.pane)
    i.b(-.30, .20, -.20, .30, 1.10, 1.65, m.pale)
    i.cv(-.24, -.20, -.05, 1.45, .16, m.chrome, 14)
    i.cu(-.70, -.66, .0, 1.78, .24, m.steel, 18)
    i.cu(-.70, -.48, .0, 1.78, .03, m.steel, 6)
    for k, mat in enumerate((m.red, m.yellow, m.lime)):
        i.c(.36, .28, 2.05 + k * .07, 2.12 + k * .07, .03, mat, 8)
    i.done()
    i = new('bang-tai')
    i.b(-1.0, 1.0, -.10, .10, .88, .92, m.belt)
    for v in (-.13, .11):
        i.b(-1.0, 1.0, v, v + .02, .84, .96, m.steel)
        i.b(-1.0, 1.0, v, v + .015, 1.04, 1.06, m.belt)
    for u in (-.8, .8):
        for v in (-.11, .11):
            i.b(u - .02, u + .02, v - .02, v + .02, 0, .88, m.steel)
        i.b(u - .02, u + .02, -.11, .11, .28, .32, m.steel)
    for k in range(9):
        u = -.88 + k * .22
        i.c(u, 0, .92, 1.08, .032, m.clear, 8)
        i.c(u, 0, 1.08, 1.13, .014, m.white, 6)
    i.done()
    i = new('tu-locker')
    i.b(-.90, .90, -.23, .23, 0, 1.85, m.grey)
    for a in range(6):
        for c in range(4):
            i.b(-.885 + a * .297, -.605 + a * .297, -.24, -.23, .05 + c * .445, .475 + c * .445, m.pale)
            i.b(-.65 + a * .297, -.625 + a * .297, -.25, -.24, .22 + c * .445, .30 + c * .445, m.black)
    i.done()
    i = new('ban-hop')
    i.planks(-1.2, 1.2, -.60, .60, .71, .75, m.honey, .13)
    i.legs(1.08, .48, .71, .035, m.orange, None, .64)
    i.done()
    i = new('tu-smc')  # bàn khí nén: ngăn kéo xám, bảng rãnh nhôm nghiêng
    i.b(-.54, .54, -.36, .38, .10, .74, m.white)
    for a in range(2):
        for c in range(4):
            i.b(-.50 + a * .52, -.02 + a * .52, -.372, -.36, .13 + c * .15, .265 + c * .15, m.pale)
            i.b(-.36 + a * .52, -.16 + a * .52, -.385, -.372, .19 + c * .15, .21 + c * .15, m.iron)
    i.loft([(-.55, -.40, .76), (.55, -.40, .76), (.55, .36, 1.20), (-.55, .36, 1.20)], [(-.55, -.42, .80), (.55, -.42, .80), (.55, .34, 1.24), (-.55, .34, 1.24)], m.steel)
    for k in range(9):
        v = -.36 + k * .085
        h = .835 + (v + .42) * .58
        i.b(-.54, .54, v, v + .012, h - .03, h + .004, m.iron)
    pick = R(70)
    for k in range(8):
        u, v = pick.uniform(-.44, .44), pick.uniform(-.28, .22)
        h = .835 + (v + .42) * .58
        i.b(u - .05, u + .05, v - .03, v + .03, h - .02, h + .06, pick.choice([m.azure, m.black, m.chrome, m.white]))
        i.t([(u, v, h + .05), (u + .12, v + .05, h + .16), (u + .22, v, h + .05)], .006, pick.choice([m.red, m.azure, m.red]), 4)
    i.b(-.54, -.50, .30, .36, .74, 1.20, m.white)
    i.b(.50, .54, .30, .36, .74, 1.20, m.white)
    i.wheels(.46, .30, m.rubber, .05)
    i.done()
    i = new('binh-khi')
    i.t([(0, 0, .22), (0, 0, .30), (0, 0, 1.95), (0, 0, 2.06)], [.16, .32, .32, .14], m.azure, 18)
    for k in range(3):
        a = k * math.tau / 3
        i.t([(.24 * math.cos(a), .24 * math.sin(a), .34), (.30 * math.cos(a), .30 * math.sin(a), 0)], .035, m.azure, 5)
    i.c(0, 0, 2.06, 2.18, .03, m.yellow, 8)
    i.cv(-.37, -.31, 0, 1.55, .06, m.white, 12)
    i.b(-.09, .09, -.335, -.31, 1.20, 1.36, m.yellow)
    i.t([(.32, 0, .6), (.6, 0, .6), (.6, .1, 1.4)], .025, m.grey, 6)
    i.done()
    i = new('may-nen')
    i.b(-.84, .84, -.44, .44, .06, .72, m.cream)
    i.b(-.84, .84, -.44, .44, .72, 1.18, m.navy)
    i.b(-.20, .12, -.452, -.44, .84, 1.06, m.pale)
    i.b(-.17, -.02, -.456, -.452, .92, 1.02, m.belt)
    for k in range(7):
        i.b(.34, .74, -.45, -.44, .16 + k * .07, .19 + k * .07, m.iron)
    i.cv(-.47, -.44, .30, 1.0, .035, m.red, 10)
    i.b(-.70, .20, -.25, .25, 1.18, 1.24, m.pale)
    clutter(i, m, R(77), -.6, .1, -.18, .18, 1.24, 7, .16, [m.alloy, m.azure, m.chrome, m.black])
    i.done()

    # ---------- Điện, điện tử ----------

    i = new('ban-plc')  # bàn gỗ ghép, bảng PLC nghiêng
    i.planks(-1.2, 1.2, -.62, .62, .785, .82, m.honey, .13)
    for u in (-1.12, .52):
        i.planks(u, u + .60, -.54, .54, .10, .785, m.honey, .14)
        for a in (u - .01, u + .29, u + .585):
            for v in (-.555, .54):
                i.b(a, a + .025, v, v + .015, .04, .785, m.pale)
    for s, v in ((-1, .16), (1, -.16)):
        for u in (-.62, .42):
            q = [(u - .28, v, .82), (u + .28, v, .82), (u + .28, v - s * .30, 1.24), (u - .28, v - s * .30, 1.24)]
            i.poly(q, m.steel, True)
            i.b(u - .28, u + .28, min(v - s * .31, v - s * .29), max(v - s * .31, v - s * .29), .82, 1.24, m.pale)
            for k in range(8):
                a, c = u - .20 + (k % 4) * .13, .16 + (k // 4) * .34
                p = (a, v - s * .30 * c, .82 + .42 * c)
                i.b(p[0] - .035, p[0] + .035, p[1] - .03, p[1] + .03, p[2] - .02, p[2] + .05, [m.black, m.black, m.red, m.lime, m.black, m.yellow, m.black, m.white][k])
    i.b(-.16, .16, -.40, -.18, .82, .838, m.black)
    i.poly([(-.16, -.18, .838), (.16, -.18, .838), (.16, -.12, 1.05), (-.16, -.12, 1.05)], m.black, True)
    i.done()
    i = new('tu-go')
    i.b(-.95, .95, -.22, .24, 0, 2.0, m.orange)
    for a in range(4):
        u = -.93 + a * .47
        i.b(u, u + .445, -.236, -.22, .06, .62, m.honey[1 + a % 3])
        i.b(u + .03, u + .415, -.232, -.222, .72, 1.92, m.pane)
        i.b(u, u + .03, -.24, -.22, .66, 1.96, m.orange)
        i.b(u + .415, u + .445, -.24, -.22, .66, 1.96, m.orange)
        for h in (1.08, 1.50):
            i.b(u, u + .445, -.238, -.22, h, h + .025, m.orange)
        i.b(u + .20, u + .24, -.255, -.236, .50, .53, m.chrome)
    i.done()
    i = new('ban-lanh-dao')
    i.b(-.82, .82, -.42, .42, .74, .78, m.redwood)
    i.b(-.76, .76, .30, .34, .10, .74, m.redwood)
    for u in (-.76, .32):
        i.b(u, u + .44, -.36, .30, .06, .74, m.redwood)
        for k in range(3):
            i.b(u + .03, u + .41, -.372, -.36, .10 + k * .21, .28 + k * .21, m.dark)
    i.b(-.30, .30, .34, .352, .22, .62, m.dark)
    i.done()
    i = new('ban-xam')  # bàn dài mặt sắt xám đặt thiết bị đo
    i.b(-1.2, 1.2, -.42, .42, .75, .78, m.pale)
    i.legs(1.14, .36, .75, .025, m.grey, .14, .70)
    i.b(-1.10, 1.10, -.34, .34, .16, .18, m.grey)
    for u, w, h, mat in ((-.82, .20, .22, m.cream), (-.26, .16, .14, m.black), (.34, .22, .26, m.pale), (.86, .12, .10, m.azure)):
        i.b(u - w, u + w, -.24, .10, .78, .78 + h, mat)
        i.b(u - w * .8, u + w * .1, .10, .106, .80 + h * .25, .76 + h, m.screen)
        for k in range(2):
            i.cv(.10, .125, u + w * (.35 + k * .35), .78 + h * .5, .018, m.iron, 8)
    i.done()
    i = new('ban-ngan')  # bàn thí nghiệm khung tôn xám có vách ngăn, hai máy tính
    i.b(-.95, .95, -.28, .42, .72, .75, m.grey)
    i.b(-.95, .95, -.42, -.36, .0, 1.10, m.grey)
    for u in (-.95, .91):
        i.along_u([(-.42, 0), (-.42, 1.10), (-.05, 1.10), (.30, .78), (.42, .75), (.42, .68), (.0, .62), (-.10, 0)], u, u + .04, m.grey)
    i.b(-.95, .95, -.42, -.10, 1.10, 1.13, m.pale)
    for u in (-.48, .40):
        i.b(u - .22, u + .22, -.26, -.22, .84, 1.18, m.black)
        i.b(u - .20, u + .20, -.219, -.216, .86, 1.16, m.screen)
        i.b(u - .05, u + .05, -.26, -.16, .75, .84, m.black)
        i.b(u - .20, u + .18, .02, .16, .75, .775, m.black)
        i.b(u + .26, u + .44, -.24, .16, .75, .90, m.black)
    i.b(-.90, .90, -.10, .30, .48, .50, m.iron)
    i.done()
    i = new('tu-dien')
    i.b(-.44, .44, -.31, .31, .05, 1.55, m.cream)
    i.b(-.38, .38, -.322, -.31, .70, 1.46, m.pale)
    i.b(-.38, .38, -.322, -.31, .12, .62, m.cream)
    for k in range(9):
        i.b(-.30, .30, -.33, -.322, .18 + k * .045, .20 + k * .045, m.iron)
    for k in range(3):
        i.b(-.30 + k * .22, -.14 + k * .22, -.332, -.322, 1.20, 1.36, m.black)
        i.cv(-.345, -.32, -.22 + k * .22, 1.02, .03, [m.lime, m.red, m.yellow][k], 8)
    i.done()

    # ---------- Hóa học, thực phẩm ----------

    rng = R(18)
    i = new('ban-hoa')
    i.b(-1.25, 1.25, -.72, .72, .86, .90, m.granite)
    for s in (-1, 1):
        a, b = sorted((s * .22, s * .64))
        i.b(-1.18, 1.18, a, b, .10, .86, m.redwood)
        for k in range(4):
            u = -1.14 + k * .575
            v0, v1 = sorted((s * .64, s * .655))
            i.b(u, u + .545, v0, v1, .16, .80, m.redwood)
            v0, v1 = sorted((s * .655, s * .675))
            i.b(u + .24, u + .30, v0, v1, .64, .67, m.chrome)
    for u in (-1.12, 0, 1.12):
        i.b(u - .02, u + .02, -.14, .14, .90, 1.66, m.redwood)
    for h in (1.20, 1.46, 1.64):
        i.b(-1.12, 1.12, -.14, .14, h, h + .02, m.redwood)
    for h, tall in ((.90, .2), (1.22, .17), (1.48, .13)):
        for k in range(17):
            u = -1.04 + k * .128 + rng.uniform(-.02, .02)
            if abs(u) < .06 or rng.random() < .12:
                continue
            for v in (-.07, .07):
                r, t = rng.uniform(.026, .044), tall * rng.uniform(.55, .9)
                i.t([(u, v, h), (u, v, h + t * .72), (u, v, h + t * .86), (u, v, h + t)], [r, r, r * .45, r * .45], rng.choice([m.amberglass, m.amberglass, m.clear, m.white, m.clear]), 7)
    for u, v in ((-.70, -.42), (.55, .45)):
        i.b(u - .19, u + .19, v - .13, v + .13, .90, .905, m.azure)
        for a, b, c, d in ((-.19, .19, -.135, -.13), (-.19, .19, .13, .135), (-.195, -.19, -.13, .13), (.19, .195, -.13, .13)):
            i.b(u + a, u + b, v + c, v + d, .90, 1.0, m.azure)
        clutter(i, m, rng, u - .13, u + .13, v - .08, v + .08, .905, 5, .11, [m.clear, m.white, m.amberglass])
    for u, v in ((.10, -.45), (-.15, .42)):
        i.b(u - .10, u + .10, v - .07, v + .07, .90, .915, m.iron)
        i.c(u, v, .915, 1.45, .008, m.chrome, 6)
        i.c(u + .07, v, 1.0, 1.42, .011, m.clear, 7)
        i.b(u, u + .08, v - .008, v + .008, 1.22, 1.24, m.chrome)
    i.done()
    i = new('ghe-nhua')
    i.b(-.145, .145, -.145, .145, .43, .455, m.blue)
    for a in (-1, 1):
        for b in (-1, 1):
            i.t([(a * .125, b * .125, .43), (a * .165, b * .165, 0)], .022, m.blue, 4)
    for s in (-1, 1):
        i.b(-.15, .15, s * .145 - .008, s * .145 + .008, .34, .43, m.blue)
        i.b(s * .145 - .008, s * .145 + .008, -.15, .15, .34, .43, m.blue)
    i.done()
    i = new('tu-hut')
    i.b(-.64, .64, -.38, .40, 0, .84, m.grey)
    i.b(-.64, .64, -.40, .40, .84, .88, m.granite)
    i.b(-.64, .64, .30, .40, .88, 2.10, m.grey)
    for u in (-.64, .56):
        i.b(u, u + .08, -.36, .40, .88, 2.10, m.grey)
    i.b(-.64, .64, -.36, .40, 1.86, 2.20, m.grey)
    i.b(-.56, .56, -.30, -.28, 1.30, 1.88, m.pane)
    for s in (-1, 1):
        i.b(s * .30 - .24, s * .30 + .24, -.392, -.38, .10, .74, m.pale)
        i.b(s * .05 - .01, s * .05 + .01, -.41, -.392, .36, .50, m.chrome)
    i.t([(.2, .1, 2.2), (.2, .1, 2.6), (.6, .2, 2.7)], .09, m.grey, 9)
    clutter(i, m, R(44), -.45, .45, -.1, .2, .88, 7, .17, [m.clear, m.amberglass, m.white, m.chrome])
    i.done()
    i = new('tu-say')
    i.b(-.35, .35, -.32, .34, .08, 1.02, m.steel)
    i.b(-.32, .32, -.345, -.32, .12, .84, m.chrome)
    i.b(-.30, .30, -.33, -.32, .87, .99, m.ink)
    i.b(.24, .27, -.375, -.345, .35, .62, m.black)
    for u in (-.28, .28):
        for v in (-.26, .28):
            i.c(u, v, 0, .08, .03, m.black, 6)
    i.done()
    i = new('tu-lanh')
    i.b(-.31, .31, -.30, .32, .03, 1.70, m.pale)
    i.b(-.31, .31, -.325, -.30, .05, 1.10, m.white)
    i.b(-.31, .31, -.325, -.30, 1.12, 1.69, m.white)
    i.b(.23, .25, -.36, -.325, .62, 1.0, m.chrome)
    i.b(.23, .25, -.36, -.325, 1.18, 1.45, m.chrome)
    i.done()

    # ---------- Thư viện, sảnh F1 ----------

    for lod in ('near', 'far'):
        i = new('ke-sach', lod)
        rng = R(25)
        for s in (-1, 1):  # đầu kệ gỗ hình thang
            a, b = sorted((s * 1.46, s * 1.50))
            i.along_u([(-.30, .04), (.30, .04), (.20, 2.02), (-.20, 2.02)], a, b, m.orange)
            i.b(s * 1.505 - .003, s * 1.505 + .003, -.13, .13, 1.62, 1.84, m.clear)
        i.b(-1.46, 1.46, -.012, .012, .08, 1.95, m.pale)
        for k in range(5):
            h, d = .12 + k * .37, .27 - k * .018
            i.b(-1.46, 1.46, -d, d, h, h + .018, m.pale)
            for s in (-1, 1):
                if lod == 'far':
                    a, b = sorted((s * .03, s * (d - .03)))
                    i.b(-1.40, 1.38, a, b, h + .018, h + .27, [m.azure, m.paper, m.cream, m.navy, m.redwood][(k + (s > 0) * 2) % 5])
                    continue
                for u0, u1 in spread(rng, -1.42, 1.42, .115):
                    if rng.random() < .08:
                        continue
                    a, b = sorted((s * .03, s * (d - rng.uniform(.01, .07))))
                    i.b(u0, u1 - .004, a, b, h + .018, h + .018 + rng.uniform(.19, .29), rng.choice([m.azure, m.paper, m.cream, m.navy, m.redwood, m.white, m.lime, m.paper, m.azure, m.yellow]))
        i.done()
    i = new('ban-doc')
    i.planks(-.90, .90, -.45, .45, .725, .755, m.honey)
    i.legs(.84, .39, .725, .022, m.pale, None, .66)
    i.b(-.84, .84, -.012, .012, .20, .24, m.pale)
    i.done()
    i = new('quay')
    i.b(-1.2, 1.2, .16, .36, 0, 1.06, m.redwood)
    i.b(-1.24, 1.24, .10, .40, 1.06, 1.10, m.orange)
    i.b(-1.2, 1.2, -.36, .16, .70, .74, m.orange)
    for u in (-1.2, 1.16):
        i.b(u, u + .04, -.36, .16, 0, .74, m.redwood)
    for k in range(5):
        i.b(-1.12 + k * .46, -.76 + k * .46, .36, .368, .14, .92, m.orange)
    i.b(-.55, -.10, -.02, .02, .84, 1.16, m.black)
    i.b(-.36, -.28, -.05, .05, .74, .86, m.black)
    i.b(-.55, -.12, -.28, -.14, .74, .765, m.black)
    i.done()
    i = new('chau-cay')
    i.t([(0, 0, 0), (0, 0, .36)], [.15, .23], m.white, 14)
    rng = R(30)
    for k in range(38):
        a, t = rng.uniform(0, math.tau), rng.uniform(.3, 1.0)
        r = .32 * (1 - abs(t - .5) * .9)
        i.poly([(0, 0, .34 + t * .5), (r * math.cos(a) * .6 - .04 * math.sin(a), r * math.sin(a) * .6 + .04 * math.cos(a), .42 + t * .75), (r * math.cos(a), r * math.sin(a), .36 + t * .78), (r * math.cos(a) * .6 + .04 * math.sin(a), r * math.sin(a) * .6 - .04 * math.cos(a), .42 + t * .75)], m.leaf)
    i.done()
    for kind, tint in (('sofa-vang', m.lemon), ('sofa-la', m.apple), ('sofa-xanh', m.blue)):
        i = new(kind)  # một múi ghế cong 30 độ, bán kính trong 1.05 m
        a0, a1 = -math.pi / 12, math.pi / 12
        ring = lambda r0, r1: [(r * math.sin(a), 1.4 - r * math.cos(a)) for r, a in ((r0, a0), (r0, 0), (r0, a1), (r1, a1), (r1, 0), (r1, a0))]
        flip = lambda pts: [(u, 1.4 - v) for u, v in pts]
        i.slab(flip(ring(1.05, 1.68)), .06, .42, tint)
        i.slab(flip(ring(1.62, 1.80)), .10, .92, tint)
        i.done()
    i = new('ban-tron')
    i.c(0, 0, .44, .48, .45, m.white, 24)
    ring = [(.30 * math.cos(k * math.tau / 16), .30 * math.sin(k * math.tau / 16), .02) for k in range(17)]
    i.t(ring, .012, m.black, 4)
    for k in range(6):
        a = k * math.tau / 6
        i.t([(.30 * math.cos(a), .30 * math.sin(a), .02), (.20 * math.cos(a + .5), .20 * math.sin(a + .5), .44)], .010, m.black, 4)
    i.done()
    i = new('quat-tran')  # gốc đặt ở trần, cánh nằm dưới 0,45 m
    i.c(0, 0, -.42, 0, .012, m.white, 6)
    i.c(0, 0, -.52, -.40, .10, m.white, 14)
    for k in range(3):
        a = k * math.tau / 3 + .3
        x, y = math.cos(a), math.sin(a)
        i.poly([(x * .10 - y * .04, y * .10 + x * .04, -.47), (x * .62 - y * .075, y * .62 + x * .075, -.465), (x * .62 + y * .06, y * .62 - x * .06, -.485), (x * .10 + y * .03, y * .10 - x * .03, -.48)], m.white, True)
    i.done()
    outdoors(group, m)
    return m


def outdoors(group, m):
    """Lan can, bàn ghế ngoài hiên và chậu cây dọc Khu A, theo ảnh chụp tháng 12/2026."""
    R = random.Random
    bar = surface('Nội thất · song lan can kem', (.66, .655, .60), .5)
    capping = surface('Nội thất · tay vịn lan can', (.60, .60, .565), .5)
    steel, grip = surface('Nội thất · song lan can thép', (.33, .345, .355), .5, metal=.45), surface('Nội thất · tay vịn thép', (.42, .435, .445), .5, metal=.45)
    for kind, long, bar, capping in (('lan-can', 1.5, bar, capping), ('lan-can-ngan', .5, bar, capping), ('lan-can-thep', 1.5, steel, grip), ('lan-can-thep-ngan', .5, steel, grip)):
        for lod in ('near', 'far'):
            i = Item(group, kind, lod, out=True, near=17, reach=190)
            half = long / 2
            i.b(-half, half, -.028, .028, .985, 1.03, capping)
            i.b(-half, half, -.014, .014, .27, .30, bar)
            n = round(long / .125) if lod == 'near' else round(long / .375)
            wide = .016 if lod == 'near' else .022
            for k in range(n):
                u = -half + long * (k + .5) / n
                i.b(u - wide / 2, u + wide / 2, -.021, .021, .20, .985, bar)
            if lod == 'near' or long > 1:
                i.b(-half - .0, -half + .035, -.028, .028, .18, 1.0, capping)
            i.done()

    for lod in ('near', 'far'):  # bàn tự học vách gỗ cam
        i = Item(group, 'ban-cam', lod)
        i.b(-.60, .60, -.38, .36, .72, .75, m.orange)
        i.b(-.60, .60, -.40, -.375, .72, 1.18, m.orange)
        for s in (-1, 1):
            i.b(s * .60 - .014, s * .60 + .014, -.40, .16, .72, 1.18, m.orange)
            if lod == 'near':
                i.b(s * .54 - .02, s * .54 + .02, -.33, -.29, 0, .72, m.white)
                i.b(s * .54 - .02, s * .54 + .02, .27, .31, 0, .72, m.white)
                i.b(s * .54 - .018, s * .54 + .018, -.33, .31, .10, .135, m.white)
        i.done()
        i = Item(group, 'ghe-xep', lod)
        i.b(-.20, .20, -.19, .19, .43, .455, m.grey)
        i.poly([(-.20, .20, .62), (.20, .20, .62), (.20, .25, .86), (-.20, .25, .86)], m.grey, True)
        if lod == 'near':
            for s in (-1, 1):
                u = s * .205
                i.t([(u, .26, .87), (u, .17, .45), (u, -.20, .015)], .012, m.chrome, 5)
                i.t([(u * .92, -.18, .44), (u * .92, .24, .015)], .012, m.chrome, 5)
            i.cu(-.2, .2, -.20, .02, .011, m.chrome, 5)
        i.done()

    varnish = [m.honey[0], m.honey[2], m.honey[3]]
    i = Item(group, 'ban-picnic')  # bàn gỗ thông đánh bóng liền hai băng ghế, khung sắt đen chữ A
    i.planks(-.90, .90, -.37, .37, .73, .775, varnish, .148)
    for s in (-1, 1):
        i.planks(-.90, .90, s * .72 - .14, s * .72 + .14, .43, .47, varnish, .14)
    for u in (-.64, .64):
        for s in (-1, 1):
            i.loft([(u - .045, s * .20 - .04, .73), (u + .045, s * .20 - .04, .73), (u + .045, s * .20 + .04, .73), (u - .045, s * .20 + .04, .73)],
                   [(u - .045, s * .66 - .04, 0), (u + .045, s * .66 - .04, 0), (u + .045, s * .66 + .04, 0), (u - .045, s * .66 + .04, 0)], m.black)
        i.b(u - .035, u + .035, -.80, .80, .35, .43, m.black)
        i.b(u - .035, u + .035, -.34, .34, .66, .73, m.black)
    i.done()

    # Chậu gốm trắng xoắn, miệng xanh bạc hà, trồng cây lá dày thành hai tầng tán.
    mint = surface('Nội thất · men xanh bạc hà', (.36, .60, .52), .25)
    foliage = [m.leaf, surface('Nội thất · lá non', (.085, .215, .045), .75, double=True), surface('Nội thất · lá sẫm', (.022, .078, .020), .75, double=True)]

    def pot(i, fine):
        rings, sides = ((0, .20), (.10, .24), (.34, .285), (.56, .275), (.66, .255), (.68, .265)), 20 if fine else 8
        for n, ((h0, r0), (h1, r1)) in enumerate(zip(rings, rings[1:])):
            for k in range(sides):
                a, b = (k + n * .8) * math.tau / sides, (k + 1 + n * .8) * math.tau / sides
                c, d = a + .8 * math.tau / sides, b + .8 * math.tau / sides
                swell = 1.0 if k % 2 else .955
                i.poly([(r0 * swell * math.cos(a), r0 * swell * math.sin(a), h0), (r0 * swell * math.cos(b), r0 * swell * math.sin(b), h0),
                        (r1 * swell * math.cos(d), r1 * swell * math.sin(d), h1), (r1 * swell * math.cos(c), r1 * swell * math.sin(c), h1)], mint if n > 2 else m.white, True)
        i.c(0, 0, .60, .62, .24, m.dark, sides)

    def leaves(i, pick, count, blob, size):
        cx, cy, ch, ru, rh = blob
        for _ in range(count):
            a, t = pick.uniform(0, math.tau), pick.uniform(-1, 1)
            r = ru * math.sqrt(max(0, 1 - t * t)) * pick.uniform(.72, 1.05)
            p = (cx + r * math.cos(a), cy + r * math.sin(a), ch + rh * t)
            w, droop, turn = size * pick.uniform(.7, 1.2), pick.uniform(-.5, .15), a + pick.uniform(-.7, .7)
            du, dv = math.cos(turn), math.sin(turn)
            i.poly([p, (p[0] + du * w * .5 - dv * w * .30, p[1] + dv * w * .5 + du * w * .30, p[2] + droop * w * .3), (p[0] + du * w, p[1] + dv * w, p[2] + droop * w),
                    (p[0] + du * w * .5 + dv * w * .30, p[1] + dv * w * .5 - du * w * .30, p[2] + droop * w * .3)], pick.choice(foliage))

    for lod, count, size in (('near', 520, .15), ('far', 150, .27)):
        i = Item(group, 'chau-xoan', lod, near=16, reach=90)
        pot(i, lod == 'near')
        i.t([(0, 0, .6), (.03, .02, 1.3), (-.02, .01, 2.1)], .022, m.dark, 5)
        for blob, share in (((0, 0, 1.10, .27, .40), .4), ((0, 0, 1.86, .33, .48), .6)):
            leaves(i, R(41 + int(share * 10)), int(count * share), blob, size)
        i.done()
        i = Item(group, 'chau-bang', lod, near=16, reach=90)  # bàng Singapore lá to
        pot(i, lod == 'near')
        for k, (du, dv) in enumerate(((.10, .05), (-.12, .08), (.02, -.14))):
            i.t([(0, 0, .6), (du * .6, dv * .6, 1.2), (du * 1.6, dv * 1.6, 1.9)], .016, m.dark, 4)
            leaves(i, R(60 + k), 34 if lod == 'near' else 20, (du * 1.4, dv * 1.4, 1.55, .30, .55), .36)
        i.done()

    i = Item(group, 'thung-phan-loai')  # tủ rác ba ngăn dán hình rau quả, giấy, nhựa
    i.b(-.80, .80, -.26, .26, .05, 1.0, m.pale)
    i.b(-.83, .83, -.29, .29, 1.0, 1.06, m.black)
    i.b(-.80, .80, -.27, -.24, 1.06, 1.24, m.black)
    pick = R(77)
    for k, tones in enumerate(((m.green, m.yellow, m.tangerine), (m.azure, m.grey, m.card), (m.lime, m.yellow, m.teal))):
        u = -.53 + k * .53
        i.b(u - .24, u + .24, .26, .272, .10, .96, m.white)
        i.b(u - .16, u + .16, .272, .278, .80, .90, m.black)
        i.b(u - .15, u + .15, .272, .276, .14, .19, m.red)
        for _ in range(5):
            a, h, w = u + pick.uniform(-.14, .14), pick.uniform(.30, .70), pick.uniform(.03, .065)
            i.b(a - w, a + w, .272, .276 + pick.uniform(0, .003), h - w * .8, h + w * .8, pick.choice(tones))
    for u in (-.72, .72):
        i.cv(-.2, .2, u, .04, .035, m.rubber, 8)
    i.done()

    i = Item(group, 'ghe-cho')  # băng bốn ghế nhựa xanh
    for k in range(4):
        u = -.78 + k * .52
        i.b(u - .22, u + .22, -.20, .20, .42, .45, m.blue)
        i.poly([(u - .22, .20, .50), (u + .22, .20, .50), (u + .22, .27, .84), (u - .22, .27, .84)], m.blue, True)
        i.t([(u, .20, .44), (u, .24, .62)], .015, m.iron, 5)
    i.b(-1.05, 1.05, -.03, .03, .36, .41, m.iron)
    for u in (-.8, .8):
        i.b(u - .03, u + .03, -.03, .03, .03, .38, m.iron)
        i.b(u - .03, u + .03, -.26, .26, 0, .03, m.iron)
    i.done()

    i = Item(group, 'ghe-hoi-truong')  # cụm năm ghế gập bọc nỉ đỏ
    fabric = surface('Nội thất · nỉ đỏ hội trường', (.17, .012, .016), .75)
    for k in range(5):
        u = -1.1 + k * .55
        i.along_u([(-.02, .42), (.02, .86), (.09, .86), (.10, .42)], u - .23, u + .23, fabric)
        i.along_u([(.10, .40), (.16, .98), (.22, .97), (.17, .40)], u - .22, u + .22, m.dark)
        i.along_u([(-.05, .84), (.13, .60), (.16, .98), (.12, 1.0)], u - .23, u + .23, fabric)
    for k in range(6):
        u = -1.375 + k * .55
        i.b(u - .025, u + .025, -.24, .16, .02, .62, m.iron)
        i.b(u - .03, u + .03, -.28, .10, .62, .655, m.redwood)
    i.done()

    i = Item(group, 'may-ban-nuoc')  # máy bán nước tự động màu cam
    i.b(-.50, .50, -.40, .40, .06, 1.92, m.tangerine)
    i.b(-.46, .16, .40, .412, .70, 1.80, m.black)
    for r in range(4):
        i.b(-.44, .14, .412, .418, .78 + r * .26, .79 + r * .26, m.white)
        for k in range(6):
            i.b(-.42 + k * .095, -.36 + k * .095, .412, .43, .79 + r * .26, .95 + r * .26, [m.red, m.lime, m.azure, m.yellow, m.white, m.clear][(k + r) % 6])
    i.b(.21, .45, .40, .415, 1.10, 1.56, m.screen)
    i.b(-.40, .10, .40, .42, .24, .46, m.black)
    i.done()

    i = Item(group, 'thung-rac')
    i.b(-.17, .17, -.17, .17, 0, .62, m.iron)
    i.b(-.19, .19, -.19, .19, .62, .66, m.black)
    i.b(-.13, .13, .17, .175, .42, .56, m.black)
    i.done()

    i = Item(group, 'ban-du')  # bàn tròn dưới dù xanh gấp hờ
    canvas = surface('Nội thất · vải dù xanh đậm', (.015, .045, .19), .75, double=True)
    i.c(0, 0, .70, .735, .42, m.white, 20)
    i.c(0, 0, .02, 2.62, .028, m.white, 8)
    i.c(0, 0, 0, .07, .26, m.iron, 14)
    for k in range(8):
        a, b = k * math.tau / 8, (k + 1) * math.tau / 8
        i.poly([(0, 0, 2.62), (1.42 * math.cos(a), 1.42 * math.sin(a), 2.12), (1.42 * math.cos(b), 1.42 * math.sin(b), 2.12)], canvas, True)
        i.poly([(1.42 * math.cos(a), 1.42 * math.sin(a), 2.12), (1.42 * math.cos(a), 1.42 * math.sin(a), 1.98), (1.42 * math.cos(b), 1.42 * math.sin(b), 1.98), (1.42 * math.cos(b), 1.42 * math.sin(b), 2.12)], canvas, True)
        i.t([(0, 0, 2.05), (.75 * math.cos(a), .75 * math.sin(a), 2.33)], .012, m.white, 4)
    i.done()
