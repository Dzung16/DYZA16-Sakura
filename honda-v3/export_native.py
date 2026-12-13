"""Generate original low-poly GEN8 showroom furniture with Blender/Sollumz 2.9.1.
No third-party Honda assets are uploaded or re-exported by this overlay."""
import os, sys, json, struct, math, zlib
from pathlib import Path
import bpy
from mathutils import Vector
root=Path(__file__).resolve().parent
out=root/'build'/'native'; out.mkdir(parents=True,exist_ok=True)
tex=root/'build'/'textures'; tex.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,os.environ['HONDA_ADDONS'])
bpy.ops.preferences.addon_enable(module='Sollumz')
assert hasattr(bpy.types.Object,'sollum_type'), 'Sollumz failed to register'
from Sollumz.sollumz_properties import SollumType, LODLevel
from Sollumz.ydr.shader_materials import create_shader
from Sollumz.ydr.ydrexport import export_ydr
from Sollumz.iecontext import ExportContext, ExportSettings, export_context_scope
from szio.gta5 import AssetTarget, AssetFormat, AssetVersion, AssetMapTypes, Archetype, ArchetypeType, ArchetypeAssetType, save_asset, try_load_asset
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
targets=(AssetTarget(AssetFormat.NATIVE,AssetVersion.GEN8),)
settings=ExportSettings(targets)
palette={'red':(190,15,32),'white':(235,235,230),'dark':(32,35,40),'silver':(147,153,161),'gray':(91,95,100),'wood':(142,108,77),'amber':(245,198,103)}
mats={}
for key,(r,g,b) in palette.items():
    name='dyzh3_'+key
    p=tex/(name+'.dds')
    # 4x4 uncompressed 32-bit BGRA DDS, 1 mip.
    header=[124,0x100f,4,4,16,0,1]+[0]*11+[32,0x41,0,32,0xff0000,0xff00,0xff,0xff000000]+[0x1000,0,0,0,0]
    assert len(header)==31
    p.write_bytes(b'DDS '+struct.pack('<31I',*header)+bytes([b,g,r,255])*16)
    image=bpy.data.images.load(str(p),check_existing=False); image.name=name+'.dds'
    material=create_shader('default.sps'); material.name=name
    node=next((n for n in material.node_tree.nodes if n.type=='TEX_IMAGE' and n.name=='DiffuseSampler'),None)
    if node is None: node=next(n for n in material.node_tree.nodes if n.type=='TEX_IMAGE')
    node.image=image; node.texture_properties.embedded=True
    mats[key]=material
parts=[]
def box(x,y,z,w,d,h,mat,bevel=0.025):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z))
    ob=bpy.context.object; ob.scale=(w,d,h)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel>0:
        mod=ob.modifiers.new('soft edges','BEVEL');mod.width=min(bevel,w/4,d/4,h/4);mod.segments=2
        bpy.ops.object.modifier_apply(modifier=mod.name)
    ob.data.materials.append(mats[mat]);parts.append(ob)
def ring(x,y,z,r,h,mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=40,radius=r,depth=h,location=(x,y,z))
    ob=bpy.context.object;ob.data.materials.append(mats[mat]);parts.append(ob)
def pad():
    # Slim, decorative platform: no raised collision and no walkable obstacle.
    box(0,0,.012,2.40,2.60,.024,'dark',.005)
    box(0,0,.024,2.30,2.50,.014,'gray',.003)
    for x in [-1.12,1.12]:box(x,0,.031,.035,2.5,.013,'red',.003)
    for y in [-1.22,1.22]:box(0,y,.031,2.27,.035,.013,'white',.003)
def counter():
    box(0,0,.43,2.35,.82,.86,'white',.07)
    box(0,-.43,.43,2.18,.06,.66,'red',.03)
    box(0,0,.90,2.53,.96,.10,'dark',.03)
    box(0,-.46,.13,2.26,.06,.09,'silver',.01)
    box(.65,.04,1.08,.44,.12,.31,'dark');box(.65,.04,.97,.29,.20,.07,'silver')
    box(-.72,.07,.97,.34,.23,.04,'silver')
    # Three metallic inlays on the front panel.
    for x in [-.68,0,.68]:box(x,-.47,.43,.32,.025,.045,'white',.005)
def rack():
    box(0,0,.08,1.82,.57,.16,'dark')
    box(0,.24,1.05,1.82,.08,1.95,'red')
    for x in [-.86,.86]:box(x,0,1.05,.08,.55,1.95,'silver')
    for z in [.42,.85,1.28,1.72]:box(0,0,z,1.72,.52,.075,'white')
    for z in [.52,.95,1.38]:
        for x in [-.57,-.29,0,.29,.57]:
            box(x,-.07,z,.15,.18,.16,'dark' if x<0 else 'red',.025)
    box(0,0,2.02,1.82,.55,.12,'dark')
def sofa():
    box(0,0,.18,2.14,.85,.30,'dark',.09)
    box(0,.32,.64,2.14,.23,.83,'gray',.09)
    for x in [-.63,0,.63]:box(x,-.08,.40,.59,.65,.20,'gray',.08)
    for x in [-.97,.97]:box(x,0,.51,.22,.82,.55,'dark',.07)
    for x in [-.86,.86]:
        for y in [-.29,.29]:box(x,y,.055,.14,.13,.11,'silver',.012)
def table():
    box(0,0,.42,1.18,.64,.085,'wood',.05)
    for x in [-.48,.48]:
        for y in [-.23,.23]:box(x,y,.20,.065,.065,.40,'dark',.01)
    box(.20,.07,.48,.25,.18,.025,'red',.008)
def service():
    box(0,0,.48,1.50,.65,.90,'dark',.035)
    box(0,0,.98,1.58,.72,.10,'silver',.02)
    for z in [.25,.45,.65,.82]:
        box(0,-.34,z,1.40,.055,.15,'red',.012)
        box(0,-.38,z,0.50,.04,.028,'silver',.004)
    box(0,.29,1.42,1.48,.06,.82,'dark',.015)
    for i in range(6):
        x=-.55+.22*i;box(x,.245,1.41,.035,.035,.36,'silver',.006)
        box(x,.245,1.58,.09,.035,.06,'silver',.008)
    for x in [-.59,.59]:
        ring(x,-.22,.07,.08,.12,'dark')
models={'dyzh3_pad':pad,'dyzh3_counter':counter,'dyzh3_rack':rack,'dyzh3_sofa':sofa,'dyzh3_table':table,'dyzh3_service':service}
archetypes=[]; report={}
for name,make in models.items():
    parts.clear(); make()
    bpy.ops.object.select_all(action='DESELECT')
    for ob in parts:ob.select_set(True)
    bpy.context.view_layer.objects.active=parts[0];bpy.ops.object.join()
    ob=bpy.context.object
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    ob.name=name+'_mesh'
    # Native geometry requires the expected vertex color channel.
    for attr in list(ob.data.color_attributes):ob.data.color_attributes.remove(attr)
    attr=ob.data.color_attributes.new(name='Color 1',type='BYTE_COLOR',domain='CORNER')
    for item in attr.data:item.color=(1,1,1,1)
    if ob.data.uv_layers:ob.data.uv_layers[0].name='UVMap 0'
    rootob=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(rootob)
    rootob.sollum_type=SollumType.DRAWABLE;ob.parent=rootob
    ob.sollum_type=SollumType.DRAWABLE_MODEL
    ob.sz_lods.get_lod(LODLevel.HIGH).mesh=ob.data
    ob.sz_lods.active_lod_level=LODLevel.HIGH
    ob.data.calc_loop_triangles()
    coords=[v.co.copy() for v in ob.data.vertices]
    lo=Vector(tuple(min(v[i] for v in coords) for i in range(3)))
    hi=Vector(tuple(max(v[i] for v in coords) for i in range(3)))
    center=(lo+hi)/2; radius=max((v-center).length for v in coords)
    count=len(ob.data.loop_triangles)
    assert 0<count<15000
    with export_context_scope(ExportContext(name,settings)):
        bundle=export_ydr(rootob)
        assert bundle.is_valid(),name
        bundle.save(out,targets)
    p=out/(name+'.ydr');assert p.read_bytes()[:4]==b'RSC7'
    loaded=try_load_asset(p);assert loaded is not None,name
    archetypes.append(Archetype(name=name,type=ArchetypeType.BASE,flags=32,special_attribute=0,lod_dist=75.0,hd_texture_dist=35.0,texture_dictionary='',clip_dictionary='',drawable_dictionary='',physics_dictionary='',asset_name=name,asset_type=ArchetypeAssetType.DRAWABLE,bb_min=lo,bb_max=hi,bs_center=center,bs_radius=radius,extensions=[]))
    report[name]={'triangles':count,'bounds':[list(lo),list(hi)],'bytes':p.stat().st_size}
save_asset(AssetMapTypes(name='dyzh3_props',archetypes=archetypes),targets,out,'dyzh3_props')
p=out/'dyzh3_props.ytyp';assert p.read_bytes()[:4]==b'RSC7' and try_load_asset(p) is not None
for p in out.glob('*'):
    if p.suffix not in ('.ydr','.ytyp'):continue
    data=p.read_bytes();d=zlib.decompressobj(-15);d.decompress(data[16:]);d.flush();assert d.eof and not d.unused_data,p
for im in bpy.data.images:
    if im.filepath.endswith('.dds') and not im.packed_file:im.pack()
bpy.ops.wm.save_as_mainfile(filepath=str(root/'build'/'HondaV3-Props.blend'))
(root/'build'/'native_report.json').write_text(json.dumps({'models':report,'native_roundtrip':True,'game_tested':False},indent=2))
print('HONDA V3 NATIVE EXPORT VERIFIED')
