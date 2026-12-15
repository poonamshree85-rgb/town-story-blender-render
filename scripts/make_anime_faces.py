"""Generate large, sharp-winged @tsumazi-style anime face decals (1024x1024 RGBA)."""
import os
from PIL import Image, ImageDraw

OUT_DIR = os.path.join("upstream", "assets", "generated", "faces")
os.makedirs(OUT_DIR, exist_ok=True)


def draw_anime_face(path, style="sad_heart"):
    W, H = 1024, 1024
    # 2x supersampled canvas for smooth anti-aliased anime eyes
    img = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Only add blush on happy/blush/love styles
    if style in ("happy_closed", "blush_heart"):
        for cx in (270, 754):
            d.ellipse([cx - 95, 585, cx + 95, 650], fill=(255, 130, 165, 115))

    if style in ("sad_heart", "blush_heart"):
        for side, cx in ((-1, 300), (1, 724)):
            # Large sclera
            d.polygon([
                (cx - 125, 410), (cx - 60, 360), (cx + 60, 360),
                (cx + 125, 410), (cx + 100, 540), (cx - 100, 540)
            ], fill=(252, 250, 255, 255))
            # Multi-tone pink iris
            d.ellipse([cx - 74, 375, cx + 74, 530], fill=(225, 65, 155, 255))
            d.ellipse([cx - 56, 395, cx + 56, 515], fill=(165, 25, 105, 255))
            d.ellipse([cx - 28, 425, cx + 28, 480], fill=(45, 8, 35, 255))
            # White heart + specular highlights
            d.ellipse([cx - 45, 392, cx - 10, 428], fill=(255, 255, 255, 245))
            d.ellipse([cx + 18, 478, cx + 42, 502], fill=(255, 210, 235, 230))
            # Thick sharp-winged anime upper lash
            d.polygon([
                (cx - 135, 405), (cx - 55, 345), (cx + 65, 345),
                (cx + 140, 405), (cx + 125, 430), (cx + 55, 375),
                (cx - 55, 375), (cx - 125, 425)
            ], fill=(16, 14, 22, 255))
            # Lower lash corner
            d.line([(cx - 95, 540), (cx + 95, 540)], fill=(25, 20, 30, 255), width=10)
        # Sad slanted anime brows
        d.line([(185, 325), (395, 275)], fill=(22, 18, 28, 255), width=18)
        d.line([(629, 275), (839, 325)], fill=(22, 18, 28, 255), width=18)
        d.arc([470, 665, 554, 715], 195, 345, fill=(28, 20, 25, 255), width=14)

    elif style == "tired_dark":
        for side, cx in ((-1, 300), (1, 724)):
            # Half-lidded cool anime eye
            d.polygon([
                (cx - 120, 420), (cx + 120, 420),
                (cx + 98, 525), (cx - 98, 525)
            ], fill=(250, 250, 254, 255))
            d.ellipse([cx - 64, 415, cx + 64, 520], fill=(32, 34, 44, 255))
            d.ellipse([cx - 30, 440, cx + 30, 495], fill=(10, 10, 15, 255))
            d.ellipse([cx - 42, 424, cx - 14, 452], fill=(255, 255, 255, 235))
            # Heavy upper lid line
            d.polygon([
                (cx - 135, 405), (cx + 135, 405),
                (cx + 125, 442), (cx - 125, 442)
            ], fill=(15, 15, 20, 255))
            d.line([(cx - 95, 526), (cx + 95, 526)], fill=(22, 22, 28, 255), width=10)
        d.line([(190, 360), (410, 345)], fill=(20, 20, 25, 255), width=16)
        d.line([(614, 345), (834, 360)], fill=(20, 20, 25, 255), width=16)
        d.line([(465, 675), (559, 670)], fill=(25, 20, 25, 255), width=14)

    elif style == "cry":
        for cx in (300, 724):
            d.polygon([
                (cx - 120, 415), (cx + 120, 415),
                (cx + 95, 535), (cx - 95, 535)
            ], fill=(250, 252, 255, 255))
            d.ellipse([cx - 66, 405, cx + 66, 525], fill=(115, 165, 245, 255))
            d.ellipse([cx - 42, 420, cx - 10, 452], fill=(255, 255, 255, 245))
            d.ellipse([cx - 32, 535, cx + 22, 635], fill=(130, 210, 255, 220))
            d.polygon([
                (cx - 130, 405), (cx + 130, 405),
                (cx + 120, 435), (cx - 120, 435)
            ], fill=(18, 16, 24, 255))
        d.line([(185, 330), (395, 275)], fill=(22, 18, 28, 255), width=18)
        d.line([(629, 275), (839, 330)], fill=(22, 18, 28, 255), width=18)
        d.arc([460, 665, 564, 725], 190, 350, fill=(28, 20, 25, 255), width=14)

    else:  # happy_closed
        for cx in (300, 724):
            d.arc([cx - 105, 410, cx + 105, 520], 190, 350, fill=(18, 14, 22, 255), width=24)
        d.arc([460, 625, 564, 690], 15, 165, fill=(28, 20, 25, 255), width=14)

    img = img.resize((W, H), Image.LANCZOS)
    img.save(path)


MAPPING = {
    "neutral.png": "tired_dark",
    "sad.png": "sad_heart",
    "cry.png": "cry",
    "worried.png": "sad_heart",
    "nervous.png": "tired_dark",
    "shock.png": "sad_heart",
    "love.png": "blush_heart",
    "blushing.png": "blush_heart",
    "happy.png": "happy_closed",
    "laugh.png": "happy_closed",
    "talk.png": "tired_dark",
}

for fname, st in MAPPING.items():
    draw_anime_face(os.path.join(OUT_DIR, fname), st)

# Also overwrite base face.png on sakura_c, hiro_c, and remy so eyes show from frame 1
AV_ROOT = os.path.join("upstream", "assets", "avatars_classic")
for av_name, st in (("sakura_c", "sad_heart"), ("hiro_c", "tired_dark"), ("remy", "tired_dark")):
    av_dir = os.path.join(AV_ROOT, av_name)
    if os.path.isdir(av_dir):
        draw_anime_face(os.path.join(av_dir, "face.png"), st)

print(f"Generated {len(MAPPING)} large sharp anime faces in {OUT_DIR} + base avatar faces")
