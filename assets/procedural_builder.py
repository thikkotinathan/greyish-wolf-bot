"""Procedural primitive-shape prop rigs, custom non-human characters, and infinite Roblox universes."""

from __future__ import annotations

import math
from pathlib import Path
import random
import bpy
import bmesh
from mathutils import Euler, Vector

ASSETS_DIR = Path(__file__).resolve().parent
FACES_DIR = ASSETS_DIR / "faces"
TEX_DIR = ASSETS_DIR / "textures"

try:
    from assets.asset_sourcer import import_library_blend_model  # noqa: E402
    from assets.character_builder import (  # noqa: E402
        _assemble_rig_skeleton,
        add_primitive_part,
        build_human_npc,
        create_roblox_cylindrical_head,
        create_uv_box,
        load_image_cached,
        make_library_pbr_mat,
        make_pbr_mat,
        make_tex_mat,
    )
    from assets.environment_builder import (  # noqa: E402
        build_bunting_string,
        build_cozy_kitchen,
        build_cozy_living_room,
        build_dense_village_perimeter,
        build_flower_planter,
        build_house_exterior_lawn,
        build_lush_tree,
        build_market_stall,
        build_pitched_house,
        build_school_hallway,
        build_town_square,
    )
    from assets.bread_dudes_assets import (  # noqa: E402
        PALETTE as BD_PALETTE,
        build_cobblestone_street,
        make_game_plastic_mat,
        scatter_grass_lawn,
    )
except ImportError:
    from asset_sourcer import import_library_blend_model  # noqa: E402
    from character_builder import (  # noqa: E402
        _assemble_rig_skeleton,
        add_primitive_part,
        build_human_npc,
        create_roblox_cylindrical_head,
        create_uv_box,
        load_image_cached,
        make_library_pbr_mat,
        make_pbr_mat,
        make_tex_mat,
    )
    from environment_builder import (  # noqa: E402
        build_bunting_string,
        build_cozy_kitchen,
        build_cozy_living_room,
        build_dense_village_perimeter,
        build_flower_planter,
        build_house_exterior_lawn,
        build_lush_tree,
        build_market_stall,
        build_pitched_house,
        build_school_hallway,
        build_town_square,
    )
    from bread_dudes_assets import (  # noqa: E402
        PALETTE as BD_PALETTE,
        build_cobblestone_street,
        make_game_plastic_mat,
        scatter_grass_lawn,
    )


def measure_hierarchy_bounds(root_obj: bpy.types.Object) -> tuple[float, float, float, float, float, float]:
    """Compute world-space (min_x, max_x, min_y, max_y, min_z, max_z) across all mesh descendants."""
    bpy.context.view_layer.update()
    xs, ys, zs = [], [], []
    objs = [root_obj, *root_obj.children_recursive]
    for obj in objs:
        if obj.type != "MESH" or not obj.bound_box:
            continue
        mw = obj.matrix_world
        for corner in obj.bound_box:
            wc = mw @ Vector(corner)
            xs.append(wc.x)
            ys.append(wc.y)
            zs.append(wc.z)
    if not xs:
        lx, ly, lz = root_obj.location
        return (lx, lx, ly, ly, lz, lz)
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


def _box(name, loc, size, mat, parent=None, bevel=0.025, rot=(0.0, 0.0, 0.0)):
    obj = create_uv_box(name, size, (0.0, 0.0, 0.0), mat, parent=parent, bevel=bevel, atlas_3x2=False)
    obj.location = loc
    obj.rotation_euler = rot
    return obj


def _bezier_cord(
    name: str,
    points: list[tuple[float, float, float]],
    radius: float,
    mat: bpy.types.Material,
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    """Create a smooth 3D Bezier tube curve between points (cables, energy beams, tentacles)."""
    curve = bpy.data.curves.new(name + "_Curve", type="CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 4
    curve.resolution_u = 16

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
    if parent:
        obj.parent = parent
    return obj


def _chalkboard_mat(mat_name: str, label: str, tag: str) -> bpy.types.Material:
    """Render clean high-contrast chalkboard lettering into a PNG texture (zero floating 3D FONT objects)."""
    tex_p = ASSETS_DIR / "textures" / f"chalkboard_{tag}.png"
    if not tex_p.exists():
        from PIL import Image, ImageDraw, ImageFont

        img = Image.new("RGBA", (640, 384), (34, 52, 42, 255))
        d = ImageDraw.Draw(img)
        # Subtle chalk dust smudges & wooden border accent
        for cx in range(40, 620, 90):
            d.line([(cx, 32), (cx + 28, 352)], fill=(42, 62, 50, 255), width=18)
        d.rectangle([10, 10, 630, 374], outline=(205, 215, 208, 120), width=4)
        font = None
        for fp in (ASSETS_DIR / "fonts" / "Montserrat-Black.ttf", Path("C:/Windows/Fonts/ariblk.ttf"), Path("C:/Windows/Fonts/arialbd.ttf")):
            if fp.exists():
                font = ImageFont.truetype(str(fp), 64)
                break
        if font is None:
            font = ImageFont.load_default()
        bbox = d.textbbox((0, 0), label, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        d.text(((640 - tw) // 2, (384 - th) // 2 - 12), label, font=font, fill=(246, 248, 244, 255))
        d.line([(90, 268), (550, 268)], fill=(245, 215, 110, 255), width=8)
        img.save(tex_p)
    return make_tex_mat(mat_name, tex_p, rough=0.88)


# ---------------------------------------------------------------------------
# 1. PROCEDURAL NON-HUMAN & STYLISED ROBLOX CHARACTERS
# ---------------------------------------------------------------------------

CUSTOM_SPECIES = {
    "alien": {
        "skin": (0.24, 0.86, 0.42, 1.0),
        "suit": (0.28, 0.22, 0.68, 1.0),
        "trim": (0.20, 0.94, 0.88, 1.0),
        "eye_glow": (0.15, 1.0, 0.85, 1.0),
        "scale": 0.98,
    },
    "robot": {
        "skin": (0.58, 0.64, 0.72, 1.0),
        "suit": (0.22, 0.26, 0.34, 1.0),
        "trim": (0.96, 0.46, 0.14, 1.0),
        "eye_glow": (0.25, 0.88, 1.0, 1.0),
        "scale": 1.06,
    },
    "ghost": {
        "skin": (0.72, 0.92, 0.98, 1.0),
        "suit": (0.48, 0.76, 0.94, 1.0),
        "trim": (0.90, 0.96, 1.0, 1.0),
        "eye_glow": (0.20, 0.96, 1.0, 1.0),
        "scale": 1.02,
    },
    "monster": {
        "skin": (0.46, 0.24, 0.78, 1.0),
        "suit": (0.18, 0.16, 0.26, 1.0),
        "trim": (0.96, 0.30, 0.42, 1.0),
        "eye_glow": (1.0, 0.78, 0.14, 1.0),
        "scale": 1.12,
    },
}


def build_custom_character(name: str, preset: str = "alien", overrides: dict | None = None) -> dict:
    """Build either a human Roblox NPC or procedural non-human cast member with 3D facial rig."""
    if preset not in CUSTOM_SPECIES:
        return build_human_npc(name, preset, overrides)

    spec = CUSTOM_SPECIES[preset]
    scale = float((overrides or {}).get("scale", spec["scale"]))
    root, pelvis, torso, head, arm_l, arm_r, leg_l, leg_r = _assemble_rig_skeleton(name, scale)

    m_skin = make_pbr_mat(f"{name}_Skin", spec["skin"], rough=0.78, specular=0.14, surface="skin")
    m_suit = make_pbr_mat(f"{name}_Suit", spec["suit"], rough=0.80, specular=0.14, surface="fabric")
    m_trim = make_pbr_mat(f"{name}_Trim", spec["trim"], rough=0.58, metallic=0.22, specular=0.20, surface="metal")
    m_glow = make_pbr_mat(f"{name}_Glow", spec["eye_glow"], rough=0.35, emit_strength=1.45, specular=0.15)
    m_dark = make_pbr_mat(f"{name}_Dark", (0.08, 0.09, 0.12, 1.0), rough=0.82, specular=0.12, surface="fabric")

    create_uv_box(f"{name}_TorsoMesh", (0.86, 0.46, 0.88), (0, 0, 0.44), m_suit, torso, bevel=0.04)
    for side, arm_parent in [("L", arm_l), ("R", arm_r)]:
        create_uv_box(f"{name}_Arm{side}Upper", (0.39, 0.41, 0.36), (0, 0, -0.14), m_trim, arm_parent, bevel=0.03)
        create_uv_box(f"{name}_Arm{side}Low", (0.37, 0.39, 0.52), (0, 0, -0.52), m_skin, arm_parent, bevel=0.035)
    create_uv_box(f"{name}_LegLMesh", (0.39, 0.41, 0.88), (0, 0, -0.44), m_suit, leg_l, bevel=0.035)
    create_uv_box(f"{name}_LegRMesh", (0.39, 0.41, 0.88), (0, 0, -0.44), m_suit, leg_r, bevel=0.035)

    _, face_rig = create_roblox_cylindrical_head(name, spec["skin"], head)

    if preset == "alien":
        # Twin glowing antennae + chest badge + space collar
        for sgn, label in [(-1.0, "R"), (1.0, "L")]:
            add_primitive_part(f"{name}_AntStem_{label}", "cyl", (sgn * 0.18, 0.0, 0.72), (0.045, 0.045, 0.34), (0, sgn * 0.25, 0), m_skin, head)
            add_primitive_part(f"{name}_AntOrb_{label}", "sphere", (sgn * 0.22, 0.0, 0.90), (0.13, 0.13, 0.13), (0, 0, 0), m_glow, head)
        add_primitive_part(f"{name}_Collar", "torus", (0, 0, 0.05), (0.74, 0.74, 0.42), (0, 0, 0), m_trim, head)
        _box(f"{name}_ChestCore", (0, -0.24, 0.52), (0.28, 0.04, 0.20), m_glow, torso, bevel=0.02)

    elif preset == "robot":
        # Friendly stylized Robocat / Bot head trim + pointed ears (leaves front 2D face plate clear!)
        _box(f"{name}_HelmTop", (0, 0.04, 0.56), (0.72, 0.70, 0.22), m_trim, head, bevel=0.04)
        for sgn, label in ((-1.0, "R"), (1.0, "L")):
            add_primitive_part(f"{name}_BotEar_{label}", "cone", (sgn * 0.23, 0.0, 0.78), (0.18, 0.18, 0.30), (0, sgn * 0.18, 0), m_trim, head)
        _box(f"{name}_ChestScreen", (0, -0.24, 0.50), (0.46, 0.05, 0.36), m_glow, torso, bevel=0.02)
        add_primitive_part(f"{name}_BotAnt", "cyl", (0.0, 0.14, 0.80), (0.04, 0.04, 0.32), (-0.18, 0, 0), m_trim, head)
        add_primitive_part(f"{name}_BotBulb", "sphere", (0.0, 0.20, 0.96), (0.11, 0.11, 0.11), (0, 0, 0), m_glow, head)

    elif preset == "ghost":
        add_primitive_part(f"{name}_SpectralHalo", "torus", (0, 0, 0.72), (0.62, 0.62, 0.22), (0.15, 0, 0), m_glow, head)
        _box(f"{name}_HoodTrim", (0, 0.08, 0.42), (0.82, 0.72, 0.58), m_suit, head, bevel=0.08)

    else:  # monster
        for sgn, label in [(-1.0, "R"), (1.0, "L")]:
            add_primitive_part(f"{name}_Horn_{label}", "cone", (sgn * 0.24, -0.02, 0.76), (0.18, 0.18, 0.36), (0.2, sgn * 0.35, 0), m_glow, head)
        for bi in range(3):
            add_primitive_part(f"{name}_BackSpike_{bi}", "cone", (0, 0.28, 0.20 + bi * 0.26), (0.18, 0.18, 0.28), (1.35, 0, 0), m_trim, torso)

    return {
        "name": name,
        "root": root,
        "pelvis": pelvis,
        "torso": torso,
        "head": head,
        "arm_l": arm_l,
        "arm_r": arm_r,
        "leg_l": leg_l,
        "leg_r": leg_r,
        "face_rig": face_rig,
        "prop": None,
        "base_scale": scale,
    }


# ---------------------------------------------------------------------------
# 2. PROCEDURAL ACTION PROP RIGS (1:1 NARRATION INTERACTION)
# ---------------------------------------------------------------------------

def _add_side_table_pedestal(name: str, parent: bpy.types.Object, top_h: float = 0.78, width: float = 1.60, depth: float = 0.90) -> float:
    """Create a full-scale grounded table (width>=1.5m, h=0.78m) WITH paired dining chair (zero tiny footstools!)."""
    tbl_imp = import_library_blend_model("wooden_table", f"{name}_FullTable", target_dims=(0.0, 0.0, top_h), location=(0.0, 0.0, 0.0), parent=parent)
    m_oak = make_pbr_mat(f"TableOak_{name}", (0.50, 0.30, 0.16, 1.0), rough=0.48, specular=0.16, surface="wood")
    m_leg = make_pbr_mat(f"TableLeg_{name}", (0.30, 0.18, 0.11, 1.0), rough=0.52, specular=0.14, surface="wood")
    if tbl_imp is None:
        w = max(1.50, width)
        d = max(0.88, depth)
        top_t = 0.06
        leg_h = top_h - top_t
        _box(f"{name}_TableTop", (0.0, 0.0, top_h - top_t * 0.5), (w, d, top_t), m_oak, parent, bevel=0.02)
        hx = w * 0.42
        hy = d * 0.38
        for lx in (-hx, hx):
            for ly in (-hy, hy):
                _box(f"{name}_TableLeg_{lx:.2f}_{ly:.2f}", (lx, ly, leg_h * 0.5), (0.09, 0.09, leg_h), m_leg, parent, bevel=0.01)

    # Always pair table with a real human-scale grounded chair at +Y behind tabletop
    ch_imp = import_library_blend_model("wooden_chair", f"{name}_PairedChair", target_dims=(0.0, 0.0, 0.90), location=(0.0, 0.70, 0.0), rot_z=math.pi, parent=parent)
    if ch_imp is None:
        cy = 0.68
        _box(f"{name}_ChairSeat", (0.0, cy, 0.43), (0.50, 0.48, 0.06), m_oak, parent, bevel=0.02)
        _box(f"{name}_ChairBack", (0.0, cy + 0.21, 0.68), (0.50, 0.07, 0.46), m_oak, parent, bevel=0.02)
        for chx in (-0.20, 0.20):
            for chy in (cy - 0.19, cy + 0.19):
                _box(f"{name}_ChairLeg_{chx}_{chy}", (chx, chy, 0.20), (0.06, 0.06, 0.40), m_leg, parent, bevel=0.01)
    return top_h


def build_action_prop_rig(
    prop_type: str,
    name: str,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_z: float = 0.0,
    parent: bpy.types.Object | None = None,
    on_surface: bool = False,
) -> dict:
    """Spawn a grounded, tactile procedural prop with named animated sub-parts (min_z=0.0 when floor-mounted)."""
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.location = location
    root.rotation_euler = (0.0, 0.0, rot_z)
    if parent:
        root.parent = parent

    m_white = make_pbr_mat(f"PropWhite_{name}", (0.94, 0.95, 0.97, 1.0), rough=0.78, specular=0.12, surface="plastic")
    m_dark = make_pbr_mat(f"PropDark_{name}", (0.09, 0.10, 0.13, 1.0), rough=0.76, specular=0.14, surface="metal")
    m_metal = make_pbr_mat(f"PropMetal_{name}", (0.72, 0.75, 0.80, 1.0), rough=0.42, metallic=0.38, specular=0.26, surface="metal")
    m_red = make_pbr_mat(f"PropRed_{name}", (0.92, 0.16, 0.16, 1.0), rough=0.68, emit_strength=0.35, specular=0.16, surface="plastic")
    m_green = make_pbr_mat(f"PropGreen_{name}", (0.14, 0.86, 0.34, 1.0), rough=0.68, emit_strength=0.75, specular=0.14, surface="plastic")
    m_cyan = make_pbr_mat(f"PropCyan_{name}", (0.12, 0.84, 1.0, 1.0), rough=0.52, emit_strength=1.05, specular=0.16)
    m_gold = make_pbr_mat(f"PropGold_{name}", (0.96, 0.76, 0.14, 1.0), rough=0.42, metallic=0.40, emit_strength=0.15, surface="metal")
    m_wood = make_pbr_mat(f"PropWood_{name}", (0.56, 0.34, 0.17, 1.0), rough=0.80, specular=0.14, surface="wood")
    m_brick = make_pbr_mat(f"PropBrickWall_{name}", (0.76, 0.74, 0.68, 1.0), rough=0.86, specular=0.10, surface="brick")
    m_wain = make_pbr_mat(f"PropWain_{name}", (0.34, 0.21, 0.13, 1.0), rough=0.80, specular=0.12, surface="wood")

    rig: dict = {
        "root": root,
        "type": prop_type,
        "anim_part": None,
        "fx_parts": [],
        "cord_parts": [],
        "has_wall_surround": True,
        "on_surface": bool(on_surface),
        "cap_rest_z": 0.11,
    }

    if prop_type == "wall_socket_cord":
        # Grounded Industrial Power Breaker Cabinet with vents, gauge, hazard trim, conduit & pullable plug (zero bare grey slabs!)
        m_cab_b = make_pbr_mat(f"PowerCabBlue_{name}", (0.18, 0.34, 0.56, 1.0), rough=0.45, metallic=0.35, surface="metal")
        _box(f"{name}_CabinetPad", (0.0, 0.28, 0.07), (1.16, 0.72, 0.14), m_dark, root, bevel=0.02)
        _box(f"{name}_CabinetBody", (0.0, 0.28, 0.88), (0.98, 0.56, 1.54), m_cab_b, root, bevel=0.04)
        _box(f"{name}_CabinetHazard", (0.0, 0.0, 0.32), (0.96, 0.06, 0.14), m_gold, root, bevel=0.01)
        _box(f"{name}_CabinetCap", (0.0, 0.28, 1.70), (1.06, 0.64, 0.10), m_metal, root, bevel=0.02)
        for vi in range(3):
            _box(f"{name}_Vent_{vi}", (0.0, -0.005, 1.48 - vi * 0.08), (0.58, 0.03, 0.035), m_dark, root, bevel=0.0)
        _box(f"{name}_Plate", (0.0, 0.0, 1.05), (0.48, 0.06, 0.54), m_white, root, bevel=0.02)
        for sx in (-0.08, 0.08):
            _box(f"{name}_Slot_{sx:.2f}", (sx, -0.025, 1.08), (0.045, 0.04, 0.12), m_dark, root, bevel=0.005)
        led = _box(f"{name}_LED", (0.0, -0.03, 1.24), (0.10, 0.03, 0.05), m_green, root, bevel=0.01)

        # Animated Plug Head (local rest z=1.08 so root z=0.0 sits flush on floor!)
        plug = bpy.data.objects.new(f"{name}_PlugHead", None)
        bpy.context.collection.objects.link(plug)
        plug.parent = root
        plug.location = (0.0, -0.09, 1.08)

        _box(f"{name}_PlugBody", (0.0, -0.06, 0.0), (0.28, 0.22, 0.24), m_red, plug, bevel=0.03)
        _box(f"{name}_PlugGrip", (0.0, -0.17, 0.0), (0.20, 0.08, 0.16), m_dark, plug, bevel=0.02)
        for px in (-0.08, 0.08):
            _box(f"{name}_Prong_{px:.2f}", (px, 0.10, 0.0), (0.035, 0.14, 0.08), m_metal, plug, bevel=0.004)
        plug_cord = _bezier_cord(
            f"{name}_PlugTailCord",
            [(0.0, -0.20, 0.0), (0.14, -0.35, -0.45), (0.48, -0.05, -0.95), (0.88, 0.88, -1.04)],
            radius=0.042,
            mat=m_dark,
            parent=plug,
        )
        tower_cord = _bezier_cord(
            f"{name}_TowerFeederCord",
            [(0.88, 0.20, 0.04), (0.95, 1.05, 0.04), (1.30, 1.95, 0.08), (1.45, 2.75, 0.55)],
            radius=0.040,
            mat=m_dark,
            parent=root,
        )
        sparks = []
        spark_rots = [(0.4, 0.2, 0.6), (-0.5, 0.3, -0.4), (0.2, -0.5, 0.9), (-0.3, -0.2, -0.8), (0.6, 0.1, 0.2), (-0.4, 0.4, -0.6)]
        for si in range(6):
            sp = _box(f"{name}_Spark_{si}", (0.0, -0.10, 1.08), (0.045, 0.18, 0.045), m_gold, root, bevel=0.01, rot=spark_rots[si])
            sparks.append(sp)
        rig["anim_part"] = plug
        rig["plug_base_z"] = 1.08
        rig["led"] = led
        rig["cord_parts"] = [plug_cord, tower_cord]
        rig["fx_parts"] = sparks

    elif prop_type == "red_button":
        _box(f"{name}_PedestalBase", (0, 0, 0.06), (0.68, 0.68, 0.12), m_metal, root, bevel=0.02)
        _box(f"{name}_Pedestal", (0, 0, 0.51), (0.52, 0.52, 0.78), m_dark, root, bevel=0.04)
        _box(f"{name}_Collar", (0, 0, 0.94), (0.44, 0.44, 0.08), m_metal, root, bevel=0.02)
        cap = add_primitive_part(f"{name}_BtnCap", "cyl", (0, 0, 1.03), (0.34, 0.34, 0.14), (0, 0, 0), m_red, root, bevel=0.02)
        rig["anim_part"] = cap
        rig["cap_rest_z"] = 1.03

    elif prop_type == "lever":
        _box(f"{name}_BasePlinth", (0, 0, 0.42), (0.54, 0.54, 0.84), m_wood, root, bevel=0.03)
        _box(f"{name}_Base", (0, 0, 0.91), (0.44, 0.44, 0.14), m_dark, root, bevel=0.03)
        piv = bpy.data.objects.new(f"{name}_LeverPivot", None)
        bpy.context.collection.objects.link(piv)
        piv.parent = root
        piv.location = (0, 0, 0.98)
        add_primitive_part(f"{name}_Shaft", "cyl", (0, 0, 0.34), (0.065, 0.065, 0.68), (0, 0, 0), m_metal, piv)
        add_primitive_part(f"{name}_Knob", "sphere", (0, 0, 0.70), (0.18, 0.18, 0.18), (0, 0, 0), m_red, piv)
        rig["anim_part"] = piv

    elif prop_type == "door":
        # Grounded stone threshold + full left/right flanking walls & header lintel so doors NEVER float in mid-air!
        _box(f"{name}_Threshold", (0, 0, 0.03), (3.60, 0.42, 0.06), m_metal, root, bevel=0.01)
        _box(f"{name}_WallSideL", (-1.34, 0, 1.62), (0.94, 0.24, 3.24), m_brick, root, bevel=0.02)
        _box(f"{name}_WallSideR", (1.34, 0, 1.62), (0.94, 0.24, 3.24), m_brick, root, bevel=0.02)
        _box(f"{name}_WainSideL", (-1.34, -0.02, 0.64), (0.92, 0.27, 1.24), m_wain, root, bevel=0.01)
        _box(f"{name}_WainSideR", (1.34, -0.02, 0.64), (0.92, 0.27, 1.24), m_wain, root, bevel=0.01)
        _box(f"{name}_WallHeader", (0, 0, 2.98), (1.76, 0.24, 0.52), m_brick, root, bevel=0.02)
        _box(f"{name}_FrameL", (-0.80, 0, 1.36), (0.14, 0.28, 2.72), m_dark, root, bevel=0.02)
        _box(f"{name}_FrameR", (0.80, 0, 1.36), (0.14, 0.28, 2.72), m_dark, root, bevel=0.02)
        _box(f"{name}_FrameTop", (0, 0, 2.66), (1.74, 0.28, 0.16), m_dark, root, bevel=0.02)
        piv = bpy.data.objects.new(f"{name}_DoorHinge", None)
        bpy.context.collection.objects.link(piv)
        piv.parent = root
        piv.location = (-0.72, 0, 0.04)
        _box(f"{name}_Panel", (0.72, 0, 1.30), (1.42, 0.12, 2.52), m_wood, piv, bevel=0.025)
        _box(f"{name}_PanelTrim", (0.72, -0.04, 1.62), (0.98, 0.06, 1.10), m_wain, piv, bevel=0.01)
        _box(f"{name}_Handle", (1.28, -0.09, 1.14), (0.14, 0.08, 0.06), m_gold, piv, bevel=0.01)
        rig["anim_part"] = piv
        rig["has_wall_surround"] = True

    elif prop_type == "phone":
        base_z = 0.0 if on_surface else _add_side_table_pedestal(name, root, top_h=0.84, width=0.68, depth=0.56)
        _box(f"{name}_Dock", (0, 0.02, base_z + 0.04), (0.34, 0.20, 0.08), m_metal, root, bevel=0.015)
        _box(f"{name}_Body", (0, 0, base_z + 0.28), (0.24, 0.04, 0.44), m_dark, root, bevel=0.02, rot=(-0.22, 0, 0))
        scr = _box(f"{name}_Screen", (0, -0.022, base_z + 0.28), (0.20, 0.02, 0.36), m_cyan, root, bevel=0.005, rot=(-0.22, 0, 0))
        rig["anim_part"] = scr

    elif prop_type == "laptop":
        base_z = 0.0 if on_surface else _add_side_table_pedestal(name, root, top_h=0.84, width=1.18, depth=0.78)
        _box(f"{name}_Pad", (0.38, -0.06, base_z + 0.01), (0.28, 0.24, 0.02), m_cyan, root, bevel=0.005)
        _box(f"{name}_Base", (-0.06, -0.02, base_z + 0.025), (0.64, 0.44, 0.04), m_metal, root, bevel=0.015)
        _box(f"{name}_Keyboard", (-0.06, -0.04, base_z + 0.048), (0.54, 0.24, 0.015), m_dark, root, bevel=0.005)
        scr = _box(f"{name}_Monitor", (-0.06, 0.18, base_z + 0.27), (0.64, 0.035, 0.42), m_dark, root, bevel=0.015, rot=(-0.15, 0, 0))
        _box(f"{name}_ScreenGlow", (-0.06, 0.155, base_z + 0.27), (0.56, 0.02, 0.34), m_cyan, root, bevel=0.005, rot=(-0.15, 0, 0))
        rig["anim_part"] = scr

    elif prop_type == "folder":
        base_z = 0.0 if on_surface else _add_side_table_pedestal(name, root, top_h=0.84, width=1.05, depth=0.72)
        m_manila = make_pbr_mat(f"PropManila_{name}", (0.94, 0.80, 0.50, 1.0), rough=0.86, surface="wood")
        _box(f"{name}_FolderCover", (0, 0, base_z + 0.02), (0.52, 0.38, 0.03), m_manila, root, bevel=0.01, rot=(0, 0, 0.08))
        _box(f"{name}_FilePaper", (0.02, -0.01, base_z + 0.04), (0.44, 0.32, 0.015), m_white, root, bevel=0.005, rot=(0, 0, 0.04))
        _box(f"{name}_CaseTab", (-0.16, 0.18, base_z + 0.04), (0.14, 0.06, 0.02), m_red, root, bevel=0.005)
        rig["anim_part"] = root

    elif prop_type == "coffee_cup":
        base_z = 0.0 if on_surface else _add_side_table_pedestal(name, root, top_h=0.84, width=0.84, depth=0.68)
        m_brew = make_pbr_mat(f"PropCoffee_{name}", (0.20, 0.10, 0.05, 1.0), rough=0.25, specular=0.28)
        add_primitive_part(f"{name}_Saucer", "cyl", (0, 0, base_z + 0.015), (0.34, 0.34, 0.03), (0, 0, 0), m_white, root, bevel=0.008)
        add_primitive_part(f"{name}_Mug", "cyl", (0, 0, base_z + 0.14), (0.20, 0.20, 0.24), (0, 0, 0), m_white, root, bevel=0.015)
        add_primitive_part(f"{name}_Brew", "cyl", (0, 0, base_z + 0.25), (0.17, 0.17, 0.02), (0, 0, 0), m_brew, root)
        add_primitive_part(f"{name}_MugHandle", "torus", (0.12, 0, base_z + 0.14), (0.12, 0.12, 0.04), (math.pi * 0.5, 0, 0), m_white, root)
        rig["anim_part"] = root

    elif prop_type == "bell":
        _box(f"{name}_BellPostBase", (0, 0, 0.10), (0.64, 0.64, 0.20), m_dark, root, bevel=0.03)
        _box(f"{name}_BellPost", (0, 0, 0.85), (0.16, 0.16, 1.40), m_wood, root, bevel=0.02)
        _box(f"{name}_BellBeam", (0, -0.18, 1.56), (0.18, 0.58, 0.14), m_wood, root, bevel=0.02)
        bell = add_primitive_part(f"{name}_BrassBell", "cone", (0, -0.34, 1.30), (0.42, 0.42, 0.44), (0, 0, 0), m_gold, root)
        rig["anim_part"] = bell

    elif prop_type == "laser_blaster":
        _box(f"{name}_Barrel", (0, -0.18, 0.96), (0.14, 0.56, 0.16), m_dark, root, bevel=0.025)
        _box(f"{name}_Grip", (0, 0.02, 0.80), (0.11, 0.13, 0.24), m_metal, root, bevel=0.02, rot=(0.25, 0, 0))
        _box(f"{name}_Coil", (0, -0.26, 0.96), (0.16, 0.14, 0.18), m_cyan, root, bevel=0.02)
        bolt = _box(f"{name}_Bolt", (0, -0.55, 0.96), (0.08, 0.45, 0.08), m_red, root, bevel=0.01)
        _add_side_table_pedestal(f"{name}_Rack", root, top_h=0.72, width=0.58, depth=0.48)
        rig["anim_part"] = bolt

    elif prop_type == "food_plate":
        base_z = 0.0 if on_surface else _add_side_table_pedestal(name, root, top_h=0.84, width=0.82, depth=0.68)
        add_primitive_part(f"{name}_Plate", "cyl", (0, 0, base_z + 0.02), (0.48, 0.48, 0.04), (0, 0, 0), m_white, root, bevel=0.01)
        _box(f"{name}_Toast", (0, 0, base_z + 0.07), (0.24, 0.24, 0.06), m_wood, root, bevel=0.015)
        _box(f"{name}_Butter", (0.02, 0.02, base_z + 0.11), (0.08, 0.08, 0.03), m_gold, root, bevel=0.005)
        rig["anim_part"] = root

    elif prop_type == "vehicle":
        _box(f"{name}_Chassis", (0, 0, 0.42), (2.4, 1.35, 0.55), m_red, root, bevel=0.05)
        _box(f"{name}_Cab", (-0.15, 0, 0.87), (1.3, 1.22, 0.50), m_cyan, root, bevel=0.05)
        for wx in (-0.85, 0.85):
            for wy in (-0.72, 0.72):
                add_primitive_part(f"{name}_Wheel_{wx}_{wy}", "cyl", (wx, wy, 0.26), (0.52, 0.52, 0.20), (math.pi * 0.5, 0, 0), m_dark, root)
        rig["anim_part"] = root

    elif prop_type in ("chalkboard_toast", "chalkboard_quiz"):
        tag = "toast" if "toast" in prop_type else "quiz"
        label = "EAT YOUR TOAST" if tag == "toast" else "POP QUIZ!"
        m_slate_tex = _chalkboard_mat(f"PropSlateTex_{tag}", label, tag)
        _box(f"{name}_StandBase", (0, 0, 0.05), (1.10, 0.48, 0.10), m_wood, root, bevel=0.02)
        for lx in (-0.42, 0.42):
            _box(f"{name}_StandLeg_{lx:.2f}", (lx, 0, 0.62), (0.10, 0.10, 1.10), m_wood, root, bevel=0.01)
        _box(f"{name}_Frame", (0, 0, 1.22), (1.42, 0.08, 0.92), m_wood, root, bevel=0.025)
        _box(f"{name}_Slate", (0, -0.025, 1.22), (1.26, 0.05, 0.76), m_slate_tex, root, bevel=0.0)
        rig["anim_part"] = root

    elif prop_type == "alarm_clock":
        base_z = 0.0 if on_surface else _add_side_table_pedestal(name, root, top_h=0.78, width=1.60, depth=0.90)
        clk_imp = import_library_blend_model("alarm_clock", f"{name}_BlendClock", target_dims=(0.0, 0.0, 0.34), location=(0.0, -0.08, base_z), parent=root)
        if clk_imp is not None:
            rig["anim_part"] = clk_imp["root"]
            rig["clock_parts"] = clk_imp.get("sub_parts") or {}
        else:
            add_primitive_part(f"{name}_ClockBody", "cyl", (0, -0.08, base_z + 0.18), (0.36, 0.18, 0.36), (math.pi * 0.5, 0, 0), m_red, root, bevel=0.02)
            _box(f"{name}_ClockFace", (0, -0.18, base_z + 0.18), (0.26, 0.02, 0.26), m_white, root, bevel=0.01)
            for sx in (-0.14, 0.14):
                add_primitive_part(f"{name}_Bell_{sx:.2f}", "sphere", (sx, -0.08, base_z + 0.38), (0.14, 0.14, 0.10), (0, 0, 0), m_gold, root)
            c_hr = _box(f"{name}_HourHand", (0, -0.195, base_z + 0.18), (0.025, 0.02, 0.09), m_dark, root, bevel=0.0)
            c_min = _box(f"{name}_MinHand", (0, -0.200, base_z + 0.18), (0.02, 0.02, 0.13), m_dark, root, bevel=0.0)
            rig["anim_part"] = root
            rig["clock_parts"] = {"hour_hand": c_hr, "minute_hand": c_min}

    elif prop_type == "smoke_plume":
        m_smk_d = make_pbr_mat(f"PropSmokeDark_{name}", (0.28, 0.30, 0.34, 1.0), rough=0.98, specular=0.01, surface="plaster")
        m_smk_g = make_pbr_mat(f"PropSmokeGray_{name}", (0.50, 0.52, 0.56, 1.0), rough=0.98, specular=0.01, surface="plaster")
        puffs = []
        # Grounded low drifting floor smoke wisps (non-glossy soft ash clusters, never tall glossy spheres)
        _box(f"{name}_BaseSheet", (0.0, 0.0, 0.03), (1.85, 1.25, 0.05), m_smk_d, root, bevel=0.02)
        puff_specs = [
            (-0.52, -0.20, 0.16, 0.36, True), (-0.18, -0.12, 0.22, 0.42, False), (0.24, -0.18, 0.18, 0.38, True),
            (0.56, -0.10, 0.15, 0.32, False), (-0.36, 0.16, 0.30, 0.40, False), (0.06, 0.14, 0.36, 0.44, True),
            (0.42, 0.18, 0.28, 0.34, False), (-0.14, -0.26, 0.48, 0.38, False), (0.18, -0.06, 0.62, 0.36, True),
            (-0.30, 0.04, 0.78, 0.32, False), (0.02, -0.04, 0.92, 0.28, True),
        ]
        for pi, (px, py, pz, ps, dk) in enumerate(puff_specs):
            pf = add_primitive_part(f"{name}_Puff_{pi}", "sphere", (px, py, pz), (ps * 1.35, ps * 1.15, ps * 0.68), (0, 0, 0), m_smk_d if dk else m_smk_g, root, smooth=True)
            puffs.append(pf)
        rig["fx_parts"] = puffs
        rig["anim_part"] = root

    elif prop_type == "floor_hatch":
        # Hollow steel cellar hatch curb (4 perimeter beams around real recessed pit) + back-hinged (+Y) lid + glowing pit & gold ladder rungs
        m_pit_glow = make_pbr_mat(f"PropPitGlow_{name}", (0.98, 0.72, 0.26, 1.0), emit_strength=1.15)
        _box(f"{name}_CurbN", (0.0, 0.56, 0.065), (1.32, 0.18, 0.13), m_dark, root, bevel=0.02)
        _box(f"{name}_CurbS", (0.0, -0.56, 0.065), (1.32, 0.18, 0.13), m_dark, root, bevel=0.02)
        _box(f"{name}_CurbL", (-0.56, 0.0, 0.065), (0.18, 1.00, 0.13), m_dark, root, bevel=0.02)
        _box(f"{name}_CurbR", (0.56, 0.0, 0.065), (0.18, 1.00, 0.13), m_dark, root, bevel=0.02)
        _box(f"{name}_PitInterior", (0.0, 0.0, 0.025), (0.96, 0.96, 0.035), m_pit_glow, root, bevel=0.0)
        for ri in range(4):
            _box(f"{name}_PitRung_{ri}", (0.0, -0.32 + ri * 0.21, 0.068), (0.68, 0.075, 0.05), m_gold, root, bevel=0.01)
        piv = bpy.data.objects.new(f"{name}_HatchHinge", None)
        bpy.context.collection.objects.link(piv)
        piv.parent = root
        piv.location = (0.0, 0.56, 0.13)
        _box(f"{name}_Lid", (0.0, -0.56, 0.03), (1.12, 1.12, 0.06), m_metal, piv, bevel=0.02)
        _box(f"{name}_LatchBar", (0.0, -0.96, 0.07), (0.38, 0.10, 0.05), m_gold, piv, bevel=0.01)
        rig["anim_part"] = piv

    elif prop_type == "iron_gate":
        # Twin wrought-iron courtyard gates + heavy brick pillars + burst sparks FX
        for sx in (-1.55, 1.55):
            _box(f"{name}_Post_{sx:.2f}", (sx, 0.0, 1.35), (0.56, 0.56, 2.70), m_brick, root, bevel=0.03)
            _box(f"{name}_PostCap_{sx:.2f}", (sx, 0.0, 2.76), (0.66, 0.66, 0.14), m_metal, root, bevel=0.02)
        _box(f"{name}_Threshold", (0.0, 0.0, 0.04), (3.40, 0.45, 0.08), m_dark, root, bevel=0.01)
        piv_l = bpy.data.objects.new(f"{name}_GateHingeL", None)
        piv_r = bpy.data.objects.new(f"{name}_GateHingeR", None)
        bpy.context.collection.objects.link(piv_l)
        bpy.context.collection.objects.link(piv_r)
        piv_l.parent, piv_r.parent = root, root
        piv_l.location, piv_r.location = (-1.26, 0.0, 0.08), (1.26, 0.0, 0.08)
        for piv, sgn in ((piv_l, 1.0), (piv_r, -1.0)):
            _box(f"{name}_BotBar_{sgn:.0f}", (sgn * 0.62, 0, 0.18), (1.22, 0.08, 0.12), m_dark, piv, bevel=0.01)
            _box(f"{name}_TopBar_{sgn:.0f}", (sgn * 0.62, 0, 2.22), (1.22, 0.08, 0.12), m_dark, piv, bevel=0.01)
            for bi in range(4):
                bx = sgn * (0.14 + bi * 0.30)
                _box(f"{name}_Bar_{sgn:.0f}_{bi}", (bx, 0, 1.24), (0.07, 0.07, 2.24), m_metal, piv, bevel=0.01)
        sparks = [_box(f"{name}_GateSpark_{si}", (0.0, -0.08, 1.15), (0.06, 0.22, 0.06), m_gold, root, bevel=0.01, rot=(0.4 * si, 0.3, 0.5 * si)) for si in range(6)]
        rig["anim_part"] = piv_l
        rig["gate_r"] = piv_r
        rig["fx_parts"] = sparks

    elif prop_type == "dog_pet":
        m_fur = make_pbr_mat(f"PropDogFur_{name}", (0.82, 0.56, 0.24, 1.0), rough=0.76, surface="hair")
        m_blue = make_pbr_mat(f"PropDogCollar_{name}", (0.18, 0.46, 0.88, 1.0), rough=0.62, surface="fabric")
        for px in (-0.13, 0.13):
            for py in (-0.19, 0.19):
                _box(f"{name}_DogPaw_{px:.2f}_{py:.2f}", (px, py, 0.10), (0.11, 0.11, 0.20), m_fur, root, bevel=0.02)
        _box(f"{name}_DogBody", (0, 0, 0.30), (0.36, 0.58, 0.30), m_fur, root, bevel=0.04)
        _box(f"{name}_DogCollar", (0, -0.19, 0.36), (0.34, 0.14, 0.08), m_blue, root, bevel=0.015)
        _box(f"{name}_DogHead", (0, -0.26, 0.50), (0.36, 0.32, 0.30), m_fur, root, bevel=0.04)
        _box(f"{name}_DogMuzzle", (0, -0.44, 0.44), (0.20, 0.14, 0.14), m_fur, root, bevel=0.03)
        add_primitive_part(f"{name}_DogNose", "sphere", (0, -0.52, 0.47), (0.07, 0.05, 0.05), (0, 0, 0), m_dark, root)
        for sx in (-0.17, 0.17):
            _box(f"{name}_DogEar_{sx:.2f}", (sx, -0.24, 0.48), (0.07, 0.14, 0.22), m_dark, root, bevel=0.02, rot=(0, sx * 0.4, 0))
            add_primitive_part(f"{name}_DogEye_{sx:.2f}", "sphere", (sx * 0.55, -0.42, 0.54), (0.06, 0.03, 0.07), (0, 0, 0), m_dark, root)
        _bezier_cord(f"{name}_DogTail", [(0, 0.28, 0.36), (0.03, 0.42, 0.50), (0.0, 0.46, 0.64)], radius=0.042, mat=m_fur, parent=root)
        rig["anim_part"] = root

    elif prop_type == "golden_mic":
        add_primitive_part(f"{name}_StandBase", "cyl", (0, 0, 0.04), (0.38, 0.38, 0.08), (0, 0, 0), m_dark, root)
        add_primitive_part(f"{name}_StandPole", "cyl", (0, 0, 0.72), (0.055, 0.055, 1.36), (0, 0, 0), m_metal, root)
        add_primitive_part(f"{name}_MicHead", "sphere", (0, -0.06, 1.44), (0.20, 0.20, 0.22), (0, 0, 0), m_gold, root)
        _box(f"{name}_AmpBox", (0.55, 0.22, 0.34), (0.68, 0.50, 0.68), m_dark, root, bevel=0.03)
        _box(f"{name}_AmpCone", (0.55, -0.04, 0.34), (0.44, 0.04, 0.44), m_gold, root, bevel=0.02)
        rig["anim_part"] = root

    elif prop_type == "beam_stream":
        orbs = []
        _bezier_cord(
            f"{name}_StreamArc",
            [(-1.2, -3.5, 1.8), (-0.4, -1.5, 2.4), (0.0, 0.0, 1.55)],
            radius=0.045,
            mat=m_cyan,
            parent=root,
        )
        for oi in range(5):
            o = add_primitive_part(f"{name}_WordOrb_{oi}", "sphere", (0, -oi * 0.8, 1.8), (0.22, 0.22, 0.22), (0, 0, 0), m_gold, root)
            orbs.append(o)
        rig["fx_parts"] = orbs
        rig["anim_part"] = root

    elif prop_type == "lock_jaw_chip":
        add_primitive_part(f"{name}_ChipDisc", "cyl", (0, 0, 0.08), (0.18, 0.18, 0.06), (math.pi * 0.5, 0, 0), m_cyan, root)
        _box(f"{name}_LockPad", (0.28, 0, 0.13), (0.24, 0.09, 0.26), m_red, root, bevel=0.02)
        rig["anim_part"] = root

    elif prop_type == "spaceship_console":
        _box(f"{name}_ConsoleBase", (0, 0, 0.52), (1.9, 0.85, 1.04), m_dark, root, bevel=0.04)
        _box(f"{name}_ScreenAngled", (0, -0.08, 1.15), (1.65, 0.10, 0.62), m_cyan, root, bevel=0.02, rot=(-0.45, 0, 0))
        rig["anim_part"] = root

    elif prop_type == "giant_ruler":
        _box(f"{name}_YardStick", (0, 0, 1.8), (0.48, 0.10, 3.6), m_gold, root, bevel=0.02)
        for ti in range(8):
            _box(f"{name}_Tick_{ti}", (-0.12, -0.06, 0.3 + ti * 0.42), (0.22, 0.03, 0.04), m_dark, root, bevel=0.0)
        rig["anim_part"] = root

    elif prop_type == "treasure_gold":
        base_z = 0.0 if on_surface else _add_side_table_pedestal(name, root, top_h=0.84, width=0.82, depth=0.68)
        for gi, (gx, gz) in enumerate([(-0.22, base_z + 0.07), (0.22, base_z + 0.07), (0.0, base_z + 0.21)]):
            _box(f"{name}_GoldBar_{gi}", (gx, 0, gz), (0.36, 0.20, 0.14), m_gold, root, bevel=0.02)
        rig["anim_part"] = root

    elif prop_type == "bicycle":
        m_basket = make_pbr_mat(f"PropBasket_{name}", (0.92, 0.78, 0.44, 1.0), rough=0.84, surface="wood")
        for wx in (-0.52, 0.52):
            add_primitive_part(f"{name}_Wheel_{wx:.2f}", "torus", (wx, 0.0, 0.34), (0.64, 0.64, 0.20), (math.pi * 0.5, 0, 0), m_dark, root)
            add_primitive_part(f"{name}_Rim_{wx:.2f}", "cyl", (wx, 0.0, 0.34), (0.50, 0.50, 0.04), (math.pi * 0.5, 0, 0), m_metal, root)
        _box(f"{name}_FrameLow", (0.0, 0.0, 0.46), (0.96, 0.07, 0.07), m_red, root, bevel=0.01, rot=(0, -0.22, 0))
        _box(f"{name}_ForkF", (0.44, 0.0, 0.56), (0.07, 0.07, 0.56), m_red, root, bevel=0.01, rot=(0, 0.24, 0))
        _box(f"{name}_SeatPost", (-0.28, 0.0, 0.62), (0.07, 0.07, 0.54), m_metal, root, bevel=0.01)
        _box(f"{name}_Seat", (-0.30, 0.0, 0.90), (0.24, 0.15, 0.07), m_wood, root, bevel=0.02)
        _box(f"{name}_HandleBar", (0.38, 0.0, 0.88), (0.08, 0.52, 0.07), m_metal, root, bevel=0.01)
        _box(f"{name}_Basket", (0.52, 0.0, 0.72), (0.26, 0.36, 0.22), m_basket, root, bevel=0.02)
        rig["anim_part"] = root

    elif prop_type == "gift_box":
        _box(f"{name}_Box", (0, 0, 0.26), (0.54, 0.54, 0.52), m_cyan, root, bevel=0.03)
        _box(f"{name}_RibX", (0, 0, 0.26), (0.57, 0.12, 0.54), m_gold, root, bevel=0.01)
        _box(f"{name}_RibY", (0, 0, 0.26), (0.12, 0.57, 0.54), m_gold, root, bevel=0.01)
        _box(f"{name}_Bow", (0, 0, 0.56), (0.30, 0.15, 0.10), m_red, root, bevel=0.02)
        rig["anim_part"] = root

    elif prop_type in ("cat_pet", "ginger_cat"):
        is_ginger = (prop_type == "ginger_cat")
        coat_rgba = (0.90, 0.48, 0.14, 1.0) if is_ginger else (0.14, 0.16, 0.24, 1.0)
        eye_mat = m_green if is_ginger else m_cyan
        m_cat = make_pbr_mat(f"PropCat_{name}", coat_rgba, rough=0.76, surface="hair")
        m_pink = make_pbr_mat(f"PropCatPink_{name}", (0.96, 0.58, 0.66, 1.0), rough=0.72, surface="skin")
        for px in (-0.12, 0.12):
            for py in (-0.18, 0.18):
                _box(f"{name}_Paw_{px:.2f}_{py:.2f}", (px, py, 0.08), (0.10, 0.12, 0.16), m_cat, root, bevel=0.02)
        _box(f"{name}_CatBody", (0, 0, 0.28), (0.34, 0.54, 0.28), m_cat, root, bevel=0.04)
        _box(f"{name}_CatCollar", (0, -0.18, 0.34), (0.32, 0.14, 0.08), m_red if not is_ginger else m_cyan, root, bevel=0.015)
        add_primitive_part(f"{name}_CatTag", "sphere", (0, -0.26, 0.32), (0.07, 0.05, 0.07), (0, 0, 0), m_gold, root)
        _box(f"{name}_CatHead", (0, -0.25, 0.48), (0.34, 0.30, 0.30), m_cat, root, bevel=0.04)
        add_primitive_part(f"{name}_CatNose", "sphere", (0, -0.41, 0.45), (0.06, 0.04, 0.045), (0, 0, 0), m_pink, root)
        for sx in (-0.11, 0.11):
            add_primitive_part(f"{name}_Ear_{sx:.2f}", "cone", (sx, -0.25, 0.68), (0.11, 0.11, 0.18), (0, 0, 0), m_cat, root)
            add_primitive_part(f"{name}_EarIn_{sx:.2f}", "cone", (sx, -0.27, 0.67), (0.06, 0.06, 0.11), (0, 0, 0), m_pink, root)
            add_primitive_part(f"{name}_Eye_{sx:.2f}", "sphere", (sx * 0.72, -0.40, 0.51), (0.065, 0.03, 0.075), (0, 0, 0), eye_mat, root)
        _bezier_cord(
            f"{name}_Tail",
            [(0.0, 0.26, 0.32), (0.02, 0.42, 0.46), (-0.04, 0.46, 0.68)],
            radius=0.038,
            mat=m_cat,
            parent=root,
        )
        rig["anim_part"] = root

    elif prop_type == "suitcase":
        m_case = make_pbr_mat(f"PropSuit_{name}", (0.18, 0.36, 0.56, 1.0), rough=0.64, specular=0.18, surface="plastic")
        m_strap = make_pbr_mat(f"PropStrap_{name}", (0.44, 0.24, 0.12, 1.0), rough=0.80, surface="wood")
        for wx in (-0.22, 0.22):
            for wy in (-0.11, 0.11):
                add_primitive_part(f"{name}_Wheel_{wx:.2f}_{wy:.2f}", "cyl", (wx, wy, 0.04), (0.08, 0.08, 0.05), (0, math.pi * 0.5, 0), m_dark, root)
        _box(f"{name}_CaseBody", (0.0, 0.0, 0.40), (0.58, 0.28, 0.64), m_case, root, bevel=0.04)
        for sx in (-0.16, 0.16):
            _box(f"{name}_Strap_{sx:.2f}", (sx, 0.0, 0.40), (0.07, 0.30, 0.65), m_strap, root, bevel=0.01)
            _box(f"{name}_Latch_{sx:.2f}", (sx, -0.15, 0.56), (0.09, 0.04, 0.07), m_gold, root, bevel=0.01)
        _box(f"{name}_HandlePoleL", (-0.10, 0.0, 0.86), (0.035, 0.035, 0.36), m_metal, root, bevel=0.005)
        _box(f"{name}_HandlePoleR", (0.10, 0.0, 0.86), (0.035, 0.035, 0.36), m_metal, root, bevel=0.005)
        _box(f"{name}_Grip", (0.0, 0.0, 1.04), (0.26, 0.055, 0.055), m_dark, root, bevel=0.015)
        _box(f"{name}_Sticker", (0.02, -0.145, 0.36), (0.16, 0.02, 0.12), m_gold, root, bevel=0.005, rot=(0, 0.18, 0))
        rig["anim_part"] = root

    elif prop_type == "ladder":
        m_lad = make_pbr_mat(f"PropLad_{name}", (0.62, 0.38, 0.18, 1.0), rough=0.80, surface="wood")
        for sx in (-0.28, 0.28):
            _box(f"{name}_Rail_{sx:.2f}", (sx, 0.0, 1.15), (0.08, 0.10, 2.30), m_lad, root, bevel=0.015, rot=(0.14, 0, 0))
        for ri in range(6):
            rz = 0.30 + ri * 0.36
            ry = math.sin(0.14) * (rz - 1.15)
            _box(f"{name}_Rung_{ri}", (0.0, -ry, rz), (0.56, 0.06, 0.06), m_metal, root, bevel=0.01)
        rig["anim_part"] = root

    elif prop_type == "book":
        base_z = 0.0 if on_surface else _add_side_table_pedestal(name, root, top_h=0.84, width=0.86, depth=0.70)
        m_cover = make_pbr_mat(f"PropBookCov_{name}", (0.56, 0.12, 0.16, 1.0), rough=0.78, surface="fabric")
        m_pages = make_pbr_mat(f"PropBookPg_{name}", (0.95, 0.92, 0.84, 1.0), rough=0.86, surface="fabric")
        _box(f"{name}_BookBot", (0.0, 0.0, base_z + 0.015), (0.34, 0.44, 0.03), m_cover, root, bevel=0.005)
        _box(f"{name}_BookPages", (0.01, 0.0, base_z + 0.055), (0.30, 0.40, 0.05), m_pages, root, bevel=0.005)
        _box(f"{name}_BookTop", (0.0, 0.0, base_z + 0.095), (0.34, 0.44, 0.03), m_cover, root, bevel=0.005)
        _box(f"{name}_BookSpine", (-0.165, 0.0, base_z + 0.055), (0.04, 0.44, 0.11), m_cover, root, bevel=0.01)
        _box(f"{name}_BookCrest", (0.02, 0.0, base_z + 0.112), (0.14, 0.16, 0.016), m_gold, root, bevel=0.004)
        rig["anim_part"] = root

    elif prop_type == "counter_display":
        _box(f"{name}_Pedestal", (0.0, 0.0, 0.06), (0.76, 0.56, 0.12), m_dark, root, bevel=0.02)
        _box(f"{name}_Post", (0.0, 0.08, 0.62), (0.24, 0.20, 1.02), m_metal, root, bevel=0.02)
        scr = _box(f"{name}_BoardFrame", (0.0, 0.04, 1.24), (0.86, 0.16, 0.52), m_dark, root, bevel=0.03)
        _box(f"{name}_BoardFace", (0.0, -0.04, 1.24), (0.74, 0.04, 0.40), m_cyan, root, bevel=0.01)
        # 7-segment style geometric meter bars (pure simple geometry, zero text!)
        for bi in range(4):
            bx = -0.24 + bi * 0.16
            bar = _box(f"{name}_Seg_{bi}", (bx, -0.065, 1.24), (0.08, 0.03, 0.16 + (bi % 2) * 0.08), m_red if bi == 3 else m_gold, root, bevel=0.005)
            rig["fx_parts"].append(bar)
        rig["anim_part"] = scr

    elif prop_type == "house_plaque":
        _box(f"{name}_PostBase", (0.0, 0.0, 0.05), (0.48, 0.48, 0.10), m_dark, root, bevel=0.02)
        _box(f"{name}_PostStem", (0.0, 0.0, 0.62), (0.14, 0.14, 1.10), m_wood, root, bevel=0.01)
        _box(f"{name}_Board", (0.0, -0.04, 1.22), (0.68, 0.08, 0.48), m_gold, root, bevel=0.02)
        p_path = TEX_DIR / "plaque_4.png"
        m_pq = make_tex_mat(f"PropPlaqueFace_{name}", p_path, rough=0.45) if p_path.exists() else m_white
        _box(f"{name}_Face", (0.0, -0.08, 1.22), (0.58, 0.04, 0.38), m_pq, root, bevel=0.0)
        rig["anim_part"] = root

    else:
        _box(f"{name}_FallbackBox", (0, 0, 0.21), (0.42, 0.42, 0.42), m_cyan, root, bevel=0.03)
        rig["anim_part"] = root

    return rig


# ---------------------------------------------------------------------------
# 3. HIGH-DENSITY PROCEDURAL UNIVERSE ENVIRONMENTS (ZERO EMPTY VOIDS!)
# ---------------------------------------------------------------------------

def _build_spaceship_bridge(offset=(180.0, 0.0, 0.0)) -> dict:
    root = bpy.data.objects.new("SpaceshipBridgeRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = offset

    m_deck = make_pbr_mat("ShipDeck", (0.24, 0.28, 0.36, 1.0), rough=0.76, surface="stone")
    m_hull = make_pbr_mat("ShipHull", (0.38, 0.42, 0.52, 1.0), rough=0.74, surface="metal")
    m_cyan = make_pbr_mat("ShipNeon", (0.12, 0.86, 1.0, 1.0), emit_strength=1.45, specular=0.08)
    m_red = make_pbr_mat("ShipAlert", (0.98, 0.22, 0.22, 1.0), emit_strength=1.25, specular=0.08)
    m_star = make_pbr_mat("StarGlow", (0.98, 0.98, 1.0, 1.0), emit_strength=2.0)

    _box("SB_Floor", (0, 0, -0.1), (14.0, 18.0, 0.2), m_deck, root, bevel=0.0)
    _box("SB_WallL", (-5.4, 0, 2.8), (0.4, 18.0, 5.6), m_hull, root, bevel=0.02)
    _box("SB_WallR", (5.4, 0, 2.8), (0.4, 18.0, 5.6), m_hull, root, bevel=0.02)
    _box("SB_WallBackLow", (0, 5.4, 0.85), (11.2, 0.4, 1.7), m_hull, root, bevel=0.02)
    _box("SB_Ceiling", (0, 0, 5.5), (14.0, 18.0, 0.3), m_hull, root, bevel=0.0)
    for ri, ry in enumerate((-3.0, 0.0, 3.0)):
        _box(f"SB_RibL_{ri}", (-5.1, ry, 2.7), (0.35, 0.35, 5.4), m_hull, root, bevel=0.02)
        _box(f"SB_RibR_{ri}", (5.1, ry, 2.7), (0.35, 0.35, 5.4), m_hull, root, bevel=0.02)
        _box(f"SB_RackL_{ri}", (-4.6, ry + 1.1, 1.25), (0.85, 1.15, 2.5), m_deck, root, bevel=0.03)
        _box(f"SB_RackGL_{ri}", (-4.15, ry + 1.1, 1.5), (0.06, 0.85, 0.8), m_cyan, root, bevel=0.01)
    for sx in (-3.6, 3.6):
        _box(f"SB_NeonStrip_{sx:.1f}", (sx, 0, 0.02), (0.18, 16.0, 0.04), m_cyan, root, bevel=0.0)
        _box(f"SB_WinBeam_{sx:.1f}", (sx, 5.2, 3.5), (0.38, 0.38, 4.0), m_hull, root, bevel=0.02)
    _box("SB_AlertStrip", (0, 5.1, 4.9), (9.8, 0.2, 0.24), m_red, root, bevel=0.01)

    rng = random.Random(42)
    for si in range(32):
        add_primitive_part(f"SB_Star_{si}", "sphere", (rng.uniform(-16, 16), rng.uniform(11, 26), rng.uniform(1.0, 11.0)), (0.24, 0.24, 0.24), (0, 0, 0), m_star, root)
    add_primitive_part("SB_Planet", "sphere", (4.5, 19.0, 4.8), (3.8, 3.8, 3.8), (0, 0, 0), m_cyan, root)
    add_primitive_part("SB_PlanetRing", "torus", (4.5, 19.0, 4.8), (6.4, 6.4, 0.5), (0.4, 0.3, 0), m_red, root)

    _box("SB_Console", (0, 3.4, 0.65), (4.4, 1.25, 1.3), m_hull, root, bevel=0.04)
    _box("SB_HoloPad", (0, 3.4, 1.34), (2.4, 0.8, 0.08), m_cyan, root, bevel=0.02)
    for cx in (-2.6, 2.6):
        _box(f"SB_Chair_{cx:.1f}", (cx, 2.2, 0.55), (0.78, 0.72, 1.1), m_deck, root, bevel=0.03)
    for li, (lx, ly) in enumerate([(0, -1.5), (0, 2.8)]):
        ld = bpy.data.lights.new(f"ShipLight_{li}", type="AREA")
        ld.energy = 125.0
        ld.size = 4.8
        ld.color = (0.88, 0.96, 1.0)
        lo = bpy.data.objects.new(f"ShipLight_{li}", ld)
        bpy.context.collection.objects.link(lo)
        lo.parent = root
        lo.location = (lx, ly, 5.1)
    return {"root": root}


def _build_underwater_lab(offset=(240.0, 0.0, 0.0)) -> dict:
    root = bpy.data.objects.new("UnderwaterLabRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = offset

    m_floor = make_tex_mat("OceanFloorTile", TEX_DIR / "school_tile.png", rough=0.80, repeat=(6.0, 7.0))
    m_wall = make_pbr_mat("OceanWall", (0.84, 0.90, 0.94, 1.0), rough=0.82, surface="brick")
    m_water = make_pbr_mat("OceanGlow", (0.10, 0.64, 0.90, 1.0), emit_strength=0.95, specular=0.10)
    m_ring = make_pbr_mat("PortholeRing", (0.28, 0.34, 0.42, 1.0), rough=0.58, metallic=0.35, surface="metal")
    m_coral = make_pbr_mat("FishOrange", (0.98, 0.46, 0.14, 1.0), rough=0.72, emit_strength=0.35)
    m_kelp = make_pbr_mat("OceanKelpGreen", (0.18, 0.72, 0.44, 1.0), rough=0.78, surface="plastic")

    _box("UL_Floor", (0, 0, -0.1), (14.0, 18.0, 0.2), m_floor, root, bevel=0.0)
    _box("UL_WallBack", (0, 5.2, 2.8), (14.0, 0.4, 5.6), m_wall, root, bevel=0.0)
    _box("UL_WallL", (-5.2, 0, 2.8), (0.4, 18.0, 5.6), m_wall, root, bevel=0.0)
    _box("UL_WallR", (5.2, 0, 2.8), (0.4, 18.0, 5.6), m_wall, root, bevel=0.0)
    _box("UL_Ceiling", (0, 0, 5.5), (14.0, 18.0, 0.3), m_wall, root, bevel=0.0)

    for px in (-2.5, 0.0, 2.5):
        add_primitive_part(f"UL_Glass_{px:.1f}", "cyl", (px, 4.92, 2.8), (1.85, 1.85, 0.08), (math.pi * 0.5, 0, 0), m_water, root)
        add_primitive_part(f"UL_Frame_{px:.1f}", "torus", (px, 4.86, 2.8), (1.95, 1.95, 0.78), (math.pi * 0.5, 0, 0), m_ring, root)
        _box(f"UL_Fish_{px:.1f}", (px + 0.2, 4.78, 2.85), (0.38, 0.06, 0.22), m_coral, root, bevel=0.02)
        add_primitive_part(f"UL_Kelp_{px:.1f}", "cyl", (px - 0.35, 4.82, 2.35), (0.14, 0.06, 0.75), (0, 0, 0), m_kelp, root)

    for dx in (-3.6, 3.6):
        _box(f"UL_Desk_{dx:.1f}", (dx, 1.5, 0.55), (1.4, 2.2, 1.1), m_ring, root, bevel=0.03)
        add_primitive_part(f"UL_Tank_{dx:.1f}", "cyl", (dx, 1.5, 1.75), (0.72, 0.72, 1.3), (0, 0, 0), m_water, root)

    ld = bpy.data.lights.new("OceanLabLight", type="AREA")
    ld.energy = 125.0
    ld.size = 5.5
    lo = bpy.data.objects.new("OceanLabLight", ld)
    bpy.context.collection.objects.link(lo)
    lo.parent = root
    lo.location = (0, 0, 5.0)
    return {"root": root}


def _build_haunted_park(offset=(300.0, 0.0, 0.0)) -> dict:
    """High-density Bread Dudes cobblestone park & fairground with 3-variety trees, Ferris wheel, shops & 3D grass."""
    root = bpy.data.objects.new("HauntedParkRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = offset

    m_grass_base = make_game_plastic_mat("ParkLimeBase", BD_PALETTE["tree_c"], rough=0.48)
    m_booth = make_game_plastic_mat("ParkBoothCoral", BD_PALETTE["coral"], rough=0.44)
    m_neon = make_game_plastic_mat("ParkFairNeon", BD_PALETTE["sky_teal"], emit_strength=1.25)
    m_gold = make_game_plastic_mat("ParkGoldGlow", BD_PALETTE["yellow"], emit_strength=1.10)
    m_arcade = make_game_plastic_mat("ArcadeCabCobalt", BD_PALETTE["cobalt"], rough=0.42)
    m_stone = make_game_plastic_mat("ShaftArchStone", BD_PALETTE["curb_stone"], rough=0.46)
    m_moss = make_game_plastic_mat("ShaftMossGreen", BD_PALETTE["mint"], rough=0.46)

    # Cobblestone promenade + dense 3D grass bristle strips + Bread Dudes fairground perimeter
    _box("HP_GrassBase", (0, 0, -0.58), (110.0, 110.0, 1.0), m_grass_base, root, bevel=0.0)
    build_cobblestone_street("HP_PlazaCobble", root, (0.0, 2.0), (16.5, 19.5), z_top=0.0, tile_w=0.68, tile_d=0.46, add_curbs=True, seed=41)
    scatter_grass_lawn("HP_LawnL", root, (-10.8, 2.0), (4.6, 18.0), base_z=-0.01, spacing=0.52, include_soil_pad=True, seed=43)
    scatter_grass_lawn("HP_LawnR", root, (10.8, 2.0), (4.6, 18.0), base_z=-0.01, spacing=0.52, include_soil_pad=True, seed=47)

    # Full 360 Bread Dudes village buildings, trees, orange benches, streetlamps, planters & bunting
    build_dense_village_perimeter(root, "HP", dark_night=True)

    # Brightly lit Ferris Wheel behind skyline on right + Arcade / Ticket Booth landmarks on midground flanks
    add_primitive_part("HP_WheelRim", "torus", (4.8, 13.8, 7.2), (9.2, 9.2, 0.5), (math.pi * 0.5, 0, 0), m_gold, root)
    add_primitive_part("HP_WheelInner", "torus", (4.8, 13.8, 7.2), (6.4, 6.4, 0.35), (math.pi * 0.5, 0, 0), m_neon, root)
    for si in range(6):
        ang = (si / 6.0) * math.pi
        _box(f"HP_Spoke_{si}", (4.8, 13.8, 7.2), (0.16, 0.16, 8.8), m_booth, root, bevel=0.0, rot=(0, ang, 0))
    for gi in range(8):
        ga = (gi / 8.0) * math.pi * 2.0
        _box(f"HP_Gond_{gi}", (4.8 + math.cos(ga) * 4.6, 13.8, 7.2 + math.sin(ga) * 4.6), (0.85, 0.72, 0.78), m_booth if (gi % 2 == 0) else m_neon, root, bevel=0.04)

    # Arcade cabinet bay & warm ticket stand
    _box("HP_Booth", (-5.2, 5.0, 1.4), (2.4, 1.9, 2.8), m_booth, root, bevel=0.04)
    _box("HP_BoothWin", (-5.2, 4.02, 1.7), (1.5, 0.1, 1.0), m_gold, root, bevel=0.01)
    for ai, ax in enumerate((-3.2, -1.8)):
        _box(f"HP_ArcCab_{ai}", (ax, 5.4, 1.15), (0.95, 0.85, 2.3), m_arcade, root, bevel=0.04)
        _box(f"HP_ArcScr_{ai}", (ax, 4.95, 1.48), (0.68, 0.08, 0.58), m_neon, root, bevel=0.01)

    # Mossy Forest Cellar Shaft Entrance Arch on back-right clearing (visible for forest/shaft beats)
    _box("HP_ShaftBase", (5.4, 5.4, 0.30), (2.4, 2.4, 0.60), m_stone, root, bevel=0.04)
    _box("HP_ShaftRimL", (4.35, 5.4, 1.1), (0.45, 1.4, 1.8), m_stone, root, bevel=0.03)
    _box("HP_ShaftRimR", (6.45, 5.4, 1.1), (0.45, 1.4, 1.8), m_stone, root, bevel=0.03)
    _box("HP_ShaftTop", (5.4, 5.4, 2.0), (2.6, 1.5, 0.45), m_moss, root, bevel=0.04)
    return {"root": root}


def _build_billionaire_bunker(offset=(360.0, 0.0, 0.0)) -> dict:
    """Bright, multi-layered underground factory/vault hall: conveyor belts, robocats, iron ribs, vats, gears & catwalk."""
    root = bpy.data.objects.new("BunkerRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = offset

    m_floor = make_tex_mat("BunkerTileFloor", TEX_DIR / "school_tile.png", rough=0.72, repeat=(7.0, 8.0))
    m_brick = make_pbr_mat("BunkerBrickWall", (0.34, 0.37, 0.43, 1.0), rough=0.80, surface="brick")
    m_steel = make_pbr_mat("VaultSteelRib", (0.22, 0.25, 0.31, 1.0), rough=0.58, metallic=0.32, surface="metal")
    m_gold = make_pbr_mat("VaultGold", (0.95, 0.76, 0.16, 1.0), rough=0.38, metallic=0.50, surface="metal")
    m_cyan = make_pbr_mat("FactoryCyanGlow", (0.14, 0.88, 1.0, 1.0), emit_strength=1.35)
    m_red = make_pbr_mat("FactoryAlertRed", (0.98, 0.22, 0.22, 1.0), emit_strength=1.45)
    m_crate = make_pbr_mat("FactoryCrateWood", (0.64, 0.42, 0.22, 1.0), rough=0.84, surface="wood")
    m_bot = make_pbr_mat("RobocatChassis", (0.58, 0.64, 0.72, 1.0), rough=0.45, metallic=0.38, surface="metal")

    _box("BB_Floor", (0, 0, -0.1), (16.0, 20.0, 0.2), m_floor, root, bevel=0.0)
    _box("BB_WallBack", (0, 7.6, 3.2), (16.0, 0.5, 6.4), m_brick, root, bevel=0.0)
    _box("BB_WallL", (-6.2, 0, 3.2), (0.5, 20.0, 6.4), m_brick, root, bevel=0.0)
    _box("BB_WallR", (6.2, 0, 3.2), (0.5, 20.0, 6.4), m_brick, root, bevel=0.0)
    _box("BB_WallFront", (0, -9.8, 3.2), (16.0, 0.5, 6.4), m_brick, root, bevel=0.0)
    _box("BB_Ceiling", (0, 0, 6.4), (16.0, 20.0, 0.35), m_steel, root, bevel=0.0)

    # Structural I-beam pillars, overhead catwalk balcony & glowing pipe conduits
    for rx in (-5.6, 5.6):
        for ry in (-4.0, 0.0, 4.0):
            _box(f"BB_Rib_{rx:.1f}_{ry:.1f}", (rx, ry, 3.2), (0.55, 0.55, 6.4), m_steel, root, bevel=0.02)
    _box("BB_Catwalk", (0, 6.4, 3.55), (11.2, 1.9, 0.22), m_steel, root, bevel=0.02)
    _box("BB_CatwalkRail", (0, 5.5, 4.15), (11.2, 0.12, 0.95), m_gold, root, bevel=0.01)
    _box("BB_SafetyStripeL", (-3.8, 0.5, 0.015), (0.28, 12.0, 0.03), m_gold, root, bevel=0.0)
    _box("BB_SafetyStripeR", (3.8, 0.5, 0.015), (0.28, 12.0, 0.03), m_gold, root, bevel=0.0)

    # Operating Factory Conveyor Belt with 3 stylized Robocats + Assembly Arms + Glowing Vats & Brass Gears!
    _box("BB_ConveyorBase", (-0.6, 4.6, 0.55), (8.4, 1.35, 1.1), m_steel, root, bevel=0.03)
    _box("BB_ConveyorBelt", (-0.6, 4.6, 1.12), (8.2, 1.15, 0.08), m_cyan, root, bevel=0.01)
    for bi, bx in enumerate((-3.0, -0.6, 1.8)):
        _box(f"BB_BotBody_{bi}", (bx, 4.6, 1.36), (0.48, 0.72, 0.38), m_bot, root, bevel=0.03)
        _box(f"BB_BotHead_{bi}", (bx, 4.24, 1.66), (0.42, 0.36, 0.34), m_bot, root, bevel=0.03)
        _box(f"BB_BotEye_{bi}", (bx, 4.05, 1.68), (0.26, 0.06, 0.08), m_red, root, bevel=0.01)
        _box(f"BB_ArmMast_{bi}", (bx, 5.45, 2.25), (0.22, 0.22, 1.95), m_gold, root, bevel=0.02)
        _box(f"BB_ArmBoom_{bi}", (bx, 4.95, 2.95), (0.18, 1.15, 0.18), m_gold, root, bevel=0.02, rot=(0.35, 0, 0))

    # Glowing Vats, Giant Gears & Server Console Banks along side walls
    add_primitive_part("BB_VaultWheel", "torus", (0, 7.25, 2.1), (2.6, 2.6, 0.65), (math.pi * 0.5, 0, 0), m_gold, root)
    add_primitive_part("BB_Gear2", "torus", (3.6, 7.25, 2.1), (1.8, 1.8, 0.55), (math.pi * 0.5, 0, 0), m_steel, root)
    for vx in (-4.8, 4.8):
        add_primitive_part(f"BB_VatBase_{vx:.1f}", "cyl", (vx, 3.2, 0.35), (1.35, 1.35, 0.70), (0, 0, 0), m_steel, root)
        add_primitive_part(f"BB_VatGlass_{vx:.1f}", "cyl", (vx, 3.2, 1.65), (1.10, 1.10, 2.0), (0, 0, 0), m_cyan, root)
    _box("BB_CrateA", (-4.8, -1.6, 0.55), (1.1, 1.1, 1.1), m_crate, root, bevel=0.03)
    _box("BB_CrateB", (-4.6, -2.7, 0.45), (0.9, 0.9, 0.9), m_crate, root, bevel=0.03)
    _box("BB_ServerBank", (4.9, -1.2, 1.45), (1.0, 2.2, 2.9), m_steel, root, bevel=0.03)
    _box("BB_ServerGlow", (4.38, -1.2, 1.75), (0.06, 1.7, 1.4), m_cyan, root, bevel=0.01)

    for li, (lx, ly, en) in enumerate([(0.0, -2.0, 140.0), (0.0, 3.5, 165.0), (-3.5, 1.0, 85.0), (3.5, 1.0, 85.0)]):
        ld = bpy.data.lights.new(f"VaultLight_{li}", type="AREA")
        ld.energy = en
        ld.size = 5.0
        ld.color = (0.96, 0.97, 1.0) if (li < 2) else (0.70, 0.90, 1.0)
        if li > 0:
            ld.use_shadow = False
        lo = bpy.data.objects.new(f"VaultLight_{li}", ld)
        bpy.context.collection.objects.link(lo)
        lo.parent = root
        lo.location = (lx, ly, 5.85)
    return {"root": root}


def _build_gravity_city(offset=(420.0, 0.0, 0.0)) -> dict:
    """High-density floating sky-city Bread Dudes cobblestone promenade with cottages, blocky clouds, bunting & balloon."""
    root = bpy.data.objects.new("GravityCityRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = offset

    m_rail = make_game_plastic_mat("SkyDockRail", BD_PALETTE["wood_crate"], rough=0.48)
    m_balloon = make_game_plastic_mat("SkyBalloonCoral", BD_PALETTE["coral"], rough=0.42)
    m_gold = make_game_plastic_mat("SkyMagnetGold", BD_PALETTE["yellow"], rough=0.35, metallic=0.28)
    m_cloud = make_game_plastic_mat("SkyCityCloud", BD_PALETTE["white"], rough=0.46, emit_strength=0.16)

    build_cobblestone_street("GC_CobbleDeck", root, (0.0, 2.0), (16.5, 19.5), z_top=0.0, tile_w=0.68, tile_d=0.46, add_curbs=True, seed=61)
    scatter_grass_lawn("GC_SkyLawnL", root, (-10.8, 2.0), (4.6, 18.0), base_z=-0.01, spacing=0.52, include_soil_pad=True, seed=63)
    scatter_grass_lawn("GC_SkyLawnR", root, (10.8, 2.0), (4.6, 18.0), base_z=-0.01, spacing=0.52, include_soil_pad=True, seed=69)
    for rx in (-7.2, 7.2):
        _box(f"GC_RailSide_{rx:.1f}", (rx, 2.0, 0.55), (0.18, 22.0, 1.1), m_rail, root, bevel=0.02)

    build_dense_village_perimeter(root, "GC", dark_night=False)

    # Moored hot-air balloon + sky magnet ring above cobblestone deck
    add_primitive_part("GC_BalloonBag", "cube", (-3.8, 7.2, 6.8), (3.2, 3.2, 3.8), (0, 0, 0), m_balloon, root, bevel=0.55, smooth=False)
    _box("GC_BalloonBasket", (-3.8, 7.2, 3.4), (1.3, 1.3, 0.95), m_rail, root, bevel=0.03)
    add_primitive_part("GC_MagnetRing", "torus", (3.6, 6.8, 4.4), (2.4, 2.4, 0.55), (0.35, 0.2, 0), m_gold, root)

    for ci in range(10):
        ang = (ci / 10.0) * math.pi * 2.0
        add_primitive_part(f"GC_LowCloud_{ci}", "cube", (math.cos(ang) * 18.0, math.sin(ang) * 18.0, -3.2), (9.0, 5.5, 3.0), (0, 0, ang), m_cloud, root, bevel=0.55, smooth=False)
    return {"root": root}


def _build_shrink_school(offset=(480.0, 0.0, 0.0)) -> dict:
    info = build_school_hallway(offset=offset)
    root = info["root"]
    m_desk = make_pbr_mat("GiantDesk", (0.72, 0.46, 0.22, 1.0), rough=0.82, specular=0.12, surface="wood")
    m_ruler = make_pbr_mat("GiantRuler", (0.96, 0.78, 0.16, 1.0), rough=0.80, specular=0.12, surface="wood")
    m_book = make_pbr_mat("GiantBookBlue", (0.24, 0.52, 0.88, 1.0), rough=0.80, surface="fabric")
    _box("SS_MegaDesk", (-2.2, 2.2, 1.15), (2.6, 1.6, 2.3), m_desk, root, bevel=0.04)
    _box("SS_MegaBook", (-2.1, 2.1, 2.42), (0.95, 0.72, 0.22), m_book, root, bevel=0.02, rot=(0, 0, 0.25))
    _box("SS_WallRuler", (2.0, 4.2, 2.4), (0.55, 0.12, 4.8), m_ruler, root, bevel=0.02)
    return info


UNIVERSE_OFFSETS = {
    "kitchen": (0.0, 0.0, 0.0),
    "school_hallway": (60.0, 0.0, 0.0),
    "town_square": (120.0, 0.0, 0.0),
    "spaceship_bridge": (180.0, 0.0, 0.0),
    "underwater_lab": (240.0, 0.0, 0.0),
    "haunted_park": (300.0, 0.0, 0.0),
    "billionaire_bunker": (360.0, 0.0, 0.0),
    "gravity_city": (420.0, 0.0, 0.0),
    "shrink_school": (480.0, 0.0, 0.0),
    "living_room": (540.0, 0.0, 0.0),
    "house_exterior": (600.0, 0.0, 0.0),
}

UNIVERSE_BUILDERS = {
    "kitchen": build_cozy_kitchen,
    "school_hallway": build_school_hallway,
    "town_square": build_town_square,
    "spaceship_bridge": _build_spaceship_bridge,
    "underwater_lab": _build_underwater_lab,
    "haunted_park": _build_haunted_park,
    "billionaire_bunker": _build_billionaire_bunker,
    "gravity_city": _build_gravity_city,
    "shrink_school": _build_shrink_school,
    "living_room": build_cozy_living_room,
    "house_exterior": build_house_exterior_lawn,
}


def build_universe_environment(env_type: str) -> dict:
    """Build any high-density Roblox story universe set at its deterministic spatial offset."""
    offset = UNIVERSE_OFFSETS.get(env_type, UNIVERSE_OFFSETS["town_square"])
    builder = UNIVERSE_BUILDERS.get(env_type, build_town_square)
    return builder(offset=offset)
