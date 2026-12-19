# v2 cameras following the script and the requested camera language. Dirty frame = t*24+1 for t in [0,110).
import bpy, math, json, random
from mathutils import Vector, Euler
rnd=random.Random(3)
D=bpy.data.scenes["Dirty"]; C=bpy.data.scenes["Clean"]; camcol=bpy.data.collections["Camera"]
def look(loc,tgt): return (Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
def make_cam(name, keys, shake=0.0, dof=None, interp='BEZIER'):
    """keys: (frame, loc, target, lens[, focus_dist, fstop])"""
    cd=bpy.data.cameras.new(name); cam=bpy.data.objects.new(name,cd); camcol.objects.link(cam); cam.rotation_mode='XYZ'
    cd.sensor_width=36
    prev=None
    for k in keys:
        fr,loc,tgt,ln=k[:4]
        q=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y')
        e=q.to_euler('XYZ',prev) if prev is not None else q.to_euler('XYZ'); prev=e
        cam.location=loc; cam.rotation_euler=e; cd.lens=ln
        cam.keyframe_insert("location",frame=fr); cam.keyframe_insert("rotation_euler",frame=fr); cd.keyframe_insert("lens",frame=fr)
        if len(k)>4:
            cd.dof.use_dof=True; cd.dof.focus_distance=k[4]; cd.dof.aperture_fstop=k[5]
            cd.dof.keyframe_insert("focus_distance",frame=fr); cd.dof.keyframe_insert("aperture_fstop",frame=fr)
    for ad in (cam.animation_data, cd.animation_data):
        if not ad: continue
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation=interp; kp.handle_left_type='AUTO_CLAMPED'; kp.handle_right_type='AUTO_CLAMPED'
    if shake>0:
        for fc in cam.animation_data.action.fcurves:
            m=fc.modifiers.new('NOISE'); m.scale=30; m.strength=shake*(1.0 if fc.data_path=="rotation_euler" else 0.5); m.phase=rnd.uniform(0,100)
    return cam
def head_pos(rig,bone,fr,scene):
    scene.frame_set(fr); a=bpy.data.objects[rig]; return a.matrix_world@a.pose.bones[bone].tail
def dist(a,b): return (Vector(a)-Vector(b)).length
FEED=(1.15,-0.8,0.2); WIDE=((-0.1,-8.0,2.5),(0.55,0.0,2.4)); WIN=(1.2,0.1,4.7)
shots=[]
def add(id_,scene,cam,f0,f1,blur=False): shots.append(dict(id=id_,scene=scene,cam=cam.name,f0=f0,f1=f1,blur=blur))
# A1 0-6s  establishing: from the mouth of the lane at eye height, a slow even push in to the feeding point (pole frames the left)
KB=(1.31,-0.99,0.08)   # where her kibble lands (measured); she squats facing the wall
c=make_cam("V_A1",[(1,(-2.6,-7.0,1.6),(0.9,-0.4,1.75),20,7.6,4.0),(144,(-1.0,-4.8,1.55),(1.0,-0.5,1.5),20,4.9,4.0)],interp='LINEAR')
add("A1","Dirty",c,1,144)
# A2 6-12s  follow: slow half orbit around the auntie as she stands, slight pull back, she turns and walks off
AC=Vector((1.25,-1.45,0.75)); ks=[]
for i,fr in enumerate(range(145,289,24)):
    t=i/5; ang=math.radians(-52-26*t); r=3.0+0.45*t
    ks.append((fr,(AC.x+r*math.cos(ang),AC.y+r*math.sin(ang),1.55-0.15*t),(1.2-0.9*t,-1.4-0.9*t,0.75),30,r,4.0))
ks.append((288,(AC.x+3.45*math.cos(math.radians(-78)),AC.y+3.45*math.sin(math.radians(-78)),1.4),(0.3,-2.3,0.7),30,3.0,4.0))
c=make_cam("V_A2",ks); add("A2","Dirty",c,145,288)
# A3 12-18s  low angle, tilting up: the building rises and reveals the lit window with someone looking down
c=make_cam("V_A3",[(289,(0.85,-2.9,0.14),(1.15,-0.6,0.32),24),(330,(0.88,-3.0,0.18),(1.15,-0.5,0.6),24),(432,(1.0,-3.5,0.4),WIN,22)])
add("A3","Dirty",c,289,432)
# B1 18-25s  mid shot, lateral truck along the mess on the ground
c=make_cam("V_B1",[(433,(-0.25,-2.35,0.55),(0.05,-0.8,0.08),30),(600,(2.25,-2.35,0.55),(2.0,-0.8,0.08),30)],interp='BEZIER')
add("B1","Dirty",c,433,600)
# B2 25-31s  fast dolly in to the neighbour's window
c=make_cam("V_B2",[(601,(1.2,-7.4,1.8),(1.2,0.0,4.4),28),(640,(1.2,-7.2,1.85),(1.2,0.0,4.45),28),(688,(1.22,-2.9,4.05),(1.22,0.2,4.62),30),(744,(1.22,-2.75,4.07),(1.22,0.2,4.62),30)])
add("B2","Dirty",c,601,744)
# B3 31-38s  dolly zoom on the feeding spot: same subject size, the world around it shifts
T3=Vector((1.15,-0.8,0.3)); p0=Vector((1.0,-2.6,1.2)); p1=Vector((0.6,-7.5,2.4)); d0=(p0-T3).length; ks=[]
for i,fr in enumerate(range(745,913,12)):
    t=(fr-745)/(912-745); t=t*t*(3-2*t); p=p0.lerp(p1,t); ks.append((fr,tuple(p),tuple(T3),22*(p-T3).length/d0))
ks.append((912,tuple(p1),tuple(T3),22*(p1-T3).length/d0))
c=make_cam("V_B3",ks,interp='LINEAR'); add("B3","Dirty",c,745,912)
# C 38-60s  phone POV, handheld (motion blur on)
c=make_cam("V_C",[(913,(0.95,-3.05,1.38),(1.2,-0.85,0.15),26),(1440,(1.15,-2.95,1.42),(1.2,-0.85,0.15),26)],shake=0.004)
add("C","Dirty",c,913,1440,blur=True)
# D 60-85s  slow arc around the spot with a gentle push; focus racks from near to the cats
ks=[]
for i,fr in enumerate(range(1441,2041,100)):
    t=(fr-1441)/600; ang=math.radians(-130+45*t); r=3.1-0.5*t
    ks.append((fr,(FEED[0]+r*math.cos(ang)*0.9,FEED[1]+r*math.sin(ang),1.3-0.15*t),FEED,30,max(0.8,r*0.4+ (r-0.8)*t),3.2))
ks.append((2040,(FEED[0]+2.6*math.cos(math.radians(-85))*0.9,FEED[1]+2.6*math.sin(math.radians(-85)),1.15),FEED,30,2.55,3.2))
c=make_cam("V_D",ks); add("D","Dirty",c,1441,2040)
# E1/E2 85-101s  extreme close-up on the ear tips, slow push with a slight lateral slide
def ear_shot(name,rig,bone,face_deg,f0,f1):
    D.frame_set(f0); arm=bpy.data.objects[rig]; pb=arm.pose.bones[bone]
    hb=arm.matrix_world@pb.head; ht=arm.matrix_world@pb.tail
    tgt=(hb+ht)/2+Vector((0,0,0.035))
    ang=math.radians(face_deg+50); side=Vector((math.cos(ang),math.sin(ang),0)); lat=Vector((-side.y,side.x,0))
    a=tgt+side*0.78+Vector((0,0,0.07))+lat*0.07; b=tgt+side*0.58+Vector((0,0,0.05))-lat*0.06
    return make_cam(name,[(f0,tuple(a),tuple(tgt),55,(a-tgt).length,2.4),(f1,tuple(b),tuple(tgt),58,(b-tgt).length,2.4)])
c=ear_shot("V_E1","D_cat_orange_tipped_rig","tripo::Head_1",-75,2041,2232); add("E1","Dirty",c,2041,2232)
c=ear_shot("V_E2","D_cat_gray_tipped_rig","tripo::Head_1",-140,2233,2424); add("E2","Dirty",c,2233,2424)
# E3 101-110s  pull back from the kitten hiding beside the box, slight lateral
kp=head_pos("D_kitten_intact_rig","tripo::Head_1",2425,D)
c=make_cam("V_E3",[(2425,(kp.x-0.25,kp.y-0.55,kp.z+0.02),tuple(kp),45,0.6,2.0),(2640,(kp.x-0.75,kp.y-1.9,kp.z+0.35),(kp.x+0.15,kp.y+0.1,kp.z-0.02),34,2.0,3.0)])
add("E3","Dirty",c,2425,2640)
# Gd  dirty plate for the wipe, same locked wide frame (auntie long gone)
c=make_cam("V_Gd",[(1500,WIDE[0],WIDE[1],22),(1596,WIDE[0],WIDE[1],22)]); add("Gd","Dirty",c,1500,1595)
# G 138-165s (Clean 1-648) locked wide for the wipe, then slow dolly in on the calm ear-tipped cats
c=make_cam("V_G",[(1,WIDE[0],WIDE[1],22),(96,WIDE[0],WIDE[1],22),(380,(0.6,-4.6,1.3),(1.15,-0.75,0.3),28),(648,(0.9,-3.1,0.75),(1.25,-0.75,0.22),34)])
add("G","Clean",c,1,648)
# H 165-180s (Clean 649-1008) low angle, rising reveal and slow dolly out to the whole alley at night
c=make_cam("V_H",[(649,(0.9,-3.1,0.75),(1.25,-0.75,0.22),34),(720,(0.8,-3.8,0.35),(1.2,-0.6,0.6),30),(1008,(0.3,-10.5,0.9),(1.0,0.0,5.4),20)])
add("H","Clean",c,649,1008)
json.dump(dict(shots=shots),open("/home/user/ccp-demo/video/shots_v2.json","w"),indent=1)
bpy.ops.wm.save_as_mainfile(filepath="/home/user/ccp-demo/shots_v2.blend", compress=True)
print("v2 shots saved",[s["id"] for s in shots])
