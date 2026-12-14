"""CC0 PBR Texture & 3D .blend Asset Sourcer + Local Library Manager (assets/library/)."""

from __future__ import annotations

import json
import math
import os
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np

ASSETS_DIR = Path(__file__).resolve().parent
LIBRARY_DIR = ASSETS_DIR / "library"
LIB_TEX_DIR = LIBRARY_DIR / "textures"
LIB_MOD_DIR = LIBRARY_DIR / "models"
MANIFEST_PATH = LIBRARY_DIR / "manifest.json"

USER_AGENT = "GreyishWolfAssetSourcer/2.0 (+https://github.com/thikkotinathan/greyish-wolf-bot)"
MIN_FREE_DISK_GB = 2.0
MAX_BLEND_BYTES = 12 * 1024 * 1024

# Curated primary CC0 Poly Haven candidates + category fallback search terms
PBR_SLOT_SPECS: dict[str, dict[str, Any]] = {
    "cobblestone": {
        "candidates": ["cobblestone_05", "cobblestone_floor_04", "cobblestone_large_01"],
        "categories": ["cobblestone"],
        "fallback_rgb": (152, 158, 170),
        "mode": "cobble",
    },
    "asphalt": {
        "candidates": ["asphalt_02", "asphalt_04", "asphalt_pit_lane"],
        "categories": ["asphalt", "road"],
        "fallback_rgb": (64, 68, 76),
        "mode": "asphalt",
    },
    "plaster": {
        "candidates": ["plastered_wall_04", "painted_plaster_wall", "plaster_grey_04"],
        "categories": ["plaster", "plaster-concrete"],
        "fallback_rgb": (222, 218, 206),
        "mode": "plaster",
    },
    "concrete": {
        "candidates": ["concrete_wall_008", "concrete_layers_02", "clean_concrete"],
        "categories": ["concrete", "plaster-concrete"],
        "fallback_rgb": (176, 178, 182),
        "mode": "concrete",
    },
    "wood": {
        "candidates": ["wood_plank_wall", "plywood", "oak_veneer_01", "wood_table_001"],
        "categories": ["wood", "raw wood"],
        "fallback_rgb": (156, 104, 58),
        "mode": "wood",
    },
    "fabric": {
        "candidates": ["fabric_pattern_07", "denim_fabric", "coarse_linen"],
        "categories": ["fabric", "cotton", "woven"],
        "fallback_rgb": (182, 184, 190),
        "mode": "fabric",
    },
    "grass": {
        "candidates": ["grass_medium_01", "forrest_ground_01", "meadow_grass_01"],
        "categories": ["terrain", "natural"],
        "fallback_rgb": (78, 156, 72),
        "mode": "grass",
    },
}

MODEL_SLOT_SPECS: dict[str, dict[str, Any]] = {
    "alarm_clock": {
        "candidates": ["alarm_clock_01"],
        "license": "CC0",
        "source": "PolyHaven",
    },
    "wooden_chair": {
        "candidates": ["GreenChair_01", "SchoolChair_01", "WoodenChair_01"],
        "license": "CC0",
        "source": "PolyHaven",
    },
    "wooden_table": {
        "candidates": ["WoodenTable_01", "WoodenTable_02"],
        "license": "CC0",
        "source": "PolyHaven",
    },
    "coffee_table": {
        "candidates": ["CoffeeTable_01", "WoodenTable_03"],
        "license": "CC0",
        "source": "PolyHaven",
    },
}


def _http_get_json(url: str, timeout: int = 5) -> dict[str, Any] | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def _http_download(url: str, dest: Path, timeout: int = 10) -> bool:
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".part")
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=timeout) as resp, open(tmp, "wb") as f:
            shutil.copyfileobj(resp, f)
        if tmp.stat().st_size < 128:
            tmp.unlink(missing_ok=True)
            return False
        tmp.replace(dest)
        return True
    except Exception:
        return False


def _has_disk_headroom(min_gb: float = MIN_FREE_DISK_GB) -> bool:
    try:
        free_gb = shutil.disk_usage(ASSETS_DIR).free / float(1024 ** 3)
        return free_gb >= min_gb
    except Exception:
        return True


def _height_to_normal_rgb(height: np.ndarray, strength: float = 2.6) -> np.ndarray:
    """Convert seamless scalar heightfield [0..1] into OpenGL tangent-space Normal map RGB uint8."""
    dy = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    dx = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    nx = -dx * strength
    ny = -dy * strength
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack([(nx * inv * 0.5 + 0.5), (ny * inv * 0.5 + 0.5), (nz * inv * 0.5 + 0.5)], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def _generate_procedural_pbr_set(slot: str, out_dir: Path) -> dict[str, str]:
    """Deterministic seamless 512x512 Diffuse + Normal + Roughness + AO offline fallback maps."""
    from PIL import Image, ImageFilter

    out_dir.mkdir(parents=True, exist_ok=True)
    spec = PBR_SLOT_SPECS.get(slot, {})
    base_rgb = np.array(spec.get("fallback_rgb", (160, 160, 165)), dtype=np.float32)
    mode = str(spec.get("mode", "plaster"))
    size = 512
    rng = np.random.default_rng(sum(ord(c) for c in slot) + 42)
    yy, xx = np.mgrid[0:size, 0:size]
    u = xx / float(size)
    v = yy / float(size)

    coarse = rng.normal(0.0, 1.0, (size // 4, size // 4)).astype(np.float32)
    coarse_up = np.array(Image.fromarray(np.clip((coarse * 0.25 + 0.5) * 255, 0, 255).astype(np.uint8)).resize((size, size), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
    fine = rng.uniform(-0.5, 0.5, (size, size)).astype(np.float32)

    if mode == "cobble":
        # Staggered stone paver grid with beveled mortar grooves
        rows, cols = 6, 6
        fy = v * rows
        row_idx = np.floor(fy)
        fx = u * cols + (row_idx % 2) * 0.5
        du = np.abs((fx % 1.0) - 0.5) * 2.0
        dv = np.abs((fy % 1.0) - 0.5) * 2.0
        edge = np.maximum(du ** 3.2, dv ** 3.2)
        h = np.clip(1.0 - edge * 0.85, 0.05, 1.0) * (0.85 + 0.15 * coarse_up)
        rough_map = np.clip(0.62 + (1.0 - h) * 0.30 + fine * 0.06, 0.35, 0.96)
        ao_map = np.clip(0.45 + 0.55 * h, 0.25, 1.0)
        albedo = np.clip(base_rgb[None, None, :] * (0.65 + 0.38 * h[:, :, None] + fine[:, :, None] * 0.05), 0, 255)
    elif mode == "wood":
        # Rich horizontal oak plank boards with grain fibers + bevel seams
        grain = np.sin((v * 24.0 + coarse_up * 2.8) * math.pi * 2.0) * 0.5 + 0.5
        plank_seam = ((v * 5.0) % 1.0)
        seam_mask = np.clip(np.minimum(plank_seam, 1.0 - plank_seam) * 26.0, 0.0, 1.0)
        h = np.clip((0.55 + 0.35 * grain + 0.10 * fine) * seam_mask, 0.05, 1.0)
        rough_map = np.clip(0.36 + (1.0 - grain) * 0.18 + (1.0 - seam_mask) * 0.32, 0.30, 0.92)
        ao_map = np.clip(0.55 + 0.45 * seam_mask * (0.7 + 0.3 * grain), 0.35, 1.0)
        albedo = np.clip(base_rgb[None, None, :] * (0.76 + 0.28 * grain[:, :, None]) * (0.55 + 0.45 * seam_mask[:, :, None]), 0, 255)
    elif mode == "fabric":
        # Tight woven cloth twill + thread micro-relief
        weave_x = np.sin(u * 128.0 * math.pi)
        weave_y = np.sin(v * 128.0 * math.pi)
        weave = np.maximum(weave_x, weave_y) * 0.5 + 0.5
        h = np.clip(0.65 * weave + 0.25 * coarse_up + 0.10 * fine, 0.0, 1.0)
        rough_map = np.clip(0.76 + (1.0 - weave) * 0.14, 0.68, 0.94)
        ao_map = np.clip(0.72 + 0.28 * weave, 0.5, 1.0)
        albedo = np.clip(base_rgb[None, None, :] * (0.88 + 0.14 * h[:, :, None]), 0, 255)
    elif mode == "grass":
        blades = np.sin(u * 90.0 * math.pi + coarse_up * 5.0) * np.cos(v * 90.0 * math.pi - fine * 2.0)
        h = np.clip(0.55 + 0.30 * blades + 0.15 * coarse_up, 0.0, 1.0)
        rough_map = np.clip(0.74 + 0.18 * coarse_up, 0.65, 0.95)
        ao_map = np.clip(0.65 + 0.35 * h, 0.45, 1.0)
        albedo = np.clip(base_rgb[None, None, :] * (0.78 + 0.30 * h[:, :, None]), 0, 255)
    else:
        # Clean asphalt / concrete / plaster subtle mineral variation (zero stripes!)
        h = np.clip(0.62 * coarse_up + 0.24 * (fine + 0.5) + 0.14, 0.0, 1.0)
        base_r = 0.78 if mode == "plaster" else 0.70
        rough_map = np.clip(base_r + (0.5 - coarse_up) * 0.18 + fine * 0.06, 0.52, 0.96)
        ao_map = np.clip(0.78 + 0.22 * h, 0.55, 1.0)
        albedo = np.clip(base_rgb[None, None, :] * (0.90 + 0.14 * h[:, :, None]), 0, 255)

    p_diff = out_dir / "diffuse.jpg"
    p_norm = out_dir / "normal.jpg"
    p_rough = out_dir / "rough.jpg"
    p_ao = out_dir / "ao.jpg"

    Image.fromarray(albedo.astype(np.uint8)).filter(ImageFilter.SMOOTH_MORE if mode == "plaster" else ImageFilter.DETAIL).save(p_diff, quality=92)
    Image.fromarray(_height_to_normal_rgb(h, strength=3.0 if mode in ("cobble", "wood") else 1.5)).save(p_norm, quality=92)
    Image.fromarray(np.clip(rough_map * 255.0, 0, 255).astype(np.uint8)).save(p_rough, quality=90)
    Image.fromarray(np.clip(ao_map * 255.0, 0, 255).astype(np.uint8)).save(p_ao, quality=90)
    return {
        "diffuse": str(p_diff.relative_to(LIBRARY_DIR)),
        "normal": str(p_norm.relative_to(LIBRARY_DIR)),
        "rough": str(p_rough.relative_to(LIBRARY_DIR)),
        "ao": str(p_ao.relative_to(LIBRARY_DIR)),
    }


def _load_manifest() -> dict[str, Any]:
    if MANIFEST_PATH.exists():
        try:
            return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"textures": {}, "models": {}, "license_policy": "CC0 / Royalty-Free + Procedural Fallback"}


def _save_manifest(manifest: dict[str, Any]):
    LIBRARY_DIR.mkdir(parents=True, exist_ok=True)
    tmp = MANIFEST_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    tmp.replace(MANIFEST_PATH)


def ensure_pbr_texture_set(slot: str, allow_network: bool = True) -> dict[str, Path]:
    """Ensure local CC0 (Diffuse, Normal, Roughness, AO) maps exist for a surface slot."""
    LIB_TEX_DIR.mkdir(parents=True, exist_ok=True)
    manifest = _load_manifest()
    tex_dir = LIB_TEX_DIR / slot
    entry = manifest.get("textures", {}).get(slot)
    if entry:
        maps = entry.get("files", {})
        resolved = {k: LIBRARY_DIR / rel for k, rel in maps.items()}
        if resolved.get("diffuse") and resolved["diffuse"].exists():
            return resolved

    spec = PBR_SLOT_SPECS.get(slot)
    if spec and allow_network and os.environ.get("ASSET_OFFLINE", "0") != "1" and _has_disk_headroom():
        chosen_id = None
        files_json = None
        for cid in spec["candidates"][:3]:
            f_data = _http_get_json(f"https://api.polyhaven.com/files/{cid}")
            if f_data and "Diffuse" in f_data:
                chosen_id = cid
                files_json = f_data
                break
        if files_json is None:
            catalog = _http_get_json("https://api.polyhaven.com/assets?t=textures") or {}
            cats = set(spec["categories"])
            probes = 0
            for aid, meta in catalog.items():
                if cats & set(meta.get("categories", [])):
                    probes += 1
                    f_data = _http_get_json(f"https://api.polyhaven.com/files/{aid}")
                    if f_data and "Diffuse" in f_data:
                        chosen_id = aid
                        files_json = f_data
                        break
                    if probes >= 2:
                        break

        if chosen_id and files_json:
            saved_rel: dict[str, str] = {}
            wanted = (
                ("diffuse", ("Diffuse",), "jpg"),
                ("normal", ("nor_gl", "Bump"), "jpg"),
                ("rough", ("Rough",), "jpg"),
                ("ao", ("AO",), "jpg"),
            )
            for out_k, ph_keys, ext in wanted:
                url = None
                for pk in ph_keys:
                    info = files_json.get(pk, {}).get("1k", {}).get(ext) or files_json.get(pk, {}).get("1k", {}).get("png")
                    if info and info.get("url"):
                        url = info["url"]
                        break
                if url:
                    dest = tex_dir / f"{out_k}.{url.rsplit('.', 1)[-1]}"
                    if _http_download(url, dest):
                        saved_rel[out_k] = str(dest.relative_to(LIBRARY_DIR))
            if "diffuse" in saved_rel:
                manifest.setdefault("textures", {})[slot] = {
                    "asset_id": chosen_id,
                    "source": f"https://polyhaven.com/a/{chosen_id}",
                    "license": "CC0",
                    "origin": "polyhaven_1k",
                    "files": saved_rel,
                }
                _save_manifest(manifest)
                return {k: LIBRARY_DIR / rel for k, rel in saved_rel.items()}

    # Seamless local procedural PBR map fallback (guaranteed offline & fast!)
    rel_maps = _generate_procedural_pbr_set(slot, tex_dir)
    manifest.setdefault("textures", {})[slot] = {
        "asset_id": f"procedural_{slot}",
        "source": "local_procedural_pbr",
        "license": "CC0",
        "origin": "procedural_fallback",
        "files": rel_maps,
    }
    _save_manifest(manifest)
    return {k: LIBRARY_DIR / rel for k, rel in rel_maps.items()}


def ensure_blend_model(slot: str, allow_network: bool = True) -> Path | None:
    """Ensure a normalized CC0 .blend asset + included texture maps are cached in assets/library/models/<slot>/."""
    LIB_MOD_DIR.mkdir(parents=True, exist_ok=True)
    manifest = _load_manifest()
    entry = manifest.get("models", {}).get(slot)
    spec = MODEL_SLOT_SPECS.get(slot)
    wanted_primary = (spec or {}).get("candidates", [None])[0]
    if entry and (not wanted_primary or entry.get("asset_id") == wanted_primary):
        bp = LIBRARY_DIR / entry.get("blend_file", "")
        if bp.exists() and bp.stat().st_size > 1024:
            return bp

    if not spec or not allow_network or os.environ.get("ASSET_OFFLINE", "0") == "1" or not _has_disk_headroom():
        if entry:
            bp = LIBRARY_DIR / entry.get("blend_file", "")
            if bp.exists() and bp.stat().st_size > 1024:
                return bp
        return None

    mod_dir = LIB_MOD_DIR / slot
    for cid in spec["candidates"]:
        f_data = _http_get_json(f"https://api.polyhaven.com/files/{cid}")
        if not f_data:
            continue
        b1k = f_data.get("blend", {}).get("1k", {}).get("blend")
        if not b1k or not b1k.get("url"):
            continue
        if int(b1k.get("size", 0)) > MAX_BLEND_BYTES:
            continue
        blend_dest = mod_dir / f"{cid}_1k.blend"
        if not _http_download(b1k["url"], blend_dest):
            continue
        ok_inc = True
        for rel_inc, inc_info in (b1k.get("include") or {}).items():
            inc_url = inc_info.get("url")
            if inc_url:
                safe_rel = Path(*[p for p in Path(rel_inc).parts if p not in ("..", "/", "\\")])
                inc_dest = mod_dir / safe_rel
                if not inc_dest.exists():
                    if not _http_download(inc_url, inc_dest):
                        ok_inc = False
        if blend_dest.exists():
            manifest.setdefault("models", {})[slot] = {
                "asset_id": cid,
                "source": f"https://polyhaven.com/a/{cid}",
                "license": "CC0",
                "origin": "polyhaven_1k",
                "blend_file": str(blend_dest.relative_to(LIBRARY_DIR)),
                "textures_complete": ok_inc,
            }
            _save_manifest(manifest)
            return blend_dest
    return None


def sync_library(allow_network: bool = True) -> dict[str, Any]:
    """Download/cache all core CC0 PBR texture sets & 3D .blend models cleanly."""
    tex_res = {}
    for slot in PBR_SLOT_SPECS:
        tex_res[slot] = {k: str(v) for k, v in ensure_pbr_texture_set(slot, allow_network=allow_network).items()}
    mod_res = {}
    for m_slot in MODEL_SLOT_SPECS:
        p = ensure_blend_model(m_slot, allow_network=allow_network)
        mod_res[m_slot] = str(p) if p else "procedural_fallback"
    return {"textures": tex_res, "models": mod_res}


def import_library_blend_model(
    slot: str,
    name: str,
    target_dims: tuple[float, float, float] | None = None,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_z: float = 0.0,
    parent: Any = None,
    allow_network: bool = False,
) -> dict[str, Any] | None:
    """Import a cached CC0 .blend asset into Blender, normalize origin (min_z=0.0) & scale cleanly."""
    import bpy
    from mathutils import Vector

    bp = ensure_blend_model(slot, allow_network=allow_network)
    if bp is None or not bp.exists():
        return None

    before_objs = set(bpy.data.objects.keys())
    try:
        with bpy.data.libraries.load(str(bp), link=False) as (data_from, data_to):
            data_to.objects = list(data_from.objects)
    except Exception:
        return None

    new_objs = [o for o in bpy.data.objects if o.name not in before_objs]
    meshes = []
    widget_prefixes = ("wdg_", "wgt_", "widget", "cs_", "ctrl_")
    for o in new_objs:
        low_n = o.name.lower()
        is_widget = (
            o.type in ("CAMERA", "LIGHT", "FONT", "ARMATURE")
            or any(low_n.startswith(pfx) for pfx in widget_prefixes)
            or getattr(o, "display_type", "") == "WIRE"
        )
        if is_widget:
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        if o.type == "MESH":
            if o.name not in bpy.context.collection.objects:
                bpy.context.collection.objects.link(o)
            meshes.append(o)
        else:
            bpy.data.objects.remove(o, do_unlink=True)

    if not meshes:
        for o in new_objs:
            if o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)
        return None

    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)

    # Parent top-level imported objects cleanly under normalized root
    for o in meshes:
        if o.parent is None or o.parent not in new_objs:
            o.parent = root
    bpy.context.view_layer.update()

    # Compute raw world AABB bounds of meshes cleanly
    def _bounds(objs):
        min_v = Vector((1e9, 1e9, 1e9))
        max_v = Vector((-1e9, -1e9, -1e9))
        for mo in objs:
            mw = mo.matrix_world
            for c in mo.bound_box:
                wc = mw @ Vector(c)
                min_v.x = min(min_v.x, wc.x)
                min_v.y = min(min_v.y, wc.y)
                min_v.z = min(min_v.z, wc.z)
                max_v.x = max(max_v.x, wc.x)
                max_v.y = max(max_v.y, wc.y)
                max_v.z = max(max_v.z, wc.z)
        return min_v, max_v

    mn, mx = _bounds(meshes)
    cur_size = mx - mn
    cur_h = max(0.01, float(cur_size.z))
    cur_w = max(0.01, float(cur_size.x))
    cur_d = max(0.01, float(cur_size.y))

    if target_dims is not None:
        tw, td, th = target_dims
        if th > 0.0:
            sc = th / cur_h
        elif tw > 0.0:
            sc = tw / cur_w
        elif td > 0.0:
            sc = td / cur_d
        else:
            sc = 1.0
        root.scale = (sc, sc, sc)
        bpy.context.view_layer.update()
        mn, mx = _bounds(meshes)

    # Center XY on (0,0) and ground min_z flush at z=0.0 locally
    cx = 0.5 * (mn.x + mx.x)
    cy = 0.5 * (mn.y + mx.y)
    for o in meshes:
        if o.parent == root:
            o.location.x -= cx / max(1e-4, root.scale.x)
            o.location.y -= cy / max(1e-4, root.scale.y)
            o.location.z -= mn.z / max(1e-4, root.scale.z)
    bpy.context.view_layer.update()

    # Ensure imported materials have packed/valid paths & clean non-flat shading
    sub_parts: dict[str, Any] = {}
    for o in meshes:
        low_n = o.name.lower()
        if "hour" in low_n:
            sub_parts["hour_hand"] = o
        elif "minute" in low_n:
            sub_parts["minute_hand"] = o
        elif "second" in low_n:
            sub_parts["second_hand"] = o
        for idx_m, mat in enumerate(o.data.materials):
            if mat and mat.node_tree:
                for node in mat.node_tree.nodes:
                    if node.type == "TEX_IMAGE" and node.image and node.image.filepath:
                        raw_p = Path(bpy.path.abspath(node.image.filepath, start=str(bp.parent)))
                        if not raw_p.exists():
                            cand_p = bp.parent / "textures" / Path(node.image.filepath).name
                            if cand_p.exists():
                                node.image.filepath = str(cand_p)
                                node.image.reload()

    root.location = location
    root.rotation_euler = (0.0, 0.0, rot_z)
    if parent is not None:
        root.parent = parent
    bpy.context.view_layer.update()
    f_mn, f_mx = _bounds(meshes)
    return {
        "root": root,
        "meshes": meshes,
        "sub_parts": sub_parts,
        "size": (float(f_mx.x - f_mn.x), float(f_mx.y - f_mn.y), float(f_mx.z - f_mn.z)),
        "source_blend": str(bp),
    }


def main():
    allow_net = ("--offline" not in sys.argv) and (os.environ.get("ASSET_OFFLINE", "0") != "1")
    res = sync_library(allow_network=allow_net)
    print(f"ASSET_LIBRARY_SYNC: textures={list(res['textures'].keys())} models={res['models']}")


if __name__ == "__main__":
    main()
