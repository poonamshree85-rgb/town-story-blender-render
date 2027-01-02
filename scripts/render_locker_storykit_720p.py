"""'He Paid Her to Make My Crush Jealous' — Clean Sage Locker Corridor, Seamless Loop, Full story-kit Cameras."""
import json, math, os, sys, bpy
from mathutils import Vector

ROOT = os.path.abspath(".")
AI_DIR, AV_DIR, SK_DIR, BUILD_DIR = [os.path.join(ROOT, x) for x in ("ai_assets", "custom_avatars", "story_kit", "storykit_build")]
sys.path.insert(0, os.path.join(SK_DIR, "blender"))
import rbx_import

TIMELINE = json.load(open(os.path.join(BUILD_DIR, "timeline.json")))
FPS, W, H = TIMELINE["fps"], TIMELINE["width"], TIMELINE["height"]
SEG_IDX = int(os.environ.get("SEG_IDX", "0"))
NUM_SEGS = int(os.environ.get("NUM_SEGS", str(TIMELINE["num_workers"])))
SAMPLES = int(os.environ.get("SAMPLES", "8"))
OUT_FRAMES = os.path.join(BUILD_DIR, f"frames_{SEG_IDX}")
os.makedirs(OUT_FRAMES, exist_ok=True)

BELL = (0.03, 0.08, 0.16, 0.21, 0.17, 0.14, 0.11, 0.08, 0.04, 0.01)
SHOUT_IN = (0.45, 0.40, 0.15)
WHIP_LAND, DECAY = 0.33, 0.85
def _cum(v):
    t = float(sum(v)); c = [0.0]
    for x in v: c.append(c[-1] + x / t)
    return c
BELL_CUM, SHOUT_CUM = _cum(BELL), _cum(SHOUT_IN)
def eval_curve(cum, fr):
    if fr <= 0: return 0.0
    if fr >= len(cum) - 1: return 1.0
    i = int(fr); return cum[i] + (cum[i+1] - cum[i]) * (fr - i)
def ease_out_drift(fr30, decay=DECAY, drift_pct=0.45):
    return 1.0 - (decay ** max(0.0, fr30)), (drift_pct / 100.0) * max(0.0, fr30)
def impact_kick(fr30, mag=0.18, roll_deg=3.5):
    if fr30 < 0: return 0.0, 0.0
    if fr30 < 2.0: p = fr30 / 2.0; return mag * p, roll_deg * p
    r = 0.82 ** (fr30 - 2.0); return mag * r, roll_deg * r
def shout_zoom(fr30):
    if fr30 < 4.0: return -0.15 * (fr30 / 4.0)
    if fr30 < 5.0: return -0.15
    return -0.15 + 0.40 * eval_curve(SHOUT_CUM, fr30 - 5.0)
def mat_solid(n, rgb, rough=0.45, metal=0.0, spec=0.55, emit=0.0):
    m = bpy.data.materials.new(n); m.use_nodes = True; bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*rgb, 1.0); bs.inputs["Roughness"].default_value = rough; bs.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in bs.inputs: bs.inputs["Specular IOR Level"].default_value = spec
    if emit > 0: bs.inputs["Emission Color"].default_value = (*rgb, 1.0); bs.inputs["Emission Strength"].default_value = emit
    return m
def mat_tex_box(n, p, scale=0.25, rough=0.30, spec=0.65):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bs.inputs: bs.inputs["Specular IOR Level"].default_value = spec
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale)
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(p, check_existing=True); tx.projection = "BOX"; tx.projection_blend = 0.12
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"]); nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
    return m
def box(n, loc, scale, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=tuple(math.radians(a) for a in rot))
    o = bpy.context.active_object; o.name = n; o.scale = scale; o.data.materials.append(mat); return o
def set_col_visible(col, vis): col.hide_render = not vis; col.hide_viewport = not vis

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene; scn.render.engine = "BLENDER_EEVEE"; scn.eevee.taa_render_samples = SAMPLES
scn.render.resolution_x = W; scn.render.resolution_y = H; scn.render.fps = FPS
scn.render.image_settings.file_format = "PNG"; scn.view_settings.view_transform = "Filmic"
scn.view_settings.look = "Medium High Contrast"; scn.view_settings.exposure = 0.16
world = bpy.data.worlds.new("W"); scn.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.74, 0.82, 0.92, 1.0)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.48

# Clean Sage-Green School Locker Corridor (NO love note stuck on lockers!)
m_floor = mat_tex_box("CorridorFloor", os.path.join(AI_DIR, "tex_station_tiles.png"), 0.25, rough=0.20, spec=0.78)
m_wall = mat_solid("CorridorWall", (0.94, 0.91, 0.85), rough=0.78)
m_base = mat_solid("Baseboard", (0.28, 0.39, 0.34), rough=0.52)
m_ceil = mat_solid("Ceiling", (0.92, 0.92, 0.95), rough=0.72)
m_lamp = mat_solid("CeilLamp", (1.0, 0.96, 0.88), rough=0.2, emit=3.8)
m_win_glow = mat_solid("WindowSun", (1.0, 0.94, 0.82), rough=0.1, emit=2.6)
m_locker = mat_solid("LockerSage", (0.28, 0.45, 0.39), rough=0.34, metal=0.28, spec=0.68)
m_locker_d = mat_solid("LockerDark", (0.16, 0.28, 0.24), rough=0.44, metal=0.28)
m_chrome = mat_solid("Chrome", (0.88, 0.90, 0.94), rough=0.14, metal=0.94, spec=0.90)
m_plate = mat_solid("NumPlate", (0.96, 0.95, 0.90), rough=0.42)
m_wood_trim = mat_solid("WoodTrim", (0.42, 0.28, 0.18), rough=0.58)

box("lk_floor", (0, 6.0, -0.1), (36.0, 28.0, 0.2), m_floor)
box("lk_back_wall", (0, -2.3, 5.4), (36.0, 0.3, 11.2), m_wall)
box("lk_left_wall", (-12.0, 6.0, 5.4), (0.4, 28.0, 11.2), m_wall)
box("lk_right_wall", (12.0, 6.0, 5.4), (0.4, 28.0, 11.2), m_wall)
box("lk_front_wall", (0, 19.5, 5.4), (36.0, 0.4, 11.2), m_wall)
box("lk_baseboard", (0, -2.10, 0.28), (36.0, 0.12, 0.56), m_base)
box("lk_ceiling", (0, 6.0, 10.8), (36.0, 28.0, 0.3), m_ceil)
for lx in (-5.5, 0.0, 5.5): box(f"lk_lamp_{lx}", (lx, 2.5, 10.60), (3.4, 0.72, 0.12), m_lamp)
for wy in (1.5, 6.5, 11.5):
    box(f"lk_win_{wy}", (11.75, wy, 5.6), (0.12, 3.6, 4.4), m_win_glow)
    box(f"lk_win_sill_{wy}", (11.6, wy, 3.35), (0.35, 3.8, 0.18), m_wood_trim)
for idx, cx in enumerate((-5.2, -2.6, 0.0, 2.6, 5.2)):
    box(f"lk_base_{idx}", (cx, -1.25, 0.22), (2.48, 1.68, 0.44), m_locker_d)
    box(f"lk_body_{idx}", (cx, -1.25, 4.2), (2.42, 1.58, 7.55), m_locker)
    box(f"lk_top_{idx}", (cx, -1.25, 8.05), (2.50, 1.70, 0.22), m_locker_d)
    box(f"lk_door_{idx}", (cx, -0.40, 4.2), (2.18, 0.10, 7.12), m_locker)
    for vz in (7.10, 6.92, 6.74, 6.56): box(f"lk_vent_{idx}_{vz}", (cx, -0.33, vz), (1.35, 0.06, 0.07), m_locker_d)
    box(f"lk_handle_{idx}", (cx + 0.86, -0.28, 3.95), (0.12, 0.14, 0.56), m_chrome)
    box(f"lk_plate_{idx}", (cx, -0.33, 7.45), (0.68, 0.05, 0.26), m_plate)

bpy.ops.object.light_add(type="AREA", location=(8.5, 6.2, 6.8)); kl = bpy.context.active_object; kl.data.energy = 340.0; kl.data.size = 6.5; kl.data.color = (1.0, 0.92, 0.80)
kl.rotation_euler = (Vector((0.0, 0.5, 4.4)) - kl.location).to_track_quat("-Z", "Y").to_euler()
bpy.ops.object.light_add(type="AREA", location=(-6.5, 7.5, 5.8)); fl = bpy.context.active_object; fl.data.energy = 115.0; fl.data.size = 7.5; fl.data.color = (0.78, 0.88, 1.0)
fl.rotation_euler = (Vector((0.0, 0.5, 4.4)) - fl.location).to_track_quat("-Z", "Y").to_euler()

chars = {cn: rbx_import.import_avatar(os.path.join(AV_DIR, fd), name=cn) for cn, fd in (("aven","tsumazi_kuro"),("rose","tsumazi_hana"),("ren","tsumazi_ren"))}
def set_char_pose(rig, pos, yaw_deg=0.0, t=0.0, talking=False, shy=False, walk=False):
    root = rig["root"]; root.location = Vector(pos); root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    j = rig["joints"]
    if "Torso" in j: j["Torso"].location.z = 3.0 + math.sin(t*2.1)*0.04 + (abs(math.sin(t*6.0))*0.06 if walk else 0.0)
    if "Head" in j: j["Head"].rotation_euler = (0.06 if shy else math.sin(t*1.5)*0.025, 0.0, math.sin(t*2.6)*0.05 if talking else math.sin(t*0.9)*0.03)
    if "Right Arm" in j: j["Right Arm"].rotation_euler = (math.sin(t*6.0)*0.4 if walk else (-0.60 - abs(math.sin(t*4.5))*0.22 if talking else math.sin(t*1.8)*0.05), 0.0, 0.05)
    if "Left Arm" in j: j["Left Arm"].rotation_euler = (-math.sin(t*6.0)*0.4 if walk else (-0.22 if shy else -math.sin(t*1.8)*0.05), 0.0, -0.05)
    if "Left Leg" in j: j["Left Leg"].rotation_euler = (math.sin(t*6.0)*0.38 if walk else 0.0, 0.0, 0.0)
    if "Right Leg" in j: j["Right Leg"].rotation_euler = (-math.sin(t*6.0)*0.38 if walk else 0.0, 0.0, 0.0)

cam_data = bpy.data.cameras.new("StoryKitCam"); cam_obj = bpy.data.objects.new("StoryKitCam", cam_data)
scn.collection.objects.link(cam_obj); scn.camera = cam_obj
def place_cam(pos, target, lens=42.0, roll_deg=0.0, shift_y=-0.04):
    cam_obj.location = Vector(pos); cam_data.lens = lens; cam_data.shift_y = shift_y
    e = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); e.rotate_axis("Z", math.radians(roll_deg)); cam_obj.rotation_euler = e

LOOP_POS, LOOP_TGT, LOOP_LENS = (0.0, 11.6, 4.75), (0.0, 0.6, 4.4), 34.0
def render_beat(b):
    n_f, ct, spk = b["n_frames"], b["cam"], b["speaker"]
    for lf in range(n_f):
        gf = b["start_frame"] + lf; t = lf / float(FPS); fr30 = t * 30.0
        prog = lf / max(1.0, n_f - 1.0); ease, drift = ease_out_drift(fr30, drift_pct=0.45)
        aven_p, ren_p, rose_p = (0.0, 1.35, 0.0), (-2.85, 1.25, 0.0), (2.85, 1.25, 0.0)
        set_col_visible(chars["aven"]["collection"], True)
        set_col_visible(chars["ren"]["collection"], ct in ("hook_loop_frame", "whip_ren_dare", "impact_ren_bet", "whip_ren_caught", "loop_end_match"))
        set_col_visible(chars["rose"]["collection"], ct in ("dutch_rose_silent", "shout_rose_stop", "rose_twist_push", "impact_rose_truth"))
        set_char_pose(chars["aven"], aven_p, 0 if spk=="aven" else -10, t, spk=="aven", walk=(ct=="aven_walk_push"))
        set_char_pose(chars["ren"], ren_p, 24, t+0.5, spk=="ren")
        set_char_pose(chars["rose"], rose_p, -22, t+1.0, spk=="rose", shy=(ct=="rose_twist_push"))

        if ct == "hook_loop_frame":
            place_cam((LOOP_POS[0], LOOP_POS[1] - 1.5*ease - 0.8*drift, LOOP_POS[2]), LOOP_TGT, LOOP_LENS + 3.5*ease, 0.0, -0.03)
        elif ct == "whip_ren_dare":
            h = Vector(ren_p) + Vector((0,0,4.55)); wx = -2.2*(WHIP_LAND**max(0.0,fr30)); pn = eval_curve(BELL_CUM, max(0.0,fr30-2.0))
            place_cam((h.x+wx+0.3, h.y+5.4-0.65*pn-0.4*drift, h.z+0.14), h, 47.0+4.0*pn, -2.5, -0.06)
        elif ct == "ots_aven_doubt":
            h = Vector(aven_p) + Vector((0,0,4.55))
            place_cam((h.x-1.2+0.3*ease, h.y+5.4-0.6*ease-0.45*drift, h.z+0.24), h, 48.0+3.0*drift, 2.4, -0.05)
        elif ct == "impact_ren_bet":
            h = Vector(ren_p) + Vector((0,0,4.55)); kd, kr = impact_kick(fr30, 0.42, 3.6)
            place_cam((h.x+0.25, h.y+5.1-0.6*ease-0.4*drift, h.z+0.16-kd), h, 49.0+3.5*drift, kr, -0.06)
        elif ct == "aven_walk_push":
            h = Vector(aven_p) + Vector((0,0,4.35))
            place_cam((h.x+0.4*ease, h.y+6.6-1.0*ease-0.5*drift, h.z+0.2), h, 42.0+3.0*drift, 0.0, -0.04)
        elif ct == "dutch_rose_silent":
            h = Vector(rose_p) + Vector((0,0,4.52))
            place_cam((h.x-0.4, h.y+5.4-0.65*ease-0.4*drift, h.z+0.14), h, 49.0+3.0*drift, -3.0, -0.06)
        elif ct == "shout_rose_stop":
            h = Vector(rose_p) + Vector((0,0,4.52)); sz = shout_zoom(fr30*0.65)
            place_cam((h.x-0.3, h.y+5.2-0.7*ease-0.7*sz, h.z+0.12), h, 50.0+5.0*max(0.0,sz), -2.2, -0.06)
        elif ct == "punch_aven_freeze":
            h = Vector(aven_p) + Vector((0,0,4.55)); pn = eval_curve(BELL_CUM, max(0.0,fr30-2.0))
            place_cam((h.x+0.25, h.y+5.0-0.6*pn-0.4*drift, h.z+0.12), h, 52.0+4.0*pn, 1.8, -0.06)
        elif ct == "rose_twist_push":
            h = Vector(rose_p) + Vector((0,0,4.52))
            place_cam((h.x-0.25, h.y+4.9-0.7*ease-0.45*drift, h.z+0.10), h, 52.0+3.5*drift, 1.6, -0.06)
        elif ct == "impact_rose_truth":
            h = Vector(rose_p) + Vector((0,0,4.52)); kd, kr = impact_kick(fr30, 0.45, -3.6)
            place_cam((h.x-0.3, h.y+4.9-0.65*ease-0.4*drift, h.z+0.12-kd), h, 53.0+4.0*drift, kr, -0.06)
        elif ct == "whip_ren_caught":
            h = Vector(ren_p) + Vector((0,0,4.55)); wx = 2.2*(WHIP_LAND**max(0.0,fr30))
            place_cam((h.x+wx+0.25, h.y+5.1-0.6*ease-0.4*drift, h.z+0.14), h, 50.0+3.0*drift, 2.8, -0.06)
        else:
            place_cam((LOOP_POS[0], LOOP_POS[1] - 1.8*(1.0-prog), LOOP_POS[2]), LOOP_TGT, LOOP_LENS + 3.5*(1.0-prog), 0.0, -0.03)
        scn.render.filepath = os.path.join(OUT_FRAMES, f"f_{gf:05d}.png")
        bpy.ops.render.render(write_still=True)

for b in [b for b in TIMELINE["beats"] if b["index"] % NUM_SEGS == SEG_IDX]: render_beat(b)
print(f"Worker {SEG_IDX} done.")
