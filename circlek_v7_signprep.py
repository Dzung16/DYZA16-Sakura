"""V7 exact-sign preparation, read-only. Run after V6 source extraction."""
import os,sys,json,hashlib,pathlib,traceback,re,html
import addon_utils
import numpy as np
root=pathlib.Path.cwd()
sys.path.insert(0,os.environ['CK_ADDONS'])
addon_utils.enable('Sollumz',default_set=True,handle_error=lambda *args:traceback.print_exc())
from Sollumz import dependencies
if not dependencies.IS_SZIO_NATIVE_AVAILABLE: raise RuntimeError('native backend unavailable')
from szio.gta5 import try_load_asset,AssetDrawable
out=root/'build'/'signprep';out.mkdir(parents=True,exist_ok=True)
regions=json.loads((root/'audit_input/regions.json').read_text())
report={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def components(pos,idx):
    # Weld only for component discovery; never edit original vertex buffers.
    _,inv=np.unique(np.rint(pos*10000).astype(np.int64),axis=0,return_inverse=True)
    parent=list(range(int(inv.max())+1))
    def find(x):
        while parent[x]!=x:
            parent[x]=parent[parent[x]];x=parent[x]
        return x
    for a,b,c in inv[idx]:
        a,b,c=map(int,(a,b,c))
        parent[find(b)]=find(a);parent[find(c)]=find(a)
    groups={}
    for fi,v in enumerate(inv[idx[:,0]]):groups.setdefault(find(int(v)),[]).append(fi)
    return sorted(groups.values(),key=len,reverse=True)
def obj(path,pos,uv,norm,idx):
    with path.open('w',encoding='utf8') as f:
        f.write('# model local; OBJ V flipped for standard viewer\n')
        for p in pos:f.write('v %.8f %.8f %.8f\n'%tuple(p))
        for u,v in uv:f.write('vt %.8f %.8f\n'%(u,1-v))
        for n in norm:f.write('vn %.8f %.8f %.8f\n'%tuple(n))
        for a,b,c in idx+1:f.write('f '+' '.join('%d/%d/%d'%(i,i,i) for i in (a,b,c))+'\n')
def uvsvg(path,uv,idx,target,orientation):
    w,h=target['size'];scale=min(1,1200/max(w,h))
    px=uv.copy();px[:,0]*=w;px[:,1]=(px[:,1] if orientation=='native_v' else 1-px[:,1])*h
    with path.open('w',encoding='utf8') as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w*scale:.0f}" height="{h*scale:.0f}" viewBox="0 0 {w} {h}"><rect width="{w}" height="{h}" fill="#171a20"/>')
        for x0,y0,x1,y1 in target['regions']:f.write(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="#f59e0b" fill-opacity=".15" stroke="#f59e0b" stroke-width="2"/>')
        for tri in px[idx]:
            if np.any(tri.max(axis=0)<0) or np.any(tri.min(axis=0)>[w,h]):continue
            points=' '.join(f'{x:.3f},{y:.3f}' for x,y in tri)
            f.write(f'<polygon points="{points}" fill="none" stroke="#e5e7eb" stroke-opacity=".45" stroke-width=".65"/>')
        f.write('</svg>')
for file,targets in regions.items():
    src=root/'audit_input'/file
    a=try_load_asset(src)
    if not isinstance(a,AssetDrawable):raise RuntimeError(file)
    d=out/src.stem;d.mkdir(exist_ok=True)
    row={'source_sha256':sha(src),'lods':{},'textures':{},'geometries':[]}
    for name,t in a.shader_group.embedded_textures.items():
        key=str(name);safe=re.sub(r'[^A-Za-z0-9_.-]','_',key)
        info={'width':t.width,'height':t.height,'embedded':True}
        if t.data:
            b=t.data.read_bytes()
            if b[:4]==b'DDS ':
                p=d/(safe+'.dds');p.write_bytes(b);info['dds']=p.name
        row['textures'][key]=info
    for lod,models in a.models.items():
        row['lods'][lod.name]=len(models)
        for mi,m in enumerate(models):
            for gi,g in enumerate(m.geometries):
                shader=a.shader_group.shaders[g.shader_index]
                tex=[p.value for p in shader.parameters if isinstance(p.value,str)]
                matches=[t for t in targets if t['texture'].lower() in [s.lower() for s in tex]]
                vb=g.vertex_buffer;idx=np.asarray(g.index_buffer,dtype=np.int64).reshape(-1,3)
                if not matches or not len(idx) or not {'Position','Normal','TexCoord0'}<=set(vb.dtype.names or ()):continue
                pos=np.asarray(vb['Position'],dtype=float);uv=np.asarray(vb['TexCoord0'],dtype=float);norm=np.asarray(vb['Normal'],dtype=float)
                assert idx.min()>=0 and idx.max()<len(vb) and np.isfinite(pos).all() and np.isfinite(uv).all()
                stem=f'{lod.name}_{mi}_{gi}'
                obj(d/(stem+'.obj'),pos,uv,norm,idx)
                tri=pos[idx];area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2
                cs=components(pos,idx)
                cr=[]
                for ids in cs:
                    used=np.unique(idx[ids]);p=pos[used]
                    cr.append({'faces':ids,'bounds':[p.min(0).tolist(),p.max(0).tolist()],'area':float(area[ids].sum())})
                item={'lod':lod.name,'model':mi,'geometry':gi,'shader_index':g.shader_index,'shader':shader.preset_filename,'textures':tex,'triangle_count':len(idx),'vertex_count':len(vb),'obj':stem+'.obj','components':cr,'regions':[]}
                for target in matches:
                    w,h=target['size'];texname=target['texture']
                    for orient in ('native_v','flipped_v'):
                        px=uv.copy();px[:,0]*=w;px[:,1]=(px[:,1] if orient=='native_v' else 1-px[:,1])*h
                        uvsvg(d/(stem+'_'+texname+'_'+orient+'.svg'),uv,idx,target,orient)
                        points=px[idx];lo=points.min(1);hi=points.max(1)
                        for ri,(x0,y0,x1,y1) in enumerate(target['regions']):
                            full=(lo[:,0]>=x0-1)&(hi[:,0]<=x1+1)&(lo[:,1]>=y0-1)&(hi[:,1]<=y1+1)
                            bbox=(hi[:,0]>=x0)&(lo[:,0]<=x1)&(hi[:,1]>=y0)&(lo[:,1]<=y1)
                            if not bbox.any():continue
                            item['regions'].append({'texture':texname,'region':ri,'orientation':orient,'fully_inside_face_ids':np.flatnonzero(full).tolist(),'bbox_overlap_only_face_ids':np.flatnonzero(bbox&~full).tolist(),'inside_area':float(area[full].sum()),'bbox_overlap_is_not_exact_intersection':True})
                row['geometries'].append(item)
    report[file]=row
(out/'signprep_report.json').write_text(json.dumps({'status':'read_only_no_mesh_replacement','models':report},indent=2),encoding='utf8')
(out/'README.txt').write_text('V7 sign preparation. Full model-local UV meshes, connected components, exact face IDs and candidate UV plots. No YDR modifications, no YMAP, no game-ready DLC. External textures may be absent. Bounding-box overlap is only a candidate, not exact triangle intersection.',encoding='utf8')
assert len(report)==3 and all(r['geometries'] for r in report.values())
print('V7 exact sign preparation completed:',len(report),'drawables')
