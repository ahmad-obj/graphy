"""Runs only inside an isolated Blender background session."""
import json, sys
from math import radians, sin, cos
from pathlib import Path
import bpy
from mathutils import Vector

root = Path(sys.argv[-1])
cfg = json.loads((root/'scene.json').read_text())
keys = json.loads((root/'keys.json').read_text())['tracks']
used = set()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.collection.children.link(bpy.data.collections.new('COL_Stage'))
collection = scene.collection.children['COL_Stage']
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 4 if cfg['quality']=='draft' else cfg.get('samples',128)
scene.cycles.use_denoising = True
scene.render.use_persistent_data = True
scene.render.fps = cfg['fps']
scene.frame_end = cfg['frames']
scene.render.resolution_x,scene.render.resolution_y = cfg['size']
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'AgX'
scene.world = bpy.data.worlds.new('World')
scene.world.color = (0.025,)*3

def add(name,data):
    obj = bpy.data.objects.new(name,data)
    collection.objects.link(obj)
    return obj

def val(value,i):
    if isinstance(value,str):
        used.add(value)
        return keys[value][i]
    return float(value)

def xyz(values,i):
    return Vector([val(x,i) for x in values])

def meshfile(name,path):
    # Geometry only. Never open material libraries or linked textures.
    verts,faces = [],[]
    for line in path.read_text().splitlines():
        parts = line.split('#')[0].split()
        if not parts:
            continue
        if parts[0]=='v':
            verts.append(tuple(map(float,parts[1:4])))
        elif parts[0]=='f':
            ids = [int(s.split('/')[0]) for s in parts[1:]]
            face = [j-1 if j>0 else len(verts)+j for j in ids]
            if len(face)<3 or any(j<0 or j>=len(verts) for j in face):
                raise ValueError('Invalid OBJ face')
            faces.append(face)
    if not faces:
        raise ValueError('OBJ requires faces')
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    if data.validate():
        raise ValueError('Repair OBJ geometry before staging')
    data.update()
    return add(name,data)

def material(obj,p):
    mat = bpy.data.materials.new(obj.name)
    mat.use_nodes = True
    tree = mat.node_tree
    shader = tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*p.get('color',[.5]*3),1)
    shader.inputs['Metallic'].default_value = p.get('metal',0)
    shader.inputs['Roughness'].default_value = p.get('rough',.32)
    obj.data.materials.append(mat)
    if 'reveal' in p:
        nodes = tree.nodes
        coord = nodes.new('ShaderNodeTexCoord')
        split = nodes.new('ShaderNodeSeparateXYZ')
        gate = nodes.new('ShaderNodeMath')
        gate.operation = 'LESS_THAN'
        mix = nodes.new('ShaderNodeMixShader')
        clear = nodes.new('ShaderNodeBsdfTransparent')
        output = nodes.get('Material Output')
        for n,x,y in [(coord,-1000,400),(split,-780,400),(gate,-560,400),(clear,-300,400),(mix,350,250),(output,600,250)]:
            n.location=(x,y)
        link = tree.links.new
        link(coord.outputs['Generated'],split.inputs[0])
        link(split.outputs[p.get('axis','X')],gate.inputs[0])
        link(gate.outputs[0],mix.inputs[0])
        link(clear.outputs[0],mix.inputs[1])
        link(shader.outputs[0],mix.inputs[2])
        link(mix.outputs[0],output.inputs[0])
        return gate.inputs[1]

def build(p):
    name = p['name']
    if 'obj' in p:
        obj = meshfile(name,root/p['meshfile'])
    elif p['shape']=='pivot':
        return add(name,None),None
    else:
        ops = bpy.ops.mesh
        {'box':ops.primitive_cube_add,'ball':ops.primitive_uv_sphere_add,
         'ring':ops.primitive_torus_add,'cylinder':ops.primitive_cylinder_add}[p['shape']]()
        obj = bpy.context.object
        obj.name = name
        for col in list(obj.users_collection):
            col.objects.unlink(obj)
        collection.objects.link(obj)
        if p['shape']!='box':
            for poly in obj.data.polygons:
                poly.use_smooth = len(poly.vertices)<=4
    if p.get('bevel'):
        mod = obj.modifiers.new('Edge','BEVEL')
        mod.width = p['bevel']
        mod.segments = 5
        mod.harden_normals = True
    return obj,material(obj,p)

parts = {}
for p in cfg['objects']:
    if p['name'] in parts:
        raise ValueError('Duplicate part name')
    obj,gate = build(p)
    if 'parent' in p:
        obj.parent = parts[p['parent']]
    parts[p['name']] = obj
    for i in range(scene.frame_end):
        obj.location = xyz(p.get('at',[0]*3),i)
        obj.rotation_euler = tuple(map(radians,xyz(p.get('rotate',[0]*3),i)))
        obj.scale = xyz(p.get('scale',[1]*3),i)
        for prop in ('location','rotation_euler','scale'):
            obj.keyframe_insert(data_path=prop,frame=i+1)
        if gate is not None:
            gate.default_value = val(p['reveal'],i)
            gate.keyframe_insert(data_path='default_value',frame=i+1)
if not any(o.type=='MESH' for o in parts.values()):
    raise ValueError('Add a mesh')
cam = scene.camera = add('Lens',bpy.data.cameras.new('Lens'))
c = cfg.get('camera',{})
for light in cfg['lights']:
    data = bpy.data.lights.new(light['name'],'AREA')
    lamp = add(light['name'],data)
    data.shape = 'RECTANGLE'
    data.size,data.size_y = light['size']
    data.color = light.get('color',[1]*3)
    for i in range(scene.frame_end):
        lamp.location = xyz(light['at'],i)
        lamp.rotation_euler = (xyz(light.get('aim',[0]*3),i)-lamp.location).to_track_quat('-Z','Y').to_euler()
        data.energy = val(light['power'],i)
        data.keyframe_insert(data_path='energy',frame=i+1)
        lamp.keyframe_insert(data_path='location',frame=i+1)
        lamp.keyframe_insert(data_path='rotation_euler',frame=i+1)
for i in range(scene.frame_end):
    a = radians(val(c.get('orbit',0),i))
    d = val(c.get('radius',7),i)
    target = xyz(c.get('aim',[0]*3),i)
    cam.location = target + Vector((d*sin(a),-d*cos(a),val(c.get('height',1),i)))
    cam.rotation_euler = (target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens = val(c.get('lens',50),i)
    cam.data.keyframe_insert(data_path='lens',frame=i+1)
    cam.keyframe_insert(data_path='location',frame=i+1)
    cam.keyframe_insert(data_path='rotation_euler',frame=i+1)
if set(keys)-used:
    raise ValueError(f'Unused tracks {set(keys)-used}')
scene.frame_set(1)
scene.render.filepath = '//frame####'
bpy.ops.wm.save_as_mainfile(filepath=str(root/'stage.blend'))
bpy.ops.render.render(animation=True)
