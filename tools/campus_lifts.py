"""Cửa thang máy và danh sách điểm dừng cho `src/campus/lifts.js`."""
import math

import campus_signs as signs
from campus_kit import emissive, lifts

YAW = {'N': 0.0, 'S': math.pi, 'E': -math.pi / 2, 'W': math.pi / 2}  # hướng bước ra khỏi cửa, theo góc nhìn của game
_paint = {}


def _digit():
    import bpy
    name = 'Số tầng thang máy'
    return bpy.data.materials.get(name) or emissive(name, (1.0, .42, .08), 1.6)


def gate(mesh, m, side, u, base, *, v=0.0, wide=1.0, sign=False):
    """Một cửa thang hai cánh inox trên mặt đứng `side`; trả về [x, sàn, z, hướng bước ra]."""
    a, b = u - wide / 2, u + wide / 2
    kit, tall = m.kit, 2.12
    for p, q, h0, h1 in ((a - .16, a, 0, tall + .16), (b, b + .16, 0, tall + .16), (a, b, tall, tall + .16)):
        side.box(mesh, p, q, v, v + .055, base + h0, base + h1, m.chrome)
    side.box(mesh, a, u - .005, v, v + .020, base + .01, base + tall, m.steel)
    side.box(mesh, u + .005, b, v, v + .020, base + .01, base + tall, m.steel)
    side.box(mesh, u - .005, u + .005, v, v + .012, base + .01, base + tall, m.black)
    side.box(mesh, a, b, v, v + .10, base, base + .012, m.chrome)
    side.box(mesh, u - .20, u + .20, v, v + .035, base + tall + .24, base + tall + .42, m.black)
    side.box(mesh, u - .035, u + .035, v + .035, v + .040, base + tall + .28, base + tall + .38, _digit())
    side.box(mesh, b + .26, b + .38, v, v + .02, base + .98, base + 1.24, m.chrome)
    for h in (1.06, 1.15):
        side.box(mesh, b + .295, b + .345, v + .02, v + .026, base + h, base + h + .05, _digit() if h < 1.1 else kit.steel)
    if sign:
        signs.board(mesh, side, u, v + .03, base + tall + .62, 'thang-may', width=.78, back=m.black)
    x, z = side.at(u, v)
    return [round(x, 3), round(base, 3), round(z, 3), round(YAW[side.face], 4)]


def shaft(name, stops):
    """`stops`: (nhãn nút, tên tầng, [cửa, …]) từ tầng thấp lên tầng cao."""
    lifts.append({'name': name, 'stops': [{'label': label, 'title': title, 'doors': doors} for label, title, doors in stops]})
