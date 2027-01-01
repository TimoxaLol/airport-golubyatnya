"""Core helpers for the Blender (bpy) procedural film «Аэропорт из голубятни»."""
import bpy, math, random
from mathutils import Vector, Euler, Matrix

# ---------------------------------------------------------------- colour / materials
def _s2l(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def hx(h, a=1.0):
    h = h.lstrip('#')
    return (_s2l(int(h[0:2], 16)), _s2l(int(h[2:4], 16)), _s2l(int(h[4:6], 16)), a)

_MATS = {}

def mat(name, col, rough=0.7, metal=0.0, emit=None, es=0.0, spec=0.4, coat=0.0, bump=None, alpha=1.0):
    """Principled material (cached by name). bump=(scale, strength)."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get('Principled BSDF')
    c = hx(col) if isinstance(col, str) else col
    b.inputs['Base Color'].default_value = c
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    try:
        b.inputs['Specular IOR Level'].default_value = spec
    except Exception:
        pass
    if coat:
        try:
            b.inputs['Coat Weight'].default_value = coat
        except Exception:
            pass
    if emit is not None:
        ec = hx(emit) if isinstance(emit, str) else emit
        b.inputs['Emission Color'].default_value = ec[:3] + (1.0,)
        b.inputs['Emission Strength'].default_value = es
    if alpha < 1.0:
        b.inputs['Alpha'].default_value = alpha
        try:
            m.blend_method = 'BLEND'
        except Exception:
            pass
    if bump:
        sc, st = bump
        tex = nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value = sc
        tex.inputs['Detail'].default_value = 3.0
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = st
        nt.links.new(tex.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    _MATS[name] = m
    return m

def dot_mat(name, base, dot='#ffffff', scale=7.5, r=0.30, rough=0.75):
    """Polka-dot / speckle cloth material (like the headscarves in the reference)."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1.0
    try:
        vo.inputs['Randomness'].default_value = 0.55
    except Exception:
        pass
    lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = r
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    mx.inputs['A'].default_value = hx(base); mx.inputs['B'].default_value = hx(dot)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], vo.inputs['Vector'])
    nt.links.new(vo.outputs['Distance'], lt.inputs[0])
    nt.links.new(lt.outputs['Value'], mx.inputs['Factor'])
    nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    _MATS[name] = m
    return m

def stripe_mat(name, c1, c2, scale=6.0, axis='X', rough=0.7, wave=False):
    """Two-colour stripes (beanie, windsock, socks, awnings)."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    sc = [1.0, 1.0, 1.0]; sc['XYZ'.index(axis)] = scale
    mp.inputs['Scale'].default_value = sc
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = axis
    wv.inputs['Scale'].default_value = 1.0
    try:
        wv.inputs['Distortion'].default_value = 0.6 if wave else 0.0
    except Exception:
        pass
    cr = nt.nodes.new('ShaderNodeValToRGB')
    cr.color_ramp.interpolation = 'CONSTANT'
    cr.color_ramp.elements[0].position = 0.0; cr.color_ramp.elements[0].color = hx(c1)
    cr.color_ramp.elements[1].position = 0.5; cr.color_ramp.elements[1].color = hx(c2)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    nt.links.new(wv.outputs['Fac'], cr.inputs['Fac'])
    nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    _MATS[name] = m
    return m

def wood_mat(name, c1='#b5652c', c2='#8a451c', scale=1.4):
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale * 6.0, scale * 6.0)
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'
    wv.inputs['Scale'].default_value = 2.0
    try:
        wv.inputs['Distortion'].default_value = 3.0
        wv.inputs['Detail'].default_value = 1.0
        wv.inputs['Detail Scale'].default_value = 1.2
    except Exception:
        pass
    cr = nt.nodes.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].color = hx(c1); cr.color_ramp.elements[1].color = hx(c2)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    nt.links.new(wv.outputs['Fac'], cr.inputs['Fac'])
    nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.65
    _MATS[name] = m
    return m

# ---------------------------------------------------------------- shared primitive meshes
_MESH = {}
_SLOTS = {}   # mesh name -> list of material slots placeholders

def _mk(name, build, nslots=1):
    if name in _MESH:
        return _MESH[name]
    me = bpy.data.meshes.new(name)
    verts, faces = build()
    me.from_pydata(verts, [], faces)
    me.update()
    for i in range(nslots):
        me.materials.append(bpy.data.materials.get('PLACEHOLDER') or _placeholder())
    for p in me.polygons:
        p.use_smooth = True
    _MESH[name] = me
    return me

def _placeholder():
    m = bpy.data.materials.get('PLACEHOLDER')
    if not m:
        m = bpy.data.materials.new('PLACEHOLDER')
    return m

def sphere_mesh(seg=20, rings=12):
    def build():
        vs, fs = [], []
        vs.append((0, 0, 1))
        for r in range(1, rings):
            th = math.pi * r / rings
            for s in range(seg):
                ph = 2 * math.pi * s / seg
                vs.append((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)))
        vs.append((0, 0, -1))
        for s in range(seg):
            fs.append((0, 1 + s, 1 + (s + 1) % seg))
        for r in range(rings - 2):
            a = 1 + r * seg; b = a + seg
            for s in range(seg):
                fs.append((a + s, b + s, b + (s + 1) % seg, a + (s + 1) % seg))
        last = len(vs) - 1; a = 1 + (rings - 2) * seg
        for s in range(seg):
            fs.append((last, a + (s + 1) % seg, a + s))
        return vs, fs
    return _mk('sphere', build)

def cyl_mesh(seg=18):
    """unit cylinder/cone: radius 1 at z=0, radius 1 at z=1 (scale x,y for taper use cone variants)"""
    def build(r_top=1.0):
        vs, fs = [], []
        for s in range(seg):
            ph = 2 * math.pi * s / seg
            vs.append((math.cos(ph), math.sin(ph), 0))
        for s in range(seg):
            ph = 2 * math.pi * s / seg
            vs.append((math.cos(ph) * r_top, math.sin(ph) * r_top, 1))
        for s in range(seg):
            n = (s + 1) % seg
            fs.append((s, n, seg + n, seg + s))
        fs.append(tuple(reversed(range(seg))))
        fs.append(tuple(range(seg, 2 * seg)))
        return vs, fs
    return _mk('cyl', lambda: build(1.0))

def cone_mesh(seg=18, r_top=0.0):
    def build():
        vs, fs = [], []
        for s in range(seg):
            ph = 2 * math.pi * s / seg
            vs.append((math.cos(ph), math.sin(ph), 0))
        if r_top > 0:
            for s in range(seg):
                ph = 2 * math.pi * s / seg
                vs.append((math.cos(ph) * r_top, math.sin(ph) * r_top, 1))
            for s in range(seg):
                n = (s + 1) % seg
                fs.append((s, n, seg + n, seg + s))
            fs.append(tuple(range(seg, 2 * seg)))
        else:
            vs.append((0, 0, 1))
            for s in range(seg):
                n = (s + 1) % seg
                fs.append((s, n, seg))
        fs.append(tuple(reversed(range(seg))))
        return vs, fs
    return _mk('cone_%d_%d' % (seg, int(r_top * 100)), build)

def box_mesh():
    def build():
        v = [(-.5, -.5, -.5), (.5, -.5, -.5), (.5, .5, -.5), (-.5, .5, -.5),
             (-.5, -.5, .5), (.5, -.5, .5), (.5, .5, .5), (-.5, .5, .5)]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        return v, f
    me = _mk('box', build)
    for p in me.polygons:
        p.use_smooth = False
    return me

def torus_mesh(seg=28, rseg=10, R=1.0, r=0.25):
    key = 'torus_%d_%d_%d_%d' % (seg, rseg, int(R * 100), int(r * 100))
    def build():
        vs, fs = [], []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            for j in range(rseg):
                b = 2 * math.pi * j / rseg
                x = (R + r * math.cos(b)) * math.cos(a)
                y = (R + r * math.cos(b)) * math.sin(a)
                z = r * math.sin(b)
                vs.append((x, y, z))
        for i in range(seg):
            for j in range(rseg):
                a = i * rseg + j; b = i * rseg + (j + 1) % rseg
                c = ((i + 1) % seg) * rseg + (j + 1) % rseg; d = ((i + 1) % seg) * rseg + j
                fs.append((a, b, c, d))
        return vs, fs
    return _mk(key, build)

def plane_mesh():
    def build():
        return [(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [(0, 1, 2, 3)]
    return _mk('plane', build)

def prism_mesh():
    """gable roof prism: width 1 (X), depth 1 (Y), height 1 (Z) apex along X at y=0,z=1"""
    def build():
        v = [(-.5, -.5, 0), (-.5, .5, 0), (-.5, 0, 1), (.5, -.5, 0), (.5, .5, 0), (.5, 0, 1)]
        f = [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)]
        return v, f
    me = _mk('prism', build)
    for p in me.polygons:
        p.use_smooth = False
    return me

def make_grid_mesh(name, nx, ny, size, fn):
    me = bpy.data.meshes.new(name)
    verts = []; faces = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x = (i / nx - 0.5) * size; y = (j / ny - 0.5) * size
            verts.append((x, y, fn(x, y)))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    me.from_pydata(verts, [], faces); me.update()
    for p in me.polygons:
        p.use_smooth = True
    return me

# ---------------------------------------------------------------- objects
def new_collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c

def add(name, kind, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), material=None, parent=None, coll=None, smooth=None):
    """kind: 'sphere' | 'cyl' | 'cone' | 'box' | 'torus' | 'plane' | 'prism' or a mesh datablock"""
    if isinstance(kind, str):
        if kind == 'sphere': me = sphere_mesh()
        elif kind == 'cyl': me = cyl_mesh()
        elif kind == 'cone': me = cone_mesh()
        elif kind == 'box': me = box_mesh()
        elif kind == 'torus': me = torus_mesh()
        elif kind == 'plane': me = plane_mesh()
        elif kind == 'prism': me = prism_mesh()
        else: raise KeyError(kind)
    else:
        me = kind
    o = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(o)
    o.location = loc
    o.rotation_euler = Euler(rot) if not isinstance(rot, Euler) else rot
    o.scale = scale if hasattr(scale, '__len__') else (scale, scale, scale)
    if material is not None:
        set_mat(o, material)
    if parent is not None:
        o.parent = parent
    return o

def set_mat(o, m, slot=0):
    """assign material to object slot (object-linked so shared meshes keep per-object materials)"""
    me = o.data
    while len(me.materials) <= slot:
        me.materials.append(_placeholder())
    if len(o.material_slots) <= slot:
        # object has fewer slots than mesh? (shouldn't happen) fall back to mesh-linked
        me.materials[slot] = m
        return o
    o.material_slots[slot].link = 'OBJECT'
    o.material_slots[slot].material = m
    return o

def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, coll=None):
    o = bpy.data.objects.new(name, None)
    (coll or bpy.context.scene.collection).objects.link(o)
    o.location = loc; o.rotation_euler = Euler(rot)
    if parent is not None:
        o.parent = parent
    return o

def text_obj(name, body, font, size=1.0, material=None, coll=None, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0),
             extrude=0.02, align='CENTER', parent=None, bevel=0.0):
    cu = bpy.data.curves.new(name, type='FONT')
    cu.body = body; cu.font = font; cu.size = size
    cu.extrude = extrude; cu.align_x = align; cu.align_y = 'CENTER'
    if bevel:
        cu.bevel_depth = bevel
        cu.bevel_resolution = 1
    o = bpy.data.objects.new(name, cu)
    (coll or bpy.context.scene.collection).objects.link(o)
    o.location = loc; o.rotation_euler = Euler(rot)
    if material is not None and hasattr(o, 'material_slots'):
        cu.materials.append(material)
    if parent is not None:
        o.parent = parent
    return o

def look_rot(src, dst):
    d = Vector(dst) - Vector(src)
    return d.to_track_quat('-Z', 'Y').to_euler()

# ================================================================ v2: PBR textures + HDRI
import os
TEX_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'tex')
_IMG = {}

def tex_img(asset, tag, noncolor=False):
    key = '%s_%s' % (asset, tag)
    if key in _IMG:
        return _IMG[key]
    fn = os.path.join(TEX_DIR, '%s_%s.jpg' % (asset, tag))
    im = None
    if os.path.exists(fn):
        try:
            im = bpy.data.images.load(fn)
            if noncolor:
                im.colorspace_settings.name = 'Non-Color'
        except Exception as e:
            print('tex load fail', fn, e)
            im = None
    _IMG[key] = im
    return im

def hdr_img(fn):
    key = 'hdr_' + fn
    if key in _IMG:
        return _IMG[key]
    p = os.path.join(TEX_DIR, fn)
    im = None
    if os.path.exists(p):
        try:
            im = bpy.data.images.load(p)
        except Exception as e:
            print('hdr load fail', p, e)
    _IMG[key] = im
    return im

def _scale_col(c, target=1.0):
    m = max(c[0], c[1], c[2], 1e-4)
    k = target / m
    return (c[0] * k, c[1] * k, c[2] * k, 1.0)

def _mix_mult(nt, src_socket, tint, fac=1.0):
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
    mx.inputs[0].default_value = fac
    nt.links.new(src_socket, mx.inputs[6])
    mx.inputs[7].default_value = tint
    return mx.outputs[2]

# linear gains that bring each diffuse texture's mean luminance to ~0.13 (neutral gray) before tinting,
# so tint colours stay vivid on painted logs/planks instead of turning muddy brown
TEX_NORM = {'wood_table_worn': 3.1, 'wood_plank_wall': 3.3, 'bark_brown_02': 1.3, 'plank_flooring_02': 0.77,
            'red_bricks_04': 2.1, 'faux_fur_geometric': 1.0, 'wool_boucle': 0.79, 'knitted_fleece': 1.64,
            'metal_plate_02': 1.75, 'denim_fabric_03': 1.32, 'snow_02': 0.38}

def tex_mat(name, asset, scale=1.0, tint=None, rough=0.65, rough_mul=1.0, metal=0.0,
            nstr=0.7, space='world', rotz=0.0, emit=None, es=0.0, coat=0.0, spec=0.4, value=1.0,
            proj_blend=0.3, tint_sat=1.0, bump_extra=0.0, norm=1.0):
    """PBR material from Poly Haven textures (diff + nor_gl + rough) with box projection.
    space='world' -> texture mapped in world metres (static sets); 'object' -> local coords (animated props/characters).
    tint multiplies the diffuse (normalised so its brightest channel is 1)."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if space == 'world':
        coord = nt.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    else:
        coord = nt.nodes.new('ShaderNodeTexCoord').outputs['Object']
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    mp.inputs['Rotation'].default_value = (0.0, 0.0, rotz)
    nt.links.new(coord, mp.inputs['Vector'])
    v = mp.outputs['Vector']
    _fast = bool(os.environ.get('V2_TEXFAST'))
    _proj = 'FLAT' if _fast else 'BOX'
    dim = tex_img(asset, 'diff')
    col_out = None
    if dim is not None:
        tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = dim
        tx.projection = _proj; tx.projection_blend = proj_blend
        nt.links.new(v, tx.inputs['Vector'])
        col_out = tx.outputs['Color']
        if norm != 1.0:
            hn = nt.nodes.new('ShaderNodeHueSaturation')
            hn.inputs['Saturation'].default_value = 0.0
            hn.inputs['Value'].default_value = norm
            nt.links.new(col_out, hn.inputs['Color'])
            col_out = hn.outputs['Color']
        if tint is not None:
            tc = hx(tint) if isinstance(tint, str) else tint
            col_out = _mix_mult(nt, col_out, _scale_col(tc))
        if value != 1.0 or tint_sat != 1.0:
            hs = nt.nodes.new('ShaderNodeHueSaturation')
            hs.inputs['Saturation'].default_value = tint_sat
            hs.inputs['Value'].default_value = value
            nt.links.new(col_out, hs.inputs['Color'])
            col_out = hs.outputs['Color']
        nt.links.new(col_out, b.inputs['Base Color'])
    else:
        c = hx(tint) if isinstance(tint, str) else (tint or (0.8, 0.8, 0.8, 1.0))
        b.inputs['Base Color'].default_value = c if len(c) == 4 else tuple(c) + (1.0,)
    rim = None if _fast else tex_img(asset, 'rough', True)
    if rim is not None:
        tr = nt.nodes.new('ShaderNodeTexImage'); tr.image = rim; tr.projection = _proj; tr.projection_blend = proj_blend
        nt.links.new(v, tr.inputs['Vector'])
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = rough_mul
        mm.use_clamp = True
        nt.links.new(tr.outputs['Color'], mm.inputs[0])
        nt.links.new(mm.outputs['Value'], b.inputs['Roughness'])
    else:
        b.inputs['Roughness'].default_value = rough
    nim = None if _fast else tex_img(asset, 'nor', True)
    if nim is not None and nstr > 0:
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = nim; tn.projection = _proj; tn.projection_blend = proj_blend
        nt.links.new(v, tn.inputs['Vector'])
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstr
        nt.links.new(tn.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Metallic'].default_value = metal
    try:
        b.inputs['Specular IOR Level'].default_value = spec
    except Exception:
        pass
    if coat:
        try:
            b.inputs['Coat Weight'].default_value = coat
        except Exception:
            pass
    if emit is not None:
        ec = hx(emit) if isinstance(emit, str) else emit
        b.inputs['Emission Color'].default_value = tuple(ec[:3]) + (1.0,)
        b.inputs['Emission Strength'].default_value = es
    _MATS[name] = m
    return m

def skin_mat(name, col, rough=0.52, sss=0.12):
    """Soft skin with subsurface scattering (premium toy/Pixar skin)."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = hx(col)
    b.inputs['Roughness'].default_value = rough
    try:
        b.inputs['Specular IOR Level'].default_value = 0.45
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (0.12, 0.05, 0.03)
        b.inputs['Subsurface Scale'].default_value = 0.25
    except Exception as e:
        print('sss', e)
    _MATS[name] = m
    return m
