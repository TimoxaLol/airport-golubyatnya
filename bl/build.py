"""Build the master scene «Аэропорт из голубятни» and render preview frames / chunks.
Usage inside Blender:
  blender -b --python bl/build.py -- --blend master.blend
  blender -b --python bl/build.py -- --preview "1.2,7.5,19.3" --out /tmp/prev --size 270x480 --samples 6
  blender -b --python bl/build.py -- --range "0:120" --out DIR --size 1080x1920 --samples 12 --jpeg 97 --blend master.blend
"""
import sys, os, math, time, argparse
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import bpy

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--blend', default='')
ap.add_argument('--preview', default='')
ap.add_argument('--range', default='')
ap.add_argument('--out', default='/tmp/prev')
ap.add_argument('--size', default='1080x1920')
ap.add_argument('--samples', type=int, default=12)
ap.add_argument('--jpeg', type=int, default=0)
ap.add_argument('--limit', type=int, default=0)
ap.add_argument('--skipbuild', action='store_true')
ap.add_argument('--thresh', type=float, default=0.05)
ap.add_argument('--bounces', type=int, default=2)
ap.add_argument('--saveblend', default='')
args = ap.parse_args(argv)

t_start = time.time()
if not args.preview and not args.range and not args.skipbuild:
    bpy.ops.wm.read_factory_settings(use_empty=True)
elif args.skipbuild and args.blend and os.path.exists(args.blend):
    pass
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
import core as C
import world as W
import shots as SH
if args.skipbuild and args.blend and os.path.exists(args.blend):
    bpy.ops.wm.open_mainfile(filepath=args.blend)
else:
    sc = bpy.context.scene
    font = bpy.data.fonts.load(os.path.join(ROOT, 'assets', 'fonts', 'Montserrat-Black.ttf'))
    W.init(font)
    W.build_A()
    W.build_B()
    W.build_D()
    W.build_E()
    W.build_cast()
    W.build_pigeons()
    SH.init_extras(font)
    SH.setup_stage()
    n = SH.validate()
    print('SHOTS', n, 'built in %.1fs' % (time.time() - t_start))
    if args.blend and not args.preview and not args.range:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.blend))
        print('SAVED', args.blend)
        sys.exit(0)

sc = bpy.context.scene
if args.saveblend:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.saveblend))
    print('SAVED_BLEND', args.saveblend)
W_, H_ = [int(v) for v in args.size.lower().split('x')]
sc.render.engine = 'CYCLES'
cy = sc.cycles
cy.device = 'CPU'
cy.samples = args.samples
try:
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = args.thresh; cy.adaptive_min_samples = max(1, min(4, args.samples // 2))
except Exception as e:
    print('adapt', e)
cy.use_denoising = True
try:
    cy.denoiser = 'OPENIMAGEDENOISE'
    cy.denoising_input_passes = os.environ.get('V2_DENPASS', 'RGB_ALBEDO_NORMAL')
    cy.denoising_prefilter = os.environ.get('V2_PREFILTER', 'FAST')
    if os.environ.get('V2_DQ') and hasattr(cy, 'denoising_quality'):
        cy.denoising_quality = os.environ['V2_DQ']
except Exception as e:
    print('denoise', e)
cy.max_bounces = args.bounces + 1; cy.diffuse_bounces = args.bounces; cy.glossy_bounces = 1; cy.transmission_bounces = 0
cy.volume_bounces = 0; cy.transparent_max_bounces = 2; cy.use_fast_gi = False
cy.caustics_reflective = False; cy.caustics_refractive = False
cy.sample_clamp_indirect = 4.0
try:
    cy.use_light_tree = False
except Exception:
    pass
sc.render.use_persistent_data = True
sc.render.resolution_x = W_; sc.render.resolution_y = H_; sc.render.resolution_percentage = 100
sc.render.fps = SH.FPS
sc.render.film_transparent = False
sc.render.image_settings.file_format = 'JPEG' if args.jpeg else 'PNG'
if args.jpeg:
    sc.render.image_settings.quality = args.jpeg
else:
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.compression = 30
sc.view_settings.view_transform = 'AgX'
for lk in ('AgX - Punchy', 'AgX - Medium High Contrast', 'AgX - High Contrast', 'Punchy'):
    try:
        sc.view_settings.look = lk
        print('LOOK', lk)
        break
    except Exception as e:
        print('look fail', lk)
sc.render.threads_mode = 'AUTO'
# --- profiling / tuning switches (env) — no effect unless set
if os.environ.get('V2_NODEN'):
    cy.use_denoising = False
if os.environ.get('V2_NOCOMP'):
    sc.render.use_compositing = False
if os.environ.get('V2_NOADAPT'):
    cy.use_adaptive_sampling = False
print('TUNE', 'den', cy.use_denoising, 'comp', sc.render.use_compositing, 'dof', not os.environ.get('V2_NODOF'), 'adapt', cy.use_adaptive_sampling, 'spp', cy.samples, 'thr', cy.adaptive_threshold)
os.makedirs(args.out, exist_ok=True)

def render_idx(idx, path):
    t0 = time.time()
    name = SH.apply_frame(idx)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('FRAME %d t=%.2f shot=%s in %.1fs' % (idx, idx / SH.FPS, name, time.time() - t0), flush=True)

if args.preview:
    for ts in args.preview.split(','):
        idx = int(round(float(ts) * SH.FPS))
        ext = '.jpg' if args.jpeg else '.png'
        render_idx(idx, os.path.join(args.out, 'p_%06.2f%s' % (float(ts), ext)))
elif args.range:
    a, b = [int(v) for v in args.range.split(':')]
    if args.limit:
        b = min(b, a + args.limit)
    ext = '.jpg' if args.jpeg else '.png'
    for idx in range(a, b):
        render_idx(idx, os.path.join(args.out, 'f_%06d%s' % (idx, ext)))
print('DONE %.1fs' % (time.time() - t_start))
