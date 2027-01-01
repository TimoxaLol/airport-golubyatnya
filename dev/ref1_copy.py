"""Layout-faithful recreation of reference frame ref1 (four grannies on the bench in front of the blue izba).
Usage: blender-headless -b --python dev/ref1_copy.py -- --out /tmp/pv/ref1.jpg [--size 576x1024] [--samples 24]
All key elements are placed by un-projecting measured pixel positions of the reference frame through the camera.
Style: bright saturated toy look, pink-lilac gradient sky, thin dark ink outlines on characters, pink haze on far firs,
warm window glow with halos, snow ground with soft violet shadows."""
import sys, os, math, random, argparse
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
from core import add, empty, mat, tex_mat, hx, torus_mesh, cone_mesh, prism_mesh, make_grid_mesh
from sets import icicles
from cast import make_grandma

W, H = [int(x) for x in args.size.split('x')]
sc.render.engine = 'CYCLES'; sc.cycles.samples = args.samples; sc.cycles.use_denoising = True; sc.render.use_persistent_data = False
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 10
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 93
sc.render.filepath = args.out
try:
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
except Exception:
    pass
sc.view_settings.exposure = 0.50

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

# ------------------------------------------------------------------ world: pink-lilac gradient sky
wd = bpy.data.worlds.new('W'); sc.world = wd; wd.use_nodes = True
nt = wd.node_tree; bg = nt.nodes['Background']
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange')
ramp = nt.nodes.new('ShaderNodeValToRGB')
nt.links.new(tc.outputs['Generated'], sep.inputs['Vector']); nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
mr.inputs['From Min'].default_value = -0.02; mr.inputs['From Max'].default_value = 0.42; nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
cr = ramp.color_ramp; cr.elements[0].position = 0.0; cr.elements[0].color = hx('#ffa8d2')
cr.elements[1].position = 1.0; cr.elements[1].color = hx('#8c68dc')
e = cr.elements.new(0.35); e.color = hx('#e490d8')
nt.links.new(ramp.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.45

# ------------------------------------------------------------------ lights
def sun(name, direction, energy, color, angle_deg=6.0, shadow=True):
    ld = bpy.data.lights.new(name, 'SUN'); ld.energy = energy; ld.color = hx(color)[:3]; ld.angle = math.radians(angle_deg); ld.use_shadow = shadow
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o)
    o.rotation_euler = Vector(direction).normalized().to_track_quat('-Z', 'Y').to_euler()
    return o
sun('key', (0.62, 0.22, -0.75), 3.9, '#fff2e2', 4.5, True)       # warm key from upper-left-front: crisp soft shadows fall right-back
sun('fill', (-0.18, 0.80, -0.56), 0.75, '#ffd9c8', 26.0, False)   # gentle warm front fill
sun('cool', (-0.42, 0.42, -0.80), 0.45, '#b9a6ff', 34.0, False)   # violet sky fill

def point_light(name, loc, energy, color, radius=0.4):
    ld = bpy.data.lights.new(name, 'POINT'); ld.energy = energy; ld.color = hx(color)[:3]; ld.shadow_soft_size = radius
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    return o
point_light('winspill', (-1.0, -1.05, 1.35), 70.0, '#ffb050', 0.65)
point_light('winspill2', (-1.0, -1.9, 0.5), 26.0, '#ffb866', 0.8)

# ------------------------------------------------------------------ collections + materials
coll = bpy.data.collections.new('scene'); sc.collection.children.link(coll)
ccoll = bpy.data.collections.new('chars'); sc.collection.children.link(ccoll)
TN = C.TEX_NORM
SNOW_BRIGHT = tex_mat('snow_ref', 'snow_02', scale=0.85, tint='#fff6ff', rough=0.70, rough_mul=0.72, nstr=0.13, value=2.25, space='world')
SNOW_ROOF = tex_mat('snow_roof', 'snow_02', scale=0.9, tint='#ffffff', rough=0.70, rough_mul=0.76, nstr=0.13, value=2.90, space='world')
LOG_BLUE = tex_mat('log_blue_ref', 'wood_table_worn', scale=1.35, tint='#315cbe', rough=0.58, rough_mul=0.86, nstr=0.80, space='world', value=2.5, norm=TN.get('wood_table_worn', 1.0), tint_sat=1.18)
LOG_END = tex_mat('log_end', 'wood_table_worn', scale=2.2, tint='#3a64c4', rough=0.50, rough_mul=0.86, nstr=0.6, space='world', value=2.35, norm=TN.get('wood_table_worn', 1.0), tint_sat=1.15)
LOG_SIDE = tex_mat('log_side', 'wood_table_worn', scale=1.35, tint='#294a9e', rough=0.60, rough_mul=0.86, nstr=0.80, space='world', value=2.0, norm=TN.get('wood_table_worn', 1.0), tint_sat=1.1)
GABLE_OR = tex_mat('gable_ref', 'wood_plank_wall', scale=1.0, tint='#f08a42', rough=0.62, rough_mul=0.95, nstr=0.30, space='world', rotz=math.pi / 2, value=2.9, norm=TN.get('wood_plank_wall', 0.55), tint_sat=1.12)
WHITE = mat('white_ref', '#fdf6ec', 0.38, coat=0.3, spec=0.5)
RED_TRIM = mat('red_trim', '#c8472e', 0.5, spec=0.4)
DOOR_W = tex_mat('door_ref', 'wood_plank_wall', scale=1.9, tint='#cf5f28', rough=0.58, rough_mul=0.9, nstr=0.8, space='world', rotz=math.pi / 2, value=2.9, norm=TN.get('wood_plank_wall', 1.0), tint_sat=1.1)
DOOR_DK = mat('door_dk', '#a84a1e', 0.7)
BENCH_W = tex_mat('bench_ref', 'wood_table_worn', scale=2.3, tint='#c25a26', rough=0.50, rough_mul=0.82, nstr=0.5, space='world', value=2.8, norm=TN.get('wood_table_worn', 1.0), tint_sat=1.05)
BENCH_W2 = tex_mat('bench_ref2', 'wood_table_worn', scale=2.3, tint='#96461e', rough=0.50, rough_mul=0.82, nstr=0.5, space='world', value=2.4, norm=TN.get('wood_table_worn', 1.0))
BRICK = tex_mat('brick_ref', 'red_bricks_04', scale=3.2, tint='#ee5230', rough=0.7, rough_mul=0.9, nstr=0.5, space='world', rotz=0.0, value=2.9, norm=TN.get('red_bricks_04', 0.6), tint_sat=1.1)
WIN_GLOW = mat('win_glow', '#ffd684', 0.4, emit='#ffb455', es=2.3)
WIN_CORE = mat('win_core', '#fff2d2', 0.4, emit='#ffdf9c', es=3.4)
CURTAIN = mat('curtain', '#fff3e6', 0.8, emit='#ffd9ae', es=0.65)
BULB = mat('bulb_ref', '#fff3d0', 0.3, emit='#ffedc0', es=30.0)
ATTIC_BG = mat('attic_bg', '#8a4526', 0.8)
TERRA = mat('terra', '#d65a2c', 0.7)
LEAF = mat('leaf_ref', '#2f8a4a', 0.8)
FLOWER = mat('flower_ref', '#f43a46', 0.55, coat=0.2)
BALL_B = mat('ball_blue', '#8fb4ec', 0.4, coat=0.4)
BRASS = mat('brass_ref', '#f0b040', 0.3, metal=0.8)
BERRY = mat('berry', '#e0242e', 0.35, coat=0.4)
PIELOG = mat('pie_log', '#1d4a46', 0.85)

# ------------------------------------------------------------------ ground + snow drifts near the house
def gfn(x, y):
    return 0.035 * math.sin(x * 0.5) * math.cos(y * 0.4)
gm = make_grid_mesh('ground', 70, 90, 120, gfn); gm.materials.append(SNOW_BRIGHT)
go = bpy.data.objects.new('ground', gm); coll.objects.link(go)
for (x, y, sx, sy, sz) in [(-2.9, -0.30, 1.0, 0.42, 0.24), (-1.8, -0.34, 1.0, 0.42, 0.22), (-0.6, -0.36, 1.0, 0.42, 0.26), (0.35, -0.34, 0.6, 0.42, 0.24),
                           (-3.8, -0.30, 0.8, 0.42, 0.22)]:
    add('drift', 'sphere', (x, y, 0.0), scale=(sx, sy, sz), material=SNOW_BRIGHT, coll=coll)
add('driftR', 'sphere', (0.95, 0.4, 0.0), scale=(1.3, 0.8, 0.30), material=SNOW_BRIGHT, coll=coll)

# ------------------------------------------------------------------ izba
X_APEX = -2.50; Z_APEX = 4.02; SLOPE = 0.565; XE_R = 0.88; XE_L = -5.88
WALL_TOP = 2.46
Z_EAVE = Z_APEX - SLOPE * (XE_R - X_APEX)
Y_BAND = -0.35          # front plane of the roof snow band

# ---- wall log-end column at the right corner + side wall
X_END = 0.18            # centre x of the log-end drums
for i in range(11):
    z = 0.14 + i * 0.243
    stag = 0.11 if i % 2 else 0.0
    rad = 0.158
    # log end drum facing the camera (short cylinder along Y)
    add('log_end', 'cyl', (X_END + (0.11 if i % 2 else 0.0), -0.20, z), rot=(math.pi / 2, 0, 0), scale=(rad, rad, 0.22), material=LOG_END, coll=coll)
    add('log_end_cap', 'cyl', (X_END + (0.11 if i % 2 else 0.0), -0.425, z), rot=(math.pi / 2, 0, 0), scale=(rad * 0.72, rad * 0.72, 0.012), material=LOG_BLUE, coll=coll)
# side wall logs receding to the right of the corner column (in shade)
for i in range(11):
    z = 0.14 + i * 0.243 + (0.12 if i % 2 else 0.0)
    add('log_side', 'cyl', (X_END + 0.22, 3.15, z), rot=(math.pi / 2, 0, 0), scale=(0.150, 0.150, 3.3), material=LOG_SIDE, coll=coll)
# front wall logs from the left frame edge to the corner column
for i in range(11):
    z = 0.14 + i * 0.243
    add('log_f', 'cyl', (-2.95, -0.02, z), rot=(0, math.pi / 2, 0), scale=(0.150, 0.150, 3.05), material=LOG_BLUE, coll=coll)

# ---- gable (orange vertical planks) + roof snow band
gx_c = (XE_L + XE_R) / 2; gx_w = XE_R - XE_L
add('gable', prism_mesh(), (gx_c, 2.42, WALL_TOP - 0.10), rot=(0, 0, math.pi / 2), scale=(5.3, gx_w, Z_APEX - WALL_TOP + 0.10), material=GABLE_OR, coll=coll)
def barge(sgn):
    x0, z0 = X_APEX, Z_APEX + 0.02
    x1, z1 = (XE_R + 0.02, Z_EAVE) if sgn > 0 else (XE_L - 0.02, Z_EAVE)
    ang = math.atan2(z0 - z1, abs(x1 - x0))
    L = math.hypot(x1 - x0, z1 - z0) + 0.34
    cx = (x0 + x1) / 2; cz = (z0 + z1) / 2 + 0.03
    o = add('barge_snow', 'box', (cx, Y_BAND + 0.24, cz), rot=(0, sgn * ang, 0), scale=(L - 0.14, 0.98, 0.35), material=SNOW_ROOF, coll=coll)
    m = o.modifiers.new('bev', 'BEVEL'); m.width = 0.145; m.segments = 5
    # red fascia board peeking under the snow at the eave end
    fx = x0 + 0.84 * (x1 - x0); fz = z0 + 0.84 * (z1 - z0) - 0.25
    add('fascia', 'box', (fx, Y_BAND + 0.34, fz), rot=(0, sgn * ang, 0), scale=(0.62, 0.80, 0.11), material=RED_TRIM, coll=coll)
barge(1); barge(-1)
# ridge snow roll (does not stick out in front of the band)
add('ridge_snow', 'cyl', (X_APEX, 3.50, Z_APEX + 0.14), rot=(math.pi / 2, 0, 0), scale=(0.21, 0.21, 3.80), material=SNOW_ROOF, coll=coll)
# right roof slope surface behind the band
add('roof_plane', prism_mesh(), (gx_c, 3.75, WALL_TOP - 0.04), rot=(0, 0, math.pi / 2), scale=(6.6, gx_w + 0.05, Z_APEX - WALL_TOP - 0.02), material=SNOW_ROOF, coll=coll)
# red gable-edge board under the right band near the wall top

# chimney (red brick with vertical white pilaster stripes, snow cap)
chx = -0.77; chy = 1.55
add('chimney', 'box', (chx, chy, 3.80), scale=(0.50, 0.48, 1.50), material=BRICK, coll=coll)
for dxs in (-0.13, 0.13):
    add('ch_stripe', 'box', (chx + dxs, chy - 0.245, 3.80), scale=(0.035, 0.02, 1.48), material=WHITE, coll=coll)
cs = add('chimney_snow', 'box', (chx, chy - 0.02, 4.585), scale=(0.68, 0.64, 0.16), material=SNOW_ROOF, coll=coll)
m = cs.modifiers.new('bev', 'BEVEL'); m.width = 0.07; m.segments = 4
add('chimney_snow2', 'sphere', (chx, chy - 0.02, 4.66), scale=(0.30, 0.27, 0.10), material=SNOW_ROOF, coll=coll)

# attic wheel window (white ring + 8 spokes on a darker orange recess)
ax, az = -2.34, 3.29
add('attic_disc', 'cyl', (ax, -0.262, az), rot=(math.pi / 2, 0, 0), scale=(0.300, 0.300, 0.022), material=ATTIC_BG, coll=coll)
ring = add('attic_ring', 'torus', (ax, -0.30, az), rot=(math.pi / 2, 0, 0), scale=(0.335, 0.335, 0.30), material=WHITE, coll=coll)
ring.data = torus_mesh(R=1.0, r=0.17)
for k in range(8):
    a = k * math.pi / 8
    add('attic_spoke', 'box', (ax, -0.295, az), rot=(0, a, 0), scale=(0.036, 0.04, 0.60), material=WHITE, coll=coll)
add('attic_hub', 'sphere', (ax, -0.315, az), scale=(0.085, 0.04, 0.085), material=WHITE, coll=coll)

# ---- main window (warm glow, curtains, mullions, carved white frame, kokoshnik fan, geranium pots)
wx = -1.04; wz = 1.50; ww = 0.92; wh = 1.11
add('win_glow', 'box', (wx, -0.215, wz), scale=(ww, 0.03, wh), material=WIN_GLOW, coll=coll)
add('win_core', 'box', (wx - 0.03, -0.232, wz + 0.05), scale=(0.46, 0.02, 0.66), material=WIN_CORE, coll=coll)
for sgn in (-1, 1):
    add('curtain', 'box', (wx + sgn * 0.345, -0.238, wz), scale=(0.17, 0.03, wh), material=CURTAIN, coll=coll)
add('curtain_top', 'box', (wx, -0.238, wz + wh / 2 - 0.07), scale=(ww, 0.03, 0.14), material=CURTAIN, coll=coll)
add('win_mv', 'box', (wx, -0.262, wz), scale=(0.05, 0.05, wh), material=WHITE, coll=coll)
add('win_mh', 'box', (wx, -0.262, wz + 0.10), scale=(ww, 0.05, 0.05), material=WHITE, coll=coll)
for sgn in (-1, 1):
    px_ = wx + sgn * (ww / 2 + 0.075)
    add('win_pil', 'box', (px_, -0.24, 1.52), scale=(0.115, 0.16, 1.16), material=WHITE, coll=coll)
    add('win_pil_cap', 'box', (px_, -0.27, 2.115), scale=(0.185, 0.22, 0.09), material=WHITE, coll=coll)
    add('win_pil_base', 'box', (px_, -0.27, 0.925), scale=(0.185, 0.22, 0.08), material=WHITE, coll=coll)
add('win_lintel', 'box', (wx, -0.26, 2.145), scale=(ww + 0.44, 0.20, 0.12), material=WHITE, coll=coll)
add('win_sill', 'box', (wx, -0.31, 0.885), scale=(ww + 0.50, 0.34, 0.095), material=WHITE, coll=coll)
add('win_apron', 'box', (wx, -0.26, 0.79), scale=(ww + 0.22, 0.12, 0.075), material=WHITE, coll=coll)
for k in range(7):
    add('apron_bead', 'sphere', (wx - 0.42 + 0.14 * k, -0.33, 0.725), scale=(0.036, 0.030, 0.036), material=WHITE, coll=coll)
# kokoshnik fan arch
a0, a1 = math.radians(20), math.radians(160)
for k in range(11):
    a = a0 + (a1 - a0) * k / 10.0
    px_ = wx + 0.375 * math.cos(a); pz_ = 2.17 + 0.385 * math.sin(a)
    add('arch_seg', 'box', (px_, -0.25, pz_), rot=(0, -(a - math.pi / 2), 0), scale=(0.17, 0.10, 0.085), material=WHITE, coll=coll)
    bx = wx + 0.475 * math.cos(a); bz = 2.17 + 0.485 * math.sin(a)
    add('arch_bead', 'sphere', (bx, -0.27, bz), scale=(0.044, 0.044, 0.044), material=WHITE, coll=coll)
for sx in (-1, 1):
    add('arch_side', 'box', (wx + sx * 0.50, -0.25, 2.25), scale=(0.11, 0.11, 0.17), material=WHITE, coll=coll)
add('arch_ball', 'sphere', (wx + 0.02, -0.34, 2.20), scale=(0.075, 0.07, 0.075), material=BALL_B, coll=coll)
# geranium pots on the sill
for dxp in (-0.26, 0.14):
    fx = wx + dxp; fz = 0.945
    add('pot', 'cone', (fx, -0.33, fz), scale=(0.062, 0.062, 0.085), material=TERRA, coll=coll).data = cone_mesh(r_top=0.72)
    add('pot_rim', 'torus', (fx, -0.33, fz + 0.085), scale=(0.047, 0.047, 0.40), material=TERRA, coll=coll).data = torus_mesh(R=1.0, r=0.30)
    add('foliage', 'sphere', (fx, -0.33, fz + 0.155), scale=(0.082, 0.060, 0.070), material=LEAF, coll=coll)
    for (ddx, ddz) in [(-0.045, 0.050), (0.046, 0.045), (0.0, 0.090), (-0.020, 0.095), (0.030, 0.085)]:
        add('bloom', 'sphere', (fx + ddx, -0.370, fz + 0.155 + ddz), scale=(0.038, 0.032, 0.034), material=FLOWER, coll=coll)

# ---- door
dxc = -2.41; dw = 0.82; dh = 1.96
add('door', 'box', (dxc, -0.18, 0.03 + dh / 2), scale=(dw, 0.07, dh), material=DOOR_W, coll=coll)
for sgn in (-1, 1):
    px_ = dxc + sgn * (dw / 2 + 0.065)
    add('door_pil', 'box', (px_, -0.24, 1.01), scale=(0.115, 0.16, 1.96), material=WHITE, coll=coll)
    add('door_pil_cap', 'box', (px_, -0.27, 2.02), scale=(0.185, 0.22, 0.09), material=WHITE, coll=coll)
add('door_lintel', 'box', (dxc, -0.26, 2.08), scale=(dw + 0.42, 0.20, 0.13), material=WHITE, coll=coll)
add('door_knob', 'sphere', (dxc + 0.29, -0.25, 0.95), scale=(0.04, 0.035, 0.04), material=BRASS, coll=coll)

# ---- left frame edge: sliver of the second window + its right pilaster
add('pil_L', 'box', (-3.07, -0.24, 1.52), scale=(0.115, 0.16, 1.16), material=WHITE, coll=coll)
add('pil_L_cap', 'box', (-3.07, -0.27, 2.115), scale=(0.185, 0.22, 0.09), material=WHITE, coll=coll)
add('pil_L_base', 'box', (-3.07, -0.27, 0.925), scale=(0.185, 0.22, 0.08), material=WHITE, coll=coll)
add('winL_glow', 'box', (-3.80, -0.215, 1.50), scale=(1.15, 0.03, 1.11), material=WIN_GLOW, coll=coll)
add('winL_lintel', 'box', (-3.95, -0.26, 2.145), scale=(1.60, 0.20, 0.12), material=WHITE, coll=coll)
add('winL_sill', 'box', (-3.95, -0.31, 0.885), scale=(1.70, 0.34, 0.095), material=WHITE, coll=coll)

# ---- garland bulbs along the wall top + icicles under the right eave
BULBS = []
for k in range(15):
    bx = -3.12 + 3.52 * k / 14.0
    bz = 2.235 + 0.025 * math.sin(k * 0.9) - 0.02 * ((k - 7) / 7.0) ** 2
    add('bulb', 'sphere', (bx, -0.34, bz), scale=(0.036, 0.030, 0.043), material=BULB, coll=coll)
    BULBS.append((bx, -0.40, bz))
add('eave_cap', 'sphere', (XE_R - 0.12, Y_BAND + 0.24, Z_EAVE + 0.20), scale=(0.24, 0.42, 0.17), material=SNOW_ROOF, coll=coll)
icicles(coll, None, (0.42, -0.66, 2.36), (0.86, -0.66, 2.27), 11, r=0.030, h=0.40, seed=5)
icicles(coll, None, (0.88, -0.66, 2.25), (1.02, -0.66, 2.22), 4, r=0.024, h=0.20, seed=8)

# ------------------------------------------------------------------ additive glow halos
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
make_halo('halo_win', (wx, -0.50, wz + 0.04), 1.15, 1.05, '#ffd18f', 0.55, 2.8)
make_halo('halo_winL', (-3.9, -0.50, 1.5), 1.6, 1.2, '#ffd18f', 0.4, 2.8)
for i, (bx, by, bz) in enumerate(BULBS):
    make_halo('halo_b%d' % i, (bx, by, bz), 0.15, 0.15, '#ffe4a4', 0.95, 2.0)

# ------------------------------------------------------------------ bench (orange wood, spans x -1.45..1.47)
bx_c = 0.01; bz_seat = 0.365
by_s = -5.84; by_b = -5.50
add('seat', 'box', (bx_c, by_s, bz_seat - 0.035), scale=(2.92, 0.50, 0.07), material=BENCH_W, coll=coll)
add('seat_front', 'box', (bx_c, by_s - 0.26, bz_seat - 0.065), scale=(2.92, 0.055, 0.115), material=BENCH_W, coll=coll)
add('apron', 'box', (bx_c, by_s - 0.22, bz_seat - 0.155), scale=(2.84, 0.05, 0.095), material=BENCH_W2, coll=coll)
for z, hh in [(0.625, 0.115), (0.80, 0.115)]:
    add('slat', 'box', (bx_c, by_b, z), scale=(2.84, 0.055, hh), material=BENCH_W, coll=coll)
add('toprail', 'box', (bx_c, by_b - 0.005, 1.015), scale=(2.92, 0.10, 0.115), material=BENCH_W, coll=coll)
for px_ in (-1.45, 1.47):
    add('bpost', 'box', (px_, by_b + 0.01, 0.52), scale=(0.095, 0.09, 1.04), material=BENCH_W2, coll=coll)
    add('armtop', 'box', (px_, by_s - 0.02, 0.605), scale=(0.095, 0.56, 0.075), material=BENCH_W, coll=coll)
    add('armpost', 'box', (px_, by_s - 0.275, 0.30), scale=(0.085, 0.085, 0.60), material=BENCH_W2, coll=coll)
for px_ in (-1.38, -0.50, 0.50, 1.40):
    add('leg', 'box', (px_, by_s - 0.14, 0.15), scale=(0.095, 0.095, 0.30), material=BENCH_W2, coll=coll)
# soft snow cap on the left part of the top rail
add('rail_snow', 'sphere', (-1.36, by_b - 0.02, 1.085), scale=(0.20, 0.075, 0.055), material=SNOW_BRIGHT, coll=coll)
add('rail_snow2', 'sphere', (1.40, by_b - 0.02, 1.085), scale=(0.14, 0.075, 0.05), material=SNOW_BRIGHT, coll=coll)

# ------------------------------------------------------------------ picket fences + berry bush + far right fence
fy = -4.95
for k in range(9):
    px_ = 0.24 + k * 0.082
    add('picket', 'box', (px_, fy, 0.62), scale=(0.070, 0.045, 0.50), material=BENCH_W, coll=coll)
    add('psnow', 'sphere', (px_, fy, 0.885), scale=(0.045, 0.042, 0.036), material=SNOW_BRIGHT, coll=coll)
add('fence_rail', 'box', (0.57, fy + 0.04, 0.70), scale=(0.86, 0.045, 0.06), material=BENCH_W2, coll=coll)
# berry bush (left of the fence)
def bush(cx, cy, cz, s, seed):
    rng_ = random.Random(seed)
    add('bush_core', 'sphere', (cx, cy, cz), scale=(0.16 * s, 0.10 * s, 0.13 * s), material=LEAF, coll=coll)
    for _ in range(7):
        a = rng_.uniform(0, 6.28); rr = rng_.uniform(0.03, 0.19) * s
        add('berry', 'sphere', (cx + math.cos(a) * rr, cy - 0.07, cz + rng_.uniform(-0.07, 0.13) * s), scale=(0.030, 0.030, 0.030), material=BERRY, coll=coll)
    for _ in range(5):
        a = rng_.uniform(0, 6.28); rr = rng_.uniform(0.05, 0.20) * s
        add('bleaf', 'sphere', (cx + math.cos(a) * rr, cy - 0.04, cz + rng_.uniform(-0.08, 0.10) * s), rot=(0, rng_.uniform(-1, 1), 0), scale=(0.075 * s, 0.022, 0.032 * s), material=LEAF, coll=coll)
bush(0.10, fy - 0.10, 0.98, 1.0, 3)
# right fence in front of the small far granny
for k in range(8):
    px_ = 1.46 + k * 0.085
    add('picketR', 'box', (px_, -4.55, 0.58), scale=(0.07, 0.045, 0.52), material=BENCH_W, coll=coll)
    add('psnowR', 'sphere', (px_, -4.55, 0.86), scale=(0.046, 0.042, 0.036), material=SNOW_BRIGHT, coll=coll)
add('fence_railR', 'box', (1.78, -4.50, 0.66), scale=(0.85, 0.045, 0.06), material=BENCH_W2, coll=coll)

# ------------------------------------------------------------------ firs with distance fog (pink-lilac haze)
def mixc(c1, c2, f):
    a = hx(c1); b = hx(c2); return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f, 1.0)
def fir_dense(variant):
    """11 drooping tiers: dark teal branch cone with a thick white snow pillow sitting on top (height ~4.85, base radius ~1.25)."""
    rng = random.Random(300 + variant * 23); vs = []; fs = []; mi = []
    def tier(r, zc, k, seg):
        base = len(vs)
        for s in range(seg):
            a = 2 * math.pi * s / seg + 0.13 * k
            rr = r * ((0.86 + 0.24 * rng.random()) if s % 2 else (0.66 + 0.18 * rng.random()))
            zz = zc - 0.40 - 0.08 * rng.random() - 0.06 * (1 if s % 2 else 0.3)
            vs.append((math.cos(a) * rr, math.sin(a) * rr, zz))
        mid = len(vs)
        for s in range(seg):
            a = 2 * math.pi * s / seg + 0.13 * k
            vs.append((math.cos(a) * r * 0.55, math.sin(a) * r * 0.55, zc - 0.02))
        ap = len(vs); vs.append((0, 0, zc + 0.10))
        for s in range(seg):
            n = (s + 1) % seg
            fs.append((base + s, base + n, mid + n, mid + s)); mi.append(0)
            fs.append((mid + s, mid + n, ap)); mi.append(0)
        b2 = len(vs)
        for s in range(seg):
            a = 2 * math.pi * s / seg + 0.13 * k + 0.09
            rr = r * (0.86 + 0.10 * rng.random()); zz = zc - 0.17 + 0.05 * (rng.random() - 0.5)
            vs.append((math.cos(a) * rr, math.sin(a) * rr, zz))
        m2 = len(vs)
        for s in range(seg):
            a = 2 * math.pi * s / seg + 0.13 * k + 0.09
            rr = r * (0.42 + 0.07 * rng.random()); zz = zc + 0.03 + 0.04 * (rng.random() - 0.5)
            vs.append((math.cos(a) * rr, math.sin(a) * rr, zz))
        ap2 = len(vs); vs.append((0, 0, zc + 0.24))
        for s in range(seg):
            n = (s + 1) % seg
            fs.append((b2 + s, b2 + n, m2 + n, m2 + s)); mi.append(1)
            fs.append((m2 + s, m2 + n, ap2)); mi.append(1)
    b = len(vs)
    for s in range(8):
        a = 2 * math.pi * s / 8
        vs.append((math.cos(a) * 0.14, math.sin(a) * 0.14, 0.0)); vs.append((math.cos(a) * 0.10, math.sin(a) * 0.10, 2.2))
    for s in range(8):
        n = (s + 1) % 8; fs.append((b + s * 2, b + n * 2, b + n * 2 + 1, b + s * 2 + 1)); mi.append(2)
    n_t = 15
    for k in range(n_t):
        u = k / (n_t - 1.0)
        r = 1.12 * (1.0 - 0.90 * u) ** 0.92 + 0.045
        z = 0.26 + 0.295 * k
        tier(r, z, k, 14)
    # snow spire
    b3 = len(vs)
    for s in range(6):
        a = 2 * math.pi * s / 6
        vs.append((math.cos(a) * 0.05, math.sin(a) * 0.05, 4.36))
    vs.append((0, 0, 4.72))
    for s in range(6):
        fs.append((b3 + s, b3 + (s + 1) % 6, b3 + 6)); mi.append(1)
    me = bpy.data.meshes.new('fird_%d' % variant); me.from_pydata(vs, [], fs); me.update()
    me.materials.append(None); me.materials.append(None); me.materials.append(None)
    for p, m_ in zip(me.polygons, mi):
        p.material_index = m_; p.use_smooth = True
    return me

_FDM = {}
def get_fir(variant):
    if variant not in _FDM:
        _FDM[variant] = fir_dense(variant)
    return _FDM[variant]
_FM = {}
def fogmats(f):
    f = round(f, 2); t = min(1.0, f / 0.60)
    g = mixc('#1a544b', '#806c95', t); s = mixc('#fbf1f8', '#ecbfda', t)
    return (mat('fd_g_%.2f' % f, g, 0.86, spec=0.16, bump=(10, 0.5)), mat('fd_s_%.2f' % f, s, 0.58, spec=0.30), mat('fd_t_%.2f' % f, mixc('#7a4a34', '#806c95', t), 0.9))
def fir_world(x, y, s, fog, variant, rotz=0.0, xy=1.04):
    key = (variant, round(fog, 2))
    if key not in _FM:
        me = get_fir(variant).copy()
        for i_, mm_ in enumerate(fogmats(fog)): me.materials[i_] = mm_
        _FM[key] = me
    return add('fir', _FM[key], (x, y, 0.0), rot=(0, 0, rotz), scale=(s * xy, s * xy, s), coll=coll)

rng = random.Random(7)
ROWS = [(20.0, 0.55, 5.2, 32), (16.0, 0.45, 4.9, 32), (12.8, 0.35, 4.6, 34), (10.2, 0.25, 4.3, 36), (8.2, 0.14, 3.8, 40), (6.6, 0.05, 3.3, 42)]
for (y, fog, s0, step) in ROWS:
    for px in range(-34, 640, step):
        pxj = px + rng.uniform(-step * 0.32, step * 0.32)
        py = rng.uniform(98, 148) if y > 12 else rng.uniform(112, 168)
        yj = y + rng.uniform(-1.2, 1.2)
        z_top = unp(pxj, py, yj).z
        s = z_top / 4.72 * rng.uniform(0.92, 1.08)
        fir_world(unp(pxj, py, yj).x, yj, s, fog, rng.randint(0, 2), rng.uniform(0, 6.28))
# hero firs right of the izba (near, crisp)
for (px, pt, y, fog, v, rz) in [(447, 100, 3.55, 0.0, 0, 0.4), (402, 128, 4.3, 0.03, 1, 1.9), (506, 106, 3.5, 0.0, 2, 2.6), (558, 118, 3.3, 0.0, 1, 0.9),
                                (342, 148, 4.9, 0.06, 2, 1.2), (296, 162, 5.7, 0.11, 0, 2.4), (590, 150, 4.2, 0.02, 0, 3.4), (372, 142, 4.6, 0.05, 0, 0.2)]:
    z_top = unp(px, pt, y).z; s = z_top / 4.72
    fir_world(unp(px, pt, y).x, y, s, fog, v, rz)

# ------------------------------------------------------------------ characters (seated row, reference dolls)
def pose_arm(ch, side, rx, out, bend=None, yaw=None):
    sx = 1.0 if side == 'L' else -1.0
    (ch['armL'] if side == 'L' else ch['armR']).rotation_euler = Euler((rx, -sx * out, 0.0))
    fore = ch.get('foreL' if side == 'L' else 'foreR')
    if fore is not None and bend is not None:
        fore.rotation_euler = Euler((bend, sx * (yaw if yaw is not None else 0.62), 0.0))

GS = 0.485
GR = dict(scale=GS)
def widen(ch, kx=1.14):
    r = ch['root']; r.scale = (GS * kx, GS * 1.02, GS)
    return ch
# 1: teal coat, golden polka scarf, blond fringe, gentle closed smile, right hand in lap, left mitten raised toward g2
g1 = widen(make_grandma('g1', ccoll, (unp(107, 600, -6.02).x, -6.22, 0.03), rotz=-0.04, coat='#2e9ab4', scarf='#ffc63e', mitten='#ffd040', glasses=False, hair='#f6e0a0', smile=2, eye_col='#3f78d0', brow='#b0702a', **GR))
pose_arm(g1, 'R', -0.55, 0.02); pose_arm(g1, 'L', -0.66, 0.56, -0.95, 0.30)
# 2: purple coat, red polka scarf, auburn fringe, glasses, leaning toward g1, right mitten raised to g1, left in lap
g2 = widen(make_grandma('g2', ccoll, (unp(205, 600, -6.06).x, -6.25, 0.03), rotz=0.14, coat='#a23fc0', scarf='#ee2f3c', mitten='#ee3a40', glasses=True, hair='#d0622a', smile=3, eye_col='#3f78d0', brow='#a8501e', **GR))
pose_arm(g2, 'R', -0.62, 1.25, -0.70, -0.50); pose_arm(g2, 'L', -0.58, 0.02)
# 3: red coat, light-blue scarf, white fringe, gentle smile, right in lap, left mitten raised toward g4
g3 = widen(make_grandma('g3', ccoll, (unp(333, 600, -6.02).x, -6.22, 0.03), rotz=-0.04, coat='#e84550', scarf='#66b2f0', mitten='#4a9ae0', glasses=False, hair='#f2ece4', smile=2, eye_col='#3f78d0', brow='#9a8a80', **GR))
pose_arm(g3, 'R', -0.58, 0.02); pose_arm(g3, 'L', -0.66, 0.98, -0.85, 0.10)
# 4: steel-blue coat, pink scarf, white fringe, glasses, big open smile, right mitten raised toward g3, left in lap
g4 = widen(make_grandma('g4', ccoll, (unp(448, 600, -6.02).x, -6.22, 0.03), rotz=0.05, coat='#5b86c4', scarf='#f58fb4', mitten='#ff9cba', glasses=True, hair='#f4eee6', smile=1, eye_col='#3f78d0', brow='#a09088', **GR))
pose_arm(g4, 'R', -0.64, 1.22, -0.80, -0.12); pose_arm(g4, 'L', -0.58, 0.02)
# 5: small far granny behind the right fence
g5 = make_grandma('g5', ccoll, (1.98, -4.25, 0.45), rotz=0.30, coat='#5a72c8', scarf='#ff9a2a', mitten='#ff9a2a', glasses=False, hair='#f4dfa6', smile=1, scale=0.40)
pose_arm(g5, 'L', -0.10, 0.22); pose_arm(g5, 'R', -0.10, 0.22)

SHADOW = mat('soft_shadow', '#55488f', 0.95, alpha=0.30)
SHADOW2 = mat('soft_shadow2', '#55488f', 0.95, alpha=0.18)
add('sh_bench', 'sphere', (0.55, -5.55, 0.054), rot=(0, 0, -0.5), scale=(1.95, 0.42, 0.013), material=SHADOW, coll=coll)
add('sh_bench2', 'sphere', (0.75, -5.25, 0.050), rot=(0, 0, -0.5), scale=(2.30, 0.50, 0.012), material=SHADOW2, coll=coll)
add('sh_house', 'sphere', (-0.6, -0.9, 0.050), rot=(0, 0, 0.1), scale=(3.4, 0.55, 0.02), material=SHADOW2, coll=coll)
for gx_ in (-1.01, -0.47, 0.25, 0.91):
    add('sh_g', 'sphere', (gx_ + 0.26, -6.00, 0.060), rot=(0, 0, -0.55), scale=(0.44, 0.26, 0.013), material=SHADOW, coll=coll)
for (fx_, fy_, fs_) in [(2.3, 3.6, 1.6), (1.4, 4.6, 1.4), (2.9, 4.0, 1.5)]:
    add('sh_fir', 'sphere', (fx_, fy_ - 1.2, 0.048), scale=(fs_, fs_ * 0.8, 0.02), material=SHADOW2, coll=coll)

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
        lst = bpy.data.linestyles.new('inkstyle'); lst.color = (0.10, 0.04, 0.07); lst.thickness = 1.3; lst.alpha = 0.85
        ls.linestyle = lst
        fs.crease_angle = math.radians(132)
    except Exception as ex:
        print('freestyle setup failed:', ex)

print('BUILD done, rendering', args.out)
bpy.ops.render.render(write_still=True)
print('SAVED', args.out)
