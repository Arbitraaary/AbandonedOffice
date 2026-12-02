"""
Lab 6: three more props made in Blender for the abandoned office. In Unreal (Output Log -> Cmd):

    py "D:/UE_Projects/UniversityGame/SourceArt/AbandonedOffice/Lab6/setup_lab6_props.py"

  * SK_CeilingFan + A_CeilingFan_Spin (skeletal, animated in Blender: one slow uneven turn with a wobble, the
    fourth blade is bent) -> /AbandonedOffice/Animated/CeilingFan, hung from the lobby ceiling (Lobby_CeilingFan)
  * SM_ExitSign (glowing panel + letters: MI_ExitGlow_Panel / MI_ExitGlow_Letters) over the lobby entrance (Lobby_ExitSign)
  * SM_Radiator -> two of them on the lobby front wall (Lobby_Radiator_1/2)
Running it again re-imports and re-places them (tag Lab6Props). Save the level afterwards (Ctrl+S).
With the argument "fan" only the fan is re-imported and moved; the sign and the radiators stay as they are:
    py "D:/UE_Projects/UniversityGame/SourceArt/AbandonedOffice/Lab6/setup_lab6_props.py" fan
"""
import os
import sys
import unreal
FAN_ONLY = "fan" in [a.lower() for a in sys.argv[1:]]

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "Props")
ROOT = "/Game/_Game/Environment/AbandonedOffice"
FAN_DEST = ROOT + "/Animated/CeilingFan"
WALL_DEST = ROOT + "/Wall"
MASTER = ROOT + "/Materials/M_AbandonedProp"
TAG = "Lab6Props"
FOLDER = "AbandonedOffice/Lab6"
FRAME_LABEL = "SM_Door_Frame_2"              # the lobby entrance; the lobby is on its -Y side
FAN_SPOTS = [(-1150.0, 1450.0), (-200.0, 900.0), (-700.0, 1100.0), (-500.0, 950.0), (-2000.0, 1100.0), (-2200.0, 950.0), (-950.0, 900.0), (-400.0, 1150.0)]
RADIATOR_X = [-1480.0, -820.0, -1900.0, -620.0, -2100.0, -420.0, -2300.0]

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
tools = unreal.AssetToolsHelpers.get_asset_tools()
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
TQ = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1


def log(m):
    unreal.log("[Lab6Props] " + m)


def warn(m):
    unreal.log_warning("[Lab6Props] " + m)


# ------------------------------------------------------------------ import
def run_task(path, dest, options=None, name=None):
    t = unreal.AssetImportTask()
    t.filename = path; t.destination_path = dest; t.automated = True; t.replace_existing = True; t.save = True
    if name: t.destination_name = name
    if options is not None: t.options = options
    tools.import_asset_tasks([t])
    return [eal.load_asset(p) for p in t.imported_object_paths]


def texture(asset, kind, dest):
    tex = run_task(os.path.join(SRC, asset, "Textures", "T_%s_%s.png" % (asset, kind)), dest + "/Textures")[0]
    if kind == "N":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("srgb", False); tex.set_editor_property("flip_green_channel", False)
    elif kind == "ORM":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property("srgb", False)
    eal.save_loaded_asset(tex)
    return tex


def prop_instance(asset, dest):
    bc, orm, n = (texture(asset, k, dest) for k in ("BC", "ORM", "N"))
    path = dest + "/MI_" + asset
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(
        "MI_" + asset, dest, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, eal.load_asset(MASTER))
    mel.set_material_instance_texture_parameter_value(mi, "BaseColor", bc)
    mel.set_material_instance_texture_parameter_value(mi, "ORM", orm)
    mel.set_material_instance_texture_parameter_value(mi, "Normal", n)
    mel.update_material_instance(mi); eal.save_loaded_asset(mi)
    return mi


def glow_materials():
    path = WALL_DEST + "/M_ExitGlow"
    if eal.does_asset_exist(path):
        mat = eal.load_asset(path)
    else:
        mat = tools.create_asset("M_ExitGlow", WALL_DEST, unreal.Material, unreal.MaterialFactoryNew())
        col = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -600, 0)
        col.set_editor_property("parameter_name", "Color")
        col.set_editor_property("default_value", unreal.LinearColor(0.05, 0.9, 0.25, 1))
        k = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -600, 200)
        k.set_editor_property("parameter_name", "Glow"); k.set_editor_property("default_value", 6.0)
        mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -300, 100)
        mel.connect_material_expressions(col, "", mul, "A"); mel.connect_material_expressions(k, "", mul, "B")
        dim = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -300, -100)
        mel.connect_material_expressions(col, "", dim, "A")
        dim.set_editor_property("const_b", 0.3)
        mel.connect_material_property(dim, "", unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        rough = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 300)
        rough.set_editor_property("r", 0.3)
        mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
        mel.recompile_material(mat); eal.save_loaded_asset(mat)
    out = {}
    for name, c, g in (("Panel", unreal.LinearColor(0.03, 0.75, 0.2, 1), 5.0),
                       ("Letters", unreal.LinearColor(0.9, 1.0, 0.92, 1), 9.0)):
        p = WALL_DEST + "/MI_ExitGlow_" + name
        mi = eal.load_asset(p) if eal.does_asset_exist(p) else tools.create_asset(
            "MI_ExitGlow_" + name, WALL_DEST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, mat)
        mel.set_material_instance_vector_parameter_value(mi, "Color", c)
        mel.set_material_instance_scalar_parameter_value(mi, "Glow", g)
        mel.update_material_instance(mi); eal.save_loaded_asset(mi)
        out[name.lower()] = mi
    return out


def import_static(asset):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", False)
    ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
    ui.set_editor_property("import_animations", False)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
    sm = ui.get_editor_property("static_mesh_import_data")
    sm.set_editor_property("combine_meshes", True); sm.set_editor_property("auto_generate_collision", False)
    sm.set_editor_property("one_convex_hull_per_ucx", True); sm.set_editor_property("generate_lightmap_u_vs", True)
    sm.set_editor_property("build_nanite", False)
    mesh = [a for a in run_task(os.path.join(SRC, asset, "SM_%s.fbx" % asset), WALL_DEST, ui)
            if isinstance(a, unreal.StaticMesh)][0]
    return mesh


def set_slots(mesh, pick):
    mats = mesh.get_editor_property("static_materials")
    for i in range(len(mats)):
        mesh.set_material(i, pick(str(mats[i].get_editor_property("material_slot_name")).lower()))
    eal.save_loaded_asset(mesh)


def import_fan():
    mi = prop_instance("CeilingFan", FAN_DEST)
    fbx = os.path.join(SRC, "CeilingFan", "SK_CeilingFan.fbx")
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True); ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    ui.set_editor_property("import_materials", False); ui.set_editor_property("import_textures", False)
    ui.set_editor_property("import_animations", False); ui.set_editor_property("create_physics_asset", False)
    skel = FAN_DEST + "/SK_CeilingFan_Skeleton"
    if eal.does_asset_exist(skel): ui.set_editor_property("skeleton", eal.load_asset(skel))
    sk = ui.get_editor_property("skeletal_mesh_import_data")
    sk.set_editor_property("import_morph_targets", False); sk.set_editor_property("update_skeleton_reference_pose", True)
    run_task(fbx, FAN_DEST, ui, "SK_CeilingFan")
    mesh = eal.load_asset(FAN_DEST + "/SK_CeilingFan")
    ua = unreal.FbxImportUI()
    ua.set_editor_property("import_mesh", False); ua.set_editor_property("import_as_skeletal", True)
    ua.set_editor_property("import_animations", True); ua.set_editor_property("import_materials", False)
    ua.set_editor_property("import_textures", False)
    ua.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
    ua.set_editor_property("skeleton", mesh.get_editor_property("skeleton"))
    ua.get_editor_property("anim_sequence_import_data").set_editor_property(
        "animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    run_task(fbx, FAN_DEST, ua, "A_CeilingFan_Spin")
    # an animation import into a new name also leaves a stray mesh copy under that name and calls the clip <name>_Anim
    path = FAN_DEST + "/A_CeilingFan_Spin"
    anim = eal.load_asset(path) if eal.does_asset_exist(path) else None
    if not isinstance(anim, unreal.AnimSequence):
        for junk in (path, path + "_PhysicsAsset"):
            if eal.does_asset_exist(junk): eal.delete_asset(junk)
        if eal.does_asset_exist(path + "_Anim"):
            eal.rename_asset(path + "_Anim", path)
        anim = eal.load_asset(path)
    try: anim.set_preview_skeletal_mesh(mesh)
    except Exception: pass
    eal.save_asset(path, only_if_is_dirty=False)
    mats = mesh.get_editor_property("materials")
    for i in range(len(mats)):
        m = mats[i]; m.set_editor_property("material_interface", mi); mats[i] = m
    mesh.set_editor_property("materials", mats); eal.save_asset(mesh.get_path_name(), only_if_is_dirty=False)
    log("SK_CeilingFan + %s (%.1f s)" % (anim.get_name(), anim.get_play_length()))
    return mesh, anim


# ------------------------------------------------------------------ placing
def hit(a, b):
    h = unreal.SystemLibrary.line_trace_single(world, a, b, TQ, True, [], unreal.DrawDebugTrace.NONE, True)
    if h is None: return None
    t = h.to_tuple()
    return t if t[0] and not t[1] else None


def free_box(centre, half):
    h = unreal.SystemLibrary.box_trace_single(world, centre, centre + unreal.Vector(0, 0, 1), half,
                                             unreal.Rotator(0, 0, 0), TQ, True, [], unreal.DrawDebugTrace.NONE, True)
    if h is None: return True
    t = h.to_tuple()
    return not (t[0] or t[1])


def spawn(cls, label, loc, yaw=0.0):
    a = eas.spawn_actor_from_class(cls, loc, unreal.Rotator(0, 0, yaw))
    a.set_actor_label(label); a.set_folder_path(FOLDER); a.set_editor_property("tags", [TAG])
    return a


def wall_y(x, z, y0, y1):
    t = hit(unreal.Vector(x, y0, z), unreal.Vector(x, y1, z))
    if not t: return None, ""
    actor = t[9] if len(t) > 9 else None
    name = actor.get_actor_label() if isinstance(actor, unreal.Actor) else ""
    return t[5].y, name


def main():
    for a in eas.get_all_level_actors():
        if TAG in [str(t) for t in a.tags] and (not FAN_ONLY or a.get_actor_label() == "Lobby_CeilingFan"):
            eas.destroy_actor(a)
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    try:
        if not FAN_ONLY:
            glow = glow_materials()
            mi_exit = prop_instance("ExitSign", WALL_DEST); exit_mesh = import_static("ExitSign")
            set_slots(exit_mesh, lambda s: glow["panel"] if "panel" in s else glow["letters"] if "letters" in s else mi_exit)
            mi_rad = prop_instance("Radiator", WALL_DEST); rad_mesh = import_static("Radiator")
            set_slots(rad_mesh, lambda s: mi_rad)
        fan_mesh, fan_anim = import_fan()
    finally:
        unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 1")
    if not FAN_ONLY:
        place_sign_and_radiators(exit_mesh, rad_mesh)
    place_fan(fan_mesh, fan_anim)
    log("done - save the level (Ctrl+S)")


def place_sign_and_radiators(exit_mesh, rad_mesh):
    frame = next((a for a in eas.get_all_level_actors() if a.get_actor_label() == FRAME_LABEL), None)
    if frame:
        o, e = frame.get_actor_bounds(False); cx, fy, top = o.x, o.y - e.y, o.z + e.z
    else:
        warn(FRAME_LABEL + " not found, using the default entrance position"); cx, fy, top = -1150.0, 1648.0, 241.0

    # EXIT: on the wall just above the entrance, lobby side; its front (+Y of the mesh) turned to -Y
    z = top + 24.0
    wy, _ = wall_y(cx, z, fy - 300.0, fy + 60.0)
    wy = wy if wy is not None and abs(wy - fy) < 60 else fy
    sign = spawn(unreal.StaticMeshActor, "Lobby_ExitSign", unreal.Vector(cx, wy - 0.3, z), 180.0)
    sign.static_mesh_component.set_static_mesh(exit_mesh)
    pl = spawn(unreal.PointLight, "Lobby_ExitSign_Glow", unreal.Vector(cx, wy - 25.0, z))
    lc = pl.get_component_by_class(unreal.PointLightComponent)
    lc.set_mobility(unreal.ComponentMobility.MOVABLE); lc.set_intensity(1.5)
    lc.set_light_color(unreal.LinearColor(0.15, 1.0, 0.35, 1)); lc.set_attenuation_radius(160.0)
    lc.set_cast_shadows(False)
    log("Lobby_ExitSign at (%.0f, %.0f, %.0f)" % (cx, wy, z))

    # radiators: on the same wall at the floor, where the wall is solid and nothing stands in front of it
    placed = 0
    for x in RADIATOR_X:
        if abs(x - cx) < 200: continue
        y1, n1 = wall_y(x, 40.0, fy - 300.0, fy + 60.0)
        y2, n2 = wall_y(x, 100.0, fy - 300.0, fy + 60.0)
        if y1 is None or y2 is None or abs(y1 - y2) > 3 or abs(y1 - fy) > 60: continue
        if any(k in (n1 + n2).lower() for k in ("glass", "door")): continue
        if not free_box(unreal.Vector(x, y1 - 14.0, 40.0), unreal.Vector(44.0, 8.0, 30.0)): continue
        f = hit(unreal.Vector(x, y1 - 30.0, 80.0), unreal.Vector(x, y1 - 30.0, -100.0))
        fz = f[5].z if f else 0.0
        placed += 1
        r = spawn(unreal.StaticMeshActor, "Lobby_Radiator_%d" % placed, unreal.Vector(x, y1 - 0.3, fz), 180.0)
        r.static_mesh_component.set_static_mesh(rad_mesh)
        log("Lobby_Radiator_%d at (%.0f, %.0f, %.0f)" % (placed, x, y1, fz))
        if placed == 2: break
    if placed < 2: warn("only %d radiator(s) placed - move/duplicate Lobby_Radiator_1 by hand" % placed)



def place_fan(fan_mesh, fan_anim):
    # ceiling fan: first lobby spot with a ceiling above and nothing in the way of the blades
    lamp = next((a for a in eas.get_all_level_actors() if a.get_actor_label() == "Lobby_HangingLamp"), None)
    for x, y in FAN_SPOTS:
        if lamp:
            lp = lamp.get_actor_location()
            if ((x - lp.x) ** 2 + (y - lp.y) ** 2) ** 0.5 < 250: continue
        c = hit(unreal.Vector(x, y, 150.0), unreal.Vector(x, y, 800.0))
        if not c: continue
        cz = c[5].z
        if not free_box(unreal.Vector(x, y, cz - 45.0), unreal.Vector(72.0, 72.0, 30.0)): continue
        fan = spawn(unreal.SkeletalMeshActor, "Lobby_CeilingFan", unreal.Vector(x, y, cz))
        comp = fan.skeletal_mesh_component
        try: comp.set_skeletal_mesh_asset(fan_mesh)
        except Exception: comp.set_editor_property("skeletal_mesh_asset", fan_mesh)
        comp.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        d = unreal.SingleAnimationPlayData()
        d.set_editor_property("anim_to_play", fan_anim); d.set_editor_property("saved_looping", True)
        d.set_editor_property("saved_playing", True); d.set_editor_property("saved_play_rate", 1.0)
        comp.set_editor_property("animation_data", d)
        comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        log("Lobby_CeilingFan at (%.0f, %.0f, %.0f)" % (x, y, cz))
        break
    else:
        warn("no free ceiling spot for the fan - drag SK_CeilingFan into the level by hand")


main()
