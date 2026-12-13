"""V8 in-place sign-panel replacement. Requires original V7-audited assets."""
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

from dataclasses import replace
from szio.gta5 import AssetFormat, AssetVersion, AssetTarget, SaveOptions, save_asset
out=root/'build'/'v8';out.mkdir(parents=True,exist_ok=True)
# (geometry, source triangle count, component triangle counts, expected UV box)
plans={
 'hw1_18_build01.ydr':('fd7ccbb3317ffeba924d35e21676517053309c8def8b78ad86f3e49f15d26035',10,494,[122,122,122,42,42],(.50718689,.51174927,.99406433,.75854492)),
 'sc1_12_build.ydr':('5691adbc5d7bd75062ee601dbbbb38a04b9417ba47b40866933c54ca0a377356',6,1486,[590,590],(.21318,.60930,.66887,.80046)),
}
def panel(vb,ix,faces,uvbox):
    ids=np.unique(ix[faces]);p=np.asarray(vb['Position'][ids],dtype=float)
    lo=p.min(0);hi=p.max(0);h=int(np.argmax((hi-lo)[:2]));d=1-h
    tri=np.asarray(vb['Position'][ix[faces]],dtype=float)
    cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    sign=1 if cross[:,d].sum()>0 else -1
    assert abs(cross[:,d].sum())>0.1
    assert hi[2]-lo[2]>.2 and hi[h]-lo[h]>.2 and hi[d]-lo[d]<.25
    # right direction when facing the original outward surface.
    n=np.zeros(3);n[d]=sign
    right=np.cross([0.,0.,1.],n)
    # front plane within original bounds; no offset prop or YMAP
    mid=(lo+hi)/2;mid[d]=hi[d] if sign>0 else lo[d]
    w=(hi[h]-lo[h])/2;ht=(hi[2]-lo[2])/2
    up=np.array([0.,0.,1.])
    corners=np.array([mid-right*w-up*ht,mid+right*w-up*ht,mid+right*w+up*ht,mid-right*w+up*ht])
    u0,v0,u1,v1=uvbox
    # UV inset limits atlas bleed; native V increases downward.
    u0+=.001;u1-=.001;v0+=.001;v1-=.001
    uv=np.array([[u0,v1],[u1,v1],[u1,v0],[u0,v0]])
    candidates=np.asarray(vb['Normal'][ids],dtype=float)@n
    pool=ids[candidates>.8]
    assert len(pool)>0
    srcpos=np.asarray(vb['Position'][pool],dtype=float)
    best=pool[np.argmin(np.linalg.norm(srcpos[None,:,:]-corners[:,None,:],axis=2),axis=1)]
    new=vb[best].copy()
    new['Position']=corners;new['Normal']=n;new['TexCoord0']=uv
    if 'Tangent' in vb.dtype.names:
        new['Tangent'][:,:3]=right
        if new['Tangent'].shape[1]==4:new['Tangent'][:,3]=-1
    ti=np.array([[0,1,2],[0,2,3]],dtype=np.int64)
    assert np.dot(np.cross(corners[1]-corners[0],corners[2]-corners[0]),n)>0
    assert np.all(corners>=lo-1e-6) and np.all(corners<=hi+1e-6)
    return new,ti,{'bounds':[lo.tolist(),hi.tolist()],'normal':n.tolist(),'uv':uv.tolist(),'faces_removed':len(faces),'faces_added':2}
report={}
for file,(digest,gi,count,expected,uvbox) in plans.items():
    src=root/'audit_input'/file
    assert sha(src)==digest, 'source hash mismatch '+file
    a=try_load_asset(src);assert isinstance(a,AssetDrawable)
    lod=next(k for k in a.models if k.name=='HIGH')
    m=a.models[lod][0];g=m.geometries[gi];vb=g.vertex_buffer
    ix=np.asarray(g.index_buffer,dtype=np.int64).reshape(-1,3)
    assert len(ix)==count and {'Position','Normal','TexCoord0'}<=set(vb.dtype.names)
    cs=components(np.asarray(vb['Position'],dtype=float),ix)
    assert [len(c) for c in cs[:len(expected)]]==expected
    keep=np.ones(len(ix),dtype=bool);vparts=[vb];iparts=[];details=[]
    offset=len(vb)
    for c in cs[:len(expected)]:
        v,t,detail=panel(vb,ix,c,uvbox)
        keep[c]=False;vparts.append(v);iparts.append(t+offset);offset+=len(v)
        details.append(detail)
    allv=np.concatenate(vparts);alli=np.concatenate([ix[keep],*iparts])
    used,inv=np.unique(alli,return_inverse=True);newv=allv[used];newi=inv.reshape(-1)
    assert newi.max()<len(newv) and newi.max()<=65535
    assert np.array_equal(newv[newi[:3*int(keep.sum())]],vb[ix[keep].reshape(-1)]), 'untargeted faces changed'
    ng=replace(g,vertex_buffer=newv,index_buffer=newi.astype(g.index_buffer.dtype))
    geoms=list(m.geometries);geoms[gi]=ng
    a.models[lod][0]=replace(m,geometries=geoms)
    dest=out/'ydr';dest.mkdir(exist_ok=True)
    save_asset(a,(AssetTarget(AssetFormat.NATIVE,AssetVersion.GEN8),),dest,src.stem,SaveOptions(gen8_directory=dest,gen9_directory=dest))
    outputs=list(dest.rglob(src.name))
    assert len(outputs)==1 and outputs[0].stat().st_size>0
    check=try_load_asset(outputs[0]);assert isinstance(check,AssetDrawable)
    clod=next(k for k in check.models if k.name=='HIGH');cg=check.models[clod][0].geometries[gi]
    assert len(cg.index_buffer)==len(newi)
    report[file]={'source_sha256':digest,'output_sha256':sha(outputs[0]),'geometry':gi,'before_triangles':count,'after_triangles':len(newi)//3,'unchanged_triangles':int(keep.sum()),'panels':details}
    print('REPLACED',file,len(details),'panels',count,'->',len(newi)//3)
(out/'v8_report.json').write_text(json.dumps({'status':'native_replacements_test_only','models':report,'untouched':['hw1_07_vw_muzak_001.ydr'],'note':'Not a DLC; test replacements only. Verify original material and orientation in game.'},indent=2),encoding='utf8')
assert len(report)==2
print('V8 native sign replacement completed: 7 panels')
