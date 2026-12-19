# Per-version window: Dirty = lit room, curtains open, neighbour looking down; Clean = window shut, curtains drawn, light off.
import bpy, bmesh, math
from mathutils import Vector
def _coll(name, scene):
    c=bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in scene.collection.children: scene.collection.children.link(c)
    return c
DSC=bpy.data.scenes["Dirty"]; CSC=bpy.data.scenes["Clean"]
WL=_coll("Window_Lit",DSC); WD=_coll("Window_Dark",CSC)
lit=[o for o in bpy.data.objects if o.name.startswith(("win_room","win_pane_L","curtain_")) or o.name=="window_spill"]
for o in lit:
    for c in list(o.users_collection): c.objects.unlink(o)
    WL.objects.link(o)
# neighbour standing behind the open window, backlit -> reads as a silhouette
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath="/home/user/ccp-demo/assets/neighbor_window.glb")
new=[o for o in bpy.data.objects if o not in before]
nb=[o for o in new if o.type=='MESH'][0]
for o in new:
    if o is not nb: bpy.data.objects.remove(o)
nb.parent=None; nb.rotation_mode='XYZ'
h=nb.dimensions.z; s=1.66/h; nb.data.transform(__import__('mathutils').Matrix.Scale(s,4)); nb.matrix_world=__import__('mathutils').Matrix.Identity(4)
for c in list(nb.users_collection): c.objects.unlink(nb)
WL.objects.link(nb); nb.name="neighbor_at_window"
nb.location=(1.45,0.33,3.40); nb.rotation_euler=(0,0,math.radians(-90))   # model faces +X -> turn to face the street (-Y)
# a backlit figure: darken him so he reads as a silhouette against the lit room
for i,m in enumerate(nb.data.materials):
    m2=m.copy(); nt=m2.node_tree; b=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]
    if b.inputs['Base Color'].is_linked:
        src=b.inputs['Base Color'].links[0].from_socket
        mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs['Factor'].default_value=1.0; mx.inputs['B'].default_value=(0.10,0.09,0.09,1)
        nt.links.new(src,mx.inputs['A']); nt.links.new(mx.outputs['Result'],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=0.95
    nb.data.materials[i]=m2
# Clean: dark room, two closed panes, curtains drawn across
WX,WZ,WW,WH=1.2,4.7,2.0,1.5
def boxw(name,loc,size,m):
    me=bpy.data.meshes.new(name); bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1.0); bmesh.ops.scale(bm,vec=size,verts=bm.verts); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(name,me); WD.objects.link(o); o.location=loc; me.materials.append(m); return o
def mat(name,col,rough=0.8,emit=None,estr=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*col,1); b.inputs["Roughness"].default_value=rough
    if emit: b.inputs["Emission Color"].default_value=(*emit,1); b.inputs["Emission Strength"].default_value=estr
    return m
boxw("win_dark_room",(WX,0.45,WZ),(WW,0.05,WH),mat("room_dark",(0.015,0.015,0.018),0.9))
glass=mat("glass_closed",(0.05,0.06,0.07),0.08)
boxw("win_pane_closed_L",(WX-WW/4,0.06,WZ),(WW/2-0.03,0.02,WH-0.06),glass)
boxw("win_pane_closed_R",(WX+WW/4,0.09,WZ),(WW/2-0.03,0.02,WH-0.06),glass)
cur=mat("curtain_closed",(0.32,0.24,0.17),0.95)
for k in range(22):
    x=WX-WW/2+0.06+k*(WW-0.12)/21
    me=bpy.data.meshes.new(f"curtain_closed_{k}"); bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=10,radius1=0.05,radius2=0.05,depth=WH-0.08); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(me.name,me); WD.objects.link(o); o.location=(x,0.22+0.015*math.sin(k*1.7),WZ-0.02); me.materials.append(cur)
print("window states ok")
