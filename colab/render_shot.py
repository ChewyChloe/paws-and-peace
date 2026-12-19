# Colab: render one shot on the GPU. Usage: blender -b scene.blend -S <Scene> -P render_shot.py -- <shot> <width> <spp> <step> <out_dir> <shots_json> [last_frame] [render_width]
# last_frame: stop where the edit stops using the shot; render_width: smaller render for shots shown small (saved in the same folder)
import bpy, sys, json, os, glob
a=sys.argv[sys.argv.index("--")+1:]; sid,res,spp,step,out,js=a[0],int(a[1]),int(a[2]),int(a[3]),a[4],a[5]
last=int(a[6]) if len(a)>6 else None; rw=int(a[7]) if len(a)>7 else res
sh=[s for s in json.load(open(js))["shots"] if s["id"]==sid][0]
s=bpy.context.scene; assert s.name==sh["scene"], (s.name, sh["scene"])
# GPU: OptiX on the T4, CUDA as fallback
pr=bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX','CUDA'):
    try:
        pr.compute_device_type=kind; pr.get_devices()
        if any(d.type==kind for d in pr.devices): break
    except Exception: pass
for d in pr.devices: d.use=(d.type!='CPU')
print("GPU devices:",[(d.name,d.type,d.use) for d in pr.devices])
s.render.engine='CYCLES'; c=s.cycles; c.device='GPU'; c.samples=spp; c.use_denoising=True
try: c.denoiser='OPTIX'
except Exception: pass
s.camera=bpy.data.objects[sh["cam"]]
s.render.resolution_x=rw; s.render.resolution_y=rw*9//16; s.render.resolution_percentage=100
s.render.use_motion_blur=bool(sh.get("blur")); s.render.motion_blur_shutter=0.5
s.render.image_settings.file_format='JPEG'; s.render.image_settings.quality=92
s.frame_start=sh["f0"]; s.frame_end=min(sh["f1"],last) if last else sh["f1"]; s.frame_step=step
d=f"{out}/{sid}_{res}"; os.makedirs(d,exist_ok=True)
s.render.filepath=f"{d}/f_"
s.render.use_persistent_data=True
c.use_adaptive_sampling=True; c.adaptive_threshold=0.03; c.max_bounces=6; c.diffuse_bounces=3; c.glossy_bounces=3
c.caustics_reflective=False; c.caustics_refractive=False
# resumable: frames already saved (e.g. on Google Drive before a disconnect) are skipped
s.render.use_overwrite=False; s.render.use_placeholder=False
bpy.ops.render.render(animation=True)
