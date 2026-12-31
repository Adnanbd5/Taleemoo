# Taleemoo: Ayaan v02, stylised human-cartoon child from MPFB (CC0), styled after the owner's reference.
import bpy, addon_utils, os, glob, json, time, math, traceback
from mathutils import Vector, Euler
addon_utils.enable('bl_ext.blender_org.mpfb', default_set=True, persistent=True)
from bl_ext.blender_org.mpfb.services.humanservice import HumanService as H
from bl_ext.blender_org.mpfb.services.targetservice import TargetService as T

ROOT = os.path.expanduser('~/Movies/Taleemoo'); REN = ROOT + '/08_Renders/'
BLEND = ROOT + '/02_Characters/Ayaan/TLM_CHR_Ayaan_v02.blend'
DATA = bpy.utils.extension_path_user('bl_ext.blender_org.mpfb', path='data', create=False)
def f(pat):
    m = glob.glob(os.path.join(DATA, pat)); return m[0] if m else None
def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4) for x in c) + (1.0,)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene; col = sc.collection; log = {'fail': []}

# 1. child body
macro = {'gender': 1.0, 'age': 0.075, 'muscle': 0.5, 'weight': 0.6, 'proportions': 0.5, 'height': 0.5,
         'cupsize': 0.5, 'firmness': 0.5, 'race': {'asian': 0.5, 'caucasian': 0.3, 'african': 0.2}}
body = H.create_human(macro_detail_dict=macro); body.name = 'Ayaan'

# 2. cartoon stylisation with MPFB face sliders
style = {
 'head-scale-vert-incr': .45, 'head-scale-horiz-incr': .45, 'head-scale-depth-incr': .35, 'head-round': .6, 'head-fat-incr': .35,
 'l-eye-scale-incr': 1.0, 'r-eye-scale-incr': 1.0, 'l-eye-height2-incr': .5, 'r-eye-height2-incr': .5,
 'nose-scale-vert-decr': .35, 'nose-scale-horiz-decr': .2, 'nose-scale-depth-decr': .3, 'nose-point-width-incr': .4, 'nose-volume-decr': .2,
 'l-cheek-volume-incr': .7, 'r-cheek-volume-incr': .7, 'l-cheek-bones-decr': .4, 'r-cheek-bones-decr': .4,
 'chin-prominent-decr': .4, 'chin-width-incr': .25, 'chin-height-decr': .2,
 'mouth-angles-up': .7, 'mouth-scale-horiz-decr': .1, 'mouth-upperlip-volume-decr': .2,
 'l-ear-scale-decr': .25, 'r-ear-scale-decr': .25,
}
for name, wgt in style.items():
    try: T.load_target(body, T.target_full_path(name), weight=wgt, name=name)
    except Exception as e: log['fail'].append(name + ': ' + repr(e)[:120])

# 3. rig, skin, assets
try: rig = H.add_builtin_rig(body, 'default')
except Exception as e: rig = None; log['fail'].append('rig ' + repr(e)[:150])
def asset(path, kind, **kw):
    try: o = H.add_mhclo_asset(path, body, asset_type=kind, **kw); log[kind] = os.path.basename(path or ''); return o
    except Exception as e: log['fail'].append(kind + ' ' + repr(e)[:150]); traceback.print_exc()
eyes = asset(f('eyes/high-poly/*.mhclo'), 'Eyes', material_type='PROCEDURAL_EYES')
asset(f('eyebrows/eyebrow001/*.mhclo'), 'Eyebrows')
asset(f('eyelashes/eyelashes01/*.mhclo'), 'Eyelashes')
hair = asset(f('hair/short01/*.mhclo'), 'Hair')
suit = asset(f('clothes/male_casualsuit06/*.mhclo'), 'Clothes')
shoes = asset(f('clothes/shoes05/*.mhclo'), 'Clothes')

# smooth, warm cartoon skin (no pores)
SKIN = bpy.data.materials.new('TLM_skin_Ayaan'); SKIN.use_nodes = True
b = SKIN.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = lin('#DFA375')
b.inputs['Roughness'].default_value = .45; b.inputs['Subsurface Weight'].default_value = .3
b.inputs['Subsurface Scale'].default_value = .02; b.inputs['Subsurface Radius'].default_value = (1, .45, .3)
b.inputs['Sheen Weight'].default_value = .1
body.data.materials.clear(); body.data.materials.append(SKIN)

# brown irises (procedural eye material inputs)
if eyes:
    for m in eyes.data.materials:
        if not m or not m.use_nodes: continue
        for n in m.node_tree.nodes:
            for i in n.inputs:
                if 'iris' in i.name.lower() and i.type == 'RGBA':
                    i.default_value = lin('#5A3214'); log.setdefault('iris', []).append(n.name + '/' + i.name)

# deep teal tee: tint low-saturation (white) parts of the outfit texture
def tint_white_parts(o, hexcol):
    for m in o.data.materials:
        if not m or not m.use_nodes: continue
        nt = m.node_tree; N = nt.nodes
        pb = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None)
        if not pb or not pb.inputs['Base Color'].is_linked: continue
        src = pb.inputs['Base Color'].links[0].from_socket
        sep = N.new('ShaderNodeSeparateColor'); sep.mode = 'HSV'
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .12; mr.inputs['From Max'].default_value = .35
        mr.inputs['To Min'].default_value = 1; mr.inputs['To Max'].default_value = 0; mr.clamp = True
        mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1
        mul.inputs[7].default_value = lin(hexcol)
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        L = nt.links.new
        L(src, sep.inputs[0]); L(sep.outputs[1], mr.inputs['Value']); L(src, mul.inputs[6])
        L(mr.outputs[0], mx.inputs[0]); L(src, mx.inputs[6]); L(mul.outputs[2], mx.inputs[7]); L(mx.outputs[2], pb.inputs['Base Color'])
        log.setdefault('tinted', []).append(m.name)
if suit: tint_white_parts(suit, '#0E6C70')
if hair:
    for m in hair.data.materials:
        if m and m.use_nodes:
            pb = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if pb: pb.inputs['Roughness'].default_value = .6

# 4. relaxed stance: lower the arms from the A-pose
if rig:
    bpy.context.view_layer.update()
    def hand_z(side):
        bpy.context.view_layer.update(); return (rig.matrix_world @ rig.pose.bones['lowerarm02.' + side].tail).z
    for side in ('L', 'R'):
        pb = rig.pose.bones['upperarm01.' + side]; pb.rotation_mode = 'XYZ'
        best = None
        for ax in range(3):
            for sgn in (1, -1):
                e = [0, 0, 0]; e[ax] = sgn * math.radians(38); pb.rotation_euler = e
                z = hand_z(side); x = abs((rig.matrix_world @ rig.pose.bones['lowerarm02.' + side].tail).x)
                if x > 0.12 and (best is None or z < best[0]): best = (z, ax, sgn)
        e = [0, 0, 0]
        if best: e[best[1]] = best[2] * math.radians(38)
        pb.rotation_euler = e; log['arm_' + side] = best

bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = ev.to_mesh()
top = max((body.matrix_world @ v.co).z for v in me.vertices); ev.to_mesh_clear(); log['height_m'] = round(top, 3)
HEAD = Vector((0, 0, top - 0.13)); MID = Vector((0, 0, top * 0.52))

# 5. soft cream studio, like the reference sheet
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = lin('#F4EAD6'); w.node_tree.nodes['Background'].inputs[1].default_value = .7
bpy.ops.mesh.primitive_plane_add(size=8); fl = bpy.context.active_object
FL = bpy.data.materials.new('floor'); FL.use_nodes = True; FL.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = lin('#EFE2C8')
FL.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9; fl.data.materials.append(FL)
def area(name, off, size, energy, color, tgt):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = energy; l.color = color
    o = bpy.data.objects.new(name, l); col.objects.link(o); o.location = tgt + Vector(off)
    o.rotation_euler = (-Vector(off)).to_track_quat('-Z', 'Y').to_euler()
area('key', (1.5, -1.8, 1.4), 1.6, 380, (1, .94, .86), MID); area('fill', (-1.8, -1.4, 0.6), 2.4, 140, (.9, .93, 1), MID)
area('rim', (-0.8, 1.6, 1.4), 1.2, 260, (.9, .92, 1), MID)
def camera(name, loc, tgt, lens, focus):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.dof.use_dof = True; cd.dof.aperture_fstop = 4
    o = bpy.data.objects.new(name, cd); col.objects.link(o); o.location = loc
    o.rotation_euler = (tgt - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cd.dof.focus_distance = (focus - Vector(loc)).length; return o
shots = [
 ('full_front', camera('cam_full_front', (0, -1.9, MID.z + .05), MID, 50, MID), 1080, 1350),
 ('full_34', camera('cam_full_34', (1.2, -1.5, MID.z + .1), MID, 50, MID), 1080, 1350),
 ('face', camera('cam_face', (0.45, -0.95, HEAD.z + .02), HEAD, 85, HEAD + Vector((0, -0.08, 0))), 1920, 1080),
]
try: sc.view_settings.view_transform = 'Khronos PBR Neutral'
except Exception as e: print(e)
sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
for d in pr.devices: d.use = d.type == 'METAL'
c = sc.cycles; c.device = 'GPU'; c.samples = 128; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
times = {}
for name, cam, rx, ry in shots:
    sc.camera = cam; sc.render.resolution_x = rx; sc.render.resolution_y = ry
    sc.render.filepath = REN + f'TLM_CHR_Ayaan_v02_{name}.png'
    t = time.time(); bpy.ops.render.render(write_still=True); times[name] = round(time.time() - t, 1); print('DONE', name, flush=True)
log['times'] = times
json.dump(log, open(REN + 'TLM_CHR_Ayaan_v02_log.json', 'w'), indent=1, default=str)
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print('ALLDONE', json.dumps(log, default=str), flush=True)
