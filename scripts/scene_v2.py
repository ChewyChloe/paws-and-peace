# v2 additions on top of build_scene.py: window states, the auntie feeding then leaving, kibble falling,
# intact cats arriving one after another (Tripo walk, path-driven), behaviour loops blended in after arrival.
import bpy, math, random
from mathutils import Vector, Matrix
exec(open('/home/user/ccp-demo/scripts/window_states.py').read())
DSC=bpy.data.scenes["Dirty"]; CSC=bpy.data.scenes["Clean"]
DSC.frame_start=1; DSC.frame_end=2760
CSC.frame_start=1; CSC.frame_end=1010
rr=random.Random(4)

# ---------- auntie: Tripo pour (squat, pour, stand) + in-place walk cycle via NLA, moved along a path (Follow Path) ----------
before=set(bpy.data.objects); before_act=set(bpy.data.actions)
bpy.ops.import_scene.gltf(filepath="/home/user/ccp-demo/assets/auntie_rigged_pour_walk.glb")
new_acts=[x for x in bpy.data.actions if x not in before_act]
new=[o for o in bpy.data.objects if o not in before]
aarm=[o for o in new if o.type=='ARMATURE'][0]
ames=[o for o in new if o.type=='MESH' and o.name.startswith('tripo')]
for o in new:
    if o is not aarm and o not in ames: bpy.data.objects.remove(o)
for o in [aarm]+ames:
    for c in list(o.users_collection): c.objects.unlink(o)
    bpy.data.collections["Dirty"].objects.link(o)
aarm.name="Auntie_rig"; ames[0].name="Auntie"
for m in ames[0].data.materials:
    for n in m.node_tree.nodes:
        if n.type=='BSDF_PRINCIPLED': n.inputs['Roughness'].default_value=max(0.7,n.inputs['Roughness'].default_value)
acts=[x for x in bpy.data.actions if x.users==0 or x==aarm.animation_data.action]
pour=[x for x in new_acts if x.name.startswith("a woman squats")][0]
walkA=[x for x in new_acts if x is not pour][0]
aarm.animation_data.action=None
S_A=1.62/ames[0].dimensions.z
aarm.scale=(S_A,S_A,S_A); aarm.rotation_mode='XYZ'
P0=Vector((1.42,-1.18,0.04)); POUR_FACE=111.0          # faces the wall, slightly left, while pouring
aarm.location=P0; aarm.rotation_euler=(0,0,0)
act_start=12; POUR_END=165                              # action frames: squat+pour 0-96, stand 96-165
t_walk=act_start+POUR_END-10
trA=aarm.animation_data.nla_tracks.new(); sA=trA.strips.new("pour",act_start,pour)
sA.action_frame_start=0; sA.action_frame_end=POUR_END; sA.blend_out=14
trB=aarm.animation_data.nla_tracks.new(); sB=trB.strips.new("walk",t_walk,walkA)
sB.repeat=12; sB.blend_in=14
# the Tripo biped walk carries root motion on the Hip X channel: strip it to make a true in-place cycle,
# and let the path move her at exactly that speed (no foot sliding, no double movement)
hipx=[fc for fc in walkA.fcurves if fc.data_path=='pose.bones["Hip"].location' and fc.array_index==0][0]
k=hipx.keyframe_points; dist_cycle=k[-1].co[1]-k[0].co[1]; frames_cycle=k[-1].co[0]-k[0].co[0]
walkA.fcurves.remove(hipx)
hb=aarm.data.bones["Hip"]
fwd=(hb.matrix_local.to_3x3()@Vector((1,0,0))); fwd.z=0; fwd.normalize()
vv=abs(dist_cycle)/frames_cycle
if dist_cycle<0: fwd=-fwd
v_walk=vv*S_A
# the route: turn toward the street, clear of the takeaway box and the plastic bag, exit left along the lane
route=[P0,Vector((1.32,-1.78,0.04)),Vector((1.0,-2.38,0.04)),Vector((0.2,-2.95,0.04)),Vector((-1.2,-3.25,0.04)),Vector((-3.8,-3.4,0.04))]
cu=bpy.data.curves.new("AuntiePath",'CURVE'); cu.dimensions='3D'; spn=cu.splines.new('NURBS'); spn.points.add(len(route)-1)
for i,p in enumerate(route): spn.points[i].co=(p.x,p.y,p.z,1)
spn.use_endpoint_u=True; spn.order_u=3; cu.use_path=True; cu.path_duration=100
path=bpy.data.objects.new("AuntiePath",cu); bpy.data.collections["Dirty"].objects.link(path); path.hide_render=True
L=sum(((route[i+1]-route[i]).length for i in range(len(route)-1)),0.0)*1.02
con=aarm.constraints.new('FOLLOW_PATH'); con.target=path; con.use_curve_follow=True; con.use_fixed_location=True
# forward axis of the rig while walking
ax=max([('FORWARD_X',fwd.x),('FORWARD_Y',fwd.y),('TRACK_NEGATIVE_X',-fwd.x),('TRACK_NEGATIVE_Y',-fwd.y)],key=lambda k:k[1])[0]
con.forward_axis=ax; con.up_axis='UP_Z'
T_walk=int(L/max(v_walk,0.01))
aarm.location=(0,0,0); aarm.rotation_euler=(0,0,0)     # the path carries her; she starts exactly at route[0]=P0
con.influence=1.0
con.offset_factor=0.0; con.keyframe_insert("offset_factor",frame=t_walk); con.offset_factor=1.0; con.keyframe_insert("offset_factor",frame=t_walk+T_walk)
for fc in aarm.animation_data.action.fcurves:
    for kp in fc.keyframe_points: kp.interpolation='LINEAR'
# while pouring she faces the wall: rotate in the path frame, then turn in place to the route as the walk blends in
DSC.frame_set(act_start+5)
m=aarm.matrix_world.to_3x3(); facing=-(m@Vector((0,1,0))); cur=math.atan2(facing.y,facing.x)
delta=math.radians(POUR_FACE)-cur
aarm.rotation_euler=(0,0,delta); aarm.keyframe_insert("rotation_euler",frame=1); aarm.keyframe_insert("rotation_euler",frame=t_walk-4)
aarm.rotation_euler=(0,0,0); aarm.keyframe_insert("rotation_euler",frame=t_walk+14)
END_A=t_walk+T_walk
for o in [aarm]+ames:
    o.hide_render=False; o.keyframe_insert("hide_render",frame=END_A-1); o.hide_render=True; o.keyframe_insert("hide_render",frame=END_A)
    o.hide_viewport=False; o.keyframe_insert("hide_viewport",frame=END_A-1); o.hide_viewport=True; o.keyframe_insert("hide_viewport",frame=END_A)
print("auntie walk speed m/frame",round(v_walk,4),"axis",ax,"path len",round(L,2),"frames",T_walk)
# ---------- kibble pouring from the bag in her right hand ----------
kib=bpy.data.materials.get("kibble")
hand=aarm.pose.bones["R_Hand"]
pieces=[]
for i in range(70):
    fr0=act_start+18+int(i*0.9)+rr.randint(0,2)            # stream while squatting
    DSC.frame_set(fr0); hp=aarm.matrix_world@hand.tail
    me=bpy.data.meshes.new(f"pour_kibble_{i}"); import bmesh
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=1,radius=rr.uniform(0.006,0.009)); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(me.name,me); bpy.data.collections["Dirty"].objects.link(o); me.materials.append(kib)
    o.scale=(1,1,0.65)
    land=Vector((hp.x+rr.gauss(0,0.05)+0.05,hp.y+rr.gauss(0,0.05)+0.08,0.047))
    o.location=(0,0,-5); o.keyframe_insert("location",frame=fr0-1)
    o.location=hp; o.keyframe_insert("location",frame=fr0)
    t=max(3,int(math.sqrt(2*max(0.05,hp.z-0.05)/9.81)*24))
    o.location=land; o.keyframe_insert("location",frame=fr0+t)
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation='LINEAR'
        if fc.array_index==2:   # fall with gravity: ease-in on z
            fc.keyframe_points[-1].interpolation='LINEAR'; fc.keyframe_points[-2].interpolation='QUAD'; fc.keyframe_points[-2].easing='EASE_IN'
        fc.keyframe_points[0].interpolation='CONSTANT'

# ---------- intact cats arrive one after another ----------
def walk_in(rig_name, path, t0, final_face):
    arm=bpy.data.objects[rig_name]
    beh=arm.animation_data.action; arm.animation_data.action=None
    walk=bpy.data.actions[arm["walk_action"]]
    f,_,_=arm_axes(arm, "tripo::Head_0")
    rigfwd=math.atan2(f.y,f.x)
    # stance speed from a paw (stance phase) -> no foot sliding
    paw=[b for b in arm.pose.bones if b.name.endswith(("Limb_3","Limb_4","Limb_2"))][0]
    arm.animation_data.action=walk; pts=[]
    rot0=arm.rotation_euler.copy(); arm.rotation_euler=(0,0,0); loc0=arm.location.copy(); arm.location=(0,0,0)
    for fr in range(0,int(walk.frame_range[1])):
        DSC.frame_set(fr); pts.append(arm.matrix_world@paw.tail)
    arm.animation_data.action=None
    zmin=min(p.z for p in pts); fw=Vector((math.cos(rigfwd),math.sin(rigfwd),0))
    stance=[i for i in range(1,len(pts)) if pts[i].z<zmin+0.006 and pts[i-1].z<zmin+0.006]
    spd=[-(pts[i]-pts[i-1]).dot(fw) for i in stance]
    v=max(0.006,sum(spd)/len(spd)) if spd else 0.017   # ground speed = paw speed during stance, so no sliding
    a=Vector(path[0]); b=Vector(path[1]); d=(b-a).length; T=max(30,int(d/v))
    head=math.atan2((b-a).y,(b-a).x)
    arm.location=a; arm.rotation_euler=(0,0,head-rigfwd)
    arm.keyframe_insert("location",frame=t0); arm.keyframe_insert("rotation_euler",frame=t0)
    arm.location=b; arm.keyframe_insert("location",frame=t0+T)
    arm.rotation_euler=(0,0,head-rigfwd); arm.keyframe_insert("rotation_euler",frame=t0+T-8)
    arm.rotation_euler=(0,0,math.radians(final_face)-rigfwd); arm.keyframe_insert("rotation_euler",frame=t0+T+10)
    for fc in arm.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation='LINEAR' if fc.data_path=="location" else 'BEZIER'
    # hidden until it walks into the scene
    for o in [arm]+list(arm.children):
        o.hide_render=True; o.keyframe_insert("hide_render",frame=t0-1); o.hide_render=False; o.keyframe_insert("hide_render",frame=t0)
    tr=arm.animation_data.nla_tracks.new(); s1=tr.strips.new("walk",t0,walk)
    s1.repeat=(T+10)/max(1,(walk.frame_range[1]-walk.frame_range[0])); s1.blend_out=10
    tr2=arm.animation_data.nla_tracks.new(); s2=tr2.strips.new("behave",t0+T-6,beh)
    s2.action_frame_start=1; s2.action_frame_end=192; s2.repeat=(2800-(t0+T-6))/191.0; s2.blend_in=12
    return T

# ---------- walking posture: the rigs are modelled head-down (eating), so walking needs its own carriage ----------
def walk_posture(arm, spec, w0, w1, cycle, head_up=0.85, back=0.10, tail_up=0.75, fade=14):
    """layered on top of the walk strip (COMBINE): head and neck up, back a touch straighter, tail carried up,
    a small head bob locked to the step; full from w0 to w1-fade, then blends back to the eating pose by w1+4"""
    f,l,u=arm_axes(arm, spec["head"][-1])
    keep=arm.animation_data.action; act=bpy.data.actions.new(arm.name+"_walkpose"); arm.animation_data.action=act
    bones=spec["neck"]+spec["head"]+spec["spine"]+spec["tail"]
    for fr in range(w0-2, w1+6):
        ph=2*math.pi*(fr-w0)/max(cycle,8)
        bob=0.045*math.sin(2*ph); sway=0.18*math.sin(ph)
        for bn in spec["neck"]: pose_rot(arm,bn,[(l,(-head_up+bob)*0.4/len(spec["neck"]))])
        for bn in spec["head"]: pose_rot(arm,bn,[(l,(-head_up*0.6+bob*0.6)/len(spec["head"]))])
        for bn in spec["spine"]: pose_rot(arm,bn,[(l,-back/len(spec["spine"]))])
        n=len(spec["tail"])
        for i,bn in enumerate(spec["tail"]):
            k=(i+1)/n; pose_rot(arm,bn,[(l,tail_up*(1.2-k)/n*1.6),(u,sway*k)])
        for bn in bones:
            if bn in arm.pose.bones: arm.pose.bones[bn].keyframe_insert("rotation_quaternion",frame=fr)
    arm.animation_data.action=keep
    for bn in bones:
        if bn in arm.pose.bones: arm.pose.bones[bn].rotation_quaternion=(1,0,0,0)
    tr=arm.animation_data.nla_tracks.new(); tr.name="walkpose"; st=tr.strips.new("walkpose",w0-2,act)
    st.blend_type='COMBINE'; st.use_animated_influence=True
    st.influence=0.0; st.keyframe_insert("influence",frame=w0-2); st.influence=1.0; st.keyframe_insert("influence",frame=w0+4)
    st.keyframe_insert("influence",frame=w1-fade); st.influence=0.0; st.keyframe_insert("influence",frame=w1+4)
# start points are outside the active camera at t0, so each cat walks in from the frame edge instead of popping in
T1=0   # the tabby is already eating when she pours
T2=walk_in("D_cat_tuxedo_intact_rig",((3.40,-2.30,0.04),(1.35,-1.62,0.04)),205,106)

print("v2 scene ok, auntie ends",END_A,"tabby walk",T1,"tuxedo walk",T2)
# ---------- feet on the ground (the squat sank her slippers 4-7 cm into the pavement) ----------
exec(open("/home/user/ccp-demo/scripts/ground_fix.py").read())
lift_rig(DSC,aarm,ames,1,END_A)
CAT_FIX=[("Dirty","D_cat_tabby_intact_rig",1,2760,12),("Dirty","D_cat_tuxedo_intact_rig",195,205+T2+40,1),
 ("Dirty","D_kitten_intact_rig",1,2760,4),("Dirty","D_cat_orange_tipped_rig",1,2760,12),("Dirty","D_cat_gray_tipped_rig",1,2760,12),
 ("Clean","C_cat_tuxedo_tipped_rig",1,200,1),("Clean","C_cat_orange_tipped_rig",1,1010,4),("Clean","C_cat_gray_tipped_rig",1,1010,4)]
for scn,cname,f0,f1,st in CAT_FIX:
    ca=bpy.data.objects.get(cname)
    if ca: lift_rig(bpy.data.scenes[scn],ca,[c for c in ca.children if c.type=='MESH'],f0,f1,step=st)
    else: print("ERROR missing",cname)
if bpy.context.window: bpy.context.window.scene=DSC
