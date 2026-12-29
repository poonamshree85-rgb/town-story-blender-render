
def apply_black_face_mask(face_path):
    from PIL import ImageDraw
    im = Image.open(face_path).convert("RGBA")
    W, H = im.size
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # Contoured lower-face pleated black cloth mask (covers nose bridge to chin, leaves eyes 100% sharp!)
    top_y = int(H * 0.54)
    bot_y = int(H * 0.96)
    x_l = int(W * 0.14)
    x_r = int(W * 0.86)
    # Main dark charcoal cloth body
    poly = [
        (x_l, top_y + int(H * 0.04)),
        (W // 2, top_y - int(H * 0.03)),
        (x_r, top_y + int(H * 0.04)),
        (x_r - int(W * 0.05), bot_y - int(H * 0.03)),
        (W // 2, bot_y + int(H * 0.01)),
        (x_l + int(W * 0.05), bot_y - int(H * 0.03)),
    ]
    d.polygon(poly, fill=(22, 23, 30, 255))
    # Subtle center vertical seam + horizontal pleats matching @tsumazi mask look
    d.line([(W // 2, top_y - int(H * 0.02)), (W // 2, bot_y)], fill=(12, 13, 18, 255), width=max(2, W // 128))
    for frac in (0.64, 0.74, 0.84):
        py = int(H * frac)
        d.line([(x_l + int(W * 0.04), py), (x_r - int(W * 0.04), py)], fill=(38, 40, 50, 220), width=max(2, W // 180))
        d.line([(x_l + int(W * 0.04), py + 3), (x_r - int(W * 0.04), py + 3)], fill=(10, 10, 14, 220), width=max(2, W // 200))
    # Soft dark border hem
    d.line(poly + [poly[0]], fill=(10, 10, 14, 255), width=max(2, W // 120))
    # Ear loop straps
    for sx, ex in ((x_l, 0), (x_r, W)):
        d.line([(sx, top_y + int(H * 0.08)), (ex, top_y + int(H * 0.02))], fill=(26, 28, 34, 255), width=max(3, W // 90))
        d.line([(sx, bot_y - int(H * 0.14)), (ex, bot_y - int(H * 0.24))], fill=(26, 28, 34, 255), width=max(3, W // 90))
    Image.alpha_composite(im, ov).save(face_path)

"""Build 4 Yandere R6 avatars (yandere_aven, yandere_stalker, yandere_rose, yandere_police) for native 24fps town-story-engine."""
import json
import os
import shutil
import numpy as np
from PIL import Image

ROOT = os.path.abspath("upstream")
AI_DIR = os.path.abspath("ai_assets")
AV_ROOT = os.path.join(ROOT, "assets", "avatars_classic")
kai = json.load(open(os.path.join(AV_ROOT, "kai", "avatar.json")))


def hex01(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def paint_outfit(mode, ai_tex_path, out_path):
    W, H = 1024, 512
    img = np.zeros((H, W, 3)); filled = np.zeros((H, W), dtype=bool)
    sw = np.asarray(Image.open(ai_tex_path).convert("RGB"), dtype=np.float64) / 255.0 if (ai_tex_path and os.path.exists(ai_tex_path)) else None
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
                    badge = (px > 0.25) & (px < 0.55) & (py > 0.18) & (py < 0.48) & (nrm[:, 2] < -0.5)
                    col[badge] = hex01("#DCE4F0")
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
                    if sw is not None:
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
                dst_tex = f"yn_{src_avatar}_{a2['texture']}"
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
    skin = paint_outfit(mode, tp, os.path.join(out_dir, "body.png"))
    accs = copy_hair(out_dir, hair_src, tint)
    eye_src = os.path.join(AI_DIR, eye_file)
    if os.path.exists(eye_src):
        shutil.copyfile(eye_src, os.path.join(out_dir, "face.png"))
    parts = json.loads(json.dumps(kai["parts"]))
    parts["Head"]["color"] = [round(float(x), 4) for x in skin]
    with open(os.path.join(out_dir, "avatar.json"), "w") as f:
        json.dump(dict(name=name, rig="R6", height=1.0, parts=parts, accessories=accs), f)
    if name == "yandere_stalker" and os.path.exists(os.path.join(out_dir, "face.png")):
        apply_black_face_mask(os.path.join(out_dir, "face.png"))
    print(f"Built native Yandere avatar {name}")
