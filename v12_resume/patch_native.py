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
ast.parse(s);f.write_text(s,encoding='utf-8')
print('V12 stage patch syntax verified')
