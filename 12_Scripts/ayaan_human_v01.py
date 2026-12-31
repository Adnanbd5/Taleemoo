# Taleemoo: Ayaan human base v01, built with MPFB (MakeHuman, CC0 assets).
# Look test only: no rig, no stylisation yet.
import bpy, addon_utils, os, glob, json, time, math, traceback
from mathutils import Vector
addon_utils.enable('bl_ext.blender_org.mpfb', default_set=True, persistent=True)
from bl_ext.blender_org.mpfb.services.humanservice import HumanService as H

ROOT = os.path.expanduser('~/Movies/Taleemoo'); REN = ROOT + '/08_Renders/'
BLEND = ROOT + '/02_Characters/Ayaan/TLM_CHR_Ayaan_human_v01.blend'
DATA = bpy.utils.extension_path_user('bl_ext.blender_org.mpfb', path='data', create=False)
def f(pat):
    m = glob.glob(os.path.join(DATA, pat)); return m[0] if m else None

for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene; col = sc.collection
log = {}

# 6-year-old boy. MakeHuman age: 0 = 1 yr, 0.1875 = 11 yrs.
macro = {'gender': 1.0, 'age': 0.094, 'muscle': 0.5, 'weight': 0.55, 'proportions': 0.5, 'height': 0.5,
         'cupsize': 0.5, 'firmness': 0.5, 'race': {'asian': 0.5, 'caucasian': 0.3, 'african': 0.2}}
body = H.create_human(macro_detail_dict=macro)
body.name = 'Ayaan_body'

def asset(path, kind, **kw):
    try:
        o = H.add_mhclo_asset(path, body, asset_type=kind, **kw); log[kind] = os.path.basename(path); return o
    except Exception as e:
        log[kind] = 'FAILED ' + repr(e)[:200]; traceback.print_exc()

try:
    H.set_character_skin(f('skins/young_asian_male/*.mhmat'), body); log['skin'] = 'young_asian_male'
except Exception as e: log['skin'] = 'FAILED ' + repr(e)[:200]; traceback.print_exc()
asset(f('eyes/high-poly/*.mhclo'), 'Eyes', material_type='PROCEDURAL_EYES')
asset(f('eyebrows/eyebrow001/*.mhclo'), 'Eyebrows')
asset(f('eyelashes/eyelashes01/*.mhclo'), 'Eyelashes')
asset(f('hair/short02/*.mhclo'), 'Hair')
asset(f('clothes/male_casualsuit01/*.mhclo'), 'Clothes')

bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
ev = body.evaluated_get(dg); me = ev.to_mesh()
zs = [ (body.matrix_world @ v.co).z for v in me.vertices ]; top = max(zs); ev.to_mesh_clear()
log['height_m'] = round(top, 3)
HEAD = Vector((0, 0, top - 0.11))

# world and lights, as in the head tests
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; N = nt.nodes; N.clear()
tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); cr = N.new('ShaderNodeValToRGB'); bg = N.new('ShaderNodeBackground'); ou = N.new('ShaderNodeOutputWorld')
cr.color_ramp.elements[0].color = (1.0, 0.80, 0.58, 1); cr.color_ramp.elements[1].color = (0.52, 0.72, 0.84, 1); bg.inputs[1].default_value = 0.6
L = nt.links.new; L(tc.outputs['Window'], sp.inputs[0]); L(sp.outputs[1], cr.inputs[0]); L(cr.outputs[0], bg.inputs[0]); L(bg.outputs[0], ou.inputs[0])
def area(name, off, size, energy, color):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = energy; l.color = color
    o = bpy.data.objects.new(name, l); col.objects.link(o); o.location = HEAD + Vector(off)
    o.rotation_euler = (-Vector(off)).to_track_quat('-Z', 'Y').to_euler()
area('key', (1.4, -1.6, 0.9), 1.2, 260, (1, .93, .85)); area('fill', (-1.6, -1.2, 0.2), 2.0, 70, (.85, .9, 1))
area('rim_cool', (-0.9, 1.3, 0.7), 1.0, 160, (.8, .85, 1)); area('rim_warm', (1.0, 1.2, 0.4), 0.8, 150, (1, .85, .7))
def camera(name, off):
    cd = bpy.data.cameras.new(name); cd.lens = 65; cd.sensor_width = 36; cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.8
    o = bpy.data.objects.new(name, cd); col.objects.link(o); o.location = HEAD + Vector(off) + Vector((0, 0, -0.06))
    o.rotation_euler = (HEAD + Vector((0, 0, -0.06)) - o.location).to_track_quat('-Z', 'Y').to_euler(); cd.dof.focus_distance = (HEAD - o.location).length - 0.08; return o
cam34 = camera('cam_34', (0.72, -1.42, 0.12)); camF = camera('cam_front', (0, -1.6, 0.04))

sc.render.resolution_x = 1920; sc.render.resolution_y = 1080
try: sc.view_settings.view_transform = 'Khronos PBR Neutral'
except Exception as e: print(e)
def cyc():
    sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = d.type == 'METAL'
    c = sc.cycles; c.device = 'GPU'; c.samples = 128; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
def eev():
    sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 64
    try: sc.eevee.use_raytracing = True
    except Exception as e: print(e)
times = {}
for eng, setup in (('cycles', cyc), ('eevee', eev)):
    setup()
    for cn, cam in (('34', cam34), ('front', camF)):
        sc.camera = cam; sc.render.filepath = REN + f'TLM_CHR_Ayaan_human_v01_{cn}_{eng}.png'
        t = time.time(); bpy.ops.render.render(write_still=True); times[f'{eng}_{cn}'] = round(time.time() - t, 1); print('DONE', eng, cn, flush=True)
log['times'] = times; log['objects'] = [o.name for o in bpy.data.objects if o.type == 'MESH']
json.dump(log, open(REN + 'TLM_CHR_Ayaan_human_v01_log.json', 'w'), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print('ALLDONE', json.dumps(log), flush=True)
