"""v2 characters: Pixar-like babushkas, Styopa and pigeons with real faces, eyes, quilted coats and PBR fabrics."""
import bpy, math
from mathutils import Euler, Vector
from core import (add, empty, mat, tex_mat, skin_mat, dot_mat, stripe_mat, sphere_mesh, cyl_mesh, cone_mesh,
                  torus_mesh, box_mesh, plane_mesh)

SKIN = '#f7c4a0'
SKIN_W = '#f4b494'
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

def _coat_mat(coat):
    return tex_mat('coat_' + coat, 'faux_fur_geometric', scale=2.6, tint=coat, space='object', rough_mul=0.92, nstr=1.0, coat=0.12, spec=0.45)

def _mitt_mat(mitten):
    return tex_mat('mitt_' + mitten, 'knitted_fleece', scale=8.0, tint=mitten, space='object', rough_mul=1.0, nstr=1.0)

def _face(root, coll, r=0.44, hz=1.98, brows='#8a4a2a', want_glasses=False, eye_col='#6a4a2a', eye_k=1.0, skin=SKIN, lip='#c05a64'):
    """Pixar-like face: SSS skin, sclera/iris/pupil/catchlight eyes, lids, soft brows, nose, lips, ears, glasses."""
    sm = skin_mat('skin_' + skin, skin, 0.5, 0.14)
    head = add('head', 'sphere', (0, 0, hz), scale=(r, r * 0.96, r * 1.03), material=sm, parent=root, coll=coll)
    parts = {'head': head}
    # soft cheeks / jaw volume
    for sx in (-1, 1):
        add('cheekpad', 'sphere', (sx * 0.19, -r * 0.74, hz - 0.13), scale=(0.16, 0.13, 0.14), material=sm, parent=root, coll=coll)
    # ears
    for sx in (-1, 1):
        add('ear', 'sphere', (sx * r * 0.97, 0.01, hz - 0.03), scale=(0.05, 0.085, 0.105), material=sm, parent=root, coll=coll)
    # eyes
    ew = 0.082 * eye_k; eh = 0.094 * eye_k
    ex = 0.158; ez = hz + 0.035
    iris_m = mat('iris_' + eye_col, eye_col, 0.12, spec=0.8, coat=0.6)
    pup_m = mat('pupil', '#0a0708', 0.08, spec=0.9, coat=0.8)
    scl_m = mat('sclera', '#f6f1ec', 0.22, spec=0.6, coat=0.3)
    hl_m = mat('eye_hl', '#ffffff', 0.3, emit='#ffffff', es=1.6)
    for sx in (-1, 1):
        x = sx * ex
        add('eye', 'sphere', (x, -r * 0.845, ez), scale=(ew, 0.062, eh), material=scl_m, parent=root, coll=coll)
        add('iris', 'sphere', (x - sx * 0.004, -r * 0.955, ez), scale=(0.043 * eye_k, 0.020, 0.047 * eye_k), material=iris_m, parent=root, coll=coll)
        add('pupil', 'sphere', (x - sx * 0.004, -r * 0.985, ez), scale=(0.024 * eye_k, 0.012, 0.028 * eye_k), material=pup_m, parent=root, coll=coll)
        add('eyehl', 'sphere', (x - sx * 0.004 + 0.016, -r * 1.005, ez + 0.021), scale=(0.011, 0.007, 0.012), material=hl_m, parent=root, coll=coll)
        add('eyehl2', 'sphere', (x - sx * 0.004 - 0.013, -r * 1.0, ez - 0.016), scale=(0.006, 0.004, 0.006), material=hl_m, parent=root, coll=coll)
        # eyelids (upper / lower) hug the eyeball
        add('lid_up', 'sphere', (x, -r * 0.80, ez + eh * 0.78), scale=(ew * 1.12, 0.062, 0.050), material=sm, parent=root, coll=coll)
        add('lid_lo', 'sphere', (x, -r * 0.80, ez - eh * 0.86), scale=(ew * 1.06, 0.058, 0.034), material=sm, parent=root, coll=coll)
        add('lash', 'sphere', (x, -r * 0.925, ez + eh * 0.72), scale=(ew * 1.0, 0.014, 0.012), material=mat('lash', '#3a2218', 0.6), parent=root, coll=coll)
        # soft brow arc (3 blobs)
        bm = mat('brow_' + brows, brows, 0.75)
        for k, (dx, dz, sc) in enumerate([(-0.055, 0.0, 0.052), (0.0, 0.018, 0.058), (0.055, 0.004, 0.05)]):
            add('brow', 'sphere', (x + dx, -r * 0.90 + 0.012 * abs(k - 1), ez + 0.148 + dz), rot=(0, sx * 0.12, 0),
                scale=(sc, 0.026, 0.024), material=bm, parent=root, coll=coll)
        # blush
        add('cheek', 'sphere', (sx * 0.255, -r * 0.845, hz - 0.095), scale=(0.085, 0.022, 0.06), material=mat('cheek', '#f28494', 0.85), parent=root, coll=coll)
        if want_glasses:
            g = add('glass', 'torus', (x, -r * 1.005, ez), rot=(math.pi / 2, 0, 0), scale=(0.112, 0.112, 0.112),
                    material=mat('glass', '#3a2a2a', 0.3, metal=0.6), parent=root, coll=coll)
            g.data = torus_mesh(R=1.0, r=0.15)
            add('temple', 'box', (sx * (ex + 0.125), -r * 0.72, ez + 0.01), rot=(0, 0, sx * 0.55), scale=(0.012, 0.30, 0.016),
                material=mat('glass', '#3a2a2a', 0.3, metal=0.6), parent=root, coll=coll)
    if want_glasses:
        add('bridge', 'box', (0, -r * 1.005, ez + 0.018), scale=(0.085, 0.022, 0.020), material=mat('glass', '#3a2a2a', 0.3, metal=0.6), parent=root, coll=coll)
    # nose (slightly rosy tip)
    add('nose', 'sphere', (0, -r * 0.975, hz - 0.05), scale=(0.062, 0.062, 0.055), material=skin_mat('skin_nose', '#f2ab8c', 0.5, 0.16), parent=root, coll=coll)
    add('nose_tip', 'sphere', (0, -r * 1.02, hz - 0.04), scale=(0.036, 0.034, 0.034), material=skin_mat('skin_nose2', '#f09a84', 0.45, 0.2), parent=root, coll=coll)
    # mouth: dark cavity (scaled by mouth()) + lips as children so they open with it
    mouth = add('mouth', 'sphere', (0, -r * 0.935, hz - 0.158), scale=(0.072, 0.032, 0.03),
                material=mat('mouth', '#3c1016', 0.65), parent=root, coll=coll)
    lm = mat('lip_' + lip, lip, 0.42, spec=0.55, coat=0.25)
    add('lip_up', 'sphere', (-0.50, -0.55, 0.80), rot=(0, 0, -0.22), scale=(0.52, 0.55, 0.48), material=lm, parent=mouth, coll=coll)
    add('lip_up', 'sphere', (0.50, -0.55, 0.80), rot=(0, 0, 0.22), scale=(0.52, 0.55, 0.48), material=lm, parent=mouth, coll=coll)
    add('lip_lo', 'sphere', (0, -0.62, -0.82), scale=(0.92, 0.55, 0.52), material=lm, parent=mouth, coll=coll)
    parts['mouth'] = mouth
    return parts

def _arm(root, coll, side, sx, coat_m, mitten_m, r=0.155, L=0.66, sy=0.0, sh_z=1.36, fur_m=None):
    """Quilted puffer sleeve with cuff, mitten + thumb; pivot at shoulder (keeps v1 rotation convention)."""
    piv = empty('arm_' + side, (sx * 0.45, sy, sh_z), parent=root, coll=coll)
    add('shoulder', 'sphere', (0, 0, 0.0), scale=(r * 1.18, r * 1.14, r * 1.12), material=coat_m, parent=piv, coll=coll)
    add('sleeve1', 'sphere', (0, 0, -L * 0.20), scale=(r * 1.08, r * 1.04, L * 0.32), material=coat_m, parent=piv, coll=coll)
    add('sleeve2', 'sphere', (0, 0, -L * 0.52), scale=(r * 0.98, r * 0.96, L * 0.32), material=coat_m, parent=piv, coll=coll)
    add('sleeve3', 'sphere', (0, 0, -L * 0.80), scale=(r * 0.88, r * 0.86, L * 0.24), material=coat_m, parent=piv, coll=coll)
    cuff = add('cuff', 'torus', (0, 0, -L * 0.96), scale=(r * 0.78, r * 0.78, r * 0.9), material=fur_m or mat('cuff_fur', FUR, 0.92), parent=piv, coll=coll)
    cuff.data = torus_mesh(R=1.0, r=0.34)
    add('mitten', 'sphere', (0, -0.01, -L - 0.085), scale=(r * 0.86, r * 0.80, r * 1.05), material=mitten_m, parent=piv, coll=coll)
    add('thumb', 'sphere', (-sx * r * 0.62, -0.055, -L - 0.055), rot=(0, sx * 0.5, 0), scale=(r * 0.34, r * 0.36, r * 0.58), material=mitten_m, parent=piv, coll=coll)
    piv.rotation_euler = Euler((0, -sx * 0.22, 0))
    return piv

def _boot(root, coll, sx, mat_boot, mat_sole):
    add('boot', 'cyl', (sx * 0.17, 0.0, 0.02), scale=(0.145, 0.155, 0.30), material=mat_boot, parent=root, coll=coll)
    add('boot_toe', 'sphere', (sx * 0.17, -0.075, 0.115), scale=(0.15, 0.185, 0.115), material=mat_boot, parent=root, coll=coll)
    add('boot_sole', 'box', (sx * 0.17, -0.045, 0.03), scale=(0.30, 0.38, 0.06), material=mat_sole, parent=root, coll=coll)
    add('boot_cuff', 'torus', (sx * 0.17, 0.0, 0.30), scale=(0.145, 0.155, 0.12), material=mat_boot, parent=root, coll=coll).data = torus_mesh(R=1.0, r=0.22)

def make_grandma(name, coll, loc=(0, 0, 0), rotz=0.0, coat='#c92f8a', scarf='#e85a8a', mitten='#f7d9e6',
                 glasses=False, scale=1.0, hair=None):
    root = empty(name, loc, (0, 0, rotz), coll=coll)
    root.scale = (scale, scale, scale)
    cm = _coat_mat(coat)
    fur_m = mat('fur_collar', FUR, 0.95, bump=(48, 0.9), spec=0.2)
    boot_m = tex_mat('boot_felt', 'wool_boucle', scale=6.0, tint='#6a4632', space='object', rough_mul=1.0, nstr=0.8, value=1.5)
    sole_m = mat('sole', '#1f1612', 0.85)
    for sx in (-1, 1):
        _boot(root, coll, sx, boot_m, sole_m)
    # quilted puffer coat: stacked puffs + flared skirt
    add('skirt', 'cone', (0, 0, 0.20), scale=(0.635, 0.585, 0.56), material=cm, parent=root, coll=coll).data = cone_mesh(r_top=0.86)
    for (z, rx, ry, rz) in [(0.50, 0.565, 0.525, 0.25), (0.76, 0.575, 0.53, 0.25), (1.02, 0.545, 0.50, 0.24), (1.27, 0.50, 0.455, 0.235), (1.46, 0.45, 0.41, 0.22)]:
        add('puff', 'sphere', (0, 0, z), scale=(rx, ry, rz), material=cm, parent=root, coll=coll)
    # placket + buttons
    add('placket', 'box', (0, -0.505, 0.98), scale=(0.11, 0.045, 0.98), material=tex_mat('placket_' + coat, 'knitted_fleece', scale=8.0, tint='#f4ead6', space='object', rough_mul=1.0, nstr=0.8, value=1.9), parent=root, coll=coll)
    btn_m = mat('btn', '#f7ecd8', 0.35, spec=0.6, coat=0.3)
    for z in (0.58, 0.82, 1.06, 1.28):
        add('btn', 'sphere', (0, -0.545 - (0.02 if z > 0.95 else 0.0), z), scale=(0.045, 0.028, 0.045), material=btn_m, parent=root, coll=coll)
    # patterned hem
    hem_m = dot_mat('hem_' + coat, '#f1e6d2', dot='#b8425a', scale=13.0, r=0.34, rough=0.8)
    add('hem', 'cyl', (0, 0, 0.14), scale=(0.655, 0.60, 0.17), material=hem_m, parent=root, coll=coll)
    # fur collar
    col = add('collar', 'torus', (0, 0, 1.585), scale=(0.35, 0.34, 0.30), material=fur_m, parent=root, coll=coll)
    col.data = torus_mesh(R=1.0, r=0.34)
    # arms
    mm = _mitt_mat(mitten)
    armR = _arm(root, coll, 'R', -1, cm, mm, sy=0.0, sh_z=1.36, fur_m=fur_m)
    armL = _arm(root, coll, 'L', 1, cm, mm, sy=0.0, sh_z=1.36, fur_m=fur_m)
    # head + face
    f = _face(root, coll, want_glasses=glasses)
    # neck hidden under scarf
    add('neck', 'cyl', (0, 0.0, 1.58), scale=(0.16, 0.16, 0.22), material=skin_mat('skin_' + SKIN, SKIN, 0.5, 0.14), parent=root, coll=coll)
    # headscarf hood (polka dots) + rolled rim + knot + tails
    sm = dot_mat('scarf_' + scarf, scarf, dot='#fff4f4', scale=6.5, r=0.24)
    add('hood', 'sphere', (0, 0.125, 2.03), scale=(0.505, 0.485, 0.50), material=sm, parent=root, coll=coll)
    rim = add('rim', 'torus', (0, -0.335, 2.01), rot=(math.pi / 2, 0, 0), scale=(0.385, 0.385, 0.44), material=sm, parent=root, coll=coll)
    rim.data = torus_mesh(R=1.0, r=0.20)
    add('knot1', 'sphere', (0.085, -0.44, 1.645), rot=(0, 0, 0.5), scale=(0.10, 0.065, 0.085), material=sm, parent=root, coll=coll)
    add('knot2', 'sphere', (-0.085, -0.44, 1.645), rot=(0, 0, -0.5), scale=(0.10, 0.065, 0.085), material=sm, parent=root, coll=coll)
    add('tail1', 'sphere', (0.13, -0.46, 1.52), rot=(0, 0.25, 0), scale=(0.075, 0.05, 0.14), material=sm, parent=root, coll=coll)
    return {'root': root, 'armL': armL, 'armR': armR, 'mouth': f['mouth'], 'head': f['head'], 'name': name, 'scale': scale}

def make_styopa(coll, loc=(0, 0, 0), rotz=0.0, scale=1.0):
    root = empty('styopa', loc, (0, 0, rotz), coll=coll)
    root.scale = (scale, scale, scale)
    boot_m = tex_mat('boot_gray', 'wool_boucle', scale=7.0, tint='#8f96a3', space='object', rough_mul=1.0, nstr=0.85)
    pants_m = tex_mat('pants_denim', 'denim_fabric_03', scale=5.0, tint='#4a78d8', space='object', rough_mul=0.95, nstr=0.8, value=1.25)
    sole_m = mat('sole', '#1f1612', 0.85)
    for sx in (-1, 1):
        _boot(root, coll, sx, boot_m, sole_m)
        add('leg', 'cyl', (sx * 0.175, 0, 0.26), scale=(0.155, 0.16, 0.78), material=pants_m, parent=root, coll=coll)
        add('knee', 'sphere', (sx * 0.175, -0.01, 0.66), scale=(0.158, 0.165, 0.17), material=pants_m, parent=root, coll=coll)
    # green quilted jacket
    jm = tex_mat('jacket', 'faux_fur_geometric', scale=2.6, tint='#2f9150', space='object', rough_mul=0.88, nstr=1.0, coat=0.18, spec=0.5)
    for (z, rx, ry, rz) in [(0.98, 0.44, 0.395, 0.22), (1.18, 0.455, 0.41, 0.22), (1.38, 0.44, 0.395, 0.215), (1.55, 0.395, 0.355, 0.20)]:
        add('puff', 'sphere', (0, 0, z), scale=(rx, ry, rz), material=jm, parent=root, coll=coll)
    add('jacket_hem', 'cyl', (0, 0, 0.86), scale=(0.435, 0.39, 0.13), material=mat('belt', '#24512f', 0.6), parent=root, coll=coll)
    add('zip', 'box', (0, -0.42, 1.25), scale=(0.04, 0.035, 0.66), material=mat('zip', '#d9dde8', 0.3, metal=0.8), parent=root, coll=coll)
    add('zip_pull', 'sphere', (0, -0.445, 1.5), scale=(0.03, 0.02, 0.045), material=mat('zip', '#d9dde8', 0.3, metal=0.8), parent=root, coll=coll)
    # yellow knit scarf + hanging tail
    ym = tex_mat('yscarf', 'knitted_fleece', scale=6.0, tint='#e8b53a', space='object', rough_mul=1.0, nstr=0.9, value=1.7)
    add('scarf', 'torus', (0, 0, 1.68), scale=(0.33, 0.32, 0.30), material=ym, parent=root, coll=coll).data = torus_mesh(R=1.0, r=0.30)
    add('scarf_end', 'box', (0.21, -0.43, 1.32), rot=(0.12, 0.16, 0), scale=(0.17, 0.075, 0.46), material=ym, parent=root, coll=coll)
    # arms: green sleeves, tan mittens
    mm = _mitt_mat('#d9a86a')
    armR = _arm(root, coll, 'R', -1, jm, mm, r=0.145, L=0.68, sh_z=1.46)
    armL = _arm(root, coll, 'L', 1, jm, mm, r=0.145, L=0.68, sh_z=1.46)
    # face (bigger child eyes, orange brows, freckles)
    f = _face(root, coll, brows='#c45a1e', want_glasses=False, eye_col='#3f7a9a', eye_k=1.1, skin='#f9cba8', lip='#d06a6a')
    for sx in (-1, 1):
        for k in range(3):
            add('freckle', 'sphere', (sx * (0.17 + 0.038 * k), -0.415 + 0.014 * k, 1.962 + 0.016 * (k % 2)), scale=(0.014, 0.01, 0.014),
                material=mat('freckle', '#c97a44', 0.7), parent=root, coll=coll)
    add('neck', 'cyl', (0, 0.0, 1.66), scale=(0.15, 0.15, 0.20), material=skin_mat('skin_#f9cba8', '#f9cba8', 0.5, 0.14), parent=root, coll=coll)
    # orange hair: cap + fringe locks + side tufts
    hm = tex_mat('hair', 'wool_boucle', scale=6.0, tint='#e0702e', space='object', rough_mul=0.95, nstr=0.8, value=1.9)
    add('hair', 'sphere', (0, 0.06, 2.075), scale=(0.465, 0.45, 0.41), material=hm, parent=root, coll=coll)
    for k, (hx_, hz_, rz_, sc_) in enumerate([(-0.25, 2.14, 0.5, 0.15), (-0.10, 2.20, 0.25, 0.16), (0.07, 2.215, -0.15, 0.16), (0.23, 2.15, -0.5, 0.15), (0.33, 2.06, -0.8, 0.11)]):
        add('fringe', 'sphere', (hx_, -0.365 + 0.02 * abs(k - 2), hz_), rot=(0, 0.2, rz_), scale=(sc_, 0.10, 0.105), material=hm, parent=root, coll=coll)
    for sx in (-1, 1):
        add('tuft', 'sphere', (sx * 0.41, -0.10, 2.02), scale=(0.085, 0.12, 0.15), material=hm, parent=root, coll=coll)
    # blue striped beanie + ribbed white brim + pom-pom
    bm = stripe_mat('beanie', '#3767c8', '#eef2fa', scale=3.4, axis='Z', rough=0.85)
    add('beanie', 'sphere', (0, 0.01, 2.27), scale=(0.455, 0.445, 0.37), material=bm, parent=root, coll=coll)
    brim_m = tex_mat('brim_knit', 'knitted_fleece', scale=9.0, tint='#eef2fa', space='object', rough_mul=1.0, nstr=0.9, value=2.0)
    add('brim', 'torus', (0, 0.01, 2.185), scale=(0.43, 0.425, 0.36), material=brim_m, parent=root, coll=coll).data = torus_mesh(R=1.0, r=0.26)
    pom_m = mat('pom_fur', '#f2f4fa', 0.95, bump=(40, 0.8), spec=0.2)
    add('pom', 'sphere', (0, 0.0, 2.615), scale=(0.125, 0.125, 0.125), material=pom_m, parent=root, coll=coll)
    return {'root': root, 'armL': armL, 'armR': armR, 'mouth': f['mouth'], 'head': f['head'], 'name': 'styopa', 'scale': scale}

# ---------------------------------------------------------------- pigeon
PG_COLORS = [('#c9d2e0', '#8f9bb3'), ('#f0f0f5', '#c8cede'), ('#a58a72', '#7a6250'), ('#7f93b8', '#5a6c90')]

def _feather_mat(name, col, tip=None):
    return tex_mat(name, 'knitted_fleece', scale=11.0, tint=col, space='object', rough_mul=0.85, nstr=0.8, coat=0.1)

def make_pigeon(name, coll, loc=(0, 0, 0), color=0, scale=1.0, letter=False, rotz=0.0):
    body_c, wing_c = PG_COLORS[color % len(PG_COLORS)]
    root = empty(name, loc, (0, 0, rotz), coll=coll)
    root.scale = (scale, scale, scale)
    bm = _feather_mat('pg_body_' + body_c, body_c)
    wm = _feather_mat('pg_wing_' + wing_c, wing_c)
    wt = _feather_mat('pg_tip_' + body_c, body_c)
    add('body', 'sphere', (0, 0, 0), scale=(0.13, 0.21, 0.125), material=bm, parent=root, coll=coll)
    add('breast', 'sphere', (0, -0.10, -0.015), scale=(0.115, 0.135, 0.115), material=bm, parent=root, coll=coll)
    neck_m = mat('pg_neck', '#3f8a74', 0.2, metal=0.6, spec=0.9, coat=0.7)
    add('neck', 'sphere', (0, -0.17, 0.075), scale=(0.088, 0.098, 0.105), material=neck_m, parent=root, coll=coll)
    add('head', 'sphere', (0, -0.245, 0.135), scale=(0.078, 0.082, 0.078), material=bm, parent=root, coll=coll)
    add('beak', 'cone', (0, -0.315, 0.115), rot=(-math.pi / 2, 0, 0), scale=(0.03, 0.032, 0.085), material=mat('pg_beak', '#f0a030', 0.45), parent=root, coll=coll)
    add('cere', 'sphere', (0, -0.305, 0.135), scale=(0.036, 0.030, 0.020), material=mat('pg_cere', '#f4efe8', 0.6), parent=root, coll=coll)
    for sx in (-1, 1):
        add('eye_ring', 'sphere', (sx * 0.056, -0.283, 0.162), scale=(0.022, 0.020, 0.022), material=mat('pg_iris', '#e88a2a', 0.25, spec=0.8), parent=root, coll=coll)
        add('eye', 'sphere', (sx * 0.061, -0.289, 0.163), scale=(0.014, 0.014, 0.014), material=mat('pupil', '#0a0708', 0.08, spec=0.9, coat=0.8), parent=root, coll=coll)
        add('eyehl', 'sphere', (sx * 0.061 + 0.006, -0.299, 0.169), scale=(0.005, 0.004, 0.005), material=mat('eye_hl', '#ffffff', 0.3, emit='#ffffff', es=1.6), parent=root, coll=coll)
    # tail fan: 3 feathers
    add('tail', 'cone', (0, 0.20, 0.02), rot=(math.pi / 2 - 0.22, 0, 0), scale=(0.10, 0.032, 0.30), material=wm, parent=root, coll=coll)
    for sx in (-1, 1):
        add('tail_f', 'cone', (sx * 0.045, 0.19, 0.02), rot=(math.pi / 2 - 0.20, 0, -sx * 0.28), scale=(0.07, 0.028, 0.25), material=wt, parent=root, coll=coll)
    # feet
    for sx in (-1, 1):
        add('foot', 'cyl', (sx * 0.045, -0.01, -0.125), scale=(0.012, 0.012, 0.075), material=mat('pg_foot', '#d86a5a', 0.6), parent=root, coll=coll)
    wl = empty('wingL', (0.09, 0.0, 0.06), parent=root, coll=coll)
    wr = empty('wingR', (-0.09, 0.0, 0.06), parent=root, coll=coll)
    for piv, sgn in ((wl, 1), (wr, -1)):
        add('w_in', 'sphere', (sgn * 0.16, 0.01, 0), scale=(0.17, 0.14, 0.034), material=wm, parent=piv, coll=coll)
        add('w_mid', 'sphere', (sgn * 0.24, 0.06, -0.004), rot=(0, 0, -sgn * 0.22), scale=(0.17, 0.105, 0.03), material=wt, parent=piv, coll=coll)
        add('w_tip', 'sphere', (sgn * 0.31, 0.115, -0.008), rot=(0, 0, -sgn * 0.42), scale=(0.14, 0.075, 0.026), material=wt, parent=piv, coll=coll)
        add('w_cov', 'sphere', (sgn * 0.15, -0.03, 0.012), scale=(0.12, 0.085, 0.03), material=wm, parent=piv, coll=coll)
    wl.rotation_euler = Euler((0, -0.25, 0)); wr.rotation_euler = Euler((0, 0.25, 0))
    let = None
    if letter:
        let = add('letter', 'box', (0, -0.30, 0.10), rot=(0.35, 0, 0), scale=(0.17, 0.03, 0.11),
                  material=mat('paper', '#fff8e8', 0.75, emit='#fff8e8', es=0.12), parent=root, coll=coll)
        add('seal', 'sphere', (0, -0.322, 0.10), rot=(0.35, 0, 0), scale=(0.028, 0.018, 0.028), material=mat('seal', '#c8323a', 0.4), parent=root, coll=coll)
    return {'root': root, 'wl': wl, 'wr': wr, 'letter': let, 'base': Vector(loc), 'name': name}

def flap(pg, phase, amp=0.9):
    a = amp * math.sin(phase)
    pg['wl'].rotation_euler = Euler((0, -0.25 - a, 0))
    pg['wr'].rotation_euler = Euler((0, 0.25 + a, 0))
