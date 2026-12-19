# Properly modelled small props: snake plant (虎尾蘭) in pot, red plastic stool (辦桌椅), plastic bucket, woven sack.
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

def _link(o, col):
    col.objects.link(o); return o

def lathe(name, prof, col, m, segs=48):
    """prof: list of (r,z) from bottom centre outward/upward; revolved around Z."""
    me=bpy.data.meshes.new(name); bm=bmesh.new(); rings=[]
    for r,z in prof:
        ring=[]
        for i in range(segs):
            a=2*math.pi*i/segs; ring.append(bm.verts.new((r*math.cos(a),r*math.sin(a),z)))
        rings.append(ring)
    for a,b in zip(rings[:-1],rings[1:]):
        for i in range(segs):
            j=(i+1)%segs
            try: bm.faces.new((a[i],a[j],b[j],b[i]))
            except ValueError: pass
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5)
    bm.to_mesh(me); bm.free()
    o=_link(bpy.data.objects.new(name,me),col); me.materials.append(m)
    for p in me.polygons: p.use_smooth=True
    return o

def _mat(name, color, rough=0.6, metal=0.0):
    m=bpy.data.materials.get(name)
    if m: return m
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*color,1); b.inputs["Roughness"].default_value=rough; b.inputs["Metallic"].default_value=metal
    return m

def dusty(m, amount=0.12, color=(0.55,0.5,0.45), scale=45):
    nt=m.node_tree; b=nt.nodes["Principled BSDF"]
    if b.inputs["Base Color"].is_linked: src=b.inputs["Base Color"].links[0].from_socket
    else:
        rgb=nt.nodes.new("ShaderNodeRGB"); rgb.outputs[0].default_value=b.inputs["Base Color"].default_value; src=rgb.outputs[0]
    nz=nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value=scale; nz.inputs["Detail"].default_value=8
    rp=nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position=0.40; rp.color_ramp.elements[1].position=0.85
    nt.links.new(nz.outputs["Fac"],rp.inputs[0])
    mul=nt.nodes.new("ShaderNodeMath"); mul.operation='MULTIPLY'; mul.inputs[1].default_value=amount; nt.links.new(rp.outputs["Color"],mul.inputs[0])
    mx=nt.nodes.new("ShaderNodeMix"); mx.data_type='RGBA'; mx.inputs['B'].default_value=(*color,1)
    nt.links.new(src,mx.inputs['A']); nt.links.new(mul.outputs[0],mx.inputs['Factor']); nt.links.new(mx.outputs['Result'],b.inputs["Base Color"])
    return m

# ---------- snake plant ----------
def leaf_material():
    m=bpy.data.materials.get("snake_leaf")
    if m: return m
    m=bpy.data.materials.new("snake_leaf"); m.use_nodes=True; nt=m.node_tree; b=nt.nodes["Principled BSDF"]
    uv=nt.nodes.new("ShaderNodeUVMap"); sep=nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(uv.outputs[0],sep.inputs[0])
    # cross bands along the leaf (v) -> dark/light green
    wv=nt.nodes.new("ShaderNodeTexWave"); wv.wave_type='BANDS'; wv.bands_direction='Y'; wv.inputs["Scale"].default_value=9; wv.inputs["Distortion"].default_value=6; wv.inputs["Detail"].default_value=4
    nt.links.new(uv.outputs[0],wv.inputs[0])
    band=nt.nodes.new("ShaderNodeValToRGB"); band.color_ramp.elements[0].color=(0.020,0.07,0.03,1); band.color_ramp.elements[1].color=(0.07,0.17,0.08,1)
    nt.links.new(wv.outputs["Fac"],band.inputs[0])
    # yellow margins: |u-0.5| > 0.36
    sub=nt.nodes.new("ShaderNodeMath"); sub.operation='SUBTRACT'; sub.inputs[1].default_value=0.5; nt.links.new(sep.outputs[0],sub.inputs[0])
    ab=nt.nodes.new("ShaderNodeMath"); ab.operation='ABSOLUTE'; nt.links.new(sub.outputs[0],ab.inputs[0])
    edge=nt.nodes.new("ShaderNodeMapRange"); edge.inputs[1].default_value=0.34; edge.inputs[2].default_value=0.40; nt.links.new(ab.outputs[0],edge.inputs[0])
    mx=nt.nodes.new("ShaderNodeMix"); mx.data_type='RGBA'; mx.inputs['B'].default_value=(0.55,0.50,0.12,1)
    nt.links.new(band.outputs[0],mx.inputs['A']); nt.links.new(edge.outputs[0],mx.inputs['Factor'])
    nt.links.new(mx.outputs['Result'],b.inputs["Base Color"])
    b.inputs["Roughness"].default_value=0.45
    if "Subsurface Weight" in b.inputs: b.inputs["Subsurface Weight"].default_value=0.05
    return m

def snake_leaf(bm, uvl, base, height, width, yaw, tilt, twist, curve, rng):
    n=14; prev=None
    ca,sa=math.cos(yaw),math.sin(yaw)
    out=Vector((ca,sa,0)); side=Vector((-sa,ca,0))
    rows=[]
    for i in range(n+1):
        t=i/n
        w=width*min(1.0,(1-t)*3.2)**0.7*(0.75+0.25*math.sin(math.pi*min(t*1.6+0.15,1.0))) if t<1 else 0.004
        z=height*t
        off=out*(math.tan(tilt)*z+curve*z*z/height)
        tw=twist*t
        sdir=side*math.cos(tw)+out*math.sin(tw)
        ctr=base+Vector((0,0,z))+off
        fold=out*0.18*w   # shallow V cross-section (channelled leaf)
        vl=bm.verts.new(ctr-sdir*w*0.5)
        vc=bm.verts.new(ctr+fold)
        vr=bm.verts.new(ctr+sdir*w*0.5)
        rows.append((vl,vc,vr,t))
    for (a0,a1,a2,t0),(b0,b1,b2,t1) in zip(rows[:-1],rows[1:]):
        for (p,q,r_,s_),(u0,u1) in (((a0,a1,b1,b0),(0,0.5)),((a1,a2,b2,b1),(0.5,1))):
            f=bm.faces.new((p,q,r_,s_))
            for loop,uv in zip(f.loops,((u0,t0),(u1,t0),(u1,t1),(u0,t1))): loop[uvl].uv=uv

def snake_plant(name, col, loc, scale=1.0, pot="terracotta", seed=1, nleaves=14):
    rng=random.Random(seed)
    s=scale
    potm=_mat("pot_terracotta2",(0.36,0.14,0.07),0.75) if pot=="terracotta" else _mat("pot_black_plastic",(0.03,0.03,0.03),0.5)
    dusty(potm,0.18,(0.5,0.42,0.35),30) if not potm.get("dusted") else None; potm["dusted"]=1
    prof=[(0.0,0.0),(0.11*s,0.0),(0.115*s,0.006*s),(0.15*s,0.21*s),(0.163*s,0.214*s),(0.166*s,0.24*s),(0.156*s,0.244*s),(0.148*s,0.226*s),(0.14*s,0.2*s)]
    p=lathe(name+"_pot",prof,col,potm); p.location=loc
    soil=lathe(name+"_soil",[(0.0,0.195*s),(0.141*s,0.195*s),(0.142*s,0.2*s)],col,_mat("soil",(0.06,0.04,0.03),0.95)); soil.location=loc
    me=bpy.data.meshes.new(name+"_leaves"); bm=bmesh.new(); uvl=bm.loops.layers.uv.new("UVMap")
    for k in range(nleaves):
        r=rng.uniform(0,0.07*s); a=rng.uniform(0,2*math.pi)
        base=Vector((r*math.cos(a),r*math.sin(a),0.19*s))
        h=rng.uniform(0.36,0.66)*s; w=rng.uniform(0.07,0.095)*s
        snake_leaf(bm,uvl,base,h,w,yaw=a+rng.uniform(-0.6,0.6),tilt=rng.uniform(0.03,0.22),twist=rng.uniform(-0.9,0.9),curve=rng.uniform(0.0,0.12),rng=rng)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    lv=_link(bpy.data.objects.new(name+"_leaves",me),col); me.materials.append(leaf_material()); lv.location=loc
    for pf in me.polygons: pf.use_smooth=True
    sol=lv.modifiers.new("thick",'SOLIDIFY'); sol.thickness=0.003*s; sol.offset=0
    return p

# ---------- red plastic stool ----------
def stool(name, col, loc, rot_z=0.0):
    m=_mat("stool_red_plastic",(0.62,0.012,0.010),0.38)
    me=bpy.data.meshes.new(name); bm=bmesh.new()
    def tbox(c0,c1,h0,h1,hw0,hw1):
        # tapered box from centre c0 (half-width hw0, z=h0) to c1 (hw1, z=h1)
        vs=[]
        for (c,h,hw) in ((c0,h0,hw0),(c1,h1,hw1)):
            for dx,dy in ((-1,-1),(1,-1),(1,1),(-1,1)): vs.append(bm.verts.new((c[0]+dx*hw,c[1]+dy*hw,h)))
        f=[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
        for q in f: bm.faces.new([vs[i] for i in q])
    H=0.45; S=0.145
    # seat slab + apron
    bmesh.ops.create_cube(bm,size=1.0,matrix=Matrix.Translation((0,0,H-0.012))@Matrix.Diagonal((2*S,2*S,0.024,1)))
    for sx,sy,lx,ly in ((0,S-0.006,2*S,0.012),(0,-S+0.006,2*S,0.012),(S-0.006,0,0.012,2*S),(-S+0.006,0,0.012,2*S)):
        bmesh.ops.create_cube(bm,size=1.0,matrix=Matrix.Translation((sx,sy,H-0.045))@Matrix.Diagonal((lx,ly,0.045,1)))
    # splayed tapered legs
    for dx in (-1,1):
        for dy in (-1,1):
            tbox((dx*(S-0.028),dy*(S-0.028)),(dx*(S+0.01),dy*(S+0.01)),H-0.012,0.0,0.024,0.017)
    # stretchers
    z=0.085; e=S-0.0
    for (x0,y0,x1,y1) in ((-e,-e,e,-e),(-e,e,e,e),(-e,-e,-e,e),(e,-e,e,e)):
        c=((x0+x1)/2,(y0+y1)/2,z); lx=abs(x1-x0)+0.012; ly=abs(y1-y0)+0.012
        bmesh.ops.create_cube(bm,size=1.0,matrix=Matrix.Translation(c)@Matrix.Diagonal((max(lx,0.012),max(ly,0.012),0.014,1)))
    bm.to_mesh(me); bm.free()
    o=_link(bpy.data.objects.new(name,me),col); me.materials.append(m)
    bv=o.modifiers.new("bevel",'BEVEL'); bv.width=0.006; bv.segments=3; bv.limit_method='ANGLE'
    o.location=loc; o.rotation_euler=(0,0,rot_z)
    for p in me.polygons: p.use_smooth=False
    return o

# ---------- plastic bucket ----------
def bucket(name, col, loc, color=(0.04,0.16,0.42)):
    m=_mat("bucket_plastic_"+name,color,0.4)
    prof=[(0.0,0.0),(0.12,0.0),(0.125,0.008),(0.15,0.30),(0.162,0.305),(0.164,0.322),(0.152,0.325),(0.142,0.31),(0.118,0.02),(0.0,0.02)]
    b=lathe(name,prof,col,m); b.location=loc
    cu=bpy.data.curves.new(name+"_handle",'CURVE'); cu.dimensions='3D'; cu.bevel_depth=0.004; sp=cu.splines.new('POLY'); n=20; sp.points.add(n-1)
    for i in range(n):
        a=math.pi*i/(n-1); sp.points[i].co=(0.158*math.cos(a)*0.98,0.0,0.30+0.11*math.sin(a)*0.9,1)
    ho=_link(bpy.data.objects.new(name+"_handle",cu),col); cu.materials.append(_mat("handle_metal",(0.5,0.5,0.5),0.4,0.8)); ho.parent=b
    ho.rotation_euler=(math.radians(-55),0,0)
    return b

# ---------- woven polypropylene sack ----------
def woven_sack(name, col, loc, size=(0.5,0.38,0.55)):
    m=bpy.data.materials.new(name+"_m"); m.use_nodes=True; nt=m.node_tree; b=nt.nodes["Principled BSDF"]
    br=nt.nodes.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value=180; br.inputs["Mortar Size"].default_value=0.002
    br.inputs["Color1"].default_value=(0.80,0.80,0.77,1); br.inputs["Color2"].default_value=(0.72,0.72,0.69,1); br.inputs["Mortar"].default_value=(0.6,0.6,0.58,1)
    tc=nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"],br.inputs[0])
    sep=nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"],sep.inputs[0])
    stripe=nt.nodes.new("ShaderNodeMapRange"); stripe.inputs[1].default_value=0.30; stripe.inputs[2].default_value=0.31; nt.links.new(sep.outputs[2],stripe.inputs[0])
    stripe2=nt.nodes.new("ShaderNodeMapRange"); stripe2.inputs[1].default_value=0.35; stripe2.inputs[2].default_value=0.34; nt.links.new(sep.outputs[2],stripe2.inputs[0])
    mn=nt.nodes.new("ShaderNodeMath"); mn.operation='MINIMUM'; nt.links.new(stripe.outputs[0],mn.inputs[0]); nt.links.new(stripe2.outputs[0],mn.inputs[1])
    mx=nt.nodes.new("ShaderNodeMix"); mx.data_type='RGBA'; mx.inputs['B'].default_value=(0.05,0.20,0.45,1)
    nt.links.new(br.outputs["Color"],mx.inputs['A']); nt.links.new(mn.outputs[0],mx.inputs['Factor']); nt.links.new(mx.outputs['Result'],b.inputs["Base Color"])
    b.inputs["Roughness"].default_value=0.6
    dusty(m,0.35,(0.45,0.42,0.38),9)
    me=bpy.data.meshes.new(name); bm=bmesh.new()
    bmesh.ops.create_cube(bm,size=1.0,matrix=Matrix.Diagonal((size[0],size[1],size[2],1))@Matrix.Translation((0,0,0.5)))
    bm.to_mesh(me); bm.free()
    o=_link(bpy.data.objects.new(name,me),col); me.materials.append(m)
    o.modifiers.new("sub",'SUBSURF').levels=3
    tx=bpy.data.textures.new(name+"_wr",'CLOUDS'); tx.noise_scale=0.07
    d=o.modifiers.new("wrinkle",'DISPLACE'); d.texture=tx; d.strength=0.035
    cast=o.modifiers.new("round",'CAST'); cast.factor=0.35
    o.modifiers.move(2,1)
    o.location=loc
    for p in me.polygons: p.use_smooth=True
    return o
