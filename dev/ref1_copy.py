"""Layout-faithful recreation of reference frame ref1 (four seated grannies on the bench in front of the blue izba).
Usage: blender-headless -b --python dev/ref1_copy.py -- --out /tmp/pv/ref1.jpg [--size 576x1024] [--samples 24]
All key elements are placed by un-projecting measured pixel positions of the reference frame through the camera.
Style: bright toy look, pink-lilac gradient sky, thin dark ink outlines on characters, pink haze on far firs,
warm window glow with halos, snow ground with soft violet shadows."""
import sys, os, math, random, argparse, time
_T0 = time.time()
def log(m): print('[T %6.1fs] %s' % (time.time() - _T0, m), flush=True)
log('start')
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.join(os.path.dirname(HERE), 'bl'); sys.path.insert(0, BL)
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--out', default='/tmp/pv/ref1_copy.jpg')
ap.add_argument('--size', default='576x1024')
ap.add_argument('--samples', type=int, default=24)
ap.add_argument('--style', action='store_true')
args = ap.parse_args(argv)

import bpy
from mathutils import Vector, Euler
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
import core as C, sets as S, cast as K
from core import add as _add_core, empty, mat, tex_mat, hx, torus_mesh, cone_mesh, prism_mesh, make_grid_mesh
from sets import icicles
from cast import make_grandma, make_grandma_seated, pose_grandma

def add(name, kind, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), **kw):
    """Wrapper: this scene specifies box extents as HALF sizes (core box_mesh spans -0.5..0.5)."""
    if kind == 'box':
        scale = tuple(s * 2.0 for s in scale)
    return _add_core(name, kind, loc, rot, scale, **kw)

W, H = [int(x) for x in args.size.split('x')]
sc.render.engine = 'CYCLES'; sc.cycles.samples = args.samples; sc.cycles.use_denoising = True; sc.render.use_persistent_data = False
sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1; sc.cycles.transparent_max_bounces = 4; sc.cycles.volume_bounces = 0; sc.cycles.transmission_bounces = 1
try:
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.04
except Exception:
    pass
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 94
sc.render.filepath = args.out
try:
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
except Exception:
    pass
sc.view_settings.exposure = 0.45

# ------------------------------------------------------------------ camera + reference projection helpers (576x1024)
REF_W, REF_H = 576.0, 1024.0
LENS = 35.0; PITCH = math.radians(5.96); CAM_LOC = Vector((0.0, -11.6, 1.6))
cd = bpy.data.cameras.new('cam'); cd.lens = LENS; cd.sensor_width = 36.0; cd.sensor_fit = 'AUTO'; cd.clip_end = 300
cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = CAM_LOC; cam.rotation_euler = Euler((math.pi / 2 - PITCH, 0, 0))
_F = REF_H * LENS / 36.0
def unp(px, py, y):
    u = (px - REF_W / 2) / _F; v = (REF_H / 2 - py) / _F
    d = (u, v * math.sin(PITCH) + math.cos(PITCH), v * math.cos(PITCH) - math.sin(PITCH))
    t = (y - CAM_LOC.y) / d[1]
    return Vector((CAM_LOC.x + t * d[0], y, CAM_LOC.z + t * d[2]))
def prj(x, y, z):
    dx = x - CAM_LOC.x; dy = y - CAM_LOC.y; dz = z - CAM_LOC.z
    fwd = dy * math.cos(PITCH) - dz * math.sin(PITCH)
    upv = dy * math.sin(PITCH) + dz * math.cos(PITCH)
    return (REF_W / 2 + _F * dx / max(fwd, 0.01), REF_H / 2 - _F * upv / max(fwd, 0.01))

# ------------------------------------------------------------------ world: mauve-lilac gradient sky (camera-bright, softer for lighting)
wd = bpy.data.worlds.new('W'); sc.world = wd; wd.use_nodes = True
nt = wd.node_tree
out_w = [n for n in nt.nodes if n.type == 'OUTPUT_WORLD'][0]
bg_cam = nt.nodes.new('ShaderNodeBackground'); bg_lit = nt.nodes.new('ShaderNodeBackground')
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange')
ramp = nt.nodes.new('ShaderNodeValToRGB')
nt.links.new(tc.outputs['Generated'], sep.inputs['Vector']); nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 0.30; nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
cr = ramp.color_ramp; cr.elements[0].position = 0.0; cr.elements[0].color = hx('#dca6c8')
cr.elements[1].position = 1.0; cr.elements[1].color = hx('#a98cc9')
e = cr.elements.new(0.5); e.color = hx('#c698c3')
nt.links.new(ramp.outputs['Color'], bg_cam.inputs['Color']); bg_cam.inputs['Strength'].default_value = 1.62
bg_lit.inputs['Color'].default_value = hx('#c7a4d4'); bg_lit.inputs['Strength'].default_value = 0.72
lp = nt.nodes.new('ShaderNodeLightPath'); mixw = nt.nodes.new('ShaderNodeMixShader')
nt.links.new(lp.outputs['Is Camera Ray'], mixw.inputs['Fac'])
nt.links.new(bg_lit.outputs['Background'], mixw.inputs[1]); nt.links.new(bg_cam.outputs['Background'], mixw.inputs[2])
nt.links.new(mixw.outputs['Shader'], out_w.inputs['Surface'])

# ------------------------------------------------------------------ lights (warm key from upper-left-front, violet sky fill, warm window spill)
def sun(name, direction, energy, color, angle_deg=6.0, shadow=True):
    ld = bpy.data.lights.new(name, 'SUN'); ld.energy = energy; ld.color = hx(color)[:3]; ld.angle = math.radians(angle_deg); ld.use_shadow = shadow
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o)
    o.rotation_euler = Vector(direction).normalized().to_track_quat('-Z', 'Y').to_euler()
    return o
sun('key', (0.56, 0.28, -0.76), 5.9, '#fff0d2', 4.2, True)        # warm key: shadows fall to the right-back
sun('fill', (-0.22, 0.80, -0.50), 0.40, '#ffd6cc', 28.0, False)    # soft warm front fill
sun('cool', (-0.45, 0.35, -0.80), 0.20, '#b6a4ff', 36.0, False)    # violet sky fill

def point_light(name, loc, energy, color, radius=0.4):
    ld = bpy.data.lights.new(name, 'POINT'); ld.energy = energy; ld.color = hx(color)[:3]; ld.shadow_soft_size = radius
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    return o
point_light('winspill', (-1.02, -0.75, 1.50), 32.0, '#ffb866', 0.55)

# ------------------------------------------------------------------ collections + materials
coll = bpy.data.collections.new('scene'); sc.collection.children.link(coll)
ccoll = bpy.data.collections.new('chars'); sc.collection.children.link(ccoll)
TN = C.TEX_NORM
SNOW_BRIGHT = tex_mat('snow_ref', 'snow_02', scale=1.15, tint='#fff3f6', rough=0.72, rough_mul=0.82, nstr=0.024, value=3.05, space='world')
SNOW_ROOF = tex_mat('snow_roof', 'snow_02', scale=0.95, tint='#fff8fb', rough=0.66, rough_mul=0.82, nstr=0.035, value=3.15, space='world')
LOG_BLUE = tex_mat('log_blue_ref', 'wood_table_worn', scale=2.2, tint='#27417f', rough=0.48, rough_mul=0.86, nstr=0.70, space='world', value=2.25, norm=TN.get('wood_table_worn', 1.0), tint_sat=1.15)
LOG_BLUE2 = tex_mat('log_blue_ref2', 'wood_table_worn', scale=2.3, tint='#1f3775', rough=0.46, rough_mul=0.86, nstr=0.70, space='world', value=2.12, norm=TN.get('wood_table_worn', 1.0), tint_sat=1.12)
LOG_END = tex_mat('log_end', 'wood_table_worn', scale=2.6, tint='#506fac', rough=0.50, rough_mul=0.86, nstr=0.4, space='world', value=2.15, norm=TN.get('wood_table_worn', 1.0), tint_sat=1.08)
LOG_END2 = mat('log_end_c', '#3a5896', 0.55, spec=0.35)
LOG_SIDE = tex_mat('log_side', 'wood_table_worn', scale=2.2, tint='#223a78', rough=0.55, rough_mul=0.86, nstr=0.70, space='world', value=1.95, norm=TN.get('wood_table_worn', 1.0), tint_sat=1.1)
GABLE_OR = tex_mat('gable_ref', 'wood_plank_wall', scale=1.9, tint='#dd8440', rough=0.62, rough_mul=0.95, nstr=0.60, space='world', rotz=0.0, value=2.55, norm=TN.get('wood_plank_wall', 1.0), tint_sat=1.02)
WHITE = mat('white_ref', '#f4ebdd', 0.45, coat=0.15, spec=0.42)
WHITE2 = mat('white_ref2', '#f2e8dc', 0.5, spec=0.4)
PALE = mat('pale_blue', '#d5dcea', 0.5, spec=0.35)
RED_TRIM = mat('red_trim', '#8a3623', 0.6, spec=0.3)
DOOR_W = tex_mat('door_ref', 'wood_plank_wall', scale=2.2, tint='#93381c', rough=0.56, rough_mul=0.9, nstr=0.95, space='world', rotz=0.0, value=2.05, norm=TN.get('wood_plank_wall', 1.0), tint_sat=1.06)
BENCH_W = tex_mat('bench_ref', 'wood_table_worn', scale=2.4, tint='#b6592a', rough=0.48, rough_mul=0.82, nstr=0.45, space='world', value=2.68, norm=TN.get('wood_table_worn', 1.0), tint_sat=1.02)
BENCH_W2 = tex_mat('bench_ref2', 'wood_table_worn', scale=2.4, tint='#96431c', rough=0.5, rough_mul=0.82, nstr=0.45, space='world', value=2.40, norm=TN.get('wood_table_worn', 1.0))
BRICK = tex_mat('brick_ref', 'red_bricks_04', scale=3.6, tint='#e6542c', rough=0.68, rough_mul=0.9, nstr=0.55, space='world', rotz=0.0, value=2.7, norm=TN.get('red_bricks_04', 0.7), tint_sat=1.1)
WIN_GLOW = mat('win_glow', '#ffe0b0', 0.4, emit='#ffbe6e', es=1.95)
WIN_CORE = mat('win_core', '#fff0d8', 0.4, emit='#ffe2a8', es=2.70)
CURTAIN = mat('curtain', '#fbeadb', 0.8, emit='#ffd6a0', es=0.42)
BULB = mat('bulb_ref', '#fff0c8', 0.3, emit='#ffd98a', es=9.0)
ATTIC_BG = mat('attic_bg', '#7a3a18', 0.85)
TERRA = mat('terra', '#cf5a2c', 0.7)
LEAF = mat('leaf_ref', '#2f8a4a', 0.8)
FLOWER = mat('flower_ref', '#f43a46', 0.55, coat=0.2)
BALL_B = mat('ball_blue', '#8fb4ec', 0.4, coat=0.4)
BRASS = mat('brass_ref', '#f0b040', 0.3, metal=0.8)
BERRY = mat('berry', '#e0242e', 0.35, coat=0.4)

# ------------------------------------------------------------------ ground + gentle snow drifts
def gfn(x, y):
    return 0.022 * math.sin(x * 0.45 + 0.4) * math.cos(y * 0.35) + 0.012 * math.sin(x * 1.1 + y * 0.7)
gm = make_grid_mesh('ground', 110, 150, 80, gfn); gm.materials.append(SNOW_BRIGHT)
go = bpy.data.objects.new('ground', gm); coll.objects.link(go)
# low drifts pushed against the house wall and at the fence
for (x, y, sx, sy, sz) in [(-2.9, -0.42, 1.0, 0.34, 0.20), (-1.7, -0.44, 1.0, 0.34, 0.20), (-0.5, -0.44, 0.9, 0.34, 0.22), (0.55, -0.44, 0.5, 0.34, 0.18)]:
    add('drift', 'sphere', (x, y, 0.02), scale=(sx, sy, sz), material=SNOW_BRIGHT, coll=coll)
# smooth snowbanks rising behind the bench on the right (hide the fir feet) and behind the left fence
for (x, y, sx, sy, sz) in [(2.55, 2.3, 2.1, 1.9, 0.86), (1.05, 2.9, 1.25, 1.5, 0.64), (4.0, 1.8, 1.9, 1.7, 0.92), (3.3, 3.6, 2.4, 2.0, 1.08), (-3.9, 2.0, 1.9, 1.8, 0.60)]:
    add('bank', 'sphere', (x, y, 0.0), scale=(sx, sy, sz), material=SNOW_BRIGHT, coll=coll)

# ================================================================== IZBA (all numbers from measured reference pixels)
WALL_TOP = 2.50
Y_FRONT = -0.21
LOG_R = 0.108; LOG_SP = 0.212
COURSES = [2.42 - i * LOG_SP for i in range(11)]         # top course centre .. bottom visible course

# ---- front wall logs (rounded horizontal beams, slight log-to-log colour variation)
for i, z in enumerate(COURSES):
    add('log_f', 'cyl', (-3.16, Y_FRONT + LOG_R, z), rot=(0, math.pi / 2, 0), scale=(LOG_R, LOG_R, 3.30), material=LOG_BLUE if i % 2 == 0 else LOG_BLUE2, coll=coll)
# snow lip lying on top of the front wall under the roof
ws = add('wall_snow', 'box', (-1.62, Y_FRONT - 0.14, 2.515), scale=(1.94, 0.30, 0.070), material=SNOW_ROOF, coll=coll)
m = ws.modifiers.new('bev', 'BEVEL'); m.width = 0.04; m.segments = 3

# ---- corner log-end column at X_END + side wall receding to the right (in shade)
X_END = 0.30
for i, z in enumerate(COURSES):
    dx = 0.014 if i % 2 else -0.010
    add('log_end', 'cyl', (X_END + dx, -0.250, z + 0.012), rot=(math.pi / 2, 0, 0), scale=(LOG_R * 0.98, LOG_R * 0.98, 0.165), material=LOG_END, coll=coll)
    add('log_end_c', 'cyl', (X_END + dx, -0.423, z + 0.012), rot=(math.pi / 2, 0, 0), scale=(LOG_R * 0.58, LOG_R * 0.58, 0.006), material=LOG_END2, coll=coll)
SIDE_YAW = 0.36; sdx, sdy = math.sin(SIDE_YAW), math.cos(SIDE_YAW)
for i, z in enumerate(COURSES):
    hl = 0.62 + (0.10 if i % 2 else 0.0)
    cx = 0.335 + sdx * hl; cy = -0.08 + sdy * hl
    add('log_s', 'cyl', (cx, cy, z), rot=(0, math.pi / 2, SIDE_YAW), scale=(LOG_R, LOG_R, hl), material=LOG_SIDE, coll=coll)

# ---- roof snow blanket (thick soft slab), red fascia under the right eave, rounded ridge
X_APEX = -2.51; Z_APEX = 4.48; SLOPE = 0.625; XE_R = 0.715; XE_L = -3.9
Y_BAND = -0.42; BAND_D = 0.56; BAND_T = 0.38
def z_roof(x):
    return Z_APEX - SLOPE * (x - X_APEX)
def add_barge(sgn, x_end, tip=False):
    x0, z0 = X_APEX, Z_APEX
    x1 = x_end; z1 = z_roof(x1)
    ang = math.atan2(abs(z0 - z1), abs(x1 - x0))
    L = math.hypot(x1 - x0, z1 - z0)
    cx = (x0 + x1) / 2
    rot_y = ang if sgn > 0 else (math.pi - ang)
    # place box so its TOP face lies on the roof outer line
    cz = z_roof(cx + (BAND_T / 2) * math.sin(ang)) - (BAND_T / 2) * math.cos(ang)
    o = add('barge_snow', 'box', (cx, Y_BAND, cz), rot=(0, rot_y, 0), scale=(L / 2 + 0.05, BAND_D, BAND_T), material=SNOW_ROOF, coll=coll)
    m = o.modifiers.new('bev', 'BEVEL'); m.width = 0.15; m.segments = 5
    if tip:
        tv_v = BAND_T / math.cos(ang)
        add('barge_tip', 'sphere', (x1 + 0.015, Y_BAND, z1 - tv_v / 2 + 0.01), rot=(0, ang, 0), scale=(0.175, BAND_D * 0.94, BAND_T * 0.60), material=SNOW_ROOF, coll=coll)
    return ang
ANG_R = add_barge(1, XE_R, tip=True)
add_barge(-1, XE_L)
# rounded ridge roll running front-to-back over the slab
rr = add('ridge_snow', 'cyl', (X_APEX, 3.08, Z_APEX - 0.105), rot=(math.pi / 2, 0, 0), scale=(0.135, 0.135, 3.98), material=SNOW_ROOF, coll=coll)
m = rr.modifiers.new('bev', 'BEVEL'); m.width = 0.05; m.segments = 3
# red fascia board tucked under the right snow tip, parallel to the slope
TV_R = BAND_T / math.cos(ANG_R)
FAS_X = 0.50
rf = add('fascia', 'box', (FAS_X, Y_BAND + 0.13, z_roof(FAS_X) - TV_R * 0.42), rot=(0, ANG_R, 0), scale=(0.26, BAND_D - 0.14, 0.080), material=RED_TRIM, coll=coll)
m = rf.modifiers.new('bev', 'BEVEL'); m.width = 0.03; m.segments = 2

# ---- gable (orange vertical planks): base at WALL_TOP, apex at Z_GAPEX
Z_GAPEX = 4.12; HG = Z_GAPEX - WALL_TOP + 0.02; HW = HG / 0.625
add('gable', prism_mesh(), (X_APEX, 0.20, WALL_TOP - 0.02), rot=(0, 0, math.pi / 2), scale=(0.90, HW * 2, HG), material=GABLE_OR, coll=coll)

# ---- chimney (red brick, pale pilaster grooves, snow cap) — top at measured pixel y
chx = -0.61; chy = 1.20
add('chimney', 'box', (chx, chy, 3.30), scale=(0.195, 0.22, 0.54), material=BRICK, coll=coll)
ch_trim = mat('ch_trim', '#f3d2c0', 0.5, spec=0.35)
for dxs in (-0.040, 0.070):
    add('ch_stripe', 'box', (chx + dxs, chy - 0.222, 3.30), scale=(0.014, 0.010, 0.52), material=ch_trim, coll=coll)
cs = add('chimney_snow', 'box', (chx, chy - 0.01, 3.865), scale=(0.245, 0.265, 0.050), material=SNOW_ROOF, coll=coll)
m = cs.modifiers.new('bev', 'BEVEL'); m.width = 0.032; m.segments = 4

# ---- attic wheel window (white ring, 8 spokes, hub on darker orange recess)
ax, az = -2.30, 3.36
add('attic_disc', 'cyl', (ax, -0.262, az), rot=(math.pi / 2, 0, 0), scale=(0.330, 0.330, 0.020), material=ATTIC_BG, coll=coll)
ring = add('attic_ring', 'torus', (ax, -0.292, az), rot=(math.pi / 2, 0, 0), scale=(0.326, 0.326, 0.32), material=WHITE, coll=coll)
ring.data = torus_mesh(R=1.0, r=0.13)
for k in range(8):
    a = k * math.pi / 4
    add('attic_spoke', 'box', (ax + math.cos(a) * 0.165, -0.282, az + math.sin(a) * 0.165), rot=(0, math.pi / 2 - a, 0), scale=(0.020, 0.025, 0.115), material=WHITE, coll=coll)
add('attic_hub', 'sphere', (ax, -0.296, az), scale=(0.062, 0.032, 0.062), material=WHITE, coll=coll)

# ---- main window (warm glow, sheer curtains, mullions, carved white frame, kokoshnik fan, geranium pots)
wx = -1.06; wz = 1.56; ww = 0.90; wh = 1.06
add('win_glow', 'box', (wx, -0.214, wz), scale=(ww / 2, 0.015, wh / 2), material=WIN_GLOW, coll=coll)
add('win_core', 'box', (wx - 0.06, -0.222, wz + 0.07), scale=(0.26, 0.010, 0.33), material=WIN_CORE, coll=coll)
for sgn in (-1, 1):
    add('curtain', 'box', (wx + sgn * 0.335, -0.228, wz), scale=(0.085, 0.015, wh / 2), material=CURTAIN, coll=coll)
add('curtain_top', 'box', (wx, -0.228, wz + wh / 2 - 0.07), scale=(ww / 2, 0.015, 0.065), material=CURTAIN, coll=coll)
add('win_mv', 'box', (wx, -0.242, wz), scale=(0.024, 0.025, wh / 2), material=WHITE, coll=coll)
add('win_mh', 'box', (wx, -0.242, wz + 0.035), scale=(ww / 2, 0.025, 0.024), material=WHITE, coll=coll)
for sgn in (-1, 1):
    px_ = wx + sgn * (ww / 2 + 0.085)
    add('win_pil', 'box', (px_, -0.25, wz), scale=(0.095, 0.075, wh / 2 + 0.035), material=WHITE, coll=coll)
    add('win_pil_cap', 'box', (px_, -0.27, wz + wh / 2 + 0.095), scale=(0.135, 0.10, 0.058), material=WHITE, coll=coll)
    add('win_pil_base', 'box', (px_, -0.27, wz - wh / 2 - 0.075), scale=(0.135, 0.10, 0.052), material=WHITE, coll=coll)
add('win_lintel', 'box', (wx, -0.26, wz + wh / 2 + 0.14), scale=(ww / 2 + 0.175, 0.09, 0.055), material=WHITE, coll=coll)
add('win_sill', 'box', (wx, -0.29, wz - wh / 2 - 0.072), scale=(ww / 2 + 0.20, 0.16, 0.048), material=WHITE, coll=coll)
add('win_apron', 'box', (wx, -0.25, wz - wh / 2 - 0.155), scale=(ww / 2 + 0.10, 0.06, 0.040), material=WHITE2, coll=coll)
for k in range(7):
    add('apron_bead', 'sphere', (wx - 0.36 + 0.12 * k, -0.30, wz - wh / 2 - 0.215), scale=(0.032, 0.030, 0.032), material=WHITE, coll=coll)
# kokoshnik fan arch (pale panel, radiating white ribs, bead row, blue ball) — wide arch as in the reference
kz = wz + wh / 2 + 0.045
kzc = kz + 0.10
add('kok_panel', 'cyl', (wx, -0.235, kzc), rot=(math.pi / 2, 0, 0), scale=(0.445, 0.445, 0.020), material=PALE, coll=coll)
a0, a1 = math.radians(12), math.radians(168)
for k in range(13):
    a = a0 + (a1 - a0) * k / 12.0
    add('arch_rib', 'box', (wx + 0.235 * math.cos(a), -0.262, kzc + 0.235 * math.sin(a)), rot=(0, math.pi / 2 - a, 0), scale=(0.034, 0.030, 0.235), material=WHITE, coll=coll)
    bx = wx + 0.560 * math.cos(a); bz = kzc + 0.560 * math.sin(a)
    add('arch_bead', 'sphere', (bx, -0.268, bz), scale=(0.054, 0.048, 0.054), material=WHITE, coll=coll)
    if k % 2 == 0:
        bx2 = wx + 0.455 * math.cos(a + 0.05); bz2 = kzc + 0.455 * math.sin(a + 0.05)
        add('arch_bead2', 'sphere', (bx2, -0.278, bz2), scale=(0.036, 0.034, 0.036), material=WHITE, coll=coll)
for sx in (-1, 1):
    add('arch_side', 'box', (wx + sx * 0.585, -0.255, kzc - 0.02), scale=(0.075, 0.075, 0.13), material=WHITE, coll=coll)
add('arch_ball', 'sphere', (wx + 0.01, -0.31, kzc + 0.01), scale=(0.080, 0.066, 0.080), material=BALL_B, coll=coll)
# geranium pots on the sill
for dxp in (-0.25, 0.12):
    fx = wx + dxp; fz = wz - wh / 2 - 0.03
    add('pot', 'cone', (fx, -0.31, fz), scale=(0.050, 0.050, 0.070), material=TERRA, coll=coll).data = cone_mesh(r_top=0.72)
    add('pot_rim', 'torus', (fx, -0.31, fz + 0.070), scale=(0.034, 0.034, 0.10), material=TERRA, coll=coll).data = torus_mesh(R=1.0, r=0.30)
    add('foliage', 'sphere', (fx, -0.31, fz + 0.125), scale=(0.068, 0.048, 0.056), material=LEAF, coll=coll)
    for (ddx, ddz) in [(-0.036, 0.042), (0.038, 0.038), (0.0, 0.074), (-0.016, 0.078), (0.024, 0.070)]:
        add('bloom', 'sphere', (fx + ddx, -0.342, fz + 0.125 + ddz), scale=(0.030, 0.026, 0.027), material=FLOWER, coll=coll)

# ---- door (red-brown vertical planks, white carved frame, brass knob)
dxc = -2.34; dw = 0.81; dh = 2.23
add('door', 'box', (dxc, -0.195, dh / 2), scale=(dw / 2, 0.04, dh / 2), material=DOOR_W, coll=coll)
for ddx in (-0.19, 0.0, 0.19):
    add('door_seam', 'box', (dxc + ddx, -0.238, dh / 2 - 0.03), scale=(0.008, 0.006, dh / 2 - 0.10), material=mat('door_dk', '#6e2a14', 0.7), coll=coll)
for sgn in (-1, 1):
    px_ = dxc + sgn * 0.555
    add('door_pil', 'box', (px_, -0.25, 1.10), scale=(0.085, 0.075, 1.10), material=WHITE, coll=coll)
    add('door_pil_cap', 'box', (px_, -0.27, 2.255), scale=(0.125, 0.10, 0.055), material=WHITE, coll=coll)
add('door_lintel', 'box', (dxc, -0.26, 2.385), scale=(0.64, 0.09, 0.070), material=WHITE, coll=coll)
add('door_knob', 'sphere', (dxc + 0.30, -0.248, 1.19), scale=(0.034, 0.030, 0.034), material=BRASS, coll=coll)

# ---- left frame edge: sliver of the second window + its right pilaster
pxL = -3.22
add('pil_L', 'box', (pxL, -0.25, wz), scale=(0.095, 0.075, wh / 2 + 0.035), material=WHITE, coll=coll)
add('pil_L_cap', 'box', (pxL, -0.27, wz + wh / 2 + 0.095), scale=(0.135, 0.10, 0.058), material=WHITE, coll=coll)
add('pil_L_base', 'box', (pxL, -0.27, wz - wh / 2 - 0.075), scale=(0.135, 0.10, 0.052), material=WHITE, coll=coll)
add('winL_glow', 'box', (-4.05, -0.214, wz), scale=(0.68, 0.015, wh / 2), material=WIN_GLOW, coll=coll)
add('winL_lintel', 'box', (-4.05, -0.26, wz + wh / 2 + 0.14), scale=(0.95, 0.095, 0.055), material=WHITE, coll=coll)
add('winL_sill', 'box', (-4.05, -0.29, wz - wh / 2 - 0.072), scale=(1.00, 0.16, 0.048), material=WHITE, coll=coll)

# ---- garland bulbs along the wall top + icicles under the right eave
BULBS = []
NB = 13
for k in range(NB):
    bx = -3.45 + (0.045 + 3.45) * k / (NB - 1.0)
    bz = 2.295 + 0.010 * math.sin(k * 0.8)
    add('bulb', 'sphere', (bx, -0.345, bz), scale=(0.040, 0.034, 0.046), material=BULB, coll=coll)
    BULBS.append((bx, -0.42, bz))
ZY_ = -0.665
icicles(coll, None, (0.02, ZY_, z_roof(0.02) - TV_R - 0.02), (0.66, ZY_, z_roof(0.66) - TV_R - 0.02), 16, r=0.027, h=0.42, seed=5)
icicles(coll, None, (0.66, ZY_, z_roof(0.66) - TV_R - 0.02), (0.74, ZY_, z_roof(0.74) - TV_R - 0.02), 3, r=0.020, h=0.20, seed=8)

# ------------------------------------------------------------------ additive glow halos (subtle)
def make_halo(name, loc, sx, sy, color, strength, power=2.4):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); me.update()
    m_ = bpy.data.materials.new(name + '_m'); m_.use_nodes = True; nt_ = m_.node_tree
    for nd in list(nt_.nodes):
        if nd.type != 'OUTPUT_MATERIAL': nt_.nodes.remove(nd)
    out = [nd for nd in nt_.nodes if nd.type == 'OUTPUT_MATERIAL'][0]
    tco = nt_.nodes.new('ShaderNodeTexCoord'); se_ = nt_.nodes.new('ShaderNodeSeparateXYZ'); cb = nt_.nodes.new('ShaderNodeCombineXYZ')
    nt_.links.new(tco.outputs['Object'], se_.inputs['Vector']); nt_.links.new(se_.outputs['X'], cb.inputs['X']); nt_.links.new(se_.outputs['Y'], cb.inputs['Y'])
    ln = nt_.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; nt_.links.new(cb.outputs['Vector'], ln.inputs[0])
    rm = nt_.nodes.new('ShaderNodeMapRange'); rm.inputs['From Min'].default_value = 0.0; rm.inputs['From Max'].default_value = 1.0
    rm.inputs['To Min'].default_value = 1.0; rm.inputs['To Max'].default_value = 0.0; rm.clamp = True
    nt_.links.new(ln.outputs['Value'], rm.inputs['Value'])
    pw = nt_.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; nt_.links.new(rm.outputs['Result'], pw.inputs[0]); pw.inputs[1].default_value = power
    mu = nt_.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; nt_.links.new(pw.outputs['Value'], mu.inputs[0]); mu.inputs[1].default_value = strength
    em = nt_.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = hx(color); nt_.links.new(mu.outputs['Value'], em.inputs['Strength'])
    tr = nt_.nodes.new('ShaderNodeBsdfTransparent'); ad = nt_.nodes.new('ShaderNodeAddShader')
    nt_.links.new(tr.outputs['BSDF'], ad.inputs[0]); nt_.links.new(em.outputs['Emission'], ad.inputs[1]); nt_.links.new(ad.outputs['Shader'], out.inputs['Surface'])
    me.materials.append(m_)
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.location = loc; o.rotation_euler = Euler((math.pi / 2, 0, 0)); o.scale = (sx, sy, 1.0)
    o.visible_shadow = False
    return o
make_halo('halo_win', (wx, -0.46, wz + 0.03), 0.98, 0.92, '#ffd2a0', 0.36, 2.8)
make_halo('halo_winL', (-3.95, -0.46, wz), 1.35, 1.0, '#ffd2a0', 0.28, 2.8)
for i, (bx, by, bz) in enumerate(BULBS):
    make_halo('halo_b%d' % i, (bx, by, bz), 0.165, 0.165, '#ffe0a0', 0.62, 2.0)

log('house done')
# ================================================================== BENCH (measured: seat top 0.50, rail 0.78..0.885, armrest 0.54..0.63)
bx_c = 0.01; BL_ = 1.34
Y_SF = -6.50; Y_SB = -6.05
add('seat', 'box', (bx_c, -6.275, 0.455), scale=(BL_, 0.225, 0.048), material=BENCH_W, coll=coll)
add('seat_front', 'box', (bx_c, Y_SF - 0.026, 0.452), scale=(BL_, 0.027, 0.050), material=BENCH_W2, coll=coll)
add('apron', 'box', (bx_c, Y_SF + 0.0, 0.362), scale=(BL_ - 0.05, 0.028, 0.045), material=BENCH_W2, coll=coll)
add('toprail', 'box', (bx_c, Y_SB, 0.831), scale=(BL_, 0.058, 0.054), material=BENCH_W, coll=coll)
add('slat', 'box', (bx_c, Y_SB - 0.005, 0.598), scale=(BL_ - 0.04, 0.048, 0.049), material=BENCH_W, coll=coll)
for px_ in (-1.30, 1.32):
    add('bpost', 'box', (px_, Y_SB, 0.45), scale=(0.052, 0.052, 0.45), material=BENCH_W2, coll=coll)
    add('armtop', 'box', (px_, -6.315, 0.585), scale=(0.058, 0.295, 0.044), material=BENCH_W, coll=coll)
    add('armpost', 'box', (px_, -6.575, 0.275), scale=(0.050, 0.050, 0.275), material=BENCH_W2, coll=coll)
    add('armbev', 'sphere', (px_, -6.60, 0.585), scale=(0.058, 0.050, 0.046), material=BENCH_W, coll=coll)
add('leg_mid', 'box', (-0.052, -6.30, 0.205), scale=(0.050, 0.065, 0.205), material=BENCH_W2, coll=coll)
add('leg_bk', 'box', (0.62, -6.09, 0.36), scale=(0.050, 0.050, 0.36), material=BENCH_W2, coll=coll)
# small snow lumps on the top rail ends
add('rail_snow', 'sphere', (-1.22, Y_SB - 0.01, 0.895), scale=(0.14, 0.055, 0.035), material=SNOW_BRIGHT, coll=coll)
add('rail_snow2', 'sphere', (1.25, Y_SB - 0.01, 0.895), scale=(0.11, 0.055, 0.032), material=SNOW_BRIGHT, coll=coll)

# ================================================================== FENCES + BERRY BUSH + far right fence
fy = -5.62
for k in range(7):
    px_ = 0.50 + k * 0.062
    add('picket', 'box', (px_, fy, 0.63), scale=(0.052, 0.040, 0.51), material=BENCH_W, coll=coll)
    add('psnow', 'sphere', (px_, fy, 1.155), scale=(0.050, 0.044, 0.034), material=SNOW_BRIGHT, coll=coll)
add('fence_rail', 'box', (0.69, fy + 0.04, 0.78), scale=(0.24, 0.035, 0.045), material=BENCH_W2, coll=coll)
# berry bush left of the fence (rowan cluster with red berries above the fence line)
def bush(cx, cy, cz, s, seed):
    rng_ = random.Random(seed)
    add('bush_core', 'sphere', (cx, cy, cz), scale=(0.14 * s, 0.09 * s, 0.11 * s), material=LEAF, coll=coll)
    for _ in range(9):
        a = rng_.uniform(0, 6.28); rr = rng_.uniform(0.03, 0.17) * s
        add('berry', 'sphere', (cx + math.cos(a) * rr, cy - 0.06, cz + rng_.uniform(-0.05, 0.13) * s), scale=(0.030, 0.030, 0.030), material=BERRY, coll=coll)
    for _ in range(5):
        a = rng_.uniform(0, 6.28); rr = rng_.uniform(0.05, 0.18) * s
        add('bleaf', 'sphere', (cx + math.cos(a) * rr, cy - 0.03, cz + rng_.uniform(-0.07, 0.10) * s), rot=(0, rng_.uniform(-1, 1), 0), scale=(0.070 * s, 0.020, 0.028 * s), material=LEAF, coll=coll)
bush(0.42, fy - 0.05, 1.20, 1.0, 3)
# right fence in front of the small far granny
for k in range(6):
    px_ = 1.70 + k * 0.086
    add('picketR', 'box', (px_, -4.62, 0.55), scale=(0.056, 0.040, 0.28), material=BENCH_W, coll=coll)
    add('psnowR', 'sphere', (px_, -4.62, 0.855), scale=(0.052, 0.042, 0.032), material=SNOW_BRIGHT, coll=coll)
add('fence_railR', 'box', (1.93, -4.58, 0.70), scale=(0.32, 0.035, 0.045), material=BENCH_W2, coll=coll)

log('bench+fences done')
# ================================================================== FIRS: lacy snow-laden firs + pink distance haze
def mixc(c1, c2, f):
    a = hx(c1); b = hx(c2); return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f, 1.0)
def _uv_sphere(seg, rings):
    vs = [(0.0, 0.0, 1.0)]
    for r in range(1, rings):
        th = math.pi * r / rings; st, ct = math.sin(th), math.cos(th)
        for s in range(seg):
            ph = 2 * math.pi * s / seg
            vs.append((st * math.cos(ph), st * math.sin(ph), ct))
    vs.append((0.0, 0.0, -1.0)); top = 0; bot = len(vs) - 1
    fs = []
    for s in range(seg):
        fs.append((top, 1 + s, 1 + (s + 1) % seg))
    for r in range(rings - 2):
        a = 1 + r * seg; b = a + seg
        for s in range(seg):
            n = (s + 1) % seg
            fs.append((a + s, b + s, b + n, a + n))
    a = 1 + (rings - 2) * seg
    for s in range(seg):
        fs.append((a + s, bot, a + (s + 1) % seg))
    return vs, fs
_US = _uv_sphere(7, 4)

def _fir_tiers(variant, lite):
    """Shared lacy fir builder: drooping branch pads + snow pads tier by tier, thin spire."""
    rng = random.Random(400 + variant * 29); vs = []; fs = []; mi = []
    us_vs, us_fs = _US
    def push(mat_i, a, dist, z, sx, sy, sz, droop, roll=0.0):
        base = len(vs); ca, sa = math.cos(a), math.sin(a); cd, sd = math.cos(droop), math.sin(droop)
        cr, sr = math.cos(roll), math.sin(roll)
        ox, oy = ca * dist, sa * dist
        for (x, y, zz) in us_vs:
            x1 = x * sx; y1 = y * sy; z1 = zz * sz
            y2 = y1 * cr - z1 * sr; z2 = y1 * sr + z1 * cr
            x3 = x1 * cd + z2 * sd; z3 = -x1 * sd + z2 * cd
            X = ox + x3 * ca - y2 * sa; Y = oy + x3 * sa + y2 * ca
            vs.append((X, Y, z + z3))
        for f in us_fs:
            fs.append(tuple(base + k for k in f)); mi.append(mat_i)
    push(2, 0.0, 0.0, 0.9, 0.12, 0.12, 1.0, 0.0)
    N = 14 if lite else 26
    for k in range(N):
        u = k / (N - 1.0)
        z_k = 0.62 + 4.22 * (u ** 0.95)
        r_k = (1.52 * ((1.0 - u) ** 0.86) + 0.045) * (0.94 + 0.06 * math.sin(k * 2.1 + variant * 1.7))
        nb = (8 if r_k > 0.62 else 7 if r_k > 0.34 else 6) if lite else (10 if r_k > 0.55 else 7)
        off = k * 0.57 + rng.uniform(-0.22, 0.22)
        push(0, 0.0, 0.0, z_k - 0.04, r_k * 0.58, r_k * 0.58, 0.14 * r_k + 0.09, 0.0)
        for j in range(nb):
            a = 2 * math.pi * j / nb + off + rng.uniform(-0.14, 0.14)
            L = r_k * rng.uniform(0.84, 1.16)
            droop = rng.uniform(0.42, 0.62); roll = rng.uniform(-0.28, 0.28)
            push(0, a, 0.52 * L, z_k, 0.62 * L, 0.190 * L + 0.050, 0.052 * L + 0.040, droop, roll)
            push(1, a, 0.50 * L, z_k + 0.045 + 0.022 * L, 0.575 * L, 0.155 * L + 0.040, 0.046 * L + 0.032, droop, roll)
            if not lite:
                if rng.random() < 0.85:
                    push(0, a + 0.05, 0.95 * L, z_k - 0.92 * L * math.sin(droop), 0.26 * L, 0.075 * L + 0.022, 0.038 * L + 0.028, droop * 1.18, roll)
                if rng.random() < 0.45:
                    push(1, a - 0.04, 0.84 * L, z_k - 0.78 * L * math.sin(droop) + 0.065, 0.19 * L, 0.055 * L + 0.02, 0.034 * L + 0.022, droop, roll)
    push(0, 0.0, 0.0, 4.94, 0.070, 0.070, 0.20, 0.0)
    push(1, 0.0, 0.0, 5.08, 0.050, 0.050, 0.15, 0.0)
    push(0, 0.0, 0.0, 4.80, 0.15, 0.15, 0.10, 0.0)
    me = bpy.data.meshes.new('fir_%d_%s' % (variant, 'l' if lite else 'f')); me.from_pydata(vs, [], fs); me.update()
    me.materials.append(None); me.materials.append(None); me.materials.append(None)
    for p, m_ in zip(me.polygons, mi):
        p.material_index = m_; p.use_smooth = True
    return me

_FDM = {}
def get_fir(variant, lite=False):
    key = (variant, lite)
    if key not in _FDM:
        _FDM[key] = _fir_tiers(variant, lite)
    return _FDM[key]
_FM = {}
def fogmats(f):
    f = round(f, 2); t = min(1.0, f / 0.80)
    g = mixc('#1d3c35', '#c69cbe', t * 0.985); s = mixc('#fbf6fb', '#f4e3ee', 0.04 + t * 0.90)
    return (mat('fl_g_%.2f' % f, g, 0.86, spec=0.12, bump=(9, 0.5)), mat('fl_s_%.2f' % f, s, 0.55, spec=0.28), mat('fl_t_%.2f' % f, mixc('#4a2e22', '#c69cbe', t), 0.9))
def fir_world(x, y, s, fog, variant, rotz=0.0, xy=1.0, lite=False):
    key = (variant, round(fog, 2), lite)
    if key not in _FM:
        me = get_fir(variant, lite).copy()
        for i_, mm_ in enumerate(fogmats(fog)): me.materials[i_] = mm_
        _FM[key] = me
    return add('fir', _FM[key], (x, y, 0.0), rot=(0, 0, rotz), scale=(s * xy, s * xy, s), coll=coll)
log('firs done')
FIR_H = 5.35
def place_fir(px, pt, y, fog, v, rz=0.0, mult=1.0, lite=False):
    P = unp(px, pt, y)
    s = (P.z / FIR_H) * mult
    fir_world(P.x, y, s, fog, v, rz, lite=lite)

# --- hero firs right of the izba (crisp, dark green, snow-laden)  (reference pixel top: x, y)
HERO = [(423, 104, 3.95, 0.0, 0, 0.5, 1.04), (545, 100, 4.65, 0.02, 1, 1.7, 0.96), (374, 128, 4.75, 0.09, 2, 0.9, 0.95),
        (486, 116, 5.10, 0.12, 0, 2.2, 0.95), (566, 124, 5.05, 0.08, 1, 3.4, 0.92)]
for (px, pt, y, fog, v, rz, mu) in HERO:
    place_fir(px, pt, y, fog, v, rz, mu)
# --- mid-distance firs (lite): dense band of pink-lilac snowy firs behind the hero cluster and the roof
MID = []
rng = random.Random(17)
for i_, px in enumerate(range(44, 612, 16)):
    y = 6.2 + (i_ % 3) * 1.0 + rng.uniform(-0.3, 0.3)
    pt = rng.uniform(98, 140) - 0.035 * (px - 200)
    MID.append((px + rng.uniform(-6, 6), min(146, pt), y, 0.24 + 0.055 * ((i_ + 1) % 5), i_ % 3, rng.uniform(0, 6.28), rng.uniform(0.92, 1.05)))
for (px, pt, y, fog, v, rz, mu) in MID:
    place_fir(px, pt, y, fog, v, rz, mu, lite=True)
# --- far fogged rows (pink haze): dense wall of snowy tops across the skyline
rng = random.Random(21)
for ri, (y, fog, step, lo, hi) in enumerate([(11.0, 0.56, 18, 96, 138), (14.5, 0.66, 20, 92, 138), (19.0, 0.76, 22, 90, 140), (25.0, 0.86, 24, 88, 140)]):
    for px in range(-30, 630, step):
        pxj = px + rng.uniform(-step * 0.32, step * 0.32)
        py = rng.uniform(lo, hi)
        yj = y + rng.uniform(-1.2, 1.2)
        place_fir(pxj, py, yj, fog, rng.randint(0, 2), rng.uniform(0, 6.28), rng.uniform(0.92, 1.06), lite=True)

# ================================================================== CHARACTERS: four seated grannies + far g5
GS = 0.488
# arm poses (rx, out, bend, yaw) solved by FK against the measured mitten pixels (fk2 with new roots/scales)
g1 = make_grandma_seated('g1', ccoll, (-0.856, -6.62, 0.0), rotz=0.0, coat='#2c8798', scarf='#e2a63e', mitten='#ffcf46', glasses=False, hair='#f2c25a', smile=2, eye_col='#3f78d0', brow='#a5672a', band='#b9862a', band_dots=('#ffe08a', '#e03a30', '#fff6e2'), scale=0.520, head_yaw=0.06)
pose_grandma(g1, 'R', -0.57, 0.10, -1.24, 0.84); pose_grandma(g1, 'L', -0.96, 0.07, -1.71, 0.82)
g2 = make_grandma_seated('g2', ccoll, (-0.388, -6.62, 0.0), rotz=-0.40, coat='#ac3c98', scarf='#e24a4c', mitten='#e2383c', glasses=True, hair='#c05a24', smile=2, eye_col='#3f78d0', brow='#8a3f1c', band='#932a80', band_dots=('#fff6e2', '#ffd35a', '#7fc4f0'), scale=0.505, head_yaw=-0.26, head_tilt=0.05, lap=True)
pose_grandma(g2, 'R', -1.29, 0.05, -1.14, 1.29); pose_grandma(g2, 'L', -0.36, 0.19, -1.70, 0.81)
g3 = make_grandma_seated('g3', ccoll, (0.259, -6.62, 0.0), rotz=0.0, coat='#dc2c3c', scarf='#7aa9d6', mitten='#3f8ed8', glasses=False, hair='#f3eee8', smile=2, eye_col='#3f78d0', brow='#9a8a80', band='#2e5fae', band_dots=('#fff6e2', '#8fc4f0', '#ffd35a'), scale=0.488, head_yaw=0.10)
pose_grandma(g3, 'R', -0.23, 0.07, -1.89, 0.33); pose_grandma(g3, 'L', -2.13, 0.32, -2.49, 0.67)
g4 = make_grandma_seated('g4', ccoll, (0.820, -6.62, 0.0), rotz=-0.30, coat='#5279b0', scarf='#ea94aa', mitten='#f396b0', glasses=True, hair='#f1e7da', smile=1, eye_col='#3f78d0', brow='#9a8a80', band='#c86a94', band_dots=('#fff6e2', '#7fb0e8', '#ffd35a'), scale=0.494, head_yaw=-0.22, lap=True)
pose_grandma(g4, 'R', -1.19, 0.38, -2.42, 0.80); pose_grandma(g4, 'L', -0.31, 0.11, -1.85, 0.32)
# 5th small granny peeking behind the right fence
g5 = make_grandma('g5', ccoll, (1.86, -4.90, 0.0), rotz=0.28, coat='#5a72c8', scarf='#f5a03a', mitten='#f5a03a', glasses=False, hair='#f4dfa6', smile=1, scale=0.575)
g5['armL'].rotation_euler = Euler((-0.45, -0.30, 0.0)); g5['armR'].rotation_euler = Euler((-0.45, 0.30, 0.0))

# soft contact shadows (translucent violet blobs) under bench and boots — real sun shadows do the rest
SHADOW = mat('soft_shadow', '#4d4386', 0.95, alpha=0.20)
SHADOW2 = mat('soft_shadow2', '#4d4386', 0.95, alpha=0.11)
add('sh_bench', 'sphere', (0.42, -6.16, 0.035), rot=(0, 0, -0.45), scale=(1.55, 0.60, 0.012), material=SHADOW, coll=coll)
add('sh_bench2', 'sphere', (0.78, -5.98, 0.032), rot=(0, 0, -0.45), scale=(1.85, 0.70, 0.012), material=SHADOW2, coll=coll)
for gx_ in (-0.856, -0.388, 0.259, 0.820):
    add('sh_g', 'sphere', (gx_ + 0.10, -6.62, 0.042), rot=(0, 0, -0.45), scale=(0.20, 0.13, 0.012), material=SHADOW, coll=coll)

# ------------------------------------------------------------------ toon ink outlines on the grannies (inverted-hull rims)
INK_M = bpy.data.materials.new('ink_outline'); INK_M.use_nodes = True; _nt = INK_M.node_tree
for nd in list(_nt.nodes):
    if nd.type != 'OUTPUT_MATERIAL': _nt.nodes.remove(nd)
_out = [nd for nd in _nt.nodes if nd.type == 'OUTPUT_MATERIAL'][0]
_em = _nt.nodes.new('ShaderNodeEmission'); _em.inputs['Color'].default_value = (0.035, 0.013, 0.018, 1.0); _em.inputs['Strength'].default_value = 1.0
_tr = _nt.nodes.new('ShaderNodeBsdfTransparent'); _geo = _nt.nodes.new('ShaderNodeNewGeometry'); _mx = _nt.nodes.new('ShaderNodeMixShader')
_nt.links.new(_geo.outputs['Backfacing'], _mx.inputs['Fac']); _nt.links.new(_em.outputs['Emission'], _mx.inputs[1]); _nt.links.new(_tr.outputs['BSDF'], _mx.inputs[2])
_nt.links.new(_mx.outputs['Shader'], _out.inputs['Surface'])
import bmesh
def _descendants(ob):
    out = []
    for c in ob.children:
        out.append(c); out.extend(_descendants(c))
    return out
_EXC = ('hem_bob', 'col_bob', 'orn', 'btn', 'cheek', 'eyehl', 'lash', 'teeth', 'tongue', 'lid', 'brow', 'smile_c')
def add_outlines(roots, t_world=0.0085):
    cnt = 0
    for rt in roots:
        for o in _descendants(rt):
            if o.type != 'MESH' or any(k in o.name for k in _EXC): continue
            sc_ = [1.0, 1.0, 1.0]; p_ = o
            while p_ is not None:
                s_ = p_.scale; sc_[0] *= s_[0]; sc_[1] *= s_[1]; sc_[2] *= s_[2]; p_ = p_.parent
            t_ = t_world / max(abs(sc_[0]), abs(sc_[1]), abs(sc_[2]), 1e-6)
            me_ = bpy.data.meshes.new('ink_' + o.name)
            bm_ = bmesh.new(); bm_.from_mesh(o.data); bm_.normal_update()
            for v_ in bm_.verts: v_.co += v_.normal * t_
            bmesh.ops.reverse_faces(bm_, faces=bm_.faces)
            bm_.to_mesh(me_); bm_.free()
            me_.materials.clear(); me_.materials.append(INK_M)
            for pl_ in me_.polygons: pl_.use_smooth = True
            h_ = bpy.data.objects.new('ink_' + o.name, me_); ccoll.objects.link(h_)
            h_.parent = o.parent; h_.location = o.location.copy(); h_.rotation_euler = o.rotation_euler.copy(); h_.scale = o.scale.copy()
            h_.visible_shadow = False
            cnt += 1
    return cnt
_n_ink = add_outlines([g1['root'], g2['root'], g3['root'], g4['root']])
log('chars done (ink hulls: %d)' % _n_ink)
# ------------------------------------------------------------------ ink outlines (Freestyle, characters only)
if args.style:
    try:
        sc.render.use_freestyle = True
        sc.render.line_thickness_mode = 'ABSOLUTE'
        vl = sc.view_layers[0]; fs = vl.freestyle_settings
        ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new('ink')
        ls.select_by_collection = True; ls.collection = ccoll
        ls.select_silhouette = True; ls.select_border = True; ls.select_crease = True; ls.select_contour = True
        ls.select_external_contour = True; ls.select_material_boundary = False; ls.select_edge_mark = False
        ls.select_suggestive_contour = False; ls.select_ridge_valley = False
        lst = bpy.data.linestyles.new('inkstyle'); lst.color = (0.10, 0.04, 0.07); lst.thickness = 1.25; lst.alpha = 0.85
        ls.linestyle = lst
        fs.crease_angle = math.radians(132)
    except Exception as ex:
        print('freestyle setup failed:', ex)

log('BUILD done, rendering ' + args.out)
bpy.ops.render.render(write_still=True)
log('SAVED ' + args.out)
