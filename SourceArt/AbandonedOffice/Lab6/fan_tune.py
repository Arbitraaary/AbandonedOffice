"""
Tones the ceiling fans down: the fan only a little brighter than its plain light colours, and a weak warm
yellow glow just under the bulb, smaller than the fan. In Unreal (Output Log -> Cmd):

    py "D:/UE_Projects/UniversityGame/SourceArt/AbandonedOffice/Lab6/fan_tune.py"

Save the level afterwards (Ctrl+S).
"""
import unreal

DEST = "/Game/_Game/Environment/AbandonedOffice/Animated/CeilingFan"
GLOW = 0.15                                        # self-glow of the fan material (0 = none)
BULB_DROP = 55.0                                   # cm under the ceiling: just below the glass dome
BULB_RADIUS = 55.0                                 # the fan is ~130 cm across: the light stays inside it
BULB_INTENSITY = 2.5                               # candela
BULB_COLOR = unreal.LinearColor(1.0, 0.72, 0.35, 1)

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

mi = eal.load_asset(DEST + "/MI_CeilingFanLit")
mel.set_material_instance_scalar_parameter_value(mi, "Glow", GLOW)
mel.update_material_instance(mi); eal.save_loaded_asset(mi)
unreal.log("[Lab6Props] MI_CeilingFanLit Glow = %.2f" % GLOW)

fans = {a.get_actor_label(): a for a in eas.get_all_level_actors()
        if isinstance(a, unreal.SkeletalMeshActor) and "CeilingFan" in a.get_actor_label()}
for a in eas.get_all_level_actors():
    label = a.get_actor_label()
    if not label.endswith("_Bulb") or label[:-5] not in fans:
        continue
    p = fans[label[:-5]].get_actor_location()
    a.set_actor_location(unreal.Vector(p.x, p.y, p.z - BULB_DROP), False, False)
    lc = a.get_component_by_class(unreal.PointLightComponent)
    lc.set_intensity(BULB_INTENSITY); lc.set_attenuation_radius(BULB_RADIUS)
    lc.set_light_color(BULB_COLOR); lc.set_source_radius(4.0)
    unreal.log("[Lab6Props] %s: warm, %.0f cm radius" % (label, BULB_RADIUS))
unreal.log("[Lab6Props] done - save the level (Ctrl+S)")
