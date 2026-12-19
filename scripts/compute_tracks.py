import bpy, json, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
scn=sys.argv[sys.argv.index("--")+1]
s=bpy.context.scene; assert s.name==scn
def head_world(rig,bone):
    a=bpy.data.objects[rig].evaluated_get(bpy.context.evaluated_depsgraph_get()); return a.matrix_world@a.pose.bones[bone].tail
def obj_center(name):
    o=bpy.data.objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get()); bb=[o.matrix_world@Vector(c) for c in o.bound_box]; v=sum(bb,Vector())/8; v.z=max(p.z for p in bb); return v
if scn=="Dirty":
    sid,cam,f0,f1="S4","Cam_S4",721,1440
    items={"leftover":lambda: obj_center("D_leftover_box"),"bowls":lambda: obj_center("D_bowls"),"feces":lambda: obj_center("D_feces_1"),
      "bag":lambda: obj_center("D_plastic_bag"),"feedbag":lambda: obj_center("D_feed_bag"),
      "tabby":lambda: head_world("D_cat_tabby_intact_rig","tripo::Head_0"),"tuxedo":lambda: head_world("D_cat_tuxedo_intact_rig","tripo::Head_2"),
      "kitten":lambda: head_world("D_kitten_intact_rig","tripo::Head_1"),"orange":lambda: head_world("D_cat_orange_tipped_rig","tripo::Head_1"),
      "gray":lambda: head_world("D_cat_gray_tipped_rig","tripo::Head_1")}
else:
    sid,cam,f0,f1="S7","Cam_S7",1,720
    items={"bowls":lambda: obj_center("C_bowls"),"house":lambda: obj_center("C_cat_house"),
      "orange":lambda: head_world("C_cat_orange_tipped_rig","tripo::Head_0"),"gray":lambda: head_world("C_cat_gray_tipped_rig","tripo::Head_0"),
      "tuxedo":lambda: head_world("C_cat_tuxedo_tipped_rig","tripo::Head_2")}
out=[]
for fr in range(f0,f1+1):
    s.frame_set(fr); row={}; camo=bpy.data.objects[cam].evaluated_get(bpy.context.evaluated_depsgraph_get())
    for k,fn in items.items():
        p=world_to_camera_view(s,camo,fn()); row[k]=[round(p.x,4),round(1-p.y,4),round(p.z,3)]
    out.append(row)
d=json.load(open("/home/user/ccp-demo/video/shots.json")); d["tracks"][sid]=out
json.dump(d,open("/home/user/ccp-demo/video/shots.json","w")); print("tracks",sid,out[0])
