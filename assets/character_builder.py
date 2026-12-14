"""Modular Blender 4.x/5.x Roblox R6/R15 character builder with 3D articulated faces & procedural PBR shaders."""

from __future__ import annotations

import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Euler, Vector

try:
    from assets.bread_dudes_assets import (
        make_game_plastic_mat,
        reset_bread_caches,
    )
except ImportError:
    try:
        from .bread_dudes_assets import (
            make_game_plastic_mat,
            reset_bread_caches,
        )
    except ImportError:
        from bread_dudes_assets import (
            make_game_plastic_mat,
            reset_bread_caches,
        )

ASSETS_DIR = Path(__file__).resolve().parent
FACES_DIR = ASSETS_DIR / "faces"
TEX_DIR = ASSETS_DIR / "textures"

_MAT_CACHE: dict[str, bpy.types.Material] = {}
_IMG_CACHE: dict[str, bpy.types.Image] = {}


def reset_caches():
    _MAT_CACHE.clear()
    _IMG_CACHE.clear()
    reset_bread_caches()


def load_image_cached(path: Path, colorspace: str = "sRGB") -> bpy.types.Image:
    key = f"{path.resolve()}::{colorspace}"
    if key in _IMG_CACHE:
        img = _IMG_CACHE[key]
        if img.name in bpy.data.images:
            return img
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = colorspace
    _IMG_CACHE[key] = img
    return img


def _infer_surface_kind(name: str, metallic: float, rough: float) -> str:
    low = name.lower()
    if any(k in low for k in ("skin", "lid")):
        return "skin"
    if any(k in low for k in ("hair", "bacon", "bob", "spike", "brow")):
        return "hair"
    if any(k in low for k in ("gaiter", "jacket", "shirt", "shorts", "pants", "robe", "suit", "cloth", "fabric", "strap", "hood", "plaid")):
        return "fabric"
    if any(k in low for k in ("plaster", "stucco", "wain")):
        return "plaster"
    if any(k in low for k in ("concrete", "pillar", "column")):
        return "concrete"
    if any(k in low for k in ("brick", "wall", "house", "schoolbrick", "building")):
        return "brick"
    if any(k in low for k in ("wood", "table", "door", "counter", "fence", "plank", "trunk", "bench", "toast", "frame", "roof")):
        return "wood"
    if any(k in low for k in ("road", "asphalt", "cobble", "sidewalk", "curb", "tile", "floor", "slate", "rock", "stone", "grass", "foliage", "lawn")):
        return "stone"
    if metallic >= 0.20 or any(k in low for k in ("metal", "silver", "gold", "steel", "handle", "knob", "lamp", "mic")):
        return "metal"
    if rough <= 0.35:
        return "gloss"
    return "plastic"


def _attach_procedural_pbr(
    nt: bpy.types.NodeTree,
    bsdf: bpy.types.Node,
    rgba: tuple[float, float, float, float],
    rough: float,
    surface: str,
):
    """Attach procedural ShaderNodeTex* albedo variation, roughness breakup & bump so no solid flat shaders exist."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vec_out = tc.outputs["Object"]

    if surface == "brick":
        # Box-UV mapped horizontal brick courses (eliminates vertical Z-extruded wall barcodes!)
        uv_vec = tc.outputs["UV"]
        mp_b = nt.nodes.new("ShaderNodeMapping")
        mp_b.inputs["Scale"].default_value = (2.8, 2.2, 1.0)
        tex_b = nt.nodes.new("ShaderNodeTexBrick")
        tex_b.offset = 0.5
        tex_b.inputs["Scale"].default_value = 3.2
        tex_b.inputs["Mortar Size"].default_value = 0.024
        tex_b.inputs["Mortar Smooth"].default_value = 0.16
        tex_b.inputs["Color1"].default_value = rgba
        tex_b.inputs["Color2"].default_value = (max(0.0, rgba[0] * 0.86), max(0.0, rgba[1] * 0.86), max(0.0, rgba[2] * 0.86), 1.0)
        tex_b.inputs["Mortar"].default_value = (max(0.0, rgba[0] * 0.56), max(0.0, rgba[1] * 0.56), max(0.0, rgba[2] * 0.56), 1.0)
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 14.0
        noise.inputs["Detail"].default_value = 4.0
        mix_c = nt.nodes.new("ShaderNodeMix")
        mix_c.data_type = "RGBA"
        mix_c.blend_type = "MULTIPLY"
        mix_c.inputs["Factor"].default_value = 0.12
        nt.links.new(uv_vec, mp_b.inputs["Vector"])
        nt.links.new(mp_b.outputs["Vector"], tex_b.inputs["Vector"])
        nt.links.new(vec_out, noise.inputs["Vector"])
        nt.links.new(tex_b.outputs["Color"], mix_c.inputs[6])
        nt.links.new(noise.outputs["Color"], mix_c.inputs[7])
        nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.16
        bump.inputs["Distance"].default_value = 0.015
        nt.links.new(tex_b.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    elif surface in ("plaster", "concrete"):
        # Clean matte painted interior plaster or architectural concrete (3D isotropic noise, zero stripes!)
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 18.0 if surface == "concrete" else 12.0
        noise.inputs["Detail"].default_value = 5.0 if surface == "concrete" else 3.5
        nt.links.new(vec_out, noise.inputs["Vector"])

        mix_p = nt.nodes.new("ShaderNodeMix")
        mix_p.data_type = "RGBA"
        mix_p.inputs[6].default_value = rgba
        darken = 0.88 if surface == "concrete" else 0.94
        mix_p.inputs[7].default_value = (max(0.0, rgba[0] * darken), max(0.0, rgba[1] * darken), max(0.0, rgba[2] * darken), 1.0)
        map_pf = nt.nodes.new("ShaderNodeMapRange")
        map_pf.inputs["To Min"].default_value = 0.0
        map_pf.inputs["To Max"].default_value = 0.38 if surface == "concrete" else 0.25
        nt.links.new(noise.outputs["Fac"], map_pf.inputs["Value"])
        nt.links.new(map_pf.outputs["Result"], mix_p.inputs[0])
        nt.links.new(mix_p.outputs[2], bsdf.inputs["Base Color"])

        map_r = nt.nodes.new("ShaderNodeMapRange")
        map_r.inputs["To Min"].default_value = max(0.68, rough - 0.06)
        map_r.inputs["To Max"].default_value = min(0.96, rough + 0.06)
        nt.links.new(noise.outputs["Fac"], map_r.inputs["Value"])
        nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.075 if surface == "concrete" else 0.035
        bump.inputs["Distance"].default_value = 0.010 if surface == "concrete" else 0.008
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    elif surface == "wood":
        uv_vec = tc.outputs["UV"]
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.6, 5.5, 1.0)
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "Y"
        wave.inputs["Scale"].default_value = 3.2
        wave.inputs["Distortion"].default_value = 3.6
        wave.inputs["Detail"].default_value = 3.0
        mix_w = nt.nodes.new("ShaderNodeMix")
        mix_w.data_type = "RGBA"
        mix_w.inputs[6].default_value = rgba
        mix_w.inputs[7].default_value = (max(0.0, rgba[0] * 0.72), max(0.0, rgba[1] * 0.69), max(0.0, rgba[2] * 0.66), 1.0)
        nt.links.new(uv_vec, mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
        nt.links.new(wave.outputs["Fac"], mix_w.inputs[0])
        nt.links.new(mix_w.outputs[2], bsdf.inputs["Base Color"])

        map_r = nt.nodes.new("ShaderNodeMapRange")
        map_r.inputs["To Min"].default_value = max(0.32, rough - 0.08)
        map_r.inputs["To Max"].default_value = min(0.94, rough + 0.06)
        nt.links.new(wave.outputs["Fac"], map_r.inputs["Value"])
        nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.14
        bump.inputs["Distance"].default_value = 0.012
        nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    elif surface == "stone":
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "DISTANCE_TO_EDGE"
        vor.inputs["Scale"].default_value = 3.2
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 16.0
        noise.inputs["Detail"].default_value = 6.0

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.018
        ramp.color_ramp.elements[0].color = (max(0.0, rgba[0] * 0.45), max(0.0, rgba[1] * 0.45), max(0.0, rgba[2] * 0.48), 1.0)
        ramp.color_ramp.elements[1].position = 0.085
        ramp.color_ramp.elements[1].color = rgba

        mix_s = nt.nodes.new("ShaderNodeMix")
        mix_s.data_type = "RGBA"
        mix_s.blend_type = "MULTIPLY"
        mix_s.inputs["Factor"].default_value = 0.14
        nt.links.new(vec_out, vor.inputs["Vector"])
        nt.links.new(vec_out, noise.inputs["Vector"])
        nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], mix_s.inputs[6])
        nt.links.new(noise.outputs["Color"], mix_s.inputs[7])
        nt.links.new(mix_s.outputs[2], bsdf.inputs["Base Color"])

        map_r = nt.nodes.new("ShaderNodeMapRange")
        map_r.inputs["To Min"].default_value = max(0.30, rough - 0.12)
        map_r.inputs["To Max"].default_value = min(0.98, rough + 0.08)
        nt.links.new(noise.outputs["Fac"], map_r.inputs["Value"])
        nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.22
        bump.inputs["Distance"].default_value = 0.02
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    elif surface == "fabric":
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "DIAGONAL"
        wave.inputs["Scale"].default_value = 55.0
        wave.inputs["Distortion"].default_value = 1.2
        mix_f = nt.nodes.new("ShaderNodeMix")
        mix_f.data_type = "RGBA"
        mix_f.inputs[0].default_value = 0.22
        mix_f.inputs[6].default_value = rgba
        mix_f.inputs[7].default_value = (max(0.0, rgba[0] * 0.84), max(0.0, rgba[1] * 0.84), max(0.0, rgba[2] * 0.86), 1.0)
        nt.links.new(vec_out, wave.inputs["Vector"])
        nt.links.new(wave.outputs["Fac"], mix_f.inputs[0])
        nt.links.new(mix_f.outputs[2], bsdf.inputs["Base Color"])

        map_fr = nt.nodes.new("ShaderNodeMapRange")
        map_fr.inputs["To Min"].default_value = 0.72
        map_fr.inputs["To Max"].default_value = 0.88
        nt.links.new(wave.outputs["Fac"], map_fr.inputs["Value"])
        nt.links.new(map_fr.outputs["Result"], bsdf.inputs["Roughness"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.14
        bump.inputs["Distance"].default_value = 0.008
        nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    elif surface == "hair":
        # Sculpted directional hair-strand fibers, controlled glossy roughness (0.38-0.54) & root-to-tip depth
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (28.0, 28.0, 2.2)
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "Z"
        wave.inputs["Scale"].default_value = 18.0
        wave.inputs["Distortion"].default_value = 2.6
        wave.inputs["Detail"].default_value = 4.5

        mix_h = nt.nodes.new("ShaderNodeMix")
        mix_h.data_type = "RGBA"
        mix_h.inputs[6].default_value = (min(1.0, rgba[0] * 1.22 + 0.04), min(1.0, rgba[1] * 1.20 + 0.04), min(1.0, rgba[2] * 1.18 + 0.04), 1.0)
        mix_h.inputs[7].default_value = (max(0.0, rgba[0] * 0.66), max(0.0, rgba[1] * 0.64), max(0.0, rgba[2] * 0.62), 1.0)

        nt.links.new(vec_out, mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
        nt.links.new(wave.outputs["Fac"], mix_h.inputs[0])
        nt.links.new(mix_h.outputs[2], bsdf.inputs["Base Color"])

        map_r = nt.nodes.new("ShaderNodeMapRange")
        map_r.inputs["To Min"].default_value = 0.38
        map_r.inputs["To Max"].default_value = 0.54
        nt.links.new(wave.outputs["Fac"], map_r.inputs["Value"])
        nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.28
        bump.inputs["Distance"].default_value = 0.014
        nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    else:
        # Clean procedural micro-grain (skin stays crisp smooth matte; metal/gloss/plastic get subtle micro-variation)
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 32.0 if surface == "skin" else 24.0
        noise.inputs["Detail"].default_value = 3.0
        nt.links.new(vec_out, noise.inputs["Vector"])

        mix_m = nt.nodes.new("ShaderNodeMix")
        mix_m.data_type = "RGBA"
        mix_m.inputs[6].default_value = rgba
        mix_m.inputs[7].default_value = (max(0.0, rgba[0] * 0.96), max(0.0, rgba[1] * 0.96), max(0.0, rgba[2] * 0.97), 1.0) if surface == "skin" else (max(0.0, rgba[0] * 0.91), max(0.0, rgba[1] * 0.91), max(0.0, rgba[2] * 0.93), 1.0)
        map_f = nt.nodes.new("ShaderNodeMapRange")
        map_f.inputs["To Min"].default_value = 0.0
        map_f.inputs["To Max"].default_value = 0.06 if surface in ("skin", "gloss") else 0.18
        nt.links.new(noise.outputs["Fac"], map_f.inputs["Value"])
        nt.links.new(map_f.outputs["Result"], mix_m.inputs[0])
        nt.links.new(mix_m.outputs[2], bsdf.inputs["Base Color"])

        map_r = nt.nodes.new("ShaderNodeMapRange")
        map_r.inputs["To Min"].default_value = max(0.08, rough - 0.05)
        map_r.inputs["To Max"].default_value = min(0.96, rough + 0.05)
        nt.links.new(noise.outputs["Fac"], map_r.inputs["Value"])
        nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.004 if surface == "skin" else (0.015 if surface == "metal" else 0.025)
        bump.inputs["Distance"].default_value = 0.004
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def make_pbr_mat(
    name: str,
    rgba: tuple[float, float, float, float],
    rough: float = 0.44,
    metallic: float = 0.0,
    emit_strength: float = 0.0,
    specular: float = 0.26,
    surface: str = "auto",
) -> bpy.types.Material:
    """Clean smooth matte/plastic game shader matching Bread Dudes art direction."""
    if name in _MAT_CACHE and _MAT_CACHE[name].name in bpy.data.materials:
        return _MAT_CACHE[name]
    surf_kind = _infer_surface_kind(name, metallic, rough) if surface == "auto" else surface
    if surf_kind == "skin":
        clean_rough = 0.42
    elif surf_kind == "hair":
        clean_rough = 0.44
    elif surf_kind == "metal":
        clean_rough = max(0.28, min(0.45, rough))
    elif surf_kind == "gloss":
        clean_rough = 0.30
    else:
        clean_rough = max(0.35, min(0.55, rough if rough <= 0.65 else 0.46))

    mat = make_game_plastic_mat(
        name=name,
        color=tuple(rgba),
        rough=clean_rough,
        metallic=metallic,
        emit_strength=emit_strength,
        specular=max(0.24, specular),
        vary_by_object=False,
    )
    _MAT_CACHE[name] = mat
    return mat


def make_library_pbr_mat(
    name: str,
    lib_slot: str,
    tint_rgba: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
    repeat: tuple[float, float] = (2.0, 2.0),
    rough_bias: float = 0.0,
    normal_strength: float = 0.65,
    box_map: bool = True,
) -> bpy.types.Material:
    """Build a full CC0 PBR material (Diffuse + AO + Roughness + NormalMap) from assets/library/ with seamless fallback."""
    if name in _MAT_CACHE and _MAT_CACHE[name].name in bpy.data.materials:
        return _MAT_CACHE[name]

    try:
        from asset_sourcer import ensure_pbr_texture_set
        maps = ensure_pbr_texture_set(lib_slot, allow_network=False)
    except Exception:
        maps = {}

    if not maps or not maps.get("diffuse") or not Path(maps["diffuse"]).exists():
        return make_pbr_mat(name, tint_rgba, rough=max(0.35, min(0.92, 0.78 + rough_bias)), surface=lib_slot if lib_slot in ("wood", "fabric", "plaster", "concrete") else "stone")

    mat = bpy.data.materials.new(name=name)
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.16

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (repeat[0], repeat[1], max(1.0, repeat[0]))
    vec_src = tc.outputs["Object"] if box_map else tc.outputs["UV"]
    nt.links.new(vec_src, mp.inputs["Vector"])

    def _add_img(path: Path, cs: str):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = load_image_cached(path, colorspace=cs)
        n.extension = "REPEAT"
        n.projection = "BOX" if box_map else "FLAT"
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        return n

    tex_diff = _add_img(Path(maps["diffuse"]), "sRGB")
    color_out = tex_diff.outputs["Color"]

    if tint_rgba != (1.0, 1.0, 1.0, 1.0):
        mix_t = nt.nodes.new("ShaderNodeMix")
        mix_t.data_type = "RGBA"
        mix_t.blend_type = "MULTIPLY"
        mix_t.inputs["Factor"].default_value = 0.72
        mix_t.inputs[7].default_value = tint_rgba
        nt.links.new(color_out, mix_t.inputs[6])
        color_out = mix_t.outputs[2]

    if maps.get("ao") and Path(maps["ao"]).exists():
        tex_ao = _add_img(Path(maps["ao"]), "Non-Color")
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = 0.45
        nt.links.new(color_out, mix_ao.inputs[6])
        nt.links.new(tex_ao.outputs["Color"], mix_ao.inputs[7])
        color_out = mix_ao.outputs[2]

    nt.links.new(color_out, bsdf.inputs["Base Color"])

    if maps.get("rough") and Path(maps["rough"]).exists():
        tex_r = _add_img(Path(maps["rough"]), "Non-Color")
        add_r = nt.nodes.new("ShaderNodeMath")
        add_r.operation = "ADD"
        add_r.use_clamp = True
        add_r.inputs[1].default_value = rough_bias
        nt.links.new(tex_r.outputs["Color"], add_r.inputs[0])
        nt.links.new(add_r.outputs["Value"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = max(0.32, min(0.95, 0.76 + rough_bias))

    if maps.get("normal") and Path(maps["normal"]).exists():
        tex_n = _add_img(Path(maps["normal"]), "Non-Color")
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    _MAT_CACHE[name] = mat
    return mat


def make_tex_mat(
    name: str,
    tex_path: Path,
    rough: float = 0.82,
    metallic: float = 0.0,
    repeat: tuple[float, float] = (1.0, 1.0),
) -> bpy.types.Material:
    if name in _MAT_CACHE and _MAT_CACHE[name].name in bpy.data.materials:
        return _MAT_CACHE[name]
    mat = bpy.data.materials.new(name=name)
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = max(0.35, min(0.55, rough if rough <= 0.62 else 0.46))
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.24

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (repeat[0], repeat[1], 1.0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_image_cached(tex_path)
    tex.extension = "REPEAT" if (repeat != (1.0, 1.0)) else "EXTEND"

    nt.links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat["bread_dudes_shader"] = True
    _MAT_CACHE[name] = mat
    return mat


def create_uv_box(
    name: str,
    size: tuple[float, float, float],
    offset: tuple[float, float, float],
    mat: bpy.types.Material,
    parent: bpy.types.Object | None = None,
    bevel: float = 0.03,
    atlas_3x2: bool = False,
) -> bpy.types.Object:
    """Create a beveled box with clean Roblox 3x2 net or unit UV mapping."""
    sx, sy, sz = size
    ox, oy, oz = offset
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5

    bm = bmesh.new()
    verts = [
        bm.verts.new((ox - hx, oy - hy, oz - hz)),
        bm.verts.new((ox + hx, oy - hy, oz - hz)),
        bm.verts.new((ox + hx, oy + hy, oz - hz)),
        bm.verts.new((ox - hx, oy + hy, oz - hz)),
        bm.verts.new((ox - hx, oy - hy, oz + hz)),
        bm.verts.new((ox + hx, oy - hy, oz + hz)),
        bm.verts.new((ox + hx, oy + hy, oz + hz)),
        bm.verts.new((ox - hx, oy + hy, oz + hz)),
    ]

    faces_spec = [
        ((0, 1, 5, 4), (0, 1)),  # Front (-Y) -> tile (0, row_top=1 in Blender UV y=[0.5,1.0])
        ((2, 3, 7, 6), (1, 1)),  # Back (+Y)
        ((1, 2, 6, 5), (2, 1)),  # Left (+X)
        ((3, 0, 4, 7), (0, 0)),  # Right (-X)
        ((4, 5, 6, 7), (1, 0)),  # Top (+Z)
        ((3, 2, 1, 0), (2, 0)),  # Bottom (-Z)
    ]

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for idx_tuple, (col, row_bl) in faces_spec:
        f = bm.faces.new([verts[i] for i in idx_tuple])
        if atlas_3x2:
            u0 = col / 3.0 + 0.008
            u1 = (col + 1) / 3.0 - 0.008
            v0 = row_bl / 2.0 + 0.008
            v1 = (row_bl + 1) / 2.0 - 0.008
        else:
            u0, u1, v0, v1 = 0.02, 0.98, 0.02, 0.98
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv

    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel,
            offset_type="OFFSET",
            segments=2,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def _make_torus_bmesh(major_r: float = 0.5, minor_r: float = 0.14, major_seg: int = 24, minor_seg: int = 10) -> bmesh.types.BMesh:
    bm = bmesh.new()
    rings = []
    for i in range(major_seg):
        u = 2.0 * math.pi * (i / float(major_seg))
        cu, su = math.cos(u), math.sin(u)
        ring = []
        for j in range(minor_seg):
            v = 2.0 * math.pi * (j / float(minor_seg))
            r = major_r + minor_r * math.cos(v)
            ring.append(bm.verts.new((r * cu, r * su, minor_r * math.sin(v))))
        rings.append(ring)
    for i in range(major_seg):
        inext = (i + 1) % major_seg
        for j in range(minor_seg):
            jnext = (j + 1) % minor_seg
            bm.faces.new((rings[i][j], rings[inext][j], rings[inext][jnext], rings[i][jnext]))
    return bm


def add_primitive_part(
    name: str,
    kind: str,
    loc: tuple[float, float, float],
    scale: tuple[float, float, float],
    rot: tuple[float, float, float],
    mat: bpy.types.Material,
    parent: bpy.types.Object | None = None,
    bevel: float = 0.0,
    smooth: bool = True,
) -> bpy.types.Object:
    """Fast O(1) pure-bmesh primitive builder (avoids O(N^2) bpy.ops depsgraph stalls)."""
    if kind == "torus":
        bm = _make_torus_bmesh(0.5, 0.14, major_seg=24, minor_seg=10)
    else:
        bm = bmesh.new()
        if kind == "cyl":
            bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.5, radius2=0.5, depth=1.0)
        elif kind == "cone":
            bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.5, radius2=0.04, depth=1.0)
        elif kind == "sphere":
            bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=12, radius=0.5)
        else:
            bmesh.ops.create_cube(bm, size=1.0)
            if bevel > 0.0:
                bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        if smooth:
            f.smooth = True
        for li, loop in enumerate(f.loops):
            loop[uv_layer].uv = ((li % 2) * 0.9 + 0.05, (li // 2) * 0.9 + 0.05)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.scale = scale
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def _create_face_atlas_material(name: str, skin_rgba: tuple[float, float, float, float]) -> tuple[bpy.types.Material, bpy.types.Node]:
    """Opaque alpha-composited 6x4 face_atlas.png shader so vector strokes stay razor-sharp."""
    mat_name = f"{name}_FacePlate2DMat"
    mat = bpy.data.materials.new(name=mat_name)
    if mat.node_tree is None:
        mat.use_nodes = True

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.72
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.12
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.05

    expr_val = nt.nodes.new("ShaderNodeValue")
    expr_val.name = "ExprIndex"
    expr_val.label = "ExprIndex"
    expr_val.outputs[0].default_value = 0.0

    rnd = nt.nodes.new("ShaderNodeMath")
    rnd.operation = "ROUND"
    nt.links.new(expr_val.outputs[0], rnd.inputs[0])

    col = nt.nodes.new("ShaderNodeMath")
    col.operation = "MODULO"
    col.inputs[1].default_value = 6.0
    nt.links.new(rnd.outputs[0], col.inputs[0])

    add_eps = nt.nodes.new("ShaderNodeMath")
    add_eps.operation = "ADD"
    add_eps.inputs[1].default_value = 0.05
    nt.links.new(rnd.outputs[0], add_eps.inputs[0])

    div_r = nt.nodes.new("ShaderNodeMath")
    div_r.operation = "DIVIDE"
    div_r.inputs[1].default_value = 6.0
    nt.links.new(add_eps.outputs[0], div_r.inputs[0])

    row = nt.nodes.new("ShaderNodeMath")
    row.operation = "FLOOR"
    nt.links.new(div_r.outputs[0], row.inputs[0])

    row_inv = nt.nodes.new("ShaderNodeMath")
    row_inv.operation = "SUBTRACT"
    row_inv.inputs[0].default_value = 3.0
    nt.links.new(row.outputs[0], row_inv.inputs[1])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

    u_add = nt.nodes.new("ShaderNodeMath")
    u_add.operation = "ADD"
    nt.links.new(sep.outputs["X"], u_add.inputs[0])
    nt.links.new(col.outputs[0], u_add.inputs[1])

    u_mul = nt.nodes.new("ShaderNodeMath")
    u_mul.operation = "MULTIPLY"
    u_mul.inputs[1].default_value = 1.0 / 6.0
    nt.links.new(u_add.outputs[0], u_mul.inputs[0])

    v_add = nt.nodes.new("ShaderNodeMath")
    v_add.operation = "ADD"
    nt.links.new(sep.outputs["Y"], v_add.inputs[0])
    nt.links.new(row_inv.outputs[0], v_add.inputs[1])

    v_mul = nt.nodes.new("ShaderNodeMath")
    v_mul.operation = "MULTIPLY"
    v_mul.inputs[1].default_value = 0.25
    nt.links.new(v_add.outputs[0], v_mul.inputs[0])

    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(u_mul.outputs[0], comb.inputs["X"])
    nt.links.new(v_mul.outputs[0], comb.inputs["Y"])

    tex = nt.nodes.new("ShaderNodeTexImage")
    img = load_image_cached(FACES_DIR / "face_atlas.png")
    try:
        img.alpha_mode = "STRAIGHT"
    except Exception:
        pass
    tex.image = img
    tex.extension = "CLIP"
    tex.interpolation = "Linear"

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs[6].default_value = skin_rgba

    nt.links.new(comb.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Alpha"], mix_col.inputs[0])
    nt.links.new(tex.outputs["Color"], mix_col.inputs[7])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, expr_val


def create_roblox_cylindrical_head(
    name: str,
    skin_rgba: tuple[float, float, float, float],
    parent: bpy.types.Object,
    face_atlas_meta: dict | None = None,
    radius: float = 0.335,
    height: float = 0.58,
) -> tuple[bpy.types.Object, dict]:
    """Build stylized blocky-cuboid head with smooth beveled edges + flush UV-locked 2D face plate."""
    del face_atlas_meta
    w_x = radius * 2.0        # 0.67
    d_y = radius * 1.94       # 0.65
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(w_x, d_y, height), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, height * 0.5), verts=bm.verts)
    bmesh.ops.bevel(
        bm,
        geom=list(bm.edges),
        offset=0.068,
        offset_type="OFFSET",
        segments=3,
        profile=0.5,
        affect="EDGES",
        clamp_overlap=True,
    )
    for f in bm.faces:
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    head_mesh = bpy.data.meshes.new(f"{name}_HeadMesh")
    bm.to_mesh(head_mesh)
    bm.free()

    head_obj = bpy.data.objects.new(f"{name}_HeadMesh", head_mesh)
    bpy.context.collection.objects.link(head_obj)
    head_obj.parent = parent
    m_skin = make_pbr_mat(f"{name}_Skin", skin_rgba, rough=0.42, specular=0.24, surface="skin")
    head_obj.data.materials.append(m_skin)

    # Flush UV-locked 2D cartoon face plate seated cleanly on the flat front (-Y) cuboid surface
    plate_bm = bmesh.new()
    uv_layer = plate_bm.loops.layers.uv.new("UVMap")
    px_half = 0.264
    pz_bot, pz_top = 0.105, height - 0.088  # [0.105, 0.492] clear of both gaiter and brow bangs
    py_front = -(d_y * 0.5) - 0.0045
    v0 = plate_bm.verts.new((-px_half, py_front, pz_bot))
    v1 = plate_bm.verts.new((px_half, py_front, pz_bot))
    v2 = plate_bm.verts.new((px_half, py_front, pz_top))
    v3 = plate_bm.verts.new((-px_half, py_front, pz_top))
    f = plate_bm.faces.new((v0, v1, v2, v3))
    f.smooth = False
    for loop, uv in zip(f.loops, ((0.02, 0.02), (0.98, 0.02), (0.98, 0.98), (0.02, 0.98))):
        loop[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(plate_bm, faces=plate_bm.faces)
    plate_mesh = bpy.data.meshes.new(f"{name}_FacePlateMesh")
    plate_bm.to_mesh(plate_mesh)
    plate_bm.free()

    face_mat, expr_val = _create_face_atlas_material(name, skin_rgba)
    face_mat["bread_dudes_shader"] = True
    face_obj = bpy.data.objects.new(f"{name}_FacePlate", plate_mesh)
    bpy.context.collection.objects.link(face_obj)
    face_obj.parent = head_obj
    face_obj.location = (0.0, 0.0, 0.0)
    face_obj.rotation_euler = (0.0, 0.0, 0.0)
    face_obj.scale = (1.0, 1.0, 1.0)
    face_obj.lock_location = (True, True, True)
    face_obj.lock_rotation = (True, True, True)
    face_obj.lock_scale = (True, True, True)
    face_obj.visible_shadow = False
    face_obj.data.materials.append(face_mat)

    face_rig = {
        "face_plate_2d": True,
        "root": face_obj,
        "plate": face_obj,
        "mat": face_mat,
        "expr_node": expr_val,
    }
    return head_obj, face_rig


create_stylized_cuboid_head = create_roblox_cylindrical_head


def _add_spiky_hair(
    name: str,
    head: bpy.types.Object,
    mat_primary: bpy.types.Material,
    mat_secondary: bpy.types.Material | None = None,
    cover_forehead: bool = True,
):
    """Faceted blocky 3D spiky hair with angular beveled slabs + flat-shaded tufts (Bread Dudes style)."""
    add_primitive_part(
        f"{name}_HairCap",
        "cube",
        loc=(0.0, 0.02, 0.545),
        scale=(0.74, 0.72, 0.22),
        rot=(math.radians(-4), 0, 0),
        mat=mat_primary,
        parent=head,
        bevel=0.032,
        smooth=False,
    )
    add_primitive_part(
        f"{name}_HairNape",
        "cube",
        loc=(0.0, 0.27, 0.34),
        scale=(0.74, 0.22, 0.42),
        rot=(0, 0, 0),
        mat=mat_primary,
        parent=head,
        bevel=0.032,
        smooth=False,
    )

    spikes = [
        ((-0.18, 0.04, 0.69), (0.20, 0.20, 0.24), (-16, 20, 10), False),
        ((0.02, 0.05, 0.72), (0.22, 0.22, 0.28), (-18, -6, -5), True),
        ((0.20, 0.04, 0.68), (0.19, 0.20, 0.24), (-14, -22, -12), False),
        ((-0.26, 0.14, 0.62), (0.18, 0.18, 0.24), (16, 30, 22), False),
        ((0.26, 0.14, 0.62), (0.18, 0.18, 0.24), (16, -30, -22), True),
        ((-0.15, 0.31, 0.52), (0.19, 0.19, 0.25), (48, 16, 0), False),
        ((0.0, 0.33, 0.54), (0.21, 0.20, 0.26), (50, 0, 0), False),
        ((0.16, 0.31, 0.52), (0.19, 0.19, 0.25), (48, -16, 0), True),
        # Crisp blocky sideburns hugging cuboid head temples cleanly
        ((-0.34, 0.02, 0.40), (0.10, 0.24, 0.26), (0.08, 0.0, 0.0), False),
        ((0.34, 0.02, 0.40), (0.10, 0.24, 0.26), (0.08, 0.0, 0.0), False),
    ]
    if cover_forehead:
        spikes.extend([
            ((-0.22, -0.29, 0.578), (0.14, 0.11, 0.16), (-124, 12, 6), False),
            ((-0.09, -0.31, 0.576), (0.14, 0.11, 0.16), (-126, 4, 2), False),
            ((0.04, -0.31, 0.574), (0.15, 0.11, 0.17), (-128, -6, -4), True),
            ((0.18, -0.29, 0.578), (0.14, 0.11, 0.16), (-124, -14, -8), False),
        ])

    for i, (loc, sc, rdeg, use_sec) in enumerate(spikes):
        m = mat_secondary if (use_sec and mat_secondary is not None) else mat_primary
        is_side = (i in (8, 9))
        if is_side:
            add_primitive_part(f"{name}_SideLock_{i}", "cube", loc=loc, scale=sc, rot=rdeg, mat=m, parent=head, bevel=0.018, smooth=False)
        else:
            add_primitive_part(
                f"{name}_Spike_{i}",
                "cube",
                loc=loc,
                scale=(sc[0] * 0.78, sc[1] * 0.78, sc[2] * 0.85),
                rot=tuple(math.radians(a) for a in rdeg),
                mat=m,
                parent=head,
                bevel=0.02,
                smooth=False,
            )


def _add_crown_strand_ridges(
    name: str,
    head: bpy.types.Object,
    m_hair: bpy.types.Material,
    count: int = 5,
    z_top: float = 0.67,
    length_y: float = 0.62,
):
    """Add faceted blocky crown ridges on top of blocky hair cap."""
    for si in range(count):
        t = (si / max(1, count - 1)) - 0.5
        rx = t * 0.42
        rz = (z_top - 0.08) - abs(t) * 0.05
        add_primitive_part(
            f"{name}_CrownRidge_{si}",
            "cube",
            (rx, 0.02, rz),
            (0.13, length_y * 0.88, 0.085),
            (-0.08, 0.0, t * 0.14),
            m_hair,
            head,
            bevel=0.018,
            smooth=False,
        )


def _add_human_hair(name: str, head: bpy.types.Object, hair_style: str, hair_rgba: tuple[float, float, float, float]):
    m_hair = make_pbr_mat(f"{name}_Hair", hair_rgba, rough=0.44, specular=0.24, surface="hair")

    if hair_style == "two_tone_messy":
        m_brown = make_pbr_mat(f"{name}_HairBrownTip", (0.14, 0.09, 0.07, 1.0), rough=0.44, specular=0.24, surface="hair")
        _add_spiky_hair(name, head, m_hair, mat_secondary=m_brown, cover_forehead=True)
        _add_crown_strand_ridges(name, head, m_hair, count=5, z_top=0.68, length_y=0.58)

    elif hair_style == "pigtails":
        add_primitive_part(f"{name}_PigCap", "cube", (0, 0.02, 0.545), (0.74, 0.72, 0.22), (0, 0, 0), m_hair, head, bevel=0.032, smooth=False)
        add_primitive_part(f"{name}_PigBack", "cube", (0, 0.27, 0.34), (0.74, 0.22, 0.42), (0, 0, 0), m_hair, head, bevel=0.032, smooth=False)
        _add_crown_strand_ridges(name, head, m_hair, count=5, z_top=0.67, length_y=0.58)
        for bx in (-0.17, -0.05, 0.06, 0.18):
            add_primitive_part(f"{name}_PigBang_{bx:.2f}", "cube", (bx, -0.31, 0.545), (0.13, 0.11, 0.14), (-0.42, 0, 0), m_hair, head, bevel=0.018, smooth=False)
        m_bow = make_pbr_mat(f"{name}_RibbonBow", (1.0, 0.10, 0.35, 1.0), rough=0.42, specular=0.26, surface="plastic")
        for sx in (-1.0, 1.0):
            add_primitive_part(f"{name}_PigTie_{sx:.0f}", "cube", (sx * 0.38, 0.02, 0.48), (0.12, 0.12, 0.12), (0, 0, 0), m_bow, head, bevel=0.02, smooth=False)
            add_primitive_part(f"{name}_PigTail_{sx:.0f}", "cube", (sx * 0.44, 0.04, 0.26), (0.18, 0.18, 0.42), (0.08, sx * 0.20, 0), m_hair, head, bevel=0.028, smooth=False)

    elif hair_style == "spiky":
        _add_spiky_hair(name, head, m_hair, cover_forehead=True)
        _add_crown_strand_ridges(name, head, m_hair, count=5, z_top=0.68, length_y=0.58)

    elif hair_style == "brown_bob":
        add_primitive_part(f"{name}_BobTop", "cube", (0, 0.02, 0.545), (0.74, 0.72, 0.22), (0, 0, 0), m_hair, head, bevel=0.032, smooth=False)
        add_primitive_part(f"{name}_BobBack", "cube", (0, 0.27, 0.30), (0.75, 0.24, 0.48), (0, 0, 0), m_hair, head, bevel=0.035, smooth=False)
        _add_crown_strand_ridges(name, head, m_hair, count=5, z_top=0.67, length_y=0.60)
        for sgn, sname in ((-1.0, "R"), (1.0, "L")):
            add_primitive_part(f"{name}_BobSide_{sname}", "cube", (sgn * 0.345, -0.01, 0.29), (0.11, 0.36, 0.46), (0.04, sgn * 0.04, 0), m_hair, head, bevel=0.02, smooth=False)
        for fi, fx in enumerate((-0.20, -0.07, 0.07, 0.20)):
            add_primitive_part(f"{name}_BobBang_{fi}", "cube", (fx, -0.31, 0.545), (0.14, 0.11, 0.15), (-0.36, 0, fx * 0.4), m_hair, head, bevel=0.018, smooth=False)

    elif hair_style == "bun":
        add_primitive_part(f"{name}_BunCap", "cube", (0, 0.02, 0.545), (0.74, 0.72, 0.22), (0, 0, 0), m_hair, head, bevel=0.032, smooth=False)
        add_primitive_part(f"{name}_BunBack", "cube", (0, 0.27, 0.35), (0.74, 0.22, 0.40), (0, 0, 0), m_hair, head, bevel=0.032, smooth=False)
        add_primitive_part(f"{name}_TopBun", "cube", (0, 0.12, 0.75), (0.34, 0.34, 0.26), (0, 0, 0), m_hair, head, bevel=0.045, smooth=False)
        _add_crown_strand_ridges(name, head, m_hair, count=5, z_top=0.67, length_y=0.58)
        for fi, fx in enumerate((-0.19, -0.06, 0.06, 0.19)):
            add_primitive_part(f"{name}_BunBang_{fi}", "cube", (fx, -0.31, 0.545), (0.13, 0.11, 0.15), (-0.36, 0, fx * 0.4), m_hair, head, bevel=0.018, smooth=False)
        m_band = make_pbr_mat("BunRibbon", (0.04, 0.46, 0.85, 1.0), rough=0.42, surface="plastic")
        add_primitive_part(f"{name}_BunBand", "cube", (0, 0.12, 0.64), (0.38, 0.38, 0.07), (0, 0, 0), m_band, head, bevel=0.02, smooth=False)

    elif hair_style == "mom_rollers":
        add_primitive_part(f"{name}_MomCap", "cube", (0, 0.02, 0.545), (0.75, 0.73, 0.22), (0, 0, 0), m_hair, head, bevel=0.032, smooth=False)
        add_primitive_part(f"{name}_MomBack", "cube", (0, 0.27, 0.29), (0.75, 0.24, 0.48), (0, 0, 0), m_hair, head, bevel=0.035, smooth=False)
        _add_crown_strand_ridges(name, head, m_hair, count=5, z_top=0.67, length_y=0.60)
        for sgn, sname in ((-1.0, "R"), (1.0, "L")):
            for wi, wz in enumerate((0.40, 0.24)):
                add_primitive_part(f"{name}_MomWave_{sname}_{wi}", "cube", (sgn * 0.35, -0.01, wz), (0.11, 0.36, 0.15), (0.08, sgn * 0.05, 0), m_hair, head, bevel=0.022, smooth=False)
        for bi, (bx, bz) in enumerate([(-0.19, 0.545), (-0.06, 0.555), (0.06, 0.555), (0.19, 0.545)]):
            add_primitive_part(f"{name}_MomFringe_{bi}", "cube", (bx, -0.31, bz), (0.13, 0.11, 0.15), (-0.34, 0, bx * 0.4), m_hair, head, bevel=0.018, smooth=False)
        m_clip_coral = make_pbr_mat("MomHairClip", (1.0, 0.10, 0.09, 1.0), rough=0.42, surface="plastic")
        add_primitive_part(f"{name}_MomBandHeadband", "cube", (0, 0.01, 0.62), (0.77, 0.14, 0.08), (math.radians(-12), 0, 0), m_clip_coral, head, bevel=0.02, smooth=False)

    elif hair_style == "bacon_swept":
        add_primitive_part(f"{name}_BaconCap", "cube", (0, 0.02, 0.545), (0.74, 0.72, 0.22), (0, 0, 0), m_hair, head, bevel=0.032, smooth=False)
        _add_crown_strand_ridges(name, head, m_hair, count=5, z_top=0.67, length_y=0.60)
        for bi, (bx, by, bz, bang) in enumerate([
            (-0.34, 0.02, 0.39, (0.12, 0.10, 0.08)),
            (0.34, 0.02, 0.39, (0.12, -0.10, -0.08)),
            (-0.16, -0.31, 0.548, (-0.38, 0.14, 0.18)),
            (0.02, -0.32, 0.552, (-0.40, 0.0, 0.0)),
            (0.18, -0.30, 0.548, (-0.38, -0.14, -0.18)),
            (0.0, 0.28, 0.34, (0.16, 0, 0)),
        ]):
            add_primitive_part(f"{name}_BaconLock_{bi}", "cube", (bx, by, bz), (0.16, 0.16, 0.24), bang, m_hair, head, bevel=0.025, smooth=False)

    elif hair_style == "sun_hat":
        _add_human_hair(name, head, "brown_bob", hair_rgba)
        m_straw = make_pbr_mat("StrawHat", (0.98, 0.78, 0.28, 1.0), rough=0.48, specular=0.22, surface="plastic")
        m_ribbon = make_pbr_mat("HatRibbon", (1.0, 0.10, 0.09, 1.0), rough=0.45, specular=0.24, surface="plastic")
        add_primitive_part(f"{name}_SunBrim", "cube", (0, 0, 0.58), (1.28, 1.28, 0.055), (0, 0, 0), m_straw, head, bevel=0.02, smooth=False)
        add_primitive_part(f"{name}_SunBand", "cube", (0, 0, 0.63), (0.76, 0.76, 0.08), (0, 0, 0), m_ribbon, head, bevel=0.02, smooth=False)
        add_primitive_part(f"{name}_SunCrown", "cube", (0, 0, 0.73), (0.72, 0.72, 0.18), (0, 0, 0), m_straw, head, bevel=0.03, smooth=False)

    elif hair_style == "cap_hair":
        _add_spiky_hair(name, head, m_hair, cover_forehead=False)
        m_cap = make_pbr_mat(f"{name}_Cap", (0.02, 0.13, 0.82, 1.0), rough=0.44, specular=0.24, surface="plastic")
        add_primitive_part(f"{name}_CapDome", "cube", (0, 0.01, 0.58), (0.76, 0.76, 0.26), (0, 0, 0), m_cap, head, bevel=0.04, smooth=False)
        add_primitive_part(f"{name}_CapVisor", "cube", (0, -0.42, 0.52), (0.58, 0.34, 0.05), (0.10, 0, 0), m_cap, head, bevel=0.02, smooth=False)

    else:  # slick_part / pompadour
        add_primitive_part(f"{name}_SlickTop", "cube", (0, 0.02, 0.545), (0.74, 0.72, 0.22), (0, 0, 0), m_hair, head, bevel=0.032, smooth=False)
        _add_crown_strand_ridges(name, head, m_hair, count=5, z_top=0.67, length_y=0.60)
        for swi, (sx, sz, srot) in enumerate([(-0.15, 0.56, 0.12), (0.02, 0.59, 0.0), (0.17, 0.55, -0.14)]):
            add_primitive_part(f"{name}_SlickLock_{swi}", "cube", (sx, -0.22, sz), (0.20, 0.24, 0.14), (-0.16, 0, srot), m_hair, head, bevel=0.025, smooth=False)
        add_primitive_part(f"{name}_SlickBack", "cube", (0, 0.27, 0.34), (0.74, 0.22, 0.42), (0, 0, 0), m_hair, head, bevel=0.032, smooth=False)


def _assemble_rig_skeleton(name: str, scale: float = 1.0):
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.scale = (scale, scale, scale)

    pelvis = bpy.data.objects.new(f"{name}_Pelvis", None)
    bpy.context.collection.objects.link(pelvis)
    pelvis.parent = root
    pelvis.location = (0, 0, 0.88)

    leg_l = bpy.data.objects.new(f"{name}_LegL", None)
    bpy.context.collection.objects.link(leg_l)
    leg_l.parent = pelvis
    leg_l.location = (0.215, 0, 0.0)

    leg_r = bpy.data.objects.new(f"{name}_LegR", None)
    bpy.context.collection.objects.link(leg_r)
    leg_r.parent = pelvis
    leg_r.location = (-0.215, 0, 0.0)

    torso = bpy.data.objects.new(f"{name}_Torso", None)
    bpy.context.collection.objects.link(torso)
    torso.parent = pelvis
    torso.location = (0, 0, 0.0)

    arm_l = bpy.data.objects.new(f"{name}_ArmL", None)
    bpy.context.collection.objects.link(arm_l)
    arm_l.parent = torso
    arm_l.location = (0.635, 0, 0.80)

    arm_r = bpy.data.objects.new(f"{name}_ArmR", None)
    bpy.context.collection.objects.link(arm_r)
    arm_r.parent = torso
    arm_r.location = (-0.635, 0, 0.80)

    head = bpy.data.objects.new(f"{name}_Head", None)
    bpy.context.collection.objects.link(head)
    head.parent = torso
    head.location = (0, 0, 0.90)

    return root, pelvis, torso, head, arm_l, arm_r, leg_l, leg_r


def build_greyish_wolf(name: str = "GreyishWolf", scale: float = 1.0) -> dict:
    """Build the recurring Greyish-wolf Roblox protagonist with 3D articulated facial rig."""
    skin_rgba = (0.85, 0.54, 0.38, 1.0)
    root, pelvis, torso, head, arm_l, arm_r, leg_l, leg_r = _assemble_rig_skeleton(name, scale)

    m_torso = make_tex_mat(f"{name}_JacketTorso", TEX_DIR / "gw_torso.png", rough=0.82)
    m_arm_l = make_tex_mat(f"{name}_JacketArmL", TEX_DIR / "gw_arm_left.png", rough=0.82)
    m_arm_r = make_tex_mat(f"{name}_JacketArmR", TEX_DIR / "gw_arm_right.png", rough=0.82)
    m_leg = make_tex_mat(f"{name}_PlaidShortsLegs", TEX_DIR / "gw_leg.png", rough=0.84)

    create_uv_box(f"{name}_TorsoMesh", (0.84, 0.44, 0.88), (0, 0, 0.44), m_torso, torso, bevel=0.036, atlas_3x2=True)
    create_uv_box(f"{name}_ArmLMesh", (0.38, 0.40, 0.86), (0, 0, -0.37), m_arm_l, arm_l, bevel=0.036, atlas_3x2=True)
    create_uv_box(f"{name}_ArmRMesh", (0.38, 0.40, 0.86), (0, 0, -0.37), m_arm_r, arm_r, bevel=0.036, atlas_3x2=True)
    create_uv_box(f"{name}_LegLMesh", (0.39, 0.41, 0.88), (0, 0, -0.44), m_leg, leg_l, bevel=0.032, atlas_3x2=False)
    create_uv_box(f"{name}_LegRMesh", (0.39, 0.41, 0.88), (0, 0, -0.44), m_leg, leg_r, bevel=0.032, atlas_3x2=False)

    _, face_rig = create_roblox_cylindrical_head(name, skin_rgba, head)

    # 1) Thick black ribbed neck gaiter/scarf wrapped snugly around lower cuboid chin/neck (kept cleanly below mouth)
    m_gaiter = make_pbr_mat(f"{name}_Gaiter", (0.055, 0.058, 0.072, 1.0), rough=0.48, specular=0.22, surface="fabric")
    add_primitive_part(f"{name}_GaiterBase", "cube", (0, 0, 0.030), (0.74, 0.72, 0.13), (0, 0, 0), m_gaiter, head, bevel=0.14, smooth=False)
    for ri, rz in enumerate([-0.010, 0.024, 0.058, 0.090]):
        add_primitive_part(f"{name}_GaiterRib_{ri}", "cube", (0, 0, rz), (0.755, 0.735, 0.026), (0, 0, 0), m_gaiter, head, bevel=0.14, smooth=False)

    # 2) Messy layered jet-black faceted spiky hair cleanly above brows
    m_jet_hair = make_pbr_mat(f"{name}_JetHair", (0.035, 0.038, 0.048, 1.0), rough=0.44, specular=0.24, surface="hair")
    _add_spiky_hair(name, head, m_jet_hair, cover_forehead=True)
    _add_crown_strand_ridges(name, head, m_jet_hair, count=5, z_top=0.66, length_y=0.58)

    # 3) Silver-rimmed aviator/ski goggles resting snugly on top of front hair
    m_silver = make_pbr_mat(f"{name}_SilverMetal", (0.64, 0.67, 0.72, 1.0), rough=0.45, metallic=0.35, specular=0.25, surface="metal")
    m_lens = make_pbr_mat(f"{name}_GoggleLens", (0.05, 0.06, 0.09, 1.0), rough=0.28, metallic=0.0, specular=0.28, surface="gloss")
    m_strap = make_pbr_mat(f"{name}_GoggleStrap", (0.05, 0.05, 0.07, 1.0), rough=0.86, specular=0.10, surface="fabric")

    goggles = bpy.data.objects.new(f"{name}_Goggles", None)
    bpy.context.collection.objects.link(goggles)
    goggles.parent = head
    goggles.location = (0, -0.04, 0.56)
    goggles.rotation_euler = (math.radians(8), 0, 0)

    add_primitive_part(f"{name}_GoggleStrap", "cyl", (0, 0.04, 0.0), (0.70, 0.70, 0.06), (0, 0, 0), m_strap, goggles, bevel=0.01)
    for side, gx in [("L", 0.145), ("R", -0.145)]:
        add_primitive_part(f"{name}_GogFrame_{side}", "cube", (gx, -0.32, 0.0), (0.24, 0.08, 0.145), (0, 0, math.radians(-14 if gx > 0 else 14)), m_silver, goggles, bevel=0.032)
        add_primitive_part(f"{name}_GogLens_{side}", "cube", (gx, -0.345, 0.0), (0.195, 0.055, 0.105), (0, 0, math.radians(-14 if gx > 0 else 14)), m_lens, goggles, bevel=0.022)
    add_primitive_part(f"{name}_GogBridge", "cube", (0, -0.34, 0.01), (0.12, 0.065, 0.05), (0, 0, 0), m_silver, goggles, bevel=0.015)

    # 4) Silver-and-black over-ear headphones on sides of head
    hp = bpy.data.objects.new(f"{name}_Headphones", None)
    bpy.context.collection.objects.link(hp)
    hp.parent = head
    hp.location = (0, 0.02, 0.35)

    for bi in range(15):
        t = (bi / 14.0) * math.pi
        bx = math.cos(t) * 0.39
        bz = math.sin(t) * 0.39 + 0.02
        add_primitive_part(
            f"{name}_HPBand_{bi}",
            "cube",
            loc=(bx, 0, bz),
            scale=(0.065, 0.10, 0.11),
            rot=(0, t - math.pi * 0.5, 0),
            mat=m_strap if (2 <= bi <= 12) else m_silver,
            parent=hp,
            bevel=0.014,
        )
    for side, hx in [("L", 0.38), ("R", -0.38)]:
        s_sign = 1.0 if hx > 0 else -1.0
        add_primitive_part(f"{name}_HPCushion_{side}", "cyl", (hx, 0, 0.0), (0.26, 0.26, 0.09), (0, math.pi * 0.5, 0), m_strap, hp, bevel=0.02)
        add_primitive_part(f"{name}_HPCup_{side}", "cyl", (hx + 0.055 * s_sign, 0, 0.0), (0.24, 0.24, 0.08), (0, math.pi * 0.5, 0), m_silver, hp, bevel=0.02)
        add_primitive_part(f"{name}_HPCap_{side}", "cyl", (hx + 0.09 * s_sign, 0, 0.0), (0.15, 0.15, 0.03), (0, math.pi * 0.5, 0), m_strap, hp, bevel=0.01)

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
    }


HUMAN_PRESETS = {
    "mom": {
        "torso": "bathrobe_pink.png",
        "arm": "bathrobe_pink_sleeve.png",
        "leg": "plaid_grey.png",
        "hair_style": "mom_rollers",
        "hair_rgba": (0.42, 0.22, 0.12, 1.0),
        "skin_rgba": (0.86, 0.55, 0.40, 1.0),
        "hat": None,
        "glasses": False,
        "scale": 0.98,
    },
    "dad": {
        "torso": "flannel_red.png",
        "arm": "flannel_red.png",
        "leg": "pants_denim.png",
        "hair_style": "slick_part",
        "hair_rgba": (0.18, 0.13, 0.10, 1.0),
        "skin_rgba": (0.82, 0.50, 0.35, 1.0),
        "hat": None,
        "glasses": True,
        "scale": 1.04,
    },
    "best_friend_boy": {
        "torso": "hoodie_coral.png",
        "arm": "hoodie_coral_sleeve.png",
        "leg": "pants_cargo.png",
        "hair_style": "two_tone_messy",
        "hair_rgba": (0.08, 0.08, 0.10, 1.0),
        "skin_rgba": (0.86, 0.55, 0.39, 1.0),
        "hat": None,
        "glasses": False,
        "scale": 0.99,
    },
    "best_friend_girl": {
        "torso": "hoodie_yellow.png",
        "arm": "hoodie_yellow_sleeve.png",
        "leg": "pants_denim.png",
        "hair_style": "brown_bob",
        "hair_rgba": (0.34, 0.18, 0.09, 1.0),
        "skin_rgba": (0.84, 0.52, 0.37, 1.0),
        "hat": None,
        "glasses": False,
        "scale": 0.96,
    },
    "teacher": {
        "torso": "hoodie_emerald.png",
        "arm": "hoodie_emerald_sleeve.png",
        "leg": "pants_dark.png",
        "hair_style": "bun",
        "hair_rgba": (0.28, 0.16, 0.10, 1.0),
        "skin_rgba": (0.82, 0.51, 0.36, 1.0),
        "hat": None,
        "glasses": True,
        "scale": 1.02,
    },
    "mayor": {
        "torso": "suit_black.png",
        "arm": "suit_sleeve.png",
        "leg": "pants_dark.png",
        "hair_style": "slick_part",
        "hair_rgba": (0.26, 0.26, 0.30, 1.0),
        "skin_rgba": (0.85, 0.54, 0.38, 1.0),
        "hat": "tophat",
        "glasses": False,
        "scale": 1.06,
        "torso_atlas_3x2": True,
    },
    "neighbor": {
        "torso": "hoodie_orange.png",
        "arm": "hoodie_orange_sleeve.png",
        "leg": "pants_cargo.png",
        "hair_style": "sun_hat",
        "hair_rgba": (0.50, 0.28, 0.14, 1.0),
        "skin_rgba": (0.78, 0.46, 0.31, 1.0),
        "hat": None,
        "glasses": False,
        "scale": 1.0,
    },
    "shopkeeper": {
        "torso": "hoodie_cobalt.png",
        "arm": "hoodie_cobalt_sleeve.png",
        "leg": "pants_cargo.png",
        "hair_style": "cap_hair",
        "hair_rgba": (0.16, 0.12, 0.10, 1.0),
        "skin_rgba": (0.72, 0.42, 0.28, 1.0),
        "hat": None,
        "glasses": False,
        "scale": 1.01,
    },
    "townsperson": {
        "torso": "tee_blue.png",
        "arm": "tee_blue.png",
        "leg": "pants_denim.png",
        "hair_style": "bacon_swept",
        "hair_rgba": (0.26, 0.16, 0.10, 1.0),
        "skin_rgba": (0.84, 0.53, 0.38, 1.0),
        "hat": None,
        "glasses": False,
        "scale": 1.0,
    },
    "lawyer": {
        "torso": "lawyer_suit.png",
        "arm": "lawyer_sleeve.png",
        "leg": "pants_dark.png",
        "hair_style": "slick_part",
        "hair_rgba": (0.14, 0.10, 0.08, 1.0),
        "skin_rgba": (0.85, 0.55, 0.40, 1.0),
        "hat": None,
        "glasses": True,
        "scale": 1.02,
        "torso_atlas_3x2": True,
    },
    "classmate_a": {
        "torso": "hoodie_navy.png",
        "arm": "hoodie_navy_sleeve.png",
        "leg": "pants_cargo.png",
        "hair_style": "spiky",
        "hair_rgba": (0.22, 0.13, 0.08, 1.0),
        "skin_rgba": (0.84, 0.53, 0.37, 1.0),
        "hat": None,
        "glasses": False,
        "scale": 0.94,
    },
    "classmate_b": {
        "torso": "hoodie_emerald.png",
        "arm": "hoodie_emerald_sleeve.png",
        "leg": "pants_denim.png",
        "hair_style": "pigtails",
        "hair_rgba": (0.14, 0.09, 0.07, 1.0),
        "skin_rgba": (0.78, 0.48, 0.33, 1.0),
        "hat": None,
        "glasses": False,
        "scale": 0.93,
    },
}


def build_human_npc(name: str, preset: str = "townsperson", overrides: dict | None = None) -> dict:
    """Strictly human Roblox R6/R15 townsperson builder with 3D articulated facial rig."""
    cfg = dict(HUMAN_PRESETS.get(preset, HUMAN_PRESETS["townsperson"]))
    if overrides:
        cfg.update(overrides)

    skin_rgba = tuple(cfg["skin_rgba"])
    root, pelvis, torso, head, arm_l, arm_r, leg_l, leg_r = _assemble_rig_skeleton(name, cfg.get("scale", 1.0))

    m_skin = make_pbr_mat(f"{name}_Skin", skin_rgba, rough=0.78, specular=0.14, surface="skin")
    m_torso = make_tex_mat(f"{name}_TorsoMat", TEX_DIR / cfg["torso"], rough=0.82)
    m_leg = make_tex_mat(f"{name}_LegMat", TEX_DIR / cfg["leg"], rough=0.84)
    m_arm = m_skin if cfg["arm"] == "skin" else make_tex_mat(f"{name}_ArmMat", TEX_DIR / cfg["arm"], rough=0.82)

    create_uv_box(
        f"{name}_TorsoMesh",
        (0.84, 0.44, 0.88),
        (0, 0, 0.44),
        m_torso,
        torso,
        bevel=0.036,
        atlas_3x2=bool(cfg.get("torso_atlas_3x2", False)),
    )
    for side, arm_parent in [("L", arm_l), ("R", arm_r)]:
        if cfg["arm"] == "skin":
            create_uv_box(f"{name}_Sleeve{side}", (0.39, 0.41, 0.32), (0, 0, -0.10), m_torso, arm_parent, bevel=0.032)
            create_uv_box(f"{name}_Arm{side}Mesh", (0.37, 0.39, 0.58), (0, 0, -0.52), m_skin, arm_parent, bevel=0.034)
        else:
            create_uv_box(f"{name}_Arm{side}Mesh", (0.38, 0.40, 0.72), (0, 0, -0.30), m_arm, arm_parent, bevel=0.035)
            create_uv_box(f"{name}_Hand{side}", (0.34, 0.34, 0.16), (0, 0, -0.73), m_skin, arm_parent, bevel=0.03)

    create_uv_box(f"{name}_LegLMesh", (0.39, 0.41, 0.88), (0, 0, -0.44), m_leg, leg_l, bevel=0.032)
    create_uv_box(f"{name}_LegRMesh", (0.39, 0.41, 0.88), (0, 0, -0.44), m_leg, leg_r, bevel=0.032)

    _, face_rig = create_roblox_cylindrical_head(name, skin_rgba, head)
    _add_human_hair(name, head, cfg["hair_style"], tuple(cfg["hair_rgba"]))

    if cfg.get("hat") == "tophat":
        m_hat = make_pbr_mat("TopHatBlack", (0.08, 0.08, 0.10, 1.0), rough=0.82, specular=0.12, surface="fabric")
        m_band = make_pbr_mat("TopHatGold", (0.96, 0.76, 0.16, 1.0), rough=0.52, metallic=0.28, specular=0.22, surface="metal")
        add_primitive_part(f"{name}_HatBrim", "cyl", (0, 0, 0.62), (0.96, 0.96, 0.06), (0, 0, 0), m_hat, head, bevel=0.01)
        add_primitive_part(f"{name}_HatBand", "cyl", (0, 0, 0.69), (0.64, 0.64, 0.09), (0, 0, 0), m_band, head)
        add_primitive_part(f"{name}_HatTop", "cyl", (0, 0, 0.88), (0.62, 0.62, 0.34), (0, 0, 0), m_hat, head, bevel=0.02)

    if cfg.get("glasses"):
        m_gl = make_pbr_mat("GlassesRim", (0.10, 0.10, 0.13, 1.0), rough=0.25, metallic=0.45, surface="metal")
        for side, gx in [("L", 0.115), ("R", -0.115)]:
            add_primitive_part(f"{name}_Glass_{side}", "torus", (gx, -0.352, 0.342), (0.145, 0.125, 0.036), (math.pi * 0.5, 0, 0), m_gl, head)
        add_primitive_part(f"{name}_GlassBridge", "cube", (0, -0.352, 0.342), (0.08, 0.03, 0.025), (0, 0, 0), m_gl, head)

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
    }


# ---------------------------------------------------------------------------
# UV-LOCKED 2D GRAPHIC EXPRESSION CONTROLLER (5x4 Atlas, Zero Decal Drift!)
# ---------------------------------------------------------------------------
EXPR_TO_INDEX: dict[str, int] = {
    "neutral": 0,
    "happy": 1,
    "happy_grin": 2,
    "curious": 3,
    "shocked": 4,
    "wide_eyed_shock": 5,
    "panicked_scream": 6,
    "scared_side_glance": 7,
    "sad": 8,
    "sad_frown": 9,
    "crying": 10,
    "angry": 11,
    "angry_furrowed": 12,
    "determined": 13,
    "smirk": 14,
    "blink_closed": 15,
    "talking_open": 16,
    "blindfolded": 17,
    "blue_eyes_glow": 18,
    "sweating_nervous": 19,
    "sad_tear": 20,
    "sleeping": 21,
}


def _force_constant_interpolation(node_tree: bpy.types.NodeTree | None):
    if not node_tree or not node_tree.animation_data or not node_tree.animation_data.action:
        return
    act = node_tree.animation_data.action
    curves = getattr(act, "fcurves", None)
    if curves is None and hasattr(act, "layers"):
        curves = []
        for lyr in act.layers:
            for strip in getattr(lyr, "strips", []):
                for cb in getattr(strip, "channelbags", []):
                    curves.extend(getattr(cb, "fcurves", []))
    for fc in curves or ():
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT"


def set_face_expression(
    rig: dict,
    frame: int,
    expr: str,
    look_x: float = 0.0,
    look_z: float = 0.0,
    mouth_open_override: float | None = None,
    interp: str = "CONSTANT",
):
    """Keyframe discrete 2D graphic face texture swap on UV-locked _FacePlate (zero slide/drift)."""
    del look_x, look_z, mouth_open_override, interp
    fr = rig.get("face_rig")
    if not fr:
        return
    expr_key = expr if expr in EXPR_TO_INDEX else "neutral"
    if expr_key != "blink_closed":
        rig["active_base_expr"] = expr_key
    idx_val = float(EXPR_TO_INDEX[expr_key])

    expr_node = fr.get("expr_node")
    mat = fr.get("mat")
    if expr_node is not None and mat is not None:
        prev_interp = bpy.context.preferences.edit.keyframe_new_interpolation_type
        bpy.context.preferences.edit.keyframe_new_interpolation_type = "CONSTANT"
        expr_node.outputs[0].default_value = idx_val
        expr_node.outputs[0].keyframe_insert("default_value", frame=frame)
        bpy.context.preferences.edit.keyframe_new_interpolation_type = prev_interp
        _force_constant_interpolation(mat.node_tree)


def set_face_mouth_open(rig: dict, frame: int, open_amt: float, width_mult: float = 1.0):
    """Clean Roblox graphic syllable swap (restores active_base_expr between spoken words)."""
    del width_mult
    fr = rig.get("face_rig")
    if not fr:
        return
    base = str(rig.get("active_base_expr") or "neutral")
    if base in ("wide_eyed_shock", "shocked", "panicked_scream", "crying", "happy_grin", "blindfolded", "blue_eyes_glow"):
        return
    expr_key = "talking_open" if float(open_amt) >= 0.42 else base
    idx_val = float(EXPR_TO_INDEX.get(expr_key, 0))
    expr_node = fr.get("expr_node")
    mat = fr.get("mat")
    if expr_node is not None and mat is not None:
        prev_interp = bpy.context.preferences.edit.keyframe_new_interpolation_type
        bpy.context.preferences.edit.keyframe_new_interpolation_type = "CONSTANT"
        expr_node.outputs[0].default_value = idx_val
        expr_node.outputs[0].keyframe_insert("default_value", frame=frame)
        bpy.context.preferences.edit.keyframe_new_interpolation_type = prev_interp
        _force_constant_interpolation(mat.node_tree)
