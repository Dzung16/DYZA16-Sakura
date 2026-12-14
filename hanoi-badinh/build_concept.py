"""Ba Dinh V0.3: corrected imported shell + parametric public square concept.
This is a design preview, not a survey, final 1:1 model, native DLC or GTA placement."""
import bpy, math, json, zipfile, re
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parent; build=root/'build'
source=root/'input'/'LangBacHo.skp'
bpy.ops.wm.open_mainfile(filepath=str(build/'LangBac-Imported.blend'))
scene=bpy.context.scene
scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1.0
# Restore named textures from the original SKP container, not from the textureless GLB.
tex=build/'restored';tex.mkdir(exist_ok=True)
restored=[];missing=[]
with zipfile.ZipFile(source) as z:
    assert z.testzip() is None
    images={}
    for entry in z.namelist():
        parts=entry.split('/')
        if len(parts)==3 and parts[0]=='materials' and Path(parts[-1]).suffix.lower() in ('.jpg','.jpeg','.png','.bmp'):
            dest=tex/(str(len(images))+'_'+Path(parts[-1]).name)
            dest.write_bytes(z.read(entry))
            images[parts[1].casefold()]=dest
    for m in bpy.data.materials:
        p=images.get(m.name.casefold())
        if not p:
            missing.append(m.name);continue
        m.use_nodes=True
        nodes=m.node_tree.nodes; bs=next((n for n in nodes if n.type=='BSDF_PRINCIPLED'),None)
        if bs is None:continue
        im=bpy.data.images.load(str(p),check_existing=True);im.pack()
        t=nodes.new('ShaderNodeTexImage');t.image=im
        m.node_tree.links.new(t.outputs['Color'],bs.inputs['Base Color'])
        restored.append(m.name)
# Recenter and convert millimetre-size imported data to metres. Do not distort to fit a site.
meshes=[o for o in scene.objects if o.type=='MESH']
people=[o for o in meshes if '__people' in o.name.lower()]
for o in people:bpy.data.objects.remove(o,do_unlink=True)
meshes=[o for o in scene.objects if o.type=='MESH']
points=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
lo=Vector(tuple(min(v[i] for v in points) for i in range(3)))
hi=Vector(tuple(max(v[i] for v in points) for i in range(3)))
pivot=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,0))
# Original entrance is on +X based on front-facing people/door placement.
# Rotate +X to -Y, the positive square depth direction below is -Y.
from mathutils import Matrix
T=Matrix.Rotation(-math.pi/2,4,'Z') @ Matrix.Scale(.001,4) @ Matrix.Translation(-pivot)
world={o.name:o.matrix_world.copy() for o in meshes}
for o in meshes:
    o.parent=None
    o.matrix_world=T@world[o.name]
bpy.context.view_layer.update()
def bounds(obs):
    pts=[o.matrix_world@Vector(c) for o in obs for c in o.bound_box]
    return [min(v[i] for v in pts) for i in range(3)],[max(v[i] for v in pts) for i in range(3)]
a,b=bounds(meshes);dims=[b[i]-a[i] for i in range(3)]
# Official width and height are validation targets, not grounds for stretching a mesh.
reference={'width_m':41.2,'height_m':21.6,'lawn_length_m':367,'lawn_width_m':85,'grass_cells':210,'path_width_m':1.4,'flagpole_height_m':27}
# Preserve original scaled source; fit a separate preview envelope only via later measured rebuild.
coll=bpy.data.collections.new('01_SOURCE_METRE_CORRECTED');scene.collection.children.link(coll)
for o in meshes:
    for old in list(o.users_collection):old.objects.unlink(o)
    coll.objects.link(o)
# Model source +X entrance heuristic -> -Y. All site placements below are conceptual.
def material(name,color,rough=.8):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=rough
    return m
stone=material('BD_stone',(.49,.48,.45));paving=material('BD_paving',(.57,.58,.56));grass=material('BD_grass',(.11,.30,.075));green=material('BD_sign_green',(.38,.65,.51));red=material('BD_red',(.66,.025,.022));yellow=material('BD_yellow',(1,.77,.06));metal=material('BD_metal',(.65,.67,.65),.4);white=material('BD_lamp',(.91,.9,.8),.25);leaf=material('BD_leaf',(.075,.22,.07));trunk=material('BD_trunk',(.18,.10,.055))
def collection(name):
    c=bpy.data.collections.new(name);scene.collection.children.link(c);return c
ground=collection('02_SQUARE_PAVEMENT');lawns=collection('03_210_GRASS_PLOTS');side=collection('04_SIDE_STEPS_AND_SIGNS');decor=collection('05_PUBLIC_LANDSCAPE')
def move(o,c,mat):
    for x in list(o.users_collection):x.objects.unlink(o)
    c.objects.link(o)
    if mat:o.data.materials.append(mat)
    return o
def box(name,loc,size,mat,c):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.scale=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return move(o,c,mat)
def cyl(name,loc,r,h,mat,c,n=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n,radius=r,depth=h,location=loc);o=bpy.context.object;o.name=name
    return move(o,c,mat)
def ball(name,loc,scale,mat,c):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=loc);o=bpy.context.object;o.name=name;o.scale=scale
    return move(o,c,mat)
# Local draft site: longitudinal axis X, depth -Y. 367x85 lawn zone; placement not measured.
box('Public_paved_court',(0,-41,-.18),(367,52,.30),paving,ground)
box('Lawn_paths_base',(0,-109.5,-.18),(367,85,.30),paving,ground)
pitch=12.2;cell=10.8
for i in range(30):
    for j in range(7):
        x=(i-14.5)*pitch;y=-109.5+(j-3)*pitch
        box(f'Grass_{i+1:02}_{j+1:02}',(x,y,.015),(cell,cell,.055),grass,lawns)
# Approximate stepped seating either side (dimensions unverified).
for sign in (-1,1):
    x=sign*60
    for j in range(7):
        box(f'Side_{sign}_step_{j}',(x,-12+j*.72,.12+j*.12),(62,.74,.24),stone,side)
    box(f'Side_{sign}_green_sign',(x,-6.5,1.65),(62,.38,1.2),green,side)
    body='NƯỚC CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM MUÔN NĂM !' if sign<0 else 'CHỦ TỊCH HỒ CHÍ MINH SỐNG MÃI TRONG SỰ NGHIỆP CỦA CHÚNG TA !'
    curve=bpy.data.curves.new('Public_sign_text','FONT');curve.body=body;curve.align_x='CENTER';curve.align_y='CENTER';curve.size=.66;curve.extrude=.012
    # Blender default font may not support all Vietnamese glyphs; use Windows Arial when available.
    font=Path('C:/Windows/Fonts/arialbd.ttf')
    if font.is_file():curve.font=bpy.data.fonts.load(str(font))
    o=bpy.data.objects.new(f'Slogan_{sign}',curve);side.objects.link(o);o.location=(x,-6.71,1.65);o.rotation_euler=(math.pi/2,0,0);curve.materials.append(red)
    bpy.context.view_layer.update()
    if o.dimensions.x>60:o.scale.x*=60/o.dimensions.x
# Central flagpole and draft flag: public visible feature.
cyl('Flagpole',(0,-43,13.5),.13,27,metal,decor,20)
box('Flagpole_plinth',(0,-43,.12),(5,5,.24),stone,decor)
# Flag is static in V0.3, with correct five-point star mesh.
flagx=2.4;flagy=-43;flagz=25.4
box('Vietnam_flag',(flagx,flagy,flagz),(4.5,.045,3),red,decor)
vs=[(flagx,flagy-.03,flagz)]+[(flagx+(.86 if i%2==0 else .33)*math.sin(i*math.pi/5),flagy-.03,flagz+(.86 if i%2==0 else .33)*math.cos(i*math.pi/5)) for i in range(10)]
me=bpy.data.meshes.new('Flag_star');me.from_pydata(vs,[],[(0,1+(i+1)%10,1+i) for i in range(10)]);me.update();ob=bpy.data.objects.new('Vietnam_flag_star',me);decor.objects.link(ob);me.materials.append(yellow)
# Generic public multi-globe lamp and low-poly tree placeholders; count/spacing not surveyed.
for i,x in enumerate(range(-150,151,30)):
    for j,y in enumerate((-27,-65)):
        cyl(f'Lamp_{i}_{j}',(x,y,3),.11,6,metal,decor)
        ball(f'Lamp_center_{i}_{j}',(x,y,6.2),(.22,.22,.22),white,decor)
        for k in range(4):
            ang=k*math.pi/2;dx=.55*math.cos(ang);dy=.55*math.sin(ang)
            box(f'Lamp_arm_{i}_{j}_{k}',(x+dx/2,y+dy/2,5.8),(.58 if k%2==0 else .07,.58 if k%2 else .07,.07),metal,decor)
            ball(f'Lamp_globe_{i}_{j}_{k}',(x+dx,y+dy,5.95),(.22,.22,.22),white,decor)
for i in range(19):
    for sign in (-1,1):
        x=sign*(24+i*8);y=7
        cyl(f'Tree_trunk_{sign}_{i}',(x,y,1.7),.22,3.4,trunk,decor)
        ball(f'Tree_crown_{sign}_{i}',(x,y,4.6),(2.4,2.4,2.7),leaf,decor)
# Concept preview camera; no GTA coordinate assigned.
bpy.ops.object.camera_add(location=(65,-175,100));cam=bpy.context.object;cam.name='Concept_camera';cam.rotation_euler=(Vector((0,-55,0))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=410;scene.camera=cam
bpy.ops.object.light_add(type='SUN',location=(0,0,100));bpy.context.object.rotation_euler=(.5,-.5,-.5);bpy.context.object.data.energy=2.5
scene.world.color=(.4,.4,.4)
# CI-safe: save scene without invoking a GPU renderer on Windows headless.
# Draw a CPU-only SVG from evaluated scene geometry; no OpenGL, no render operator.
import html
from mathutils import Vector
scene.render.resolution_x=1500;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
bpy.ops.wm.save_as_mainfile(filepath=str(build/'BaDinh-V031-Concept.blend'))
print('BADINH BLEND SAVED',flush=True)
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
view=cam.matrix_world.inverted()
scale=1500/cam.data.ortho_scale
sun=Vector((-.4,-.65,1)).normalized()
polys=[]
for obj in scene.objects:
    if obj.type not in {'MESH','FONT','CURVE'}:continue
    ev=obj.evaluated_get(dg)
    me=ev.to_mesh()
    if not me:continue
    try:
        mw=ev.matrix_world
        normal_matrix=mw.to_3x3().inverted_safe().transposed()
        world=[mw@v.co for v in me.vertices]
        vv=[view@v for v in world]
        for p in me.polygons:
            if len(p.vertices)<3:continue
            mat=me.materials[p.material_index] if p.material_index<len(me.materials) else None
            rgb=tuple(mat.diffuse_color[:3]) if mat else (.55,.55,.55)
            if mat and mat.use_nodes:
                bs=next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
                if bs:rgb=tuple(bs.inputs['Base Color'].default_value[:3])
            n=normal_matrix@p.normal
            if n.length:n.normalize()
            shade=.55+.45*max(0,n.dot(sun))
            color='#'+''.join(f'{round(255*min(1,max(0,c*shade))**(1/2.2)):02x}' for c in rgb)
            pts=' '.join(f'{750+vv[i].x*scale:.1f},{450-vv[i].y*scale:.1f}' for i in p.vertices)
            depth=sum(vv[i].z for i in p.vertices)/len(p.vertices)
            polys.append((depth,f'<polygon points="{pts}" fill="{color}"/>'))
    finally:ev.to_mesh_clear()
assert polys,'Empty CPU preview'
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="900" viewBox="0 0 1500 900">','<rect width="1500" height="900" fill="#e2e8eb"/>']
svg.extend(p[1] for p in sorted(polys,key=lambda p:p[0]))
svg.append('<text x="30" y="35" font-family="sans-serif" font-size="20" fill="#1b2631">BA DINH V0.3.1 - CPU geometry preview (untextured)</text>')
svg.append('</svg>')
(build/'BaDinh-V031-Preview.svg').write_text('\n'.join(svg),encoding='utf-8')
print('BADINH CPU PREVIEW VERIFIED',len(polys),flush=True)
report={'preview_mode':'cpu_svg_geometry_untextured','gpu_render_performed':False,'source_unit_correction':.001,'source_dimensions_after_metre_correction_xyz':dims,'restored_materials':restored,'unmatched_materials':missing,'reference':reference,'grass_count':len(lawns.objects),'site_layout_status':'concept_not_surveyed','width_height_match_verified':False,'gta_placement':None,'native_export_performed':False,'game_tested':False,'notes':['Source building preserved without nonuniform stretching.','Lawn rectangle dimensions and count sourced; 30x7 arrangement inferred, not verified.','Steps, signage, flag cloth, lamps and trees provisional based on visual reference; no native collision or nighttime lights yet.']}
assert len(lawns.objects)==210
(build/'v03_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('BADINH V031 CONCEPT VERIFIED',flush=True)
