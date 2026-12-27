"""Ultimate @tsumazi v2 showcase: MULTI-TEXTURE per-slot patching, razor-sharp signs/clocks/noren/doors/windows,
real GLB sakura & Japanese house, sculpted multi-petal textured tulip bouquet, un-hidden AI Rose phone, golden-hour station."""
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Euler

ROOT = os.path.abspath("upstream")
AI_DIR = os.path.abspath("ai_assets")
PROP_TEX = os.path.join(ROOT, "assets", "generated", "tsumazi_props")
sys.path.insert(0, os.path.join(ROOT, "bounce", "render"))
sys.path.insert(0, os.path.join(ROOT, "blender"))

import sets as bsets
import rbx_import

OUT = os.path.abspath("tsumazi_showcase")
os.makedirs(OUT, exist_ok=True)


def ai_path(name):
    return os.path.join(AI_DIR, name)


def make_box_tex_mat(name, img_path, scale=1.0, rough=0.68, spec=0.30, bump=0.0, tint=(1.0, 1.0, 1.0), emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(img_path)
    tx.projection = "BOX"
    tx.projection_blend = 0.25
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"])

    if tint != (1.0, 1.0, 1.0):
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs["B"].default_value = (*tint, 1.0)
        nt.links.new(tx.outputs["Color"], mix.inputs["A"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    else:
        nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])

    if bump > 0:
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump
        bmp.inputs["Distance"].default_value = 0.08
        nt.links.new(tx.outputs["Color"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    if emit > 0:
        nt.links.new(tx.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


def make_uv_tex_mat(name, img_path, rough=0.52, spec=0.25, emit=0.0, alpha_clip=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(img_path)
    tx.extension = "CLIP" if alpha_clip else "REPEAT"
    nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    if alpha_clip:
        nt.links.new(tx.outputs["Alpha"], bsdf.inputs["Alpha"])
    if emit > 0:
        nt.links.new(tx.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


def patch_material_slot(mat_substr, img_path, scale=0.25, rough=0.72, bump=0.0, tint=(1.0, 1.0, 1.0), emit=0.0):
    """Patch ONLY material slots matching mat_substr — preserves ALL other colors/slots on batched objects!"""
    if not os.path.exists(img_path):
        print("WARN missing texture:", img_path)
        return 0
    new_m = make_box_tex_mat(f"p_{mat_substr}", img_path, scale=scale, rough=rough, bump=bump, tint=tint, emit=emit)
    hit = 0
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        for idx, slot in enumerate(o.material_slots):
            if slot.material and mat_substr.lower() in slot.material.name.lower():
                slot.material = new_m
                hit += 1
    print(f"Patched {hit} slots matching '{mat_substr}' -> {os.path.basename(img_path)}")
    return hit


def tint_material_slot(mat_substr, rgba, rough=0.58, spec=0.25):
    for m in bpy.data.materials:
        if mat_substr.lower() in m.name.lower() and m.use_nodes:
            bsdf = m.node_tree.nodes.get("Principled BSDF")
            if bsdf and not bsdf.inputs["Base Color"].is_linked:
                bsdf.inputs["Base Color"].default_value = (*rgba, 1.0)
                bsdf.inputs["Roughness"].default_value = rough
                if "Specular IOR Level" in bsdf.inputs:
                    bsdf.inputs["Specular IOR Level"].default_value = spec


def add_uv_plane(name, img_path, loc, sx, sy, rot_deg=(90, 0, 180), rough=0.50, emit=0.0):
    """Crisp un-mirrored UV-mapped sign/window/door/noren plane facing +y camera."""
    bpy.ops.mesh.primitive_plane_add(
        size=1.0,
        location=loc,
        rotation=(math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])),
    )
    o = bpy.context.active_object
    o.name = name
    o.scale = (sx, sy, 1.0)
    o.data.materials.append(make_uv_tex_mat(f"m_{name}", img_path, rough=rough, emit=emit))
    return o


def add_clock_disc(name, img_path, loc, radius=1.5, depth=0.28, rim_rgb=(0.24, 0.39, 0.28)):
    """Round sage-rimmed clock housing with crisp UV-mapped 1-12 clock face facing +y camera."""
    # Housing cylinder rotated so flat face points +y
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=36, radius=radius, depth=depth,
        location=loc, rotation=(math.radians(90), 0, 0),
    )
    rim = bpy.context.active_object
    rim.name = name + "_rim"
    mr = bpy.data.materials.new(name + "_rim_m"); mr.use_nodes = True
    mr.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rim_rgb, 1.0)
    mr.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.55
    rim.data.materials.append(mr)

    # Flat UV-mapped circular clock face disc just in front of rim (+y)
    bm = bmesh.new()
    segs = 36
    r_f = radius * 0.94
    verts = []
    for i in range(segs):
        a = i * 2.0 * math.pi / segs
        verts.append(bm.verts.new((r_f * math.cos(a), 0.0, r_f * math.sin(a))))
    f = bm.faces.new(verts)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for lp in f.loops:
        v = lp.vert.co
        # Facing +y looking toward -y: +x is LEFT on screen, so flip U!
        lp[uv_layer].uv = (0.5 - v.x / (2.0 * r_f), 0.5 + v.z / (2.0 * r_f))
    mesh = bpy.data.meshes.new(name + "_face_mesh")
    bm.to_mesh(mesh)
    bm.free()
    face = bpy.data.objects.new(name + "_face", mesh)
    bpy.context.scene.collection.objects.link(face)
    face.location = Vector((loc[0], loc[1] + depth * 0.5 + 0.02, loc[2]))
    face.data.materials.append(make_uv_tex_mat(name + "_face_m", img_path, rough=0.38, emit=0.18))
    return rim, face


def remove_text_matching(sub):
    for o in list(bpy.data.objects):
        if o.type in ("FONT", "MESH") and sub.lower() in o.name.lower():
            bpy.data.objects.remove(o, do_unlink=True)


def apply_sakura_lighting(scn, is_dusk=False):
    scn.view_settings.view_transform = "Filmic"
    scn.view_settings.look = "Medium High Contrast"
    scn.view_settings.exposure = 0.22 if not is_dusk else 0.14
    for ob in list(bpy.data.objects):
        if ob.type == "LIGHT" and ob.data.type == "SUN":
            ob.data.energy = 3.9 if not is_dusk else 2.7
            ob.data.color = (1.0, 0.93, 0.87) if not is_dusk else (1.0, 0.68, 0.50)
            ob.data.angle = math.radians(4.8)
            ob.rotation_euler = (math.radians(52), math.radians(10), math.radians(-26))
    # Soft warm-peach/pink sakura bounce fill (subtle so cream walls stay warm ivory, NOT violet!)
    bpy.ops.object.light_add(type="AREA", location=(0, 11.5, 6.2))
    fill = bpy.context.active_object
    fill.data.energy = 135.0 if not is_dusk else 105.0
    fill.data.size = 12.0
    fill.data.color = (1.0, 0.91, 0.90) if not is_dusk else (1.0, 0.72, 0.78)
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
    scn.eevee.taa_render_samples = 16
    scn.render.resolution_x = 540
    scn.render.resolution_y = 960
    scn.render.image_settings.file_format = "PNG"
    if set_name:
        lk = bsets.look_for(set_name, look_override)
        bsets.build(set_name, scn, lk)
        bsets.finish(lk)
    apply_sakura_lighting(scn, is_dusk=is_dusk)
    return scn


def add_cam(scn, loc, target, lens=32):
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = lens
    cam_o = bpy.data.objects.new("Cam", cam_d)
    scn.collection.objects.link(cam_o)
    cam_o.location = Vector(loc)
    cam_o.rotation_euler = (Vector(target) - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    scn.camera = cam_o


def attach_phone_in_hand(rig, img_path, side="Left"):
    """FIXED: unscaled PhoneRoot empty so screen y=+0.068 sits cleanly IN FRONT of the dark metallic bezel!"""
    root = bpy.data.objects.new("PhoneRoot", None)
    bpy.context.scene.collection.objects.link(root)

    m_body = bpy.data.materials.new("PhoneBody")
    m_body.use_nodes = True
    bsdf = m_body.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.05, 0.05, 0.08, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.25
    bsdf.inputs["Metallic"].default_value = 0.65

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    body = bpy.context.active_object
    body.name = "PhoneBezel"
    body.scale = (0.88, 0.08, 1.56)
    body.data.materials.append(m_body)
    body.parent = root

    # Screen placed in UNSCALED PhoneRoot coords clearly ahead of half-thickness 0.04!
    bpy.ops.mesh.primitive_plane_add(
        size=1.0,
        location=(0, 0.062, 0),
        rotation=(math.radians(90), 0, math.radians(180)),
    )
    scr = bpy.context.active_object
    scr.name = "PhoneScreenAI"
    scr.scale = (0.78, 1.44, 1.0)
    scr.data.materials.append(make_uv_tex_mat("PhoneScrMat", img_path, rough=0.20, emit=0.92))
    scr.parent = root

    wr = rig["root"].location
    hx = wr.x + (1.42 if side == "Left" else -1.42)
    root.location = Vector((hx, wr.y + 1.48, wr.z + 3.45))
    root.rotation_euler = (math.radians(-4), 0, math.radians(6 if side == "Left" else -6))


def _make_cupped_tulip(parent, mat_petal, mat_stem, mat_stamen, loc, tilt_deg=(0, 0, 0), scale=1.0):
    """Multi-petal cupped white tulip bud with 4 overlapping silky petals + golden stamen core!"""
    tul = bpy.data.objects.new("Tulip", None)
    bpy.context.scene.collection.objects.link(tul)
    tul.parent = parent
    tul.location = Vector(loc)
    tul.rotation_euler = (math.radians(tilt_deg[0]), math.radians(tilt_deg[1]), math.radians(tilt_deg[2]))
    tul.scale = (scale, scale, scale)

    # 4 overlapping cupped petals around vertical stem axis
    for k in range(4):
        ang = k * (math.pi * 0.5)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=0.16, location=(0, 0, 0))
        p = bpy.context.active_object
        p.parent = tul
        p.scale = (0.85, 0.42, 1.65)
        p.location = Vector((0.08 * math.cos(ang), 0.08 * math.sin(ang), 0.22))
        p.rotation_euler = (math.radians(18) * math.sin(ang), -math.radians(18) * math.cos(ang), ang + math.pi * 0.5)
        p.data.materials.append(mat_petal)

    # Tiny golden stamen dot inside bloom
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.06, location=(0, 0, 0.20))
    st = bpy.context.active_object
    st.parent = tul
    st.data.materials.append(mat_stamen)

    # Curved green stem below bloom
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.042, depth=1.25, location=(0, 0, -0.58))
    sm = bpy.context.active_object
    sm.parent = tul
    sm.data.materials.append(mat_stem)


def attach_tulips_in_hand(rig, side="Right"):
    """Rich multi-layered textured tulip bouquet: pleated kraft paper fans, glossy pink satin bow, veined green stems, cupped white tulips!"""
    m_kraft = make_box_tex_mat("bq_kraft", ai_path("tex_kraft_wrap.png"), scale=1.4, rough=0.78, bump=0.10)
    m_kraft_in = make_box_tex_mat("bq_kraft_in", ai_path("tex_kraft_wrap.png"), scale=1.8, rough=0.80, bump=0.08, tint=(0.98, 0.90, 0.84))
    m_rib = make_box_tex_mat("bq_ribbon", ai_path("tex_pink_ribbon.png"), scale=1.6, rough=0.28, spec=0.65, bump=0.04)
    m_petal = make_box_tex_mat("bq_petal", ai_path("tex_tulip_petal.png"), scale=2.2, rough=0.38, spec=0.35, bump=0.05)
    m_stem = make_box_tex_mat("bq_stem", ai_path("tex_tulip_stem.png"), scale=2.0, rough=0.62, bump=0.06)
    m_stam = bpy.data.materials.new("bq_stamen"); m_stam.use_nodes = True
    m_stam.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.98, 0.82, 0.22, 1.0)

    broot = bpy.data.objects.new("TulipBouquetRoot", None)
    bpy.context.scene.collection.objects.link(broot)

    # Outer pleated layered kraft paper cone (8 fanned overlapping panels!)
    for i in range(8):
        a = -math.pi * 0.72 + i * (math.pi * 1.44 / 7.0)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
        wp = bpy.context.active_object
        wp.parent = broot
        wp.scale = (0.58, 0.04, 1.45)
        wp.location = Vector((0.36 * math.sin(a), -0.32 * math.cos(a) - 0.08, 0.14 + (i % 2) * 0.10))
        wp.rotation_euler = (math.radians(-18), math.radians(14 * math.sin(a)), a)
        wp.data.materials.append(m_kraft if i % 2 == 0 else m_kraft_in)

    # Inner soft cream tissue ruff collar
    bpy.ops.mesh.primitive_cone_add(vertices=18, radius1=0.22, radius2=0.72, depth=1.18, location=(0, 0, 0.02))
    cone = bpy.context.active_object
    cone.parent = broot
    cone.data.materials.append(m_kraft_in)

    # Glossy pink satin ribbon collar + 2 bow loops + 2 ribbon tails
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.33, depth=0.18, location=(0, 0, -0.18))
    band = bpy.context.active_object; band.parent = broot; band.data.materials.append(m_rib)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.16, minor_radius=0.05, location=(sx * 0.22, 0.28, -0.18), rotation=(math.radians(82), math.radians(sx * 18), 0))
        lp = bpy.context.active_object; lp.parent = broot; lp.data.materials.append(m_rib)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * 0.16, 0.26, -0.44), rotation=(math.radians(12), math.radians(sx * 18), 0))
        tl = bpy.context.active_object; tl.scale = (0.11, 0.025, 0.48); tl.parent = broot; tl.data.materials.append(m_rib)

    # 6 cupped multi-petal silky white tulips bursting cleanly out the top!
    specs = [
        ((-0.34, 0.04, 0.80), (-10, -20, 12), 1.05),
        ((0.0,   0.18, 0.94), (-8, 0, 0),     1.12),
        ((0.34,  0.04, 0.80), (-10, 20, -12), 1.05),
        ((-0.20, -0.14, 0.72), (8, -14, 24),  0.98),
        ((0.20,  -0.14, 0.72), (8, 14, -24),  0.98),
        ((0.0,   -0.02, 0.76), (4, 0, 45),    1.00),
    ]
    for loc, tlt, sc in specs:
        _make_cupped_tulip(broot, m_petal, m_stem, m_stam, loc, tlt, sc)

    wr = rig["root"].location
    bx = wr.x + (-1.38 if side == "Right" else 1.38)
    broot.location = Vector((bx, wr.y + 1.48, wr.z + 3.12))
    broot.rotation_euler = (math.radians(16), math.radians(12 if side == "Right" else -12), math.radians(-10))


# =====================================================================
# 1. EXACT SHIRAHANA HIGH SCHOOL — multi-color, multi-textured!
# =====================================================================
scn = reset("shirahana_school", "day")
for o in list(bpy.data.objects):
    if "sh_sakura_trees" in o.name:
        bpy.data.objects.remove(o, do_unlink=True)
# Remove old 3D font text that caused duplicate shadow echo!
for o in list(bpy.data.objects):
    if o.type == "FONT":
        bpy.data.objects.remove(o, do_unlink=True)

# Patch ONLY cream stucco & courtyard ground — KEEP sage trim, white columns, blue glass, hedges!
patch_material_slot("sh_cream", ai_path("tex_shirahana_wall.png"), scale=0.14, rough=0.80, bump=0.06, tint=(1.0, 0.98, 0.92))
patch_material_slot("sh_court", ai_path("tex_courtyard_ground.png"), scale=0.09, rough=0.78, bump=0.07, tint=(1.0, 0.98, 0.94))
tint_material_slot("sh_sage", (0.28, 0.44, 0.33), rough=0.58)
tint_material_slot("sh_sage_l", (0.48, 0.64, 0.50), rough=0.58)
tint_material_slot("sh_trim", (0.98, 0.97, 0.95), rough=0.45)
tint_material_slot("sh_hedge", (0.34, 0.58, 0.28), rough=0.80)

# Razor-sharp UV-mapped facade textures (matching ref_01_school.png!)
add_uv_plane("sh_sign_board", ai_path("sign_shirahana.png"), (0.0, -9.78, 8.1), 13.4, 1.50, rough=0.48, emit=0.14)
add_uv_plane("sh_doors_tex",  ai_path("tex_school_doors.png"), (0.0, -15.56, 3.25), 12.2, 6.2, rough=0.22, emit=0.16)
add_uv_plane("sh_win_tex",    ai_path("tex_school_window.png"), (0.0, -15.56, 14.3), 9.4, 5.4, rough=0.18, emit=0.18)
add_clock_disc("sh_round_clock", ai_path("tex_clock_face.png"), (0.0, -15.50, 20.1), radius=2.38, depth=0.35, rim_rgb=(0.28, 0.44, 0.33))

# User's REAL mystical pink sakura GLB trees framing both sides
import_glb_scaled(ai_path("sakura_mystical.glb"), 13.5, (-8.8, -4.5, 0.0), 15)
import_glb_scaled(ai_path("sakura_mystical.glb"), 13.5, (8.8, -4.5, 0.0), -25)

r_ren = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_ren"), "tsumazi_ren")
r_ren["root"].location = Vector((-3.2, 0.0, 0.0)); r_ren["root"].rotation_euler = (0, 0, math.radians(-10))
r_hana = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_hana"), "tsumazi_hana")
r_hana["root"].location = Vector((0.0, -3.4, 0.0))
r_kuro = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_kuro"), "tsumazi_kuro")
r_kuro["root"].location = Vector((3.2, 0.0, 0.0)); r_kuro["root"].rotation_euler = (0, 0, math.radians(10))
attach_phone_in_hand(r_ren, ai_path("phone_photo_rose_ai.png"), side="Left")
add_cam(scn, (0.0, 16.2, 4.6), (0.0, -3.5, 5.2), lens=28)
scn.render.filepath = os.path.join(OUT, "01_shirahana_cast_and_phone.png")
bpy.ops.render.render(write_still=True)


# =====================================================================
# 2. EXACT SUZUKAZE TEA STREET — multi-texture cafe, awning, noren, tins, flower stall & sculpted tulip bouquet!
# =====================================================================
scn = reset("suzukaze_street", "day")
for o in list(bpy.data.objects):
    if o.type == "FONT":
        bpy.data.objects.remove(o, do_unlink=True)

# Patch ONLY individual materials — NEVER wipe sage signboard/noren/jars/flowers to wood!
patch_material_slot("sz_cream", ai_path("tex_shirahana_wall.png"), scale=0.18, rough=0.78, bump=0.06, tint=(1.0, 0.97, 0.91))
patch_material_slot("sz_wood",  ai_path("tex_suzukaze_wood.png"), scale=0.35, rough=0.68, bump=0.08)
patch_material_slot("sz_pav",   ai_path("tex_courtyard_ground.png"), scale=0.12, rough=0.80, bump=0.06)
tint_material_slot("sz_sage", (0.24, 0.42, 0.33), rough=0.58)
tint_material_slot("sz_side_l", (0.94, 0.89, 0.80), rough=0.78)
tint_material_slot("sz_side_r", (0.80, 0.88, 0.81), rough=0.78)
patch_material_slot("sz_lan", ai_path("tex_lantern.png"), scale=0.65, rough=0.45, emit=1.15)
patch_material_slot("sz_rl",  ai_path("tex_lantern.png"), scale=0.65, rough=0.45, emit=0.95, tint=(1.0, 0.64, 0.46))

# Razor-sharp UV-mapped storefront details matching ref_02_tea_bouquet.png!
add_uv_plane("sz_sign_tex",   ai_path("sign_suzukaze.png"), (0.0, -7.65, 6.85), 11.4, 1.60, rough=0.48, emit=0.16)
add_uv_plane("sz_awning_tex", ai_path("tex_tea_awning.png"), (0.0, -7.00, 8.20), 12.6, 1.85, rot_deg=(58, 0, 180), rough=0.72)
add_uv_plane("sz_noren_tex",  ai_path("tex_noren.png"), (1.4, -7.42, 4.95), 3.9, 2.15, rough=0.82)
add_uv_plane("sz_shelf_tex",  ai_path("tex_tea_shelves.png"), (-3.6, -7.42, 3.05), 4.6, 3.15, rough=0.55, emit=0.12)

# Dark walnut timber frame trim around storefront window & doorway
m_walnut = make_box_tex_mat("sz_walnut_f", ai_path("tex_suzukaze_wood.png"), scale=0.45, rough=0.62, tint=(0.55, 0.42, 0.34))
for fx, fw in ((-6.0, 0.42), (-1.1, 0.38), (3.5, 0.42)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(fx, -7.60, 3.0))
    fr = bpy.context.active_object; fr.scale = (fw, 0.45, 5.8); fr.data.materials.append(m_walnut)

# Vibrant potted flower stall on right side (red/yellow/white flowers in cream ceramic pots!)
m_pot = bpy.data.materials.new("sz_pot"); m_pot.use_nodes = True
m_pot.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.94, 0.90, 0.82, 1.0)
for px, fcol in ((4.4, (0.88, 0.16, 0.16)), (5.6, (0.98, 0.80, 0.18)), (6.7, (0.98, 0.97, 0.94))):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.46, depth=0.85, location=(px, -6.5, 2.55))
    bpy.context.active_object.data.materials.append(m_pot)
    mf = bpy.data.materials.new(f"fl_{px}"); mf.use_nodes = True
    mf.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*fcol, 1.0)
    for k in range(5):
        a = k * 2 * math.pi / 5
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.22, location=(px + 0.22 * math.cos(a), -6.5 + 0.22 * math.sin(a), 3.18))
        fo = bpy.context.active_object; fo.scale = (1.0, 1.0, 0.75); fo.data.materials.append(mf)

# User's real Japanese wooden house GLB in background
import_glb_scaled(ai_path("japanese_wooden_house.glb"), 13.0, (-12.5, -14.0, 0.0), 22)

r_ren = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_ren"), "tsumazi_ren")
r_ren["root"].location = Vector((-2.4, 0.0, 0.0)); r_ren["root"].rotation_euler = (0, 0, math.radians(-10))
r_kuro = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_kuro"), "tsumazi_kuro")
r_kuro["root"].location = Vector((2.4, 0.0, 0.0)); r_kuro["root"].rotation_euler = (0, 0, math.radians(10))
attach_tulips_in_hand(r_kuro, side="Right")
add_cam(scn, (0.0, 13.4, 4.4), (0.0, -3.5, 4.4), lens=30)
scn.render.filepath = os.path.join(OUT, "02_suzukaze_street_and_tulips.png")
bpy.ops.render.render(write_still=True)


# =====================================================================
# 3. Dark-mode Phone Texts Screen UN-MIRRORED in clean dark void (verified 100%)
# =====================================================================
scn = reset(None, is_dusk=True)
w = bpy.data.worlds.new("DarkVoid"); scn.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.02, 0.04, 1.0)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 4.5))
pb = bpy.context.active_object; pb.scale = (5.3, 0.35, 9.2)
m_pb = bpy.data.materials.new("PB"); m_pb.use_nodes = True
m_pb.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.06, 0.06, 0.09, 1.0)
pb.data.materials.append(m_pb)
add_uv_plane("PScrPlane", os.path.join(PROP_TEX, "phone_texts.png"), (0.0, 0.22, 4.5), 4.85, 8.6, rough=0.25, emit=1.22)
add_cam(scn, (0.0, 14.5, 4.5), (0.0, 0.0, 4.5), lens=38)
scn.render.filepath = os.path.join(OUT, "03_phone_texts_prop.png")
bpy.ops.render.render(write_still=True)


# =====================================================================
# 4. SUNSET TRAIN STATION — tiled platform, yellow tactile dots, round clock & unblocked TRACK 1!
# =====================================================================
scn = reset("sunset_station", "dusk", is_dusk=True)
for o in list(bpy.data.objects):
    if o.type == "FONT":
        bpy.data.objects.remove(o, do_unlink=True)

patch_material_slot("ss_plat", ai_path("tex_station_tiles.png"), scale=0.22, rough=0.78, bump=0.06)
patch_material_slot("ss_yel",  ai_path("tex_yellow_tactile.png"), scale=0.55, rough=0.62, bump=0.14)
tint_material_slot("ss_sage", (0.29, 0.48, 0.38), rough=0.52)

# Corrugated cream canopy ceiling panel + round clock + TRACK 1 sign clear of pillars!
add_uv_plane("ss_roof_corr", ai_path("tex_corrugated_roof.png"), (0.5, -2.0, 8.92), 12.8, 21.8, rot_deg=(180, 0, 0), rough=0.60)
add_clock_disc("ss_round_clock", ai_path("tex_clock_face.png"), (-1.4, -6.55, 7.6), radius=1.08, depth=0.26, rim_rgb=(0.24, 0.38, 0.30))
add_uv_plane("ss_track1_sign", ai_path("sign_track1.png"), (2.0, -6.55, 7.65), 3.9, 1.0, rough=0.40, emit=0.45)

r_hana = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_hana"), "tsumazi_hana")
r_hana["root"].location = Vector((-1.9, -1.0, 0.0)); r_hana["root"].rotation_euler = (0, 0, math.radians(-12))
r_kuro = rbx_import.import_avatar(os.path.join(ROOT, "assets", "avatars_classic", "tsumazi_kuro"), "tsumazi_kuro")
r_kuro["root"].location = Vector((1.7, -1.0, 0.0)); r_kuro["root"].rotation_euler = (0, 0, math.radians(12))
add_cam(scn, (0.0, 12.2, 4.3), (-0.4, -5.0, 4.0), lens=35)
scn.render.filepath = os.path.join(OUT, "04_sunset_station_cast.png")
bpy.ops.render.render(write_still=True)

print("Ultimate @tsumazi v2 multi-textured showcase complete!")
