# Full scene: base + props + dirty/clean sets + animated furry cats.
import bpy, bmesh, math, random, mathutils
from mathutils import Vector, Matrix
exec(open('/home/user/ccp-demo/scripts/build_base.py').read())
exec(open('/home/user/ccp-demo/scripts/build_street.py').read())
A="/home/user/ccp-demo/assets/"
FR0,FR1=1,144          # 6 s seamless loop @24fps
sc.frame_start=FR0; sc.frame_end=FR1
rng=random.Random(11)

def import_glb(fname, name, col, scale, loc, rot_z_deg=0.0):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=A+fname+".glb")
    new=[o for o in bpy.data.objects if o not in before]
    mesh=[o for o in new if o.type=='MESH'][0]
    for o in new:
        if o is not mesh: bpy.data.objects.remove(o)
    mesh.parent=None
    me=mesh.data
    me.transform(Matrix.Scale(scale,4))
    mesh.matrix_world=Matrix.Identity(4)
    mesh.name=name; me.name=name
    for c in list(mesh.users_collection): c.objects.unlink(mesh)
    col.objects.link(mesh)
    mesh.rotation_mode='XYZ'; mesh.location=loc; mesh.rotation_euler=(0,0,math.radians(rot_z_deg))
    for p in me.polygons: p.use_smooth=True
    for m in me.materials:
        if m and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type=='BSDF_PRINCIPLED':
                    n.inputs['Roughness'].default_value=max(0.65, n.inputs['Roughness'].default_value)
    return mesh

def grime(obj, amount=0.55, color=(0.12,0.08,0.04)):
    """Make a dirty copy of the object's material: brown noise multiplied in + rougher."""
    for i,m in enumerate(obj.data.materials):
        m2=m.copy(); m2.name=m.name+"_dirty"; nt=m2.node_tree
        b=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]
        src=b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].is_linked else None
        nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=18; nz.inputs['Detail'].default_value=6
        ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position=0.45; ramp.color_ramp.elements[1].position=0.62
        nt.links.new(nz.outputs['Fac'],ramp.inputs[0])
        mix=nt.nodes.new('ShaderNodeMix'); mix.data_type='RGBA'; mix.blend_type='MULTIPLY'
        mix.inputs['B'].default_value=(*color,1)
        mul=nt.nodes.new('ShaderNodeMath'); mul.operation='MULTIPLY'; mul.inputs[1].default_value=amount
        nt.links.new(ramp.outputs['Color'],mul.inputs[0]); nt.links.new(mul.outputs[0],mix.inputs['Factor'])
        if src: nt.links.new(src,mix.inputs['A'])
        else: mix.inputs['A'].default_value=b.inputs['Base Color'].default_value
        nt.links.new(mix.outputs['Result'],b.inputs['Base Color'])
        b.inputs['Roughness'].default_value=0.9
        obj.data.materials[i]=m2

def blob_mesh(name, col, pieces, mat_):
    """pieces: list of (center, radius, squash) -> one mesh of icospheres"""
    me=bpy.data.meshes.new(name); bm=bmesh.new()
    for c,r,sq in pieces:
        mtx=Matrix.Translation(c)@Matrix.Diagonal((r,r,r*sq,1))
        bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1.0,matrix=mtx)
    bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(name,me); col.objects.link(o); me.materials.append(mat_)
    for p in me.polygons: p.use_smooth=True
    return o

def stain(name, col, center, radius, color, rough=0.35, z=0.041):
    me=bpy.data.meshes.new(name); bm=bmesh.new(); n=28
    vs=[]
    for i in range(n):
        a=2*math.pi*i/n; rr=radius*(0.7+0.5*rng.random())
        vs.append(bm.verts.new((center[0]+rr*math.cos(a),center[1]+rr*math.sin(a)*0.8,z)))
    bm.faces.new(vs); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(name,me); col.objects.link(o)
    o.data.materials.append(mat(name+"_m",color,rough)); return o

# ---------------- shared props (both versions): scooters
def recolor(obj,hue=0.5,sat=1.0,val=1.0,dirt=0.5):
    for i,m in enumerate(obj.data.materials):
        m2=m.copy(); m2.name=m.name+"_"+obj.name; nt=m2.node_tree
        b=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]
        if b.inputs['Base Color'].is_linked:
            src=b.inputs['Base Color'].links[0].from_socket
            hs=nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Hue'].default_value=hue; hs.inputs['Saturation'].default_value=sat; hs.inputs['Value'].default_value=val
            nt.links.new(src,hs.inputs['Color']); nt.links.new(hs.outputs[0],b.inputs['Base Color'])
        b.inputs['Roughness'].default_value=0.75
        obj.data.materials[i]=m2
    grime(obj,dirt,(0.25,0.22,0.18))
def repaint_body(obj, color, dirt=0.5):
    """Repaint the scooter's light body panels (bright, low-saturation pixels) with a new paint colour."""
    for i,m in enumerate(obj.data.materials):
        m2=m.copy(); m2.name=m.name+"_"+obj.name; nt=m2.node_tree
        b=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]
        if not b.inputs['Base Color'].is_linked: continue
        src=b.inputs['Base Color'].links[0].from_socket
        hsv=nt.nodes.new('ShaderNodeSeparateColor'); hsv.mode='HSV'; nt.links.new(src,hsv.inputs[0])
        vm=nt.nodes.new('ShaderNodeMapRange'); vm.inputs[1].default_value=0.45; vm.inputs[2].default_value=0.65; nt.links.new(hsv.outputs[2],vm.inputs[0])
        sm=nt.nodes.new('ShaderNodeMapRange'); sm.inputs[1].default_value=0.30; sm.inputs[2].default_value=0.12; nt.links.new(hsv.outputs[1],sm.inputs[0])
        mk=nt.nodes.new('ShaderNodeMath'); mk.operation='MULTIPLY'; nt.links.new(vm.outputs[0],mk.inputs[0]); nt.links.new(sm.outputs[0],mk.inputs[1])
        paint=nt.nodes.new('ShaderNodeMix'); paint.data_type='RGBA'; paint.blend_type='MULTIPLY'; paint.inputs['Factor'].default_value=1.0
        nt.links.new(src,paint.inputs['A']); paint.inputs['B'].default_value=(*color,1)
        mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'
        nt.links.new(src,mx.inputs['A']); nt.links.new(paint.outputs['Result'],mx.inputs['B']); nt.links.new(mk.outputs[0],mx.inputs['Factor'])
        nt.links.new(mx.outputs['Result'],b.inputs['Base Color'])
        b.inputs['Roughness'].default_value=0.55
        obj.data.materials[i]=m2
    grime(obj,dirt,(0.30,0.27,0.22))
SCOOTERS=[(-4.35,-1.06,91,(0.38,0.04,0.04),0.55),   # dark wine red
          (-3.50,-0.86,88,(0.06,0.10,0.24),0.5),    # matte navy (staggered so handlebars clear)
          (-2.65,-1.06,93,(0.82,0.80,0.74),0.7),    # old off-white, dirtiest
          (-1.80,-0.86,87,(0.22,0.27,0.22),0.45)]   # matte gray-green
for i,(x,y,rz,colr,dirt) in enumerate(SCOOTERS):
    o=import_glb("scooter_hd",f"scooter_{i}",C_BASE,1.75,(x,y,0.04),rz); repaint_body(o,colr,dirt)

# ---------------- materials for dirt
kib=mat("kibble",(0.30,0.15,0.06),0.75)
poop=mat("poop",(0.16,0.09,0.04),0.55)
grease=(0.06,0.045,0.03)

# ---------------- DIRTY set
def plastic_bowls(obj, tint):
    """Steel bowls -> old faded plastic: tint only low-saturation (metal) pixels so kibble/water keep their colour."""
    for i,m in enumerate(obj.data.materials):
        m2=m.copy(); m2.name=m.name+"_plastic_"+obj.name; nt=m2.node_tree
        b=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]
        src=b.inputs['Base Color'].links[0].from_socket
        sh=nt.nodes.new('ShaderNodeSeparateColor'); sh.mode='HSV'; nt.links.new(src,sh.inputs[0])
        mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value=0.12; mr.inputs[2].default_value=0.30; mr.inputs[3].default_value=1; mr.inputs[4].default_value=0
        nt.links.new(sh.outputs[1],mr.inputs[0])
        mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs['B'].default_value=(*tint,1)
        nt.links.new(src,mx.inputs['A']); nt.links.new(mr.outputs[0],mx.inputs['Factor'])
        nt.links.new(mx.outputs['Result'],b.inputs['Base Color'])
        b.inputs['Metallic'].default_value=0.0; b.inputs['Roughness'].default_value=0.55
        if b.inputs['Metallic'].is_linked: nt.links.remove(b.inputs['Metallic'].links[0])
        obj.data.materials[i]=m2
bw=import_glb("bowls_hd","D_bowls",C_DIRTY,0.42,(1.05,-0.55,0.04),15); plastic_bowls(bw,(0.95,0.55,0.55)); grime(bw,0.8)
bw.rotation_euler=(math.radians(4),math.radians(-6),math.radians(15))
ch=import_glb("cat_house_hd","D_cat_house",C_DIRTY,0.55,(2.12,-0.38,0.04),-90)
# damp & deformed: sagging top, twisted, wobbly walls, dark water-soaked bottom
for m in ch.data.materials:
    nt=m.node_tree; b=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]; src=b.inputs['Base Color'].links[0].from_socket
    tc=nt.nodes.new('ShaderNodeTexCoord'); sx=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'],sx.inputs[0])
    mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value=0.0; mr.inputs[2].default_value=0.20; mr.inputs[3].default_value=0.75; mr.inputs[4].default_value=0.12
    nt.links.new(sx.outputs['Z'],mr.inputs[0])
    mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs['B'].default_value=(0.32,0.22,0.12,1)
    nt.links.new(src,mx.inputs['A']); nt.links.new(mr.outputs[0],mx.inputs['Factor']); nt.links.new(mx.outputs['Result'],b.inputs['Base Color'])
tx=bpy.data.textures.new("box_wobble",'CLOUDS'); tx.noise_scale=0.12
dm=ch.modifiers.new("wobble",'DISPLACE'); dm.texture=tx; dm.strength=0.025; dm.mid_level=0.5
sd=ch.modifiers.new("sag",'SIMPLE_DEFORM'); sd.deform_method='TAPER'; sd.factor=-0.12; sd.deform_axis='Z'
sd2=ch.modifiers.new("twist",'SIMPLE_DEFORM'); sd2.deform_method='TWIST'; sd2.angle=math.radians(7); sd2.deform_axis='Z'
ch.rotation_euler=(0,math.radians(-4),math.radians(-90))
fb=import_glb("feed_bag_hd","D_feed_bag",C_DIRTY,0.52,(-0.02,-0.62,0.04),-8)
pb=import_glb("plastic_bag_hd","D_plastic_bag",C_DIRTY,0.36,(-0.30,-1.15,0.04),35)
lb=import_glb("leftover_box_hd","D_leftover_box",C_DIRTY,0.26,(0.76,-1.42,0.04),-20)
# scattered kibble across the apron
pieces=[]
for k in range(260):
    if k<150: c=Vector((rng.gauss(1.05,0.32),rng.gauss(-0.85,0.25),0.047))
    else:     c=Vector((rng.gauss(0.2,0.3),rng.gauss(-0.95,0.22),0.047))
    if c.y>-0.08: continue
    pieces.append((c,rng.uniform(0.006,0.009),0.6))
blob_mesh("D_kibble_scatter",C_DIRTY,pieces,kib)
# feces piles near the corner/drain (clearly separate from bowls)
def pile(name,x,y,s=1.0):
    pcs=[(Vector((x,y,0.05+0.0)),0.03*s,0.55),(Vector((x+0.01*s,y,0.075*s+0.02)),0.022*s,0.6),(Vector((x+0.005*s,y-0.005,0.1*s+0.02)),0.013*s,0.8),
         (Vector((x+0.05*s,y+0.02,0.05)),0.022*s,0.5)]
    return blob_mesh(name,C_DIRTY,pcs,poop)
pile("D_feces_1",2.32,-1.32,1.2); pile("D_feces_2",2.05,-1.55,1.0)
stain("D_stain_bowls",C_DIRTY,(1.0,-0.62),0.38,grease)
stain("D_stain_leftover",C_DIRTY,(0.7,-1.25),0.22,(0.09,0.06,0.03))
stain("D_stain_urine",C_DIRTY,(2.25,-1.05),0.25,(0.16,0.13,0.06),z=0.0405)

# ---------------- CLEAN set
mat_mat=mat("feeding_mat",(0.10,0.22,0.17),0.8)
box("C_feeding_mat",(1.05,-0.42,0.047),(0.62,0.42,0.012),mat_mat,col=C_CLEAN,bevel=0.01)
cb=import_glb("bowls_hd","C_bowls",C_CLEAN,0.40,(1.05,-0.42,0.054),90); plastic_bowls(cb,(0.95,0.55,0.55))
import_glb("cat_house_hd","C_cat_house",C_CLEAN,0.55,(2.12,-0.38,0.04),-90)

# ======================= CATS (stray look) =======================
def smooth(e0,e1,x):
    t=max(0.0,min(1.0,(x-e0)/(e1-e0))); return t*t*(3-2*t)

def coat(obj, hue=0.5, sat=0.8, val=0.85, dirt=0.45):
    """Uneven, slightly dirty street-cat coat: desaturate/darken + blotchy dusty patches at two scales."""
    for i,m in enumerate(obj.data.materials):
        m2=m.copy(); m2.name=m.name+"_stray"; nt=m2.node_tree
        b=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]
        src=b.inputs['Base Color'].links[0].from_socket
        hs=nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Hue'].default_value=hue; hs.inputs['Saturation'].default_value=sat; hs.inputs['Value'].default_value=val
        nt.links.new(src,hs.inputs['Color']); last=hs.outputs[0]
        for sc_,amt,col in ((4.0,dirt,(0.42,0.36,0.30)),(22.0,dirt*0.6,(0.30,0.27,0.24))):
            tc=nt.nodes.new('ShaderNodeTexCoord'); nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=sc_; nz.inputs['Detail'].default_value=6
            nt.links.new(tc.outputs['Object'],nz.inputs[0])
            rp=nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position=0.48; rp.color_ramp.elements[1].position=0.66
            nt.links.new(nz.outputs['Fac'],rp.inputs[0])
            mul=nt.nodes.new('ShaderNodeMath'); mul.operation='MULTIPLY'; mul.inputs[1].default_value=amt; nt.links.new(rp.outputs['Color'],mul.inputs[0])
            mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs['B'].default_value=(*col,1)
            nt.links.new(last,mx.inputs['A']); nt.links.new(mul.outputs[0],mx.inputs['Factor']); last=mx.outputs['Result']
        nt.links.new(last,b.inputs['Base Color'])
        b.inputs['Roughness'].default_value=0.92
        if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value=0.25
        obj.data.materials[i]=m2

def bump(t,k=8):  # periodic short pulse in [0,1]
    return max(0.0,math.sin(t))**k

def cat_setup(fname, name, col, scale, loc, rot_deg, eartip=False, head_r=0.17, motion=None, tail=None,
              lean=0.8, head_scale=0.9, coat_args=None, fur=False, head=None):
    o=import_glb(fname, name, col, scale, (0,0,0), 0)
    me=o.data; V=me.vertices
    xs=[v.co.x for v in V]; zs=[v.co.z for v in V]; xmax=max(xs); zmax=max(zs)
    if head:
        g=Vector((head[0]*scale,0,head[1]*scale))
        near=[v.co for v in V if (Vector((v.co.x,0,v.co.z))-g).length<0.08*scale]
        hc=Vector((g.x, sum(p.y for p in near)/max(1,len(near)), g.z))
    else:
        hv=[v.co for v in V if v.co.x>xmax-0.35*scale and v.co.z>zmax*0.5]
        hc=sum(hv,Vector())/len(hv)
    R=head_r*scale
    # --- stray proportions: smaller head, narrower body
    for v in V:
        p=v.co; d=(p-hc).length
        w=(1-smooth(R,R*1.6,d))*smooth(hc.z-1.5*R,hc.z-0.6*R,p.z)
        p2=hc+(p-hc)*(1-(1-head_scale)*w)
        f=lean+(1-lean)*w*0.6
        v.co=Vector((p2.x,p2.y*f,p2.z))
    # ground contact stays at z>=0
    # --- TNR ear tip: flatten top of LEFT ear (+Y) clearly
    if eartip:
        ear=[v for v in V if v.co.y>hc.y+0.02*scale and (v.co.x-hc.x)>-R and v.co.z>hc.z]
        tip=max(ear,key=lambda v:v.co.z).co.copy()
        cut=tip.z-0.055*scale
        for v in V:
            dd=Vector((v.co.x-tip.x,v.co.y-tip.y,0)).length
            if dd<0.1*scale and v.co.z>cut and v.co.y>hc.y: v.co.z=cut+(v.co.z-cut)*0.06
        o["ear_tip_cut"]=True
    me.update()
    coat(o, **(coat_args or {}))
    # --- weights
    vg_h=o.vertex_groups.new(name="head"); vg_b=o.vertex_groups.new(name="body"); vg_t=o.vertex_groups.new(name="tail")
    for v in V:
        p=v.co; d=(p-hc).length
        wh=(1-smooth(R,R*1.7,d))*smooth(hc.z-1.5*R,hc.z-0.6*R,p.z)
        wt=0.0
        if tail:
            bx,bz,minz=tail
            if p.x<bx*scale and p.z>minz*scale: wt=smooth(0,0.35*scale,bx*scale-p.x)
        wb=(1-wh)*(1-wt)*smooth(0.04*scale,0.25*zmax,p.z)
        if wh>0: vg_h.add([v.index],wh,'REPLACE')
        if wt>0: vg_t.add([v.index],wt,'REPLACE')
        if wb>0: vg_b.add([v.index],wb,'REPLACE')
    # --- armature (bones along +X; local X = -worldY, so +rot.x lifts head; tail bone along -X: +rot.x lifts tail)
    ad=bpy.data.armatures.new(name+"_rig"); arm=bpy.data.objects.new(name+"_rig",ad); col.objects.link(arm)
    bpy.context.view_layer.objects.active=arm
    bpy.ops.object.mode_set(mode='EDIT')
    neck=hc+Vector((-0.75*R,0,-0.55*R))
    b=ad.edit_bones.new("head"); b.head=neck; b.tail=neck+Vector((0.12*scale,0,0)); b.roll=0
    bc=Vector((hc.x-0.4*scale,0,0.45*zmax))
    b=ad.edit_bones.new("body"); b.head=bc; b.tail=bc+Vector((0.12*scale,0,0)); b.roll=0
    if tail:
        tb=Vector((tail[0]*scale,0,tail[1]*scale))
        b=ad.edit_bones.new("tail"); b.head=tb; b.tail=tb+Vector((-0.1*scale,0,0)); b.roll=0
    bpy.ops.object.mode_set(mode='OBJECT')
    mod=o.modifiers.new("rig",'ARMATURE'); mod.object=arm; mod.use_vertex_groups=True
    o.parent=arm
    arm.location=loc; arm.rotation_euler=(0,0,math.radians(rot_deg))
    # --- seamless loop animation
    L=FR1-FR0+1; pb=arm.pose.bones
    for pbn in pb: pbn.rotation_mode='XYZ'
    mot=motion or {}
    def key(bone, attr, f, val):
        setattr(bone, attr, val); bone.keyframe_insert(attr, frame=f)
    for f in range(FR0, FR1+1, 2):
        t=(f-FR0)/L*2*math.pi
        s=1+mot.get("breath",0.02)*math.sin(t*mot.get("breath_cycles",4))
        key(pb["body"],"scale",f,Vector((s,1,s)))
        pitch=mot.get("pitch0",0)+mot.get("pitch_amp",0)*math.sin(t*mot.get("pitch_cycles",1)) \
              +mot.get("lookup",0)*bump(t*mot.get("lookup_cycles",2)+mot.get("lookup_phase",0),6)
        yaw=mot.get("yaw0",0)+mot.get("yaw_amp",0)*math.sin(t*mot.get("yaw_cycles",1)+mot.get("yaw_phase",0)) \
            +mot.get("glance",0)*bump(t*mot.get("glance_cycles",2)+1.3,6)
        roll=mot.get("roll_amp",0)*math.sin(t*mot.get("roll_cycles",1)+0.7)
        key(pb["head"],"rotation_euler",f,Vector((pitch,roll,yaw)))
        if tail:
            sw=mot.get("tail_amp",0.2)*math.sin(t*mot.get("tail_cycles",2))
            key(pb["tail"],"rotation_euler",f,Vector((mot.get("tail_pitch",0),0,sw)))
    if arm.animation_data and arm.animation_data.action:
        for fc in arm.animation_data.action.fcurves:
            fc.modifiers.new('CYCLES')
    return o, arm

# ===== Rigged stray cats with natural hand-built behaviour (Tripo quadruped rigs) =====
exec(open('/home/user/ccp-demo/scripts/cat_anim.py').read())
ORANGE=dict(hue=0.5,sat=0.9,val=0.88,dirt=0.35)
GRAY=dict(hue=0.5,sat=0.12,val=0.82,dirt=0.4)
TABBY=dict(hue=0.5,sat=0.85,val=0.85,dirt=0.3)
TUX=dict(hue=0.5,sat=0.55,val=0.9,dirt=0.3)
KIT=dict(hue=0.5,sat=0.75,val=0.82,dirt=0.5)
D0,D1=1,192          # Dirty: 8 s seamless loop
C0,C1=1,240          # Clean: 10 s (tuxedo walks in, then everyone calm)
sc.frame_start,sc.frame_end=D0,D1

def fit_scale(arm, mesh, target, mode):
    bb=[mesh.matrix_world@Vector(c) for c in mesh.bound_box]
    dx=max(p.x for p in bb)-min(p.x for p in bb); dy=max(p.y for p in bb)-min(p.y for p in bb); dz=max(p.z for p in bb)-min(p.z for p in bb)
    cur=dz if mode=="h" else max(dx,dy)
    return target/cur

def make_cat(fname, name, col, loc, face, target, mode, bones, coat_args, eartip=False):
    arm,mesh=import_rigged(fname,name,col)
    if arm.animation_data and arm.animation_data.action:
        arm["walk_action"]=arm.animation_data.action.name
    if arm.animation_data: arm.animation_data.action=None
    if eartip: eartip_cut(arm,mesh,bones["head"],1.0)
    coat(mesh,**coat_args)
    s=fit_scale(arm,mesh,target,mode)
    place(arm,loc,face,s,bones["head"][-1])
    return arm,mesh

TABBY_B=dict(head=["tripo::Head_0"],neck=["tripo::Spine_2"],spine=["tripo::Spine_0","tripo::Spine_1"],
             tail=["tripo::1_Left_Limb_0","tripo::1_Left_Limb_1","tripo::1_Left_Limb_2","tripo::1_Left_Limb_3"])
TUX_B=dict(head=["tripo::Head_0","tripo::Head_1","tripo::Head_2"],neck=["tripo::Spine_2"],spine=["tripo::Spine_0","tripo::Spine_1"],
           tail=["bone_27","tripo::Tail_0","tripo::Tail_1","tripo::Tail_2","tripo::1_Right_Limb_0","tripo::1_Right_Limb_1","tripo::1_Right_Limb_2"])
OA_B=dict(head=["tripo::Head_0","tripo::Head_1"],neck=["tripo::Spine_3","bone_5"],spine=["tripo::Spine_1","tripo::Spine_2"],tail=["tripo::Tail_0","bone_26"])
OR_B=dict(head=["tripo::Head_0"],neck=["tripo::Spine_2"],spine=["tripo::Spine_0","tripo::Spine_1"],
          tail=["bone_21","tripo::Tail_0","tripo::Tail_1","tripo::Tail_2","bone_25"])
NTUX_B=dict(head=["tripo::Head_0","tripo::Head_1"],neck=["bone_12","bone_13"],spine=["tripo::Spine_1","tripo::Spine_2"],tail=["tripo::Tail_0","tripo::Tail_1","tripo::Tail_2","tripo::Tail_3"])
KIT_B=dict(head=["tripo::Head_0","tripo::Head_1"],neck=["tripo::Spine_1"],spine=["tripo::Spine_0"],tail=["tripo::Tail_0","tripo::Tail_1"])

def ear_flicks(arm, bones, f0, f1, times, amp=0.5):
    """quick ear twitches (fraction times) - rotate ear chain about cat's forward axis"""
    f,l,u=arm_axes(arm, "tripo::Head_1")
    L=f1-f0
    for fr in range(f0,f1+1):
        x=(fr-f0)/L; v=0
        for tt in times:
            d=(x-tt)*L
            if 0<=d<10: v=max(v, math.sin(math.pi*d/10)*(1 if d<5 else 0.6))
        for i,b in enumerate(bones):
            pose_rot(arm,b,[(f,amp*v*(i+1)/len(bones))]); arm.pose.bones[b].keyframe_insert("rotation_quaternion",frame=fr)

CATS={}
# ---------------- DIRTY (wary, crowded, eating) ----------------
arm,_=make_cat("stray_orange_alert_rigged","D_cat_orange_tipped",C_DIRTY,(1.45,-0.30,0.04),-75,0.42,"h",OA_B,ORANGE,eartip=True)
animate(arm,dict(OA_B,yaw=look_track(D0,D1,[(0,0),(0.12,0.55),(0.30,0.05),(0.48,-0.45),(0.62,-0.1),(0.80,0.35)],trans=6),
                 pitch=look_track(D0,D1,[(0,0),(0.12,-0.1),(0.48,0.08),(0.80,-0.05)],trans=8),
                 breath=0.02,breath_cycles=6,tail_amp=0.2,tail_cycles=2,
                 tail_flick=look_track(D0,D1,[(0,0),(0.40,0.6),(0.44,0),(0.85,0.5),(0.88,0)],trans=3)),D0,D1)
CATS["D_orange"]=arm
arm,_=make_cat("stray_orange_alert_rigged","D_cat_gray_tipped",C_DIRTY,(2.08,-0.98,0.04),-140,0.40,"h",OA_B,GRAY,eartip=True)
animate(arm,dict(OA_B,yaw=look_track(D0,D1,[(0,0.2),(0.2,-0.5),(0.42,0.1),(0.6,0.6),(0.78,0.0)],trans=6),
                 pitch=look_track(D0,D1,[(0,0),(0.2,0.05),(0.6,-0.1)],trans=8),breath=0.02,breath_cycles=5,tail_amp=0.15,tail_cycles=3),D0,D1)
CATS["D_gray"]=arm
arm,_=make_cat("stray_tabby_rigged_walk","D_cat_tabby_intact",C_DIRTY,(0.60,-0.50,0.04),4,0.62,"l",TABBY_B,TABBY)
# eating: chew while head down, two wary look-ups per loop (head up + glance to street)
animate(arm,dict(TABBY_B,pitch=look_track(D0,D1,[(0,0),(0.22,-0.75),(0.38,0),(0.70,-0.6),(0.84,0)],trans=5),
                 yaw=look_track(D0,D1,[(0,0),(0.24,-0.45),(0.33,0.2),(0.38,0),(0.72,0.5),(0.84,0)],trans=5),
                 chew=0.05,chew_on=gate(D0,D1,[(0,0.21),(0.40,0.69),(0.86,1.0)]),
                 breath=0.025,breath_cycles=8,tail_amp=0.18,tail_cycles=2,tail_lift=-0.1),D0,D1)
CATS["D_tabby"]=arm
# tuxedo (standing model, walks in properly): waits beside the food, wary, while the tabby eats
arm,_=make_cat("stray_tuxedo_standing_walk","D_cat_tuxedo_intact",C_DIRTY,(1.35,-1.62,0.04),106,0.60,"l",NTUX_B,TUX)
animate(arm,dict(NTUX_B,pitch=look_track(D0,D1,[(0,0),(0.3,0.08),(0.55,-0.06),(0.8,0.05)],trans=10),
                 yaw=look_track(D0,D1,[(0,0),(0.12,-0.45),(0.24,0.1),(0.45,0.5),(0.58,0),(0.78,-0.35),(0.9,0)],trans=6),
                 breath=0.025,breath_cycles=8,tail_amp=0.16,tail_cycles=3),D0,D1)
CATS["D_tuxedo"]=arm
arm,_=make_cat("kitten_rigged_walk","D_kitten_intact",C_DIRTY,(1.84,-0.68,0.04),-105,0.20,"h",KIT_B,KIT)
animate(arm,dict(KIT_B,yaw=look_track(D0,D1,[(0,0),(0.15,0.5),(0.35,-0.3),(0.55,0.2),(0.75,-0.5)],trans=6),
                 roll=look_track(D0,D1,[(0,0),(0.15,0.35),(0.3,0),(0.55,-0.3),(0.7,0)],trans=8),
                 pitch=look_track(D0,D1,[(0,0),(0.35,0.15),(0.55,-0.1)],trans=8),breath=0.03,breath_cycles=10,tail_amp=0.3,tail_cycles=3),D0,D1)
ear_flicks(arm,["bone_6","bone_7"],D0,D1,[0.1,0.47,0.81]); ear_flicks(arm,["tripo::Head_2","tripo::Head_3"],D0,D1,[0.28,0.66])
CATS["D_kitten"]=arm

# ---------------- CLEAN (calm, 3 ear-tipped) ----------------
arm,_=make_cat("stray_orange_rest_rigged","C_cat_orange_tipped",C_CLEAN,(1.45,-0.80,0.04),-110,0.62,"l",OR_B,ORANGE,eartip=True)
animate(arm,dict(OR_B,pitch=look_track(C0,C1,[(0,0),(0.3,0.05),(0.55,0.07),(0.8,0.02)],trans=30),
                 yaw=look_track(C0,C1,[(0,0),(0.45,0.2),(0.75,-0.1)],trans=30),breath=0.03,breath_cycles=4,tail_amp=0.12,tail_cycles=1),C0,C1)
CATS["C_orange"]=arm
arm,_=make_cat("stray_orange_rest_rigged","C_cat_gray_tipped",C_CLEAN,(2.05,-1.25,0.04),-160,0.58,"l",OR_B,GRAY,eartip=True)
animate(arm,dict(OR_B,pitch=look_track(C0,C1,[(0,0),(0.4,0.05),(0.7,0.02)],trans=40),breath=0.03,breath_cycles=4,tail_amp=0.1,tail_cycles=1),C0,C1)
CATS["C_gray"]=arm
# tuxedo back after TNR (ear tipped): walks in from the left (Tripo walk), stops at the tidy bowls and eats calmly
arm,mesh=make_cat("stray_tuxedo_standing_walk","C_cat_tuxedo_tipped",C_CLEAN,(0.22,-0.78,0.04),4,0.60,"l",NTUX_B,TUX,eartip=True)
walk=[a for a in bpy.data.actions if a.name.startswith("preset:quadruped:walk")][-1]
# estimate ground speed from a front paw during stance so paws do not slide
pb=arm.pose.bones["tripo::0_Left_Limb_2"]
arm.animation_data_create(); arm.animation_data.action=walk
pts=[]
for fr in range(0,62):
    bpy.context.scene.frame_set(fr); pts.append((arm.matrix_world@pb.tail))
zs=[p.z for p in pts]; zmin=min(zs)
stance=[i for i in range(1,len(pts)) if pts[i].z<zmin+0.006 and pts[i-1].z<zmin+0.006]
fwd=Vector((math.cos(math.radians(4)),math.sin(math.radians(4)),0))
spd=[-(pts[i]-pts[i-1]).dot(fwd) for i in stance] or [0.012]
v=max(0.004,sum(spd)/len(spd))          # metres per frame
arm.animation_data.action=None
end=Vector((0.22,-0.78,0.04)); dist=0.9; Tw=int(dist/v); Tw=max(48,min(Tw,130))
start=end-fwd*(v*Tw)
arm.location=start; arm.keyframe_insert("location",frame=C0)
arm.location=end-fwd*v*6; arm.keyframe_insert("location",frame=C0+Tw-6)
arm.location=end; arm.keyframe_insert("location",frame=C0+Tw+6)
for fc in arm.animation_data.action.fcurves:
    for kp in fc.keyframe_points: kp.interpolation='LINEAR'
loc_action=arm.animation_data.action; loc_action.name="C_tuxedo_path"
# eat behaviour as its own action
arm.animation_data.action=None
# back after TNR: stands calmly by the tidy bowls (the standing model cannot eat convincingly)
eat_spec=dict(NTUX_B,pitch=look_track(C0,C1,[(0,0),(0.5,0.06),(0.8,0)],trans=24),yaw=look_track(C0,C1,[(0,0),(0.4,0.3),(0.7,-0.15),(0.9,0)],trans=24),
              breath=0.02,breath_cycles=5,tail_amp=0.14,tail_cycles=2,loop=False)
animate(arm,eat_spec,C0,C1)
eat=arm.animation_data.action; eat.name="C_tuxedo_eat"; arm.animation_data.action=loc_action
tr=arm.animation_data.nla_tracks.new(); tr.name="walk"
st=tr.strips.new("walk",C0,walk); st.repeat=(Tw+10)/ (walk.frame_range[1]-walk.frame_range[0]); st.blend_out=12
tr2=arm.animation_data.nla_tracks.new(); tr2.name="eat"
st2=tr2.strips.new("eat",C0+Tw-4,eat); st2.action_frame_start=C0+Tw-4; st2.action_frame_end=C1; st2.blend_in=14
st2.frame_end=C1
CATS["C_tuxedo"]=arm
print("walk speed m/frame",round(v,4),"frames",Tw)

# ---------------- Clean scene sharing Base/Lighting/Camera
clean=bpy.data.scenes.new("Clean")
for c in (C_BASE,C_LIGHT,C_CAM,C_CLEAN): clean.collection.children.link(c)
sc.collection.children.unlink(C_CLEAN)
clean.camera=bpy.data.objects["Camera"]; clean.world=sc.world
clean.frame_start,clean.frame_end=C0,C1
clean.render.resolution_x=sc.render.resolution_x; clean.render.resolution_y=sc.render.resolution_y; clean.render.fps=24
clean.render.engine='CYCLES'; clean.cycles.samples=sc.cycles.samples; clean.cycles.use_denoising=True
clean.view_settings.view_transform='AgX'; clean.view_settings.look=sc.view_settings.look
print("scene built", len(bpy.data.objects))
