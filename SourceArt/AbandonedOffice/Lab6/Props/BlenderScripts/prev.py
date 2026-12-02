import bpy, sys, math, os
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
sc = bpy.context.scene
cam_loc = Vector(tuple(float(v) for v in a[2].split(","))); tgt = Vector(tuple(float(v) for v in a[3].split(",")))
bpy.ops.object.camera_add(location=cam_loc); cam = bpy.context.active_object; sc.camera = cam; cam.data.lens = 45
cam.rotation_euler = (tgt - cam_loc).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.object.light_add(type='AREA', location=cam_loc + Vector((1, -1, 2))); l = bpy.context.active_object; l.data.energy = 150; l.data.size = 3
l.rotation_euler = (tgt - l.location).to_track_quat('-Z', 'Y').to_euler()
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.25, 0.26, 0.28, 1)
sc.render.engine = 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x, sc.render.resolution_y = 800, 600
sc.view_settings.view_transform = 'AgX'
if len(a) > 4: sc.frame_set(int(a[4]))
sc.render.filepath = a[1]; bpy.ops.render.render(write_still=True)
