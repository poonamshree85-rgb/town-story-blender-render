"""Patch upstream/bounce/render/blender_render.py with FULL @tsumazi Part 1 upgrades:
multi-textured sets, real GLB sakura/house, in-hand Rose AI phone, sculpted tulip bouquet,
smooth kissing animation, full-screen dark-mode mobile chat prop, pure-black shadow attacker,
and animated rushing metro train!"""
import os

TARGET = os.path.join("upstream", "bounce", "render", "blender_render.py")

PATCH_CODE = r"""
# --- TSUMAZI_V2_MULTITEX_PATCH ---
def _tsumazi_v2_upgrade():
    import math
    import bmesh
    from mathutils import Vector

    seg_idx = int(os.environ.get("SEG", "-1"))
    ai_dir = os.environ.get("TSUMAZI_AI_DIR", "")
    if not ai_dir or not os.path.isdir(ai_dir):
        cand = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "ai_assets"))
        ai_dir = cand if os.path.isdir(cand) else os.path.abspath("ai_assets")
    prop_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "assets", "generated", "tsumazi_props"))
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
            return None
        bpy.ops.mesh.primitive_plane_add(
            size=1.0, location=loc,
            rotation=(math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])),
        )
        o = bpy.context.active_object
        o.name = name
        o.scale = (sx, sy, 1.0)
        o.data.materials.append(make_uv_tex(f"tzm_{name}", img_path, rough=rough, emit=emit))
        return o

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

    def attach_phone_to_rig(rig, img_path, side="Left"):
        if not rig or not os.path.exists(img_path):
            return
        root = bpy.data.objects.new("PhoneRoot", None)
        scene.collection.objects.link(root)
        m_body = bpy.data.materials.new("PhoneBody"); m_body.use_nodes = True
        bsdf = m_body.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (0.05, 0.05, 0.08, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.25
        bsdf.inputs["Metallic"].default_value = 0.65
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
        body = bpy.context.active_object; body.name = "PhoneBezel"
        body.scale = (0.88, 0.08, 1.56); body.data.materials.append(m_body); body.parent = root
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 0.064, 0), rotation=(math.radians(90), 0, math.radians(180)))
        scr = bpy.context.active_object; scr.name = "PhoneScreenAI"
        scr.scale = (0.78, 1.44, 1.0)
        scr.data.materials.append(make_uv_tex("PhoneScrMat", img_path, rough=0.20, emit=0.95))
        scr.parent = root
        root.parent = rig["root"]
        root.location = Vector((1.42 if side == "Left" else -1.42, 1.55, 3.45))
        root.rotation_euler = (math.radians(-4), 0, math.radians(6 if side == "Left" else -6))

    def attach_tulips_to_rig(rig, side="Right"):
        if not rig or not os.path.exists(ap("tex_tulip_petal.png")):
            return
        m_kraft = make_box_tex("bq_kraft", ap("tex_kraft_wrap.png"), scale=1.4, rough=0.78, bump=0.10)
        m_kraft_in = make_box_tex("bq_kraft_in", ap("tex_kraft_wrap.png"), scale=1.8, rough=0.80, bump=0.08, tint=(0.98, 0.90, 0.84))
        m_rib = make_box_tex("bq_ribbon", ap("tex_pink_ribbon.png"), scale=1.6, rough=0.28, spec=0.65, bump=0.04)
        m_petal = make_box_tex("bq_petal", ap("tex_tulip_petal.png"), scale=2.2, rough=0.38, spec=0.35, bump=0.05)
        m_stem = make_box_tex("bq_stem", ap("tex_tulip_stem.png"), scale=2.0, rough=0.62, bump=0.06)
        m_stam = bpy.data.materials.new("bq_stamen"); m_stam.use_nodes = True
        m_stam.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.98, 0.82, 0.22, 1.0)
        broot = bpy.data.objects.new("TulipBouquetRoot", None)
        scene.collection.objects.link(broot)
        for i in range(8):
            a = -math.pi * 0.72 + i * (math.pi * 1.44 / 7.0)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
            wp = bpy.context.active_object; wp.parent = broot
            wp.scale = (0.58, 0.04, 1.45)
            wp.location = Vector((0.36 * math.sin(a), -0.32 * math.cos(a) - 0.08, 0.14 + (i % 2) * 0.10))
            wp.rotation_euler = (math.radians(-18), math.radians(14 * math.sin(a)), a)
            wp.data.materials.append(m_kraft if i % 2 == 0 else m_kraft_in)
        bpy.ops.mesh.primitive_cone_add(vertices=18, radius1=0.22, radius2=0.72, depth=1.18, location=(0, 0, 0.02))
        cone = bpy.context.active_object; cone.parent = broot; cone.data.materials.append(m_kraft_in)
        bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.33, depth=0.18, location=(0, 0, -0.18))
        band = bpy.context.active_object; band.parent = broot; band.data.materials.append(m_rib)
        for sx in (-1, 1):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.16, minor_radius=0.05, location=(sx * 0.22, 0.28, -0.18), rotation=(math.radians(82), math.radians(sx * 18), 0))
            lp = bpy.context.active_object; lp.parent = broot; lp.data.materials.append(m_rib)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * 0.16, 0.26, -0.44), rotation=(math.radians(12), math.radians(sx * 18), 0))
            tl = bpy.context.active_object; tl.scale = (0.11, 0.025, 0.48); tl.parent = broot; tl.data.materials.append(m_rib)
        for loc, tlt, sc in (
            ((-0.34, 0.04, 0.80), (-10, -20, 12), 1.05),
            ((0.0, 0.18, 0.94), (-8, 0, 0), 1.12),
            ((0.34, 0.04, 0.80), (-10, 20, -12), 1.05),
            ((-0.20, -0.14, 0.72), (8, -14, 24), 0.98),
            ((0.20, -0.14, 0.72), (8, 14, -24), 0.98),
            ((0.0, -0.02, 0.76), (4, 0, 45), 1.00),
        ):
            tul = bpy.data.objects.new("Tulip", None); scene.collection.objects.link(tul)
            tul.parent = broot; tul.location = Vector(loc)
            tul.rotation_euler = tuple(math.radians(x) for x in tlt); tul.scale = (sc, sc, sc)
            for k in range(4):
                ang = k * (math.pi * 0.5)
                bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=0.16, location=(0, 0, 0))
                p = bpy.context.active_object; p.parent = tul
                p.scale = (0.85, 0.42, 1.65)
                p.location = Vector((0.08 * math.cos(ang), 0.08 * math.sin(ang), 0.22))
                p.rotation_euler = (math.radians(18) * math.sin(ang), -math.radians(18) * math.cos(ang), ang + math.pi * 0.5)
                p.data.materials.append(m_petal)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.06, location=(0, 0, 0.20))
            st = bpy.context.active_object; st.parent = tul; st.data.materials.append(m_stam)
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.042, depth=1.25, location=(0, 0, -0.58))
            sm = bpy.context.active_object; sm.parent = tul; sm.data.materials.append(m_stem)
        broot.parent = rig["root"]
        broot.location = Vector((-1.38 if side == "Right" else 1.38, 1.52, 3.12))
        broot.rotation_euler = (math.radians(16), math.radians(12 if side == "Right" else -12), math.radians(-10))

    # Full-screen dark-mode mobile chat screen beat ("bro · 7 messages · not read")!

    # --- YANDERE NATIVE 24fps SET & PROP UPGRADE (v2: ceilings, exact mask, tiny crimson bow, full 90s) ---
    if SET_NAME in ("yandere_closet", "yandere_bedroom"):
        def _ymat(n, rgba, rough=0.58, emit=0.0):
            m = bpy.data.materials.new(n); m.use_nodes = True
            bs = m.node_tree.nodes["Principled BSDF"]
            bs.inputs["Base Color"].default_value = (*rgba, 1.0)
            bs.inputs["Roughness"].default_value = rough
            if emit > 0:
                bs.inputs["Emission Color"].default_value = (*rgba, 1.0)
                bs.inputs["Emission Strength"].default_value = emit
            return m

        def _head_bounds(r):
            # Compute exact Head mesh center & half-sizes in Head joint local space (+Y is face front!).
            hm = r["parts"].get("Head")
            if hm is None:
                return Vector((0, 0, 0.5)), Vector((0.55, 0.55, 0.55))
            pts = [Vector(c) for c in hm.bound_box]
            mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
            mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
            return (mn + mx) * 0.5, (mx - mn) * 0.5

        scene.view_settings.view_transform = "Filmic"
        scene.view_settings.look = "Medium High Contrast"
        scene.view_settings.exposure = 0.28
        w = bpy.data.worlds.new("YW"); scene.world = w; w.use_nodes = True
        w.node_tree.nodes["Background"].inputs[0].default_value = (0.14, 0.09, 0.08, 1.0) if SET_NAME == "yandere_closet" else (0.24, 0.14, 0.20, 1.0)
        bpy.ops.object.light_add(type="AREA", location=(0, 9.2, 6.8))
        fl = bpy.context.active_object; fl.data.energy = 195.0; fl.data.size = 10.0
        fl.data.color = (1.0, 0.90, 0.84) if SET_NAME == "yandere_closet" else (1.0, 0.84, 0.92)
        fl.rotation_euler = (math.radians(74), 0, math.radians(180))

        # Floor + walls + REAL CEILING + crown molding!
        patch_slot("yc_wood", ap("yandere_wood_floor.png"), scale=0.14, rough=0.55)
        patch_slot("yb_wood", ap("yandere_wood_floor.png"), scale=0.14, rough=0.55)
        if SET_NAME == "yandere_closet":
            add_uv_plane("ycl_bg", ap("yandere_closet_sweaters.png"), (0, -4.5, 5.2), 14.0, 10.4, rough=0.62, emit=0.22)
            add_uv_plane("ycl_sl", ap("yandere_wood_floor.png"), (-7.0, 0.0, 5.2), 14.0, 10.4, rot_deg=(90, 0, 90))
            add_uv_plane("ycl_sr", ap("yandere_wood_floor.png"), (7.0, 0.0, 5.2), 14.0, 10.4, rot_deg=(90, 0, -90))
            # Solid warm dark walnut closet ceiling + front beam trim!
            m_ceil = _ymat("YClosetCeil", (0.24, 0.14, 0.09), 0.65)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 2.0, 9.8))
            cl = bpy.context.active_object; cl.scale = (22.0, 24.0, 0.4); cl.data.materials.append(m_ceil)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -4.3, 9.5))
            tr = bpy.context.active_object; tr.scale = (16.0, 0.5, 0.45); tr.data.materials.append(_ymat("YClosetTrim", (0.16, 0.09, 0.06), 0.60))
            # Top walnut shelf + BIG pink red-ribbon photo album!
            mw = _ymat("YSh", (0.30, 0.18, 0.11), 0.58)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -3.5, 5.9))
            sh = bpy.context.active_object; sh.scale = (11.5, 2.0, 0.28); sh.data.materials.append(mw)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.8, -3.2, 6.32), rotation=(0, 0, math.radians(-8)))
            alb = bpy.context.active_object; alb.scale = (2.1, 1.45, 0.45); alb.data.materials.append(_ymat("YAlbP", (0.94, 0.36, 0.52), 0.45))
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.8, -3.2, 6.32), rotation=(0, 0, math.radians(-8)))
            rib = bpy.context.active_object; rib.scale = (0.30, 1.54, 0.52); rib.data.materials.append(_ymat("YAlbR", (0.88, 0.10, 0.16), 0.30))
            # 3D hinged walnut closet doors + brass knobs
            mk = _ymat("YKnob", (0.90, 0.76, 0.38), 0.22)
            for sx, side_x in ((-1, -4.8), (1, 4.8)):
                piv = bpy.data.objects.new("YDoorPiv", None); scene.collection.objects.link(piv)
                piv.location = Vector((side_x, 0.8, 0.0))
                piv.rotation_euler = (0, 0, math.radians(sx * 54))
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
                dr = bpy.context.active_object; dr.scale = (2.8, 0.22, 9.8); dr.data.materials.append(mw); dr.parent = piv
                dr.location = Vector((-sx * 1.4, 0.0, 4.9))
                bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.18, location=(0, 0, 0))
                kn = bpy.context.active_object; kn.data.materials.append(mk); kn.parent = piv; kn.location = Vector((-sx * 2.35, 0.20, 4.2))
        else:
            add_uv_plane("ybd_bg", ap("yandere_pink_wallpaper.png"), (0, -4.5, 5.2), 18.0, 10.4, rough=0.65, emit=0.24)
            add_uv_plane("ybd_sl", ap("yandere_pink_wallpaper.png"), (-9.0, 0.0, 5.2), 16.0, 10.4, rot_deg=(90, 0, 90), emit=0.14)
            add_uv_plane("ybd_sr", ap("yandere_pink_wallpaper.png"), (9.0, 0.0, 5.2), 16.0, 10.4, rot_deg=(90, 0, -90), emit=0.14)
            # Solid cozy dusty-cream bedroom ceiling + warm walnut crown molding!
            m_bceil = _ymat("YBedCeil", (0.86, 0.72, 0.78), 0.78)
            m_mould = _ymat("YBedMould", (0.34, 0.22, 0.16), 0.62)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 2.0, 9.9))
            bcl = bpy.context.active_object; bcl.scale = (26.0, 28.0, 0.4); bcl.data.materials.append(m_bceil)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -4.3, 9.55))
            bm1 = bpy.context.active_object; bm1.scale = (20.0, 0.45, 0.40); bm1.data.materials.append(m_mould)
            # Warm recessed ceiling glow light panel
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=1.8, depth=0.14, location=(0.0, 0.5, 9.65))
            bpy.context.active_object.data.materials.append(_ymat("YBedLamp", (1.0, 0.94, 0.84), 0.3, emit=1.6))
            bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=4.0, depth=0.08, location=(0, 0.0, 0.04))
            bpy.context.active_object.data.materials.append(_ymat("YRug", (0.76, 0.60, 0.76), 0.90))
            # Mounted red-bow hidden camera + warm fairy lights
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(3.2, -4.0, 6.6))
            bpy.context.active_object.scale = (1.15, 0.38, 0.78); bpy.context.active_object.data.materials.append(_ymat("YCamW", (0.96, 0.94, 0.92), 0.45))
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.25, depth=0.22, location=(3.2, -3.78, 6.6), rotation=(math.radians(90), 0, 0))
            bpy.context.active_object.data.materials.append(_ymat("YCamB", (0.04, 0.04, 0.06), 0.25))
            for sx in (-1, 1):
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=(3.2 + sx * 0.48, -3.90, 7.08), rotation=(0, math.radians(sx * 18), 0))
                bpy.context.active_object.scale = (0.62, 0.16, 0.38); bpy.context.active_object.data.materials.append(_ymat(f"YCamBow{sx}", (0.82, 0.10, 0.14), 0.40))
            for fx in (-5.0, -3.2, -1.4, 0.4, 2.2, 4.0):
                bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.14, location=(fx, -4.2, 7.6))
                bpy.context.active_object.data.materials.append(_ymat(f"YFr{fx}", (1.0, 0.92, 0.72), 0.2, emit=4.0))

        # Character accessories using EXACT Head mesh bounds (+Y is front face!)
        for aname, r in rigs.items():
            par = r["joints"]["Head"] if "Head" in r["joints"] else r["root"]
            hc, hs = _head_bounds(r)
            if aname == "rose":
                # Pink headphones resting cleanly on ears
                m_hp = _ymat("YHp", (0.98, 0.56, 0.74), 0.30)
                for sx in (-1, 1):
                    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.34, depth=0.18, location=(0, 0, 0), rotation=(0, math.radians(90), 0))
                    ec = bpy.context.active_object; ec.data.materials.append(m_hp); ec.parent = par
                    ec.location = Vector((hc.x + sx * (hs.x + 0.12), hc.y, hc.z - hs.z * 0.05))
                # Tiny cute crimson-red 2-loop bow tucked neatly HIGH on her hair (far above eyes!)
                m_bow = _ymat("YBowCrim", (0.76, 0.05, 0.09), 0.38)
                bow_root = bpy.data.objects.new("YRoseBow", None); scene.collection.objects.link(bow_root)
                bow_root.parent = par
                bow_root.location = Vector((hc.x - hs.x * 0.48, hc.y + hs.y * 0.72, hc.z + hs.z * 0.98))
                bow_root.rotation_euler = (0, math.radians(-18), 0)
                bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.06, location=(0, 0, 0))
                bk = bpy.context.active_object; bk.data.materials.append(m_bow); bk.parent = bow_root
                for sx in (-1, 1):
                    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.095, location=(sx * 0.11, 0, 0))
                    lp = bpy.context.active_object; lp.scale = (1.15, 0.45, 0.65); lp.data.materials.append(m_bow); lp.parent = bow_root
            elif aname in ("cop1", "cop2"):
                m_cap = _ymat("YCap", (0.08, 0.13, 0.24), 0.55)
                bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=hs.x * 1.25, depth=0.42, location=(0, 0, 0))
                cp = bpy.context.active_object; cp.data.materials.append(m_cap); cp.parent = par
                cp.location = Vector((hc.x, hc.y, hc.z + hs.z + 0.14))
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
                br = bpy.context.active_object; br.scale = (hs.x * 1.9, 0.52, 0.09); br.data.materials.append(m_cap); br.parent = par
                br.location = Vector((hc.x, hc.y + hs.y + 0.12, hc.z + hs.z - 0.02))

        # In-hand pink "Wife" phone (Beat 7) & Polaroids (Beats 3, 10, 11, 12, 15)
        if seg_idx in (7,) and "aven" in rigs:
            attach_phone_to_rig(rigs["aven"], ap("yandere_phone_wife.png"), side="Left")
        elif seg_idx in (3, 10, 11, 12, 15) and "rose" in rigs:
            attach_phone_to_rig(rigs["rose"], ap("yandere_polaroids.png"), side="Left")
        elif seg_idx == 3 and "stalker" in rigs:
            attach_phone_to_rig(rigs["stalker"], ap("yandere_polaroids.png"), side="Left")
        print("TSUMAZI_V2: Upgraded native 24fps", SET_NAME)
        return

    if SET_NAME == "phone_texts":
        w = bpy.data.worlds.new("DarkVoid"); scene.world = w; w.use_nodes = True
        w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.02, 0.04, 1.0)
        for rig in rigs.values():
            for o in rig["collection"].objects:
                o.hide_render = True
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 4.5))
        pb = bpy.context.active_object; pb.scale = (5.3, 0.35, 9.2)
        m_pb = bpy.data.materials.new("PB"); m_pb.use_nodes = True
        m_pb.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.06, 0.06, 0.09, 1.0)
        pb.data.materials.append(m_pb)
        add_uv_plane("PScrPlane", os.path.join(prop_dir, "phone_texts.png"), (0.0, 0.22, 4.5), 4.85, 8.6, rough=0.25, emit=1.25)
        scene.camera.location = Vector((0.0, 14.2, 4.5))
        scene.camera.rotation_euler = (Vector((0.0, 0.0, 4.5)) - scene.camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.camera.data.lens = 36
        def _lock_pt_cam(scn, *_):
            scn.camera.location = Vector((0.0, 14.2, 4.5))
            scn.camera.rotation_euler = (Vector((0.0, 0.0, 4.5)) - scn.camera.location).to_track_quat("-Z", "Y").to_euler()
            scn.camera.data.lens = 36
        bpy.app.handlers.frame_change_post.append(_lock_pt_cam)
        print("TSUMAZI_V2: Configured full-screen phone_texts chat beat!")
        return

    # Pure-black silhouette shadow attacker if present in scene!
    if "shadow" in rigs:
        m_sh = bpy.data.materials.new("ShadowBlack"); m_sh.use_nodes = True
        bs = m_sh.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value = (0.015, 0.015, 0.025, 1.0)
        bs.inputs["Roughness"].default_value = 0.88
        if "Specular IOR Level" in bs.inputs:
            bs.inputs["Specular IOR Level"].default_value = 0.05
        for o in rigs["shadow"]["collection"].objects:
            if o.type == "MESH":
                o.data.materials.clear()
                o.data.materials.append(m_sh)
        print("TSUMAZI_V2: Tinted shadow attacker pure silhouette black!")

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


    def build_surrounding_town(mode="school"):
        m_wall = make_box_tex("tw_wall", ap("town_house_wall.png"), scale=0.14, rough=0.80, bump=0.05)
        m_roof = make_box_tex("tw_roof", ap("town_roof_tiles.png"), scale=0.22, rough=0.65, bump=0.08)
        m_road = make_box_tex("tw_road", ap("town_road_asphalt.png"), scale=0.12, rough=0.88, bump=0.04)

        def add_townhouse(name, x, y, w=12.0, d=9.0, h=11.0, yaw=0.0):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, h * 0.5), rotation=(0, 0, math.radians(yaw)))
            b = bpy.context.active_object; b.name = name; b.scale = (w, d, h); b.data.materials.append(m_wall)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, h + 1.4), rotation=(0, 0, math.radians(yaw)))
            rf = bpy.context.active_object; rf.name = name + "_roof"; rf.scale = (w + 1.2, d + 1.2, 2.8); rf.data.materials.append(m_roof)

        def add_vending(name, x, y, yaw=0.0):
            if not os.path.exists(ap("vending_machine.png")):
                return
            root = bpy.data.objects.new(name, None); scene.collection.objects.link(root)
            mv = bpy.data.materials.new(name + "_m"); mv.use_nodes = True
            mv.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.86, 0.90, 0.87, 1.0)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 2.1))
            vb = bpy.context.active_object; vb.scale = (2.1, 1.3, 4.2); vb.data.materials.append(mv); vb.parent = root
            bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 0.67, 2.1), rotation=(math.radians(90), 0, math.radians(180)))
            vf = bpy.context.active_object; vf.scale = (2.05, 4.1, 1.0)
            vf.data.materials.append(make_uv_tex(name + "_f", ap("vending_machine.png"), rough=0.35, emit=0.18))
            vf.parent = root
            root.location = Vector((x, y, 0.0))
            root.rotation_euler = (0, 0, math.radians(yaw))

        def add_fence(name, x, y, length=12.0, h=3.2, yaw=0.0):
            if not os.path.exists(ap("town_fence_wall.png")):
                return
            add_uv_plane(name, ap("town_fence_wall.png"), (x, y, h * 0.5), length, h, rot_deg=(90, 0, 180 + yaw), rough=0.78)

        if mode == "school":
            add_townhouse("tw_l1", -24.0, -16.0, 13.0, 10.0, 12.0, 0)
            add_townhouse("tw_r1", 24.0, -16.0, 13.0, 10.0, 12.0, 0)
            add_townhouse("tw_l2", -34.0, -6.0, 11.0, 11.0, 10.5, 90)
            add_townhouse("tw_r2", 34.0, -6.0, 11.0, 11.0, 10.5, -90)
            add_fence("tw_fl", -17.5, -9.2, 11.0, 3.0, 0)
            add_fence("tw_fr", 17.5, -9.2, 11.0, 3.0, 0)
            add_vending("tw_vm_sch", 13.2, -8.8, -8)
        elif mode == "street":
            if os.path.exists(ap("town_shop_fronts.png")):
                add_uv_plane("tw_shops_l", ap("town_shop_fronts.png"), (-16.5, -8.4, 5.2), 18.0, 10.4, rot_deg=(90, 0, 180), rough=0.68, emit=0.12)
                add_uv_plane("tw_shops_r", ap("town_shop_fronts.png"), (16.5, -8.4, 5.2), 18.0, 10.4, rot_deg=(90, 0, 180), rough=0.68, emit=0.12)
            add_townhouse("tw_st_l", -16.5, -13.5, 18.0, 10.0, 11.2, 0)
            add_townhouse("tw_st_r", 16.5, -13.5, 18.0, 10.0, 11.2, 0)
            add_townhouse("tw_st_far", 0.0, -28.0, 42.0, 12.0, 14.0, 0)
            add_vending("tw_vm_st", 8.8, -7.2, -10)
            bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 10.0, 0.02))
            rd = bpy.context.active_object; rd.scale = (80.0, 10.0, 1.0); rd.data.materials.append(m_road)
        elif mode == "station":
            add_townhouse("tw_ss_l", -26.0, -24.0, 16.0, 12.0, 12.0, 0)
            add_townhouse("tw_ss_r", 26.0, -22.0, 16.0, 12.0, 13.0, 0)

    if SET_NAME == "shirahana_school":
        build_surrounding_town("school")
        for o in list(bpy.data.objects):
            if "sh_sakura_trees" in o.name or o.type == "FONT":
                bpy.data.objects.remove(o, do_unlink=True)
        patch_slot("sh_cream", ap("tex_shirahana_wall.png"), scale=0.14, rough=0.80, bump=0.06, tint=(1.0, 0.98, 0.92))
        patch_slot("sh_court", ap("tex_courtyard_ground.png"), scale=0.09, rough=0.78, bump=0.07, tint=(1.0, 0.98, 0.94))
        tint_slot("sh_sage", (0.28, 0.44, 0.33), rough=0.58)
        tint_slot("sh_sage_l", (0.48, 0.64, 0.50), rough=0.58)
        tint_slot("sh_trim", (0.98, 0.97, 0.95), rough=0.45)
        tint_slot("sh_hedge", (0.34, 0.58, 0.28), rough=0.80)
        add_uv_plane("sh_sign_board", ap("sign_shirahana.png"), (0.0, -9.78, 8.1), 11.2, 1.38, rough=0.48, emit=0.14)
        add_uv_plane("sh_doors_tex",  ap("tex_school_doors.png"), (0.0, -15.56, 3.25), 12.2, 6.2, rough=0.22, emit=0.16)
        add_uv_plane("sh_win_tex",    ap("tex_school_window.png"), (0.0, -15.56, 14.3), 9.4, 5.4, rough=0.18, emit=0.18)
        add_clock("sh_round_clock", ap("tex_clock_face.png"), (0.0, -15.50, 20.1), radius=2.38, depth=0.35, rim_rgb=(0.28, 0.44, 0.33))
        import_glb(ap("sakura_mystical.glb"), 13.5, (-10.6, -4.8, 0.0), 15)
        import_glb(ap("sakura_mystical.glb"), 13.5, (10.6, -4.8, 0.0), -25)

        # Beat 0: Ren holds mobile showing Rose's AI photo!

        # Locker note beat: Aven holds crisp readable locker_note.png & gently leans head down to read!
        if seg_idx in (0, 1, 13) and "aven" in rigs:
            attach_phone_to_rig(rigs["aven"], ap("locker_note.png"), side="Left")
            def _lean_read(scn, *_):
                if "Head" in rigs["aven"]["joints"]:
                    rigs["aven"]["joints"]["Head"].rotation_euler.x = math.radians(-14.0)
                if "Torso" in rigs["aven"]["joints"]:
                    rigs["aven"]["joints"]["Torso"].rotation_euler.x = math.radians(6.0)
            bpy.app.handlers.frame_change_post.append(_lean_read)

        if seg_idx == 0 and "ren" in rigs:
            attach_phone_to_rig(rigs["ren"], ap("phone_photo_rose_ai.png"), side="Left")

        # Beat 2: Smooth cinematic KISS animation (both walk in close, turn face-to-face, gently lean in!)
        if seg_idx == 2 and "kuro" in rigs and "hana" in rigs:
            fs, fe = scene.frame_start, max(scene.frame_start + 1, scene.frame_end)
            def _kiss_anim(scn, *_):
                u = (scn.frame_current - fs) / float(fe - fs)
                t = max(0.0, min(1.0, (u - 0.10) / 0.58))
                e = t * t * (3.0 - 2.0 * t)
                rk = rigs["kuro"]["root"]
                rh = rigs["hana"]["root"]
                # Smoothly slide together facing each other cleanly without clipping heads
                rk.location.x = -2.2 + 1.32 * e
                rk.location.y = 0.0
                rk.rotation_euler.z = math.radians(-12 - 66 * e)
                rh.location.x = 2.2 - 1.32 * e
                rh.location.y = 0.0
                rh.rotation_euler.z = math.radians(12 + 66 * e)
                # Gentle affectionate head/torso lean toward each other at the kiss peak
                if "Torso" in rigs["kuro"]["joints"]:
                    rigs["kuro"]["joints"]["Torso"].rotation_euler.x = math.radians(10 * e)
                if "Torso" in rigs["hana"]["joints"]:
                    rigs["hana"]["joints"]["Torso"].rotation_euler.x = math.radians(10 * e)
                if "Head" in rigs["kuro"]["joints"]:
                    rigs["kuro"]["joints"]["Head"].rotation_euler.z = math.radians(8 * e)
                if "Head" in rigs["hana"]["joints"]:
                    rigs["hana"]["joints"]["Head"].rotation_euler.z = math.radians(-8 * e)
            bpy.app.handlers.frame_change_post.append(_kiss_anim)
            print("TSUMAZI_V2: Registered smooth kissing animation handler for SEG 2!")

    elif SET_NAME == "suzukaze_street":
        build_surrounding_town("street")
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
        # Attach sculpted multi-petal white tulip bouquet in hand!
        if seg_idx == 1 and "kuro" in rigs:
            attach_tulips_to_rig(rigs["kuro"], side="Right")
        elif seg_idx == 3 and "kuro" in rigs:
            attach_phone_to_rig(rigs["kuro"], os.path.join(prop_dir, "phone_texts.png"), side="Left")
        elif "hana" in rigs:
            attach_tulips_to_rig(rigs["hana"], side="Right")

    elif SET_NAME == "sunset_station":
        build_surrounding_town("station")
        for o in list(bpy.data.objects):
            if o.type == "FONT":
                bpy.data.objects.remove(o, do_unlink=True)
        patch_slot("ss_plat", ap("tex_station_tiles.png"), scale=0.22, rough=0.78, bump=0.06)
        patch_slot("ss_yel",  ap("tex_yellow_tactile.png"), scale=0.55, rough=0.62, bump=0.14)
        tint_slot("ss_sage", (0.29, 0.48, 0.38), rough=0.52)
        add_uv_plane("ss_roof_corr", ap("tex_corrugated_roof.png"), (0.5, -2.0, 8.92), 12.8, 21.8, rot_deg=(180, 0, 0), rough=0.60)
        add_clock("ss_round_clock", ap("tex_clock_face.png"), (-1.4, -6.55, 7.6), radius=1.08, depth=0.26, rim_rgb=(0.24, 0.38, 0.30))
        add_uv_plane("ss_track1_sign", ap("sign_track1.png"), (2.0, -6.55, 7.65), 3.9, 1.0, rough=0.40, emit=0.45)

        # Climax beat (shadow attacker pushes Rose onto tracks as the metro train rushes in!)
        if "shadow" in rigs and "hana" in rigs:
            t_root = bpy.data.objects.new("MetroTrainAnim", None); scene.collection.objects.link(t_root)
            m_tw = bpy.data.materials.new("MTW"); m_tw.use_nodes = True; m_tw.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.94, 0.94, 0.96, 1.0)
            m_ts = bpy.data.materials.new("MTS"); m_ts.use_nodes = True; m_ts.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.28, 0.50, 0.38, 1.0)
            m_hl = bpy.data.materials.new("MTHL"); m_hl.use_nodes = True
            em = m_hl.node_tree.nodes["Principled BSDF"]
            em.inputs["Emission Color"].default_value = (1.0, 0.94, 0.72, 1.0)
            em.inputs["Emission Strength"].default_value = 6.0
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 2.5)); tb = bpy.context.active_object; tb.scale = (5.0, 22.0, 5.2); tb.data.materials.append(m_tw); tb.parent = t_root
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 2.0)); ts = bpy.context.active_object; ts.scale = (5.12, 22.1, 0.7); ts.data.materials.append(m_ts); ts.parent = t_root
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 11.05, 1.6)); hl = bpy.context.active_object; hl.scale = (3.4, 0.15, 0.75); hl.data.materials.append(m_hl); hl.parent = t_root
            t_root.location = Vector((-9.8, -32.0, 0.0))

            fs, fe = scene.frame_start, max(scene.frame_start + 1, scene.frame_end)
            def _push_climax(scn, *_):
                u = max(0.0, min(1.0, (scn.frame_current - fs) / float(fe - fs)))
                e = u * u * (3.0 - 2.0 * u)
                # Shadow lunges forward and pushes Rose toward the tracks!
                rsh = rigs["shadow"]["root"]
                rh = rigs["hana"]["root"]
                rsh.location.x = 0.2 - 2.2 * min(1.0, u * 1.6)
                push_t = max(0.0, min(1.0, (u - 0.30) / 0.55))
                pe = push_t * push_t
                rh.location.x = -2.2 - 5.2 * pe
                rh.location.z = max(-0.8, -0.8 * pe)
                rh.rotation_euler.y = math.radians(-58 * pe)
                # Metro train rushes straight through the tracks!
                t_root.location.y = -34.0 + 36.0 * e
            bpy.app.handlers.frame_change_post.append(_push_climax)
            print("TSUMAZI_V2: Registered metro train & shadow push climax handler!")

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
    print("Patched blender_render.py with TSUMAZI_V2_MULTITEX_PATCH v3!")
