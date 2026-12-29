"""Prepare a dynamic AI-generated story or default sink_crush clip for town-story-engine."""
import base64
import json
import math
import os
import shutil

ROOT = os.path.abspath("upstream")
CLIPS_DIR = os.path.join(ROOT, "bounce", "clips")
AVATARS_DIR = os.path.join(ROOT, "assets", "avatars_classic")

VALID_SETS = {"school_front", "school_hall", "cafeteria", "park", "driveway", "bedroom", "playground", "dining_room", "doctor_office", "match_stage", "name_office", "bait_shop", "shirahana_school", "suzukaze_street", "sunset_station", "phone_texts", "yandere_closet", "yandere_bedroom"}
VALID_FACES = {
    "neutral", "sad", "cry", "happy", "laugh", "grin", "joy", "shock",
    "scream", "worried", "nervous", "smug", "angry", "furious", "dizzy",
    "blushing", "love", "talk", "dotSmile",
    "sparkle", "sob", "shy", "sleepy", "side_eye", "wink",
    "heart_eyes", "star_struck", "blush_smile", "eyebrow_raise", "pout",
    "confused", "deadpan", "determined",
}
DEFAULT_CAST = {
    "kip": "kip_c",
    "leo": "leo_c",
    "maya": "mia",
    "mia": "mia",
    "milo": "milo_c",
    "dad": "dad_c",
    "mom": "mom_c",
    "mayor": "mayor_c",
    "police": "police_c",
}


def available_avatars():
    if not os.path.isdir(AVATARS_DIR):
        return set(DEFAULT_CAST.values())
    return {
        d for d in os.listdir(AVATARS_DIR)
        if os.path.isdir(os.path.join(AVATARS_DIR, d))
    }


def build_fallback_plan(prompt_text):
    clean = (prompt_text or "In this town, every secret pops out loud above your head!").strip()
    return {
        "cast": {"kip": "kip_c", "maya": "mia", "leo": "leo_c"},
        "beats": [
            {
                "text": clean[:115],
                "set": "school_front",
                "place": {"kip": [-9.5, 0.4, -70], "maya": [3.5, 0.4, 10]},
                "do": [
                    {"who": "kip", "do": "run", "to": [-3.0, 0.4], "at": "w0"},
                    {"who": "kip", "do": "face", "face": "shock", "at": "w3"},
                    {"who": "maya", "do": "wave", "at": "w2"},
                    {"who": "maya", "do": "face", "face": "love", "at": "w4"},
                ],
                "shots": [
                    {"at": "w0", "on": "kip", "size": "medium", "height": "chest", "az": -15, "world_az": True, "follow": True},
                    {"at": "w4", "on": ["kip", "maya"], "size": "group", "az": 0, "world_az": True},
                ],
                "life": [1, 1],
            },
            {
                "text": "Leo spotted us from across the yard and started laughing out loud.",
                "set": "school_hall",
                "place": {"leo": [-4.5, 0.0, -10], "kip": [0.0, 0.0, 0], "maya": [4.5, 0.0, 10]},
                "do": [
                    {"who": "leo", "do": "point", "xy": [0.0, 0.0], "at": "w1"},
                    {"who": "leo", "do": "face", "face": "laugh", "at": "w2"},
                    {"who": "kip", "do": "face", "face": "blushing", "at": "w4"},
                ],
                "shots": [
                    {"at": "w0", "on": ["leo", "kip", "maya"], "size": "group", "az": 0, "world_az": True},
                ],
                "life": [1, 1],
            },
            {
                "text": "I tried to play it cool, but panicked and dropped straight into a huge reaction!",
                "set": "cafeteria",
                "place": {"kip": [-3.0, 0.0, -10], "maya": [3.0, 0.0, 10]},
                "do": [
                    {"who": "kip", "do": "sink", "to": 1.8, "slam": True, "at": "w5"},
                    {"who": "kip", "do": "face", "face": "scream", "at": "w4"},
                    {"who": "maya", "do": "face", "face": "shock", "at": "w5"},
                ],
                "shots": [
                    {"at": "w0", "on": ["kip", "maya"], "size": "group", "az": 0, "world_az": True},
                ],
                "life": [1, 1],
            },
            {
                "text": "Before anyone could tease me, Maya smiled and helped turn the whole day around.",
                "set": "park",
                "place": {"kip": [-2.8, 0.0, -10], "maya": [2.8, 0.0, 10]},
                "do": [
                    {"who": "maya", "do": "wave", "at": "w1"},
                    {"who": "maya", "do": "face", "face": "happy", "at": "w2"},
                    {"who": "kip", "do": "pop", "at": "w4"},
                    {"who": "kip", "do": "face", "face": "love", "at": "w5"},
                ],
                "shots": [
                    {"at": "w0", "on": ["kip", "maya"], "size": "group", "az": 0, "world_az": True},
                ],
                "life": [1, 2],
            },
        ],
    }


VALID_VERBS = {
    "walk", "run", "scurry", "carry", "fall", "drop", "fall_back", "slide",
    "backwards", "get_up", "help_up", "jump", "hop", "pose", "look", "nod",
    "shock", "wave", "point", "face", "turn", "alive", "turkey", "unturkey",
    "sink", "pop", "hold", "selfie", "photo", "loop", "sit", "stand", "lie",
    "sleep", "eat", "rock_race", "ride", "give", "bug", "cure", "hug",
    "high_five", "draw", "scoop", "fly", "land", "hide", "vanish", "show", "sfx",
}
VALID_POSES = {
    "neutral", "rest", "point", "both_arms_up", "hands_on_head", "hands_on_face",
    "shrug", "arms_crossed", "hold_forward", "scrub", "headscrub", "cover",
    "hips", "facepalm", "think", "flex_r", "flex_l", "wave", "ta-da", "tada", "carry",
}
POSE_ALIASES = {"cheer": "both_arms_up", "arms_up": "both_arms_up", "hands_on_hips": "hips"}


def finite_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def normalize_action(action, place):
    """Repair required engine fields before any segment is sent to Blender."""
    item = dict(action)
    verb = str(item.get("do", "")).strip().lower()
    if verb not in VALID_VERBS:
        print(f"Skipped unsupported action: {verb!r}")
        return None
    item["do"] = verb
    item["at"] = item.get("at") or "w0"
    if verb == "sfx":
        if not isinstance(item.get("name"), str) or not item["name"].strip():
            print("Skipped sound action without a name")
            return None
        item.pop("who", None)
        return item
    who = str(item.get("who", "")).strip().lower()
    if who not in place:
        print(f"Skipped action for absent actor: {who!r}")
        return None
    item["who"] = who
    if "face" in item and item["face"] not in VALID_FACES:
        item["face"] = "happy"
    if verb == "face":
        item.setdefault("face", "happy")
    if verb == "pose":
        pose = item.get("pose")
        if isinstance(pose, str):
            pose = POSE_ALIASES.get(pose.strip().lower(), pose.strip().lower())
            if pose not in VALID_POSES:
                pose = "shrug"
        elif isinstance(pose, dict):
            # Joint overrides must contain finite numeric values (paired arms use two).
            pose = {k: v for k, v in pose.items() if
                    (finite_number(v) or isinstance(v, (list, tuple)) and len(v) == 2
                     and all(finite_number(n) for n in v)) and
                    k.split(".")[0] in {"arms", "larm", "rarm", "head", "torso", "lleg", "rleg"}}
            pose = pose or "shrug"
        else:
            pose = "shrug"
        if item.get("pose") != pose:
            print(f"Repaired pose for {who} at {item['at']}: {pose}")
        item["pose"] = pose
    if verb in {"walk", "run", "scurry", "carry", "ride", "rock_race"}:
        to = item.get("to")
        if not isinstance(to, (list, tuple)) or len(to) < 2 or not all(finite_number(n) for n in to[:2]):
            item["to"] = [place[who][0] + 3.0, place[who][1]]
            print(f"Repaired movement destination for {who}")
        else:
            item["to"] = list(to[:2])
    target_field = "target" if verb in {"help_up", "scoop"} else "to" if verb in {"give", "hug", "high_five"} else None
    if target_field:
        target = str(item.get(target_field, "")).strip().lower()
        if target not in place or target == who:
            print(f"Skipped {verb} with absent partner: {target!r}")
            return None
        item[target_field] = target
    return item


def sanitize_plan(plan):
    avail = available_avatars()
    raw_cast = plan.get("cast") if isinstance(plan.get("cast"), dict) else {}
    cast = {}
    for role, av in raw_cast.items():
        rkey = str(role).strip().lower()
        cand = str(av).strip()
        if cand in avail:
            cast[rkey] = cand
        elif rkey in DEFAULT_CAST and DEFAULT_CAST[rkey] in avail:
            cast[rkey] = DEFAULT_CAST[rkey]
        else:
            cast[rkey] = "kip_c" if "kip_c" in avail else next(iter(avail))
    if not cast:
        cast = {"kip": "kip_c", "maya": "mia", "leo": "leo_c"}

    beats = plan.get("beats") if isinstance(plan.get("beats"), list) else []
    clean_beats = []
    roles = list(cast.keys())

    for b in beats[:24]:
        if not isinstance(b, dict):
            continue
        txt = str(b.get("text", "")).strip()
        if not txt:
            continue
        s = str(b.get("set", "school_front")).strip()
        if s not in VALID_SETS:
            s = "school_front"

        raw_place = b.get("place") if isinstance(b.get("place"), dict) else {}
        place = {}
        for k, v in raw_place.items():
            rk = str(k).strip().lower()
            if rk in cast and isinstance(v, (list, tuple)) and len(v) >= 2:
                x = float(v[0])
                y = float(v[1])
                yaw = float(v[2]) if len(v) >= 3 else 0.0
                place[rk] = [x, y, yaw]
        if not place:
            r0 = roles[0]
            place[r0] = [-3.0, 0.0, -10]
            if len(roles) > 1:
                place[roles[1]] = [3.0, 0.0, 10]

        # Enforce safe minimum spacing along x if actors are too close
        pkeys = list(place.keys())
        if len(pkeys) >= 2:
            pkeys.sort(key=lambda k: place[k][0])
            for i in range(1, len(pkeys)):
                prev_x = place[pkeys[i - 1]][0]
                if abs(place[pkeys[i]][0] - prev_x) < 4.5 and abs(place[pkeys[i]][1] - place[pkeys[i - 1]][1]) < 2.0:
                    place[pkeys[i]][0] = prev_x + 5.0

        raw_do = b.get("do") if isinstance(b.get("do"), list) else []
        clean_do = []
        for act in raw_do:
            if not isinstance(act, dict):
                continue
            item = normalize_action(act, place)
            if item is not None:
                clean_do.append(item)

        beat_out = {
            "text": txt,
            "set": s,
            "place": place,
            "do": clean_do,
            "life": b.get("life", [0, 1]),
        }
        # Only pass world_az shots if valid; otherwise let plan_story generate safe shots
        if isinstance(b.get("shots"), list) and b["shots"]:
            safe_shots = []
            for sh in b["shots"]:
                if isinstance(sh, dict) and sh.get("on"):
                    s2 = dict(sh)
                    s2["world_az"] = True
                    safe_shots.append(s2)
            if safe_shots:
                beat_out["shots"] = safe_shots
        clean_beats.append(beat_out)

    if not clean_beats:
        return build_fallback_plan("")
    return {"cast": cast, "beats": clean_beats}


def main():
    b64 = os.environ.get("PLAN_JSON_B64", "").strip()
    prompt = os.environ.get("STORY_PROMPT", "").strip()

    if not b64 and not prompt:
        clip_name = "sink_crush"
        dest = os.path.join(CLIPS_DIR, clip_name)
        shutil.copytree(os.path.join("projects", "sink_crush"), dest, dirs_exist_ok=True)
        plan = sanitize_plan(json.load(open(os.path.join(dest, "plan.json"), encoding="utf8")))
        with open(os.path.join(dest, "plan.json"), "w", encoding="utf8") as f:
            json.dump(plan, f, indent=2)
        num_segs = len(plan.get("beats", []))
        target_secs = 45
    else:
        clip_name = "custom_story"
        dest = os.path.join(CLIPS_DIR, clip_name)
        os.makedirs(os.path.join(dest, "audio"), exist_ok=True)
        plan = None
        if b64:
            try:
                raw = base64.b64decode(b64).decode("utf8")
                plan = json.loads(raw)
            except Exception as e:
                print("Failed to decode PLAN_JSON_B64:", e)
        if not plan:
            plan = build_fallback_plan(prompt)
        plan = sanitize_plan(plan)
        with open(os.path.join(dest, "plan.json"), "w", encoding="utf8") as f:
            json.dump(plan, f, indent=2)
        tags = plan.get("tags") if isinstance(plan.get("tags"), dict) else {}
        if tags:
            with open(os.path.join(dest, "overhead_tags.json"), "w", encoding="utf8") as f:
                json.dump(tags, f, indent=2)
            print("Saved overhead_tags.json:", tags)
        script_lines = [b["text"] for b in plan["beats"]]
        with open(os.path.join(dest, "script.txt"), "w", encoding="utf8") as f:
            f.write("\n".join(script_lines) + "\n")
        num_segs = len(plan["beats"])
        target_secs = max(16, min(110, int(round(num_segs * 5.0))))

    seg_matrix = list(range(num_segs))
    print(f"Prepared clip={clip_name} beats={num_segs} target_secs={target_secs} matrix={seg_matrix}")

    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a") as f:
            f.write(f"clip_name={clip_name}\n")
            f.write(f"target_secs={target_secs}\n")
            f.write(f"seg_matrix={json.dumps(seg_matrix)}\n")


if __name__ == "__main__":
    main()
