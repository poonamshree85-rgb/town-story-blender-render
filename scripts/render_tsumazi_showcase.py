"""Ultimate @tsumazi showcase: real GLB sakura trees + Japanese house + AI uniforms/walls/ground + pinky shade + AI Rose phone + un-mirrored texts."""
import math
import os
import sys
import bpy
from mathutils import Vector

ROOT = os.path.abspath("upstream")
AI_DIR = os.path.abspath("ai_assets")
PROP_TEX = os.path.join(ROOT, "assets", "generated", "tsumazi_props")
sys.path.insert(0, os.path.join(ROOT, "bounce", "render"))
sys.path.insert(0, os.path.join(ROOT, "blender"))

import sets as bsets
import rbx_import

OUT = os.path.abspath("tsumazi_showcase")
os.makedirs(OUT, exist_ok=True)


def make_tex_mat(name, img_path, scale=1.0, rough=0.72, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, 1.0)
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(img_path)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"])
    nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    if emit > 0:
        nt.links.new(tx.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


def apply_pinky_sakura_lighting(scn, is_dusk=False):
    scn.view_settings.view_transform = "Filmic"
    scn.view_settings.look = "Medium High Contrast"
    scn.view_settings.exposure = 0.25 if not is_dusk else 0.16
    # Warm pinky-peach key sunlight
    for ob in list(bpy.data.objects):
        if ob.type == "LIGHT" and ob.data.type == "SUN":
            ob.data.energy = 3.8 if not is_dusk else 2.6
            ob.data.color = (1.0, 0.90, 0.88) if not is_dusk else (1.0, 0.68, 0.56)
            ob.data.angle = math.radians(5.0)
            ob.rotation_euler = (math.radians(52), math.radians(10), math.radians(-26))
    # Pinky-peach sakura bounce fill light so shadows glow softly pink instead of grey!
    bpy.ops.object.light_add(type="AREA", location=(0, 11, 6.2))
    fill = bpy.context.active_object
    fill.data.energy = 165.0 if not is_dusk else 110.0
    fill.data.size = 12.0
    fill.data.color = (1.0, 0.84, 0.90) if not is_dusk else (1.0, 0.72, 0.82)
    fill.rotation_euler = (math.radians(78), 0, math.radians(180))


def import_glb_scaled(glb_path, target_height, loc, yaw_deg=0.0):
    if not os.path.exists(glb_path):
        print("GLB missing:", glb_path)
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    added = [o for o in bpy.data.objects if o not in before]
    if not added:
        return None
    parent = bpy.data.objects.new(os.path.basename(glb_path), None)
    bpy.context.scene.collection.objects.link(parent)
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for o in added:
        if o.parent is None:
            o.parent = parent
        if o.type == "MESH":
            for corner in o.bound_box:
                wc = o.matrix_world @ Vector(corner)
                mins = Vector((min(mins.x, wc.x), min(mins.y, wc.y), min(mins.z, wc.z)))
                maxs = Vector((max(maxs.x, wc.x), max(maxs.y, wc.y), max(maxs.z, wc.z)))
    h = max(0.01, maxs.z - mins.z)
    sc = target_height / h
    parent.scale = (sc, sc, sc)
    parent.location = Vector((loc[0], loc[1], loc[2] - mins.z * sc))
    parent.rotation_euler = (0, 0, math.radians(yaw_deg))
    return parent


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
    apply_pinky_sakura_lighting(scn, is_dusk=is_dusk)
    return scn


def replace_mat_with_ai(obj_substr, img_path, scale=1.0, rough=0.72):
    m = make_tex_mat(f"ai_{obj_substr}", img_path, scale=scale, rough=rough)
    for o in bpy.data.objects:
        if o.type == "MESH" and obj_substr.lower() in o.name.lower():
            o.data.materials.clear()
            o.data.materials.append(m)


def add_cam(scn, loc, target, lens=32):
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = lens
    cam_o = bpy.data.objects.new("Cam", cam_d)
    scn.collection.objects.link(cam_o)
    cam_o.location = Vector(loc)
    cam_o.rotation_euler = (Vector(target) - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    scn.camera = cam_o


def attach_phone_in_hand(rig, img_path, side="Left"):
    # Raise arm toward camera (+y) & parent sleek phone cleanly at hand facing +y un-mirrored!
    m_body = bpy.data.materials.new("PhoneBody")
    m_body.use_nodes = True
    m_body.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.06, 0.06, 0.09, 1.0)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    body = bpy.context.active_object
    body.scale = (0.86, 0.10, 1.54)
    body.data.materials.append(m_body)
    # Screen faces +y UN-MIRRORED: rot=(90, 0, 180)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 0.06, 0), rotation=(math.radians(90), 0, math.radians(180)))
    scr = bpy.context.active_object
    scr.scale = (0.78, 1.44, 1.0)
    m_scr = bpy.data.materials.new("PhoneScrAI"); m_scr.use_nodes = True; nt = m_scr.node_tree
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(img_path)
    nt.links.new(tx.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    nt.links.new(tx.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Emission Color"])
    nt.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.95
    scr.data.materials.append(m_scr)
    scr.parent = body
    wr = rig["root"].location
    hx = wr.x + (1.42 if side == "Left" else -1.42)
    body.location = Vector((hx, wr.y + 1.45, wr.z + 3.45))
    body.rotation_euler = (math.radians(-4), 0, math.radians(6 if side == "Left" else -6))


def attach_tulips_in_hand(rig, side="Right"):
    def mm(n, c):
        m = bpy.data.materials.new(n); m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*c, 1.0)
        return m
    wr = rig["root"].location
    bx, by, bz = wr.x + (-1.40 if side == "Right" else 1.40), wr.y + 1.40, wr.z + 3.10
    bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=0.22, radius2=0.72, depth=1.35, location=(bx, by, bz), rotation=(math.radians(14), 0, 0))
    bpy.context.active_object.data.materials.append(mm("tw", (0.86, 0.70, 0.54)))
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.30, depth=0.16, location=(bx, by - 0.05, bz - 0.12), rotation=(math.radians(14), 0, 0))
    bpy.context.active_object.data.materials.append(mm("tr", (0.96, 0.42, 0.62)))
    for ox, oy in ((-0.26, 0.10), (0.0, 0.26), (0.26, 0.08), (-0.12, -0.14), (0.18, -0.12)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.05, depth=0.9, location=(bx + ox * 0.5, by + oy * 0.5 - 0.1, bz - 0.35))
        bpy.context.active_object.data.materials.append(mm("ts", (0.24, 0.58, 0.22)))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=0.24, location=(bx + ox, by + oy + 0.18, bz + 0.68))
        o = bpy.context.active_object; o.scale = (0.85, 0.85, 1.35); o.data.materials.append(mm("tp", (1.0, 0.98, 0.96)))


# 1. Exact SHIRAHANA HIGH SCHOOL + REAL GLB PINK SAKURA TREES + AI WALL & GROUND TEXTURES + AI UNIFORMS + AI ROSE PHONE!
scn = reset("shirahana_school", "day")
# Replace boxy placeholder trees with the user's REAL mystical pink sakura GLB trees!
for o in list(bpy.data.objects):
    if "sh_sakura_trees" in o.name:
        bpy.data.objects.remove(o, do_unlink=True)
import_glb_scaled(os.path.join(AI_DIR, "sakura_mystical.glb"), 13.5, (-8.8, -4.5, 0.0), 15)
import_glb_scaled(os.path.join(AI_DIR, "sakura_mystical.glb"), 13.5, (8.8, -4.5, 0.0), -25)
replace_mat_with_ai("sh_court", os.path.join(AI_DIR, "tex_courtyard_ground.png"), scale=28.0, rough=0.78)
replace_mat_with_ai("sh_building", os.path.join(AI_DIR, "tex_shirahana_wall.png"), scale=3.0, rough=0.80)

r_ren = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_ren"), "tsumazi_ren")
r_ren["root"].location = Vector((-3.2, 0.0, 0.0)); r_ren["root"].rotation_euler = (0, 0, math.radians(-10))
r_hana = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_hana"), "tsumazi_hana")
r_hana["root"].location = Vector((0.0, -3.4, 0.0))
r_kuro = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_kuro"), "tsumazi_kuro")
r_kuro["root"].location = Vector((3.2, 0.0, 0.0)); r_kuro["root"].rotation_euler = (0, 0, math.radians(10))
attach_phone_in_hand(r_ren, os.path.join(AI_DIR, "phone_photo_rose_ai.png"), side="Left")
add_cam(scn, (0.0, 15.2, 4.6), (0.0, -3.5, 4.4), lens=32)
scn.render.filepath = os.path.join(OUT, "01_shirahana_cast_and_phone.png")
bpy.ops.render.render(write_still=True)

# 2. SUZUKAZE TEA street + REAL JAPANESE WOODEN HOUSE GLB + AI WOOD TEXTURE + TULIPS IN HAND!
scn = reset("suzukaze_street", "day")
import_glb_scaled(os.path.join(AI_DIR, "japanese_wooden_house.glb"), 13.0, (-12.5, -14.0, 0.0), 22)
replace_mat_with_ai("sz_shop", os.path.join(AI_DIR, "tex_suzukaze_wood.png"), scale=2.5, rough=0.72)
r_ren = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_ren"), "tsumazi_ren")
r_ren["root"].location = Vector((-2.4, 0.0, 0.0)); r_ren["root"].rotation_euler = (0, 0, math.radians(-10))
r_kuro = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_kuro"), "tsumazi_kuro")
r_kuro["root"].location = Vector((2.4, 0.0, 0.0)); r_kuro["root"].rotation_euler = (0, 0, math.radians(10))
attach_tulips_in_hand(r_kuro, side="Right")
add_cam(scn, (0.0, 12.6, 4.4), (0.0, -3.5, 4.2), lens=34)
scn.render.filepath = os.path.join(OUT, "02_suzukaze_street_and_tulips.png")
bpy.ops.render.render(write_still=True)

# 3. Dark-mode Phone Texts Screen UN-MIRRORED (rot=90,0,180!) in clean dark void!
scn = reset(None, is_dusk=True)
w = bpy.data.worlds.new("DarkVoid"); scn.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.02, 0.04, 1.0)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 4.5))
pb = bpy.context.active_object; pb.scale = (5.3, 0.35, 9.2)
m_pb = bpy.data.materials.new("PB"); m_pb.use_nodes = True
m_pb.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.06, 0.06, 0.09, 1.0)
pb.data.materials.append(m_pb)
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.22, 4.5), rotation=(math.radians(90), 0, math.radians(180)))
sc = bpy.context.active_object; sc.scale = (4.85, 8.6, 1.0)
m_sc = bpy.data.materials.new("PScr"); m_sc.use_nodes = True; nt = m_sc.node_tree
tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(os.path.join(PROP_TEX, "phone_texts.png"))
nt.links.new(tx.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Emission Color"])
nt.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.25
sc.data.materials.append(m_sc)
add_cam(scn, (0.0, 14.5, 4.5), (0.0, 0.0, 4.5), lens=38)
scn.render.filepath = os.path.join(OUT, "03_phone_texts_prop.png")
bpy.ops.render.render(write_still=True)

# 4. SUNSET TRAIN STATION platform + Rose & Aven (AI uniforms + pinky golden-hour glow!)
scn = reset("sunset_station", "dusk", is_dusk=True)
r_hana = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_hana"), "tsumazi_hana")
r_hana["root"].location = Vector((-1.9, -1.0, 0.0)); r_hana["root"].rotation_euler = (0, 0, math.radians(-12))
r_kuro = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_kuro"), "tsumazi_kuro")
r_kuro["root"].location = Vector((1.7, -1.0, 0.0)); r_kuro["root"].rotation_euler = (0, 0, math.radians(12))
add_cam(scn, (0.0, 12.2, 4.3), (-0.4, -5.0, 4.0), lens=35)
scn.render.filepath = os.path.join(OUT, "04_sunset_station_cast.png")
bpy.ops.render.render(write_still=True)
print("Ultimate @tsumazi AI + GLB showcase complete!")
