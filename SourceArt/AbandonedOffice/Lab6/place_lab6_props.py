"""
Lab 6 props, second pass (the assets are already imported by setup_lab6_props.py). In Unreal (Output Log -> Cmd):

    py "D:/UE_Projects/UniversityGame/SourceArt/AbandonedOffice/Lab6/place_lab6_props.py"

  * removes the lobby ceiling fan and hangs two fans on the second floor (open office, between the rows of lamps)
  * adds a radiator mirrored to Lobby_Radiator_1 on the other side of the lobby (mirror line = the entrance)
Save the level afterwards (Ctrl+S).
"""
import unreal

ROOT = "/Game/_Game/Environment/AbandonedOffice"
TAG = "Lab6Props"
FOLDER = "AbandonedOffice/Lab6"
FAN_SPOTS = [(-1500.0, 1187.0), (-700.0, 1187.0), (-2100.0, 1187.0), (-300.0, 1187.0), (-1000.0, 1187.0),
             (-1500.0, 762.0), (-700.0, 762.0)]
FLOOR2 = (400.0, 800.0)                     # second floor: floor and ceiling heights (cm)

eal = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
TQ = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1


def log(m): unreal.log("[Lab6Props] " + m)
def warn(m): unreal.log_warning("[Lab6Props] " + m)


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


def by_label(label):
    return next((a for a in eas.get_all_level_actors() if a.get_actor_label() == label), None)


def fans():
    mesh = eal.load_asset(ROOT + "/Animated/CeilingFan/SK_CeilingFan")
    anim = eal.load_asset(ROOT + "/Animated/CeilingFan/A_CeilingFan_Spin")
    for a in eas.get_all_level_actors():
        if a.get_actor_label().startswith(("Lobby_CeilingFan", "Floor2_CeilingFan")): eas.destroy_actor(a)
    placed = []
    for x, y in FAN_SPOTS:
        if any(((x - px) ** 2 + (y - py) ** 2) ** 0.5 < 500 for px, py in placed): continue
        f = hit(unreal.Vector(x, y, FLOOR2[0] + 100), unreal.Vector(x, y, FLOOR2[0] - 60))
        c = hit(unreal.Vector(x, y, FLOOR2[0] + 100), unreal.Vector(x, y, FLOOR2[1] + 150))
        if not f or not c: continue
        cz = c[5].z
        if abs(f[5].z - FLOOR2[0]) > 30 or not (FLOOR2[0] + 250 < cz < FLOOR2[1] + 60): continue
        if not free_box(unreal.Vector(x, y, cz - 45.0), unreal.Vector(72.0, 72.0, 30.0)): continue
        fan = spawn(unreal.SkeletalMeshActor, "Floor2_CeilingFan_%d" % (len(placed) + 1), unreal.Vector(x, y, cz),
                    37.0 * len(placed))
        comp = fan.skeletal_mesh_component
        try: comp.set_skeletal_mesh_asset(mesh)
        except Exception: comp.set_editor_property("skeletal_mesh_asset", mesh)
        comp.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        d = unreal.SingleAnimationPlayData()
        d.set_editor_property("anim_to_play", anim); d.set_editor_property("saved_looping", True)
        d.set_editor_property("saved_playing", True)
        d.set_editor_property("saved_position", 1.3 * len(placed))           # the two fans are out of step
        d.set_editor_property("saved_play_rate", 1.0 if not placed else 0.85)
        comp.set_editor_property("animation_data", d)
        comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        placed.append((x, y))
        log("%s at (%.0f, %.0f, %.0f)" % (fan.get_actor_label(), x, y, cz))
        if len(placed) == 2: break
    if len(placed) < 2: warn("only %d fan(s) found a free spot on the second floor" % len(placed))


def radiator():
    first = by_label("Lobby_Radiator_1")
    if first is None:
        warn("Lobby_Radiator_1 not found - nothing to mirror"); return
    frame = by_label("SM_Door_Frame_2")
    mx = frame.get_actor_bounds(False)[0].x if frame else -1150.0
    p = first.get_actor_location()
    x = 2 * mx - p.x
    n = 2
    while by_label("Lobby_Radiator_%d" % n): n += 1
    for a in eas.get_all_level_actors():                     # one already standing there: leave it
        if a.get_actor_label().startswith("Lobby_Radiator") and abs(a.get_actor_location().x - x) < 60:
            log("%s already stands at x %.0f" % (a.get_actor_label(), x)); return
    wy = p.y
    t = hit(unreal.Vector(x, p.y - 300.0, p.z + 40.0), unreal.Vector(x, p.y + 60.0, p.z + 40.0))
    if t and abs(t[5].y - p.y) < 40: wy = t[5].y - 0.3
    r = spawn(unreal.StaticMeshActor, "Lobby_Radiator_%d" % n, unreal.Vector(x, wy, p.z),
              first.get_actor_rotation().yaw)
    r.static_mesh_component.set_static_mesh(first.static_mesh_component.static_mesh)
    log("Lobby_Radiator_%d at (%.0f, %.0f, %.0f), mirrored to Lobby_Radiator_1 (%.0f) about x %.0f" % (n, x, wy, p.z, p.x, mx))


fans()
radiator()
log("done - save the level (Ctrl+S)")
