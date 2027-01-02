"""See You Tomorrow, Love — 720p Renderer using ONLY ready-made GLBs (house + chair + diner + sakura)."""
import json, math, os, shutil, sys, bpy, numpy as np
from mathutils import Vector
from PIL import Image

ROOT = os.path.abspath(".")
AI_DIR, SK_DIR, BUILD_DIR = [os.path.join(ROOT, x) for x in ("ai_assets", "story_kit", "storykit_build")]
AV_CLASSIC = os.path.join(SK_DIR, "assets", "avatars_classic")
AV_OUT = os.path.join(ROOT, "tomorrow_avatars")
os.makedirs(AV_OUT, exist_ok=True)
sys.path.insert(0, os.path.join(SK_DIR, "blender"))
import rbx_import

TIMELINE = json.load(open(os.path.join(BUILD_DIR, "timeline.json")))
FPS, W, H = TIMELINE["fps"], TIMELINE["width"], TIMELINE["height"]
SEG_IDX = int(os.environ.get("SEG_IDX", "0"))
NUM_SEGS = int(os.environ.get("NUM_SEGS", str(TIMELINE["num_workers"])))
SAMPLES = int(os.environ.get("SAMPLES", "8"))
OUT_FRAMES = os.path.join(BUILD_DIR, f"frames_{SEG_IDX}")
os.makedirs(OUT_FRAMES, exist_ok=True)

# Build Aven, Rose, Dad cleanly (locked eyes!)
kai = json.load(open(os.path.join(AV_CLASSIC, "kai", "avatar.json")))
def hex01(h): h = h.lstrip("#"); return np.array([int(h[i:i+2],16)/255.0 for i in (0,2,4)], dtype=np.float64)
def paint_body(mode, tex_path, out_path):
    BW, BH = 1024, 512
    img = np.zeros((BH, BW, 3), dtype=np.float64); filled = np.zeros((BH, BW), dtype=bool)
    sw = np.asarray(Image.open(tex_path).convert("RGB"), dtype=np.float64)/255.0 if tex_path and os.path.exists(tex_path) else None
    sh, sw_w = sw.shape[:2] if sw is not None else (1, 1)
    skin, navy, cream, dad_coat, dad_shirt, pants, shoe_d = hex01("#F6DFCE"), hex01("#1F2A44"), hex01("#F2E6DA"), hex01("#3B332C"), hex01("#CFD6DC"), hex01("#3C4656"), hex01("#261D1A")
    for p_key in ("Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg"):
        part = kai["parts"][p_key]
        V, T, N = np.array(part["verts"]), np.array(part["uvs"]), np.array(part["normals"])
        P = T * np.array([BW, BH])
        for f in part["faces"]:
            (x0,y0),(x1,y1),(x2,y2) = P[f[0]], P[f[1]], P[f[2]]
            area = (x1-x0)*(y2-y0) - (x2-x0)*(y1-y0)
            if abs(area) < 1e-9: continue
            xa, xb = max(int(np.floor(min(x0,x1,x2)))-1,0), min(int(np.ceil(max(x0,x1,x2)))+1,BW)
            ya, yb = max(int(np.floor(min(y0,y1,y2)))-1,0), min(int(np.ceil(max(y0,y1,y2)))+1,BH)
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

# story-kit camera curves
BELL = (0.03, 0.08, 0.16, 0.21, 0.17, 0.14, 0.11, 0.08, 0.04, 0.01)
WHIP_LAND, DECAY = 0.33, 0.85
def _cum(v):
    t = float(sum(v)); c = [0.0]
    for x in v: c.append(c[-1] + x / t)
    return c
BELL_CUM = _cum(BELL)
def eval_curve(cum, fr):
    if fr <= 0: return 0.0
    if fr >= len(cum) - 1: return 1.0
    i = int(fr); return cum[i] + (cum[i+1] - cum[i]) * (fr - i)
def ease_out_drift(fr30, decay=DECAY, drift_pct=0.42):
    return 1.0 - (decay ** max(0.0, fr30)), (drift_pct / 100.0) * max(0.0, fr30)

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene; scn.render.engine = "BLENDER_EEVEE"; scn.eevee.taa_render_samples = SAMPLES
scn.render.resolution_x = W; scn.render.resolution_y = H; scn.render.fps = FPS
scn.render.image_settings.file_format = "PNG"; scn.view_settings.view_transform = "Filmic"
scn.view_settings.look = "Medium High Contrast"; scn.view_settings.exposure = 0.16
world = bpy.data.worlds.new("W"); scn.world = world; world.use_nodes = True; bg = world.node_tree.nodes["Background"]

def mat_s(n, rgb, rough=0.45, emit=0.0):
    m = bpy.data.materials.new(n); m.use_nodes = True; bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*rgb,1.0); bs.inputs["Roughness"].default_value = rough
    if emit > 0: bs.inputs["Emission Color"].default_value = (*rgb,1.0); bs.inputs["Emission Strength"].default_value = emit
    return m
def mat_tb(n, p, scale=0.14, rough=0.58):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = rough
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale,scale,scale)
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(p, check_existing=True); tx.projection = "BOX"
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"]); nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
    return m
def move_col(o, col):
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o)
def bx(n, loc, scale, mat, rot=(0,0,0), col=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=tuple(math.radians(a) for a in rot))
    o = bpy.context.active_object; o.name = n; o.scale = scale; o.data.materials.append(mat)
    if col: move_col(o, col)
    return o
def import_glb(fn, loc, scale=3.8, rot_z=0.0, col=None):
    p = os.path.join(AI_DIR, fn)
    if not os.path.exists(p): return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    added = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(f"glb_{fn}", None); (col or scn.collection).objects.link(root)
    root.location = Vector(loc); root.scale = (scale, scale, scale); root.rotation_euler = (0, 0, math.radians(rot_z))
    for o in added:
        if o.parent is None: o.parent = root
    return root
def vis(col, v): col.hide_render = not v; col.hide_viewport = not v

# Ground + ready-made GLB house + ready-made GLB chair + sakura tree!
col_house = bpy.data.collections.new("Set_House"); scn.collection.children.link(col_house)
bx("h_road", (0, 10, -0.15), (90, 60, 0.2), mat_tb("Road", os.path.join(AI_DIR, "town_road_asphalt.png"), 0.08, 0.65), col=col_house)
import_glb("japanese_wooden_house.glb", (0.0, -7.2, 0.0), scale=2.2, rot_z=0, col=col_house)
import_glb("chairCushion.glb", (-4.2, 0.8, 0.0), scale=4.2, rot_z=180, col=col_house)
import_glb("pottedPlant.glb", (4.2, -0.8, 0.0), scale=4.2, col=col_house)
import_glb("sakura_mystical.glb", (-7.5, -1.5, 0.0), scale=1.9, col=col_house)
bpy.ops.object.light_add(type="SUN", location=(12, 16, 14)); s1 = bpy.context.active_object; s1.data.energy = 3.2; s1.data.color = (1.0, 0.86, 0.70)
s1.rotation_euler = (Vector((0,0,2.5)) - s1.location).to_track_quat("-Z","Y").to_euler(); move_col(s1, col_house)

# Diner set using ready-made GLBs!
col_diner = bpy.data.collections.new("Set_Diner"); scn.collection.children.link(col_diner)
bx("d_floor", (0, 4, -0.15), (36, 26, 0.2), mat_tb("DFloor", os.path.join(AI_DIR, "yandere_wood_floor.png"), 0.20, 0.42), col=col_diner)
bx("d_wall", (0, -4.5, 5.2), (36, 0.4, 11.0), mat_s("DWall", (0.92, 0.84, 0.74), 0.75), col=col_diner)
import_glb("tableCloth.glb", (0.0, 1.0, 0.0), scale=4.0, col=col_diner)
import_glb("benchCushion.glb", (-2.6, 1.0, 0.0), scale=3.8, rot_z=90, col=col_diner)
import_glb("benchCushion.glb", (2.6, 1.0, 0.0), scale=3.8, rot_z=-90, col=col_diner)
import_glb("lampRoundFloor.glb", (4.8, -1.5, 0.0), scale=3.6, col=col_diner)
bpy.ops.object.light_add(type="AREA", location=(4, 8, 8)); dl = bpy.context.active_object; dl.data.energy = 360.0; dl.data.size = 7.0; dl.data.color = (1.0, 0.90, 0.76)
dl.rotation_euler = (Vector((0,0.5,3.2)) - dl.location).to_track_quat("-Z","Y").to_euler(); move_col(dl, col_diner)

# Peaceful Dusk Memorial set using ready-made GLBs!
col_mem = bpy.data.collections.new("Set_Memorial"); scn.collection.children.link(col_mem)
bx("m_ground", (0, 8, -0.15), (90, 60, 0.2), mat_s("MG", (0.16, 0.19, 0.24), 0.65), col=col_mem)
import_glb("japanese_wooden_house.glb", (0.0, -8.5, 0.0), scale=2.1, col=col_mem)
import_glb("benchCushion.glb", (-3.8, 0.6, 0.0), scale=3.8, rot_z=180, col=col_mem)
import_glb("sideTable.glb", (3.6, 0.8, 0.0), scale=4.0, col=col_mem)
import_glb("lampRoundTable.glb", (3.6, 0.8, 1.85), scale=3.2, col=col_mem)
import_glb("sakura_mystical.glb", (7.4, -1.2, 0.0), scale=1.9, col=col_mem)
bpy.ops.object.light_add(type="AREA", location=(-6, 10, 8)); ml = bpy.context.active_object; ml.data.energy = 260.0; ml.data.size = 9.0; ml.data.color = (0.76, 0.86, 1.0)
ml.rotation_euler = (Vector((0,0.5,3.2)) - ml.location).to_track_quat("-Z","Y").to_euler(); move_col(ml, col_mem)

# Characters + crooked red/cream knitted scarf attached cleanly to Aven's Torso!
aven = rbx_import.import_avatar(os.path.join(AV_OUT, "aven_cozy"), name="aven")
rose = rbx_import.import_avatar(os.path.join(AV_OUT, "rose_cozy"), name="rose")
dad  = rbx_import.import_avatar(os.path.join(AV_OUT, "dad_cozy"),  name="dad")

m_red, m_crm = mat_s("ScarfR", (0.78,0.16,0.22), 0.78), mat_s("ScarfC", (0.94,0.88,0.78), 0.80)
for nm, loc, sc, rt in (
    ("sc_ring", (0,0,0.92), (1.36,1.30,0.36), (0,0,0)),
    ("sc_short", (-0.34,0.62,0.25), (0.34,0.14,1.15), (0,8,0)),
    ("sc_long",  (0.36,0.62,-0.25), (0.36,0.14,2.15), (0,-6,0)),
    ("sc_longc", (0.38,0.69,-0.98), (0.36,0.05,0.16), (0,-6,0)),
):
    o = bx(nm, loc, sc, m_crm if nm=="sc_longc" else m_red, rot=rt)
    o.parent = aven["parts"]["Torso"]

def pose(rig, pos, yaw=0.0, t=0.0, talking=False, sad=False):
    rig["root"].location = Vector(pos); rig["root"].rotation_euler = (0, 0, math.radians(yaw))
    j = rig["joints"]
    if "Torso" in j: j["Torso"].location.z = 3.0 + math.sin(t*2.0)*0.04; j["Torso"].rotation_euler = (0.10 if sad else 0.0, 0, 0)
    if "Head" in j: j["Head"].rotation_euler = (0.18 if sad else math.sin(t*1.4)*0.025, 0, math.sin(t*2.6)*0.05 if talking else 0.0)
    if "Right Arm" in j: j["Right Arm"].rotation_euler = (-0.55 - abs(math.sin(t*4.2))*0.20, 0, 0.04) if talking else (math.sin(t*1.6)*0.04, 0, -0.04)

cd = bpy.data.cameras.new("C"); co = bpy.data.objects.new("C", cd); scn.collection.objects.link(co); scn.camera = co
def cam(pos, tgt, lens=40.0, roll=0.0):
    co.location = Vector(pos); cd.lens = lens; cd.shift_y = -0.04
    e = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); e.rotate_axis("Z", math.radians(roll)); co.rotation_euler = e

LOOP_POS, LOOP_TGT = (0.0, 12.2, 4.7), (0.0, 0.5, 4.1)

def render_beat(b):
    st, ct, spk = b["set"], b["cam"], b["speaker"]
    vis(col_house, st == "house"); vis(col_diner, st == "diner"); vis(col_mem, st == "memorial")
    bg.inputs[0].default_value = (0.94,0.78,0.66,1) if st=="house" else ((0.30,0.24,0.22,1) if st=="diner" else (0.14,0.18,0.28,1))
    bg.inputs[1].default_value = 0.95 if st=="house" else (0.55 if st=="diner" else 0.45)
    n_f = b["n_frames"]
    for lf in range(n_f):
        gf = b["start_frame"] + lf; t = lf / float(FPS); fr30 = t * 30.0
        prog = lf / max(1.0, n_f - 1.0); ease, drift = ease_out_drift(fr30, drift_pct=0.40)
        aven_p, rose_p, dad_p = (1.35, 0.9, 0.0), (-1.35, 0.9, 0.0), (-4.2, 1.35, 0.0)
        vis(aven["collection"], True)
        vis(rose["collection"], st != "memorial")
        vis(dad["collection"], ct in ("dad_chair_cu", "dad_talk_cu", "memorial_push"))
        pose(aven, aven_p, -16, t, spk=="aven", sad=(st=="memorial"))
        pose(rose, rose_p, 16, t+0.6, spk=="rose")
        pose(dad, (-1.8, 0.9, 0.0) if st=="memorial" else dad_p, 18, t+1.1, spk=="dad", sad=(st=="memorial"))

        if ct == "hook_loop_frame":
            cam((LOOP_POS[0], LOOP_POS[1] - 1.4*ease - 0.8*drift, LOOP_POS[2]), LOOP_TGT, 34.0 + 3.0*ease)
        elif ct == "whip_rose_cu":
            h = Vector(rose_p) + Vector((0,0,4.52)); wx = -1.8*(WHIP_LAND**max(0.0,fr30))
            cam((h.x + wx + 0.3, h.y + 5.2 - 0.6*ease, h.z + 0.12), h, 49.0, -2.0)
        elif ct == "dad_chair_cu":
            cam((-4.2, 8.6 - 1.2*ease, 3.8), (-4.2, 0.9, 2.9), 40.0)
        elif ct == "dad_talk_cu":
            h = Vector(dad_p) + Vector((0,0,4.55)); cam((h.x + 0.3, h.y + 5.2 - 0.5*ease, h.z + 0.12), h, 50.0)
        elif ct == "fly_diner":
            ang = math.radians(-30 + 40*prog); rad = 11.4 - 2.0*prog
            cam((math.sin(ang)*rad, math.cos(ang)*rad, 4.1 + 1.0*(1-prog)), (0,0.8,3.6), 34.0 + 4.0*prog)
        elif ct == "rose_diner_cu":
            h = Vector(rose_p) + Vector((0,0,4.52)); cam((h.x - 0.25, h.y + 5.0 - 0.5*ease, h.z + 0.10), h, 52.0, 1.8)
        elif ct == "scarf_cu":
            cam((1.35, 6.1 - 0.8*ease - 0.4*drift, 3.7), (1.35, 1.4, 3.3), 50.0)
        elif ct == "romantic_rose_cu":
            h = Vector(rose_p) + Vector((0,0,4.52)); cam((h.x - 0.25, h.y + 4.9 - 0.6*ease, h.z + 0.10), h, 52.0, 1.6)
        elif ct == "romantic_aven_cu":
            h = Vector(aven_p) + Vector((0,0,4.55)); cam((h.x + 0.25, h.y + 4.9 - 0.6*ease, h.z + 0.10), h, 52.0)
        elif ct == "memorial_push":
            cam((0.0, 10.6 - 1.5*ease - 0.6*drift, 4.5), (-0.2, 0.8, 3.8), 38.0 + 3.0*drift)
        elif ct == "loop_end_match":
            cam((LOOP_POS[0], LOOP_POS[1] - 1.8*(1.0-prog), LOOP_POS[2]), LOOP_TGT, 34.0 + 3.0*(1.0-prog))
        else:
            cam((0.0, 11.2 - 1.2*ease - 0.6*drift, 4.6), (0.0, 0.7, 3.9), 36.0)
        scn.render.filepath = os.path.join(OUT_FRAMES, f"f_{gf:05d}.png"); bpy.ops.render.render(write_still=True)

for b in [b for b in TIMELINE["beats"] if b["index"] % NUM_SEGS == SEG_IDX]: render_beat(b)
print(f"Worker {SEG_IDX} done.")
