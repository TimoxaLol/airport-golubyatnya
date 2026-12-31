"""Characters (matryoshka-style babushkas, Styopa) and pigeons built from primitives."""
import bpy, math
from mathutils import Euler, Vector
from core import add, empty, mat, dot_mat, stripe_mat, sphere_mesh, cyl_mesh, cone_mesh, torus_mesh, box_mesh, plane_mesh

SKIN = '#f7c9a6'
BOOT = '#4a2f22'
FUR = '#f4ead6'

GRANDMAS = [
    # name, coat, scarf(base), mitten, glasses
    ('g_pink',   '#c92f8a', '#e85a8a', '#f7d9e6', True),
    ('g_teal',   '#2f8fa8', '#3f7fd0', '#8fd8e8', False),
    ('g_purple', '#8a3fb8', '#c8324f', '#e8c8f0', True),
    ('g_red',    '#d13a52', '#4f8fd8', '#f7d9d0', False),
    ('g_blue',   '#3f6fc8', '#f08ab0', '#f0c0d8', True),
    ('g_yellow', '#e0a030', '#d05a9a', '#f7e0b0', False),
    ('g_green',  '#3f9a6a', '#f0b030', '#c8f0d0', True),
    ('g_rose',   '#d85a7a', '#8a4fc8', '#f7d0e0', False),
]

def _face(root, coll, r=0.44, hz=1.98, brows='#8a4a2a', want_glasses=False):
    head = add('head', 'sphere', (0, 0, hz), scale=(r, r * 0.95, r), material=mat('skin', SKIN, 0.75, spec=0.25), parent=root, coll=coll)
    parts = {'head': head}
    for sx in (-1, 1):
        add('cheek', 'sphere', (sx * 0.25, -r * 0.86, hz - 0.09), scale=(0.085, 0.03, 0.062), material=mat('cheek', '#f28a9a', 0.8), parent=root, coll=coll)
        add('eye', 'sphere', (sx * 0.15, -r * 0.93, hz + 0.03), scale=(0.058, 0.035, 0.072), material=mat('eye', '#241416', 0.35, spec=0.6), parent=root, coll=coll)
        add('eyehl', 'sphere', (sx * 0.15 + 0.022, -r * 1.0, hz + 0.062), scale=(0.02, 0.012, 0.024), material=mat('white', '#ffffff', 0.4, emit='#ffffff', es=0.2), parent=root, coll=coll)
        add('brow', 'box', (sx * 0.15, -r * 0.93, hz + 0.155), rot=(0, sx * 0.18, 0), scale=(0.11, 0.03, 0.028), material=mat('brow', brows, 0.7), parent=root, coll=coll)
        if want_glasses:
            g = add('glass', 'torus', (sx * 0.15, -r * 0.99, hz + 0.03), rot=(math.pi / 2, 0, 0), scale=(0.105, 0.105, 0.105), material=mat('glass', '#3a2a2a', 0.4, metal=0.5), parent=root, coll=coll)
            g.data = torus_mesh(R=1.0, r=0.17)
    if want_glasses:
        add('bridge', 'box', (0, -r * 0.99, hz + 0.04), scale=(0.09, 0.022, 0.022), material=mat('glass', '#3a2a2a', 0.4, metal=0.5), parent=root, coll=coll)
    add('nose', 'sphere', (0, -r * 0.99, hz - 0.05), scale=(0.045, 0.04, 0.04), material=mat('nose', '#f0b494', 0.75), parent=root, coll=coll)
    mouth = add('mouth', 'sphere', (0, -r * 0.93, hz - 0.14), scale=(0.07, 0.028, 0.03), material=mat('mouth', '#7a2530', 0.6), parent=root, coll=coll)
    parts['mouth'] = mouth
    return parts

def _arm(root, coll, side, sx, sleeve, mitten, r=0.125, L=0.62, sy=0.0):
    """side: name; sx = +1/-1 (x side); pivot at shoulder"""
    piv = empty('arm_' + side, (sx * 0.45, sy, 1.36), parent=root, coll=coll)
    add('sleeve', 'cyl', (0, 0, -L), rot=(math.pi, 0, 0), scale=(r * 1.15, r * 1.15, L), material=sleeve, parent=piv, coll=coll)
    add('shoulder', 'sphere', (0, 0, 0.0), scale=(r * 1.3, r * 1.3, r * 1.2), material=sleeve, parent=piv, coll=coll)
    add('mitten', 'sphere', (0, 0, -L - 0.06), scale=(r * 1.2, r * 1.1, r * 1.25), material=mitten, parent=piv, coll=coll)
    piv.rotation_euler = Euler((0, -sx * 0.22, 0))
    return piv

def make_grandma(name, coll, loc=(0, 0, 0), rotz=0.0, coat='#c92f8a', scarf='#e85a8a', mitten='#f7d9e6',
                 glasses=False, scale=1.0, hair=None):
    root = empty(name, loc, (0, 0, rotz), coll=coll)
    root.scale = (scale, scale, scale)
    cm = mat('coat_' + coat, coat, 0.72)
    # boots
    for sx in (-1, 1):
        add('boot', 'cyl', (sx * 0.17, 0, 0.0), scale=(0.135, 0.15, 0.24), material=mat('boot', BOOT, 0.8), parent=root, coll=coll)
        add('toe', 'sphere', (sx * 0.17, -0.06, 0.11), scale=(0.14, 0.17, 0.11), material=mat('boot', BOOT, 0.8), parent=root, coll=coll)
    # coat: bell skirt + rounded body
    add('skirt', 'cone', (0, 0, 0.17), scale=(0.60, 0.56, 0.95), material=cm, parent=root, coll=coll).data = cone_mesh(r_top=0.82)
    add('torso', 'sphere', (0, 0, 1.03), scale=(0.50, 0.46, 0.62), material=cm, parent=root, coll=coll)
    # patterned hem
    hem_m = dot_mat('hem_' + coat, '#f1e6d2', dot='#b8425a', scale=13.0, r=0.34, rough=0.8)
    add('hem', 'cyl', (0, 0, 0.13), scale=(0.625, 0.585, 0.14), material=hem_m, parent=root, coll=coll)
    # buttons
    for z in (0.62, 0.86, 1.10):
        add('btn', 'sphere', (0, -0.462 - (0.045 if z > 0.9 else 0.0), z), scale=(0.04, 0.025, 0.04), material=mat('btn', '#f7ecd8', 0.5), parent=root, coll=coll)
    # fur collar
    add('collar', 'torus', (0, 0, 1.56), scale=(0.31, 0.31, 0.22), material=mat('fur', FUR, 0.9), parent=root, coll=coll)
    # arms
    am = mat('mitt_' + mitten, mitten, 0.8)
    armR = _arm(root, coll, 'R', -1, cm, am)
    armL = _arm(root, coll, 'L', 1, cm, am)
    # head + face
    f = _face(root, coll, want_glasses=glasses)
    # scarf hood (polka dots) + rim + knot
    sm = dot_mat('scarf_' + scarf, scarf, dot='#fff4f4', scale=6.5, r=0.24)
    add('hood', 'sphere', (0, 0.115, 2.02), scale=(0.475, 0.47, 0.475), material=sm, parent=root, coll=coll)
    add('rim', 'torus', (0, -0.325, 2.01), rot=(math.pi / 2, 0, 0), scale=(0.36, 0.36, 0.42), material=sm, parent=root, coll=coll).data = torus_mesh(R=1.0, r=0.21)
    add('knot1', 'sphere', (0.075, -0.43, 1.645), scale=(0.085, 0.06, 0.075), material=sm, parent=root, coll=coll)
    add('knot2', 'sphere', (-0.075, -0.43, 1.645), scale=(0.085, 0.06, 0.075), material=sm, parent=root, coll=coll)
    return {'root': root, 'armL': armL, 'armR': armR, 'mouth': f['mouth'], 'head': f['head'], 'name': name, 'scale': scale}

def make_styopa(coll, loc=(0, 0, 0), rotz=0.0, scale=1.0):
    root = empty('styopa', loc, (0, 0, rotz), coll=coll)
    root.scale = (scale, scale, scale)
    # felt boots + blue trousers
    for sx in (-1, 1):
        add('boot', 'cyl', (sx * 0.17, 0, 0.0), scale=(0.14, 0.155, 0.26), material=mat('boot_gray', '#8f96a3', 0.85), parent=root, coll=coll)
        add('toe', 'sphere', (sx * 0.17, -0.07, 0.12), scale=(0.145, 0.18, 0.115), material=mat('boot_gray', '#8f96a3', 0.85), parent=root, coll=coll)
        add('leg', 'cyl', (sx * 0.17, 0, 0.24), scale=(0.145, 0.15, 0.95), material=mat('pants', '#2f5cb4', 0.75), parent=root, coll=coll)
    # green jacket
    jm = mat('jacket', '#2f9150', 0.7)
    add('torso', 'cyl', (0, 0, 0.95), scale=(0.44, 0.40, 0.62), material=jm, parent=root, coll=coll)
    add('chest', 'sphere', (0, 0, 1.5), scale=(0.44, 0.40, 0.3), material=jm, parent=root, coll=coll)
    add('zip', 'box', (0, -0.405, 1.22), scale=(0.035, 0.03, 0.62), material=mat('zip', '#d9dde8', 0.4), parent=root, coll=coll)
    add('belt', 'cyl', (0, 0, 0.92), scale=(0.455, 0.415, 0.08), material=mat('belt', '#24512f', 0.7), parent=root, coll=coll)
    # yellow scarf
    ym = mat('yscarf', '#e8b53a', 0.85)
    add('scarf', 'torus', (0, 0, 1.63), scale=(0.31, 0.30, 0.24), material=ym, parent=root, coll=coll)
    add('scarf_end', 'box', (0.2, -0.42, 1.30), rot=(0.1, 0.15, 0), scale=(0.17, 0.07, 0.46), material=ym, parent=root, coll=coll)
    # arms with green sleeves, tan mittens
    armR = _arm(root, coll, 'R', -1, jm, mat('mitt_tan', '#d9a86a', 0.8))
    armL = _arm(root, coll, 'L', 1, jm, mat('mitt_tan', '#d9a86a', 0.8))
    # face
    f = _face(root, coll, brows='#c45a1e', want_glasses=False)
    # freckles
    for sx in (-1, 1):
        for k in range(3):
            add('freckle', 'sphere', (sx * (0.20 + 0.02 * k), -0.40 + 0.012 * k, 1.955 + 0.012 * (k % 2)), scale=(0.016, 0.01, 0.016), material=mat('freckle', '#d98a4a', 0.7), parent=root, coll=coll)
    # orange hair + blue striped beanie + white brim + pom-pom
    add('hair', 'sphere', (0, 0.05, 2.07), scale=(0.45, 0.43, 0.42), material=mat('hair', '#d9652a', 0.7), parent=root, coll=coll)
    add('fringe', 'sphere', (-0.16, -0.34, 2.17), scale=(0.19, 0.11, 0.12), rot=(0, 0, 0.35), material=mat('hair', '#d9652a', 0.7), parent=root, coll=coll)
    add('fringe', 'sphere', (0.18, -0.33, 2.18), scale=(0.17, 0.11, 0.11), rot=(0, 0, -0.35), material=mat('hair', '#d9652a', 0.7), parent=root, coll=coll)
    bm = stripe_mat('beanie', '#3767c8', '#eef2fa', scale=3.2, axis='Z')
    add('beanie', 'sphere', (0, 0.005, 2.24), scale=(0.445, 0.44, 0.36), material=bm, parent=root, coll=coll)
    add('brim', 'torus', (0, 0.005, 2.16), scale=(0.415, 0.415, 0.34), material=mat('brim', '#eef2fa', 0.85), parent=root, coll=coll).data = torus_mesh(R=1.0, r=0.26)
    add('pom', 'sphere', (0, 0.0, 2.57), scale=(0.115, 0.115, 0.115), material=mat('brim', '#eef2fa', 0.85), parent=root, coll=coll)
    return {'root': root, 'armL': armL, 'armR': armR, 'mouth': f['mouth'], 'head': f['head'], 'name': 'styopa', 'scale': scale}

# ---------------------------------------------------------------- pigeon
PG_COLORS = [('#c9d2e0', '#8f9bb3'), ('#f0f0f5', '#c8cede'), ('#a58a72', '#7a6250'), ('#7f93b8', '#5a6c90')]

def make_pigeon(name, coll, loc=(0, 0, 0), color=0, scale=1.0, letter=False, rotz=0.0):
    body_c, wing_c = PG_COLORS[color % len(PG_COLORS)]
    root = empty(name, loc, (0, 0, rotz), coll=coll)
    root.scale = (scale, scale, scale)
    bm = mat('pg_body_' + body_c, body_c, 0.75)
    wm = mat('pg_wing_' + wing_c, wing_c, 0.75)
    add('body', 'sphere', (0, 0, 0), scale=(0.13, 0.21, 0.125), material=bm, parent=root, coll=coll)
    add('neck', 'sphere', (0, -0.17, 0.075), scale=(0.085, 0.095, 0.10), material=mat('pg_neck', '#6f8f8a', 0.35, metal=0.3), parent=root, coll=coll)
    add('head', 'sphere', (0, -0.245, 0.135), scale=(0.075, 0.08, 0.075), material=bm, parent=root, coll=coll)
    add('beak', 'cone', (0, -0.315, 0.115), rot=(-math.pi / 2, 0, 0), scale=(0.03, 0.032, 0.085), material=mat('pg_beak', '#f0a030', 0.6), parent=root, coll=coll)
    for sx in (-1, 1):
        add('eye', 'sphere', (sx * 0.055, -0.28, 0.16), scale=(0.016, 0.016, 0.016), material=mat('eye', '#241416', 0.35), parent=root, coll=coll)
    add('tail', 'cone', (0, 0.20, 0.02), rot=(math.pi / 2 - 0.25, 0, 0), scale=(0.11, 0.035, 0.30), material=wm, parent=root, coll=coll)
    wl = empty('wingL', (0.09, 0.0, 0.06), parent=root, coll=coll)
    wr = empty('wingR', (-0.09, 0.0, 0.06), parent=root, coll=coll)
    add('w', 'sphere', (0.19, 0.02, 0), scale=(0.21, 0.13, 0.028), material=wm, parent=wl, coll=coll)
    add('w', 'sphere', (-0.19, 0.02, 0), scale=(0.21, 0.13, 0.028), material=wm, parent=wr, coll=coll)
    wl.rotation_euler = Euler((0, -0.25, 0)); wr.rotation_euler = Euler((0, 0.25, 0))
    let = None
    if letter:
        let = add('letter', 'box', (0, -0.28, 0.10), rot=(0.35, 0, 0), scale=(0.17, 0.03, 0.11), material=mat('paper', '#fff8e8', 0.8, emit='#fff8e8', es=0.15), parent=root, coll=coll)
    return {'root': root, 'wl': wl, 'wr': wr, 'letter': let, 'base': Vector(loc), 'name': name}

def flap(pg, phase, amp=0.9):
    a = amp * math.sin(phase)
    pg['wl'].rotation_euler = Euler((0, -0.25 - a, 0))
    pg['wr'].rotation_euler = Euler((0, 0.25 + a, 0))
