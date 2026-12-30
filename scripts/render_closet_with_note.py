"""Render a rich, colorful 3D walnut closet/locker with our crisp locker_note.png taped cleanly onto the front door."""
import math
import os
import bpy
from mathutils import Vector

AI_DIR = os.path.abspath("ai_assets")
OUT = os.path.abspath("closet_note_preview.png")

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.engine = "BLENDER_EEVEE"
scn.eevee.taa_render_samples = 24
scn.render.resolution_x = 720
scn.render.resolution_y = 1280
scn.render.image_settings.file_format = "PNG"
scn.view_settings.view_transform = "Filmic"
scn.view_settings.look = "Medium High Contrast"
scn.view_settings.exposure = 0.28

w = bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.18, 0.11, 0.15, 1.0)


def mat_solid(n, rgb, rough=0.52, metal=0.0, spec=0.45):
    m = bpy.data.materials.new(n); m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*rgb, 1.0)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in bs.inputs:
        bs.inputs["Specular IOR Level"].default_value = spec
    return m


def mat_box_tex(n, path, scale=0.25, rough=0.55, tint=(1.0, 1.0, 1.0)):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = rough
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(path)
    tx.projection = "BOX"; tx.projection_blend = 0.2
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0; mix.inputs["B"].default_value = (*tint, 1.0)
    nt.links.new(tx.outputs["Color"], mix.inputs["A"])
    nt.links.new(mix.outputs["Result"], bs.inputs["Base Color"])
    return m


def mat_uv_tex(n, path, rough=0.48, emit=0.0):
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


# Warm floor + dusty-pink floral bedroom backdrop + solid cream ceiling
m_floor = mat_box_tex("Floor", os.path.join(AI_DIR, "yandere_wood_floor.png"), 0.16, 0.55)
m_wall = mat_uv_tex("Wall", os.path.join(AI_DIR, "yandere_pink_wallpaper.png"), 0.72, 0.14)
box("room_floor", (0, 0, -0.1), (22, 22, 0.2), m_floor)
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, -2.6, 5.2), rotation=(math.radians(90), 0, math.radians(180)))
bw = bpy.context.active_object; bw.scale = (16, 10.6, 1); bw.data.materials.append(m_wall)
box("ceiling", (0, 1.5, 10.4), (22, 18, 0.3), mat_solid("Ceil", (0.88, 0.78, 0.80), 0.78))

# Real rich colorful 3D walnut closet / wardrobe with recessed double paneled doors & brass handles!
m_walnut = mat_box_tex("Walnut", os.path.join(AI_DIR, "yandere_wood_floor.png"), 0.28, 0.48, (0.95, 0.76, 0.62))
m_walnut_d = mat_box_tex("WalnutDark", os.path.join(AI_DIR, "yandere_wood_floor.png"), 0.32, 0.52, (0.68, 0.50, 0.38))
m_sage_trim = mat_solid("SageTrim", (0.38, 0.56, 0.44), 0.55)
m_brass = mat_solid("Brass", (0.92, 0.76, 0.38), 0.22, metal=0.90, spec=0.80)
m_tape = mat_solid("PinkTape", (0.98, 0.68, 0.78), 0.45)
m_heart = mat_solid("Heart", (0.88, 0.14, 0.26), 0.32)

# Plinth base, main body, molded crown top
box("cl_base", (0, -0.8, 0.25), (5.0, 2.35, 0.5), m_walnut_d)
box("cl_body", (0, -0.8, 4.35), (4.6, 2.1, 7.7), m_walnut)
box("cl_crown", (0, -0.8, 8.38), (5.1, 2.45, 0.48), m_walnut_d)
box("cl_crown_accent", (0, 0.32, 8.15), (4.85, 0.18, 0.16), m_sage_trim)

# Double recessed doors (left & right) with vertical gap + sage inner molding
for sx in (-1, 1):
    dx = sx * 1.12
    box(f"door_{sx}", (dx, 0.30, 4.35), (2.14, 0.14, 7.25), m_walnut)
    # Upper & lower raised panel frames
    box(f"pan_u_{sx}", (dx, 0.38, 5.75), (1.68, 0.08, 3.25), m_walnut_d)
    box(f"pan_l_{sx}", (dx, 0.38, 2.25), (1.68, 0.08, 2.55), m_walnut_d)
    box(f"in_u_{sx}", (dx, 0.41, 5.75), (1.38, 0.05, 2.95), m_walnut)
    box(f"in_l_{sx}", (dx, 0.41, 2.25), (1.38, 0.05, 2.25), m_walnut)
    # Brushed brass vertical door handle near center seam
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.065, depth=0.68, location=(sx * 0.26, 0.54, 4.15))
    h = bpy.context.active_object; h.data.materials.append(m_brass)
    for hz in (3.88, 4.42):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.04, depth=0.22, location=(sx * 0.26, 0.44, hz), rotation=(math.radians(90), 0, 0))
        bpy.context.active_object.data.materials.append(m_brass)

# Crisp LOVE LETTER (locker_note.png) taped cleanly onto the RIGHT door front!
bpy.ops.mesh.primitive_plane_add(
    size=1.0,
    location=(1.12, 0.455, 5.45),
    rotation=(math.radians(90), math.radians(-3.5), math.radians(180)),
)
note = bpy.context.active_object
note.name = "StuckLoveNote"
note.scale = (1.52, 2.02, 1.0)
note.data.materials.append(mat_uv_tex("NoteMat", os.path.join(AI_DIR, "locker_note.png"), rough=0.58, emit=0.14))

# Two cute pastel pink washi tape strips holding the note corners!
box("tape_tl", (0.58, 0.47, 6.42), (0.52, 0.025, 0.16), m_tape, rot=(0, 26, 0))
box("tape_tr", (1.68, 0.47, 6.38), (0.52, 0.025, 0.16), m_tape, rot=(0, -24, 0))
# Tiny red heart seal sticker at bottom-right of note
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=0.12, location=(1.55, 0.475, 4.72))
hs = bpy.context.active_object; hs.scale = (1.1, 0.3, 1.0); hs.data.materials.append(m_heart)

# Cozy warm key + soft pink bounce fill light
bpy.ops.object.light_add(type="AREA", location=(3.8, 6.8, 7.6))
kl = bpy.context.active_object; kl.data.energy = 260.0; kl.data.size = 6.5
kl.data.color = (1.0, 0.93, 0.85)
kl.rotation_euler = (Vector((0.2, 0.0, 4.5)) - kl.location).to_track_quat("-Z", "Y").to_euler()

bpy.ops.object.light_add(type="AREA", location=(-4.2, 6.2, 5.2))
fl = bpy.context.active_object; fl.data.energy = 110.0; fl.data.size = 8.0
fl.data.color = (1.0, 0.86, 0.92)
fl.rotation_euler = (Vector((0.0, 0.0, 4.5)) - fl.location).to_track_quat("-Z", "Y").to_euler()

cd = bpy.data.cameras.new("C"); cd.lens = 36
co = bpy.data.objects.new("C", cd); scn.collection.objects.link(co)
co.location = Vector((0.35, 8.8, 4.85))
co.rotation_euler = (Vector((0.45, 0.2, 4.85)) - co.location).to_track_quat("-Z", "Y").to_euler()
scn.camera = co

scn.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("Rendered", OUT)
