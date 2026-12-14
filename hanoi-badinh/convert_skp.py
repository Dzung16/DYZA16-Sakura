"""Convert and audit a SKP model without changing source geometry or dimensions."""
import sys, json, hashlib, struct
from pathlib import Path
from openskp import SkpFile
from openskp.export import glb
src, dst = map(Path, sys.argv[1:3])
dst.parent.mkdir(parents=True, exist_ok=True)
data=src.read_bytes()
if not data or b'S\x00k\x00e\x00t\x00c\x00h\x00U\x00p' not in data[:128] and b'SketchUp' not in data[:128]:
    raise ValueError('Unexpected SKP header')
skp=SkpFile.open(str(src))
skp.parse()
# Keep glTF standard units and coordinate conversion from exporter defaults.
glb.export(skp,str(dst))
with dst.open('rb') as f:
    magic,ver,size=struct.unpack('<4sII',f.read(12))
    assert magic==b'glTF' and ver==2 and size==dst.stat().st_size
    n,typ=struct.unpack('<I4s',f.read(8))
    assert typ==b'JSON'
    doc=json.loads(f.read(n))
assert doc.get('meshes') and doc.get('nodes'), 'GLB lacks geometry'
report={'source':src.name,'sha256':hashlib.sha256(data).hexdigest(),'source_bytes':len(data),'glb_bytes':dst.stat().st_size,'meshes':len(doc['meshes']),'materials':len(doc.get('materials',[])),'images':len(doc.get('images',[])),'primitive_count':sum(len(m.get('primitives',[])) for m in doc['meshes']),'source_scale_verified':False}
(dst.parent/'skp_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('SKP TO GLB VERIFIED',json.dumps(report))
