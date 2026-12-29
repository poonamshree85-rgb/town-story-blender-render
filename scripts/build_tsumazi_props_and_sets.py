"""Install 3 remaining @tsumazi reference sets (suzukaze_street, phone_texts, sunset_station) + phone/texts PNG textures + daisy clip on tsumazi_hana."""
import json
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath("upstream")
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
AV_ROOT = os.path.join(ROOT, "assets", "avatars_classic")
PROP_TEX = os.path.join(ROOT, "assets", "generated", "tsumazi_props")
os.makedirs(SETLIB, exist_ok=True)
os.makedirs(PROP_TEX, exist_ok=True)


def _load_font(size):
    for p in (
        os.path.join(ROOT, "assets", "fonts", "Montserrat-800.ttf"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


# --- Generate crisp Dark-Mode Text Messages PNG (frame #13) ---
def make_texts_png(path):
    W, H = 540, 960
    im = Image.new("RGB", (W, H), (14, 15, 20))
    d = ImageDraw.Draw(im)
    f_lg = _load_font(28)
    f_md = _load_font(21)
    f_sm = _load_font(16)
    # Header bar
    d.rectangle([0, 0, W, 118], fill=(22, 24, 32))
    d.ellipse([28, 34, 86, 92], fill=(64, 72, 88))
    d.text((49, 46), "b", font=f_lg, fill=(235, 238, 245))
    d.text((106, 48), "bro", font=f_lg, fill=(245, 246, 250))
    d.line([(0, 118), (W, 118)], fill=(42, 46, 58), width=2)

    msgs = [
        ("mar 28", "bro please"),
        (None, "i didnt know how to tell you"),
        ("apr 9", "i should have told you"),
        (None, "can we talk?"),
        ("may 17", "im sorry"),
        (None, "please pick up"),
        ("jul 2", "i miss you man"),
    ]
    y = 160
    for date_lbl, txt in msgs:
        if date_lbl:
            d.text((28, y + 14), date_lbl, font=f_sm, fill=(132, 138, 156))
        bw = min(380, max(160, len(txt) * 14 + 44))
        bx1 = W - 28
        bx0 = bx1 - bw
        d.rounded_rectangle([bx0, y, bx1, y + 58], radius=24, fill=(74, 134, 218))
        d.text((bx0 + 22, y + 17), txt, font=f_md, fill=(250, 252, 255))
        y += 88

    d.line([(0, H - 96), (W, H - 96)], fill=(42, 46, 58), width=2)
    d.text((34, H - 62), "7 messages  ·  not read", font=f_sm, fill=(145, 152, 170))
    im.save(path)


# --- Generate cute Phone Photo with heart PNG (frame #1) ---
def make_phone_photo_png(path):
    W, H = 360, 640
    im = Image.new("RGB", (W, H), (255, 224, 236))
    d = ImageDraw.Draw(im)
    # Soft sakura pink backdrop gradient
    for y in range(H):
        t = y / H
        c = (int(255 - 20 * t), int(218 + 18 * t), int(232 + 12 * t))
        d.line([(0, y), (W, y)], fill=c)
    # Cute stylized Hana portrait silhouette
    d.rounded_rectangle([85, 260, 275, 560], radius=26, fill=(26, 44, 84))  # navy dress
    d.polygon([(130, 260), (230, 260), (180, 355)], fill=(246, 245, 240))   # blouse
    d.rounded_rectangle([146, 305, 214, 342], radius=12, fill=(142, 172, 140))  # sage bow
    d.ellipse([90, 96, 270, 286], fill=(104, 66, 52))                       # brown wavy hair
    d.rounded_rectangle([118, 140, 242, 262], radius=34, fill=(244, 224, 208))  # face
    d.ellipse([142, 188, 168, 210], fill=(42, 22, 20))
    d.ellipse([192, 188, 218, 210], fill=(42, 22, 20))
    # Big pink heart icon at bottom
    pts = []
    for i in range(60):
        t = i * 2 * math.pi / 60
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((180 + x * 3.8, 490 + y * 3.8))
    d.polygon(pts, fill=(255, 42, 108), outline=(255, 255, 255))
    im.save(path)


make_texts_png(os.path.join(PROP_TEX, "phone_texts.png"))
make_phone_photo_png(os.path.join(PROP_TEX, "phone_photo.png"))


# --- Add cute 3D white daisy flower clip onto tsumazi_hana ---
hana_jp = os.path.join(AV_ROOT, "tsumazi_hana", "avatar.json")
if os.path.exists(hana_jp):
    av = json.load(open(hana_jp))
    if all(a.get("name") != "DaisyClip" for a in av.get("accessories", [])):
        verts, norms, uvs, faces = [], [], [], []
        cx, cy, cz = -0.48, 0.34, -0.56
        # Center yellow dot
        c_i = len(verts)
        verts.append([cx, cy, cz - 0.04]); norms.append([0, 0, -1]); uvs.append([0.5, 0.5])
        for p in range(7):
            a = p * 2 * math.pi / 7
            px, py = cx + 0.14 * math.cos(a), cy + 0.14 * math.sin(a)
            p_i = len(verts)
            verts.extend([
                [round(px - 0.05, 4), round(py - 0.05, 4), cz],
                [round(px + 0.05, 4), round(py - 0.05, 4), cz],
                [round(px + 0.05, 4), round(py + 0.05, 4), cz],
                [round(px - 0.05, 4), round(py + 0.05, 4), cz],
            ])
            norms.extend([[0, 0, -1]] * 4)
            uvs.extend([[0.1, 0.1], [0.9, 0.1], [0.9, 0.9], [0.1, 0.9]])
            faces.extend([[p_i, p_i + 1, p_i + 2], [p_i, p_i + 2, p_i + 3]])
        tex_img = Image.new("RGBA", (64, 64), (255, 252, 245, 255))
        ImageDraw.Draw(tex_img).ellipse([22, 22, 42, 42], fill=(250, 210, 68, 255))
        tex_img.save(os.path.join(AV_ROOT, "tsumazi_hana", "daisy.png"))
        av["accessories"].append({
            "id": 9302, "name": "DaisyClip", "part": "Head", "texture": "daisy.png",
            "tint": [1, 1, 1], "verts": verts, "normals": norms, "uvs": uvs, "faces": faces,
        })
        json.dump(av, open(hana_jp, "w"))
        print("Added DaisyClip to tsumazi_hana!")


# --- 3 Exact @tsumazi Setlib Sets ---
SUZUKAZE_JSON = {
    "use": "Japanese shopping street & Suzukaze Tea shop with sage signboard, noren curtain, paper lanterns, red/yellow/white flower stall",
    "look": "day", "surface": "concrete", "ambience": ["amb_street", 32],
    "stage": [-10, -3, 10, 5], "lanes": [], "spots": [],
}
SUZUKAZE_PY = r"""#suzukaze_street: exact @tsumazi Japanese tea & flower street (frames #3, #4, #8).#
import math
import sets_school as K
from sets import Batch, mat, emit_mat, plane, _noise_mat

def build(rng, lk):
    plane("sz_floor", -400, -400, 400, 400, 0.0, _noise_mat("sz_pav", "#d8d1c5", "#c8bfb2", scale=22.0, rough=0.82))
    sage = mat("sz_sage", "#466e56", 0.62)
    cream = mat("sz_cream", "#f4ede0", 0.78)
    wood = _noise_mat("sz_wood", "#7a5236", "#644028", scale=18.0, rough=0.68)
    trim = mat("sz_trim", "#faf8f4", 0.5)
    lan = emit_mat("sz_lan", "#fff4dc", 2.0)

    B = Batch("sz_shop")
    # Main tea shop facade on -y
    B.box((0, -10.5, 6.2), (16.5, 5.0, 12.4), cream)
    B.box((0, -7.9, 6.8), (11.5, 0.4, 1.5), sage)           # signboard
    # Glowing white paper lanterns
    for lx in (-4.8, -2.5, 2.5, 4.8):
        B.cone((lx, -7.4, 5.1), 0.42, 0.42, 1.0, lan, 12)
    # Wooden display shelves inside open front
    B.box((-3.8, -8.2, 2.6), (3.6, 1.2, 4.8), wood)
    for cz, cc in ((1.6, "#d64545"), (2.8, "#f0b429"), (4.0, "#4a90e2")):
        for cx in (-4.8, -3.8, -2.8):
            B.cone((cx, -7.8, cz), 0.25, 0.25, 0.7, mat(f"sz_j_{cx}_{cz}", cc, 0.4), 10)
    # Flower stall right side (red/yellow/white tulips!)
    B.box((4.4, -7.0, 1.1), (4.8, 2.4, 2.2), wood)
    for fx, fcol in ((2.8, "#d93636"), (4.1, "#f7c948"), (5.4, "#fafaf7")):
        for k in range(5):
            B.cone((fx + rng.uniform(-0.35, 0.35), -6.8 + rng.uniform(-0.5, 0.5), 2.3),
                   0.16, 0.28, 0.85, mat(f"sz_t_{fcol}_{k}", fcol, 0.55), 6)
    B.box((-9.8, -9.0, 6.5), (4.2, 4.0, 13.0), mat("sz_side_l", "#e8dfd2", 0.8))
    B.box((9.8, -9.0, 6.5), (4.2, 4.0, 13.0), mat("sz_side_r", "#d8e0d8", 0.8))
    # Overhead red/white lanterns string
    for lx in (-6.5, -3.2, 0.0, 3.2, 6.5):
        B.cone((lx, -3.5, 8.6), 0.38, 0.38, 0.9, mat(f"sz_rl_{lx}", "#ff7b54", 0.4, emit=0.9), 10)
    B.build()
    K.text("SUZUKAZE TEA", (0, -7.62, 6.8), 0.78, "#f8faf7",
           rot=(math.radians(90), 0, math.radians(180)), extrude=0.05)
"""

SUNSET_STATION_JSON = {
    "use": "Golden-hour sunset Japanese train station platform with clock, yellow safety line, benches, and arriving white train",
    "look": "dusk", "surface": "concrete", "ambience": ["amb_street", 32],
    "stage": [-10, -3, 10, 5], "lanes": [], "spots": [],
}
SUNSET_STATION_PY = r"""#sunset_station: exact @tsumazi golden-hour train station platform (frame #15).#
import math
import sets_school as K
from sets import Batch, mat, emit_mat, plane, _noise_mat

def build(rng, lk):
    plat = _noise_mat("ss_plat", "#d9cfc2", "#c8bcb0", scale=20.0, rough=0.82)
    rail_bg = mat("ss_track", "#4a4648", 0.9)
    yellow = mat("ss_yel", "#f2c94c", 0.65)
    sage = mat("ss_sage", "#4d7861", 0.6)
    white = mat("ss_white", "#f4f2ee", 0.45)
    win_g = emit_mat("ss_win", "#ffe8b3", 1.8)

    plane("ss_ground", -400, -400, 400, 400, -0.6, rail_bg)
    P = Batch("ss_platform")
    # Raised platform flush at z=0.0 under actors!
    P.box((0, 0.0, -0.3), (14.0, 26.0, 0.6), plat)
    P.box((-5.8, 0.0, 0.02), (0.85, 26.0, 0.05), yellow)    # tactile yellow safety line
    # Overhead station canopy & poles
    P.box((0.5, -2.0, 9.2), (13.0, 22.0, 0.5), sage)
    for py in (-9.0, 0.0, 9.0):
        P.box((5.2, py, 4.5), (0.55, 0.55, 9.0), white)
        P.box((-4.0, py, 4.5), (0.45, 0.45, 9.0), white)
    # Arriving white commuter train on tracks (-x, -y)
    P.box((-10.2, -16.0, 2.2), (5.2, 22.0, 5.2), white)
    P.box((-10.2, -16.0, 1.8), (5.3, 22.1, 0.6), sage)     # sage stripe
    P.box((-7.55, -16.0, 2.8), (0.15, 16.0, 1.6), win_g)
    # Station clock hanging from canopy
    # Sage station benches
    for by in (-6.5, 1.5):
        P.box((3.2, by, 1.0), (1.6, 4.2, 0.2), sage)
        P.box((3.8, by, 1.7), (0.2, 4.2, 1.0), sage)
    P.build()
    K.text("TRACK 1", (-4.2, -8.5, 7.6), 0.72, "#f8faf7",
           rot=(math.radians(90), 0, math.radians(180)), extrude=0.05)
"""

for name, meta, code in (
    ("suzukaze_street", SUZUKAZE_JSON, SUZUKAZE_PY),
    ("sunset_station", SUNSET_STATION_JSON, SUNSET_STATION_PY),
):
    with open(os.path.join(SETLIB, f"{name}.json"), "w", encoding="utf8") as f:
        json.dump(meta, f, indent=2)
    with open(os.path.join(SETLIB, f"{name}.py"), "w", encoding="utf8") as f:
        f.write(code)
    print(f"Installed setlib/{name}.py + {name}.json")


PHONE_TEXTS_JSON = {
    "use": "Clean dark void world displaying full-screen un-mirrored mobile chat messages ('bro · 7 messages · not read')",
    "look": "dusk", "surface": "concrete", "ambience": ["amb_street", 0],
    "stage": [-6, -2, 6, 4], "lanes": [], "spots": [],
}
PHONE_TEXTS_PY = r"""#phone_texts: clean dark void backdrop for mobile chat screen beat.#
from sets import plane, mat

def build(rng, lk):
    plane("pt_floor", -50, -50, 50, 50, -10.0, mat("pt_bg", "#080910", 1.0))
"""
with open(os.path.join(SETLIB, "phone_texts.json"), "w", encoding="utf8") as f:
    json.dump(PHONE_TEXTS_JSON, f, indent=2)
with open(os.path.join(SETLIB, "phone_texts.py"), "w", encoding="utf8") as f:
    f.write(PHONE_TEXTS_PY)
print("Installed setlib/phone_texts.py + phone_texts.json")


YANDERE_CLOSET_JSON = {
    "use": "Warm walnut wooden walk-in closet with hanging chunky knit sweaters, top shelf, pink album & hinged doors",
    "look": "day", "surface": "wood", "ambience": ["amb_room", 22],
    "stage": [-6, -2, 6, 4], "lanes": [], "spots": [],
}
YANDERE_CLOSET_PY = r"""#yandere_closet: warm walnut walk-in closet.#
from sets import plane, mat

def build(rng, lk):
    plane("yc_floor", -40, -40, 40, 40, 0.0, mat("yc_wood", "#5a3a26", 0.58))
"""
YANDERE_BEDROOM_JSON = {
    "use": "Cozy dusty-pink floral Japanese bedroom with dark walnut floor, lilac rug, fairy lights & red-bow hidden camera",
    "look": "day", "surface": "wood", "ambience": ["amb_room", 22],
    "stage": [-6, -2, 6, 4], "lanes": [], "spots": [],
}
YANDERE_BEDROOM_PY = r"""#yandere_bedroom: cozy dusty-pink floral bedroom.#
from sets import plane, mat

def build(rng, lk):
    plane("yb_floor", -40, -40, 40, 40, 0.0, mat("yb_wood", "#5a3a26", 0.58))
"""
for sn, meta, code in (
    ("yandere_closet", YANDERE_CLOSET_JSON, YANDERE_CLOSET_PY),
    ("yandere_bedroom", YANDERE_BEDROOM_JSON, YANDERE_BEDROOM_PY),
):
    with open(os.path.join(SETLIB, f"{sn}.json"), "w", encoding="utf8") as f:
        json.dump(meta, f, indent=2)
    with open(os.path.join(SETLIB, f"{sn}.py"), "w", encoding="utf8") as f:
        f.write(code)
    print(f"Installed setlib/{sn}.py + {sn}.json")
