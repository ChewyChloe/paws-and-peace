import bpy, json, sys
ids=sys.argv[sys.argv.index("--")+1].split(","); s=bpy.context.scene
for sh in json.load(open("/home/user/ccp-demo/video/shots_v2.json"))["shots"]:
    if sh["id"] not in ids or sh["scene"]!=s.name: continue
    s.camera=bpy.data.objects[sh["cam"]]; s.render.engine='CYCLES'; s.cycles.samples=4; s.cycles.use_denoising=True
    s.render.resolution_x=480; s.render.resolution_y=270; s.render.image_settings.file_format='JPEG'
    for tag,fr in (("a",sh["f0"]),("b",(sh["f0"]+sh["f1"])//2),("c",sh["f1"])):
        s.frame_set(fr); s.render.filepath=f"/home/user/ccp-demo/video/check_v2/{sh['id']}_{tag}.jpg"; bpy.ops.render.render(write_still=True)
