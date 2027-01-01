"""Sets and props (all procedural, toy-like stylised look of the reference)."""
import bpy, math, random
from mathutils import Vector, Euler
from core import (TEX_NORM, add, empty, mat, tex_mat, skin_mat, dot_mat, stripe_mat, wood_mat, hx, sphere_mesh, cyl_mesh, cone_mesh,
                  torus_mesh, box_mesh, plane_mesh, prism_mesh, make_grid_mesh, text_obj, set_mat, new_collection)

WOOD = '#c07030'
WOOD_D = '#8a4a1e'
SNOW = tex_mat('snow', 'snow_02', scale=0.85, tint='#fbf9ff', rough=0.75, rough_mul=0.8, nstr=0.2, value=1.85, space='world')
SNOW_PLAIN = tex_mat('snow_plain', 'snow_02', scale=0.9, tint='#ffffff', nstr=0.14, value=1.85, space='world')
WHITE = mat('white_paint', '#f5f1e8', 0.5, coat=0.25)
WARM = mat('warm_bulb', '#ffd27a', 0.4, emit='#ffc266', es=30.0)
WARM_SOFT = mat('warm_win', '#ffd58a', 0.5, emit='#ffbe66', es=6.5)
DARK = mat('dark_hole', '#1a1320', 0.9)
GLASS_DARK = mat('glass_dark', '#2a3550', 0.2)

def PLOG(name, tint, scale=1.3, rotz=0.0, value=1.25, asset='wood_table_worn', nstr=0.8):
    """PBR log/plank material tinted to a colour (world-space box projection, texture normalised so tints stay vivid)."""
    return tex_mat('log_' + name, asset, scale=scale, tint=tint, rough=0.7, rough_mul=0.95, nstr=nstr, space='world', rotz=rotz, value=value,
                   norm=TEX_NORM.get(asset, 1.0))

def _bevel(o, w=0.06, seg=2):
    m = o.modifiers.new('bev', 'BEVEL'); m.width = w; m.segments = seg; m.limit_method = 'ANGLE'
    return o

def point_light(coll, name, loc, energy=80, color='#ffb060', radius=0.35):
    ld = bpy.data.lights.new(name, 'POINT'); ld.energy = energy; ld.color = hx(color)[:3]; ld.shadow_soft_size = radius
    o = bpy.data.objects.new(name, ld); coll.objects.link(o); o.location = loc
    return o

# ------------------------------------------------------------------ fir trees
_FIRS = {}
def fir_mesh(variant=0):
    """Tall narrow fir: 8 jagged drooping green tiers, each crowned by an irregular two-ring snow pillow."""
    if variant in _FIRS:
        return _FIRS[variant]
    rng = random.Random(1000 + variant * 17)
    vs, fs, mi = [], [], []
    def tier_cone(r, h, z, k, seg, snow):
        base = len(vs)
        ring = []
        for s in range(seg):
            a = 2 * math.pi * s / seg + 0.17 * k
            j = rng.random()
            if snow:
                rr = r * (0.80 + 0.26 * j); zz = z + h * 0.24 + 0.10 * (rng.random() - 0.5)
            else:
                rr = r * (0.80 + 0.22 * j); zz = z - 0.16 * rng.random()
            ring.append((math.cos(a) * rr, math.sin(a) * rr, zz))
        if snow:
            # mid ring gives the snow cap a rounded pillow profile
            mid = []
            for s in range(seg):
                a = 2 * math.pi * s / seg + 0.17 * k
                rr = r * (0.40 + 0.16 * rng.random())
                mid.append((math.cos(a) * rr, math.sin(a) * rr, z + h * (0.58 + 0.08 * rng.random())))
            for p in ring: vs.append(p)
            for p in mid: vs.append(p)
            ap = len(vs); vs.append((0, 0, z + h + 0.07))
            for s in range(seg):
                n = (s + 1) % seg
                fs.append((base + s, base + n, base + seg + n, base + seg + s)); mi.append(1)
                fs.append((base + seg + s, base + seg + n, ap)); mi.append(1)
        else:
            for p in ring: vs.append(p)
            ap = len(vs); vs.append((0, 0, z + h * 0.96))
            for s in range(seg):
                n = (s + 1) % seg
                fs.append((base + s, base + n, ap)); mi.append(0)
    # trunk
    base = len(vs)
    for s in range(8):
        a = 2 * math.pi * s / 8
        vs.append((math.cos(a) * 0.13, math.sin(a) * 0.13, -0.1))
        vs.append((math.cos(a) * 0.10, math.sin(a) * 0.10, 0.8))
    for s in range(8):
        n = (s + 1) % 8
        fs.append((base + s * 2, base + n * 2, base + n * 2 + 1, base + s * 2 + 1)); mi.append(2)
    n_t = 8
    for k in range(n_t):
        u = k / (n_t - 1.0)
        r = 1.10 * (1.0 - 0.84 * u) + 0.02
        h = 1.02 - 0.12 * u
        z = 0.10 + k * 0.57
        tier_cone(r, h, z, k, 14, False)
        tier_cone(r * 1.02, h, z + 0.02, k, 14, True)
    me = bpy.data.meshes.new('fir_%d' % variant)
    me.from_pydata(vs, [], fs); me.update()
    pm = tex_mat('fir_green', 'faux_fur_geometric', scale=2.8, tint='#1c6a56', nstr=0.55, rough_mul=1.05, space='world', value=0.42, norm=1.0)
    me.materials.append(pm); me.materials.append(tex_mat('fir_snow', 'snow_02', scale=0.8, tint='#f0f4ff', nstr=0.22, value=1.55, space='world')); me.materials.append(tex_mat('fir_trunk', 'bark_brown_02', scale=2.0, tint='#8a5a3a', nstr=1.0, value=1.6, space='world', norm=TEX_NORM.get('bark_brown_02', 1.0)))
    for p, m in zip(me.polygons, mi):
        p.material_index = m; p.use_smooth = True
    _FIRS[variant] = me
    return me

def add_fir(coll, loc, s=1.0, rotz=0.0, variant=0):
    return add('fir', fir_mesh(variant), loc, rot=(0, 0, rotz), scale=(s, s, s), coll=coll)

def tree_belt(coll, cx, cy, n, xr, yr, smin=0.9, smax=1.8, seed=1, zmin=0.0):
    rng = random.Random(seed)
    for i in range(n):
        x = cx + rng.uniform(-xr, xr); y = cy + rng.uniform(-yr, yr)
        s = rng.uniform(smin, smax)
        add_fir(coll, (x, y, 0.0 + rng.uniform(-0.05, 0.05)), s, rng.uniform(0, 6.28), rng.randint(0, 2))

# ------------------------------------------------------------------ ground
def build_ground(coll, size=700, n=70):
    def fn(x, y):
        return 0.10 * math.sin(x * 0.31) * math.cos(y * 0.27) + 0.05 * math.sin(x * 0.9 + y * 0.7)
    me = make_grid_mesh('ground', n, n, size, fn)
    me.materials.append(SNOW)
    g = bpy.data.objects.new('ground', me); coll.objects.link(g)
    return g

# ------------------------------------------------------------------ izba (log house)
def garland(coll, parent, p0, p1, n, sag=0.25, r=0.06, material=WARM, name='bulb'):
    bulbs = []
    p0 = Vector(p0); p1 = Vector(p1)
    for i in range(n):
        u = i / (n - 1) if n > 1 else 0.5
        p = p0.lerp(p1, u); p.z -= sag * 4 * u * (1 - u)
        b = add(name, 'sphere', p, scale=(r, r, r), material=material, parent=parent, coll=coll)
        bulbs.append(b)
    return bulbs

def icicles(coll, parent, p0, p1, n, r=0.045, h=0.36, seed=3):
    rng = random.Random(seed)
    p0 = Vector(p0); p1 = Vector(p1)
    for i in range(n):
        u = (i + 0.5) / n
        p = p0.lerp(p1, u)
        hh = h * rng.uniform(0.6, 1.35)
        add('icicle', 'cone', (p.x, p.y, p.z), rot=(math.pi, 0, 0), scale=(r * rng.uniform(0.8, 1.2), r, hh),
            material=mat('ice', '#cfe6ff', 0.08, emit='#bfe0ff', es=0.12, spec=0.9, coat=1.0), parent=parent, coll=coll)

def izba(coll, name, loc=(0, 0, 0), rotz=0.0, wall='#3d6cc0', roof=WOOD, W=6.4, D=5.2, wall_h=3.1, roof_h=1.9,
         win_xs=(-1.95, 1.95), door_x=0.0, garland_on=True, icicle_on=True, scale=1.0, seed=1):
    root = empty(name, loc, (0, 0, rotz), coll=coll)
    root.scale = (scale, scale, scale)
    wm = PLOG(wall, wall, scale=1.15, value=1.35, asset='wood_table_worn')
    lr = 0.21; step = 0.36; L = W + 0.55
    rows = int(wall_h / step)
    for i in range(rows):
        z = 0.2 + i * step
        add('log_f', 'cyl', (-L / 2, -D / 2, z), rot=(0, math.pi / 2, 0), scale=(lr, lr, L), material=wm, parent=root, coll=coll)
        add('log_b', 'cyl', (-L / 2, D / 2, z), rot=(0, math.pi / 2, 0), scale=(lr, lr, L), material=wm, parent=root, coll=coll)
        zs = z + (step / 2 if i < rows - 1 else 0)
        if zs < wall_h:
            add('log_l', 'cyl', (-W / 2, D / 2 + 0.2, zs), rot=(math.pi / 2, 0, 0), scale=(lr, lr, D + 0.45), material=wm, parent=root, coll=coll)
            add('log_r', 'cyl', (W / 2, D / 2 + 0.2, zs), rot=(math.pi / 2, 0, 0), scale=(lr, lr, D + 0.45), material=wm, parent=root, coll=coll)
    # gables + roof
    rm = PLOG('roof_' + str(roof), '#d07a36' if roof == WOOD else roof, scale=1.5, value=1.3, asset='wood_plank_wall')
    add('gable_f', prism_mesh(), (0, 0, wall_h), scale=(W, D, roof_h), material=rm, parent=root, coll=coll)
    add('gable_b', prism_mesh(), (0, 0, wall_h), scale=(W, D, roof_h), material=rm, parent=root, coll=coll)
    D2 = D + 1.1; W2 = W + 1.0
    half = D / 2 + 0.55; slen = math.hypot(half, roof_h * (half / (D / 2)))
    ang = math.atan2(roof_h, D / 2)
    for sgn in (-1, 1):
        cy = sgn * (D / 4 + 0.14); cz = wall_h + roof_h / 2 - 0.03
        zoff = 0.0
        add('roof', 'box', (0, cy, cz), rot=((ang if sgn < 0 else -ang), 0, 0), scale=(W2, slen + 0.35, 0.14), material=PLOG('roofwood_top', '#c06a2e', scale=1.7, value=1.3, asset='wood_plank_wall'), parent=root, coll=coll)
        nrm = Vector((0, sgn * math.sin(ang), math.cos(ang)))
        sn = add('snowslab', 'box', (0, cy + nrm.y * 0.2, cz + nrm.z * 0.2), rot=((ang if sgn < 0 else -ang), 0, 0), scale=(W2 + 0.15, slen + 0.55, 0.24), material=SNOW, parent=root, coll=coll)
        _bevel(sn, 0.09, 3)
    add('ridge', 'cyl', (-W2 / 2 - 0.05, 0, wall_h + roof_h + 0.12), rot=(0, math.pi / 2, 0), scale=(0.2, 0.2, W2 + 0.1), material=SNOW, parent=root, coll=coll)
    # chimney
    cx = W * 0.26; cy = D * 0.22; cbase = wall_h + roof_h * 0.55
    add('chimney', 'box', (cx, cy, cbase + 0.75), scale=(0.62, 0.62, 1.7), material=tex_mat('brick', 'red_bricks_04', scale=2.0, nstr=1.0, space='world', value=1.25, norm=TEX_NORM.get('red_bricks_04', 1.0)), parent=root, coll=coll)
    add('chimcap', 'box', (cx, cy, cbase + 1.66), scale=(0.76, 0.76, 0.14), material=tex_mat('brick_d', 'red_bricks_04', scale=2.0, nstr=1.0, space='world', tint='#b07a6a', value=0.9, norm=TEX_NORM.get('red_bricks_04', 1.0)), parent=root, coll=coll)
    _bevel(add('chimsnow', 'box', (cx, cy, cbase + 1.80), scale=(0.8, 0.8, 0.18), material=SNOW, parent=root, coll=coll), 0.08, 3)
    # gable wheel
    wy = -D / 2 - 0.04; wz = wall_h + roof_h * 0.42
    add('wheel', 'torus', (0, wy, wz), rot=(math.pi / 2, 0, 0), scale=(0.42, 0.42, 0.30), material=WHITE, parent=root, coll=coll).data = torus_mesh(R=1.0, r=0.12)
    for k in range(4):
        a = k * math.pi / 4
        add('spoke', 'box', (0, wy - 0.02, wz), rot=(0, a, 0), scale=(0.78, 0.07, 0.075), material=WHITE, parent=root, coll=coll)
    # windows
    y0 = -D / 2 - 0.23
    wins = []
    for wx in win_xs:
        wz = 1.72
        add('win_glass', 'box', (wx, y0 - 0.02, wz), scale=(1.04, 0.05, 1.26), material=WARM_SOFT, parent=root, coll=coll)
        for dx in (-0.6, 0.6):
            add('win_fr', 'box', (wx + dx, y0 - 0.06, wz), scale=(0.14, 0.12, 1.54), material=WHITE, parent=root, coll=coll)
        for dz in (-0.69, 0.69):
            add('win_fr', 'box', (wx, y0 - 0.06, wz + dz), scale=(1.34, 0.12, 0.14), material=WHITE, parent=root, coll=coll)
        add('win_cross_v', 'box', (wx, y0 - 0.05, wz), scale=(0.06, 0.05, 1.26), material=WHITE, parent=root, coll=coll)
        add('win_cross_h', 'box', (wx, y0 - 0.05, wz + 0.08), scale=(1.04, 0.05, 0.055), material=WHITE, parent=root, coll=coll)
        add('win_sill', 'box', (wx, y0 - 0.12, wz - 0.82), scale=(1.62, 0.30, 0.13), material=WHITE, parent=root, coll=coll)
        # carved fan on top
        add('win_fan', 'torus', (wx, y0 - 0.05, wz + 0.86), rot=(math.pi / 2, 0, 0), scale=(0.46, 0.46, 0.2), material=WHITE, parent=root, coll=coll).data = torus_mesh(R=1.0, r=0.16)
        for k in (-1, 0, 1):
            add('win_ray', 'box', (wx + k * 0.24, y0 - 0.07, wz + 0.86 + (0.1 if k == 0 else 0)), rot=(0, k * 0.6, 0), scale=(0.07, 0.06, 0.26), material=WHITE, parent=root, coll=coll)
        # flower pots
        for dx in (-0.28, 0.28):
            add('pot', 'cone', (wx + dx, y0 - 0.16, wz - 0.72), scale=(0.10, 0.10, 0.16), material=mat('pot', '#c85a3a', 0.7), parent=root, coll=coll).data = cone_mesh(r_top=0.75)
            add('plant', 'sphere', (wx + dx, y0 - 0.16, wz - 0.52), scale=(0.11, 0.11, 0.09), material=mat('plant', '#3a8a4a', 0.8), parent=root, coll=coll)
            add('flower', 'sphere', (wx + dx, y0 - 0.21, wz - 0.46), scale=(0.045, 0.045, 0.045), material=mat('flower', '#e83a4a', 0.6), parent=root, coll=coll)
        wins.append(wx)
    # door
    dy = -D / 2 - 0.24
    add('door', 'box', (door_x, dy - 0.02, 1.22), scale=(1.02, 0.08, 1.98), material=PLOG('door', '#9a5a2c', scale=2.2, rotz=math.pi / 2, value=1.35, asset='wood_plank_wall'), parent=root, coll=coll)
    for dx in (-0.58, 0.58):
        add('door_fr', 'box', (door_x + dx, dy - 0.05, 1.26), scale=(0.15, 0.14, 2.22), material=WHITE, parent=root, coll=coll)
    add('door_fr_t', 'box', (door_x, dy - 0.05, 2.30), scale=(1.34, 0.14, 0.16), material=WHITE, parent=root, coll=coll)
    add('door_knob', 'sphere', (door_x + 0.34, dy - 0.09, 1.18), scale=(0.055, 0.05, 0.055), material=mat('brass', '#e0b040', 0.3, metal=0.8), parent=root, coll=coll)
    # steps
    add('step1', 'box', (door_x, dy - 0.45, 0.12), scale=(1.7, 0.7, 0.24), material=SNOW_PLAIN, parent=root, coll=coll)
    # garland + icicles on the front eave
    ey = -D / 2 - 0.62; ez = wall_h - 0.02
    if garland_on:
        garland(coll, root, (-W / 2 - 0.45, ey, ez), (W / 2 + 0.45, ey, ez), 17, sag=0.10, r=0.065)
    if icicle_on:
        icicles(coll, root, (-W / 2 - 0.35, ey + 0.04, ez - 0.1), (W / 2 + 0.35, ey + 0.04, ez - 0.1), 15, seed=seed)
    return {'root': root, 'win_y': dy}

# ------------------------------------------------------------------ dovecote on a pole
def dovecote(coll, name, loc=(0, 0, 0), rotz=0.0, h=4.3, scale=1.0, roof='#3f6fc8', body='#d9a05a'):
    root = empty(name, loc, (0, 0, rotz), coll=coll); root.scale = (scale, scale, scale)
    add('pole', 'cyl', (0, 0, 0), scale=(0.11, 0.11, h), material=tex_mat('polewood', 'bark_brown_02', scale=1.8, tint='#b08050', nstr=1.0, space='world', value=1.6, norm=TEX_NORM.get('bark_brown_02', 1.0)), parent=root, coll=coll)
    add('pole_base', 'cone', (0, 0, 0), scale=(0.28, 0.28, 0.3), material=SNOW, parent=root, coll=coll).data = cone_mesh(r_top=0.6)
    z0 = h - 0.15
    add('chamber', 'box', (0, 0, z0 + 0.48), scale=(1.25, 1.05, 0.96), material=tex_mat('dove_body_' + body, 'plank_flooring_02', scale=2.2, tint=body, nstr=1.0, space='world', value=1.15, norm=TEX_NORM.get('plank_flooring_02', 1.0)), parent=root, coll=coll)
    add('cfloor', 'box', (0, 0, z0 - 0.02), scale=(1.55, 1.35, 0.12), material=mat('roof_' + roof, roof, 0.6), parent=root, coll=coll)
    # gable roof
    add('droof', prism_mesh(), (0, 0, z0 + 0.94), scale=(1.55, 1.45, 0.62), material=mat('roof_' + roof, roof, 0.6), parent=root, coll=coll)
    _bevel(add('dsnow', 'box', (0, -0.42, z0 + 1.30), rot=(0.72, 0, 0), scale=(1.65, 0.95, 0.16), material=SNOW, parent=root, coll=coll), 0.06, 2)
    _bevel(add('dsnow', 'box', (0, 0.42, z0 + 1.30), rot=(-0.72, 0, 0), scale=(1.65, 0.95, 0.16), material=SNOW, parent=root, coll=coll), 0.06, 2)
    add('ridge', 'cyl', (-0.86, 0, z0 + 1.56), rot=(0, math.pi / 2, 0), scale=(0.13, 0.13, 1.72), material=SNOW, parent=root, coll=coll)
    # round entry hole + perch
    add('hole', 'cyl', (0, -0.53, z0 + 0.55), rot=(math.pi / 2, 0, 0), scale=(0.21, 0.21, 0.06), material=DARK, parent=root, coll=coll)
    add('hole_ring', 'torus', (0, -0.56, z0 + 0.55), rot=(math.pi / 2, 0, 0), scale=(0.23, 0.23, 0.3), material=WHITE, parent=root, coll=coll).data = torus_mesh(R=1.0, r=0.16)
    add('perch', 'cyl', (-0.4, -0.72, z0 + 0.12), rot=(0, math.pi / 2, 0), scale=(0.05, 0.05, 0.8), material=WHITE, parent=root, coll=coll)
    return {'root': root, 'top': Vector(loc) + Vector((0, 0, (z0 + 1.65) * scale))}

def mini_pole(coll, name, loc=(0, 0, 0), rotz=0.0, h=3.3, roof='#d05050', body='#d9a05a', scale=1.0):
    root = empty(name, loc, (0, 0, rotz), coll=coll); root.scale = (scale, scale, scale)
    add('pole', 'cyl', (0, 0, 0), scale=(0.10, 0.10, h), material=tex_mat('polewood', 'bark_brown_02', scale=1.8, tint='#b08050', nstr=1.0, space='world', value=1.6, norm=TEX_NORM.get('bark_brown_02', 1.0)), parent=root, coll=coll)
    add('pole_base', 'cone', (0, 0, 0), scale=(0.26, 0.26, 0.28), material=SNOW, parent=root, coll=coll).data = cone_mesh(r_top=0.6)
    z0 = h - 0.1
    add('chamber', 'box', (0, 0, z0 + 0.36), scale=(0.92, 0.82, 0.72), material=tex_mat('dove_body_' + body, 'plank_flooring_02', scale=2.2, tint=body, nstr=1.0, space='world', value=1.15, norm=TEX_NORM.get('plank_flooring_02', 1.0)), parent=root, coll=coll)
    add('droof', prism_mesh(), (0, 0, z0 + 0.70), scale=(1.15, 1.1, 0.5), material=mat('roof_' + roof, roof, 0.6), parent=root, coll=coll)
    add('dsnow', 'box', (0, -0.30, z0 + 0.99), rot=(0.69, 0, 0), scale=(1.2, 0.72, 0.13), material=SNOW, parent=root, coll=coll)
    add('dsnow', 'box', (0, 0.30, z0 + 0.99), rot=(-0.69, 0, 0), scale=(1.2, 0.72, 0.13), material=SNOW, parent=root, coll=coll)
    add('hole', 'cyl', (0, -0.42, z0 + 0.42), rot=(math.pi / 2, 0, 0), scale=(0.15, 0.15, 0.05), material=DARK, parent=root, coll=coll)
    return {'root': root, 'top': Vector(loc) + Vector((0, 0, (z0 + 1.1) * scale))}

def bench(coll, loc, rotz=0.0, n=3, seed=5):
    root = empty('bench', loc, (0, 0, rotz), coll=coll)
    bm_ = tex_mat('benchwood', 'wood_table_worn', scale=1.7, tint='#d08a4a', nstr=1.0, space='world', value=1.3, norm=TEX_NORM.get('wood_table_worn', 1.0))
    for i in range(n):
        add('plank', 'box', (0, i * 0.19 - 0.19, 0.78), scale=(3.6, 0.17, 0.07), material=bm_, parent=root, coll=coll)
    for i in range(2):
        add('back', 'box', (0, 0.34, 1.12 + i * 0.22), scale=(3.6, 0.07, 0.17), material=bm_, parent=root, coll=coll)
    for sx in (-1.45, 0, 1.45):
        add('leg', 'box', (sx, 0.05, 0.38), scale=(0.12, 0.62, 0.78), material=bm_, parent=root, coll=coll)
        add('legb', 'box', (sx, 0.40, 1.05), scale=(0.10, 0.10, 0.82), material=bm_, parent=root, coll=coll)
    return root

def fence(coll, parent, p0, p1, n, h=1.15):
    p0 = Vector(p0); p1 = Vector(p1)
    fw = tex_mat('fencewood', 'wood_plank_wall', scale=2.0, tint='#c88850', nstr=1.0, space='world', rotz=math.pi / 2, value=1.35, norm=TEX_NORM.get('wood_plank_wall', 1.0))
    d = (p1 - p0); ang = math.atan2(d.y, d.x)
    add('rail', 'box', ((p0.x + p1.x) / 2, (p0.y + p1.y) / 2, h * 0.62), rot=(0, 0, ang), scale=(d.length, 0.07, 0.12), material=fw, parent=parent, coll=coll)
    for i in range(n):
        u = i / (n - 1)
        p = p0.lerp(p1, u)
        hh = h * (1.0 if i % 2 == 0 else 0.88)
        add('picket', 'box', (p.x, p.y, hh / 2), rot=(0, 0, ang), scale=(0.20, 0.07, hh), material=fw, parent=parent, coll=coll)
        add('psnow', 'cone', (p.x, p.y, hh), rot=(0, 0, ang), scale=(0.13, 0.08, 0.12), material=SNOW, parent=parent, coll=coll)

def sign_board(coll, name, loc, rot=(math.pi / 2, 0, 0), text='', size=0.6, font=None, w=None, h=1.0,
               board_col='#2f5fb8', text_col='#fff6e0', text_emit=3.0, board_emit=0.0, depth=0.08, extrude=0.02, parent=None):
    """Board (box) + extruded text on its front face (-Y after rot X=90)."""
    root = empty(name, loc, rot, parent=parent, coll=coll)
    if w is None:
        w = max(1.0, 0.62 * size * len(text) * 0.72 + 0.6)
    bm_ = mat('board_' + board_col, board_col, 0.55, emit=board_col if board_emit else None, es=board_emit)
    add('board', 'box', (0, 0.01, -depth / 2 - 0.01), scale=(w, h, depth), material=bm_, parent=root, coll=coll)
    add('frame', 'box', (0, 0, -depth - 0.02), scale=(w + 0.14, h + 0.14, 0.05), material=WHITE, parent=root, coll=coll)
    tm = mat('sign_text_' + text_col, text_col, 0.4, emit=text_col, es=text_emit)
    t = text_obj('txt', text, font, size=size, material=tm, coll=coll, loc=(0, 0, 0.03), rot=(0, 0, 0), extrude=extrude, parent=root)
    return {'root': root, 'text': t, 'w': w, 'h': h}

def text3d(coll, name, body, font, loc=(0, 0, 0), size=0.6, material=None, rot=(math.pi / 2, 0, 0), extrude=0.04, parent=None):
    return text_obj(name, body, font, size=size, material=material, coll=coll, loc=loc, rot=rot, extrude=extrude, parent=parent)

# ------------------------------------------------------------------ v2 extra props
def woodpile(coll, loc, rotz=0.0, rows=4, per_row=5, seed=1, parent=None):
    """Neat stack of birch/firewood logs under a snow cap."""
    rng = random.Random(seed)
    root = empty('woodpile', loc, (0, 0, rotz), coll=coll, parent=parent)
    lm = tex_mat('firewood', 'bark_brown_02', scale=3.0, tint='#c89060', nstr=1.0, space='world', value=1.6, norm=TEX_NORM.get('bark_brown_02', 1.0))
    em = tex_mat('firewood_end', 'wood_table_worn', scale=5.0, tint='#f0c890', nstr=0.8, space='world', value=1.4, norm=TEX_NORM.get('wood_table_worn', 1.0))
    for r in range(rows):
        n = per_row - (r % 2)
        for i in range(n):
            x = (i - (n - 1) / 2.0) * 0.24 + rng.uniform(-0.015, 0.015)
            z = 0.13 + r * 0.205
            rr = rng.uniform(0.105, 0.125)
            add('fw_log', 'cyl', (x, 0, z), rot=(math.pi / 2, 0, 0), scale=(rr, rr, 0.62 + rng.uniform(-0.05, 0.05)), material=lm, parent=root, coll=coll)
            add('fw_end', 'cyl', (x, -0.02, z), rot=(math.pi / 2, 0, 0), scale=(rr * 0.86, rr * 0.86, 0.012), material=em, parent=root, coll=coll)
    sn = add('fw_snow', 'box', (0, 0, 0.13 + rows * 0.205 + 0.02), rot=(0, 0, 0.02), scale=(per_row * 0.24 + 0.1, 0.70, 0.16), material=SNOW, parent=root, coll=coll)
    _bevel(sn, 0.07, 3)
    return root

def lantern(coll, loc, h=2.3, energy=0.0, name='lantern', color='#ffb45a'):
    """Wooden post with a warm glowing glass lantern (emissive; optional point light)."""
    root = empty(name, loc, (0, 0, 0), coll=coll)
    pw = tex_mat('polewood', 'bark_brown_02', scale=1.8, tint='#b08050', nstr=1.0, space='world', value=1.6, norm=TEX_NORM.get('bark_brown_02', 1.0))
    add('ln_post', 'cyl', (0, 0, 0), scale=(0.075, 0.075, h), material=pw, parent=root, coll=coll)
    add('ln_base', 'cone', (0, 0, 0), scale=(0.22, 0.22, 0.26), material=SNOW, parent=root, coll=coll).data = cone_mesh(r_top=0.55)
    add('ln_arm', 'box', (0.22, 0, h - 0.12), scale=(0.56, 0.07, 0.07), material=pw, parent=root, coll=coll)
    lx = 0.46; lz = h - 0.46
    gm = mat('lantern_glass', '#ffd890', 0.25, emit=color, es=9.0, coat=0.5)
    add('ln_glass', 'box', (lx, 0, lz), scale=(0.24, 0.24, 0.36), material=gm, parent=root, coll=coll)
    fr = mat('lantern_frame', '#2a2420', 0.5, metal=0.6)
    for dx in (-0.13, 0.13):
        for dy in (-0.13, 0.13):
            add('ln_bar', 'box', (lx + dx, dy, lz), scale=(0.03, 0.03, 0.40), material=fr, parent=root, coll=coll)
    add('ln_top', 'cone', (lx, 0, lz + 0.20), scale=(0.24, 0.24, 0.18), material=fr, parent=root, coll=coll).data = cone_mesh(r_top=0.18)
    add('ln_bot', 'box', (lx, 0, lz - 0.20), scale=(0.32, 0.32, 0.05), material=fr, parent=root, coll=coll)
    add('ln_snow', 'sphere', (lx, 0, lz + 0.35), scale=(0.19, 0.19, 0.08), material=SNOW, parent=root, coll=coll)
    add('ln_hook', 'cyl', (lx, 0, lz + 0.30), scale=(0.012, 0.012, 0.12), material=fr, parent=root, coll=coll)
    if energy > 0:
        point_light(coll, name + '_light', (loc[0] + lx, loc[1], loc[2] + lz), energy=energy, color=color, radius=0.22)
    return root
