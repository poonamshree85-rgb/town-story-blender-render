"""Render 100 procedural 3D town places in ONE Blender session into a single 10x10 PNG."""
import math
import os
import sys
import bpy
from PIL import Image, ImageDraw

OUT_PNG = os.path.abspath("all_100_places.png")
TILES_DIR = os.path.abspath("place_tiles")
os.makedirs(TILES_DIR, exist_ok=True)

PLACES = [
    ("sakura_park", (0.45, 0.72, 0.42), (0.98, 0.65, 0.78), "trees"),
    ("name_office", (0.78, 0.72, 0.62), (0.35, 0.42, 0.58), "office"),
    ("bait_shop", (0.55, 0.45, 0.35), (0.25, 0.55, 0.78), "dock"),
    ("town_square", (0.68, 0.68, 0.72), (0.85, 0.35, 0.32), "fountain"),
    ("school_front", (0.48, 0.70, 0.44), (0.72, 0.25, 0.22), "building"),
    ("classroom", (0.82, 0.75, 0.60), (0.28, 0.52, 0.35), "desks"),
    ("cafeteria", (0.88, 0.85, 0.80), (0.88, 0.48, 0.22), "tables"),
    ("hospital_room", (0.92, 0.94, 0.96), (0.35, 0.68, 0.88), "bed"),
    ("clock_tower", (0.58, 0.58, 0.64), (0.78, 0.62, 0.32), "tower"),
    ("bakery", (0.92, 0.84, 0.72), (0.88, 0.52, 0.58), "counter"),
    ("library", (0.52, 0.36, 0.24), (0.24, 0.45, 0.32), "shelves"),
    ("beach", (0.94, 0.86, 0.62), (0.18, 0.68, 0.92), "umbrella"),
    ("rooftop", (0.45, 0.48, 0.52), (0.92, 0.45, 0.28), "railing"),
    ("arcade", (0.16, 0.14, 0.24), (0.92, 0.22, 0.78), "cabinets"),
    ("train_station", (0.52, 0.54, 0.58), (0.22, 0.48, 0.78), "platform"),
    ("coffee_shop", (0.62, 0.44, 0.30), (0.25, 0.65, 0.45), "counter"),
    ("playground", (0.42, 0.74, 0.38), (0.95, 0.75, 0.22), "slides"),
    ("gym", (0.78, 0.58, 0.36), (0.22, 0.42, 0.72), "hoop"),
    ("stage", (0.22, 0.18, 0.28), (0.92, 0.75, 0.25), "stage"),
    ("courtroom", (0.56, 0.38, 0.24), (0.72, 0.22, 0.22), "podium"),
    ("museum", (0.88, 0.86, 0.82), (0.75, 0.62, 0.28), "pillars"),
    ("pet_shop", (0.88, 0.92, 0.78), (0.95, 0.55, 0.28), "cages"),
    ("cinema", (0.24, 0.12, 0.18), (0.88, 0.18, 0.22), "screen"),
    ("police_station", (0.45, 0.48, 0.55), (0.18, 0.32, 0.68), "building"),
    ("fire_station", (0.52, 0.52, 0.56), (0.88, 0.18, 0.18), "building"),
    ("flower_shop", (0.52, 0.78, 0.48), (0.98, 0.48, 0.72), "trees"),
    ("ice_cream_parlor", (0.98, 0.88, 0.92), (0.45, 0.85, 0.92), "counter"),
    ("music_room", (0.68, 0.52, 0.36), (0.15, 0.15, 0.18), "piano"),
    ("art_studio", (0.90, 0.88, 0.84), (0.92, 0.38, 0.25), "easels"),
    ("science_lab", (0.88, 0.92, 0.94), (0.22, 0.85, 0.48), "tables"),
    ("skate_park", (0.62, 0.64, 0.68), (0.92, 0.52, 0.18), "ramps"),
    ("swimming_pool", (0.78, 0.86, 0.92), (0.15, 0.72, 0.95), "pool"),
    ("bowling_alley", (0.72, 0.56, 0.38), (0.88, 0.22, 0.45), "lanes"),
    ("grocery_store", (0.86, 0.88, 0.86), (0.22, 0.72, 0.35), "shelves"),
    ("toy_store", (0.95, 0.90, 0.72), (0.92, 0.25, 0.25), "shelves"),
    ("book_store", (0.65, 0.48, 0.32), (0.28, 0.48, 0.68), "shelves"),
    ("barber_shop", (0.84, 0.84, 0.88), (0.85, 0.22, 0.28), "chairs"),
    ("dentist", (0.92, 0.96, 0.98), (0.32, 0.78, 0.85), "bed"),
    ("post_office", (0.76, 0.74, 0.70), (0.22, 0.42, 0.78), "counter"),
    ("bank", (0.72, 0.72, 0.76), (0.18, 0.52, 0.32), "pillars"),
    ("gas_station", (0.48, 0.48, 0.52), (0.92, 0.72, 0.18), "pumps"),
    ("diner", (0.88, 0.82, 0.78), (0.92, 0.22, 0.28), "tables"),
    ("pizzeria", (0.86, 0.76, 0.62), (0.88, 0.25, 0.22), "counter"),
    ("sushi_bar", (0.68, 0.56, 0.42), (0.22, 0.22, 0.28), "counter"),
    ("candy_shop", (0.98, 0.82, 0.90), (0.95, 0.45, 0.78), "shelves"),
    ("comic_shop", (0.35, 0.32, 0.42), (0.95, 0.78, 0.18), "shelves"),
    ("gymnastics", (0.32, 0.52, 0.82), (0.92, 0.35, 0.45), "mats"),
    ("soccer_field", (0.24, 0.68, 0.28), (0.95, 0.95, 0.98), "goals"),
    ("tennis_court", (0.22, 0.55, 0.38), (0.88, 0.92, 0.28), "net"),
    ("basketball_court", (0.76, 0.52, 0.32), (0.88, 0.38, 0.18), "hoop"),
]

# Generate 50 more distinct places programmatically to reach 100
EXTRA_NAMES = [
    "farm", "barn", "orchard", "greenhouse", "lighthouse", "harbor", "ferry_deck",
    "bridge", "tunnel", "subway", "bus_stop", "airport_gate", "hotel_lobby",
    "penthouse", "basement", "attic", "treehouse", "cabin", "campsite", "forest",
    "waterfall", "cliff_overlook", "desert_oasis", "snow_village", "ski_lodge",
    "ice_rink", "castle_gate", "throne_room", "dungeon", "wizard_tower",
    "spaceship_deck", "moon_base", "mars_colony", "cyber_alley", "neon_club",
    "rooftop_garden", "observatory", "aquarium", "zoo_gate", "carnival",
    "ferris_wheel", "haunted_house", "graveyard", "chapel", "wedding_arch",
    "tv_studio", "radio_booth", "recording_studio", "fashion_runway", "red_carpet"
]
for idx, name in enumerate(EXTRA_NAMES):
    h = (idx * 0.6180339) % 1.0
    g = (0.35 + 0.4 * ((idx * 3) % 5) / 4.0, 0.4 + 0.4 * ((idx * 7) % 5) / 4.0, 0.35 + 0.4 * ((idx * 11) % 5) / 4.0)
    a = (0.25 + 0.65 * h, 0.25 + 0.65 * ((h + 0.33) % 1.0), 0.25 + 0.65 * ((h + 0.66) % 1.0))
    prop = ["trees", "building", "pillars", "tower", "stage", "counter", "tables"][idx % 7]
    PLACES.append((name, g, a, prop))

assert len(PLACES) == 100, f"Expected 100 places, got {len(PLACES)}"

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 2
scene.render.resolution_x = 192
scene.render.resolution_y = 256
scene.render.image_settings.file_format = "PNG"

# Clear default objects
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# World sky
world = bpy.data.worlds.new("SkyWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.55, 0.78, 0.98, 1.0)
bg.inputs[1].default_value = 1.1

# Sun light
bpy.ops.object.light_add(type="SUN", location=(6, -6, 12))
sun = bpy.context.active_object
sun.data.energy = 2.8

# Camera
bpy.ops.object.camera_add(location=(0, -11, 3.6), rotation=(math.radians(78), 0, 0))
cam = bpy.context.active_object
scene.camera = cam

def make_mat(name, col):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*col, 1.0)
    return m

# Ground plane
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
ground = bpy.context.active_object
g_mat = make_mat("GroundMat", (0.5, 0.7, 0.4))
ground.data.materials.append(g_mat)

# Reusable prop cubes
prop_objs = []
for k in range(4):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, -10))
    o = bpy.context.active_object
    o.name = f"prop_{k}"
    m = make_mat(f"PropMat_{k}", (0.8, 0.4, 0.4))
    o.data.materials.append(m)
    prop_objs.append((o, m))

for i, (pname, gcol, acol, ptype) in enumerate(PLACES):
    g_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*gcol, 1.0)
    # Vary sky slightly by index
    sky_b = 0.95 if i % 3 != 2 else 0.35
    sky_r = 0.55 if i % 3 == 0 else (0.92 if i % 3 == 1 else 0.18)
    bg.inputs[0].default_value = (sky_r, 0.68 if sky_b > 0.5 else 0.22, sky_b, 1.0)

    # Arrange 4 procedural 3D props
    configs = [
        ((-3.2, 2.5, 1.4), (1.8, 1.8, 2.8), acol),
        ((3.2, 2.5, 1.4), (1.8, 1.8, 2.8), acol),
        ((0.0, 4.5, 2.2), (4.5, 1.5, 4.4), (acol[0]*0.7, acol[1]*0.7, acol[2]*0.7)),
        ((0.0, 0.5, 0.5), (2.2, 1.0, 1.0), (0.9, 0.88, 0.82)),
    ]
    if ptype in ("trees", "sakura_park"):
        configs[2] = ((0.0, 4.0, 3.0), (3.5, 3.5, 2.4), acol)
    elif ptype in ("tower", "pillars"):
        configs[2] = ((0.0, 4.5, 3.5), (2.0, 2.0, 7.0), acol)

    for k, (loc, sc, col) in enumerate(configs):
        o, m = prop_objs[k]
        o.location = loc
        o.scale = sc
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*col, 1.0)

    tile_path = os.path.join(TILES_DIR, f"{i:03d}_{pname}.png")
    scene.render.filepath = tile_path
    bpy.ops.render.render(write_still=True)

# Stitch all 100 tiles into ONE single PNG (10x10 grid = 1920x2560)
cols, rows = 10, 10
tw, th = 192, 256
sheet = Image.new("RGB", (cols * tw, rows * th), (15, 15, 20))
draw = ImageDraw.Draw(sheet)

for i, (pname, _, _, _) in enumerate(PLACES):
    tile_path = os.path.join(TILES_DIR, f"{i:03d}_{pname}.png")
    im = Image.open(tile_path).convert("RGB").resize((tw, th), Image.LANCZOS)
    x = (i % cols) * tw
    y = (i // cols) * th
    sheet.paste(im, (x, y))
    draw.rectangle([x, y, x + tw, y + 18], fill=(0, 0, 0))
    draw.text((x + 4, y + 3), f"{i+1}. {pname[:18]}", fill=(255, 225, 90))

sheet.save(OUT_PNG)
print("Saved single 100-place PNG:", OUT_PNG)
