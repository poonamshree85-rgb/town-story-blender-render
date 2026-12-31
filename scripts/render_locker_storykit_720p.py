"""Standalone 720p Story-Kit Locker Corridor + Suzukaze Tea Heartbreak Renderer (Ren MC, Aven, Rose)."""
import json
import math
import os
import sys
import bpy
from mathutils import Vector

ROOT = os.path.abspath(".")
AI_DIR = os.path.join(ROOT, "ai_assets")
AV_DIR = os.path.join(ROOT, "custom_avatars")
SK_DIR = os.path.join(ROOT, "story_kit")
BUILD_DIR = os.path.join(ROOT, "storykit_build")
sys.path.insert(0, os.path.join(SK_DIR, "blender"))
import rbx_import  # noqa: E402

TIMELINE = json.load(open(os.path.join(BUILD_DIR, "timeline.json")))
FPS = TIMELINE["fps"]
W, H = TIMELINE["width"], TIMELINE["height"]
SEG_IDX = int(os.environ.get("SEG_IDX", "0"))
NUM_SEGS = int(os.environ.get("NUM_SEGS", str(TIMELINE["num_workers"])))
SAMPLES = int(os.environ.get("SAMPLES", "8"))
OUT_FRAMES = os.path.join(BUILD_DIR, f"frames_{SEG_IDX}")
os.makedirs(OUT_FRAMES, exist_ok=True)

# story-kit/bounce/camera/shots.py measured camera curves
BELL = (0.03, 0.08, 0.16, 0.21, 0.17, 0.14, 0.11, 0.08, 0.04, 0.01)
SHOUT_IN = (0.45, 0.40, 0.15)
WHIP_LAND = 0.33
DECAY = 0.85


def _cum(vel):
    tot = float(sum(vel))
    c = [0.0]
    for v in vel:
        c.append(c[-1] + v / tot)
    return c


BELL_CUM = _cum(BELL)
SHOUT_CUM = _cum(SHOUT_IN)


def eval_curve(cum, fr):
    if fr <= 0:
        return 0.0
    if fr >= len(cum) - 1:
        return 1.0
    i = int(fr)
    return cum[i] + (cum[i + 1] - cum[i]) * (fr - i)


def ease_out_drift(fr30, decay=DECAY, drift_pct=0.35):
    return 1.0 - (decay ** max(0.0, fr30)), (drift_pct / 100.0) * max(0.0, fr30)


def mat_solid(name, rgb, rough=0.45, metal=0.0, spec=0.55, emit=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*rgb, 1.0)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in bs.inputs:
        bs.inputs["Specular IOR Level"].default_value = spec
    if emit > 0:
        bs.inputs["Emission Color"].default_value = (*rgb, 1.0)
        bs.inputs["Emission Strength"].default_value = emit
    if alpha < 1.0:
        bs.inputs["Alpha"].default_value = alpha
        m.blend_method = "BLEND" if hasattr(m, "blend_method") else "HASHED"
    return m


def mat_tex_box(name, path, scale=0.25, rough=0.30, spec=0.65, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]
    bs.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bs.inputs:
        bs.inputs["Specular IOR Level"].default_value = spec
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(path, check_existing=True)
    tx.projection = "BOX"
    tx.projection_blend = 0.12
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"])
    nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
    if emit > 0:
        nt.links.new(tx.outputs["Color"], bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = emit
    return m


def mat_uv(name, path, rough=0.42, emit=0.24):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]
    bs.inputs["Roughness"].default_value = rough
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(path, check_existing=True)
    nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
    if emit > 0:
        nt.links.new(tx.outputs["Color"], bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = emit
    return m


def move_to_col(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def box(name, loc, scale, mat, rot=(0, 0, 0), col=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=tuple(math.radians(a) for a in rot))
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.data.materials.append(mat)
    if col is not None:
        move_to_col(o, col)
    return o


def set_col_visible(col, vis):
    col.hide_render = not vis
    col.hide_viewport = not vis


# ---------------------------------------------------------------------------
# Scene & crisp 720p EEVEE
# ---------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.engine = "BLENDER_EEVEE"
scn.eevee.taa_render_samples = SAMPLES
scn.render.resolution_x = W
scn.render.resolution_y = H
scn.render.fps = FPS
scn.render.image_settings.file_format = "PNG"
scn.view_settings.view_transform = "Filmic"
scn.view_settings.look = "Medium High Contrast"
scn.view_settings.exposure = 0.14

world = bpy.data.worlds.new("W")
scn.world = world
world.use_nodes = True
bg_node = world.node_tree.nodes["Background"]

# ---------------------------------------------------------------------------
# SET 1: Sage-Green School Locker Corridor
# ---------------------------------------------------------------------------
col_locker = bpy.data.collections.new("Set_LockerCorridor")
scn.collection.children.link(col_locker)

m_floor = mat_tex_box("CorridorFloor", os.path.join(AI_DIR, "tex_station_tiles.png"), 0.25, rough=0.20, spec=0.78)
m_wall = mat_solid("CorridorWall", (0.93, 0.90, 0.84), rough=0.78)
m_base = mat_solid("Baseboard", (0.28, 0.39, 0.34), rough=0.52)
m_ceil = mat_solid("Ceiling", (0.90, 0.91, 0.94), rough=0.72)
m_lamp = mat_solid("CeilLamp", (1.0, 0.96, 0.88), rough=0.2, emit=3.8)
m_win_glow = mat_solid("WindowSun", (1.0, 0.94, 0.82), rough=0.1, emit=2.6)
m_locker = mat_solid("LockerSage", (0.28, 0.45, 0.39), rough=0.34, metal=0.28, spec=0.68)
m_locker_d = mat_solid("LockerDark", (0.16, 0.28, 0.24), rough=0.44, metal=0.28)
m_chrome = mat_solid("Chrome", (0.88, 0.90, 0.94), rough=0.14, metal=0.94, spec=0.90)
m_plate = mat_solid("NumPlate", (0.96, 0.95, 0.90), rough=0.42)
m_tape = mat_solid("PinkTape", (0.98, 0.70, 0.80), rough=0.42)
m_heart = mat_solid("HeartRed", (0.92, 0.14, 0.30), rough=0.28)
m_wood_trim = mat_solid("WoodTrim", (0.42, 0.28, 0.18), rough=0.58)

box("lk_floor", (0, 6.0, -0.1), (36.0, 28.0, 0.2), m_floor, col=col_locker)
box("lk_back_wall", (0, -2.3, 5.4), (36.0, 0.3, 11.2), m_wall, col=col_locker)
box("lk_left_wall", (-12.0, 6.0, 5.4), (0.4, 28.0, 11.2), m_wall, col=col_locker)
box("lk_right_wall", (12.0, 6.0, 5.4), (0.4, 28.0, 11.2), m_wall, col=col_locker)
box("lk_front_wall", (0, 19.5, 5.4), (36.0, 0.4, 11.2), m_wall, col=col_locker)
box("lk_baseboard", (0, -2.10, 0.28), (36.0, 0.12, 0.56), m_base, col=col_locker)
box("lk_ceiling", (0, 6.0, 10.8), (36.0, 28.0, 0.3), m_ceil, col=col_locker)
for lx in (-5.5, 0.0, 5.5):
    box(f"lk_lamp_{lx}", (lx, 2.5, 10.60), (3.4, 0.72, 0.12), m_lamp, col=col_locker)
for wy in (1.5, 6.5, 11.5):
    box(f"lk_win_{wy}", (11.75, wy, 5.6), (0.12, 3.6, 4.4), m_win_glow, col=col_locker)
    box(f"lk_win_sill_{wy}", (11.6, wy, 3.35), (0.35, 3.8, 0.18), m_wood_trim, col=col_locker)

for idx, cx in enumerate((-5.2, -2.6, 0.0, 2.6, 5.2)):
    box(f"lk_base_{idx}", (cx, -1.25, 0.22), (2.48, 1.68, 0.44), m_locker_d, col=col_locker)
    box(f"lk_body_{idx}", (cx, -1.25, 4.2), (2.42, 1.58, 7.55), m_locker, col=col_locker)
    box(f"lk_top_{idx}", (cx, -1.25, 8.05), (2.50, 1.70, 0.22), m_locker_d, col=col_locker)
    box(f"lk_door_{idx}", (cx, -0.40, 4.2), (2.18, 0.10, 7.12), m_locker, col=col_locker)
    for vz in (7.10, 6.92, 6.74, 6.56):
        box(f"lk_vent_{idx}_{vz}", (cx, -0.33, vz), (1.35, 0.06, 0.07), m_locker_d, col=col_locker)
    hx = cx - 0.94 if idx == 2 else cx + 0.86
    box(f"lk_handle_{idx}", (hx, -0.28, 3.95), (0.12, 0.14, 0.56), m_chrome, col=col_locker)
    box(f"lk_plate_{idx}", (cx, -0.33, 7.45), (0.68, 0.05, 0.26), m_plate, col=col_locker)

NOTE_POS = Vector((0.08, -0.31, 4.95))
bpy.ops.mesh.primitive_plane_add(
    size=1.0,
    location=NOTE_POS,
    rotation=(math.radians(90), math.radians(-1.2), math.radians(180)),
)
note_obj = bpy.context.active_object
note_obj.name = "HeroLoveNote"
note_obj.scale = (1.46, 1.94, 1.0)
note_obj.data.materials.append(mat_uv("HeroNoteMat", os.path.join(AI_DIR, "locker_note.png"), rough=0.42, emit=0.24))
move_to_col(note_obj, col_locker)

box("lk_tape_l", (NOTE_POS.x - 0.48, -0.295, NOTE_POS.z + 1.02), (0.44, 0.025, 0.14), m_tape, rot=(0, 12, 0), col=col_locker)
box("lk_tape_r", (NOTE_POS.x + 0.48, -0.295, NOTE_POS.z + 1.02), (0.44, 0.025, 0.14), m_tape, rot=(0, -12, 0), col=col_locker)
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=0.095, location=(NOTE_POS.x + 0.48, -0.29, NOTE_POS.z - 0.72))
hs = bpy.context.active_object
hs.scale = (1.1, 0.3, 1.0)
hs.data.materials.append(m_heart)
move_to_col(hs, col_locker)

bpy.ops.object.light_add(type="AREA", location=(8.5, 6.2, 6.8))
kl = bpy.context.active_object
kl.data.energy = 320.0
kl.data.size = 6.5
kl.data.color = (1.0, 0.92, 0.80)
kl.rotation_euler = (Vector((0.0, 0.5, 4.4)) - kl.location).to_track_quat("-Z", "Y").to_euler()
move_to_col(kl, col_locker)

bpy.ops.object.light_add(type="AREA", location=(-6.5, 7.5, 5.8))
fl = bpy.context.active_object
fl.data.energy = 110.0
fl.data.size = 7.5
fl.data.color = (0.78, 0.88, 1.0)
fl.rotation_euler = (Vector((0.0, 0.5, 4.4)) - fl.location).to_track_quat("-Z", "Y").to_euler()
move_to_col(fl, col_locker)

# ---------------------------------------------------------------------------
# SET 2: Rich Full-Town Golden-Hour Suzukaze Tea Exterior + White Tulip Bouquet!
# ---------------------------------------------------------------------------
col_tea = bpy.data.collections.new("Set_SuzukazeTea")
scn.collection.children.link(col_tea)

m_road = mat_tex_box("TownRoad", os.path.join(AI_DIR, "town_road_asphalt.png"), 0.08, rough=0.62)
m_wood_tea = mat_tex_box("TeaWood", os.path.join(AI_DIR, "tex_suzukaze_wood.png"), 0.16, rough=0.55)
m_awning = mat_tex_box("TeaAwning", os.path.join(AI_DIR, "tex_tea_awning.png"), 0.25, rough=0.62)
m_shops = mat_tex_box("TownShops", os.path.join(AI_DIR, "town_shop_fronts.png"), 0.09, rough=0.66)
m_house = mat_tex_box("TownHouse", os.path.join(AI_DIR, "town_house_wall.png"), 0.10, rough=0.72)
m_roof = mat_tex_box("TownRoof", os.path.join(AI_DIR, "town_roof_tiles.png"), 0.14, rough=0.58)
m_fence = mat_tex_box("TownFence", os.path.join(AI_DIR, "town_fence_wall.png"), 0.18, rough=0.72)
m_sidewalk = mat_solid("Sidewalk", (0.82, 0.78, 0.72), rough=0.74)
m_lantern = mat_uv("TeaLantern", os.path.join(AI_DIR, "tex_lantern.png"), rough=0.42, emit=2.2)
m_sign = mat_uv("TeaSign", os.path.join(AI_DIR, "sign_suzukaze.png"), rough=0.42, emit=0.55)
m_vending = mat_uv("VendingMat", os.path.join(AI_DIR, "vending_machine.png"), rough=0.32, emit=0.45)
m_noren = mat_uv("TeaNoren", os.path.join(AI_DIR, "tex_noren.png"), rough=0.65, emit=0.18)
m_warm_win = mat_solid("WarmShopWin", (1.0, 0.84, 0.56), rough=0.25, emit=1.9)

box("st_road", (0, 12.0, -0.15), (120.0, 80.0, 0.2), m_road, col=col_tea)
box("st_sidewalk", (0, -1.8, 0.02), (120.0, 7.6, 0.28), m_sidewalk, col=col_tea)
# Storefront + glowing window + noren curtain + warm wooden bench
box("st_tea_body", (0, -5.8, 5.2), (10.5, 5.8, 10.4), m_wood_tea, col=col_tea)
box("st_tea_roof", (0, -5.8, 11.2), (11.8, 7.2, 1.8), m_roof, col=col_tea)
box("st_tea_awning", (0, -2.0, 6.2), (10.6, 2.2, 0.35), m_awning, rot=(18, 0, 0), col=col_tea)
box("st_tea_win_l", (-2.9, -2.85, 3.0), (2.6, 0.14, 2.6), m_warm_win, col=col_tea)
box("st_tea_win_r", (2.9, -2.85, 3.0), (2.6, 0.14, 2.6), m_warm_win, col=col_tea)
box("st_bench", (3.6, -1.6, 0.85), (2.6, 0.85, 0.65), m_wood_trim, col=col_tea)
# Noren curtain over door
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, -2.82, 4.95), rotation=(math.radians(90), 0, math.radians(180)))
nr = bpy.context.active_object
nr.scale = (2.8, 1.35, 1.0)
nr.data.materials.append(m_noren)
move_to_col(nr, col_tea)
# Crisp readable SUZUKAZE TEA signboard
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, -2.75, 7.75), rotation=(math.radians(90), 0, math.radians(180)))
sgn = bpy.context.active_object
sgn.scale = (6.6, 1.65, 1.0)
sgn.data.materials.append(m_sign)
move_to_col(sgn, col_tea)
for lx in (-4.4, 4.4):
    box(f"st_lantern_{lx}", (lx, -2.15, 5.25), (0.68, 0.68, 1.08), m_lantern, col=col_tea)
# Rich full-town horizon buildings & glowing street lamps
box("st_shop_l", (-12.5, -6.4, 5.0), (12.0, 6.0, 10.0), m_shops, col=col_tea)
box("st_shop_l_roof", (-12.5, -6.4, 10.8), (12.8, 6.8, 1.6), m_roof, col=col_tea)
box("st_shop_r", (12.5, -6.4, 5.0), (12.0, 6.0, 10.0), m_house, col=col_tea)
box("st_shop_r_roof", (12.5, -6.4, 10.8), (12.8, 6.8, 1.6), m_roof, col=col_tea)
box("st_shop_far_l", (-25.0, -7.2, 6.2), (14.0, 6.5, 12.4), m_house, col=col_tea)
box("st_shop_far_r", (25.0, -7.2, 5.8), (14.0, 6.5, 11.6), m_shops, col=col_tea)
box("st_fence_l", (-19.0, -2.8, 1.8), (10.0, 0.4, 3.6), m_fence, col=col_tea)
box("st_fence_r", (19.0, -2.8, 1.8), (10.0, 0.4, 3.6), m_fence, col=col_tea)
box("st_vending", (6.5, -2.15, 2.3), (1.85, 1.25, 4.6), m_vending, col=col_tea)
# Street lamps along golden-hour road
m_pole = mat_solid("LampPole", (0.20, 0.22, 0.26), rough=0.4, metal=0.7)
for px in (-9.5, 9.5):
    box(f"st_pole_{px}", (px, 1.6, 4.8), (0.28, 0.28, 9.6), m_pole, col=col_tea)
    box(f"st_globe_{px}", (px, 1.6, 9.65), (0.78, 0.78, 0.65), m_warm_win, col=col_tea)

# Two real sakura trees framing Suzukaze Tea (especially gorgeous in the final shot!)
sakura_path = os.path.join(AI_DIR, "sakura_mystical.glb")
if os.path.exists(sakura_path):
    for sx, sy, sc in ((-7.2, -0.6, 1.9), (8.8, 0.8, 1.75)):
        try:
            bpy.ops.import_scene.gltf(filepath=sakura_path)
            for obj in bpy.context.selected_objects:
                obj.location = (sx, sy, 0.1)
                obj.scale = (sc, sc, sc)
                move_to_col(obj, col_tea)
        except Exception as e:
            print("sakura import skipped:", e)
else:
    # Fallback blossom canopies so the final shot is always rich & pink!
    m_pink_leaf = mat_solid("SakuraCanopy", (0.98, 0.70, 0.80), rough=0.68, emit=0.14)
    m_trunk = mat_solid("SakuraTrunk", (0.34, 0.22, 0.16), rough=0.78)
    for sx, sy in ((-6.8, -0.4), (8.4, 0.4)):
        box(f"trunk_{sx}", (sx, sy, 2.8), (0.75, 0.75, 5.6), m_trunk, col=col_tea)
        for ox, oy, oz, rr in ((0, 0, 6.2, 2.6), (-1.4, 0.5, 5.4, 1.9), (1.4, -0.3, 5.6, 1.8)):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rr, location=(sx + ox, sy + oy, oz))
            cf = bpy.context.active_object
            cf.data.materials.append(m_pink_leaf)
            move_to_col(cf, col_tea)

# Floating soft pink sakura petals in golden-hour air!
m_petal = mat_solid("FloatingPetal", (1.0, 0.78, 0.86), rough=0.4, emit=0.35)
petal_objs = []
for pi in range(18):
    px = -5.5 + (pi * 0.68)
    py = 0.5 + (pi % 4) * 1.4
    pz = 2.0 + (pi % 5) * 1.0
    p = box(f"petal_{pi}", (px, py, pz), (0.14, 0.04, 0.10), m_petal, rot=(pi * 23, pi * 37, pi * 11), col=col_tea)
    petal_objs.append((p, px, py, pz, pi))

# 3D WHITE TULIP BOUQUET held between Aven & Rose's hands!
col_bouquet = bpy.data.collections.new("HeroBouquet")
scn.collection.children.link(col_bouquet)
m_wrap = mat_solid("BouquetWrap", (0.95, 0.84, 0.74), rough=0.62)
m_ribbon = mat_solid("BouquetRibbon", (0.95, 0.52, 0.66), rough=0.42)
m_stem = mat_solid("TulipStem", (0.20, 0.52, 0.24), rough=0.58)
m_tulip = mat_solid("WhiteTulip", (0.99, 0.98, 0.94), rough=0.35, emit=0.18)

bq_root = bpy.data.objects.new("BouquetRoot", None)
col_bouquet.objects.link(bq_root)
bq_cone = box("bq_wrap", (0, 0, -0.05), (0.52, 0.42, 0.76), m_wrap, rot=(0, 0, 0), col=col_bouquet)
bq_cone.parent = bq_root
bq_rib = box("bq_ribbon", (0, 0, -0.18), (0.58, 0.48, 0.16), m_ribbon, col=col_bouquet)
bq_rib.parent = bq_root
for ti, (tx, ty, tz) in enumerate((
    (-0.20, 0.06, 0.48), (0.0, 0.10, 0.56), (0.20, 0.06, 0.48),
    (-0.12, -0.08, 0.52), (0.12, -0.08, 0.52), (0.0, -0.02, 0.62)
)):
    st = box(f"bq_stem_{ti}", (tx * 0.5, ty * 0.5, 0.24), (0.06, 0.06, 0.52), m_stem, col=col_bouquet)
    st.parent = bq_root
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=0.145, location=(tx, ty, tz))
    flw = bpy.context.active_object
    flw.scale = (0.85, 0.85, 1.35)
    flw.data.materials.append(m_tulip)
    move_to_col(flw, col_bouquet)
    flw.parent = bq_root

# Golden-hour sun + warm rim + soft cool fill
bpy.ops.object.light_add(type="SUN", location=(14.0, 18.0, 14.0))
sun = bpy.context.active_object
sun.data.energy = 3.2
sun.data.color = (1.0, 0.85, 0.66)
sun.rotation_euler = (Vector((0, 0, 2.5)) - sun.location).to_track_quat("-Z", "Y").to_euler()
move_to_col(sun, col_tea)

bpy.ops.object.light_add(type="AREA", location=(-4.0, 7.0, 5.2))
fill_tea = bpy.context.active_object
fill_tea.data.energy = 140.0
fill_tea.data.size = 8.0
fill_tea.data.color = (0.82, 0.88, 1.0)
fill_tea.rotation_euler = (Vector((0, 0, 3.2)) - fill_tea.location).to_track_quat("-Z", "Y").to_euler()
move_to_col(fill_tea, col_tea)

# ---------------------------------------------------------------------------
# Import our EXACT locked anime characters (Ren=MC, Aven, Rose)
# ---------------------------------------------------------------------------
chars = {}
for cname, folder in (
    ("aven", "tsumazi_kuro"),
    ("rose", "tsumazi_hana"),
    ("ren",  "tsumazi_ren"),
):
    chars[cname] = rbx_import.import_avatar(os.path.join(AV_DIR, folder), name=cname)

# Attach glistening teardrop spheres cleanly onto Ren's cheeks (visible only in crying beats!)
col_tears = bpy.data.collections.new("RenTears")
scn.collection.children.link(col_tears)
m_tear = mat_solid("TearDrop", (0.68, 0.88, 1.0), rough=0.06, metal=0.1, spec=0.95, emit=0.55)
tear_objs = []
for side in (-0.28, 0.28):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=0.085, location=(side, 0.56, -0.05))
    td = bpy.context.active_object
    td.scale = (0.85, 0.55, 1.45)
    td.data.materials.append(m_tear)
    move_to_col(td, col_tears)
    td.parent = chars["ren"]["parts"]["Head"]
    tear_objs.append(td)
set_col_visible(col_tears, False)


def set_char_pose(rig, pos, yaw_deg=0.0, t=0.0, talking=False, shy=False, hold_hand_dir=0, sad=False, walking=False):
    root = rig["root"]
    root.location = Vector(pos)
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    breath = math.sin(t * 2.1) * 0.04
    j = rig["joints"]
    if "Torso" in j:
        j["Torso"].location.z = 3.0 + breath + (abs(math.sin(t * 6.0)) * 0.08 if walking else 0.0)
        j["Torso"].rotation_euler = (0.10 if sad else (0.05 if shy else 0.0), 0.0, math.sin(t * 1.1) * 0.03)
    if "Head" in j:
        hx = 0.22 if sad else (0.08 if shy else math.sin(t * 1.5) * 0.025)
        hz = math.sin(t * 2.6) * 0.05 if talking else math.sin(t * 0.9) * 0.03
        j["Head"].rotation_euler = (hx, 0.0, hz)
    if "Right Arm" in j:
        if walking:
            j["Right Arm"].rotation_euler = (math.sin(t * 6.0) * 0.45, 0.0, 0.06)
        elif hold_hand_dir > 0:
            j["Right Arm"].rotation_euler = (-0.75, 0.0, -0.35)
        elif talking:
            j["Right Arm"].rotation_euler = (-0.58 - abs(math.sin(t * 4.5)) * 0.22, 0.0, 0.05)
        else:
            j["Right Arm"].rotation_euler = (math.sin(t * 1.8) * 0.05, 0.0, -0.05)
    if "Left Arm" in j:
        if walking:
            j["Left Arm"].rotation_euler = (-math.sin(t * 6.0) * 0.45, 0.0, -0.06)
        elif hold_hand_dir < 0:
            j["Left Arm"].rotation_euler = (-0.75, 0.0, 0.35)
        else:
            j["Left Arm"].rotation_euler = (-0.22 if shy else -math.sin(t * 1.8) * 0.05, 0.0, 0.05)
    if "Left Leg" in j:
        j["Left Leg"].rotation_euler = (math.sin(t * 6.0) * 0.42 if walking else 0.0, 0.0, 0.0)
    if "Right Leg" in j:
        j["Right Leg"].rotation_euler = (-math.sin(t * 6.0) * 0.42 if walking else 0.0, 0.0, 0.0)


cam_data = bpy.data.cameras.new("StoryKitCam")
cam_obj = bpy.data.objects.new("StoryKitCam", cam_data)
scn.collection.objects.link(cam_obj)
scn.camera = cam_obj


def place_cam(pos, target, lens=42.0, roll_deg=0.0, shift_y=-0.04):
    cam_obj.location = Vector(pos)
    cam_data.lens = lens
    cam_data.shift_y = shift_y
    q = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y")
    eul = q.to_euler()
    eul.rotate_axis("Z", math.radians(roll_deg))
    cam_obj.rotation_euler = eul


def render_beat(b):
    is_locker = b["set"] == "locker_corridor"
    set_col_visible(col_locker, is_locker)
    set_col_visible(col_tea, not is_locker)
    set_col_visible(col_bouquet, not is_locker)
    set_col_visible(col_tears, b["cam"] in ("ren_cry_cu", "ending_walk_away"))
    if is_locker:
        bg_node.inputs[0].default_value = (0.72, 0.80, 0.90, 1.0)
        bg_node.inputs[1].default_value = 0.45
    else:
        bg_node.inputs[0].default_value = (0.98, 0.72, 0.54, 1.0)  # warm sunset glow!
        bg_node.inputs[1].default_value = 1.05

    n_f = b["n_frames"]
    cam_type = b["cam"]
    spk = b["speaker"]
    is_note = cam_type == "note_reveal"

    for lf in range(n_f):
        gf = b["start_frame"] + lf
        t = lf / float(FPS)
        fr30 = t * 30.0
        ease, drift = ease_out_drift(fr30, drift_pct=0.35)

        # Gentle falling sakura petals
        for p_obj, bx, by, bz, pi in petal_objs:
            p_obj.location.x = bx + math.sin(t * 0.9 + pi) * 0.45
            p_obj.location.z = ((bz - t * 0.65) % 6.0) + 1.4
            p_obj.rotation_euler = (t * 0.8 + pi, t * 1.1, pi * 0.5)

        # Tear drop gentle slide down Ren's cheeks
        for td in tear_objs:
            td.location.z = -0.02 - (t * 0.16) % 0.24

        if is_locker:
            # Slide Ren cleanly RIGHT (x=+2.15) so locker_note.png at x=0.08 is 100% UNOBSTRUCTED in Frame 1!
            ren_p = (2.15, 1.35, 0.0)
            aven_p = (-2.65, 1.45, 0.0)
            set_col_visible(chars["rose"]["collection"], False)
            set_col_visible(chars["ren"]["collection"], not is_note)
            set_col_visible(chars["aven"]["collection"], b["index"] >= 3)
            set_char_pose(chars["ren"], ren_p, yaw_deg=-24 if spk != "ren" else -8, t=t, talking=(spk == "ren"))
            set_char_pose(chars["aven"], aven_p, yaw_deg=26 if spk != "aven" else 10, t=t + 0.8, talking=(spk == "aven"))
        else:
            # Suzukaze Tea: Aven & Rose standing close together holding hands + white tulip bouquet!
            aven_p = (-1.05, 0.45, 0.16)
            rose_p = (1.05, 0.45, 0.16)
            # MC (Ren) standing in foreground, turning to walk away crying in final shot!
            if cam_type == "ending_walk_away":
                ren_p = (0.0, 4.9 + t * 1.15, 0.0)
                ren_yaw = 180.0  # walking away from Suzukaze Tea toward camera? No, +Y faces camera!
                # Facing camera (+Y) = walking toward us crying while couple + Suzukaze Tea glow behind him!
                set_char_pose(chars["ren"], ren_p, yaw_deg=0.0, t=t, sad=True, walking=True)
            else:
                ren_p = (0.25, 5.2, 0.0)
                set_char_pose(chars["ren"], ren_p, yaw_deg=180.0 if cam_type in ("couple_reveal", "hands_flower_cu") else 0.0,
                              t=t, sad=(cam_type == "ren_cry_cu"))
            set_col_visible(chars["aven"]["collection"], True)
            set_col_visible(chars["rose"]["collection"], True)
            set_col_visible(chars["ren"]["collection"], cam_type in ("tea_arrive_wide", "ren_cry_cu", "ending_walk_away"))

            set_char_pose(chars["aven"], aven_p, yaw_deg=-22, t=t, talking=(spk == "aven"), hold_hand_dir=1)
            set_char_pose(chars["rose"], rose_p, yaw_deg=22, t=t + 0.6, talking=(spk == "rose"), shy=True, hold_hand_dir=-1)
            bq_root.location = Vector((0.0, 1.38, 3.05 + math.sin(t * 1.8) * 0.03))
            bq_root.rotation_euler = (math.radians(10), 0.0, 0.0)

        # ---- story-kit measured camera cuts ----
        if cam_type == "push_wide":
            dist = 11.4 - 1.3 * ease - 0.9 * drift
            place_cam((0.9 - 0.25 * ease, dist, 4.85), (0.65, 0.2, 4.6), lens=35.0 + 2.5 * drift, shift_y=-0.03)
        elif cam_type == "note_reveal":
            pk = eval_curve(SHOUT_CUM, fr30 * 0.45)
            dist = 7.4 - 1.55 * ease - 0.65 * drift - 0.35 * pk
            place_cam((NOTE_POS.x + 0.06 * math.sin(t * 0.9), dist, NOTE_POS.z + 0.05), NOTE_POS, lens=44.0 + 4.0 * drift, shift_y=0.0)
        elif cam_type == "ren_cu":
            head = Vector(ren_p) + Vector((0, 0, 4.55))
            punch = eval_curve(BELL_CUM, max(0.0, fr30 - 3.0))
            place_cam((head.x - 0.3, head.y + 5.3 - 0.6 * ease - 0.4 * punch, head.z + 0.14), head, lens=48.0 + 4.0 * punch, shift_y=-0.06)
        elif cam_type == "whip_aven_cu":
            head = Vector(aven_p) + Vector((0, 0, 4.55))
            wx = -1.6 * (WHIP_LAND ** max(0.0, fr30))
            place_cam((head.x + wx + 0.35, head.y + 5.6 - 0.5 * ease, head.z + 0.14), head, lens=46.0, shift_y=-0.06)
        elif cam_type == "ots_ren_cu":
            head = Vector(ren_p) + Vector((0, 0, 4.55))
            place_cam((head.x - 1.15, head.y + 5.6 - 0.45 * ease - 0.4 * drift, head.z + 0.22), head, lens=46.0, roll_deg=-1.8, shift_y=-0.05)
        elif cam_type == "tea_arrive_wide":
            dist = 13.5 - 1.6 * ease - 1.1 * drift
            place_cam((-0.4 + 0.35 * ease, dist, 4.6), (0.0, 0.2, 4.1), lens=32.0 + 2.5 * drift, shift_y=-0.02)
        elif cam_type == "couple_reveal":
            dist = 9.0 - 1.1 * ease - 0.7 * drift
            place_cam((0.0 + 0.25 * math.sin(t * 0.8), dist, 4.25), (0.0, 0.45, 3.85), lens=38.0 + 2.5 * drift, shift_y=-0.03)
        elif cam_type == "hands_flower_cu":
            # Dramatic close-up directly onto their hands + white tulip bouquet!
            pk = eval_curve(SHOUT_CUM, fr30 * 0.5)
            tgt = Vector((0.0, 1.38, 3.12))
            place_cam((0.0 + 0.15 * math.sin(t * 1.1), 5.15 - 0.9 * ease - 0.35 * pk, 3.35), tgt, lens=54.0 + 4.0 * drift, shift_y=0.0)
        elif cam_type == "rose_happy_cu":
            head = Vector(rose_p) + Vector((0, 0, 4.52))
            place_cam((head.x - 0.3, head.y + 5.0 - 0.5 * ease - 0.4 * drift, head.z + 0.12), head, lens=50.0 + 2.5 * drift, shift_y=-0.06)
        elif cam_type == "aven_smile_cu":
            head = Vector(aven_p) + Vector((0, 0, 4.55))
            place_cam((head.x + 0.3, head.y + 5.0 - 0.5 * ease - 0.4 * drift, head.z + 0.12), head, lens=50.0 + 2.5 * drift, shift_y=-0.06)
        elif cam_type == "ren_cry_cu":
            head = Vector(ren_p) + Vector((0, 0, 4.55))
            place_cam((head.x + 0.2, head.y + 4.6 - 0.55 * ease - 0.35 * drift, head.z + 0.08), head, lens=54.0 + 3.0 * drift, roll_deg=1.8, shift_y=-0.05)
        else:  # ending_walk_away: rich golden-hour sakura street closing frame!
            dist = 11.8 + 1.8 * ease + 1.1 * drift
            place_cam((0.25 * math.sin(t * 0.6), dist, 4.45), (0.0, 1.4, 3.95), lens=32.0, shift_y=-0.02)

        scn.render.filepath = os.path.join(OUT_FRAMES, f"f_{gf:05d}.png")
        bpy.ops.render.render(write_still=True)


my_beats = [b for b in TIMELINE["beats"] if b["index"] % NUM_SEGS == SEG_IDX]
print(f"Worker {SEG_IDX}/{NUM_SEGS} rendering {len(my_beats)} beats: {[b['index'] for b in my_beats]}")
for b in my_beats:
    render_beat(b)
print(f"Worker {SEG_IDX} finished cleanly.")
