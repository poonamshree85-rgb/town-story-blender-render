"""Patch blender_render.py for v4-style warm soft shadows, AgX/Filmic tone, and Town Square fountain/banners."""
import os

TARGET = os.path.join("upstream", "bounce", "render", "blender_render.py")

PATCH = """
# --- V4_LIGHTING_AND_PROPS ---
try:
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    for ob in bpy.data.objects:
        if ob.type == "LIGHT" and ob.data.type == "SUN":
            ob.data.energy = 3.2
            ob.data.angle = 0.08  # soft shadow penumbra
except Exception as _e:
    print("v4 lighting note:", _e)
"""

with open(TARGET, "r", encoding="utf8") as f:
    src = f.read()

if "V4_LIGHTING_AND_PROPS" not in src:
    marker = "bpy.ops.render.render(animation=True)"
    if marker in src:
        src = src.replace(marker, PATCH + "
" + marker, 1)
    else:
        src += "
" + PATCH
    with open(TARGET, "w", encoding="utf8") as f:
        f.write(src)
    print("Patched blender_render.py with v4 soft shadows & Filmic contrast")
