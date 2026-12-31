# Taleemoo PILOT01: Ayaan greets the audience (16 s, 24 fps).
# Builds the animated shot from rig v02 and saves 07_Episodes/PILOT01/TLM_PILOT01_v01.blend.
# Run: blender -b --factory-startup -P ayaan_pilot01.py -- [stills]
import bpy, os, sys, math, json, time
from mathutils import Vector, Quaternion

ROOT = os.path.expanduser('~/Movies/Taleemoo')
EP = ROOT + '/07_Episodes/PILOT01'
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bpy.ops.wm.open_mainfile(filepath=ROOT + '/02_Characters/Ayaan/TLM_CHR_Ayaan_rig_v02.blend')
sc = bpy.context.scene; col = sc.collection; arm = bpy.data.objects['Ayaan_rig']
FPS, START, END, OFF = 24, 1, 384, 1.5          # voice starts at 1.5 s
sc.render.fps = FPS; sc.frame_start = START; sc.frame_end = END
env = json.load(open(ROOT + '/06_Audio/voices/TLM_AYAAN_PILOT01_line01_bholu_lipsync.json'))['env']
DIALS = [k for k in arm.keys() if k.startswith(('mouth_', 'brow_', 'lid_', 'eye_'))]

EXPR = {
 'neutral': {},
 'happy': {'mouth_smile_big': .5, 'lid_close_L': .05, 'lid_close_R': .05},
 'excited': {'mouth_smile_big': 1, 'mouth_open_wide': .8, 'brow_raise_L': .7, 'brow_raise_R': .7, 'lid_close_L': -.15, 'lid_close_R': -.15},
 'curious': {'mouth_flat': .6, 'brow_raise_L': 1},
 'laughing': {'mouth_smile_big': 1, 'mouth_open_wide': 1, 'brow_raise_L': .4, 'brow_raise_R': .4, 'eye_happy_closed': 1},
}
SCHED = [(1, 'neutral'), (30, 'happy'), (104, 'curious'), (150, 'excited'), (246, 'laughing'), (300, 'happy')]
BLINKS = [22, 128, 205, 330, 372]

def smooth(t): return t * t * (3 - 2 * t)
def base_expr(f):
    i = max(j for j, (fr, _) in enumerate(SCHED) if fr <= f)
    cur = EXPR[SCHED[i][1]]
    if i > 0 and f - SCHED[i][0] < 8:
        prev = EXPR[SCHED[i - 1][1]]; t = smooth((f - SCHED[i][0]) / 8)
        return {d: prev.get(d, 0) * (1 - t) + cur.get(d, 0) * t for d in DIALS}
    return {d: cur.get(d, 0) for d in DIALS}

# ---------- face: expressions + lip sync + blinks, keyed every frame
arm.animation_data_create()
act = bpy.data.actions.new('TLM_PILOT01_Ayaan'); arm.animation_data.action = act
for f in range(START, END + 1):
    v = base_expr(f)
    idx = int(((f - 1) / FPS - OFF) * FPS)
    if 0 <= idx < len(env):
        v['mouth_open_wide'] = min(1.0, env[idx] * 0.75); v['mouth_open_o'] = 0.0
    if v.get('eye_happy_closed', 0) < 0.5:
        for b in BLINKS:
            w = {b - 1: .6, b: 1, b + 1: 1, b + 2: .6}.get(f, 0)
            for s in ('L', 'R'): v['lid_close_' + s] = max(v['lid_close_' + s], w)
    for d in DIALS:
        arm[d] = float(v[d]); arm.keyframe_insert('["%s"]' % d, frame=f)

# ---------- body poses
def tail(bn):
    bpy.context.view_layer.update(); return arm.matrix_world @ arm.pose.bones[bn].tail
def qlocal(pbn, axis, ang):
    pbx = arm.pose.bones[pbn]; M = (arm.matrix_world @ pbx.bone.matrix_local).to_3x3()
    return Quaternion((M.inverted() @ Vector(axis)).normalized(), ang)
def reset_pose():
    for pbx in arm.pose.bones:
        pbx.rotation_mode = 'QUATERNION'; pbx.rotation_quaternion = (1, 0, 0, 0); pbx.location = (0, 0, 0)
def best_sign(pbn, axis, ang, metric):
    out = []
    for sg in (1, -1):
        arm.pose.bones[pbn].rotation_quaternion = qlocal(pbn, axis, sg * ang); out.append((metric(), sg))
    return max(out)[1]
reset_pose()
S_UP = best_sign('upper_arm.R', (0, 1, 0), 1.7, lambda: tail('upper_arm.R').z)
arm.pose.bones['upper_arm.R'].rotation_quaternion = qlocal('upper_arm.R', (0, 1, 0), S_UP * 1.7)
S_FA = best_sign('forearm.R', (0, 1, 0), 1.3, lambda: tail('hand.R').z)
BODY = [pb.name for pb in arm.pose.bones if pb.name != 'head']
def key_body(f, wave=None, hop=0.0):
    reset_pose()
    if wave is not None:
        arm.pose.bones['upper_arm.R'].rotation_quaternion = qlocal('upper_arm.R', (0, 1, 0), S_UP * 1.7)
        arm.pose.bones['forearm.R'].rotation_quaternion = qlocal('forearm.R', (0, 1, 0), S_FA * wave)
    arm.pose.bones['hips'].location = (0, hop, 0)
    for n in BODY:
        arm.pose.bones[n].keyframe_insert('rotation_quaternion', frame=f)
    arm.pose.bones['hips'].keyframe_insert('location', frame=f)
A, B = 1.3, 0.85
key_body(1); key_body(28)
for f, w in ((38, A), (46, B), (54, A), (62, B), (70, A), (78, B)): key_body(f, w)
key_body(92); key_body(228)
for f, h in ((236, .035), (244, 0), (252, .03), (260, 0), (268, .02), (276, 0)): key_body(f, hop=h)
key_body(304)
for f, w in ((314, A), (322, B), (330, A), (338, B), (346, A), (354, B)): key_body(f, w)
key_body(368); key_body(END)

# ---------- head: gentle sway, curious tilt
for f in range(START, END + 1, 4):
    tilt = 0.15 * smooth(min(1, max(0, (f - 104) / 10))) * (1 - smooth(min(1, max(0, (f - 142) / 10))))
    sway = 0.035 * math.sin(2 * math.pi * f / 96)
    nod = 0.05 * math.sin(2 * math.pi * f / 12) * (1 if 246 <= f <= 290 else 0)
    hp = arm.pose.bones['head']
    hp.rotation_quaternion = qlocal('head', (0, 1, 0), tilt + sway * 0.4) @ qlocal('head', (1, 0, 0), nod) @ qlocal('head', (0, 0, 1), sway)
    hp.keyframe_insert('rotation_quaternion', frame=f)

# ---------- camera: slow push in, drift, pull back
tgt = bpy.data.objects.new('cam_target', None); col.objects.link(tgt); tgt.location = (0, 0, 0.62)
foc = bpy.data.objects.new('cam_focus', None); col.objects.link(foc); foc.location = (0, -0.12, 0.84)
cd = bpy.data.cameras.new('cam_pilot'); cd.lens = 50; cd.sensor_width = 36
cd.dof.use_dof = True; cd.dof.focus_object = foc; cd.dof.aperture_fstop = 2.8
cam = bpy.data.objects.new('cam_pilot', cd); col.objects.link(cam); sc.camera = cam
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
for f, loc in ((1, (0, -2.3, 0.62)), (90, (0.12, -1.45, 0.72)), (200, (-0.08, -1.35, 0.74)), (300, (0.05, -1.55, 0.7)), (END, (0, -2.2, 0.64))):
    cam.location = loc; cam.keyframe_insert('location', frame=f)

# ---------- render settings: EEVEE for the pilot
sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 32
try: sc.eevee.use_raytracing = True
except Exception as e: print(e)
sc.render.resolution_x = 1920; sc.render.resolution_y = 1080; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = EP + '/frames/f_'
os.makedirs(EP + '/frames', exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=EP + '/TLM_PILOT01_v01.blend')
print('SAVED', flush=True)

if args and args[0] == 'stills':
    os.makedirs(EP + '/stills', exist_ok=True)
    for f in (20, 60, 125, 180, 260, 340):
        sc.frame_set(f); sc.render.filepath = EP + '/stills/s_%04d.png' % f
        t = time.time(); bpy.ops.render.render(write_still=True); print('STILL', f, round(time.time() - t, 1), flush=True)
print('ALLDONE', flush=True)
