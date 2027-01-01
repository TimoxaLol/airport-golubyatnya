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
ap.add_argument('--nostyle', action='store_true')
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
sc.view_settings.exposure = 0.35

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

# ------------------------------------------------------------------ world: mauve-lilac gradient sky (measured from the reference)
wd = bpy.data.worlds.new('W'); sc.world = wd; wd.use_nodes = True
nt = wd.node_tree; bg = nt.nodes['Background']
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange')
ramp = nt.nodes.new('ShaderNodeValToRGB')
nt.links.new(tc.outputs['Generated'], sep.inputs['Vector']); nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 0.36; nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
cr = ramp.color_ramp; cr.elements[0].position = 0.0; cr.elements[0].color = hx('#c793b4')
cr.elements[1].position = 1.0; cr.elements[1].color = hx('#9d87c2')
e = cr.elements.new(0.55); e.color = hx('#b28eb9')
nt.links.new(ramp.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.12

# ------------------------------------------------------------------ lights (warm key from upper-left-front, violet sky fill, warm window spill)
def sun(name, direction, energy, color, angle_deg=6.0, shadow=True):
    ld = bpy.data.lights.new(name, 'SUN'); ld.energy = energy; ld.color = hx(color)[:3]; ld.angle = math.radians(angle_deg); ld.use_shadow = shadow
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o)
    o.rotation_euler = Vector(direction).normalized().to_track_quat('-Z', 'Y').to_euler()
    return o
sun('key', (0.58, 0.26, -0.74), 4.4, '#fff0dc', 5.5, True)        # warm key: shadows fall to the right-back
sun('fill', (-0.22, 0.80, -0.50), 0.55, '#ffd8d2', 28.0, False)    # soft warm front fill
sun('cool', (-0.45, 0.35, -0.80), 0.32, '#b8a6ff', 36.0, False)    # violet sky fill

def point_light(name, loc, energy, color, radius=0.4):
    ld = bpy.data.lights.new(name, 'POINT'); ld.energy = energy; ld.color = hx(color)[:3]; ld.shadow_soft_size = radius
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    return o
point_light('winspill', (-1.0, -0.75, 1.45), 26.0, '#ffb866', 0.55)

# ------------------------------------------------------------------ collections + materials
coll = bpy.data.collections.new('scene'); sc.collection.children.link(coll)
ccoll = bpy.data.collections.new('chars'); sc.collection.children.link(ccoll)
TN = C.TEX_NORM
SNOW_BRIGHT = tex_mat('snow_ref', 'snow_02', scale=2.3, tint='#fbeef4', rough=0.74, rough_mul=0.80, nstr=0.055, value=2.75, space='world')
SNOW_ROOF = tex_mat('snow_roof', 'snow_02', scale=1.6, tint='#fdf6f8', rough=0.70, rough_mul=0.80, nstr=0.07, value=2.95, space='world')
LOG_BLUE = tex_mat('log_blue_ref', 'wood_table_worn', scale=1.6, tint='#2c4ea6', rough=0.46, rough_mul=0.86, nstr=0.75, space='world', value=2.35, norm=TN.get('wood_table_worn', 1.0), tint_sat=1.20)
LOG_BLUE2 = tex_mat('log_blue_ref2', 'wood_table_worn', scale=1.7, tint='#27469a', rough=0.44, rough_mul=0.86, nstr=0.75, space='world', value=2.2, norm=TN.get('wood_table_worn', 1.0), tint_sat=1.15)
LOG_END = tex_mat('log_end', 'wood_table_worn', scale=2.4, tint='#7390c8', rough=0.50, rough_mul=0.86, nstr=0.4, space='world', value=2.45, norm=TN.get('wood_table_worn', 1.0), tint_sat=1.1)
LOG_END2 = mat('log_end_c', '#5a78b8', 0.55, spec=0.35)
LOG_SIDE = tex_mat('log_side', 'wood_table_worn', scale=1.6, tint='#223a7c', rough=0.55, rough_mul=0.86, nstr=0.75, space='world', value=1.75, norm=TN.get('wood_table_worn', 1.0), tint_sat=1.1)
GABLE_OR = tex_mat('gable_ref', 'wood_plank_wall', scale=1.55, tint='#e07c3c', rough=0.62, rough_mul=0.95, nstr=0.35, space='world', rotz=0.0, value=2.55, norm=TN.get('wood_plank_wall', 0.6), tint_sat=1.10)
WHITE = mat('white_ref', '#f7efe3', 0.42, coat=0.2, spec=0.45)
WHITE2 = mat('white_ref2', '#f2e8dc', 0.5, spec=0.4)
PALE = mat('pale_blue', '#d5dcea', 0.5, spec=0.35)
RED_TRIM = mat('red_trim', '#8f3b26', 0.6, spec=0.3)
DOOR_W = tex_mat('door_ref', 'wood_plank_wall', scale=2.3, tint='#a8441f', rough=0.55, rough_mul=0.9, nstr=0.8, space='world', rotz=0.0, value=2.45, norm=TN.get('wood_plank_wall', 1.0), tint_sat=1.08)
BENCH_W = tex_mat('bench_ref', 'wood_table_worn', scale=2.4, tint='#b24e20', rough=0.48, rough_mul=0.82, nstr=0.45, space='world', value=2.55, norm=TN.get('wood_table_worn', 1.0), tint_sat=1.05)
BENCH_W2 = tex_mat('bench_ref2', 'wood_table_worn', scale=2.4, tint='#8c3a18', rough=0.5, rough_mul=0.82, nstr=0.45, space='world', value=2.25, norm=TN.get('wood_table_worn', 1.0))
BRICK = tex_mat('brick_ref', 'red_bricks_04', scale=3.6, tint='#e6542c', rough=0.68, rough_mul=0.9, nstr=0.55, space='world', rotz=0.0, value=2.7, norm=TN.get('red_bricks_04', 0.7), tint_sat=1.1)
WIN_GLOW = mat('win_glow', '#ffd9a8', 0.4, emit='#ffbe78', es=1.75)
WIN_CORE = mat('win_core', '#fff0d8', 0.4, emit='#ffe2b0', es=2.55)
CURTAIN = mat('curtain', '#fbeadb', 0.8, emit='#ffd9b0', es=0.45)
BULB = mat('bulb_ref', '#fff3d0', 0.3, emit='#ffedc0', es=22.0)
ATTIC_BG = mat('attic_bg', '#8c4620', 0.8)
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
add('drift_fg', 'sphere', (0.2, -7.35, -0.10), scale=(2.4, 0.55, 0.16), material=SNOW_BRIGHT, coll=coll)

# ================================================================== IZBA (all numbers from measured reference pixels)
WALL_TOP = 2.57
Y_FRONT = -0.21
LOG_R = 0.132; LOG_SP = 0.272
COURSES = [2.44 - i * LOG_SP for i in range(9)]          # top course centre .. bottom visible course

# ---- front wall logs (rounded horizontal beams, slight log-to-log colour variation)
for i, z in enumerate(COURSES):
    add('log_f', 'cyl', (-3.16, Y_FRONT + LOG_R, z), rot=(0, math.pi / 2, 0), scale=(LOG_R, LOG_R, 3.30), material=LOG_BLUE if i % 2 == 0 else LOG_BLUE2, coll=coll)

# ---- corner log-end column at X_END + side wall receding to the right (in shade)
X_END = 0.30
for i, z in enumerate(COURSES):
    dx = 0.014 if i % 2 else -0.010
    add('log_end', 'cyl', (X_END + dx, -0.255, z + 0.012), rot=(math.pi / 2, 0, 0), scale=(LOG_R * 1.02, LOG_R * 1.02, 0.165), material=LOG_END, coll=coll)
    add('log_end_c', 'cyl', (X_END + dx, -0.423, z + 0.012), rot=(math.pi / 2, 0, 0), scale=(LOG_R * 0.58, LOG_R * 0.58, 0.006), material=LOG_END2, coll=coll)
SIDE_YAW = 0.36; sdx, sdy = math.sin(SIDE_YAW), math.cos(SIDE_YAW)
for i, z in enumerate(COURSES):
    hl = 0.62 + (0.10 if i % 2 else 0.0)
    cx = 0.335 + sdx * hl; cy = -0.08 + sdy * hl
    add('log_s', 'cyl', (cx, cy, z), rot=(0, math.pi / 2, SIDE_YAW), scale=(LOG_R, LOG_R, hl), material=LOG_SIDE, coll=coll)

# ---- roof snow band (thick soft slab), red fascia under the right eave, rounded ridge
X_APEX = -2.569; Z_APEX = 4.318; SLOPE = 0.559; XE_R = 0.932; XE_L = -3.9
Z_EAVE_R = Z_APEX - SLOPE * (XE_R - X_APEX)
Y_BAND = -0.42; BAND_D = 0.48; BAND_T = 0.165
def add_barge(sgn, x_end):
    x0, z0 = X_APEX, Z_APEX
    x1 = x_end; z1 = Z_APEX - SLOPE * (x1 - X_APEX)
    ang = math.atan2(z0 - z1, abs(x1 - x0))
    L = math.hypot(x1 - x0, z1 - z0)
    cx = (x0 + x1) / 2; cz = (z0 + z1) / 2
    # keep the outer (upper) face on the outer roof line: shift down by half the vertical thickness
    tv = BAND_T / math.cos(ang)
    o = add('barge_snow', 'box', (cx, Y_BAND, cz - tv + 0.02), rot=(0, sgn * ang if sgn > 0 else (math.pi - ang), 0), scale=(L / 2 + 0.04, BAND_D, BAND_T), material=SNOW_ROOF, coll=coll)
    m = o.modifiers.new('bev', 'BEVEL'); m.width = 0.13; m.segments = 5
add_barge(1, XE_R)
add_barge(-1, XE_L)
# rounded ridge roll running front-to-back over the slab
rr = add('ridge_snow', 'cyl', (X_APEX, 3.08, Z_APEX - 0.115), rot=(math.pi / 2, 0, 0), scale=(0.175, 0.175, 3.98), material=SNOW_ROOF, coll=coll)
m = rr.modifiers.new('bev', 'BEVEL'); m.width = 0.05; m.segments = 3
# red fascia board under the right slope (visible below the snow tip)
rf = add('fascia', 'box', (0.60, Y_BAND + 0.36, Z_APEX - SLOPE * (0.60 - X_APEX) - 0.36), rot=(0, math.atan2(SLOPE, 1.0), 0), scale=(0.42, BAND_D - 0.04, 0.075), material=RED_TRIM, coll=coll)
m = rf.modifiers.new('bev', 'BEVEL'); m.width = 0.03; m.segments = 2

# ---- gable (orange vertical planks): base at WALL_TOP, apex at Z_GAPEX
Z_GAPEX = 4.20; HG = Z_GAPEX - WALL_TOP + 0.02; HW = HG / 0.64
add('gable', prism_mesh(), (X_APEX, 0.20, WALL_TOP - 0.02), rot=(0, 0, math.pi / 2), scale=(0.90, HW * 2, HG), material=GABLE_OR, coll=coll)

# ---- chimney (red brick, white pilaster stripes, snow cap)
chx = -0.66; chy = 1.20
add('chimney', 'box', (chx, chy, 3.52), scale=(0.287, 0.30, 1.06), material=BRICK, coll=coll)
for dxs in (-0.095, 0.085):
    add('ch_stripe', 'box', (chx + dxs, chy - 0.302, 3.52), scale=(0.032, 0.012, 1.05), material=WHITE, coll=coll)
cs = add('chimney_snow', 'box', (chx, chy - 0.01, 4.60), scale=(0.335, 0.345, 0.055), material=SNOW_ROOF, coll=coll)
m = cs.modifiers.new('bev', 'BEVEL'); m.width = 0.035; m.segments = 4

# ---- attic wheel window (white ring, 8 spokes, hub on darker orange recess)
ax, az = -2.293, 3.284
add('attic_disc', 'cyl', (ax, -0.262, az), rot=(math.pi / 2, 0, 0), scale=(0.340, 0.340, 0.020), material=ATTIC_BG, coll=coll)
ring = add('attic_ring', 'torus', (ax, -0.295, az), rot=(math.pi / 2, 0, 0), scale=(0.335, 0.335, 0.34), material=WHITE, coll=coll)
ring.data = torus_mesh(R=1.0, r=0.17)
for k in range(8):
    a = k * math.pi / 4 + math.pi / 2
    add('attic_spoke', 'box', (ax + math.cos(a) * 0.185, -0.285, az + math.sin(a) * 0.185), rot=(0, math.pi / 2 - a, 0), scale=(0.026, 0.030, 0.125), material=WHITE, coll=coll)
add('attic_hub', 'sphere', (ax, -0.300, az), scale=(0.070, 0.035, 0.070), material=WHITE, coll=coll)

# ---- main window (warm glow, sheer curtains, mullions, carved white frame, kokoshnik fan, geranium pots)
wx = -1.00; wz = 1.53; ww = 0.90; wh = 1.085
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
# kokoshnik fan arch (pale panel, radiating white ribs, bead row, blue ball)
kz = wz + wh / 2 + 0.045
add('kok_panel', 'cyl', (wx, -0.235, kz + 0.085), rot=(math.pi / 2, 0, 0), scale=(0.255, 0.255, 0.020), material=PALE, coll=coll)
a0, a1 = math.radians(18), math.radians(162)
for k in range(11):
    a = a0 + (a1 - a0) * k / 10.0
    add('arch_rib', 'box', (wx + 0.165 * math.cos(a), -0.262, kz + 0.085 + 0.165 * math.sin(a)), rot=(0, math.pi / 2 - a, 0), scale=(0.030, 0.030, 0.150), material=WHITE, coll=coll)
    bx = wx + 0.315 * math.cos(a); bz = kz + 0.085 + 0.315 * math.sin(a)
    add('arch_bead', 'sphere', (bx, -0.268, bz), scale=(0.040, 0.040, 0.040), material=WHITE, coll=coll)
    bx2 = wx + 0.225 * math.cos(a + 0.07); bz2 = kz + 0.085 + 0.225 * math.sin(a + 0.07)
    add('arch_bead2', 'sphere', (bx2, -0.275, bz2), scale=(0.026, 0.026, 0.026), material=WHITE, coll=coll)
for sx in (-1, 1):
    add('arch_side', 'box', (wx + sx * 0.42, -0.255, kz + 0.06), scale=(0.085, 0.08, 0.13), material=WHITE, coll=coll)
add('arch_ball', 'sphere', (wx + 0.01, -0.31, kz + 0.07), scale=(0.068, 0.060, 0.068), material=BALL_B, coll=coll)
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
add('door_seam', 'box', (dxc, -0.238, dh / 2 - 0.03), scale=(0.012, 0.006, dh / 2 - 0.10), material=mat('door_dk', '#7a2f16', 0.7), coll=coll)
for sgn in (-1, 1):
    px_ = dxc + sgn * 0.555
    add('door_pil', 'box', (px_, -0.25, 1.10), scale=(0.085, 0.075, 1.10), material=WHITE, coll=coll)
    add('door_pil_cap', 'box', (px_, -0.27, 2.255), scale=(0.125, 0.10, 0.055), material=WHITE, coll=coll)
add('door_lintel', 'box', (dxc, -0.26, 2.385), scale=(0.64, 0.09, 0.070), material=WHITE, coll=coll)
add('door_knob', 'sphere', (dxc + 0.30, -0.248, 1.12), scale=(0.034, 0.030, 0.034), material=BRASS, coll=coll)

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
NB = 15
for k in range(NB):
    bx = -3.45 + (0.045 + 3.45) * k / (NB - 1.0)
    bz = 2.415 + 0.012 * math.sin(k * 0.8)
    add('bulb', 'sphere', (bx, -0.335, bz), scale=(0.031, 0.026, 0.035), material=BULB, coll=coll)
    BULBS.append((bx, -0.40, bz))
icicles(coll, None, (0.10, -0.445, 2.52), (0.86, -0.445, 2.29), 17, r=0.026, h=0.40, seed=5)
icicles(coll, None, (0.86, -0.445, 2.29), (0.95, -0.445, 2.27), 3, r=0.020, h=0.18, seed=8)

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
make_halo('halo_win', (wx, -0.46, wz + 0.03), 0.98, 0.92, '#ffd6a8', 0.30, 2.8)
make_halo('halo_winL', (-3.95, -0.46, wz), 1.35, 1.0, '#ffd6a8', 0.24, 2.8)
for i, (bx, by, bz) in enumerate(BULBS):
    make_halo('halo_b%d' % i, (bx, by, bz), 0.115, 0.115, '#ffe4a4', 0.55, 2.0)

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
bush(0.52, fy - 0.05, 1.16, 1.05, 3)
# right fence in front of the small far granny
for k in range(6):
    px_ = 1.74 + k * 0.085
    add('picketR', 'box', (px_, -4.62, 0.55), scale=(0.055, 0.040, 0.28), material=BENCH_W, coll=coll)
    add('psnowR', 'sphere', (px_, -4.62, 0.855), scale=(0.050, 0.042, 0.032), material=SNOW_BRIGHT, coll=coll)
add('fence_railR', 'box', (1.96, -4.58, 0.70), scale=(0.32, 0.035, 0.045), material=BENCH_W2, coll=coll)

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

def fir_lacy(variant, lite=False):
    """Snow-laden lacy fir (height ~5.35): dark drooping branch pads + white snow pads tier by tier, thin spire with snow."""
    rng = random.Random(400 + variant * 29); vs = []; fs = []; mi = []
    if lite:
        return fir_lite(variant)
    us_vs, us_fs = _US
    def push(mat_i, a, dist, z, sx, sy, sz, droop, roll=0.0):
        base = len(vs); ca, sa = math.cos(a), math.sin(a); cd, sd = math.cos(droop), math.sin(droop)
        cr, sr = math.cos(roll), math.sin(roll)
        ox, oy = ca * dist, sa * dist
        for (x, y, zz) in us_vs:
            x1 = x * sx; y1 = y * sy; z1 = zz * sz
            y2 = y1 * cr - z1 * sr; z2 = y1 * sr + z1 * cr          # roll about radial axis
            x3 = x1 * cd + z2 * sd; z3 = -x1 * sd + z2 * cd          # droop: outer end goes down
            X = ox + x3 * ca - y2 * sa; Y = oy + x3 * sa + y2 * ca
            vs.append((X, Y, z + z3))
        for f in us_fs:
            fs.append(tuple(base + k for k in f)); mi.append(mat_i)
    # trunk
    push(2, 0.0, 0.0, 0.9, 0.13, 0.13, 1.0, 0.0)
    N = 21
    for k in range(N):
        u = k / (N - 1.0)
        z_k = 0.72 + 4.02 * (u ** 0.94)
        r_k = (1.30 * ((1.0 - u) ** 0.92) + 0.05) * (0.93 + 0.07 * math.sin(k * 2.3 + variant * 1.7))
        nb = 8 if r_k > 0.50 else 6
        off = k * 0.61 + rng.uniform(-0.25, 0.25)
        push(0, 0.0, 0.0, z_k - 0.06, r_k * 0.66, r_k * 0.66, 0.16 * r_k + 0.10, 0.0)   # core
        for j in range(nb):
            a = 2 * math.pi * j / nb + off + rng.uniform(-0.12, 0.12)
            L = r_k * rng.uniform(0.86, 1.14)
            droop = rng.uniform(0.34, 0.52)
            roll = rng.uniform(-0.25, 0.25)
            push(0, a, 0.50 * L, z_k, 0.56 * L, 0.20 * L + 0.05, 0.075 * L + 0.05, droop, roll)                 # green pad
            push(1, a, 0.47 * L, z_k + 0.050 + 0.030 * L, 0.50 * L, 0.155 * L + 0.035, 0.060 * L + 0.035, droop, roll)   # snow pad
            if rng.random() < 0.75:
                push(0, a + 0.06, 0.94 * L, z_k - 0.90 * L * math.sin(droop) - 0.01, 0.22 * L, 0.08 * L + 0.025, 0.05 * L + 0.03, droop * 1.15, roll)  # drooping tip
            if rng.random() < 0.45:
                push(1, a - 0.05, 0.80 * L, z_k - 0.70 * L * math.sin(droop) + 0.085, 0.17 * L, 0.06 * L + 0.02, 0.045 * L + 0.025, droop, roll)   # snow lump on tip
    # spire
    push(0, 0.0, 0.0, 5.02, 0.085, 0.085, 0.26, 0.0)
    push(1, 0.0, 0.0, 5.20, 0.060, 0.060, 0.19, 0.0)
    push(0, 0.0, 0.0, 4.86, 0.16, 0.16, 0.12, 0.0)
    me = bpy.data.meshes.new('firl_%d' % variant); me.from_pydata(vs, [], fs); me.update()
    me.materials.append(None); me.materials.append(None); me.materials.append(None)
    for p, m_ in zip(me.polygons, mi):
        p.material_index = m_; p.use_smooth = True
    return me

def fir_lite(variant):
    """Cheap fir for mid/far rows: fewer tiers, single pad per branch, no tip details."""
    rng = random.Random(700 + variant * 31); vs = []; fs = []; mi = []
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
    push(2, 0.0, 0.0, 0.9, 0.13, 0.13, 1.0, 0.0)
    N = 9
    for k in range(N):
        u = k / (N - 1.0)
        z_k = 0.80 + 3.85 * (u ** 0.94)
        r_k = (1.30 * ((1.0 - u) ** 0.92) + 0.06) * (0.93 + 0.07 * math.sin(k * 2.3 + variant * 1.7))
        nb = 6 if r_k > 0.45 else 5
        off = k * 0.61 + rng.uniform(-0.25, 0.25)
        push(0, 0.0, 0.0, z_k - 0.06, r_k * 0.66, r_k * 0.66, 0.16 * r_k + 0.10, 0.0)
        for j in range(nb):
            a = 2 * math.pi * j / nb + off + rng.uniform(-0.12, 0.12)
            L = r_k * rng.uniform(0.86, 1.14)
            droop = rng.uniform(0.34, 0.52); roll = rng.uniform(-0.25, 0.25)
            push(0, a, 0.50 * L, z_k, 0.56 * L, 0.20 * L + 0.05, 0.075 * L + 0.05, droop, roll)
            push(1, a, 0.47 * L, z_k + 0.050 + 0.030 * L, 0.50 * L, 0.155 * L + 0.035, 0.060 * L + 0.035, droop, roll)
    push(0, 0.0, 0.0, 5.02, 0.085, 0.085, 0.26, 0.0)
    push(1, 0.0, 0.0, 5.20, 0.060, 0.060, 0.19, 0.0)
    me = bpy.data.meshes.new('firl_%d_l' % variant); me.from_pydata(vs, [], fs); me.update()
    me.materials.append(None); me.materials.append(None); me.materials.append(None)
    for p, m_ in zip(me.polygons, mi):
        p.material_index = m_; p.use_smooth = True
    return me

_FDM = {}
def get_fir(variant, lite=False):
    key = (variant, lite)
    if key not in _FDM:
        _FDM[key] = fir_lacy(variant, lite)
    return _FDM[key]
_FM = {}
def fogmats(f):
    f = round(f, 2); t = min(1.0, f / 0.62)
    g = mixc('#12332d', '#b98cb4', t * 0.96); s = mixc('#f4eff7', '#ddb6d3', 0.06 + t * 0.86)
    return (mat('fl_g_%.2f' % f, g, 0.88, spec=0.10, bump=(9, 0.5)), mat('fl_s_%.2f' % f, s, 0.55, spec=0.28), mat('fl_t_%.2f' % f, mixc('#4a2e22', '#b98cb4', t), 0.9))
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

# --- hero firs right of the izba (crisp, dark, snow-laden)  (reference pixel top: x, y)
HERO = [(423, 96, 3.95, 0.0, 0, 0.5, 1.00), (500, 108, 4.65, 0.02, 1, 1.7, 0.95), (540, 118, 4.85, 0.03, 2, 2.6, 0.95),
        (372, 128, 4.95, 0.04, 2, 0.9, 0.95), (330, 136, 5.30, 0.06, 0, 2.2, 0.95), (566, 134, 5.05, 0.05, 1, 3.4, 0.92),
        (392, 150, 5.60, 0.08, 1, 1.1, 0.95), (462, 148, 5.55, 0.08, 0, 2.9, 0.95)]
for (px, pt, y, fog, v, rz, mu) in HERO:
    place_fir(px, pt, y, fog, v, rz, mu)
# --- mid-distance firs (behind the roof left, behind the hero cluster), pink-mauve
MID = [(150, 108, 7.0, 0.20, 0, 1.1, 1.0), (184, 124, 7.7, 0.26, 1, 2.3, 1.0), (213, 128, 8.0, 0.28, 2, 0.3, 1.0),
       (120, 134, 8.3, 0.30, 2, 0.8, 1.0), (300, 150, 8.2, 0.30, 1, 1.8, 1.0), (270, 143, 8.6, 0.32, 0, 2.9, 0.95),
       (318, 144, 8.7, 0.34, 0, 1.0, 0.95), (388, 128, 8.4, 0.32, 2, 2.0, 0.95), (452, 124, 8.0, 0.30, 0, 1.4, 0.95),
       (476, 136, 8.5, 0.34, 1, 0.2, 0.95), (348, 142, 8.8, 0.35, 1, 2.5, 0.95), (560, 140, 8.6, 0.35, 2, 1.2, 0.92)]
for (px, pt, y, fog, v, rz, mu) in MID:
    place_fir(px, pt, y, fog, v, rz, mu, lite=True)
# --- far fogged rows (pink haze): short tops spread over the skyline
rng = random.Random(21)
for ri, (y, fog) in enumerate([(13.0, 0.52), (17.0, 0.59)]):
    step = 40 if ri == 0 else 46
    for px in range(-20, 610, step):
        pxj = px + rng.uniform(-step * 0.3, step * 0.3)
        py = rng.uniform(118, 150) if ri < 1 else rng.uniform(124, 156)
        yj = y + rng.uniform(-1.0, 1.0)
        place_fir(pxj, py, yj, fog, rng.randint(0, 2), rng.uniform(0, 6.28), rng.uniform(0.90, 1.06), lite=True)

# ================================================================== CHARACTERS: four seated grannies + far g5
GS = 0.488
def gout(px, y=-6.62):
    return (unp(px, 600, y).x, y, 0.0)
# arms: (rx, out, bend, yaw) solved by forward-kinematics against measured mitten pixels of the reference
g1 = make_grandma_seated('g1', ccoll, gout(115.5), rotz=0.0, coat='#2f8a9e', scarf='#f2b23a', mitten='#ffc93c', glasses=False, hair='#f6d890', smile=2, eye_col='#3f78d0', brow='#9a5a22', band='#1f5a78', scale=GS, head_yaw=0.06)
pose_grandma(g1, 'R', -0.23, 0.05, -0.95, 1.44); pose_grandma(g1, 'L', -0.60, 0.14, -2.08, 1.19)
g2 = make_grandma_seated('g2', ccoll, gout(219), rotz=-0.36, coat='#ab3ba0', scarf='#ec3a3e', mitten='#ee3a40', glasses=True, hair='#c8642a', smile=2, eye_col='#3f78d0', brow='#9a4a1e', band='#b21f56', scale=GS, head_yaw=-0.30, lap=True)
pose_grandma(g2, 'R', -1.10, 0.05, -1.19, 1.55); pose_grandma(g2, 'L', -0.38, 0.09, -0.95, 0.96)
g3 = make_grandma_seated('g3', ccoll, gout(337), rotz=0.0, coat='#d62a3a', scarf='#7fb0e0', mitten='#3f8fdc', glasses=False, hair='#f0e8e0', smile=2, eye_col='#3f78d0', brow='#8a7a70', band='#2a4f96', scale=GS, head_yaw=0.10)
pose_grandma(g3, 'R', -0.28, 0.05, -0.95, 0.81); pose_grandma(g3, 'L', -0.45, 0.07, -2.04, 0.89)
g4 = make_grandma_seated('g4', ccoll, gout(454), rotz=-0.28, coat='#4f78b4', scarf='#ec93aa', mitten='#f79ab4', glasses=True, hair='#f2e6dc', smile=1, eye_col='#3f78d0', brow='#9a8a80', band='#c25a86', scale=GS, head_yaw=-0.20, lap=True)
pose_grandma(g4, 'R', -0.71, 0.10, -2.10, 0.92); pose_grandma(g4, 'L', -0.38, 0.05, -0.95, 1.01)
# 5th small granny peeking behind the right fence
g5 = make_grandma('g5', ccoll, (1.86, -4.90, 0.0), rotz=0.28, coat='#5a72c8', scarf='#f5a03a', mitten='#f5a03a', glasses=False, hair='#f4dfa6', smile=1, scale=0.575)
g5['armL'].rotation_euler = Euler((-0.45, -0.30, 0.0)); g5['armR'].rotation_euler = Euler((-0.45, 0.30, 0.0))

# soft contact shadows (translucent violet blobs) under bench and boots — real sun shadows do the rest
SHADOW = mat('soft_shadow', '#4d4386', 0.95, alpha=0.26)
SHADOW2 = mat('soft_shadow2', '#4d4386', 0.95, alpha=0.14)
add('sh_bench', 'sphere', (0.28, -6.22, 0.035), rot=(0, 0, -0.42), scale=(1.50, 0.52, 0.012), material=SHADOW, coll=coll)
add('sh_bench2', 'sphere', (0.55, -6.05, 0.032), rot=(0, 0, -0.42), scale=(1.75, 0.62, 0.012), material=SHADOW2, coll=coll)
for gx_ in (-0.85, -0.34, 0.25, 0.83):
    add('sh_g', 'sphere', (gx_ + 0.10, -6.58, 0.040), rot=(0, 0, -0.45), scale=(0.24, 0.16, 0.012), material=SHADOW, coll=coll)

log('chars done')
# ------------------------------------------------------------------ ink outlines (Freestyle, characters only)
if not args.nostyle:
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
