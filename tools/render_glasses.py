"""Blender: renders the sunglasses (icon still + put-on animation).
   blender -b --factory-startup -P tools/render_glasses.py -- OUTDIR [icon|anim|test]"""
import bpy, sys, math, os
from mathutils import Vector
out, what = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
try:
    pr = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "HIP", "CUDA"):
        try:
            pr.compute_device_type = kind
            pr.get_devices()
            if any(d.type == kind for d in pr.devices):
                for d in pr.devices:
                    d.use = d.type == kind
                sc.cycles.device = "GPU"
                print("GPU", kind)
                break
        except TypeError:
            pass
except Exception as e:
    print(e)
sc.cycles.samples = 40
sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "Standard"


def mat(name, color, rough, metal=0, emit=None, alpha=1.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Alpha"].default_value = alpha
    b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*emit[0], 1)
        b.inputs["Emission Strength"].default_value = emit[1]
    return m


ACETATE = mat("acetate", (0.006, 0.006, 0.008), 0.14, coat=1.0)
STEEL = mat("steel", (0.75, 0.76, 0.8), 0.2, 1.0)
LENS = mat("lens", (0.05, 0.002, 0.002) if what == "icon" else (0.012, 0.004, 0.005), 0.03,
           emit=((1, 0.03, 0.01), 0.35) if what == "icon" else None, alpha=1.0 if what == "icon" else 0.86, coat=1.0)
root = bpy.data.objects.new("glasses", None)
sc.collection.objects.link(root)
N = 96


def wrap(x):                       # front is gently curved around the face
    return 0.085 * x * x


def outline(grow=0.0, side=1):
    """Lens contour (classic square-ish shape, higher at the outer corner)."""
    pts = []
    for i in range(N):
        a = 2 * math.pi * i / N
        c, s = math.cos(a), math.sin(a)
        e = 2 / 3.1
        x = math.copysign(abs(c) ** e, c) * 1.0
        z = math.copysign(abs(s) ** e, s) * 0.74
        x *= 1 + 0.15 * (z / 0.74)                         # wider on top
        z += (0.13 * x + 0.03 * x * x) if z > 0 else 0.10 * x - 0.02
        k = 1 + grow / 0.87
        pts.append((side * (1.38 + x * (1 + grow)), z * (1 + grow / 0.74)))
    return pts


def add(name, verts, faces, m, bevel=0.0, smooth=True, sub=0):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    o.parent = root
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    o.select_set(False)
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments, b.limit_method, b.angle_limit = bevel, 4, "ANGLE", math.radians(40)
    if sub:
        q = o.modifiers.new("s", "SUBSURF")
        q.levels = q.render_levels = sub
    for p in me.polygons:
        p.use_smooth = smooth
    return o


for side in (1, -1):
    inn, outr = outline(0, side), outline(0.17, side)
    T = 0.16
    V = [(x, wrap(x) - T / 2, z) for x, z in inn] + [(x, wrap(x) - T / 2, z) for x, z in outr] + \
        [(x, wrap(x) + T / 2, z) for x, z in inn] + [(x, wrap(x) + T / 2, z) for x, z in outr]
    F = []
    for i in range(N):
        j = (i + 1) % N
        F += [(i, j, N + j, N + i), (2 * N + i, 3 * N + i, 3 * N + j, 2 * N + j),
              (N + i, N + j, 3 * N + j, 3 * N + i), (i, 2 * N + i, 2 * N + j, j)]
    add("rim", V, F, ACETATE, 0.035)
    # domed lens
    R = 10
    V, F = [(side * 1.38, wrap(1.38) - 0.085, 0.0)], []
    for r in range(1, R + 1):
        k = r / R
        for x, z in outline(0.02, side):
            x = side * 1.38 + (x - side * 1.38) * k
            V.append((x, wrap(x) - 0.085 * (1 - k * k), z * k))
    F += [(0, 1 + i, 1 + (i + 1) % N) for i in range(N)]
    for r in range(R - 1):
        for i in range(N):
            j = (i + 1) % N
            F.append((1 + r * N + i, 1 + (r + 1) * N + i, 1 + (r + 1) * N + j, 1 + r * N + j))
    add("lens", V, F, LENS)
    # temple: hinge block, then a tapering arm that bends down behind the ear
    path = [(2.64, 0.44, .55, .16, .20), (2.74, 0.62, .54, .14, .19), (2.79, 1.2, .50, .10, .17), (2.78, 2.6, .42, .085, .14),
            (2.69, 4.0, .28, .085, .13), (2.66, 4.7, .10, .085, .14), (2.62, 5.3, -.30, .08, .15), (2.59, 5.7, -.72, .06, .12)]
    P = [Vector(p) for p in path]
    fine = []
    for i in range(len(P) - 1):                             # smooth spline through the points
        p0, p1, p2, p3 = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for q in range(8):
            u = q / 8
            fine.append(0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3))
    path = fine + [P[-1]]
    V, F = [], []
    for x, y, z, a, b in path:
        V += [(side * (x + sx * a), y, z + sz * b) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(len(path) - 1):
        for k in range(4):
            l = (k + 1) % 4
            F.append((i * 4 + k, i * 4 + l, i * 4 + 4 + l, i * 4 + 4 + k))
    F += [(0, 1, 2, 3), tuple(len(V) - 4 + k for k in range(4))]
    add("temple", V, F, ACETATE, 0.03)
    for dz in (-0.06, 0.06):        # two rivets
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.038, location=(side * 2.60, wrap(2.60) - 0.085, 0.60 + dz * 1.1))
        q = bpy.context.object
        q.scale = (1.5, 0.5, 0.8)
        q.data.materials.append(STEEL)
        q.parent = root
# bridge
V, F, M = [], [], 14
for i in range(M + 1):
    x = -0.20 + 0.40 * i / M
    zc = 0.33 + 0.10 * math.cos(x / 0.20 * math.pi / 2)
    V += [(x, wrap(x) + sy * 0.078, zc + sz * (0.15 - 0.05 * math.cos(x / 0.20 * math.pi / 2))) for sy, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
for i in range(M):
    for k in range(4):
        l = (k + 1) % 4
        F.append((i * 4 + k, i * 4 + l, i * 4 + 4 + l, i * 4 + 4 + k))
F += [(0, 1, 2, 3), tuple(M * 4 + k for k in range(4))]
add("bridge", V, F, ACETATE, 0.04)

# studio light (only visible as reflections)
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (0.03, 0.03, 0.035, 1)


def light(loc, size, power, color, at=(0, 0, 0)):
    l = bpy.data.lights.new("l", "AREA")
    l.shape, l.size, l.size_y, l.energy, l.color = "RECTANGLE", size[0], size[1], power, color
    o = bpy.data.objects.new("l", l)
    sc.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


light((-5, -7, 6), (7, 1.4), 900, (1, 1, 1))
light((6, -6, 2.5), (1.0, 6), 500, (1, 0.25, 0.18))
light((0, 3, 7), (8, 2), 1100, (0.8, 0.9, 1))
light((0, -4, 7), (10, 1), 900, (1, 1, 1))
light((0, 9, 3), (9, 2.5), 500, (1, 0.5, 0.42))
light((-7, 2, -1), (1, 5), 260, (1, 0.2, 0.15))

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.clip_start = 0.01

if what == "icon":
    cam.location = (0, -13, 0.0)
    cam.rotation_euler = (math.pi / 2, 0, 0)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 6.1
    root.rotation_euler = (0, 0, 0)
    root.location = (0, 0, -0.03)
    sc.cycles.samples = 128
    sc.render.resolution_x = sc.render.resolution_y = 1024
    sc.render.filepath = os.path.join(out, "glasses.png")
    bpy.ops.render.render(write_still=True)
else:
    # the camera is your eyes: looking along +Y... glasses swing round and slide onto the face
    cam.location = (0, 0, 0)
    cam.rotation_euler = (math.pi / 2, 0, 0)
    cam.data.lens = 26
    sc.render.resolution_x, sc.render.resolution_y = 1440, 810
    sc.render.fps = 30
    FR = 62
    sm = lambda a, b, x: (lambda k: k * k * (3 - 2 * k))(min(1, max(0, (x - a) / (b - a))))
    frames = range(FR) if what == "anim" else (4, 14, 24, 40, 56)
    for f in frames:
        t = f / (FR - 1)
        turn = sm(0.16, 0.56, t)
        go = max(0, (t - 0.50) / 0.50)
        go = go ** 2.1
        dist = 9.5 - 3.3 * sm(0, 0.22, t) + 2.6 * turn * (1 - go)
        y = dist * (1 - go) + 0.52 * go
        root.location = (0, y, -0.55 * (1 - sm(0, 0.25, t)) - 0.9 * math.sin(math.pi * turn) * 0.35 + 0.16 * go)
        # front faces the viewer first (-Y); after the turn the arms (+Y side) point at the viewer
        root.rotation_euler = (0.10 * (1 - go) * math.sin(t * 5), 0.10 * math.sin(math.pi * turn), math.pi * turn + 0.35 * (1 - sm(0, 0.2, t)))
        next(n for n in LENS.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"].default_value = 0.9 - 0.42 * sm(0.55, 0.9, t)
        sc.render.filepath = os.path.join(out, f"g{f:03d}.png")
        bpy.ops.render.render(write_still=True)
