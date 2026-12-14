"""Dense, colorful simple-shape Roblox 3D environments (Town Square, Cozy Kitchen, School Hallway)."""

from __future__ import annotations

import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Euler, Vector

ASSETS_DIR = Path(__file__).resolve().parent
TEX_DIR = ASSETS_DIR / "textures"

from asset_sourcer import import_library_blend_model  # noqa: E402
from character_builder import add_primitive_part, create_uv_box, make_library_pbr_mat, make_pbr_mat, make_tex_mat  # noqa: E402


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
):
    """Layered simple-shape deciduous or cherry-blossom Roblox tree inside optional round planter."""
    m_wood = make_pbr_mat("VillageTrunkWood", (0.44, 0.25, 0.13, 1.0), rough=0.84, surface="wood")
    if blossom:
        m_leaf_a = make_pbr_mat("BlossomPinkA", (0.96, 0.66, 0.80, 1.0), rough=0.82, surface="plastic")
        m_leaf_b = make_pbr_mat("BlossomPinkB", (0.99, 0.78, 0.88, 1.0), rough=0.82, surface="plastic")
    else:
        m_leaf_a = make_pbr_mat("VillageLeafA", (0.24, 0.70, 0.28, 1.0), rough=0.84, surface="plastic")
        m_leaf_b = make_pbr_mat("VillageLeafB", (0.36, 0.80, 0.34, 1.0), rough=0.84, surface="plastic")

    t_root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(t_root)
    t_root.parent = parent
    t_root.location = loc
    t_root.scale = (scale, scale, scale)

    if with_planter:
        m_curb = make_pbr_mat("PlanterCurbStone", (0.90, 0.90, 0.88, 1.0), rough=0.82, surface="stone")
        m_soil = make_pbr_mat("PlanterSoilDark", (0.28, 0.20, 0.14, 1.0), rough=0.90, surface="stone")
        _part(f"{name}_Rim", "cyl", (0, 0, 0.18), (2.0, 2.0, 0.36), m_curb, t_root, bevel=0.02)
        _part(f"{name}_Soil", "cyl", (0, 0, 0.22), (1.72, 1.72, 0.32), m_soil, t_root)

    _part(f"{name}_Trunk", "cyl", (0, 0, 1.35), (0.46, 0.46, 2.5), m_wood, t_root)
    _part(f"{name}_BranchL", "cyl", (-0.42, 0, 2.25), (0.24, 0.24, 1.2), m_wood, t_root, rot=(0, 0.58, 0))
    _part(f"{name}_BranchR", "cyl", (0.42, 0, 2.35), (0.24, 0.24, 1.2), m_wood, t_root, rot=(0, -0.55, 0))

    clusters = [
        ((0.0, 0.0, 3.65), (2.45, 2.45, 2.15), m_leaf_a),
        ((-0.95, 0.25, 3.25), (1.75, 1.75, 1.65), m_leaf_b),
        ((0.95, -0.20, 3.30), (1.80, 1.75, 1.65), m_leaf_a),
        ((0.0, -0.85, 3.35), (1.65, 1.60, 1.50), m_leaf_b),
        ((0.0, 0.85, 3.40), (1.65, 1.60, 1.50), m_leaf_a),
        ((0.0, 0.0, 4.45), (1.60, 1.60, 1.35), m_leaf_b),
    ]
    for ci, (cloc, csc, cm) in enumerate(clusters):
        _part(f"{name}_Leaf_{ci}", "sphere", cloc, csc, cm, t_root)


def build_flower_planter(name: str, parent: bpy.types.Object, loc: tuple[float, float, float], radius: float = 1.0):
    m_curb = make_pbr_mat("PlanterCurbStone", (0.90, 0.90, 0.88, 1.0), rough=0.82, surface="stone")
    m_bush = make_pbr_mat("PlanterBushGreen", (0.22, 0.68, 0.26, 1.0), rough=0.84, surface="plastic")
    m_flw_r = make_pbr_mat("FlowerCoral", (0.96, 0.34, 0.38, 1.0), rough=0.72, surface="plastic")
    m_flw_y = make_pbr_mat("FlowerGold", (0.98, 0.84, 0.24, 1.0), rough=0.72, surface="plastic")

    p_root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(p_root)
    p_root.parent = parent
    p_root.location = loc

    _part(f"{name}_Base", "cyl", (0, 0, 0.20), (radius * 2.0, radius * 2.0, 0.40), m_curb, p_root)
    for bi, (bx, by, bz, br) in enumerate([
        (0.0, 0.0, 0.52, radius * 1.1),
        (-radius * 0.45, 0.12, 0.44, radius * 0.78),
        (radius * 0.45, -0.10, 0.44, radius * 0.78),
    ]):
        _part(f"{name}_Bush_{bi}", "sphere", (bx, by, bz), (br, br, br * 0.85), m_bush, p_root)
    for fi, (fx, fy, fz, fm) in enumerate([
        (-0.32 * radius, -0.35 * radius, 0.72, m_flw_r),
        (0.28 * radius, -0.32 * radius, 0.74, m_flw_y),
        (0.0, 0.22 * radius, 0.82, m_flw_r),
        (-0.18 * radius, 0.0, 0.78, m_flw_y),
    ]):
        _part(f"{name}_Flw_{fi}", "sphere", (fx, fy, fz), (0.18, 0.18, 0.16), fm, p_root)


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
    """Multi-story storybook @Wickton-style Roblox house with porch, stairs, railings, house-number plaque & shutters."""
    hw, hd, hh = size[0] * 0.5, size[1] * 0.5, size[2]
    h_root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(h_root)
    h_root.parent = parent
    h_root.location = loc
    h_root.rotation_euler = (0.0, 0.0, yaw)

    m_wall = make_pbr_mat(f"Wall_{name}", wall_rgba, rough=0.84, surface="brick")
    m_roof = make_pbr_mat(f"Roof_{name}", roof_rgba, rough=0.76, surface="wood")
    m_shut = make_pbr_mat(f"Shutter_{name}", shutter_rgba, rough=0.78, surface="wood")
    m_trim = make_pbr_mat("HouseTrimWhite", (0.96, 0.96, 0.95, 1.0), rough=0.78, surface="wood")
    m_stone = make_pbr_mat("HouseStonePlinth", (0.72, 0.71, 0.69, 1.0), rough=0.84, surface="stone")
    m_win = make_pbr_mat("HouseWinSky", (0.58, 0.84, 0.98, 1.0), rough=0.35, emit_strength=0.45, specular=0.22)
    m_door = make_pbr_mat(f"Door_{name}", (0.48, 0.24, 0.16, 1.0), rough=0.80, surface="wood")
    m_porch = make_pbr_mat("PorchDeckWood", (0.56, 0.36, 0.20, 1.0), rough=0.82, surface="wood")
    m_gold = make_pbr_mat("HouseGoldBrass", (0.94, 0.74, 0.18, 1.0), rough=0.40, metallic=0.35, surface="metal")
    m_box = make_pbr_mat("FlowerBoxWood", (0.38, 0.22, 0.12, 1.0), rough=0.84, surface="wood")
    m_leaf = make_pbr_mat("PlanterBushGreen", (0.22, 0.68, 0.26, 1.0), rough=0.84, surface="plastic")

    # Plinth, main body, mid-story cornice, top fascia & corner quoins
    _box(f"{name}_Plinth", (0, 0, 0.25), (size[0] + 0.22, size[1] + 0.22, 0.50), m_stone, h_root, bevel=0.02)
    _box(f"{name}_Body", (0, 0, hh * 0.5), size, m_wall, h_root, bevel=0.04)
    _box(f"{name}_BeltTrim", (0, 0, hh * 0.52), (size[0] + 0.18, size[1] + 0.18, 0.16), m_trim, h_root, bevel=0.01)
    _box(f"{name}_Eaves", (0, 0, hh), (size[0] + 0.45, size[1] + 0.45, 0.18), m_trim, h_root, bevel=0.02)

    roof_h = max(1.8, size[0] * 0.34)
    _create_pitched_roof_prism(f"{name}_Roof", size[0] + 0.70, size[1] + 0.70, roof_h, (0, 0, hh + 0.08), m_roof, h_root)
    _box(f"{name}_Chimney", (hw * 0.55, 0.4, hh + roof_h * 0.65), (0.68, 0.68, 1.45), m_stone, h_root, bevel=0.02)
    # Dormer window on front roof slope
    _box(f"{name}_Dormer", (0.0, -hd * 0.34, hh + roof_h * 0.42), (1.15, 0.95, 1.05), m_wall, h_root, bevel=0.02)
    _box(f"{name}_DormerWin", (0.0, -hd * 0.34 - 0.46, hh + roof_h * 0.42), (0.72, 0.08, 0.72), m_win, h_root, bevel=0.01)

    front_y = -hd - 0.04
    # Front Door + Stone Step + Handle (left-of-center) anchored cleanly into front facade
    dx = -hw * 0.36 if size[0] >= 5.2 else 0.0
    if with_porch and not with_awning:
        porch_w = size[0] * 0.88
        porch_d = 1.85
        porch_cy = front_y - porch_d * 0.5 + 0.08
        _box(f"{name}_PorchDeck", (0.0, porch_cy, 0.14), (porch_w, porch_d, 0.28), m_porch, h_root, bevel=0.02)
        _box(f"{name}_PorchRim", (0.0, porch_cy, 0.27), (porch_w + 0.08, porch_d + 0.08, 0.06), m_trim, h_root, bevel=0.01)
        _box(f"{name}_Step", (dx, front_y - porch_d - 0.16, 0.08), (1.65, 0.48, 0.16), m_porch, h_root, bevel=0.02)
        rail_y = front_y - porch_d + 0.16
        for rx in (-porch_w * 0.45, dx - 0.82, dx + 0.82, porch_w * 0.45):
            _box(f"{name}_Post_{rx:.2f}", (rx, rail_y, 0.72), (0.13, 0.13, 0.88), m_trim, h_root, bevel=0.01)
        # Side roof-canopy overhang posts + white railing leaving opening ahead of door
        right_span = (porch_w * 0.45) - (dx + 0.82)
        if right_span > 0.35:
            rcx = (dx + 0.82 + porch_w * 0.45) * 0.5
            _box(f"{name}_RailTopR", (rcx, rail_y, 1.02), (right_span, 0.10, 0.09), m_trim, h_root, bevel=0.01)
            _box(f"{name}_RailBotR", (rcx, rail_y, 0.42), (right_span, 0.08, 0.08), m_trim, h_root, bevel=0.01)
        left_span = (dx - 0.82) - (-porch_w * 0.45)
        if left_span > 0.35:
            lcx = (-porch_w * 0.45 + dx - 0.82) * 0.5
            _box(f"{name}_RailTopL", (lcx, rail_y, 1.02), (left_span, 0.10, 0.09), m_trim, h_root, bevel=0.01)
            _box(f"{name}_RailBotL", (lcx, rail_y, 0.42), (left_span, 0.08, 0.08), m_trim, h_root, bevel=0.01)
        _box(f"{name}_DoorFrame", (dx, front_y, 1.40), (1.35, 0.14, 2.35), m_trim, h_root, bevel=0.02)
        _box(f"{name}_DoorLeaf", (dx, front_y - 0.03, 1.37), (1.12, 0.12, 2.15), m_door, h_root, bevel=0.02)
        _box(f"{name}_DoorGlass", (dx, front_y - 0.06, 1.87), (0.68, 0.06, 0.75), m_win, h_root, bevel=0.01)
        _part(f"{name}_DoorKnob", "sphere", (dx + 0.40, front_y - 0.11, 1.25), (0.12, 0.12, 0.12), m_gold, h_root)
    else:
        _box(f"{name}_Step", (dx, front_y - 0.20, 0.12), (1.55, 0.55, 0.24), m_stone, h_root, bevel=0.02)
        _box(f"{name}_DoorFrame", (dx, front_y, 1.25), (1.35, 0.14, 2.35), m_trim, h_root, bevel=0.02)
        _box(f"{name}_DoorLeaf", (dx, front_y - 0.03, 1.22), (1.12, 0.12, 2.15), m_door, h_root, bevel=0.02)
        _box(f"{name}_DoorGlass", (dx, front_y - 0.06, 1.72), (0.68, 0.06, 0.75), m_win, h_root, bevel=0.01)
        _part(f"{name}_DoorKnob", "sphere", (dx + 0.40, front_y - 0.11, 1.10), (0.12, 0.12, 0.12), m_gold, h_root)

    if plaque_num is not None:
        plaque_path = TEX_DIR / f"plaque_{int(plaque_num)}.png"
        m_plaque = make_tex_mat(f"Plaque_{plaque_num}", plaque_path, rough=0.45) if plaque_path.exists() else m_gold
        px_loc = (dx + 0.98 if size[0] >= 5.2 else 0.0, front_y - 0.04, 1.88 if with_porch else 1.78)
        _box(f"{name}_PlaqueRim", px_loc, (0.58, 0.06, 0.42), m_gold, h_root, bevel=0.01)
        _box(f"{name}_PlaqueFace", (px_loc[0], px_loc[1] - 0.02, px_loc[2]), (0.50, 0.04, 0.34), m_plaque, h_root, bevel=0.0)

    # Framed multi-pane windows + colored shutters + flower boxes across 1st and 2nd floors
    win_specs = [(hw * 0.36, 1.55), (-hw * 0.38, hh * 0.74), (hw * 0.38, hh * 0.74)]
    for wi, (wx, wz) in enumerate(win_specs):
        _box(f"{name}_WFrm_{wi}", (wx, front_y, wz), (1.18, 0.12, 1.32), m_trim, h_root, bevel=0.02)
        _box(f"{name}_WGlass_{wi}", (wx, front_y - 0.04, wz), (0.94, 0.06, 1.08), m_win, h_root, bevel=0.0)
        _box(f"{name}_WCrsV_{wi}", (wx, front_y - 0.07, wz), (0.07, 0.04, 1.08), m_trim, h_root, bevel=0.0)
        _box(f"{name}_WCrsH_{wi}", (wx, front_y - 0.07, wz), (0.96, 0.04, 0.07), m_trim, h_root, bevel=0.0)
        for sgn, sname in ((-1.0, "L"), (1.0, "R")):
            _box(f"{name}_Shut_{wi}_{sname}", (wx + sgn * 0.74, front_y - 0.02, wz), (0.30, 0.08, 1.28), m_shut, h_root, bevel=0.015)
        _box(f"{name}_FBox_{wi}", (wx, front_y - 0.16, wz - 0.72), (1.10, 0.28, 0.24), m_box, h_root, bevel=0.015)
        _part(f"{name}_FLeaf_{wi}", "sphere", (wx, front_y - 0.18, wz - 0.56), (0.95, 0.28, 0.24), m_leaf, h_root)

    if with_awning:
        m_awn_r = make_pbr_mat("AwningRed", (0.86, 0.22, 0.22, 1.0), rough=0.80, surface="fabric")
        for ai in range(6):
            ax = -hw * 0.55 + ai * (size[0] * 0.11)
            am = m_awn_r if (ai % 2 == 0) else m_trim
            _box(f"{name}_Awn_{ai}", (ax, front_y - 0.55, 2.65), (size[0] * 0.112, 1.15, 0.14), am, h_root, bevel=0.01, rot=(0.36, 0, 0))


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
    m_cord = make_pbr_mat("BuntingCord", (0.88, 0.90, 0.92, 1.0), rough=0.80, surface="fabric")
    palette = [
        make_pbr_mat("FlagRed", (0.94, 0.24, 0.24, 1.0), rough=0.76, surface="fabric"),
        make_pbr_mat("FlagYellow", (0.98, 0.84, 0.20, 1.0), rough=0.76, surface="fabric"),
        make_pbr_mat("FlagBlue", (0.22, 0.56, 0.94, 1.0), rough=0.76, surface="fabric"),
        make_pbr_mat("FlagGreen", (0.24, 0.78, 0.34, 1.0), rough=0.76, surface="fabric"),
        make_pbr_mat("FlagWhite", (0.97, 0.97, 0.98, 1.0), rough=0.76, surface="fabric"),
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
    """Wrap 360-degree storybook town houses, trees, lamps, bunting, fences & hills so ZERO void exists."""
    m_wood = make_pbr_mat(f"{prefix}_BenchWood", (0.50, 0.28, 0.14, 1.0), rough=0.82, surface="wood")
    m_pole = make_pbr_mat(f"{prefix}_LampPole", (0.14, 0.16, 0.20, 1.0), rough=0.68, metallic=0.25, surface="metal")
    m_lamp = make_pbr_mat(f"{prefix}_LampGlow", (1.0, 0.92, 0.62, 1.0), emit_strength=1.10)
    m_fence = make_pbr_mat(f"{prefix}_WhiteFence", (0.95, 0.96, 0.98, 1.0), rough=0.82, surface="wood")
    m_hill = make_pbr_mat(f"{prefix}_RollingHill", (0.30, 0.72, 0.34, 1.0) if not dark_night else (0.18, 0.42, 0.28, 1.0), rough=0.88, surface="stone")
    m_cloud = make_pbr_mat(f"{prefix}_SkyCloud", (0.98, 0.99, 1.0, 1.0), rough=0.95, emit_strength=0.0, surface="fabric")

    # Encircling town buildings across North, NW, NE, West, East & South-flank (0 gaps on any angle!)
    houses = [
        ("V_Cream", (-7.2, 11.4, 0.0), (6.6, 5.4, 6.8), (0.94, 0.92, 0.84, 1.0), (0.24, 0.44, 0.76, 1.0), (0.16, 0.32, 0.68, 1.0), -0.28, False, 4),
        ("V_Mint", (-1.5, 16.5, 0.0), (7.2, 5.8, 6.8), (0.64, 0.86, 0.76, 1.0), (0.82, 0.28, 0.24, 1.0), (0.14, 0.44, 0.24, 1.0), 0.0, True, 3),
        ("V_Rose", (8.6, 11.8, 0.0), (6.4, 5.4, 6.4), (0.94, 0.68, 0.66, 1.0), (0.76, 0.22, 0.22, 1.0), (0.68, 0.18, 0.22, 1.0), 0.34, False, 2),
        ("V_Butter", (12.8, 9.2, 0.0), (6.6, 5.6, 6.6), (0.95, 0.84, 0.48, 1.0), (0.86, 0.42, 0.16, 1.0), (0.18, 0.46, 0.28, 1.0), 1.15, True, 12),
        ("V_Sky", (-13.0, 7.6, 0.0), (6.6, 5.6, 6.4), (0.70, 0.84, 0.96, 1.0), (0.24, 0.38, 0.72, 1.0), (0.18, 0.30, 0.64, 1.0), -1.18, False, 7),
        ("V_Coral", (-13.5, -1.8, 0.0), (6.4, 5.6, 6.0), (0.96, 0.74, 0.68, 1.0), (0.84, 0.32, 0.26, 1.0), (0.18, 0.46, 0.34, 1.0), -1.52, True, 1),
        ("V_Gold", (13.4, -1.4, 0.0), (6.4, 5.6, 6.2), (0.95, 0.86, 0.52, 1.0), (0.24, 0.46, 0.78, 1.0), (0.76, 0.22, 0.22, 1.0), 1.54, False, 4),
        ("V_Sage", (-11.6, -12.5, 0.0), (6.4, 5.4, 6.0), (0.74, 0.88, 0.76, 1.0), (0.78, 0.28, 0.24, 1.0), (0.16, 0.42, 0.24, 1.0), -2.45, False, None),
        ("V_Lav", (11.6, -12.5, 0.0), (6.4, 5.4, 6.0), (0.86, 0.80, 0.96, 1.0), (0.26, 0.42, 0.74, 1.0), (0.18, 0.32, 0.64, 1.0), 2.45, False, None),
        ("V_NorthW", (-18.5, 15.5, 0.0), (7.6, 5.8, 7.6), (0.96, 0.88, 0.78, 1.0), (0.82, 0.34, 0.22, 1.0), (0.20, 0.44, 0.28, 1.0), -0.45, False, None),
        ("V_NorthE", (17.5, 15.5, 0.0), (7.6, 5.8, 7.6), (0.82, 0.92, 0.96, 1.0), (0.24, 0.40, 0.74, 1.0), (0.78, 0.24, 0.26, 1.0), 0.45, False, None),
    ]
    for hname, hloc, hsize, wc, rc, sc, hyaw, haw, hplaque in houses:
        build_pitched_house(
            f"{prefix}_{hname}", root, hloc, hsize, wc, rc, sc,
            yaw=hyaw, with_awning=haw, with_porch=True, plaque_num=hplaque,
        )

    # Market stall on left plaza + colorful overhead street bunting banners
    build_market_stall(f"{prefix}_MarketStall", root, (-7.4, 4.4, 0.0), yaw=0.52)
    build_bunting_string(f"{prefix}_BuntA", root, (-9.2, 2.2, 4.35), (8.6, 4.8, 4.35), sag=0.65, count=12)
    build_bunting_string(f"{prefix}_BuntB", root, (-7.8, 7.6, 4.45), (9.2, 1.2, 4.45), sag=0.70, count=12)
    build_bunting_string(f"{prefix}_BuntC", root, (-9.0, 9.8, 4.55), (8.6, 10.6, 4.55), sag=0.60, count=11)

    # Lush green + cherry blossom trees & floral stone planters clear of front porches
    trees = [
        (-10.8, 6.2, 1.05, False),
        (10.2, 4.4, 1.10, True),
        (-9.6, -5.6, 1.0, False),
        (9.6, -5.4, 1.0, False),
        (2.8, 11.4, 1.15, True),
        (-3.6, 12.6, 1.05, False),
        (16.2, 4.2, 1.20, False),
        (-16.2, 4.2, 1.20, True),
    ]
    for ti, (tx, ty, tsc, tbl) in enumerate(trees):
        build_lush_tree(f"{prefix}_Tree_{ti}", root, (tx, ty, 0.0), scale=tsc, blossom=tbl, with_planter=True)

    for pi, (px, py) in enumerate([(-6.4, -4.6), (6.4, -4.6), (-5.8, 1.2), (5.8, 1.8)]):
        build_flower_planter(f"{prefix}_Planter_{pi}", root, (px, py, 0.0), radius=0.92)

    # Park benches & black iron streetlamps
    for bi, (bx, by, brot) in enumerate([(-6.8, -0.8, 1.57), (6.8, -1.0, -1.57), (4.6, 8.6, 2.4)]):
        _box(f"{prefix}_BenchS_{bi}", (bx, by, 0.50), (0.85, 2.15, 0.12), m_wood, root, bevel=0.02, rot=(0, 0, brot))
        _box(f"{prefix}_BenchB_{bi}", (bx - 0.36 * math.cos(brot), by - 0.36 * math.sin(brot), 0.88), (0.12, 2.15, 0.66), m_wood, root, bevel=0.02, rot=(0, 0, brot))

    for si, (sx, sy) in enumerate([(-8.2, -7.8), (8.2, -7.8), (-8.2, 2.4), (8.2, 2.4), (-6.8, 9.5), (6.8, 9.5)]):
        _box(f"{prefix}_LampBase_{si}", (sx, sy, 0.25), (0.44, 0.44, 0.50), m_pole, root, bevel=0.03)
        _box(f"{prefix}_LampPost_{si}", (sx, sy, 2.15), (0.16, 0.16, 3.8), m_pole, root, bevel=0.02)
        _box(f"{prefix}_LampHead_{si}", (sx, sy, 4.18), (0.50, 0.50, 0.58), m_lamp, root, bevel=0.04)
        pl = bpy.data.lights.new(f"{prefix}_LampPt_{si}", type="POINT")
        pl.energy = 70.0 if dark_night else 32.0
        pl.color = (1.0, 0.90, 0.66)
        pl.use_shadow = False
        plo = bpy.data.objects.new(f"{prefix}_LampPt_{si}", pl)
        bpy.context.collection.objects.link(plo)
        plo.parent = root
        plo.location = (sx, sy, 3.85)

    # White picket fence trim along outer street & distant rolling green hillside ring + clouds
    for fi, fx in enumerate((-11.0, -5.5, 5.5, 11.0)):
        _box(f"{prefix}_FenceF_{fi}", (fx, -9.8, 0.42), (3.8, 0.14, 0.84), m_fence, root, bevel=0.01)

    for hi, ang in enumerate([i * (math.pi / 6.0) for i in range(12)]):
        hr = 34.0 + (hi % 2) * 5.0
        _part(f"{prefix}_Hill_{hi}", "sphere", (hr * math.cos(ang), hr * math.sin(ang), -1.8), (18.0, 14.0, 8.5), m_hill, root)

    for ci, (cx, cy, cz) in enumerate([(-14, 24, 15.5), (8, 28, 17.0), (-2, 32, 16.5), (20, 18, 14.5), (-22, 12, 15.0)]):
        _part(f"{prefix}_CloudA_{ci}", "sphere", (cx, cy, cz), (6.5, 3.2, 2.0), m_cloud, root)
        _part(f"{prefix}_CloudB_{ci}", "sphere", (cx + 1.8, cy, cz + 0.85), (4.0, 2.6, 1.6), m_cloud, root)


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
    """Dense fU74k0avjJY-style sunlit cobblestone Town Square with Star Fountain, Clock Tower, pitched houses & bunting."""
    root = bpy.data.objects.new("TownSquareRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = offset

    m_grass = make_library_pbr_mat("TownGrass", "grass", (0.48, 0.86, 0.44, 1.0), repeat=(14.0, 14.0))
    m_cobble = make_tex_mat("TownCobble", TEX_DIR / "cobblestone.png", rough=0.82, repeat=(12.0, 12.0))
    m_road = make_library_pbr_mat("TownRoadAsphalt", "asphalt", (0.34, 0.36, 0.40, 1.0), repeat=(12.0, 2.0))
    m_sidewalk = make_pbr_mat("TownSidewalkCurb", (0.78, 0.78, 0.80, 1.0), rough=0.82, specular=0.08, surface="stone")
    m_stripe = make_pbr_mat("RoadStripe", (0.96, 0.96, 0.98, 1.0), rough=0.80, specular=0.12, surface="stone")
    m_clock = make_tex_mat("TowerClockTex", TEX_DIR / "clock_face.png", rough=0.78)
    m_gold = make_pbr_mat("TowerGold", (0.86, 0.64, 0.14, 1.0), rough=0.45, metallic=0.30, specular=0.22)
    m_slate = make_pbr_mat("TowerRoofSlate", (0.20, 0.28, 0.52, 1.0), rough=0.80, specular=0.10)
    m_brick = make_pbr_mat("TowerBrick", (0.93, 0.89, 0.82, 1.0), rough=0.84, surface="brick")
    m_dark = make_pbr_mat("TowerHands", (0.08, 0.09, 0.12, 1.0), rough=0.80, specular=0.10)

    # Full sunlit cobblestone plaza floor + sidewalk border + asphalt foreground crosswalk
    _box("T_Grass", (0, 0, -0.50), (110.0, 110.0, 1.0), m_grass, root, bevel=0.0)
    _box("T_Plaza", (0, 2.0, -0.02), (34.0, 34.0, 0.12), m_cobble, root, bevel=0.01)
    _box("T_CurbFront", (0, -9.85, 0.04), (36.0, 0.55, 0.16), m_sidewalk, root, bevel=0.02)
    _box("T_Road", (0, -12.6, 0.0), (90.0, 5.2, 0.12), m_road, root, bevel=0.0)
    for ci in range(-5, 6):
        _box(f"T_Dash_{ci}", (ci * 6.0, -12.6, 0.07), (2.8, 0.28, 0.03), m_stripe, root, bevel=0.0)
    for cw in range(-2, 3):
        _box(f"T_Crosswalk_{cw}", (cw * 1.1, -12.6, 0.075), (0.65, 4.2, 0.03), m_stripe, root, bevel=0.0)

    # Dense 360-degree storybook village perimeter (pitched roofs, shutters, flower boxes, trees, bunting, hills)
    build_dense_village_perimeter(root, "T", dark_night=False)

    # Hero Centerpiece Wishing Star Fountain & Blue/Yellow Floor Stage Pads (well separated so zero character overlap!)
    build_star_fountain("T_Fountain", root, (0.0, 6.4, 0.0))
    build_stage_star_pads("T_StarPads", root, (-1.15, -1.80), (1.30, -1.10))

    # Tall Town Clock Tower rising grandly behind-right of Fountain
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
    """Complete suburban house front + porch + stone walkway + bordered lawn + street for grounded entrances/cuts."""
    root = bpy.data.objects.new("HouseExteriorRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = offset

    m_grass = make_library_pbr_mat("HouseYardGrass", "grass", (0.42, 0.84, 0.38, 1.0), repeat=(12.0, 12.0))
    m_walk = make_tex_mat("HouseYardWalkway", TEX_DIR / "cobblestone.png", rough=0.82, repeat=(3.0, 6.0))
    m_road = make_library_pbr_mat("HouseYardAsphalt", "asphalt", (0.32, 0.34, 0.38, 1.0), repeat=(12.0, 2.0))
    m_sidewalk = make_library_pbr_mat("HouseYardSidewalk", "concrete", (0.86, 0.86, 0.88, 1.0), repeat=(8.0, 1.5))
    m_wall = make_pbr_mat("HouseHeroWall", (0.94, 0.90, 0.80, 1.0), rough=0.84, surface="brick")
    m_roof = make_pbr_mat("HouseHeroRoof", (0.22, 0.40, 0.72, 1.0), rough=0.76, surface="wood")
    m_trim = make_pbr_mat("HouseHeroTrim", (0.96, 0.96, 0.95, 1.0), rough=0.78, surface="wood")
    m_porch = make_pbr_mat("HouseHeroPorchWood", (0.56, 0.36, 0.20, 1.0), rough=0.82, surface="wood")
    m_door = make_pbr_mat("HouseHeroDoor", (0.48, 0.24, 0.14, 1.0), rough=0.78, surface="wood")
    m_win = make_pbr_mat("HouseWinSky", (0.58, 0.84, 0.98, 1.0), rough=0.35, emit_strength=0.45, specular=0.22)
    m_gold = make_pbr_mat("HouseHeroBrass", (0.94, 0.74, 0.18, 1.0), rough=0.40, metallic=0.35, surface="metal")
    m_shut = make_pbr_mat("HouseHeroShutter", (0.16, 0.34, 0.66, 1.0), rough=0.78, surface="wood")
    m_pole = make_pbr_mat("HouseHeroLampPole", (0.14, 0.16, 0.20, 1.0), rough=0.68, metallic=0.25, surface="metal")
    m_lamp = make_pbr_mat("HouseHeroLampGlow", (1.0, 0.92, 0.62, 1.0), emit_strength=1.10)
    m_hill = make_pbr_mat("HouseYardHill", (0.30, 0.72, 0.34, 1.0), rough=0.88, surface="stone")
    m_cloud = make_pbr_mat("HouseYardCloud", (0.98, 0.99, 1.0, 1.0), rough=0.95, emit_strength=0.0, surface="fabric")

    # Full grassy yard + cobblestone entrance path + concrete sidewalk + asphalt curb street
    _box("HE_Grass", (0, 0, -0.50), (110.0, 110.0, 1.0), m_grass, root, bevel=0.0)
    _box("HE_Walkway", (0.0, -1.35, 0.015), (2.2, 6.9, 0.03), m_walk, root, bevel=0.01)
    _box("HE_Sidewalk", (0.0, -5.6, 0.04), (42.0, 1.8, 0.10), m_sidewalk, root, bevel=0.02)
    _box("HE_Road", (0.0, -9.2, 0.0), (90.0, 5.4, 0.08), m_road, root, bevel=0.0)

    # Complete 4-wall hero house centered at (0.0, 7.6, 0.0) with recessed entrance doorway inside real walls!
    hy_c, hh = 7.6, 6.6
    _box("HE_Plinth", (0, hy_c, 0.24), (9.2, 6.0, 0.48), m_sidewalk, root, bevel=0.02)
    # Recessed doorway: Left wall wing, Right wall wing, Header lintel, Back wall, Side walls, Rear foyer alcove
    _box("HE_WallFrontL", (-2.65, 4.72, hh * 0.5), (3.6, 0.30, hh), m_wall, root, bevel=0.03)
    _box("HE_WallFrontR", (2.65, 4.72, hh * 0.5), (3.6, 0.30, hh), m_wall, root, bevel=0.03)
    _box("HE_WallFrontTop", (0.0, 4.72, 4.75), (1.76, 0.30, 3.70), m_wall, root, bevel=0.03)
    _box("HE_FoyerBack", (0.0, 5.85, 1.55), (2.2, 0.20, 3.10), m_sidewalk, root, bevel=0.02)
    _box("HE_WallBack", (0.0, 10.45, hh * 0.5), (8.9, 0.30, hh), m_wall, root, bevel=0.03)
    _box("HE_WallSideL", (-4.40, hy_c, hh * 0.5), (0.30, 5.9, hh), m_wall, root, bevel=0.03)
    _box("HE_WallSideR", (4.40, hy_c, hh * 0.5), (0.30, 5.9, hh), m_wall, root, bevel=0.03)
    _box("HE_BeltTrim", (0, hy_c, hh * 0.52), (9.1, 6.05, 0.18), m_trim, root, bevel=0.01)
    _box("HE_Eaves", (0, hy_c, hh), (9.4, 6.3, 0.20), m_trim, root, bevel=0.02)
    _create_pitched_roof_prism("HE_Roof", 9.6, 6.5, 2.8, (0, hy_c, hh + 0.08), m_roof, root)
    _box("HE_Chimney", (2.8, 8.2, hh + 1.8), (0.85, 0.85, 1.65), m_sidewalk, root, bevel=0.02)

    # Front Porch + Steps + Columns + Railings + Recessed Door Frame & Animated Door Leaf!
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
    m_pq = make_tex_mat("HE_PlaqueTex", plaque_p, rough=0.45) if plaque_p.exists() else m_gold
    _box("HE_PlaqueRim", (1.42, 4.55, 1.88), (0.62, 0.06, 0.44), m_gold, root, bevel=0.01)
    _box("HE_PlaqueFace", (1.42, 4.52, 1.88), (0.54, 0.04, 0.36), m_pq, root, bevel=0.0)

    # Shuttered House Windows
    for wi, (wx, wz) in enumerate([(-2.55, 1.65), (2.55, 1.65), (-2.55, 4.75), (2.55, 4.75)]):
        _box(f"HE_WFrm_{wi}", (wx, 4.56, wz), (1.24, 0.12, 1.38), m_trim, root, bevel=0.02)
        _box(f"HE_WGlass_{wi}", (wx, 4.52, wz), (0.98, 0.06, 1.10), m_win, root, bevel=0.0)
        for sgn, sn in ((-1.0, "L"), (1.0, "R")):
            _box(f"HE_Shut_{wi}_{sn}", (wx + sgn * 0.76, 4.54, wz), (0.30, 0.08, 1.32), m_shut, root, bevel=0.015)

    # Bordering white picket fences (gap in middle for stone walkway!), mailbox, trees & neighboring houses
    for fx in (-7.2, -3.6, 3.6, 7.2):
        _box(f"HE_Fence_{fx:.1f}", (fx, -4.4, 0.44), (3.2, 0.14, 0.88), m_trim, root, bevel=0.01)
    for px in (-1.22, 1.22):
        _box(f"HE_GatePost_{px:.2f}", (px, -4.4, 0.56), (0.22, 0.22, 1.12), m_trim, root, bevel=0.02)
    _box("HE_MailboxPost", (-2.15, -3.55, 0.55), (0.14, 0.14, 1.10), m_porch, root, bevel=0.01)
    _box("HE_MailboxBox", (-2.15, -3.55, 1.16), (0.30, 0.46, 0.28), m_pole, root, bevel=0.03)
    _box("HE_LampPost", (-3.8, -3.4, 2.05), (0.16, 0.16, 4.10), m_pole, root, bevel=0.02)
    _box("HE_LampHead", (-3.8, -3.4, 4.22), (0.50, 0.50, 0.56), m_lamp, root, bevel=0.04)

    build_pitched_house("HE_NeighborL", root, (-12.5, 9.2, 0.0), (6.6, 5.4, 6.4), (0.70, 0.84, 0.96, 1.0), (0.82, 0.28, 0.24, 1.0), (0.16, 0.34, 0.68, 1.0), yaw=-0.18, plaque_num=3)
    build_pitched_house("HE_NeighborR", root, (12.5, 9.2, 0.0), (6.6, 5.4, 6.4), (0.94, 0.68, 0.66, 1.0), (0.24, 0.44, 0.76, 1.0), (0.14, 0.44, 0.24, 1.0), yaw=0.18, plaque_num=2)
    build_lush_tree("HE_TreeL", root, (-6.2, 2.8, 0.0), scale=1.08, blossom=False, with_planter=True)
    build_lush_tree("HE_TreeR", root, (6.2, 2.8, 0.0), scale=1.08, blossom=True, with_planter=True)
    for px, py in [(-2.6, 1.6), (2.6, 1.6)]:
        build_flower_planter(f"HE_Planter_{px:.1f}", root, (px, py, 0.0), radius=0.84)

    for hi, ang in enumerate([i * (math.pi / 6.0) for i in range(12)]):
        hr = 34.0 + (hi % 2) * 5.0
        _part(f"HE_Hill_{hi}", "sphere", (hr * math.cos(ang), hr * math.sin(ang), -1.8), (18.0, 14.0, 8.5), m_hill, root)
    for ci, (cx, cy, cz) in enumerate([(-12, 24, 15.0), (8, 28, 16.5), (-2, 30, 15.8)]):
        _part(f"HE_CloudA_{ci}", "sphere", (cx, cy, cz), (6.5, 3.2, 2.0), m_cloud, root)
        _part(f"HE_CloudB_{ci}", "sphere", (cx + 1.8, cy, cz + 0.85), (4.0, 2.6, 1.6), m_cloud, root)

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

