"""Build custom @tsumazi-style anime R6 avatars (sakura_c & hiro_c) with custom UV clothes, procedural beanie/cat-ears, and anime faces."""
import json
import math
import os
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath("upstream")
KAI_DIR = os.path.join(ROOT, "assets", "avatars_classic", "kai")
KIP_DIR = os.path.join(ROOT, "assets", "avatars_classic", "kip_c")
kai = json.load(open(os.path.join(KAI_DIR, "avatar.json")))


def hex01(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def make_beanie_mesh(out_dir):
    """Create a snug 3D knit black beanie dome + brim attached to Head."""
    verts, norms, uvs, faces = [], [], [], []
    rings, segs = 12, 24
    for r in range(rings + 1):
        v = r / rings
        phi = v * (math.pi * 0.56)
        rad = 0.68 * math.sin(phi) if r > 0 else 0.001
        y = 0.22 + 0.55 * math.cos(phi)
        if v > 0.78:  # rolled cuff brim
            rad *= 1.07
        for s in range(segs):
            u = s / segs
            th = u * 2.0 * math.pi
            x = rad * math.cos(th)
            z = rad * math.sin(th) * 0.92
            verts.append([round(x, 5), round(y, 5), round(z, 5)])
            n = np.array([x, max(0.1, y - 0.22), z])
            n /= max(1e-6, np.linalg.norm(n))
            norms.append([round(float(n[0]), 4), round(float(n[1]), 4), round(float(n[2]), 4)])
            uvs.append([round(u, 4), round(v, 4)])
    for r in range(rings):
        for s in range(segs):
            ns = (s + 1) % segs
            a = r * segs + s
            b = r * segs + ns
            c = (r + 1) * segs + ns
            d = (r + 1) * segs + s
            faces.append([a, b, c])
            faces.append([a, c, d])
    tex_img = Image.new("RGBA", (128, 128), (20, 20, 24, 255))
    d = ImageDraw.Draw(tex_img)
    for x in range(0, 128, 4):
        d.line([(x, 0), (x, 127)], fill=(32, 32, 38, 255), width=1)
    tex_img.save(os.path.join(out_dir, "beanie.png"))
    return {
        "id": 9101, "name": "BlackBeanie", "part": "Head", "texture": "beanie.png",
        "tint": [1, 1, 1], "verts": verts, "normals": norms, "uvs": uvs, "faces": faces,
    }


def make_cat_ears_mesh(out_dir):
    """Create 2 cute black cat-ear cones attached on top of Head."""
    verts, norms, uvs, faces = [], [], [], []
    for side in (-1.0, 1.0):
        base = len(verts)
        bx, by, bz = side * 0.44, 0.56, -0.05
        verts.extend([
            [bx - 0.16, by, bz + 0.14],
            [bx + 0.16, by, bz + 0.14],
            [bx + 0.14, by, bz - 0.16],
            [bx - 0.14, by, bz - 0.16],
            [bx + side * 0.05, by + 0.42, bz],
        ])
        norms.extend([[0, 0.5, -0.8], [0, 0.5, -0.8], [0, 0.5, 0.8], [0, 0.5, 0.8], [0, 1, 0]])
        uvs.extend([[0, 0], [1, 0], [1, 1], [0, 1], [0.5, 0.5]])
        for i in range(4):
            ni = (i + 1) % 4
            faces.append([base + i, base + ni, base + 4])
    Image.new("RGBA", (64, 64), (18, 18, 22, 255)).save(os.path.join(out_dir, "cat_ears.png"))
    return {
        "id": 9102, "name": "CatEars", "part": "Head", "texture": "cat_ears.png",
        "tint": [1, 1, 1], "verts": verts, "normals": norms, "uvs": uvs, "faces": faces,
    }


def paint_custom_uv(mode, out_path):
    W, H = 1024, 512
    img = np.zeros((H, W, 3))
    filled = np.zeros((H, W), dtype=bool)
    skin = hex01("#F6D0BC")
    black = hex01("#16171E")
    white = hex01("#F2F4F8")
    red = hex01("#B81826")
    skirt_col = hex01("#2C2E38")
    grey_tee = hex01("#7B7F88")
    dark_denim = hex01("#232630")
    earbud = hex01("#ECEFF5")

    for p_key in ("Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg"):
        part = kai["parts"][p_key]
        V = np.array(part["verts"])
        N = np.array(part["normals"])
        T = np.array(part["uvs"])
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
            b0, b1, b2 = w0[mask][:, None], w1[mask][:, None], w2[mask][:, None]
            pos = b0 * V[f[0]] + b1 * V[f[1]] + b2 * V[f[2]]
            nrm = N[f[0]]
            px, py, pz = pos[:, 0], pos[:, 1], pos[:, 2]
            col = np.tile(skin, (len(pos), 1))

            if mode == "sakura":
                if p_key == "Torso":
                    col[:] = black
                    if nrm[2] < -0.5:  # front chest sailor V-neck + red ribbon
                        v_neck = (py > 0.25) & (np.abs(px) < 0.42 * (py - 0.15))
                        col[v_neck] = skin
                        collar_stripe = (py > 0.20) & (np.abs(np.abs(px) - 0.46 * np.maximum(0.0, py - 0.10)) < 0.045)
                        col[collar_stripe] = white
                        bow = (py > 0.14) & (py < 0.36) & (np.abs(px) < 0.26)
                        col[bow] = red
                    elif nrm[2] > 0.5:  # sailor back flap
                        flap = (py > 0.42) & (np.abs(px) < 0.72) & (np.abs(py - 0.48) < 0.04)
                        col[flap] = white
                elif p_key in ("Left Arm", "Right Arm"):
                    sleeve = py > -0.25
                    col[sleeve] = black
                    cuff = (py > -0.25) & (py < -0.15)
                    col[cuff] = white
                else:  # pleated skirt + bare thigh + dark socks
                    skirt = py > 0.25
                    col[skirt] = skirt_col
                    pleat = skirt & ((np.abs(np.sin(px * 14.0)) > 0.85))
                    col[pleat] = black
                    socks = py < -0.35
                    col[socks] = black
            else:  # hiro: washed grey grunge tee + backpack straps + wired earbuds + black sleeves
                if p_key == "Torso":
                    col[:] = grey_tee
                    # Grunge ink cloud at center front
                    if nrm[2] < -0.5:
                        neck = (py > 0.82) & (np.abs(px) < 0.28)
                        col[neck] = skin
                        emblem = (np.abs(px) < 0.32) & (py > -0.1) & (py < 0.45)
                        col[emblem] = grey_tee * 0.72
                        ear_cord = np.abs(px - 0.14 * np.sin(py * 3.5)) < 0.032
                        col[ear_cord] = earbud
                        straps = np.abs(np.abs(px) - 0.60) < 0.12
                        col[straps] = black
                    elif nrm[2] > 0.5:
                        pack = (np.abs(px) < 0.65) & (py > -0.4) & (py < 0.75)
                        col[pack] = black
                elif p_key in ("Left Arm", "Right Arm"):
                    tee_slv = py > 0.25
                    col[tee_slv] = grey_tee
                    long_slv = (py <= 0.25) & (py > -0.65)
                    col[long_slv] = black
                    stripe = (py < 0.0) & (py > -0.08)
                    col[stripe] = white
                else:
                    col[:] = dark_denim
                    shoes = py < -0.78
                    col[shoes] = black
                    sole = py < -0.90
                    col[sole] = white

            k = 1.0 - 0.08 * (1 - (py + 1) / 2)
            col = col * k[:, None]
            yy, xx = np.nonzero(mask)
            img[yy + ya, xx + xa] = col
            filled[yy + ya, xx + xa] = True

    for _ in range(8):
        if filled.all():
            break
        acc, cnt = np.zeros_like(img), np.zeros(filled.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh = np.roll(filled, (dy, dx), (0, 1))
            acc += np.roll(img, (dy, dx), (0, 1)) * sh[:, :, None]
            cnt += sh
        new = (~filled) & (cnt > 0)
        img[new] = acc[new] / cnt[new][:, None]
        filled |= new
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").convert("RGBA").save(out_path)


def build_tsumazi_avatar(name, mode):
    out_dir = os.path.join(ROOT, "assets", "avatars_classic", name)
    os.makedirs(out_dir, exist_ok=True)
    paint_custom_uv(mode, os.path.join(out_dir, "body.png"))

    # Copy girl hair from lily/mia for sakura_c (tinted jet black), or kip_c hair for hiro_c
    accs = []
    if mode == "sakura":
        girl_src = os.path.join(ROOT, "assets", "avatars_classic", "lily")
        if not os.path.exists(os.path.join(girl_src, "avatar.json")):
            girl_src = os.path.join(ROOT, "assets", "avatars_classic", "mia")
        if os.path.exists(os.path.join(girl_src, "avatar.json")):
            gav = json.load(open(os.path.join(girl_src, "avatar.json")))
            for a in gav.get("accessories", []):
                a2 = dict(a)
                a2["tint"] = [0.12, 0.12, 0.15]
                if a2.get("texture") and os.path.exists(os.path.join(girl_src, a2["texture"])):
                    tex_dst = f"ghair_{a2['texture']}"
                    im = Image.open(os.path.join(girl_src, a2["texture"])).convert("RGBA")
                    arr = np.asarray(im).copy()
                    arr[:, :, :3] = (arr[:, :, :3].astype(np.float32) * 0.14).astype(np.uint8)
                    Image.fromarray(arr, "RGBA").save(os.path.join(out_dir, tex_dst))
                    a2["texture"] = tex_dst
                accs.append(a2)
    else:
        kip_json = os.path.join(KIP_DIR, "avatar.json")
        if os.path.exists(kip_json):
            kav = json.load(open(kip_json))
            for a in kav.get("accessories", []):
                a2 = dict(a)
                if a2.get("texture") and os.path.exists(os.path.join(KIP_DIR, a2["texture"])):
                    tex_src = os.path.join(KIP_DIR, a2["texture"])
                    tex_dst = f"hair_{a2['texture']}"
                    Image.open(tex_src).convert("RGBA").save(os.path.join(out_dir, tex_dst))
                    a2["texture"] = tex_dst
                accs.append(a2)

    if mode == "sakura":
        accs.append(make_beanie_mesh(out_dir))
    else:
        accs.append(make_cat_ears_mesh(out_dir))

    # Draw matching @tsumazi base face (no constant blush)
    face_img = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    d = ImageDraw.Draw(face_img)
    if mode == "sakura":
        for cx in (340, 684):
            d.ellipse([cx - 80, 360, cx + 80, 520], fill=(255, 255, 255, 255), outline=(20, 15, 25, 255), width=12)
            d.ellipse([cx - 56, 385, cx + 56, 505], fill=(220, 55, 145, 255))
            d.ellipse([cx - 28, 415, cx + 28, 475], fill=(60, 10, 45, 255))
            d.ellipse([cx - 38, 395, cx - 10, 425], fill=(255, 255, 255, 240))
        d.line([(240, 330), (410, 295)], fill=(25, 20, 30, 255), width=16)
        d.line([(614, 295), (784, 330)], fill=(25, 20, 30, 255), width=16)
        d.arc([475, 650, 549, 700], 195, 345, fill=(30, 20, 25, 255), width=12)
    else:
        for cx in (340, 684):
            d.ellipse([cx - 78, 390, cx + 78, 515], fill=(255, 255, 255, 255), outline=(15, 15, 20, 255), width=12)
            d.ellipse([cx - 48, 405, cx + 48, 505], fill=(28, 28, 36, 255))
            d.ellipse([cx - 32, 415, cx - 10, 438], fill=(255, 255, 255, 230))
            d.line([(cx - 88, 405), (cx + 88, 405)], fill=(15, 15, 20, 255), width=22)
        d.line([(470, 665), (554, 660)], fill=(25, 20, 25, 255), width=12)
    face_img.save(os.path.join(out_dir, "face.png"))

    parts = json.loads(json.dumps(kai["parts"]))
    parts["Head"]["color"] = [round(float(x), 4) for x in hex01("#F6D0BC")]
    with open(os.path.join(out_dir, "avatar.json"), "w") as f:
        json.dump(dict(name=name, rig="R6", height=1.0, parts=parts, accessories=accs), f)
    print(f"Built custom @tsumazi avatar {name} ({len(accs)} accessories)")


build_tsumazi_avatar("sakura_c", "sakura")
build_tsumazi_avatar("hiro_c", "hiro")
