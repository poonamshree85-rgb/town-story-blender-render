"""Override upstream/assets/generated/faces/*.png with the user's Roblox faces2.zip decals."""
import os
import shutil

ROOT = os.path.abspath("upstream")
FACES_OUT = os.path.join(ROOT, "assets", "generated", "faces")
FACES_CLASSIC = os.path.join(ROOT, "assets", "generated", "faces_classic")
SRC = os.path.abspath("faces2")

MAP = {
    "neutral.png": "S_roblox_smile.png",
    "sad.png": "E_pr_sad.png",
    "cry.png": "E_npc_cry.png",
    "happy.png": "E_tom_laugh.png",
    "laugh.png": "E_tom_laugh.png",
    "grin.png": "S_roblox_smile.png",
    "joy.png": "E_tom_laugh.png",
    "shock.png": "S_surprised_simple.png",
    "scream.png": "S_yell.png",
    "worried.png": "E_mom_scared.png",
    "nervous.png": "E_mom_scared.png",
    "smug.png": "S_smug_closed.png",
    "angry.png": "E_npc_angry.png",
    "furious.png": "S_rage2.png",
    "dizzy.png": "S_exhausted.png",
    "blushing.png": "S_cute_tongue.png",
    "love.png": "S_kiss.png",
    "talk.png": "S_roblox_smile.png",
    "blank.png": "S_roblox_smile.png",
}

os.makedirs(FACES_OUT, exist_ok=True)
for dst_name, src_name in MAP.items():
    s = os.path.join(SRC, src_name)
    if os.path.exists(s):
        shutil.copyfile(s, os.path.join(FACES_OUT, dst_name))
        if os.path.isdir(FACES_CLASSIC):
            shutil.copyfile(s, os.path.join(FACES_CLASSIC, dst_name))

# Also update Mia's default face.png so her resting face matches faces2
mia_face = os.path.join(ROOT, "assets", "avatars_classic", "mia", "face.png")
if os.path.exists(mia_face):
    shutil.copyfile(os.path.join(SRC, "S_roblox_smile.png"), mia_face)

print("Applied", len(MAP), "Roblox faces from faces2/")
