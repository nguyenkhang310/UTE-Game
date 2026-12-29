"""Thiết bị và nội thất phòng thí nghiệm Khu B: Khoa Hóa học và Khoa học Sự sống, Khoa Xây dựng.

Phòng Hóa chép theo video IMG_4185, IMG_4187 quay dọc hai hành lang (bàn gỗ nâu chân sắt trắng, chậu inox, can nhựa,
giàn ống thủy tinh, tủ sấy, quạt trần, ghế đẩu xanh đỏ). Xưởng Khoa Xây dựng chưa có ảnh bên trong, thiết bị chọn theo
tên phòng thực hành của khoa. Trục vật mẫu như campus_furniture: mặt trước quay về −v.
"""
import math
import random

from campus_furniture import FOOT, Item, Paint
from campus_mesh import surface

FOOT.update({
    'ban-lab': (-1.5, 1.5, -.62, .62, .92), 'gian-chung': (-.72, .72, -.42, .42, 2.3), 'chau-inox': (-.42, .42, -.34, .34, .95), 'can-nhua': (-.42, .42, -.32, .32, .55),
    'may-phan-tich': (-.80, .80, -.38, .38, 1.35), 'cot-loc': (-.95, .95, -.45, .45, 2.2), 'noi-nau': (-.85, .85, -.42, .42, 1.25), 'tu-hoa-chat': (-.55, .55, -.26, .26, 2.0),
    'may-nen-mau': (-.55, .55, -.40, .40, 1.8), 'may-keo': (-.62, .62, -.45, .45, 2.3), 'san-rung': (-.35, .35, -.32, .32, 1.35), 'ban-dat': (-1.1, 1.1, -.42, .42, .95),
    'toan-dac': (-.42, .42, -.42, .42, 1.6), 'mia-dung': None, 'tuong-xay': (-1.5, 1.5, -.30, .30, 1.4), 'may-tron': (-.55, .55, -.75, .75, 1.5), 'bao-xi': (-.62, .62, -.42, .42, .85),
    'xe-rua': (-.36, .36, -.80, .65, .65), 'cot-thep': (-.50, .50, -.50, .50, 2.3), 'gian-giao': (-.85, .85, -.62, .62, 2.0), 'gia-ong': (-1.25, 1.25, -.30, .30, 2.2), 'mau-be-tong': (-.90, .90, -.26, .26, 1.2),
})


def glassware(i, m, rng, u0, u1, v0, v1, h, count):
    """Bình cầu, bình tam giác, ống đong, chai thuốc thử trên mặt bàn."""
    for _ in range(count):
        u, v, kind = rng.uniform(u0, u1), rng.uniform(v0, v1), rng.random()
        if kind < .35:
            i.t([(u, v, h), (u, v, h + .10), (u, v, h + .15)], [.05, .018, .016], m.clear, 9)
        elif kind < .6:
            i.c(u, v, h, h + rng.uniform(.14, .28), .017, m.clear, 8)
        elif kind < .85:
            i.c(u, v, h, h + .13, .032, rng.choice([m.amberglass, m.white, m.clear]), 9)
            i.c(u, v, h + .13, h + .17, .015, rng.choice([m.blue, m.red, m.black]), 8)
        else:
            i.b(u - .09, u + .09, v - .06, v + .06, h, h + .07, rng.choice([m.pale, m.sky if hasattr(m, 'sky') else m.pale, m.white]))


def build(group):
    m = Paint()
    flat = lambda name, color, rough=.5, metal=0.0, double=False: surface('Nội thất · ' + name, color, rough, metal=metal, double=double)
    m.concrete = flat('bê tông mẫu', (.36, .35, .33), .75)
    m.brickred = flat('gạch nung xây thử', (.44, .135, .062), .75)
    m.soil = flat('đất mẫu', (.20, .105, .045), .75)
    m.sand = flat('cát vàng', (.52, .37, .19), .75)
    m.pvc = flat('ống nhựa xanh', (.02, .22, .10))
    m.acrylic = surface('Nhựa trong giàn lọc', (.55, .68, .70), .12, opacity=.32, double=True)
    m.water = surface('Nước trong giàn lọc', (.22, .42, .36), .12, opacity=.62, double=True)
    new = lambda kind, lod='': Item(group, kind, lod)

    # ---------- Khoa Hóa ----------
    for lod in ('near', 'far'):
        i = new('ban-lab', lod)
        rng = random.Random(3)
        i.b(-1.5, 1.5, -.62, .62, .86, .91, m.slatetop if hasattr(m, 'slatetop') else m.iron)
        i.b(-1.40, 1.40, -.50, .50, .14, .86, m.redwood)
        if lod == 'far':
            i.b(-1.1, 1.1, -.12, .12, 1.30, 1.34, m.pale)
            i.done()
            continue
        for a in (-1.44, 1.38):  # khung sắt trắng ôm hai đầu
            for b in (-.58, .52):
                i.b(a, a + .06, b, b + .06, 0, .86, m.white)
            i.b(a, a + .06, -.58, .58, .06, .11, m.white)
        for s in (-1, 1):
            v = s * .505
            for k in range(6):  # cánh tủ gỗ nâu và ngăn kéo
                u = -1.36 + k * .455
                i.b(u + .015, u + .44, v - .008, v + .008, .18, .62, m.dark)
                i.b(u + .015, u + .44, v - .008, v + .008, .66, .82, m.dark)
                i.b(u + .19, u + .27, v + s * .008 - .006, v + s * .008 + .006, .73, .75, m.chrome)
                i.b(u + .39, u + .41, v + s * .008 - .006, v + s * .008 + .006, .38, .46, m.chrome)
        for a in (-1.05, 0, 1.05):  # giá thuốc thử giữa bàn
            i.b(a - .015, a + .015, -.10, .10, .91, 1.62, m.white)
        for h in (1.22, 1.55):
            i.b(-1.10, 1.10, -.12, .12, h, h + .02, m.pale)
            for k in range(15):
                u = -1.02 + k * .145 + rng.uniform(-.02, .02)
                t = rng.uniform(.10, .19)
                i.c(u, rng.uniform(-.05, .05), h + .02, h + .02 + t, rng.uniform(.026, .042), rng.choice([m.amberglass, m.clear, m.white, m.amberglass]), 8)
                i.c(u, 0, h + .02 + t, h + .05 + t, .016, rng.choice([m.blue, m.black, m.red]), 6)
        glassware(i, m, rng, -1.3, .8, -.55, -.20, .91, 11)
        glassware(i, m, rng, -1.3, .8, .20, .55, .91, 11)
        i.b(1.0, 1.42, -.24, .24, .885, .915, m.steel)
        i.b(1.04, 1.38, -.20, .20, .912, .918, m.black)
        i.t([(1.21, .26, .91), (1.21, .26, 1.22), (1.21, .12, 1.26), (1.21, .06, 1.16)], .014, m.chrome, 7)
        for u, v in ((-.5, -.38), (.35, .40)):  # giá chuẩn độ
            i.b(u - .10, u + .10, v - .07, v + .07, .91, .925, m.iron)
            i.c(u, v, .925, 1.50, .007, m.chrome, 5)
            i.c(u + .07, v, 1.02, 1.48, .010, m.clear, 7)
            i.b(u, u + .08, v - .006, v + .006, 1.30, 1.315, m.chrome)
        i.done()

    i = new('gian-chung')  # giàn chưng cất: cột inox, sinh hàn thủy tinh, tủ điều khiển
    for a in (-.68, .68):
        for b in (-.36, .36):
            i.b(a - .02, a + .02, b - .02, b + .02, .06, 2.24, m.steel)
            i.c(a, b, 0, .06, .035, m.black, 8)
    for h in (.32, 1.35, 2.22):
        for b in (-.36, .36):
            i.b(-.68, .68, b - .015, b + .015, h, h + .03, m.steel)
        for a in (-.68, .68):
            i.b(a - .015, a + .015, -.36, .36, h, h + .03, m.steel)
    i.b(-.68, .68, -.36, .36, .33, .35, m.pale)
    i.t([(-.32, 0, .36), (-.32, 0, .44), (-.32, 0, .82), (-.32, 0, .92)], [.10, .20, .20, .07], m.steel, 18)
    i.c(-.32, 0, .92, 2.05, .055, m.chrome, 14)
    for k in range(7):
        i.c(-.32, 0, .98 + k * .155, 1.01 + k * .155, .078, m.steel, 14)
    i.t([(-.32, 0, 2.05), (-.32, 0, 2.14), (.02, 0, 2.14), (.10, 0, 2.02)], .022, m.chrome, 8)
    i.c(.10, 0, 1.30, 2.02, .045, m.clear, 12)
    for k in range(10):
        a = k * 1.9
        i.t([(.10 + .028 * math.cos(a), .028 * math.sin(a), 1.34 + k * .064), (.10 + .028 * math.cos(a + 1.9), .028 * math.sin(a + 1.9), 1.40 + k * .064)], .007, m.chrome, 5)
    i.t([(.10, 0, 1.30), (.10, 0, .78)], .010, m.clear, 6)
    i.t([(.10, 0, .36), (.10, 0, .52), (.10, 0, .70), (.10, 0, .78)], [.11, .12, .05, .03], m.clear, 14)
    i.b(.34, .64, -.34, -.10, 1.02, 1.62, m.pale)
    i.b(.38, .60, -.348, -.342, 1.38, 1.56, m.screen)
    for k in range(4):
        i.cv(-.355, -.34, .40 + k * .06, 1.28, .016, (m.red, m.green, m.yellow, m.black)[k], 8)
        i.cv(-.355, -.34, .40 + k * .06, 1.16, .013, m.chrome, 8)
    i.b(.22, .48, .02, .24, .35, .56, m.azure)
    i.cu(.05, .22, .13, .46, .055, m.iron, 10)
    i.t([(-.14, .05, .50), (.05, .13, .46)], .014, m.chrome, 6)
    i.done()

    i = new('chau-inox')
    for a in (-.38, .38):
        for b in (-.30, .30):
            i.c(a, b, 0, .84, .018, m.steel, 7)
    i.b(-.42, .42, -.34, -.30, .58, .88, m.steel)
    i.b(-.42, .42, .30, .34, .58, 1.10, m.steel)
    for a in (-.42, .39):
        i.b(a, a + .03, -.34, .34, .58, .88, m.steel)
    i.b(-.40, .40, -.31, .31, .58, .60, m.steel)
    i.t([(0, .30, 1.0), (0, .22, 1.08), (0, .02, 1.08), (0, -.02, 1.0)], .015, m.chrome, 7)
    i.t([(-.20, -.06, 0), (-.20, -.06, .24)], [.10, .13], m.red, 14)
    i.t([(.14, .0, 0), (.14, .0, .26)], [.13, .16], m.lemon, 14)
    i.done()

    i = new('can-nhua')  # can hóa chất trên tấm kê nhựa đen (video 4185, đoạn 036–043)
    i.b(-.42, .42, -.32, .32, .02, .12, m.black)
    for k in range(5):
        i.b(-.42, .42, -.32 + k * .145, -.26 + k * .145, .12, .14, m.black)
    for k, (u, v) in enumerate(((-.26, -.12), (0, -.13), (.27, -.10), (-.12, .15), (.18, .16))):
        tone = m.white if k != 3 else m.pale
        i.loft([(u - .11, v - .085, .14), (u + .11, v - .085, .14), (u + .11, v + .085, .14), (u - .11, v + .085, .14)], [(u - .11, v - .085, .42), (u + .11, v - .085, .42), (u + .11, v + .085, .42), (u - .11, v + .085, .42)], tone)
        i.loft([(u - .11, v - .085, .42), (u + .11, v - .085, .42), (u + .11, v + .085, .42), (u - .11, v + .085, .42)], [(u - .05, v - .04, .49), (u + .05, v - .04, .49), (u + .05, v + .04, .49), (u - .05, v + .04, .49)], tone)
        i.c(u - .02, v, .49, .53, .026, (m.red, m.red, m.blue, m.red, m.orange)[k], 9)
        i.t([(u + .03, v, .46), (u + .05, v, .53), (u + .09, v, .53), (u + .10, v, .43)], .011, tone, 5)
    i.done()

    i = new('may-phan-tich')  # máy sắc ký kèm máy tính
    i.b(-.80, .80, -.38, .38, .72, .76, m.white)
    i.legs(.76, .34, .72, .02, m.pale, .10)
    for k, h in enumerate((.76, .90, 1.04, 1.18)):
        i.b(-.66, -.18, -.24, .26, h, h + .13, m.white if k % 2 else m.pale)
        i.b(-.62, -.30, -.246, -.24, h + .03, h + .10, m.navy if k == 1 else m.grey)
    for k in range(4):
        i.c(-.58 + k * .10, .02, 1.31, 1.49, .035, m.clear if k % 2 else m.amberglass, 9)
        i.c(-.58 + k * .10, .02, 1.49, 1.53, .02, m.blue, 7)
    i.b(-.02, .46, .04, .07, .90, 1.20, m.black)
    i.b(.01, .43, .032, .04, .93, 1.17, m.sky if hasattr(m, 'sky') else m.azure)
    i.b(.16, .28, .05, .12, .76, .92, m.black)
    i.b(.02, .42, -.26, -.12, .76, .785, m.black)
    i.b(.55, .74, -.12, .30, .76, 1.14, m.black)
    i.done()

    i = new('cot-loc')  # mô hình xử lý nước thải: bể mica, cột lọc, thùng xanh, bơm
    for a in (-.92, .92):
        for b in (-.40, .40):
            i.b(a - .022, a + .022, b - .022, b + .022, 0, 2.15, m.pale)
    for h in (.42, 1.30, 2.13):
        i.b(-.92, .92, -.42, -.38, h, h + .035, m.pale)
        i.b(-.92, .92, .38, .42, h, h + .035, m.pale)
        for a in (-.92, .92):
            i.b(a - .02, a + .02, -.40, .40, h, h + .035, m.pale)
    i.b(-.90, .10, -.38, .38, .455, .475, m.pale)
    for k in range(3):
        u = -.70 + k * .30
        i.c(u, 0, 1.33, 2.02, .085, m.acrylic, 14)
        i.c(u, 0, 1.34, 1.52 + k * .12, .078, (m.sand, m.black, m.soil)[k], 12)
        for h in (1.33, 2.02):
            i.c(u, 0, h, h + .035, .115, m.white, 14)
        i.t([(u, 0, 2.05), (u, 0, 2.11), (u + .30, 0, 2.11), (u + .30, 0, 2.05)] if k < 2 else [(u, 0, 2.05), (u, 0, 2.11), (.55, 0, 2.11), (.55, 0, .95)], .014, m.white, 6)
        i.t([(u, 0, 1.33), (u, 0, 1.18), (u, -.30, 1.18)], .012, m.white, 6)
        i.c(u, -.30, 1.15, 1.21, .022, m.red, 7)
    i.b(-.85, .05, -.30, .30, .48, .49, m.white)
    for q in ((-.85, .05, -.30, -.29), (-.85, .05, .29, .30), (-.85, -.84, -.30, .30), (.04, .05, -.30, .30), (-.42, -.41, -.30, .30)):
        i.b(*q, .49, 1.02, m.acrylic)
    i.b(-.83, .03, -.28, .28, .49, .88, m.water)
    i.t([(.52, 0, 0), (.52, 0, .06), (.52, 0, .84), (.52, 0, .92)], [.24, .27, .27, .20], m.blue, 18)
    i.b(-.55, -.20, -.16, .12, 0, .22, m.azure)
    i.cu(-.20, .02, -.02, .12, .06, m.iron, 10)
    i.b(.62, .86, -.42, -.30, 1.38, 1.86, m.white)
    for k in range(3):
        i.cv(-.435, -.42, .68 + k * .06, 1.72, .016, (m.red, m.green, m.yellow)[k], 8)
    i.done()

    i = new('noi-nau')  # bàn inox thực phẩm: nồi cách thủy, máy trộn, cân, khay
    i.b(-.85, .85, -.42, .42, .84, .88, m.steel)
    i.legs(.80, .36, .84, .02, m.steel, .18)
    i.b(-.80, .80, -.36, .36, .20, .22, m.steel)
    i.b(-.78, -.30, -.26, .26, .88, 1.10, m.steel)
    for u in (-.66, -.42):
        i.c(u, 0, 1.10, 1.13, .095, m.pale, 14)
        i.c(u, 0, 1.13, 1.16, .014, m.black, 7)
    i.b(-.72, -.36, -.268, -.26, .92, 1.02, m.navy)
    i.b(-.06, .22, -.20, .22, .88, .95, m.pale)
    i.b(.02, .14, .06, .20, .95, 1.36, m.pale)
    i.b(.0, .16, -.24, .20, 1.24, 1.42, m.pale)
    i.t([(.08, -.10, .95), (.08, -.10, 1.0), (.08, -.10, 1.13)], [.07, .11, .12], m.steel, 14)
    i.b(.40, .70, -.18, .10, .88, .93, m.white)
    i.b(.43, .67, -.14, .08, .93, .945, m.steel)
    i.b(.45, .65, -.186, -.18, .89, .92, m.screen)
    for k in range(3):
        i.b(-.70 + k * .48, -.34 + k * .48, -.28, .26, .24 + (k % 2) * .05, .30 + (k % 2) * .05, m.steel)
    i.done()

    i = new('tu-hoa-chat')  # tủ thuốc thử khung nhôm kính, chai nâu xếp hàng
    rng = random.Random(8)
    i.b(-.55, .55, .20, .26, 0, 2.0, m.pale)
    for a in (-.55, .52):
        i.b(a, a + .03, -.26, .26, 0, 2.0, m.pale)
    for h in (0, .42, .80, 1.18, 1.56, 1.97):
        i.b(-.54, .54, -.24, .22, h, h + .025, m.white)
        if h < 1.9:
            u = -.48
            while u < .48:
                r = rng.uniform(.028, .048)
                t = rng.uniform(.14, .25)
                for v in (-.12, .06):
                    i.c(u + r, v, h + .025, h + .025 + t, r, rng.choice([m.amberglass, m.amberglass, m.white, m.clear]), 8)
                    i.c(u + r, v, h + .025 + t, h + .06 + t, r * .55, rng.choice([m.black, m.blue, m.red]), 6)
                u += r * 2 + .022
    i.b(-.012, .012, -.262, -.25, 0, 2.0, m.pale)
    i.b(-.53, .53, -.258, -.254, .03, 1.97, m.acrylic)
    i.done()

    # ---------- Khoa Xây dựng ----------
    i = new('may-nen-mau')  # máy nén bê tông
    i.b(-.52, .10, -.32, .36, 0, .52, m.green)
    for a in (-.42, 0):
        for b in (-.20, .24):
            i.c(a, b, .52, 1.42, .042, m.chrome, 10)
    i.b(-.50, .08, -.30, .34, 1.42, 1.66, m.green)
    i.c(-.21, .02, 1.18, 1.42, .11, m.steel, 14)
    i.c(-.21, .02, .52, .66, .15, m.steel, 16)
    i.b(-.285, -.135, -.055, .095, .66, .81, m.concrete)
    i.c(-.21, .02, .81, 1.18, .105, m.alloy, 14)
    i.b(.18, .54, -.28, .30, 0, 1.12, m.cream)
    i.c(.36, -.30, 1.30, 1.32, .001, m.white, 6)
    i.b(.20, .52, -.18, .10, 1.12, 1.62, m.cream)
    i.cv(-.20, -.18, .36, 1.38, .14, m.white, 22)
    i.cv(-.206, -.20, .36, 1.38, .012, m.black, 8)
    i.b(.355, .365, -.206, -.202, 1.38, 1.49, m.red)
    for k in range(3):
        i.cv(-.30, -.28, .26 + k * .10, .92, .025, (m.red, m.green, m.black)[k], 9)
    i.done()

    i = new('may-keo')  # máy kéo nén vạn năng
    i.b(-.55, .22, -.36, .40, 0, .62, m.azure)
    for a in (-.42, .10):
        i.c(a, .02, .62, 2.12, .05, m.chrome, 12)
        i.b(a - .07, a + .07, -.06, .10, 1.10, 1.22, m.iron)
    i.b(-.54, .22, -.18, .22, 2.10, 2.28, m.azure)
    i.b(-.54, .22, -.15, .19, 1.32, 1.52, m.azure)
    for h0, h1 in ((1.18, 1.32), (.62, .78)):
        i.c(-.16, .02, h0, h1, .07, m.steel, 12)
    i.c(-.16, .02, .78, 1.18, .012, m.rust, 8)
    i.b(.32, .62, -.32, .32, 0, .95, m.pale)
    i.b(.34, .60, -.10, -.06, 1.02, 1.32, m.black)
    i.b(.36, .58, -.108, -.10, 1.05, 1.29, m.sky if hasattr(m, 'sky') else m.azure)
    i.b(.44, .50, -.08, .04, .95, 1.05, m.black)
    i.done()

    i = new('san-rung')  # sàng rung và chồng rây
    i.b(-.30, .30, -.28, .28, 0, .30, m.grey)
    for a in (-.22, .22):
        i.c(a, 0, .30, 1.22, .018, m.chrome, 8)
    for k in range(7):
        i.c(0, 0, .36 + k * .105, .455 + k * .105, .155, m.steel if k % 2 else m.chrome, 20)
    i.c(0, 0, 1.10, 1.14, .175, m.alloy, 18)
    i.b(-.27, .27, -.03, .03, 1.18, 1.22, m.iron)
    i.b(-.14, .14, -.29, -.28, .10, .22, m.black)
    i.done()

    i = new('ban-dat')  # bàn thí nghiệm đất: khay mẫu, cối đầm, dụng cụ Casagrande, cân
    rng = random.Random(6)
    i.b(-1.1, 1.1, -.42, .42, .78, .82, m.concrete)
    i.legs(1.03, .36, .78, .025, m.pale, .14)
    i.b(-1.0, 1.0, -.34, .34, .17, .19, m.pale)
    for k in range(4):
        u = -.86 + k * .33
        i.b(u - .14, u + .14, -.30, -.04, .82, .87, m.steel)
        i.b(u - .125, u + .125, -.285, -.055, .87, .88, m.soil if k % 2 else m.sand)
        i.b(u - .13, u + .13, -.25, .02, .20, .34, (m.soil, m.sand, m.card, m.soil)[k])
    i.c(-.72, .20, .82, 1.0, .075, m.iron, 14)
    i.c(-.45, .20, .82, 1.0, .075, m.iron, 14)
    i.c(-.45, .20, 1.0, 1.28, .018, m.chrome, 8)
    i.c(-.45, .20, 1.08, 1.18, .038, m.iron, 10)
    i.b(.10, .42, .02, .28, .82, .86, m.black)
    i.t([(.26, .15, .90), (.26, .15, .95)], [.03, .075], m.yellow, 12)
    i.b(.60, .96, -.16, .18, .82, .90, m.white)
    i.b(.64, .92, -.10, .16, .90, .915, m.steel)
    i.b(.66, .90, -.166, -.16, .835, .885, m.screen)
    for k in range(6):
        i.c(-.15 + k * .12, .33, .82, .87 + rng.random() * .05, .035, m.chrome, 9)
    i.done()

    i = new('toan-dac')  # máy toàn đạc trên chân ba
    for k in range(3):
        a = k * math.tau / 3 + .4
        i.t([(.05 * math.cos(a), .05 * math.sin(a), 1.20), (.23 * math.cos(a), .23 * math.sin(a), .62)], .024, m.yellow, 6)
        i.t([(.23 * math.cos(a), .23 * math.sin(a), .66), (.42 * math.cos(a), .42 * math.sin(a), 0)], .015, m.orange, 6)
    i.c(0, 0, 1.20, 1.23, .085, m.alloy, 12)
    i.c(0, 0, 1.23, 1.30, .06, m.black, 12)
    i.b(-.095, .095, -.06, .06, 1.30, 1.34, m.yellow)
    for a in (-.095, .065):
        i.b(a, a + .03, -.05, .05, 1.34, 1.54, m.yellow)
    i.cv(-.10, .09, 0, 1.45, .042, m.pale, 12)
    i.cv(-.105, -.10, 0, 1.45, .034, m.screen, 12)
    i.b(-.07, .07, -.068, -.06, 1.305, 1.345, m.screen)
    i.b(-.09, .09, -.012, .012, 1.54, 1.57, m.black)
    i.done()
    i = new('mia-dung')  # mia nhôm vạch đỏ trắng
    for k in range(10):
        i.b(-.035, .035, -.012, .012, k * .2, k * .2 + .2, m.red if k % 2 else m.white)
    i.done()

    i = new('tuong-xay')  # bức tường gạch xây dở, dây lèo, bay và hộc vữa
    for r in range(15):
        h = .01 + r * .078
        shift = .11 if r % 2 else 0
        end = 1.42 - max(0, r - 9) * .22  # đầu tường giật bậc
        u = -1.42 - shift + .11
        while u + .21 < end:
            i.b(max(u, -1.42), u + .205, -.105, .105, h, h + .066, m.brickred)
            u += .22
        i.b(-1.42, min(end, 1.42) - .03, -.095, .095, h - .010, h + .072, m.concrete)
    for a in (-1.46, 1.46):
        i.b(a - .015, a + .015, -.015, .015, 0, 1.32, m.orange)
    i.t([(-1.46, -.11, 1.02), (1.46, -.11, 1.02)], .003, m.white, 3)
    i.b(.85, 1.35, -.62, -.24, 0, .16, m.black)
    i.b(.88, 1.32, -.59, -.27, .10, .165, m.concrete)
    i.done()

    i = new('may-tron')  # máy trộn bê tông
    for a in (-.42, .42):
        i.t([(a, -.55, .04), (a, .55, .04)], .025, m.yellow, 6)
        i.t([(a, -.40, .04), (a * .9, 0, .92)], .025, m.yellow, 6)
        i.t([(a, .40, .04), (a * .9, 0, .92)], .025, m.yellow, 6)
    for a in (-.46, .46):
        i.cu(a - .04, a + .04, .55, .17, .17, m.rubber, 14)
    i.t([(0, .36, .62), (0, .24, .74), (0, -.06, 1.02), (0, -.34, 1.28), (0, -.46, 1.40)], [.16, .36, .40, .26, .24], m.tangerine, 18)
    i.t([(0, -.458, 1.398), (0, -.47, 1.41)], .215, m.black, 18)
    i.t([(0, .05, .60), (0, .02, .66)], .02, m.iron, 6)
    i.b(.22, .44, .14, .46, .40, .72, m.azure)
    i.cu(-.60, -.56, 0, .95, .24, m.iron, 16)
    i.done()

    i = new('bao-xi')  # bao xi măng xếp chồng trên pa-lét
    rng = random.Random(9)
    for k in range(5):
        i.b(-.62 + k * .28, -.50 + k * .28, -.42, .42, .06, .10, m.orange)
    for b in (-.38, 0, .34):
        i.b(-.62, .62, b, b + .07, 0, .06, m.orange)
    for r in range(6):
        for k in range(2):
            u, o = -.30 + k * .60, rng.uniform(-.02, .02)
            h = .10 + r * .115
            mat = m.pale if (r + k) % 3 else m.card
            i.loft([(u - .28 + o, -.37, h), (u + .28 + o, -.37, h), (u + .28 + o, .37, h), (u - .28 + o, .37, h)], [(u - .24 + o, -.33, h + .112), (u + .24 + o, -.33, h + .112), (u + .24 + o, .33, h + .112), (u - .24 + o, .33, h + .112)], mat)
            i.b(u - .16 + o, u + .16 + o, -.374, -.36, h + .03, h + .08, m.azure)
    i.done()

    i = new('xe-rua')  # xe rùa chở cát
    i.loft([(-.20, -.30, .28), (.20, -.30, .28), (.20, .22, .28), (-.20, .22, .28)], [(-.34, -.48, .56), (.34, -.48, .56), (.34, .36, .56), (-.34, .36, .56)], m.green)
    i.loft([(-.30, -.42, .54), (.30, -.42, .54), (.30, .32, .54), (-.30, .32, .54)], [(-.10, -.10, .68), (.10, -.10, .68), (.10, .06, .68), (-.10, .06, .68)], m.sand)
    i.cu(-.05, .05, -.62, .18, .18, m.rubber, 16)
    for a in (-1, 1):
        i.t([(a * .07, -.62, .18), (a * .18, -.2, .27), (a * .27, .40, .50), (a * .27, .82, .56)], .018, m.iron, 6)
        i.t([(a * .20, .16, .28), (a * .22, .24, 0)], .016, m.iron, 6)
    i.done()

    i = new('cot-thep')  # lồng thép cột cắm trong đế bê tông, một mặt cốp pha
    i.b(-.45, .45, -.45, .45, 0, .22, m.concrete)
    for a in (-.16, 0, .16):
        for b in (-.16, 0, .16):
            if a or b:
                i.c(a, b, .22, 2.25, .010, m.rust, 6)
    for k in range(13):
        h = .32 + k * .145
        for b in (-.17, .17):
            i.b(-.175, .175, b - .005, b + .005, h, h + .010, m.rust)
            i.b(b - .005, b + .005, -.175, .175, h, h + .010, m.rust)
    i.b(-.24, .24, .20, .225, .22, 1.25, m.orange)
    for h in (.45, .95):
        i.b(-.32, .32, .225, .28, h, h + .06, m.redwood)
    i.done()

    i = new('gian-giao')
    for a in (-.80, .80):
        for b in (-.56, .56):
            i.c(a, b, 0, 1.95, .022, m.azure, 7)
        for h in (.35, 1.0, 1.65, 1.92):
            i.t([(a, -.56, h), (a, .56, h)], .018, m.azure, 6)
    for b in (-.56, .56):
        i.t([(-.80, b, .30), (.80, b, 1.60)], .012, m.chrome, 5)
        i.t([(-.80, b, 1.60), (.80, b, .30)], .012, m.chrome, 5)
    i.b(-.80, .80, -.50, -.04, 1.66, 1.70, m.steel)
    i.b(-.80, .80, .04, .50, 1.66, 1.70, m.steel)
    i.done()

    i = new('gia-ong')  # bảng thực hành cấp thoát nước và điện (MEP)
    i.b(-1.2, 1.2, .02, .05, .40, 2.18, m.orange)
    for a in (-1.16, 1.16):
        i.b(a - .03, a + .03, -.26, .26, 0, .05, m.pale)
        i.b(a - .025, a + .025, .0, .05, 0, 2.2, m.pale)
    i.t([(-1.05, -.02, .55), (-1.05, -.02, 1.90), (-.10, -.02, 1.90), (-.10, -.02, 1.30), (.25, -.02, 1.30)], .021, m.pvc, 8)
    i.t([(-.75, -.02, 1.90), (-.75, -.02, .90), (-.45, -.02, .90)], .016, m.pvc, 8)
    i.t([(-1.05, -.05, .55), (.10, -.05, .55), (.10, -.05, .75)], .042, m.pale, 10)
    for u, h in ((-1.05, 1.3), (-.10, 1.6), (-.75, 1.3)):
        i.c(u, -.02, h - .05, h + .05, .034, m.chrome, 9)
        i.t([(u, -.05, h), (u, -.10, h)], .010, m.red, 6)
        i.b(u - .05, u + .05, -.115, -.10, h - .012, h + .012, m.red)
    i.b(-.55, -.35, -.17, .02, .82, .90, m.white)
    i.c(-.45, -.08, .90, 1.0, .015, m.chrome, 7)
    i.b(.38, .78, -.10, .02, 1.35, 1.95, m.white)
    for k in range(6):
        i.b(.42 + k * .055, .465 + k * .055, -.112, -.10, 1.62, 1.75, m.black if k % 3 else m.azure)
    for k in range(3):
        i.t([(.45 + k * .1, -.0, 1.35), (.45 + k * .1, -.0, 1.05), (.95, -.0, 1.05 - k * .05), (.95, -.0, .75)], .008, (m.orange, m.black, m.azure)[k], 5)
    for k in range(3):
        i.b(.88 + k * .0, 1.04, -.03, .02, .60 + k * .22, .70 + k * .22, m.white)
    i.t([(1.0, -.04, 1.55), (1.0, -.10, 1.55)], .06, m.lemon, 12)
    i.done()

    i = new('mau-be-tong')  # kệ mẫu lập phương, mẫu trụ và khuôn thép
    rng = random.Random(2)
    for a in (-.88, .88):
        for b in (-.22, .22):
            i.b(a - .02, a + .02, b - .02, b + .02, 0, 1.18, m.azure)
    for h in (.12, .62, 1.14):
        i.b(-.90, .90, -.26, .26, h, h + .03, m.steel)
        for k in range(8):
            u = -.76 + k * .217
            t = h + .03
            if k % 3 == 2:
                i.c(u, 0, t, t + .28, .072, m.concrete, 12)
            elif h > 1 and k % 2:
                i.b(u - .10, u + .10, -.10, .10, t, t + .17, m.iron)
                i.b(u - .075, u + .075, -.075, .075, t + .14, t + .172, m.concrete)
            else:
                i.b(u - .075, u + .075, -.10 + rng.uniform(0, .05), .05 + rng.uniform(0, .05), t, t + .15, m.concrete)
    i.done()


# ---------- Trong phòng ----------

def base(room, lit, *, floor=None, beams=True, fans=2):
    """Nền gạch trắng, tường vôi, trần bê tông có dầm và đèn tuýp như các phòng Khu B trong video."""
    m, W, D = room.m, room.W, room.D
    room.ground(floor or m.whitetile)
    room.top(m.plain)
    n = max(2, round(D / 3.6))
    if beams:
        for k in range(1, n):
            v = D * k / n
            room.b(0, W, v - .13, v + .13, room.H - .30, room.H, m.plain)
    room.tubes([(u, D * (k + .5) / n) for u in (W * .27, W * .73) for k in range(n)], lit, 'u')
    for k in range(fans):
        room.fan(W * (.5 if fans == 1 else .3 + .4 * (k % 2)), D * (k + 1) / (fans + 1))
    if lit:
        room.lamp(W * .3, D * .3, 15, 9)
        room.lamp(W * .7, D * .72, 14, 9)


def board(room, s, width=2.4):
    m = room.m
    room.on('F', s - width / 2, s + width / 2, .92, 2.08, 0, .04, m.dark)
    room.on('F', s - width / 2 + .04, s + width / 2 - .04, .96, 2.04, .04, .05, m.board)
    for k in range(9):
        a = s - width * .42 + room.rng.uniform(0, width * .4)
        h = 1.10 + k * .09
        room.on('F', a, a + room.rng.uniform(.15, .8), h, h + .012, .05, .052, m.paper)


def notices(room, *spots):
    import campus_signs as signs
    for face, s, key in spots:
        signs.room(room, face, s, 1.72, key, height=.95, frame=room.m.white)


def stools(room, u, v, count=2, side=1):
    for k in range(count):
        room.put('ghe-nhua', u + (k - (count - 1) / 2) * .85 + room.rng.uniform(-.1, .1), v + side * room.rng.uniform(.86, .98), room.rng.uniform(0, 3))


def unit_operations(room, face, s, lit):
    """B109 · Phòng thí nghiệm Quá trình và Thiết bị: giàn chưng cất, bàn gỗ nâu, chậu inox cạnh cửa."""
    base(room, lit, fans=3)
    W, D = room.W, room.D
    board(room, W * .5)
    notices(room, ('F', W * .5 - 2.1, 'to-0'), ('F', W * .5 + 2.1, 'to-1'))
    for u in (W * .26, W * .74):
        for v in (3.9, 7.0):
            room.put('ban-lab', u, v)
            stools(room, u, v)
            stools(room, u, v, 1, -1)
    for k, u in enumerate((1.4, 3.4, W - 3.4, W - 1.4)):
        room.put('gian-chung', u, D - .75)
    room.put('chau-inox', .55, 2.75, math.pi / 2)
    room.put('tu-say', W - .5, 2.9, -math.pi / 2)
    room.put('can-nhua', W - .6, 9.6, -math.pi / 2)
    room.put('tu-hoa-chat', W / 2, D - .4)
    room.put('binh-chua-chay', .25, 5.2, math.pi / 2)
    room.view('lab-hoa', W * .5, D - 2.5, .30, -.08)


def warehouse(room, face, s, lit):
    """B108 · Kho hóa chất: kệ thép, tủ chai nâu, phuy và can."""
    base(room, lit, fans=1)
    W, D = room.W, room.D
    notices(room, ('F', W * .5, 'to-0'))
    for k in range(4):
        room.put('ke-thep' if k % 2 else 'tu-hoa-chat', 1.4 + k * (W - 2.8) / 3, D - .35)
    for u in (W * .32, W * .60):
        room.put('ke-thep', u, D * .52)
        room.put('ke-thep', u, D * .52 + .5, math.pi)
    for u, v in ((W - .6, 2.9), (W - .6, 3.6), (W - 1.25, 2.95)):
        room.put('phuy', u, v, u)
    room.put('can-nhua', W - .6, D - 1.6, -math.pi / 2)
    room.put('binh-chua-chay', .3, 2.6, math.pi / 2)


def food(room, face, s, lit):
    """B107 · Xưởng thực tập Công nghệ Thực phẩm 3: bàn inox, nồi hấp, tủ đông, bảng xanh."""
    base(room, lit, fans=4)
    W, D = room.W, room.D
    board(room, W * .42, 2.8)
    notices(room, ('F', W * .42 + 2.2, 'to-0'))
    room.put('ban-gv', W * .72, 1.0, math.pi)
    for u in (W * .30, W * .70):
        for k in range(3):
            v = 3.7 + k * 2.35
            room.put('noi-nau', u, v)
            stools(room, u, v, 2, 1 if k % 2 else -1)
    for u, kind in ((1.0, 'tu-lanh'), (1.8, 'tu-lanh'), (2.8, 'tu-say'), (3.7, 'tu-say'), (5.0, 'tu-hut'), (6.6, 'tu-hoa-chat'), (7.9, 'tu-hoa-chat')):
        room.put(kind, min(u, W - .7), D - .45)
    room.put('chau-inox', .55, D * .55, math.pi / 2)


def environment(room, face, s, lit):
    """B106A · Phòng thí nghiệm Phân tích môi trường (video 4187, đoạn 048): bảng đen, bàn giáo viên trắng, bàn gỗ dọc tường."""
    base(room, lit)
    W, D = room.W, room.D
    board(room, W * .52, 2.6)
    room.put('ban-gv', W * .64, 1.35, math.pi)
    room.put('ghe-luoi', W * .64, .72, math.pi)
    for u in (W * .30, W * .70):
        for v in (4.0, 7.0):
            room.put('ban-lab', u, v)
            stools(room, u, v)
    room.put('may-phan-tich', W * .28, D - .5)
    room.put('may-phan-tich', W * .62, D - .5)
    room.put('tu-kinh', W - .9, D - .4)
    room.put('tu-lanh', .5, D - .55, math.pi / 2)
    notices(room, ('F', W * .52 - 2.2, 'to-0'))


def waste(room, face, s, lit):
    """B106 · Phòng thí nghiệm Xử lý chất thải: giàn cột lọc, bàn gỗ, kệ sắt xám cạnh cửa."""
    base(room, lit, fans=3)
    W, D = room.W, room.D
    notices(room, ('F', W * .30, 'to-0'), ('F', W * .42, 'to-1'))
    room.put('ke-thep', W * .72, .36, math.pi)
    for k, u in enumerate((1.4, 3.7, 6.0)):
        room.put('cot-loc', min(u, W - 1.2), D - .65)
    room.put('cot-loc', W - .7, D * .52, -math.pi / 2)
    for v in (3.9, 6.9):
        room.put('ban-lab', W * .36, v)
        stools(room, W * .36, v, 3)
        stools(room, W * .36, v, 2, -1)
    room.put('chau-inox', .55, D * .74, math.pi / 2)
    room.put('can-nhua', W - .6, 3.1, -math.pi / 2)
    room.put('phuy', W - .5, D - 2.4)


def analysis(room, face, s, lit):
    """B106B · Phòng phân tích kỹ thuật cao 1: máy sắc ký, tủ hút, bình khí."""
    base(room, lit, fans=1)
    W, D = room.W, room.D
    notices(room, ('F', W * .35, 'to-0'), ('F', W * .62, 'to-5'))
    for k in range(4):
        room.put('may-phan-tich', 1.3 + k * (W - 2.6) / 3, D - .55)
        room.put('ghe-luoi', 1.3 + k * (W - 2.6) / 3, D - 1.35, room.rng.uniform(-.4, .4))
    for u in (W * .32, W * .72):
        room.put('may-phan-tich', u, D * .55)
        room.put('ghe-luoi', u, D * .55 - .85, math.pi)
        room.put('ban-lab', u, 3.8)
    room.put('binh-khi', W - .55, D * .66, -math.pi / 2)
    room.put('tu-hut', .6, D * .70, math.pi / 2)


def soil(room, face, s, lit):
    """B101 · Phòng thí nghiệm Cơ học đất."""
    base(room, lit, floor=room.m.polish, fans=3)
    W, D = room.W, room.D
    board(room, W * .5)
    notices(room, ('F', W * .5 + 2.0, 'to-1'))
    for u in (W * .30, W * .72):
        for v in (4.0, 6.5, 9.0):
            if v < D - 2.4:
                room.put('ban-dat', u, v)
                stools(room, u, v, 2)
    for k, kind in enumerate(('san-rung', 'san-rung', 'may-nen-mau', 'tu-say', 'mau-be-tong')):
        room.put(kind, 1.0 + k * (W - 2.2) / 4, D - .55)
    room.put('xe-rua', W - .8, 3.2, .4)


def materials(room, face, s, lit):
    """B102 · Phòng thí nghiệm Vật liệu xây dựng: máy nén, máy kéo, kệ mẫu bê tông."""
    base(room, lit, floor=room.m.polish, fans=3)
    W, D = room.W, room.D
    notices(room, ('F', W * .36, 'to-1'), ('F', W * .50, 'to-2'), ('F', W * .64, 'to-3'))
    for k, kind in enumerate(('may-nen-mau', 'may-keo', 'may-nen-mau', 'may-keo')):
        room.put(kind, 1.3 + k * (W - 2.6) / 3, D - .75)
    for v in (4.2, 6.6):
        room.put('ban-thep', W * .34, v)
        room.put('mau-be-tong', W * .74, v)
    room.put('may-tron', W * .26, D - 3.4, .5)
    room.put('bao-xi', W * .74, D - 3.2)
    room.put('xe-rua', W * .50, D - 3.0, -.4)
    room.put('san-rung', W - .6, 3.0, -math.pi / 2)


def practice(room, face, s, lit):
    """B103 · Phòng thực tập Nghề Xây dựng: tường gạch xây dở, lồng thép, giàn giáo, máy trộn."""
    base(room, lit, floor=room.m.polish, fans=3)
    W, D = room.W, room.D
    notices(room, ('F', W * .35, 'to-2'), ('F', W * .50, 'to-1'))
    for k, (u, v, a) in enumerate(((W * .28, 3.7, 0), (W * .72, 4.1, math.pi), (W * .28, 6.0, 0), (W * .72, 6.6, 0))):
        room.put('tuong-xay', u, v, a)
    room.put('gian-giao', W * .26, D - 2.7)
    room.put('cot-thep', W * .55, D - 2.6, .2)
    room.put('cot-thep', W * .74, D - 2.6, -.1)
    room.put('may-tron', W - 1.0, D - 1.3, -.9)
    room.put('bao-xi', 1.0, D - .75)
    room.put('bao-xi', 2.5, D - .75)
    room.put('xe-rua', W * .50, D - 1.2, 1.2)
    for k in range(16):  # đống gạch
        room.b(W * .62 + (k % 4) * .23, W * .62 + (k % 4) * .23 + .21, D - .62, D - .40, (k // 4) * .075, (k // 4) * .075 + .068, room.m.redwood)
    room.block(W * .62, W * .62 + .95, D - .64, D - .38, 0, .32)
    room.view('nghe-xay-dung', W - 1.3, 1.5, 2.75, -.10)


def survey(room, face, s, lit):
    """B104 · Phòng thực hành Trắc địa: máy toàn đạc, mia, tủ máy, bàn nội nghiệp."""
    base(room, lit, fans=3)
    W, D = room.W, room.D
    board(room, W * .5, 3.0)
    room.put('ban-gv', W * .68, 1.2, math.pi)
    for k, (u, v) in enumerate(((W * .25, 3.6), (W * .5, 3.3), (W * .75, 3.6), (W * .38, 5.0), (W * .62, 5.0))):
        room.put('toan-dac', u, v, k * 1.1)
    for u in (W * .30, W * .70):
        for v in (6.8, 8.6):
            if v < D - 2:
                room.put('ban-hop', u, v)
                for k in (-.6, .6):
                    room.put('ghe-hs', u + k, v + .95, room.rng.uniform(-.2, .2))
    for k in range(4):
        room.put('tu-kinh' if k % 2 else 'tu-go', 1.2 + k * (W - 2.4) / 3, D - .35)
    for k in range(5):
        room.put('mia-dung', .10, D - 2.0 - k * .16, math.pi / 2, block=False)
    notices(room, ('F', W * .5 - 2.4, 'to-3'))


def mep(room, face, s, lit):
    """B105 · Phòng thực hành MEP: các bảng đường ống, tủ điện, dàn điều hòa."""
    base(room, lit, fans=3)
    W, D = room.W, room.D
    notices(room, ('F', W * .30, 'to-2'), ('F', W * .44, 'to-1'), ('F', W * .58, 'to-3'))
    for v in (3.8, 6.3, 8.8):
        if v < D - 1.8:
            for u, a in ((W * .28, 0), (W * .72, 0)):
                room.put('gia-ong', u, v, a)
                stools(room, u, v, 2, -1)
    for k, kind in enumerate(('tu-dien', 'tu-dien', 'dan-nong', 'dan-nong', 'ke-thep')):
        room.put(kind, 1.1 + k * (W - 2.4) / 4, D - .55)


CHEMISTRY = {'B109': unit_operations, 'B108': warehouse, 'B107': food, 'B106A': environment, 'B106': waste, 'B106B': analysis}
CIVIL = {'B101': soil, 'B102': materials, 'B103': practice, 'B104': survey, 'B105': mep}
