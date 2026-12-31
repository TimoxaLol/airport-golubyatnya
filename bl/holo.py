"""v2: glowing green holographic blueprint overlays (grid panels + ground rings) for the build moments."""
import bpy, math
from mathutils import Vector, Euler
from core import empty, torus_mesh

_M = {}

def _mats():
    if _M:
        return _M
    def mk(name, col, es, alpha):
        m = bpy.data.materials.new(name); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
        c = (col[0], col[1], col[2], 1.0)
        b.inputs['Base Color'].default_value = (0.0, 0.02, 0.01, 1.0)
        b.inputs['Emission Color'].default_value = c
        b.inputs['Emission Strength'].default_value = es
        b.inputs['Roughness'].default_value = 0.4
        if alpha < 1.0:
            b.inputs['Alpha'].default_value = alpha
            try:
                m.blend_method = 'BLEND'
            except Exception:
                pass
        return m
    _M['line'] = mk('holo_line', (0.02, 0.95, 0.30), 3.4, 1.0)
    _M['fill'] = mk('holo_fill', (0.02, 0.85, 0.30), 0.9, 0.24)
    _M['ring'] = mk('holo_ring', (0.03, 0.95, 0.32), 3.2, 1.0)
    return _M

def _finish(o):
    o.visible_shadow = False
    try:
        o.visible_diffuse = False
        o.visible_glossy = False
    except Exception:
        pass
    o.hide_render = True
    return o

def panel(name, coll, loc, w=1.0, h=2.0, rot=(0, 0, 0), nx=4, ny=6, lw=0.017, parent=None):
    """Blueprint grid panel in local XY plane (normal +Z), centred on origin."""
    vs, fs, mi = [], [], []
    def quad(x0, y0, x1, y1, m):
        b = len(vs)
        vs.extend([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)])
        fs.append((b, b + 1, b + 2, b + 3)); mi.append(m)
    # backing
    quad(-w / 2, -h / 2, w / 2, h / 2, 1)
    # frame
    quad(-w / 2, -h / 2, w / 2, -h / 2 + lw * 1.6, 0)
    quad(-w / 2, h / 2 - lw * 1.6, w / 2, h / 2, 0)
    quad(-w / 2, -h / 2, -w / 2 + lw * 1.6, h / 2, 0)
    quad(w / 2 - lw * 1.6, -h / 2, w / 2, h / 2, 0)
    # grid lines
    for i in range(1, nx):
        x = -w / 2 + w * i / nx
        quad(x - lw * 0.45, -h / 2, x + lw * 0.45, h / 2, 0)
    for j in range(1, ny):
        y = -h / 2 + h * j / ny
        quad(-w / 2, y - lw * 0.45, w / 2, y + lw * 0.45, 0)
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs); me.update()
    m = _mats()
    me.materials.append(m['line']); me.materials.append(m['fill'])
    for p, k in zip(me.polygons, mi):
        p.material_index = k; p.use_smooth = False
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    o.location = loc; o.rotation_euler = Euler(rot)
    if parent is not None:
        o.parent = parent
    return _finish(o)

def ring(name, coll, loc, r=1.0, tube=0.03, rot=(0, 0, 0)):
    me = torus_mesh(seg=36, rseg=6, R=1.0, r=0.03)
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    me.materials.append(_mats()['ring'])
    o.location = loc; o.rotation_euler = Euler(rot)
    o['holo_r'] = r
    return _finish(o)

def face(o, cam_pos):
    d = Vector(cam_pos) - Vector(o.location)
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()

def _clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)

def _ease_out(x):
    x = _clamp(x); return 1 - (1 - x) ** 3

def _ease_in(x):
    x = _clamp(x); return x ** 3

def set_k(o, k, unfold=0.2, collapse=0.86):
    """k in 0..1: 0 hidden, rises (unfold) to 1, folds away after `collapse`. Constant emission (no flicker)."""
    if o is None:
        return
    if k <= 0.0 or k >= 1.0:
        o.hide_render = True
        return
    o.hide_render = False
    p = _ease_out(_clamp(k / unfold))
    q = _ease_in(_clamp((k - collapse) / (1.0 - collapse)))
    if 'holo_r' in o.keys():
        r = o['holo_r'] * (0.25 + 0.75 * p) * (1.0 - 0.55 * q)
        o.scale = (r, r, 1.0)
    else:
        sy = p * (1.0 - q)
        sx = (0.55 + 0.45 * p) * (1.0 - 0.3 * q)
        o.scale = (sx, max(0.001, sy), 1.0)
