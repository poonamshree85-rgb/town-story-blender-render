"""Generate @tsumazi-style sad anime face decals (1024x1024 RGBA) for town-story-engine."""
import os
from PIL import Image, ImageDraw

OUT_DIR = os.path.join("upstream", "assets", "generated", "faces")
os.makedirs(OUT_DIR, exist_ok=True)


def draw_anime_face(path, style="sad_heart"):
    W, H = 1024, 1024
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Only add blush on happy/blush styles, not every sad/tired face
    if style in ("happy_closed", "blush_heart"):
        for cx in (290, 734):
            d.ellipse([cx - 80, 565, cx + 80, 630], fill=(255, 135, 170, 110))

    if style == "sad_heart":
        # Pink heart anime eyes + sad brows + small pout
        for cx in (340, 684):
            d.ellipse([cx - 80, 360, cx + 80, 520], fill=(255, 255, 255, 255), outline=(20, 15, 25, 255), width=12)
            d.ellipse([cx - 56, 385, cx + 56, 505], fill=(220, 55, 145, 255))
            d.ellipse([cx - 28, 415, cx + 28, 475], fill=(60, 10, 45, 255))
            d.ellipse([cx - 38, 395, cx - 10, 425], fill=(255, 255, 255, 240))
            # Upper lash
            d.arc([cx - 90, 345, cx + 90, 460], 190, 350, fill=(20, 15, 25, 255), width=18)
        # Sad slanted eyebrows
        d.line([(240, 330), (410, 295)], fill=(25, 20, 30, 255), width=16)
        d.line([(614, 295), (784, 330)], fill=(25, 20, 30, 255), width=16)
        # Small sad mouth
        d.arc([475, 650, 549, 700], 195, 345, fill=(30, 20, 25, 255), width=12)

    elif style == "tired_dark":
        # @tsumazi boy: soft tired dark anime eyes + straight/sad mouth
        for cx in (340, 684):
            d.ellipse([cx - 78, 390, cx + 78, 515], fill=(255, 255, 255, 255), outline=(15, 15, 20, 255), width=12)
            d.ellipse([cx - 48, 405, cx + 48, 505], fill=(28, 28, 36, 255))
            d.ellipse([cx - 32, 415, cx - 10, 438], fill=(255, 255, 255, 230))
            d.line([(cx - 88, 405), (cx + 88, 405)], fill=(15, 15, 20, 255), width=22)
        d.line([(245, 340), (415, 320)], fill=(20, 20, 25, 255), width=16)
        d.line([(609, 320), (779, 340)], fill=(20, 20, 25, 255), width=16)
        d.line([(470, 665), (554, 660)], fill=(25, 20, 25, 255), width=12)

    elif style == "cry":
        # Teary anime eyes with tears
        for cx in (340, 684):
            d.ellipse([cx - 80, 370, cx + 80, 520], fill=(255, 255, 255, 255), outline=(20, 15, 25, 255), width=12)
            d.ellipse([cx - 52, 395, cx + 52, 505], fill=(120, 165, 245, 255))
            d.ellipse([cx - 36, 405, cx - 8, 435], fill=(255, 255, 255, 240))
            d.ellipse([cx - 28, 515, cx + 18, 610], fill=(120, 205, 255, 210))
        d.line([(240, 335), (410, 290)], fill=(25, 20, 30, 255), width=16)
        d.line([(614, 290), (784, 335)], fill=(25, 20, 30, 255), width=16)
        d.arc([465, 650, 559, 710], 190, 350, fill=(30, 20, 25, 255), width=12)

    else:  # happy_closed
        for cx in (340, 684):
            d.arc([cx - 80, 400, cx + 80, 500], 190, 350, fill=(20, 15, 25, 255), width=18)
        d.arc([465, 610, 559, 675], 15, 165, fill=(30, 20, 25, 255), width=12)

    img.save(path)


MAPPING = {
    "neutral.png": "tired_dark",
    "sad.png": "sad_heart",
    "cry.png": "cry",
    "worried.png": "sad_heart",
    "nervous.png": "tired_dark",
    "shock.png": "sad_heart",
    "love.png": "sad_heart",
    "blushing.png": "sad_heart",
    "happy.png": "happy_closed",
    "laugh.png": "happy_closed",
    "talk.png": "tired_dark",
}

for fname, st in MAPPING.items():
    draw_anime_face(os.path.join(OUT_DIR, fname), st)
print(f"Generated {len(MAPPING)} @tsumazi-style anime faces in {OUT_DIR}")
