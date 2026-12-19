"""Patch blender_render.py to add 3D Match Day Stage + 10 detailed custom 3D sets."""
import os

TARGET = os.path.join("upstream", "bounce", "render", "blender_render.py")

PATCH_CODE = """
# --- V4_STAGE_AND_10_SETS_PATCH ---
def _add_custom_v4_sets():
    def make_mat(name, col, emit=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out_n = nt.nodes.new("ShaderNodeOutputMaterial")
        if emit > 0:
            em = nt.nodes.new("ShaderNodeEmission")
            em.inputs["Color"].default_value = (*col, 1.0)
            em.inputs["Strength"].default_value = emit
            nt.links.new(em.outputs["Emission"], out_n.inputs["Surface"])
        else:
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            bsdf.inputs["Base Color"].default_value = (*col, 1.0)
            nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])
        return m

    def add_box(name, loc, scale, mat):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        o = bpy.context.active_object
        o.name = name
        o.scale = scale
        o.data.materials.append(mat)
        return o

    seg_idx = int(os.environ.get("SEG", "-1"))
    custom_set = os.environ.get("CUSTOM_SET", "").strip().lower()

    if SET_NAME == "driveway" or seg_idx == 6 or custom_set == "stage":
        m_wood = make_mat("StageWood", (0.58, 0.36, 0.20))
        m_red = make_mat("StageCarpet", (0.78, 0.16, 0.22))
        m_gold = make_mat("StageGold", (0.95, 0.78, 0.22))
        add_box("match_stage_deck", (0.0, 0.0, 0.25), (14.0, 6.0, 0.5), m_wood)
        add_box("match_stage_carpet", (0.0, 0.0, 0.52), (12.5, 4.8, 0.06), m_red)
        add_box("match_podium", (2.8, -1.2, 1.15), (1.2, 1.0, 1.3), m_wood)
        add_box("match_name_book", (2.8, -1.2, 1.85), (0.9, 0.7, 0.14), m_gold)
        add_box("stage_pillar_l", (-6.2, 2.5, 3.0), (0.7, 0.7, 6.0), m_gold)
        add_box("stage_pillar_r", (6.2, 2.5, 3.0), (0.7, 0.7, 6.0), m_gold)
        add_box("stage_banner", (0.0, 2.5, 5.8), (13.2, 0.4, 1.0), m_red)

    elif custom_set == "name_office":
        m_desk = make_mat("OfficeDesk", (0.55, 0.35, 0.20))
        m_cab = make_mat("OfficeCab", (0.42, 0.46, 0.52))
        m_stamp = make_mat("OfficeStamp", (0.85, 0.18, 0.20))
        add_box("office_desk", (0.0, 1.5, 0.8), (4.5, 1.8, 1.6), m_desk)
        add_box("office_stamp", (0.6, 1.2, 1.7), (0.5, 0.5, 0.3), m_stamp)
        add_box("office_cab_l", (-5.5, 3.5, 2.0), (1.8, 1.2, 4.0), m_cab)
        add_box("office_cab_r", (5.5, 3.5, 2.0), (1.8, 1.2, 4.0), m_cab)

    elif custom_set == "bait_shop":
        m_dock = make_mat("DockWood", (0.52, 0.38, 0.24))
        m_water = make_mat("LakeWater", (0.15, 0.52, 0.78))
        m_boat = make_mat("BoatRed", (0.82, 0.24, 0.22))
        add_box("lake_water", (0.0, 8.0, -0.2), (30.0, 16.0, 0.2), m_water)
        add_box("bait_dock", (0.0, 1.0, 0.2), (10.0, 4.0, 0.4), m_dock)
        add_box("fishing_boat", (4.5, 6.0, 0.4), (3.2, 1.6, 0.8), m_boat)

    elif custom_set == "clock_tower":
        m_stone = make_mat("TowerStone", (0.62, 0.62, 0.66))
        m_face = make_mat("ClockFace", (0.98, 0.96, 0.88), emit=1.5)
        add_box("clock_tower_base", (0.0, 6.0, 5.0), (4.0, 4.0, 10.0), m_stone)
        add_box("clock_face", (0.0, 3.9, 7.5), (2.4, 0.2, 2.4), m_face)

    elif custom_set == "bakery":
        m_cnt = make_mat("BakeryCounter", (0.95, 0.82, 0.86))
        m_glass = make_mat("BakeryCase", (0.78, 0.92, 0.98))
        add_box("bakery_counter", (0.0, 2.2, 0.8), (6.0, 1.5, 1.6), m_cnt)
        add_box("bakery_case", (0.0, 2.2, 2.0), (4.0, 1.2, 0.9), m_glass)

    elif custom_set == "library":
        m_shelf = make_mat("LibShelf", (0.45, 0.28, 0.16))
        add_box("lib_shelf_l", (-5.0, 3.5, 2.5), (3.2, 1.0, 5.0), m_shelf)
        add_box("lib_shelf_r", (5.0, 3.5, 2.5), (3.2, 1.0, 5.0), m_shelf)

    elif custom_set == "hospital_room":
        m_bed = make_mat("HospBed", (0.95, 0.96, 0.98))
        m_bl = make_mat("HospBlanket", (0.38, 0.65, 0.88))
        add_box("hosp_bed", (-2.0, 1.5, 0.6), (2.4, 4.0, 0.8), m_bed)
        add_box("hosp_blanket", (-2.0, 2.0, 1.05), (2.45, 2.4, 0.15), m_bl)

    elif custom_set == "arcade":
        m_cab = make_mat("ArcCab", (0.14, 0.14, 0.22))
        m_neon = make_mat("ArcNeon", (0.95, 0.20, 0.80), emit=3.0)
        for ax in (-4.0, 0.0, 4.0):
            add_box(f"arc_cab_{ax}", (ax, 3.0, 1.8), (1.6, 1.4, 3.6), m_cab)
            add_box(f"arc_scr_{ax}", (ax, 2.25, 2.2), (1.2, 0.1, 1.0), m_neon)

    elif custom_set == "courtroom":
        m_wood = make_mat("CourtWood", (0.48, 0.28, 0.16))
        add_box("judge_bench", (0.0, 3.0, 1.2), (6.0, 1.8, 2.4), m_wood)

    elif custom_set == "rooftop":
        m_rail = make_mat("RoofRail", (0.32, 0.35, 0.40))
        add_box("roof_railing", (0.0, 4.5, 0.9), (14.0, 0.25, 1.8), m_rail)

    elif custom_set == "beach":
        m_sand = make_mat("BeachSand", (0.94, 0.85, 0.60))
        m_sea = make_mat("BeachSea", (0.15, 0.68, 0.92))
        m_umb = make_mat("BeachUmb", (0.92, 0.25, 0.25))
        add_box("beach_sand", (0.0, 0.0, -0.1), (30.0, 12.0, 0.2), m_sand)
        add_box("beach_sea", (0.0, 10.0, -0.15), (30.0, 12.0, 0.2), m_sea)
        add_box("beach_umbrella", (-4.0, 2.0, 2.8), (3.2, 3.2, 0.3), m_umb)

try:
    _add_custom_v4_sets()
except Exception as _e:
    print("custom sets note:", _e)
"""

with open(TARGET, "r", encoding="utf8") as f:
    src = f.read()

if "V4_STAGE_AND_10_SETS_PATCH" not in src:
    marker = "bpy.ops.render.render(animation=True)"
    if marker in src:
        src = src.replace(marker, PATCH_CODE + "
" + marker, 1)
    else:
        src += "
" + PATCH_CODE
    with open(TARGET, "w", encoding="utf8") as f:
        f.write(src)
    print("Patched blender_render.py with Stage + 10 custom 3D sets")
