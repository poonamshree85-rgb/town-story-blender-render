"""Patch upstream/bounce/render/blender_render.py with @tsumazi v2 multi-textured sets,
real sakura/house GLBs, round clocks, crisp UV signs/doors/windows/noren, and warm sakura lighting."""
import os

TARGET = os.path.join("upstream", "bounce", "render", "blender_render.py")

PATCH_CODE = r"""
# --- TSUMAZI_V2_MULTITEX_PATCH ---
def _tsumazi_v2_upgrade():
    import math
    import bmesh
    from mathutils import Vector

    ai_dir = os.environ.get("TSUMAZI_AI_DIR", "")
    if not ai_dir or not os.path.isdir(ai_dir):
        cand = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "ai_assets"))
        ai_dir = cand if os.path.isdir(cand) else os.path.abspath("ai_assets")
    if not os.path.isdir(ai_dir):
        print("TSUMAZI_V2: ai_assets dir not found, skipping:", ai_dir)
        return

    def ap(name):
        return os.path.join(ai_dir, name)

    def make_box_tex(name, img_path, scale=0.25, rough=0.72, spec=0.30, bump=0.0, tint=(1.0, 1.0, 1.0), emit=0.0):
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

    def make_uv_tex(name, img_path, rough=0.48, spec=0.25, emit=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = rough
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = spec
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image = bpy.data.images.load(img_path)
        nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
        if emit > 0:
            nt.links.new(tx.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emit
        return m

    def patch_slot(sub, img_path, scale=0.2, rough=0.75, bump=0.0, tint=(1.0, 1.0, 1.0), emit=0.0):
        if not os.path.exists(img_path):
            return
        new_m = make_box_tex(f"tzv2_{sub}", img_path, scale=scale, rough=rough, bump=bump, tint=tint, emit=emit)
        for o in bpy.data.objects:
            if o.type != "MESH":
                continue
            for slot in o.material_slots:
                if slot.material and sub.lower() in slot.material.name.lower():
                    slot.material = new_m

    def tint_slot(sub, rgba, rough=0.58):
        for m in bpy.data.materials:
            if sub.lower() in m.name.lower() and m.use_nodes:
                bsdf = m.node_tree.nodes.get("Principled BSDF")
                if bsdf and not bsdf.inputs["Base Color"].is_linked:
                    bsdf.inputs["Base Color"].default_value = (*rgba, 1.0)
                    bsdf.inputs["Roughness"].default_value = rough

    def add_uv_plane(name, img_path, loc, sx, sy, rot_deg=(90, 0, 180), rough=0.48, emit=0.0):
        if not os.path.exists(img_path):
            return
        bpy.ops.mesh.primitive_plane_add(
            size=1.0, location=loc,
            rotation=(math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])),
        )
        o = bpy.context.active_object
        o.name = name
        o.scale = (sx, sy, 1.0)
        o.data.materials.append(make_uv_tex(f"tzm_{name}", img_path, rough=rough, emit=emit))

    def add_clock(name, img_path, loc, radius=1.5, depth=0.30, rim_rgb=(0.28, 0.44, 0.33)):
        if not os.path.exists(img_path):
            return
        bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=radius, depth=depth, location=loc, rotation=(math.radians(90), 0, 0))
        rim = bpy.context.active_object; rim.name = name + "_rim"
        mr = bpy.data.materials.new(name + "_rm"); mr.use_nodes = True
        mr.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rim_rgb, 1.0)
        mr.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.55
        rim.data.materials.append(mr)
        bm = bmesh.new(); segs = 36; rf = radius * 0.94
        verts = [bm.verts.new((rf * math.cos(i * 2.0 * math.pi / segs), 0.0, rf * math.sin(i * 2.0 * math.pi / segs))) for i in range(segs)]
        f = bm.faces.new(verts)
        uvl = bm.loops.layers.uv.new("UVMap")
        for lp in f.loops:
            v = lp.vert.co
            lp[uvl].uv = (0.5 - v.x / (2.0 * rf), 0.5 + v.z / (2.0 * rf))
        mesh = bpy.data.meshes.new(name + "_fm"); bm.to_mesh(mesh); bm.free()
        face = bpy.data.objects.new(name + "_face", mesh)
        scene.collection.objects.link(face)
        face.location = Vector((loc[0], loc[1] + depth * 0.5 + 0.02, loc[2]))
        face.data.materials.append(make_uv_tex(name + "_face_m", img_path, rough=0.38, emit=0.18))

    def import_glb(glb_path, target_h, loc, yaw_deg=0.0):
        if not os.path.exists(glb_path):
            return
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=glb_path)
        added = [o for o in bpy.data.objects if o not in before]
        if not added:
            return
        parent = bpy.data.objects.new(os.path.basename(glb_path), None)
        scene.collection.objects.link(parent)
        mins = Vector((1e9, 1e9, 1e9)); maxs = Vector((-1e9, -1e9, -1e9))
        for o in added:
            if o.parent is None:
                o.parent = parent
            if o.type == "MESH":
                for c in o.bound_box:
                    wc = o.matrix_world @ Vector(c)
                    mins = Vector((min(mins.x, wc.x), min(mins.y, wc.y), min(mins.z, wc.z)))
                    maxs = Vector((max(maxs.x, wc.x), max(maxs.y, wc.y), max(maxs.z, wc.z)))
        sc = target_h / max(0.01, maxs.z - mins.z)
        parent.scale = (sc, sc, sc)
        parent.location = Vector((loc[0], loc[1], loc[2] - mins.z * sc))
        parent.rotation_euler = (0, 0, math.radians(yaw_deg))

    # Warm sakura daylight / dusk grade matching @tsumazi showcase v2
    is_dusk = (SET_NAME == "sunset_station")
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = 0.22 if not is_dusk else 0.14
    for ob in list(bpy.data.objects):
        if ob.type == "LIGHT" and ob.data.type == "SUN":
            ob.data.energy = 3.9 if not is_dusk else 2.7
            ob.data.color = (1.0, 0.93, 0.87) if not is_dusk else (1.0, 0.68, 0.50)
            ob.data.angle = math.radians(4.8)
            ob.rotation_euler = (math.radians(52), math.radians(10), math.radians(-26))
    bpy.ops.object.light_add(type="AREA", location=(0, 11.5, 6.2))
    fill = bpy.context.active_object
    fill.data.energy = 135.0 if not is_dusk else 105.0
    fill.data.size = 12.0
    fill.data.color = (1.0, 0.91, 0.90) if not is_dusk else (1.0, 0.72, 0.78)
    fill.rotation_euler = (math.radians(78), 0, math.radians(180))

    if SET_NAME == "shirahana_school":
        for o in list(bpy.data.objects):
            if "sh_sakura_trees" in o.name or o.type == "FONT":
                bpy.data.objects.remove(o, do_unlink=True)
        patch_slot("sh_cream", ap("tex_shirahana_wall.png"), scale=0.14, rough=0.80, bump=0.06, tint=(1.0, 0.98, 0.92))
        patch_slot("sh_court", ap("tex_courtyard_ground.png"), scale=0.09, rough=0.78, bump=0.07, tint=(1.0, 0.98, 0.94))
        tint_slot("sh_sage", (0.28, 0.44, 0.33), rough=0.58)
        tint_slot("sh_sage_l", (0.48, 0.64, 0.50), rough=0.58)
        tint_slot("sh_trim", (0.98, 0.97, 0.95), rough=0.45)
        tint_slot("sh_hedge", (0.34, 0.58, 0.28), rough=0.80)
        # Slightly narrower sign (11.2m) + sakura trees pushed to x=±10.6 so ALL letters stay readable!
        add_uv_plane("sh_sign_board", ap("sign_shirahana.png"), (0.0, -9.78, 8.1), 11.2, 1.38, rough=0.48, emit=0.14)
        add_uv_plane("sh_doors_tex",  ap("tex_school_doors.png"), (0.0, -15.56, 3.25), 12.2, 6.2, rough=0.22, emit=0.16)
        add_uv_plane("sh_win_tex",    ap("tex_school_window.png"), (0.0, -15.56, 14.3), 9.4, 5.4, rough=0.18, emit=0.18)
        add_clock("sh_round_clock", ap("tex_clock_face.png"), (0.0, -15.50, 20.1), radius=2.38, depth=0.35, rim_rgb=(0.28, 0.44, 0.33))
        import_glb(ap("sakura_mystical.glb"), 13.5, (-10.6, -4.8, 0.0), 15)
        import_glb(ap("sakura_mystical.glb"), 13.5, (10.6, -4.8, 0.0), -25)
        print("TSUMAZI_V2: Upgraded shirahana_school with multi-textures & GLB sakura trees!")

    elif SET_NAME == "suzukaze_street":
        for o in list(bpy.data.objects):
            if o.type == "FONT":
                bpy.data.objects.remove(o, do_unlink=True)
        patch_slot("sz_cream", ap("tex_shirahana_wall.png"), scale=0.18, rough=0.78, bump=0.06, tint=(1.0, 0.97, 0.91))
        patch_slot("sz_wood",  ap("tex_suzukaze_wood.png"), scale=0.35, rough=0.68, bump=0.08)
        patch_slot("sz_pav",   ap("tex_courtyard_ground.png"), scale=0.12, rough=0.80, bump=0.06)
        tint_slot("sz_sage", (0.24, 0.42, 0.33), rough=0.58)
        add_uv_plane("sz_sign_tex",   ap("sign_suzukaze.png"), (0.0, -7.65, 6.85), 11.4, 1.60, rough=0.48, emit=0.16)
        add_uv_plane("sz_awning_tex", ap("tex_tea_awning.png"), (0.0, -7.00, 8.20), 12.6, 1.85, rot_deg=(58, 0, 180), rough=0.72)
        add_uv_plane("sz_noren_tex",  ap("tex_noren.png"), (1.4, -7.42, 4.95), 3.9, 2.15, rough=0.82)
        add_uv_plane("sz_shelf_tex",  ap("tex_tea_shelves.png"), (-3.6, -7.42, 3.05), 4.6, 3.15, rough=0.55, emit=0.12)
        import_glb(ap("japanese_wooden_house.glb"), 13.0, (-12.5, -14.0, 0.0), 22)

    elif SET_NAME == "sunset_station":
        for o in list(bpy.data.objects):
            if o.type == "FONT":
                bpy.data.objects.remove(o, do_unlink=True)
        patch_slot("ss_plat", ap("tex_station_tiles.png"), scale=0.22, rough=0.78, bump=0.06)
        patch_slot("ss_yel",  ap("tex_yellow_tactile.png"), scale=0.55, rough=0.62, bump=0.14)
        tint_slot("ss_sage", (0.29, 0.48, 0.38), rough=0.52)
        add_uv_plane("ss_roof_corr", ap("tex_corrugated_roof.png"), (0.5, -2.0, 8.92), 12.8, 21.8, rot_deg=(180, 0, 0), rough=0.60)
        add_clock("ss_round_clock", ap("tex_clock_face.png"), (-1.4, -6.55, 7.6), radius=1.08, depth=0.26, rim_rgb=(0.24, 0.38, 0.30))
        add_uv_plane("ss_track1_sign", ap("sign_track1.png"), (2.0, -6.55, 7.65), 3.9, 1.0, rough=0.40, emit=0.45)

_tsumazi_v2_upgrade()
# --- END_TSUMAZI_V2_MULTITEX_PATCH ---
"""

with open(TARGET, "r", encoding="utf8") as f:
    src = f.read()

if "TSUMAZI_V2_MULTITEX_PATCH" not in src:
    marker = "bpy.ops.render.render"
    idx = src.rfind(marker)
    if idx != -1:
        ls = src.rfind("\n", 0, idx) + 1
        src = src[:ls] + PATCH_CODE + "\n" + src[ls:]
    else:
        src += "\n" + PATCH_CODE
    with open(TARGET, "w", encoding="utf8") as f:
        f.write(src)
    print("Patched blender_render.py with TSUMAZI_V2_MULTITEX_PATCH!")
