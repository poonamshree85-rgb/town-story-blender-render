"""Render showcase PNGs of ALL @tsumazi exact characters, phone/tulip props, and 4 reference sets."""
import json
import math
import os
import sys
import bpy
from mathutils import Vector

ROOT = os.path.abspath("upstream")
sys.path.insert(0, os.path.join(ROOT, "bounce", "render"))
sys.path.insert(0, os.path.join(ROOT, "blender"))

import sets as bsets
import rbx_import

OUT = os.path.abspath("tsumazi_showcase")
os.makedirs(OUT, exist_ok=True)
PROP_TEX = os.path.join(ROOT, "assets", "generated", "tsumazi_props")


def reset(set_name, look_override=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_EEVEE"
    scn.eevee.taa_render_samples = 10
    scn.render.resolution_x = 540
    scn.render.resolution_y = 960
    scn.render.image_settings.file_format = "PNG"
    scn.view_settings.view_transform = "Filmic"
    lk = bsets.look_for(set_name, look_override)
    bsets.build(set_name, scn, lk)
    bsets.finish(lk)
    return scn


def add_cam(scn, loc, target, lens=38):
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = lens
    cam_o = bpy.data.objects.new("Cam", cam_d)
    scn.collection.objects.link(cam_o)
    cam_o.location = Vector(loc)
    direction = Vector(target) - cam_o.location
    cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scn.camera = cam_o


def add_tex_plane(scn, name, img_path, loc, w, h, rot_deg=(90, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=loc, rotation=tuple(math.radians(a) for a in rot_deg))
    o = bpy.context.active_object
    o.name = name
    o.scale = (w, h, 1.0)
    m = bpy.data.materials.new(name + "_m")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(img_path)
    nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tx.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.85
    o.data.materials.append(m)
    return o


def add_tulip_bouquet(scn, loc):
    def mm(n, c):
        m = bpy.data.materials.new(n); m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*c, 1.0)
        return m
    m_wrap = mm("twrap", (0.86, 0.72, 0.56))
    m_rib = mm("trib", (0.94, 0.45, 0.62))
    m_stem = mm("tstem", (0.28, 0.62, 0.24))
    m_pet = mm("tpet", (0.98, 0.98, 0.96))
    bx, by, bz = loc
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.22, radius2=0.72, depth=1.35, location=(bx, by, bz))
    bpy.context.active_object.data.materials.append(m_wrap)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.32, depth=0.14, location=(bx, by, bz - 0.15))
    bpy.context.active_object.data.materials.append(m_rib)
    for ox, oy in ((-0.26, 0.08), (0.0, 0.22), (0.26, 0.06), (-0.12, -0.18), (0.18, -0.14)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.05, depth=0.9, location=(bx + ox * 0.5, by + oy * 0.5, bz - 0.35))
        bpy.context.active_object.data.materials.append(m_stem)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.22, location=(bx + ox, by + oy, bz + 0.68))
        o = bpy.context.active_object; o.scale = (0.85, 0.85, 1.3); o.data.materials.append(m_pet)


# 1. Exact SHIRAHANA HIGH SCHOOL + all 3 uniform characters + phone photo prop!
scn = reset("shirahana_school", "day")
for name, pos, yaw in (("tsumazi_kuro", (-3.1, 0.0, 0.0), -10), ("tsumazi_hana", (0.0, -3.6, 0.0), 0), ("tsumazi_ren", (3.1, 0.0, 0.0), 10)):
    rig = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", name), name)
    rig["root"].location = Vector(pos)
    rig["root"].rotation_euler = (0, 0, math.radians(yaw))
# Phone photo prop held next to Ren!
add_tex_plane(scn, "phone_photo_prop", os.path.join(PROP_TEX, "phone_photo.png"), (1.95, 1.25, 3.65), 1.35, 2.35, (90, 0, 0))
add_cam(scn, (0.0, 12.8, 4.4), (0.0, -4.0, 4.2), lens=36)
scn.render.filepath = os.path.join(OUT, "01_shirahana_cast_and_phone.png")
bpy.ops.render.render(write_still=True)

# 2. SUZUKAZE TEA street + Kuro & Ren + WHITE TULIPS bouquet prop!
scn = reset("suzukaze_street", "day")
for name, pos, yaw in (("tsumazi_kuro", (-2.2, 0.0, 0.0), -8), ("tsumazi_ren", (2.2, 0.0, 0.0), 8)):
    rig = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", name), name)
    rig["root"].location = Vector(pos)
    rig["root"].rotation_euler = (0, 0, math.radians(yaw))
add_tulip_bouquet(scn, (0.0, 1.5, 3.05))
add_cam(scn, (0.0, 10.5, 4.2), (0.0, -4.0, 4.1), lens=35)
scn.render.filepath = os.path.join(OUT, "02_suzukaze_street_and_tulips.png")
bpy.ops.render.render(write_still=True)

# 3. Dark-mode Phone Texts Screen prop (exact frame #13!)
scn = reset("school_hall", "hall_night")
add_tex_plane(scn, "phone_texts_screen", os.path.join(PROP_TEX, "phone_texts.png"), (0.0, 0.0, 4.5), 4.8, 8.5, (90, 0, 0))
add_cam(scn, (0.0, 11.2, 4.5), (0.0, 0.0, 4.5), lens=38)
scn.render.filepath = os.path.join(OUT, "03_phone_texts_prop.png")
bpy.ops.render.render(write_still=True)

# 4. SUNSET TRAIN STATION platform + Kuro & Hana (exact frame #15!)
scn = reset("sunset_station", "dusk")
for name, pos, yaw in (("tsumazi_kuro", (-1.8, -1.0, 0.0), -12), ("tsumazi_hana", (1.6, -1.0, 0.0), 12)):
    rig = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", name), name)
    rig["root"].location = Vector(pos)
    rig["root"].rotation_euler = (0, 0, math.radians(yaw))
add_cam(scn, (0.0, 11.8, 4.3), (-0.8, -5.0, 3.9), lens=35)
scn.render.filepath = os.path.join(OUT, "04_sunset_station_cast.png")
bpy.ops.render.render(write_still=True)

print("Showcase render complete!")
