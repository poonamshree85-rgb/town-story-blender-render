"""Install real town-story-engine setlib sets: match_stage, name_office, bait_shop."""
import json
import os

SETLIB_DIR = os.path.join("upstream", "bounce", "render", "setlib")
os.makedirs(SETLIB_DIR, exist_ok=True)

MATCH_STAGE_JSON = {
    "use": "town square Match Day outdoor stage with podium, big name book, fountain, string banners, flower beds",
    "look": "day",
    "surface": "concrete",
    "ambience": ["amb_park", 30],
    "stage": [-12, -4, 12, 6],
    "lanes": [[-40, 8, 40, 8]],
    "spots": [[-10, 5, 20], [10, 5, -20]],
}

MATCH_STAGE_PY = """\"\"\"match_stage: real town-square Match Day stage built with town-story-engine native builders + Roblox models.\"\"\"
import math
import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, grass_mat, concrete_mat, _noise_mat, _brick_mat, lowpoly_pine


def build(rng, lk):
    # Ground: lawn + warm stone plaza LOWERED to z=-0.90 so the raised stage top sits FLUSH at z=0.0!
    plane("ms_lawn", -600, -600, 600, 600, -0.92, grass_mat("ms_grass"))
    plaza_mat = _noise_mat("ms_plaza", "#e7dfd0", "#d8cebc", scale=26.0, rough=0.82, speck="#b3a792", bump=0.10)
    P = Batch("ms_plaza")
    P.box((0, -2, -0.90), (58, 44, 0.08), plaza_mat)
    # Center walkway aisle leading to the stage steps
    P.box((0, 12, -0.88), (10, 22, 0.08), _noise_mat("ms_walk", "#f0e7d6", "#dfd4bf", scale=20.0, rough=0.78))
    P.build()

    # Materials
    wood_d = _noise_mat("ms_wood_d", "#7b4b2a", "#663c20", scale=18.0, rough=0.65, bump=0.06)
    wood_l = _noise_mat("ms_wood_l", "#a66d42", "#8e5832", scale=22.0, rough=0.62, bump=0.05)
    carpet = mat("ms_carpet", "#c82333", 0.78)
    gold = mat("ms_gold", "#f5c542", 0.25, spec=0.8)
    navy = mat("ms_navy", "#1e3a6e", 0.55)
    trim = mat("ms_trim", "#ffffff", 0.45)
    brick = _brick_mat("ms_brick", "#8e3a2d", "#702c22", "#d8cfc2", scale=1.2)
    stone = _noise_mat("ms_stone", "#b7b2a8", "#a19b90", scale=16.0, rough=0.85, bump=0.12)

    # Raised wooden Match Day Stage — TOP CARPET SITS AT z=0.0 right under actors at y=-2..+2!
    ST = Batch("ms_stage")
    ST.box((0, -2.5, -0.48), (20.0, 11.2, 0.90), wood_d)   # main deck (-0.93 to -0.03)
    ST.box((0, -2.5, -0.02), (18.4, 9.6, 0.04), carpet)    # crimson carpet top at z=0.00!
    ST.box((0, -2.5, -0.03), (19.4, 10.6, 0.03), gold)     # gold trim rim
    # Front steps descending from stage front (y=+3.1) down to plaza (-0.90)
    ST.box((0, 3.6, -0.46), (7.2, 1.1, 0.44), wood_l)
    ST.box((0, 4.4, -0.70), (7.2, 1.1, 0.44), wood_l)
    # Brick/column Town Hall backdrop wall behind stage
    ST.box((0, -7.8, 4.9), (21.0, 1.2, 10.6), brick)
    ST.box((0, -7.3, 10.5), (22.6, 2.2, 1.1), stone)       # cornice roof
    for cx in (-8.6, -4.3, 4.3, 8.6):
        ST.box((cx, -6.8, 4.6), (1.1, 1.1, 9.2), trim)     # classical pillars
        ST.box((cx, -6.8, 0.2), (1.5, 1.5, 0.7), stone)
        ST.box((cx, -6.8, 9.3), (1.5, 1.5, 0.6), stone)
    # Stage side curtains
    for sx in (-8.8, 8.8):
        ST.box((sx, -3.5, 4.6), (1.4, 4.6, 9.2), carpet)
    # Big MATCH DAY sign board
    ST.box((0, -6.5, 6.7), (11.6, 0.45, 2.6), navy)
    ST.box((0, -6.4, 8.05), (12.0, 0.5, 0.25), gold)
    ST.box((0, -6.4, 5.35), (12.0, 0.5, 0.25), gold)
    # Podium + BIG GOLD NAME BOOK on stage right (flush on stage z=0.0!)
    ST.box((5.6, -2.4, 0.95), (1.9, 1.5, 1.9), wood_d)
    ST.box((5.6, -2.4, 1.96), (2.2, 1.8, 0.2), wood_l)
    ST.box((5.6, -2.3, 2.18), (1.4, 1.1, 0.26), gold)      # Big Name Book
    ST.box((5.6, -2.3, 2.34), (1.28, 0.96, 0.08), trim)    # white pages
    ST.box((4.6, -2.3, 2.22), (0.35, 0.35, 0.38), mat("ms_stamp", "#d62828", 0.35))
    # Giant spelling letter cards on left easel (flush on stage z=0.0!)
    ST.box((-5.8, -3.0, 1.2), (3.4, 0.3, 2.4), wood_d)
    for i, lx in enumerate((-6.8, -6.15, -5.5, -4.85)):
        ST.box((lx, -2.82, 1.4), (0.55, 0.08, 0.95), trim)
    ST.build()

    # Bold 3D MATCH DAY lettering on sign board (faces +y camera)
    K.text("MATCH DAY", (0, -6.15, 6.75), 1.55, "#ffd447",
           rot=(math.radians(90), 0, math.radians(180)), extrude=0.12, emit=0.6)

    # Festive triangular pennant banners strung ABOVE the MATCH DAY sign (pointing down!)
    flag_cols = [mat(f"ms_fl{i}", c, 0.5) for i, c in enumerate(("#ff4d6d", "#ffd23f", "#3ac6ff", "#a855f7", "#4ade80"))]
    BN = Batch("ms_banners")
    for row_y, row_z in ((-1.0, 9.6), (-5.2, 10.4)):
        BN.box((0, row_y, row_z), (24.0, 0.06, 0.06), mat("ms_rope", "#3b3532", 0.7))
        for k in range(15):
            fx = -10.5 + k * 1.5
            sag = 0.5 * (1.0 - (fx / 11.0) ** 2)
            BN.cone((fx, row_y, row_z - sag - 0.65), 0.04, 0.45, 0.65, flag_cols[k % len(flag_cols)], 4)
    BN.build()

    # Flower beds flanking front corners (v4 town square vibe)
    soil = mat("ms_soil", "#65402b", 0.95)
    f_cols = [mat(f"ms_fw{i}", c, 0.65) for i, c in enumerate(("#ff5d8f", "#ffd23f", "#b388ff", "#ff8c42", "#ff477e"))]
    FB = Batch("ms_flowers")
    for fx, fy in ((-12.5, 4.5), (12.5, 4.5), (-12.5, -2.5), (12.5, -2.5)):
        FB.box((fx, fy, 0.3), (5.0, 2.4, 0.6), stone)
        FB.box((fx, fy, 0.55), (4.4, 1.8, 0.2), soil)
        for _ in range(10):
            FB.cone((fx + rng.uniform(-1.9, 1.9), fy + rng.uniform(-0.7, 0.7), 0.7),
                    0.34, 0.0, 0.48, rng.choice(f_cols), 6)
    FB.build()

    # Real Roblox 3D props from assets/models/
    for bx in (-14.5, 14.5):
        K.place("lamp", (bx, 4.5, -0.86), yaw=0, scale=0.95, occ=True)
        K.place("park_bench", (bx, -4.0, -0.86), yaw=90 if bx < 0 else -90, occ=True)
    for hx, hy, hyaw, hi in ((-34, -22, 15, 0), (34, -22, -15, 1), (-36, 8, 90, 2)):
        K.place(K.M["houses"][hi], (hx, hy, 0.0), yaw=hyaw, scale=0.9)

    # Lush pink sakura + green town trees framing the square
    T = Batch("ms_trees")
    pink = mat("ms_sakura", "#f4a6c2", 0.72)
    green = mat("ms_green", "#49a84c", 0.8)
    trunk = mat("ms_trunk", "#6f4528", 0.9)
    for tx, ty, s, col in (
        (-20, -14, 1.4, pink), (20, -14, 1.35, pink),
        (-24, -4, 1.3, green), (24, -4, 1.3, green),
        (-22, -26, 1.6, green), (22, -26, 1.6, pink),
    ):
        K._round_tree(T, tx, ty, s, col, trunk, rng)
    for _ in range(45):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(42, 110)
        lowpoly_pine(T, math.cos(a) * r, math.sin(a) * r, rng.uniform(1.5, 2.4), green, trunk, rot=rng.uniform(0, 1))
    T.build()
"""

NAME_OFFICE_JSON = {
    "use": "Mrs. Hayes's Name Office: mahogany counter, big Name Book, red stamp, $50 rule sign, bookshelves, daylight window",
    "look": "hall",
    "surface": "wood",
    "ambience": ["amb_school_hall", 32],
    "stage": [-10, -2, 10, 5],
    "lanes": [],
    "spots": [],
}

NAME_OFFICE_PY = """\"\"\"name_office: cozy textured town Name Office built with town-story-engine cutaway walls + Roblox models.\"\"\"
import math
import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, cutaway, _noise_mat


def build(rng, lk):
    X0, X1, Y0, Y1, H = -15.0, 15.0, -10.5, 10.0, 10.5
    floor = K.checker_mat("no_floor", "#c69c6d", "#b58b5c", 2.2, rough=0.35)
    plane("no_floor", X0 - 30, Y0 - 30, X1 + 30, Y1 + 30, 0.0, floor)

    wall_top = mat("no_wall_top", "#f6ebd4", 0.8)
    wall_low = mat("no_wall_low", "#3d6b66", 0.65)
    trim = mat("no_trim", "#ffffff", 0.45)
    wood_d = _noise_mat("no_wood_d", "#5e361c", "#4c2a15", scale=18.0, rough=0.45, bump=0.05)
    wood_l = _noise_mat("no_wood_l", "#8a5634", "#764628", scale=20.0, rough=0.5, bump=0.04)
    gold = mat("no_gold", "#f5c542", 0.25, spec=0.8)
    sky = emit_mat("no_win", "#d8f0ff", 1.8)

    def wall_group(name, cx, cy, sx, sy, p, n, extra=None):
        B = Batch(name)
        B.box((cx, cy, 1.8), (sx, sy, 3.6), wall_low)
        B.box((cx, cy, 3.6 + (H - 3.6) / 2), (sx, sy, H - 3.6), wall_top)
        B.box((cx, cy, 3.6), (sx + 0.06, sy + 0.06, 0.22), trim)
        if extra:
            extra(B)
        cutaway(B.build(), p, n)

    def back(B):
        # Framed daylight window on left
        B.box((-8.5, Y0 + 0.3, 6.2), (5.4, 0.25, 4.2), trim)
        B.box((-8.5, Y0 + 0.44, 6.2), (4.8, 0.1, 3.6), sky)
        B.box((-8.5, Y0 + 0.52, 6.2), (0.2, 0.1, 3.6), trim)
        B.box((-8.5, Y0 + 0.52, 6.2), (4.8, 0.1, 0.2), trim)
        # Framed NAME OFFICE navy sign board in center
        B.box((0.0, Y0 + 0.35, 7.6), (9.6, 0.28, 2.0), mat("no_sign", "#1f3a60", 0.5))
        B.box((0.0, Y0 + 0.42, 8.6), (9.9, 0.3, 0.2), gold)
        B.box((0.0, Y0 + 0.42, 6.6), (9.9, 0.3, 0.2), gold)
        # $50 fee chart on right
        B.box((8.8, Y0 + 0.35, 6.2), (3.4, 0.16, 4.0), mat("no_chart", "#fffdf5", 0.6))
        for i in range(4):
            B.box((8.8, Y0 + 0.46, 7.2 - i * 0.65), (2.4, 0.04, 0.22), mat("no_ink", "#263238", 0.7))

    wall_group("no_back", 0, Y0, X1 - X0, 0.4, (0, Y0, 0), (0, 1, 0), back)
    wall_group("no_left", X0, 0, 0.4, Y1 - Y0, (X0, 0, 0), (1, 0, 0))
    wall_group("no_right", X1, 0, 0.4, Y1 - Y0, (X1, 0, 0), (-1, 0, 0))
    wall_group("no_front", 0, Y1, X1 - X0, 0.4, (0, Y1, 0), (0, -1, 0))

    # Ceiling + glowing lights
    C = Batch("no_ceil")
    C.box((0, 0, H), (X1 - X0, Y1 - Y0, 0.4), trim)
    for lx in (-7.0, 0.0, 7.0):
        C.box((lx, -2.5, H - 0.25), (3.8, 1.4, 0.1), emit_mat("no_light", "#fff9ed", 3.2))
    cutaway(C.build(), (0, 0, H), (0, 0, -1))
    for lx in (-7.0, 0.0, 7.0):
        K.area_light((lx, -2.5, H - 0.6), (3.6, 1.2), 180.0, "#fff5e0", shadow=True)

    # 3D signage text (faces +y camera)
    K.text("NAME OFFICE", (0, Y0 + 0.62, 7.6), 1.05, "#ffd447", rot=(math.radians(90), 0, math.radians(180)), extrude=0.08, emit=0.4)
    K.text("$50", (8.8, Y0 + 0.56, 7.55), 0.72, "#c82333", rot=(math.radians(90), 0, math.radians(180)), extrude=0.04)

    # Mahogany Name Office counter behind the actors
    D = Batch("no_desk")
    D.box((0, -4.0, 1.35), (9.6, 2.2, 2.7), wood_d)
    D.box((0, -4.0, 2.78), (10.2, 2.7, 0.22), wood_l)
    # Big open Name Book + red stamp + brass bell
    D.box((-1.0, -3.7, 3.0), (2.2, 1.5, 0.24), gold)
    D.box((-1.0, -3.7, 3.14), (2.0, 1.32, 0.08), trim)
    D.box((1.5, -3.6, 3.06), (0.65, 0.55, 0.36), mat("no_stamp", "#d62828", 0.3))
    D.box((3.2, -3.6, 3.02), (0.55, 0.55, 0.28), gold)
    # Green desk rug under counter
    D.box((0, -0.8, 0.02), (10.0, 4.8, 0.04), mat("no_rug", "#2d6a4f", 0.92))
    D.build()

    # Real Roblox 3D models: bookshelves packed with name records + wall clock
    K.place("bookshelf", (-11.2, -9.2, 0.0), yaw=0, scale=1.0, occ=True)
    K.place("bookshelf", (11.2, -9.2, 0.0), yaw=0, scale=1.0, occ=True)
    K.place("clock", (-4.8, -10.1, 7.2), yaw=0, scale=0.8)
"""

BAIT_SHOP_JSON = {
    "use": "Nancy's lakeside bait shop and wooden fishing pier overlooking bright blue water, red boat, pines",
    "look": "day",
    "surface": "wood",
    "ambience": ["amb_park", 30],
    "stage": [-10, -2, 10, 4],
    "lanes": [],
    "spots": [],
}

BAIT_SHOP_PY = """\"\"\"bait_shop: sunny lakeside bait shop + wooden fishing pier using town-story-engine builders + Roblox models.\"\"\"
import math
import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, grass_mat, _noise_mat, lowpoly_pine


def build(rng, lk):
    # Shimmering lake water + grassy shore further back behind camera (+y)
    plane("bs_water", -600, -600, 600, 600, -0.35, mat("bs_lake", "#2e9fe3", 0.08, spec=0.8))
    G = Batch("bs_shore")
    G.box((0, 22, 0.0), (140, 18, 0.7), grass_mat("bs_grass"))
    G.box((0, 12.2, -0.1), (140, 4.5, 0.5), _noise_mat("bs_sand", "#e7d4a5", "#d9c28e", scale=22.0, rough=0.9))
    G.build()

    # Wooden fishing pier extending toward -y
    wood = _noise_mat("bs_wood", "#8f623d", "#744c2d", scale=18.0, rough=0.72, bump=0.08)
    wood_d = _noise_mat("bs_wood_d", "#5e3e24", "#4a2f1a", scale=16.0, rough=0.8)
    red_r = mat("bs_red", "#c6392c", 0.65)
    trim = mat("bs_trim", "#f5f1e6", 0.5)
    P = Batch("bs_pier")
    P.box((0, -4.0, -0.18), (24.0, 14.0, 0.36), wood)
    for px in (-10.5, 10.5):
        P.box((px, -10.4, 0.9), (0.65, 0.65, 2.8), wood_d)
        P.box((px, 2.4, 0.9), (0.65, 0.65, 2.8), wood_d)
    # Cozy Bait Shop shack behind left side of pier (-x, -y)
    P.box((-6.5, -7.8, 3.3), (8.2, 5.6, 6.2), wood_d)
    P.box((-6.5, -7.8, 6.8), (9.2, 6.8, 1.0), red_r)
    P.box((-6.5, -4.95, 3.2), (3.8, 0.25, 2.4), emit_mat("bs_win", "#d4ecff", 1.1))
    P.box((-6.5, -4.85, 4.7), (5.2, 0.35, 1.1), mat("bs_sign", "#1b4332", 0.55))
    # Red rowboat moored beside right side of pier
    P.box((7.5, -13.5, -0.05), (5.4, 2.2, 0.9), red_r)
    P.box((7.5, -13.5, 0.25), (4.6, 1.6, 0.5), wood)
    # Red bait bucket + fishing rod
    P.cone((3.5, -4.5, 0.3), 0.55, 0.65, 1.0, red_r, 12)
    P.box((4.4, -4.5, 2.2), (0.12, 0.12, 4.2), mat("bs_rod", "#2b2d42", 0.4))
    P.build()

    K.text("BAIT SHOP", (-6.5, -4.6, 4.75), 0.72, "#ffd447", rot=(math.radians(90), 0, math.radians(180)), extrude=0.05)
    K.place("park_bench", (3.2, -7.2, 0.3), yaw=0, occ=True)
    K.place("lamp", (-10.8, -3.2, 0.3), yaw=0, scale=0.9, occ=True)

    # Pine shoreline trees across the lake
    T = Batch("bs_trees")
    pine = mat("bs_pine", "#2f6b48", 0.85)
    trunk = mat("bs_trunk", "#6f4528", 0.9)
    for tx in range(-60, 65, 14):
        lowpoly_pine(T, tx + rng.uniform(-3, 3), -42 + rng.uniform(-5, 5), rng.uniform(1.6, 2.5), pine, trunk)
    T.build()
"""

for name, meta, code in (
    ("match_stage", MATCH_STAGE_JSON, MATCH_STAGE_PY),
    ("name_office", NAME_OFFICE_JSON, NAME_OFFICE_PY),
    ("bait_shop", BAIT_SHOP_JSON, BAIT_SHOP_PY),
):
    with open(os.path.join(SETLIB_DIR, f"{name}.json"), "w", encoding="utf8") as f:
        json.dump(meta, f, indent=2)
    with open(os.path.join(SETLIB_DIR, f"{name}.py"), "w", encoding="utf8") as f:
        f.write(code)
    print(f"Installed setlib/{name}.py + {name}.json")

pg_json = os.path.join(SETLIB_DIR, "playground.json")
if os.path.exists(pg_json):
    d = json.load(open(pg_json, encoding="utf8"))
    d["look"] = "day"
    json.dump(d, open(pg_json, "w", encoding="utf8"), indent=2)
    print("Patched playground.json look -> day")


"""Exact @tsumazi SHIRAHANA HIGH SCHOOL setlib + exact 3 uniform characters builder (staged for push)."""

SHIRAHANA_JSON = {
    "use": "Exact Shirahana High School cream-and-sage entrance with sakura trees, courtyard bench, flowers, clock, and pastel daylight",
    "look": "day",
    "surface": "concrete",
    "ambience": ["amb_park", 32],
    "stage": [-12, -4, 12, 6],
    "lanes": [[-40, -10, 40, -10]],
    "spots": [[-10, -6, 20], [10, -6, -20]],
}

SHIRAHANA_PY = r'''"""shirahana_school: exact @tsumazi Shirahana High School courtyard built with town-story-engine native builders."""
import math
import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, _noise_mat, lowpoly_pine


def _sakura_tree(B, x, y, s, p1, p2, p3, trunk, rng):
    """Lush layered pink cherry-blossom tree matching @tsumazi start_hd.png & f_05.png."""
    B.cone((x, y, 0.0), 0.72 * s, 0.48 * s, 5.2 * s, trunk, 7)
    # Angled main branches reaching inward to frame the shot
    for bx, by, bz, br in ((-1.8, 0.6, 5.4, 2.8), (1.9, -0.4, 5.8, 2.7), (0.2, 0.8, 6.9, 3.2), (-0.8, -0.8, 6.2, 2.5)):
        cx, cy, cz = x + bx * s, y + by * s, bz * s
        for k in range(5):
            ox = rng.uniform(-1.3, 1.3) * s
            oy = rng.uniform(-1.1, 1.1) * s
            oz = rng.uniform(-0.8, 1.2) * s
            r = rng.uniform(1.15, 2.1) * s
            col = rng.choice((p1, p2, p3))
            B.cone((cx + ox, cy + oy, cz + oz), r, r * 0.65, 1.15 * s, col, 8, rng.uniform(0, 1))
            B.cone((cx + ox, cy + oy, cz + oz + 1.1 * s), r * 0.68, r * 0.15, 0.85 * s, col, 8, rng.uniform(0, 1))


def build(rng, lk):
    # Warm cream/beige courtyard floor matching @tsumazi start_hd.png
    court_mat = _noise_mat("sh_court", "#f0e9dc", "#e2d9c8", scale=22.0, rough=0.80, speck="#cbbda6", bump=0.06)
    plane("sh_court", -600, -600, 600, 600, 0.0, court_mat)

    cream = _noise_mat("sh_cream", "#f4efe3", "#eae3d4", scale=18.0, rough=0.82, bump=0.04)
    sage = mat("sh_sage", "#5c7d63", 0.62)
    sage_l = mat("sh_sage_l", "#8aa88e", 0.60)
    trim = mat("sh_trim", "#faf8f4", 0.45)
    glass = mat("sh_glass", "#6fa2bf", 0.14, spec=0.85)
    glass_d = mat("sh_glass_d", "#48748f", 0.18, spec=0.75)
    dark = mat("sh_dark", "#242c29", 0.55)
    wood_b = _noise_mat("sh_bench_w", "#e5b87c", "#cfa063", scale=16.0, rough=0.58, bump=0.04)
    hedge = mat("sh_hedge", "#6ca156", 0.82)

    # Cream Japanese High School building positioned cleanly behind actors on -y
    SH = Batch("sh_building")
    SH.box((0, -20.5, 11.5), (42.0, 9.0, 23.0), cream)        # main facade body
    SH.box((0, -15.8, 10.6), (18.5, 0.4, 0.9), sage)          # mid-floor sage stripe
    SH.box((0, -13.2, 8.9), (19.0, 6.2, 0.7), cream)          # portico awning deck
    SH.box((0, -10.1, 9.1), (19.2, 0.6, 0.55), sage)          # portico front sage trim
    SH.box((0, -10.1, 9.55), (19.2, 0.65, 0.35), trim)        # white crown strip

    # 4 crisp white portico columns framing the entrance
    for cx in (-8.2, -2.9, 2.9, 8.2):
        SH.box((cx, -10.5, 4.4), (0.95, 0.95, 8.8), trim)
        SH.box((cx, -10.5, 0.25), (1.3, 1.3, 0.5), sage_l)

    # Recessed blue-tinted sliding entrance doors behind portico
    SH.box((0, -15.9, 3.3), (12.4, 0.25, 6.6), trim)
    for dx in (-4.4, -1.5, 1.5, 4.4):
        SH.box((dx, -15.72, 3.2), (2.4, 0.14, 5.8), glass)
    for mx in (-3.0, 0.0, 3.0):
        SH.box((mx, -15.65, 3.2), (0.28, 0.18, 6.2), trim)

    # Large 6-pane white-framed 2nd-floor window centered above signboard
    SH.box((0, -15.9, 14.3), (9.4, 0.3, 5.4), trim)
    SH.box((0, -15.72, 14.3), (8.6, 0.12, 4.6), mat("sh_win_up", "#c6deeb", 0.12, spec=0.9))
    for wx in (-1.45, 1.45):
        SH.box((wx, -15.62, 14.3), (0.22, 0.16, 4.8), trim)
    SH.box((0, -15.62, 14.3), (8.8, 0.16, 0.22), trim)

    # Round green-trimmed school clock above the 2nd-floor window
    SH.cone((0, -15.85, 20.3), 2.55, 2.55, 0.4, sage, 24)     # flat disc rotated below if needed
    SH.box((0, -15.85, 20.3), (4.6, 0.35, 4.6), sage)
    SH.box((0, -15.65, 20.3), (3.85, 0.2, 3.85), trim)
    SH.box((0, -15.52, 20.95), (0.2, 0.1, 1.4), dark)         # minute hand
    SH.box((0.55, -15.52, 20.3), (1.15, 0.1, 0.2), dark)      # hour hand

    # Sage signboard backing
    SH.box((0, -10.0, 8.1), (13.4, 0.35, 1.45), sage)
    SH.box((0, -9.92, 8.85), (13.7, 0.4, 0.15), trim)
    SH.box((0, -9.92, 7.35), (13.7, 0.4, 0.15), trim)

    # Low green hedges flanking courtyard background
    SH.box((-16.5, -10.5, 1.25), (10.0, 2.2, 2.5), hedge)
    SH.box((16.5, -10.5, 1.25), (10.0, 2.2, 2.5), hedge)
    SH.build()

    # Exact forward-facing white text on sage signboard (rot 90,0,180 faces +y camera!)
    K.text("SHIRAHANA HIGH SCHOOL", (0, -9.76, 8.1), 0.72, "#f8faf7",
           rot=(math.radians(90), 0, math.radians(180)), extrude=0.05)

    # Cute wooden bench with sage-green legs on left/right courtyard (matching f_05.png)
    BN = Batch("sh_benches")
    for bx in (-11.5, 11.5):
        BN.box((bx, -3.5, 1.15), (6.5, 1.9, 0.22), wood_b)
        BN.box((bx, -4.3, 2.05), (6.5, 0.22, 1.1), wood_b)
        for lx in (-2.6, 2.6):
            BN.box((bx + lx, -3.5, 0.56), (0.35, 1.6, 1.12), sage)
    BN.build()

    # Low foreground flower clumps (soft pastel white/yellow/lavender like f_05.png!)
    f_white = mat("sh_fw", "#fcfaf5", 0.65)
    f_yellow = mat("sh_fy", "#f5d76e", 0.65)
    f_lav = mat("sh_fl", "#c3a6e8", 0.65)
    f_leaf = mat("sh_leaf", "#4ea854", 0.78)
    FL = Batch("sh_flowers")
    for cx, cy in ((-8.5, 4.2), (8.5, 4.2), (-13.0, -5.5), (13.0, -5.5)):
        for _ in range(10):
            fx, fy = cx + rng.uniform(-2.0, 2.0), cy + rng.uniform(-0.8, 0.8)
            FL.cone((fx, fy, 0.0), 0.14, 0.08, 0.65, f_leaf, 5)
            FL.cone((fx, fy, 0.62), 0.30, 0.08, 0.24, rng.choice((f_white, f_yellow, f_lav)), 6)
    FL.build()

    # Lush pink cherry-blossom (sakura) trees framing left & right edges just like start_hd.png!
    p1 = mat("sh_sak1", "#f4a5be", 0.70)
    p2 = mat("sh_sak2", "#e884a4", 0.72)
    p3 = mat("sh_sak3", "#ffd0e0", 0.68)
    trunk = mat("sh_trunk", "#4a3832", 0.90)
    TK = Batch("sh_sakura_trees")
    _sakura_tree(TK, -11.5, -5.0, 1.25, p1, p2, p3, trunk, rng)
    _sakura_tree(TK, 11.5, -5.0, 1.25, p1, p2, p3, trunk, rng)
    _sakura_tree(TK, -18.0, -14.0, 1.45, p1, p2, p3, trunk, rng)
    _sakura_tree(TK, 18.0, -14.0, 1.45, p1, p2, p3, trunk, rng)
    TK.build()

    # Soft bright scattered fallen sakura petals on courtyard floor
    PT = Batch("sh_petals")
    for _ in range(38):
        PT.box((rng.uniform(-14, 14), rng.uniform(-8, 6), 0.02),
               (0.28, 0.18, 0.02), rng.choice((p1, p3)), rot=(0, 0, rng.uniform(0, 3.14)))
    PT.build()
'''

with open(os.path.join(SETLIB_DIR, "shirahana_school.json"), "w", encoding="utf8") as f:
    json.dump(SHIRAHANA_JSON, f, indent=2)
with open(os.path.join(SETLIB_DIR, "shirahana_school.py"), "w", encoding="utf8") as f:
    f.write(SHIRAHANA_PY)
print("Installed setlib/shirahana_school.py + shirahana_school.json")
