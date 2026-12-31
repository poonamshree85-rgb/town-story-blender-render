"""Standalone 720p Story-Kit Locker Corridor + Suzukaze Tea Renderer (Aven, Rose, Ren)."""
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
SAMPLES = int(os.environ.get("SAMPLES", "10"))
OUT_FRAMES = os.path.join(BUILD_DIR, f"frames_{SEG_IDX}")
os.makedirs(OUT_FRAMES, exist_ok=True)


# ---------------------------------------------------------------------------
# story-kit/bounce/camera/shots.py measured camera math
# ---------------------------------------------------------------------------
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
    """story-kit shots.py: exponential ease-out opening + continuous alive drift (NEVER static!)."""
    ease = 1.0 - (decay ** max(0.0, fr30))
    drift = (drift_pct / 100.0) * max(0.0, fr30)
    return ease, drift


# ---------------------------------------------------------------------------
# Material helpers
# ---------------------------------------------------------------------------
def mat_solid(name, rgb, rough=0.45, metal=0.0, spec=0.55, emit=0.0):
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


def box(name, loc, scale, mat, rot=(0, 0, 0), col=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=tuple(math.radians(a) for a in rot))
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.data.materials.append(mat)
    if col is not None:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    return o


def set_col_visible(col, vis):
    col.hide_render = not vis
    col.hide_viewport = not vis


# ---------------------------------------------------------------------------
# Reset scene & configure crisp 720p EEVEE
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
scn.view_settings.exposure = 0.12

world = bpy.data.worlds.new("W")
scn.world = world
world.use_nodes = True
bg_node = world.node_tree.nodes["Background"]
bg_node.inputs[0].default_value = (0.70, 0.80, 0.94, 1.0)
bg_node.inputs[1].default_value = 0.65

# ---------------------------------------------------------------------------
# SET 1: Japanese Sage-Green School Locker Corridor (NO Maple Hill School!)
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

# Shell
box("lk_floor", (0, 6.0, -0.1), (36.0, 28.0, 0.2), m_floor, col=col_locker)
box("lk_back_wall", (0, -2.3, 5.4), (36.0, 0.3, 11.2), m_wall, col=col_locker)
box("lk_left_wall", (-12.0, 6.0, 5.4), (0.4, 28.0, 11.2), m_wall, col=col_locker)
box("lk_right_wall", (12.0, 6.0, 5.4), (0.4, 28.0, 11.2), m_wall, col=col_locker)
box("lk_front_wall", (0, 19.5, 5.4), (36.0, 0.4, 11.2), m_wall, col=col_locker)
box("lk_baseboard", (0, -2.10, 0.28), (36.0, 0.12, 0.56), m_base, col=col_locker)
box("lk_ceiling", (0, 6.0, 10.8), (36.0, 28.0, 0.3), m_ceil, col=col_locker)
# Ceiling beam + recessed warm fluorescent strips
for lx in (-5.5, 0.0, 5.5):
    box(f"lk_lamp_{lx}", (lx, 2.5, 10.60), (3.4, 0.72, 0.12), m_lamp, col=col_locker)
# Sunlit Japanese classroom windows along right side wall
for wy in (1.5, 6.5, 11.5):
    box(f"lk_win_{wy}", (11.75, wy, 5.6), (0.12, 3.6, 4.4), m_win_glow, col=col_locker)
    box(f"lk_win_sill_{wy}", (11.6, wy, 3.35), (0.35, 3.8, 0.18), m_wood_trim, col=col_locker)

# Row of 5 detailed sage-green steel lockers (#201..#205)
# Center locker #203 at x=0.0 has the ultra-readable love note AND handle cleanly moved LEFT (no overlap!)
for idx, cx in enumerate((-5.2, -2.6, 0.0, 2.6, 5.2)):
    box(f"lk_base_{idx}", (cx, -1.25, 0.22), (2.48, 1.68, 0.44), m_locker_d, col=col_locker)
    box(f"lk_body_{idx}", (cx, -1.25, 4.2), (2.42, 1.58, 7.55), m_locker, col=col_locker)
    box(f"lk_top_{idx}", (cx, -1.25, 8.05), (2.50, 1.70, 0.22), m_locker_d, col=col_locker)
    box(f"lk_door_{idx}", (cx, -0.40, 4.2), (2.18, 0.10, 7.12), m_locker, col=col_locker)
    for vz in (7.10, 6.92, 6.74, 6.56):
        box(f"lk_vent_{idx}_{vz}", (cx, -0.33, vz), (1.35, 0.06, 0.07), m_locker_d, col=col_locker)
    # Chrome handle on outer left edge (x - 0.94) so center note (width 1.48) NEVER touches handle!
    hx = cx - 0.94 if idx == 2 else cx + 0.86
    box(f"lk_handle_{idx}", (hx, -0.28, 3.95), (0.12, 0.14, 0.56), m_chrome, col=col_locker)
    box(f"lk_plate_{idx}", (cx, -0.33, 7.45), (0.68, 0.05, 0.26), m_plate, col=col_locker)

# Hero readable love note (locker_note.png) taped cleanly onto CENTER locker #203!
NOTE_POS = Vector((0.08, -0.31, 4.95))
bpy.ops.mesh.primitive_plane_add(
    size=1.0,
    location=NOTE_POS,
    rotation=(math.radians(90), math.radians(-1.2), math.radians(180)),
)
note_obj = bpy.context.active_object
note_obj.name = "HeroLoveNote"
note_obj.scale = (1.46, 1.94, 1.0)
note_obj.data.materials.append(mat_uv("HeroNoteMat", os.path.join(AI_DIR, "locker_note.png"), rough=0.42, emit=0.22))
for c in list(note_obj.users_collection):
    c.objects.unlink(note_obj)
col_locker.objects.link(note_obj)

# Two pink washi tape strips cleanly ABOVE top border (zero overlap with "For you,")
box("lk_tape_l", (NOTE_POS.x - 0.48, -0.295, NOTE_POS.z + 1.02), (0.44, 0.025, 0.14), m_tape, rot=(0, 12, 0), col=col_locker)
box("lk_tape_r", (NOTE_POS.x + 0.48, -0.295, NOTE_POS.z + 1.02), (0.44, 0.025, 0.14), m_tape, rot=(0, -12, 0), col=col_locker)
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=0.095, location=(NOTE_POS.x + 0.48, -0.29, NOTE_POS.z - 0.72))
hs = bpy.context.active_object
hs.scale = (1.1, 0.3, 1.0)
hs.data.materials.append(m_heart)
for c in list(hs.users_collection):
    c.objects.unlink(hs)
col_locker.objects.link(hs)

# Warm sunlit right window key + cool corridor fill + subtle rim
bpy.ops.object.light_add(type="AREA", location=(8.5, 6.2, 6.8))
kl = bpy.context.active_object
kl.data.energy = 320.0
kl.data.size = 6.5
kl.data.color = (1.0, 0.92, 0.80)
kl.rotation_euler = (Vector((0.0, 0.5, 4.4)) - kl.location).to_track_quat("-Z", "Y").to_euler()
for c in list(kl.users_collection):
    c.objects.unlink(kl)
col_locker.objects.link(kl)

bpy.ops.object.light_add(type="AREA", location=(-6.5, 7.5, 5.8))
fl = bpy.context.active_object
fl.data.energy = 110.0
fl.data.size = 7.5
fl.data.color = (0.78, 0.88, 1.0)
fl.rotation_euler = (Vector((0.0, 0.5, 4.4)) - fl.location).to_track_quat("-Z", "Y").to_euler()
for c in list(fl.users_collection):
    c.objects.unlink(fl)
col_locker.objects.link(fl)

# ---------------------------------------------------------------------------
# SET 2: Full-Town Suzukaze Tea Exterior (golden-hour, NO black void!)
# ---------------------------------------------------------------------------
col_tea = bpy.data.collections.new("Set_SuzukazeTea")
scn.collection.children.link(col_tea)

m_road = mat_tex_box("TownRoad", os.path.join(AI_DIR, "town_road_asphalt.png"), 0.08, rough=0.68)
m_wood_tea = mat_tex_box("TeaWood", os.path.join(AI_DIR, "tex_suzukaze_wood.png"), 0.16, rough=0.58)
m_awning = mat_tex_box("TeaAwning", os.path.join(AI_DIR, "tex_tea_awning.png"), 0.25, rough=0.65)
m_shops = mat_tex_box("TownShops", os.path.join(AI_DIR, "town_shop_fronts.png"), 0.09, rough=0.66)
m_house = mat_tex_box("TownHouse", os.path.join(AI_DIR, "town_house_wall.png"), 0.10, rough=0.74)
m_roof = mat_tex_box("TownRoof", os.path.join(AI_DIR, "town_roof_tiles.png"), 0.14, rough=0.60)
m_fence = mat_tex_box("TownFence", os.path.join(AI_DIR, "town_fence_wall.png"), 0.18, rough=0.72)
m_sidewalk = mat_solid("Sidewalk", (0.82, 0.79, 0.74), rough=0.78)
m_lantern = mat_uv("TeaLantern", os.path.join(AI_DIR, "tex_lantern.png"), rough=0.45, emit=1.6)
m_sign = mat_uv("TeaSign", os.path.join(AI_DIR, "sign_suzukaze.png"), rough=0.42, emit=0.45)
m_vending = mat_uv("VendingMat", os.path.join(AI_DIR, "vending_machine.png"), rough=0.35, emit=0.25)

box("st_road", (0, 8.0, -0.15), (90.0, 60.0, 0.2), m_road, col=col_tea)
box("st_sidewalk", (0, -1.8, 0.02), (90.0, 7.2, 0.28), m_sidewalk, col=col_tea)
# Hero Suzukaze Tea storefront
box("st_tea_body", (0, -5.8, 5.2), (10.5, 5.8, 10.4), m_wood_tea, col=col_tea)
box("st_tea_roof", (0, -5.8, 11.2), (11.6, 7.0, 1.8), m_roof, col=col_tea)
box("st_tea_awning", (0, -2.0, 6.2), (10.6, 2.2, 0.35), m_awning, rot=(18, 0, 0), col=col_tea)
# Signboard above awning
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, -2.75, 7.75), rotation=(math.radians(90), 0, math.radians(180)))
sgn = bpy.context.active_object
sgn.scale = (6.6, 1.65, 1.0)
sgn.data.materials.append(m_sign)
for c in list(sgn.users_collection):
    c.objects.unlink(sgn)
col_tea.objects.link(sgn)
# Warm lanterns flanking entrance
for lx in (-4.4, 4.4):
    box(f"st_lantern_{lx}", (lx, -2.2, 5.3), (0.65, 0.65, 1.05), m_lantern, col=col_tea)
# Adjacent town shops & houses spanning full horizon (NO black void!)
box("st_shop_l", (-12.5, -6.4, 5.0), (12.0, 6.0, 10.0), m_shops, col=col_tea)
box("st_shop_l_roof", (-12.5, -6.4, 10.8), (12.8, 6.8, 1.6), m_roof, col=col_tea)
box("st_shop_r", (12.5, -6.4, 5.0), (12.0, 6.0, 10.0), m_house, col=col_tea)
box("st_shop_r_roof", (12.5, -6.4, 10.8), (12.8, 6.8, 1.6), m_roof, col=col_tea)
box("st_fence_l", (-23.0, -3.5, 1.8), (10.0, 0.4, 3.6), m_fence, col=col_tea)
box("st_fence_r", (23.0, -3.5, 1.8), (10.0, 0.4, 3.6), m_fence, col=col_tea)
box("st_vending", (6.5, -2.2, 2.3), (1.8, 1.2, 4.6), m_vending, col=col_tea)

# Real sakura tree GLB if available
sakura_path = os.path.join(AI_DIR, "sakura_mystical.glb")
if os.path.exists(sakura_path):
    try:
        bpy.ops.import_scene.gltf(filepath=sakura_path)
        for obj in bpy.context.selected_objects:
            obj.location = (-7.8, -0.8, 0.1)
            obj.scale = (1.6, 1.6, 1.6)
            for c in list(obj.users_collection):
                c.objects.unlink(obj)
            col_tea.objects.link(obj)
    except Exception as e:
        print("sakura import skipped:", e)

# Golden-hour sun + warm rim light
bpy.ops.object.light_add(type="SUN", location=(14.0, 18.0, 16.0))
sun = bpy.context.active_object
sun.data.energy = 3.2
sun.data.color = (1.0, 0.88, 0.72)
sun.rotation_euler = (Vector((0, 0, 2.0)) - sun.location).to_track_quat("-Z", "Y").to_euler()
for c in list(sun.users_collection):
    c.objects.unlink(sun)
col_tea.objects.link(sun)

# ---------------------------------------------------------------------------
# Import our EXACT locked anime characters (Aven, Rose, Ren)
# rbx_import avatars face Blender +Y (yaw=0 faces camera at +Y!)
# ---------------------------------------------------------------------------
chars = {}
for cname, folder in (
    ("aven", "tsumazi_kuro"),
    ("rose", "tsumazi_hana"),
    ("ren",  "tsumazi_ren"),
):
    rig = rbx_import.import_avatar(os.path.join(AV_DIR, folder), name=cname)
    chars[cname] = rig


def set_char_pose(rig, pos, yaw_deg=0.0, t=0.0, talking=False, shy=False, lean_read=False):
    """Calm, deliberate, reference-matched acting (NO jittery random loops!)."""
    root = rig["root"]
    root.location = Vector(pos)
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))

    # Gentle living breathing bob
    breath = math.sin(t * 2.1) * 0.04
    j = rig["joints"]
    if "Torso" in j:
        j["Torso"].location.z = 3.0 + breath
        rx = -0.14 if lean_read else (0.06 if shy else 0.0)
        j["Torso"].rotation_euler = (rx, 0.0, math.sin(t * 1.1) * 0.03)
    if "Head" in j:
        hx = -0.12 if lean_read else (0.09 if shy else math.sin(t * 1.6) * 0.025)
        hz = math.sin(t * 2.8) * 0.06 if talking else math.sin(t * 0.9) * 0.03
        j["Head"].rotation_euler = (hx, 0.0, hz)
    if "Right Arm" in j:
        ax = -0.62 - abs(math.sin(t * 4.5)) * 0.25 if talking else (-0.28 if shy else math.sin(t * 1.8) * 0.05)
        j["Right Arm"].rotation_euler = (ax, 0.0, -0.08 if shy else 0.05)
    if "Left Arm" in j:
        ax = -0.35 if lean_read else (-0.22 if shy else -math.sin(t * 1.8) * 0.05)
        j["Left Arm"].rotation_euler = (ax, 0.0, 0.08 if shy else -0.05)


# ---------------------------------------------------------------------------
# Camera setup
# ---------------------------------------------------------------------------
cam_data = bpy.data.cameras.new("StoryKitCam")
cam_data.lens = 42.0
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
    if is_locker:
        bg_node.inputs[0].default_value = (0.72, 0.80, 0.90, 1.0)
        bg_node.inputs[1].default_value = 0.45
    else:
        bg_node.inputs[0].default_value = (0.98, 0.78, 0.62, 1.0)  # golden-hour sky!
        bg_node.inputs[1].default_value = 1.05

    n_f = b["n_frames"]
    cam_type = b["cam"]
    spk = b["speaker"]
    is_note_beat = cam_type == "note_reveal"

    for lf in range(n_f):
        gf = b["start_frame"] + lf
        t = lf / float(FPS)
        fr30 = t * 30.0  # story-kit shots.py curves are calibrated in 30fps frames!
        ease, drift = ease_out_drift(fr30, drift_pct=0.35)

        # Stage characters cleanly in Blender coords (avatars face +Y toward camera!)
        if is_locker:
            aven_p = (-1.65, 1.35, 0.0)
            rose_p = (-4.05, 1.15, 0.0)
            ren_p = (3.45, 1.45, 0.0)
            set_char_pose(chars["aven"], aven_p, yaw_deg=18 if spk != "aven" else 6,
                          t=t, talking=(spk == "aven"), lean_read=is_note_beat)
            set_char_pose(chars["rose"], rose_p, yaw_deg=-24 if spk != "rose" else -10,
                          t=t + 0.7, talking=(spk == "rose"), shy=(b["cam"] in ("embarrassed_cu", "romantic_cu")))
            set_char_pose(chars["ren"], ren_p, yaw_deg=32 if spk != "ren" else 14,
                          t=t + 1.3, talking=(spk == "ren"))
            # Show/hide extras cleanly depending on shot
            set_col_visible(chars["ren"]["collection"], b["index"] >= 3 and b["index"] <= 5)
            set_col_visible(chars["rose"]["collection"], b["index"] >= 6)
            set_col_visible(chars["aven"]["collection"], not is_note_beat)
        else:
            aven_p = (-1.15, 1.45, 0.16)
            rose_p = (1.15, 1.45, 0.16)
            set_col_visible(chars["ren"]["collection"], False)
            set_col_visible(chars["aven"]["collection"], True)
            set_col_visible(chars["rose"]["collection"], True)
            set_char_pose(chars["aven"], aven_p, yaw_deg=-22, t=t, talking=(spk == "aven"))
            set_char_pose(chars["rose"], rose_p, yaw_deg=22, t=t + 0.6, talking=(spk == "rose"), shy=True)

        # ---- story-kit camera presets (ZERO static frames, ZERO old orbit!) ----
        if cam_type == "note_reveal":
            # Crisp crash push-in directly onto locker_note.png (100% readable!)
            p_k = eval_curve(SHOUT_CUM, fr30 * 0.45)
            dist = 7.4 - 1.55 * ease - 0.65 * drift - 0.35 * p_k
            place_cam((NOTE_POS.x + 0.08 * math.sin(t * 0.9), dist, NOTE_POS.z + 0.05),
                      (NOTE_POS.x, NOTE_POS.y, NOTE_POS.z), lens=44.0 + 4.0 * drift, shift_y=0.0)

        elif cam_type == "push_wide":
            if is_locker:
                dist = 11.4 - 1.4 * ease - 1.0 * drift
                place_cam((-0.8 + 0.35 * ease, dist, 4.9), (-0.55, 0.2, 4.55), lens=36.0 + 2.5 * drift, shift_y=-0.03)
            else:
                dist = 12.6 - 1.6 * ease - 1.2 * drift
                place_cam((0.3 - 0.4 * ease, dist, 4.4), (0.0, 0.0, 4.2), lens=34.0 + 3.0 * drift, shift_y=-0.02)

        elif cam_type == "speaker_cu":
            head = Vector(aven_p) + Vector((0, 0, 4.55))
            punch = eval_curve(BELL_CUM, max(0.0, fr30 - 3.0))
            dist = 5.4 - 0.65 * ease - 0.55 * drift - 0.45 * punch
            place_cam((head.x + 0.35, head.y + dist, head.z + 0.15), head, lens=48.0 + 4.0 * punch, shift_y=-0.06)

        elif cam_type == "whip_cu":
            head = Vector(ren_p) + Vector((0, 0, 4.55))
            # story-kit whip landing step (0.33 offset on first 2 frames!)
            whip_x = 1.6 * (WHIP_LAND ** max(0.0, fr30))
            dist = 5.8 - 0.55 * ease + (0.45 * drift if b.get("move") == "pull" else -0.45 * drift)
            place_cam((head.x + whip_x + 0.45, head.y + dist, head.z + 0.15), head, lens=46.0, shift_y=-0.06)

        elif cam_type == "ots_cu":
            head = Vector(aven_p) + Vector((0, 0, 4.55))
            dist = 5.6 - 0.5 * ease - 0.45 * drift
            place_cam((head.x + 1.25, head.y + dist, head.z + 0.25), head, lens=46.0 + 2.5 * drift, roll_deg=-1.8, shift_y=-0.05)

        elif cam_type == "embarrassed_cu":
            head = Vector(rose_p) + Vector((0, 0, 4.52))
            shout = eval_curve(SHOUT_CUM, max(0.0, fr30 - 2.0))
            dist = 5.1 - 0.75 * ease - 0.35 * drift - 0.55 * shout
            place_cam((head.x - 0.28, head.y + dist, head.z + 0.10), head, lens=50.0 + 5.0 * shout, roll_deg=2.2, shift_y=-0.06)

        elif cam_type == "romantic_cu":
            tgt = chars[spk]["root"].location + Vector((0, 0, 4.55))
            dist = 4.95 - 0.55 * ease - 0.48 * drift
            side = -0.32 if spk == "rose" else 0.32
            place_cam((tgt.x + side * (1.0 - 0.3 * ease), tgt.y + dist, tgt.z + 0.12),
                      tgt, lens=52.0 + 3.0 * drift, shift_y=-0.06)

        else:  # pull_two_shot
            dist = 9.2 + 1.3 * ease + 1.0 * drift
            place_cam((0.0 + 0.3 * math.sin(t * 0.8), dist, 4.35), (0.0, 1.3, 4.15), lens=38.0, shift_y=-0.04)

        scn.render.filepath = os.path.join(OUT_FRAMES, f"f_{gf:05d}.png")
        bpy.ops.render.render(write_still=True)


# Assign beats evenly to this parallel worker
my_beats = [b for b in TIMELINE["beats"] if b["index"] % NUM_SEGS == SEG_IDX]
print(f"Worker {SEG_IDX}/{NUM_SEGS} rendering {len(my_beats)} beats: {[b['index'] for b in my_beats]}")
for b in my_beats:
    render_beat(b)
print(f"Worker {SEG_IDX} finished cleanly.")
