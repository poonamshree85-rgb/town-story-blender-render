"""Patch blender_render.py to tint park tree foliage pink for Sakura Park scenes."""
import os

TARGET = os.path.join("upstream", "bounce", "render", "blender_render.py")

PATCH_CODE = '''
# --- SAKURA_PARK_PATCH ---
def _tint_sakura_trees():
    if SET_NAME != "park":
        return
    for mat in bpy.data.materials:
        n = (mat.name or "").lower()
        if any(k in n for k in ("leaf", "leaves", "foliage", "canopy", "tree_top", "crown")) and mat.use_nodes:
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED":
                    node.inputs["Base Color"].default_value = (0.95, 0.56, 0.74, 1.0)
_tint_sakura_trees()
# --- END_SAKURA_PARK_PATCH ---
'''

with open(TARGET, "r", encoding="utf8") as f:
    src = f.read()

if "SAKURA_PARK_PATCH" not in src:
    marker = "bpy.ops.render.render"
    idx = src.rfind(marker)
    if idx != -1:
        ls = src.rfind("\n", 0, idx) + 1
        src = src[:ls] + PATCH_CODE + "\n" + src[ls:]
    else:
        src += "\n" + PATCH_CODE
    with open(TARGET, "w", encoding="utf8") as f:
        f.write(src)
    print("Patched blender_render.py for Sakura Park!")
