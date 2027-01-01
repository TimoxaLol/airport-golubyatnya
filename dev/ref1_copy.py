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
sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1; sc.cycles.transparent_max_bounces = 24; sc.cycles.volume_bounces = 0; sc.cycles.transmission_bounces = 1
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
sc.view_settings.exposure = 0.48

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
cr = ramp.color_ramp; cr.elements[0].position = 0.0; cr.elements[0].color = hx('#d69cc0')
cr.elements[1].position = 1.0; cr.elements[1].color = hx('#ab8cbc')
e = cr.elements.new(0.45); e.color = hx('#bc8fbc')
nt.links.new(ramp.outputs['Color'], bg_cam.inputs['Color']); bg_cam.inputs['Strength'].default_value = 1.38
bg_lit.inputs['Color'].default_value = hx('#cfb2d9'); bg_lit.inputs['Strength'].default_value = 0.80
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
sun('key', (0.58, 0.26, -0.77), 6.4, '#fff0d4', 5.0, True)        # warm key: shadows fall to the right-back
sun('fill', (-0.22, 0.80, -0.50), 0.46, '#ffd6cc', 28.0, False)    # soft warm front fill
sun('cool', (-0.45, 0.35, -0.80), 0.24, '#b6a4ff', 36.0, False)    # violet sky fill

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
LOG_BLUE = tex_mat('log_blue_ref', 'wood_table_worn', scale=1.6, tint='#33487c', rough=0.38, rough_mul=0.82, nstr=0.35, space='world', value=2.05, norm=TN.get('wood_table_worn', 1.0), tint_sat=1.02, spec=0.6)
LOG_BLUE2 = tex_mat('log_blue_ref2', 'wood_table_worn', scale=1.7, tint='#2b4074', rough=0.38, rough_mul=0.82, nstr=0.35, space='world', value=1.88, norm=TN.get('wood_table_worn', 1.0), tint_sat=1.02, spec=0.6)
LOG_END = tex_mat('log_end', 'wood_table_worn', scale=2.6, tint='#46629c', rough=0.48, rough_mul=0.86, nstr=0.30, space='world', value=1.95, norm=TN.get('wood_table_worn', 1.0), tint_sat=1.0)
LOG_END2 = mat('log_end_c', '#2c4680', 0.55, spec=0.35)
LOG_SIDE = tex_mat('log_side', 'wood_table_worn', scale=2.2, tint='#223a78', rough=0.55, rough_mul=0.86, nstr=0.70, space='world', value=1.95, norm=TN.get('wood_table_worn', 1.0), tint_sat=1.1)
GABLE_OR = tex_mat('gable_ref', 'wood_plank_wall', scale=1.9, tint='#e27a3a', rough=0.60, rough_mul=0.95, nstr=0.45, space='world', rotz=0.0, value=2.35, norm=TN.get('wood_plank_wall', 1.0), tint_sat=1.30)
WHITE = mat('white_ref', '#ecdfd2', 0.5, coat=0.10, spec=0.38)
WHITE2 = mat('white_ref2', '#f2e8dc', 0.5, spec=0.4)
PALE = mat('pale_blue', '#b4c0d8', 0.55, spec=0.30)
RED_TRIM = mat('red_trim', '#8a3623', 0.6, spec=0.3)
DOOR_W = tex_mat('door_ref', 'wood_plank_wall', scale=1.8, tint='#9e3a20', rough=0.52, rough_mul=0.88, nstr=0.80, space='world', rotz=math.pi / 2, value=1.95, norm=TN.get('wood_plank_wall', 1.0), tint_sat=1.08)
BENCH_W = tex_mat('bench_ref', 'wood_table_worn', scale=2.4, tint='#b6592a', rough=0.48, rough_mul=0.82, nstr=0.45, space='world', value=2.68, norm=TN.get('wood_table_worn', 1.0), tint_sat=1.02)
BENCH_W2 = tex_mat('bench_ref2', 'wood_table_worn', scale=2.4, tint='#96431c', rough=0.5, rough_mul=0.82, nstr=0.45, space='world', value=2.40, norm=TN.get('wood_table_worn', 1.0))
BRICK = tex_mat('brick_ref', 'red_bricks_04', scale=3.6, tint='#e6542c', rough=0.68, rough_mul=0.9, nstr=0.55, space='world', rotz=0.0, value=2.7, norm=TN.get('red_bricks_04', 0.7), tint_sat=1.1)
WIN_GLOW = mat('win_glow', '#fbd0a6', 0.4, emit='#ff9d4a', es=0.50)
WIN_CORE = mat('win_core', '#ffe0bc', 0.4, emit='#ffb060', es=0.85)
CURTAIN = mat('curtain', '#f6ddd0', 0.8, emit='#ffb878', es=0.10)
BULB = mat('bulb_ref', '#fff0c8', 0.3, emit='#ffd98a', es=11.0)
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
for (x, y, sx, sy, sz) in [(2.75, 2.6, 2.0, 1.8, 0.70), (1.55, 3.3, 1.15, 1.4, 0.50), (4.1, 2.0, 1.9, 1.7, 0.84), (3.4, 3.8, 2.3, 2.0, 0.96), (-3.9, 2.0, 1.9, 1.8, 0.60)]:
    add('bank', 'sphere', (x, y, 0.0), scale=(sx, sy, sz), material=SNOW_BRIGHT, coll=coll)

# ================================================================== IZBA (all numbers from measured reference pixels)
WALL_TOP = 2.50
Y_FRONT = -0.21
LOG_R = 0.100; LOG_SP = 0.220
COURSES = [2.445 - i * LOG_SP for i in range(11)]         # top course centre .. bottom visible course

# ---- front wall logs (rounded horizontal beams, slight log-to-log colour variation)
for i, z in enumerate(COURSES):
    add('log_f', 'cyl', (-3.16, Y_FRONT + LOG_R, z), rot=(0, math.pi / 2, 0), scale=(LOG_R, LOG_R, 3.30), material=LOG_BLUE if i % 2 == 0 else LOG_BLUE2, coll=coll)
# dark crevice strips between logs for depth + snow lip on top of the wall under the roof
GAP_M = mat('log_gap', '#0c1838', 0.9)
for i in range(len(COURSES) - 1):
    add('log_gap', 'box', (-1.62, Y_FRONT + LOG_R * 1.62, (COURSES[i] + COURSES[i + 1]) / 2), scale=(1.65, 0.012, 0.014), material=GAP_M, coll=coll)
ws = add('wall_snow', 'box', (-1.62, Y_FRONT - 0.13, 2.535), scale=(1.94, 0.27, 0.062), material=SNOW_ROOF, coll=coll)
m = ws.modifiers.new('bev', 'BEVEL'); m.width = 0.035; m.segments = 3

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

# ---- roof snow blanket (thick soft slab measured on the reference), soffit + red fascia + icicles under the right eave
X_APEX = -2.39; Z_APEX = 4.315; SLOPE = 0.61; XE_R = 0.565; XE_L = -3.52
Y_FACE = -0.64; BAND_D = 0.36; BAND_T = 0.375
def z_roof(x):
    return Z_APEX - SLOPE * (x - X_APEX)
def band_pt(x, sgn):
    """point on the roof outer line + outward unit normal"""
    nx = -SLOPE * sgn; nz = 1.0; nl = math.hypot(nx, nz)
    return (x, z_roof(x)), (nx / nl, nz / nl)
def add_barge(sgn, x_end, tip=False):
    x0, z0 = X_APEX, Z_APEX
    x1 = x_end; z1 = z_roof(x1)
    ang = math.atan2(abs(z0 - z1), abs(x1 - x0))
    L = math.hypot(x1 - x0, z1 - z0); ht = BAND_T / 2.0
    cx = (x0 + x1) / 2
    (lx, lz), (nx, nz) = band_pt(cx, sgn)
    rot_y = ang if sgn > 0 else (math.pi - ang)
    cy = Y_FACE + BAND_D
    ext = 0.02 if sgn > 0 else 0.0
    o = add('barge_snow', 'box', (lx - nx * ht, cy, lz - nz * ht), rot=(0, rot_y, 0), scale=(L / 2 + ext, BAND_D, ht), material=SNOW_ROOF, coll=coll)
    m = o.modifiers.new('bev', 'BEVEL'); m.width = 0.105; m.segments = 4
    if tip:
        add('barge_tip', 'sphere', (x1 + 0.085, cy, z_roof(x1 + 0.085) - ht / math.cos(ang) - 0.005), rot=(0, ang, 0), scale=(0.215, BAND_D * 0.99, 0.218), material=SNOW_ROOF, coll=coll)
    return ang
ANG_R = add_barge(1, XE_R, tip=True)
add_barge(-1, XE_L)
# rounded ridge roll running front-to-back over the slab
rr = add('ridge_snow', 'cyl', (X_APEX, 1.45, Z_APEX - 0.085), rot=(math.pi / 2, 0, 0), scale=(0.080, 0.080, 4.05), material=SNOW_ROOF, coll=coll)
m = rr.modifiers.new('bev', 'BEVEL'); m.width = 0.03; m.segments = 3
# recessed soffit + red fascia board (gable-end bargeboard seen from below, nearly level in projection) + icicles
TV_R = BAND_T / math.cos(ANG_R)
def z_roof_bot(x):
    return z_roof(x) - TV_R
SOFF_M = mat('soffit', '#b999be', 0.8, spec=0.25)
fa0 = unp(292, 330, -0.14); fa1 = unp(396, 347, -0.14)
fa_ang = math.atan2(fa1.z - fa0.z, fa1.x - fa0.x)
fa_mid = (fa0 + fa1) / 2
# soffit wedge filling the gap between snow band bottom and fascia
so_mid = (fa_mid + Vector((0.02, 0.02, 0.125)))
so = add('soffit', 'box', (so_mid.x, -0.30, so_mid.z), rot=(0, -fa_ang, 0), scale=(math.hypot(fa1.x - fa0.x, fa1.z - fa0.z) / 2 * 0.94, 0.22, 0.16), material=SOFF_M, coll=coll)
m = so.modifiers.new('bev', 'BEVEL'); m.width = 0.03; m.segments = 2
rf = add('fascia', 'box', (fa_mid.x, -0.155, fa_mid.z - 0.01), rot=(0, -fa_ang, 0), scale=(math.hypot(fa1.x - fa0.x, fa1.z - fa0.z) / 2 + 0.05, 0.040, 0.048), material=RED_TRIM, coll=coll)
m = rf.modifiers.new('bev', 'BEVEL'); m.width = 0.022; m.segments = 3

# ---- gable (orange vertical planks): base at WALL_TOP, apex at Z_GAPEX
Z_GAPEX = 4.10; HG = Z_GAPEX - WALL_TOP + 0.02; HW = HG / SLOPE
add('gable', prism_mesh(), (X_APEX, 0.20, WALL_TOP - 0.02), rot=(0, 0, math.pi / 2), scale=(0.90, HW * 2, HG), material=GABLE_OR, coll=coll)
# white frieze strip along the wall top under the gable
add('frieze', 'box', (X_APEX, -0.235, WALL_TOP + 0.005), scale=(HW * 0.92, 0.035, 0.030), material=WHITE2, coll=coll)

# ---- chimney (red brick with pale pilasters, snow cap) — measured x 197..232, top y 163
chx = -0.905; chy = 1.20
add('chimney', 'box', (chx, chy, 3.86), scale=(0.215, 0.22, 0.60), material=BRICK, coll=coll)
ch_trim = mat('ch_trim', '#ef9c72', 0.5, spec=0.35)
for dxs in (-0.105, 0.0, 0.105):
    add('ch_stripe', 'box', (chx + dxs, chy - 0.222, 3.86), scale=(0.016, 0.008, 0.58), material=ch_trim, coll=coll)
cs = add('chimney_snow', 'box', (chx, chy - 0.01, 4.495), scale=(0.270, 0.285, 0.048), material=SNOW_ROOF, coll=coll)
m = cs.modifiers.new('bev', 'BEVEL'); m.width = 0.032; m.segments = 4

# ---- attic wheel window (white ring, 8 thin spokes, hub on dark red-brown recess) — measured centre (93,262) r 31px
ax, az = -2.17, 3.216
add('attic_disc', 'cyl', (ax, -0.258, az), rot=(math.pi / 2, 0, 0), scale=(0.335, 0.335, 0.012), material=ATTIC_BG, coll=coll)
ring = add('attic_ring', 'torus', (ax, -0.285, az), rot=(math.pi / 2, 0, 0), scale=(0.312, 0.312, 0.20), material=WHITE, coll=coll)
ring.data = torus_mesh(R=1.0, r=0.085)
for k in range(8):
    a = k * math.pi / 4
    add('attic_spoke', 'box', (ax + math.cos(a) * 0.160, -0.276, az + math.sin(a) * 0.160), rot=(0, math.pi / 2 - a, 0), scale=(0.013, 0.018, 0.115), material=WHITE, coll=coll)
add('attic_hub', 'sphere', (ax, -0.288, az), scale=(0.048, 0.028, 0.048), material=WHITE, coll=coll)
ATTIC_BG.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = hx('#5a1c10')

# ---- main window (measured: pane x 170..222, y 376..460; white frame x 152..244; kokoshnik arch y 326..370)
wx = -1.045; wz = 1.49; ww = 0.60; wh = 0.95
add('win_glow', 'box', (wx, -0.212, wz), scale=(ww / 2, 0.015, wh / 2), material=WIN_GLOW, coll=coll)
add('win_core', 'box', (wx - 0.04, -0.220, wz + 0.06), scale=(0.17, 0.010, 0.31), material=WIN_CORE, coll=coll)
for sgn in (-1, 1):
    add('curtain', 'box', (wx + sgn * (ww / 2 - 0.070), -0.226, wz), scale=(0.070, 0.014, wh / 2), material=CURTAIN, coll=coll)
add('curtain_top', 'box', (wx, -0.226, wz + wh / 2 - 0.060), scale=(ww / 2, 0.014, 0.055), material=CURTAIN, coll=coll)
add('win_mv', 'box', (wx, -0.238, wz), scale=(0.018, 0.022, wh / 2), material=WHITE, coll=coll)
add('win_mh', 'box', (wx, -0.238, wz + 0.02), scale=(ww / 2, 0.022, 0.018), material=WHITE, coll=coll)
for sgn in (-1, 1):
    px_ = wx + sgn * (ww / 2 + 0.105)
    add('win_pil', 'box', (px_, -0.25, wz), scale=(0.085, 0.075, wh / 2 + 0.055), material=WHITE, coll=coll)
    add('win_pil_cap', 'box', (px_, -0.27, wz + wh / 2 + 0.105), scale=(0.115, 0.10, 0.050), material=WHITE, coll=coll)
    add('win_pil_base', 'box', (px_, -0.27, wz - wh / 2 - 0.085), scale=(0.120, 0.10, 0.048), material=WHITE, coll=coll)
add('win_lintel', 'box', (wx, -0.262, wz + wh / 2 + 0.050), scale=(ww / 2 + 0.190, 0.085, 0.042), material=WHITE, coll=coll)
add('win_sill', 'box', (wx, -0.29, wz - wh / 2 - 0.085), scale=(ww / 2 + 0.215, 0.16, 0.048), material=WHITE, coll=coll)
add('win_apron', 'box', (wx, -0.25, wz - wh / 2 - 0.165), scale=(ww / 2 + 0.11, 0.06, 0.036), material=WHITE2, coll=coll)
for k in range(7):
    add('apron_bead', 'sphere', (wx - 0.345 + 0.115 * k, -0.30, wz - wh / 2 - 0.222), scale=(0.030, 0.028, 0.030), material=WHITE, coll=coll)
# kokoshnik fan arch above the window: pale elliptic panel, radiating white ribs, scalloped bead crown, blue ball
kzc = wz + wh / 2 + 0.075            # base line of the arch
k_rx, k_rz = 0.60, 0.365
add('kok_panel', 'cyl', (wx, -0.238, kzc), rot=(math.pi / 2, 0, 0), scale=(k_rx, k_rz, 0.016), material=PALE, coll=coll)
a0, a1 = math.radians(8), math.radians(172)
NR = 9
for k in range(NR):
    a = a0 + (a1 - a0) * k / (NR - 1.0)
    rx_, rz_ = k_rx * 0.52, k_rz * 0.52
    add('arch_rib', 'box', (wx + rx_ * math.cos(a), -0.260, kzc + rz_ * math.sin(a)), rot=(0, math.pi / 2 - a, 0), scale=(0.016, 0.020, 0.225), material=WHITE, coll=coll)
    if k < NR - 1:
        am = a + (a1 - a0) / (NR - 1.0) / 2
        add('arch_bead', 'sphere', (wx + k_rx * 1.00 * math.cos(am), -0.268, kzc + k_rz * 1.00 * math.sin(am)), scale=(0.050, 0.044, 0.050), material=WHITE, coll=coll)
        add('arch_bead2', 'sphere', (wx + k_rx * 0.84 * math.cos(a), -0.272, kzc + k_rz * 0.86 * math.sin(a)), scale=(0.026, 0.024, 0.026), material=WHITE, coll=coll)
for sx in (-1, 1):
    add('arch_side', 'box', (wx + sx * (k_rx + 0.015), -0.252, kzc - 0.005), scale=(0.050, 0.070, 0.062), material=WHITE, coll=coll)
add('arch_ball', 'sphere', (wx + 0.005, -0.295, kzc + 0.065), scale=(0.062, 0.050, 0.062), material=BALL_B, coll=coll)
# geranium pots on the sill
for dxp in (-0.20, 0.20):
    fx = wx + dxp; fz = wz - wh / 2 - 0.035
    add('pot', 'cone', (fx, -0.31, fz), scale=(0.048, 0.048, 0.068), material=TERRA, coll=coll).data = cone_mesh(r_top=0.72)
    add('pot_rim', 'torus', (fx, -0.31, fz + 0.068), scale=(0.032, 0.032, 0.10), material=TERRA, coll=coll).data = torus_mesh(R=1.0, r=0.30)
    add('foliage', 'sphere', (fx, -0.31, fz + 0.120), scale=(0.064, 0.045, 0.052), material=LEAF, coll=coll)
    for (ddx, ddz) in [(-0.034, 0.040), (0.036, 0.036), (0.0, 0.070), (-0.015, 0.074), (0.023, 0.066)]:
        add('bloom', 'sphere', (fx + ddx, -0.342, fz + 0.120 + ddz), scale=(0.028, 0.024, 0.025), material=FLOWER, coll=coll)

# ---- door (red-brown vertical planks, white carved frame, brass knob) — measured x 50..116, top y 382
dxc = -2.338; dw = 0.75; dh = 1.90
add('door', 'box', (dxc, -0.195, dh / 2), scale=(dw / 2, 0.04, dh / 2), material=DOOR_W, coll=coll)
for ddx in (-0.24, -0.08, 0.08, 0.24):
    add('door_seam', 'box', (dxc + ddx, -0.238, dh / 2 - 0.02), scale=(0.007, 0.006, dh / 2 - 0.06), material=mat('door_dk', '#6e2a14', 0.7), coll=coll)
for sgn in (-1, 1):
    px_ = dxc + sgn * (dw / 2 + 0.095)
    add('door_pil', 'box', (px_, -0.25, dh / 2 + 0.02), scale=(0.078, 0.075, dh / 2 + 0.10), material=WHITE, coll=coll)
    add('door_pil_cap', 'box', (px_, -0.27, dh + 0.135), scale=(0.115, 0.10, 0.052), material=WHITE, coll=coll)
add('door_lintel', 'box', (dxc, -0.26, dh + 0.135), scale=(dw / 2 + 0.19, 0.09, 0.062), material=WHITE, coll=coll)
add('door_knob', 'sphere', (dxc + 0.295, -0.248, 1.03), scale=(0.032, 0.028, 0.032), material=BRASS, coll=coll)

# ---- left frame edge: sliver of the second window + its right pilaster
pxL = -3.22
add('pil_L', 'box', (pxL, -0.25, wz), scale=(0.085, 0.075, wh / 2 + 0.055), material=WHITE, coll=coll)
add('pil_L_cap', 'box', (pxL, -0.27, wz + wh / 2 + 0.105), scale=(0.115, 0.10, 0.050), material=WHITE, coll=coll)
add('pil_L_base', 'box', (pxL, -0.27, wz - wh / 2 - 0.085), scale=(0.120, 0.10, 0.048), material=WHITE, coll=coll)
add('winL_glow', 'box', (-4.05, -0.212, wz), scale=(0.68, 0.015, wh / 2), material=WIN_GLOW, coll=coll)
add('winL_lintel', 'box', (-4.05, -0.26, wz + wh / 2 + 0.050), scale=(0.95, 0.09, 0.042), material=WHITE, coll=coll)
add('winL_sill', 'box', (-4.05, -0.29, wz - wh / 2 - 0.085), scale=(1.00, 0.16, 0.048), material=WHITE, coll=coll)

# ---- garland bulbs along the wall top + icicles under the right eave
BULBS = []
NB = 11
for k in range(NB):
    bx = -2.98 + (2.98 - 0.02) * k / (NB - 1.0)
    bz = 2.292 + 0.012 * math.sin(k * 0.9)
    add('bulb', 'sphere', (bx, -0.355, bz), scale=(0.044, 0.038, 0.050), material=BULB, coll=coll)
    BULBS.append((bx, -0.43, bz))
ZY_ = -0.170
for xi_ in range(13):
    u_ = (xi_ + 0.5) / 13.0
    xx_ = 0.50 + 0.44 * u_
    zt_ = 2.235 - 0.155 * (xx_ - 0.50) / 0.34
    hh_ = 0.09 + 0.16 * ((xi_ * 7) % 5) / 4.0
    add('icic', 'cone', (xx_, ZY_, zt_), rot=(math.pi, 0, 0), scale=(0.018, 0.018, hh_), material=WHITE, coll=coll).data = cone_mesh(r_top=0.05)
    add('icic2', 'cone', (xx_ + 0.013, ZY_ - 0.012, zt_ - 0.015), rot=(math.pi, 0, 0), scale=(0.022, 0.022, hh_ * 0.42), material=WHITE, coll=coll).data = cone_mesh(r_top=0.05)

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
make_halo('halo_win', (wx, -0.46, wz + 0.03), 0.66, 0.68, '#ffd2a8', 0.10, 2.6)
make_halo('halo_winL', (-3.95, -0.46, wz), 1.35, 0.9, '#ffd2a8', 0.14, 2.8)
for i, (bx, by, bz) in enumerate(BULBS):
    make_halo('halo_b%d' % i, (bx, by, bz), 0.135, 0.135, '#ffe0a0', 0.55, 2.0)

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
bush(0.30, fy - 0.05, 1.10, 0.92, 3)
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
    N = 16 if lite else 26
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
            if lite:
                push(0, a, 0.56 * L, z_k, 0.70 * L, 0.150 * L + 0.045, 0.060 * L + 0.044, droop, roll)
                push(1, a, 0.50 * L, z_k + 0.060 + 0.024 * L, 0.470 * L, 0.100 * L + 0.032, 0.040 * L + 0.028, droop, roll)
            else:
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
    f = round(f, 2); t = min(1.0, f / 0.86)
    g = mixc('#20443c', '#ac86b4', t * 0.97); s = mixc('#f6eff7', '#e2c4dc', 0.05 + t * 0.88)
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
HERO = [(423, 106, 3.95, 0.03, 0, 0.5, 0.98), (545, 104, 4.65, 0.05, 1, 1.7, 0.92), (374, 132, 4.75, 0.12, 2, 0.9, 0.88),
        (486, 118, 5.10, 0.15, 0, 2.2, 0.90), (566, 126, 5.05, 0.12, 1, 3.4, 0.88)]
for (px, pt, y, fog, v, rz, mu) in HERO:
    place_fir(px, pt, y, fog, v, rz, mu)
# --- mid-distance firs (lite): dense band of pink-lilac snowy firs behind the hero cluster and the roof
MID = []
rng = random.Random(17)
for i_, px in enumerate(range(44, 612, 16)):
    y = 6.2 + (i_ % 3) * 1.0 + rng.uniform(-0.3, 0.3)
    pt = rng.uniform(112, 150) - 0.030 * (px - 200)
    MID.append((px + rng.uniform(-6, 6), min(156, pt), y, 0.36 + 0.05 * ((i_ + 1) % 5), i_ % 3, rng.uniform(0, 6.28), rng.uniform(0.92, 1.05)))
for (px, pt, y, fog, v, rz, mu) in MID:
    place_fir(px, pt, y, fog, v, rz, mu, lite=True)
# --- far fogged rows (pink haze): dense wall of snowy tops across the skyline
rng = random.Random(21)
for ri, (y, fog, step, lo, hi) in enumerate([(11.0, 0.62, 18, 104, 142), (14.5, 0.72, 20, 100, 142), (19.0, 0.82, 22, 98, 144), (25.0, 0.90, 24, 96, 144)]):
    for px in range(-30, 630, step):
        pxj = px + rng.uniform(-step * 0.32, step * 0.32)
        py = rng.uniform(lo, hi)
        yj = y + rng.uniform(-1.2, 1.2)
        place_fir(pxj, py, yj, fog, rng.randint(0, 2), rng.uniform(0, 6.28), rng.uniform(0.92, 1.06), lite=True)

# ================================================================== CHARACTERS: four seated grannies + far g5
GS = 0.488
# arm poses (rx, out, bend, yaw) solved by FK against the measured mitten pixels (fk2)
g1 = make_grandma_seated('g1', ccoll, (-0.87, -6.62, 0.0), rotz=0.0, coat='#2f93a6', scarf='#f0b64a', mitten='#ffc83e', glasses=False, hair='#f4c85e', smile=2, eye_col='#4a86dc', brow='#b5763a', band='#c48a2c', band_dots=('#ffe08a', '#e03a30', '#fff6e2'), scale=0.546, head_yaw=0.05, hood_dot='#e8862a')
pose_grandma(g1, 'R', -0.48, 0.19, -1.30, 1.39); pose_grandma(g1, 'L', -0.92, 0.23, -1.82, 0.67)
g2 = make_grandma_seated('g2', ccoll, (-0.33, -6.62, 0.0), rotz=-0.42, coat='#9b3fae', scarf='#e2484a', mitten='#e2383c', glasses=True, hair='#b85a2a', smile=2, eye_col='#4a86dc', brow='#8a3f1c', band='#8e2e84', band_dots=('#fff6e2', '#ffd35a', '#7fc4f0'), scale=0.538, head_yaw=-0.24, head_tilt=0.04, lap=True, hood_dot='#fff6ee')
pose_grandma(g2, 'R', -1.48, 0.26, -1.02, 0.67); pose_grandma(g2, 'L', -0.37, 0.34, -1.65, 0.56)
g3 = make_grandma_seated('g3', ccoll, (0.262, -6.62, 0.0), rotz=0.0, coat='#dc3344', scarf='#7fb2dc', mitten='#3f8ed8', glasses=False, hair='#f3eee8', smile=2, eye_col='#4a86dc', brow='#b09a8c', band='#2e62b2', band_dots=('#fff6e2', '#8fc4f0', '#ffd35a'), scale=0.514, head_yaw=0.08, hood_dot='#fffaf4')
pose_grandma(g3, 'R', -0.42, 0.21, -1.68, 0.56); pose_grandma(g3, 'L', -1.99, 0.21, -2.40, 0.61)
g4 = make_grandma_seated('g4', ccoll, (0.840, -6.62, 0.0), rotz=-0.28, coat='#5878b4', scarf='#ee9ab2', mitten='#f396b0', glasses=True, hair='#e8dcc8', smile=1, eye_col='#4a86dc', brow='#a8927e', band='#c66e9a', band_dots=('#fff6e2', '#7fb0e8', '#ffd35a'), scale=0.516, head_yaw=-0.16, lap=True, hood_dot='#fff6f4')
pose_grandma(g4, 'R', -1.21, 0.39, -2.19, 1.06); pose_grandma(g4, 'L', -0.32, 0.06, -1.86, 0.34)
# 5th small granny peeking behind the right fence
g5 = make_grandma('g5', ccoll, (1.86, -4.90, 0.0), rotz=0.28, coat='#5a72c8', scarf='#f5a03a', mitten='#f5a03a', glasses=False, hair='#f4dfa6', smile=1, scale=0.575)
g5['armL'].rotation_euler = Euler((-0.45, -0.30, 0.0)); g5['armR'].rotation_euler = Euler((-0.45, 0.30, 0.0))

# soft contact shadows (translucent violet blobs) under bench and boots — real sun shadows do the rest
SHADOW = mat('soft_shadow', '#4d4386', 0.95, alpha=0.20)
SHADOW2 = mat('soft_shadow2', '#4d4386', 0.95, alpha=0.11)
add('sh_bench', 'sphere', (0.42, -6.16, 0.035), rot=(0, 0, -0.45), scale=(1.55, 0.60, 0.012), material=SHADOW, coll=coll)
add('sh_bench2', 'sphere', (0.78, -5.98, 0.032), rot=(0, 0, -0.45), scale=(1.85, 0.70, 0.012), material=SHADOW2, coll=coll)
for gx_ in (-0.87, -0.33, 0.262, 0.840):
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
_EXC = ('hem_bob', 'col_bob', 'orn', 'btn', 'cheek', 'eye', 'lash', 'teeth', 'tongue', 'lid', 'brow', 'smile_c', 'bangs', 'glens', 'gtemple', 'gbridge', 'nose', 'ear', 'mouth', 'bow', 'knot', 'tail', 'chin_fold', 'collar', 'boot_toe', 'arch', 'icic', 'apron', 'pot', 'foliage', 'bloom', 'door_seam', 'door_knob', 'attic', 'ch_stripe')
def add_outlines(roots, t_world=0.0075):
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
            h_.visible_shadow = False; h_.visible_diffuse = False; h_.visible_glossy = False; h_.visible_transmission = False; h_.visible_volume_scatter = False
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
