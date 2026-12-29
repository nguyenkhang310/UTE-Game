"""Máy móc và nội thất các phòng thí nghiệm Khoa Cơ khí.

Chép theo loạt ảnh phòng thí nghiệm trên trang của khoa: Automation Hub bàn vàng dọc tường và robot cam, phòng CNC tường
cam, phòng bay UAV phông xanh, phòng IoT bàn gỗ, Industry Factory Lab hai dãy trạm nhôm, xưởng gỗ với ống hút bụi bạc.
Vị trí phòng trong tòa nhà là ước lượng. Trục vật mẫu như campus_furniture: mặt trước quay về −v.
"""
import math
import random

import campus_signs as signs
from campus_furniture import FOOT, Item, Paint
from campus_labs import base
from campus_mesh import surface
from campus_rooms import Wall, truss

FOOT.update({
    'robot-cam': (-.60, .60, -.45, .45, 1.9), 'tram-nhom': (-1.2, 1.2, -.60, .60, 1.3), 'may-cnc': (-1.35, 1.35, -.95, .95, 2.2), 'may-in-3d': (-.80, .80, -.38, .38, 1.4),
    'may-cua-go': (-.60, .60, -.50, .50, 2.0), 'may-bao-go': (-.95, .95, -.55, .55, 1.4), 'hut-bui': (-.70, .70, -.45, .45, 2.6), 'ban-dai-vang': (-1.2, 1.2, -.30, .30, .80),
    'ban-uav': (-.90, .90, -.42, .42, 1.1), 'uav': None, 'tu-dung-cu': (-.75, .75, -.28, .28, 2.0), 'ban-trang': (-.70, .70, -.23, .23, .76), 'bang-xanh-dai': (-1.5, 1.5, -.32, .32, .95),
    'may-do': (-.75, .75, -.55, .55, 2.1),
})


def drone(i, m, cu, cv, h, r=.24):
    i.b(cu - .07, cu + .07, cv - .09, cv + .09, h + .07, h + .13, m.black)
    i.b(cu - .05, cu + .05, cv - .06, cv + .06, h + .13, h + .16, m.tangerine)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        x, y = cu + r * math.cos(a), cv + r * math.sin(a)
        i.t([(cu, cv, h + .10), (x, y, h + .11)], .010, m.iron, 5)
        i.c(x, y, h + .09, h + .15, .020, m.iron, 8)
        i.c(x, y, h + .152, h + .156, .115, m.grey, 14)
        i.t([(cu + .5 * r * math.cos(a), cv + .5 * r * math.sin(a), h + .10), (cu + .62 * r * math.cos(a), cv + .62 * r * math.sin(a), h)], .006, m.black, 4)


def build(group):
    m = Paint()
    m.robot = surface('Nội thất · sơn robot cam', (.80, .10, .015), .4)
    m.greenbelt = surface('Nội thất · băng tải lục tươi', (.03, .42, .22), .5)
    m.ply = surface('Nội thất · gỗ ván dán', (.62, .45, .26), .7)
    m.duct = surface('Nội thất · ống gió bạc', (.56, .58, .60), .35, metal=.6)
    new = lambda kind, lod='': Item(group, kind, lod)

    # ---------- Robot sáu trục trên bệ nhôm ----------
    i = new('robot-cam')
    i.b(-.60, .60, -.45, .45, .06, .72, m.pale)
    i.b(-.62, .62, -.47, .47, .72, .75, m.steel)
    for k in range(9):
        i.b(-.58 + k * .135, -.55 + k * .135, -.47, .47, .750, .756, m.iron)
    i.t([(0, .12, .75), (0, .12, .84), (0, .12, .98)], [.20, .18, .15], m.robot, 16)
    i.t([(-.13, .12, 1.05), (.13, .12, 1.05)], .12, m.robot, 14)
    i.t([(0, .12, 1.05), (0, .20, 1.52)], [.095, .075], m.robot, 10)
    i.t([(-.11, .20, 1.54), (.11, .20, 1.54)], .10, m.robot, 14)
    i.t([(0, .24, 1.60), (0, -.30, 1.66)], [.085, .055], m.robot, 10)
    i.t([(0, -.30, 1.66), (0, -.40, 1.55)], .045, m.iron, 10)
    i.t([(0, -.40, 1.55), (0, -.42, 1.42)], .032, m.chrome, 8)
    for s in (-.05, .05):
        i.b(s - .012, s + .012, -.44, -.40, 1.32, 1.43, m.black)
    i.t([(.12, .22, 1.0), (.18, .26, 1.3), (.10, .10, 1.62), (.05, -.2, 1.72)], .014, m.black, 5)
    for u, v, mat in ((-.36, -.26, m.azure), (-.24, -.30, m.yellow), (.34, -.26, m.red), (.40, -.10, m.azure)):
        i.b(u - .05, u + .05, v - .05, v + .05, .756, .836, mat)
    i.b(.40, .58, .20, .40, .756, 1.06, m.grey)
    i.done()

    # ---------- Trạm huấn luyện nhôm định hình ----------
    for lod in ('near', 'far'):
        i = new('tram-nhom', lod)
        rng = random.Random(8)
        i.b(-1.2, 1.2, -.60, .60, .74, .79, m.steel)
        for a in (-1.14, 0, 1.14):
            for b in (-.54, .54):
                i.b(a - .025, a + .025, b - .025, b + .025, .05, .74, m.chrome)
        i.b(-1.18, 1.18, -.58, .58, .16, .19, m.pale)
        for a in (-.62, .60):
            i.b(a - .42, a + .42, -.30, .42, .19, .62, m.pale)
        if lod == 'far':
            i.b(-1.0, 1.0, -.30, .40, .79, 1.05, m.alloy)
            i.done()
            continue
        for k in range(8):
            i.b(-1.2, 1.2, -.54 + k * .15, -.52 + k * .15, .79, .795, m.iron)
        i.b(-1.1, 1.1, -.42, -.28, .90, .95, m.belt)
        i.b(-1.12, 1.12, -.45, -.42, .86, .98, m.chrome)
        i.b(-1.12, 1.12, -.28, -.25, .86, .98, m.chrome)
        for k in range(5):
            i.b(-.9 + k * .42, -.82 + k * .42, -.39, -.31, .95, 1.01, (m.red, m.azure, m.black, m.white, m.red)[k])
        for a in (-.8, -.1, .6):
            i.b(a - .02, a + .02, .02, .06, .79, 1.32, m.chrome)
            i.b(a - .02, a + .30, .02, .06, 1.28, 1.32, m.chrome)
            i.c(a + .22, .04, 1.02, 1.28, .025, m.iron, 8)
            i.b(a + .18, a + .26, .0, .08, .98, 1.04, m.alloy)
        for a in (-1.0, -.45, .2, .85):
            i.b(a - .12, a + .12, .28, .48, .79, .79 + rng.uniform(.10, .22), rng.choice((m.pale, m.alloy, m.grey)))
            i.c(a + .05, .20, .79, .98, .045, m.clear, 10)
        for k in range(12):
            a = -1.05 + k * .19
            i.t([(a, .50, .80), (a + .07, .40, .92 + .04 * (k % 3)), (a + .15, .22, .84)], .007, (m.azure, m.black, m.yellow, m.red)[k % 4], 4)
        i.b(.70, 1.14, -.605, -.585, .30, .60, m.white)
        for k in range(5):
            i.cv(-.62, -.60, .77 + k * .08, .52, .014, (m.green, m.red, m.yellow, m.black, m.azure)[k], 8)
        i.done()

    # ---------- Trung tâm gia công CNC ----------
    for lod in ('near', 'far'):
        i = new('may-cnc', lod)
        i.b(-1.35, 1.35, -.80, .95, .05, .42, m.black)
        i.b(-1.35, 1.35, -.85, .95, .42, 2.10, m.white)
        i.b(-1.20, .55, -.87, -.85, .62, 1.92, m.black)
        i.b(-1.08, .43, -.880, -.870, .82, 1.80, m.pane)
        i.b(.62, 1.28, -.90, -.85, .95, 1.98, m.black)
        i.b(.68, 1.22, -.91, -.90, 1.48, 1.90, m.screen)
        if lod == 'near':
            i.b(-.34, -.30, -.91, -.87, .95, 1.55, m.chrome)
            for r in range(4):
                for c in range(7):
                    i.b(.71 + c * .072, .765 + c * .072, -.912, -.90, 1.06 + r * .085, 1.115 + r * .085, (m.pale, m.grey, m.pale, m.yellow)[(r + c) % 4])
            i.cv(-.93, -.90, 1.12, 1.42, .035, m.red, 12)
            i.b(-1.35, 1.35, -.86, -.84, 2.02, 2.10, m.azure)
            i.b(-.9, .3, .1, .8, 2.10, 2.34, m.pale)
            i.c(1.18, .2, 2.10, 2.20, .035, m.green, 10)
            i.c(1.18, .2, 2.20, 2.30, .035, m.yellow, 10)
            i.c(1.18, .2, 2.30, 2.40, .035, m.red, 10)
            i.b(-1.0, .3, -.60, .20, .95, 1.02, m.steel)
        i.done()

    i = new('may-in-3d')  # bàn trắng đặt hai máy in 3D
    i.b(-.80, .80, -.38, .38, .72, .75, m.pale)
    for a in (-.76, .76):
        for b in (-.34, .34):
            i.b(a - .02, a + .02, b - .02, b + .02, 0, .72, m.white)
    for c, mat in ((-.42, m.tangerine), (.36, m.azure)):
        i.b(c - .24, c + .24, -.22, .24, .75, .81, m.black)
        for a in (-.22, .22):
            i.b(c + a - .018, c + a + .018, .05, .09, .81, 1.30, m.black)
        i.b(c - .24, c + .24, .05, .09, 1.28, 1.33, m.black)
        i.b(c - .20, c + .20, .04, .06, 1.02, 1.05, m.chrome)
        i.b(c - .04, c + .04, -.02, .05, .95, 1.09, m.iron)
        i.b(c - .16, c + .16, -.16, .16, .82, .835, m.slate if hasattr(m, 'slate') else m.iron)
        i.t([(c, 0, .835), (c, 0, .87), (c, 0, .93)], [.06, .035, .05], mat, 12)
        i.cv(.10, .16, c, 1.42, .09, mat, 16)
    i.done()

    # ---------- Máy gỗ ----------
    i = new('may-cua-go')  # máy cưa vanh thân đỏ trắng
    i.b(-.45, .45, -.35, .40, 0, .10, m.iron)
    i.b(.10, .45, -.20, .30, .10, 1.90, m.red)
    i.b(-.42, .44, -.18, .26, 1.32, 1.98, m.white)
    i.b(-.42, .44, -.18, .26, .10, .70, m.white)
    i.b(-.43, .10, -.19, -.18, 1.50, 1.80, m.red)
    i.b(-.55, .30, -.45, .40, .84, .90, m.alloy)
    i.b(-.22, -.205, -.02, .02, .90, 1.34, m.chrome)
    i.b(-.30, -.14, -.05, .06, 1.16, 1.34, m.iron)
    i.b(-.55, -.50, -.40, .36, .90, 1.0, m.chrome)
    i.b(.18, .38, -.215, -.20, 1.02, 1.24, m.black)
    for k, mat in enumerate((m.green, m.red)):
        i.cv(-.235, -.215, .23 + k * .10, 1.14, .024, mat, 10)
    i.b(-.48, -.12, -.30, -.10, .90, .98, m.ply)
    i.done()

    i = new('may-bao-go')  # máy bào cuốn, tay quay đen
    i.b(-.75, .75, -.45, .45, 0, .72, m.white)
    i.b(-.95, .95, -.50, .50, .72, .80, m.alloy)
    i.b(-.55, .55, -.55, .48, .94, 1.36, m.red)
    i.b(-.50, .50, -.56, -.55, 1.06, 1.24, m.white)
    i.b(-.93, .93, -.22, .24, .80, .86, m.ply)
    i.t([(.62, -.46, 1.02), (.62, -.52, 1.02)], .13, m.black, 18)
    i.t([(.70, -.52, 1.08), (.70, -.60, 1.08)], .018, m.chrome, 7)
    i.b(-.70, -.40, -.46, -.45, .36, .60, m.black)
    for k, mat in enumerate((m.green, m.red, m.yellow)):
        i.cv(-.48, -.46, -.64 + k * .09, .48, .022, mat, 10)
    i.t([(0, .40, 1.36), (0, .40, 1.62), (0, .30, 1.90)], .10, m.duct, 12)
    i.done()

    i = new('hut-bui')  # máy hút bụi hai túi vải
    i.b(-.70, .70, -.40, .40, .05, .14, m.iron)
    for a in (-.35, .35):
        i.t([(a, 0, .30), (a, 0, .42), (a, 0, 1.15), (a, 0, 1.28)], [.22, .30, .30, .28], m.pale, 16)
        i.t([(a, 0, 1.28), (a, 0, 1.38), (a, 0, 2.25), (a, 0, 2.52), (a, 0, 2.58)], [.28, .31, .32, .20, .04], m.cream, 16)
        i.c(a, 0, 1.24, 1.30, .315, m.azure, 18)
    i.cu(-.12, .12, -.30, .55, .20, m.azure, 14)
    i.t([(0, -.44, .55), (0, -.30, .55)], .13, m.iron, 12)
    i.done()

    # ---------- Bàn ghế ----------
    i = new('ban-dai-vang')  # bàn vàng dọc tường của Automation Hub, máy tính xách tay đang gập
    i.b(-1.2, 1.2, -.30, .30, .72, .77, m.amber)
    i.b(-1.2, 1.2, -.30, -.27, .58, .72, m.amber)
    for a in (-1.12, 1.12):
        i.b(a - .025, a + .025, -.26, .28, 0, .72, m.amber)
    for a in (-.55, .62):
        i.b(a - .17, a + .17, -.14, .10, .77, .785, m.iron)
        i.poly([(a - .17, .10, .785), (a + .17, .10, .785), (a + .17, .17, 1.0), (a - .17, .17, 1.0)], m.screen, True)
    i.b(-.02, .16, -.10, .08, .77, .86, m.pale)
    i.done()

    i = new('ban-trang')  # bàn dài mặt trắng chân gỗ của phòng học tài trợ
    i.b(-.70, .70, -.23, .23, .72, .755, m.white)
    for a in (-.64, .64):
        for b in (-.18, .18):
            i.b(a - .02, a + .02, b - .02, b + .02, 0, .72, m.oak)
        i.b(a - .015, a + .015, -.18, .18, .60, .72, m.oak)
    i.b(-.64, .64, .16, .19, .30, .34, m.oak)
    i.done()

    i = new('uav')
    drone(i, m, 0, 0, 0, .30)
    i.done()

    i = new('ban-uav')  # bàn gỗ ráp máy bay không người lái
    i.planks(-.90, .90, -.42, .42, .72, .76, m.honey)
    for a in (-.84, .84):
        for b in (-.36, .36):
            i.b(a - .03, a + .03, b - .03, b + .03, 0, .72, m.dark)
    drone(i, m, -.38, .02, .76)
    drone(i, m, .48, .10, .76, .16)
    i.b(.10, .30, -.32, -.12, .76, .82, m.black)
    i.b(-.80, -.68, -.34, -.10, .76, .80, m.azure)
    for k in range(5):
        i.b(.55 + k * .05, .58 + k * .05, -.32, -.14, .76, .775, (m.red, m.black, m.yellow, m.azure, m.chrome)[k])
    i.done()

    i = new('tu-dung-cu')  # tủ đồ nghề đỏ xanh có bảng treo
    i.b(-.75, .75, -.28, .28, .10, .92, m.azure)
    i.b(-.77, .77, -.30, .30, .92, .96, m.ply)
    for r in range(4):
        for c in range(2):
            i.b(-.72 + c * .73, -.01 + c * .73, -.295, -.28, .14 + r * .19, .31 + r * .19, m.red)
            i.b(-.52 + c * .73, -.22 + c * .73, -.31, -.295, .26 + r * .19, .28 + r * .19, m.chrome)
    for a in (-.66, .66):
        for b in (-.2, .2):
            i.c(a, b, 0, .10, .045, m.black, 10)
    i.b(-.75, .75, .24, .28, .96, 2.0, m.grey)
    for k in range(9):
        a, tall = -.64 + k * .16, .14 + .05 * (k % 4)
        i.b(a - .015, a + .015, .215, .24, 1.72 - tall, 1.72, (m.chrome, m.red, m.black)[k % 3])
        i.b(a - .035, a + .035, .215, .24, 1.70, 1.76, m.iron)
    for k in range(6):
        i.cv(.22, .24, -.55 + k * .22, 1.24, .055, m.chrome, 12)
    i.done()

    i = new('bang-xanh-dai')  # băng tải lục khung trắng
    i.b(-1.5, 1.5, -.27, .27, .82, .86, m.greenbelt)
    for s in (-.30, .30):
        i.b(-1.5, 1.5, s - .025, s + .025, .74, .90, m.white)
    for a in (-1.35, 0, 1.35):
        for b in (-.28, .28):
            i.b(a - .025, a + .025, b - .025, b + .025, 0, .76, m.white)
        i.b(a - .02, a + .02, -.28, .28, .22, .26, m.white)
    i.b(.9, 1.25, -.44, -.32, .55, .78, m.azure)
    for a, mat in ((-.9, m.tangerine), (-.2, m.card), (.7, m.tangerine)):
        i.b(a - .10, a + .10, -.09, .09, .86, .98, mat)
    i.done()

    i = new('may-do')  # máy đo tọa độ cầu trục đá đen
    i.b(-.75, .75, -.55, .55, .55, .78, m.black)
    for a in (-.60, .60):
        for b in (-.42, .42):
            i.b(a - .08, a + .08, b - .08, b + .08, 0, .55, m.pale)
    for a in (-.68, .68):
        i.b(a - .07, a + .07, .02, .26, .78, 1.62, m.white)
    i.b(-.75, .75, .02, .26, 1.60, 1.82, m.white)
    i.b(-.22, .02, -.08, .30, 1.44, 2.10, m.azure)
    i.b(-.14, -.06, .04, .12, 1.05, 1.44, m.chrome)
    i.c(-.10, .08, .94, 1.05, .012, m.red, 6)
    i.b(.10, .34, -.30, -.10, .78, .90, m.alloy)
    i.done()


# ---------- Phòng: (room, mặt có cửa, vị trí cửa, sáng đèn) ----------

def flip(room, face):
    """Hàm đổi u để cửa luôn coi như ở bên trái, và mặt tường đối diện cửa."""
    return (lambda u: u if face == 'L' else room.W - u), ('R' if face == 'L' else 'L')


def side_turn(face):
    """Góc quay của đồ áp vào tường bên, mặt trước hướng vào phòng."""
    return -math.pi / 2 if face == 'L' else math.pi / 2


def modern(room, lit, floor, *, cols=3):
    m = room.m
    room.ground(floor)
    room.top(m.ceiling)
    room.panels(cols, max(2, round(room.D / 2.8)), lit)
    room.cassette(room.W * .5, room.D * .5)
    if lit:
        room.lamp(room.W * .4, room.D * .28, 15, 9)
        room.lamp(room.W * .6, room.D * .72, 15, 9)


def hub(room, face, s, lit):
    """Automation Hub: bàn vàng dọc tường cửa sổ, cụm trạm nhôm giữa phòng, robot cam."""
    m, W, D = room.m, room.W, room.D
    U, far = flip(room, face)
    modern(room, lit, m.whitetile)
    out = side_turn(far)
    n = int((D - 1.4) / 2.4)
    for k in range(n):
        v = .9 + 1.2 + k * 2.4
        room.put('ban-dai-vang', U(W - .34), v, out)
        for d in (-.6, .6):
            room.put('ghe-vang', U(W - .98), v + d + room.rng.uniform(-.08, .08), out + room.rng.uniform(-.3, .3))
    for v in (4.0, 5.24, 7.9, 9.14):
        if v < D - 2.6:
            room.put('tram-nhom', W * .5, v, 0 if v in (4.0, 7.9) else math.pi)
    room.put('robot-cam', U(1.7), 1.6, math.pi)
    room.put('tivi', U(W * .5), .9, math.pi)
    room.put('chau-cay', U(.5), .5)
    signs.room(room, 'F', U(W * .72), 1.85, 'logo-khoa-co-khi', height=.9)
    room.text('AUTOMATION HUB', 'F', U(W * .72), 1.18, 2.0, .16, m.azure)
    room.poster('B', W * .30, 1.8, .9, 1.2, m.azure, 4, m.black)
    room.poster('B', W * .62, 1.8, .9, 1.2, m.paper, 5, m.black)
    room.view('automation-hub', U(1.1), D - 1.3, math.pi - .3 if False else (.32 if face == 'L' else -.32), -.10)


def cnc(room, face, s, lit):
    """PTN CNC – Robot: tường cam, sàn trắng bóng, hai trung tâm gia công, máy in 3D, máy đo tọa độ."""
    m, W, D = room.m, room.W, room.D
    U, far = flip(room, face)
    modern(room, lit, m.whitetile, cols=2)
    room.on('F', 0, W, 0, room.H, .006, .012, m.orangewall)
    out = side_turn(far)
    for v in (2.4, 5.6):
        if v < D - 1.6:
            room.put('may-cnc', U(W - 1.15), v, out)
            room.line(*sorted((U(W - 2.6), U(W - 2.52))), v - 1.5, v + 1.5, m.yellow)
    room.put('may-in-3d', U(2.2), .55, math.pi)
    room.put('tu-dung-cu', U(4.6), .42, math.pi)
    room.put('may-do', U(1.3), 3.4, -out)
    room.on('F', U(W * .80) - .75, U(W * .80) + .75, 1.45, 2.32, .012, .07, m.black)
    room.on('F', U(W * .80) - .72, U(W * .80) + .72, 1.48, 2.29, .07, .074, m.tv if lit else m.screen)
    signs.room(room, 'F', U(2.2), 2.05, 'logo-khoa-co-khi', height=.6)
    room.put('binh-chua-chay', W * .5, D - .15)
    room.view('cnc-robot', U(1.2), D - 1.2, .55 if face == 'L' else -.55, -.08)


def iot(room, face, s, lit):
    """PTN IoT: bàn gỗ lớn, ghế xanh, dãy trạm mô hình cuối phòng, rèm sáng."""
    m, W, D = room.m, room.W, room.D
    U, far = flip(room, face)
    modern(room, lit, m.greytile)
    room.on('F', W * .5 - 2.4, W * .5 + 2.4, 1.10, 2.45, .01, .04, m.navy)
    for k, wide in enumerate((1.9, 1.3, 1.6, .9)):
        room.on('F', W * .5 - 2.2, W * .5 - 2.2 + wide, 2.12 - k * .20, 2.18 - k * .20, .04, .044, m.sky)
    for k in range(5):
        a = W * .5 + .5 + k * .36
        room.on('F', a, a + .20, 1.30, 1.42 + (k * 7 % 5) * .16, .04, .044, m.azure)
    for v in (3.0, 5.6, 8.2):
        if v > D - 2.6:
            continue
        for u in (W * .30, W * .70):
            room.put('ban-hop', u, v)
            for a in (-.7, 0, .7):
                for d in (-1, 1):
                    room.put('ghe-xep', u + a + room.rng.uniform(-.06, .06), v + d * .86, 0 if d > 0 else math.pi)
            room.b(u - .5, u - .2, v - .12, v + .10, .76, .775, m.black)
            room.b(u + .2, u + .5, v - .10, v + .12, .76, .775, m.slate)
    for k in range(3):
        room.put('tram-co', U(W - .6), 2.0 + k * 1.5, side_turn(far))
    room.put('ke-thep', U(W * .75), D - .3)
    room.put('tu-kinh', U(W * .55), D - .3)
    room.view('iot-lab', U(1.1), D - 1.3, .35 if face == 'L' else -.35, -.10)


def orange_class(room, face, s, lit):
    """Phòng học tài trợ: tường cam, bảng trắng, bàn trắng ghế gỗ vàng, đèn thanh chéo."""
    m, W, D = room.m, room.W, room.D
    U, far = flip(room, face)
    room.ground(m.whitetile)
    room.top(m.plain)
    for k in range(5):
        a, v = W * (.16 + .17 * k), D * (.25 + .12 * (k % 3))
        room.poly([(a, v, room.H - .02), (a + .06, v, room.H - .02), (a + .66, v + 1.5, room.H - .02), (a + .60, v + 1.5, room.H - .02)], m.tube if lit else m.off)
    if lit:
        room.lamp(W * .5, D * .3, 15, 9)
        room.lamp(W * .5, D * .75, 14, 9)
    room.on('F', 0, W, 0, room.H, .006, .012, m.orangewall)
    room.on(far, 0, 2.6 if far == 'R' else D, 0, .02, .006, .012, m.white)
    for a in (W * .33, W * .66):
        room.on('F', a - .01, a + .01, 0, room.H, .012, .016, m.white)
    room.on('F', W * .5 - 1.5, W * .5 + 1.5, .95, 2.15, .014, .04, m.chrome)
    room.on('F', W * .5 - 1.46, W * .5 + 1.46, .99, 2.11, .04, .046, m.white)
    room.on('F', U(W * .84) - .62, U(W * .84) + .62, 1.45, 2.2, .014, .07, m.black)
    room.on('F', U(W * .84) - .59, U(W * .84) + .59, 1.48, 2.17, .07, .074, m.tv if lit else m.screen)
    for v in [2.6 + 1.25 * k for k in range(int((D - 4.6) / 1.25) + 1)]:
        for u in (U(W * .30), U(W * .30 + 1.42), U(W * .68), U(W * .68 + 1.42)):
            if u > W - .75 or u < .75:
                continue
            room.put('ban-trang', u, v)
            for d in (-.34, .34):
                room.put('ghe-vang', u + d, v + .46 + room.rng.uniform(0, .08), room.rng.uniform(-.12, .12))
    for k in range(9):  # tổ ong logo nhà tài trợ trên tường cuối, để trống tên
        a, h = W * .5 + ((k % 3) - 1) * .42 + (.21 if k // 3 % 2 else 0), 1.2 + (k // 3) * .37
        room.disc('B', a, h, .20, .012, (m.azure, m.pale, m.tangerine, m.sky)[k % 4], 6)
        room.disc('B', a, h, .175, .016, m.white, 6)
    room.splitac(far, D * .4)


def factory(room, face, s, lit):
    """Industry Factory Lab: hai dãy trạm nhôm nối băng tải, bảng xanh, biển lam trên tường đầu."""
    m, W, D = room.m, room.W, room.D
    U, far = flip(room, face)
    modern(room, lit, m.greentile)
    room.on('F', W * .5 - 3.2, W * .5 + 3.2, 2.30, 2.74, .01, .06, m.azure)
    room.text('INDUSTRY FACTORY LAB', 'F', W * .5, 2.52, 3.4, .20, m.white, .066)
    for k in range(5):
        room.poster('F', W * .5 - 2.4 + k * 1.2, 1.62, .78, 1.0, m.paper, 40 + k, m.chrome)
    for u in (W * .30, W * .70):
        v = 2.7
        while v < D - 3.0:
            room.put('tram-nhom', u, v + 1.2, math.pi / 2)
            v += 2.44
    for k in range(3):
        room.put('tu-smc', U(W - .55), 2.6 + k * 2.4, side_turn(far))
    for k in range(4):
        room.put('ban-may', U(W * .5 - 1.86 + k * 1.24), D - .55, 0)
    room.poster('B', U(1.2), 1.8, .8, 1.1, m.azure, 9)
    room.put('ban-gv', W * .5, 1.4, math.pi)
    room.put('ghe-luoi', W * .5, .78, math.pi)
    room.view('industry-lab', W * .5, D - 2.0, .0, -.10)


def flight(room, face, s, lit):
    """Phòng bay UAV: rèm xanh lá ba mặt, sàn đen có vòng ngắm, khung giàn, hàng máy tính."""
    m, W, D = room.m, room.W, room.D
    U, far = flip(room, face)
    H, deep = room.H, min(7.4, D - 4.6)
    room.ground(m.greytile)
    room.top(m.plain)
    room.panels(3, 4, lit)
    if lit:
        room.lamp(W * .5, deep * .55, 18, 10)
        room.lamp(W * .5, D - 2.4, 14, 9)
    room.b(.35, W - .35, .30, deep - .2, .004, .014, m.carpet)
    for r, mat in ((1.55, m.yellow), (1.40, m.carpet), (.95, m.lime), (.84, m.carpet), (.32, m.yellow), (.24, m.carpet)):
        h = .016 + (1.6 - r) * .002
        ring = [(W / 2 + r * math.cos(k * math.tau / 32), deep / 2 + r * math.sin(k * math.tau / 32), h) for k in range(32)]
        room.poly(ring, mat)
    def curtain(a, b):
        n = max(4, int(math.hypot(b[0] - a[0], b[1] - a[1]) / .17))
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        nx, ny = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
        spot = lambda k: (a[0] + (b[0] - a[0]) * k / n + nx * (.05 if k % 2 else -.05), a[1] + (b[1] - a[1]) * k / n + ny * (.05 if k % 2 else -.05))
        for k in range(n):
            p, q = spot(k), spot(k + 1)
            room.poly([(*p, .03), (*q, .03), (*q, 2.62), (*p, 2.62)], m.greenscreen)
    curtain((.30, .28), (W - .30, .28))
    curtain((.30, .28), (.30, deep))
    curtain((W - .30, deep), (W - .30, .28))
    for u in (.30, W - .30):
        room.block(u - .08, u + .08, .2, deep, 0, 2.4)
        for v in (.34, deep):
            truss(room, (u, v, 0), (u, v, 2.7), .09)
        truss(room, (u, .34, 2.66), (u, deep, 2.66), .09)
    for v in (.34, deep):
        truss(room, (.30, v, 2.66), (W - .30, v, 2.66), .09)
    room.put('uav', W / 2, deep / 2, .4, .02)
    room.put('uav', W / 2 + 1.7, deep * .32, 1.4, 1.35, block=False)
    room.put('ban-uav', U(W - 1.6), deep + .75, 0)
    for k in range(4):
        u = U(W * .5 - 1.0 + k * 1.24 + .4)
        room.put('ban-may', u, D - .55, 0)
        room.put('ghe-luoi', u, D - 1.30, math.pi + room.rng.uniform(-.4, .4))
    room.view('phong-uav', U(1.4), D - 1.7, .28 if face == 'L' else -.28, -.12)


def mechatronics(room, face, s, lit):
    """PTN Cơ điện tử: các trạm mô hình sản xuất trên bục trắng, tường xanh nhạt."""
    m, W, D = room.m, room.W, room.D
    U, far = flip(room, face)
    modern(room, lit, m.carpet)
    for f in 'FB':
        room.on(f, 0, W, 0, room.H, .006, .010, m.bluewall)
    room.b(W * .5 - 3.4, W * .5 + 3.4, 2.0, D - 2.7, .004, .05, m.white)
    for k, u in enumerate((W * .5 - 2.3, W * .5, W * .5 + 2.3)):
        for j, v in enumerate((2.9, 4.7, 6.5)):
            if v < D - 3.2:
                room.put('tram-co' if (k + j) % 2 else 'ban-dieu-khien', u, v, 0, .05)
    room.put('robot-cam', U(1.3), 1.0, math.pi)
    room.put('tu-go', U(W - 2.0), .3, math.pi)
    room.poster('F', W * .5, 1.8, 1.6, 1.0, m.navy, 60, m.black)
    room.view('co-dien-tu', U(1.2), D - 1.2, .45 if face == 'L' else -.45, -.12)


def cadcam(room, face, s, lit):
    """Phòng máy CAD/CAM: ba dãy máy tính quay lên màn chiếu."""
    m, W, D = room.m, room.W, room.D
    U, far = flip(room, face)
    modern(room, lit, m.greytile)
    room.on('F', W * .5 - 1.6, W * .5 + 1.6, .95, 2.55, .01, .04, m.white)
    room.put('ban-gv', U(W - 1.3), 1.3, math.pi)
    room.put('ghe-luoi', U(W - 1.3), .7, math.pi)
    v = 3.0
    while v < D - 3.0:
        for k in range(4):
            for side in (-1, 1):
                u = W * .5 + side * (.95 + k * 1.24)
                if .7 < u < W - .7:
                    room.put('ban-may', u, v, 0)
                    room.put('ghe-luoi', u, v + .75, room.rng.uniform(-.5, .5))
        v += 1.75


LABS = {'E1-101': cnc, 'E1-102': hub, 'E1-103': orange_class, 'E1-104': iot, 'E1-105': factory, 'E1-106': mechatronics, 'E1-107': flight, 'E1-108': cadcam}


def woodshop(room, m):
    """Xưởng gỗ: máy cưa vanh, máy bào, ống hút bụi bạc chạy dọc nhà (ảnh trên trang khoa)."""
    W, D, H = room.W, room.D, room.H
    room.ground(m.polish)
    for k in range(4):
        room.line(1.2, W - 1.2, 4.1 + k * 3.0, 4.18 + k * 3.0, m.yellow)
    for k, u in enumerate((4.0, 9.0, 14.0, 19.0, 24.0, 29.0, 34.0)):
        room.put(('may-cua-go', 'may-bao-go')[k % 2], u, 2.4, math.pi)
        room.put(('may-bao-go', 'khoan', 'may-cua-go')[k % 3], u + 1.0, 9.4 if k % 3 else 9.0)
        room.t([(u, 2.4, 2.0), (u, 2.4, 3.3), (u, 5.6, 3.75)], .10, m.duct, 10)
        room.t([(u + 1.0, 9.2, 1.95), (u + 1.0, 9.0, 3.2), (u + 1.0, 6.0, 3.75)], .10, m.duct, 10)
    room.t([(1.6, 5.8, 3.8), (W - 1.0, 5.8, 3.8)], .22, m.duct, 14)
    for k in range(int(W / 2.4)):
        room.t([(2.0 + k * 2.4, 5.8, 3.8), (2.06 + k * 2.4, 5.8, 3.8)], .245, m.steel if hasattr(m, 'steel') else m.chrome, 14)
    room.t([(1.6, 5.8, 3.8), (1.3, 5.8, 3.5), (1.3, 5.8, 1.6)], .20, m.duct, 12)
    room.put('hut-bui', 1.3, 5.8, math.pi / 2)
    for u in (6.5, 16.5, 26.5):
        room.put('may-cnc', u, 14.2, 0)
        room.put('ban-go', u + 3.2, 14.8, 0)
        room.b(u + 2.5, u + 3.9, 14.6, 15.0, .75, .87, m.panel)
    for k in range(6):
        room.b(W - 1.1, W - .5, 10.8 + k * .02, 13.8 - k * .1, .10 + k * .05, .145 + k * .05, m.panel, k == 0)
    room.put('tu-dung-cu', W - .45, 4.0, -math.pi / 2)
    room.put('tu-dung-cu', W - .45, 6.0, -math.pi / 2)
    for u in (W * .22, W * .5, W * .78):
        room.tubes([(u, 4.0), (u, 8.0), (u, 12.0)], True, 'u', 3.9, .5)
        room.lamp(u, 8.0, 22, 13, h=3.6)
    room.view('xuong-go', 3.4, 12.0, -.75, -.08)
