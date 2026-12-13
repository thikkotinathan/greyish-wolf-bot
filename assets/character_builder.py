"""Modular Blender 4.x/5.x Roblox R6/R15 character builder with 3D articulated faces & procedural PBR shaders."""

from __future__ import annotations

import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Euler, Vector

ASSETS_DIR = Path(__file__).resolve().parent
FACES_DIR = ASSETS_DIR / "faces"
TEX_DIR = ASSETS_DIR / "textures"

_MAT_CACHE: dict[str, bpy.types.Material] = {}
_IMG_CACHE: dict[str, bpy.types.Image] = {}


def reset_caches():
    _MAT_CACHE.clear()
    _IMG_CACHE.clear()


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
    if any(k in low for k in ("brick", "wall", "plaster", "house", "schoolbrick", "building")):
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
        tex_b = nt.nodes.new("ShaderNodeTexBrick")
        tex_b.offset = 0.5
        tex_b.inputs["Scale"].default_value = 4.2
        tex_b.inputs["Mortar Size"].default_value = 0.022
        tex_b.inputs["Mortar Smooth"].default_value = 0.15
        tex_b.inputs["Color1"].default_value = rgba
        tex_b.inputs["Color2"].default_value = (max(0.0, rgba[0] * 0.84), max(0.0, rgba[1] * 0.84), max(0.0, rgba[2] * 0.84), 1.0)
        tex_b.inputs["Mortar"].default_value = (max(0.0, rgba[0] * 0.52), max(0.0, rgba[1] * 0.52), max(0.0, rgba[2] * 0.52), 1.0)
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 18.0
        noise.inputs["Detail"].default_value = 5.0
        mix_c = nt.nodes.new("ShaderNodeMix")
        mix_c.data_type = "RGBA"
        mix_c.blend_type = "MULTIPLY"
        mix_c.inputs["Factor"].default_value = 0.16
        nt.links.new(vec_out, tex_b.inputs["Vector"])
        nt.links.new(vec_out, noise.inputs["Vector"])
        nt.links.new(tex_b.outputs["Color"], mix_c.inputs[6])
        nt.links.new(noise.outputs["Color"], mix_c.inputs[7])
        nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.24
        bump.inputs["Distance"].default_value = 0.02
        nt.links.new(tex_b.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    elif surface == "wood":
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (10.0, 2.2, 2.2)
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "X"
        wave.inputs["Scale"].default_value = 3.6
        wave.inputs["Distortion"].default_value = 4.2
        wave.inputs["Detail"].default_value = 4.0
        mix_w = nt.nodes.new("ShaderNodeMix")
        mix_w.data_type = "RGBA"
        mix_w.inputs[6].default_value = rgba
        mix_w.inputs[7].default_value = (max(0.0, rgba[0] * 0.68), max(0.0, rgba[1] * 0.65), max(0.0, rgba[2] * 0.62), 1.0)
        nt.links.new(vec_out, mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
        nt.links.new(wave.outputs["Fac"], mix_w.inputs[0])
        nt.links.new(mix_w.outputs[2], bsdf.inputs["Base Color"])

        map_r = nt.nodes.new("ShaderNodeMapRange")
        map_r.inputs["To Min"].default_value = max(0.25, rough - 0.10)
        map_r.inputs["To Max"].default_value = min(0.96, rough + 0.08)
        nt.links.new(wave.outputs["Fac"], map_r.inputs["Value"])
        nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.18
        bump.inputs["Distance"].default_value = 0.015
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
        mix_f.inputs[0].default_value = 0.16
        mix_f.inputs[6].default_value = rgba
        mix_f.inputs[7].default_value = (max(0.0, rgba[0] * 0.86), max(0.0, rgba[1] * 0.86), max(0.0, rgba[2] * 0.88), 1.0)
        nt.links.new(vec_out, wave.inputs["Vector"])
        nt.links.new(wave.outputs["Fac"], mix_f.inputs[0])
        nt.links.new(mix_f.outputs[2], bsdf.inputs["Base Color"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.10
        bump.inputs["Distance"].default_value = 0.008
        nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    else:
        # Clean procedural micro-grain (skin, hair, metal, glossy sclera, molded Roblox plastic)
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 42.0 if surface in ("skin", "hair") else 24.0
        noise.inputs["Detail"].default_value = 4.0
        nt.links.new(vec_out, noise.inputs["Vector"])

        mix_m = nt.nodes.new("ShaderNodeMix")
        mix_m.data_type = "RGBA"
        mix_m.inputs[6].default_value = rgba
        mix_m.inputs[7].default_value = (max(0.0, rgba[0] * 0.93), max(0.0, rgba[1] * 0.93), max(0.0, rgba[2] * 0.94), 1.0)
        map_f = nt.nodes.new("ShaderNodeMapRange")
        map_f.inputs["To Min"].default_value = 0.0
        map_f.inputs["To Max"].default_value = 0.18 if surface != "gloss" else 0.04
        nt.links.new(noise.outputs["Fac"], map_f.inputs["Value"])
        nt.links.new(map_f.outputs["Result"], mix_m.inputs[0])
        nt.links.new(mix_m.outputs[2], bsdf.inputs["Base Color"])

        map_r = nt.nodes.new("ShaderNodeMapRange")
        map_r.inputs["To Min"].default_value = max(0.08, rough - 0.06)
        map_r.inputs["To Max"].default_value = min(0.96, rough + 0.06)
        nt.links.new(noise.outputs["Fac"], map_r.inputs["Value"])
        nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.08 if surface == "hair" else (0.04 if surface in ("skin", "metal") else 0.025)
        bump.inputs["Distance"].default_value = 0.008
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def make_pbr_mat(
    name: str,
    rgba: tuple[float, float, float, float],
    rough: float = 0.80,
    metallic: float = 0.0,
    emit_strength: float = 0.0,
    specular: float = 0.14,
    surface: str = "auto",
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
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular

    surf_kind = _infer_surface_kind(name, metallic, rough) if surface == "auto" else surface
    if surf_kind == "skin" and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.05

    if emit_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = rgba
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    else:
        _attach_procedural_pbr(nt, bsdf, rgba, rough, surf_kind)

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
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.12

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (repeat[0], repeat[1], 1.0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_image_cached(tex_path)
    tex.extension = "REPEAT" if (repeat != (1.0, 1.0)) else "EXTEND"

    # Fine procedural cloth/tile micro-weave & roughness modulation on top of UV texture
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "DIAGONAL"
    wave.inputs["Scale"].default_value = 48.0
    wave.inputs["Distortion"].default_value = 1.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.045
    bump.inputs["Distance"].default_value = 0.005
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["To Min"].default_value = max(0.55, rough - 0.08)
    map_r.inputs["To Max"].default_value = min(0.95, rough + 0.07)

    nt.links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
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
    if kind == "cube":
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    elif kind == "cyl":
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.5, depth=1.0, location=loc)
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.5, radius2=0.04, depth=1.0, location=loc)
    elif kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.5, location=loc)
    elif kind == "torus":
        bpy.ops.mesh.primitive_torus_add(
            major_segments=24, minor_segments=10, major_radius=0.5, minor_radius=0.14, location=loc
        )
    else:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)

    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.rotation_euler = rot
    if smooth and obj.type == "MESH":
        for poly in obj.data.polygons:
            poly.use_smooth = True
    if bevel > 0.0 and kind == "cube":
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
        bm.to_mesh(obj.data)
        bm.free()
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def create_roblox_cylindrical_head(
    name: str,
    skin_rgba: tuple[float, float, float, float],
    parent: bpy.types.Object,
    face_atlas_meta: dict | None = None,
    radius: float = 0.335,
    height: float = 0.62,
) -> tuple[bpy.types.Object, dict]:
    """Build smooth beveled Roblox head + recessed 3D articulated eyes, lids, eyebrows & mouth."""
    del face_atlas_meta
    segs = 32
    bevel_r = 0.115
    profile = [
        (0.001, 0.0),
        (radius - bevel_r, 0.0),
        (radius - bevel_r * 0.42, 0.022),
        (radius - bevel_r * 0.08, 0.065),
        (radius, 0.125),
        (radius, height - 0.125),
        (radius - bevel_r * 0.08, height - 0.065),
        (radius - bevel_r * 0.42, height - 0.022),
        (radius - bevel_r, height),
        (0.001, height),
    ]

    bm = bmesh.new()
    rings = []
    for pr, pz in profile:
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * (s / segs)
            ring.append(bm.verts.new((pr * math.cos(ang), pr * math.sin(ang), pz)))
        rings.append(ring)

    for ri in range(len(rings) - 1):
        r0 = rings[ri]
        r1 = rings[ri + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.smooth = True

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0015)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    head_mesh = bpy.data.meshes.new(f"{name}_HeadMesh")
    bm.to_mesh(head_mesh)
    bm.free()

    head_obj = bpy.data.objects.new(f"{name}_HeadMesh", head_mesh)
    bpy.context.collection.objects.link(head_obj)
    head_obj.parent = parent
    m_skin = make_pbr_mat(f"{name}_Skin", skin_rgba, rough=0.78, specular=0.14, surface="skin")
    head_obj.data.materials.append(m_skin)

    # Articulated 3D facial components anchored cleanly on front (-Y) tangent planes (zero warped/rotating UV decals)
    face_root = bpy.data.objects.new(f"{name}_FaceRig3D", None)
    bpy.context.collection.objects.link(face_root)
    face_root.parent = parent

    m_sclera = make_pbr_mat(f"{name}_EyeSclera", (0.98, 0.98, 0.99, 1.0), rough=0.18, specular=0.35, surface="gloss")
    m_pupil = make_pbr_mat(f"{name}_EyePupil", (0.015, 0.018, 0.025, 1.0), rough=0.14, specular=0.38, surface="gloss")
    m_catch = make_pbr_mat(f"{name}_EyeCatch", (1.0, 1.0, 1.0, 1.0), rough=0.10, emit_strength=0.65, surface="gloss")
    m_rim = make_pbr_mat(f"{name}_FaceDarkLine", (0.04, 0.042, 0.055, 1.0), rough=0.62, specular=0.12, surface="hair")
    m_cavity = make_pbr_mat(f"{name}_MouthCavity", (0.055, 0.022, 0.026, 1.0), rough=0.58, specular=0.12, surface="skin")
    m_teeth = make_pbr_mat(f"{name}_MouthTeeth", (0.97, 0.97, 0.98, 1.0), rough=0.22, specular=0.28, surface="gloss")
    m_tongue = make_pbr_mat(f"{name}_MouthTongue", (0.86, 0.34, 0.38, 1.0), rough=0.45, specular=0.16, surface="skin")

    eye_parts = {}
    brow_parts = {}
    for side, sx in (("L", 0.112), ("R", -0.112)):
        surf_y = -math.sqrt(max(0.02, radius * radius - sx * sx))
        surf_rz = math.atan2(sx, abs(surf_y))  # Normal points directly outward along front face normal!

        eroot = bpy.data.objects.new(f"{name}_EyeRoot_{side}", None)
        bpy.context.collection.objects.link(eroot)
        eroot.parent = face_root
        eroot.location = (sx, surf_y + 0.015, 0.354)
        eroot.rotation_euler = (0.0, 0.0, surf_rz)

        # Recessed dark lash frame + glossy 3D sclera
        rim = add_primitive_part(f"{name}_EyeRim_{side}", "sphere", (0.0, -0.015, 0.0), (0.104, 0.036, 0.126), (0.0, 0.0, 0.0), m_rim, eroot)
        rim.visible_shadow = False
        sclera = add_primitive_part(f"{name}_EyeSclera_{side}", "sphere", (0.0, -0.022, 0.0), (0.094, 0.044, 0.114), (0.0, 0.0, 0.0), m_sclera, eroot)
        sclera.visible_shadow = False

        # Tracking 3D pupil + white catchlight anchored directly to sclera front plane
        pupil = add_primitive_part(f"{name}_EyePupil_{side}", "sphere", (0.0, -0.042, 0.0), (0.048, 0.026, 0.062), (0.0, 0.0, 0.0), m_pupil, eroot)
        pupil.visible_shadow = False
        catch = add_primitive_part(f"{name}_EyeCatch_{side}", "sphere", (0.012, -0.011, 0.018), (0.018, 0.011, 0.018), (0.0, 0.0, 0.0), m_catch, pupil)
        catch.visible_shadow = False

        # Articulated upper & lower eyelids for realistic blinks, squints, suspicion & shock
        lid_up = add_primitive_part(f"{name}_LidUp_{side}", "cube", (0.0, -0.034, 0.052), (0.102, 0.038, 0.022), (0.0, 0.0, 0.0), m_skin, eroot, bevel=0.008)
        lid_up.visible_shadow = False
        lid_lo = add_primitive_part(f"{name}_LidLo_{side}", "cube", (0.0, -0.034, -0.052), (0.100, 0.036, 0.014), (0.0, 0.0, 0.0), m_skin, eroot, bevel=0.006)
        lid_lo.visible_shadow = False

        # Articulated 3D eyebrow resting on front curvature slightly proud of skin
        brow = add_primitive_part(f"{name}_Brow_{side}", "cube", (sx, surf_y - 0.012, 0.436), (0.114, 0.032, 0.024), (0.0, 0.0, surf_rz), m_rim, face_root, bevel=0.010)
        brow.visible_shadow = False

        eye_parts[side] = {"root": eroot, "sclera": sclera, "pupil": pupil, "lid_up": lid_up, "lid_lo": lid_lo, "base_y": surf_y + 0.015}
        brow_parts[side] = {"obj": brow, "base_x": sx, "base_y": surf_y - 0.012, "base_z": 0.436, "surf_rz": surf_rz}

    # Articulated 3D mouth assembly on front face center (-Y) recessed smoothly flush with surface
    mouth_root = bpy.data.objects.new(f"{name}_MouthRoot", None)
    bpy.context.collection.objects.link(mouth_root)
    mouth_root.parent = face_root
    mouth_root.location = (0.0, -(radius - 0.005), 0.236)

    m_cav = add_primitive_part(f"{name}_MouthCavity", "sphere", (0.0, -0.010, 0.0), (0.108, 0.026, 0.022), (0.0, 0.0, 0.0), m_cavity, mouth_root)
    m_cav.visible_shadow = False
    m_th = add_primitive_part(f"{name}_MouthTeeth", "cube", (0.0, -0.016, 0.014), (0.082, 0.016, 0.014), (0.0, 0.0, 0.0), m_teeth, mouth_root, bevel=0.004)
    m_th.visible_shadow = False
    m_tg = add_primitive_part(f"{name}_MouthTongue", "sphere", (0.0, -0.015, -0.014), (0.056, 0.018, 0.016), (0.0, 0.0, 0.0), m_tongue, mouth_root)
    m_tg.visible_shadow = False
    m_cl = add_primitive_part(f"{name}_MouthCornerL", "sphere", (0.048, -0.008, 0.0), (0.042, 0.024, 0.015), (0.0, 0.0, math.radians(12)), m_cavity, mouth_root)
    m_cl.visible_shadow = False
    m_cr = add_primitive_part(f"{name}_MouthCornerR", "sphere", (-0.048, -0.008, 0.0), (0.042, 0.024, 0.015), (0.0, 0.0, math.radians(-12)), m_cavity, mouth_root)
    m_cr.visible_shadow = False

    face_rig = {
        "face_rig_3d": True,
        "root": face_root,
        "eyes": eye_parts,
        "brows": brow_parts,
        "mouth": {
            "root": mouth_root,
            "cavity": m_cav,
            "teeth": m_th,
            "tongue": m_tg,
            "corner_l": m_cl,
            "corner_r": m_cr,
        },
    }
    return head_obj, face_rig


def _add_spiky_hair(
    name: str,
    head: bpy.types.Object,
    mat_primary: bpy.types.Material,
    mat_secondary: bpy.types.Material | None = None,
    cover_forehead: bool = True,
):
    """Layered messy Roblox spiky hair with crown cap + angled 3D spikes clearing eyebrows cleanly."""
    add_primitive_part(
        f"{name}_HairCap",
        "sphere",
        loc=(0.0, 0.03, 0.49),
        scale=(0.76, 0.75, 0.54),
        rot=(math.radians(-10), 0, 0),
        mat=mat_primary,
        parent=head,
        smooth=True,
    )
    add_primitive_part(
        f"{name}_HairNape",
        "cyl",
        loc=(0.0, 0.10, 0.34),
        scale=(0.71, 0.54, 0.36),
        rot=(0, 0, 0),
        mat=mat_primary,
        parent=head,
        bevel=0.04,
        smooth=True,
    )

    spikes = [
        ((-0.14, 0.05, 0.65), (0.20, 0.22, 0.30), (-18, 22, 10), False),
        ((0.02, 0.06, 0.68), (0.22, 0.24, 0.34), (-22, -8, -5), True),
        ((0.18, 0.04, 0.64), (0.20, 0.22, 0.29), (-15, -24, -12), False),
        ((-0.24, 0.14, 0.58), (0.18, 0.20, 0.28), (18, 34, 25), False),
        ((0.24, 0.14, 0.58), (0.18, 0.20, 0.28), (18, -34, -25), True),
        ((-0.15, 0.30, 0.49), (0.20, 0.20, 0.30), (55, 18, 0), False),
        ((0.0, 0.32, 0.51), (0.22, 0.22, 0.32), (58, 0, 0), False),
        ((0.16, 0.30, 0.49), (0.20, 0.20, 0.30), (55, -18, 0), True),
        ((-0.33, -0.02, 0.45), (0.15, 0.17, 0.28), (0, 128, -18), False),
        ((0.33, -0.02, 0.45), (0.15, 0.17, 0.28), (0, -128, 18), False),
        ((-0.30, -0.14, 0.50), (0.14, 0.15, 0.24), (-125, 42, 0), True),
        ((0.30, -0.14, 0.50), (0.14, 0.15, 0.24), (-125, -42, 0), False),
    ]
    if cover_forehead:
        # Forehead bangs raised cleanly above z=0.49 so articulated 3D eyebrows stay 100% readable
        spikes.extend([
            ((-0.21, -0.25, 0.53), (0.15, 0.14, 0.22), (-142, 16, 10), False),
            ((-0.09, -0.28, 0.52), (0.15, 0.14, 0.23), (-148, 8, 5), False),
            ((0.02, -0.28, 0.515), (0.16, 0.14, 0.23), (-150, -6, -4), True),
            ((0.15, -0.26, 0.53), (0.15, 0.14, 0.22), (-142, -16, -10), False),
            ((0.24, -0.21, 0.54), (0.14, 0.14, 0.20), (-134, -26, -16), False),
        ])

    for i, (loc, sc, rdeg, use_sec) in enumerate(spikes):
        m = mat_secondary if (use_sec and mat_secondary is not None) else mat_primary
        add_primitive_part(
            f"{name}_Spike_{i}",
            "cone",
            loc=loc,
            scale=sc,
            rot=tuple(math.radians(a) for a in rdeg),
            mat=m,
            parent=head,
            smooth=True,
        )


def _add_human_hair(name: str, head: bpy.types.Object, hair_style: str, hair_rgba: tuple[float, float, float, float]):
    m_hair = make_pbr_mat(f"{name}_Hair", hair_rgba, rough=0.82, specular=0.14, surface="hair")

    if hair_style == "two_tone_messy":
        m_blonde = make_pbr_mat(f"{name}_HairBlonde", (0.94, 0.78, 0.34, 1.0), rough=0.80, specular=0.14, surface="hair")
        _add_spiky_hair(name, head, m_hair, mat_secondary=m_blonde, cover_forehead=True)

    elif hair_style == "spiky":
        _add_spiky_hair(name, head, m_hair, cover_forehead=True)

    elif hair_style == "brown_bob":
        add_primitive_part(f"{name}_BobTop", "sphere", (0, 0.03, 0.47), (0.76, 0.75, 0.52), (0, 0, 0), m_hair, head)
        add_primitive_part(f"{name}_BobBack", "cyl", (0, 0.12, 0.28), (0.74, 0.56, 0.46), (0, 0, 0), m_hair, head, bevel=0.05)
        add_primitive_part(f"{name}_BobSideL", "sphere", (0.29, -0.02, 0.28), (0.24, 0.54, 0.54), (0, 0, 0.1), m_hair, head)
        add_primitive_part(f"{name}_BobSideR", "sphere", (-0.29, -0.02, 0.28), (0.24, 0.54, 0.54), (0, 0, -0.1), m_hair, head)
        add_primitive_part(f"{name}_BobBangL", "sphere", (-0.13, -0.22, 0.55), (0.38, 0.22, 0.16), (0.25, 0, 0.12), m_hair, head)
        add_primitive_part(f"{name}_BobBangR", "sphere", (0.13, -0.22, 0.55), (0.38, 0.22, 0.16), (0.25, 0, -0.12), m_hair, head)
        add_primitive_part(f"{name}_BobBangC", "sphere", (0.0, -0.24, 0.56), (0.30, 0.20, 0.14), (0.22, 0, 0), m_hair, head)

    elif hair_style == "mom_rollers":
        for k, (px, py, pz, r) in enumerate([
            (0, 0.05, 0.57, 0.34), (-0.28, 0.10, 0.45, 0.26), (0.28, 0.10, 0.45, 0.26),
            (-0.26, 0.24, 0.26, 0.25), (0.26, 0.24, 0.26, 0.25), (0, 0.28, 0.34, 0.32),
        ]):
            add_primitive_part(f"{name}_Curl_{k}", "sphere", (px, py, pz), (r * 1.4, r * 1.4, r * 1.4), (0, 0, 0), m_hair, head)
        m_roll_pink = make_pbr_mat("RollerPink", (0.96, 0.42, 0.66, 1.0), rough=0.72, specular=0.16, surface="plastic")
        m_roll_mint = make_pbr_mat("RollerMint", (0.38, 0.88, 0.78, 1.0), rough=0.72, specular=0.16, surface="plastic")
        for ri, (rx, ry, rz, rrot, rm) in enumerate([
            (-0.18, -0.18, 0.63, (0, 1.35, 0.4), m_roll_pink),
            (0.16, -0.18, 0.64, (0, 1.35, -0.4), m_roll_mint),
            (0.0, -0.24, 0.60, (0, 1.57, 0.0), m_roll_pink),
            (-0.34, 0.02, 0.51, (1.2, 0.2, 0.2), m_roll_mint),
            (0.34, 0.02, 0.51, (1.2, -0.2, -0.2), m_roll_pink),
        ]):
            add_primitive_part(f"{name}_Roller_{ri}", "cyl", (rx, ry, rz), (0.14, 0.14, 0.22), rrot, rm, head, bevel=0.015)

    elif hair_style == "bacon_swept":
        add_primitive_part(f"{name}_BaconCap", "sphere", (0, 0.04, 0.48), (0.74, 0.74, 0.46), (0, 0, 0), m_hair, head)
        for bi, (bx, by, bz, bang) in enumerate([
            (-0.24, 0.10, 0.45, (0.2, 0.4, 0.2)),
            (0.24, 0.10, 0.45, (0.2, -0.4, -0.2)),
            (-0.12, -0.22, 0.55, (-0.35, 0.25, 0.3)),
            (0.14, -0.22, 0.55, (-0.35, -0.25, -0.3)),
            (0.0, 0.26, 0.35, (0.25, 0, 0)),
        ]):
            add_primitive_part(f"{name}_Bacon_{bi}", "cube", (bx, by, bz), (0.28, 0.32, 0.22), bang, m_hair, head, bevel=0.05)

    elif hair_style == "sun_hat":
        _add_human_hair(name, head, "brown_bob", hair_rgba)
        m_straw = make_pbr_mat("StrawHat", (0.94, 0.82, 0.54, 1.0), rough=0.86, specular=0.10, surface="fabric")
        m_ribbon = make_pbr_mat("HatRibbon", (0.92, 0.32, 0.42, 1.0), rough=0.80, specular=0.12, surface="fabric")
        add_primitive_part(f"{name}_SunBrim", "cyl", (0, 0, 0.55), (1.35, 1.35, 0.045), (0, 0, 0), m_straw, head, bevel=0.015)
        add_primitive_part(f"{name}_SunBand", "cyl", (0, 0, 0.60), (0.76, 0.76, 0.08), (0, 0, 0), m_ribbon, head)
        add_primitive_part(f"{name}_SunCrown", "cyl", (0, 0, 0.70), (0.72, 0.72, 0.20), (0, 0, 0), m_straw, head, bevel=0.03)

    elif hair_style == "cap_hair":
        _add_spiky_hair(name, head, m_hair, cover_forehead=False)
        m_cap = make_pbr_mat(f"{name}_Cap", (0.16, 0.38, 0.86, 1.0), rough=0.82, specular=0.12, surface="fabric")
        add_primitive_part(f"{name}_CapDome", "sphere", (0, 0.01, 0.52), (0.74, 0.76, 0.40), (0, 0, 0), m_cap, head)
        add_primitive_part(f"{name}_CapVisor", "cube", (0, -0.40, 0.50), (0.58, 0.34, 0.045), (0.12, 0, 0), m_cap, head, bevel=0.02)

    else:  # slick_part
        add_primitive_part(f"{name}_SlickTop", "sphere", (0, 0.03, 0.50), (0.77, 0.77, 0.46), (0, 0, 0), m_hair, head)
        add_primitive_part(f"{name}_SlickWave", "sphere", (0.04, -0.14, 0.58), (0.58, 0.40, 0.22), (-0.12, 0, -0.14), m_hair, head)
        add_primitive_part(f"{name}_SlickBack", "cyl", (0, 0.12, 0.34), (0.74, 0.54, 0.38), (0, 0, 0), m_hair, head, bevel=0.04)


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

    # 1) Thick black ribbed neck gaiter/scarf wrapped snugly around lower chin/neck
    m_gaiter = make_pbr_mat(f"{name}_Gaiter", (0.055, 0.058, 0.072, 1.0), rough=0.88, specular=0.10, surface="fabric")
    add_primitive_part(f"{name}_GaiterBase", "cyl", (0, 0, 0.055), (0.71, 0.71, 0.16), (0, 0, 0), m_gaiter, head, bevel=0.02)
    for ri, rz in enumerate([0.00, 0.038, 0.076, 0.114]):
        add_primitive_part(f"{name}_GaiterRib_{ri}", "torus", (0, 0, rz), (0.71, 0.71, 0.45), (0, 0, 0), m_gaiter, head)

    # 2) Messy layered jet-black spiky hair covering crown & forehead without blocking 3D brows
    m_jet_hair = make_pbr_mat(f"{name}_JetHair", (0.03, 0.032, 0.04, 1.0), rough=0.82, specular=0.14, surface="hair")
    _add_spiky_hair(name, head, m_jet_hair, cover_forehead=True)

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
        "torso": "puffer_black.png",
        "arm": "puffer_black_sleeve.png",
        "leg": "plaid_grey.png",
        "hair_style": "two_tone_messy",
        "hair_rgba": (0.08, 0.08, 0.10, 1.0),
        "skin_rgba": (0.86, 0.55, 0.39, 1.0),
        "hat": None,
        "glasses": False,
        "scale": 0.99,
    },
    "best_friend_girl": {
        "torso": "tee_yellow.png",
        "arm": "skin",
        "leg": "pants_denim.png",
        "hair_style": "brown_bob",
        "hair_rgba": (0.34, 0.18, 0.09, 1.0),
        "skin_rgba": (0.84, 0.52, 0.37, 1.0),
        "hat": None,
        "glasses": False,
        "scale": 0.96,
    },
    "teacher": {
        "torso": "tee_mint.png",
        "arm": "tee_mint.png",
        "leg": "pants_dark.png",
        "hair_style": "brown_bob",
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
        "torso": "tee_coral.png",
        "arm": "skin",
        "leg": "pants_denim.png",
        "hair_style": "sun_hat",
        "hair_rgba": (0.50, 0.28, 0.14, 1.0),
        "skin_rgba": (0.78, 0.46, 0.31, 1.0),
        "hat": None,
        "glasses": False,
        "scale": 1.0,
    },
    "shopkeeper": {
        "torso": "tee_blue.png",
        "arm": "skin",
        "leg": "plaid_grey.png",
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
            add_primitive_part(f"{name}_Glass_{side}", "torus", (gx, -0.352, 0.342), (0.155, 0.045, 0.145), (math.pi * 0.5, 0, 0), m_gl, head)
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
# 3D EXPRESSION POSE TABLES (Anchored to FaceRig3D, ZERO surface rotation!)
# ---------------------------------------------------------------------------
# (brow_z_off, brow_tilt_inward_deg, asym_l_off, pupil_scale, lid_squint, blink, look_x, look_z, mouth_w, mouth_open, corner_z, corner_tilt_deg, teeth_vis, tongue_vis)
_EXPR_SPECS: dict[str, tuple[float, float, float, float, float, float, float, float, float, float, float, float, float, float]] = {
    "neutral":            (0.000,   0.0, 0.000, 1.00, 0.00, 0.0,  0.000, 0.000, 0.90, 0.16,  0.002,   6.0, 0.00, 0.00),
    "happy_grin":         (0.012,  -6.0, 0.000, 1.04, 0.14, 0.0,  0.000, 0.003, 1.12, 0.44,  0.015,  24.0, 0.90, 0.15),
    "wide_eyed_shock":    (0.024,  -6.0, 0.000, 0.80, 0.00, 0.0,  0.000, 0.004, 0.80, 0.78, -0.004, -10.0, 0.45, 0.50),
    "panicked_scream":    (0.026,  10.0, 0.000, 0.76, 0.00, 0.0, -0.006, 0.005, 0.98, 0.96, -0.008, -16.0, 0.80, 0.85),
    "scared_side_glance": (0.014,  14.0, 0.000, 0.86, 0.10, 0.0,  0.018, 0.002, 0.80, 0.28, -0.010, -18.0, 0.00, 0.00),
    "sad_frown":          (-0.006, 18.0, 0.000, 0.95, 0.24, 0.0,  0.000,-0.008, 0.84, 0.16, -0.014, -22.0, 0.00, 0.00),
    "crying":             (-0.008, 22.0, 0.000, 0.90, 0.40, 0.0,  0.000,-0.010, 0.90, 0.62, -0.016, -24.0, 0.30, 0.40),
    "angry_furrowed":     (-0.014,-22.0, 0.000, 0.92, 0.38, 0.0,  0.000, 0.000, 0.92, 0.24, -0.010, -16.0, 0.55, 0.00),
    "smirk":              (0.010,  -4.0, 0.014, 1.00, 0.26, 0.0, -0.010, 0.003, 1.00, 0.22,  0.012,  18.0, 0.45, 0.00),
    "blink_closed":       (-0.003,  0.0, 0.000, 1.00, 0.00, 1.0,  0.000, 0.000, 0.88, 0.15,  0.002,   4.0, 0.00, 0.00),
    "talking_open":       (0.008,  -3.0, 0.000, 1.00, 0.00, 0.0,  0.000, 0.002, 0.92, 0.58,  0.006,   8.0, 0.72, 0.48),
}


def set_face_expression(
    rig: dict,
    frame: int,
    expr: str,
    look_x: float = 0.0,
    look_z: float = 0.0,
    mouth_open_override: float | None = None,
    interp: str = "CONSTANT",
):
    """Keyframe 3D articulated sclera/pupils, blinking eyelids, tilting eyebrows & mouth shapes."""
    fr = rig.get("face_rig")
    if not fr:
        return
    if expr not in _EXPR_SPECS:
        expr = "neutral"
    (
        brow_z, brow_tilt, asym_l, p_sc, squint, blink,
        def_lx, def_lz, m_w, m_open, c_z, c_deg, teeth_v, tongue_v
    ) = _EXPR_SPECS[expr]

    lx = max(-0.020, min(0.020, def_lx + look_x))
    lz = max(-0.016, min(0.016, def_lz + look_z))
    m_op = m_open if mouth_open_override is None else max(0.14, min(1.15, mouth_open_override))

    prev_interp = bpy.context.preferences.edit.keyframe_new_interpolation_type
    bpy.context.preferences.edit.keyframe_new_interpolation_type = interp

    for side in ("L", "R"):
        ep = fr["eyes"][side]
        pup = ep["pupil"]
        pup.location = (lx, -0.041, lz)
        pup.scale = (0.048 * p_sc, 0.026, 0.062 * p_sc)
        pup.keyframe_insert("location", frame=frame)
        pup.keyframe_insert("scale", frame=frame)

        up = ep["lid_up"]
        lo = ep["lid_lo"]
        if blink >= 0.9:
            up.location = (0.0, -0.042, 0.025)
            up.scale = (0.102, 0.038, 0.058)
            lo.location = (0.0, -0.042, -0.025)
            lo.scale = (0.100, 0.036, 0.056)
        else:
            up.location = (0.0, -0.024 - 0.014 * squint, 0.053 - 0.022 * squint)
            up.scale = (0.102, 0.038, 0.016 + 0.034 * squint)
            lo.location = (0.0, -0.024 - 0.014 * squint, -0.053 + 0.018 * squint)
            lo.scale = (0.100, 0.036, 0.012 + 0.026 * squint)
        up.keyframe_insert("location", frame=frame)
        up.keyframe_insert("scale", frame=frame)
        lo.keyframe_insert("location", frame=frame)
        lo.keyframe_insert("scale", frame=frame)

        bp = fr["brows"][side]
        b_obj = bp["obj"]
        side_off = asym_l if side == "L" else -asym_l * 0.35
        b_obj.location = (bp["base_x"], bp["base_y"], bp["base_z"] + brow_z + side_off)
        # Positive inward tilt for L (-Y around local brow Y), negative for R so inner brow dips cleanly
        tilt_rad = math.radians(brow_tilt if side == "L" else -brow_tilt)
        b_obj.rotation_euler = (0.0, tilt_rad, bp["surf_rz"])
        b_obj.keyframe_insert("location", frame=frame)
        b_obj.keyframe_insert("rotation_euler", frame=frame)

    mp = fr["mouth"]
    cav = mp["cavity"]
    th = mp["teeth"]
    tg = mp["tongue"]
    cl = mp["corner_l"]
    cr = mp["corner_r"]

    cav_z = 0.020 + 0.062 * max(0.0, m_op - 0.14)
    cav.scale = (0.108 * m_w, 0.026, cav_z)
    cav.keyframe_insert("scale", frame=frame)

    th_vis = max(0.001, teeth_v * min(1.0, max(0.0, m_op - 0.20) * 1.6))
    th.location = (0.0, -0.016, cav_z * 0.28)
    th.scale = (0.082 * m_w * th_vis, 0.016 * th_vis, 0.014 * th_vis)
    th.keyframe_insert("location", frame=frame)
    th.keyframe_insert("scale", frame=frame)

    tg_vis = max(0.001, tongue_v * min(1.0, max(0.0, m_op - 0.35) * 1.6))
    tg.location = (0.0, -0.015, -cav_z * 0.26)
    tg.scale = (0.056 * tg_vis, 0.018 * tg_vis, 0.016 * tg_vis)
    tg.keyframe_insert("location", frame=frame)
    tg.keyframe_insert("scale", frame=frame)

    smirk_asym = 0.007 if expr == "smirk" else 0.0
    cl.location = (0.048 * m_w, -0.008, c_z + smirk_asym)
    cl.rotation_euler = (0.0, math.radians(-c_deg), math.radians(12))
    cr.location = (-0.048 * m_w, -0.008, c_z - smirk_asym)
    cr.rotation_euler = (0.0, math.radians(c_deg), math.radians(-12))
    cl.keyframe_insert("location", frame=frame)
    cl.keyframe_insert("rotation_euler", frame=frame)
    cr.keyframe_insert("location", frame=frame)
    cr.keyframe_insert("rotation_euler", frame=frame)

    bpy.context.preferences.edit.keyframe_new_interpolation_type = prev_interp


def set_face_mouth_open(rig: dict, frame: int, open_amt: float, width_mult: float = 1.0):
    """Lightweight syllable mouth keyframe for speech lip-sync."""
    fr = rig.get("face_rig")
    if not fr:
        return
    m_op = max(0.14, min(1.10, float(open_amt)))
    mp = fr["mouth"]
    cav = mp["cavity"]
    th = mp["teeth"]
    tg = mp["tongue"]
    prev_interp = bpy.context.preferences.edit.keyframe_new_interpolation_type
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "BEZIER"

    cav_z = 0.018 + 0.060 * max(0.0, m_op - 0.14)
    cav.scale = (0.106 * width_mult, 0.026, cav_z)
    cav.keyframe_insert("scale", frame=frame)

    th_vis = max(0.001, min(1.0, max(0.0, m_op - 0.28) * 1.5))
    th.location = (0.0, -0.016, cav_z * 0.28)
    th.scale = (0.078 * th_vis, 0.016 * th_vis, 0.014 * th_vis)
    th.keyframe_insert("location", frame=frame)
    th.keyframe_insert("scale", frame=frame)

    tg_vis = max(0.001, min(1.0, max(0.0, m_op - 0.45) * 1.8))
    tg.location = (0.0, -0.015, -cav_z * 0.26)
    tg.scale = (0.052 * tg_vis, 0.018 * tg_vis, 0.015 * tg_vis)
    tg.keyframe_insert("location", frame=frame)
    tg.keyframe_insert("scale", frame=frame)

    bpy.context.preferences.edit.keyframe_new_interpolation_type = prev_interp
