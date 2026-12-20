"""Build 26 glossy MINA/THEO-style anime faces (7 existing + 19 new) using the 4 AI-generated base decals."""
import math
import os
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont

V4_DIR = os.path.join("assets", "v4_faces")
OUT_DIR = os.path.join("upstream", "assets", "generated", "faces")
os.makedirs(OUT_DIR, exist_ok=True)


def load_base(name):
    return Image.open(os.path.join(V4_DIR, f"v4_{name}.png")).convert("RGBA")


def crop_eyes_and_mouth(im):
    # v4_neutral/shock/cry/sparkle are 1024x1024 transparent RGBA centered around y=500
    # Clear mouth area (y > 600) or brow area (y < 410) when remixing
    arr = np.array(im).copy()
    return Image.fromarray(arr, "RGBA")


def clear_region(im, x0, y0, x1, y1):
    arr = np.array(im).copy()
    arr[y0:y1, x0:x1, 3] = 0
    return Image.fromarray(arr, "RGBA")


def draw_heart(d, cx, cy, size, fill, outline=None, width=4):
    pts = []
    for i in range(60):
        t = i * 2 * math.pi / 60
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * size / 16.0, cy + y * size / 16.0))
    d.polygon(pts, fill=fill, outline=outline)


def draw_star(d, cx, cy, r_out, r_in, fill, outline=None):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=fill, outline=outline)


def draw_sweat(d, cx, cy, s=1.0):
    pts = [(cx, cy - 36 * s), (cx + 22 * s, cy + 8 * s), (cx, cy + 28 * s), (cx - 22 * s, cy + 8 * s)]
    d.polygon(pts, fill=(135, 215, 255, 240), outline=(45, 110, 185, 255))
    d.ellipse([cx - 20 * s, cy - 4 * s, cx + 20 * s, cy + 32 * s], fill=(135, 215, 255, 240), outline=(45, 110, 185, 255), width=4)
    d.ellipse([cx - 10 * s, cy + 2 * s, cx - 2 * s, cy + 16 * s], fill=(255, 255, 255, 240))


def add_blush_lines(d, heavy=False):
    col = (255, 105, 145, 175 if heavy else 120)
    lcol = (235, 70, 110, 220 if heavy else 185)
    for cx in (285, 739):
        d.ellipse([cx - 82, 560, cx + 82, 622], fill=col)
        for dx in (-34, 0, 34):
            d.line([(cx + dx - 10, 608), (cx + dx + 10, 578)], fill=lcol, width=7)


def add_angry_tint(im, strength=110):
    ov = Image.new("RGBA", (1024, 1024), (240, 72, 72, strength))
    return Image.alpha_composite(ov, im)


def make_all_26():
    base_n = load_base("neutral")
    base_s = load_base("shock")
    base_c = load_base("cry")
    base_sp = load_base("sparkle")

    # Isolated eyes (no brows/mouth) from neutral & shock & sparkle
    eyes_n = clear_region(clear_region(base_n, 0, 0, 1024, 415), 0, 600, 1024, 1024)
    eyes_s = clear_region(clear_region(base_s, 0, 0, 1024, 385), 0, 600, 1024, 1024)
    eyes_sp = clear_region(clear_region(base_sp, 0, 0, 1024, 405), 0, 595, 1024, 1024)

    faces = {}

    # === 7 EXISTING ===
    faces["neutral"] = base_n.copy()
    faces["shock"] = base_s.copy()
    faces["cry"] = base_c.copy()
    faces["sparkle"] = base_sp.copy()

    im = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    im.alpha_composite(eyes_n)
    d = ImageDraw.Draw(im)
    d.line([(215, 345), (415, 420)], fill=(28, 16, 22, 255), width=20)
    d.line([(809, 345), (609, 420)], fill=(28, 16, 22, 255), width=20)
    d.rounded_rectangle([455, 635, 569, 695], radius=22, fill=(210, 68, 82, 255), outline=(28, 16, 22, 255), width=12)
    faces["angry"] = add_angry_tint(im, 95)

    im = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    add_blush_lines(d, False)
    d.line([(245, 430), (388, 476), (245, 522)], fill=(28, 18, 28, 255), width=22)
    d.line([(779, 430), (636, 476), (779, 522)], fill=(28, 18, 28, 255), width=22)
    d.rounded_rectangle([415, 610, 609, 692], radius=28, fill=(255, 255, 255, 255), outline=(28, 18, 24, 255), width=12)
    d.line([(425, 651), (599, 651)], fill=(175, 175, 192, 255), width=6)
    faces["laugh"] = im

    im = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for cx in (325, 699):
        d.ellipse([cx - 96, 395, cx + 96, 565], fill=(255, 255, 255, 255), outline=(24, 18, 28, 255), width=12)
        for r in (66, 42, 18):
            d.arc([cx - r, 480 - r, cx + r, 480 + r], 0, 305, fill=(32, 24, 42, 255), width=10)
    d.line([(435, 668), (474, 646), (512, 668), (550, 646), (589, 668)], fill=(28, 18, 24, 255), width=12)
    faces["dizzy"] = im

    # === 19 NEW EXPRESSIVE MINA/THEO-STYLE FACES ===
    # 1. smug
    im = clear_region(eyes_n.copy(), 0, 0, 1024, 468)
    d = ImageDraw.Draw(im)
    for cx in (335, 689):
        d.line([(cx - 102, 468), (cx + 102, 468)], fill=(24, 16, 26, 255), width=22)
    d.line([(235, 412), (415, 395)], fill=(28, 18, 28, 255), width=15)
    d.line([(610, 410), (790, 385)], fill=(28, 18, 28, 255), width=15)
    d.arc([445, 608, 595, 682], 12, 150, fill=(28, 18, 24, 255), width=13)
    faces["smug"] = im

    # 2. sob (squeezed shut eyes + twin waterfall tears)
    im = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for cx in (325, 699):
        d.rounded_rectangle([cx - 56, 515, cx + 56, 805], radius=24, fill=(130, 210, 255, 215), outline=(65, 145, 225, 235), width=6)
        d.line([(cx - 32, 535), (cx - 32, 775)], fill=(230, 248, 255, 225), width=10)
    d.line([(235, 435), (395, 478), (235, 512)], fill=(26, 16, 26, 255), width=22)
    d.line([(789, 435), (629, 478), (789, 512)], fill=(26, 16, 26, 255), width=22)
    d.line([(225, 390), (410, 338)], fill=(26, 16, 26, 255), width=16)
    d.line([(799, 390), (614, 338)], fill=(26, 16, 26, 255), width=16)
    d.rounded_rectangle([438, 622, 586, 705], radius=34, fill=(220, 88, 105, 255), outline=(28, 18, 24, 255), width=12)
    d.chord([448, 668, 576, 718], 180, 360, fill=(255, 150, 160, 255))
    faces["sob"] = im

    # 3. shy
    im = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    add_blush_lines(d, True)
    for cx in (325, 699):
        d.arc([cx - 88, 452, cx + 88, 536], 10, 170, fill=(26, 16, 26, 255), width=20)
    d.line([(245, 398), (400, 378)], fill=(28, 18, 28, 255), width=12)
    d.line([(624, 378), (779, 398)], fill=(28, 18, 28, 255), width=12)
    d.arc([484, 642, 540, 678], 195, 345, fill=(32, 18, 24, 255), width=11)
    faces["shy"] = im

    # 4. sleepy
    im = clear_region(eyes_n.copy(), 0, 0, 1024, 488)
    d = ImageDraw.Draw(im)
    for cx in (335, 689):
        d.line([(cx - 98, 488), (cx + 98, 488)], fill=(28, 18, 28, 255), width=20)
        d.arc([cx - 72, 415, cx + 72, 465], 195, 345, fill=(95, 75, 105, 165), width=8)
    d.ellipse([488, 634, 536, 686], fill=(225, 115, 130, 255), outline=(28, 18, 24, 255), width=11)
    faces["sleepy"] = im

    # 5. side_eye (glance left + flat mouth)
    im = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for cx in (325, 699):
        d.rounded_rectangle([cx - 98, 432, cx + 98, 538], radius=40, fill=(255, 255, 255, 255), outline=(24, 16, 26, 255), width=14)
        d.ellipse([cx - 90, 440, cx + 6, 532], fill=(108, 66, 185, 255))
        d.ellipse([cx - 64, 462, cx - 20, 508], fill=(32, 16, 64, 255))
        d.ellipse([cx - 76, 448, cx - 50, 474], fill=(255, 255, 255, 245))
        d.line([(cx - 108, 436), (cx + 108, 436)], fill=(22, 14, 26, 255), width=22)
    d.line([(235, 392), (415, 392)], fill=(26, 18, 26, 255), width=15)
    d.line([(610, 392), (790, 392)], fill=(26, 18, 26, 255), width=15)
    d.line([(472, 656), (552, 656)], fill=(28, 18, 24, 255), width=13)
    faces["side_eye"] = im

    # 6. wink (left winking, right glossy sparkle eye!)
    im = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    right_eye = clear_region(eyes_sp.copy(), 0, 0, 512, 1024)
    im.alpha_composite(right_eye)
    d = ImageDraw.Draw(im)
    add_blush_lines(d, False)
    d.arc([238, 438, 422, 535], 190, 350, fill=(24, 16, 26, 255), width=24)
    d.line([(615, 378), (788, 360)], fill=(28, 18, 28, 255), width=14)
    d.chord([445, 608, 579, 696], 0, 180, fill=(220, 92, 110, 255), outline=(28, 18, 24, 255), width=12)
    d.ellipse([484, 658, 540, 698], fill=(255, 152, 168, 255))
    faces["wink"] = im

    # 7. grin (glossy eyes + huge toothy grin)
    im = eyes_n.copy()
    d = ImageDraw.Draw(im)
    d.line([(235, 386), (405, 362)], fill=(28, 18, 28, 255), width=14)
    d.line([(619, 362), (789, 386)], fill=(28, 18, 28, 255), width=14)
    d.rounded_rectangle([404, 616, 620, 696], radius=34, fill=(255, 255, 255, 255), outline=(28, 18, 24, 255), width=13)
    d.line([(412, 656), (612, 656)], fill=(180, 180, 200, 255), width=6)
    faces["grin"] = im

    # 8. furious (bright red face + fire brows + yelling mouth)
    im = eyes_s.copy()
    d = ImageDraw.Draw(im)
    d.line([(195, 315), (425, 425)], fill=(22, 10, 14, 255), width=26)
    d.line([(829, 315), (599, 425)], fill=(22, 10, 14, 255), width=26)
    d.rounded_rectangle([418, 624, 606, 720], radius=24, fill=(185, 38, 52, 255), outline=(22, 10, 14, 255), width=14)
    d.rectangle([432, 634, 592, 654], fill=(255, 255, 255, 255))
    d.rectangle([432, 692, 592, 710], fill=(255, 255, 255, 255))
    faces["furious"] = add_angry_tint(im, 130)

    # 9. scream
    im = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for cx in (325, 699):
        d.ellipse([cx - 102, 378, cx + 102, 565], fill=(255, 255, 255, 255), outline=(22, 16, 26, 255), width=14)
        d.ellipse([cx - 20, 452, cx + 20, 492], fill=(22, 16, 26, 255))
    d.line([(215, 322), (398, 290)], fill=(22, 16, 26, 255), width=16)
    d.line([(809, 322), (626, 290)], fill=(22, 16, 26, 255), width=16)
    d.rounded_rectangle([422, 605, 602, 745], radius=42, fill=(215, 65, 82, 255), outline=(22, 16, 26, 255), width=14)
    draw_sweat(d, 825, 385, 1.1)
    faces["scream"] = im

    # 10. worried
    im = eyes_n.copy()
    d = ImageDraw.Draw(im)
    d.line([(235, 395), (412, 342)], fill=(28, 18, 28, 255), width=16)
    d.line([(789, 395), (612, 342)], fill=(28, 18, 28, 255), width=16)
    d.arc([458, 652, 566, 706], 195, 345, fill=(28, 18, 24, 255), width=13)
    draw_sweat(d, 808, 412, 1.0)
    faces["worried"] = im

    # 11. nervous
    im = eyes_s.copy()
    d = ImageDraw.Draw(im)
    d.line([(235, 355), (402, 330)], fill=(28, 18, 28, 255), width=14)
    d.line([(789, 355), (622, 330)], fill=(28, 18, 28, 255), width=14)
    d.line([(435, 658), (474, 642), (512, 658), (550, 642), (589, 658)], fill=(28, 18, 24, 255), width=12)
    draw_sweat(d, 818, 395, 1.05)
    draw_sweat(d, 206, 425, 0.8)
    faces["nervous"] = im

    # 12. heart_eyes
    im = eyes_sp.copy()
    d = ImageDraw.Draw(im)
    add_blush_lines(d, True)
    for cx in (348, 676):
        draw_heart(d, cx, 495, 42, (255, 72, 145, 255), (255, 235, 245, 255))
    d.chord([448, 616, 576, 696], 0, 180, fill=(235, 92, 118, 255), outline=(28, 18, 24, 255), width=12)
    faces["heart_eyes"] = im

    # 13. star_struck
    im = eyes_sp.copy()
    d = ImageDraw.Draw(im)
    for cx in (348, 676):
        draw_star(d, cx, 495, 48, 22, (255, 222, 55, 255), (145, 85, 0, 255))
    d.chord([432, 614, 592, 704], 0, 180, fill=(235, 88, 108, 255), outline=(28, 18, 24, 255), width=12)
    faces["star_struck"] = im

    # 14. blush_smile
    im = eyes_n.copy()
    d = ImageDraw.Draw(im)
    add_blush_lines(d, True)
    d.arc([458, 618, 566, 676], 15, 165, fill=(28, 18, 24, 255), width=13)
    faces["blush_smile"] = im

    # 15. eyebrow_raise
    im = eyes_n.copy()
    d = ImageDraw.Draw(im)
    d.arc([230, 342, 412, 422], 195, 345, fill=(26, 16, 26, 255), width=16)
    d.line([(618, 412), (795, 412)], fill=(26, 16, 26, 255), width=16)
    d.line([(468, 656), (562, 646)], fill=(28, 18, 24, 255), width=13)
    faces["eyebrow_raise"] = im

    # 16. pout
    im = eyes_n.copy()
    d = ImageDraw.Draw(im)
    add_blush_lines(d, False)
    d.line([(235, 392), (408, 412)], fill=(28, 18, 28, 255), width=16)
    d.line([(789, 392), (616, 412)], fill=(28, 18, 28, 255), width=16)
    d.arc([482, 654, 542, 690], 190, 350, fill=(28, 18, 24, 255), width=14)
    faces["pout"] = im

    # 17. confused
    im = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    left_big = clear_region(eyes_s.copy(), 512, 0, 1024, 1024)
    right_sq = clear_region(clear_region(eyes_n.copy(), 0, 0, 512, 1024), 0, 0, 1024, 468)
    im.alpha_composite(left_big)
    im.alpha_composite(right_sq)
    d = ImageDraw.Draw(im)
    d.line([(618, 468), (802, 468)], fill=(24, 16, 26, 255), width=20)
    d.arc([238, 326, 418, 396], 195, 345, fill=(26, 16, 26, 255), width=15)
    d.line([(454, 662), (492, 646), (530, 662), (568, 646)], fill=(28, 18, 24, 255), width=13)
    faces["confused"] = im

    # 18. deadpan
    im = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for cx in (335, 689):
        d.ellipse([cx - 28, 456, cx + 28, 512], fill=(24, 18, 28, 255))
    d.line([(458, 656), (566, 656)], fill=(24, 18, 28, 255), width=14)
    faces["deadpan"] = im

    # 19. determined
    im = eyes_sp.copy()
    d = ImageDraw.Draw(im)
    d.line([(215, 355), (415, 418)], fill=(22, 14, 26, 255), width=22)
    d.line([(809, 355), (609, 418)], fill=(22, 14, 26, 255), width=22)
    d.arc([452, 622, 578, 678], 10, 148, fill=(28, 18, 24, 255), width=14)
    faces["determined"] = im

    assert len(faces) == 26, f"Expected 26 faces, got {len(faces)}"

    # Save all 26 transparent PNGs
    for name, im in faces.items():
        im.save(os.path.join(OUT_DIR, f"{name}.png"))

    # Build visual proof sheet on warm Roblox skin background so every face shows clearly!
    cols, rows = 6, 5
    tw, th = 220, 220
    sheet = Image.new("RGB", (cols * tw, rows * th), (242, 238, 248))
    sd = ImageDraw.Draw(sheet)
    skin_bg = Image.new("RGBA", (1024, 1024), (245, 206, 178, 255))

    for i, (name, im) in enumerate(faces.items()):
        card = Image.alpha_composite(skin_bg.copy(), im).convert("RGB").resize((tw - 10, th - 28), Image.LANCZOS)
        x = (i % cols) * tw + 5
        y = (i // cols) * th + 22
        sheet.paste(card, (x, y))
        sd.rectangle([x, y - 20, x + tw - 10, y], fill=(32, 26, 48))
        sd.text((x + 6, y - 16), f"{i+1}. {name}", fill=(255, 228, 110))

    proof_path = os.path.join(OUT_DIR, "..", "all_26_faces_proof.png")
    sheet.save(proof_path)
    print(f"Built {len(faces)} faces & saved proof sheet: {proof_path}")


if __name__ == "__main__":
    make_all_26()

ALIASES = {"talk": "neutral", "happy": "blush_smile", "love": "heart_eyes", "blushing": "shy", "sad": "cry"}
for dst_a, src_a in ALIASES.items():
    sp = os.path.join(OUT_DIR, f"{src_a}.png")
    if os.path.exists(sp):
        shutil.copyfile(sp, os.path.join(OUT_DIR, f"{dst_a}.png"))

AV_ROOT = os.path.join("upstream", "assets", "avatars_classic")
BASE_MAP = {
    "sakura_c": "sparkle", "hiro_c": "neutral", "remy": "neutral",
    "mom_c": "neutral", "red": "smug", "kai": "grin",
    "lily": "blush_smile", "grandma": "neutral", "mayor": "eyebrow_raise", "lunchlady": "happy",
    "leo_v4": "smug", "mina_v4": "sparkle", "captain_v4": "determined",
    "chef_v4": "grin", "wizard_v4": "star_struck",
}
for av_name, face_key in BASE_MAP.items():
    av_dir = os.path.join(AV_ROOT, av_name)
    src = os.path.join(OUT_DIR, f"{face_key}.png")
    if os.path.isdir(av_dir) and os.path.exists(src):
        shutil.copyfile(src, os.path.join(av_dir, "face.png"))
print("Installed all 26 anime faces + aliases + base avatar faces!")
