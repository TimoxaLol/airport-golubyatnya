"""v2 characters: Pixar-like babushkas, Styopa and pigeons with real faces, eyes, quilted coats and PBR fabrics."""
import bpy, math
from mathutils import Euler, Vector
from core import (add, empty, mat, tex_mat, skin_mat, dot_mat, stripe_mat, hx, sphere_mesh, cyl_mesh, cone_mesh,
                  torus_mesh, box_mesh, plane_mesh)

SKIN = '#fcc3a4'
SKIN_W = '#f4b494'
BOOT = '#4a2f22'
FUR = '#f4ead6'

GRANDMAS = [
    # name, coat, scarf(base), mitten, glasses
    ('g_pink',   '#d43c8e', '#e8508a', '#ffd23a', True),
    ('g_teal',   '#2f93a8', '#3f7fd0', '#ff7a5a', False),
    ('g_purple', '#8a3fb8', '#d0304a', '#ff4f4f', True),
    ('g_red',    '#d63a4e', '#4f8fd8', '#58b6f0', False),
    ('g_blue',   '#4a7fd6', '#f078a8', '#ff8fb0', True),
    ('g_yellow', '#e0a030', '#d05a9a', '#ff6a6a', False),
    ('g_green',  '#359a66', '#f0a830', '#ffd23a', True),
    ('g_rose',   '#d8607e', '#8a4fc8', '#7fc8f8', False),
]

_LATHE = {}
def lathe_mesh(name, profile, seg=22, caps=(True, True)):
    """Surface of revolution around Z from a list of (radius, z) profile points (smooth shaded)."""
    if name in _LATHE:
        return _LATHE[name]
    vs, fs = [], []
    n = len(profile)
    for (r, z) in profile:
        for s in range(seg):
            a = 2 * math.pi * s / seg
            vs.append((math.cos(a) * r, math.sin(a) * r, z))
    for i in range(n - 1):
        for s in range(seg):
            a0 = i * seg + s; a1 = i * seg + (s + 1) % seg
            b0 = (i + 1) * seg + s; b1 = (i + 1) * seg + (s + 1) % seg
            fs.append((a0, a1, b1, b0))
    if caps[0]:
        fs.append(tuple(reversed(range(seg))))
    if caps[1]:
        fs.append(tuple(range((n - 1) * seg, n * seg)))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs)
    for p in me.polygons:
        p.use_smooth = True
    me.update(); _LATHE[name] = me
    return me

def _profile_r(profile, z):
    for i in range(len(profile) - 1):
        (r0, z0), (r1, z1) = profile[i], profile[i + 1]
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return profile[-1][0] if z > profile[-1][1] else profile[0][0]

# Reference A-line babushka coat silhouette (radius, z): flared hem, soft waist, rounded shoulders; total figure height ~2.60
COAT_PROFILE = [(0.428, 0.345), (0.442, 0.40), (0.440, 0.55), (0.425, 0.76), (0.400, 1.00), (0.378, 1.26), (0.362, 1.50),
                (0.352, 1.68), (0.338, 1.80), (0.300, 1.89), (0.230, 1.955), (0.175, 1.99)]

def _coat_mat(coat):
    """Matte felted-wool coat (reference: soft wool cloth with fine weave, no plastic gloss)."""
    return tex_mat('coat_' + coat, 'knitted_fleece', scale=15.0, tint=coat, space='object', rough=0.80, rough_mul=0.95, nstr=0.035, coat=0.04, spec=0.30, value=3.15, norm=0.42, tint_sat=1.15)

def _mitt_mat(mitten):
    return mat('mitt_' + mitten, mitten, 0.72, bump=(60, 0.4), spec=0.25)

# Headscarf hood hugging the head sphere (rho, y): rolled rim on the face, snug shell to the back of the head
HOOD_PROFILE = [(0.205, -0.178), (0.226, -0.204), (0.252, -0.196), (0.276, -0.160), (0.294, -0.105), (0.305, -0.030),
                (0.306, 0.060), (0.292, 0.140), (0.262, 0.205), (0.210, 0.252), (0.130, 0.288), (0.0, 0.298)]

def _face(root, coll, r=0.26, hz=2.28, brows='#8a4a2a', want_glasses=False, eye_col='#4a78c8', eye_k=1.0, skin=SKIN, lip='#c05a64', shadow=True, smile=0, parent=None):
    """Reference doll face: oval head, big layered eyes (sclera -> iris -> pupil -> 2 catchlights, each in front of the previous),
    dark upper lash + outer flick, lilac lid, thin arched brows, soft round blush, small button nose, tiny dark-red mouth,
    optional round glasses."""
    par = parent if parent is not None else root
    sm = skin_mat('skin_' + skin, skin, 0.5, 0.14)
    head = add('head', 'sphere', (0, 0, hz), scale=(r, r * 0.95, r * 1.05), material=sm, parent=par, coll=coll)
    parts = {'head': head}
    for sx in (-1, 1):
        add('ear', 'sphere', (sx * r * 0.96, 0.01, hz - 0.015), scale=(r * 0.11, r * 0.18, r * 0.22), material=sm, parent=par, coll=coll)
    eye_m = mat('eye_dark', '#1a1216', 0.12, spec=0.9, coat=0.7)
    white_m = mat('eye_white', '#fbf8f4', 0.30, spec=0.5)
    iris_m = mat('iris_' + eye_col, eye_col, 0.14, spec=0.9, coat=0.7)
    hl_m = mat('eye_hl', '#ffffff', 0.3, emit='#ffffff', es=2.8)
    lid_m = mat('eyeshadow', '#b596d6', 0.6, spec=0.3)
    k = eye_k * (r / 0.26)
    u = r / 0.26
    ex = r * 0.405; ez = hz + r * 0.005; ey = -r * 0.868
    for sx in (-1, 1):
        x = sx * ex
        add('eye_white', 'sphere', (x, ey, ez), scale=(0.058 * k, 0.030 * k, 0.070 * k), material=white_m, parent=par, coll=coll)
        add('eye_iris', 'sphere', (x - sx * 0.002, ey - 0.012 * k, ez - 0.002), scale=(0.043 * k, 0.030 * k, 0.054 * k), material=iris_m, parent=par, coll=coll)
        add('eye', 'sphere', (x - sx * 0.002, ey - 0.026 * k, ez - 0.003), scale=(0.022 * k, 0.026 * k, 0.031 * k), material=eye_m, parent=par, coll=coll)
        add('eyehl', 'sphere', (x - sx * 0.002 + 0.014 * k, ey - 0.044 * k, ez + 0.019 * k), scale=(0.013 * k, 0.013 * k, 0.016 * k), material=hl_m, parent=par, coll=coll)
        add('eyehl2', 'sphere', (x - sx * 0.002 - 0.012 * k, ey - 0.045 * k, ez - 0.016 * k), scale=(0.007 * k, 0.009 * k, 0.008 * k), material=hl_m, parent=par, coll=coll)
        # upper lash line + small outer flick (in front of the sclera)
        add('lash', 'sphere', (x, ey - 0.008 * k, ez + 0.060 * k), rot=(0, sx * 0.20, 0), scale=(0.060 * k, 0.022 * k, 0.014 * k), material=eye_m, parent=par, coll=coll)
        add('lashw', 'sphere', (x + sx * 0.054 * k, ey - 0.002 * k, ez + 0.066 * k), rot=(0, sx * 0.60, 0), scale=(0.024 * k, 0.018 * k, 0.010 * k), material=eye_m, parent=par, coll=coll)
        if shadow:
            add('lid', 'sphere', (x, -r * 0.895, ez + 0.088 * k), rot=(0, sx * 0.16, 0), scale=(0.044 * k, 0.016 * k, 0.017 * k), material=lid_m, parent=par, coll=coll)
        bm = mat('brow_' + brows, brows, 0.75)
        for kk, (dx, dz, sc) in enumerate([(-0.036, -0.005, 0.030), (0.0, 0.006, 0.033), (0.036, -0.004, 0.028)]):
            add('brow', 'sphere', (x + dx * k, -r * 0.805 + 0.010 * abs(kk - 1), ez + 0.124 * k + dz * u), rot=(0, sx * 0.12, 0),
                scale=(sc * u, 0.012, 0.010), material=bm, parent=par, coll=coll)
        add('cheek', 'sphere', (sx * r * 0.60, -r * 0.640, hz - r * 0.30), scale=(r * 0.235, r * 0.070, r * 0.175), material=mat('cheek', '#f4798a', 0.85), parent=par, coll=coll)
        if want_glasses:
            gm = mat('glasses', '#3a2a2e', 0.35, spec=0.6, coat=0.4)
            lens = add('glens', 'torus', (x, ey - 0.062 * k, ez), rot=(math.pi / 2, 0, 0), scale=(0.078 * k, 0.078 * k, 0.050 * k), material=gm, parent=par, coll=coll)
            lens.data = torus_mesh(R=1.0, r=0.10)
            add('gtemple', 'box', (sx * (ex + 0.076 * k), -r * 0.34, ez + 0.008), rot=(0, 0, sx * 0.46), scale=(0.012, 0.30, 0.012), material=gm, parent=par, coll=coll)
    if want_glasses:
        gm = mat('glasses', '#3a2a2e', 0.35, spec=0.6, coat=0.4)
        add('gbridge', 'box', (0, ey - 0.062 * k, ez + 0.012), scale=(0.072, 0.014, 0.014), material=gm, parent=par, coll=coll)
    add('nose', 'sphere', (0, -r * 0.925, hz - r * 0.295), scale=(r * 0.115, r * 0.100, r * 0.095), material=skin_mat('skin_nose', '#f2a58c', 0.5, 0.16), parent=par, coll=coll)
    my = -r * 0.755; mz = hz - r * 0.50
    if smile == 1:
        # big open happy smile: dark mouth, upper teeth strip, tongue
        mouth = add('mouth', 'sphere', (0, my - 0.004, mz), scale=(0.070 * u, 0.026, 0.056 * u), material=mat('mouth_open', '#6e1622', 0.45), parent=par, coll=coll)
        add('teeth', 'sphere', (0, my - 0.021 * u, mz + 0.026 * u), scale=(0.050 * u, 0.012, 0.013), material=mat('teeth', '#fffaf2', 0.35), parent=par, coll=coll)
        add('tongue', 'sphere', (0, my - 0.019 * u, mz - 0.030 * u), scale=(0.032 * u, 0.012, 0.016), material=mat('tongue', '#e8637a', 0.5), parent=par, coll=coll)
    elif smile == 2:
        # gentle closed smile: wide thin dark line with slightly raised corners
        mouth = add('mouth', 'sphere', (0, my, mz), scale=(0.060 * u, 0.020, 0.013), material=mat('mouth', '#a02a36', 0.45), parent=par, coll=coll)
        for sx in (-1, 1):
            add('smile_c', 'sphere', (sx * 0.058 * u, my + 0.004, mz + 0.012), scale=(0.018 * u, 0.016, 0.012), material=mat('mouth', '#a02a36', 0.45), parent=par, coll=coll)
    else:
        mouth = add('mouth', 'sphere', (0, my, mz), scale=(0.042 * u, 0.022, 0.028 * u), material=mat('mouth', '#8a1c28', 0.5), parent=par, coll=coll)
    parts['mouth'] = mouth
    return parts

def _arm(root, coll, side, sx, coat_m, mitten_m, r=0.090, L1=0.40, L2=0.33, sy=0.0, sh_z=1.80, fur_m=None, cuff_m=None, bend=-1.05, yaw=0.62, px=0.305, m_off=0.105, m_k=1.48):
    """Two-segment coat sleeve (shoulder pivot + bent elbow pivot), fur cuff, chunky mitten + thumb."""
    piv = empty('arm_' + side, (sx * px, sy, sh_z), parent=root, coll=coll)
    add('shoulder', 'sphere', (0, 0, 0.0), scale=(r * 1.24, r * 1.18, r * 1.20), material=coat_m, parent=piv, coll=coll)
    add('sleeve1', 'sphere', (0, 0, -L1 * 0.34), scale=(r * 1.08, r * 1.04, L1 * 0.56), material=coat_m, parent=piv, coll=coll)
    add('elbow', 'sphere', (0, 0, -L1), scale=(r * 1.02, r * 0.98, r * 1.08), material=coat_m, parent=piv, coll=coll)
    fore = empty('fore_' + side, (0, 0, -L1), parent=piv, coll=coll)
    add('sleeve2', 'sphere', (0, 0, -L2 * 0.42), scale=(r * 0.98, r * 0.94, L2 * 0.58), material=coat_m, parent=fore, coll=coll)
    cuff = add('cuff', 'torus', (0, 0, -L2 * 0.90), scale=(r * 1.06, r * 1.06, r * 1.00), material=cuff_m or fur_m or mat('cuff_fur', FUR, 0.95, bump=(48, 0.9), spec=0.2), parent=fore, coll=coll)
    cuff.data = torus_mesh(R=1.0, r=0.42)
    add('mitten', 'sphere', (0, -0.010, -L2 - m_off), scale=(r * m_k, r * m_k * 0.84, r * m_k * 1.05), material=mitten_m, parent=fore, coll=coll)
    add('thumb', 'sphere', (-sx * r * 0.40, -r * 0.98 * m_k / 1.48, -L2 - m_off * 0.48), rot=(0, sx * 0.45, 0), scale=(r * 0.50 * m_k / 1.48, r * 0.52 * m_k / 1.48, r * 0.80 * m_k / 1.48), material=mitten_m, parent=fore, coll=coll)
    fore.rotation_euler = Euler((bend, sx * yaw, 0.0))
    piv.rotation_euler = Euler((0, -sx * 0.24, 0))
    return piv, fore

def _boot(root, coll, sx, mat_boot, mat_sole, x=0.15, h=0.34, r=0.105):
    add('boot', 'cyl', (sx * x, 0.0, 0.02), scale=(r, r * 1.06, h), material=mat_boot, parent=root, coll=coll)
    add('boot_toe', 'sphere', (sx * x, -0.055, 0.085), scale=(r * 1.04, r * 1.42, 0.088), material=mat_boot, parent=root, coll=coll)
    add('boot_sole', 'box', (sx * x, -0.025, 0.024), scale=(r * 1.96, r * 2.7, 0.045), material=mat_sole, parent=root, coll=coll)

def make_grandma(name, coll, loc=(0, 0, 0), rotz=0.0, coat='#c92f8a', scarf='#e85a8a', mitten='#f7d9e6',
                 glasses=False, scale=1.0, hair='#f3e2c2', smile=0, brow='#8a4a2a', eye_col='#4a78c8', eye_k=1.0):
    """Reference-faithful babushka (height 2.60, head ~22%): slim A-line matte felt coat, narrow folk ornament band with white
    fluffy fur hem, white fur collar, pearl buttons, vivid knit mittens, felt valenki, oval doll face and a snug polka-dot
    headscarf with bow under the chin."""
    root = empty(name, loc, (0, 0, rotz), coll=coll)
    root.scale = (scale, scale, scale)
    cm = _coat_mat(coat)
    fur_m = mat('fur_collar', FUR, 0.95, bump=(48, 0.9), spec=0.2)
    boot_m = mat('boot_felt', '#5c3a26', 0.82, bump=(34, 0.7), spec=0.28)
    sole_m = mat('sole', '#2a1a14', 0.85)
    leg_m = mat('legs', '#3a2a2c', 0.85)
    for sx in (-1, 1):
        _boot(root, coll, sx, boot_m, sole_m, x=0.158, h=0.385, r=0.112)
        add('leg', 'cyl', (sx * 0.150, 0.0, 0.34), scale=(0.090, 0.095, 0.24), material=leg_m, parent=root, coll=coll)
    # A-line coat
    add('coat', lathe_mesh('coat_body', COAT_PROFILE), (0, 0, 0), scale=(1.0, 0.93, 1.0), material=cm, parent=root, coll=coll)
    # narrow folk ornament band (z 0.395..0.548): navy strip + three tight dot rows + gold piping
    band_m = mat('band_navy', '#2b3d7e', 0.55, spec=0.4)
    add('hem_band', lathe_mesh('hem_band', [(0.447, 0.440), (0.4535, 0.515), (0.4445, 0.593)], 28), (0, 0, 0), scale=(1.0, 0.93, 1.0), material=band_m, parent=root, coll=coll)
    dot_w = mat('orn_white', '#fff6e2', 0.45, spec=0.5)
    dot_y = mat('orn_gold', '#ffd35a', 0.45, spec=0.5)
    dot_r = mat('orn_red', '#e8504a', 0.45, spec=0.5)
    for k in range(24):
        a = 2 * math.pi * (k + 0.5) / 24
        ca, sa = math.cos(a), math.sin(a) * 0.93
        mat_k = (dot_w, dot_y, dot_r, dot_y)[k % 4]
        add('orn', 'sphere', (ca * 0.4550, sa * 0.4550, 0.515), scale=(0.0145, 0.0145, 0.017), material=mat_k, parent=root, coll=coll)
        add('orn2', 'sphere', (ca * 0.4505, sa * 0.4505, 0.566), scale=(0.0075, 0.0075, 0.009), material=dot_y if k % 2 else dot_w, parent=root, coll=coll)
        add('orn3', 'sphere', (ca * 0.4530, sa * 0.4530, 0.466), scale=(0.0075, 0.0075, 0.009), material=dot_w if k % 2 else dot_r, parent=root, coll=coll)
    for zz in (0.590, 0.443):
        rg = add('orn_line', 'torus', (0, 0, zz), scale=(0.4485, 0.4170, 0.05), material=dot_y, parent=root, coll=coll)
        rg.data = torus_mesh(R=1.0, r=0.08)
    # white fluffy fur hem: roll + scalloped bobbles
    hem_trim = add('hem_trim', 'torus', (0, 0, 0.393), scale=(0.432, 0.402, 0.46), material=fur_m, parent=root, coll=coll)
    hem_trim.data = torus_mesh(R=1.0, r=0.155)
    for k in range(22):
        a = 2 * math.pi * (k + 0.5) / 22
        add('hem_bob', 'sphere', (math.cos(a) * 0.458, math.sin(a) * 0.458 * 0.93, 0.331 + 0.010 * (k % 2)), scale=(0.040, 0.040, 0.044), material=fur_m, parent=root, coll=coll)
    # pearly buttons down the front
    btn_m = mat('btn', '#fbf6ea', 0.28, spec=0.7, coat=0.45)
    for z in (0.66, 0.88, 1.10, 1.32, 1.54, 1.74):
        rr = _profile_r(COAT_PROFILE, z) * 0.93
        add('btn', 'sphere', (0, -rr - 0.004, z), scale=(0.027, 0.018, 0.027), material=btn_m, parent=root, coll=coll)
    # white fur collar
    col = add('collar', 'torus', (0, 0, 1.945), scale=(0.262, 0.246, 0.30), material=fur_m, parent=root, coll=coll)
    col.data = torus_mesh(R=1.0, r=0.30)
    # arms (bent elbows, hands resting in front of the waist)
    mm = _mitt_mat(mitten)
    armR, foreR = _arm(root, coll, 'R', -1, cm, mm, r=0.090, L1=0.40, L2=0.33, sy=-0.02, sh_z=1.80, fur_m=fur_m)
    armL, foreL = _arm(root, coll, 'L', 1, cm, mm, r=0.090, L1=0.40, L2=0.33, sy=-0.02, sh_z=1.80, fur_m=fur_m)
    # head + face
    hz = 2.28
    f = _face(root, coll, r=0.26, hz=hz, want_glasses=glasses, eye_k=eye_k * 1.08, eye_col=eye_col, smile=smile, brows=brow)
    add('neck', 'cyl', (0, 0.0, 2.00), scale=(0.10, 0.10, 0.14), material=skin_mat('skin_' + SKIN, SKIN, 0.5, 0.14), parent=root, coll=coll)
    # golden fringe locks peeking under the headscarf
    hm = tex_mat('granny_hair', 'wool_boucle', scale=10.0, tint=hair, space='object', rough_mul=0.95, nstr=0.45, value=1.95)
    for (hx_, hy_, hz_, sc_, rz_) in [(-0.080, -0.198, hz + 0.182, 0.052, 0.42), (0.0, -0.206, hz + 0.196, 0.056, 0.0), (0.082, -0.198, hz + 0.182, 0.052, -0.42)]:
        add('bangs', 'sphere', (hx_, hy_, hz_), rot=(0, 0.22, rz_), scale=(sc_, 0.022, 0.027), material=hm, parent=root, coll=coll)
    # snug polka-dot headscarf: lathe hood hugging the head, chin wrap, bow
    _sc = hx(scarf)
    _mx = max(_sc[0], _sc[1], _sc[2]) or 1.0
    scarf2 = '#%02x%02x%02x' % (int(255 * min(1.0, _sc[0] / _mx)), int(255 * min(1.0, _sc[1] / _mx)), int(255 * min(1.0, _sc[2] / _mx)))
    sm = dot_mat('scarf_' + scarf, scarf2, dot='#fff6ee', scale=15.0, r=0.21)
    add('hood', lathe_mesh('scarf_hood', HOOD_PROFILE, 28, caps=(False, False)), (0, 0, hz + 0.005), rot=(-math.pi / 2, 0, 0), scale=(1.06, 1.0, 1.04), material=sm, parent=root, coll=coll)
    add('chin_wrap', 'sphere', (0, -0.140, hz - 0.238), scale=(0.205, 0.135, 0.090), material=sm, parent=root, coll=coll)
    # scarf bow (loops + knot + hanging tails) at the chin / collar front
    add('bowL', 'sphere', (0.064, -0.300, 1.975), rot=(0, 0.32, 0.62), scale=(0.062, 0.040, 0.046), material=sm, parent=root, coll=coll)
    add('bowR', 'sphere', (-0.064, -0.300, 1.975), rot=(0, -0.32, -0.62), scale=(0.062, 0.040, 0.046), material=sm, parent=root, coll=coll)
    add('knot', 'sphere', (0, -0.322, 1.972), scale=(0.038, 0.034, 0.038), material=sm, parent=root, coll=coll)
    add('tail1', 'sphere', (0.036, -0.306, 1.900), rot=(0, 0.20, 0), scale=(0.036, 0.024, 0.070), material=sm, parent=root, coll=coll)
    add('tail2', 'sphere', (-0.038, -0.304, 1.895), rot=(0, -0.22, 0), scale=(0.034, 0.022, 0.065), material=sm, parent=root, coll=coll)
    add('tail1b', 'sphere', (0.040, -0.300, 1.822), rot=(0, 0.16, 0), scale=(0.030, 0.020, 0.045), material=sm, parent=root, coll=coll)
    add('tail2b', 'sphere', (-0.042, -0.298, 1.816), rot=(0, -0.18, 0), scale=(0.028, 0.020, 0.042), material=sm, parent=root, coll=coll)
    return {'root': root, 'armL': armL, 'armR': armR, 'foreL': foreL, 'foreR': foreR, 'mouth': f['mouth'], 'head': f['head'], 'name': name, 'scale': scale}

def make_styopa(coll, loc=(0, 0, 0), rotz=0.0, scale=1.0):
    """Reference-faithful Styopa (height 2.60, head+beanie ~26%): slim boy, tan valenki, slim blue jeans, bright green
    zip windbreaker with dark green cuffs/hem/pockets and chest badge, orange knit scarf, red hair, green eyes,
    striped teal-white beanie with white fold brim."""
    root = empty('styopa', loc, (0, 0, rotz), coll=coll)
    root.scale = (scale, scale, scale)
    boot_m = tex_mat('boot_tan', 'wool_boucle', scale=8.0, tint='#c9a478', space='object', rough_mul=1.0, nstr=0.7, value=1.75)
    pants_m = tex_mat('pants_denim', 'denim_fabric_03', scale=6.0, tint='#3f6ac8', space='object', rough_mul=0.95, nstr=0.75, value=1.3)
    sole_m = mat('sole', '#3a2a22', 0.85)
    for sx in (-1, 1):
        _boot(root, coll, sx, boot_m, sole_m, x=0.135, h=0.40, r=0.098)
        add('leg', 'cyl', (sx * 0.13, 0, 0.34), scale=(0.088, 0.095, 0.84), material=pants_m, parent=root, coll=coll)
        add('knee', 'sphere', (sx * 0.13, -0.01, 0.78), scale=(0.090, 0.098, 0.14), material=pants_m, parent=root, coll=coll)
        add('hip', 'sphere', (sx * 0.105, 0, 1.16), scale=(0.110, 0.118, 0.12), material=pants_m, parent=root, coll=coll)
    add('pelvis', 'sphere', (0, 0, 1.17), scale=(0.24, 0.18, 0.13), material=pants_m, parent=root, coll=coll)
    # bright green windbreaker (lathe)
    JP = [(0.352, 1.14), (0.360, 1.24), (0.356, 1.40), (0.350, 1.58), (0.358, 1.72), (0.340, 1.82), (0.270, 1.90), (0.175, 1.95)]
    jm = tex_mat('jacket', 'faux_fur_geometric', scale=8.0, tint='#2ea258', space='object', rough=0.55, rough_mul=0.7, nstr=0.16, coat=0.12, spec=0.45, value=1.55)
    add('jacket', lathe_mesh('styopa_jacket', JP), (0, 0, 0), scale=(1.0, 0.88, 1.0), material=jm, parent=root, coll=coll)
    dg = mat('jacket_dg', '#1c6e3c', 0.55, spec=0.4)
    add('jacket_hem', lathe_mesh('styopa_hem', [(0.360, 1.105), (0.364, 1.165)], 24), (0, 0, 0), scale=(1.0, 0.88, 1.0), material=dg, parent=root, coll=coll)
    zmetal = mat('zip', '#d9dde8', 0.28, metal=0.85)
    add('zip', 'box', (0, -0.312, 1.50), scale=(0.024, 0.022, 0.62), material=zmetal, parent=root, coll=coll)
    add('zip_pull', 'sphere', (0, -0.326, 1.80), scale=(0.018, 0.014, 0.028), material=zmetal, parent=root, coll=coll)
    for sx in (-1, 1):
        add('pocket', 'box', (sx * 0.185, -0.288, 1.28), rot=(0.10, 0, sx * -0.55), scale=(0.155, 0.024, 0.032), material=dg, parent=root, coll=coll)
    add('badge', 'box', (0.165, -0.306, 1.72), scale=(0.060, 0.018, 0.048), material=mat('badge', '#f4f6fa', 0.4, spec=0.5), parent=root, coll=coll)
    add('badge2', 'box', (0.165, -0.318, 1.72), scale=(0.028, 0.010, 0.022), material=mat('badge_g', '#2ea258', 0.4), parent=root, coll=coll)
    # orange knit scarf + hanging tail
    ym = tex_mat('yscarf', 'knitted_fleece', scale=8.0, tint='#f09a3a', space='object', rough_mul=1.0, nstr=0.85, value=1.75)
    add('scarf', 'torus', (0, 0, 1.925), scale=(0.228, 0.214, 0.25), material=ym, parent=root, coll=coll).data = torus_mesh(R=1.0, r=0.34)
    add('scarf_end', 'sphere', (0.070, -0.268, 1.700), rot=(0.06, 0.10, 0), scale=(0.058, 0.034, 0.180), material=ym, parent=root, coll=coll)
    add('scarf_end2', 'sphere', (0.082, -0.262, 1.545), rot=(0.06, 0.16, 0), scale=(0.050, 0.030, 0.110), material=ym, parent=root, coll=coll)
    # arms
    mm = _mitt_mat('#f09a3a')
    armR, foreR = _arm(root, coll, 'R', -1, jm, mm, r=0.086, L1=0.34, L2=0.28, sy=-0.01, sh_z=1.80, cuff_m=dg, bend=-0.55, yaw=0.35, px=0.285)
    armL, foreL = _arm(root, coll, 'L', 1, jm, mm, r=0.086, L1=0.34, L2=0.28, sy=-0.01, sh_z=1.80, cuff_m=dg, bend=-0.55, yaw=0.35, px=0.285)
    # head + face
    hz = 2.16
    f = _face(root, coll, r=0.220, hz=hz, brows='#b8501a', want_glasses=False, eye_col='#3f9a6a', eye_k=1.06, skin=SKIN, lip='#d06a6a', shadow=False)
    for sx in (-1, 1):
        for kk in range(3):
            add('freckle', 'sphere', (sx * (0.080 + 0.020 * kk), -0.180 + 0.006 * kk, hz - 0.045 + 0.008 * (kk % 2)), scale=(0.007, 0.005, 0.007),
                material=mat('freckle', '#c97a44', 0.7), parent=root, coll=coll)
    add('neck', 'cyl', (0, 0.0, 1.94), scale=(0.080, 0.080, 0.13), material=skin_mat('skin_#f6b596', SKIN, 0.5, 0.14), parent=root, coll=coll)
    # orange hair: back cap + fringe locks above the brows + side tufts
    hm = tex_mat('hair', 'wool_boucle', scale=8.0, tint='#e0702e', space='object', rough_mul=0.95, nstr=0.8, value=2.0)
    add('hair', 'sphere', (0, 0.045, hz + 0.020), scale=(0.218, 0.212, 0.200), material=hm, parent=root, coll=coll)
    for kk, (hx_, hz_, rz_, sc_) in enumerate([(-0.128, hz + 0.112, 0.55, 0.060), (-0.062, hz + 0.135, 0.28, 0.070), (0.030, hz + 0.140, -0.15, 0.070), (0.112, hz + 0.118, -0.50, 0.064), (0.168, hz + 0.070, -0.85, 0.050)]):
        add('fringe', 'sphere', (hx_, -0.176 + 0.008 * abs(kk - 2), hz_), rot=(0, 0.2, rz_), scale=(sc_, 0.040, 0.044), material=hm, parent=root, coll=coll)
    for sx in (-1, 1):
        add('tuft', 'sphere', (sx * 0.205, -0.020, hz + 0.010), scale=(0.036, 0.058, 0.070), material=hm, parent=root, coll=coll)
    # striped teal/white knit beanie sitting above the brows, white folded brim
    bm = stripe_mat('beanie', '#2f8f9a', '#f2f4fa', scale=3.6, axis='Z', rough=0.85)
    add('beanie', 'sphere', (0, 0.020, hz + 0.255), scale=(0.222, 0.216, 0.170), material=bm, parent=root, coll=coll)
    add('beanie_top', 'sphere', (0, 0.020, hz + 0.375), scale=(0.085, 0.085, 0.060), material=mat('pom', '#f2f4fa', 0.9, bump=(40, 0.8)), parent=root, coll=coll)
    brim_m = tex_mat('brim_knit', 'knitted_fleece', scale=11.0, tint='#f2f4fa', space='object', rough_mul=1.0, nstr=0.9, value=3.2)
    add('brim', 'torus', (0, 0.018, hz + 0.168), scale=(0.213, 0.207, 0.30), material=brim_m, parent=root, coll=coll).data = torus_mesh(R=1.0, r=0.30)
    return {'root': root, 'armL': armL, 'armR': armR, 'foreL': foreL, 'foreR': foreR, 'mouth': f['mouth'], 'head': f['head'], 'name': 'styopa', 'scale': scale}

# ---------------------------------------------------------------- pigeon
PG_COLORS = [('#b9c9ea', '#8fa6d8'), ('#f2f4fb', '#c2cce6'), ('#a8b4d4', '#7a88b0'), ('#8fa8e0', '#6078b8')]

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
        add('eye_ring', 'sphere', (sx * 0.056, -0.283, 0.162), scale=(0.030, 0.026, 0.030), material=mat('pg_iris', '#f0f2f8', 0.25, spec=0.8), parent=root, coll=coll)
        add('eye', 'sphere', (sx * 0.061, -0.289, 0.163), scale=(0.020, 0.018, 0.020), material=mat('pupil', '#0a0708', 0.08, spec=0.9, coat=0.8), parent=root, coll=coll)
        add('eyehl', 'sphere', (sx * 0.061 + 0.008, -0.301, 0.171), scale=(0.008, 0.006, 0.008), material=mat('eye_hl', '#ffffff', 0.3, emit='#ffffff', es=2.2), parent=root, coll=coll)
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

# ---------------------------------------------------------------- seated babushka (ref1 copy: sits on a bench, long draped coat)
SEAT_PROFILE = [(0.410, 0.44), (0.420, 0.56), (0.420, 0.72), (0.410, 0.95), (0.392, 1.15), (0.365, 1.30),
                (0.330, 1.44), (0.285, 1.55), (0.225, 1.63), (0.150, 1.68)]
# puffy headscarf hood: rim hugs the face oval, egg-shaped shell puffs up around the head and back
SEAT_HOOD = [(0.232, -0.170), (0.262, -0.150), (0.300, -0.092), (0.340, -0.015), (0.365, 0.070), (0.378, 0.165),
             (0.360, 0.265), (0.315, 0.350), (0.245, 0.412), (0.140, 0.452), (0.0, 0.472)]

def _seat_r(z):
    return _profile_r(SEAT_PROFILE, z)

def make_grandma_seated(name, coll, loc=(0, 0, 0), rotz=0.0, coat='#2f8a9e', scarf='#f0b040', mitten='#ffd040',
                        glasses=False, scale=0.488, hair='#f3e2c2', smile=2, brow='#8a4a2a', eye_col='#3f78d0', skin='#f9b99b',
                        band='#2b5a86', hood_dot='#fff6ee', head_yaw=0.0, head_tilt=0.0, kx=1.06, lap=False, boots='#6e4436',
                        bow=True, eye_k=1.24, band_dots=('#fff6e2', '#e8504a', '#ffd35a')):
    """Seated granny for the bench scene: draped A-line felt coat, folk ornament band + fluffy fur hem, dark valenki,
    puffy fur ruff, fringe under a polka-dot headscarf tied with a bow, big-eyed oval face on a rotatable head pivot."""
    root = empty(name, loc, (0, 0, rotz), coll=coll)
    root.scale = (scale * kx, scale, scale)
    cm = _coat_mat(coat)
    fur_m = mat('fur_collar', FUR, 0.95, bump=(48, 0.9), spec=0.2)
    boot_m = mat('boot_ref', boots, 0.66, bump=(30, 0.6), spec=0.30)
    r = 0.300; hz = 1.96; u = r / 0.26
    # coat
    add('coat', lathe_mesh('coat_seat', SEAT_PROFILE, 28, caps=(True, True)), (0, 0, 0), scale=(1.0, 0.86, 1.0), material=cm, parent=root, coll=coll)
    if lap:
        add('lap', 'sphere', (0.03, -0.250, 0.94), scale=(0.34, 0.21, 0.25), rot=(0.10, 0, 0), material=cm, parent=root, coll=coll)
    # folk ornament band (z 0.44..0.66)
    band_m = mat('band_' + band, band, 0.55, spec=0.4)
    add('hem_band', lathe_mesh('hem_band_seat', [(0.412, 0.440), (0.422, 0.550), (0.416, 0.660)], 28), (0, 0, 0), scale=(1.0, 0.86, 1.0), material=band_m, parent=root, coll=coll)
    dot_w = mat('orn_white', '#fff6e2', 0.45, spec=0.5)
    dot_y = mat('orn_gold', '#ffd35a', 0.45, spec=0.5)
    dot_r = mat('orn_red', '#e8504a', 0.45, spec=0.5)
    dot_b = mat('orn_blue', '#6fb6ec', 0.45, spec=0.5)
    for k in range(28):
        a = 2 * math.pi * (k + 0.5) / 28
        ca, sa = math.cos(a), math.sin(a) * 0.86
        mat_k = (dot_w, dot_r, dot_w, dot_y, dot_w, dot_b)[k % 6]
        add('orn', 'sphere', (ca * 0.424, sa * 0.424, 0.552), scale=(0.023, 0.023, 0.027), material=mat_k, parent=root, coll=coll)
        add('orn2', 'sphere', (ca * 0.420, sa * 0.420, 0.612), scale=(0.013, 0.013, 0.014), material=dot_w, parent=root, coll=coll)
        add('orn3', 'sphere', (ca * 0.421, sa * 0.421, 0.488), scale=(0.013, 0.013, 0.014), material=dot_y if k % 2 else dot_w, parent=root, coll=coll)
    for zz, rr in ((0.664, 0.417), (0.438, 0.414)):
        rg = add('orn_line', 'torus', (0, 0, zz), scale=(rr, rr * 0.86, 0.042), material=dot_y, parent=root, coll=coll)
        rg.data = torus_mesh(R=1.0, r=0.07)
    # fluffy white fur hem: roll + scalloped bobble rows
    hem_trim = add('hem_trim', 'torus', (0, 0, 0.432), scale=(0.410, 0.353, 0.34), material=fur_m, parent=root, coll=coll)
    hem_trim.data = torus_mesh(R=1.0, r=0.255)
    for k in range(30):
        a = 2 * math.pi * (k + 0.5) / 30
        ca, sa = math.cos(a), math.sin(a) * 0.86
        add('hem_bob', 'sphere', (ca * 0.420, sa * 0.420, 0.408 + 0.008 * (k % 2)), scale=(0.045, 0.043, 0.044), material=fur_m, parent=root, coll=coll)
        add('hem_bob2', 'sphere', (ca * 0.418, sa * 0.418, 0.352 + 0.010 * (k % 3 == 0)), scale=(0.034, 0.034, 0.036), material=fur_m, parent=root, coll=coll)
    # pearly buttons
    btn_m = mat('btn', '#fbf6ea', 0.28, spec=0.7, coat=0.45)
    for z in (0.76, 0.93, 1.10, 1.27, 1.42):
        rr = _seat_r(z) * 0.86
        add('btn', 'sphere', (0, -rr - 0.004, z), scale=(0.030, 0.020, 0.030), material=btn_m, parent=root, coll=coll)
    # dark felt valenki peeking under the fur hem (two clearly separated rounded boots)
    for sx in (-1, 1):
        add('boot', 'sphere', (sx * 0.176, -0.050, 0.152), rot=(0, 0, sx * 0.10), scale=(0.128, 0.190, 0.150), material=boot_m, parent=root, coll=coll)
        add('boot_toe', 'sphere', (sx * 0.176, -0.222, 0.112), rot=(0, 0, sx * 0.10), scale=(0.120, 0.152, 0.112), material=boot_m, parent=root, coll=coll)
    # puffy white fur collar / ruff
    col = add('collar', 'torus', (0, -0.015, 1.645), scale=(0.246, 0.224, 0.36), material=fur_m, parent=root, coll=coll)
    col.data = torus_mesh(R=1.0, r=0.30)
    for k in range(16):
        a = 2 * math.pi * (k + 0.5) / 16
        add('col_bob', 'sphere', (math.cos(a) * 0.305, math.sin(a) * 0.278 - 0.015, 1.645 + 0.012 * (k % 2)), scale=(0.056, 0.052, 0.054), material=fur_m, parent=root, coll=coll)
    # arms (slimmer, smaller mittens)
    mm = _mitt_mat(mitten)
    armR, foreR = _arm(root, coll, 'R', -1, cm, mm, r=0.086, L1=0.34, L2=0.30, sy=-0.02, sh_z=1.46, fur_m=fur_m, px=0.270, m_off=0.088, m_k=1.42)
    armL, foreL = _arm(root, coll, 'L', 1, cm, mm, r=0.086, L1=0.34, L2=0.30, sy=-0.02, sh_z=1.46, fur_m=fur_m, px=0.270, m_off=0.088, m_k=1.42)
    # neck
    add('neck', 'cyl', (0, 0.0, 1.56), scale=(0.108, 0.108, 0.24), material=skin_mat('skin_' + skin, skin, 0.5, 0.14), parent=root, coll=coll)
    # head pivot + face (face centre at pivot origin)
    head_piv = empty('headp', (0, -0.010, hz), (head_tilt, 0, head_yaw), parent=root, coll=coll)
    f = _face(head_piv, coll, r=r, hz=0.0, want_glasses=glasses, eye_k=eye_k, eye_col=eye_col, smile=smile, brows=brow, parent=head_piv, skin=skin)
    # curly fringe across the forehead under the scarf rim
    hm = tex_mat('granny_hair', 'wool_boucle', scale=9.0, tint=hair, space='object', rough_mul=1.0, nstr=0.45, value=2.2)
    for a in (-0.95, -0.71, -0.47, -0.24, 0.0, 0.24, 0.47, 0.71, 0.95):
        th = a * 0.80
        x_ = r * 0.70 * math.sin(th)
        z_ = r * 0.70 * math.cos(th) - 0.020
        rho_ = math.hypot(x_, z_)
        y_ = -r * 0.95 * math.sqrt(max(0.05, 1.0 - (rho_ / r) ** 2)) - 0.012
        add('bangs', 'sphere', (x_, y_, z_), rot=(0.12, -th, 0.0), scale=(0.056 * u, 0.032 * u, 0.078 * u), material=hm, parent=head_piv, coll=coll)
        add('bangs2', 'sphere', (x_ * 1.05, y_ + 0.018, z_ - 0.030), rot=(0.2, -th, 0.3 * a), scale=(0.040 * u, 0.028 * u, 0.050 * u), material=hm, parent=head_piv, coll=coll)
    # puffy oval polka-dot headscarf (hood lathe rotated to face camera)
    _sc = hx(scarf)
    _mx = max(_sc[0], _sc[1], _sc[2]) or 1.0
    scarf2 = '#%02x%02x%02x' % (int(255 * min(1.0, _sc[0] / _mx)), int(255 * min(1.0, _sc[1] / _mx)), int(255 * min(1.0, _sc[2] / _mx)))
    sm = dot_mat('scarf_' + scarf, scarf2, dot=hood_dot, scale=17.0, r=0.17)
    add('hood', lathe_mesh('seat_hood', SEAT_HOOD, 32, caps=(False, False)), (0, 0.035, 0.0), rot=(-math.pi / 2, 0, 0), scale=(1.02, 1.12, 1.05), material=sm, parent=head_piv, coll=coll)
    # small scarf fold under the chin (on the body, around the neck)
    fold = add('chin_fold', 'torus', (0, -0.030, 1.745), scale=(0.185, 0.166, 0.30), material=sm, parent=root, coll=coll)
    fold.data = torus_mesh(R=1.0, r=0.31)
    # scarf bow at the collar front
    if bow:
        bm = dot_mat('scarf_bow_' + scarf, scarf2, dot=hood_dot, scale=22.0, r=0.15)
        add('bowL', 'sphere', (0.092, -0.258, 1.712), rot=(0, 0.32, 0.58), scale=(0.088, 0.050, 0.060), material=bm, parent=root, coll=coll)
        add('bowR', 'sphere', (-0.092, -0.258, 1.712), rot=(0, -0.32, -0.58), scale=(0.088, 0.050, 0.060), material=bm, parent=root, coll=coll)
        add('knot', 'sphere', (0, -0.288, 1.706), scale=(0.046, 0.038, 0.046), material=bm, parent=root, coll=coll)
        add('tail1', 'sphere', (0.050, -0.272, 1.632), rot=(0, 0.22, 0), scale=(0.042, 0.026, 0.076), material=bm, parent=root, coll=coll)
        add('tail2', 'sphere', (-0.052, -0.270, 1.626), rot=(0, -0.24, 0), scale=(0.040, 0.026, 0.070), material=bm, parent=root, coll=coll)
    return {'root': root, 'armL': armL, 'armR': armR, 'foreL': foreL, 'foreR': foreR, 'mouth': f['mouth'], 'head': head_piv, 'name': name, 'scale': scale,
            'head_meshes': [o for o in head_piv.children]}

def pose_grandma(ch, side, rx, out, bend, yaw):
    """Set one arm of a grandma rig (see _arm for conventions): rx<0 swings the upper arm forward, out>0 outward, bend<0 bends the elbow forward/up, yaw turns the forearm inward."""
    sx = 1.0 if side == 'L' else -1.0
    (ch['armL'] if side == 'L' else ch['armR']).rotation_euler = Euler((rx, -sx * out, 0.0))
    (ch['foreL'] if side == 'L' else ch['foreR']).rotation_euler = Euler((bend, sx * yaw, 0.0))
