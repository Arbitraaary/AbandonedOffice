"""Lab 6 extra props for the abandoned office: ceiling fan with a bent blade (skeletal, spin animation),
EXIT sign over the lobby entrance, cast-iron radiator.
python3.11 build.py -- <out_dir> [asset ...]
For every asset: <Asset>/<Asset>.blend (editable: live modifiers, node materials, armature + action for the fan),
then the export copy is baked into T_<Asset>_{BC,ORM,N}.png and written as SM_/SK_<Asset>.fbx."""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nodes import mat_new, G

args = sys.argv[sys.argv.index("--") + 1:]
OUT = args[0]
ONLY = set(args[1:]) or {"Radiator", "ExitSign", "CeilingFan"}
RES = 1024


# ------------------------------------------------------------------ scene helpers
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    return sc


def deselect():
    for o in bpy.context.view_layer.objects:
        if o: o.select_set(False)


def activate(o):
    deselect(); o.select_set(True); bpy.context.view_layer.objects.active = o


def add_mesh(name, bm, mats, smooth=False):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(m)
    for p in me.polygons: p.use_smooth = smooth
    return ob


def cube(name, size, loc, mat):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    ob = add_mesh(name, bm, mat); ob.location = loc; return ob


def cylinder(name, r, depth, loc, mat, axis='Z', segs=24, r2=None, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    ob = add_mesh(name, bm, mat, smooth=True)
    ob.location = loc
    if axis == 'X': ob.rotation_euler = (0, math.pi / 2, 0)
    if axis == 'Y': ob.rotation_euler = (math.pi / 2, 0, 0)
    if rot: ob.rotation_euler = rot
    return ob


def bevel(ob, width, seg=2):
    md = ob.modifiers.new("Bevel", 'BEVEL'); md.width = width; md.segments = seg; md.limit_method = 'ANGLE'
    return md


def smooth_by_angle(ob):
    """sharp edges stay flat, curved surfaces smooth (Blender 4.1+ replacement of auto smooth)"""
    activate(ob)
    try: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    except Exception: pass


# ------------------------------------------------------------------ materials (the same node set as in the MTD labs)
def m_plain(name, col, rough, metal=0.0):
    m, nt, b = mat_new(name)
    b.inputs["Base Color"].default_value = col + (1,) if len(col) == 3 else col
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    return m


def m_rusty(name, paint, rust, scale, amount, rough=(0.45, 0.85), metal=0.0, bump=0.35):
    """Noise Texture -> Color Ramp gives the rust spots; they mix the paint and the rust colours,
    drive the roughness and feed a Bump node"""
    m, nt, b = mat_new(name); g = G(nt)
    tc = g.n("ShaderNodeTexCoord")
    nz = g.n("ShaderNodeTexNoise", Scale=scale, Detail=12.0, Roughness=0.62); g.L(tc.outputs["Object"], nz.inputs[0])
    cr = g.n("ShaderNodeValToRGB"); g.L(nz.outputs[0], cr.inputs[0])
    cr.color_ramp.elements[0].position = 0.62 - amount; cr.color_ramp.elements[0].color = (0, 0, 0, 1)
    cr.color_ramp.elements[1].position = 0.66 - amount; cr.color_ramp.elements[1].color = (1, 1, 1, 1)
    fine = g.n("ShaderNodeTexNoise", Scale=scale * 8, Detail=6.0); g.L(tc.outputs["Object"], fine.inputs[0])
    rc = g.mixc(fine.outputs[0], tuple(rust), tuple(v * 0.55 for v in rust[:3]) + (1,))
    pc = g.mixc(fine.outputs[0], tuple(paint), tuple(v * 0.88 for v in paint[:3]) + (1,))
    g.L(g.mixc(cr.outputs[0], pc, rc), b.inputs["Base Color"])
    g.L(g.mixf(cr.outputs[0], rough[0], rough[1]), b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = metal
    bp = g.n("ShaderNodeBump", Strength=bump, Distance=0.002)
    g.L(g.math('ADD', cr.outputs[0], g.math('MULTIPLY', fine.outputs[0], 0.4)), bp.inputs["Height"])
    g.L(bp.outputs[0], b.inputs["Normal"])
    return m


def m_dusty(name, col, rough, metal=0.0, dust=0.35, scale=9.0):
    m, nt, b = mat_new(name); g = G(nt)
    tc = g.n("ShaderNodeTexCoord")
    nz = g.n("ShaderNodeTexNoise", Scale=scale, Detail=8.0); g.L(tc.outputs["Object"], nz.inputs[0])
    cr = g.n("ShaderNodeValToRGB"); g.L(nz.outputs[0], cr.inputs[0])
    cr.color_ramp.elements[0].position = 0.45; cr.color_ramp.elements[1].position = 0.75
    fac = g.math('MULTIPLY', cr.outputs[0], dust)
    g.L(g.mixc(fac, tuple(col) + (1,), (0.30, 0.28, 0.24, 1)), b.inputs["Base Color"])
    g.L(g.mixf(fac, rough, 0.9), b.inputs["Roughness"]); b.inputs["Metallic"].default_value = metal
    return m


def m_glow(name, col, strength):
    m, nt, b = mat_new(name)
    b.inputs["Base Color"].default_value = col + (1,)
    b.inputs["Emission Color"].default_value = col + (1,); b.inputs["Emission Strength"].default_value = strength
    b.inputs["Roughness"].default_value = 0.3
    return m


# ------------------------------------------------------------------ assets (metres)
def build_radiator():
    """10-section cast iron radiator, 2 cm off the wall. Pivot: floor, wall plane, centre. Front = -Y."""
    paint = m_rusty("M_Radiator_Paint", (0.78, 0.74, 0.64, 1), (0.30, 0.13, 0.05, 1), 6.0, 0.06)
    pipe = m_rusty("M_Radiator_Pipe", (0.20, 0.20, 0.19, 1), (0.26, 0.11, 0.04, 1), 9.0, 0.12, metal=0.3)
    brass = m_dusty("M_Radiator_Valve", (0.62, 0.45, 0.20), 0.35, 1.0, 0.5)
    red = m_rusty("M_Radiator_Handle", (0.45, 0.06, 0.05, 1), (0.22, 0.09, 0.04, 1), 14.0, 0.05)
    n, step, w = 10, 1.15, 0.06
    total = (n - 1) * w * step + w
    x0 = -total / 2 + w / 2
    sec = cube("Section", (w, 0.08, 0.55), (x0, -0.06, 0.375), paint)
    # a groove down the front and the back of every section: Inset + Extrude inwards
    bm = bmesh.new(); bm.from_mesh(sec.data)
    faces = [f for f in bm.faces if abs(f.normal.y) > 0.9]
    r = bmesh.ops.inset_individual(bm, faces=faces, thickness=0.018, depth=-0.012)
    bm.to_mesh(sec.data); bm.free()
    bevel(sec, 0.008, 3)
    arr = sec.modifiers.new("Array", 'ARRAY'); arr.count = n; arr.relative_offset_displace = (step, 0, 0)
    sec.modifiers.move(1, 0)                                         # Array first, Bevel after it
    for z in (0.16, 0.59):
        cylinder("Header_%d" % int(z * 100), 0.022, total + 0.03, (0, -0.06, z), paint, axis='X', segs=16)
    xe = total / 2
    cylinder("InletPipe", 0.016, 0.07, (xe + 0.05, -0.06, 0.16), pipe, axis='X', segs=12)
    cylinder("Valve", 0.026, 0.045, (xe + 0.035, -0.06, 0.16), brass, axis='X', segs=16)
    cylinder("ValveStem", 0.006, 0.05, (xe + 0.035, -0.06, 0.205), brass, segs=8)
    h = cylinder("ValveHandle", 0.03, 0.012, (xe + 0.035, -0.06, 0.235), red, segs=20)
    bevel(h, 0.003, 2)
    cylinder("DownPipe", 0.016, 0.17, (xe + 0.085, -0.06, 0.075), pipe, segs=12)
    elbow = bpy.data.objects.new("Elbow", bpy.data.meshes.new("Elbow")); bpy.context.scene.collection.objects.link(elbow)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.019)
    bm.to_mesh(elbow.data); bm.free(); elbow.data.materials.append(pipe); elbow.location = (xe + 0.085, -0.06, 0.16)
    for p in elbow.data.polygons: p.use_smooth = True
    cylinder("AirVent", 0.008, 0.03, (-xe - 0.015, -0.06, 0.59), brass, axis='X', segs=10)
    for x in (-0.22, 0.22):
        b = cube("Bracket", (0.03, 0.04, 0.025), (x, -0.02, 0.62), pipe); bevel(b, 0.003, 1)
    for o in bpy.context.scene.objects:
        if o.type == 'MESH' and o.name.startswith(("Header", "Inlet", "Valve", "Down", "AirVent")): smooth_by_angle(o)
    return dict(name="Radiator", static=True, glow=[])


def build_exit():
    """EXIT box sign, hangs crooked on its last screw. Pivot: centre of the back face. Front = -Y."""
    body = m_dusty("M_Exit_Housing", (0.80, 0.80, 0.76), 0.45, 0.0, 0.5)
    panel = m_glow("M_ExitGlow_Panel", (0.02, 0.55, 0.15), 2.0)
    letters = m_glow("M_ExitGlow_Letters", (0.95, 1.0, 0.95), 4.0)
    metal = m_plain("M_Exit_Screw", (0.5, 0.5, 0.5), 0.35, 1.0)
    root = bpy.data.objects.new("ExitSign", None); bpy.context.scene.collection.objects.link(root)
    hs = cube("Housing", (0.36, 0.07, 0.16), (0, -0.035, 0), body); bevel(hs, 0.008, 3)
    pn = cube("Panel", (0.33, 0.006, 0.13), (0, -0.0715, 0), panel)
    cu = bpy.data.curves.new("ExitText", 'FONT'); cu.body = "EXIT"; cu.size = 0.095
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    tx = bpy.data.objects.new("Letters", cu); bpy.context.scene.collection.objects.link(tx)
    tx.data.materials.append(letters)
    tx.location = (0, -0.0745, 0); tx.rotation_euler = (math.pi / 2, 0, 0)
    sd = tx.modifiers.new("Solidify", 'SOLIDIFY'); sd.thickness = 0.003; sd.offset = 1.0
    sw = cylinder("Screw", 0.008, 0.012, (-0.155, -0.004, 0.06), metal, axis='Y', segs=12)
    hole = cylinder("ScrewHole", 0.005, 0.004, (0.155, -0.0705, 0.06), m_plain("M_Exit_Hole", (0.03, 0.03, 0.03), 0.9))
    hole.rotation_euler = (math.pi / 2, 0, 0)
    for o in (hs, pn, tx, sw, hole):
        o.parent = root
    root.rotation_euler = (0, math.radians(-6.0), 0)                      # crooked: turned around the left screw
    root.location = Vector((-0.155, 0, 0.06)) - Matrix.Rotation(math.radians(-6), 3, 'Y') @ Vector((-0.155, 0, 0.06))
    return dict(name="ExitSign", static=True, glow=["M_ExitGlow_Panel", "M_ExitGlow_Letters"])


def build_fan():
    """Ceiling fan, one blade bent down. Pivot = ceiling mount (z = 0), hangs down. Bones: root (canopy, rod),
    rotor (housing + blades). 4 s loop: one slow uneven turn with a wobble that follows the bent blade."""
    white = m_dusty("M_Fan_Body", (0.82, 0.80, 0.74), 0.4, 0.0, 0.55)
    chrome = m_dusty("M_Fan_Rod", (0.75, 0.75, 0.74), 0.25, 1.0, 0.3)
    wood = m_rusty("M_Fan_Blade", (0.88, 0.78, 0.60, 1), (0.55, 0.40, 0.24, 1), 18.0, 0.0, rough=(0.5, 0.7), bump=0.1)
    iron = m_dusty("M_Fan_Arm", (0.12, 0.12, 0.12), 0.45, 0.8, 0.3)
    glass = m_dusty("M_Fan_Glass", (0.92, 0.90, 0.84), 0.3, 0.0, 0.4)
    sc = bpy.context.scene
    arm_data = bpy.data.armatures.new("FanRig"); arm = bpy.data.objects.new("FanRig", arm_data); sc.collection.objects.link(arm)
    activate(arm); bpy.ops.object.mode_set(mode='EDIT')
    rb = arm_data.edit_bones.new("root"); rb.head = (0, 0, 0); rb.tail = (0, 0, -0.06)
    ro = arm_data.edit_bones.new("rotor"); ro.head = (0, 0, -0.34); ro.tail = (0, 0, -0.50); ro.parent = rb
    bpy.ops.object.mode_set(mode='OBJECT')

    def to_bone(o, bone):
        mw = o.matrix_world.copy(); o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = bone
        bpy.context.view_layer.update(); o.matrix_world = mw; o["bone"] = bone

    can = cylinder("Canopy", 0.075, 0.06, (0, 0, -0.03), white, r2=0.055, segs=32); bevel(can, 0.006, 2)
    rod = cylinder("Downrod", 0.012, 0.30, (0, 0, -0.20), chrome, segs=16)
    for o in (can, rod): to_bone(o, "root")
    cpl = cylinder("Coupler", 0.03, 0.04, (0, 0, -0.355), white, segs=24)
    hous = cylinder("Motor", 0.11, 0.10, (0, 0, -0.42), white, segs=40); bevel(hous, 0.018, 3)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=0.075)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 1e-4], context='VERTS')
    dome = add_mesh("LightDome", bm, glass, smooth=True); dome.location = (0, 0, -0.47)
    sd = dome.modifiers.new("Solidify", 'SOLIDIFY'); sd.thickness = 0.004
    # one blade (iron arm + wooden blade), pitched 10 degrees, repeated by Array around an Empty turned 90 degrees
    bm = bmesh.new()
    for size, loc, mi in (((0.14, 0.03, 0.012), (0.15, 0, -0.012), 1), ((0.50, 0.125, 0.009), (0.40, 0, 0.0), 0)):
        g = bmesh.ops.create_cube(bm, size=1.0)
        vs = g["verts"]; bmesh.ops.scale(bm, vec=Vector(size), verts=vs); bmesh.ops.translate(bm, vec=Vector(loc), verts=vs)
        for f in {f for v in vs for f in v.link_faces}: f.material_index = mi
    tip = [v for v in bm.verts if v.co.x > 0.6]
    bmesh.ops.scale(bm, vec=(1, 1.15, 1), verts=tip, space=Matrix.Translation((-0.65, 0, 0)))
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(10), 3, 'X'))   # pitch
    blade = add_mesh("Blade", bm, [wood, iron]); blade.location = (0, 0, -0.43); bevel(blade, 0.003, 1)
    emp = bpy.data.objects.new("ArrayPivot", None); sc.collection.objects.link(emp)
    emp.empty_display_size = 0.1
    emp.location = blade.location; emp.rotation_euler = (0, 0, math.radians(90))
    ar = blade.modifiers.new("Array", 'ARRAY'); ar.count = 3; ar.use_relative_offset = False
    ar.use_object_offset = True; ar.offset_object = emp
    blade.modifiers.move(1, 0)
    # the fourth blade: a copy turned to 270 degrees, drooping and twisted with Simple Deform (Twist)
    bent = blade.copy(); bent.data = blade.data.copy(); sc.collection.objects.link(bent); bent.name = "Blade_Bent"
    bent.modifiers.remove(bent.modifiers["Array"])
    bent.rotation_euler = (0, math.radians(13), math.radians(270))     # drooping down
    sdm = bent.modifiers.new("SimpleDeform", 'SIMPLE_DEFORM'); sdm.deform_method = 'TWIST'
    sdm.deform_axis = 'X'; sdm.angle = math.radians(22)                 # and twisted along its length
    for o in (cpl, hous, dome, blade, bent, emp): to_bone(o, "rotor")
    emp.hide_render = True; emp.hide_viewport = False

    # animation
    FPS, FR = 30, 120
    sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = FR
    arm.animation_data_create(); act = bpy.data.actions.new("A_CeilingFan_Spin"); arm.animation_data.action = act
    pb = arm.pose.bones["rotor"]; pb.rotation_mode = 'YXZ'                  # spin about the bone axis first, then tilt
    for f in range(0, FR + 1):
        t = f / FR
        spin = 2 * math.pi * t + math.radians(28) * math.sin(4 * math.pi * t)      # one turn, it drags and catches up twice
        tilt = math.radians(2.2)
        pb.rotation_euler = (tilt * math.sin(spin + 0.6), -spin, tilt * math.cos(spin + 0.6))
        pb.keyframe_insert("rotation_euler", frame=f)
    for fc in act.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    for o in sc.objects:
        if o.type == 'MESH' and o.name in ("Canopy", "Downrod", "Coupler", "Motor"): smooth_by_angle(o)
    return dict(name="CeilingFan", static=False, glow=[], arm=arm)


# ------------------------------------------------------------------ export copy: apply, join, bake, FBX
def bsdf_of(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
def out_of(m): return next(n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL')


def export(info, adir):
    sc = bpy.context.scene; name = info["name"]
    arm = info.get("arm")
    if arm: arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
    meshes = [o for o in sc.objects if o.type in ('MESH', 'FONT')]
    bones = {o.name: o.get("bone", "root") for o in meshes}
    deselect()
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.convert(target='MESH')                             # applies Array/Bevel/Solidify/Simple Deform, text -> mesh
    meshes = [o for o in sc.objects if o.type == 'MESH']
    for o in meshes:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    deselect()
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if arm:
        for o in meshes:
            vg = o.vertex_groups.new(name=bones.get(o.name, "rotor"))
            vg.add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')
    bpy.ops.object.join()
    ob = bpy.context.active_object; ob.name = ob.data.name = ("SK_" if arm else "SM_") + name
    for o in [o for o in sc.objects if o.type == 'EMPTY']: bpy.data.objects.remove(o)
    bpy.context.view_layer.update()
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(me); bm.free()
    for l in [l.name for l in me.uv_layers]: me.uv_layers.remove(me.uv_layers[l])
    lay = me.uv_layers.new(name="BakeUV"); me.uv_layers.active = lay
    activate(ob); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.003, area_weight=0.0)
    bpy.ops.uv.pack_islands(margin=0.003, rotate=True)
    bpy.ops.object.mode_set(mode='OBJECT')

    # ---- bake (Cycles): base colour / roughness / metallic through an Emission shader, normal, AO
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.render.bake.margin = 8; sc.render.bake.use_clear = True
    if sc.world is None: sc.world = bpy.data.worlds.new("BakeWorld")
    sc.world.light_settings.distance = 0.05

    def bake(kind, img, channel=None, samples=1):
        sc.cycles.samples = samples; temp = []
        for m in me.materials:
            nt = m.node_tree
            tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = img; nt.nodes.active = tn; temp.append((m, tn))
            if kind == 'EMIT':
                b, o = bsdf_of(m), out_of(m); em = nt.nodes.new("ShaderNodeEmission"); sock = b.inputs[channel]
                if sock.is_linked: nt.links.new(sock.links[0].from_socket, em.inputs[0])
                else:
                    v = sock.default_value
                    em.inputs[0].default_value = tuple(v) if channel == "Base Color" else (v, v, v, 1)
                nt.links.new(em.outputs[0], o.inputs[0]); temp.append((m, em))
        activate(ob)
        if kind == 'NORMAL': bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT')
        else: bpy.ops.object.bake(type=kind)
        for m, n in temp: m.node_tree.nodes.remove(n)
        for m in me.materials: m.node_tree.links.new(bsdf_of(m).outputs[0], out_of(m).inputs[0])

    def new_img(n, nc):
        i = bpy.data.images.new(n, RES, RES, alpha=False); i.colorspace_settings.name = 'Non-Color' if nc else 'sRGB'; return i
    def px(i): return np.array(i.pixels[:], dtype=np.float32).reshape(RES, RES, 4)
    def save_rgb(a, path, srgb):
        i = bpy.data.images.new(os.path.basename(path), RES, RES, alpha=False)
        i.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
        rgba = np.ones((RES, RES, 4), np.float32); rgba[..., :3] = np.clip(a, 0, 1)
        i.pixels[:] = rgba.ravel(); i.filepath_raw = path; i.file_format = 'PNG'; i.save()
    tex = os.path.join(adir, "Textures"); os.makedirs(tex, exist_ok=True); base = os.path.join(tex, "T_" + name)
    i_bc = new_img("bc", False); bake('EMIT', i_bc, "Base Color")
    i_r = new_img("r", True); bake('EMIT', i_r, "Roughness")
    i_m = new_img("m", True); bake('EMIT', i_m, "Metallic")
    i_n = new_img("n", True); bake('NORMAL', i_n, samples=4)
    i_ao = new_img("ao", True); bake('AO', i_ao, samples=32)
    bc, r, mm, n, ao = (px(i) for i in (i_bc, i_r, i_m, i_n, i_ao))
    save_rgb(bc[..., :3] * (0.75 + 0.25 * ao[..., :1]), base + "_BC.png", True)
    save_rgb(np.concatenate([ao[..., :1], r[..., :1], mm[..., :1]], 2), base + "_ORM.png", False)
    nd = n[..., :3].copy(); nd[..., 1] = 1 - nd[..., 1]; save_rgb(nd, base + "_N.png", False)

    # ---- material slots: 0 = the baked atlas, then the glowing ones (EXIT) keep their own slots
    atlas = bpy.data.materials.new("M_" + name)
    keep = [atlas] + [bpy.data.materials[g] for g in info["glow"]]
    remap = {i: (keep.index(m) if m in keep else 0) for i, m in enumerate(me.materials)}
    for p in me.polygons: p.material_index = remap[p.material_index]
    me.materials.clear()
    for m in keep: me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    smooth_by_angle(ob)

    objs = [ob]
    if arm:
        ob.parent = arm; md = ob.modifiers.new("Armature", 'ARMATURE'); md.object = arm
        arm.data.pose_position = 'POSE'; objs.append(arm)
        sc.unit_settings.scale_length = 0.01                         # centimetres, no scale on the armature node
        deselect(); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = arm
        arm.scale = (100, 100, 100); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        path = os.path.join(adir, "SK_%s.fbx" % name)
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'ARMATURE', 'MESH'},
            apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE', axis_forward='-Z', axis_up='Y',
            mesh_smooth_type='FACE', add_leaf_bones=False, use_armature_deform_only=False,
            primary_bone_axis='X', secondary_bone_axis='Y', bake_anim=True, bake_anim_use_all_actions=False,
            bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
            path_mode='STRIP', use_tspace=True)
    else:
        hb = bmesh.new()
        for v in me.vertices: hb.verts.new(v.co)
        bmesh.ops.convex_hull(hb, input=hb.verts[:])
        hm = bpy.data.meshes.new("UCX"); hb.to_mesh(hm); hb.free()
        u = bpy.data.objects.new("UCX_SM_%s_00" % name, hm); sc.collection.objects.link(u); objs.append(u)
        deselect(); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = ob
        path = os.path.join(adir, "SM_%s.fbx" % name)
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'},
            apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE', axis_forward='-Z', axis_up='Y',
            mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False, path_mode='STRIP', use_tspace=True)
    d = ob.dimensions
    print("EXPORTED", path, len(me.polygons), "tris", "%.2f x %.2f x %.2f m" % tuple(d), flush=True)


BUILD = {"Radiator": build_radiator, "ExitSign": build_exit, "CeilingFan": build_fan}
for key in ("Radiator", "ExitSign", "CeilingFan"):
    if key not in ONLY: continue
    reset()
    info = BUILD[key]()
    adir = os.path.join(OUT, key); os.makedirs(adir, exist_ok=True)
    deselect()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(adir, key + ".blend"))
    export(info, adir)
