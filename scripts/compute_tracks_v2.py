import bpy, json, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
scn=sys.argv[sys.argv.index("--")+1]; s=bpy.context.scene; assert s.name==scn
D=json.load(open("/home/user/ccp-demo/video/shots_v2.json"))
def ev(o): return o.evaluated_get(bpy.context.evaluated_depsgraph_get())
def bone(rig,b,up=0.0):
    a=ev(bpy.data.objects[rig]); return a.matrix_world@a.pose.bones[b].tail+Vector((0,0,up))
def top(name):
    o=ev(bpy.data.objects[name]); bb=[o.matrix_world@Vector(c) for c in o.bound_box]; v=sum(bb,Vector())/8; v.z=max(p.z for p in bb); return v
ITEMS={"C":{"leftover":lambda: top("D_leftover_box"),"bowls":lambda: top("D_bowls"),"feces":lambda: top("D_feces_1"),"bag":lambda: top("D_plastic_bag"),
          "tabby":lambda: bone("D_cat_tabby_intact_rig","tripo::Head_0"),"tuxedo":lambda: bone("D_cat_tuxedo_intact_rig","tripo::Head_2"),
          "kitten":lambda: bone("D_kitten_intact_rig","tripo::Head_1"),"orange":lambda: bone("D_cat_orange_tipped_rig","tripo::Head_1"),"gray":lambda: bone("D_cat_gray_tipped_rig","tripo::Head_1")},
       "E1":{"ear":lambda: bone("D_cat_orange_tipped_rig","tripo::Head_1",0.06)},
       "E2":{"ear":lambda: bone("D_cat_gray_tipped_rig","tripo::Head_1",0.06)},
       "E3":{"kitten":lambda: bone("D_kitten_intact_rig","tripo::Head_1",0.03)},
       "G":{"bowls":lambda: top("C_bowls"),"house":lambda: top("C_cat_house"),"orange":lambda: bone("C_cat_orange_tipped_rig","tripo::Head_0"),
          "gray":lambda: bone("C_cat_gray_tipped_rig","tripo::Head_0"),"tuxedo":lambda: bone("C_cat_tuxedo_tipped_rig","tripo::Head_2")}}
D.setdefault("tracks",{})
for sh in D["shots"]:
    if sh["scene"]!=scn or sh["id"] not in ITEMS: continue
    out=[]
    for fr in range(sh["f0"],sh["f1"]+1):
        s.frame_set(fr); cam=ev(bpy.data.objects[sh["cam"]]); row={}
        for k,fn in ITEMS[sh["id"]].items():
            p=world_to_camera_view(s,cam,fn()); row[k]=[round(p.x,4),round(1-p.y,4),round(p.z,3)]
        out.append(row)
    D["tracks"][sh["id"]]=out; print("track",sh["id"],out[0])
json.dump(D,open("/home/user/ccp-demo/video/shots_v2.json","w"))
