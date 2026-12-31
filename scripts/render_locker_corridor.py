"""Render crisp 720p (720x1280) Japanese School Locker Corridor preview with ultra-readable love note taped cleanly onto locker #203!"""
import math
import os
import bpy
from mathutils import Vector

AI_DIR = os.path.abspath("ai_assets")
OUT = os.path.abspath("locker_corridor_720p.png")

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.engine = "BLENDER_EEVEE"
scn.eevee.taa_render_samples = 24
scn.render.resolution_x = 720
scn.render.resolution_y = 1280
scn.render.image_settings.file_format = "PNG"
scn.view_settings.view_transform = "Filmic"
scn.view_settings.look = "Medium High Contrast"
scn.view_settings.exposure = 0.25

w = bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.76, 0.84, 0.94, 1.0)


def mat_solid(n, rgb, rough=0.45, metal=0.0, spec=0.55, emit=0.0):
    m = bpy.data.materials.new(n); m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*rgb, 1.0)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in bs.inputs:
        bs.inputs["Specular IOR Level"].default_value = spec
    if emit > 0:
        bs.inputs["Emission Color"].default_value = (*rgb, 1.0)
        bs.inputs["Emission Strength"].default_value = emit
    return m


def mat_tex_box(n, path, scale=0.2, rough=0.28, spec=0.65):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]
    bs.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bs.inputs:
        bs.inputs["Specular IOR Level"].default_value = spec
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(path)
    tx.projection = "BOX"; tx.projection_blend = 0.15
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"])
    nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
    return m


def mat_uv(n, path, rough=0.42, emit=0.22):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = rough
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(path)
    nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
    if emit > 0:
        nt.links.new(tx.outputs["Color"], bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = emit
    return m


def box(n, loc, scale, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=tuple(math.radians(a) for a in rot))
    o = bpy.context.active_object; o.name = n; o.scale = scale; o.data.materials.append(mat)
    return o


# Glossy polished tiled corridor floor (ray-tracing-like specular reflection!)
m_floor = mat_tex_box("CorridorFloor", os.path.join(AI_DIR, "tex_station_tiles.png"), 0.25, rough=0.24, spec=0.72)
m_wall = mat_solid("CorridorWall", (0.95, 0.93, 0.88), rough=0.76)
m_base = mat_solid("Baseboard", (0.34, 0.44, 0.39), rough=0.55)
m_ceil = mat_solid("Ceiling", (0.94, 0.94, 0.96), rough=0.72)
m_lamp = mat_solid("CeilLamp", (1.0, 0.97, 0.90), rough=0.2, emit=4.5)
m_locker = mat_solid("LockerSage", (0.34, 0.50, 0.44), rough=0.38, metal=0.25, spec=0.60)
m_locker_d = mat_solid("LockerDark", (0.22, 0.34, 0.30), rough=0.45, metal=0.25)
m_chrome = mat_solid("Chrome", (0.86, 0.88, 0.92), rough=0.18, metal=0.92, spec=0.85)
m_plate = mat_solid("NumPlate", (0.96, 0.95, 0.90), rough=0.45)
m_tape = mat_solid("PinkTape", (0.98, 0.72, 0.82), rough=0.42)
m_heart = mat_solid("HeartRed", (0.90, 0.14, 0.28), 0.30)

# Corridor shell (floor, back wall, side wall, ceiling + glowing fluorescent strips)
box("floor", (0, 2.0, -0.1), (24.0, 18.0, 0.2), m_floor)
box("back_wall", (0, -2.2, 5.2), (24.0, 0.3, 10.6), m_wall)
box("baseboard", (0, -2.02, 0.25), (24.0, 0.12, 0.5), m_base)
box("ceiling", (0, 2.0, 10.4), (24.0, 18.0, 0.3), m_ceil)
for lx in (-4.5, 0.0, 4.5):
    box(f"lamp_{lx}", (lx, 1.5, 10.22), (3.4, 0.7, 0.12), m_lamp)

# Row of 5 detailed Japanese steel school lockers!
for idx, cx in enumerate((-5.2, -2.6, 0.0, 2.6, 5.2)):
    box(f"lk_base_{idx}", (cx, -1.2, 0.22), (2.48, 1.68, 0.44), m_locker_d)
    box(f"lk_body_{idx}", (cx, -1.2, 4.2), (2.42, 1.58, 7.55), m_locker)
    box(f"lk_top_{idx}", (cx, -1.2, 8.05), (2.50, 1.70, 0.22), m_locker_d)
    # Recessed front door panel
    box(f"lk_door_{idx}", (cx, -0.36, 4.2), (2.18, 0.10, 7.12), m_locker)
    # Top ventilation louvers (4 crisp horizontal slots)
    for vz in (7.10, 6.92, 6.74, 6.56):
        box(f"vent_{idx}_{vz}", (cx, -0.29, vz), (1.35, 0.06, 0.07), m_locker_d)
    # Chrome handle latch on right edge of each door
    box(f"handle_{idx}", (cx + 0.82, -0.24, 4.05), (0.14, 0.16, 0.62), m_chrome)
    # Number plate above vents
    box(f"plate_{idx}", (cx, -0.29, 7.45), (0.68, 0.05, 0.26), m_plate)

# Ultra-readable LOVE NOTE (locker_note.png) taped cleanly onto CENTER locker (#203, x=0.0)!
bpy.ops.mesh.primitive_plane_add(
    size=1.0,
    location=(0.0, -0.265, 5.02),
    rotation=(math.radians(90), math.radians(-1.5), math.radians(180)),
)
note = bpy.context.active_object
note.name = "HeroLoveNote"
note.scale = (1.68, 2.24, 1.0)
note.data.materials.append(mat_uv("HeroNoteMat", os.path.join(AI_DIR, "locker_note.png"), rough=0.45, emit=0.22))

# Two pastel pink washi tape strips placed cleanly ABOVE the top border (ZERO overlap with text!)
box("tape_l", (-0.54, -0.25, 6.18), (0.48, 0.025, 0.16), m_tape, rot=(0, 14, 0))
box("tape_r", (0.54, -0.25, 6.18), (0.48, 0.025, 0.16), m_tape, rot=(0, -14, 0))
# Tiny red heart seal cleanly at bottom-right corner
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=0.11, location=(0.56, -0.245, 4.18))
hs = bpy.context.active_object; hs.scale = (1.1, 0.3, 1.0); hs.data.materials.append(m_heart)

# Sunlit window bounce key (warm sunlight from right + cool sky fill from left)
bpy.ops.object.light_add(type="AREA", location=(5.2, 6.8, 7.4))
kl = bpy.context.active_object; kl.data.energy = 280.0; kl.data.size = 7.0
kl.data.color = (1.0, 0.94, 0.86)
kl.rotation_euler = (Vector((0.0, -0.5, 4.8)) - kl.location).to_track_quat("-Z", "Y").to_euler()

bpy.ops.object.light_add(type="AREA", location=(-5.0, 6.0, 5.5))
fl = bpy.context.active_object; fl.data.energy = 120.0; fl.data.size = 8.0
fl.data.color = (0.86, 0.93, 1.0)
fl.rotation_euler = (Vector((0.0, -0.5, 4.8)) - fl.location).to_track_quat("-Z", "Y").to_euler()

cd = bpy.data.cameras.new("C"); cd.lens = 40
co = bpy.data.objects.new("C", cd); scn.collection.objects.link(co)
co.location = Vector((0.25, 6.8, 4.95))
co.rotation_euler = (Vector((0.0, -0.3, 4.95)) - co.location).to_track_quat("-Z", "Y").to_euler()
scn.camera = co

scn.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("Rendered", OUT)
