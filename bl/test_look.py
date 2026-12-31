import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Euler
import core as C, cast as K

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col = C.new_collection('test')
# ground
gm = C.mat('snow', '#e9edf8', 0.9, bump=(22, 0.25))
g = C.add('ground', C.make_grid_mesh('ground', 30, 30, 70, lambda x, y: 0.08*math.sin(x*0.7)*math.cos(y*0.6)), scale=(1,1,1), material=gm, coll=col)
# models
g1 = K.make_grandma('g1', col, (-1.4, 0, 0), coat='#c92f8a', scarf='#e85a8a', mitten='#f7d9e6', glasses=True)
g2 = K.make_grandma('g2', col, (-0.1, 0.1, 0), coat='#2f8fa8', scarf='#3f7fd0', mitten='#8fd8e8')
g3 = K.make_grandma('g3', col, (1.2, 0.0, 0), coat='#d13a52', scarf='#4f8fd8', mitten='#f7d9d0')
s = K.make_styopa(col, (2.6, -0.3, 0), rotz=-0.3)
p = K.make_pigeon('p1', col, (-0.1, -1.2, 3.0), color=0, letter=True)
p2 = K.make_pigeon('p2', col, (0.6, -1.0, 3.3), color=1, scale=1.3)
K.flap(p, 1.0); K.flap(p2, 0.3)
# lights
sd = bpy.data.lights.new('sun', 'SUN'); sd.energy = 3.0; sd.color = C.hx('#ffc48a')[:3]; sd.angle = math.radians(12)
so = bpy.data.objects.new('sun', sd); col.objects.link(so); so.rotation_euler = Euler((math.radians(55), 0, math.radians(35)))
ad = bpy.data.lights.new('rim', 'SUN'); ad.energy = 1.2; ad.color = C.hx('#7f9cff')[:3]; ad.angle = math.radians(30)
ao = bpy.data.objects.new('rim', ad); col.objects.link(ao); ao.rotation_euler = Euler((math.radians(60), 0, math.radians(-150)))
# world
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = C.hx('#8f7fc0'); bg.inputs['Strength'].default_value = 0.8
# camera
cd = bpy.data.cameras.new('cam'); cd.lens = 35
cam = bpy.data.objects.new('cam', cd); col.objects.link(cam); sc.camera = cam
cam.location = (0.3, -7.2, 1.9); cam.rotation_euler = C.look_rot(cam.location, (0.3, 0, 1.55))
# render settings
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 12; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.render.resolution_x = 405; sc.render.resolution_y = 720
try:
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
except Exception as e:
    print('VT', e)
print('looks', [l.name for l in bpy.types.ColorManagedViewSettings.bl_rna.properties['look'].enum_items][:20])
sc.render.filepath = '/tmp/btest/look1.png'
t = time.time(); bpy.ops.render.render(write_still=True); print('RENDER_TIME', time.time() - t)
