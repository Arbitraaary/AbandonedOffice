"""
EXIT sign: a deeper, less washed-out green; ceiling fans: a smaller warm glow, the fan itself a little brighter.
In Unreal (Output Log -> Cmd):

    py "D:/UE_Projects/UniversityGame/SourceArt/AbandonedOffice/Lab6/tune_lights.py"

Save the level afterwards (Ctrl+S). Every value is at the top of this file.
"""
import unreal

WALL = "/Game/_Game/Environment/AbandonedOffice/Wall"
FAN = "/Game/_Game/Environment/AbandonedOffice/Animated/CeilingFan"

EXIT_PANEL_COLOR = unreal.LinearColor(0.0, 0.42, 0.06, 1)     # saturated emergency green
EXIT_PANEL_GLOW = 1.6
EXIT_LETTERS_COLOR = unreal.LinearColor(0.85, 1.0, 0.85, 1)
EXIT_LETTERS_GLOW = 2.5
EXIT_LIGHT_INTENSITY = 0.4                                     # candela, the green spill on the wall
EXIT_LIGHT_RADIUS = 90.0
EXIT_LIGHT_COLOR = unreal.LinearColor(0.0, 1.0, 0.2, 1)

FAN_GLOW = 0.3                                                 # self-glow of the fan material
BULB_DROP = 50.0                                               # cm under the ceiling (just below the dome)
BULB_RADIUS = 38.0                                             # well inside the fan (~130 cm across)
BULB_INTENSITY = 1.2
BULB_COLOR = unreal.LinearColor(1.0, 0.70, 0.32, 1)

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def log(m): unreal.log("[Lab6Props] " + m)


def set_mi(path, **scalars_vectors):
    if not eal.does_asset_exist(path):
        unreal.log_warning("[Lab6Props] %s not found" % path); return
    mi = eal.load_asset(path)
    for k, v in scalars_vectors.items():
        if isinstance(v, unreal.LinearColor): mel.set_material_instance_vector_parameter_value(mi, k, v)
        else: mel.set_material_instance_scalar_parameter_value(mi, k, v)
    mel.update_material_instance(mi); eal.save_loaded_asset(mi)
    log("%s updated" % path.split("/")[-1])


set_mi(WALL + "/MI_ExitGlow_Panel", Color=EXIT_PANEL_COLOR, Glow=EXIT_PANEL_GLOW)
set_mi(WALL + "/MI_ExitGlow_Letters", Color=EXIT_LETTERS_COLOR, Glow=EXIT_LETTERS_GLOW)
set_mi(FAN + "/MI_CeilingFanLit", Glow=FAN_GLOW)

actors = eas.get_all_level_actors()
fans = {a.get_actor_label(): a for a in actors
        if isinstance(a, unreal.SkeletalMeshActor) and "CeilingFan" in a.get_actor_label()}
for a in actors:
    label = a.get_actor_label()
    lc = a.get_component_by_class(unreal.PointLightComponent) if isinstance(a, unreal.PointLight) else None
    if lc is None:
        continue
    if label == "Lobby_ExitSign_Glow":
        lc.set_intensity(EXIT_LIGHT_INTENSITY); lc.set_attenuation_radius(EXIT_LIGHT_RADIUS)
        lc.set_light_color(EXIT_LIGHT_COLOR)
        log("Lobby_ExitSign_Glow: %.1f cd, %.0f cm" % (EXIT_LIGHT_INTENSITY, EXIT_LIGHT_RADIUS))
    elif label.endswith("_Bulb") and label[:-5] in fans:
        p = fans[label[:-5]].get_actor_location()
        a.set_actor_location(unreal.Vector(p.x, p.y, p.z - BULB_DROP), False, False)
        lc.set_intensity(BULB_INTENSITY); lc.set_attenuation_radius(BULB_RADIUS)
        lc.set_light_color(BULB_COLOR); lc.set_source_radius(3.0)
        log("%s: %.1f cd, %.0f cm" % (label, BULB_INTENSITY, BULB_RADIUS))
log("done - save the level (Ctrl+S)")
