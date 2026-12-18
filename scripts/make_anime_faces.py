"""Install generated MINA/THEO-style transparent v4 anime face decals into upstream/assets/generated/faces."""
import os
import shutil
from PIL import Image, ImageDraw

OUT_DIR = os.path.join("upstream", "assets", "generated", "faces")
V4_DIR = os.path.join("assets", "v4_faces")
os.makedirs(OUT_DIR, exist_ok=True)

MAPPING = {
    "neutral.png": "v4_neutral.png",
    "talk.png": "v4_neutral.png",
    "nervous.png": "v4_neutral.png",
    "shock.png": "v4_shock.png",
    "cry.png": "v4_cry.png",
    "sad.png": "v4_cry.png",
    "worried.png": "v4_cry.png",
    "love.png": "v4_sparkle.png",
    "blushing.png": "v4_sparkle.png",
    "happy.png": "v4_sparkle.png",
}

for dst_name, src_name in MAPPING.items():
    src = os.path.join(V4_DIR, src_name)
    dst = os.path.join(OUT_DIR, dst_name)
    if os.path.exists(src):
        shutil.copyfile(src, dst)

# Also draw crisp laugh (> <) & angry & dizzy in matching 1024x1024 scale
def draw_extra(path, style):
    img = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if style == "angry":
        d.rectangle([0, 0, 1024, 1024], fill=(235, 75, 75, 110))
        for cx in (320, 704):
            d.rounded_rectangle([cx - 90, 415, cx + 90, 525], radius=40, fill=(255, 255, 255, 255), outline=(20, 12, 16, 255), width=14)
            d.ellipse([cx - 50, 425, cx + 50, 520], fill=(165, 55, 185, 255))
            d.ellipse([cx - 22, 450, cx + 22, 495], fill=(25, 12, 35, 255))
            d.ellipse([cx - 32, 430, cx - 8, 454], fill=(255, 255, 255, 245))
        d.line([(215, 335), (415, 405)], fill=(20, 12, 16, 255), width=20)
        d.line([(809, 335), (609, 405)], fill=(20, 12, 16, 255), width=20)
        d.rounded_rectangle([465, 645, 559, 695], radius=22, fill=(210, 75, 85, 255), outline=(25, 15, 20, 255), width=12)
    elif style == "laugh":
        d.line([(245, 420), (380, 468), (245, 515)], fill=(25, 18, 28, 255), width=20)
        d.line([(779, 420), (644, 468), (779, 515)], fill=(25, 18, 28, 255), width=20)
        d.rounded_rectangle([425, 620, 599, 690], radius=26, fill=(255, 255, 255, 255), outline=(25, 18, 24, 255), width=12)
        d.line([(435, 655), (589, 655)], fill=(180, 180, 195, 255), width=6)
    elif style == "dizzy":
        for cx in (320, 704):
            d.ellipse([cx - 90, 395, cx + 90, 555], fill=(255, 255, 255, 255), outline=(20, 18, 26, 255), width=12)
            for r in (62, 38, 16):
                d.arc([cx - r, 475 - r, cx + r, 475 + r], 0, 300, fill=(28, 24, 36, 255), width=10)
        d.line([(440, 665), (478, 645), (512, 665), (546, 645), (584, 665)], fill=(25, 18, 24, 255), width=12)
    img.save(path)

for st in ("angry", "laugh", "dizzy"):
    draw_extra(os.path.join(OUT_DIR, f"{st}.png"), st)

AV_ROOT = os.path.join("upstream", "assets", "avatars_classic")
for av_name, src_name in (
    ("sakura_c", "v4_sparkle.png"),
    ("hiro_c", "v4_neutral.png"),
    ("remy", "v4_neutral.png"),
    ("mom_c", "v4_neutral.png"),
    ("red", "v4_neutral.png"),
    ("kai", "v4_neutral.png"),
    ("lily", "v4_sparkle.png"),
    ("grandma", "v4_neutral.png"),
    ("mayor", "v4_neutral.png"),
    ("lunchlady", "v4_neutral.png"),
):
    av_dir = os.path.join(AV_ROOT, av_name)
    src = os.path.join(V4_DIR, src_name)
    if os.path.isdir(av_dir) and os.path.exists(src):
        shutil.copyfile(src, os.path.join(av_dir, "face.png"))

print(f"Installed MINA/THEO v4 anime faces into {OUT_DIR}")
