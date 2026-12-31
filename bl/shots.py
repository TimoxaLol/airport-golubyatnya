"""Storyboard: 25 shots — cameras, moods, snow, absolute per-frame animation."""
import bpy, math, random, os
from mathutils import Vector, Euler, Matrix
import core as C
import sets as S
import world as W
import cast as K
import fx
import holo
from fx import clamp, smooth, ease_out, ease_in, ease_back, lerp, vlerp, pulse, wrap, vis, BASES, grow, set_cam, Snow
from core import hx

FPS = 60
TOTAL = 5739            # 95.65 s * 60
H = W.H; COL = W.COL; OFF = W.OFF; P = W.V
X = {}
SC = {}
SHOTS = []

# ------------------------------------------------------------------ moods
# v2 moods: art-directed gradient sky for the camera + Poly Haven HDRI for ambient light/reflections.
MOODS = {
    'dusk':      dict(zen='#26286e', mid='#c0568c', hor='#ff9460', ws=1.0, hdr='qwantani_sunset_puresky.hdr', rotz=math.radians(20), hsat=1.0, hval=1.0, hs=0.55,
                      sun='#ffb47a', se=3.6, sr=(62, 0, -42), fill='#7a8cff', fe=0.5, exp=0.40, cloud='#ffd9c0', cl=0.95),
    'dusk_late': dict(zen='#181850', mid='#7a3478', hor='#ff7a68', ws=0.9, hdr='qwantani_dusk_2_puresky.hdr', rotz=math.radians(60), hsat=1.1, hval=0.85, hs=0.50,
                      sun='#ff9a70', se=3.1, sr=(66, 0, -42), fill='#6a7dff', fe=0.45, exp=0.45, cloud='#f0a8b0', cl=0.9),
    'blizzard':  dict(zen='#6a7ab0', mid='#98a4d0', hor='#dfe4f4', ws=1.0, hdr='snow_field_puresky.hdr', rotz=math.radians(40), hsat=0.8, hval=1.15, hs=0.80,
                      sun='#d6deff', se=2.6, sr=(58, 0, -32), fill='#8a9aff', fe=0.6, exp=0.50, cloud='#ffffff', cl=0.95),
    'night':     dict(zen='#0c143e', mid='#1e2e64', hor='#4a5ea4', ws=0.95, hdr='qwantani_night_puresky.hdr', rotz=math.radians(30), hsat=1.0, hval=1.3, hs=0.80,
                      sun='#a8b8ff', se=2.4, sr=(64, 0, -35), fill='#6a7aff', fe=0.55, exp=0.80, cloud='#5a6ea8', cl=0.85),
    'dawn':      dict(zen='#3a5cb8', mid='#ff9a8e', hor='#ffd28e', ws=1.0, hdr='qwantani_dawn_puresky.hdr', rotz=math.radians(200), hsat=1.0, hval=1.0, hs=0.60,
                      sun='#ffb070', se=3.8, sr=(72, 0, -55), fill='#9aa8ff', fe=0.5, exp=0.40, cloud='#fff0dc', cl=0.95),
}

def _snow(name, n, seed=7, box=(26.0, 20.0, 16.0)):
    s = Snow(name, n=n, seed=seed, box=box)
    s.obj.hide_render = True
    return s

# ------------------------------------------------------------------ world / lights / snow
def setup_stage():
    sc = bpy.context.scene
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputWorld')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = -0.16; mr.inputs['From Max'].default_value = 0.55
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'EASE'
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[1].position = 1.0
    e = ramp.color_ramp.elements.new(0.58)
    nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
    bg = nt.nodes.new('ShaderNodeBackground'); bg.name = 'SKY_BG'
    # soft procedural clouds lit by the horizon glow (art-directed, constant, no flicker)
    cmap = nt.nodes.new('ShaderNodeMapping'); cmap.inputs['Scale'].default_value = (1.5, 1.5, 5.0)
    nt.links.new(tc.outputs['Generated'], cmap.inputs['Vector'])
    cn = nt.nodes.new('ShaderNodeTexNoise'); cn.inputs['Scale'].default_value = 1.0
    cn.inputs['Detail'].default_value = 5.0; cn.inputs['Roughness'].default_value = 0.6
    try:
        cn.inputs['Distortion'].default_value = 0.4
    except Exception:
        pass
    nt.links.new(cmap.outputs['Vector'], cn.inputs['Vector'])
    cramp = nt.nodes.new('ShaderNodeValToRGB'); cramp.name = 'CLOUD_RAMP'
    cramp.color_ramp.elements[0].position = 0.44; cramp.color_ramp.elements[1].position = 0.62
    nt.links.new(cn.outputs['Fac'], cramp.inputs['Fac'])
    hmask = nt.nodes.new('ShaderNodeMapRange'); hmask.inputs['From Min'].default_value = 0.0; hmask.inputs['From Max'].default_value = 0.40
    nt.links.new(sep.outputs['Z'], hmask.inputs['Value'])
    cmul = nt.nodes.new('ShaderNodeMath'); cmul.operation = 'MULTIPLY'
    nt.links.new(cramp.outputs['Color'], cmul.inputs[0]); nt.links.new(hmask.outputs['Result'], cmul.inputs[1])
    cop = nt.nodes.new('ShaderNodeMath'); cop.operation = 'MULTIPLY'; cop.name = 'CLOUD_OP'; cop.inputs[1].default_value = 0.8
    nt.links.new(cmul.outputs['Value'], cop.inputs[0])
    cmix = nt.nodes.new('ShaderNodeMix'); cmix.data_type = 'RGBA'; cmix.name = 'CLOUD_MIX'
    nt.links.new(cop.outputs['Value'], cmix.inputs[0])
    nt.links.new(ramp.outputs['Color'], cmix.inputs[6])
    cmix.inputs[7].default_value = hx('#ffc0a8')
    nt.links.new(cmix.outputs[2], bg.inputs['Color'])
    # ambient HDRI (not seen by the camera)
    mp = nt.nodes.new('ShaderNodeMapping'); mp.name = 'ENV_MAP'
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.name = 'ENV_TEX'
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.name = 'ENV_HS'
    bge = nt.nodes.new('ShaderNodeBackground'); bge.name = 'ENV_BG'
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    nt.links.new(env.outputs['Color'], hs.inputs['Color'])
    nt.links.new(hs.outputs['Color'], bge.inputs['Color'])
    lp = nt.nodes.new('ShaderNodeLightPath')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs['Fac'])
    nt.links.new(bge.outputs['Background'], mix.inputs[1])
    nt.links.new(bg.outputs['Background'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    try:
        im0 = C.hdr_img('qwantani_sunset_puresky.hdr')
        if im0 is not None:
            env.image = im0
    except Exception as e:
        print('env init', e)
    sd = bpy.data.lights.new('sun', 'SUN'); sd.angle = math.radians(9)
    so = bpy.data.objects.new('sun', sd); sc.collection.objects.link(so)
    fd = bpy.data.lights.new('fill', 'SUN'); fd.angle = math.radians(40); fd.use_shadow = False
    fo = bpy.data.objects.new('fill', fd); sc.collection.objects.link(fo)
    fo.rotation_euler = Euler((math.radians(58), 0, math.radians(145)))
    cd = bpy.data.cameras.new('cam'); cd.lens = 32; cd.clip_start = 0.05; cd.clip_end = 800
    cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    SC.update(world=w, bg=bg, ramp=ramp, mid=e, env=env, env_map=mp, env_hs=hs, bge=bge, cloud_mix=cmix, cloud_op=cop, sun=so, fill=fo, cam=cam)
    SC['snow'] = _snow('gsnow', 420, seed=5, box=(30.0, 24.0, 18.0))
    fx.setup_compositor(sc)

_ENV_CUR = {'hdr': None}
def apply_mood(name):
    m = MOODS[name]
    e = SC['ramp'].color_ramp.elements
    e[0].color = hx(m['zen']); e[1].color = hx(m['hor'])
    mid = tuple(0.5 * (a + b) for a, b in zip(hx(m['zen'])[:3], hx(m['hor'])[:3])) + (1.0,)
    e[2].color = hx(m['mid']) if 'mid' in m else mid
    SC['bg'].inputs['Strength'].default_value = m['ws']
    SC['cloud_mix'].inputs[7].default_value = hx(m.get('cloud', '#ffc0a8'))
    SC['cloud_op'].inputs[1].default_value = m.get('cl', 0.8)
    if _ENV_CUR['hdr'] != m['hdr']:
        im = C.hdr_img(m['hdr'])
        if im is not None:
            SC['env'].image = im
        _ENV_CUR['hdr'] = m['hdr']
    SC['env_map'].inputs['Rotation'].default_value = (0.0, 0.0, m.get('rotz', 0.0))
    SC['env_hs'].inputs['Saturation'].default_value = m.get('hsat', 1.0)
    SC['env_hs'].inputs['Value'].default_value = m.get('hval', 1.0)
    SC['bge'].inputs['Strength'].default_value = m.get('hs', 0.5)
    SC['sun'].data.energy = m['se']; SC['sun'].data.color = hx(m['sun'])[:3]
    SC['sun'].rotation_euler = Euler([math.radians(a) for a in m['sr']])
    SC['fill'].data.energy = m['fe']; SC['fill'].data.color = hx(m['fill'])[:3]
    bpy.context.scene.view_settings.exposure = m['exp']

# ------------------------------------------------------------------ shot helpers
def bump(x):
    x = clamp(x); return math.sin(math.pi * x) ** 2

def shot(name, setn, t0, t1, p0, a0, p1, a1, lens=32, lens1=None, mood='dusk', snow=None, enter=None, upd=None, cam=None):
    SHOTS.append(dict(name=name, set=setn, t0=t0, t1=t1, p0=Vector(p0), a0=Vector(a0), p1=Vector(p1), a1=Vector(a1),
                      lens=lens, lens1=lens1 or lens, mood=mood, snow=snow or {'count': 0.0}, enter=enter, upd=upd, cam=cam))

def cam_path(shot_, u):
    """u 0..1 linear inside the shot; smooth non-uniform via constant speed."""
    return shot_['p0'].lerp(shot_['p1'], u), shot_['a0'].lerp(shot_['a1'], u), lerp(shot_['lens'], shot_['lens1'], u)

# ---- character helpers
def place(ch, setn, x, y, z=0.0, rotz=0.0, lx=0.0, ly=0.0, dz=0.0):
    ch['root'].location = P(setn, x, y, z + dz)
    ch['root'].rotation_euler = Euler((lx, ly, rotz))

def arm(ch, side, rx=0.0, out=0.22):
    sx = 1.0 if side == 'L' else -1.0
    (ch['armL'] if side == 'L' else ch['armR']).rotation_euler = Euler((rx, -sx * out, 0.0))

def mouth(ch, op):
    op = clamp(op)
    ch['mouth'].scale = (0.072 + 0.05 * op, 0.032, 0.03 + 0.105 * op)

def pg_head(dx, dy):
    return math.atan2(dx, -dy)

def pg_place(pg, pos, rotz=0.0, pitch=0.0, bank=0.0, phase=0.0, amp=0.85):
    pg['root'].location = pos
    pg['root'].rotation_euler = Euler((pitch, bank, rotz))
    K.flap(pg, phase, amp)

def pg_fly(pg, t, c, rx, ry, rz, w=1.6, ph=0.0, bank=0.25, amp=0.9, f=15.0, bob=0.3):
    a = w * t + ph
    x = c[0] + rx * math.cos(a); y = c[1] + ry * math.sin(a)
    z = c[2] + bob * math.sin(a * 2.0 + ph)
    dx = -rx * math.sin(a) * w; dy = ry * math.cos(a) * w
    pg_place(pg, Vector((x, y, z)), pg_head(dx, dy), pitch=-0.12, bank=bank * (1 if w > 0 else -1), phase=f * t + ph * 3, amp=amp)

# ---- set A default states
TERM_PREFIX = ('t_', 'sign_terminal', 'sign_airport', 'sign_sup')

def term_objects():
    return [o for o in COL['A'].all_objects if o.name.startswith(TERM_PREFIX)]

def set_on(objs, on):
    if not isinstance(objs, (list, tuple)):
        objs = [objs]
    for o in objs:
        if isinstance(o, dict):
            o = o['root']
        o.hide_render = not on
        for c in o.children_recursive:
            c.hide_render = not on
        for c in o.children_recursive:
            c.hide_render = not on

def set_terminal(on):
    set_on(H['A']['_term'], on)

def hide_chars(names):
    for n in names:
        o = bpy.data.objects.get(n)
        if o:
            vis(o, False)

def A_base(term=False, cast=True, term3=False):
    """Hide stage-specific props; cast flags: show characters."""
    A = H['A']
    set_terminal(term)
    set_on(A['t_roof_group'], False)
    set_on(A['sign_terminal']['root'], False); set_on(A['sign_airport']['root'], False)
    set_on(A['sign_supports'], False)
    vis(A['drift'], False); vis(A['stuck_board']['root'], False)
    set_on(A['df_parts'], False)
    set_on(A['belt_parts'], False)
    set_on(A['luggage'], False)
    set_on(A['bus_obj_data']['trailer'].children, False)
    set_on(A['tower_parts'], False)
    set_on(A['horns'], False)
    vis(A['tower_lamp'], False)
    set_on(A['bell_root'], False)
    set_on(A['bell_rings'], False)
    vis(A['flag_root'], False); vis(A['sock_root'], False)
    vis(A['wb'], False)
    set_on(A['poles'], False)
    if '_extra_poles' in X:
        set_on(X['extra_poles'], False)
    if not cast:
        hide_chars([A['styopa']['root'].name] + [g['root'].name for g in A['grannies']] + [g['root'].name for g in A['crowd']])
    vis(A['bus_obj'], False)
    for o in A['pg'] + A['pg_perch']:
        vis(o['root'], False)
    for k in ('caps', 'bury', 'waves', 'peck', 'walker', 'suitcase', 'cancel_sign'):
        if k in X:
            for o in (X[k] if isinstance(X[k], list) else [X[k]]):
                oo = o['root'] if isinstance(o, dict) else o
                vis(oo, False)
    for b in X.get('fw', []):
        for o in b:
            vis(o, False)

def styopa_stand(ch, setn, x, y, z=0.0, rotz=0.0, mode='idle', t=0.0, hop=0.0):
    bob = 0.02 * math.sin(t * 2.4)
    dz = abs(math.sin(t * 6.0)) * hop
    place(ch, setn, x, y, z, rotz, dz=dz + bob)
    if mode == 'idle':
        arm(ch, 'L', 0.05, 0.24); arm(ch, 'R', 0.05, 0.24)
    mouth(ch, 0.0)

def granny_idle(g, setn, x, y, z=0.0, rotz=0.0, t=0.0):
    place(g, setn, x, y, z, rotz, dz=0.015 * math.sin(t * 2.2 + x))
    arm(g, 'L', 0.05, 0.24); arm(g, 'R', 0.05, 0.24); mouth(g, 0.0)

def cheer(g, t, ph=0.0, amp=1.0, y0=0.0):
    w = abs(math.sin(t * 7.5 + ph))
    arm(g, 'L', -0.25, 0.24 + 1.7 * amp * (0.55 + 0.45 * w)); arm(g, 'R', -0.25, 0.24 + 1.7 * amp * (0.55 + 0.45 * math.sin(t * 7.5 + ph + 1.2)))
    g['root'].rotation_euler.z = (g['_rotz'] if '_rotz' in g else g['root'].rotation_euler.z)
    return w

# ------------------------------------------------------------------ extras (built after sets)
def init_extras(font):
    cA, cB, cD, cE = COL['A'], COL['B'], COL['D'], COL['E']
    A, B, D, E = H['A'], H['B'], H['D'], H['E']
    A['_term'] = term_objects()
    # four snow caps + drift burying the grannies waiting in the blizzard (A)
    X['caps'] = []
    for i in range(4):
        o = C.add('snowcap_%d' % i, 'sphere', P('A', -3.1 + i * 0.62, 2.5, 1.95 - (i % 2) * 0.12), scale=(0.44, 0.42, 0.32), material=S.SNOW, coll=cA)
        vis(o, False); X['caps'].append(o)
    X['bury'] = C.add('bury_mound', 'sphere', P('A', -2.2, 2.5, 0.12), scale=(1.75, 1.35, 0.95), material=S.SNOW, coll=cA)
    vis(X['bury'], False)
    # sound-wave rings from the tower horn
    X['waves'] = []
    for k in range(4):
        o = C.add('wave_%d' % k, 'torus', P('A', -9.2, 17.8, 9.6), rot=(0, math.pi / 2, 0), scale=(0.5, 0.5, 1.0),
                  material=C.mat('wave_glow', '#fff2a0', 0.3, emit='#ffd24a', es=3.0), coll=cA)
        vis(o, False); X['waves'].append(o)
    # fireworks pool: 7 bursts x 20 particles
    X['fw'] = []
    fwcols = ['#ff5a8a', '#ffd24a', '#6ae0ff', '#8aff8a', '#ffffff', '#ff9a3a', '#c88aff']
    for b in range(7):
        burst = []
        for k in range(20):
            o = C.add('fw_%d_%d' % (b, k), 'sphere', (0, 0, 0), scale=(0.16, 0.16, 0.16),
                      material=C.mat('fw_' + fwcols[b], fwcols[b], 0.4, emit=fwcols[b], es=7.0), coll=cA)
            vis(o, False); burst.append(o)
        X['fw'].append(burst)
    # extra dovecote poles in the yard (so «на каждом столбе» reads well)
    X['extra_poles'] = []
    for i, (px, py, rc) in enumerate([(-12.4, 3.0, '#d05050'), (0.9, 0.9, '#d09030'), (11.6, 2.8, '#3f9a6a')]):
        X['extra_poles'].append(W.mini_pole(cA, 'a_xpole_%d' % i, P('A', px, py), h=3.3, roof=rc, scale=0.92))
    # pecking pigeon beside the bell
    X['peck'] = K.make_pigeon('a_peck', cA, P('A', 4.15, 5.52, 2.86), color=1, scale=1.3, letter=False, rotz=-math.pi / 2)
    # walking granny with suitcase for the "пешком" gag
    X['walker'] = K.make_grandma('a_walker', cA, P('A', -12, 0, 0), coat='#c92f8a', scarf='#4f8fd8', mitten='#f7d9e0', glasses=True, scale=0.95)
    sk = C.empty('a_suitcase', P('A', -12, 0, 0), coll=cA)
    C.add('sc_body', 'box', (0, 0, 0.3), scale=(0.5, 0.28, 0.6), material=C.mat('case_b', '#c87830', 0.55), parent=sk, coll=cA)
    C.add('sc_strap', 'box', (0, 0, 0.3), scale=(0.52, 0.29, 0.1), material=C.mat('case_band', '#f4ecd8', 0.5), parent=sk, coll=cA)
    C.add('sc_handle', 'torus', (0, 0, 0.68), scale=(0.14, 0.14, 0.25), material=C.mat('tire', '#1d1a22', 0.8), parent=sk, coll=cA)
    X['suitcase'] = sk
    # "РЕЙС ОТМЕНЁН" board for the epilogue
    cs = W.sign_board(cA, 'a_cancel_sign', P('A', 3.0, 2.55, 2.05), text='РЕЙС ОТМЕНЁН', size=0.40, font=font, w=4.9, h=0.92,
                      board_col='#b02a2a', text_col='#fff0d8', text_emit=2.4)
    X['cancel_sign'] = cs
    # whispering grannies in set B
    X['whisp'] = []
    for i, (gx, gid, coat, scarf, mitt, gl) in enumerate([(1.45, 2, '#c92f8a', '#e85a8a', '#f7d9e6', True), (2.65, 5, '#2f8fa8', '#3f7fd0', '#8fd8e8', False)]):
        g = K.make_grandma('b_whisp_%d' % i, cB, P('B', gx, 7.2, 0.0), coat=coat, scarf=scarf, mitten=mitt, glasses=gl, scale=1.05)
        X['whisp'].append(g)
    X['d_dove'] = [K.make_pigeon('d_dove_%d' % i, cD, P('D', 0, 0, 8), color=i, scale=1.25, letter=True) for i in range(2)]
    for o in X['d_dove']:
        vis(o['root'], False)
    # record rest poses
    for k in 'ABDE':
        for o in COL[k].objects:
            BASES.rec(o)
    # ---------------- v2: glowing green holographic blueprint overlays for the build moments
    X['holo'] = {}
    HZ = X['holo']
    # S3 poles
    s3p = [(-2.4, 3.4, 1.5), (8.3, 4.6, 2.05), (-8.6, 3.0, 2.55), (-12.4, 3.0, 3.05), (0.9, 0.9, 3.5), (11.6, 2.8, 3.85)]
    HZ['s3'] = []
    for i, (px, py, g) in enumerate(s3p):
        pn = holo.panel('holo_s3_p%d' % i, cA, P('A', px + 0.98, py - 0.3, 2.05), 1.05, 2.6, rot=(math.pi / 2, 0, 0.3), nx=4, ny=7)
        rg = holo.ring('holo_s3_r%d' % i, cA, P('A', px, py, 0.16), 0.85, 0.03)
        HZ['s3'].append((pn, rg))
    # S9 flag + windsock (set D, roof of izba 1)
    HZ['s9'] = [
        holo.panel('holo_s9_flag', cD, P('D', -3.1, 10.3, 6.15), 0.95, 2.3, rot=(math.pi / 2, 0, 0.12), nx=4, ny=6),
        holo.panel('holo_s9_sock', cD, P('D', -1.35, 10.3, 6.15), 0.95, 2.3, rot=(math.pi / 2, 0, -0.12), nx=4, ny=6),
    ]
    # S11 wings on the wheelbarrow
    HZ['s11'] = [
        holo.panel('holo_s11_l', cA, P('A', -3.15, 2.25, 1.6), 1.0, 1.9, rot=(math.pi / 2, 0, 0.28), nx=4, ny=6),
        holo.panel('holo_s11_r', cA, P('A', -0.05, 2.25, 1.6), 1.0, 1.9, rot=(math.pi / 2, 0, 0.28), nx=4, ny=6),
        holo.ring('holo_s11_ring', cA, P('A', -1.6, 2.6, 0.14), 1.15, 0.03),
    ]
    # S13 terminal
    HZ['s13'] = [
        holo.panel('holo_s13_l', cA, P('A', 3.0 - 5.5, 2.0, 2.15), 1.3, 3.0, rot=(math.pi / 2, 0, 0.04), nx=4, ny=8),
        holo.panel('holo_s13_r', cA, P('A', 3.0 + 5.5, 2.0, 2.15), 1.3, 3.0, rot=(math.pi / 2, 0, -0.04), nx=4, ny=8),
        holo.panel('holo_s13_top', cA, P('A', 3.0, 2.25, 6.15), 8.6, 1.2, rot=(math.pi / 2, 0, 0.0), nx=12, ny=3),
        holo.ring('holo_s13_ring1', cA, P('A', 3.0, 6.0, 0.22), 6.2, 0.05),
        holo.ring('holo_s13_ring2', cA, P('A', 3.0, 6.0, 0.24), 4.2, 0.04),
    ]
    # S16 fan (set E)
    HZ['s16'] = [
        holo.panel('holo_s16_l', cE, P('E', 2.1, 1.55, 1.65), 1.15, 2.2, rot=(math.pi / 2, 0, -0.2), nx=4, ny=6),
        holo.panel('holo_s16_r', cE, P('E', 4.9, 1.6, 1.65), 1.15, 2.2, rot=(math.pi / 2, 0, -0.05), nx=4, ny=6),
        holo.ring('holo_s16_ring', cE, P('E', 3.5, 1.3, 0.05), 0.9, 0.03),
    ]
    # S21 tower
    HZ['s21'] = [
        holo.panel('holo_s21_main', cA, P('A', -5.7, 16.9, 5.0), 2.1, 8.2, rot=(math.pi / 2, 0, -0.45), nx=4, ny=12),
        holo.panel('holo_s21_left', cA, P('A', -13.3, 16.3, 3.7), 1.5, 5.2, rot=(math.pi / 2, 0, -0.05), nx=4, ny=9),
        holo.ring('holo_s21_ring1', cA, P('A', -9.2, 17.8, 0.3), 3.4, 0.05),
        holo.ring('holo_s21_ring2', cA, P('A', -9.2, 17.8, 0.32), 2.2, 0.04),
    ]
    # S22 duty-free + baggage belt
    HZ['s22'] = [
        holo.panel('holo_s22_df', cA, P('A', -2.9, 2.15, 3.6), 3.3, 1.05, rot=(math.pi / 2, 0, 0.1), nx=9, ny=3),
        holo.ring('holo_s22_rdf', cA, P('A', -2.9, 3.0, 0.07), 2.3, 0.04),
        holo.panel('holo_s22_belt', cA, P('A', 6.4, 2.25, 2.8), 3.9, 1.0, rot=(math.pi / 2, 0, 0.08), nx=10, ny=3),
        holo.ring('holo_s22_rbelt', cA, P('A', 6.4, 2.85, 0.09), 2.6, 0.04),
    ]
    X['always_hidden'] = [o.name for o in bpy.data.objects if o.name.startswith('e_b3hanger') or o.name.startswith('e_bhanger') or o.name.startswith('holo_')]
    for n in X['always_hidden']:
        bpy.data.objects[n].hide_render = True

def term_full(sign=1):
    A = H['A']
    set_terminal(True)
    set_on(A['t_roof_group'], True)
    set_on(A['sign_terminal']['root'], False); set_on(A['sign_airport']['root'], False)
    set_on(A['sign_supports'], True)
    if sign == 1:
        set_on(A['sign_terminal']['root'], True)
    elif sign == 2:
        set_on(A['sign_airport']['root'], True)
    A['t_lights'][0].data.energy = 260; A['t_lights'][1].data.energy = 260

# ================================================================== SHOTS
# ---- S1 (0.00–2.70) Dusk: grandpa's pigeons carry notes over the izba and dovecote
def s1_enter():
    A_base(cast=False)
    set_on(H['A']['_term'], False)
    for p in H['A']['pg']:
        vis(p['root'], p['letter'] is not None)

def s1_upd(lt, t, d, u):
    A = H['A']
    n = 0
    for i, p in enumerate(A['pg']):
        if p['letter'] is None:
            continue
        c = ((0.2 + 1.3 * math.sin(i * 1.7)), 6.8, 4.3 + 0.9 * math.cos(i * 2.1))
        pg_fly(p, t, c, 4.2 + 0.5 * i, 3.0 + 0.3 * i, 0, w=1.45 + 0.12 * i, ph=i * 1.3, bank=0.3, amp=0.9, f=15.0, bob=0.35)
        n += 1

shot('s1_dusk_doves', 'A', 0.0, 2.70,
     P('A', 2.6, -4.6, 2.1), P('A', -0.8, 7.2, 4.3), P('A', 1.6, -2.3, 2.35), P('A', -0.8, 7.2, 4.5),
     lens=29, mood='dusk', snow={'count': 0.35, 'wind': (0.4, 0.1), 'fall': 0.7, 'area': (30, 24, 18)},
     enter=s1_enter, upd=s1_upd)

# ---- S2 (2.70–4.90) Street: the pigeons fly only to their own dovecote
def s2_enter():
    for p in H['B']['pg']:
        vis(p['root'], True)
    X['whisp'][0]['root'].hide_render = True; X['whisp'][1]['root'].hide_render = True
    set_on([H['B']['walker']['root'], H['B']['suitcase']], False)

def s2_upd(lt, t, d, u):
    B = H['B']
    for i, p in enumerate(B['pg']):
        t0 = 0.05 + i * 0.07
        k = ease_out(clamp((lt - t0) / 1.55))
        x = lerp(-18.0, -0.25 + (i - 3.5) * 0.16, k)
        y = lerp(1.2 + 0.5 * (i % 3), 2.6 + 0.55 * ((i % 3) - 1), k)
        z = lerp(6.6 + 0.4 * (i % 2), 5.15 + 0.34 * ((i % 2)), k) + 1.1 * math.sin(math.pi * k) - 0.4 * math.sin(math.pi * k) * (i % 3)
        land = clamp((lt - t0 - 1.45) / 0.25)
        if land <= 0:
            dx = 18.0; dy = (2.6 + 0.55 * ((i % 3) - 1)) - (1.2 + 0.5 * (i % 3))
            pg_place(p, P('B', x, y, z), pg_head(dx, dy), pitch=lerp(-0.15, 0.25, k), bank=0.22, phase=15.0 * lt + i, amp=0.95)
        else:
            pg_place(p, P('B', x, y, z), 0.0, pitch=0.0, bank=0.0, phase=1.4 + i, amp=0.25 * (1 - land))
        if p['letter'] is not None:
            p['letter'].hide_render = (land > 0)

shot('s2_street_doves', 'B', 2.70, 4.90,
     P('B', 0.6, -8.4, 1.9), P('B', 0.0, 5.4, 3.9), P('B', 0.2, -6.4, 2.15), P('B', 0.0, 5.4, 4.1),
     lens=28, mood='dusk', snow={'count': 0.35, 'wind': (0.4, 0.1), 'fall': 0.7},
     enter=s2_enter, upd=s2_upd)

# ---- S3 (4.90–10.00) Styopa hangs dovecotes on every pole
def s3_enter():
    A_base(cast=True, term=False)
    A = H['A']
    for g in A['grannies']:
        vis(g['root'], True)
    # sitting grannies stay on the bench (z offset handled in upd)
    for g in A['crowd']:
        vis(g['root'], False)

def s3_upd(lt, t, d, u):
    A = H['A']
    A['styopa']['root'].hide_render = False
    geo = [(-2.4, 3.4, 1.5), (8.3, 4.6, 2.05), (-8.6, 3.0, 2.55)]       # x, y, grow start time (lt)
    ext = [(-12.4, 3.0, 3.05), (0.9, 0.9, 3.5), (11.6, 2.8, 3.85)]
    for i, (o, g) in enumerate(zip(A['poles'], geo)):
        g = g[2]
        vis(o['root'], lt >= g)
        grow(o['root'], lt - g, 0.5, 1.5)
    for i, o in enumerate(X['extra_poles']):
        g = ext[i][2]
        vis(o['root'], lt >= g)
        grow(o['root'], lt - g, 0.5, 1.5)
    for i, (o, g) in enumerate(zip(A['poles'], geo)):
        pn, rg = X['holo']['s3'][i]
        k = (lt - (g[2] - 0.15)) / 1.5
        holo.set_k(pn, k); holo.set_k(rg, k)
    for i, o in enumerate(X['extra_poles']):
        pn, rg = X['holo']['s3'][3 + i]
        k = (lt - (ext[i][2] - 0.15)) / 1.5
        holo.set_k(pn, k); holo.set_k(rg, k)
    # Styopa tours the poles: dashes and points up at each new one
    keys = [(-1.0, 4.3, 1.2), (-2.0, 3.9, 1.5), (-2.2, 4.0, 2.05), (-1.2, 3.6, 2.5), (0.2, 3.4, 3.0), (0.5, 3.0, 3.45), (1.0, 2.9, 3.9), (1.2, 3.0, 5.1)]
    x, y, rz = keys[0][0], keys[0][1], keys[0][2]
    for (kx, ky, kt) in keys[1:]:
        if lt >= kt:
            x, y = kx, ky
        else:
            break
    # smooth blend between previous and next key
    for a, b in zip(keys, keys[1:]):
        if a[2] <= lt < b[2]:
            k = smooth((lt - a[2]) / (b[2] - a[2]))
            x = lerp(a[0], b[0], k); y = lerp(a[1], b[1], k)
            break
    bobz = 0.07 * abs(math.sin(lt * 9.0)) if lt < 4.0 else 0.0
    place(A['styopa'], 'A', x, y, 0.0, rotz=-0.2 + 0.25 * math.sin(lt * 3.0), dz=bobz)
    # right arm points up at the latest pole
    wave = 0.12 * math.sin(lt * 9.0)
    arm(A['styopa'], 'R', -0.35, 0.24 + 1.75 + wave); arm(A['styopa'], 'L', 0.1, 0.26)
    mouth(A['styopa'], 0.15 + 0.25 * abs(math.sin(lt * 5.0)) if lt < 4.2 else 0.1)
    # bench grannies watch & clap at the end
    for i, g in enumerate(A['grannies']):
        gx, gy = [(-7.4, 5.0), (-6.45, 5.05), (-5.5, 5.0)][i]
        clap = clamp((lt - 4.35) / 0.3)
        place(g, 'A', gx, gy, 0.28, rotz=0.0, dz=0.01 * math.sin(t * 2 + i))
        # turn heads slightly toward the yard via root yaw
        g['root'].rotation_euler.z = lerp(0.0, -0.45 + i * 0.12, smooth(clamp(lt / 0.8)))
        w = abs(math.sin(lt * 11.0 + i * 0.5))
        arm(g, 'L', -0.2, 0.24 + 1.45 * clap); arm(g, 'R', -0.2, 0.24 + 1.45 * clap)
        mouth(g, 0.25 * clap)
    for p in A['pg']:
        if p['letter'] is None:
            continue
        c = (0.4, 7.5, 5.2)
        pg_fly(p, t, c, 5.5 + 0.4 * (A['pg'].index(p) % 3), 3.6, 0, w=1.5, ph=A['pg'].index(p) * 0.9, bank=0.25, amp=0.9, f=15.0, bob=0.35)

shot('s3_every_pole', 'A', 4.90, 9.65,
     P('A', 1.6, -8.0, 2.4), P('A', -0.6, 6.2, 3.9), P('A', 0.6, -5.6, 2.6), P('A', -0.6, 6.2, 4.0),
     lens=26, mood='dusk', snow={'count': 0.4, 'wind': (0.4, 0.1), 'fall': 0.75},
     enter=s3_enter, upd=s3_upd)

# ---- S4 (9.90–12.00) Letters fly all over the village
def s4_enter():
    set_on([H['B']['walker']['root'], H['B']['suitcase']], False)
    X['whisp'][0]['root'].hide_render = True; X['whisp'][1]['root'].hide_render = True
    for p in H['B']['pg']:
        vis(p['root'], True)
        if p['letter'] is not None:
            p['letter'].hide_render = False

def _stream(pg, i, lt, n, spd=15.0, zbase=4.4, ybase=2.0, xa=-18.0, xb=18.0):
    if i % 2 == 0:
        x = wrap(xa + i * 4.3 + spd * lt, xa, xb); dx, dy = spd, 0.5
    else:
        x = wrap(xb - i * 4.1 - spd * 0.92 * lt, xa, xb); dx, dy = -spd * 0.92, -0.5
    y = ybase + (i % 4) * 0.95 + 0.5 * math.sin(lt * 2.0 + i)
    z = zbase + 0.42 * (i % 3) + 0.4 * math.sin(lt * 2.6 + i * 1.3)
    pg_place(pg, P('B', x, y, z), pg_head(dx, dy), pitch=-0.1, bank=0.24, phase=15.0 * lt + i * 1.1, amp=0.95)

def s4_upd(lt, t, d, u):
    for i, p in enumerate(H['B']['pg']):
        _stream(p, i, lt, len(H['B']['pg']), spd=16.0, zbase=3.7, ybase=1.6)
        if p['letter'] is not None:
            p['letter'].hide_render = False

shot('s4_letters_everywhere', 'B', 9.65, 12.00,
     P('B', -2.4, -9.2, 1.7), P('B', 0.4, 5.0, 4.9), P('B', -1.4, -7.6, 1.95), P('B', 0.4, 5.0, 5.1),
     lens=26, mood='dusk_late', snow={'count': 0.4, 'wind': (0.5, 0.12), 'fall': 0.75},
     enter=s4_enter, upd=s4_upd)

# ---- S5 (12.00–14.40) Close-up: two grannies whispering, a pigeon steals the secret
def s5_enter():
    B = H['B']
    set_on([B['walker']['root'], B['suitcase']], False)
    for i, p in enumerate(B['pg']):
        vis(p['root'], i == 0)
    X['whisp'][0]['root'].hide_render = False; X['whisp'][1]['root'].hide_render = False

def s5_upd(lt, t, d, u):
    B = H['B']; g0, g1 = X['whisp']
    surprise = smooth(clamp((lt - 1.2) / 0.3))
    lean = smooth(clamp(lt / 0.65)) * (1.0 - 0.85 * surprise)
    whisper = 1.0 - surprise
    for i, g in enumerate((g0, g1)):
        gx = 1.45 if i == 0 else 2.65
        sgn = 1.0 if i == 0 else -1.0
        place(g, 'B', gx, 7.2, 0.0, rotz=sgn * 0.25, ly=sgn * 0.20 * lean + sgn * -0.08 * surprise, dz=0.02 * math.sin(t * 2.3 + i))
        arm(g, 'L' if i == 1 else 'R', -1.25 * lean - 0.1, 0.45 * lean + 0.22)
        arm(g, 'R' if i == 1 else 'L', 0.1, 0.24 + 0.5 * surprise)
        mouth(g, (0.12 + 0.22 * abs(math.sin(lt * 22.0 + i * 1.4))) * whisper + 0.65 * surprise)
    # thief pigeon sweeps between them and grabs the note
    p = B['pg'][0]
    show = 0.95 <= lt <= 1.72
    vis(p['root'], show)
    if show:
        k = clamp((lt - 0.95) / 0.72)
        a = Vector(P('B', -2.2, 9.4, 3.3)); b = Vector(P('B', 2.05, 7.25, 1.72)); c = Vector(P('B', 6.2, 2.6, 2.9))
        pos = a * (1 - k) ** 2 + b * (2 * k * (1 - k)) + c * k * k
        k2 = clamp(k + 0.03)
        pos2 = a * (1 - k2) ** 2 + b * (2 * k2 * (1 - k2)) + c * k2 * k2
        dvec = pos2 - pos
        pg_place(p, pos, pg_head(dvec.x, dvec.y), pitch=-0.2, bank=0.35, phase=18.0 * lt, amp=1.0)
        if p['letter'] is not None:
            p['letter'].hide_render = False

shot('s5_secret', 'B', 12.00, 14.40,
     P('B', 2.05, 2.9, 2.25), P('B', 2.05, 7.25, 1.72), P('B', 2.05, 3.8, 2.22), P('B', 2.05, 7.25, 1.78),
     lens=44, mood='dusk_late', snow={'count': 0.35, 'wind': (0.45, 0.1), 'fall': 0.7},
     enter=s5_enter, upd=s5_upd)

# ---- S6 (14.40–17.00) Styopa hangs the bell on the dovecote pole
def _show_poles(on=True):
    A = H['A']
    set_on(A['poles'], on); set_on(X['extra_poles'], on)

def s6_enter():
    A_base(cast=False, term=False)
    A = H['A']
    _show_poles(True)
    vis(A['styopa']['root'], True)
    set_on(A['bell_root'], True)
    A['bell_root'].location = P('A', 2.45, 5.45, 2.6)

def s6_upd(lt, t, d, u):
    A = H['A']; st = A['styopa']
    place(st, 'A', 1.95, 4.95, 0.0, rotz=0.95, dz=0.035 * abs(math.sin(lt * 8.0)))
    k = smooth(clamp((lt - 0.85) / 1.3))
    start = Vector(P('A', 2.42, 5.42, 2.5)); mount = Vector(P('A', 3.55, 5.78, 3.15))
    pos = start.lerp(mount, k); pos.z += 0.28 * math.sin(math.pi * k)
    A['bell_root'].location = pos
    A['bell'].rotation_euler = Euler((0.1 * math.sin(lt * 9.0) * (1 - k), 0, 0))
    for s in A['bell_rings']:
        vis(s, False)
    up = 1.0 - 0.85 * smooth(clamp((k - 0.85) / 0.15))
    arm(st, 'R', -2.2 * up, 0.24 + 1.15 * up); arm(st, 'L', -2.45 * up, 0.24 + 0.65 * up)
    mouth(st, 0.12 + 0.25 * k)

shot('s6_hang_bell', 'A', 14.40, 17.00,
     P('A', -0.9, 1.1, 2.25), P('A', 2.85, 5.5, 2.95), P('A', 0.5, 2.35, 2.65), P('A', 3.25, 5.65, 3.15),
     lens=40, lens1=46, mood='dusk_late', snow={'count': 0.3, 'wind': (0.4, 0.1), 'fall': 0.7},
     enter=s6_enter, upd=s6_upd)

# ---- S7 (17.00–21.43) Close-up of the bell: rings → takeoff, silent → pecking
def s7_enter():
    A_base(cast=False, term=False)
    A = H['A']
    _show_poles(True)
    vis(A['styopa']['root'], True)
    set_on(A['bell_root'], True)
    A['bell_root'].location = P('A', 3.55, 5.78, 3.15)
    for p in A['pg_perch']:
        vis(p['root'], True)
    for p in A['pg']:
        p['root'].hide_render = True

RINGS = [(17.85, 18.62), (19.02, 19.92)]

def s7_upd(lt, t, d, u):
    A = H['A']; st = A['styopa']
    # Styopa steps back and watches with delight
    kback = smooth(clamp(lt / 0.7))
    place(st, 'A', lerp(1.95, 1.35, kback), lerp(4.95, 3.9, kback), 0.0, rotz=0.85, dz=0.012 * math.sin(t * 2.2))
    arm(st, 'R', -0.15, 0.3 + 0.9 * smooth(clamp((lt - 1.0) / 0.4))); arm(st, 'L', 0.05, 0.24)
    mouth(st, 0.1 + 0.45 * smooth(clamp((lt - 1.0) / 0.4)) * (0.7 + 0.3 * math.sin(t * 3.0)))
    # bell swing
    ang = 0.0; ring_active = False
    for (a, b) in RINGS:
        if a <= t <= b:
            env = smooth(clamp((t - a) / 0.06)) * (1 - smooth(clamp((t - (b - 0.09)) / 0.09)))
            ang += 0.62 * env * math.sin(2 * math.pi * 2.3 * (t - a))
            ring_active = True
    A['bell'].rotation_euler = Euler((ang, 0, 0))
    # ring arcs pulse outwards from the bell
    for k, arc in enumerate(A['bell_rings']):
        on = False
        for (a, b) in RINGS:
            q = (t - a) / 0.85 - k * 0.2
            if a <= t <= b and 0.0 <= q <= 1.0:
                r = 0.30 + 0.10 * k + 0.42 * ease_out(q)
                arc.scale = (r, r, 0.45)
                arc.location = (0, -0.02, -0.42 + 0.12 * q - 0.18 * k)
                arc.rotation_euler = Euler((math.pi / 2, 0, 0.0 + k * 0.35))
                on = True
        vis(arc, on)
    # perched pigeons take off on the first ring
    for i, p in enumerate(A['pg_perch']):
        base = Vector(P('A', 2.2 + i * 0.5, 5.55, 5.42 + (0.42 if i % 2 else 0.0)))
        tk = t - (19.12 + i * 0.055)
        if tk <= 0.0:
            horr = 0.25 * math.sin(t * 7.0 + i * 2.0) * smooth(clamp((t - 18.95) / 0.15))
            pg_place(p, base + Vector((0, 0, 0.06 * abs(math.sin(t * 9 + i)) * smooth(clamp((t - 18.9) / 0.15)))), rotz=0.22 if i % 2 else -0.22, pitch=0.0, bank=0.0, phase=1.2 + i, amp=0.12 + horr)
        else:
            k = ease_out(clamp(tk / 0.85)); extra = max(0.0, tk - 0.85)
            pos = base + Vector((8.6 * k + 7.5 * extra, -5.2 * k - 4.5 * extra, 3.1 * k + 3.2 * extra))
            pg_place(p, pos, pg_head(8.6, -5.2), pitch=-0.18, bank=0.3, phase=16.5 * t + i, amp=0.95)
    # the pecking pigeon arrives once the bell is silent
    pk = X['peck']; show = t >= 20.02
    vis(pk['root'], show)
    if show:
        k_in = ease_out(clamp((t - 20.02) / 0.22))
        pu = max(0.0, math.sin((t - 20.16) * 2 * math.pi / 0.27)) ** 3 if t > 20.16 else 0.0
        pos = Vector(P('A', lerp(4.9, 4.2, k_in) - 0.24 * pu, 5.52, 2.86 + 0.03 * pu))
        pg_place(pk, pos, rotz=-math.pi / 2, pitch=0.12 * pu, bank=0.0, phase=1.5, amp=0.1)

shot('s7_bell_rings', 'A', 17.00, 21.43,
     P('A', 4.9, 1.6, 2.9), P('A', 3.55, 5.8, 3.3), P('A', 4.3, 2.6, 2.95), P('A', 3.62, 5.75, 3.05),
     lens=42, lens1=50, mood='dusk_late', snow={'count': 0.3, 'wind': (0.4, 0.1), 'fall': 0.7},
     enter=s7_enter, upd=s7_upd)

# ---- S8 (21.43–24.10) Neighbour village is offended: no letters for them
def s8_enter():
    D = H['D']
    for p in X['d_dove']:
        vis(p['root'], True)

def s8_upd(lt, t, d, u):
    D = H['D']
    for i, g in enumerate(D['angry']):
        gx, gy, gz = [(-1.9, 3.6, 0.0), (-0.6, 3.9, 0.0), (0.8, 3.5, 0.0)][i]
        ang = smooth(clamp((lt - 0.62) / 0.28))
        wob = ang * (0.16 * math.sin(t * 8.5 + i * 1.7))
        place(g, 'D', gx, gy, 0.0, rotz=0.08 * (i - 1), dz=0.04 * ang * abs(math.sin(t * 8.5 + i * 1.7)))
        g['root'].rotation_euler.z = 0.08 * (i - 1) + wob
        lift = 0.25 + 1.15 * ang * (0.6 + 0.4 * abs(math.sin(t * 9.5 + i * 2.1)))
        arm(g, 'L', -0.45 * ang, 0.24 + lift); arm(g, 'R', -0.45 * ang, 0.24 + lift)
        mouth(g, 0.15 + 0.6 * ang * (0.55 + 0.45 * abs(math.sin(t * 12.0 + i * 1.3))))
    for i, p in enumerate(X['d_dove']):
        x = wrap(-20 + i * 9.0 + 13.0 * lt, -20, 20)
        pos = P('D', x, 4.2 + i * 1.2, 7.8 + 0.5 * math.sin(lt * 2.0 + i))
        pg_place(p, pos, pg_head(13.0, 0.2), pitch=-0.1, bank=0.22, phase=15.0 * lt + i, amp=0.95)
        if p['letter'] is not None:
            p['letter'].hide_render = False

shot('s8_offended', 'D', 21.43, 24.10,
     P('D', 0.3, -3.9, 1.8), P('D', 0.1, 4.9, 2.0), P('D', 0.0, -2.1, 1.9), P('D', 0.1, 4.9, 2.05),
     lens=34, lens1=38, mood='dusk_late', snow={'count': 0.35, 'wind': (0.45, 0.1), 'fall': 0.7},
     enter=s8_enter, upd=s8_upd)

# ---- S9 (24.10–30.64) On the neighbour's roof: a flag and a sock-windsock appear
def s9_enter():
    D = H['D']
    for p in X['d_dove']:
        vis(p['root'], False)
    set_on([D['flag_root'], D['sock_root']], False)

def s9_upd(lt, t, d, u):
    D = H['D']
    # flag pops at t≈25.3 ("появляется флаг" 26.14), sock at t≈27.05
    kf = lt - 1.25
    vis(D['flag_root'], kf >= 0)
    grow(D['flag_root'], kf, 0.62, 1.8)
    D['flag'].rotation_euler = Euler((0, 0.12 * math.sin(t * 5.0), 0.32 * math.sin(t * 6.5) * smooth(clamp(kf / 0.3))))
    ks = lt - 2.95
    vis(D['sock_root'], ks >= 0)
    grow(D['sock_root'], ks, 0.55, 1.9)
    D['sock'].rotation_euler = Euler((0.22 + 0.16 * math.sin(t * 5.3), 0, 0.38 + 0.30 * math.sin(t * 4.4) * smooth(clamp(ks / 0.28))) if ks > 0 else (0, 0, 0))
    holo.set_k(X['holo']['s9'][0], (lt - 1.05) / 1.55)
    holo.set_k(X['holo']['s9'][1], (lt - 2.75) / 1.65)
    # angry grannies point up and fume
    for i, g in enumerate(D['angry']):
        gx, gy = [(-1.9, 3.6), (-0.6, 3.9), (0.8, 3.5)][i]
        place(g, 'D', gx, gy, 0.0, rotz=0.55 * (i - 1) + 0.08 * math.sin(t * 6 + i), lx=-0.12, dz=0.03 * abs(math.sin(t * 6.5 + i)))
        arm(g, 'R' if i != 1 else 'L', -0.3, 0.24 + 2.0 + 0.18 * math.sin(t * 9 + i)); arm(g, 'L' if i != 1 else 'R', 0.05, 0.26)
        mouth(g, 0.25 + 0.35 * abs(math.sin(t * 7.0 + i)))

shot('s9_roof_flag_sock', 'D', 24.10, 30.64,
     P('D', 1.6, -6.8, 1.25), P('D', -0.5, 6.6, 4.0), P('D', 1.0, -5.2, 1.95), P('D', -0.5, 6.6, 5.25),
     lens=26, lens1=28, mood='dusk_late', snow={'count': 0.45, 'wind': (0.55, 0.12), 'fall': 0.8, 'streak': 0.15},
     enter=s9_enter, upd=s9_upd)

# ---- S10 (30.64–32.90) Letters fly, but there are no people at all
def s10_enter():
    B = H['B']
    set_on([B['walker']['root'], B['suitcase']], False)
    X['whisp'][0]['root'].hide_render = True; X['whisp'][1]['root'].hide_render = True
    for p in B['pg']:
        vis(p['root'], True)
        if p['letter'] is not None:
            p['letter'].hide_render = False

def s10_upd(lt, t, d, u):
    for i, p in enumerate(H['B']['pg']):
        if i % 2 == 0:
            x = wrap(-19 + i * 3.6 + 15.5 * lt, -19, 19); dx = 15.5
        else:
            x = wrap(19 - i * 3.4 - 14.0 * lt, -19, 19); dx = -14.0
        y = 1.2 + (i % 4) * 1.3 + 0.4 * math.sin(lt * 2.2 + i)
        z = 3.7 + 0.5 * (i % 3) + 0.45 * math.sin(lt * 2.8 + i * 1.2)
        pg_place(p, P('B', x, y, z), pg_head(dx, 0.2 * (1 if i % 2 == 0 else -1)), pitch=-0.08, bank=0.25, phase=15.5 * lt + i, amp=0.95)

shot('s10_no_people', 'B', 30.64, 32.90,
     P('B', 1.2, -10.4, 3.2), P('B', 0.0, 6.0, 4.0), P('B', 0.0, -8.8, 3.35), P('B', 0.0, 6.0, 4.2),
     lens=25, mood='dusk_late', snow={'count': 0.5, 'wind': (0.6, 0.12), 'fall': 0.85, 'streak': 0.15},
     enter=s10_enter, upd=s10_upd)

# ---- S11 (32.90–36.96) Styopa fixes wings to the wheelbarrow "so it can carry"
def s11_enter():
    A_base(cast=False, term=False)
    A = H['A']
    _show_poles(True)
    vis(A['styopa']['root'], True)
    vis(A['wb'], True)
    for w in A['wings']:
        vis(w, False)

def s11_upd(lt, t, d, u):
    A = H['A']; st = A['styopa']; wb = A['wb']
    # wings pop on at 34.98 and 35.15, then flap when he hops up at 35.6
    for i, w in enumerate(A['wings']):
        g = 1.85 + i * 0.16
        vis(w, lt >= g)
        grow(w, lt - g, 0.5, 2.0)
        fl = smooth(clamp((lt - 2.75) / 0.3))
        sgn = -1.0 if i == 0 else 1.0
        w.rotation_euler = Euler((sgn * (0.15 + 0.75 * fl * (0.5 + 0.5 * math.sin(t * 17.0))), 0, 0))
    for o in X['holo']['s11']:
        holo.set_k(o, (lt - 1.6) / 1.55)
    hop = 0.0
    kb = clamp((lt - 2.55) / 3.4)
    if lt > 2.65:
        hop = 0.34 * abs(math.sin((lt - 2.65) * 6.2)) * (1.0 - 0.3 * kb)
        wb.rotation_euler = Euler((0.05 * math.sin(t * 7.0), 0.04 * math.sin(t * 6.2), 0.35 + 0.12 * math.sin(t * 3.4)))
    else:
        wb.rotation_euler = Euler((0, 0, 0.35))
    wb.location = P('A', -1.6, 2.6, hop)
    # Styopa crouches by the barrow, then springs up
    k_up = smooth(clamp((lt - 2.45) / 0.35))
    place(st, 'A', lerp(-2.75, -2.9, k_up), lerp(2.35, 1.9, k_up), 0.0, rotz=lerp(1.25, 0.9, k_up), lx=lerp(0.28, 0.0, k_up), dz=0.25 * abs(math.sin(lt * 8.0)) * k_up + 0.02 * math.sin(t * 2.5))
    work = 0.06 * math.sin(lt * 16.0)
    arm(st, 'R', lerp(-1.15 + work, -0.3, k_up), lerp(0.55, 0.24 + 1.9, k_up))
    arm(st, 'L', lerp(-1.0 - work, -0.3, k_up), lerp(0.45, 0.24 + 1.9, k_up))
    mouth(st, 0.1 + 0.35 * k_up)

shot('s11_wings_for_cart', 'A', 32.90, 36.96,
     P('A', -4.8, -0.6, 1.65), P('A', -1.6, 2.8, 1.15), P('A', -4.2, 0.4, 1.55), P('A', -1.6, 2.8, 1.2),
     lens=33, lens1=35, mood='dusk_late', snow={'count': 0.5, 'wind': (0.8, 0.2), 'fall': 0.95, 'streak': 0.25},
     enter=s11_enter, upd=s11_upd)

# ---- S12 (36.96–41.72) The blizzard starts and buries the waiting passengers
CROWD_POS = [(-3.3, 2.25), (-2.45, 2.45), (-1.6, 2.25)]

def s12_enter():
    A_base(cast=False, term=False)
    A = H['A']
    _show_poles(True)
    vis(A['styopa']['root'], True)
    for i, g in enumerate(A['crowd']):
        vis(g['root'], i < 3)
    for i in range(3, 6):
        A['crowd'][i]['root'].hide_render = True
    vis(X['bury'], True); X['bury'].scale = (0.01, 0.01, 0.01)
    for c in X['caps']:
        vis(c, True); c.scale = (0.01, 0.01, 0.01)

def s12_upd(lt, t, d, u):
    A = H['A']; st = A['styopa']
    storm = smooth(clamp(lt / 1.1))
    mk = ease_out(clamp((lt - 1.95) / 2.35))
    X['bury'].scale = (0.02 + 1.75 * mk, 0.02 + 1.4 * mk, 0.02 + 1.02 * mk)
    X['bury'].location = P('A', -2.2, 2.5, 0.1)
    for i, g in enumerate(A['crowd'][:3]):
        gx, gy = CROWD_POS[i]
        gs = 1.0 - 0.55 * smooth(clamp((lt - 2.6 - i * 0.1) / 0.9))
        vis(g['root'], lt < 3.55 + i * 0.12)
        g['root'].scale = (0.92 * gs, 0.92 * gs, 0.92 * gs)
        place(g, 'A', gx, gy, 0.0, rotz=0.15 * (i - 1) + 0.1 * math.sin(t * 8 + i), ly=0.08 * storm * (1 if i % 2 else -1), dz=-0.55 * clamp((lt - 2.3) / 2.0) + 0.04 * abs(math.sin(t * 9 + i)))
        w = abs(math.sin(t * 10.0 + i * 1.9))
        arm(g, 'L', -2.2 - 0.3 * math.sin(t * 9 + i), 0.24 + 0.5); arm(g, 'R', -2.2 + 0.3 * math.sin(t * 9 + i * 1.3), 0.24 + 0.5)
        mouth(g, 0.35 + 0.4 * w)
    # snow caps settle on their heads, then ride the growing drift
    for i, c in enumerate(X['caps']):
        g = 1.55 + i * 0.22
        k = clamp((lt - g) / 0.5)
        vis(c, lt >= g and (lt < 4.05 or i % 2 == 0))
        f = ease_back(k, 1.8) if k > 0 else 0.0
        c.scale = (0.36 * f, 0.35 * f, 0.27 * f)
        c.location = P('A', -3.3 + i * 0.82, 2.35 + 0.15 * (i % 2), 1.95 + 0.42 * mk + 0.04 * math.sin(t * 3 + i))
        c.rotation_euler = Euler((0, 0, 0.3 * math.sin(t * 2 + i)))
    # Styopa fights the wind and points at the buried passengers
    place(st, 'A', 0.2 + 0.25 * smooth(clamp(lt / 2.0)), 3.5, 0.0, rotz=-1.25 + 0.12 * math.sin(t * 3), ly=-0.14 * storm, lx=0.06, dz=0.025 * abs(math.sin(t * 9.0)))
    arm(st, 'R', -1.35 - 0.15 * math.sin(t * 6), 0.24 + 0.45)
    arm(st, 'L', -0.4, 0.24 + 1.5 * smooth(clamp((lt - 1.3) / 0.4)) + 0.1 * math.sin(t * 8))
    mouth(st, 0.25 + 0.45 * storm * (0.6 + 0.4 * abs(math.sin(t * 6))))

shot('s12_blizzard_buries', 'A', 36.96, 41.72,
     P('A', 2.4, -3.6, 1.75), P('A', -1.3, 3.5, 1.95), P('A', 1.7, -1.9, 1.8), P('A', -1.9, 2.7, 1.7),
     lens=31, lens1=33, mood='blizzard', snow={'count': 0.92, 'wind': (6.5, 1.0), 'fall': 2.1, 'streak': 0.7, 'area': (26, 18, 14)},
     enter=s12_enter, upd=s12_upd)

# ---- S13 (41.72–45.98) Walls and roof grow around the dovecote → the terminal
def s13_enter():
    A_base(cast=False, term=True)
    A = H['A']
    set_terminal(False)
    set_on(A['reveal_walls'], False)
    for o in A['reveal_walls']:
        vis(o, False)
    set_on(A['t_roof_group'], False)
    set_on(A['sign_terminal']['root'], False); set_on(A['sign_supports'], False)
    vis(A['styopa']['root'], True)
    for g in A['grannies']:
        vis(g['root'], True)
    vis(X['bury'], True); X['bury'].scale = (1.94, 1.52, 1.10)
    for i, c in enumerate(X['caps']):
        vis(c, i % 2 == 0)
        c.scale = (0.36, 0.35, 0.27)
        c.location = P('A', -3.3 + i * 0.82, 2.35 + 0.15 * (i % 2), 1.95 + 0.42)

def s13_upd(lt, t, d, u):
    A = H['A']; st = A['styopa']
    rw = A['reveal_walls']; n = len(rw)
    for i, o in enumerate(rw):
        g = 0.10 + 2.25 * (i / (n - 1.0))
        vis(o, lt >= g)
        grow(o, lt - g, 0.42, 1.6)
    kg = 2.85
    for i, o in enumerate(A['t_roof_group']):
        g = kg + i * 0.09
        on = lt >= g
        if i < 3:
            vis(o, on); grow(o, lt - g, 0.5, 1.7)
        else:
            # garland & icicle roots: reveal + grow each bulb
            if on:
                for c in o.children_recursive:
                    c.hide_render = False
                grow(o, lt - g, 0.5, 1.5)
    vis_g = lt >= 3.15
    set_on(A['sign_supports'], vis_g)
    for i, o in enumerate(A['sign_supports']):
        grow(o, lt - 3.15 - i * 0.05, 0.4, 1.6)
    set_on(A['sign_terminal']['root'], lt >= 3.25)
    grow(A['sign_terminal']['root'], lt - 3.25, 0.55, 2.0)
    set_on(A['sign_airport']['root'], False)
    lk = clamp((lt - 3.25) / 0.35)
    A['t_lights'][0].data.energy = 260 * lk; A['t_lights'][1].data.energy = 260 * lk
    # Styopa steps back in awe, then cheers when the sign pops
    kb = smooth(clamp(lt / 1.4))
    cheer_k = smooth(clamp((lt - 3.3) / 0.25))
    place(st, 'A', lerp(0.4, 0.7, kb), lerp(4.0, 0.95, kb), 0.0, rotz=lerp(1.1, 0.25, kb) + 0.2 * math.sin(t * 2.2), dz=(0.2 * abs(math.sin((lt - 3.35) * 8.0)) if lt > 3.35 else 0.0) + 0.018 * math.sin(t * 2.6))
    arm(st, 'L', -0.2, 0.24 + 1.9 * cheer_k + 0.1 * math.sin(t * 9)); arm(st, 'R', -0.2, 0.24 + 1.9 * cheer_k + 0.1 * math.sin(t * 9 + 1.2))
    mouth(st, 0.15 + 0.6 * cheer_k)
    for i, g in enumerate(A['grannies']):
        gx, gy = [(-7.4, 5.0), (-6.45, 5.05), (-5.5, 5.0)][i]
        place(g, 'A', gx, gy, 0.28, rotz=-0.3 + 0.1 * i, dz=0.01 * math.sin(t * 2 + i))
        arm(g, 'L', -0.2, 0.24 + 1.4 * cheer_k); arm(g, 'R', -0.2, 0.24 + 1.4 * cheer_k)
    for o in X['holo']['s13']:
        holo.set_k(o, lt / 3.75, unfold=0.10, collapse=0.82)

shot('s13_terminal_grows', 'A', 41.72, 45.98,
     P('A', 2.9, -10.4, 2.2), P('A', 3.0, 5.6, 2.5), P('A', 2.9, -8.8, 2.3), P('A', 3.0, 5.6, 3.35),
     lens=26, lens1=25, mood='blizzard', snow={'count': 0.72, 'wind': (3.4, 0.6), 'fall': 1.55, 'streak': 0.35},
     enter=s13_enter, upd=s13_upd)

# ---- interior E helpers
E_LIGHTS = {}

def e_base(stove=False, fan=False, old_board=True, stuck=False, boards3=False, hide_pas=False, hide_styopa=False):
    E = H['E']
    for g in E['pas']:
        vis(g['root'], not hide_pas)
    vis(E['styopa']['root'], not hide_styopa)
    vis(E['stove'], stove)
    vis(E['fan'], fan)
    set_on(E['board_old']['root'], old_board)
    set_on(E['stuck']['root'], stuck)
    for b in E['boards3']:
        set_on(b['root'], boards3)
    E['stove_light'].data.energy = 0.0
    for o in [o for o in bpy.data.objects if o.name in X.get('always_hidden', [])]:
        o.hide_render = True

def e_lights(c0, c1, c2, fire=0.0, firecolor='#ff8a30'):
    E = H['E']
    E['l0'].data.energy = c0; E['l1'].data.energy = c1; E['l2'].data.energy = c2
    E['stove_light'].data.energy = fire; E['stove_light'].data.color = hx(firecolor)[:3]

def cold_granny(g, setn, x, y, i, t, cold=1.0, z=0.0, rotz=0.0, mode='shiver'):
    place(g, setn, x, y, z, rotz, dz=0.015 * math.sin(t * 2.0 + i))
    if mode == 'shiver':
        place(g, setn, x + 0.025 * cold * math.sin(t * 26 + i), y, z, rotz, dz=0.015 * math.sin(t * 2.0 + i))
        arm(g, 'L', -1.0, 0.05); arm(g, 'R', -1.0, 0.05)
        mouth(g, 0.04)
    elif mode == 'warm':
        arm(g, 'L', 0.05 - 0.2 * math.sin(t * 2.2 + i), 0.24); arm(g, 'R', 0.05 - 0.2 * math.sin(t * 2.2 + i + 0.7), 0.24)
        mouth(g, 0.12 + 0.1 * abs(math.sin(t * 3.0 + i)))
    elif mode == 'hot':
        w = 0.5 + 0.5 * math.sin(t * 6.0 + i)
        arm(g, 'L', -0.5, 0.24 + 0.55 + 0.35 * w); arm(g, 'R', -0.5, 0.24 + 0.55 + 0.35 * (1 - w))
        mouth(g, 0.3 + 0.25 * abs(math.sin(t * 5.0 + i)))

E_PAS_X = [-1.9, -0.7, 0.5, 1.7, -1.2, 1.0]

# ---- S14 (45.98–47.60) Inside the new terminal it is freezing cold
def s14_enter():
    e_base(stove=False, fan=False, old_board=True, stuck=True, boards3=False)
    e_lights(190, 45, 45, 0.0)

def s14_upd(lt, t, d, u):
    E = H['E']
    e_lights(200, 40 + 15 * math.sin(t * 3), 40 + 15 * math.sin(t * 3 + 1), 0.0)
    for i, g in enumerate(E['pas']):
        cold_granny(g, 'E', E_PAS_X[i], 2.95, i, t, mode='shiver')
    st = E['styopa']
    place(st, 'E', 0.1 + 0.02 * math.sin(t * 26), 1.25, 0.0, rotz=0.0, dz=0.015 * math.sin(t * 2.1))
    arm(st, 'L', -1.05, 0.04); arm(st, 'R', -1.05, 0.04); mouth(st, 0.05)
    set_on(E['stuck']['root'], True)
    set_on(E['board_old']['root'], True)

shot('s14_cold_inside', 'E', 45.98, 47.60,
     P('E', 0.5, -3.7, 2.15), P('E', 0.0, 2.5, 1.6), P('E', 0.35, -2.9, 2.1), P('E', 0.0, 2.5, 1.65),
     lens=29, lens1=31, mood='night', snow={'count': 0.0},
     enter=s14_enter, upd=s14_upd)

# ---- S15 (47.60–51.25) Styopa sets up the stove — hot as in a banya
def s15_enter():
    e_base(stove=True, fan=False, old_board=True, stuck=True, boards3=False)
    H['E']['stove'].scale = (0.01, 0.01, 0.01)
    H['E']['fire'].scale = (0.01, 0.01, 0.01)

def s15_upd(lt, t, d, u):
    E = H['E']; st = E['styopa']
    kg = lt - 0.52
    vis(E['stove'], kg >= 0)
    grow(E['stove'], kg, 0.55, 1.7)
    kf = smooth(clamp((lt - 1.85) / 0.5))
    fl = 0.85 + 0.15 * math.sin(t * 13.0) + 0.08 * math.sin(t * 19.0)
    E['fire'].scale = (0.27 * (0.4 + 0.75 * kf), 0.07, 0.17 * (0.4 + 0.85 * kf) * fl)
    E['fire'].location = P('E', -3.7, 1.68, 0.74 + 0.02 * math.sin(t * 11))
    e_lights(lerp(190, 75, kf), lerp(50, 250, kf), lerp(50, 190, kf), 520 * kf * fl)
    # Styopa shoves the stove into place, then steps back and wipes his brow
    kp = smooth(clamp((lt - 0.15) / 0.45))
    kb = smooth(clamp((lt - 1.55) / 0.7))
    place(st, 'E', lerp(-0.4, -1.75, kp) + 0.45 * kb, lerp(1.25, 1.25, kp), 0.0, rotz=lerp(0.0, -0.55, kp) * (1 - kb) + 0.35 * kb, dz=0.02 * math.sin(t * 2.4))
    arm(st, 'L', -1.35 * kp * (1 - kb) + 0.2 * kb, 0.24 + 0.35 * kp * (1 - kb) + 0.2 * kb)
    arm(st, 'R', -1.35 * kp * (1 - kb) + (-2.3 * smooth(clamp((lt - 1.9) / 0.4))) * kb + (0.05 * kb if lt > 2.9 else 0.0), 0.24 + 0.35 * kp * (1 - kb))
    wipe = smooth(clamp((lt - 1.95) / 0.3)) * (1 - smooth(clamp((lt - 2.85) / 0.3)))
    arm(st, 'R', lerp(0.05, -2.35, wipe) - 1.0 * kb * (1 - wipe), 0.24 + 1.15 * wipe)
    mouth(st, 0.15 + 0.45 * kf * (0.6 + 0.4 * abs(math.sin(t * 4.5))))
    for i, g in enumerate(E['pas']):
        hot = smooth(clamp((lt - 2.05 - i * 0.05) / 0.6))
        if hot < 0.5:
            cold_granny(g, 'E', E_PAS_X[i], 2.95, i, t, cold=1 - hot, mode='shiver')
        else:
            cold_granny(g, 'E', E_PAS_X[i], 2.95, i, t, mode='hot')

shot('s15_stove_hot', 'E', 47.60, 51.25,
     P('E', 1.5, -3.8, 2.05), P('E', -1.2, 2.4, 1.5), P('E', 1.0, -3.0, 2.0), P('E', -1.5, 2.3, 1.45),
     lens=29, lens1=32, mood='night', snow={'count': 0.0},
     enter=s15_enter, upd=s15_upd)

# ---- S16 (51.20–57.04) Fan: not hot anymore, but the board is blown into the snowdrift
BOARD_B0 = (-2.35, 1.95)   # placeholder (unused)

def board_flight(t):
    a = Vector(P('E', 0.3, 2.1, 3.0)); c = Vector(P('E', -1.95, -3.1, 1.5))
    b = Vector(P('E', 1.3, -0.8, 4.25))
    k = clamp((t - 55.02) / 0.98)
    p = a * (1 - k) ** 2 + b * (2 * k * (1 - k)) + c * k * k
    rx = math.pi / 2 + (2 * math.pi - (math.pi / 2 - math.radians(64))) * smooth(k) + 0.0
    return p, Euler((rx, 0.22 * smooth(k), 0.4 * smooth(k)))

def s16_enter():
    e_base(stove=True, fan=True, old_board=True, stuck=False, boards3=False)
    E = H['E']
    E['fan'].scale = (0.01, 0.01, 0.01); E['fan'].rotation_euler = Euler((0, 0, 0))
    E['fan_blades'].rotation_euler = Euler((0, 0, 0))

def s16_upd(lt, t, d, u):
    E = H['E']; st = E['styopa']
    kg = lt - 0.52
    vis(E['fan'], kg >= 0)
    grow(E['fan'], kg, 0.55, 1.8)
    spin = smooth(clamp((t - 52.75) / 0.4))
    ang = 30.0 * max(0.0, t - 52.75) * spin + 1.5 * (t - 51.25) * (1 - spin)
    E['fan_blades'].rotation_euler = Euler((0, ang, 0))
    E['fan_head'].rotation_euler = Euler((-0.12, 0, 0.45 + 0.28 * math.sin((t - 52.7) * 2.1) * spin))
    E['fan'].rotation_euler = Euler((0.015 * math.sin(t * 22) * spin, 0.02 * math.sin(t * 19) * spin, 0.0))
    E['fan'].location = P('E', 3.5, 1.3, 0.0)
    E['fan'].scale = (1, 1, 1) if kg > 0.55 else (max(0.01, ease_back(clamp(kg / 0.55), 1.8)),) * 3
    for o in X['holo']['s16']:
        holo.set_k(o, (lt - 0.08) / 1.75)
    # fire is dying down under the fan draft
    cool = smooth(clamp((t - 52.9) / 1.2))
    fl = 0.85 + 0.15 * math.sin(t * 13.0)
    E['fire'].scale = (0.25 * (1 - 0.45 * cool), 0.07, 0.15 * (1 - 0.4 * cool) * fl)
    e_lights(lerp(75, 150, cool), lerp(250, 175, cool), lerp(190, 175, cool), lerp(500, 95, cool) * fl)
    # Styopa pushes the fan in, dodges the draft
    kp = smooth(clamp((lt - 0.15) / 0.4))
    place(st, 'E', lerp(-1.3, 2.15, kp) - 1.1 * smooth(clamp((t - 53.2) / 0.5)), lerp(1.25, 1.15, kp), 0.0, rotz=lerp(0.35, 1.15, kp) * (1 - smooth(clamp((t - 53.3) / 0.4))), lx=-0.06 * smooth(clamp((t - 53.3) / 0.4)), dz=0.02 * math.sin(t * 2.5) + 0.05 * abs(math.sin(t * 8.0)) * smooth(clamp((t - 55.0) / 0.3)))
    push = smooth(clamp((lt - 0.2) / 0.3)) * (1 - smooth(clamp((lt - 1.5) / 0.3)))
    arm(st, 'R', -1.35 * push - 0.2, 0.24 + 0.4 * push + 0.5 * smooth(clamp((t - 53.3) / 0.4)))
    arm(st, 'L', -1.3 * push, 0.24 + 0.35 * push + 0.5 * smooth(clamp((t - 53.3) / 0.4)))
    # board blows away at 55.02–56.0 and lands in the snowdrift
    bo = E['board_old']['root']
    if t < 55.02:
        vis(bo, True); bo.location = P('E', 0.3, 2.1, 3.0); bo.rotation_euler = Euler((math.pi / 2, 0, 0))
        bo.scale = (1, 1, 1)
        set_on(E['stuck']['root'], False)
    elif t < 56.0:
        p, r = board_flight(t)
        vis(bo, True); bo.location = p; bo.rotation_euler = r; bo.scale = (1, 1, 1)
        set_on(E['stuck']['root'], False)
    else:
        set_on(bo, False)
        set_on(E['stuck']['root'], True)
    # passengers: hot → relieved by the breeze → shocked by the flying board
    for i, g in enumerate(E['pas']):
        shock = smooth(clamp((t - 55.05 - i * 0.03) / 0.25))
        if t < 54.6:
            cold_granny(g, 'E', E_PAS_X[i], 2.95, i, t, mode='hot')
        else:
            place(g, 'E', E_PAS_X[i], 2.95, 0.0, rotz=-0.12 * shock * (1 if i % 2 else -1), lx=-0.12 * shock, dz=0.04 * shock * abs(math.sin(t * 9 + i)))
            w = 0.5 + 0.5 * math.sin(t * 5 + i)
            arm(g, 'L', -0.3 - 0.3 * shock, 0.24 + 0.5 + 0.9 * shock * (0.6 + 0.4 * w))
            arm(g, 'R', -0.3 - 0.3 * shock, 0.24 + 0.5 + 0.9 * shock * (0.6 + 0.4 * (1 - w)))
            mouth(g, 0.3 + 0.45 * shock)

shot('s16_fan_blows_board', 'E', 51.25, 57.04,
     P('E', 0.9, -7.7, 2.75), P('E', -0.3, 0.7, 1.72), P('E', 0.4, -6.5, 2.65), P('E', -0.4, 0.5, 1.68),
     lens=25, lens1=26, mood='night', snow={'count': 0.0},
     enter=s16_enter, upd=s16_upd)

# ---- S17 (57.04–59.75) All passengers shout at once — nothing can be understood
def s17_enter():
    e_base(stove=True, fan=True, old_board=False, stuck=True, boards3=False, hide_styopa=True)
    e_lights(140, 170, 170, 0.0)

def s17_upd(lt, t, d, u):
    E = H['E']
    fl = 0.85 + 0.15 * math.sin(t * 13.0)
    e_lights(140, 170, 170, 95 * fl)
    E['fire'].scale = (0.145, 0.07, 0.09 * fl)
    E['fan_blades'].rotation_euler = Euler((0, 30.0 * (t - 52.75), 0))
    E['fan_head'].rotation_euler = Euler((-0.12, 0, 0.45 + 0.28 * math.sin((t - 52.7) * 2.1)))
    for i, g in enumerate(E['pas']):
        ph = i * 1.9
        w = abs(math.sin(t * 14.0 + ph))
        place(g, 'E', E_PAS_X[i] + 0.05 * math.sin(t * 9 + i), 2.95, 0.0, rotz=0.14 * math.sin(t * 7 + i), dz=0.11 * w, lx=0.05 * math.sin(t * 10 + i))
        arm(g, 'L', -0.35, 0.24 + 1.35 + 0.4 * math.sin(t * 12 + i)); arm(g, 'R', -0.35, 0.24 + 1.35 + 0.4 * math.sin(t * 12 + i + 1.4))
        mouth(g, 0.8 + 0.2 * abs(math.sin(t * 16 + i * 2.3)))
    st = E['styopa']
    kb = smooth(clamp(lt / 0.35))
    place(st, 'E', -0.65, 1.15, 0.0, rotz=0.2, dz=0.03 * abs(math.sin(t * 11.0)), lx=0.08)
    arm(st, 'L', -0.4, 0.24 + 1.75 * kb); arm(st, 'R', -0.4, 0.24 + 1.75 * kb)
    mouth(st, 0.45 + 0.3 * abs(math.sin(t * 9.0)))

shot('s17_all_shouting', 'E', 57.04, 59.75,
     P('E', 0.1, -2.5, 1.9), P('E', 0.0, 2.95, 1.85), P('E', 0.0, -1.75, 1.88), P('E', 0.0, 2.95, 1.88),
     lens=22, lens1=23, mood='night', snow={'count': 0.0},
     enter=s17_enter, upd=s17_upd)

# ---- S18 (59.75–64.97) Every flight gets its own board: БАНЯ / СЕЛЬПО / РАЙЦЕНТР
B3_TIMES = [(62.93, 0), (63.66, 1), (64.66, 2)]
B3_POP = [60.15, 61.48, 62.15]

def s18_enter():
    e_base(stove=True, fan=True, old_board=False, stuck=True, boards3=False, hide_styopa=True)
    set_on(H['E']['boards3'], False)

def s18_cam(lt, t, d, u):
    pos = Vector(P('E', -0.1, -1.35, 2.45)).lerp(Vector(P('E', 0.3, -0.95, 2.45)), u)
    tx = -1.95
    tx = lerp(tx, 0.3, smooth(clamp((t - 62.45) / 0.5)))
    tx = lerp(tx, 2.55, smooth(clamp((t - 63.9) / 0.6)))
    return pos, Vector(P('E', tx, 2.05, 3.13)), 26.0

def s18_upd(lt, t, d, u):
    E = H['E']
    fl = 0.85 + 0.15 * math.sin(t * 13.0)
    e_lights(140, 165, 165, 90 * fl)
    E['fire'].scale = (0.14, 0.07, 0.09 * fl)
    E['fan_blades'].rotation_euler = Euler((0, 30.0 * (t - 52.75), 0))
    E['fan_head'].rotation_euler = Euler((-0.12, 0, 0.45 + 0.28 * math.sin((t - 52.7) * 2.1)))
    for i, b in enumerate(E['boards3']):
        on = t >= B3_POP[i]
        set_on(b['root'], on)
        if on:
            grow(b['root'], t - B3_POP[i], 0.5, 2.0)
        # pulse when its flight is called
        p = 0.0
        for (tn, idx) in B3_TIMES:
            if idx == i and t >= tn - 0.05:
                p = max(p, bump((t - tn) / 0.5))
        if on:
            f = 1.0 + 0.13 * p
            base = BASES.get(b['root'])
            b['root'].scale = (base[0] * f, base[1] * f, base[2] * f)
            b['root'].location = Vector(P('E', [-2.35, 0.3, 2.95][i], 2.05, 3.15 - 0.12 * p))
    for i, g in enumerate(E['pas']):
        look = smooth(clamp((t - 60.2) / 0.4))
        place(g, 'E', E_PAS_X[i], 2.95, 0.0, rotz=-0.1 * (i - 2) * look, lx=-0.1 * look, dz=0.03 * look * abs(math.sin(t * 7 + i)))
        w = abs(math.sin(t * 8 + i))
        arm(g, 'L', -0.2, 0.24 + 0.25 + 0.5 * look * w); arm(g, 'R', -0.2, 0.24 + 0.25 + 0.5 * look * (1 - w * 0.5))
        mouth(g, 0.12 + 0.3 * look * w)
    st = E['styopa']
    place(st, 'E', 0.55 + 0.2 * u, 1.1, 0.0, rotz=0.25 + 0.15 * math.sin(t * 2.5), lx=-0.15, dz=0.02 * math.sin(t * 2.6) + 0.05 * abs(math.sin(t * 7.5)) * smooth(clamp((t - 62.4) / 0.4)))
    arm(st, 'R', -0.35, 0.24 + 1.55 + 0.25 * math.sin(t * 8)); arm(st, 'L', 0.05, 0.26)
    mouth(st, 0.15 + 0.25 * smooth(clamp((t - 60.3) / 0.4)))

shot('s18_three_boards', 'E', 59.75, 64.97,
     P('E', 0.15, -2.95, 2.38), P('E', -1.75, 2.05, 3.08), P('E', 0.55, -2.45, 2.38), P('E', 2.45, 2.05, 3.08),
     lens=30, mood='night', snow={'count': 0.0}, enter=s18_enter, upd=s18_upd, cam=s18_cam)

# ---- S19 (64.97–70.75) A granny hurries on foot — the flight is already leaving
def s19_enter():
    A_base(cast=False, term=True)
    term_full(1)
    A = H['A']
    vis(X['walker']['root'], True); vis(X['suitcase'], True)
    vis(A['styopa']['root'], True)
    for i, p in enumerate(A['pg']):
        vis(p['root'], i in (1, 3, 5))

PG19 = [(2.3, 5.7, 6.35), (2.75, 5.95, 6.35), (3.2, 5.7, 6.35)]

def s19_upd(lt, t, d, u):
    A = H['A']; w = X['walker']; sk = X['suitcase']; st = A['styopa']
    x = -11.6 + 9.2 * clamp((t - 65.0) / 3.3)
    moving = 1.0 - smooth(clamp((t - 68.25) / 0.3))
    step = abs(math.sin(t * 8.6))
    y = 0.55
    rx0 = 0.1 if moving > 0.5 else 0.0
    place(w, 'A', x, y, 0.0, rotz=math.pi / 2 + 0.07 * math.sin(t * 4.3) * moving - 0.35 * (1 - moving), dz=0.055 * step * moving)
    w['root'].rotation_euler.x = rx0 * moving
    arm(w, 'R', 0.35 + 0.25 * math.sin(t * 8.6) * moving, 0.3); arm(w, 'L', 0.2 * math.sin(t * 8.6) * moving, 0.3)
    sk.location = P('A', x - 0.62, y + 0.42, 0.12 + 0.03 * step * moving)
    sk.rotation_euler = Euler((0.06 * math.sin(t * 8.6 + 0.7) * moving, 0, 0.5 + 0.25 * math.sin(t * 8.6) * moving - 0.3 * (1 - moving)))
    # she looks up as the pigeons leave the roof
    look = smooth(clamp((t - 68.5) / 0.4))
    w['root'].rotation_euler.x = lerp(0.08 * moving, -0.32, look)
    arm(w, 'L', lerp(0.1, -1.6, look), 0.24 + 0.35 * look)
    mouth(w, 0.1 + 0.4 * look)
    # pigeons take off from the terminal roof and fly out of frame
    for j, idx in enumerate((1, 3, 5)):
        p = A['pg'][idx]
        base = Vector(P('A', PG19[j][0], PG19[j][1], PG19[j][2]))
        tk = t - (68.35 + j * 0.1)
        if tk <= 0:
            pg_place(p, base + Vector((0, 0, 0.05 * abs(math.sin(t * 8 + j)) * smooth(clamp((t - 68.1) / 0.25)))), rotz=0.3 * (j - 1), pitch=0.0, bank=0.0, phase=1.0 + j, amp=0.12)
        else:
            k = ease_out(clamp(tk / 1.2)); extra = max(0.0, tk - 1.2)
            pos = base + Vector((7.5 * k + 6.5 * extra, -3.2 * k - 3.0 * extra, 3.6 * k + 3.8 * extra))
            pg_place(p, pos, pg_head(7.5, -3.2), pitch=-0.2, bank=0.3, phase=16.5 * t + j, amp=0.95)
    # Styopa at the terminal door, pointing at the departing flight
    kb = smooth(clamp(lt / 0.6))
    place(st, 'A', 0.9, 2.15, 0.0, rotz=-0.2 + 0.3 * math.sin(t * 1.5), dz=0.02 * math.sin(t * 2.5))
    arm(st, 'R', -0.3, 0.24 + 1.2 + 0.4 * kb); arm(st, 'L', 0.05, 0.25); mouth(st, 0.2 + 0.2 * kb)

shot('s19_walk_vs_flight', 'A', 64.97, 70.75,
     P('A', -3.6, -6.6, 2.05), P('A', 0.0, 3.0, 2.5), P('A', -2.6, -5.2, 2.15), P('A', 0.4, 3.2, 3.0),
     lens=26, lens1=28, mood='blizzard', snow={'count': 0.6, 'wind': (2.4, 0.4), 'fall': 1.4, 'streak': 0.2},
     enter=s19_enter, upd=s19_upd)

# ---- S20 (70.75–75.28) Motoblock turns into a transfer bus; the whole district wants to fly
BUS_T = [0.42, 0.58, 0.74, 0.86, 0.98, 1.08, 1.18, 1.26, 1.34, 1.42, 1.5, 1.56, 1.62, 1.68, 1.74, 1.8, 1.86, 1.92, 1.98, 2.04, 2.1, 2.16, 2.22, 2.28, 2.34, 2.4]

def s20_enter():
    A_base(cast=False, term=True)
    term_full(1)
    A = H['A']
    vis(A['bus_obj'], True)
    vis(A['styopa']['root'], True)
    set_on(A['bus_obj_data']['trailer'].children, False)
    for pp in A['bus_obj_data']['passengers']:
        vis(pp['root'], False)

def s20_upd(lt, t, d, u):
    A = H['A']; B = A['bus_obj']; BD = A['bus_obj_data']; st = A['styopa']
    tr = BD['trailer']; tp = BD['tparts']
    n = len(tp)
    for i, o in enumerate(tp):
        g = BUS_T[min(i, len(BUS_T) - 1)] if i < len(BUS_T) else BUS_T[-1]
        on = lt >= g
        vis(o, on)
        if on:
            grow(o, lt - g, 0.42, 1.7)
    kgo = smooth(clamp((lt - 1.35) / 0.9))
    joy = smooth(clamp((lt - 2.7) / 0.35))
    hop = 0.22 * abs(math.sin((t - 73.45) * 7.0)) * joy if t > 73.45 else 0.0
    B.location = P('A', 4.0 - 0.85 * kgo, -0.15, hop)
    B.rotation_euler = Euler((0.03 * math.sin(t * 9.0) * joy, 0.04 * math.sin(t * 7.0) * joy, 0.02 * math.sin(t * 3.0) * kgo))
    vis(tr, True)
    for i, pp in enumerate(BD['passengers']):
        on = lt >= 1.45 + i * 0.08
        vis(pp['root'], on)
        if on:
            w = abs(math.sin(t * 9.0 + i * 1.6))
            pp['armL'].rotation_euler = Euler((-0.25, -(0.24 + 1.05 * (0.4 + 0.6 * w)) * joy, 0))
            pp['armR'].rotation_euler = Euler((-0.25, (0.24 + 1.05 * (0.4 + 0.6 * abs(math.sin(t * 9.0 + i * 1.6 + 1.2)))) * joy, 0))
            mouth(pp, 0.15 + 0.55 * joy * w)
    # Styopa "drives" the motoblock, then throws his arms up
    place(st, 'A', 4.0 - 0.85 * kgo - 0.95, 0.15, 0.0, rotz=math.pi / 2 - 0.1, dz=0.02 * math.sin(t * 9.0) + 0.16 * joy * abs(math.sin((t - 73.45) * 7.0)) if t > 73.45 else 0.02 * math.sin(t * 9.0))
    arm(st, 'R', lerp(-1.15, -0.3, joy), 0.24 + 0.3 * (1 - joy) + 1.85 * joy); arm(st, 'L', lerp(-1.15, -0.3, joy), 0.24 + 0.3 * (1 - joy) + 1.85 * joy)
    mouth(st, 0.12 + 0.5 * joy)

shot('s20_motoblock_bus', 'A', 70.75, 75.28,
     P('A', 3.4, -8.8, 2.6), P('A', 5.1, 0.0, 1.55), P('A', 3.7, -7.4, 2.45), P('A', 5.1, 0.0, 1.65),
     lens=22, lens1=23, mood='blizzard', snow={'count': 0.6, 'wind': (2.2, 0.4), 'fall': 1.4, 'streak': 0.2},
     enter=s20_enter, upd=s20_upd)

# ---- S21 (75.28–78.43) Behind the house a tower with horn loudspeakers grows up
def s21_enter():
    A_base(cast=False, term=True)
    term_full(1)
    A = H['A']
    for g in A['grannies']:
        vis(g['root'], True)
    vis(X['walker']['root'], True)
    vis(X['suitcase'], False)
    vis(A['tower_lamp'], False)
    for p in A['pg']:
        vis(p['root'], False)

def s21_upd(lt, t, d, u):
    A = H['A']; tw = A['tower']; parts = A['tower_parts']
    for idx, o in enumerate(parts):
        if idx < 119:
            sec = idx // 17; sub = idx % 17
            g = 0.50 + sec * 0.17 + sub * 0.012
        else:
            g = 1.66 + (idx - 119) * 0.05
        on = lt >= g
        vis(o, on)
        if on:
            grow(o, lt - g, 0.42, 1.5)
    hk = lt - 2.12
    for i, h in enumerate(A['horns']):
        g = hk - i * 0.07
        vis(h, g >= 0)
        grow(h, g, 0.45, 2.0)
    vis(A['tower_lamp'], lt > 1.7)
    if lt > 1.7:
        grow(A['tower_lamp'], lt - 1.7, 0.4, 2.2)
    # sound rings from the horn
    for k, o in enumerate(X['waves']):
        q = (t - 77.5) / 0.72 - k * 0.25
        on = 0.0 <= q <= 1.0 and t >= 77.5
        vis(o, on)
        if on:
            r = 0.28 + 0.85 * q
            o.scale = (r, r, 0.55)
            o.location = P('A', -9.2 + 1.2 + 2.6 * q, 17.8, 9.75 + 0.35 * q)
    # everyone in the yard looks up, covers their ears, points
    for i, g in enumerate(A['grannies']):
        gx, gy = [(-7.4, 5.0), (-6.45, 5.05), (-5.5, 5.0)][i]
        place(g, 'A', gx, gy, 0.28, rotz=0.35 + 0.1 * i, lx=-0.28, dz=0.01 * math.sin(t * 2 + i))
        w = abs(math.sin(t * 8 + i))
        arm(g, 'L', -0.3, 0.24 + 1.75 + 0.1 * w); arm(g, 'R', -0.3, 0.24 + 1.75 + 0.1 * (1 - w))
        mouth(g, 0.3 + 0.3 * w)
    w = X['walker']
    place(w, 'A', -8.3, 4.2, 0.0, rotz=0.35 * math.pi, lx=-0.3, dz=0.05 * abs(math.sin(t * 8.5)))
    arm(w, 'L', -0.3, 0.24 + 1.7 + 0.3 * math.sin(t * 8)); arm(w, 'R', -0.3, 0.24 + 1.7 + 0.3 * math.sin(t * 8 + 1.2))
    mouth(w, 0.4 + 0.3 * abs(math.sin(t * 9)))
    st = A['styopa']
    place(st, 'A', -3.4, 4.9, 0.0, rotz=2.55, lx=-0.2, dz=0.12 * abs(math.sin((lt - 1.9) * 8.0)) if lt > 1.9 else 0.02)
    arm(st, 'R', -0.3, 0.24 + 2.1); arm(st, 'L', -0.3, 0.24 + 2.1); mouth(st, 0.35 + 0.3 * smooth(clamp((lt - 1.8) / 0.4)))
    for o in X['holo']['s21']:
        holo.set_k(o, lt / 3.0, unfold=0.10, collapse=0.82)

shot('s21_tower_horn', 'A', 75.28, 78.43,
     P('A', -14.6, 1.2, 1.9), P('A', -8.8, 16.2, 5.2), P('A', -13.6, 2.6, 2.1), P('A', -8.8, 17.2, 6.9),
     lens=23, lens1=25, mood='blizzard', snow={'count': 0.65, 'wind': (2.4, 0.4), 'fall': 1.45, 'streak': 0.25},
     enter=s21_enter, upd=s21_upd)

# ---- S22 (78.43–83.27) Add duty-free and a baggage belt made from a clothesline
CROWD22 = [(-2.55, 1.7, 2.7), (-0.25, 1.55, 0.5), (0.55, 1.3, 0.7), (1.35, 1.15, 0.85)]

def s22_enter():
    A_base(cast=False, term=True)
    term_full(1)
    A = H['A']
    vis(A['styopa']['root'], True)
    for i, g in enumerate(A['crowd']):
        vis(g['root'], i < 4)
    for i in range(4, 6):
        A['crowd'][i]['root'].hide_render = True
    for p in A['pg']:
        vis(p['root'], False)

def s22_upd(lt, t, d, u):
    A = H['A']; st = A['styopa']
    # duty-free kiosk grows out of the old village shop
    for i, o in enumerate(A['df_parts']):
        g = 0.12 + i * 0.052
        on = lt >= g
        vis(o, on)
        if on:
            grow(o, lt - g, 0.42, 1.8)
    # clothesline becomes the baggage belt
    for i, o in enumerate(A['belt_parts']):
        g = 1.82 + i * 0.062
        on = lt >= g
        vis(o, on)
        if on:
            grow(o, lt - g, 0.42, 1.8)
    # luggage rides the belt forever (positions absolute in time)
    bx0, bx1, by = A['belt_x0'], A['belt_x1'], A['belt_y']
    for k, lr in enumerate(A['luggage']):
        on = t >= 81.35 + k * 0.2
        vis(lr, on)
        if on:
            f = ease_back(clamp((t - 81.35 - k * 0.2) / 0.4), 1.8)
            lr.scale = (f, f, f)
            x = wrap(bx0 + 0.55 * (t - 81.35) + k * 0.85, bx0, bx1)
            lr.location = P('A', x, by, 1.26 + 0.03 * abs(math.sin(t * 7 + k)))
            lr.rotation_euler = Euler((0, 0.06 * math.sin(t * 6 + k), 0.1 * math.sin(t * 3 + k)))
    # grannies queue up happily, Styopa shows off his additions
    for i, g in enumerate(A['crowd'][:4]):
        x, y, rz = CROWD22[i]
        w = abs(math.sin(t * 7.5 + i * 1.4))
        kq = smooth(clamp((lt - 0.8 - i * 0.15) / 0.5))
        place(g, 'A', x, y, 0.0, rotz=rz + 0.1 * math.sin(t * 3 + i), dz=0.06 * kq * w)
        arm(g, 'L', -0.2, 0.24 + kq * (0.5 + 0.8 * (0.5 + 0.5 * math.sin(t * 6 + i)))); arm(g, 'R', -0.2, 0.24 + kq * (0.5 + 0.8 * (0.5 + 0.5 * math.sin(t * 6 + i + 1.2))))
        mouth(g, 0.15 + 0.35 * kq * w)
    place(st, 'A', 2.5, 1.95, 0.0, rotz=0.5 + 0.25 * math.sin(t * 2.2), dz=0.06 * abs(math.sin(t * 7.0)) + 0.02 * math.sin(t * 2.6))
    arm(st, 'R', -0.3, 0.24 + 1.6 + 0.25 * math.sin(t * 7)); arm(st, 'L', -0.1, 0.24 + 1.2 + 0.25 * math.sin(t * 7 + 1.0)); mouth(st, 0.2 + 0.25 * smooth(clamp((lt - 1.0) / 0.5)))
    for o, kk in zip(X['holo']['s22'], [lt / 1.6, lt / 1.6, (lt - 1.7) / 1.8, (lt - 1.7) / 1.8]):
        holo.set_k(o, kk)

shot('s22_dutyfree_belt', 'A', 78.43, 83.27,
     P('A', 2.7, -9.8, 2.35), P('A', 1.7, 2.2, 2.1), P('A', 2.1, -8.0, 2.4), P('A', 1.7, 2.4, 2.15),
     lens=23, lens1=24, mood='blizzard', snow={'count': 0.6, 'wind': (2.0, 0.4), 'fall': 1.4, 'streak': 0.2},
     enter=s22_enter, upd=s22_upd)

# ---- S23 (83.27–85.24) THE SIGN: ТЕРМИНАЛ flips to АЭРОПОРТ
def s23_enter():
    A_base(cast=False, term=True)
    term_full(1)
    A = H['A']
    set_on(A['sign_airport']['root'], False)
    vis(X['walker']['root'], False)

def s23_upd(lt, t, d, u):
    A = H['A']
    so = A['sign_terminal']['root']; sn = A['sign_airport']['root']
    k_old = clamp((lt - 0.45) / 0.42)
    f_old = 1.0 - smooth(k_old)
    vis(so, f_old > 0.03)
    if f_old > 0.03:
        f = f_old * (1.0 + 0.08 * math.sin(t * 34.0) * (1 - k_old))
        so.scale = (f, f, f)
        so.rotation_euler = Euler((math.pi / 2, 0.09 * math.sin(t * 38.0) * clamp(lt / 0.45) * (1 - k_old), 0))
    k_new = clamp((lt - 0.90) / 0.58)
    on = k_new > 0
    vis(sn, on)
    if on:
        if k_new < 1.0:
            f = ease_back(k_new, 2.0)
        else:
            dt = lt - 1.48
            f = 1.0 + 0.075 * math.exp(-3.4 * dt) * math.cos(17.0 * dt)
        sn.scale = (f, f, f)
        sn.location = P('A', 3.0, 1.9, 4.67 + (0.0 if k_new >= 1.0 else 0.25 * (1 - ease_out(k_new))))
    A['t_lights'][0].data.energy = 520; A['t_lights'][1].data.energy = 520

shot('s23_airport_sign', 'A', 83.27, 85.24,
     P('A', 2.0, -5.2, 3.25), P('A', 3.0, 2.0, 4.05), P('A', 2.2, -4.5, 3.4), P('A', 3.0, 2.0, 4.2),
     lens=28, lens1=26, mood='night', snow={'count': 0.5, 'wind': (1.4, 0.3), 'fall': 1.2, 'streak': 0.12},
     enter=s23_enter, upd=s23_upd)

# ---- S24 (85.24–91.15) Hooray! Styopa has built an airport out of grandpa's dovecote
FW_T = [85.50, 86.02, 86.55, 87.10, 87.65, 88.20, 88.75]
FW_C = [(-5.6, 16.5, 12.4), (0.6, 18.5, 14.0), (5.6, 16.8, 12.2), (-3.2, 19.5, 14.6), (3.8, 20.5, 13.2), (-6.2, 19.0, 14.2), (6.4, 21.5, 15.0)]
CROWD24 = [(-2.9, 1.35), (-1.85, 1.05), (-0.85, 1.3), (0.25, 1.0), (1.35, 1.25), (-0.15, -0.15)]

def s24_enter():
    A_base(cast=False, term=True)
    term_full(2)
    A = H['A']
    vis(A['styopa']['root'], True)
    for g in A['grannies'] + A['crowd']:
        vis(g['root'], True)
    set_on(A['df_parts'], True); set_on(A['belt_parts'], True); set_on(A['luggage'], True)
    set_on(A['tower_parts'], True); set_on(A['horns'], True); vis(A['tower_lamp'], True)
    vis(A['bus_obj'], True); set_on(A['bus_obj_data']['trailer'].children, True)
    for pp in A['bus_obj_data']['passengers']:
        vis(pp['root'], True)
    vis(X['walker']['root'], True); vis(X['suitcase'], True)
    for p in A['pg']:
        vis(p['root'], True)
        if p['letter'] is not None:
            p['letter'].hide_render = True
    A['bus_obj'].location = P('A', 3.1, -0.45, 0.0)
    A['bus_obj'].rotation_euler = Euler((0, 0, 0.0))

def _fws(t):
    for b, burst in enumerate(X['fw']):
        age = t - FW_T[b]
        for k, o in enumerate(burst):
            if 0.0 <= age <= 1.55:
                th = k * 2.399963; zz = 1.0 - 2.0 * (k + 0.5) / 20.0; rr = math.sqrt(max(0.0, 1.0 - zz * zz))
                R = 0.4 + 4.4 * ease_out(age / 1.1)
                pos = P('A', FW_C[b][0] + rr * math.cos(th) * R, FW_C[b][1] + rr * math.sin(th) * R * 0.5, FW_C[b][2] + zz * R * 0.85 - 1.3 * age * age)
                o.location = pos; o.hide_render = False
                s = 0.44 * (0.3 + 0.7 * (1.0 - smooth(clamp((age - 0.75) / 0.75)))) * (1.0 + 0.15 * math.sin(t * 30 + k))
                o.scale = (s, s, s)
            else:
                o.hide_render = True

def s24_upd(lt, t, d, u):
    A = H['A']; st = A['styopa']
    _fws(t)
    calm = 1.0 - 0.72 * smooth(clamp((t - 89.3) / 0.9))
    # crowd in front of the terminal
    for i, g in enumerate(A['crowd']):
        x, y = CROWD24[i]
        w = abs(math.sin(t * 8.0 + i * 1.1))
        ph = 0.5 + 0.5 * math.sin(t * 8.0 + i * 1.1)
        place(g, 'A', x, y, 0.0, rotz=0.14 * (i - 2) + 0.06 * math.sin(t * 4 + i), dz=0.11 * calm * w)
        arm(g, 'L', -0.25, 0.24 + calm * (1.25 + 0.5 * ph)); arm(g, 'R', -0.25, 0.24 + calm * (1.25 + 0.5 * (1 - ph)))
        mouth(g, 0.15 + 0.55 * calm * abs(math.sin(t * 9.0 + i * 1.7)))
    # bench grannies wave from the left
    for i, g in enumerate(A['grannies']):
        gx, gy = [(-7.4, 5.0), (-6.45, 5.05), (-5.5, 5.0)][i]
        place(g, 'A', gx, gy, 0.28, rotz=0.45 + 0.08 * i, dz=0.02 * calm * abs(math.sin(t * 8 + i)))
        arm(g, 'L', -0.25, 0.24 + calm * (1.35 + 0.35 * math.sin(t * 8.2 + i))); arm(g, 'R', -0.25, 0.24 + calm * (1.35 + 0.35 * math.sin(t * 8.2 + i + 1.3)))
        mouth(g, 0.15 + 0.5 * calm * abs(math.sin(t * 7.5 + i)))
    # Styopa — the hero of the day, jumping in front of the terminal
    w = abs(math.sin(t * 7.6))
    place(st, 'A', 0.95 - 0.25 * smooth(clamp((t - 89.3) / 0.8)), -0.55, 0.0, rotz=0.12 * math.sin(t * 2.6), dz=0.26 * calm * w + 0.02 * math.sin(t * 2.5))
    arm(st, 'L', -0.3, 0.24 + 1.9 * (0.35 + 0.65 * calm) + 0.15 * math.sin(t * 8)); arm(st, 'R', -0.3, 0.24 + 1.9 * (0.35 + 0.65 * calm) + 0.15 * math.sin(t * 8 + 1.2))
    mouth(st, 0.08 + 0.6 * calm)
    # walker by the izba + suitcase, waving
    wk = X['walker']; sk = X['suitcase']
    place(wk, 'A', -7.9, 2.1, 0.0, rotz=0.35, dz=0.05 * calm * abs(math.sin(t * 8.3)))
    arm(wk, 'R', -0.3, 0.24 + 1.9 + 0.2 * math.sin(t * 9.0)); arm(wk, 'L', 0.05, 0.26); mouth(wk, 0.15 + 0.4 * calm * abs(math.sin(t * 8)))
    sk.location = P('A', -8.6, 2.35, 0.12); sk.rotation_euler = Euler((0, 0, 0.3))
    # passengers wave from the bus
    for i, pp in enumerate(A['bus_obj_data']['passengers']):
        ph = abs(math.sin(t * 9.0 + i * 1.7))
        pp['armL'].rotation_euler = Euler((-0.25, -(0.24 + 1.3 * (0.3 + 0.7 * calm) + 0.35 * ph), 0))
        pp['armR'].rotation_euler = Euler((-0.25, (0.24 + 1.3 * (0.3 + 0.7 * calm) + 0.35 * (1 - ph)), 0))
        mouth(pp, 0.1 + 0.55 * calm * ph)
    # luggage keeps looping on the belt
    bx0, bx1, by = A['belt_x0'], A['belt_x1'], A['belt_y']
    for k, lr in enumerate(A['luggage']):
        lr.scale = (1, 1, 1)
        lr.location = P('A', wrap(bx0 + 0.5 * (t - 81.35) + k * 0.85, bx0, bx1), by, 1.26 + 0.03 * abs(math.sin(t * 7 + k)))
        lr.rotation_euler = Euler((0, 0.06 * math.sin(t * 6 + k), 0.1 * math.sin(t * 3 + k)))
    # pigeons circle over the dovecote
    for i, p in enumerate(A['pg']):
        c = (1.6, 8.2, 7.4 + 0.5 * (i % 3))
        pg_fly(p, t, c, 5.2 + 0.45 * i, 3.4 + 0.25 * i, 0, w=1.45 - 0.05 * i, ph=i * 1.1, bank=0.3, amp=0.92, f=15.0, bob=0.4)
    # tower horn blasts now and then
    for k, o in enumerate(X['waves']):
        age = wrap(t - 85.9, 0.0, 1.35)
        q = age / 1.0 - k * 0.24
        on = 0.0 <= q <= 1.0
        vis(o, on)
        if on:
            r = 0.28 + 0.85 * q
            o.scale = (r, r, 0.55); o.location = P('A', -9.2 + 1.2 + 2.6 * q, 17.8, 9.75 + 0.35 * q)
    A['t_lights'][0].data.energy = 300; A['t_lights'][1].data.energy = 300

shot('s24_hooray_airport', 'A', 85.24, 91.15,
     P('A', 1.0, -14.2, 3.5), P('A', -0.3, 6.8, 3.85), P('A', 0.7, -11.0, 3.35), P('A', -0.3, 6.8, 4.1),
     lens=23, lens1=24.5, mood='night', snow={'count': 0.55, 'wind': (1.2, 0.25), 'fall': 1.1, 'streak': 0.1},
     enter=s24_enter, upd=s24_upd)

# ---- S25 (91.15–93.30) But the first flight is cancelled
def s25_enter():
    A_base(cast=False, term=True)
    term_full(2)
    A = H['A']
    vis(A['styopa']['root'], True)
    vis(X['walker']['root'], True); vis(X['suitcase'], True)
    set_on(X['cancel_sign']['root'], False)
    for p in A['pg']:
        vis(p['root'], False)

def s25_upd(lt, t, d, u):
    A = H['A']; st = A['styopa']; w = X['walker']; sk = X['suitcase']; cs = X['cancel_sign']['root']
    A['t_lights'][0].data.energy = 130; A['t_lights'][1].data.energy = 130
    k = clamp((t - 92.02) / 0.5)
    on = k > 0
    vis(cs, on)
    if on:
        if k < 1.0:
            f = ease_back(k, 2.0)
        else:
            dt = t - 92.52
            f = 1.0 + 0.06 * math.exp(-3.5 * dt) * math.cos(18.0 * dt)
        cs.scale = (f, f, f)
        cs.location = P('A', 3.0, 2.5, 2.05 + 0.55 * (1 - ease_out(k)) + 0.03 * math.sin(t * 3.0) * smooth(clamp((t - 92.5) / 0.3)))
    react = smooth(clamp((t - 92.12) / 0.3))
    place(st, 'A', 0.35, 1.05, 0.0, rotz=0.3, lx=-0.18 * react, dz=0.02 * math.sin(t * 2.6))
    arm(st, 'L', -0.2, 0.24 + 0.45 * react); arm(st, 'R', -0.2, 0.24 + 0.45 * react)
    mouth(st, 0.1 + 0.35 * react)
    place(w, 'A', 6.0, 1.45, 0.0, rotz=-0.35, lx=-0.15 * react, dz=0.015 * math.sin(t * 2.2))
    arm(w, 'R', -2.1 * react, 0.24 + 0.25 * react); arm(w, 'L', 0.05, 0.26)
    mouth(w, 0.1 + 0.35 * react)
    sk.location = P('A', 6.75, 1.6, 0.12); sk.rotation_euler = Euler((0, 0, 0.3))

shot('s25_flight_cancelled', 'A', 91.15, 93.30,
     P('A', 1.5, -6.9, 2.1), P('A', 2.2, 2.5, 2.62), P('A', 1.8, -5.5, 2.2), P('A', 2.2, 2.5, 2.72),
     lens=27, lens1=29, mood='dawn', snow={'count': 0.4, 'wind': (0.5, 0.15), 'fall': 0.8},
     enter=s25_enter, upd=s25_upd)

# ---- S26 (93.30–95.65) The pigeons have flown south. Until spring.
def s26_enter():
    A_base(cast=False, term=True)
    term_full(2)
    A = H['A']
    vis(A['styopa']['root'], True)
    set_on(X['cancel_sign']['root'], True)
    set_on(A['t_lights'], True)
    A['t_lights'][0].data.energy = 200; A['t_lights'][1].data.energy = 200
    X['cancel_sign']['root'].scale = (1, 1, 1); X['cancel_sign']['root'].location = P('A', 3.0, 2.5, 2.05)
    for p in A['pg']:
        vis(p['root'], True)
        if p['letter'] is not None:
            p['letter'].hide_render = True

def s26_upd(lt, t, d, u):
    A = H['A']; st = A['styopa']
    # pigeons fly away over the roof into the dawn sky, to the south
    for i, p in enumerate(A['pg']):
        base = Vector(P('A', 2.2 + (i - 3) * 0.42, 5.7 + (i % 3) * 0.4, 7.0 + (i % 2) * 0.35))
        k = t - 92.95
        v = Vector((0.42, 1.0, 0.62)).normalized() * (1.55 + 0.09 * i)
        pos = base + v * (0.2 + k) + Vector((0.5 * math.sin(k * 1.7 + i), 0.4 * math.sin(k * 1.3 + i * 2.0), 0.35 * math.sin(k * 2.1 + i * 1.3)))
        pg_place(p, pos, pg_head(v.x, v.y), pitch=-0.25, bank=0.22, phase=15.5 * t + i * 1.2, amp=0.95)
    # Styopa in front of the terminal, waving after them
    place(st, 'A', 0.3, 1.35, 0.0, rotz=0.45 + 0.1 * math.sin(t * 1.8), lx=-0.22, dz=0.015 * math.sin(t * 2.4))
    arm(st, 'R', -0.25, 0.24 + 2.35 + 0.28 * math.sin(t * 8.2)); arm(st, 'L', 0.05, 0.26)
    mouth(st, 0.08 + 0.15 * smooth(clamp(lt / 0.6)))
    for k, o in enumerate(X['waves']):
        vis(o, False)

shot('s26_until_spring', 'A', 93.30, 95.65,
     P('A', -0.9, -7.4, 2.15), P('A', 3.2, 8.6, 6.0), P('A', -0.3, -6.0, 2.3), P('A', 3.3, 10.2, 7.2),
     lens=24, lens1=23.5, mood='dawn', snow={'count': 0.38, 'wind': (0.5, 0.15), 'fall': 0.8},
     enter=s26_enter, upd=s26_upd)

# ================================================================== frame application
_LAST = {'shot': None}

def prepare(shot_):
    BASES.reset()
    objs = {k: list(COL[k].all_objects) for k in 'ABDE'}
    for k in 'ABDE':
        COL[k].hide_render = (k != shot_['set'])
        for o in objs[k]:
            o.hide_render = False
    for c in X.get('caps', []):
        c.hide_render = True
    for o in X.get('extra_poles', []):
        pass
    if shot_['set'] == 'A':
        pass
    # default hidden extras (hangers etc.)
    for n in X.get('always_hidden', []):
        o = bpy.data.objects.get(n)
        if o:
            o.hide_render = True
    if shot_['enter']:
        shot_['enter']()

def shot_at(t):
    for s in SHOTS:
        if s['t0'] <= t < s['t1']:
            return s
    return SHOTS[-1]

def apply_frame(idx):
    t = idx / FPS
    s = shot_at(t)
    if s is not _LAST['shot']:
        prepare(s)
        _LAST['shot'] = s
    dur = s['t1'] - s['t0']
    lt = t - s['t0']
    u = clamp(lt / dur)
    if s['cam']:
        pos, aim, lens = s['cam'](lt, t, dur, u)
    else:
        pos, aim, lens = cam_path(s, u)
    set_cam(SC['cam'], pos, aim, lens)
    fx.set_dof(SC['cam'], pos, aim, lens)
    bpy.context.view_layer.update()
    apply_mood(s['mood'])
    if s['upd']:
        s['upd'](lt, t, dur, u)
    sp = s['snow'](lt, t, dur, u) if callable(s['snow']) else s['snow']
    if sp.get('count', 0) > 0.001:
        SC['snow'].update(t, pos, SC['cam'].matrix_world, **sp)
    else:
        SC['snow'].obj.hide_render = True
    return s['name']

def validate():
    _add_cover()
    assert abs(SHOTS[0]['t0']) < 1e-6, SHOTS[0]['t0']
    for a, b in zip(SHOTS, SHOTS[1:]):
        assert abs(a['t1'] - b['t0']) < 1e-6, (a['name'], a['t1'], b['name'], b['t0'])
    assert abs(SHOTS[-1]['t1'] - TOTAL / FPS) < 0.01, (SHOTS[-1]['t1'], TOTAL / FPS)
    return len(SHOTS)

# ================================================================== cover (thumbnail still) — only when V2_COVER=1
def _add_cover():
    import os
    if not os.environ.get('V2_COVER'):
        return
    A = H['A']
    CROWD_C = [(-1.45, 1.45), (-0.55, 1.05), (0.35, 1.40), (1.25, 1.05), (2.15, 1.35), (3.05, 1.10)]
    GRAN_C = [(1.35, -1.55), (2.2, -0.85), (0.75, -0.45)]

    def c_enter():
        A_base(cast=False, term=True)
        term_full(2)
        vis(A['styopa']['root'], True)
        for g in A['grannies'] + A['crowd']:
            vis(g['root'], True)
        set_on(A['df_parts'], True); set_on(A['belt_parts'], True); set_on(A['luggage'], True)
        set_on(A['tower_parts'], True); set_on(A['horns'], True); vis(A['tower_lamp'], True)
        vis(A['flag_root'], True); vis(A['sock_root'], True)
        for p in A['pg']:
            vis(p['root'], True)
            if p['letter'] is not None:
                p['letter'].hide_render = True
        A['t_lights'][0].data.energy = 520; A['t_lights'][1].data.energy = 520

    def c_upd(lt, t, d, u):
        tt = 90.4 + lt
        cam = SC['cam']
        try:
            cam.data.dof.aperture_fstop = float(os.environ.get('V2_COVER_FSTOP', '5.6'))
        except Exception:
            pass
        _fws(tt)
        calm = 1.0
        for i, g in enumerate(A['crowd']):
            x, y = CROWD_C[i]
            w = abs(math.sin(tt * 8.0 + i * 1.1)); ph = 0.5 + 0.5 * math.sin(tt * 8.0 + i * 1.1)
            place(g, 'A', x, y, 0.0, rotz=0.10 * (i - 2.5), dz=0.11 * calm * w)
            arm(g, 'L', -0.25, 0.24 + calm * (1.25 + 0.5 * ph)); arm(g, 'R', -0.25, 0.24 + calm * (1.25 + 0.5 * (1 - ph)))
            mouth(g, 0.35 + 0.45 * calm * abs(math.sin(tt * 9.0 + i * 1.7)))
        for i, g in enumerate(A['grannies']):
            gx, gy = GRAN_C[i]
            place(g, 'A', gx, gy, 0.0, rotz=-0.20 + 0.16 * i, dz=0.03 * calm * abs(math.sin(tt * 8 + i)))
            arm(g, 'L', -0.25, 0.24 + calm * (1.35 + 0.35 * math.sin(tt * 8.2 + i))); arm(g, 'R', -0.25, 0.24 + calm * (1.35 + 0.35 * math.sin(tt * 8.2 + i + 1.3)))
            mouth(g, 0.35 + 0.45 * calm * abs(math.sin(tt * 7.5 + i)))
        st = A['styopa']
        w = abs(math.sin(tt * 7.6))
        place(st, 'A', 5.0, -5.2, 0.0, rotz=-0.18, dz=0.10 * calm * w)
        arm(st, 'L', -0.3, 0.24 + 1.95 + 0.12 * math.sin(tt * 8)); arm(st, 'R', -0.3, 0.24 + 1.95 + 0.12 * math.sin(tt * 8 + 1.2))
        mouth(st, 0.62)
        # pigeons circling over the terminal
        for i, p in enumerate(A['pg']):
            c = (2.9, 7.6, 9.0 + 0.4 * (i % 3))
            pg_fly(p, tt, c, 4.7 + 0.4 * i, 2.5 + 0.22 * i, 2.3 + 0.2 * i, w=1.55 - 0.05 * i, ph=i * 1.15, bank=0.3, amp=0.95, f=15.0, bob=0.4)
        for o in X['waves']:
            vis(o, False)
        # luggage riding the belt
        bx0, bx1, by = A['belt_x0'], A['belt_x1'], A['belt_y']
        for k, lr in enumerate(A['luggage']):
            lr.scale = (1, 1, 1)
            lr.location = P('A', wrap(bx0 + 0.5 * (tt - 81.35) + k * 0.85, bx0, bx1), by, 1.26 + 0.03 * abs(math.sin(tt * 7 + k)))
            lr.rotation_euler = Euler((0, 0.06 * math.sin(tt * 6 + k), 0.1 * math.sin(tt * 3 + k)))

    def c_cam(lt, t, d, u):
        pos = P('A', 4.0, -8.8, 2.2)
        aim = P('A', 4.0, 1.9, 2.0)
        return pos, aim, 20.0

    shot('cover_airport', 'A', 0.0, TOTAL / FPS, P('A', 4.0, -8.8, 2.2), P('A', 4.0, 1.9, 2.0),
         P('A', 4.0, -8.8, 2.2), P('A', 4.0, 1.9, 2.0), lens=20, mood=os.environ.get('V2_COVER_MOOD', 'dusk'),
         snow={'count': 0.30, 'wind': (0.6, 0.15), 'fall': 0.95, 'streak': 0.0},
         enter=c_enter, upd=c_upd, cam=c_cam)
    SHOTS[:] = [SHOTS[-1]]

