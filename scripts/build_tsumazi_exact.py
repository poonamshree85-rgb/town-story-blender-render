"""Build exact @tsumazi R6 characters with AI-GENERATED blazer/shirt/tie/uniform textures + enlarged-mouth dark eyes."""
import json
import os
import shutil
import numpy as np
from PIL import Image

ROOT = os.path.abspath("upstream")
AV_ROOT = os.path.join(ROOT, "assets", "avatars_classic")
AI_DIR = os.path.abspath("ai_assets")
GEN_FACES = os.path.join(ROOT, "assets", "generated", "faces")
os.makedirs(GEN_FACES, exist_ok=True)
kai = json.load(open(os.path.join(AV_ROOT, "kai", "avatar.json")))


def hex01(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def make_cat_ears():
    verts, norms, uvs, faces = [], [], [], []
    for side in (-1.0, 1.0):
        base = len(verts)
        bx, by, bz = side * 0.44, 0.56, -0.04
        verts.extend([
            [bx - 0.16, by, bz + 0.14], [bx + 0.16, by, bz + 0.14],
            [bx + 0.14, by, bz - 0.16], [bx - 0.14, by, bz - 0.16],
            [bx + side * 0.06, by + 0.40, bz],
        ])
        norms.extend([[0, 0.5, -0.8], [0, 0.5, -0.8], [0, 0.5, 0.8], [0, 0.5, 0.8], [0, 1, 0]])
        uvs.extend([[0, 0], [1, 0], [1, 1], [0, 1], [0.5, 0.5]])
        for i in range(4):
            faces.append([base + i, base + (i + 1) % 4, base + 4])
    return verts, norms, uvs, faces


def paint_ai_uniform(mode, ai_tex_path, out_path):
    """Map AI-generated blazer/shirt/tie/uniform swatch cleanly onto kai's R6 Torso UV + matched sleeves/pants/shoes."""
    W, H = 1024, 512
    img = np.zeros((H, W, 3)); filled = np.zeros((H, W), dtype=bool)
    sw = np.asarray(Image.open(ai_tex_path).convert("RGB"), dtype=np.float64) / 255.0
    sh, sw_w = sw.shape[:2]

    skin = hex01("#F6DFCE")
    navy = hex01("#182C54")
    white = hex01("#F5F4F0")
    pants = hex01("#6B7785")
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
                # Sample AI-generated swatch directly onto front face (-z normal) & clean wool/cloth on sides/back!
                u_s = np.clip((px + 1.0) / 2.0, 0.0, 0.999)
                v_s = np.clip((1.0 - py) / 2.0, 0.0, 0.999)
                # Flip x on front face so lapels/tie face camera cleanly left-to-right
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
                    # Sample pleated skirt lower half of tex_hana_uniform.png on front/back legs!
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
            img[yy + ya, xx + xa] = col * (1.0 - 0.05 * (1 - (py + 1) / 2))[:, None]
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
                dst_tex = f"th_{src_avatar}_{a2['texture']}"
                arr = np.asarray(Image.open(os.path.join(src_dir, a2["texture"])).convert("RGBA")).astype(np.float32)
                for c in range(3):
                    arr[:, :, c] = np.clip(arr[:, :, c] * tint_rgb[c], 0, 255)
                Image.fromarray(arr.astype(np.uint8), "RGBA").save(os.path.join(out_dir, dst_tex))
                a2["texture"] = dst_tex
            accs.append(a2)
    return accs


for name, mode, tex_fn, hair_src, tint, eye_file, add_ears in (
    ("tsumazi_kuro", "kuro", "tex_kuro_blazer.png",  "remy", (0.14, 0.14, 0.18), "kuro_eyes.png", True),
    ("tsumazi_ren",  "ren",  "tex_ren_blazer.png",   "jax",  (0.76, 0.56, 0.44), "ren_eyes.png",  False),
    ("tsumazi_hana", "hana", "tex_hana_uniform.png", "lily", (0.44, 0.28, 0.22), "hana_eyes.png", False),
):
    out_dir = os.path.join(AV_ROOT, name)
    os.makedirs(out_dir, exist_ok=True)
    ai_tex = os.path.join(AI_DIR, tex_fn)
    skin = paint_ai_uniform(mode, ai_tex, os.path.join(out_dir, "body.png"))
    accs = copy_hair(out_dir, hair_src, tint)
    if add_ears:
        Image.new("RGBA", (64, 64), (16, 16, 22, 255)).save(os.path.join(out_dir, "catears.png"))
        v, n, u, f_l = make_cat_ears()
        accs.append({"id": 9301, "name": "CatEars", "part": "Head", "texture": "catears.png",
                     "tint": [1, 1, 1], "verts": v, "normals": n, "uvs": u, "faces": f_l})
    eye_src = os.path.join(AI_DIR, eye_file)
    if os.path.exists(eye_src):
        shutil.copyfile(eye_src, os.path.join(out_dir, "face.png"))
    parts = json.loads(json.dumps(kai["parts"]))
    parts["Head"]["color"] = [round(float(x), 4) for x in skin]
    with open(os.path.join(out_dir, "avatar.json"), "w") as f:
        json.dump(dict(name=name, rig="R6", height=1.0, parts=parts, accessories=accs), f)
    print(f"Built AI-uniform @tsumazi avatar {name} ({tex_fn}, eyes={eye_file})")


for dst_n, src_n in (
    ("neutral.png", "kuro_eyes.png"),
    ("talk.png", "kuro_eyes.png"),
    ("deadpan.png", "kuro_eyes.png"),
    ("side_eye.png", "kuro_eyes.png"),
    ("smug.png", "ren_eyes.png"),
    ("grin.png", "ren_eyes.png"),
    ("happy.png", "hana_happy.png"),
    ("blush_smile.png", "hana_happy.png"),
    ("shy.png", "hana_happy.png"),
    ("love.png", "hana_eyes.png"),
):
    sp = os.path.join(AI_DIR, src_n)
    if os.path.exists(sp):
        shutil.copyfile(sp, os.path.join(GEN_FACES, dst_n))
print("Overwrote generated/faces/ with exact dark smoky @tsumazi eyes!")
