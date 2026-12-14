"""Generate crisp 512x512 Roblox-style 2D transparent PNG face decals and 5x4 shader atlas."""

from __future__ import annotations

import json
import math
from pathlib import Path
from PIL import Image, ImageDraw

BASE_DIR = Path(__file__).resolve().parent
FACES_DIR = BASE_DIR / "faces"

HI = 2048  # 4x supersampling -> razor-sharp 512x512 output
OUT = 512

EXPRESSIONS = [
    "neutral",
    "happy",
    "happy_grin",
    "curious",
    "shocked",
    "wide_eyed_shock",
    "panicked_scream",
    "scared_side_glance",
    "sad",
    "sad_frown",
    "crying",
    "angry",
    "angry_furrowed",
    "determined",
    "smirk",
    "blink_closed",
    "talking_open",
    "blindfolded",
    "blue_eyes_glow",
    "sweating_nervous",
    "sad_tear",
    "sleeping",
]

BLACK = (18, 18, 22, 255)
WHITE = (252, 253, 255, 255)
MOUTH_DARK = (44, 16, 20, 255)
TONGUE_PINK = (240, 114, 134, 255)
TEAR_BLUE = (74, 188, 255, 235)
TEAR_HI = (228, 249, 255, 250)
BLUSH_PINK = (255, 146, 158, 115)
GLOW_BLUE = (46, 178, 255, 255)
GLOW_BLUE_CORE = (196, 240, 255, 255)
BANDAGE_BASE = (242, 236, 222, 255)
BANDAGE_SHADE = (212, 204, 188, 255)
BANDAGE_LINE = (158, 148, 132, 255)


def _new_canvas() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGBA", (HI, HI), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def _circle(draw: ImageDraw.ImageDraw, cx: float, cy: float, rx: float, ry: float, fill, outline=None, width: int = 0):
    draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=fill, outline=outline, width=width)


def _thick_line(draw: ImageDraw.ImageDraw, p0: tuple[float, float], p1: tuple[float, float], width: int, color=BLACK):
    draw.line([p0, p1], fill=color, width=width)
    r = width * 0.48
    for px, py in (p0, p1):
        draw.ellipse([px - r, py - r, px + r, py + r], fill=color)


def _quad_curve(draw: ImageDraw.ImageDraw, p0, p1, p2, width: int, color=BLACK, steps: int = 36):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
        y = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    draw.line(pts, fill=color, width=width, joint="curve")
    r = width * 0.48
    for px, py in (pts[0], pts[-1]):
        draw.ellipse([px - r, py - r, px + r, py + r], fill=color)


def _draw_sweat_drop(draw: ImageDraw.ImageDraw, cx: float, cy: float, scale: float = 1.0):
    tip = (cx, cy - 92 * scale)
    r = 54 * scale
    _circle(draw, cx, cy + 32 * scale, r, r * 0.94, TEAR_BLUE, outline=BLACK, width=max(4, int(16 * scale)))
    draw.polygon(
        [
            tip,
            (cx + r * 0.92, cy + 16 * scale),
            (cx, cy + 68 * scale),
            (cx - r * 0.92, cy + 16 * scale),
        ],
        fill=TEAR_BLUE,
    )
    draw.line([tip, (cx + r * 0.90, cy + 20 * scale)], fill=BLACK, width=max(4, int(16 * scale)))
    draw.line([tip, (cx - r * 0.90, cy + 20 * scale)], fill=BLACK, width=max(4, int(16 * scale)))
    _circle(draw, cx - 18 * scale, cy + 20 * scale, 14 * scale, 22 * scale, TEAR_HI)


def _draw_roblox_eye(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    rx: float = 82,
    ry: float = 114,
    pupil_dx: float = 0,
    pupil_dy: float = 0,
    wide_sclera: bool = False,
    half_lid: bool = False,
):
    """Bold, razor-sharp gz6d8E_o0CY-style vector eye with dual glossy white catchlights."""
    if wide_sclera:
        _circle(draw, cx, cy, rx * 1.40, ry * 1.24, WHITE, outline=BLACK, width=40)
        _circle(draw, cx + pupil_dx, cy + pupil_dy, rx * 0.74, ry * 0.68, BLACK)
        _circle(draw, cx + pupil_dx - 18, cy + pupil_dy - 24, 24, 28, WHITE)
        _circle(draw, cx + pupil_dx + 18, cy + pupil_dy + 22, 11, 13, WHITE)
    else:
        _circle(draw, cx, cy, rx * 1.06, ry * 1.05, BLACK)
        if half_lid:
            draw.rectangle([cx - rx * 1.18, cy - ry * 1.18, cx + rx * 1.18, cy - ry * 0.34], fill=(0, 0, 0, 0))
            _thick_line(draw, (cx - rx * 1.18, cy - ry * 0.36), (cx + rx * 1.18, cy - ry * 0.36), 30)
            _circle(draw, cx - rx * 0.20 + pupil_dx * 0.25, cy + ry * 0.04 + pupil_dy * 0.25, rx * 0.27, ry * 0.24, WHITE)
            _circle(draw, cx + rx * 0.22, cy + ry * 0.38, rx * 0.13, ry * 0.12, WHITE)
        else:
            _circle(draw, cx - rx * 0.24 + pupil_dx * 0.25, cy - ry * 0.28 + pupil_dy * 0.25, rx * 0.32, ry * 0.28, WHITE)
            _circle(draw, cx + rx * 0.24, cy + ry * 0.26, rx * 0.15, ry * 0.13, WHITE)


def _draw_open_d_mouth(draw: ImageDraw.ImageDraw, cx: float, cy: float, w: float, h: float, inverted: bool = False):
    pts = []
    steps = 36
    if not inverted:
        for i in range(steps + 1):
            t = i / steps
            x = cx - w + 2 * w * t
            y = cy - h * 0.24 + math.sin(math.pi * t) * h * 0.08
            pts.append((x, y))
        for i in range(steps + 1):
            a = math.pi * (i / steps)
            x = cx + w * math.cos(a)
            y = cy - h * 0.24 + math.sin(a) * h
            pts.append((x, y))
    else:
        for i in range(steps + 1):
            a = math.pi + math.pi * (i / steps)
            x = cx + w * math.cos(a)
            y = cy + h * 0.26 + math.sin(a) * h
            pts.append((x, y))
        for i in range(steps + 1):
            t = i / steps
            x = cx + w - 2 * w * t
            y = cy + h * 0.26 - math.sin(math.pi * t) * h * 0.08
            pts.append((x, y))

    draw.polygon(pts, fill=MOUTH_DARK)
    _circle(draw, cx, cy + h * (0.36 if not inverted else 0.10), w * 0.54, h * 0.34, TONGUE_PINK)
    if not inverted:
        draw.polygon(
            [
                (cx - w * 0.84, cy - h * 0.21),
                (cx + w * 0.84, cy - h * 0.21),
                (cx + w * 0.72, cy + h * 0.05),
                (cx - w * 0.72, cy + h * 0.05),
            ],
            fill=WHITE,
        )
    draw.line(pts + [pts[0]], fill=BLACK, width=32, joint="curve")


def draw_expression(expr: str) -> Image.Image:
    img, draw = _new_canvas()
    # Bold, camera-readable classic Roblox proportions positioned cleanly above necklines
    lx, rx = 745, 1303
    ey = 865
    by = 640
    my = 1235

    if expr == "neutral":
        _draw_roblox_eye(draw, lx, ey, 80, 112)
        _draw_roblox_eye(draw, rx, ey, 80, 112)
        _quad_curve(draw, (lx - 102, by + 18), (lx, by - 20), (lx + 102, by + 10), 32)
        _quad_curve(draw, (rx - 102, by + 10), (rx, by - 20), (rx + 102, by + 18), 32)
        _quad_curve(draw, (885, my - 10), (1024, my + 72), (1163, my - 10), 34)

    elif expr == "happy":
        _circle(draw, lx - 125, ey + 145, 86, 50, BLUSH_PINK)
        _circle(draw, rx + 125, ey + 145, 86, 50, BLUSH_PINK)
        _draw_roblox_eye(draw, lx, ey - 8, 82, 114)
        _draw_roblox_eye(draw, rx, ey - 8, 82, 114)
        _quad_curve(draw, (lx - 106, by - 8), (lx, by - 54), (lx + 100, by - 12), 32)
        _quad_curve(draw, (rx - 100, by - 12), (rx, by - 54), (rx + 106, by - 8), 32)
        _quad_curve(draw, (865, my - 24), (1024, my + 115), (1183, my - 24), 36)

    elif expr == "happy_grin":
        _circle(draw, lx - 130, ey + 145, 88, 52, BLUSH_PINK)
        _circle(draw, rx + 130, ey + 145, 88, 52, BLUSH_PINK)
        _quad_curve(draw, (lx - 102, ey + 20), (lx, ey - 95), (lx + 102, ey + 20), 36)
        _quad_curve(draw, (rx - 102, ey + 20), (rx, ey - 95), (rx + 102, ey + 20), 36)
        _quad_curve(draw, (lx - 104, by - 14), (lx, by - 66), (lx + 100, by - 16), 32)
        _quad_curve(draw, (rx - 100, by - 16), (rx, by - 66), (rx + 104, by - 14), 32)
        _draw_open_d_mouth(draw, 1024, my - 10, 210, 170, inverted=False)

    elif expr == "curious":
        _draw_roblox_eye(draw, lx, ey, 80, 112)
        _draw_roblox_eye(draw, rx, ey, 84, 118)
        _quad_curve(draw, (lx - 102, by + 22), (lx, by + 4), (lx + 102, by + 24), 32)
        _quad_curve(draw, (rx - 102, by - 20), (rx, by - 84), (rx + 108, by - 24), 32)
        _circle(draw, 1036, my + 12, 66, 74, MOUTH_DARK, outline=BLACK, width=30)

    elif expr in ("shocked", "wide_eyed_shock"):
        wide = expr == "wide_eyed_shock"
        _draw_roblox_eye(draw, lx, ey, 84, 116, wide_sclera=wide)
        _draw_roblox_eye(draw, rx, ey, 84, 116, wide_sclera=wide)
        _quad_curve(draw, (lx - 112, by - 28), (lx, by - 102), (lx + 102, by - 62), 34)
        _quad_curve(draw, (rx - 102, by - 62), (rx, by - 102), (rx + 112, by - 28), 34)
        _circle(draw, 1024, my + 12, 88, 102, MOUTH_DARK, outline=BLACK, width=32)
        _circle(draw, 1024, my + 56, 44, 30, TONGUE_PINK)
        if wide:
            _draw_sweat_drop(draw, 1555, 740, scale=0.90)

    elif expr == "panicked_scream":
        _draw_roblox_eye(draw, lx, ey - 16, 92, 126, pupil_dx=8, wide_sclera=True)
        _draw_roblox_eye(draw, rx, ey - 16, 92, 126, pupil_dx=-8, wide_sclera=True)
        _quad_curve(draw, (lx - 118, by - 46), (lx, by - 128), (lx + 106, by - 76), 34)
        _quad_curve(draw, (rx - 106, by - 76), (rx, by - 128), (rx + 118, by - 46), 34)
        _draw_open_d_mouth(draw, 1024, my + 24, 225, 230, inverted=True)
        _draw_sweat_drop(draw, 1555, 710, scale=1.0)
        _draw_sweat_drop(draw, 490, 940, scale=0.82)

    elif expr == "scared_side_glance":
        _draw_roblox_eye(draw, lx, ey, 86, 118, pupil_dx=40, pupil_dy=6, wide_sclera=True)
        _draw_roblox_eye(draw, rx, ey, 86, 118, pupil_dx=40, pupil_dy=6, wide_sclera=True)
        _quad_curve(draw, (lx - 108, by - 12), (lx, by - 60), (lx + 100, by - 42), 34)
        _quad_curve(draw, (rx - 100, by - 42), (rx, by - 60), (rx + 108, by - 12), 34)
        pts = []
        for i in range(32):
            t = i / 31.0
            x = 815 + 418 * t
            y = my + 16 + math.sin(t * math.pi * 3.0) * 28
            pts.append((x, y))
        draw.line(pts, fill=BLACK, width=32, joint="curve")
        _draw_sweat_drop(draw, 490, 750, scale=0.92)

    elif expr in ("sad", "sad_frown"):
        _draw_roblox_eye(draw, lx, ey + 14, 84, 116)
        _draw_roblox_eye(draw, rx, ey + 14, 84, 116)
        _circle(draw, lx + 16, ey + 48, 20, 20, WHITE)
        _circle(draw, rx + 16, ey + 48, 20, 20, WHITE)
        _quad_curve(draw, (lx - 108, by + 46), (lx, by + 16), (lx + 102, by - 42), 34)
        _quad_curve(draw, (rx - 102, by - 42), (rx, by + 16), (rx + 108, by + 46), 34)
        _quad_curve(draw, (855, my + 66), (1024, my - 60), (1193, my + 66), 34)

    elif expr == "crying":
        for tx in (lx, rx):
            draw.rounded_rectangle([tx - 44, ey + 38, tx + 44, 1410], radius=40, fill=TEAR_BLUE, outline=BLACK, width=20)
            draw.line([(tx - 14, ey + 96), (tx - 14, 1340)], fill=TEAR_HI, width=16)
        _quad_curve(draw, (lx - 98, ey - 54), (lx + 84, ey), (lx - 98, ey + 54), 36)
        _quad_curve(draw, (rx + 98, ey - 54), (rx - 84, ey), (rx + 98, ey + 54), 36)
        _quad_curve(draw, (lx - 106, by + 26), (lx, by), (lx + 96, by - 50), 34)
        _quad_curve(draw, (rx - 96, by - 50), (rx, by), (rx + 106, by + 26), 34)
        _draw_open_d_mouth(draw, 1024, my + 24, 185, 150, inverted=True)

    elif expr in ("angry", "angry_furrowed"):
        _draw_roblox_eye(draw, lx, ey + 10, 80, 110, pupil_dy=10)
        _draw_roblox_eye(draw, rx, ey + 10, 80, 110, pupil_dy=10)
        _thick_line(draw, (lx - 116, by - 38), (lx + 122, by + 72), 40)
        _thick_line(draw, (rx + 116, by - 38), (rx - 122, by + 72), 40)
        _quad_curve(draw, (845, my + 56), (1024, my - 66), (1203, my + 56), 36)

    elif expr == "determined":
        _draw_roblox_eye(draw, lx, ey + 6, 82, 112)
        _draw_roblox_eye(draw, rx, ey + 6, 82, 112)
        _thick_line(draw, (lx - 112, by - 18), (lx + 114, by + 44), 36)
        _thick_line(draw, (rx + 112, by - 18), (rx - 114, by + 44), 36)
        _thick_line(draw, (895, my + 10), (1153, my + 2), 34)

    elif expr == "smirk":
        _draw_roblox_eye(draw, lx, ey, 82, 110, half_lid=True)
        _draw_roblox_eye(draw, rx, ey, 82, 110, half_lid=True)
        _quad_curve(draw, (lx - 102, by + 6), (lx, by - 4), (lx + 102, by + 12), 32)
        _quad_curve(draw, (rx - 102, by - 14), (rx, by - 76), (rx + 108, by - 30), 32)
        _quad_curve(draw, (875, my + 20), (1055, my + 48), (1210, my - 56), 34)

    elif expr == "blink_closed":
        _quad_curve(draw, (lx - 102, ey + 6), (lx, ey + 56), (lx + 102, ey + 6), 36)
        _quad_curve(draw, (rx - 102, ey + 6), (rx, ey + 56), (rx + 102, ey + 6), 36)
        _quad_curve(draw, (lx - 98, by + 14), (lx, by - 18), (lx + 98, by + 10), 30)
        _quad_curve(draw, (rx - 98, by + 10), (rx, by - 18), (rx + 98, by + 14), 30)
        _quad_curve(draw, (895, my - 10), (1024, my + 56), (1153, my - 10), 32)

    elif expr == "talking_open":
        _draw_roblox_eye(draw, lx, ey, 80, 112)
        _draw_roblox_eye(draw, rx, ey, 80, 112)
        _quad_curve(draw, (lx - 102, by + 6), (lx, by - 38), (lx + 102, by - 6), 32)
        _quad_curve(draw, (rx - 102, by - 6), (rx, by - 38), (rx + 102, by + 6), 32)
        _circle(draw, 1024, my + 14, 130, 108, MOUTH_DARK, outline=BLACK, width=32)
        _circle(draw, 1024, my + 62, 76, 42, TONGUE_PINK)
        draw.chord([922, my - 84, 1126, my - 20], start=180, end=360, fill=WHITE, outline=BLACK, width=18)

    elif expr == "blindfolded":
        draw.rounded_rectangle([140, 580, 1908, 1060], radius=48, fill=BANDAGE_BASE, outline=BANDAGE_LINE, width=26)
        for y_off in (685, 790, 900, 985):
            draw.line([(165, y_off), (1883, y_off - 28)], fill=BANDAGE_SHADE, width=20)
        draw.line([(165, 845), (1883, 805)], fill=BANDAGE_LINE, width=14)
        _quad_curve(draw, (895, my + 12), (1024, my - 16), (1153, my + 12), 32)

    elif expr == "blue_eyes_glow":
        for cx_e in (lx, rx):
            _circle(draw, cx_e, ey, 106, 128, WHITE, outline=BLACK, width=30)
            _circle(draw, cx_e, ey, 72, 86, GLOW_BLUE, outline=BLACK, width=16)
            _circle(draw, cx_e, ey, 38, 46, (14, 38, 92, 255))
            _circle(draw, cx_e - 20, ey - 26, 24, 28, GLOW_BLUE_CORE)
        _thick_line(draw, (lx - 110, by - 16), (lx + 110, by + 38), 34)
        _thick_line(draw, (rx + 110, by - 16), (rx - 110, by + 38), 34)
        _quad_curve(draw, (890, my - 8), (1024, my + 72), (1158, my - 8), 34)

    elif expr == "sweating_nervous":
        _draw_roblox_eye(draw, lx, ey + 8, 84, 114)
        _draw_roblox_eye(draw, rx, ey + 8, 84, 114)
        _quad_curve(draw, (lx - 108, by + 32), (lx, by - 12), (lx + 104, by - 26), 32)
        _quad_curve(draw, (rx - 104, by - 26), (rx, by - 12), (rx + 108, by + 32), 32)
        _circle(draw, 1024, my + 16, 62, 74, MOUTH_DARK, outline=BLACK, width=28)
        _circle(draw, 1024, my + 48, 30, 18, TONGUE_PINK)
        _draw_sweat_drop(draw, 1550, 720, scale=0.92)
        _draw_sweat_drop(draw, 485, 760, scale=0.80)

    elif expr == "sad_tear":
        _draw_roblox_eye(draw, lx, ey + 14, 86, 116)
        _draw_roblox_eye(draw, rx, ey + 14, 86, 116)
        _quad_curve(draw, (lx - 108, by + 48), (lx, by + 18), (lx + 102, by - 40), 34)
        _quad_curve(draw, (rx - 102, by - 40), (rx, by + 18), (rx + 108, by + 48), 34)
        _quad_curve(draw, (860, my + 62), (1024, my - 56), (1188, my + 62), 34)
        _draw_sweat_drop(draw, rx + 110, ey + 150, scale=0.86)

    elif expr == "sleeping":
        _quad_curve(draw, (lx - 106, ey - 10), (lx, ey + 68), (lx + 106, ey - 10), 38)
        _quad_curve(draw, (rx - 106, ey - 10), (rx, ey + 68), (rx + 106, ey - 10), 38)
        _quad_curve(draw, (lx - 92, by + 22), (lx, by + 6), (lx + 92, by + 20), 28)
        _quad_curve(draw, (rx - 92, by + 20), (rx, by + 6), (rx + 92, by + 22), 28)
        _circle(draw, 1024, my + 18, 42, 46, MOUTH_DARK, outline=BLACK, width=24)
        # Cute sky-blue sleeping 'Zzz' above temple
        for zx, zy, zw in ((1520, 620, 96), (1650, 500, 74)):
            _thick_line(draw, (zx, zy), (zx + zw, zy), 20, color=TEAR_BLUE)
            _thick_line(draw, (zx + zw, zy), (zx, zy + zw), 20, color=TEAR_BLUE)
            _thick_line(draw, (zx, zy + zw), (zx + zw, zy + zw), 20, color=TEAR_BLUE)

    else:
        raise ValueError(f"Unknown expression: {expr}")

    return img.resize((OUT, OUT), Image.Resampling.LANCZOS)


def generate_house_plaques() -> list[Path]:
    """Generate crisp house-number plaques (1, 2, 3, 4, 7, 12) mounted cleanly on suburban porches."""
    from PIL import ImageFont

    tex_dir = BASE_DIR / "textures"
    tex_dir.mkdir(parents=True, exist_ok=True)
    font = None
    for fpath in (
        BASE_DIR / "fonts" / "Montserrat-Black.ttf",
        Path("C:/Windows/Fonts/ariblk.ttf"),
        Path("C:/Windows/Fonts/arialbd.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ):
        if fpath.exists():
            try:
                font = ImageFont.truetype(str(fpath), 124)
                break
            except Exception:
                continue
    if font is None:
        font = ImageFont.load_default()

    out_paths: list[Path] = []
    for num_str in ("1", "2", "3", "4", "7", "12"):
        im = Image.new("RGBA", (256, 192), (248, 240, 214, 255))
        dr = ImageDraw.Draw(im)
        dr.rounded_rectangle([8, 8, 248, 184], radius=22, fill=(252, 246, 224, 255), outline=(146, 104, 34, 255), width=12)
        bb = dr.textbbox((0, 0), num_str, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text(((256 - tw) * 0.5 - bb[0], (192 - th) * 0.5 - bb[1]), num_str, fill=(28, 32, 42, 255), font=font)
        out_p = tex_dir / f"plaque_{num_str}.png"
        im.save(out_p)
        out_paths.append(out_p)
    return out_paths


def generate_all_faces() -> dict:
    FACES_DIR.mkdir(parents=True, exist_ok=True)
    cols, rows = 6, 4
    atlas = Image.new("RGBA", (cols * OUT, rows * OUT), (0, 0, 0, 0))
    layout = {"cols": cols, "rows": rows, "cell_px": OUT, "expressions": {}}

    for idx, expr in enumerate(EXPRESSIONS):
        face_img = draw_expression(expr)
        if expr != "blindfolded":
            pad = int(OUT * 0.15)
            face_img = face_img.crop((pad, pad, OUT - pad, OUT - pad)).resize((OUT, OUT), Image.Resampling.LANCZOS)
        face_path = FACES_DIR / f"{expr}.png"
        face_img.save(face_path)

        c = idx % cols
        r = idx // cols
        atlas.paste(face_img, (c * OUT, r * OUT))
        # Blender UV origin is bottom-left; PIL row 0 is top row (v in [(rows-1)/rows, 1])
        layout["expressions"][expr] = {
            "index": idx,
            "col": c,
            "row": r,
            "u_offset": c / float(cols),
            "v_offset": (rows - 1 - r) / float(rows),
            "u_scale": 1.0 / float(cols),
            "v_scale": 1.0 / float(rows),
        }

    atlas_path = FACES_DIR / "face_atlas.png"
    atlas.save(atlas_path)

    meta_path = FACES_DIR / "face_atlas.json"
    meta_path.write_text(json.dumps(layout, indent=2), encoding="utf-8")
    generate_house_plaques()
    print(f"Generated {len(EXPRESSIONS)} 512x512 face decals + 6x4 atlas + plaques -> {FACES_DIR}")
    return layout


if __name__ == "__main__":
    generate_all_faces()
