"""Build exact anime cast (Aven, Rose, Ren) from story-kit classic rigs + AI uniforms & locked eyes."""
import json
import os
import shutil
import numpy as np
from PIL import Image

AV_ROOT = os.path.abspath("story_kit/assets/avatars_classic")
OUT_ROOT = os.path.abspath("custom_avatars")
AI_DIR = os.path.abspath("ai_assets")
os.makedirs(OUT_ROOT, exist_ok=True)

kai = json.load(open(os.path.join(AV_ROOT, "kai", "avatar.json")))


def hex01(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def paint_ai_uniform(mode, ai_tex_path, out_path):
    """Map AI blazer/uniform texture onto kai R6 Torso UV + matched sleeves/pants/shoes with 8-pass dilation."""
    W, H = 1024, 512
    img = np.zeros((H, W, 3), dtype=np.float64)
    filled = np.zeros((H, W), dtype=bool)
    sw = np.asarray(Image.open(ai_tex_path).convert("RGB"), dtype=np.float64) / 255.0
    sh, sw_w = sw.shape[:2]

    skin = hex01("#F6DFCE")
    navy = hex01("#182C54")
    white = hex01("#F5F4F0")
    pants = hex01("#5D6978")
    shoe_d = hex01("#2C1E1A")
    shoe_w = hex01("#F2F4F7")

    for p_key in ("Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg"):
        part = kai["parts"][p_key]
        V, T, N = np.array(part["verts"]), np.array(part["uvs"]), np.array(part["normals"])
        P = T * np.array([W, H])
        for f in part["faces"]:
            (x0, y0), (x1, y1), (x2, y2) = P[f[0]], P[f[1]], P[f[2]]
            area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if abs(area) < 1e-9:
                continue
            xa = max(int(np.floor(min(x0, x1, x2))) - 1, 0)
            xb = min(int(np.ceil(max(x0, x1, x2))) + 1, W)
            ya = max(int(np.floor(min(y0, y1, y2))) - 1, 0)
            yb = min(int(np.ceil(max(y0, y1, y2))) + 1, H)
            if xa >= xb or ya >= yb:
                continue
            gx, gy = np.meshgrid(np.arange(xa, xb) + 0.5, np.arange(ya, yb) + 0.5)
            w1 = ((gx - x0) * (y2 - y0) - (x2 - x0) * (gy - y0)) / area
            w2 = ((x1 - x0) * (gy - y0) - (gx - x0) * (y1 - y0)) / area
            w0 = 1.0 - w1 - w2
            mask = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
            if not mask.any():
                continue
            pos = w0[mask, None] * V[f[0]] + w1[mask, None] * V[f[1]] + w2[mask, None] * V[f[2]]
            nrm = w0[mask, None] * N[f[0]] + w1[mask, None] * N[f[1]] + w2[mask, None] * N[f[2]]
            px, py = pos[:, 0], pos[:, 1]
            col = np.zeros((len(pos), 3), dtype=np.float64)

            if p_key == "Torso":
                u_s = np.clip((px + 1.0) / 2.0, 0.0, 0.999)
                v_s = np.clip((1.0 - py) / 2.0, 0.0, 0.999)
                ix = np.clip(((1.0 - u_s) * (sw_w - 1)).astype(int), 0, sw_w - 1)
                iy = np.clip((v_s * (sh - 1)).astype(int), 0, sh - 1)
                is_front = nrm[:, 2] < -0.5
                col[:] = white if mode == "hana" else navy
                if mode == "hana":
                    col[py < 0.05] = navy
                col[is_front] = sw[iy[is_front], ix[is_front]]
            elif "Arm" in p_key:
                col[:] = white if mode == "hana" else navy
                if mode != "hana":
                    col[(py > -0.56) & (py < -0.49)] = white
                col[py < -0.58] = skin
            else:
                if mode == "hana":
                    u_s = np.clip((px + 0.5) / 1.0, 0.0, 0.999)
                    v_s = np.clip(0.55 + (0.45 * (1.0 - (py - 0.15) / 0.85)), 0.55, 0.999)
                    ix = np.clip((u_s * (sw_w - 1)).astype(int), 0, sw_w - 1)
                    iy = np.clip((v_s * (sh - 1)).astype(int), 0, sh - 1)
                    col[:] = navy
                    skirt = py > 0.18
                    col[skirt] = sw[iy[skirt], ix[skirt]]
                    col[(py <= 0.18) & (py > -0.35)] = skin
                    col[(py <= -0.35) & (py > -0.82)] = white
                    col[py <= -0.82] = shoe_d
                else:
                    col[:] = pants
                    col[(np.abs(px) < 0.04)] = pants * 0.86
                    col[py < -0.82] = shoe_d if mode == "kuro" else shoe_w

            yy, xx = np.nonzero(mask)
            img[yy + ya, xx + xa] = col * (1.0 - 0.05 * (1.0 - (py + 1.0) / 2.0))[:, None]
            filled[yy + ya, xx + xa] = True

    # 8-pass UV island dilation prevents black seam/torso artifacts
    for _ in range(8):
        if filled.all():
            break
        acc = np.zeros_like(img)
        cnt = np.zeros(filled.shape, dtype=np.float64)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh_m = np.roll(filled, (dy, dx), (0, 1))
            acc += np.roll(img, (dy, dx), (0, 1)) * sh_m[:, :, None]
            cnt += sh_m
        new = (~filled) & (cnt > 0)
        img[new] = acc[new] / cnt[new][:, None]
        filled |= new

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
                dst_tex = f"hair_{src_avatar}_{a2['texture']}"
                arr = np.asarray(Image.open(os.path.join(src_dir, a2["texture"])).convert("RGBA")).astype(np.float32)
                for c in range(3):
                    arr[:, :, c] = np.clip(arr[:, :, c] * tint_rgb[c], 0, 255)
                Image.fromarray(arr.astype(np.uint8), "RGBA").save(os.path.join(out_dir, dst_tex))
                a2["texture"] = dst_tex
            accs.append(a2)
    return accs


for name, mode, tex_fn, hair_src, tint, eye_file in (
    ("tsumazi_kuro", "kuro", "tex_kuro_blazer.png",  "remy", (0.14, 0.14, 0.18), "kuro_eyes.png"),
    ("tsumazi_ren",  "ren",  "tex_ren_blazer.png",   "jax",  (0.76, 0.52, 0.38), "ren_eyes.png"),
    ("tsumazi_hana", "hana", "tex_hana_uniform.png", "lily", (0.42, 0.25, 0.20), "hana_eyes.png"),
):
    out_dir = os.path.join(OUT_ROOT, name)
    os.makedirs(out_dir, exist_ok=True)
    skin = paint_ai_uniform(mode, os.path.join(AI_DIR, tex_fn), os.path.join(out_dir, "body.png"))
    accs = copy_hair(out_dir, hair_src, tint)
    eye_src = os.path.join(AI_DIR, eye_file)
    shutil.copyfile(eye_src, os.path.join(out_dir, "face.png"))
    parts = json.loads(json.dumps(kai["parts"]))
    parts["Head"]["color"] = [round(float(x), 4) for x in skin]
    for pk in ("Head",):
        parts[pk]["texture"] = "face.png"
    with open(os.path.join(out_dir, "avatar.json"), "w") as f:
        json.dump(dict(name=name, rig="R6", height=1.0, parts=parts, accessories=accs), f)
    print(f"Built locked anime avatar: {name} | hair={hair_src} | eyes={eye_file}")
