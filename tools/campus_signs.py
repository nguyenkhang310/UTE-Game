"""Dán biển hiệu từ hai tấm ảnh ghép `assets/bien-khoa.png`, `assets/bien-quan.png` (vẽ bằng tools/build_signs.py)."""
import json
from pathlib import Path

import bpy

from campus_mesh import surface

ROOT = Path(__file__).resolve().parent.parent
INDEX = json.loads((ROOT / 'assets/bien.json').read_text(encoding='utf8'))
_made = {}


def material(sheet, lit=False):
    """Vật liệu của một tấm ảnh ghép; `lit` là hộp đèn hoặc biển có đèn rọi, tự sáng ban đêm."""
    name = f'Biển hiệu {sheet}' + (' · sáng đèn' if lit else '')
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    file = f'bien-{sheet}.png'
    image = bpy.data.images.get(file) or bpy.data.images.load(str(ROOT / 'assets' / file))
    image.pack()
    mat = surface(name, (.8, .8, .8), .5, image=image, opacity=.99, double=True)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    texture, shader = nodes.get('Image Texture'), nodes.get('Principled BSDF')
    links.new(texture.outputs['Alpha'], shader.inputs['Alpha'])
    if lit:
        links.new(texture.outputs['Color'], shader.inputs['Emission Color'])
        shader.inputs['Emission Strength'].default_value = .62
    mat['leafCutout'] = True
    return mat


def ratio(key):
    return INDEX[key][5]


def quad(mesh, corners, key, lit=False, crop=(0, 1)):
    """Dán biển lên bốn góc (dưới trái, dưới phải, trên phải, trên trái) tọa độ Blender. `crop` lấy một đoạn theo chiều ngang."""
    sheet, a, b, c, d, _ = INDEX[key]
    a, c = a + (c - a) * crop[0], a + (c - a) * crop[1]
    mesh.add(corners, [(0, 1, 2, 3)], material(sheet, lit), uv=[((a, b), (c, b), (c, d), (a, d))])


def board(mesh, side, u, v, h, key, width=None, height=None, lit=False, back=None, frame=None):
    """Biển phẳng tâm (u, h) trên một mặt đứng `Side`. `back` là vật liệu hộp biển phía sau, `frame` là viền."""
    width = width or height * ratio(key)
    height = height or width / ratio(key)
    u0, u1, h0, h1 = u - width / 2, u + width / 2, h - height / 2, h + height / 2
    if back:
        side.box(mesh, u0, u1, min(0, v - .06), v - .004, h0, h1, back)
    if frame:
        t = .035
        for q in ((u0 - t, u1 + t, h0 - t, h0), (u0 - t, u1 + t, h1, h1 + t), (u0 - t, u0, h0, h1), (u1, u1 + t, h0, h1)):
            side.box(mesh, q[0], q[1], min(0, v - .06), v + .012, q[2], q[3], frame)
    points = [(*side.at(a, v), b) for a, b in ((u0, h0), (u1, h0), (u1, h1), (u0, h1))]
    quad(mesh, [(x, -z, y) for x, z, y in points], key, lit)


def room(place, face, s, h, key, width=None, height=None, lit=False, d=.02, frame=None):
    """Biển trên tường trong phòng; `s` là vị trí ngang, `d` là khoảng cách tới tường."""
    from campus_rooms import Wall
    width = width or height * ratio(key)
    height = height or width / ratio(key)
    if frame:
        place.on(face, s - width / 2 - .03, s + width / 2 + .03, h - height / 2 - .03, h + height / 2 + .03, 0, d - .004, frame)
    wall, corners = Wall(place, face), []
    for a, b in ((s - width / 2, h - height / 2), (s + width / 2, h - height / 2), (s + width / 2, h + height / 2), (s - width / 2, h + height / 2)):
        x, z = wall.at(a, d)
        corners.append((x, -z, place.floor_at + b))
    quad(place.mesh, corners, key, lit)


def strip(place, u0, u1, v, h, tall, key, face=1, lit=False):
    """Dải ảnh hàng hóa hoặc sách trên kệ dọc trục u, lặp cho đủ chiều dài, quay về phía `face`·v."""
    wide = tall * ratio(key)
    count = max(1, round(abs(u1 - u0) / wide))
    for k in range(count):
        a, b = u0 + (u1 - u0) * k / count, u0 + (u1 - u0) * (k + 1) / count
        ends = [(a, v), (b, v)] if face > 0 else [(b, v), (a, v)]
        (xa, za), (xb, zb) = (place.at(*p) for p in ends)
        f = place.floor_at + h
        quad(place.mesh, [(xa, -za, f), (xb, -zb, f), (xb, -zb, f + tall), (xa, -za, f + tall)], key, lit)
