"""Headless GPU/CPU Blender 4.x/5.x 9:16 60 FPS Roblox 3D Director with Gneef 1:1 Props & V1->V3 Patching."""

from __future__ import annotations

import sys
from pathlib import Path

_BASE_DIR_STR = str(Path(__file__).resolve().parent)
if _BASE_DIR_STR not in sys.path:
    sys.path.insert(0, _BASE_DIR_STR)

import win_silent  # noqa: E402,F401

import hashlib
import json
import math
import os
import re
import time

import bpy
from mathutils import Euler, Matrix, Vector

# Permanently locked to 9:16 Vertical YouTube Shorts (1080x1920@60 local / 720x1280@30 CI)
RENDER_WIDTH = int(os.environ.get("RENDER_WIDTH", "1080") or 1080)
RENDER_HEIGHT = int(os.environ.get("RENDER_HEIGHT", "1920") or 1920)
RENDER_FPS = int(round(float(os.environ.get("RENDER_FPS", "60") or 60)))
RENDER_SAMPLES = int(os.environ["RENDER_SAMPLES"]) if os.environ.get("RENDER_SAMPLES", "").strip() else None
SHORTS_SAFE_ZONE = {
    "top_px": 190,     # Top status/search bar
    "bottom_px": 460,  # Bottom channel/title/progress overlay (captions sit above y=1460)
    "right_px": 195,   # Right-side like/comment/share/remix icons
    "left_px": 75,
}

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
WORK_DIR = BASE_DIR / "work"
LESSONS_PATH = BASE_DIR / "LEARNED_LESSONS.md"
if str(ASSETS_DIR) not in sys.path:
    sys.path.insert(0, str(ASSETS_DIR))

from character_builder import (  # noqa: E402
    build_greyish_wolf,
    build_human_npc,
    make_pbr_mat,
    reset_caches,
    set_face_expression,
    set_face_mouth_open,
)
from bread_dudes_assets import (  # noqa: E402
    PALETTE as BD_PALETTE,
    build_blue_mailbox,
    build_bread_house,
    build_cobblestone_street,
    build_faceted_tree,
    build_iron_streetlamp,
    build_orange_park_bench,
    build_stone_planter,
    build_wooden_crate,
    make_game_plastic_mat,
    reset_bread_caches,
    scatter_grass_lawn,
)
from environment_builder import (  # noqa: E402
    ENV_OBSTACLES,
    ENV_TABLE_SURFACES,
    count_env_meshes,
)
from procedural_builder import (  # noqa: E402
    UNIVERSE_OFFSETS,
    build_action_prop_rig,
    build_custom_character,
    build_universe_environment,
    measure_hierarchy_bounds,
)

SET_OFFSETS = UNIVERSE_OFFSETS

# Deterministic non-overlapping staged (x_rel, y_rel, z_rel, rot_z) per character role inside each universe
# All pairs maintained >= 1.25m apart and outside static ENV_OBSTACLES footprints.
BASE_SLOTS = {
    "gw": (-0.95, -0.85, 0.0, 0.16),
    "max": (1.15, -0.35, 0.0, -0.28),
    "leo": (1.15, -0.35, 0.0, -0.28),
    "liam": (1.15, -0.35, 0.0, -0.28),
    "helper": (1.15, -0.35, 0.0, -0.28),
    "maya": (-2.45, 0.35, 0.0, 0.32),
    "friend2": (-2.45, 0.35, 0.0, 0.32),
    "mom": (0.85, 1.85, 0.0, -0.24),
    "dad": (-2.05, 1.85, 0.0, 0.24),
    "teacher": (-0.45, 2.25, 0.0, -0.10),
    "mayor": (2.35, 1.85, 0.0, -0.28),
    "villain": (2.35, 1.85, 0.0, -0.28),
    "robocat": (-1.55, 2.15, 0.0, 0.22),
    "neighbor": (-3.55, 1.55, 0.0, 0.40),
    "shop": (3.45, 1.35, 0.0, -0.40),
    "lawyer": (2.05, 0.85, 0.0, -0.26),
    "classmate_a": (-2.65, 1.45, 0.0, 0.25),
    "classmate_b": (2.65, 1.45, 0.0, -0.25),
}

SET_SLOTS = {
    "kitchen": {
        "gw": (-0.85, -0.45, 0.0, 0.16),
        "mom": (0.65, 1.85, 0.0, -0.22),
        "dad": (-2.35, 1.45, 0.0, 0.25),
        "max": (-2.45, -0.55, 0.0, 0.42),
        "leo": (-2.45, -0.55, 0.0, 0.42),
        "liam": (-2.45, -0.55, 0.0, 0.42),
        "helper": (-2.45, -0.55, 0.0, 0.42),
        "maya": (-1.90, -1.95, 0.0, 0.30),
        "friend2": (-1.90, -1.95, 0.0, 0.30),
        "teacher": (0.45, -1.75, 0.0, -0.18),
        "mayor": (-0.35, 2.05, 0.0, 0.05),
        "villain": (-0.35, 2.05, 0.0, 0.05),
        "robocat": (0.15, -2.00, 0.0, 0.12),
        "neighbor": (-3.45, 1.25, 0.0, 0.42),
        "shop": (-3.20, -1.85, 0.0, 0.35),
    },
    "school_hallway": {
        "gw": (-0.90, -1.50, 0.0, 0.18),
        "max": (0.95, -0.35, 0.0, -0.32),
        "leo": (0.95, -0.35, 0.0, -0.32),
        "liam": (0.95, -0.35, 0.0, -0.32),
        "helper": (0.95, -0.35, 0.0, -0.32),
        "maya": (-1.15, 1.25, 0.0, 0.25),
        "friend2": (-1.15, 1.25, 0.0, 0.25),
        "teacher": (0.75, 2.55, 0.0, -0.18),
        "mayor": (-0.15, 4.45, 0.0, 0.0),
        "villain": (-0.15, 4.45, 0.0, 0.0),
        "mom": (-1.25, 3.25, 0.0, 0.22),
        "dad": (1.25, 3.85, 0.0, -0.22),
        "robocat": (0.95, 5.20, 0.0, -0.20),
        "neighbor": (-1.25, 5.85, 0.0, 0.18),
        "shop": (1.25, 5.85, 0.0, -0.18),
        "lawyer": (0.85, 3.65, 0.0, -0.18),
        "classmate_a": (-1.15, 4.95, 0.0, 0.18),
        "classmate_b": (1.15, 5.45, 0.0, -0.18),
    },
    "town_square": {
        "gw": (-1.15, -1.80, 0.0, 0.14),
        "max": (1.30, -1.10, 0.0, -0.28),
        "leo": (1.30, -1.10, 0.0, -0.28),
        "liam": (1.30, -1.10, 0.0, -0.28),
        "helper": (1.30, -1.10, 0.0, -0.28),
        "maya": (-2.85, -0.45, 0.0, 0.30),
        "friend2": (-2.85, -0.45, 0.0, 0.30),
        "neighbor": (-4.20, 3.90, 0.0, 0.38),
        "shop": (4.20, -1.85, 0.0, -0.38),
        "teacher": (-3.55, 2.15, 0.0, 0.26),
        "mom": (2.80, 0.70, 0.0, -0.26),
        "dad": (-3.45, -2.25, 0.0, 0.28),
        "mayor": (3.35, 2.75, 0.0, -0.24),
        "villain": (3.35, 2.75, 0.0, -0.24),
        "robocat": (0.10, 2.15, 0.0, 0.0),
        "lawyer": (1.95, -0.55, 0.0, -0.25),
        "classmate_a": (-2.45, 1.35, 0.0, 0.26),
        "classmate_b": (2.45, 1.45, 0.0, -0.26),
    },
    "billionaire_bunker": {
        "gw": (-0.85, -1.45, 0.0, 0.16),
        "max": (1.20, -1.05, 0.0, -0.28),
        "leo": (1.20, -1.05, 0.0, -0.28),
        "helper": (1.20, -1.05, 0.0, -0.28),
        "maya": (-2.45, -0.20, 0.0, 0.30),
        "friend2": (-2.45, -0.20, 0.0, 0.30),
        "robocat": (-1.35, 2.15, 0.0, 0.22),
        "mayor": (2.45, 2.15, 0.0, -0.28),
        "villain": (2.45, 2.15, 0.0, -0.28),
        "mom": (-2.95, 2.10, 0.0, 0.28),
        "dad": (2.80, -0.30, 0.0, -0.32),
        "teacher": (0.35, 2.35, 0.0, -0.10),
        "lawyer": (-1.55, -0.55, 0.0, 0.22),
    },
    "haunted_park": {
        "gw": (-1.10, -1.65, 0.0, 0.16),
        "max": (1.25, -1.00, 0.0, -0.28),
        "leo": (1.25, -1.00, 0.0, -0.28),
        "helper": (1.25, -1.00, 0.0, -0.28),
        "maya": (-2.70, -0.25, 0.0, 0.30),
        "friend2": (-2.70, -0.25, 0.0, 0.30),
        "robocat": (-0.15, 2.25, 0.0, 0.12),
        "mayor": (2.75, 2.15, 0.0, -0.25),
        "villain": (2.75, 2.15, 0.0, -0.25),
        "mom": (2.85, 0.35, 0.0, -0.28),
        "dad": (-3.20, 1.85, 0.0, 0.28),
        "teacher": (-1.55, 2.55, 0.0, 0.22),
    },
    "living_room": {
        "gw": (-0.90, -0.75, 0.0, 0.16),
        "max": (1.25, -0.45, 0.0, -0.26),
        "leo": (1.25, -0.45, 0.0, -0.26),
        "liam": (1.25, -0.45, 0.0, -0.26),
        "helper": (1.25, -0.45, 0.0, -0.26),
        "maya": (-2.45, -0.85, 0.0, 0.34),
        "friend2": (-2.45, -0.85, 0.0, 0.34),
        "mom": (0.75, 1.75, 0.0, -0.20),
        "dad": (-2.15, 1.45, 0.0, 0.24),
        "mayor": (0.10, 2.25, 0.0, -0.04),
        "villain": (0.10, 2.25, 0.0, -0.04),
        "teacher": (-0.65, 2.15, 0.0, -0.08),
        "neighbor": (-3.15, 0.35, 0.0, 0.38),
        "shop": (2.65, -0.95, 0.0, -0.35),
        "robocat": (0.35, -1.45, 0.0, 0.12),
        "lawyer": (0.15, 1.35, 0.0, -0.10),
        "classmate_a": (-2.85, 1.05, 0.0, 0.28),
        "classmate_b": (1.85, 0.55, 0.0, -0.24),
    },
    "house_exterior": {
        "gw": (-1.45, -1.25, 0.0, 0.16),
        "max": (1.45, -1.15, 0.0, -0.22),
        "leo": (1.45, -1.15, 0.0, -0.22),
        "liam": (1.45, -1.15, 0.0, -0.22),
        "helper": (1.45, -1.15, 0.0, -0.22),
        "lawyer": (0.35, 0.55, 0.0, -0.14),
        "maya": (-1.95, 0.45, 0.0, 0.28),
        "friend2": (-1.95, 0.45, 0.0, 0.28),
        "mayor": (-0.15, 3.30, 0.0, 0.0),
        "villain": (-0.15, 3.30, 0.0, 0.0),
        "mom": (-2.45, 3.35, 0.0, 0.20),
        "dad": (2.35, 3.35, 0.0, -0.20),
        "teacher": (2.25, 0.60, 0.0, -0.24),
        "neighbor": (-3.25, -0.80, 0.0, 0.34),
        "shop": (3.25, -0.80, 0.0, -0.34),
        "classmate_a": (-2.85, 1.55, 0.0, 0.25),
        "classmate_b": (2.85, 1.55, 0.0, -0.25),
        "robocat": (-0.85, 0.65, 0.0, 0.16),
    },
}
for _u in UNIVERSE_OFFSETS:
    SET_SLOTS.setdefault(_u, dict(BASE_SLOTS))

SET_DEFAULT_MEMBERS = {
    "kitchen": {"gw", "mom", "dad"},
    "living_room": {"gw", "mom", "dad", "max"},
    "school_hallway": {"gw", "leo", "maya", "teacher"},
    "town_square": {"gw", "max", "maya", "neighbor", "mayor", "mom", "dad"},
    "house_exterior": {"gw", "max", "mayor", "lawyer", "neighbor"},
}

GENERIC_FALLBACK_SLOTS = [
    (-2.35, -0.60, 0.0, 0.42),
    (2.35, -1.45, 0.0, -0.42),
    (-1.65, 1.85, 0.0, 0.22),
    (1.85, 1.85, 0.0, -0.22),
    (0.05, 2.45, 0.0, 0.0),
]

NUM_COLORS = {
    "cyan": (0.02, 0.62, 0.92, 1.0),
    "green": (0.04, 0.68, 0.18, 1.0),
    "orange": (0.94, 0.36, 0.02, 1.0),
    "red": (0.92, 0.06, 0.08, 1.0),
    "gold": (0.92, 0.52, 0.02, 1.0),
}


def clear_scene():
    reset_caches()
    reset_bread_caches()
    bpy.ops.wm.read_factory_settings(use_empty=True)


def detect_gpu_cycles() -> tuple[bool, str | None, str]:
    """Safely detect CUDA / OptiX GPU support for Cycles."""
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
    except Exception:
        return False, None, "CPU"

    for backend in ("CUDA", "OPTIX"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == backend]
            if gpus:
                if backend == "OPTIX" and any("GTX" in d.name.upper() for d in gpus):
                    continue
                for d in prefs.devices:
                    d.use = (d.type == backend)
                return True, backend, gpus[0].name
        except Exception:
            continue
    return False, None, "CPU"


def setup_world_and_lighting(env_primary: str = "town_square", active_envs: set[str] | None = None) -> dict:
    scene = bpy.context.scene
    vt_items = [e.identifier for e in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    if "AgX" in vt_items:
        scene.view_settings.view_transform = "AgX"
        look_items = [e.identifier for e in scene.view_settings.bl_rna.properties["look"].enum_items]
        for cand in ("AgX - Medium High Contrast", "Medium High Contrast", "AgX - Punchy", "None"):
            if cand in look_items:
                scene.view_settings.look = cand
                break
        scene.view_settings.exposure = -0.15
    else:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = -0.30

    sky_by_env = {
        "spaceship_bridge": ((0.03, 0.06, 0.16, 1.0), (0.06, 0.14, 0.32, 1.0), 0.78, 2.6),
        "haunted_park": (BD_PALETTE["sky_zenith"], BD_PALETTE["sky_horizon"], 0.96, 3.6),
        "underwater_lab": ((0.08, 0.38, 0.62, 1.0), (0.20, 0.64, 0.86, 1.0), 0.92, 3.1),
        "billionaire_bunker": ((0.20, 0.42, 0.74, 1.0), (0.42, 0.66, 0.92, 1.0), 0.92, 3.3),
    }
    zenith_rgba, horizon_rgba, sky_str, sun_en = sky_by_env.get(
        env_primary,
        (BD_PALETTE["sky_zenith"], BD_PALETTE["sky_horizon"], 1.05, 4.0),
    )

    world = bpy.data.worlds.new("RobloxDaylight")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    mix_sky = nt.nodes.new("ShaderNodeMixShader")
    mix_sky.inputs["Fac"].default_value = 0.0

    # Day sky branch
    bg_day = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.02
    ramp.color_ramp.elements[0].color = horizon_rgba
    ramp.color_ramp.elements[1].position = 0.35
    ramp.color_ramp.elements[1].color = zenith_rgba
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg_day.inputs["Color"])
    bg_day.inputs["Strength"].default_value = sky_str

    # Starry Night sky branch
    bg_night = nt.nodes.new("ShaderNodeBackground")
    ramp_n = nt.nodes.new("ShaderNodeValToRGB")
    ramp_n.color_ramp.elements[0].position = 0.02
    ramp_n.color_ramp.elements[0].color = (0.06, 0.11, 0.25, 1.0)
    ramp_n.color_ramp.elements[1].position = 0.38
    ramp_n.color_ramp.elements[1].color = (0.015, 0.028, 0.095, 1.0)
    nt.links.new(sep.outputs["Z"], ramp_n.inputs["Fac"])
    nt.links.new(ramp_n.outputs["Color"], bg_night.inputs["Color"])
    bg_night.inputs["Strength"].default_value = 0.55

    nt.links.new(bg_day.outputs["Background"], mix_sky.inputs[1])
    nt.links.new(bg_night.outputs["Background"], mix_sky.inputs[2])
    nt.links.new(mix_sky.outputs["Shader"], out.inputs["Surface"])

    sun_data = bpy.data.lights.new("RobloxSun", type="SUN")
    sun_data.energy = sun_en
    sun_data.color = (1.0, 0.97, 0.92)
    sun_data.angle = math.radians(4.0)
    sun_obj = bpy.data.objects.new("RobloxSun", sun_data)
    bpy.context.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = Euler((math.radians(38), math.radians(24), math.radians(26)), "XYZ")

    outdoor_envs = [
        e for e in sorted(active_envs or {env_primary, "town_square"})
        if e in ("town_square", "haunted_park", "gravity_city", "house_exterior")
    ] or ["town_square"]
    night_objs: list[bpy.types.Object] = []
    fill_lights_data: list[bpy.types.Light] = []
    rim_lights_data: list[bpy.types.Light] = []
    moon_mat = make_pbr_mat("NightMoonGlow", (0.98, 0.96, 0.80, 1.0), emit_strength=2.6)
    star_mat = make_pbr_mat("NightStarGlow", (0.96, 0.98, 1.0, 1.0), emit_strength=2.2)
    for env_k in outdoor_envs:
        ox, oy, oz = SET_OFFSETS.get(env_k, SET_OFFSETS["town_square"])
        fill_d = bpy.data.lights.new(f"FillLight_{env_k}", type="AREA")
        fill_d.energy = 105.0
        fill_d.size = 18.0
        fill_d.color = (0.95, 0.98, 1.0)
        fill_d.use_shadow = False
        fill_o = bpy.data.objects.new(f"FillLight_{env_k}", fill_d)
        bpy.context.collection.objects.link(fill_o)
        fill_o.location = (ox, oy - 7.5, oz + 9.5)
        fill_lights_data.append(fill_d)

        rim_d = bpy.data.lights.new(f"BackRimLight_{env_k}", type="AREA")
        rim_d.energy = 75.0
        rim_d.size = 14.0
        rim_d.color = (1.0, 0.95, 0.88)
        rim_d.use_shadow = False
        rim_o = bpy.data.objects.new(f"BackRimLight_{env_k}", rim_d)
        bpy.context.collection.objects.link(rim_o)
        rim_o.location = (ox, oy + 9.5, oz + 7.5)
        rim_o.rotation_euler = Euler((math.radians(125), 0.0, 0.0), "XYZ")
        rim_lights_data.append(rim_d)

        # Glowing starry night moon + crisp sky stars directly visible in upper 9:16 sky
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1.65, location=(ox - 3.6, oy + 24.5, oz + 13.6))
        moon_o = bpy.context.active_object
        moon_o.name = f"NightMoon_{env_k}"
        moon_o.data.materials.append(moon_mat)
        _set_vis(moon_o, 0, False)
        night_objs.append(moon_o)
        for si in range(22):
            ang = si * 0.58
            sx_o = ox + math.sin(ang * 1.9) * 14.0
            sy_o = oy + 23.0 + (si % 4) * 2.2
            sz_o = oz + 10.6 + (si % 5) * 1.45
            bpy.ops.mesh.primitive_ico_sphere_add(radius=0.14 + (si % 2) * 0.07, location=(sx_o, sy_o, sz_o))
            st_o = bpy.context.active_object
            st_o.name = f"NightStar_{env_k}_{si}"
            st_o.data.materials.append(star_mat)
            _set_vis(st_o, 0, False)
            night_objs.append(st_o)

    return {
        "world": world,
        "mix_sky": mix_sky,
        "sun_data": sun_data,
        "fill_lights": fill_lights_data,
        "rim_lights": rim_lights_data,
        "day_sun": sun_en,
        "night_objs": night_objs,
    }


def setup_bloom_compositor():
    scene = bpy.context.scene
    try:
        if hasattr(scene, "compositing_node_group"):
            ng = bpy.data.node_groups.new("RobloxBloomComp", "CompositorNodeTree")
            scene.compositing_node_group = ng
            ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
            rl = ng.nodes.new("CompositorNodeRLayers")
            gl = ng.nodes.new("CompositorNodeGlare")
            gl.inputs["Type"].default_value = "Bloom"
            gl.inputs["Threshold"].default_value = 1.2
            gl.inputs["Strength"].default_value = 0.22
            gl.inputs["Size"].default_value = 6
            out = ng.nodes.new("NodeGroupOutput")
            ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
            ng.links.new(gl.outputs["Image"], out.inputs["Image"])
        else:
            scene.use_nodes = True
            nt = scene.node_tree
            nt.nodes.clear()
            rl = nt.nodes.new("CompositorNodeRLayers")
            gl = nt.nodes.new("CompositorNodeGlare")
            gl.glare_type = "FOG_GLOW"
            gl.threshold = 1.2
            gl.size = 6
            comp = nt.nodes.new("CompositorNodeComposite")
            nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
            nt.links.new(gl.outputs["Image"], comp.inputs["Image"])
    except Exception as exc:
        print(f"[blender_director] Bloom compositor skipped: {exc}")


def configure_render_engine(
    engine_arg: str = "auto",
    samples_override: int | None = None,
    render_fps: int | None = None,
    render_width: int | None = None,
    render_height: int | None = None,
    cloud_mode: bool | None = None,
) -> str:
    fps_val = int(render_fps if render_fps is not None else RENDER_FPS)
    w_val = int(render_width if render_width is not None else RENDER_WIDTH)
    h_val = int(render_height if render_height is not None else RENDER_HEIGHT)
    samples_val = samples_override if samples_override is not None else RENDER_SAMPLES
    scene = bpy.context.scene
    scene.render.resolution_x = w_val
    scene.render.resolution_y = h_val
    scene.render.resolution_percentage = 100
    scene.render.fps = fps_val
    scene.render.use_motion_blur = False

    has_gpu, gpu_backend, gpu_name = detect_gpu_cycles()
    is_cloud_cpu = bool(cloud_mode) if cloud_mode is not None else bool(os.environ.get("CLOUD_MODE") == "1" or os.environ.get("CI"))
    use_cycles = (engine_arg == "cycles") or (engine_arg == "auto" and has_gpu and not is_cloud_cpu)

    if use_cycles:
        scene.render.engine = "CYCLES"
        scene.cycles.device = "GPU" if has_gpu else "CPU"
        scene.cycles.samples = samples_val or 32
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.03
        scene.cycles.use_denoising = True
        try:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
        except Exception:
            pass
        scene.cycles.max_bounces = 4
        scene.cycles.diffuse_bounces = 2
        scene.cycles.glossy_bounces = 2
        scene.cycles.transmission_bounces = 2
        scene.cycles.transparent_max_bounces = 4
        print(f"[blender_director] Render Engine: CYCLES ({scene.cycles.device} {gpu_backend or ''} {gpu_name}, {w_val}x{h_val}@{fps_val}fps, samples={scene.cycles.samples})")
        return "CYCLES"

    avail = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    eevee_id = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in avail else "BLENDER_EEVEE"
    scene.render.engine = eevee_id
    ee = scene.eevee
    if is_cloud_cpu:
        ee.taa_render_samples = samples_val if samples_val is not None else 2
        if hasattr(ee, "use_shadows"):
            ee.use_shadows = True
        if hasattr(ee, "shadow_resolution_scale"):
            ee.shadow_resolution_scale = 0.65
        if hasattr(ee, "use_bloom"):
            ee.use_bloom = False
        # Tight sun angle eliminates coarse stippled shadow jitter noise at low EEVEE samples
        for lt in bpy.data.lights:
            if lt.type == "SUN":
                lt.angle = math.radians(0.6)
        print(f"[blender_director] Cloud CPU EEVEE mode active: shadows=True(0.65, sharp_sun), bloom=False, sss=0, samples={ee.taa_render_samples}")
    else:
        ee.taa_render_samples = samples_val or 24
        if hasattr(ee, "use_shadows"):
            ee.use_shadows = True
        if hasattr(ee, "shadow_resolution_scale"):
            ee.shadow_resolution_scale = 0.85
        if hasattr(ee, "use_bloom"):
            ee.use_bloom = True
        setup_bloom_compositor()
    if hasattr(ee, "use_fast_gi"):
        ee.use_fast_gi = False
    elif hasattr(ee, "use_gtao"):
        ee.use_gtao = False
    if hasattr(ee, "use_raytracing"):
        ee.use_raytracing = False
    if hasattr(ee, "use_volumetric_shadows"):
        ee.use_volumetric_shadows = False
    print(f"[blender_director] Render Engine: {eevee_id} ({w_val}x{h_val}@{fps_val}fps, samples={ee.taa_render_samples})")
    return eevee_id


def _ensure_rigs_evaluated(rigs: dict[str, dict]) -> list[str]:
    """Force hide_viewport=False across all character rigs, joints, children, and armatures so depsgraph always evaluates."""
    repaired: list[str] = []
    for cid, rig in rigs.items():
        root_obj = rig.get("root")
        candidates: list[bpy.types.Object] = []
        for k in ("root", "pelvis", "torso", "head", "arm_l", "arm_r", "leg_l", "leg_r"):
            if rig.get(k) is not None:
                candidates.append(rig[k])
        if root_obj is not None:
            candidates.extend(root_obj.children_recursive)
        seen: set[int] = set()
        for obj in candidates:
            if id(obj) in seen:
                continue
            seen.add(id(obj))
            if getattr(obj, "hide_viewport", False):
                obj.hide_viewport = False
                repaired.append(f"{cid}:{obj.name}")
    for obj in bpy.data.objects:
        if obj.type == "ARMATURE" and obj.hide_viewport:
            obj.hide_viewport = False
            repaired.append(f"armature:{obj.name}")
    if repaired:
        print(f"[blender_director] Forced hide_viewport=False on {len(repaired)} rig objects: {repaired[:6]}")
    return repaired


def _rig_is_evaluated(rig: dict) -> bool:
    for k in ("root", "torso", "head", "arm_l", "arm_r", "leg_l", "leg_r"):
        obj = rig.get(k)
        if obj is not None and getattr(obj, "hide_viewport", False):
            return False
    return True


def _rig_has_motion_in_shot(rig: dict, f0: int, f1: int) -> bool:
    """Return True if any joint/root keyframe changes value inside [f0..f1]."""
    def _iter_fcurves(owner):
        ad = getattr(owner, "animation_data", None)
        if not ad or not ad.action:
            return []
        try:
            import bpy_extras.anim_utils as anim_utils
            cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
            if cb:
                return list(cb.fcurves)
        except Exception:
            pass
        return list(getattr(ad.action, "fcurves", []))

    for k in ("root", "torso", "head", "arm_l", "arm_r", "leg_l", "leg_r"):
        obj = rig.get(k)
        if obj is None:
            continue
        for fc in _iter_fcurves(obj):
            vals = [
                kp.co[1]
                for kp in fc.keyframe_points
                if (f0 - 0.5) <= kp.co[0] <= (f1 + 0.5)
            ]
            if len(vals) >= 2 and (max(vals) - min(vals)) > 1e-3:
                return True
    return False


def _detect_camera_blockers(
    rigs: dict[str, dict],
    action_props: dict[tuple[str, str], dict],
    set_name: str,
    desired_props: set[tuple[str, str]],
    hidden_actors: set[str],
    focus_id: str,
    l0: Vector,
    l1: Vector,
    lk0: Vector,
    lk1: Vector,
) -> list[str]:
    """Identify any visible non-focus actor or un-targeted prop sitting directly on the lens sightline."""
    blockers: list[str] = []
    cam_mid = l0.lerp(l1, 0.5)
    look_mid = lk0.lerp(lk1, 0.5)
    seg_vec = look_mid - cam_mid
    seg_len = max(0.2, seg_vec.length)

    for cid, rig in rigs.items():
        if cid == focus_id or cid in hidden_actors:
            continue
        r_loc = rig["root"].location
        if r_loc.z < -5.0:
            continue
        proj = ((r_loc.x - cam_mid.x) * seg_vec.x + (r_loc.y - cam_mid.y) * seg_vec.y) / (seg_len * seg_len)
        if 0.08 <= proj <= 0.78:
            d_ray = _dist_point_to_seg_xy(r_loc.x, r_loc.y, cam_mid.x, cam_mid.y, look_mid.x, look_mid.y)
            if d_ray < 0.65:
                blockers.append(f"actor:{cid}")

    for (env_k, pt_name), p_rig in action_props.items():
        # Only inspect props that are ACTUALLY VISIBLE in this shot (never hidden props)
        if env_k != set_name or (env_k, pt_name) not in desired_props:
            continue
        wp = Vector(p_rig["world_pos"])
        # Do not flag a focal prop situated right around look_mid
        if (wp - look_mid).length < 0.90:
            continue
        proj = ((wp.x - cam_mid.x) * seg_vec.x + (wp.y - cam_mid.y) * seg_vec.y) / (seg_len * seg_len)
        if 0.03 <= proj <= 0.62:
            d_ray = _dist_point_to_seg_xy(wp.x, wp.y, cam_mid.x, cam_mid.y, look_mid.x, look_mid.y)
            if d_ray < 0.58:
                blockers.append(f"prop:{pt_name}")
    return blockers


def _set_vis(obj: bpy.types.Object, frame: int, visible: bool):
    prev = bpy.context.preferences.edit.keyframe_new_interpolation_type
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "CONSTANT"
    obj.hide_render = not visible
    obj.keyframe_insert("hide_render", frame=frame)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = prev


def _set_vis_tree(obj: bpy.types.Object, frame: int, visible: bool):
    """Toggle hide_render on an Empty/prop root and every descendant object cleanly."""
    prev = bpy.context.preferences.edit.keyframe_new_interpolation_type
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "CONSTANT"
    for target in (obj, *obj.children_recursive):
        target.hide_render = not visible
        target.keyframe_insert("hide_render", frame=frame)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = prev


def _apply_bezier_auto_clamped(obj: bpy.types.Object):
    """Apply smooth BEZIER AUTO_CLAMPED handles across Blender 5.x Slotted Actions and 4.x Actions."""
    if not obj.animation_data or not obj.animation_data.action:
        return
    try:
        import bpy_extras.anim_utils as anim_utils

        cb = anim_utils.action_get_channelbag_for_slot(
            obj.animation_data.action, obj.animation_data.action_slot
        )
        if cb:
            for fc in cb.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"
    except Exception:
        pass


def _set_pose(
    rig: dict,
    frame: int,
    loc: tuple[float, float, float] | None = None,
    rot_z: float | None = None,
    walk: float = 0.0,
    arm_l_x: float = 0.0,
    arm_r_x: float = 0.0,
    arm_l_y: float = 0.0,
    arm_r_y: float = 0.0,
    torso_x: float = 0.0,
    head_x: float = 0.0,
    head_z: float = 0.0,
    jump_z: float = 0.0,
    scale_mult: float | None = None,
    squash_z: float = 1.0,
):
    if loc is not None:
        rig["root"].location = (loc[0], loc[1], loc[2] + jump_z)
        rig["root"].keyframe_insert("location", frame=frame)
    if rot_z is not None:
        rig["root"].rotation_euler = (0.0, 0.0, rot_z)
        rig["root"].keyframe_insert("rotation_euler", frame=frame)
    if scale_mult is not None or abs(squash_z - 1.0) > 0.001:
        base_s = float(rig.get("base_scale", 1.0)) * float(scale_mult if scale_mult is not None else 1.0)
        sq = max(0.84, min(1.18, float(squash_z)))
        xy_mult = 1.0 / math.sqrt(sq)
        rig["root"].scale = (base_s * xy_mult, base_s * xy_mult, base_s * sq)
        rig["root"].keyframe_insert("scale", frame=frame)

    swing = math.sin(walk) * 0.65
    rig["leg_l"].rotation_euler = (swing, 0.0, 0.0)
    rig["leg_r"].rotation_euler = (-swing, 0.0, 0.0)
    rig["arm_l"].rotation_euler = (-swing * 0.78 - arm_l_x, -arm_l_y, 0.0)
    rig["arm_r"].rotation_euler = (swing * 0.78 - arm_r_x, -arm_r_y, 0.0)
    rig["torso"].rotation_euler = (torso_x, 0.0, 0.0)
    rig["head"].rotation_euler = (head_x, 0.0, head_z)

    for k in ("leg_l", "leg_r", "arm_l", "arm_r", "torso", "head"):
        rig[k].keyframe_insert("rotation_euler", frame=frame)


def _animate_speech_and_blinks(
    rig: dict,
    s: dict,
    f0: int,
    f1: int,
    fps_val: float,
    e0: str,
    e1: str,
    look_x: float = 0.0,
    is_speaker: bool = True,
):
    """Drive 3D facial expressions, focal pupil look tracking, blinks & syllable speech mouth sync."""
    f_mid = (f0 + f1) // 2
    set_face_expression(rig, f0, e0, look_x=look_x, interp="BEZIER")

    # Add brisk natural eye blink only on long shots (>= 1.6s) early at ~25% so mid-shot reaction stays bright and open
    blink_len = max(2, int(round(0.055 * fps_val)))
    dur_fr = f1 - f0
    if dur_fr >= max(24, int(round(1.6 * fps_val))):
        b_fr = f0 + int(round(dur_fr * 0.22))
        b_end = b_fr + blink_len * 2
        if b_fr > f0 + 3 and b_end < f_mid - max(4, int(round(0.10 * fps_val))):
            set_face_expression(rig, b_fr, e0, look_x=look_x, interp="CONSTANT")
            set_face_expression(rig, b_fr + blink_len, "blink_closed", look_x=look_x, interp="CONSTANT")
            set_face_expression(rig, b_end, e0, look_x=look_x, interp="CONSTANT")
    if f_mid > f0 + 4:
        set_face_expression(rig, f_mid, e1, look_x=look_x, interp="BEZIER")

    # Sync mouth cavity open/close dynamically to exact spoken word timestamps
    words = s.get("words") or []
    if is_speaker and words:
        last_kf = f0 - 10
        step_min = max(2, int(round(0.07 * fps_val)))
        for wi, w in enumerate(words):
            wf0 = max(f0 + 1, min(f1 - 3, int(round(float(w.get("start", 0.0)) * fps_val))))
            wf1 = max(wf0 + 2, min(f1 - 1, int(round(float(w.get("end", 0.0)) * fps_val))))
            wf_mid = (wf0 + wf1) // 2
            if wf_mid - last_kf < step_min:
                continue
            wlen = len(re.sub(r"[^a-zA-Z]", "", str(w.get("word", ""))))
            op = 0.48 + 0.38 * (min(6, max(1, wlen)) / 6.0)
            w_mult = 0.90 if wi % 2 == 0 else 1.06
            set_face_mouth_open(rig, wf_mid, op, width_mult=w_mult)
            if wf1 < f1 - 2 and (wf1 - wf_mid) >= 2:
                set_face_mouth_open(rig, wf1, 0.22, width_mult=0.92)
            last_kf = wf_mid


def _dist_point_to_seg_xy(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    denom = dx * dx + dy * dy
    if denom <= 1e-8:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / denom))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _point_in_obstacles(env: str, lx: float, ly: float, margin: float = 0.42) -> list[str]:
    """Return names of any static ENV_OBSTACLES collided by local (lx, ly) within margin."""
    hits: list[str] = []
    for x0, y0, x1, y1, label in ENV_OBSTACLES.get(env, ()):
        if (x0 - margin) <= lx <= (x1 + margin) and (y0 - margin) <= ly <= (y1 + margin):
            hits.append(label)
    return hits


def _snap_ground_z(set_name: str, lx: float, ly: float, oz: float) -> float:
    """Return local surface elevation (e.g., house porch/steps/walkway) so characters stay flush."""
    if set_name == "house_exterior":
        if -3.6 <= lx <= 3.6 and 2.75 <= ly <= 4.35:
            return oz + 0.28
        if -1.05 <= lx <= 1.05 and 2.08 <= ly < 2.75:
            return oz + 0.16
        if -1.05 <= lx <= 1.05 and -4.8 <= ly < 2.08:
            return oz + 0.03
        if -9.5 <= lx <= 9.5 and -6.5 <= ly <= -4.7:
            return oz + 0.09
    return oz


def _resolve_prop_placement(env: str, prop_type: str, s: dict, slots: dict) -> tuple[tuple[float, float, float], float]:
    """Return world (x, y, z), rot_z where each 1:1 action prop stands cleanly grounded and non-overlapping."""
    ox, oy, oz = SET_OFFSETS.get(env, SET_OFFSETS["town_square"])
    focus_id = s.get("focus", "gw")
    if focus_id not in slots:
        focus_id = "gw"
    gx, gy, gz, _ = slots.get("gw", (-0.85, -0.45, 0.0, 0.16))
    mx, my, mz, _ = slots.get("max", slots.get("leo", (0.95, -0.35, 0.0, -0.28)))

    if prop_type == "wall_socket_cord":
        if env in ("town_square", "haunted_park", "gravity_city"):
            return (ox - 2.35, oy + 2.15, oz + 0.0), 0.0
        if env == "house_exterior":
            return (ox - 3.65, oy + 1.15, oz + 0.0), 0.20
        if env == "billionaire_bunker":
            return (ox + 0.55, oy + 1.45, oz + 0.0), 0.0
        if env == "school_hallway":
            return (ox + 1.80, oy + 1.85, oz + 0.0), 0.0
        return (ox + 1.45, oy + 1.65, oz + 0.0), 0.0

    if prop_type == "door":
        # Always mount doors cleanly onto perimeter walls / walled cottage entrances (never floating mid-lane!)
        if env == "house_exterior":
            return (ox + 0.0, oy + 4.70, oz + 0.28), 0.0
        if env == "school_hallway":
            return (ox + 3.22, oy + 2.65, oz + 0.0), -math.pi * 0.5
        if env == "kitchen":
            return (ox + 4.82, oy + 1.80, oz + 0.0), -math.pi * 0.5
        if env == "living_room":
            return (ox - 4.82, oy + 1.25, oz + 0.0), math.pi * 0.5
        if env in ("town_square", "haunted_park", "gravity_city"):
            return (ox - 3.95, oy + 5.65, oz + 0.0), 0.26
        return (ox - 3.15, oy + 4.45, oz + 0.0), 0.15

    if prop_type == "cat_pet":
        # Grounded black-indigo cat Lust right-front of Greyish-wolf (zero overlap with gw)
        return (ox + gx + 0.74, oy + gy - 0.16, _snap_ground_z(env, gx + 0.74, gy - 0.16, oz)), -0.15

    if prop_type == "ginger_cat":
        # Grounded orange tabby Ginger left-front of Max (never collides with cat_pet or max)
        return (ox + mx - 0.74, oy + my - 0.16, _snap_ground_z(env, mx - 0.74, my - 0.16, oz)), 0.18

    if prop_type == "dog_pet":
        return (ox + gx + 0.78, oy + gy - 0.22, _snap_ground_z(env, gx + 0.78, gy - 0.22, oz)), -0.18

    if prop_type == "smoke_plume":
        if env == "school_hallway":
            return (ox + 2.10, oy + 1.85, oz + 0.0), 0.0
        if env == "house_exterior":
            return (ox + 0.25, oy + 1.35, _snap_ground_z(env, 0.25, 1.35, oz)), 0.0
        if env in ("billionaire_bunker", "kitchen", "living_room"):
            return (ox + 0.15, oy + 1.35, oz + 0.0), 0.0
        return (ox + 0.25, oy + 1.15, oz + 0.0), 0.0

    if prop_type == "floor_hatch":
        if env == "school_hallway":
            return (ox + 0.05, oy + 2.15, oz + 0.0), 0.0
        if env == "billionaire_bunker":
            return (ox - 0.10, oy + 1.10, oz + 0.0), 0.0
        if env == "house_exterior":
            return (ox + 2.45, oy - 0.85, oz + 0.0), 0.0
        if env == "kitchen":
            return (ox - 2.35, oy - 0.95, oz + 0.0), 0.0
        if env == "living_room":
            return (ox - 0.35, oy + 0.35, oz + 0.0), 0.0
        return (ox - 0.15, oy + 1.25, oz + 0.0), 0.0

    if prop_type == "iron_gate":
        if env == "house_exterior":
            return (ox + 0.0, oy - 2.55, oz + 0.0), 0.0
        if env == "billionaire_bunker":
            return (ox + 0.0, oy + 2.35, oz + 0.0), 0.0
        if env == "school_hallway":
            return (ox + 0.0, oy + 3.15, oz + 0.0), 0.0
        return (ox + 0.0, oy + 1.65, oz + 0.0), 0.0

    if prop_type == "gift_box":
        return (ox + gx - 0.76, oy + gy - 0.24, _snap_ground_z(env, gx - 0.76, gy - 0.24, oz)), 0.22

    if prop_type == "suitcase":
        if env == "living_room":
            return (ox + 0.15, oy - 1.35, oz + 0.0), 0.20
        if env == "town_square":
            return (ox - 2.35, oy - 1.55, oz + 0.0), 0.22
        if env == "house_exterior":
            return (ox - 1.95, oy - 0.90, oz + 0.0), 0.18
        return (ox - 1.65, oy + 0.35, oz + 0.0), 0.18

    if prop_type == "ladder":
        if env == "town_square":
            return (ox - 3.65, oy + 4.45, oz + 0.0), 0.22
        if env == "house_exterior":
            return (ox - 3.25, oy + 1.85, oz + 0.0), 0.25
        if env == "billionaire_bunker":
            return (ox - 2.65, oy + 3.15, oz + 0.0), 0.15
        return (ox - 2.55, oy + 2.85, oz + 0.0), 0.15

    if prop_type == "counter_display":
        if env == "town_square":
            return (ox + 0.05, oy + 1.45, oz + 0.0), 0.0
        if env == "living_room":
            return (ox + 1.65, oy + 0.45, oz + 0.0), -0.25
        if env == "billionaire_bunker":
            return (ox + 1.85, oy + 0.85, oz + 0.0), -0.22
        return (ox + 1.65, oy + 1.05, oz + 0.0), -0.20

    if prop_type == "house_plaque":
        if env == "town_square":
            return (ox - 2.45, oy + 2.25, oz + 0.0), 0.20
        if env == "house_exterior":
            return (ox + 2.15, oy + 1.10, oz + 0.0), -0.18
        if env == "living_room":
            return (ox - 0.95, oy + 2.05, oz + 0.0), 0.12
        return (ox - 1.05, oy + 1.95, oz + 0.0), 0.16

    if prop_type in ("food_plate", "alarm_clock", "laptop", "folder", "coffee_cup", "phone", "treasure_gold", "book"):
        # Placed on real ENV_TABLE_SURFACES (kitchen dining table / living_room coffee table) or grounded oak table
        per_prop_dx = {
            "food_plate": -0.35,
            "alarm_clock": -0.65,
            "laptop": 0.10,
            "folder": -0.25,
            "coffee_cup": 0.55,
            "phone": -0.15,
            "treasure_gold": 0.35,
            "book": 0.20,
        }.get(prop_type, 0.0)
        if env in ENV_TABLE_SURFACES:
            tx, ty, tz = ENV_TABLE_SURFACES[env]
            dy_s = 0.08 if prop_type in ("coffee_cup", "alarm_clock") else -0.06
            return (ox + tx + per_prop_dx * 0.70, oy + ty + dy_s, oz + tz), 0.0
        if env == "billionaire_bunker":
            return (ox + 1.75 + per_prop_dx * 0.35, oy + 0.55, oz + 0.0), 0.0
        if env == "school_hallway":
            return (ox - 0.35 + per_prop_dx * 0.35, oy + 1.45, oz + 0.0), 0.0
        if env == "house_exterior":
            return (ox + 2.45 + per_prop_dx * 0.4, oy - 0.65, oz + 0.0), 0.0
        return (ox + 0.15 + per_prop_dx, oy + 0.65, oz + 0.0), 0.0

    if prop_type == "bell":
        if env == "town_square":
            return (ox - 2.35, oy + 1.05, oz + 0.0), 0.15
        return (ox - 1.55, oy + 1.55, oz + 0.0), 0.15

    if prop_type in ("chalkboard_toast", "chalkboard_quiz"):
        return (ox + 0.05, oy + 0.85, oz + 0.0), 0.0
    if prop_type in ("golden_mic", "beam_stream"):
        if env == "town_square":
            return (ox + 2.65, oy + 1.95, oz + 0.0), -0.15
        return (ox + 1.55, oy + 1.45, oz + 0.0), -0.15
    if prop_type.startswith("signboard_"):
        return (ox + 1.45, oy + 0.85, oz + 0.0), 0.16
    if prop_type == "lock_jaw_chip":
        return (ox + 0.25, oy + 0.15, oz + 0.0), 0.0
    if prop_type == "spaceship_console":
        return (ox + 1.45, oy + 0.95, oz + 0.0), -0.45
    if prop_type == "red_button":
        if env == "school_hallway":
            return (ox - 1.85, oy + 0.35, oz + 0.0), 0.25
        return (ox - 1.85, oy + 0.55, oz + 0.0), 0.15
    if prop_type == "lever":
        if env == "school_hallway":
            return (ox + 1.85, oy + 0.95, oz + 0.0), -0.25
        return (ox + 1.75, oy + 0.65, oz + 0.0), -0.20
    if prop_type == "laser_blaster":
        return (ox + 1.55, oy + 0.25, oz + 0.0), -0.20
    if prop_type == "vehicle":
        if env == "school_hallway":
            return (ox + 0.05, oy + 6.95, oz + 0.0), 0.0
        return (ox + 2.65, oy - 3.65, oz + 0.0), -0.45
    if prop_type == "giant_ruler":
        return (ox + 1.65, oy + 1.55, oz + 0.0), 0.0
    return (ox + 0.85, oy + 0.55, oz + 0.0), 0.0


def _compute_shot_camera(s: dict, ox: float, oy: float, oz: float, slots: dict, active_prop_pos: Vector | None = None):
    focus_id = s.get("focus", "gw")
    if focus_id not in slots:
        focus_id = "gw"
    set_n = s.get("environment_type") or s.get("set") or "town_square"
    fx, fy, fz, frot = slots[focus_id]
    target = Vector((ox + fx, oy + fy, _snap_ground_z(set_n, fx, fy, oz + fz) + 1.40))

    gx, gy, gz, _ = slots.get("gw", (-0.85, -0.45, 0.0, 0.16))
    gw_target = Vector((ox + gx, oy + gy, _snap_ground_z(set_n, gx, gy, oz + gz) + 1.44))
    is_indoor = set_n in ("kitchen", "living_room", "school_hallway", "spaceship_bridge", "underwater_lab", "billionaire_bunker", "shrink_school")

    cam_preset = s.get("camera_move") or s.get("cam") or "push_in"
    mood = s.get("mood", "curious")
    lens0, lens1 = 24.0, 24.0
    roll0, roll1 = 0.0, 0.0

    if cam_preset == "dutch_hook":
        center_t = gw_target.lerp(target, 0.35)
        dist_y = -4.2 if is_indoor else -5.2
        l0 = Vector((center_t.x - 0.45, oy + dist_y, oz + 1.72))
        l1 = Vector((center_t.x + 0.15, oy + dist_y + 0.80, oz + 1.64))
        lk0, lk1 = center_t + Vector((0, 0, 0.14)), center_t + Vector((0, 0, 0.04))
        roll0, roll1 = math.radians(11.5), math.radians(5.5)
        lens0, lens1 = 24.0, 26.5
    elif active_prop_pos is not None and (s.get("custom_props") or [""])[0] == "wall_socket_cord" and s.get("gw_action") in ("lean_in", "point_prop", "grab_plug", "pull_plug", "yank"):
        # Unobstructed 3/4 Gneef medium-shot showing FULL Greyish-wolf head/goggles AND plug/cord at z=1.09!
        pt = active_prop_pos + Vector((0.0, 0.0, 1.15))
        gw_act = s.get("gw_action")
        if gw_act in ("lean_in", "point_prop"):
            l0 = Vector((pt.x + 1.55, pt.y - 3.35, pt.z + 0.48))
            l1 = Vector((pt.x + 1.25, pt.y - 2.85, pt.z + 0.38))
            lk0 = Vector((pt.x - 0.35, pt.y - 0.15, pt.z + 0.25))
            lk1 = Vector((pt.x - 0.38, pt.y - 0.25, pt.z + 0.22))
            lens0, lens1 = 24.0, 26.5
        elif gw_act == "grab_plug":
            l0 = Vector((pt.x + 1.18, pt.y - 2.75, pt.z + 0.36))
            l1 = Vector((pt.x + 0.96, pt.y - 2.35, pt.z + 0.30))
            lk0 = Vector((pt.x - 0.40, pt.y - 0.24, pt.z + 0.22))
            lk1 = Vector((pt.x - 0.42, pt.y - 0.32, pt.z + 0.20))
            lens0, lens1 = 24.5, 28.0
        else:  # pull_plug / yank -> full torso/head/plug clear!
            l0 = Vector((pt.x + 1.28, pt.y - 2.95, pt.z + 0.38))
            l1 = Vector((pt.x + 0.98, pt.y - 2.45, pt.z + 0.30))
            lk0 = Vector((pt.x - 0.44, pt.y - 0.28, pt.z + 0.22))
            lk1 = Vector((pt.x - 0.48, pt.y - 0.38, pt.z + 0.20))
            roll0, roll1 = math.radians(3.5), math.radians(7.0)
            lens0, lens1 = 24.0, 29.0
    elif cam_preset == "prop_insert" and active_prop_pos is not None:
        pt = active_prop_pos
        sprops = set(s.get("custom_props") or [])
        if "beam_stream" in sprops or "golden_mic" in sprops:
            l0 = Vector((pt.x - 0.65, pt.y - 4.15, pt.z + 1.55))
            l1 = Vector((pt.x + 0.35, pt.y - 3.55, pt.z + 1.60))
            lk0 = Vector((pt.x - 0.25, pt.y, pt.z + 1.30))
            lk1 = Vector((pt.x - 0.10, pt.y, pt.z + 1.40))
            lens0, lens1 = 24.0, 27.0
        elif "door" in sprops:
            # Frame walled doorway straight from clear room center, never clipping hallway walls
            if set_n == "school_hallway":
                l0 = Vector((ox - 0.65, oy - 0.65, oz + 1.68))
                l1 = Vector((ox - 0.25, oy + 0.15, oz + 1.62))
                lk0 = Vector((pt.x - 0.25, pt.y - 0.15, pt.z + 1.35))
                lk1 = Vector((pt.x - 0.20, pt.y, pt.z + 1.38))
            elif set_n == "kitchen":
                l0 = Vector((ox + 0.35, oy - 1.45, oz + 1.65))
                l1 = Vector((ox + 0.85, oy - 0.85, oz + 1.60))
                lk0 = Vector((pt.x - 0.25, pt.y, pt.z + 1.35))
                lk1 = Vector((pt.x - 0.20, pt.y, pt.z + 1.38))
            elif set_n == "living_room":
                l0 = Vector((ox + 0.45, oy - 0.85, oz + 1.65))
                l1 = Vector((ox - 0.15, oy - 0.35, oz + 1.60))
                lk0 = Vector((pt.x + 0.25, pt.y, pt.z + 1.35))
                lk1 = Vector((pt.x + 0.20, pt.y, pt.z + 1.38))
            else:
                l0 = Vector((pt.x + 0.95, pt.y - 4.05, pt.z + 1.65))
                l1 = Vector((pt.x + 0.65, pt.y - 3.45, pt.z + 1.58))
                lk0 = Vector((pt.x, pt.y, pt.z + 1.35))
                lk1 = Vector((pt.x, pt.y, pt.z + 1.38))
            lens0, lens1 = 24.0, 26.5
        elif sprops & {"cat_pet", "ginger_cat", "gift_box", "suitcase", "book", "folder", "phone"}:
            # Keep both standing hero & floor/desk prop cleanly centered together without clipping hero off-frame!
            p_z_off = 0.85 if (sprops & {"book", "folder", "phone"}) else 0.42
            mid_p = target.lerp(pt + Vector((0, 0, p_z_off)), 0.45)
            l0 = mid_p + Vector((0.35, -3.65, 0.52))
            l1 = mid_p + Vector((-0.15, -3.15, 0.40))
            lk0 = mid_p
            lk1 = mid_p
            lens0, lens1 = 24.0, 26.5
        elif sprops & {"laptop", "coffee_cup", "food_plate", "alarm_clock", "treasure_gold", "counter_display", "house_plaque"}:
            pt_top = pt + Vector((0, 0, 0.95))
            l0 = pt_top + Vector((0.45, -3.15, 0.52))
            l1 = pt_top + Vector((-0.15, -2.65, 0.42))
            lk0 = pt_top + Vector((0.0, 0.0, 0.05))
            lk1 = pt_top + Vector((0.0, 0.0, 0.05))
            lens0, lens1 = 24.5, 27.5
        elif "lock_jaw_chip" in sprops:
            l0 = target + Vector((-0.55, -2.95, 0.38))
            l1 = target + Vector((0.12, -2.35, 0.26))
            lk0 = target + Vector((0.10, 0.0, 0.32))
            lk1 = target + Vector((0.15, 0.0, 0.28))
            lens0, lens1 = 24.5, 29.0
        else:
            pt_mid = pt + Vector((0, 0, 0.95))
            l0 = pt_mid + Vector((0.55, -3.15, 0.48))
            l1 = pt_mid + Vector((-0.15, -2.65, 0.38))
            lk0 = pt_mid
            lk1 = pt_mid
            lens0, lens1 = 24.0, 27.0
    elif cam_preset == "wide_establish":
        center_t = gw_target.lerp(target, 0.35)
        if is_indoor:
            l0 = Vector((ox - 0.55, oy - 4.9, oz + 2.00))
            l1 = Vector((ox + 0.30, oy - 4.1, oz + 1.88))
        else:
            l0 = Vector((ox - 1.2, oy - 7.4, oz + 2.75))
            l1 = Vector((ox + 0.4, oy - 6.1, oz + 2.38))
        lk0, lk1 = center_t + Vector((0, 0, 0.12)), center_t
    elif cam_preset in ("closeup_face", "crash_zoom", "freeze_frame", "whip_pan"):
        fwd = Vector((math.sin(frot), -math.cos(frot), 0.0))
        side = Vector((math.cos(frot), math.sin(frot), 0.0))
        t_face = target + Vector((0, 0, 0.38))
        l0 = t_face + fwd * 2.55 - side * 0.20 + Vector((0, 0, 0.06))
        l1 = t_face + fwd * 2.22 + side * 0.12 + Vector((0, 0, 0.03))
        lk0, lk1 = t_face, t_face
        if cam_preset == "crash_zoom":
            lens0, lens1 = 24.0, 32.5
        elif cam_preset == "freeze_frame":
            lens0, lens1 = 26.0, 27.5
        elif mood in ("reveal", "panic"):
            lens0, lens1 = 24.0, 28.0
    elif cam_preset == "over_shoulder":
        if focus_id != "gw":
            side_sign = 1.0 if target.x >= gw_target.x else -1.0
            l0 = gw_target + Vector((side_sign * 1.45, -2.40, 0.42))
            l1 = gw_target + Vector((side_sign * 1.25, -2.05, 0.38))
            lk0 = gw_target.lerp(target, 0.72) + Vector((0.0, 0.0, 0.08))
            lk1 = gw_target.lerp(target, 0.78) + Vector((0.0, 0.0, 0.06))
        else:
            mid = gw_target.lerp(target, 0.52) + Vector((0.10, 0, 0.08))
            l0 = gw_target + Vector((-1.35, -3.05, 0.46))
            l1 = gw_target + Vector((-1.05, -2.65, 0.40))
            lk0, lk1 = mid, mid
    elif cam_preset == "low_angle_hero":
        l0 = target + Vector((-1.25, -4.3, -0.58))
        l1 = target + Vector((0.80, -3.6, -0.42))
        lk0, lk1 = target + Vector((0, 0, 0.48)), target + Vector((0, 0, 0.62))
        if mood in ("reveal", "panic"):
            lens0, lens1 = 24.0, 28.0
    elif cam_preset == "pull_out":
        l0 = target + Vector((0.0, -2.8, 0.35))
        l1 = target + Vector((-0.55, -5.0, 0.72))
        lk0, lk1 = target, target + Vector((0, 0, 0.1))
    elif cam_preset == "orbit_left":
        l0 = target + Vector((-2.6, -4.3, 0.72))
        l1 = target + Vector((-0.5, -5.0, 0.56))
        lk0, lk1 = target, target
    elif cam_preset == "chase_follow":
        l0 = gw_target + Vector((-1.4, -4.4, 0.80))
        l1 = gw_target + Vector((0.9, -2.5, 0.65))
        lk0, lk1 = gw_target, gw_target + Vector((0, 1.3, 0.1))
    else:  # push_in / fallback
        dist_y = -4.0 if is_indoor else -4.6
        l0 = target + Vector((-0.50, dist_y, 0.42))
        l1 = target + Vector((-0.10, dist_y + 0.90, 0.28))
        lk0, lk1 = target, target
        if mood in ("reveal", "panic"):
            lens0, lens1 = 24.0, 27.5

    # Clamp indoor hallway/kitchen camera X inside clear open lanes so camera never clips inside lockers or furniture
    if set_n == "school_hallway":
        for v in (l0, l1):
            v.x = max(ox - 1.85, min(ox + 1.85, v.x))
    elif set_n == "kitchen":
        for v in (l0, l1):
            v.x = max(ox - 3.20, min(ox + 1.05, v.x))
            v.y = max(oy - 5.50, min(oy + 2.40, v.y))

    return l0, l1, lk0, lk1, lens0, lens1, roll0, roll1, focus_id, cam_preset


def _camera_euler(cam_pos: Vector, look_pos: Vector, roll_rad: float = 0.0) -> Euler:
    quat = (look_pos - cam_pos).to_track_quat("-Z", "Y")
    if abs(roll_rad) > 1e-4:
        quat = quat @ Euler((0.0, 0.0, roll_rad), "XYZ").to_quaternion()
    return quat.to_euler()


def load_learned_visual_rules() -> dict:
    """Read visual_enforcements from LEARNED_LESSONS.md so past mistakes are never repeated."""
    if not LESSONS_PATH.exists():
        return {}
    try:
        raw = LESSONS_PATH.read_text(encoding="utf-8")
        m = re.search(r"<!--\s*LEARNED_RULES_JSON_START\s*(.*?)\s*LEARNED_RULES_JSON_END\s*-->", raw, re.DOTALL)
        if m:
            data = json.loads(m.group(1))
            vis = data.get("visual_enforcements")
            if isinstance(vis, dict):
                return vis
    except Exception:
        pass
    return {}


def build_and_animate(timeline: dict, render_fps: int | None = None, cloud_mode: bool = False):
    clear_scene()
    fps_val = float(render_fps if render_fps is not None else timeline.get("fps") or RENDER_FPS)
    fps_scale = max(0.25, fps_val / 60.0)
    visual_rules = load_learned_visual_rules()
    if visual_rules:
        print(f"[blender_director] Enforcing {len(visual_rules)} visual rules from {LESSONS_PATH.name} (fps={fps_val:g}, cloud={cloud_mode})")
    shots = timeline["shots"]
    used_envs = {s.get("environment_type") or s.get("set") or "town_square" for s in shots}
    primary_env = timeline.get("environment_type") or (shots[0].get("set") if shots else "town_square")
    light_rig = setup_world_and_lighting(primary_env, active_envs=used_envs)

    total_frames = int(timeline["total_frames"])
    if visual_rules.get("always_dutch_hook_frame0", True) and shots:
        if (shots[0].get("camera_move") or shots[0].get("cam")) != "dutch_hook":
            shots[0]["camera_move"] = "dutch_hook"
            shots[0]["cam"] = "dutch_hook"

    # Lazy build ONLY universes used in this episode (keeps EEVEE super fast)
    env_props: dict[str, dict] = {}
    env_mesh_counts: dict[str, int] = {}
    for env in sorted(used_envs):
        env_props[env] = build_universe_environment(env)
        env_mesh_counts[env] = count_env_meshes(env_props[env].get("root"))

    # Always spawn Greyish-wolf protagonist
    gw = build_greyish_wolf("GreyishWolf")
    gw["base_scale"] = 1.0
    rigs: dict[str, dict] = {"gw": gw}

    # Spawn cast (human NPCs or procedural aliens / robots / ghosts / monsters)
    home_friendly_presets = {"best_friend_boy", "best_friend_girl", "mom", "dad", "neighbor"}
    for idx_c, c in enumerate(timeline.get("cast", [])):
        cid = c["id"]
        preset = c.get("preset", "townsperson")
        rigs[cid] = build_custom_character(f"NPC_{cid}_{preset}", preset)
        # Ensure slot mapping exists for every environment in this episode
        for env in used_envs:
            if cid not in SET_SLOTS[env]:
                SET_SLOTS[env][cid] = GENERIC_FALLBACK_SLOTS[idx_c % len(GENERIC_FALLBACK_SLOTS)]
                if env != "kitchen" or preset in home_friendly_presets:
                    SET_DEFAULT_MEMBERS.setdefault(env, {"gw"}).add(cid)

    # Guarantee all spawned animation rigs stay viewport-enabled (hide_viewport = False)
    _ensure_rigs_evaluated(rigs)

    # Extra townspeople across outdoor plaza sets kept well outside foreground slots & furniture obstacles
    for bg_env, bg_list in [
        ("town_square", [("BgTown1", "townsperson", (-4.8, 7.6, 0.0), 0.35, "happy"),
                         ("BgTown2", "neighbor", (5.0, 6.8, 0.0), -0.45, "curious"),
                         ("BgTown3", "shopkeeper", (-5.6, -2.8, 0.0), 0.52, "neutral")]),
        ("haunted_park", [("BgPark1", "townsperson", (-4.4, 1.6, 0.0), 0.4, "curious"),
                          ("BgPark2", "neighbor", (4.4, 2.2, 0.0), -0.35, "happy")]),
        ("gravity_city", [("BgGrav1", "townsperson", (-4.8, 3.2, 0.0), 0.3, "happy"),
                          ("BgGrav2", "neighbor", (4.8, 3.2, 0.0), -0.3, "curious")]),
    ]:
        if bg_env in used_envs:
            box_ox, box_oy, box_oz = SET_OFFSETS.get(bg_env, (0.0, 0.0, 0.0))
            for bname, bpreset, (bx, by, bz), brot, bexpr in bg_list:
                brig = build_custom_character(bname, bpreset)
                _set_pose(brig, 0, loc=(box_ox + bx, box_oy + by, box_oz + bz), rot_z=brot)
                set_face_expression(brig, 0, bexpr)
    if "school_hallway" in used_envs:
        sc_ox, sc_oy, sc_oz = SET_OFFSETS.get("school_hallway", (60.0, 0.0, 0.0))
        for ki, (kx, ky, krot, kpre, kex) in enumerate([
            (-1.15, 4.95, 0.22, "classmate_a", "curious"),
            (1.05, 5.65, -0.20, "classmate_b", "sad_frown"),
            (-1.10, 6.45, 0.18, "classmate_b", "neutral"),
            (0.95, 7.15, -0.18, "classmate_a", "scared_side_glance"),
        ]):
            brig = build_custom_character(f"BgSchoolKid_{ki + 1}", kpre)
            _set_pose(brig, 0, loc=(sc_ox + kx, sc_oy + ky, sc_oz), rot_z=krot)
            set_face_expression(brig, 0, kex)

    # Pre-spawn grounded procedural action props and measure real bounding-box floor clearance!
    action_props: dict[tuple[str, str], dict] = {}
    for s in shots:
        env = s.get("environment_type") or s.get("set") or "town_square"
        slots = SET_SLOTS.get(env, BASE_SLOTS)
        env_ox, env_oy, env_oz = SET_OFFSETS.get(env, SET_OFFSETS["town_square"])
        for ptype in s.get("custom_props") or []:
            if ptype == "door" and ("door_hinge" in env_props.get(env, {}) or "iron_gate" in (s.get("custom_props") or [])):
                continue
            key = (env, ptype)
            if key not in action_props:
                pos, rz = _resolve_prop_placement(env, ptype, s, slots)
                on_srv = bool(pos[2] > env_oz + 0.25 and env in ENV_TABLE_SURFACES)
                rig = build_action_prop_rig(ptype, f"Prop_{env}_{ptype}_{len(action_props)}", location=pos, rot_z=rz, on_surface=on_srv)
                rig["on_surface"] = on_srv
                bounds = measure_hierarchy_bounds(rig["root"])
                target_gz = _snap_ground_z(env, pos[0] - env_ox, pos[1] - env_oy, env_oz)
                if not on_srv and ptype != "beam_stream":
                    dz = target_gz - bounds[4]
                    if abs(dz) > 0.015:
                        rig["root"].location.z += dz
                        bounds = measure_hierarchy_bounds(rig["root"])
                rig["world_pos"] = tuple(rig["root"].location)
                rig["world_bounds"] = bounds
                _set_vis_tree(rig["root"], 0, False)
                action_props[key] = rig

    # Climax sparkles (zero floating mid-air 3D badges)
    m_spark = make_pbr_mat("SparkGold", (1.0, 0.72, 0.14, 1.0), emit_strength=2.2)
    sparks = []
    for si in range(8):
        bpy.ops.mesh.primitive_cube_add(size=0.26, location=(120.0, 4.6, 2.5))
        sp = bpy.context.active_object
        sp.name = f"ClimaxSpark_{si}"
        sp.data.materials.append(m_spark)
        _set_vis(sp, 0, False)
        sparks.append(sp)

    cam_data = bpy.data.cameras.new("MainCam")
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.lens = 24.0
    cam_obj = bpy.data.objects.new("MainCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    for clock_key in ("kitchen", "school_hallway", "town_square"):
        clock_info = env_props.get(clock_key)
        if clock_info and "clock_min" in clock_info:
            for fr in (0, total_frames - 1):
                ang = -(fr / float(max(1, total_frames - 1))) * math.pi * 2.0
                clock_info["clock_min"].rotation_euler = (0.0, ang * 4.0, 0.0)
                clock_info["clock_hr"].rotation_euler = (0.0, ang * 0.5, 0.0)
                clock_info["clock_min"].keyframe_insert("rotation_euler", frame=fr)
                clock_info["clock_hr"].keyframe_insert("rotation_euler", frame=fr)

    active_prop_keys: set[tuple[str, str]] = set()
    props_manifest: dict[str, dict] = {}
    shot_cam_solutions: dict[str, tuple] = {}
    bandages_off = False
    plug_already_pulled = False

    prev_interp = bpy.context.preferences.edit.keyframe_new_interpolation_type
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "BEZIER"

    for s in shots:
        sid = s["id"]
        f0 = int(s["frame_start"])
        f1 = max(f0 + 4, int(s["frame_end"]))
        f_mid = (f0 + f1) // 2
        set_name = s.get("environment_type") or s.get("set") or "town_square"
        ox, oy, oz = SET_OFFSETS.get(set_name, SET_OFFSETS["town_square"])
        slots = SET_SLOTS.get(set_name, BASE_SLOTS)

        shot_props = s.get("custom_props") or []
        first_prop_pos = Vector(action_props[(set_name, shot_props[0])]["world_pos"]) if (shot_props and (set_name, shot_props[0]) in action_props) else None
        l0, l1, lk0, lk1, lens0, lens1, roll0, roll1, focus_id, cam_preset = _compute_shot_camera(s, ox, oy, oz, slots, first_prop_pos)

        # Day vs Starry Night sky/window atmosphere keyframes on exact shot boundary f0 (MixShader Fac = 100% deterministic!)
        is_night = (str(s.get("time_of_day", "day")).lower() == "night")
        mix_sky = light_rig["mix_sky"]
        sun_dt = light_rig["sun_data"]
        prev_e_interp = bpy.context.preferences.edit.keyframe_new_interpolation_type
        bpy.context.preferences.edit.keyframe_new_interpolation_type = "CONSTANT"
        mix_sky.inputs["Fac"].default_value = 1.0 if is_night else 0.0
        mix_sky.inputs["Fac"].keyframe_insert("default_value", frame=f0)
        if is_night:
            sun_dt.energy = 0.85
            sun_dt.color = (0.58, 0.72, 1.0)
        else:
            sun_dt.energy = light_rig["day_sun"]
            sun_dt.color = (1.0, 0.97, 0.92)
        sun_dt.keyframe_insert("energy", frame=f0)
        sun_dt.keyframe_insert("color", frame=f0)
        for fd in light_rig.get("fill_lights", ()):
            fd.energy = 40.0 if is_night else 105.0
            fd.color = (0.72, 0.82, 1.0) if is_night else (0.95, 0.98, 1.0)
            fd.keyframe_insert("energy", frame=f0)
            fd.keyframe_insert("color", frame=f0)
        for rd in light_rig.get("rim_lights", ()):
            rd.energy = 48.0 if is_night else 75.0
            rd.color = (0.74, 0.84, 1.0) if is_night else (1.0, 0.95, 0.88)
            rd.keyframe_insert("energy", frame=f0)
            rd.keyframe_insert("color", frame=f0)
        win_mat = bpy.data.materials.get("HouseWinSky")
        if win_mat and win_mat.node_tree:
            win_bsdf = next((n for n in win_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if win_bsdf:
                if is_night:
                    win_bsdf.inputs["Base Color"].default_value = (1.0, 0.76, 0.30, 1.0)
                    win_bsdf.inputs["Emission Color"].default_value = (1.0, 0.68, 0.20, 1.0)
                    win_bsdf.inputs["Emission Strength"].default_value = 3.0
                else:
                    win_bsdf.inputs["Base Color"].default_value = (0.58, 0.84, 0.98, 1.0)
                    win_bsdf.inputs["Emission Color"].default_value = (0.58, 0.84, 0.98, 1.0)
                    win_bsdf.inputs["Emission Strength"].default_value = 0.45
                win_bsdf.inputs["Base Color"].keyframe_insert("default_value", frame=f0)
                win_bsdf.inputs["Emission Color"].keyframe_insert("default_value", frame=f0)
                win_bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=f0)
        bpy.context.preferences.edit.keyframe_new_interpolation_type = prev_e_interp
        for n_obj in light_rig.get("night_objs", ()):
            _set_vis(n_obj, f0, is_night and set_name in ("town_square", "haunted_park", "gravity_city", "house_exterior"))

        # Toggle procedural props cleanly & animate 1:1 prop interactions!
        desired_props = {
            (set_name, pt)
            for pt in shot_props
            if (set_name, pt) in action_props and not (pt == "door" and "iron_gate" in shot_props)
        }
        for pk in active_prop_keys - desired_props:
            _set_vis_tree(action_props[pk]["root"], f0, False)
        for pk in desired_props - active_prop_keys:
            _set_vis_tree(action_props[pk]["root"], f0, True)
        active_prop_keys = desired_props

        # Default hide fx sparks on wall_socket_cord unless actively sparking
        if (set_name, "wall_socket_cord") in desired_props:
            ws_rig = action_props[(set_name, "wall_socket_cord")]
            plug = ws_rig["anim_part"]
            pz0 = float(ws_rig.get("plug_base_z", 1.09))
            gw_act = s.get("gw_action", "idle_look")
            for sp in ws_rig["fx_parts"]:
                _set_vis(sp, f0, False)
                _set_vis(sp, f1, False)
            if gw_act == "pull_plug":
                plug.location = (0.0, -0.09, pz0)
                plug.rotation_euler = (0.0, 0.0, 0.0)
                plug.keyframe_insert("location", frame=f0)
                plug.keyframe_insert("rotation_euler", frame=f0)
                plug.location = (0.0, -0.62, pz0 + 0.08)
                plug.rotation_euler = (0.24, 0.0, 0.0)
                plug.keyframe_insert("location", frame=max(f0 + max(2, int(round(4 * fps_scale))), f_mid - max(2, int(round(4 * fps_scale)))))
                plug.keyframe_insert("rotation_euler", frame=max(f0 + max(2, int(round(4 * fps_scale))), f_mid - max(2, int(round(4 * fps_scale)))))
                plug.location = (0.0, -0.70, pz0)
                plug.rotation_euler = (0.14, 0.0, 0.0)
                plug.keyframe_insert("location", frame=f1 - 1)
                plug.keyframe_insert("rotation_euler", frame=f1 - 1)
                if "led" in ws_rig:
                    _set_vis(ws_rig["led"], max(f0 + max(2, int(round(4 * fps_scale))), f_mid - max(3, int(round(6 * fps_scale)))), False)
                f_sp = max(f0 + max(2, int(round(3 * fps_scale))), f_mid - max(3, int(round(8 * fps_scale))))
                for si, sp in enumerate(ws_rig["fx_parts"]):
                    _set_vis(sp, f_sp, True)
                    sp.location = (0.0, -0.10, pz0)
                    sp.keyframe_insert("location", frame=f_sp)
                    ang = (si / 6.0) * math.pi * 2.0 + 0.35
                    dist = 0.38 if (si % 2 == 0) else 0.56
                    sp.location = (math.cos(ang) * dist, -0.25 - (si % 3) * 0.12, pz0 + math.sin(ang) * dist)
                    sp.keyframe_insert("location", frame=f1 - 2)
                    _set_vis(sp, f1 - 1, False)
                plug_already_pulled = True
            elif gw_act == "yank" and plug_already_pulled:
                plug.location = (0.0, -0.70, pz0 - 0.10)
                plug.rotation_euler = (-0.32, 0.0, 0.0)
                plug.keyframe_insert("location", frame=f0)
                plug.keyframe_insert("rotation_euler", frame=f0)
                for si, sp in enumerate(ws_rig["fx_parts"]):
                    _set_vis(sp, f0, True)
                    ang = (si / 6.0) * math.pi * 2.0 + 0.35
                    sp.location = (math.cos(ang) * 0.30, -0.22, pz0 + math.sin(ang) * 0.30)
                    sp.keyframe_insert("location", frame=f0)
                    sp.location = (math.cos(ang) * 0.72, -0.48, pz0 + 0.08 + math.sin(ang) * 0.58)
                    sp.keyframe_insert("location", frame=f1 - 2)
                    _set_vis(sp, f1 - 1, False)
            elif not plug_already_pulled:
                plug.location = (0.0, -0.09, pz0)
                plug.rotation_euler = (0.0, 0.0, 0.0)
                plug.keyframe_insert("location", frame=f0)
                plug.keyframe_insert("rotation_euler", frame=f0)

        if (set_name, "red_button") in desired_props and s.get("gw_action") == "press_button":
            btn_rig = action_props[(set_name, "red_button")]
            cap = btn_rig["anim_part"]
            cap_z = float(btn_rig.get("cap_rest_z", 1.03))
            cap.location = (0, 0, cap_z)
            cap.keyframe_insert("location", frame=f0)
            cap.location = (0, 0, cap_z - 0.07)
            cap.keyframe_insert("location", frame=f_mid)
            cap.location = (0, 0, cap_z)
            cap.keyframe_insert("location", frame=f1 - 1)

        if (set_name, "lever") in desired_props and s.get("gw_action") == "pull_lever":
            piv = action_props[(set_name, "lever")]["anim_part"]
            piv.rotation_euler = (-0.65, 0, 0)
            piv.keyframe_insert("rotation_euler", frame=f0)
            piv.rotation_euler = (0.65, 0, 0)
            piv.keyframe_insert("rotation_euler", frame=f_mid)

        if (set_name, "door") in desired_props:
            dpiv = action_props[(set_name, "door")]["anim_part"]
            dpiv.rotation_euler = (0, 0, 0.0)
            dpiv.keyframe_insert("rotation_euler", frame=f0)
            dpiv.rotation_euler = (0, 0, 1.25)
            dpiv.keyframe_insert("rotation_euler", frame=f_mid)
        elif "door" in shot_props and "door_hinge" in env_props.get(set_name, {}):
            dh = env_props[set_name]["door_hinge"]
            dh.rotation_euler = (0.0, 0.0, 0.0)
            dh.keyframe_insert("rotation_euler", frame=f0)
            dh.rotation_euler = (0.0, 0.0, -1.25 if set_name == "house_exterior" else 1.25)
            dh.keyframe_insert("rotation_euler", frame=f_mid)
            dh.rotation_euler = (0.0, 0.0, 0.0)
            dh.keyframe_insert("rotation_euler", frame=f1 - 1)

        if (set_name, "smoke_plume") in desired_props:
            sm_rig = action_props[(set_name, "smoke_plume")]
            for pi, pf in enumerate(sm_rig.get("fx_parts") or ()):
                bp = tuple(pf.location)
                pf.scale = (0.78, 0.78, 0.78)
                pf.keyframe_insert("scale", frame=f0)
                pf.location = (bp[0] + (pi % 3 - 1) * 0.14, bp[1] - 0.18, bp[2] + 0.22)
                pf.scale = (1.22, 1.22, 1.22)
                pf.keyframe_insert("location", frame=f_mid)
                pf.keyframe_insert("scale", frame=f_mid)
                pf.location = bp
                pf.scale = (1.05, 1.05, 1.05)
                pf.keyframe_insert("location", frame=f1 - 1)
                pf.keyframe_insert("scale", frame=f1 - 1)

        if (set_name, "floor_hatch") in desired_props:
            hpiv = action_props[(set_name, "floor_hatch")]["anim_part"]
            hpiv.rotation_euler = (0.0, 0.0, 0.0)
            hpiv.keyframe_insert("rotation_euler", frame=f0)
            hpiv.rotation_euler = (-2.80, 0.0, 0.0)
            hpiv.keyframe_insert("rotation_euler", frame=f_mid)
            hpiv.rotation_euler = (-2.85, 0.0, 0.0)
            hpiv.keyframe_insert("rotation_euler", frame=f1 - 1)

        if (set_name, "iron_gate") in desired_props:
            g_rig = action_props[(set_name, "iron_gate")]
            piv_l = g_rig["anim_part"]
            piv_r = g_rig.get("gate_r")
            for gf, ang_v in ((f0, 0.95), (f_mid, 0.0), (f1 - 1, 0.0)):
                piv_l.rotation_euler = (0.0, 0.0, ang_v)
                piv_l.keyframe_insert("rotation_euler", frame=gf)
                if piv_r is not None:
                    piv_r.rotation_euler = (0.0, 0.0, -ang_v)
                    piv_r.keyframe_insert("rotation_euler", frame=gf)
            for si, gsp in enumerate(g_rig.get("fx_parts") or ()):
                _set_vis(gsp, f0, False)
                _set_vis(gsp, f_mid, True)
                ang_s = (si / 6.0) * math.pi * 2.0
                gsp.location = (0.0, -0.08, 1.15)
                gsp.keyframe_insert("location", frame=f_mid)
                gsp.location = (math.cos(ang_s) * 0.52, -0.24, 1.15 + math.sin(ang_s) * 0.48)
                gsp.keyframe_insert("location", frame=f1 - 2)
                _set_vis(gsp, f1 - 1, False)

        if (set_name, "dog_pet") in desired_props:
            d_rig = action_props[(set_name, "dog_pet")]
            d_root = d_rig["root"]
            dp0 = tuple(d_rig.get("world_pos") or d_root.location)
            low_txt = str(s.get("text") or "").lower()
            is_float = (set_name == "gravity_city") or any(w in low_txt for w in ("float", "sky", "upward", "rise", "cloud"))
            d_root.location = dp0
            d_root.keyframe_insert("location", frame=f0)
            d_root.location = (dp0[0], dp0[1], dp0[2] + (0.95 if is_float else 0.14))
            d_root.keyframe_insert("location", frame=f_mid)
            d_root.location = (dp0[0], dp0[1], dp0[2] + (1.35 if is_float else 0.0))
            d_root.keyframe_insert("location", frame=f1 - 1)

        # Sync spoken clock hour/minute hands (e.g. "two o'clock", "ten o'clock")
        low_clk = str(s.get("text") or "").lower()
        m_hr = re.search(r"\b(?:(\d{1,2})(?::(\d{2}))?\s*(?:am|pm|o'clock)|(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\s+o'clock)\b", low_clk)
        if m_hr:
            word_hrs = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}
            hr_v = int(m_hr.group(1)) if m_hr.group(1) else word_hrs.get(m_hr.group(3), 10)
            mn_v = int(m_hr.group(2) or 0)
            ang_h = -((hr_v % 12) + mn_v / 60.0) * (math.pi / 6.0)
            ang_m = -(mn_v / 60.0) * (math.pi * 2.0)
            if set_name in env_props and "clock_min" in env_props[set_name]:
                c_i = env_props[set_name]
                for cf in (f0, f1 - 1):
                    c_i["clock_hr"].rotation_euler = (0.0, ang_h, 0.0)
                    c_i["clock_min"].rotation_euler = (0.0, ang_m, 0.0)
                    c_i["clock_hr"].keyframe_insert("rotation_euler", frame=cf)
                    c_i["clock_min"].keyframe_insert("rotation_euler", frame=cf)
            if (set_name, "alarm_clock") in desired_props:
                cp = action_props[(set_name, "alarm_clock")].get("clock_parts") or {}
                if "hour_hand" in cp and "minute_hand" in cp:
                    for cf in (f0, f1 - 1):
                        cp["hour_hand"].rotation_euler = (0.0, ang_h, 0.0)
                        cp["minute_hand"].rotation_euler = (0.0, ang_m, 0.0)
                        cp["hour_hand"].keyframe_insert("rotation_euler", frame=cf)
                        cp["minute_hand"].keyframe_insert("rotation_euler", frame=cf)

        if (set_name, "beam_stream") in desired_props:
            orbs = action_props[(set_name, "beam_stream")]["fx_parts"]
            for oi, orb in enumerate(orbs):
                orb.location = (-1.1 + oi * 0.2, -3.2 + oi * 0.4, 1.75)
                orb.keyframe_insert("location", frame=f0)
                orb.location = (0.0, -0.25, 1.52)
                orb.keyframe_insert("location", frame=f1 - 1)

        # Position cast cleanly inside set & clear sightline obstructors on tight cuts
        active_members = set(SET_DEFAULT_MEMBERS.get(set_name, set(rigs.keys())))
        if focus_id:
            active_members.add(focus_id)
        for cid_extra in (s.get("num_other") or {}):
            active_members.add(cid_extra)

        scales_map = s.get("scale_override") or {}
        gw_act = s.get("gw_action", "idle_look")
        hidden_actors: list[str] = []

        # Guaranteed non-overlapping staggered (front_row / back_row) slot assignment for multi-character scenes
        active_prop_xy = [
            (float(action_props[pk]["world_pos"][0]) - ox, float(action_props[pk]["world_pos"][1]) - oy)
            for pk in desired_props
            if pk in action_props and pk[1] != "beam_stream"
        ]
        effective_slots: dict[str, tuple[float, float, float, float]] = {}
        placed_xy: list[tuple[float, float]] = []
        order_cids = ([focus_id] if focus_id in active_members else []) + sorted(c for c in active_members if c != focus_id)
        for cid_o in order_cids:
            cand = tuple(slots.get(cid_o, (0.0, 0.0, 0.0, 0.0)))
            cx_l, cy_l, cz_l, crot_l = cand
            too_close = any(math.hypot(cx_l - px_l, cy_l - py_l) < 0.92 for px_l, py_l in placed_xy)
            hits_obs = bool(_point_in_obstacles(set_name, cx_l, cy_l, margin=0.25))
            hits_prop = any(math.hypot(cx_l - apx, cy_l - apy) < 0.78 for apx, apy in active_prop_xy)
            if too_close or hits_obs or hits_prop:
                stagger_grid = [
                    (-1.15, -1.55, 0.0, 0.16), (1.15, -1.25, 0.0, -0.22),
                    (-2.55, -0.55, 0.0, 0.30), (2.45, -0.35, 0.0, -0.28),
                    (-1.85, 1.45, 0.0, 0.22), (0.15, 1.75, 0.0, -0.05),
                    (1.95, 1.55, 0.0, -0.24), (-3.25, 1.15, 0.0, 0.34),
                ]
                for gx_s, gy_s, gz_s, grot_s in stagger_grid:
                    if (
                        not _point_in_obstacles(set_name, gx_s, gy_s, margin=0.28)
                        and all(math.hypot(gx_s - px_l, gy_s - py_l) >= 0.96 for px_l, py_l in placed_xy)
                        and all(math.hypot(gx_s - apx, gy_s - apy) >= 0.80 for apx, apy in active_prop_xy)
                    ):
                        cand = (gx_s, gy_s, gz_s, grot_s)
                        break
            effective_slots[cid_o] = cand
            placed_xy.append((cand[0], cand[1]))

        for cid, rig in rigs.items():
            sx, sy, sz, srot = effective_slots.get(cid, slots.get(cid, (0.0, 0.0, 0.0, 0.0)))
            base_loc = (ox + sx, oy + sy, _snap_ground_z(set_name, sx, sy, oz + sz))
            blocked = False
            if cid in active_members and cid != focus_id:
                near_cam = min(
                    math.hypot(base_loc[0] - l0.x, base_loc[1] - l0.y),
                    math.hypot(base_loc[0] - l1.x, base_loc[1] - l1.y),
                )
                on_ray = min(
                    _dist_point_to_seg_xy(base_loc[0], base_loc[1], l0.x, l0.y, lk0.x, lk0.y),
                    _dist_point_to_seg_xy(base_loc[0], base_loc[1], l1.x, l1.y, lk1.x, lk1.y),
                )
                cam_mid = l0.lerp(l1, 0.5)
                look_mid = lk0.lerp(lk1, 0.5)
                seg_vec = look_mid - cam_mid
                seg_len_sq = max(0.04, seg_vec.x * seg_vec.x + seg_vec.y * seg_vec.y)
                proj = ((base_loc[0] - cam_mid.x) * seg_vec.x + (base_loc[1] - cam_mid.y) * seg_vec.y) / seg_len_sq
                ray_mid = _dist_point_to_seg_xy(base_loc[0], base_loc[1], cam_mid.x, cam_mid.y, look_mid.x, look_mid.y)
                tight_cut = cam_preset in ("closeup_face", "over_shoulder", "prop_insert", "crash_zoom", "whip_pan")
                indoor_set = set_name in ("kitchen", "living_room", "school_hallway")
                base_near = 2.25 if (tight_cut and indoor_set) else (1.90 if tight_cut else 1.55)
                min_near = base_near if visual_rules.get("avoid_camera_obstruction", True) else 1.55
                if (
                    near_cam < min_near
                    or (cam_preset in ("closeup_face", "prop_insert", "crash_zoom", "push_in") and on_ray < 1.38)
                    or (cam_preset == "over_shoulder" and on_ray < 1.05)
                    or (0.02 <= proj <= 0.88 and ray_mid < 1.28)
                ):
                    blocked = True

            if cid not in active_members or blocked:
                hidden_actors.append(cid)
                _set_pose(rig, f0, loc=(-80.0, 80.0, -30.0), rot_z=0.0, scale_mult=scales_map.get(cid, 1.0))
                _set_pose(rig, f1 - 1, loc=(-80.0, 80.0, -30.0), rot_z=0.0, scale_mult=scales_map.get(cid, 1.0))
                continue

            sc_m = scales_map.get(cid, 1.0)
            look_x_val = 0.0
            if cid != focus_id and focus_id in slots:
                fx_o, _, _, _ = slots[focus_id]
                bx_o = slots.get(cid, (0.0, 0.0, 0.0, 0.0))[0]
                look_x_val = 0.013 if fx_o > bx_o + 0.1 else (-0.013 if fx_o < bx_o - 0.1 else 0.0)

            if cid == "gw":
                exprs = s.get("gw_expr", ["neutral", "neutral"])
                e0 = exprs[0] if len(exprs) > 0 else "neutral"
                e1 = exprs[1] if len(exprs) > 1 else e0
                if timeline.get("premise_id") == "bandaged_blue_eyes":
                    s_low = str(s.get("text") or "").lower()
                    act_n = int(s.get("act") or 1)
                    if act_n >= 4 or any(tok in s_low for tok in ("rip", "ripped", "tore", "completely off", "bandage off", "bandages off", "saw cool air", "pinpointed")):
                        bandages_off = True
                    e0 = e1 = "blue_eyes_glow" if bandages_off else "blindfolded"

                _animate_speech_and_blinks(
                    rig, s, f0, f1, fps_val, e0, e1, look_x=look_x_val, is_speaker=(focus_id == "gw" or mood != "freeze")
                )

                if gw_act in ("lean_in", "point_prop", "grab_plug", "pull_plug", "yank") and (set_name, "wall_socket_cord") in desired_props:
                    # Position Greyish-wolf strictly clear of grounded pillar (z=oz) while hand reaches to plug (z=1.09)
                    ws_p = action_props[(set_name, "wall_socket_cord")]["world_pos"]
                    g0 = (ws_p[0] - 0.86, ws_p[1] - 0.56, oz)
                    g1 = (ws_p[0] - 1.12, ws_p[1] - 0.82, oz)
                    ang_plug = math.radians(116)
                    if gw_act in ("lean_in", "point_prop"):
                        _set_pose(rig, f0, loc=g0, rot_z=ang_plug, arm_l_x=0.22, arm_r_x=0.72, torso_x=0.14, head_x=0.06, scale_mult=sc_m, squash_z=0.96)
                        _set_pose(rig, f_mid, loc=g0, rot_z=ang_plug, arm_l_x=0.25, arm_r_x=0.88, torso_x=0.20, head_x=0.08, scale_mult=sc_m, squash_z=1.03)
                        _set_pose(rig, f1 - 1, loc=g0, rot_z=ang_plug, arm_l_x=0.22, arm_r_x=0.82, torso_x=0.16, scale_mult=sc_m, squash_z=1.0)
                    elif gw_act == "grab_plug":
                        _set_pose(rig, f0, loc=g0, rot_z=ang_plug, arm_l_x=0.82, arm_r_x=0.82, torso_x=0.16, head_x=0.08, scale_mult=sc_m, squash_z=0.95)
                        _set_pose(rig, f_mid, loc=g0, rot_z=ang_plug, arm_l_x=0.92, arm_r_x=0.92, torso_x=0.22, head_x=0.10, scale_mult=sc_m, squash_z=0.94)
                        _set_pose(rig, f1 - 1, loc=g0, rot_z=ang_plug, arm_l_x=0.88, arm_r_x=0.88, torso_x=0.18, scale_mult=sc_m, squash_z=1.0)
                    else:  # pull_plug / yank -> rock backwards pulling plug & cord out of the wall at waist/plug height!
                        _set_pose(rig, f0, loc=g0, rot_z=ang_plug, arm_l_x=0.90, arm_r_x=0.90, torso_x=0.18, scale_mult=sc_m, squash_z=0.92)
                        _set_pose(rig, f_mid, loc=g1, rot_z=ang_plug - 0.14, arm_l_x=0.80, arm_r_x=0.80, torso_x=-0.22, head_x=-0.10, jump_z=0.07, scale_mult=sc_m, squash_z=1.08)
                        _set_pose(rig, f1 - 1, loc=g1, rot_z=ang_plug - 0.20, arm_l_x=0.68, arm_r_x=0.68, torso_x=-0.26, head_x=-0.12, scale_mult=sc_m, squash_z=1.0)
                elif gw_act in ("walk_in", "sprint_forward", "run_away"):
                    dir_y = 2.4 if gw_act == "sprint_forward" else 1.3
                    steps = 5
                    for k in range(steps + 1):
                        frac = k / float(steps)
                        fr = int(round(f0 + frac * (f1 - f0 - 1)))
                        lx = base_loc[0] + math.sin(frac * 2.0) * 0.25
                        ly = base_loc[1] - 1.0 + frac * dir_y
                        lz = _snap_ground_z(set_name, lx - ox, ly - oy, oz)
                        _set_pose(
                            rig, fr, loc=(lx, ly, lz),
                            rot_z=math.radians(168 if dir_y > 0 else 0),
                            walk=frac * ((f1 - f0) / fps_scale) * 0.22,
                            torso_x=-0.16 if gw_act == "sprint_forward" else -0.06,
                            scale_mult=sc_m,
                        )
                elif gw_act in ("panic_hands", "press_button", "pull_lever"):
                    _set_pose(rig, f0, loc=base_loc, rot_z=srot, arm_l_x=1.55, arm_r_x=1.55, arm_l_y=0.3, arm_r_y=-0.3, head_x=-0.12, scale_mult=sc_m)
                    _set_pose(rig, f_mid, loc=base_loc, rot_z=srot + 0.15, arm_l_x=1.85, arm_r_x=1.85, arm_l_y=0.4, arm_r_y=-0.4, head_z=0.22, jump_z=0.12, scale_mult=sc_m)
                    _set_pose(rig, f1 - 1, loc=base_loc, rot_z=srot - 0.08, arm_l_x=1.45, arm_r_x=1.45, head_z=-0.16, scale_mult=sc_m)
                elif gw_act in ("point_up", "point_prop"):
                    _set_pose(rig, f0, loc=base_loc, rot_z=srot, arm_l_x=0.4, scale_mult=sc_m)
                    _set_pose(rig, f_mid, loc=base_loc, rot_z=srot, arm_l_x=2.35, head_x=-0.22, scale_mult=sc_m)
                    _set_pose(rig, f1 - 1, loc=base_loc, rot_z=srot, arm_l_x=1.9, head_x=-0.1, scale_mult=sc_m)
                elif gw_act in ("grab_prop", "yank"):
                    _set_pose(rig, f0, loc=base_loc, rot_z=srot, arm_l_x=1.4, arm_r_x=1.4, torso_x=-0.2, scale_mult=sc_m)
                    _set_pose(rig, f_mid, loc=(base_loc[0], base_loc[1] - 0.35, base_loc[2]), rot_z=srot, arm_l_x=1.1, arm_r_x=1.1, torso_x=0.22, scale_mult=sc_m)
                    _set_pose(rig, f1 - 1, loc=(base_loc[0], base_loc[1] - 0.45, base_loc[2]), rot_z=srot, arm_l_x=0.8, arm_r_x=0.8, scale_mult=sc_m)
                elif gw_act in ("cheer", "wave"):
                    _set_pose(rig, f0, loc=base_loc, rot_z=srot, arm_l_x=2.4 if gw_act == "cheer" else 0.1, arm_r_x=2.4, scale_mult=sc_m)
                    _set_pose(rig, f_mid, loc=base_loc, rot_z=srot, arm_l_x=2.7 if gw_act == "cheer" else 0.1, arm_r_x=2.7, arm_r_y=-0.35, jump_z=0.22 if gw_act == "cheer" else 0.0, scale_mult=sc_m)
                    _set_pose(rig, f1 - 1, loc=base_loc, rot_z=srot, arm_l_x=2.2 if gw_act == "cheer" else 0.0, arm_r_x=2.2, scale_mult=sc_m)
                elif gw_act == "jump_float":
                    _set_pose(rig, f0, loc=base_loc, rot_z=srot, jump_z=0.0, scale_mult=sc_m)
                    _set_pose(rig, f_mid, loc=base_loc, rot_z=srot + 0.1, arm_l_y=0.45, arm_r_y=-0.45, jump_z=0.62, scale_mult=sc_m)
                    _set_pose(rig, f1 - 1, loc=base_loc, rot_z=srot, arm_l_y=0.35, arm_r_y=-0.35, jump_z=0.48, scale_mult=sc_m)
                elif gw_act in ("recoil", "lean_in"):
                    dx = 0.25 if gw_act == "recoil" else -0.22
                    _set_pose(rig, f0, loc=base_loc, rot_z=srot, torso_x=dx * 0.5, arm_l_x=0.7, arm_r_x=0.7, scale_mult=sc_m)
                    _set_pose(rig, f_mid, loc=(base_loc[0], base_loc[1] + (0.30 if gw_act == "recoil" else -0.30), base_loc[2]), rot_z=srot, torso_x=dx, head_x=-0.12, scale_mult=sc_m)
                    _set_pose(rig, f1 - 1, loc=base_loc, rot_z=srot, scale_mult=sc_m)
                elif gw_act == "shrug":
                    _set_pose(rig, f0, loc=base_loc, rot_z=srot, arm_l_x=0.6, arm_r_x=0.6, arm_l_y=0.45, arm_r_y=-0.45, head_z=0.14, scale_mult=sc_m)
                    _set_pose(rig, f_mid, loc=base_loc, rot_z=srot, arm_l_x=0.85, arm_r_x=0.85, arm_l_y=0.60, arm_r_y=-0.60, head_z=-0.14, scale_mult=sc_m)
                    _set_pose(rig, f1 - 1, loc=base_loc, rot_z=srot, arm_l_x=0.5, arm_r_x=0.5, scale_mult=sc_m)
                elif gw_act == "freeze_pose":
                    _set_pose(rig, f0, loc=base_loc, rot_z=srot, arm_l_x=1.4, arm_r_x=0.8, head_z=0.15, scale_mult=sc_m)
                    _set_pose(rig, f1 - 1, loc=base_loc, rot_z=srot, arm_l_x=1.4, arm_r_x=0.8, head_z=0.15, scale_mult=sc_m)
                else:
                    _set_pose(rig, f0, loc=base_loc, rot_z=srot, arm_r_x=0.65 if gw_act == "talk_fast" else 0.20, head_z=-0.10, scale_mult=sc_m)
                    _set_pose(rig, f_mid, loc=base_loc, rot_z=srot, arm_l_x=0.55 if gw_act == "talk_fast" else 0.15, arm_r_x=0.95 if gw_act == "talk_fast" else 0.30, head_x=-0.10, head_z=0.12, scale_mult=sc_m)
                    _set_pose(rig, f1 - 1, loc=base_loc, rot_z=srot, arm_l_x=0.25, arm_r_x=0.35, head_x=0.0, head_z=0.0, scale_mult=sc_m)
            else:
                mood = s.get("mood", "curious")
                npc_expr = "neutral"
                if cid == "mayor" and mood in ("reveal", "tense"):
                    npc_expr = "smirk"
                elif cid == "mayor" and mood == "triumph":
                    npc_expr = "panicked_scream"
                elif mood == "panic":
                    npc_expr = "wide_eyed_shock"
                elif mood == "triumph":
                    npc_expr = "happy_grin"
                elif focus_id == cid:
                    npc_expr = "talking_open"

                _animate_speech_and_blinks(
                    rig, s, f0, f1, fps_val, npc_expr, npc_expr, look_x=look_x_val, is_speaker=(focus_id == cid)
                )
                is_focused = (focus_id == cid)
                if gw_act == "freeze_pose" and is_focused:
                    _set_pose(rig, f0, loc=base_loc, rot_z=srot, arm_l_x=1.2, arm_r_x=0.6, head_z=0.12, scale_mult=sc_m)
                    _set_pose(rig, f1 - 1, loc=base_loc, rot_z=srot, arm_l_x=1.2, arm_r_x=0.6, head_z=0.12, scale_mult=sc_m)
                else:
                    has_board = is_focused and any(p in shot_props for p in ("chalkboard_toast", "chalkboard_quiz"))
                    if has_board:
                        # Spread arms outward around the wooden chalkboard sides so text is never occluded
                        _set_pose(rig, f0, loc=base_loc, rot_z=srot, arm_l_x=0.65, arm_r_x=0.65, arm_l_y=0.45, arm_r_y=-0.45, head_z=0.08, scale_mult=sc_m)
                        _set_pose(rig, f_mid, loc=base_loc, rot_z=srot, arm_l_x=0.72, arm_r_x=0.72, arm_l_y=0.48, arm_r_y=-0.48, head_z=-0.06, scale_mult=sc_m)
                        _set_pose(rig, f1 - 1, loc=base_loc, rot_z=srot, arm_l_x=0.58, arm_r_x=0.58, arm_l_y=0.42, arm_r_y=-0.42, head_z=0.0, scale_mult=sc_m)
                    else:
                        # Natural relaxed Roblox arms (hanging cleanly at sides or gesturing subtly—zero stiff shoulder T-pose)
                        arm_lift = 1.15 if (is_focused and gw_act in ("hold_board", "beam_steal", "press_button")) else (0.48 if is_focused else 0.08)
                        left_lift = 1.22 if (is_focused and gw_act == "hold_board") else (0.32 if is_focused else 0.06)
                        _set_pose(rig, f0, loc=base_loc, rot_z=srot, arm_r_x=arm_lift, arm_l_x=left_lift, arm_l_y=0.04, arm_r_y=-0.04, head_z=0.10 if is_focused else 0.0, scale_mult=sc_m, squash_z=0.988)
                        _set_pose(rig, f_mid, loc=base_loc, rot_z=srot, arm_l_x=left_lift + 0.08, arm_r_x=arm_lift + 0.22, arm_l_y=0.06, arm_r_y=-0.06, head_z=-0.10 if is_focused else 0.06, scale_mult=sc_m, squash_z=1.015)
                        _set_pose(rig, f1 - 1, loc=base_loc, rot_z=srot, arm_l_x=0.18 if is_focused else 0.04, arm_r_x=0.30 if is_focused else 0.10, arm_l_y=0.04, arm_r_y=-0.04, head_z=0.0, scale_mult=sc_m, squash_z=1.0)

        # Climax sparks
        if s.get("sfx") == "spark" and set_name == "town_square":
            for si, sp in enumerate(sparks):
                _set_vis(sp, f0, True)
                sp.location = (120.0, 4.6, 2.5)
                sp.keyframe_insert("location", frame=f0)
                ang = (si / 8.0) * math.pi * 2.0
                sp.location = (120.0 + math.cos(ang) * 3.0, 4.6 + math.sin(ang) * 1.8, 4.4 + (si % 3) * 0.6)
                sp.keyframe_insert("location", frame=f1 - 2)
                _set_vis(sp, f1, False)

        # Spatial Overlap, Grounding & Walled-Door Integrity Audit per shot
        visible_actor_xy: dict[str, tuple[float, float]] = {}
        overlap_pairs: list[str] = []
        for cid_chk, r_chk in rigs.items():
            rloc = r_chk["root"].location
            if rloc.z > -5.0:
                visible_actor_xy[cid_chk] = (float(rloc.x), float(rloc.y))
                obs_hits = _point_in_obstacles(set_name, float(rloc.x) - ox, float(rloc.y) - oy, margin=0.22)
                for ob in obs_hits:
                    overlap_pairs.append(f"{cid_chk}<->{ob}")

        vis_names = sorted(visible_actor_xy.keys())
        for i_a in range(len(vis_names)):
            for i_b in range(i_a + 1, len(vis_names)):
                ca, cb = vis_names[i_a], vis_names[i_b]
                ax, ay = visible_actor_xy[ca]
                bx, by = visible_actor_xy[cb]
                d_ab = math.hypot(ax - bx, ay - by)
                if d_ab < 0.85:
                    overlap_pairs.append(f"{ca}<->{cb}:{d_ab:.2f}m")

        floating_doors: list[str] = []
        grounding_errors: list[str] = []
        for (env_k, ptype_k) in desired_props:
            prig = action_props[(env_k, ptype_k)]
            px, py, pz = prig["world_pos"]
            if ptype_k == "door" and not prig.get("has_wall_surround"):
                floating_doors.append(f"{env_k}:door_missing_wall")
            if ptype_k != "beam_stream" and not prig.get("on_surface"):
                bnds = prig.get("world_bounds") or measure_hierarchy_bounds(prig["root"])
                expected_gz = _snap_ground_z(env_k, px - ox, py - oy, oz)
                if abs(bnds[4] - expected_gz) > 0.08:
                    grounding_errors.append(f"{ptype_k}:min_z={bnds[4]:.2f}!=floor({expected_gz:.2f})")
            for cid_chk, (ax, ay) in visible_actor_xy.items():
                d_ap = math.hypot(ax - px, ay - py)
                min_clear = 0.58 if ptype_k in ("cat_pet", "ginger_cat", "gift_box", "wall_socket_cord", "chalkboard_toast", "chalkboard_quiz") else 0.70
                if d_ap < min_clear:
                    overlap_pairs.append(f"{cid_chk}<->{ptype_k}:{d_ap:.2f}m")

        focus_rig = rigs.get(focus_id, gw)
        hair_textured = True
        for h_child in focus_rig["head"].children_recursive:
            for h_mat in getattr(h_child.data, "materials", ()) or ():
                if h_mat and "Hair" in h_mat.name and h_mat.node_tree:
                    has_strand = any(n.type in ("TEX_WAVE", "TEX_NOISE", "TEX_IMAGE") for n in h_mat.node_tree.nodes)
                    bsdf_h = next((n for n in h_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                    is_bread_dudes_hair = bool(
                        h_mat.get("bread_dudes_shader")
                        or (bsdf_h and bsdf_h.inputs.get("Roughness") and bsdf_h.inputs["Roughness"].default_value <= 0.65)
                    )
                    if not has_strand and not is_bread_dudes_hair:
                        hair_textured = False

        cam_blockers = _detect_camera_blockers(
            rigs, action_props, set_name, desired_props, set(hidden_actors), focus_id, l0, l1, lk0, lk1
        )
        if cam_blockers:
            cand_offsets = [
                (1.05, 0.0, 0.35), (-1.05, 0.0, 0.35), (0.0, 0.45, 0.95),
                (1.65, 0.55, 0.65), (-1.65, 0.55, 0.65), (0.0, 1.15, 1.35),
                (2.15, 1.10, 0.95), (-2.15, 1.10, 0.95),
            ]
            for dx_c, dy_c, dz_c in cand_offsets:
                tl0 = l0 + Vector((dx_c, dy_c, dz_c))
                tl1 = l1 + Vector((dx_c, dy_c, dz_c))
                if set_name == "school_hallway":
                    tl0.x = max(ox - 1.85, min(ox + 1.85, tl0.x))
                    tl1.x = max(ox - 1.85, min(ox + 1.85, tl1.x))
                elif set_name == "kitchen":
                    tl0.x = max(ox - 3.20, min(ox + 1.05, tl0.x))
                    tl1.x = max(ox - 3.20, min(ox + 1.05, tl1.x))
                tb = _detect_camera_blockers(
                    rigs, action_props, set_name, desired_props, set(hidden_actors), focus_id, tl0, tl1, lk0, lk1
                )
                if len(tb) < len(cam_blockers):
                    l0, l1 = tl0, tl1
                    cam_blockers = tb
                    if not cam_blockers:
                        break
        shot_cam_solutions[sid] = (l0, l1, lk0, lk1, lens0, lens1, roll0, roll1, focus_id, cam_preset)

        floating_texts = [o.name for o in bpy.data.objects if o.type == "FONT" or o.name.startswith(("Badge_", "signboard_"))]
        legacy_eyeballs = [o.name for o in bpy.data.objects if ("_EyeSclera_" in o.name or "_EyePupil_" in o.name)]
        untextured_mats = []
        for mat in bpy.data.materials:
            if not getattr(mat, "node_tree", None) or mat.get("bread_dudes_shader"):
                continue
            nodes = mat.node_tree.nodes
            has_tex_node = any(
                n.type in ("TEX_IMAGE", "TEX_NOISE", "TEX_VORONOI", "TEX_BRICK", "TEX_WAVE", "TEX_CHECKER", "TEX_MUSGRAVE")
                for n in nodes
            )
            bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
            is_emissive = bool(bsdf and bsdf.inputs.get("Emission Strength") and bsdf.inputs["Emission Strength"].default_value > 0.05)
            is_clean_plastic = bool(bsdf and bsdf.inputs.get("Roughness") and bsdf.inputs["Roughness"].default_value <= 0.65)
            if mat.users > 0 and not has_tex_node and not is_emissive and not is_clean_plastic:
                untextured_mats.append(mat.name)

        dining_table_valid = True
        if any((set_name, tp) in desired_props for tp in ("food_plate", "coffee_cup")):
            if set_name not in ENV_TABLE_SURFACES:
                for tp in ("food_plate", "coffee_cup"):
                    if (set_name, tp) in action_props:
                        tb = action_props[(set_name, tp)].get("world_bounds") or measure_hierarchy_bounds(action_props[(set_name, tp)]["root"])
                        if (tb[1] - tb[0]) < 1.35:
                            dining_table_valid = False
        duplicate_colliding_door = bool((set_name, "door") in desired_props and "door_hinge" in env_props.get(set_name, {}))

        props_manifest[sid] = {
            "set": set_name,
            "camera_move": cam_preset,
            "focus": focus_id,
            "gw_action": gw_act,
            "fps": int(round(fps_val)),
            "visible_props": [pt for pt in shot_props if (set_name, pt) in action_props or (pt == "door" and ("door_hinge" in env_props.get(set_name, {}) or "iron_gate" in shot_props))],
            "hidden_actors": hidden_actors,
            "rig_evaluated": _rig_is_evaluated(focus_rig),
            "rig_pose_moving": _rig_has_motion_in_shot(focus_rig, f0, f1),
            "camera_blockers": cam_blockers,
            "overlap_pairs": overlap_pairs,
            "floating_doors": floating_doors,
            "duplicate_colliding_door": duplicate_colliding_door,
            "dining_table_valid": dining_table_valid,
            "grounding_errors": grounding_errors,
            "hair_textured": hair_textured,
            "face_plate_2d": bool((focus_rig.get("face_rig") or {}).get("face_plate_2d")),
            "legacy_3d_eyeballs": legacy_eyeballs,
            "env_mesh_count": env_mesh_counts.get(set_name, 0),
            "floating_text_objects": floating_texts,
            "untextured_flat_materials": untextured_mats,
            "learned_visual_rules": sorted(visual_rules.keys()),
        }

    _ensure_rigs_evaluated(rigs)

    # Save props manifest atomically alongside timeline for Script-to-Visual QA alignment check
    try:
        pm_p = WORK_DIR / "props_manifest.json"
        pm_tmp = pm_p.with_suffix(f".tmp.{os.getpid()}")
        pm_tmp.write_text(json.dumps(props_manifest, indent=2), encoding="utf-8")
        pm_tmp.replace(pm_p)
    except Exception:
        pass

    for rig in rigs.values():
        for k in ("root", "torso", "head", "arm_l", "arm_r", "leg_l", "leg_r"):
            _apply_bezier_auto_clamped(rig[k])

    # Dynamic 9:16 60 FPS Camera Cuts & Gneef Camera Moves
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    for s in shots:
        f0 = int(s["frame_start"])
        f1 = max(f0 + 4, int(s["frame_end"]))
        set_name = s.get("environment_type") or s.get("set") or "town_square"
        ox, oy, oz = SET_OFFSETS.get(set_name, SET_OFFSETS["town_square"])
        slots = SET_SLOTS.get(set_name, BASE_SLOTS)

        shot_props = s.get("custom_props") or []
        first_prop_pos = Vector(action_props[(set_name, shot_props[0])]["world_pos"]) if (shot_props and (set_name, shot_props[0]) in action_props) else None
        l0, l1, lk0, lk1, lens0, lens1, roll0, roll1, _, cam_preset = shot_cam_solutions.get(s["id"]) or _compute_shot_camera(s, ox, oy, oz, slots, first_prop_pos)

        # Learned minimum camera kinetic delta so non-freeze shots never stall visually
        if float(visual_rules.get("min_motion_delta_non_freeze", 0.0)) > 0 and cam_preset != "freeze_frame":
            if (l1 - l0).length < 0.35:
                fwd_vec = lk0 - l0
                if fwd_vec.length > 0.05:
                    l1 = l0 + fwd_vec.normalized() * 0.45

        cam_obj.location = l0
        cam_obj.rotation_euler = _camera_euler(l0, lk0, roll0)
        cam_obj.keyframe_insert("location", frame=f0)
        cam_obj.keyframe_insert("rotation_euler", frame=f0)
        cam_data.lens = lens0
        cam_data.keyframe_insert("lens", frame=f0)

        if cam_preset == "whip_pan" and (f1 - f0) > max(8, int(round(16 * fps_scale))):
            f_whip = f0 + max(4, int(round(9 * fps_scale)))
            cam_obj.location = l0.lerp(l1, 0.35)
            # Snap swiftly from an 18 deg side angle into target!
            eul_side = _camera_euler(l0, lk0 + Vector((-1.4, 0.0, 0.0)), 0.0)
            cam_obj.rotation_euler = eul_side
            cam_obj.keyframe_insert("rotation_euler", frame=f0)
            cam_obj.rotation_euler = _camera_euler(l0.lerp(l1, 0.35), lk0, 0.0)
            cam_obj.keyframe_insert("rotation_euler", frame=f_whip)

        cam_obj.location = l1
        cam_obj.rotation_euler = _camera_euler(l1, lk1, roll1)
        cam_obj.keyframe_insert("location", frame=f1 - 1)
        cam_obj.keyframe_insert("rotation_euler", frame=f1 - 1)
        cam_data.lens = lens1
        cam_data.keyframe_insert("lens", frame=f1 - 1)

    bpy.context.preferences.edit.keyframe_new_interpolation_type = prev_interp

    for anim_owner in (cam_obj, cam_data):
        if anim_owner.animation_data and anim_owner.animation_data.action:
            try:
                import bpy_extras.anim_utils as anim_utils

                cb = anim_utils.action_get_channelbag_for_slot(
                    anim_owner.animation_data.action, anim_owner.animation_data.action_slot
                )
                if cb:
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points:
                            kp.interpolation = "BEZIER"
                            kp.handle_left_type = "AUTO_CLAMPED"
                            kp.handle_right_type = "AUTO_CLAMPED"
            except Exception:
                pass

    if cloud_mode:
        # Disable expensive screen-space SSS & clearcoat shaders on software Mesa/LLVMpipe CPU while keeping all textures intact
        for mat in bpy.data.materials:
            nt = getattr(mat, "node_tree", None)
            if not nt:
                continue
            for node in nt.nodes:
                if node.type == "BSDF_PRINCIPLED":
                    for inp_name in ("Subsurface Weight", "Coat Weight"):
                        if inp_name in node.inputs:
                            node.inputs[inp_name].default_value = 0.0


def run_benchmark(scene: bpy.types.Scene, engine_used: str, total_frames: int, frames_dir: Path, engine_arg: str = "auto") -> tuple[str, int]:
    """Render 10 representative frames (after 1 warmup frame) and auto-calibrate samples."""
    frames_dir.mkdir(parents=True, exist_ok=True)
    step = max(1, total_frames // 10)
    sample_frames = [min(total_frames - 1, i * step + 5) for i in range(10)]
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92

    scene.frame_set(sample_frames[0])
    scene.render.filepath = str(frames_dir / "bench_warmup.jpg")
    bpy.ops.render.render(write_still=True)

    t0 = time.time()
    for fr in sample_frames:
        scene.frame_set(fr)
        scene.render.filepath = str(frames_dir / f"bench_{fr:04d}.jpg")
        bpy.ops.render.render(write_still=True)
    elapsed = time.time() - t0
    sec_per_frame = elapsed / float(len(sample_frames))
    est_total_min = (sec_per_frame * total_frames) / 60.0
    print(f"BENCHMARK ({engine_used}): 10 frames in {elapsed:.2f}s ({sec_per_frame:.3f}s/frame -> est {est_total_min:.1f} min single-worker for {total_frames} frames)")

    for p in frames_dir.glob("bench_*.jpg"):
        p.unlink()

    if engine_used == "CYCLES":
        cur_s = scene.cycles.samples
        est_at_24 = est_total_min * (24.0 / max(1, cur_s))
        if engine_arg == "auto" and est_at_24 > 78.0:
            print(f"[blender_director] Cycles est {est_at_24:.1f} min exceeds 1.3h budget -> switching to BLENDER_EEVEE")
            new_eng = configure_render_engine("eevee", 24)
            return run_benchmark(scene, new_eng, total_frames, frames_dir, engine_arg="eevee")
        new_s = max(24, min(48, int(cur_s * (60.0 / max(1.0, est_total_min))) if est_total_min > 75.0 or est_total_min < 35.0 else cur_s))
        scene.cycles.samples = new_s
        return engine_used, new_s
    cur_s = scene.eevee.taa_render_samples
    budget_min = 24.0 if os.environ.get("CI") else 65.0
    if est_total_min > budget_min:
        target_min = 14.0 if os.environ.get("CI") else 55.0
        min_samples = 1 if (os.environ.get("CI") or os.environ.get("CLOUD_MODE") == "1") else 12
        new_s = max(min_samples, int(cur_s * (target_min / max(1.0, est_total_min))))
        if new_s != cur_s:
            scene.eevee.taa_render_samples = new_s
            print(f"AUTO-CALIBRATED EEVEE samples: {cur_s} -> {new_s}")
        return engine_used, new_s
    return engine_used, cur_s


def shot_signature(shot: dict) -> str:
    """Compute stable hash for a shot's visual/animation parameters to support V1->V3 patching."""
    keys = (
        "id", "set", "environment_type", "mood", "cam", "camera_move", "sfx", "gw_expr",
        "gw_action", "focus", "custom_props", "exact_character_action", "scale_override",
        "frame_start", "frame_end",
    )
    payload = {k: shot.get(k) for k in keys}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def write_shot_manifest(
    manifest_path: Path,
    timeline: dict,
    rendered_shot_ids: set[str] | None = None,
    render_fps: int | None = None,
    render_width: int | None = None,
    render_height: int | None = None,
):
    existing = {}
    if manifest_path.exists():
        try:
            existing = json.loads(manifest_path.read_text(encoding="utf-8")).get("shots", {})
        except Exception:
            existing = {}

    fps_val = int(render_fps if render_fps is not None else round(float(timeline.get("fps") or RENDER_FPS)))
    w_val = int(render_width if render_width is not None else RENDER_WIDTH)
    h_val = int(render_height if render_height is not None else RENDER_HEIGHT)
    shots_map = {}
    for s in timeline["shots"]:
        sid = s["id"]
        sig = shot_signature(s)
        prev = existing.get(sid, {})
        version = prev.get("version", 1)
        if rendered_shot_ids is not None and sid in rendered_shot_ids and prev.get("signature") and prev.get("signature") != sig:
            version = int(version) + 1
        shots_map[sid] = {
            "signature": sig,
            "frame_start": int(s["frame_start"]),
            "frame_end": int(s["frame_end"]),
            "set": s["set"],
            "cam": s.get("camera_move") or s.get("cam"),
            "props": s.get("custom_props", []),
            "version": version,
        }
    tmp_p = manifest_path.with_suffix(f".tmp.{os.getpid()}")
    tmp_p.write_text(
        json.dumps({"resolution": f"{w_val}x{h_val}", "fps": fps_val, "shots": shots_map}, indent=2),
        encoding="utf-8",
    )
    tmp_p.replace(manifest_path)


def find_changed_shots(manifest_path: Path, timeline: dict, frames_dir: Path) -> list[str]:
    if not manifest_path.exists():
        return [s["id"] for s in timeline["shots"]]
    prev = json.loads(manifest_path.read_text(encoding="utf-8")).get("shots", {})
    changed = []
    for s in timeline["shots"]:
        sid = s["id"]
        sig = shot_signature(s)
        p_info = prev.get(sid)
        f0 = int(s["frame_start"])
        f1 = int(s["frame_end"])
        missing_frame = any(not (frames_dir / f"frame_{fr:04d}.jpg").exists() for fr in range(f0, f1))
        if not p_info or p_info.get("signature") != sig or missing_frame:
            changed.append(sid)
    return changed


def render_acceptance_frame(
    out_path: Path,
    engine_arg: str = "auto",
    samples_override: int | None = None,
    render_width: int = 1080,
    render_height: int = 1920,
    is_cloud: bool = False,
):
    """Build and render the mandatory 1080x1920 Bread Dudes acceptance showcase frame."""
    clear_scene()
    setup_world_and_lighting("town_square", active_envs={"town_square"})
    scene = bpy.context.scene
    root = bpy.data.objects.new("AcceptanceShowcaseRoot", None)
    bpy.context.collection.objects.link(root)

    # Distant vibrant lime horizon + blocky sky clouds
    m_lime = make_game_plastic_mat("ACC_LimeBase", BD_PALETTE["lime_grass"], rough=0.48)
    m_cloud = make_game_plastic_mat("ACC_SkyCloud", BD_PALETTE["white"], rough=0.46, emit_strength=0.14)
    from character_builder import add_primitive_part, create_uv_box

    base_p = create_uv_box("ACC_Horizon", (120.0, 120.0, 1.0), (0, 0, -0.58), m_lime, parent=root, bevel=0.0)
    del base_p
    for ci, (cx, cy, cz) in enumerate([(-4.2, 22.0, 10.6), (3.8, 23.0, 11.4), (-0.4, 25.0, 12.2)]):
        add_primitive_part(f"ACC_CloudA_{ci}", "cube", (cx, cy, cz), (4.6, 2.2, 1.4), (0, 0, 0), m_cloud, root, bevel=0.25, smooth=False)
        add_primitive_part(f"ACC_CloudB_{ci}", "cube", (cx + 1.2, cy, cz + 0.7), (2.8, 1.8, 1.1), (0, 0, 0), m_cloud, root, bevel=0.20, smooth=False)

    # Chunky beveled cobblestone center street + flanking dense bristle-by-bristle 3D grass + blocky flowers
    build_cobblestone_street(
        "ACC_Street",
        root,
        center_xy=(0.0, 0.2),
        size_xy=(12.5, 13.5),
        z_top=0.0,
        tile_w=0.60,
        tile_d=0.42,
        add_curbs=True,
        seed=17,
    )
    scatter_grass_lawn("ACC_GrassL", root, center_xy=(-3.25, 0.2), size_xy=(3.8, 10.6), base_z=0.02, spacing=0.38, include_soil_pad=True, seed=11)
    scatter_grass_lawn("ACC_GrassR", root, center_xy=(3.25, 0.2), size_xy=(3.8, 10.6), base_z=0.02, spacing=0.38, include_soil_pad=True, seed=29)

    # Two bright 2-story blocky houses with arrayed terracotta roofs & cobalt shutters + flanking village background trees/fence
    build_bread_house("ACC_HouseCoral", root, (-4.0, 10.4, 0.0), wall_hex="#FF5A52", size=(5.2, 4.4, 5.6), door_style="balcony", yaw=0.16, plaque_num=4)
    build_bread_house("ACC_HouseMint", root, (4.0, 10.4, 0.0), wall_hex="#38C97E", size=(5.2, 4.4, 5.6), door_style="arch", yaw=-0.16, plaque_num=2)
    m_fence = make_game_plastic_mat("ACC_WhiteFence", BD_PALETTE["white"], rough=0.42)
    for fx in (-7.2, -5.2, 5.2, 7.2):
        add_primitive_part(f"ACC_Fence_{fx:.1f}", "cube", (fx, 6.8, 0.42), (1.8, 0.14, 0.84), (0, 0, 0), m_fence, root, bevel=0.02, smooth=False)

    # All 3 low-poly faceted tree varieties (oak, cypress, bonsai) cleanly silhouetted
    build_faceted_tree("ACC_TreeOak", root, (-3.10, 5.2, 0.0), variant="oak", scale=0.92, with_planter=True)
    build_faceted_tree("ACC_TreeCypress", root, (0.0, 9.8, 0.0), variant="cypress", scale=1.16, with_planter=True)
    build_faceted_tree("ACC_TreeBonsai", root, (3.15, 5.3, 0.0), variant="bonsai", scale=0.94, with_planter=True)
    build_faceted_tree("ACC_BgTreeL", root, (-7.8, 9.6, 0.0), variant="cypress", scale=1.18, with_planter=False)
    build_faceted_tree("ACC_BgTreeR", root, (7.8, 9.6, 0.0), variant="oak", scale=1.15, with_planter=False)

    # Signature street props: glowing wrought-iron streetlamp, orange park bench, stone planter, blue mailbox & wooden crate
    build_iron_streetlamp("ACC_Lamp", root, (-2.05, 2.25, 0.0), scale=0.95, dark_night=False)
    build_orange_park_bench("ACC_Bench", root, (2.15, 1.65, 0.0), yaw=-0.62)
    build_stone_planter("ACC_Planter", root, (1.85, 3.65, 0.0), shape="round", radius=0.76)
    build_blue_mailbox("ACC_Mailbox", root, (-1.90, -0.35, 0.0), yaw=0.25)
    build_wooden_crate("ACC_Crate", root, (2.15, -0.35, 0.0), scale=0.78, yaw=-0.20)

    # Two expressive blocky characters in energetic, clean non-overlapping poses on the cobblestones
    gw = build_greyish_wolf("ACC_GreyishWolf", scale=1.0)
    gw["root"].location = (-0.88, -0.65, 0.0)
    gw["root"].rotation_euler = (0.0, 0.0, -0.26)
    gw["torso"].rotation_euler = (0.08, 0.0, -0.10)
    gw["head"].rotation_euler = (-0.06, 0.04, 0.16)
    gw["arm_l"].rotation_euler = (0.45, 0.0, -0.20)
    gw["arm_r"].rotation_euler = (-1.15, 0.0, 0.30)
    gw["leg_l"].rotation_euler = (0.28, 0.0, 0.0)
    gw["leg_r"].rotation_euler = (-0.24, 0.0, 0.0)
    set_face_expression(gw, 0, "happy_grin")

    friend = build_human_npc("ACC_FriendMax", preset="best_friend_boy")
    friend["root"].location = (0.98, -0.15, 0.0)
    friend["root"].rotation_euler = (0.0, 0.0, 0.32)
    friend["torso"].rotation_euler = (-0.08, 0.0, 0.12)
    friend["head"].rotation_euler = (0.06, -0.04, -0.18)
    friend["arm_l"].rotation_euler = (-1.55, 0.0, 0.25)
    friend["arm_r"].rotation_euler = (-1.20, 0.0, 0.15)
    friend["leg_l"].rotation_euler = (-0.18, 0.0, 0.10)
    friend["leg_r"].rotation_euler = (0.20, 0.0, -0.10)
    set_face_expression(friend, 0, "wide_eyed_shock")

    cam_d = bpy.data.cameras.new("ACC_Camera")
    cam_d.sensor_fit = "HORIZONTAL"
    cam_d.lens = 27.5
    cam_o = bpy.data.objects.new("ACC_Camera", cam_d)
    bpy.context.collection.objects.link(cam_o)
    cam_o.location = (0.0, -6.45, 2.28)
    target_pt = Vector((0.0, 3.8, 2.22))
    cam_o.rotation_euler = (target_pt - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_o

    engine_used = configure_render_engine(
        engine_arg,
        samples_override,
        render_fps=60,
        render_width=render_width,
        render_height=render_height,
        cloud_mode=is_cloud,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.render.filepath = str(out_path)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"ACCEPTANCE_FRAME_DONE ({engine_used}, {render_width}x{render_height}, cloud={is_cloud}) in {time.time() - t0:.2f}s -> {out_path}")


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []

    if "--help" in argv or "-h" in argv:
        print(
            "blender_director.py -- [--timeline PATH] [--frames-dir PATH] [--manifest PATH] "
            "[--engine auto|cycles|eevee] [--width N] [--height N] [--fps N] [--samples N] "
            "[--acceptance-frame OUT.jpg] [--dry-build] [--preview] "
            "[--benchmark] [--calibrate] [--shots 01,02] [--patch-changed] [--start F --end F]"
        )
        return

    def get_opt(flag: str, default: str | None = None) -> str | None:
        if flag in argv:
            idx = argv.index(flag)
            if idx + 1 < len(argv):
                return argv[idx + 1]
        return default

    engine_arg = get_opt("--engine", "auto")
    samples_arg = get_opt("--samples", None)
    samples_override = int(samples_arg) if samples_arg is not None else RENDER_SAMPLES
    render_width = int(get_opt("--width", str(RENDER_WIDTH)))
    render_height = int(get_opt("--height", str(RENDER_HEIGHT)))
    is_cloud = ("--cloud" in argv) or (os.environ.get("CLOUD_MODE") == "1") or (bool(os.environ.get("CI")) and engine_arg != "cycles")

    acc_arg = get_opt("--acceptance-frame", None)
    if acc_arg:
        render_acceptance_frame(
            Path(acc_arg).resolve(),
            engine_arg=engine_arg,
            samples_override=samples_override,
            render_width=render_width,
            render_height=render_height,
            is_cloud=is_cloud,
        )
        return

    timeline_path = Path(get_opt("--timeline", str(WORK_DIR / "timeline.json"))).resolve()
    frames_dir = Path(get_opt("--frames-dir", str(WORK_DIR / "tmp_frames"))).resolve()
    manifest_path = Path(get_opt("--manifest", str(WORK_DIR / "shot_manifest.json"))).resolve()
    fps_arg = get_opt("--fps", None)

    timeline = json.loads(timeline_path.read_text(encoding="utf-8"))
    tl_fps = float(timeline.get("fps") or RENDER_FPS)
    render_fps = int(round(float(fps_arg))) if fps_arg is not None else int(round(tl_fps))
    if fps_arg is not None and abs(tl_fps - render_fps) > 0.05:
        raise ValueError(f"Timeline FPS mismatch: timeline.json has {tl_fps} fps, requested --fps {render_fps}")

    build_and_animate(timeline, render_fps=render_fps, cloud_mode=is_cloud)
    scene = bpy.context.scene
    engine_used = configure_render_engine(
        engine_arg,
        samples_override,
        render_fps=render_fps,
        render_width=render_width,
        render_height=render_height,
        cloud_mode=is_cloud,
    )

    total_frames = int(timeline["total_frames"])
    shots = timeline["shots"]
    shots_by_id = {s["id"]: s for s in shots}

    if "--dry-build" in argv:
        print(
            f"DRY_BUILD_OK: {scene.render.resolution_x}x{scene.render.resolution_y}@{scene.render.fps}fps "
            f"engine={engine_used} shots={len(shots)} frames={total_frames}"
        )
        return

    if "--preview" in argv:
        frames_dir.mkdir(parents=True, exist_ok=True)
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = 92
        picks = sorted({
            0,
            min(len(shots) - 1, 6),
            min(len(shots) - 1, len(shots) // 3),
            min(len(shots) - 1, (2 * len(shots)) // 3),
            *(i for i, sh in enumerate(shots) if "pull_plug" in str(sh.get("gw_action")) or "wall_socket_cord" in str(sh.get("custom_props"))),
            len(shots) - 1,
        })
        picks = [p for p in picks if 0 <= p < len(shots)][:8]
        t0 = time.time()
        for pi in picks:
            s = shots[pi]
            fr = (int(s["frame_start"]) + int(s["frame_end"])) // 2
            scene.frame_set(fr)
            out_p = frames_dir / f"preview_{s['id']}_{s['set']}_{fr:04d}.jpg"
            scene.render.filepath = str(out_p)
            bpy.ops.render.render(write_still=True)
        print(f"PREVIEW_DONE: {len(picks)} frames in {time.time() - t0:.2f}s -> {frames_dir}")
        return

    if "--qa-frames" in argv:
        frames_dir.mkdir(parents=True, exist_ok=True)
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = 92
        qa_indices = []
        seen_idx = set()
        for sh in shots:
            f0 = int(sh["frame_start"])
            f1 = max(f0 + 1, int(sh["frame_end"]))
            fm = (f0 + f1) // 2
            for fr in (min(f1 - 1, f0 + 4), fm, max(f0, f1 - 4)):
                if fr not in seen_idx:
                    seen_idx.add(fr)
                    qa_indices.append(fr)
        t0 = time.time()
        for fr in sorted(qa_indices):
            scene.frame_set(fr)
            scene.render.filepath = str(frames_dir / f"frame_{fr:04d}.jpg")
            bpy.ops.render.render(write_still=True)
        print(f"QA_FRAMES_DONE: {len(qa_indices)} frames in {time.time() - t0:.2f}s -> {frames_dir}")
        return

    if "--benchmark" in argv:
        run_benchmark(scene, engine_used, total_frames, frames_dir, engine_arg)
        return

    if "--calibrate" in argv:
        run_benchmark(scene, engine_used, total_frames, frames_dir, engine_arg)

    target_shot_ids: list[str] = []
    shots_arg = get_opt("--shots", None)
    if shots_arg:
        for raw_id in shots_arg.split(","):
            tok = raw_id.strip()
            if not tok:
                continue
            sid = f"{int(tok):02d}" if tok.isdigit() else tok
            if sid not in shots_by_id:
                raise ValueError(f"Unknown shot id '{tok}' (valid: {list(shots_by_id.keys())})")
            target_shot_ids.append(sid)
    elif "--patch-changed" in argv:
        target_shot_ids = find_changed_shots(manifest_path, timeline, frames_dir)
        if not target_shot_ids:
            print("PATCH_CHANGED: All shots match shot_manifest.json with existing frames; 0 frames to re-render.")
            return

    if target_shot_ids:
        frames_dir.mkdir(parents=True, exist_ok=True)
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = 92
        t0 = time.time()
        rendered_frames = 0
        for sid in target_shot_ids:
            sh = shots_by_id[sid]
            f0 = int(sh["frame_start"])
            f1 = int(sh["frame_end"])
            print(f"PATCH_SHOT {sid} ({sh['set']}, frames [{f0}..{f1 - 1}])")
            scene.frame_start = f0
            scene.frame_end = max(f0, f1 - 1)
            scene.render.filepath = str(frames_dir / "frame_")
            bpy.ops.render.render(animation=True)
            rendered_frames += max(0, f1 - f0)
        write_shot_manifest(manifest_path, timeline, set(target_shot_ids), render_fps=render_fps, render_width=render_width, render_height=render_height)
        print(f"PATCH_DONE: {len(target_shot_ids)} shots ({rendered_frames} frames) in {time.time() - t0:.1f}s")
        return

    s_idx = int(get_opt("--start", "0"))
    e_idx = int(get_opt("--end", str(total_frames - 1)))

    frames_dir.mkdir(parents=True, exist_ok=True)
    scene.frame_start = s_idx
    scene.frame_end = e_idx
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92
    scene.render.filepath = str(frames_dir / "frame_")
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    write_shot_manifest(manifest_path, timeline, set(shots_by_id.keys()), render_fps=render_fps, render_width=render_width, render_height=render_height)
    print(f"RENDER_RANGE_DONE [{s_idx}..{e_idx}] in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
