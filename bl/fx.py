"""Particles (snow / blizzard) and helpers (easing, visibility, camera)."""
import bpy, math, random, os
from mathutils import Vector, Euler, Matrix
from core import mat

def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)

def smooth(x):
    x = clamp(x); return x * x * (3 - 2 * x)

def ease_out(x):
    x = clamp(x); return 1 - (1 - x) ** 3

def ease_in(x):
    x = clamp(x); return x ** 3

def ease_back(x, c=1.6):
    x = clamp(x); c3 = c + 1
    return 1 + c3 * (x - 1) ** 3 + c * (x - 1) ** 2

def lerp(a, b, x):
    return a + (b - a) * x

def vlerp(a, b, x):
    return Vector(a).lerp(Vector(b), x)

def pulse(t, t0, dur, a=0.0, b=1.0, ease=ease_out):
    return lerp(a, b, ease(clamp((t - t0) / dur)))

def wrap(x, a, b):
    w = b - a
    return a + ((x - a) % w)

# ------------------------------------------------------------------ visual helpers
def vis(o, on=True):
    r = not on
    o.hide_render = r
    for ch in o.children_recursive:
        ch.hide_render = r

class Bases:
    """remembers rest loc/rot/scale of objects so grow()/pop() and reset_all() work."""
    def __init__(self):
        self.d = {}
    def rec(self, o):
        self.d[o.name] = (tuple(o.location), tuple(o.rotation_euler), tuple(o.scale))
        for ch in o.children:
            self.rec(ch)
    def get(self, o):
        return self.d.get(o.name, (None, None, tuple(o.scale)))[2]
    def reset(self):
        for name, (loc, rot, sc) in self.d.items():
            o = bpy.data.objects.get(name)
            if o is None:
                continue
            o.location = loc; o.rotation_euler = Euler(rot); o.scale = sc

BASES = Bases()

def grow(o, tt, dur=0.45, over=1.6, base=None):
    """staggered pop with overshoot: hidden before tt=0."""
    b = base or BASES.get(o)
    f = 0.0 if tt <= 0 else ease_back(tt / dur, over)
    if tt <= 0:
        o.scale = (1e-4, 1e-4, 1e-4)
    else:
        o.scale = (b[0] * f, b[1] * f, b[2] * f)
    return f

def set_cam(cam, pos, target, lens=32.0, roll=0.0):
    cam.location = pos
    d = Vector(target) - Vector(pos)
    q = d.to_track_quat('-Z', 'Y')
    e = q.to_euler()
    cam.rotation_euler = e
    cam.data.lens = lens
    if roll:
        cam.rotation_euler.rotate_axis('Z', roll)

# ------------------------------------------------------------------ snow system (single mesh, camera-facing quads)
class Snow:
    def __init__(self, name, n=220, seed=7, box=(26.0, 20.0, 16.0), size=(0.015, 0.026), emission=0.35):
        self.n = n; self.box = box; self.size = size
        rng = random.Random(seed)
        self.seed = [rng.random() for _ in range(n)]
        self.phase = [rng.uniform(0, 6.28) for _ in range(n)]
        self.spd = [rng.uniform(0.7, 1.3) for _ in range(n)]
        self.sz = [rng.uniform(0.6, 1.5) for _ in range(n)]
        verts = [(0, 0, 0)] * (n * 4)
        faces = [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n)]
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces); me.update()
        me.materials.append(mat('snow_particle', '#ffffff', 0.6, emit='#f4f6ff', es=0.35, spec=0.2))
        self.obj = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(self.obj)
        self.obj.hide_render = True
        self.me = me
    def update(self, t, cam_pos, cam_mat, count=1.0, wind=(0.75, 0.15), fall=1.4, area=None, streak=0.0, drift=0.6):
        """wind in m/s horizontal, fall m/s, streak 0..1 elongates flakes along velocity."""
        n = int(self.n * clamp(count))
        self.obj.hide_render = n <= 0
        if n <= 0:
            return
        bx, by, bz = (area or self.box)
        cx, cy, cz = cam_pos
        right = cam_mat.to_3x3() @ Vector((1, 0, 0))
        up = cam_mat.to_3x3() @ Vector((0, 1, 0))
        VS = [Vector((0, 0, 0))] * (self.n * 4)
        wv = Vector((wind[0], wind[1], 0.0))
        for i in range(n):
            s = self.seed[i]
            x = ((s * 97.3 + wv.x * self.spd[i] * t + drift * math.sin(t * 1.3 + self.phase[i])) % bx) - bx / 2 + cx
            y = ((s * 53.7 + wv.y * self.spd[i] * t + drift * math.cos(t * 1.1 + self.phase[i] * 1.7)) % by) - by / 2 + cy
            z = ((s * 31.1 - fall * self.spd[i] * t) % bz) + (cz - 2.5)
            p = Vector((x, y, z))
            if (p.x - cx) ** 2 + (p.y - cy) ** 2 + (p.z - cz) ** 2 < 1.9:
                for j in range(4):
                    VS[4 * i + j] = Vector((0, 0, -60))
                continue
            w = self.size[0] * self.sz[i]; h = self.size[1] * self.sz[i]
            if streak > 0 and os.environ.get('V2_STREAK'):
                v = (wv * self.spd[i] - Vector((0, 0, fall * self.spd[i])))
                v = v.normalized()
                hh = h * (1.0 + 14.0 * streak)
                a = p + v * hh; b = p - v * hh
                ww = right * w * 0.75
                VS[4 * i] = a - ww; VS[4 * i + 1] = a + ww; VS[4 * i + 2] = b + ww; VS[4 * i + 3] = b - ww
            else:
                VS[4 * i] = p - right * w - up * h
                VS[4 * i + 1] = p + right * w - up * h
                VS[4 * i + 2] = p + right * w + up * h
                VS[4 * i + 3] = p - right * w + up * h
        for i in range(n * 4):
            self.me.vertices[i].co = VS[i]
            # unused verts collapse
        for i in range(n * 4, self.n * 4):
            self.me.vertices[i].co = (0, 0, -50)
        self.me.update()

# ------------------------------------------------------------------ v2: camera DOF + compositor glow
def set_dof(cam, pos, aim, lens, fstop=None, scale=1.0):
    """Clean, crisp render: DOF is OFF by default (reference look has sharp edges everywhere). V2_DOF=1 enables it."""
    import os
    cd = cam.data
    try:
        cd.dof.use_dof = bool(os.environ.get('V2_DOF'))
        if not cd.dof.use_dof:
            return
        cd.dof.focus_distance = max(0.3, (Vector(aim) - Vector(pos)).length)
        cd.dof.aperture_blades = 7
        if fstop is None:
            fstop = clamp(lens / 11.0, 1.9, 4.2)
        cd.dof.aperture_fstop = fstop / max(0.5, scale)
    except Exception as e:
        print('dof', e)

def setup_compositor(sc, threshold=1.15, strength=0.55, size=0.6):
    """Bloom is OFF by default (clean crisp look, no glow halos). V2_BLOOM=1 enables the subtle Fog Glow."""
    import os
    if not os.environ.get('V2_BLOOM'):
        sc.render.use_compositing = False
        return
    try:
        if hasattr(sc, 'compositing_node_group') and not hasattr(sc, 'node_tree'):
            ng = bpy.data.node_groups.new('comp', 'CompositorNodeTree')
            sc.compositing_node_group = ng
            ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
            rl = ng.nodes.new('CompositorNodeRLayers')
            gl = ng.nodes.new('CompositorNodeGlare')
            out = ng.nodes.new('NodeGroupOutput')
            try:
                gl.inputs['Type'].default_value = 'Fog Glow'
                gl.inputs['Quality'].default_value = 'High'
            except Exception as e:
                print('glare menu', e)
            for nm, val in (('Threshold', threshold), ('Smoothness', 0.25), ('Strength', strength), ('Size', size), ('Saturation', 0.92)):
                try:
                    gl.inputs[nm].default_value = val
                except Exception as e:
                    print('glare in', nm, e)
            ng.links.new(rl.outputs['Image'], gl.inputs['Image'])
            ng.links.new(gl.outputs['Image'], out.inputs[0])
            print('COMPOSITOR 5.x ok', [i.name for i in gl.inputs][:6])
        else:
            sc.use_nodes = True
            nt = sc.node_tree
            for n in list(nt.nodes):
                nt.nodes.remove(n)
            rl = nt.nodes.new('CompositorNodeRLayers')
            gl = nt.nodes.new('CompositorNodeGlare')
            comp = nt.nodes.new('CompositorNodeComposite')
            try:
                gl.glare_type = 'FOG_GLOW'; gl.quality = 'HIGH'
            except Exception as e:
                print('glare prop', e)
            gl.threshold = threshold
            try:
                gl.size = int(size * 14)
            except Exception:
                pass
            gl.mix = -0.5
            nt.links.new(rl.outputs['Image'], gl.inputs['Image'])
            nt.links.new(gl.outputs['Image'], comp.inputs['Image'])
            print('COMPOSITOR 4.x ok')
        sc.render.use_compositing = True
    except Exception as e:
        print('COMPOSITOR FAIL', e)
