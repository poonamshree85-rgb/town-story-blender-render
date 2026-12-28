"""Build 3 Yandere AI-outfit avatars + render ALL 12 story beats into ONE single high-res PNG (yandere_all_frames_one_image.png)."""
import json
import math
import os
import shutil
import sys
import numpy as np
from PIL import Image, ImageDraw
import bpy
from mathutils import Vector

ROOT = os.path.abspath("upstream")
AI_DIR = os.path.abspath("ai_assets")
AV_ROOT = os.path.join(ROOT, "assets", "avatars_classic")
OUT = os.path.abspath("yandere_frames")
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.join(ROOT, "blender"))
import rbx_import

kai = json.load(open(os.path.join(AV_ROOT, "kai", "avatar.json")))


def hex01(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def paint_ai_outfit(mode, ai_tex_path, out_path):
    W, H = 1024, 512
    img = np.zeros((H, W, 3)); filled = np.zeros((H, W), dtype=bool)
    sw = np.asarray(Image.open(ai_tex_path).convert("RGB"), dtype=np.float64) / 255.0
    sh, sw_w = sw.shape[:2]
    skin = hex01("#F6DFCE")
    navy = hex01("#1E2C46")
    grey = hex01("#B9BDC4")
    pink = hex01("#F2C4CE")
    dark_sk = hex01("#232530")
    pants = hex01("#2A303E")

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
                dst_tex = f"ya_{src_avatar}_{a2['texture']}"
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
):
    out_dir = os.path.join(AV_ROOT, name)
    os.makedirs(out_dir, exist_ok=True)
    skin = paint_ai_outfit(mode, os.path.join(AI_DIR, tex_fn), os.path.join(out_dir, "body.png"))
    accs = copy_hair(out_dir, hair_src, tint)
    eye_src = os.path.join(AI_DIR, eye_file)
    if os.path.exists(eye_src):
        shutil.copyfile(eye_src, os.path.join(out_dir, "face.png"))
    parts = json.loads(json.dumps(kai["parts"]))
    parts["Head"]["color"] = [round(float(x), 4) for x in skin]
    with open(os.path.join(out_dir, "avatar.json"), "w") as f:
        json.dump(dict(name=name, rig="R6", height=1.0, parts=parts, accessories=accs), f)


def make_uv_mat(name, img_path, rough=0.6, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = rough
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(img_path)
    nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    if emit > 0:
        nt.links.new(tx.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


def add_plane(name, img_path, loc, sx, sy, rot_deg=(90, 0, 180), rough=0.68, emit=0.0):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=loc, rotation=tuple(math.radians(a) for a in rot_deg))
    o = bpy.context.active_object; o.name = name; o.scale = (sx, sy, 1.0)
    o.data.materials.append(make_uv_mat("m_" + name, img_path, rough=rough, emit=emit))
    return o


def reset_scene(bg_kind="closet"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_EEVEE"
    scn.eevee.taa_render_samples = 8
    scn.render.resolution_x = 360
    scn.render.resolution_y = 640
    scn.render.image_settings.file_format = "PNG"
    scn.view_settings.view_transform = "Filmic"
    scn.view_settings.look = "Medium High Contrast"
    scn.view_settings.exposure = 0.25

    w = bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.14, 0.09, 0.08, 1.0) if bg_kind == "closet" else (0.28, 0.16, 0.22, 1.0)

    bpy.ops.object.light_add(type="AREA", location=(0, 9.5, 7.2))
    fl = bpy.context.active_object; fl.data.energy = 155.0; fl.data.size = 10.0
    fl.data.color = (1.0, 0.90, 0.86) if bg_kind == "closet" else (1.0, 0.82, 0.90)
    fl.rotation_euler = (math.radians(74), 0, math.radians(180))

    # Floor
    add_plane("floor", os.path.join(AI_DIR, "yandere_wood_floor.png"), (0, 0, 0.0), 28.0, 28.0, rot_deg=(0, 0, 0), rough=0.55)
    if bg_kind == "closet":
        add_plane("bg_closet", os.path.join(AI_DIR, "yandere_closet_sweaters.png"), (0, -4.5, 5.2), 14.0, 10.4, emit=0.14)
        add_plane("side_l", os.path.join(AI_DIR, "yandere_wood_floor.png"), (-7.0, 0.0, 5.2), 10.0, 10.4, rot_deg=(90, 0, 90))
        add_plane("side_r", os.path.join(AI_DIR, "yandere_wood_floor.png"), (7.0, 0.0, 5.2), 10.0, 10.4, rot_deg=(90, 0, -90))
    else:
        add_plane("bg_pink", os.path.join(AI_DIR, "yandere_pink_wallpaper.png"), (0, -4.5, 5.2), 16.0, 10.4, emit=0.18)
        add_plane("side_l", os.path.join(AI_DIR, "yandere_pink_wallpaper.png"), (-8.0, 0.0, 5.2), 12.0, 10.4, rot_deg=(90, 0, 90), emit=0.12)
        add_plane("side_r", os.path.join(AI_DIR, "yandere_pink_wallpaper.png"), (8.0, 0.0, 5.2), 12.0, 10.4, rot_deg=(90, 0, -90), emit=0.12)
    return scn


def add_cam(scn, loc, tgt, lens=34):
    cd = bpy.data.cameras.new("C"); cd.lens = lens
    co = bpy.data.objects.new("C", cd); scn.collection.objects.link(co)
    co.location = Vector(loc)
    co.rotation_euler = (Vector(tgt) - co.location).to_track_quat("-Z", "Y").to_euler()
    scn.camera = co


def spawn(av_name, loc, yaw=0.0):
    r = rbx_import.import_avatar(os.path.join(AV_ROOT, av_name), av_name)
    r["root"].location = Vector(loc)
    r["root"].rotation_euler = (0, 0, math.radians(yaw))
    return r


def add_prop_card(img_name, loc, sx, sy, rot_deg=(90, 0, 180)):
    root = bpy.data.objects.new("PropCard", None); bpy.context.scene.collection.objects.link(root)
    mb = bpy.data.materials.new("MB"); mb.use_nodes = True
    mb.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.06, 0.06, 0.09, 1.0)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    bz = bpy.context.active_object; bz.scale = (sx + 0.10, 0.08, sy + 0.10); bz.data.materials.append(mb); bz.parent = root
    sc = add_plane("ps_" + img_name, os.path.join(AI_DIR, img_name), (0, 0.065, 0), sx, sy, rot_deg=rot_deg, rough=0.22, emit=0.92)
    sc.parent = root
    root.location = Vector(loc)


def add_bow_cam(loc):
    mw = bpy.data.materials.new("CamW"); mw.use_nodes = True; mw.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.96, 0.94, 0.92, 1.0)
    mb = bpy.data.materials.new("CamB"); mb.use_nodes = True; mb.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.05, 0.05, 0.07, 1.0)
    mr = bpy.data.materials.new("BowR"); mr.use_nodes = True; mr.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.86, 0.14, 0.18, 1.0)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object; o.scale = (2.1, 0.6, 1.4); o.data.materials.append(mw)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.45, depth=0.35, location=(loc[0], loc[1] + 0.35, loc[2]), rotation=(math.radians(90), 0, 0))
    bpy.context.active_object.data.materials.append(mb)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(loc[0] + sx * 0.9, loc[1] + 0.15, loc[2] + 0.95), rotation=(0, math.radians(sx * 18), 0))
        b = bpy.context.active_object; b.scale = (1.1, 0.25, 0.65); b.data.materials.append(mr)


beats = [
    ("01_aven_closet",        "closet",  lambda: (spawn("yandere_aven", (0, 0, 0)), add_cam(bpy.context.scene, (0, 9.2, 4.1), (0, -2, 3.8), 34))),
    ("02_stalker_appears",    "closet",  lambda: (spawn("yandere_stalker", (0, 0, 0)), add_cam(bpy.context.scene, (0, 9.0, 4.1), (0, -2, 3.8), 34))),
    ("03_both_in_closet",     "closet",  lambda: (spawn("yandere_aven", (-2.1, 0, 0), -14), spawn("yandere_stalker", (2.1, 0, 0), 14), add_cam(bpy.context.scene, (0, 11.2, 4.2), (0, -2, 3.9), 30))),
    ("04_stalker_polaroid",   "closet",  lambda: (spawn("yandere_stalker", (-1.4, 0, 0), -10), add_prop_card("yandere_polaroids.png", (1.2, 1.5, 3.4), 1.8, 2.2), add_cam(bpy.context.scene, (0, 8.8, 4.0), (0, -1, 3.7), 34))),
    ("05_wife_phone_alert",   "closet",  lambda: (spawn("yandere_aven", (-1.8, 0, 0), -8), add_prop_card("yandere_phone_wife.png", (0.9, 1.8, 3.6), 1.75, 3.1), add_cam(bpy.context.scene, (0, 8.6, 3.8), (0.2, 0, 3.6), 36))),
    ("06_door_opens_rose",    "closet",  lambda: (spawn("yandere_aven", (-2.2, 0, 0), -10), spawn("yandere_rose", (2.2, 0, 0), 10), add_cam(bpy.context.scene, (0, 11.0, 4.2), (0, -2, 3.9), 30))),
    ("07_pink_bedroom_rose",  "bedroom", lambda: (spawn("yandere_rose", (0, 0, 0)), add_cam(bpy.context.scene, (0, 9.6, 4.1), (0, -2, 3.9), 32))),
    ("08_rose_polaroid",      "bedroom", lambda: (spawn("yandere_rose", (-1.2, 0, 0), -8), add_prop_card("yandere_polaroids.png", (1.2, 1.5, 3.4), 1.9, 2.3), add_cam(bpy.context.scene, (0, 8.6, 4.0), (0, -1, 3.7), 34))),
    ("09_bow_hidden_cam",     "bedroom", lambda: (add_bow_cam((0, -3.9, 4.2)), add_cam(bpy.context.scene, (0, 5.2, 4.2), (0, -4.0, 4.2), 34))),
    ("10_hallway_caught",     "bedroom", lambda: (spawn("yandere_stalker", (0, 0, 0)), spawn("yandere_aven", (-3.2, -1.2, 0), -20), spawn("yandere_rose", (3.2, -1.2, 0), 20), add_cam(bpy.context.scene, (0, 11.8, 4.2), (0, -2, 3.9), 28))),
    ("11_two_yanderes",       "closet",  lambda: (spawn("yandere_aven", (-1.7, 0, 0), -16), spawn("yandere_rose", (1.7, 0, 0), 16), add_cam(bpy.context.scene, (0, 9.8, 4.1), (0, -2, 3.9), 32))),
    ("12_happy_ending",       "closet",  lambda: (spawn("yandere_aven", (-1.4, 0, 0), -10), spawn("yandere_rose", (1.4, 0, 0), 10), add_cam(bpy.context.scene, (0, 9.0, 4.0), (0, -2, 3.8), 34))),
]

rendered = []
for label, bg, fn in beats:
    scn = reset_scene(bg)
    fn()
    fp = os.path.join(OUT, f"{label}.png")
    scn.render.filepath = fp
    bpy.ops.render.render(write_still=True)
    rendered.append((label, fp))

# Stitch ALL 12 frames into ONE single 4x3 PNG!
cols, rows = 4, 3
tw, th = 360, 640
sheet = Image.new("RGB", (cols * tw, rows * th), (16, 14, 18))
d = ImageDraw.Draw(sheet)
for i, (label, fp) in enumerate(rendered):
    im = Image.open(fp).convert("RGB").resize((tw, th), Image.LANCZOS)
    x, y = (i % cols) * tw, (i // cols) * th
    sheet.paste(im, (x, y))
    d.rectangle([x, y, x + tw, y + 32], fill=(0, 0, 0))
    d.text((x + 10, y + 8), label, fill=(255, 224, 108))
sheet.save("yandere_all_frames_one_image.png")
print("Saved ONE image with ALL 12 frames -> yandere_all_frames_one_image.png")
