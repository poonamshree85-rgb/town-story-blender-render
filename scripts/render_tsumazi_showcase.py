"""Render showcase PNGs of ALL @tsumazi exact models with IN-HAND props, upgraded warm lighting, and rich textures."""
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


def apply_warm_lighting(scn, is_dusk=False):
    # Clean crisp contrast + slight warm exposure boost (eliminates flat muddy grey look!)
    try:
        scn.view_settings.view_transform = "Filmic"
        scn.view_settings.look = "Medium High Contrast"
        scn.view_settings.exposure = 0.28 if not is_dusk else 0.15
    except Exception:
        pass
    # Boost existing sun or add crisp warm front-key sun + soft lavender-pink bounce fill
    found_sun = False
    for ob in bpy.data.objects:
        if ob.type == "LIGHT" and ob.data.type == "SUN":
            ob.data.energy = 4.2 if not is_dusk else 2.8
            ob.data.color = (1.0, 0.94, 0.86) if not is_dusk else (1.0, 0.72, 0.52)
            ob.data.angle = math.radians(4.5)
            ob.rotation_euler = (math.radians(52), math.radians(10), math.radians(-28))
            found_sun = True
    if not found_sun:
        bpy.ops.object.light_add(type="SUN", location=(6, 10, 14))
        s = bpy.context.active_object
        s.data.energy = 4.0
        s.data.color = (1.0, 0.94, 0.86)
        s.data.angle = math.radians(4.5)
        s.rotation_euler = (math.radians(52), math.radians(10), math.radians(-28))
    # Soft front fill area light so faces & dark eyes read razor-sharp with warm skin!
    bpy.ops.object.light_add(type="AREA", location=(0, 10, 6.5))
    fill = bpy.context.active_object
    fill.data.energy = 140.0 if not is_dusk else 95.0
    fill.data.size = 10.0
    fill.data.color = (1.0, 0.96, 0.93) if not is_dusk else (0.98, 0.82, 0.92)
    fill.rotation_euler = (math.radians(78), 0, math.radians(180))


def reset(set_name, look_override=None, is_dusk=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_EEVEE"
    scn.eevee.taa_render_samples = 12
    scn.render.resolution_x = 540
    scn.render.resolution_y = 960
    scn.render.image_settings.file_format = "PNG"
    if set_name:
        lk = bsets.look_for(set_name, look_override)
        bsets.build(set_name, scn, lk)
        bsets.finish(lk)
    apply_warm_lighting(scn, is_dusk=is_dusk)
    return scn


def add_cam(scn, loc, target, lens=35):
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = lens
    cam_o = bpy.data.objects.new("Cam", cam_d)
    scn.collection.objects.link(cam_o)
    cam_o.location = Vector(loc)
    cam_o.rotation_euler = (Vector(target) - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    scn.camera = cam_o


def find_part(rig, keyword):
    for k, v in rig.items():
        if isinstance(v, bpy.types.Object) and keyword.lower() in k.lower():
            return v
    if "parts" in rig and isinstance(rig["parts"], dict):
        for k, v in rig["parts"].items():
            if keyword.lower() in k.lower():
                return v
    return rig.get("root")


def raise_arm_forward(rig, side="Right"):
    arm = find_part(rig, f"{side} Arm")
    if arm and arm != rig.get("root"):
        # Rotate shoulder forward toward +y camera so the hand actually holds the prop!
        arm.rotation_euler = (math.radians(-78), 0.0, math.radians(8 if side == "Right" else -8))
    return arm


def attach_phone_in_hand(scn, rig, img_path, side="Right"):
    arm = raise_arm_forward(rig, side)
    # Build sleek dark metallic phone body + glowing screen parented directly to arm/root!
    m_body = bpy.data.materials.new("PhoneBody")
    m_body.use_nodes = True
    m_body.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.06, 0.06, 0.08, 1.0)
    m_body.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.25

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    body = bpy.context.active_object
    body.scale = (0.78, 0.10, 1.42)
    body.data.materials.append(m_body)

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 0.06, 0), rotation=(math.radians(90), 0, 0))
    scr = bpy.context.active_object
    scr.scale = (0.70, 1.30, 1.0)
    m_scr = bpy.data.materials.new("PhoneScreen")
    m_scr.use_nodes = True
    nt = m_scr.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(img_path)
    nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tx.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.95
    scr.data.materials.append(m_scr)

    # Parent screen to body, position body cleanly at hand tip in world space
    scr.parent = body
    world_root = rig["root"].location
    # Hand reaches forward (+y) on actor's right side (-x in local facing +y -> use explicit side offset)
    hx = world_root.x + (-1.35 if side == "Right" else 1.35)
    body.location = Vector((hx, world_root.y + 1.55, world_root.z + 3.45))
    body.rotation_euler = (math.radians(-6), 0, math.radians(-8 if side == "Right" else 8))


def attach_tulips_in_hand(scn, rig, side="Left"):
    raise_arm_forward(rig, side)
    def mm(n, c, r=0.5):
        m = bpy.data.materials.new(n); m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*c, 1.0)
        b.inputs["Roughness"].default_value = r
        return m
    m_wrap = mm("twrap", (0.85, 0.68, 0.52), 0.75)
    m_rib = mm("trib", (0.95, 0.38, 0.58), 0.45)
    m_stem = mm("tstem", (0.24, 0.58, 0.22), 0.65)
    m_pet = mm("tpet", (1.0, 0.99, 0.97), 0.35)

    world_root = rig["root"].location
    bx = world_root.x + (-1.35 if side == "Right" else 1.35)
    by = world_root.y + 1.45
    bz = world_root.z + 3.15
    bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=0.22, radius2=0.72, depth=1.35, location=(bx, by, bz), rotation=(math.radians(14), 0, 0))
    bpy.context.active_object.data.materials.append(m_wrap)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.30, depth=0.16, location=(bx, by - 0.05, bz - 0.12), rotation=(math.radians(14), 0, 0))
    bpy.context.active_object.data.materials.append(m_rib)
    for ox, oy in ((-0.26, 0.10), (0.0, 0.26), (0.26, 0.08), (-0.12, -0.14), (0.18, -0.12)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.05, depth=0.9, location=(bx + ox * 0.5, by + oy * 0.5 - 0.1, bz - 0.35))
        bpy.context.active_object.data.materials.append(m_stem)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=0.24, location=(bx + ox, by + oy + 0.18, bz + 0.68))
        o = bpy.context.active_object; o.scale = (0.85, 0.85, 1.35); o.data.materials.append(m_pet)


def enhance_character_colors(rig):
    """Ensure rich warm @tsumazi skin tone & crisp clothing shading without washed-out albedo."""
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.data and ob.data.materials:
            for m in ob.data.materials:
                if m and m.use_nodes:
                    b = m.node_tree.nodes.get("Principled BSDF")
                    if b:
                        b.inputs["Roughness"].default_value = 0.58
                        try:
                            b.inputs["Specular IOR Level"].default_value = 0.28
                        except Exception:
                            pass


# 1. Exact SHIRAHANA HIGH SCHOOL + sakura framing trees + all 3 uniform characters + PHONE HELD IN REN'S HAND!
scn = reset("shirahana_school", "day")
r_kuro = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_kuro"), "tsumazi_kuro")
r_kuro["root"].location = Vector((3.2, 0.0, 0.0)); r_kuro["root"].rotation_euler = (0, 0, math.radians(10))
r_hana = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_hana"), "tsumazi_hana")
r_hana["root"].location = Vector((0.0, -3.4, 0.0)); r_hana["root"].rotation_euler = (0, 0, 0)
r_ren = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_ren"), "tsumazi_ren")
r_ren["root"].location = Vector((-3.2, 0.0, 0.0)); r_ren["root"].rotation_euler = (0, 0, math.radians(-10))
for rg in (r_kuro, r_hana, r_ren):
    enhance_character_colors(rg)
attach_phone_in_hand(scn, r_ren, os.path.join(PROP_TEX, "phone_photo.png"), side="Left")
add_cam(scn, (0.0, 14.8, 4.6), (0.0, -3.5, 4.3), lens=32)
scn.render.filepath = os.path.join(OUT, "01_shirahana_cast_and_phone.png")
bpy.ops.render.render(write_still=True)

# 2. SUZUKAZE TEA street + WHITE TULIPS HELD IN KURO'S HAND!
scn = reset("suzukaze_street", "day")
r_ren = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_ren"), "tsumazi_ren")
r_ren["root"].location = Vector((-2.4, 0.0, 0.0)); r_ren["root"].rotation_euler = (0, 0, math.radians(-10))
r_kuro = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_kuro"), "tsumazi_kuro")
r_kuro["root"].location = Vector((2.4, 0.0, 0.0)); r_kuro["root"].rotation_euler = (0, 0, math.radians(10))
for rg in (r_ren, r_kuro):
    enhance_character_colors(rg)
attach_tulips_in_hand(scn, r_kuro, side="Right")
add_cam(scn, (0.0, 12.2, 4.4), (0.0, -3.5, 4.2), lens=34)
scn.render.filepath = os.path.join(OUT, "02_suzukaze_street_and_tulips.png")
bpy.ops.render.render(write_still=True)

# 3. Dark-mode Phone Texts Screen in clean dark void (NO blocking wall!)
scn = reset(None, is_dusk=True)
w = bpy.data.worlds.new("DarkVoid"); scn.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.02, 0.04, 1.0)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 4.5))
pb = bpy.context.active_object; pb.scale = (5.3, 0.35, 9.2)
m_pb = bpy.data.materials.new("PB"); m_pb.use_nodes = True
m_pb.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.06, 0.06, 0.09, 1.0)
pb.data.materials.append(m_pb)
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.22, 4.5), rotation=(math.radians(90), 0, 0))
sc = bpy.context.active_object; sc.scale = (4.85, 8.6, 1.0)
m_sc = bpy.data.materials.new("PScr"); m_sc.use_nodes = True; nt = m_sc.node_tree
tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(os.path.join(PROP_TEX, "phone_texts.png"))
nt.links.new(tx.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Emission Color"])
nt.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.25
sc.data.materials.append(m_sc)
add_cam(scn, (0.0, 14.5, 4.5), (0.0, 0.0, 4.5), lens=38)
scn.render.filepath = os.path.join(OUT, "03_phone_texts_prop.png")
bpy.ops.render.render(write_still=True)

# 4. SUNSET TRAIN STATION platform + Rose & Aven (warm golden-hour light!)
scn = reset("sunset_station", "dusk", is_dusk=True)
r_hana = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_hana"), "tsumazi_hana")
r_hana["root"].location = Vector((-1.9, -1.0, 0.0)); r_hana["root"].rotation_euler = (0, 0, math.radians(-12))
r_kuro = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_kuro"), "tsumazi_kuro")
r_kuro["root"].location = Vector((1.7, -1.0, 0.0)); r_kuro["root"].rotation_euler = (0, 0, math.radians(12))
for rg in (r_hana, r_kuro):
    enhance_character_colors(rg)
add_cam(scn, (0.0, 12.2, 4.3), (-0.4, -5.0, 4.0), lens=35)
scn.render.filepath = os.path.join(OUT, "04_sunset_station_cast.png")
bpy.ops.render.render(write_still=True)

print("Upgraded showcase complete!")
