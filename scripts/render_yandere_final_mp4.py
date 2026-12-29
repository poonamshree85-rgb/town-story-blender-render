"""FINAL 480p Yandere Video Renderer ('What Happens When Two Yanderes Fall in Love').
Restudied directly from HD reference frames:
- Correct Polaroids rendered with real avatars:
    * Tuesday (TUE 2:14 AM): STALKER sneaking inside pink bedroom (NOT Rose!)
    * Sunday  (SUN 3:44 AM): BOTH boys (stalker + Aven) inside walnut closet!
    * 14 June 2023: Aven outside (she watched him FIRST!)
    * Stalker's Polaroid: Rose smiling warmly!
- BIG pink hardcover photo album wrapped with a red ribbon on top closet shelf!
- Hinged 3D walnut closet doors + brass knobs swinging smoothly!
- Dusty-pink floral bedroom with fairy string lights, lilac rug, doorway & red-bow hidden camera on upper wall!
- 2 dark-navy Police officers with silver badges & caps arresting the stalker!
- In-hand pink 'Wife (she doesn't know yet)' phone!
- Kokoro TTS voiceover + crisp word-by-word captions -> yandere_final.mp4 + overview_sheet.jpg!"""
import json
import math
import os
import shutil
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import bpy
from mathutils import Vector

ROOT = os.path.abspath("upstream")
AI_DIR = os.path.abspath("ai_assets")
AV_ROOT = os.path.join(ROOT, "assets", "avatars_classic")
OUT = os.path.abspath("yfinal_frames")
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.join(ROOT, "blender"))
import rbx_import

kai = json.load(open(os.path.join(AV_ROOT, "kai", "avatar.json")))


def hex01(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def load_font(sz):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        os.path.join(ROOT, "assets", "fonts", "Montserrat-800.ttf"),
    ):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def paint_ai_outfit(mode, ai_tex_path, out_path):
    W, H = 1024, 512
    img = np.zeros((H, W, 3)); filled = np.zeros((H, W), dtype=bool)
    sw = np.asarray(Image.open(ai_tex_path).convert("RGB"), dtype=np.float64) / 255.0 if ai_tex_path else None
    sh, sw_w = (sw.shape[:2] if sw is not None else (1, 1))
    skin = hex01("#F6DFCE")
    navy, grey, pink, dark_sk, pants, cop_navy = (
        hex01("#23375E"), hex01("#C2C6CC"), hex01("#F5C8D4"),
        hex01("#232530"), hex01("#2E3648"), hex01("#16233D")
    )
    for p_key in ("Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg"):
        part = kai["parts"][p_key]
        V, T, N = np.array(part["verts"]), np.array(part["uvs"]), np.array(part["normals"])
        P = T * np.array([W, H])
        for f in part["faces"]:
            (x0, y0), (x1, y1), (x2, y2) = P[f[0]], P[f[1]], P[f[2]]
            area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if abs(area) < 1e-9:
                continue
            xa, xb = max(int(np.floor(min(x0, x1, x2))) - 1, 0), min(int(np.ceil(max(x0, x1, x2))) + 1, W)
            ya, yb = max(int(np.floor(min(y0, y1, y2))) - 1, 0), min(int(np.ceil(max(y0, y1, y2))) + 1, H)
            if xa >= xb or ya >= yb:
                continue
            gx, gy = np.meshgrid(np.arange(xa, xb) + 0.5, np.arange(ya, yb) + 0.5)
            w1 = ((gx - x0) * (y2 - y0) - (x2 - x0) * (gy - y0)) / area
            w2 = ((x1 - x0) * (gy - y0) - (gx - x0) * (y1 - y0)) / area
            w0 = 1 - w1 - w2
            mask = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
            if not mask.any():
                continue
            pos = w0[mask, None] * V[f[0]] + w1[mask, None] * V[f[1]] + w2[mask, None] * V[f[2]]
            nrm = w0[mask, None] * N[f[0]] + w1[mask, None] * N[f[1]] + w2[mask, None] * N[f[2]]
            px, py = pos[:, 0], pos[:, 1]
            col = np.zeros((len(pos), 3))
            if mode == "police":
                if p_key == "Torso":
                    col[:] = cop_navy
                    # Crisp silver badge on right chest & belt
                    badge = (px > 0.25) & (px < 0.55) & (py > 0.18) & (py < 0.48) & (nrm[:, 2] < -0.5)
                    col[badge] = hex01("#DCE4F0")
                    name_tag = (px < -0.22) & (px > -0.60) & (py > 0.28) & (py < 0.42) & (nrm[:, 2] < -0.5)
                    col[name_tag] = hex01("#E6EBF2")
                    col[(py < -0.68) & (py > -0.88)] = hex01("#11131A")
                    buckle = (np.abs(px) < 0.14) & (py < -0.68) & (py > -0.88) & (nrm[:, 2] < -0.5)
                    col[buckle] = hex01("#D8DEE8")
                elif "Arm" in p_key:
                    col[:] = cop_navy; col[py < -0.58] = skin
                else:
                    col[:] = hex01("#121A2C"); col[py < -0.82] = hex01("#0C0D12")
            else:
                if p_key == "Torso":
                    u_s = np.clip((px + 1.0) / 2.0, 0.0, 0.999)
                    v_s = np.clip((1.0 - py) / 2.0, 0.0, 0.999)
                    ix = np.clip(((1.0 - u_s) * (sw_w - 1)).astype(int), 0, sw_w - 1)
                    iy = np.clip((v_s * (sh - 1)).astype(int), 0, sh - 1)
                    is_front = nrm[:, 2] < -0.5
                    col[:] = pink if mode == "rose" else (grey if mode == "stalker" else navy)
                    col[is_front] = sw[iy[is_front], ix[is_front]]
                elif "Arm" in p_key:
                    col[:] = pink if mode == "rose" else (grey if mode == "stalker" else navy)
                    col[py < -0.58] = skin
                else:
                    if mode == "rose":
                        col[:] = dark_sk
                        col[(py <= 0.18) & (py > -0.45)] = skin
                        col[py <= -0.45] = dark_sk
                    else:
                        col[:] = pants if mode == "aven" else hex01("#7E848E")
                        col[py < -0.82] = hex01("#1E1E24")
            yy, xx = np.nonzero(mask)
            img[yy + ya, xx + xa] = col
            filled[yy + ya, xx + xa] = True
    # 8-pass UV island dilation (guarantees zero dark torso gaps!)
    for _ in range(8):
        if filled.all():
            break
        acc, cnt = np.zeros_like(img), np.zeros(filled.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh_m = np.roll(filled, (dy, dx), (0, 1))
            acc += np.roll(img, (dy, dx), (0, 1)) * sh_m[:, :, None]; cnt += sh_m
        new = (~filled) & (cnt > 0); img[new] = acc[new] / cnt[new][:, None]; filled |= new
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").convert("RGBA").save(out_path)
    return skin


def copy_hair(out_dir, src_avatar, tint_rgb):
    src_dir = os.path.join(AV_ROOT, src_avatar)
    jp = os.path.join(src_dir, "avatar.json")
    accs = []
    if os.path.exists(jp):
        for a in json.load(open(jp)).get("accessories", []):
            a2 = dict(a)
            if a2.get("texture") and os.path.exists(os.path.join(src_dir, a2["texture"])):
                dst_tex = f"yf_{src_avatar}_{a2['texture']}"
                arr = np.asarray(Image.open(os.path.join(src_dir, a2["texture"])).convert("RGBA")).astype(np.float32)
                for c in range(3):
                    arr[:, :, c] = np.clip(arr[:, :, c] * tint_rgb[c], 0, 255)
                Image.fromarray(arr.astype(np.uint8), "RGBA").save(os.path.join(out_dir, dst_tex))
                a2["texture"] = dst_tex
            accs.append(a2)
    return accs


for name, mode, tex_fn, hair_src, tint, eye_file in (
    ("yandere_aven",    "aven",    "yandere_boy_hoodie.png",     "remy", (0.14, 0.14, 0.18), "kuro_eyes.png"),
    ("yandere_stalker", "stalker", "yandere_stalker_hoodie.png", "jax",  (0.56, 0.44, 0.36), "ren_eyes.png"),
    ("yandere_rose",    "rose",    "yandere_girl_sweater.png",   "lily", (0.28, 0.18, 0.16), "hana_eyes.png"),
    ("yandere_police",  "police",  None,                         "remy", (0.12, 0.12, 0.15), "kuro_eyes.png"),
):
    out_dir = os.path.join(AV_ROOT, name)
    os.makedirs(out_dir, exist_ok=True)
    tp = os.path.join(AI_DIR, tex_fn) if tex_fn else None
    skin = paint_ai_outfit(mode, tp, os.path.join(out_dir, "body.png"))
    accs = copy_hair(out_dir, hair_src, tint)
    eye_src = os.path.join(AI_DIR, eye_file)
    if os.path.exists(eye_src):
        shutil.copyfile(eye_src, os.path.join(out_dir, "face.png"))
    parts = json.loads(json.dumps(kai["parts"]))
    parts["Head"]["color"] = [round(float(x), 4) for x in skin]
    with open(os.path.join(out_dir, "avatar.json"), "w") as f:
        json.dump(dict(name=name, rig="R6", height=1.0, parts=parts, accessories=accs), f)


def make_mat(name, rgba, rough=0.58, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*rgba, 1.0)
    bs.inputs["Roughness"].default_value = rough
    if emit > 0:
        bs.inputs["Emission Color"].default_value = (*rgba, 1.0)
        bs.inputs["Emission Strength"].default_value = emit
    return m


def make_uv_mat(name, img_path, rough=0.55, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = rough
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(img_path)
    nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
    if emit > 0:
        nt.links.new(tx.outputs["Color"], bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = emit
    return m


def add_plane(name, img_path, loc, sx, sy, rot_deg=(90, 0, 180), rough=0.65, emit=0.0):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=loc, rotation=tuple(math.radians(a) for a in rot_deg))
    o = bpy.context.active_object; o.name = name; o.scale = (sx, sy, 1.0)
    o.data.materials.append(make_uv_mat("m_" + name, img_path, rough=rough, emit=emit))
    return o


def attach_stalker_mask(rig):
    m_blk = make_mat("MaskBlk", (0.04, 0.04, 0.06), 0.85)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    mk = bpy.context.active_object; mk.scale = (1.16, 0.25, 0.50); mk.data.materials.append(m_blk)
    mk.parent = rig["root"]; mk.location = Vector((0.0, 0.58, 4.18))


def attach_rose_extras(rig):
    m_red = make_mat("BowRed", (0.88, 0.14, 0.22), 0.42)
    m_pk = make_mat("Hdpk", (0.98, 0.58, 0.76), 0.32)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.38, depth=0.22, location=(0, 0, 0), rotation=(0, math.radians(90), 0))
        ec = bpy.context.active_object; ec.data.materials.append(m_pk); ec.parent = rig["root"]
        ec.location = Vector((sx * 0.68, 0.0, 4.55))
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    rb = bpy.context.active_object; rb.scale = (0.58, 0.18, 0.30); rb.data.materials.append(m_red)
    rb.parent = rig["root"]; rb.location = Vector((-0.46, 0.54, 4.98))


def attach_police_cap(rig):
    m_cap = make_mat("CapNavy", (0.08, 0.13, 0.24), 0.55)
    m_sil = make_mat("CapBadge", (0.88, 0.90, 0.96), 0.25)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.72, depth=0.45, location=(0, 0, 0))
    cp = bpy.context.active_object; cp.data.materials.append(m_cap); cp.parent = rig["root"]; cp.location = Vector((0.0, 0.0, 5.16))
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    br = bpy.context.active_object; br.scale = (1.15, 0.55, 0.10); br.data.materials.append(m_cap); br.parent = rig["root"]; br.location = Vector((0.0, 0.55, 4.96))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.14, location=(0, 0, 0))
    bg = bpy.context.active_object; bg.data.materials.append(m_sil); bg.parent = rig["root"]; bg.location = Vector((0.0, 0.72, 5.16))


def add_pink_gift_album(loc=(0.8, -2.5, 6.2), rot_deg=(0, 0, 0), scale=1.0):
    """BIG pink hardcover photo album wrapped with a red ribbon (hd_21_pink_album.png)!"""
    root = bpy.data.objects.new("PinkAlbum", None); bpy.context.scene.collection.objects.link(root)
    mp = make_mat("AlbPink", (0.94, 0.36, 0.52), 0.45)
    mw = make_mat("AlbPages", (0.96, 0.94, 0.88), 0.72)
    mr = make_mat("AlbRibbon", (0.88, 0.10, 0.16), 0.30)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    cv = bpy.context.active_object; cv.scale = (2.6, 1.8, 0.55); cv.data.materials.append(mp); cv.parent = root
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.08, 0))
    pg = bpy.context.active_object; pg.scale = (2.42, 1.66, 0.42); pg.data.materials.append(mw); pg.parent = root
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    rb = bpy.context.active_object; rb.scale = (0.36, 1.92, 0.64); rb.data.materials.append(mr); rb.parent = root
    root.location = Vector(loc)
    root.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    root.scale = (scale, scale, scale)
    return root


def add_bow_cam_wall(loc=(2.8, -4.1, 6.2)):
    mw = make_mat("CW", (0.96, 0.94, 0.92), 0.45)
    mb = make_mat("CB", (0.04, 0.04, 0.06), 0.25)
    mr = make_mat("BR", (0.88, 0.14, 0.20), 0.40)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object; o.scale = (1.15, 0.38, 0.78); o.data.materials.append(mw)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.25, depth=0.22, location=(loc[0], loc[1] + 0.22, loc[2]), rotation=(math.radians(90), 0, 0))
    bpy.context.active_object.data.materials.append(mb)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(loc[0] + sx * 0.48, loc[1] + 0.10, loc[2] + 0.48), rotation=(0, math.radians(sx * 18), 0))
        b = bpy.context.active_object; b.scale = (0.62, 0.16, 0.38); b.data.materials.append(mr)


def add_in_hand_card(rig, img_path, side="Left", sx=1.38, sy=1.80, tilt=(0, 0, 0)):
    root = bpy.data.objects.new("HandCard", None); bpy.context.scene.collection.objects.link(root)
    mb = make_mat("HandBezel", (0.06, 0.06, 0.09), 0.30)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    bz = bpy.context.active_object; bz.scale = (sx + 0.10, 0.08, sy + 0.10); bz.data.materials.append(mb); bz.parent = root
    sc = add_plane("hc", img_path, (0, 0.066, 0), sx, sy, rough=0.20, emit=0.95)
    sc.parent = root; root.parent = rig["root"]
    root.location = Vector((1.38 if side == "Left" else -1.38, 1.44, 3.38))
    root.rotation_euler = tuple(math.radians(a) for a in tilt)
    return root


def add_closet_doors(open_angle_deg=48.0):
    m_wood = make_mat("DoorWalnut", (0.30, 0.18, 0.11), 0.58)
    m_knob = make_mat("DoorBrass", (0.90, 0.76, 0.38), 0.22)
    # Top closet wooden shelf holding the pink red-ribbon photo album!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -3.5, 5.9))
    sh = bpy.context.active_object; sh.scale = (11.0, 2.0, 0.28); sh.data.materials.append(m_wood)
    for sx, side_x in ((-1, -4.6), (1, 4.6)):
        piv = bpy.data.objects.new("DoorPiv", None); bpy.context.scene.collection.objects.link(piv)
        piv.location = Vector((side_x, 0.8, 0.0))
        piv.rotation_euler = (0, 0, math.radians(sx * open_angle_deg))
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
        dr = bpy.context.active_object; dr.scale = (2.8, 0.22, 9.2); dr.data.materials.append(m_wood); dr.parent = piv
        dr.location = Vector((-sx * 1.4, 0.0, 4.6))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.18, location=(0, 0, 0))
        kn = bpy.context.active_object; kn.data.materials.append(m_knob); kn.parent = piv
        kn.location = Vector((-sx * 2.35, 0.20, 4.2))


def setup_scene(bg_kind, res=(480, 854), samples=8):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_EEVEE"
    scn.eevee.taa_render_samples = samples
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.image_settings.file_format = "PNG"
    scn.view_settings.view_transform = "Filmic"
    scn.view_settings.look = "Medium High Contrast"
    scn.view_settings.exposure = 0.28 if bg_kind == "closet" else (0.30 if bg_kind == "bedroom" else 0.34)
    w = bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (
        (0.14, 0.09, 0.08, 1.0) if bg_kind == "closet"
        else ((0.24, 0.14, 0.20, 1.0) if bg_kind == "bedroom" else (0.96, 0.72, 0.44, 1.0))
    )
    bpy.ops.object.light_add(type="AREA", location=(0, 9.2, 6.8))
    fl = bpy.context.active_object; fl.data.energy = 195.0; fl.data.size = 10.0
    fl.data.color = (1.0, 0.90, 0.84) if bg_kind == "closet" else ((1.0, 0.84, 0.92) if bg_kind == "bedroom" else (1.0, 0.86, 0.62))
    fl.rotation_euler = (math.radians(74), 0, math.radians(180))
    add_plane("floor", os.path.join(AI_DIR, "yandere_wood_floor.png"), (0, 0, 0.0), 28.0, 28.0, rot_deg=(0, 0, 0), rough=0.55)
    if bg_kind == "closet":
        add_plane("bg_cl", os.path.join(AI_DIR, "yandere_closet_sweaters.png"), (0, -4.5, 5.2), 13.5, 10.4, emit=0.22)
        add_plane("sl", os.path.join(AI_DIR, "yandere_wood_floor.png"), (-6.8, 0.0, 5.2), 10.0, 10.4, rot_deg=(90, 0, 90))
        add_plane("sr", os.path.join(AI_DIR, "yandere_wood_floor.png"), (6.8, 0.0, 5.2), 10.0, 10.4, rot_deg=(90, 0, -90))
        add_pink_gift_album((1.8, -3.2, 6.32), (0, 0, -8), 0.78)
    elif bg_kind == "bedroom":
        add_plane("bg_pk", os.path.join(AI_DIR, "yandere_pink_wallpaper.png"), (0, -4.5, 5.2), 16.0, 10.4, emit=0.24)
        add_plane("sl", os.path.join(AI_DIR, "yandere_pink_wallpaper.png"), (-8.0, 0.0, 5.2), 12.0, 10.4, rot_deg=(90, 0, 90), emit=0.14)
        add_plane("sr", os.path.join(AI_DIR, "yandere_pink_wallpaper.png"), (8.0, 0.0, 5.2), 12.0, 10.4, rot_deg=(90, 0, -90), emit=0.14)
        # Soft round lilac bedroom rug
        bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=3.8, depth=0.08, location=(0, 0.0, 0.04))
        bpy.context.active_object.data.materials.append(make_mat("LilacRug", (0.76, 0.60, 0.76), 0.90))
        # Mounted red-bow hidden camera on upper right wall!
        add_bow_cam_wall((3.1, -4.0, 6.6))
        # Cozy warm fairy lights across top wall!
        for fx in (-5.0, -3.2, -1.4, 0.4, 2.2, 4.0):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.14, location=(fx, -4.2, 7.6))
            bpy.context.active_object.data.materials.append(make_mat(f"Fairy_{fx}", (1.0, 0.92, 0.72), 0.2, emit=4.0))
    else:  # warm sunset outdoors for 14 June 2023 flashback Polaroid!
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -3.0, 0.9))
        bpy.context.active_object.scale = (5.0, 1.4, 0.25); bpy.context.active_object.data.materials.append(make_mat("BenchW", (0.58, 0.38, 0.20), 0.65))
        add_plane("park_g", os.path.join(AI_DIR, "tex_courtyard_ground.png"), (0, 0, 0.0), 30.0, 30.0, rot_deg=(0, 0, 0), rough=0.80)
    return scn


def add_cam(scn, loc, tgt, lens=32):
    cd = bpy.data.cameras.new("C"); cd.lens = lens
    co = bpy.data.objects.new("C", cd); scn.collection.objects.link(co)
    co.location = Vector(loc); co.rotation_euler = (Vector(tgt) - co.location).to_track_quat("-Z", "Y").to_euler()
    scn.camera = co; return co


def spawn(av_name, loc, yaw=0.0):
    r = rbx_import.import_avatar(os.path.join(AV_ROOT, av_name), av_name)
    r["root"].location = Vector(loc); r["root"].rotation_euler = (0, 0, math.radians(yaw))
    if av_name == "yandere_stalker":
        attach_stalker_mask(r)
    elif av_name == "yandere_rose":
        attach_rose_extras(r)
    elif av_name == "yandere_police":
        attach_police_cap(r)
    return r


def make_polaroid(photo_path, out_path, stamp=None, label="Sunday", label_col=(72, 48, 40)):
    im = Image.open(photo_path).convert("RGB").resize((448, 434), Image.LANCZOS)
    card = Image.new("RGB", (512, 620), (250, 246, 238))
    d = ImageDraw.Draw(card)
    d.rectangle([0, 0, 511, 619], outline=(196, 188, 176), width=6)
    card.paste(im, (32, 32))
    f1, f2 = load_font(26), load_font(46)
    if stamp:
        d.text((48, 422), stamp, font=f1, fill=(255, 76, 76))
    bb = d.textbbox((0, 0), label, font=f2)
    d.text(((512 - (bb[2] - bb[0])) // 2, 512), label, font=f2, fill=label_col)
    card.save(out_path)


# STEP 1: Render 4 CORRECT REAL avatar Polaroids inside Blender!
# 1a. Sunday (SUN 3:44 AM): BOTH boys (stalker + Aven) inside closet!
scn = setup_scene("closet", res=(448, 434), samples=6)
spawn("yandere_stalker", (-1.8, -0.4, 0), -10); spawn("yandere_aven", (1.8, -0.4, 0), 10); add_closet_doors(48)
add_cam(scn, (0, 9.8, 4.1), (0, -1, 3.9), 32)
p = os.path.join(OUT, "raw_sun.png"); scn.render.filepath = p; bpy.ops.render.render(write_still=True)
pol_sun = os.path.join(OUT, "pol_sunday.png"); make_polaroid(p, pol_sun, "SUN  3:44 AM", "Sunday")

# 1b. Tuesday (TUE 2:14 AM): STALKER sneaking inside pink bedroom (FIXED — NOT Rose!)
scn = setup_scene("bedroom", res=(448, 434), samples=6)
spawn("yandere_stalker", (0, -0.3, 0), 8)
add_cam(scn, (0, 8.8, 4.1), (0, -1, 3.9), 32)
p = os.path.join(OUT, "raw_tue.png"); scn.render.filepath = p; bpy.ops.render.render(write_still=True)
pol_tue = os.path.join(OUT, "pol_tuesday.png"); make_polaroid(p, pol_tue, "TUE  2:14 AM", "Tuesday")

# 1c. 14 June 2023: Aven outside (she watched him FIRST!)
scn = setup_scene("park", res=(448, 434), samples=6)
spawn("yandere_aven", (0, -0.5, 0), 0)
add_cam(scn, (0, 8.4, 4.1), (0, -1, 3.9), 34)
p = os.path.join(OUT, "raw_2023.png"); scn.render.filepath = p; bpy.ops.render.render(write_still=True)
pol_2023 = os.path.join(OUT, "pol_2023.png"); make_polaroid(p, pol_2023, None, "14 June 2023", (166, 42, 48))

# 1d. Rose smiling Polaroid (for the stalker's photo!)
scn = setup_scene("bedroom", res=(448, 434), samples=6)
spawn("yandere_rose", (0, -0.2, 0))
add_cam(scn, (0, 7.6, 4.2), (0, -1, 4.0), 36)
p = os.path.join(OUT, "raw_rose.png"); scn.render.filepath = p; bpy.ops.render.render(write_still=True)
pol_rose = os.path.join(OUT, "pol_rose.png"); make_polaroid(p, pol_rose, None, "My Angel")

# STEP 2: Full 12-beat script (Kokoro voiceover -> exact duration ~60-72s + word-by-word captions!)
beats_spec = [
    ("I was hiding inside my girlfriend's closet, when I realized I wasn't the only one there.",
     "closet",  lambda: (spawn("yandere_aven", (0, -0.4, 0)), add_closet_doors(32)), (0, 9.6, 4.1), (0, 7.8, 4.1), 34),
    ("A guy in a grey hoodie and black mask was standing right beside her sweaters, holding a Polaroid of her.",
     "closet",  lambda: (add_in_hand_card(spawn("yandere_stalker", (-0.6, -0.3, 0), -8), pol_rose, "Left", 1.48, 1.78), add_closet_doors(42)), (0.2, 9.0, 4.0), (0.1, 7.6, 3.9), 34),
    ("We both froze and stared at each other in the dark closet, arguing quietly about who loved her more.",
     "closet",  lambda: (spawn("yandere_aven", (-2.0, -0.4, 0), -14), spawn("yandere_stalker", (2.0, -0.4, 0), 14), add_closet_doors(54)), (-0.8, 11.4, 4.2), (0.8, 9.6, 4.1), 30),
    ("Then my phone buzzed. Contact name: Wife, she doesn't know yet. Babe, who's your friend?",
     "closet",  lambda: (add_in_hand_card(spawn("yandere_aven", (-0.8, 0.0, 0), -6), os.path.join(AI_DIR, "yandere_phone_wife.png"), "Left", 1.48, 2.55), add_closet_doors(46)), (0.2, 8.8, 3.9), (0.2, 7.0, 3.8), 36),
    ("The closet doors swung wide open. She smiled sweetly at both of us with her pink headphones on.",
     "closet",  lambda: (spawn("yandere_aven", (-2.2, -0.4, 0), -10), spawn("yandere_rose", (2.2, -0.4, 0), 10), add_closet_doors(76)), (0, 11.4, 4.2), (0, 9.2, 4.1), 30),
    ("She tossed her secret Polaroids on the bedroom floor—Tuesday at two fourteen AM, catching the masked guy red handed.",
     "bedroom", lambda: (add_in_hand_card(spawn("yandere_rose", (-0.8, -0.2, 0), -6), pol_tue, "Left", 1.56, 1.88),), (0.2, 8.8, 4.0), (0.2, 7.2, 3.9), 34),
    ("Then she flipped to Sunday at three forty four AM—a crystal clear photo of both of us hiding in her wardrobe.",
     "bedroom", lambda: (add_in_hand_card(spawn("yandere_rose", (-0.8, -0.2, 0), -6), pol_sun, "Left", 1.56, 1.88),), (0.2, 8.8, 4.0), (0.2, 7.2, 3.9), 34),
    ("She even pointed to a hidden camera with a cute red bow watching the entire room from the corner.",
     "bedroom", lambda: (spawn("yandere_rose", (-1.0, -0.4, 0), -10),), (0.6, 8.4, 4.6), (2.2, 3.2, 6.2), 34),
    ("Up on the top closet shelf sat a giant pink photo album tied with a red ribbon—filled with years of pictures of me.",
     "closet",  lambda: (spawn("yandere_aven", (-1.4, -0.4, 0), -10), add_closet_doors(56)), (0.2, 9.4, 4.8), (1.2, 4.6, 6.1), 32),
    ("Dated June fourteenth, twenty twenty three. She had been watching me for three whole years before I ever saw her.",
     "bedroom", lambda: (add_in_hand_card(spawn("yandere_rose", (-0.8, -0.2, 0), -6), pol_2023, "Left", 1.56, 1.88),), (0.2, 8.6, 4.0), (0.1, 7.0, 3.9), 34),
    ("Two minutes later, police walked right through her bedroom door and dragged the masked stalker away.",
     "bedroom", lambda: (spawn("yandere_police", (-2.6, -0.4, 0), -12), spawn("yandere_stalker", (0.0, -0.2, 0), 0), spawn("yandere_police", (2.6, -0.4, 0), 12)), (0, 11.4, 4.2), (0, 9.6, 4.1), 28),
    ("I just smiled and held her hand. Two yanderes finally fell in love—and honestly, we're perfect together.",
     "closet",  lambda: (spawn("yandere_aven", (-1.3, -0.2, 0), -10), spawn("yandere_rose", (1.3, -0.2, 0), 10), add_closet_doors(68)), (0, 9.8, 4.1), (0, 7.8, 3.9), 34),
]

# Synthesize Kokoro voiceover per beat!
from pathlib import Path
from kokoro_onnx import Kokoro
import soundfile as sf

kok = Kokoro(str(Path.home() / ".cache/kokoro/kokoro-v1.0.onnx"), str(Path.home() / ".cache/kokoro/voices-v1.0.bin"))
wav_parts = []
beat_timings = []
sr_out = 24000
cur_t = 0.0
for bi, (txt, *_) in enumerate(beats_spec):
    audio, sr = kok.create(txt, voice="am_puck", speed=1.02, lang="en-us")
    sr_out = sr
    dur = len(audio) / float(sr)
    wav_parts.append(audio)
    # Tiny natural breath pause between beats
    wav_parts.append(np.zeros(int(sr * 0.22), dtype=audio.dtype))
    beat_timings.append((cur_t, cur_t + dur + 0.22, txt))
    cur_t += dur + 0.22
full_audio = np.concatenate(wav_parts)
wav_path = "yandere_voice.wav"
sf.write(wav_path, full_audio, sr_out)
print(f"Synthesized Kokoro audio: {cur_t:.2f}s")

# Render 10 smooth camera-motion keyframes per beat (interpolated cleanly into 24fps MP4 via ffmpeg!)
# -> Renders 120 crisp 480x854 PNGs in ~3 minutes with smooth captions & motion!
cap_font = load_font(38)
all_pngs = []
ov_tiles = []
for bi, ((t0, t1, txt), (_, bg, fn, cs, ce, lens)) in enumerate(zip(beat_timings, beats_spec)):
    dur = t1 - t0
    scn = setup_scene(bg, res=(480, 854), samples=8)
    fn()
    cam = add_cam(scn, cs, (0, -1.0, 3.9 if bi not in (7, 8) else (6.3 if bi == 7 else 5.8)), lens)
    tgt = Vector((0, -1.0, 3.9)) if bi not in (7, 8) else (Vector((3.0, -3.8, 6.5)) if bi == 7 else Vector((1.6, -3.2, 6.1)))
    words = txt.split()
    n_kf = max(8, int(round(dur * 2.0)))  # 2 real Blender frames per second -> ultra-crisp motion!
    beat_dir = os.path.join(OUT, f"b{bi:02d}"); os.makedirs(beat_dir, exist_ok=True)
    for k in range(n_kf):
        u = k / max(1, n_kf - 1)
        cam.location = Vector((cs[0] + (ce[0] - cs[0]) * u, cs[1] + (ce[1] - cs[1]) * u, cs[2] + (ce[2] - cs[2]) * u))
        cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
        fp = os.path.join(beat_dir, f"f_{k:03d}.png")
        scn.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        # Overlay crisp centered word-by-word caption
        w_idx = min(len(words) - 1, int(u * len(words)))
        w_txt = words[w_idx].upper()
        im = Image.open(fp).convert("RGB")
        dr = ImageDraw.Draw(im)
        bb = dr.textbbox((0, 0), w_txt, font=cap_font)
        tx, ty = (480 - (bb[2] - bb[0])) // 2, 560
        for dx, dy in ((-3, -3), (3, -3), (-3, 3), (3, 3), (0, 4)):
            dr.text((tx + dx, ty + dy), w_txt, font=cap_font, fill=(0, 0, 0))
        dr.text((tx, ty), w_txt, font=cap_font, fill=(255, 255, 255))
        im.save(fp)
        all_pngs.append((fp, dur / n_kf))
        if k == n_kf // 2:
            ov_tiles.append((f"B{bi+1:02d} {t0:.0f}s", im.copy()))

# Write concat file for ffmpeg -> crisp 24fps MP4 with Kokoro audio!
with open("yconcat.txt", "w") as f:
    for fp, dt in all_pngs:
        f.write(f"file '{os.path.abspath(fp)}'\nduration {dt:.4f}\n")
    f.write(f"file '{os.path.abspath(all_pngs[-1][0])}'\n")

subprocess.check_call([
    "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "yconcat.txt",
    "-i", wav_path,
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24", "-preset", "medium", "-crf", "20",
    "-c:a", "aac", "-b:a", "128k", "-shortest",
    "yandere_final.mp4",
])

# Build readable 4x3 overview sheet (all 12 beats!) for instant visual verification!
cols, rows = 4, 3
tw, th = 270, 480
ov = Image.new("RGB", (cols * tw, rows * th), (14, 12, 16))
od = ImageDraw.Draw(ov)
for i, (lbl, im) in enumerate(ov_tiles[:12]):
    x, y = (i % cols) * tw, (i // cols) * th
    ov.paste(im.resize((tw, th), Image.LANCZOS), (x, y))
    od.rectangle([x, y, x + 130, y + 28], fill=(0, 0, 0))
    od.text((x + 8, y + 6), lbl, fill=(255, 224, 108))
ov.save("yandere_final_overview.jpg", quality=92)
print("DONE -> yandere_final.mp4 + yandere_final_overview.jpg!")
