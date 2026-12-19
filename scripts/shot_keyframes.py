import bpy, json, sys
scn=sys.argv[sys.argv.index("--")+1]
d=json.load(open("/home/user/ccp-demo/video/shots.json"))
s=bpy.context.scene; assert s.name==scn
for sh in d["shots"]:
    if sh["scene"]!=scn or sh["id"]=="S7d": continue
    s.camera=bpy.data.objects[sh["cam"]]
    s.render.engine='CYCLES'; s.cycles.samples=6; s.cycles.use_denoising=True
    s.render.resolution_x=480; s.render.resolution_y=270; s.render.image_settings.file_format='JPEG'
    for tag,fr in (("a",sh["f0"]),("b",(sh["f0"]+sh["f1"])//2),("c",sh["f1"])):
        s.frame_set(fr); s.render.filepath=f"/home/user/ccp-demo/video/check/{sh['id']}_{tag}.jpg"
        bpy.ops.render.render(write_still=True)
