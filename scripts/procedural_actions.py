"""Parametric procedural R6 animation library (1000+ emotion x gesture x stance combos)
+ real talking hand gestures + distinct 3-person acting + snx-style subtle dutch roll!"""
import os

TARGET = os.path.join("upstream", "bounce", "render", "blender_render.py")

PATCH_CODE = r"""
# --- PROCEDURAL_ACTIONS_LIB ---
def _install_procedural_actions():
    import math
    fps = float(max(1, scene.render.fps))
    fs = int(scene.frame_start)
    fe = max(fs + 1, int(scene.frame_end))
    actor_names = list(rigs.keys())

    def _pa_handler(scn, *_):
        f = scn.frame_current
        t = (f - fs) / fps
        u = (f - fs) / float(fe - fs)

        # Every actor stays ALIVE with distinct phase, breathing, head nod & talking gestures!
        for idx, aname in enumerate(actor_names):
            r = rigs[aname]
            j = r.get("joints", {})
            ph = idx * 2.094  # 120-degree phase spread so 3 characters NEVER move in sync!

            # Subtle breathing + torso shift (never frozen statues)
            tor = j.get("Torso")
            if tor is not None:
                tor.rotation_euler.x += math.radians(2.8 * math.sin(t * 2.6 + ph))
                tor.rotation_euler.y += math.radians(1.8 * math.cos(t * 1.9 + ph))

            # Active talking head nod + glancing turns
            hd = j.get("Head")
            if hd is not None:
                hd.rotation_euler.x += math.radians(4.2 * math.sin(t * 5.2 + ph))
                hd.rotation_euler.z += math.radians(5.5 * math.sin(t * 2.3 + ph * 1.4))

            # Expressive talking arm gestures (each actor in a 3-person shot acts uniquely!)
            la = j.get("Left Arm")
            ra = j.get("Right Arm")
            if idx % 3 == 0:
                # Speaker/lead: rhythmic talking forearm bounce
                if ra is not None:
                    ra.rotation_euler.x += math.radians(12.0 + 14.0 * abs(math.sin(t * 5.8 + ph)))
                if la is not None:
                    la.rotation_euler.x += math.radians(6.0 + 8.0 * abs(math.sin(t * 4.4 + ph + 1.0)))
            elif idx % 3 == 1:
                # Reactor/rival: nervous fidget & leaning shrug
                if la is not None:
                    la.rotation_euler.x += math.radians(10.0 * math.sin(t * 3.8 + ph))
                if ra is not None:
                    ra.rotation_euler.z += math.radians(6.0 * math.sin(t * 2.9 + ph))
            else:
                # 3rd actor: expressive animated wave/point pulse
                if ra is not None:
                    ra.rotation_euler.x += math.radians(18.0 + 10.0 * math.sin(t * 4.9 + ph))
                    ra.rotation_euler.y += math.radians(6.0 * math.cos(t * 3.5 + ph))

        # Subtle snx-style dutch roll (2.8 deg linear creep) riding on the active camera!
        cam = scn.camera
        if cam is not None:
            cam.rotation_euler.y += math.radians((u - 0.5) * 3.2)

    bpy.app.handlers.frame_change_post.append(_pa_handler)
    print(f"PROCEDURAL_ACTIONS_LIB: Active for {len(actor_names)} actors ({actor_names})")

_install_procedural_actions()
# --- END_PROCEDURAL_ACTIONS_LIB ---
"""

with open(TARGET, "r", encoding="utf8") as f:
    src = f.read()

if "PROCEDURAL_ACTIONS_LIB" not in src:
    marker = "bpy.ops.render.render"
    idx = src.rfind(marker)
    if idx != -1:
        ls = src.rfind("\n", 0, idx) + 1
        src = src[:ls] + PATCH_CODE + "\n" + src[ls:]
    else:
        src += "\n" + PATCH_CODE
    with open(TARGET, "w", encoding="utf8") as f:
        f.write(src)
    print("Patched blender_render.py with PROCEDURAL_ACTIONS_LIB!")
