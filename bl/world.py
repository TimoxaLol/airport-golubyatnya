"""Builds the four sets (A courtyard/airport, B street, D neighbour village, E terminal interior)."""
import bpy, math, random
from mathutils import Vector, Euler
from core import (TEX_NORM, add, empty, mat, tex_mat, skin_mat, dot_mat, stripe_mat, wood_mat, hx, sphere_mesh, cyl_mesh, cone_mesh,
                  torus_mesh, box_mesh, plane_mesh, prism_mesh, text_obj, set_mat, new_collection)
from sets import (izba, dovecote, mini_pole, bench, fence, garland, icicles, add_fir, tree_belt, build_ground,
                  sign_board, text3d, point_light, woodpile, lantern, PLOG, WARM, WARM_SOFT, WHITE, SNOW, SNOW_PLAIN, DARK, WOOD, _bevel)
import cast as K

OFF = {'A': (0.0, 0.0), 'B': (200.0, 0.0), 'D': (-200.0, 0.0), 'E': (0.0, 200.0)}
H = {}            # handles
COL = {}
FONT = None

def V(setname, x, y, z=0.0):
    ox, oy = OFF[setname]
    return (ox + x, oy + y, z)

def init(font):
    global FONT
    FONT = font
    for k in 'ABDE':
        COL[k] = new_collection('SET_' + k)
    build_ground(new_collection('GROUND'), size=900, n=80)

# ====================================================================== SET A
def build_A():
    c = COL['A']; ox, oy = OFF['A']
    A = H['A'] = {}
    # --- grandpa's izba
    iz = izba(c, 'a_izba', V('A', -5.6, 11.5), wall='#3f6cc4', win_xs=(-1.9, 1.9))
    A['izba'] = iz
    point_light(c, 'a_win_light', V('A', -5.6, 7.2, 1.9), energy=240, color='#ffb060')
    woodpile(c, V('A', -9.4, 8.2, 0), rotz=0.12, rows=4, per_row=5, seed=3)
    lantern(c, V('A', -4.7, 4.1, 0), h=2.35, energy=55, name='a_lantern1')
    lantern(c, V('A', 8.9, 3.2, 0), h=2.25, energy=50, name='a_lantern2')
    # fence + bench + trees
    fr = empty('a_decor', (0, 0, 0), coll=c); fr.location = (ox, oy, 0)
    fence(c, fr, (-1.0 - 5.6 + 0.2, 0), (0.0 - 5.6 + 3.4, 0), 0, 0) if False else None
    fence(c, fr, (-11.5, 6.9), (-8.6, 6.9), 12)
    fence(c, fr, (-2.6, 6.9), (0.6, 6.9), 13)
    bench(c, V('A', -6.4, 5.3), rotz=0.08, n=4)
    # snow mounds
    for (mx, my, r) in [(-10.2, 3.8, 1.5), (10.5, 6.5, 1.8), (-7.5, 8.2, 1.1), (9.0, 3.0, 1.2), (0.2, 2.1, 0.95)]:
        add('mound', 'sphere', V('A', mx, my, r * 0.12), scale=(r, r * 0.8, r * 0.34), material=SNOW, coll=c)
    # trees behind / sides
    tree_belt(c, ox - 17, oy + 21.0, 14, 6.0, 1.6, 1.6, 2.3, seed=12)
    tree_belt(c, ox + 12, oy + 21.5, 22, 12.5, 1.8, 1.7, 2.55, seed=14)
    tree_belt(c, ox, oy + 26.5, 46, 26, 2.2, 2.1, 3.1, seed=15)
    tree_belt(c, ox + 10.5, oy + 20.5, 10, 6.5, 2.0, 1.15, 1.75, seed=14)
    tree_belt(c, ox - 17, oy + 12, 9, 3.5, 5, 1.0, 1.6, seed=12)
    tree_belt(c, ox + 16, oy + 14, 10, 5, 7, 1.0, 1.8, seed=13)
    for (tx, ty, s) in [(-1.2, 16.5, 1.5), (11.2, 12.0, 1.5), (12.6, 7.5, 1.2), (-13.5, 6.0, 1.1)]:
        add_fir(c, V('A', tx, ty, 0), s, tx)
    # --- grandpa's dovecote (hero)
    dv = dovecote(c, 'a_dovecote', V('A', 3.0, 6.2), h=4.6, roof='#3f6fc8')
    A['dovecote'] = dv
    # --- perches / spare mini poles (appear later, dovecotes on every pole)
    A['poles'] = []
    for i, (px, py) in enumerate([(-2.4, 3.4), (8.3, 4.6), (-8.6, 3.0)]):
        mp = mini_pole(c, 'a_minipole_%d' % i, V('A', px, py), h=[2.9, 3.1, 3.0][i], roof=['#d05050', '#3f9a6a', '#d09030'][i], scale=[0.86, 0.9, 0.87][i])
        A['poles'].append(mp)
    # --- terminal shell around the dovecote
    TX, TY = 3.0, 6.05
    tw, td, th = 9.6, 6.4, 3.35
    x0, x1 = TX - tw / 2, TX + tw / 2
    yf, yb = TY - td / 2, TY + td / 2
    reveal_walls = []   # ordered objects to grow (logs + posts)
    logm = PLOG('term_wall', '#d08a48', scale=1.15, value=1.3)
    logm2 = PLOG('term_wall_in', '#c07a3c', scale=1.15, value=1.25)
    # floor
    fl = add('t_floor', 'box', V('A', TX, TY, 0.08), scale=(tw - 0.3, td - 0.3, 0.16), material=tex_mat('floorwood', 'plank_flooring_02', scale=0.9, tint='#d08a4a', nstr=1.0, space='world', value=1.2, norm=TEX_NORM.get('plank_flooring_02', 1.0)), coll=c)
    A['t_floor'] = fl; reveal_walls.append(fl)
    # back wall logs
    L = tw + 0.5; lr = 0.21; step = 0.36; rows = 9
    for i in range(rows):
        z = 0.2 + i * step
        o = add('t_logb_%d' % i, 'cyl', V('A', TX - L / 2, yb, z), rot=(0, math.pi / 2, 0), scale=(lr, lr, L), material=logm2, coll=c)
        reveal_walls.append(o)
    # side walls logs
    for side, sx in (('l', x0), ('r', x1)):
        for i in range(rows):
            z = 0.2 + i * step
            o = add('t_log%s_%d' % (side, i), 'cyl', V('A', sx, yb + 0.2, z), rot=(math.pi / 2, 0, 0), scale=(lr, lr, td + 0.45), material=logm, coll=c)
            reveal_walls.append(o)
    # front: counter base logs (4 rows) + vertical posts + top beam
    for i in range(4):
        z = 0.2 + i * step
        o = add('t_logf_%d' % i, 'cyl', V('A', TX - L / 2, yf, z), rot=(0, math.pi / 2, 0), scale=(lr, lr, L), material=logm, coll=c)
        reveal_walls.append(o)
    mid = len(reveal_walls)
    for px in (x0, x0 + tw * 0.25, TX, x0 + tw * 0.75, x1):
        o = add('t_post', 'cyl', V('A', px, yf, 0.16), scale=(0.2, 0.2, th - 0.16), material=logm, coll=c)
        reveal_walls.append(o)
    beam = add('t_beam', 'box', V('A', TX, yf, th - 0.05), scale=(tw + 0.6, 0.3, 0.28), material=PLOG('term_beam', '#b0642c', scale=1.5, value=1.3, asset='wood_plank_wall'), coll=c)
    reveal_walls.append(beam)
    # roof + snow + fascia + garland + icicles
    roof = add('t_roof', 'box', V('A', TX, TY - 0.15, th + 0.22), rot=(-0.07, 0, 0), scale=(tw + 1.3, td + 1.7, 0.2), material=PLOG('term_roof', '#b0642c', scale=1.6, value=1.3, asset='wood_plank_wall'), coll=c)
    sn = add('t_roofsnow', 'box', V('A', TX, TY - 0.15, th + 0.44), rot=(-0.07, 0, 0), scale=(tw + 1.5, td + 1.9, 0.26), material=SNOW, coll=c); _bevel(sn, 0.1, 3)
    fascia = add('t_fascia', 'box', V('A', TX, yf - 0.95, th + 0.02), scale=(tw + 1.35, 0.14, 0.56), material=PLOG('term_fascia', '#b86c30', scale=1.6, value=1.3, asset='wood_plank_wall'), coll=c)
    grow = empty('a_t_garland_root', V('A', 0, 0, 0), coll=c)
    gb = garland(c, grow, V('A', TX - tw / 2 - 0.55, yf - 1.02, th - 0.22), V('A', TX + tw / 2 + 0.55, yf - 1.02, th - 0.22), 25, sag=0.06, r=0.075)
    ic = empty('a_t_icicles_root', V('A', 0, 0, 0), coll=c)
    icicles(c, ic, V('A', TX - tw / 2 - 0.5, yf - 1.02, th - 0.26), V('A', TX + tw / 2 + 0.5, yf - 1.02, th - 0.26), 22, h=0.42, seed=7)
    A['t_roof_group'] = [roof, sn, fascia, grow, ic]
    A['reveal_walls'] = reveal_walls
    A['reveal_mid'] = mid
    # roof sign: ТЕРМИНАЛ then АЭРОПОРТ
    s1 = sign_board(c, 'sign_terminal', V('A', TX, yf - 0.95, th + 1.32), text='ТЕРМИНАЛ', size=0.70, font=FONT, w=5.9, h=1.08, board_col='#3f6fc8', text_emit=3.5)
    s2 = sign_board(c, 'sign_airport', V('A', TX, yf - 0.95, th + 1.32), text='АЭРОПОРТ', size=0.76, font=FONT, w=6.5, h=1.16, board_col='#3f6fc8', text_col='#ffe680', text_emit=5.0)
    for b in s1['root'].children: b.location.z += 0  # keep
    # supports
    supp = [add('sign_sup', 'box', V('A', TX + dx, yf - 0.55, th + 0.55), scale=(0.12, 0.12, 1.1), material=PLOG('term_beam', '#b0642c', scale=1.5, value=1.3, asset='wood_plank_wall'), coll=c) for dx in (-2.5, 2.5)]
    A['sign_terminal'] = s1; A['sign_airport'] = s2; A['sign_supports'] = supp
    # warm lights inside terminal
    A['t_lights'] = [point_light(c, 't_light1', V('A', TX - 2.4, TY - 0.6, 2.5), energy=300, color='#ffb060'),
                     point_light(c, 't_light2', V('A', TX + 2.4, TY - 0.6, 2.5), energy=300, color='#ffb060')]
    # counter + interior decor of the terminal
    cnt = add('t_counter', 'box', V('A', TX, yf + 0.25, 1.12), scale=(tw - 0.8, 0.5, 0.55), material=tex_mat('counter_blue', 'wood_plank_wall', scale=2.0, tint='#4a7ad8', space='world', nstr=0.9, value=1.45, rotz=math.pi / 2, norm=TEX_NORM.get('wood_plank_wall', 1.0)), coll=c)
    A['t_counter'] = cnt
    # candle-like bulbs on counters, plants
    for px in (-1.6, 0.0, 1.6):
        add('t_plant', 'sphere', V('A', TX + px, yb - 0.5, 1.15), scale=(0.36, 0.3, 0.24), material=mat('plant', '#3a8a4a', 0.8, bump=(14, 0.6)), coll=c)
    # --- bell post with a wooden bracket arm ("журавль") beside the dovecote: the bell hangs from a visible hook, never in mid-air
    # NOTE: primitives in this project: 'cyl'/'cone' base sits at loc.z and extends +scale.z; 'box' scale = full extents.
    bp = empty('a_bellpost', V('A', 3.86, 5.78, 0), coll=c)
    bpm = tex_mat('polewood', 'bark_brown_02', scale=1.8, tint='#b07848', nstr=1.0, space='world', value=1.6, norm=TEX_NORM.get('bark_brown_02', 1.0))
    add('bp_base', 'cone', (0, 0, 0), scale=(0.34, 0.34, 0.26), material=SNOW, parent=bp, coll=c).data = cone_mesh(r_top=0.55)
    add('bp_foot', 'cyl', (0, 0, 0.0), scale=(0.19, 0.19, 0.16), material=PLOG('term_beam', '#b0642c', scale=1.5, value=1.3, asset='wood_plank_wall'), parent=bp, coll=c)
    add('bp_post', 'cyl', (0, 0, 0.08), scale=(0.105, 0.105, 3.86), material=bpm, parent=bp, coll=c)   # grounded: 0.08 .. 3.94
    add('bp_cap', 'sphere', (0, 0, 3.96), scale=(0.14, 0.14, 0.10), material=SNOW, parent=bp, coll=c)
    # horizontal arm from the post top to the hook point (x = -0.58): spans x -0.66..+0.06, z 3.79..3.93
    add('bp_arm', 'box', (-0.30, 0, 3.86), scale=(0.72, 0.14, 0.14), material=bpm, parent=bp, coll=c)
    # diagonal brace from post (x=0,z=3.45) to arm underside (x=-0.48,z=3.80)
    add('bp_brace', 'box', (-0.24, 0, 3.625), rot=(0, math.radians(-54), 0), scale=(0.62, 0.075, 0.075), material=bpm, parent=bp, coll=c)
    # iron drop-link, ring and short chain under the arm end (x=-0.58)
    hook_m = mat('bell_hook', '#3a3f4a', 0.4, metal=0.7)
    add('bp_link', 'box', (-0.58, 0, 3.755), scale=(0.045, 0.045, 0.09), material=hook_m, parent=bp, coll=c)
    add('bp_ring', 'torus', (-0.58, 0, 3.655), rot=(math.pi / 2, 0, 0), scale=(0.058, 0.058, 0.058), material=hook_m, parent=bp, coll=c).data = torus_mesh(R=1.0, r=0.2)
    add('bp_chain', 'cyl', (-0.58, 0, 3.40), scale=(0.024, 0.024, 0.19), material=hook_m, parent=bp, coll=c)   # 3.40 .. 3.59
    A['bell_post'] = bp
    # the bell itself: root origin = hanger top (world 3.28, 5.78, 2.97); bell mouth opens DOWNWARD
    bell_root = empty('a_bell', V('A', 3.28, 5.78, 2.97), coll=c)
    bell = empty('a_bell_swing', (0, 0, 0), parent=bell_root, coll=c)
    brass = mat('brass', '#e8b03a', 0.25, metal=0.9)
    brass_l = mat('brass_l', '#f4bf45', 0.22, metal=0.9)
    brass_d = mat('brass_d', '#b07a1a', 0.3, metal=0.9)
    add('bell_rod', 'cyl', (0, 0, 0.04), scale=(0.028, 0.028, 0.40), material=brass_d, parent=bell, coll=c)      # hanger rod 0.04..0.44
    add('bell_loop', 'torus', (0, 0, 0.42), rot=(math.pi / 2, 0, 0), scale=(0.055, 0.055, 0.05), material=brass, parent=bell, coll=c).data = torus_mesh(R=1.0, r=0.22)
    add('bell_top', 'sphere', (0, 0, 0.03), scale=(0.115, 0.115, 0.075), material=brass, parent=bell, coll=c)     # crown
    add('bell_body', 'cone', (0, 0, -0.60), scale=(0.27, 0.27, 0.60), material=brass_l, parent=bell, coll=c).data = cone_mesh(r_top=0.52)   # narrow top at 0, mouth at -0.60
    add('bell_rim', 'torus', (0, 0, -0.60), scale=(0.27, 0.27, 0.27), material=brass_l, parent=bell, coll=c).data = torus_mesh(R=1.0, r=0.16)
    add('bell_clap_rod', 'cyl', (0, 0, -0.50), scale=(0.022, 0.022, 0.48), material=brass_d, parent=bell, coll=c)
    add('bell_clap', 'sphere', (0, 0, -0.655), scale=(0.085, 0.085, 0.095), material=brass_d, parent=bell, coll=c)   # clapper peeks below the rim
    A['bell_root'] = bell_root; A['bell'] = bell
    # ring arcs (emissive) around the bell
    arcs = []
    for k in range(3):
        a = add('ring', 'torus', (0, 0, -0.5), rot=(math.pi / 2, 0, 0.5), scale=(0.45 + 0.24 * k, 0.45 + 0.24 * k, 0.45), material=mat('ring_glow', '#ffd24a', 0.35, emit='#ffc030', es=3.2, alpha=0.9), parent=bell_root, coll=c)
        a.data = torus_mesh(seg=48, rseg=8, R=1.0, r=0.024)
        arcs.append(a)
    A['bell_rings'] = arcs
    # --- roof flag + windsock on the izba
    flag_root = empty('a_flag', V('A', -4.6, 11.4, 0), coll=c)
    add('flag_pole', 'cyl', (0, 0, 5.9), scale=(0.055, 0.055, 2.3), material=mat('polemetal', '#c8cede', 0.3, metal=0.7), parent=flag_root, coll=c)
    add('flag_ball', 'sphere', (0, 0, 8.25), scale=(0.11, 0.11, 0.11), material=mat('brass', '#e8b03a', 0.25, metal=0.9), parent=flag_root, coll=c)
    flag = empty('a_flag_wave', (0.05, 0, 7.25), parent=flag_root, coll=c)
    add('flag_cloth', 'box', (0.78, 0, 0), scale=(1.45, 0.045, 0.9), material=mat('flag_red', '#e03a3a', 0.6, emit='#e03a3a', es=0.3), parent=flag, coll=c)
    A['flag_root'] = flag_root; A['flag'] = flag
    sock_root = empty('a_sock', V('A', -7.2, 11.0, 0), coll=c)
    add('sock_pole', 'cyl', (0, 0, 5.8), scale=(0.055, 0.055, 2.6), material=mat('polemetal', '#c8cede', 0.3, metal=0.7), parent=sock_root, coll=c)
    sock = empty('a_sock_swing', (0, -0.02, 8.25), parent=sock_root, coll=c)
    add('sock_ring', 'torus', (0, 0, 0), rot=(0, math.pi / 2, 0), scale=(0.30, 0.30, 0.30), material=mat('brass', '#e8b03a', 0.25, metal=0.9), parent=sock, coll=c).data = torus_mesh(R=1.0, r=0.14)
    sm = stripe_mat('sock_stripe', '#ff8a3a', '#fff4e6', scale=5.5, axis='Z')
    add('sock_cloth', 'cone', (0.08, 0, 0), rot=(0, math.pi / 2, 0), scale=(0.30, 0.30, 1.35), material=sm, parent=sock, coll=c).data = cone_mesh(r_top=0.55)
    A['sock_root'] = sock_root; A['sock'] = sock
    # --- wheelbarrow with wings
    wb = empty('a_wheelbarrow', V('A', -1.6, 2.6, 0), (0, 0, 0.35), coll=c)
    add('wb_tray', 'box', (0, 0, 0.62), scale=(1.5, 0.9, 0.42), material=tex_mat('wbwood', 'wood_table_worn', scale=1.3, tint='#d08a4a', nstr=1.0, space='object', value=1.3, norm=TEX_NORM.get('wood_table_worn', 1.0)), parent=wb, coll=c)
    add('wb_front', 'box', (-0.82, 0, 0.62), rot=(0, -0.35, 0), scale=(0.5, 0.9, 0.08), material=tex_mat('wbwood', 'wood_table_worn', scale=1.3, tint='#d08a4a', nstr=1.0, space='object', value=1.3, norm=TEX_NORM.get('wood_table_worn', 1.0)), parent=wb, coll=c)
    add('wb_wheel', 'cyl', (-0.55, -0.5, 0.36), rot=(math.pi / 2, 0, 0), scale=(0.36, 0.36, 0.1), material=mat('tire', '#1d1a22', 0.8), parent=wb, coll=c)
    add('wb_hub', 'cyl', (-0.55, -0.56, 0.36), rot=(math.pi / 2, 0, 0), scale=(0.16, 0.16, 0.04), material=mat('brass', '#e8b03a', 0.25, metal=0.9), parent=wb, coll=c)
    for sy in (-0.36, 0.36):
        add('wb_handle', 'cyl', (0.6, sy, 0.72), rot=(0, math.pi / 2 - 0.25, 0), scale=(0.055, 0.055, 1.4), material=tex_mat('wbwood', 'wood_table_worn', scale=1.3, tint='#d08a4a', nstr=1.0, space='object', value=1.3, norm=TEX_NORM.get('wood_table_worn', 1.0)), parent=wb, coll=c)
        add('wb_leg', 'cyl', (0.15, sy, 0), scale=(0.055, 0.055, 0.42), material=tex_mat('wbwood', 'wood_table_worn', scale=1.3, tint='#d08a4a', nstr=1.0, space='object', value=1.3, norm=TEX_NORM.get('wood_table_worn', 1.0)), parent=wb, coll=c)
    wings = []
    for sy, sgn in ((-0.47, -1), (0.47, 1)):
        wroot = empty('a_wing_piv_%d' % (1 if sy > 0 else 0), (0.05, sy, 0.86), parent=wb, coll=c)
        wm = mat('wing_white', '#f6f7ff', 0.55, emit='#dfe6ff', es=0.25)
        for k in range(4):
            fe = add('feather', 'sphere', (0.1 - k * 0.16, sgn * (0.36 + k * 0.05), 0.12 + k * 0.11), rot=(sgn * (0.5 + k * 0.22), 0, 0.0), scale=(0.13, 0.62 - k * 0.06, 0.045), material=wm, parent=wroot, coll=c)
        wings.append(wroot)
    A['wb'] = wb; A['wings'] = wings
    # --- snowdrift + stuck board outside terminal entrance
    sd = add('a_drift', 'sphere', V('A', x0 + 1.0, yf - 1.5, 0.28), scale=(1.05, 0.85, 0.62), material=SNOW, coll=c)
    sb = sign_board(c, 'a_stuck_board', V('A', x0 + 0.95, yf - 1.75, 0.98), rot=(math.radians(68), 0.15, 0.2), text='ТАБЛО', size=0.34, font=FONT, w=1.7, h=0.62, board_col='#2f4fb0', text_col='#fff2c0', text_emit=1.2)
    A['drift'] = sd
    sd.hide_render = True
    sb['root'].scale = (0, 0, 0); A['stuck_board'] = sb
    # --- duty-free kiosk (left of terminal front)
    df = empty('a_dutyfree', V('A', -1.75, 2.25, 0), (0, 0, 0.06), coll=c)
    dparts = []
    dparts.append(add('df_base', 'box', (0, 0, 0.5), scale=(2.8, 1.1, 1.0), material=tex_mat('df_red', 'wood_plank_wall', scale=2.2, tint='#e0555c', space='world', nstr=0.9, value=1.45, rotz=math.pi / 2, norm=TEX_NORM.get('wood_plank_wall', 1.0)), parent=df, coll=c))
    dparts.append(add('df_top', 'box', (0, -0.02, 1.02), scale=(3.0, 1.24, 0.1), material=WHITE, parent=df, coll=c))
    dparts.append(add('df_shelf', 'box', (0, 0.42, 1.3), scale=(2.7, 0.22, 1.3), material=tex_mat('wbwood', 'wood_table_worn', scale=1.3, tint='#d08a4a', nstr=1.0, space='object', value=1.3, norm=TEX_NORM.get('wood_table_worn', 1.0)), parent=df, coll=c))
    # goods on shelf
    rng = random.Random(4)
    cols = ['#f0c040', '#4aa86a', '#e05a6a', '#4a8fd8', '#f08a3a', '#f4f0e0', '#9a5fc8']
    for k in range(9):
        gx = -1.15 + k * 0.29
        gz = 1.05 + (k % 2) * 0.52
        dparts.append(add('goods', 'cyl', (gx, 0.28, gz), scale=(0.10, 0.10, 0.26), material=mat('goods_' + cols[k % 7], cols[k % 7], 0.5), parent=df, coll=c))
        dparts.append(add('goods_top', 'sphere', (gx, 0.28, gz + 0.28), scale=(0.075, 0.075, 0.05), material=mat('goods_w', '#f4f0e0', 0.5), parent=df, coll=c))
    for px in (-1.35, 1.35):
        dparts.append(add('df_post', 'cyl', (px, -0.42, 1.0), scale=(0.05, 0.05, 1.55), material=WHITE, parent=df, coll=c))
    aw = stripe_mat('awning', '#e05a5a', '#fff4e6', scale=3.2, axis='X')
    dparts.append(add('df_awning', 'box', (0, -0.28, 2.52), rot=(0.32, 0, 0), scale=(3.2, 1.25, 0.09), material=aw, parent=df, coll=c))
    sgn = sign_board(c, 'df_sign', (0, -0.20, 2.94), rot=(math.pi / 2 - 0.15, 0, 0), text='ДЬЮТИ-ФРИ', size=0.42, font=FONT, w=2.9, h=0.62, board_col='#e8b030', text_col='#7a1f1f', text_emit=0.6, parent=df)
    dparts.append(sgn['root'])
    for px in (-1.15, 1.15):
        dparts.append(add('df_sigpost', 'cyl', (px, -0.20, 2.72), scale=(0.035, 0.035, 0.44), material=WHITE, parent=df, coll=c))
    dparts.append(sgn['root'])
    A['dutyfree'] = df; A['df_parts'] = dparts
    # --- baggage belt from a clothesline (right-front of terminal)
    bg = empty('a_belt', V('A', 0, 0, 0), coll=c)
    belt_x0, belt_x1, belt_y = TX + 1.1, TX + 3.5, yf - 1.6
    bparts = []
    for px in (belt_x0, belt_x1):
        bparts.append(add('belt_post', 'cyl', (px, belt_y, 0), scale=(0.07, 0.07, 1.25), material=tex_mat('polewood', 'bark_brown_02', scale=1.8, tint='#b08050', nstr=1.0, space='world', value=1.6, norm=TEX_NORM.get('bark_brown_02', 1.0)), parent=bg, coll=c))
        bparts.append(add('belt_torus', 'torus', (px, belt_y, 1.18), rot=(math.pi / 2, 0, 0), scale=(0.2, 0.2, 0.6), material=mat('rope', '#e8d8a8', 0.9), parent=bg, coll=c))
    for dy in (-0.2, 0.2):
        bparts.append(add('belt_rope', 'cyl', (belt_x0, belt_y + dy, 1.2), rot=(0, math.pi / 2, 0), scale=(0.03, 0.03, belt_x1 - belt_x0), material=mat('rope', '#e8d8a8', 0.9), parent=bg, coll=c))
    # laundry pegs hanging from the rope
    lcol = ['#e05a6a', '#4a8fd8', '#f0c040', '#4aa86a']
    for k in range(6):
        lx = belt_x0 + 0.5 + k * 0.62
        bparts.append(add('peg', 'box', (lx, belt_y - 0.24, 1.06), scale=(0.05, 0.05, 0.16), material=tex_mat('wbwood', 'wood_table_worn', scale=1.3, tint='#d08a4a', nstr=1.0, space='object', value=1.3, norm=TEX_NORM.get('wood_table_worn', 1.0)), parent=bg, coll=c))
        bparts.append(add('sock_h', 'box', (lx, belt_y - 0.24, 0.82), scale=(0.16, 0.05, 0.38), material=mat('laundry_' + lcol[k % 4], lcol[k % 4], 0.85), parent=bg, coll=c))
    bsign = sign_board(c, 'belt_sign', (0, 0, 0), text='БАГАЖ', size=0.3, font=FONT, w=1.9, h=0.5, board_col='#2f7a4a', text_emit=1.5)
    bsign['root'].location = V('A', (belt_x0 + belt_x1) / 2, belt_y - 0.15, 1.75)
    bparts.append(bsign['root'])
    A['belt'] = bg; A['belt_parts'] = bparts; A['belt_x0'] = belt_x0; A['belt_x1'] = belt_x1; A['belt_y'] = belt_y
    # luggage riding the belt (animated wrap)
    lug = []
    lcols = ['#d05050', '#3f8fd0', '#e0a030', '#5aa86a', '#9a5fc8']
    for k in range(5):
        lr = empty('a_luggage_%d' % k, (0, 0, 0), coll=c)
        add('case', 'box', (0, 0, 0.24), scale=(0.46, 0.26, 0.42), material=mat('case_' + lcols[k], lcols[k], 0.5), parent=lr, coll=c)
        add('case_band', 'box', (0, 0, 0.24), scale=(0.48, 0.27, 0.08), material=mat('case_band', '#f4ecd8', 0.5), parent=lr, coll=c)
        add('case_handle', 'torus', (0, 0, 0.50), scale=(0.14, 0.14, 0.25), material=mat('tire', '#1d1a22', 0.8), parent=lr, coll=c)
        lr.location = V('A', belt_x0, belt_y, 1.24)
        lug.append(lr)
    A['luggage'] = lug
    # --- radio tower with horn loudspeaker behind izba
    twr = empty('a_tower', V('A', -9.2, 17.8, 0), coll=c)
    secs = []
    red = mat('tower_red', '#d03a3a', 0.5)
    wht = mat('tower_white', '#eef0f5', 0.5)
    nsec = 7
    for s in range(nsec):
        z0 = s * 1.3
        w0 = 1.25 - s * 0.12; w1 = w0 - 0.12
        for sx in (-1, 1):
            for sy in (-1, 1):
                leg = add('leg', 'cyl', (sx * w0, sy * w0, z0), scale=(0.07, 0.07, 1.3 * 1.05), material=(red if s % 2 == 0 else wht), parent=twr, coll=c)
                leg.rotation_euler = Euler((-sy * 0.085, sx * 0.085, 0))
                leg.location = (sx * (w0 + w1) / 2 * 0.94, sy * (w0 + w1) / 2 * 0.94, z0)
        for zz, ww in ((0.0, w0), (0.65, (w0 + w1) / 2), (1.3, w1)):
            for k in range(4):
                a = k * math.pi / 2
                bar = add('bar', 'box', (0, 0, z0 + zz), rot=(0, 0, a + math.pi / 4), scale=(ww * 2.0, 0.06, 0.07), material=(red if s % 2 == 0 else wht), parent=twr, coll=c)
        sec = add('brace', 'box', (0, 0, z0 + 0.65), rot=(0, 0.72, 0.785), scale=(ww * 2.0, 0.05, 0.06), material=wht, parent=twr, coll=c)
        # section root: parent legs/bars? simpler: collect children added by tracking
    # simpler reveal: sections as empty children -> rebuild: store objects by name order
    secs = [o for o in twr.children]
    A['tower'] = twr; A['tower_parts'] = secs
    top_z = nsec * 1.3
    siblings = []
    for k, (ang, tilt) in enumerate([(math.radians(-35), -0.25), (math.radians(0), 0.0), (math.radians(35), 0.25)]):
        hr = empty('horn_%d' % k, (0, 0, top_z + 0.35), rot=(0, 0, ang), parent=twr, coll=c)
        add('horn_cone', 'cone', (0, 0, 0.0), rot=(0, math.pi / 2 + tilt, 0), scale=(0.62, 0.62, 0.95), material=mat('horn', '#f4efe2', 0.45), parent=hr, coll=c).data = cone_mesh(seg=20, r_top=0.28)
        add('horn_back', 'sphere', (0, 0, -0.05), scale=(0.26, 0.26, 0.3), material=mat('horn_d', '#9aa0ad', 0.5), parent=hr, coll=c)
        siblings.append(hr)
    tcap = add('tower_cap', 'cyl', (0, 0, top_z - 0.05), scale=(0.95, 0.95, 0.12), material=wht, parent=twr, coll=c)
    tmast = add('tower_mast', 'cyl', (0, 0, top_z + 0.05), scale=(0.05, 0.05, 1.5), material=wht, parent=twr, coll=c)
    A['tower_parts'] += [tcap, tmast]
    tl = add('tower_lamp', 'sphere', (0, 0, top_z + 1.6), scale=(0.14, 0.14, 0.14), material=mat('tower_lamp', '#ff4040', 0.4, emit='#ff3030', es=22.0), parent=twr, coll=c)
    A['horns'] = siblings; A['tower_lamp'] = tl; A['tower_top'] = top_z
    # sound wave rings from horns (emit arcs)
    A['waves'] = []
    # --- motoblock-bus
    bus = empty('a_bus', V('A', 4.0, 0.0, 0.0), (0, 0, 0), coll=c)
    B = H['A']['bus'] = {}
    mb = empty('bus_moto', (0, 0, 0), parent=bus, coll=c)
    add('moto_body', 'box', (0, 0, 0.62), scale=(1.15, 0.62, 0.5), material=tex_mat('moto_red', 'metal_plate_02', scale=3.0, tint='#e04848', space='world', nstr=0.7, value=1.9, metal=0.25, rough_mul=0.6, coat=0.4, norm=TEX_NORM.get('metal_plate_02', 1.0)), parent=mb, coll=c)
    add('moto_engine', 'box', (-0.15, 0, 0.82), scale=(0.55, 0.46, 0.36), material=tex_mat('moto_gray', 'metal_plate_02', scale=3.2, tint='#6a7280', space='world', nstr=0.7, value=1.6, metal=0.55, rough_mul=0.6, norm=TEX_NORM.get('metal_plate_02', 1.0)), parent=mb, coll=c)
    add('moto_exhaust', 'cyl', (-0.15, 0.24, 0.98), scale=(0.05, 0.05, 0.55), material=mat('moto_gray', '#3a3f4a', 0.5), parent=mb, coll=c)
    add('moto_fender', 'box', (0.62, 0, 0.95), rot=(0, 0.3, 0), scale=(0.62, 0.42, 0.1), material=mat('moto_red', '#d03838', 0.5), parent=mb, coll=c)
    for sy in (-0.42, 0.42):
        add('moto_wheel', 'cyl', (0.15, sy, 0.44), rot=(math.pi / 2, 0, 0), scale=(0.44, 0.44, 0.16), material=mat('tire', '#1d1a22', 0.8), parent=mb, coll=c)
        add('moto_hub', 'cyl', (0.15, sy * 1.1, 0.44), rot=(math.pi / 2, 0, 0), scale=(0.2, 0.2, 0.06), material=mat('brass', '#e8b03a', 0.25, metal=0.9), parent=mb, coll=c)
        add('moto_handle', 'cyl', (-0.55, sy * 0.5, 1.25), rot=(0, -0.55, 0), scale=(0.045, 0.045, 0.9), material=mat('moto_gray', '#3a3f4a', 0.5), parent=mb, coll=c)
    add('moto_bar', 'cyl', (-0.78, 0, 1.62), rot=(math.pi / 2, 0, 0), scale=(0.04, 0.04, 0.62), material=mat('moto_gray', '#3a3f4a', 0.5), parent=mb, coll=c)
    B['moto'] = mb
    # trailer (bus) parts — revealed one by one at shot 25
    tr = empty('bus_trailer', (2.9, 0, 0), parent=bus, coll=c)
    tparts = []
    tparts.append(add('bus_chassis', 'box', (0, 0, 0.62), scale=(3.5, 1.7, 0.2), material=mat('moto_gray', '#3a3f4a', 0.5), parent=tr, coll=c))
    bm_ = tex_mat('bus_blue', 'metal_plate_02', scale=1.5, tint='#4a7ad8', space='world', nstr=0.7, value=1.9, metal=0.25, rough_mul=0.55, coat=0.5, norm=TEX_NORM.get('metal_plate_02', 1.0))
    tparts.append(add('bus_floor', 'box', (0, 0, 0.86), scale=(3.6, 1.8, 0.24), material=bm_, parent=tr, coll=c))
    tparts.append(add('bus_side_l', 'box', (0, 0.85, 1.72), scale=(3.6, 0.16, 1.5), material=bm_, parent=tr, coll=c))
    tparts.append(add('bus_side_r', 'box', (0, -0.85, 1.72), scale=(3.6, 0.16, 1.5), material=bm_, parent=tr, coll=c))
    tparts.append(add('bus_back', 'box', (-1.72, 0, 1.72), scale=(0.16, 1.7, 1.5), material=bm_, parent=tr, coll=c))
    tparts.append(add('bus_front', 'box', (1.72, 0, 1.72), scale=(0.16, 1.7, 1.5), material=bm_, parent=tr, coll=c))
    bs = add('bus_roof', 'box', (0, 0, 2.56), scale=(3.9, 2.0, 0.2), material=tex_mat('bus_roofc', 'metal_plate_02', scale=1.6, tint='#e8ecf6', space='world', nstr=0.6, value=2.2, metal=0.2, rough_mul=0.6, coat=0.4, norm=TEX_NORM.get('metal_plate_02', 1.0)), parent=tr, coll=c); tparts.append(bs)
    tparts.append(add('bus_roofsnow', 'box', (0, 0, 2.72), scale=(3.95, 2.05, 0.14), material=SNOW, parent=tr, coll=c))
    for wx in (-1.2, 1.2):
        for sy in (-0.9, 0.9):
            tparts.append(add('bus_wheel', 'cyl', (wx, sy, 0.46), rot=(math.pi / 2, 0, 0), scale=(0.46, 0.46, 0.18), material=mat('tire', '#1d1a22', 0.8), parent=tr, coll=c))
            tparts.append(add('bus_hub', 'cyl', (wx, sy * 1.1, 0.46), rot=(math.pi / 2, 0, 0), scale=(0.2, 0.2, 0.06), material=mat('brass', '#e8b03a', 0.25, metal=0.9), parent=tr, coll=c))
    # windows (emissive frames on both sides)
    for sx in (-1.05, 0.0, 1.05):
        for sy, sgn in ((-0.94, -1), (0.94, 1)):
            tparts.append(add('bus_win', 'box', (sx, sy, 1.95), scale=(0.78, 0.05, 0.6), material=WARM_SOFT, parent=tr, coll=c))
    # driver window + headlights on the front face, small plate on the street side
    tparts.append(add('bus_winf', 'box', (1.81, 0, 1.95), scale=(0.05, 1.3, 0.6), material=WARM_SOFT, parent=tr, coll=c))
    for hy in (-0.55, 0.55):
        tparts.append(add('bus_lamp', 'sphere', (1.82, hy, 1.02), scale=(0.07, 0.13, 0.13), material=mat('bus_lamp', '#fff0b0', 0.3, emit='#ffe28a', es=2.0), parent=tr, coll=c))
    tparts.append(add('bus_bumper', 'box', (1.84, 0, 0.74), scale=(0.12, 1.6, 0.16), material=mat('moto_gray', '#b8c0cc', 0.4, metal=0.6), parent=tr, coll=c))
    tparts.append(sign_board(c, 'bus_plate', (0, -0.97, 2.36), text='ТЕРМИНАЛ', size=0.17, font=FONT, w=1.7, h=0.30, board_col='#2f4fb0', text_col='#fff2c0', text_emit=1.6, parent=tr)['root'])
    # simple roof rack with luggage
    tparts.append(add('bus_rack', 'box', (0, 0, 3.04), scale=(1.3, 0.9, 0.36), material=mat('case_6', '#d05050', 0.5), parent=tr, coll=c))
    B['trailer'] = tr; B['tparts'] = tparts
    # bus passengers (grandmas inside trailer, visible through side windows from the street side (-Y))
    bps = []
    for i, (px, gid) in enumerate([(-1.05, 0), (0.0, 3), (1.05, 5)]):
        nm, coat, scarf, mitten, gl = K.GRANDMAS[gid]
        g = K.make_grandma('bus_pass_%d' % i, c, (px, -0.42, 0.80), rotz=0.0, coat=coat, scarf=scarf, mitten=mitten, glasses=gl, scale=0.66)
        g['root'].parent = tr
        g['root'].rotation_euler = Euler((0, 0, 0.0))
        bps.append(g)
    B['passengers'] = bps
    A['bus_obj'] = bus; A['bus_obj_data'] = B
    # reveal per-part for interior counter etc not needed
    # terminal interior back shelf with goods - simple
    # --- pigeons of set A (flying, animated per-frame by shots)
    A['pigeon_home'] = Vector(V('A', 3.0, 6.2, 5.9))
    return A

# ====================================================================== SET B (street)
def build_B():
    c = COL['B']; ox, oy = OFF['B']
    B = H['B'] = {}
    izba(c, 'b_izba_l', V('B', -8.5, 15.5), wall='#3f6cc4', W=5.6, D=4.6, wall_h=2.8, roof_h=1.7, win_xs=(-1.5, 1.5), scale=0.92) if False else None
    izba(c, 'b_izba_l', V('B', -8.0, 16.0), wall='#3f6cc4', win_xs=(-1.7, 1.7))
    izba(c, 'b_izba_r', V('B', 8.5, 17.2), wall='#3f6cc4', win_xs=(-1.7, 1.7), seed=5)
    izba(c, 'b_izba_m', V('B', 0.5, 22.5), wall='#b0503a', W=5.4, D=4.4, win_xs=(-1.5, 1.5), seed=6)
    point_light(c, 'b_wl1', V('B', -8.0, 11.8, 2.0), energy=230, color='#ffb060')
    point_light(c, 'b_wl2', V('B', 8.5, 12.8, 2.0), energy=230, color='#ffb060')
    lantern(c, V('B', -3.1, 4.0, 0), h=2.4, energy=60, name='b_lantern1')
    lantern(c, V('B', 3.1, 4.2, 0), h=2.4, energy=60, name='b_lantern2')
    lantern(c, V('B', 9.6, 5.6, 0), h=2.3, energy=45, name='b_lantern3')
    tree_belt(c, ox, oy + 22.5, 40, 24, 1.6, 1.8, 2.6, seed=21)
    tree_belt(c, ox, oy + 27.0, 46, 27, 2.0, 2.2, 3.2, seed=24)
    tree_belt(c, ox - 18, oy + 10, 7, 4, 9, 1.0, 1.8, seed=22)
    tree_belt(c, ox + 18, oy + 10, 8, 4, 9, 1.0, 1.8, seed=23)
    # poles with mini dovecotes along the street
    B['poles'] = []
    for i, (px, py, h, rc, sc) in enumerate([(-10.5, 3.0, 3.4, '#d05050', 0.95), (-5.2, 2.2, 3.5, '#f0a030', 1.0), (0.0, 2.6, 3.6, '#3f9a6a', 1.02), (5.2, 2.2, 3.5, '#9a5fc8', 1.0), (10.5, 3.0, 3.4, '#3f6fc8', 0.95)]):
        B['poles'].append(mini_pole(c, 'b_pole_%d' % i, V('B', px, py), h=h, roof=rc, scale=sc))
    for (mx, my, r) in [(-13, 6.5, 1.6), (13.5, 7, 1.8), (3.2, 8.4, 1.1)]:
        add('mound', 'sphere', V('B', mx, my, r * 0.1), scale=(r, r * 0.7, r * 0.3), material=SNOW, coll=c)
    # a small fence along both sides of the road
    fr = empty('b_fr', (ox, oy, 0), coll=c)
    fence(c, fr, (-14, 9.2), (-3.6, 9.2), 34)
    fence(c, fr, (3.8, 9.4), (14, 9.4), 34)
    return B

# ====================================================================== SET D (neighbour village)
def build_D():
    c = COL['D']; ox, oy = OFF['D']
    D = H['D'] = {}
    iz1 = izba(c, 'd_izba_1', V('D', -3.6, 11.0), wall='#3f6cc4', win_xs=(-1.7, 1.7), seed=31)
    iz2 = izba(c, 'd_izba_2', V('D', 6.4, 13.5), wall='#3f6cc4', win_xs=(-1.7, 1.7), seed=32)
    D['iz1'] = iz1; D['iz2'] = iz2
    point_light(c, 'd_wl1', V('D', -3.6, 7.6, 2.0), energy=220, color='#ffb060')
    point_light(c, 'd_wl2', V('D', 6.4, 10.2, 2.0), energy=200, color='#ffb060')
    woodpile(c, V('D', 1.7, 9.6, 0), rotz=-0.1, rows=4, per_row=5, seed=7)
    lantern(c, V('D', -7.6, 5.6, 0), h=2.35, energy=55, name='d_lantern1')
    lantern(c, V('D', 4.2, 6.3, 0), h=2.3, energy=45, name='d_lantern2')
    tree_belt(c, ox, oy + 21.0, 40, 24, 1.6, 1.7, 2.6, seed=41)
    tree_belt(c, ox, oy + 25.5, 46, 26, 2.0, 2.2, 3.2, seed=44)
    tree_belt(c, ox - 16, oy + 9, 7, 4, 8, 1.0, 1.7, seed=42)
    tree_belt(c, ox + 17, oy + 10, 7, 4, 8, 1.0, 1.7, seed=43)
    fence(c, empty('d_fr', (ox, oy, 0), coll=c), (-10, 7.0), (-0.2, 7.0), 26)
    fence(c, empty('d_fr', (ox, oy, 0), coll=c), (2.2, 7.4), (12, 7.4), 26)
    for (mx, my, r) in [(-10.5, 4.0, 1.5), (11.5, 4.6, 1.7), (1.0, 6.2, 0.9)]:
        add('mound', 'sphere', V('D', mx, my, r * 0.1), scale=(r, r * 0.7, r * 0.3), material=SNOW, coll=c)
    # mallet / empty letterbox on a post (no letters)
    add('pillar_box', 'box', V('D', 0.9, 4.6, 1.5), scale=(0.55, 0.4, 0.42), material=mat('box_blue', '#3f6fc8', 0.6), coll=c)
    add('pillar_post', 'cyl', V('D', 0.9, 4.6, 0.0), scale=(0.07, 0.07, 1.35), material=tex_mat('polewood', 'bark_brown_02', scale=1.8, tint='#b08050', nstr=1.0, space='world', value=1.6, norm=TEX_NORM.get('bark_brown_02', 1.0)), coll=c)
    add('pillar_snow', 'box', V('D', 0.9, 4.6, 1.75), scale=(0.62, 0.46, 0.1), material=SNOW, coll=c)
    D['flag_root'] = iz1['root']  # flags are built on iz1 roof below (in local coords of iz1)
    # rooftop flag + windsock sock on poles (children of izba 1 root, local coords)
    froot = empty('d_flag', (-0.6, 0.0, 4.15), parent=iz1['root'], coll=c)
    add('d_flag_pole', 'cyl', (0, 0, 0), scale=(0.05, 0.05, 1.6), material=mat('polemetal', '#c8cede', 0.3, metal=0.7), parent=froot, coll=c)
    flag = empty('d_flag_wave', (0.04, 0, 1.08), parent=froot, coll=c)
    add('d_flag_cloth', 'box', (0.86, 0, 0), scale=(1.62, 0.05, 1.0), material=mat('flag_red', '#e03a3a', 0.6, emit='#e03a3a', es=0.3), parent=flag, coll=c)
    sroot = empty('d_sock', (1.2, 0.0, 4.05), parent=iz1['root'], coll=c)
    add('d_sock_pole', 'cyl', (0, 0, 0), scale=(0.05, 0.05, 1.9), material=mat('polemetal', '#c8cede', 0.3, metal=0.7), parent=sroot, coll=c)
    sock = empty('d_sock_swing', (0, -0.02, 1.86), parent=sroot, coll=c)
    add('d_sock_ring', 'torus', (0, 0, 0), rot=(0, math.pi / 2, 0), scale=(0.42, 0.42, 0.42), material=mat('brass', '#e8b03a', 0.25, metal=0.9), parent=sock, coll=c).data = torus_mesh(R=1.0, r=0.14)
    sm = stripe_mat('sock_stripe', '#ff8a3a', '#fff4e6', scale=5.5, axis='Z')
    add('d_sock_cloth', 'cone', (0.12, 0, 0), rot=(0, math.pi / 2, 0), scale=(0.42, 0.42, 1.85), material=sm, parent=sock, coll=c).data = cone_mesh(r_top=0.62)
    D['flag'] = flag; D['sock'] = sock; D['flag_root'] = froot; D['sock_root'] = sroot
    return D

# ====================================================================== SET E (terminal interior)
def build_E():
    c = COL['E']; ox, oy = OFF['E']
    E = H['E'] = {}
    rng = random.Random(77)
    # floor
    fl = add('e_floor', 'box', V('E', 0, 0, -0.1), scale=(11.5, 8.5, 0.2), material=tex_mat('efloor', 'plank_flooring_02', scale=0.85, tint='#d08a4a', nstr=1.0, space='world', value=1.2, norm=TEX_NORM.get('plank_flooring_02', 1.0)), coll=c)
    # walls: back (y=4.0), left (x=-5.4), right (x=5.4) in warm logs
    lm = PLOG('elog', '#d89050', scale=1.15, value=1.3)
    lm2 = PLOG('elog_d', '#c07838', scale=1.15, value=1.25)
    for i in range(12):
        z = 0.18 + i * 0.36
        add('e_logb', 'cyl', V('E', -6.0, 4.0, z), rot=(0, math.pi / 2, 0), scale=(0.21, 0.21, 12.0), material=lm, coll=c)
        for sx in (-5.4, 5.4):
            add('e_logs', 'cyl', V('E', sx, 4.0 + 0.4, z + 0.18), rot=(math.pi / 2, 0, 0), scale=(0.21, 0.21, 9.2), material=lm2, coll=c)
    # front pillars (partial)
    for px in (-5.4, -1.8, 1.8, 5.4):
        add('e_post', 'cyl', V('E', px, -4.0, 0), scale=(0.2, 0.2, 4.2), material=lm2, coll=c)
    add('e_beam', 'box', V('E', 0, -4.0, 4.25), scale=(11.4, 0.3, 0.3), material=lm2, coll=c)
    # ceiling
    add('e_ceil', 'box', V('E', 0, 0, 4.55), scale=(11.6, 8.8, 0.2), material=PLOG('eceil', '#d08a50', scale=1.5, value=1.5, asset='wood_plank_wall'), coll=c)
    for by in (-2.5, 0, 2.5):
        add('e_cbeam', 'cyl', V('E', -5.6, by, 4.25), rot=(0, math.pi / 2, 0), scale=(0.15, 0.15, 11.2), material=lm2, coll=c)
    # ceiling garland bulbs (two strings)
    for gy in (-2.2, 1.6):
        garland(c, empty('e_g_%d' % int(gy), (ox, oy, 0), coll=c), V('E', -5.0, gy, 4.05), V('E', 5.0, gy, 4.05), 15, sag=0.28, r=0.07)
    # skylight window in back wall: emissive cool panel to show cold outside
    E['win'] = add('e_window', 'box', V('E', -2.8, 3.72, 2.45), scale=(1.7, 0.06, 1.3), material=mat('night_glass', '#1e3068', 0.12, emit='#5f80d8', es=0.55, coat=0.8, spec=0.8), coll=c)
    for dx_ in (-0.425, 0.425):
        add('e_winfr', 'box', V('E', -2.8 + dx_, 3.685, 2.45), scale=(0.07, 0.08, 1.30), material=WHITE, coll=c)
    add('e_winfr', 'box', V('E', -2.8, 3.685, 2.45), scale=(1.70, 0.08, 0.07), material=WHITE, coll=c)
    add('e_winsill', 'box', V('E', -2.8, 3.60, 1.74), scale=(2.1, 0.26, 0.12), material=tex_mat('winsill', 'wood_table_worn', scale=2.2, tint='#e0b880', nstr=0.9, space='world', value=1.35, norm=TEX_NORM.get('wood_table_worn', 1.0)), coll=c)
    for dx in (-0.93, 0.93):
        add('e_winfr', 'box', V('E', -2.8 + dx, 3.68, 2.45), scale=(0.14, 0.1, 1.56), material=WHITE, coll=c)
    for dz in (-0.73, 0.73):
        add('e_winfr', 'box', V('E', -2.8, 3.68, 2.45 + dz), scale=(2.0, 0.1, 0.14), material=WHITE, coll=c)
    # counter/desk across the back
    add('e_counter', 'box', V('E', 0.3, 3.33, 0.5), scale=(7.4, 0.5, 1.0), material=mat('counter_blue', '#2f5fb8', 0.6), coll=c)
    add('e_counter_top', 'box', V('E', 0.3, 3.33, 1.04), scale=(7.7, 0.64, 0.1), material=tex_mat('wood_top', 'wood_table_worn', scale=2.2, tint='#e0b880', nstr=0.9, space='world', value=1.35, coat=0.25, norm=TEX_NORM.get('wood_table_worn', 1.0)), coll=c)
    add('e_counter_base', 'box', V('E', 0.3, 3.33, 0.08), scale=(7.5, 0.52, 0.16), material=WHITE, coll=c)
    # patterned rug in the middle of the hall
    add('e_rug', 'plane', V('E', 0.5, 0.5, 0.012), scale=(4.8, 3.0, 1.0), material=tex_mat('rug', 'knitted_fleece', scale=1.6, tint='#c0504a', nstr=1.0, space='world', value=1.6), coll=c)
    add('e_rug_b', 'plane', V('E', 0.5, 0.5, 0.016), scale=(4.1, 2.3, 1.0), material=tex_mat('rug_b', 'knitted_fleece', scale=1.9, tint='#e8c070', nstr=1.0, space='world', value=1.5), coll=c)
    add('e_rug_c', 'plane', V('E', 0.5, 0.5, 0.020), scale=(3.2, 1.6, 1.0), material=tex_mat('rug_c', 'knitted_fleece', scale=2.2, tint='#8a3a4a', nstr=1.0, space='world', value=1.4), coll=c)
    # shelf with jars on the back wall
    add('e_shelf', 'box', V('E', 2.6, 3.72, 1.75), scale=(3.0, 0.34, 0.08), material=PLOG('eceil', '#d08a50', scale=1.5, value=1.5, asset='wood_plank_wall'), coll=c)
    for k, (jx, jc) in enumerate([(1.35, '#e8b040'), (1.75, '#d05a4a'), (2.15, '#5aa86a'), (2.6, '#e8d8b0'), (3.05, '#c87830'), (3.45, '#8a5fc8')]):
        add('e_jar', 'cyl', V('E', jx, 3.70, 1.79), scale=(0.11, 0.11, 0.26 + 0.04 * (k % 2)), material=mat('jar_' + jc, jc, 0.25, coat=0.6), coll=c)
        add('e_jar_lid', 'cyl', V('E', jx, 3.70, 2.05 + 0.04 * (k % 2)), scale=(0.115, 0.115, 0.045), material=mat('jar_lid', '#d8c8a0', 0.35, metal=0.6), coll=c)
    # small bench for waiting in front of counter
    # stove (печка) on the left
    st = empty('e_stove', V('E', -2.65, 2.25, 0), coll=c)
    add('st_body', 'box', (0, 0, 0.95), scale=(1.25, 1.15, 1.9), material=mat('stove_white', '#e8e4dc', 0.6), parent=st, coll=c)
    add('st_brick1', 'box', (0, 0, 1.95), scale=(1.4, 1.3, 0.14), material=mat('brick', '#b84a32', 0.8), parent=st, coll=c)
    add('st_top', 'box', (0, 0, 2.25), scale=(1.05, 1.0, 0.5), material=mat('stove_white', '#e8e4dc', 0.6), parent=st, coll=c)
    add('st_pipe', 'cyl', (0, 0.1, 2.5), scale=(0.15, 0.15, 1.9), material=mat('pipe', '#4a4f5a', 0.4, metal=0.6), parent=st, coll=c)
    add('st_mouth', 'box', (0, -0.6, 0.78), scale=(0.74, 0.08, 0.56), material=mat('stove_in', '#221410', 0.9), parent=st, coll=c)
    fire = add('st_fire', 'sphere', (0, -0.62, 0.74), scale=(0.27, 0.06, 0.17), material=mat('fire', '#ff7a1a', 0.4, emit='#ff8a1a', es=14.0), parent=st, coll=c)
    add('st_frame', 'box', (0, -0.62, 1.10), scale=(0.9, 0.1, 0.1), material=mat('pipe', '#4a4f5a', 0.4, metal=0.6), parent=st, coll=c)
    add('st_valve', 'torus', (0.2, -0.64, 1.25), rot=(math.pi / 2, 0, 0), scale=(0.12, 0.12, 0.25), material=mat('brass', '#e8b03a', 0.25, metal=0.9), parent=st, coll=c)
    E['stove'] = st; E['fire'] = fire
    E['stove_light'] = point_light(c, 'e_fire_light', V('E', -2.55, 1.25, 0.9), energy=0, color='#ff8a30', radius=0.5)
    # fan (вентилятор) on the right
    fan = empty('e_fan', V('E', 2.95, 1.05, 0), coll=c)
    add('fan_base', 'cyl', (0, 0, 0.0), scale=(0.45, 0.45, 0.1), material=mat('fan_metal', '#3f8fa8', 0.4, metal=0.3), parent=fan, coll=c)
    add('fan_pole', 'cyl', (0, 0, 0.08), scale=(0.07, 0.07, 1.35), material=mat('fan_metal', '#3f8fa8', 0.4, metal=0.3), parent=fan, coll=c)
    fhead = empty('e_fan_head', (0, 0, 1.5), rot=(-0.15, 0, 0.35), parent=fan, coll=c)
    add('fan_motor', 'cyl', (0, 0.14, 0), rot=(math.pi / 2, 0, 0), scale=(0.2, 0.2, 0.34), material=mat('fan_metal', '#3f8fa8', 0.4, metal=0.3), parent=fhead, coll=c)
    add('fan_cage', 'torus', (0, -0.04, 0), rot=(math.pi / 2, 0, 0), scale=(0.62, 0.62, 0.3), material=mat('fan_cage', '#e8ecf6', 0.4, metal=0.5), parent=fhead, coll=c).data = torus_mesh(R=1.0, r=0.07)
    for k in range(8):
        a = k * math.pi / 4
        add('fan_guard', 'box', (math.cos(a) * 0.31, -0.10, math.sin(a) * 0.31), rot=(0, -a, 0), scale=(0.62, 0.03, 0.04), material=mat('fan_cage', '#e8ecf6', 0.4, metal=0.5), parent=fhead, coll=c)
    add('fan_cap', 'sphere', (0, -0.14, 0), scale=(0.10, 0.05, 0.10), material=mat('brass', '#e8b03a', 0.25, metal=0.9), parent=fhead, coll=c)
    blades = empty('e_fan_blades', (0, 0.02, 0), parent=fhead, coll=c)
    for k in range(3):
        a = k * 2 * math.pi / 3
        add('blade', 'box', (math.cos(a) * 0.27, 0, math.sin(a) * 0.27), rot=(0.35, -a, 0), scale=(0.48, 0.045, 0.16), material=mat('fan_blade', '#8fd0e0', 0.4), parent=blades, coll=c)
    E['fan'] = fan; E['fan_head'] = fhead; E['fan_blades'] = blades
    # the old single board (gets blown away)
    old = sign_board(c, 'e_board_old', V('E', 0.35, 2.2, 3.25), text='ТАБЛО', size=0.40, font=FONT, w=2.2, h=0.80, board_col='#2f4fb0', text_col='#fff2c0', text_emit=2.0)
    E['board_old'] = old
    for dx in (-0.95, 0.95):
        add('e_bhanger', 'cyl', V('E', 0.35 + dx, 2.22, 3.65), scale=(0.018, 0.018, 0.46), material=mat('rope', '#e8d8a8', 0.9), coll=c)
    # three boards for the three flights
    E['boards3'] = []
    for i, (bx, txt) in enumerate([(-1.02, 'БАНЯ'), (0.50, 'СЕЛЬПО'), (2.02, 'РАЙЦЕНТР')]):
        b = sign_board(c, 'e_board_%d' % i, V('E', bx, 2.18, 3.42), text=txt, size=0.26, font=FONT, w=1.36, h=0.54, board_col='#2f4fb0', text_col='#fff2c0', text_emit=2.4)
        for dx in (-0.6, 0.6):
            add('e_b3hanger', 'cyl', V('E', bx + dx, 2.20, 3.70), scale=(0.018, 0.018, 0.38), material=mat('rope', '#e8d8a8', 0.9), coll=c)
        E['boards3'].append(b)
    # lights inside: cool night base + warm bulbs
    E['l0'] = point_light(c, 'e_light_a', V('E', 0.3, -0.6, 3.5), energy=340, color='#e8eeff')
    E['l1'] = point_light(c, 'e_light_b', V('E', -1.8, 0.4, 3.4), energy=300, color='#ffd08a')
    E['l2'] = point_light(c, 'e_light_c', V('E', 2.2, 0.4, 3.4), energy=300, color='#ffd08a')
    # snowdrift + stuck board outside the open front (seen through the doorway)
    add('e_drift', 'sphere', V('E', -1.42, -0.80, 0.14), scale=(0.95, 0.72, 0.56), material=SNOW, coll=c)
    add('e_drift2', 'sphere', V('E', -0.50, -0.55, 0.07), scale=(0.70, 0.56, 0.40), material=SNOW, coll=c)
    stb = sign_board(c, 'e_stuck', V('E', -1.40, -0.82, 0.92), rot=(math.radians(56), 0.10, 0.24), text='ТАБЛО', size=0.38, font=FONT, w=1.72, h=0.62, board_col='#2f4fb0', text_col='#fff2c0', text_emit=2.2)
    E['stuck'] = stb
    add('e_moonfill', 'sphere', V('E', 0.0, -9.0, 5.0), scale=(0.01, 0.01, 0.01), material=SNOW, coll=c)
    # floor extension outside the front
    add('e_outfloor', 'box', V('E', 0, -5.6, -0.08), scale=(12.0, 4.0, 0.14), material=SNOW, coll=c)
    return E

# ====================================================================== characters placement (per set)
def build_cast():
    cA = COL['A']
    A = H['A']
    # A: Styopa + 3 grandmas on the bench + a couple standing
    A['styopa'] = K.make_styopa(cA, V('A', -1.0, 4.3, 0), rotz=0.25)
    A['grannies'] = []
    for i, (gx, gy, rz, gid) in enumerate([(-7.4, 5.0, 0.0, 0), (-6.45, 5.05, 0.0, 2), (-5.5, 5.0, 0.0, 3)]):
        nm, coat, scarf, mitten, gl = K.GRANDMAS[gid]
        g = K.make_grandma('a_granny_%d' % i, cA, V('A', gx, gy, 0.28), rotz=rz, coat=coat, scarf=scarf, mitten=mitten, glasses=gl, scale=0.92)
        A['grannies'].append(g)
    # extra grandmas (appear in later scenes: passenger queue)
    A['crowd'] = []
    for i in range(6):
        nm, coat, scarf, mitten, gl = K.GRANDMAS[(i + 1) % 8]
        g = K.make_grandma('a_crowd_%d' % i, cA, V('A', -6.0 + i * 1.3, 2.2, 0), rotz=0.0, coat=coat, scarf=scarf, mitten=mitten, glasses=gl, scale=0.92)
        A['crowd'].append(g)
    # B: walker grandma
    cB = COL['B']
    nm, coat, scarf, mitten, gl = K.GRANDMAS[5]
    H['B']['walker'] = K.make_grandma('b_walker', cB, V('B', -8.0, 1.0, 0), rotz=-math.pi / 2, coat='#c92f8a', scarf='#4f8fd8', mitten='#f7d9e0', glasses=True, scale=0.95)
    # suitcase for walker
    sk = empty('b_suitcase', V('B', 0, 0, 0), coll=cB)
    add('sc_body', 'box', (0, 0, 0.3), scale=(0.5, 0.28, 0.6), material=mat('case_b', '#c87830', 0.55), parent=sk, coll=cB)
    add('sc_strap', 'box', (0, 0, 0.3), scale=(0.52, 0.29, 0.1), material=mat('case_band', '#f4ecd8', 0.5), parent=sk, coll=cB)
    H['B']['suitcase'] = sk
    # D: three neighbour grandmas
    cD = COL['D']
    H['D']['angry'] = []
    for i, (gx, gy, rz, gid) in enumerate([(-1.9, 3.6, 0.0, 2), (-0.6, 3.9, 0.0, 3), (0.8, 3.5, 0.0, 0)]):
        nm, coat, scarf, mitten, gl = K.GRANDMAS[gid]
        g = K.make_grandma('d_angry_%d' % i, cD, V('D', gx, gy, 0), rotz=rz, coat=coat, scarf=scarf, mitten=mitten, glasses=gl, scale=0.95)
        H['D']['angry'].append(g)
    # E: six passengers + Styopa
    cE = COL['E']
    E = H['E']
    E['pas'] = []
    for i, (px, gid) in enumerate([(-1.9, 0), (-0.7, 1), (0.5, 2), (1.7, 3), (-1.2, 4), (1.0, 5)]):
        nm, coat, scarf, mitten, gl = K.GRANDMAS[gid]
        g = K.make_grandma('e_pass_%d' % i, cE, V('E', px, 2.95, 0.0), rotz=0.0, coat=coat, scarf=scarf, mitten=mitten, glasses=gl, scale=0.84)
        E['pas'].append(g)
    E['styopa'] = K.make_styopa(cE, V('E', -0.4, 1.25, 0.0), rotz=0.0, scale=0.95)

# ====================================================================== pigeons (global pool)
def build_pigeons():
    A = H['A']; B = H['B']; D = H['D']
    cA, cB = COL['A'], COL['B']
    A['pg'] = [K.make_pigeon('a_pg_%d' % i, cA, V('A', -6 + i, 8, 6), color=i, letter=(i % 2 == 0), scale=1.25) for i in range(7)]
    B['pg'] = [K.make_pigeon('b_pg_%d' % i, cB, V('B', -8 + i * 2, 6, 6), color=i, letter=True, scale=1.25) for i in range(8)]
    A['pg_perch'] = [K.make_pigeon('a_pgp_%d' % i, cA, V('A', 2.2 + i * 0.5, 5.55, 5.42 + (0.42 if i % 2 else 0.0)), color=i, letter=False, scale=1.25, rotz=0.2 if i % 2 else -0.2) for i in range(4)]
    E = H['E']
    for p in A['pg'] + B['pg']:
        p['root'].hide_render = True
