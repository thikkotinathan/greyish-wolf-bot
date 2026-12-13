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

from character_builder import (  # noqa: E402
    _assemble_rig_skeleton,
    add_primitive_part,
    build_human_npc,
    create_roblox_cylindrical_head,
    create_uv_box,
    load_image_cached,
    make_pbr_mat,
    make_tex_mat,
)
from environment_builder import (  # noqa: E402
    build_cozy_kitchen,
    build_school_hallway,
    build_town_square,
)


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
        # Box visor helmet, twin antenna spikes, chest screen, shoulder pads
        _box(f"{name}_HelmTop", (0, 0.02, 0.44), (0.76, 0.76, 0.52), m_skin, head, bevel=0.05)
        _box(f"{name}_VisorBand", (0, -0.35, 0.40), (0.58, 0.12, 0.16), m_dark, head, bevel=0.02)
        _box(f"{name}_VisorGlow", (0, -0.39, 0.40), (0.48, 0.06, 0.08), m_glow, head, bevel=0.01)
        _box(f"{name}_ChestScreen", (0, -0.24, 0.50), (0.46, 0.05, 0.36), m_glow, torso, bevel=0.02)
        add_primitive_part(f"{name}_BotAnt", "cyl", (0.24, 0.0, 0.80), (0.04, 0.04, 0.32), (0, 0, 0), m_trim, head)
        add_primitive_part(f"{name}_BotBulb", "sphere", (0.24, 0.0, 0.96), (0.10, 0.10, 0.10), (0, 0, 0), m_glow, head)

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

def build_action_prop_rig(
    prop_type: str,
    name: str,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_z: float = 0.0,
    parent: bpy.types.Object | None = None,
) -> dict:
    """Spawn a procedural geometric prop with named animated sub-parts (plug, button, lever, cord, etc.)."""
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.location = location
    root.rotation_euler = (0.0, 0.0, rot_z)
    if parent:
        root.parent = parent

    m_white = make_pbr_mat(f"PropWhite_{name}", (0.94, 0.95, 0.97, 1.0), rough=0.80, specular=0.12)
    m_dark = make_pbr_mat(f"PropDark_{name}", (0.09, 0.10, 0.13, 1.0), rough=0.82, specular=0.12)
    m_metal = make_pbr_mat(f"PropMetal_{name}", (0.72, 0.75, 0.80, 1.0), rough=0.45, metallic=0.35, specular=0.25)
    m_red = make_pbr_mat(f"PropRed_{name}", (0.94, 0.14, 0.14, 1.0), rough=0.72, emit_strength=0.45, specular=0.16)
    m_green = make_pbr_mat(f"PropGreen_{name}", (0.14, 0.88, 0.34, 1.0), rough=0.72, emit_strength=0.85, specular=0.14)
    m_cyan = make_pbr_mat(f"PropCyan_{name}", (0.12, 0.84, 1.0, 1.0), rough=0.55, emit_strength=1.20, specular=0.16)
    m_gold = make_pbr_mat(f"PropGold_{name}", (0.96, 0.76, 0.14, 1.0), rough=0.48, metallic=0.35, emit_strength=0.25)
    m_wood = make_pbr_mat(f"PropWood_{name}", (0.58, 0.36, 0.18, 1.0), rough=0.84, specular=0.12)
    m_slate = make_pbr_mat(f"PropSlate_{name}", (0.18, 0.24, 0.20, 1.0), rough=0.88, specular=0.08)

    rig: dict = {"root": root, "type": prop_type, "anim_part": None, "fx_parts": [], "cord_parts": []}

    if prop_type == "wall_socket_cord":
        # Heavy stone pillar / wall mount + beveled white outlet face plate + dark socket slots + status LED
        _box(f"{name}_WallMount", (0.0, 0.24, 0.0), (0.85, 0.42, 1.45), m_metal, root, bevel=0.04)
        _box(f"{name}_Plate", (0.0, 0.0, 0.0), (0.48, 0.06, 0.64), m_white, root, bevel=0.02)
        for sx in (-0.08, 0.08):
            _box(f"{name}_Slot_{sx:.2f}", (sx, -0.025, 0.04), (0.045, 0.04, 0.12), m_dark, root, bevel=0.005)
        led = _box(f"{name}_LED", (0.0, -0.03, 0.22), (0.10, 0.03, 0.05), m_green, root, bevel=0.01)

        # Animated Plug Head + Twin Metallic Prongs + Strain-Relief Cord Tail
        plug = bpy.data.objects.new(f"{name}_PlugHead", None)
        bpy.context.collection.objects.link(plug)
        plug.parent = root
        plug.location = (0.0, -0.09, 0.04)

        _box(f"{name}_PlugBody", (0.0, -0.06, 0.0), (0.28, 0.22, 0.24), m_red, plug, bevel=0.03)
        _box(f"{name}_PlugGrip", (0.0, -0.17, 0.0), (0.20, 0.08, 0.16), m_dark, plug, bevel=0.02)
        for px in (-0.08, 0.08):
            _box(f"{name}_Prong_{px:.2f}", (px, 0.10, 0.0), (0.035, 0.14, 0.08), m_metal, plug, bevel=0.004)
        # Flexible Bezier cord looping out of the plug tail smoothly to floor tile junction
        plug_cord = _bezier_cord(
            f"{name}_PlugTailCord",
            [(0.0, -0.20, 0.0), (0.14, -0.35, -0.45), (0.48, -0.05, -0.96), (0.88, 0.88, -1.01)],
            radius=0.042,
            mat=m_dark,
            parent=plug,
        )
        # Fixed feeder cord running along cobblestones straight into stage/pillar
        tower_cord = _bezier_cord(
            f"{name}_TowerFeederCord",
            [(0.88, 0.20, -1.01), (0.95, 1.05, -1.01), (1.30, 1.95, -0.96), (1.45, 2.75, -0.45)],
            radius=0.040,
            mat=m_dark,
            parent=root,
        )
        # Jagged electric spark streaks around outlet when unplugged
        sparks = []
        spark_rots = [(0.4, 0.2, 0.6), (-0.5, 0.3, -0.4), (0.2, -0.5, 0.9), (-0.3, -0.2, -0.8), (0.6, 0.1, 0.2), (-0.4, 0.4, -0.6)]
        for si in range(6):
            sp = _box(f"{name}_Spark_{si}", (0.0, -0.10, 0.04), (0.045, 0.18, 0.045), m_gold, root, bevel=0.01, rot=spark_rots[si])
            sparks.append(sp)
        rig["anim_part"] = plug
        rig["led"] = led
        rig["cord_parts"] = [plug_cord, tower_cord]
        rig["fx_parts"] = sparks

    elif prop_type == "red_button":
        _box(f"{name}_Pedestal", (0, 0, -0.45), (0.56, 0.56, 0.90), m_dark, root, bevel=0.04)
        _box(f"{name}_Collar", (0, 0, 0.02), (0.44, 0.44, 0.08), m_metal, root, bevel=0.02)
        cap = add_primitive_part(f"{name}_BtnCap", "cyl", (0, 0, 0.11), (0.34, 0.34, 0.14), (0, 0, 0), m_red, root, bevel=0.02)
        rig["anim_part"] = cap

    elif prop_type == "lever":
        _box(f"{name}_Base", (0, 0, 0), (0.44, 0.44, 0.18), m_dark, root, bevel=0.03)
        piv = bpy.data.objects.new(f"{name}_LeverPivot", None)
        bpy.context.collection.objects.link(piv)
        piv.parent = root
        piv.location = (0, 0, 0.08)
        add_primitive_part(f"{name}_Shaft", "cyl", (0, 0, 0.34), (0.065, 0.065, 0.68), (0, 0, 0), m_metal, piv)
        add_primitive_part(f"{name}_Knob", "sphere", (0, 0, 0.70), (0.18, 0.18, 0.18), (0, 0, 0), m_red, piv)
        rig["anim_part"] = piv

    elif prop_type == "door":
        _box(f"{name}_FrameL", (-0.82, 0, 1.35), (0.14, 0.24, 2.7), m_dark, root, bevel=0.02)
        _box(f"{name}_FrameR", (0.82, 0, 1.35), (0.14, 0.24, 2.7), m_dark, root, bevel=0.02)
        _box(f"{name}_FrameTop", (0, 0, 2.66), (1.78, 0.24, 0.16), m_dark, root, bevel=0.02)
        piv = bpy.data.objects.new(f"{name}_DoorHinge", None)
        bpy.context.collection.objects.link(piv)
        piv.parent = root
        piv.location = (-0.72, 0, 0)
        _box(f"{name}_Panel", (0.72, 0, 1.30), (1.42, 0.12, 2.55), m_wood, piv, bevel=0.025)
        _box(f"{name}_Handle", (1.28, -0.09, 1.15), (0.14, 0.08, 0.06), m_gold, piv, bevel=0.01)
        rig["anim_part"] = piv

    elif prop_type == "phone":
        _box(f"{name}_Body", (0, 0, 0), (0.24, 0.04, 0.44), m_dark, root, bevel=0.02)
        scr = _box(f"{name}_Screen", (0, -0.022, 0.01), (0.20, 0.02, 0.36), m_cyan, root, bevel=0.005)
        rig["anim_part"] = scr

    elif prop_type == "laser_blaster":
        _box(f"{name}_Barrel", (0, -0.18, 0.12), (0.14, 0.56, 0.16), m_dark, root, bevel=0.025)
        _box(f"{name}_Grip", (0, 0.02, -0.04), (0.11, 0.13, 0.24), m_metal, root, bevel=0.02, rot=(0.25, 0, 0))
        _box(f"{name}_Coil", (0, -0.26, 0.12), (0.16, 0.14, 0.18), m_cyan, root, bevel=0.02)
        bolt = _box(f"{name}_Bolt", (0, -0.55, 0.12), (0.08, 0.45, 0.08), m_red, root, bevel=0.01)
        rig["anim_part"] = bolt

    elif prop_type == "food_plate":
        add_primitive_part(f"{name}_Plate", "cyl", (0, 0, 0.02), (0.48, 0.48, 0.04), (0, 0, 0), m_white, root, bevel=0.01)
        _box(f"{name}_Toast", (0, 0, 0.07), (0.24, 0.24, 0.06), m_wood, root, bevel=0.015)
        _box(f"{name}_Butter", (0.02, 0.02, 0.11), (0.08, 0.08, 0.03), m_gold, root, bevel=0.005)
        rig["anim_part"] = root

    elif prop_type == "vehicle":
        _box(f"{name}_Chassis", (0, 0, 0.40), (2.4, 1.35, 0.55), m_red, root, bevel=0.05)
        _box(f"{name}_Cab", (-0.15, 0, 0.85), (1.3, 1.22, 0.50), m_cyan, root, bevel=0.05)
        for wx in (-0.85, 0.85):
            for wy in (-0.72, 0.72):
                add_primitive_part(f"{name}_Wheel_{wx}_{wy}", "cyl", (wx, wy, 0.26), (0.52, 0.52, 0.20), (math.pi * 0.5, 0, 0), m_dark, root)
        rig["anim_part"] = root

    elif prop_type in ("chalkboard_toast", "chalkboard_quiz"):
        tag = "toast" if "toast" in prop_type else "quiz"
        label = "EAT YOUR TOAST" if tag == "toast" else "POP QUIZ!"
        m_slate_tex = _chalkboard_mat(f"PropSlateTex_{tag}", label, tag)
        _box(f"{name}_Frame", (0, 0, 0), (1.42, 0.08, 0.92), m_wood, root, bevel=0.025)
        _box(f"{name}_Slate", (0, -0.025, 0), (1.26, 0.05, 0.76), m_slate_tex, root, bevel=0.0)
        rig["anim_part"] = root

    elif prop_type == "alarm_clock":
        add_primitive_part(f"{name}_ClockBody", "cyl", (0, 0, 0.18), (0.34, 0.18, 0.34), (math.pi * 0.5, 0, 0), m_red, root, bevel=0.02)
        _box(f"{name}_ClockFace", (0, -0.10, 0.18), (0.24, 0.02, 0.24), m_white, root, bevel=0.01)
        for sx in (-0.14, 0.14):
            add_primitive_part(f"{name}_Bell_{sx:.2f}", "sphere", (sx, 0, 0.38), (0.14, 0.14, 0.10), (0, 0, 0), m_gold, root)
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
        add_primitive_part(f"{name}_ChipDisc", "cyl", (0, 0, 0), (0.18, 0.18, 0.06), (math.pi * 0.5, 0, 0), m_cyan, root)
        _box(f"{name}_LockPad", (0.28, 0, 0), (0.24, 0.09, 0.26), m_red, root, bevel=0.02)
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
        for gi, (gx, gz) in enumerate([(-0.22, 0.1), (0.22, 0.1), (0.0, 0.26)]):
            _box(f"{name}_GoldBar_{gi}", (gx, 0, gz), (0.36, 0.20, 0.14), m_gold, root, bevel=0.02)
        rig["anim_part"] = root

    else:
        _box(f"{name}_FallbackBox", (0, 0, 0.25), (0.42, 0.42, 0.42), m_cyan, root, bevel=0.03)
        rig["anim_part"] = root

    return rig


# ---------------------------------------------------------------------------
# 3. INFINITE PROCEDURAL UNIVERSE ENVIRONMENTS
# ---------------------------------------------------------------------------

def _build_spaceship_bridge(offset=(180.0, 0.0, 0.0)) -> dict:
    root = bpy.data.objects.new("SpaceshipBridgeRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = offset

    m_deck = make_pbr_mat("ShipDeck", (0.20, 0.23, 0.29, 1.0), rough=0.78, specular=0.14)
    m_hull = make_pbr_mat("ShipHull", (0.32, 0.36, 0.44, 1.0), rough=0.76, specular=0.14)
    m_cyan = make_pbr_mat("ShipNeon", (0.12, 0.86, 1.0, 1.0), emit_strength=1.45, specular=0.08)
    m_red = make_pbr_mat("ShipAlert", (0.98, 0.18, 0.18, 1.0), emit_strength=1.25, specular=0.08)
    m_star = make_pbr_mat("StarGlow", (0.98, 0.98, 1.0, 1.0), emit_strength=2.0)

    _box("SB_Floor", (0, 0, -0.1), (13.0, 16.0, 0.2), m_deck, root, bevel=0.0)
    _box("SB_WallL", (-5.2, 0, 2.8), (0.4, 16.0, 5.6), m_hull, root, bevel=0.02)
    _box("SB_WallR", (5.2, 0, 2.8), (0.4, 16.0, 5.6), m_hull, root, bevel=0.02)
    _box("SB_WallBackLow", (0, 5.2, 0.8), (11.0, 0.4, 1.6), m_hull, root, bevel=0.02)
    _box("SB_Ceiling", (0, 0, 5.5), (13.0, 16.0, 0.3), m_hull, root, bevel=0.0)
    # Neon floor strips + cockpit window mullions framing starfield!
    for sx in (-3.6, 3.6):
        _box(f"SB_NeonStrip_{sx:.1f}", (sx, 0, 0.02), (0.18, 14.0, 0.04), m_cyan, root, bevel=0.0)
        _box(f"SB_WinBeam_{sx:.1f}", (sx, 5.1, 3.4), (0.35, 0.35, 4.0), m_hull, root, bevel=0.02)
    _box("SB_AlertStrip", (0, 5.0, 4.9), (9.5, 0.2, 0.24), m_red, root, bevel=0.01)

    # Procedural starfield + ringed alien planet outside viewport
    rng = random.Random(42)
    for si in range(28):
        add_primitive_part(f"SB_Star_{si}", "sphere", (rng.uniform(-16, 16), rng.uniform(12, 26), rng.uniform(1.0, 11.0)), (0.22, 0.22, 0.22), (0, 0, 0), m_star, root)
    add_primitive_part("SB_Planet", "sphere", (4.5, 19.0, 4.8), (3.8, 3.8, 3.8), (0, 0, 0), m_cyan, root)
    add_primitive_part("SB_PlanetRing", "torus", (4.5, 19.0, 4.8), (6.4, 6.4, 0.5), (0.4, 0.3, 0), m_red, root)

    # Main holographic radar table + bright bridge area lights
    _box("SB_Console", (0, 3.2, 0.65), (4.2, 1.2, 1.3), m_hull, root, bevel=0.04)
    _box("SB_HoloPad", (0, 3.2, 1.32), (2.4, 0.8, 0.08), m_cyan, root, bevel=0.02)
    for li, (lx, ly) in enumerate([(0, -1.0), (0, 3.0)]):
        ld = bpy.data.lights.new(f"ShipLight_{li}", type="AREA")
        ld.energy = 115.0
        ld.size = 4.5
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

    m_floor = make_pbr_mat("OceanFloor", (0.24, 0.30, 0.36, 1.0), rough=0.80, specular=0.14)
    m_wall = make_pbr_mat("OceanWall", (0.80, 0.88, 0.92, 1.0), rough=0.82, specular=0.12)
    m_water = make_pbr_mat("OceanGlow", (0.08, 0.58, 0.86, 1.0), emit_strength=0.95, specular=0.10)
    m_ring = make_pbr_mat("PortholeRing", (0.28, 0.32, 0.38, 1.0), rough=0.68, metallic=0.25)
    m_coral = make_pbr_mat("FishOrange", (0.98, 0.46, 0.14, 1.0), rough=0.72, emit_strength=0.35)

    _box("UL_Floor", (0, 0, -0.1), (13.0, 16.0, 0.2), m_floor, root, bevel=0.0)
    _box("UL_WallBack", (0, 5.0, 2.8), (13.0, 0.4, 5.6), m_wall, root, bevel=0.0)
    _box("UL_WallL", (-5.0, 0, 2.8), (0.4, 16.0, 5.6), m_wall, root, bevel=0.0)
    _box("UL_WallR", (5.0, 0, 2.8), (0.4, 16.0, 5.6), m_wall, root, bevel=0.0)
    _box("UL_Ceiling", (0, 0, 5.5), (13.0, 16.0, 0.3), m_wall, root, bevel=0.0)

    for px in (-2.4, 0.0, 2.4):
        add_primitive_part(f"UL_Glass_{px:.1f}", "cyl", (px, 4.78, 2.8), (1.75, 1.75, 0.08), (math.pi * 0.5, 0, 0), m_water, root)
        add_primitive_part(f"UL_Frame_{px:.1f}", "torus", (px, 4.72, 2.8), (1.85, 1.85, 0.8), (math.pi * 0.5, 0, 0), m_ring, root)
        _box(f"UL_Fish_{px:.1f}", (px + 0.2, 4.65, 2.85), (0.36, 0.06, 0.20), m_coral, root, bevel=0.02)

    ld = bpy.data.lights.new("OceanLabLight", type="AREA")
    ld.energy = 110.0
    ld.size = 5.0
    lo = bpy.data.objects.new("OceanLabLight", ld)
    bpy.context.collection.objects.link(lo)
    lo.parent = root
    lo.location = (0, 0, 5.0)
    return {"root": root}


def _build_haunted_park(offset=(300.0, 0.0, 0.0)) -> dict:
    root = bpy.data.objects.new("HauntedParkRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = offset

    m_ground = make_pbr_mat("ParkGround", (0.20, 0.18, 0.26, 1.0), rough=0.88, specular=0.10)
    m_booth = make_pbr_mat("ParkBooth", (0.88, 0.22, 0.32, 1.0), rough=0.80, specular=0.12)
    m_neon = make_pbr_mat("ParkSpookNeon", (0.68, 0.24, 0.96, 1.0), emit_strength=1.25)
    m_pumpkin = make_pbr_mat("ParkPumpkin", (0.98, 0.48, 0.08, 1.0), emit_strength=0.65)

    _box("HP_Ground", (0, 0, -0.3), (60.0, 60.0, 0.6), m_ground, root, bevel=0.0)
    # Haunted Ferris Wheel silhouette at y=+10
    add_primitive_part("HP_WheelRim", "torus", (0, 10.5, 6.5), (8.2, 8.2, 0.5), (math.pi * 0.5, 0, 0), m_neon, root)
    for si in range(6):
        ang = (si / 6.0) * math.pi
        _box(f"HP_Spoke_{si}", (0, 10.5, 6.5), (0.16, 0.16, 8.0), m_booth, root, bevel=0.0, rot=(0, ang, 0))
    # Ticket booth & jack-o-lantern pedestals
    _box("HP_Booth", (-3.4, 4.2, 1.4), (2.2, 1.8, 2.8), m_booth, root, bevel=0.04)
    _box("HP_BoothWin", (-3.4, 3.28, 1.7), (1.4, 0.1, 1.0), m_neon, root, bevel=0.01)
    for px in (-2.4, 2.4):
        _box(f"HP_Pillar_{px:.1f}", (px, 2.0, 0.6), (0.65, 0.65, 1.2), m_ground, root, bevel=0.02)
        add_primitive_part(f"HP_Pumpkin_{px:.1f}", "sphere", (px, 2.0, 1.45), (0.52, 0.52, 0.46), (0, 0, 0), m_pumpkin, root)
    return {"root": root}


def _build_billionaire_bunker(offset=(360.0, 0.0, 0.0)) -> dict:
    root = bpy.data.objects.new("BunkerRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = offset

    m_steel = make_pbr_mat("VaultSteel", (0.28, 0.30, 0.34, 1.0), rough=0.72, metallic=0.25, specular=0.18)
    m_gold = make_pbr_mat("VaultGold", (0.96, 0.78, 0.16, 1.0), rough=0.42, metallic=0.55)
    m_laser = make_pbr_mat("VaultLaser", (0.98, 0.08, 0.12, 1.0), emit_strength=2.2)

    _box("BB_Floor", (0, 0, -0.1), (13.0, 16.0, 0.2), m_steel, root, bevel=0.0)
    _box("BB_WallBack", (0, 5.2, 2.8), (13.0, 0.5, 5.6), m_steel, root, bevel=0.0)
    _box("BB_WallL", (-5.0, 0, 2.8), (0.5, 16.0, 5.6), m_steel, root, bevel=0.0)
    _box("BB_WallR", (5.0, 0, 2.8), (0.5, 16.0, 5.6), m_steel, root, bevel=0.0)
    _box("BB_Ceiling", (0, 0, 5.5), (13.0, 16.0, 0.3), m_steel, root, bevel=0.0)

    add_primitive_part("BB_VaultWheel", "torus", (0, 4.9, 2.2), (2.8, 2.8, 0.7), (math.pi * 0.5, 0, 0), m_gold, root)
    for lx, lz in [(-1.8, 1.4), (1.8, 2.2)]:
        add_primitive_part(f"BB_Laser_{lx:.1f}", "cyl", (0, 2.6, lz), (0.04, 0.04, 9.6), (0, math.pi * 0.5, 0), m_laser, root)
    _box("BB_GoldPedestal", (-2.6, 2.8, 0.5), (1.2, 1.2, 1.0), m_steel, root, bevel=0.03)
    _box("BB_GoldStack", (-2.6, 2.8, 1.15), (0.7, 0.5, 0.3), m_gold, root, bevel=0.02)

    ld = bpy.data.lights.new("VaultLight", type="AREA")
    ld.energy = 115.0
    ld.size = 4.5
    lo = bpy.data.objects.new("VaultLight", ld)
    bpy.context.collection.objects.link(lo)
    lo.parent = root
    lo.location = (0, 0, 5.0)
    return {"root": root}


def _build_gravity_city(offset=(420.0, 0.0, 0.0)) -> dict:
    root = bpy.data.objects.new("GravityCityRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = offset

    m_asphalt = make_pbr_mat("GravAsphalt", (0.22, 0.24, 0.28, 1.0), rough=0.86, specular=0.10)
    m_bldg = make_pbr_mat("GravBldg", (0.48, 0.68, 0.92, 1.0), rough=0.80, specular=0.12)
    m_neon = make_pbr_mat("GravNeon", (0.16, 0.92, 0.88, 1.0), emit_strength=1.2)

    _box("GC_Deck", (0, 0, -0.2), (55.0, 55.0, 0.4), m_asphalt, root, bevel=0.0)
    for bi, (bx, by, rot_y) in enumerate([(-6.5, 8.0, 0.22), (6.5, 9.0, -0.18), (0.0, 14.0, 0.05)]):
        _box(f"GC_Tower_{bi}", (bx, by, 5.5), (4.2, 4.2, 11.0), m_bldg, root, bevel=0.06, rot=(0, rot_y, 0))
        _box(f"GC_Neon_{bi}", (bx, by - 2.15, 6.0), (2.4, 0.1, 0.6), m_neon, root, bevel=0.01, rot=(0, rot_y, 0))
    return {"root": root}


def _build_shrink_school(offset=(480.0, 0.0, 0.0)) -> dict:
    # Reuse school hallway base props then scale up oversized lockers & desk!
    info = build_school_hallway(offset=offset)
    root = info["root"]
    m_desk = make_pbr_mat("GiantDesk", (0.72, 0.46, 0.22, 1.0), rough=0.82, specular=0.12)
    m_ruler = make_pbr_mat("GiantRuler", (0.96, 0.78, 0.16, 1.0), rough=0.80, specular=0.12)
    _box("SS_MegaDesk", (-2.2, 2.2, 1.15), (2.6, 1.6, 2.3), m_desk, root, bevel=0.04)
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
}


def build_universe_environment(env_type: str) -> dict:
    """Build any Roblox story universe set at its deterministic spatial offset."""
    offset = UNIVERSE_OFFSETS.get(env_type, UNIVERSE_OFFSETS["town_square"])
    builder = UNIVERSE_BUILDERS.get(env_type, build_town_square)
    return builder(offset=offset)
