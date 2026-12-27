"""Build exact @tsumazi uniform R6 characters: tsumazi_kuro, tsumazi_ren, tsumazi_hana."""
import json
import os
import shutil
import numpy as np
from PIL import Image

ROOT = os.path.abspath("upstream")
AV_ROOT = os.path.join(ROOT, "assets", "avatars_classic")
EYE_DIR = os.path.join("assets", "tsumazi_exact")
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


def paint_uniform(mode, out_path):
    """Paint exact Shirahana High School uniform onto kai's R6 UVs."""
    W, H = 1024, 512
    img = np.zeros((H, W, 3)); filled = np.zeros((H, W), dtype=bool)
    skin = hex01("#F4E2D3")
    navy = hex01("#182C54")       # exact navy Japanese blazer
    navy_d = hex01("#111F3D")     # blazer seam / shadow
    white = hex01("#F7F6F2")      # crisp white shirt + lapel piping
    sage = hex01("#8EA98C")       # exact sage-green tie & bow!
    pants = hex01("#6F7B88")      # slate-grey school trousers
    brass = hex01("#E3C26B")      # blazer buttons
    shoe_d = hex01("#2C1E1A")     # dark brown loafers
    shoe_w = hex01("#F2F4F7")     # white sneakers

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
                if mode == "kuro":
                    # Buttoned navy blazer + white lapel piping + white V-shirt + sage tie + 2 brass buttons
                    col[:] = navy
                    v_shirt = (py > 0.25) & (np.abs(px) < 0.16 + 0.34 * ((py - 0.25) / 0.75))
                    col[v_shirt] = white
                    # Crisp white lapel edge piping
                    lapel = (py > 0.22) & (np.abs(np.abs(px) - (0.17 + 0.36 * ((py - 0.25) / 0.75))) < 0.032)
                    col[lapel] = white
                    # Sage-green skinny tie
                    tie = (np.abs(px) < 0.075) & (py > 0.22) & (py < 0.92)
                    col[tie] = sage
                    # 2 brass buttons
                    for by in (-0.12, -0.36):
                        col[(np.abs(px) < 0.055) & (np.abs(py - by) < 0.055)] = brass
                elif mode == "ren":
                    # Unbuttoned navy blazer showing white shirt + sage tie down the front
                    col[:] = white
                    side_jacket = np.abs(px) > 0.34
                    col[side_jacket] = navy
                    lapel = (np.abs(np.abs(px) - 0.34) < 0.035)
                    col[lapel] = white
                    tie = (np.abs(px) < 0.075) & (py > -0.10) & (py < 0.92)
                    col[tie] = sage
                else:  # hana
                    # Navy sailor/pleated school dress + white blouse top + sage ribbon bow
                    col[:] = white
                    col[py < 0.15] = navy
                    # Subtle navy pleats
                    pleat = (py < 0.15) & ((np.floor((px + 1.0) * 5) % 2) == 0)
                    col[pleat] = navy_d
                    # Sage ribbon bow on chest
                    bow = (py > 0.35) & (py < 0.62) & (np.abs(px) < 0.28)
                    col[bow] = sage
                    col[(py > 0.43) & (py < 0.54) & (np.abs(px) < 0.08)] = hex01("#759273")

            elif "Arm" in p_key:
                if mode == "hana":
                    col[:] = white
                    col[py < -0.58] = skin
                else:
                    col[:] = navy
                    col[(py > -0.56) & (py < -0.50)] = white  # white sleeve cuff edge
                    col[py < -0.58] = skin

            else:  # Legs
                if mode == "hana":
                    col[:] = navy
                    pleat = (py > 0.22) & ((np.floor((px + 1.0) * 5) % 2) == 0)
                    col[pleat] = navy_d
                    col[(py <= 0.22) & (py > -0.35)] = skin
                    col[(py <= -0.35) & (py > -0.82)] = white
                    col[py <= -0.82] = shoe_d
                else:
                    col[:] = pants
                    # Center trouser seam shading
                    col[(np.abs(px) < 0.04)] = pants * 0.88
                    col[py < -0.82] = shoe_d if mode == "kuro" else shoe_w

            yy, xx = np.nonzero(mask)
            img[yy + ya, xx + xa] = col * (1.0 - 0.06 * (1 - (py + 1) / 2))[:, None]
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


for name, mode, hair_src, tint, eye_file, add_ears in (
    ("tsumazi_kuro", "kuro", "remy", (0.18, 0.18, 0.22), "kuro_eyes.png", True),
    ("tsumazi_ren",  "ren",  "jax",  (0.76, 0.56, 0.44), "ren_eyes.png",  False),
    ("tsumazi_hana", "hana", "lily", (0.44, 0.28, 0.22), "hana_eyes.png", False),
):
    out_dir = os.path.join(AV_ROOT, name)
    os.makedirs(out_dir, exist_ok=True)
    skin = paint_uniform(mode, os.path.join(out_dir, "body.png"))
    accs = copy_hair(out_dir, hair_src, tint)
    if add_ears:
        Image.new("RGBA", (64, 64), (16, 16, 22, 255)).save(os.path.join(out_dir, "catears.png"))
        v, n, u, f_l = make_cat_ears()
        accs.append({"id": 9301, "name": "CatEars", "part": "Head", "texture": "catears.png",
                     "tint": [1, 1, 1], "verts": v, "normals": n, "uvs": u, "faces": f_l})
    eye_src = os.path.join(EYE_DIR, eye_file)
    if os.path.exists(eye_src):
        shutil.copyfile(eye_src, os.path.join(out_dir, "face.png"))
    parts = json.loads(json.dumps(kai["parts"]))
    parts["Head"]["color"] = [round(float(x), 4) for x in skin]
    with open(os.path.join(out_dir, "avatar.json"), "w") as f:
        json.dump(dict(name=name, rig="R6", height=1.0, parts=parts, accessories=accs), f)
    print(f"Built exact @tsumazi avatar {name} ({len(accs)} accs, eyes={eye_file})")

# Install our 4 dark @tsumazi eye decals as engine expressions so mid-beat swaps stay dark & silky!
for dst_n, src_n in (
    ("neutral.png", "kuro_eyes.png"),
    ("talk.png", "kuro_eyes.png"),
    ("smug.png", "ren_eyes.png"),
    ("grin.png", "ren_eyes.png"),
    ("happy.png", "hana_happy.png"),
    ("blush_smile.png", "hana_happy.png"),
    ("love.png", "hana_eyes.png"),
    ("shy.png", "hana_happy.png"),
    ("deadpan.png", "kuro_eyes.png"),
    ("side_eye.png", "kuro_eyes.png"),
):
    sp = os.path.join(EYE_DIR, src_n)
    if os.path.exists(sp):
        shutil.copyfile(sp, os.path.join(GEN_FACES, dst_n))
print("Installed exact @tsumazi dark eyes into generated/faces!")
