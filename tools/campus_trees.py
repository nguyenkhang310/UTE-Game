"""Tách cây khỏi nhà: dò mọi cây trong khuôn viên đang đâm vào tường, mái, hành lang rồi dời, thu nhỏ hoặc bỏ.

Chạy sau cùng, khi các phần khác đã dựng xong (mỗi lần dựng lại một phần thì chạy lại bước này):

    $B -b --python-exit-code 1 -P tools/campus_trees.py             # sửa vị trí cây trong maps/khuon-vien/*.json
    $B -b --python-exit-code 1 -P tools/campus_trees.py -- --check  # chỉ báo cáo, còn cây dính nhà thì lỗi

Khối nhà lấy từ chính lưới trong các file GLB: chia không gian thành ô 0,5 × 0,5 × 0,5 m, ô nào có tường, mái,
sàn thì đánh dấu. Một điểm của tán hoặc thân cây bị tính là dính nhà khi rơi vào ô đó, hoặc nằm giữa sàn và mái.
"""
import json
import math
import re
import sys
import tempfile
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'maps/khuon-vien'
PARTS = ['nen', 'trung-tam', 'mat-tien', 'khu-a', 'khu-f', 'khu-b', 'khu-e', 'noi-that', 'ham', 'quan', 'khu-bc', 'vien-ngon-ngu', 'co-khi']
TREES = ['dau', 'bang', 'su', 'cau', 'hoangnam', 'phuong', 'lieu', 'thong', 'da']  # chậu cảnh trong sân có mái không tính
SHRUBS = ['bui', 'bui-tron', 'chuoi-canh']  # sát chân tường là bình thường, chỉ sửa khi lún hẳn vào nhà
GREEN = re.compile(r'(?i)\blá\b|leaves|hoa giấy|^cỏ|tán|vỏ cây|thân cây|bark|hàng rào xanh|bụi')
CELL = .5
X0, X1, Z0, Z1, TOP = -300.0, 262.0, -402.0, 112.0, 62.0
SHAPE = (int((X1 - X0) / CELL), int((Z1 - Z0) / CELL), int(TOP / CELL))


def triangles(ob):
    """Tam giác của một vật, tọa độ game (x, z, cao); bỏ vật liệu cây lá."""
    mesh = ob.data
    mesh.calc_loop_triangles()
    count = len(mesh.loop_triangles)
    if not count:
        return np.zeros((0, 3, 3), np.float32)
    points = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get('co', points)
    m = np.array(ob.matrix_world, np.float32)
    points = points.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    corner = np.empty(count * 3, np.int32)
    mesh.loop_triangles.foreach_get('vertices', corner)
    slot = np.empty(count, np.int32)
    mesh.loop_triangles.foreach_get('material_index', slot)
    leafy = np.array([bool(mat and GREEN.search(mat.name)) for mat in mesh.materials] or [False])
    tri = points[corner.reshape(-1, 3)]
    tri = tri[~leafy[np.clip(slot, 0, len(leafy) - 1)]]
    return np.stack([tri[..., 0], -tri[..., 1], tri[..., 2]], -1)


def load(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(OUT / f'{name}.glb'))
    return [ob for ob in bpy.data.objects if ob not in before and ob.type == 'MESH']


def mark(grid, tri):
    """Rải điểm kín từng tam giác rồi bật các ô chứa điểm."""
    tri = tri[tri[..., 2].max(1) > .28]
    edge = np.linalg.norm(tri - tri[:, [1, 2, 0]], axis=2).max(1)
    steps = np.clip(np.ceil(edge / (CELL * .8)).astype(int), 1, 400)
    for n in np.unique(steps):
        part = tri[steps == n]
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing='ij')
        keep = i + j <= n
        a, b = i[keep] / n, j[keep] / n
        weights = np.stack([1 - a - b, a, b], 0).astype(np.float32)
        for start in range(0, len(part), max(1, 400000 // len(a))):
            q = np.einsum('tkc,kw->twc', part[start:start + max(1, 400000 // len(a))], weights).reshape(-1, 3)
            put(grid, q)


def cells(q):
    index = np.stack([(q[..., 0] - X0) / CELL, (q[..., 1] - Z0) / CELL, q[..., 2] / CELL], -1).astype(np.int32)
    return np.clip(index, 0, np.array(SHAPE) - 1)


def put(grid, q):
    q = q[(q[:, 2] > .28) & (q[:, 2] < TOP)]
    k = cells(q)
    grid[k[:, 0], k[:, 1], k[:, 2]] = True


class Town:
    """Khối đặc của mọi tòa nhà."""
    def __init__(self, names):
        self.grid = np.zeros(SHAPE, bool)
        for name in names:
            stamp = (OUT / f'{name}.glb').stat().st_mtime_ns
            cache = Path(tempfile.gettempdir()) / f'ute-nha-{name}.npz'  # phần không đổi thì khỏi đọc lại lưới
            if cache.exists():
                kept = np.load(cache)
                if int(kept['stamp']) == stamp:
                    self.grid.reshape(-1)[kept['cells']] = True
                    continue
            own = np.zeros(SHAPE, bool)
            found = load(name)
            for ob in found:
                mark(own, triangles(ob))
            for ob in found:
                bpy.data.objects.remove(ob, do_unlink=True)
            np.savez(cache, stamp=stamp, cells=np.flatnonzero(own))
            self.grid |= own
        tall = self.grid[:, :, int(2.6 / CELL):].any(2)
        # Bỏ cột đèn, dây điện, song mảnh: mảng nhà phải rộng ít nhất 1,5 m.
        core = tall.copy()
        for axis in (0, 1):
            for step in (-1, 1):
                core &= np.roll(tall, step, axis)
        wide = core.copy()
        for axis in (0, 1):
            wide |= np.roll(core, 1, axis) | np.roll(core, -1, axis) | np.roll(wide, 1, axis) | np.roll(wide, -1, axis)
        self.house = wide & tall
        self.grid &= self.house[:, :, None]
        level = np.arange(SHAPE[2])
        self.high = np.where(self.house, (self.grid * level).max(2), -1)
        self.low = np.where(self.house, np.where(self.grid, level, SHAPE[2]).min(2), SHAPE[2])

    def touch(self, q, shrub=False):
        """Đánh dấu điểm dính nhà; `q` có dạng (..., 3). Bụi trồng trong bồn dưới mái đua thì không tính là dính."""
        k = cells(q)
        i, j, h = k[..., 0], k[..., 1], k[..., 2]
        if shrub:
            return self.grid[i, j, h] & (q[..., 2] > .9)
        return self.grid[i, j, h] | ((h < self.high[i, j]) & (h > self.low[i, j]))


def crowns():
    """Điểm mẫu trên lưới gần của từng loại cây."""
    rng = np.random.default_rng(4)
    points = {}
    for ob in load('mau'):
        kind = ob.get('proto')
        if kind in TREES + SHRUBS and ob.get('lod') != 'far':
            q = np.empty(len(ob.data.vertices) * 3, np.float32)
            ob.data.vertices.foreach_get('co', q)
            m = np.array(ob.matrix_world, np.float32)
            q = q.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
            points.setdefault(kind, []).append(np.stack([q[:, 0], -q[:, 1], q[:, 2]], 1))
    out = {}
    for kind, found in points.items():
        q = np.concatenate(found)
        out[kind] = q[rng.permutation(len(q))[:900]]
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    return out


def main(check):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    shapes = crowns()
    names = [name for name in PARTS if (OUT / f'{name}.glb').exists()]
    town = Town(names)
    data = {name: json.loads((OUT / f'{name}.json').read_text(encoding='utf8')) for name in names}
    paved = np.array([box for d in data.values() for box in d.get('paved', [])] or np.zeros((0, 4)))
    solids = np.array([box[:4] for d in data.values() for box in d['colliders'] if box[4] < 1.6 and box[5] > .3 and (box[1] - box[0]) * (box[3] - box[2]) < 4e4])
    lines = np.array([point for d in data.values() for line in d.get('passes', []) for point in line if point[1] < 1.6] or np.zeros((0, 3)))
    spots = [(name, kind, spot) for name in names for kind in TREES + SHRUBS for spot in data[name].get('props', {}).get(kind, [])]
    places = np.array([spot[:2] for _, _, spot in spots])

    def blades(kind, yaw, scale):
        q = shapes[kind] * scale
        c, s = math.cos(yaw), math.sin(yaw)
        return np.stack([q[:, 0] * c + q[:, 1] * s, -q[:, 0] * s + q[:, 1] * c, q[:, 2]], 1)

    moved, shrunk, gone, left = 0, 0, [], []
    for index, (name, kind, spot) in enumerate(spots):
        x, z, yaw, scale, *rise = spot
        lift = np.array([0, 0, rise[0] if rise else 0], np.float32)
        limit = .004 if kind in TREES else .2
        base = blades(kind, yaw, scale) + lift
        shrub = kind in SHRUBS
        share = town.touch(base + np.array([x, z, 0]), shrub).mean()
        if share <= limit:
            continue
        if check:
            left.append((name, kind, x, z, round(float(share), 3)))
            continue
        # Hộp va chạm của gốc cây đi theo cây.
        trunk = next((box for box in data[name]['colliders'] if box[1] - box[0] < 1.6 and abs((box[0] + box[1]) / 2 - x) < .2 and abs((box[2] + box[3]) / 2 - z) < .2), None)
        others = np.delete(places, index, 0)
        near = others[np.hypot(others[:, 0] - x, others[:, 1] - z) < 12]
        on = lambda boxes, a, b, pad: len(boxes) and ((boxes[:, 0] - pad < a) & (boxes[:, 1] + pad > a) & (boxes[:, 2] - pad < b) & (boxes[:, 3] + pad > b)).any()
        stands = on(paved, x, z, 0)
        walls = solids if trunk is None else solids[(np.abs((solids[:, 0] + solids[:, 1]) / 2 - x) > .2) | (np.abs((solids[:, 2] + solids[:, 3]) / 2 - z) > .2)]
        best = None
        for shrink in (1, .88, .76, .64, .54):
            q = base * shrink if not rise else blades(kind, yaw, scale * shrink) + lift
            for radius in np.arange(0, 7.3, .6):
                cost = radius + (1 - shrink) * 9
                if best and cost >= best[0]:
                    break
                for turn in range(1 if radius == 0 else 16):
                    a, b = x + radius * math.cos(turn * math.tau / 16), z + radius * math.sin(turn * math.tau / 16)
                    if radius and (on(paved, a, b, .4) and not stands or on(walls, a, b, .45)
                                   or len(near) and np.hypot(near[:, 0] - a, near[:, 1] - b).min() < (2.4 if kind in TREES else 1.0)
                                   or len(lines) and np.hypot(lines[:, 0] - a, lines[:, 2] - b).min() < 1.1):
                        continue
                    if town.touch(q + np.array([a, b, 0]), shrub).mean() <= limit * .75:
                        best = (cost, a, b, shrink)
                        break
        if best is None:
            gone.append((name, kind, x, z))
            data[name]['props'][kind].remove(spot)
            if trunk:
                data[name]['colliders'].remove(trunk)
            places[index] = (9e3, 9e3)
            continue
        _, a, b, shrink = best
        spot[0], spot[1], spot[3] = round(a, 2), round(b, 2), round(scale * shrink, 3)
        places[index] = (a, b)
        moved += a != x or b != z
        shrunk += shrink < 1
        if trunk:
            for k, d in enumerate((a - x, a - x, b - z, b - z)):
                trunk[k] = round(trunk[k] + d, 3)
    if check:
        for entry in left:
            print('dính nhà:', *entry)
        print(f'[cây] {len(spots)} cây và bụi, {len(left)} dính nhà')
        if left:
            raise SystemExit(1)
        return
    for name in names:
        (OUT / f'{name}.json').write_text(json.dumps(data[name], ensure_ascii=False, separators=(',', ':')), encoding='utf8')
    for entry in gone:
        print('bỏ:', *entry)
    print(f'[cây] {len(spots)} cây và bụi: dời {moved}, thu nhỏ {shrunk}, bỏ {len(gone)}')


if __name__ == '__main__':
    main('--check' in sys.argv)
