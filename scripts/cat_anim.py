# Rigged stray cats (Tripo quadruped skeletons) + hand-built natural behaviour animation.
import bpy, math, random
from mathutils import Vector, Matrix, Quaternion
FPS=24

def import_rigged(fname, name, col):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=A+fname+".glb")
    new=[o for o in bpy.data.objects if o not in before]
    arm=[o for o in new if o.type=='ARMATURE'][0]
    meshes=[o for o in new if o.type=='MESH' and o.name.lower().startswith('tripo')]
    for o in new:
        if o is not arm and o not in meshes: bpy.data.objects.remove(o)
    for o in [arm]+meshes:
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
    arm.name=name+"_rig"; mesh=meshes[0]; mesh.name=name
    # very dense meshes (5M tris) slow every check and render: decimate before skinning, weights are kept
    nf=len(mesh.data.polygons)
    if nf>900000:
        bpy.context.view_layer.objects.active=mesh
        m=mesh.modifiers.new("dec","DECIMATE"); m.ratio=420000/nf
        while mesh.modifiers.find("dec")>0: bpy.ops.object.modifier_move_up({"object":mesh},modifier="dec") if False else mesh.modifiers.move(mesh.modifiers.find("dec"),0)
        with bpy.context.temp_override(object=mesh,active_object=mesh):
            bpy.ops.object.modifier_apply(modifier="dec")
        print("decimated",name,nf,"->",len(mesh.data.polygons))
    arm.rotation_mode='XYZ'; arm.animation_data_clear() if not arm.animation_data or not arm.animation_data.action else None
    return arm, mesh

def arm_axes(arm, head_bone):
    """forward / left / up in armature space from Root to head tip"""
    hb=arm.data.bones[head_bone]
    f=Vector((hb.tail_local.x, hb.tail_local.y, 0))
    if f.length < 0.6*(hb.tail_local-hb.head_local).length:
        # head bone points mostly up (standing rigs): use body -> head instead
        rb=arm.data.bones[0]; d=hb.tail_local-rb.head_local; f=Vector((d.x,d.y,0))
    f.normalize()
    up=Vector((0,0,1)); left=up.cross(f); left.normalize()
    return f,left,up

def eartip_cut(arm, mesh, head_bones, scale_hint):
    """TNR ear tip: flatten the top of the LEFT ear (relative to the cat's facing)."""
    f,l,u=arm_axes(arm, head_bones[-1])
    hb=arm.data.bones[head_bones[-1]]
    hc=(hb.head_local+hb.tail_local)/2
    V=mesh.data.vertices
    R=0.16
    cand=[v for v in V if (v.co-hc).length<R*1.6 and (v.co-hc).dot(l)>0.015 and v.co.z>hc.z]
    if not cand: return False
    tip=max(cand,key=lambda v:v.co.z).co.copy()
    cut=tip.z-0.06
    for v in V:
        d=v.co-tip; d.z=0
        if d.length<0.09 and v.co.z>cut and (v.co-hc).dot(l)>0.0: v.co.z=cut+(v.co.z-cut)*0.06
    mesh.data.update(); return True

def ease(t): return t*t*(3-2*t)

class Track:
    """Piecewise eased value track: keys [(frame, value)], holds between, smooth transitions."""
    def __init__(self, keys): self.k=sorted(keys)
    def __call__(self, fr):
        k=self.k
        if fr<=k[0][0]: return k[0][1]
        for (f0,v0),(f1,v1) in zip(k[:-1],k[1:]):
            if f0<=fr<=f1:
                t=(fr-f0)/max(1e-6,(f1-f0)); return v0+(v1-v0)*ease(t)
        return k[-1][1]

def pose_rot(arm, pbname, rots):
    """rots: list of (axis in armature space, angle) -> set pose bone quaternion in its rest frame."""
    pb=arm.pose.bones[pbname]; pb.rotation_mode='QUATERNION'
    Mr=arm.data.bones[pbname].matrix_local.to_3x3()
    R=Matrix.Identity(3)
    for ax,ang in rots: R=Matrix.Rotation(ang,3,ax)@R
    q=(Mr.inverted()@R@Mr).to_quaternion()
    pb.rotation_quaternion=q

def animate(arm, spec, f0, f1, step=1):
    """spec: dict with head bones, neck, tail chain, spine, and behaviour tracks (functions of frame)."""
    f,l,u=arm_axes(arm, spec["head"][-1])
    L=f1-f0+1
    for fr in range(f0, f1+1, step):
        t=(fr-f0)/L
        yaw=spec.get("yaw",lambda fr:0)(fr); pitch=spec.get("pitch",lambda fr:0)(fr); roll=spec.get("roll",lambda fr:0)(fr)
        chew=spec.get("chew",0)*spec.get("chew_on",lambda fr:0)(fr)*math.sin(2*math.pi*fr/ (FPS/3.2))
        # neck takes 40%, head bones share 60%
        for bn,w in [(n,0.4/len(spec["neck"])) for n in spec["neck"]]+[(h,0.6/len(spec["head"])) for h in spec["head"]]:
            pose_rot(arm,bn,[(u,yaw*w),(l,(pitch+chew*(0 if bn in spec["neck"] else 1.6))*w),(f,roll*w)])
            arm.pose.bones[bn].keyframe_insert("rotation_quaternion",frame=fr)
        # breathing on spine
        br=spec.get("breath",0.02)*math.sin(2*math.pi*t*spec.get("breath_cycles",4))
        for i,sb in enumerate(spec.get("spine",[])):
            pose_rot(arm,sb,[(l,br*(1 if i%2==0 else -0.6))]); arm.pose.bones[sb].keyframe_insert("rotation_quaternion",frame=fr)
        # tail: travelling wave, amplitude grows to the tip
        tc=spec.get("tail",[]); n=len(tc)
        for i,tb in enumerate(tc):
            a=spec.get("tail_amp",0.25)*(0.35+0.65*(i+1)/n)
            sway=a*math.sin(2*math.pi*(t*spec.get("tail_cycles",2))-i*0.7)
            flick=spec.get("tail_flick",lambda fr:0)(fr)*(i+1)/n
            lift=spec.get("tail_lift",0)*(i+1)/n
            pose_rot(arm,tb,[(u,sway+flick),(l,-lift)]); arm.pose.bones[tb].keyframe_insert("rotation_quaternion",frame=fr)
    ad=arm.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if spec.get("loop",True): fc.modifiers.new('CYCLES')

def look_track(f0, f1, looks, trans=7):
    """looks: list of (start_frac, value); holds each value, eased snap of `trans` frames; loops back to first."""
    L=f1-f0; keys=[]
    pts=[(f0+int(s*L),v) for s,v in looks]
    for i,(fr,v) in enumerate(pts):
        nxt=pts[i+1][0] if i+1<len(pts) else f1
        keys.append((fr,v)); keys.append((max(fr,nxt-trans),v))
    keys.append((f1,pts[0][1]))
    return Track(keys)

def gate(f0,f1,on_ranges):
    """1 inside fractional ranges, eased edges (for chewing on/off)."""
    L=f1-f0
    def g(fr):
        x=(fr-f0)/L; v=0
        for a,b in on_ranges:
            v=max(v, min(ease(min(1,max(0,(x-a)/0.02))), ease(min(1,max(0,(b-x)/0.02)))))
        return v
    return g

def place(arm, loc, face_deg, scale, head_bone):
    f,_,_=arm_axes(arm, head_bone)
    cur=math.atan2(f.y,f.x)
    arm.scale=(scale,scale,scale); arm.location=loc
    arm.rotation_euler=(0,0,math.radians(face_deg)-cur)
