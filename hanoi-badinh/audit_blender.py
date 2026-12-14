"""Import GLB into Blender, preserve geometry, verify Sollumz and audit dimensions."""
import sys,os,json,math
from pathlib import Path
import bpy
from mathutils import Vector
root=Path(__file__).resolve().parent
build=root/'build'
sys.path.insert(0,os.environ['BADINH_ADDONS'])
bpy.ops.preferences.addon_enable(module='Sollumz')
assert hasattr(bpy.types.Object,'sollum_type'), 'Sollumz not registered'
from szio.gta5 import AssetFormat, AssetVersion, AssetTarget
target=AssetTarget(AssetFormat.NATIVE,AssetVersion.GEN8)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.context.scene.unit_settings.system='METRIC'
bpy.context.scene.unit_settings.scale_length=1.0
r=bpy.ops.import_scene.gltf(filepath=str(build/'LangBac-import.glb'))
assert 'FINISHED' in r
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH' and len(o.data.vertices)]
assert meshes,'No mesh imported'
pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
lo=[min(v[i] for v in pts) for i in range(3)]
hi=[max(v[i] for v in pts) for i in range(3)]
dims=[hi[i]-lo[i] for i in range(3)]
assert all(math.isfinite(v) for v in lo+hi) and max(dims)>0
objects=[]
for o in meshes:
    o.data.calc_loop_triangles()
    objects.append({'name':o.name,'vertices':len(o.data.vertices),'triangles':len(o.data.loop_triangles),'uv_layers':len(o.data.uv_layers),'materials':[m.name if m else None for m in o.data.materials]})
for image in bpy.data.images:
    if image.source=='FILE' and not image.packed_file and image.has_data:
        image.pack()
bpy.ops.wm.save_as_mainfile(filepath=str(build/'LangBac-Imported.blend'))
report={'blender_version':bpy.app.version_string,'sollumz_registered':True,'gen8_target_configured':True,'native_export_performed':False,'object_count':len(meshes),'bounds_min':lo,'bounds_max':hi,'dimensions_m_assuming_gltf_standard':dims,'triangles':sum(o['triangles'] for o in objects),'objects':objects,'scale_applied':False,'physical_dimensions_verified':False,'game_tested':False}
(build/'blender_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('BADINH BLENDER IMPORT VERIFIED',json.dumps({k:v for k,v in report.items() if k!='objects'}))
