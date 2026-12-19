import bpy, sys, json
args=sys.argv[sys.argv.index("--")+1:]
sid,res,spp,step=args[0],int(args[1]),int(args[2]),int(args[3])
sh=[s for s in json.load(open("/home/user/ccp-demo/video/shots.json"))["shots"] if s["id"]==sid][0]
s=bpy.data.scenes[sh["scene"]]
s.camera=bpy.data.objects[sh["cam"]]
s.render.engine='CYCLES'; s.cycles.samples=spp; s.cycles.use_denoising=True; s.cycles.device='CPU'
s.render.resolution_x=res; s.render.resolution_y=res*9//16; s.render.resolution_percentage=100
s.render.image_settings.file_format='JPEG'; s.render.image_settings.quality=90
s.frame_start=sh["f0"]; s.frame_end=sh["f1"]; s.frame_step=step
s.render.filepath=f"/home/user/ccp-demo/video/shots/{sid}_{res}/f_"
s.render.use_persistent_data=True
bpy.ops.render.render(animation=True, scene=s.name)
