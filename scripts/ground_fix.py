# keep characters on the pavement: measure the lowest skinned vertex per frame against the ground
# (frontage top 0.04, road 0.035 south of the kerb) and lift the rig with delta_location z where it sinks
import bpy, numpy as np
def ground_z(x,y): return np.where(y>-1.88,0.04,0.035)
def sink_profile(scene,meshes,frames,floor=0.0):
    out=[]
    if bpy.context.window: bpy.context.window.scene=scene
    for f in frames:
        scene.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); worst=floor
        for o in meshes:
            e=o.evaluated_get(dg)
            if e.hide_render: continue
            m=e.to_mesh(); n=len(m.vertices)
            if n:
                co=np.empty(n*3); m.vertices.foreach_get("co",co); co=co.reshape(-1,3)
                M=np.array(e.matrix_world); w=co@M[:3,:3].T+M[:3,3]
                low=w[w[:,2]<0.3]
                if len(low): worst=max(worst,float(np.max(ground_z(low[:,0],low[:,1])-low[:,2])))
            e.to_mesh_clear()
        out.append(worst)
    return np.array(out)
def lift_rig(scene,arm,meshes,f0,f1,margin=0.004,step=1):
    arm.delta_location=(0,0,0)
    fr=list(range(f0,f1+1,step)); raw=sink_profile(scene,meshes,fr,floor=-9.0)
    # two-way: the lowest point (a foot, or the body of a lying cat) always rests on the ground
    need=np.where(raw>-1,raw+margin,0.0)
    sm=np.convolve(np.pad(need,1,mode='edge'),np.ones(3)/3,mode='valid'); sm=np.maximum(sm,need)
    for f,z in zip(fr,sm):
        arm.delta_location=(0,0,float(z)); arm.keyframe_insert("delta_location",index=2,frame=f)
    if arm.animation_data is None or arm.animation_data.action is None: pass
    fc=[c for c in arm.animation_data.action.fcurves if c.data_path=="delta_location"][0]
    for kp in fc.keyframe_points: kp.interpolation='LINEAR'
    after=sink_profile(scene,meshes,fr)
    gap=-sink_profile(scene,meshes,fr,floor=-9.0); gap=gap[gap<1]
    print("GROUNDFIX",arm.name,"float max",round(float(gap.max()) if len(gap) else 0,3),"max sink before",round(float(raw[raw>-1].max()),3),"after",round(float(after.max()),4),"max lift",round(float(sm.max()),3))
    return float(after.max())
