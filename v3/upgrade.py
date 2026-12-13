"""V3 upgrade applied to the checksum-verified original V2 source in CI."""
from pathlib import Path
import math, json, ast

def edit(path, substitutions, tail=""):
    p=Path(path)
    s=p.read_text(encoding="utf-8-sig")
    for old,new in substitutions:
        if s.count(old)!=1: raise RuntimeError("Unexpected source in "+path+": "+old[:90])
        s=s.replace(old,new,1)
    s+=tail
    if p.suffix==".py": ast.parse(s)
    p.write_text(s,encoding="utf-8")

# Experimental placement at Legion Square. All world coordinates are editable.
cx,cy,cz=195.2,-933.8,29.7
theta=math.radians(160)
dx,dy=math.sin(theta),math.cos(theta)
nx,ny=-dy,dx
points=[]
for i in range(6):
    t=(i-2.5)*8.5
    for side in (-1,1):
        x=round(cx+t*dx+side*6.8*nx,3)
        y=round(cy+t*dy+side*6.8*ny,3)
        points.append((x,y,cz,round((i*47+side*35)%360,2)))
layout={"name":"dyza16sakura_avenue","center":[cx,cy,cz],"trees":points,"terrain_verified":False}
Path("tools/avenue_layout.json").write_text(json.dumps(layout,indent=2),encoding="utf-8")

map_tail=r'''
# V3: build a real native map, not a renamed XML.
from szio.gta5 import AssetMapData, Entity, EntityFlags, EntityLodLevel, EntityPriorityLevel, MapContentFlags, save_asset, try_load_asset
from mathutils import Quaternion
layout=json.loads((root/'tools/avenue_layout.json').read_text())
map_name=layout['name']
entities=[]
for i,(x,y,z,heading) in enumerate(layout['trees']):
    for j,model in enumerate(('dyzasakura','dyzasakuraground')):
        rot=Quaternion((0,0,1),math.radians(-heading))
        entities.append(Entity(archetype_name=model,position=Vector((x,y,z+(0.015 if j else 0))),rotation=rot,scale_xy=1.0,scale_z=1.0,
            flags=EntityFlags.IS_STATIC|EntityFlags.DISABLE_EMBEDDED_COLLISIONS,guid=16030000+i*2+j,parent_index=-1,
            lod_dist=160.0 if j==0 else 45.0,child_lod_dist=0.0,lod_level=EntityLodLevel.ORPHANHD,
            priority_level=EntityPriorityLevel.REQUIRED,num_children=0,ambient_occlusion_multiplier=255,artificial_ambient_occlusion=255,tint_value=0,extensions=[]))
lo=Vector((min(e.position.x for e in entities)-4.2,min(e.position.y for e in entities)-4.2,min(e.position.z for e in entities)-.1))
hi=Vector((max(e.position.x for e in entities)+4.2,max(e.position.y for e in entities)+4.2,max(e.position.z for e in entities)+7.7))
pad=Vector((180,180,180))
asset=AssetMapData(name=map_name,content_flags=MapContentFlags.HAS_ENTITIES_HD,entities_extents=(lo,hi),streaming_extents=(lo-pad,hi+pad),entities=entities)
save_asset(asset,targets,out,map_name)
mp=out/(map_name+'.ymap')
b=mp.read_bytes()
assert b[:4]==b'RSC7' and len(b)>16
d=zlib.decompressobj(-15);d.decompress(b[16:]);d.flush()
assert d.eof and not d.unused_data and not d.unconsumed_tail
loaded=try_load_asset(mp)
assert isinstance(loaded,AssetMapData) and len(loaded.entities)==len(entities)
for actual,expected in zip(loaded.entities,entities):
    assert (Vector(actual.position)-Vector(expected.position)).length<0.02
    assert abs(actual.scale_xy-expected.scale_xy)<0.01
(out/'map_report.json').write_text(json.dumps(dict(layout,entity_count=len(entities),native_roundtrip=True,game_tested=False),indent=2))
print('V3 YMAP native roundtrip verified:',len(entities),'entities')
'''
edit("tools/export_native.py",[],map_tail)
edit("tools/pack_story.py",[
("name='dyza16sakura';device=", "p=native/'dyza16sakura_avenue.ymap';assert p.read_bytes()[:4]==b'RSC7';shutil.copy2(p,stream/p.name)\nname='dyza16sakura';device="),
("assert set(inner)=={n+'.ydr' for n in names};", "assert set(inner)=={n+'.ydr' for n in names}|{'dyza16sakura_avenue.ymap'};")
])
# Keep the effects independent of script-visible handles for map-owned static trees.
cs_points=",\n        ".join("new Vector3("+",".join(str(v)+"f" for v in p[:3])+")" for p in points)
edit("scripts/Dyza16Sakura.3.cs",[
("readonly bool useFixedZone, nearTrees;", "readonly bool useFixedZone, nearTrees, mapEffects;\n    bool inMapZone;\n    readonly Vector3[] avenueTrees = {\n        "+cs_points+"\n    };"),
('nearTrees=ini.GetValue("Zone","NearTrees",true);','nearTrees=ini.GetValue("Zone","NearTrees",true);\n        mapEffects=ini.GetValue("Map","Enabled",true);'),
("if(!fixedZone && nearTrees){", """bool mapped=false;
            if(!fixedZone && mapEffects){
                float best=35f; Vector3 chosen=Vector3.Zero;
                foreach(Vector3 tree in avenueTrees){
                    float d=LengthXY(pos-tree);
                    if(d<best && Math.Abs(pos.Z-tree.Z)<12f){best=d;chosen=tree;}
                }
                mapped=best<35f;
                if(mapped){
                    if(!inMapZone || LengthXY(pos-center)>radius*1.5f) initialized=false;
                    center=new Vector3(pos.X,pos.Y,chosen.Z);
                }
            }
            if(inMapZone && !mapped){initialized=false;nextScan=0;treeFound=false;}
            inMapZone=mapped;
            if(mapped) { /* Map petals keep their world coordinates while driving. */ }
            else if(!fixedZone && nearTrees){""")
])
edit("scripts/Dyza16Sakura.ini", [("MaxPetals=36","MaxPetals=48")], "\n[Map]\nEnabled=true\n")
print("V3 source upgrade ready: 12 trees, 12 ground clusters, map-aware petals.")
