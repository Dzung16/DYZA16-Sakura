from pathlib import Path
import ast
p=Path(__file__).resolve().parent
f=p/'build_native.py'
s=f.read_text(encoding='utf-8')
def rep(a,b):
 global s
 assert s.count(a)==1,a[:100]
 s=s.replace(a,b)
rep("import sys,os,json,math,csv,shutil,runpy,hashlib,collections,zlib", "import sys,os,json,math,csv,shutil,runpy,hashlib,collections,zlib,faulthandler\nfaulthandler.enable()")
rep("bpy.ops.preferences.addon_enable(module='Sollumz')", "assert np.__version__=='1.26.4',('Unexpected Blender NumPy',np.__version__)\nbpy.ops.preferences.addon_enable(module='Sollumz')")
rep(" for i,p in enumerate(sorted((P/'ground_modules').glob('*.npz'))):", " batch=os.environ.get('BD12_BATCH','')\n modules=sorted((P/'ground_modules').glob('*.npz'));assert len(modules)==19\n for i,p in enumerate(modules):\n  if batch and i//4!=int(batch):continue\n  print('GROUND START',p.stem,flush=True)")
rep("  with export_context_scope(ExportContext(name,settings)):\n   bun=export_ydr(draw);assert bun.is_valid() and bun.main_asset.bounds is None;bun.save(OUT,T)\n  a=load(OUT/(name+'.ydr'),AssetDrawable);ntri=", "  if batch:\n   with export_context_scope(ExportContext(name,settings)):\n    bun=export_ydr(draw);assert bun.is_valid() and bun.main_asset.bounds is None;bun.save(OUT,T)\n  a=load(OUT/(name+'.ydr'),AssetDrawable);ntri=")
rep(" bpy.context.view_layer.update()\n with export_context_scope(ExportContext('bd12_ground_col',settings)):", " if batch:\n  assert len(rows)==min(4,19-int(batch)*4)\n  (P/('ground_batch_'+batch+'.json')).write_text(json.dumps(rows,indent=2))\n  return rows\n bpy.context.view_layer.update()\n with export_context_scope(ExportContext('bd12_ground_col',settings)):")
rep("  with np.load(P/'architecture_source'/(name+'.npz'),allow_pickle=False) as src:", "  print('ARCHITECTURE START',name,flush=True)\n  with np.load(P/'architecture_source'/(name+'.npz'),allow_pickle=False) as src:")
rep("if __name__=='__main__':\n report={};report['collision']=stock_collision();report['lod']=stock_lod();report['site']=ground()", "def main():\n stage=os.environ['BD12_STAGE']\n if stage in ('collision','lod'):\n  data=stock_collision() if stage=='collision' else stock_lod()\n  (P/(stage+'_stage.json')).write_text(json.dumps(data,indent=2));print('STAGE VERIFIED',stage,flush=True);return\n if stage=='ground':\n  assert os.environ.get('BD12_BATCH') in ('0','1','2','3','4')\n  ground();print('STAGE VERIFIED ground',flush=True);return\n assert stage=='site' and not os.environ.get('BD12_BATCH')\n assert all((P/('ground_batch_'+str(i)+'.json')).is_file() for i in range(5))\n report={k:json.loads((P/(k+'_stage.json')).read_text()) for k in ('collision','lod')};report['site']=ground()")
s+="\nif __name__=='__main__':main()\n"
rep("  me=bpy.data.meshes.new(name);me.from_pydata(v.tolist(),[],f.tolist());me.update();ob=bpy.data.objects.new(name,me);col.objects.link(ob)","  print('MESH START',name,len(v),len(f),flush=True)\n  me=bpy.data.meshes.new(name);me.from_pydata(v.tolist(),[],f.tolist())\n  assert not me.validate(verbose=False,clean_customdata=False),('Invalid mesh',name)\n  me.update();assert len(me.vertices)==len(v) and len(me.polygons)==len(f),name\n  ob=bpy.data.objects.new(name,me);col.objects.link(ob)\n  print('MESH VERIFIED',name,flush=True)")
rep("def ground():","def fill_corner_attributes(me,coords,smooth=False):\n # Do not retain any RNA layer/element pointer across CustomData reallocations.\n # Material indices and topology are finalized before entering this helper.\n coords=np.asarray(coords,dtype=np.float32)\n assert coords.shape==(len(me.vertices),2) and np.isfinite(coords).all()\n indices=np.empty(len(me.loops),dtype=np.int32)\n me.loops.foreach_get('vertex_index',indices)\n values=np.ascontiguousarray(coords[indices],dtype=np.float32).ravel()\n if smooth:\n  for poly in me.polygons:poly.use_smooth=True\n print('UV CREATE',me.name,flush=True)\n me.uv_layers.new(name='UVMap 0',do_init=False)\n me.color_attributes.new(name='Color 1',type='BYTE_COLOR',domain='CORNER')\n # Both layers now exist. Reacquire from the mesh after all allocations.\n uv=me.uv_layers['UVMap 0']\n assert len(uv.data)==len(me.loops)\n uv.data.foreach_set('uv',values)\n readback=np.empty_like(values);uv.data.foreach_get('uv',readback)\n assert np.allclose(readback,values,rtol=0,atol=1e-6),me.name\n del uv\n color=me.color_attributes['Color 1']\n assert len(color.data)==len(me.loops)\n color.data.foreach_set('color',np.ones(len(me.loops)*4,dtype=np.float32))\n del color\n me.update()\n print('UV COLOR VERIFIED',me.name,flush=True)\n\ndef ground():")
rep("  uv=ob.data.uv_layers.new(name='UVMap 0');ca=ob.data.color_attributes.new(name='Color 1',type='BYTE_COLOR',domain='CORNER')\n  xy=(v[:,:2]+np.array(origin)[:2]-A)@rot\n  for poly in ob.data.polygons:\n   poly.use_smooth=True;scale=2.\n   for li in poly.loop_indices:uv.data[li].uv=tuple(xy[ob.data.loops[li].vertex_index]/scale)\n  for x in ca.data:x.color=(1.,1.,1.,1.)","  xy=(v[:,:2]+np.array(origin)[:2]-A)@rot\n  fill_corner_attributes(ob.data,xy/2.,smooth=True)\n  print('GROUND ATTRIBUTES VERIFIED',name,flush=True)")
rep("  layer=ob.data.uv_layers.new(name='UVMap 0');colors=ob.data.color_attributes.new(name='Color 1',type='BYTE_COLOR',domain='CORNER')\n  for poly in ob.data.polygons:\n   for li in poly.loop_indices:\n    u0,v0=uvdata[ob.data.loops[li].vertex_index];layer.data[li].uv=(float(u0),1.-float(v0))\n  for c in colors.data:c.color=(1.,1.,1.,1.)","  coords=np.asarray(uvdata,dtype=np.float32).copy();coords[:,1]=1.-coords[:,1]\n  fill_corner_attributes(ob.data,coords)\n  print('ARCH ATTRIBUTES VERIFIED',name,flush=True)")
rep("export_plants(P,OUT,T,settings,col,material,mesh,load)","export_plants(P,OUT,T,settings,col,material,mesh,load,fill_corner_attributes)")
plant=p/'plant_export.py'
ps=plant.read_text(encoding='utf-8')
assert ps.count("        layer=ob.data.uv_layers.new(name='UVMap 0');ca=ob.data.color_attributes.new(name='Color 1',type='BYTE_COLOR',domain='CORNER')\n        for poly in ob.data.polygons:\n            for li in poly.loop_indices:layer.data[li].uv=tuple(uv[ob.data.loops[li].vertex_index])\n        for c in ca.data:c.color=(1.,1.,1.,1.)")==1
ps=ps.replace("        layer=ob.data.uv_layers.new(name='UVMap 0');ca=ob.data.color_attributes.new(name='Color 1',type='BYTE_COLOR',domain='CORNER')\n        for poly in ob.data.polygons:\n            for li in poly.loop_indices:layer.data[li].uv=tuple(uv[ob.data.loops[li].vertex_index])\n        for c in ca.data:c.color=(1.,1.,1.,1.)","        fill_corner_attributes(ob.data,uv)")
assert ps.count("def export_plants(P,OUT,T,settings,col,material,mesh,load):")==1
ps=ps.replace("def export_plants(P,OUT,T,settings,col,material,mesh,load):","def export_plants(P,OUT,T,settings,col,material,mesh,load,fill_corner_attributes):")
# Link both standalone YBNs to the HD site and verify the serialized hashes.
rep("content_flags=MapContentFlags.HAS_ENTITIES_HD,entities_extents=",
    "content_flags=MapContentFlags.HAS_ENTITIES_HD | MapContentFlags.HAS_PHYSICS,"
    "physics_dictionaries=['bd12_ground_col','bd12_arch_col'],entities_extents=")
rep(" for a,b in zip(mm.entities,ents):",
    " assert mm.content_flags & MapContentFlags.HAS_PHYSICS\n"
    " assert {hashkey(d) for d in mm.physics_dictionaries} == {hashkey('bd12_ground_col'),hashkey('bd12_arch_col')}\n"
    " for a,b in zip(mm.entities,ents):")

# The input archive is authenticated before this patch runs. Keep the mobile
# streams byte-identical. The packing interpreter can decode both codecs.
rep("  raw=(OUT/r['file']).read_bytes();assert raw[:4]==b'RSC7' and zlib.decompress(raw[16:],-15)",
    "  raw=(OUT/r['file']).read_bytes()\n"
    "  assert raw[:4] == b'RSC7'\n"
    "  if raw[16:20] == bytes.fromhex('28b52ffd'):\n"
    "   assert r['file'].endswith('.ymap') and raw == (P/'ymap'/r['file']).read_bytes()\n"
    "  else:\n"
    "   assert zlib.decompress(raw[16:],-15)")
packer = p / 'pack_dlc.py'
code = packer.read_text(encoding='utf-8')
check = "assert zlib.decompress(v[16:],-15)"
assert code.count(check) == 1
decoder = """
import zstandard

def verify_payload(blob):
    payload = blob[16:]
    if payload.startswith(bytes.fromhex('28b52ffd')):
        return zstandard.ZstdDecompressor().decompress(payload, max_output_size=128*1024*1024)
    return zlib.decompress(payload, -15)

"""
code = code.replace('def build(tree):', decoder + 'def build(tree):')
code = code.replace(check, "assert verify_payload(v)")
ast.parse(code)
packer.write_text(code, encoding='utf-8')
ast.parse(ps);ast.parse(s);plant.write_text(ps,encoding='utf-8')
ast.parse(s);f.write_text(s,encoding='utf-8')
print('V12 stage patch syntax verified')


# szio native DDS reload fails at the last mip of rectangular BGRA textures.
# Square each existing mip independently; preserve pixel values, alpha, UVs.
import json,struct
def square_plant_dds(root):
    root=Path(root); p=root/'plants'; mf=p/'materials.json'; defs=json.loads(mf.read_text())
    for name,d in defs.items():
        f=p/d['dds']; raw=f.read_bytes(); h=bytearray(raw[:128]); height,width,pitch,depth,mips=struct.unpack_from('<5I',h,12)
        assert h[:4]==b'DDS ' and struct.unpack_from('<I',h,88)[0]==32 and h[84:88]==b'\0'*4
        assert width>0 and height>0 and mips==max(width,height).bit_length()
        assert width&(width-1)==0 and height&(height-1)==0
        assert pitch==width*4 and depth==0
        size=max(width,height); off=128; chunks=[]
        for level in range(mips):
            w=max(1,width>>level); hh=max(1,height>>level); s=max(1,size>>level)
            data=raw[off:off+w*hh*4]; assert len(data)==w*hh*4; off+=len(data)
            if w==hh: chunks.append(data); continue
            rows=[]
            for y in range(s):
                row=data[(y*hh//s)*w*4:(y*hh//s+1)*w*4]
                rows.append(b''.join(row[(x*w//s)*4:(x*w//s+1)*4] for x in range(s)))
            chunks.append(b''.join(rows))
        assert off==len(raw),name
        if width!=height:
            struct.pack_into('<III',h,12,size,size,size*4)
            result=bytes(h)+b''.join(chunks)
            assert len(result)==128+sum(max(1,size>>i)**2*4 for i in range(mips))
            f.write_bytes(result);d['dds_size']=[size,size]
            print('PLANT DDS SQUARE',name,width,height,'->',size,size,'mips',mips,flush=True)
    mf.write_text(json.dumps(defs,indent=2))
square_plant_dds(p)
print('PLANT DDS MIP PREFLIGHT VERIFIED',flush=True)
