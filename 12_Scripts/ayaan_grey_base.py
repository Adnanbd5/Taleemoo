# Taleemoo: Ayaan grey base blockout (proportions only, no detail, no colour).
# Run with: blender -b -P ayaan_grey_base.py
# Height is 1.0 unit. Head-to-body ratio about 1:3, per the approved brief.
import bpy, math, os

OUT = os.path.expanduser("~/Movies/Taleemoo")
BLEND = os.path.join(OUT, "02_Characters/Ayaan/TLM_CHR_Ayaan_grey_v01.blend")
PREVIEW = os.path.join(OUT, "08_Renders/TLM_CHR_Ayaan_grey_v01_front.png")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

grey = bpy.data.materials.new("grey_base")
grey.diffuse_color = (0.6, 0.6, 0.6, 1.0)

def add(kind, name, loc, scale=(1, 1, 1), rot=(0, 0, 0), **kw):
    if kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=loc, rotation=rot)
    elif kind == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=1, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.data.materials.append(grey)
    return o

parts = []
# Head: height 0.36 so head-to-body is about 1:2.8
parts.append(add("sphere", "head", (0, 0, 0.82), scale=(0.2, 0.18, 0.18)))
# Hair tuft: one soft curve on top
parts.append(add("sphere", "hair_tuft", (0.03, 0, 1.0), scale=(0.07, 0.06, 0.05)))
# Ears
parts.append(add("sphere", "ear_L", (-0.2, 0, 0.8), scale=(0.03, 0.04, 0.05)))
parts.append(add("sphere", "ear_R", (0.2, 0, 0.8), scale=(0.03, 0.04, 0.05)))
# Eye placeholders (proportion only)
parts.append(add("sphere", "eye_L", (-0.08, -0.16, 0.84), scale=(0.04, 0.02, 0.05)))
parts.append(add("sphere", "eye_R", (0.08, -0.16, 0.84), scale=(0.04, 0.02, 0.05)))
# Torso: teal top area, blocked as a rounded body
parts.append(add("sphere", "torso", (0, 0, 0.56), scale=(0.14, 0.1, 0.16)))
# Arms
parts.append(add("cylinder", "arm_L", (-0.15, 0, 0.56), scale=(0.035, 0.035, 0.26), rot=(0, math.radians(12), 0)))
parts.append(add("cylinder", "arm_R", (0.15, 0, 0.56), scale=(0.035, 0.035, 0.26), rot=(0, math.radians(-12), 0)))
# Legs
parts.append(add("cylinder", "leg_L", (-0.06, 0, 0.21), scale=(0.05, 0.05, 0.42)))
parts.append(add("cylinder", "leg_R", (0.06, 0, 0.21), scale=(0.05, 0.05, 0.42)))
# Feet
parts.append(add("sphere", "foot_L", (-0.06, -0.04, 0.02), scale=(0.06, 0.1, 0.035)))
parts.append(add("sphere", "foot_R", (0.06, -0.04, 0.02), scale=(0.06, 0.1, 0.035)))

# Join into one object for a clean grey base
bpy.ops.object.select_all(action="DESELECT")
for p in parts:
    p.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
ayaan = bpy.context.active_object
ayaan.name = "Ayaan_grey"

# Camera: front view, framed on the full figure
bpy.ops.object.camera_add(location=(0, -3.2, 0.55), rotation=(math.radians(90), 0, 0))
cam = bpy.context.active_object
cam.data.lens = 50
scene.camera = cam

# Light: simple three-point setup
bpy.ops.object.light_add(type="SUN", location=(2, -3, 4))
bpy.context.active_object.data.energy = 3.0
bpy.ops.object.light_add(type="SUN", location=(-2, -2, 2))
bpy.context.active_object.data.energy = 1.0

# Quick preview renderer (fast, not production)
scene.render.engine = "BLENDER_WORKBENCH"
scene.render.resolution_x = 960
scene.render.resolution_y = 1080
scene.render.filepath = PREVIEW
bpy.ops.render.render(write_still=True)

bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print("SAVED", BLEND)
print("PREVIEW", PREVIEW)
