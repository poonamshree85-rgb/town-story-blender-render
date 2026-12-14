"""Attach Handle1..3 hair/accessories from avatars_obj/Apoorv12329/Apoorv12329.obj onto apoorv_c."""
import json
import os
import shutil

OBJ_DIR = os.path.join("avatars_obj", "Apoorv12329")
OBJ_PATH = os.path.join(OBJ_DIR, "Apoorv12329.obj")
MTL_PATH = os.path.join(OBJ_DIR, "Apoorv12329.mtl")
AV_DIR = os.path.join("upstream", "assets", "avatars_classic", "apoorv_c")
AV_JSON = os.path.join(AV_DIR, "avatar.json")

if not (os.path.exists(OBJ_PATH) and os.path.exists(AV_JSON)):
    print("Skipping import_apoorv_obj: missing files")
    raise SystemExit(0)

# Parse MTL map_Kd
mtl_tex = {}
cur_mtl = None
for line in open(MTL_PATH, encoding="utf8", errors="ignore"):
    s = line.strip()
    if s.startswith("newmtl "):
        cur_mtl = s.split(None, 1)[1]
    elif s.startswith("map_Kd ") and cur_mtl:
        mtl_tex[cur_mtl] = os.path.basename(s.split(None, 1)[1])

# Parse OBJ vertices, uvs, normals, and groups
V, VT, VN = [], [], []
groups = {}
cur_g = None
cur_m = None
for line in open(OBJ_PATH, encoding="utf8", errors="ignore"):
    s = line.strip()
    if not s or s.startswith("#"):
        continue
    if s.startswith("v "):
        V.append([float(x) for x in s.split()[1:4]])
    elif s.startswith("vt "):
        VT.append([float(x) for x in s.split()[1:3]])
    elif s.startswith("vn "):
        VN.append([float(x) for x in s.split()[1:4]])
    elif s.startswith("g "):
        cur_g = s.split(None, 1)[1]
        groups.setdefault(cur_g, {"mtl": None, "faces": []})
    elif s.startswith("usemtl ") and cur_g:
        cur_m = s.split(None, 1)[1]
        groups[cur_g]["mtl"] = cur_m
    elif s.startswith("f ") and cur_g:
        pts = s.split()[1:]
        tri = []
        for p in pts[:3]:
            vals = p.split("/")
            vi = int(vals[0]) - 1
            ti = int(vals[1]) - 1 if len(vals) > 1 and vals[1] else 0
            ni = int(vals[2]) - 1 if len(vals) > 2 and vals[2] else 0
            tri.append((vi, ti, ni))
        groups[cur_g]["faces"].append(tri)

# Compute Player1 (Head) or overall Player* top center to align Handle1..3 to Head local space (0, 0, 0)
p_verts = []
for gname, gdata in groups.items():
    if gname.startswith("Player"):
        for tri in gdata["faces"]:
            for vi, _, _ in tri:
                p_verts.append(V[vi])
xs = [p[0] for p in p_verts]
ys = [p[1] for p in p_verts]
zs = [p[2] for p in p_verts]
cx = (min(xs) + max(xs)) / 2.0
cz = (min(zs) + max(zs)) / 2.0
head_cy = max(ys) - 0.55  # R6 head center is ~0.55 studs below top of head

av = json.load(open(AV_JSON, encoding="utf8"))
new_accs = []
for idx, gname in enumerate(["Handle1", "Handle2", "Handle3"]):
    gdata = groups.get(gname)
    if not gdata or not gdata["faces"]:
        continue
    verts, normals, uvs, faces = [], [], [], []
    vmap = {}
    for tri in gdata["faces"]:
        f_idx = []
        for vi, ti, ni in tri:
            key = (vi, ti, ni)
            if key not in vmap:
                vmap[key] = len(verts)
                vx, vy, vz = V[vi]
                verts.append([round(vx - cx, 5), round(vy - head_cy, 5), round(vz - cz, 5)])
                normals.append(VN[ni] if ni < len(VN) else [0, 1, 0])
                uvs.append(VT[ti] if ti < len(VT) else [0, 0])
            f_idx.append(vmap[key])
        faces.append(f_idx)
    tex_name = mtl_tex.get(gdata["mtl"])
    out_tex = None
    if tex_name and os.path.exists(os.path.join(OBJ_DIR, tex_name)):
        out_tex = f"obj_acc_{idx}.png"
        shutil.copy(os.path.join(OBJ_DIR, tex_name), os.path.join(AV_DIR, out_tex))
    new_accs.append(dict(
        id=9000 + idx, name=gname, part="Head", texture=out_tex, tint=[1, 1, 1],
        verts=verts, normals=normals, uvs=uvs, faces=faces,
    ))

if new_accs:
    av["accessories"] = new_accs
    json.dump(av, open(AV_JSON, "w", encoding="utf8"))
    print(f"Attached {len(new_accs)} OBJ accessories from Apoorv12329.obj to apoorv_c!")
