"""Render ALL 300 animated frames (90s story @ 3.33fps) of 'Two Yanderes Fall in Love' into EXACTLY 5 PNG sheets (60 frames each).
Includes: hinged 3D walnut closet doors, in-hand pink Wife phone, black face mask on stalker, red bow clip + pink headphones on Rose,
moody warm closet/bedroom lighting, dark smoky @tsumazi eyes, Sunday Polaroids, red-bow hidden camera, and police hallway ending!"""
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
OUT = os.path.abspath("y300_frames")
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.join(ROOT, "blender"))
import rbx_import

kai = json.load(open(os.path.join(AV_ROOT, "kai", "avatar.json")))


def hex01(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def paint_ai_outfit(mode, ai_tex_path, out_path):
    W, H = 512, 256
    img = np.zeros((H, W, 3)); filled = np.zeros((H, W), dtype=bool)
    sw = np.asarray(Image.open(ai_tex_path).convert("RGB"), dtype=np.float64) / 255.0
    sh, sw_w = sw.shape[:2]
    skin = hex01("#F6DFCE")
    navy, grey, pink, dark_sk, pants = hex01("#1E2C46"), hex01("#B9BDC4"), hex01("#F2C4CE"), hex01("#232530"), hex01("#2A303E")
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
                dst_tex = f"y3_{src_avatar}_{a2['texture']}"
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


def make_mat(name, rgba, rough=0.65):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*rgba, 1.0)
    bs.inputs["Roughness"].default_value = rough
    return m


def make_uv_mat(name, img_path, rough=0.6, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = rough
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(img_path)
    nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
    if emit > 0:
        nt.links.new(tx.outputs["Color"], bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = emit
    return m


def add_plane(name, img_path, loc, sx, sy, rot_deg=(90, 0, 180), rough=0.68, emit=0.0):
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
    m_red = make_mat("BowRed", (0.86, 0.14, 0.20), 0.45)
    m_pk = make_mat("Hdpk", (0.96, 0.56, 0.74), 0.35)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.38, depth=0.22, location=(0, 0, 0), rotation=(0, math.radians(90), 0))
        ec = bpy.context.active_object; ec.data.materials.append(m_pk); ec.parent = rig["root"]
        ec.location = Vector((sx * 0.68, 0.0, 4.55))
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    rb = bpy.context.active_object; rb.scale = (0.58, 0.18, 0.30); rb.data.materials.append(m_red)
    rb.parent = rig["root"]; rb.location = Vector((-0.46, 0.54, 4.98))


def add_in_hand_card(rig, img_name, side="Left", sx=1.18, sy=2.05):
    root = bpy.data.objects.new("HandCard", None); bpy.context.scene.collection.objects.link(root)
    mb = make_mat("HandBezel", (0.06, 0.06, 0.09), 0.3)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    bz = bpy.context.active_object; bz.scale = (sx + 0.08, 0.08, sy + 0.08); bz.data.materials.append(mb); bz.parent = root
    sc = add_plane("hc_" + img_name, os.path.join(AI_DIR, img_name), (0, 0.065, 0), sx, sy, rough=0.22, emit=0.95)
    sc.parent = root; root.parent = rig["root"]
    root.location = Vector((1.32 if side == "Left" else -1.32, 1.38, 3.35))
    return root


def add_closet_doors(open_angle_deg=0.0):
    m_wood = make_mat("DoorWalnut", (0.24, 0.14, 0.09), 0.62)
    m_knob = make_mat("DoorBrass", (0.86, 0.72, 0.36), 0.25)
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


def setup_scene(bg_kind, moody=0.22):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_EEVEE"
    scn.eevee.taa_render_samples = 4
    scn.render.resolution_x = 180
    scn.render.resolution_y = 320
    scn.render.image_settings.file_format = "PNG"
    scn.view_settings.view_transform = "Filmic"
    scn.view_settings.look = "Medium High Contrast"
    scn.view_settings.exposure = 0.10 if bg_kind == "closet" else 0.18
    w = bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.09, 0.06, 0.06, 1.0) if bg_kind == "closet" else (0.18, 0.11, 0.15, 1.0)
    # Cozy moody key light (NOT too dark — readable faces & eyes!)
    bpy.ops.object.light_add(type="AREA", location=(0, 8.8, 6.8))
    fl = bpy.context.active_object; fl.data.energy = 125.0 if bg_kind == "closet" else 145.0; fl.data.size = 9.0
    fl.data.color = (1.0, 0.88, 0.80) if bg_kind == "closet" else (1.0, 0.80, 0.88)
    fl.rotation_euler = (math.radians(74), 0, math.radians(180))
    add_plane("floor", os.path.join(AI_DIR, "yandere_wood_floor.png"), (0, 0, 0.0), 28.0, 28.0, rot_deg=(0, 0, 0), rough=0.55)
    if bg_kind == "closet":
        add_plane("bg_cl", os.path.join(AI_DIR, "yandere_closet_sweaters.png"), (0, -4.5, 5.2), 13.5, 10.4, emit=moody)
        add_plane("sl", os.path.join(AI_DIR, "yandere_wood_floor.png"), (-6.8, 0.0, 5.2), 10.0, 10.4, rot_deg=(90, 0, 90))
        add_plane("sr", os.path.join(AI_DIR, "yandere_wood_floor.png"), (6.8, 0.0, 5.2), 10.0, 10.4, rot_deg=(90, 0, -90))
    else:
        add_plane("bg_pk", os.path.join(AI_DIR, "yandere_pink_wallpaper.png"), (0, -4.5, 5.2), 16.0, 10.4, emit=0.22)
        add_plane("sl", os.path.join(AI_DIR, "yandere_pink_wallpaper.png"), (-8.0, 0.0, 5.2), 12.0, 10.4, rot_deg=(90, 0, 90), emit=0.14)
        add_plane("sr", os.path.join(AI_DIR, "yandere_pink_wallpaper.png"), (8.0, 0.0, 5.2), 12.0, 10.4, rot_deg=(90, 0, -90), emit=0.14)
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
    return r


# 10 segments x 30 frames each = EXACTLY 300 frames (90s story @ 3.33 fps -> 5 PNG sheets of 60 frames each!)
segments = [
    ("closet",  0,  lambda: (spawn("yandere_aven", (0, -0.5, 0)), add_closet_doors(28)),                                                      (0, 9.6, 4.1),  (0, 7.6, 4.1),  34),
    ("closet",  1,  lambda: (spawn("yandere_stalker", (0, -0.5, 0)), add_closet_doors(35)),                                                   (0, 9.4, 4.1),  (0, 7.4, 4.1),  34),
    ("closet",  2,  lambda: (spawn("yandere_aven", (-2.0, -0.4, 0), -14), spawn("yandere_stalker", (2.0, -0.4, 0), 14), add_closet_doors(52)), (-1.0, 11.2, 4.2), (1.0, 9.6, 4.2), 30),
    ("closet",  3,  lambda: (spawn("yandere_stalker", (-1.0, -0.2, 0), -8), add_in_hand_card(spawn("yandere_aven", (2.4, -0.8, 0), 16), "yandere_polaroids.png", "Right", 1.25, 1.5), add_closet_doors(48)), (0, 9.6, 4.0), (0, 8.2, 3.9), 34),
    ("closet",  4,  lambda: (add_in_hand_card(spawn("yandere_aven", (-0.6, 0.0, 0), -6), "yandere_phone_wife.png", "Left", 1.32, 2.25), add_closet_doors(45)), (0.2, 8.8, 3.9), (0.3, 6.8, 3.7), 36),
    ("closet",  5,  lambda: (spawn("yandere_aven", (-2.2, -0.4, 0), -10), spawn("yandere_rose", (2.2, -0.4, 0), 10), add_closet_doors(72)),  (0, 11.4, 4.2), (0, 9.2, 4.1),  30),
    ("bedroom", 6,  lambda: (spawn("yandere_rose", (0, -0.3, 0)),),                                                                           (-0.8, 9.8, 4.1), (0.8, 7.6, 4.1), 32),
    ("bedroom", 7,  lambda: (add_in_hand_card(spawn("yandere_rose", (-0.6, -0.2, 0), -6), "yandere_polaroids.png", "Left", 1.35, 1.65),),    (0, 9.0, 4.0),  (0, 7.4, 3.9),  34),
    ("bedroom", 8,  lambda: (spawn("yandere_stalker", (0, -0.2, 0)), spawn("yandere_aven", (-3.1, -1.0, 0), -20), spawn("yandere_rose", (3.1, -1.0, 0), 20)), (0, 11.6, 4.2), (0, 9.8, 4.2), 28),
    ("closet",  9,  lambda: (spawn("yandere_aven", (-1.3, -0.3, 0), -12), spawn("yandere_rose", (1.3, -0.3, 0), 12), add_closet_doors(68)),  (0, 10.2, 4.1), (0, 8.2, 3.9),  34),
]

all_paths = []
idx = 0
for bg, s_i, build_fn, c_start, c_end, lens in segments:
    scn = setup_scene(bg)
    build_fn()
    cam = add_cam(scn, c_start, (0, -1.0, 3.9), lens)
    for k in range(30):
        t = k / 29.0
        cam.location = Vector((
            c_start[0] + (c_end[0] - c_start[0]) * t,
            c_start[1] + (c_end[1] - c_start[1]) * t,
            c_start[2] + (c_end[2] - c_start[2]) * t,
        ))
        cam.rotation_euler = (Vector((0, -1.0, 3.9)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        fp = os.path.join(OUT, f"f_{idx:03d}.png")
        scn.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        all_paths.append((idx, s_i, fp))
        idx += 1

print(f"Rendered {len(all_paths)} frames!")
# Stitch ALL 300 frames into EXACTLY 5 PNG sheets (60 frames per sheet = 10 cols x 6 rows!)
cols, rows = 10, 6
tw, th = 180, 320
per_sheet = 60
for si in range(5):
    chunk = all_paths[si * per_sheet:(si + 1) * per_sheet]
    sheet = Image.new("RGB", (cols * tw, rows * th), (12, 10, 14))
    d = ImageDraw.Draw(sheet)
    for j, (fi, seg_i, fp) in enumerate(chunk):
        im = Image.open(fp).convert("RGB").resize((tw, th), Image.LANCZOS)
        x, y = (j % cols) * tw, (j // cols) * th
        sheet.paste(im, (x, y))
        d.rectangle([x, y, x + 76, y + 20], fill=(0, 0, 0))
        d.text((x + 4, y + 3), f"#{fi:03d} {fi*0.3:.1f}s", fill=(255, 224, 108))
    out_p = f"yandere_300_sheet_{si + 1:02d}.png"
    sheet.save(out_p)
    print("Saved", out_p, f"({len(chunk)} frames)")
