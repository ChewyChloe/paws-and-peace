import bpy, sys, json
a=sys.argv[sys.argv.index("--")+1:]; sid,res,spp,step=a[0],int(a[1]),int(a[2]),int(a[3])
sh=[s for s in json.load(open("/home/user/ccp-demo/video/shots_v2.json"))["shots"] if s["id"]==sid][0]
s=bpy.context.scene; assert s.name==sh["scene"]
s.camera=bpy.data.objects[sh["cam"]]
s.render.engine='CYCLES'; s.cycles.samples=spp; s.cycles.use_denoising=True; s.cycles.device='CPU'
s.render.resolution_x=res; s.render.resolution_y=res*9//16; s.render.resolution_percentage=100
s.render.use_motion_blur=bool(sh.get("blur")); s.render.motion_blur_shutter=0.5
s.render.image_settings.file_format='JPEG'; s.render.image_settings.quality=90
s.frame_start=sh["f0"]; s.frame_end=sh["f1"]; s.frame_step=step
s.render.filepath=f"/home/user/ccp-demo/video/shots/{sid}_{res}/f_"
s.render.use_persistent_data=True
c=s.cycles; c.use_adaptive_sampling=True; c.adaptive_threshold=0.05; c.max_bounces=4; c.diffuse_bounces=2; c.glossy_bounces=2; c.transmission_bounces=4; c.transparent_max_bounces=6; c.caustics_reflective=False; c.caustics_refractive=False; c.denoising_prefilter="FAST"
s.render.use_overwrite=False; s.render.use_placeholder=True   # resumable: frames already on disk are skipped
bpy.ops.render.render(animation=True)
