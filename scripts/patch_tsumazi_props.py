"""Patch blender_render.py to add 3D Gaming PC (3 red RGB fans), Monitor, Desk, and animated Red/White USB Stick in bedroom scenes."""
import os

TARGET = os.path.join("upstream", "bounce", "render", "blender_render.py")

PATCH_CODE = '''
# --- TSUMAZI_PROPS_PATCH ---
def _add_tsumazi_props():
    if SET_NAME != "bedroom":
        return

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

    m_desk = make_mat("TsDesk", (0.55, 0.42, 0.28))
    m_case = make_mat("TsPCCase", (0.06, 0.06, 0.08))
    m_scr = make_mat("TsMonitor", (0.12, 0.08, 0.18), emit=1.2)
    m_fan = make_mat("TsRedFan", (1.0, 0.18, 0.18), emit=3.5)
    m_usb_r = make_mat("TsUSBRed", (0.85, 0.12, 0.15))
    m_usb_w = make_mat("TsUSBWhite", (0.92, 0.92, 0.95))

    # Desk + Monitor + PC Tower
    add_box("ts_desk", (0.0, 2.2, 1.6), (4.8, 1.8, 0.18), m_desk)
    add_box("ts_monitor", (-0.6, 2.5, 2.8), (2.4, 0.12, 1.4), m_scr)
    add_box("ts_pc", (1.3, 2.2, 2.6), (0.9, 1.4, 1.8), m_case)
    for fz in (2.05, 2.6, 3.15):
        add_box(f"ts_fan_{fz}", (1.3, 1.48, fz), (0.52, 0.05, 0.42), m_fan)

    # Animated Red & White USB Stick sliding toward PC
    usb_body = add_box("ts_usb_body", (-0.2, 1.4, 2.3), (0.55, 0.22, 0.18), m_usb_r)
    usb_tip = add_box("ts_usb_tip", (0.16, 1.4, 2.3), (0.22, 0.16, 0.12), m_usb_w)
    for fi in (1, max(2, len(frames) // 2), len(frames)):
        t = (fi - 1) / max(1, len(frames) - 1)
        x_off = -0.5 + 1.2 * t
        usb_body.location = (x_off, 1.45, 2.35)
        usb_tip.location = (x_off + 0.36, 1.45, 2.35)
        usb_body.keyframe_insert(data_path="location", frame=fi)
        usb_tip.keyframe_insert(data_path="location", frame=fi)

_add_tsumazi_props()
# --- END_TSUMAZI_PROPS_PATCH ---
'''

with open(TARGET, "r", encoding="utf8") as f:
    src = f.read()

if "TSUMAZI_PROPS_PATCH" not in src:
    marker = "bpy.ops.render.render"
    idx = src.rfind(marker)
    if idx != -1:
        ls = src.rfind("\n", 0, idx) + 1
        src = src[:ls] + PATCH_CODE + "\n" + src[ls:]
    else:
        src += "\n" + PATCH_CODE
    with open(TARGET, "w", encoding="utf8") as f:
        f.write(src)
    print("Patched blender_render.py with 3D Gaming PC + USB Stick!")
