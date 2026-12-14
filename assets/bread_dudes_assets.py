"""Modular Bread Dudes 3D Visual Asset Library (clean beveled bmesh + vibrant game-plastic shaders)."""

from __future__ import annotations

import math
import random
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


# ---------------------------------------------------------------------------
# VIBRANT "BREAD DUDES" HEX PALETTE & SRGB->LINEAR COLOR CONVERSION
# ---------------------------------------------------------------------------

def _srgb_chan_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(hex_str: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    """Convert '#RRGGBB' hex into exact linear Blender RGBA so colors pop true-to-spec."""
    h = hex_str.strip().lstrip("#")
    r = _srgb_chan_to_linear(int(h[0:2], 16) / 255.0)
    g = _srgb_chan_to_linear(int(h[2:4], 16) / 255.0)
    b = _srgb_chan_to_linear(int(h[4:6], 16) / 255.0)
    return (r, g, b, alpha)


PALETTE = {
    "coral": hex_rgba("#FF5A52"),
    "mint": hex_rgba("#38C97E"),
    "orange": hex_rgba("#F26B21"),
    "cobalt": hex_rgba("#2563EB"),
    "yellow": hex_rgba("#FFD026"),
    "white": hex_rgba("#F8FAFC"),
    "sky_teal": hex_rgba("#2EC4E6"),
    "lime_grass": hex_rgba("#65D92E"),
    "grass_a": hex_rgba("#6CE02B"),
    "grass_b": hex_rgba("#96EB36"),
    "grass_c": hex_rgba("#44B524"),
    "tree_a": hex_rgba("#58B82E"),
    "tree_b": hex_rgba("#74D636"),
    "tree_c": hex_rgba("#3D9422"),
    "flower_pink": hex_rgba("#FF5FA2"),
    "flower_red": hex_rgba("#FF4757"),
    "trunk_brown": hex_rgba("#7C4E2E"),
    "wood_door": hex_rgba("#8C502B"),
    "wood_crate": hex_rgba("#D6813B"),
    "soil_brown": hex_rgba("#6A472C"),
    "cobble_a": hex_rgba("#C8C2B8"),
    "cobble_b": hex_rgba("#DBD5CB"),
    "cobble_c": hex_rgba("#CFA17E"),
    "cobble_d": hex_rgba("#AEAAA2"),
    "curb_stone": hex_rgba("#CFCBC2"),
    "charcoal": hex_rgba("#232730"),
    "win_glow": hex_rgba("#FFE259"),
    "sky_zenith": hex_rgba("#2E8BFF"),
    "sky_horizon": hex_rgba("#7CC4FF"),
}

_BD_MAT_CACHE: dict[str, bpy.types.Material] = {}
_GRASS_MESH_CACHE: list[bpy.types.Mesh] = []


def reset_bread_caches():
    _BD_MAT_CACHE.clear()
    _GRASS_MESH_CACHE.clear()


def make_game_plastic_mat(
    name: str,
    color: str | tuple[float, float, float, float],
    rough: float = 0.44,
    metallic: float = 0.0,
    emit_strength: float = 0.0,
    specular: float = 0.28,
    vary_by_object: bool = False,
) -> bpy.types.Material:
    """Crisp smooth matte/plastic game shader (zero grunge noise or slow bump maps)."""
    if name in _BD_MAT_CACHE and _BD_MAT_CACHE[name].name in bpy.data.materials:
        return _BD_MAT_CACHE[name]
    rgba = hex_rgba(color) if isinstance(color, str) else tuple(color)

    mat = bpy.data.materials.new(name=name)
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = max(0.28, min(0.65, rough))
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular

    if vary_by_object and emit_strength <= 0.0:
        oi = nt.nodes.new("ShaderNodeObjectInfo")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (rgba[0] * 0.88, rgba[1] * 0.88, rgba[2] * 0.88, 1.0)
        ramp.color_ramp.elements[1].color = (min(1.0, rgba[0] * 1.12), min(1.0, rgba[1] * 1.12), min(1.0, rgba[2] * 1.12), 1.0)
        nt.links.new(oi.outputs["Random"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    if emit_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = rgba
        bsdf.inputs["Emission Strength"].default_value = emit_strength

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat["bread_dudes_shader"] = True
    _BD_MAT_CACHE[name] = mat
    return mat


def _append_beveled_box_to_bm(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.02,
    mat_idx: int = 0,
    smooth: bool = False,
):
    """Append a cleanly beveled blocky cube into an existing multi-material BMesh."""
    sub = bmesh.new()
    bmesh.ops.create_cube(sub, size=1.0)
    bmesh.ops.scale(sub, vec=size, verts=sub.verts)
    if bevel > 0.0:
        b = min(bevel, min(size) * 0.24)
        bmesh.ops.bevel(
            sub,
            geom=list(sub.edges),
            offset=b,
            offset_type="OFFSET",
            segments=1,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    if rot != (0.0, 0.0, 0.0):
        bmesh.ops.rotate(sub, verts=sub.verts, matrix=Euler(rot, "XYZ").to_matrix())
    bmesh.ops.translate(sub, vec=center, verts=sub.verts)

    vert_map: dict[bmesh.types.BMVert, bmesh.types.BMVert] = {}
    for v in sub.verts:
        vert_map[v] = bm.verts.new(v.co)
    for f in sub.faces:
        try:
            nf = bm.faces.new([vert_map[v] for v in f.verts])
            nf.material_index = mat_idx
            nf.smooth = smooth
        except ValueError:
            pass
    sub.free()


def _append_tapered_prism_to_bm(
    bm: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    r0: float,
    r1: float,
    segments: int = 6,
    mat_idx: int = 0,
):
    """Append a faceted flat-shaded tapered prism segment between p0 and p1."""
    axis = p1 - p0
    if axis.length < 1e-4:
        return
    z_dir = axis.normalized()
    up_ref = Vector((0.0, 1.0, 0.0)) if abs(z_dir.z) > 0.92 else Vector((0.0, 0.0, 1.0))
    x_dir = z_dir.cross(up_ref).normalized()
    y_dir = z_dir.cross(x_dir).normalized()

    ring0, ring1 = [], []
    for i in range(segments):
        a = (2.0 * math.pi * i) / float(segments)
        ca, sa = math.cos(a), math.sin(a)
        off = x_dir * ca + y_dir * sa
        ring0.append(bm.verts.new(p0 + off * r0))
        ring1.append(bm.verts.new(p1 + off * r1))

    for i in range(segments):
        ni = (i + 1) % segments
        f = bm.faces.new((ring0[i], ring0[ni], ring1[ni], ring1[i]))
        f.material_index = mat_idx
        f.smooth = False
    f_bot = bm.faces.new(list(reversed(ring0)))
    f_bot.material_index = mat_idx
    f_bot.smooth = False
    f_top = bm.faces.new(ring1)
    f_top.material_index = mat_idx
    f_top.smooth = False


def _finalize_bm_object(
    bm: bmesh.types.BMesh,
    name: str,
    mats: list[bpy.types.Material],
    parent: bpy.types.Object | None,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> bpy.types.Object:
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for li, lp in enumerate(f.loops):
            lp[uv_layer].uv = ((li % 2) * 0.9 + 0.05, (li // 2) * 0.9 + 0.05)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for m in mats:
        obj.data.materials.append(m)
    obj.location = loc
    obj.rotation_euler = rot
    obj.scale = scale
    if parent is not None:
        obj.parent = parent
    return obj


# ---------------------------------------------------------------------------
# 1. THREE EXACT FACETED LOW-POLY TREE VARIETIES (MATCHING REFERENCE #1)
# ---------------------------------------------------------------------------

def build_faceted_tree(
    name: str,
    parent: bpy.types.Object,
    loc: tuple[float, float, float],
    variant: str = "oak",
    scale: float = 1.0,
    with_planter: bool = True,
) -> bpy.types.Object:
    """
    Build one of the 3 faceted low-poly tree archetypes from Reference Sheet #1:
    - 'oak': broad wide canopy with visible forked branches
    - 'cypress': tall narrow elongated faceted icosphere tiers
    - 'bonsai': dog-legged curved trunk with asymmetric tip clusters
    Uses subdivisions=1 faceted icospheres with shade_flat() and crisp gaps between clusters.
    """
    t_root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(t_root)
    t_root.parent = parent
    t_root.location = loc
    t_root.scale = (scale, scale, scale)

    m_trunk = make_game_plastic_mat("BD_TreeTrunk", PALETTE["trunk_brown"], rough=0.52)
    m_leaf_a = make_game_plastic_mat("BD_TreeLeafA", PALETTE["tree_a"], rough=0.45)
    m_leaf_b = make_game_plastic_mat("BD_TreeLeafB", PALETTE["tree_b"], rough=0.43)
    m_leaf_c = make_game_plastic_mat("BD_TreeLeafC", PALETTE["tree_c"], rough=0.48)

    if with_planter:
        build_stone_planter(f"{name}_Planter", t_root, (0.0, 0.0, 0.0), shape="round", radius=0.98, add_flowers=False, seed=sum(ord(c) for c in name))
        z0 = 0.24
    else:
        z0 = 0.0

    # Trunk + Flared Buttress Roots + Angled Branches in ONE faceted BMesh
    bm_wood = bmesh.new()
    if variant == "cypress":
        spine = [
            (Vector((0.0, 0.0, z0)), 0.24),
            (Vector((0.0, 0.0, z0 + 0.95)), 0.16),
            (Vector((0.02, 0.0, z0 + 2.35)), 0.12),
            (Vector((0.0, 0.0, z0 + 4.10)), 0.07),
        ]
        branches = [
            (Vector((0.0, 0.0, z0 + 1.55)), Vector((-0.55, 0.15, z0 + 2.35)), 0.08, 0.04),
            (Vector((0.0, 0.0, z0 + 1.85)), Vector((0.55, -0.18, z0 + 2.75)), 0.08, 0.04),
            (Vector((0.0, 0.0, z0 + 2.50)), Vector((-0.48, -0.24, z0 + 3.45)), 0.07, 0.035),
            (Vector((0.0, 0.0, z0 + 2.85)), Vector((0.46, 0.24, z0 + 3.80)), 0.07, 0.035),
        ]
        clusters = [
            ((0.0, 0.0, z0 + 5.05), (0.62, 0.62, 1.38), (0.0, 0.0, 0.2), 1),
            ((-0.64, 0.16, z0 + 3.95), (0.56, 0.56, 1.24), (0.06, -0.12, 0.5), 0),
            ((0.64, -0.12, z0 + 4.15), (0.56, 0.56, 1.26), (-0.06, 0.10, 0.9), 2),
            ((-0.18, -0.58, z0 + 3.60), (0.52, 0.52, 1.15), (0.12, 0.0, 0.4), 1),
            ((0.20, 0.56, z0 + 3.55), (0.52, 0.52, 1.15), (-0.12, 0.0, 1.1), 0),
            ((-0.68, -0.18, z0 + 2.45), (0.54, 0.54, 1.18), (0.05, -0.08, 0.7), 2),
            ((0.66, 0.18, z0 + 2.65), (0.54, 0.54, 1.18), (-0.05, 0.08, 1.3), 0),
            ((0.0, 0.52, z0 + 2.35), (0.48, 0.48, 1.05), (0.0, 0.0, 0.3), 1),
            ((0.0, -0.52, z0 + 2.25), (0.48, 0.48, 1.05), (0.0, 0.0, 1.5), 2),
        ]
    elif variant == "bonsai":
        spine = [
            (Vector((0.0, 0.0, z0)), 0.25),
            (Vector((-0.24, 0.05, z0 + 0.78)), 0.17),
            (Vector((0.18, -0.05, z0 + 1.52)), 0.13),
            (Vector((0.02, 0.04, z0 + 2.15)), 0.09),
        ]
        branches = [
            (Vector((-0.18, 0.03, z0 + 1.10)), Vector((-1.10, 0.14, z0 + 1.72)), 0.10, 0.045),
            (Vector((-0.78, 0.10, z0 + 1.52)), Vector((-1.42, -0.18, z0 + 1.98)), 0.06, 0.035),
            (Vector((0.14, -0.04, z0 + 1.48)), Vector((1.05, -0.12, z0 + 1.92)), 0.10, 0.045),
            (Vector((0.65, -0.08, z0 + 1.75)), Vector((1.35, 0.22, z0 + 2.18)), 0.06, 0.035),
            (Vector((0.04, 0.03, z0 + 1.95)), Vector((-0.28, -0.55, z0 + 2.62)), 0.08, 0.04),
            (Vector((0.06, 0.04, z0 + 2.02)), Vector((0.35, 0.52, z0 + 2.68)), 0.08, 0.04),
        ]
        clusters = [
            ((-0.22, -0.15, z0 + 2.86), (0.98, 0.92, 0.68), (0.0, 0.0, 0.4), 1),
            ((-1.32, 0.12, z0 + 2.15), (0.82, 0.78, 0.56), (0.0, 0.0, 0.9), 0),
            ((1.22, 0.14, z0 + 2.28), (0.84, 0.78, 0.56), (0.0, 0.0, 1.4), 2),
            ((-0.88, -0.48, z0 + 2.38), (0.72, 0.70, 0.50), (0.0, 0.0, 0.2), 1),
            ((0.52, -0.56, z0 + 2.05), (0.68, 0.68, 0.48), (0.0, 0.0, 1.1), 0),
            ((0.46, 0.62, z0 + 2.62), (0.76, 0.72, 0.52), (0.0, 0.0, 0.7), 2),
            ((1.55, -0.25, z0 + 1.85), (0.62, 0.60, 0.44), (0.0, 0.0, 1.8), 1),
            ((-1.58, -0.22, z0 + 1.78), (0.58, 0.58, 0.42), (0.0, 0.0, 0.6), 2),
        ]
    else:  # "oak" broad classic faceted tree
        spine = [
            (Vector((0.0, 0.0, z0)), 0.28),
            (Vector((0.0, 0.0, z0 + 1.05)), 0.19),
            (Vector((0.02, 0.0, z0 + 2.25)), 0.14),
            (Vector((0.0, 0.0, z0 + 2.95)), 0.10),
        ]
        branches = [
            (Vector((0.0, 0.0, z0 + 1.65)), Vector((-1.15, 0.15, z0 + 2.55)), 0.11, 0.05),
            (Vector((0.0, 0.0, z0 + 1.78)), Vector((1.12, -0.16, z0 + 2.62)), 0.11, 0.05),
            (Vector((0.0, 0.0, z0 + 2.05)), Vector((-0.18, -1.02, z0 + 2.82)), 0.09, 0.045),
            (Vector((0.0, 0.0, z0 + 2.12)), Vector((0.20, 0.98, z0 + 2.88)), 0.09, 0.045),
        ]
        clusters = [
            ((0.0, 0.0, z0 + 3.92), (1.18, 1.12, 0.78), (0.0, 0.0, 0.2), 1),
            ((-1.20, 0.22, z0 + 3.02), (0.98, 0.94, 0.68), (0.0, 0.0, 0.8), 0),
            ((1.18, -0.20, z0 + 3.08), (1.00, 0.96, 0.68), (0.0, 0.0, 1.5), 2),
            ((-0.24, -1.02, z0 + 3.15), (0.90, 0.88, 0.64), (0.0, 0.0, 0.4), 1),
            ((0.26, 1.00, z0 + 3.22), (0.90, 0.88, 0.64), (0.0, 0.0, 1.1), 0),
            ((-0.78, -0.68, z0 + 2.48), (0.82, 0.78, 0.56), (0.0, 0.0, 1.9), 2),
            ((0.86, 0.62, z0 + 2.52), (0.82, 0.78, 0.56), (0.0, 0.0, 0.7), 1),
            ((1.38, -0.24, z0 + 2.42), (0.72, 0.70, 0.50), (0.0, 0.0, 2.2), 0),
            ((-1.36, 0.10, z0 + 2.40), (0.72, 0.70, 0.50), (0.0, 0.0, 1.3), 2),
        ]

    # Flared blocky buttress roots spreading cleanly onto ground/soil z0
    for ri in range(5):
        ang = ri * (2.0 * math.pi / 5.0) + (0.25 if variant == "bonsai" else 0.0)
        root_tip = Vector((math.cos(ang) * 0.64, math.sin(ang) * 0.64, z0 + 0.02))
        root_top = Vector((math.cos(ang) * 0.16, math.sin(ang) * 0.16, z0 + 0.46))
        _append_tapered_prism_to_bm(bm_wood, root_tip, root_top, 0.06, 0.12, segments=4, mat_idx=0)

    for si in range(len(spine) - 1):
        _append_tapered_prism_to_bm(bm_wood, spine[si][0], spine[si + 1][0], spine[si][1], spine[si + 1][1], segments=6, mat_idx=0)
    for b0, b1, br0, br1 in branches:
        _append_tapered_prism_to_bm(bm_wood, b0, b1, br0, br1, segments=5, mat_idx=0)

    _finalize_bm_object(bm_wood, f"{name}_Trunk", [m_trunk], t_root)

    # Faceted low-poly icosphere foliage clusters (subdivisions=1, shade_flat)
    bm_leaf = bmesh.new()
    for cloc, csc, crot, midx in clusters:
        sub = bmesh.new()
        bmesh.ops.create_icosphere(sub, subdivisions=1, radius=1.0)
        bmesh.ops.scale(sub, vec=csc, verts=sub.verts)
        bmesh.ops.rotate(sub, verts=sub.verts, matrix=Euler(crot, "XYZ").to_matrix())
        bmesh.ops.translate(sub, vec=cloc, verts=sub.verts)
        vmap = {v: bm_leaf.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            nf = bm_leaf.faces.new([vmap[v] for v in f.verts])
            nf.material_index = midx
            nf.smooth = False
        sub.free()

    _finalize_bm_object(bm_leaf, f"{name}_Canopy", [m_leaf_a, m_leaf_b, m_leaf_c], t_root)
    return t_root


# ---------------------------------------------------------------------------
# 2. BRISTLE-BY-BRISTLE 3D GRASS & 5-BLOCK FLOWERS (MATCHING REFERENCE #3)
# ---------------------------------------------------------------------------

def create_grass_blade_mesh(
    bm: bmesh.types.BMesh,
    base_pos: Vector,
    yaw: float,
    tilt_rad: float,
    height: float,
    width: float,
    mat_idx: int,
):
    """Add a crisp tapered 4-sided pointed prism grass bristle (8-16cm) with slight forward kink."""
    h1 = height * 0.52
    bend_y = -height * 0.24
    rot_m = Euler((tilt_rad, 0.0, yaw), "XYZ").to_matrix()

    def _xform(lx: float, ly: float, lz: float) -> Vector:
        return base_pos + (rot_m @ Vector((lx, ly, lz)))

    hw0, hd0 = width * 0.5, width * 0.30
    hw1, hd1 = width * 0.34, width * 0.20
    # 4-sided tapered ring at base -> mid-arch kink -> sharp 4-edge apex point
    b0 = [_xform(-hw0, -hd0, 0.0), _xform(hw0, -hd0, 0.0), _xform(hw0, hd0, 0.0), _xform(-hw0, hd0, 0.0)]
    b1 = [_xform(-hw1, -hd1 + bend_y * 0.3, h1), _xform(hw1, -hd1 + bend_y * 0.3, h1), _xform(hw1, hd1 + bend_y * 0.3, h1), _xform(-hw1, hd1 + bend_y * 0.3, h1)]
    tip = _xform(0.0, bend_y, height)

    v_b0 = [bm.verts.new(p) for p in b0]
    v_b1 = [bm.verts.new(p) for p in b1]
    v_tip = bm.verts.new(tip)

    for i in range(4):
        ni = (i + 1) % 4
        f_low = bm.faces.new((v_b0[i], v_b0[ni], v_b1[ni], v_b1[i]))
        f_low.material_index = mat_idx
        f_low.smooth = False
        f_top = bm.faces.new((v_b1[i], v_b1[ni], v_tip))
        f_top.material_index = mat_idx
        f_top.smooth = False


def create_grass_clump_mesh(name: str, seed: int = 10, blade_count: int = 18, flower_count: int = 2) -> bpy.types.Mesh:
    """Create 1 reusable multi-material Mesh of 15-20 individual 3D bristles + chunky 5-block flowers."""
    rng = random.Random(seed)
    bm = bmesh.new()

    for _ in range(blade_count):
        ang = rng.uniform(0.0, math.pi * 2.0)
        rad = rng.uniform(0.02, 0.20)
        pos = Vector((math.cos(ang) * rad, math.sin(ang) * rad, 0.0))
        yaw = rng.uniform(0.0, math.pi * 2.0)
        tilt = math.radians(rng.uniform(8.0, 28.0))
        h = rng.uniform(0.14, 0.25)
        w = rng.uniform(0.036, 0.052)
        m_idx = rng.randint(0, 2)  # 3 bright popping greens
        create_grass_blade_mesh(bm, pos, yaw, tilt, h, w, m_idx)

    # Sparse delicate 5-block toy flowers (~15% clumps get 1-2 flowers so vibrant green bristles dominate!)
    for fi in range(flower_count):
        fang = rng.uniform(0.0, math.pi * 2.0)
        frad = rng.uniform(0.05, 0.16)
        fx, fy = math.cos(fang) * frad, math.sin(fang) * frad
        fz = rng.uniform(0.18, 0.26)
        fyaw = rng.uniform(0.0, math.pi * 2.0)
        _append_beveled_box_to_bm(bm, (fx, fy, fz * 0.5), (0.020, 0.020, fz), bevel=0.0, mat_idx=2)
        _append_beveled_box_to_bm(bm, (fx, fy, fz + 0.012), (0.028, 0.028, 0.024), rot=(0.0, 0.0, fyaw), bevel=0.003, mat_idx=3)
        petal_mat = 4 if ((seed + fi) % 3 != 0) else 5
        for dx, dy in ((0.028, 0.0), (-0.028, 0.0), (0.0, 0.028), (0.0, -0.028)):
            rx = dx * math.cos(fyaw) - dy * math.sin(fyaw)
            ry = dx * math.sin(fyaw) + dy * math.cos(fyaw)
            _append_beveled_box_to_bm(bm, (fx + rx, fy + ry, fz + 0.011), (0.028, 0.028, 0.020), rot=(0.0, 0.0, fyaw), bevel=0.003, mat_idx=petal_mat)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    mats = [
        make_game_plastic_mat("BD_GrassBladeA", PALETTE["grass_a"], rough=0.44),
        make_game_plastic_mat("BD_GrassBladeB", PALETTE["grass_b"], rough=0.42),
        make_game_plastic_mat("BD_GrassBladeC", PALETTE["grass_c"], rough=0.46),
        make_game_plastic_mat("BD_FlowerCenterY", PALETTE["yellow"], rough=0.40),
        make_game_plastic_mat("BD_FlowerPetalPink", PALETTE["flower_pink"], rough=0.40),
        make_game_plastic_mat("BD_FlowerPetalWhite", PALETTE["white"], rough=0.40),
    ]
    for m in mats:
        mesh.materials.append(m)
    return mesh


def get_shared_grass_clump_meshes() -> list[bpy.types.Mesh]:
    if len(_GRASS_MESH_CACHE) == 4 and all(_GRASS_MESH_CACHE[i].name in bpy.data.meshes for i in range(4)):
        return _GRASS_MESH_CACHE
    _GRASS_MESH_CACHE.clear()
    _GRASS_MESH_CACHE.extend([
        create_grass_clump_mesh("BD_GrassClumpMesh_A", seed=101, blade_count=22, flower_count=0),
        create_grass_clump_mesh("BD_GrassClumpMesh_B", seed=202, blade_count=22, flower_count=0),
        create_grass_clump_mesh("BD_GrassClumpMesh_C", seed=303, blade_count=21, flower_count=0),
        create_grass_clump_mesh("BD_GrassClumpMesh_F", seed=404, blade_count=19, flower_count=2),
    ])
    return _GRASS_MESH_CACHE


def scatter_grass_lawn(
    name_prefix: str,
    parent: bpy.types.Object,
    center_xy: tuple[float, float],
    size_xy: tuple[float, float],
    base_z: float = 0.0,
    spacing: float = 0.42,
    skip_rects: tuple[tuple[float, float, float, float], ...] = (),
    include_soil_pad: bool = True,
    seed: int = 42,
):
    """Scatter dense individual 3D grass bristle clumps across a bright green lawn or soil pad."""
    rng = random.Random(seed)
    cx, cy = center_xy
    sx, sy = size_xy
    x0, x1 = cx - sx * 0.5, cx + sx * 0.5
    y0, y1 = cy - sy * 0.5, cy + sy * 0.5

    if include_soil_pad:
        m_soil = make_game_plastic_mat("BD_SoilPad", PALETTE["soil_brown"], rough=0.55)
        m_turf = make_game_plastic_mat("BD_TurfLime", PALETTE["lime_grass"], rough=0.46)
        bm_pad = bmesh.new()
        _append_beveled_box_to_bm(bm_pad, (cx, cy, base_z - 0.045), (sx, sy, 0.09), bevel=0.02, mat_idx=0)
        _append_beveled_box_to_bm(bm_pad, (cx, cy, base_z - 0.008), (max(0.1, sx - 0.14), max(0.1, sy - 0.14), 0.025), bevel=0.01, mat_idx=1)
        _finalize_bm_object(bm_pad, f"{name_prefix}_SoilTurf", [m_soil, m_turf], parent)

    clump_meshes = get_shared_grass_clump_meshes()
    nx = max(1, int(sx / spacing))
    ny = max(1, int(sy / spacing))
    idx = 0
    for ix in range(nx):
        px_base = x0 + (ix + 0.5) * (sx / nx)
        for iy in range(ny):
            py_base = y0 + (iy + 0.5) * (sy / ny)
            px = px_base + rng.uniform(-spacing * 0.28, spacing * 0.28)
            py = py_base + rng.uniform(-spacing * 0.28, spacing * 0.28)
            if any(rx0 <= px <= rx1 and ry0 <= py <= ry1 for rx0, ry0, rx1, ry1 in skip_rects):
                continue
            c_obj = bpy.data.objects.new(f"{name_prefix}_GC_{idx}", clump_meshes[(ix * 7 + iy * 3 + rng.randint(0, 1)) % len(clump_meshes)])
            bpy.context.collection.objects.link(c_obj)
            c_obj.parent = parent
            c_obj.location = (px, py, base_z)
            c_obj.rotation_euler = (0.0, 0.0, rng.uniform(0.0, math.pi * 2.0))
            sc = rng.uniform(0.92, 1.24)
            c_obj.scale = (sc, sc, rng.uniform(0.95, 1.32))
            idx += 1


# ---------------------------------------------------------------------------
# 3. CHUNKY BEVELED COBBLESTONE STREET & CURBS (MATCHING REFERENCE #4)
# ---------------------------------------------------------------------------

def build_cobblestone_street(
    name: str,
    parent: bpy.types.Object,
    center_xy: tuple[float, float],
    size_xy: tuple[float, float],
    z_top: float = 0.0,
    tile_w: float = 0.56,
    tile_d: float = 0.38,
    add_curbs: bool = True,
    seed: int = 17,
) -> bpy.types.Object:
    """Merged multi-material beveled cobblestone pavers with micro height & color variation."""
    rng = random.Random(seed)
    bm = bmesh.new()
    cx, cy = center_xy
    sx, sy = size_xy

    # Solid mortar sub-base just below stone crevices
    _append_beveled_box_to_bm(bm, (cx, cy, z_top - 0.055), (sx, sy, 0.07), bevel=0.01, mat_idx=3)

    gap = 0.045
    rows = max(1, int(sy / (tile_d + gap)))
    row_pitch = sy / rows
    eff_d = max(0.14, row_pitch - gap)

    for r in range(rows):
        y = (cy - sy * 0.5) + (r + 0.5) * row_pitch
        stagger = (tile_w * 0.5) if (r % 2 == 1) else 0.0
        cols = max(1, int(sx / (tile_w + gap)))
        col_pitch = sx / cols
        eff_w = max(0.16, col_pitch - gap)
        for c in range(cols):
            x = (cx - sx * 0.5) + (c + 0.5) * col_pitch + stagger * 0.35
            if x + eff_w * 0.45 > cx + sx * 0.5 + 0.05:
                x -= sx * 0.02
            dz = rng.uniform(-0.008, 0.010)
            m_idx = rng.choices([0, 1, 2, 3], weights=[38, 30, 18, 14])[0]
            _append_beveled_box_to_bm(
                bm,
                (x, y, z_top - 0.022 + dz),
                (eff_w, eff_d, 0.055),
                rot=(0.0, 0.0, rng.uniform(-0.015, 0.015)),
                bevel=0.018,
                mat_idx=m_idx,
            )

    if add_curbs:
        curb_seg = 1.15
        ncx = max(2, int(sx / curb_seg))
        seg_w = sx / ncx
        for edge_y in (cy - sy * 0.5 - 0.16, cy + sy * 0.5 + 0.16):
            for ci in range(ncx):
                kx = (cx - sx * 0.5) + (ci + 0.5) * seg_w
                _append_beveled_box_to_bm(
                    bm,
                    (kx, edge_y, z_top + 0.03),
                    (seg_w - 0.04, 0.28, 0.13),
                    bevel=0.025,
                    mat_idx=4,
                )

    mats = [
        make_game_plastic_mat("BD_CobbleA", PALETTE["cobble_a"], rough=0.48),
        make_game_plastic_mat("BD_CobbleB", PALETTE["cobble_b"], rough=0.46),
        make_game_plastic_mat("BD_CobbleC", PALETTE["cobble_c"], rough=0.50),
        make_game_plastic_mat("BD_CobbleD", PALETTE["cobble_d"], rough=0.52),
        make_game_plastic_mat("BD_CurbStone", PALETTE["curb_stone"], rough=0.46),
    ]
    return _finalize_bm_object(bm, name, mats, parent)


# ---------------------------------------------------------------------------
# 4. MODULAR 2-STORY BLOCKY HOUSES (MATCHING REFERENCE #2 + POPPING PALETTE)
# ---------------------------------------------------------------------------

def build_bread_house(
    name: str,
    parent: bpy.types.Object,
    loc: tuple[float, float, float],
    wall_hex: str = "#FF5A52",
    size: tuple[float, float, float] = (5.4, 4.8, 5.8),
    door_style: str = "balcony",
    yaw: float = 0.0,
    plaque_num: int | None = None,
) -> bpy.types.Object:
    """
    2-story town house built from clean beveled blocks:
    - Popping coral/mint/yellow/teal walls + protruding corner/band brick reliefs
    - Arrayed terracotta-orange beveled roof tiles + dormer + chimney
    - Physically recessed windows + white frames/crossbars + glowing yellow glass + cobalt louvered shutters + flower boxes
    - Paneled wooden door + stone steps + wall lantern + balcony or stone-arch surround
    """
    h_root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(h_root)
    h_root.parent = parent
    h_root.location = loc
    h_root.rotation_euler = (0.0, 0.0, yaw)

    w, d, h = size
    hw, hd = w * 0.5, d * 0.5
    front_y = -hd

    m_wall = make_game_plastic_mat(f"BD_HouseWall_{wall_hex}", wall_hex, rough=0.44)
    m_brick_hi = make_game_plastic_mat(
        f"BD_HouseBrickHi_{wall_hex}",
        tuple(min(1.0, c * 1.15) for c in hex_rgba(wall_hex)[:3]) + (1.0,),
        rough=0.42,
    )
    m_roof = make_game_plastic_mat("BD_TerracottaTile", PALETTE["orange"], rough=0.42, vary_by_object=False)
    m_white = make_game_plastic_mat("BD_CrispWhite", PALETTE["white"], rough=0.40)
    m_shutter = make_game_plastic_mat("BD_CobaltShutter", PALETTE["cobalt"], rough=0.42)
    m_stone = make_game_plastic_mat("BD_HouseStone", PALETTE["cobble_a"], rough=0.50)
    m_stone_b = make_game_plastic_mat("BD_HouseStoneB", PALETTE["cobble_b"], rough=0.48)
    m_door = make_game_plastic_mat("BD_WoodDoor", PALETTE["wood_door"], rough=0.44)
    m_win = make_game_plastic_mat("BD_WindowGlow", PALETTE["yellow"], rough=0.32, emit_strength=0.18)
    m_iron = make_game_plastic_mat("BD_HouseIron", PALETTE["charcoal"], rough=0.38, metallic=0.35)
    m_gold = make_game_plastic_mat("BD_HouseGold", PALETTE["yellow"], rough=0.35, metallic=0.30)
    m_green = make_game_plastic_mat("BD_FlowerLeaf", PALETTE["tree_b"], rough=0.44)
    m_pink = make_game_plastic_mat("BD_FlowerBoxPink", PALETTE["flower_pink"], rough=0.40)

    mats = [m_wall, m_brick_hi, m_roof, m_white, m_shutter, m_stone, m_stone_b, m_door, m_win, m_iron, m_gold, m_green, m_pink]
    # Mat indices: 0=wall, 1=brick_hi, 2=roof, 3=white, 4=shutter, 5=stone, 6=stone_b, 7=door, 8=win, 9=iron, 10=gold, 11=green, 12=pink

    bm = bmesh.new()

    # 1. Stepped stone sidewalk apron + ashlar plinth blocks
    apron_w, apron_d = w + 1.0, d + 1.35
    for sx_i in range(max(4, int(apron_w / 0.65))):
        bw = apron_w / max(4, int(apron_w / 0.65))
        bx = -apron_w * 0.5 + (sx_i + 0.5) * bw
        for ey in (front_y - 0.68, hd + 0.25):
            _append_beveled_box_to_bm(bm, (bx, ey, 0.045), (bw - 0.03, 0.42, 0.09), bevel=0.015, mat_idx=5 + (sx_i % 2))
    # Main plinth stone blocks along front & side base
    pl_n = max(4, int(w / 0.72))
    pw = (w + 0.16) / pl_n
    for pi in range(pl_n):
        px = -(w + 0.16) * 0.5 + (pi + 0.5) * pw
        _append_beveled_box_to_bm(bm, (px, front_y - 0.04, 0.24), (pw - 0.025, 0.20, 0.42), bevel=0.02, mat_idx=5 + (pi % 2))
    _append_beveled_box_to_bm(bm, (0.0, 0.0, 0.24), (w + 0.12, d + 0.12, 0.42), bevel=0.02, mat_idx=5)

    # 2. Main 2-story wall shell + crisp corner brick quoins + front brick pattern courses + belt trim + under-eave corbels
    _append_beveled_box_to_bm(bm, (0.0, 0.0, h * 0.5), (w, d, h), bevel=0.04, mat_idx=0)
    # Corner quoin blocks on left/right edges
    brick_rows = 10
    row_h = (h - 0.7) / brick_rows
    for ri in range(brick_rows):
        bz = 0.58 + ri * row_h
        is_alt = (ri % 2 == 0)
        bw_q = 0.44 if is_alt else 0.30
        for sgn in (-1.0, 1.0):
            _append_beveled_box_to_bm(bm, (sgn * (hw - bw_q * 0.38), front_y + 0.16, bz), (bw_q, 0.38, row_h - 0.03), bevel=0.014, mat_idx=1)
        # Subtle protruding brick bricks across front facade edges/band
        if ri in (2, 3, 6, 7):
            for kx in (-hw * 0.62, hw * 0.62, 0.0):
                _append_beveled_box_to_bm(bm, (kx, front_y - 0.015, bz), (0.44, 0.05, row_h * 0.72), bevel=0.01, mat_idx=1)

    _append_beveled_box_to_bm(bm, (0.0, 0.0, h * 0.50), (w + 0.18, d + 0.18, 0.16), bevel=0.02, mat_idx=3)
    _append_beveled_box_to_bm(bm, (0.0, 0.0, h + 0.04), (w + 0.38, d + 0.38, 0.16), bevel=0.02, mat_idx=3)
    for ci in range(8):
        cx_c = -hw + 0.32 + ci * ((w - 0.64) / 7.0)
        _append_beveled_box_to_bm(bm, (cx_c, front_y - 0.10, h - 0.14), (0.14, 0.22, 0.18), bevel=0.015, mat_idx=3)

    # 3. Pitched gable wall triangles + arrayed terracotta roof tiles!
    roof_h = max(1.7, w * 0.34)
    # Triangular gable core prism
    v_fl = bm.verts.new((-hw, front_y, h))
    v_fr = bm.verts.new((hw, front_y, h))
    v_bl = bm.verts.new((-hw, hd, h))
    v_br = bm.verts.new((hw, hd, h))
    v_rl = bm.verts.new((-hw, 0.0, h + roof_h))
    v_rr = bm.verts.new((hw, 0.0, h + roof_h))
    for gface, gm in [((v_fl, v_fr, v_rr, v_rl), 2), ((v_br, v_bl, v_rl, v_rr), 2), ((v_bl, v_fl, v_rl), 0), ((v_fr, v_br, v_rr), 0)]:
        gf = bm.faces.new(gface)
        gf.material_index = gm
        gf.smooth = False

    # Array chunky beveled terracotta tiles along front & back slopes
    slope_len = math.hypot(hd + 0.35, roof_h)
    slope_ang = math.atan2(roof_h, hd + 0.35)
    tile_cols = max(10, int((w + 0.5) / 0.36))
    tile_rows = 7
    tc_w = (w + 0.55) / tile_cols
    tr_d = slope_len / tile_rows
    for side_sgn, tilt in ((-1.0, -slope_ang), (1.0, slope_ang)):
        for rt in range(tile_rows):
            frac = (rt + 0.5) / float(tile_rows)
            ty = side_sgn * (hd + 0.35) * (1.0 - frac)
            tz = h + roof_h * frac + 0.065
            for ct in range(tile_cols):
                tx = -(w + 0.55) * 0.5 + (ct + 0.5) * tc_w
                _append_beveled_box_to_bm(
                    bm,
                    (tx, ty, tz),
                    (tc_w - 0.03, tr_d * 1.06, 0.11),
                    rot=(tilt, 0.0, 0.0),
                    bevel=0.022,
                    mat_idx=2,
                )
    # Ridge cap tiles + Brick chimney
    for ct in range(tile_cols):
        tx = -(w + 0.55) * 0.5 + (ct + 0.5) * tc_w
        _append_beveled_box_to_bm(bm, (tx, 0.0, h + roof_h + 0.11), (tc_w - 0.02, 0.34, 0.16), bevel=0.03, mat_idx=2)

    _append_beveled_box_to_bm(bm, (hw * 0.52, 0.35, h + roof_h * 0.72), (0.64, 0.64, 1.35), bevel=0.02, mat_idx=1)
    _append_beveled_box_to_bm(bm, (hw * 0.52, 0.35, h + roof_h * 0.72 + 0.70), (0.76, 0.76, 0.16), bevel=0.02, mat_idx=5)

    # Blocky Dormer Window on front roof slope with tiny tiled cap
    dm_y, dm_z = -hd * 0.44, h + roof_h * 0.44
    _append_beveled_box_to_bm(bm, (0.0, dm_y, dm_z), (1.08, 1.02, 0.96), bevel=0.02, mat_idx=0)
    _append_beveled_box_to_bm(bm, (0.0, dm_y - 0.52, dm_z - 0.04), (0.76, 0.08, 0.68), bevel=0.015, mat_idx=3)
    _append_beveled_box_to_bm(bm, (0.0, dm_y - 0.565, dm_z - 0.04), (0.58, 0.04, 0.50), bevel=0.0, mat_idx=8)
    _append_beveled_box_to_bm(bm, (0.0, dm_y - 0.59, dm_z - 0.04), (0.05, 0.04, 0.50), bevel=0.0, mat_idx=3)
    _append_beveled_box_to_bm(bm, (0.0, dm_y - 0.59, dm_z - 0.04), (0.58, 0.04, 0.05), bevel=0.0, mat_idx=3)
    _append_beveled_box_to_bm(bm, (-0.34, dm_y - 0.05, dm_z + 0.56), (0.74, 1.24, 0.10), rot=(0.0, 0.38, 0.0), bevel=0.02, mat_idx=2)
    _append_beveled_box_to_bm(bm, (0.34, dm_y - 0.05, dm_z + 0.56), (0.74, 1.24, 0.10), rot=(0.0, -0.38, 0.0), bevel=0.02, mat_idx=2)

    # 4. Recessed Framed Crossbar Windows + Cobalt Louvered Shutters + Flower Boxes
    def _add_window(wx: float, wz: float, is_french: bool = False):
        win_h = 1.68 if is_french else 1.24
        # Protruding outer frame + golden yellow glass cleanly proud of backing + white crossbars
        _append_beveled_box_to_bm(bm, (wx, front_y - 0.04, wz), (1.18, 0.14, win_h + 0.14), bevel=0.02, mat_idx=3)
        _append_beveled_box_to_bm(bm, (wx, front_y - 0.115, wz), (0.90, 0.04, win_h - 0.12), bevel=0.0, mat_idx=8)
        _append_beveled_box_to_bm(bm, (wx, front_y - 0.140, wz), (0.07, 0.04, win_h - 0.10), bevel=0.0, mat_idx=3)
        _append_beveled_box_to_bm(bm, (wx, front_y - 0.140, wz + 0.12), (0.90, 0.04, 0.06), bevel=0.0, mat_idx=3)
        if not is_french:
            # Cobalt-blue louvered shutters (side rails + 4 angled slats each side!)
            for sgn in (-1.0, 1.0):
                sx = wx + sgn * 0.77
                _append_beveled_box_to_bm(bm, (sx, front_y - 0.05, wz), (0.34, 0.09, win_h + 0.04), bevel=0.012, mat_idx=4)
                for li in range(4):
                    lz = wz - win_h * 0.34 + li * (win_h * 0.22)
                    _append_beveled_box_to_bm(bm, (sx, front_y - 0.085, lz), (0.26, 0.045, 0.075), rot=(0.35, 0.0, 0.0), bevel=0.008, mat_idx=4)
            # Chunky flower box + leafy green & bright pink/yellow blocks
            fy_b = front_y - 0.19
            fz_b = wz - win_h * 0.5 - 0.14
            _append_beveled_box_to_bm(bm, (wx, fy_b, fz_b), (1.16, 0.26, 0.22), bevel=0.015, mat_idx=7)
            for bx in (-0.36, -0.12, 0.12, 0.36):
                _append_beveled_box_to_bm(bm, (wx + bx, fy_b - 0.02, fz_b + 0.16), (0.22, 0.18, 0.16), bevel=0.015, mat_idx=11)
                _append_beveled_box_to_bm(bm, (wx + bx, fy_b - 0.05, fz_b + 0.24), (0.11, 0.10, 0.09), bevel=0.01, mat_idx=12 if int(round(bx * 10)) % 2 else 10)

    door_x = -hw * 0.42
    win_right_x = hw * 0.42
    _add_window(win_right_x, 1.56, is_french=False)
    _add_window(door_x, h * 0.73, is_french=False)
    _add_window(win_right_x, h * 0.73, is_french=(door_style == "balcony"))

    # Balcony on upper right for door_style == "balcony"
    if door_style == "balcony":
        by = front_y - 0.42
        bz = h * 0.54
        _append_beveled_box_to_bm(bm, (win_right_x, by, bz), (1.76, 0.84, 0.16), bevel=0.02, mat_idx=5)
        for bx in (win_right_x - 0.62, win_right_x + 0.62):
            _append_beveled_box_to_bm(bm, (bx, by + 0.12, bz - 0.16), (0.20, 0.56, 0.22), bevel=0.015, mat_idx=6)
        # Black wrought-iron balcony rails & vertical pickets
        _append_beveled_box_to_bm(bm, (win_right_x, by - 0.36, bz + 0.78), (1.74, 0.08, 0.07), bevel=0.01, mat_idx=9)
        for pki in range(7):
            pkx = (win_right_x - 0.76) + pki * (1.52 / 6.0)
            _append_beveled_box_to_bm(bm, (pkx, by - 0.36, bz + 0.42), (0.055, 0.055, 0.72), bevel=0.008, mat_idx=9)
        # Balcony flower box
        _append_beveled_box_to_bm(bm, (win_right_x, by - 0.44, bz + 0.52), (0.98, 0.22, 0.18), bevel=0.015, mat_idx=7)
        for fx in (-0.30, 0.0, 0.30):
            _append_beveled_box_to_bm(bm, (win_right_x + fx, by - 0.46, bz + 0.66), (0.20, 0.16, 0.12), bevel=0.015, mat_idx=11)
            _append_beveled_box_to_bm(bm, (win_right_x + fx, by - 0.48, bz + 0.73), (0.11, 0.10, 0.08), bevel=0.01, mat_idx=12)

    # 5. Front Entrance Door, Steps, Wall Lantern (+ Arched Stone Surround)
    if door_style == "arch":
        for si in range(7):
            ang = math.pi * (si / 6.0)
            ax = door_x + math.cos(ang) * 0.72
            az = 1.98 + math.sin(ang) * 0.54
            _append_beveled_box_to_bm(bm, (ax, front_y - 0.08, az), (0.28, 0.24, 0.28), rot=(0.0, ang - math.pi * 0.5, 0.0), bevel=0.02, mat_idx=5 + (si % 2))
        for sgn in (-1.0, 1.0):
            _append_beveled_box_to_bm(bm, (door_x + sgn * 0.72, front_y - 0.06, 1.10), (0.26, 0.22, 1.75), bevel=0.02, mat_idx=5)
        _append_beveled_box_to_bm(bm, (door_x, front_y - 0.04, 2.08), (0.98, 0.10, 0.55), bevel=0.01, mat_idx=8)
    else:
        _append_beveled_box_to_bm(bm, (door_x, front_y - 0.05, 1.24), (1.32, 0.16, 2.20), bevel=0.02, mat_idx=3)

    _append_beveled_box_to_bm(bm, (door_x, front_y - 0.08, 1.18), (1.06, 0.12, 1.98), bevel=0.02, mat_idx=7)
    _append_beveled_box_to_bm(bm, (door_x + 0.36, front_y - 0.16, 1.12), (0.10, 0.10, 0.10), bevel=0.02, mat_idx=10)
    # Stone entry steps
    _append_beveled_box_to_bm(bm, (door_x, front_y - 0.32, 0.16), (1.55, 0.56, 0.18), bevel=0.02, mat_idx=6)
    _append_beveled_box_to_bm(bm, (door_x, front_y - 0.58, 0.06), (1.68, 0.42, 0.12), bevel=0.02, mat_idx=5)
    # Wrought-iron wall sconce lantern beside door
    lx_s = door_x - 0.88 if door_x < 0 else door_x + 0.88
    _append_beveled_box_to_bm(bm, (lx_s, front_y - 0.16, 1.84), (0.10, 0.24, 0.10), bevel=0.01, mat_idx=9)
    _append_beveled_box_to_bm(bm, (lx_s, front_y - 0.24, 1.70), (0.20, 0.20, 0.24), bevel=0.02, mat_idx=8)
    _append_beveled_box_to_bm(bm, (lx_s, front_y - 0.24, 1.85), (0.26, 0.26, 0.08), bevel=0.015, mat_idx=9)

    _finalize_bm_object(bm, f"{name}_Building", mats, h_root)

    if plaque_num is not None:
        from pathlib import Path
        try:
            from assets.character_builder import create_uv_box, make_tex_mat
        except ImportError:
            try:
                from .character_builder import create_uv_box, make_tex_mat
            except ImportError:
                from character_builder import create_uv_box, make_tex_mat
        pq_path = Path(__file__).resolve().parent / "textures" / f"plaque_{int(plaque_num)}.png"
        m_pq = make_tex_mat(f"BD_Plaque_{plaque_num}", pq_path, rough=0.42) if pq_path.exists() else m_gold
        px_l = (door_x + 0.86, front_y - 0.08, 1.92)
        p_rim = create_uv_box(f"{name}_PlaqueRim", (0.52, 0.06, 0.38), (0, 0, 0), m_gold, parent=h_root, bevel=0.01)
        p_rim.location = px_l
        p_face = create_uv_box(f"{name}_PlaqueFace", (0.44, 0.04, 0.30), (0, 0, 0), m_pq, parent=h_root, bevel=0.0)
        p_face.location = (px_l[0], px_l[1] - 0.02, px_l[2])

    return h_root


# ---------------------------------------------------------------------------
# 5. STREET PROPS MATCHING REFERENCE SHEET #4
# ---------------------------------------------------------------------------

def build_iron_streetlamp(
    name: str,
    parent: bpy.types.Object,
    loc: tuple[float, float, float],
    scale: float = 1.0,
    dark_night: bool = False,
) -> bpy.types.Object:
    """Black iron streetlamp with stepped pedestal, scroll bracket arms, and bright glowing yellow lantern cube."""
    bm = bmesh.new()
    _append_beveled_box_to_bm(bm, (0.0, 0.0, 0.12), (0.64, 0.64, 0.24), bevel=0.025, mat_idx=0)
    _append_beveled_box_to_bm(bm, (0.0, 0.0, 0.42), (0.44, 0.44, 0.40), bevel=0.025, mat_idx=0)
    _append_tapered_prism_to_bm(bm, Vector((0, 0, 0.60)), Vector((0, 0, 3.25)), 0.14, 0.085, segments=8, mat_idx=0)
    # Cross-bar + decorative angular scroll brackets
    _append_beveled_box_to_bm(bm, (0.0, 0.0, 2.75), (1.16, 0.12, 0.12), bevel=0.015, mat_idx=0)
    for sgn in (-1.0, 1.0):
        _append_beveled_box_to_bm(bm, (sgn * 0.54, 0.0, 2.75), (0.14, 0.14, 0.20), bevel=0.015, mat_idx=0)
        _append_beveled_box_to_bm(bm, (sgn * 0.28, 0.0, 2.52), (0.34, 0.08, 0.08), rot=(0.0, sgn * 0.72, 0.0), bevel=0.01, mat_idx=0)
    # Glowing lantern housing & finial cap
    _append_beveled_box_to_bm(bm, (0.0, 0.0, 3.30), (0.56, 0.56, 0.10), bevel=0.02, mat_idx=0)
    _append_beveled_box_to_bm(bm, (0.0, 0.0, 3.60), (0.46, 0.46, 0.52), bevel=0.03, mat_idx=1)
    for sx in (-0.23, 0.23):
        for sy in (-0.23, 0.23):
            _append_beveled_box_to_bm(bm, (sx, sy, 3.60), (0.07, 0.07, 0.54), bevel=0.01, mat_idx=0)
    _append_beveled_box_to_bm(bm, (0.0, 0.0, 3.92), (0.62, 0.62, 0.12), bevel=0.02, mat_idx=0)
    _append_beveled_box_to_bm(bm, (0.0, 0.0, 4.08), (0.34, 0.34, 0.22), bevel=0.02, mat_idx=0)

    mats = [
        make_game_plastic_mat("BD_LampIron", PALETTE["charcoal"], rough=0.38, metallic=0.30),
        make_game_plastic_mat("BD_LampGlassGlow", PALETTE["yellow"], rough=0.25, emit_strength=1.55),
    ]
    lamp_obj = _finalize_bm_object(bm, name, mats, parent, loc=loc, scale=(scale, scale, scale))

    pl = bpy.data.lights.new(f"{name}_PtLight", type="POINT")
    pl.energy = 85.0 if dark_night else 38.0
    pl.color = (1.0, 0.88, 0.45)
    pl.use_shadow = False
    plo = bpy.data.objects.new(f"{name}_PtLight", pl)
    bpy.context.collection.objects.link(plo)
    plo.parent = lamp_obj
    plo.location = (0.0, 0.0, 3.60)
    return lamp_obj


def build_orange_park_bench(
    name: str,
    parent: bpy.types.Object,
    loc: tuple[float, float, float],
    yaw: float = 0.0,
) -> bpy.types.Object:
    """Bright terracotta-orange slatted wooden park bench with dark iron legs & armrests."""
    bm = bmesh.new()
    # Black iron left/right frames + armrests + feet
    for sx in (-0.96, 0.96):
        _append_beveled_box_to_bm(bm, (sx, -0.32, 0.22), (0.10, 0.12, 0.44), bevel=0.015, mat_idx=1)
        _append_beveled_box_to_bm(bm, (sx, 0.34, 0.48), (0.10, 0.12, 0.96), rot=(0.14, 0.0, 0.0), bevel=0.015, mat_idx=1)
        _append_beveled_box_to_bm(bm, (sx, 0.02, 0.42), (0.10, 0.72, 0.09), bevel=0.015, mat_idx=1)
        _append_beveled_box_to_bm(bm, (sx, -0.02, 0.64), (0.13, 0.62, 0.09), bevel=0.02, mat_idx=1)
    # 3 crisp seat planks + 3 angled backrest planks with gaps
    for sy in (-0.22, 0.0, 0.22):
        _append_beveled_box_to_bm(bm, (0.0, sy, 0.47), (2.10, 0.17, 0.065), bevel=0.015, mat_idx=0)
    for bi in range(3):
        bz = 0.62 + bi * 0.18
        by = 0.34 + bi * 0.025
        _append_beveled_box_to_bm(bm, (0.0, by, bz), (2.10, 0.065, 0.15), rot=(0.14, 0.0, 0.0), bevel=0.015, mat_idx=0)

    mats = [
        make_game_plastic_mat("BD_BenchOrange", PALETTE["orange"], rough=0.42),
        make_game_plastic_mat("BD_BenchIron", PALETTE["charcoal"], rough=0.40, metallic=0.25),
    ]
    return _finalize_bm_object(bm, name, mats, parent, loc=loc, rot=(0.0, 0.0, yaw))


def build_stone_planter(
    name: str,
    parent: bpy.types.Object,
    loc: tuple[float, float, float],
    shape: str = "round",
    radius: float = 0.92,
    add_flowers: bool = True,
    seed: int = 33,
) -> bpy.types.Object:
    """Round or rectangular stone-brick block planter filled with soil, grass bristles & 5-block flowers."""
    p_root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(p_root)
    p_root.parent = parent
    p_root.location = loc

    bm = bmesh.new()
    if shape == "rect":
        w, d = radius * 2.2, radius * 1.45
        for ci in range(4):
            bx = -w * 0.5 + (ci + 0.5) * (w / 4.0)
            for ey in (-d * 0.5, d * 0.5):
                _append_beveled_box_to_bm(bm, (bx, ey, 0.14), (w / 4.0 - 0.03, 0.24, 0.28), bevel=0.025, mat_idx=ci % 2)
        for ey in (-d * 0.25, d * 0.25):
            for ex in (-w * 0.5, w * 0.5):
                _append_beveled_box_to_bm(bm, (ex, ey, 0.14), (0.24, d * 0.45, 0.28), bevel=0.025, mat_idx=1)
        _append_beveled_box_to_bm(bm, (0.0, 0.0, 0.11), (w - 0.26, d - 0.26, 0.22), bevel=0.01, mat_idx=2)
    else:
        segs = 10
        chord = 2.0 * radius * math.sin(math.pi / segs)
        for ring_i, rz in enumerate((0.12, 0.30)):
            ang_off = (math.pi / segs) if (ring_i % 2 == 1) else 0.0
            for si in range(segs):
                a = ang_off + si * (2.0 * math.pi / segs)
                _append_beveled_box_to_bm(
                    bm,
                    (math.cos(a) * radius, math.sin(a) * radius, rz),
                    (chord - 0.03, 0.24, 0.18),
                    rot=(0.0, 0.0, a + math.pi * 0.5),
                    bevel=0.022,
                    mat_idx=(si + ring_i) % 2,
                )
        _append_tapered_prism_to_bm(bm, Vector((0, 0, 0.02)), Vector((0, 0, 0.30)), radius * 0.88, radius * 0.88, segments=10, mat_idx=2)

    mats = [
        make_game_plastic_mat("BD_PlanterStoneA", PALETTE["cobble_a"], rough=0.48),
        make_game_plastic_mat("BD_PlanterStoneB", PALETTE["cobble_b"], rough=0.46),
        make_game_plastic_mat("BD_SoilPad", PALETTE["soil_brown"], rough=0.55),
    ]
    _finalize_bm_object(bm, f"{name}_StoneRim", mats, p_root)

    if add_flowers:
        scatter_grass_lawn(
            f"{name}_Grass",
            p_root,
            (0.0, 0.0),
            (radius * 1.15, radius * (0.85 if shape == "rect" else 1.15)),
            base_z=0.22 if shape == "rect" else 0.30,
            spacing=0.40,
            include_soil_pad=False,
            seed=seed,
        )
    return p_root


def build_blue_mailbox(
    name: str,
    parent: bpy.types.Object,
    loc: tuple[float, float, float],
    yaw: float = 0.0,
) -> bpy.types.Object:
    """Cobalt-blue rounded-top blocky mailbox with bright yellow side flag."""
    bm = bmesh.new()
    _append_beveled_box_to_bm(bm, (0.0, 0.0, 0.05), (0.34, 0.34, 0.10), bevel=0.02, mat_idx=1)
    _append_beveled_box_to_bm(bm, (0.0, 0.0, 0.54), (0.16, 0.16, 0.94), bevel=0.015, mat_idx=1)
    _append_beveled_box_to_bm(bm, (0.0, 0.0, 1.14), (0.42, 0.58, 0.38), bevel=0.08, mat_idx=0)
    _append_beveled_box_to_bm(bm, (0.0, -0.28, 1.06), (0.32, 0.08, 0.22), bevel=0.015, mat_idx=0)
    _append_beveled_box_to_bm(bm, (0.24, -0.08, 1.18), (0.05, 0.06, 0.30), bevel=0.008, mat_idx=2)
    _append_beveled_box_to_bm(bm, (0.24, -0.02, 1.30), (0.05, 0.16, 0.10), bevel=0.008, mat_idx=2)

    mats = [
        make_game_plastic_mat("BD_MailboxCobalt", PALETTE["cobalt"], rough=0.40),
        make_game_plastic_mat("BD_MailboxPost", PALETTE["charcoal"], rough=0.45),
        make_game_plastic_mat("BD_MailboxFlag", PALETTE["yellow"], rough=0.38),
    ]
    return _finalize_bm_object(bm, name, mats, parent, loc=loc, rot=(0.0, 0.0, yaw))


def build_wooden_crate(
    name: str,
    parent: bpy.types.Object,
    loc: tuple[float, float, float],
    scale: float = 1.0,
    yaw: float = 0.0,
) -> bpy.types.Object:
    """Warm honey-wood diagonal-braced crate matching Reference #4."""
    bm = bmesh.new()
    _append_beveled_box_to_bm(bm, (0.0, 0.0, 0.38), (0.72, 0.72, 0.72), bevel=0.02, mat_idx=0)
    for sx in (-0.34, 0.34):
        for sy in (-0.34, 0.34):
            _append_beveled_box_to_bm(bm, (sx, sy, 0.38), (0.10, 0.10, 0.76), bevel=0.015, mat_idx=1)
    for pz in (0.06, 0.70):
        for sy in (-0.34, 0.34):
            _append_beveled_box_to_bm(bm, (0.0, sy, pz), (0.76, 0.10, 0.10), bevel=0.015, mat_idx=1)
        for sx in (-0.34, 0.34):
            _append_beveled_box_to_bm(bm, (sx, 0.0, pz), (0.10, 0.76, 0.10), bevel=0.015, mat_idx=1)
    # Diagonal braces on front & sides
    _append_beveled_box_to_bm(bm, (0.0, -0.35, 0.38), (0.08, 0.08, 0.76), rot=(0.0, 0.78, 0.0), bevel=0.01, mat_idx=1)
    _append_beveled_box_to_bm(bm, (0.35, 0.0, 0.38), (0.08, 0.08, 0.76), rot=(0.78, 0.0, 0.0), bevel=0.01, mat_idx=1)

    mats = [
        make_game_plastic_mat("BD_CrateBody", PALETTE["wood_crate"], rough=0.46),
        make_game_plastic_mat("BD_CrateTrim", PALETTE["wood_door"], rough=0.44),
    ]
    return _finalize_bm_object(bm, name, mats, parent, loc=loc, rot=(0.0, 0.0, yaw), scale=(scale, scale, scale))


def build_trash_bin(
    name: str,
    parent: bpy.types.Object,
    loc: tuple[float, float, float],
    yaw: float = 0.0,
) -> bpy.types.Object:
    """Charcoal tapered square trash bin matching Reference #4."""
    bm = bmesh.new()
    _append_tapered_prism_to_bm(bm, Vector((0, 0, 0.0)), Vector((0, 0, 0.62)), 0.24, 0.31, segments=4, mat_idx=0)
    _append_beveled_box_to_bm(bm, (0.0, 0.0, 0.64), (0.48, 0.48, 0.09), rot=(0.0, 0.0, math.pi * 0.25), bevel=0.015, mat_idx=0)
    mats = [make_game_plastic_mat("BD_TrashBinDark", PALETTE["charcoal"], rough=0.42)]
    return _finalize_bm_object(bm, name, mats, parent, loc=loc, rot=(0.0, 0.0, yaw))
