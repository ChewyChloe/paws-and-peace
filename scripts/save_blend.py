import bpy
for s in bpy.data.scenes:
    s.camera=bpy.data.objects["Camera"]; s.render.engine='CYCLES'; s.render.resolution_x=1920; s.render.resolution_y=1080; s.cycles.samples=64
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath="/home/user/ccp-demo/scene.blend", compress=True)
print("saved")
