"""Render ALL characters, props & 5 brand-new sets for 'See You Tomorrow, Love' in ONE frame!"""
import json, math, os, shutil, sys
import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(".")
AI_DIR = os.path.join(ROOT, "ai_assets")
SK_DIR = os.path.join(ROOT, "story_kit")
AV_CLASSIC = os.path.join(SK_DIR, "assets", "avatars_classic")
AV_OUT = os.path.join(ROOT, "tomorrow_avatars")
os.makedirs(AV_OUT, exist_ok=True)
sys.path.insert(0, os.path.join(SK_DIR, "blender"))
import rbx_import

# ---------------------------------------------------------------------------
# 1. Build ALL 3 story avatars (Aven, Rose, Dad) with locked eyes & cozy outfits
# ---------------------------------------------------------------------------
kai = json.load(open(os.path.join(AV_CLASSIC, "kai", "avatar.json")))

def hex01(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)

def paint_body(mode, tex_path, out_path):
    W, H = 1024, 512
    img = np.zeros((H, W, 3), dtype=np.float64); filled = np.zeros((H, W), dtype=bool)
    sw = np.asarray(Image.open(tex_path).convert("RGB"), dtype=np.float64) / 255.0 if tex_path and os.path.exists(tex_path) else None
    sh, sw_w = sw.shape[:2] if sw is not None else (1, 1)
    skin = hex01("#F6DFCE")
    navy = hex01("#1F2A44")
    cream = hex01("#F2E6DA")
    dad_coat = hex01("#3B332C")
    dad_shirt = hex01("#CFD6DC")
    pants = hex01("#3C4656")
    shoe_d = hex01("#261D1A")

    for p_key in ("Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg"):
        part = kai["parts"][p_key]
        V, T, N = np.array(part["verts"]), np.array(part["uvs"]), np.array(part["normals"])
        P = T * np.array([W, H])
        for f in part["faces"]:
            (x0, y0), (x1, y1), (x2, y2) = P[f[0]], P[f[1]], P[f[2]]
            area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if abs(area) < 1e-9: continue
            xa, xb = max(int(np.floor(min(x0,x1,x2))) - 1, 0), min(int(np.ceil(max(x0,x1,x2))) + 1, W)
            ya, yb = max(int(np.floor(min(y0,y1,y2))) - 1, 0), min(int(np.ceil(max(y0,y1,y2))) + 1, H)
            if xa >= xb or ya >= yb: continue
            gx, gy = np.meshgrid(np.arange(xa, xb) + 0.5, np.arange(ya, yb) + 0.5)
            w1 = ((gx - x0)*(y2 - y0) - (x2 - x0)*(gy - y0)) / area
            w2 = ((x1 - x0)*(gy - y0) - (gx - x0)*(y1 - y0)) / area
            w0 = 1.0 - w1 - w2
            mask = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
            if not mask.any(): continue
            pos = w0[mask,None]*V[f[0]] + w1[mask,None]*V[f[1]] + w2[mask,None]*V[f[2]]
            nrm = w0[mask,None]*N[f[0]] + w1[mask,None]*N[f[1]] + w2[mask,None]*N[f[2]]
            px, py = pos[:,0], pos[:,1]
            col = np.zeros((len(pos), 3), dtype=np.float64)

            if p_key == "Torso":
                u_s = np.clip((px + 1.0) / 2.0, 0.0, 0.999)
                v_s = np.clip((1.0 - py) / 2.0, 0.0, 0.999)
                ix = np.clip(((1.0 - u_s) * (sw_w - 1)).astype(int), 0, sw_w - 1)
                iy = np.clip((v_s * (sh - 1)).astype(int), 0, sh - 1)
                is_front = nrm[:, 2] < -0.5
                if mode == "dad":
                    col[:] = dad_coat
                    col[(np.abs(px) < 0.28) & (py > -0.25) & is_front] = dad_shirt
                    col[(np.abs(px) < 0.07) & (py > -0.35) & is_front] = hex01("#6D3232")
                elif mode == "rose":
                    col[:] = cream
                    if sw is not None: col[is_front] = sw[iy[is_front], ix[is_front]]
                else:
                    col[:] = navy
                    if sw is not None: col[is_front] = sw[iy[is_front], ix[is_front]]
            elif "Arm" in p_key:
                col[:] = dad_coat if mode == "dad" else (cream if mode == "rose" else navy)
                col[py < -0.58] = skin
            else:
                if mode == "rose":
                    col[:] = hex01("#2C354A")
                    col[py < -0.82] = shoe_d
                else:
                    col[:] = hex01("#4A443D") if mode == "dad" else pants
                    col[py < -0.82] = shoe_d
            yy, xx = np.nonzero(mask)
            img[yy+ya, xx+xa] = col * (1.0 - 0.05*(1.0 - (py+1.0)/2.0))[:,None]
            filled[yy+ya, xx+xa] = True
    for _ in range(8):
        if filled.all(): break
        acc = np.zeros_like(img); cnt = np.zeros(filled.shape)
        for dy, dx in ((0,1),(0,-1),(1,0),(-1,0)):
            sm = np.roll(filled, (dy,dx), (0,1)); acc += np.roll(img, (dy,dx), (0,1))*sm[:,:,None]; cnt += sm
        nw = (~filled) & (cnt > 0); img[nw] = acc[nw]/cnt[nw][:,None]; filled |= nw
    Image.fromarray((np.clip(img,0,1)*255 + 0.5).astype(np.uint8), "RGB").convert("RGBA").save(out_path)
    return skin

def copy_hair(out_dir, src_av, tint):
    src_dir = os.path.join(AV_CLASSIC, src_av)
    jp = os.path.join(src_dir, "avatar.json")
    accs = []
    if os.path.exists(jp):
        for a in json.load(open(jp)).get("accessories", []):
            a2 = dict(a)
            if a2.get("texture") and os.path.exists(os.path.join(src_dir, a2["texture"])):
                dst = f"hr_{src_av}_{a2['texture']}"
                arr = np.asarray(Image.open(os.path.join(src_dir, a2["texture"])).convert("RGBA")).astype(np.float32)
                for c in range(3): arr[:,:,c] = np.clip(arr[:,:,c]*tint[c], 0, 255)
                Image.fromarray(arr.astype(np.uint8), "RGBA").save(os.path.join(out_dir, dst))
                a2["texture"] = dst
            accs.append(a2)
    return accs

for name, mode, tex_fn, hair_src, tint, eye_file in (
    ("aven_cozy", "aven", "yandere_boy_hoodie.png",   "remy", (0.14,0.14,0.18), "kuro_eyes.png"),
    ("rose_cozy", "rose", "yandere_girl_sweater.png", "lily", (0.42,0.25,0.20), "hana_eyes.png"),
    ("dad_cozy",  "dad",  None,                       "dad",  (0.38,0.32,0.28), "ren_eyes.png"),
):
    od = os.path.join(AV_OUT, name); os.makedirs(od, exist_ok=True)
    tp = os.path.join(AI_DIR, tex_fn) if tex_fn else None
    skin = paint_body(mode, tp, os.path.join(od, "body.png"))
    accs = copy_hair(od, hair_src, tint)
    shutil.copyfile(os.path.join(AI_DIR, eye_file), os.path.join(od, "face.png"))
    parts = json.loads(json.dumps(kai["parts"]))
    parts["Head"]["color"] = [round(float(x),4) for x in skin]
    parts["Head"]["texture"] = "face.png"
    json.dump(dict(name=name, rig="R6", height=1.0, parts=parts, accessories=accs), open(os.path.join(od, "avatar.json"), "w"))

# ---------------------------------------------------------------------------
# 2. Build ONE clean crisp studio showcase frame showing ALL assets!
# ---------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.engine = "BLENDER_EEVEE"
scn.eevee.taa_render_samples = 16
scn.render.resolution_x = 1440
scn.render.resolution_y = 960
scn.render.image_settings.file_format = "PNG"
scn.view_settings.view_transform = "Filmic"
scn.view_settings.look = "Medium High Contrast"
scn.view_settings.exposure = 0.15

w = bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.16, 0.20, 0.26, 1.0)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.85

def mat_s(n, rgb, rough=0.45, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(n); m.use_nodes = True; bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*rgb, 1.0); bs.inputs["Roughness"].default_value = rough; bs.inputs["Metallic"].default_value = metal
    if emit > 0: bs.inputs["Emission Color"].default_value = (*rgb, 1.0); bs.inputs["Emission Strength"].default_value = emit
    return m

def mat_tb(n, p, scale=0.25, rough=0.55):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = rough
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale,scale,scale)
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(p, check_existing=True); tx.projection = "BOX"
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"]); nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
    return m

def mat_uv(n, p, emit=0.35):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(p, check_existing=True)
    nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
    if emit > 0: nt.links.new(tx.outputs["Color"], bs.inputs["Emission Color"]); bs.inputs["Emission Strength"].default_value = emit
    return m

def bx(n, loc, scale, mat, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=tuple(math.radians(a) for a in rot))
    o = bpy.context.active_object; o.name = n; o.scale = scale; o.data.materials.append(mat); return o

# Studio stage floor + backdrop panels representing all 5 NEW sets!
bx("stage_floor", (0, 2, -0.15), (34, 18, 0.3), mat_s("Floor", (0.20, 0.22, 0.28), 0.32))
# 5 Set Backdrop Cards across the rear wall (House, Diner, Train, December Shop, Dusk Memorial)
set_cards = [
    (-9.6, mat_tb("S1_House", os.path.join(AI_DIR, "town_house_wall.png"), 0.14)),
    (-4.8, mat_tb("S2_Diner", os.path.join(AI_DIR, "yandere_wood_floor.png"), 0.18)),
    ( 0.0, mat_tb("S3_Train", os.path.join(AI_DIR, "tex_station_tiles.png"), 0.22)),
    ( 4.8, mat_tb("S4_Xmas",  os.path.join(AI_DIR, "town_shop_fronts.png"), 0.12)),
    ( 9.6, mat_s("S5_Mem",    (0.18, 0.24, 0.34), 0.65)),
]
for cx, mt in set_cards:
    bx(f"setcard_{cx}", (cx, -4.5, 4.6), (4.4, 0.35, 8.2), mt)
    bx(f"settrim_{cx}", (cx, -4.3, 8.75), (4.5, 0.42, 0.22), mat_s("Trim", (0.85,0.88,0.92), 0.35))

# 3 Characters center stage!
aven = rbx_import.import_avatar(os.path.join(AV_OUT, "aven_cozy"), name="aven")
aven["root"].location = Vector((-4.6, 0.6, 0.0))
rose = rbx_import.import_avatar(os.path.join(AV_OUT, "rose_cozy"), name="rose")
rose["root"].location = Vector((-1.4, 0.6, 0.0))
dad  = rbx_import.import_avatar(os.path.join(AV_OUT, "dad_cozy"), name="dad")
dad["root"].location  = Vector((1.8, 0.6, 0.0))

# PROP 1: Crooked Hand-Knitted Red/Cream Scarf on AVEN (one end visibly longer!)
m_red = mat_s("ScarfRed", (0.78, 0.16, 0.22), 0.78)
m_crm = mat_s("ScarfCream", (0.94, 0.88, 0.78), 0.80)
bx("sc_ring", (-4.6, 0.6, 3.92), (1.36, 1.30, 0.36), m_red)
bx("sc_stripe", (-4.6, 1.24, 3.92), (1.28, 0.08, 0.12), m_crm)
bx("sc_short", (-4.95, 1.22, 3.25), (0.34, 0.14, 1.15), m_red, rot=(0, 8, 0))
bx("sc_long",  (-4.22, 1.22, 2.75), (0.36, 0.14, 2.15), m_red, rot=(0, -6, 0))
bx("sc_long_c", (-4.20, 1.29, 2.02), (0.36, 0.05, 0.16), m_crm, rot=(0, -6, 0))

# PROP 2: Dad's Folding Wooden Chair (left of center, x=-8.2)
m_wd = mat_s("ChairWood", (0.48, 0.30, 0.18), 0.62)
bx("ch_seat", (-8.2, 0.8, 1.45), (1.7, 1.5, 0.16), m_wd)
bx("ch_back", (-8.2, 0.1, 2.55), (1.7, 0.16, 2.1), m_wd)
for lx in (-8.9, -7.5):
    for ly in (0.15, 1.45):
        bx(f"ch_l_{lx}_{ly}", (lx, ly, 0.72), (0.14, 0.14, 1.45), m_wd)

# PROP 3: Diner Table + Fries/Burger Plate (right side, x=5.0)
m_tbl = mat_s("DinerTbl", (0.82, 0.24, 0.26), 0.32)
m_plt = mat_s("PlateW", (0.96, 0.96, 0.94), 0.22)
m_fry = mat_s("Fries", (0.95, 0.76, 0.22), 0.55)
bx("dn_top", (5.0, 1.1, 1.85), (2.5, 1.6, 0.16), m_tbl)
bx("dn_leg", (5.0, 1.1, 0.92), (0.28, 0.28, 1.85), mat_s("Chr", (0.8,0.82,0.86), 0.2, 0.9))
bpy.ops.mesh.primitive_cylinder_add(radius=0.52, depth=0.08, location=(4.55, 1.15, 1.97)); bpy.context.active_object.data.materials.append(m_plt)
for fi in range(5):
    bx(f"fry_{fi}", (4.40 + fi*0.07, 1.18, 2.12), (0.06, 0.06, 0.34), m_fry, rot=(fi*8, -12 + fi*6, 0))
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.28, location=(5.55, 1.12, 2.12)); bo = bpy.context.active_object; bo.scale=(1.1,1.1,0.65); bo.data.materials.append(mat_s("Burger", (0.68,0.44,0.22), 0.65))

# PROP 4: Smartphone w/ Sleeping Photo (floating cleanly x=5.0, z=3.7)
bx("ph_body", (5.0, 1.2, 3.85), (0.88, 0.10, 1.62), mat_s("PhB", (0.10,0.10,0.14), 0.25, 0.6))
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(5.0, 1.26, 3.85), rotation=(math.radians(90), 0, math.radians(180)))
ps = bpy.context.active_object; ps.scale = (0.76, 1.44, 1.0)
ph_img = os.path.join(AI_DIR, "phone_photo_rose_ai.png")
ps.data.materials.append(mat_uv("PhScr", ph_img) if os.path.exists(ph_img) else mat_s("PhG", (0.35,0.62,0.95), 0.2, emit=0.9))

# PROP 5: Christmas Tree + Wrapped Gift Boxes (x=8.4)
m_pine = mat_s("Pine", (0.12, 0.42, 0.20), 0.72)
for rz, rad, hh in ((2.0, 1.35, 1.9), (3.3, 1.05, 1.6), (4.4, 0.72, 1.3)):
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=rad, radius2=0.08, depth=hh, location=(8.4, 0.8, rz))
    bpy.context.active_object.data.materials.append(m_pine)
bx("xm_trunk", (8.4, 0.8, 0.6), (0.42, 0.42, 1.2), m_wd)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.22, location=(8.4, 0.8, 5.25)); bpy.context.active_object.data.materials.append(mat_s("Star", (1.0,0.88,0.28), 0.2, emit=3.0))
for lx, ly, lz, colr in ((7.8,1.5,2.2,(1,0.25,0.25)), (9.0,1.45,2.4,(0.25,0.65,1)), (8.3,1.65,3.2,(1,0.85,0.2)), (8.8,1.35,3.6,(1,0.3,0.65))):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=(lx, ly, lz)); bpy.context.active_object.data.materials.append(mat_s(f"Bulb_{lx}", colr, 0.2, emit=2.8))
bx("gf1", (7.6, 2.2, 0.50), (0.95, 0.95, 0.95), mat_s("GiftR", (0.85,0.16,0.22), 0.42))
bx("gf1_rib", (7.6, 2.2, 0.50), (0.16, 0.99, 0.99), mat_s("Gold", (0.95,0.78,0.22), 0.30, 0.5))
bx("gf2", (9.1, 2.3, 0.38), (0.78, 0.78, 0.75), mat_s("GiftG", (0.18,0.58,0.32), 0.42))

# PROP 6: Respectful Memorial Candle + Framed Photo (x=11.0, y=1.5)
bx("mem_ped", (10.9, 1.4, 0.95), (1.4, 1.1, 1.9), mat_s("Stone", (0.48,0.50,0.54), 0.65))
bx("mem_frame", (10.9, 1.25, 2.65), (0.95, 0.12, 1.25), mat_s("BlkFr", (0.12,0.12,0.14), 0.35))
bpy.ops.mesh.primitive_cylinder_add(radius=0.12, depth=0.45, location=(10.55, 1.65, 2.12)); bpy.context.active_object.data.materials.append(mat_s("Wax", (0.98,0.96,0.90), 0.45))
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(10.55, 1.65, 2.45)); flm = bpy.context.active_object; flm.scale=(0.8,0.8,1.5); flm.data.materials.append(mat_s("Flame", (1.0,0.76,0.25), 0.1, emit=6.0))

# Balanced crisp studio 3-point lighting
bpy.ops.object.light_add(type="AREA", location=(8.0, 14.0, 11.0)); kl = bpy.context.active_object; kl.data.energy = 680.0; kl.data.size = 10.0; kl.data.color = (1.0, 0.96, 0.90)
kl.rotation_euler = (Vector((0, 0.5, 2.8)) - kl.location).to_track_quat("-Z", "Y").to_euler()
bpy.ops.object.light_add(type="AREA", location=(-10.0, 12.0, 8.0)); fl = bpy.context.active_object; fl.data.energy = 320.0; fl.data.size = 10.0; fl.data.color = (0.82, 0.90, 1.0)
fl.rotation_euler = (Vector((0, 0.5, 2.8)) - fl.location).to_track_quat("-Z", "Y").to_euler()

cd = bpy.data.cameras.new("C"); cd.lens = 30.0
co = bpy.data.objects.new("C", cd); scn.collection.objects.link(co)
co.location = Vector((0.8, 22.8, 5.2))
co.rotation_euler = (Vector((0.8, 0.2, 3.0)) - co.location).to_track_quat("-Z", "Y").to_euler()
scn.camera = co

raw = os.path.abspath("_raw_assets.png")
scn.render.filepath = raw
bpy.ops.render.render(write_still=True)

# Burn crisp labels directly onto the single frame!
im = Image.open(raw).convert("RGB")
d = ImageDraw.Draw(im)
try:
    f_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
    f_sm  = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
except Exception:
    f_big = f_sm = ImageFont.load_default()

d.rectangle((0, 0, 1440, 74), fill=(12, 16, 22))
d.text((28, 18), "SEE YOU TOMORROW, LOVE — ALL 3 CHARACTERS, 6 PROPS & 5 NEW SETS", font=f_big, fill=(255, 255, 255))
labels = [
    (110, 895, "SET 1: House\n+ Dad's Chair"),
    (360, 895, "AVEN (MC)\n+ Crooked Scarf"),
    (595, 895, "ROSE (GF)\nCozy Sweater"),
    (800, 895, "DAD\nCoat & Tie"),
    (995, 895, "Diner Plate\n+ Phone Photo"),
    (1200, 895, "Xmas Tree\n+ Gifts"),
    (1345, 895, "Memorial\nCandle"),
]
for lx, ly, txt in labels:
    d.rectangle((lx-82, ly-6, lx+90, ly+52), fill=(10, 14, 20))
    d.text((lx-74, ly), txt, font=f_sm, fill=(225, 240, 232))
# Top set tags
for lx, txt in ((190,"HOUSE"), (465,"DINER"), (720,"TRAIN"), (975,"DEC SHOP"), (1235,"MEMORIAL")):
    d.rectangle((lx-72, 86, lx+72, 122), fill=(12,16,22))
    d.text((lx-62, 90), txt, font=f_sm, fill=(255, 215, 140))

im.save(os.path.abspath("all_assets_one_frame.png"))
print("Saved all_assets_one_frame.png")
