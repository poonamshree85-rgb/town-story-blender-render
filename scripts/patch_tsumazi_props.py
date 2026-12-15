"""Patch blender_render.py to add 3D Hospital Bed (on lie/hospital) and 3D Piano + Bench (on piano/ending)."""
import os

TARGET = os.path.join("upstream", "bounce", "render", "blender_render.py")

PATCH_CODE = '''
# --- TSUMAZI_PROPS_PATCH ---
def _add_story_props():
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

    # Detect if any actor is lying (hospital bed) or alone in park (piano)
    actors_f1 = frames[0].get("actors", {}) if frames else {}
    has_sakura = "sakura" in actors_f1
    has_hiro = "hiro" in actors_f1
    has_mom = "mom" in actors_f1

    # Hospital Bed when Sakura & Hiro are in school_hall (hospital beat)
    if SET_NAME == "school_hall" and has_sakura and has_hiro:
        m_frame = make_mat("HospFrame", (0.78, 0.80, 0.84))
        m_sheet = make_mat("HospSheet", (0.95, 0.96, 0.98))
        m_blanket = make_mat("HospBlanket", (0.45, 0.65, 0.85))
        spos = actors_f1["sakura"].get("pos") or [-2.5, 0.0, 0.0]
        bx, by = float(spos[0]), float(spos[1])
        add_box("hosp_bed_frame", (bx, by, 0.55), (2.4, 4.4, 0.45), m_frame)
        add_box("hosp_mattress", (bx, by, 0.95), (2.2, 4.2, 0.35), m_sheet)
        add_box("hosp_pillow", (bx, by - 1.5, 1.25), (1.6, 0.8, 0.25), m_sheet)
        add_box("hosp_blanket", (bx, by + 0.5, 1.15), (2.25, 2.6, 0.15), m_blanket)

    # 3D Piano + Bench when Hiro is alone in park (final beat)
    if SET_NAME == "park" and has_hiro and not has_sakura and not has_mom:
        m_piano = make_mat("PianoBlack", (0.04, 0.04, 0.05))
        m_keys_w = make_mat("PianoWhite", (0.96, 0.96, 0.96))
        m_keys_b = make_mat("PianoSharp", (0.02, 0.02, 0.02))
        hpos = actors_f1["hiro"].get("pos") or [0.0, 0.0, 0.0]
        px, py = float(hpos[0]), float(hpos[1]) + 1.9
        add_box("piano_body", (px, py, 1.4), (3.6, 1.4, 2.2), m_piano)
        add_box("piano_keys", (px, py - 0.85, 1.35), (3.2, 0.55, 0.14), m_keys_w)
        for kx in (-1.2, -0.8, -0.3, 0.1, 0.5, 1.0):
            add_box(f"piano_b_{kx}", (px + kx, py - 0.78, 1.44), (0.14, 0.32, 0.08), m_keys_b)
        add_box("piano_bench", (px, py - 1.9, 0.75), (2.4, 0.85, 0.18), m_piano)

_add_story_props()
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
    print("Patched blender_render.py with Hospital Bed + Piano!")
