"""Headless GPU/CPU Blender 4.x/5.x 9:16 60 FPS Roblox 3D Director with Scene-Level V1->V2 Revision."""

from __future__ import annotations

import hashlib
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Euler, Vector

# Permanently locked to 9:16 Vertical YouTube Shorts (1080x1920 @ 60 FPS)
RENDER_WIDTH = 1080
RENDER_HEIGHT = 1920
RENDER_FPS = 60
SHORTS_SAFE_ZONE = {
    "top_px": 190,     # Top status/search bar
    "bottom_px": 460,  # Bottom channel/title/progress overlay (captions sit above y=1460)
    "right_px": 195,   # Right-side like/comment/share/remix icons
    "left_px": 75,
}

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
WORK_DIR = BASE_DIR / "work"
if str(ASSETS_DIR) not in sys.path:
    sys.path.insert(0, str(ASSETS_DIR))

from character_builder import (  # noqa: E402
    build_greyish_wolf,
    build_human_npc,
    make_pbr_mat,
    reset_caches,
    set_face_expression,
)
from environment_builder import (  # noqa: E402
    build_cozy_kitchen,
    build_school_hallway,
    build_town_square,
)

SET_OFFSETS = {
    "kitchen": (0.0, 0.0, 0.0),
    "school_hallway": (60.0, 0.0, 0.0),
    "town_square": (120.0, 0.0, 0.0),
}

# Staged (x_rel, y_rel, z_rel, rot_z) per character role inside each set
SET_SLOTS = {
    "kitchen": {
        "gw": (-0.45, -0.55, 0.0, 0.14),
        "mom": (0.95, 1.95, 0.0, -0.25),
        "dad": (-2.05, 1.55, 0.0, 0.28),
        "liam": (-2.4, -0.5, 0.0, 0.65),
        "maya": (2.2, -0.8, 0.0, -0.60),
        "teacher": (0.2, 2.2, 0.0, 0.0),
        "mayor": (0.0, 2.5, 0.0, 0.0),
        "neighbor": (-2.5, 1.6, 0.0, 0.5),
        "shop": (2.4, 1.8, 0.0, -0.4),
    },
    "school_hallway": {
        "gw": (-0.70, -1.6, 0.0, 0.18),
        "liam": (1.05, -0.35, 0.0, -0.45),
        "maya": (-1.45, 0.95, 0.0, 0.35),
        "teacher": (0.35, 2.85, 0.0, -0.15),
        "mayor": (0.0, 4.4, 0.0, 0.0),
        "mom": (-1.8, 3.2, 0.0, 0.25),
        "dad": (1.8, 3.2, 0.0, -0.25),
        "neighbor": (-1.6, 5.2, 0.0, 0.2),
        "shop": (1.6, 5.2, 0.0, -0.2),
    },
    "town_square": {
        "gw": (-0.85, -2.0, 0.0, 0.18),
        "liam": (1.20, -1.4, 0.0, -0.35),
        "maya": (-2.75, -0.85, 0.0, 0.35),
        "neighbor": (-4.0, 1.5, 0.0, 0.45),
        "shop": (3.8, 1.3, 0.0, -0.45),
        "teacher": (-3.0, 2.4, 0.0, 0.25),
        "mom": (2.8, 2.2, 0.0, -0.25),
        "dad": (3.8, -0.4, 0.0, -0.5),
        "mayor": (0.0, 4.6, 0.50, 0.0),  # Stands on Clock Tower stage!
    },
}

SET_DEFAULT_MEMBERS = {
    "kitchen": {"gw", "mom", "dad"},
    "school_hallway": {"gw", "liam", "maya", "teacher"},
    "town_square": {"gw", "liam", "maya", "neighbor", "shop", "mayor", "mom", "dad", "teacher"},
}

NUM_COLORS = {
    "cyan": (0.02, 0.62, 0.92, 1.0),
    "green": (0.04, 0.68, 0.18, 1.0),
    "orange": (0.94, 0.36, 0.02, 1.0),
    "red": (0.92, 0.06, 0.08, 1.0),
    "gold": (0.92, 0.52, 0.02, 1.0),
}


def clear_scene():
    reset_caches()
    bpy.ops.wm.read_factory_settings(use_empty=True)


def detect_gpu_cycles() -> tuple[bool, str | None, str]:
    """Safely detect CUDA / OptiX GPU support for Cycles."""
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
    except Exception:
        return False, None, "CPU"

    # Check CUDA first; prefer OPTIX only on RTX cards to avoid Pascal OptiX driver warnings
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


def setup_world_and_lighting():
    scene = bpy.context.scene
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.45

    world = bpy.data.worlds.new("RobloxDaylight")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.44, 0.74, 0.98, 1.0)
    bg.inputs["Strength"].default_value = 0.95
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Bright Roblox daylight Sun (energy = 3.8 requested, balanced with exposure -0.45)
    sun_data = bpy.data.lights.new("RobloxSun", type="SUN")
    sun_data.energy = 3.8
    sun_data.color = (1.0, 0.97, 0.91)
    sun_data.angle = math.radians(3.5)
    sun_obj = bpy.data.objects.new("RobloxSun", sun_data)
    bpy.context.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = Euler((math.radians(42), math.radians(18), math.radians(32)), "XYZ")

    # Soft sky fill over Town Square
    fill = bpy.data.lights.new("TownSkyFill", type="AREA")
    fill.energy = 85.0
    fill.size = 24.0
    fill.color = (0.86, 0.94, 1.0)
    fill_o = bpy.data.objects.new("TownSkyFill", fill)
    bpy.context.collection.objects.link(fill_o)
    fill_o.location = (120.0, -4.0, 16.0)


def setup_bloom_compositor():
    """Add subtle clean bloom/glare via Blender 4.x/5.x compositor."""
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


def configure_render_engine(engine_arg: str = "auto", samples_override: int | None = None) -> str:
    scene = bpy.context.scene
    scene.render.resolution_x = RENDER_WIDTH
    scene.render.resolution_y = RENDER_HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.fps = RENDER_FPS
    scene.render.use_motion_blur = False

    has_gpu, gpu_backend, gpu_name = detect_gpu_cycles()
    use_cycles = (engine_arg == "cycles") or (engine_arg == "auto" and has_gpu)

    if use_cycles:
        scene.render.engine = "CYCLES"
        if has_gpu:
            scene.cycles.device = "GPU"
        else:
            scene.cycles.device = "CPU"
        scene.cycles.samples = samples_override or 32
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
        print(f"[blender_director] Render Engine: CYCLES ({scene.cycles.device} {gpu_backend or ''} {gpu_name}, samples={scene.cycles.samples})")
        return "CYCLES"

    # Headless cloud CPU / EEVEE mode: auto-pick BLENDER_EEVEE_NEXT (4.2-4.5) or BLENDER_EEVEE (5.x)
    avail = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    eevee_id = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in avail else "BLENDER_EEVEE"
    scene.render.engine = eevee_id
    ee = scene.eevee
    ee.taa_render_samples = samples_override or 24
    if hasattr(ee, "use_shadows"):
        ee.use_shadows = True
    if hasattr(ee, "shadow_resolution_scale"):
        ee.shadow_resolution_scale = 0.75
    if hasattr(ee, "use_fast_gi"):
        ee.use_fast_gi = True
    elif hasattr(ee, "use_gtao"):
        ee.use_gtao = True
    if hasattr(ee, "use_raytracing"):
        ee.use_raytracing = False
    if hasattr(ee, "use_volumetric_shadows"):
        ee.use_volumetric_shadows = False
    if hasattr(ee, "use_bloom"):
        ee.use_bloom = True
    setup_bloom_compositor()
    print(f"[blender_director] Render Engine: {eevee_id} (CPU/Headless, samples={ee.taa_render_samples})")
    return eevee_id


def _set_vis(obj: bpy.types.Object, frame: int, visible: bool):
    prev = bpy.context.preferences.edit.keyframe_new_interpolation_type
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "CONSTANT"
    obj.hide_render = not visible
    obj.keyframe_insert("hide_render", frame=frame)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = prev


def _apply_bezier_auto_clamped(obj: bpy.types.Object):
    """Apply smooth BEZIER AUTO_CLAMPED handles across Blender 5.x Slotted Actions and 4.x Actions."""
    if not obj.animation_data or not obj.animation_data.action:
        return
    act = obj.animation_data.action
    fcurves = None
    try:
        import bpy_extras.anim_utils as anim_utils

        if getattr(obj.animation_data, "action_slot", None) is not None:
            cb = anim_utils.action_get_channelbag_for_slot(act, obj.animation_data.action_slot)
            if cb:
                fcurves = cb.fcurves
    except Exception:
        pass
    if fcurves is None and hasattr(act, "fcurves"):
        fcurves = act.fcurves
    if not fcurves:
        return
    for fc in fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"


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
):
    if loc is not None:
        rig["root"].location = (loc[0], loc[1], loc[2] + jump_z)
        rig["root"].keyframe_insert("location", frame=frame)
    if rot_z is not None:
        rig["root"].rotation_euler = (0.0, 0.0, rot_z)
        rig["root"].keyframe_insert("rotation_euler", frame=frame)

    swing = math.sin(walk) * 0.65
    rig["leg_l"].rotation_euler = (swing, 0.0, 0.0)
    rig["leg_r"].rotation_euler = (-swing, 0.0, 0.0)
    # Negate arm_x/arm_y so positive values swing arms FORWARD (-Y) and OUTWARD rather than behind the torso
    rig["arm_l"].rotation_euler = (-swing * 0.78 - arm_l_x, -arm_l_y, 0.0)
    rig["arm_r"].rotation_euler = (swing * 0.78 - arm_r_x, -arm_r_y, 0.0)
    rig["torso"].rotation_euler = (torso_x, 0.0, 0.0)
    rig["head"].rotation_euler = (head_x, 0.0, head_z)

    for k in ("leg_l", "leg_r", "arm_l", "arm_r", "torso", "head"):
        rig[k].keyframe_insert("rotation_euler", frame=frame)


def _dist_point_to_seg_xy(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    denom = dx * dx + dy * dy
    if denom <= 1e-8:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / denom))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _compute_shot_camera(s: dict, ox: float, oy: float, oz: float, slots: dict):
    focus_id = s.get("focus", "gw")
    if focus_id not in slots:
        focus_id = "gw"
    fx, fy, fz, frot = slots[focus_id]
    target = Vector((ox + fx, oy + fy, oz + fz + 1.40))

    gx, gy, gz, _ = slots["gw"]
    gw_target = Vector((ox + gx, oy + gy, oz + gz + 1.44))
    is_indoor = s["set"] in ("kitchen", "school_hallway")

    cam_preset = s.get("cam", "push_in")
    mood = s.get("mood", "curious")
    lens0, lens1 = 24.0, 24.0

    if cam_preset == "wide_establish":
        center_t = gw_target.lerp(target, 0.35)
        if is_indoor:
            l0 = Vector((ox - 0.55, oy - 5.1, oz + 2.05))
            l1 = Vector((ox + 0.35, oy - 4.3, oz + 1.92))
        else:
            l0 = Vector((ox - 1.2, oy - 7.6, oz + 2.85))
            l1 = Vector((ox + 0.5, oy - 6.3, oz + 2.45))
        lk0, lk1 = center_t + Vector((0, 0, 0.12)), center_t
    elif cam_preset == "closeup_face":
        fwd = Vector((math.sin(frot), -math.cos(frot), 0.0))
        side = Vector((math.cos(frot), math.sin(frot), 0.0))
        t_face = target + Vector((0, 0, 0.44))
        l0 = t_face + fwd * 2.45 - side * 0.22 + Vector((0, 0, 0.08))
        l1 = t_face + fwd * 2.15 + side * 0.14 + Vector((0, 0, 0.04))
        lk0, lk1 = t_face, t_face
        if mood in ("reveal", "panic"):
            lens0, lens1 = 24.0, 28.5
    elif cam_preset == "over_shoulder":
        if focus_id != "gw":
            side_sign = 1.0 if target.x >= gw_target.x else -1.0
            l0 = gw_target + Vector((side_sign * 1.55, -2.25, 0.42))
            l1 = gw_target + Vector((side_sign * 1.35, -1.95, 0.38))
            lk0 = gw_target.lerp(target, 0.72) + Vector((0.0, 0.0, 0.08))
            lk1 = gw_target.lerp(target, 0.78) + Vector((0.0, 0.0, 0.06))
        else:
            mid = gw_target.lerp(target, 0.52) + Vector((0.10, 0, 0.08))
            l0 = gw_target + Vector((-1.45, -2.95, 0.48))
            l1 = gw_target + Vector((-1.10, -2.55, 0.42))
            lk0, lk1 = mid, mid
    elif cam_preset == "low_angle_hero":
        l0 = target + Vector((-1.4, -4.4, -0.65))
        l1 = target + Vector((0.9, -3.7, -0.45))
        lk0, lk1 = target + Vector((0, 0, 0.55)), target + Vector((0, 0, 0.72))
        if mood in ("reveal", "panic"):
            lens0, lens1 = 24.0, 28.5
    elif cam_preset == "orbit_left":
        l0 = target + Vector((-3.1, -4.4, 0.75))
        l1 = target + Vector((-0.6, -5.2, 0.58))
        lk0, lk1 = target, target
    elif cam_preset == "chase_follow":
        l0 = gw_target + Vector((-1.6, -4.6, 0.85))
        l1 = gw_target + Vector((1.1, -2.4, 0.68))
        lk0, lk1 = gw_target, gw_target + Vector((0, 1.3, 0.1))
    else:  # push_in
        dist_y = -4.0 if is_indoor else -4.6
        l0 = target + Vector((-0.60, dist_y, 0.45))
        l1 = target + Vector((-0.12, dist_y + 0.95, 0.30))
        lk0, lk1 = target, target
        if mood in ("reveal", "panic"):
            lens0, lens1 = 24.0, 27.5
    return l0, l1, lk0, lk1, lens0, lens1, focus_id, cam_preset


def _create_floating_badge(
    parent_head: bpy.types.Object,
    name: str,
    text_str: str,
    color_rgba: tuple[float, float, float, float],
    z_off: float = 1.15,
) -> bpy.types.Object:
    bpy.ops.object.text_add(location=(0.0, 0.0, z_off), rotation=(math.radians(90), 0.0, 0.0))
    obj = bpy.context.active_object
    obj.name = name
    obj.data.body = text_str
    obj.data.size = 0.52
    obj.data.extrude = 0.045
    obj.data.bevel_depth = 0.008
    obj.data.align_x = "CENTER"
    obj.data.align_y = "CENTER"
    mat = make_pbr_mat(f"BadgeMat_{name}_{text_str}", color_rgba, rough=0.30, emit_strength=0.68)
    obj.data.materials.append(mat)
    obj.parent = parent_head
    _set_vis(obj, 0, False)
    return obj


def build_and_animate(timeline: dict):
    clear_scene()
    setup_world_and_lighting()

    kitchen_props = build_cozy_kitchen(SET_OFFSETS["kitchen"])
    build_school_hallway(SET_OFFSETS["school_hallway"])
    town_props = build_town_square(SET_OFFSETS["town_square"])

    total_frames = int(timeline["total_frames"])
    shots = timeline["shots"]

    # Always spawn Greyish-wolf protagonist
    gw = build_greyish_wolf("GreyishWolf")
    rigs: dict[str, dict] = {"gw": gw}

    # Spawn strictly 100% human cast
    for c in timeline.get("cast", []):
        cid = c["id"]
        preset = c.get("preset", "townsperson")
        rigs[cid] = build_human_npc(f"NPC_{cid}_{preset}", preset)

    # Extra background human townspeople for lively Town Square & School Hallway
    bg_specs = [
        ("BgTown1", "townsperson", (115.5, 4.2, 0.0), 0.3, "happy_grin"),
        ("BgTown2", "neighbor", (125.5, 3.8, 0.0), -0.4, "wide_eyed_shock"),
        ("BgTown3", "shopkeeper", (113.8, -5.2, 0.0), 0.6, "neutral"),
        ("BgSchool1", "townsperson", (58.3, 6.2, 0.0), 0.2, "neutral"),
    ]
    for bname, bpreset, bloc, brot, bexpr in bg_specs:
        brig = build_human_npc(bname, bpreset)
        _set_pose(brig, 0, loc=bloc, rot_z=brot)
        set_face_expression(brig, 0, bexpr)

    # Pre-create any dynamic 3D floating numbers referenced in timeline
    badges: dict[tuple[str, str, str], bpy.types.Object] = {}
    for s in shots:
        if s.get("num_gw"):
            col_key = s.get("num_color", "cyan")
            k = ("gw", str(s["num_gw"]), col_key)
            if k not in badges:
                badges[k] = _create_floating_badge(gw["head"], f"Badge_gw_{len(badges)}", str(s["num_gw"]), NUM_COLORS.get(col_key, NUM_COLORS["cyan"]))
        for cid, val in (s.get("num_other") or {}).items():
            if cid in rigs:
                k = (cid, str(val), "gold")
                if k not in badges:
                    z_top = 1.48 if cid == "mayor" else 1.15
                    badges[k] = _create_floating_badge(rigs[cid]["head"], f"Badge_{cid}_{len(badges)}", str(val), NUM_COLORS["gold"], z_off=z_top)

    # Spark props in Town Square for climax beats
    m_spark = make_pbr_mat("SparkGold", (1.0, 0.72, 0.14, 1.0), emit_strength=2.2)
    sparks = []
    for si in range(8):
        bpy.ops.mesh.primitive_cube_add(size=0.26, location=(120.0, 4.6, 2.5))
        sp = bpy.context.active_object
        sp.name = f"ClimaxSpark_{si}"
        sp.data.materials.append(m_spark)
        _set_vis(sp, 0, False)
        sparks.append(sp)

    # Camera setup (horizontal fit 24mm gives crisp wide-normal vertical 9:16 framing)
    cam_data = bpy.data.cameras.new("MainCam")
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.lens = 24.0
    cam_obj = bpy.data.objects.new("MainCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    # Animate Kitchen & Town Square clocks smoothly
    for clock_info in (kitchen_props, town_props):
        for fr in (0, total_frames - 1):
            ang = -(fr / float(max(1, total_frames - 1))) * math.pi * 2.0
            clock_info["clock_min"].rotation_euler = (0.0, ang * 4.0, 0.0)
            clock_info["clock_hr"].rotation_euler = (0.0, ang * 0.5, 0.0)
            clock_info["clock_min"].keyframe_insert("rotation_euler", frame=fr)
            clock_info["clock_hr"].keyframe_insert("rotation_euler", frame=fr)

    # Track active badges so we toggle hide_render cleanly at each shot boundary
    active_badge_keys: set[tuple[str, str, str]] = set()

    # Animate all shots!
    prev_interp = bpy.context.preferences.edit.keyframe_new_interpolation_type
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "BEZIER"

    for s_idx, s in enumerate(shots):
        f0 = int(s["frame_start"])
        f1 = max(f0 + 4, int(s["frame_end"]))
        f_mid = (f0 + f1) // 2
        set_name = s["set"]
        ox, oy, oz = SET_OFFSETS.get(set_name, SET_OFFSETS["town_square"])
        slots = SET_SLOTS.get(set_name, SET_SLOTS["town_square"])

        # Compute camera first so foreground obstructors on closeup_face / over_shoulder can be cleared automatically
        l0, l1, lk0, lk1, _, _, focus_id, cam_preset = _compute_shot_camera(s, ox, oy, oz, slots)

        # Position active cast inside current set; park off-set or camera-blocking actors cleanly
        active_members = set(SET_DEFAULT_MEMBERS.get(set_name, {"gw"}))
        if s.get("focus"):
            active_members.add(s["focus"])
        for cid_extra in (s.get("num_other") or {}):
            active_members.add(cid_extra)

        for cid, rig in rigs.items():
            sx, sy, sz, srot = slots.get(cid, (0.0, 0.0, 0.0, 0.0))
            base_loc = (ox + sx, oy + sy, oz + sz)
            blocked = False
            if cid in active_members and cid != focus_id and cam_preset in ("closeup_face", "over_shoulder"):
                near_cam = min(
                    math.hypot(base_loc[0] - l0.x, base_loc[1] - l0.y),
                    math.hypot(base_loc[0] - l1.x, base_loc[1] - l1.y),
                )
                on_ray = min(
                    _dist_point_to_seg_xy(base_loc[0], base_loc[1], l0.x, l0.y, lk0.x, lk0.y),
                    _dist_point_to_seg_xy(base_loc[0], base_loc[1], l1.x, l1.y, lk1.x, lk1.y),
                )
                if near_cam < 1.75 or (cam_preset == "closeup_face" and on_ray < 1.35):
                    blocked = True

            if cid not in active_members or blocked:
                _set_pose(rig, f0, loc=(-80.0, 80.0, -30.0), rot_z=0.0)
                _set_pose(rig, f1 - 1, loc=(-80.0, 80.0, -30.0), rot_z=0.0)
                continue

            if cid == "gw":
                act = s.get("gw_action", "idle_look")
                exprs = s.get("gw_expr", ["neutral", "neutral"])
                e0 = exprs[0] if len(exprs) > 0 else "neutral"
                e1 = exprs[1] if len(exprs) > 1 else e0

                # Keyframe dynamic 2D face decals + blink + subtle speech beats
                set_face_expression(rig, f0, e0)
                if e0 in ("neutral", "smirk", "happy_grin") and (f_mid - f0) > 36:
                    set_face_expression(rig, f0 + 24, "talking_open")
                    set_face_expression(rig, f0 + 36, e0)
                if f1 - f0 > 50:
                    # Periodic natural 4-frame eye blink
                    set_face_expression(rig, f_mid - 10, "blink_closed")
                    set_face_expression(rig, f_mid - 6, e1)
                else:
                    set_face_expression(rig, f_mid, e1)

                # Expressive Roblox character choreography
                if act in ("walk_in", "sprint_forward", "run_away"):
                    dir_y = 2.6 if act == "sprint_forward" else 1.4
                    steps = 6
                    for k in range(steps + 1):
                        frac = k / float(steps)
                        fr = int(round(f0 + frac * (f1 - f0 - 2)))
                        lx = base_loc[0] + math.sin(frac * 2.0) * 0.25
                        ly = base_loc[1] - 1.2 + frac * dir_y
                        _set_pose(
                            rig,
                            fr,
                            loc=(lx, ly, base_loc[2]),
                            rot_z=math.radians(168 if dir_y > 0 else 0),
                            walk=frac * (f1 - f0) * 0.22,
                            torso_x=-0.16 if act == "sprint_forward" else -0.06,
                        )
                elif act == "panic_hands":
                    _set_pose(rig, f0, loc=base_loc, rot_z=srot, arm_l_x=1.55, arm_r_x=1.55, arm_l_y=0.3, arm_r_y=-0.3, head_x=-0.12)
                    _set_pose(rig, f_mid, loc=base_loc, rot_z=srot + 0.15, arm_l_x=1.85, arm_r_x=1.85, arm_l_y=0.4, arm_r_y=-0.4, head_z=0.22, jump_z=0.14)
                    _set_pose(rig, f1 - 2, loc=base_loc, rot_z=srot - 0.1, arm_l_x=1.45, arm_r_x=1.45, head_z=-0.18)
                elif act == "point_up":
                    _set_pose(rig, f0, loc=base_loc, rot_z=srot, arm_l_x=0.3)
                    _set_pose(rig, f_mid, loc=base_loc, rot_z=srot, arm_l_x=2.35, head_x=-0.22)
                    _set_pose(rig, f1 - 2, loc=base_loc, rot_z=srot, arm_l_x=1.9, head_x=-0.1)
                elif act in ("grab_prop", "yank"):
                    _set_pose(rig, f0, loc=base_loc, rot_z=srot, arm_l_x=1.4, arm_r_x=1.4, torso_x=-0.2)
                    _set_pose(rig, f_mid, loc=(base_loc[0], base_loc[1] - 0.4, base_loc[2]), rot_z=srot, arm_l_x=1.1, arm_r_x=1.1, torso_x=0.25)
                    _set_pose(rig, f1 - 2, loc=(base_loc[0], base_loc[1] - 0.5, base_loc[2]), rot_z=srot, arm_l_x=0.8, arm_r_x=0.8)
                elif act in ("cheer", "wave"):
                    _set_pose(rig, f0, loc=base_loc, rot_z=srot, arm_l_x=2.4 if act == "cheer" else 0.1, arm_r_x=2.4)
                    _set_pose(rig, f_mid, loc=base_loc, rot_z=srot, arm_l_x=2.7 if act == "cheer" else 0.1, arm_r_x=2.7, arm_r_y=-0.35, jump_z=0.24 if act == "cheer" else 0.0)
                    _set_pose(rig, f1 - 2, loc=base_loc, rot_z=srot, arm_l_x=2.2 if act == "cheer" else 0.0, arm_r_x=2.2)
                elif act == "jump_float":
                    _set_pose(rig, f0, loc=base_loc, rot_z=srot, jump_z=0.0)
                    _set_pose(rig, f_mid, loc=base_loc, rot_z=srot + 0.1, arm_l_y=0.45, arm_r_y=-0.45, jump_z=0.62)
                    _set_pose(rig, f1 - 2, loc=base_loc, rot_z=srot, arm_l_y=0.35, arm_r_y=-0.35, jump_z=0.48)
                elif act in ("recoil", "lean_in"):
                    dx = 0.25 if act == "recoil" else -0.22
                    _set_pose(rig, f0, loc=base_loc, rot_z=srot, torso_x=dx * 0.5, arm_l_x=0.7, arm_r_x=0.7)
                    _set_pose(rig, f_mid, loc=(base_loc[0], base_loc[1] + (0.35 if act == "recoil" else -0.35), base_loc[2]), rot_z=srot, torso_x=dx, head_x=-0.12)
                    _set_pose(rig, f1 - 2, loc=base_loc, rot_z=srot)
                elif act == "shrug":
                    _set_pose(rig, f0, loc=base_loc, rot_z=srot, arm_l_x=0.6, arm_r_x=0.6, arm_l_y=0.45, arm_r_y=-0.45, head_z=0.14)
                    _set_pose(rig, f_mid, loc=base_loc, rot_z=srot, arm_l_x=0.85, arm_r_x=0.85, arm_l_y=0.60, arm_r_y=-0.60, head_z=-0.14)
                    _set_pose(rig, f1 - 2, loc=base_loc, rot_z=srot, arm_l_x=0.5, arm_r_x=0.5)
                elif act == "freeze_pose":
                    _set_pose(rig, f0, loc=base_loc, rot_z=srot, arm_l_x=1.4, arm_r_x=0.8, head_z=0.15)
                    _set_pose(rig, f1 - 2, loc=base_loc, rot_z=srot, arm_l_x=1.4, arm_r_x=0.8, head_z=0.15)
                else:  # idle_look / nod / talk_fast / run_stop
                    _set_pose(rig, f0, loc=base_loc, rot_z=srot, arm_r_x=0.55 if act == "talk_fast" else 0.15, head_z=-0.10)
                    _set_pose(rig, f_mid, loc=base_loc, rot_z=srot, arm_l_x=0.45 if act == "talk_fast" else 0.10, arm_r_x=0.85 if act == "talk_fast" else 0.25, head_x=-0.10, head_z=0.12)
                    _set_pose(rig, f1 - 2, loc=base_loc, rot_z=srot, head_x=0.0, head_z=0.0)
            else:
                # Supporting human NPC subtle reaction animation & dynamic face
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
                elif s.get("focus") == cid:
                    npc_expr = "talking_open"

                set_face_expression(rig, f0, npc_expr)
                is_focused = (s.get("focus") == cid)
                _set_pose(
                    rig,
                    f0,
                    loc=base_loc,
                    rot_z=srot,
                    arm_r_x=0.85 if is_focused else 0.10,
                    head_z=0.10 if is_focused else 0.0,
                )
                _set_pose(
                    rig,
                    f_mid,
                    loc=base_loc,
                    rot_z=srot,
                    arm_l_x=0.65 if is_focused else 0.05,
                    arm_r_x=1.15 if is_focused else 0.20,
                    head_z=-0.10 if is_focused else 0.08,
                )
                _set_pose(
                    rig,
                    f1 - 1,
                    loc=base_loc,
                    rot_z=srot,
                    arm_l_x=0.35 if is_focused else 0.05,
                    arm_r_x=0.55 if is_focused else 0.15,
                    head_z=0.0,
                )

        # Toggle floating 3D badges cleanly for this shot
        desired_keys: set[tuple[str, str, str]] = set()
        if s.get("num_gw"):
            desired_keys.add(("gw", str(s["num_gw"]), s.get("num_color", "cyan")))
        for cid, val in (s.get("num_other") or {}).items():
            if cid in rigs:
                desired_keys.add((cid, str(val), "gold"))

        for k in active_badge_keys - desired_keys:
            if k in badges:
                _set_vis(badges[k], f0, False)
        for k in desired_keys - active_badge_keys:
            if k in badges:
                _set_vis(badges[k], f0, True)
        active_badge_keys = desired_keys

        # Climax sparks on spark/triumph beats in Town Square
        if s.get("sfx") == "spark" and set_name == "town_square":
            for si, sp in enumerate(sparks):
                _set_vis(sp, f0, True)
                sp.location = (120.0, 4.6, 2.5)
                sp.keyframe_insert("location", frame=f0)
                ang = (si / 8.0) * math.pi * 2.0
                sp.location = (120.0 + math.cos(ang) * 3.0, 4.6 + math.sin(ang) * 1.8, 4.4 + (si % 3) * 0.6)
                sp.keyframe_insert("location", frame=f1 - 2)
                _set_vis(sp, f1, False)

    # Apply smooth BEZIER AUTO_CLAMPED to all character limbs & roots!
    for rig in rigs.values():
        for k in ("root", "torso", "head", "arm_l", "arm_r", "leg_l", "leg_r"):
            _apply_bezier_auto_clamped(rig[k])

    # Dynamic 9:16 60 FPS Camera Cuts locked to YouTube Shorts Safe Zone (centered on Greyish-wolf)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    for s_idx, s in enumerate(shots):
        f0 = int(s["frame_start"])
        f1 = max(f0 + 4, int(s["frame_end"]))
        set_name = s["set"]
        ox, oy, oz = SET_OFFSETS.get(set_name, SET_OFFSETS["town_square"])
        slots = SET_SLOTS.get(set_name, SET_SLOTS["town_square"])

        l0, l1, lk0, lk1, lens0, lens1, _, _ = _compute_shot_camera(s, ox, oy, oz, slots)

        cam_obj.location = l0
        cam_obj.rotation_euler = (lk0 - l0).to_track_quat("-Z", "Y").to_euler()
        cam_obj.keyframe_insert("location", frame=f0)
        cam_obj.keyframe_insert("rotation_euler", frame=f0)
        cam_data.lens = lens0
        cam_data.keyframe_insert("lens", frame=f0)

        cam_obj.location = l1
        cam_obj.rotation_euler = (lk1 - l1).to_track_quat("-Z", "Y").to_euler()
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
                        for idx_kp, kp in enumerate(fc.keyframe_points):
                            if idx_kp % 2 == 0:
                                kp.interpolation = "BEZIER"
                                kp.handle_left_type = "AUTO_CLAMPED"
                                kp.handle_right_type = "AUTO_CLAMPED"
                            else:
                                kp.interpolation = "CONSTANT"
            except Exception:
                pass


def run_benchmark(scene: bpy.types.Scene, engine_used: str, total_frames: int, frames_dir: Path, engine_arg: str = "auto") -> tuple[str, int]:
    """Render 10 representative frames (after 1 warmup frame) and auto-calibrate samples."""
    frames_dir.mkdir(parents=True, exist_ok=True)
    step = max(1, total_frames // 10)
    sample_frames = [min(total_frames - 1, i * step + 5) for i in range(10)]
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92

    # Warm up shader/BVH compilation on 1 frame before timing 10 frames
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
        if est_total_min > 75.0:
            new_s = max(24, int(cur_s * (70.0 / max(1.0, est_total_min))))
        elif est_total_min < 35.0:
            new_s = min(48, int(cur_s * (60.0 / max(1.0, est_total_min))))
        else:
            new_s = cur_s
        new_s = max(24, min(48, new_s))
        scene.cycles.samples = new_s
        print(f"AUTO-CALIBRATED CYCLES samples: {cur_s} -> {new_s}")
        return engine_used, new_s
    else:
        cur_s = scene.eevee.taa_render_samples
        # With 2 workers, 60 min single-worker ~= 30 min wall-clock
        if est_total_min > 65.0:
            new_s = max(12, int(cur_s * (55.0 / max(1.0, est_total_min))))
            scene.eevee.taa_render_samples = new_s
            print(f"AUTO-CALIBRATED EEVEE samples: {cur_s} -> {new_s}")
            return engine_used, new_s
        return engine_used, cur_s


def shot_signature(shot: dict) -> str:
    """Compute stable hash for a shot's visual/animation parameters to support V1->V2 patching."""
    keys = (
        "id", "set", "mood", "cam", "sfx", "gw_expr", "gw_action",
        "focus", "num_gw", "num_color", "num_other", "frame_start", "frame_end",
    )
    payload = {k: shot.get(k) for k in keys}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def write_shot_manifest(manifest_path: Path, timeline: dict, rendered_shot_ids: set[str] | None = None):
    existing = {}
    if manifest_path.exists():
        try:
            existing = json.loads(manifest_path.read_text(encoding="utf-8")).get("shots", {})
        except Exception:
            existing = {}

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
            "cam": s.get("cam"),
            "version": version,
        }
    manifest_path.write_text(
        json.dumps({"resolution": f"{RENDER_WIDTH}x{RENDER_HEIGHT}", "fps": RENDER_FPS, "shots": shots_map}, indent=2),
        encoding="utf-8",
    )


def find_changed_shots(manifest_path: Path, timeline: dict, frames_dir: Path) -> list[str]:
    if not manifest_path.exists():
        return [s["id"] for s in timeline["shots"]]
    prev = json.loads(manifest_path.read_text(encoding="utf-8")).get("shots", {})
    changed = []
    for s in timeline["shots"]:
        sid = s["id"]
        sig = shot_signature(s)
        f0, f1 = int(s["frame_start"]), int(s["frame_end"])
        missing_frame = any(not (frames_dir / f"frame_{fr:04d}.jpg").exists() for fr in range(f0, f1))
        if prev.get(sid, {}).get("signature") != sig or missing_frame:
            changed.append(sid)
    return changed


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []

    def get_opt(flag: str, default=None):
        if flag in argv:
            idx = argv.index(flag)
            if idx + 1 < len(argv):
                return argv[idx + 1]
        return default

    timeline_path = Path(get_opt("--timeline", str(WORK_DIR / "timeline.json")))
    frames_dir = Path(get_opt("--frames-dir", str(WORK_DIR / "tmp_frames")))
    manifest_path = Path(get_opt("--manifest", str(WORK_DIR / "shot_manifest.json")))
    engine_arg = get_opt("--engine", "auto")
    samples_arg = get_opt("--samples", None)
    samples_override = int(samples_arg) if samples_arg is not None else None

    timeline = json.loads(timeline_path.read_text(encoding="utf-8"))
    build_and_animate(timeline)
    scene = bpy.context.scene
    engine_used = configure_render_engine(engine_arg, samples_override)

    total_frames = int(timeline["total_frames"])
    shots = timeline["shots"]
    shots_by_id = {s["id"]: s for s in shots}

    if "--preview" in argv:
        frames_dir.mkdir(parents=True, exist_ok=True)
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = 92
        picks = [0, 3, 5, 10, 14, len(shots) - 1]
        test_frames = []
        for pi in picks:
            if 0 <= pi < len(shots):
                s = shots[pi]
                test_frames.append((s["id"], s["set"], (int(s["frame_start"]) + int(s["frame_end"])) // 2))
        t0 = time.time()
        for sid, sname, fr in test_frames:
            scene.frame_set(fr)
            out_p = frames_dir / f"preview_{sid}_{sname}_{fr:04d}.jpg"
            scene.render.filepath = str(out_p)
            bpy.ops.render.render(write_still=True)
        print(f"PREVIEW_DONE: {len(test_frames)} frames in {time.time() - t0:.2f}s -> {frames_dir}")
        return

    if "--benchmark" in argv:
        run_benchmark(scene, engine_used, total_frames, frames_dir, engine_arg)
        return

    if "--calibrate" in argv:
        run_benchmark(scene, engine_used, total_frames, frames_dir, engine_arg)

    # Scene-level V1 -> V2 patch modes: --shots 03,07 OR --patch-changed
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
        write_shot_manifest(manifest_path, timeline, set(target_shot_ids))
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
    write_shot_manifest(manifest_path, timeline, set(shots_by_id.keys()))
    print(f"RENDER_RANGE_DONE [{s_idx}..{e_idx}] in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
