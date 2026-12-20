"""Build 5 brand-new custom R6 avatars (leo_v4, mina_v4, captain_v4, chef_v4, wizard_v4)."""
import json
import math
import os
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath("upstream")
KAI_DIR = os.path.join(ROOT, "assets", "avatars_classic", "kai")
kai = json.load(open(os.path.join(KAI_DIR, "avatar.json")))


def hex01(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def make_cone_hat(out_dir, tex_name, mesh_name, asset_id, base_r, top_r, height, y_off, color_rgb, brim_r=0.0, star_dots=False):
    verts, norms, uvs, faces = [], [], [], []
    segs, rings = 20, 4
    if brim_r > base_r:
        b_idx = len(verts)
        for s in range(segs):
            th = (s / segs) * 2 * math.pi
            verts.append([round(brim_r * math.cos(th), 4), round(y_off, 4), round(brim_r * math.sin(th), 4)])
            norms.append([0, 1, 0]); uvs.append([s / segs, 0.05])
        for s in range(segs):
            th = (s / segs) * 2 * math.pi
            verts.append([round(base_r * math.cos(th), 4), round(y_off + 0.08, 4), round(base_r * math.sin(th), 4)])
            norms.append([0, 1, 0]); uvs.append([s / segs, 0.15])
        for s in range(segs):
            ns = (s + 1) % segs
            faces.append([b_idx + s, b_idx + ns, b_idx + segs + ns])
            faces.append([b_idx + s, b_idx + segs + ns, b_idx + segs + s])

    start = len(verts)
    for r in range(rings + 1):
        v = r / rings
        rad = base_r * (1 - v) + top_r * v
        yy = y_off + v * height
        for s in range(segs):
            u = s / segs
            th = u * 2 * math.pi
            verts.append([round(rad * math.cos(th), 4), round(yy, 4), round(rad * math.sin(th), 4)])
            norms.append([round(math.cos(th), 4), 0.35, round(math.sin(th), 4)])
            uvs.append([round(u, 4), round(0.15 + 0.85 * v, 4)])
    for r in range(rings):
        for s in range(segs):
            ns = (s + 1) % segs
            a, b = start + r * segs + s, start + r * segs + ns
            c, d_i = start + (r + 1) * segs + ns, start + (r + 1) * segs + s
            faces.append([a, b, c]); faces.append([a, c, d_i])

    tc_i = len(verts)
    verts.append([0.0, round(y_off + height + 0.02, 4), 0.0]); norms.append([0, 1, 0]); uvs.append([0.5, 0.98])
    last_ring = start + rings * segs
    for s in range(segs):
        faces.append([last_ring + s, last_ring + (s + 1) % segs, tc_i])

    img = Image.new("RGBA", (128, 128), (*color_rgb, 255))
    if star_dots:
        dr = ImageDraw.Draw(img)
        for sx, sy in ((22, 30), (64, 52), (96, 26), (40, 88), (88, 96), (18, 108), (110, 68)):
            dr.ellipse([sx - 4, sy - 4, sx + 4, sy + 4], fill=(255, 224, 72, 255))
    img.save(os.path.join(out_dir, tex_name))
    return {"id": asset_id, "name": mesh_name, "part": "Head", "texture": tex_name, "tint": [1, 1, 1],
            "verts": verts, "normals": norms, "uvs": uvs, "faces": faces}


def make_cap_visor(out_dir, tex_name, mesh_name, asset_id, color_rgb, badge_rgb):
    hat = make_cone_hat(out_dir, tex_name, mesh_name, asset_id, 0.68, 0.72, 0.42, 0.48, color_rgb, brim_r=0.76)
    base = len(hat["verts"])
    hat["verts"].extend([
        [-0.46, 0.48, -0.58], [0.46, 0.48, -0.58], [0.36, 0.42, -0.96], [-0.36, 0.42, -0.96],
        [-0.46, 0.54, -0.58], [0.46, 0.54, -0.58],
    ])
    hat["normals"].extend([[0, 1, 0]] * 6); hat["uvs"].extend([[0.5, 0.5]] * 6)
    hat["faces"].extend([[base, base + 1, base + 2], [base, base + 2, base + 3], [base + 4, base + 5, base + 1]])
    img = Image.open(os.path.join(out_dir, tex_name)).convert("RGBA")
    ImageDraw.Draw(img).rectangle([0, 96, 128, 114], fill=(*badge_rgb, 255))
    img.save(os.path.join(out_dir, tex_name))
    return hat


def paint_outfit(style, out_path):
    W, H = 1024, 512
    img = np.zeros((H, W, 3)); filled = np.zeros((H, W), dtype=bool)
    pal = {
        "leo_v4":     ("#F5CDB0", "#1E222E", "#00E5FF", "#161922", "#11131A"),
        "mina_v4":    ("#F7D4C2", "#7CE0C3", "#FFFFFF", "#3B4A68", "#F4F6FA"),
        "captain_v4": ("#E3B08A", "#1C3566", "#F5C542", "#142447", "#11141C"),
        "chef_v4":    ("#F5CBA7", "#F7F8FA", "#D62828", "#2B2D38", "#1A1B22"),
        "wizard_v4":  ("#F2CCB6", "#233C8C", "#FFD23F", "#1B2E6E", "#4E342E"),
    }
    skin, top_c, acc_c, bot_c, shoe_c = [hex01(c) for c in pal[style]]
    white = hex01("#F6F7FB")

    for p_key in ("Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg"):
        part = kai["parts"][p_key]
        V, T = np.array(part["verts"]), np.array(part["uvs"])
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
            px, py = pos[:, 0], pos[:, 1]
            col = np.zeros((len(pos), 3))
            if p_key == "Torso":
                col[:] = top_c
                if style == "leo_v4":
                    col[(np.abs(px) < 0.08)] = acc_c
                    col[(py > 0.65) & (np.abs(px) < 0.36)] = acc_c
                elif style == "mina_v4":
                    col[(np.abs(px) < 0.25) & (py > 0.15)] = white
                    col[(py > 0.72) & (np.abs(px) < 0.42)] = acc_c
                elif style == "captain_v4":
                    col[(py > -0.15) & (py < 0.05)] = acc_c
                    col[(px > 0.25) & (px < 0.55) & (py > 0.25) & (py < 0.55)] = acc_c
                    col[(np.abs(px) < 0.06)] = acc_c
                elif style == "chef_v4":
                    col[(py > 0.48) & (np.abs(px) < 0.22)] = acc_c
                    for by in (-0.35, -0.05, 0.25):
                        col[((np.abs(px - 0.22) < 0.06) | (np.abs(px + 0.22) < 0.06)) & (np.abs(py - by) < 0.06)] = bot_c
                elif style == "wizard_v4":
                    col[(py > -0.22) & (py < -0.08)] = acc_c
                    col[((np.sin(px * 9.0) * np.cos(py * 7.0)) > 0.86)] = acc_c
            elif "Arm" in p_key:
                col[:] = top_c; col[py < -0.58] = skin
                if style in ("captain_v4", "wizard_v4", "leo_v4"):
                    col[(py >= -0.58) & (py < -0.45)] = acc_c
            else:
                col[:] = bot_c
                if style == "mina_v4":
                    col[(py <= 0.35) & (py > -0.42)] = skin; col[py <= -0.42] = shoe_c
                elif style == "chef_v4":
                    col[(((np.floor((px + 1.0) * 6) + np.floor((py + 1.0) * 6)) % 2) == 0)] = hex01("#6B7280")
                    col[py < -0.78] = shoe_c
                elif style == "wizard_v4":
                    col[((np.sin(px * 10.0) * np.cos(py * 8.0)) > 0.86)] = acc_c; col[py < -0.82] = shoe_c
                else:
                    col[py < -0.78] = shoe_c; col[py < -0.90] = acc_c if style == "leo_v4" else white

            yy, xx = np.nonzero(mask)
            img[yy + ya, xx + xa] = col * (1.0 - 0.07 * (1 - (py + 1) / 2))[:, None]
            filled[yy + ya, xx + xa] = True

    for _ in range(8):
        if filled.all():
            break
        acc, cnt = np.zeros_like(img), np.zeros(filled.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh = np.roll(filled, (dy, dx), (0, 1))
            acc += np.roll(img, (dy, dx), (0, 1)) * sh[:, :, None]; cnt += sh
        new = (~filled) & (cnt > 0); img[new] = acc[new] / cnt[new][:, None]; filled |= new
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").convert("RGBA").save(out_path)
    return skin


def copy_hair(out_dir, src_avatar, tint_rgb):
    src_dir = os.path.join(ROOT, "assets", "avatars_classic", src_avatar)
    jp = os.path.join(src_dir, "avatar.json")
    accs = []
    if os.path.exists(jp):
        for a in json.load(open(jp)).get("accessories", []):
            a2 = dict(a)
            if a2.get("texture") and os.path.exists(os.path.join(src_dir, a2["texture"])):
                dst_tex = f"h_{src_avatar}_{a2['texture']}"
                arr = np.asarray(Image.open(os.path.join(src_dir, a2["texture"])).convert("RGBA")).astype(np.float32)
                for c in range(3):
                    arr[:, :, c] = np.clip(arr[:, :, c] * tint_rgb[c], 0, 255)
                Image.fromarray(arr.astype(np.uint8), "RGBA").save(os.path.join(out_dir, dst_tex))
                a2["texture"] = dst_tex
            accs.append(a2)
    return accs


for name, hair_src, tint, hat_kind in (
    ("leo_v4",     "kai",  (0.20, 0.22, 0.28), None),
    ("mina_v4",    "mia",  (0.65, 0.44, 0.30), None),
    ("captain_v4", "dad",  (0.22, 0.16, 0.12), "cap"),
    ("chef_v4",    "fogg", (0.25, 0.20, 0.16), "toque"),
    ("wizard_v4",  "gary", (0.95, 0.95, 0.98), "wizard"),
):
    out_dir = os.path.join(ROOT, "assets", "avatars_classic", name)
    os.makedirs(out_dir, exist_ok=True)
    skin = paint_outfit(name, os.path.join(out_dir, "body.png"))
    accs = copy_hair(out_dir, hair_src, tint)
    if hat_kind == "cap":
        accs.append(make_cap_visor(out_dir, "cap.png", "OfficerCap", 9201, (24, 48, 98), (245, 197, 66)))
    elif hat_kind == "toque":
        accs.append(make_cone_hat(out_dir, "toque.png", "ChefToque", 9202, 0.62, 0.78, 1.05, 0.50, (248, 249, 252)))
    elif hat_kind == "wizard":
        accs.append(make_cone_hat(out_dir, "wizhat.png", "WizardHat", 9203, 0.72, 0.06, 1.45, 0.50, (32, 58, 148), brim_r=1.18, star_dots=True))
    v4_n = os.path.join("assets", "v4_faces", "v4_neutral.png")
    if os.path.exists(v4_n):
        Image.open(v4_n).convert("RGBA").save(os.path.join(out_dir, "face.png"))
    else:
        Image.new("RGBA", (1024, 1024), (0, 0, 0, 0)).save(os.path.join(out_dir, "face.png"))
    parts = json.loads(json.dumps(kai["parts"]))
    parts["Head"]["color"] = [round(float(x), 4) for x in skin]
    with open(os.path.join(out_dir, "avatar.json"), "w") as f:
        json.dump(dict(name=name, rig="R6", height=1.0, parts=parts, accessories=accs), f)
    print(f"Built custom v4 avatar {name} ({len(accs)} accessories)")
