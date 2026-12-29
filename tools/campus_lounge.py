"""Vật mẫu của Beehive, quán Synary, siêu thị Thành Đạt và các hành lang mới.

Beehive chép theo ảnh khu tự học dưới tòa Trung tâm: ghế hộp gỗ gấp khúc nệm vàng – xanh – nâu, bàn mặt lục giác,
cột xám chân vàng có băng gỗ ôm quanh. Quán Synary và cửa hàng chép theo ảnh chụp bên trong quán, tour 360.
Trục vật mẫu như campus_furniture: mặt trước quay về −v.
"""
import math
import random

import campus_signs as signs
from campus_furniture import FOOT, Item, Paint
from campus_kit import emissive
from campus_mesh import surface

CEILING = 3.52  # trần tầng hầm Beehive tính từ sàn; cột mẫu cao tới đây

FOOT.update({
    'ghe-ong': None, 'ban-ong': (-.30, .30, -.30, .30, .80), 'cot-ong': (-1.02, 1.02, -1.02, 1.02, .48), 'cot-xam': (-.42, .42, -.42, .42, 3.6),
    'ghe-banh-cam': (-.33, .33, -.30, .33, .48), 'ghe-banh-xam': (-.33, .33, -.30, .33, .48), 'ghe-cafe': (-.26, .26, -.25, .28, .47), 'ghe-bar': (-.19, .19, -.19, .19, .76),
    'ban-cafe': (-.36, .36, -.36, .36, .76), 'ban-tron-go': (-.55, .55, -.55, .55, .76), 'ghe-nan-do': (-.25, .25, -.25, .27, .46), 'ghe-nan-xanh': (-.25, .25, -.25, .27, .46),
    'ke-hang': (-.62, .62, -.44, .44, 1.65), 'ke-tuong': (-.62, .62, -.05, .40, 2.05), 'tu-mat-ba': (-.95, .95, -.40, .38, 2.1), 'tu-kem': (-.75, .75, -.36, .36, .92),
    'quay-tien': (-.95, .95, -.38, .38, 1.35), 'tu-banh': (-.62, .62, -.36, .36, 1.35), 'cay-vang': (-.42, .42, -.42, .42, 2.4), 'ghe-inox': (-.85, .85, -.28, .28, .80),
    'ghe-ban-viet': (-.28, .34, -.42, .28, .47), 'ghe-xoay-xanh': (-.20, .20, -.20, .20, .50), 'phuy': (-.31, .31, -.31, .31, .95), 'ban-du-do': None,
})


def picture(item, u0, u1, v, h0, h1, key, *, lit=False, face=-1, tilt=0.0, crop=(0, 1)):
    """Dán ảnh biển lên mặt phẳng dọc của vật mẫu, nhìn đúng chiều từ phía `face`·v."""
    a, b = (u1, u0) if face < 0 else (u0, u1)
    signs.quad(item.mesh, [(a, -v, h0), (b, -v, h0), (b, -v - tilt * face, h1), (a, -v - tilt * face, h1)], key, lit, crop)


def goods(item, u0, u1, v, h0, h1, key, face=-1, lit=False):
    """Một hàng hàng hóa: dải ảnh có phần đầu trong suốt, thêm hộp tối phía sau cho có khối."""
    wide = (h1 - h0) * signs.ratio(key)
    count = max(1, round((u1 - u0) / wide))
    for k in range(count):
        a, b = u0 + (u1 - u0) * k / count, u0 + (u1 - u0) * (k + 1) / count
        picture(item, a, b, v, h0, h1, key, lit=lit, face=face)


def tub(item, cloth, wood, m):
    """Ghế bành vỏ sò quán cà phê: thân ôm tròn, bốn chân gỗ xiên."""
    n = 9
    arc = [math.pi * (-.08 + 1.16 * k / (n - 1)) for k in range(n)]
    low = [(.31 * math.cos(a), .02 + .29 * math.sin(a)) for a in arc]
    high = [(.35 * math.cos(a), .04 + .33 * math.sin(a)) for a in arc]
    for k in range(n - 1):
        (a, b), (c, d) = low[k], low[k + 1]
        (e, f), (g, h) = high[k], high[k + 1]
        rise = lambda t: .66 + .17 * math.sin(max(0, min(math.pi, math.pi * t)))
        p, q = rise(k / (n - 1)), rise((k + 1) / (n - 1))
        inner = .86
        item.loft([(a * inner, b * inner, .40), (c * inner, d * inner, .40), (g * inner, h * inner, q), (e * inner, f * inner, p)], [(a, b, .34), (c, d, .34), (g, h, q), (e, f, p)], cloth)
    item.slab([(-.27, -.27), (.27, -.27), (.30, .06), (.20, .25), (-.20, .25), (-.30, .06)], .33, .46, cloth)
    for a in (-1, 1):
        for b in (-1, 1):
            item.t([(a * .20, b * .17, .34), (a * .27, b * .25, 0)], [.022, .013], wood, 6)


def slatted(item, shell, m):
    """Ghế nhựa đúc nan ngang của khu ngồi cửa hàng."""
    item.b(-.23, .23, -.22, .21, .43, .46, shell)
    for a in (-1, 1):
        item.t([(a * .21, -.20, .44), (a * .24, -.24, 0)], .020, shell, 6)
        item.t([(a * .21, .20, .44), (a * .24, .27, 0)], .020, shell, 6)
        item.t([(a * .22, .20, .44), (a * .22, .27, .86)], .020, shell, 6)
        item.t([(a * .23, -.18, .44), (a * .25, -.16, .64), (a * .24, .22, .66)], .016, shell, 6)
    for k in range(5):
        h = .53 + k * .075
        v = .205 + (h - .44) * .15
        item.b(-.22, .22, v - .012, v + .012, h, h + .045, shell)


def build(group):
    m = Paint()
    flat = lambda name, color, rough=.5, **k: surface('Nội thất · ' + name, color, rough, **k)
    new = lambda kind, lod='', **k: Item(group, kind, lod, **k)
    mustard, aqua, cocoa = flat('nệm vàng mù tạt', (.62, .30, .012), .75), flat('nệm xanh trời Beehive', (.135, .47, .61), .75), flat('nệm nâu ca cao', (.145, .062, .038), .75)
    ash = [flat('gỗ sồi Beehive', (.40, .235, .105)), flat('gỗ sồi Beehive sẫm', (.33, .185, .078)), flat('gỗ sồi Beehive nhạt', (.46, .285, .135))]
    pillar, sunny = flat('cột xám Beehive', (.40, .415, .425), .75), flat('chân cột vàng Beehive', (.74, .66, .030), .75)
    tan, wood = flat('gỗ tần bì quán', (.50, .285, .115)), flat('chân gỗ ghế quán', (.42, .225, .085))
    coral, graphite = flat('da cam đất', (.60, .165, .062), .5), flat('nỉ xám than', (.060, .066, .074), .75)
    lime, tomato = flat('nhựa xanh nõn chuối', (.33, .60, .045)), flat('nhựa đỏ cà chua', (.60, .022, .016))
    glow = emissive('Ánh đèn trong tủ', (.92, .97, 1.0), 1.4)

    # ---------- Beehive ----------
    i = new('ghe-ong')  # ba hộp gỗ nối gấp khúc, tâm ở hộp xanh
    def crate(cx, cv, yaw, long, cloth, skew):
        c, s = math.cos(yaw), math.sin(yaw)
        turn = lambda a, b: (cx + a * c - b * s, cv + a * s + b * c)
        half, deep = long / 2, .33
        flat_ = [turn(-half - skew[0] * deep, -deep), turn(half + skew[1] * deep, -deep), turn(half - skew[1] * deep, deep), turn(-half + skew[0] * deep, deep)]
        lean = [turn(a, b) for a, b in ((-half - skew[0] * deep + .03, -deep + .03), (half + skew[1] * deep - .03, -deep + .03), (half - skew[1] * deep - .03, deep - .03), (-half + skew[0] * deep + .03, deep - .03))]
        i.slab(lean, 0, .035, m.black)
        i.slab(flat_, .035, .385, ash[int(long * 10) % 3])
        i.slab(flat_, .385, .47, cloth)
    crate(0, 0, 0, 1.35, aqua, (.58, .58))
    a = math.radians(60)
    crate(-1.27, .52, -a, 1.25, mustard, (0, .58))
    crate(1.06, .40, a, .95, cocoa, (.58, 0))
    i.done()
    i = new('ban-ong')
    hexa = [(.42 * math.cos(k * math.pi / 3), .36 * math.sin(k * math.pi / 3)) for k in range(6)]
    i.slab(hexa, .755, .785, tan)
    i.slab([(u * 1.005, v * 1.005) for u, v in hexa], .745, .757, m.dark)
    i.c(0, 0, .01, .75, .045, m.grey, 12)
    i.c(0, 0, 0, .012, .22, m.grey, 20)
    i.done()
    for kind, bench in (('cot-ong', True), ('cot-xam', False)):
        i = new(kind)
        i.b(-.41, .41, -.41, .41, 1.02, CEILING, pillar)
        i.b(-.412, .412, -.412, .412, 0, 1.02, sunny)
        i.c(.47, -.30, 0, CEILING, .035, m.pale, 8)
        i.b(.41, .44, -.05, .05, .92, 1.08, m.white)
        if bench:
            ring = [(1.02 * math.cos(k * math.tau / 24), 1.02 * math.sin(k * math.tau / 24)) for k in range(24)]
            for k in range(24):
                (a, b), (c, d) = ring[k], ring[(k + 1) % 24]
                f = .40 / max(abs(math.cos(math.atan2(b, a))), abs(math.sin(math.atan2(b, a)))) / 1.02
                g = .40 / max(abs(math.cos(math.atan2(d, c))), abs(math.sin(math.atan2(d, c)))) / 1.02
                i.loft([(a, b, .43), (c, d, .43), (c * g, d * g, .43), (a * f, b * f, .43)], [(a, b, .465), (c, d, .465), (c * g, d * g, .465), (a * f, b * f, .465)], ash[(k // 4) % 3])
            for k in range(8):
                p = (k + .5) * math.tau / 8
                i.c(.90 * math.cos(p), .90 * math.sin(p), 0, .43, .028, m.grey, 8)
            for h in (2.02, 2.42):  # hai tầng kệ gỗ mỏng ôm hai mặt cột
                i.b(-.72, .72, -.70, -.41, h, h + .028, ash[2])
                i.b(-.70, -.41, -.70, .72, h, h + .028, ash[0])
        i.done()

    # ---------- Quán cà phê Synary ----------
    i = new('ghe-banh-cam')
    tub(i, coral, wood, m)
    i.done()
    i = new('ghe-banh-xam')
    tub(i, graphite, wood, m)
    i.done()
    i = new('ghe-cafe')  # ghế gỗ lưng cong, nệm đen
    i.b(-.23, .23, -.21, .20, .43, .475, graphite)
    for a in (-1, 1):
        i.t([(a * .20, -.17, .44), (a * .245, -.23, 0)], [.020, .013], wood, 6)
        i.t([(a * .20, .18, .44), (a * .245, .27, 0)], [.020, .013], wood, 6)
        i.t([(a * .245, -.10, .44), (a * .27, -.06, .66), (a * .27, .16, .72)], .017, wood, 6)
    ring = [(.27 * math.cos(t), .02 + .24 * math.sin(t)) for t in [math.pi * k / 8 for k in range(9)]]
    for (a, b), (c, d) in zip(ring, ring[1:]):
        i.loft([(a, b, .70), (c, d, .70), (c * .9, d * .9, .70), (a * .9, b * .9, .70)], [(a * 1.04, b * 1.04, .80), (c * 1.04, d * 1.04, .80), (c * .95, d * .95, .80), (a * .95, b * .95, .80)], graphite)
    i.done()
    i = new('ghe-bar')
    i.c(0, 0, .70, .74, .18, coral, 20)
    i.t([(0, 0, .02), (0, 0, .70)], .025, m.black, 8)
    i.c(0, 0, 0, .02, .21, m.black, 20)
    i.t([(.17 * math.cos(k * math.tau / 16), .17 * math.sin(k * math.tau / 16), .28) for k in range(17)], .010, m.black, 5)
    i.done()
    i = new('ban-cafe')
    i.planks(-.36, .36, -.36, .36, .73, .765, [tan, ash[2], tan, ash[0]], .12)
    i.b(-.03, .03, -.03, .03, .02, .73, m.black)
    i.b(-.24, .24, -.24, .24, 0, .02, m.black)
    i.done()
    i = new('ban-tron-go')
    i.c(0, 0, .73, .765, .55, tan, 32)
    i.c(0, 0, .02, .73, .05, m.black, 12)
    i.c(0, 0, 0, .02, .32, m.black, 24)
    i.done()
    i = new('tu-banh')  # tủ bánh kính, đèn vàng ba tầng
    i.b(-.62, .62, -.34, .36, 0, .52, m.black)
    i.b(-.62, .62, -.36, -.34, .47, .50, m.amber)
    for h in (.52, .80, 1.08):
        i.b(-.60, .60, -.30, .32, h, h + .015, m.chrome)
        i.b(-.60, .60, .28, .30, h + .20, h + .225, glow)
        pick = random.Random(int(h * 100))
        for k in range(9):
            u = -.52 + k * .13
            i.c(u, pick.uniform(-.20, .02), h + .015, h + .07 + pick.random() * .04, .045, pick.choice([m.amber, m.dark, m.cream, m.red, m.orange]), 10)
    for u in (-.62, .60):
        i.b(u, u + .02, -.34, .36, .52, 1.34, m.chrome)
    i.b(-.62, .62, -.34, .36, 1.32, 1.36, m.black)
    i.b(-.60, .60, .33, .36, .52, 1.32, m.pane)
    i.done()
    leaf = [m.leaf, flat('lá non cây quán', (.075, .20, .030), .75, double=True)]
    bloom = flat('hoa vàng rủ', (.78, .66, .015), .75, double=True)
    i = new('cay-vang', near=20, reach=60)  # cây giả hoa vàng rủ giữa quán
    rng = random.Random(8)
    i.t([(0, 0, 0), (.05, .02, .7), (-.04, .05, 1.35), (.03, 0, 1.85)], [.13, .10, .085, .06], m.dark, 9)
    for k in range(9):
        a = k * math.tau / 9 + rng.uniform(-.2, .2)
        r, h = rng.uniform(.9, 1.5), rng.uniform(2.3, 2.9)
        i.t([(.0, .03, 1.5 + k * .04), (r * .5 * math.cos(a), r * .5 * math.sin(a), h - .35), (r * math.cos(a), r * math.sin(a), h)], [.045, .028, .012], m.dark, 6)
    for k in range(250):
        a, r = rng.uniform(0, math.tau), 1.65 * math.sqrt(rng.random())
        h, s = 2.35 + rng.uniform(0, .75) * (1.15 - r / 1.65 * .7), rng.uniform(.10, .19)
        u, v, t = r * math.cos(a), r * math.sin(a), rng.uniform(0, 3)
        i.poly([(u - s * math.cos(t), v - s * math.sin(t), h), (u - s * .4 * math.sin(t), v + s * .4 * math.cos(t), h - .05), (u + s * math.cos(t), v + s * math.sin(t), h - .02), (u + s * .4 * math.sin(t), v - s * .4 * math.cos(t), h + .05)], leaf[k % 2])
    for k in range(34):
        a, r = rng.uniform(0, math.tau), rng.uniform(.5, 1.6)
        u, v, top, long = r * math.cos(a), r * math.sin(a), rng.uniform(2.15, 2.5), rng.uniform(.3, .62)
        for q in range(7):
            h, s = top - long * q / 7, .055 * (1.1 - q / 8)
            t = q * 1.9 + k
            i.poly([(u - s * math.cos(t), v - s * math.sin(t), h), (u, v, h - .055), (u + s * math.cos(t), v + s * math.sin(t), h), (u, v, h + .05)], bloom)
    i.done()

    # ---------- Siêu thị Thành Đạt ----------
    for kind, shell in (('ghe-nan-do', tomato), ('ghe-nan-xanh', lime)):
        i = new(kind)
        slatted(i, shell, m)
        i.done()
    for lod in ('near', 'far'):
        i = new('ke-hang', lod)  # kệ hai mặt giữa cửa hàng, thép đen, bốn tầng hàng
        i.b(-.60, .60, -.42, .42, 0, .14, m.black)
        i.b(-.60, .60, -.015, .015, .14, 1.62, m.black)
        for u in (-.62, .60):
            i.b(u, u + .02, -.42, .42, 0, .16, m.black)
            i.b(u, u + .02, -.04, .04, .16, 1.62, m.black)
        for k, h in enumerate((.14, .50, .86, 1.22)):
            for face in (-1, 1):
                deep = .40 if k == 0 else .34
                if k:
                    i.b(-.60, .60, *sorted((face * .015, face * deep)), h - .025, h, m.black)
                i.b(-.60, .60, *sorted((face * deep, face * (deep + .012))), h - .035, h + .012, m.white)
                goods(i, -.59, .59, face * (deep - .05), h, h + .285, f'ke-{(k + (face > 0) * 3) % 6}', face)
                if lod == 'near':
                    i.b(-.585, .585, *sorted((face * .03, face * (deep - .06))), h, h + .20, [m.grey, m.navy, m.cream, m.redwood][k])
        i.done()
        i = new('ke-tuong', lod)  # kệ một mặt sát tường
        i.b(-.60, .60, .0, .38, 0, .14, m.white)
        i.b(-.60, .60, .36, .39, .14, 2.02, m.pale)
        for k, h in enumerate((.14, .52, .90, 1.28, 1.64)):
            if k:
                i.b(-.60, .60, .04, .37, h - .025, h, m.pale)
            i.b(-.60, .60, .0 if k == 0 else .04, .012 if k == 0 else .052, h - .035, h + .012, m.white)
            goods(i, -.59, .59, .09, h, h + .29, f'ke-{(k * 2 + 1) % 6}')
            if lod == 'near':
                i.b(-.585, .585, .11, .35, h, h + .20, [m.azure, m.cream, m.grey, m.redwood, m.navy][k])
        i.done()
        i = new('tu-mat-ba', lod)  # tủ mát ba cánh, đèn trong
        i.b(-.95, .95, -.30, .38, 0, .16, m.black)
        i.b(-.95, .95, .30, .38, .16, 2.1, m.white)
        for u in (-.95, .91):
            i.b(u, u + .04, -.34, .38, .16, 2.1, m.white)
        i.b(-.95, .95, -.36, .38, 1.88, 2.1, m.azure)
        i.b(-.90, .90, -.02, .0, 1.84, 1.87, glow)
        for k, h in enumerate((.18, .52, .86, 1.20, 1.54)):
            i.b(-.91, .91, -.26, .30, h - .02, h, m.chrome)
            goods(i, -.90, .90, -.20, h, h + .30, f'ke-{(k + 2) % 6}', lit=True)
        for u in (-.95, -.33, .30, .91):
            i.b(u, u + .04, -.38, -.34, .16, 1.88, m.black)
        for u in (-.38, .26, .86):
            i.b(u, u + .02, -.42, -.38, .85, 1.25, m.chrome)
        i.done()
    i = new('tu-kem')
    i.b(-.75, .75, -.34, .34, .06, .82, m.white)
    i.b(-.77, .77, -.36, .36, .82, .87, m.pale)
    i.b(-.70, .70, -.30, .30, .87, .885, m.pane)
    i.b(-.752, .752, -.345, -.34, .30, .62, m.sky if hasattr(m, 'sky') else m.azure)
    for a in (-.6, .6):
        i.c(a, 0, 0, .06, .05, m.black, 8)
    i.done()
    i = new('quay-tien')  # quầy tính tiền mặt gỗ, thân xám
    i.b(-.95, .95, -.34, .34, 0, .92, m.pale)
    i.b(-.97, .97, -.38, .38, .92, .97, tan)
    for u in (-.32, .32):
        i.b(u - .004, u + .004, -.345, -.338, .05, .90, m.grey)
    i.b(.28, .66, .02, .06, 1.02, 1.32, m.black)
    i.b(.30, .64, .062, .066, 1.04, 1.30, m.screen)
    i.b(.42, .52, .0, .08, .97, 1.04, m.black)
    i.b(.24, .70, .10, .30, .97, 1.0, m.black)
    i.b(-.30, .02, -.10, .22, .97, 1.10, m.iron)
    goods(i, -.90, -.36, -.30, .97, 1.22, 'ke-4')
    i.b(-.90, -.36, -.28, -.05, .97, 1.12, m.redwood)
    i.done()

    # ---------- Hành lang, lớp ngoại ngữ, phòng thí nghiệm ----------
    i = new('ghe-inox')  # băng ba ghế inox đục lỗ
    for k in range(3):
        u = -.56 + k * .56
        i.along_u([(-.24, .425), (.20, .405), (.21, .42), (-.24, .44)], u - .25, u + .25, m.steel)
        i.along_u([(.20, .44), (.29, .80), (.275, .80), (.185, .45)], u - .25, u + .25, m.steel)
        for a in range(6):
            i.b(u - .20, u + .20, -.19 + a * .06, -.172 + a * .06, .4405 - a * .0025, .4425 - a * .0025, m.iron)
    i.b(-.85, .85, -.03, .03, .355, .405, m.iron)
    for u in (-.62, .62):
        i.t([(u, -.26, .02), (u, 0, .36)], .022, m.steel, 6)
        i.t([(u, .26, .02), (u, 0, .36)], .022, m.steel, 6)
    for u in (-.85, -.28, .28, .85):
        i.t([(u, -.20, .44), (u, -.18, .60), (u, .20, .60)], .014, m.steel, 6)
    i.done()
    for lod in ('near', 'far'):
        i = new('ghe-ban-viet', lod)  # ghế liền bàn viết của lớp ngoại ngữ
        shell = flat('nhựa xanh ghế liền bàn', (.018, .20, .43))
        i.along_u([(-.20, .455), (.17, .435), (.18, .455), (-.20, .475)], -.21, .21, shell)
        i.along_u([(.19, .52), (.27, .84), (.255, .845), (.175, .53)], -.20, .20, shell)
        for a in (-1, 1):
            i.t([(a * .19, .17, .44), (a * .19, .25, .80)], .010, m.chrome, 5)
            i.t([(a * .19, -.17, .45), (a * .22, -.21, 0)], .012, m.chrome, 5)
            i.t([(a * .19, .15, .44), (a * .22, .23, 0)], .012, m.chrome, 5)
        i.t([(.22, .10, .45), (.26, .06, .68), (.24, -.22, .70)], .012, m.chrome, 5)
        i.slab([(-.14, -.42), (.30, -.42), (.33, -.05), (.20, .08), (.16, -.16), (-.14, -.18)], .70, .72, m.oak)
        i.done()
    i = new('ghe-xoay-xanh')  # ghế xoay tròn phòng thí nghiệm
    i.c(0, 0, .44, .50, .17, m.blue, 18)
    i.c(0, 0, .08, .44, .024, m.chrome, 8)
    for k in range(5):
        a = k * math.tau / 5
        i.t([(0, 0, .10), (.23 * math.cos(a), .23 * math.sin(a), .05)], .014, m.black, 5)
    i.done()
    i = new('phuy')  # phuy nhựa xanh và can hóa chất
    i.t([(0, 0, 0), (0, 0, .06), (0, 0, .42), (0, 0, .48), (0, 0, .86), (0, 0, .92)], [.26, .29, .29, .30, .29, .24], m.blue, 18)
    for u in (-.12, .12):
        i.c(u, 0, .92, .95, .035, m.black, 10)
    i.done()

    # ---------- Vỉa hè trước siêu thị ----------
    red = flat('bạt dù đỏ', (.56, .020, .016), .75, double=True)
    i = Item(group, 'ban-du-do', out=True)
    i.c(0, 0, 0, 2.45, .022, m.pale, 8)
    i.c(0, 0, 0, .07, .26, m.grey, 16)
    i.c(0, 0, .70, .73, .42, m.white, 24)
    rim = [(1.28 * math.cos(k * math.tau / 8), 1.28 * math.sin(k * math.tau / 8)) for k in range(8)]
    for k in range(8):
        (a, b), (c, d) = rim[k], rim[(k + 1) % 8]
        i.poly([(a, b, 2.06), (c, d, 2.06), (0, 0, 2.48)], red, True)
        i.poly([(a, b, 1.90), (c, d, 1.90), (c, d, 2.06), (a, b, 2.06)], red, True)
        i.t([(0, 0, 2.40), (a, b, 2.05)], .008, m.chrome, 4)
    for k in range(4):
        a = k * math.pi / 2 + .6
        u, v, c, s = .82 * math.cos(a), .82 * math.sin(a), math.cos(a), math.sin(a)
        i.slab([(u + p * c - q * s, v + p * s + q * c) for p, q in ((-.19, -.20), (.19, -.20), (.19, .20), (-.19, .20))], .42, .455, m.redwood)
        i.slab([(u + p * c - q * s, v + p * s + q * c) for p, q in ((.17, -.20), (.21, -.20), (.21, .20), (.17, .20))], .455, .84, m.redwood)
        for p, q in ((-.17, -.17), (.17, -.17), (.17, .17), (-.17, .17)):
            i.c(u + p * c - q * s, v + p * s + q * c, 0, .42, .014, m.iron, 5)
    i.done()
