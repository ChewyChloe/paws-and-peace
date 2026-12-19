# Interpenetration check: BVH overlap between every pair of relevant objects, sampled across the animation.
import bpy
from mathutils.bvhtree import BVHTree
IGNORE=("road","apron","gutter","grate","slot","stain","red_line","lane_edge","road_slow","feeding_mat","kibble","frontage")
WALLS=("A_wall_gf_right","A_wall_gf_left","B_side_wall","B_chamfer","A_shutter","plant","stool","bucket","pipe_A","meter")
def objs_for(scene, colname):
    out=[o for o in bpy.data.collections[colname].all_objects if o.type in('MESH',) and not o.hide_render]
    out=[o for o in out if not any(k in o.name for k in IGNORE)]
    base=[o for o in bpy.data.collections["Base"].all_objects if o.type=='MESH' and any(o.name.startswith(w) for w in WALLS) and not o.name.startswith("cage")]
    out+= [o for o in bpy.data.collections["Base"].all_objects if o.type=='MESH' and o.name.startswith("scooter")]
    return out, base
def check(scene_name, colname, frames):
    sc=bpy.data.scenes[scene_name]; bpy.context.window.scene=sc
    dyn,base=objs_for(sc,colname)
    hits={}
    for fr in frames:
        sc.frame_set(fr); dg=bpy.context.evaluated_depsgraph_get()
        trees={}
        for o in dyn+base:
            oe=o.evaluated_get(dg); me=oe.to_mesh(); mw=oe.matrix_world
            trees[o.name]=BVHTree.FromPolygons([mw@v.co for v in me.vertices],[p.vertices[:] for p in me.polygons])
            oe.to_mesh_clear()
        names=list(trees)
        for i,a in enumerate(names):
            for b in names[i+1:]:
                if a in [o.name for o in base] and b in [o.name for o in base]: continue
                if trees[a].overlap(trees[b]):
                    hits.setdefault((a,b),[]).append(fr)
    return hits
