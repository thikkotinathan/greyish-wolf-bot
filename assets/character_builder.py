"""Modular Blender 4.x/5.x Roblox R6/R15 character builder (Greyish-wolf + Human Townspeople)."""

from __future__ import annotations

import json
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


def make_pbr_mat(
    name: str,
    rgba: tuple[float, float, float, float],
    rough: float = 0.80,
    metallic: float = 0.0,
    emit_strength: float = 0.0,
    specular: float = 0.14,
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
    if emit_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = rgba
        bsdf.inputs["Emission Strength"].default_value = emit_strength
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

    nt.links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    _MAT_CACHE[name] = mat
    return mat


def create_uv_box(
    name: str,
    size_xyz: tuple[float, float, float],
    center_offset: tuple[float, float, float],
    mat: bpy.types.Material | None,
    parent: bpy.types.Object | None = None,
    bevel: float = 0.032,
    atlas_3x2: bool = False,
) -> bpy.types.Object:
    """Create a beveled box mesh with deterministic upright UVs per face."""
    sx, sy, sz = size_xyz
    ox, oy, oz = center_offset
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 8 corners relative to center_offset
    v000 = bm.verts.new((ox - hx, oy - hy, oz - hz))
    v100 = bm.verts.new((ox + hx, oy - hy, oz - hz))
    v110 = bm.verts.new((ox + hx, oy + hy, oz - hz))
    v010 = bm.verts.new((ox - hx, oy + hy, oz - hz))
    v001 = bm.verts.new((ox - hx, oy - hy, oz + hz))
    v101 = bm.verts.new((ox + hx, oy - hy, oz + hz))
    v111 = bm.verts.new((ox + hx, oy + hy, oz + hz))
    v011 = bm.verts.new((ox - hx, oy + hy, oz + hz))

    # Each face listed CCW from outside, with bottom-left -> bottom-right -> top-right -> top-left
    faces_spec = [
        ("front",  (v000, v100, v101, v001), (0, 0)),  # -Y: viewer left=-X, right=+X
        ("back",   (v110, v010, v011, v111), (1, 0)),  # +Y: viewer left=+X, right=-X
        ("left",   (v100, v110, v111, v101), (2, 0)),  # +X: Wait! Looking from +X toward -X: left is -Y (v100), right is +Y (v110)!
        ("right",  (v010, v000, v001, v011), (0, 1)),  # -X: looking from -X toward +X: left is +Y (v010), right is -Y (v000)!
        ("top",    (v001, v101, v111, v011), (1, 1)),  # +Z
        ("bottom", (v010, v110, v100, v000), (2, 1)),  # -Z
    ]

    pad = 0.004
    for _, verts, (col, row) in faces_spec:
        f = bm.faces.new(verts)
        if atlas_3x2:
            u0 = col / 3.0 + pad
            u1 = (col + 1) / 3.0 - pad
            # PIL row 0 is top half (v in [0.5, 1.0]), row 1 is bottom half (v in [0.0, 0.5])
            v0 = (1 - row) * 0.5 + pad
            v1 = (2 - row) * 0.5 - pad
        else:
            u0, u1, v0, v1 = pad, 1.0 - pad, pad, 1.0 - pad
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    if bevel > 0.0:
        bev = obj.modifiers.new(name="Bevel", type="BEVEL")
        bev.width = bevel
        bev.segments = 2
        bev.limit_method = "ANGLE"
    if parent:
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
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    elif kind == "cyl":
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.5, depth=1.0, location=loc, rotation=rot)
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.5, radius2=0.04, depth=1.0, location=loc, rotation=rot)
    elif kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.5, location=loc, rotation=rot)
    elif kind == "torus":
        bpy.ops.mesh.primitive_torus_add(
            major_segments=28,
            minor_segments=10,
            major_radius=0.5,
            minor_radius=0.06,
            location=loc,
            rotation=rot,
        )
    else:
        raise ValueError(f"Unknown primitive kind: {kind}")

    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    if mat:
        obj.data.materials.append(mat)
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    if bevel > 0.0:
        bev = obj.modifiers.new(name="Bevel", type="BEVEL")
        bev.width = bevel
        bev.segments = 2
        bev.limit_method = "ANGLE"
    if parent:
        obj.parent = parent
    return obj


def create_roblox_cylindrical_head(
    name: str,
    skin_rgba: tuple[float, float, float, float],
    parent: bpy.types.Object,
    face_atlas_meta: dict,
    radius: float = 0.335,
    height: float = 0.62,
) -> tuple[bpy.types.Object, bpy.types.ShaderNodeMapping]:
    """Build smooth beveled cylindrical Roblox head + conforming curved 2D face decal shell."""
    # Profile from bottom center to top center with smooth Roblox top/bottom bevels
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
    m_skin = make_pbr_mat(f"{name}_Skin", skin_rgba, rough=0.80, specular=0.14)
    head_obj.data.materials.append(m_skin)

    # Conforming curved 2D face decal shell on front -Y arc (-48 deg .. +48 deg around -pi/2)
    bm_f = bmesh.new()
    uv_layer = bm_f.loops.layers.uv.new("UVMap")
    nx, nz = 12, 6
    r_decal = radius + 0.004
    z0, z1 = 0.13, 0.52
    a0 = math.radians(-142.0)
    a1 = math.radians(-38.0)

    grid = []
    for iz in range(nz + 1):
        vz = iz / float(nz)
        z = z0 + (z1 - z0) * vz
        row = []
        for ix in range(nx + 1):
            ux = ix / float(nx)
            ang = a0 + (a1 - a0) * ux
            row.append(bm_f.verts.new((r_decal * math.cos(ang), r_decal * math.sin(ang), z)))
        grid.append(row)

    for iz in range(nz):
        for ix in range(nx):
            v00 = grid[iz][ix]
            v10 = grid[iz][ix + 1]
            v11 = grid[iz + 1][ix + 1]
            v01 = grid[iz + 1][ix]
            f = bm_f.faces.new((v00, v10, v11, v01))
            f.smooth = True
            u_a = 0.015 + 0.97 * (ix / float(nx))
            u_b = 0.015 + 0.97 * ((ix + 1) / float(nx))
            v_a = 0.015 + 0.97 * (iz / float(nz))
            v_b = 0.015 + 0.97 * ((iz + 1) / float(nz))
            for loop, uv in zip(f.loops, [(u_a, v_a), (u_b, v_a), (u_b, v_b), (u_a, v_b)]):
                loop[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
    decal_mesh = bpy.data.meshes.new(f"{name}_FaceDecalMesh")
    bm_f.to_mesh(decal_mesh)
    bm_f.free()

    decal_obj = bpy.data.objects.new(f"{name}_FaceDecal", decal_mesh)
    bpy.context.collection.objects.link(decal_obj)
    decal_obj.parent = parent
    # Prevent decal shell from casting dark shadow onto skin beneath
    decal_obj.visible_shadow = False

    # Per-character face decal material with Mapping node for instant expression keyframing
    mat_face = bpy.data.materials.new(name=f"{name}_FaceDecalMat")
    if mat_face.node_tree is None:
        mat_face.use_nodes = True
    nt = mat_face.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.80
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.10

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.vector_type = "POINT"
    cols = face_atlas_meta["cols"]
    rows = face_atlas_meta["rows"]
    mp.inputs["Scale"].default_value = (1.0 / cols, 1.0 / rows, 1.0)
    neutral = face_atlas_meta["expressions"]["neutral"]
    mp.inputs["Location"].default_value = (neutral["u_offset"], neutral["v_offset"], 0.0)

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_image_cached(FACES_DIR / "face_atlas.png")
    tex.extension = "CLIP"

    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    decal_obj.data.materials.append(mat_face)
    return head_obj, mp


def _add_spiky_hair(
    name: str,
    head: bpy.types.Object,
    mat_primary: bpy.types.Material,
    mat_secondary: bpy.types.Material | None = None,
    cover_forehead: bool = True,
):
    """Layered messy Roblox spiky hair with crown cap + angled 3D spikes."""
    # Back/top skull cap
    add_primitive_part(
        f"{name}_HairCap",
        "sphere",
        loc=(0.0, 0.03, 0.48),
        scale=(0.76, 0.75, 0.54),
        rot=(math.radians(-10), 0, 0),
        mat=mat_primary,
        parent=head,
        smooth=True,
    )
    # Back nape cover (smooth curved cylinder hugging back of head)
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

    # Multi-layered 3D spiky strands (back, sides, top, and forehead bangs)
    spikes = [
        # (loc, scale, rot_deg, use_secondary)
        # Crown / top messy spikes
        ((-0.14, 0.05, 0.65), (0.20, 0.22, 0.30), (-18, 22, 10), False),
        ((0.02, 0.06, 0.68), (0.22, 0.24, 0.34), (-22, -8, -5), True),
        ((0.18, 0.04, 0.64), (0.20, 0.22, 0.29), (-15, -24, -12), False),
        ((-0.24, 0.14, 0.58), (0.18, 0.20, 0.28), (18, 34, 25), False),
        ((0.24, 0.14, 0.58), (0.18, 0.20, 0.28), (18, -34, -25), True),
        # Back spikes
        ((-0.15, 0.30, 0.49), (0.20, 0.20, 0.30), (55, 18, 0), False),
        ((0.0, 0.32, 0.51), (0.22, 0.22, 0.32), (58, 0, 0), False),
        ((0.16, 0.30, 0.49), (0.20, 0.20, 0.30), (55, -18, 0), True),
        # Side temple spikes framing ears/cheeks
        ((-0.33, -0.02, 0.44), (0.15, 0.17, 0.28), (0, 128, -18), False),
        ((0.33, -0.02, 0.44), (0.15, 0.17, 0.28), (0, -128, 18), False),
        ((-0.30, -0.14, 0.48), (0.14, 0.15, 0.24), (-125, 42, 0), True),
        ((0.30, -0.14, 0.48), (0.14, 0.15, 0.24), (-125, -42, 0), False),
    ]
    if cover_forehead:
        # Messy curved bangs dipping neatly over upper forehead/brows without hiding eyes
        spikes.extend([
            ((-0.21, -0.26, 0.51), (0.15, 0.15, 0.24), (-142, 16, 10), False),
            ((-0.09, -0.30, 0.49), (0.16, 0.15, 0.25), (-148, 8, 5), False),
            ((0.02, -0.30, 0.48), (0.17, 0.15, 0.26), (-150, -6, -4), True),
            ((0.15, -0.27, 0.50), (0.15, 0.15, 0.24), (-142, -16, -10), False),
            ((0.24, -0.22, 0.52), (0.14, 0.14, 0.22), (-134, -26, -16), False),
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
    m_hair = make_pbr_mat(f"{name}_Hair", hair_rgba, rough=0.84, specular=0.12)

    if hair_style == "two_tone_messy":
        m_blonde = make_pbr_mat(f"{name}_HairBlonde", (0.94, 0.78, 0.34, 1.0), rough=0.82, specular=0.12)
        _add_spiky_hair(name, head, m_hair, mat_secondary=m_blonde, cover_forehead=True)

    elif hair_style == "spiky":
        _add_spiky_hair(name, head, m_hair, cover_forehead=True)

    elif hair_style == "brown_bob":
        add_primitive_part(f"{name}_BobTop", "sphere", (0, 0.03, 0.46), (0.76, 0.75, 0.52), (0, 0, 0), m_hair, head)
        add_primitive_part(f"{name}_BobBack", "cyl", (0, 0.12, 0.28), (0.74, 0.56, 0.46), (0, 0, 0), m_hair, head, bevel=0.05)
        add_primitive_part(f"{name}_BobSideL", "sphere", (0.29, -0.02, 0.28), (0.24, 0.54, 0.54), (0, 0, 0.1), m_hair, head)
        add_primitive_part(f"{name}_BobSideR", "sphere", (-0.29, -0.02, 0.28), (0.24, 0.54, 0.54), (0, 0, -0.1), m_hair, head)
        add_primitive_part(f"{name}_BobBangL", "sphere", (-0.13, -0.22, 0.53), (0.38, 0.22, 0.16), (0.25, 0, 0.12), m_hair, head)
        add_primitive_part(f"{name}_BobBangR", "sphere", (0.13, -0.22, 0.53), (0.38, 0.22, 0.16), (0.25, 0, -0.12), m_hair, head)
        add_primitive_part(f"{name}_BobBangC", "sphere", (0.0, -0.24, 0.54), (0.30, 0.20, 0.14), (0.22, 0, 0), m_hair, head)

    elif hair_style == "mom_rollers":
        # Curly voluminous hair + cute pink/mint hair rollers!
        for k, (px, py, pz, r) in enumerate([
            (0, 0.05, 0.56, 0.34), (-0.28, 0.10, 0.44, 0.26), (0.28, 0.10, 0.44, 0.26),
            (-0.26, 0.24, 0.26, 0.25), (0.26, 0.24, 0.26, 0.25), (0, 0.28, 0.34, 0.32),
        ]):
            add_primitive_part(f"{name}_Curl_{k}", "sphere", (px, py, pz), (r * 1.4, r * 1.4, r * 1.4), (0, 0, 0), m_hair, head)
        m_roll_pink = make_pbr_mat("RollerPink", (0.96, 0.42, 0.66, 1.0), rough=0.78, specular=0.14)
        m_roll_mint = make_pbr_mat("RollerMint", (0.38, 0.88, 0.78, 1.0), rough=0.78, specular=0.14)
        for ri, (rx, ry, rz, rrot, rm) in enumerate([
            (-0.18, -0.18, 0.62, (0, 1.35, 0.4), m_roll_pink),
            (0.16, -0.18, 0.63, (0, 1.35, -0.4), m_roll_mint),
            (0.0, -0.24, 0.59, (0, 1.57, 0.0), m_roll_pink),
            (-0.34, 0.02, 0.50, (1.2, 0.2, 0.2), m_roll_mint),
            (0.34, 0.02, 0.50, (1.2, -0.2, -0.2), m_roll_pink),
        ]):
            add_primitive_part(f"{name}_Roller_{ri}", "cyl", (rx, ry, rz), (0.14, 0.14, 0.22), rrot, rm, head, bevel=0.015)

    elif hair_style == "bacon_swept":
        add_primitive_part(f"{name}_BaconCap", "sphere", (0, 0.04, 0.47), (0.74, 0.74, 0.46), (0, 0, 0), m_hair, head)
        for bi, (bx, by, bz, bang) in enumerate([
            (-0.24, 0.10, 0.44, (0.2, 0.4, 0.2)),
            (0.24, 0.10, 0.44, (0.2, -0.4, -0.2)),
            (-0.12, -0.22, 0.54, (-0.35, 0.25, 0.3)),
            (0.14, -0.22, 0.54, (-0.35, -0.25, -0.3)),
            (0.0, 0.26, 0.35, (0.25, 0, 0)),
        ]):
            add_primitive_part(f"{name}_Bacon_{bi}", "cube", (bx, by, bz), (0.28, 0.32, 0.22), bang, m_hair, head, bevel=0.05)

    elif hair_style == "sun_hat":
        _add_human_hair(name, head, "brown_bob", hair_rgba)
        m_straw = make_pbr_mat("StrawHat", (0.94, 0.82, 0.54, 1.0), rough=0.86, specular=0.10)
        m_ribbon = make_pbr_mat("HatRibbon", (0.92, 0.32, 0.42, 1.0), rough=0.82, specular=0.12)
        add_primitive_part(f"{name}_SunBrim", "cyl", (0, 0, 0.54), (1.35, 1.35, 0.045), (0, 0, 0), m_straw, head, bevel=0.015)
        add_primitive_part(f"{name}_SunBand", "cyl", (0, 0, 0.59), (0.76, 0.76, 0.08), (0, 0, 0), m_ribbon, head)
        add_primitive_part(f"{name}_SunCrown", "cyl", (0, 0, 0.69), (0.72, 0.72, 0.20), (0, 0, 0), m_straw, head, bevel=0.03)

    elif hair_style == "cap_hair":
        _add_spiky_hair(name, head, m_hair, cover_forehead=False)
        m_cap = make_pbr_mat(f"{name}_Cap", (0.16, 0.38, 0.86, 1.0), rough=0.82, specular=0.12)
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
    """Build the recurring Greyish-wolf Roblox protagonist matching the exact Visual Bible."""
    face_meta = json.loads((FACES_DIR / "face_atlas.json").read_text(encoding="utf-8"))
    # Warm peach/fair skin in linear RGB (maps cleanly to ~#F3C7A9 in sRGB without highlight washout)
    skin_rgba = (0.85, 0.54, 0.38, 1.0)

    root, pelvis, torso, head, arm_l, arm_r, leg_l, leg_r = _assemble_rig_skeleton(name, scale)

    m_torso = make_tex_mat(f"{name}_JacketTorso", TEX_DIR / "gw_torso.png", rough=0.82)
    m_arm_l = make_tex_mat(f"{name}_JacketArmL", TEX_DIR / "gw_arm_left.png", rough=0.82)
    m_arm_r = make_tex_mat(f"{name}_JacketArmR", TEX_DIR / "gw_arm_right.png", rough=0.82)
    m_leg = make_tex_mat(f"{name}_PlaidShortsLegs", TEX_DIR / "gw_leg.png", rough=0.84)

    # Beveled blocky Roblox torso, arms, legs
    create_uv_box(f"{name}_TorsoMesh", (0.84, 0.44, 0.88), (0, 0, 0.44), m_torso, torso, bevel=0.036, atlas_3x2=True)
    create_uv_box(f"{name}_ArmLMesh", (0.38, 0.40, 0.86), (0, 0, -0.37), m_arm_l, arm_l, bevel=0.036, atlas_3x2=True)
    create_uv_box(f"{name}_ArmRMesh", (0.38, 0.40, 0.86), (0, 0, -0.37), m_arm_r, arm_r, bevel=0.036, atlas_3x2=True)
    create_uv_box(f"{name}_LegLMesh", (0.39, 0.41, 0.88), (0, 0, -0.44), m_leg, leg_l, bevel=0.032, atlas_3x2=False)
    create_uv_box(f"{name}_LegRMesh", (0.39, 0.41, 0.88), (0, 0, -0.44), m_leg, leg_r, bevel=0.032, atlas_3x2=False)

    # Cylindrical beveled Roblox head + dynamic 2D decal face
    _, face_mapping = create_roblox_cylindrical_head(name, skin_rgba, head, face_meta)

    # 1) Thick black ribbed neck gaiter/scarf wrapped snugly around lower chin/neck
    m_gaiter = make_pbr_mat(f"{name}_Gaiter", (0.055, 0.058, 0.072, 1.0), rough=0.88, specular=0.10)
    add_primitive_part(f"{name}_GaiterBase", "cyl", (0, 0, 0.055), (0.71, 0.71, 0.16), (0, 0, 0), m_gaiter, head, bevel=0.02)
    for ri, rz in enumerate([0.00, 0.038, 0.076, 0.114]):
        add_primitive_part(f"{name}_GaiterRib_{ri}", "torus", (0, 0, rz), (0.71, 0.71, 0.45), (0, 0, 0), m_gaiter, head)

    # 2) Messy layered jet-black spiky hair covering forehead/brows
    m_jet_hair = make_pbr_mat(f"{name}_JetHair", (0.03, 0.032, 0.04, 1.0), rough=0.84, specular=0.12)
    _add_spiky_hair(name, head, m_jet_hair, cover_forehead=True)

    # 3) Silver-rimmed aviator/ski goggles resting snugly on top of front hair (clean non-glare Roblox matte-satin)
    m_silver = make_pbr_mat(f"{name}_SilverMetal", (0.64, 0.67, 0.72, 1.0), rough=0.55, metallic=0.25, specular=0.25)
    m_lens = make_pbr_mat(f"{name}_GoggleLens", (0.05, 0.06, 0.09, 1.0), rough=0.45, metallic=0.0, specular=0.22)
    m_strap = make_pbr_mat(f"{name}_GoggleStrap", (0.05, 0.05, 0.07, 1.0), rough=0.86, specular=0.10)

    goggles = bpy.data.objects.new(f"{name}_Goggles", None)
    bpy.context.collection.objects.link(goggles)
    goggles.parent = head
    goggles.location = (0, -0.04, 0.55)
    goggles.rotation_euler = (math.radians(8), 0, 0)

    # Elastic strap hugging crown
    add_primitive_part(f"{name}_GoggleStrap", "cyl", (0, 0.04, 0.0), (0.70, 0.70, 0.06), (0, 0, 0), m_strap, goggles, bevel=0.01)
    # Silver dual aviator/ski frames + bridge + dark glossy smoked lenses
    for side, gx in [("L", 0.145), ("R", -0.145)]:
        add_primitive_part(f"{name}_GogFrame_{side}", "cube", (gx, -0.32, 0.0), (0.24, 0.08, 0.145), (0, 0, math.radians(-14 if gx > 0 else 14)), m_silver, goggles, bevel=0.032)
        add_primitive_part(f"{name}_GogLens_{side}", "cube", (gx, -0.345, 0.0), (0.195, 0.055, 0.105), (0, 0, math.radians(-14 if gx > 0 else 14)), m_lens, goggles, bevel=0.022)
    add_primitive_part(f"{name}_GogBridge", "cube", (0, -0.34, 0.01), (0.12, 0.065, 0.05), (0, 0, 0), m_silver, goggles, bevel=0.015)

    # 4) Silver-and-black over-ear headphones on sides of head
    hp = bpy.data.objects.new(f"{name}_Headphones", None)
    bpy.context.collection.objects.link(hp)
    hp.parent = head
    hp.location = (0, 0.02, 0.35)

    # Smooth curved headband arch arching tightly over the hair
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
        "face_mapping": face_mapping,
        "face_atlas_meta": face_meta,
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
    """Strictly 100% human Roblox R6/R15 character builder (no monsters/animals)."""
    cfg = dict(HUMAN_PRESETS.get(preset, HUMAN_PRESETS["townsperson"]))
    if overrides:
        cfg.update(overrides)

    face_meta = json.loads((FACES_DIR / "face_atlas.json").read_text(encoding="utf-8"))
    skin_rgba = tuple(cfg["skin_rgba"])
    root, pelvis, torso, head, arm_l, arm_r, leg_l, leg_r = _assemble_rig_skeleton(name, cfg.get("scale", 1.0))

    m_skin = make_pbr_mat(f"{name}_Skin", skin_rgba, rough=0.80, specular=0.14)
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
            # Short sleeve upper + skin lower arm
            create_uv_box(f"{name}_Sleeve{side}", (0.39, 0.41, 0.32), (0, 0, -0.10), m_torso, arm_parent, bevel=0.032)
            create_uv_box(f"{name}_Arm{side}Mesh", (0.37, 0.39, 0.58), (0, 0, -0.52), m_skin, arm_parent, bevel=0.034)
        else:
            create_uv_box(f"{name}_Arm{side}Mesh", (0.38, 0.40, 0.72), (0, 0, -0.30), m_arm, arm_parent, bevel=0.035)
            create_uv_box(f"{name}_Hand{side}", (0.34, 0.34, 0.16), (0, 0, -0.73), m_skin, arm_parent, bevel=0.03)

    create_uv_box(f"{name}_LegLMesh", (0.39, 0.41, 0.88), (0, 0, -0.44), m_leg, leg_l, bevel=0.032)
    create_uv_box(f"{name}_LegRMesh", (0.39, 0.41, 0.88), (0, 0, -0.44), m_leg, leg_r, bevel=0.032)

    _, face_mapping = create_roblox_cylindrical_head(name, skin_rgba, head, face_meta)
    _add_human_hair(name, head, cfg["hair_style"], tuple(cfg["hair_rgba"]))

    if cfg.get("hat") == "tophat":
        m_hat = make_pbr_mat("TopHatBlack", (0.08, 0.08, 0.10, 1.0), rough=0.82, specular=0.12)
        m_band = make_pbr_mat("TopHatGold", (0.96, 0.76, 0.16, 1.0), rough=0.68, metallic=0.15, specular=0.18)
        add_primitive_part(f"{name}_HatBrim", "cyl", (0, 0, 0.62), (0.96, 0.96, 0.06), (0, 0, 0), m_hat, head, bevel=0.01)
        add_primitive_part(f"{name}_HatBand", "cyl", (0, 0, 0.69), (0.64, 0.64, 0.09), (0, 0, 0), m_band, head)
        add_primitive_part(f"{name}_HatTop", "cyl", (0, 0, 0.88), (0.62, 0.62, 0.34), (0, 0, 0), m_hat, head, bevel=0.02)

    if cfg.get("glasses"):
        m_gl = make_pbr_mat("GlassesRim", (0.10, 0.10, 0.13, 1.0), rough=0.25, metallic=0.4)
        for side, gx in [("L", 0.12), ("R", -0.12)]:
            add_primitive_part(f"{name}_Glass_{side}", "torus", (gx, -0.35, 0.37), (0.16, 0.05, 0.15), (math.pi * 0.5, 0, 0), m_gl, head)
        add_primitive_part(f"{name}_GlassBridge", "cube", (0, -0.35, 0.37), (0.09, 0.03, 0.025), (0, 0, 0), m_gl, head)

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
        "face_mapping": face_mapping,
        "face_atlas_meta": face_meta,
        "prop": None,
    }


def set_face_expression(rig: dict, frame: int, expr: str):
    """Keyframe dynamic 2D Roblox decal expression swap on exact frame (CONSTANT interpolation)."""
    meta = rig["face_atlas_meta"]["expressions"]
    if expr not in meta:
        expr = "neutral"
    info = meta[expr]
    mp = rig["face_mapping"]
    prev_interp = bpy.context.preferences.edit.keyframe_new_interpolation_type
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "CONSTANT"
    mp.inputs["Location"].default_value = (info["u_offset"], info["v_offset"], 0.0)
    mp.inputs["Location"].keyframe_insert("default_value", frame=frame)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = prev_interp
