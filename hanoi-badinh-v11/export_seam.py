"""Native retaining wall export, using the same Sollumz GEN8 path as V08 site."""
from pathlib import Path
import sys,math,json,struct,hashlib,zlib
import numpy as np
import bpy
from mathutils import Vector,Quaternion,Matrix
from Sollumz.sollumz_properties import SollumType,LODLevel
from Sollumz.ydr.shader_materials import create_shader
from Sollumz.ydr.ydrexport import export_ydr
from Sollumz.ybn.ybnexport import export_ybn
from szio.gta5 import CollisionFlags
from Sollumz.ybn.collision_materials import create_collision_material_from_index
from Sollumz.iecontext import ExportSettings,ExportContext,export_context_scope
from szio.gta5 import (AssetTarget,AssetFormat,AssetVersion,AssetMapTypes,Archetype,ArchetypeType,ArchetypeAssetType,AssetMapData,Entity,EntityFlags,EntityLodLevel,EntityPriorityLevel,MapContentFlags,save_asset,try_load_asset)
import seam_source
root=Path.cwd();out=root/'native_seam_V11';out.mkdir(exist_ok=False)
meshdir=root/'seam_mesh';r=seam_source.generate(root,meshdir)
target=(AssetTarget(AssetFormat.NATIVE,AssetVersion.GEN8),);settings=ExportSettings(target)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
col=bpy.context.scene.collection
# Match the main site surface family; generate a detailed tileable stone map.
from surface_v11 import surface
tex=root/'bd11_retaining_stone.dds'
arr=surface('retaining_stone',(.32,.35,.34,1))
levels=[]
while True:
    levels.append((np.clip(arr,0,1)[:,:,[2,1,0,3]]*255+.5).astype(np.uint8).tobytes())
    h,w=arr.shape[:2]
    if h==w==1:break
    arr=arr.reshape(max(1,h//2),2 if h>1 else 1,max(1,w//2),2 if w>1 else 1,4).mean(axis=(1,3))
hdr=[124,0x2100f,512,512,2048,0,len(levels)]+[0]*11+[32,0x41,0,32,0xff0000,0xff00,0xff,0xff000000]+[0x401008,0,0,0,0]
tex.write_bytes(b'DDS '+struct.pack('<31I',*hdr)+b''.join(levels))
mat=create_shader('default.sps');mat.name='bd9_retaining_stone'
node=next((n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.name=='DiffuseSampler'),None)
if node is None:node=next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
node.image=bpy.data.images.load(str(tex),check_existing=False);node.image.name=tex.name;node.texture_properties.embedded=True
cm=create_collision_material_from_index(1)
def mesh_obj(name,v,f,material):
    me=bpy.data.meshes.new(name);me.from_pydata(v.tolist(),[],f.tolist());me.update()
    obj=bpy.data.objects.new(name,me);col.objects.link(obj);me.materials.append(material)
    return obj
def verify_col(asset,n):
    assert asset.bounds is not None and len(asset.bounds.children)==1
    b=asset.bounds.children[0];assert len(b.geometry_primitives)==n and 0<len(b.geometry_vertices)<=32767
    return len(b.geometry_vertices)
rot=Quaternion((0,0,1),math.radians(140.5));anchor=Vector((-1200,-35,49.6))
archetypes=[];entities=[];models=[];lows=[];highs=[]
world_bound=bpy.data.objects.new('bd11_seam_col',None);col.objects.link(world_bound);world_bound.sollum_type=SollumType.BOUND_COMPOSITE
for i,m in enumerate(r['models']):
    name=m['name']
    with np.load(meshdir/(name+'.npz'),allow_pickle=False) as d:v=d['vertices'];f=d['faces'];origin=Vector(d['origin'])
    assert len(v)==m['vertices'] and len(f)==m['triangles']
    draw=bpy.data.objects.new(name,None);col.objects.link(draw);draw.sollum_type=SollumType.DRAWABLE
    ob=mesh_obj(name+'_mesh',v,f,mat);ob.parent=draw;ob.sollum_type=SollumType.DRAWABLE_MODEL
    ob.sz_lods.get_lod(LODLevel.HIGH).mesh=ob.data;ob.sz_lods.active_lod_level=LODLevel.HIGH
    uv=ob.data.uv_layers.new(name='UVMap 0')
    for face in ob.data.polygons:
        axis=face.normal
        for li in face.loop_indices:
            p=ob.data.vertices[ob.data.loops[li].vertex_index].co
            uv.data[li].uv=(p.x/2,p.y/2) if abs(axis.z)>.7 else ((p.x if abs(axis.y)>abs(axis.x) else p.y)/2,p.z/2)
    ca=ob.data.color_attributes.new(name='Color 1',type='BYTE_COLOR',domain='CORNER')
    for x in ca.data:x.color=(1,1,1,1)
    comp=bpy.data.objects.new(name+'_bound',None);col.objects.link(comp);comp.sollum_type=SollumType.BOUND_COMPOSITE;comp.parent=draw
    bvh=bpy.data.objects.new(name+'_bvh',None);col.objects.link(bvh);bvh.sollum_type=SollumType.BOUND_GEOMETRYBVH;bvh.parent=comp
    c=mesh_obj(name+'_collision',v,f,cm);c.sollum_type=SollumType.BOUND_POLY_TRIANGLE;c.parent=bvh
    for k in ('map_weapon','map_dynamic','map_animal','map_cover','map_vehicle','test_camera','test_ai','test_script'):setattr(bvh.composite_flags1,k,True)
    for k in ('ped','ragdoll','animal','object','vehicle_bvh','vehicle_not_bvh','vehicle_box','projectile','test_camera','test_ai','test_script'):setattr(bvh.composite_flags2,k,True)
    bvh.parent=world_bound
    bvh.matrix_world=Matrix.Translation(anchor+rot@origin) @ rot.to_matrix().to_4x4()
    bpy.data.objects.remove(comp,do_unlink=True)
    draw.drawable_properties.lod_dist_high=180.0;bpy.context.view_layer.update()
    with export_context_scope(ExportContext(name,settings)):
        bundle=export_ydr(draw);assert bundle.is_valid();assert bundle.main_asset.bounds is None;bundle.save(out,target)
    path=out/(name+'.ydr');loaded=try_load_asset(path);assert loaded is not None
    assert loaded.bounds is None;nv=0;ntri=sum(len(g.index_buffer)//3 for ms in loaded.models.values() for model in ms for g in model.geometries);assert ntri==len(f),(name,ntri,len(f))
    aa=Vector(v.min(0));bb=Vector(v.max(0));center=(aa+bb)/2;radius=max((Vector(p)-center).length for p in v)
    archetypes.append(Archetype(name=name,type=ArchetypeType.BASE,flags=32,special_attribute=0,lod_dist=180.,hd_texture_dist=65.,texture_dictionary='',clip_dictionary='',drawable_dictionary='',physics_dictionary='',asset_name=name,asset_type=ArchetypeAssetType.DRAWABLE,bb_min=aa,bb_max=bb,bs_center=center,bs_radius=radius,extensions=[]))
    pos=anchor+rot@origin
    entities.append(Entity(archetype_name=name,position=pos,rotation=rot,scale_xy=1.,scale_z=1.,flags=EntityFlags.IS_STATIC|EntityFlags.DISABLE_EMBEDDED_COLLISIONS,guid=16090000+i,parent_index=-1,lod_dist=180.,child_lod_dist=0.,lod_level=EntityLodLevel.ORPHANHD,priority_level=EntityPriorityLevel.REQUIRED,num_children=0,ambient_occlusion_multiplier=255,artificial_ambient_occlusion=255,tint_value=0,extensions=[]))
    corners=[pos+rot@Vector((x,y,z)) for x in (aa.x,bb.x) for y in (aa.y,bb.y) for z in (aa.z,bb.z)]
    lows.append(Vector(tuple(min(p[k] for p in corners) for k in range(3))));highs.append(Vector(tuple(max(p[k] for p in corners) for k in range(3))))
    models.append(dict(file=path.name,triangles=ntri,collision_vertices=nv,collision_triangles=len(f),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    (out/'partial_report.json').write_text(json.dumps(models,indent=2));print('SEAM NATIVE VERIFIED',name,flush=True)
bpy.context.view_layer.update()
with export_context_scope(ExportContext('bd11_seam_col',settings)):
    cb=export_ybn(world_bound);assert cb.is_valid()
    for child in cb.main_asset.children:
        child.composite_collision_type_flags=CollisionFlags(0x3e)
        child.composite_collision_include_flags=CollisionFlags(0xffffffff)
    cb.save(out,target)
collision=try_load_asset(out/'bd11_seam_col.ybn');assert collision is not None
assert len(collision.children)==48
assert sum(len(c.geometry_primitives) for c in collision.children)==18288
for c in collision.children:
    assert c.composite_collision_type_flags.value==0x3e and c.composite_collision_include_flags.value==0xffffffff
    assert (c.composite_transform.transposed().translation-anchor).length<350
save_asset(AssetMapTypes(name='bd9_seam_types',archetypes=archetypes),target,out,'bd9_seam_types')
assert try_load_asset(out/'bd9_seam_types.ytyp') is not None
low=Vector(tuple(min(p[k] for p in lows) for k in range(3)));high=Vector(tuple(max(p[k] for p in highs) for k in range(3)));pad=Vector((250,250,250))
save_asset(AssetMapData(name='bd9_seam_staging',content_flags=MapContentFlags.HAS_ENTITIES_HD,entities_extents=(low,high),streaming_extents=(low-pad,high+pad),entities=entities),target,out,'bd9_seam_staging')
check=try_load_asset(out/'bd9_seam_staging.ymap');assert isinstance(check,AssetMapData) and len(check.entities)==48
for a,b in zip(check.entities,entities):
    assert (Vector(a.position)-Vector(b.position)).length<.02 and abs(Quaternion(a.rotation).dot(Quaternion(b.rotation)))>.9999
for p in out.glob('*'):
    if p.suffix in ('.ydr','.ymap','.ytyp','.ybn'):
        raw=p.read_bytes();assert raw[:4]==b'RSC7';z=zlib.decompressobj(-15);z.decompress(raw[16:]);z.flush();assert z.eof and not z.unused_data
assert len(models)==48 and sum(m['triangles'] for m in models)==18288
(out/'native_report.json').write_text(json.dumps(dict(status='STAGING_ONLY',installable=False,runtime_tested=False,files=models,source=r,standalone_collision_triangles=18288,texture_size=[512,512]),indent=2))
print('NATIVE SEAM STAGING COMPLETE',flush=True)
