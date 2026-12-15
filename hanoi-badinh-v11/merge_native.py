"""Merge both native map groups into one map and one archetype dictionary."""
from pathlib import Path
import sys,os,shutil,json,hashlib,zlib
import bpy
from mathutils import Vector
sys.path.insert(0,os.environ['BADINH_ADDONS'])
bpy.ops.preferences.addon_enable(module='Sollumz')
from szio.gta5 import AssetTarget,AssetFormat,AssetVersion,AssetMapTypes,AssetMapData,MapContentFlags,save_asset,try_load_asset
site=Path(os.environ['BADINH_SITE_OUT']);seam=Path(os.environ['BADINH_SEAM_OUT']);out=Path(os.environ['BADINH_COMBINED_OUT'])
out.mkdir(exist_ok=False)
target=(AssetTarget(AssetFormat.NATIVE,AssetVersion.GEN8),)
a=try_load_asset(site/'bd5_types.ytyp');b=try_load_asset(seam/'bd9_seam_types.ytyp')
ma=try_load_asset(site/'bd8_site_staging.ymap');mb=try_load_asset(seam/'bd9_seam_staging.ymap')
assert isinstance(a,AssetMapTypes) and isinstance(b,AssetMapTypes)
assert isinstance(ma,AssetMapData) and isinstance(mb,AssetMapData)
archetypes=list(a.archetypes)+list(b.archetypes);entities=list(ma.entities)+list(mb.entities)
assert len(archetypes)==len(entities)==109
assert all(e.parent_index==-1 for e in entities)
assert len({str(e.archetype_name) for e in entities})==109
lo=Vector(tuple(min(ma.entities_extents[0][k],mb.entities_extents[0][k]) for k in range(3)))
hi=Vector(tuple(max(ma.entities_extents[1][k],mb.entities_extents[1][k]) for k in range(3)))
pad=Vector((250,250,250))
save_asset(AssetMapTypes(name='bd11_types',archetypes=archetypes),target,out,'bd11_types')
save_asset(AssetMapData(name='bd11_site',content_flags=MapContentFlags.HAS_ENTITIES_HD,entities_extents=(lo,hi),streaming_extents=(lo-pad,hi+pad),entities=entities),target,out,'bd11_site')
ca=try_load_asset(out/'bd11_types.ytyp');cm=try_load_asset(out/'bd11_site.ymap')
assert len(ca.archetypes)==len(cm.entities)==109
for e,f in zip(entities,cm.entities):
    assert str(e.archetype_name)==str(f.archetype_name)
    assert (Vector(e.position)-Vector(f.position)).length<.02
    assert abs(e.rotation.dot(f.rotation))>.9999
for folder in (site,seam):
    for path in sorted(folder.iterdir()):
        if path.suffix not in ('.ydr','.ybn'):continue
        dst=out/path.name;assert not dst.exists();shutil.copyfile(path,dst)
assert len(list(out.glob('*.ydr')))==109 and len(list(out.glob('*.ybn')))==2
rows=[]
for p in sorted(out.iterdir()):
    raw=p.read_bytes();assert raw[:4]==b'RSC7',p.name
    d=zlib.decompressobj(-15);data=d.decompress(raw[16:])+d.flush();assert data and d.eof and not d.unused_data
    rows.append(dict(file=p.name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
assert len(rows)==113
site_report=json.loads((site.parent/'v08_site_report.json').read_text())
seam_report=json.loads((seam/'native_report.json').read_text())
assert min(min(t['size']) for t in site_report['textures'].values())>=128
assert site_report['standalone_collision_triangles']>0 and seam_report['standalone_collision_triangles']==18288
(out/'site_report.json').write_text(json.dumps(site_report,indent=2))
(out/'seam_report.json').write_text(json.dumps(seam_report,indent=2))
(out/'native_report.json').write_text(json.dumps(dict(status='V11_NATIVE_STAGING',runtime_tested=False,installable=False,drawables=109,standalone_ybn=2,texture_methods={k:v['method'] for k,v in site_report['textures'].items()},site_collision_triangles=site_report['standalone_collision_triangles'],seam_collision_triangles=18288,files=rows),indent=2))
print('V11 native merge verified: 109 YDR, 2 YBN, 1 YMAP, 1 YTYP',flush=True)
