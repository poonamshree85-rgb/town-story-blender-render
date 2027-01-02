"""All-in-One 3D Showcase using REAL ready-made Kenney .glb models + Aven/Rose/Dad."""
import json, math, os, shutil, sys
import bpy, numpy as np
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

kai = json.load(open(os.path.join(AV_CLASSIC, "kai", "avatar.json")))
def hex01(h): h = h.lstrip("#"); return np.array([int(h[i:i+2],16)/255.0 for i in (0,2,4)], dtype=np.float64)

def paint_body(mode, tex_path, out_path):
    W, H = 1024, 512
    img = np.zeros((H, W, 3), dtype=np.float64); filled = np.zeros((H, W), dtype=bool)
    sw = np.asarray(Image.open(tex_path).convert("RGB"), dtype=np.float64)/255.0 if tex_path and os.path.exists(tex_path) else None
    sh, sw_w = sw.shape[:2] if sw is not None else (1, 1)
    skin, navy, cream, dad_coat, dad_shirt, pants, shoe_d = hex01("#F6DFCE"), hex01("#1F2A44"), hex01("#F2E6DA"), hex01("#3B332C"), hex01("#CFD6DC"), hex01("#3C4656"), hex01("#261D1A")
    for p_key in ("Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg"):
        part = kai["parts"][p_key]
        V, T, N = np.array(part["verts"]), np.array(part["uvs"]), np.array(part["normals"])
        P = T * np.array([W, H])
        for f in part["faces"]:
            (x0,y0),(x1,y1),(x2,y2) = P[f[0]], P[f[1]], P[f[2]]
            area = (x1-x0)*(y2-y0) - (x2-x0)*(y1-y0)
            if abs(area) < 1e-9: continue
            xa, xb = max(int(np.floor(min(x0,x1,x2)))-1,0), min(int(np.ceil(max(x0,x1,x2)))+1,W)
            ya, yb = max(int(np.floor(min(y0,y1,y2)))-1,0), min(int(np.ceil(max(y0,y1,y2)))+1,H)
            if xa>=xb or ya>=yb: continue
            gx, gy = np.meshgrid(np.arange(xa,xb)+0.5, np.arange(ya,yb)+0.5)
            w1 = ((gx-x0)*(y2-y0) - (x2-x0)*(gy-y0))/area; w2 = ((x1-x0)*(gy-y0) - (gx-x0)*(y1-y0))/area; w0 = 1.0 - w1 - w2
            mask = (w0>=-0.02)&(w1>=-0.02)&(w2>=-0.02)
            if not mask.any(): continue
            pos = w0[mask,None]*V[f[0]] + w1[mask,None]*V[f[1]] + w2[mask,None]*V[f[2]]
            nrm = w0[mask,None]*N[f[0]] + w1[mask,None]*N[f[1]] + w2[mask,None]*N[f[2]]
            px, py = pos[:,0], pos[:,1]; col = np.zeros((len(pos),3), dtype=np.float64)
            if p_key == "Torso":
                u_s = np.clip((px+1)/2,0,0.999); v_s = np.clip((1-py)/2,0,0.999)
                ix = np.clip(((1-u_s)*(sw_w-1)).astype(int),0,sw_w-1); iy = np.clip((v_s*(sh-1)).astype(int),0,sh-1)
                ifr = nrm[:,2] < -0.5
                if mode == "dad":
                    col[:] = dad_coat; col[(np.abs(px)<0.28)&(py>-0.25)&ifr] = dad_shirt; col[(np.abs(px)<0.07)&(py>-0.35)&ifr] = hex01("#6D3232")
                elif mode == "rose":
                    col[:] = cream
                    if sw is not None: col[ifr] = sw[iy[ifr], ix[ifr]]
                else:
                    col[:] = navy
                    if sw is not None: col[ifr] = sw[iy[ifr], ix[ifr]]
            elif "Arm" in p_key:
                col[:] = dad_coat if mode=="dad" else (cream if mode=="rose" else navy); col[py<-0.58] = skin
            else:
                col[:] = hex01("#2C354A") if mode=="rose" else (hex01("#4A443D") if mode=="dad" else pants); col[py<-0.82] = shoe_d
            yy, xx = np.nonzero(mask); img[yy+ya,xx+xa] = col*(1.0-0.05*(1.0-(py+1.0)/2.0))[:,None]; filled[yy+ya,xx+xa] = True
    for _ in range(8):
        if filled.all(): break
        acc = np.zeros_like(img); cnt = np.zeros(filled.shape)
        for dy, dx in ((0,1),(0,-1),(1,0),(-1,0)):
            sm = np.roll(filled,(dy,dx),(0,1)); acc += np.roll(img,(dy,dx),(0,1))*sm[:,:,None]; cnt += sm
        nw = (~filled)&(cnt>0); img[nw] = acc[nw]/cnt[nw][:,None]; filled |= nw
    Image.fromarray((np.clip(img,0,1)*255+0.5).astype(np.uint8),"RGB").convert("RGBA").save(out_path)
    return skin

def copy_hair(out_dir, src_av, tint):
    src_dir = os.path.join(AV_CLASSIC, src_av); jp = os.path.join(src_dir, "avatar.json"); accs = []
    if os.path.exists(jp):
        for a in json.load(open(jp)).get("accessories", []):
            a2 = dict(a)
            if a2.get("texture") and os.path.exists(os.path.join(src_dir, a2["texture"])):
                dst = f"hr_{src_av}_{a2['texture']}"
                arr = np.asarray(Image.open(os.path.join(src_dir, a2["texture"])).convert("RGBA")).astype(np.float32)
                for c in range(3): arr[:,:,c] = np.clip(arr[:,:,c]*tint[c], 0, 255)
                Image.fromarray(arr.astype(np.uint8),"RGBA").save(os.path.join(out_dir, dst)); a2["texture"] = dst
            accs.append(a2)
    return accs

for name, mode, tex_fn, hair_src, tint, eye_file in (
    ("aven_cozy", "aven", "yandere_boy_hoodie.png",   "remy", (0.14,0.14,0.18), "kuro_eyes.png"),
    ("rose_cozy", "rose", "yandere_girl_sweater.png", "lily", (0.42,0.25,0.20), "hana_eyes.png"),
    ("dad_cozy",  "dad",  None,                       "dad",  (0.38,0.32,0.28), "ren_eyes.png"),
):
    od = os.path.join(AV_OUT, name); os.makedirs(od, exist_ok=True)
    skin = paint_body(mode, os.path.join(AI_DIR, tex_fn) if tex_fn else None, os.path.join(od, "body.png"))
    accs = copy_hair(od, hair_src, tint); shutil.copyfile(os.path.join(AI_DIR, eye_file), os.path.join(od, "face.png"))
    parts = json.loads(json.dumps(kai["parts"])); parts["Head"]["color"] = [round(float(x),4) for x in skin]; parts["Head"]["texture"] = "face.png"
    json.dump(dict(name=name, rig="R6", height=1.0, parts=parts, accessories=accs), open(os.path.join(od, "avatar.json"), "w"))

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene; scn.render.engine = "BLENDER_EEVEE"; scn.eevee.taa_render_samples = 16
scn.render.resolution_x = 1440; scn.render.resolution_y = 960; scn.render.image_settings.file_format = "PNG"
scn.view_settings.view_transform = "Filmic"; scn.view_settings.look = "Medium High Contrast"; scn.view_settings.exposure = 0.22
w = bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.14,0.18,0.24,1.0)

def mat_s(n, rgb, rough=0.45, emit=0.0):
    m = bpy.data.materials.new(n); m.use_nodes = True; bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*rgb,1.0); bs.inputs["Roughness"].default_value = rough
    if emit > 0: bs.inputs["Emission Color"].default_value = (*rgb,1.0); bs.inputs["Emission Strength"].default_value = emit
    return m

def bx(n, loc, scale, mat, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=tuple(math.radians(a) for a in rot))
    o = bpy.context.active_object; o.name = n; o.scale = scale; o.data.materials.append(mat); return o

def import_glb(filename, loc, scale=3.2, rot_z=0.0):
    p = os.path.join(AI_DIR, filename)
    if not os.path.exists(p): return
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    added = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(f"glb_{filename}", None); scn.collection.objects.link(root)
    root.location = Vector(loc); root.scale = (scale, scale, scale); root.rotation_euler = (0, 0, math.radians(rot_z))
    for o in added:
        if o.parent is None: o.parent = root

# Clean polished studio stage
bx("stage_floor", (0, 1.5, -0.15), (36, 20, 0.3), mat_s("Floor", (0.19,0.22,0.28), 0.28))

# Real ready-made Kenney .glb models! (from camera at +Y looking -Y: +X is LEFT, -X is RIGHT)
import_glb("building-type-a.glb",  ( 9.5, -5.2, 0.0), scale=3.8, rot_z=180)
import_glb("benchCushion.glb",     ( 9.2,  0.6, 0.0), scale=3.8, rot_z=180)
import_glb("pottedPlant.glb",      ( 6.8, -0.6, 0.0), scale=4.2)
import_glb("sideTable.glb",        ( 5.0,  0.8, 0.0), scale=4.0)
import_glb("lampRoundTable.glb",   ( 5.0,  0.8, 1.85), scale=3.2)
import_glb("tableCloth.glb",       (-4.8,  0.8, 0.0), scale=4.0)
import_glb("chairCushion.glb",     (-7.6,  0.6, 0.0), scale=4.2, rot_z=180)
import_glb("lampRoundFloor.glb",   (-9.6, -0.4, 0.0), scale=3.6)

# 3 Locked Story Characters center stage!
aven = rbx_import.import_avatar(os.path.join(AV_OUT, "aven_cozy"), name="aven"); aven["root"].location = Vector(( 2.4, 0.8, 0.0))
rose = rbx_import.import_avatar(os.path.join(AV_OUT, "rose_cozy"), name="rose"); rose["root"].location = Vector(( 0.0, 0.8, 0.0))
dad  = rbx_import.import_avatar(os.path.join(AV_OUT, "dad_cozy"),  name="dad");  dad["root"].location  = Vector((-2.4, 0.8, 0.0))

# Crooked red/cream scarf on Aven (one end visibly longer!)
m_red, m_crm = mat_s("ScarfRed", (0.78,0.16,0.22), 0.78), mat_s("ScarfCream", (0.94,0.88,0.78), 0.80)
bx("sc_ring",   (2.4, 0.8, 3.92), (1.36, 1.30, 0.36), m_red)
bx("sc_stripe", (2.4, 1.44, 3.92), (1.28, 0.08, 0.12), m_crm)
bx("sc_short",  (2.05, 1.42, 3.25), (0.34, 0.14, 1.15), m_red, rot=(0,8,0))
bx("sc_long",   (2.78, 1.42, 2.75), (0.36, 0.14, 2.15), m_red, rot=(0,-6,0))
bx("sc_long_c", (2.80, 1.49, 2.02), (0.36, 0.05, 0.16), m_crm, rot=(0,-6,0))

# Studio 3-point lighting
bpy.ops.object.light_add(type="AREA", location=(8, 14, 11)); kl = bpy.context.active_object; kl.data.energy = 720.0; kl.data.size = 10.0; kl.data.color = (1.0,0.95,0.88)
kl.rotation_euler = (Vector((0,0.5,2.8)) - kl.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.object.light_add(type="AREA", location=(-10, 12, 8)); fl = bpy.context.active_object; fl.data.energy = 340.0; fl.data.size = 10.0; fl.data.color = (0.82,0.90,1.0)
fl.rotation_euler = (Vector((0,0.5,2.8)) - fl.location).to_track_quat("-Z","Y").to_euler()

cd = bpy.data.cameras.new("C"); cd.lens = 30.0
co = bpy.data.objects.new("C", cd); scn.collection.objects.link(co)
co.location = Vector((0.0, 22.8, 5.4)); co.rotation_euler = (Vector((0.0, 0.2, 2.9)) - co.location).to_track_quat("-Z","Y").to_euler(); scn.camera = co

raw = os.path.abspath("_raw_assets_v2.png"); scn.render.filepath = raw; bpy.ops.render.render(write_still=True)

im = Image.open(raw).convert("RGB"); d = ImageDraw.Draw(im)
f_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
f_sm  = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 21)
d.rectangle((0,0,1440,72), fill=(12,16,22))
d.text((28,17), "REAL READY-MADE KENNEY .GLB MODELS + AVEN, ROSE & DAD", font=f_big, fill=(255,255,255))
# Exact left-to-right labels matching +Y->-Y camera view!
for lx, txt in (
    (115,  "House GLB\n+ Bench GLB"),
    (360,  "SideTable\n+ Lamp + Plant"),
    (560,  "AVEN (MC)\n+ Scarf"),
    (720,  "ROSE (GF)\nCozy Sweater"),
    (890,  "DAD\nCoat & Tie"),
    (1080, "TableCloth\nGLB"),
    (1290, "ChairCushion\n+ FloorLamp"),
):
    d.rectangle((lx-82, 888, lx+88, 948), fill=(10,14,20))
    d.text((lx-74, 892), txt, font=f_sm, fill=(225,240,232))

im.save(os.path.abspath("all_assets_one_frame.png"))
print("Saved upgraded GLB all_assets_one_frame.png")
