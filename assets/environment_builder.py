"""Bright, colorful Roblox-style 3D environments (Cozy Kitchen, School Hallway, Town Square Clock Tower)."""

from __future__ import annotations

import math
from pathlib import Path
import bpy
from mathutils import Euler

ASSETS_DIR = Path(__file__).resolve().parent
TEX_DIR = ASSETS_DIR / "textures"

from character_builder import create_uv_box, make_pbr_mat, make_tex_mat  # noqa: E402


def _box(name, loc, size, mat, parent, bevel=0.03, rot=(0, 0, 0), repeat=None):
    obj = create_uv_box(name, size, (0, 0, 0), mat, parent=parent, bevel=bevel, atlas_3x2=False)
    obj.location = loc
    obj.rotation_euler = rot
    return obj


def build_cozy_kitchen(offset=(0.0, 0.0, 0.0)) -> dict:
    """Cozy Roblox suburban kitchen centered at offset."""
    root = bpy.data.objects.new("KitchenRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = offset

    # Clean non-reflective matte Roblox materials (roughness >= 0.78, low specular)
    m_floor = make_tex_mat("KitchenFloor", TEX_DIR / "kitchen_tile.png", rough=0.80, repeat=(6.0, 6.0))
    m_wall = make_pbr_mat("KitchenWall", (0.96, 0.94, 0.88, 1.0), rough=0.88, specular=0.10, surface="brick")
    m_trim = make_pbr_mat("KitchenTrim", (0.48, 0.82, 0.76, 1.0), rough=0.82, specular=0.12, surface="wood")
    m_cab = make_pbr_mat("KitchenCab", (0.95, 0.96, 0.98, 1.0), rough=0.80, specular=0.12, surface="wood")
    m_wood = make_pbr_mat("KitchenWood", (0.64, 0.40, 0.20, 1.0), rough=0.82, specular=0.12, surface="wood")
    m_fridge = make_pbr_mat("KitchenFridge", (0.86, 0.90, 0.94, 1.0), rough=0.45, metallic=0.18, specular=0.22, surface="metal")
    m_silver = make_pbr_mat("KitchenSilver", (0.72, 0.75, 0.80, 1.0), rough=0.38, metallic=0.45, specular=0.28, surface="metal")
    m_stove = make_pbr_mat("KitchenStove", (0.20, 0.22, 0.26, 1.0), rough=0.55, metallic=0.22, specular=0.18, surface="metal")
    m_pot = make_pbr_mat("KitchenPotRed", (0.92, 0.24, 0.22, 1.0), rough=0.48, metallic=0.12, specular=0.20, surface="metal")
    m_sky_win = make_pbr_mat("KitchenSkyWin", (0.55, 0.85, 1.0, 1.0), rough=0.85, emit_strength=1.10, specular=0.05)
    m_clock = make_tex_mat("ClockFaceTex", TEX_DIR / "clock_face.png", rough=0.80)
    m_dark = make_pbr_mat("ClockHands", (0.10, 0.10, 0.14, 1.0), rough=0.62, metallic=0.25, specular=0.16, surface="metal")
    m_cereal = make_pbr_mat("CerealBox", (0.96, 0.68, 0.16, 1.0), rough=0.82, specular=0.12, surface="plastic")
    m_rug = make_pbr_mat("KitchenRugFabric", (0.88, 0.42, 0.34, 1.0), rough=0.92, specular=0.06, surface="fabric")

    # Floor & Walls (extended cleanly behind camera so edges never show)
    _box("K_Floor", (0, -2.0, -0.10), (13.0, 16.0, 0.20), m_floor, root, bevel=0.0)
    _box("K_WallBack", (0, 4.4, 2.8), (13.0, 0.35, 5.6), m_wall, root, bevel=0.0)
    _box("K_WallLeft", (-5.2, -2.0, 2.8), (0.35, 16.0, 5.6), m_wall, root, bevel=0.0)
    _box("K_WallRight", (5.2, -2.0, 2.8), (0.35, 16.0, 5.6), m_wall, root, bevel=0.0)
    _box("K_Ceiling", (0, -2.0, 5.6), (13.0, 16.0, 0.25), m_cab, root, bevel=0.0)
    # Pastel mint baseboard trim + cozy side shelf & wall picture
    _box("K_TrimBack", (0, 4.20, 0.14), (11.8, 0.08, 0.28), m_trim, root, bevel=0.01)
    _box("K_TrimLeft", (-5.0, -2.0, 0.14), (0.08, 15.6, 0.28), m_trim, root, bevel=0.01)
    _box("K_TrimRight", (5.0, -2.0, 0.14), (0.08, 15.6, 0.28), m_trim, root, bevel=0.01)
    _box("K_WallArt", (-5.0, 1.2, 2.4), (0.08, 1.4, 1.0), m_wood, root, bevel=0.02)
    _box("K_WallArtIn", (-4.95, 1.2, 2.4), (0.04, 1.15, 0.78), m_trim, root, bevel=0.0)

    # Sunny Kitchen Window on back-left
    _box("K_WinFrame", (-2.2, 4.20, 2.55), (2.2, 0.14, 1.7), m_cab, root, bevel=0.03)
    _box("K_WinGlass", (-2.2, 4.14, 2.55), (1.9, 0.06, 1.4), m_sky_win, root, bevel=0.0)
    _box("K_WinCrossV", (-2.2, 4.10, 2.55), (0.08, 0.08, 1.45), m_cab, root, bevel=0.01)
    _box("K_WinCrossH", (-2.2, 4.10, 2.55), (1.95, 0.08, 0.08), m_cab, root, bevel=0.01)

    # Counters & Cabinets along back wall
    _box("K_CounterBase", (0.8, 3.65, 0.55), (5.8, 1.15, 1.1), m_trim, root, bevel=0.03)
    _box("K_CounterTop", (0.8, 3.62, 1.15), (6.0, 1.24, 0.12), m_wood, root, bevel=0.02)
    # Upper cabinets
    _box("K_UpperCabR", (2.6, 3.85, 3.35), (2.2, 0.75, 1.15), m_cab, root, bevel=0.03)

    # Stove & Red Pot at x=+0.4
    _box("K_Stove", (0.4, 3.60, 0.62), (1.35, 1.26, 1.22), m_stove, root, bevel=0.03)
    _box("K_Pot", (0.4, 3.55, 1.42), (0.52, 0.52, 0.36), m_pot, root, bevel=0.04)
    # Sink faucet at x=+2.4
    _box("K_SinkBasin", (2.4, 3.58, 1.18), (0.95, 0.72, 0.10), m_silver, root, bevel=0.02)
    _box("K_Faucet", (2.4, 3.88, 1.46), (0.09, 0.12, 0.45), m_silver, root, bevel=0.01)

    # Refrigerator at x=-4.0, y=3.35
    _box("K_Fridge", (-4.0, 3.45, 1.38), (1.35, 1.25, 2.76), m_fridge, root, bevel=0.05)
    _box("K_FridgeH1", (-3.45, 2.78, 1.85), (0.08, 0.10, 0.68), m_silver, root, bevel=0.01)
    _box("K_FridgeH2", (-3.45, 2.78, 0.82), (0.08, 0.10, 0.55), m_silver, root, bevel=0.01)

    # Cozy Dining Table & Chairs in midground (x=+1.6, y=0.6)
    _box("K_TableTop", (1.6, 0.6, 1.05), (2.3, 1.5, 0.12), m_wood, root, bevel=0.03)
    for lx, ly in [(0.65, 0.0), (2.55, 0.0), (0.65, 1.2), (2.55, 1.2)]:
        _box(f"K_TableLeg_{lx}_{ly}", (lx, ly, 0.52), (0.14, 0.14, 1.04), m_wood, root, bevel=0.02)
    _box("K_Cereal", (1.35, 0.65, 1.30), (0.28, 0.14, 0.38), m_cereal, root, bevel=0.01, rot=(0, 0, 0.3))
    _box("K_Plate", (2.0, 0.45, 1.13), (0.36, 0.36, 0.05), m_cab, root, bevel=0.01)

    # Chairs
    for ci, (cx, cy, rotz) in enumerate([(1.6, -0.45, 0.0), (2.9, 0.6, -1.57)]):
        _box(f"K_ChairSeat_{ci}", (cx, cy, 0.62), (0.64, 0.62, 0.10), m_wood, root, bevel=0.02, rot=(0, 0, rotz))
        _box(f"K_ChairBack_{ci}", (cx - 0.25 * math.sin(rotz), cy - 0.25 * math.cos(rotz), 1.02), (0.64, 0.10, 0.80), m_wood, root, bevel=0.02, rot=(0, 0, rotz))

    # Animated Wall Clock on back wall (x=0.35, y=4.15, z=3.35)
    _box("K_WallClock", (0.35, 4.18, 3.35), (0.95, 0.10, 0.95), m_clock, root, bevel=0.02)
    k_hand_min = _box("K_ClockMin", (0.35, 4.10, 3.35), (0.05, 0.04, 0.34), m_dark, root, bevel=0.0)
    k_hand_hr = _box("K_ClockHr", (0.35, 4.09, 3.35), (0.06, 0.04, 0.24), m_dark, root, bevel=0.0)

    # Bright warm indoor area lights + sunny window rim key
    for li, (lx, ly, lz, en) in enumerate([
        (0.0, 0.5, 4.9, 105.0),
        (0.0, -2.5, 4.2, 70.0),
    ]):
        ld = bpy.data.lights.new(f"KitchenLight_{li}", type="AREA")
        ld.energy = en
        ld.size = 4.5
        ld.color = (1.0, 0.97, 0.92)
        lo = bpy.data.objects.new(f"KitchenLight_{li}", ld)
        bpy.context.collection.objects.link(lo)
        lo.parent = root
        lo.location = (lx, ly, lz)
    rim_k = bpy.data.lights.new("KitchenWindowRim", type="AREA")
    rim_k.energy = 65.0
    rim_k.size = 2.6
    rim_k.color = (0.76, 0.90, 1.0)
    rim_ko = bpy.data.objects.new("KitchenWindowRim", rim_k)
    bpy.context.collection.objects.link(rim_ko)
    rim_ko.parent = root
    rim_ko.location = (-2.2, 3.6, 2.55)
    _box("K_FloorRug", (0.2, 0.5, 0.012), (3.4, 2.5, 0.025), m_rug, root, bevel=0.01)

    return {"root": root, "clock_min": k_hand_min, "clock_hr": k_hand_hr}


def build_school_hallway(offset=(60.0, 0.0, 0.0)) -> dict:
    """Bright colorful Roblox school hallway with lockers, doors, bulletin board, and skylights."""
    root = bpy.data.objects.new("SchoolRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = offset

    m_floor = make_tex_mat("SchoolFloor", TEX_DIR / "school_tile.png", rough=0.80, repeat=(5.0, 11.0))
    m_wall = make_pbr_mat("SchoolWall", (0.94, 0.94, 0.90, 1.0), rough=0.88, specular=0.10)
    m_wainscot = make_pbr_mat("SchoolWainscot", (0.72, 0.82, 0.92, 1.0), rough=0.84, specular=0.10)
    m_locker_b = make_pbr_mat("LockerBlue", (0.20, 0.48, 0.88, 1.0), rough=0.76, metallic=0.05, specular=0.16)
    m_locker_c = make_pbr_mat("LockerCoral", (0.92, 0.36, 0.32, 1.0), rough=0.76, metallic=0.05, specular=0.16)
    m_silver = make_pbr_mat("SchoolSilver", (0.72, 0.75, 0.80, 1.0), rough=0.52, metallic=0.25, specular=0.25)
    m_door = make_pbr_mat("SchoolDoorWood", (0.62, 0.38, 0.20, 1.0), rough=0.82, specular=0.12)
    m_glass = make_pbr_mat("SchoolGlass", (0.65, 0.90, 1.0, 1.0), rough=0.80, emit_strength=0.55, specular=0.08)
    m_cork = make_pbr_mat("BulletinCork", (0.76, 0.56, 0.34, 1.0), rough=0.90, specular=0.08)
    m_note_y = make_pbr_mat("NoteYellow", (0.98, 0.88, 0.24, 1.0), rough=0.82, specular=0.10)
    m_note_p = make_pbr_mat("NotePink", (0.96, 0.52, 0.68, 1.0), rough=0.82, specular=0.10)
    m_ceil_glow = make_pbr_mat("SkylightGlow", (0.98, 0.99, 1.0, 1.0), emit_strength=1.35, specular=0.05)
    m_clock = make_tex_mat("SchoolClockTex", TEX_DIR / "clock_face.png", rough=0.80)
    m_dark = make_pbr_mat("SchoolClockHand", (0.10, 0.10, 0.14, 1.0), rough=0.82, specular=0.10)

    # Hallway floor, ceiling, walls
    _box("S_Floor", (0, 0, -0.10), (7.6, 22.0, 0.20), m_floor, root, bevel=0.0)
    _box("S_WallL", (-3.6, 0, 2.7), (0.35, 22.0, 5.4), m_wall, root, bevel=0.0)
    _box("S_WallR", (3.6, 0, 2.7), (0.35, 22.0, 5.4), m_wall, root, bevel=0.0)
    _box("S_WainL", (-3.40, 0, 0.65), (0.08, 21.8, 1.3), m_wainscot, root, bevel=0.0)
    _box("S_WainR", (3.40, 0, 0.65), (0.08, 21.8, 1.3), m_wainscot, root, bevel=0.0)
    _box("S_WallBack", (0, 10.6, 2.7), (7.6, 0.35, 5.4), m_wall, root, bevel=0.0)
    _box("S_Ceiling", (0, 0, 5.4), (7.6, 22.0, 0.25), m_wall, root, bevel=0.0)

    # Double exit doors at back + glass window looking out
    _box("S_ExitDoorL", (-0.85, 10.35, 1.35), (1.55, 0.16, 2.7), m_door, root, bevel=0.03)
    _box("S_ExitDoorR", (0.85, 10.35, 1.35), (1.55, 0.16, 2.7), m_door, root, bevel=0.03)
    _box("S_ExitWinL", (-0.85, 10.25, 1.95), (0.75, 0.08, 0.85), m_glass, root, bevel=0.01)
    _box("S_ExitWinR", (0.85, 10.25, 1.95), (0.75, 0.08, 0.85), m_glass, root, bevel=0.01)

    # Rows of bright blue & coral lockers along both sides
    for side, lx, h_sign in [("L", -3.05, 1.0), ("R", 3.05, -1.0)]:
        for i in range(9):
            ly = -6.0 + i * 1.45
            # Leave gap on right wall at i=4 for bulletin board & classroom door
            if side == "R" and i in (3, 4, 5):
                continue
            lm = m_locker_b if (i % 2 == 0) else m_locker_c
            _box(f"S_Lock_{side}_{i}", (lx, ly, 1.25), (0.68, 1.34, 2.50), lm, root, bevel=0.025)
            _box(f"S_LockHandle_{side}_{i}", (lx + h_sign * 0.36, ly + 0.38, 1.35), (0.06, 0.08, 0.24), m_silver, root, bevel=0.01)
            _box(f"S_LockVent_{side}_{i}", (lx + h_sign * 0.35, ly, 2.15), (0.04, 0.55, 0.18), m_dark, root, bevel=0.0)

    # Cork Bulletin Board & Classroom Door on Right Wall
    _box("S_BoardFrame", (3.35, 0.0, 2.05), (0.12, 2.4, 1.45), m_door, root, bevel=0.02)
    _box("S_BoardCork", (3.28, 0.0, 2.05), (0.06, 2.15, 1.20), m_cork, root, bevel=0.0)
    _box("S_Note1", (3.24, -0.55, 2.25), (0.04, 0.45, 0.45), m_note_y, root, bevel=0.0)
    _box("S_Note2", (3.24, 0.40, 1.95), (0.04, 0.52, 0.40), m_note_p, root, bevel=0.0)
    _box("S_ClassDoor", (3.32, 2.4, 1.35), (0.18, 1.35, 2.7), m_door, root, bevel=0.03)

    # Wall clock above exit doors
    _box("S_Clock", (0, 10.32, 3.75), (0.95, 0.10, 0.95), m_clock, root, bevel=0.02)

    # Overhead bright skylight panels + lights
    for yi in [-4.5, 0.0, 4.5, 8.5]:
        _box(f"S_Sky_{yi}", (0, yi, 5.22), (2.2, 2.0, 0.08), m_ceil_glow, root, bevel=0.01)
        ld = bpy.data.lights.new(f"SchoolLight_{yi}", type="AREA")
        ld.energy = 85.0
        ld.size = 3.5
        ld.color = (0.96, 0.98, 1.0)
        lo = bpy.data.objects.new(f"SchoolLight_{yi}", ld)
        bpy.context.collection.objects.link(lo)
        lo.parent = root
        lo.location = (0, yi, 4.95)

    return {"root": root}


def build_town_square(offset=(120.0, 0.0, 0.0)) -> dict:
    """Bright colorful Roblox Town Square with central Clock Tower, pastel houses, fenced lawns, trees, and clouds."""
    root = bpy.data.objects.new("TownSquareRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = offset

    m_grass = make_tex_mat("TownGrass", TEX_DIR / "grass_studs.png", rough=0.88, repeat=(22.0, 22.0))
    m_cobble = make_tex_mat("TownCobble", TEX_DIR / "cobblestone.png", rough=0.84, repeat=(7.0, 7.0))
    m_road = make_pbr_mat("TownRoadAsphalt", (0.20, 0.22, 0.26, 1.0), rough=0.88, specular=0.10, surface="stone")
    m_sidewalk = make_pbr_mat("TownSidewalkCurb", (0.74, 0.74, 0.76, 1.0), rough=0.86, specular=0.08, surface="stone")
    m_stripe = make_pbr_mat("RoadStripe", (0.96, 0.96, 0.98, 1.0), rough=0.80, specular=0.12, surface="stone")
    m_stone = make_pbr_mat("TownStone", (0.64, 0.64, 0.62, 1.0), rough=0.84, specular=0.10, surface="stone")
    m_water = make_pbr_mat("FountainWater", (0.18, 0.80, 0.98, 1.0), rough=0.35, emit_strength=0.22, specular=0.24)
    m_wood = make_pbr_mat("TownWood", (0.48, 0.28, 0.14, 1.0), rough=0.82, specular=0.10, surface="wood")
    m_leaf = make_pbr_mat("TownLeaf", (0.20, 0.68, 0.26, 1.0), rough=0.84, specular=0.10)
    m_cloud = make_pbr_mat("TownCloud", (0.98, 0.99, 1.0, 1.0), rough=0.92, emit_strength=0.18, specular=0.05)
    m_fence = make_pbr_mat("WhiteFence", (0.95, 0.96, 0.98, 1.0), rough=0.82, specular=0.10)
    m_clock = make_tex_mat("TowerClockTex", TEX_DIR / "clock_face.png", rough=0.78)
    m_gold = make_pbr_mat("TowerGold", (0.86, 0.64, 0.14, 1.0), rough=0.55, metallic=0.25, specular=0.22)
    m_slate = make_pbr_mat("TowerRoofSlate", (0.18, 0.26, 0.48, 1.0), rough=0.82, specular=0.10)
    m_brick = make_pbr_mat("TowerBrick", (0.92, 0.88, 0.80, 1.0), rough=0.84, specular=0.10)
    m_dark = make_pbr_mat("TowerHands", (0.08, 0.09, 0.12, 1.0), rough=0.80, specular=0.10)
    m_win = make_pbr_mat("TownWinGlow", (0.65, 0.90, 1.0, 1.0), rough=0.75, emit_strength=0.40, specular=0.10)
    m_pole = make_pbr_mat("LampPole", (0.16, 0.18, 0.22, 1.0), rough=0.75, metallic=0.15, specular=0.14)
    m_lamp = make_pbr_mat("LampGlow", (1.0, 0.92, 0.62, 1.0), emit_strength=1.35, specular=0.05)

    # Ground: Studded Grass + Cobblestone Plaza + Weathered Sidewalk Curbs + Asphalt Road & Crosswalk
    _box("T_Grass", (0, 0, -0.50), (90.0, 90.0, 1.0), m_grass, root, bevel=0.0)
    _box("T_Plaza", (0, 1.0, -0.02), (22.0, 22.0, 0.12), m_cobble, root, bevel=0.02)
    _box("T_CurbFront", (0, -9.85, 0.04), (24.0, 0.55, 0.16), m_sidewalk, root, bevel=0.02)
    _box("T_Road", (0, -12.5, 0.0), (80.0, 5.2, 0.12), m_road, root, bevel=0.0)
    for ci in range(-4, 5):
        _box(f"T_Dash_{ci}", (ci * 6.0, -12.5, 0.07), (2.8, 0.28, 0.03), m_stripe, root, bevel=0.0)
    for cw in range(-2, 3):
        _box(f"T_Crosswalk_{cw}", (cw * 1.1, -12.5, 0.075), (0.65, 4.2, 0.03), m_stripe, root, bevel=0.0)

    # Central Clock Tower at (0, 9.2, 0) + Balcony Stage
    _box("T_Stage", (0, 5.4, 0.25), (7.6, 4.2, 0.50), m_stone, root, bevel=0.04)
    _box("T_TowerBase", (0, 9.5, 2.8), (5.2, 4.4, 5.6), m_brick, root, bevel=0.06)
    _box("T_TowerMid", (0, 9.5, 7.6), (4.0, 3.8, 4.2), m_brick, root, bevel=0.05)
    _box("T_TowerRoof", (0, 9.5, 10.6), (4.6, 4.4, 1.8), m_slate, root, bevel=0.08)
    _box("T_TowerSpire", (0, 9.5, 12.2), (0.35, 0.35, 1.6), m_gold, root, bevel=0.03)
    # Clock Face & Animated 3D Hands
    _box("T_ClockFrame", (0, 7.52, 7.8), (2.6, 0.16, 2.6), m_gold, root, bevel=0.04)
    _box("T_ClockFace", (0, 7.45, 7.8), (2.25, 0.10, 2.25), m_clock, root, bevel=0.01)
    t_hand_min = _box("T_ClockMin", (0, 7.36, 7.8), (0.10, 0.06, 0.85), m_dark, root, bevel=0.01)
    t_hand_hr = _box("T_ClockHr", (0, 7.34, 7.8), (0.14, 0.06, 0.58), m_dark, root, bevel=0.01)

    # Stone Fountain at (-5.8, -2.5)
    _box("T_FountRim", (-5.8, -2.5, 0.35), (3.4, 3.4, 0.7), m_stone, root, bevel=0.05)
    _box("T_FountWater", (-5.8, -2.5, 0.56), (2.9, 2.9, 0.35), m_water, root, bevel=0.02)
    _box("T_FountCol", (-5.8, -2.5, 1.15), (0.75, 0.75, 1.4), m_stone, root, bevel=0.04)

    # Pastel Suburban Houses & Shops with Fenced Lawns (framing Town Square cleanly in 9:16)
    houses = [
        ("HousePink", (-10.2, 7.0), (5.8, 5.4, 5.6), (0.98, 0.72, 0.78, 1.0), (0.88, 0.32, 0.44, 1.0)),
        ("HouseYellow", (10.2, 7.0), (5.8, 5.4, 5.8), (0.98, 0.86, 0.44, 1.0), (0.90, 0.48, 0.18, 1.0)),
        ("HouseMint", (-10.6, -2.5), (5.6, 5.2, 5.0), (0.58, 0.90, 0.78, 1.0), (0.24, 0.66, 0.54, 1.0)),
        ("HouseBlue", (10.6, -2.5), (5.6, 5.2, 5.2), (0.62, 0.82, 0.98, 1.0), (0.24, 0.48, 0.82, 1.0)),
    ]
    for hname, (hx, hy), (hw, hd, hh), wcol, rcol in houses:
        wm = make_pbr_mat(f"WallBrick_{hname}", wcol, rough=0.80, surface="brick")
        rm = make_pbr_mat(f"RoofWood_{hname}", rcol, rough=0.72, surface="wood")
        _box(hname, (hx, hy, hh * 0.5), (hw, hd, hh), wm, root, bevel=0.06)
        _box(f"{hname}_Roof", (hx, hy, hh + 0.45), (hw + 0.7, hd + 0.7, 0.9), rm, root, bevel=0.08)
        for wx in (-hw * 0.26, hw * 0.26):
            _box(f"{hname}_Win_{wx:.1f}", (hx + wx, hy - hd * 0.5 - 0.04, hh * 0.58), (1.1, 0.12, 1.15), m_win, root, bevel=0.02)
        # White picket fence along front lawn
        fx_sign = 1.0 if hx < 0 else -1.0
        _box(f"{hname}_Fence", (hx + fx_sign * (hw * 0.5 + 1.2), hy, 0.45), (0.14, hd + 1.4, 0.9), m_fence, root, bevel=0.01)

    # Park Benches & Streetlights
    for bi, (bx, by) in enumerate([(5.6, -2.5), (5.6, 1.5)]):
        _box(f"T_BenchSeat_{bi}", (bx, by, 0.52), (1.0, 2.2, 0.14), m_wood, root, bevel=0.02)
        _box(f"T_BenchBack_{bi}", (bx + 0.42, by, 0.88), (0.14, 2.2, 0.65), m_wood, root, bevel=0.02)

    for si, (sx, sy) in enumerate([(-8.8, -8.5), (8.8, -8.5), (-8.8, 3.5), (8.8, 3.5)]):
        _box(f"T_LampPost_{si}", (sx, sy, 1.9), (0.20, 0.20, 3.8), m_pole, root, bevel=0.02)
        _box(f"T_LampHead_{si}", (sx, sy, 3.95), (0.55, 0.55, 0.55), m_lamp, root, bevel=0.05)
        pl = bpy.data.lights.new(f"TownLampLight_{si}", type="POINT")
        pl.energy = 60.0
        pl.color = (1.0, 0.88, 0.62)
        pl.shadow_soft_size = 0.45
        plo = bpy.data.objects.new(f"TownLampLight_{si}", pl)
        bpy.context.collection.objects.link(plo)
        plo.parent = root
        plo.location = (sx, sy, 3.55)

    # Blocky Leafy Trees
    for ti, (tx, ty) in enumerate([(-8.5, -2.5), (8.5, -2.5), (-9.2, 8.8), (9.2, 8.8), (-18, 0), (18, 0)]):
        _box(f"T_Trunk_{ti}", (tx, ty, 1.15), (0.65, 0.65, 2.3), m_wood, root, bevel=0.03)
        _box(f"T_LeafA_{ti}", (tx, ty, 3.0), (2.4, 2.4, 2.1), m_leaf, root, bevel=0.08)
        _box(f"T_LeafB_{ti}", (tx, ty, 4.1), (1.6, 1.6, 1.2), m_leaf, root, bevel=0.06)

    # Cute Blocky Parked Car on Street
    m_car = make_pbr_mat("CarCoral", (0.94, 0.30, 0.28, 1.0), rough=0.25, metallic=0.2)
    m_tire = make_pbr_mat("CarTire", (0.12, 0.13, 0.15, 1.0), rough=0.75)
    _box("T_CarBody", (-9.0, -12.0, 0.65), (3.4, 1.8, 0.85), m_car, root, bevel=0.06)
    _box("T_CarCab", (-9.2, -12.0, 1.32), (1.9, 1.65, 0.68), m_car, root, bevel=0.06)
    for wx in (-10.1, -7.9):
        for wy in (-12.9, -11.1):
            _box(f"T_Wheel_{wx}_{wy}", (wx, wy, 0.35), (0.65, 0.24, 0.65), m_tire, root, bevel=0.04)

    # Puffy White Roblox Sky Clouds
    for ci, (cx, cy, cz) in enumerate([(-12, 20, 14), (10, 24, 16), (-2, 28, 15), (18, 16, 13.5)]):
        _box(f"T_CloudA_{ci}", (cx, cy, cz), (5.2, 2.8, 1.3), m_cloud, root, bevel=0.16)
        _box(f"T_CloudB_{ci}", (cx + 1.6, cy, cz + 0.75), (3.0, 2.1, 1.0), m_cloud, root, bevel=0.14)

    return {"root": root, "clock_min": t_hand_min, "clock_hr": t_hand_hr}
