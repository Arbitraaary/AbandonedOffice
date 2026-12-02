"""
Makes the ceiling fans easy to see on the dark ceiling. In Unreal (Output Log -> Cmd):

    py "D:/UE_Projects/UniversityGame/SourceArt/AbandonedOffice/Lab6/fan_bright.py"

  * M_CeilingFanLit: the fan's baked textures plus a self-glow (Emissive = BaseColor x Glow), so the light blades
    stay light even from below, where the ceiling lamps do not reach; it replaces MI_CeilingFan on SK_CeilingFan
  * a small warm light just under every fan (the bulb of its light kit), which lights the blades from below
Save the level afterwards (Ctrl+S). To tune: MI_CeilingFanLit -> Glow (0 = no glow).
"""
import unreal

DEST = "/Game/_Game/Environment/AbandonedOffice/Animated/CeilingFan"
GLOW = 0.9
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
tools = unreal.AssetToolsHelpers.get_asset_tools()


def log(m): unreal.log("[Lab6Props] " + m)


def tex_param(mat, name, tex, sampler, x, y):
    e = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("texture", tex)
    e.set_editor_property("sampler_type", sampler)
    return e


def material():
    path = DEST + "/M_CeilingFanLit"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    mat = tools.create_asset("M_CeilingFanLit", DEST, unreal.Material, unreal.MaterialFactoryNew())
    bc = tex_param(mat, "BaseColor", eal.load_asset(DEST + "/Textures/T_CeilingFan_BC"),
                   unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -900, -200)
    orm = tex_param(mat, "ORM", eal.load_asset(DEST + "/Textures/T_CeilingFan_ORM"),
                    unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, -900, 100)
    nrm = tex_param(mat, "Normal", eal.load_asset(DEST + "/Textures/T_CeilingFan_N"),
                    unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, -900, 400)
    glow = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -900, -400)
    glow.set_editor_property("parameter_name", "Glow"); glow.set_editor_property("default_value", GLOW)
    mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -500, -300)
    mel.connect_material_expressions(bc, "RGB", mul, "A"); mel.connect_material_expressions(glow, "", mul, "B")
    mel.connect_material_property(bc, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.connect_material_property(orm, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(orm, "G", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(orm, "B", unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(nrm, "RGB", unreal.MaterialProperty.MP_NORMAL)
    mat.set_editor_property("used_with_skeletal_mesh", True)
    mel.recompile_material(mat); eal.save_loaded_asset(mat)
    p = DEST + "/MI_CeilingFanLit"
    mi = eal.load_asset(p) if eal.does_asset_exist(p) else tools.create_asset(
        "MI_CeilingFanLit", DEST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, mat)
    mel.set_material_instance_scalar_parameter_value(mi, "Glow", GLOW)
    mel.update_material_instance(mi); eal.save_loaded_asset(mi)
    return mi


def main():
    mi = material()
    mesh = eal.load_asset(DEST + "/SK_CeilingFan")
    mats = mesh.get_editor_property("materials")
    for i in range(len(mats)):
        m = mats[i]; m.set_editor_property("material_interface", mi); mats[i] = m
    mesh.set_editor_property("materials", mats)
    eal.save_asset(mesh.get_path_name(), only_if_is_dirty=False)
    log("SK_CeilingFan now uses MI_CeilingFanLit (Glow %.1f)" % GLOW)

    actors = eas.get_all_level_actors()
    for a in actors:
        if a.get_actor_label().endswith("_Bulb") and "CeilingFan" in a.get_actor_label():
            eas.destroy_actor(a)
    for fan in [a for a in eas.get_all_level_actors() if "CeilingFan" in a.get_actor_label()
                and isinstance(a, unreal.SkeletalMeshActor)]:
        p = fan.get_actor_location()
        pl = eas.spawn_actor_from_class(unreal.PointLight, unreal.Vector(p.x, p.y, p.z - 85.0))
        pl.set_actor_label(fan.get_actor_label() + "_Bulb"); pl.set_folder_path("AbandonedOffice/Lab6")
        pl.set_editor_property("tags", ["Lab6Props"])
        lc = pl.get_component_by_class(unreal.PointLightComponent)
        lc.set_mobility(unreal.ComponentMobility.MOVABLE)
        lc.set_intensity(8.0); lc.set_attenuation_radius(260.0)
        lc.set_light_color(unreal.LinearColor(1.0, 0.85, 0.65, 1)); lc.set_cast_shadows(False)
        log("%s_Bulb under %s" % (fan.get_actor_label(), fan.get_actor_label()))
    log("done - save the level (Ctrl+S)")


main()
