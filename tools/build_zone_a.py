"""Build the Khu A exterior in the active Blender scene. Run from Scripting."""

import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


# A text opened in Blender may have a path relative to the saved .blend.
text = getattr(bpy.context.space_data, "text", None)
source = bpy.path.abspath(text.filepath) if text and text.filepath else __file__
sys.dont_write_bytecode = True
tools_dir = str(Path(source).resolve().parent)
if tools_dir not in sys.path:
    sys.path.insert(0, tools_dir)
from campus_mesh import collection, empty, view_marker, walk_limits


# Dimensions in metres, estimated from the aerial references. +Y runs from
# the road facing the central building towards the far end of the long court.
MAIN_WIDTH = 30.0
MAIN_LENGTH = 60.0
WING_WIDTH = 8.5
END_WIDTH = 7.0
FLOOR_HEIGHT = 3.15
CONNECTOR_SECOND_FLOOR = FLOOR_HEIGHT + .30
V_STAIR_HALF_WIDTH = .70
FLOORS = 3
ROOF_RISE = 1.05
SEED = 124
OWNER = "ute_zone_a_demo"


# Reuse the packed textures and a small selection of tree meshes from the campus library.
SURFACES = {
    "grass": "Cỏ sân vườn",
    "paving": "Gạch vỉa hè hoa văn",
    "paint": "Sơn kem có vệt mưa",
    "concrete": "Bê tông hành lang",
    "brick": "Gạch đất nung xây so le",
    "tile": "Gạch men mờ ô vuông hành lang",
    "stone": "Đá rửa và bậc tam cấp",
}
BENCH_SOURCE = "Ghế đá sát lối bê tông 1"
TREE_SOURCES = ((6, -31.61, -10.81, 4.50), (12, -.10, -5.51, 4.36),
                (14, -2.95, -18.88, 4.46), (15, -6.65, 24.13, 4.50))


def campus_library():
    tree_names = [f"Cây cao {number:02} | {part}" for number, *_ in TREE_SOURCES
                  for part in ("thân và cành", "tán lá")]
    with bpy.data.libraries.load(str(Path(tools_dir).parent / "khu-b-mo-rong.blend")) as (source, assets):
        assets.meshes = [*tree_names, BENCH_SOURCE]
        assets.materials = list(SURFACES.values())
    surfaces = dict(zip(SURFACES, assets.materials))
    paired_trees = list(zip(assets.meshes[0:-1:2], assets.meshes[1:-1:2]))
    for source, (trunk, leaves) in zip(TREE_SOURCES, paired_trees):
        _, x, y, _ = source
        for data in (trunk, leaves):
            data.transform(Matrix.Translation((-x, -y, 0)))
            data.update()
            for mat in data.materials:
                mat[OWNER] = True
    for mat in surfaces.values():
        mat[OWNER] = True
    bench = assets.meshes[-1]
    bench.transform(Matrix.Rotation(-math.pi/2, 4, 'Z') @ Matrix.Translation((10.13, 19.76, 0)))
    bench.update()
    return surfaces, paired_trees, bench


def remove_previous_build(scene):
    for root in tuple(scene.collection.children):
        if not root.get(OWNER):
            continue
        groups = [*reversed(list(root.children_recursive)), root]
        objects = set(root.all_objects)
        data_blocks = {obj.data for obj in objects if obj.data is not None}
        materials = {
            mat for data in data_blocks for mat in getattr(data, "materials", ())
            if mat is not None and mat.get(OWNER)
        }
        for group in groups:
            bpy.data.collections.remove(group)
        for obj in objects:
            if not obj.users_collection:
                bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.batch_remove(ids=[data for data in data_blocks if data.users == 0])
        retired_materials = {mat for mat in materials if mat.users == 0}
        retired_images = {node.image for mat in retired_materials if mat.node_tree
                          for node in mat.node_tree.nodes if node.type == "TEX_IMAGE" and node.image}
        bpy.data.batch_remove(ids=retired_materials)
        bpy.data.batch_remove(ids=[image for image in retired_images if image.users == 0])


def material(name, color, other=None, scale=4.0, roughness=0.78, *, weather=False):
    mat = bpy.data.materials.new("Khu A · " + name)
    mat[OWNER] = True
    if weather:
        mat["zoneWeather"] = True
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = roughness
    if other is not None:
        coords = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = scale
        noise.inputs["Detail"].default_value = 3.0
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.33
        ramp.color_ramp.elements[0].color = (*color, 1.0)
        ramp.color_ramp.elements[1].position = 0.68
        ramp.color_ramp.elements[1].color = (*other, 1.0)
        links.new(coords.outputs["Object"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    return mat


def mesh(group, name, vertices, faces, mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    if mat is not None:
        data.materials.append(mat)
    if mat is not None and (metres := mat.get("uv_metres")):
        uv = data.uv_layers.new(name="UVMap")
        for face in data.polygons:
            normal = face.normal
            axis = max(range(3), key=lambda i: abs(normal[i]))
            horizontal = 1 if axis == 0 else 0
            vertical = 1 if axis == 2 else 2
            for index in face.loop_indices:
                co = data.vertices[data.loops[index].vertex_index].co
                uv.uv[index].vector = (co[horizontal] / metres, co[vertical] / metres)
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    return obj


def box(group, name, x, y, z, width, length, height, mat):
    left, right = x - width / 2, x + width / 2
    front, back = y - length / 2, y + length / 2
    top = z + height
    vertices = [(left, front, z), (right, front, z), (right, back, z), (left, back, z),
                (left, front, top), (right, front, top), (right, back, top), (left, back, top)]
    return mesh(group, name, vertices,
                [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                 (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat)


def disc(group, name, x, y, z, radius, height, mat, count=36):
    ring = [(x + radius * math.cos(i * math.tau / count),
             y + radius * math.sin(i * math.tau / count)) for i in range(count)]
    vertices = [(px, py, pz) for pz in (z, z + height) for px, py in ring]
    faces = [tuple(reversed(range(count))), tuple(range(count, count * 2))]
    for i in range(count):
        j = (i + 1) % count
        faces.append((i, j, j + count, i + count))
    return mesh(group, name, vertices, faces, mat)


def rectangle(x, y, width, length, z):
    return [(x + dx * width / 2, y + dy * length / 2, z)
            for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def ring_roof(group, eave, roof, trim):
    overhang = 0.42
    outer = rectangle(0, MAIN_LENGTH / 2, MAIN_WIDTH + overhang * 2,
                      MAIN_LENGTH + overhang * 2, eave)
    inner = rectangle(0, MAIN_LENGTH / 2, MAIN_WIDTH - 2 * (WING_WIDTH + overhang),
                      MAIN_LENGTH - 2 * (END_WIDTH + overhang), eave)
    ridge = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, eave + ROOF_RISE)
             for a, b in zip(outer, inner)]
    vertices = outer + ridge + inner
    faces = []
    for i in range(4):
        j = (i + 1) % 4
        faces.extend([(i, j, 4 + j, 4 + i), (4 + i, 4 + j, 8 + j, 8 + i)])
    mesh(group, "Mái xanh bao quanh sân cây", vertices, faces, roof)

    # Fascia along both open edges and raised ridge caps around the four sides.
    for ring in (outer, inner, ridge):
        for i in range(4):
            a = ring[i]
            b = ring[(i + 1) % 4]
            box(group, "Nẹp mái xanh", (a[0] + b[0]) / 2, (a[1] + b[1]) / 2,
                a[2] - 0.10, abs(a[0] - b[0]) + 0.14, abs(a[1] - b[1]) + 0.14, 0.20, trim)
    for side in (-1, 1):
        x = side * (MAIN_WIDTH - WING_WIDTH) / 2
        y = MAIN_LENGTH / 2
        monitor_length = MAIN_LENGTH - 2 * END_WIDTH - 2.0
        box(group, "Gờ nổi dọc hai dãy mái", x, y, eave + ROOF_RISE - .32,
            2.05, monitor_length, .59, roof)
        hip_roof(group, "Nắp gờ mái xanh", x, y, 2.21, monitor_length + .24,
                 eave + ROOF_RISE + .27, .24, roof)


def hip_roof(group, name, x, y, width, length, eave, rise, mat):
    corners = rectangle(x, y, width, length, eave)
    if width >= length:
        run = max((width - length) / 2, width * 0.12)
        ridge = [(x - run, y, eave + rise), (x + run, y, eave + rise)]
        faces = [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)]
    else:
        run = max((length - width) / 2, length * 0.12)
        ridge = [(x, y - run, eave + rise), (x, y + run, eave + rise)]
        faces = [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)]
    return mesh(group, name, corners + ridge, faces, mat)


def cuboids(group, name, parts, mat):
    """Batch repeated rectangular parts of one fixture into a single mesh."""
    vertices, faces = [], []
    for x, y, z, w, d, h in parts:
        start = len(vertices)
        vertices.extend(rectangle(x, y, w, d, z) + rectangle(x, y, w, d, z + h))
        for face in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                     (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            faces.append(tuple(start + i for i in face))
    return mesh(group, name, vertices, faces, mat)


def gallery_stairs(group, concrete, frame, tile, brick):
    stone = material("Đá bậc thang xám đậm", (.11,.12,.12))
    steel = material("Thép thang ngoài", (.53,.56,.55))
    rail = material("Tay vịn đỏ nâu", (.34,.09,.06))
    mid = CONNECTOR_SECOND_FLOOR + .14

    def slab(name, x, y, w, d, height, mat):
        obj = box(group,name,x,y,height-.14,w,d,.14,mat)
        obj["ka_walk"] = "floor"
        return obj

    def flight(name, start, end, y, width, low, high, count, mat, handrail):
        run = (end-start)/count
        rise = (high-low)/count
        for i in range(count):
            x = start+(i+.5)*run
            z = low+(i+1)*rise
            slab(name,x,y,abs(run)+.001,width,z,mat)  # Overlap tread bounds across glTF float rounding.
            for side in (-1,1):
                edge = y+side*(width/2-.035)
                box(group,"Song thang",x,edge,z,.045,.045,.86,steel)
        # Sloping rails follow the pitch of each flight.
        for side in (-1,1):
            edge = y+side*(width/2-.035)
            verts = [(x,edge+dy,z+.88+dz) for x,z in ((start,low),(end,high))
                     for dy,dz in ((-.045,0),(.045,0),(.045,.065),(-.045,.065))]
            mesh(group,"Tay vịn "+name,verts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),
                 (1,2,6,5),(2,3,7,6),(3,0,4,7)],handrail)

    landing = (.22 + mid) / 2
    for side in (-1, 1):
        slab("Chiếu nghỉ thang đá",side*14.25,3.50,1.50,3.60,landing,stone)
        flight("Vế đá dưới",side*10.5,side*13.5,2.60,1.80,.22,landing,9,stone,rail)
        flight("Vế đá trên",side*13.5,side*10.5,4.40,1.80,landing,mid,9,stone,rail)
    slab("Sàn sảnh tầng 2",0,3.50,21,7,mid,tile)
    top = 2 * FLOOR_HEIGHT + .14
    turn_height = (mid + top) / 2
    pale_stone = material("Đá kem cầu thang chữ V", (.78,.72,.60))
    glass = material("Kính lan can thang chữ V", (.66,.83,.81), roughness=.18)
    glass.diffuse_color = (.66,.83,.81,.24)
    glass.node_tree.nodes.get("Principled BSDF").inputs["Alpha"].default_value = .24

    def glass_guard(start, end, *, posts=True):
        x0,y0,z0 = start
        x1,y1,z1 = end
        if posts:
            for x,y,z in (start, end):
                box(group,"Trụ inox lan can kính",x,y,z,.048,.048,.99,steel)
        # Panels and cap follow the pitch between successive posts.
        length = math.hypot(x1-x0,y1-y0)
        nx, ny = (y0-y1)/length, (x1-x0)/length
        for name, mat, bottom, height, radius in (
                ("Tấm kính lan can",glass,.16,.79,.008),
                ("Tay vịn inox",steel,.95,.06,.035)):
            vertices = [(x+nx*r,y+ny*r,z+bottom+h) for x,y,z in (start,end)
                        for r,h in ((-radius,0),(radius,0),(radius,height),(-radius,height))]
            guard = mesh(group,name,vertices,[(0,3,2,1),(4,5,6,7),(0,1,5,4),
                       (1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
            if mat == glass:
                guard["ka_walk"] = "wall"

    canopy = material("Vòm kính thang chữ V", (.64,.84,.81), roughness=.20)
    canopy.diffuse_color = (.64,.84,.81,.35)
    canopy.node_tree.nodes.get("Principled BSDF").inputs["Alpha"].default_value = .35
    w = V_STAIR_HALF_WIDTH
    for side in (-1,1):
        # Both ends meet the gallery. The common landing projects into KA-05 (-Y).
        slab("Chiếu nghỉ chữ V",side*9.8,-5.65,4*w,1.3,turn_height,pale_stone)
        glass_guard((side*(9.8-2*w),-6.28,turn_height),(side*(9.8+2*w),-6.28,turn_height))
        for x in (9.8-2*w,9.8+2*w):
            glass_guard((side*x,-5,turn_height),(side*x,-6.28,turn_height))

        for door, tip, entry_height in ((6.3,9.8-w,mid),(13.3,9.8+w,top)):
            slab("Chiếu tới thang chữ V",side*door,-.50,2*w,1,entry_height,pale_stone)
            for edge in (-w,w):
                x = side*door + edge
                glass_guard((x,0,entry_height),(x,-1,entry_height))
            def point(t):
                return Vector((side*(door+(tip-door)*t), -1-4*t,
                               entry_height+(turn_height-entry_height)*t))
            count = 9
            for i in range(count):
                start, end = point(i/count), point((i+1)/count)
                z = max(start.z,end.z)
                depth = abs(start.z-end.z)+.14
                vertices = [(pt.x+dx,pt.y+dy,height)
                            for height in (z-depth,z)
                            for pt,dx,dy in ((end,-w,-.001),(end,w,-.001),
                                             (start,w,.001),(start,-w,.001))]
                tread = mesh(group,"Bậc đá thang chữ V",vertices,
                             [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                              (2,3,7,6),(3,0,4,7)],pale_stone)
                tread["ka_walk"] = "floor"
            for edge in (-w+.03,w-.03):
                offset = Vector((edge,0,0))
                for i in range(count):
                    # Short collision bounds follow the diagonal without blocking the narrow aisle.
                    middle = point((i+.5)/count)+offset
                    glass_guard(point(i/count)+offset,middle,posts=False)
                    glass_guard(middle,point((i+1)/count)+offset,posts=False)
                for i in (0,3,6,9):
                    x,y,z = point(i/count)+offset
                    box(group,"Trụ inox lan can kính",x,y,z,.048,.048,.99,steel)
            # Arched glass panels and narrow steel ribs span each diagonal run.
            vertices, faces = [], []
            for section in range(5):
                x,y,z = point(section/4)
                for edge in (-w-.03,w+.03):
                    box(group,"Trụ vòm kính",x+edge,y,z,.045,.045,2.18,steel)
                arc = [(x+(2*w+.1)*(j/10-.5), y, z+2.18+.33*math.sin(j*math.pi/10))
                       for j in range(11)]
                vertices.extend(arc)
                for j in range(10):
                    if section:
                        i = section*11+j
                        faces.append((i-11,i,i+1,i-10))
                rib = [(px,py+dy,pz+.009) for dy in (-.025,.025) for px,py,pz in arc]
                mesh(group,"Sườn cong vòm kính",rib,
                     [(j,j+11,j+12,j+1) for j in range(10)],steel)
            mesh(group,"Vòm kính theo vế thang",vertices,faces,canopy)
    back = box(group,"Tường gạch cạnh sảnh tầng 2",-7.7,6.88,mid,5.5,.18,2*FLOOR_HEIGHT-mid,brick)
    back["ka_walk"] = "wall"
    for i in range(3):
        box(group,"Thùng phân loại",-9+i*.64,6.42,mid,.61,.48,.83,frame)["ka_walk"]="wall"
        box(group,"Mặt thùng phân loại",-9+i*.64,6.16,mid+.12,.48,.03,.53,concrete)
    for y in (.12,6.88):
        spans = [(-10.5,-6.3-w),(-6.3+w,6.3-w),(6.3+w,10.5)] if y < 1 else [(-10.5,10.5)]
        for left,right in spans:
            box(group,"Lan can sảnh tầng 2",(left+right)/2,y,mid+.92,right-left,.075,.08,steel)["ka_walk"]="wall"
            cuboids(group,"Song sảnh tầng 2",[(i*.42,y,mid,.035,.04,.94)
                    for i in range(-25,36) if left < i*.42 < right],steel)
    foliage = material("Lá cây chậu sảnh", (.13,.32,.10))
    for x in (-1.9,9.5):
        disc(group,"Chậu cây sảnh tầng 2",x,5.8,mid,.29,.44,concrete)["ka_walk"]="wall"
        for n in range(9):
            angle=n*math.tau/9
            dx,dy=math.cos(angle),math.sin(angle)
            mesh(group,"Lá chậu sảnh",[(x,5.8,mid+.40),
                 (x+.22*dx-.09*dy,5.8+.22*dy+.09*dx,mid+.81),
                 (x+.46*dx,5.8+.46*dy,mid+.91+(n%3)*.13),
                 (x+.22*dx+.09*dy,5.8+.22*dy-.09*dx,mid+.81)],[(0,1,2,3)],foliage)
    for x in (-7,0,7):
        box(group,"Trụ sảnh tầng 2",x,6.68,mid,.30,.30,2*FLOOR_HEIGHT-mid,concrete)["ka_walk"]="wall"


def study_gallery(group, concrete, metal, tile):
    wood = material("Gỗ bàn hành lang", (.49, .22, .065))
    chair = material("Ghế gấp xám trong ảnh", (.40, .43, .41), roughness=.46)
    steel = material("Ống thép bàn ghế", (.55, .57, .55), roughness=.35)
    brick = material("Gạch cam khu tự học", (.63, .30, .12))
    soffit = material("Trần mái có sọc", (.32, .34, .32))
    for level, z in (("Tầng trệt", .08), ("Tầng 2", CONNECTOR_SECOND_FLOOR), ("Tầng 3", 2 * FLOOR_HEIGHT)):
        ground = level == "Tầng trệt"
        if level != "Tầng 2":
            box(group,level+" · sàn lát",0,3.5,z,MAIN_WIDTH,END_WIDTH,.14,tile)["ka_walk"] = "floor"
        width, length = (1.02, 2.4) if ground else (1.18, 1.8)
        stations = (-12,-8,-4,4,8,12) if level == "Tầng 3" else (-8,-4,4,8)
        for x in stations:
            for y in (1.65, 5.35):
                if level == "Tầng 2" and x == -8 and y > 5:
                    continue  # Leave the recycling bins and stair landing accessible.
                tabletop = box(group, level + " · mặt bàn gỗ", x,y,z+.87,width,length,.07,wood)
                tabletop["ka_walk"] = "wall"
                if level == "Tầng trệt":
                    benches = cuboids(group, "Ghế băng tầng trệt",
                        [(x+dx,y,z+.55,.36,length,.07) for dx in (-.81,.81)],wood)
                    benches["ka_walk"] = "wall"
                    cuboids(group, "Chân ghế băng",
                        [(x+dx,y+dy,z+.14,.10,.09,.41)
                         for dx in (-.81,.81) for dy in (-.96,.96)], metal)
                else:
                    box(group, level + " · vách gỗ bàn học",x,y,z+.94,.06,1.8,.59,wood)
                    for chair_x in (x-.85,x+.85):
                        back = -.19 if chair_x < x else .19
                        for chair_y in (y-.44,y+.44):
                            cuboids(group, level + " · ghế rời",
                                [(chair_x,chair_y,z+.55,.39,.40,.05),
                                 (chair_x+back,chair_y,z+.60,.045,.40,.34)] +
                                [(chair_x+dx,chair_y+dy,z+.14,.035,.035,.41)
                                 for dx in (-.16,.16) for dy in (-.16,.16)],chair)
                cuboids(group, level + " · chân bàn",
                    [(x+dx,y+dy,z+.14,.055,.055,.73)
                     for dx in (-width*.38,width*.38) for dy in (-length*.43,length*.43)],steel)
        # Photo 093952: open study bay ends at an orange brick wall. Keep the
        # central passage and stair exits clear.
        if level == "Tầng 3":
            box(group,"Vách gạch cuối khu tự học",-14.72,3.5,z+.14,.16,5.7,2.90,brick)["ka_walk"]="wall"
            for y in (1.5,5.5):
                box(group,"Hộp điện trắng vách tự học",-14.60,y,z+1.8,.08,.30,.40,concrete)
            box(group,"Vách lửng phân khu tự học",-8.2,3.5,z+.14,.15,2.2,.42,concrete)["ka_walk"]="wall"

    top = 2 * FLOOR_HEIGHT + .14
    for y in (.18, END_WIDTH-.18):
        spans = [(-15,-13.3-V_STAIR_HALF_WIDTH),(-13.3+V_STAIR_HALF_WIDTH,13.3-V_STAIR_HALF_WIDTH),(13.3+V_STAIR_HALF_WIDTH,15)] if y < 1 else [(-15,15)]
        for left,right in spans:
            x = (left+right)/2
            box(group,"Chân lan can tầng 3",x,y,top,right-left,.18,.32,concrete)
            box(group,"Tay vịn tầng 3",x,y,top+1,right-left,.07,.07,metal)["ka_walk"]="wall"
            cuboids(group,"Song đứng tầng 3",[(i*.38,y,top+.32,.035,.04,.68)
                    for i in range(-39,40) if left < i*.38 < right],metal)
        for x in (-14,-7,0,7,14):
            box(group, "Trụ đỡ mái tầng 3", x, y, top, .28, .28, 3.10, concrete)
    ceiling = top+3.04
    box(group, "Trần dưới mái KA-06", 0, 3.5, ceiling, MAIN_WIDTH, END_WIDTH, .12, soffit)
    cuboids(group, "Gân trần mái KA-06", [(0,i*.15,ceiling-.025,MAIN_WIDTH,.025,.025)
                                         for i in range(1,47)], metal)
    for x in (-14,-7,0,7,14):
        box(group, "Dầm đỡ mái tầng 3", x, 3.5, ceiling-.17, .22, END_WIDTH, .17, concrete)


def sample_classroom(group, concrete, frame):
    # Provisional location at the front of the left wing, with a gallery entrance.
    blue = material("Ghế học xám", (.40,.43,.41))
    wood = material("Mặt bàn gỗ lớp học", (.52,.28,.10))
    board = material("Bảng lớp xanh", (.032,.12,.083))
    screen = material("Màn hình lớp", (.035,.037,.04))
    brick = material("Gạch đỏ cam hành lang", (.50,.21,.12))
    def partition(name, x, y, w, d):
        obj = box(group, name, x,y,.22,w,d,3.10,concrete)
        obj["ka_walk"] = "wall"
    for y in (7.10,16.90):
        partition("Tường đầu lớp mẫu", -11.68,y,6.65,.20)
    sill = box(group,"Bệ cửa sổ lớp mẫu",-14.90,12,.22,.20,10,1.00,concrete)
    sill["ka_walk"] = "wall"
    box(group,"Lanh tô cửa sổ lớp mẫu",-14.90,12,2.72,.20,10,.45,concrete)
    for y, width in ((7.38,.74),(10.5,.54),(13.5,.54),(16.62,.74)):
        box(group,"Trụ giữa cửa sổ lớp mẫu",-14.90,y,1.22,.20,width,1.50,concrete)
    partition("Vách lớp cạnh hành lang",-8.45,11.12,.20,8.24)
    # Door opening at y=15.24..16.8. Brick veneer faces the gallery.
    cuboids(group, "Gạch ốp hành lang lớp mẫu",
        [(-8.34,7.25+i*.48+(row%2)*.22,.24+row*.16,.035,.46,.145)
         for row in range(7) for i in range(16)], brick)
    for y in (9,12,15):
        cuboids(group, "Khung cửa sổ lớp mẫu",
                [(-14.90,y+dy,1.22,.09,.06,1.50) for dy in (-1.23,0,1.23)] +
                [(-14.90,y,z,.09,2.46,.06) for z in (1.22,2.66)],frame)
    box(group,"Bảng xanh đầu lớp",-11.67,7.24,1.16,5,.08,1.17,board)
    box(group,"Màn hình giữa bảng",-11.67,7.31,1.15,1.78,.09,1.20,screen)
    clock = disc(group,"Đồng hồ lớp",0,0,0,.19,.035,concrete)
    clock.rotation_euler.x = math.pi/2
    clock.location = (-11.67,7.31,2.72)
    for x in (-13.32,-10.47):
        for y in (9.25,11.10,12.95,14.80):
            desk = box(group,"Bàn đôi lớp mẫu",x,y,.94,1.82,.64,.065,wood)
            desk["ka_walk"] = "wall"
            cuboids(group,"Khung bàn học",[(x+dx,y+dy,.22,.05,.05,.72)
                    for dx in (-.78,.78) for dy in (-.23,.23)],frame)
            for dx in (-.46,.46):
                seat = cuboids(group,"Ghế học xanh",[(x+dx,y+.57,.65,.41,.42,.06),
                               (x+dx,y+.77,.68,.41,.05,.38)],blue)
                seat["ka_walk"] = "wall"
                cuboids(group,"Chân ghế học",[(x+dx+leg,y+.58,.22,.04,.05,.43)
                        for leg in (-.17,.17)],frame)
    lamp = material("Đèn lớp học", (.9,.92,.89))
    shader = lamp.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Emission Color"].default_value = (.97,.98,1,1)
    shader.inputs["Emission Strength"].default_value = 8
    cuboids(group,"Đèn trần lớp mẫu",[(x,y,3.11,.25,1.1,.05)
            for x in (-13.2,-10.1) for y in (9.5,12,14.5)],lamp)


def classroom_window_parts(parts, sills, face_x, y, z, width):
    for edge in (-width/2, width/2):
        parts.append((face_x, y + edge, z-.035, .115, .065, 1.24))
    for height in (z-.035, z+.86, z+1.15):
        parts.append((face_x, y, height, .122, width+.07, .048))
    for offset in (-width/4, 0, width/4):
        parts.append((face_x, y+offset, z, .111, .045, 1.15))
    sills.append((face_x, y, z-.102, .32, width+.24, .095))


def long_building(zones, shared, palette, brick, tile):
    wall, concrete, glass, frame, roof, trim = palette
    eave = FLOORS * FLOOR_HEIGHT + 0.25
    outer_x = MAIN_WIDTH / 2
    inner_x = outer_x - WING_WIDTH
    middle_length = MAIN_LENGTH - 2 * END_WIDTH
    handrail = material("Tay vịn nâu đỏ", (.28,.065,.035))
    for side in (-1, 1):
        group = zones[7 if side < 0 else 9]
        # The classroom walls sit behind the courtyard-facing galleries.
        wall_width = WING_WIDTH - 1.85
        center_x = side * (outer_x - wall_width / 2)
        if side < 0:
            box(group, "Dãy lớp học", center_x, MAIN_LENGTH / 2 + 5, .18,
                wall_width, middle_length - 10, eave - .18, wall)
            box(group, "Tầng trên lớp mẫu", center_x, END_WIDTH + 5, FLOOR_HEIGHT + .18,
                wall_width, 10, eave - FLOOR_HEIGHT - .18, wall)
            sample_classroom(group, concrete, frame)
        else:
            box(group, "Dãy lớp học", center_x, MAIN_LENGTH / 2, .18,
                wall_width, middle_length, eave - .18, wall)
        window_frames, window_sills = [], []
        inside_wall = side * (outer_x - wall_width)
        for floor in range(FLOORS):
            z = 0.18 + floor * FLOOR_HEIGHT
            box(group, "Sàn hành lang", side * (outer_x + inner_x) / 2, MAIN_LENGTH / 2,
                z - 0.16, WING_WIDTH + 0.12, middle_length, 0.20, concrete)
            if floor:
                box(group, "Lan can sân trong", side * inner_x, MAIN_LENGTH / 2,
                    z + 0.08, 0.16, middle_length, 0.26, concrete)
                box(group, "Tay vịn sân trong", side * inner_x, MAIN_LENGTH / 2,
                    z + 0.92, 0.11, middle_length, 0.075, handrail)["ka_walk"] = "wall"
                cuboids(group, "Song trắng lan can theo ảnh",
                        [(side*inner_x, END_WIDTH+i*.40, z+.34, .04,.04,.58)
                         for i in range(int(middle_length/.40)+1)], concrete)
            start = 17 if side < 0 and floor == 0 else END_WIDTH
            box(group, "Chân tường gạch hành lang", inside_wall, (MAIN_LENGTH-END_WIDTH+start)/2, z,
                .085, MAIN_LENGTH-END_WIDTH-start, .89, brick)
            for bay in range(11):
                y = END_WIDTH + (bay + 0.5) * middle_length / 11
                if y < start:
                    continue
                box(group, "Kính lớp học", side * (outer_x + .030), y, z + 1.0,
                    .064, 2.72, 1.16, glass)
                classroom_window_parts(window_frames, window_sills, side*(outer_x+.083), y, z+1.0, 2.72)
                box(group, "Cửa vào lớp", inside_wall - side*.043, y-.86, z+.04,
                    .12, .88, 2.05, frame)
                box(group, "Ô kính cạnh cửa lớp", inside_wall - side*.051, y+.63, z+1.0,
                    .072, 1.70, 1.16, glass)
                classroom_window_parts(window_frames, window_sills, inside_wall-side*.103, y+.63, z+1, 1.70)
        cuboids(group, "Khung và đố cửa lớp học", window_frames, frame)
        cuboids(group, "Bậu cửa lớp học", window_sills, concrete)
        for post in range(12):
            y = END_WIDTH + post * middle_length / 11
            box(group, "Cột hành lang", side * inner_x, y, 0.12,
                0.36, 0.40, eave - 0.12, concrete)

    for y in (END_WIDTH / 2, MAIN_LENGTH - END_WIDTH / 2):
        group = zones[6 if y < MAIN_LENGTH / 2 else 10]
        if group == zones[6]:
            gallery_stairs(group, concrete, frame, tile, brick)
            study_gallery(group, concrete, frame, tile)
            empty("Bước chân trên hành lang", group, (-4, y, CONNECTOR_SECOND_FLOOR + 0.2), zoneSound="step")
            # The covered passage remains open from the fountain to the long court.
            for beam_y in (0.24, END_WIDTH - 0.24):
                box(group, "Dầm ngang trên lối xuyên sân", 0, beam_y, CONNECTOR_SECOND_FLOOR - .34,
                    MAIN_WIDTH, .54, .34, concrete)
            for x in (-8, -4, 4, 8):
                box(group, "Dầm dọc trần lối xuyên sân", x, y, CONNECTOR_SECOND_FLOOR - .24,
                    .38, END_WIDTH, .24, concrete)
        else:
            box(group,"Khối nối hai dãy",0,y,FLOOR_HEIGHT,MAIN_WIDTH,END_WIDTH,eave-FLOOR_HEIGHT,wall)
        for x in (-12, -8, -4, 4, 8, 12):
            for column_y in (y - END_WIDTH / 2 + 0.24, y + END_WIDTH / 2 - 0.24):
                box(group, "Cột lối vào sân cây", x, column_y, 0.12,
                    0.44, 0.44, CONNECTOR_SECOND_FLOOR if group == zones[6] else FLOOR_HEIGHT, concrete)
        if group == zones[6]:
            continue
        for floor in range(1, FLOORS):
            z = floor * FLOOR_HEIGHT
            for facade_y in (y - END_WIDTH / 2 - 0.025, y + END_WIDTH / 2 + 0.025):
                box(group, "Gờ ngang khối nối", 0, facade_y, z, MAIN_WIDTH + 0.16,
                    0.18, 0.22, concrete)
                for x in range(-12, 13, 3):
                    box(group, "Cửa sổ khối nối", x, facade_y, z + 1.03,
                        1.74, 0.09, 1.16, glass)
    ring_roof(shared, eave, roof, trim)


def annex(group, name, x, y, width, length, height, palette, roof, rise):
    wall, concrete, glass, frame = palette
    box(group, name, x, y, 0.08, width, length, height - 0.08, wall)
    box(group, "Diềm mái " + name, x, y, height - 0.16, width + 0.8, length + 0.8,
        0.18, concrete)
    hip_roof(group, "Mái " + name, x, y, width + 0.82, length + 0.82, height, rise, roof)
    floors = max(1, int(height / 2.9))
    bays = int(width / 3)
    for floor in range(floors):
        z = floor * (height / floors) + 1.03
        for side in (-1, 1):
            for i in range(bays):
                bay = x - width / 2 + (i + 0.5) * width / bays
                box(group, "Cửa sổ " + name, bay, y + side * (length / 2 + 0.025), z,
                    1.68, 0.075, 1.13, glass)
    box(group, "Lối vào " + name, x, y + length / 2 + 0.035, 0.08,
        1.7, 0.12, 2.35, frame)


def court_entrances(hall, faculty, concrete, glass, frame):
    # The two entrances face the court from adjacent sides. Facade details
    # are provisional until eye-level photographs are available.
    for i in range(4):
        x = -1 + (i - 1.5) * 1.38
        box(hall, "Khung cửa sảnh hội trường", x, -17.00, .10, 1.38, .16, 2.84, frame)
        box(hall, "Kính cửa sảnh hội trường", x, -16.90, .38, 1.22, .045, 2.36, glass)
    box(hall, "Mái đón sảnh hội trường", -1, -16.46, 3.08, 8.0, 1.62, .24, concrete)
    for x in (-4.62, 2.62):
        box(hall, "Cột sảnh hội trường", x, -15.90, .10, .32, .32, 3.0, concrete)

    for offset in (-.72, .72):
        box(faculty, "Khung cửa văn phòng khoa", -13.94, -22 + offset, .10,
            .18, 1.44, 2.58, frame)
        box(faculty, "Kính cửa văn phòng khoa", -13.83, -22 + offset, .38,
            .045, 1.26, 2.05, glass)
    for y in (-23.6, -20.4, -16.4, -12.4, -8.4):
        box(faculty, "Cửa sổ tầng trên phía hội trường", -13.96, y, 4.13,
            .10, 2.45, 1.4, glass)
        box(faculty, "Đố cửa sổ văn phòng", -13.89, y, 4.13, .08, .085, 1.4, frame)


def fountain(group, stone, water, metal):
    x, y = 0, -12.6
    base = disc(group, "Bể đài phun nước", x, y, .267, 1.86, .32, stone)
    base["ka_walk"] = "wall"
    disc(group, "Mặt nước trong bể", x, y, .585, 1.69, .025, water)
    # Annular coping leaves the water surface visible inside the rim.
    count = 48
    vertices = [(x + r * math.cos(i * math.tau / count),
                 y + r * math.sin(i * math.tau / count), z)
                for r, z in ((1.86, .587), (1.86, .72), (1.68, .72), (1.68, .587))
                for i in range(count)]
    faces = [(row * count + i, row * count + (i + 1) % count,
              (row + 1) * count + (i + 1) % count, (row + 1) * count + i)
             for row in range(3) for i in range(count)]
    mesh(group, "Thành bể đá", vertices, faces, stone)
    disc(group, "Chân vòi phun", x, y, .61, .28, .20, stone)
    disc(group, "Đầu vòi phun", x, y, .81, .085, .16, metal)


def canopy(group, x, y, width, length, under, concrete, roof, tile, trigger=False):
    for side in (-1, 1):
        for end in (-1, 1):
            box(group, "Cột mái che", x + side * (width / 2 - 0.30),
                y + end * (length / 2 - 0.35), 0.10, 0.26, 0.26, under, concrete)
    box(group, "Sàn lối có mái che", x, y, 0.047, width, length, 0.071, tile)
    box(group, "Diềm mái che", x, y, under + 0.10, width + 0.36, length + 0.42, 0.15, roof)
    cover = hip_roof(group, "Mái che lối nối", x, y, width + 0.4, length + 0.46,
             under + 0.24, 0.42, roof)


    if trigger:
        zone = empty("Vùng dưới mái che", group, (x, y + length / 2 - 1.8, 1.7),
                     (width / 2, 1.6, 2.0), zoneSound="trigger")
        zone.parent = cover


def plant_trees(zones, layouts, models):
    rng = random.Random(SEED)
    variants = random.Random(SEED + 1)
    for x, y, radius in layouts:
        if abs(x) < MAIN_WIDTH / 2 and y > 0:
            group = zones[8]
        elif abs(x) < MAIN_WIDTH / 2 and y < 0:
            group = zones[5]
        else:
            group = zones[1]

        # Match the footprint and ID of the original trunk for saved hand edits.
        height = radius * rng.uniform(.90, 1.17) + radius * .45
        proxy = disc(group, "Thân cây", x, y, .03, .105 * radius, height, None, 8)
        proxy["ka_proxy_only"] = True
        proxy.hide_render = True
        proxy.hide_set(True)
        for _ in range(5):
            rng.randrange(4)
            rng.uniform(.89, 1.16)
            rng.uniform(0, math.tau)

        model = variants.randrange(len(models))
        scale = radius / TREE_SOURCES[model][3]
        angle = variants.uniform(0, math.tau)
        ground = .19 if group == zones[8] else .095
        height_scale = scale * variants.uniform(.94, 1.04)
        for name, data in zip(("Thân và cành gỗ", "Tán lá thật"), models[model]):
            obj = bpy.data.objects.new(name, data)
            group.objects.link(obj)
            obj.location = (x, y, ground)
            obj.rotation_euler.z = angle
            obj.scale = (scale, scale, height_scale)


def courtyard_details(garden, approach, bench, stone, metal):
    # Benches sit inside the existing planted strip, leaving both walks clear.
    for x, y in ((4.55,19.8),(-4.55,34.5),(4.55,47.1)):
        obj = bpy.data.objects.new("Ghế đá cạnh sân cây", bench)
        garden.objects.link(obj)
        obj.location = (x,y,.197)
        obj.rotation_euler.z = math.copysign(math.pi/2, x)

    cuboids(garden, "Viền đá bồn cây", [
        (-5.16,30,.080,.10,42,.118),(5.16,30,.080,.10,42,.118),
        (0,9.05,.080,10.3,.10,.118),(0,50.95,.080,10.3,.10,.118)
    ], stone)
    iron = material("Gang đen thoát nước", (.026,.029,.029), roughness=.64)
    for x in (-7.6,7.6):
        box(approach,"Hốc thu nước mưa",x,-4.55,.119,.54,.39,.005,iron)
        cuboids(approach,"Song thu nước mưa",[(x+i*.047,-4.55,.124,.021,.39,.008)
                for i in range(-5,6)],metal)



def photo_details(zones, surfaces, bench):
    """December 1 photos: tiled galleries, bridge seating and planted court."""
    cream = surfaces["paint"]
    stone = surfaces["stone"]
    tile = surfaces["tile"]
    aluminum = material("Inox ghế cầu nối", (.55,.57,.54), roughness=.36)
    green = material("Lá sen và hàng rào thấp", (.12,.29,.045))
    petals = material("Hoa hồng tím sân vườn", (.61,.045,.27))
    blue = material("Gạch men xanh hồ sen", (.025,.38,.56), roughness=.28)
    water = material("Mặt nước hồ sen", (.018,.16,.14), roughness=.18)
    earth = material("Đá non bộ", (.13,.14,.105))
    # Bridge in 093855–093907: three benches on either side, clear central aisle.
    bridge = zones[6]
    for x in (-3.8,0,3.8):
        for y in (-.50,7.40):
            obj = bpy.data.objects.new("Ghế đá cầu nối theo ảnh", bench)
            bridge.objects.link(obj)
            obj.location=(x,y,CONNECTOR_SECOND_FLOOR+.14)
            obj.rotation_euler.z=0 if y<0 else math.pi
            obj["ka_walk"]="wall"
    # Drain channels run along the gallery edges.
    for side in (-1,1):
        for floor in range(FLOORS):
            z=.22+floor*FLOOR_HEIGHT
            cuboids(zones[7 if side<0 else 9], "Rãnh thoát nước hành lang",
                    [(side*6.85,7+i*.24,z,.12,.026,.012)
                     for i in range(192)],aluminum)
            # AC units and downpipes visible above the classroom doors.
            for y in (10,22,34,46):
                box(zones[7 if side<0 else 9],"Dàn nóng điều hòa",
                    side*7.93,y,z+2.12,.52,.77,.52,cream)
                cuboids(zones[7 if side<0 else 9],"Khe dàn nóng",
                    [(side*7.65,y,z+2.18+i*.045,.015,.64,.018) for i in range(8)],aluminum)
    # Pond seen in 092434 is placed inside the planted strip, away from walkways.
    garden=zones[8]
    x,y=1.7,28
    disc(garden,"Bể sen men xanh",x,y,.20,1.72,.28,blue)["ka_walk"]="wall"
    disc(garden,"Viền đá hồ sen",x,y,.48,1.78,.08,stone)
    disc(garden,"Nước hồ sen",x,y,.565,1.60,.012,water)
    for n in range(19):
        a=n*2.39996;r=.45+(n%4)*.29
        disc(garden,"Lá sen",x+r*math.cos(a),y+r*math.sin(a),.59,.22,.012,green,12)
    for n in range(5):
        a=n*2.39996
        rock=box(garden,"Đá non bộ",x+.35*math.cos(a),y+.35*math.sin(a),.58,.36,.44,.65+(n%3)*.30,earth)
        rock.rotation_euler.z=a
    # White flower pots line the garden without encroaching on the gallery.
    for side in (-1,1):
        for i in range(14):
            x,y=side*4.95,10+i*2.8
            disc(garden,"Chậu hoa trắng",x,y,.20,.18,.24,cream,12)
            disc(garden,"Tán cây chậu hoa",x,y,.43,.23,.10,green,12)
            for k in range(5):
                a=k*math.tau/5
                disc(garden,"Bông hoa",x+.15*math.cos(a),y+.15*math.sin(a),.55,.055,.014,petals,6)


def camera(group, name, location, target, *, lens=32, ortho=None):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.clip_end = 500
    if ortho is not None:
        data.type = "ORTHO"
        data.ortho_scale = ortho
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


def night_fixtures(group, housing):
    warm_lens = material("Đèn vàng hành lang", (.78, .45, .19))
    cool_lens = material("Đèn huỳnh quang", (.51, .70, .63))
    for lens in (warm_lens, cool_lens):
        shader = lens.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Emission Color"].default_value = lens.diffuse_color
        shader.inputs["Emission Strength"].default_value = 1.55

    # Coordinates follow the soffits. Power and range in the markers are for the web renderer.
    second = CONNECTOR_SECOND_FLOOR
    for x, y, z, warm, power, distance in (
        (11, -36, 4.70, True, 74, 12),
        (7.6, -10.2, 3.52, False, 26, 10),
        (-7.6, -8.3, 3.52, True, 70, 12),
        (-5, 3.5, second-.02, True, 58, 11),
        (6, 3.5, second-.02, False, 44, 11),
        (-4.5, 3.5, 2*FLOOR_HEIGHT-.02, False, 53, 10),
        (8.3, 3.5, 2*FLOOR_HEIGHT-.02, True, 55, 10),
        (2, 3.5, 9.47, False, 57, 10),
        (6.83, 20, FLOOR_HEIGHT-.02, True, 51, 10),
        (-6.83, 26, FLOOR_HEIGHT-.02, False, 42, 10),
        (6.83, 40, FLOOR_HEIGHT-.02, True, 64, 11),
        (-11.65, 11.85, 3.16, False, 42, 8),
    ):
        name = "Đèn hành lang" if warm else "Đèn tuýp"
        box(group, "Máng " + name, x, y, z-.07, 1.16, .20, .07, housing)
        box(group, name, x, y, z-.087, 1.04, .126, .023, warm_lens if warm else cool_lens)
        position = (x, y, z-.12)
        empty(name + " · web", group, position, zoneLampColor=0xffbf7d if warm else 0xb9e4d7,
              zoneLampPower=power, zoneLampRange=distance,
              zoneLampShadow=y in (-10.2, 3.5) and z < 4)
        data = bpy.data.lights.new(name, "SPOT")
        data.energy = power * .95
        data.color = (1, .67, .37) if warm else (.60, .86, .78)
        data.spot_size = 2.24
        data.spot_blend = .87
        data.shadow_soft_size = .22
        obj = bpy.data.objects.new(name, data)
        group.objects.link(obj)
        obj.location = position


def set_preview(scene, group):
    target = Vector((0, 9, 0))
    overview = camera(group, "Khu A · Từ trên cao", (46, -91, 153), target, ortho=152)
    camera(group, "Khu A · Từ mặt đất", (11.25, -16.85, 1.75), (-3.5, -5.0, 3.5), lens=26)
    camera(group, "KA-06 · Sảnh tầng 2", (-1, 4.3, CONNECTOR_SECOND_FLOOR+1.83), (-10, 3.5, CONNECTOR_SECOND_FLOOR+.95), lens=22)
    camera(group, "KA-06 · Tầng 3", (-13.8, 3.45, 8.03), (9, 3.7, 7.85), lens=22)
    camera(group, "KA-06 · Tầng trệt", (-6.2, 3.45, 1.90), (-13.2, 3.45, 1.55), lens=22)
    camera(group, "Phòng học mẫu", (-11.65, 16.52, 1.91), (-11.65, 7.1, 1.53), lens=19)
    scene.camera = overview
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100

    world = scene.world
    if world is None or not world.get(OWNER) or world.users > 1:
        world = bpy.data.worlds.new("Khu A · Trời đêm")
        world[OWNER] = True
        scene.world = world
    world.name = "Khu A · Trời đêm"
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()
    ambient = nodes.new("ShaderNodeBackground")
    ambient.inputs["Color"].default_value = (.29, .43, .64, 1)
    ambient.inputs["Strength"].default_value = .24
    sky = nodes.new("ShaderNodeBackground")
    sky.inputs["Color"].default_value = (.006, .010, .018, 1)
    ray = nodes.new("ShaderNodeLightPath")
    mix = nodes.new("ShaderNodeMixShader")
    links.new(ray.outputs["Is Camera Ray"], mix.inputs[0])
    links.new(ambient.outputs[0], mix.inputs[1])
    links.new(sky.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes.new("ShaderNodeOutputWorld").inputs["Surface"])

    moon_data = bpy.data.lights.new("Khu A · Ánh trăng", "SUN")
    moon_data.energy = .65
    moon_data.color = (.49, .66, 1)
    moon_data.angle = math.radians(10)
    moon = bpy.data.objects.new(moon_data.name, moon_data)
    group.objects.link(moon)
    moon.location = (-35, -25, 43)
    moon.rotation_euler = (-moon.location).to_track_quat("-Z", "Y").to_euler()

    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                view = area.spaces.active
                view.clip_end = 500
                view.shading.color_type = "MATERIAL"
                view.region_3d.view_perspective = "ORTHO"
                view.region_3d.view_location = target
                view.region_3d.view_rotation = overview.rotation_euler.to_quaternion()
                view.region_3d.view_distance = 146


# Walk proxies are derived again at export from the current world-space bounds.
WALLS = {"Dãy lớp học", "Dãy mái bạc đỏ", "Dãy mái đỏ", "Cánh dãy mái đỏ",
         "Khối mái sáng", "Cánh khối mái sáng", "Sảnh thấp khối mái sáng",
         "Mốc tròn giữa sân", "Bồn cây dài trong khối A", "Vườn nhỏ cạnh mái che", "Thân cây"}
FLOOR_SURFACES = {"Đường phía Tòa nhà Trung tâm", "Vỉa hè phía Khu A", "Nền cụm nhà phía đường",
                  "Lối đi quanh khối A", "Sân nhỏ ở chân khối A", "Sàn lối có mái che",
                  "Lối lát vào sân nhỏ", "Bệ tròn trong sân nhỏ", "Mặt lát quanh mốc tròn"}


def configure_walk_surfaces(root, hand):
    bpy.context.view_layer.update()
    replacements = {obj.get("ka_replaces") for obj in hand.all_objects}
    for obj in list(root.all_objects):
        if obj.type != "MESH":
            continue
        label = obj.name.split(".")[0]
        center = sum((Vector(v) for v in obj.bound_box), Vector()) / 8
        center = obj.matrix_world @ center
        obj["ka_id"] = f"{label}@{center.x:.2f},{center.y:.2f},{center.z:.2f}"
        if obj["ka_id"] in replacements:
            bpy.data.objects.remove(obj, do_unlink=True)
        elif label in WALLS or label.startswith("Cột "):
            obj["ka_walk"] = "wall"
        elif label in FLOOR_SURFACES or (label == "Sàn hành lang" and center.z < 1):
            obj["ka_walk"] = "floor"


def build():
    scene = bpy.context.scene
    remove_previous_build(scene)
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    root = bpy.data.collections.new("Khu A · Demo ngoại cảnh")
    root[OWNER] = True
    scene.collection.children.link(root)
    names = ("Đường và vòng ngoài", "Hội trường lớn", "Khoa Thời trang và Du lịch", "Nhà mái đỏ",
             "Sân nhỏ và đài phun nước", "Khối nối trước phía sân nhỏ", "Dãy lớp trái", "Sân cây dài",
             "Dãy lớp phải", "Khối nối sau")
    hand = next((c for c in scene.collection.children if c.get("ka_manual")), None)
    if hand is None:
        hand = collection("Khu A · Chi tiết chỉnh tay")
        hand["ka_manual"] = True
    zones = {}
    for code, name in enumerate(names, 1):
        key = f"KA-{code:02}"
        zones[code] = collection(f"{key} · {name}", root)
        manual = next((c for c in hand.children if c.get("ka_zone") == key), None)
        if manual is None:
            manual = collection(f"{key} · Tay · {name}", hand)
            manual["ka_zone"] = key
        elif code in (2, 3, 5, 6):
            manual.name = f"{key} · Tay · {name}"
    shared = collection("Khu A · Nền và mái chung", root)
    preview = collection("Khu A · Camera và ánh trăng", root)
    markers = collection("Khu A · Mốc đi bộ", root)
    ground, court = zones[1], zones[5]

    surfaces, tree_models, bench = campus_library()
    lawn, paver = surfaces["grass"], surfaces["paving"]
    concrete, wall = surfaces["paint"], surfaces["concrete"]
    brick, tile, stone = surfaces["brick"], surfaces["tile"], surfaces["stone"]
    asphalt = material("Nhựa đường", (.060, .066, .071), (.13, .14, .14), 2.0, .57, weather=True)
    glass = material("Kính xanh xám", (.087, .17, .20), roughness=.29)
    frame = material("Nhôm cửa nâu đậm", (.16, .12, .095))
    turquoise = material("Tôn xanh nhạt", (.15, .29, .30), (.24, .39, .42), 1.6, .48, weather=True)
    trim = material("Diềm tôn xanh", (.35, .49, .49))
    dark_red = material("Tôn đỏ cũ", (.22, .086, .061), (.38, .19, .13), .85)
    rusty = material("Tôn bạc loang đỏ", (.33, .14, .08), (.69, .66, .56), .90)
    pale = material("Tôn sáng", (.56, .68, .57), (.76, .81, .67), 1.45)
    water = material("Nước trong sân nhỏ", (.025, .11, .115), (.045, .17, .18), 5, .17)
    solar = material("Pin mặt trời", (.038, .097, .18), roughness=.23)

    box(shared, "Nền khuôn viên", 0, 8, -0.24, 210, 210, .24, lawn)
    box(ground, "Đường phía Tòa nhà Trung tâm", 0, -47, .003, 105, 7.2, .032, asphalt)
    box(ground, "Vỉa hè phía Khu A", 0, -42.2, .013, 93, 2.5, .060, paver)
    for x in range(-44, 45, 8):
        box(ground, "Vạch đường", x, -47, .037, 2.5, .11, .005, concrete)
    box(shared, "Nền cụm nhà phía đường", 0, -21.2, .012, 62, 39, .058, paver)
    box(shared, "Lối đi quanh khối A", 0, MAIN_LENGTH / 2, .012,
        MAIN_WIDTH + 4, MAIN_LENGTH + 3, .06, paver)
    court_length = MAIN_LENGTH - 2 * END_WIDTH
    court_width = MAIN_WIDTH - 2 * WING_WIDTH
    box(zones[8], "Bồn cây dài trong khối A", 0, MAIN_LENGTH / 2, .073,
        court_width - 2.6, court_length - 4.0, .125, lawn)
    long_building(zones, shared, (wall, concrete, glass, frame, turquoise, trim), brick, tile)

    palette = (wall, concrete, glass, frame)
    annex(zones[3], "Dãy mái bạc đỏ", -24.0, -15.0, 20.0, 21.0, 6.45, palette, rusty, 2.9)
    annex(zones[4], "Dãy mái đỏ", 25.6, -13.6, 22.0, 14.8, 6.45, palette, dark_red, 2.65)
    annex(zones[4], "Cánh dãy mái đỏ", 30.9, -22.0, 11.4, 4.9, 6.38, palette, dark_red, .94)
    box(zones[3], "Thân tum mái bạc đỏ", -24.0, -15.0, 8.0, 6.7, 8.0, 1.59, trim)
    hip_roof(zones[3], "Tum mái bạc đỏ", -24.0, -15.0, 7.0, 8.3, 9.59, .83, rusty)
    # The aerial views show broad silver sheets mixed with weathered red.
    silver = material("Tôn bạc cũ", (.54, .53, .44), (.68, .67, .56), 1.4)
    for obj in zones[3].objects:
        if obj.name in ("Mái Dãy mái bạc đỏ", "Tum mái bạc đỏ"):
            obj.data.materials.append(silver)
            for face in obj.data.polygons:
                face.material_index = int(face.index in (0, 1, 3))
    box(zones[4], "Thân tum mái đỏ", 25.6, -13.6, 8.2, 9.2, 4.8, 1.04, dark_red)
    hip_roof(zones[4], "Tum mái đỏ", 25.6, -13.6, 9.5, 5.1, 9.24, .68, dark_red)
    annex(zones[2], "Khối mái sáng", -1.0, -31.0, 23.0, 14.7, 7.04, palette, pale, 1.38)
    annex(zones[2], "Cánh khối mái sáng", -1.0, -31.0, 16.8, 20.4, 7.08, palette, pale, 1.32)
    annex(zones[2], "Sảnh thấp khối mái sáng", -1.0, -19.6, 12.1, 5.0, 5.65, palette, pale, .44)
    court_entrances(zones[2], zones[3], concrete, glass, frame)
    for row in range(2):
        for i in range(8):
            box(zones[2], "Tấm pin trên mái sảnh", -5.15 + i * .99, -18.56 - row * 1.29,
                6.13, .90, .62, .043, solar)

    box(court, "Sân nhỏ ở chân khối A", 0, -12.2, .074, 11.2, 13.5, .038, lawn)
    disc(court, "Bệ tròn trong sân nhỏ", 0, -12.6, .113, 3.54, .12, concrete)
    disc(court, "Mặt lát quanh mốc tròn", 0, -12.6, .232, 3.21, .035, paver)
    fountain(court, stone, water, frame)
    for x in (-7.6, 7.6):
        canopy(court, x, -9.2, 4.0, 10.7, 3.45, concrete, turquoise, tile, trigger=True)
    canopy(court, -12.2, -22.0, 8.6, 4.5, 3.45, concrete, turquoise, tile)
    box(court, "Vườn nhỏ cạnh mái che", -12.1, -13.0, .074, 4.2, 10.4, .064, lawn)
    box(court, "Lối lát vào sân nhỏ", 10.25, -26, .075, 2.9, 30.6, .017, paver)

    trees = [(-2.7, 13.0, 2.2), (1.8, 21, 2.55), (-2, 28, 2.1), (1.8, 35, 2.7),
             (-1.7, 43, 3.0), (1.3, 49, 2.45), (-3.55, -9.1, 1.72), (3.55, -16.6, 1.6),
             (-12.5, -14.8, 1.65), (-12.1, -9.7, 1.48), (-34, -32, 3.3), (30.5, -33, 2.9),
             (-24, -36, 2.6), (21.6, -34, 2.5), (39, -20, 3.25), (-40, -13, 2.8)]
    for side in (-1, 1):
        for i, y in enumerate((2, 12, 22, 33, 44, 55, 63)):
            trees.append((side * (20.8 + (i % 3) * 1.55), y, 2.9 + (i % 4) * .38))
    plant_trees(zones, trees, tree_models)
    courtyard_details(zones[8], court, bench, stone, frame)
    photo_details(zones, surfaces, bench)
    walk_limits(markers, -44, 44, -50, 65)
    view_marker(markers, "via-he", (12, -42.2, 1.763), (12, -16, 1.763))
    view_marker(markers, "san-nho", (7.6, -15.5, 1.76), (7.6, -4, 1.76))
    view_marker(markers, "lop-mau", (-11.65, 16.52, 1.91), (-11.65, 7.1, 1.53))
    view_marker(markers,"tret-06",(-9.7,2.6,1.91),(-13.5,2.6,2.25))
    view_marker(markers,"tang-3-06",(-10,3.5,8.13),(9,3.5,7.95))
    view_marker(markers,"tang-2-06",(-1,4.3,CONNECTOR_SECOND_FLOOR+1.83),(-10,3.5,CONNECTOR_SECOND_FLOOR+.95))
    view_marker(markers, "san-cay", (5.85, 17, 1.76), (0, 33, 2.1))
    empty("Nền âm sân nhỏ", court, (0, -12.6, 2.1), zoneSound="insects")
    night_fixtures(collection("Khu A · Đèn đêm", root), frame)
    configure_walk_surfaces(root, hand)
    set_preview(scene, preview)


if __name__ == "__main__":
    build()
