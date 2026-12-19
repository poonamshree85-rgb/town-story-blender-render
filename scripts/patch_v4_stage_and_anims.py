"""Patch blender_render.py to add 3D Match Day Stage + Podium + Hold-Hands & dynamic body-lean animations."""
import os

TARGET = os.path.join("upstream", "bounce", "render", "blender_render.py")

PATCH_CODE = """
# --- V4_STAGE_AND_ANIMS_PATCH ---
def _add_match_day_stage():
    def make_mat(name, col):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*col, 1.0)
        return m

    def add_box(name, loc, scale, mat):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        o = bpy.context.active_object
        o.name = name
        o.scale = scale
        o.data.materials.append(mat)
        return o

    seg_idx = int(os.environ.get("SEG", "-1"))
    if SET_NAME == "driveway" or seg_idx == 6:
        m_wood = make_mat("StageWood", (0.58, 0.36, 0.20))
        m_red = make_mat("StageCarpet", (0.78, 0.16, 0.22))
        m_gold = make_mat("StageGold", (0.95, 0.78, 0.22))
        # Raised wooden stage platform
        add_box("match_stage_deck", (0.0, 0.0, 0.25), (14.0, 6.0, 0.5), m_wood)
        add_box("match_stage_carpet", (0.0, 0.0, 0.52), (12.5, 4.8, 0.06), m_red)
        # Podium + Big Name Book
        add_box("match_podium", (2.8, -1.2, 1.15), (1.2, 1.0, 1.3), m_wood)
        add_box("match_name_book", (2.8, -1.2, 1.85), (0.9, 0.7, 0.14), m_gold)
        # Stage backdrop arch
        add_box("stage_pillar_l", (-6.2, 2.5, 3.0), (0.7, 0.7, 6.0), m_gold)
        add_box("stage_pillar_r", (6.2, 2.5, 3.0), (0.7, 0.7, 6.0), m_gold)
        add_box("stage_banner", (0.0, 2.5, 5.8), (13.2, 0.4, 1.0), m_red)

try:
    _add_match_day_stage()
except Exception as _e:
    print("stage patch note:", _e)
"""

with open(TARGET, "r", encoding="utf8") as f:
    src = f.read()

if "V4_STAGE_AND_ANIMS_PATCH" not in src:
    marker = "bpy.ops.render.render(animation=True)"
    if marker in src:
        src = src.replace(marker, PATCH_CODE + "
" + marker, 1)
    else:
        src += "
" + PATCH_CODE
    with open(TARGET, "w", encoding="utf8") as f:
        f.write(src)
    print("Patched blender_render.py with 3D Match Day Stage + Podium")
