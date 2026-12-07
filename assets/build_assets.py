"""Build and save reusable assets/greyish_wolf_rig.blend and render character lineup check."""

from __future__ import annotations

import math
import sys
from pathlib import Path
import bpy
from mathutils import Euler, Vector

ASSETS_DIR = Path(__file__).resolve().parent
ROOT_DIR = ASSETS_DIR.parent
if str(ASSETS_DIR) not in sys.path:
    sys.path.insert(0, str(ASSETS_DIR))

from character_builder import (  # noqa: E402
    build_greyish_wolf,
    build_human_npc,
    reset_caches,
    set_face_expression,
)


def clear_scene():
    reset_caches()
    bpy.ops.wm.read_factory_settings(use_empty=True)


def save_greyish_wolf_asset():
    clear_scene()
    gw = build_greyish_wolf("GreyishWolf")
    set_face_expression(gw, 0, "neutral")
    # Pack textures so assets/greyish_wolf_rig.blend is self-contained if opened standalone
    bpy.ops.file.pack_all()
    out_blend = ASSETS_DIR / "greyish_wolf_rig.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print(f"Saved reusable protagonist asset -> {out_blend}")


def render_character_preview():
    """Render 9:16 vertical close-up of Greyish-wolf & human cast check (1080x1920, 60 FPS)."""
    clear_scene()
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = 100
    scene.render.fps = 60
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = -0.45

    world = bpy.data.worlds.new("PreviewWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes["Background"].inputs["Color"].default_value = (0.45, 0.74, 0.98, 1.0)
    nt.nodes["Background"].inputs["Strength"].default_value = 0.95

    sun = bpy.data.lights.new("Sun", type="SUN")
    sun.energy = 3.4
    sun_obj = bpy.data.objects.new("Sun", sun)
    bpy.context.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = Euler((math.radians(40), math.radians(20), math.radians(28)), "XYZ")

    # Greyish-wolf front-3/4 rotated slightly so BOTH left chest lightning & left sleeve '7' are visible!
    gw_main = build_greyish_wolf("GreyishWolf")
    gw_main["root"].location = (-0.75, 0.0, 0.0)
    gw_main["root"].rotation_euler = (0, 0, math.radians(-38))
    set_face_expression(gw_main, 0, "smirk")

    # Supporting human cast next to Greyish-wolf
    mom = build_human_npc("Mom", "mom")
    mom["root"].location = (1.1, 0.3, 0.0)
    mom["root"].rotation_euler = (0, 0, math.radians(15))
    set_face_expression(mom, 0, "wide_eyed_shock")

    friend = build_human_npc("Liam", "best_friend_boy")
    friend["root"].location = (-2.3, 0.4, 0.0)
    friend["root"].rotation_euler = (0, 0, math.radians(-18))
    set_face_expression(friend, 0, "panicked_scream")

    maya = build_human_npc("Maya", "best_friend_girl")
    maya["root"].location = (2.5, 0.5, 0.0)
    maya["root"].rotation_euler = (0, 0, math.radians(22))
    set_face_expression(maya, 0, "happy_grin")

    # Light ground plane & 9:16 vertical camera centered on Greyish-wolf
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    cam_d = bpy.data.cameras.new("PreviewCam")
    cam_d.sensor_fit = "HORIZONTAL"
    cam_d.lens = 24.0
    cam_o = bpy.data.objects.new("PreviewCam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    cam_o.location = (-0.35, -5.8, 1.85)
    cam_o.rotation_euler = (Vector((-0.35, 0.1, 1.35)) - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_o

    out_img = ASSETS_DIR / "preview_cast_check.jpg"
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92
    scene.render.filepath = str(out_img)
    bpy.ops.render.render(write_still=True)
    print(f"Rendered character preview -> {out_img}")


if __name__ == "__main__":
    save_greyish_wolf_asset()
    if "--preview" in sys.argv:
        render_character_preview()
