"""Render Stage + 10 custom 3D sets cinematically in ONE Blender EEVEE session."""
import math
import os
import bpy

TILES_DIR = os.path.abspath("cinematic_tiles")
os.makedirs(TILES_DIR, exist_ok=True)

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 8
scene.render.resolution_x = 360
scene.render.resolution_y = 640
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "Filmic"
scene.view_settings.look = "Medium High Contrast"

def reset_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

def make_mat(name, col, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    if emit > 0:
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*col, 1.0)
        em.inputs["Strength"].default_value = emit
        nt.links.new(em.outputs["Emission"], out_n.inputs["Surface"])
    else:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (*col, 1.0)
        nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])
    return m

def add_box(name, loc, scale, mat):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.data.materials.append(mat)
    return o

def setup_world_and_cam(sky_col, sun_energy, cam_loc, cam_rot_deg):
    world = bpy.data.worlds.new("Sky")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (*sky_col, 1.0)
    bg.inputs[1].default_value = 1.0
    bpy.ops.object.light_add(type="SUN", location=(8, -8, 14))
    sun = bpy.context.active_object
    sun.data.energy = sun_energy
    sun.data.angle = 0.08
    bpy.ops.object.camera_add(
        location=cam_loc,
        rotation=tuple(math.radians(a) for a in cam_rot_deg),
    )
    scene.camera = bpy.context.active_object

SETS = [
    ("stage", (0.55, 0.78, 0.98), 3.2, (0.45, 0.70, 0.40)),
    ("name_office", (0.85, 0.85, 0.88), 2.6, (0.78, 0.72, 0.62)),
    ("bait_shop", (0.52, 0.76, 0.96), 3.0, (0.45, 0.65, 0.38)),
    ("clock_tower", (0.45, 0.62, 0.88), 3.0, (0.58, 0.58, 0.64)),
    ("bakery", (0.98, 0.88, 0.90), 2.8, (0.92, 0.84, 0.74)),
    ("library", (0.35, 0.30, 0.28), 2.4, (0.52, 0.36, 0.24)),
    ("hospital_room", (0.90, 0.95, 0.98), 2.8, (0.92, 0.94, 0.96)),
    ("arcade", (0.06, 0.05, 0.12), 1.2, (0.14, 0.12, 0.20)),
    ("courtroom", (0.65, 0.60, 0.55), 2.6, (0.56, 0.38, 0.24)),
    ("rooftop", (0.92, 0.55, 0.38), 3.4, (0.48, 0.50, 0.54)),
    ("beach", (0.48, 0.80, 0.98), 3.5, (0.94, 0.85, 0.60)),
]

for idx, (sname, sky, sun_e, gcol) in enumerate(SETS):
    reset_scene()
    setup_world_and_cam(sky, sun_e, (3.2, -10.5, 3.8), (76, 0, 16))
    add_box("ground", (0, 0, -0.1), (32, 32, 0.2), make_mat("G", gcol))

    if sname == "stage":
        m_w, m_r, m_g = make_mat("W", (0.58, 0.36, 0.20)), make_mat("R", (0.78, 0.16, 0.22)), make_mat("Au", (0.95, 0.78, 0.22))
        add_box("deck", (0, 0, 0.25), (14, 6, 0.5), m_w)
        add_box("carpet", (0, 0, 0.52), (12.5, 4.8, 0.06), m_r)
        add_box("podium", (2.8, -1.2, 1.15), (1.2, 1.0, 1.3), m_w)
        add_box("book", (2.8, -1.2, 1.85), (0.9, 0.7, 0.14), m_g)
        add_box("pil_l", (-6.2, 2.5, 3.0), (0.7, 0.7, 6.0), m_g)
        add_box("pil_r", (6.2, 2.5, 3.0), (0.7, 0.7, 6.0), m_g)
        add_box("banner", (0, 2.5, 5.8), (13.2, 0.4, 1.0), m_r)
    elif sname == "name_office":
        add_box("desk", (0, 1.5, 0.8), (4.5, 1.8, 1.6), make_mat("D", (0.55, 0.35, 0.20)))
        add_box("stamp", (0.6, 1.2, 1.7), (0.5, 0.5, 0.3), make_mat("S", (0.85, 0.18, 0.20)))
        add_box("cab_l", (-5.5, 3.5, 2.0), (1.8, 1.2, 4.0), make_mat("C", (0.42, 0.46, 0.52)))
        add_box("cab_r", (5.5, 3.5, 2.0), (1.8, 1.2, 4.0), make_mat("C2", (0.42, 0.46, 0.52)))
    elif sname == "bait_shop":
        add_box("water", (0, 8, -0.05), (30, 16, 0.2), make_mat("Wat", (0.15, 0.52, 0.78)))
        add_box("dock", (0, 1, 0.25), (10, 4, 0.4), make_mat("Dk", (0.52, 0.38, 0.24)))
        add_box("boat", (4.5, 6, 0.5), (3.2, 1.6, 0.8), make_mat("Bt", (0.82, 0.24, 0.22)))
    elif sname == "clock_tower":
        add_box("tower", (0, 6, 5.0), (4.0, 4.0, 10.0), make_mat("St", (0.62, 0.62, 0.66)))
        add_box("clock", (0, 3.9, 7.5), (2.4, 0.2, 2.4), make_mat("Cl", (0.98, 0.96, 0.88), emit=1.8))
    elif sname == "bakery":
        add_box("counter", (0, 2.2, 0.8), (6.0, 1.5, 1.6), make_mat("Bc", (0.95, 0.82, 0.86)))
        add_box("case", (0, 2.2, 2.0), (4.0, 1.2, 0.9), make_mat("Gl", (0.78, 0.92, 0.98)))
    elif sname == "library":
        m_sh = make_mat("Sh", (0.45, 0.28, 0.16))
        add_box("sh_l", (-4.5, 3.5, 2.5), (3.2, 1.0, 5.0), m_sh)
        add_box("sh_r", (4.5, 3.5, 2.5), (3.2, 1.0, 5.0), m_sh)
        add_box("table", (0, 1.0, 0.6), (3.0, 1.6, 1.2), m_sh)
    elif sname == "hospital_room":
        add_box("bed", (-1.5, 1.5, 0.6), (2.4, 4.0, 0.8), make_mat("Bd", (0.95, 0.96, 0.98)))
        add_box("blanket", (-1.5, 2.0, 1.05), (2.45, 2.4, 0.15), make_mat("Bl", (0.38, 0.65, 0.88)))
    elif sname == "arcade":
        m_c, m_n = make_mat("Ac", (0.14, 0.14, 0.22)), make_mat("An", (0.95, 0.20, 0.80), emit=3.5)
        for ax in (-3.5, 0.0, 3.5):
            add_box(f"cab_{ax}", (ax, 3.0, 1.8), (1.6, 1.4, 3.6), m_c)
            add_box(f"scr_{ax}", (ax, 2.25, 2.2), (1.2, 0.1, 1.0), m_n)
    elif sname == "courtroom":
        add_box("bench", (0, 3.0, 1.2), (6.0, 1.8, 2.4), make_mat("Cw", (0.48, 0.28, 0.16)))
    elif sname == "rooftop":
        add_box("rail", (0, 4.5, 0.9), (14.0, 0.25, 1.8), make_mat("Rr", (0.32, 0.35, 0.40)))
    elif sname == "beach":
        add_box("sea", (0, 10, -0.05), (30, 12, 0.2), make_mat("Sea", (0.15, 0.68, 0.92)))
        add_box("umb", (-3.5, 2.0, 2.8), (3.2, 3.2, 0.3), make_mat("Umb", (0.92, 0.25, 0.25)))
        add_box("pole", (-3.5, 2.0, 1.4), (0.15, 0.15, 2.8), make_mat("Pl", (0.9, 0.9, 0.9)))

    scene.render.filepath = os.path.join(TILES_DIR, f"{idx:02d}_{sname}.png")
    bpy.ops.render.render(write_still=True)

print("Rendered 11 cinematic places")
