# Adds animated shot cameras to scene.blend, extends the Clean tuxedo eat loop, computes 2D marker tracks, saves shots.blend.
import bpy, math, json
from mathutils import Vector, Euler, Matrix
from bpy_extras.object_utils import world_to_camera_view
import random
rnd=random.Random(3)
D=bpy.data.scenes["Dirty"]; C=bpy.data.scenes["Clean"]
camcol=bpy.data.collections["Camera"]

def look_rot(loc, tgt, roll=0.0):
    q=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y'); e=q.to_euler()
    if roll: e.rotate(Euler((0,0,0))); 
    return e

def make_cam(name, keys, lens=24, shake=0.0, ease=True):
    """keys: list of (frame, loc, target, lens)"""
    cd=bpy.data.cameras.new(name); cam=bpy.data.objects.new(name,cd); camcol.objects.link(cam)
    cam.rotation_mode='XYZ'
    for fr,loc,tgt,ln in keys:
        cam.location=loc; cam.rotation_euler=look_rot(loc,tgt); cd.lens=ln
        cam.keyframe_insert("location",frame=fr); cam.keyframe_insert("rotation_euler",frame=fr); cd.keyframe_insert("lens",frame=fr)
    for ad in (cam.animation_data, cd.animation_data):
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation='BEZIER'; kp.easing='AUTO'; kp.handle_left_type='AUTO_CLAMPED'; kp.handle_right_type='AUTO_CLAMPED'
    if shake>0:   # handheld phone feel: gentle noise on rotation + location
        for fc in cam.animation_data.action.fcurves:
            m=fc.modifiers.new('NOISE'); m.scale=38; m.strength=shake*(1.0 if fc.data_path=="rotation_euler" else 0.6); m.phase=rnd.uniform(0,100)
    return cam

WIDE_LOC=(-0.1,-8.0,2.5); WIDE_TGT=(0.55,0.0,2.4)
FEED=(1.15,-0.8,0.2)
shots=[]
# S1 0:00-0:12 crane down from wires/window to the wide frame (Dirty)
c=make_cam("Cam_S1",[(1,(1.2,-10.5,8.2),(1.0,0.0,5.2),24),(150,(0.4,-9.2,4.6),(0.8,0.0,3.4),23),(288,WIDE_LOC,WIDE_TGT,22)])
shots.append(dict(id="S1",scene="Dirty",cam=c.name,f0=1,f1=288))
# S2 0:12-0:22 push toward feeding spot, then tilt up to the neighbour's lit window
c=make_cam("Cam_S2",[(289,(0.1,-6.6,1.7),(1.1,-0.7,0.5),26),(420,(0.6,-4.6,1.3),(1.15,-0.8,0.35),30),(528,(0.9,-4.2,1.4),(1.2,0.0,4.7),26)])
shots.append(dict(id="S2",scene="Dirty",cam=c.name,f0=289,f1=528))
# S3 0:22-0:30 low ground-level push on the crowd eating
c=make_cam("Cam_S3",[(529,(0.0,-3.3,0.32),(1.1,-0.8,0.22),32),(720,(0.45,-2.5,0.28),(1.15,-0.85,0.2),34)])
shots.append(dict(id="S3",scene="Dirty",cam=c.name,f0=529,f1=720))
# S4 0:30-1:00 phone POV (handheld), slow drift while scanning
c=make_cam("Cam_S4",[(721,(0.95,-3.05,1.38),(1.2,-0.85,0.18),26),(1440,(1.15,-2.95,1.42),(1.2,-0.85,0.15),26)],shake=0.004)
shots.append(dict(id="S4",scene="Dirty",cam=c.name,f0=721,f1=1440))
# S5 1:00-1:40 slow orbit around the feeding spot (shown in the left panel)
keys=[]
for i,fr in enumerate(range(1441,2401,120)):
    a=math.radians(-125+ i*(55/8.0)); r=3.0
    keys.append((fr,(FEED[0]+r*math.cos(a)*0.85,FEED[1]+r*math.sin(a),1.5),FEED,28))
keys.append((2400,(FEED[0]+3.0*math.cos(math.radians(-70))*0.85,FEED[1]+3.0*math.sin(math.radians(-70)),1.5),FEED,28))
c=make_cam("Cam_S5",keys); shots.append(dict(id="S5",scene="Dirty",cam=c.name,f0=1441,f1=2400))
# S7 2:20-2:50 same wide angle (seamless dirty->clean wipe) then push in to the calm clean spot. Clean frames start at 1 (tuxedo walks in).
c=make_cam("Cam_S7",[(1,WIDE_LOC,WIDE_TGT,22),(96,WIDE_LOC,WIDE_TGT,22),(400,(0.6,-4.6,1.3),(1.15,-0.75,0.3),28),(720,(0.85,-3.4,0.9),(1.2,-0.75,0.22),32)])
shots.append(dict(id="S7",scene="Clean",cam=c.name,f0=1,f1=720))
shots.append(dict(id="S7d",scene="Dirty",cam=c.name,f0=1,f1=96))     # dirty plate for the wipe
# S8 2:50-3:00 crane up and away, to the lit window and night sky
c=make_cam("Cam_S8",[(721,(0.85,-3.4,0.9),(1.2,-0.75,0.22),32),(960,(0.6,-9.5,6.5),(1.0,0.0,6.0),22)])
shots.append(dict(id="S8",scene="Clean",cam=c.name,f0=721,f1=960))

# extend Clean tuxedo eat behaviour (loop the eat strip) so Clean can run 40 s
tux=bpy.data.objects["C_cat_tuxedo_tipped_rig"]
for tr in tux.animation_data.nla_tracks:
    for st in tr.strips:
        if st.name.startswith("eat"):
            st.action_frame_start=1; st.action_frame_end=240
            st.repeat=(1000-st.frame_start)/239.0
for scn in (D,C): scn.frame_end=2400 if scn is D else 960
for s in (D,C):
    for o in s.objects:
        if o.type=='CAMERA' and o.name.startswith("Cam_"): pass

# ---- 2D marker tracks for the phone scan (S4) and the clean shot (S7)
def head_world(rigname, bone):
    arm=bpy.data.objects[rigname]; pb=arm.pose.bones[bone]; return arm.matrix_world@pb.tail
def obj_center(name, zoff=0.0):
    o=bpy.data.objects[name]; bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    v=sum(bb,Vector())/8; v.z=max(p.z for p in bb)+zoff; return v
tracks={}
def track(scene, camname, f0, f1, items):
    s=bpy.data.scenes[scene]; cam=bpy.data.objects[camname]; out=[]
    for fr in range(f0,f1+1):
        s.frame_set(fr); row={}
        for key,fn in items.items():
            p=world_to_camera_view(s,cam,fn()); row[key]=[round(p.x,4),round(1-p.y,4),round(p.z,3)]
        out.append(row)
    return out
tracks["S4"]=track("Dirty","Cam_S4",721,1440,{
    "leftover":lambda: obj_center("D_leftover_box"),
    "bowls":lambda: obj_center("D_bowls"),
    "feces":lambda: obj_center("D_feces_1"),
    "bag":lambda: obj_center("D_plastic_bag"),
    "feedbag":lambda: obj_center("D_feed_bag"),
    "tabby":lambda: head_world("D_cat_tabby_intact_rig","tripo::Head_0"),
    "tuxedo":lambda: head_world("D_cat_tuxedo_intact_rig","tripo::Head_2"),
    "kitten":lambda: head_world("D_kitten_intact_rig","tripo::Head_1"),
    "orange":lambda: head_world("D_cat_orange_tipped_rig","tripo::Head_1"),
    "gray":lambda: head_world("D_cat_gray_tipped_rig","tripo::Head_1"),
})
tracks["S7"]=track("Clean","Cam_S7",1,720,{
    "bowls":lambda: obj_center("C_bowls"),
    "house":lambda: obj_center("C_cat_house"),
    "orange":lambda: head_world("C_cat_orange_tipped_rig","tripo::Head_0"),
    "gray":lambda: head_world("C_cat_gray_tipped_rig","tripo::Head_0"),
    "tuxedo":lambda: head_world("C_cat_tuxedo_tipped_rig","tripo::Head_2"),
})
json.dump(dict(shots=shots,tracks=tracks),open("/home/user/ccp-demo/video/shots.json","w"))
bpy.ops.wm.save_as_mainfile(filepath="/home/user/ccp-demo/shots.blend", compress=True)
print("shots saved", [s["id"] for s in shots])
