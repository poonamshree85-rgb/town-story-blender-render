"""Build all custom avatars from roblox char.txt on Linux without Windows Roblox."""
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
kai = json.load(open(os.path.join(KAI_DIR, "avatar.json")))

CHARACTERS = [
    ("kip_c", 140471849933649, "hoodie", "jeans", "#FFD099", "#2E5FA8", "#232B3A"),
    ("leo_c", 9897396789, "jacket", "jeans", "#F5CDB0", "#C83838", "#242A36"),
    ("milo_c", 4904844800, "tee", "jeans", "#F5CDB0", "#2E8B57", "#2A3444"),
    ("dad_c", 2128423326, "shirt_tie", "slacks", "#E0AC86", "#D9E2EC", "#2E3A4A"),
    ("mom_c", 110736695123655, "jacket", "slacks", "#EAC096", "#B8324F", "#2B2B35"),
    ("mayor_c", 5933044292, "suit", "slacks", "#F5CDB0", "#2C2E3A", "#1E2028"),
    ("police_c", 75973767, "shirt_tie", "slacks", "#E0AC86", "#23497D", "#1A2942"),
]

extra_raw = os.environ.get("EXTRA_ROBLOX_CAST", "").strip()
if extra_raw:
    try:
        for item in json.loads(extra_raw):
            cname = str(item.get("name", "")).strip()
            aid = int(item.get("asset_id", 0))
            if cname and aid > 0 and all(c[0] != cname for c in CHARACTERS):
                CHARACTERS.append((cname, aid, "hoodie", "jeans", "#F5CDB0", "#2E5FA8", "#232B3A"))
    except Exception as e:
        print("Skipping invalid EXTRA_ROBLOX_CAST:", e)

ATTACH = {
    "HatAttachment": ("Head", (0, 0.6, 0)),
    "HairAttachment": ("Head", (0, 0.6, 0)),
    "FaceFrontAttachment": ("Head", (0, 0, -0.6)),
    "FaceCenterAttachment": ("Head", (0, 0, 0)),
    "NeckAttachment": ("Torso", (0, 1, 0)),
}


def sample_color(asset_ref, fallback):
    try:
        raw = fetch.fetch(asset_ref)
        if fetch.kind(raw) in ("png", "jpg"):
            img = Image.open(io.BytesIO(raw)).convert("RGBA")
        else:
            m = rbxm.load(raw)[0]
            tex_ref = m.props.get("ShirtTemplate") or m.props.get("PantsTemplate") or m.props.get("Texture") or asset_ref
            img = Image.open(io.BytesIO(fetch.fetch(tex_ref))).convert("RGBA")
        arr = np.asarray(img)
        h, w = arr.shape[:2]
        # Sample Roblox 585x559 torso front (231..359, 74..202) or leg front (217..281, 355..483)
        patch = arr[int(h * 0.16):int(h * 0.34), int(w * 0.42):int(w * 0.58)]
        vis = patch[patch[:, :, 3] > 200][:, :3]
        if len(vis) < 20:
            patch = arr[int(h * 0.64):int(h * 0.84), int(w * 0.38):int(w * 0.47)]
            vis = patch[patch[:, :, 3] > 200][:, :3]
        if len(vis) < 20:
            vis = arr[arr[:, :, 3] > 200][:, :3]
        if len(vis) > 0:
            med = np.median(vis, axis=0).astype(int)
            return "#%02X%02X%02X" % tuple(med)
    except Exception as e:
        print("  sample_color fallback:", e)
    return fallback


def paint_body(skin, top_style, shirt_col, bot_style, pants_col, out_path):
    W, H = 1024, 512
    img = np.zeros((H, W, 3))
    filled = np.zeros((H, W), dtype=bool)
    S = {
        "skin": skin,
        "top": {"style": top_style, "color": shirt_col},
        "bottom": {"style": bot_style, "color": pants_col, "shoes": "#1C1E26", "sole": "#EDEDED"},
    }
    PART_MAP = {
        "Torso": "torso",
        "Left Arm": "left_arm",
        "Right Arm": "right_arm",
        "Left Leg": "left_leg",
        "Right Leg": "right_leg",
    }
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
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").convert("RGBA").save(out_path)


def hex_to_rgb01(h):
    h = h.lstrip("#")
    return [round(int(h[i:i + 2], 16) / 255.0, 4) for i in (0, 2, 4)]


for name, aid, top_style, bot_style, default_skin, def_shirt, def_pants in CHARACTERS:
    print(f"Building {name} from Roblox asset {aid}...")
    out_dir = os.path.join(ROOT, "assets", "avatars_classic", name)
    os.makedirs(out_dir, exist_ok=True)
    root = rbxm.load(fetch.fetch(aid))[0]

    bc = root.find("BodyColors")
    skin = default_skin
    if bc and "HeadColor3" in bc.props:
        c = bc.props["HeadColor3"]
        skin = "#%02X%02X%02X" % tuple(max(0, min(255, int(round(x * 255)))) for x in c[:3])

    sn = root.find("Shirt")
    pn = root.find("Pants")
    shirt_col = sample_color(sn.props["ShirtTemplate"], def_shirt) if sn and "ShirtTemplate" in sn.props else def_shirt
    pants_col = sample_color(pn.props["PantsTemplate"], def_pants) if pn and "PantsTemplate" in pn.props else def_pants
    print(f"  skin={skin} shirt={shirt_col} pants={pants_col}")

    paint_body(skin, top_style, shirt_col, bot_style, pants_col, os.path.join(out_dir, "body.png"))
    shutil.copy(os.path.join(KAI_DIR, "face.png"), os.path.join(out_dir, "face.png"))

    accessories = []
    idx = 0
    for acc in root.find_all("Accessory") + root.find_all("Hat"):
        try:
            handle = acc.find(name="Handle")
            if not handle:
                continue
            att = next((c for c in handle.children if c.class_name == "Attachment" and c.name in ATTACH), None)
            if att:
                part, anchor = ATTACH[att.name]
                apos, arot = att.props.get("CFrame", ((0, 0, 0), rbxm.IDENT))
            elif acc.class_name == "Hat":
                part, anchor = "Head", (0, 0.6, 0)
                apos, arot = acc.props.get("AttachmentPoint", ((0, 0, 0), rbxm.IDENT))
            else:
                continue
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
                tex = f"acc_{idx}.png"
                Image.open(io.BytesIO(fetch.fetch(tex_ref))).convert("RGBA").save(os.path.join(out_dir, tex))
                idx += 1
            accessories.append(dict(
                id=aid + idx, name=acc.name, part=part, texture=tex, tint=list(tint),
                verts=np.round(V, 5).tolist(), normals=np.round(N, 4).tolist(),
                uvs=np.round(np.array(m["uvs"]), 5).tolist(), faces=[list(f) for f in m["faces"]],
            ))
            print(f"  + accessory {acc.name} -> {part}")
        except Exception as e:
            print(f"  ! skip accessory {acc.name}: {e}")

    parts = json.loads(json.dumps(kai["parts"]))
    parts["Head"]["color"] = hex_to_rgb01(skin)
    with open(os.path.join(out_dir, "avatar.json"), "w") as f:
        json.dump(dict(name=name, rig="R6", height=1.0, parts=parts, accessories=accessories), f)
    print(f"  saved {out_dir}")


# Also build apoorv_c from Roblox user Apoorv12329 (8498195867) currently-wearing assets
try:
    import urllib.request
    cw = json.loads(urllib.request.urlopen("https://avatar.roblox.com/v1/users/8498195867/currently-wearing", timeout=10).read())
    ap_ids = cw.get("assetIds", [])
    print(f"Building apoorv_c from Apoorv12329 ({len(ap_ids)} assets)...")
    ap_dir = os.path.join(ROOT, "assets", "avatars_classic", "apoorv_c")
    os.makedirs(ap_dir, exist_ok=True)
    ap_skin, ap_shirt, ap_pants = "#F5CDB0", "#22252E", "#1A1D24"
    ap_accs = []
    a_idx = 0
    for aid in ap_ids:
        try:
            raw = fetch.fetch(aid)
            if fetch.kind(raw) in ("png", "jpg"):
                continue
            nodes = rbxm.load(raw)
            if not nodes:
                continue
            node = nodes[0]
            if node.class_name == "Shirt" and "ShirtTemplate" in node.props:
                ap_shirt = sample_color(node.props["ShirtTemplate"], ap_shirt)
            elif node.class_name == "Pants" and "PantsTemplate" in node.props:
                ap_pants = sample_color(node.props["PantsTemplate"], ap_pants)
            elif node.class_name in ("Accessory", "Hat"):
                handle = node.find(name="Handle")
                if not handle:
                    continue
                att = next((c for c in handle.children if c.class_name == "Attachment" and c.name in ATTACH), None)
                if att:
                    part, anchor = ATTACH[att.name]
                    apos, arot = att.props.get("CFrame", ((0, 0, 0), rbxm.IDENT))
                elif node.class_name == "Hat":
                    part, anchor = "Head", (0, 0.6, 0)
                    apos, arot = node.props.get("AttachmentPoint", ((0, 0, 0), rbxm.IDENT))
                else:
                    continue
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
                    tex = f"acc_{a_idx}.png"
                    Image.open(io.BytesIO(fetch.fetch(tex_ref))).convert("RGBA").save(os.path.join(ap_dir, tex))
                    a_idx += 1
                ap_accs.append(dict(
                    id=aid, name=node.name, part=part, texture=tex, tint=list(tint),
                    verts=np.round(V, 5).tolist(), normals=np.round(N, 4).tolist(),
                    uvs=np.round(np.array(m["uvs"]), 5).tolist(), faces=[list(f) for f in m["faces"]],
                ))
        except Exception as e:
            print(f"  skip apoorv asset {aid}: {e}")
    paint_body(ap_skin, "hoodie", ap_shirt, "jeans", ap_pants, os.path.join(ap_dir, "body.png"))
    shutil.copy(os.path.join(KAI_DIR, "face.png"), os.path.join(ap_dir, "face.png"))
    ap_parts = json.loads(json.dumps(kai["parts"]))
    ap_parts["Head"]["color"] = hex_to_rgb01(ap_skin)
    with open(os.path.join(ap_dir, "avatar.json"), "w") as f:
        json.dump(dict(name="apoorv_c", rig="R6", height=1.0, parts=ap_parts, accessories=ap_accs), f)
    print(f"  saved {ap_dir} with {len(ap_accs)} accessories")
except Exception as e:
    print("apoorv_c build skipped:", e)
