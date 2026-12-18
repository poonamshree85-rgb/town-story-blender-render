"""Generate v4-style crisp anime face decals (1024x1024 RGBA) matching MINA/THEO sneak peek."""
import os
from PIL import Image, ImageDraw

OUT_DIR = os.path.join("upstream", "assets", "generated", "faces")
os.makedirs(OUT_DIR, exist_ok=True)


def draw_v4_face(path, style="neutral"):
    W, H = 1024, 1024
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Angry red face tint
    if style == "angry":
        d.rectangle([0, 0, W, H], fill=(235, 75, 75, 110))

    # Cheek blush on happy, love, blushing, shy
    if style in ("happy", "love", "blushing"):
        for cx in (260, 764):
            d.ellipse([cx - 85, 575, cx + 85, 635], fill=(255, 125, 155, 130))
            if style == "blushing":
                for dx in (-35, 0, 35):
                    d.line([(cx + dx - 10, 615), (cx + dx + 10, 590)], fill=(235, 75, 105, 190), width=8)

    if style == "happy":
        for cx in (310, 714):
            d.arc([cx - 95, 415, cx + 95, 515], 190, 350, fill=(22, 18, 28, 255), width=22)
        d.arc([455, 615, 569, 680], 15, 165, fill=(25, 18, 24, 255), width=14)

    elif style == "laugh":
        # > < eyes + wide toothy grin
        d.line([(230, 415), (370, 465), (230, 515)], fill=(22, 18, 28, 255), width=20)
        d.line([(794, 415), (654, 465), (794, 515)], fill=(22, 18, 28, 255), width=20)
        d.rounded_rectangle([415, 615, 609, 695], radius=28, fill=(255, 255, 255, 255), outline=(25, 18, 24, 255), width=12)
        d.line([(425, 655), (599, 655)], fill=(180, 180, 195, 255), width=6)

    elif style == "dizzy":
        for cx in (310, 714):
            d.ellipse([cx - 95, 385, cx + 95, 555], fill=(252, 252, 255, 255), outline=(20, 18, 26, 255), width=12)
            for r in (65, 40, 18):
                d.arc([cx - r, 470 - r, cx + r, 470 + r], 0, 300, fill=(28, 24, 36, 255), width=10)
        d.line([(435, 665), (475, 645), (512, 665), (549, 645), (589, 665)], fill=(25, 18, 24, 255), width=12)

    elif style == "shock":
        for cx in (310, 714):
            d.ellipse([cx - 105, 370, cx + 105, 555], fill=(255, 255, 255, 255), outline=(18, 16, 24, 255), width=14)
            d.ellipse([cx - 58, 405, cx + 58, 520], fill=(125, 85, 215, 255))
            d.ellipse([cx - 26, 435, cx + 26, 490], fill=(25, 15, 50, 255))
            d.ellipse([cx - 38, 412, cx - 10, 442], fill=(255, 255, 255, 245))
        d.line([(215, 330), (395, 310)], fill=(22, 18, 28, 255), width=16)
        d.line([(629, 310), (809, 330)], fill=(22, 18, 28, 255), width=16)
        d.rounded_rectangle([465, 635, 559, 695], radius=24, fill=(235, 110, 120, 255), outline=(25, 18, 24, 255), width=12)

    elif style in ("cry", "sad"):
        for cx in (310, 714):
            d.rounded_rectangle([cx - 100, 395, cx + 100, 540], radius=55, fill=(252, 252, 255, 255), outline=(18, 16, 24, 255), width=14)
            d.ellipse([cx - 64, 415, cx + 64, 535], fill=(105, 155, 240, 255))
            d.ellipse([cx - 28, 445, cx + 28, 505], fill=(25, 45, 95, 255))
            d.ellipse([cx - 42, 422, cx - 10, 455], fill=(255, 255, 255, 250))
            if style == "cry":
                d.rounded_rectangle([cx - 38, 530, cx + 38, 720], radius=18, fill=(140, 215, 255, 210))
        d.line([(205, 365), (395, 325)], fill=(22, 18, 28, 255), width=18)
        d.line([(629, 325), (819, 365)], fill=(22, 18, 28, 255), width=18)
        d.arc([465, 655, 559, 705], 195, 345, fill=(28, 20, 25, 255), width=14)

    elif style == "angry":
        for cx in (310, 714):
            d.rounded_rectangle([cx - 100, 405, cx + 100, 530], radius=45, fill=(252, 252, 255, 255), outline=(18, 16, 24, 255), width=14)
            d.ellipse([cx - 56, 415, cx + 56, 525], fill=(195, 55, 130, 255))
            d.ellipse([cx - 24, 445, cx + 24, 495], fill=(35, 10, 25, 255))
            d.ellipse([cx - 36, 422, cx - 10, 448], fill=(255, 255, 255, 245))
        d.line([(200, 320), (410, 395)], fill=(20, 12, 16, 255), width=22)
        d.line([(824, 320), (614, 395)], fill=(20, 12, 16, 255), width=22)
        d.rounded_rectangle([460, 645, 564, 700], radius=22, fill=(210, 75, 85, 255), outline=(25, 15, 20, 255), width=12)

    elif style == "love":
        # Sparkle eyes!
        for cx in (310, 714):
            d.rounded_rectangle([cx - 100, 390, cx + 100, 540], radius=55, fill=(252, 252, 255, 255), outline=(18, 16, 24, 255), width=14)
            d.ellipse([cx - 64, 405, cx + 64, 530], fill=(140, 85, 225, 255))
            d.polygon([(cx, 415), (cx + 16, 452), (cx + 50, 468), (cx + 16, 484), (cx, 520), (cx - 16, 484), (cx - 50, 468), (cx - 16, 452)], fill=(255, 255, 255, 250))
        d.arc([455, 620, 569, 685], 15, 165, fill=(25, 18, 24, 255), width=14)

    else:
        # neutral, talk, worried, nervous, blushing
        for cx in (310, 714):
            d.rounded_rectangle([cx - 98, 395, cx + 98, 535], radius=52, fill=(252, 252, 255, 255), outline=(18, 16, 24, 255), width=14)
            d.ellipse([cx - 58, 410, cx + 58, 525], fill=(85, 95, 135, 255))
            d.ellipse([cx - 26, 440, cx + 26, 495], fill=(22, 22, 32, 255))
            d.ellipse([cx - 38, 418, cx - 10, 446], fill=(255, 255, 255, 245))
            d.polygon([(cx - 108, 398), (cx + 108, 398), (cx + 98, 424), (cx - 98, 424)], fill=(18, 16, 24, 255))
        d.line([(215, 355), (400, 345)], fill=(22, 18, 28, 255), width=16)
        d.line([(624, 345), (809, 355)], fill=(22, 18, 28, 255), width=16)
        d.arc([465, 635, 559, 680], 15, 165, fill=(28, 20, 25, 255), width=12)

    img.save(path)


MAPPING = {
    "neutral.png": "neutral",
    "sad.png": "sad",
    "cry.png": "cry",
    "worried.png": "sad",
    "nervous.png": "neutral",
    "shock.png": "shock",
    "love.png": "love",
    "blushing.png": "blushing",
    "happy.png": "happy",
    "laugh.png": "laugh",
    "talk.png": "neutral",
    "angry.png": "angry",
    "dizzy.png": "dizzy",
}

for fname, st in MAPPING.items():
    draw_v4_face(os.path.join(OUT_DIR, fname), st)

AV_ROOT = os.path.join("upstream", "assets", "avatars_classic")
for av_name, st in (("sakura_c", "love"), ("hiro_c", "neutral"), ("remy", "neutral")):
    av_dir = os.path.join(AV_ROOT, av_name)
    if os.path.isdir(av_dir):
        draw_v4_face(os.path.join(av_dir, "face.png"), st)

print(f"Generated {len(MAPPING)} v4-style anime faces in {OUT_DIR}")
