# Builds Taiwan alley base scene: building, ground, pole, plants, lights, camera.
import bpy, bmesh, math, random, mathutils
from mathutils import Vector
random.seed(7)
# --- reset
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
for blk in (bpy.data.meshes,bpy.data.materials,bpy.data.lights,bpy.data.cameras,bpy.data.curves,bpy.data.actions,bpy.data.particles,bpy.data.images,bpy.data.armatures,bpy.data.worlds):
    for d in list(blk): blk.remove(d)
for s_ in list(bpy.data.scenes)[1:]: bpy.data.scenes.remove(s_)
sc=bpy.data.scenes[0]; sc.name="Dirty"
def _obj(name, bmfill, col):
    me=bpy.data.meshes.new(name); bm=bmesh.new(); bmfill(bm); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(name, me); col.objects.link(o); return o
def coll(name, parent=None):
    c=bpy.data.collections.new(name); (parent or sc.collection).children.link(c); return c
C_BASE=coll("Base"); C_LIGHT=coll("Lighting"); C_CAM=coll("Camera"); C_DIRTY=coll("Dirty"); C_CLEAN=coll("Clean")
MAT={}
def mat(name, color, rough=0.85, metal=0.0, emit=None, estr=0.0, tex=None):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; b=n["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*color,1); b.inputs["Roughness"].default_value=rough; b.inputs["Metallic"].default_value=metal
    if emit: b.inputs["Emission Color"].default_value=(*emit,1); b.inputs["Emission Strength"].default_value=estr
    MAT[name]=m; return m
def box(name, loc, size, m, col=C_BASE, bevel=0.0):
    def f(bm):
        bmesh.ops.create_cube(bm,size=1.0)
        bmesh.ops.scale(bm,vec=size,verts=bm.verts)
    o=_obj(name,f,col); o.location=loc; o.data.materials.append(m)
    if bevel>0:
        bv=o.modifiers.new("bev",'BEVEL'); bv.width=bevel; bv.segments=2
    return o
def cyl(name, loc, r, h, m, col=C_BASE, verts=24, r2=None, rot=(0,0,0)):
    def f(bm):
        bmesh.ops.create_cone(bm,cap_ends=True,segments=verts,radius1=r,radius2=(r if r2 is None else r2),depth=h)
    o=_obj(name,f,col); o.location=loc; o.rotation_euler=rot; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth=True
    return o
def noise_mat(name, c1, c2, scale=8, rough=0.9, bump=0.15):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes["Principled BSDF"]
    nz=nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value=scale; nz.inputs["Detail"].default_value=8
    ramp=nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].color=(*c1,1); ramp.color_ramp.elements[1].color=(*c2,1)
    nt.links.new(nz.outputs["Fac"],ramp.inputs[0]); nt.links.new(ramp.outputs[0],b.inputs["Base Color"])
    bm=nt.nodes.new("ShaderNodeBump"); bm.inputs["Strength"].default_value=bump; nt.links.new(nz.outputs["Fac"],bm.inputs["Height"]); nt.links.new(bm.outputs[0],b.inputs["Normal"])
    b.inputs["Roughness"].default_value=rough; MAT[name]=m; return m
def tile_mat(name, mortar, tile, tile2, sx=0.11, sy=0.06):
    # 小口磚 small rectangular facade tiles
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes["Principled BSDF"]
    tc=nt.nodes.new("ShaderNodeTexCoord"); mp=nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["Object"],mp.inputs[0])
    br=nt.nodes.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value=1.0
    br.inputs["Brick Width"].default_value=sx; br.inputs["Row Height"].default_value=sy; br.inputs["Mortar Size"].default_value=0.006
    br.inputs["Color1"].default_value=(*tile,1); br.inputs["Color2"].default_value=(*tile2,1); br.inputs["Mortar"].default_value=(*mortar,1)
    br.offset=0.5
    # facade lies in XZ plane -> map (x,z) to (x,y)
    sep=nt.nodes.new("ShaderNodeSeparateXYZ"); com=nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(tc.outputs["Object"],sep.inputs[0]); nt.links.new(sep.outputs[0],com.inputs[0]); nt.links.new(sep.outputs[2],com.inputs[1])
    nt.links.new(com.outputs[0],br.inputs["Vector"])
    nt.links.new(br.outputs["Color"],b.inputs["Base Color"])
    bm=nt.nodes.new("ShaderNodeBump"); bm.inputs["Strength"].default_value=0.25; nt.links.new(br.outputs["Fac"],bm.inputs["Height"]); nt.links.new(bm.outputs[0],b.inputs["Normal"])
    b.inputs["Roughness"].default_value=0.6; MAT[name]=m; return m

# --- materials
asphalt=noise_mat("asphalt",(0.035,0.035,0.04),(0.07,0.07,0.075),scale=60,bump=0.3)
concrete=noise_mat("concrete",(0.30,0.30,0.29),(0.40,0.39,0.37),scale=12,bump=0.1)
tiles=tile_mat("facade_tiles",(0.55,0.53,0.50),(0.62,0.48,0.36),(0.58,0.44,0.33))   # warm brown 小口磚
tilesB=tile_mat("neighbor_tiles",(0.6,0.6,0.58),(0.78,0.76,0.70),(0.74,0.72,0.66))  # cream tiles
paint_gray=mat("paint_gray",(0.55,0.55,0.53),0.9)
shutter_m=mat("shutter",(0.42,0.44,0.45),0.55,0.6)
dark=mat("dark_glass",(0.02,0.025,0.03),0.2)
iron_white=mat("iron_white",(0.80,0.80,0.78),0.5)
frame_alu=mat("alu",(0.65,0.66,0.66),0.35,0.8)
pole_m=noise_mat("pole_concrete",(0.45,0.45,0.43),(0.55,0.55,0.53),scale=20,bump=0.1)
wire_m=mat("wire",(0.01,0.01,0.01),0.6)
grate_m=mat("grate",(0.12,0.12,0.12),0.5,0.7)
gutter_m=mat("gutter",(0.03,0.03,0.03),0.9)
pot_red=mat("pot_terracotta",(0.45,0.16,0.08),0.8)
pot_green=mat("pot_green_plastic",(0.08,0.25,0.12),0.6)
pot_foam=mat("foam_box",(0.85,0.85,0.82),0.9)
leaf=mat("leaf",(0.04,0.18,0.05),0.7)
leaf2=mat("leaf2",(0.08,0.26,0.07),0.7)
curtain=mat("curtain",(0.85,0.62,0.40),0.9)
room=mat("room_light",(1.0,0.85,0.6),0.9,emit=(1.0,0.78,0.5),estr=3.0)
ac_m=mat("ac_unit",(0.78,0.78,0.75),0.6)
red_paper=mat("chunlian",(0.55,0.03,0.03),0.8)

# --- ground
box("road",(0,-8,-0.015),(40,16,0.1),asphalt)          # asphalt top at z=0.035
# continuous concrete frontage, almost flush with the asphalt (5 mm lip), following the building line
def frontage(name, pts, z0, z1, m):
    me=bpy.data.meshes.new(name); bm=bmesh.new()
    top=[bm.verts.new((x,y,z1)) for x,y in pts]; f=bm.faces.new(top)
    ext=bmesh.ops.extrude_face_region(bm,geom=[f]); 
    for v in [e for e in ext["geom"] if isinstance(e,bmesh.types.BMVert)]: v.co.z=z0
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(me); bm.free(); o=bpy.data.objects.new(name,me); C_BASE.objects.link(o); me.materials.append(m); return o
frontage("frontage",[(-11,0.0),(2.5,0.0),(2.5,-0.6),(2.8,-0.9),(12,-0.9),(12,-1.71),(-11,-1.71)],-0.02,0.04,concrete)
# straight drain gutter + grates along the whole lane edge
box("gutter",(0.5,-1.86,0.0),(23,0.3,0.08),gutter_m)
for i in range(46):
    x=-11+0.25+i*0.5
    box(f"grate_{i}",(x,-1.86,0.04),(0.48,0.30,0.012),grate_m)
    for k in range(7):
        box(f"slot_{i}_{k}",(x-0.18+k*0.06,-1.86,0.047),(0.018,0.24,0.004),gutter_m)
# --- House A (feeding spot house): x -4.5..2.5, facade plane y=0
W0,W1=-4.5,2.5
box("A_wall_gf_right",(1.0,0.15,1.6),(3.0,0.3,3.2),tiles)           # ground floor wall x -0.5..2.5
box("A_wall_gf_left",(-4.35,0.15,1.6),(0.3,0.3,3.2),tiles)
box("A_shutter_box",(-2.4,0.05,3.0),(4.0,0.25,0.4),paint_gray,bevel=0.02)
# rolling shutter x -4.2..-0.6, ribbed
sh=box("A_shutter",(-2.4,0.12,1.4),(3.6,0.06,2.8),shutter_m)
for k in range(28):
    box(f"A_shutter_rib_{k}",(-2.4,0.085,0.05+k*0.1),(3.6,0.02,0.025),shutter_m)
box("A_shutter_col_L",(-4.25,0.08,1.4),(0.1,0.16,2.8),paint_gray)
box("A_shutter_col_R",(-0.55,0.08,1.4),(0.1,0.16,2.8),paint_gray)
box("A_band1",(-1.0,-0.05,3.3),(7.2,0.4,0.2),paint_gray,bevel=0.02)   # floor band / small eave
box("A_wall_f2",(-1.0,0.15,4.8),(7.0,0.3,3.0),tiles)
box("A_band2",(-1.0,-0.05,6.35),(7.2,0.4,0.18),paint_gray,bevel=0.02)
box("A_wall_f3",(-1.0,0.15,7.9),(7.0,0.3,3.0),tiles)
box("A_parapet",(-1.0,0.0,9.55),(7.2,0.5,0.3),paint_gray)
# --- neighbor window on 2F above feeding spot (lit), x 0.2..2.2, z 3.9..5.5
WX,WZ,WW,WH=1.2,4.7,2.0,1.5
box("win_room",(WX,0.45,WZ),(WW,0.05,WH),room)           # glowing room backdrop
# interior depth walls
box("win_room_side_L",(WX-WW/2+0.02,0.3,WZ),(0.04,0.4,WH),mat("room_wall",(0.9,0.8,0.65),0.9,emit=(0.9,0.7,0.45),estr=1.5))
box("win_room_side_R",(WX+WW/2-0.02,0.3,WZ),(0.04,0.4,WH),MAT["room_wall"])
box("win_room_ceiling",(WX,0.3,WZ+WH/2-0.02),(WW,0.4,0.04),MAT["room_wall"])
# hollow out wall where window is: rebuild f2 wall as 4 pieces instead
bpy.data.objects.remove(bpy.data.objects["A_wall_f2"])
z0,z1=3.4,6.26
box("A_wall_f2_bot",(-1.0,0.15,(z0+WZ-WH/2)/2),(7.0,0.3,(WZ-WH/2)-z0),tiles)
box("A_wall_f2_top",(-1.0,0.15,(WZ+WH/2+z1)/2),(7.0,0.3,z1-(WZ+WH/2)),tiles)
box("A_wall_f2_L",((W0+(WX-WW/2))/2,0.15,WZ),((WX-WW/2)-W0,0.3,WH),tiles)
box("A_wall_f2_R",(((WX+WW/2)+W1)/2,0.15,WZ),(W1-(WX+WW/2),0.3,WH),tiles)
# window frame + open sliding panes (pushed to sides)
for nm,(x,z,sx,sz) in {"top":(WX,WZ+WH/2,WW,0.05),"bot":(WX,WZ-WH/2,WW,0.05),"l":(WX-WW/2,WZ,0.05,WH),"r":(WX+WW/2,WZ,0.05,WH)}.items():
    box(f"win_frame_{nm}",(x,0.02,z),(sx,0.08,sz),frame_alu)
box("win_pane_L",(WX-WW/2+0.3,0.05,WZ),(0.55,0.02,WH-0.06),mat("glass_tint",(0.5,0.55,0.55),0.1,emit=(1.0,0.8,0.55),estr=0.6))
# curtains pulled open to both sides (folds)
for side,x0 in (("L",WX-WW/2+0.12),("R",WX+WW/2-0.12)):
    for k in range(5):
        cyl(f"curtain_{side}_{k}",(x0+(k*0.045 if side=="L" else -k*0.045),0.2,WZ-0.02),0.035,WH-0.08,curtain,verts=10)
# iron window grille (鐵窗) protruding box
gx0,gx1=WX-WW/2-0.1,WX+WW/2+0.1; gz0,gz1=WZ-WH/2-0.1,WZ+WH/2+0.15; gy=-0.35
for k in range(13):
    x=gx0+k*(gx1-gx0)/12
    box(f"grille_v_{k}",(x,gy,(gz0+gz1)/2),(0.02,0.02,gz1-gz0),iron_white)
for z in (gz0,gz0+0.5,(gz0+gz1)/2+0.25,gz1):
    box(f"grille_h_{z:.2f}",((gx0+gx1)/2,gy,z),(gx1-gx0,0.025,0.025),iron_white)
for x in (gx0,gx1):
    box(f"grille_side_{x:.2f}_b",(x,gy/2,gz0),(0.025,abs(gy),0.025),iron_white)
    box(f"grille_side_{x:.2f}_t",(x,gy/2,gz1),(0.025,abs(gy),0.025),iron_white)
box("grille_roof",((gx0+gx1)/2,gy/2,gz1+0.03),(gx1-gx0+0.1,abs(gy)+0.1,0.02),mat("roof_sheet",(0.25,0.32,0.38),0.5,0.4))
# other windows (dark) 2F left, 3F
def dark_window(name,x,z,w,h):
    box(name,(x,0.0,z),(w,0.04,h),dark)
    box(name+"_fr",(x,-0.01,z),(w+0.08,0.03,h+0.08),frame_alu)
    box(name,(x,-0.03,z),(w,0.04,h),dark)
dark_window("win_2F_left",-2.6,4.7,1.8,1.4)
dark_window("win_3F_left",-2.6,7.8,1.8,1.4)
dark_window("win_3F_right",1.2,7.8,1.8,1.4)
# AC outdoor unit 3F
box("ac_unit",(-0.6,-0.25,7.3),(0.8,0.3,0.55),ac_m,bevel=0.01)
# Spring couplets on shutter columns (春聯) - small red strips
box("chunlian_L",(-4.25,-0.005,1.6),(0.12,0.01,1.0),red_paper)
box("chunlian_R",(-0.55,-0.005,1.6),(0.12,0.01,1.0),red_paper)
# --- House B (protruding neighbor) x 2.5..9, facade y=-1.6, side wall at x=2.5 forming the corner
box("B_side_wall",(2.65,-0.3,4.8),(0.3,0.6,9.6),tilesB)
ch_=box("B_chamfer",(2.75,-0.65,4.8),(0.45,0.3,9.6),tilesB); ch_.rotation_euler=(0,0,math.radians(-45))
box("B_facade",(6.45,-0.75,4.8),(7.3,0.3,9.6),tilesB)
box("B_door",(4.4,-0.92,1.2),(1.6,0.05,2.4),mat("B_door",(0.25,0.18,0.12),0.6))
box("B_win2",(5.6,-0.92,4.7),(1.6,0.05,1.3),dark)
# --- House C (left) x -11..-4.5, facade y=-0.4
box("C_facade",(-7.75,0.15,4.8),(6.5,0.3,9.6),mat("C_paint",(0.62,0.58,0.50),0.9))
box("C_shutter",(-7.5,-0.02,1.4),(3.6,0.05,2.8),shutter_m)
# --- utility pole + street lamp (left, out of the feeding spot)
PX,PY=-3.7,-2.2
cyl("pole",(PX,PY,5.5),0.16,11.0,pole_m,r2=0.11)
arm=cyl("lamp_arm",(PX+0.0,PY-0.9,6.2),0.03,1.9,iron_white,rot=(math.radians(80),0,0))
lamp_head=box("lamp_head",(PX,PY-1.75,6.35),(0.22,0.45,0.08),mat("lamp_head",(0.7,0.7,0.7),0.4,0.5),bevel=0.02)
box("lamp_lens",(PX,PY-1.75,6.3),(0.18,0.38,0.01),mat("lamp_lens",(1,0.9,0.7),0.2,emit=(1.0,0.82,0.55),estr=25))
for z in (9.6,9.0,8.4):
    box(f"pole_crossarm_{z}",(PX,PY,z),(1.4,0.08,0.08),pole_m)
# wires: curves sagging across frame
def wire(name,p0,p1,sag=0.6,thick=0.012):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=thick
    sp=cu.splines.new('POLY'); n=16; sp.points.add(n-1)
    for i in range(n):
        t=i/(n-1); p=Vector(p0).lerp(Vector(p1),t); p.z-=sag*4*t*(1-t); sp.points[i].co=(*p,1)
    o=bpy.data.objects.new(name,cu); C_BASE.objects.link(o); cu.materials.append(wire_m); return o
for k,z in enumerate((9.6,9.0,8.4)):
    wire(f"wire_a{k}",(PX-0.6,PY,z),(9,-2.5,z+0.4),sag=0.9)
    wire(f"wire_b{k}",(PX+0.6,PY,z),(-14,-3.0,z+0.2),sag=0.7)
wire("wire_drop",(PX+0.5,PY,8.4),(-1.8,0.0,6.0),sag=0.25,thick=0.008)
# --- potted plants along the wall (between shutter and feeding spot, and left)
exec(open("/home/user/ccp-demo/scripts/props_hi.py").read())
def plant(name,x,y,kind):
    snake_plant(name,C_BASE,(x,y,0.04),scale={"pot":1.0,"green":0.85,"foam":1.1}[kind],pot=("terracotta" if kind=="pot" else "black"),seed=abs(hash(name))%97)
    return
def _old_plant(name,x,y,kind):
    if kind=="pot":
        cyl(name+"_pot",(x,y,0.17),0.17,0.3,pot_red,r2=0.21)
        top=0.32
    elif kind=="green":
        cyl(name+"_pot",(x,y,0.14),0.14,0.24,pot_green,r2=0.17); top=0.26
    else:
        box(name+"_pot",(x,y,0.15),(0.55,0.32,0.26),pot_foam,bevel=0.01); top=0.28
    for k in range(9):
        rr=random.uniform(0.09,0.15)
        l=_obj(f"{name}_leaf{k}",lambda bm: bmesh.ops.create_icosphere(bm,subdivisions=2,radius=rr),C_BASE)
        l.location=(x+random.uniform(-0.15,0.15),y+random.uniform(-0.1,0.1),top+random.uniform(0.05,0.35)); l.scale=(1,0.8,1.3)
        l.data.materials.append(leaf if k%2 else leaf2)
        for p in l.data.polygons: p.use_smooth=True
plant("plant1",-0.5,-0.22,"pot")
plant("plant2",-5.6,-0.3,"green")
plant("plant3",-5.35,-0.85,"foam")
# --- lights
w=bpy.data.worlds.new("Night"); w.use_nodes=True; bg=w.node_tree.nodes["Background"]
bg.inputs[0].default_value=(0.018,0.03,0.07,1); bg.inputs[1].default_value=1.0; sc.world=w
def light(name,typ,loc,rot,energy,color,size=0.5,spot=None,blend=0.4):
    ld=bpy.data.lights.new(name,typ); ld.energy=energy; ld.color=color
    if typ=='AREA': ld.size=size
    if typ=='SPOT': ld.spot_size=spot; ld.spot_blend=blend; ld.shadow_soft_size=size
    o=bpy.data.objects.new(name,ld); o.location=loc; o.rotation_euler=rot; C_LIGHT.objects.link(o); return o
def aim(o,target):
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
L1=light("streetlamp_key",'SPOT',(PX,PY-1.75,6.25),(0,0,0),600,(1.0,0.78,0.52),size=0.25,spot=math.radians(55),blend=0.8); aim(L1,(1.2,-0.8,0))
L2=light("window_spill",'AREA',(WX,-0.2,WZ),(0,0,0),30,(1.0,0.76,0.50),size=1.8); aim(L2,(WX,-3.0,0.5))
L3=light("moon_fill",'SUN',(0,0,10),(math.radians(55),0,math.radians(-30)),0.04,(0.55,0.65,1.0))
L4=light("feeding_bounce",'AREA',(0.9,-2.6,2.2),(0,0,0),6,(0.7,0.8,1.0),size=2.0); aim(L4,(1.2,-0.6,0.2))
# --- camera
cam=bpy.data.objects.new("Camera",bpy.data.cameras.new("Camera")); C_CAM.objects.link(cam); sc.camera=cam
cam.data.lens=22; cam.location=(-0.1,-8.0,2.5); aim(cam,(0.55,0.0,2.4))
camc=bpy.data.objects.new("Camera_Close",bpy.data.cameras.new("Camera_Close")); C_CAM.objects.link(camc)
camc.data.lens=30; camc.location=(0.9,-3.9,1.25); aim(camc,(1.2,-0.75,0.28))
cam.data.dof.use_dof=False
# render settings
sc.render.resolution_x=1920; sc.render.resolution_y=1080; sc.render.fps=24
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Base Contrast'
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=64; sc.cycles.use_denoising=True
sc.cycles.max_bounces=6
print("base built", len(bpy.data.objects))
