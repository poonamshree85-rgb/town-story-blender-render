"""Build custom avatar 'kip' (from fetched Roblox asset 140471849933649) on Linux without Windows Roblox."""
import io
import json
import os
import shutil
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath("upstream")
sys.path.insert(0, ROOT)
from rbx import fetch, rbxm, outfit
from rbx.mesh import parse_mesh

KAI_DIR = os.path.join(ROOT, "assets", "avatars_classic", "kai")
KIP_DIR = os.path.join(ROOT, "assets", "avatars_classic", "kip")
os.makedirs(KIP_DIR, exist_ok=True)

kai = json.load(open(os.path.join(KAI_DIR, "avatar.json")))

# Fetch kip (140471849933649) and inspect its Shirt, Pants, BodyColors, and Accessory (Brown Floof Hair)
data = fetch.fetch(140471849933649)
roots = rbxm.load(data)
root = roots[0]

# Sample dominant non-transparent color from ShirtTemplate & PantsTemplate so outfit matches Kip's real clothes
def sample_color(asset_ref, fallback):
    try:
        m = rbxm.load(fetch.fetch(asset_ref))[0]
        tex_ref = m.props.get("ShirtTemplate") or m.props.get("PantsTemplate") or asset_ref
        img = Image.open(io.BytesIO(fetch.fetch(tex_ref))).convert("RGBA")
        arr = np.asarray(img)
        # sample center chest/leg region with alpha > 200
        h, w = arr.shape[:2]
        patch = arr[int(h * 0.25):int(h * 0.6), int(w * 0.35):int(w * 0.65)]
        vis = patch[patch[:, :, 3] > 200][:, :3]
        if len(vis) == 0:
            vis = arr[arr[:, :, 3] > 200][:, :3]
        if len(vis) > 0:
            med = np.median(vis, axis=0).astype(int)
            return "#%02X%02X%02X" % tuple(med)
    except Exception as e:
        print("sample_color fallback:", e)
    return fallback

shirt_node = root.find("Shirt")
pants_node = root.find("Pants")
shirt_col = sample_color(shirt_node.props["ShirtTemplate"], "#2E5FA8") if shirt_node else "#2E5FA8"
pants_col = sample_color(pants_node.props["PantsTemplate"], "#232B3A") if pants_node else "#232B3A"
print("Kip sampled colors -> shirt:", shirt_col, "pants:", pants_col)

# Paint clean 1024x512 body.png using kai's R6 mesh parts directly (no Windows Roblox dir needed)
W, H = 2048, 1024
img = np.zeros((H, W, 3))
filled = np.zeros((H, W), dtype=bool)
S = {
    "skin": "#FFD099",
    "top": {"style": "hoodie", "color": shirt_col},
    "bottom": {"style": "jeans", "color": pants_col, "shoes": "#1C1E26", "sole": "#EDEDED"},
}
PART_MAP = {
    "Torso": "torso",
    "Left Arm": "left_arm",
    "Right Arm": "right_arm",
    "Left Leg": "left_leg",
    "Right Leg": "right_leg",
}
rnd = np.random.RandomState(7)
for p_key, o_name in PART_MAP.items():
    part = kai["parts"][p_key]
    V = np.array(part["verts"])
    N = np.array(part["normals"])
    T = np.array(part["uvs"])
    P = T * np.array([W, H])
    fn = outfit._top if o_name in ("torso", "left_arm", "right_arm") else outfit._bottom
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
        b0, b1, b2 = w0[mask][:, None], w1[mask][:, None], w2[mask][:, None]
        pos = b0 * V[f[0]] + b1 * V[f[1]] + b2 * V[f[2]]
        nrm = N[f[0]]
        col = fn(o_name, pos[:, 0], pos[:, 1], pos[:, 2], np.full(len(pos), nrm[2]), np.full(len(pos), nrm[1]), S)
        k = 1.0 - 0.10 * (1 - (pos[:, 1] + 1) / 2) - (0.05 if abs(nrm[0]) > 0.5 else 0.0)
        col = col * k[:, None]
        yy, xx = np.nonzero(mask)
        img[yy + ya, xx + xa] = col
        filled[yy + ya, xx + xa] = True

for _ in range(8):
    if filled.all():
        break
    acc, cnt = np.zeros_like(img), np.zeros(filled.shape)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        sh = np.roll(filled, (dy, dx), (0, 1))
        acc += np.roll(img, (dy, dx), (0, 1)) * sh[:, :, None]
        cnt += sh
    new = (~filled) & (cnt > 0)
    img[new] = acc[new] / cnt[new][:, None]
    filled |= new

Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").convert("RGBA").save(
    os.path.join(KIP_DIR, "body.png")
)
shutil.copy(os.path.join(KAI_DIR, "face.png"), os.path.join(KIP_DIR, "face.png"))

# Attach Kip's real Brown Floof Hair from 140471849933649
ATTACH = {
    "HatAttachment": ("Head", (0, 0.6, 0)),
    "HairAttachment": ("Head", (0, 0.6, 0)),
}
accessories = []
for acc in root.find_all("Accessory"):
    handle = acc.find(name="Handle")
    if not handle:
        continue
    att = next((c for c in handle.children if c.class_name == "Attachment" and c.name in ATTACH), None)
    if not att:
        continue
    part, anchor = ATTACH[att.name]
    apos, arot = att.props.get("CFrame", ((0, 0, 0), rbxm.IDENT))
    sm = handle.find("SpecialMesh")
    if sm is not None:
        mesh_ref, tex_ref = sm.props["MeshId"], sm.props.get("TextureId")
        scale, offset = sm.props.get("Scale", (1, 1, 1)), sm.props.get("Offset", (0, 0, 0))
        tint = sm.props.get("VertexColor", (1, 1, 1))
    else:
        mesh_ref, tex_ref = handle.props["MeshId"], handle.props.get("TextureID")
        size, init = handle.props.get("size") or handle.props.get("Size"), handle.props.get("InitialSize")
        scale = tuple(s / i for s, i in zip(size, init)) if size and init else (1, 1, 1)
        offset, tint = (0, 0, 0), (1, 1, 1)
    m = parse_mesh(fetch.fetch(mesh_ref))
    Rinv = np.array(arot).reshape(3, 3).T
    shift = np.array(anchor) - Rinv @ np.array(apos)
    V = np.array(m["verts"], dtype=np.float64) * np.array(scale) + np.array(offset)
    N = np.array(m["normals"], dtype=np.float64)
    V = V @ Rinv.T + shift
    N = N @ Rinv.T
    tex = None
    if tex_ref:
        tex = "acc_kip_hair.png"
        Image.open(io.BytesIO(fetch.fetch(tex_ref))).convert("RGBA").save(os.path.join(KIP_DIR, tex))
    accessories.append(dict(
        id=140471849933649, name=acc.name, part=part, texture=tex, tint=list(tint),
        verts=np.round(V, 5).tolist(), normals=np.round(N, 4).tolist(),
        uvs=np.round(np.array(m["uvs"]), 5).tolist(), faces=[list(f) for f in m["faces"]],
    ))
    print("Attached Kip hair:", acc.name, len(m["verts"]), "verts")

parts = kai["parts"]
parts["Head"]["color"] = [1.0, 0.8, 0.6]
with open(os.path.join(KIP_DIR, "avatar.json"), "w") as f:
    json.dump(dict(name="kip", rig="R6", height=1.0, parts=parts, accessories=accessories), f)
print("Built kip avatar ->", KIP_DIR)
