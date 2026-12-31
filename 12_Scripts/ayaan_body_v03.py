# Taleemoo: Ayaan 3D head test v01 (look and render-time test, not final model).
# Run: blender -b --factory-startup -P ayaan_headtest.py
import bpy, bmesh, math, os, time, json
from mathutils import Vector

ROOT = os.path.expanduser('~/Movies/Taleemoo')
BLEND = ROOT + '/02_Characters/Ayaan/TLM_CHR_Ayaan_body_v03.blend'
REN = ROOT + '/08_Renders/'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; col = sc.collection

def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4) for x in c) + (1.0,)

def mat(name, c, rough=.5, sss=0, ssr=.02, coat=0, sheen=0, bump=0, bscale=200):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; I = b.inputs
    I['Base Color'].default_value = lin(c); I['Roughness'].default_value = rough
    I['Subsurface Weight'].default_value = sss; I['Subsurface Scale'].default_value = ssr
    I['Subsurface Radius'].default_value = (1, .45, .3)
    I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .04
    I['Sheen Weight'].default_value = sheen
    if bump:
        tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = bscale; n.inputs['Detail'].default_value = 4
        bu = nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = bump; bu.inputs['Distance'].default_value = .002
        nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs[0], bu.inputs['Height']); nt.links.new(bu.outputs[0], I['Normal'])
    return m

def cornea_mat():
    m = bpy.data.materials.new('cornea'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; N.clear()
    o = N.new('ShaderNodeOutputMaterial'); mx = N.new('ShaderNodeMixShader'); t = N.new('ShaderNodeBsdfTransparent')
    g = N.new('ShaderNodeBsdfPrincipled'); g.inputs['Roughness'].default_value = 0.02
    g.inputs['Transmission Weight'].default_value = 1.0; g.inputs['IOR'].default_value = 1.4
    fr = N.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.6
    L = nt.links.new; L(fr.outputs[0], mx.inputs[0]); L(t.outputs[0], mx.inputs[1]); L(g.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0])
    return m

SKIN = mat('skin', '#E2A574', .5, sss=.25, ssr=.02, sheen=.1)
SKIN_D = mat('skin_dark', '#D8925E', .5, sss=.25, ssr=.02)
SCLERA = mat('sclera', '#FBF7F2', .3, sss=.1)
IRIS = mat('iris', '#5A3214', .3, coat=.5)
PUPIL = mat('pupil', '#120A06', .3)
CORNEA = cornea_mat()
LASH = mat('lash', '#2A1810', .5)
BROW = mat('brow', '#3A2216', .6)
LIP = mat('mouth_line', '#8A3424', .5)
BLUSH = mat('blush', '#F08A7A', .6, sss=.3)
HAIR = mat('hair', '#2A1A10', .72, bump=.03, bscale=90)
TEAL = mat('teal_top', '#08474B', .85, sheen=.05, bump=.06, bscale=300)
TEAL_D = mat('teal_trim', '#063A3E', .7)

def smooth(o):
    for p in o.data.polygons: p.use_smooth = True

def sphere(name, loc, scale, m, seg=64, ring=32, quat=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=1, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = scale
    if quat is not None:
        o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = quat
    o.data.materials.append(m); smooth(o); return o

def tube(name, pts, radii, bev, m):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = bev
    cu.bevel_resolution = 6; cu.use_fill_caps = True; cu.resolution_u = 16
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p, r in zip(sp.bezier_points, pts, radii):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'; bp.radius = r
    o = bpy.data.objects.new(name, cu); col.objects.link(o); cu.materials.append(m); return o

# ---------- head: soft, rounded, chubby cheeks
HC = Vector((0, 0, 0.82)); R = 0.2
bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=96, radius=1)
head = bpy.context.active_object; head.name = 'Ayaan_head'
for v in head.data.vertices:
    x, y, z = v.co
    w = 1 + 0.08 * max(0, -z) + 0.03 * max(0, z)
    cheek = math.exp(-((z + 0.35) ** 2) / 0.06) * max(0, -y) ** 2 * 0.16
    jaw = 1 - 0.22 * max(0, -z - 0.4)
    v.co = Vector((x * 0.96 * w * (1 + cheek) * jaw, y * 0.93 * (1 + cheek * 0.6), z * 1.0)) * R + HC
smooth(head); head.data.materials.append(SKIN)
bpy.context.view_layer.update()

def surf(dx, dy, dz):
    d = Vector((dx, dy, dz)).normalized()
    ok, loc, nor, _ = head.ray_cast(HC + d * 0.6, -d)
    return loc, nor

# ---------- eyes, lids, lashes, brows
for s in (-1, 1):
    p, n = surf(0.36 * s, -1, -0.02)
    r = 0.05; c = p - n * 0.022
    g = (n + Vector((0, -1.6, 0)) + Vector((-s * 0.15, 0, 0))).normalized()
    q = Vector((0, 0, 1)).rotation_difference(g)
    sphere('eye_sclera', c, (r, r, r), SCLERA)
    sphere('eye_iris', c + g * (r - 0.010), (0.031, 0.031, 0.012), IRIS, quat=q)
    sphere('eye_pupil', c + g * (r - 0.0085), (0.018, 0.018, 0.0115), PUPIL, quat=q)
    sphere('eye_cornea', c, (r + 0.0015,) * 3, CORNEA)
    lr = r + 0.003
    lid = sphere('lid_upper', c, (lr,) * 3, SKIN, seg=64, ring=48)
    bm = bmesh.new(); bm.from_mesh(lid.data)
    kill = [v for v in bm.verts if v.co.z * lr < 0.042 or v.co.dot(n) < -0.35]
    bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(lid.data); bm.free()
    lid.modifiers.new('sol', 'SOLIDIFY').thickness = 0.003
    h = 0.042; rho = math.sqrt((r + 0.004) ** 2 - h ** 2)
    nxy = Vector((n.x, n.y, 0)).normalized(); perp = Vector((-nxy.y, nxy.x, 0))
    pts = [c + (math.cos(math.radians(a)) * nxy + math.sin(math.radians(a)) * perp) * rho + Vector((0, 0, h)) for a in range(-75, 80, 15)]
    tube('lash_line', pts, [0.3] + [1] * (len(pts) - 2) + [0.3], 0.0035, LASH)
    bpts = []
    for t in (0.15, 0.29, 0.43, 0.58):
        bl, bn = surf(s * t, -1, 0.27 + 0.05 * math.sin(math.pi * (t - 0.15) / 0.43))
        bpts.append(bl + bn * 0.006)
    tube('brow', bpts, [0.5, 1, 1, 0.4], 0.0075, BROW)
    bl, bn = surf(0.55 * s, -1, -0.24)
    sphere('blush', bl - bn * 0.002, (0.03, 0.024, 0.004), BLUSH, quat=Vector((0, 0, 1)).rotation_difference(bn))
    sphere('ear', HC + Vector((0.205 * s, 0.005, -0.02)), (0.024, 0.019, 0.037), SKIN)

# ---------- nose and warm smile
nl, nn = surf(0, -1, -0.2)
sphere('nose', nl + nn * 0.004, (0.02, 0.015, 0.014), SKIN_D)
mpts = []
for x in (-0.2, -0.13, -0.065, 0, 0.065, 0.13, 0.2):
    ml, mn = surf(x, -1, -0.40 + 0.09 * (x / 0.2) ** 2)
    mpts.append(ml + mn * 0.002)
tube('smile', mpts, [0.4, 0.9, 1, 1, 1, 0.9, 0.4], 0.0065, LIP)

# ---------- hair: one soft sculpted shape with a natural fringe (no tuft)
bpy.ops.mesh.primitive_uv_sphere_add(segments=160, ring_count=96, radius=1)
hair = bpy.context.active_object; hair.name = 'hair'
bm = bmesh.new(); bm.from_mesh(hair.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-4], context='VERTS')
for v in bm.verts:
    x, y, z = v.co
    e = math.asin(max(-1.0, min(1.0, z)))
    phi = math.atan2(x, -y); cf = math.cos(phi)
    t = math.radians(6 + 18 * cf - 8 * max(0, -cf) - 7.0 * (0.5 + 0.5 * math.cos(7 * phi)) * max(0, cf) ** 2)
    e2 = t + e * (math.pi / 2 - t) / (math.pi / 2)
    d = Vector((math.sin(phi) * math.cos(e2), -math.cos(phi) * math.cos(e2), math.sin(e2)))
    ok, loc, nor, _ = head.ray_cast(HC + d * 0.6, -d)
    k = (e2 - t) / max(1e-3, math.pi / 2 - t)
    off = 0.005 + 0.024 * k ** 0.8 + 0.010 * max(0, cf) * math.exp(-((k - 0.15) ** 2) / 0.02)
    v.co = loc + d * off
bm.to_mesh(hair.data); bm.free()
smooth(hair); hair.data.materials.append(HAIR)
so = hair.modifiers.new('sol', 'SOLIDIFY'); so.thickness = 0.012; so.offset = -1
sb = hair.modifiers.new('sub', 'SUBSURF'); sb.levels = 1; sb.render_levels = 2

# ---------- white tupi (prayer cap), knitted, sitting over the hair
CAP = mat('tupi_white', '#F4F1EA', .9, sheen=.4)
ct = CAP.node_tree; cb = ct.nodes['Principled BSDF']
tco = ct.nodes.new('ShaderNodeTexCoord'); vo = ct.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 260
wv = ct.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = 60
add = ct.nodes.new('ShaderNodeMath'); add.operation = 'ADD'
bmp = ct.nodes.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = .8; bmp.inputs['Distance'].default_value = .001
ct.links.new(tco.outputs['Object'], vo.inputs['Vector']); ct.links.new(tco.outputs['Object'], wv.inputs['Vector'])
ct.links.new(vo.outputs[0], add.inputs[0]); ct.links.new(wv.outputs[1], add.inputs[1]); ct.links.new(add.outputs[0], bmp.inputs['Height']); ct.links.new(bmp.outputs[0], cb.inputs['Normal'])
def cap_edge(phi):
    return math.radians(27 + 3 * math.cos(phi))
bpy.ops.mesh.primitive_uv_sphere_add(segments=160, ring_count=96, radius=1)
capo = bpy.context.active_object; capo.name = 'tupi'
bm = bmesh.new(); bm.from_mesh(capo.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-4], context='VERTS')
for v in bm.verts:
    x, y, z = v.co
    e = math.asin(max(-1.0, min(1.0, z))); phi = math.atan2(x, -y); t = cap_edge(phi)
    e2 = t + e * (math.pi / 2 - t) / (math.pi / 2)
    d = Vector((math.sin(phi) * math.cos(e2), -math.cos(phi) * math.cos(e2), math.sin(e2)))
    ok, loc, nor, _ = head.ray_cast(HC + d * 0.6, -d)
    k = (e2 - t) / max(1e-3, math.pi / 2 - t)
    cf = math.cos(phi); th = math.radians(6 + 18 * cf - 8 * max(0, -cf) - 7.0 * (0.5 + 0.5 * math.cos(7 * phi)) * max(0, cf) ** 2)
    kh = max(0.0, (e2 - th) / max(1e-3, math.pi / 2 - th))
    v.co = loc + d * (0.005 + 0.024 * kh ** 0.8 + 0.010 * max(0, cf) * math.exp(-((kh - 0.15) ** 2) / 0.02) + 0.005)
bm.to_mesh(capo.data); bm.free(); smooth(capo); capo.data.materials.append(CAP)
cs = capo.modifiers.new('sol', 'SOLIDIFY'); cs.thickness = 0.006; cs.offset = -1
cv = capo.modifiers.new('sub', 'SUBSURF'); cv.levels = 1; cv.render_levels = 2
cu = bpy.data.curves.new('tupi_band', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0045; cu.bevel_resolution = 6
spl = cu.splines.new('BEZIER'); n = 36; spl.bezier_points.add(n - 1); spl.use_cyclic_u = True
for i, bp in enumerate(spl.bezier_points):
    phi = 2 * math.pi * i / n; t = cap_edge(phi)
    d = Vector((math.sin(phi) * math.cos(t), -math.cos(phi) * math.cos(t), math.sin(t)))
    ok, loc, nor, _ = head.ray_cast(HC + d * 0.6, -d)
    cf = math.cos(phi); th = math.radians(6 + 18 * cf - 8 * max(0, -cf) - 7.0 * (0.5 + 0.5 * math.cos(7 * phi)) * max(0, cf) ** 2); kh = max(0.0, (t - th) / max(1e-3, math.pi / 2 - th))
    bp.co = loc + d * (0.005 + 0.024 * kh ** 0.8 + 0.010 * max(0, cf) * math.exp(-((kh - 0.15) ** 2) / 0.02) + 0.007); bp.handle_left_type = bp.handle_right_type = 'AUTO'
band = bpy.data.objects.new('tupi_band', cu); col.objects.link(band); cu.materials.append(CAP)

# ---------- full body, cartoon proportions (head is about 2/5 of total height)
DENIM = mat('pyjama_white', '#F2EFE8', .85, sheen=.3, bump=.05, bscale=500)
GOLD = mat('button_gold', '#D9B25A', .35, coat=.4)
SHOE = mat('trainer_white', '#F3F1EC', .5, coat=.2)
SOLE = mat('trainer_sole', '#CFCAC2', .6)
bpy.ops.mesh.primitive_cylinder_add(radius=0.04, depth=0.08, location=(0, 0, 0.62)); nk = bpy.context.active_object; nk.data.materials.append(SKIN); smooth(nk)
# panjabi: knee-length tunic built from a profile
prof = [(0.635, 0.045), (0.615, 0.09), (0.595, 0.116), (0.56, 0.127), (0.5, 0.123), (0.42, 0.121), (0.34, 0.127), (0.27, 0.135), (0.2, 0.141)]
SEG = 64; pme = bpy.data.meshes.new('panjabi'); pbm = bmesh.new(); rings = []
for z, rr in prof:
    rings.append([pbm.verts.new((rr * math.cos(2 * math.pi * i / SEG), 0.78 * rr * math.sin(2 * math.pi * i / SEG), z)) for i in range(SEG)])
for ra, rb in zip(rings, rings[1:]):
    for i in range(SEG): pbm.faces.new((ra[i], ra[(i + 1) % SEG], rb[(i + 1) % SEG], rb[i]))
bmesh.ops.recalc_face_normals(pbm, faces=pbm.faces[:]); pbm.to_mesh(pme); pbm.free()
pj = bpy.data.objects.new('panjabi', pme); col.objects.link(pj); pme.materials.append(TEAL); pme.materials.append(TEAL_D)
for pf in pme.polygons:
    pf.use_smooth = True
    if pf.center.z < 0.235: pf.material_index = 1
pjs = pj.modifiers.new('sol', 'SOLIDIFY'); pjs.thickness = 0.006; pjs.offset = 0
pjv = pj.modifiers.new('sub', 'SUBSURF'); pjv.levels = 1; pjv.render_levels = 2
sphere('placket', (0, -0.095, 0.57), (0.012, 0.004, 0.055), TEAL_D)
for bz in (0.605, 0.575, 0.545): sphere('button', (0, -0.1, bz), (0.005, 0.004, 0.005), GOLD)
bpy.ops.mesh.primitive_cylinder_add(radius=0.047, depth=0.022, location=(0, -0.002, 0.64)); cl = bpy.context.active_object; cl.scale = (1, 0.88, 1); cl.data.materials.append(TEAL_D); smooth(cl)
sphere('trousers_seat', (0, 0, 0.355), (0.108, 0.084, 0.06), DENIM)
for s in (-1, 1):
    sphere('shoulder', (0.118 * s, 0, 0.555), (0.045, 0.045, 0.05), TEAL)
    tube('sleeve', [Vector((0.135 * s, 0, 0.55)), Vector((0.165 * s, -0.008, 0.45)), Vector((0.178 * s, -0.018, 0.372))], [1.05, 1, 0.95], 0.034, TEAL)
    sphere('cuff', (0.178 * s, -0.018, 0.372), (0.033, 0.033, 0.008), TEAL_D)
    tube('arm', [Vector((0.135 * s, 0, 0.545)), Vector((0.165 * s, -0.008, 0.45)), Vector((0.178 * s, -0.018, 0.37))], [1, 0.92, 0.85], 0.027, SKIN)
    pc = Vector((0.183 * s, -0.02, 0.33))
    sphere('palm', pc, (0.024, 0.017, 0.03), SKIN)
    for i in range(4):
        fb = pc + Vector((-0.004 * s, -0.016 + 0.011 * i, -0.022))
        tube('finger', [fb, fb + Vector((-0.002 * s, 0, -0.013)), fb + Vector((-0.007 * s, 0, -0.022))], [1, 0.95, 0.85], 0.0072, SKIN)
    tb = pc + Vector((-0.012 * s, -0.018, -0.004))
    tube('thumb', [tb, tb + Vector((-0.008 * s, -0.008, -0.01)), tb + Vector((-0.012 * s, -0.01, -0.02))], [1, 0.95, 0.85], 0.0078, SKIN)
    tube('leg', [Vector((0.052 * s, 0, 0.35)), Vector((0.057 * s, 0, 0.2)), Vector((0.058 * s, 0.002, 0.075))], [1, 0.93, 0.9], 0.042, DENIM)
    sphere('trainer', (0.058 * s, -0.018, 0.04), (0.044, 0.074, 0.034), SHOE)
    sphere('trainer_sole', (0.058 * s, -0.018, 0.014), (0.047, 0.078, 0.013), SOLE)
    st = sphere('trainer_stripe', (0.058 * s + 0.041 * s, -0.012, 0.042), (0.004, 0.04, 0.012), TEAL)
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0)); flo = bpy.context.active_object
FLM = mat('floor_cream', '#EFE2C8', .9); flo.data.materials.append(FLM)

# ---------- world, lights, cameras
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; N = nt.nodes; N.clear()
tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); cr = N.new('ShaderNodeValToRGB'); bg = N.new('ShaderNodeBackground'); ou = N.new('ShaderNodeOutputWorld')
cr.color_ramp.elements[0].color = lin('#FFE7C7'); cr.color_ramp.elements[1].color = lin('#BFDDEE')
bg.inputs[1].default_value = 0.6
nt.links.new(tc.outputs['Window'], sp.inputs[0]); nt.links.new(sp.outputs[1], cr.inputs[0]); nt.links.new(cr.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], ou.inputs[0])

def area(name, loc, size, energy, color):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = energy; l.color = color
    o = bpy.data.objects.new(name, l); col.objects.link(o); o.location = loc
    o.rotation_euler = (HC - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
area('key', (1.4, -1.6, 1.7), 1.2, 260, (1, .93, .85))
area('fill', (-1.6, -1.2, 1.0), 2.0, 70, (.85, .9, 1))
area('rim_cool', (-0.9, 1.3, 1.1), 1.0, 130, (.8, .85, 1))
area('rim_warm', (1.0, 1.2, 1.2), 0.8, 150, (1, .85, .7))

def camera(name, loc, target, focus):
    cd = bpy.data.cameras.new(name); cd.lens = 65; cd.sensor_width = 36
    cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.8
    o = bpy.data.objects.new(name, cd); col.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cd.dof.focus_distance = (focus - Vector(loc)).length; return o
eyeR, _ = surf(0.36, -1, -0.02)
MID = Vector((0, 0, 0.52))
def camera2(name, loc, tgt, lens, focus):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.dof.use_dof = True; cd.dof.aperture_fstop = 5.6
    o = bpy.data.objects.new(name, cd); col.objects.link(o); o.location = loc
    o.rotation_euler = (tgt - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cd.dof.focus_distance = (focus - Vector(loc)).length; return o
camFF = camera2('cam_full_front', (0, -2.0, 0.6), MID, 50, MID)
camF34 = camera2('cam_full_34', (1.3, -1.55, 0.66), MID, 50, MID)
cam34 = camera('cam_face_34', (0.72, -1.42, 0.97), (0, 0, 0.84), eyeR)
# ---------- render both engines, both views, and time them
sc.render.resolution_x = 1920; sc.render.resolution_y = 1080; sc.render.fps = 24
try: sc.view_settings.view_transform = 'Khronos PBR Neutral'
except Exception as e: print('cm', e)

def setup_cycles():
    sc.render.engine = 'CYCLES'
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = (d.type == 'METAL')
    c = sc.cycles; c.device = 'GPU'; c.samples = 128; c.use_adaptive_sampling = True; c.adaptive_threshold = .02
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 8; c.transmission_bounces = 8; c.transparent_max_bounces = 16

def setup_eevee():
    sc.render.engine = 'BLENDER_EEVEE'; e = sc.eevee; e.taa_render_samples = 64
    for k in ('use_raytracing', 'use_shadows'):
        try: setattr(e, k, True)
        except Exception as ex: print('eevee', k, ex)

times = {}
shots = [('cycles', 'full_front', camFF, 1080, 1350), ('cycles', 'full_34', camF34, 1080, 1350), ('cycles', 'face_34', cam34, 1920, 1080), ('eevee', 'full_front', camFF, 1080, 1350)]
for eng, name, cam, rx, ry in shots:
    (setup_cycles if eng == 'cycles' else setup_eevee)()
    sc.camera = cam; sc.render.resolution_x = rx; sc.render.resolution_y = ry
    sc.render.filepath = REN + f'TLM_CHR_Ayaan_body_v03_{name}_{eng}.png'
    t = time.time(); bpy.ops.render.render(write_still=True); times[f'{eng}_{name}'] = round(time.time() - t, 1); print('DONE', eng, name, times[f'{eng}_{name}'], flush=True)
json.dump(times, open(REN + 'TLM_CHR_Ayaan_body_v03_times.json', 'w'), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print('ALLDONE', flush=True)
