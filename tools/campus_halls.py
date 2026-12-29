"""Bộ dựng nhà hành lang nhiều tầng: sàn, cột, lan can, dãy phòng đi vào được, cầu thang.

Dùng chung cho Khu A, C, D và các tầng trên của dãy B. Mỗi phòng học lấy một mẫu lớp duy nhất
trong campus_rooms.classroom(); hàm `row()` chỉ lo tường, cửa, cửa sổ và ghi tên phòng để
trang web liệt kê được. Tọa độ theo game: x sang đông, z sang nam, h là cao độ (mét).
"""
import math
import random

import campus_signs as signs
from campus_kit import Side, classes, emissive, lamps, lettering, level, passes, props, sheet, solid, span
from campus_mesh import Mesh, surface, tiled
from campus_rooms import Room, Wall, classroom, glassdoor, openwall, pattern

OPPOSITE = {'N': 'S', 'S': 'N', 'E': 'W', 'W': 'E'}
RAIL, SHORT = 1.5, .5  # chiều dài một đoạn lan can mẫu


def finishes(m):
    """Vật liệu riêng của các dãy nhà hành lang, thêm vào bảng màu phòng."""
    if hasattr(m, 'trim'):
        return m
    m.trim = tiled('Bê tông sơn kem Khu A', (.835, .795, .69), 'paint', 3.2)
    m.brick = tiled('Gạch cam mạch xám Khu A', (.70, .385, .25), 'brick', 1.7, size=512)
    m.rosebrick = tiled('Gạch đỏ sẫm tháp thang', (.545, .27, .215), 'brick', 1.9, size=512)
    m.yellow = tiled('Tường vàng kem Khu D', (.86, .76, .545), 'paint', 3.4)
    m.gallery = pattern('Gạch hành lang kem 40', (.735, .70, .63), 1.6, .34, cols=4, seam=(.52, .49, .43), width=.008, vary=.02, cloud=.06)
    m.slats = pattern('Trần lam nhôm xám', (.60, .60, .585), 1.2, .8, stripes=('u', 8), cloud=.03)
    m.redrail = surface('Tay vịn thang sơn đỏ', (.46, .040, .022), .45)
    m.bar = surface('Song lan can sơn kem', (.66, .655, .60), .5)
    m.ribx = pattern('Tôn xanh ngọc sóng ngang', (.44, .665, .60), 2.4, .5, stripes=('v', 9), cloud=.07)
    m.ribz = pattern('Tôn xanh ngọc sóng dọc', (.44, .665, .60), 2.4, .5, stripes=('u', 9), cloud=.07)
    m.curbstone = tiled('Đá mài bậc thềm', (.42, .41, .395), 'granite', 1.4, .6)
    m.darkstep = tiled('Đá granite đen bậc thang', (.17, .165, .165), 'granite', 1.2, .35)
    m.cotto = pattern('Gạch đỏ nâu nhà vệ sinh', (.475, .295, .255), 1.2, .38, cols=4, seam=(.30, .19, .17), width=.009, vary=.035, cloud=.07)
    m.brownband = pattern('Gạch nâu viền tường vệ sinh', (.375, .235, .21), 1.2, .32, cols=4, seam=(.56, .53, .50), width=.008, vary=.015, cloud=.03)
    m.stall = tiled('Vách ngăn vân gỗ', (.44, .285, .165), 'bark', 1.5, .42)
    m.doorplate = m.kit.sign
    m.lamp_off = m.off
    return m


def rib(m, along):
    return m.ribx if along == 'x' else m.ribz


class Hall:
    """Một tòa nhà. `base` là cao độ sàn trệt, `rise` là chiều cao một tầng."""
    rails = ('lan-can', 'lan-can-ngan')  # vật mẫu lan can đoạn dài và đoạn ngắn

    def __init__(self, group, m, key, title, *, base=.2, rise=3.6, walls=None, tint='e9f2ff', lit=.42, seed=0):
        self.group, self.m, self.kit = group, finishes(m), m.kit
        self.key, self.title, self.base, self.rise = key, title, base, rise
        self.walls, self.tint, self.lit = walls or m.brick, tint, lit
        self.body = Mesh(f'{title} · khung, sàn và tường', group)
        self.fine = Mesh(f'{title} · thang, đèn và tay vịn', group)
        self.rng = random.Random(f'{key}{seed}')
        self.count = 0
        self.leaf = 1.36  # bề rộng cửa kính
        self.titles = {}  # tên phòng ban theo mã phòng
        self.back = None  # vật liệu tường ngoài khi khác tường hành lang
        self.bays = None  # hàm (từ, đến) → các ô cửa sổ tường ngoài (a, b, thấp, cao) khi mặt tiền đã có nhịp riêng
        self.under = -.05  # đáy khối sàn tầng trệt; nâng lên khi bên dưới có tầng hầm
        self.capwall = None  # vật liệu hai đầu hồi khi khác tường hành lang
        self.frame, self.glaze = None, 'kinh'  # khung và kiểu cửa sổ: 'kinh' hoặc 'sat' (song sắt ngang)
        self.pane, self.outpane = (3.1, 2.5, 1.0, 2.45), (3.2, 2.5, .95, 2.45)  # nhịp, bề rộng, thấp, cao của cửa sổ phía hành lang và phía ngoài
        self.transom = None  # (thấp, cao) của ô thoáng trên cửa đi
        self.leafdoor = None  # hàm dựng cánh cửa thay cho cửa nhôm kính mờ
        self.front_door = False  # cửa ở đầu phòng cạnh bảng thay vì cuối phòng
        self.makers = {}  # phòng có nội thất riêng: mã → hàm(room, mặt có cửa, vị trí cửa, sáng đèn)
        self.through = set()  # mã các phòng có thêm cửa ở mặt đối diện
        self.bright = set()  # mã các phòng luôn sáng đèn
        self.boards = {}  # mã → tên biển trong assets/bien.json treo trên cửa thay cho biển số nhỏ
        self.clear = min(2.95, round(rise - .30, 2))  # chiều cao thông thủy của phòng

    def h(self, i):
        return round(self.base + i * self.rise, 3)

    def finish(self):
        self.body.finish()
        if self.fine.faces:
            self.fine.finish(noShadow=True)

    # ---------- Sàn, cột, lan can ----------

    def plate(self, i, x0, x1, z0, z1, *, tile=None, soffit=True, walk=True, thick=.26):
        """Một mảng sàn hành lang: bê tông sơn kem, mặt gạch, trần lam bên dưới."""
        h, tile = self.h(i), tile or self.m.gallery
        if i == 0:
            span(self.body, x0, x1, z0, z1, self.under, h - .02, self.m.trim)
        else:
            span(self.body, x0, x1, z0, z1, h - thick, h - .02, self.m.trim)
            if soffit:
                span(self.body, x0 + .03, x1 - .03, z0 + .03, z1 - .03, h - thick - .02, h - thick, self.m.slats)
        span(self.body, x0, x1, z0, z1, h - .02, h, tile)
        if walk:
            level(x0, x1, z0, z1, h)

    def fascia(self, i, xa, za, xb, zb, up=.22, down=.34):
        """Dầm mép sàn nổi cao thành gờ chân lan can."""
        h = self.h(i)
        t = .08
        span(self.body, min(xa, xb) - t, max(xa, xb) + t, min(za, zb) - t, max(za, zb) + t, h - down, h + up, self.m.trim)

    def rail(self, h, xa, za, xb, zb, *, block=True):
        """Lan can song đứng đặt lặp theo đoạn mẫu; `h` là cao độ sàn."""
        length = math.hypot(xb - xa, zb - za)
        if length < .2:
            return
        unit, kind = (RAIL, self.rails[0]) if length > 4.4 else (SHORT, self.rails[1])
        n = max(1, round(length / unit))
        yaw = math.atan2(-(zb - za), xb - xa)
        for k in range(n):
            t = (k + .5) / n
            props.setdefault(kind, []).append([round(xa + (xb - xa) * t, 2), round(za + (zb - za) * t, 2), round(yaw, 3), round(length / n / unit, 3), round(h, 3)])
        if block:
            solid(min(xa, xb) - .06, max(xa, xb) + .06, min(za, zb) - .06, max(za, zb) + .06, h - .3, h + 1.06)

    def edge(self, i, xa, za, xb, zb, *, rail=True):
        if i:
            self.fascia(i, xa, za, xb, zb)
        if rail:
            self.rail(self.h(i), xa, za, xb, zb)

    def region(self, i, rects, *, holes=(), closed=(), entries=(), rails=True, **plate):
        """Sàn ghép từ nhiều chữ nhật, trừ các ô thủng; tự thêm gờ và lan can ở mọi mép hở.

        `closed` là vùng đã có tường, `entries` là các đoạn mép để trống cho người bước qua.
        """
        xs = sorted({v for r in [*rects, *holes, *entries] for v in r[:2]} | {v for r in closed for v in r[:2]})
        zs = sorted({v for r in [*rects, *holes, *entries] for v in r[2:]} | {v for r in closed for v in r[2:]})
        within = lambda boxes, x, z: any(a < x < b and c < z < d for a, b, c, d in boxes)
        mids = lambda vs: [(p + q) / 2 for p, q in zip(vs, vs[1:])]
        mx, mz = mids(xs), mids(zs)
        cells = [[within(rects, x, z) and not within(holes, x, z) for x in mx] for z in mz]
        runs = []
        for j, line in enumerate(cells):
            k = 0
            while k < len(line):
                if line[k]:
                    e = k
                    while e < len(line) and line[e]:
                        e += 1
                    runs.append([k, e, j, j + 1])
                    k = e
                k += 1
        merged = []
        for run in runs:
            for old in merged:
                if old[0] == run[0] and old[1] == run[1] and old[3] == run[2]:
                    old[3] = run[3]
                    break
            else:
                merged.append(run)
        for a, b, c, d in merged:
            self.plate(i, xs[a], xs[b], zs[c], zs[d], **plate)
        if not i or not rails:
            return
        at = lambda j, k: 0 <= j < len(mz) and 0 <= k < len(mx) and cells[j][k]
        def draw(segments, fixed, along_x):
            joined = []
            for a, b in segments:
                if joined and abs(joined[-1][1] - a) < 1e-6:
                    joined[-1][1] = b
                else:
                    joined.append([a, b])
            for a, b in joined:
                self.edge(i, *((a, fixed, b, fixed) if along_x else (fixed, a, fixed, b)))
        for k in range(len(xs)):
            found = []
            for j, z in enumerate(mz):
                left, right = at(j, k - 1), at(j, k)
                if left != right:
                    out = xs[k] + (.02 if left else -.02)
                    if not within(closed, out, z) and not within(entries, xs[k], z):
                        found.append((zs[j], zs[j + 1]))
            draw(found, xs[k], False)
        for j in range(len(zs)):
            found = []
            for k, x in enumerate(mx):
                up, down = at(j - 1, k), at(j, k)
                if up != down:
                    out = zs[j] + (.02 if up else -.02)
                    if not within(closed, x, out) and not within(entries, x, zs[j]):
                        found.append((xs[k], xs[k + 1]))
            draw(found, zs[j], True)

    def posts(self, spots, top, size=.32, bottom=None, block=True):
        bottom = self.base if bottom is None else bottom
        s = size / 2
        for x, z in spots:
            span(self.body, x - s, x + s, z - s, z + s, bottom - .1, top, self.m.trim)
            if block:
                solid(x - s, x + s, z - s, z + s, bottom - .1, top)

    def beams(self, i, spots, *, along, length, size=.24, deep=.34):
        """Dầm ngang dưới sàn tầng i, tâm tại từng điểm."""
        h = self.h(i) - .28
        for x, z in spots:
            a, b = (length / 2, size / 2) if along == 'x' else (size / 2, length / 2)
            span(self.body, x - a, x + a, z - b, z + b, h - deep, h, self.m.trim)

    def tubes(self, i, spots, *, along='z', every=2, tint=None, power=11, reach=8.5, high=None):
        """Đèn tuýp hành lang. Cứ `every` máng thì một máng cấp ánh sáng thật."""
        h = (high or self.h(i + 1) - .29)
        for k, (x, z) in enumerate(spots):
            a, b = (.07, .62) if along == 'z' else (.62, .07)
            on = self.rng.random() > .16
            span(self.fine, x - a, x + a, z - b, z + b, h - .055, h, self.m.white)
            a, b = (.024, .58) if along == 'z' else (.58, .024)
            span(self.fine, x - a, x + a, z - b, z + b, h - .09, h - .055, self.m.tube if on else self.m.lamp_off)
            if on and k % every == 0:
                lamps.append([round(x, 2), round(h - .55, 2), round(z, 2), power, reach, tint or self.tint, 2])

    # ---------- Dãy phòng ----------

    def row(self, i, rect, hall, rooms, *, caps=(True, True), wall=None, door=1.5, high_out=False, building=None, floor_name=None):
        """Dãy phòng của một tầng. `rooms`: (từ, đến, mã, đầu bảng, loại) theo trục dài của dãy.

        `hall` là mặt có cửa. `đầu bảng`: 'lo' hoặc 'hi' (tường ngăn hai đầu), 'out' (tường ngoài).
        """
        m, h, outside = self.m, self.h(i), wall or self.walls
        self.leaf = door - .14
        x0, x1, z0, z1 = rect
        along_z = hall in 'EW'
        top = h + self.rise - .28
        inner, outer = Side(rect, hall), Side(rect, OPPOSITE[hall])
        to_u = {'S': lambda p: p - x0, 'N': lambda p: x1 - p, 'E': lambda p: z1 - p, 'W': lambda p: p - z0}
        near, far = [], []

        def opening(dest, side, a, b, h0, h1, kind):
            u = sorted((to_u[side.face](a), to_u[side.face](b)))
            dest.append((u[0], u[1], h + h0, h + h1, kind))

        def glazing(dest, side, a, b, pitch, wide, low, high):
            if b - a < 1.0:
                return
            n = max(1, round((b - a) / pitch))
            w = min(wide, (b - a) / n - .45)
            for k in range(n):
                c = a + (b - a) * (k + .5) / n
                opening(dest, side, c - w / 2, c + w / 2, low, high, self.glaze)

        head = self.transom[1] if self.transom else 2.38
        spots = []
        for lo, hi, code, front, kind in rooms:
            long = hi - lo
            if front == 'out':
                centre = lo + min(1.25, long * .26)
            else:
                centre = hi - 1.22 if (front == 'lo') != self.front_door else lo + 1.22
            spots.append(centre)
            opening(near, inner, centre - door / 2, centre + door / 2, 0, head, 'cua')
            if kind == 'wc':
                glazing(far, outer, lo + .4, hi - .4, 2.2, 1.1, 1.75, 2.45)
                continue
            for a, b in ((lo + .45, centre - door / 2 - .30), (centre + door / 2 + .30, hi - .45)):
                glazing(near, inner, a, b, *self.pane)
            if code in self.through:
                opening(far, outer, centre - door / 2, centre + door / 2, 0, head, 'cua')
                for a, b in ((lo + .45, centre - door / 2 - .30), (centre + door / 2 + .30, hi - .45)):
                    glazing(far, outer, a, b, *self.outpane)
            elif front == 'out':
                glazing(far, outer, lo + .3, hi - .3, long, 1.6, 2.72, 3.12)
            elif self.bays:
                for a, b, low, high in self.bays(lo, hi):
                    opening(far, outer, a, b, low, high, 'kinh')
            elif high_out:
                glazing(far, outer, lo + .45, hi - .45, 3.2, 2.5, 1.55, 2.45)
            else:
                glazing(far, outer, lo + .45, hi - .45, *self.outpane)
        openwall(self.body, m, inner, top, near, outside, m.wall, thick=.2, base=h, tall=(h, top), frame=self.frame)
        openwall(self.body, m, outer, top, far, self.back or outside, m.wall, thick=.2, base=h, tall=(h, top), frame=self.frame)
        if self.transom:
            for side, found in ((inner, near), (outer, far)):
                for u0, u1, _, _, kind in found:
                    if kind == 'cua':
                        self.fanlight(side, u0, u1, h)
        span(self.body, x0, x1, z0, z1, (h - .30) if i else self.under, h - .04, m.trim)
        box = lambda a, b: (x0 + .2, x1 - .2, a, b) if along_z else (a, b, z0 + .2, z1 - .2)
        cuts = [rooms[0][0]] + [r[1] for r in rooms]
        for k, p in enumerate(cuts):
            first, last = k == 0, k == len(cuts) - 1
            if first or last:
                a, b = (p, p + .24) if first else (p - .24, p)
                mid = (a + b) / 2
                face, back = ((a, mid), (mid, b)) if first else ((mid, b), (a, mid))
                span(self.body, *box(*back), h, top, m.wall)
                span(self.body, *box(*face), h, top, (self.capwall or outside) if caps[0 if first else 1] else m.wall)
            else:
                a, b = p - .08, p + .08
                span(self.body, *box(a, b), h, top, m.wall)
            solid(*box(a, b), h, top)
        for (lo, hi, code, front, kind), centre in zip(rooms, spots):
            a = lo + (.24 if lo == cuts[0] else .08)
            b = hi - (.24 if hi == cuts[-1] else .08)
            facing = OPPOSITE[hall] if front == 'out' else {True: {'lo': 'N', 'hi': 'S'}, False: {'lo': 'W', 'hi': 'E'}}[along_z][front]
            room = Room(self.group, m, f'{self.key}-{i}-{self.count // 2}', box(a, b), h, self.clear, facing)
            self.count += 1
            self._fill(room, hall, centre, code, kind, i, building, floor_name)
            if code in self.boards:
                for side in (inner, outer) if code in self.through else (inner,):
                    u = to_u[side.face](centre)
                    wide = 1.02 * min(1, door / 1.5)
                    if not self.transom:  # biển khoa ở trên, mã phòng ngay dưới, sát khung cửa
                        signs.board(self.fine, side, u, .05, h + 2.88, self.boards[code], width=wide, back=m.white)
                        side.box(self.fine, u - .30, u + .30, 0, .03, h + 2.47, h + 2.66, m.doorplate)
                        lettering(self.group, code, side, u, .034, h + 2.565, .50, .12, self.kit.letter, self.kit.bold)['room'] = room.batch
                        continue
                    signs.board(self.fine, side, u - .12, .07, h + sum(self.transom) / 2, self.boards[code], width=wide, back=m.white)
                    side.box(self.fine, u + wide / 2 - .08, u + wide / 2 + .34, .02, .05, h + self.transom[0] - .10, h + self.transom[0] + .08, m.doorplate)
                    plate = lettering(self.group, code, side, u + wide / 2 + .13, .056, h + self.transom[0] - .01, .38, .11, self.kit.letter, self.kit.bold)
                    plate['room'] = room.batch
            elif code:
                u = to_u[hall](centre)
                inner.box(self.fine, u - .34, u + .34, 0, .03, h + 2.50, h + 2.72, m.doorplate)
                plate = lettering(self.group, code, inner, u, .034, h + 2.61, .56, .13, self.kit.letter, self.kit.bold)
                plate['room'] = room.batch
                if code in self.titles:
                    inner.box(self.fine, u - .62, u + .62, 0, .03, h + 2.75, h + 2.95, m.doorplate)
                    lettering(self.group, self.titles[code], inner, u, .034, h + 2.85, 1.14, .10, self.kit.letter, self.kit.bold)['room'] = room.batch
            room.done()

    def _fill(self, room, hall, centre, code, kind, i, building, floor_name):
        m = room.m
        face = 'FRBL'[('NESW'.index(hall) - 'NESW'.index(room.front)) % 4]
        x, z = ((room.x1 if hall == 'E' else room.x0), centre) if hall in 'EW' else (centre, (room.z1 if hall == 'S' else room.z0))
        u, v = {'N': (x - room.x0, z - room.z0), 'S': (room.x1 - x, room.z1 - z), 'E': (z - room.z0, room.x1 - x), 'W': (room.z1 - z, x - room.x0)}[room.front]
        s = {'F': u, 'R': v, 'B': room.W - u, 'L': room.D - v}[face]
        lit = self.rng.random() < self.lit or code in self.bright
        if kind == 'wc':
            toilet(room, face, s, lit)
        elif kind == 'van-phong':
            office(room, face, s, lit)
        elif code in self.makers:
            self.makers[code](room, face, s, lit)
        elif kind == 'giao-dich':
            service(room, face, s, lit, self.titles.get(code, code))
        else:
            classroom(room, lit=lit, door=(u, v), logo_left=face != 'L', last=room.D - 2.3 if face == 'B' else None, messy=self.rng.choice((.06, .12, .22)))
        leaf = self.leafdoor or glassdoor
        leaf(room, face, s, self.leaf if kind != 'wc' else min(1.2, self.leaf))
        if code in self.through:
            other, t = {'R': 'L', 'L': 'R', 'F': 'B', 'B': 'F'}[face], (room.D if face in 'LR' else room.W) - s
            leaf(room, other, t, self.leaf)
            wall = Wall(room, other)
            passes.append([[round(q[0], 3), room.floor_at, round(q[1], 3)] for q in (wall.at(t, -1.0), wall.at(t, 0), wall.at(t, 1.0))])
        side = Side((room.x0, room.x1, room.z0, room.z1), hall)
        across = {'S': x - room.x0, 'N': room.x1 - x, 'E': room.z1 - z, 'W': z - room.z0}[hall]
        passes.append([[round(q[0], 3), room.floor_at, round(q[1], 3)] for q in (side.at(across, .95), side.at(across, 0), side.at(across, -1.05))])
        inside = {'R': (room.W - 1.05, v), 'L': (1.05, v), 'B': (u, room.D - 1.05), 'F': (u, 1.05)}[face]
        if code:
            turn = math.atan2(inside[0] - room.W / 2, inside[1]) if face != 'F' else math.pi
            px, pz = room.at(*inside)
            classes.append([code, kind or 'lop', building or self.title, i if floor_name is None else floor_name,
                            round(px, 2), round(room.floor_at + 1.69, 2), round(pz, 2), round(room.yaw + turn, 3), -.07, int(lit), self.titles.get(code, '')])

    def fanlight(self, side, u0, u1, h):
        """Ô thoáng kính có song ngang phía trên cửa đi."""
        low, high = h + self.transom[0], h + self.transom[1]
        frame = self.frame or self.kit.frame
        side.box(self.body, u0, u1, -.104, -.096, low, high, self.m.glass)
        side.box(self.body, u0, u1, -.15, -.05, low - .03, low + .03, frame)
        side.box(self.body, (u0 + u1) / 2 - .025, (u0 + u1) / 2 + .025, -.13, -.07, low, high, frame)
        for k in range(1, 4):
            y = low + (high - low) * k / 4
            side.box(self.body, u0, u1, -.085, -.070, y - .008, y + .008, frame)

    # ---------- Cầu thang ----------

    def flight(self, side, u0, u1, va, vb, ha, hb, mat, *, n=None):
        """Một vế thang: bậc nhìn thấy được và mặt dốc để bước lên."""
        n = n or max(3, round(abs(hb - ha) / .165))
        rise = (hb - ha) / n
        for k in range(n):
            v0, v1 = va + (vb - va) * k / n, va + (vb - va) * (k + 1) / n
            step = ha + rise * (k + 1)
            side.box(self.body, u0, u1, v0, v1, step - rise - .16, step, mat)
            side.box(self.body, u0, u1, v0, v0 + (.04 if vb > va else -.04), step - .03, step + .004, self.m.trim)
        (xa, za), (xb, zb) = side.at(u0, va), side.at(u1, vb)
        if side.face in 'EW':
            level(min(xa, xb), max(xa, xb), min(za, zb), max(za, zb), *((ha, hb) if xa < xb else (hb, ha)), across=True)
        else:
            level(min(xa, xb), max(xa, xb), min(za, zb), max(za, zb), *((ha, hb) if za > zb else (hb, ha)))

    def handrail(self, side, u, va, vb, ha, hb, *, bars=True):
        point = lambda t, up: (lambda p: (p[0], -p[1], ha + (hb - ha) * t + up))(side.at(u, va + (vb - va) * t))
        self.fine.tube([point(0, .94), point(1, .94)], .032, self.m.redrail, 6)
        self.fine.tube([point(0, .16), point(1, .16)], .016, self.m.bar, 4)
        n = max(2, round(abs(vb - va) / (.22 if bars else 1.0)))
        for k in range(n + 1):
            self.fine.tube([point(k / n, .02), point(k / n, .94)], .013, self.m.bar, 4)

    def ustair(self, i, rect, face, *, up='L', sides=('rail', 'rail', 'rail'), cap=False, mat=None):
        """Thang hai vế từ tầng i lên i + 1 trong ô `rect`; bước vào và ra ở mặt `face`.

        `sides`: kiểu chắn bên trái, bên phải, phía chiếu nghỉ: 'rail', 'wall' hoặc None.
        """
        side = Side(rect, face)
        W = side.length
        L = (rect[3] - rect[2]) if face in 'NS' else (rect[1] - rect[0])
        gap = .16
        w = (W - gap) / 2
        land = max(1.25, min(w, 1.7))
        run = L - land
        h0, h1 = self.h(i), self.h(i + 1)
        mid = (h0 + h1) / 2
        mat = mat or self.m.curbstone
        first, second = ((0, w), (W - w, W)) if up == 'L' else ((W - w, W), (0, w))
        self.flight(side, *first, 0, -run, h0, mid, mat)
        self.flight(side, *second, -run, 0, mid, h1, mat)
        side.box(self.body, 0, W, -L, -run, mid - .20, mid, mat)
        (xa, za), (xb, zb) = side.at(0, -L), side.at(W, -run)
        level(min(xa, xb), max(xa, xb), min(za, zb), max(za, zb), mid)
        a, b = sum(first) / 2, sum(second) / 2
        line = ((a, .9, h0), (a, 0, h0), (a, -run, mid), (a, -run - land / 2, mid), (b, -run - land / 2, mid), (b, -run, mid), (b, 0, h1), (b, .9, h1))
        passes.append([[round(side.at(u, v)[0], 3), round(h, 3), round(side.at(u, v)[1], 3)] for u, v, h in line])
        side.block(.1, W - .1, -L, -run, h0 + .45, mid - .2)  # gầm chiếu nghỉ thấp, không chui vào; chừa đầu người đi ở vế dưới
        side.block(w, W - w, -run, 0, h0, h1 + 1.0)
        for (a, b), (ha, hb), (va, vb) in ((first, (h0, mid), (0, -run)), (second, (mid, h1), (-run, 0))):
            inner_u = b if a == 0 else a
            self.handrail(side, inner_u + (.05 if a == 0 else -.05), va, vb, ha, hb)
            outer_u = 0 if a == 0 else W
            if sides[0 if a == 0 else 1] == 'rail':
                self.handrail(side, outer_u + (.05 if a == 0 else -.05), va, vb, ha, hb)
        for index, (a, b, c, d) in enumerate(((-.05, .05, -L, 0), (W - .05, W + .05, -L, 0), (0, W, -L - .05, -L + .05))):
            if sides[index]:
                side.block(a, b, c, d, h0, h1 + 1.0)
        if sides[2] == 'rail':
            p, q = side.at(0, -L + .05), side.at(W, -L + .05)
            self.rail(mid, *p, *q, block=False)
        if cap:
            p, q = side.at(first[0], 0), side.at(first[1], 0)
            self.fascia(i + 1, *p, *q, up=.12)
            self.rail(h1, *p, *q)


# ---------- Phòng phụ ----------

def toilet(room, face, s, lit):
    """Nhà vệ sinh theo ảnh 30/11/2026 172238–172245: gạch đỏ nâu, tường men trắng viền nâu, vách ngăn vân gỗ."""
    m, W, D, rng = room.m, room.W, room.D, room.rng
    room.ground(m.cotto)
    room.top(m.ceiling)
    for f in 'FBLR':
        length = Wall(room, f).length
        for a, b in (((0, s - .72), (s + .72, length)) if f == face else ((0, length),)):
            for h0, h1, mat in ((0, .30, m.brownband), (.30, 1.62, m.walltile), (1.62, 2.02, m.brownband)):
                room.on(f, a, b, h0, h1, 0, .014, mat)
    door_u, door_v = Wall(room, face).uv(s, 0)
    left = door_u > W / 2 if face in 'FB' else face == 'R'  # dãy buồng nằm xa cửa
    far, sign = (0.0, 1) if left else (W, -1)
    trim = m.chrome

    def stalls(edge, turn, v0, count):
        """Dãy buồng vách gỗ: cánh cửa hé, khung nhôm, chân cao khỏi sàn."""
        for k in range(count + 1):
            v = v0 + k * 1.02
            room.b(edge, edge + turn * 1.34, v - .016, v + .016, .12, 1.98, m.stall, True)
            room.b(edge + turn * 1.30, edge + turn * 1.38, v - .035, v + .035, 0, 2.02, trim)
            if k == count:
                break
            room.b(edge + turn * .06, edge + turn * .64, v + .33, v + .70, .02, .40, m.white)
            room.b(edge + turn * .02, edge + turn * .22, v + .31, v + .72, .40, .78, m.white)
            room.b(edge + turn * .012, edge + turn * .05, v + .84, v + .96, .75, .92, m.black)
            a = rng.choice((.04, .04, .35, .9, 1.25))
            p, q = edge + turn * 1.34, v + .06
            room.poly([(p, q, .14), (p + turn * .88 * math.sin(a), q + .88 * math.cos(a), .14), (p + turn * .88 * math.sin(a), q + .88 * math.cos(a), 1.96), (p, q, 1.96)], m.stall)
        room.b(edge + turn * 1.31, edge + turn * 1.37, v0, v0 + count * 1.02, 1.98, 2.04, trim)

    count = max(2, int((D - 2.6) / 1.02))
    stalls(far, sign, .25, count)
    end = .25 + count * 1.02
    if W > 4.6:  # tường lửng giữa phòng, bồn tiểu hai mặt
        mid = far + sign * 2.75
        room.b(mid - .10, mid + .10, .02, end - .9, 0, 1.72, m.walltile, True)
        room.b(mid - .105, mid + .105, .01, end - .89, 1.72, 2.06, m.brownband)
        room.b(mid - .105, mid + .105, .01, end - .89, 0, .28, m.brownband)
        for turn in (-1, 1):
            for k in range(int((end - 1.5) / .85)):
                v = .70 + k * .85
                room.b(mid + turn * .10, mid + turn * .42, v - .18, v + .18, .42, .72, m.white, True)
                room.b(mid + turn * .10, mid + turn * .24, v - .18, v + .18, .72, 1.12, m.white)
                room.t([(mid + turn * .15, v, 1.12), (mid + turn * .15, v, 1.34)], .014, m.chrome, 6)
        room.t([(mid + sign * .02, end - 1.25, 1.42), (mid + sign * .02, end - .86, 1.42)], .15, m.black, 14)  # hộp giấy
        room.t([(mid, end - .55, 0), (mid, end - .55, .36)], [.13, .18], m.azure, 12)
    # Bàn đá có ba chậu rửa và gương, trên tường đối diện dãy buồng.
    basin = 'R' if left else 'L'
    wall = Wall(room, basin)
    a, b = (wall.length - end, wall.length - .5) if basin == 'L' else (.5, end)
    if basin == face:
        a, b = (s + 1.0, wall.length - .3) if s < wall.length / 2 else (.3, s - 1.0)
    b = min(b, a + 2.7)
    if b - a > 1.2:
        room.on(basin, a, b, .76, .82, .014, .52, m.granite, True)
        n = max(1, int((b - a) / .85))
        for k in range(n):
            c = a + (b - a) * (k + .5) / n
            for h, r in ((.82, .16), (.88, .21), (.94, .225)):
                u, v = wall.uv(c, .28)
                room.t([(u, v, h), (u, v, h + .06)], r, m.white, 16)
            u, v = wall.uv(c, .28)
            room.t([(u, v, 1.0), (u, v, 1.004)], .17, m.pale, 14)
            room.on(basin, c - .015, c + .015, .82, 1.12, .05, .08, m.chrome)
            room.on(basin, c - .015, c + .015, 1.09, 1.12, .08, .20, m.chrome)
            room.on(basin, c - .27, c + .27, 1.22, 1.98, .014, .03, m.steel)
    for v in (D * .28, D * .7):  # máng đèn tuýp trên trần thả
        room.tubes([(W / 2, v)], lit, along='u')
    if lit:
        room.lamp(W / 2, D / 2, 11, 8)


def office(room, face, s, lit):
    """Phòng giáo viên: bàn máy tính theo hàng, tủ hồ sơ, bàn tròn tiếp khách."""
    m, W, D, rng = room.m, room.W, room.D, room.rng
    room.ground(m.tile)
    room.top(m.ceiling)
    room.panels(1 if W < 4.5 else 2, max(2, round(D / 2.6)), lit)
    door_u, door_v = Wall(room, face).uv(s, 0)
    left = door_u < W / 2
    if W < 4.5:  # phòng hẹp: bàn sát một bên, lối đi thẳng từ cửa
        edge, side = (W - .70, 1) if left else (.70, -1)
        rows = [1.15 + k * 1.75 for k in range(max(1, int((D - 3.3) / 1.75)))]
        for v in rows:
            room.put('ban-may', edge, v)
            room.put('ghe-luoi', edge + rng.uniform(-.12, .12), v + .62, rng.uniform(-.5, .5))
        room.put('tu-go', (.28 if left else W - .28), 1.3, (-1 if left else 1) * math.pi / 2)
        room.put('ban-tron', edge - side * .1, D - 1.25)
        for a in (.4, 3.6):
            room.put('ghe-nhua', edge - side * .1 + .66 * math.cos(a), D - 1.25 + .66 * math.sin(a), a)
        room.put('chau-cay', .32 if left else W - .32, 2.75)
    else:
        room.put('ban-hop', W / 2, D / 2 - .6)
        for k in range(3):
            for sgn in (-1, 1):
                room.put('ghe-tua', W / 2 - .8 + k * .8, D / 2 - .6 + sgn * .95, 0 if sgn > 0 else math.pi)
        for a in (.8, 1.9):
            room.put('tu-kinh', a, .32, math.pi)
        room.put('ban-lanh-dao', W - 1.2, .85, math.pi)
        room.put('ghe-tua', W - 1.2, .50, math.pi)
        room.put('chau-cay', .4, D - .5 if face != 'B' or not left else .8)
    room.splitac('F', W * .5)
    room.poster('R' if left else 'L', D * .45, 1.65, .9, .6, seed=int(D * 10))
    if lit:
        room.lamp(W / 2, D * .45, 13, 9)


def service(room, face, s, lit, title):
    """Phòng giao dịch một cửa: quầy kính, ghế chờ, bàn làm việc phía sau."""
    m, W, D, rng = room.m, room.W, room.D, room.rng
    room.ground(m.tile)
    room.top(m.ceiling)
    room.panels(2, 3, lit)
    counter = D - (3.5 if D > 7 else 3.0)
    door_u = Wall(room, face).uv(s, 0)[0]
    gap = .95  # lối nhân viên ở phía không có cửa
    a, b = (0, W - gap) if door_u > W / 2 else (gap, W)
    a, b = (b - W + gap, b) if a else (a, b)
    room.b(a, b, counter - .30, counter + .30, 0, .98, m.white, True)
    room.b(a, b, counter - .36, counter + .38, .98, 1.03, m.granite)
    room.b(a, b, counter + .30, counter + .315, .12, .80, m.azure)
    room.poly([(a, counter, 1.18), (b, counter, 1.18), (b, counter, 1.98), (a, counter, 1.98)], m.glass)
    n = max(2, round((b - a) / 1.45))
    for k in range(n + 1):
        u = a + (b - a) * k / n
        room.b(u - .018, u + .018, counter - .018, counter + .018, 1.03, 2.0, m.chrome)
    for k in range(n):
        u = a + (b - a) * (k + .5) / n
        room.put('ghe-luoi', u, counter - .85, math.pi + rng.uniform(-.4, .4))
        room.b(u - .26, u + .26, counter - .16, counter - .13, 1.08, 1.42, m.black)
        room.b(u - .11, u + .11, counter + .02, counter + .04, 1.80, 1.92, m.azure)
        room.text(str(k + 1), 'F', u, 1.86, .1, .08, m.white, counter + .05)
    for v in (1.0, 2.5) if D > 7 else (.95,):
        for u in (W * .30, W * .70):
            room.put('ban-may', u, v)
            room.put('ghe-luoi', u + rng.uniform(-.1, .1), v + .62, rng.uniform(-.5, .5))
    room.put('tu-go', 1.1, .28, math.pi)
    room.put('tu-go', W - 1.1, .28, math.pi)
    room.on('F', W * .08, W * .92, 2.12, 2.52, 0, .03, m.azure)
    room.text(title, 'F', W / 2, 2.32, W * .80, .20, m.white, .045)
    side = 'L' if door_u > W / 2 else 'R'
    u = .45 if side == 'L' else W - .45
    room.put('ghe-cho', u, D - 1.55, -math.pi / 2 if side == 'L' else math.pi / 2, block=False)
    room.block(u - .3, u + .3, D - 2.6, D - .5, 0, .9)
    room.poster(side, D * .5 if side == 'R' else D * .5, 1.7, 1.2, .8, seed=3)
    room.splitac('F', W * .82, 2.56)
    if lit:
        room.lamp(W / 2, D * .35, 13, 9)
        room.lamp(W / 2, D - 1.7, 10, 7)
