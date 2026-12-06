"""Render 2 contact frames per beat (15% and 80%) using Blender EEVEE and tile into contact_sheet.jpg."""
import glob
import importlib.util
import json
import math
import os
import subprocess
import sys

from PIL import Image, ImageDraw

ROOT = os.path.abspath("upstream")
CLIP = os.path.join(ROOT, "bounce", "clips", "neon_heartbeat")
sys.path.insert(0, os.path.join(ROOT, "bounce", "core"))
sys.path.insert(0, os.path.join(ROOT, "bounce", "moves"))
sys.path.insert(0, os.path.join(ROOT, "bounce", "camera"))
sys.path.insert(0, os.path.join(ROOT, "bounce", "tools"))

spec = importlib.util.spec_from_file_location("story", os.path.join(CLIP, "story.py"))
story = importlib.util.module_from_spec(spec)
spec.loader.exec_module(story)

import anim  # noqa: E402
import post  # noqa: E402

blender = os.environ.get("BLENDER", "/opt/blender/blender")
tiles = []

for i, seg in enumerate(story.SEGMENTS):
    name, t0, t1, set_name = seg[:4]
    os.environ["SEG"] = str(i)
    S = story.build(i)
    data = S.bake(story.FPS)
    seg_dir = os.path.join(CLIP, "contact", str(i))
    os.makedirs(seg_dir, exist_ok=True)
    bake = os.path.join(seg_dir, "bake.json")
    anim.save(data, bake)
    n_frames = len(data["frames"])
    f_a = max(1, int(round(n_frames * 0.25)))
    f_b = max(1, min(n_frames, int(round(n_frames * 0.78))))
    fdir = os.path.join(seg_dir, "frames")
    os.makedirs(fdir, exist_ok=True)
    for fnum in (f_a, f_b):
        cmd = [
            blender, "-b", "--python", os.path.join(ROOT, "bounce", "render", "blender_render.py"),
            "--", bake, fdir, "--res", "540x960", "--samples", "8", "--quality", "preview",
            "--frames", f"{fnum}-{fnum}",
        ]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if "RENDERED" not in r.stdout:
            print(r.stdout[-2000:])
            print(r.stderr[-2000:])
            sys.exit(f"render failed on seg {i} frame {fnum}")
        png = os.path.join(fdir, f"{fnum:04d}.png")
        tiles.append((f"Beat {i} ({set_name}) f{fnum}/{n_frames}", png))

# Build 4x4 contact sheet (540x960 thumbnails -> 270x480 each = 1080x1920 sheet)
tw, th = 270, 480
cols = 4
rows = math.ceil(len(tiles) / cols)
sheet = Image.new("RGB", (cols * tw, rows * th), (18, 18, 22))
draw = ImageDraw.Draw(sheet)

for idx, (label, path) in enumerate(tiles):
    im = Image.open(path).convert("RGB").resize((tw, th), Image.LANCZOS)
    x = (idx % cols) * tw
    y = (idx // cols) * th
    sheet.paste(im, (x, y))
    draw.rectangle([x, y, x + tw, y + 20], fill=(0, 0, 0))
    draw.text((x + 6, y + 4), label, fill=(255, 220, 80))

out_sheet = os.path.join(CLIP, "contact_sheet.jpg")
sheet.save(out_sheet, quality=92)
print("Saved contact sheet:", out_sheet, len(tiles), "frames")
