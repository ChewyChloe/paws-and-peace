# Taiwan alley details observed from reference photos: weathering, iron window cages,
# corrugated awning, AC units + drain pipes, meter box, red curb line, 慢 marking,
# blue house-number plate, sagging cables, clutter. Runs after build_base.py.
import bpy, bmesh, math, random
from mathutils import Vector
rs=random.Random(5)
FONT=bpy.data.fonts.load("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")

# --- weathering: vertical rain streaks + grime on facade tiles
def weather(m, strength=0.45):
    nt=m.node_tree; b=nt.nodes["Principled BSDF"]
    if b.inputs["Base Color"].is_linked: src=b.inputs["Base Color"].links[0].from_socket
    else:
        rgb=nt.nodes.new("ShaderNodeRGB"); rgb.outputs[0].default_value=b.inputs["Base Color"].default_value; src=rgb.outputs[0]
    tc=nt.nodes.new("ShaderNodeTexCoord"); mp=nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value=(2.2,2.2,0.6)   # stretched vertically -> streaks
    nt.links.new(tc.outputs["Object"],mp.inputs[0])
    nz=nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value=2.5; nz.inputs["Detail"].default_value=12; nz.inputs["Roughness"].default_value=0.65
    nt.links.new(mp.outputs[0],nz.inputs[0])
    ramp=nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].position=0.35; ramp.color_ramp.elements[1].position=0.62
    ramp.color_ramp.elements[0].color=(0.55,0.52,0.48,1); ramp.color_ramp.elements[1].color=(1,1,1,1)
    nt.links.new(nz.outputs["Fac"],ramp.inputs[0])
    mix=nt.nodes.new("ShaderNodeMix"); mix.data_type='RGBA'; mix.blend_type='MULTIPLY'; mix.inputs['Factor'].default_value=strength
    nt.links.new(src,mix.inputs['A']); nt.links.new(ramp.outputs[0],mix.inputs['B'])
    nt.links.new(mix.outputs['Result'],b.inputs["Base Color"])
for nm in ("facade_tiles","neighbor_tiles","C_paint","paint_gray"):
    if nm in bpy.data.materials: weather(bpy.data.materials[nm], 0.6 if nm!="paint_gray" else 0.4)

rust=mat("rust_iron",(0.22,0.10,0.05),0.8,0.3)
green_iron=mat("green_iron",(0.10,0.24,0.18),0.6,0.3)
pvc=mat("pvc_gray",(0.55,0.56,0.55),0.6)
cable_m=mat("cable",(0.015,0.015,0.015),0.5)
corr_green=mat("corrugated_green",(0.13,0.30,0.20),0.55,0.5)

def cage(name,x,z,w,h,m,depth=0.35,y0=0.0,sgn=-1):
    gx0,gx1=x-w/2-0.08,x+w/2+0.08; gz0,gz1=z-h/2-0.08,z+h/2+0.1; gy=y0+sgn*depth
    n=int(w/0.13)
    for k in range(n+1): box(f"{name}_v{k}",(gx0+k*(gx1-gx0)/n,gy,(gz0+gz1)/2),(0.018,0.018,gz1-gz0),m)
    for zz in (gz0,(gz0+gz1)/2,gz1): box(f"{name}_h{zz:.2f}",((gx0+gx1)/2,gy,zz),(gx1-gx0,0.022,0.022),m)
    for xx in (gx0,gx1):
        for zz in (gz0,gz1): box(f"{name}_s{xx:.2f}{zz:.2f}",(xx,(gy+y0)/2,zz),(0.022,depth,0.022),m)
    box(f"{name}_floor",((gx0+gx1)/2,(gy+y0)/2,gz0-0.01),(gx1-gx0,depth,0.015),m)
cage("cage_2F_left",-2.6,4.7,1.8,1.4,green_iron)
cage("cage_3F_left",-2.6,7.8,1.8,1.4,rust)
cage("cage_3F_right",1.2,7.8,1.8,1.4,MAT["iron_white"])
# potted snake plants inside the 2F-left cage
for k in range(3):
    snake_plant(f"cage_plant{k}",C_BASE,(-3.2+k*0.6,-0.2,3.93),scale=0.5,pot=("terracotta" if k%2 else "black"),seed=20+k)
# --- corrugated awning (雨遮) over the shutter only, keeps feeding spot unobstructed
aw=box("awning",(-2.4,-0.55,3.12),(3.9,1.1,0.02),corr_green)
aw.rotation_euler=(math.radians(-9),0,0)
for k in range(26):
    r=box(f"awning_rib{k}",(-4.3+k*0.152,-0.55,3.14),(0.03,1.1,0.025),corr_green); r.rotation_euler=(math.radians(-9),0,0)
for xx in (-4.3,-0.5):
    box(f"awning_bracket{xx}",(xx,-0.5,3.0),(0.03,1.0,0.03),rust).rotation_euler=(math.radians(-25),0,0)
# fluorescent tube under awning (practical light)
box("tube_lamp",(-2.4,-0.12,2.92),(0.9,0.04,0.04),mat("tube",(1,1,1),0.3,emit=(0.85,0.95,1.0),estr=12))
tl=light("tube_fill",'AREA',(-2.4,-0.3,2.85),(0,0,0),25,(0.85,0.95,1.0),size=0.9); aim(tl,(-2.4,-1.5,0))

# --- AC outdoor units with brackets & drain pipes
def ac(name,x,y,z,w=0.8,h=0.55,d=0.3):
    box(name,(x,y-d/2,z),(w,d,h),MAT["ac_unit"],bevel=0.01)
    cyl(name+"_fan",(x-0.1,y-d-0.005,z),0.19,0.01,mat("ac_grill",(0.25,0.25,0.25),0.6),rot=(math.radians(90),0,0))
    for xx in (x-w/2+0.08,x+w/2-0.08): box(name+f"_br{xx:.2f}",(xx,y-d/2,z-h/2-0.03),(0.03,d+0.05,0.03),rust)
    # drain pipe down + stains
    cyl(name+"_drain",(x+w/2-0.05,y-0.05,(z-h/2)/2),0.012,z-h/2,pvc)
ac("ac_A2",-0.6,0.0,5.6)
ac("ac_A3b",-3.6,0.0,6.9)
ac("ac_B1",3.6,-0.9,3.6)
box("window_ac_B",(2.44,-0.3,2.6),(0.12,0.4,0.4),MAT["ac_unit"],bevel=0.01)

# --- vertical drain pipe, meter box, cables on house A
cyl("pipe_A",(-0.45,-0.08,4.8),0.05,9.6,pvc)
box("meter_box",(-0.15,-0.06,1.85),(0.35,0.12,0.45),mat("meter",(0.62,0.63,0.60),0.5),bevel=0.01)
box("meter_glass",(-0.15,-0.125,1.9),(0.18,0.005,0.12),MAT["dark_glass"])
cyl("meter_conduit",(-0.15,-0.06,2.75),0.02,1.3,cable_m)
# sagging cables from pole to building (visible at 2F height)
wire("cable_low1",(PX+0.15,PY,4.6),(2.4,-0.05,3.28),sag=0.2,thick=0.012)
wire("cable_low2",(PX+0.15,PY,5.3),(-0.15,-0.08,3.4),sag=0.30,thick=0.01)
wire("cable_low3",(PX+0.15,PY,6.3),(4.0,-0.9,6.0),sag=0.35,thick=0.012)
# pole details: number plate + transformer-ish box
box("pole_plate",(PX,PY-0.16,2.2),(0.12,0.01,0.35),mat("pole_plate",(0.9,0.88,0.82),0.6))
box("pole_box",(PX+0.22,PY,7.2),(0.3,0.3,0.6),mat("transformer",(0.45,0.47,0.45),0.5,0.4))

# --- road markings: red no-parking line along the edge, 慢 painted on lane
red_line=mat("road_red",(0.42,0.04,0.03),0.7)
box("red_line",(0.5,-2.08,0.038),(23,0.1,0.006),red_line)
box("lane_edge",(0,-7.6,0.038),(40,0.1,0.006),mat("road_white",(0.75,0.75,0.72),0.7))
def text(name,body,loc,size,m,rot=(0,0,0),extrude=0.0):
    cu=bpy.data.curves.new(name,'FONT'); cu.body=body; cu.font=FONT; cu.size=size; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.extrude=extrude
    o=bpy.data.objects.new(name,cu); C_BASE.objects.link(o); o.location=loc; o.rotation_euler=rot; cu.materials.append(m); return o
text("road_slow","慢",(-0.6,-4.6,0.039),1.6,MAT["road_white"],rot=(0,0,math.radians(-8)))
# blue house-number plate 門牌 + small sign
box("door_plate",(-0.15,-0.012,2.55),(0.42,0.01,0.16),mat("plate_blue",(0.02,0.12,0.38),0.5))
text("door_plate_txt","和平街 12 巷 6 號",(-0.15,-0.02,2.55),0.055,mat("plate_txt",(0.95,0.95,0.95),0.5),rot=(math.radians(90),0,0))
text("shutter_paint","車庫前請勿停車",(-2.4,0.04,1.6),0.32,mat("paint_white",(0.85,0.85,0.82),0.8),rot=(math.radians(90),0,0))

# --- clutter near the shutter (kept away from the feeding spot)
bucket("bucket_blue",C_BASE,(-5.05,-0.35,0.04))
stool("stool_red",C_BASE,(-1.05,-0.5,0.04),math.radians(12))
# street lamp: modern white LED tone
bpy.data.objects["streetlamp_key"].data.color=(1.0,0.90,0.78)
print("street details added")

# --- the other side of the lane (seen in reverse angles): a row of old townhouses behind the main camera
far_y=-11.4
lit_win=mat("far_lit_window",(1.0,0.82,0.55),0.9,emit=(1.0,0.78,0.5),estr=2.2)
for i,(x0,x1,h,tm) in enumerate(((-12,-6.5,9.6,"facade_tiles"),(-6.5,-1.2,10.4,"neighbor_tiles"),(-1.2,4.6,9.0,"C_paint"),(4.6,11,10.0,"facade_tiles"))):
    w=x1-x0; cx=(x0+x1)/2
    box(f"far_facade_{i}",(cx,far_y-0.15,h/2),(w,0.3,h),MAT.get(tm) or bpy.data.materials[tm])
    box(f"far_shutter_{i}",(cx,far_y+0.02,1.4),(w-1.2,0.05,2.8),MAT["shutter"])
    box(f"far_band_{i}",(cx,far_y+0.15,3.3),(w,0.4,0.18),MAT["paint_gray"])
    for k in range(2):
        wx=x0+w*(0.28+0.44*k); lit=((i+k)%3==0)
        box(f"far_win_{i}_{k}",(wx,far_y+0.02,4.8),(1.5,0.04,1.2),lit_win if lit else MAT["dark_glass"])
        cage(f"far_cage_{i}_{k}",wx,4.8,1.5,1.2,MAT["iron_white"] if k else green_iron,y0=far_y,sgn=1)
    box(f"far_ac_{i}",(x0+0.8,far_y+0.2,6.2),(0.8,0.3,0.55),MAT["ac_unit"],bevel=0.01)
print("far side added")

# --- the lane continues past house B: two more townhouses so wide shots never end in open sky
for i,(x0,x1,h,tm,yf) in enumerate(((10.1,15.6,10.4,"facade_tiles",-0.85),(15.6,22.0,9.2,"C_paint",-0.7))):
    w=x1-x0; cx=(x0+x1)/2
    box(f"lane_facade_{i}",(cx,yf+0.15,h/2),(w,0.3,h),MAT.get(tm) or bpy.data.materials[tm])
    box(f"lane_shutter_{i}",(cx,yf-0.02,1.4),(w-1.2,0.05,2.8),MAT["shutter"])
    box(f"lane_band_{i}",(cx,yf-0.15,3.3),(w,0.4,0.18),MAT["paint_gray"])
    for k in range(2):
        wx=x0+w*(0.28+0.44*k); lit=((i+k)%2==1)
        box(f"lane_win_{i}_{k}",(wx,yf-0.02,4.8),(1.5,0.04,1.2),lit_win if lit else MAT["dark_glass"])
        cage(f"lane_cage_{i}_{k}",wx,4.8,1.5,1.2,MAT["iron_white"] if (i+k)%2 else green_iron,y0=yf,sgn=-1)
    box(f"lane_ac_{i}",(x1-1.0,yf-0.2,6.2),(0.8,0.3,0.55),MAT["ac_unit"],bevel=0.01)
print("lane continuation added")
