"""Đưa một map đã dựng về hệ tọa độ khuôn viên chung và xuất bản nhẹ cho web.

  blender -b --python-exit-code 1 -P tools/campus_parts.py -- khu-e

Đọc GLB gốc (không sửa GLB hay .blend gốc), bỏ phần trùng theo layout.json, gộp lưới
theo ô 48 m và theo vật liệu, tạo hai mức chi tiết cho tán lá, bật đèn vài cửa sổ. Kết
quả: maps/khuon-vien/<khu>.glb (Draco) và <khu>.json (va chạm, sàn, đèn, điểm nhìn).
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
OUT = ROOT / 'maps' / 'khuon-vien'
CELL = 48.0
TALL = 99.0
LEAF_OBJECT = re.compile(r'tán lá|^Lá |^Tán lá|Tàu lá|Cỏ ngắn|Cỏ thấp|Lá chét|Lá thật|Lá thường')
LEAF_MATERIAL = re.compile(r'^(Lá xanh|Lá vườn|Lá hàng rào|Lá rụng|Leaves|Hoa giấy)')
GLASS = re.compile(r'^(Kính xanh tòa tháp|Kính lam|Kính phòng học|Khu A · Kính xanh xám)')
rng = np.random.default_rng(1102)


def matches(patterns, name):
    return any(re.search(p, name) for p in patterns)


def inside(boxes, x, z):
    hit = np.zeros(np.shape(x), dtype=bool)
    for x0, x1, z0, z1 in boxes:
        hit |= (x > x0) & (x < x1) & (z > z0) & (z < z1)
    return hit


def carve(p, normal, uv, boxes):
    """Khoét các hộp [x0, x1, y0, y1, h0, h1] (hệ trục Blender) khỏi lưới, cắt đúng mép hộp."""
    for box in boxes:
        lo, hi = np.array(box[0::2], np.float32), np.array(box[1::2], np.float32)
        near = (p.max(1) > lo + 1e-4).all(1) & (p.min(1) < hi - 1e-4).all(1)
        if not near.any():
            continue
        whole = near & ((p >= lo - 1e-4) & (p <= hi + 1e-4)).all((1, 2))
        extra = []
        for i in np.flatnonzero(near & ~whole):
            rest = [np.concatenate([p[i, k], normal[i, k], uv[i, k]]) for k in range(3)]
            for axis in range(3):
                for limit, sign in ((lo[axis], 1), (hi[axis], -1)):
                    if not rest:
                        break
                    keep, out = [], []
                    for a, b in zip(rest, rest[1:] + rest[:1]):
                        da, db = sign * (a[axis] - limit), sign * (b[axis] - limit)
                        (keep if da >= 0 else out).append(a)
                        if da * db < 0:
                            middle = a + (b - a) * (da / (da - db))
                            keep.append(middle)
                            out.append(middle)
                    if len(out) > 2:
                        extra += [(out[0], out[k], out[k + 1]) for k in range(1, len(out) - 1)]
                    rest = keep if len(keep) > 2 else []
        p, normal, uv = p[~near], normal[~near], uv[~near]
        if extra:
            q = np.array(extra, np.float32)
            p, normal, uv = np.concatenate([p, q[:, :, :3]]), np.concatenate([normal, q[:, :, 3:6]]), np.concatenate([uv, q[:, :, 6:]])
    return p, normal, uv


def open_walls(colliders, boxes):
    """Bỏ phần vật cản nằm trong hộp [x0, x1, z0, z1, h0, h1], giữ phần tường phía trên và phía dưới."""
    for x0, x1, z0, z1, h0, h1 in boxes:
        result = []
        for c in colliders:
            a, b = max(c[0], x0), min(c[1], x1)
            d, e = max(c[2], z0), min(c[3], z1)
            if a >= b or d >= e or c[5] <= h0 + .02 or c[4] >= h1:
                result.append(c)
                continue
            pieces = [[c[0], a, c[2], c[3], c[4], c[5]], [b, c[1], c[2], c[3], c[4], c[5]], [a, b, c[2], d, c[4], c[5]], [a, b, e, c[3], c[4], c[5]]]
            if c[5] > h1 + .3:
                pieces.append([a, b, d, e, h1, c[5]])
            if c[4] < h0 - .3:
                pieces.append([a, b, d, e, c[4], h0])
            result += [q for q in pieces if q[1] - q[0] > .02 and q[3] - q[2] > .02]
        colliders = result
    return colliders


def slim_text(ob, budget=3600):
    """Chữ nổi gốc có tới 90 nghìn tam giác. Hàn đỉnh rồi rút gọn giữ đường viền."""
    count = len(ob.data.polygons)
    if count <= budget:
        return
    weld = ob.modifiers.new('Hàn', 'WELD')
    weld.merge_threshold = .0004
    cut = ob.modifiers.new('Rút gọn', 'DECIMATE')
    cut.ratio = max(.03, budget / count)
    ob['flatNormals'] = True


def soup(ob, graph):
    mesh = ob.evaluated_get(graph).to_mesh()
    mesh.calc_loop_triangles()
    n = len(mesh.loop_triangles)
    if not n:
        return None
    co = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get('co', co)
    tri = np.empty(n * 3, np.int32)
    mesh.loop_triangles.foreach_get('vertices', tri)
    loops = np.empty(n * 3, np.int32)
    mesh.loop_triangles.foreach_get('loops', loops)
    slot = np.empty(n, np.int32)
    mesh.loop_triangles.foreach_get('material_index', slot)
    matrix = np.array(ob.matrix_world)
    p = (co.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3])[tri].reshape(n, 3, 3)
    if ob.get('flatNormals'):
        face = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        normal = np.repeat(face[:, None], 3, 1)
    else:
        raw = np.empty(len(mesh.loops) * 3, np.float32)
        mesh.corner_normals.foreach_get('vector', raw)
        normal = (raw.reshape(-1, 3) @ np.linalg.inv(matrix[:3, :3]))[loops].reshape(n, 3, 3)
    normal /= np.maximum(np.linalg.norm(normal, axis=2, keepdims=True), 1e-9)
    uv = np.zeros((n, 3, 2), np.float32)
    if mesh.uv_layers:
        raw = np.empty(len(mesh.loops) * 2, np.float32)
        mesh.uv_layers[0].uv.foreach_get('vector', raw)
        uv = raw.reshape(-1, 2)[loops].reshape(n, 3, 2)
    if np.linalg.det(matrix[:3, :3]) < 0:
        p, normal, uv = p[:, ::-1], normal[:, ::-1], uv[:, ::-1]
    materials = [s.material for s in ob.material_slots] or [None]
    ob.evaluated_get(graph).to_mesh_clear()
    return p, normal, uv, np.minimum(slot, len(materials) - 1), materials


def islands(p):
    """Nhãn từng mảnh rời (mỗi lá một mảnh) theo vị trí đỉnh trùng nhau."""
    _, key = np.unique(np.round(p.reshape(-1, 3) * 2000).astype(np.int64), axis=0, return_inverse=True)
    key = key.reshape(-1, 3)
    label = np.arange(len(p))
    for _ in range(12):
        low = np.full(key.max() + 1, len(p))
        for k in range(3):
            np.minimum.at(low, key[:, k], label)
        after = np.minimum(label, low[key].min(axis=1))
        if (after == label).all():
            break
        label = after
    return np.unique(label, return_inverse=True)[1].reshape(-1)


def thin(p, label, keep, grow):
    """Giữ một phần số lá, phóng to phần giữ lại để tán không bị thưa."""
    chosen = rng.random(label.max() + 1) < keep
    mask = chosen[label]
    label, p = label[mask], p[mask].copy()
    if not len(p):
        return mask, p
    size = np.bincount(label, minlength=len(chosen))
    centre = np.stack([np.bincount(label, p[:, :, k].mean(1), len(chosen)) for k in range(3)], 1)
    centre /= np.maximum(size, 1)[:, None]
    c = centre[label][:, None]
    return mask, c + (p - c) * grow


def principled(mat):
    return next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if mat and mat.node_tree else None


PALETTE = {}


def coloured(rough, metal, double, leaf):
    """Vật liệu chung dùng màu đỉnh, thay cho hàng chục vật liệu một màu."""
    key = (rough, metal, double, leaf)
    if key not in PALETTE:
        name = f"{'Lá' if leaf else 'Màu'} · nhám {rough:.2f}" + (' · kim loại' if metal else '') + (' · hai mặt' if double else '')
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        mat.use_backface_culling = not double
        node = principled(mat)
        node.inputs['Roughness'].default_value = rough
        node.inputs['Metallic'].default_value = metal
        attribute = mat.node_tree.nodes.new('ShaderNodeVertexColor')
        attribute.layer_name = 'Col'
        mat.node_tree.links.new(attribute.outputs['Color'], node.inputs['Base Color'])
        if leaf:
            mat['windLeaf'] = True
        PALETTE[key] = mat
    return PALETTE[key]


def glow(name, color, strength):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    node = principled(mat)
    node.inputs['Base Color'].default_value = (*(c * .35 for c in color), 1)
    node.inputs['Roughness'].default_value = .4
    node.inputs['Emission Color'].default_value = (*color, 1)
    node.inputs['Emission Strength'].default_value = strength
    mat['litWindow'] = True
    return mat


def describe(mat, overrides):
    """(vật liệu dùng khi xuất, màu đỉnh hoặc None)."""
    node = principled(mat)
    if node is None:
        return mat, None
    base = node.inputs['Base Color']
    emission = node.inputs['Emission Strength'].default_value > 0 and max(node.inputs['Emission Color'].default_value[:3]) > 0
    if base.is_linked or emission or node.inputs['Alpha'].is_linked or node.inputs['Alpha'].default_value < .995:
        return mat, None
    leaf = bool(LEAF_MATERIAL.search(mat.name))
    rough = min(.95, max(.2, round(node.inputs['Roughness'].default_value * 4) / 4))
    metal = .45 if node.inputs['Metallic'].default_value > .2 else 0
    color = overrides.get(mat.name, tuple(base.default_value[:3]))
    return coloured(rough, metal, leaf or not mat.use_backface_culling, leaf), color


def pane_centre(p, centre):
    """Tâm ô kính: hai tam giác liền nhau của cùng một tứ giác phải sáng hoặc tối cùng lúc."""
    result = centre.copy()
    if len(p) < 2:
        return result
    gap = np.abs(p[:-1, :, None] - p[1:, None]).max(-1) < 1e-3
    twin = gap.any(2).sum(1) >= 2
    i = 0
    while i < len(p) - 1:
        if twin[i]:
            result[i:i + 2] = (centre[i] + centre[i + 1]) / 2
            i += 1
        i += 1
    return result


def write_mesh(name, group, p, normal, uv, color, mat, **props):
    """Hàn các góc trùng vị trí, pháp tuyến và UV/màu để GLB dùng chung đỉnh."""
    n = len(p)
    extra = uv.reshape(-1, 2) if color is None else np.repeat(color, 3, 0)
    corner = np.concatenate([np.round(p.reshape(-1, 3) * 4000), np.round(normal.reshape(-1, 3) * 120),
                             np.round(extra * (4000 if color is None else 400))], 1).astype(np.int64)
    _, first, index = np.unique(corner, axis=0, return_index=True, return_inverse=True)
    # Tam giác nhỏ hơn bước làm tròn có hai góc trùng một đỉnh: Blender sập khi gặp mặt như vậy.
    index = index.reshape(-1, 3)
    solid = (index[:, 0] != index[:, 1]) & (index[:, 1] != index[:, 2]) & (index[:, 0] != index[:, 2])
    corners = np.repeat(solid, 3)
    index, extra, n = index[solid], extra[corners], int(solid.sum())
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(first))
    mesh.vertices.foreach_set('co', p.reshape(-1, 3)[first].reshape(-1).astype(np.float32))
    mesh.loops.add(n * 3)
    mesh.loops.foreach_set('vertex_index', index.reshape(-1).astype(np.int32))
    mesh.polygons.add(n)
    mesh.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
    mesh.materials.append(mat)
    if color is None:
        layer = mesh.uv_layers.new(name='UVMap')
        layer.uv.foreach_set('vector', extra.reshape(-1).astype(np.float32))
    else:
        layer = mesh.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
        rgba = np.ones((n * 3, 4), np.float32)
        rgba[:, :3] = extra
        layer.data.foreach_set('color', rgba.reshape(-1))
    mesh.update()
    mesh.normals_split_custom_set(normal.reshape(-1, 3)[first][index.reshape(-1)])
    ob = bpy.data.objects.new(name, mesh)
    group.objects.link(ob)
    for key, value in props.items():
        ob[key] = value
    return ob


def sample_floor(floors, x, z):
    for x0, x1, z0, z1, start, end, across in floors:
        if x0 <= x <= x1 and z0 <= z <= z1:
            t = (x - x0) / (x1 - x0) if across else (z1 - z) / (z1 - z0)
            return start + (end - start) * t
    return 0.0


def export(path, objects, quantise=16):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objects:
        ob.select_set(True)
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        scratch = Path(folder) / path.name
        bpy.ops.export_scene.gltf(
            filepath=str(scratch), export_format='GLB', use_selection=True, export_extras=True, export_yup=True,
            export_cameras=False, export_lights=False, export_animations=False, export_apply=False,
            export_vertex_color='MATERIAL', export_image_format='WEBP', export_image_quality=82,
            export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
            export_draco_position_quantization=quantise, export_draco_normal_quantization=9,
            export_draco_texcoord_quantization=14, export_draco_color_quantization=9)
        scratch.replace(path)


HEIGHT = {'dau': 17.46, 'bang': 9.76, 'cau': 6.98}


def trunks(ob):
    """Gốc (x, y) và độ cao của từng thân cây trong một lưới."""
    if 'tán lá' in ob.name:
        return []
    m = np.array(ob.matrix_world)
    p = np.array([v.co for v in ob.data.vertices]) @ m[:3, :3].T + m[:3, 3]
    if re.search(r'\d', ob.name.split('.')[0]):  # tên có số thứ tự là lưới của đúng một cây, rễ có thể bè rộng
        band = p[(p[:, 2] > .3) & (p[:, 2] < 1.6)]
        return [(*map(float, (band if len(band) else p)[:, :2].mean(0)), float(p[:, 2].max()))]
    foot = p[p[:, 2] < .35]
    found = []
    while len(foot):
        near = np.hypot(*(foot[:, :2] - foot[0, :2]).T) < 1.3
        x, y = foot[near][:, :2].mean(0)
        column = p[np.hypot(p[:, 0] - x, p[:, 1] - y) < 2.2]
        if column[:, 2].max() > 2.2:
            found.append((float(x), float(y), float(column[:, 2].max())))
        foot = foot[~near]
    return found


def convert(zone):
    spec = json.loads((OUT / 'layout.json').read_text(encoding='utf8'))['zones'][zone]
    dx, dz = spec['offset']
    cut, cut_walk = spec.get('cut', []), spec.get('cut', []) + spec.get('cutWalk', [])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(ROOT / spec['source']))
    sources = list(bpy.context.scene.objects)
    kept, shrine, removed, planted = [], [], 0, {}
    for ob in sources:
        if ob.type != 'MESH':
            continue
        if matches(spec.get('drop', []), ob.name):
            removed += 1
            continue
        entry = next((entry for entry in spec.get('trees', []) if re.search(entry[0], ob.name)), None)
        if entry:
            # [mẫu tên, loại cây, vùng trồng cau…]: cây đúc liền trong map cũ đổi thành vật mẫu đặt lặp để bước campus_trees.py dời được khi vướng nhà.
            for x, y, top in trunks(ob):
                x, z = x + dx, dz - y
                kind = 'cau' if any(a < x < b and c < z < d for a, b, c, d in entry[2:]) else entry[1]
                if not inside(cut, np.array([x - dx]), np.array([z - dz]))[0]:
                    scale = min(1.3, max(.55, top * 1.06 / HEIGHT[kind]))
                    planted.setdefault(kind, []).append([round(x, 2), round(z, 2), round(x * 1.7 % 6.28, 3), round(scale, 3)])
            removed += 1
            continue
        parent = ob.parent
        if ob.name.startswith('tripo_node_9f7') or (parent and parent.name.startswith('tripo_node_9f7')):
            shrine.append(ob)
            continue
        letters = [c for c in ob.name if c.isalpha()]
        if (letters and all(c.isupper() for c in letters)) or re.search(
                r'^(Tên trường|Địa danh|Dòng tên|Biển cổng|Chữ |Mốc thành lập|Địa chỉ|LED ·|Cờ đón|Biển hướng dẫn)', ob.name):
            slim_text(ob, 9000 if 'đỉnh tháp' in ob.name else 2600)
        kept.append(ob)
    graph = bpy.context.evaluated_depsgraph_get()

    overrides = {k: tuple(v) for k, v in spec.get('colors', {}).items()}
    lit = [glow('Đèn phòng còn sáng · vàng', (1.0, .63, .27), 1.25), glow('Đèn phòng còn sáng · trắng', (.62, .83, 1.0), .95)]
    batches, boxes = {}, []
    # Ô khoét ghi theo tọa độ khuôn viên chung; đổi về hệ trục Blender của map gốc.
    holes = [[x0 - dx, x1 - dx, dz - z1, dz - z0, h0, h1] for x0, x1, z0, z1, h0, h1 in spec.get('carve', [])]
    drop_materials = spec.get('dropMaterials', [])

    def collect(mat, lod, shadowless, p, normal, uv, color):
        centre = p.mean(1)
        cells = np.floor(centre[:, :2] / CELL).astype(int)
        for cell in np.unique(cells, axis=0):
            mask = (cells == cell).all(1)
            batches.setdefault((mat.name, lod, shadowless, *map(int, cell)), []).append(
                (p[mask], normal[mask], uv[mask], None if color is None else np.tile(color, (mask.sum(), 1))))

    for ob in kept:
        data = soup(ob, graph)
        if data is None:
            continue
        p, normal, uv, slot, materials = data
        centre = p.mean(1)
        keep = ~inside(cut, centre[:, 0], -centre[:, 1])
        shadowless = bool(ob.get('noShadow') or (ob.parent and ob.parent.get('noShadow')))
        leafy = bool(LEAF_OBJECT.search(ob.name))
        for index, mat in enumerate(materials):
            if mat is None or matches(drop_materials, mat.name):
                continue
            mask = keep & (slot == index)
            if leafy and 'leafTop' in spec:  # tán cây đã đổi sang vật mẫu, chỉ giữ hàng rào và bụi thấp
                mask &= centre[:, 2] < spec['leafTop']
            if not mask.any():
                continue
            q, qn, quv, qc = p[mask], normal[mask], uv[mask], centre[mask]
            if holes:
                q, qn, quv = carve(q, qn, quv, holes)
                if not len(q):
                    continue
                qc = q.mean(1)
            low, high = q.min(1), q.max(1)
            boxes.append(np.concatenate([low, high], 1))
            target, color = describe(mat, overrides)
            if GLASS.search(mat.name):
                cell = np.floor(pane_centre(q, qc) / (3.6, 3.6, 3.2)).astype(np.int64)
                value = np.sin(cell @ np.array([12.9898, 78.233, 37.719])) * 43758.5453
                value -= np.floor(value)
                on = value < spec['lit']
                for k, lamp in enumerate(lit):
                    pick = on & ((value < spec['lit'] * .68) if k == 0 else (value >= spec['lit'] * .68))
                    if pick.any():
                        collect(lamp, '', shadowless, q[pick], qn[pick], quv[pick], None)
                q, qn, quv = q[~on], qn[~on], quv[~on]
                if not len(q):
                    continue
            if leafy and LEAF_MATERIAL.search(mat.name):
                label = islands(q)
                dense = zone == 'trung-tam' and 'tán lá' in ob.name
                m, near = thin(q, label, .58 if dense else 1, 1.22 if dense else 1)
                collect(target, 'near', shadowless, near, qn[m], quv[m], color)
                m, far = thin(q, label, .15, 2.35)
                if m.any():
                    collect(target, 'far', shadowless, far, qn[m], quv[m], color)
            else:
                collect(target, '', shadowless, q, qn, quv, color)

    # Vật liệu ít lưới không cần chia ô: ít lệnh vẽ hơn.
    totals = {}
    for key, parts in batches.items():
        totals[key[:3]] = totals.get(key[:3], 0) + sum(len(part[0]) for part in parts)
    merged = {}
    for key, parts in batches.items():
        target = key if totals[key[:3]] > 900 else (*key[:3], 0, 0)
        merged.setdefault(target, []).extend(parts)

    group = bpy.data.collections.new('Khuôn viên · ' + zone)
    bpy.context.scene.collection.children.link(group)
    shift = np.array([dx, -dz, 0], np.float32)
    objects, triangles = [], 0
    for index, ((mat_name, lod, shadowless, _, _), parts) in enumerate(sorted(merged.items())):
        p = np.concatenate([part[0] for part in parts]) + shift
        color = None if parts[0][3] is None else np.concatenate([part[3] for part in parts])
        props = {'zone': zone}
        if lod:
            props['lod'] = lod
        if shadowless:
            props['noShadow'] = True
        objects.append(write_mesh(f'{zone} · {index:03} · {mat_name}'[:60], group, p, np.concatenate([part[1] for part in parts]),
                                  np.concatenate([part[2] for part in parts]), color, bpy.data.materials[mat_name], **props))
        triangles += len(p)

    boxes = np.concatenate(boxes)
    floors, colliders, lamps, views, sounds, landmarks = [], [], [], {}, [], []
    r = lambda value: round(float(value), 3)
    for ob in sources:
        if ob.type != 'EMPTY':
            continue
        x, y, h = ob.matrix_world.translation
        z = -y
        sx, sy, sz = (abs(v) for v in ob.matrix_world.to_scale())
        area = (x - sx, x + sx, z - sy, z + sy)
        if ob.get('floorStart') is not None and not inside(cut_walk, x, z):
            floors.append((*area, ob['floorStart'], ob['floorEnd'], ob.get('floorAxis', 'x') == 'x'))
        if ob.get('viewKey'):
            views[ob['viewKey']] = [r(x + dx), r(h), r(z + dz), r(ob['viewYaw']), r(ob['viewPitch'])]
        if ob.get('zoneSound'):
            sounds.append({'type': ob['zoneSound'], 'position': [r(x + dx), r(h), r(z + dz)], 'half': [r(sx), r(sz), r(sy)]})
        if ob.get('landmarkLight'):
            tx, ty, tz = ob['landmarkTarget']
            landmarks.append({'position': [r(x + dx), r(h), r(z + dz)], 'target': [r(tx + dx), r(tz), r(-ty + dz)],
                              'intensity': r(ob['landmarkLight']), 'range': r(ob.get('landmarkRange', 9))})
        if inside(cut, x, z):
            continue
        place = [r(x + dx), r(h), r(z + dz)]
        if any(a < place[0] < b and c < place[2] < d and e < place[1] < f for a, b, c, d, e, f in spec.get('carve', [])):
            continue
        if ob.get('centralLight'):
            # Đèn trong sảnh vốn chỉnh cho map riêng, đứng cạnh sân đêm tối thì cháy sáng nên giảm theo lampScale.
            indoor = spec.get('lampScale', 1) if ob.get('centralRange', 12) <= 12 else 1
            lamps.append([*place, r(ob['centralLight'] * indoor), r(ob.get('centralRange', 12)), 'ffda9e'])
        if ob.get('zoneLampPower'):
            tint = ob['zoneLampColor']
            tint = f'{int(tint):06x}' if isinstance(tint, (int, float)) else str(tint).lstrip('#')
            lamps.append([*place, r(ob['zoneLampPower']), r(ob['zoneLampRange']), tint])
        if ob.get('courtyardLight'):
            path = ob['courtyardLight'] == 'path'
            lamps.append([*place, 21 if path else 12, 10 if path else 6, 'ffda9e' if path else 'd3e7f2'])
    floors.sort(key=lambda f: (f[1] - f[0]) * (f[3] - f[2]))
    for ob in sources:
        if ob.type != 'EMPTY' or not ob.get('walkCollider'):
            continue
        x, y, _ = ob.matrix_world.translation
        z = -y
        if inside(cut_walk, x, z):
            continue
        sx, sy, _ = (abs(v) for v in ob.matrix_world.to_scale())
        x0, x1, z0, z1 = x - sx, x + sx, z - sy, z + sy
        if ob.get('wallTop') is not None:
            bottom, top = ob['wallBottom'], ob['wallTop']
        else:
            # Map cũ chỉ có mặt bằng. Đo đỉnh vật cản từ hình học để nhảy qua được vật thấp.
            corners = [(a, b) for a in (x0 + .02, x1 - .02) for b in (z0 + .02, z1 - .02)] + [(x, z)]
            bottom = min(sample_floor(floors, a, b) for a, b in corners)
            hit = boxes[(boxes[:, 3] >= x0 + .02) & (boxes[:, 0] <= x1 - .02) & (-boxes[:, 1] >= z0 + .02)
                        & (-boxes[:, 4] <= z1 - .02) & (boxes[:, 2] < bottom + 2.2) & (boxes[:, 5] > bottom + .03)]
            top = TALL if not len(hit) or hit[:, 5].max() > bottom + 2.2 else hit[:, 5].max()
            bottom = min(0, bottom)
        colliders.append([r(x0 + dx), r(x1 + dx), r(z0 + dz), r(z1 + dz), r(bottom), r(top)])

    colliders = open_walls(colliders, spec.get('carve', []) + spec.get('carveWalk', []))
    extra = {}
    if shrine:
        for ob in shrine:
            world = ob.matrix_world.copy()
            ob.parent = None
            ob.matrix_world = world
            ob.location.x += dx
            ob.location.y -= dz
            ob['shrine'] = True
            for owner in list(ob.users_collection):
                owner.objects.unlink(ob)
            group.objects.link(ob)
        extra['shrine'] = [r(-34.4 + dx), .03, r(34.65 + dz)]
        x, z = -34.4, 34.65
        colliders.append([r(x + dx - .62), r(x + dx + .62), r(z + dz - .95), r(z + dz + .95), 0, TALL])
    # Chỉ giữ đối tượng đã gộp trong cảnh xuất.
    result = objects + shrine
    for ob in sources:
        if ob not in shrine:
            bpy.data.objects.remove(ob, do_unlink=True)
    export(OUT / f'{zone}.glb', result)
    data = {'offset': [dx, dz], 'colliders': colliders,
            'floors': [[r(a + dx), r(b + dx), r(c + dz), r(d + dz), r(s), r(e), int(ax)] for a, b, c, d, s, e, ax in floors],
            'lamps': lamps, 'views': views, 'sounds': sounds, 'landmarks': landmarks, 'props': planted, **extra}
    (OUT / f'{zone}.json').write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf8')
    size = (OUT / f'{zone}.glb').stat().st_size / 1e6
    print(f'[khuôn viên] {zone}: {len(result)} lưới, {triangles:,} tam giác, {size:.1f} MB, '
          f'{len(colliders)} vật cản, {len(floors)} sàn, {len(lamps)} đèn, bỏ {removed} vật thể')


if __name__ == '__main__':
    names = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for name in names or json.loads((OUT / 'layout.json').read_text(encoding='utf8'))['zones']:
        convert(name)
