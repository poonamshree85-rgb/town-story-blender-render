"""Render 1 key frame per beat for any dynamic clip into frame_*.png and contact_sheet.jpg."""
import importlib.util
import math
import os
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw

ROOT = os.path.abspath("upstream")
CLIP_NAME = os.environ.get("CLIP_NAME", "custom_story")
CLIP = os.path.join(ROOT, "bounce", "clips", CLIP_NAME)
sys.path.insert(0, os.path.join(ROOT, "bounce", "core"))
sys.path.insert(0, os.path.join(ROOT, "bounce", "moves"))
sys.path.insert(0, os.path.join(ROOT, "bounce", "camera"))

spec = importlib.util.spec_from_file_location("story", os.path.join(CLIP, "story.py"))
story = importlib.util.module_from_spec(spec)
spec.loader.exec_module(story)

import anim  # noqa: E402

blender = os.environ.get("BLENDER", os.path.expanduser("~/blender/blender"))
tiles = []
out_frames_dir = os.path.join(CLIP, "preview_frames")
os.makedirs(out_frames_dir, exist_ok=True)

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
    fnum = max(1, min(n_frames, int(round(n_frames * 0.65))))
    fdir = os.path.join(seg_dir, "frames")
    os.makedirs(fdir, exist_ok=True)
    cmd = [
        blender, "-b", "--python", os.path.join(ROOT, "bounce", "render", "blender_render.py"),
        "--", bake, fdir, "--res", "540x960", "--samples", "6", "--quality", "preview",
        "--frames", f"{fnum}-{fnum}",
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if "RENDERED" not in r.stdout:
        print(r.stdout[-2000:])
        print(r.stderr[-2000:])
        sys.exit(f"render failed on seg {i}")
    src_png = os.path.join(fdir, f"{fnum:04d}.png")
    dst_png = os.path.join(out_frames_dir, f"frame_{i+1}.png")
    shutil.copyfile(src_png, dst_png)
    tiles.append((f"B{i+1} ({set_name}) f{fnum}/{n_frames}", dst_png))

tw, th = 270, 480
cols = min(4, max(1, len(tiles)))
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
