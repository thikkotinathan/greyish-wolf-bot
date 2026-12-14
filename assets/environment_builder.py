"""Dense, colorful simple-shape Roblox 3D environments (Town Square, Cozy Kitchen, School Hallway)."""

from __future__ import annotations

import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Euler, Vector

ASSETS_DIR = Path(__file__).resolve().parent
TEX_DIR = ASSETS_DIR / "textures"

try:
    from assets.asset_sourcer import import_library_blend_model  # noqa: E402
    from assets.character_builder import add_primitive_part, create_uv_box, make_library_pbr_mat, make_pbr_mat, make_tex_mat  # noqa: E402
    from assets.bread_dudes_assets import (  # noqa: E402
        PALETTE as BD_PALETTE,
        build_blue_mailbox,
        build_bread_house,
        build_cobblestone_street,
        build_faceted_tree,
        build_iron_streetlamp,
        build_orange_park_bench,
        build_stone_planter,
        build_trash_bin,
        build_wooden_crate,
        make_game_plastic_mat,
        scatter_grass_lawn,
    )
except ImportError:
    from asset_sourcer import import_library_blend_model  # noqa: E402
    from character_builder import add_primitive_part, create_uv_box, make_library_pbr_mat, make_pbr_mat, make_tex_mat  # noqa: E402
    from bread_dudes_assets import (  # noqa: E402
        PALETTE as BD_PALETTE,
        build_blue_mailbox,
        build_bread_house,
        build_cobblestone_street,
        build_faceted_tree,
        build_iron_streetlamp,
        build_orange_park_bench,
        build_stone_planter,
        build_trash_bin,
        build_wooden_crate,
        make_game_plastic_mat,
        scatter_grass_lawn,
    )


def _box(name, loc, size, mat, parent, bevel=0.03, rot=(0.0, 0.0, 0.0)):
    obj = create_uv_box(name, size, (0.0, 0.0, 0.0), mat, parent=parent, bevel=bevel, atlas_3x2=False)
    obj.location = loc
    obj.rotation_euler = rot
    return obj


def _part(name, kind, loc, scale, mat, parent, rot=(0.0, 0.0, 0.0), bevel=0.0, smooth=True):
    return add_primitive_part(name, kind, loc, scale, rot, mat, parent=parent, bevel=bevel, smooth=smooth)


def _create_pitched_roof_prism(
    name: str,
    width: float,
    depth: float,
    height: float,
    loc: tuple[float, float, float],
    mat: bpy.types.Material,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    """Create a classic storybook pitched gable roof prism (ridge running left-right along X)."""
    hw, hd = width * 0.5, depth * 0.5
    bm = bmesh.new()
    v_fl = bm.verts.new((-hw, -hd, 0.0))
    v_fr = bm.verts.new((hw, -hd, 0.0))
    v_bl = bm.verts.new((-hw, hd, 0.0))
    v_br = bm.verts.new((hw, hd, 0.0))
    v_rl = bm.verts.new((-hw, 0.0, height))
    v_rr = bm.verts.new((hw, 0.0, height))

    faces = [
        (v_fl, v_fr, v_rr, v_rl),  # Front slope
        (v_br, v_bl, v_rl, v_rr),  # Back slope
        (v_bl, v_fl, v_rl),        # Left gable
        (v_fr, v_br, v_rr),        # Right gable
        (v_fl, v_bl, v_br, v_fr),  # Bottom soffit
    ]
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for vs in faces:
        f = bm.faces.new(vs)
        for idx_l, loop in enumerate(f.loops):
            loop[uv_layer].uv = ((idx_l % 2) * 0.9 + 0.05, (idx_l // 2) * 0.9 + 0.05)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj.parent = parent
    obj.location = loc
    return obj


def _create_star_prism(
    name: str,
    outer_r: float,
    inner_r: float,
    depth: float,
    loc: tuple[float, float, float],
    rot: tuple[float, float, float],
    mat: bpy.types.Material,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    """Create a crisp 5-point geometric star mesh in local XZ plane extruded along Y."""
    bm = bmesh.new()
    hy = depth * 0.5
    front_v = []
    back_v = []
    for i in range(10):
        ang = math.pi * 0.5 + i * (math.pi / 5.0)
        r = outer_r if (i % 2 == 0) else inner_r
        px = r * math.cos(ang)
        pz = r * math.sin(ang)
        front_v.append(bm.verts.new((px, -hy, pz)))
        back_v.append(bm.verts.new((px, hy, pz)))
    c_f = bm.verts.new((0.0, -hy, 0.0))
    c_b = bm.verts.new((0.0, hy, 0.0))

    for i in range(10):
        ni = (i + 1) % 10
        bm.faces.new((c_f, front_v[i], front_v[ni]))
        bm.faces.new((c_b, back_v[ni], back_v[i]))
        bm.faces.new((front_v[i], back_v[i], back_v[ni], front_v[ni]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj.parent = parent
    obj.location = loc
    obj.rotation_euler = rot
    return obj


def _bezier_tube(
    name: str,
    points: list[tuple[float, float, float]],
    radius: float,
    mat: bpy.types.Material,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    curve = bpy.data.curves.new(name + "_Curve", type="CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 4
    curve.resolution_u = 18
    spline = curve.splines.new(type="BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for i, pt in enumerate(points):
        bp = spline.bezier_points[i]
        bp.co = pt
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj.parent = parent
    return obj


# ---------------------------------------------------------------------------
# REUSABLE fU74k0avjJY-INSPIRED SIMPLE-SHAPE ARCHITECTURE & SCENERY HELPERS
# ---------------------------------------------------------------------------

def build_lush_tree(
    name: str,
    parent: bpy.types.Object,
    loc: tuple[float, float, float],
    scale: float = 1.0,
    blossom: bool = False,
    with_planter: bool = True,
    variant: str | None = None,
):
    """Bread Dudes 3-variety faceted low-poly tree builder (oak / cypress / bonsai)."""
    del blossom
    variants = ("oak", "cypress", "bonsai")
    chosen = variant if variant in variants else variants[sum(ord(ch) for ch in name) % len(variants)]
    return build_faceted_tree(name, parent, loc, variant=chosen, scale=scale, with_planter=with_planter)


def build_flower_planter(
    name: str,
    parent: bpy.types.Object,
    loc: tuple[float, float, float],
    radius: float = 1.0,
    shape: str = "round",
):
    return build_stone_planter(name, parent, loc, shape=shape, radius=radius, add_flowers=True)


def _pick_bread_house_hex(wall_rgba: tuple[float, float, float, float], name: str) -> str:
    """Map legacy pastel wall colors cleanly into vibrant Bread Dudes wall hexes."""
    palette = ["#FF5A52", "#38C97E", "#FFD026", "#2EC4E6", "#F26B21", "#FF856B"]
    r, g, b = wall_rgba[0], wall_rgba[1], wall_rgba[2]
    if r > 0.85 and g > 0.72 and b < 0.60:
        return "#FFD026"
    if g > r and g >= b:
        return "#38C97E"
    if b > r and b > g * 0.95:
        return "#2EC4E6"
    if r > g + 0.15:
        return "#FF5A52"
    return palette[sum(ord(ch) for ch in name) % len(palette)]


def build_pitched_house(
    name: str,
    parent: bpy.types.Object,
    loc: tuple[float, float, float],
    size: tuple[float, float, float],
    wall_rgba: tuple[float, float, float, float],
    roof_rgba: tuple[float, float, float, float],
    shutter_rgba: tuple[float, float, float, float],
    yaw: float = 0.0,
    with_awning: bool = False,
    with_porch: bool = True,
    plaque_num: int | None = None,
):
    """Modular Bread Dudes 2-story town house with arrayed roof tiles, cobalt shutters & flower boxes."""
    del roof_rgba, shutter_rgba, with_awning
    wall_hex = _pick_bread_house_hex(wall_rgba, name)
    idx = sum(ord(ch) for ch in name)
    door_style = "porch" if (with_porch and idx % 3 == 0) else ("arch" if idx % 2 else "balcony")
    return build_bread_house(
        name=name,
        parent=parent,
        loc=loc,
        wall_hex=wall_hex,
        size=size,
        door_style=door_style,
        yaw=yaw,
        plaque_num=plaque_num,
    )


def build_market_stall(name: str, parent: bpy.types.Object, loc: tuple[float, float, float], yaw: float = 0.0):
    """Striped awning village stall stocked with fruit/crates (directly matching fU74k0avjJY plaza!)."""
    s_root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(s_root)
    s_root.parent = parent
    s_root.location = loc
    s_root.rotation_euler = (0.0, 0.0, yaw)

    m_wood = make_pbr_mat("StallWood", (0.52, 0.30, 0.16, 1.0), rough=0.82, surface="wood")
    m_red = make_pbr_mat("AwningRed", (0.86, 0.22, 0.22, 1.0), rough=0.80, surface="fabric")
    m_wht = make_pbr_mat("HouseTrimWhite", (0.96, 0.96, 0.95, 1.0), rough=0.78, surface="fabric")
    m_apple = make_pbr_mat("FruitRed", (0.92, 0.18, 0.18, 1.0), rough=0.65, surface="plastic")
    m_lemon = make_pbr_mat("FruitYellow", (0.96, 0.84, 0.18, 1.0), rough=0.65, surface="plastic")
    m_lime = make_pbr_mat("FruitGreen", (0.30, 0.82, 0.26, 1.0), rough=0.65, surface="plastic")

    _box(f"{name}_Counter", (0, 0, 0.52), (2.5, 1.15, 1.04), m_wood, s_root, bevel=0.03)
    for px in (-1.12, 1.12):
        for py in (-0.48, 0.48):
            _box(f"{name}_Post_{px:.1f}_{py:.1f}", (px, py, 1.35), (0.12, 0.12, 2.7), m_wood, s_root, bevel=0.01)
    for si in range(6):
        sx = -1.05 + si * 0.42
        _box(f"{name}_Canopy_{si}", (sx, -0.05, 2.65), (0.43, 1.55, 0.12), m_red if (si % 2 == 0) else m_wht, s_root, bevel=0.01, rot=(0.24, 0, 0))
    for fi, fm in enumerate((m_apple, m_lime, m_lemon)):
        fx = -0.75 + fi * 0.75
        for kx, ky in ((-0.12, -0.10), (0.12, -0.10), (0.0, 0.12), (0.0, 0.0)):
            kz = 1.24 if (kx == 0 and ky == 0) else 1.10
            _part(f"{name}_Fr_{fi}_{kx:.1f}_{ky:.1f}", "sphere", (fx + kx, ky, kz), (0.24, 0.24, 0.22), fm, s_root)


def build_bunting_string(
    name: str,
    parent: bpy.types.Object,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    sag: float = 0.65,
    count: int = 11,
):
    """Colorful triangular festival bunting banner draped overhead between buildings & lampposts."""
    m_cord = make_game_plastic_mat("BuntingCord", BD_PALETTE["white"], rough=0.45)
    palette = [
        make_game_plastic_mat("FlagCoral", BD_PALETTE["coral"], rough=0.42),
        make_game_plastic_mat("FlagYellow", BD_PALETTE["yellow"], rough=0.42),
        make_game_plastic_mat("FlagCobalt", BD_PALETTE["cobalt"], rough=0.42),
        make_game_plastic_mat("FlagMint", BD_PALETTE["mint"], rough=0.42),
        make_game_plastic_mat("FlagWhite", BD_PALETTE["white"], rough=0.42),
    ]
    v0, v1 = Vector(p0), Vector(p1)
    mid = v0.lerp(v1, 0.5) - Vector((0.0, 0.0, sag))
    _bezier_tube(f"{name}_Rope", [tuple(v0), tuple(mid), tuple(v1)], 0.022, m_cord, parent)

    yaw = math.atan2(v1.y - v0.y, v1.x - v0.x)
    for fi in range(count):
        t = (fi + 0.8) / float(count + 0.6)
        mt = 1.0 - t
        pos = v0 * (mt * mt) + mid * (2.0 * mt * t) + v1 * (t * t)
        _part(
            f"{name}_Flag_{fi}",
            "cone",
            (pos.x, pos.y, pos.z - 0.16),
            (0.24, 0.05, 0.34),
            palette[fi % len(palette)],
            parent,
            rot=(math.pi, 0.0, yaw),
            smooth=False,
        )


def build_star_fountain(name: str, parent: bpy.types.Object, loc: tuple[float, float, float]):
    """Multi-tier fU74k0avjJY Wishing Star Fountain: golden star rim, turquoise spiral jets, orbital rings & star."""
    f_root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(f_root)
    f_root.parent = parent
    f_root.location = loc

    m_stone = make_pbr_mat("FountainMarble", (0.86, 0.87, 0.90, 1.0), rough=0.74, surface="stone")
    m_trim = make_pbr_mat("FountainTrim", (0.76, 0.78, 0.83, 1.0), rough=0.78, surface="stone")
    m_water = make_pbr_mat("FountainGlowWater", (0.14, 0.72, 0.90, 1.0), rough=0.25, emit_strength=0.40, specular=0.22)
    m_gold = make_pbr_mat("FountainGold", (0.94, 0.74, 0.14, 1.0), rough=0.36, metallic=0.45, specular=0.28, surface="metal")
    m_star_glow = make_pbr_mat("WishStarGlow", (1.0, 0.92, 0.36, 1.0), rough=0.24, emit_strength=0.85)

    # Tiered round pedestal + outer basin rim + glowing pool water + perimeter stars
    _part(f"{name}_Step1", "cyl", (0, 0, 0.08), (5.2, 5.2, 0.16), m_trim, f_root)
    _part(f"{name}_Step2", "cyl", (0, 0, 0.22), (4.6, 4.6, 0.16), m_stone, f_root)
    _part(f"{name}_BasinWall", "cyl", (0, 0, 0.56), (4.2, 4.2, 0.60), m_stone, f_root)
    _part(f"{name}_Pool", "cyl", (0, 0, 0.80), (3.85, 3.85, 0.16), m_water, f_root)
    _part(f"{name}_Pillar", "cyl", (0, 0, 1.55), (0.85, 0.85, 1.75), m_stone, f_root)
    _part(f"{name}_BowlLow", "cone", (0, 0, 2.38), (2.55, 2.55, 0.72), m_stone, f_root, rot=(math.pi, 0, 0))
    _part(f"{name}_BowlWater", "cyl", (0, 0, 2.74), (2.25, 2.25, 0.08), m_water, f_root)

    for si in range(8):
        ang = -math.pi * 0.5 + (si / 8.0) * math.pi * 2.0
        sx = math.cos(ang) * 2.13
        sy = math.sin(ang) * 2.13
        _create_star_prism(f"{name}_RimStar_{si}", 0.18, 0.08, 0.06, (sx, sy, 0.58), (0, 0, ang + math.pi * 0.5), m_gold, f_root)

    # Helical turquoise water ribbons spiralling around central column
    for hi, phase in enumerate((0.0, math.pi)):
        pts = []
        for k in range(18):
            t = k / 17.0
            a = phase + t * math.pi * 4.2
            rad = 1.45 - 0.65 * t
            pts.append((rad * math.cos(a), rad * math.sin(a), 0.88 + t * 1.85))
        _bezier_tube(f"{name}_Helix_{hi}", pts, 0.065, m_water, f_root)

    # Golden orbital gyroscope rings & glowing hero Wishing Star above upper bowl
    _part(f"{name}_OrbitA", "torus", (0, 0, 3.72), (1.75, 1.75, 0.60), m_gold, f_root, rot=(math.radians(65), math.radians(24), 0.2))
    _part(f"{name}_OrbitB", "torus", (0, 0, 3.72), (1.58, 1.58, 0.56), m_gold, f_root, rot=(math.radians(-58), math.radians(32), -0.3))
    _create_star_prism(f"{name}_HeroStar", 0.58, 0.26, 0.16, (0, 0, 3.72), (0, 0, 0), m_star_glow, f_root)

    # Warm soft starlight glow emitted from the fountain star
    fl = bpy.data.lights.new(f"{name}_StarGlowLight", type="POINT")
    fl.energy = 45.0
    fl.color = (1.0, 0.94, 0.62)
    fl.use_shadow = False
    flo = bpy.data.objects.new(f"{name}_StarGlowLight", fl)
    bpy.context.collection.objects.link(flo)
    flo.parent = f_root
    flo.location = (0, -0.5, 3.75)


def build_stage_star_pads(name: str, parent: bpy.types.Object, pad1: tuple[float, float], pad2: tuple[float, float]):
    """Classic fU74k0avjJY royal-blue circular pads with golden-yellow trim & central star mark."""
    m_blue = make_pbr_mat("PadRoyalBlue", (0.14, 0.34, 0.78, 1.0), rough=0.72, surface="plastic")
    m_gold = make_pbr_mat("PadSunYellow", (0.98, 0.82, 0.14, 1.0), rough=0.68, emit_strength=0.10)

    v1, v2 = Vector((pad1[0], pad1[1], 0.015)), Vector((pad2[0], pad2[1], 0.015))
    mid = v1.lerp(v2, 0.5)
    dist = (v2 - v1).length
    yaw = math.atan2(v2.y - v1.y, v2.x - v1.x)
    _box(f"{name}_Bridge", (mid.x, mid.y, 0.014), (dist, 0.32, 0.025), m_gold, parent, bevel=0.0, rot=(0, 0, yaw))

    for pi, (px, py, is_star) in enumerate([(pad1[0], pad1[1], True), (pad2[0], pad2[1], False)]):
        _part(f"{name}_Rim_{pi}", "cyl", (px, py, 0.016), (2.25, 2.25, 0.03), m_gold, parent)
        _part(f"{name}_Disc_{pi}", "cyl", (px, py, 0.024), (2.02, 2.02, 0.024), m_blue, parent)
        if is_star:
            _create_star_prism(f"{name}_Star_{pi}", 0.78, 0.34, 0.03, (px, py, 0.032), (math.pi * 0.5, 0, 0), m_gold, parent)
        else:
            _part(f"{name}_Ring_{pi}", "cyl", (px, py, 0.030), (1.28, 1.28, 0.016), m_gold, parent)
            _part(f"{name}_Inner_{pi}", "cyl", (px, py, 0.034), (1.02, 1.02, 0.018), m_blue, parent)


def build_dense_village_perimeter(
    root: bpy.types.Object,
    prefix: str,
    dark_night: bool = False,
):
    """Wrap 360-degree Bread Dudes town houses, 3-variety faceted trees, lamps, orange benches & props."""
    m_fence = make_game_plastic_mat(f"{prefix}_WhiteFence", BD_PALETTE["white"], rough=0.44)
    m_hill = make_game_plastic_mat(
        f"{prefix}_RollingHill",
        BD_PALETTE["lime_grass"] if not dark_night else BD_PALETTE["tree_c"],
        rough=0.48,
    )
    m_cloud = make_game_plastic_mat(f"{prefix}_SkyCloud", BD_PALETTE["white"], rough=0.48, emit_strength=0.12)

    houses = [
        ("V_Cream", (-7.2, 11.4, 0.0), (6.6, 5.4, 6.8), BD_PALETTE["coral"], None, None, -0.28, False, 4),
        ("V_Mint", (-1.5, 16.5, 0.0), (7.2, 5.8, 6.8), BD_PALETTE["mint"], None, None, 0.0, True, 3),
        ("V_Rose", (8.6, 11.8, 0.0), (6.4, 5.4, 6.4), BD_PALETTE["yellow"], None, None, 0.34, False, 2),
        ("V_Butter", (12.8, 9.2, 0.0), (6.6, 5.6, 6.6), BD_PALETTE["sky_teal"], None, None, 1.15, True, 12),
        ("V_Sky", (-13.0, 7.6, 0.0), (6.6, 5.6, 6.4), BD_PALETTE["mint"], None, None, -1.18, False, 7),
        ("V_Coral", (-13.5, -1.8, 0.0), (6.4, 5.6, 6.0), BD_PALETTE["coral"], None, None, -1.52, True, 1),
        ("V_Gold", (13.4, -1.4, 0.0), (6.4, 5.6, 6.2), BD_PALETTE["yellow"], None, None, 1.54, False, 4),
        ("V_Sage", (-11.6, -12.5, 0.0), (6.4, 5.4, 6.0), BD_PALETTE["mint"], None, None, -2.45, False, None),
        ("V_Lav", (11.6, -12.5, 0.0), (6.4, 5.4, 6.0), BD_PALETTE["sky_teal"], None, None, 2.45, False, None),
        ("V_NorthW", (-18.5, 15.5, 0.0), (7.6, 5.8, 7.6), BD_PALETTE["coral"], None, None, -0.45, False, None),
        ("V_NorthE", (17.5, 15.5, 0.0), (7.6, 5.8, 7.6), BD_PALETTE["yellow"], None, None, 0.45, False, None),
    ]
    for hname, hloc, hsize, wc, rc, sc, hyaw, haw, hplaque in houses:
        build_pitched_house(
            f"{prefix}_{hname}", root, hloc, hsize, wc, rc or wc, sc or wc,
            yaw=hyaw, with_awning=haw, with_porch=True, plaque_num=hplaque,
        )

    # Market stall on left plaza + colorful overhead street bunting banners
    build_market_stall(f"{prefix}_MarketStall", root, (-7.4, 4.4, 0.0), yaw=0.52)
    build_bunting_string(f"{prefix}_BuntA", root, (-9.2, 2.2, 4.35), (8.6, 4.8, 4.35), sag=0.65, count=12)
    build_bunting_string(f"{prefix}_BuntB", root, (-7.8, 7.6, 4.45), (9.2, 1.2, 4.45), sag=0.70, count=12)
    build_bunting_string(f"{prefix}_BuntC", root, (-9.0, 9.8, 4.55), (8.6, 10.6, 4.55), sag=0.60, count=11)

    # All 3 faceted Bread Dudes tree varieties cycling around perimeter + round/rect stone flower planters
    trees = [
        (-10.8, 6.2, 1.08, "oak"),
        (10.2, 4.4, 1.12, "cypress"),
        (-9.6, -5.6, 1.02, "bonsai"),
        (9.6, -5.4, 1.05, "oak"),
        (2.8, 11.4, 1.15, "cypress"),
        (-3.6, 12.6, 1.05, "bonsai"),
        (16.2, 4.2, 1.20, "oak"),
        (-16.2, 4.2, 1.20, "cypress"),
    ]
    for ti, (tx, ty, tsc, tvar) in enumerate(trees):
        build_lush_tree(f"{prefix}_Tree_{ti}", root, (tx, ty, 0.0), scale=tsc, variant=tvar, with_planter=True)

    for pi, (px, py) in enumerate([(-6.4, -4.6), (6.4, -4.6), (-5.8, 1.2), (5.8, 1.8)]):
        build_flower_planter(
            f"{prefix}_Planter_{pi}",
            root,
            (px, py, 0.0),
            radius=0.90,
            shape=("round" if pi % 2 == 0 else "rect"),
        )

    # Terracotta-orange park benches, black iron streetlamps, blue mailboxes, crates & trash bins
    for bi, (bx, by, brot) in enumerate([(-6.8, -0.8, 1.57), (6.8, -1.0, -1.57), (4.6, 8.6, 2.4)]):
        build_orange_park_bench(f"{prefix}_Bench_{bi}", root, (bx, by, 0.0), yaw=brot)

    for si, (sx, sy) in enumerate([(-8.2, -7.8), (8.2, -7.8), (-8.2, 2.4), (8.2, 2.4), (-6.8, 9.5), (6.8, 9.5)]):
        build_iron_streetlamp(f"{prefix}_Lamp_{si}", root, (sx, sy, 0.0), scale=1.0, dark_night=dark_night)

    build_blue_mailbox(f"{prefix}_MailboxL", root, (-7.8, -6.2, 0.0), yaw=0.35)
    build_wooden_crate(f"{prefix}_CrateR", root, (7.8, -6.0, 0.0), scale=0.92, yaw=-0.22)
    build_trash_bin(f"{prefix}_BinR", root, (6.8, -6.4, 0.0), yaw=0.15)

    for fi, fx in enumerate((-11.0, -5.5, 5.5, 11.0)):
        _box(f"{prefix}_FenceF_{fi}", (fx, -9.8, 0.42), (3.8, 0.14, 0.84), m_fence, root, bevel=0.02)

    for hi, ang in enumerate([i * (math.pi / 6.0) for i in range(12)]):
        hr = 34.0 + (hi % 2) * 5.0
        _part(f"{prefix}_Hill_{hi}", "cube", (hr * math.cos(ang), hr * math.sin(ang), -1.8), (18.0, 14.0, 7.5), m_hill, root, bevel=1.8, smooth=False)

    for ci, (cx, cy, cz) in enumerate([(-14, 24, 15.5), (8, 28, 17.0), (-2, 32, 16.5), (20, 18, 14.5), (-22, 12, 15.0)]):
        _part(f"{prefix}_CloudA_{ci}", "cube", (cx, cy, cz), (6.2, 3.0, 1.8), m_cloud, root, bevel=0.35, smooth=False)
        _part(f"{prefix}_CloudB_{ci}", "cube", (cx + 1.6, cy, cz + 0.9), (3.8, 2.4, 1.4), m_cloud, root, bevel=0.28, smooth=False)


def build_cozy_kitchen(offset=(0.0, 0.0, 0.0)) -> dict:
    """Rich multi-layered Roblox home kitchen/dining interior with wainscoting, open acting stage & furniture zone."""
    root = bpy.data.objects.new("KitchenRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = offset

    m_floor = make_tex_mat("KitchenFloor", TEX_DIR / "kitchen_tile.png", rough=0.74, repeat=(7.0, 7.0))
    m_wall = make_pbr_mat("KitchenWall", (0.58, 0.76, 0.70, 1.0), rough=0.88, specular=0.08, surface="plaster")
    m_wain = make_pbr_mat("KitchenWainscot", (0.34, 0.21, 0.13, 1.0), rough=0.80, specular=0.14, surface="wood")
    m_trim = make_pbr_mat("KitchenTrim", (0.92, 0.92, 0.90, 1.0), rough=0.78, specular=0.12, surface="wood")
    m_cab = make_pbr_mat("KitchenCab", (0.95, 0.96, 0.98, 1.0), rough=0.78, specular=0.12, surface="wood")
    m_ceil = make_pbr_mat("KitchenCeiling", (0.95, 0.96, 0.96, 1.0), rough=0.90, specular=0.05, surface="plaster")
    m_wood = make_pbr_mat("KitchenWood", (0.58, 0.35, 0.18, 1.0), rough=0.78, specular=0.14, surface="wood")
    m_fridge = make_pbr_mat("KitchenFridge", (0.84, 0.88, 0.92, 1.0), rough=0.42, metallic=0.22, specular=0.24, surface="metal")
    m_silver = make_pbr_mat("KitchenSilver", (0.72, 0.75, 0.80, 1.0), rough=0.38, metallic=0.45, specular=0.28, surface="metal")
    m_stove = make_pbr_mat("KitchenStove", (0.18, 0.20, 0.24, 1.0), rough=0.52, metallic=0.26, specular=0.20, surface="metal")
    m_pot = make_pbr_mat("KitchenPotRed", (0.88, 0.22, 0.20, 1.0), rough=0.48, metallic=0.12, specular=0.20, surface="metal")
    m_sky_win = make_pbr_mat("KitchenSkyWin", (0.52, 0.82, 0.98, 1.0), rough=0.78, emit_strength=0.62, specular=0.08)
    m_clock = make_tex_mat("ClockFaceTex", TEX_DIR / "clock_face.png", rough=0.80)
    m_dark = make_pbr_mat("ClockHands", (0.10, 0.10, 0.14, 1.0), rough=0.62, metallic=0.25, specular=0.16, surface="metal")
    m_cereal = make_pbr_mat("CerealBox", (0.94, 0.64, 0.16, 1.0), rough=0.80, specular=0.12, surface="plastic")
    m_rug = make_pbr_mat("KitchenRugFabric", (0.82, 0.36, 0.30, 1.0), rough=0.92, specular=0.06, surface="fabric")
    m_leaf = make_pbr_mat("KitchenPlantLeaf", (0.20, 0.66, 0.26, 1.0), rough=0.84, surface="plastic")
    m_gold = make_pbr_mat("KitchenLampShade", (0.98, 0.82, 0.40, 1.0), rough=0.68, emit_strength=0.42)

    # Full enclosed walls, checkered tile floor, wood wainscoting & ceiling beams
    _box("K_Floor", (0, -2.0, -0.10), (14.0, 18.0, 0.20), m_floor, root, bevel=0.0)
    _box("K_WallBack", (0, 4.4, 2.8), (14.0, 0.35, 5.6), m_wall, root, bevel=0.0)
    _box("K_WallLeft", (-5.2, -2.0, 2.8), (0.35, 18.0, 5.6), m_wall, root, bevel=0.0)
    _box("K_WallRight", (5.2, -2.0, 2.8), (0.35, 18.0, 5.6), m_wall, root, bevel=0.0)
    _box("K_WallBehindCam", (0, -10.5, 2.8), (14.0, 0.35, 5.6), m_wall, root, bevel=0.0)
    _box("K_Ceiling", (0, -2.0, 5.6), (14.0, 18.0, 0.25), m_ceil, root, bevel=0.0)
    for bx in (-2.6, 2.6):
        _box(f"K_Beam_{bx:.1f}", (bx, -1.5, 5.38), (0.28, 16.0, 0.22), m_wood, root, bevel=0.02)

    # Architectural dark-wood wainscoting + white dado rail (gz6d8E_o0CY tactile depth!)
    _box("K_WainBack", (0, 4.20, 0.62), (10.4, 0.08, 1.24), m_wain, root, bevel=0.01)
    _box("K_WainLeft", (-5.0, -2.0, 0.62), (0.08, 17.6, 1.24), m_wain, root, bevel=0.01)
    _box("K_WainRight", (5.0, -2.0, 0.62), (0.08, 17.6, 1.24), m_wain, root, bevel=0.01)
    _box("K_TrimBack", (0, 4.18, 1.26), (10.4, 0.11, 0.10), m_trim, root, bevel=0.01)
    _box("K_TrimLeft", (-4.98, -2.0, 1.26), (0.11, 17.6, 0.10), m_trim, root, bevel=0.01)
    _box("K_TrimRight", (4.98, -2.0, 1.26), (0.11, 17.6, 0.10), m_trim, root, bevel=0.01)

    # Sunny Kitchen Window + curtains + outer tree tops visible in glass
    _box("K_WinFrame", (-2.2, 4.20, 2.55), (2.3, 0.16, 1.75), m_cab, root, bevel=0.03)
    _box("K_WinGlass", (-2.2, 4.14, 2.55), (2.0, 0.06, 1.45), m_sky_win, root, bevel=0.0)
    _part("K_OutTreePeek", "sphere", (-2.2, 4.10, 2.15), (1.1, 0.10, 0.65), m_leaf, root)
    _box("K_WinCrossV", (-2.2, 4.08, 2.55), (0.08, 0.08, 1.48), m_cab, root, bevel=0.01)
    _box("K_WinCrossH", (-2.2, 4.08, 2.55), (2.02, 0.08, 0.08), m_cab, root, bevel=0.01)
    _box("K_CurtainL", (-3.45, 4.05, 2.55), (0.38, 0.14, 1.95), m_rug, root, bevel=0.02)
    _box("K_CurtainR", (-0.95, 4.05, 2.55), (0.38, 0.14, 1.95), m_rug, root, bevel=0.02)

    # Side walls dressed with bookshelf, art frame, hallway door & cozy acting-zone rug
    _box("K_WallArt", (-5.0, 1.2, 2.5), (0.08, 1.45, 1.05), m_wood, root, bevel=0.02)
    _box("K_WallArtIn", (-4.95, 1.2, 2.5), (0.04, 1.20, 0.80), m_trim, root, bevel=0.0)
    _box("K_SideShelf", (-4.65, -2.4, 1.05), (0.65, 1.85, 2.10), m_wood, root, bevel=0.03)
    for bi, (by, bm) in enumerate([(-2.8, m_pot), (-2.4, m_trim), (-2.0, m_cereal)]):
        _box(f"K_Book_{bi}", (-4.55, by, 1.45), (0.28, 0.18, 0.42), bm, root, bevel=0.01)
    _box("K_HallDoor", (4.96, 1.8, 1.35), (0.18, 1.35, 2.7), m_wood, root, bevel=0.03)
    _box("K_HallDoorTrim", (5.00, 1.8, 1.35), (0.10, 1.55, 2.85), m_cab, root, bevel=0.02)

    # Back Counters, cabinets, extractor hood, toaster, stove & sink
    _box("K_CounterBase", (0.8, 3.65, 0.55), (5.8, 1.15, 1.1), m_wain, root, bevel=0.03)
    _box("K_CounterTop", (0.8, 3.62, 1.15), (6.0, 1.24, 0.12), m_wood, root, bevel=0.02)
    _box("K_UpperCabR", (2.6, 3.85, 3.35), (2.2, 0.75, 1.15), m_cab, root, bevel=0.03)
    _box("K_Stove", (0.4, 3.60, 0.62), (1.35, 1.26, 1.22), m_stove, root, bevel=0.03)
    _box("K_RangeHood", (0.4, 3.72, 3.25), (1.40, 0.90, 0.65), m_silver, root, bevel=0.04)
    _box("K_Pot", (0.4, 3.55, 1.42), (0.52, 0.52, 0.36), m_pot, root, bevel=0.04)
    _box("K_Toaster", (-0.85, 3.55, 1.38), (0.40, 0.28, 0.34), m_silver, root, bevel=0.03)
    _box("K_SinkBasin", (2.4, 3.58, 1.18), (0.95, 0.72, 0.10), m_silver, root, bevel=0.02)
    _box("K_Faucet", (2.4, 3.88, 1.46), (0.09, 0.12, 0.45), m_silver, root, bevel=0.01)

    _box("K_Fridge", (-4.0, 3.45, 1.38), (1.35, 1.25, 2.76), m_fridge, root, bevel=0.05)
    _box("K_FridgeH1", (-3.45, 2.78, 1.85), (0.08, 0.10, 0.68), m_silver, root, bevel=0.01)
    _box("K_FridgeH2", (-3.45, 2.78, 0.82), (0.08, 0.10, 0.55), m_silver, root, bevel=0.01)

    # Cozy corner plant
    _part("K_PlantPot", "cyl", (4.15, 3.6, 0.32), (0.58, 0.58, 0.64), m_pot, root)
    _part("K_PlantTop", "sphere", (4.15, 3.6, 0.92), (0.76, 0.76, 0.74), m_leaf, root)

    # Full Human-Scale Right-Bay Dining Table (height=0.78m, width>=1.90m, depth>=0.93m) & 4 Grounded Chairs!
    tbl_imp = import_library_blend_model("wooden_table", "K_DiningTable", target_dims=(0.0, 0.0, 0.78), location=(2.35, 0.75, 0.0), parent=root)
    if tbl_imp is None:
        _box("K_TableTop", (2.35, 0.75, 0.75), (1.92, 1.04, 0.06), m_wood, root, bevel=0.025)
        for lx, ly in [(1.52, 0.34), (3.18, 0.34), (1.52, 1.16), (3.18, 1.16)]:
            _box(f"K_TableLeg_{lx}_{ly}", (lx, ly, 0.36), (0.11, 0.11, 0.72), m_wood, root, bevel=0.015)
    # Visible toast breakfast plate, butter, cereal box & coffee mug flush on table top (z=0.78)
    _box("K_Cereal", (2.05, 0.92, 0.96), (0.26, 0.14, 0.36), m_cereal, root, bevel=0.01, rot=(0, 0, 0.3))
    _part("K_Plate", "cyl", (2.52, 0.62, 0.80), (0.38, 0.38, 0.035), m_cab, root)
    _box("K_ToastSlice", (2.52, 0.62, 0.835), (0.20, 0.20, 0.04), m_cereal, root, bevel=0.01)
    _part("K_PendantCord", "cyl", (2.35, 0.75, 4.75), (0.04, 0.04, 1.6), m_dark, root)
    _part("K_PendantShade", "cone", (2.35, 0.75, 3.92), (0.85, 0.85, 0.42), m_gold, root)

    # 4 Grounded Dining Chairs (seat_h=0.45m, back_h=0.90m, clean aisles)
    chair_spots = [(2.35, 0.04, 0.0), (2.35, 1.46, math.pi), (1.22, 0.75, -math.pi * 0.5), (3.48, 0.75, math.pi * 0.5)]
    for ci, (cx, cy, rotz) in enumerate(chair_spots):
        ch_imp = import_library_blend_model("wooden_chair", f"K_Chair_{ci}", target_dims=(0.0, 0.0, 0.90), location=(cx, cy, 0.0), rot_z=rotz, parent=root)
        if ch_imp is None:
            _box(f"K_ChairSeat_{ci}", (cx, cy, 0.43), (0.50, 0.48, 0.06), m_wood, root, bevel=0.02, rot=(0, 0, rotz))
            _box(f"K_ChairBack_{ci}", (cx - 0.21 * math.sin(rotz), cy - 0.21 * math.cos(rotz), 0.68), (0.50, 0.07, 0.46), m_wood, root, bevel=0.02, rot=(0, 0, rotz))
            for chx in (-0.20, 0.20):
                for chy in (-0.19, 0.19):
                    wx = cx + chx * math.cos(rotz) - chy * math.sin(rotz)
                    wy = cy + chx * math.sin(rotz) + chy * math.cos(rotz)
                    _box(f"K_ChairLeg_{ci}_{chx}_{chy}", (wx, wy, 0.20), (0.06, 0.06, 0.40), m_wood, root, bevel=0.01)

    _box("K_WallClock", (0.35, 4.18, 3.35), (0.95, 0.10, 0.95), m_clock, root, bevel=0.02)
    k_hand_min = _box("K_ClockMin", (0.35, 4.10, 3.35), (0.05, 0.04, 0.34), m_dark, root, bevel=0.0)
    k_hand_hr = _box("K_ClockHr", (0.35, 4.09, 3.35), (0.06, 0.04, 0.24), m_dark, root, bevel=0.0)

    for li, (lx, ly, lz, en) in enumerate([(0.0, 0.5, 4.9, 82.0), (0.0, -3.5, 4.3, 44.0)]):
        ld = bpy.data.lights.new(f"KitchenLight_{li}", type="AREA")
        ld.energy = en
        ld.size = 4.2
        ld.color = (1.0, 0.96, 0.90)
        if li > 0:
            ld.use_shadow = False
        lo = bpy.data.objects.new(f"KitchenLight_{li}", ld)
        bpy.context.collection.objects.link(lo)
        lo.parent = root
        lo.location = (lx, ly, lz)
    rim_k = bpy.data.lights.new("KitchenWindowRim", type="AREA")
    rim_k.energy = 45.0
    rim_k.size = 2.6
    rim_k.color = (0.78, 0.91, 1.0)
    rim_k.use_shadow = False
    rim_ko = bpy.data.objects.new("KitchenWindowRim", rim_k)
    bpy.context.collection.objects.link(rim_ko)
    rim_ko.parent = root
    rim_ko.location = (-2.2, 3.6, 2.55)
    _box("K_FloorRug", (-0.45, 0.25, 0.012), (2.9, 2.2, 0.025), m_rug, root, bevel=0.01)

    return {"root": root, "clock_min": k_hand_min, "clock_hr": k_hand_hr}


def build_school_hallway(offset=(60.0, 0.0, 0.0)) -> dict:
    """Rich tactile Roblox school hallway matching gz6d8E_o0CY: warm cream/sage walls, dark walnut wainscot & non-blown lights."""
    root = bpy.data.objects.new("SchoolRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = offset

    m_floor = make_tex_mat("SchoolFloor", TEX_DIR / "school_tile.png", rough=0.66, repeat=(5.0, 11.0))
    m_wall = make_pbr_mat("SchoolWall", (0.78, 0.80, 0.74, 1.0), rough=0.88, specular=0.08, surface="plaster")
    m_ceiling = make_pbr_mat("SchoolCeiling", (0.93, 0.94, 0.96, 1.0), rough=0.90, specular=0.06, surface="plaster")
    m_wainscot = make_pbr_mat("SchoolWainscot", (0.34, 0.21, 0.13, 1.0), rough=0.80, specular=0.14, surface="wood")
    m_dado = make_pbr_mat("SchoolDadoTrim", (0.90, 0.90, 0.86, 1.0), rough=0.78, specular=0.12, surface="wood")
    m_locker_b = make_pbr_mat("LockerBlue", (0.16, 0.42, 0.78, 1.0), rough=0.66, metallic=0.12, specular=0.18, surface="metal")
    m_locker_c = make_pbr_mat("LockerCoral", (0.82, 0.30, 0.26, 1.0), rough=0.66, metallic=0.12, specular=0.18, surface="metal")
    m_silver = make_pbr_mat("SchoolSilver", (0.70, 0.74, 0.80, 1.0), rough=0.45, metallic=0.35, specular=0.25, surface="metal")
    m_door = make_pbr_mat("SchoolDoorWood", (0.52, 0.30, 0.16, 1.0), rough=0.80, specular=0.12, surface="wood")
    m_glass = make_pbr_mat("SchoolGlass", (0.58, 0.82, 0.94, 1.0), rough=0.72, emit_strength=0.35, specular=0.12)
    m_cork = make_pbr_mat("BulletinCork", (0.70, 0.50, 0.28, 1.0), rough=0.90, specular=0.08, surface="wood")
    m_note_y = make_pbr_mat("NoteYellow", (0.96, 0.84, 0.22, 1.0), rough=0.82, specular=0.10)
    m_note_p = make_pbr_mat("NotePink", (0.94, 0.48, 0.64, 1.0), rough=0.82, specular=0.10)
    m_ceil_glow = make_pbr_mat("SkylightGlow", (0.98, 0.97, 0.92, 1.0), emit_strength=0.45, specular=0.05)
    m_clock = make_tex_mat("SchoolClockTex", TEX_DIR / "clock_face.png", rough=0.80)
    m_dark = make_pbr_mat("SchoolClockHand", (0.10, 0.10, 0.14, 1.0), rough=0.82, specular=0.10)
    m_gold = make_pbr_mat("SchoolTrophyGold", (0.94, 0.74, 0.16, 1.0), rough=0.38, metallic=0.45, surface="metal")
    m_leaf = make_pbr_mat("SchoolPlantLeaf", (0.20, 0.64, 0.26, 1.0), rough=0.84, surface="plastic")

    _box("S_Floor", (0, 0, -0.10), (7.6, 22.0, 0.20), m_floor, root, bevel=0.0)
    _box("S_WallL", (-3.6, 0, 2.7), (0.35, 22.0, 5.4), m_wall, root, bevel=0.0)
    _box("S_WallR", (3.6, 0, 2.7), (0.35, 22.0, 5.4), m_wall, root, bevel=0.0)
    _box("S_WainL", (-3.40, 0, 0.64), (0.08, 21.8, 1.28), m_wainscot, root, bevel=0.0)
    _box("S_WainR", (3.40, 0, 0.64), (0.08, 21.8, 1.28), m_wainscot, root, bevel=0.0)
    _box("S_DadoL", (-3.37, 0, 1.30), (0.11, 21.8, 0.10), m_dado, root, bevel=0.01)
    _box("S_DadoR", (3.37, 0, 1.30), (0.11, 21.8, 0.10), m_dado, root, bevel=0.01)
    _box("S_WallBack", (0, 10.6, 2.7), (7.6, 0.35, 5.4), m_wall, root, bevel=0.0)
    _box("S_WallFront", (0, -10.6, 2.7), (7.6, 0.35, 5.4), m_wall, root, bevel=0.0)
    _box("S_Ceiling", (0, 0, 5.4), (7.6, 22.0, 0.25), m_ceiling, root, bevel=0.0)

    _box("S_ExitDoorL", (-0.85, 10.35, 1.35), (1.55, 0.16, 2.7), m_door, root, bevel=0.03)
    _box("S_ExitDoorR", (0.85, 10.35, 1.35), (1.55, 0.16, 2.7), m_door, root, bevel=0.03)
    _box("S_ExitWinL", (-0.85, 10.25, 1.95), (0.75, 0.08, 0.85), m_glass, root, bevel=0.01)
    _box("S_ExitWinR", (0.85, 10.25, 1.95), (0.75, 0.08, 0.85), m_glass, root, bevel=0.01)

    for side, lx, h_sign in [("L", -3.05, 1.0), ("R", 3.05, -1.0)]:
        for i in range(9):
            ly = -6.0 + i * 1.45
            if side == "R" and i in (4, 5, 6, 7):
                continue
            lm = m_locker_b if (i % 2 == 0) else m_locker_c
            _box(f"S_Lock_{side}_{i}", (lx, ly, 1.25), (0.68, 1.34, 2.50), lm, root, bevel=0.025)
            _box(f"S_LockHandle_{side}_{i}", (lx + h_sign * 0.36, ly + 0.38, 1.35), (0.06, 0.08, 0.24), m_silver, root, bevel=0.01)
            _box(f"S_LockVent_{side}_{i}", (lx + h_sign * 0.35, ly, 2.15), (0.04, 0.55, 0.18), m_dark, root, bevel=0.0)

    # Cork bulletin board + wooden bench + framed classroom door completely inside open locker bay (y in -0.98..4.93)
    _box("S_BoardFrame", (3.35, 0.25, 2.05), (0.12, 2.2, 1.40), m_door, root, bevel=0.02)
    _box("S_BoardCork", (3.28, 0.25, 2.05), (0.06, 1.98, 1.18), m_cork, root, bevel=0.0)
    _box("S_Note1", (3.24, -0.30, 2.25), (0.04, 0.44, 0.44), m_note_y, root, bevel=0.0)
    _box("S_Note2", (3.24, 0.62, 1.95), (0.04, 0.50, 0.40), m_note_p, root, bevel=0.0)
    _box("S_ClassDoorFrame", (3.36, 2.65, 1.40), (0.14, 1.56, 2.80), m_wainscot, root, bevel=0.02)
    s_door_hinge = bpy.data.objects.new("S_ClassDoorHinge", None)
    bpy.context.collection.objects.link(s_door_hinge)
    s_door_hinge.parent = root
    s_door_hinge.location = (3.32, 1.97, 0.0)
    _box("S_ClassDoor", (0.0, 0.68, 1.35), (0.14, 1.36, 2.7), m_door, s_door_hinge, bevel=0.03)
    _box("S_ClassDoorKnob", (-0.11, 1.18, 1.15), (0.10, 0.10, 0.08), m_gold, s_door_hinge, bevel=0.01)
    _box("S_Bench", (2.92, -0.15, 0.48), (0.68, 1.8, 0.14), m_door, root, bevel=0.02)
    _box("S_Fountain", (3.12, 4.35, 0.92), (0.48, 0.56, 0.50), m_silver, root, bevel=0.03)
    _part("S_Trophy", "cone", (-3.15, 7.2, 2.72), (0.34, 0.34, 0.48), m_gold, root, rot=(math.pi, 0, 0))
    for px in (-2.55, 2.55):
        _part(f"S_Pot_{px:.1f}", "cyl", (px, 9.6, 0.34), (0.56, 0.56, 0.68), m_locker_c, root)
        _part(f"S_Plant_{px:.1f}", "sphere", (px, 9.6, 0.96), (0.78, 0.78, 0.80), m_leaf, root)

    _box("S_Clock", (0, 10.32, 3.75), (0.95, 0.10, 0.95), m_clock, root, bevel=0.02)
    s_hand_min = _box("S_ClockMin", (0, 10.24, 3.75), (0.05, 0.04, 0.34), m_dark, root, bevel=0.0)
    s_hand_hr = _box("S_ClockHr", (0, 10.23, 3.75), (0.06, 0.04, 0.24), m_dark, root, bevel=0.0)

    for idx_l, yi in enumerate([-4.5, 0.0, 4.5, 8.5]):
        _box(f"S_Sky_{yi}", (0, yi, 5.22), (2.2, 2.0, 0.08), m_ceil_glow, root, bevel=0.01)
        ld = bpy.data.lights.new(f"SchoolLight_{yi}", type="AREA")
        ld.energy = 58.0
        ld.size = 3.2
        ld.color = (1.0, 0.96, 0.90)
        if idx_l != 1:
            ld.use_shadow = False
        lo = bpy.data.objects.new(f"SchoolLight_{yi}", ld)
        bpy.context.collection.objects.link(lo)
        lo.parent = root
        lo.location = (0, yi, 4.95)

    return {"root": root, "clock_min": s_hand_min, "clock_hr": s_hand_hr, "door_hinge": s_door_hinge}


def build_cozy_living_room(offset=(540.0, 0.0, 0.0)) -> dict:
    """Enclosed 4-wall family living room with sofa, woven area rug, coffee table, bookcase, lamp & day/night window."""
    root = bpy.data.objects.new("LivingRoomRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = offset

    m_floor = make_library_pbr_mat("LivingWoodFloor", "wood", (0.72, 0.52, 0.34, 1.0), repeat=(3.5, 4.5))
    m_wall = make_library_pbr_mat("LivingPlasterWall", "plaster", (0.94, 0.91, 0.85, 1.0), repeat=(2.5, 2.0))
    m_wain = make_pbr_mat("LivingWainscot", (0.36, 0.22, 0.13, 1.0), rough=0.80, specular=0.14, surface="wood")
    m_trim = make_pbr_mat("LivingTrimWhite", (0.96, 0.96, 0.94, 1.0), rough=0.78, specular=0.12, surface="wood")
    m_ceil = make_pbr_mat("LivingCeiling", (0.95, 0.95, 0.94, 1.0), rough=0.90, specular=0.06, surface="plaster")
    m_sofa = make_pbr_mat("LivingSofaBlue", (0.24, 0.44, 0.68, 1.0), rough=0.90, specular=0.06, surface="fabric")
    m_pillow = make_pbr_mat("LivingPillowWarm", (0.92, 0.68, 0.24, 1.0), rough=0.88, specular=0.06, surface="fabric")
    m_rug = make_pbr_mat("LivingAreaRug", (0.76, 0.32, 0.26, 1.0), rough=0.94, specular=0.05, surface="fabric")
    m_rug_b = make_pbr_mat("LivingRugBorder", (0.92, 0.86, 0.74, 1.0), rough=0.94, specular=0.05, surface="fabric")
    m_wood = make_pbr_mat("LivingFurnitureWood", (0.48, 0.28, 0.15, 1.0), rough=0.80, specular=0.14, surface="wood")
    m_win = make_pbr_mat("HouseWinSky", (0.58, 0.84, 0.98, 1.0), rough=0.35, emit_strength=0.45, specular=0.22)
    m_lamp = make_pbr_mat("LivingLampGlow", (1.0, 0.88, 0.56, 1.0), rough=0.60, emit_strength=0.65)
    m_art1 = make_pbr_mat("LivingArtSky", (0.32, 0.66, 0.88, 1.0), rough=0.72, specular=0.10)
    m_art2 = make_pbr_mat("LivingArtHills", (0.30, 0.72, 0.34, 1.0), rough=0.78, specular=0.08)
    m_leaf = make_pbr_mat("LivingPlantGreen", (0.20, 0.64, 0.26, 1.0), rough=0.84, surface="plastic")

    # 4 Enclosed walls + floor + ceiling (zero gaps, zero barcodes)
    _box("L_Floor", (0, -1.5, -0.10), (12.0, 17.0, 0.20), m_floor, root, bevel=0.0)
    _box("L_WallBack", (0, 6.2, 2.7), (12.0, 0.35, 5.4), m_wall, root, bevel=0.0)
    _box("L_WallLeft", (-5.2, -1.5, 2.7), (0.35, 17.0, 5.4), m_wall, root, bevel=0.0)
    _box("L_WallRight", (5.2, -1.5, 2.7), (0.35, 17.0, 5.4), m_wall, root, bevel=0.0)
    _box("L_WallBehindCam", (0, -9.8, 2.7), (12.0, 0.35, 5.4), m_wall, root, bevel=0.0)
    _box("L_Ceiling", (0, -1.5, 5.4), (12.0, 17.0, 0.25), m_ceil, root, bevel=0.0)
    for bx in (-2.5, 2.5):
        _box(f"L_Beam_{bx:.1f}", (bx, -1.5, 5.18), (0.28, 16.5, 0.22), m_wain, root, bevel=0.02)

    # Dark wood wainscoting + crisp white trim
    _box("L_WainBack", (0, 6.0, 0.60), (10.4, 0.08, 1.20), m_wain, root, bevel=0.01)
    _box("L_WainL", (-5.0, -1.5, 0.60), (0.08, 16.6, 1.20), m_wain, root, bevel=0.01)
    _box("L_WainR", (5.0, -1.5, 0.60), (0.08, 16.6, 1.20), m_wain, root, bevel=0.01)
    _box("L_DadoBack", (0, 5.98, 1.22), (10.4, 0.11, 0.10), m_trim, root, bevel=0.01)
    _box("L_DadoL", (-4.98, -1.5, 1.22), (0.11, 16.6, 0.10), m_trim, root, bevel=0.01)
    _box("L_DadoR", (4.98, -1.5, 1.22), (0.11, 16.6, 0.10), m_trim, root, bevel=0.01)

    # Central woven area rug (flat on z=0.014, acts cleanly as central stage)
    _box("L_RugOut", (0.0, 0.3, 0.010), (4.8, 3.8, 0.020), m_rug_b, root, bevel=0.005)
    _box("L_RugIn", (0.0, 0.3, 0.016), (4.2, 3.2, 0.016), m_rug, root, bevel=0.005)

    # Family Sofa tucked against back-center-left + cushions & throw pillows + Art + Window visible in 9:16 frame
    _box("L_SofaBase", (-1.15, 4.55, 0.36), (3.4, 1.35, 0.56), m_sofa, root, bevel=0.05)
    _box("L_SofaBack", (-1.15, 5.08, 0.92), (3.4, 0.36, 0.95), m_sofa, root, bevel=0.05)
    for ax in (-2.75, 0.45):
        _box(f"L_SofaArm_{ax:.1f}", (ax, 4.55, 0.62), (0.30, 1.35, 0.66), m_sofa, root, bevel=0.04)
    _box("L_PillowL", (-2.30, 4.72, 0.80), (0.48, 0.24, 0.44), m_pillow, root, bevel=0.04, rot=(0.15, 0, 0.3))
    _box("L_PillowR", (0.00, 4.72, 0.80), (0.48, 0.24, 0.44), m_pillow, root, bevel=0.04, rot=(0.15, 0, -0.3))

    # Framed wall picture above sofa & wide framed front window on back-right wall
    _box("L_ArtFrame", (-1.15, 5.98, 2.45), (1.9, 0.10, 1.25), m_wood, root, bevel=0.02)
    _box("L_ArtCanvas", (-1.15, 5.93, 2.55), (1.62, 0.05, 0.85), m_art1, root, bevel=0.0)
    _box("L_ArtHill", (-1.15, 5.91, 2.15), (1.62, 0.05, 0.36), m_art2, root, bevel=0.0)

    _box("L_WinFrame", (1.85, 5.98, 2.45), (2.2, 0.14, 1.75), m_trim, root, bevel=0.02)
    _box("L_WinGlass", (1.85, 5.92, 2.45), (1.92, 0.06, 1.48), m_win, root, bevel=0.0)
    _box("L_WinBarV", (1.85, 5.88, 2.45), (0.08, 0.05, 1.48), m_trim, root, bevel=0.0)
    _box("L_WinBarH", (1.85, 5.88, 2.45), (1.92, 0.05, 0.08), m_trim, root, bevel=0.0)

    # Oak Coffee Table (CC0 CoffeeTable_01 or full procedural) + Bookcase on back-right wall + Standing Lamp
    cf_imp = import_library_blend_model("coffee_table", "L_CoffeeTableBlend", target_dims=(0.0, 0.0, 0.56), location=(2.6, 2.4, 0.0), parent=root)
    if cf_imp is None:
        _box("L_TableTop", (2.6, 2.4, 0.56), (1.45, 1.00, 0.10), m_wood, root, bevel=0.02)
        for ldx in (-0.60, 0.60):
            for ldy in (-0.38, 0.38):
                _box(f"L_TableLeg_{ldx}_{ldy}", (2.6 + ldx, 2.4 + ldy, 0.26), (0.12, 0.12, 0.52), m_wood, root, bevel=0.01)

    _box("L_Bookcase", (3.65, 4.95, 1.55), (1.75, 0.78, 3.1), m_wood, root, bevel=0.03)
    for si, sz in enumerate((0.65, 1.30, 1.95, 2.55)):
        _box(f"L_Shelf_{si}", (3.65, 4.82, sz), (1.62, 0.72, 0.08), m_trim, root, bevel=0.01)
    _box("L_FloorLampPost", (-3.55, 4.75, 1.05), (0.14, 0.14, 2.1), m_wain, root, bevel=0.02)
    _part("L_FloorLampShade", "cyl", (-3.55, 4.75, 2.22), (0.58, 0.58, 0.48), m_lamp, root)
    _part("L_CornerPot", "cyl", (-3.6, 2.8, 0.34), (0.56, 0.56, 0.68), m_wood, root)
    _part("L_CornerPlant", "sphere", (-3.6, 2.8, 0.98), (0.88, 0.88, 0.92), m_leaf, root)

    for idx_l, (lx, ly) in enumerate([(0.0, 1.5), (0.0, -3.5)]):
        ld = bpy.data.lights.new(f"LivingLight_{idx_l}", type="AREA")
        ld.energy = 68.0
        ld.size = 3.8
        ld.color = (1.0, 0.94, 0.84)
        if idx_l != 0:
            ld.use_shadow = False
        lo = bpy.data.objects.new(f"LivingLight_{idx_l}", ld)
        bpy.context.collection.objects.link(lo)
        lo.parent = root
        lo.location = (lx, ly, 4.95)

    return {"root": root}


def build_town_square(offset=(120.0, 0.0, 0.0)) -> dict:
    """Bread Dudes Town Square: beveled cobblestone plaza, 3D grass bristle strips, 3 tree types, Clock Tower & props."""
    root = bpy.data.objects.new("TownSquareRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = offset

    m_grass_base = make_game_plastic_mat("TownLimeBase", BD_PALETTE["lime_grass"], rough=0.48)
    m_clock = make_tex_mat("TowerClockTex", TEX_DIR / "clock_face.png", rough=0.45)
    m_gold = make_game_plastic_mat("TowerGold", BD_PALETTE["yellow"], rough=0.35, metallic=0.25)
    m_slate = make_game_plastic_mat("TowerRoofCobalt", BD_PALETTE["cobalt"], rough=0.44)
    m_brick = make_game_plastic_mat("TowerBrickWhite", BD_PALETTE["white"], rough=0.46)
    m_dark = make_game_plastic_mat("TowerHands", BD_PALETTE["charcoal"], rough=0.44)

    # Bright lime distant floor + beveled cobblestone center plaza & cross street
    _box("T_GrassBase", (0, 0, -0.58), (110.0, 110.0, 1.0), m_grass_base, root, bevel=0.0)
    build_cobblestone_street("T_CobblePlaza", root, (0.0, 2.0), (16.5, 19.5), z_top=0.0, tile_w=0.68, tile_d=0.46, add_curbs=True, seed=17)
    build_cobblestone_street("T_FrontStreet", root, (0.0, -11.4), (24.0, 5.2), z_top=-0.02, tile_w=0.74, tile_d=0.48, add_curbs=True, seed=29)

    # Bristle-by-bristle 3D grass & chunky flowers along outer plaza lawns (never bare dirt)
    scatter_grass_lawn("T_LawnL", root, (-10.8, 2.0), (4.6, 18.0), base_z=-0.01, spacing=0.52, include_soil_pad=True, seed=51)
    scatter_grass_lawn("T_LawnR", root, (10.8, 2.0), (4.6, 18.0), base_z=-0.01, spacing=0.52, include_soil_pad=True, seed=67)
    scatter_grass_lawn("T_LawnF", root, (0.0, -8.3), (18.0, 1.2), base_z=-0.01, spacing=0.44, include_soil_pad=True, seed=73)

    # Dense Bread Dudes village houses, 3 tree varieties, benches, streetlamps, mailbox, crates & clouds
    build_dense_village_perimeter(root, "T", dark_night=False)

    # Hero Centerpiece Wishing Star Fountain & Floor Stage Pads (well separated)
    build_star_fountain("T_Fountain", root, (0.0, 6.4, 0.0))
    build_stage_star_pads("T_StarPads", root, (-1.15, -1.80), (1.30, -1.10))

    # Crisp White & Cobalt Clock Tower
    _box("T_TowerBase", (5.8, 15.6, 3.0), (5.0, 4.4, 6.0), m_brick, root, bevel=0.06)
    _box("T_TowerMid", (5.8, 15.6, 8.2), (3.9, 3.8, 4.4), m_brick, root, bevel=0.05)
    _create_pitched_roof_prism("T_TowerRoof", 4.6, 4.5, 2.4, (5.8, 15.6, 10.4), m_slate, root)
    _box("T_TowerSpire", (5.8, 15.6, 13.4), (0.34, 0.34, 1.5), m_gold, root, bevel=0.03)
    _box("T_ClockFrame", (5.8, 13.68, 8.3), (2.5, 0.16, 2.5), m_gold, root, bevel=0.04)
    _box("T_ClockFace", (5.8, 13.60, 8.3), (2.15, 0.10, 2.15), m_clock, root, bevel=0.01)
    t_hand_min = _box("T_ClockMin", (5.8, 13.52, 8.3), (0.10, 0.06, 0.82), m_dark, root, bevel=0.01)
    t_hand_hr = _box("T_ClockHr", (5.8, 13.50, 8.3), (0.14, 0.06, 0.56), m_dark, root, bevel=0.01)

    return {"root": root, "clock_min": t_hand_min, "clock_hr": t_hand_hr}


def build_house_exterior_lawn(offset=(600.0, 0.0, 0.0)) -> dict:
    """Bread Dudes suburban house + porch + cobblestone walk + bristle grass yard for grounded entrances/cuts."""
    root = bpy.data.objects.new("HouseExteriorRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = offset

    m_grass_base = make_game_plastic_mat("HE_LimeBase", BD_PALETTE["lime_grass"], rough=0.48)
    m_sidewalk = make_game_plastic_mat("HE_CurbStone", BD_PALETTE["curb_stone"], rough=0.46)
    m_wall = make_game_plastic_mat("HE_WallCoral", BD_PALETTE["coral"], rough=0.44)
    m_roof = make_game_plastic_mat("HE_RoofOrange", BD_PALETTE["orange"], rough=0.45)
    m_trim = make_game_plastic_mat("HE_TrimWhite", BD_PALETTE["white"], rough=0.42)
    m_porch = make_game_plastic_mat("HE_PorchWood", BD_PALETTE["wood_crate"], rough=0.48)
    m_door = make_game_plastic_mat("HE_DoorWood", BD_PALETTE["wood_door"], rough=0.46)
    m_win = make_game_plastic_mat("HE_WinGlow", BD_PALETTE["win_glow"], rough=0.30, emit_strength=0.65)
    m_gold = make_game_plastic_mat("HE_Brass", BD_PALETTE["yellow"], rough=0.35, metallic=0.25)
    m_shut = make_game_plastic_mat("HE_ShutterCobalt", BD_PALETTE["cobalt"], rough=0.42)
    m_hill = make_game_plastic_mat("HE_HillLime", BD_PALETTE["lime_grass"], rough=0.48)
    m_cloud = make_game_plastic_mat("HE_SkyCloud", BD_PALETTE["white"], rough=0.48, emit_strength=0.12)

    # Distant lime base + dense individual 3D grass bristles around cobblestone walkway & porch
    _box("HE_GrassBase", (0, 0, -0.58), (110.0, 110.0, 1.0), m_grass_base, root, bevel=0.0)
    scatter_grass_lawn(
        "HE_YardGrass",
        root,
        center_xy=(0.0, 0.2),
        size_xy=(16.5, 10.6),
        base_z=0.0,
        spacing=0.45,
        skip_rects=[(-1.35, -5.2, 1.35, 4.9), (-4.9, 4.4, 4.9, 11.2)],
        include_soil_pad=True,
        seed=42,
    )
    build_cobblestone_street("HE_CobbleWalk", root, (0.0, -0.55), (2.2, 7.8), z_top=0.015, tile_w=0.52, tile_d=0.38, add_curbs=True, seed=19)
    build_cobblestone_street("HE_CobbleSidewalk", root, (0.0, -5.6), (22.0, 2.0), z_top=0.02, tile_w=0.64, tile_d=0.44, add_curbs=True, seed=23)
    build_cobblestone_street("HE_CobbleRoad", root, (0.0, -9.2), (24.0, 5.0), z_top=-0.01, tile_w=0.72, tile_d=0.48, add_curbs=True, seed=31)

    # Complete 4-wall coral hero house with recessed doorway & porch (preserves HE_DoorHinge for doorway animations!)
    hy_c, hh = 7.6, 6.6
    _box("HE_Plinth", (0, hy_c, 0.24), (9.2, 6.0, 0.48), m_sidewalk, root, bevel=0.02)
    _box("HE_WallFrontL", (-2.65, 4.72, hh * 0.5), (3.6, 0.30, hh), m_wall, root, bevel=0.03)
    _box("HE_WallFrontR", (2.65, 4.72, hh * 0.5), (3.6, 0.30, hh), m_wall, root, bevel=0.03)
    _box("HE_WallFrontTop", (0.0, 4.72, 4.75), (1.76, 0.30, 3.70), m_wall, root, bevel=0.03)
    _box("HE_FoyerBack", (0.0, 5.85, 1.55), (2.2, 0.20, 3.10), m_sidewalk, root, bevel=0.02)
    _box("HE_WallBack", (0.0, 10.45, hh * 0.5), (8.9, 0.30, hh), m_wall, root, bevel=0.03)
    _box("HE_WallSideL", (-4.40, hy_c, hh * 0.5), (0.30, 5.9, hh), m_wall, root, bevel=0.03)
    _box("HE_WallSideR", (4.40, hy_c, hh * 0.5), (0.30, 5.9, hh), m_wall, root, bevel=0.03)
    _box("HE_BeltTrim", (0, hy_c, hh * 0.52), (9.1, 6.05, 0.18), m_trim, root, bevel=0.02)
    _box("HE_Eaves", (0, hy_c, hh), (9.4, 6.3, 0.20), m_trim, root, bevel=0.02)
    _create_pitched_roof_prism("HE_Roof", 9.6, 6.5, 2.8, (0, hy_c, hh + 0.08), m_roof, root)
    _box("HE_Chimney", (2.8, 8.2, hh + 1.8), (0.85, 0.85, 1.65), m_wall, root, bevel=0.03)

    # Front Porch + Steps + Columns + Railings + Recessed Door Frame & Animated Door Leaf
    _box("HE_PorchDeck", (0.0, 3.70, 0.14), (7.6, 2.0, 0.28), m_porch, root, bevel=0.02)
    _box("HE_PorchRim", (0.0, 3.70, 0.27), (7.7, 2.08, 0.06), m_trim, root, bevel=0.01)
    _box("HE_PorchStep", (0.0, 2.40, 0.08), (2.2, 0.65, 0.16), m_porch, root, bevel=0.02)
    for rx in (-3.55, -1.05, 1.05, 3.55):
        _box(f"HE_Post_{rx:.2f}", (rx, 2.80, 0.72), (0.14, 0.14, 0.88), m_trim, root, bevel=0.01)
    _box("HE_RailTopL", (-2.30, 2.80, 1.02), (2.40, 0.10, 0.09), m_trim, root, bevel=0.01)
    _box("HE_RailBotL", (-2.30, 2.80, 0.42), (2.40, 0.08, 0.08), m_trim, root, bevel=0.01)
    _box("HE_RailTopR", (2.30, 2.80, 1.02), (2.40, 0.10, 0.09), m_trim, root, bevel=0.01)
    _box("HE_RailBotR", (2.30, 2.80, 0.42), (2.40, 0.08, 0.08), m_trim, root, bevel=0.01)

    _box("HE_DoorFrameL", (-0.82, 4.72, 1.48), (0.16, 0.34, 2.50), m_trim, root, bevel=0.02)
    _box("HE_DoorFrameR", (0.82, 4.72, 1.48), (0.16, 0.34, 2.50), m_trim, root, bevel=0.02)
    _box("HE_DoorFrameT", (0.0, 4.72, 2.72), (1.80, 0.34, 0.18), m_trim, root, bevel=0.02)
    he_door_hinge = bpy.data.objects.new("HE_DoorHinge", None)
    bpy.context.collection.objects.link(he_door_hinge)
    he_door_hinge.parent = root
    he_door_hinge.location = (-0.70, 4.70, 0.28)
    _box("HE_DoorLeaf", (0.70, 0.0, 1.18), (1.38, 0.14, 2.36), m_door, he_door_hinge, bevel=0.02)
    _box("HE_DoorGlass", (0.70, -0.05, 1.62), (0.68, 0.06, 0.72), m_win, he_door_hinge, bevel=0.01)
    _part("HE_DoorKnob", "sphere", (1.24, -0.10, 1.06), (0.12, 0.12, 0.12), m_gold, he_door_hinge)

    plaque_p = TEX_DIR / "plaque_4.png"
    m_pq = make_tex_mat("HE_PlaqueTex", plaque_p, rough=0.42) if plaque_p.exists() else m_gold
    _box("HE_PlaqueRim", (1.42, 4.55, 1.88), (0.62, 0.06, 0.44), m_gold, root, bevel=0.01)
    _box("HE_PlaqueFace", (1.42, 4.52, 1.88), (0.54, 0.04, 0.36), m_pq, root, bevel=0.0)

    # Shuttered glowing yellow windows with white crossbars
    for wi, (wx, wz) in enumerate([(-2.55, 1.65), (2.55, 1.65), (-2.55, 4.75), (2.55, 4.75)]):
        _box(f"HE_WFrm_{wi}", (wx, 4.56, wz), (1.24, 0.12, 1.38), m_trim, root, bevel=0.02)
        _box(f"HE_WGlass_{wi}", (wx, 4.52, wz), (0.98, 0.06, 1.10), m_win, root, bevel=0.0)
        _box(f"HE_WCrsV_{wi}", (wx, 4.49, wz), (0.06, 0.04, 1.10), m_trim, root, bevel=0.0)
        _box(f"HE_WCrsH_{wi}", (wx, 4.49, wz), (0.98, 0.04, 0.06), m_trim, root, bevel=0.0)
        for sgn, sn in ((-1.0, "L"), (1.0, "R")):
            _box(f"HE_Shut_{wi}_{sn}", (wx + sgn * 0.76, 4.54, wz), (0.30, 0.08, 1.32), m_shut, root, bevel=0.015)

    # Bordering white picket fences, Bread Dudes street props, trees & neighboring tiled/shuttered houses
    for fx in (-7.2, -3.6, 3.6, 7.2):
        _box(f"HE_Fence_{fx:.1f}", (fx, -4.4, 0.44), (3.2, 0.14, 0.88), m_trim, root, bevel=0.02)
    for px in (-1.22, 1.22):
        _box(f"HE_GatePost_{px:.2f}", (px, -4.4, 0.56), (0.22, 0.22, 1.12), m_trim, root, bevel=0.02)
    build_blue_mailbox("HE_Mailbox", root, (-2.15, -3.55, 0.0), yaw=0.25)
    build_iron_streetlamp("HE_Lamp", root, (-3.8, -3.4, 0.0), scale=1.0, dark_night=False)
    build_orange_park_bench("HE_YardBench", root, (3.6, -2.4, 0.0), yaw=-0.55)
    build_wooden_crate("HE_PorchCrate", root, (4.8, 3.4, 0.0), scale=0.85, yaw=0.2)
    build_trash_bin("HE_CurbBin", root, (5.2, -3.8, 0.0), yaw=-0.1)

    build_bread_house("HE_NeighborL", root, (-12.5, 9.2, 0.0), wall_hex="#38C97E", size=(6.6, 5.4, 6.4), door_style="arch", yaw=-0.18, plaque_num=3)
    build_bread_house("HE_NeighborR", root, (12.5, 9.2, 0.0), wall_hex="#FFD026", size=(6.6, 5.4, 6.4), door_style="balcony", yaw=0.18, plaque_num=2)
    build_faceted_tree("HE_TreeL", root, (-6.2, 2.8, 0.0), variant="oak", scale=1.08, with_planter=True)
    build_faceted_tree("HE_TreeR", root, (6.2, 2.8, 0.0), variant="cypress", scale=1.08, with_planter=True)
    build_faceted_tree("HE_TreeBack", root, (9.8, 2.2, 0.0), variant="bonsai", scale=1.02, with_planter=True)
    build_stone_planter("HE_PlanterL", root, (-2.6, 1.6, 0.0), shape="round", radius=0.84)
    build_stone_planter("HE_PlanterR", root, (2.6, 1.6, 0.0), shape="rect", radius=0.84)

    for hi, ang in enumerate([i * (math.pi / 6.0) for i in range(12)]):
        hr = 34.0 + (hi % 2) * 5.0
        _part(f"HE_Hill_{hi}", "cube", (hr * math.cos(ang), hr * math.sin(ang), -1.8), (18.0, 14.0, 7.5), m_hill, root, bevel=1.8, smooth=False)
    for ci, (cx, cy, cz) in enumerate([(-12, 24, 15.0), (8, 28, 16.5), (-2, 30, 15.8)]):
        _part(f"HE_CloudA_{ci}", "cube", (cx, cy, cz), (6.2, 3.0, 1.8), m_cloud, root, bevel=0.35, smooth=False)
        _part(f"HE_CloudB_{ci}", "cube", (cx + 1.6, cy, cz + 0.9), (3.8, 2.4, 1.4), m_cloud, root, bevel=0.28, smooth=False)

    return {"root": root, "door_hinge": he_door_hinge}


# Explicit local static obstacle footprints (x_min, y_min, x_max, y_max, label) for zero-overlap stage layout
ENV_OBSTACLES: dict[str, list[tuple[float, float, float, float, str]]] = {
    "kitchen": [
        (-5.2, 2.65, 5.2, 4.6, "K_BackCounters"),
        (0.85, -0.55, 4.05, 2.05, "K_DiningTableAndChairs"),
        (-5.2, -3.55, -4.15, -1.25, "K_SideShelf"),
        (3.65, 3.05, 4.80, 4.15, "K_CornerPlant"),
    ],
    "school_hallway": [
        (-3.8, -7.2, -2.55, 10.8, "S_LeftLockersWall"),
        (2.35, -7.2, 3.8, 10.8, "S_RightLockersBenchWall"),
        (-3.0, 9.0, -2.0, 10.2, "S_PlantL"),
        (2.0, 9.0, 3.0, 10.2, "S_PlantR"),
    ],
    "town_square": [
        (-2.85, 3.55, 2.85, 9.25, "T_StarFountain"),
        (-9.0, 3.0, -5.7, 5.8, "T_MarketStall"),
        (-7.4, -5.5, -5.4, -3.7, "T_PlanterFL"),
        (5.4, -5.5, 7.4, -3.7, "T_PlanterFR"),
        (-6.8, 0.2, -4.8, 2.2, "T_PlanterML"),
        (4.8, 0.8, 6.8, 2.8, "T_PlanterMR"),
    ],
    "haunted_park": [
        (-4.0, 4.4, -1.0, 6.2, "HP_ArcadeBays"),
        (-6.8, 3.8, -3.8, 6.2, "HP_Booth"),
        (4.0, 4.0, 6.9, 6.9, "HP_ShaftArch"),
    ],
    "billionaire_bunker": [
        (-5.0, 3.75, 3.8, 5.85, "BB_Conveyor"),
        (-5.7, 2.1, -3.9, 4.2, "BB_VatL"),
        (3.9, 2.1, 5.7, 4.2, "BB_VatR"),
        (-5.6, -3.3, -3.9, -0.9, "BB_Crates"),
        (4.1, -2.5, 5.7, 0.1, "BB_ServerBank"),
    ],
    "spaceship_bridge": [
        (-2.6, 2.6, 2.6, 4.3, "SB_Console"),
        (-3.2, 1.6, -2.0, 2.8, "SB_ChairL"),
        (2.0, 1.6, 3.2, 2.8, "SB_ChairR"),
    ],
    "underwater_lab": [
        (-4.5, 0.2, -2.7, 2.8, "UL_TankL"),
        (2.7, 0.2, 4.5, 2.8, "UL_TankR"),
    ],
    "gravity_city": [
        (-5.8, 5.2, -1.8, 9.2, "GC_Balloon"),
    ],
    "shrink_school": [
        (-3.8, -7.2, -2.55, 10.8, "SS_LeftLockersWall"),
        (2.35, -7.2, 3.8, 10.8, "SS_RightLockersBenchWall"),
        (-3.6, 1.2, -0.8, 3.2, "SS_MegaDesk"),
    ],
    "living_room": [
        (-3.2, 3.6, 0.85, 6.2, "L_Sofa"),
        (1.65, 1.65, 3.55, 3.15, "L_CoffeeTable"),
        (2.60, 4.35, 4.75, 5.65, "L_Bookcase"),
        (-4.2, 4.1, -2.9, 5.4, "L_FloorLamp"),
        (-4.3, 2.1, -2.9, 3.5, "L_CornerPlant"),
    ],
    "house_exterior": [
        (-4.9, 4.4, 4.9, 10.8, "HE_MainHouse"),
        (-9.5, -4.9, -1.30, -3.9, "HE_FenceL"),
        (1.30, -4.9, 9.5, -3.9, "HE_FenceR"),
        (-2.65, -4.05, -1.65, -3.05, "HE_Mailbox"),
        (-4.4, -4.0, -3.2, -2.8, "HE_LampPost"),
        (-7.4, 1.5, -5.0, 4.1, "HE_TreeL"),
        (5.0, 1.5, 7.4, 4.1, "HE_TreeR"),
    ],
}

ENV_TABLE_SURFACES: dict[str, tuple[float, float, float]] = {
    "kitchen": (2.35, 0.75, 0.78),
    "living_room": (2.60, 2.40, 0.56),
}


def count_env_meshes(env_root: bpy.types.Object | None) -> int:
    """Count mesh/curve objects inside an environment hierarchy (QA anti-void density check)."""
    if env_root is None:
        return 0
    return sum(1 for o in env_root.children_recursive if o.type in ("MESH", "CURVE"))

