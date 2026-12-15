"""V0.8 world-placement native staging. Original terrain and collision are NOT cleared; do not install as replacement."""
import bpy, os, sys, json, math, hashlib, struct, zlib, zipfile
from pathlib import Path
import numpy as np
from mathutils import Matrix, Vector, Quaternion
root=Path(__file__).resolve().parent; sys.path.insert(0,str(root)); build=root/'build'; out=build/'native_v11_site'; out.mkdir(exist_ok=True)
tex=build/'dds_v11';tex.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(build/'BaDinh-V04-Layout.blend'))
sys.path.insert(0,os.environ['BADINH_ADDONS'])
bpy.ops.preferences.addon_enable(module='Sollumz')
from Sollumz.sollumz_properties import SollumType, LODLevel
from Sollumz.ydr.shader_materials import create_shader
from Sollumz.ydr.ydrexport import export_ydr
from Sollumz.ybn.ybnexport import export_ybn
from szio.gta5 import CollisionFlags
from Sollumz.ybn.collision_materials import create_collision_material_from_index
from Sollumz.iecontext import ExportSettings, ExportContext, export_context_scope
from szio.gta5 import (AssetTarget,AssetFormat,AssetVersion,AssetMapTypes,Archetype,ArchetypeType,ArchetypeAssetType,AssetMapData,Entity,EntityFlags,EntityLodLevel,EntityPriorityLevel,MapContentFlags,save_asset,try_load_asset)
targets=(AssetTarget(AssetFormat.NATIVE,AssetVersion.GEN8),);settings=ExportSettings(targets)
scene=bpy.context.scene
source=list(bpy.data.collections['01_SOURCE_METRE_CORRECTED'].objects)
source=[o for o in source if o.type=='MESH']
def bounds(objects):
    pts=[o.matrix_world@Vector(v) for o in objects for v in o.bound_box]
    return Vector(tuple(min(v[i] for v in pts) for i in range(3))),Vector(tuple(max(v[i] for v in pts) for i in range(3)))
lo,hi=bounds(source);mid=(lo+hi)/2
door=[o for o in source if o.name.startswith('mesh_8_ROOT_')]
assert len(door)==1,'Expected verified source entrance mesh'
a,b=bounds(door);door_center=(a+b)/2
assert door_center.y<mid.y-5 and abs(door_center.x-mid.x)<5,'Entrance direction changed'
# Remove the thin rod from roof measurement and draft exterior; it is not in the reference facade.
rod=[o for o in source if o.name.startswith('mesh_6_ROOT_')]
assert len(rod)==1
ra,rb=bounds(rod);assert max(rb.x-ra.x,rb.y-ra.y)<.5 and rb.z-ra.z>2
source.remove(rod[0]);bpy.data.objects.remove(rod[0],do_unlink=True)
lo,hi=bounds(source);d=hi-lo
xy=41.2/d.x;zz=21.6/d.z
T=Matrix.Translation(Vector((0,0,-lo.z*zz))) @ Matrix.Diagonal((xy,xy,zz,1))
for o in source:o.matrix_world=T@o.matrix_world
bpy.context.view_layer.update();lo,hi=bounds(source)
assert abs((hi-lo).x-41.2)<.02 and abs((hi-lo).z-21.6)<.02
# Rear foundation strictly within V07 union footprint; no full-width rear slab.
ground=bpy.data.collections['02_SQUARE_PAVEMENT']
paving=bpy.data.materials['BD_paving']
rects=[(-91,91,-15,12),(-100,-91,3,11),(91,100,3,11),(-23,23,12,30)]
for j,(x0,x1,y0,y1) in enumerate(rects):
    n=math.ceil((x1-x0)/36.7)
    for i in range(n):
        dx=(x1-x0)/n
        bpy.ops.mesh.primitive_cube_add(size=1,location=(x0+(i+.5)*dx,(y0+y1)/2,-.18))
        o=bpy.context.object;o.name=f'RearFoundation_{j:02}_{i:02}';o.scale=(dx,y1-y0,.30)
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        for c in list(o.users_collection):c.objects.unlink(o)
        ground.objects.link(o);o.data.materials.append(paving)
# Remove rear tree groups whose outer crown extends outside the shortened corridor.
# Preserve their existing scale and the rest of the site.
decor=bpy.data.collections['05_PUBLIC_LANDSCAPE']
for o in list(decor.objects):
    if o.name.startswith(('Tree_trunk_','Tree_crown_')):
        parts=o.name.split('_')
        tree_x=int(parts[2])*(24+int(parts[3])*8)
        if abs(tree_x)>88:
            bpy.data.objects.remove(o,do_unlink=True)
# Improve crown silhouette without extending the surveyed footprint.
import bmesh
for obj in list(decor.objects):
    if obj.type!='MESH' or not obj.name.startswith('Tree_crown_'):continue
    bm=bmesh.new();bm.from_mesh(obj.data)
    bmesh.ops.subdivide_edges(bm,edges=list(bm.edges),cuts=1,use_grid_fill=True)
    for v in bm.verts:
        p=v.co.copy()
        if p.length>1e-6:
            q=p.normalized()
            k=.94+.035*math.sin(13*q.x+7*q.z)*math.sin(11*q.y-4*q.z)
            v.co=p*k
    bm.to_mesh(obj.data);bm.free()
    for poly in obj.data.polygons:poly.use_smooth=True
    obj.data.update()
bpy.context.view_layer.update()
# Verify source objects against the union of the four surveyed rectangles.
# A conservative per-object bounding box containment check by partitioning XY.
survey_rects=[(-183.5,183.5,-152,-15),(-91,91,-22,12),(-23,23,-30,30),(-100,100,3,11)]
def covered(a,b,tol=.035):
    xs=sorted({a.x,b.x,*[x for r in survey_rects for x in r[:2] if a.x<x<b.x]})
    ys=sorted({a.y,b.y,*[y for r in survey_rects for y in r[2:] if a.y<y<b.y]})
    def ok(x,y):
        return any(x0-tol<=x<=x1+tol and y0-tol<=y<=y1+tol for x0,x1,y0,y1 in survey_rects)
    return all(ok(x,y) for x in xs for y in ys) and all(ok((x0+x1)/2,(y0+y1)/2) for x0,x1 in zip(xs,xs[1:]) for y0,y1 in zip(ys,ys[1:]))
for obj in source+[o for c in (ground,bpy.data.collections['03_210_GRASS_PLOTS'],bpy.data.collections['04_SIDE_STEPS_AND_SIGNS'],decor) for o in c.objects if o.type=='MESH']:
    a,b=bounds([obj])
    assert covered(a,b), f'Outside surveyed footprint: {obj.name} {tuple(a)} {tuple(b)}'
# Replace stale collision-source copies from V0.4; rebuild directly from updated render geometry.
old=bpy.data.collections.get('06_COLLISION_SOURCE')
if old:
    for o in list(old.objects):bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.collections.remove(old)
bpy.context.view_layer.update()
# Preserve original materials in a source blend, and export a separate native staging scene.
bpy.ops.wm.save_as_mainfile(filepath=str(build/'BaDinh-V05-Calibrated.blend'))
# Texture DDS writer: power-of-two <=1024, full mip chain, BGRA8.
def dds(name,mat):
    bs=next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if mat.use_nodes else None
    image=None
    if bs and bs.inputs['Base Color'].is_linked:
        n=bs.inputs['Base Color'].links[0].from_node
        if n.type=='TEX_IMAGE':image=n.image
    # Packed Blender images may be lazy-loaded. Inspect dimensions and pixels directly.
    arr=None; source_size=None; method='procedural_surface'
    if image is not None:
        try:
            w,h=map(int,image.size)
            if min(w,h)<16:
                image.reload();w,h=map(int,image.size)
            if min(w,h)>=16:
                raw=np.empty(w*h*4,dtype=np.float32);image.pixels.foreach_get(raw)
                raw=raw.reshape(h,w,4);source_size=[w,h]
                nw=min(1024,2**int(math.floor(math.log2(w))));nh=min(1024,2**int(math.floor(math.log2(h))))
                if min(nw,nh)>=128 and float(np.std(raw[:,:,:3]))>.005:
                    arr=raw[np.minimum(h-1,(np.arange(nh)*h/nh).astype(int))[:,None],np.minimum(w-1,(np.arange(nw)*w/nw).astype(int))[None,:],:].copy()
                    rgb=np.clip(arr[:,:,:3],0,1)
                    arr[:,:,:3]=np.where(rgb<=.0031308,rgb*12.92,1.055*np.power(rgb,1/2.4)-.055)
                    arr=arr[::-1].copy();method='original_image'
        except (RuntimeError,ValueError,AttributeError) as e:
            print('SOURCE TEXTURE fallback',mat.name,type(e).__name__,flush=True)
    if arr is None:
        from surface_v11 import surface
        color=tuple(bs.inputs['Base Color'].default_value) if bs else tuple(mat.diffuse_color)
        arr=surface(mat.name,color)
    # Opaque public exterior only: preserve visible surfaces; transparent source glass is not a true glass shader yet.
    arr[:,:,3]=1
    h,w=arr.shape[:2];levels=[]
    while True:
        levels.append((np.clip(arr,0,1)[:,:,[2,1,0,3]]*255+.5).astype(np.uint8).tobytes())
        hh,ww=arr.shape[:2]
        if hh==ww==1:break
        arr=arr.reshape(max(1,hh//2),2 if hh>1 else 1,max(1,ww//2),2 if ww>1 else 1,4).mean(axis=(1,3))
    hdr=[124,0x2100f,h,w,w*4,0,len(levels)]+[0]*11+[32,0x41,0,32,0xff0000,0xff00,0xff,0xff000000]+[0x401008,0,0,0,0]
    hdr[2]=h
    p=tex/(name+'.dds');p.write_bytes(b'DDS '+struct.pack('<31I',*hdr)+b''.join(levels))
    return p,{'source_image':image.name if image else None,'source_size':source_size,'method':method,'size':[w,h],'mips':len(levels)}
materials={};texture_report={}
def native_material(m):
    if m is None:m=bpy.data.materials['BD_stone']
    if m.name in materials:return materials[m.name]
    name='bd5_t'+str(len(materials)).zfill(2)
    p,meta=dds(name,m)
    shader=create_shader('default.sps');shader.name=name
    node=next((n for n in shader.node_tree.nodes if n.type=='TEX_IMAGE' and n.name=='DiffuseSampler'),None)
    if node is None:node=next(n for n in shader.node_tree.nodes if n.type=='TEX_IMAGE')
    node.image=bpy.data.images.load(str(p),check_existing=False);node.image.name=name+'.dds';node.texture_properties.embedded=True
    materials[m.name]=shader;texture_report[m.name]=meta
    return shader
# Group by local spatial bins to keep streaming bounds and collision manageable.
groups={'bd5_mausoleum':source}
for cname,prefix in [('02_SQUARE_PAVEMENT','ground'),('03_210_GRASS_PLOTS','grass'),('04_SIDE_STEPS_AND_SIGNS','side'),('05_PUBLIC_LANDSCAPE','decor')]:
    for o in bpy.data.collections[cname].objects:
        if o.type!='MESH':continue
        x,y=o.matrix_world.translation[:2]
        # Adjacent modules have independent origins; decorative objects do not get collision.
        ix=math.floor((x+200)/55);iy=math.floor((y+170)/55)
        key=f'bd5_{prefix}_{ix}_{iy}'
        groups.setdefault(key,[]).append(o)
native_collection=bpy.data.collections.new('NATIVE_V05');scene.collection.children.link(native_collection)
def join_copy(objects,origin,name,collision=False):
    copies=[]
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        cp=o.copy();cp.data=o.data.copy();cp.parent=None
        native_collection.objects.link(cp);cp.matrix_world=Matrix.Translation(-origin)@o.matrix_world
        cp.hide_set(False);cp.hide_render=False
        if collision:
            cp.data.materials.clear();cp.data.materials.append(colmat)
            for poly in cp.data.polygons:poly.material_index=0
        else:
            source_mats=list(cp.data.materials)
            for i,m in enumerate(source_mats):cp.data.materials[i]=native_material(m)
            if not cp.data.materials:cp.data.materials.append(native_material(None))
            layer=cp.data.uv_layers.active or cp.data.uv_layers.new(name='UVMap 0')
            layer.name='UVMap 0'
            # Apply metre-scaled planar UVs only to generated surfaces or missing source UVs.
            for face in cp.data.polygons:
                m=source_mats[face.material_index] if face.material_index<len(source_mats) else None
                m=m or bpy.data.materials['BD_stone']
                coords=[layer.data[j].uv.copy() for j in face.loop_indices]
                span=max((coords[i]-coords[0]).length for i in range(len(coords))) if coords else 0
                if texture_report[m.name]['method']=='original_image' and span>1e-6:continue
                normal=cp.matrix_world.to_3x3().inverted_safe().transposed()@face.normal
                axis=max(range(3),key=lambda k:abs(normal[k]))
                axes=[k for k in range(3) if k!=axis]
                tile=2.0 if m.name in ('BD_paving','BD_grass') else 1.0
                for j in face.loop_indices:
                    point=cp.matrix_world@cp.data.vertices[cp.data.loops[j].vertex_index].co+origin
                    layer.data[j].uv=(point[axes[0]]/tile,point[axes[1]]/tile)
        cp.select_set(True);copies.append(cp)
    bpy.context.view_layer.objects.active=copies[0]
    bpy.ops.object.join();ob=bpy.context.object
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    ob.name=name
    if collision:
        # triangulate all faces; remove exact duplicate vertices/triangles via bmesh.
        import bmesh
        bm=bmesh.new();bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0001)
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        bm.verts.index_update()
        seen=set();bad=[]
        for f in bm.faces:
            k=tuple(sorted(v.index for v in f.verts))
            if f.calc_area()<1e-8 or k in seen:bad.append(f)
            else:seen.add(k)
        if bad:bmesh.ops.delete(bm,geom=bad,context='FACES')
        bm.to_mesh(ob.data);bm.free();ob.data.update()
    else:
        for a in list(ob.data.color_attributes):ob.data.color_attributes.remove(a)
        a=ob.data.color_attributes.new(name='Color 1',type='BYTE_COLOR',domain='CORNER')
        for item in a.data:item.color=(1,1,1,1)
        if ob.data.uv_layers:ob.data.uv_layers[0].name='UVMap 0'
        else:ob.data.uv_layers.new(name='UVMap 0')
    return ob
colmat=create_collision_material_from_index(1)
def verify_collision(asset,expected,name,stage):
    bound=asset.bounds
    assert bound is not None,name+' '+stage+' missing bound'
    children=bound.children
    assert len(children)==1,name+' '+stage+' expected single BVH'
    child=children[0]
    nv=len(child.geometry_vertices)
    np=len(child.geometry_primitives)
    assert 0<nv<=32767,name+' '+stage+' invalid vertex count'
    assert np==expected,name+' '+stage+' collision primitive count differs: '+str(np)+' vs '+str(expected)
    print('COLLISION VERIFIED',stage,name,nv,np,flush=True)
    return nv,np
archetypes=[];entities=[];report={};global_lo=[];global_hi=[]
world_bound=bpy.data.objects.new('bd11_site_col',None);native_collection.objects.link(world_bound);world_bound.sollum_type=SollumType.BOUND_COMPOSITE
site_anchor=Vector((-1200.,-35.,49.6))
site_rot=Quaternion((0,0,1),math.radians(140.5))
def world(v): return site_anchor+site_rot@v
for i,(name,objects) in enumerate(sorted(groups.items())):
    a,b=bounds(objects);origin=(a+b)/2;origin.z=0
    ob=join_copy(objects,origin,name+'_mesh')
    drawable=bpy.data.objects.new(name,None);native_collection.objects.link(drawable);drawable.sollum_type=SollumType.DRAWABLE
    ob.parent=drawable;ob.sollum_type=SollumType.DRAWABLE_MODEL
    ob.sz_lods.get_lod(LODLevel.HIGH).mesh=ob.data;ob.sz_lods.active_lod_level=LODLevel.HIGH
    # Only walkable architecture, stairs, ground and lawn get collision; signage and trees do not.
    collision_objs=[]
    if name=='bd5_mausoleum':
        # Exterior shell / stairs only; avoid overlapping glass, lights and interior furniture.
        collision_objs=[o for o in objects if any(o.name.startswith(f'mesh_{j}_ROOT_') for j in (0,1,5,7,15))]
    elif '_ground_' in name or '_grass_' in name:collision_objs=objects
    elif '_side_' in name:collision_objs=[o for o in objects if 'step_' in o.name]
    coltri=0
    if collision_objs:
        # Sollumz BVH is an EMPTY container, not a mesh.
        # Its actual geometry must be a BOUND_POLY_TRIANGLE child.
        c=join_copy(collision_objs,origin,name+'_collision_mesh',True)
        c.sollum_type=SollumType.BOUND_POLY_TRIANGLE
        comp=bpy.data.objects.new(name+'_bound',None)
        native_collection.objects.link(comp)
        comp.sollum_type=SollumType.BOUND_COMPOSITE
        comp.parent=drawable
        bvh=bpy.data.objects.new(name+'_bvh',None)
        native_collection.objects.link(bvh)
        bvh.sollum_type=SollumType.BOUND_GEOMETRYBVH
        bvh.parent=comp
        c.parent=bvh
        for k in ('map_weapon','map_dynamic','map_animal','map_cover','map_vehicle','test_camera','test_ai','test_script'):
            setattr(bvh.composite_flags1,k,True)
        for k in ('ped','ragdoll','animal','object','vehicle_bvh','vehicle_not_bvh','vehicle_box','projectile','test_camera','test_ai','test_script'):
            setattr(bvh.composite_flags2,k,True)
        c.data.calc_loop_triangles()
        coltri=len(c.data.loop_triangles)
        assert 0<len(c.data.vertices)<=32767 and coltri>0,name+' invalid source collision'
        assert bvh.type=='EMPTY' and c.type=='MESH' and c.parent==bvh and bvh.parent==comp
        print('COLLISION SOURCE',name,len(c.data.vertices),coltri,flush=True)
        bvh.parent=world_bound
        bvh.matrix_world=Matrix.Translation(world(origin)) @ site_rot.to_matrix().to_4x4()
        bpy.data.objects.remove(comp,do_unlink=True)
    bpy.context.view_layer.update()
    ob.data.calc_loop_triangles()
    coords=[v.co for v in ob.data.vertices]
    aa=Vector(tuple(min(v[k] for v in coords) for k in range(3)));bb=Vector(tuple(max(v[k] for v in coords) for k in range(3)))
    center=(aa+bb)/2;radius=max((v-center).length for v in coords)
    lod=240.0 if name=='bd5_mausoleum' else 130.0
    drawable.drawable_properties.lod_dist_high=lod
    native_col_vertices=0;native_col_primitives=0
    ctx=ExportContext(name,settings)
    with export_context_scope(ctx):
        bundle=export_ydr(drawable);assert bundle.is_valid(),name
        assert bundle.main_asset.bounds is None,name+' unexpected embedded collision'
        bundle.save(out,targets)
    f=out/(name+'.ydr');assert f.read_bytes()[:4]==b'RSC7'
    loaded=try_load_asset(f);assert loaded is not None,name
    assert loaded.bounds is None,name+' unexpected embedded collision on disk'
    archetypes.append(Archetype(name=name,type=ArchetypeType.BASE,flags=32,special_attribute=0,lod_dist=lod,hd_texture_dist=65.0,texture_dictionary='',clip_dictionary='',drawable_dictionary='',physics_dictionary='',asset_name=name,asset_type=ArchetypeAssetType.DRAWABLE,bb_min=aa,bb_max=bb,bs_center=center,bs_radius=radius,extensions=[]))
    flags=EntityFlags.IS_STATIC
    flags|=EntityFlags.DISABLE_EMBEDDED_COLLISIONS
    entities.append(Entity(archetype_name=name,position=world(origin),rotation=site_rot,scale_xy=1.,scale_z=1.,flags=flags,guid=16050000+i,parent_index=-1,lod_dist=lod,child_lod_dist=0.,lod_level=EntityLodLevel.ORPHANHD,priority_level=EntityPriorityLevel.REQUIRED,num_children=0,ambient_occlusion_multiplier=255,artificial_ambient_occlusion=255,tint_value=0,extensions=[]))
    corners=[world(origin+Vector((x,y,z))) for x in (aa.x,bb.x) for y in (aa.y,bb.y) for z in (aa.z,bb.z)]
    global_lo.append(Vector(tuple(min(v[k] for v in corners) for k in range(3))))
    global_hi.append(Vector(tuple(max(v[k] for v in corners) for k in range(3))))
    report[name]={'source_objects':len(objects),'triangles':len(ob.data.loop_triangles),'collision_triangles':coltri,'native_collision_vertices':native_col_vertices,'native_collision_primitives':native_col_primitives,'origin':list(origin),'bounds':[list(aa),list(bb)],'bytes':f.stat().st_size}
    print('NATIVE',name,report[name],flush=True)
bpy.context.view_layer.update()
with export_context_scope(ExportContext('bd11_site_col',settings)):
    collision_bundle=export_ybn(world_bound);assert collision_bundle.is_valid()
    for child in collision_bundle.main_asset.children:
        child.composite_collision_type_flags=CollisionFlags(0x3e)
        child.composite_collision_include_flags=CollisionFlags(0xffffffff)
    collision_bundle.save(out,targets)
collision_asset=try_load_asset(out/'bd11_site_col.ybn')
assert collision_asset is not None
expected=sum(m['collision_triangles'] for m in report.values())
actual=sum(len(c.geometry_primitives) for c in collision_asset.children)
assert actual==expected,(actual,expected)
assert len(collision_asset.children)==sum(m['collision_triangles']>0 for m in report.values())
for child in collision_asset.children:
    assert child.composite_collision_type_flags.value==0x3e and child.composite_collision_include_flags.value==0xffffffff
    transform=child.composite_transform.transposed()
    p=transform.translation
    assert (p-site_anchor).length<350,(tuple(p),tuple(site_anchor))
print('WORLD YBN VERIFIED',actual,flush=True)
save_asset(AssetMapTypes(name='bd5_types',archetypes=archetypes),targets,out,'bd5_types')
assert try_load_asset(out/'bd5_types.ytyp') is not None
low=Vector(tuple(min(v[k] for v in global_lo) for k in range(3)));high=Vector(tuple(max(v[k] for v in global_hi) for k in range(3)))
pad=Vector((250,250,250))
# World-space placement staging only. Native original terrain and collision still require clipping.
name='bd8_site_staging'
save_asset(AssetMapData(name=name,content_flags=MapContentFlags.HAS_ENTITIES_HD,entities_extents=(low,high),streaming_extents=(low-pad,high+pad),entities=entities),targets,out,name)
mp=out/(name+'.ymap');loaded=try_load_asset(mp)
assert isinstance(loaded,AssetMapData) and len(loaded.entities)==len(entities)
for actual_entity,expected_entity in zip(loaded.entities,entities):
    assert (Vector(actual_entity.position)-Vector(expected_entity.position)).length<.02
    assert abs(Quaternion(actual_entity.rotation).dot(Quaternion(expected_entity.rotation)))>.9999
for f in out.glob('*'):
    if f.suffix in ('.ydr','.ytyp','.ymap','.ybn'):
        data=f.read_bytes();assert data[:4]==b'RSC7'
        d=zlib.decompressobj(-15);d.decompress(data[16:]);d.flush();assert d.eof and not d.unused_data,f
info={'native_roundtrip':True,'collision_hierarchy':'COMPOSITE > EMPTY BVH > POLY_TRIANGLE mesh','world_placement_verified':True,'placement_scope':'offline native roundtrip only','site_anchor_xyz':list(site_anchor),'site_rotation_deg':140.5,'original_collision_cleared':False,'installable_dlc':False,'game_tested':False,'facade_direction':'-Y verified against door mesh','calibration_xy':xy,'calibration_z':zz,'calibrated_building_bounds_m':[list(lo),list(hi)],'calibrated_dimensions_m':list(hi-lo),'site_bounds_local_m':[list(low),list(high)],'models':report,'textures':texture_report,'entity_count':len(entities),'collision_models':sum(r['collision_triangles']>0 for r in report.values()),'collision_mode':'separate world YBN','standalone_collision_triangles':actual,'limitations':['Envelope calibrated only, depth and exterior details not surveyed.','World placement is surveyed but original golf terrain/collision/water remain. Do not install as replacement.','Original image textures where usable; generated metre-scaled surfaces otherwise. Opaque default shaders; glass and lighting not final.','No separate simplified LOD meshes yet.','Collision is derived from source geometry and not runtime tested.']}
assert isinstance(actual,int) and actual>0
assert all(min(t['size'])>=128 for t in texture_report.values())
(build/'v08_site_report.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
print('BADINH V11 WORLD YBN AND TEXTURES STAGING VERIFIED',flush=True)
