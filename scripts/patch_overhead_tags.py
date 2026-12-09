"""Patch upstream/bounce/render/blender_render.py to render 3D neon overhead name tags."""
import os

TARGET = os.path.join("upstream", "bounce", "render", "blender_render.py")

PATCH_CODE = '''
# --- OVERHEAD_TAGS_PATCH ---
def _apply_overhead_tags():
    import glob
    tag_file = None
    for cand in [
        os.path.join(os.path.dirname(bake_path), "overhead_tags.json"),
        os.path.join(os.path.dirname(os.path.dirname(bake_path)), "overhead_tags.json"),
    ]:
        if os.path.exists(cand):
            tag_file = cand
            break
    if not tag_file:
        matches = glob.glob(os.path.join(BOUNCE, "clips", "*", "overhead_tags.json"))
        if matches:
            tag_file = matches[0]
    if not tag_file:
        return
    try:
        tags = json.load(open(tag_file, encoding="utf8"))
    except Exception:
        return
    if not isinstance(tags, dict) or not tags:
        return

    mat = bpy.data.materials.new("NeonTagMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    em_n = nt.nodes.new("ShaderNodeEmission")
    em_n.inputs["Color"].default_value = (1.0, 0.18, 0.65, 1.0)
    em_n.inputs["Strength"].default_value = 4.0
    nt.links.new(em_n.outputs["Emission"], out_n.inputs["Surface"])

    for actor_name, label in tags.items():
        if not label:
            continue
        curve = bpy.data.curves.new(name=f"tag_{actor_name}", type="FONT")
        curve.body = str(label)
        curve.align_x = "CENTER"
        curve.size = 0.55
        curve.extrude = 0.04
        obj = bpy.data.objects.new(f"tag_{actor_name}", curve)
        obj.data.materials.append(mat)
        scene.collection.objects.link(obj)

        # Track camera so text always faces viewer
        c = obj.constraints.new(type="TRACK_TO")
        c.target = cam
        c.track_axis = "TRACK_Z"
        c.up_axis = "UP_Y"

        # Keyframe position above actor on every frame
        for fi, fr in enumerate(frames, start=1):
            actors_dict = fr.get("actors", {})
            ad = actors_dict.get(actor_name)
            if not ad:
                continue
            pos = ad.get("pos") or ad.get("root") or [0, 0, 0]
            obj.location = (float(pos[0]), float(pos[1]), float(pos[2]) + 5.8)
            obj.keyframe_insert(data_path="location", frame=fi)

_apply_overhead_tags()
# --- END_OVERHEAD_TAGS_PATCH ---
'''

with open(TARGET, "r", encoding="utf8") as f:
    src = f.read()

if "OVERHEAD_TAGS_PATCH" not in src:
    # Insert right before the final render loop (`bpy.ops.render.render`)
    marker = "bpy.ops.render.render"
    idx = src.rfind(marker)
    if idx != -1:
        line_start = src.rfind("\n", 0, idx) + 1
        src = src[:line_start] + PATCH_CODE + "\n" + src[line_start:]
    else:
        src = src + "\n" + PATCH_CODE
    with open(TARGET, "w", encoding="utf8") as f:
        f.write(src)
    print("Patched blender_render.py with 3D Neon Overhead Tags!")
else:
    print("blender_render.py already patched.")
