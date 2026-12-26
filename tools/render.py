import math
import os
import re
from math import radians

import bpy as b
from mathutils import Matrix, Vector

b.ops.wm.read_factory_settings(use_empty=True)
sc = b.context.scene
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/hardware/B2/"
with open(root + "Q4B.kicad_pcb", encoding="utf-8") as source:
    pcb = source.read()


def mat(name, c, r=0.38, m=0):
    a = b.data.materials.new(name)
    a.use_nodes = True
    bs = a.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = tuple((j / 255) ** 2.2 for j in bytes.fromhex(c)) + (1,)
    bs.inputs["Roughness"].default_value = r
    bs.inputs["Metallic"].default_value = m
    return a


green = mat("solder mask", "096149", 0.28)
edge = mat("epoxy", "526644")
cu = mat("trace", "287859")
dark = mat("polymer", "202831")
body = mat("housing", "ebe8d9")
metal = mat("tin", "b8c0c5", 0.28, 0.85)
gold = mat("pad", "ebb966", 0.3, 0.73)
black = mat("chip", "181b21")
ink = mat("ink", "eef2ee")
base = mat("guide", "354250")
rub = mat("shrink", "171c24", 0.52)
paper = mat("studio", "c7d1da", 0.64)
wire = [
    mat("wire" + str(i), c)
    for i, c in enumerate(
        ["252931", "825036", "cb681c", "20945b", "1370b8", "dc5894", "a32a26", "87898e", "e5c32b"]
    )
]
rear = False


def pos(x, y, z):
    return (y - 44, x - 18, 1.6 - z if rear else z)


def finish(o, ma, be=0):
    o.data.materials.append(ma)
    if be:
        a = o.modifiers.new("edge", "BEVEL")
        a.width = be
        a.segments = 4
        a.harden_normals = True
        o.modifiers.new("normals", "WEIGHTED_NORMAL")
    return o


def box(x, y, z, w, l, h, ma, e=0.04):
    b.ops.mesh.primitive_cube_add(size=1, location=pos(x, y, z))
    o = b.context.object
    for v in o.data.vertices:
        v.co.x *= l
        v.co.y *= w
        v.co.z *= h
    return finish(o, ma, e)


def dot(x, y, z, r, ma, h=0.08):
    b.ops.mesh.primitive_cylinder_add(vertices=32, radius=r, depth=h, location=pos(x, y, z))
    return finish(b.context.object, ma, 0.015)


def path(pts, rad, ma):
    a = b.data.curves.new("lead", "CURVE")
    a.dimensions = "3D"
    a.bevel_depth = rad
    a.bevel_resolution = 3
    a.resolution_u = 10
    s = a.splines.new("BEZIER")
    s.bezier_points.add(len(pts) - 1)
    for p, v in zip(s.bezier_points, pts):
        p.co = pos(*v)
        p.handle_left_type = "AUTO"
        p.handle_right_type = "AUTO"
    o = b.data.objects.new("lead", a)
    sc.collection.objects.link(o)
    o.data.materials.append(ma)


def label(x, y, z, s, size, ma=ink, rot=90):
    a = b.data.curves.new("ink", "FONT")
    a.body = s
    a.align_x = "CENTER"
    a.align_y = "CENTER"
    a.size = size
    a.extrude = 0.004
    o = b.data.objects.new("mark", a)
    sc.collection.objects.link(o)
    o.data.materials.append(ma)
    o.location = pos(x, y, z)
    o.rotation_euler.z = radians(-rot if rear else rot)
    if rear:
        o.rotation_euler.x = math.pi


def tray(p):
    b.ops.wm.stl_import(filepath=root + "mechanical/" + p + ".stl")
    o = b.context.object
    for v in o.data.vertices:
        v.co = pos(*v.co)
    for f in o.data.polygons:
        f.flip()
    finish(o, base, 0.18)


tray("base")
tray_object = b.context.object
box(18, 21.5, 0.8, 20, 43, 1.6, edge, 0.13)
via = re.search(r"\(via \(at ([\d.]+) ([\d.]+)\)", pcb)
vx, vy = float(via[1]) - 80, float(via[2]) - 60
for rear in [False, True]:
    box(18, 21.5, 1.575, 19.95, 42.95, 0.075, green, 0.02)
    dot(vx, vy, 1.62, 0.35, cu, 0.025)
    dot(vx, vy, 1.64, 0.15, green, 0.02)
for idx, t in enumerate(pcb.split("\n\t(segment")[1:]):
    rear = '(layer "B.Cu")' in t[:150]
    x, y, u, v, w = map(float, re.findall(r"[-\d.]+", t[: t.index("(layer")]))
    # One rounded strip per segment. Stagger display surfaces at joints.
    theta = math.atan2(v - y, u - x)
    vertices = []
    for a, c, offset in [(u, v, 0), (x, y, math.pi)]:
        for i in range(17):
            phi = theta + offset + math.pi * (i / 16 - 0.5)
            vertices.append(
                pos(a - 80 + w / 2 * math.cos(phi), c - 60 + w / 2 * math.sin(phi), 1.617 + 0.0001 * idx)
            )
    mesh = b.data.meshes.new("track")
    mesh.from_pydata(vertices, [], [list(range(len(vertices)))[:: 1 if rear else -1]])
    trace = b.data.objects.new("track", mesh)
    sc.collection.objects.link(trace)
    finish(trace, cu)
for t in pcb.split("\n\t(gr_text ")[1:]:
    rear = '"B.SilkS"' in t.split("(uuid")[0]
    name, x, y = re.search(r'"([^"]+)"\s*\(at ([\d.]+) ([\d.]+)', t).groups()
    label(float(x) - 80, float(y) - 60, 1.64, name, 1.02)
pl = {}
back = set()
for t in pcb.split("\n\t(footprint ")[1:]:
    ref = re.search(r'property "Reference" "(.*?)"', t)[1]
    rear = '(layer "B.Cu")' in t[:100]
    if rear:
        back.add(ref)

    def at(u):
        return list(map(float, re.search(r"\(at ([-\d.]+) ([-\d.]+)", u).groups()))

    x, y = at(t)
    x -= 80
    y -= 60
    angle = list(map(float, re.search(r"\(at ([^)]+)", t)[1].split()))[2:]

    def locate(dx, dy, angle=angle, x=x, y=y):
        if angle == [-90]:
            return x - dy, y + dx
        if angle == [180]:
            return x - dx, y - dy
        return x + dx, y + dy

    label(*locate(*at(t[t.index('property "Reference"') :])), 1.64, ref, 1.03)
    pl[ref] = {}
    for p in t.split('\n\t\t(pad "')[1:]:
        i = int(p.split('"')[0])
        u, v = locate(*at(p))
        pl[ref][i] = (u, v)
        w, h = map(float, re.search(r"\(size ([\d.]+) ([\d.]+)", p).groups())
        if angle == [-90]:
            w, h = h, w
        if "thru_hole" in p[:40]:
            for rear in (True, False):
                dot(u, v, 1.655, w / 2, gold)
                dot(u, v, 1.71, float(re.search(r"\(drill ([\d.]+)", p)[1]) / 2, dark, 0.035)
        else:
            box(u, v, 1.68, w, h, 0.11, gold)
bare_parts = list(sc.objects)
for ref, p in pl.items():
    rear = ref in back
    if ref.startswith("J"):
        if ref != "J1":
            continue
        for u, v in p.values():
            dot(u, v, 1.76, 0.51, metal, 0.22)
            dot(u, v, -0.22, 0.52, metal, 0.48)
        continue
    x = sum(a[0] for a in p.values()) / len(p)
    y = sum(a[1] for a in p.values()) / len(p)
    if ref == "U1":
        box(x, y, 2.94, 4.45, 3.7, 2.04, black, 0.16)
        label(x, y, 3.97, "618A", 0.81, body)
        dot(x + 1.53, y + 1.21, 3.97, 0.23, body)
        for u, v in p.values():
            path([(u, v, 1.95), (u * 0.79 + x * 0.21, v, 2.17), ((x + u) / 2, v, 2.5)], 0.18, metal)
    elif ref == "Q1":
        box(x, y + 0.24, 2.35, 2.9, 1.38, 1.05, black, 0.08)
        label(x, y + 0.24, 2.89, "84", 0.65)
        for u, v in p.values():
            box(u, (v + y) / 2, 1.98, 0.42, 1.28, 0.22, metal)
    elif ref.startswith("R"):
        is_input = ref in ["R1", "R2"]
        w, l = (1.57, 3.18)
        for a in (-1, 1):
            box(x, y + a * l * 0.433, 2.06, w, l * 0.23, 0.51, metal)
        box(x, y, 2.07, w, l * 0.73, 0.53, black)
        label(x, y, 2.355, ("332" if is_input else "473" if ref == "R3" else "103"), 0.62, ink, 0)
    else:
        w, l = (1.54, 2.65)
        for u, v in p.values():
            box(u, (v + y) / 2, 1.85, 0.76, 1.93, 0.22, metal)
        box(x, y, 2.42, w, l, 1.2, black, 0.12)
        box(
            x + (0.82 if w > l else 0),
            y + (0 if w > l else 0.82),
            3.03,
            0.24 if w > l else w - 0.12,
            0.24 if w < l else l - 0.12,
            0.03,
            body,
        )
rear = False
# hollow J1 shroud and two rows of contacts
for z in [2.03, 9.47]:
    box(18, 5, z, 20, 11, 0.86, body, 0.12)
for x in [8.45, 27.55]:
    box(x, 5, 5.75, 0.9, 11, 7.6, body, 0.1)
box(18, 9.65, 5.75, 19.4, 1.9, 7.65, body, 0.1)
for x in (9, 27):
    box(x, 5.3, 10.13, 0.7, 8, 0.5, body)
for x in [15, 21]:
    box(x, 4, 10.37, 1.05, 6, 1.05, body)
box(18, 2.1, 10.54, 6.9, 1.65, 0.76, body)
for i, (x, y) in pl["J1"].items():
    z = 6.8 if i % 2 else 4.8
    box(x, (y + 1.6) / 2, z, 0.48, y - 1.6, 0.48, metal)
    box(x, y, (z + 1.7) / 2, 0.48, 0.48, z - 1.3, metal)
populated = list(sc.objects)
# female crimp housing
box(18, 71.5, 1.5, 20, 9, 8.2, body, 0.18)
for x in range(10, 27, 2):
    for z in [0.5, 2.5]:
        box(x, 76.07, z, 1.45, 0.21, 1.44, dark)
        box(x, 76.24, z, 0.85, 0.06, 0.8, metal)
        box(x, 76.28, z, 0.52, 0.04, 0.51, black)
for x in range(8, 29, 2):
    box(x, 77, 1.5, 0.42, 2.1, 7.85, body)
for z in [-1.2, 1.5, 4.2]:
    box(18, 77, z, 20, 2.1, 0.44 if z == 1.5 else 2.4, body)
for x in [15, 21]:
    box(x, 71, 6.23, 1.05, 7, 1.65, body)
box(18, 70, 6.84, 7.1, 9, 0.8, body)
box(18, 72, 7.55, 5.9, 1.7, 0.88, body)
cols = {1: 0, 17: 0, 2: 1, 14: 1, 4: 2, 6: 3, 7: 4, 8: 5, 9: 5, 11: 4, 10: 6, 13: 7, 15: 7, 16: 2, 18: 3}
for i, (x, y) in pl["J2"].items():
    dot(x, y, 1.72, 0.58, metal, 0.25)
    u = 26 - 2 * ((i - 1) // 2)
    z = 2.55 if i % 2 else 0.4
    mid = 4.0 + (40.2 - y) * 0.60
    path(
        [
            (x, y, 1.75),
            (x, y, 3.2),
            (x, y + 2.3, mid),
            (u * 0.52 + x * 0.48, 51, mid - 0.4),
            (u, 63, z),
            (u, 67.5, z),
        ],
        0.54,
        wire[cols[i]],
    )
jx, jy = pl["J3"][1]
dot(jx, jy, 1.72, 0.73, metal, 0.25)
path(
    [(jx, jy, 1.76), (jx, jy, 4.0), (17, 18.6, 6.7), (8, 16.5, 7), (5, 12, 6.7), (4, -9, 5)],
    0.65,
    wire[8],
)
box(18, 37, -4.6, 600, 600, 1, paper, 0)


def focus(o, p):
    o.rotation_euler = (Vector(p) - o.location).to_track_quat("-Z", "Y").to_euler()


for xyz, pow, size in [
    ((-25, -50, 97), 130000, 85),
    ((60, 44, 65), 85000, 55),
    ((-80, 24, 29), 46000, 45),
]:
    b.ops.object.light_add(type="AREA", location=xyz)
    a = b.context.object
    a.data.energy = pow
    a.data.shape = "DISK"
    a.data.size = size
    focus(a, (0, 0, 0))
sc.world = b.data.worlds.new("studio")
sc.world.color = (0.45, 0.5, 0.58)
sc.render.engine = "CYCLES"
sc.cycles.samples = 4
sc.cycles.use_denoising = True
sc.render.resolution_x = 1600
sc.render.resolution_y = 850
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
b.ops.object.camera_add()
cam = b.context.object
sc.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = 115


def render(n, xyz):
    cam.location = xyz
    focus(cam, (-9, 0, 3))
    sc.render.filepath = os.getcwd() + "/" + n + (".png" if n == "B2_inline" else ".jpg")
    b.ops.render.render(write_still=True)


for obj in sc.objects:
    if obj.type not in ("CAMERA", "LIGHT") and obj.data.materials and obj.data.materials[0] != paper:
        obj.hide_render = obj not in bare_parts or obj == tray_object
sc.render.resolution_x = 820
sc.render.resolution_y = 1500
cam.location = (-22.5, 0, 120)
cam.rotation_euler = (0, 0, radians(90))
cam.data.ortho_scale = 47
sc.render.filepath = os.getcwd() + "/PCB.png"
b.ops.render.render(write_still=True)
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 94


def detail(side):
    sc.render.filepath = os.getcwd() + "/B2_" + side + ".jpg"
    b.ops.render.render(write_still=True)


for obj in populated:
    if obj != tray_object:
        obj.hide_render = False
detail("front")
b.context.view_layer.update()
flip = Matrix.Translation((0, 0, 1.6)) @ Matrix.Rotation(math.pi, 4, "X")
saved = {o: o.matrix_world.copy() for o in populated if o != tray_object}
for o, m in saved.items():
    o.matrix_world = flip @ m
# Place the studio floor below the inverted connector.
floor = next(o for o in sc.objects if o.type == "MESH" and o.data.materials[0] == paper)
floor.location.z -= 8
detail("back")
floor.location.z += 8
for o, m in saved.items():
    o.matrix_world = m
for obj in sc.objects:
    obj.hide_render = False
sc.render.resolution_x = 1600
sc.render.resolution_y = 850
sc.render.image_settings.file_format = "PNG"
cam.data.ortho_scale = 102
render("B2_inline", (-9, -0.01, 165))
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 94
sc.render.use_file_extension = False
render("B2_open", (-43, -98, 168))
tray("cover")
box(18, 37.5, 3.7, 24.64, 30, 16.6, rub, 0.65)
cam.data.ortho_scale = 114
render("B2_sleeve", (48, -121, 117))
