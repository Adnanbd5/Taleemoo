# Taleemoo: Ayaan 3D head test v01 (look and render-time test, not final model).
# Run: blender -b --factory-startup -P ayaan_headtest.py
import bpy, bmesh, math, os, time, json
from mathutils import Vector, Quaternion, Matrix

ROOT = os.path.expanduser('~/Movies/Taleemoo')
BLEND = ROOT + '/02_Characters/Ayaan/TLM_CHR_Ayaan_rig_v02.blend'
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

EYE = {}
# ---------- eyes, lids, lashes, brows
for s in (-1, 1):
    p, n = surf(0.36 * s, -1, -0.02)
    r = 0.05; c = p - n * 0.022
    EYE[s] = (c.copy(), n.copy())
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
pass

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

# ================= FACE CONTROLS =================
def curve_coords(pts, radii, bev):
    o = tube('tmp', pts, radii, bev, LIP); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh()
    co = [v.co.copy() for v in me.vertices]; fc = [tuple(pp.vertices) for pp in me.polygons]
    ev.to_mesh_clear(); bpy.data.objects.remove(o); return co, fc
def shaped(name, base, keys, m):
    co, fc = base; me = bpy.data.meshes.new(name); me.from_pydata(co, [], fc); me.update()
    o = bpy.data.objects.new(name, me); col.objects.link(o); me.materials.append(m)
    for pp in me.polygons: pp.use_smooth = True
    o.shape_key_add(name='Basis')
    for kn, (kco, _) in keys.items():
        k = o.shape_key_add(name=kn)
        for i, cc in enumerate(kco): k.data[i].co = cc
    return o
def mouth_pts(w=1.0, c=0.09, z0=-0.40, a=0.0):
    out = []
    for x in (-0.2, -0.13, -0.065, 0, 0.065, 0.13, 0.2):
        xx = x * w; ml, mn = surf(xx, -1, z0 + c * (x / 0.2) ** 2 + a * (x / 0.2)); out.append(ml + mn * 0.002)
    return out
MR = [0.4, 0.9, 1, 1, 1, 0.9, 0.4]
mouth = shaped('mouth', curve_coords(mouth_pts(), MR, 0.0065), {
    'smile_big': curve_coords(mouth_pts(1.15, 0.14), MR, 0.0065),
    'frown': curve_coords(mouth_pts(0.8, -0.07, -0.42), MR, 0.0065),
    'flat': curve_coords(mouth_pts(0.75, 0.0), MR, 0.0065),
    'sheepish': curve_coords(mouth_pts(0.85, 0.05, -0.40, 0.05), MR, 0.0065)}, LIP)
def brow_pts(s, dz=0.0, di=0.0, do=0.0):
    out = []
    for t in (0.15, 0.29, 0.43, 0.58):
        u = (t - 0.15) / 0.43
        bl, bn = surf(s * t, -1, 0.27 + 0.05 * math.sin(math.pi * u) + dz + di * (1 - u) + do * u); out.append(bl + bn * 0.006)
    return out
BRW = [0.5, 1, 1, 0.4]
brows = {}
for s in (-1, 1):
    brows[s] = shaped('brow_' + ('L' if s > 0 else 'R'), curve_coords(brow_pts(s), BRW, 0.0075), {
        'raise': curve_coords(brow_pts(s, 0.05), BRW, 0.0075),
        'worried': curve_coords(brow_pts(s, 0.0, 0.05, -0.01), BRW, 0.0075),
        'frown': curve_coords(brow_pts(s, -0.01, -0.04, 0.01), BRW, 0.0075)}, BROW)
# open mouth: a dark shape that grows from nothing
MOUTH_IN = mat('mouth_inside', '#5A1A1A', .6)
ol, on_ = surf(0, -1, -0.45)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=ol - on_ * 0.004)
mo = bpy.context.active_object; mo.name = 'mouth_open'; mo.rotation_mode = 'QUATERNION'
mo.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(on_); mo.data.materials.append(MOUTH_IN); smooth(mo)
unit = [v.co.copy() for v in mo.data.vertices]
for v, u in zip(mo.data.vertices, unit): v.co = u * 0.0005
mo.shape_key_add(name='Basis')
for kn, sz in (('open_wide', (0.055, 0.036, 0.008)), ('open_o', (0.022, 0.027, 0.008))):
    k = mo.shape_key_add(name=kn)
    for i, u in enumerate(unit): k.data[i].co = Vector((u.x * sz[0], u.y * sz[1], u.z * sz[2]))
# eyelids rotate about each eye's centre; lash lines ride on them
lids = sorted([o for o in bpy.data.objects if o.name.startswith('lid_upper')], key=lambda o: o.location.x)
lashes = sorted([o for o in bpy.data.objects if o.name.startswith('lash_line')], key=lambda o: sum(pt.co.x for pt in o.data.splines[0].bezier_points))
LID = {}
for lid, lash, s in zip(lids, lashes, (-1, 1)):
    c, n = EYE[s]; ax = Vector((0, 0, 1)).cross(n).normalized()
    lid.rotation_mode = 'AXIS_ANGLE'; lid.rotation_axis_angle = (0.0, ax.x, ax.y, ax.z)
    bpy.context.view_layer.update(); lash.parent = lid; lash.matrix_parent_inverse = lid.matrix_world.inverted()
    LID[s] = lid

# closed happy eyes: a soft lid that covers the eye, with a dark upward curve
HAPPY = []
for s in (-1, 1):
    c, n = EYE[s]; Rc = 0.056
    right = Vector((0, 0, 1)).cross(n).normalized(); up = n.cross(right).normalized()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=1, location=c)
    cv_ = bpy.context.active_object; cv_.name = 'eye_cover'; cv_.data.materials.append(SKIN); smooth(cv_)
    unit = [v.co.copy() for v in cv_.data.vertices]
    for v, u in zip(cv_.data.vertices, unit): v.co = u * 0.0005
    cv_.shape_key_add(name='Basis'); k = cv_.shape_key_add(name='show')
    for i, u in enumerate(unit): k.data[i].co = u * Rc
    pts = []
    for u in (-1, -0.5, 0, 0.5, 1):
        off = right * 0.03 * u + up * (0.012 * (1 - u * u) - 0.002)
        pts.append(c + (n * Rc + off).normalized() * (Rc + 0.0025))
    full = curve_coords(pts, [0.5, 0.9, 1, 0.9, 0.5], 0.0042)
    cen = sum(full[0], Vector()) / len(full[0])
    arc = shaped('eye_closed_arc', ([cen + (q - cen) * 0.001 for q in full[0]], full[1]), {'show': full}, LASH)
    HAPPY += [cv_, arc]
# teeth and tongue inside the open mouth
TEETH = mat('teeth', '#FBF8F2', .3); TONGUE = mat('tongue', '#E8737A', .45, sss=.2)
MOUTH_EXTRA = []
for nm, mtl, off, sz in (('teeth', TEETH, (0, 0.016, 0.004), (0.036, 0.008, 0.005)), ('tongue', TONGUE, (0, -0.017, 0.003), (0.026, 0.011, 0.005))):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=mo.location)
    t_ = bpy.context.active_object; t_.name = nm; t_.rotation_mode = 'QUATERNION'; t_.rotation_quaternion = mo.rotation_quaternion
    t_.data.materials.append(mtl); smooth(t_)
    unit = [v.co.copy() for v in t_.data.vertices]; ov = Vector(off)
    for v, u in zip(t_.data.vertices, unit): v.co = ov + u * 0.0005
    t_.shape_key_add(name='Basis'); k = t_.shape_key_add(name='open_wide')
    for i, u in enumerate(unit): k.data[i].co = ov + Vector((u.x * sz[0], u.y * sz[1], u.z * sz[2]))
    MOUTH_EXTRA.append(t_)

# ================= SKELETON =================
ad = bpy.data.armatures.new('Ayaan_rig'); arm = bpy.data.objects.new('Ayaan_rig', ad); col.objects.link(arm)
bpy.context.view_layer.objects.active = arm; arm.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
B = {}
def bone(name, h, t, parent=None, conn=False):
    eb = ad.edit_bones.new(name); eb.head = h; eb.tail = t
    if parent: eb.parent = B[parent]; eb.use_connect = conn
    B[name] = eb
bone('hips', (0, 0, 0.33), (0, 0, 0.42)); bone('spine', (0, 0, 0.42), (0, 0, 0.56), 'hips', True)
bone('neck', (0, 0, 0.56), (0, 0, 0.64), 'spine', True); bone('head', (0, 0, 0.64), (0, 0, 1.0), 'neck', True)
for s, S in ((1, 'L'), (-1, 'R')):
    bone('upper_arm.' + S, (0.13 * s, 0, 0.55), (0.165 * s, -0.008, 0.45), 'spine')
    bone('forearm.' + S, (0.165 * s, -0.008, 0.45), (0.178 * s, -0.018, 0.372), 'upper_arm.' + S, True)
    bone('hand.' + S, (0.178 * s, -0.018, 0.372), (0.184 * s, -0.022, 0.30), 'forearm.' + S, True)
    bone('thigh.' + S, (0.052 * s, 0, 0.35), (0.057 * s, 0, 0.2), 'hips')
    bone('shin.' + S, (0.057 * s, 0, 0.2), (0.058 * s, 0.002, 0.075), 'thigh.' + S, True)
    bone('foot.' + S, (0.058 * s, 0.002, 0.06), (0.058 * s, -0.07, 0.03), 'shin.' + S)
bpy.ops.object.mode_set(mode='OBJECT')

# head and face parts follow the head bone
HEADP = ('Ayaan_head', 'eye_', 'lid_upper', 'blush', 'ear', 'nose', 'mouth', 'hair', 'tupi', 'brow_', 'teeth', 'tongue')
bpy.context.view_layer.update()
for o in list(col.objects):
    if o.name.startswith(HEADP) and o.parent is None:
        o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = 'head'
        hp = arm.pose.bones['head']; o.matrix_parent_inverse = (arm.matrix_world @ hp.matrix @ Matrix.Translation((0, hp.bone.length, 0))).inverted()

# body parts: convert, weight to nearby bones, join
RULES = [(('panjabi', 'placket', 'button', 'Cylinder', 'trousers_seat'), ('hips', 'spine', 'neck')),
         (('shoulder',), ('spine', 'upper_arm.{S}')), (('sleeve', 'cuff', 'arm'), ('upper_arm.{S}', 'forearm.{S}')),
         (('palm', 'finger', 'thumb'), ('hand.{S}',)), (('leg', 'trainer'), ('thigh.{S}', 'shin.{S}', 'foot.{S}'))]
def seg_dist(p, a, b):
    ab = b - a; t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared)); return (p - (a + ab * t)).length
body_parts = []
for o in list(col.objects):
    if o.parent is not None or o.type not in ('MESH', 'CURVE') or o.name.startswith(('Plane', 'Ayaan_rig')): continue
    rule = next((bn for pre, bn in RULES if o.name.startswith(pre)), None)
    if rule is None: continue
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target='MESH')
    o = bpy.context.active_object
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    cx = sum(p.x for p in pts) / max(1, len(pts)); S = 'L' if cx > 0 else 'R'
    names = [x.format(S=S) for x in rule]
    segs = [(nm, arm.matrix_world @ ad.bones[nm].head_local, arm.matrix_world @ ad.bones[nm].tail_local) for nm in names]
    groups = {nm: o.vertex_groups.new(name=nm) for nm in names}
    for i, p in enumerate(pts):
        d = sorted((seg_dist(p, h, t), nm) for nm, h, t in segs)
        if len(d) == 1 or d[1][0] > 1.6 * d[0][0] + 0.02: groups[d[0][1]].add([i], 1.0, 'REPLACE')
        else:
            w1 = d[1][0] / (d[0][0] + d[1][0] + 1e-6); groups[d[0][1]].add([i], w1, 'REPLACE'); groups[d[1][1]].add([i], 1 - w1, 'REPLACE')
    body_parts.append(o)
bpy.ops.object.select_all(action='DESELECT')
for o in body_parts: o.select_set(True)
pj_obj = next(o for o in body_parts if o.name.startswith('panjabi')); bpy.context.view_layer.objects.active = pj_obj
bpy.ops.object.join(); BODY = bpy.context.active_object; BODY.name = 'Ayaan_body'
mw = BODY.matrix_world.copy(); BODY.parent = arm; BODY.matrix_world = mw
BODY.modifiers.new('Armature', 'ARMATURE').object = arm

# dials on the rig, driving the face
DIALS = ['mouth_smile_big', 'mouth_frown', 'mouth_flat', 'mouth_sheepish', 'mouth_open_wide', 'mouth_open_o',
         'brow_raise_L', 'brow_raise_R', 'brow_worried', 'brow_frown', 'lid_close_L', 'lid_close_R', 'eye_happy_closed']
for dname in DIALS: arm[dname] = 0.0
def drive(owner, path, prop, expr='v', index=-1):
    fcv = owner.driver_add(path, index) if index >= 0 else owner.driver_add(path)
    dv = fcv.driver; dv.type = 'SCRIPTED'; var = dv.variables.new(); var.name = 'v'
    var.targets[0].id = arm; var.targets[0].data_path = '["%s"]' % prop; dv.expression = expr
kb = mouth.data.shape_keys.key_blocks
for kn, pr in (('smile_big', 'mouth_smile_big'), ('frown', 'mouth_frown'), ('flat', 'mouth_flat'), ('sheepish', 'mouth_sheepish')): drive(kb[kn], 'value', pr)
kb = mo.data.shape_keys.key_blocks; drive(kb['open_wide'], 'value', 'mouth_open_wide'); drive(kb['open_o'], 'value', 'mouth_open_o')
for t_ in MOUTH_EXTRA: drive(t_.data.shape_keys.key_blocks['open_wide'], 'value', 'mouth_open_wide')
for h_ in HAPPY: drive(h_.data.shape_keys.key_blocks['show'], 'value', 'eye_happy_closed')
for s, S in ((1, 'L'), (-1, 'R')):
    kb = brows[s].data.shape_keys.key_blocks
    drive(kb['raise'], 'value', 'brow_raise_' + S); drive(kb['worried'], 'value', 'brow_worried'); drive(kb['frown'], 'value', 'brow_frown')
    drive(LID[s], 'rotation_axis_angle', 'lid_close_' + S, 'v*1.25', 0)

# the 8 approved expressions, saved as reusable presets
EXPR = {
 'neutral': {}, 
 'happy': {'mouth_smile_big': .5, 'lid_close_L': .05, 'lid_close_R': .05},
 'excited': {'mouth_smile_big': 1, 'mouth_open_wide': .8, 'brow_raise_L': .7, 'brow_raise_R': .7, 'lid_close_L': -.15, 'lid_close_R': -.15},
 'curious': {'mouth_flat': .6, 'brow_raise_L': 1, '_tilt': .15},
 'surprised': {'mouth_flat': 1, 'mouth_open_o': 1, 'brow_raise_L': 1, 'brow_raise_R': 1, 'lid_close_L': -.25, 'lid_close_R': -.25},
 'sad': {'mouth_frown': 1, 'brow_worried': 1, 'lid_close_L': .3, 'lid_close_R': .3, '_nod': .12},
 'sheepish': {'mouth_sheepish': 1, 'brow_worried': .4, 'lid_close_L': .25, 'lid_close_R': .25, '_tilt': -.12},
 'laughing': {'mouth_smile_big': 1, 'mouth_open_wide': 1, 'brow_raise_L': .4, 'brow_raise_R': .4, 'eye_happy_closed': 1},
 'sleepy': {'mouth_flat': .8, 'lid_close_L': .6, 'lid_close_R': .6, '_tilt': .06},
}
hpb = arm.pose.bones['head']; hpb.rotation_mode = 'XYZ'
def apply_expr(name):
    vals = EXPR[name]
    for dname in DIALS: arm[dname] = float(vals.get(dname, 0.0))
    hpb.rotation_euler = (-vals.get('_nod', 0.0), 0, vals.get('_tilt', 0.0) * 0.0)
    hpb.rotation_euler[1] = vals.get('_tilt', 0.0)
    arm.update_tag(); bpy.context.view_layer.update()
arm.animation_data_create()
for name in EXPR:
    act = bpy.data.actions.new('TLM_Ayaan_EXP_' + name); arm.animation_data.action = act
    apply_expr(name)
    for dname in DIALS: arm.keyframe_insert('["%s"]' % dname, frame=1)
    hpb.keyframe_insert('rotation_euler', frame=1)
    act.use_fake_user = True
    try: act.asset_mark()
    except Exception as e: print('asset', e)
arm.animation_data.action = None
def tail(bn):
    bpy.context.view_layer.update(); return arm.matrix_world @ arm.pose.bones[bn].tail
def rot_world(pbn, axis, ang):
    pbx = arm.pose.bones[pbn]; Mx = (arm.matrix_world @ pbx.bone.matrix_local).to_3x3()
    pbx.rotation_mode = 'QUATERNION'; pbx.rotation_quaternion = Quaternion((Mx.inverted() @ Vector(axis)).normalized(), ang)
def pick(pbn, axis, ang, metric):
    best = None
    for sg in (1, -1):
        rot_world(pbn, axis, sg * ang); m = metric()
        if best is None or m > best[0]: best = (m, sg)
    rot_world(pbn, axis, best[1] * ang)
def reset_pose():
    for pbx in arm.pose.bones:
        pbx.rotation_mode = 'QUATERNION'; pbx.rotation_quaternion = (1, 0, 0, 0); pbx.location = (0, 0, 0)
    bpy.context.view_layer.update()
POSES = {
 'wave': [('upper_arm.R', (0, 1, 0), 1.7, lambda: tail('upper_arm.R').z), ('forearm.R', (0, 1, 0), 1.3, lambda: tail('hand.R').z)],
 'dua': [('upper_arm.L', (1, 0, 0), 0.45, lambda: -tail('upper_arm.L').y), ('forearm.L', (1, 0, 0), 1.45, lambda: tail('hand.L').z),
         ('upper_arm.R', (1, 0, 0), 0.45, lambda: -tail('upper_arm.R').y), ('forearm.R', (1, 0, 0), 1.45, lambda: tail('hand.R').z)],
 'walk': [('thigh.L', (1, 0, 0), 0.4, lambda: -tail('thigh.L').y), ('shin.L', (1, 0, 0), 0.25, lambda: tail('shin.L').y),
          ('thigh.R', (1, 0, 0), 0.3, lambda: tail('thigh.R').y), ('upper_arm.R', (1, 0, 0), 0.4, lambda: -tail('upper_arm.R').y),
          ('upper_arm.L', (1, 0, 0), 0.35, lambda: tail('upper_arm.L').y)],
}
def apply_pose(name):
    reset_pose()
    for step in POSES[name]: pick(*step)
    bpy.context.view_layer.update()
for name in POSES:
    act = bpy.data.actions.new('TLM_Ayaan_POSE_' + name); arm.animation_data.action = act
    apply_pose(name)
    for pbx in arm.pose.bones: pbx.keyframe_insert('rotation_quaternion', frame=1)
    act.use_fake_user = True
    try: act.asset_mark()
    except Exception as e: print('asset', e)
arm.animation_data.action = None; reset_pose()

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

camFace = camera('cam_face_front', (0, -1.6, 0.88), (0, 0, 0.84), eyeR)
times = {}
setup_eevee()
sc.render.resolution_x = 960; sc.render.resolution_y = 540
for name in EXPR:
    apply_expr(name); sc.camera = camFace
    sc.render.filepath = REN + f'TLM_CHR_Ayaan_rig_v02_exp_{name}.png'
    t = time.time(); bpy.ops.render.render(write_still=True); times['exp_' + name] = round(time.time() - t, 1); print('DONE', name, flush=True)
setup_cycles(); sc.camera = camFF; sc.render.resolution_x = 1080; sc.render.resolution_y = 1350
for pname, ename in (('wave', 'happy'), ('dua', 'neutral'), ('walk', 'happy')):
    apply_expr(ename); apply_pose(pname)
    sc.render.filepath = REN + f'TLM_CHR_Ayaan_rig_v02_pose_{pname}.png'
    t = time.time(); bpy.ops.render.render(write_still=True); times['pose_' + pname] = round(time.time() - t, 1); print('DONE pose', pname, flush=True)
reset_pose()
for pbx in arm.pose.bones: pbx.rotation_quaternion = (1, 0, 0, 0); pbx.rotation_euler = (0, 0, 0)
apply_expr('neutral')
json.dump(times, open(REN + 'TLM_CHR_Ayaan_rig_v02_times.json', 'w'), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT + '/02_Characters/Ayaan/TLM_CHR_Ayaan_rig_v02.blend')
print('ALLDONE', flush=True)
